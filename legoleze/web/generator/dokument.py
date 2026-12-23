from __future__ import annotations

from collections.abc import Iterator

import lister
import lovtekst
import md
import register
import relationer
from data import Data, udstedt
from etiketter import etiket

AENDRINGSTYPER = {
    "ændringslov": ("ændringslov", "ændringslove"),
    "ændringsbekendtgørelse": ("ændringsbekendtgørelse", "ændringsbekendtgørelser"),
    "ændringsanordning": ("ændringsanordning", "ændringsanordninger"),
}
IKRAFTTYPER = {"ikrafttrædelsesbekendtgørelse", "ikrafttrædelsesanordning"}


def sider(data: Data) -> Iterator[tuple[str, str]]:
    for dok in data.gaeldende.values():
        if data.har_side(dok):
            sti = data.sti(dok["id"])
            yield sti, side(data, dok, sti)


def side(data: Data, dok: dict, fra: str) -> str:
    titel = md.titel(dok["navn"])
    kaldenavn = data.kaldenavn(dok["id"])
    ministerium = ministerienavn(data, dok)
    dele = [
        md.forside(f"{kaldenavn} – {titel}" if kaldenavn else titel, data.maerke(dok)),
        lister.typekrummer(data, dok, fra),
        md.esc(" · ".join(filter(None, [data.nummer(dok), etiket("dokumenttype", dok["type"]), ministerium]))),
        f"# {md.esc(titel)} {md.SKJUL}",
        f"Kaldes også {md.esc(kaldenavn)}" if kaldenavn else "",
        f'!!! success "Gældende pr. {md.dato(dok["status"]["pr"])} · {md.kilde(dok["kilder"][0], "Læs på Retsinformation")}"',
        advarsel(data, dok, fra),
        oplysninger(data, dok, fra),
        "Oplysninger om senere ændringer er ikke fuldstændige.",
        fra_registeret(data, dok["id"], fra),
        relationer.sektioner(data, dok["id"], fra),
        lovtekst.afsnit(data, dok["id"]),
    ]
    return "\n\n".join(filter(None, dele)) + "\n"


def fra_registeret(data: Data, id: str, fra: str) -> str:
    dele = [del_ for node in data.noder_for(id) for del_ in (data.prosa(node.get("note") or "", fra), register.paastande(data, node, fra))]
    if huller := lister.huller(data, id, fra):
        dele.append(f"### Kendte huller {md.SKJUL}\n\n{huller}")
    dele = list(filter(None, dele))
    return "\n\n".join([f"## Fra registeret {md.SKJUL}", *dele]) if dele else ""


def advarsel(data: Data, dok: dict, fra: str) -> str:
    aendringer = [d for d in data.aendret_af(dok["id"]) if d["type"] in AENDRINGSTYPER]
    if not aendringer:
        return ""
    alle_senere = all(udstedt(d) >= udstedt(dok) for d in aendringer)
    antal = []
    for type_, navne in AENDRINGSTYPER.items():
        if n := sum(d["type"] == type_ for d in aendringer):
            antal.append(f"{n} {'senere ' if alle_senere else ''}{navne[n > 1]}")
    tekst = " og ".join(filter(None, [", ".join(antal[:-1]), antal[-1]]))
    linjer = [f'!!! warning "Ændret af {tekst}"', "", *(f"    - {lister.raekke(data, d['id'], fra)}" for d in aendringer), "", "    Teksten er som udstedt."]
    return "\n".join(linjer)


def oplysninger(data: Data, dok: dict, fra: str) -> str:
    udsteder = dok["udstedt_af"]
    raekker = [
        ("Type", etiket("dokumenttype", dok["type"])),
        ("Udstedt", md.dato(udstedt(dok)) or "Ikke angivet"),
        ("Ressort", ressort(data, dok, fra)),
        ("Udstedt af", paastand(md.esc({"ukendt": "Ukendt"}.get(udsteder["vaerdi"], udsteder["vaerdi"])), udsteder["sikkerhed"], udsteder["metode"], fra)),
        ("Emne", emne(data, dok, fra)),
    ]
    if dok["territorium"] != "DK":
        raekker.append(("Område", etiket("territorium", dok["territorium"])))
    if ikraft := [d for d in data.aendret_af(dok["id"]) if d["type"] in IKRAFTTYPER]:
        raekker.append(("Sat i kraft ved", "<br>".join(lister.raekke(data, d["id"], fra) for d in ikraft)))
    return "\n".join([f"## Oplysninger {md.SKJUL}", "", "| Felt | Oplysning |", "|---|---|", *(f"| {felt} | {vaerdi} |" for felt, vaerdi in raekker)])


def emne(data: Data, dok: dict, fra: str) -> str:
    if not (slug := dok.get("retsomraade")):
        return "Ikke angivet"
    return f"[{md.esc(data.emne(slug))}]({md.relativ(f'emner/{slug}/index.md', fra)}) (maskinelt klassificeret)"


def ministerienavn(data: Data, dok: dict) -> str:
    id = (dok.get("ministerium") or {}).get("vaerdi")
    return data.navn(id) if id in data.noder else ""


def ressort(data: Data, dok: dict, fra: str) -> str:
    ministerium = dok.get("ministerium")
    if not ministerium:
        return "Ikke angivet"
    if ministerium["vaerdi"] not in data.noder:
        navn = {"ingen": "Intet ministerium", "ukendt": "Ukendt"}[ministerium["vaerdi"]]
        return paastand(navn, ministerium["sikkerhed"], ministerium["metode"], fra)
    kant = next(k for k in data.kanter(dok["id"])["ressortansvar", "ind"] if k["from"] == ministerium["vaerdi"])
    return paastand(data.link(ministerium["vaerdi"], fra), kant["sikkerhed"], kant["metode"], fra)


def paastand(vaerdi: str, sikkerhed: str, metode: str, fra: str) -> str:
    return f"{vaerdi} ({md.sikkerhed(sikkerhed, fra)}, {etiket('metode', metode)})"
