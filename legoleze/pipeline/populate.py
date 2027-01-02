#!/usr/bin/env python3
"""Fase 7: flet agent-fund ind i registry.yaml med maskinel citatkontrol.

    python3 populate.py check FUND.json      # skematjek uden netværk og uden PyYAML (agenter kører det selv)
    python3 populate.py lov ELI-ADRESSE      # status, gældende version, ministerium og Retsinformations henvisninger (hjemmel, ændringer, afledte forskrifter)
    python3 populate.py tekst URL MØNSTER    # sidens egen tekst omkring hvert træf på et regulært udtryk (til ordrette citater)
    python3 populate.py hosts FUND.json...   # værter der skal kunne nås af review og apply
    python3 populate.py review FUND.json     # hent kilder; påstand, citat, kontekst og paragraf til en kontrollant, som skriver FUND.dom.json
    python3 populate.py apply FUND.json...   # tjek citater (kilderne ligger i cachen efter review), flet, skriv registry.yaml + FUND.kontrol.json
    python3 populate.py huller STATUS.json...  # luk, omskriv eller lad huller stå efter apply: en påstand tæller kun, når FUND.kontrol.json har den verificeret;
                                             # skriver registry.yaml + STATUS.huller.kontrol.json
    python3 populate.py ajour                # slå alle aktive retsakter op: gældende version, senere ændringer og de kanter, Retsinformation fører;
                                             # én journal pr. kørsel i raw/populate/DATO[TKLOKKESLÆT]-ajour.kontrol.json; noder, som SKIFTELISTE
                                             # har en ændring til, der ikke er ført ind, slås ikke op og står der med venter_paa_skift; noder, der
                                             # venter på, at et udstedt dokument træder i kraft, prøves igen hver gang og står der med holdes
    python3 populate.py sitemap              # Retsinformations sitemap som fortegnelse over alle dokumenter: intermediate/corpus/retsinformation_sitemap.jsonl
    python3 populate.py selftest

En agent leverer noder, kanter og rettelser med belaeg: [{url, citat}]. En kant, registry'et har, kan leveres igen med belæg: den hæves, når
det nye belæg giver højere sikkerhed (beskrivelse og kilder følger med), ellers står den, og journalen siger afvist. Sikkerheden sættes her, ikke af agenten:
verificeret = citatet er genfundet på en officiel side eller på to uafhængige sekundære sider (for url: på selve siden),
eller feltet er læst direkte af Retsinformation (nummer, dato, titel, status og ministerium for love og bekendtgørelser;
gældende version af en lov fra tidslinjen),
sandsynlig = der er belæg, men det er ikke genfundet maskinelt eller kun på én sekundær side,
ukendt = intet belæg, eller alle kilder er døde.
Findes FUND.dom.json ([{hvor, dom, grund}] med dom baerer | delvist | baerer-ikke), sænker delvist til højst sandsynlig
og baerer-ikke til ukendt. Kør scripts/build.py bagefter.
"""
from __future__ import annotations

import collections
import copy
import datetime
import fcntl
import functools
import gzip
import hashlib
import html
import http.client
import importlib.util
import itertools
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import types
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

try:
    import yaml
except ModuleNotFoundError:
    yaml = None
    sys.modules["yaml"] = types.ModuleType("yaml")

sys.path.append(str(Path(__file__).resolve().parent))

from skema import (
    ACCESS,
    BINDING,
    CERTAINTY,
    CLAIM_FIELDS,
    EDGE_TYPES,
    EMPTY,
    ENDS,
    HUL_TYPES,
    INSTANCE_TYPES,
    NO_URL,
    NODE_TYPES,
    PAASTANDE,
    PRIMARY,
    PUBLIC,
    REGLER,
    RI_TYPES,
    RULE_TEXT,
    SECONDARY,
    STATUS,
    VALUE_KEYS,
    fejl,
    foraeldet,
)

ROOT = Path(__file__).resolve().parents[1]
REG = ROOT / "dk-regulering" / "registry.yaml"
_spec = importlib.util.spec_from_file_location("build", REG.parent / "scripts" / "build.py")
B = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(B)

DOC_KINDS = {"Lov": "LOV", "Lovbekendtgørelse": "LBK", "Bekendtgørelse": "BEK", "Anordning": "AND", "Cirkulære": "CIR", "Vejledning": "VEJ"}
FASE7 = ("Fase 7 (fra 2026-11-11): Instanslag uden for de otte domæner. Én research-agent pr. retsområde leverer noder og kanter med kilde-URL "
         "og ordret citat for hver påstand (pipeline/populate-brief.md). pipeline/populate.py henter selv hver kilde og leder efter citatet, læser "
         "nummer, dato, titel og status for love og bekendtgørelser direkte i Retsinformations metadata, og en uafhængig kontrollant bedømmer, om "
         "citatet bærer påstanden. For disse påstande betyder verificeret: citatet er genfundet på en officiel side og godkendt af kontrollanten, "
         "eller feltet er læst af Retsinformations metadata. Ellers sandsynlig. Rå fund, domme og kontroljournaler ligger i raw/populate/. "
         "Fra 2026-11-12 ser kontrollanten også sidens egen tekst omkring citatet og den paragraf, citatet står i; en lov, hvis citerede version "
         "er historisk, flyttes til den gældende lovbekendtgørelse fra Retsinformations tidslinje; en historisk bekendtgørelse, vejledning eller "
         "et historisk cirkulære flyttes til det gældende dokument med samme titel blandt dem, Retsinformation fører som senere ændringer; og en "
         "ressortansvar-kant til en lov eller "
         "bekendtgørelse er verificeret, når Retsinformations ministeriefelt er det samme ministerium og med sikkerhed er sat efter "
         "regeringsdannelsen: dokumentet er udstedt efter den, eller ministeriet fik sit navn ved den (feltet på ældre dokumenter er ikke "
         "altid ført ajour). populate.py ajour slår alle aktive retsakter op hos Retsinformation og skriver gældende version, nummer, dato og "
         "senere ændringer samt de hjemmel_for- og implementerer_EU-kanter, Retsinformation selv fører mellem registry'ets noder; en retsakt uden "
         "adresse på Retsinformation slås op på det dokument, dens katalog_id peger på. Fra 2026-11-13 læser ajour også præamblen i hver forskrift: "
         "en lov eller bekendtgørelse, præamblen nævner som hjemmel, og som er en node, får en hjemmel_for-kant (verificeret, med bestemmelserne i "
         "beskrivelsen). En hjemmel_for-kant fra en node, præamblen ikke nævner (heller ikke i en version fra lovens tidslinje hos Retsinformation), "
         "noteres i journalen; hviler den kun på Retsinformations relation 'lovgivning, forskriften vedrører', bliver den sandsynlig.")
RI = "https://www.retsinformation.dk"
KAT = REG.parent / "katalog"
SKIFTELISTE = ROOT / "raw" / "populate" / "2026-12-25-ikraft2027-skifteliste.json"
SITEMAP = ROOT / "intermediate" / "corpus" / "retsinformation_sitemap.jsonl"
RELATION = "Forbindelsen bygger på Retsinformations oplysning om, hvilken lovgivning forskriften vedrører."
UDEN_FOR = (RELATION + " Loven er ikke genfundet blandt de dokumenter, forskriftens indledning nævner som hjemmel "
            "(den kan være nævnt i en udgave, der ikke er koblet til den gældende).")
UDEN_PRAEAMBEL = "Ingen præambel, der nævner en hjemmel, er læst."
SENERE, LOVGIVNING, IMPLEMENTERER = "Senere ændringer til forskriften", "Lovgivning forskriften vedrører", "Forskrifter, som implementerer EU direktiv "
UA = "Mozilla/5.0 (compatible; registry-citatkontrol)"
CACHE = Path(os.environ.get("TMPDIR", "/tmp")) / "legoleze-citatkontrol"
OK = 0.6
LISTE = re.compile(r"(§(?:\s|§|\d|[a-zæøåA-ZÆØÅ]\b|stk|nr|pkt|litra|og|samt|[,.\-–])+?),?\s+(?:i\s+(?=[a-zæøåA-ZÆØÅ])|jf\.\s+(?=lov))")
CITAT = re.compile(r"\b(?:lovbekendtgørelse|lov|bekendtgørelse|anordningsbekendtgørelse|anordning)(?: nr\.?){0,2} (\d+)\.? af \d+\. \w+,? (\d{4})")


def site(url: str) -> str:
    return ".".join((urllib.parse.urlsplit(url).hostname or "").split(".")[-2:])


def index(reg) -> tuple[dict, set]:
    """({id: type}, {(from, type, to)}) fra registry'et, enten indlæst eller som rå YAML-tekst."""
    if isinstance(reg, dict):
        return {n["id"]: n["type"] for n in reg["nodes"]}, {(e["from"], e["type"], e["to"]) for e in reg["edges"]}
    ids, cur = {}, None
    for line in reg.splitlines():
        if line.startswith("- id: "):
            cur = line[6:].strip()
        elif cur and line.startswith("  type: "):
            ids[cur], cur = line[8:].strip(), None
    return ids, {(f, t, to) for t, f, to in re.findall(r"^- type: (\S+)\n  from: (\S+)\n  to: (\S+)$", reg, re.MULTILINE)}



def _belaeg(where: str, b, err) -> None:
    if not isinstance(b, list) or not b:
        return err(f"{where}: belaeg mangler (udelad feltet, hvis du ikke har belæg)")
    for x in b:
        if not isinstance(x, dict) or not B.URL_RE.match(str(x.get("url"))):
            err(f"{where}: belaeg uden gyldig url")
        elif not 20 <= len(str(x.get("citat", ""))) <= 600:
            err(f"{where}: citat skal være 20-600 tegn, ordret fra siden")


def _claim(where: str, c: str, val, err) -> None:
    if not isinstance(val, dict):
        return err(f"{where}: skal være et objekt")
    extra = set(val) - set(VALUE_KEYS[c]) - {"belaeg", "id", "felt"}
    if extra:
        err(f"{where}: ukendte nøgler {sorted(extra)}")
    _belaeg(where, val.get("belaeg"), err)
    if c == "url" and val.get("vaerdi") not in NO_URL and not B.URL_RE.match(str(val.get("vaerdi"))):
        err(f"{where}.vaerdi: ikke en URL")
    for a in val.get("vaerdier", []) if c == "adgang" else []:
        if a not in ACCESS:
            err(f"{where}: ukendt værdi {a!r}; tilladt: {sorted(ACCESS)}")
    for d in val.get("liste", []) if c == "dokumenttyper" else []:
        if not d.get("type") or d.get("bindende") not in BINDING:
            err(f"{where}: hver post skal have type og bindende i {sorted(BINDING)}")


def check(f: dict, ids: dict, edges: set) -> list[str]:
    errs: list[str] = []
    err = errs.append
    if not isinstance(f.get("omraade"), str):
        err("omraade mangler")
    new: dict[str, str] = {}
    mins: dict[str, str] = {}
    for n in f.get("noder", []):
        nid = str(n.get("id"))
        if not B.ID_RE.match(nid):
            err(f"{nid}: ugyldigt id (små bogstaver, cifre, bindestreger)")
        elif nid in ids or nid in new:
            err(f"{nid}: findes allerede – brug den eksisterende node i kanter, og skriv ændringsforslag i noter")
        new[nid] = n.get("type")
        if n.get("type") not in NODE_TYPES:
            err(f"{nid}: ukendt type {n.get('type')!r}")
        if n.get("status") not in STATUS:
            err(f"{nid}: ukendt status {n.get('status')!r}")
        if not n.get("navn"):
            err(f"{nid}: navn mangler")
        m = mins[nid] = n.get("ministerium")
        if m != "ingen" and ids.get(m) != "ministerium":
            err(f"{nid}: ministerium {m!r} er hverken et eksisterende ministerie-id eller 'ingen'")
        if not any(c in n for c in CLAIM_FIELDS):
            err(f"{nid}: ingen påstandsfelter")
        for c in CLAIM_FIELDS:
            if c in n:
                _claim(f"{nid}.{c}", c, n[c], err)
        for p in n.get("tidligere_navne", []):
            if not p.get("navn"):
                err(f"{nid}.tidligere_navne: post uden navn")
            _belaeg(f"{nid}.tidligere_navne[{p.get('navn')}]", p.get("belaeg"), err)
        ing = n.get("ingest")
        if ing is not None and not all(isinstance(ing.get(k), int) and 1 <= ing[k] <= 5 for k in ("vaerdi", "besvaer")):
            err(f"{nid}.ingest: vaerdi og besvaer skal være heltal 1-5")

    known = {**ids, **new}
    seen = set(edges)
    infile = set()
    linked = set()
    for e in f.get("kanter", []):
        key = (e.get("from"), e.get("type"), e.get("to"))
        lab = "|".join(map(str, key))
        if e.get("type") not in EDGE_TYPES:
            err(f"kant {lab}: ukendt kanttype; tilladt: {sorted(EDGE_TYPES)}")
        for end in ("from", "to"):
            if e.get(end) not in known:
                err(f"kant {lab}: {end}-node findes ikke")
        if key in infile:
            err(f"kant {lab}: står to gange i fundet")
        infile.add(key)
        seen.add(key)
        linked.update(key)
        for end, allowed in zip(("from", "to"), ENDS.get(e.get("type"), (None, None))):
            if allowed and known.get(e.get(end)) not in allowed | {None}:
                kind = "ministerium" if allowed == {"ministerium"} else "domstol" if allowed == {"domstol"} else "instans" if allowed == INSTANCE_TYPES else "dokument"
                err(f"kant {lab}: {end} skal være {kind}, men {e.get(end)} er {known.get(e.get(end))}")
        if not e.get("beskrivelse"):
            err(f"kant {lab}: beskrivelse mangler")
        _belaeg(f"kant {lab}", e.get("belaeg"), err)
    for nid, typ in new.items():
        if nid not in linked:
            err(f"{nid}: noden har ingen kanter")
        if (typ in PUBLIC or typ == "lov") and mins[nid] != "ingen" and (mins[nid], "ressortansvar", nid) not in seen:
            err(f"{nid}: mangler kanten {mins[nid]}|ressortansvar|{nid} med belæg")

    for r in f.get("rettelser", []):
        where = f"rettelse {r.get('id')}.{r.get('felt')}"
        if r.get("id") not in ids:
            err(f"{where}: noden findes ikke")
        if r.get("felt") == "tidligere_navne":
            if not r.get("navn"):
                err(f"{where}: navn mangler")
            _belaeg(where, r.get("belaeg"), err)
        elif r.get("felt") not in CLAIM_FIELDS:
            err(f"{where}: felt skal være et af {list(CLAIM_FIELDS)} eller tidligere_navne")
        else:
            _claim(where, r["felt"], r, err)

    for i, h in enumerate(f.get("huller", [])):
        if not h.get("emne") or not h.get("beskrivelse") or h.get("type") not in HUL_TYPES:
            err(f"huller[{i}]: kræver emne, beskrivelse og type i {sorted(HUL_TYPES)}")
        for nid in h.get("noder", []):
            if nid not in known:
                err(f"huller[{i}]: node {nid!r} findes ikke")
    for liste in ("noder", "kanter", "rettelser", "huller"):
        errs += [f"{x}; skriv den i fundets noter" for x in B.arbejdsnoter(liste, f.get(liste, []))]
    return errs


def gemt(url: str) -> tuple[str, Path, bool]:
    """Adressen, siden hentes på, dens fil i cachen, og om filen er under 7 dage gammel, så get ikke henter den igen."""
    p = urllib.parse.urlsplit(url)
    target = url
    if site(url) == "retsinformation.dk" and p.path.startswith("/eli/"):
        target = RI + re.sub(r"/(pdf|xml|html)$", "", p.path.rstrip("/")) + "/xml"
    cache = CACHE / (hashlib.sha1(target.encode()).hexdigest() + ".raw")
    return target, cache, cache.exists() and time.time() - cache.stat().st_mtime < 7 * 86400


def get(url: str) -> tuple[str, bytes]:
    """(status, indhold): ok | død (404/410) | ukendt (botmur, timeout). Én forespørgsel ad gangen pr. site, også på tværs af processer."""
    p = urllib.parse.urlsplit(url)
    CACHE.mkdir(parents=True, exist_ok=True)
    target, cache, fresh = gemt(url)
    if fresh:
        return "ok", cache.read_bytes()
    with open(CACHE / (site(url) + ".lock"), "a+", encoding="utf-8") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if gemt(url)[2]:
            return "ok", cache.read_bytes()
        lock.seek(0)
        wait = float(lock.read() or 0) + (10.5 if site(url) == "retsinformation.dk" else 2) - time.time()
        if wait > 0:
            time.sleep(wait)
        try:
            accept = {"Accept": "application/json"} if p.path.startswith("/api/") else {}
            req = urllib.request.Request(urllib.parse.quote(target, safe=":/?&=%#@+,;~()!*'[]$"), headers={"User-Agent": UA, "Accept-Language": "da", "Accept-Encoding": "gzip", **accept})
            with urllib.request.urlopen(req, timeout=45) as r:
                raw = r.read(30_000_000)
                raw = gzip.decompress(raw) if r.headers.get("Content-Encoding") == "gzip" else raw
        except urllib.error.HTTPError as ex:
            return ("død" if ex.code in (404, 410) else "ukendt"), f"HTTP {ex.code}".encode()
        except (OSError, http.client.HTTPException, ValueError) as ex:
            return "ukendt", str(ex)[:120].encode()
        finally:
            lock.seek(0)
            lock.truncate()
            lock.write(str(time.time()))
        tmp = cache.with_suffix(".tmp")
        tmp.write_bytes(raw)
        tmp.replace(cache)
    return "ok", raw


def fetch(url: str) -> tuple[str, str]:
    """(status, tekst) som get, med siden som ren tekst; en tom side er ukendt."""
    status, raw = get(url)
    if status != "ok":
        return status, raw.decode()
    if raw[:5] == b"%PDF-":
        text = subprocess.run(["pdftotext", "-", "-"], input=raw, capture_output=True, check=False).stdout.decode("utf-8", "replace")
    else:
        try:
            page = raw.decode("utf-8")
        except UnicodeDecodeError:
            page = raw.decode("latin-1")
        # Retsinformation skriver linjeskift i felter som JournalNumber som tegnene \ og n; uden mellemrum hænger n'et på det næste ord
        text = html.unescape(re.sub(r"(?s)<(script|style)\b.*?</\1>|<[^>]+>", " ", page)).replace("\\n", " ")
    text = " ".join(text.split())
    return ("ok", text) if text else ("ukendt", "tom side")


def ri_meta(url: str) -> dict:
    """Retsinformations egne metadata for et ELI-dokument; tom, hvis de ikke kan læses eller ikke passer til adressen."""
    status, raw = get(url)
    block = re.search(rb"(?s)<Meta\b.*?</Meta>", raw) if status == "ok" else None
    fields = "DocumentType|Year|Number|DiesSigni|DocumentTitle|PopularTitle|Status|DateOfHistoricMark|Ministry|UniqueDocumentId|DiesEdicti"
    m = dict(re.findall(rf"<({fields})>([^<]*)<", block.group(0).decode("utf-8", "replace"))) if block else {}
    path = re.sub(r"/(pdf|xml|html)$", "", urllib.parse.urlsplit(url).path.rstrip("/"))
    return m if m.get("DiesSigni") and path.endswith(f"/{m.get('Year')}/{m.get('Number')}") else {}


def betegnelse(meta: dict) -> str:
    y, mo, d = meta["DiesSigni"].split("-")
    kind = meta["DocumentType"].split("#")[0].split()[0]
    return f"{DOC_KINDS.get(kind, kind)} nr. {meta['Number']} af {d}/{mo}/{y}"


