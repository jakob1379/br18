"""Registerets felter, tilladte værdier og regler: den ene beskrivelse, som databasens modeller (model.py), build.py og populate.py bygger på.

Kun almindelig Python, så modulet også kan bruges, hvor SQLAlchemy ikke er installeret. VALUE_KEYS er de felter, et fund til populate.py må
udfylde på en påstand, EMPTY værdien på en påstand uden belæg, og ENDS de nodetyper, en kant går mellem (None: alle). En form er str, int, et sæt tilladte tekster,
datetime.date (en rigtig kalenderdag som tekst ÅÅÅÅ-MM-DD),
[form] (en liste), {str: form} (et opslag med frie nøgler) eller Objekt (faste felter). Et nyt felt på en post er en linje her og en
migration i migrationer/versions/; en ny tilladt værdi er kun en linje her.
"""
from __future__ import annotations

import datetime
import re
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
NOT_FOUND = "ikke fundet"
NO_URL = {NOT_FOUND, "ikke relevant"}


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
                                 gaeldende_i_katalog=str, senere_aendringer=[Objekt({"betegnelse": str, "eli": str}, {})], aendringer_kontrolleret=str,
                                 afloeses_af=_paastand({"betegnelse": str, "eli": str, "siden": datetime.date, "kontrolleret": datetime.date},
                                                       dag=datetime.date, citat=str, grund=str)),
    "licens": _paastand({"tekst": str}, hjemmel=str, licens_kode=str, retsgrundlag=[str], regel=str),
    "opdatering": _paastand({"frekvens": str}, versionshistorik=str, regel=str),
}
CLAIM_FIELDS = tuple(PAASTANDE)
BASELINE = _paastand({})
IKRAFT = _paastand({"dag": datetime.date}, citat=str)
TIDLIGERE_NAVN = _paastand({"navn": str, "periode": str}, efterfoelger=str, note=str)
NODE = Objekt(
    {"id": str, "navn": str, "type": NODE_TYPES, "ministerium": str, "status": STATUS, "domaener": [str], "tidligere_navne": [TIDLIGERE_NAVN],
     **PAASTANDE, "krydsref_moenstre": [str]},
    {"ingest": Objekt({"vaerdi": int, "besvaer": int, "begrundelse": str}, {}), "note": str, "katalog_id": str, "baseline": BASELINE,
     "proveniens": PROVENIENS, "ikraft": IKRAFT})
KANT = _paastand({"type": EDGE_TYPES, "from": str, "to": str, "beskrivelse": str}, domaener=[str], gyldig_fra=str, proveniens=PROVENIENS)
HUL = Objekt({"emne": str, "type": HUL_TYPES, "beskrivelse": str, "noder": [str], "kilder": [str], "domaener": [str]},
             {"oprindelige_emner": [str], "proveniens": PROVENIENS})
OMLAEGNING = _paastand({"dato": str, "omraade": str, "fra": str, "til": str, "retsakt": str})
REGERING = _paastand({"navn": str, "dannet": str, "partier": [str]})
META = Objekt(
    {"titel": str, "dato": str, "opdateret": str},
    {"formaal": str, "skema": {"0001", "0002"},
     "scope": Objekt({"domaener": [str], "niveauer": {str: str}, "praksis": str, "standarder_og_branchevejledninger": str},
                     {"note": str, "udvidelse_2026_11": str}),
     "katalog": Objekt({"filer": {str: str}, "kilde": str, "id": str, "felter": str, "kanter": str, "sikkerhed": str}, {"datoer_note": str, "tekst": str}),
     "metode": [str], "begraensninger": [str], "sikkerhed": Objekt(dict.fromkeys(sorted(CERTAINTY), str), {}),
     "kanttyper": Objekt(dict.fromkeys(sorted(EDGE_TYPES), str), {}),
     "felter": Objekt({"noder": str, "paastandsfelter": str, "ingest": str}, {"proveniens": str, "regler": {str: str}}),
     "id_konventioner": {str: str}, "evaluering": str})
REGISTER = Objekt({"meta": META, "regering": REGERING, "ressortomlaegninger": [OMLAEGNING], "uafklarede_konflikter": [str],
                   "nodes": [NODE], "edges": [KANT], "huller": [HUL]}, {})
IKKE_LAESERTEKST = {"id", "from", "to", "noder", "domaener", "kilder", "belaeg", "katalog_id", "oprindelige_emner",
                    "krydsref_moenstre", "ingest", "proveniens"}

