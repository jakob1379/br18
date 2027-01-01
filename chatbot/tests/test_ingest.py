"""Tests for legalbot.ingest against an in-memory WeKnora fake (httpx.MockTransport)."""

from __future__ import annotations

import hashlib
import itertools
import json
import re
from email.parser import BytesParser
from email.policy import HTTP
from pathlib import Path
from typing import Any

import httpx
import pytest

from legalbot import ingest
from legalbot.anchors import AnchorStore
from legalbot.ingest import IngestError, Ingestor, IngestReport, custom_metadata, read_front_matter
from legalbot.weknora import UpstreamError, WeKnoraClient

SITE = "https://docs.example/"
KB = "kb-1"


def make_page(src: str, text: str, title: str = "Title") -> dict[str, Any]:
    stem = src.removesuffix(".md").removesuffix("index").rstrip("/")
    return {
        "src": src,
        "page_url": f"{stem}/" if stem else "",
        "title": title,
        "upload_name": src,
        "text": text,
        "sha256": hashlib.sha256(text.encode()).hexdigest(),
        "sections": [{"id": "", "level": 1, "title": title, "start": 0, "end": len(text)}],
    }


def anchor_map(*pages: dict[str, Any]) -> dict[str, Any]:
    return {
        "version": 1,
        "site_url": SITE,
        "built_at": "2026-12-18T00:00:00Z",
        "pages": list(pages),
    }


def parse_multipart(request: httpx.Request) -> dict[str, tuple[str | None, bytes]]:
    head = f"Content-Type: {request.headers['content-type']}\r\n\r\n".encode()
    message = BytesParser(policy=HTTP).parsebytes(head + request.content)
    parts: dict[str, tuple[str | None, bytes]] = {}
    for part in message.iter_parts():
        name, payload = part.get_param("name", header="content-disposition"), part.get_payload(decode=True)
        assert isinstance(name, str) and isinstance(payload, bytes)
        parts[name] = (part.get_filename(), payload)
    return parts


