"""Sync the Zensical corpus into a WeKnora knowledge base and write ``anchor_store.json``.

Usage::

    python -m legalbot.ingest --anchor-map build/anchor_map.json \\
        --store build/anchor_store.json --kb <kb_id> [--docs docs-site/docs]

Reads ``WEKNORA_BASE_URL`` and ``WEKNORA_INGEST_KEY`` (falls back to ``WEKNORA_API_KEY``)
from the environment; the key needs the ``ingest`` and ``retrieve`` capabilities.

Per page (CONTRACT §1/§2, RESEARCH §1):

* unchanged sha → keep the existing knowledge (only title/metadata are re-applied);
* new page → upload; changed sha → upload the new bytes first, retire the old knowledge
  only once the new one parsed (no window without a searchable copy);
* WeKnora dedups by MD5 of the bytes (409 ``duplicate_file``): the existing knowledge is
  adopted when its upload metadata carries the same sha256;
* pages gone from the map → their knowledge is retired and batch-deleted.

Pages go in batches: each batch is uploaded, waited for (``--poll-timeout`` counts per batch)
and written to the store before the next one starts, so a stopped run resumes where it was.
Old versions are retired at the very end. WeKnora's summary model call per document is off.

Retired ids stay in the store (``"retired": true``) so old citations still resolve.
Upload ``metadata`` and ``custom_metadata`` reach anonymous users through chat
references (RESEARCH §0.1), so only public page facts go there.
"""

from __future__ import annotations

import argparse
import asyncio
import datetime as dt
import hashlib
import json
import logging
import os
import sys
import tempfile
import time
from collections.abc import Awaitable, Callable, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Final

import yaml

from legalbot.weknora import DuplicateKnowledgeError, UpstreamError, WeKnoraClient

log = logging.getLogger("legalbot.ingest")

STORE_VERSION: Final = 1
#: parse_status values (types/knowledge.go:45-74).
_DONE: Final = "completed"
_SEARCHABLE: Final = frozenset({"finalizing", "completed"})
_FAILED: Final = frozenset({"failed", "cancelled", "deleting"})
#: Front-matter keys → model-visible custom_metadata keys (first present alias wins).
_FRONT_MATTER_KEYS: Final[dict[str, tuple[str, ...]]] = {
    "document_type": ("document_type", "doc_type", "type"),
    "jurisdiction": ("jurisdiction",),
    "governing_law": ("governing_law",),
    "effective_date": ("effective_date", "effective"),
    "signed_date": ("signed_date", "signed"),
    "version": ("version",),
    "language": ("language", "lang"),
}
_MAX_META_VALUE: Final = 1000  # service/knowledge.go:891
#: Per-document switch (types/knowledge_process.go:6, service/knowledge_post_process.go:216).
_PROCESS_CONFIG: Final = {"summary_enabled": False}
#: Statuses with which WeKnora refuses one file for good; anything else stops the run.
_REJECTED: Final = frozenset({400, 413, 415, 422})

Sleep = Callable[[float], Awaitable[None]]


class IngestError(Exception):
    """The corpus cannot be synced as-is (bad map, colliding pages, foreign duplicates)."""


@dataclass(frozen=True, slots=True)
class Page:
    """The fields of an anchor-map page that ingest needs (CONTRACT §1)."""

    src: str
    page_url: str
    title: str
    upload_name: str
    text: str
    sha256: str
    raw: Mapping[str, Any]

    @classmethod
    def from_map(cls, raw: Mapping[str, Any]) -> Page:
        try:
            page = cls(
                src=str(raw["src"]),
                page_url=str(raw["page_url"]),
                title=str(raw["title"]),
                upload_name=str(raw["upload_name"]),
                text=raw["text"],
                sha256=str(raw["sha256"]),
                raw=raw,
            )
        except KeyError as exc:
            raise IngestError(f"anchor map page lacks {exc.args[0]!r}") from exc
        if not isinstance(page.text, str):
            raise IngestError(f"{page.src}: text must be a string")
        if hashlib.sha256(page.text.encode("utf-8")).hexdigest() != page.sha256:
            raise IngestError(f"{page.src}: sha256 does not match text")
        return page


