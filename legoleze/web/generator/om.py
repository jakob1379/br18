from __future__ import annotations

from collections.abc import Iterator

import md
from data import Data

UNDERVEJS = "Siden er under udarbejdelse."


def sider(data: Data) -> Iterator[tuple[str, str]]:
    pr = max(d["status"]["pr"] for d in data.gaeldende.values())
    yield "index.md", (
        md.forside("Gældende dansk ret")
        + "\n# Gældende dansk ret\n\n"
        + f"Uofficiel oversigt over gældende love, regler og vejledninger pr. {md.dato(pr)}. Retsinformation er den autoritative kilde.\n"
    )
    yield md.LEGENDE, (
        md.forside("Om data")
        + "\n# Om data\n\n"
        + "Hver oplysning har en af disse tre markeringer.\n\n"
        + "## verificeret { #verificeret data-search-exclude }\n\nOplysningen står direkte i kilden.\n\n"
        + "## sandsynlig { #sandsynlig data-search-exclude }\n\nOplysningen er udledt og kan være forkert.\n\n"
        + "## ukendt { #ukendt data-search-exclude }\n\nDer er ikke fundet grundlag for oplysningen.\n"
    )
    yield "om/huller.md", f"{md.forside('Huller i data', 'Huller')}\n# Huller i data\n\n{UNDERVEJS}\n"
    yield "om/regeringen.md", f"{md.forside('Regeringen')}\n# Regeringen\n\n{UNDERVEJS}\n"
