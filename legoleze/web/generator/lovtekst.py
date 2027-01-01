from __future__ import annotations

import gzip
import html
import re
from collections import Counter
from collections.abc import Iterator
from datetime import date
from pathlib import Path
from xml.etree import ElementTree

import md
from data import Data
from lister import MAANEDER

MAKS_TEGN = 2_000_000
OVERSKRIFT = "## Tekst { #tekst data-search-exclude }"
IKKE_HENTET = "Teksten er ikke hentet."
INGEN_TEKST = "Retsinformations XML har ingen tekst."
FOR_LANG = "Teksten er for lang til at blive vist her."
FODNOTER_HER = "///Footnotes Go Here///"
UDEN_MARKERING = {
    "Dokument", "DokumentIndhold", "TitelGruppe", "ParagrafGruppe", "TekstGruppe", "BilagIndhold", "Indledning", "Resume",
    "Hymne", "Praeambel", "Index", "Aendring", "AendringAktion", "AendringDefinition", "Bemaerkninger",
    "BemaerkningIndhold", "AlmindeligeBemaerkninger", "BemaerkningerTilForslagetsEnkelteBestemmelser",
    "BemaerkningerTilParagraf", "DokumentHoved", "UnderTitel", "TitelPrefiks", "UnderskriftGruppe", "UnderskriftStedDato",
    "Underskriver", "Segl", "Rykningsklausul", "Traktat", "TraktatTabel", "Afslutning",
}
NIVEAUER = {"Bog": "bog", "Afsnit": "afs", "Kapitel": "kap", "Bilag": "bilag", "BilagTilBemaerkninger": "bembilag"}
PARAGRAFFER = {"Paragraf", "IkraftCentreretParagraf", "AendringCentreretParagraf"}
OVERSKRIFTSFORMAT = re.compile(r"(?:Overskriftstekst|Overskriftsnummer|Tekstoverskrift|Afsnitsoverskrift|Kapiteloverskrift)(\d?)")
NUMMERORD = ("del", "afsnit", "kapitel", "afdeling", "underafsnit", "artikel", "article")
NUMMER_UDEN_TITEL = re.compile(rf"\W*({'|'.join(NUMMERORD)})\s+(?:\d+\s?[a-z]?|[ivxlc]+(?:\s?[a-z])?|[a-z])\W*", re.IGNORECASE)
PARAGRAF_ALENE = re.compile(r"§\s?\d+\s?[a-zæøå]?\s?\.?")
IKKE_OVERSKRIFT = re.compile(r"[^\w§]|[a-zæøå](?![).])|§?[\W\d_]*$|(?i:på .* vegne|kopi til:?)$")
NUMMERERET = re.compile(r"\d|§|[a-z][.)]|[ivx]+\.|(?:nr\.|til|ad) ", re.IGNORECASE)
SAETNINGSSLUT = re.compile(r"(?<!m\.v)(?<!mv)[.:;,…][«”]?$")
PLIGT = re.compile(r"\bskal\b(?! være\b).*\.$")
INDLEDNING = re.compile(
    r"(?:Med henblik på|(?:De|Den|Det|Denne|Dette|Medlemsstaterne)\b(?:(?!\b(?:der|som)\b)[^,])*\b(?:er|finder|har|kan|skal))\b"
    r"|.*(?<!['’])\b(?:at|er|især|skal|som|udtrykket|ved)$"
)
OVERORDNET = re.compile(r"\W*(?:kapitel|artikel|bilag|afsnit|til §)", re.IGNORECASE)
PUNKTNUMMER = re.compile(r"(\d{1,2}(?:\.\d{1,2})*)\.?(?![\d.])")
FORMATER = {"Bold": "strong", "Italic": "em", "Underline": "u", "Superscript": "sup", "Subscript": "sub"}
# Entiteter, fordi en tabel i en liste eller et citat ikke læses som rå HTML, men som markdown.
TEGN = str.maketrans({**{t: f"&#{ord(t)};" for t in "\\`*_[]{}#|~^"}, "&": "&amp;", "<": "&lt;", ">": "&gt;"})
USYNLIG = re.compile("[\u00ad\u200b-\u200d\u2060\ufeff]")
SYMBOLER = str.maketrans({
    "\uf01e": "", "\uf020": " ", "\uf02a": "∗", "\uf02b": "+", "\uf031": "1", "\uf03f": "☐", "\uf053": "Σ", "\uf059": "Ψ",
    "\uf05d": "]", "\uf061": "☐", "\uf063": "χ", "\uf068": "η", "\uf06f": "☐", "\uf0a3": "≤", "\uf0a8": "☐", "\uf0b0": "°",
    "\uf0b3": "≥", "\uf0b4": "×", "\uf0b7": "•", "\uf0b8": "÷", "\uf0e0": "→", "\uf0f2": "∫", "\uf0fc": "✓", "\uf106": "☐",
})
PRIVATTEGN = re.compile("[\ue000-\uf8ff\U000f0000-\U0010fffd]")
HAENGER_PAA_NAESTE = re.compile(r"(\s|[(\[»/]|\S-|\s[”\"])$")
HAENGER_PAA_FORRIGE = re.compile(r"(\s|[,.;:?!)\]«]|-\w)")
DELT = re.compile(r"^[A-HJ-ZÆØÅ]\n[A-ZÆØÅ]{2,}$|\b[A-Z]{2}\n[x\d]$|(^|\s)[a-hj-zæø]\n[a-hj-zæø]$")
DELT_EFTER_SAENKET = re.compile(r"[a-z]-|\d+$")
HELE_ORD = (
    "ansatte og", "bør derfor", "brug for", "dag i", "eller efter", "erstatningsansvar som", "foder til", "for datacentrets",
    "med forkastelseskriterier", "nye skærpede", "og stålfittings", "på den", "skal fastlægges",
)
MELLEM_HELE_ORD = re.compile("|".join([*(rf"(?<=\b{v})¬+(?={h}\b)" for v, h in map(str.split, HELE_ORD)), r"(?<=[a-zæøå])¬+(?=[a-z]\))"]))
ORDDELING = re.compile(r"(?<=[a-zæøå])¬+(?=[a-zæøå])")
DELT_ORD = re.compile(rf"[\w-]+(?:{ORDDELING.pattern}[\w-]+)+")
ET_ORD = {
    "afledes", "alvorlig", "anmodning", "ansøgningen", "anvendelse", "barnet", "besiddelse", "bestemmelse", "betaling",
    "bygnings", "bødepåstande", "bødevedtagelse", "Danmark", "diagnosticeret", "domfældte", "Efterretningstjeneste",
    "ekspertise", "ekspropriationen", "eltransmissionsanlæg", "epigenetiske", "erhvervsevnetabserstatning",
    "Erhvervssygdoms-udvalget", "erstatningsbegrundende", "forbindelse", "forhold", "forholdet", "forslag", "frafaldes",
    "fravigelse", "funktionsbegrænsninger", "færdselslovens", "helbredsmæssige", "herunder", "immunosuppression",
    "institution", "international", "kommissionsmedlemmer", "Kriminalforsorgen", "Kriminalforsorgens", "kroppens",
    "kræftlidelser", "Lovforslagets", "medfør", "medregne", "medsendes", "mennesker", "miljøbeskyttelse",
    "normalbefolknin-gen", "offentliggjorte", "områder", "opholdskommune", "oplysningerne", "oversteg", "overstiger",
    "overtrædelse", "personlige", "politidirektøren", "politikredsen", "reglerne", "retningslinjer", "retskendelse",
    "sagen", "sammenhæng", "situation", "skadens", "statsadvokaten", "straffesagen", "strafforfølgningens", "sygdommen",
    "sædelighedsforbrydelse", "tankanlæg", "testi-kelkræft", "tidsubestemte", "tilfælde", "tilsvarende",
    "tjenestemandslignende", "ubetinget", "udlændingelovens", "underrettet", "varetægtsfængslet", "vejbyggelinje",
}
MELLEMRUM_EFTER_NOTE = re.compile(r"((?:\[\^n\d+\]|</small>)(?:<\w+>)*) +(?=(?:<\w+>)*(?:[.,;:!?)«]|&#93;)(?!\.\.))")
BINDEORD = r"(?:af|angående|for|med|mellem|og|om|samt|til|ved|vedrørende)"
FORTSAETTELSE = re.compile(rf"(?:{BINDEORD}|{BINDEORD.upper()})\b")
UAFSLUTTET = re.compile(rf"^{BINDEORD}$|\b(?:mellem|og)$", re.IGNORECASE)
KENDT_LINK = re.compile(r"\[\^n\d+\]|(?<!!)\[[^\[\]]*\]\(https?://[^\s()<>]*\)")
MULIGT_LINK = re.compile(r"[\[\]]|<(?!/?(?:br|caption|em|small|span|strong|sub|sup|table|td|th|tr|u)[ >])")
ORDENSTAL = {ord_: str(n) for n, ord_ in enumerate(["første", "anden", "tredje", "fjerde", "femte", "sjette", "syvende", "ottende", "niende", "tiende"], 1)}


