"""Ask a running BFF the golden questions and assert each answer cites the expected sections.

Usage (from ``chatbot``, against a BFF backed by a real model)::

    python scripts/eval_golden.py --bff-url http://127.0.0.1:8787 --origin http://localhost:8000 \\
        --site-url http://localhost:8000/ --site-dir docs-site/site [--golden tests/golden.json]

Every question is asked in a fresh conversation over ``POST /api/chat``. The stream must pass
all ``check_stream.py sse`` checks and cite every anchor listed for the question. Prints one
line per question; exit status 0 when all pass, 1 otherwise. Standard library only.
"""

from __future__ import annotations

import argparse
import json
import sys
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from check_stream import CheckFailed, SiteIndex, check_sse

__all__ = ["GoldenQuestion", "ask_bff", "evaluate", "load_golden"]

DEFAULT_GOLDEN = Path(__file__).resolve().parents[1] / "tests" / "golden.json"


@dataclass(frozen=True, slots=True)
class GoldenQuestion:
    question: str
    anchors: tuple[str, ...]


def load_golden(path: Path) -> list[GoldenQuestion]:
    """Read ``{"questions": [{"question": ..., "anchors": [...]}, ...]}``."""
    raw: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    return [GoldenQuestion(q["question"], tuple(q["anchors"])) for q in raw["questions"]]


def ask_bff(bff_url: str, origin: str, timeout: float = 180.0) -> Callable[[str], str]:
    """A function that asks ``bff_url`` one question and returns the raw SSE body."""

    def ask(question: str) -> str:
        request = urllib.request.Request(
            bff_url.rstrip("/") + "/api/chat",
            data=json.dumps({"message": question}).encode("utf-8"),
            method="POST",
            headers={"Content-Type": "application/json", "Origin": origin},
        )
        with urllib.request.urlopen(request, timeout=timeout) as response:
            body: bytes = response.read()
        return body.decode("utf-8")

    return ask


def evaluate(
    golden: list[GoldenQuestion], ask: Callable[[str], str], site: SiteIndex
) -> list[tuple[GoldenQuestion, str | None]]:
    """``(question, failure reason or None)`` for each golden question."""
    results: list[tuple[GoldenQuestion, str | None]] = []
    for item in golden:
        try:
            check_sse(ask(item.question), site, item.anchors)
        except CheckFailed as exc:
            results.append((item, str(exc)))
        else:
            results.append((item, None))
    return results


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    parser.add_argument("--bff-url", required=True, help="BFF base URL, e.g. http://127.0.0.1:8787")
    parser.add_argument("--origin", required=True, help="an Origin the BFF allows")
    parser.add_argument("--site-url", required=True, help="DOCS_SITE_URL the BFF was started with")
    parser.add_argument("--site-dir", required=True, type=Path, help="built Zensical site directory")
    parser.add_argument("--golden", type=Path, default=DEFAULT_GOLDEN, help="golden question file")
    args = parser.parse_args(argv)
    results = evaluate(
        load_golden(args.golden),
        ask_bff(args.bff_url, args.origin),
        SiteIndex(args.site_url, args.site_dir),
    )
    for item, failure in results:
        print(f"{'FAIL' if failure else 'OK  '} {item.question}" + (f"\n     {failure}" if failure else ""))
    failed = sum(failure is not None for _, failure in results)
    print(f"{len(results) - failed}/{len(results)} golden questions passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
