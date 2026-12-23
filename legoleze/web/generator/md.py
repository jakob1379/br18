from __future__ import annotations

import html
import json
import posixpath
import re
from urllib.parse import quote, urlsplit

from etiketter import etiket

LEGENDE = "om/index.md"
SKJUL = "{ data-search-exclude }"

TAG = re.compile(r"</?[A-Za-z][^>]*>")
FODNOTEMAERKE = re.compile(r"\(\s*\*+\s*\d*\s*\)|\*+\d*\)")
STOR_ENTITET = re.compile(r"&([A-Z])([A-Z]+;)")
USYNLIG = re.compile(r"[\u00ad\u200b]")
MARKUP = re.compile(r"([\\`*_{}\[\]#|])")
LISTESTART = re.compile(r"^(\d*)([-+.)])")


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


def relativ(sti: str, fra: str) -> str:
    fil, _, anker = sti.partition("#")
    return posixpath.relpath(fil, posixpath.dirname(fra) or ".") + (f"#{anker}" if anker else "")


def sikkerhed(vaerdi: str, fra: str) -> str:
    return f"[{etiket('sikkerhed', vaerdi)}]({relativ(LEGENDE, fra)}#{vaerdi})"


def dato(iso: str) -> str:
    return "-".join(reversed(iso.split("-")))


def tal(antal: int) -> str:
    return f"{antal:,}".replace(",", ".")


def kilde(url: str, tekst: str | None = None) -> str:
    dele = urlsplit(url)
    if dele.hostname in ("www.retsinformation.dk", "retsinformation.dk"):
        url = url.removesuffix("/xml")
        tekst = tekst or "Retsinformation"
    url = re.sub(r"[()<>\"\\\[\]*`|{}]", lambda m: quote(m[0], safe=""), url)
    return f"[{esc(tekst or dele.hostname.removeprefix('www.'))}]({url})"


def kilder(urler: list[str]) -> str:
    return ", ".join(kilde(u) for u in dict.fromkeys(urler)) or "kilde ikke angivet"
