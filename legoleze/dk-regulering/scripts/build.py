#!/usr/bin/env python3
"""Validate registry.yaml and generate the derived Markdown views.

registry.yaml is the single source of truth. Everything under diagrammer/,
plus datakilder.md and huller.md, is generated from it by this script and
must not be edited by hand.

    python3 dk-regulering/scripts/build.py            # validate + write views
    python3 dk-regulering/scripts/build.py --check    # validate + fail if views are stale
    python3 dk-regulering/scripts/build.py --selftest

Requires PyYAML.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

import yaml

sys.path.append(str(Path(__file__).resolve().parents[2] / "pipeline"))

from skema import (
    ACCESS,
    BINDING,
    CERTAINTY,
    CLAIM_FIELDS,
    EDGE_TYPES,
    EU_UDGIVER,
    IKKE_LAESERTEKST,
    INSTANCE_TYPES,
    NO_URL,
    NODE_TYPES,
    NOT_FOUND,
    PROVENIENS,
    REGEL_ADGANG,
    REGEL_IKKE_SAT,
    REGEL_UNDTAGELSER,
    REGLER,
    RETSINFORMATION,
    STATUS,
    foraeldet,
)

ROOT = Path(__file__).resolve().parent.parent
REGISTRY = ROOT / "registry.yaml"
DIAGRAM_DIR = ROOT / "diagrammer"
KATALOG_DIR = ROOT / "katalog"

ID_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
URL_RE = re.compile(r"^https?://\S+$")
DAG = r"(?:\d{4}-\d\d-\d\d|\d{1,2}/\d{1,2}/\d{4})"
ARBEJDSNOTE = re.compile(
    r"(?i:JGA)[- ]\d+|(?:(?<![\w/.-])|(?<=legoleze/)|(?<=\./))(?:raw|intermediate|pipeline|dk-regulering)/|\bWeb(?:Fetch|Search)\b|\b[Bb]otmur|(?<!-)\bdanish-law-mcp\b(?! \(Ansvar)|\b[a-z]+\.(?:note|vaerdi|[a-z]+_[a-z_]+)\b|\beksport\.\w|\bregistry\.yaml\b|\.(?:dom|status|kontrol|forslag|review)\.json\b|\b[Rr]unde \d{1,2}\b"
    r"|(?<!KMD )(?<!-)\b(?:Haiku|Opus|Sonnet|Claude|curl)\b(?!-)|(?<![Uu]nion )\bregistry\b(?!\.\w)|\bmeta\.(?!com\b)\w|\bForsøgt lukket \d{4}-|\b[\w-]+\.(?:py|jsonl|tsv)\b|\bLeveret (?:\d{4}-|\d{1,2}/)|\b(?:RETTET|RETTELSE|VERIFIKATION)\b(?=:| \d)|\bRAG-|\bKortlægning [AB]\b"
    r"|(?i:(?<![\w/])(?:\w+-|\w*s|gruppe|samle|dokument|lov)?node(?:n|r|rne|ns|rnes)?\b|\b\w*kanttype\w*|\bkant(?:en|er|erne)\b|\b(?:delegations|klageinstans|klage|tilsyns|hjemmels|ressortansvars|ressort)kant|(?<!union )\bregistry(?:\'?et|-)"
    r"|\b\w+-agent(?:en|er|erne)?\b|\bsubagent|\bkontrolagent|\b(?!(?:emas|ets)-)\w*[a-zæøå]-verifikator|\baf verifikator:|\borkestrator|\bscope\b(?![ -]\d)|\bid-konvention|\bnyt (?:samle-)?id\b(?!-)|\bhullet lukkes\b|\bdenne (?:pakke|kortlægning)\b|\b(?:denne|tidligere|senere) (?:runde|kørsel)\b|\bkørslens\b|\bbaselines?\b|\bfacits?\b|\bsøgebudget|\bmodelviden\b"
    r"|\baudit-?(?:spor|påstand)|\b(?:lov|tekst)-kommando|\bkatalog-?(?:lag|post|dokument))|\A[^©]*? \| "
    # opslagslog, status på et hul, søgemaskinens og robottens vilkår, belæggets herkomst og registerets eget vedligehold
    rf"|(?i:(?:\b(?:læst|set|slået op|hentet|kontrolleret|optalt|belagt)|(?:\A|(?<=\()|(?<=[.,:;] ))(?:søgt|prøvet|undersøgt|afklaret|gennemgået))(?: hos \w+)?(?:,| den)?:? {DAG}|\blæst hos Retsinformation \({DAG}|\båbnet \d{{4}}-|\b(?:tom|tomt|tomme|fejl|fundet|resultater) ved hentning\b|(?<!ikke )\bslået (?:op|efter) (?:hos|på) (?:Retsinformation|EUR-Lex|[\w-]+\.(?:dk|eu)\b)|(?:\(|\bældste |\bversion |\bkonsolidering )set: \d|\A{DAG}: |\b(?:gav|svarede?) (?:HTTP (?:404|403|429)\b|(?:404|403|429)(?=[.,;)]|\Z| den \d| på [\w-]+\.dk\b)))"
    r"|\bÅbent(?: er| kun)?:|\bÅbent er(?:,| (?:kun|alene|også|licens)\b)|\bÅbent om (?:licens|adresse|hvorvidt|hvem)\b|\bDelvist lukket\b|\bAfklaret:|\bFundet(?::| \d)|\bForsøgt afklaret\b|\blicensen er åben\b|\bDesuden åbent\b|\b[Ss]tadig åbent:"
    r"|(?i:\bbotkontrol|\brobots\.txt afviser (?!robotten)|\bscriptskal|\b(?:JavaScript|script)-skal|\bafvis\w+ automatiske opslag\b|\bsidens (?:rå )?(?:HTML|statiske tekst)\b|\brå (?:side|oversigtsside|html)|\b(?:af|med|via) (?:java)?script\b|\b[Dd]e (?:åbnede|gennemsete|læste) sider\b|\bwebsøgning(?:en)? (?:gav|viste|fandt|var ikke mulig)|\b(?:set|set direkte|fundet|kendt|læst|bekræftet|gengivet|vurderet) (?:i|via|ud fra)(?: en| et| flere| tidligere)? (?:websøgning|søge(?:uddrag|resultat|opsummering))|\b(?:ifølge|kun)(?: et| en| flere| tidligere)? søge(?:uddrag|resultat|opsummering)|\(søge(?:uddrag|opsummering)|\bset i en søgning\b|\b(?:nyeste|seneste?) set\b(?! i)|\bmanifestation(?:en)?\b[^.;]* set\b|\bværks-ELI)"
    r"|\bKun metadata(?:\.| registreres\b)|; kun metadata\.|\b[Aa]dressen er (?:derfor )?ikke udfyldt\b|\bHjemmesidens adresse er ikke bekræftet"
    r"|(?i:\bbelagt (?:med (?:et citat|kilde)|(?:af|hos|på) [\w-]+\.(?:dk|eu)\b)|\b(?:adgang\w*|adresse\w*|\w*form|\w*format\w*|\w*frekvens\w*|\w*takt\w*|\w*typer|\w*karakter|\w*praksis|domstolsprøvelse|endelighed\w*|hjemlen|klagevej\w*|\w*ministeriet|navne\w*|oplysning\w*|påstand\w*|ressort\w*|retsvirkning|startår|tilsyn|url|vilkår|årsagen)(?: (?:på|for|er|kun|ikke|entydigt|nu)\b)+ belagt\b(?! med)|, er (?:(?:ikke|kun|entydigt) )*belagt\b(?! med)|\bindlært viden\b|\befter faglig viden\b|\ber faglig viden(?=[.,;)]| og ikke\b| \(|\Z)|\bpå faglig viden og ikke\b|(?:[(;] ?|– )faglig viden\b|, faglig viden\)|\Afaglig viden\Z|\bsprogmodels viden\b|\bden tidligere (?:antagelse|angivelse|url)\b|\btidligere registreret version\b|\btidligere fundne kilder\b|\bÆldre forbehold\b)"
    r"|(?i:\bregisteret har bevidst\b|\bregisterets regel\b|\btype i typelisten\b|\bTypen '[^']+' er (?:valgt|en tilnærmelse|nu understøttet)\b|\bMedtaget for at\b|\bsærskilt \w+-domæne\b|\b(?:udeladt|forkortet) af pladshensyn\b|\bdannes maskinelt\b|\boprettet som (?:kilde|dokumentkilde)\b|\bstrider mod reglen og skal fjernes\b)"
    r"|\b[Dd]en ene gennemgang\b|\baf gennemgangene\b|\bMetodebegrænsning\b|\bto gennemgange\b"
    r"|(?i:\bsøg på \w+\.dk\b|\bSe efter dem på\b|\ber en dataopgave\.\Z|\bslå (?:\w+ )*op igen\b|\bet menneske(?: kan (?:slå|åbne|læse)|, der åbner| læser)\b)"
    r"|(?i:\bbulk-høst|\bhøste[tr] (?:Retsinformation|Lovtidende|\d{4}-)|\bHentet her\b)")
def load() -> dict:
    with REGISTRY.open(encoding="utf-8") as fh:
        return yaml.safe_load(fh)


# ---------------------------------------------------------------- validation


def validate(reg: dict) -> list[str]:
    errors: list[str] = []
    err = errors.append

    for key in ("meta", "nodes", "edges", "huller"):
        if key not in reg:
            err(f"top-level key mangler: {key}")
    if errors:
        return errors

    ids: dict[str, dict] = {}
    for n in reg["nodes"]:
        nid = n.get("id", "<uden id>")
        if not ID_RE.match(str(nid)):
            err(f"{nid}: ugyldigt id (små bogstaver, cifre, bindestreger)")
        if nid in ids:
            err(f"{nid}: dublet-id")
        ids[nid] = n

    for nid, n in ids.items():
        for f in ("navn", "type", "ministerium", "status"):
            if f not in n:
                err(f"{nid}: felt mangler: {f}")
        if n.get("type") not in NODE_TYPES:
            err(f"{nid}: ukendt type {n.get('type')!r}")
        if n.get("status") not in STATUS:
            err(f"{nid}: ukendt status {n.get('status')!r}")
        parent = n.get("ministerium")
        if parent not in (None, "ingen") and parent not in ids:
            err(f"{nid}: ministerium {parent!r} findes ikke som node")
        elif parent in ids and ids[parent].get("type") != "ministerium":
            err(f"{nid}: ministerium {parent!r} er ikke af type ministerium")
        for f in CLAIM_FIELDS:
            claim = n.get(f)
            if not isinstance(claim, dict):
                err(f"{nid}.{f}: mangler eller er ikke et objekt")
                continue
            errors.extend(_check_claim(f"{nid}.{f}", claim))
        ident = n.get("identifikatorer")
        if not isinstance(ident, dict):
            ident = {}
        hele = True
        if "ikraft" in n:
            ikraft = n["ikraft"]
            if not isinstance(ikraft, dict):
                hele = False
                err(f"{nid}.ikraft: er ikke et objekt")
            else:
                errors.extend(_check_claim(f"{nid}.ikraft", ikraft))
                hele = hele and isinstance(ikraft.get("kilder") or [], list)
                if ikraft.get("sikkerhed") == "verificeret" and not ikraft.get("citat"):
                    err(f"{nid}.ikraft: verificeret uden citat")
        if "afloeses_af" in ident:
            kommende = ident["afloeses_af"]
            if not isinstance(kommende, dict):
                hele = False
                err(f"{nid}.identifikatorer.afloeses_af: er ikke et objekt")
            else:
                errors.extend(_check_claim(f"{nid}.identifikatorer.afloeses_af", kommende))
                hele = hele and isinstance(kommende.get("kilder") or [], list)
                if ("dag" in kommende) == ("grund" in kommende) or ("dag" in kommende) != ("citat" in kommende):
                    err(f"{nid}.identifikatorer.afloeses_af: skal have enten dag og citat eller grund")
        if hele:
            for sti in foraeldet({**n, "identifikatorer": ident}):
                err(f"{nid}.{'.'.join(sti)}: hører til et andet dokument end det, noden peger på")
        if reg["meta"].get("skema", "0001") == "0001" and ("ikraft" in n or "afloeses_af" in ident):
            err(f"{nid}: meta.skema skal være '0002', når en node har ikraft eller identifikatorer.afloeses_af")
        url = n.get("url", {}).get("vaerdi")
        if url is not None and url not in NO_URL and not URL_RE.match(str(url)):
            err(f"{nid}.url: hverken URL eller {sorted(NO_URL)}: {url!r}")
        for a in n.get("adgang", {}).get("vaerdier", []) or []:
            if a not in ACCESS:
                err(f"{nid}.adgang: ukendt værdi {a!r}")
        for d in n.get("dokumenttyper", {}).get("liste", []) or []:
            if d.get("bindende") not in BINDING:
                err(f"{nid}.dokumenttyper: ukendt bindende-værdi {d.get('bindende')!r}")
        for p in n.get("tidligere_navne", []) or []:
            if "navn" not in p:
                err(f"{nid}.tidligere_navne: post uden navn")
            if p.get("efterfoelger") and p["efterfoelger"] not in ids:
                err(f"{nid}.tidligere_navne: efterfølger {p['efterfoelger']!r} findes ikke")
            errors.extend(_check_claim(f"{nid}.tidligere_navne[{p.get('navn')}]", p))
        ing = n.get("ingest")
        if ing is not None:
            for f in ("vaerdi", "besvaer"):
                if not isinstance(ing.get(f), int) or not 1 <= ing[f] <= 5:
                    err(f"{nid}.ingest.{f}: skal være heltal 1-5")

    errors.extend(regelfejl(reg["nodes"]))

    seen_edges = set()
    for e in reg["edges"]:
        key = (e.get("from"), e.get("type"), e.get("to"))
        label = "|".join(map(str, key))
        if e.get("type") not in EDGE_TYPES:
            err(f"kant {label}: ukendt kanttype")
        for end in ("from", "to"):
            if e.get(end) not in ids:
                err(f"kant {label}: {end}-node findes ikke")
        if key in seen_edges:
            err(f"kant {label}: dublet")
        seen_edges.add(key)
        if not e.get("domaener"):
            err(f"kant {label}: ingen domaener")
        errors.extend(_check_claim(f"kant {label}", e))

    for i, h in enumerate(reg["huller"]):
        for nid in h.get("noder", []) or []:
            if nid not in ids:
                err(f"huller[{i}]: node {nid!r} findes ikke")

    poster = [*ids.items(), *(("kant " + "|".join(str(e.get(k)) for k in ("from", "type", "to")), e) for e in reg["edges"]),
              *((f"hul {h.get('emne')!r}", h) for h in reg["huller"])]
    for hvor, post in poster:
        errors.extend(_check_proveniens(hvor, post.get("proveniens", [])))
    for hvor, post in [*poster, *((k, reg.get(k, [])) for k in ("regering", "ressortomlaegninger", "uafklarede_konflikter"))]:
        errors.extend(arbejdsnoter(hvor, post))
    return errors


def regel_for(node: dict, felt: str) -> str | None:
    """Reglen, der giver nodens felt sin værdi. En EU-dom har ECLI og ikke ELI, så adgangsreglen gælder den ikke."""
    if felt == "adgang" and str(node.get("id")).startswith("eu-dom-"):
        return None
    adresse = str((node.get("url") or {}).get("vaerdi"))
    return next((regler.get(felt) for typer, start, regler in REGLER if node.get("type") in typer and re.match(start, adresse)), None)


def regelfejl(nodes: list[dict]) -> list[str]:
    """Én fejl for hvert felt, en regel giver værdien, og som har en anden værdi uden at være læst på en kilde eller stå som undtagelse, og for hver undtagelse, feltet ikke længere passer til."""
    out, tekster = [], defaultdict(lambda: defaultdict(list))
    for n in nodes:
        for felt in CLAIM_FIELDS:
            c, hvor = n.get(felt), f"{n.get('id')}.{felt}"
            if not isinstance(c, dict):
                continue
            regel, sat = regel_for(n, felt), c.get("regel")
            if sat:
                tekster[sat][json.dumps({k: v for k, v in c.items() if k not in ("kilder", "sikkerhed")}, sort_keys=True)].append(hvor)
            if n.get("id") in REGEL_IKKE_SAT and c.get("sikkerhed") == "ukendt":
                continue
            adgang, brud = set(c.get("vaerdier") or []), None
            if sat and sat != regel:
                brud = f"reglen {sat!r} gælder ikke for nodens type, felt og adresse"
            elif regel and not sat and not c.get("kilder"):
                brud = f"reglen {regel!r} gælder, men feltet har hverken reglen eller en egen kilde"
            ventet, grund = REGEL_UNDTAGELSER.get(hvor, (None, None))
            if grund:
                brud = None if brud and sat == ventet else f"undtagelsen passer ikke længere på feltet; ret eller slet den ({grund})"
            if brud:
                out.append(f"{hvor}: {brud}")
            elif (sat or regel) and felt == "adgang" and not (adgang == REGEL_ADGANG if sat or grund else adgang <= ACCESS - {"betalingsmur", "ukendt", "ikke-relevant"}):
                out.append(f"{hvor}: værdien {sorted(adgang)} strider mod reglen {sat or regel!r}")
    for regel, udgaver in tekster.items():
        flest = max(udgaver.values(), key=len)
        out += [f"{hvor}: afviger fra den tekst, reglen {regel!r} giver de øvrige noder" for steder in udgaver.values() if steder is not flest for hvor in steder]
    return out


def arbejdsnoter(where: str, post) -> list[str]:
    """Én fejl for hver tekst til læseren med et sagsnummer, en filsti, et værktøj, en model, en kørsel, et grafbegreb eller flere noter sat sammen med '|'."""
    if isinstance(post, dict):
        return [x for k, v in post.items() if k not in IKKE_LAESERTEKST for x in arbejdsnoter(f"{where}.{k}", v)]
    if isinstance(post, list):
        return [x for i, v in enumerate(post) for x in arbejdsnoter(f"{where}[{i}]", v)]
    m = ARBEJDSNOTE.search(post) if isinstance(post, str) and not URL_RE.match(post) else None
    return [f"{where}: arbejdsnote i teksten til læseren: {m.group(0).strip()[-60:]!r}"] if m else []


def _check_proveniens(where: str, proveniens) -> list[str]:
    if not isinstance(proveniens, list):
        return [f"{where}: proveniens skal være en liste"]
    return [f"{where}: proveniens skal have fil (en sti i raw/) og kan have felter (liste) og tekst, fik {p!r}" for p in proveniens
            if not (isinstance(p, dict) and p.keys() <= PROVENIENS[0].felter.keys() and str(p.get("fil")).startswith("raw/") and ".." not in str(p.get("fil"))
                    and isinstance(p.get("felter", []), list) and isinstance(p.get("tekst", ""), str))]


def _check_claim(where: str, claim: dict) -> list[str]:
    out = []
    s = claim.get("sikkerhed")
    if s not in CERTAINTY:
        out.append(f"{where}: sikkerhed skal være en af {sorted(CERTAINTY)}, fik {s!r}")
    kilder = claim.get("kilder")
    if not isinstance(kilder, list):
        out.append(f"{where}: kilder skal være en liste")
        return out
    for k in kilder:
        if not URL_RE.match(str(k)):
            out.append(f"{where}: kilde er ikke en URL: {k!r}")
    if s == "verificeret" and not kilder:
        out.append(f"{where}: verificeret uden kilde")
    return out


# ---------------------------------------------------------------- katalog (bulk-lag)

CAT_TYPES = {
    "lov", "ændringslov", "lovbekendtgørelse", "bekendtgørelse", "ændringsbekendtgørelse", "ikrafttrædelsesbekendtgørelse",
    "bekendtgørelse-international", "anordning", "ændringsanordning", "ikrafttrædelsesanordning", "bekendtgørelse-af-anordning", "åbent-brev",
}
CAT_ID = re.compile(r"^((lta|ltb|ltc|mt|retsinfo|fob)-\d{4}-\d+|ft-\d{5}[0-9A-Z]{7})$")
CAT_TYPE = re.compile(r"^[a-zæøå0-9]+(?:-[a-zæøå0-9]+)*$")
CAT_SAMLINGER = {"ltb": "Lovtidende B", "ltc": "Lovtidende C", "mt": "Ministerialtidende",
                 "retsinfo": "Retsinformation (administrative forskrifter og afgørelser)", "fob": "Folketingets Ombudsmand",
                 "ft": "Folketingstidende (lovforslag, betænkninger, beslutningsforslag)"}
EU_ID = re.compile(r"^eu-(dir|reg|dec)-\d{4}-\d+$")
CELEX = re.compile(r"^3\d{4}[LRD]\d{4,}$")
HUL_UDEN_GAELDENDE = "Retsakter, der står som aktive i registeret, men ikke som gældende i registerets dokumentfortegnelse"


def load_katalog() -> dict | None:
    f = KATALOG_DIR / "retsinformation_lta.jsonl"
    if not f.exists():
        return None
    rd = lambda p: [json.loads(l) for l in p.open(encoding="utf-8")] if p.exists() else []
    docs = [d for p in sorted(KATALOG_DIR.glob("retsinformation_*.jsonl")) for d in rd(p)]
    return {"docs": docs, "edges": rd(KATALOG_DIR / "kanter.jsonl"), "eu": rd(KATALOG_DIR / "eu_index.jsonl"), "tekst": rd(KATALOG_DIR / "tekst.jsonl")}


def ophaevesfejl(d: dict, docs: dict) -> str | None:
    """Hvad der er galt med status.ophaeves på et dokument, Retsinformation har markeret som historisk, men som er i kraft, til en forskrifts ophævelse virker; None, når intet er."""
    o, status = d["status"]["ophaeves"], d["status"]
    if not isinstance(o, dict):
        return "skal være et objekt"
    gaelder = lambda i: isinstance(i, str) and (docs.get(i, {}).get("status") or {}).get("vaerdi") == "gældende"
    dag = lambda x: isinstance(x, str) and re.fullmatch(r"\d{4}-\d\d-\d\d", x)
    foelger = docs[o["foelger"]]["status"].get("ophaeves") or {} if gaelder(o.get("foelger")) else {}
    proever = (
        (status.get("vaerdi") == "gældende", "står på et dokument, der ikke er gældende"),
        (dag(o.get("dag")) and o["dag"] > (status.get("pr") or "9"), "skal have en dag efter statusdatoen"),
        (o.get("vaerdi") != d.get("id") and gaelder(o.get("vaerdi")), "skal pege på et gældende dokument"),
        ("sat_i_kraft_ved" not in o or gaelder(o["sat_i_kraft_ved"]), "skal være sat i kraft ved et gældende dokument"),
        (dag(o.get("historisk_markeret")) and o["historisk_markeret"] == (d.get("datoer") or {}).get("historisk_markeret"), "skal have samme historisk_markeret som datoer"),
        (isinstance(o.get("kilder"), list) and o["kilder"] and all(URL_RE.match(str(k)) for k in o["kilder"]), "skal have kilder"),
        ({"ophaevelsesbestemmelse": o.get("sikkerhed") in ("verificeret", "sandsynlig") and bool(o.get("ophaevelse")) and "foelger" not in o,
          "aendret-forskrift": o.get("sikkerhed") == "sandsynlig" and all(foelger.get(k) == o.get(k) for k in ("vaerdi", "dag"))}.get(o.get("metode")),
         "skal have ophævelsens ordlyd eller være sandsynlig og følge den forskrift, dokumentet ændrer"),
    )
    return next((tekst for ok, tekst in proever if not ok), None)


def validate_katalog(reg: dict, kat: dict) -> list[str]:
    errors: list[str] = []
    err = errors.append
    reg_ids = {n["id"] for n in reg["nodes"]}
    katalog_id = {n["id"]: n.get("katalog_id") for n in reg["nodes"]}
    mins = {n["id"] for n in reg["nodes"] if n["type"] == "ministerium"}
    docs = {}
    for d in kat["docs"]:
        i = d.get("id")
        if not CAT_ID.match(str(i)):
            err(f"katalog {i}: ugyldigt id")
        if i in docs:
            err(f"katalog {i}: dublet")
        docs[i] = d
    kendte = {i for h in reg.get("huller", []) if h.get("emne") == HUL_UDEN_GAELDENDE for i in h.get("noder") or []}
    for n in reg["nodes"]:
        dok = docs.get(n.get("katalog_id"))
        if n.get("status") == "aktiv" and dok and (dok.get("status") or {}).get("vaerdi") != "gældende" and n["id"] not in kendte:
            err(f"{n['id']}: aktiv, men katalog_id {n['katalog_id']!r} er ikke gældende i kataloget; peg på den gældende udgave, ret status, eller før noden under hullet {HUL_UDEN_GAELDENDE!r}")
    for i, d in docs.items():
        if d.get("type") not in CAT_TYPES and (str(i).startswith("lta-") or not CAT_TYPE.match(str(d.get("type")))):
            err(f"katalog {i}: ukendt type {d.get('type')!r}")
        kilder = d.get("kilder")
        if not isinstance(kilder, list) or any(not URL_RE.match(str(k)) for k in kilder):
            err(f"katalog {i}: kilder skal være en liste af URL'er")
            kilder = []
        if (d.get("status") or {}).get("vaerdi") not in ("gældende", "historisk"):
            err(f"katalog {i}: ukendt status")
        if "ophaeves" in (d.get("status") or {}) and (fejl := ophaevesfejl(d, docs)):
            err(f"katalog {i}: status.ophaeves {fejl}")
        for f in ("status", "identifikatorer", "udstedt_af", "ministerium"):
            c = d.get(f)
            if c is None:
                continue
            if c.get("sikkerhed") not in CERTAINTY:
                err(f"katalog {i}.{f}: ugyldig sikkerhed {c.get('sikkerhed')!r}")
            if c.get("sikkerhed") == "verificeret" and not kilder:
                err(f"katalog {i}.{f}: verificeret uden kilde")
        m = (d.get("ministerium") or {}).get("vaerdi")
        if m is not None and m not in mins and m not in ("ingen", "ukendt"):
            err(f"katalog {i}: ministerium {m!r} findes ikke")
        for r in d.get("registry_ids") or []:
            if r not in reg_ids:
                err(f"katalog {i}: registry_id {r!r} findes ikke")
            elif katalog_id[r] != i:
                err(f"katalog {i}: registry_ids nævner {r}, hvis katalog_id er {katalog_id[r]!r}; dan kataloget igen")
        if (af := d.get("afloeser")) is not None:
            tekst, ophaevelse = (" ".join(str(af.get(k) or "").split()) for k in ("paragraf_tekst", "ophaevelse"))
            if (af.get("vaerdi") not in docs or af.get("sikkerhed") != "verificeret" or not af.get("kilder") or any(not URL_RE.match(str(k)) for k in af["kilder"])
                    or not ophaevelse or ophaevelse not in tekst or "ophæves" not in tekst or f"nr. {str(i).split('-')[-1]} " not in ophaevelse
                    or not isinstance(af.get("bevarer_regler"), (str, type(None)))):
                err(f"katalog {i}: ugyldigt afloeser-felt (afløser i kataloget, verificeret, kilde og ordret ophævelse af nr. og dato i paragraffen)")
        for t in [d.get("gaeldende_version"), d.get("lov"), d.get("afloeser_fra"), d.get("titelfodnote_affattet_ved")] + list(d.get("aendrer") or []):
            if t and t not in docs:
                err(f"katalog {i}: henvisning til ukendt dokument {t!r}")
        kun = d.get("kun_ophaever", [])
        if not isinstance(kun, list) or any(m not in (d.get("aendrer") or []) for m in kun):
            err(f"katalog {i}: kun_ophaever skal være en liste af dokumenter i aendrer")
        grundlag = d.get("aendrer_grundlag") or []
        if not isinstance(grundlag, list) or any(not isinstance(g, dict) for g in grundlag):
            err(f"katalog {i}: aendrer_grundlag skal være en liste af objekter")
            grundlag = []
        for g in grundlag:
            if g.get("til") not in (d.get("aendrer") or []) or not g.get("metode") or not g.get("kilder"):
                err(f"katalog {i}: aendrer_grundlag skal nævne et dokument i aendrer og have metode og kilder")
            errors.extend(_check_claim(f"katalog {i}.aendrer_grundlag", g))
        for r in d.get("foraeldede_kanter") or []:
            if not (r.get("from") in reg_ids and r.get("type") in ("klageinstans", "tilsyn", "domstolsproevelse") and r.get("aendret_ved") and all(a in docs for a in r["aendret_ved"])
                    and r.get("ny_instans", r.get("from")) in reg_ids):
                err(f"katalog {i}: foraeldede_kanter skal have en instans i registry'et, en af typerne klageinstans, tilsyn og domstolsproevelse, ændringsforskrifter i kataloget og, når den står der, en ny instans i registry'et")
    for n, i in katalog_id.items():
        if i is not None and i not in docs:
            err(f"{n}: katalog_id {i!r} findes ikke i kataloget")
        elif i is not None and n not in (docs[i].get("registry_ids") or []):
            err(f"{n}: katalog_id er {i!r}, men dokumentets registry_ids nævner ikke noden; dan kataloget igen")
    eus = set()
    for e in kat["eu"]:
        if not EU_ID.match(str(e.get("id"))):
            err(f"eu_index {e.get('id')}: ugyldigt id")
        if not CELEX.match(str((e.get("identifikatorer") or {}).get("celex"))):
            err(f"eu_index {e.get('id')}: ugyldigt CELEX")
        errors.extend(arbejdsnoter(f"eu_index {e.get('id')}", e.get("identifikatorer")))
        eus.add(e.get("id"))
    known = reg_ids | set(docs) | eus
    seen = set()
    for e in kat["edges"]:
        key = (e.get("from"), e.get("type"), e.get("to"))
        label = "|".join(map(str, key))
        if e.get("type") not in EDGE_TYPES:
            err(f"katalog-kant {label}: ukendt kanttype")
        if e.get("type") == "ressortansvar" and e.get("metode") == "retsinformation-eksport" and e.get("sikkerhed") != "verificeret":
            err(f"katalog-kant {label}: et ressort oplyst af Retsinformation skal være verificeret; brug den metode, ministeriet er fundet med")
        for end in ("from", "to"):
            if e.get(end) not in known:
                err(f"katalog-kant {label}: {end}-node findes ikke")
        if key in seen:
            err(f"katalog-kant {label}: dublet")
        seen.add(key)
        errors.extend(_check_claim(f"katalog-kant {label}", e))
        if "from_bestemmelse" in e and not (e["from_bestemmelse"] and all(str(b).startswith("§") for b in e["from_bestemmelse"])):
            err(f"katalog-kant {label}: from_bestemmelse skal være en ikke-tom liste af bestemmelser")
        if "to_bestemmelse" in e and not (e["to_bestemmelse"] and all(str(b).startswith("§") for b in e["to_bestemmelse"])):
            err(f"katalog-kant {label}: to_bestemmelse skal være en ikke-tom liste af bestemmelser")
        for a in e.get("afgoerelse_af") or []:
            if a not in reg_ids:
                err(f"katalog-kant {label}: afgoerelse_af {a!r} findes ikke")
        if "senere_aendret_ved" in e and not (isinstance(e["senere_aendret_ved"], list) and e["senere_aendret_ved"] and all(isinstance(a, str) and a in docs for a in e["senere_aendret_ved"])):
            err(f"katalog-kant {label}: senere_aendret_ved skal være en ikke-tom liste af dokumenter i kataloget")
        if "omdoebt_ved" in e and not (isinstance(e["omdoebt_ved"], list) and e["omdoebt_ved"] and all(isinstance(a, str) and a in docs for a in e["omdoebt_ved"])
                                       and e.get("metode") == "bestemmelse" and set(e["omdoebt_ved"]) <= set(e.get("senere_aendret_ved") or [])):
            err(f"katalog-kant {label}: omdoebt_ved skal være en ikke-tom liste af dokumenter i kataloget, der også står i senere_aendret_ved, på en bestemmelse-kant")
        if "affattet_ved" in e and not (isinstance(e["affattet_ved"], str) and e["affattet_ved"] in docs and (
                e["affattet_ved"] in (e.get("senere_aendret_ved") or []) if e.get("metode") == "bestemmelse"
                else e.get("type") in ("hjemmel_for", "implementerer_EU") and e["affattet_ved"] != e.get("to" if e["type"] == "hjemmel_for" else "from"))):
            err(f"katalog-kant {label}: affattet_ved skal være et andet dokument i kataloget på en hjemmel_for- eller implementerer_EU-kant, eller på en bestemmelse-kant et dokument i senere_aendret_ved")
        if "gyldig_fra" in e and not (e.get("type") == "hjemmel_for" and re.fullmatch(r"\d{4}-\d\d-\d\d", str(e["gyldig_fra"])) and (pr := (docs.get(e.get("from"), {}).get("status") or {}).get("pr")) and e["gyldig_fra"] > pr):
            err(f"katalog-kant {label}: gyldig_fra skal være en dag efter statusdatoen på en hjemmel_for-kant")
        if "dokumentstatus" in e and e["dokumentstatus"] != "historisk":
            err(f"katalog-kant {label}: dokumentstatus skal være 'historisk', fik {e['dokumentstatus']!r}")
        elif e.get("to") in docs and ("dokumentstatus" in e) != (e.get("metode") == "bestemmelse" and (docs[e["to"]].get("status") or {}).get("vaerdi") != "gældende"):
            err(f"katalog-kant {label}: dokumentstatus skal stå på netop de bestemmelse-kanter, hvis dokument ikke er gældende")
        if e.get("citeret_version") and e["citeret_version"] not in docs:
            err(f"katalog-kant {label}: citeret_version {e['citeret_version']!r} findes ikke")
    for t in kat["tekst"]:
        if t.get("id") not in docs:
            err(f"tekst {t.get('id')}: dokumentet findes ikke i kataloget")
        if not (ROOT.parent / str(t.get("xml"))).is_file():
            err(f"tekst {t.get('id')}: XML-filen {t.get('xml')!r} findes ikke")
    return errors[:200] + ([f"... {len(errors) - 200} flere"] if len(errors) > 200 else [])


def gen_katalog(reg: dict, kat: dict) -> str:
    docs = [d for d in kat["docs"] if d["id"].startswith("lta-")]
    andre = [d for d in kat["docs"] if not d["id"].startswith("lta-")]
    C = lambda it: sorted(defaultdict_count(it).items(), key=lambda x: (-x[1], str(x[0])))
    reg_names = {n["id"]: n["navn"] for n in reg["nodes"]}
    gd = [d for d in docs if d["status"]["vaerdi"] == "gældende"]
    lines = [
        "# Katalog: Retsinformations dokumenter",
        "",
        "> Genereret af `scripts/build.py` fra `katalog/*.jsonl`. Redigér ikke i hånden.",
        "",
        f"- Lovtidende A: **{len(docs)}** dokumenter (gældende: {len(gd)}, historiske: {len(docs) - len(gd)}); tabellerne herunder gælder Lovtidende A, hvor andet ikke står",
        f"- Øvrige samlinger: **{len(andre)}** dokumenter (cirkulærer, vejledninger, afgørelser m.m., se nederst)",
        f"- Seneste udstedelsesdato i datasættet: {max(d['datoer'].get('udstedt') or '' for d in docs)}",
        f"- Status høstet: {min(d['status']['pr'] or '9' for d in docs)} – {max(d['status']['pr'] or '' for d in docs)}",
        (f"- I kraft, men historiske hos Retsinformation: **{sum('ophaeves' in d['status'] for d in kat['docs'])}** dokumenter, som en gældende forskrift ophæver fra en dag efter statusdatoen (`status.ophaeves`: dagen, den ophævende "
        "forskrift og dens ordlyd); de tæller som gældende her"),
        f"- Kanter: {len(kat['edges'])} · EU-retsakter refereret: {len(kat['eu'])} · koblet til registry-noder: {sum(len(d.get('registry_ids') or []) for d in kat['docs'])}",
        "",
        "## Dokumenttyper",
        "",
        "| Type | Gældende | Historisk |",
        "|------|---------:|----------:|",
    ]
    tg = defaultdict_count(d["type"] for d in gd)
    th = defaultdict_count(d["type"] for d in docs if d["status"]["vaerdi"] != "gældende")
    for t in sorted(set(tg) | set(th), key=lambda t: -(tg.get(t, 0) + th.get(t, 0))):
        lines.append(f"| {t} | {tg.get(t, 0)} | {th.get(t, 0)} |")
    lines += ["", "## Gældende dokumenter pr. nuværende ressortministerium (Retsinformations ressortfelt eller klassifikation)", "",
              "| Ministerium | Antal | heraf sandsynlig | heraf ukendt |", "|---|---:|---:|---:|"]
    by = defaultdict(lambda: [0, 0, 0])
    for d in gd:
        m = d.get("ministerium") or {"vaerdi": "ikke klassificeret", "sikkerhed": "ukendt"}
        b = by[m["vaerdi"]]
        b[0] += 1
        b[1 if m["sikkerhed"] == "sandsynlig" else 2] += 1
    for m, (n, s, u) in sorted(by.items(), key=lambda x: -x[1][0]):
        lines.append(f"| {md_cell(reg_names.get(m, m))} (`{m}`) | {n} | {s} | {u} |")
    lines += ["", "## Gældende dokumenter pr. retsområde", "", "| Retsområde | Antal |", "|---|---:|"]
    lines += [f"| {k} | {v} |" for k, v in C(d.get("retsomraade", "ikke klassificeret") for d in gd)]
    lines += ["", "## Udstedende ministerium (historisk navn, alle dokumenter, top 40)", "", "| Udsteder | Antal |", "|---|---:|"]
    lines += [f"| {md_cell(k)} | {v} |" for k, v in C(d["udstedt_af"]["vaerdi"] for d in docs)[:40]]
    lines += ["", "## Kanter", "", "| Kanttype | verificeret | sandsynlig | ukendt |", "|---|---:|---:|---:|"]
    ec = defaultdict(lambda: defaultdict(int))
    for e in kat["edges"]:
        ec[e["type"]][e["sikkerhed"]] += 1
    for t, c in sorted(ec.items()):
        lines.append(f"| {t} | {c['verificeret']} | {c['sandsynlig']} | {c['ukendt']} |")
    laest = [e for e in kat["edges"] if e.get("metode") == "bestemmelse"]
    ny_saetning = sum("affattet_ved" in e for e in laest)
    lines += ["", (f"Klageinstans-, tilsyns- og domstolsprøvelseskanter fra dokumentets egne bestemmelser, hvor dokumentet siden er ændret (`senere_aendret_ved`): "
                   f"{sum('senere_aendret_ved' in e for e in laest)} af {len(laest)}. "
                   f"{sum('omdoebt_ved' in e for e in kat['edges'])} af dem følger et gennemgående navneskift i en senere ændringsforskrift, der er trådt i kraft (`omdoebt_ved`: kanten går fra den nye instans; "
                   f"beskrivelsen er stadig den oprindelige sætning). {sum('affattet_ved' in e for e in kat['edges']) - ny_saetning} `hjemmel_for`- og `implementerer_EU`-kanter står på en forskrift, hvis indledning eller "
                   "titelfodnote en senere ændringsforskrift har affattet på ny eller ændret en del af (`affattet_ved`: bestemmelser og EU-retsakter er læst af den nye tekst); "
                   f"{sum('titelfodnote_affattet_ved' in d for d in docs)} dokumenter, hvis titelfodnote en ændringsforskrift har affattet på ny, ændret en del af eller ophævet, har ændringsforskriften i feltet `titelfodnote_affattet_ved`, også når der ikke er nogen kant. "
                   f"{sum(len(d.get('foraeldede_kanter') or []) for d in docs)} kanter fra dokumentets egne bestemmelser i {sum('foraeldede_kanter' in d for d in docs)} dokumenter er fjernet efter listen over forældede kanter "
                   "(`raw/populate/2026-12-17-foraeldede-kanter.tsv`, ført i hånden): en senere ændringsforskrift har ophævet bestemmelsen eller lagt rollen hos en anden instans. Dokumentet har dem i feltet `foraeldede_kanter` "
                   "(`from`, `type`, `aendret_ved` og `ny_instans`, når rollen ligger hos en anden instans). "
                   f"{ny_saetning} af de nye instanser har fået kanten med ændringsforskriftens sætning som beskrivelse og ændringsforskriften som kilde (`affattet_ved` på en kant med metode `bestemmelse`); "
                   "de øvrige havde kanten i forvejen eller mangler den, fordi ændringsforskriften ikke er i tekstlaget.")]
    koblet = {e["from"] if e["type"] == "henviser_til" else e["to"] for e in kat["edges"]
              if e.get("metode") == "retsinformation-eksport" and e["type"] in ("hjemmel_for", "henviser_til")}
    lines += ["", "## Øvrige samlinger", "",
              ("Dokumenter uden for Lovtidende A, direkte fra Retsinformations søgeeksport (kun metadata). Koblet til lovgivning: dokumentet har mindst én kant fra "
               "eksportens hjemmelsfelt, `hjemmel_for` fra loven til forskrifter og vejledninger og `henviser_til` fra afgørelser, udtalelser og domme til loven. "
               "I Folketingstidende har alle dokumenter om samme lovforslag samme nøgle i feltet `lovforslag`, og den vedtagne tekst har feltet `lov`: den lov, "
               "den blev til (samme titel, underskrevet højst 60 dage efter vedtagelsen); lovforslagets dokumenter har så en `henviser_til`-kant til loven (sandsynlig). "
               "Ministerium er Retsinformations ressortfelt, når det med sikkerhed er aktuelt, og ellers arvet fra den lovgivning, dokumentet vedrører (sandsynlig)."), "",
              "| Samling | Fil | Dokumenter | Gældende | heraf koblet til lovgivning | med ministerium | heraf sandsynlig | med retsområde |", "|---|---|---:|---:|---:|---:|---:|---:|"]
    for s, navn in CAT_SAMLINGER.items():
        ds = [d for d in andre if d["id"].startswith(s + "-")]
        g = [d for d in ds if d["status"]["vaerdi"] == "gældende"]
        mins = [d["ministerium"]["sikkerhed"] for d in g if d.get("ministerium")]
        lines.append(f"| {navn} | `retsinformation_{s}.jsonl` | {len(ds)} | {len(g)} | {sum(d['id'] in koblet for d in g)} | {len(mins)} | {mins.count('sandsynlig')} "
                     f"| {sum(bool(d.get('retsomraade')) for d in g)} |")
    ag = defaultdict_count(d["type"] for d in andre if d["status"]["vaerdi"] == "gældende")
    ah = defaultdict_count(d["type"] for d in andre if d["status"]["vaerdi"] != "gældende")
    ak = defaultdict_count(d["type"] for d in andre if d["status"]["vaerdi"] == "gældende" and d["id"] in koblet)
    typer = sorted(set(ag) | set(ah), key=lambda t: (-(ag.get(t, 0) + ah.get(t, 0)), t))
    lines += ["", f"### Dokumenttyper i de øvrige samlinger (top 30 af {len(typer)})", "", "| Type | Gældende | Historisk | Gældende koblet til lovgivning |", "|------|---------:|----------:|---------:|"]
    lines += [f"| {t} | {ag.get(t, 0)} | {ah.get(t, 0)} | {ak.get(t, 0)} |" for t in typer[:30]]
    med = {t["id"]: t for t in kat["tekst"]}
    lines += ["", "## Tekst", "",
              ("Retsinformations XML er hentet for et udsnit af kataloget med `pipeline/corpus/tekst.py`: de dokumenter, registry'ets noder peger på, gældende "
               "dokumenter i de otte domæner og, fra 2026-11-21, afløserkandidaternes lovtekster (de hovedlove, der kan have afløst en historisk lov), de fleste "
               "ophævede. `tekst.jsonl` har én linje pr. hentet dokument med stien til XML-filen (`intermediate/corpus/xml/`), hentedato, omfang, "
               "præambel, fodnoter, underskriftssted og de EU-retsakter, Retsinformation fører på dokumentet. For en del ældre dokumenter har XML-filen kun metadata og "
               "ingen tekst (`n_tegn` er 0). Alle andre dokumenter har kun metadata. "
               f"{sum('dokumentstatus' in e for e in laest)} af de {len(laest)} klageinstans-, tilsyns- og domstolsprøvelseskanter fra dokumentets egne bestemmelser (metode `bestemmelse`) "
               "står på dokumenter, der ikke er gældende, og er mærket med dokumentets status (`dokumentstatus`): de gengiver loven, som den var."), "",
              "| Samling | XML hentet | heraf med tekst | heraf gældende med tekst | Tegn (mio.) | med præambel | med EU-retsakt |", "|---|---:|---:|---:|---:|---:|---:|"]
    for s, navn in {"lta": "Lovtidende A", **CAT_SAMLINGER}.items():
        ts = [(d, med[d["id"]]) for d in kat["docs"] if d["id"].startswith(s + "-") and d["id"] in med]
        if ts:
            lines.append(f"| {navn} | {len(ts)} | {sum(t['n_tegn'] > 0 for _, t in ts)} | {sum(d['status']['vaerdi'] == 'gældende' and t['n_tegn'] > 0 for d, t in ts)} "
                         f"| {sum(t['n_tegn'] for _, t in ts) / 1e6:.1f} "
                         f"| {sum('praeambel' in t for _, t in ts)} | {sum('eu' in t for _, t in ts)} |")
    lines += ["", "## Mest refererede EU-retsakter (top 30)", "", "| Id | CELEX | Dokumenter | heraf gældende | Gennemførelses-kanter | I registry |", "|---|---|---:|---:|---:|---|"]
    for e in kat["eu"][:30]:
        lines.append(f"| `{e['id']}` | {e['identifikatorer']['celex']} | {e['n_dok']} | {e['n_gaeldende']} | {e['n_implementerer']} | {'ja' if e.get('registry_id') else ''} |")
    lines.append("")
    return "\n".join(lines)


def defaultdict_count(it) -> dict:
    c: dict = defaultdict(int)
    for x in it:
        c[x] += 1
    return dict(c)


# ---------------------------------------------------------------- mermaid


def mid(node_id: str) -> str:
    return node_id.replace("-", "_")


def mlabel(text: str) -> str:
    return text.replace('"', "#quot;").replace("<", "#lt;").replace(">", "#gt;")


CLASSDEFS = """    classDef ministerium fill:#1f3a5f,stroke:#0d1b2a,color:#fff
    classDef instans fill:#d7e3f4,stroke:#1f3a5f,color:#0d1b2a
    classDef klage fill:#f6dcc2,stroke:#8a4b08,color:#3b1f00
    classDef retsakt fill:#e6f2e6,stroke:#2e6b2e,color:#103010
    classDef eu fill:#fff3b0,stroke:#7a6a00,color:#333
    classDef kilde fill:#eee,stroke:#666,color:#222
    classDef nedlagt fill:#fff,stroke:#999,color:#999,stroke-dasharray:4 3"""


