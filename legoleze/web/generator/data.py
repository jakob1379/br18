from __future__ import annotations

import json
import re
import sys
from collections import defaultdict
from functools import cached_property
from pathlib import Path

import md
from etiketter import UDGAAEDE_ID, emner_af_domaene, etiket

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "dk-regulering" / "scripts"))

import build

SAMLINGER = ("lta", "ltb", "ltc", "mt", "ft", "fob", "retsinfo")
SAMLINGER_MED_KALDENAVN = ("lta", "ltb", "ltc", "mt", "retsinfo")
EU_TYPER = {"eu-direktiv", "eu-forordning", "eu-afgørelse"}
IKRAFTTYPER = {"ikrafttrædelsesbekendtgørelse", "ikrafttrædelsesanordning"}
UDEN_DATO = "1753-01-01"
LFS_POINTER = b"version https://git-lfs"
EU_NUMMER = re.compile(r"eu-\w+-(\d{4})-(\d+)")
ID_I_TEKST = re.compile(r"(?<![\w/.-])[a-z0-9]+(?:-[a-z0-9]+)+(?![\w/]|-\w)")
# "ukendt" er også et almindeligt ord, så det er kun en markering, når det står alene.
PARENTES_ELLER_MARKERING = re.compile(r"[()]|(?<![\w/#-])(?:verificeret|sandsynlig)(?![\w-])|(?:(?<=\()|(?<=[,;] ))ukendt(?=[),;])")
ID_EFTER_PARENTES = re.compile(r"(?<=\()[a-z0-9]+(?:-[a-z0-9]+)+(?=[),;])")
FELTNAVN = re.compile(r"(?<![\w/.-])[a-z]+(?:_[A-Za-z]+)+(?![\w/]|\.\w)")

LAG = {
    (samling, type_): lag
    for samling, lag, typer in (
        (
            "lta",
            "regler",
            "anordning bekendtgørelse bekendtgørelse-af-anordning bekendtgørelse-international ikrafttrædelsesanordning "
            "ikrafttrædelsesbekendtgørelse lov lovbekendtgørelse ændringsanordning ændringsbekendtgørelse ændringslov åbent-brev",
        ),
        ("ltb", "regler", "lov lovtidende-b-dokument"),
        ("ltc", "regler", "bekendtgørelse-international"),
        ("mt", "vejledning", "cirkulære cirkulæreskrivelse skrivelse vejledning ændr-cirkulære"),
        ("mt", "praksis", "endelig-adm-afgørelse"),
        (
            "retsinfo",
            "regler",
            "aftaler anordning bekendtgørelse bekendtgørelse-international bestemmelse direktiv forordning forretningsorden forskrifter "
            "ikrafttrædelsesbekendtgørelse kongelig-resolution konvention lov noteveksling protokol regel reglement regulativ traktat",
        ),
        (
            "retsinfo",
            "vejledning",
            "beskrivelse betingelser cirkulære cirkulæreskrivelse datasammenskrivning eneretsbevilling henstilling instruks kommentar "
            "kundgørelse meddelelse orientering patent pjece plakat rapport rescript resum retningslinier ritual skrivelse stor-vejledning "
            "tekstanmærkning vejledning ændr-cirkulære",
        ),
        ("retsinfo", "praksis", "afgørelse dom endelig-adm-afgørelse udtalelse"),
        ("fob", "praksis", "egen-drift-projekter inspektionssager opfølgning-til-inspektionssager opfølgning-til-udtalelser udtalelser"),
        (
            "ft",
            "forarbejder",
            "beretning-over-beslutningsforslag beretning-over-lovforslag beslutningsforslag-som-fremsat beslutningsforslag-som-vedtaget "
            "betænkning-over-beslutningsforslag betænkning-over-lovforslag lovforslag-som-fremsat lovforslag-som-vedtaget "
            "selvstændig-beretning skriftlig-fremsættelse skriftlig-fremsættelse-af-besl-forslag skriftlig-fremsættelse-af-lovforslag "
            "tilføjelse-til-betænkning tilføjelse-til-tillægsbetænkning tillægsbetænkning-over-lovforslag "
            "ændringsforslag-til-2-behandling-b ændringsforslag-til-2-behandling-l ændringsforslag-til-3-behandling",
        ),
    )
    for type_ in typer.split()
}


