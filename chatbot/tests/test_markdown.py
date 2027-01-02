"""Tests for :mod:`legalbot.bff.markdown`: the streaming rewrite that keeps markdown renderers
from showing untrusted links."""

from __future__ import annotations

import itertools
import random
import re
from typing import Final

import pytest

from legalbot.bff.markdown import SafeMarkdown, citation_link

SITE: Final = "https://docs.example/"
CAP_URL: Final = f"{SITE}contracts/msa/#s9-2"

#: Inline-link syntax as a markdown renderer reads it on raw text, used to check what it would link.
LINK: Final = re.compile(r"""\[([^\]\n]+)\]\(([^)\s]+)(?:\s+"[^"&<>']*")?\)""")


def rendered_links(text: str) -> list[str]:
    """URLs a renderer would make clickable, after removing code spans."""
    return [m.group(2) for m in LINK.finditer(re.sub(r"`[^`\n]+`", "\x01", text))]


def rewrite(pieces: list[str], citations: dict[int, str] | None = None) -> str:
    markdown = SafeMarkdown(SITE)
    for n, url in (citations or {}).items():
        markdown.cite({"n": n, "url": url})
    return "".join(markdown.feed(piece) for piece in pieces) + markdown.flush()


class TestSafeMarkdown:
    @pytest.mark.parametrize(
        ("text", "expected"),
        [
            ("[docs](https://docs.example/a/#b)", "[docs](https://docs.example/a/#b)"),
            ('[docs](https://docs.example/a/ "t")', "[docs](https://docs.example/a/)"),
            ("[x](https://evil.example)", "x"),
            ("[x](https://docs.example.evil.com/)", "x"),
            ("[x](//evil.example)", "x"),
            ("[x](/relative)", "x"),
            ("[x](#frag)", "x"),
            ("[x](mailto:a@b)", "x"),
            ("[1](https://evil.example)", "1"),
            ("[1]", "[1]"),  # not an announced citation
            ("[a [b](https://evil.example) c](https://evil.example)", "a [b c] (https://evil.example)"),
            ("arr[0](x)", "arr0"),  # a non-URL target keeps only the label
            ("[]()", "[] ()"),
            ("[x](\x01https://evil.example)", "x"),
            ("ok\x00\x07 text", "ok text"),
            ("line [x\n](https://evil.example)", "line [x\n] (https://evil.example)"),
            ("`[x](https://evil.example)`", "`x`"),
        ],
    )
    def test_rewrites(self, text: str, expected: str) -> None:
        assert rewrite([text]) == expected
        assert all(url.startswith(SITE) for url in rendered_links(rewrite([text])))

    def test_citation_markers(self) -> None:
        cites = {1: CAP_URL, 2: f"{SITE}a_(b)/"}
        out = rewrite(["Capped", " [", "1", "]", ". Also [2][3] and [1](https://evil.example)."], cites)
        assert out == (
            f"Capped {citation_link(1, CAP_URL)}. Also [\uff3b2\uff3d]({SITE}a_%28b%29/)[3] and "
            f"{citation_link(1, CAP_URL)}(https://evil.example)."
        )
        assert rendered_links(out) == [CAP_URL, f"{SITE}a_%28b%29/", CAP_URL]
        for frames in (["fees[1](twelve months) apply"], ["fees[1]", "(twelve months) apply"]):
            assert rewrite(frames, cites) == f"fees{citation_link(1, CAP_URL)}(twelve months) apply"
        assert rewrite(["end [1"], cites) == "end [1"
        assert rewrite(["end [1]"], cites) == f"end {citation_link(1, CAP_URL)}"

    def test_rejected_citation_urls_get_no_link(self) -> None:
        markdown = SafeMarkdown(SITE)
        markdown.cite({"n": 1, "url": "https://evil.example/"})
        assert markdown.feed("x [1] y") + markdown.flush() == "x [1] y"

    def test_held_back_text_is_bounded(self) -> None:
        markdown = SafeMarkdown(SITE)
        assert markdown.feed("[" + "a" * 100) == ""
        assert markdown.feed("a" * 3000).startswith("[aaa")

    def test_links_never_become_images(self) -> None:
        assert rewrite(["![x](https://evil.example/p.png)"]) == "!x"
        assert rewrite(["see !", f"[d]({SITE}i.png)"]) == f"see ! [d]({SITE}i.png)"
        assert rewrite(["wow![1]"], {1: CAP_URL}) == f"wow! {citation_link(1, CAP_URL)}"

    def test_close_bracket_and_paren_in_separate_frames(self) -> None:
        assert rewrite(["[x", "\n", "y]", "(https://evil.example)"]) == "[x\ny] (https://evil.example)"
        assert rewrite(["a]", "(b)"]) == "a] (b)"

    @pytest.mark.parametrize("seed", range(40))
    def test_random_streams_only_link_to_docs_and_never_split_links(self, seed: int) -> None:
        rng = random.Random(seed)
        atoms = ["[", "]", "(", ")", "a", " ", "\n", "`", '"', "1", "[1]", "https://evil.example/x"]
        atoms += ["https://docs.example/p/", "//e", "](", "](https://evil.example)"]
        text = "".join(rng.choice(atoms) for _ in range(rng.randint(1, 80)))
        cuts = sorted(rng.sample(range(1, len(text)), k=min(len(text) - 1, rng.randint(0, 8))))
        pieces = [text[a:b] for a, b in itertools.pairwise([0, *cuts, len(text)])]
        markdown = SafeMarkdown(SITE)
        markdown.cite({"n": 1, "url": CAP_URL})
        outputs = [markdown.feed(piece) for piece in pieces] + [markdown.flush()]
        final = "".join(outputs)
        assert all(url.startswith(SITE) for url in rendered_links(final)), (text, final)
        prefix = ""
        for chunk in outputs:
            prefix += chunk
            seen = [(m.start(), m.end()) for m in LINK.finditer(prefix)]
            assert seen == [(m.start(), m.end()) for m in LINK.finditer(final)][: len(seen)]