def node_class(n: dict) -> str:
    if n.get("status") in ("nedlagt", "omdøbt", "ophævet"):
        return "nedlagt"
    t = n["type"]
    if t == "ministerium":
        return "ministerium"
    if t in ("nævn", "klagenævn", "domstol", "ombudsmand"):
        return "klage"
    if t.startswith("eu-"):
        return "eu"
    if t in ("dokumentkilde", "standard", "branchevejledning", "praksissamling", "standardiseringsorgan", "privat-organisation"):
        return "kilde"
    if t in INSTANCE_TYPES:
        return "instans"
    return "retsakt"


def node_line(n: dict) -> str:
    name = n["navn"]
    if n.get("status") in ("nedlagt", "omdøbt", "ophævet"):
        name += f" ({n['status']})"
    return f'    {mid(n["id"])}["{mlabel(name)}"]:::{node_class(n)}'


def mermaid(nodes: list[dict], edges: list[dict], direction: str = "LR") -> str:
    lines = ["```mermaid", f"flowchart {direction}", CLASSDEFS]
    lines += [node_line(n) for n in nodes]
    for e in edges:
        arrow = "-.->" if e.get("sikkerhed") != "verificeret" else "-->"
        lines.append(f'    {mid(e["from"])} {arrow}|{e["type"]}| {mid(e["to"])}')
    lines.append("```")
    return "\n".join(lines)


