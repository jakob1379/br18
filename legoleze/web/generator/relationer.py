from __future__ import annotations

import re
from collections import defaultdict
from collections.abc import Collection, Iterator
from functools import cache
from itertools import product

import lister
import lovtekst
import md
from data import EU_TYPER, Data, mappe, samling, udstedt
from etiketter import etiket

MAKS_AABNE_RAEKKER = 25
MAKS_AABNE_OVER_TEKST = 10
MAKS_AABNE_AENDRINGER = 2
IKRAFTTYPER = {"ikrafttrædelsesbekendtgørelse", "ikrafttrædelsesanordning"}
RAEKKEFOELGE = [
    ("hjemmel_for", "ind"),
    ("hjemmel_for", "ud"),
    *product(
        ("klageinstans", "tilsyn", "domstolsproevelse", "implementerer_EU", "udsteder", "ressortansvar", "delegation", "henviser_til"),
        ("ud", "ind"),
    ),
]
KUN_NAEVNT = "Nævnt sammen med"
FAST_BEGRUNDELSE = "Retsinformation fører forskriften blandt dem, der implementerer direktivet."
UDLEDTE_METODER = {etiket("metode", "haiku"), etiket("metode", "arvet")}
REGELNODER = {"lov", "bekendtgørelse", "regulativ", "teknisk-forskrift", *EU_TYPER}
ANKER = re.compile(r'(?:\{ ?#|\bid=")(p\d[\w-]*)')
PARAGRAF = re.compile(r"§§?\s*(\d+(?:\s?[a-zæøå](?![a-zæøå]))?)", re.IGNORECASE)
STYKKE = re.compile(r"stk\.\s*(\d+)")
NUMMER = re.compile(r"nr\.\s*(\d+(?:\s?[a-zæøå](?![a-zæøå]))?)")


def sektioner(data: Data, id: str, fra: str, maks_aabne: int = MAKS_AABNE_RAEKKER) -> str:
    viste = [(titel, kanter, udeladt) for titel, kanter, udeladt in grupper(data, id) if not ressort_staar_i_oplysninger(data, id, kanter)]
    indledning = forklaring(data, [kant for _, kanter, _ in viste for kant in kanter.values()])
    return "\n\n".join(sektion(data, id, fra, *gruppe, "" if nr else indledning, maks_aabne) for nr, gruppe in enumerate(viste))


def ressort_staar_i_oplysninger(data: Data, id: str, kanter: dict[str, dict]) -> bool:
    """Dokumentsidens felt Ressort har markering, metode og kilder, så en række med det samme er en gentagelse."""
    ministerium = (data.dokumenter.get(id, {}).get("ministerium") or {}).get("vaerdi")
    if len(kanter) != 1 or ministerium not in kanter:
        return False
    kant = kanter[ministerium]
    andet = ("from_bestemmelse", "to_bestemmelse", "senere_aendret_ved")
    return (kant["type"], kant["to"]) == ("ressortansvar", id) and not any(kant.get(felt) for felt in andet)


def sider(data: Data) -> Iterator[tuple[str, str]]:
    ejere = [id for id, dok in data.gaeldende.items() if data.har_side(dok)]
    for mappe_ in ("myndigheder", "kilder", "eu"):
        ejere += data.ids_i_mappe(mappe_)
    for id in ejere:
        for titel, kanter, _ in grupper(data, id):
            status = lister.statuslinje(data.gaeldende[id]) if id in data.gaeldende else ""
            indledning = "\n\n".join(filter(None, [status, forklaring(data, kanter.values())]))
            for sti, tekst in fordel(data, id, data.sti(id), titel, kanter)[1]:
                yield sti, tekst.replace("\n\n- ", f"\n\n{indledning}\n\n- ", 1) if indledning else tekst


def grupper(data: Data, id: str) -> Iterator[tuple[str, dict[str, dict], int]]:
    """Overskrift, kanter efter dokumentet i den anden ende og antal udeladte kanter."""
    for (type_, retning), kanter in sorted(data.kanter(id).items(), key=lambda par: RAEKKEFOELGE.index(par[0])):
        fjern = "to" if retning == "ud" else "from"
        delt = defaultdict(dict)
        for kant in kanter:
            delt[overskrift(data, kant, retning)][kant[fjern]] = kant
        for titel in sorted(delt, key=lambda t: t != etiket(f"kant {retning}", type_)):
            alle = delt[titel]
            viste = {i: k for i, k in alle.items() if data.sti(i)} if (type_, retning) == ("henviser_til", "ind") else alle
            yield titel, viste, len(alle) - len(viste)