def ressort(meta: dict, reg: dict) -> str | None:
    """Retsinformations ministerium for et gældende dokument, når feltet med sikkerhed er sat efter regeringsdannelsen: dokumentet er
    udstedt efter den, eller ministeriet fik sit navn ved den og hed noget andet, da dokumentet blev udstedt. Ellers None, for feltet
    på ældre dokumenter er ikke altid ført ajour."""
    m, dato, dannet = meta.get("Ministry"), meta.get("DiesSigni", ""), str(reg.get("regering", {}).get("dannet", ""))
    omdoebt = any(n["navn"] == m and str(p.get("periode", "")).endswith(dannet) and str(p.get("periode", "")).split("–")[0].strip() <= dato
                  for n in reg["nodes"] if n["type"] == "ministerium" for p in n.get("tidligere_navne", []))
    return m if meta.get("Status") == "Valid" and (dato >= dannet or omdoebt) else None


def doktype(meta: dict) -> list[dict]:
    """dokumenttyper.liste for en lov, lovbekendtgørelse eller bekendtgørelse ud fra Retsinformations dokumenttype; ellers tom."""
    kind = (meta.get("DocumentType") or "").split("#")[0].split()
    code = DOC_KINDS.get(kind[0], kind[0]) if kind else ""
    navn = {"LOV": "lov", "LBK": "lovbekendtgørelse", "BEK": "bekendtgørelse"}.get(code)
    return [{"type": navn, "bindende": "bindende"}] if navn else []


def _dato(d: dict) -> datetime.date:
    return datetime.datetime.strptime(d["signatureDate"], "%d/%m/%Y").date()


def tidslinje(meta: dict) -> list[dict]:
    """Retsinformations tidslinje for en lov (hovedlov, ændringslove og lovbekendtgørelser); tom, hvis den ikke kan læses."""
    if not meta.get("UniqueDocumentId"):
        return []
    status, raw = get(f"{RI}/api/document/{meta['UniqueDocumentId']}/timeline")
    try:
        tl = json.loads(raw) if status == "ok" else []
    except ValueError:
        return []
    return tl if isinstance(tl, list) else []


def hovedlove(tl: list[dict]) -> list[dict]:
    """Hovedlovene og lovbekendtgørelserne i en tidslinje, nyeste først."""
    return sorted((d for d in tl if d.get("documentTypeId") == 30 or d.get("isMainLaw")), key=_dato, reverse=True)


def gaeldende(tl: list[dict]) -> dict:
    """Den nyeste ikke-historiske hovedlov eller lovbekendtgørelse i en tidslinje; tom, hvis ingen."""
    return next((d for d in hovedlove(tl) if not d.get("isHistoric")), {})


def henvisninger(meta: dict) -> dict:
    """Retsinformations henvisninger for et dokument som {overskrift: [poster]}; tom, hvis de ikke kan læses."""
    if not meta.get("UniqueDocumentId"):
        return {}
    status, raw = get(f"{RI}/api/document/{meta['UniqueDocumentId']}/references/1")
    try:
        d = json.loads(raw) if status == "ok" else {}
    except ValueError:
        return {}
    grupper = [g for k in ("referenceGroups", "documentLinkGroups") for g in d.get(k) or []] if isinstance(d, dict) else []
    return {g["header"]: g.get("references") or [] for g in grupper if g.get("header")}


NYTEKST = re.compile(r"(?s)<AendringNyTekst\b[^>/]*>.*?</AendringNyTekst>")


def praeambel(xml: str) -> str:
    """Indledningen i et dokuments XML ("I medfør af …") uden fodnoter og på én linje; tom, hvis dokumentet ingen har.
    Den nye tekst, en ændringsforskrift sætter ind i en anden forskrift (AendringNyTekst), er ikke forskriftens egen og er ikke med."""
    led = re.findall(r"(?s)<Indledning\b[^>]*>(.*?)</Indledning>", re.sub(r"(?s)<Nota\b.*?</Nota>", "", NYTEKST.sub("", xml)))
    tekst = re.sub(r"[\u200b-\u200d\u2060\ufeff\u00ad]", "", html.unescape(re.sub(r"<[^>]+>", " ", " ".join(led))))
    return re.sub(r" ([,.;:])", r"\1", " ".join(tekst.split()))


def praeambelhjemmel(praeambel: str) -> list[tuple[str, list[str]]]:
    """[(katalog-id for det citerede dokument, bestemmelser)] fra en præambel "I medfør af § … i lov …, jf. lovbekendtgørelse nr. … af …,
    fastsættes efter bemyndigelse i henhold til § … i bekendtgørelse nr. … af …". En liste af bestemmelser hører til det første dokument,
    der citeres med nummer og dato efter den. Efter "som ændret ved …" og "med de ændringer, der følger af …" nævnes ændringslove, ikke
    hjemmel: dér springes lister over, indtil en lov igen nævnes ved navn eller med nummer, dato og titel ("lov nr. … af … om …"), eller
    teksten begynder forfra med "i medfør af" eller "efter bemyndigelse i henhold til"."""
    ud = []
    for del_ in re.split(r"\b(?:fastsættes|bestemmes)\b", praeambel, maxsplit=1):
        slut, aendring = 0, False
        for m in LISTE.finditer(del_):
            if m.start() < slut:
                continue
            mellem = del_[slut:m.start()]
            aendring = (aendring or "ændr" in mellem) and not re.search(r"bemyndigelse|medfør af", mellem.rpartition("ændr")[2])
            c, naeste = CITAT.search(del_, m.end()), LISTE.search(del_, m.end())
            if not c or (naeste and c.start() > naeste.start()):
                continue
            slut = c.end()
            if c.start() > m.end() or re.match(r" om (?!ændring)", del_[c.end():]):
                aendring = False
            if not aendring:
                ud.append((f"lta-{c[2]}-{c[1]}", [re.sub(r"(?:,|\s|\bog\b|\bsamt\b)+$", "", "§" + b).strip() for b in m[1].split("§")[1:] if b.strip()]))
    return ud


def afloesere(meta: dict) -> list[tuple[str, bool]]:
    """[(adresse, om Retsinformation markerer det som historisk)] for de dokumenter, der kan have afløst et historisk dokument, nyeste først;
    ellers tom. For en hovedlov eller lovbekendtgørelse er det hovedlovene og lovbekendtgørelserne i tidslinjen, for andre dokumenter
    (bekendtgørelse, vejledning, cirkulære) dem med samme titel blandt dem, der har ændret eller ophævet det. Et historisk dokument er kun
    med, når det er nyere."""
    kind = meta.get("DocumentType", "").split("#")[0].split()
    if meta.get("Status") != "Historic" or "Æ" in kind[1:]:
        return []
    if kind and DOC_KINDS.get(kind[0], kind[0]) in ("LBK", "LOV"):
        return [(RI + d["href"], bool(d.get("isHistoric"))) for d in hovedlove(tidslinje(meta)) if not d.get("isHistoric") or str(_dato(d)) > meta["DiesSigni"]]
    samme = [r for r in henvisninger(meta).get(SENERE, []) if norm(r.get("title", "")) == norm(meta.get("DocumentTitle", ""))]
    return [(RI + r["eliPath"], bool(r.get("isHistorical")))
            for r in sorted(samme, key=lambda r: r.get("offentliggoerelsesDato", "").split("-")[::-1], reverse=True)]


def afloeser(meta: dict) -> dict:
    """Metadata (plus eli) for den nyeste version af et historisk dokument, som ikke selv er historisk (afloesere); ellers tom. Den kan være
    udstedt uden at være trådt i kraft."""
    eli = next((eli for eli, historisk in afloesere(meta) if not historisk), "")
    ny_meta = ri_meta(eli) if eli else {}
    return {**ny_meta, "eli": eli} if ny_meta else {}


@functools.cache
def eksport():
    """Modulet corpus/eksport.py, som læser en forskrifts ikrafttrædelsesled af dens egen tekst."""
    spec = importlib.util.spec_from_file_location("eksport", ROOT / "pipeline" / "corpus" / "eksport.py")
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)
    return modul


DEL = re.compile(r"§|\b(?:kapit|kap\.|afsnit|bilag)", re.IGNORECASE)
HELE = re.compile(r"(?:Ikrafttræd[^.,;§]* )?(?:(?:(?:Reglerne|Bestemmelserne) i d|D)(?:enne|ette) |(?=[A-ZÆØÅ]))(?i:bekendtgørelse|lov|anordning|vejledning|(?:cirkulære)?skrivelse"
                  r"|cirkulære|regulativ|reglement|forskrift|instruks|landsplandirektiv|BL)(?:e?[nt])? ")
GRUPPE = re.compile(r"(?:\w+s )?(?:regler|bestemmelser)(?:ne)? om\b", re.IGNORECASE)
INDSKRAENKET = re.compile(r" (?:for|i|på)\b|,? (?:(?:men |dog )?(?:kun|alene)|for så vidt|hvad angår|med hensyn til)\b")


def ikrafttraeden(meta: dict, eli: str) -> dict:
    """Hvornår et dokument træder i kraft efter sin egen tekst: {dag, citat} (sætningen, dagen er læst i) eller {grund}, når dagen ikke kan
    læses; tom for et dokument, der er i kraft, uden at teksten giver den ene dag: en lovbekendtgørelse, som gengiver love, der gælder, og en
    forskrift, hvor hver af flere dage er kommet. Dagen er den for hele dokumentet; et led om en paragraf, et kapitel, et afsnit eller et bilag
    (DEL) tæller ikke. Den skal stå i et led, hvis emne er dokumentet selv (HELE: "Bekendtgørelsen træder i kraft den …"), og som ikke er
    indskrænket bagefter ("for så vidt angår …"; INDSKRAENKET): "Reglerne om gebyr træder i kraft den …" giver ingen dag. "Dagen
    efter bekendtgørelsen i Lovtidende" regnes fra DiesEdicti. Uden for Lovtidende gælder også den dag, dokumentet siger, at det selv har
    virkning fra."""
    if meta["DocumentType"].startswith(("LBK", "Lovbekendtgørelse")):
        return {}
    e, xml, bekendtgjort = eksport(), get(eli)[1].decode("utf-8", "replace"), meta.get("DiesEdicti")
    led = [(dag, minister, virkning) for emne, dag, minister, virkning in e.ikraftled(xml, bekendtgjort) if not DEL.search(emne) and not GRUPPE.match(emne.strip()) and (dag or e.EGET_EMNE.search(emne))]
    dage, virkninger = ({dag for dag, _, v in led if v is virkning} for virkning in (False, True))
    saetninger = [s for enhed in e.saetninger(xml) for s in enhed]
    hele = [(s, m) for s in saetninger if (m := e.IKRAFT.search(s)) and HELE.fullmatch(s[:m.start()]) and m[0].startswith("træder i kraft")
            and not DEL.search(s[:m.start()]) and not INDSKRAENKET.match(s[m.end():])]
    citater = [s for s, m in hele if m[3] or m[4]]
    if not dage and "/eli/lta/" not in eli:
        fund = [(f"{m[3]}-{e.X.MONTHS[m[2]]:02d}-{int(m[1]):02d}", s) for s in saetninger for m in e.EGENVIRKNING.finditer(s)
                if not DEL.search(m[0]) and not INDSKRAENKET.match(s[m.end():])]
        dage, citater = {dag for dag, _ in fund}, [s for _, s in fund]
    if len(dage) == 1 and None not in dage | virkninger and citater and max(dage | virkninger) in dage:
        return {"dag": dage.pop(), "citat": citater[0]}
    if hele and e.i_kraft(xml, str(datetime.date.today()), bekendtgjort):
        return {}
    flere = sorted(filter(None, dage | virkninger))
    return {"grund": "teksten overlader det til en myndighed at fastsætte dagen" if any(minister for _, minister, _ in led)
            else f"teksten nævner flere dage: {', '.join(flere)}" if len(flere) > 1
            else "teksten har en bestemmelse om ikrafttræden, men dagen kan ikke læses" if hele
            else "teksten siger ikke, hvornår hele dokumentet træder i kraft"}


def afloesning(meta: dict, eli: str, foert: dict) -> tuple[dict, dict, dict]:
    """(metadata plus eli for det dokument, der er trådt i kraft i stedet for dokumentet eli; nodens ikraft; det kommende dokument som
    identifikatorer.afloeses_af), hver især tom, når der ikke er et. Kandidaterne (afloesere) læses fra den nyeste til den første, der er i
    kraft; det kommende er det, der træder først i kraft af dem, der ikke er: det nyeste af flere med samme dag, et med en dag før et uden,
    og det ældste, når ingen har en dag, der kan læses. Et historisk dokument tæller kun, når et nyere endnu ikke er i kraft, for markeringen
    sættes, når afløseren udstedes. foert er nodens afloeses_af: det prøves igen, også når Retsinformation ikke længere fører til det, og
    står uændret, når det eller en anden kandidat ikke kan læses. En dag, der er ført med en anden kilde end de to dokumenter (en
    ikrafttrædelsesbekendtgørelse), står ved magt. siden følger noden, til den flyttes; så begynder en ny holdning."""
    i_dag, kommende, kandidater, holdt = str(datetime.date.today()), {}, afloesere(meta), foert
    if foert and all(historisk for _, historisk in kandidater):
        kandidater.insert(0, (foert["eli"], False))
        if (foert_meta := ri_meta(foert["eli"])).get("Status") == "Historic":
            kandidater = [*afloesere(foert_meta), (foert["eli"], True)]
            foert = {**{k: v for k, v in foert.items() if k not in ("dag", "citat")}, "kontrolleret": i_dag,
                     "grund": "dokumentet er selv markeret som historisk, og dets afløser er ikke identificeret"}
    elif foert and foert["eli"] not in [k for k, _ in kandidater]:
        kandidater.append((foert["eli"], ri_meta(foert["eli"]).get("Status") == "Historic"))
    for ny_eli, historisk in kandidater:
        if historisk and not kommende:
            continue
        ny = ri_meta(ny_eli)
        if not ny:
            return {}, {}, foert or kommende
        samme = holdt if holdt.get("eli") == ny_eli else {}
        andre = [k for k in samme.get("kilder", []) if k not in (ny_eli, eli)] if "dag" in samme else []
        laest = {k: samme[k] for k in ("dag", "citat")} if andre else ikrafttraeden(ny, ny_eli)
        if "grund" not in laest and laest.get("dag", "") <= i_dag:
            kommende = kommende and {**kommende, "siden": i_dag}
            return {**ny, "eli": ny_eli}, {**laest, "kilder": [ny_eli, *andre], "sikkerhed": "sandsynlig"} if laest else {}, kommende
        if not historisk and ("dag" not in kommende or laest.get("dag", "9") < kommende["dag"]):
            kommende = {"betegnelse": betegnelse(ny), "eli": ny_eli, **laest, "siden": foert.get("siden", i_dag), "kontrolleret": i_dag,
                        "kilder": [ny_eli, eli, *andre], "sikkerhed": "sandsynlig"}
    return {}, {}, kommende or foert


def numre(tekst: str) -> set[str]:
    """Dokumentnumre nævnt i en tekst: tallet efter "nr." eller efter en dokumenttype som BEK eller VEJ."""
    return set(re.findall(r"(?:\bnr\.?\s*|\b(?:LOV|LBK|BEK|VEJ|CIR|CIS|SKR)\s+)(\d+)", tekst, re.IGNORECASE))


def hedder(navn: str, meta: dict, nummer: bool = True) -> bool:
    """Om et nodenavn svarer til dokumentet hos Retsinformation: ordene dækker titlen eller populærtitlen, eller navnet nævner dokumentets
    nummer. Nummeret tæller kun med nummer=True; vejledningers numre forveksles for let."""
    names = [set(norm(x).split()) - {"bekendtgørelse", "af"} for x in (navn, re.sub(r"\([^)]*\)", " ", navn))]
    titles = [set(norm(meta.get(k, "")).split()) - {"bekendtgørelse", "af"} for k in ("PopularTitle", "DocumentTitle")]
    return nummer and meta.get("Number") in numre(navn) or any(t and len(t & name) >= 0.8 * min(len(t), len(name)) for t in titles for name in names)


def kontekst(citat: str, text: str, pad: int = 300) -> str | None:
    """Sidens egen tekst omkring citatet eller dets første genfundne 5-ords-vindue; None, hvis intet af det står der."""
    w, text = norm(citat).split(), text.replace("\N{SOFT HYPHEN}", "")
    for part in [w] + [w[i:i + 5] for i in range(max(1, len(w) - 4))]:
        m = re.search(r"[\W_]+".join(map(re.escape, part)), text, re.IGNORECASE)
        if m:
            return text[max(0, m.start() - pad):m.end() + pad]
    return None


def paragraf(citat: str, xml: str) -> str | None:
    """Den eller de paragraffer i et dokument fra Retsinformation, citatet står i; None, hvis det også står i titlen eller indledningen."""
    hits = [(quoted(citat, re.sub(r"<[^>]+>", " ", chunk)), i and re.search(r"<Explicatus>\s*([^<]*?)\.?\s*</Explicatus>", chunk))
            for i, chunk in enumerate(re.split(r"(?=<Paragraf\b)", xml))]
    best = max(andel for andel, _ in hits)
    heads = [head.group(1) if head else None for andel, head in hits if andel == best]
    return " / ".join(dict.fromkeys(heads[:3])) if best >= OK and None not in heads else None


def norm(s: str) -> str:
    return " ".join(re.sub(r"[\W_]+", " ", html.unescape(s).replace("\N{SOFT HYPHEN}", "").casefold()).split())


def quoted(citat: str, text: str) -> float:
    """Andel af citatets 5-ords-vinduer, der står på siden (1.0 = ordret)."""
    w, t = norm(citat).split(), f" {norm(text)} "
    sh = [" ".join(w[i:i + 5]) for i in range(max(1, len(w) - 4))]
    return sum(f" {s} " in t for s in sh) / len(sh)


def certainty(belaeg: list, primary: set, pages: dict, must: str = "") -> tuple[str, list, list]:
    """(sikkerhed, kilder, kontrol) for én påstand; døde kilder udgår. must: det domæne, citatet skal stå på."""
    res = []
    for b in belaeg or []:
        status, text = pages[b["url"]]
        res.append({"url": b["url"], "status": status, "andel": round(quoted(b["citat"], text), 2) if status == "ok" else None})
    ok = [r["url"] for r in res if (r["andel"] or 0) >= OK]
    alive = [r["url"] for r in res if r["status"] != "død"]
    sites = {site(u) for u in ok}
    if must in sites if must else sites & primary or len(sites) >= 2:
        s = "verificeret"
    else:
        s = "sandsynlig" if alive else "ukendt"
    return s, list(dict.fromkeys(ok + alive)), res


def spor(b: dict, page: tuple[str, str]) -> dict:
    """Det, kontrollen selv fandt for ét belæg: om citatet står på siden, teksten omkring det og paragraffen."""
    status, text = page
    if status != "ok":
        return {"genfundet": False, "side": status}
    out = {"genfundet": quoted(b["citat"], text) >= OK, "kontekst": kontekst(b["citat"], text)}
    if site(b["url"]) == "retsinformation.dk":
        out["paragraf"] = paragraf(b["citat"], get(b["url"])[1].decode("utf-8", "replace"))
    return {k: v for k, v in out.items() if v is not None}


