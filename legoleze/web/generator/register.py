from __future__ import annotations

import re
from collections import defaultdict
from collections.abc import Iterator

import lister
import md
import relationer
from data import Data, build, gaeldende
from etiketter import etiket

PAASTANDE = ("url", "hjemmel", "dokumenttyper", "adgang", "identifikatorer", "licens", "opdatering")
NOTEFELTER = ("note", "katalog_note", "kilde_note")
ARBEJDSFELTER = {"kilder", "sikkerhed", "regel"}
INTET_SVAR = re.compile(r"(?:ukendt|ikke (?:angivet|fundet|relevant|undersøgt))(?: \([\w -]+\))?\.?")
STATUSBOKS = {"aktiv": "success", "ukendt": "info"}
UDEN_ETIKET = {"vaerdi", "tekst", "liste", "vaerdier"}
MAKS_NAVNELINJE = 120
OPHOERT = ("nedlagt", "omdøbt", "ophævet")
OPHOERTE = "Nedlagte og omdøbte"


def fra_registeret(data: Data, noder: list[dict], id: str, fra: str, foerst: str = "") -> str:
    dele = list(filter(None, [foerst, *(paastande(data, node, fra) for node in noder), arbejdsnoter(data, noder, id, fra)]))
    return "\n\n".join([f"## Fra registeret {md.SKJUL}", *dele]) if dele else ""


def arbejdsnoter(data: Data, noder: list[dict], id: str, fra: str) -> str:
    dele, noter = [], 0
    for node in noder:
        note = data.prosa(node.get("note") or "", fra)
        feltnoter = [
            f"- {etiket('påstand', felt)}, {etiket('påstandsdel', noegle).lower()}: {data.prosa(node[felt][noegle], fra)}"
            for felt in PAASTANDE
            for noegle in NOTEFELTER
            if node[felt].get(noegle)
        ]
        noter += bool(note) + len(feltnoter)
        dele += [note, "\n".join(feltnoter)]
    titler = [f"{noter} {'note' if noter == 1 else 'noter'} fra registeret"] if noter else []
    if huller := lister.huller(data, id, fra):
        antal = len(data.huller_for(id))
        titler.append(f"{antal} {'kendt hul' if antal == 1 else 'kendte huller'}")
        dele += ["Kendte huller:", huller]
    if not (dele := list(filter(None, dele))):
        return ""
    indhold = "\n\n".join(dele)
    return "\n".join([f'??? note "{" og ".join(titler)}"', "", *(f"    {linje}" if linje else "" for linje in indhold.splitlines())])


def statusboks(node: dict, fra: str) -> str:
    url = node["url"]
    boks = f'!!! {STATUSBOKS.get(node["status"], "warning")} "Status: {etiket("nodestatus", node["status"])} ifølge registeret"'
    if not har_adresse(url):
        return boks
    return (
        f"{boks}\n\n    Officiel adresse: {md.kilde(url['vaerdi'])}\n\n"
        f"    {md.sikkerhed(url['sikkerhed'], fra)} · {md.kildeliste(url.get('kilder') or [])}\n    {md.SKJUL}"
    )


def adresselinje(url: dict, fra: str) -> str:
    return f"{md.kilde(url['vaerdi'])} · {md.sikkerhed(url['sikkerhed'], fra)} · {md.kildeliste(url.get('kilder') or [])}"


def har_adresse(url: dict) -> bool:
    return (url.get("vaerdi") or "").startswith(("http://", "https://"))


def ikke_gaeldende(data: Data, node: dict, fra: str) -> str:
    dok = data.dokumenter.get(node.get("katalog_id"))
    if not dok or gaeldende(dok):
        return ""
    status = dok["status"]
    linjer = [
        (
            f"Retsinformation markerer dokumentet som ikke gældende pr. {md.dato(status['pr'])}: "
            f"{md.kilde(dok['kilder'][0], 'Læs på Retsinformation')} · {md.sikkerhed(status['sikkerhed'], fra)}. "
            "Registeret fører stadig retskilden som aktiv."
        )
    ]
    linjer += [f"Registerets kendte hul: {data.prosa(hul['beskrivelse'], fra)}" for hul in data.huller_for(node["id"]) if hul["emne"] == build.HUL_UDEN_GAELDENDE]
    return "\n".join(['!!! warning "Dokumentet står ikke som gældende"', *(f"\n    {linje}\n    {md.SKJUL}" for linje in linjer)])


def paastande(data: Data, node: dict, fra: str) -> str:
    korte, dele = defaultdict(list), []
    i_statusboks = har_adresse(node["url"]) and not fra.startswith("dok/")
    for felt in PAASTANDE:
        indhold = node[felt]
        vaerdier = [
            (noegle, vaerdi(data, noegle, v, fra))
            for noegle, v in indhold.items()
            if noegle not in ARBEJDSFELTER and noegle not in NOTEFELTER and v not in (None, "", [])
        ]
        if kort := kort_svar(felt, indhold, vaerdier, fra):
            if felt != "url" or not i_statusboks:
                svar, omfang = kort
                korte[svar].append(etiket("påstand", felt) + omfang)
        else:
            dele.append(paastand(felt, vaerdier, belaeg(indhold, fra)))
        if felt == "url" and (navne := node.get("tidligere_navne")):
            dele.append(tidligere_navne(data, navne, fra))
    linjer = [f"- {', '.join(felter)}: {svar}" for svar, felter in korte.items()]
    return "\n\n".join(["\n".join(linjer), *dele] if linjer else dele)