def afsnit(data: Data, id: str) -> str:
    post = data.tekst.get(id)
    kilde = data.dokumenter[id]["kilder"][0]
    tekst = omsaet(data.rod / post["xml"], id, kilde, data.ukendte_par) if post else ""
    if tekst and len(tekst) <= MAKS_TEGN:
        return f"{OVERSKRIFT}\n\n{tekst}"
    grund = FOR_LANG if tekst else INGEN_TEKST if post else IKKE_HENTET
    henvisning = "Se dokumentet på" if grund == INGEN_TEKST else "Læs den på"
    return f"{OVERSKRIFT}\n\n{grund} {henvisning} {md.kilde(kilde, 'Retsinformation')}."


def er_vist(afsnit_: str) -> bool:
    return not afsnit_.startswith(tuple(f"{OVERSKRIFT}\n\n{grund}" for grund in (IKKE_HENTET, INGEN_TEKST, FOR_LANG)))


def kundgjort(fil: Path, bekendtgjort: str) -> tuple[str, str] | None:
    """Dag og tidende for kundgørelsen. DiesEdicti følger den seneste udgivelse, så den vises kun, når eksportens første dag er den samme.

    Fra 2021 er eksportens dag oftest dagen efter DiesEdicti. Derfor må den ligge op til 2 dage efter, og derfor vises DiesEdicti. Ligger den før, er DiesEdicti dagen for en senere udgivelse. Mere end et år efter underskriften er begge dage dagen for den elektroniske registrering (ltc-1984-17), og en dag før underskriften er en fejl.
    """
    try:
        foerste = date.fromisoformat(bekendtgjort)
    except (TypeError, ValueError):
        return None
    with gzip.open(fil) as fh:
        meta = next((e for _, e in ElementTree.iterparse(fh) if e.tag == "Meta"), None)
    if meta is None:
        return None
    tidende, dag, underskrevet = (meta.findtext(tag, "").strip() for tag in ("AnnouncedIn", "DiesEdicti", "DiesSigni"))
    if not (tidende.startswith("Lovtidende") or tidende == "Ministerialtidende") or not dag:
        return None
    if meta.findtext("Republished") == "Ja" or not 0 <= (foerste - date.fromisoformat(dag)).days <= 2:
        return None
    if underskrevet and not 0 <= (date.fromisoformat(dag) - date.fromisoformat(underskrevet)).days <= 365:
        return None
    return dag, tidende