@dataclass(slots=True)
class IngestReport:
    uploaded: list[str] = field(default_factory=list)
    reused: list[str] = field(default_factory=list)
    adopted: list[str] = field(default_factory=list)
    retired: list[str] = field(default_factory=list)
    failed: dict[str, str] = field(default_factory=dict)
    missing_locators: list[str] = field(default_factory=list)
    metadata_pending: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.failed


def page_metadata(page: Page, site_url: str, map_ver: str) -> dict[str, str]:
    """Upload ``metadata`` (string→string; public — it is echoed in chat references).

    ``page_url`` is relative to ``site_url`` exactly as in the anchor map; ``url`` is the
    absolute page link for consumers without the store.
    """
    return {
        "page_url": page.page_url,
        "url": site_url + page.page_url,
        "src": page.src,
        "sha256": page.sha256,
        "map_ver": map_ver,
    }


def read_front_matter(path: Path) -> dict[str, Any]:
    """YAML front matter of a Markdown source (``---`` … ``---``/``...``), or ``{}``."""
    try:
        text = path.read_text(encoding="utf-8-sig")
    except OSError:
        return {}
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}
    for end, line in enumerate(lines[1:], start=1):
        if line.strip() in ("---", "..."):
            try:
                loaded = yaml.safe_load("\n".join(lines[1:end]))
            except yaml.YAMLError:
                log.warning("unparseable front matter in %s", path)
                return {}
            return loaded if isinstance(loaded, dict) else {}
    return {}


def custom_metadata(front_matter: Mapping[str, Any]) -> dict[str, str]:
    """Model-visible metadata: whitelisted scalar front-matter fields as strings."""
    result: dict[str, str] = {}
    for key, aliases in _FRONT_MATTER_KEYS.items():
        for alias in aliases:
            value = front_matter.get(alias)
            if isinstance(value, dt.date | dt.datetime):
                value = value.isoformat()
            if isinstance(value, str | int | float) and not isinstance(value, bool):
                text = str(value).strip()
                if text:
                    result[key] = text[:_MAX_META_VALUE]
                    break
    return result


