from __future__ import annotations

import gzip
import html
import json
import re
import sys
from collections import defaultdict
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit
from xml.etree import ElementTree

import yaml
from byg import del_ved_lovteksten, dokumenter, laes_linjer, tekst

HREF = re.compile(r'<(?:a|link)\b[^>]*?\shref="([^"]*)"')
ARTIKEL = re.compile(r"(?s)<article\b.*?</article>")
RAA = re.compile(
    r"data-search-exclude|\{ ?[#.:][\w-]|\]\(|\[\^|\*\*\w|\|---|\\n|\(\* ?\d*\)|(?:^| )(?:!!!|\?\?\?)(?: |$)"
    r"|&(?:amp|quot|lt|gt|nbsp|#\d+);|</?(?:a|b|br|div|em|i|li|ol|p|span|strong|sub|sup|table|td|th|tr|u|ul)\b[^>]*>",
    re.IGNORECASE,
)


def uden_mellemrum(tekst_: str) -> str:
    return "".join(tekst_.split())


def kildetekst(xml: Path) -> str:
    dokument = ElementTree.fromstring(gzip.decompress(xml.read_bytes()))
    return uden_mellemrum("".join("".join(del_.itertext()) for del_ in dokument if del_.tag != "Meta"))


def raa_opmaerkning(artikel: str, xml: Path | None) -> str | None:
    """Første rå opmærkning. I lovteksten gælder det kun, hvis tegnene ikke står i kilden."""
    foer, lovtekst = del_ved_lovteksten(artikel)
    if fund := RAA.search(tekst(foer)):
        return fund[0]
    fundne = [m[0] for m in RAA.finditer(tekst(lovtekst))]
    kilde = kildetekst(xml) if fundne and xml else ""
    return next((f for f in fundne if uden_mellemrum(f) not in kilde), None)


def kontroller(site: Path, data: Path) -> list[str]:
    alle = dokumenter(data)
    gaeldende = {id for id, dok in alle.items() if dok["status"]["vaerdi"] == "gældende"}
    sider = {f.parent.relative_to(site).as_posix().removeprefix(".") + "/": f for f in site.rglob("index.html")}
    xml = {f"dok/{t['id']}/": data / t["xml"] for t in laes_linjer(data / "dk-regulering/katalog/tekst.jsonl")}
    fejl = []

    steder = defaultdict(list)
    ankre = defaultdict(set)
    for punkt in json.loads((site / "search.json").read_text(encoding="utf-8"))["items"]:
        side, _, anker = punkt["location"].partition("#")
        side = side or "/"
        if anker:
            ankre[side].add(anker)
        id = anker if anker in alle else side.split("/")[1] if side.startswith("dok/") else None
        if id:
            steder[id].append((side, anker))
        elif side not in sider:
            fejl.append(f"{punkt['location']}: søgeindekset peger på en side, der ikke findes")

    links, fundne, doede = {}, set(), {}
    for side, fil in sorted(sider.items()):
        kilde = fil.read_text(encoding="utf-8")
        links[side] = set()
        for href in set(HREF.findall(kilde)):
            maal = urlsplit(urljoin(f"https://site/{side.lstrip('/')}", html.unescape(href)))
            if maal.netloc != "site" or maal.scheme != "https":
                continue
            sti = unquote(maal.path).lstrip("/")
            if (sti or "/") in sider:
                links[side].add(sti or "/")
            elif not (site / sti).is_file():
                doede.setdefault(sti, side)
        fundne |= {(side, anker) for anker in ankre[side] if f'id="{anker}"' in kilde}
        if raa := raa_opmaerkning(" ".join(ARTIKEL.findall(kilde)), xml.get(side)):
            fejl.append(f"{side}: rå opmærkning i teksten: {raa!r}")
    fejl += [f"{side}: link til {sti}, som ikke findes" for sti, side in sorted(doede.items())]
    fejl += [f"{side}#{anker}: søgeindekset peger på et anker, der ikke findes" for side in ankre for anker in sorted(ankre[side]) if side in sider and (side, anker) not in fundne]

    naaet, koe = {"/"}, ["/"]
    while koe:
        nye = links.get(koe.pop(), set()) - naaet
        naaet |= nye
        koe += nye
    fejl += [f"{side}: siden kan ikke nås fra forsiden" for side in sorted(sider.keys() - naaet)]

    for id in sorted(gaeldende):
        if len(steder[id]) != 1:
            fejl.append(f"{id}: dokumentet står {len(steder[id])} gange i søgeindekset")
        elif (side := steder[id][0][0]) not in sider:
            fejl.append(f"{id}: siden {side} findes ikke")
    register = yaml.load((data / "dk-regulering/registry.yaml").read_text(encoding="utf-8"), Loader=yaml.CSafeLoader)
    for node in register["nodes"]:
        id = node["id"]
        har_side = any(f"{mappe}/{id}/" in sider for mappe in ("kilder", "myndigheder", "eu"))
        if node["status"] == "aktiv" and node.get("katalog_id") and node["katalog_id"] not in gaeldende and not har_side:
            fejl.append(f"{id}: aktiv registernode uden side")
    med_side = {side.split("/")[1] for side in sider if side.startswith("dok/")}
    fejl += [f"{id}: dokumentet er ikke gældende, men har en side eller står i søgeindekset" for id in sorted((steder.keys() | med_side) - gaeldende)]
    return fejl


def main(site: str, data: str) -> None:
    if fejl := kontroller(Path(site), Path(data)):
        raise SystemExit("\n".join([f"{len(fejl)} fejl i {site}:", *(f"  - {f}" for f in fejl)]))
    print(f"OK: alle gældende dokumenter og aktive registernoder med katalog_id i {data} kan findes i {site}")


if __name__ == "__main__":
    main(*sys.argv[1:])