def overskrift(data: Data, kant: dict, retning: str) -> str:
    if kun_naevnt(kant):
        return KUN_NAEVNT
    # Uden for Lovtidende A er hjemmel_for kun "lovgivning, dokumentet vedrører" hos Retsinformation.
    if kant["type"] == "hjemmel_for" and not er_regel(data, kant["to"]):
        if retning == "ud":
            return "Andet, der hører under denne"
        if kant["to"] in data.dokumenter:
            return "Lovgivning, dokumentet vedrører"
    return etiket(f"kant {retning}", kant["type"])


def kun_naevnt(kant: dict) -> bool:
    return kant["type"] == "implementerer_EU" and kant["sikkerhed"] == "ukendt"


def er_regel(data: Data, id: str) -> bool:
    dok = data.dokumenter.get(id)
    return samling(dok) == "lta" if dok else data.noder[id]["type"] in REGELNODER


def sektion(data: Data, id: str, fra: str, titel: str, kanter: dict[str, dict], udeladt: int, indledning: str, maks_aabne: int) -> str:
    indhold, _ = fordel(data, id, fra, titel, kanter)
    if maks_aabne < len(kanter) <= lister.MAKS_RAEKKER:
        indhold = "\n".join([f'??? note "Vis alle {len(kanter)}"', "", *(f"    {linje}" for linje in indhold.splitlines())])
    henvisninger = "henvisning" if udeladt == 1 else "henvisninger"
    if any(i in data.dokumenter and i not in data.gaeldende for i in kanter):
        henvisninger = f"{'anden' if udeladt == 1 else 'andre'} {henvisninger}"
    dele = [
        f"## {titel}{f' ({md.tal(len(kanter))})' if kanter else ''} {md.SKJUL}",
        indledning,
        f"{md.tal(udeladt)} {henvisninger} fra dokumenter, der ikke er gældende, er ikke vist." if udeladt else "",
        indhold,
    ]
    return "\n\n".join(filter(None, dele))


def fordel(data: Data, id: str, fra: str, titel: str, kanter: dict[str, dict]) -> tuple[str, Iterator[tuple[str, str]]]:
    sti = f"{data.sti(id).removesuffix('.md')}/{re.sub(r'[^a-z]+', '-', mappe(titel.lower()))}"
    navn = data.kaldenavn(id) or data.navn(id)
    return lister.liste(data, list(kanter), sti, f"{navn} – {titel}", fra, lambda _, fjern, side: raekke(data, id, fjern, kanter[fjern], side))


def forklaring(data: Data, kanter: Collection[dict]) -> str:
    dele = []
    if any(k["sikkerhed"] == "verificeret" for k in kanter):
        dele.append("En sammenhæng uden markering er verificeret.")
    if any(map(kun_naevnt, kanter)):
        dele.append(f"Under »{KUN_NAEVNT}« er det ukendt, om det ene gennemfører det andet.")
    if metoder_uden_kilde := sorted({metoder(k) for k in kanter if udledt(k)}):
        dele.append(f"En række, der kun er {' eller '.join(metoder_uden_kilde)}, har ingen kilde.")
    if any(k["kilder"] and not kilder(data, k) for k in kanter):
        dele.append(f"En række uden kilde bygger {'ellers ' if metoder_uden_kilde else ''}på dokumentets egen side på Retsinformation.")
    if any(FAST_BEGRUNDELSE in k["begrundelser"] for k in kanter):
        alle = all(FAST_BEGRUNDELSE in k["begrundelser"] or egne_begrundelser(k) for k in kanter)
        dele.append(f"{'Rækker uden begrundelse' if alle else 'Nogle rækker'} bygger på, at Retsinformation fører forskriften blandt dem, der gennemfører direktivet.")
    return " ".join(dele)


def raekke(data: Data, id: str, fjern: str, kant: dict, fra: str) -> str:
    id = data.egen_id(id)
    dele = [lister.raekke(data, fjern, fra)]
    for ende in ("from", "to"):
        if steder := kant.get(f"{ende}_bestemmelse"):
            egen = " i dette dokument" if kant[ende] == id else ""
            dele.append(", ".join(bestemmelse(data, kant[ende], sted, fra) for sted in steder) + egen)
    dele += gyldig_fra(kant)
    ejer = kant["from" if kant["type"] == "hjemmel_for" else "to"]
    if (version := kant.get("gaeldende_version")) and fjern == ejer != id:
        udgave = "gældende udgave" if version in data.gaeldende else "seneste udgave"
        dele.append(f"{udgave}: {'dette dokument' if version == id else lister.raekke(data, version, fra)}")
    aendret = aendringer(data, kant["to"], fra) if kant.get("senere_aendret_ved") else []
    tidspunkt = senere(data.dokumenter[kant["to"]], aendret) if aendret else ""
    if 0 < len(aendret) <= MAKS_AABNE_AENDRINGER:
        dele.append(f"dokumentet er {tidspunkt}ændret ved {'; '.join(linje for _, linje in aendret)}")
    if kun_naevnt(kant):
        dele.append(metoder(kant))
    elif kant["sikkerhed"] != "verificeret":
        dele.append(f"{md.sikkerhed(kant['sikkerhed'], fra)} {metoder(kant)}")
    elif "registry" in kant["metoder"]:
        dele.append(metoder(kant))
    if kildetekst := vis_kilder(data, kant):
        dele.append(kildetekst)
    linje = " · ".join(dele)
    if len(aendret) > MAKS_AABNE_AENDRINGER:
        linje += md.foldet(f"Dokumentet er {tidspunkt}ændret ved {len(aendret)} regler", f"<ul>{''.join(f'<li>{i}</li>' for _, i in aendret)}</ul>")
    return linje + begrundelse(data, kant, fra)


