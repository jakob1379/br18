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
OVERSKRIFTSFORMAT = re.compile(r"(?:Overskriftstekst|Tekstoverskrift|Afsnitsoverskrift|Kapiteloverskrift)(\d?)")
NUMMER_UDEN_TITEL = re.compile(r"\W*(?:kapitel|artikel)\s+(?:\d+|[ivxlc]+)\s?[a-z]?\W*", re.IGNORECASE)
OVERORDNET = re.compile(r"\W*(?:kapitel|artikel|bilag|afsnit|til §)", re.IGNORECASE)
PUNKTNUMMER = re.compile(r"(\d{1,2}(?:\.\d{1,2})*)\.?(?![\d.])")
FORMATER = {"Bold": "strong", "Italic": "em", "Underline": "u", "Superscript": "sup", "Subscript": "sub"}
# Entiteter, fordi en tabel i en liste eller et citat ikke læses som rå HTML, men som markdown.
TEGN = str.maketrans({**{t: f"&#{ord(t)};" for t in "\\`*_[]{}#|~^"}, "&": "&amp;", "<": "&lt;", ">": "&gt;"})
USYNLIG = re.compile("[\u00ad\u200b-\u200d\u2060\ufeff]")
# Word gemmer tegn fra Symbol- og Wingdings-skrifterne som U+F0xx, som almindelige skrifter ikke kan vise. XML'en nævner ikke
# skriften: F061, F03F og F106 er afkrydsningsfelter i de tekster, der har dem, og F01E er et løst tegn foran "≥".
SYMBOLER = str.maketrans({
    "\uf01e": "", "\uf020": " ", "\uf02a": "∗", "\uf02b": "+", "\uf031": "1", "\uf03f": "☐", "\uf053": "Σ", "\uf059": "Ψ",
    "\uf05d": "]", "\uf061": "☐", "\uf063": "χ", "\uf068": "η", "\uf06f": "☐", "\uf0a3": "≤", "\uf0a8": "☐", "\uf0b0": "°",
    "\uf0b3": "≥", "\uf0b4": "×", "\uf0b7": "•", "\uf0b8": "÷", "\uf0e0": "→", "\uf0f2": "∫", "\uf0fc": "✓", "\uf106": "☐",
})
PRIVATTEGN = re.compile("[\ue000-\uf8ff\U000f0000-\U0010fffd]")
# En tom Char mellem to andre står for et tabt mellemrum, undtagen hvor det andet stykke hører sammen med det første.
HAENGER_PAA_NAESTE = re.compile(r"(\s|[(\[»/]|\S-|\s[”\"])$")
HAENGER_PAA_FORRIGE = re.compile(r"(\s|[,.;:?!)\]«]|-\w)")
# Et ord eller symbol, der er delt i to: S|KTST, SO|2, NO|x og d|s (i og å er ord). Efter sænket skrift også CO2|e- og N|0.
DELT = re.compile(r"^[A-HJ-ZÆØÅ]\n[A-ZÆØÅ]{2,}$|\b[A-Z]{2}\n[x\d]$|(^|\s)[a-hj-zæø]\n[a-hj-zæø]$")
DELT_EFTER_SAENKET = re.compile(r"[a-z]-|\d+$")
ORDENSTAL = {ord_: str(n) for n, ord_ in enumerate(["første", "anden", "tredje", "fjerde", "femte", "sjette", "syvende", "ottende", "niende", "tiende"], 1)}


def afsnit(data: Data, id: str) -> str:
    post = data.tekst.get(id)
    kilde = data.dokumenter[id]["kilder"][0]
    tekst = omsaet(data.rod / post["xml"], id, kilde) if post else ""
    if tekst and len(tekst) <= MAKS_TEGN:
        return f"{OVERSKRIFT}\n\n{tekst}"
    grund = FOR_LANG if tekst else INGEN_TEKST if post else IKKE_HENTET
    henvisning = "Se dokumentet på" if grund == INGEN_TEKST else "Læs den på"
    return f"{OVERSKRIFT}\n\n{grund} {henvisning} {md.kilde(kilde, 'Retsinformation')}."