def uddrag(afsnit_: str, fra: str) -> tuple[str, str]:
    """Afsnittet på siden og lovteksten som et uddrag. Zensical holder sidens markdown i hukommelsen seks gange, men ikke et uddrag. Links i et uddrag kontrollerer den ikke, så en tekst med andet end fodnoter og links til http(s) bliver på siden."""
    if not er_vist(afsnit_) or MULIGT_LINK.search(KENDT_LINK.sub(" ", afsnit_)):
        return afsnit_, ""
    return f'{OVERSKRIFT}\n\n--8<-- "{fra}"', afsnit_.removeprefix(f"{OVERSKRIFT}\n\n")


def omsaet(fil: Path, id: str, kilde: str, ukendte_par: dict[str, list[str]]) -> str:
    rod = ElementTree.fromstring(gzip.decompress(fil.read_bytes()))
    layoutparagraffer = pak_layouttabeller_ud(rod)
    titler, linjer = nummerlinjer(rod)
    paragraflinjer = layoutparagraffer | bilagsparagraffer(rod)
    omsaetter = Omsaetter(titler, linjer, linjer.keys() & elementer_i_bilag(rod), paragraflinjer, titelblade(rod, {*titler, *linjer}), underskrift(rod))
    blokke = omsaetter.blokke(rod)
    omsaetter.ukendte |= {barn.tag for blad in rod.iter() if blad.tag in ("Char", "Explicatus") for barn in blad}
    if omsaetter.ukendte:
        raise SystemExit(f"Ukendt element i lovteksten: {', '.join(sorted(omsaetter.ukendte))} i dokumentet {id}")
    if omsaetter.ukendte_par:
        ukendte_par[id] = omsaetter.ukendte_par
    noter = [f"[^n{nummer}]: {note}" for nummer, note in enumerate(omsaetter.noter, 1)]
    figurer = [f"Figurer er ikke medtaget. Se dem på {md.kilde(kilde, 'Retsinformation')}."] if omsaetter.har_figurer else []
    ud = "\n\n".join([*figurer, *filter(None, blokke), *([FODNOTER_HER] if noter else []), *noter])
    ud = MELLEMRUM_EFTER_NOTE.sub(r"\1", ud)
    if ukendte := sorted(set(PRIVATTEGN.findall(ud))):
        raise SystemExit(f"Ukendt privattegn i lovteksten: {', '.join(f'U+{ord(t):04X}' for t in ukendte)} i dokumentet {id}")
    return ud


def underskrift(rod: ElementTree.Element) -> tuple[str, list[str]]:
    """Sted og dag, og underskriverne. De står kun i Meta, hvor \\n er et linjeskift og x står for et navn, der mangler.

    Står den samme i både sign og subsign ("Rigsadvokaten"), er det én underskrift.
    """
    def linjer(e: ElementTree.Element) -> str:
        dele = [del_ for del_ in map(str.strip, re.split(r"\\+n?", e.text or "")) if del_.lower() not in ("", "x", "xx")]
        return linje("<br>".join(map(esc, dele)))

    sted = next(map(linjer, rod.iterfind("Meta/PlaceOfSignature")), "")
    aar, maaned, dag = map(int, (rod.findtext("Meta/DiesSigni") or "0-0-0").split("-"))
    dato = f"den {dag}. {MAANEDER[maaned - 1]} {aar}" if dag else ""
    sted_dato = sted if dato in sted else f"{sted}, {dato}" if sted else dato.capitalize()
    navne = [linjer(e) for ref in ("sign", "subsign") for e in rod.iterfind(f"Meta/Signature[@REFid='{ref}']")]
    return sted_dato, list(dict.fromkeys(navne))


def ren(tekst: str | None) -> str:
    """Tekst uden usynlige tegn og med SYMBOLER oversat.

    Word gemmer tegn fra Symbol- og Wingdings-skrifterne som U+F0xx, som almindelige skrifter ikke kan vise. XML'en nævner ikke
    skriften: F061, F03F og F106 er afkrydsningsfelter i de tekster, der har dem, og F01E er et løst tegn foran "≥".
    """
    return re.sub(r"\s+", " ", USYNLIG.sub("", (tekst or "").translate(SYMBOLER)))


def esc(tekst: str | None) -> str:
    return ren(tekst).translate(TEGN)


def raekkespaend(felt: ElementTree.Element, nr: int, tomme: set[int]) -> int:
    """Feltets rowspan uden de tomme rækker, der udelades."""
    spaend = int(felt.get("rowspan") or 1)
    return spaend - len(tomme.intersection(range(nr + 1, nr + spaend)))


def er_tom(markup: str) -> bool:
    return not re.sub(r"<[^>]+>", "", markup).strip()


def linje(tekst: str) -> str:
    tekst = re.sub(r"^(?:<br>\s*)+|(?:\s*<br>)+$", "", tekst.strip())
    tekst = re.sub(r"^[-+=!?]", lambda m: f"&#{ord(m[0])};", tekst)
    return re.sub(r"^(\d+)\.", r"\1&#46;", tekst)


def indryk(tekst: str) -> str:
    return re.sub(r"\n(?=.)", "\n    ", tekst)