def is_instance(n: dict) -> bool:
    return n["type"] in INSTANCE_TYPES and n["type"] != "ministerium"


def gen_diagrams(reg: dict) -> dict[Path, str]:
    nodes = {n["id"]: n for n in reg["nodes"]}
    edges = reg["edges"]
    ministries = sorted((n for n in nodes.values() if n["type"] == "ministerium"), key=lambda n: n["navn"])
    date = reg["meta"]["dato"]
    legend = (
        f"> Genereret af `scripts/build.py` fra `registry.yaml` (dato {date}). Redigér ikke i hånden.\n"
        "> Fuldt optrukne pile = `verificeret`; stiplede = `sandsynlig`/`ukendt`. "
        "Grå stiplede bokse = nedlagt/omdøbt/ophævet.\n"
    )
    out: dict[Path, str] = {}

    # Overview: ministry -> instance (ressortansvar), active ministries only.
    ov_edges = [
        e for e in edges
        if e["type"] == "ressortansvar"
        and nodes[e["from"]]["type"] == "ministerium"
        and is_instance(nodes[e["to"]])
    ]
    ov_ids = {e["from"] for e in ov_edges} | {e["to"] for e in ov_edges}
    ov_nodes = [n for n in ministries if n["id"] in ov_ids] + sorted(
        (nodes[i] for i in ov_ids if nodes[i]["type"] != "ministerium"), key=lambda n: n["navn"]
    )
    body = [
        "# Overblik: ministerium → instans",
        "",
        legend,
        mermaid(ov_nodes, ov_edges),
        "",
        "## Ministerområder",
        "",
    ]
    for m in ministries:
        body.append(f"- [{m['navn']}]({m['id']}.md)")
    out[DIAGRAM_DIR / "oversigt.md"] = "\n".join(body) + "\n"

    # One diagram per ministry: its instances, the acts it is responsible for,
    # what those instances issue, appeal/supervision edges touching them, and the
    # EU acts its acts implement.
    for m in ministries:
        area = {m["id"]}
        area |= {e["to"] for e in edges if e["from"] == m["id"] and e["type"] in ("ressortansvar", "delegation")}
        area |= {n["id"] for n in nodes.values() if n.get("ministerium") == m["id"]}
        core = set(area)
        sel = [
            e for e in edges
            if (e["from"] in core or e["to"] in core)
            and not (e["type"] == "ressortansvar" and nodes[e["from"]]["type"] == "ministerium" and e["from"] != m["id"])
        ]
        # Second hop only for hjemmel/implementering, so chains lov -> bek -> EU stay visible.
        hop = {e["to"] for e in sel if e["type"] in ("hjemmel_for", "udsteder")}
        sel += [
            e for e in edges
            if e["from"] in hop and e["type"] in ("implementerer_EU", "hjemmel_for") and e not in sel
        ]
        ids = {m["id"]} | {e["from"] for e in sel} | {e["to"] for e in sel}
        sel_nodes = sorted((nodes[i] for i in ids), key=lambda n: (n["id"] != m["id"], node_class(n), n["navn"]))
        body = [
            f"# {m['navn']}",
            "",
            legend,
            f"Noder: {len(sel_nodes)} · kanter: {len(sel)}",
            "",
            mermaid(sel_nodes, sel),
            "",
            "[← Overblik](oversigt.md)",
        ]
        out[DIAGRAM_DIR / f"{m['id']}.md"] = "\n".join(body) + "\n"
    return out


