from __future__ import annotations

from collections.abc import Iterator

import lister
import md
import register
import relationer
from data import Data
from etiketter import etiket

HUB = "eu/index.md"
GRUPPER = {
    "eu-direktiv": ("EU-direktiver", "eu/direktiver"),
    "eu-forordning": ("EU-forordninger", "eu/forordninger"),
    "eu-afgørelse": ("EU-afgørelser", "eu/afgoerelser"),
}
INDLEDNING = (
    "Direktiver, forordninger og afgørelser fra EU, som gældende danske dokumenter henviser til eller gennemfører, eller som står i registeret. "
    "Tallet efter hver retsakt er antallet af gældende danske dokumenter med en relation til den."
)


def sider(data: Data) -> Iterator[tuple[str, str]]:
    poster = {id: data.noder.get(id) or data.eu[id] for id in data.ids_i_mappe("eu")}
    dele = [md.forside("EU-retsakter", "EU"), INDLEDNING, f"# EU-retsakter {md.SKJUL}"]
    aarssider = []
    for type_, (titel, sti) in GRUPPER.items():
        if not (ids := [id for id, post in poster.items() if post["type"] == type_]):
            continue
        dele.append(f"## {titel} {md.SKJUL}")
        if len(ids) > lister.MAKS_RAEKKER:
            indhold, gruppens = lister.liste(data, ids, sti, titel, fra=HUB, raekke=raekke)
            dele.append(indhold)
            aarssider += gruppens
        else:
            for aar, aarets in lister.fordel(data, ids).items():
                dele += [f"### {lister.aarsnavn(aar)} {md.SKJUL}", lister.punkter(data, aarets, HUB, raekke)]
    yield HUB, "\n\n".join(dele) + "\n"
    yield from aarssider
    for id, post in poster.items():
        sti = data.sti(id)
        yield sti, side(data, id, post, sti)


def raekke(data: Data, id: str, fra: str) -> str:
    danske = {kant[ende] for kanter in data.kanter(id).values() for kant in kanter for ende in ("from", "to")} & data.gaeldende.keys()
    return f"{data.link(id, fra)}, {lister.dokumenter(len(danske))}"


def side(data: Data, id: str, post: dict, fra: str) -> str:
    navn, node = data.navn(id), data.noder.get(id)
    egen = post["identifikatorer"].get("celex")
    indeks = data.eu.get(id, {}).get("identifikatorer", {})
    celex = egen or indeks.get("celex")
    nummer = data.nummer(post)
    linje = [
        " ".join(filter(None, [etiket("nodetype", post["type"]), "" if nummer == celex else nummer])),
        f"CELEX {celex}" if celex else "",
        f"{etiket('nodestatus', node['status'])} ifølge registeret" if node and node["status"] != "aktiv" else "",
    ]
    dele = [
        md.forside(navn, "EU"),
        md.broedkrumme("[EU-retsakter](index.md)", GRUPPER[post["type"]][0]),
        md.esc(" · ".join(filter(None, linje))),
        f"# {md.esc(navn)} {md.SKJUL}",
        data.prosa(node.get("note") or "", fra) if node else "",
        celex_belaeg(indeks, fra) if celex and not egen else "",
        *(fra_registeret(data, node, fra) if node else uden_titel(post, fra)),
        relationer.sektioner(data, id, fra),
    ]
    return "\n\n".join(filter(None, dele)) + "\n"


def uden_titel(post: dict, fra: str) -> list[str]:
    return [
        "Data indeholder ingen titel på retsakten. Den er derfor kun navngivet med type og nummer.",
        celex_belaeg(post["identifikatorer"], fra),
    ]


def celex_belaeg(ident: dict, fra: str) -> str:
    return f"CELEX-nummeret er {md.sikkerhed(ident['sikkerhed'], fra)}. {md.esc(ident.get('kilde_note', ''))} Kilde: {md.kilder(ident['kilder'])}."


def fra_registeret(data: Data, node: dict, fra: str) -> list[str]:
    dele = [register.paastande(data, node, fra)]
    if huller := lister.huller(data, node["id"], fra):
        dele.append(f"### Kendte huller {md.SKJUL}\n\n{huller}")
    dele = list(filter(None, dele))
    return [f"## Fra registeret {md.SKJUL}", *dele] if dele else []
