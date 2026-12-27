"""Registerets felter og tilladte værdier: den ene beskrivelse, databasens modeller (model.py) er bygget på.

Kun almindelig Python, så modulet også kan bruges, hvor SQLAlchemy ikke er installeret. En form er str, int, et sæt tilladte tekster,
[form] (en liste), {str: form} (et opslag med frie nøgler) eller Objekt (faste felter). Et nyt felt på en post er en linje her og en
migration i migrationer/versions/; en ny tilladt værdi er kun en linje her.
"""
from __future__ import annotations

from typing import NamedTuple

EDGE_TYPES = {
    "ressortansvar", "delegation", "hjemmel_for", "udsteder", "klageinstans", "domstolsproevelse", "tilsyn", "implementerer_EU", "henviser_til",
}
CERTAINTY = {"verificeret", "sandsynlig", "ukendt"}
STATUS = {"aktiv", "nedlagt", "omdøbt", "ophævet", "ukendt"}
ACCESS = {"API", "bulk", "ELI", "RSS", "HTML", "PDF", "betalingsmur", "ukendt", "ikke-relevant"}
BINDING = {"bindende", "vejledende", "blandet", "ukendt"}
HUL_TYPES = {"betalingsmur", "kun-pdf", "ingen-api", "uklart", "ikke-fundet", "andet"}
INSTANCE_TYPES = {
    "ministerium", "styrelse", "direktorat", "nævn", "klagenævn", "tilsyn", "råd", "fond", "domstol", "ombudsmand", "kommune", "region",
    "offentlig-virksomhed", "eu-institution", "privat-organisation", "standardiseringsorgan",
}
DOCUMENT_TYPES = {
    "dokumentkilde", "lov", "bekendtgørelse", "cirkulære", "vejledning", "teknisk-forskrift", "plan", "regulativ", "eu-direktiv",
    "eu-forordning", "eu-afgørelse", "standard", "branchevejledning", "praksissamling",
}
NODE_TYPES = INSTANCE_TYPES | DOCUMENT_TYPES


class Objekt(NamedTuple):
    kraevet: dict
    valgfri: dict

    @property
    def felter(self) -> dict:
        return {**self.kraevet, **self.valgfri}


def _paastand(kraevet: dict, **valgfri) -> Objekt:
    return Objekt({**kraevet, "kilder": [str], "sikkerhed": CERTAINTY}, {**valgfri, "kilde_note": str})


PROVENIENS = [Objekt({"fil": str}, {"felter": [str], "tekst": str})]
PAASTANDE = {
    "hjemmel": _paastand({"tekst": str}),
    "dokumenttyper": _paastand({"liste": [Objekt({"type": str, "bindende": BINDING}, {"note": str})]}, note=str),
    "url": _paastand({"vaerdi": str}),
    "adgang": _paastand({"vaerdier": [ACCESS]}, note=str, identifikator=str, identifikatorer=[str], formater=[str], sprog=[str], regel=str),
    "identifikatorer": _paastand({}, eli=str, lovtidende=str, lovtidende_tidligere=str, celex=str, journalnr=str, andet=str, katalog_note=str,
                                 gaeldende_i_katalog=str, senere_aendringer=[Objekt({"betegnelse": str, "eli": str}, {})], aendringer_kontrolleret=str),
    "licens": _paastand({"tekst": str}, hjemmel=str, licens_kode=str, retsgrundlag=[str], regel=str),
    "opdatering": _paastand({"frekvens": str}, versionshistorik=str, regel=str),
}
BASELINE = _paastand({})
TIDLIGERE_NAVN = _paastand({"navn": str, "periode": str}, efterfoelger=str, note=str)
NODE = Objekt(
    {"id": str, "navn": str, "type": NODE_TYPES, "ministerium": str, "status": STATUS, "domaener": [str], "tidligere_navne": [TIDLIGERE_NAVN],
     **PAASTANDE, "krydsref_moenstre": [str]},
    {"ingest": Objekt({"vaerdi": int, "besvaer": int, "begrundelse": str}, {}), "note": str, "katalog_id": str, "baseline": BASELINE,
     "proveniens": PROVENIENS})