# ---------------------------------------------------------------- tables


def md_cell(text) -> str:
    return str(text if text is not None else "").replace("|", "\\|").replace("\n", " ")


def priority(n: dict) -> float:
    ing = n["ingest"]
    return round(ing["vaerdi"] / ing["besvaer"], 2)


SOURCE_TYPES = {"dokumentkilde", "praksissamling"}


def source_rows(rows: list[dict]) -> list[str]:
    rows = sorted(rows, key=lambda n: (-priority(n), -n["ingest"]["vaerdi"], n["navn"]))
    out = [
        "| # | Kilde | Id | Værdi | Besvær | Prioritet | Adgang | Licens | Sikkerhed (adgang) | Begrundelse |",
        "|---|-------|----|------:|-------:|----------:|--------|--------|--------------------|-------------|",
    ]
    for i, n in enumerate(rows, 1):
        url = n["url"]["vaerdi"]
        name = f"[{md_cell(n['navn'])}]({url})" if url and url not in NO_URL else md_cell(n["navn"])
        out.append(
            "| {} | {} | `{}` | {} | {} | {} | {} | {} | {} | {} |".format(
                i, name, n["id"], n["ingest"]["vaerdi"], n["ingest"]["besvaer"], priority(n),
                ", ".join(n["adgang"].get("vaerdier") or []), md_cell(n["licens"].get("tekst")),
                n["adgang"]["sikkerhed"], md_cell(n["ingest"].get("begrundelse")),
            )
        )
    return out