def mangler_mellemrum(foer: ElementTree.Element, efter: ElementTree.Element) -> bool:
    """En tom Char mellem to andre står for et tabt mellemrum, undtagen hvor det andet stykke hører sammen med det første.

    DELT er et ord eller symbol, der er delt i to: S|KTST, SO|2, NO|x og d|s (i og å er ord). Efter sænket skrift også CO2|e- og N|0.
    """
    venstre, hoejre = ren(foer.text), ren(efter.text)
    if not venstre or not hoejre or HAENGER_PAA_NAESTE.search(venstre) or HAENGER_PAA_FORRIGE.match(hoejre):
        return False
    if re.search(r"\d\.$", venstre) and hoejre[0].isdigit():
        return False
    if DELT.search(f"{venstre}\n{hoejre}") or "Subscript" in foer.get("formaChar", "") and DELT_EFTER_SAENKET.match(hoejre):
        return False
    return not re.search("Superscript|Subscript", efter.get("formaChar", ""))


def numre(betegnelse: str) -> list[str]:
    dele = re.split(r"[-–,]| og ", re.sub(r"§|stk\.?|\bbog\b|kapitel|bilag|afsnit", "", betegnelse.lower()))
    return [ORDENSTAL.get(nummer, nummer) for del_ in dele if (nummer := re.sub(r"[^0-9a-zæøå]", "", del_))]


def fed(tekst: str, klasse: str = "") -> list[str]:
    return [f"<strong{f' class="{klasse}"' if klasse else ''}>{tekst}</strong>"] if tekst else []


def linjestykker(e: ElementTree.Element) -> Iterator[tuple[str, ElementTree.Element]]:
    """Stykkerne i en Linea, hver med det mellemrum foran, som en tom Char står for."""
    forrige, tom = None, False
    for barn in e:
        if barn.tag == "Char" and not barn.text:
            tom = True
            continue
        yield " " if tom and forrige is not None and barn.tag == "Char" and mangler_mellemrum(forrige, barn) else "", barn
        forrige, tom = barn if barn.tag == "Char" else None, False


def linjetekst(e: ElementTree.Element) -> str:
    linjer = ("".join(rum + "".join(c.text or "" for c in stykke.iter("Char")) for rum, stykke in linjestykker(barn)) for barn in e if barn.tag == "Linea")
    return ren(" ".join(linjer)).strip()


def kun_linjer(e: ElementTree.Element) -> bool:
    """Om e kun er løbende tekst, evt. med fodnoter, uden liste, tabel eller figur."""
    dele = [del_ for barn in e for del_ in (barn if barn.tag == "Linea" else [barn])]
    return e.tag in ("Exitus", "Rubrica") and {del_.tag for del_ in dele} <= {"Char", "Nota"}


def er_paragraflinje(e: ElementTree.Element) -> bool:
    return kun_linjer(e) and bool(PARAGRAF_ALENE.fullmatch(linjetekst(e)))


def i_lister(rod: ElementTree.Element) -> set[ElementTree.Element]:
    return {e for punkt in rod.iter("Indentatio") for e in punkt.iter() if e.tag in ("Exitus", "Rubrica")}


def elementer_i_bilag(rod: ElementTree.Element) -> set[ElementTree.Element]:
    return {e for bilag in rod.iter() if bilag.tag.startswith("Bilag") for e in bilag.iter()}


def stil(e: ElementTree.Element) -> int:
    """Overskriftens niveau i kildens eget format, eller 0, når teksten ikke er en overskrift."""
    format_ = OVERSKRIFTSFORMAT.search(e.get("formaForma", ""))
    if not format_ or format_[0].startswith("Overskriftsnummer") and not er_overskriftsnummer(linjetekst(e)):
        return 0
    return min(int(format_[1] or 1), 3)


def er_overskriftsnummer(tekst: str) -> bool:
    """Overskriftsnummer er også brugt til underskrifter, titelblade og hele sætninger.

    "8.2. De tekniske krav skal overholdes." er en bestemmelse, men "5.1 Markedsføring skal være saglig." er en overskrift.
    """
    if not tekst or IKKE_OVERSKRIFT.match(tekst) or PLIGT.search(tekst):
        return False
    if not SAETNINGSSLUT.search(tekst):
        return len(tekst) <= 250
    return bool(NUMMERERET.match(tekst)) and len(tekst) <= 100


def led(e: ElementTree.Element) -> Iterator[ElementTree.Element]:
    """Det, der adskiller to stykker tekst, i dokumentets rækkefølge, uden at gå ind i tabeller, noter og citeret ny tekst."""
    if e.tag not in UDEN_MARKERING or e.tag == "AendringNyTekst":
        yield e
    if e.tag in ("Meta", "Table", "Nota", "AendringNyTekst"):
        return
    for barn in e:
        if not (barn.tag in ("Linea", "Nota") and e.tag in ("Exitus", "Rubrica") or barn.tag == "Rubrica" and e.tag in NIVEAUER):
            yield from led(barn)


def fremhaevet(e: ElementTree.Element) -> bool:
    """Om hele linjen er fed eller hele linjen er kursiv og har et ord. "RM." i kursiv er en enhed over et beløb."""
    formater = [c.get("formaChar", "") for barn in e if barn.tag == "Linea" for c in barn if c.tag == "Char" and ren(c.text).strip()]
    return bool(formater) and bool(re.search(r"[^\W\d_]{3}", linjetekst(e))) and any(all(navn in format_ for format_ in formater) for navn in ("Bold", "Italic"))


