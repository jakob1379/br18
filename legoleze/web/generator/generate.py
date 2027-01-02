from __future__ import annotations

import re
import shutil
import sys
import tomllib
import unicodedata
from collections import Counter
from pathlib import Path

import dokument
import emner
import eu
import lister
import om
import register
import relationer
from data import Data, indlaes

WEB = Path(__file__).resolve().parents[1]
MODULER = (om, emner, lister, dokument, relationer, register, eu)
MAERKEFIL = ".legoleze-web"
MAKS_SIDER = 55_000  # zensical går i stå uden besked ved omkring 63.500 sider, se LIMITS.md


def saml(data: Data) -> tuple[dict[str, str], dict[str, str]]:
    """Siderne og de uddrag, nogle af dem henter. Et uddrag har sidens sti, så to uddrag kan ikke få samme fil."""
    sider, uddrag = {}, {}
    set_foer = {}
    for modul in MODULER:
        for sti, tekst, *rest in modul.sider(data):
            noegle = unicodedata.normalize("NFC", sti).casefold()
            if noegle in set_foer:
                raise SystemExit(f"To sider har samme sti: {set_foer[noegle]} og {sti}")
            set_foer[noegle] = sti
            sider[sti] = tekst
            if any(rest):
                uddrag[sti] = rest[0]
    return sider, uddrag


def kontroller(data: Data, sider: dict[str, str]) -> None:
    adresser = Counter(data.sti(id) for id in data.gaeldende)
    if forkerte := [str(sti) for sti, antal in adresser.items() if sti is None or antal > 1]:
        raise SystemExit(f"Gældende dokumenter uden egen adresse: {', '.join(forkerte[:10])}")
    adresser.update(data.sti(id) for id in {*data.noder, *data.eu})
    if uden_side := sorted({sti for sti in adresser if sti and sti.partition("#")[0] not in sider}):
        raise SystemExit(f"Adresser uden en side: {', '.join(uden_side[:10])}")
    if manglende := [sti for sti in nav_stier(tomllib.loads((WEB / "zensical.toml").read_text(encoding="utf-8"))["project"]["nav"]) if sti not in sider]:
        raise SystemExit(f"Menuen i zensical.toml peger på sider, der ikke findes: {', '.join(manglende)}")
    if len(sider) > MAKS_SIDER:
        raise SystemExit(f"{len(sider)} sider er over grænsen på {MAKS_SIDER}")


def nav_stier(punkt) -> list[str]:
    if isinstance(punkt, str):
        return [] if "://" in punkt else [punkt]
    return [sti for barn in (punkt.values() if isinstance(punkt, dict) else punkt) for sti in nav_stier(barn)]


def skriv(ud: Path, sider: dict[str, str], uddrag: dict[str, str]) -> None:
    if ud.exists() and any(ud.iterdir()) and not (ud / MAERKEFIL).is_file():
        raise SystemExit(f"{ud} er ikke tom og har ikke filen {MAERKEFIL}, så den bliver ikke overskrevet")
    ud.mkdir(parents=True, exist_ok=True)
    (ud / MAERKEFIL).touch()
    docs, tekster = ud / "docs", ud / "tekst"
    for mappe in (docs, tekster):
        if mappe.exists():
            shutil.rmtree(mappe)
    shutil.copytree(WEB / "assets", docs)
    for mappe, filer in ((docs, sider), (tekster, uddrag)):
        for sti, tekst in filer.items():
            fil = mappe / sti
            fil.parent.mkdir(parents=True, exist_ok=True)
            fil.write_text(tekst, encoding="utf-8")
    shutil.copy(WEB / "zensical.toml", ud)


def sidetype(sti: str) -> str:
    foerste, *midt = sti.removesuffix(".md").split("/")
    if not midt:
        return foerste
    *mapper, sidste = midt
    navn = sidste if sidste == "index" else "<år>" if re.fullmatch(r"\d{4}|uden-dato", sidste) else "<side>"
    return "/".join([foerste, *("*" for _ in mapper), navn])


def main(data_mappe: str, ud: str) -> None:
    data = indlaes(Path(data_mappe))
    sider, uddrag = saml(data)
    kontroller(data, sider)
    skriv(Path(ud), sider, uddrag)
    for type_, antal in sorted(Counter(sidetype(sti) for sti in sider).items()):
        print(f"{type_}: {antal}")
    print(f"I alt: {len(sider)} sider")
    if data.ukendte_par:
        print(f"Ukendte ordpar ved ¬ i lovteksten: {sum(map(len, data.ukendte_par.values()))}")
        for id, par in sorted(data.ukendte_par.items()):
            print(f"  {id}: {', '.join(par)}")


if __name__ == "__main__":
    main(*sys.argv[1:])
