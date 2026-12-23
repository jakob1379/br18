from __future__ import annotations

import re
from collections import defaultdict
from collections.abc import Iterator

import lister
import md
import relationer
from data import Data
from etiketter import etiket

PAASTANDE = ("url", "hjemmel", "dokumenttyper", "adgang", "identifikatorer", "licens", "opdatering")
NOTEFELTER = ("note", "katalog_note", "kilde_note")
ARBEJDSFELTER = {"kilder", "sikkerhed", "regel"}
INTET_SVAR = re.compile(r"(?:ukendt|ikke (?:angivet|fundet|relevant|undersøgt))(?: \([\w -]+\))?")
STATUSBOKS = {"aktiv": "success", "ukendt": "info"}
UDEN_ETIKET = {"vaerdi", "tekst", "liste", "vaerdier"}
OPHOERT = ("nedlagt", "omdøbt", "ophævet")
OPHOERTE = "Nedlagte og omdøbte"


def fra_registeret(data: Data, noder: list[dict], id: str, fra: str, foerst: str = "") -> str:
    dele = list(filter(None, [foerst, *(paastande(data, node, fra) for node in noder), arbejdsnoter(data, noder, id, fra)]))
    return "\n\n".join([f"## Fra registeret {md.SKJUL}", *dele]) if dele else ""


def arbejdsnoter(data: Data, noder: list[dict], id: str, fra: str) -> str:
    dele = []
    for node in noder:
        dele.append(data.prosa(node.get("note") or "", fra))
        dele.append("\n".join(
            f"- {etiket('påstand', felt)}, {etiket('påstandsdel', noegle).lower()}: {data.prosa(node[felt][noegle], fra)}"
            for felt in PAASTANDE
            for noegle in NOTEFELTER
            if node[felt].get(noegle)
        ))
    titel = "Arbejdsnoter fra registeret"
    if huller := lister.huller(data, id, fra):
        antal = len(data.huller_for(id))
        titel = f"{titel} og {antal} {'kendt hul' if antal == 1 else 'kendte huller'}"
        dele += ["Kendte huller:", huller]
    if not (dele := list(filter(None, dele))):
        return ""
    forbehold = "Noterne er skrevet, mens registeret blev lavet. De kan nævne filer, opgavenumre og værktøjer, der ikke findes på sitet her."
    indhold = "\n\n".join([forbehold, *dele])
    return "\n".join([f'??? note "{titel}"', "", *(f"    {linje}" if linje else "" for linje in indhold.splitlines())])


def statusboks(node: dict) -> str:
    adresse = node["url"].get("vaerdi") or ""
    link = f" · Officiel adresse: {md.kilde(adresse)}" if adresse.startswith(("http://", "https://")) else ""
    return f'!!! {STATUSBOKS.get(node["status"], "warning")} "Status: {etiket("nodestatus", node["status"])} ifølge registeret{link}"'


def paastande(data: Data, node: dict, fra: str) -> str:
    uden_svar, dele = [], []
    for felt in PAASTANDE:
        indhold = node[felt]
        vaerdier = [
            (noegle, vaerdi(data, noegle, v, fra))
            for noegle, v in indhold.items()
            if noegle not in ARBEJDSFELTER and noegle not in NOTEFELTER and v not in (None, "", [])
        ]
        svar = {v.casefold() for _, v in vaerdier} or {"ikke angivet"}
        if len(svar) == 1 and INTET_SVAR.fullmatch(*svar):
            kilder = md.kildelinks(indhold.get("kilder") or [])
            kilde = f"{'kilde' if len(kilder) == 1 else 'kilder'}: {', '.join(kilder)}" if kilder else md.kilder([])
            uden_svar.append(f"- {etiket('påstand', felt)}: {min(svar)} ({md.sikkerhed(indhold['sikkerhed'], fra)}, {kilde})")
        else:
            dele.append(paastand(felt, vaerdier, belaeg(indhold, fra)))
        if felt == "url" and (navne := node.get("tidligere_navne")):
            dele.append(tidligere_navne(data, navne, fra))
    return "\n\n".join(["\n".join(uden_svar), *dele] if uden_svar else dele)


def paastand(felt: str, vaerdier: list[tuple[str, str]], belaeg_: str) -> str:
    tekster = [v for noegle, v in vaerdier if noegle in UDEN_ETIKET]
    if punkter := [f"- {etiket('påstandsdel', noegle)}: {v}" for noegle, v in vaerdier if noegle not in UDEN_ETIKET]:
        tekster.append("\n".join(punkter))
    return "\n\n".join([f"### {etiket('påstand', felt)} {md.SKJUL}", *tekster, belaeg_])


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
        return ", ".join(etiket("sprog", s) for s in v)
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
    ministerium = data.link(node["ministerium"], fra) if node["ministerium"] in data.noder else "Intet ministerium"
    dele = [
        md.forside(navn, titel),
        md.broedkrumme(f"[{titel}](index.md)", etiket("nodetype", node["type"])),
        md.h1(navn),
        statusboks(node),
        f"Tidligere navne: {tidligere}" if tidligere else "",
        "" if node["type"] == "ministerium" else f"Ministerium: {ministerium}",
        relationer.sektioner(data, id, fra),
        fra_registeret(data, [node], id, fra),
    ]
    return "\n\n".join(filter(None, dele)) + "\n"