def gen_sources(reg: dict) -> str:
    date = reg["meta"]["dato"]
    rated = [n for n in reg["nodes"] if n.get("ingest")]
    portals = [n for n in rated if n["type"] in SOURCE_TYPES]
    issuers = [n for n in rated if n["type"] in INSTANCE_TYPES]
    acts = [n for n in rated if n["type"] not in SOURCE_TYPES | INSTANCE_TYPES]
    lines = [
        "# Datakilder efter ingest-prioritet",
        "",
        f"> Genereret af `scripts/build.py` fra `registry.yaml` (dato {date}). Redigér ikke i hånden.",
        "> Prioritet = værdi ÷ besvær (begge 1-5), højest først. Værdi = nytte for RAG/hjemmelskæder;",
        "> besvær = teknisk/juridisk vanskelighed (1 = API/bulk med åben licens, 5 = betalingsmur/scannede PDF'er).",
        "> Sikkerhed gælder adgangsoplysningen.",
        "",
        f"## 1. Portaler, databaser og praksissamlinger ({len(portals)})",
        "",
        *source_rows(portals),
        "",
        f"## 2. Udstedende instanser (egne hjemmesider/publikationer) ({len(issuers)})",
        "",
        *source_rows(issuers),
        "",
        f"## 3. Retsakter, vejledningssamlinger, planer og standarder ({len(acts)})",
        "",
        *source_rows(acts),
    ]
    return "\n".join(lines) + "\n"


