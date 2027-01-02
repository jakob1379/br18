"""Send the questions through the BFF's /api/chat and store a results file for grade.py.

BFF_URL=http://127.0.0.1:8787 python eval/run.py --out build/eval/results.json

BFF_ORIGIN (default: BFF_URL) must be in the BFF's ALLOWED_ORIGINS. The BFF's rate limits apply;
raise RATE_PER_MIN and RATE_PER_DAY for a run.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
import time
from pathlib import Path
from typing import Any

import httpx

from legalbot.weknora import SSEParser

QUESTIONS = Path(__file__).with_name("questions.json")
MAX_WAIT_S, ATTEMPTS, LIMIT_S = 120, 5, 180


async def ask(client: httpx.AsyncClient, question: str, origin: str) -> dict[str, Any]:
    """One fresh conversation: ``{answer, citations, seconds, error}``."""
    body = {"message": question, "conversation": None}
    for attempt in range(1, ATTEMPTS + 1):
        started = time.monotonic()
        record: dict[str, Any] = {"answer": "", "citations": [], "error": None}
        try:
            async with (
                asyncio.timeout(LIMIT_S),
                client.stream("POST", "/api/chat", json=body, headers={"origin": origin}) as response,
            ):
                if response.status_code != 200:
                    wait = int(response.headers.get("retry-after", 0))
                    if response.status_code == 429 and 0 < wait <= MAX_WAIT_S and attempt < ATTEMPTS:
                        await asyncio.sleep(wait)
                        continue
                    record["error"] = f"HTTP {response.status_code}"
                else:
                    await _read(response, record)
        except TimeoutError:
            record["error"] = "timeout"
        except httpx.HTTPError as exc:
            record["error"] = type(exc).__name__
        record["seconds"] = round(time.monotonic() - started, 2)
        break
    return record


async def _read(response: httpx.Response, record: dict[str, Any]) -> None:
    parser = SSEParser()
    async for chunk in response.aiter_bytes():
        for event in parser.feed(chunk):
            data = json.loads(event.data)
            if event.event == "delta":
                record["answer"] += data["text"]
            elif event.event == "citation":
                record["citations"].append(data)
            elif event.event == "done":
                record["answer"], record["citations"] = data["answer"], data["citations"]
                return
            elif event.event == "error":
                record["error"] = data["message"]
                return
    record["error"] = "stream ended without done"


async def run(client: httpx.AsyncClient, cases: list[dict[str, Any]], origin: str, out: Path) -> None:
    config = await client.get("/api/config")
    config.raise_for_status()
    results: dict[str, Any] = {"site_url": config.json()["site_url"], "results": []}
    out.parent.mkdir(parents=True, exist_ok=True)
    for case in cases:
        record = {"id": case["id"], **await ask(client, case["question"], origin)}
        results["results"].append(record)
        # written after every answer so that an interrupted run keeps what the model already produced
        out.write_text(json.dumps(results, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(case["id"], record["error"] or "ok", f"{record['seconds']}s", file=sys.stderr)


async def amain(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--questions", type=Path, default=QUESTIONS)
    args = parser.parse_args(argv)
    url = os.environ["BFF_URL"].rstrip("/")
    cases = json.loads(args.questions.read_text(encoding="utf-8"))
    async with httpx.AsyncClient(base_url=url, timeout=300) as client:
        await run(client, cases, os.environ.get("BFF_ORIGIN", url), args.out)


if __name__ == "__main__":
    asyncio.run(amain())
