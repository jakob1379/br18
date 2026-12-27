from __future__ import annotations

import html
import json
import posixpath
import re
from collections import Counter
from collections.abc import Iterable
from urllib.parse import quote, unquote, urlsplit

from etiketter import etiket

LEGENDE = "om/index.md"
SKJUL = "{ data-search-exclude }"

TAG = re.compile(r"</?[A-Za-z][^>]*>")
FODNOTEMAERKE = re.compile(r"\(\s*\*+\s*\d*\s*\)|\*+\d*\)")
STOR_ENTITET = re.compile(r"&([A-Z])([A-Z]+;)")
USYNLIG = re.compile(r"[\u00ad\u200b]")
MARKUP = re.compile(r"([\\`*_{}\[\]#|])")
LISTESTART = re.compile(r"^(\d*)([-+.)])")
FORKORTELSE = re.compile(r"(?i)(?:\.\w*|\b(?:[a-zæøå]|mv|mm|mfl|fl|osv|etc|kr|lign|nr|stk|pkt|art|bil|tab|inc|ltd|pct|adm|vet|sj|ff|vurd|omkost|anmod|efterbeskat|koncernomstrukt))\.$")
MAKS_KILDENAVN = 40
UUID = re.compile(r"(?i)(?:[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}|[0-9a-f]{32})")
FILENDELSE = re.compile(r"(?i)\.(?:pdf|html?|as[hp]x|php|do|xml|txt)$")
ORD_I_SIDENAVN = re.compile(
    r"(?<!\w)(?!(?i:default|index|html|txt|all|lsu|nim|cellar1|doc|oj|eng|dan)\b|(?i:en|da)$)\d*[^\W\d_]{2,}\d*[^\W\d_]*(?!\w)"
)
# "43", "35 38" og et årstal siger først noget sammen med leddet foran; sagsnumre og datoer står alene.
MED_LEDDET_FORAN = re.compile(r"(?:19|20)\d\d|\d{1,3}[a-zæøå]?(?: \d{1,3}[a-zæøå]?)?")
STAAR_ALENE = re.compile(r"\d\d \d{4,6}\b.*|(?:19|20)\d\d(?: \d{1,3})+")
ELI = {
    "lta": "Lovtidende A {0} nr. {1}",
    "ltb": "Lovtidende B {0} nr. {1}",
    "ltc": "Lovtidende C {0} nr. {1}",
    "mt": "Ministerialtidende {0} nr. {1}",
    "retsinfo": "nr. {1} af {0}",
}
FOLKETINGSTIDENDE = re.compile(r"(\d{4})(\d)(?:([23])[KL]00(\d{3})|\w+)")


def titel(tekst: str) -> str:
    tekst = html.unescape(tekst.replace("\\n", " ").replace("_", " "))
    tekst = html.unescape(STOR_ENTITET.sub(lambda m: f"&{m[1]}{m[2].lower()}", tekst))
    tekst = FODNOTEMAERKE.sub(" ", TAG.sub(" ", USYNLIG.sub("", tekst)))
    return " ".join(tekst.split()) or "Uden titel"


def esc(tekst: str) -> str:
    tekst = LISTESTART.sub(r"\1\\\2", MARKUP.sub(r"\\\1", " ".join(tekst.split())))
    return html.escape(tekst, quote=False)


def uden_punktum(titel: str) -> str:
    """Titlen til brug midt i en linje. Punktummet i en forkortelse som m.v. bliver stående."""
    kort = titel.removesuffix(".").rstrip()
    return titel if FORKORTELSE.search(titel) else kort or titel


def forside(titel: str, maerke: str | None = None, soegbar: bool = True) -> str:
    linjer = ["---", f"title: {json.dumps(titel, ensure_ascii=False)}"]
    if maerke:
        linjer.append(f"tags: [{maerke}]")
    if not soegbar:
        linjer += ["search:", "  exclude: true"]
    return "\n".join([*linjer, "---", ""])


def broedkrumme(*dele: str) -> str:
    return " › ".join(dele) + "\n{ .broedkrumme data-search-exclude }"


def h1(titel: str) -> str:
    """En overskrift som rå HTML, så teksten under den hører til sidens eget søgeresultat."""
    return f"<h1 data-search-exclude>{html.escape(titel, quote=False)}</h1>"


def relativ(sti: str, fra: str) -> str:
    fil, _, anker = sti.partition("#")
    return posixpath.relpath(fil, posixpath.dirname(fra) or ".") + (f"#{anker}" if anker else "")


def sikkerhed(vaerdi: str, fra: str) -> str:
    return f"[{etiket('sikkerhed', vaerdi)}]({relativ(LEGENDE, fra)}#{vaerdi})"


