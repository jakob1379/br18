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
MAKS_KILDENAVN = 40


def titel(tekst: str) -> str:
    tekst = html.unescape(tekst.replace("\\n", " ").replace("_", " "))
    tekst = html.unescape(STOR_ENTITET.sub(lambda m: f"&{m[1]}{m[2].lower()}", tekst))
    tekst = FODNOTEMAERKE.sub(" ", TAG.sub(" ", USYNLIG.sub("", tekst)))
    return " ".join(tekst.split()) or "Uden titel"


def esc(tekst: str) -> str:
    tekst = LISTESTART.sub(r"\1\\\2", MARKUP.sub(r"\\\1", " ".join(tekst.split())))
    return html.escape(tekst, quote=False)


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
    navne = [f"{vaert(u)} ({sidenavn(u)})" if antal[vaert(u)] > 1 else vaert(u) for u in urler]
    ens = Counter(navne)
    return [kilde(u, f"{navn} nr. {navne[:i].count(navn) + 1}" if ens[navn] > 1 else navn) for i, (u, navn) in enumerate(zip(urler, navne))]


def sidenavn(url: str) -> str:
    dele = [del_ for del_ in unquote(urlsplit(url).path).split("/") if del_]
    pdf = bool(dele) and dele[-1].lower() == "pdf"
    if fra_retsinformation(url) and dele[:1] == ["eli"]:
        return f"{'/'.join(dele[1:-1])}, PDF" if pdf else "/".join(dele[1:])
    if pdf:
        return "PDF"
    navn = " ".join(re.split(r"[-_\s]+", re.sub(r"(?i)\.pdf$", "", dele[-1]))).strip() if dele else ""
    return f"{navn[:MAKS_KILDENAVN].rstrip()}…" if len(navn) > MAKS_KILDENAVN else navn or "forside"


def kilder(urler: Iterable[str]) -> str:
    return ", ".join(kildelinks(urler)) or "ikke angivet"


def kildeliste(urler: Iterable[str]) -> str:
    links = kildelinks(urler)
    return f"{'kilde' if len(links) == 1 else 'kilder'}: {', '.join(links)}" if links else "kilde ikke angivet"


def foldet(titel: str, indhold: str) -> str:
    """En dæmpet forklaring, der kan foldes ud under en række."""
    return f'<details class="diskret"><summary>{titel}</summary>{indhold}</details>'