def rettet(r: dict) -> str:
    """Nøglen for en rettelse i kontroljournalen; et tidligere navn har navnet med, så en node kan få flere."""
    return f"rettelse {r['id']}.{r['felt']}" + (f"[{r['navn']}]" if r["felt"] == "tidligere_navne" else "")


def review(f: dict, pages: dict | None = None) -> list[dict]:
    """Hver påstand som {hvor, paastand, belaeg}; hvor er samme nøgle som i kontroljournalen. Med pages får hvert belæg også spor()."""
    names = {n["id"]: n["navn"] for n in f.get("noder", [])}
    out = []
    for n in f.get("noder", []):
        head = f"{n['navn']} ({n['type']}, ministerium {n['ministerium']})"
        for p in n.get("tidligere_navne", []):
            out.append({"hvor": f"{n['id']}.tidligere_navne[{p['navn']}]", "paastand": f"{head} hed tidligere {p['navn']} ({p.get('periode')})", "belaeg": p["belaeg"]})
        for c in CLAIM_FIELDS:
            if c in n:
                val = json.dumps({k: v for k, v in n[c].items() if k != "belaeg"}, ensure_ascii=False)
                out.append({"hvor": f"{n['id']}.{c}", "paastand": f"{head}: {c} = {val}", "belaeg": n[c]["belaeg"]})
    for e in f.get("kanter", []):
        out.append({"hvor": "kant " + "|".join((e["from"], e["type"], e["to"])), "belaeg": e["belaeg"],
                    "paastand": f"{names.get(e['from'], e['from'])} —{e['type']}→ {names.get(e['to'], e['to'])}: {e['beskrivelse']}"})
    for r in f.get("rettelser", []):
        val = json.dumps({k: v for k, v in r.items() if k not in ("belaeg", "id", "felt")}, ensure_ascii=False)
        out.append({"hvor": rettet(r), "paastand": f"{r['id']}: {r['felt']} = {val}", "belaeg": r["belaeg"]})
    for o in out if pages is not None else []:
        o["belaeg"] = [{**b, **spor(b, pages[b["url"]])} for b in o["belaeg"]]
    return out


def uden_fund(node: dict, felt: str, nodes: list[dict]) -> dict:
    """Påstanden på et felt, ingen har undersøgt på en ny node: den fælles regels værdi, når en regel gælder, ellers en tom påstand."""
    if regel := B.regel_for(node, felt):
        return copy.deepcopy(RULE_TEXT.get(regel) or min((n[felt] for n in nodes if n[felt].get("regel") == regel), key=lambda x: len(x.get("kilder", []))))
    if felt == "licens" and node["type"] in INSTANCE_TYPES:
        return {"tekst": "ikke relevant (instans)", "kilder": [], "sikkerhed": "sandsynlig"}
    return {**copy.deepcopy(EMPTY[felt]), "kilder": [], "sikkerhed": "ukendt"}


def merge(f: dict, reg: dict, pages: dict, primary: set, dom: dict | None = None) -> list:
    """Føj fundets noder, kanter, rettelser og huller til reg; returnér kontroljournalen."""
    journal = []
    omr = f["omraade"]
    cap = {"delvist": "sandsynlig", "baerer-ikke": "ukendt"}

    own = {n["id"]: site(str((n.get("url") or {}).get("vaerdi"))) for n in reg["nodes"] + f.get("noder", [])}

    def claim(where: str, val: dict, *about: str, felt: str = "") -> dict:
        prim = (primary | {own.get(a, "") for a in about}) - SECONDARY - {""}
        s, kilder, res = certainty(val.get("belaeg"), prim, pages, site(str(val.get("vaerdi"))) if felt == "url" else "")
        verdict = (dom or {}).get(where)
        if verdict in cap and (s == "verificeret" or verdict == "baerer-ikke"):
            s = cap[verdict]
        journal.append({"hvor": where, "sikkerhed": s, "dom": verdict, "belaeg": res})
        return {**{k: v for k, v in val.items() if k not in ("belaeg", "id", "felt")}, "kilder": kilder, "sikkerhed": s}

    def from_meta(nid: str, felt: str, val: dict, meta: dict, agent) -> dict:
        journal.append({"hvor": f"{nid}.{felt}", "sikkerhed": "verificeret", "dom": None, "metadata": meta, "agent": agent, "belaeg": []})
        return {**val, "kilder": [own_url[nid]], "sikkerhed": "verificeret"}

    own_url = {}
    ri_min = {}
    rank = ["ukendt", "sandsynlig", "verificeret"]
    for n in f.get("noder", []):
        nid = n["id"]
        own_url[nid] = str((n.get("url") or {}).get("vaerdi"))
        on_ri = n["type"] in RI_TYPES and site(own_url[nid]) == "retsinformation.dk"
        meta = ri_meta(own_url[nid]) if on_ri else {}
        ny = afloeser(meta)
        hist = meta if ny else {}
        if ny:
            own_url[nid], meta = ny["eli"], ny
        ri_min[nid] = ressort(meta, reg)
        named = hedder(n["navn"], meta)
        out = {
            "id": nid, "navn": n["navn"], "type": n["type"], "ministerium": n["ministerium"], "status": n["status"],
            "domaener": list(dict.fromkeys([omr] + n.get("domaener", []))),
            "tidligere_navne": [
                {"navn": p["navn"], "periode": p.get("periode", "ukendt"), "efterfoelger": nid,
                 **claim(f"{nid}.tidligere_navne[{p['navn']}]", {"belaeg": p["belaeg"]}, nid)}
                for p in n.get("tidligere_navne", [])
            ],
        }
        for c in CLAIM_FIELDS:
            if meta and c == "identifikatorer":
                ids = {"eli": own_url[nid], "lovtidende": betegnelse(meta)}
                given = {k: v for k, v in n.get(c, {}).items() if k != "belaeg"}
                ids.update({k: v for k, v in given.items() if k not in ids})
                if hist:
                    ids["katalog_note"] = (f"Den tidligere udgave, {betegnelse(hist)}, er historisk ({hist.get('DateOfHistoricMark', 'dato ukendt')}); "
                                           f"den gældende udgave fremgår af Retsinformation (pr. {datetime.date.today():%d/%m/%Y}).")
                elif meta.get("Status") == "Historic":
                    ids["katalog_note"] = (f"Retsinformation markerer denne version som historisk ({meta.get('DateOfHistoricMark', 'dato ukendt')}); "
                                           f"den gældende afløser er ikke identificeret (pr. {datetime.date.today():%d/%m/%Y}).")
                out[c] = from_meta(nid, c, ids, meta, given)
                if hist:
                    journal[-1]["flyttet_fra"] = f"{betegnelse(hist)} → {betegnelse(meta)} {meta.get('DocumentTitle')}"
            elif meta and named and c == "url":
                out[c] = from_meta(nid, c, {"vaerdi": own_url[nid]}, meta, None)
            elif meta and c == "hjemmel" and n.get(c, {}).get("tekst") == "ikke relevant":
                out[c] = from_meta(nid, c, {"tekst": "ikke relevant"}, meta, None)
            elif c == "dokumenttyper" and c not in n and doktype(meta):
                out[c] = from_meta(nid, c, {"liste": doktype(meta)}, meta, None)
            elif c in n:
                out[c] = {**copy.deepcopy(EMPTY[c]), **claim(f"{nid}.{c}", n[c], nid, felt=c)}
            else:
                out[c] = uden_fund(out, c, reg["nodes"])
        out["krydsref_moenstre"] = n.get("krydsref_moenstre", [])
        if "ingest" in n:
            out["ingest"] = n["ingest"]
        out["note"] = n.get("note", "")
        reg["nodes"].append(out)
    ministre = {n["id"]: n["navn"] for n in reg["nodes"] if n["type"] == "ministerium" and n.get("status") == "aktiv"}
    eksisterende = {(x["from"], x["type"], x["to"]): x for x in reg["edges"]}
    for e in f.get("kanter", []):
        c = claim("kant " + "|".join((e["from"], e["type"], e["to"])), e, e["from"], e["to"])
        m = ri_min.get(e["to"]) if e["type"] == "ressortansvar" else None
        if m and m == ministre.get(e["from"]):
            c["sikkerhed"], c["kilder"] = "verificeret", list(dict.fromkeys([own_url[e["to"]], *c["kilder"]]))
            journal[-1].update(sikkerhed="verificeret", metadata={"Ministry": m})
        elif m in ministre.values() and not any(ministre.get(x["from"]) == m and (x["type"], x["to"]) == ("ressortansvar", e["to"]) for x in f["kanter"]):
            c["sikkerhed"] = min(c["sikkerhed"], "sandsynlig", key=rank.index)
            journal[-1].update(sikkerhed=c["sikkerhed"], konflikt=f"Retsinformation angiver {m} som ministerium for {e['to']}")
        gammel = eksisterende.get((e["from"], e["type"], e["to"]))
        if gammel is None:
            eksisterende[e["from"], e["type"], e["to"]] = {"type": e["type"], "from": e["from"], "to": e["to"], "beskrivelse": e["beskrivelse"],
                                                           "kilder": c["kilder"], "sikkerhed": c["sikkerhed"], "domaener": [omr]}
            reg["edges"].append(eksisterende[e["from"], e["type"], e["to"]])
        elif rank.index(c["sikkerhed"]) > rank.index(gammel["sikkerhed"]):
            journal[-1]["genbelagt"] = f"{gammel['sikkerhed']} → {c['sikkerhed']}"
            gammel.update(sikkerhed=c["sikkerhed"], beskrivelse=e["beskrivelse"], kilder=list(dict.fromkeys(c["kilder"] + gammel["kilder"])))
        else:
            journal[-1]["afvist"] = f"ny sikkerhed {c['sikkerhed']} er ikke højere end den eksisterende {gammel['sikkerhed']}"
    for r in f.get("rettelser", []):
        node = next(n for n in reg["nodes"] if n["id"] == r["id"])
        if r["felt"] == "tidligere_navne":
            anden = next((n["id"] for n in reg["nodes"] if n is not node and any(norm(t["navn"]) == norm(r["navn"]) for t in n.get("tidligere_navne") or [])), None)
            if anden:
                raise SystemExit(f"{rettet(r)}: navnet er allerede et tidligere navn på {anden}; et navn på to noder læses ikke af kataloget")
            ny = {"navn": r["navn"], "periode": r.get("periode", "ukendt"), "efterfoelger": r["id"], **claim(rettet(r), {"belaeg": r["belaeg"]}, r["id"])}
            if norm(r["navn"]) in {norm(x) for x in (node["navn"], *(t["navn"] for t in node.get("tidligere_navne") or []))}:
                journal[-1]["afvist"] = "noden har allerede navnet"
            else:
                node.setdefault("tidligere_navne", []).append(ny)
            continue
        if r["felt"] == "url":
            own[r["id"]] = site(str(r.get("vaerdi")))
        old, new = node[r["felt"]], claim(rettet(r), r, r["id"], felt=r["felt"])
        if rank.index(new["sikkerhed"]) < rank.index(old["sikkerhed"]):
            journal[-1]["afvist"] = f"ny sikkerhed {new['sikkerhed']} er lavere end den eksisterende {old['sikkerhed']}"
            continue
        vals = {k: v for k, v in new.items() if k not in ("kilder", "sikkerhed")}
        same = all(old.get(k) == v for k, v in vals.items())
        kept = {k: v for k, v in old.items() if same or k != "regel"}
        samlet = {**kept, **new, "kilder": list(dict.fromkeys(new["kilder"] + (old["kilder"] if same else [])))}
        node[r["felt"]] = {k: v for k, v in samlet.items() if v is not None}
        ryd(node)
    for h in f.get("huller", []):
        reg["huller"].append({"emne": h["emne"], "type": h["type"], "beskrivelse": h["beskrivelse"], "noder": h.get("noder", []),
                              "kilder": [k for k in h.get("kilder", []) if B.URL_RE.match(str(k))], "domaener": [omr],
                              "oprindelige_emner": [h["emne"]]})
    return journal


def urls(f: dict) -> list[str]:
    out = []

    def walk(x):
        if isinstance(x, dict):
            out.extend(b["url"] for b in x.get("belaeg") or [] if isinstance(b, dict) and "url" in b)
            for v in x.values():
                walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)

    walk(f)
    return list(dict.fromkeys(out))


def hent(f: dict) -> dict:
    pages = {}
    for i, u in enumerate(us := urls(f), 1):
        pages[u] = fetch(u)
        print(f"\r  henter {i}/{len(us)}", end="", file=sys.stderr)
    return pages


def led(felt: str) -> list[str]:
    """Vejen til en skifteposts felt inde i posten; tom, når skiftet gælder hele noden, kanten eller hullet."""
    return [] if felt in ("node", "kant", "hul") else re.findall(r"[^.\[\]]+", felt)


def steder(reg: dict) -> dict[str, dict]:
    """Registerets poster efter det navn, skiftelisten bruger som element."""
    return ({n["id"]: n for n in reg["nodes"]} | {"|".join((e["from"], e["type"], e["to"])): e for e in reg.get("edges", [])}
            | {f"hul: {h['emne']}": h for h in reg.get("huller", [])})


def rummer(har, vaerdi) -> bool:
    """Om registerets værdi har alt det, vaerdi har; et objekt må have flere felter, for en ny post får dem, listen ikke nævner."""
    if isinstance(har, dict) and isinstance(vaerdi, dict):
        return all(k in har and rummer(har[k], v) for k, v in vaerdi.items())
    if isinstance(har, list) and isinstance(vaerdi, list):
        return len(har) == len(vaerdi) and all(map(rummer, har, vaerdi))
    return har == vaerdi


def skiftet(poster: dict[str, dict], s: dict) -> tuple[bool, bool]:
    """(registeret har skiftepostens nu, registeret har dens ret_til); poster er steder(reg)."""
    har = poster.get(s["element"])
    for navn in led(s["felt"]):
        har = dict(enumerate(har)).get(int(navn)) if isinstance(har, list) else (har or {}).get(navn)
    nu = s["nu"]
    return nu == ({k: har.get(k) for k in nu} if isinstance(har, dict) and isinstance(nu, dict) else har), rummer(har, s["ret_til"])


def ventende(reg: dict, skift: list[dict]) -> tuple[dict[str, list[str]], dict[str, list[str]]]:
    """To opslag {node-id eller kant fra|type|til: ["dato felt", ...]} over skiftelistens poster. Første: poster, der ikke er ført ind:
    registry'et har stadig postens nu, eller postens dag er ikke kommet, og registry'et har ikke dens ret_til. Andet: poster, hvis dag er
    kommet, og hvor registry'et hverken har nu eller ret_til, så det ikke kan ses, om de er ført ind. En post, hvor nu og ret_til er ens,
    ændrer intet og tæller ikke; en post om et hul gør heller ikke."""
    poster = steder(reg)
    venter, uvis = collections.defaultdict(list), collections.defaultdict(list)
    for s in skift:
        if s["nu"] == s["ret_til"] or s["element"].startswith("hul:"):
            continue
        er_nu, er_ret_til = skiftet(poster, s)
        if er_nu or not er_ret_til:
            (venter if er_nu or s["dato"] > str(datetime.date.today()) else uvis)[s["element"]].append(f"{s['dato']} {s['felt']}")
    return venter, uvis


def ryd(node: dict) -> None:
    """Fjern nodens ikraft og kommende dokument, når de hører til et andet dokument end det, noden nu peger på (foraeldet)."""
    for *vej, felt in foraeldet(node):
        (node[vej[0]] if vej else node).pop(felt)


