"""The vendored Deep Chat bundle is exactly the pinned npm release, and still has the properties the
glue (docs-site/docs/assets/legalbot-chat.mjs) is written against."""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
VENDOR = ROOT / "docs-site" / "docs" / "assets" / "vendor" / "deep-chat"
BUNDLE = VENDOR / "deepChat.bundle.mjs"
GLUE = ROOT / "docs-site" / "docs" / "assets" / "legalbot-chat.mjs"
SHA256 = "6844eaf354e19d50dcdd8ee78968d6ae32ccd4b9f15a883902d60e93d69caf84"


def _version() -> dict[str, Any]:
    data: dict[str, Any] = json.loads((VENDOR / "VERSION.json").read_text(encoding="utf-8"))
    return data


def test_bundle_matches_pinned_sha256() -> None:
    data = BUNDLE.read_bytes()
    assert hashlib.sha256(data).hexdigest() == SHA256
    assert _version()["sha256"] == SHA256
    assert _version()["bytes"] == len(data)


def test_version_metadata() -> None:
    meta = _version()
    assert (meta["name"], meta["version"], meta["license"]) == ("deep-chat", "2.5.1", "MIT")
    assert re.fullmatch(r"sha512-[A-Za-z0-9+/]{86}==", meta["integrity"])
    assert meta["upstream"].startswith("https://github.com/")


def test_license_notices_cover_inlined_packages() -> None:
    notices = (VENDOR / "LICENSE").read_text(encoding="utf-8")
    for package in (
        "deep-chat 2.5.1",
        "remarkable 2.0.1",
        "@microsoft/fetch-event-source 2.0.1",
        "speech-to-element 2.0.0",
        'highlight.js "a11y-dark" theme',
    ):
        assert package in notices
    assert notices.count("Permission is hereby granted") >= 3
    # BSD-3-Clause (highlight.js theme): the notice, the three conditions and the disclaimer must
    # travel with the redistributed source, not just a link to them.
    for text in (
        "Copyright (c) 2006, Ivan Sagalaev.",
        "Redistributions of source code must retain the above copyright notice",
        "Redistributions in binary form must reproduce the above copyright notice",
        "Neither the name of the copyright holder nor the names of its",
        'THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS"',
    ):
        assert text in notices


def test_link_validation_is_still_disabled_upstream() -> None:
    """Deep Chat replaces remarkable's protocol check with ``validateLink=()=>!0``, so a
    ``javascript:`` link in markdown renders as a live link. The glue escapes all model text for
    that reason. If this fails, upstream changed the link policy: re-evaluate (and maybe simplify)
    the glue, then update this test."""
    assert "validateLink=()=>!0" in BUNDLE.read_text(encoding="utf-8")


def test_dynamic_code_sinks_are_pinned() -> None:
    """The production CSP has no 'unsafe-eval', so dynamic code would fail at runtime on the docs
    site - but a third-party page embedding the widget may have no CSP at all. The bundle has no
    ``eval`` and exactly one ``new Function``: Deep Chat's attribute-to-property parser turns a
    function-typed HTML *attribute* on <deep-chat> into code (``function:t=>new Function(...)``).
    The glue therefore only ever sets *properties* on <deep-chat> (plus a literal aria-label
    attribute). A new sink in an upstream bump must be reviewed before the pin is changed."""
    source = BUNDLE.read_text(encoding="utf-8")
    assert not re.search(r"(?<![\w$])eval\s*\(", source)
    assert len(re.findall(r"\bnew\s+Function\b", source)) == 1
    assert len(re.findall(r"(?<![\w$.])Function\s*\(", source)) == 1  # the same call
    assert "function:t=>new Function(`return ${t}`)()" in source
    assert not re.search(r"setTimeout\(\s*[\"'`]|setInterval\(\s*[\"'`]", source)

    glue = GLUE.read_text(encoding="utf-8")
    calls = re.findall(r"\bchat\.(setAttribute|setAttributeNS|toggleAttribute)\(([^,)]*)", glue)
    assert calls == [("setAttribute", '"aria-label"')], calls
    assert not re.search(r"\bchat\.attributes\b|<deep-chat\s", glue)


def test_google_fonts_only_as_fallback_and_markdown_html_off() -> None:
    source = BUNDLE.read_text(encoding="utf-8")
    # The bundle falls back to Inter from Google Fonts unless chatStyle.fontFamily is set; the
    # glue always sets it (asserted here statically and in the browser by tests/widget/smoke.mjs).
    assert "fonts.googleapis.com" in source
    glue = GLUE.read_text(encoding="utf-8")
    assert re.search(r"fontFamily:\s*\"inherit\"", glue)
    assert "typographer: false" in glue
    assert not re.search(r"\bhtml\s*:\s*true", glue), "remarkable html must stay off"


def test_vendor_files_are_not_git_ignored() -> None:
    """The bundle must be committable (the repo-level .gitignore has broad patterns)."""
    names = [str(p.relative_to(ROOT)) for p in sorted(VENDOR.iterdir())]
    result = subprocess.run(
        ["git", "check-ignore", "--no-index", *names], cwd=ROOT, capture_output=True, text=True, check=False
    )
    if result.returncode == 128:  # not a git checkout (e.g. a source tarball)
        return
    assert result.stdout.strip() == "", f"ignored vendor files: {result.stdout}"
