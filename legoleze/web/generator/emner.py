from __future__ import annotations

from collections.abc import Iterator

import md
from data import Data


def sider(data: Data) -> Iterator[tuple[str, str]]:
    i_brug = {dok.get("retsomraade") for dok in data.gaeldende.values() if data.har_side(dok)}
    navne = {slug: data.emne(slug) for slug in data.emner if slug in i_brug} | {"uden-emne": "Uden emne"}
    links = [f"[{md.esc(navn)}]({slug}/index.md)" for slug, navn in navne.items()]
    yield "emner/index.md", "\n\n".join([md.forside("Emner", "Emner"), "# Emner", *links]) + "\n"
    for slug, navn in navne.items():
        yield f"emner/{slug}/index.md", f"{md.forside(navn, 'Emner')}\n# {md.esc(navn)}\n\nSiden er under udarbejdelse.\n"