def er_titel(e: ElementTree.Element, tekst: str) -> bool:
    """Om teksten lige efter et bart nummer er nummerets titel og ikke bestemmelsens første linje.

    INDLEDNING er en sætning, der fortsætter i en liste: "De kontraherende stater kan tiltræde denne overenskomst ved".
    Sluttegnet fra en sætning, et citat forrest og mere end 200 tegn er tilladt, når hele linjen er fremhævet: "Forbud mod forskelsbehandling." i kursiv.
    """
    if PUNKTNUMMER.match(tekst):
        return False
    if stil(e) or "Kapitelnummer" in e.get("formaForma", ""):
        return True
    hel = fremhaevet(e)
    if INDLEDNING.match(tekst) or SAETNINGSSLUT.search(tekst) and not (hel and tekst[-1] in ".:"):
        return False
    stort = tekst[0].isupper() or hel and tekst[0] == "»"
    return stort and not tekst.startswith("Stk") and (hel or len(tekst) <= 200) and kun_linjer(e)


def nummerlinjer(rod: ElementTree.Element) -> tuple[dict[ElementTree.Element, ElementTree.Element], dict[ElementTree.Element, str]]:
    """Titler, der står lige efter et bart nummer, med elementet med nummeret, og ordet i hver linje som "Kapitel 1" og "Artikel 1".

    Et nummer uden overskriftsformat tæller kun uden for lister og citater, medmindre titlen har et overskriftsformat.
    """
    titler, linjer, forrige = {}, {}, None
    liste = i_lister(rod)
    for e in led(rod):
        if e.tag not in ("Exitus", "Rubrica"):
            forrige = None
            continue
        tekst, alene = linjetekst(e), kun_linjer(e)
        if not tekst and alene:
            continue
        nummer = NUMMER_UDEN_TITEL.fullmatch(tekst)
        if nummer and (stil(e) or tekst[0].isupper() and tekst[-1] not in ",:" and e not in liste):
            linjer[e] = nummer[1].lower()
        elif forrige is not None and tekst and not nummer and er_titel(e, tekst):
            foer = NUMMER_UDEN_TITEL.fullmatch(linjetekst(forrige))
            if foer and stil(e):
                linjer[forrige] = foer[1].lower()
            if forrige in linjer or not foer:
                titler[e] = forrige
        punkt = "Overskriftsnummer" in e.get("formaForma", "") and PUNKTNUMMER.fullmatch(tekst)
        forrige = e if alene and (nummer or punkt) else None
    return titler, linjer


def titelblade(rod: ElementTree.Element, nummererede: set[ElementTree.Element]) -> dict[ElementTree.Element, list[ElementTree.Element]]:
    """Overskrifter, hvis titel fortsætter i de overskrifter, der følger lige efter: AFTALE | MELLEM | DANMARKS REGERING OG | GEORGIENS REGERING."""
    fortsat, foerste, forrige = {}, None, ""
    for e in led(rod):
        tekst = linjetekst(e) if e.tag in ("Exitus", "Rubrica") else ""
        if e.tag == "Exitus" and not tekst and kun_linjer(e):
            continue
        if not tekst or not kun_linjer(e) or not stil(e) or e in nummererede:
            foerste = None
        elif foerste is not None and stil(e) == stil(foerste) and (FORTSAETTELSE.match(tekst) or UAFSLUTTET.search(forrige)):
            fortsat.setdefault(foerste, []).append(e)
        else:
            foerste = e
        forrige = tekst
    return fortsat


def bilagsparagraffer(rod: ElementTree.Element) -> set[ElementTree.Element]:
    """Linjer i bilag, der kun er et paragrafnummer."""
    return {e for bilag in rod.iter() if bilag.tag.startswith("Bilag") for e in led(bilag) if er_paragraflinje(e)} - i_lister(rod)


def pak_layouttabeller_ud(rod: ElementTree.Element) -> set[ElementTree.Element]:
    """Erstat tabeller med én kolonne, der kun stiller lovens paragraffer op, med deres indhold. Svaret er paragrafnumrene.

    Løber numrene ikke fra § 1 og op, er tabellerne citater i en vejledning, og de bliver stående.
    """
    tabeller = {}
    udeladt = i_lister(rod).union(*(note.iter() for note in rod.iter("Nota")))
    for tabel in led(rod):
        if tabel.tag != "Table" or any([felt.tag for felt in tr] != ["Td"] for tr in tabel.iter("Tr")):
            continue
        if linjer := [e for e in tabel.iter("Exitus") if er_paragraflinje(e) and e not in udeladt]:
            tabeller[tabel] = linjer
    paragraffer = [e for linjer in tabeller.values() for e in linjer]
    raekke = [int(re.search(r"\d+", linjetekst(e))[0]) for e in paragraffer]
    if not raekke or raekke[0] != 1 or raekke != sorted(raekke):
        return set()
    for foraelder in list(rod.iter()):
        for tabel in [barn for barn in foraelder if barn in tabeller]:
            sted = list(foraelder).index(tabel)
            foraelder[sted : sted + 1] = [e for barn in tabel for e in (barn[0] if barn.tag == "Tr" else [barn])]
    return set(paragraffer)


def markeret(maerke: str, blokke: list[str]) -> list[str]:
    if not maerke:
        return blokke
    if blokke and not blokke[0].startswith(("- ", "<table", "#", ">")):
        return [f"{maerke} {blokke[0]}", *blokke[1:]]
    return [maerke, *blokke]


