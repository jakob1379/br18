from __future__ import annotations

from collections.abc import Iterator

import md
from data import Data


def sider(data: Data) -> Iterator[tuple[str, str]]:
    ids, hub = data.ids_i_mappe("eu"), "eu/index.md"
    yield hub, "\n\n".join([md.forside("EU-retsakter", "EU"), "# EU-retsakter", *(data.link(id, hub) for id in ids)]) + "\n"
    for id in ids:
        navn = data.navn(id)
        yield data.sti(id), f"{md.forside(navn, 'EU')}\n# {md.esc(navn)}\n\nSiden er under udarbejdelse.\n"
