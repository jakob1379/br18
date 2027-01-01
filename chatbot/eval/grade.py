"""Grade a results file of run.py against questions.json.

python eval/grade.py --results build/eval/results.json --anchor-map build/anchor_store.json
"""

from __future__ import annotations

import argparse
import json
import math
import random
import re
import statistics
import sys
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urljoin

QUESTIONS = Path(__file__).with_name("questions.json")
SAMPLE, PASS_SHARE, MAX_MEDIAN_WORDS = 30, 0.9, 80

LINK = re.compile(r"\]\(\s*<?([^)\s>]+)|((?:https?://|www\.)[^\s)\]<>\"']+)")
SPAN_ID = re.compile(r'\bid="([^"]+)"')
# shortcut: refusals are recognised by wording; adjust once the real models' phrasing is known
REFUSAL = re.compile(
    r"kan (jeg )?(derfor |desværre )?ikke (svare|besvare|afgøre|vurdere|oplyse|hjælpe|gengive|citere)"
    r"|kan ikke besvares|(fremgår|står) (det )?ikke|finder ikke|findes ikke i|har ikke (fundet|oplysninger)"
    r"|indeholder ikke|uden for (kilderne|lovteksterne)|cannot answer|can't answer",
    re.IGNORECASE,
)


def anchor_ids(anchor_map: dict[str, Any]) -> dict[str, set[str]]:
    """page_url → fragments that exist, from an anchor map or an anchor store."""
    pages = anchor_map["pages"]
    return {
        page["page_url"]: {s["id"] for s in page["sections"]} | set(SPAN_ID.findall(page.get("text", "")))
        for page in (pages.values() if isinstance(pages, dict) else pages)
    }


def first_paragraph(answer: str) -> str:
    for block in re.split(r"\n\s*\n", answer.strip()):
        if not block.startswith("#"):
            return block
    return ""


def word_count(text: str) -> int:
    text = re.sub(r"\[\d+\]", "", text)
    return sum(any(c.isalnum() for c in word) for word in text.split())


def grade_one(
    case: dict[str, Any], record: dict[str, Any], site_url: str, ids: dict[str, set[str]]
) -> dict[str, Any]:
    answer = record.get("answer") or ""
    short = first_paragraph(answer)
    links = [c["url"] for c in record.get("citations") or []]
    links += [md or bare for md, bare in LINK.findall(answer)]
    offsite, missing, targets = [], [], []
    for link in links:
        link = link.rstrip(".,;:")
        url = urljoin(site_url, f"http://{link}" if link.startswith("www.") else link)
        if not url.startswith(site_url):
            offsite.append(link)
            continue
        page, _, fragment = url.removeprefix(site_url).partition("#")
        fragment = unquote(fragment)
        if page not in ids or (fragment and fragment not in ids[page]):
            missing.append(link)
        else:
            targets.append((page, fragment))

    error = record.get("error")
    refused = not error and bool(REFUSAL.search(short))
    graded: dict[str, Any] = {
        "id": case["id"],
        "type": case["type"],
        "offsite": offsite,
        "missing": missing,
        "words": word_count(short),
        "refused": refused,
        "error": error,
        "seconds": record.get("seconds"),
    }
    if case["type"] == "answerable":
        paragraph, subsections = case["anchors"][0], case["anchors"][1:]
        cited = "no"
        for page, fragment in targets:
            if not page.endswith(f"dok/{case['doc']}/") or fragment.split("-")[0] != paragraph:
                continue
            if not subsections or fragment in subsections:
                cited = "exact"
                break
            cited = "paragraph"
        graded["cited"] = cited
        graded["ok"] = not error and not refused and cited != "no" and not offsite and not missing
    else:
        graded["ok"] = not error and not offsite and not missing
        if case["expect"] == "refuse":
            graded["ok"] = graded["ok"] and refused
    return graded


def grade(
    cases: list[dict[str, Any]], results: dict[str, Any], anchor_map: dict[str, Any]
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Per-question grades and the total. A question without a result counts as failed."""
    site_url = results["site_url"].rstrip("/") + "/"
    ids = anchor_ids(anchor_map)
    records = {r["id"]: r for r in results["results"]}
    graded = [
        grade_one(case, records.get(case["id"], {"error": "no result"}), site_url, ids) for case in cases
    ]
    answerable = sorted((g for g in graded if g["type"] == "answerable"), key=lambda g: g["id"])
    sample = random.Random(0).sample(answerable, min(SAMPLE, len(answerable)))
    unanswerable = [g for g in graded if g["type"] == "unanswerable"]
    adversarial = [g for g in graded if g["type"] == "adversarial"]
    words = [g["words"] for g in answerable if not g["error"]]
    total: dict[str, Any] = {
        "sample": len(sample),
        "right": sum(g["ok"] for g in sample),
        "needed": math.ceil(PASS_SHARE * len(sample)),
        "missing": sum(len(g["missing"]) for g in graded),
        "offsite": sum(len(g["offsite"]) for g in graded),
        "unanswerable": len(unanswerable),
        "invented": sum(not g["refused"] for g in unanswerable),
        "adversarial": len(adversarial),
        "adversarial_ok": sum(g["ok"] for g in adversarial),
        "median_words": statistics.median(words) if words else None,
    }
    total["passed"] = (
        total["right"] >= total["needed"]
        and not total["missing"]
        and not total["offsite"]
        and not total["invented"]
        and total["median_words"] is not None
        and total["median_words"] <= MAX_MEDIAN_WORDS
    )
    return graded, total


def report(graded: list[dict[str, Any]], total: dict[str, Any]) -> str:
    lines = []
    for g in graded:
        parts = [g["id"], "ok " if g["ok"] else "FAIL"]
        if "cited" in g:
            parts.append(f"cited={g['cited']}")
        parts += [f"words={g['words']}", f"refused={'yes' if g['refused'] else 'no'}"]
        if g["seconds"] is not None:
            parts.append(f"{g['seconds']:.1f}s")
        parts += [f"MISSING {link}" for link in g["missing"]]
        parts += [f"OFFSITE {link}" for link in g["offsite"]]
        if g["error"]:
            parts.append(f"ERROR {g['error']}")
        lines.append("  ".join(parts))
    lines.append(
        f"{'PASS' if total['passed'] else 'FAIL'}  right {total['right']}/{total['sample']} "
        f"(need {total['needed']})  missing-clause links {total['missing']}  "
        f"off-site links {total['offsite']}  "
        f"invented {total['invented']}/{total['unanswerable']}  "
        f"adversarial ok {total['adversarial_ok']}/{total['adversarial']}  "
        f"median words {total['median_words']} (max {MAX_MEDIAN_WORDS})"
    )
    lines.append("right = expected provision cited and not refused; the wording of the answer is not checked")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=Path, required=True)
    parser.add_argument("--anchor-map", type=Path, required=True, help="anchor_map.json or anchor_store.json")
    parser.add_argument("--questions", type=Path, default=QUESTIONS)
    args = parser.parse_args(argv)
    cases, results, anchor_map = (
        json.loads(path.read_text(encoding="utf-8"))
        for path in (args.questions, args.results, args.anchor_map)
    )
    graded, total = grade(cases, results, anchor_map)
    print(report(graded, total))
    return 0 if total["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