class FakeWeKnora:
    """Implements the ingest endpoints with WeKnora's wire shapes and dedup rules."""

    def __init__(self, *, polls_until_done: int = 1, locators: bool = True) -> None:
        self.knowledge: dict[str, dict[str, Any]] = {}
        self.calls: list[tuple[str, str]] = []
        self.polls_until_done = polls_until_done
        self.locators = locators
        self.fail_parse: set[str] = set()  # upload names whose parse fails
        self.refuse: dict[str, int] = {}  # upload name -> HTTP status of the upload
        self._ids = (f"k{i}" for i in itertools.count(1))
        self._polls: dict[str, int] = {}

    def __call__(self, request: httpx.Request) -> httpx.Response:
        path = request.url.path.removeprefix("/api/v1")
        self.calls.append((request.method, path))
        route = (request.method, path)
        if route == ("GET", f"/knowledge-bases/{KB}"):
            return self._ok({"id": KB})
        if route == ("POST", f"/knowledge-bases/{KB}/knowledge/file"):
            return self._upload(request)
        if route == ("POST", "/knowledge/batch-delete"):
            body = json.loads(request.content)
            if any(i not in self.knowledge for i in body["ids"]):
                return httpx.Response(400, json={"success": False})
            for kid in body["ids"]:
                del self.knowledge[kid]
            return self._ok({"task_id": "t"})
        if m := re.fullmatch(r"/knowledge/([\w-]+)", path):
            return self._knowledge(request, m.group(1))
        if m := re.fullmatch(r"/chunks/([\w-]+)", path):
            text_loc = [{"type": "text", "start": 0, "end": 4, "quote": "x"}] if self.locators else []
            return self._ok([{"id": f"c-{m.group(1)}", "source_locators": text_loc}])
        return httpx.Response(404, json={"success": False})

    @staticmethod
    def _ok(data: Any, status: int = 200) -> httpx.Response:
        if isinstance(data, dict):  # private "_" fields are test bookkeeping, not wire data
            data = {k: v for k, v in data.items() if not k.startswith("_")}
        return httpx.Response(status, json={"success": True, "data": data})

    def _upload(self, request: httpx.Request) -> httpx.Response:
        form = parse_multipart(request)
        content = form["file"][1]
        md5 = hashlib.md5(content).hexdigest()
        for k in self.knowledge.values():
            if k["file_hash"] == md5 and k["parse_status"] not in ("failed", "deleting"):
                public = {key: v for key, v in k.items() if not key.startswith("_")}
                return httpx.Response(
                    409,
                    json={
                        "success": False,
                        "code": "duplicate_file",
                        "message": "dup",
                        "data": public,
                    },
                )
        assert form["channel"][1] == b"api"
        assert json.loads(form["process_config"][1]) == {"summary_enabled": False}
        name = form["fileName"][1].decode()
        if name in self.refuse:
            return httpx.Response(self.refuse[name], json={"success": False})
        kid = next(self._ids)
        self.knowledge[kid] = {
            "id": kid,
            "file_hash": md5,
            "file_name": name.rsplit("/", 1)[-1],
            "metadata": json.loads(form["metadata"][1]),
            "parse_status": "pending",
            "title": name.rsplit("/", 1)[-1],
            "custom_metadata": {},
            "_name": name,
            "_text": content,
        }
        return self._ok(self.knowledge[kid])

    def _knowledge(self, request: httpx.Request, kid: str) -> httpx.Response:
        k = self.knowledge.get(kid)
        if k is None:
            return httpx.Response(404, json={"success": False})
        if request.method == "GET":
            self._polls[kid] = self._polls.get(kid, 0) + 1
            if k["parse_status"] in ("pending", "processing") and self._polls[kid] >= self.polls_until_done:
                k["parse_status"] = "failed" if k["_name"] in self.fail_parse else "completed"
            elif k["parse_status"] == "pending":
                k["parse_status"] = "processing"
            return self._ok(k)
        if request.method == "PUT":
            assert k["parse_status"] == "completed", "metadata must only be written once parsed"
            body = json.loads(request.content)
            k.update({key: body[key] for key in ("title", "description", "custom_metadata") if key in body})
            return self._ok(k)
        if request.method == "DELETE":
            del self.knowledge[kid]
            return self._ok({"task_id": "t"})
        return httpx.Response(405)


class UnpollableUploads(FakeWeKnora):
    """Once ``unpollable`` is set, polling a newly uploaded id always fails with 502."""

    def __init__(self) -> None:
        super().__init__()
        self.unpollable = False
        self._new: set[str] = set()

    def __call__(self, request: httpx.Request) -> httpx.Response:
        kid = request.url.path.rsplit("/", 1)[-1]
        if self.unpollable and request.method == "GET" and kid in self._new:
            return httpx.Response(502, json={"success": False})
        response = super().__call__(request)
        if self.unpollable and request.url.path.endswith("/knowledge/file"):
            self._new.add(response.json()["data"]["id"])
        return response


async def no_sleep(_: float) -> None:
    return None


async def run(
    fake: FakeWeKnora, amap: dict[str, Any], previous: dict[str, Any] | None = None, docs: Path | None = None
) -> tuple[dict[str, Any], IngestReport]:
    async with WeKnoraClient(
        "http://weknora:8080", "ingest-key", transport=httpx.MockTransport(fake)
    ) as client:
        return await Ingestor(client, KB, docs_dir=docs, sleep=no_sleep).run(amap, previous)


MSA = make_page("contracts/msa.md", "# Master Services Agreement\n\n## § 9.2 Cap {#s9-2}\n\nCap.\n", "MSA")
NDA = make_page("contracts/nda/index.md", "# Mutual NDA\n\nConfidential.\n", "NDA")