def ajour(reg: dict, kataloget: dict | frozenset = frozenset(), skift: list[dict] | tuple = ()) -> list:
    """Slå hver aktiv retsakt op hos Retsinformation. Historiske versioner flyttes til den gældende; nummer, dato, dokumenttype og senere
    ændringer skrives fra kilden; og de ressortansvar-, hjemmel_for- og implementerer_EU-kanter, Retsinformation selv fører mellem
    registry'ets noder, bekræftes eller tilføjes. En node, hvis navn ikke svarer til det dokument, den peger på, røres ikke (titel_afviger).
    Har noden i forvejen en lovtidende-tekst om samme dokument, beholdes teksten og dens sikkerhed; ellers skrives betegnelsen fra kilden.
    Et dokument uden for Lovtidende A får ikke feltet, når noden ikke har det i forvejen.
    Står det gældende dokument i kataloget (kataloget: dets id'er), peger nodens katalog_id på det. En node uden adresse på Retsinformation
    slås op på det dokument, dens katalog_id peger på.
    Et afløsende dokument, der træder i kraft senere end i dag, eller hvis dag ikke kan læses, flyttes noden ikke til: noden holdes på dokumentet i
    kraft, og det kommende noteres i identifikatorer.afloeses_af med dag og citat eller med grunden, den dag, noden har været holdt siden, og
    den dag, det sidst er kontrolleret. Det prøves igen (afloesning), hver gang noden slås op, og journalen slutter med alle, der står i
    registry'et (holdes), også dem på noder, kørslen ikke slog op. En flytning skriver dagen i nodens ikraft; et ikraft, der hører til et andet dokument, fjernes.
    Er kataloget {id: lovfamilie}, læses også præamblen i hver forskrift: en lov eller bekendtgørelse, præamblen nævner som hjemmel, og
    som er en node (samme lovfamilie som nodens katalog_id), får en hjemmel_for-kant, eller kanten bekræftes. En hjemmel_for-kant til
    forskriften fra en node, hvis lovfamilie præamblen ikke nævner, prøves mod lovens tidslinje hos Retsinformation: citerer præamblen en
    version derfra, bekræftes kanten. Ellers står den i journalen med ikke_i_praeamblen; hviler den kun på Retsinformations relation,
    bliver den sandsynlig med beskrivelsen UDEN_FOR, ellers røres den ikke. Retsinformations relationsliste alene hæver ikke en sandsynlig
    hjemmel_for-kant, når forskriftens præambel er læst og ikke nævner nodens lovfamilie (eller noden ingen har), eller når kantens
    beskrivelse har sætningen UDEN_PRAEAMBEL.
    En node, som skift (skiftelistens poster) har en ændring til, der ikke er ført ind, slås ikke op og røres ikke, og det gør dens kanter
    og en kant med sin egen ventende post heller ikke; journalen nævner noden og hver kant, opslaget ellers ville have ændret, med
    venter_paa_skift. En post, hvis dag er kommet, og som
    hverken passer før eller efter ændringen, holder intet tilbage, men journalen nævner den med skift_passer_ikke.
    Returnér journalen over noder og berørte kanter."""
    journal, ri_min, node_af, relationer, citeret, opslag = [], {}, {}, [], {}, {}
    venter, uvis = ventende(reg, skift)
    journal += [{"hvor": "kant " * ("|" in k) + k, "skift_passer_ikke": poster} for k, poster in uvis.items()]

    def kant_venter(fra: str, typ: str, til: str) -> bool:
        poster = [p for k in (f"{fra}|{typ}|{til}", fra, til) for p in venter.get(k, [])]
        j = {"hvor": f"kant {fra}|{typ}|{til}", "venter_paa_skift": poster}
        if poster and j not in journal:
            journal.append(j)
        return bool(poster)

    for n in reg["nodes"]:
        if n["type"] not in RI_TYPES or n["status"] != "aktiv":
            continue
        if n["id"] in venter:
            journal.append({"hvor": n["id"], "venter_paa_skift": venter[n["id"]]})
            continue
        ids = n["identifikatorer"]
        url = str(n["url"].get("vaerdi"))
        found = re.search(r"\b(?:lta|retsinfo|mt)/\d{4}/\d+", f"{ids.get('eli', '')} {url if site(url) == 'retsinformation.dk' else ''} "
                                                              f"{str(n.get('katalog_id') or '').replace('-', '/')}")
        if not found:
            continue
        eli = f"{RI}/eli/{found.group(0)}"
        meta = ri_meta(eli)
        j = {"hvor": f"{n['id']}.identifikatorer", "eli": eli, "status": meta.get("Status", "ulæselig"), "ministerium": meta.get("Ministry")}
        journal.append(j)
        if not meta:
            continue
        if not hedder(n["navn"], meta, nummer=n["type"] in ("lov", "bekendtgørelse")):
            j["titel_afviger"] = meta.get("DocumentTitle")
            continue
        ny, ikraft, kommende = afloesning(meta, eli, ids["afloeses_af"] if "afloeses_af" in ids and ("identifikatorer", "afloeses_af") not in foraeldet(n) else {})
        nu, nu_eli = ny or meta, ny.get("eli", eli)
        ri_min[n["id"]], opslag[n["id"]] = (ressort(nu, reg), nu_eli), nu
        if node_af.setdefault(nu_eli, n["id"]) != n["id"]:
            j["samme_dokument_som"] = node_af[nu_eli]
        gammel = str(ids.get("lovtidende") or "")
        behold = not ny and meta["Number"] in numre(gammel) and gammel != betegnelse(nu)
        nyt = {"eli": nu_eli} if behold or not (gammel or "/eli/lta/" in nu_eli) else {"lovtidende": betegnelse(nu), "eli": nu_eli}
        if gammel and not behold and gammel != betegnelse(nu):
            nyt["lovtidende_tidligere"] = gammel
        if kommende:
            nyt["afloeses_af"] = {**kommende, "kilder": list(dict.fromkeys(nu_eli if k == eli else k for k in kommende["kilder"]))}
        h = henvisninger(nu)
        if h:
            nyt["senere_aendringer"] = [{"betegnelse": r["shortName"].strip(), "eli": RI + r["eliPath"]} for r in h.get(SENERE, [])]
            nyt["aendringer_kontrolleret"] = str(datetime.date.today())
            relationer += [(RI + r["eliPath"], "hjemmel_for", nu_eli, nu_eli) for r in h.get(LOVGIVNING, [])]
            relationer += [(nu_eli, "hjemmel_for", RI + r["eliPath"], nu_eli) for hd, refs in h.items() if hd.startswith("Alle ") and " til denne " in hd for r in refs]
            relationer += [(nu_eli, "implementerer_EU", hd[len(IMPLEMENTERER):].strip(), nu_eli) for hd, refs in h.items()
                           if hd.startswith(IMPLEMENTERER) and any(str(r.get("id")) == nu.get("UniqueDocumentId") for r in refs)]
        if n["type"] != "lov" and isinstance(kataloget, dict):
            citeret[n["id"]] = (nu_eli, praeambelhjemmel(praeambel(get(nu_eli)[1].decode("utf-8", "replace"))))
        aendring = "Æ" in meta.get("DocumentType", "").split("#")[0].split()[1:]
        if ny:
            j["flyttet_til"] = f"{betegnelse(ny)} {ny.get('DocumentTitle')}"
            nyt["katalog_note"] = (f"Den tidligere udgave, {betegnelse(meta)}, er {'historisk (' + meta.get('DateOfHistoricMark', 'dato ukendt') + ')' if meta.get('Status') == 'Historic' else 'afløst'}; "
                                   f"den gældende udgave fremgår af Retsinformation (pr. {datetime.date.today():%d/%m/%Y}).")
            if re.sub(r"/(pdf|xml|html)$", "", url.rstrip("/")) == eli:
                n["url"] = {**n["url"], "vaerdi": ny["eli"], "kilder": list(dict.fromkeys([ny["eli"], *n["url"].get("kilder", [])])), "sikkerhed": "verificeret"}
        elif meta.get("Status") == "Historic" and "katalog_note" not in ids and not aendring and not kommende:
            nyt["katalog_note"] = (f"Retsinformation markerer denne version som historisk ({meta.get('DateOfHistoricMark', 'dato ukendt')}); "
                                   f"den gældende afløser er ikke identificeret (pr. {datetime.date.today():%d/%m/%Y}).")
        n["identifikatorer"] = {**{k: v for k, v in ids.items() if k not in ("kilder", "sikkerhed", "afloeses_af")}, **nyt,
                                "kilder": list(dict.fromkeys([nu_eli, *ids.get("kilder", [])])),
                                "sikkerhed": ids.get("sikkerhed", "ukendt") if behold else "verificeret"}
        if ikraft:
            n["ikraft"] = ikraft
        ryd(n)
        if kommende or "ikraft" in n:
            reg.setdefault("meta", {})["skema"] = "0002"
        kid = "-".join(nu_eli.split("/")[-3:])
        if kid in kataloget and n.get("katalog_id") != kid:
            n["katalog_id"] = j["katalog_id"] = kid
        if n["dokumenttyper"]["sikkerhed"] == "ukendt" and not n["dokumenttyper"].get("liste") and doktype(nu):
            n["dokumenttyper"] = {"liste": doktype(nu), "kilder": [nu_eli], "sikkerhed": "verificeret"}
            j["dokumenttyper"] = n["dokumenttyper"]["liste"][0]["type"]
    ministre = {n["id"]: n["navn"] for n in reg["nodes"] if n["type"] == "ministerium" and n.get("status") == "aktiv"}
    delt = {(ministre.get(e["from"]), e["to"]) for e in reg.get("edges", []) if e["type"] == "ressortansvar"}
    for e in reg.get("edges", []):
        m, kilde = ri_min.get(e["to"], (None, None)) if e["type"] == "ressortansvar" else (None, None)
        hvor = "kant " + "|".join((e["from"], e["type"], e["to"]))
        if m and m == ministre.get(e["from"]) and e["sikkerhed"] != "verificeret":
            if kant_venter(e["from"], e["type"], e["to"]):
                continue
            journal.append({"hvor": hvor, "ministerium": m, "opgraderet_fra": e["sikkerhed"]})
            e["sikkerhed"], e["kilder"] = "verificeret", list(dict.fromkeys([kilde, *e["kilder"]]))
        elif m in ministre.values() and (m, e["to"]) not in delt:
            journal.append({"hvor": hvor, "ministerium": m, "konflikt": f"Retsinformation angiver {m}; registry har {e['from']}"})
    node_af.update({n["identifikatorer"]["celex"]: n["id"] for n in reg["nodes"] if n["type"] == "eu-direktiv" and n["identifikatorer"].get("celex")})
    kanter = {(e["from"], e["type"], e["to"]): e for e in reg.get("edges", [])}
    domaener = {n["id"]: n.get("domaener", []) for n in reg["nodes"]}
    tekst = {"hjemmel_for": RELATION,
             "implementerer_EU": "Retsinformation fører forskriften blandt dem, der implementerer direktivet."}

    def skriv(fra: str, typ: str, til: str, kilde: str, beskrivelse: str, **ekstra) -> None:
        e, hvor = kanter.get((fra, typ, til)), f"kant {fra}|{typ}|{til}"
        if (e is None or e["sikkerhed"] != "verificeret") and kant_venter(fra, typ, til):
            return
        if e is None:
            kanter[fra, typ, til] = {"type": typ, "from": fra, "to": til, "beskrivelse": beskrivelse, "kilder": [kilde], "sikkerhed": "verificeret",
                                     "domaener": domaener[til if typ == "hjemmel_for" else fra]}
            reg["edges"].append(kanter[fra, typ, til])
            journal.append({"hvor": hvor, "ny": True, **ekstra})
        elif e["sikkerhed"] != "verificeret" and e.get("beskrivelse") != UDEN_FOR and UDEN_PRAEAMBEL not in (e.get("beskrivelse") or ""):
            journal.append({"hvor": hvor, "opgraderet_fra": e["sikkerhed"], **ekstra})
            e["sikkerhed"], e["kilder"] = "verificeret", list(dict.fromkeys([kilde, *e["kilder"]]))

    familie = kataloget if isinstance(kataloget, dict) else {}
    i_familie = {familie[n["katalog_id"]]: n["id"] for n in reg["nodes"] if n.get("status") == "aktiv" and n.get("katalog_id") in familie}
    kid = {n["id"]: n.get("katalog_id") for n in reg["nodes"]}

    def ikke_nævnt(fra: str, til: str) -> bool:
        henvist = citeret.get(til, (None, []))[1]
        return bool(henvist) and (familie.get(kid.get(fra)) is None or familie[kid[fra]] not in {familie.get(c) for c, _ in henvist})

    for a, typ, b, kilde in dict.fromkeys(relationer):
        fra, til = node_af.get(a), node_af.get(b)
        if fra and til and fra != til and not (typ == "hjemmel_for" and (fra, typ, til) in kanter and ikke_nævnt(fra, til)):
            skriv(fra, typ, til, kilde, tekst[typ])
    for til, (kilde, henvist) in citeret.items():
        nævnt = {familie.get(c) for c, _ in henvist}
        for e in [e for e in reg["edges"] if henvist and e["type"] == "hjemmel_for" and e["to"] == til
                  and (kid.get(e["from"]) in familie or e.get("beskrivelse") == tekst["hjemmel_for"])]:
            if familie.get(kid.get(e["from"]), "") in nævnt or kant_venter(e["from"], e["type"], til):
                continue
            versioner = {"-".join(str(d.get("href")).split("/")[-3:]) for d in tidslinje(opslag.get(e["from"], {}))}
            i_tidslinjen = list(dict.fromkeys(b for c, bs in henvist if c in versioner for b in bs))
            if i_tidslinjen:
                e["beskrivelse"] = tekst["hjemmel_for"] if e.get("beskrivelse") == UDEN_FOR else e.get("beskrivelse")
                skriv(e["from"], "hjemmel_for", til, kilde, "", praeambel=i_tidslinjen)
                continue
            journal.append({"hvor": "kant " + "|".join((e["from"], e["type"], til)), "ikke_i_praeamblen": sorted(c for c, _ in henvist)})
            if e.get("beskrivelse") == tekst["hjemmel_for"]:
                e["beskrivelse"], e["sikkerhed"], journal[-1]["nedgraderet_fra"] = UDEN_FOR, "sandsynlig", e["sikkerhed"]
        bestemmelser = collections.defaultdict(list)
        for c, b in henvist:
            if i_familie.get(familie.get(c), til) != til:
                bestemmelser[i_familie[familie[c]]] += b
        for fra, b in bestemmelser.items():
            skriv(fra, "hjemmel_for", til, kilde, f"Forskriftens præambel nævner {', '.join(dict.fromkeys(b))} som hjemmel.", praeambel=list(dict.fromkeys(b)))
    for n in reg["nodes"]:
        if h := n["status"] == "aktiv" and (n.get("identifikatorer") or {}).get("afloeses_af"):
            dage = (datetime.date.today() - datetime.date.fromisoformat(h["siden"])).days
            journal.append({"hvor": f"{n['id']}.identifikatorer", "holdes": f"{h['betegnelse']} ({h['eli']}), {'træder i kraft ' + h['dag'] if 'dag' in h else h['grund']}; "
                                                                            f"holdt siden {h['siden']} ({dage} dage), kontrolleret {h['kontrolleret']}"})
    return journal


def rapport(log: list) -> str:
    """Det, ajour skriver ud om sin journal: antal og én linje pr. post, et menneske eller en agent skal se."""
    noder = [j for j in log if not j["hvor"].startswith("kant ")]
    vis = ("venter_paa_skift", "skift_passer_ikke", "flyttet_til", "holdes", "konflikt", "titel_afviger", "samme_dokument_som", "ikke_i_praeamblen")
    return "\n".join(map(str, ({k: sum(j.get("status") == k for j in noder) for k in ("Valid", "Historic", "ulæselig")},
                               {k: sum(k in j for j in log) for k in (*vis, "ny", "opgraderet_fra")},
                               *(f"  {j['hvor']}: {' | '.join(f'{k}: {j[k]}' for k in vis if k in j)}" for j in log if j.keys() & set(vis)))))


def sitemap() -> dict:
    """Skriv Retsinformations sitemap som fortegnelse ({eli, aendret} pr. dokument), og tæl dokumenter pr. samling og de dokumenter i
    Lovtidende A, kataloget mangler, pr. år. Stopper, hvis en side ikke kan hentes, så fortegnelsen aldrig er ufuldstændig."""
    poster = {}
    for side in re.findall(r"<loc>([^<]+)</loc>", get(RI + "/sitemap.xml")[1].decode("utf-8", "replace")):
        status, raw = get(side.replace("https://retsinformation.dk", RI))
        if status != "ok":
            raise SystemExit(f"{side}: {status}")
        poster.update(re.findall(r"<loc>https://(?:www\.)?retsinformation\.dk(/eli/[^<]+)</loc><lastmod>([^<]*)</lastmod>", raw.decode("utf-8", "replace")))
    SITEMAP.write_text("".join(json.dumps({"eli": e, "aendret": a}, ensure_ascii=False) + "\n" for e, a in sorted(poster.items())), encoding="utf-8")
    katalog_ids = {"/eli/" + json.loads(line)["id"].replace("-", "/") for line in (KAT / "retsinformation_lta.jsonl").open(encoding="utf-8")}
    mangler = sorted(e for e in poster if e.startswith("/eli/lta/") and e not in katalog_ids)
    samlinger = sorted({e.split("/")[2] for e in poster})
    return {"dokumenter": len(poster), "pr. samling": {k: sum(e.split("/")[2] == k for e in poster) for k in samlinger},
            "katalogdokumenter uden for sitemap": len(katalog_ids - set(poster)),
            "LTA-dokumenter uden for kataloget": len(mangler), "heraf pr. år": {y: sum(e.split("/")[3] == y for e in mangler) for y in sorted({e.split("/")[3] for e in mangler})[-6:]}}


class Dumper(yaml.SafeDumper if yaml else object):
    def ignore_aliases(self, data) -> bool:
        return True


def udskriv(raw: str, reg: dict) -> str:
    """Registeret som tekst, uden ankre og med kommentarlinjerne øverst i raw."""
    Dumper.add_representer(str, lambda d, s: d.represent_scalar("tag:yaml.org,2002:str", s, style="|" if "\n" in s else None))
    hoved = itertools.takewhile(lambda x: x.startswith("#"), raw.splitlines(True))
    return "".join(hoved) + yaml.dump(reg, Dumper=Dumper, allow_unicode=True, sort_keys=False, width=140, default_flow_style=False)


def erstat(sti: Path, raa: str, tekst: str) -> bool:
    """Skriv tekst i sti gennem en midlertidig fil; False, og intet skrevet, når filen ikke længere har raa, den tekst, den blev læst som."""
    sti = sti.resolve()
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=sti.parent, suffix=".tmp", delete=False) as fh:
        midlertidig = Path(fh.name)
    try:
        midlertidig.write_text(tekst, encoding="utf-8")
        shutil.copymode(sti, midlertidig)
        if sti.read_text(encoding="utf-8") != raa:
            return False
        midlertidig.replace(sti)
    finally:
        midlertidig.unlink(missing_ok=True)
    return True


def gem(raw: str, reg: dict) -> None:
    reg["meta"]["opdateret"] = f"{datetime.date.today()} (fase 7: instanslag uden for de otte domæner, flettet med pipeline/populate.py)"
    reg["meta"]["metode"] = [m for m in reg["meta"]["metode"] if not m.startswith("Fase 7 ")] + [FASE7]
    tekst = udskriv(raw, reg)
    if yaml.load(tekst, Loader=yaml.CSafeLoader) != reg:
        raise SystemExit(f"{REG.name} er ikke skrevet: teksten læses ikke tilbage som det samme register")
    if not erstat(REG, raw, tekst):
        raise SystemExit(f"{REG.name} er ændret, siden den blev læst; intet skrevet")


def apply(paths: list[str]) -> int:
    raw = REG.read_text(encoding="utf-8")
    reg = yaml.load(raw, Loader=yaml.CSafeLoader)
    bad, journaler = 0, {}
    for path in paths:
        f = json.loads(Path(path).read_text(encoding="utf-8"))
        errs = check(f, *index(reg))
        if errs:
            print(f"{path}: {len(errs)} skemafejl, ikke flettet", *errs[:40], sep="\n  ")
            bad += 1
            continue
        pages = hent(f)
        public = [n for n in reg["nodes"] + f.get("noder", [])
                  if n["type"] in PUBLIC or n["type"] in ("dokumentkilde", "praksissamling") and n["ministerium"] != "ingen"]
        own = {site(str((n.get("url") or {}).get("vaerdi"))) for n in public} - {""}
        primary = (PRIMARY | own) - SECONDARY
        domfile = Path(path).with_suffix(".dom.json")
        dom = {d["hvor"]: d["dom"] for d in json.loads(domfile.read_text(encoding="utf-8"))} if domfile.exists() else None
        journal = merge(f, reg, pages, primary, dom)
        journaler[Path(path).with_suffix(".kontrol.json")] = journal
        tal = {s: sum(j["sikkerhed"] == s for j in journal) for s in sorted(CERTAINTY)}
        used = {site(b["url"]) for j in journal for b in j["belaeg"]}
        print(f"\n{path}: {len(f.get('noder', []))} noder, {len(f.get('kanter', []))} kanter, {len(f.get('rettelser', []))} rettelser, {len(f.get('huller', []))} huller; påstande {tal}")
        print(*(f"  {k} {j['hvor']}: {j[k]}\n" for j in journal for k in ("afvist", "genbelagt", "konflikt", "flyttet_fra") if k in j), sep="", end="")
        print(f"  kontrollant: {'ingen dom-fil' if dom is None else {v: sum(j['dom'] == v for j in journal) for v in ('baerer', 'delvist', 'baerer-ikke', None)}}")
        print("  primære domæner brugt:", sorted(used & primary), "\n  øvrige:", sorted(used - primary))
        for j in journal:
            for b in j["belaeg"]:
                if (b["andel"] or 0) < OK:
                    print(f"  ikke genfundet [{b['status']} {b['andel']}] {j['hvor']}: {b['url']}")
    if not journaler:
        return 1
    gem(raw, reg)
    for fil, journal in journaler.items():
        fil.write_text(json.dumps(journal, ensure_ascii=False, indent=1), encoding="utf-8")
    return 1 if bad else 0


