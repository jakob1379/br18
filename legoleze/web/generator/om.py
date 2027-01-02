from __future__ import annotations

import re
from collections import Counter, defaultdict
from collections.abc import Iterator
from itertools import groupby

import md
from data import Data, gaeldende, mappe
from etiketter import etiket
from lister import dokumenter

ID_I_PARENTES = re.compile(r" \([a-z0-9]+(?:-[a-z0-9]+)+\)")
MARKERINGER = {
    "verificeret": "Oplysningen er fundet i en officiel eller primær kilde. I dele af registeret er den kun set i et uddrag fra en søgning, ikke på selve siden.",
    "sandsynlig": "Oplysningen er udledt eller ikke bekræftet direkte. Den kan være forkert.",
    "ukendt": "Der er ikke fundet grundlag for oplysningen.",
}
UDEN_TEKST = "Resten er enten ikke hentet, eller også har Retsinformations XML ingen tekst."
PLACERING = {
    "regler": "Alt fra Lovtidende A, B og C samt de administrative forskrifter hos Retsinformation, der fastsætter regler.",
    "vejledning": "Vejledninger, cirkulærer og skrivelser fra Ministerialtidende og de andre administrative forskrifter hos Retsinformation.",
    "praksis": ("Domme, afgørelser og udtalelser, herunder endelige administrative afgørelser fra Ministerialtidende og udtalelser fra "
                "Folketingets Ombudsmand. De er ikke regler."),
    "forarbejder": "Dokumenter fra Folketingstidende, fx lovforslag og betænkninger. De er ikke regler.",
}


def sider(data: Data) -> Iterator[tuple[str, str]]:
    datoer = sorted({d["status"]["pr"] for d in data.gaeldende.values()})
    pr = f"pr. {md.dato(datoer[0])}" if len(datoer) == 1 else f"mellem {md.dato(datoer[0])} og {md.dato(datoer[-1])}"
    yield "index.md", forsiden(data, pr)
    yield md.LEGENDE, om_data(data, pr)
    yield "om/huller.md", huller(data)
    yield "om/regeringen.md", regeringen(data)


def antal(n: int, ental: str, flertal: str) -> str:
    return f"{md.tal(n)} {ental if n == 1 else flertal}"


def lagtal(data: Data) -> Counter[str]:
    tal = Counter()
    for (lag, _), ids in data.typer.items():
        tal[lag] += len(ids)
    return tal


def tekstdaekning(data: Data) -> tuple[int, int]:
    med_side = [id for id, dok in data.gaeldende.items() if data.har_side(dok)]
    return sum(bool(data.tekst.get(id, {}).get("n_tegn")) for id in med_side), len(med_side)


def soegeeksempler(data: Data) -> list[str]:
    kandidater = [
        id
        for id, dok in data.gaeldende.items()
        if dok["type"] in ("lov", "lovbekendtgørelse") and data.har_side(dok) and data.maerke(dok) == "Regler" and data.kaldenavn(id)
    ]
    if not kandidater:
        return []
    id = max(kandidater, key=lambda i: (sum(map(len, data.kanter(i).values())), i))
    return [
        f"- **Kortnavn:** skriv »{md.esc(data.kaldenavn(id))}«.",
        f"- **Nummer:** skriv »{md.esc(data.nummer(data.gaeldende[id]))}«.",
        (f"- **Kun regler:** skriv »{md.esc(data.navn(id))}«, tryk på filterikonet til højre i søgefeltet, og vælg **Regler**. "
         "Uden filteret kan lovforslag og ændringslove ligge øverst."),
    ]