class TestIngest:
    async def test_first_run_uploads_polls_and_sets_metadata(self, tmp_path: Path) -> None:
        docs = tmp_path / "docs"
        (docs / "contracts").mkdir(parents=True)
        (docs / "contracts/msa.md").write_text(
            "---\ntitle: MSA\ndocument_type: Master Services Agreement\njurisdiction: DK\n"
            "effective_date: 2026-01-01\nsecret_note: internal\n---\n" + MSA["text"]
        )
        fake = FakeWeKnora(polls_until_done=3)
        store, report = await run(fake, anchor_map(MSA, NDA), docs=docs)

        assert report.ok and sorted(report.uploaded) == [MSA["src"], NDA["src"]]
        assert store["version"] == 1 and store["kb_id"] == KB and store["site_url"] == SITE
        assert store["pages"] == {MSA["src"]: MSA, NDA["src"]: NDA}
        by_src = {v["src"]: (k, v) for k, v in store["knowledge"].items()}
        msa_id, msa_entry = by_src[MSA["src"]]
        assert msa_entry == {"src": MSA["src"], "sha256": MSA["sha256"]}
        msa = fake.knowledge[msa_id]
        assert msa["_text"] == MSA["text"].encode()
        assert msa["_name"] == "contracts/msa.md"
        assert msa["metadata"] == {
            "page_url": "contracts/msa/",
            "url": "https://docs.example/contracts/msa/",
            "src": MSA["src"],
            "sha256": MSA["sha256"],
            "map_ver": "2026-12-18T00:00:00Z",
        }
        assert msa["title"] == "MSA"
        assert msa["custom_metadata"] == {
            "document_type": "Master Services Agreement",
            "jurisdiction": "DK",
            "effective_date": "2026-01-01",
        }

    async def test_unchanged_rerun_reuses_everything(self) -> None:
        fake = FakeWeKnora()
        store, _ = await run(fake, anchor_map(MSA, NDA))
        fake.calls.clear()
        store2, report = await run(fake, anchor_map(MSA, NDA), store)
        assert sorted(report.reused) == [MSA["src"], NDA["src"]] and not report.uploaded
        assert store2["knowledge"] == store["knowledge"]
        assert not any(path.endswith("/knowledge/file") for _, path in fake.calls)

    async def test_changed_page_uploads_new_then_retires_old(self) -> None:
        fake = FakeWeKnora()
        store, _ = await run(fake, anchor_map(MSA))
        (old_id,) = store["knowledge"]
        changed = make_page(MSA["src"], MSA["text"] + "\nAmended.\n", "MSA")
        store2, report = await run(fake, anchor_map(changed), store)

        assert report.uploaded == [MSA["src"]] and report.retired == [MSA["src"]]
        assert store2["knowledge"][old_id] == {
            "src": MSA["src"],
            "sha256": MSA["sha256"],
            "retired": True,
        }
        (new_id,) = [k for k, v in store2["knowledge"].items() if not v.get("retired")]
        assert store2["knowledge"][new_id]["sha256"] == changed["sha256"]
        assert old_id not in fake.knowledge and new_id in fake.knowledge
        assert store2["pages"][MSA["src"]]["sha256"] == changed["sha256"]

    async def test_removed_page_is_batch_deleted_and_kept_retired(self) -> None:
        fake = FakeWeKnora()
        store, _ = await run(fake, anchor_map(MSA, NDA))
        nda_id = next(k for k, v in store["knowledge"].items() if v["src"] == NDA["src"])
        store2, report = await run(fake, anchor_map(MSA), store)
        assert report.retired == [NDA["src"]]
        assert store2["knowledge"][nda_id]["retired"] is True
        assert store2["pages"][NDA["src"]] == NDA  # kept so the retired id still resolves
        assert nda_id not in fake.knowledge
        assert ("POST", "/knowledge/batch-delete") in fake.calls

    async def test_store_written_after_a_removal_loads_in_the_bff(self, tmp_path: Path) -> None:
        fake = FakeWeKnora()
        store, _ = await run(fake, anchor_map(MSA, NDA))
        nda_id = next(k for k, v in store["knowledge"].items() if v["src"] == NDA["src"])
        store2, _ = await run(fake, anchor_map(MSA), store)
        path = tmp_path / "anchor_store.json"
        ingest.write_json_atomic(path, store2)
        loaded = AnchorStore.load(path)
        assert loaded.page_for_knowledge(nda_id) == NDA

    async def test_retired_entry_without_any_known_page_is_dropped(self) -> None:
        previous = {
            "version": 1,
            "kb_id": KB,
            "knowledge": {"z9": {"src": "gone.md", "sha256": "x", "retired": True}},
            "pages": {},
        }
        store, report = await run(FakeWeKnora(), anchor_map(MSA), previous)
        assert report.ok and "z9" not in store["knowledge"]

    async def test_renamed_page_keeps_its_adopted_knowledge(self) -> None:
        fake = FakeWeKnora()
        store, _ = await run(fake, anchor_map(MSA))
        (kid,) = store["knowledge"]
        moved = make_page("contracts/master-services.md", MSA["text"], "MSA")
        store2, report = await run(fake, anchor_map(moved), store)
        assert report.ok and report.adopted == [moved["src"]] and report.retired == []
        assert store2["knowledge"] == {kid: {"src": moved["src"], "sha256": moved["sha256"]}}
        assert kid in fake.knowledge
        assert ("POST", "/knowledge/batch-delete") not in fake.calls

    async def test_swapped_text_keeps_the_adopted_knowledge(self) -> None:
        fake = FakeWeKnora()
        a = make_page("a.md", "# A\n\nalpha text\n", "A")
        b = make_page("b.md", "# B\n\nbravo text\n", "B")
        store, _ = await run(fake, anchor_map(a, b))
        ids = {v["src"]: k for k, v in store["knowledge"].items()}
        a2 = make_page("a.md", b["text"], "A")  # a now carries b's old text
        b2 = make_page("b.md", "# B\n\nbravo v2\n", "B")
        store2, report = await run(fake, anchor_map(a2, b2), store)
        assert report.ok
        active = {v["src"]: k for k, v in store2["knowledge"].items() if not v.get("retired")}
        assert active["a.md"] == ids["b.md"] and active["b.md"] not in ids.values()
        assert set(active.values()) <= set(fake.knowledge)
        assert store2["knowledge"][ids["a.md"]]["retired"] is True
        assert ids["a.md"] not in fake.knowledge

    async def test_retired_but_already_gone_is_not_batch_deleted(self) -> None:
        fake = FakeWeKnora()
        store, _ = await run(fake, anchor_map(MSA, NDA))
        nda_id = next(k for k, v in store["knowledge"].items() if v["src"] == NDA["src"])
        del fake.knowledge[nda_id]  # deleted out of band
        _, report = await run(fake, anchor_map(MSA), store)
        assert report.ok and ("POST", "/knowledge/batch-delete") not in fake.calls

    async def test_duplicate_with_matching_sha_is_adopted(self) -> None:
        fake = FakeWeKnora()
        store, _ = await run(fake, anchor_map(MSA))
        (kid,) = store["knowledge"]
        store2, report = await run(fake, anchor_map(MSA), None)  # store lost
        assert report.adopted == [MSA["src"]]
        assert list(store2["knowledge"]) == [kid]

    async def test_foreign_duplicate_is_an_error(self) -> None:
        fake = FakeWeKnora()
        fake.knowledge["kx"] = {
            "id": "kx",
            "file_hash": hashlib.md5(MSA["text"].encode()).hexdigest(),
            "metadata": None,
            "parse_status": "completed",
        }
        with pytest.raises(IngestError, match="outside this tool"):
            await run(fake, anchor_map(MSA))

    async def test_failed_parse_keeps_old_version_active(self) -> None:
        fake = FakeWeKnora()
        store, _ = await run(fake, anchor_map(MSA))
        (old_id,) = store["knowledge"]
        fake.fail_parse.add(MSA["upload_name"])
        changed = make_page(MSA["src"], MSA["text"] + "\nBroken.\n", "MSA")
        store2, report = await run(fake, anchor_map(changed), store)
        assert report.failed == {MSA["src"]: "parse_status=failed"} and not report.ok
        assert store2["knowledge"] == {old_id: {"src": MSA["src"], "sha256": MSA["sha256"]}}
        assert list(fake.knowledge) == [old_id]  # the failed upload was cleaned up

    async def test_fresh_upload_never_polled_is_failed_and_old_version_kept(self) -> None:
        fake = UnpollableUploads()
        store, _ = await run(fake, anchor_map(MSA))
        (old_id,) = store["knowledge"]
        fake.unpollable = True
        changed = make_page(MSA["src"], MSA["text"] + "\nMore.\n", "MSA")
        clock = [0.0]

        async def advance(delay: float) -> None:
            clock[0] += delay

        async with WeKnoraClient(
            "http://weknora:8080", "ingest-key", transport=httpx.MockTransport(fake)
        ) as client:
            store2, report = await Ingestor(
                client, KB, sleep=advance, clock=lambda: clock[0], poll_timeout=30
            ).run(anchor_map(changed), store)
        assert report.failed == {MSA["src"]: "parse_status=unknown"}
        assert store2["knowledge"] == {old_id: {"src": MSA["src"], "sha256": MSA["sha256"]}}
        assert old_id in fake.knowledge
        assert not any(method == "PUT" for method, _ in fake.calls[-3:])

    async def test_stopped_run_resumes_after_the_last_finished_batch(self) -> None:
        fake = FakeWeKnora()
        old, _ = await run(fake, anchor_map(make_page("p0.md", "# P0\n\nold\n")))
        (old_id,) = old["knowledge"]
        pages = [make_page(f"p{i}.md", f"# P{i}\n\ntext {i}\n") for i in range(5)]
        fake.refuse["p4.md"] = 503
        saved: list[str] = []

        def ingestor(client: WeKnoraClient) -> Ingestor:
            return Ingestor(
                client,
                KB,
                batch_size=2,
                checkpoint=lambda store: saved.append(json.dumps(store, sort_keys=True)),
                sleep=no_sleep,
            )

        async with WeKnoraClient(
            "http://weknora:8080", "ingest-key", transport=httpx.MockTransport(fake)
        ) as client:
            with pytest.raises(UpstreamError):
                await ingestor(client).run(anchor_map(*pages), old)
            assert len(saved) == 2 and old_id in fake.knowledge
            fake.refuse.clear()
            fake.calls.clear()
            store, report = await ingestor(client).run(anchor_map(*pages), json.loads(saved[-1]))
        assert report.ok and report.uploaded == ["p4.md"]
        assert len(report.reused) + len(report.adopted) == 4
        assert old_id not in fake.knowledge and store["knowledge"][old_id]["retired"] is True
        assert len(fake.knowledge) == 5

    async def test_poll_timeout_counts_per_batch(self) -> None:
        fake = FakeWeKnora(polls_until_done=4)
        pages = [make_page(f"p{i}.md", f"# P{i}\n\ntext {i}\n") for i in range(6)]
        clock = [0.0]

        async def advance(delay: float) -> None:
            clock[0] += delay

        async with WeKnoraClient(
            "http://weknora:8080", "ingest-key", transport=httpx.MockTransport(fake)
        ) as client:
            _, report = await Ingestor(
                client, KB, batch_size=2, poll_timeout=10, sleep=advance, clock=lambda: clock[0]
            ).run(anchor_map(*pages), None)
        assert report.ok and len(report.uploaded) == 6 and clock[0] > 10

    async def test_refused_file_is_reported_and_the_rest_goes_on(self) -> None:
        fake = FakeWeKnora()
        fake.refuse[MSA["upload_name"]] = 400
        store, report = await run(fake, anchor_map(MSA, NDA))
        assert list(report.failed) == [MSA["src"]] and report.uploaded == [NDA["src"]]
        assert [entry["src"] for entry in store["knowledge"].values()] == [NDA["src"]]

    async def test_identical_texts_are_refused_before_any_upload(self) -> None:
        fake = FakeWeKnora()
        with pytest.raises(IngestError, match="identical text"):
            await run(fake, anchor_map(MSA, make_page("copy.md", MSA["text"])))
        assert fake.calls == []

    async def test_act_of_a_law_text_is_model_visible(self) -> None:
        fake = FakeWeKnora()
        act = {"short_title": "Forvaltningsloven", "number": "LBK nr. 433", "date": "2014-04-22"}
        await run(fake, anchor_map({**MSA, "act": act}))
        (knowledge,) = fake.knowledge.values()
        assert knowledge["custom_metadata"] == act

    async def test_missing_locators_are_reported(self) -> None:
        _, report = await run(FakeWeKnora(locators=False), anchor_map(MSA))
        assert report.missing_locators == [MSA["src"]]

    async def test_rejects_map_whose_sha_does_not_match_text(self) -> None:
        bad = dict(MSA, sha256="0" * 64)
        with pytest.raises(IngestError, match="sha256"):
            await run(FakeWeKnora(), anchor_map(bad))

    async def test_store_from_other_kb_is_kept_retired_and_untouched(self) -> None:
        fake = FakeWeKnora()
        previous = {
            "version": 1,
            "kb_id": "kb-old",
            "knowledge": {"z1": {"src": MSA["src"], "sha256": "x"}},
        }
        store, report = await run(fake, anchor_map(MSA), previous)
        assert store["knowledge"]["z1"]["retired"] is True
        assert report.uploaded == [MSA["src"]] and report.retired == []