def huller(paths: list[str]) -> int:
    raw = REG.read_text(encoding="utf-8")
    reg = yaml.load(raw, Loader=yaml.CSafeLoader)
    ids, edges = index(reg)
    errs, skrevet, total = [], {}, collections.Counter()
    for path in paths:
        p = Path(path)
        stem = p.name.removesuffix(".status.json")
        if stem == p.name:
            errs.append(f"{path}: skal hedde X.status.json")
            continue
        poster = json.loads(p.read_text(encoding="utf-8"))
        fil, egen = p.with_name(stem + ".kontrol.json"), p.with_name(stem + ".huller.kontrol.json")
        if not fil.exists() and any(s.get("paastande") for s in poster):
            errs.append(f"{path}: påstande, men {fil.name} findes ikke")
        verificeret = {j.get("hvor") for j in json.loads(fil.read_text(encoding="utf-8")) if j.get("sikkerhed") == "verificeret" and "afvist" not in j} if fil.exists() else set()
        gyldige = []
        for s in poster:
            if s.get("udfald") not in ("lukket", "delvist", "staar", "foraeldet"):
                errs.append(f"{path}: {s.get('emne')!r}: ukendt udfald {s.get('udfald')!r}")
            elif "ny_type" in s and s["ny_type"] not in HUL_TYPES:
                errs.append(f"{path}: {s.get('emne')!r}: ny_type skal være i {sorted(HUL_TYPES)}")
            elif noter := B.arbejdsnoter(f"{path}: {s.get('emne')!r}: ny_beskrivelse", s.get("ny_beskrivelse")):
                errs += [f"{x}; skriv den i begrundelse" for x in noter]
            else:
                gyldige.append(s)
        tidligere = {j.get("emne"): j for j in json.loads(egen.read_text(encoding="utf-8")) if j.get("resultat") == "fjernet"} if egen.exists() else {}
        journal = []
        for s in gyldige:
            emne = s.get("emne")
            hul = next((h for h in reg["huller"] if h["emne"] == emne), None)
            if hul is None and emne in tidligere:
                journal.append(tidligere[emne])
                continue
            if hul is None:
                errs.append(f"{path}: intet hul med emnet {emne!r}")
                continue
            udfald, paa, grund = s.get("udfald"), s.get("paastande") or [], ""
            ikke = [k for k in paa if k not in verificeret]
            faldt = udfald == "lukket" and not (paa and not ikke)
            if udfald == "lukket" and not faldt:
                resultat = "fjernet"
            elif faldt:
                grund = "ingen påstande" if not paa else "ikke verificeret: " + ", ".join(ikke)
            if udfald == "foraeldet":
                dk = s.get("daekket_af") or []
                mangler = [d for d in dk if d not in ids and tuple(d.split("|")) not in edges]
                resultat = "fjernet" if dk and not mangler else "uaendret"
                grund = "" if resultat == "fjernet" else "daekket_af mangler" if not dk else "findes ikke: " + ", ".join(mangler)
            elif udfald in ("delvist", "staar") or faldt:
                gammel = copy.deepcopy(hul)
                if s.get("ny_beskrivelse"):
                    hul["beskrivelse"] = s["ny_beskrivelse"]
                elif faldt:
                    hul.setdefault("proveniens", []).append({"fil": f"raw/populate/{egen.name}", "tekst": f"Forsøgt lukket {datetime.date.today()}: {len(paa) - len(ikke)} af {len(paa)} påstande blev verificeret."})
                if s.get("ny_type"):
                    hul["type"] = s["ny_type"]
                hul["kilder"] = list(dict.fromkeys([*hul.get("kilder", []), *(k for k in s.get("kilder") or [] if B.URL_RE.match(str(k)))]))
                resultat = "omskrevet" if hul != gammel else "uaendret"
            if resultat == "fjernet":
                reg["huller"] = [h for h in reg["huller"] if h is not hul]
            journal.append({"emne": emne, "udfald": udfald, "resultat": resultat, "grund": grund})
        skrevet[egen] = journal
        tal = collections.Counter(j["resultat"] for j in journal)
        total += tal
        print(f"{path}: " + ", ".join(f"{k} {tal[k]}" for k in ("fjernet", "omskrevet", "uaendret")))
    if errs:
        print(*errs, f"{len(errs)} fejl, intet skrevet", sep="\n  ")
        return 1
    gem(raw, reg)
    for egen, journal in skrevet.items():
        egen.write_text(json.dumps(journal, ensure_ascii=False, indent=1), encoding="utf-8")
    print("i alt: " + ", ".join(f"{k} {total[k]}" for k in ("fjernet", "omskrevet", "uaendret")))
    return 0