def gaeldende(dok: dict) -> bool:
    return dok["status"]["vaerdi"] == "gældende"


def samling(dok: dict) -> str:
    return dok["id"].split("-")[0]


def udstedt(dok: dict) -> str:
    """1. januar i en udtalelse fra ombudsmanden eller en vejledning mv. er Retsinformations udfyldning, når kun året kendes."""
    dato = dok["datoer"].get("udstedt") or ""
    if samling(dok) in ("fob", "retsinfo") and dato != UDEN_DATO:
        dato = dato.removesuffix("-01-01")
    return "" if dato == UDEN_DATO else dato


def aar(dok: dict) -> str:
    return udstedt(dok)[:4] or "uden-dato"


def mappe(type_: str) -> str:
    return type_.replace("æ", "ae").replace("ø", "oe").replace("å", "aa")


def kraev(rod: Path, sti: str) -> Path:
    fil = rod / sti
    if not fil.is_file():
        raise SystemExit(f"Inputfilen mangler: {sti}")
    with fil.open("rb") as fh:
        start = fh.read(len(LFS_POINTER))
    if not start:
        raise SystemExit(f"Inputfilen er tom: {sti}")
    if start == LFS_POINTER:
        raise SystemExit(f"Inputfilen er en Git LFS-pointer, ikke data (kør git lfs pull): {sti}")
    return fil


def linjer(fil: Path) -> list[dict]:
    with fil.open(encoding="utf-8") as fh:
        return [json.loads(linje) for linje in fh]


def indlaes(rod: Path) -> Data:
    kraev(rod, "dk-regulering/registry.yaml")
    for navn in [f"retsinformation_{s}" for s in SAMLINGER] + ["kanter", "eu_index", "tekst"]:
        kraev(rod, f"dk-regulering/katalog/{navn}.jsonl")
    for tekst in linjer(rod / "dk-regulering/katalog/tekst.jsonl"):
        kraev(rod, tekst["xml"])
    eksport = [kraev(rod, f"intermediate/corpus/eksport/{s}.jsonl") for s in SAMLINGER_MED_KALDENAVN]
    omraader = kraev(rod, "dashboard/omraader.json")

    build.ROOT = rod / "dk-regulering"
    build.REGISTRY = build.ROOT / "registry.yaml"
    build.KATALOG_DIR = build.ROOT / "katalog"
    register = build.load()
    katalog = build.load_katalog()
    fejl = build.validate(register) or build.validate_katalog(register, katalog)
    if fejl:
        raise SystemExit("\n".join([f"Data er ugyldige ({len(fejl)} fejl):", *(f"  - {f}" for f in fejl)]))

    kaldenavne, bekendtgjort = {}, {}
    for fil in eksport:
        with fil.open(encoding="utf-8") as fh:
            for linje in fh:
                if '"PopulærTitel"' in linje or '"BekendtgørelsesDato"' in linje:
                    post = json.loads(linje)
                    if post.get("PopulærTitel", "").strip():
                        kaldenavne[post["ACCN"]] = md.titel(post["PopulærTitel"])
                    if dag := post.get("BekendtgørelsesDato"):
                        bekendtgjort[post["ACCN"]] = dag
    data = Data(rod, register, katalog, kaldenavne, bekendtgjort, json.loads(omraader.read_text(encoding="utf-8")))
    for post in [*register["nodes"], *register["edges"], *register["huller"]]:
        for domaene in post.get("domaener") or []:
            emner_af_domaene(domaene, data.emner)
    return data