def dato(iso: str) -> str:
    return "-".join(reversed(iso.split("-")))


def tal(antal: int) -> str:
    return f"{antal:,}".replace(",", ".")


def fra_retsinformation(url: str) -> bool:
    return urlsplit(url).hostname in ("www.retsinformation.dk", "retsinformation.dk")


def adresse(url: str) -> str:
    return url.removesuffix("/xml") if fra_retsinformation(url) else url


def vaert(url: str) -> str:
    return "Retsinformation" if fra_retsinformation(url) else urlsplit(url).hostname.removeprefix("www.")


def kilde(url: str, tekst: str | None = None) -> str:
    maal = re.sub(r"[()<>\"\\\[\]*`|{}]", lambda m: quote(m[0], safe=""), adresse(url))
    return f"[{esc(tekst or vaert(url))}]({maal})"


def kildelinks(urler: Iterable[str]) -> list[str]:
    """Et link pr. adresse. Flere adresser hos samme vært får det med, der skiller dem ad."""
    urler = list(dict.fromkeys(map(adresse, urler)))
    antal = Counter(map(vaert, urler))
    navne = [f"{vaert(u)} ({navn})" if antal[vaert(u)] > 1 and (navn := sidenavn(u)) else vaert(u) for u in urler]
    ens = Counter(navne)
    return [kilde(u, f"{navn}, link {navne[:i].count(navn) + 1}" if ens[navn] > 1 else navn) for i, (u, navn) in enumerate(zip(urler, navne))]


def sidenavn(url: str) -> str:
    """Det sidste i adressen sagt med ord. Tomt, når det kun er et id eller en kode."""
    dele = [del_ for del_ in unquote(urlsplit(url).path).split("/") if del_]
    pdf = bool(dele) and dele[-1].lower() == "pdf"
    if fra_retsinformation(url) and dele[:1] == ["eli"]:
        return ", ".join(filter(None, [eli_navn(dele), "PDF" if pdf else ""]))
    if pdf:
        return "PDF"
    if not dele:
        return "forside"
    navn = led_som_ord(dele[-1])
    if MED_LEDDET_FORAN.fullmatch(navn):
        return " ".join(led_som_ord(led) for led in dele[-2:] if not (led.isdigit() and len(led) > 4)).strip()
    if not STAAR_ALENE.fullmatch(navn) and not ORD_I_SIDENAVN.search(navn):
        return ""
    if len(navn) <= MAKS_KILDENAVN:
        return navn
    return f"{(navn[: MAKS_KILDENAVN + 1].rpartition(' ')[0] or navn[:MAKS_KILDENAVN]).rstrip(' .,-')}…"


def led_som_ord(led: str) -> str:
    return " ".join(re.split(r"[-_\s]+", FILENDELSE.sub("", UUID.sub("", led)))).strip()


def fob_navn(aar: int, nummer: str) -> str:
    # shortcut: 2009-2011 er sag og udtalelse skrevet ud i ét, men en inspektion har lige så mange cifre; slå dokumentet op, hvis en sådan bliver kilde.
    if 2009 <= aar <= 2011 and len(nummer) == 4:
        return f"Folketingets Ombudsmand {aar} {int(nummer[:2])}-{int(nummer[2:])}"
    if aar >= 2012 and int(nummer) < 100:
        return f"Folketingets Ombudsmand {aar} nr. {int(nummer)}"
    return f"Folketingets Ombudsmand {aar}, dokument {int(nummer)}"


def eli_navn(dele: list[str]) -> str:
    match dele:
        case [_, "fob", aar, nummer, *_] if aar.isdigit() and nummer.isdigit():
            return fob_navn(int(aar), nummer)
        case [_, samling, aar, nummer, *_] if samling in ELI:
            return ELI[samling].format(aar, nummer)
        case [_, "ft", kode, *_] if fundet := FOLKETINGSTIDENDE.fullmatch(kode):
            aar, samling, trin, nummer = fundet.groups()
            navn = f"lovforslag L {int(nummer)} som {'fremsat' if trin == '2' else 'vedtaget'}" if nummer else "Folketingstidende"
            return f"{navn}, {samling}. samling {aar}-{int(aar) + 1}"
    return ""


def kilder(urler: Iterable[str]) -> str:
    return ", ".join(kildelinks(urler)) or "ikke angivet"


def kildeliste(urler: Iterable[str]) -> str:
    links = kildelinks(urler)
    return f"{'kilde' if len(links) == 1 else 'kilder'}: {', '.join(links)}" if links else "kilde ikke angivet"


def foldet(titel: str, indhold: str) -> str:
    """En dæmpet forklaring, der kan foldes ud under en række."""
    return f'<details class="diskret"><summary>{titel}</summary>{indhold}</details>'