def forsiden(data: Data, pr: str) -> str:
    lag = lagtal(data)
    emnehubs = len({dok["retsomraade"] for dok in data.gaeldende.values() if dok.get("retsomraade") and data.har_side(dok)})
    med_tekst, med_side = tekstdaekning(data)
    myndigheder, eu, kilder = (len(data.ids_i_mappe(m)) for m in ("myndigheder", "eu", "kilder"))
    kort = [
        ("[Emner](emner/index.md)", f"{antal(emnehubs, 'emne', 'emner')}. Find regler og vejledninger efter område."),
        ("[Regler](regler/index.md)", f"{dokumenter(lag['regler'])}: love, bekendtgørelser og andre regler."),
        ("[Vejledning](vejledning/index.md)", f"{dokumenter(lag['vejledning'])}: vejledninger, cirkulærer og skrivelser."),
        ("[Praksis](praksis/index.md)", f"{dokumenter(lag['praksis'])}: domme, afgørelser og udtalelser."),
        ("[Forarbejder](forarbejder/index.md)", f"{dokumenter(lag['forarbejder'])}: lovforslag og betænkninger."),
        ("[Myndigheder](myndigheder/index.md)", f"{antal(myndigheder, 'myndighed', 'myndigheder')}, nævn og domstole, også nedlagte."),
        ("[EU](eu/index.md)", f"{antal(eu, 'EU-retsakt', 'EU-retsakter')} med betydning for danske regler."),
        ("[Kilder](kilder/index.md)", f"{antal(kilder, 'kilde', 'kilder')}: datakilder og retskilder uden egen dokumentside."),
    ]
    dele = [
        md.forside("Gældende dansk ret", soegbar=False),
        "# Gældende dansk ret",
        "En oversigt over dansk ret og de myndigheder, der står bag: love, bekendtgørelser, vejledninger, afgørelser og lovforslag.",
        (f'!!! warning "Uofficiel oversigt"\n\n    Siden er ikke en officiel kilde. Retsinformation er den autoritative kilde. '
         f"Dokumenternes status er opgjort {pr} og kan være ændret siden."),
        '<div class="grid cards" markdown>',
        *(f"-   **{titel}**\n\n    ---\n\n    {tekst}" for titel, tekst in kort),
        "</div>",
        "## Sådan søger du",
        "Søgefeltet øverst finder titler, numre, kortnavne, myndigheder og huller i data.",
        "\n".join(soegeeksempler(data)),
        "## Det finder du ikke her",
        "\n".join([
            "- **Lovteksten kan ikke søges.** Åbn dokumentet, og brug browserens søgning på siden.",
            "- **Registerets noter, begrundelser og oplysninger om myndigheder og kilder kan heller ikke søges.** Søgningen finder kun navnene; resten står på siderne.",
            (f"- **Ikke alle dokumenter vises med tekst.** Vi har teksten til {md.tal(med_tekst)} af {md.tal(med_side)} dokumenter "
             f"i Regler og Vejledning. {UDEN_TEKST}"),
            "- **Domme, afgørelser, lovforslag og betænkninger har ikke egne sider**, kun en linje på en liste med link til Retsinformation.",
            (f"- **Dokumenter, der ikke længere gælder, er ikke med.** Vi har udeladt {dokumenter(len(data.dokumenter) - len(data.gaeldende))}, "
             "som Retsinformation har markeret som historiske. Dokumenter, der har samme markering, men først ophæves senere, er med, når vi har kunnet læse dagen. "
             "Fører registeret stadig en retskilde som aktiv, har den en side under Kilder uden dokumentets tekst."),
            (f"- **Der er kendte huller.** Se [{antal(len(data.register['huller']), 'hul', 'huller')} og "
             f"{antal(len(data.register['uafklarede_konflikter']), 'uafklaret konflikt', 'uafklarede konflikter')}](om/huller.md)."),
        ]),
        "Læs mere om [metoden og markeringerne](om/index.md) og om [regeringen og ændringer i ministeriernes ansvar](om/regeringen.md).",
    ]
    return "\n\n".join(filter(None, dele)) + "\n"


def placering(data: Data) -> Iterator[str]:
    for lag, forklaring in PLACERING.items():
        typer = sorted(etiket("dokumenttype", type_) for lag_, type_ in data.typer if lag_ == lag)
        yield f"- **{etiket('lag', lag)}:** {forklaring} Typer lige nu: {', '.join(typer) or 'ingen'}."