def gen_gaps(reg: dict) -> str:
    date = reg["meta"]["dato"]
    nodes = reg["nodes"]
    by_type: dict[str, list[dict]] = defaultdict(list)
    for h in reg["huller"]:
        by_type[h["type"]].append(h)
    lines = [
        "# Huller og usikkerheder",
        "",
        f"> Genereret af `scripts/build.py` fra `registry.yaml` (dato {date}). Redigér ikke i hånden.",
        "",
        "## Registrerede huller",
        "",
    ]
    titles = {
        "betalingsmur": "Betalingsmur / ophavsret",
        "kun-pdf": "Kun PDF (ingen struktureret tekst)",
        "ingen-api": "Ingen API eller bulk-adgang",
        "uklart": "Uklart (ressort, hjemmel, status)",
        "ikke-fundet": "Ikke fundet",
        "andet": "Andet",
    }
    for t in titles:
        if t not in by_type:
            continue
        lines += [f"### {titles[t]} ({len(by_type[t])})", ""]
        for h in by_type[t]:
            refs = ", ".join(f"`{x}`" for x in h.get("noder", []) or [])
            src = " ".join(f"[kilde]({k})" for k in h.get("kilder", []) or [])
            dom = ", ".join(h.get("domaener") or [])
            lines.append(
                f"- **{md_cell(h['emne'])}** – {md_cell(h['beskrivelse'])}"
                + (f" Noder: {refs}." if refs else "")
                + (f" Domæner: {dom}." if dom else "")
                + (f" {src}" if src else "")
            )
        lines.append("")

    paywalled = [n for n in nodes if "betalingsmur" in (n["adgang"].get("vaerdier") or [])]
    pdf_only = [
        n for n in nodes
        if (v := set(n["adgang"].get("vaerdier") or [])) and "PDF" in v and not v & {"API", "bulk", "ELI", "HTML"}
    ]
    no_url = [n for n in nodes if n["url"].get("vaerdi") in (None, NOT_FOUND) and n.get("status") == "aktiv"]
    lines += ["## Afledt af registry'et", ""]
    for title, group in (
        ("Noder med betalingsmur", paywalled),
        ("Noder der kun findes som PDF", pdf_only),
        ("Aktive noder uden fundet kanonisk URL", no_url),
    ):
        lines += [f"### {title} ({len(group)})", ""]
        lines += [f"- `{n['id']}` – {md_cell(n['navn'])}" for n in sorted(group, key=lambda n: n["id"])] or ["- (ingen)"]
        lines.append("")

    counts: dict[str, int] = defaultdict(int)
    unknown: list[str] = []
    for n in nodes:
        for f in CLAIM_FIELDS:
            s = n[f]["sikkerhed"]
            counts[s] += 1
            if s == "ukendt" and f in ("hjemmel", "url", "adgang"):
                unknown.append(f"`{n['id']}`.{f}")
    for e in reg["edges"]:
        counts[e["sikkerhed"]] += 1
    lines += [
        "## Sikkerhedsfordeling (node-felter + kanter)",
        "",
        "| Sikkerhed | Antal |",
        "|-----------|------:|",
        *[f"| {s} | {counts[s]} |" for s in ("verificeret", "sandsynlig", "ukendt")],
        "",
        f"### Ukendt hjemmel/URL/adgang ({len(unknown)})",
        "",
        ", ".join(unknown) if unknown else "(ingen)",
        "",
    ]
    return "\n".join(lines)


def outputs(reg: dict, kat: dict | None = None) -> dict[Path, str]:
    out = gen_diagrams(reg)
    out[ROOT / "datakilder.md"] = gen_sources(reg)
    out[ROOT / "huller.md"] = gen_gaps(reg)
    if kat is not None:
        out[KATALOG_DIR / "README.md"] = gen_katalog(reg, kat)
    return out