def selftest() -> None:
    paastand = {"kilder": [], "sikkerhed": "ukendt"}
    assert not [k for c, felter in VALUE_KEYS.items() for k in felter if k not in PAASTANDE[c].felter]
    assert [x for c in CLAIM_FIELDS for x in fejl(PAASTANDE[c], {**EMPTY[c], **paastand}, c)] == []
    assert [x for *_, regler in REGLER for c, r in regler.items() if r in RULE_TEXT for x in fejl(PAASTANDE[c], RULE_TEXT[r], r)] == []
    global CACHE, REG
    CACHE = Path(tempfile.mkdtemp())

    def offline(*_args, **_kwargs):
        raise AssertionError("selftest må ikke bruge netværk")

    urllib.request.urlopen = offline
    page = "<p>§ 1. Told- og skatte&shy;forvaltningen udøver forvaltningen af lovgivning om skatter og lov om vurdering.</p>"
    q = "Told- og skatteforvaltningen udøver forvaltningen af lovgivning om skatter"
    assert quoted(q, page) == 1.0 and quoted("noget helt andet som slet ikke står på denne side", page) == 0.0
    eli = "https://www.retsinformation.dk/eli/lta/2025/275"
    (CACHE / (hashlib.sha1((eli + "/xml").encode()).hexdigest() + ".raw")).write_bytes(
        "<Dokument><Meta><DocumentType>LBK H#X</DocumentType><DocumentTitle>Bekendtgørelse af sundhedsloven</DocumentTitle><Year>2025</Year>"
        "<DiesSigni>2025-03-12</DiesSigni><Status>Historic</Status><Number>275</Number><JournalNumber>Sundhedsmin.,\\nSundhedsstyrelsen, j.nr. 7</JournalNumber></Meta><Char>§ 1. Tekst</Char></Dokument>".encode())
    assert ri_meta(eli)["Status"] == "Historic" and ri_meta(eli + "/pdf")["Number"] == "275" and "§ 1. Tekst" in fetch(eli)[1]
    assert quoted("Sundhedsstyrelsen, j.nr. 7", fetch(eli)[1]) == 1.0
    law = {"id": "lov-x", "navn": "Sundhedsloven", "type": "lov", "ministerium": "ingen", "status": "aktiv", "url": {"vaerdi": eli, "belaeg": []},
           "identifikatorer": {"lovtidende": "LBK nr. 999 af 01/01/2020", "belaeg": []}}
    lovregler, _, euregler = (regler for *_, regler in REGLER)
    reg0 = {"nodes": [{"id": "t", "type": "lov", **{c: {"regel": r} for c, r in lovregler.items()}}], "edges": [], "huller": []}
    merge({"omraade": "x", "noder": [law]}, reg0, {}, set())
    got = reg0["nodes"][1]
    assert got["identifikatorer"]["lovtidende"] == "LBK nr. 275 af 12/03/2025" and "historisk" in got["identifikatorer"]["katalog_note"]
    assert got["url"] == {"vaerdi": eli, "kilder": [eli], "sikkerhed": "verificeret"} and got["adgang"]["regel"] == lovregler["adgang"]
    assert got["dokumenttyper"] == {"liste": [{"type": "lovbekendtgørelse", "bindende": "bindende"}], "kilder": [eli], "sikkerhed": "verificeret"}
    assert doktype({"DocumentType": "Bekendtgørelse"})[0]["type"] == "bekendtgørelse" and doktype({"DocumentType": "VEJ H#X"}) == doktype({}) == []
    felt = {"Status": "Valid", "Ministry": "X", "DiesSigni": "2026-06-02"}
    nu = {"regering": {"dannet": "2026-06-03"}, "nodes": [{"type": "ministerium", "navn": "X", "tidligere_navne": [{"navn": "Y", "periode": "2011-10 – 2016"}]}]}
    assert ressort(felt, nu) is None and ressort({**felt, "DiesSigni": "2026-06-03"}, nu) == "X" and ressort({**felt, "DiesSigni": "2012-01-01"}, nu) is None
    nu["nodes"][0]["tidligere_navne"].append({"navn": "Z", "periode": "2021-01-21 – 2026-06-03"})
    assert ressort(felt, nu) == "X" and ressort({**felt, "DiesSigni": "2020-01-01"}, nu) is None and ressort({**felt, "Status": "Historic"}, nu) is None
    law.update(id="lov-y", navn="Lov om noget helt andet", opdatering={"versionshistorik": "siden 2014", "belaeg": []})
    merge({"omraade": "x", "noder": [law]}, reg0, {}, set())
    assert reg0["nodes"][2]["url"]["sikkerhed"] == "ukendt"
    assert reg0["nodes"][2]["opdatering"] == {"frekvens": "ukendt", "versionshistorik": "siden 2014", "kilder": [], "sikkerhed": "ukendt"}
    del law["opdatering"]

    reg1 = {"nodes": [{"id": i, "type": t, **{c: {"regel": r, "vaerdier": ["ELI", "HTML", "PDF"], "kilder": [eli], "sikkerhed": "verificeret"} for c, r in regler.items()}}
                      for i, t, regler in (("t", "lov", lovregler), ("u", "eu-direktiv", euregler))], "edges": [], "huller": []}
    nye = [{**law, "id": i, "type": t, "url": {"vaerdi": u, "belaeg": []}} for i, t, u in (
        ("eu-dir-2025-1", "eu-direktiv", "https://eur-lex.europa.eu/eli/dir/2025/1/oj"), ("eu-dom-c-1-25", "eu-afgørelse", "https://eur-lex.europa.eu/x"),
        ("lov-lt", "lov", "https://www.lovtidende.dk/api/pdf/1"))]
    merge({"omraade": "x", "noder": nye}, reg1, {}, set())
    assert [[n[c].get("regel") for c in lovregler] for n in reg1["nodes"][2:]] == [[*euregler.values()], [None, *[*euregler.values()][1:]], [*lovregler.values()]]
    assert B.regelfejl(reg1["nodes"][2:]) == []

    vejl = {"adgang": "retsinformation-adgang-vejledninger", "licens": "ophavsret-9-vejledninger", "opdatering": "retsinformation-opdatering-vejledninger"}
    regv = {"nodes": [{"id": i, "type": "vejledning", **{c: {"regel": r, "kilder": [eli], "sikkerhed": "verificeret"} for c, r in vejl.items()}} for i in ("v1", "v2")],
            "edges": [], "huller": []}
    merge({"omraade": "x", "noder": [{**law, "id": "vejl-x", "type": "vejledning"}]}, regv, {}, set())
    assert {c: regv["nodes"][2][c] for c in vejl} == {c: RULE_TEXT[r] for c, r in vejl.items()}
    assert all((RULE_TEXT[r]["regel"], RULE_TEXT[r]["sikkerhed"]) == (r, "sandsynlig") for r in vejl.values())
    for n in regv["nodes"]:
        n["opdatering"].update(sikkerhed="ukendt", frekvens="løbende")
    egen = [{"id": i, "felt": "opdatering", "frekvens": tekst, "belaeg": []} for i, tekst in (("v1", "udstedt én gang"), ("v2", "løbende"))]
    merge({"omraade": "x", "rettelser": egen}, regv, {}, set())
    assert ["regel" in n["opdatering"] for n in regv["nodes"][:2]] == [False, True]

    def put(target: str, body: str) -> None:
        (CACHE / (hashlib.sha1(target.encode()).hexdigest() + ".raw")).write_bytes(body.encode())

    meta = "<Dokument><Meta><DocumentType>LBK H#X</DocumentType><DocumentTitle>Bekendtgørelse af sundhedsloven</DocumentTitle><Year>{0}</Year>"
    meta += "<DiesSigni>{0}-0{1}-01</DiesSigni><Status>{2}</Status><Number>{1}</Number><Ministry>Sundhedsministeriet</Ministry><UniqueDocumentId>{1}</UniqueDocumentId></Meta>"
    par = "<Paragraf><Explicatus>§ 98.</Explicatus><Char>A-kassens afgørelser kan indbringes for direktøren</Char></Paragraf><Paragraf><Explicatus>§ 99.</Explicatus><Char>Direktørens afgørelser kan indbringes for Ankestyrelsens Beskæftigelsesudvalg inden 4 uger</Char></Paragraf>"
    put(RI + "/eli/lta/2025/7/xml", meta.format(2025, 7, "Historic") + par + "</Dokument>")
    put(RI + "/eli/lta/2026/9/xml", meta.format(2026, 9, "Valid") + "</Dokument>")
    put(RI + "/api/document/7/timeline", json.dumps([
        {"documentTypeId": 30, "isHistoric": True, "signatureDate": "01/07/2025", "href": "/eli/lta/2025/7"},
        {"documentTypeId": 20, "isHistoric": False, "signatureDate": "01/10/2026", "href": "/eli/lta/2026/10"},
        {"documentTypeId": 30, "isHistoric": False, "signatureDate": "01/09/2026", "href": "/eli/lta/2026/9"}]))
    old = RI + "/eli/lta/2025/7"
    reg0["nodes"] += [{"id": m, "type": "ministerium", "status": "aktiv", "navn": navn, "adgang": {}, "licens": {}, "opdatering": {}}
                      for m, navn in (("min-s", "Sundhedsministeriet"), ("min-a", "Andet Ministerium"))]
    law.update(id="lov-z", navn="Sundhedsloven", url={"vaerdi": old, "belaeg": []})
    kanter = [{"from": m, "type": "ressortansvar", "to": "lov-z", "beskrivelse": "x", "belaeg": []} for m in ("min-s", "min-a")]
    j = merge({"omraade": "x", "noder": [law], "kanter": kanter}, reg0, {}, set())
    got = reg0["nodes"][-1]["identifikatorer"]
    assert got["eli"] == RI + "/eli/lta/2026/9" and got["lovtidende"] == "LBK nr. 9 af 01/09/2026" and "LBK nr. 7 af 01/07/2025" in got["katalog_note"]
    assert [e["sikkerhed"] for e in reg0["edges"][-2:]] == ["verificeret", "ukendt"] and not any("konflikt" in x for x in j)
    assert "konflikt" in merge({"omraade": "x", "noder": [{**law, "id": "lov-w"}], "kanter": [{**kanter[1], "to": "lov-w"}]}, reg0, {}, set())[-1]
    kilde = RI + "/eli/retsinfo/2017/1"
    foer = {"id": "min-s", "felt": "tidligere_navne", "navn": "Gammelt Ministerium", "periode": "–2017-01-31", "belaeg": [{"url": kilde, "citat": "sammenlægges Gammelt Ministerium og Sundhedsministeriet"}]}
    assert not check({"omraade": "x", "rettelser": [foer]}, {"min-s": "ministerium"}, set()) and len(check({"omraade": "x", "rettelser": [{**foer, "navn": ""}]}, {"min-s": "ministerium"}, set())) == 1
    mins = next(n for n in reg0["nodes"] if n["id"] == "min-s")
    mins["tidligere_navne"] = []
    j = merge({"omraade": "x", "rettelser": [foer]}, reg0, {kilde: ("ok", "Pr. 1. februar 2017 sammenlægges Gammelt Ministerium og Sundhedsministeriet.")}, PRIMARY)
    assert mins["tidligere_navne"] == [{"navn": "Gammelt Ministerium", "periode": "–2017-01-31", "efterfoelger": "min-s", "kilder": [kilde], "sikkerhed": "verificeret"}]
    assert j[-1]["hvor"] == review({"rettelser": [foer]})[0]["hvor"] == "rettelse min-s.tidligere_navne[Gammelt Ministerium]"
    for igen in (foer, {**foer, "navn": "gammelt  ministerium"}, {**foer, "navn": "Sundhedsministeriet"}):
        j = merge({"omraade": "x", "rettelser": [igen]}, reg0, {kilde: ("ok", "Pr. 1. februar 2017 sammenlægges Gammelt Ministerium og Sundhedsministeriet.")}, PRIMARY)
        assert len(mins["tidligere_navne"]) == 1 and "allerede" in j[-1]["afvist"], igen
    try:
        merge({"omraade": "x", "rettelser": [{**foer, "id": "min-a"}]}, reg0, {}, PRIMARY)
        raise AssertionError("et tidligere navn på en anden node skal stoppe kørslen")
    except SystemExit as ex:
        assert "min-s" in str(ex) and "tidligere_navne" not in next(n for n in reg0["nodes"] if n["id"] == "min-a")
    hit = spor({"url": old, "citat": "afgørelser kan indbringes for Ankestyrelsens Beskæftigelsesudvalg"}, fetch(old))
    assert hit["genfundet"] and hit["paragraf"] == "§ 99" and "§ 99. Direktørens" in hit["kontekst"]
    assert paragraf("denne sætning står ikke i dokumentet overhovedet", par) is None and kontekst("står ikke her", par) is None
    assert paragraf("afgørelser kan indbringes for", par) == "§ 98 / § 99" and paragraf("afgørelser kan indbringes for", "<T>afgørelser kan indbringes for</T>" + par) is None
    gl = {"id": "lov-g", "navn": "Sundhedsloven", "type": "lov", "status": "aktiv", "domaener": ["d"],
          "identifikatorer": {"eli": "eli/lta/2025/7", "lovtidende": "gammel", "kilder": [old], "sikkerhed": "sandsynlig"},
          "url": {"vaerdi": old + "/pdf", "kilder": [], "sikkerhed": "ukendt"}, "dokumenttyper": {"liste": [], "kilder": [], "sikkerhed": "ukendt"}}
    bek = {**copy.deepcopy(gl), "id": "bek-b", "navn": "Noget helt andet", "type": "bekendtgørelse",
           "identifikatorer": {"eli": RI + "/eli/lta/2026/3", "lovtidende": "BEK nr. 3 af 01/03/2026 (i kraft 1/4/2026)", "kilder": [], "sikkerhed": "sandsynlig"}}
    eu = {"id": "eu-dir-2012-34", "type": "eu-direktiv", "status": "aktiv", "identifikatorer": {"celex": "32012L0034"}}
    put(RI + "/eli/lta/2026/3/xml", meta.format(2026, 3, "Valid") + "</Dokument>")
    put(RI + "/api/document/9/references/1", json.dumps({
        "referenceGroups": [{"header": SENERE, "references": [{"shortName": "LOV nr 10 af 01/10/2026 § 2 ", "eliPath": "/eli/lta/2026/10"}]}],
        "documentLinkGroups": [{"header": IMPLEMENTERER + "32012L0034", "references": [{"id": 9}]}, {"header": IMPLEMENTERER + "31999L0001", "references": [{"id": 8}]}]}))
    put(RI + "/api/document/3/references/1", json.dumps({"referenceGroups": [{"header": LOVGIVNING, "references": [{"eliPath": "/eli/lta/2026/9"}]}]}))
    kant = [{"type": "ressortansvar", "from": m, "to": to, "kilder": [], "sikkerhed": "ukendt"} for m, to in (("min-s", "lov-g"), ("min-a", "lov-g"), ("min-a", "lov-k"))]
    ministre = [n for n in reg0["nodes"] if n["type"] == "ministerium"]
    forkert = {**copy.deepcopy(bek), "id": "bek-f", "navn": "Noget helt andet"}
    bek["navn"] = "Bekendtgørelse om noget (BEK nr. 3 af 2026)"
    log = ajour({"nodes": [gl, {**copy.deepcopy(gl), "id": "lov-k"}, {**copy.deepcopy(gl), "id": "lov-h", "status": "ophævet"}, bek, forkert, eu, *ministre], "edges": kant},
                frozenset({"lta-2026-9"}))
    assert gl["katalog_id"] == log[0]["katalog_id"] == "lta-2026-9" and "katalog_id" not in bek and "katalog_id" not in forkert
    assert [j["hvor"] for j in log] == ["lov-g.identifikatorer", "lov-k.identifikatorer", "bek-b.identifikatorer", "bek-f.identifikatorer", "kant min-s|ressortansvar|lov-g",
                                        "kant min-a|ressortansvar|lov-k", "kant lov-g|implementerer_EU|eu-dir-2012-34", "kant lov-g|hjemmel_for|bek-b"]
    assert "LBK nr. 9" in log[0]["flyttet_til"] and log[1]["samme_dokument_som"] == "lov-g" and "titel_afviger" in log[3] and "titel_afviger" not in log[2]
    assert gl["url"]["vaerdi"] == gl["identifikatorer"]["eli"] == RI + "/eli/lta/2026/9" and forkert["identifikatorer"]["sikkerhed"] == "sandsynlig"
    assert "senere_aendringer" not in forkert["identifikatorer"] and gl["identifikatorer"]["lovtidende_tidligere"] == "gammel"
    assert bek["identifikatorer"]["lovtidende"] == "BEK nr. 3 af 01/03/2026 (i kraft 1/4/2026)" and bek["identifikatorer"]["sikkerhed"] == "sandsynlig"
    assert gl["identifikatorer"]["senere_aendringer"] == [{"betegnelse": "LOV nr 10 af 01/10/2026 § 2", "eli": RI + "/eli/lta/2026/10"}]
    assert list(gl["identifikatorer"])[-2:] == ["kilder", "sikkerhed"] and gl["identifikatorer"]["sikkerhed"] == "verificeret" and bek["identifikatorer"]["senere_aendringer"] == []
    assert kant[0]["sikkerhed"] == "verificeret" and kant[0]["kilder"] == [RI + "/eli/lta/2026/9"] and "konflikt" in log[5]
    assert kant[1]["sikkerhed"] == kant[2]["sikkerhed"] == "ukendt" and log[6]["ny"] and kant[3]["to"] == "eu-dir-2012-34"
    assert kant[4] == {"type": "hjemmel_for", "from": "lov-g", "to": "bek-b", "beskrivelse": kant[4]["beskrivelse"], "kilder": [RI + "/eli/lta/2026/3"],
                       "sikkerhed": "verificeret", "domaener": ["d"]}
    put(RI + "/eli/lta/2020/4/xml", meta.format(2020, 4, "Historic").replace("LBK H#X", "BEK H#X") + "</Dokument>")
    put(RI + "/api/document/4/references/1", json.dumps({"referenceGroups": [{"header": SENERE, "references": [
        {"title": "Bekendtgørelse om ændring af sundhedsloven", "eliPath": "/eli/lta/2026/5", "offentliggoerelsesDato": "02-09-2026"},
        {"title": "Bekendtgørelse af sundhedsloven", "eliPath": "/eli/lta/2026/9", "offentliggoerelsesDato": "01-09-2026"},
        {"title": "Bekendtgørelse af sundhedsloven", "eliPath": "/eli/lta/2021/1", "offentliggoerelsesDato": "01-12-2021", "isHistorical": True}]}]}))
    assert afloeser(ri_meta(RI + "/eli/lta/2020/4"))["eli"] == RI + "/eli/lta/2026/9" and henvisninger({}) == {}
    put(RI + "/eli/retsinfo/2020/4/xml", meta.format(2020, 4, "Historic").replace("LBK H#X", "VEJ H#X") + "</Dokument>")
    assert afloeser(ri_meta(RI + "/eli/retsinfo/2020/4"))["eli"] == RI + "/eli/lta/2026/9"
    vej = {"DocumentType": "VEJ#LOKDOK15", "Number": "10226", "DiesSigni": "2019-12-19", "DocumentTitle": "Vejledning om beskyttede naturtyper"}
    assert betegnelse(vej) == "VEJ nr. 10226 af 19/12/2019" and hedder("Habitatvejledningen (VEJ nr. 10226 af 2019)", vej)
    assert not hedder("Habitatvejledningen (VEJ nr. 10226 af 2019)", vej, nummer=False) and hedder("Vejledning om naturtyper (VEJ nr. 1 af 2019)", vej, nummer=False)
    assert gl["identifikatorer"]["kilder"] == [RI + "/eli/lta/2026/9", old] and "LBK nr. 7" in gl["identifikatorer"]["katalog_note"]
    assert gl["dokumenttyper"]["liste"][0]["type"] == "lovbekendtgørelse" and gl["dokumenttyper"]["kilder"] == [RI + "/eli/lta/2026/9"]
    kun_katalog = {**copy.deepcopy(gl), "id": "lov-c", "katalog_id": "lta-2026-9", "url": {"vaerdi": "ikke fundet", "kilder": [], "sikkerhed": "ukendt"},
                   "identifikatorer": {"lovtidende": "LBK nr. 9 af 01/09/2026 med senere ændringer", "kilder": [], "sikkerhed": "sandsynlig"}}
    assert ajour({"nodes": [kun_katalog], "edges": []})[0]["status"] == "Valid" and kun_katalog["identifikatorer"]["eli"] == RI + "/eli/lta/2026/9"
    assert kun_katalog["identifikatorer"]["lovtidende"] == "LBK nr. 9 af 01/09/2026 med senere ændringer" and kun_katalog["identifikatorer"]["sikkerhed"] == "sandsynlig"
    bm = meta.replace("LBK H#X", "BEK H#X").replace("<Status>", "<DiesEdicti>2026-08-02</DiesEdicti><Status>")
    def krop(*led: str) -> str:
        return "".join(f"<Paragraf><Explicatus>§ {9 + nr}.</Explicatus><Stk><Exitus><Linea><Char>{x}</Char></Linea></Exitus></Stk></Paragraf>" for nr, x in enumerate(led)) + "</Dokument>"

    ikr = "Bekendtgørelsen træder i kraft den 1. januar {}."
    gml, nye_, tredje = (RI + f"/eli/lta/{x}" for x in ("2024/2", "2026/8", "2026/18"))
    put(gml + "/xml", bm.format(2024, 2, "Historic") + "</Dokument>")
    def efterfulgt(nr: int, *poster: tuple[str, str, bool]) -> None:
        put(RI + f"/api/document/{nr}/references/1", json.dumps({"referenceGroups": [{"header": SENERE, "references": [
            {"shortName": "BEK", "title": "Bekendtgørelse af sundhedsloven", "eliPath": sti, "offentliggoerelsesDato": dag, "isHistorical": hist} for sti, dag, hist in poster]}]}))

    efterfulgt(2, ("/eli/lta/2026/8", "01-08-2026", False))
    efterfulgt(8)
    efterfulgt(18)
    peger = {**copy.deepcopy(gl), "id": "bek-n", "type": "bekendtgørelse", "url": {"vaerdi": gml, "kilder": [gml], "sikkerhed": "verificeret"},
             "identifikatorer": {"eli": gml, "lovtidende": "BEK nr. 2 af 01/02/2024", "kilder": [gml], "sikkerhed": "verificeret"}}
    i_dag = str(datetime.date.today())

    def koer(node: dict, *led: str, status: str = "Valid", fil: str = nye_) -> tuple[dict, dict, list]:
        """Noden efter en kørsel, hvor den nye bekendtgørelse har leddene; dens afloeses_af; og journalen."""
        put(fil + "/xml", bm.format(*fil.split("/")[-2:], status) + krop(*led))
        n = copy.deepcopy(node)
        r = {"meta": {}, "nodes": [n], "edges": []}
        log = ajour(r)
        assert (r["meta"].get("skema") == "0002") == ("ikraft" in n or "afloeses_af" in n["identifikatorer"]), "meta.skema følger felterne"
        assert not foraeldet(n) and not fejl(PAASTANDE["identifikatorer"], n["identifikatorer"], "ids")
        assert [x["hvor"] for x in log if "holdes" in x] == ["bek-n.identifikatorer"] * ("afloeses_af" in n["identifikatorer"])
        return n, n["identifikatorer"].get("afloeses_af"), log

    venter_n, h, log = koer(peger, ikr.format(2999))
    assert h == {"betegnelse": "BEK nr. 8 af 01/08/2026", "eli": nye_, "dag": "2999-01-01", "citat": ikr.format(2999), "siden": i_dag, "kontrolleret": i_dag,
                 "kilder": [nye_, gml], "sikkerhed": "sandsynlig"}
    assert venter_n["identifikatorer"]["eli"] == venter_n["url"]["vaerdi"] == gml and "flyttet_til" not in log[0] and "2999-01-01" in log[-1]["holdes"]
    assert "katalog_note" not in venter_n["identifikatorer"] and "ikraft" not in venter_n

    ikraft = {"dag": "2020-01-01", "citat": ikr.format(2020), "kilder": [nye_], "sikkerhed": "sandsynlig"}
    for foer in (peger, venter_n, {**peger, "ikraft": {"dag": "2001-01-01", "kilder": [gml], "sikkerhed": "ukendt"}}):
        n, h, log = koer(foer, ikr.format(2020))
        assert "flyttet_til" in log[0] and not h and n["identifikatorer"]["eli"] == n["url"]["vaerdi"] == nye_ and n["ikraft"] == ikraft
    n, _, _ = koer(peger, "Bekendtgørelsen træder i kraft dagen efter bekendtgørelsen i Lovtidende.")
    assert n.get("ikraft", {}).get("dag") == "2026-08-03"

    kap = "Kapitel 3 træder i kraft den 1. januar {}."
    _, h, _ = koer(peger, ikr.format(2998), kap.format(2999))
    assert h["dag"] == "2998-01-01", "et kapitel med sin egen dag skjuler ikke dagen for hele dokumentet"
    for senere in (kap, kap.replace("Kapitel", "Kap."), "Reglerne om gebyr træder i kraft den 1. januar {}.", "Bekendtgørelsens regler om gebyr træder i kraft den 1. januar {}."):
        n, _, _ = koer(peger, ikr.format(2020), senere.format(2999))
        assert n.get("ikraft", {}).get("dag") == "2020-01-01", senere
    _, h, _ = koer(peger, ikr.format(2020), "Reglerne i bekendtgørelsen træder i kraft den 1. januar 2999.")
    assert "flere dage" in h.get("grund", ""), "et led om reglerne i hele dokumentet udskyder dagen"
    _, h, _ = koer(peger, ikr.format(2020), "Bekendtgørelsen om regler om gebyr træder i kraft den 1. januar 2999.")
    assert "flere dage" in h.get("grund", ""), "en titel, der nævner regler om noget, er stadig hele dokumentet"
    assert not foraeldet({"status": "aktiv", "identifikatorer": {"eli": nye_ + "/xml"}, "ikraft": {"kilder": [nye_]}}) and not foraeldet({"status": "aktiv", "identifikatorer": {"eli": nye_}, "ikraft": {"kilder": [nye_ + "/xml"]}}) and foraeldet({"identifikatorer": {"eli": gml}, "ikraft": {"kilder": [nye_ + "/xml"]}})
    gemt, (a, b, c, ordre) = {k: globals()[k] for k in ("afloesere", "ri_meta", "ikrafttraeden")}, (RI + f"/eli/lta/2026/{x}" for x in (90, 91, 92, 93))
    dok = lambda nr, status="Valid": {"DocumentType": "BEK#Bekendtgørelse", "Year": "2026", "Number": str(nr), "DiesSigni": "2026-06-01", "DocumentTitle": "T", "Status": status}
    holdt = {"betegnelse": "BEK nr. 91", "eli": b, "dag": "2020-01-01", "citat": "c", "siden": "2026-12-01", "kontrolleret": "2026-12-01", "kilder": [b, a], "sikkerhed": "sandsynlig"}
    try:
        globals().update(afloesere=lambda m: [(c, False)] if m["Number"] == "90" else [], ri_meta=lambda u: dok(u.rsplit("/", 1)[1]),
                         ikrafttraeden=lambda m, u: {"dag": "2020-01-01" if u == b else "2999-01-01", "citat": "c"})
        ny, ikraft, kommende = afloesning(dok(90, "Historic"), a, holdt)
        assert ny.get("eli") == b and kommende.get("eli") == c, "det førte dokument prøves igen, også når Retsinformation kun fører til et senere"
        globals().update(afloesere=lambda m: [(c, False)] if m["Number"] == "91" else [], ri_meta=lambda u: dok(u.rsplit("/", 1)[1], "Historic" if u == b else "Valid"),
                         ikrafttraeden=lambda m, u: {"grund": "myndighed"} if u == b else {"dag": "2999-01-01", "citat": "c"})
        ny, ikraft, kommende = afloesning(dok(90, "Historic"), a, {**holdt, "kilder": [b, a, ordre]})
        assert ny.get("eli") == b and ikraft.get("dag") == "2020-01-01" and ikraft["kilder"] == [b, ordre] and kommende.get("eli") == c, "en dag med egen kilde står ved magt, når det førte dokument er historisk"
    finally:
        globals().update(gemt)
    idag, maaneder = datetime.date.today(), list(eksport().X.MONTHS)
    n, h, _ = koer(peger, f"Bekendtgørelsen træder i kraft den {idag.day}. {maaneder[idag.month - 1]} {idag.year}.")
    assert n["identifikatorer"]["eli"] == nye_ and not h and n["ikraft"]["dag"] == i_dag, "en dag, der er i dag, er nået"
    for grund, *led in (("fastsætte dagen", "Ministeren fastsætter tidspunktet for bekendtgørelsens ikrafttræden."), ("siger ikke", kap.format(2020)), ("siger ikke",),
                        ("siger ikke", "Med undtagelse af kapitel 3 træder bekendtgørelsen i kraft den 1. januar 2999.", "Reglerne om gebyr træder i kraft den 1. januar 2020."),
                        ("siger ikke", "Kap. 3 træder i kraft den 1. januar 2020."), ("siger ikke", "Bekendtgørelsens regler om gebyr træder i kraft den 1. januar 2020."),
                        ("siger ikke", "Ikrafttræden af bilag 1 til Bekendtgørelsen træder i kraft den 1. januar 2020."),
                        ("siger ikke", "For Bornholm træder bekendtgørelsen i kraft den 1. januar 2020."),
                        ("siger ikke", "Bekendtgørelsen træder i kraft den 1. januar 2020 for så vidt angår tingbogen."),
                        ("flere dage: 2020-01-01, 2999-01-01", ikr.format(2020), "Bekendtgørelsen træder i kraft den 1. januar 2999 for Bornholm."),
                        ("kan ikke læses", "Bekendtgørelsen træder i kraft, når aftalen er indgået.")):
        n, h, log = koer(peger, *led)
        assert h and grund in h["grund"] and "dag" not in h and n["identifikatorer"]["eli"] == gml and grund in log[-1]["holdes"], (grund, led, h)
        assert log[-1]["holdes"] in rapport(log), "kørslen skriver ud, hvad der holdes"
        aeldre = copy.deepcopy(n)
        aeldre["identifikatorer"]["afloeses_af"].update(siden="2026-01-01", kontrolleret="2026-01-02")
        _, h, log = koer(aeldre, *led)
        assert (h["siden"], h["kontrolleret"]) == ("2026-01-01", i_dag) and "holdt siden 2026-01-01" in log[-1]["holdes"]
        efterfulgt(2)
        n, h, _ = koer(aeldre, ikr.format(2020))
        assert n["identifikatorer"]["eli"] == nye_ and not h, "et noteret dokument prøves igen, også når Retsinformation ikke længere fører til det"
        efterfulgt(2, ("/eli/lta/2026/8", "01-08-2026", False))
    n, h, _ = koer({**peger, "ikraft": {**ikraft, "kilder": [gml]}}, ikr.format(2020), "Bekendtgørelsen træder i kraft den 1. januar 2021 for Bornholm.")
    assert n["identifikatorer"]["eli"] == nye_ and not h and "ikraft" not in n, "alle dage er kommet, men der er ikke én"

    haand = copy.deepcopy(aeldre)
    haand["identifikatorer"]["afloeses_af"] = {**{k: v for k, v in aeldre["identifikatorer"]["afloeses_af"].items() if k != "grund"}, "dag": "2020-02-01",
                                               "citat": "Bekendtgørelse nr. 8 af 1. august 2026 sættes i kraft den 1. februar 2020.", "kilder": [nye_, gml, tredje]}
    n, _, _ = koer(haand, "Ministeren fastsætter tidspunktet for bekendtgørelsens ikrafttræden.")
    assert n["ikraft"]["dag"] == "2020-02-01" and n["ikraft"]["kilder"] == [nye_, tredje] and "sættes i kraft" in n["ikraft"]["citat"]
    haand["identifikatorer"]["afloeses_af"]["dag"] = "2999-02-01"
    for foer in (haand, {**haand, "ikraft": {**ikraft, "kilder": [tredje]}}):
        n, h, _ = koer(foer, "Ministeren fastsætter tidspunktet for bekendtgørelsens ikrafttræden.")
        assert h["dag"] == "2999-02-01" and h["siden"] == "2026-01-01" and h["kilder"] == [nye_, gml, tredje] and "ikraft" not in n, "et forældet ikraft koster ikke noden dens noterede dag"

    efterfulgt(2)
    _, h, _ = koer(aeldre, status="Historic")
    assert "markeret som historisk" in h["grund"] and h["kontrolleret"] == i_dag
    put(nye_ + "/xml", "<Dokument/>")
    n = copy.deepcopy(aeldre)
    log = ajour({"meta": {}, "nodes": [n], "edges": []})
    assert n["identifikatorer"]["afloeses_af"] == aeldre["identifikatorer"]["afloeses_af"] and "kontrolleret 2026-01-02" in log[-1]["holdes"], "en side, der ikke kan læses, ophæver intet"
    log = ajour({"nodes": [{**n, "navn": "Noget helt andet"}], "edges": []})
    assert "titel_afviger" in log[0] and "holdes" in log[-1], "en node, kørslen ikke når frem til, nævnes stadig"

    for hist in (False, True):
        efterfulgt(2, ("/eli/lta/2026/8", "01-08-2026", hist), ("/eli/lta/2026/18", "01-12-2026", False))
        koer(peger, ikr.format(2999), fil=tredje)
        n, h, _ = koer(peger, ikr.format(2020), status="Historic" if hist else "Valid")
        assert n["identifikatorer"]["eli"] == nye_ and n["ikraft"]["dag"] == "2020-01-01" and (h["eli"], h["kilder"]) == (tredje, [tredje, nye_]), "det mellemste dokument gælder nu"
        _, h, _ = koer(n, ikr.format(2020))
        assert h["eli"] == tredje, "det kommende dokument på en node, der peger på et gældende, prøves også igen"
        _, h, _ = koer(aeldre, ikr.format(2020), status="Historic" if hist else "Valid")
        assert (h["eli"], h["siden"]) == (tredje, i_dag), "en flytning begynder en ny holdning"
    efterfulgt(2, ("/eli/lta/2026/8", "01-08-2026", False), ("/eli/lta/2026/18", "01-12-2026", False))
    uden_dag = "Ministeren fastsætter tidspunktet for bekendtgørelsens ikrafttræden."
    for nyeste, aeldste, naermest in ((ikr.format(2998), ikr.format(2999), tredje), (ikr.format(2999), ikr.format(2998), nye_), (ikr.format(2999), ikr.format(2999), tredje),
                                      (ikr.format(2999), uden_dag, tredje), (uden_dag, ikr.format(2999), nye_), (uden_dag, uden_dag, nye_)):
        koer(peger, nyeste, fil=tredje)
        n, h, log = koer(peger, aeldste)
        assert h["eli"] == naermest and n["identifikatorer"]["eli"] == gml and naermest in log[-1]["holdes"], (nyeste, aeldste, h)
    koer(peger, ikr.format(2998), fil=tredje)
    _, h, log = koer(aeldre, ikr.format(2999))
    assert (h["eli"], h["siden"]) == (tredje, "2026-01-01") and "holdt siden 2026-01-01" in log[-1]["holdes"], "nyt kommende dokument, samme holdning"
    koer(peger, ikr.format(2999), fil=tredje)
    put(nye_ + "/xml", "<Dokument/>")
    n = copy.deepcopy(haand)
    ajour({"meta": {}, "nodes": [n], "edges": []})
    assert n["identifikatorer"]["afloeses_af"] == haand["identifikatorer"]["afloeses_af"], "et noteret dokument, der ikke kan læses, viger ikke for et andet"
    flyttet = copy.deepcopy(venter_n)
    flyttet["identifikatorer"].update(eli=tredje, lovtidende="BEK nr. 18 af 01/18/2026", kilder=[tredje])
    flyttet["url"]["vaerdi"] = tredje
    n, h, _ = koer(flyttet, ikr.format(2020))
    assert not h and n["identifikatorer"]["eli"] == tredje, "et kommende dokument, der hørte til et andet, flytter ikke noden"
    node = copy.deepcopy({**venter_n, "ikraft": {"dag": "2024-03-01", "kilder": [gml], "sikkerhed": "sandsynlig"}})
    ret = {"id": "bek-n", "felt": "identifikatorer", "belaeg": [{"url": tredje, "citat": "Bekendtgørelsen træder i kraft den 1. januar 2020"}]}
    for eli_, holdt in ((gml, True), (tredje, False)):
        merge({"omraade": "x", "rettelser": [{**ret, "eli": eli_}]}, {"nodes": [node], "edges": [], "huller": []}, {tredje: ("ok", ikr.format(2020))}, PRIMARY)
        assert node["identifikatorer"]["eli"] == eli_ and ("ikraft" in node, "afloeses_af" in node["identifikatorer"]) == (holdt, holdt), "en rettelse til et andet dokument rydder felterne"
    vejl = {"DocumentType": "VEJ#X", "DiesEdicti": ""}
    put(RI + "/eli/retsinfo/2026/8/xml", "<Dokument>" + krop("Vejledningen har virkning fra den 1. januar 2999."))
    assert ikrafttraeden(vejl, RI + "/eli/retsinfo/2026/8") == {"dag": "2999-01-01", "citat": "Vejledningen har virkning fra den 1. januar 2999."}
    for led in ("Denne vejledning har for kapitel 3 og dets bilag virkning og gælder fra den 1. januar 2020.", "Vejledningen gælder fra den 1. januar 2020 for tekstilaffald."):
        put(RI + "/eli/retsinfo/2026/8/xml", "<Dokument>" + krop(led))
        assert "siger ikke" in ikrafttraeden(vejl, RI + "/eli/retsinfo/2026/8").get("grund", ""), led
    put(RI + "/eli/lta/2026/88/xml", "<Dokument>" + krop("Bekendtgørelsen træder i kraft den 1. januar 2999.", "Bekendtgørelsen har virkning fra den 1. juli 2999 og ophæves den 1. januar 3000."))
    assert "kan ikke læses" in ikrafttraeden({"DocumentType": "BEK#X", "DiesEdicti": ""}, RI + "/eli/lta/2026/88").get("grund", ""), "en virkningsdato, der ikke kan læses, giver ingen dag"
    indl = ("<Indledning><Char>I medfør af § 5, stk. 2, i sundhedsloven,</Char><Nota><Char>1) Note.</Char></Nota><Char>jf. lovbekendtgørelse nr. 7 af 1. juli 2025, "
            "og § 3 i lov nr. 44 af 1. april 2020 om pærer fastsættes:</Char></Indledning></Dokument>")
    assert praeambel(indl) == "I medfør af § 5, stk. 2, i sundhedsloven, jf. lovbekendtgørelse nr. 7 af 1. juli 2025, og § 3 i lov nr. 44 af 1. april 2020 om pærer fastsættes:"
    assert praeambelhjemmel(praeambel(indl)) == [("lta-2025-7", ["§ 5, stk. 2"]), ("lta-2020-44", ["§ 3"])] and praeambel("<Dokument/>") == ""
    assert praeambel("<Indledning>I medfør af §\u200d\u200d 84 i lov</Indledning>") == "I medfør af § 84 i lov"
    assert praeambel("<Dokument><AendringNyTekst><Indledning>I medfør af § 4 i lov om æbler</Indledning></AendringNyTekst><AendringNyTekst /></Dokument>") == ""
    pr = ("I medfør af § 9, stk. 3, § 16 C, § 22, og § 30, stk. 2, i vandsektorloven, jf. lovbekendtgørelse nr. 1693 af 16. august 2021, som ændret ved § 1 i lov nr. 668 "
          "af 11. juni 2024 og § 2 i lov nr. 7 af 1. januar 2025, § 3 i lov om fremme af energibesparelser i bygninger, jf. lovbekendtgørelse 1923 af 8. oktober 2021, "
          "og § 5, stk. 1, nr. 2, stk. 2 og 3, og § 6 i lov nr. 61 af 30. januar 2018 om gas fastsættes efter bemyndigelse i henhold til § 4, stk. 1, i bekendtgørelse "
          "nr. 1366 af 28. september 2022 om Energistyrelsens opgaver og beføjelser:")
    assert praeambelhjemmel(pr) == [("lta-2021-1693", ["§ 9, stk. 3", "§ 16 C", "§ 22", "§ 30, stk. 2"]), ("lta-2021-1923", ["§ 3"]),
                                    ("lta-2018-61", ["§ 5, stk. 1, nr. 2, stk. 2 og 3", "§ 6"]), ("lta-2022-1366", ["§ 4, stk. 1"])]
    assert praeambelhjemmel("I medfør af § 22, stk. 2, i lov nr. 1715 af 27. december 2016 om æblenævnet, som ændret ved lov nr. 640 af 11. juni 2024 og § 4 i lov nr. 9 af 2. maj "
                            "2025, § 9, stk. 2, i lov nr. 1658 af 20. december 2016 om pærenævnet, og patentlovens § 7, stk. 2 og 4, jf. lovbekendtgørelse nr. 91 af 28. januar "
                            "2009, fastsættes efter bemyndigelse i henhold til § 31 D, stk. 1:") == [("lta-2016-1715", ["§ 22, stk. 2"]), ("lta-2016-1658", ["§ 9, stk. 2"]),
                                                                                                      ("lta-2009-91", ["§ 7, stk. 2 og 4"])]
    assert praeambelhjemmel("Herved bekendtgøres lov om æbler, jf. lovbekendtgørelse nr. 1 af 1. januar 2020, med de ændringer, der følger af § 2 i lov nr. 5 af 1. maj 2021.") == []
    assert praeambelhjemmel("I medfør af § 54 b, stk 6 og 7, i lov om æbler, jf. lovbekendtgørelse nr. 1529 af 23. november 2015, som ændret ved lov nr. 668 af 6. juni "
                            "2017, og efter bemyndigelse i henhold til § 2, stk. 1, nr. 10, i bekendtgørelse nr. 1137 af 24. september 2015, som ændret ved "
                            "bekendtgørelse nr. 734 af 13. juni 2017, fastsættes:") == [("lta-2015-1529", ["§ 54 b, stk 6 og 7"]), ("lta-2015-1137", ["§ 2, stk. 1, nr. 10"])]
    assert praeambelhjemmel("I medfør af tekstanmærkning nr. 206 ad 23.24.54. til § 23 på finansloven for finansåret 2026 fastsættes:") == []
    assert praeambelhjemmel("I medfør af § 4, stk. 1, i anordning om ikrafttræden for Grønland af lov om æbler, jf. anordningsbekendtgørelse nr. 1674 af 16. december 2015, og § 9 i lov om "
                            "pærer, jf. lovbekendtgørelse nr. nr. 115 af 6. februar 2020, fastsættes:") == [("lta-2015-1674", ["§ 4, stk. 1"]), ("lta-2020-115", ["§ 9"])]
    signal.signal(signal.SIGALRM, lambda *_: (_ for _ in ()).throw(TimeoutError("praeambelhjemmel hænger")))
    signal.alarm(10)
    assert praeambelhjemmel(
        "Herved bekendtgøres lov om folkekirkens økonomi, jf. lovbekendtgørelse nr. 95 af 29. januar 2020, med de ændringer, der følger af lov nr. 2068 af 21. "
        "december 2020 og § 2 i lov nr. 393 af 18. april 2023. Den bekendtgjorte lovtekst vedrørende § 1, stk. 2 og 3, § 4, § 5, stk. 4, nr. 2, 3 og 4, § 5, "
        "stk. 6, § 5, stk. 8, § 5, stk. 9, 1. og 2. pkt., § 6, stk. 1. 3. pkt., § 7, § 7 a, § 7 b, stk. 1 og 2, § 8, stk. 2, § 9, stk. 1, 2. og 3. pkt., § 9, "
        "stk. 2, § 17 c, stk. 8, § 17 d, stk. 1, § 17 d, stk. 2, 1. og 2. pkt., § 17 f, § 17 g, stk. 2, § 17 g, stk. 4, 1. og 2. pkt., § 17 h, stk. 2, 4, 5 og "
        "6, § 17 h, stk. 8, 2. pkt., og § 19, stk. 1, 2., 3. og 4. pkt., træder i kraft den 1. maj 2023, jf. § 4, stk. 1, i lov nr. 393 af 18. april 2023 om "
        "ændring af lov om menighedsråd og lov om folkekirkens økonomi og om ophævelse af lov om forsøg i folkekirken (Udvidelse og forenkling af "
        "samarbejdsmuligheder, øget transparens og fleksibilitet i den lokale økonomistyring m.v. og ophævelse af lov om forsøg i folkekirken). Den "
        "bekendtgjorte lovtekst vedrørende § 23 a, stk. 2, nr. 4, træder i kraft den 1. januar 2024, jf. § 4, stk. 2, i lov nr. 393 af 18. april 2023 om "
        "ændring af lov om menighedsråd og lov om folkekirkens økonomi og om ophævelse af lov om forsøg i folkekirken (Udvidelse og forenkling af "
        "samarbejdsmuligheder, øget transparens og fleksibilitet i den lokale økonomistyring m.v. og ophævelse af lov om forsøg i folkekirken)."
    ) == []
    signal.alarm(0)
    put(RI + "/eli/lta/2026/11/xml", meta.format(2026, 11, "Valid").replace("LBK H#X", "BEK H#X") + indl)
    put(RI + "/api/document/11/references/1", "{}")
    bekp = {**copy.deepcopy(bek), "id": "bek-p", "navn": "Bekendtgørelse om pærer (BEK nr. 11 af 2026)", "identifikatorer": {"eli": RI + "/eli/lta/2026/11", "kilder": [], "sikkerhed": "ukendt"}}
    lovq = {"id": "lov-q", "type": "lov", "status": "ophævet", "katalog_id": "lta-2026-8"}
    put(RI + "/eli/lta/2026/12/xml", meta.format(2026, 12, "Valid") + "</Dokument>")
    put(RI + "/api/document/12/references/1", "{}")
    put(RI + "/api/document/12/timeline", json.dumps([{"href": "/eli/lta/2020/44"}, {"href": "/eli/lta/2026/12"}]))
    lovr = {**copy.deepcopy(kun_katalog), "id": "lov-r", "katalog_id": "lta-2026-12", "identifikatorer": {"kilder": [], "sikkerhed": "sandsynlig"}}
    hjemler = [{"type": "hjemmel_for", "from": "lov-q", "to": "bek-p", "beskrivelse": RELATION, "kilder": [], "sikkerhed": "verificeret"},
               {"type": "hjemmel_for", "from": "lov-r", "to": "bek-p", "beskrivelse": UDEN_FOR, "kilder": [], "sikkerhed": "sandsynlig"}]
    log = ajour({"nodes": [kun_katalog, lovq, lovr, bekp], "edges": hjemler},
                {"lta-2025-7": "lta-2026-9", "lta-2026-9": "lta-2026-9", "lta-2026-8": "lta-2026-8", "lta-2026-11": "lta-2026-11", "lta-2026-12": "lta-2026-12"})
    assert log[-3] == {"hvor": "kant lov-q|hjemmel_for|bek-p", "ikke_i_praeamblen": ["lta-2020-44", "lta-2025-7"], "nedgraderet_fra": "verificeret"}
    assert (hjemler[0]["sikkerhed"], hjemler[0]["beskrivelse"]) == ("sandsynlig", UDEN_FOR)
    skrevet = [{k: v for k, v in x.items() if k != "navn"} for x in (*reg0["nodes"], *reg0["edges"], gl, bek, kun_katalog, lovr, bekp, *kant, *hjemler)]
    assert "historisk" in str(skrevet) and B.arbejdsnoter("skrevet af merge og ajour", skrevet) == [] == B.arbejdsnoter("RULE_TEXT", RULE_TEXT)
    assert log[-2] == {"hvor": "kant lov-r|hjemmel_for|bek-p", "opgraderet_fra": "sandsynlig", "praeambel": ["§ 3"]}
    assert (hjemler[1]["sikkerhed"], hjemler[1]["beskrivelse"], hjemler[1]["kilder"]) == ("verificeret", RELATION, [RI + "/eli/lta/2026/11"])
    assert log[-1] == {"hvor": "kant lov-c|hjemmel_for|bek-p", "ny": True, "praeambel": ["§ 5, stk. 2"]} and hjemler[2]["kilder"] == [RI + "/eli/lta/2026/11"]
    assert hjemler[2]["beskrivelse"] == "Forskriftens præambel nævner § 5, stk. 2 som hjemmel." and len(hjemler) == 3
    put(RI + "/eli/lta/2026/14/xml", meta.format(2026, 14, "Valid").replace("LBK H#X", "BEK H#X") + indl)
    put(RI + "/api/document/14/references/1", json.dumps({"referenceGroups": [{"header": LOVGIVNING, "references": [{"eliPath": "/eli/lta/2026/13"}, {"eliPath": "/eli/lta/2026/9"}]}]}))
    put(RI + "/eli/lta/2026/13/xml", meta.format(2026, 13, "Valid") + "</Dokument>")
    put(RI + "/api/document/13/references/1", "{}")
    bekv = {**copy.deepcopy(bekp), "id": "bek-v", "navn": "Bekendtgørelse om pærer (BEK nr. 14 af 2026)", "identifikatorer": {"eli": RI + "/eli/lta/2026/14", "kilder": [], "sikkerhed": "ukendt"}}
    lovs = {**copy.deepcopy(kun_katalog), "id": "lov-s", "katalog_id": None, "identifikatorer": {"eli": RI + "/eli/lta/2026/13", "kilder": [], "sikkerhed": "sandsynlig"}}
    lovu = {**copy.deepcopy(kun_katalog), "id": "lov-u", "identifikatorer": {"eli": RI + "/eli/lta/2026/9", "kilder": [], "sikkerhed": "sandsynlig"}}
    haand = "Afgjort ved hånd: kun en ændringsbekendtgørelse angiver relationen."
    raekke = [{"type": "hjemmel_for", "from": f, "to": "bek-v", "beskrivelse": haand, "kilder": [], "sikkerhed": "sandsynlig"} for f in ("lov-s", "lov-u")]
    ajour({"nodes": [lovs, lovu, bekv], "edges": raekke}, {"lta-2025-7": "lta-2026-9", "lta-2026-9": "lta-2026-9", "lta-2026-14": "lta-2026-14"})
    put(RI + "/api/document/13/timeline", "[]")
    nye = []
    ajour({"nodes": [lovs, lovu, bekv], "edges": nye}, {"lta-2025-7": "lta-2026-9", "lta-2026-9": "lta-2026-9", "lta-2026-14": "lta-2026-14"})
    assert {e["from"]: (e["sikkerhed"], e["beskrivelse"]) for e in nye} == {"lov-s": ("sandsynlig", UDEN_FOR), "lov-u": ("verificeret", RELATION)}
    assert (raekke[0]["sikkerhed"], raekke[0]["kilder"]) == ("sandsynlig", []) and (raekke[1]["sikkerhed"], raekke[1]["kilder"]) == ("verificeret", [RI + "/eli/lta/2026/14"])
    put(RI + "/eli/retsinfo/2026/6/xml", meta.format(2026, 6, "Valid").replace("LBK H#X", "BEK H#X") + "</Dokument>")
    put(RI + "/api/document/6/references/1", json.dumps({"referenceGroups": [{"header": LOVGIVNING, "references": [{"eliPath": "/eli/lta/2026/9"}]}]}))
    for lovtidende, efter in ({}, None), ({"lovtidende": "gammel"}, "BEK nr. 6 af 01/06/2026"):
        for grund, sikkerhed in (("§ 1. " + UDEN_PRAEAMBEL, "sandsynlig"), ("§ 1.", "verificeret")):
            bekr = {**copy.deepcopy(bekp), "id": "bek-r", "navn": "Forretningsorden (BEK nr. 6 af 2026)",
                    "identifikatorer": {"eli": RI + "/eli/retsinfo/2026/6", **lovtidende, "kilder": [], "sikkerhed": "ukendt"}}
            kant = {"type": "hjemmel_for", "from": "lov-u", "to": "bek-r", "beskrivelse": grund, "kilder": [], "sikkerhed": "sandsynlig"}
            ajour({"nodes": [copy.deepcopy(lovu), bekr], "edges": [kant]}, {"lta-2026-9": "lta-2026-9"})
            assert bekr["identifikatorer"].get("lovtidende") == efter and bekr["identifikatorer"]["sikkerhed"] == "verificeret"
            assert (kant["sikkerhed"], kant["beskrivelse"]) == (sikkerhed, grund)
    lovh = {**copy.deepcopy(kun_katalog), "id": "lov-holdt", "identifikatorer": {"eli": RI + "/eli/lta/2026/99", "kilder": [], "sikkerhed": "sandsynlig"},
            "dokumenttyper": {"liste": [{"type": "lov"}], "kilder": [], "sikkerhed": "ukendt"}}
    lovt = {**copy.deepcopy(lovh), "id": "lov-t", "katalog_id": "lta-2026-12"}
    lovr = {**copy.deepcopy(lovr), "identifikatorer": {"eli": RI + "/eli/lta/2026/12", "kilder": [], "sikkerhed": "sandsynlig"}}
    skift = lambda element, felt, nu, ret_til: {"dato": "2027-01-01", "element": element, "felt": felt, "nu": nu, "ret_til": ret_til}
    eli99, eli9 = RI + "/eli/lta/2026/99", RI + "/eli/lta/2026/9"
    familier = {"lta-2025-7": "lta-2026-9", "lta-2026-9": "lta-2026-9", "lta-2026-11": "lta-2026-11", "lta-2026-12": "lta-2026-12"}
    kant = lambda fra, sikkerhed: {"type": "hjemmel_for", "from": fra, "to": "bek-p", "beskrivelse": RELATION, "kilder": [], "sikkerhed": sikkerhed}
    venter_t = skift("lov-t", "note", None, "ny")
    for post in (skift("lov-holdt", "identifikatorer.eli", eli99, eli9), skift("lov-holdt", "dokumenttyper.liste[0].type", "lov", "lovbekendtgørelse"),
                 skift("lov-holdt", "identifikatorer.journalnr", None, "1")):
        reg2 = {"nodes": copy.deepcopy([lovh, lovt, lovr, bekp]), "edges": [kant("lov-t", "verificeret"), kant("lov-r", "sandsynlig")]}
        foer = copy.deepcopy(reg2)
        log = ajour(reg2, familier, [post, venter_t, skift("lov-r|hjemmel_for|bek-p", "kant", {"beskrivelse": RELATION}, None), skift("hul: x", "hul", {"emne": "x"}, None)])
        assert reg2["nodes"][:2] == foer["nodes"][:2] and reg2["edges"] == foer["edges"] and reg2["nodes"][2] != foer["nodes"][2]
        assert [(j["hvor"], j["venter_paa_skift"]) for j in log if "venter_paa_skift" in j] == [
            ("lov-holdt", [f"2027-01-01 {post['felt']}"]), ("lov-t", ["2027-01-01 note"]), ("kant lov-t|hjemmel_for|bek-p", ["2027-01-01 note"]),
            ("kant lov-r|hjemmel_for|bek-p", ["2027-01-01 kant"]), ("kant lov-holdt|hjemmel_for|bek-p", [f"2027-01-01 {post['felt']}"])]
    reg2 = {"nodes": copy.deepcopy([lovh, bekp]), "edges": []}
    reg2["nodes"][0]["identifikatorer"]["eli"] = eli9
    foert = [skift("lov-holdt", "identifikatorer.eli", eli99, eli9), skift("lov-holdt", "navn", "Sundhedsloven", "Sundhedsloven")]
    log = ajour(reg2, familier, [*foert, skift("lov-holdt|hjemmel_for|bek-p", "kant", None, {"type": "hjemmel_for"})])
    assert log[0]["status"] == "Valid" and [j["hvor"] for j in log if "venter_paa_skift" in j] == ["kant lov-holdt|hjemmel_for|bek-p"] and reg2["edges"] == []
    assert ajour(reg2, familier, foert)[-1]["ny"] and reg2["edges"][0]["from"] == "lov-holdt"
    ny = {"id": "lov-ny", "url": {"vaerdi": eli9, "kilder": [eli9]}, "tidligere_navne": [{"navn": "x"}]}
    ny_post = {**skift("lov-ny", "node", None, ny), "dato": "2026-01-01"}
    ny["type"] = "lov"
    for sikkerhed, note, uvis in (("sandsynlig", "ny", {}), ("sandsynlig", None, {}), (None, None, {"lov-ny": ["2026-01-01 node"]})):
        har = {"id": "lov-ny", "type": "lov", "note": note, "url": {"vaerdi": eli9, "kilder": [eli9] if sikkerhed else [], "sikkerhed": sikkerhed}, "tidligere_navne": [{"navn": "x", "sikkerhed": sikkerhed}]}
        assert ventende({"nodes": [har]}, [ny_post]) == ({}, uvis), "en ført node har felter, listen ikke nævner"
    for dato, felt, holdt, kanter in (("9999-12-31", "venter_paa_skift", True, {}),
                                      ("2026-01-01", "skift_passer_ikke", False, {"kant lov-r|hjemmel_for|bek-p": ["2026-01-01 kant"]})):
        reg2 = {"nodes": copy.deepcopy([lovh]), "edges": [kant("lov-r", "sandsynlig")]}
        reg2["nodes"][0]["identifikatorer"]["eli"] = eli9
        foer = copy.deepcopy(reg2)
        log = ajour(reg2, familier, [{**skift(element, felt_, nu, ret_til), "dato": dato} for element, felt_, nu, ret_til in (
            ("lov-holdt", "navn", "Et ældre navn", "Et nyt navn"), ("lov-holdt", "note", "gammel", lovh.get("note")),
            ("lov-r|hjemmel_for|bek-p", "kant", {"beskrivelse": "§ 1."}, None), ("lov-r|hjemmel_for|bek-p", "kant", None, {"beskrivelse": RELATION}))])
        assert {j["hvor"]: j[felt] for j in log if felt in j} == {"lov-holdt": [f"{dato} navn"], **kanter}
        assert (reg2 == foer) == holdt
    b = [{"url": "https://www.retsinformation.dk/eli/lta/1/1", "citat": q}]
    assert certainty(b, PRIMARY, {b[0]["url"]: ("ok", page)})[0] == "verificeret"
    assert certainty(b, set(), {b[0]["url"]: ("ok", page)})[0] == "sandsynlig"
    assert certainty(b, PRIMARY, {b[0]["url"]: ("ukendt", "HTTP 403")})[0] == "sandsynlig"
    assert certainty(b, PRIMARY, {b[0]["url"]: ("død", "HTTP 404")})[:2] == ("ukendt", [])
    assert certainty(b, PRIMARY, {b[0]["url"]: ("ok", page)}, must="sst.dk")[0] == "sandsynlig"
    ids, edges = index(REG.read_text(encoding="utf-8"))
    assert ids["min-skat-og-vaekst"] == "ministerium" and len(ids) > 600 and len(edges) > 1200
    dup = {"omraade": "x", "noder": [{"id": "sty-ankestyrelsen", "navn": "A", "type": "styrelse", "ministerium": "min-social", "status": "aktiv"}]}
    assert any("findes allerede" in e for e in check(dup, ids, edges))
    wrong = {"omraade": "x", "kanter": [{"from": "sty-ankestyrelsen", "type": "henviser_til", "to": "sty-civilstyrelsen", "beskrivelse": "x", "belaeg": b}]}
    assert any("skal være dokument" in e for e in check(wrong, ids, edges))
    sty = {"id": "sty-ny", "navn": "Ny", "type": "styrelse", "ministerium": "ingen", "status": "aktiv", "note": "Fører tilsyn.", "url": {"vaerdi": "https://ny.dk/pipeline/", "belaeg": b}}
    tilsyn = {"from": "sty-ny", "type": "tilsyn", "to": "sty-ankestyrelsen", "beskrivelse": "§ 1.", "belaeg": [{**b[0], "citat": "ordret citat med node 3 | JGA-1"}]}
    ren = {"omraade": "x", "noter": "Fundet i JGA-205, runde 11.", "noder": [sty], "kanter": [tilsyn], "huller": [{"emne": "Vilkår", "type": "uklart", "beskrivelse": "Ikke fundet."}]}
    assert check(ren, ids, edges) == []
    for galt in ("Set i JGA-205.", "Se raw/populate/x.json.", "Siden har en botmur.", "Har egen node.", "Første note. | Anden note.", "Haiku har klassificeret.", "Regnet af eksport.py."):
        for snavs in ({"noder": [{**sty, "note": galt}]}, {"noder": [{**sty, "url": {**sty["url"], "note": galt}}]}, {"kanter": [{**tilsyn, "beskrivelse": galt}]},
                      {"huller": [{**ren["huller"][0], "beskrivelse": galt}]}, {"huller": [{**ren["huller"][0], "emne": galt}]}):
            assert any("arbejdsnote" in e for e in check({**ren, **snavs}, ids, edges)), (galt, snavs)
    fix = {"omraade": "x", "rettelser": [{"id": "sty-ankestyrelsen", "felt": "url", "vaerdi": "https://ast.dk/", "belaeg": b}]}
    assert check(fix, ids, edges) == [] and check({"omraade": "x", "rettelser": [{"id": "findes-ikke", "felt": "url", "belaeg": b}]}, ids, edges)
    reg = {"nodes": [{"id": "n", "type": "styrelse", "url": {"vaerdi": "ikke fundet", "kilder": [], "sikkerhed": "ukendt"}}], "edges": [], "huller": []}
    u = "https://n.dk/om"
    fix["rettelser"] = [{"id": "n", "felt": "url", "vaerdi": "https://n.dk/", "belaeg": [{"url": u, "citat": q}]}]
    merge(fix, reg, {u: ("ok", page)}, set())
    assert reg["nodes"][0]["url"] == {"vaerdi": "https://n.dk/", "kilder": [u], "sikkerhed": "verificeret"}
    assert merge(fix, reg, {u: ("ok", page)}, set(), {review(fix)[0]["hvor"]: "delvist"})[0]["sikkerhed"] == "sandsynlig"
    reg["nodes"][0]["identifikatorer"] = {"celex": "3", "eli": "https://x.eu/", "kilder": [], "sikkerhed": "ukendt"}
    merge({"omraade": "x", "rettelser": [{"id": "n", "felt": "identifikatorer", "eli": None, "belaeg": [{"url": u, "citat": q}]}]}, reg, {u: ("ok", page)}, set())
    assert reg["nodes"][0]["identifikatorer"] == {"celex": "3", "kilder": [u], "sikkerhed": "verificeret"}, reg["nodes"][0]["identifikatorer"]
    fix["rettelser"][0]["vaerdi"] = "https://andet.dk/"
    assert "afvist" in merge(fix, reg, {u: ("død", "HTTP 404")}, set())[0] and reg["nodes"][0]["url"]["vaerdi"] == "https://n.dk/"
    pu = "https://www.retsinformation.dk/eli/lta/1/1"
    pb = {pu: ("ok", page)}
    reg = {"nodes": [{"id": "a", "type": "styrelse"}, {"id": "b", "type": "styrelse"}], "huller": [],
           "edges": [{"type": "tilsyn", "from": "a", "to": "b", "beskrivelse": "gammel", "kilder": ["https://old.dk/"], "sikkerhed": "sandsynlig", "domaener": ["d"]}]}
    gen = {"omraade": "x", "kanter": [{"from": "a", "type": "tilsyn", "to": "b", "beskrivelse": "ny", "belaeg": [{"url": pu, "citat": q}]}]}
    assert check(gen, {"a": "styrelse", "b": "styrelse"}, {("a", "tilsyn", "b")}) == []
    assert any("to gange" in e for e in check({**gen, "kanter": gen["kanter"] * 2}, {"a": "styrelse", "b": "styrelse"}, set()))
    assert merge(gen, reg, pb, PRIMARY)[0]["genbelagt"] == "sandsynlig → verificeret"
    assert reg["edges"] == [{"type": "tilsyn", "from": "a", "to": "b", "beskrivelse": "ny", "kilder": [pu, "https://old.dk/"], "sikkerhed": "verificeret", "domaener": ["d"]}]
    assert "ikke højere" in merge(gen, reg, pb, PRIMARY)[0]["afvist"] and len(reg["edges"]) == 1 and reg["edges"][0]["kilder"] == [pu, "https://old.dk/"]
    rod, REG = REG, Path(tempfile.mkdtemp()) / "registry.yaml"
    try:
        hul = lambda emne: {"emne": emne, "type": "ingen-api", "beskrivelse": "gammel", "noder": [], "kilder": [], "domaener": ["d"], "oprindelige_emner": [emne]}
        reg = {"meta": {"metode": []}, "nodes": [{"id": "a", "type": "styrelse"}], "edges": [{"type": "tilsyn", "from": "a", "to": "b"}],
               "huller": [hul(e) for e in ("g1", "g2", "g3", "g4")]}
        REG.write_text("#\n#\n" + yaml.dump(reg, allow_unicode=True, sort_keys=False), encoding="utf-8")
        d = REG.parent
        (d / "X.kontrol.json").write_text(json.dumps([{"hvor": "kant a|tilsyn|b", "sikkerhed": "verificeret"}, {"hvor": "a.url", "sikkerhed": "sandsynlig"},
                                                      {"hvor": "a.licens", "sikkerhed": "verificeret", "afvist": "x"}]), encoding="utf-8")
        ny = {"emne": "g4", "udfald": "delvist", "ny_beskrivelse": "ny", "ny_type": "uklart", "kilder": ["https://k.dk/", "ikke en url"]}
        stat = [{"emne": "g1", "udfald": "lukket", "paastande": ["kant a|tilsyn|b"]}, {"emne": "g2", "udfald": "lukket", "paastande": ["kant a|tilsyn|b", "a.url"]},
                {"emne": "g3", "udfald": "foraeldet", "daekket_af": ["a", "a|tilsyn|c"]}, ny]
        (d / "X.status.json").write_text(json.dumps(stat), encoding="utf-8")
        (d / "Z.status.json").write_text(json.dumps([{"emne": "g3", "udfald": "staar"}, {"emne": "findes-ikke", "udfald": "staar"}]), encoding="utf-8")
        (d / "Y.status.json").write_text(json.dumps([{"emne": "g1", "udfald": "lukkt"}, {"emne": "g2", "udfald": "staar", "ny_type": "xx"}, {"emne": "g3", "udfald": "staar", "kilder": None}, {"emne": "g4", "udfald": "lukket", "paastande": ["a.licens"]}]), encoding="utf-8")
        foer = REG.read_text(encoding="utf-8")
        (d / "N.status.json").write_text(json.dumps([{"emne": "g3", "udfald": "staar", "ny_beskrivelse": "Ikke fundet (JGA-205). | Søgt igen i runde 11."}]), encoding="utf-8")
        assert huller([str(d / "N.status.json")]) == 1 and REG.read_text(encoding="utf-8") == foer
        assert huller([str(d / "Y.status.json")]) == 1 and REG.read_text(encoding="utf-8") == foer and not (d / "Y.huller.kontrol.json").exists()
        (d / "Y.status.json").write_text(json.dumps([{"emne": "g3", "udfald": "staar", "kilder": None}]), encoding="utf-8")
        assert huller([str(d / "Y.status.json")]) == 0
        (d / "Y.status.json").write_text(json.dumps([{"emne": "g4", "udfald": "lukket", "paastande": ["a.licens"]}]), encoding="utf-8")
        (d / "Y.kontrol.json").write_text((d / "X.kontrol.json").read_text(encoding="utf-8"), encoding="utf-8")
        assert huller([str(d / "Y.status.json")]) == 0 and any(h["emne"] == "g4" for h in yaml.safe_load(REG.read_text(encoding="utf-8"))["huller"])
        (d / "Y.status.json").unlink()
        delt = ["https://x.dk/"]
        REG.write_text("# 1\n# 2\n# 3\nmeta:\n", encoding="utf-8")
        gem("# 1\n# 2\n# 3\nmeta:\n", {"meta": {"metode": []}, "a": delt, "b": delt})
        gemt = REG.read_text(encoding="utf-8")
        assert gemt.startswith("# 1\n# 2\n# 3\nmeta:\n") and "&id" not in gemt and "*id" not in gemt
        for galt, raa, ord_ in (({"meta": {"metode": []}, "a": "a\x85b\nc"}, gemt, "læses ikke tilbage"),
                                ({"meta": {"metode": []}, "a": "ny"}, "# læst før en anden skrev\n", "ændret, siden den blev læst")):
            try:
                gem(raa, galt)
            except SystemExit as ex:
                assert ord_ in str(ex) and REG.read_text(encoding="utf-8") == gemt and list(REG.parent.glob("*.tmp")) == []
            else:
                raise AssertionError(f"gemt trods fejl: {ord_}")
        REG.write_text(foer, encoding="utf-8")
        assert huller([str(d / "Z.status.json")]) == 1 and REG.read_text(encoding="utf-8") == foer and not (d / "Z.huller.kontrol.json").exists()
        assert huller([str(d / "X.status.json")]) == 0
        got = {h["emne"]: h for h in yaml.safe_load(REG.read_text(encoding="utf-8"))["huller"]}
        assert sorted(got) == ["g2", "g3", "g4"] and got["g2"]["beskrivelse"] == "gammel"
        assert got["g2"]["proveniens"] == [{"fil": "raw/populate/X.huller.kontrol.json", "tekst": f"Forsøgt lukket {datetime.date.today()}: 1 af 2 påstande blev verificeret."}]
        assert got["g3"]["beskrivelse"] == "gammel" and (got["g4"]["beskrivelse"], got["g4"]["type"], got["g4"]["kilder"]) == ("ny", "uklart", ["https://k.dk/"])
        assert got["g4"]["oprindelige_emner"] == ["g4"] and got["g4"]["domaener"] == ["d"]
        assert [(j["emne"], j["resultat"]) for j in json.loads((d / "X.huller.kontrol.json").read_text(encoding="utf-8"))] == [("g1", "fjernet"), ("g2", "omskrevet"), ("g3", "uaendret"), ("g4", "omskrevet")]
        assert "a|tilsyn|c" in json.loads((d / "X.huller.kontrol.json").read_text(encoding="utf-8"))[2]["grund"]
        (d / "X.status.json").write_text(json.dumps(stat[:1]), encoding="utf-8")
        assert huller([str(d / "X.status.json")]) == 0 and json.loads((d / "X.huller.kontrol.json").read_text(encoding="utf-8"))[0]["resultat"] == "fjernet"
    finally:
        REG = rod
    print("selftest ok")