class Ingestor:
    """One sync run against one KB. ``run`` returns the new store and a report."""

    def __init__(
        self,
        client: WeKnoraClient,
        kb_id: str,
        *,
        docs_dir: Path | None = None,
        poll_timeout: float = 900.0,
        batch_size: int = 10,
        checkpoint: Callable[[dict[str, Any]], None] = lambda store: None,
        sleep: Sleep = asyncio.sleep,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._client = client
        self._kb_id = kb_id
        self._docs_dir = docs_dir
        self._poll_timeout = poll_timeout
        self._batch_size = batch_size
        self._checkpoint = checkpoint
        self._sleep = sleep
        self._clock = clock

    async def run(
        self, anchor_map: Mapping[str, Any], previous: Mapping[str, Any] | None
    ) -> tuple[dict[str, Any], IngestReport]:
        site_url = str(anchor_map.get("site_url", ""))
        map_ver = str(anchor_map.get("built_at") or anchor_map.get("version", ""))
        pages = self._pages(anchor_map)
        knowledge, active, superseded = self._carry_over(previous)
        report = IngestReport()

        if await self._client.get_kb(self._kb_id) is None:
            raise IngestError(f"knowledge base {self._kb_id} not found or not accessible")

        def store() -> dict[str, Any]:
            return {
                "version": STORE_VERSION,
                "site_url": site_url,
                "kb_id": self._kb_id,
                "knowledge": knowledge,
                "pages": self._store_pages(pages, knowledge, previous),
            }

        to_retire = superseded | {kid for src, kid in active.items() if src not in pages}
        in_use: set[str] = set()  # ids a page is searchable through after this run
        todo = list(pages.values())
        for first in range(0, len(todo), self._batch_size):
            batch = todo[first : first + self._batch_size]
            assigned: dict[str, str] = {}  # src -> knowledge id for this batch
            fresh: set[str] = set()  # ids uploaded/adopted in this batch (locators to verify)
            for page in batch:
                old = active.get(page.src)
                if old and knowledge[old]["sha256"] == page.sha256 and await self._usable(old):
                    assigned[page.src] = old
                    report.reused.append(page.src)
                    continue
                try:
                    kid = await self._upload(page, site_url, map_ver, report)
                except UpstreamError as exc:
                    if exc.status not in _REJECTED:
                        raise
                    report.failed[page.src] = f"upload refused: {exc}"
                    continue
                assigned[page.src] = kid
                fresh.add(kid)

            statuses = await self._wait(fresh)
            for src, kid in assigned.items():
                # Reused ids were checked by ``_usable``; a fresh id never polled is unknown.
                status = statuses.get(kid, "unknown" if kid in fresh else _DONE)
                if status not in _SEARCHABLE:
                    report.failed[src] = f"parse_status={status}"
                    if status in _FAILED:
                        await self._client.delete_knowledge(kid)
                    continue  # the previous version (if any) stays active
                in_use.add(kid)
                knowledge[kid] = {"src": src, "sha256": pages[src].sha256}
                if src in active and active[src] != kid:
                    to_retire.add(active[src])
                await self._apply_metadata(kid, pages[src], status, report)
                if kid in fresh and not await self._has_locators(kid):
                    report.missing_locators.append(src)
            if fresh:
                self._checkpoint(store())
                log.info("%d of %d pages done", first + len(batch), len(todo))

        # A renamed page adopts its old id (409 duplicate_file) and swapped pages adopt
        # each other's: an id some page now uses is never retired.
        await self._retire(to_retire - in_use, knowledge, report)
        return store(), report

    @staticmethod
    def _store_pages(
        pages: Mapping[str, Page],
        knowledge: dict[str, dict[str, Any]],
        previous: Mapping[str, Any] | None,
    ) -> dict[str, Any]:
        """Current pages, plus the last known page of every retired ``src`` gone from the map.

        Retired ids must stay resolvable (``AnchorStore.load`` rejects an id without a
        page). A retired entry whose page is not known at all cannot be resolved and is
        dropped from the store.
        """
        out: dict[str, Any] = {src: dict(page.raw) for src, page in pages.items()}
        old_pages: Mapping[str, Any] = (previous or {}).get("pages") or {}
        for kid, entry in list(knowledge.items()):
            src = entry["src"]
            if src in out:
                continue
            if src in old_pages:
                out[src] = dict(old_pages[src])
            else:
                log.warning("dropping retired knowledge %s: no page is known for %s", kid, src)
                del knowledge[kid]
        return out

    # -- planning ----------------------------------------------------------------

    @staticmethod
    def _pages(anchor_map: Mapping[str, Any]) -> dict[str, Page]:
        pages: dict[str, Page] = {}
        by_sha: dict[str, str] = {}
        for raw in anchor_map.get("pages", []):
            page = Page.from_map(raw)
            if page.src in pages:
                raise IngestError(f"duplicate page {page.src} in anchor map")
            if (twin := by_sha.setdefault(page.sha256, page.src)) != page.src:
                raise IngestError(f"{page.src} and {twin} have identical text; make them differ")
            pages[page.src] = page
        return pages

    def _carry_over(
        self, previous: Mapping[str, Any] | None
    ) -> tuple[dict[str, dict[str, Any]], dict[str, str], set[str]]:
        """Previous knowledge entries, plus ``src -> id`` of those still active in this KB.

        The third value holds older ids of a ``src`` that a stopped run had already replaced
        but not yet retired.

        Entries from a different KB are kept as retired (history) but never touched.
        """
        if not previous:
            return {}, {}, set()
        same_kb = previous.get("kb_id") == self._kb_id
        if not same_kb:
            log.warning("previous store is for another KB; its entries are kept as retired only")
        knowledge: dict[str, dict[str, Any]] = {}
        active: dict[str, str] = {}
        superseded: set[str] = set()
        for kid, entry in dict(previous.get("knowledge", {})).items():
            entry = dict(entry)
            if not same_kb:
                entry["retired"] = True
            knowledge[kid] = entry
            if not entry.get("retired"):
                if entry["src"] in active:
                    superseded.add(active[entry["src"]])
                active[entry["src"]] = kid
        return knowledge, active, superseded

    async def _usable(self, kid: str) -> bool:
        found = await self._client.get_knowledge(kid)
        return found is not None and found.get("parse_status") not in _FAILED

    # -- upload ------------------------------------------------------------------

    async def _upload(
        self,
        page: Page,
        site_url: str,
        map_ver: str,
        report: IngestReport,
    ) -> str:
        metadata = page_metadata(page, site_url, map_ver)
        try:
            created = await self._client.upload_markdown(
                self._kb_id, page.upload_name, page.text, metadata, _PROCESS_CONFIG
            )
        except DuplicateKnowledgeError as dup:
            kid = self._adopt(page, dup.existing)
            report.adopted.append(page.src)
            return kid
        new_id = created.get("id")
        if not isinstance(new_id, str) or not new_id:
            raise IngestError(f"{page.src}: upload returned no knowledge id")
        report.uploaded.append(page.src)
        log.info("uploaded %s -> %s", page.src, new_id)
        return new_id

    @staticmethod
    def _adopt(page: Page, existing: Mapping[str, Any]) -> str:
        """Reuse a byte-identical knowledge WeKnora already has, if it is ours for this text."""
        kid = existing.get("id")
        raw_meta = existing.get("metadata")
        meta: Mapping[str, Any] = raw_meta if isinstance(raw_meta, dict) else {}
        if not isinstance(kid, str) or meta.get("sha256") != page.sha256:
            raise IngestError(
                f"{page.src}: identical bytes already uploaded outside this tool "
                f"(knowledge {kid}); delete it in WeKnora and re-run"
            )
        if meta.get("src") != page.src:
            log.warning(
                "%s adopts %s uploaded for %s; its upload metadata is stale",
                page.src,
                kid,
                meta.get("src"),
            )
        log.info("adopted existing %s for %s", kid, page.src)
        return kid

    # -- polling -----------------------------------------------------------------

    async def _wait(self, ids: set[str]) -> dict[str, str]:
        """Poll ``GET /knowledge/:id`` with backoff until every id is completed or failed.

        Ids still in flight at the deadline keep their last status (``finalizing`` is
        already searchable, anything earlier counts as a failure for this run).
        """
        statuses: dict[str, str] = {}
        pending = set(ids)
        deadline = self._clock() + self._poll_timeout
        delay = 1.0
        while pending:
            for kid in sorted(pending):
                try:
                    found = await self._client.get_knowledge(kid)
                except UpstreamError as exc:  # transient: keep polling until the deadline
                    log.warning("polling %s failed (%s); retrying", kid, exc)
                    continue
                status = str(found.get("parse_status", "")) if found else "deleted"
                statuses[kid] = status
                if status == _DONE or status in _FAILED or status == "deleted":
                    pending.discard(kid)
            if not pending or self._clock() >= deadline:
                break
            await self._sleep(delay)
            delay = min(delay * 1.6, 10.0)
        for kid in pending:
            log.warning("knowledge %s still %s after %.0fs", kid, statuses.get(kid), self._poll_timeout)
        return statuses

    # -- post-processing -------------------------------------------------------------

    async def _apply_metadata(self, kid: str, page: Page, status: str, report: IngestReport) -> None:
        """PUT title + model-visible custom_metadata (only once parsing is fully done).

        ``UpdateKnowledge`` rewrites the stored row (service/knowledge.go:857-909), so it is
        skipped while enrichment subtasks may still update it (``finalizing``).
        """
        if status != _DONE:
            report.metadata_pending.append(page.src)
            return
        front = self._front_matter(page)
        description = front.get("description")
        await self._client.update_knowledge(
            kid,
            title=page.title,
            description=description.strip()[:_MAX_META_VALUE]
            if isinstance(description, str) and description.strip()
            else None,
            custom_metadata=custom_metadata(front) | dict(page.raw.get("act") or {}),
        )

    def _front_matter(self, page: Page) -> dict[str, Any]:
        if self._docs_dir is None:
            return {}
        root = self._docs_dir.resolve()
        path = (root / page.src).resolve()
        return read_front_matter(path) if path.is_relative_to(root) else {}

    async def _has_locators(self, kid: str) -> bool:
        """True when every text chunk carries a ``type=="text"`` source locator."""
        page_no, seen = 1, 0
        while True:
            chunks = await self._client.list_chunks(kid, page=page_no, page_size=100)
            for chunk in chunks:
                seen += 1
                locators = chunk.get("source_locators") or []
                if not any(isinstance(loc, dict) and loc.get("type") == "text" for loc in locators):
                    return False
            if len(chunks) < 100:
                return seen > 0
            page_no += 1

    async def _retire(
        self, ids: set[str], knowledge: dict[str, dict[str, Any]], report: IngestReport
    ) -> None:
        """Mark ids retired in the store and delete those that still exist upstream."""
        existing: list[str] = []
        for kid in sorted(ids):
            knowledge[kid]["retired"] = True
            report.retired.append(knowledge[kid]["src"])
            if await self._client.get_knowledge(kid) is not None:
                existing.append(kid)
        if existing:
            await self._client.batch_delete_knowledge(self._kb_id, existing)


# --------------------------------------------------------------------------- files / CLI


def load_json(path: Path) -> dict[str, Any] | None:
    if not path.exists():
        return None
    with path.open(encoding="utf-8") as fh:
        data = json.load(fh)
    if not isinstance(data, dict):
        raise IngestError(f"{path} is not a JSON object")
    return data


def write_json_atomic(path: Path, data: Mapping[str, Any]) -> None:
    """Write via a temp file in the same directory, fsync, then ``os.replace``."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(data, fh, ensure_ascii=False, indent=2, sort_keys=True)
            fh.write("\n")
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="python -m legalbot.ingest", description=__doc__.split("\n")[0])
    parser.add_argument("--anchor-map", type=Path, required=True)
    parser.add_argument("--store", type=Path, required=True)
    parser.add_argument("--kb", required=True, help="WeKnora knowledge base id")
    parser.add_argument("--docs", type=Path, default=None, help="docs_dir, for front matter")
    parser.add_argument("--poll-timeout", type=float, default=900.0, help="seconds per batch")
    parser.add_argument("--batch-size", type=int, default=10, help="pages uploaded and waited for at a time")
    parser.add_argument("--base-url", default=os.environ.get("WEKNORA_BASE_URL", ""))
    return parser


async def _main_async(args: argparse.Namespace, api_key: str) -> IngestReport:
    anchor_map = load_json(args.anchor_map)
    if anchor_map is None:
        raise IngestError(f"{args.anchor_map} not found")
    previous = load_json(args.store)
    async with WeKnoraClient(args.base_url, api_key) as client:
        store, report = await Ingestor(
            client,
            args.kb,
            docs_dir=args.docs,
            poll_timeout=args.poll_timeout,
            batch_size=args.batch_size,
            checkpoint=lambda store: write_json_atomic(args.store, store),
        ).run(anchor_map, previous)
    write_json_atomic(args.store, store)
    return report


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    args = _parser().parse_args(argv)
    api_key = os.environ.get("WEKNORA_INGEST_KEY") or os.environ.get("WEKNORA_API_KEY", "")
    if not args.base_url or not api_key:
        log.error("set WEKNORA_BASE_URL and WEKNORA_INGEST_KEY (or WEKNORA_API_KEY)")
        return 2
    try:
        report = asyncio.run(_main_async(args, api_key))
    except (IngestError, UpstreamError, ValueError) as exc:
        log.error("ingest failed: %s", exc)
        return 1
    for src in report.missing_locators:
        log.warning("%s: chunks without text source_locators; citations fall back to text search", src)
    for src in report.metadata_pending:
        log.warning("%s: still finalizing; title/custom_metadata not applied (re-run later)", src)
    for src, reason in report.failed.items():
        log.error("%s: %s", src, reason)
    log.info(
        "uploaded=%d reused=%d adopted=%d retired=%d failed=%d",
        len(report.uploaded),
        len(report.reused),
        len(report.adopted),
        len(report.retired),
        len(report.failed),
    )
    return 0 if report.ok else 1


if __name__ == "__main__":
    sys.exit(main())