def er_vist(afsnit_: str) -> bool:
    return not afsnit_.startswith(tuple(f"{OVERSKRIFT}\n\n{grund}" for grund in (IKKE_HENTET, INGEN_TEKST, FOR_LANG)))


def kundgjort(fil: Path) -> tuple[str, str] | None:
    """Dag og tidende for kundgørelsen. DiesEdicti kan også være dagen for en genudgivelse eller en senere registrering.

    Er der mere end 30 dage fra underskriften, ligger dagen i Lovtidende A oftest længe efter nabonumrenes, så den vises ikke.
    """
    with gzip.open(fil) as fh:
        meta = next((e for _, e in ElementTree.iterparse(fh) if e.tag == "Meta"), None)
    if meta is None:
        return None
    tidende, underskrevet, dag = (meta.findtext(tag, "").strip() for tag in ("AnnouncedIn", "DiesSigni", "DiesEdicti"))
    if not (tidende.startswith("Lovtidende") or tidende == "Ministerialtidende") or not (underskrevet and dag):
        return None
    if meta.findtext("Republished") == "Ja" or not 0 <= (date.fromisoformat(dag) - date.fromisoformat(underskrevet)).days <= 30:
        return None
    return dag, tidende


def omsaet(fil: Path, id: str, kilde: str) -> str:
    rod = ElementTree.fromstring(gzip.decompress(fil.read_bytes()))
    omsaetter = Omsaetter(numre_til_titler(rod))
    blokke = omsaetter.blokke(rod)
    omsaetter.ukendte |= {barn.tag for blad in rod.iter() if blad.tag in ("Char", "Explicatus") for barn in blad}
    if omsaetter.ukendte:
        raise SystemExit(f"Ukendt element i lovteksten: {', '.join(sorted(omsaetter.ukendte))} i dokumentet {id}")
    noter = [f"[^n{nummer}]: {note}" for nummer, note in enumerate(omsaetter.noter, 1)]
    figurer = [f"Figurer er ikke medtaget. Se dem på {md.kilde(kilde, 'Retsinformation')}."] if omsaetter.har_figurer else []
    ud = "\n\n".join([*figurer, *filter(None, blokke), *([FODNOTER_HER] if noter else []), *noter])
    if ukendte := sorted(set(PRIVATTEGN.findall(ud))):
        raise SystemExit(f"Ukendt privattegn i lovteksten: {', '.join(f'U+{ord(t):04X}' for t in ukendte)} i dokumentet {id}")
    return ud


def ren(tekst: str | None) -> str:
    return re.sub(r"\s+", " ", USYNLIG.sub("", (tekst or "").translate(SYMBOLER)))


def esc(tekst: str | None) -> str:
    return ren(tekst).translate(TEGN)


def linje(tekst: str) -> str:
    tekst = re.sub(r"^[-+=!?]", lambda m: f"&#{ord(m[0])};", tekst.strip())
    return re.sub(r"^(\d+)\.", r"\1&#46;", tekst)


def indryk(tekst: str) -> str:
    return re.sub(r"\n(?=.)", "\n    ", tekst)


def mangler_mellemrum(foer: ElementTree.Element, efter: ElementTree.Element) -> bool:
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


def stil(e: ElementTree.Element) -> int:
    """Overskriftens niveau i kildens eget format, eller 0, når teksten ikke er en overskrift."""
    format_ = OVERSKRIFTSFORMAT.search(e.get("formaForma", ""))
    return min(int(format_[1] or 1), 3) if format_ else 0


def led(e: ElementTree.Element) -> Iterator[ElementTree.Element]:
    """Det, der adskiller to stykker tekst, i dokumentets rækkefølge, uden at gå ind i tabeller, noter og citeret ny tekst."""
    if e.tag not in UDEN_MARKERING or e.tag == "AendringNyTekst":
        yield e
    if e.tag in ("Meta", "Table", "Nota", "AendringNyTekst"):
        return
    for barn in e:
        if not (barn.tag == "Linea" and e.tag in ("Exitus", "Rubrica") or barn.tag == "Rubrica" and e.tag in NIVEAUER):
            yield from led(barn)