if __name__ == "__main__":
    cmd, args = (sys.argv[1] if len(sys.argv) > 1 else ""), sys.argv[2:]
    if cmd == "selftest":
        selftest()
    elif cmd == "check" and args:
        problems = check(json.loads(Path(args[0]).read_text(encoding="utf-8")), *index(REG.read_text(encoding="utf-8")))
        print(*problems, f"{len(problems)} fejl" if problems else "OK", sep="\n")
        sys.exit(1 if problems else 0)
    elif cmd == "hosts" and args:
        hosts = {urllib.parse.urlsplit(u).hostname for a in args for u in urls(json.loads(Path(a).read_text(encoding="utf-8")))} | {"www.retsinformation.dk"}
        print(json.dumps(sorted(hosts | {h.removeprefix("www.") for h in hosts} | {"www." + h.removeprefix("www.") for h in hosts})))
    elif cmd == "review" and args:
        fund = json.loads(Path(args[0]).read_text(encoding="utf-8"))
        print(json.dumps(review(fund, hent(fund)), ensure_ascii=False, indent=1))
    elif cmd == "lov" and args:
        doc = ri_meta(args[0])
        tl = tidslinje(doc)
        ny = gaeldende(tl)
        nu = (ri_meta(RI + ny["href"]) if ny else {}) or afloeser(doc) or doc
        print(json.dumps({
            "citeret": {"betegnelse": betegnelse(doc), **{k: doc.get(k) for k in ("DocumentTitle", "Status", "DateOfHistoricMark", "Ministry")}} if doc else "ikke fundet",
            "gaeldende": {"betegnelse": betegnelse(nu), "eli": nu.get("eli") or RI + ny.get("href", urllib.parse.urlsplit(args[0]).path), "ministerium": nu.get("Ministry")}
            if nu.get("Status") == "Valid" else "ikke fundet",
            "henvisninger_for_gaeldende": {hd: [f"{r['shortName'].strip()} {RI}{r['eliPath']}" + " (historisk)" * bool(r.get("isHistorical")) for r in refs[:40]]
                                           + [f"... {len(refs) - 40} flere"] * (len(refs) > 40)
                                           for hd, refs in henvisninger(nu).items() if refs and not hd.startswith(IMPLEMENTERER)},
            "implementerer_direktiver": [hd[len(IMPLEMENTERER):].strip() for hd, refs in henvisninger(nu).items()
                                         if hd.startswith(IMPLEMENTERER) and any(str(r.get("id")) == nu.get("UniqueDocumentId") for r in refs)],
        }, ensure_ascii=False, indent=1))
    elif cmd == "tekst" and len(args) == 2:
        status, text = fetch(args[0])
        hits = list(re.finditer(args[1], text, re.IGNORECASE)) if status == "ok" else []
        print(*(text[max(0, m.start() - 300):m.end() + 600] for m in hits[:20]), f"{status}: {len(hits)} træf", sep="\n\n")
    elif cmd == "apply" and args:
        sys.exit(apply(args))
    elif cmd == "huller" and args:
        sys.exit(huller(args))
    elif cmd == "sitemap":
        print(json.dumps(sitemap(), ensure_ascii=False, indent=1))
    elif cmd == "ajour":
        text = REG.read_text(encoding="utf-8")
        registry = yaml.load(text, Loader=yaml.CSafeLoader)
        skift = json.loads(SKIFTELISTE.read_text(encoding="utf-8"))["skift"]
        familie = {}
        for fil in KAT.glob("retsinformation_*.jsonl"):
            with fil.open(encoding="utf-8") as fh:
                familie.update((d["id"], d.get("gaeldende_version") or d.get("nyeste_version_afloeser_mangler") or d["id"]) for d in map(json.loads, fh))
        log = ajour(registry, familie, skift)
        gem(text, registry)
        (ROOT / "raw" / "populate" / f"{datetime.datetime.now():%Y-%m-%dT%H%M}-ajour.kontrol.json").write_text(json.dumps(log, ensure_ascii=False, indent=1), encoding="utf-8")
        print(rapport(log))
    else:
        sys.exit(__doc__)
