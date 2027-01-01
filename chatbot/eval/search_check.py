"""Is the expected section among WeKnora's top 5 and top 20 search hits? No chat model is called.

WEKNORA_BASE_URL=... WEKNORA_API_KEY=... python eval/search_check.py --anchor-store build/anchor_store.json
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
from pathlib import Path
from typing import Any

import httpx

from legalbot.anchors import AnchorStore, section_extent

QUESTIONS = Path(__file__).with_name("questions.json")
TOP = (5, 20)


def covers(store: AnchorStore, hit: dict[str, Any], doc: str, section_id: str) -> bool:
    """The hit is from ``doc`` and holds a real part of the section with its subsections, not just
    the chunk overlap."""
    page = store.page_for_knowledge(hit["knowledge_id"])
    if page is None or not page["page_url"].endswith(f"dok/{doc}/"):
        return False
    section = next((s for s in page["sections"] if s["id"] == section_id), None)
    if section is None:
        return False
    first, last = section_extent(page, section)
    start, end = hit["start_at"], hit["end_at"]
    # the offsets are those of the child chunk that matched; the content is its parent's
    content = hit.get("content", "")
    parent = page["text"].rfind(content, 0, start + len(content)) if content else -1
    if parent >= 0:
        start, end = parent, parent + len(content)
    overlap = min(last, end) - max(first, start)
    return overlap >= min((last - first) / 2, (end - start) / 5)


async def check(
    client: httpx.AsyncClient, store: AnchorStore, cases: list[dict[str, Any]]
) -> list[tuple[str, int | None]]:
    """``(question id, 1-based rank of the first hit with the expected section or None)``."""
    ranks: list[tuple[str, int | None]] = []
    for case in cases:
        if case["type"] != "answerable":
            continue
        response = await client.post(
            "/api/v1/knowledge-search",
            json={"query": case["question"], "knowledge_base_ids": [store.kb_id], "match_count": max(TOP)},
        )
        response.raise_for_status()
        hits = response.json()["data"] or []
        rank = next(
            (n for n, hit in enumerate(hits, 1) if covers(store, hit, case["doc"], case["anchors"][0])),
            None,
        )
        ranks.append((case["id"], rank))
    return ranks


def report(ranks: list[tuple[str, int | None]]) -> str:
    lines = [
        f"{qid}  " + "  ".join(f"top{k}={'yes' if rank and rank <= k else 'no'}" for k in TOP)
        for qid, rank in ranks
    ]
    totals = (f"top{k} {sum(bool(r and r <= k) for _, r in ranks)}/{len(ranks)}" for k in TOP)
    return "\n".join([*lines, "  ".join(totals)])


async def amain(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--anchor-store", type=Path, default=os.environ.get("ANCHOR_STORE"))
    parser.add_argument("--questions", type=Path, default=QUESTIONS)
    args = parser.parse_args(argv)
    if args.anchor_store is None:
        parser.error("give --anchor-store or set ANCHOR_STORE")
    store = AnchorStore.load(args.anchor_store)
    cases = json.loads(args.questions.read_text(encoding="utf-8"))
    async with httpx.AsyncClient(
        base_url=os.environ["WEKNORA_BASE_URL"].rstrip("/"),
        headers={"X-API-Key": os.environ.get("WEKNORA_API_KEY", "")},
        timeout=60,
    ) as client:
        print(report(await check(client, store, cases)))


if __name__ == "__main__":
    sys.exit(asyncio.run(amain()))