def aendringer(data: Data, id: str, fra: str) -> list[tuple[dict, str]]:
    """Alle kendte ændringer af dokumentet, hver med sin linje, så advarslen og rækkerne viser den samme liste."""
    linjer = []
    for dok, metode in data.aendret_af(id):
        if not saetter_i_kraft(dok, metode):
            usikker = f"{md.sikkerhed('sandsynlig', fra)} " if metode != "retsinformation" else ""
            linjer.append((dok, f"{lister.raekke(data, dok['id'], fra)}, {usikker}{etiket('metode', metode)}"))
    return linjer


def saetter_i_kraft(dok: dict, metode: str) -> bool:
    """Står en ikrafttrædelsesbekendtgørelse i Retsinformations liste over senere ændringer, er den en ændring som de andre."""
    return dok["type"] in IKRAFTTYPER and metode == "titel-navnematch"


def senere(dok: dict, aendret: list[tuple[dict, str]]) -> str:
    return "senere " if all(udstedt(d) > udstedt(dok) for d, _ in aendret) else ""


def gyldig_fra(kant: dict) -> list[str]:
    return [f"gældende fra {md.dato(kant['gyldig_fra'])}"] if kant.get("gyldig_fra") else []


def begrundelse(data: Data, kant: dict, fra: str) -> str:
    if not (tekster := egne_begrundelser(kant)):
        return ""
    return md.foldet("Begrundelse", "".join(f"<p>{data.prosa(tekst, fra)}</p>" for tekst in tekster))


def egne_begrundelser(kant: dict) -> list[str]:
    """Den faste sætning om direktivet står én gang over rækkerne i stedet for under hver af dem."""
    return [tekst for tekst in [*kant["begrundelser"], kant.get("kilde_note")] if tekst and tekst != FAST_BEGRUNDELSE]


def metoder(kant: dict) -> str:
    return ", også ".join(dict.fromkeys(etiket("metode", metode) for metode in kant["metoder"]))


def udledt(kant: dict) -> bool:
    """Metoden siger selv, hvor oplysningen kommer fra, så den manglende kilde nævnes ikke på hver række."""
    return not kant["kilder"] and metoder(kant) in UDLEDTE_METODER


def vis_kilder(data: Data, kant: dict) -> str:
    vist = kilder(data, kant)
    return "" if udledt(kant) or (kant["kilder"] and not vist) else md.kildeliste(vist)


def kilder(data: Data, kant: dict) -> list[str]:
    """Kilderne, der skal vises. Uden for registeret udelades siderne for de to dokumenter, kanten forbinder."""
    if "registry" in kant["metoder"]:
        return kant["kilder"]
    egne = {md.adresse(url) for ende in ("from", "to") if (dok := data.dokumenter.get(kant[ende])) for url in dok["kilder"]}
    return [url for url in kant["kilder"] if md.adresse(url) not in egne]


def bestemmelse(data: Data, id: str, sted: str, fra: str) -> str:
    tekst = md.esc(sted)
    if not (paragraf := PARAGRAF.match(sted)):
        return tekst
    anker = hel = f"p{ankerdel(paragraf[1])}"
    stykke, nummer = STYKKE.search(sted), NUMMER.search(sted)
    if stykke or nummer:
        anker += f"-stk{stykke[1] if stykke else 1}"
    if nummer:
        anker += f"-nr{ankerdel(nummer[1])}"
    fundet = next((a for a in (anker, hel) if a in ankre(data, id)), None)
    return f"[{tekst}]({md.relativ(f'{data.sti(id)}#{fundet}', fra)})" if fundet else tekst


def ankerdel(nummer: str) -> str:
    return nummer.lower().replace(" ", "")


@cache
def ankre(data: Data, id: str) -> set[str]:
    dok = data.gaeldende.get(id)
    return set(ANKER.findall(lovtekst.afsnit(data, id))) if dok and id in data.tekst and data.har_side(dok) else set()
