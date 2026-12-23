from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterator

import lister
import md
import relationer
from data import Data
from etiketter import etiket

PAASTANDE = ("url", "hjemmel", "dokumenttyper", "adgang", "identifikatorer", "licens", "opdatering")
ARBEJDSFELTER = {"kilder", "sikkerhed", "regel"}
UDEN_ETIKET = {"vaerdi", "tekst", "liste", "vaerdier"}
SPROG = {"da": "dansk"}
OPHOERT = ("nedlagt", "omdøbt", "ophævet")
OPHOERTE = "Nedlagte og omdøbte"


def paastande(data: Data, node: dict, fra: str) -> str:
    dele = []
    for felt in PAASTANDE:
        dele.append(paastand(data, felt, node[felt], fra))
        if felt == "url" and (navne := node.get("tidligere_navne")):
            dele.append(tidligere_navne(data, navne, fra))
    return "\n\n".join(dele)


def paastand(data: Data, felt: str, indhold: dict, fra: str) -> str:
    tekster, punkter = [], []
    for noegle, v in indhold.items():
        if noegle in ARBEJDSFELTER or v in (None, "", []):
            continue
        if noegle in UDEN_ETIKET:
            tekster.append(vaerdi(data, noegle, v, fra))
        else:
            punkter.append(f"- {etiket('påstandsdel', noegle)}: {vaerdi(data, noegle, v, fra)}")
    if punkter:
        tekster.append("\n".join(punkter))
    return "\n\n".join([f"### {etiket('påstand', felt)} {md.SKJUL}", *(tekster or ["Ikke angivet"]), belaeg(indhold, fra)])


def tidligere_navne(data: Data, navne: list[dict], fra: str) -> str:
    punkter = []
    for post in navne:
        dele = [f"**{data.prosa(post['navn'], fra)}**"]
        dele += [f"{etiket('påstandsdel', k)}: {vaerdi(data, k, v, fra)}" for k, v in post.items() if k not in ARBEJDSFELTER | {"navn"} and v]
        punkter.append(f"- {' · '.join([*dele, belaeg(post, fra)])}")
    return "\n".join([f"### {etiket('påstand', 'tidligere_navne')} {md.SKJUL}", "", *punkter])


def belaeg(indhold: dict, fra: str) -> str:
    return f"Sikkerhed: {md.sikkerhed(indhold['sikkerhed'], fra)} · Kilder: {md.kilder(indhold.get('kilder') or [])}"


def vaerdi(data: Data, noegle: str, v, fra: str) -> str:
    if noegle == "liste":
        return "\n".join(f"- {dokumenttype(data, d, fra)}" for d in v)
    if noegle == "vaerdier":
        return ", ".join(etiket("adgang", a) for a in v)
    if noegle == "sprog":
        return ", ".join(sprog(s) for s in v)
    if noegle == "senere_aendringer":
        return "; ".join(md.kilde(a["eli"], a["betegnelse"]) if a.get("eli") else data.prosa(a["betegnelse"], fra) for a in v)
    if noegle == "aendringer_kontrolleret":
        return md.dato(str(v))
    if noegle in ("efterfoelger", "gaeldende_i_katalog"):
        return data.link(v, fra)
    if isinstance(v, list):
        return ", ".join(vaerdi(data, noegle, x, fra) for x in v)
    v = str(v)
    if v.startswith(("http://", "https://")) and " " not in v:
        return md.kilde(v, v)
    return data.prosa(v, fra)


def sprog(kode: str) -> str:
    if kode not in SPROG:
        raise SystemExit(f"Ukendt sprog: {kode!r} mangler i generator/register.py")
    return SPROG[kode]


def dokumenttype(data: Data, post: dict, fra: str) -> str:
    linje = f"{data.prosa(post['type'], fra)} ({etiket('bindende', post['bindende'])})"
    return f"{linje}: {data.prosa(post['note'], fra)}" if post.get("note") else linje


def sider(data: Data) -> Iterator[tuple[str, str]]:
    for mappe, titel in (("myndigheder", "Myndigheder"), ("kilder", "Kilder")):
        ids = data.ids_i_mappe(mappe)
        yield f"{mappe}/index.md", oversigt(data, mappe, titel, ids)
        for id in ids:
            sti = data.sti(id)
            yield sti, side(data, data.noder[id], titel, sti)


def oversigt(data: Data, mappe: str, titel: str, ids: list[str]) -> str:
    fra = f"{mappe}/index.md"
    grupper = defaultdict(list)
    for id in sorted(ids, key=lambda id: (data.navn(id).casefold(), id)):
        node = data.noder[id]
        type_, status = etiket("nodetype", node["type"]), node["status"]
        linje = [data.link(id, fra)]
        ophoert = mappe == "myndigheder" and status in OPHOERT
        if ophoert:
            linje.append(type_)
        if status != "aktiv":
            linje.append(etiket("nodestatus", status))
        grupper[OPHOERTE if ophoert else type_].append(f"- {' · '.join(linje)}")
    datakilde = etiket("nodetype", "dokumentkilde")
    dele = [md.forside(titel, titel), f"# {titel}"]
    for gruppe in sorted(grupper, key=lambda g: (g == OPHOERTE, g != datakilde, g)):
        dele += [f"## {gruppe} ({md.tal(len(grupper[gruppe]))}) {md.SKJUL}", "\n".join(grupper[gruppe])]
    return "\n\n".join(dele) + "\n"


def side(data: Data, node: dict, titel: str, fra: str) -> str:
    id, navn = node["id"], data.navn(node["id"])
    tidligere = "; ".join(f"{data.prosa(t['navn'], fra)} ({md.sikkerhed(t['sikkerhed'], fra)})" for t in node.get("tidligere_navne") or [])
    ministerium = node["ministerium"]
    huller = lister.huller(data, id, fra)
    type_ = etiket("nodetype", node["type"])
    # Uden H1 sætter temaet titlen øverst, og siden bliver ét søgeresultat med teksten før den første skjulte overskrift.
    dele = [
        md.forside(navn, titel),
        md.broedkrumme(f"[{titel}](index.md)", type_),
        f"Status: {etiket('nodestatus', node['status'])}",
        f"Tidligere navne: {tidligere}" if tidligere else "",
        data.prosa(node.get("note") or "", fra),
        f"## Oplysninger {md.SKJUL}",
        f"Ministerium: {data.link(ministerium, fra) if ministerium in data.noder else 'Intet ministerium'}",
        paastande(data, node, fra),
        f"## Kendte huller {md.SKJUL}\n\n{huller}" if huller else "",
        relationer.sektioner(data, id, fra),
    ]
    return "\n\n".join(filter(None, dele)) + "\n"