def numre_til_titler(rod: ElementTree.Element) -> dict[ElementTree.Element, ElementTree.Element]:
    """For hver titel, der står lige efter et bart "Kapitel 1" eller "Artikel 1": elementet med nummeret."""
    ud, forrige = {}, None
    for e in led(rod):
        if e.tag not in ("Exitus", "Rubrica"):
            forrige = None
            continue
        tekst = ren(" ".join("".join(c.text or "" for c in barn.iter("Char")) for barn in e if barn.tag == "Linea")).strip()
        kun_tekst = {barn.tag for barn in e.iter()} <= {e.tag, "Linea", "Char"}
        if not tekst and kun_tekst:
            continue
        er_nummer = bool(NUMMER_UDEN_TITEL.fullmatch(tekst))
        if forrige is not None and tekst and stil(e) and not er_nummer and not PUNKTNUMMER.match(tekst):
            ud[e] = forrige
        forrige = e if er_nummer and kun_tekst else None
    return ud


def markeret(maerke: str, blokke: list[str]) -> list[str]:
    if not maerke:
        return blokke
    if blokke and not blokke[0].startswith(("- ", "<table", "#", ">")):
        return [f"{maerke} {blokke[0]}", *blokke[1:]]
    return [maerke, *blokke]


class Omsaetter:
    def __init__(self, nummer_til: dict[ElementTree.Element, ElementTree.Element]) -> None:
        self.nummer_til = nummer_til
        self.flyttet = set(nummer_til.values())
        self.har_figurer = False
        self.noter: list[str] = []
        self.ankre: Counter[str] = Counter()
        self.ukendte: set[str] = set()
        self.ikraft = 0
        self.over = [(2, 2)]
        self.grund = 2
        self.punktnumre: dict[str, int] = {}
        self.forskudt = (0, 0)

    def overskrift(self, niveau: int, titel: str, anker: str = "") -> str:
        """Overskriften på kildens niveau, men aldrig mere end ét niveau under den, den hører til."""
        while len(self.over) > 1 and self.over[-1][0] >= niveau:
            self.over.pop()
        vist = min(niveau, self.over[-1][1] + 1, 6)
        self.over.append((niveau, vist))
        return f"{'#' * vist} {titel} {{ {f'#{anker} ' if anker else ''}data-search-exclude }}"

    def rubrik(self, e: ElementTree.Element, titel: str) -> str:
        """Overskriften for en Rubrica eller Exitus. Et punktnummer bestemmer niveauet: 1.1 står under 1.

        Uden nummer følger overskriften den sidste nummererede i samme eller et højere format.
        """
        if (nummer := self.nummer_til.pop(e, None)) is not None:
            tekst = self.inline(nummer).strip()
            self.forskudt = (0, 0)
            anker = self.anker("-".join(re.findall(r"\w+", re.sub(r"<[^>]+>", "", tekst).lower())))
            return self.overskrift(self.grund - 1 + (stil(nummer) or stil(e)), f"{tekst} – {re.sub(r'^[–-] *', '', titel)}", anker)
        niveau = self.grund - 1 + stil(e)
        ren_titel = re.sub(r"<[^>]+>", "", titel)
        if punktnummer := PUNKTNUMMER.match(ren_titel):
            over = punktnummer[1].rpartition(".")[0]
            dybde = punktnummer[1].count(".")
            niveau = self.punktnumre[over] + 1 if over in self.punktnumre else max(niveau, self.grund + dybde)
            self.forskudt = (stil(e), niveau - (self.grund - 1 + stil(e)))
            self.punktnumre[punktnummer[1]] = niveau
        elif stil(e) < self.forskudt[0] or OVERORDNET.match(ren_titel):
            self.forskudt = (0, 0)
        else:
            niveau += self.forskudt[1]
        return self.overskrift(niveau, titel)

    def anker(self, navn: str) -> str:
        self.ankre[navn] += 1
        return navn if self.ankre[navn] == 1 else f"{navn}-x{self.ankre[navn]}"

    def inline(self, e: ElementTree.Element, raa: bool = False) -> str:
        if e.tag == "Char":
            tekst = esc(e.text)
            if raa:  # ¬ er et linjeskift i tabeller; i brødtekst er det ofte et orddelingstegn og står urørt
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
        ud, forrige, tom = [], None, False
        for barn in e:
            if barn.tag == "Char" and not barn.text:
                tom = True
                continue
            if tom and forrige is not None and barn.tag == "Char" and mangler_mellemrum(forrige, barn):
                ud.append(" ")
            ud.append(self.inline(barn, raa))
            forrige, tom = barn if barn.tag == "Char" else None, False
        return "".join(ud)

    def tabel(self, e: ElementTree.Element) -> str:
        titler, raekker = [], []
        kolonner = max((sum(int(felt.get("colspan", 1)) for felt in tr) for tr in e.findall("Tr")), default=1)
        for barn in e:
            if barn.tag == "Rubrica":
                titler.append(self.inline(barn, raa=True))
            elif barn.tag == "Tr":
                raekker.append(f"<tr>{''.join(map(self.felt, barn))}</tr>")
            elif barn.tag == "Exitus":  # tabelfod uden egen række
                raekker.append(f'<tr><td colspan="{kolonner}">{self.celle(barn)}</td></tr>')
            else:
                self.ukendte.add(barn.tag)
        titel = f"<caption>{'<br>'.join(titler)}</caption>" if titler else ""
        return f"<table>{titel}{''.join(raekker)}</table>"

    def felt(self, e: ElementTree.Element) -> str:
        if e.tag not in ("Td", "Th"):
            self.ukendte.add(e.tag)
        tag = e.tag.lower()
        spaend = "".join(f' {navn}="{html.escape(e.get(navn))}"' for navn in ("colspan", "rowspan") if e.get(navn))
        return f"<{tag}{spaend}>{'<br>'.join(map(self.celle, e))}</{tag}>"

    def celle(self, e: ElementTree.Element) -> str:
        if e.tag == "Table":
            return self.tabel(e)
        if e.tag in ("Index", "Indentatio"):
            return "<br>".join(map(self.celle, e))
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
            return [self.tabel(e)]
        if tag == "Titel":
            return fed(self.inline(e).strip())
        if tag == "Explicatus":
            return fed(esc(e.text).strip())
        if tag == "Rubrica":
            titel = self.inline(e).strip()
            if titel and not citat and stil(e):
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
            self.forskudt = (0, 0)
            grund = self.grund
            overskrift = self.overskrift(grund, titel, anker)
            self.grund += tag.startswith("Bilag")
            blokke = boern(f"{anker}-" if tag == "Bilag" else sti, uden=uden)
            self.grund = grund
            return [overskrift, *blokke]
        if tag == "Ikraft":
            self.ikraft += 1
            return [*self.ikraftoverskrift(e), *boern(f"ikraft{self.ikraft}-")]
        if tag in PARAGRAFFER:
            if citat or not nummer:
                return [*fed(esc(betegnelse)), *boern()]
            anker = self.anker(f"{sti}p{nummer}")
            flere = numre(betegnelse)[1:] if betegnelse.startswith("§§") else []
            ekstra = "".join(f'<span id="{self.anker(f"{sti}p{n}")}"></span>' for n in flere)
            return [self.overskrift(self.grund + 1, esc(betegnelse), anker), ekstra, *boern(anker)]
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
        if "ikraft" in self.ankre or not re.search(r"\bnr\. ?\d", tekst):
            return []
        forskrifter = "ændringsanordninger" if re.match(r"(kongelig )?anordning\b", tekst, re.IGNORECASE) else "ændringslove"
        return [self.overskrift(2, f"Ikrafttrædelses- og overgangsbestemmelser i {forskrifter}", self.anker("ikraft"))]

    def exitus(self, e: ElementTree.Element, sti: str, citat: bool) -> list[str]:
        ud, loeb = [], []

        def toem() -> None:
            if tekst := " ".join(loeb).strip():
                ud.append(self.rubrik(e, tekst) if stil(e) and not citat else linje(tekst))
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
