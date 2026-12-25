from __future__ import annotations

import re
from collections import defaultdict
from collections.abc import Callable, Iterator
from itertools import groupby

import md
from data import EU_TYPER, Data, aar, mappe, udstedt
from etiketter import LAG, etiket

MAKS_RAEKKER = 500
MED_EGNE_SIDER = ("regler", "vejledning")
UDEN_DATO = "uden-dato"
MAANEDER = "januar februar marts april maj juni juli august september oktober november december".split()
INDLEDNING = {
    "regler": "Love, bekendtgørelser og andre bindende regler. Hvert dokument har sin egen side.",
    "vejledning": "Vejledninger, cirkulærer og andre dokumenter, der forklarer regler eller retter sig mod myndigheder. Hvert dokument har sin egen side.",
    "praksis": "Domme, afgørelser og udtalelser. De er ikke regler. Dokumenterne står på lister efter type og år med link til Retsinformation.",
    "forarbejder": "Lovforslag, betænkninger og andre dokumenter fra Folketinget. De er ikke regler. "
    "Dokumenterne står på lister efter type og år med link til Retsinformation.",
}


def sider(data: Data) -> Iterator[tuple[str, str]]:
    for lag in LAG:
        yield f"{lag}/index.md", hub(data, lag)
    for (lag, type_), ids in sorted(data.typer.items()):
        yield from (typesider if lag in MED_EGNE_SIDER else raekkesider)(data, lag, type_, ids)


def hub(data: Data, lag: str) -> str:
    typer = sorted(((type_, len(ids)) for (lag_, type_), ids in data.typer.items() if lag_ == lag), key=lambda t: (-t[1], t[0]))
    grupper = defaultdict(list)
    for type_, antal in typer:
        aendrer = lag in MED_EGNE_SIDER and type_.startswith(("ændr", "ikrafttrædelse"))
        grupper[aendrer].append(f"- [{etiket('dokumenttype', type_)}]({mappe(type_)}/index.md) ({md.tal(antal)})")
    dele = [
        md.forside(etiket("lag", lag), etiket("lag", lag)),
        f"# {etiket('lag', lag)}",
        INDLEDNING[lag],
        f"{dokumenter(sum(antal for _, antal in typer))}.",
        "\n".join(grupper[False]),
    ]
    if grupper[True]:
        dele += [
            f"## Ændring og ikrafttræden {md.SKJUL}",
            "Dokumenter, der ændrer andre dokumenter eller sætter dem i kraft. Dokumenter, der kun ophæver andre, står under deres egen type ovenfor.",
            "\n".join(grupper[True]),
        ]
    return "\n\n".join(dele) + "\n"


def typesider(data: Data, lag: str, type_: str, ids: list[str]) -> Iterator[tuple[str, str]]:
    titel, sti = etiket("dokumenttype", type_), f"{lag}/{mappe(type_)}"
    indhold, aarssider = liste(data, ids, sti, titel, krummer=[(etiket("lag", lag), f"{lag}/index.md"), (titel, f"{sti}/index.md")])
    antal = f"{dokumenter(len(ids))}{' fordelt på år' if len(ids) > MAKS_RAEKKER else ', nyeste først'}."
    yield typeforside(lag, type_, f"{antal}\n\n{indhold}", soegbar=False)
    yield from aarssider


def raekkesider(data: Data, lag: str, type_: str, ids: list[str]) -> Iterator[tuple[str, str]]:
    titel, sti = etiket("dokumenttype", type_), f"{lag}/{mappe(type_)}"
    efter_aar = fordel(data, ids)
    yield typeforside(lag, type_, f"{dokumenter(len(ids))} fordelt på år.\n\n{aarsindeks(efter_aar, sti, f'{sti}/index.md')}")
    for aar_, aarets in efter_aar.items():
        dele = [
            md.forside(f"{titel} {aarsnavn(aar_).lower()}", etiket("lag", lag)),
            md.broedkrumme(f"[{etiket('lag', lag)}](../index.md)", f"[{titel}](index.md)", aarsnavn(aar_)),
            f"# {titel} {aarsnavn(aar_).lower()} {md.SKJUL}",
            f"{dokumenter(len(aarets))}{'' if aar_ == UDEN_DATO else ', nyeste først'}.",
        ]
        for maaned, ids_ in groupby(aarets, key=lambda id: tid(data, id)[:7]):
            dele.append(f"## {maanedsnavn(maaned)} {md.SKJUL}")
            for id in ids_:
                dok = data.gaeldende[id]
                linje = [md.esc(data.nummer(dok)), md.dato(udstedt(dok)) or "Uden dato", md.kilder(dok["kilder"])]
                dele += [f"### {md.esc(data.navn(id))} {{ #{id} }}", " · ".join(linje)]
        yield f"{sti}/{aar_}.md", "\n\n".join(dele) + "\n"


def typeforside(lag: str, type_: str, indhold: str, soegbar: bool = True) -> tuple[str, str]:
    titel = etiket("dokumenttype", type_)
    dele = [
        md.forside(titel, etiket("lag", lag) if soegbar else None, soegbar),
        md.broedkrumme(f"[{etiket('lag', lag)}](../index.md)", titel),
        f"# {titel} {md.SKJUL}",
        indhold,
    ]
    return f"{lag}/{mappe(type_)}/index.md", "\n\n".join(dele) + "\n"


