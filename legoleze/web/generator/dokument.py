from __future__ import annotations

import re
from collections import Counter
from collections.abc import Iterator
from datetime import date, timedelta

import lister
import lovtekst
import md
import register
import relationer
from data import Data, udstedt
from etiketter import etiket

IKRAFTTRAEDEN = re.compile(
    r"(?m)^(?!>)(?:.*?(?:[.>]|\[\^n\d+\]) )?((?:Loven|Bekendtgørelsen|Anordningen|Cirkulæret|Cirkulæreskrivelsen|Vejledningen|Skrivelsen|Dette cirkulære"
    r"|Denne (?:lov|bekendtgørelse|vejledning|cirkulæreskrivelse|skrivelse|BL)) (?:(?:afløser|erstatter) [^,§\n]*? og )?(?:træder i kraft|(?:er gældende|gælder|finder anvendelse|har virkning) fra(?: og med)?) (?:den )?"
    rf"(\d{{1,2}})\. ({'|'.join(lister.MAANEDER)}) (?:i )?(\d{{4}})\b.*?\.)(?=(?:</\w+>|\[\^n\d+\])*(?:\s+[A-ZÆØÅ<]|$))"
)
AENDRINGSTYPER = {
    "ændringslov": ("ændringslov", "ændringslove"),
    "ændringsbekendtgørelse": ("ændringsbekendtgørelse", "ændringsbekendtgørelser"),
    "ændringsanordning": ("ændringsanordning", "ændringsanordninger"),
    "lov": ("lov", "love"),
    "ikrafttrædelsesbekendtgørelse": ("ikrafttrædelsesbekendtgørelse", "ikrafttrædelsesbekendtgørelser"),
    "ikrafttrædelsesanordning": ("ikrafttrædelsesanordning", "ikrafttrædelsesanordninger"),
}


def sider(data: Data) -> Iterator[tuple[str, str, str]]:
    for dok in data.gaeldende.values():
        if data.har_side(dok):
            sti = data.sti(dok["id"])
            yield sti, *side(data, dok, sti)


def side(data: Data, dok: dict, fra: str) -> tuple[str, str]:
    titel = md.titel(dok["navn"])
    kaldenavn = data.kaldenavn(dok["id"])
    ministerium = ministerienavn(data, dok)
    tekst = lovtekst.afsnit(data, dok["id"])
    har_tekst = lovtekst.er_vist(tekst)
    afsnit, uddrag = lovtekst.uddrag(tekst, fra)
    dele = [
        md.forside(f"{kaldenavn} – {titel}" if kaldenavn else titel, data.maerke(dok)),
        lister.typekrummer(data, dok, fra),
        md.esc(" · ".join(filter(None, [data.nummer(dok), etiket("dokumenttype", dok["type"]), ministerium]))),
        f"# {md.esc(titel)} {md.SKJUL}",
        f"Kaldes også {md.esc(kaldenavn)}" if kaldenavn else "",
        lister.statuslinje(dok, ikrafttraeden(dok, tekst) + " · [Gå til teksten](#tekst)" if har_tekst else ""),
        ophaevelse(data, dok, fra),
        advarsel(data, dok, fra),
        oplysninger(data, dok, fra),
        "Oplysninger om senere ændringer er ikke fuldstændige.",
        relationer.sektioner(data, dok["id"], fra, relationer.MAKS_AABNE_OVER_TEKST if har_tekst else relationer.MAKS_AABNE_RAEKKER),
        afsnit,
        register.fra_registeret(data, data.noder_for(dok["id"]), dok["id"], fra),
    ]
    return "\n\n".join(filter(None, dele)) + "\n", uddrag


def ikrafttraeden(dok: dict, tekst: str) -> str:
    """Retsinformation fører også et dokument som gældende, før det er trådt i kraft."""
    for saetning, dag, maaned, aar in IKRAFTTRAEDEN.findall(tekst):
        if f"{aar}-{lister.MAANEDER.index(maaned) + 1:02}-{int(dag):02}" > dok["status"]["pr"]:
            ren = re.sub(r"<[^>]+>|\[\^n\d+\]", "", saetning).replace('"', "&quot;")
            return f" · **Ifølge teksten: »{ren}«**"
    return ""


def ophaevelse(data: Data, dok: dict, fra: str) -> str:
    """Retsinformation markerer et dokument som historisk, når ophævelsen er udstedt, også når den først virker senere."""
    if not (ophaeves := dok["status"].get("ophaeves")):
        return ""
    dag = md.dato(ophaeves["dag"])
    sidste = md.dato((date.fromisoformat(ophaeves["dag"]) - timedelta(days=1)).isoformat())
    ved = lister.raekke(data, ophaeves["vaerdi"], fra)
    usikker = f" · {md.sikkerhed(ophaeves['sikkerhed'], fra)}" if ophaeves["sikkerhed"] != "verificeret" else ""
    historisk = "Retsinformation viser allerede dokumentet som historisk, selv om det gælder indtil da."
    if foelger := ophaeves.get("foelger"):
        titel = f"Gælder sandsynligvis kun til og med {sidste}"
        tekst = (
            f"Dokumentet ændrer {lister.raekke(data, foelger, fra)}. Den regel bliver ophævet {dag} ved {ved}. "
            f"Vi går ud fra, at ændringen falder væk samme dag{usikker}. {historisk}"
        )
    else:
        titel = f"Ophæves {dag}"
        tekst = f"Dokumentet gælder til og med {sidste}. Fra {dag} er det ophævet ved {ved}{usikker}. {historisk}"
    return f'!!! warning "{titel}"\n\n    {tekst}'


