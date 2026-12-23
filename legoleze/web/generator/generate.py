from __future__ import annotations

import shutil
import sys
import tomllib
import unicodedata
from collections import Counter
from collections.abc import Iterator
from pathlib import Path

import dokument
import md
from data import Data, indlaes

WEB = Path(__file__).resolve().parents[1]
MAERKEFIL = ".legoleze-web"
MAKS_SIDER = 55_000  # zensical går i stå uden besked ved omkring 63.000 sider


def faste_sider(data: Data) -> Iterator[tuple[str, str]]:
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
        + f"## verificeret {{ #verificeret data-search-exclude }}\n\nOplysningen står direkte i kilden.\n\n"
        + f"## sandsynlig {{ #sandsynlig data-search-exclude }}\n\nOplysningen er udledt og kan være forkert.\n\n"
        + f"## ukendt {{ #ukendt data-search-exclude }}\n\nDer er ikke fundet grundlag for oplysningen.\n"
    )


def saml(data: Data) -> dict[str, str]:
    sider = {}
    set_foer = {}
    for modul in (faste_sider, dokument.sider):
        for sti, tekst in modul(data):
            noegle = unicodedata.normalize("NFC", sti).casefold()
            if noegle in set_foer:
                raise SystemExit(f"To sider har samme sti: {set_foer[noegle]} og {sti}")
            set_foer[noegle] = sti
            sider[sti] = tekst
    return sider


def kontroller(data: Data, sider: dict[str, str]) -> None:
    adresser = Counter(data.sti(id) for id in data.gaeldende)
    if forkerte := [str(sti) for sti, antal in adresser.items() if sti is None or antal > 1]:
        raise SystemExit(f"Gældende dokumenter uden egen adresse: {', '.join(forkerte[:10])}")
    if manglende := [sti for sti in nav_stier(tomllib.loads((WEB / "zensical.toml").read_text(encoding="utf-8"))["project"]["nav"]) if sti not in sider]:
        raise SystemExit(f"Menuen i zensical.toml peger på sider, der ikke findes: {', '.join(manglende)}")
    if len(sider) > MAKS_SIDER:
        raise SystemExit(f"{len(sider)} sider er over grænsen på {MAKS_SIDER}")


def nav_stier(punkt) -> list[str]:
    if isinstance(punkt, str):
        return [] if "://" in punkt else [punkt]
    return [sti for barn in (punkt.values() if isinstance(punkt, dict) else punkt) for sti in nav_stier(barn)]


def skriv(ud: Path, sider: dict[str, str]) -> None:
    if ud.exists() and any(ud.iterdir()) and not (ud / MAERKEFIL).is_file():
        raise SystemExit(f"{ud} er ikke tom og har ikke filen {MAERKEFIL}, så den bliver ikke overskrevet")
    ud.mkdir(parents=True, exist_ok=True)
    (ud / MAERKEFIL).touch()
    docs = ud / "docs"
    if docs.exists():
        shutil.rmtree(docs)
    shutil.copytree(WEB / "assets", docs)
    for sti, tekst in sider.items():
        fil = docs / sti
        fil.parent.mkdir(parents=True, exist_ok=True)
        fil.write_text(tekst, encoding="utf-8")
    shutil.copy(WEB / "zensical.toml", ud)


def main(data_mappe: str, ud: str) -> None:
    data = indlaes(Path(data_mappe))
    sider = saml(data)
    kontroller(data, sider)
    skriv(Path(ud), sider)
    for type_, antal in sorted(Counter(sti.partition("/")[0] for sti in sider).items()):
        print(f"{type_}: {antal}")
    print(f"I alt: {len(sider)} sider")


if __name__ == "__main__":
    main(*sys.argv[1:])