def typekrummer(data: Data, dok: dict, fra: str) -> str:
    lag, type_ = data.lag(dok), dok["type"]
    sti = f"{lag}/{mappe(type_)}"
    aarstal = aarsnavn(aar(dok))
    if len(data.typer[lag, type_]) > MAKS_RAEKKER:
        aarstal = f"[{aarstal}]({md.relativ(f'{sti}/{aar(dok)}.md', fra)})"
    return md.broedkrumme(
        f"[{etiket('lag', lag)}]({md.relativ(f'{lag}/index.md', fra)})",
        f"[{etiket('dokumenttype', type_)}]({md.relativ(f'{sti}/index.md', fra)})",
        aarstal,
    )


def statuslinje(dok: dict, ekstra: str = "") -> str:
    return f'!!! success "Gældende pr. {md.dato(dok["status"]["pr"])} · {md.kilde(dok["kilder"][0], "Læs på Retsinformation")}{ekstra}"'


def raekke(data: Data, id: str, fra: str) -> str:
    dok = data.gaeldende.get(id)
    if not dok:
        return data.link(id, fra)
    nummer, dato = data.nummer(dok), md.dato(udstedt(dok))
    return ", ".join(filter(None, [data.link(id, fra), md.esc(nummer), "" if dato.replace("-", "/") in nummer else dato]))


def liste(
    data: Data,
    ids: list[str],
    sti: str,
    titel: str,
    fra: str | None = None,
    raekke: Callable[[Data, str, str], str] = raekke,
    krummer: list[tuple[str, str]] | None = None,
) -> tuple[str, Iterator[tuple[str, str]]]:
    """Indholdet til siden `fra` (ellers sti/index.md) og årssiderne i mappen `sti`. Op til 500 rækker giver ingen årssider.

    `krummer` er titel og sti på siderne over årssiderne, yderste først. Uden dem er det kun `fra`.
    """
    fra = fra or f"{sti}/index.md"
    if len(ids) <= MAKS_RAEKKER:
        return punkter(data, sorter(data, ids), fra, raekke), iter(())
    efter_aar = fordel(data, ids)
    krummer = krummer or [(titel, fra)]
    return aarsindeks(efter_aar, sti, fra), (aarsside(data, aar_, aarets, sti, titel, krummer, raekke) for aar_, aarets in efter_aar.items())


def aarsside(
    data: Data, aar_: str, ids: list[str], sti: str, titel: str, krummer: list[tuple[str, str]], raekke: Callable[[Data, str, str], str]
) -> tuple[str, str]:
    egen = f"{sti}/{aar_}.md"
    dele = [
        md.forside(f"{titel} {aarsnavn(aar_).lower()}", soegbar=False),
        md.broedkrumme(*(f"[{md.esc(navn)}]({md.relativ(side, egen)})" for navn, side in krummer), aarsnavn(aar_)),
        f"# {md.esc(titel)} {aarsnavn(aar_).lower()}",
        punkter(data, ids, egen, raekke),
    ]
    return egen, "\n\n".join(dele) + "\n"


def punkter(data: Data, ids: list[str], fra: str, raekke: Callable[[Data, str, str], str]) -> str:
    return "\n".join(f"- {raekke(data, id, fra)}" for id in ids)


def tid(data: Data, id: str) -> str:
    if dok := data.dokumenter.get(id):
        return udstedt(dok)
    post = data.noder.get(id) or data.eu.get(id)
    if not post or post["type"] not in EU_TYPER:
        return ""
    if (aar_ := id.split("-")[2]).isdigit():
        return aar_
    # En doms sagsnummer har kun årstallet for sagens start, så afsigelsens år læses i navnet.
    afsagt = re.search(r" af \d{1,2}\. [a-z]+ (\d{4})\b", data.navn(id))
    return afsagt[1] if afsagt else ""


def sorter(data: Data, ids: list[str]) -> list[str]:
    efter_navn = sorted(ids, key=lambda id: (data.navn(id).casefold(), id))
    return sorted(efter_navn, key=lambda id: (data.sti(id) is not None, tid(data, id)), reverse=True)


def fordel(data: Data, ids: list[str]) -> dict[str, list[str]]:
    efter_aar = defaultdict(list)
    for id in sorter(data, ids):
        efter_aar[tid(data, id)[:4] or UDEN_DATO].append(id)
    return dict(efter_aar)


def aarsindeks(efter_aar: dict[str, list[str]], sti: str, fra: str) -> str:
    linjer = []
    for tiaar, aarene in groupby(sorted(efter_aar, key=lambda a: (a != UDEN_DATO, a), reverse=True), key=lambda a: a[:3]):
        links = [f"[{aarsnavn(a)}]({md.relativ(f'{sti}/{a}.md', fra)}) ({md.tal(len(efter_aar[a]))})" for a in aarene]
        aarti = f"{tiaar}0'erne: " if tiaar.isdigit() else ""
        linjer.append(f"- {aarti}{' · '.join(links)}")
    return "\n".join(linjer)


def dokumenter(antal: int) -> str:
    return f"{md.tal(antal)} {'dokument' if antal == 1 else 'dokumenter'}"


def aarsnavn(aar_: str) -> str:
    return "Uden dato" if aar_ == UDEN_DATO else aar_


def maanedsnavn(maaned: str) -> str:
    aar_, _, nummer = maaned.partition("-")
    if not nummer:
        return f"{aar_}, dag ikke angivet" if aar_ else "Uden dato"
    return f"{MAANEDER[int(nummer) - 1].capitalize()} {aar_}"


def huller(data: Data, id: str, fra: str) -> str:
    return "\n".join(
        f"- **{data.prosa(hul['emne'], fra)}** ({etiket('hultype', hul['type'])}): {data.prosa(hul['beskrivelse'], fra)} Kilder: {md.kilder(hul.get('kilder') or [])}."
        for hul in data.huller_for(id)
    )