def advarsel(data: Data, dok: dict, fra: str) -> str:
    linjer = relationer.aendringer(data, dok["id"], fra)
    if not linjer:
        return ""
    typer = Counter(d["type"] for d, _ in linjer)
    if ukendte := typer.keys() - AENDRINGSTYPER.keys():
        raise SystemExit(f"Ukendt type ændring: {', '.join(sorted(ukendte))} mangler i AENDRINGSTYPER i generator/dokument.py ({dok['id']})")
    senere = relationer.senere(dok, linjer)
    antal = [f"{n} {senere}{navne[n > 1]}" for type_, navne in AENDRINGSTYPER.items() if (n := typer[type_])]
    tekst = " og ".join(filter(None, [", ".join(antal[:-1]), antal[-1]]))
    boks = "???" if len(linjer) > relationer.MAKS_AABNE_AENDRINGER else "!!!"
    return "\n".join([f'{boks} warning "Ændret af {tekst}. Teksten er som udstedt."', "", *(f"    - {linje}" for _, linje in linjer)])


def oplysninger(data: Data, dok: dict, fra: str) -> str:
    udsteder = dok["udstedt_af"]
    navn = udstedernavn(udsteder)
    raekker = [
        ("Type", etiket("dokumenttype", dok["type"])),
        ("Udstedt", md.dato(udstedt(dok)) or "Ikke angivet"),
        ("Ressort", ressort(data, dok, fra)),
        ("Udstedt af", paastand(md.esc(navn), udsteder["sikkerhed"], etiket("metode", udsteder["metode"]), fra)),
        ("Emne", emne(data, dok, fra)),
    ]
    if myndighed := dok.get("administrerende_myndighed"):
        raekker.insert(4, ("Administrerende myndighed", md.esc(myndighed)))
    if (post := data.tekst.get(dok["id"])) and (kundgjort := lovtekst.kundgjort(data.rod / post["xml"], data.bekendtgjort(dok))):
        dag, tidende = kundgjort
        raekker.insert(2, ("Kundgjort", f"{md.dato(dag)} i {md.esc(tidende)}"))
    if dok["territorium"] != "DK":
        raekker.append(("Område", etiket("territorium", dok["territorium"])))
    if ikraft := [d for d, metode in data.aendret_af(dok["id"]) if relationer.saetter_i_kraft(d, metode)]:
        raekker.append(("Sat i kraft ved", "<br>".join(lister.raekke(data, d["id"], fra) for d in ikraft)))
    return "\n".join([f"## Oplysninger {md.SKJUL}", "", "| Felt | Oplysning |", "|---|---|", *(f"| {felt} | {vaerdi} |" for felt, vaerdi in raekker)])


def udstedernavn(udsteder: dict) -> str:
    """Et bogstavpræfiks, som flere ministerier har brugt, fastslår ikke, hvem af dem der udstedte dokumentet."""
    navne = udsteder["vaerdi"].split(" / ")
    if udsteder["metode"] == "praefiks-manuel" and len(navne) > 1:
        return f"Ikke fastslået: {', '.join(navne[:-1])} eller {navne[-1]}"
    return {"ukendt": "Ukendt"}.get(udsteder["vaerdi"], udsteder["vaerdi"])


def emne(data: Data, dok: dict, fra: str) -> str:
    if not (slug := dok.get("retsomraade")):
        return "Ikke angivet"
    return f"[{md.esc(data.emne(slug))}]({md.relativ(f'emner/{slug}/index.md', fra)}) · maskinelt klassificeret"


def ministerienavn(data: Data, dok: dict) -> str:
    id = (dok.get("ministerium") or {}).get("vaerdi")
    return data.navn(id) if id in data.noder else ""


def ressort(data: Data, dok: dict, fra: str) -> str:
    ministerium = dok.get("ministerium")
    if not ministerium:
        return "Ikke angivet"
    if ministerium["vaerdi"] not in data.noder:
        navn = {"ingen": "Intet ministerium", "ukendt": "Ukendt"}[ministerium["vaerdi"]]
        return paastand(navn, ministerium["sikkerhed"], etiket("metode", ministerium["metode"]), fra)
    kant = next(k for k in data.kanter(dok["id"])["ressortansvar", "ind"] if k["from"] == ministerium["vaerdi"])
    vist = paastand(data.link(ministerium["vaerdi"], fra), kant["sikkerhed"], relationer.metoder(kant), fra)
    return " · ".join([vist, *relationer.gyldig_fra(kant), md.kildeliste(kant["kilder"])]) + relationer.begrundelse(data, kant, fra)


def paastand(vaerdi: str, sikkerhed: str, metode: str, fra: str) -> str:
    if (vaerdi, sikkerhed) == ("Ukendt", "ukendt"):
        return vaerdi if metode == etiket("metode", "ingen") else f"{vaerdi} · {metode}"
    return f"{vaerdi} · {md.sikkerhed(sikkerhed, fra)} {metode}"