VALUE_KEYS = {
    "hjemmel": ("tekst",), "dokumenttyper": ("liste",), "url": ("vaerdi",), "adgang": ("vaerdier", "note"),
    "identifikatorer": ("eli", "lovtidende", "celex", "journalnr", "andet"), "licens": ("tekst",),
    "opdatering": ("frekvens", "versionshistorik"),
}
EMPTY = {
    "hjemmel": {"tekst": "ikke undersøgt"}, "dokumenttyper": {"liste": []}, "url": {"vaerdi": NOT_FOUND},
    "adgang": {"vaerdier": ["ukendt"]}, "identifikatorer": {}, "licens": {"tekst": "ikke undersøgt"},
    "opdatering": {"frekvens": "ukendt", "versionshistorik": "ukendt"},
}
RULE_TEXT = {
    "retsinformation-adgang-vejledninger": {
        "vaerdier": ["ELI", "HTML", "PDF"],
        "note": "Vejledninger kan være optaget på retsinformation.dk som dokumenttypen VEJ (fx VEJ nr. 9594 af 09/07/2021) og er da tilgængelige gratis med ELI-URI "
                "i HTML, PDF og XML. Pligten til at aflevere til Retsinformation omfatter dog kun retligt bindende forskrifter, så en vejledning kan også alene være "
                "offentliggjort på den udstedende myndigheds eget website. Adgangsvejen kan derfor være forskellig fra vejledning til vejledning.",
        "kilder": ["https://www.lovguiden.dk/loven/vejledning-om-administrative-forskrifter/8",
                   "https://www.lovguiden.dk/loven/cirkulære-om-indlæggelse-af-forskrifter-og-administrative-afgørelser-i-retsinformation/kapitel-1",
                   "https://www.retsinformation.dk/eli/retsinfo/2024/9300/pdf", "https://eur-lex.europa.eu/eli-register/denmark.html?locale=pt"],
        "sikkerhed": "sandsynlig", "regel": "retsinformation-adgang-vejledninger"},
    "ophavsret-9-vejledninger": {
        "tekst": "Myndighedsvejledninger er ikke retligt bindende 'administrative forskrifter' (Justitsministeriets vejledning om administrative forskrifter "
                 "behandler vejledninger særskilt). Om de er 'lignende offentlige aktstykker' efter ophavsretslovens § 9, stk. 1 og dermed fri for ophavsret, er ikke "
                 "generelt afklaret i de fundne kilder. Status bør angives som 'sandsynligvis fri efter § 9, stk. 1 – ikke afklaret'. Selvstændige bidrag (fx "
                 "illustrationer, fotos, eksterne forfatteres bidrag) kan under alle omstændigheder være beskyttet (§ 9, stk. 2).",
        "hjemmel": "Lov om ophavsret § 9 (fortolkning)",
        "kilder": ["https://www.retsinformation.dk/eli/lta/2023/1093/pdf", "https://themis.dk/synopsis/docs/lovsamling/Ophavsretsloven.html",
                   "https://www.lovguiden.dk/loven/vejledning-om-administrative-forskrifter/8"],
        "sikkerhed": "sandsynlig", "regel": "ophavsret-9-vejledninger"},
    "retsinformation-opdatering-vejledninger": {
        "frekvens": "uregelmæssig (efter behov hos udstedende myndighed)",
        "versionshistorik": "Der er ingen fast opdateringsfrekvens. Vejledninger revideres af den udstedende myndighed efter behov, typisk ved udsendelse "
                            "af en ny vejledning. For vejledninger på Retsinformation sker optagelse ved myndighedens indberetning, og Retsinformation "
                            "opdateres dagligt.",
        "kilder": ["https://sprogressource.digst.govcloud.dk/dataset/retsinformation", "https://www.lovguiden.dk/loven/vejledning-om-administrative-forskrifter/8"],
        "sikkerhed": "sandsynlig", "regel": "retsinformation-opdatering-vejledninger"},
}
RETSINFORMATION = r"https?://(?:www\.)?(?:retsinformation|lovtidende)\.dk/"
EU_UDGIVER = r"https?://(?:eur-lex|data|publications|op)\.europa\.eu/"
# Nodetyper, adressens begyndelse og reglen pr. felt. Reglernes ordlyd og belæg står i meta.felter.regler.
REGLER = (
    ({"lov", "bekendtgørelse", "cirkulære"}, RETSINFORMATION,
     {"adgang": "retsinformation-adgang", "licens": "ophavsret-9-forskrifter", "opdatering": "retsinformation-opdatering"}),
    ({"vejledning"}, RETSINFORMATION,
     {"adgang": "retsinformation-adgang-vejledninger", "licens": "ophavsret-9-vejledninger", "opdatering": "retsinformation-opdatering-vejledninger"}),
    ({"eu-direktiv", "eu-forordning", "eu-afgørelse"}, EU_UDGIVER,
     {"adgang": "eurlex-adgang", "licens": "eurlex-genbrug-2011-833", "opdatering": "eurlex-opdatering"}),
)
REGEL_ADGANG = {"ELI", "HTML", "PDF"}
# Feltet, den regel det har uden for reglens betingelse (None: reglens værdi uden regel og kilde), og grunden. Alt andet på feltet kontrolleres.
REGEL_UNDTAGELSER = {
    "eu-dec-2012-21.adgang": (None, "værdien er reglens, men står uden kilde og som ikke efterprøvet"),
    "vejl-forsyningstilsynet-vejledninger.adgang": ("retsinformation-adgang-vejledninger",
        "ikke afklaret: tilsynets eget websted, og feltets kilder viser ikke ELI; nogle vejledninger har det, fx https://www.retsinformation.dk/eli/retsinfo/2025/9890"),
    "vejl-landzoneadministration.adgang": ("retsinformation-adgang-vejledninger",
        "adressen er en PDF på plst.dk; Retsinformation har vejledningen som VEJ nr. 9563 af 16/10/2002, der er historisk"),
    "vejl-nationale-interesser.licens": ("ophavsret-9-vejledninger", "ligger på cdn.plst.dk; feltets tekst gælder myndighedsvejledninger i almindelighed"),
    "vejl-sik-vejledninger.licens": ("ophavsret-9-vejledninger", "ligger på erhvervsstyrelsen.dk; feltets tekst gælder myndighedsvejledninger i almindelighed"),
    "vejl-udstykningskontrol.licens": ("ophavsret-9-vejledninger", "ligger hos Geodatastyrelsen; feltets tekst gælder myndighedsvejledninger i almindelighed"),
}
# EU-retsakter med felter mærket ukendt, fordi det ikke er afgjort, om reglens værdi skal sættes.
REGEL_IKKE_SAT = {
    "eu-dec-2012-32", "eu-dec-2024-365", "eu-dec-2024-367", "eu-dec-2024-368", "eu-dir-1989-665", "eu-dir-1992-13", "eu-dir-1992-58", "eu-dir-2006-118",
    "eu-dir-2008-105", "eu-dir-2009-138", "eu-dir-2013-36", "eu-dir-2014-24", "eu-dir-2014-25", "eu-dir-2014-29", "eu-dir-2014-65", "eu-dir-2014-89", "eu-dir-2015-849",
    "eu-dir-2016-680", "eu-dir-2018-1972", "eu-dir-2022-2555", "eu-dir-2024-1711", "eu-dom-c-323-17", "eu-dom-c-473-19", "eu-reg-2002-178", "eu-reg-2004-883",
    "eu-reg-2008-765", "eu-reg-2009-987", "eu-reg-2013-575", "eu-reg-2016-1388", "eu-reg-2016-1447", "eu-reg-2016-631", "eu-reg-2016-679", "eu-reg-2024-1747",
    "eu-reg-2024-1789", "eu-reg-2024-369", "eu-reg-2024-370", "eu-reg-2026-667",
}
RI_TYPES = {"lov", "bekendtgørelse", "cirkulære", "vejledning"}
PUBLIC = INSTANCE_TYPES - {"privat-organisation", "standardiseringsorgan"}
ENDS = {
    "ressortansvar": ({"ministerium"}, None), "delegation": (INSTANCE_TYPES, INSTANCE_TYPES), "hjemmel_for": (DOCUMENT_TYPES, None),
    "udsteder": (INSTANCE_TYPES, DOCUMENT_TYPES), "klageinstans": (INSTANCE_TYPES, INSTANCE_TYPES), "tilsyn": (INSTANCE_TYPES, None),
    "domstolsproevelse": ({"domstol"}, None),
    "implementerer_EU": (DOCUMENT_TYPES, DOCUMENT_TYPES), "henviser_til": (DOCUMENT_TYPES, DOCUMENT_TYPES),
}
PRIMARY = {"retsinformation.dk", "lovtidende.dk", "ft.dk", "europa.eu", "domstol.dk", "stm.dk", "regeringen.dk"}
SECONDARY = {"lovguiden.dk", "lex.dk", "wikipedia.org", "danskelove.dk", "jurabibliotek.dk", "jurabibliotek.ai", "themis.dk"}