def selftest() -> None:
    reg = {"nodes": [{"id": "naevn-x", "type": "nævn"}]}
    doc = lambda i: {"id": i, "type": "lov", "kilder": [], "status": {"vaerdi": "gældende", "sikkerhed": "sandsynlig"}}
    kant = {"from": "naevn-x", "type": "klageinstans", "to": "lta-2016-1178", "kilder": [], "sikkerhed": "sandsynlig"}
    kat = lambda **e: {"docs": [doc("lta-2016-1178"), doc("lta-2018-734")], "edges": [{**kant, **e}], "eu": [], "tekst": []}
    assert validate_katalog(reg, kat()) == [] and validate_katalog(reg, kat(senere_aendret_ved=["lta-2018-734"])) == []
    oplyst = {"type": "ressortansvar", "metode": "retsinformation-eksport"}
    assert "verificeret" in "".join(validate_katalog(reg, kat(**oplyst))) and validate_katalog(reg, kat(**oplyst, sikkerhed="verificeret", kilder=["https://x.dk"])) == [] == validate_katalog(reg, kat(**{**oplyst, "metode": "arvet"}))
    eu = {"id": "eu-dir-1992-43", "identifikatorer": {"celex": "31992L0043", "kilde_note": "Læst 2026-12-25."}}
    assert "arbejdsnote" in "".join(validate_katalog(reg, {**kat(), "eu": [eu]}))
    fra = lambda **e: {**kat(**{"from": "lta-2018-734", "type": "hjemmel_for", "gyldig_fra": "2099-01-01", **e}), "docs": [doc("lta-2016-1178"), {**doc("lta-2018-734"), "status": {**doc("")["status"], "pr": "2026-12-25"}}]}
    assert validate_katalog(reg, fra()) == []
    for galt in (fra(gyldig_fra="2099"), fra(type="klageinstans"), fra(gyldig_fra="2026-12-25"), fra(**{"from": "naevn-x"}), fra(**{"from": None}), {**fra(), "docs": kat()["docs"]}):
        assert "gyldig_fra" in "".join(validate_katalog(reg, galt)), galt["edges"]
    for galt in ("lta-2018-734", [], ["lta-2099-1"], [["lta-2018-734"]]):
        fejl = validate_katalog(reg, kat(senere_aendret_ved=galt))
        assert len(fejl) == 1 and "senere_aendret_ved" in fejl[0], (galt, fejl)
    assert validate_katalog(reg, kat(metode="bestemmelse", senere_aendret_ved=["lta-2018-734"], omdoebt_ved=["lta-2018-734"])) == [] == validate_katalog(reg, kat(type="hjemmel_for", affattet_ved="lta-2018-734"))
    for galt in (kat(metode="bestemmelse", omdoebt_ved=["lta-2018-734"]), kat(senere_aendret_ved=["lta-2018-734"], omdoebt_ved=["lta-2018-734"]),
                 *(kat(metode="bestemmelse", senere_aendret_ved=["lta-2018-734"], omdoebt_ved=x) for x in ([], "lta-2018-734", ["lta-2099-1"], [["lta-2018-734"]]))):
        fejl = validate_katalog(reg, galt)
        assert len(fejl) == 1 and "omdoebt_ved" in fejl[0], (galt["edges"], fejl)
    assert len(validate_katalog(reg, kat(metode="bestemmelse", senere_aendret_ved=["lta-2018-734", "lta-2099-1"], omdoebt_ved=["lta-2099-1"]))) == 2
    for galt in ("lta-2099-1", ["lta-2018-734"], None, "lta-2016-1178"):
        fejl = validate_katalog(reg, kat(type="hjemmel_for", affattet_ved=galt))
        assert len(fejl) == 1 and "affattet_ved" in fejl[0], (galt, fejl)
    assert "affattet_ved" in validate_katalog(reg, kat(affattet_ved="lta-2018-734"))[0] and validate_katalog(reg, {**kat(), "docs": [{**doc("lta-2016-1178"), "titelfodnote_affattet_ved": "lta-2018-734"}, doc("lta-2018-734")]}) == []
    assert len(validate_katalog(reg, {**kat(), "docs": [{**doc("lta-2016-1178"), "titelfodnote_affattet_ved": "lta-2099-1"}, doc("lta-2018-734")]})) == 1
    assert validate_katalog(reg, kat(metode="bestemmelse", senere_aendret_ved=["lta-2018-734"], affattet_ved="lta-2018-734")) == [] and "affattet_ved" in validate_katalog(reg, kat(metode="bestemmelse", affattet_ved="lta-2018-734"))[0]
    fjernet = lambda **r: {**kat(), "docs": [{**doc("lta-2016-1178"), "foraeldede_kanter": [{"from": "naevn-x", "type": "tilsyn", "aendret_ved": ["lta-2018-734"], **r}]}, doc("lta-2018-734")]}
    assert validate_katalog(reg, fjernet()) == [] == validate_katalog(reg, fjernet(ny_instans="naevn-x"))
    for galt in (fjernet(aendret_ved=["lta-2099-1"]), fjernet(aendret_ved=[]), fjernet(ny_instans="naevn-y"), fjernet(type="hjemmel_for"), fjernet(**{"from": "naevn-y"})):
        fejl = validate_katalog(reg, galt)
        assert len(fejl) == 1 and "foraeldede_kanter" in fejl[0], (galt["docs"][0], fejl)
    peger = lambda i, *ids: validate_katalog({"nodes": [{**reg["nodes"][0], "katalog_id": i}]}, {**kat(), "docs": [doc("lta-2016-1178"), {**doc("lta-2018-734"), "registry_ids": list(ids)}]})
    assert peger("lta-2018-734", "naevn-x") == [] == peger(None)
    for i, ids, antal in (("lta-2018-734", (), 1), ("lta-2016-1178", ("naevn-x",), 2), (None, ("naevn-x",), 1), ("lta-2099-1", (), 1), ("", (), 1)):
        fejl = peger(i, *ids)
        assert len(fejl) == antal and all("naevn-x" in f and "katalog_id" in f for f in fejl), (i, ids, fejl)
    uden = lambda status="aktiv", huller=(): validate_katalog({"nodes": [{**reg["nodes"][0], "status": status, "katalog_id": "lta-2018-734"}], "huller": list(huller)},
                                                              {**kat(), "docs": [doc("lta-2016-1178"), {**doc("lta-2018-734"), "registry_ids": ["naevn-x"], "status": {"vaerdi": "historisk", "sikkerhed": "sandsynlig"}}]})
    fejl = uden()
    assert len(fejl) == 1 and all(o in fejl[0] for o in ("naevn-x", "lta-2018-734", HUL_UDEN_GAELDENDE)), fejl
    assert uden(huller=[{"emne": HUL_UDEN_GAELDENDE, "noder": ["naevn-x"]}]) == [] == uden("ophævet") and uden(huller=[{"emne": "Andet", "noder": ["naevn-x"]}]) == fejl
    grundlag = lambda aendrer=("lta-2018-734",), **g: {**kat(), "docs": [{**doc("lta-2016-1178"), "aendrer": list(aendrer), "aendrer_grundlag": [
        {"til": "lta-2018-734", "metode": "senere-aendringer", "sikkerhed": "sandsynlig", "kilder": ["https://www.retsinformation.dk/eli/lta/2018/734"], **g}]}, doc("lta-2018-734")]}
    assert validate_katalog(reg, grundlag()) == []
    for galt in (grundlag(aendrer=()), grundlag(metode=""), grundlag(kilder=[]), grundlag(sikkerhed="gæt")):
        fejl = validate_katalog(reg, galt)
        assert len(fejl) == 1 and "aendrer_grundlag" in fejl[0], (galt["docs"][0], fejl)
    for form in ("lta-2018-734", ["lta-2018-734"]):
        fejl = validate_katalog(reg, {**kat(), "docs": [{**doc("lta-2016-1178"), "aendrer": ["lta-2018-734"], "aendrer_grundlag": form}, doc("lta-2018-734")]})
        assert len(fejl) == 1 and "liste af objekter" in fejl[0], (form, fejl)
    kun = lambda v: {**kat(), "docs": [{**doc("lta-2016-1178"), "aendrer": ["lta-2018-734"], "kun_ophaever": v}, doc("lta-2018-734")]}
    assert validate_katalog(reg, kun(["lta-2018-734"])) == []
    for galt in (["lta-2016-1178"], "lta-2018-734", "", 0, {}, None):
        fejl = validate_katalog(reg, kun(galt))
        assert len(fejl) == 1 and "kun_ophaever" in fejl[0], (galt, fejl)
    hist = lambda **e: {**kat(metode="bestemmelse", **e), "docs": [{**doc("lta-2016-1178"), "status": {"vaerdi": "historisk", "sikkerhed": "sandsynlig"}}, doc("lta-2018-734")]}
    assert validate_katalog(reg, hist(dokumentstatus="historisk")) == [] == validate_katalog(reg, kat(metode="bestemmelse"))
    for galt in (hist(dokumentstatus="gældende"), hist(dokumentstatus="ophævet"), hist(dokumentstatus=["historisk"]), hist(dokumentstatus=None), hist(),
                 kat(metode="bestemmelse", dokumentstatus="historisk"), kat(dokumentstatus="historisk")):
        fejl = validate_katalog(reg, galt)
        assert len(fejl) == 1 and "dokumentstatus" in fejl[0], (galt["edges"], fejl)
    fejl = validate_katalog(reg, kat(metode="bestemmelse", to="lta-2099-1"))
    assert len(fejl) == 1 and "to-node findes ikke" in fejl[0], fejl
    af ={"vaerdi": "lta-2018-734", "ophaevelse": "Lov nr. 1178 af 25. september 2016 ophæves.", "paragraf": "§ 9", "paragraf_tekst": "§ 9. Lov nr. 1178 af 25. september 2016 ophæves.",
          "kilder": ["https://www.retsinformation.dk/eli/lta/2018/734/xml"], "sikkerhed": "verificeret", "metode": "ophaevelsesbestemmelse", "bevarer_regler": None}
    med = lambda **f: {**kat(), "docs": [{**doc("lta-2016-1178"), **f}, doc("lta-2018-734")]}
    assert validate_katalog(reg, med(afloeser=af, afloeser_fra="lta-2016-1178", gaeldende_version="lta-2018-734")) == []
    for galt in ({**af, "vaerdi": "lta-2099-1"}, {**af, "sikkerhed": "sandsynlig"}, {**af, "kilder": []}, {**af, "ophaevelse": "Lov nr. 1178 ophæves."}, {**af, "bevarer_regler": 1}):
        fejl = validate_katalog(reg, med(afloeser=galt))
        assert len(fejl) == 1 and "afloeser" in fejl[0], (galt, fejl)
    assert len(validate_katalog(reg, med(afloeser_fra="lta-2099-1"))) == 1
    felt = {"vaerdi": "lta-2018-734", "dag": "2027-01-01", "paragraf": "§ 9", "ophaevelse": "Bekendtgørelse nr. 1178 af 25. september 2016 ophæves.", "ikrafttraeden": [], "historisk_markeret": "2026-12-17",
            "kilder": ["https://x.dk"], "sikkerhed": "verificeret", "metode": "ophaevelsesbestemmelse"}
    foelger = {**{k: felt[k] for k in ("vaerdi", "dag", "historisk_markeret", "kilder")}, "foelger": "lta-2016-1178", "sikkerhed": "sandsynlig", "metode": "aendret-forskrift"}
    holdt = lambda i, status="gældende", **o: {**doc(i), "status": {"vaerdi": status, "pr": "2026-12-25", "sikkerhed": "sandsynlig", "ophaeves": o}, "datoer": {"historisk_markeret": "2026-12-17"}}
    hkat = lambda *docs: {**kat(), "docs": [*docs, doc("lta-2018-734")]}
    assert validate_katalog(reg, hkat(holdt("lta-2016-1178", **felt), holdt("lta-2017-1", **foelger))) == []
    for galt, ord_ in ((holdt("lta-2016-1178", "historisk", **felt), "ikke er gældende"), (holdt("lta-2016-1178", **{**felt, "dag": "2026-12-25"}), "dag efter"), (holdt("lta-2016-1178", **{**felt, "dag": None}), "dag efter"),
                       (holdt("lta-2016-1178", **{**felt, "vaerdi": "lta-2099-1"}), "gældende dokument"), (holdt("lta-2016-1178", **{**felt, "historisk_markeret": "2026-12-16"}), "historisk_markeret"), (holdt("lta-2016-1178", **{**felt, "sat_i_kraft_ved": "lta-2099-1"}), "sat i kraft ved"),
                       (holdt("lta-2016-1178", **{**felt, "kilder": []}), "kilder"), (holdt("lta-2016-1178", **{**felt, "ophaevelse": ""}), "ordlyd"), (holdt("lta-2016-1178", **{**felt, "sikkerhed": "ukendt"}), "ordlyd"),
                       (holdt("lta-2016-1178", **{**foelger, "foelger": "lta-2018-734"}), "følge den forskrift")):
        fejl = validate_katalog(reg, hkat(galt))
        assert any("ophaeves" in f and ord_ in f for f in fejl), (galt, fejl)
    assert any("ugyldigt id" in f for f in validate_katalog(reg, hkat({k: v for k, v in holdt("lta-2016-1178", **felt).items() if k != "id"})))
    d2 = lambda i, s: {**doc(i), "status": {"vaerdi": s, "pr": "2026-11-23", "sikkerhed": "sandsynlig"}, "datoer": {"udstedt": "2016-09-25"}, "udstedt_af": {"vaerdi": "X", "sikkerhed": "sandsynlig"}}
    laest = [{**kant, "metode": "bestemmelse", "dokumentstatus": "historisk"}, {**kant, "type": "tilsyn", "metode": "bestemmelse", "to": "lta-2018-734"},
             {**kant, "type": "tilsyn", "metode": "bestemmelse", "dokumentstatus": "historisk"}, {**kant, "to": "lta-2018-734"}]
    blandet = {**kat(), "docs": [d2("lta-2016-1178", "historisk"), d2("lta-2018-734", "gældende")], "edges": laest}
    tekst = gen_katalog({"nodes": [{"id": "naevn-x", "type": "nævn", "navn": "X"}]}, blandet)
    assert validate_katalog(reg, blandet) == []
    assert "0 af dem følger et gennemgående navneskift" in tekst and "0 `hjemmel_for`- og `implementerer_EU`-kanter står på en forskrift" in tekst and "0 dokumenter, hvis titelfodnote en ændringsforskrift har affattet på ny, ændret en del af eller ophævet, har ændringsforskriften" in tekst
    ved = {**blandet, "docs": [{**d2("lta-2016-1178", "historisk"), "titelfodnote_affattet_ved": "lta-2018-734",
                                "foraeldede_kanter": [{"from": "naevn-x", "type": "tilsyn", "aendret_ved": ["lta-2018-734"], "ny_instans": "naevn-x"}, {"from": "naevn-x", "type": "domstolsproevelse", "aendret_ved": ["lta-2018-734"]}]},
                               d2("lta-2018-734", "gældende")],
           "edges": [{**laest[0], "senere_aendret_ved": ["lta-2018-734"], "omdoebt_ved": ["lta-2018-734"]}, {**kant, "type": "hjemmel_for", "affattet_ved": "lta-2018-734"},
                     {**laest[2], "senere_aendret_ved": ["lta-2018-734"], "affattet_ved": "lta-2018-734"}]}
    assert validate_katalog(reg, ved) == [] and "1 af dem følger et gennemgående navneskift" in (t2 := gen_katalog({"nodes": [{"id": "naevn-x", "type": "nævn", "navn": "X"}]}, ved))
    assert "1 `hjemmel_for`- og `implementerer_EU`-kanter står på en forskrift" in t2 and "læst af den nye tekst); 1 dokumenter, hvis titelfodnote en ændringsforskrift har affattet på ny, ændret en del af eller ophævet, har ændringsforskriften i feltet `titelfodnote_affattet_ved`, også når der ikke er nogen kant." in t2
    assert "2 kanter fra dokumentets egne bestemmelser i 1 dokumenter er fjernet efter listen over forældede kanter" in t2 and "1 af de nye instanser har fået kanten" in t2 and "0 kanter fra dokumentets egne bestemmelser i 0 dokumenter" in tekst
    paastand = {"kilder": [], "sikkerhed": "ukendt"}
    node = {"id": "naevn-x", "navn": "X", "type": "nævn", "ministerium": "ingen", "status": "aktiv", **{c: paastand for c in CLAIM_FIELDS}}
    hul = {"emne": "Ukendt", "type": "uklart", "beskrivelse": "Ikke afklaret.", "noder": ["naevn-x"]}
    med = lambda n={}, h={}: validate({"meta": {}, "nodes": [{**node, **n}], "edges": [], "huller": [{**hul, **h}]})
    for galt, fejl in (({"ikraft": None}, "ikraft: er ikke et objekt"), ({"ikraft": "2027-01-01"}, "ikraft: er ikke et objekt"), ({"identifikatorer": None, "ikraft": {}}, "meta.skema"),
                       ({"identifikatorer": {"afloeses_af": {}}}, "afloeses_af: skal have enten dag og citat eller grund"), ({"identifikatorer": {"afloeses_af": {}}}, "meta.skema"),
                       ({"identifikatorer": {"afloeses_af": "lta-2026-1"}}, "afloeses_af: er ikke et objekt"),
                       ({"ikraft": {"dag": "2020-01-01", "kilder": 1, "sikkerhed": "sandsynlig"}}, "ikraft"), ({"identifikatorer": {"afloeses_af": {"grund": "x", "kilder": 1, "sikkerhed": "sandsynlig"}}}, "afloeses_af")):
        assert fejl in " ".join(med(galt)), (galt, med(galt))
    assert med() == [] == med({"navn": "danish-law-mcp (Ansvar Systems)", "note": "Se kilde-danish-law-mcp og sik.dk/node/987; registry.danak.dk; runde 2024-2029; © 2026 | DANVA. Kortlægning af støj, audit af ledelsessystemer, CO2-verifikatorer, kemiske agenser, anoder og Forsvarskommandoen; filerne ligger i data/seed/ og sources.yml. En sprogmodel har klassificeret; Rettelse 32014L0052R(01). Scope 1, 2 og 3, Scope-3-udledninger, en EMAS-verifikator, registret over verifikatorer, Union Registry-systemet, the Union registry, nyt ID-kort, forkanten af taget, example.dk/pipeline/x, KMD Opus, Jean-Claude Juncker, transparency.meta.com, beregnet i værktøjet Be18; agenten har krav på provision, og kontrollanten skal være uafhængig. "
                                 "Loven er gældende (pr. 12/11/2026), anlægget blev lukket 18/12/2026, og stillingen er slået op. Vejen er belagt med asfalt, og overtrædelse er belagt med bøde. "
                                 "Der er åbent for ansøgninger; det er ikke afklaret, om fristen gælder. Listen vises først, når siden åbnes i en browser, og politiet må bruge automatiske opslag i registret. "
                                 "Registeret har kun grundoplysninger; metadata om dokumentet er frie. Adressen skal udfyldes i skemaet. Afgrøden er høstet i august, asbest skal fjernes, og .dk-domæner tildeles af DIFO. "
                                 "Den seneste fundne afgørelse er fra 5/10/2026, og kilden har manifestationer (XML og PDF) af retsakterne. Loven er ikke læst i fuld tekst, og oplysningen er uden kilde. Et menneske kan ikke være et husdyr. Årets gennemgang af reglerne er udgivet. "
                                 "Reformen gav 404 millioner kroner til området, og i høringen svarede 429 virksomheder. Kommunen har ansvaret for opdateringen af registeret. Meddelelsen skal være slået op på kommunens opslagstavle. "
                                 "Af pladshensyn må der kun opstilles to containere. En dataopgave kan overlades til en privat leverandør. Retten til søgeuddrag er undtaget fra udgiverretten. "
                                 "Personen kan kræve linket fjernet i et søgeresultat. Udbydere af websøgning er omfattet af forordningen. Apparatet skal stå på typelisten. Typen 'B1' kræver særskilt kørekort. "
                                 "Nævnets medlemmer skal have faglig viden om byggeri. Overtrædelse er med bøde belagt. Forholdet er belagt ved lov med straf. Kun metadata om sagen er offentlige. "
                                 "Åbent om natten må kun forretninger med bevilling holde. Legitimation skal vises ved hentning af passet. Samlet set: 3 af 5 medlemmer skal være enige.", "proveniens": [{"fil": "raw/populate/2026-12-24-jga-614.json", "felter": ["note"], "tekst": "JGA-1"}]})
    for galt in ("Set i JGA-205.", "Dommene står i raw/populate/x.json.", "Siden har en botmur.", "Læst med WebFetch.", "Hentet fra danish-law-mcp.", "Flyttet til adgang.note.", "Fundet i runde 11.", "Har egen node.", "eu-noderne mangler.", "Mangler i registry.", "Kanttyperne dækker det ikke.", "Første note. | Anden note.",
                 "Tilføjet af miljø-verifikator.", "Rettet i denne kørsel.", "Hovedbehandling hos natur-agenten.", "Haiku har klassificeret.", "Opus har rettet.", "Se meta.metode.", "Regnet af eksport.py.",
                 "Dommene er i aendringer-domme.jsonl.", "Afviger fra baseline.", "AFVIGER FRA BASELINE: nyt ressort.", "Leveret 2026-12-23: kilden.", "Leveret 23/12/2026: kilden.", "Kortlægning A er uenig.",
                 "Orkestratoren valgte typen.", "Ikke i facit.", "Set med lov-kommandoen.", "Auditsporet antog det.", "Ny domstolsnode.", "Gruppenode for skolerne.", "RETTELSE: en anden lov.", "Uden for scope.",
                 "Slået op via katalogposten.", "Fundet af research-agent.", "En subagent har læst den.", "Kontrolagenten afviste citatet.", "Claude har gættet typen.", "Fundet i en tidligere runde.",
                 "Rettet i en senere kørsel.", "Se registry.yaml.", "Dommene er i x.dom.json.", "Set i JGA 205.", "Rettet af verifikator: status er aktiv.", "Kørslens søgninger var brugt.", "Se eksport.ALIAS.", "Se legoleze/raw/populate/x.json.", "Set i jga-205.", "Forsøgt lukket 2026-12-25: 1 af 2.",
                 "Den eksisterende delegationskant har kun én kilde.", "Står i identifikatorer.senere_aendringer.", "Registry'et mangler den.",
                 "Slået op hos Retsinformation 12/11/2026: gældende.", "Vilkår er ikke fundet (søgt 2026-12-23).", "Den gamle adresse gav 404.", "Oversigten var tom ved hentning.",
                 "Åbent: licensen.", "Delvist lukket: loven er fundet.", "Afklaret: loven er fundet.",
                 "Portalen afviser automatiske opslag.", "Listen udfyldes af script.", "Kun set i søgeuddrag.", "Siden har botkontrol.",
                 "Tilsyn med DANAK (søgeopsummering).", "Nummeret er set i en søgning.", "Løbende (seneste set 5/10/2026).", "Kun PDF-manifestationen er set.", "Værks-ELI er ikke fundet.",
                 "Kun metadata.", "Adressen er ikke udfyldt.",
                 "Klagevejen er ikke belagt.", "Direktivet er faglig viden.", "Den tidligere angivelse var forkert.",
                 "Medtaget for at vise snitfladen.", "Typen 'fond' er valgt.", "Udeladt af pladshensyn.",
                 "Den ene gennemgang havde ministeriet.", "Det er en dataopgave.", "Et menneske kan slå den op.",
                 "Et projekt, der høster Retsinformation.", "Hentet her: udgaven fra juli.",
                 "PDF'en svarede 429 den 23/12/2026.", "Åbent er kun, om fristen gælder.", "Nyeste konsoliderede version set: 02006R1907-20260511.", "Ifølge søgeopsummering er den gældende.", "At nævnet fører tilsyn, er ikke belagt."):
        for fejl in (med({"note": galt}), med({"adgang": {**paastand, "note": galt}}), med(h={"beskrivelse": galt})):
            assert len(fejl) == 1 and "arbejdsnote" in fejl[0], (galt, fejl)
    emner = lambda **e: validate({"meta": {}, "nodes": [node], "edges": [{"from": "naevn-x", "type": "tilsyn", "to": "naevn-x", **paastand, **e}], "huller": []})
    assert emner(domaener=["brand"]) == []
    for galt in ({}, {"domaener": []}):
        assert len(fejl := emner(**galt)) == 1 and "domaener" in fejl[0], (galt, fejl)
    assert arbejdsnoter("n", {"licens": {"vaerdi": "Set i JGA-205."}}) and not arbejdsnoter("n", {"url": {"vaerdi": "https://github.com/x/danish-law-mcp"}})
    for galt in ("tekst", [{"tekst": "uden fil"}], [{"fil": "/tmp/x.json"}], [{"fil": "raw/../x.json"}], [{"fil": "raw/populate/2026-12-24-jga-614.json", "run": 1}]):
        assert len(med({"proveniens": galt})) == 1 == len(med(h={"proveniens": galt})), galt
    assert "afløserkandidaternes lovtekster" in tekst and "2 af de 3 klageinstans-, tilsyns- og domstolsprøvelseskanter fra dokumentets egne bestemmelser" in tekst and "(`dokumentstatus`)" in tekst
    for typer, start, regler in REGLER:
        adresse = {RETSINFORMATION: "https://www.retsinformation.dk/eli/lta/2025/1", EU_UDGIVER: "https://eur-lex.europa.eu/eli/dir/2025/1/oj"}[start]
        for felt, regel in regler.items():
            sat = {"vaerdier": ["ELI", "HTML", "PDF"], "note": "x", "kilder": ["https://x.dk"], "sikkerhed": "verificeret", "regel": regel}
            egen = {"vaerdier": ["PDF", "RSS", "bulk"], "kilder": ["https://x.dk"], "sikkerhed": "verificeret"}
            regeltjek = lambda *c, til=adresse, felt=felt, typer=typer: regelfejl([{"id": f"n-{i}", "type": t, "url": {"vaerdi": til}, felt: x} for t in typer for i, x in enumerate(c)])
            assert regeltjek(sat, sat, egen) == [] == regeltjek(paastand, til="https://x.dk"), regel
            for galt, ord_ in (({**sat, "note": "en anden tekst"}, "afviger"), ({**sat, "regel": "x"}, "gælder ikke"), (paastand, "hverken")):
                fejl = regeltjek(sat, sat, galt)
                assert len(fejl) == len(typer) and all(f.startswith("n-2.") and ord_ in f for f in fejl), (regel, galt, fejl)
            assert all("gælder ikke" in f for f in regeltjek(sat, til="https://x.dk")) and len(regeltjek(sat, til="https://x.dk")) == len(typer)
            for galt in ({**sat, "vaerdier": ["HTML"]}, {**egen, "vaerdier": ["betalingsmur"]}, {**egen, "vaerdier": ["ukendt"]}):
                assert any("strider" in f for f in regeltjek(galt)) == (felt == "adgang"), (regel, galt)
    dom = {"id": "eu-dom-c-1-20", "type": "eu-afgørelse", "url": {"vaerdi": "https://eur-lex.europa.eu/x"}}
    assert regel_for(dom, "adgang") is None and regel_for(dom, "licens") == "eurlex-genbrug-2011-833"
    undtaget = {"id": min(REGEL_IKKE_SAT), "type": "eu-direktiv", "url": dom["url"], "licens": paastand}
    assert regelfejl([undtaget]) == [] and len(regelfejl([{**undtaget, "licens": {**paastand, "sikkerhed": "sandsynlig"}}])) == 1
    for hvor, (regel, _) in REGEL_UNDTAGELSER.items():
        nid, felt = hvor.split(".")
        passer = {"vaerdier": ["ELI", "HTML", "PDF"], "kilder": ["https://x.dk"] if regel else [], "regel": regel}
        felttjek = lambda c, til="https://x.dk" if regel else dom["url"]["vaerdi"], nid=nid, felt=felt, regel=regel: regelfejl([{"id": nid, "type": "vejledning" if regel else "eu-afgørelse", "url": {"vaerdi": til}, felt: c}])
        assert felttjek(passer) == [], hvor
        for fejl in (felttjek({"vaerdier": ["PDF"], "kilder": ["https://x.dk"]}), felttjek({**passer, "regel": "x"}), felttjek(passer, "https://www.retsinformation.dk/eli/retsinfo/2025/1" if regel else "https://x.dk")):
            assert len(fejl) == 1 and "undtagelsen passer ikke" in fejl[0], (hvor, fejl)
        assert any("strider" in f for f in felttjek({**passer, "vaerdier": ["betalingsmur"]})) == (felt == "adgang"), hvor
    ret = {"type": "lov", "url": {**paastand, "vaerdi": "https://www.retsinformation.dk/eli/lta/2025/1"}}
    assert len(med(ret)) == 3 and all("hverken" in f for f in med(ret))
    print("selftest ok")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true", help="fail if generated files differ from registry.yaml")
    ap.add_argument("--selftest", action="store_true", help="run the self-checks and exit")
    args = ap.parse_args()
    if args.selftest:
        selftest()
        return 0

    reg = load()
    kat = load_katalog()
    errors = validate(reg)
    if kat is not None:
        errors += validate_katalog(reg, kat)
    spor = {p["fil"] for post in (*reg["nodes"], *reg["edges"], *reg["huller"]) for p in post.get("proveniens") or [] if isinstance(p, dict) and isinstance(p.get("fil"), str)}
    errors += [f"proveniens: filen findes ikke: {fil}" for fil in sorted(spor) if not (ROOT.parent / fil).is_file()]
    if errors:
        print(f"registry.yaml: {len(errors)} fejl", file=sys.stderr)
        for e in errors:
            print(f"  - {e}", file=sys.stderr)
        return 1

    expected = outputs(reg, kat)
    stale_diagrams = {p for p in DIAGRAM_DIR.glob("*.md")} - set(expected)
    if args.check:
        stale = [p for p, text in expected.items() if not p.exists() or p.read_text(encoding="utf-8") != text]
        stale += sorted(stale_diagrams)
        if stale:
            print("Forældede genererede filer (kør build.py):", file=sys.stderr)
            for p in stale:
                print(f"  - {p.relative_to(ROOT)}", file=sys.stderr)
            return 1
        ks = f", katalog: {len(kat['docs'])} dokumenter/{len(kat['edges'])} kanter" if kat else ""
        print(f"OK: {len(reg['nodes'])} noder, {len(reg['edges'])} kanter{ks}, {len(expected)} genererede filer er aktuelle")
        return 0

    DIAGRAM_DIR.mkdir(exist_ok=True)
    for p in stale_diagrams:
        p.unlink()
    for p, text in expected.items():
        p.write_text(text, encoding="utf-8")
    print(f"OK: {len(reg['nodes'])} noder, {len(reg['edges'])} kanter → {len(expected)} filer skrevet")
    return 0


if __name__ == "__main__":
    sys.exit(main())