def udgaaede(data: Data, fra: str) -> list[str]:
    noder = [
        node
        for _, node in sorted(data.noder.items())
        if (dok := data.dokumenter.get(node.get("katalog_id"))) and not gaeldende(dok)
    ]
    aktive = sum(node["status"] == "aktiv" for node in noder)
    linjer = []
    for node in noder:
        status = etiket("nodestatus", node["status"])
        if node["status"] == "aktiv":
            status = f"**{status} i registeret, selv om dokumentet ikke gælder**"
        navn, link = md.titel(node["navn"]), data.link(node["id"], fra)
        samme = data.navn(data.egen_id(node["id"])).casefold().startswith(navn.casefold())
        linjer.append(f"- {link} · {status}" if samme else f"- {md.esc(navn)} ({status}): {link}")
    return [
        f"## Retskilder med et dokument, der ikke længere gælder {md.SKJUL}",
        (f"{antal(len(noder), 'retskilde', 'retskilder')} i registeret peger på et dokument, som Retsinformation har markeret som historisk. "
         f"{md.tal(aktive)} af dem står stadig som aktiv og har en side under Kilder. De øvrige har ikke en egen side."),
        "\n".join(linjer),
    ]


def om_data(data: Data, pr: str) -> str:
    med_tekst, med_side = tekstdaekning(data)
    sidedokumenter = [dok for dok in data.gaeldende.values() if data.har_side(dok)]
    uden_ministerium = sum((dok.get("ministerium") or {}).get("vaerdi") not in data.noder for dok in sidedokumenter)
    uden_emne = sum(not dok.get("retsomraade") for dok in sidedokumenter)
    tidlige = sum("ophaeves" in dok["status"] for dok in data.gaeldende.values())
    dele = [
        md.forside("Om data"),
        "# Om data",
        "Sådan er oversigten lavet, og det skal du vide, før du bruger den.",
        f"## Metode {md.SKJUL}",
        "\n".join([
            f"- **Dokumenter:** oplysninger fra Retsinformation om {dokumenter(len(data.gaeldende))}, som stod som gældende, da status blev opgjort {pr}.",
            (f"- **Register:** {md.tal(len(data.noder))} opslag om myndigheder, kilder og centrale regler og "
             f"{antal(len(data.register['edges']), 'sammenhæng', 'sammenhænge')} mellem dem. Registeret er bygget op med hjælp fra "
             "sprogmodeller. Oplysningerne står med kilde og markering."),
            "- **Sammenhænge mellem dokumenter:** nogle kommer fra Retsinformation, andre er fundet i teksten eller klassificeret maskinelt.",
        ]),
        f"## Markeringer {md.SKJUL}",
        *(f"### {navn} {{ #{navn} data-search-exclude }}\n\n{forklaring}" for navn, forklaring in MARKERINGER.items()),
        f"## Regler, Vejledning, Praksis og Forarbejder {md.SKJUL}",
        ("Hvor et dokument står, afgøres af, hvor Retsinformation har det, og hvilken type det har. "
         "Regler, der kun ændrer, ophæver eller sætter andre regler i kraft, har mærket Ændringsregler i søgningen."),
        "\n".join(placering(data)),
        f"## Kendte begrænsninger {md.SKJUL}",
        "\n".join([
            "- Status og tekst er et øjebliksbillede. Teksten er som udstedt, ikke sammenskrevet med senere ændringer.",
            ("- Retsinformation markerer et dokument som historisk, når reglen, der ophæver det, er udstedt, også når ophævelsen først virker senere. "
             "Har vi kunnet læse dagen i den ophævende regel, står dokumentet her som gældende indtil da, og siden siger det. "
             f"Lige nu er det {dokumenter(tidlige)}. Ellers følger vi Retsinformations markering, så et dokument kan mangle her, selv om det stadig gælder."),
            "- Oplysninger om senere ændringer er ikke fuldstændige.",
            (f"- Lovteksten kan ikke søges, og vi har kun teksten til {md.tal(med_tekst)} af {md.tal(med_side)} dokumenter i Regler og Vejledning. "
             f"{UDEN_TEKST}"),
            (f"- Ministerium mangler på {md.tal(uden_ministerium)} og emne på {md.tal(uden_emne)} af de samme {md.tal(med_side)} dokumenter. "
             "Hvor de står, er de ofte klassificeret maskinelt eller overtaget fra den lovgivning, dokumentet hører under. Så er der ingen kilde."),
            "- Knapper og optælling i søgefeltet er på engelsk.",
            "- Se også [de kendte huller](huller.md).",
        ]),
        *udgaaede(data, md.LEGENDE),
    ]
    return "\n\n".join(filter(None, dele)) + "\n"