class Data:
    def __init__(self, rod: Path, register: dict, katalog: dict, kaldenavne: dict, bekendtgjort: dict, omraader: list[dict]):
        self.rod = rod
        self.register = register
        self.dokumenter = {d["id"]: d for d in katalog["docs"]}
        self.gaeldende = {i: d for i, d in sorted(self.dokumenter.items()) if gaeldende(d)}
        self.noder = {n["id"]: n for n in register["nodes"]}
        self.eu = {e["id"]: e for e in katalog["eu"]}
        self.tekst = {t["id"]: t for t in katalog["tekst"]}
        self.emner = {o["omraade"]: o for o in omraader}
        self.ukendte_par: dict[str, list[str]] = {}
        self._kaldenavne = kaldenavne
        self._bekendtgjort = bekendtgjort
        self._katalogkanter = katalog["edges"]
        # katalog_id på en ophævet retskilde kan pege på afløseren, som er en anden lov.
        self._dokument_for = {
            n["id"]: n["katalog_id"]
            for n in register["nodes"]
            if n.get("katalog_id") and not (n["status"] == "ophævet" and n["katalog_id"] in self.gaeldende)
        }
        self._node_uden_gaeldende = {
            n["katalog_id"]: n["id"]
            for n in register["nodes"]
            if n["status"] == "aktiv" and n.get("katalog_id") in self.dokumenter.keys() - self.gaeldende.keys()
        }

    def egen_id(self, id: str) -> str:
        """Id'et, som en nodes kanter og huller står under: dokumentets, når noden har et."""
        return self._dokument_for.get(id, id)

    def lag(self, dok: dict) -> str:
        noegle = (samling(dok), dok["type"])
        if noegle not in LAG:
            raise SystemExit(f"Ukendt dokumenttype: {dok['type']!r} i samlingen {noegle[0]!r} ({dok['id']}) mangler i tabellen LAG i generator/data.py")
        return LAG[noegle]

    def har_side(self, dok: dict) -> bool:
        return gaeldende(dok) and self.lag(dok) in ("regler", "vejledning")

    def maerke(self, dok: dict) -> str:
        lag = self.lag(dok)
        if lag == "regler" and dok.get("dokumentrolle", "hoved") != "hoved":
            return "Ændringsregler"
        return etiket("lag", lag)

    def nummer(self, dok: dict) -> str:
        if dok["type"] in EU_TYPER:
            if not (delt := EU_NUMMER.fullmatch(dok["id"])):
                return dok["identifikatorer"].get("celex", "")
            aar_, nummer = delt.groups()
            if dok["type"] == "eu-forordning" and int(aar_) < 2015:
                return f"{nummer}/{aar_}"
            return f"{aar_[2:] if int(aar_) < 1999 else aar_}/{nummer}"
        if lovtidende := dok["identifikatorer"].get("lovtidende"):
            return lovtidende
        _, aar_, nummer = (dok["id"] + "-").split("-")[:3]
        if samling(dok) != "ft":
            return f"nr. {nummer} af {aar_}"
        start = int(aar_[:4])
        folketingsaar = f"samling {start}-{start + 1} ({aar_[4]}. samling)"
        if lovforslag := dok.get("lovforslag"):
            return f"L {lovforslag.split('-')[1]} · {folketingsaar}"
        return folketingsaar

    def navn(self, id: str) -> str:
        if post := self.noder.get(id) or self.dokumenter.get(id):
            return md.titel(post["navn"])
        if eu := self.eu.get(id):
            return f"{etiket('nodetype', eu['type'])} {self.nummer(eu)} (CELEX {eu['identifikatorer']['celex']})"
        return id

    def kaldenavn(self, id: str) -> str:
        dok = self.dokumenter.get(id)
        kaldenavn = self._kaldenavne.get(dok["identifikatorer"].get("accession"), "") if dok else ""
        return "" if kaldenavn.casefold() == self.navn(id).casefold() else kaldenavn

    def bekendtgjort(self, dok: dict) -> str:
        """Dagen for den første kundgørelse i Retsinformations eksport (ÅÅÅÅMMDD)."""
        return self._bekendtgjort.get(dok["identifikatorer"].get("accession"), "")

    def emne(self, slug: str) -> str:
        if slug not in self.emner:
            raise SystemExit(f"Ukendt retsområde: {slug!r} mangler i dashboard/omraader.json")
        return self.emner[slug]["navn"]

    def sti(self, id: str) -> str | None:
        id = self.egen_id(id)
        if dok := self.dokumenter.get(id):
            if not gaeldende(dok):
                node = self._node_uden_gaeldende.get(id)
                return f"kilder/{node}.md" if node else None
            if self.har_side(dok):
                return f"dok/{id}.md"
            return f"{self.lag(dok)}/{mappe(dok['type'])}/{aar(dok)}.md#{id}"
        if node := self.noder.get(id):
            if node["type"] in build.INSTANCE_TYPES:
                return f"myndigheder/{id}.md"
            if node["type"] in EU_TYPER:
                return f"eu/{id}.md"
            return None if node["status"] == "ophævet" else f"kilder/{id}.md"
        return f"eu/{id}.md" if id in self._eu_i_brug else None

    def link(self, id: str, fra: str) -> str:
        id = self.egen_id(id)
        navn = md.esc(md.uden_punktum(self.navn(id)))
        if sti := self.sti(id):
            navn = f"[{navn}]({md.relativ(sti, fra)})"
        if (dok := self.dokumenter.get(id)) and not gaeldende(dok):
            return f"{navn}, {md.esc(self.nummer(dok))} (ikke gældende), {md.kilder(dok['kilder'])}"
        if not sti and (node := self.noder.get(id)):
            adresse = node["url"].get("vaerdi")
            return f"{navn} (ikke gældende)" + (f", {md.kilde(adresse)}" if adresse and adresse not in build.NO_URL else "")
        return navn

    def prosa(self, tekst: str, fra: str) -> str:
        """Registerets prosa med navne og links i stedet for id'er, danske ord for datakoder og links på markeringer i parentes."""
        tekst = tekst.replace("domstolsproevelse", "domstolsprøvelse")
        tekst = md.esc(FELTNAVN.sub(lambda m: f"»{m[0].replace('_', ' ')}«", self._uden_gentaget_navn(tekst)))
        dybde = 0

        def maerke(m: re.Match[str]) -> str:
            nonlocal dybde
            if m[0] == "(":
                dybde += 1
            elif m[0] == ")":
                dybde = max(dybde - 1, 0)
            elif dybde:
                return f"{md.sikkerhed(m[0], fra)}{{ .i-prosa }}"
            return m[0]

        return PARENTES_ELLER_MARKERING.sub(maerke, ID_I_TEKST.sub(lambda m: self._id_i_prosa(m[0], fra), tekst))

    def _uden_gentaget_navn(self, tekst: str) -> str:
        """Står id'et i parentes lige efter sit eget navn, tager det navnets plads, så navnet står én gang og med link."""
        for id in dict.fromkeys(ID_EFTER_PARENTES.findall(tekst)):
            if (egen := self.egen_id(id)) in self.dokumenter and egen not in self.gaeldende:
                continue
            navn = self.navn(egen)
            navne = "|".join(map(re.escape, (navn, re.split(r" – | \(", navn)[0])))
            tekst = re.sub(rf"(?i)(?<!\w)(?:{navne}) \({id}(\)|[,;] )", lambda m, id=id: id if m[1] == ")" else f"{id} (", tekst)
        return tekst

    def _id_i_prosa(self, id: str, fra: str) -> str:
        if any(id in kendte for kendte in (self.noder, self.dokumenter, self.eu)):
            return self.link(id, fra)
        return "et ministerium, der ikke er i registeret" if id.startswith("min-") else UDGAAEDE_ID.get(id, id)

    def ids_i_mappe(self, mappe_: str) -> list[str]:
        return [id for id in sorted({*self.noder, *self.eu}) if self.sti(id) == f"{mappe_}/{id}.md"]

    @cached_property
    def typer(self) -> dict[tuple[str, str], list[str]]:
        typer = defaultdict(list)
        for id, dok in self.gaeldende.items():
            typer[self.lag(dok), dok["type"]].append(id)
        return dict(typer)

    @cached_property
    def _eu_i_brug(self) -> set[str]:
        return {k["to"] for k in self._katalogkanter if k["to"] in self.eu and k["from"] in self.gaeldende}

    @cached_property
    def _kantindeks(self) -> dict[str, list[dict]]:
        indeks = defaultdict(list)
        noegler = set()

        def tilfoej(kant: dict) -> None:
            fra, til = (self._dokument_for.get(kant[e], kant[e]) for e in ("from", "to"))
            noegler.add((fra, til, kant["type"]))
            for ende in {fra, til}:
                indeks[ende].append(kant)

        for kant in self.register["edges"]:
            tilfoej({"metode": "registry", "begrundelse": kant["beskrivelse"], **kant})
        for kant in self._katalogkanter:
            # Kun her er beskrivelsen dokumentets egne ord. Ellers er den en fast sætning, der gentager relationen og metoden.
            tilfoej({"begrundelse": kant["beskrivelse"], **kant} if kant["metode"] == "bestemmelse" else kant)
        for id, dok in self.gaeldende.items():
            ministerium = dok.get("ministerium") or {}
            if ministerium.get("vaerdi") in self.noder and (ministerium["vaerdi"], id, "ressortansvar") not in noegler:
                tilfoej({
                    "from": ministerium["vaerdi"],
                    "to": id,
                    "type": "ressortansvar",
                    "beskrivelse": "",
                    "sikkerhed": ministerium["sikkerhed"],
                    "metode": ministerium["metode"],
                    "kilder": ministerium.get("kilder") or (dok["kilder"] if ministerium["sikkerhed"] == "verificeret" else []),
                })
        return indeks

    def kanter(self, id: str) -> dict[tuple[str, str], list[dict]]:
        id = self.egen_id(id)
        flettet = {}
        for kant in self._kantindeks.get(id, []):
            fra, til = (self._dokument_for.get(kant[e], kant[e]) for e in ("from", "to"))
            foerste = flettet.get((fra, til, kant["type"]), {})
            flettet[fra, til, kant["type"]] = {
                **kant,
                **foerste,
                "from": fra,
                "to": til,
                "metoder": list(dict.fromkeys([*foerste.get("metoder", []), kant["metode"]])),
                "kilder": list(dict.fromkeys([*foerste.get("kilder", []), *kant["kilder"]])),
                "begrundelser": list(dict.fromkeys(filter(None, [*foerste.get("begrundelser", []), kant.get("begrundelse")]))),
            }
        ud = defaultdict(list)
        for (fra, til, type_), kant in flettet.items():
            if fra == id:
                ud[type_, "ud"].append(kant)
            if til == id:
                ud[type_, "ind"].append(kant)
        return dict(ud)

    @cached_property
    def _noder_for(self) -> dict[str, list[dict]]:
        indeks = defaultdict(list)
        for node, dok in self._dokument_for.items():
            indeks[dok].append(self.noder[node])
        return indeks

    def noder_for(self, dok_id: str) -> list[dict]:
        return self._noder_for.get(dok_id, [])

    def huller_for(self, id: str) -> list[dict]:
        id = self.egen_id(id)
        return [h for h in self.register["huller"] if any(self._dokument_for.get(n, n) == id for n in h.get("noder") or [])]

    @cached_property
    def _aendret_af(self) -> dict[str, dict[str, str]]:
        """Metoden bag hver ændring (ikke et dokument, forskriften kun ophæver: kun_ophaever; en ikrafttrædelsesforskrift bliver, for den sætter også i kraft): "retsinformation" uden forbehold, ellers den metode, der gør den sandsynlig (aendrer_grundlag eller katalogets sammenligning af titler). Retsinformations egne lister
        (ÆndrerI, der gør en titelkant verificeret, og senere_aendret_ved) går forud."""
        indeks = defaultdict(dict)
        for id, dok in self.gaeldende.items():
            for maal in dok.get("aendrer") or []:
                indeks[maal][id] = "retsinformation"
            for grundlag in dok.get("aendrer_grundlag") or []:
                if grundlag["sikkerhed"] != "verificeret":
                    indeks[grundlag["til"]][id] = grundlag["metode"]
            if dok["type"] not in IKRAFTTYPER:
                for maal in dok.get("kun_ophaever") or []:
                    del indeks[maal][id]
        for kant in self._katalogkanter:
            if kant["metode"] == "titel-navnematch" and kant["sikkerhed"] != "verificeret" and kant["from"] in indeks.get(kant["to"], {}):
                indeks[kant["to"]][kant["from"]] = kant["metode"]
        for kant in self._katalogkanter:
            if senere := kant.get("senere_aendret_ved"):
                indeks[kant["to"]].update(dict.fromkeys(senere, "retsinformation"))
        return indeks

    def aendret_af(self, dok_id: str) -> list[tuple[dict, str]]:
        fundet = [(self.dokumenter[id], metode) for id, metode in self._aendret_af.get(dok_id, {}).items()]
        return sorted(fundet, key=lambda par: (udstedt(par[0]), par[0]["id"]), reverse=True)