KANT = _paastand({"type": EDGE_TYPES, "from": str, "to": str, "beskrivelse": str}, domaener=[str], gyldig_fra=str, proveniens=PROVENIENS)
HUL = Objekt({"emne": str, "type": HUL_TYPES, "beskrivelse": str, "noder": [str], "kilder": [str], "domaener": [str]},
             {"oprindelige_emner": [str], "proveniens": PROVENIENS})
OMLAEGNING = _paastand({"dato": str, "omraade": str, "fra": str, "til": str, "retsakt": str})
REGERING = _paastand({"navn": str, "dannet": str, "partier": [str]})
META = Objekt(
    {"titel": str, "dato": str, "opdateret": str},
    {"formaal": str,
     "scope": Objekt({"domaener": [str], "niveauer": {str: str}, "praksis": str, "standarder_og_branchevejledninger": str},
                     {"note": str, "udvidelse_2026_11": str}),
     "katalog": Objekt({"filer": {str: str}, "kilde": str, "id": str, "felter": str, "kanter": str, "sikkerhed": str}, {"datoer_note": str, "tekst": str}),
     "metode": [str], "begraensninger": [str], "sikkerhed": Objekt(dict.fromkeys(sorted(CERTAINTY), str), {}),
     "kanttyper": Objekt(dict.fromkeys(sorted(EDGE_TYPES), str), {}),
     "felter": Objekt({"noder": str, "paastandsfelter": str, "ingest": str}, {"proveniens": str, "regler": {str: str}}),
     "id_konventioner": {str: str}, "evaluering": str})
REGISTER = Objekt({"meta": META, "regering": REGERING, "ressortomlaegninger": [OMLAEGNING], "uafklarede_konflikter": [str],
                   "nodes": [NODE], "edges": [KANT], "huller": [HUL]}, {})


def _navn(nr: int, post) -> str:
    if not isinstance(post, dict):
        return str(nr)
    kant = "|".join(str(post.get(k)) for k in ("from", "type", "to")) if "from" in post else None
    return str(post.get("id") or post.get("emne") or post.get("navn") or kant or nr)


def fejl(form, vaerdi, hvor: str) -> list[str]:
    """Én fejl for hvert ukendt eller manglende felt og hver værdi af en anden form."""
    if isinstance(form, Objekt | dict):
        if not isinstance(vaerdi, dict):
            return [f"{hvor}: skal være et objekt, fik {vaerdi!r:.80}"]
        frit = isinstance(form, dict)
        felter = dict.fromkeys(vaerdi, form[str]) if frit else form.felter
        return ([f"{hvor}: ukendt felt {k!r}" for k in vaerdi if k not in felter or not isinstance(k, str)]
                + [f"{hvor}: felt mangler: {k}" for k in ({} if frit else form.kraevet) if k not in vaerdi]
                + [x for k, f in felter.items() if k in vaerdi for x in fejl(f, vaerdi[k], f"{hvor}.{k}")])
    if isinstance(form, list):
        if not isinstance(vaerdi, list):
            return [f"{hvor}: skal være en liste, fik {vaerdi!r:.80}"]
        return [x for nr, v in enumerate(vaerdi) for x in fejl(form[0], v, f"{hvor}[{_navn(nr, v)}]")]
    if isinstance(form, set):
        return [] if isinstance(vaerdi, str) and vaerdi in form else [f"{hvor}: ukendt værdi {vaerdi!r:.80}; tilladt: {sorted(form)}"]
    return [] if type(vaerdi) is form else [f"{hvor}: skal være {'tekst' if form is str else 'et heltal'}, fik {vaerdi!r:.80}"]