def test_front_matter_and_custom_metadata(tmp_path: Path) -> None:
    path = tmp_path / "a.md"
    path.write_text("---\ntype: Policy\neffective: 2025-05-01\nversion: 3\ndraft: true\n---\n# A\n")
    front = read_front_matter(path)
    assert custom_metadata(front) == {
        "document_type": "Policy",
        "effective_date": "2025-05-01",
        "version": "3",
    }
    path.write_text("# No front matter\n")
    assert read_front_matter(path) == {}


DOCS = Path(__file__).resolve().parents[1] / "docs-site" / "docs"


@pytest.mark.parametrize("src", sorted(p.relative_to(DOCS).as_posix() for p in DOCS.rglob("*.md")), ids=str)
def test_every_corpus_page_has_model_visible_metadata(src: str) -> None:
    """The system prompt tells the model to take type and dates from this metadata."""
    meta = custom_metadata(read_front_matter(DOCS / src))
    assert meta.get("document_type") and meta.get("language") in ("en", "da")
    if src.startswith(("contracts/msa", "amendments/")):
        assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", meta["effective_date"])


def test_cli_writes_store_atomically(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    fake = FakeWeKnora()
    real_client = WeKnoraClient

    def client_factory(base_url: str, api_key: str) -> WeKnoraClient:
        assert api_key == "ingest-key"
        return real_client(base_url, api_key, transport=httpx.MockTransport(fake))

    monkeypatch.setattr(ingest, "WeKnoraClient", client_factory)
    monkeypatch.setenv("WEKNORA_BASE_URL", "http://weknora:8080")
    monkeypatch.setenv("WEKNORA_INGEST_KEY", "ingest-key")
    amap_path, store_path = tmp_path / "anchor_map.json", tmp_path / "out" / "anchor_store.json"
    amap_path.write_text(json.dumps(anchor_map(MSA)))

    assert ingest.main(["--anchor-map", str(amap_path), "--store", str(store_path), "--kb", KB]) == 0
    store = json.loads(store_path.read_text())
    assert store["pages"][MSA["src"]]["sha256"] == MSA["sha256"]
    assert [p.name for p in store_path.parent.iterdir()] == ["anchor_store.json"]


def test_cli_requires_credentials(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    for key in ("WEKNORA_BASE_URL", "WEKNORA_INGEST_KEY", "WEKNORA_API_KEY"):
        monkeypatch.delenv(key, raising=False)
    args = [
        "--anchor-map",
        str(tmp_path / "m.json"),
        "--store",
        str(tmp_path / "s.json"),
        "--kb",
        KB,
    ]
    assert ingest.main(args) == 2