class Omsaetter:
    def __init__(
        self,
        nummer_til: dict[ElementTree.Element, ElementTree.Element],
        ord_i: dict[ElementTree.Element, str],
        bilagslinjer: set[ElementTree.Element],
        paragraflinjer: set[ElementTree.Element],
        fortsat: dict[ElementTree.Element, list[ElementTree.Element]],
        underskrift: tuple[str, list[str]],
    ) -> None:
        self.nummer_til = nummer_til
        self.ord_i = ord_i
        self.paragraflinjer = paragraflinjer
        self.bilagslinjer = bilagslinjer
        self.ord_uden_niveau = sorted({ord_ for e, ord_ in ord_i.items() if not stil(e)}, key=NUMMERORD.index)
        self.kroppens_ord = sorted({ord_ for e, ord_ in ord_i.items() if not stil(e) and e not in bilagslinjer}, key=NUMMERORD.index)
        self.ordniveau: dict[str, int] = {}
        self.bilag = ""
        self.fortsat = fortsat
        self.underskrift = underskrift
        self.flyttet = {*nummer_til.values(), *(e for rubrikker in fortsat.values() for e in rubrikker)}
        self.har_figurer = False
        self.noter: list[str] = []
        self.ankre: Counter[str] = Counter()
        self.ukendte: set[str] = set()
        self.ukendte_par: list[str] = []
        self.ikraft = 0
        self.over = [(2, 2)]
        self.grund = 2
        self.punktnumre: dict[str, int] = {}
        self.forskudt = (0, 0)
        self.til_paragraf = 0

    def overskrift(self, niveau: int, titel: str, anker: str = "") -> str:
        """Overskriften på kildens niveau, men aldrig mere end ét niveau under den, den hører til."""
        while len(self.over) > 1 and self.over[-1][0] >= niveau:
            self.over.pop()
        vist = min(niveau, self.over[-1][1] + 1, 6)
        self.over.append((niveau, vist))
        return f"{'#' * vist} {titel.replace('<br>', ' ')} {{ {f'#{anker} ' if anker else ''}data-search-exclude }}"

    def er_overskrift(self, e: ElementTree.Element) -> bool:
        return bool(stil(e)) or e in self.nummer_til or e in self.ord_i or e in self.paragraflinjer

    def rubrik(self, e: ElementTree.Element, titel: str) -> str:
        """Overskriften for en Rubrica eller Exitus. Et punktnummer bestemmer niveauet: 1.1 står under 1.

        Uden nummer følger overskriften den sidste nummererede i samme eller et højere format.
        """
        titel = " ".join([titel, *(self.inline(resten).strip() for resten in self.fortsat.get(e, []))])
        if e in self.paragraflinjer:
            return self.overskrift(self.paragrafniveau(), titel, self.anker(f"{self.bilag}p{numre(linjetekst(e))[0]}"))
        nummer = self.nummer_til.pop(e, None)
        if (linje_ := e if nummer is None else nummer) in self.ord_i:
            tekst = titel if nummer is None else self.inline(nummer).strip()
            self.forskudt = (0, 0)
            anker = self.anker(self.bilag + "-".join(re.findall(r"\w+", linjetekst(linje_).lower())))
            samlet = tekst if nummer is None else f"{tekst} – {re.sub(r'^[–-] *', '', titel)}"
            return self.overskrift(self.nummerniveau(linje_, e), samlet, anker)
        if nummer is not None:
            titel = f"{self.inline(nummer).strip()} {titel}"
        niveau = self.grund - 1 + stil(e)
        ren_titel = re.sub(r"<[^>]+>", "", titel)
        if punktnummer := PUNKTNUMMER.match(ren_titel):
            over = punktnummer[1].rpartition(".")[0]
            dybde = punktnummer[1].count(".")
            niveau = self.punktnumre[over] + 1 if over in self.punktnumre else max(niveau, self.grund + dybde)
            self.forskudt = (stil(e), niveau - (self.grund - 1 + stil(e)))
            self.punktnumre[punktnummer[1]] = niveau
            return self.overskrift(niveau, titel, self.anker(f"{self.bilag}nr-{punktnummer[1].replace('.', '-')}"))
        if stil(e) < self.forskudt[0] or OVERORDNET.match(ren_titel):
            self.forskudt = (0, 0)
        else:
            niveau += self.forskudt[1]
        if til := re.match(r"\W*til (§|nr)", ren_titel, re.IGNORECASE):
            if til[1] == "§":
                self.til_paragraf = niveau
            elif self.til_paragraf:
                niveau = self.til_paragraf + 1
        return self.overskrift(niveau, titel)

    def nummerniveau(self, nummer: ElementTree.Element, titel: ElementTree.Element) -> int:
        """Nummerets eget format bestemmer niveauet. Ellers gør ordet: artikler står under kapitler, og alle artikler ens.

        NUMMERORD har ordene i den rækkefølge, de indeholder hinanden. Et ord, der kun står i et bilag, flytter ikke lovens egne.
        """
        ord_ = self.ord_i[nummer]
        if stil(nummer):
            niveau = self.grund - 1 + stil(nummer)
        else:
            raekke = self.ord_uden_niveau if nummer in self.bilagslinjer else self.kroppens_ord
            efter_ord = self.grund + raekke.index(ord_)
            niveau = max(efter_ord, self.grund - 1 + stil(titel)) if stil(titel) else self.ordniveau.get(ord_, efter_ord)
        self.ordniveau[ord_] = niveau
        return niveau

    def paragrafniveau(self) -> int:
        return max([self.grund, *(niveau for ord_, niveau in self.ordniveau.items() if ord_ not in ("artikel", "article"))]) + 1

    def anker(self, navn: str) -> str:
        self.ankre[navn] += 1
        return navn if self.ankre[navn] == 1 else f"{navn}-x{self.ankre[navn]}"

    def inline(self, e: ElementTree.Element, raa: bool = False) -> str:
        """Teksten med formater. raa er teksten i en tabel, hvor ¬ altid er et linjeskift.

        Ellers er ¬ et orddelingstegn mellem to små bogstaver, undtagen mellem ordparrene i HELE_ORD og før et listemærke som d).

        HELE_ORD og ET_ORD er alle de par, de hentede tekster har. Et ukendt par samles og meldes, når siderne er skrevet.
        """
        if e.tag == "Char":
            tekst = esc(e.text)
            if not raa and "¬" in tekst:
                tekst = MELLEM_HELE_ORD.sub(" ", tekst)
                self.ukendte_par += [par for par in DELT_ORD.findall(tekst) if ORDDELING.sub("", par) not in ET_ORD]
                tekst = ORDDELING.sub("", tekst)
            tekst = tekst.replace("¬", "<br>")
            for format_, tag in FORMATER.items():
                if tekst.strip() and format_ in e.get("formaChar", ""):
                    tekst = f"<{tag}>{tekst}</{tag}>"
            return tekst
        if e.tag == "Image":
            self.har_figurer = True
            return "<em>&#91;Figur ikke medtaget&#93;</em>"
        if e.tag == "Table":
            return self.tabel(e)
        if e.tag == "Nota":
            indhold = [barn for barn in e if barn.tag != "Explicatus"]
            if raa:
                note = " ".join(map(self.celle, indhold))
                return f"<sup>{esc(e.findtext('Explicatus'))}</sup> <small>&#91;{note}&#93;</small>"
            blokke = [blok for barn in indhold for blok in self.blokke(barn, citat=True)]
            kildenummer = ren(e.findtext("Explicatus")).strip()
            if kildenummer.strip("()") != str(len(self.noter) + 1):
                blokke = markeret(linje(esc(kildenummer)), list(filter(None, blokke)))
            self.noter.append(indryk("\n\n".join(filter(None, blokke))))
            return f"[^n{len(self.noter)}]"
        if e.tag not in ("Linea", "Rubrica", "Titel", "Exitus"):
            self.ukendte.add(e.tag)
        if e.tag == "Linea":
            return self.linea(e, raa)
        return " ".join(self.inline(barn, raa) for barn in e)

    def linea(self, e: ElementTree.Element, raa: bool) -> str:
        return "".join(rum + self.inline(stykke, raa) for rum, stykke in linjestykker(e))

    def tabel(self, e: ElementTree.Element) -> str:
        """Tabellen uden tomme rækker, eller intet, når hele tabellen er tom. En række, hvis felter går ned i de næste, bliver stående."""
        titler, raekker = [], []
        kilderaekker = e.findall("Tr")
        kolonner = max((sum(int(felt.get("colspan", 1)) for felt in tr) for tr in kilderaekker), default=1)
        indhold = {felt: "<br>".join(map(self.celle, felt)) for tr in kilderaekker for felt in tr}
        self.ukendte |= {felt.tag for felt in indhold} - {"Td", "Th"}
        tomme: set[int] = set()
        for nr, tr in reversed(list(enumerate(kilderaekker))):
            if all(er_tom(indhold[felt]) and raekkespaend(felt, nr, tomme) < 2 for felt in tr):
                tomme.add(nr)
        nr = -1
        for barn in e:
            if barn.tag == "Rubrica":
                titler.append(self.inline(barn, raa=True))
            elif barn.tag == "Tr":
                nr += 1
                if nr not in tomme:
                    raekker.append(f"<tr>{''.join(self.felt(felt, indhold[felt], nr, tomme) for felt in barn)}</tr>")
            elif barn.tag == "Exitus":  # tabelfod uden egen række
                raekker.append(f'<tr><td colspan="{kolonner}">{self.celle(barn)}</td></tr>')
            else:
                self.ukendte.add(barn.tag)
        titel = f"<caption>{'<br>'.join(titler)}</caption>" if titler else ""
        tabel = f"<table>{titel}{''.join(raekker)}</table>"
        return "" if er_tom(tabel) else tabel

    def felt(self, e: ElementTree.Element, indhold: str, nr: int, tomme: set[int]) -> str:
        tag = e.tag.lower()
        spaend = {navn: e.get(navn) for navn in ("colspan", "rowspan") if e.get(navn)}
        if "rowspan" in spaend:
            spaend["rowspan"] = str(raekkespaend(e, nr, tomme))
        return f"<{tag}{''.join(f' {navn}="{html.escape(vaerdi)}"' for navn, vaerdi in spaend.items())}>{indhold}</{tag}>"

    def celle(self, e: ElementTree.Element) -> str:
        if e.tag == "Table":
            return self.tabel(e)
        if e.tag == "Index":
            return "<br>".join(map(self.celle, e))
        if e.tag == "Indentatio":
            return f"{esc(e.findtext('Explicatus'))} {'<br>'.join(filter(None, (self.celle(barn) for barn in e if barn.tag != 'Explicatus')))}".strip()
        if e.tag == "Explicatus":
            return esc(e.text)
        if e.tag != "Exitus":
            return self.inline(e, raa=True)
        return " ".join(self.celle(barn) if barn.tag in ("Index", "Table") else self.inline(barn, raa=True) for barn in e)

    def blokke(self, e: ElementTree.Element, sti: str = "", citat: bool = False) -> list[str]:
        """Markdownblokke. sti er ankeret udefra; citeret ny tekst får hverken overskrifter eller ankre."""
        tag = e.tag
        betegnelse = ren(e.findtext("Explicatus")).strip()
        nummer = next(iter(numre(betegnelse)), "")
        i_paragraf = re.search(r"(^|-)p\d", sti) and not citat

        def boern(sti: str = sti, citat: bool = citat, uden: tuple[str, ...] = ("Explicatus",)) -> list[str]:
            return [blok for barn in e if barn.tag not in uden for blok in self.blokke(barn, sti, citat)]

        if tag == "Meta" or e in self.flyttet:
            return []
        if tag in ("Linea", "Char", "Nota", "Image"):
            return [linje(self.inline(e))]
        if tag == "Table":
            return list(filter(None, [self.tabel(e)]))
        if tag == "UnderskriftGruppe" and not citat:
            sted_dato, navne = self.underskrift
            return [sted_dato, *boern(uden=()), *navne]
        if tag == "Titel":
            return fed(self.inline(e).strip())
        if tag == "Explicatus":
            return fed(esc(e.text).strip())
        if tag == "Rubrica":
            titel = self.inline(e).strip()
            if titel and not citat and self.er_overskrift(e):
                return [self.rubrik(e, titel)]
            return fed(titel, "" if citat else "mellemrubrik")
        if tag in NIVEAUER:
            rubrikker = [self.inline(r).strip() for r in e.findall("Rubrica")]
            if not (betegnelse or rubrikker or tag == "Bilag"):
                return boern()
            titel = " – ".join(filter(None, [esc(betegnelse), *rubrikker])) or "Bilag"
            uden = ("Explicatus", "Rubrica")
            if citat:
                return [*fed(titel), *boern(uden=uden)]
            anker = self.anker(sti + NIVEAUER[tag] + nummer)
            self.punktnumre.clear()
            self.ordniveau.clear()
            self.forskudt = (0, 0)
            self.til_paragraf = 0
            grund, bilag = self.grund, self.bilag
            overskrift = self.overskrift(grund, titel, anker)
            if i_bilag := tag.startswith("Bilag"):
                self.grund, self.bilag = grund + 1, f"{anker}-"
            blokke = boern(self.bilag if i_bilag else sti, uden=uden)
            self.grund, self.bilag = grund, bilag
            return [overskrift, *blokke]
        if tag == "Ikraft":
            self.ikraft += 1
            return [*([] if citat else self.ikraftoverskrift(e)), *boern(f"ikraft{self.ikraft}-")]
        if tag in PARAGRAFFER:
            if citat or not nummer:
                return [*fed(esc(betegnelse)), *boern()]
            anker = self.anker(f"{sti}p{nummer}")
            flere = numre(betegnelse)[1:] if betegnelse.startswith("§§") else []
            ekstra = "".join(f'<span id="{self.anker(f"{sti}p{n}")}"></span>' for n in flere)
            return [self.overskrift(self.paragrafniveau(), esc(betegnelse), anker), ekstra, *boern(anker)]
        if tag == "Stk":
            anker = f"{sti}-stk{nummer or 1}"
            attribut = f' id="{(anker := self.anker(anker))}"' if i_paragraf else ""
            indhold = f"<em>{esc(betegnelse)}</em>" if betegnelse else ""
            return markeret(f"<span{attribut}>{indhold}</span>" if attribut or indhold else "", boern(anker))
        if tag == "AendringsNummer":
            attribut = f' id="{self.anker(f"{sti}-nr{nummer}")}"' if i_paragraf and nummer else ""
            return markeret(f"<span{attribut}><strong>{esc(betegnelse)}</strong></span>" if betegnelse else "", boern())
        if tag == "Indentatio":
            anker = f"{sti}-{'nr' if betegnelse[:1].isdigit() else 'lit'}{nummer}"
            attribut = f' id="{(anker := self.anker(anker))}"' if i_paragraf and nummer else ""
            punkt = markeret(f'<span class="nr"{attribut}>{esc(betegnelse)}</span>' if betegnelse else "", boern(anker))
            return ["- " + indryk("\n\n".join(filter(None, punkt)))]
        if tag == "AendringNyTekst":
            ny = "\n\n".join(filter(None, boern(citat=True, uden=())))
            return ["\n".join(f"> {del_}".rstrip() for del_ in ny.split("\n"))] if ny else []
        if tag == "Exitus":
            return self.exitus(e, sti, citat)
        if tag not in UDEN_MARKERING:
            self.ukendte.add(tag)
        return boern(uden=())

    def ikraftoverskrift(self, e: ElementTree.Element) -> list[str]:
        """Overskriften over den første bestemmelse, der nævner sin ændringslov ved nummer. Forordninger fra 1800-tallet gør ikke."""
        tekst = ren("".join(e.itertext())).strip()
        if "ikraft" in self.ankre or not re.search(r"\bnr\.? ?\d", tekst):
            return []
        forskrifter = "ændringsanordninger" if re.match(r"(kongelig )?anordning\b", tekst, re.IGNORECASE) else "ændringslove"
        return [self.overskrift(2, f"Ikrafttrædelses- og overgangsbestemmelser i {forskrifter}", self.anker("ikraft"))]

    def exitus(self, e: ElementTree.Element, sti: str, citat: bool) -> list[str]:
        ud, loeb = [], []

        def toem() -> None:
            if tekst := " ".join(loeb).strip():
                ud.append(self.rubrik(e, tekst) if self.er_overskrift(e) and not citat else linje(tekst))
            loeb.clear()

        for barn in e:
            if barn.tag in ("Linea", "Image"):
                loeb.append(self.inline(barn))
            elif barn.tag == "Nota":
                loeb[-1:] = [(loeb[-1] if loeb else "") + self.inline(barn)]
            else:
                toem()
                ud += self.blokke(barn, sti, citat)
        toem()
        return ud
