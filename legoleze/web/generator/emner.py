from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterator
from itertools import groupby

import lister
import md
from data import Data
from etiketter import LAG, emner_af_domaene, etiket

MAKS_HENVISTE = 25
LOVTYPER = ("lov", "lovbekendtgørelse")
UDEN_EMNE = "uden-emne"
MASKINELT = "Emnerne er tildelt maskinelt og kan være forkerte."


def sider(data: Data) -> Iterator[tuple[str, str]]:
    emner = defaultdict(lambda: defaultdict(list))
    for id, dok in data.gaeldende.items():
        if data.har_side(dok):
            emner[dok.get("retsomraade") or UDEN_EMNE][data.lag(dok)].append(id)
    navne = {slug: data.emne(slug) for slug in emner if slug != UDEN_EMNE}
    navne = {slug: navne[slug] for slug in sorted(navne, key=lambda s: data.emner[s]["orden"])}
    if UDEN_EMNE in emner:
        navne[UDEN_EMNE] = "Uden emne"
    antal = {slug: sum(map(len, emner[slug].values())) for slug in navne}
    yield "emner/index.md", oversigt(data, navne, antal)

    kilder = defaultdict(set)
    for id in data.ids_i_mappe("kilder"):
        for domaene in data.noder[id].get("domaener") or []:
            for slug in emner_af_domaene(domaene, data.emner):
                kilder[slug].add(id)
    for slug, navn in navne.items():
        yield f"emner/{slug}/index.md", nav(data, slug, navn, emner[slug], kilder[slug])
        for lag, ids in emner[slug].items():
            yield from liste(data, slug, navn, lag, ids)


def oversigt(data: Data, navne: dict[str, str], antal: dict[str, int]) -> str:
    def punkt(slug: str) -> str:
        return f"[{md.esc(navne[slug])}]({slug}/index.md) ({md.tal(antal[slug])})"

    dele = [md.forside("Emner", "Emner"), "# Emner", f"Gældende regler og vejledninger ordnet efter emne. Tallet er antal dokumenter. {MASKINELT}"]
    for gruppe, slugs in groupby((s for s in navne if s != UDEN_EMNE), key=lambda s: data.emner[s]["gruppe"]):
        dele += [f"## {md.esc(gruppe)} {md.SKJUL}", "\n".join(f"- {punkt(slug)}" for slug in slugs)]
    if UDEN_EMNE in navne:
        dele += [f"## Øvrige {md.SKJUL}", f"{punkt(UDEN_EMNE)}: dokumenter, der ikke har fået et emne."]
    return "\n\n".join(dele) + "\n"


def nav(data: Data, slug: str, navn: str, ids_i_lag: dict[str, list[str]], kilder: set[str]) -> str:
    fra = f"emner/{slug}/index.md"
    dele = [
        md.forside(navn, "Emner"),
        md.broedkrumme("[Emner](../index.md)", md.esc(navn)),
        md.h1(navn),
        MASKINELT,
    ]
    love = [id for id in ids_i_lag.get("regler", []) if data.gaeldende[id]["type"] in LOVTYPER]
    antal = {id: n for id in love if (n := henvisninger(data, id))}
    if antal:
        love = sorted(lister.sorter(data, list(antal)), key=antal.get, reverse=True)[:MAKS_HENVISTE]
        dele += [
            f"## Mest henviste {md.SKJUL}",
            (
                "Rækkefølgen viser, hvor mange henvisninger hver lov og lovbekendtgørelse har fra gældende dokumenter "
                "og fra kilderne i registeret: flest står øverst. Den siger ikke, hvad der er vigtigst."
            ),
            "\n".join(f"- {lister.raekke(data, id, fra)}: {md.tal(antal[id])} {'henvisning' if antal[id] == 1 else 'henvisninger'}" for id in love),
        ]
    dele += [
        f"## Alle dokumenter {md.SKJUL}",
        "\n".join(f"- [{etiket('lag', lag)}]({lag}/index.md) ({md.tal(len(ids_i_lag[lag]))})" for lag in LAG if lag in ids_i_lag),
    ]
    if kilder:
        dele += [
            f"## Kilder {md.SKJUL}",
            "\n".join(
                f"- {data.link(id, fra)}, {etiket('nodetype', data.noder[id]['type'])}"
                for id in sorted(kilder, key=lambda id: (data.navn(id).casefold(), id))
            ),
        ]
    return "\n\n".join(dele) + "\n"


def henvisninger(data: Data, id: str) -> int:
    kanter = data.kanter(id).get(("henviser_til", "ind"), [])
    return sum(k["from"] not in data.dokumenter or k["from"] in data.gaeldende for k in kanter)


def liste(data: Data, slug: str, navn: str, lag: str, ids: list[str]) -> Iterator[tuple[str, str]]:
    sti, titel = f"emner/{slug}/{lag}", f"{navn}: {etiket('lag', lag).lower()}"
    indhold, aarssider = lister.liste(data, ids, sti, titel, krummer=[("Emner", "emner/index.md"), (navn, f"emner/{slug}/index.md"), (etiket("lag", lag), f"{sti}/index.md")])
    dele = [
        md.forside(titel, soegbar=False),
        md.broedkrumme("[Emner](../../index.md)", f"[{md.esc(navn)}](../index.md)", etiket("lag", lag)),
        f"# {md.esc(titel)}",
        f"{lister.dokumenter(len(ids))}{' fordelt på år' if len(ids) > lister.MAKS_RAEKKER else ', nyeste først'}.",
        indhold,
    ]
    yield f"{sti}/index.md", "\n\n".join(dele) + "\n"
    yield from aarssider
