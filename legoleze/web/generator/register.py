from __future__ import annotations

from collections.abc import Iterator

import md
from data import Data


def paastande(data: Data, node: dict, fra: str) -> str:
    return ""


def sider(data: Data) -> Iterator[tuple[str, str]]:
    for mappe, titel in (("myndigheder", "Myndigheder"), ("kilder", "Kilder")):
        ids, hub = data.ids_i_mappe(mappe), f"{mappe}/index.md"
        yield hub, "\n\n".join([md.forside(titel, titel), f"# {titel}", *(data.link(id, hub) for id in ids)]) + "\n"
        for id in ids:
            navn = data.navn(id)
            yield data.sti(id), f"{md.forside(navn, titel)}\n# {md.esc(navn)}\n\nSiden er under udarbejdelse.\n"