def anker(praefiks: str, overskrift: str, brugte: set[str]) -> str:
    grund = f"{praefiks}-" + re.sub(r"[^a-z0-9]+", "-", mappe(overskrift.lower())).strip("-")
    navn, nr = grund, 2
    while navn in brugte:
        navn, nr = f"{grund}-{nr}", nr + 1
    brugte.add(navn)
    return navn


def huller(data: Data) -> str:
    fra = "om/huller.md"
    alle, konflikter = data.register["huller"], data.register["uafklarede_konflikter"]
    grupper = defaultdict(list)
    for hul in sorted(alle, key=lambda h: h["emne"].casefold()):
        grupper[hul["type"]].append(hul)
    brugte: set[str] = set()
    dele = [
        md.forside("Huller i data", "Huller"),
        "# Huller i data",
        (f"Det, vi ved, at oversigten mangler eller ikke har kunnet afklare: {antal(len(alle), 'hul', 'huller')} og "
         f"{antal(len(konflikter), 'uafklaret konflikt', 'uafklarede konflikter')}."),
    ]
    for type_, gruppe in sorted(grupper.items(), key=lambda g: etiket("hultype", g[0])):
        dele.append(f"## {etiket('hultype', type_)} ({md.tal(len(gruppe))}) {{ #type-{type_} data-search-exclude }}")
        for hul in gruppe:
            noder = ", ".join(data.link(node, fra) for node in hul.get("noder") or [])
            dele += [
                f"### {data.prosa(hul['emne'], fra)} {{ #{anker('hul', hul['emne'], brugte)} }}",
                data.prosa(hul["beskrivelse"], fra),
                f"Vedrører: {noder or 'ingen bestemt myndighed eller kilde'}",
                f"Kilder: {md.kilder(hul.get('kilder') or [])}",
            ]
    if konflikter:
        dele.append(f"## Uafklarede konflikter ({md.tal(len(konflikter))}) {{ #konflikter data-search-exclude }}")
    for konflikt in konflikter:
        overskrift = ID_I_PARENTES.sub("", re.split(r":\s|\.\s", konflikt, maxsplit=1)[0])
        dele += [f"### {data.prosa(overskrift, fra)} {{ #{anker('konflikt', overskrift, brugte)} }}", data.prosa(konflikt, fra)]
    return "\n\n".join(dele) + "\n"


def regeringen(data: Data) -> str:
    fra = "om/regeringen.md"
    regering = data.register["regering"]
    aendringer = sorted(data.register["ressortomlaegninger"], key=lambda a: str(a["dato"]), reverse=True)
    brugte: set[str] = set()
    poster = []
    for dag, gruppe in groupby(aendringer, key=lambda a: str(a["dato"])):
        poster.append(f"### {md.dato(dag)} {{ #{anker('ressort', dag, brugte)} }}")
        for a in gruppe:
            poster += [
                f"Område: {data.prosa(a['omraade'], fra)}\n{{ .omraade }}",
                f"Fra: {data.prosa(a['fra'], fra)} → Til: {data.prosa(a['til'], fra)}",
                f"Retsakt: {data.prosa(a['retsakt'], fra)} · {md.sikkerhed(a['sikkerhed'], fra)} · {md.kildeliste(a.get('kilder') or [])}\n{{ .daempet }}",
            ]
    dele = [
        md.forside("Regeringen"),
        "# Regeringen",
        f"{data.prosa(regering['navn'], fra)}, dannet {md.dato(str(regering['dannet']))} · {md.sikkerhed(regering['sikkerhed'], fra)}",
        f"## Partier {md.SKJUL}",
        "\n".join(f"- {data.prosa(parti, fra)}" for parti in regering["partier"]),
        f"Kilder: {md.kilder(regering.get('kilder') or [])}",
        "## Ændringer i ministeriernes ansvar { #ressortaendringer }",
        f"{antal(len(aendringer), 'ændring', 'ændringer')}, nyeste først.",
        *poster,
    ]
    return "\n\n".join(dele) + "\n"