def kort_svar(felt: str, indhold: dict, vaerdier: list[tuple[str, str]], fra: str) -> tuple[str, str] | None:
    """Svaret på en påstand, der kan stå på én linje, og de dele af påstanden, det gælder: en adresse eller intet svar."""
    maerke = md.sikkerhed(indhold["sikkerhed"], fra)
    kilder = indhold.get("kilder") or []
    if felt == "url" and har_adresse(indhold):
        return adresselinje(indhold, fra), ""
    ukendt = indhold["sikkerhed"] == "ukendt"
    svar = vaerdier[0][1].removesuffix(".") if vaerdier else "ukendt" if ukendt else "ikke angivet"
    if len({v.casefold() for _, v in vaerdier}) > 1 or not INTET_SVAR.fullmatch(svar.casefold()):
        return None
    dele = [etiket("påstandsdel", noegle) for noegle, _ in vaerdier if noegle not in UDEN_ETIKET]
    if ukendt and svar.casefold().startswith("ukendt"):
        svar = maerke + svar[len("ukendt") :]
    else:
        svar += f" · {maerke}"
    if kilder or not ukendt:
        svar += f" · {md.kildeliste(kilder)}"
    return svar, f" ({', '.join(dele)})" if dele else ""


def navnelinje(data: Data, node: dict, fra: str) -> str:
    """Tidligere navne står øverst, fordi det er dér, søgningen finder dem. Periode og kilder er foldet og søges ikke."""
    navne = node.get("tidligere_navne") or []
    punkter = []
    for post in navne:
        belaeg_ = " · ".join([*navnedetaljer(data, post, fra), f"Kilder: {md.kilder(post.get('kilder') or [])}"])
        punkter += [
            f"- {data.prosa(post['navn'], fra)} {md.sikkerhed(post['sikkerhed'], fra)}",
            f'    ??? diskret "Periode og kilder"\n\n        {belaeg_}\n        {md.SKJUL}',
        ]
    liste_ = "\n\n".join(punkter)
    if sum(len(t["navn"]) for t in navne) > MAKS_NAVNELINJE:
        return "\n".join([f'??? diskret "Tidligere navne ({len(navne)})"', "", *(f"    {linje}" if linje else "" for linje in liste_.splitlines())])
    return f"Tidligere navne:\n\n{liste_}" if navne else ""


def navnedetaljer(data: Data, post: dict, fra: str) -> list[str]:
    return [f"{etiket('påstandsdel', k)}: {vaerdi(data, k, v, fra)}" for k, v in post.items() if k not in ARBEJDSFELTER | {"navn"} and v]


def paastand(felt: str, vaerdier: list[tuple[str, str]], belaeg_: str) -> str:
    tekster = [v for noegle, v in vaerdier if noegle in UDEN_ETIKET]
    if punkter := [f"- {etiket('påstandsdel', noegle)}: {v}" for noegle, v in vaerdier if noegle not in UDEN_ETIKET]:
        tekster.append("\n".join(punkter))
    return "\n\n".join([f"### {etiket('påstand', felt)} {md.SKJUL}", *tekster, belaeg_])


def tidligere_navne(data: Data, navne: list[dict], fra: str) -> str:
    punkter = []
    for post in navne:
        dele = [f"**{data.prosa(post['navn'], fra)}**", *navnedetaljer(data, post, fra)]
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
    if noegle == "afloeses_af":
        dag = f"træder i kraft {md.dato(v['dag'])}: »{data.prosa(v['citat'], fra)}«" if "dag" in v else f"dagen for ikrafttræden er ikke fastslået: {data.prosa(v['grund'], fra)}"
        return f"{md.kilde(v['eli'], v['betegnelse'])}, {dag} (kontrolleret {md.dato(v['kontrolleret'])}) · {md.sikkerhed(v['sikkerhed'], fra)} · {md.kildeliste(v['kilder'])}"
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
    ministerium = data.link(node["ministerium"], fra) if node["ministerium"] in data.noder else "Intet ministerium"
    for kant in data.kanter(id).get(("ressortansvar", "ind"), []):
        if kant["from"] == node["ministerium"] and kant["sikkerhed"] != "verificeret":
            ministerium += f" · {md.sikkerhed(kant['sikkerhed'], fra)}"
    dele = [
        md.forside(navn, titel),
        md.broedkrumme(f"[{titel}](index.md)", etiket("nodetype", node["type"])),
        md.h1(navn),
        ikke_gaeldende(data, node, fra),
        statusboks(node, fra),
        navnelinje(data, node, fra),
        "" if node["type"] == "ministerium" else f"Ministerium: {ministerium}",
        relationer.sektioner(data, id, fra),
        fra_registeret(data, [{**node, "tidligere_navne": []}], id, fra),
    ]
    return "\n\n".join(filter(None, dele)) + "\n"