def _navn(nr: int, post) -> str:
    if not isinstance(post, dict):
        return str(nr)
    kant = "|".join(str(post.get(k)) for k in ("from", "type", "to")) if "from" in post else None
    return str(post.get("id") or post.get("emne") or post.get("navn") or kant or nr)


def foraeldet(node: dict) -> list[tuple]:
    """Stien til ikraft og identifikatorer.afloeses_af, når feltet hører til et andet dokument end det, noden nu peger på: dokumentets adresse
    (identifikatorer.eli) står ikke i feltets kilder. Det kommende dokument er også forældet, når noden selv peger på det eller ikke er aktiv."""
    ids = node.get("identifikatorer") or {}
    kommende, ikraft = ids.get("afloeses_af"), node.get("ikraft")
    dok = lambda adresse: re.sub(r"/(?:pdf|xml|html)$", "", str(adresse).rstrip("/"))
    eli = dok(ids.get("eli"))
    return ([("ikraft",)] * bool(ikraft and eli not in map(dok, ikraft.get("kilder") or []))
            + [("identifikatorer", "afloeses_af")] * bool(kommende and (eli not in map(dok, kommende.get("kilder") or []) or eli == dok(kommende.get("eli")) or node.get("status") != "aktiv")))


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
    if form is datetime.date:
        try:
            if re.fullmatch(r"\d{4}-\d{2}-\d{2}", vaerdi) and datetime.date.fromisoformat(vaerdi):
                return []
        except (TypeError, ValueError):
            pass
        return [f"{hvor}: skal være en dag (ÅÅÅÅ-MM-DD), fik {vaerdi!r:.80}"]
    return [] if type(vaerdi) is form else [f"{hvor}: skal være {'tekst' if form is str else 'et heltal'}, fik {vaerdi!r:.80}"]
