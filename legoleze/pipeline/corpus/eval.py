#!/usr/bin/env python3
"""Evalueringssæt for kæderne: et tilfældigt udtag af gældende forskrifter og vejledninger, læst uafhængigt af kataloget.

    python3 eval.py udtag     # trækker de runder, der mangler -> intermediate/eval/udtag.json og én opgave pr. dokument i intermediate/eval/opgaver/<id>.txt
    python3 eval.py saml      # annotatorernes svar (raw/eval/svar-*.json) -> dk-regulering/eval/facit.jsonl, hvert led kontrolleret mod opgaven
    python3 eval.py maal      # katalogets og registry'ets kanter mod facit og stikprøvens domme (stikproeve-domme.jsonl) -> dk-regulering/eval/README.md, intermediate/eval/afvigelser.jsonl, tal på stdout
    python3 eval.py stikproeve  # klage- og tilsynskanter uden for de otte domæner -> dk-regulering/eval/stikproeve.jsonl (skrives kun, når filen mangler)
    python3 eval.py stikproeve domstolsproevelse  # domstolsprøvelseskanter på gældende dokumenter -> dk-regulering/eval/domstolsproevelse-stikproeve.jsonl (kun når filen mangler)
    python3 eval.py selftest

Udtaget er pr. domæne (katalog.SCOPE over retsområdet) et antal gældende danske dokumenter med hentet tekst: hovedbekendtgørelser
med og uden registry-node og vejledninger. RUNDER giver frø og antal pr. runde, og en runde trækker ikke dokumenter fra en tidligere.
Runde 1 er brugt til at finde og rette fejl i udtrækkene; en senere runde er trukket bagefter, og dens første måling gemmes af maal i
dk-regulering/eval/kontrol-<runde>.json, før noget rettes efter den. En opgave er dokumentets indledning og fodnoter og, for en
forskrift, de paragraffer der matcher SOEG (klage og tilsyn), for en vejledning tekstens første BEGYNDELSE tegn. Annotatoren ser hverken
katalog eller registry. Fodnoter og paragraffer står hele. I runde 1-4 blev de først vist klippet ved 3000 og 1500 tegn; de klippede opgaver fik deres fulde tekst 2026-12-25,
og udtaget og de første målinger er uændrede.

saml beholder kun de led, hvis citat står ordret i opgaven, hvis nummer og år står i citatet, og hvis paragraffer står i indledningen;
resten tælles som frafald. dk-regulering/eval/rettelser.json retter facit efter gennemsyn af en afvigelse: {id: {felt: [led], "fjern":
{felt: [dokument eller retsakt]}, "begrundelse": ...}}. Et felt erstattes og kontrolleres på samme måde; fjern tager enkelte led ud.

maal tæller mikro-gennemsnit pr. runde. For vejledninger måles kun genfinding, fordi facit kun dækker tekstens begyndelse. En hjemmelskant rammer, når lovens familie (gældende version) eller den citerede version
er facit-dokumentets; kanter fra dokumenter uden for Lovtidende A (tekstanmærkninger til finansloven) tælles ikke, fordi facit kun har love,
lovbekendtgørelser, bekendtgørelser og anordninger. Paragraffer sammenlignes på paragrafnummer ("§ 6"), kun inden for samme lov: en lov og dens
afløser er samme familie, men to led (eksport.lovled). Klage- og tilsynsmyndigheder slås
op på navn som i læseren (eksport.instansnavne: registry'ets navne og eksport.ALIAS for navne, der ikke står i registry'et, som kommunalbestyrelsen) og domstolene desuden på navnene i eksport.RET
(landsretten), så en ventet anke til landsretten tæller som en manglende kant.

stikproeve trækker med frøet i STIKPROEVE op til det antal klage- og tilsynskanter (metode bestemmelse) fra dokumenter uden for de otte
domæner, hvor udtaget ikke kommer. Hvert led står alene: dokumentet, myndighedens og den afgørende myndigheds navn som i registry'et,
sætningen kanten er læst fra og bestemmelsernes fulde tekst fra tekstlaget. Filen fryses, så domme over den ikke skifter grund.
Dommene står i dk-regulering/eval/stikproeve-domme.jsonl (samme id pr. led; dommerens dom, sætning og grund uændret, gennemsynets dom i feltet
gennemsyn); maal skriver præcisionen pr. kanttype og fejlklasserne (KLASSER) i README.md.

Domstolsprøvelseskanterne (eksport.PROEVELSE) har deres egen stikprøve, domstolsproevelse-stikproeve.jsonl med dommene i domstolsproevelse-stikproeve-domme.jsonl: op til
PROEVE[1] kanter på gældende dokumenter i alle domæner, fordi facit kun har domstolsprøvelse, når en bestemt domstol er nævnt, og da under klage. I målingen pr. forskrift
tæller en domstolsprøvelseskant fra en bestemt domstol derfor som klagekant; kanter fra domstolene under ét tæller ikke, fordi facit ikke kan have dem.

Facit er dokumentets egen tekst, som den er udstedt. Læser kataloget de kanter, et mål sammenligner, af en senere ændringsforskrift, holdes dokumentet ude af målet (arten UDE i afvigelser.jsonl med
ændringsforskriften som led, optalt pr. runde i README.md): hjemmel_for med paragrafnumre og implementerer_EU, når en af kanterne har feltet affattet_ved; klageinstans pr. forskrift med afgørende
myndighed og tilsynsmyndighed pr. forskrift, når en af dem har omdoebt_ved. "hjemmel_for, kun Retsinformations felt" sammenligner kun, hvilke love Retsinformations hjemmelsfelt nævner, og det ændrer en
ændringsforskrift ikke; det mål, målene mod registry'et ("er en node", "klagekant mellem de to noder") og XML-metadata har alle dokumenter med. En titelfodnote, en ændringsforskrift har ophævet
uden at sætte en retsakt i stedet, efterlader ingen kant med feltet; dokumentet holdes da ude af implementerer_EU på katalogpostens felt titelfodnote_affattet_ved (eksport.katalog).
En klageinstans-, tilsyns- eller domstolsprøvelseskant, kataloget har fjernet efter listen over forældede kanter (eksport.ret_foraeldede), står i katalogpostens felt foraeldede_kanter med
ændringsforskriften; dokumentet holdes da ude af klageinstans pr. forskrift eller tilsynsmyndighed pr. forskrift efter kantens type. De kanter er dømt i genfinding.jsonl (målet kant-efter-aendring).
Det, kataloget læser af ændringsforskrifterne, er i stedet bedømt blindt mod de ordrette tekster: dk-regulering/eval/aendringer-domme.jsonl har én dom pr. led (slags omdoebt og laeser: én kant;
indledning og titelfodnote: én forskrift; kant: én ny paragraf på en klageinstans-kant fra en nyhentet forskrifts egen tekst; id, dom, forkerte, mangler, citat, grund, de to dommeres egne domme og gennemsyn på dem, et gennemsyn afgjorde). maal tæller dommene i README.md
(aendringsdomme); den sidste dom pr. slags og id gælder, så en ny dom over et ændret led føjes til som en ny linje med feltet runde. En dom afsagt efter 2026-11-28 har dagen i feltet dato.
Feltet dommer_b_model siger, hvilken model den anden dommer var, når det ikke var sessionens hovedmodel, og rettet, hvad der er rettet efter dommen, uden at leddet er dømt igen.

Genfinding, altså det læseren og registry'et går glip af i gældende ret, står i dk-regulering/eval/genfinding.jsonl: pr. mål én hovedlinje uden id (maal, titel, enhed, note, klasser, fundet og,
for et udtag, population og froe) og én linje pr. dømt led (maal, id, klasse og dommene). Filen er skrevet af engangsskripter ud fra blinde domme; maal regner tallene af den og skriver afsnittet
"Genfinding" i README.md (genfindingsafsnit). Et mål måles om ved at erstatte dets linjer. Et mål, hvis led er trukket pr. lag (hovedets lag: {lag: population}, ledets lag), får en tabel pr. lag og et tal vægtet efter populationen.
En rettelse i rettelser.json med feltet genlaest (dagen) er annotatorens nye svar på en opgave, der først var klippet, ikke et gennemsyn af en afvigelse.
"""
from __future__ import annotations

import collections
import gzip
import json
import math
import random
import re
import sys
import tempfile
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import eksport as E
import tekst as T

EVAL, UD, SVAR = E.L / "intermediate" / "eval", E.L / "dk-regulering" / "eval", E.L / "raw" / "eval"
RUNDER = ((20261115, {"forskrift-registry": 5, "forskrift": 7, "vejledning": 3}), (20261116, {"forskrift-registry": 3, "forskrift": 5, "vejledning": 2}),
          (20261117, {"forskrift-registry": 2, "forskrift": 4, "lov": 3}), (20261118, {"forskrift-registry": 2, "forskrift": 4, "lov": 3}))
VEJLEDNING = "vejledning → retsakt"
UDE = "holdt ude"
AENDRING = {"omdoebt": ("navneskift, gennemgående eller i nævnte paragraffer", "kanter"), "indledning": ("ny eller ændret indledning", "forskrifter"), "titelfodnote": ("ny, ændret eller ophævet titelfodnote", "forskrifter"),
            "laeser": ("læserens rettelser 2026-11-27 (JGA-201 og JGA-203) og 2026-12-20 (JGA-554)", "kanter"), "kant": ("ny paragraf på en klageinstans-kant fra en nyhentet forskrifts egen tekst (JGA-300 og JGA-563)", "paragraffer")}
SOEG = re.compile(r"klage|indbring|\banke|tilsyn|\bkontrol|\bpåse", re.IGNORECASE)  # runde 1 og 2 blev trukket med "kontrolmyndighed" i stedet for "kontrol", runde 1-3 uden "påse"
BEGYNDELSE = 10000
EU = {"direktiv": "dir", "forordning": "reg", "afgørelse": "dec", "beslutning": "dec"}
FELTER = ("hjemmel", "eu", "klage", "tilsyn", "henviser")
STIKPROEVE = (20261121, 100)
PROEVE = (20261124, 100)


def gruppe(d: dict, t: dict) -> str | None:
    if d["status"]["vaerdi"] != "gældende" or not t.get("n_tegn") or d.get("territorium", "DK") != "DK":
        return None
    if d["id"].startswith("lta-") and d["type"] == "bekendtgørelse" and d.get("dokumentrolle") == "hoved":
        return "forskrift-registry" if d.get("registry_ids") else "forskrift"
    if d["id"].startswith("lta-") and d["type"] in E.LOVE and d.get("dokumentrolle") == "hoved":
        return "lov"
    return "vejledning" if d["type"] == "vejledning" else None


def udtag(poster: list[tuple[dict, dict]], n: dict, froe: int) -> dict:
    """{"domæne/gruppe": katalog-id'er}; hele puljen, når den er mindre end antallet."""
    puljer = collections.defaultdict(list)
    for d, t in poster:
        if (g := gruppe(d, t)) and (dom := E.K.SCOPE.get(d.get("retsomraade"))):
            puljer[f"{dom}/{g}"].append(d["id"])
    r = random.Random(froe)
    return {k: sorted(r.sample(sorted(ids), min(n[k.rpartition("/")[2]], len(ids)))) for k, ids in sorted(puljer.items()) if n.get(k.rpartition("/")[2])}


def flad(s: str) -> str:
    return " ".join(re.sub(r"[\u200b-\u200d\u2060\ufeff\u00ad]", "", s).split())


def opgave(d: dict, xml: str, vejledning: bool) -> str:
    u = T.udtraek(xml)
    dele = [f"ID: {d['id']}\nTITEL: {d['navn']}\nTYPE: {d['type']}", "== INDLEDNING ==\n" + (u.get("praeambel") or "(ingen)"),
            "== FODNOTER ==\n" + ("\n".join(u.get("noter", [])) or "(ingen)")]
    if vejledning:
        dele.append(f"== TEKSTENS BEGYNDELSE (første {BEGYNDELSE} tegn) ==\n" + T.tekst(xml)[:BEGYNDELSE])
    else:
        fund = [f"[{p or 'uden betegnelse'}] {flad(t)}" for p, t in T.afsnit(xml) if SOEG.search(t)]
        dele.append("== BESTEMMELSER OM KLAGE OG TILSYN ==\n" + ("\n".join(fund) or "(ingen)"))
    return "\n\n".join(dele) + "\n"


def poster() -> tuple[dict, dict]:
    tx = {r["id"]: r for r in map(json.loads, (E.KAT / "tekst.jsonl").open(encoding="utf-8"))}
    docs = {}
    for s in ("lta", *E.ANDRE):
        with (E.KAT / f"retsinformation_{s}.jsonl").open(encoding="utf-8") as f:
            docs.update((d["id"], d) for d in map(json.loads, f))
    return docs, tx


def runder() -> list[dict]:
    return json.loads(f.read_text(encoding="utf-8")) if (f := EVAL / "udtag.json").exists() else []


def skriv_udtag() -> dict:
    docs, tx = poster()
    trukket = runder()
    (EVAL / "opgaver").mkdir(parents=True, exist_ok=True)
    for froe, n in RUNDER[len(trukket):]:
        brugt = {i for r in trukket for ids in r["udtag"].values() for i in ids}
        valgt = udtag([(docs[i], t) for i, t in tx.items() if i not in brugt], n, froe)
        for k, ids in valgt.items():
            for i in ids:
                (EVAL / "opgaver" / f"{i}.txt").write_text(opgave(docs[i], gzip.decompress(T.sti(i).read_bytes()).decode("utf-8", "replace"), k.endswith("vejledning")), encoding="utf-8")
        trukket.append({"froe": froe, "pr_domaene": n, "udtag": valgt})
    (EVAL / "udtag.json").write_text(json.dumps(trukket, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return {f"runde {n}": sum(map(len, r["udtag"].values())) for n, r in enumerate(trukket, 1)}


def paragraf(b: str) -> str | None:
    m = re.match(r"§§?\s*(\d+)(?:\s?([a-zæøåA-ZÆØÅ])\b)?", b.strip())
    return f"§ {m[1]}{' ' + m[2].lower() if m[2] else ''}" if m else None


def kontrol(svar: dict, opg: str) -> tuple[dict, int]:
    """Svaret med de led, der kan genfindes i opgaven, omsat til katalogets id'er, og antallet af led og paragraffer der faldt fra."""
    tekst, ud, frafald = flad(opg), {}, 0
    indledning = tekst.split("== FODNOTER ==")[0]
    for felt in FELTER:
        ud[felt] = []
        for led in svar.get(felt) or []:
            citat = flad(str(led.get("citat") or ""))
            tal = str(led.get("nr")) in citat and (str(led.get("aar")) in citat or str(led.get("aar"))[2:] in citat)
            if len(citat) < 12 or citat not in tekst or (felt in ("hjemmel", "henviser", "eu") and not tal):
                frafald += 1
            elif felt == "eu":
                if led.get("type") in EU:
                    ud[felt].append({"retsakt": E.K.eu_id(f"{EU[led['type']]}:{int(led['aar'])}/{int(led['nr'])}")[0], "citat": citat})
                else:
                    frafald += 1
            elif felt in ("hjemmel", "henviser"):
                ny = {"dok": f"lta-{int(led['aar'])}-{int(led['nr'])}", "citat": citat}
                if felt == "hjemmel":
                    alle = [flad(b) for b in led.get("bestemmelser") or []]
                    ny["bestemmelser"] = [b for b in alle if paragraf(b) and re.search(re.escape(paragraf(b)).replace(r"\ ", r"\s?") + r"\b", indledning, re.IGNORECASE)]
                    frafald += len(alle) - len(ny["bestemmelser"])
                ud[felt].append(ny)
            else:
                ud[felt].append({k: flad(str(v)) for k, v in led.items() if v and k in ("afgoerelse_af", "klageinstans", "myndighed", "bestemmelse")} | {"citat": citat})
    return ud, frafald


def saml() -> dict:
    hvor = {i: (n, k) for n, r in enumerate(runder(), 1) for k, ids in r["udtag"].items() for i in ids}
    svar = {s["id"]: s for f in sorted(SVAR.glob("svar-*.json")) for s in json.loads(f.read_text(encoding="utf-8"))}
    ret = json.loads(f.read_text(encoding="utf-8")) if (f := UD / "rettelser.json").exists() else {}
    assert set(svar) <= set(hvor) and set(ret) <= set(svar), (set(svar) - set(hvor), set(ret) - set(svar))
    UD.mkdir(parents=True, exist_ok=True)
    tal = collections.Counter(mangler=len(set(hvor) - set(svar)))
    with (UD / "facit.jsonl").open("w", encoding="utf-8") as ud:
        for i in sorted(svar):
            opg = (EVAL / "opgaver" / f"{i}.txt").read_text(encoding="utf-8")
            led, frafald = kontrol(svar[i], opg)
            rettet, uden = kontrol({k: v for k, v in ret.get(i, {}).items() if k in FELTER}, opg)
            assert not uden, (i, "rettelse kan ikke genfindes i opgaven")
            led.update({k: rettet[k] for k in ret.get(i, {}) if k in FELTER})
            for k, fjern in ret.get(i, {}).get("fjern", {}).items():
                assert set(fjern) <= {x.get("dok", x.get("retsakt")) for x in led[k]}, (i, k, fjern)
                led[k] = [x for x in led[k] if x.get("dok", x.get("retsakt")) not in fjern]
            dom, _, g = hvor[i][1].rpartition("/")
            ud.write(E.linje({"id": i, "runde": hvor[i][0], "domaene": dom, "gruppe": g, **led, "frafald": frafald, **({"rettet": ret[i]["begrundelse"]} if i in ret else {}), **({"genlaest": ret[i]["genlaest"]} if "genlaest" in ret.get(i, {}) else {})}))
            tal.update(dokumenter=1, frafald=frafald, rettet=i in ret, **{k: len(v) for k, v in led.items()})
    return dict(tal)


def pr(tp: int, fp: int, fn: int, fundet: int | None = None) -> dict:
    """tp og fp tæller kanter, fundet og fn tæller facit-led; fundet er tp, når en kant højst rammer ét led."""
    fundet = tp if fundet is None else fundet
    return {"rigtige": tp, "forkerte": fp, "mangler": fn, "praecision": round(100 * tp / (tp + fp)) if tp + fp else None,
            "genfinding": round(100 * fundet / (fundet + fn)) if fundet + fn else None}


def maal(facit: list[dict], docs: dict, kanter: list[dict], reg: dict, tx: dict) -> tuple[dict, list[dict]]:
    """Tal pr. mål og listen over afvigelser (kant uden facit, facit uden kant, og UDE for et dokument, der er holdt ude af et mål)."""
    fam = lambda i: (docs.get(i) or {}).get("gaeldende_version") or (docs.get(i) or {}).get("nyeste_version_afloeser_mangler") or i
    ind, ud = collections.defaultdict(list), collections.defaultdict(list)
    for k in kanter:
        ind[k["to"]].append(k)
        ud[k["from"]].append(k)
    navne = {**{k: v for k, v in E.RET.items() if v in {n["id"] for n in reg["nodes"]}}, **E.instansnavne(reg)}
    klage = {(k["from"], k["to"]) for k in reg["edges"] if k["type"] in ("klageinstans", E.PROEVELSE)}
    klagekant = lambda k: k["type"] == "klageinstans" or k["type"] == E.PROEVELSE and k["from"] != "dom-domstolene"
    node = lambda navn: navne.get(E.P.norm(navn)) if navn else None
    t, afv = collections.defaultdict(collections.Counter), []

    def saet(maal_: str, i: str, facit_: set, fundet: dict) -> None:
        """fundet: {nøgle: nøgler den rammer i facit}."""
        ramt = set().union(*fundet.values()) if fundet else set()
        t[maal_].update(tp=sum(bool(v) for v in fundet.values()), fp=sum(not v for v in fundet.values()), fn=len(facit_ - ramt), fundet=len(facit_ & ramt))
        afv.extend({"id": i, "maal": maal_, "art": "kant uden facit", "led": k} for k, v in fundet.items() if not v)
        afv.extend({"id": i, "maal": maal_, "art": "facit uden kant", "led": k} for k in sorted(facit_ - ramt))

    def ude(maal_: str, i: str, ks: list[dict], felt: str) -> bool:
        """Om dokumentet holdes ude af målet: en af de kanter, målet sammenligner, er læst af en senere ændringsforskrift (felt; for implementerer_EU også katalogpostens
        titelfodnote_affattet_ved, lagt ind som en kant uden andet, og for klage og tilsyn de kanter, katalogpostens foraeldede_kanter siger er fjernet), og facit er teksten, som den er udstedt."""
        ved = sorted({a for k in ks if felt in k for a in ([k[felt]] if isinstance(k[felt], str) else k[felt])})
        afv.extend([{"id": i, "maal": maal_, "art": UDE, "led": ", ".join(ved)}] if ved else [])
        return bool(ved)

    for f in facit:
        i = f["id"]
        if f["gruppe"] == "vejledning":
            g = {x["dok"] for x in f["henviser"]}
            naboer = {k["to"] for k in ud[i] if k["type"] == "henviser_til" and not k["to"].startswith("eu-")} | {k["from"] for k in ind[i] if k["type"] == "hjemmel_for"}
            saet(VEJLEDNING, i, g, {n: {x for x in g if fam(x) == fam(n)} for n in naboer})
            continue
        g = {x["dok"]: x for x in f["hjemmel"]}
        hj = [k for k in ind[i] if k["type"] == "hjemmel_for" and k["from"].startswith("lta-") and f["gruppe"] != "lov"]
        traef = {k["from"]: {x for x in g if fam(x) == fam(k["from"]) or x == k.get("citeret_version")} for k in hj}
        if not (holdt := ude("hjemmel_for", i, hj, "affattet_ved")):
            saet("hjemmel_for", i, set(g), traef)
        saet("hjemmel_for, kun Retsinformations felt", i, set(g), {k["from"]: traef[k["from"]] for k in hj if k["metode"] == E.METODE})
        for k in hj if not holdt else ():
            for x in (x for x in traef[k["from"]] if E.lovled(docs, x) == E.lovled(docs, k["from"]) or x == k.get("citeret_version")) if k.get("from_bestemmelse") else ():
                a, b = {paragraf(p) for p in k["from_bestemmelse"]}, {paragraf(p) for p in g[x]["bestemmelser"]}
                t["bestemmelser (paragrafnummer)"].update(tp=len(a & b), fp=len(a - b), fn=len(b - a), fundet=len(a & b))
                afv.extend({"id": i, "maal": "bestemmelser", "art": art, "led": f"{x}: {p}"} for art, s in (("kant uden facit", a - b), ("facit uden kant", b - a)) for p in sorted(s))
        g, eu = {x["retsakt"] for x in f["eu"]}, [k for k in ud[i] if k["type"] == "implementerer_EU"]
        if not ude("implementerer_EU", i, [*eu, {"affattet_ved": (docs.get(i) or {}).get("titelfodnote_affattet_ved", [])}], "affattet_ved"):
            saet("implementerer_EU", i, g, {k["to"]: {k["to"]} & g for k in eu})
        saet("EU-retsakter i XML-metadata (ikke brugt til kanter)", i, g, {e: {e} & g for e in map(celex, tx.get(i, {}).get("eu", [])) if e})
        for x in f["klage"]:
            til, fra = node(x.get("klageinstans")), node(x.get("afgoerelse_af"))
            t["klageinstans er en node"].update(tp=bool(til), fn=not til, fundet=bool(til))
            if til and fra:
                t["klagekant mellem de to noder"].update(tp=(til, fra) in klage, fn=(til, fra) not in klage, fundet=(til, fra) in klage)
            if not til:
                afv.append({"id": i, "maal": "klage", "art": "facit uden node", "led": x.get("klageinstans")})
        kl, ti = [k for k in ind[i] if klagekant(k)], [k for k in ind[i] if k["type"] == "tilsyn"]
        fjernet = [{**r, "omdoebt_ved": r["aendret_ved"]} for r in (docs.get(i) or {}).get("foraeldede_kanter", [])]
        if not ude("klageinstans pr. forskrift", i, [*kl, *filter(klagekant, fjernet)], "omdoebt_ved"):
            g = {node(x.get("klageinstans")) for x in f["klage"]} - {None}
            saet("klageinstans pr. forskrift", i, g, {k["from"]: {k["from"]} & g for k in kl})
            g = {f"{til} ← {fra}" for til, fra in ((node(x.get("klageinstans")), node(x.get("afgoerelse_af"))) for x in f["klage"]) if til and fra}
            saet("afgørende myndighed på klagekanten", i, g, {p: {p} & g for k in kl for p in (f"{k['from']} ← {a}" for a in k.get("afgoerelse_af", []))})
        if not ude("tilsynsmyndighed pr. forskrift", i, [*ti, *(r for r in fjernet if r["type"] == "tilsyn")], "omdoebt_ved"):
            g = {node(x.get("myndighed")) for x in f["tilsyn"]} - {None}
            saet("tilsynsmyndighed pr. forskrift", i, g, {k["from"]: {k["from"]} & g for k in ti})
        for x in f["tilsyn"]:
            t["tilsynsmyndighed er en node"].update(tp=bool(node(x.get("myndighed"))), fn=not node(x.get("myndighed")), fundet=bool(node(x.get("myndighed"))))
    return {m: pr(c["tp"], c["fp"], c["fn"], c["fundet"]) | ({"forkerte": None, "praecision": None} if m == VEJLEDNING else {}) for m, c in t.items()}, [
        a for a in afv if (a["maal"], a["art"]) != (VEJLEDNING, "kant uden facit")]


def celex(c: str) -> str | None:
    m = re.fullmatch(r"3(\d{4})([LRD])(\d{4})", c)
    return E.K.eu_id(f"{ {'L': 'dir', 'R': 'reg', 'D': 'dec'}[m[2]] }:{m[1]}/{int(m[3])}")[0] if m else None


def kantid(k: dict) -> str:
    return f"{k['type']}|{k['to']}|{k['from']}"


def procent(r: int, f: int) -> int | None:
    return round(100 * r / (r + f)) if r + f else None


def stikproeve(kanter: list[dict], docs: dict, navne: dict, afsnit, n: int, froe: int, typer: tuple = ("klageinstans", "tilsyn")) -> list[dict]:
    """Op til n tilfældige kanter pr. type fra dokumenternes egne bestemmelser, hver med alt en bedømmer skal bruge: klage- og tilsynskanter fra dokumenter
    uden for de otte domæner, domstolsprøvelseskanter fra gældende dokumenter i alle domæner."""
    ud = []
    for type_ in typer:
        pulje = sorted((k for k in kanter if k["type"] == type_ and k.get("metode") == E.BESTEMMELSE
                        and ("dokumentstatus" not in k if type_ == E.PROEVELSE else not E.K.SCOPE.get(docs[k["to"]].get("retsomraade")))), key=lambda k: (k["to"], k["from"]))
        for k in sorted(random.Random(froe).sample(pulje, min(n, len(pulje))), key=lambda k: (k["to"], k["from"])):
            d, (_, aar, nr) = docs[k["to"]], k["to"].split("-")
            tekst = {}
            for p, t in afsnit(d["id"]):
                tekst.setdefault(p, []).append(t)
            assert all(p in tekst for p in k["to_bestemmelse"]), (k["to"], k["to_bestemmelse"])
            ud.append({"id": kantid(k), "type": type_, "dokument": {"id": d["id"], "type": d["type"], "nr": int(nr), "aar": int(aar), "titel": d["navn"]},
                       "myndighed": navne[k["from"]], **({"afgoerelse_af": [navne[a] for a in k["afgoerelse_af"]]} if k.get("afgoerelse_af") else {}),
                       "saetning": k["beskrivelse"], "bestemmelser": [{"bestemmelse": p, "tekst": "\n\n".join(tekst[p])} for p in k["to_bestemmelse"]]})
    return ud


KLASSER = {"kompetenceafgraensning": ("en bestemmelse, der afgrænser et klageorgans kompetence (i dets egen lov eller forretningsorden eller over for et andet organ), læst som klagevej", False),
           "klage-over-privat": ("klage over en privat virksomheds eller et massemedies afgørelse eller en tvist mellem private læst som klage over en myndigheds afgørelse", False),
           "domstolsanke": ("anke af en dom til en domstol læst som klagevej", True),
           "bemyndigelse": ("ministerens bemyndigelse til at fastsætte regler om klageadgang læst som klagevej (formen \"fastsætte regler om, at … kan påklages til X\" er rettet i læseren 2026-11-27, \"regler om adgang til at klage til X\" 2026-12-17)", False),
           "overgangsregel": ("overgangsregel for verserende eller ældre klagesager (\"færdigbehandles\")", True),
           "frist-eller-klageberettigelse": ("frist- eller klageberettigelsesregel, der forudsætter en klage, men ikke giver klageadgang over dokumentets afgørelser", False),
           "forkert-saetningsled": ("klageinstansen taget fra et andet sætningsled (en relativsætning, \"adressater for X's afgørelser\")", False),
           "undtagelse-jf-dog": ("klagevej, som \"jf. dog\" lægger hos et andet organ", False),
           "afgoerelse-sammensat-ord": ("afgørende myndighed læst af et sammensat ord (\"X's afgørelseskompetence\")", True),
           "til-brug-for-tilsyn": ("\"til brug for X's tilsyn med\": oplysninger videregives til et tilsyn efter en anden lov", True),
           "henvisning-til-andet-tilsyn": ("omtale af et tilsyn efter anden lovgivning (\"den lovgivning, som X fører tilsyn med\")", False),
           "tilsyn-med-person": ("tilsyn med en dømt eller en person under strafferetlige vilkår, ikke med at lovens regler overholdes (\"fører tilsyn med den dømte\" og \"med, at den dømte\" er rettet i læseren 2026-11-27, \"tilsyn med personer, som i henhold til dom\" 2026-12-17)", False),
           "godkendelse-eller-udbetaling": ("kontrol som led i behandlingen af en anmeldelse eller en udbetaling", False),
           "forkert-domstol": ("\"retten\" sat til en domstol, som en anden sætning i dokumentet nævner uden at give en vej til den", True),
           "forkert-afgoerende-myndighed": ("afgørende myndighed læst af \"klager over afgørelser truffet af X\", hvor kun klageinstansens afgørelse kan indbringes", True),
           "generel-adgang": ("omtale af den almindelige adgang til domstolene uden bestemt domstol, frist, krav eller pligt", True),
           "privat-afgoerelse": ("afgørelse truffet af private i en tvist mellem private læst som en myndigheds afgørelse (skønsmænd og revisorer er rettet i læseren)", False),
           "ikke-proevelse": ("det, der indbringes, er ikke prøvelse af en afgørelse (retten afgør sagen i første instans)", False),
           "graense-eller-betingelse": ("en grænse eller betingelse for at gå til domstolene læst som en vej", False),
           "betinget-omtale": ("domstolsprøvelse kun omtalt i en betingelses- eller beskrivende sætning", False),
           "bemyndigelse-domstol": ("bemyndigelse til at fastsætte regler om domstolsprøvelse læst som en vej", False),
           "domstol-til-domstol": ("anke eller kære fra én domstol til en anden læst som prøvelse af en myndigheds afgørelse", False),
           "andet": ("andet", False)}


def stikproevetal(domme: list[dict], findes: set, typer: tuple = ("klageinstans", "tilsyn")) -> dict:
    """Præcision pr. kanttype i stikprøven: gennemsynets dom, hvor der er en, ellers dommerens; findes er de kanter (id'er), kataloget har nu.
    En dom med feltet runde er afsagt efter rettelserne (en ny kant, eller en kant, rettelserne har ændret): den tæller ikke i den første måling,
    men i "efter rettelser", hvor den seneste dom pr. kant gælder."""
    egen = lambda d, k: d.get("gennemsyn", d)[k]
    ud = {}
    for type_ in typer:
        alle = [d for d in domme if d["id"].split("|")[0] == type_]
        ds = [d for d in alle if "runde" not in d]
        c, raa = collections.Counter(egen(d, "dom") for d in ds), collections.Counter(d["dom"] for d in ds)
        t = {"n": len(ds), "rigtige": c["right"], "forkerte": c["wrong"], "kan ikke afgøres": c["cannot-tell"], "praecision": procent(c["right"], c["wrong"]),
             "dommernes praecision": procent(raa["right"], raa["wrong"])}
        if a := collections.Counter(egen(d, "afgoerelse") for d in ds if egen(d, "afgoerelse") != "none"):
            t["afgørende myndighed"] = {"rigtige": a["right"], "forkerte": a["wrong"]}
        rest = collections.Counter(egen(d, "dom") for d in {d["id"]: d for d in alle}.values() if d["id"] in findes)
        t["efter rettelser"] = {"n": sum(rest.values()), "rigtige": rest["right"], "forkerte": rest["wrong"], "praecision": procent(rest["right"], rest["wrong"])}
        if len(alle) > len(ds):
            t["senere runder"] = len(alle) - len(ds)
        ud[type_] = t
    foerst = [d for d in domme if "runde" not in d]
    ud["ændrede domme"] = sum(egen(d, "dom") != d["dom"] or egen(d, "afgoerelse") != d["afgoerelse"] for d in foerst if "gennemsyn" in d)
    ud["klasser"] = dict(collections.Counter(d["gennemsyn"]["klasse"] for d in foerst if "klasse" in d.get("gennemsyn", {})
                                             and "wrong" in (d["gennemsyn"]["dom"], d["gennemsyn"]["afgoerelse"])))
    return ud


def stikproeveafsnit(st: dict) -> list[str]:
    n = sum(st[t]["n"] for t in ("klageinstans", "tilsyn"))
    r = ["", "## Stikprøve uden for de otte domæner", "",
         (f"`stikproeve.jsonl` har {n} kanter fra dokumenternes egne bestemmelser (metode `bestemmelse`) i dokumenter uden for de otte domæner, trukket med frø {STIKPROEVE[0]}"
         f" ({STIKPROEVE[1]} pr. type). Uafhængige dommere har givet hver kant en dom (rigtig, forkert, kan ikke afgøres) med den sætning, dommen hviler på, i `stikproeve-domme.jsonl`;"
         " de forkerte, de uafgjorte og dem med forkert afgørende myndighed er gennemset igen mod bestemmelsernes tekst, og gennemsynets dom står i feltet `gennemsyn` ved siden af dommerens."
         f" {st['ændrede domme']} domme er ændret ved gennemsyn. Tallene er målt på læseren, som den var, da stikprøven blev trukket (2026-11-21), før rettelserne efter den."), "",
         "| Kanttype | Kanter | Rigtige | Forkerte | Kan ikke afgøres | Præcision | Dommernes præcision | Afgørende myndighed rigtig |", "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for t in ("klageinstans", "tilsyn"):
        v, a = st[t], st[t].get("afgørende myndighed")
        afg = f"{a['rigtige']} af {a['rigtige'] + a['forkerte']} ({procent(a['rigtige'], a['forkerte'])} %)" if a else "–"
        r.append(f"| {t} | {v['n']} | {v['rigtige']} | {v['forkerte']} | {v['kan ikke afgøres']} | {v['praecision']} % | {v['dommernes praecision']} % | {afg} |")
    r += ["", "Præcision er rigtige af rigtige plus forkerte; \"kan ikke afgøres\" tæller ikke med. Den afgørende myndighed er kun bedømt for de kanter, der har en.", "",
          "| Fejlklasse | Kanter | Beskrivelse | Behandling |", "|---|---:|---|---|"]
    r += [f"| {k} | {v} | {KLASSER[k][0]} | {'rettet i læseren' if KLASSER[k][1] else 'kendt grænse (registry meta)'} |"
          for k, v in sorted(st["klasser"].items(), key=lambda x: (-x[1], x[0]))]
    r += ["", "Efter rettelserne i læseren findes " + " og ".join(
        f"{v['efter rettelser']['n']} af stikprøvens {v['n']} {t}-kanter stadig i kataloget ({v['efter rettelser']['rigtige']} rigtige, {v['efter rettelser']['forkerte']} forkerte,"
        f" præcision {v['efter rettelser']['praecision']} %)" for t, v in ((t, st[t]) for t in ("klageinstans", "tilsyn"))) + "."
        " Rettelserne er lavet efter stikprøven, så dette tal er til den pæne side: stikprøven og runde 4 er fra nu af data, læseren er rettet efter, ikke uafhængige kontroller."]
    return r


def proevelsesafsnit(st: dict) -> list[str]:
    v, a = st[E.PROEVELSE], st[E.PROEVELSE].get("afgørende myndighed")
    r = ["", "## Domstolsprøvelse", "",
         (f"`domstolsproevelse-stikproeve.jsonl` har {v['n']} `domstolsproevelse`-kanter på gældende dokumenter (metode `bestemmelse`, alle domæner), trukket med frø {PROEVE[0]} (højst {PROEVE[1]})."
          " Kanten siger, at dokumentet giver en særlig vej til domstolen for en myndigheds eller et nævns afgørelse: en bestemt domstol, en frist, et krav om indbringelse eller en pligt for"
          " myndigheden til at indbringe sagen. To uafhængige dommere har bedømt hver kant mod bestemmelsernes tekst; hvor de var uenige, eller en af dem ikke sagde rigtig, har et gennemsyn afgjort det"
          f" (`domstolsproevelse-stikproeve-domme.jsonl`, feltet `gennemsyn`). {st['ændrede domme']} domme er ændret ved gennemsyn. Tallene er målt på læseren, som den var, da stikprøven blev trukket (2026-11-24)."), "",
         "| Kanter | Rigtige | Forkerte | Kan ikke afgøres | Præcision | Første dommers præcision | Afgørende myndighed rigtig |", "|---:|---:|---:|---:|---:|---:|---:|",
         f"| {v['n']} | {v['rigtige']} | {v['forkerte']} | {v['kan ikke afgøres']} | {v['praecision']} % | {v['dommernes praecision']} % | "
         + (f"{a['rigtige']} af {a['rigtige'] + a['forkerte']} ({procent(a['rigtige'], a['forkerte'])} %)" if a else "–") + " |"]
    if st["klasser"]:
        r += ["", "| Fejlklasse | Kanter | Beskrivelse | Behandling |", "|---|---:|---|---|"]
        r += [f"| {k} | {n} | {KLASSER[k][0]} | {'rettet i læseren' if KLASSER[k][1] else 'kendt grænse (registry meta)'} |" for k, n in sorted(st["klasser"].items(), key=lambda x: (-x[1], x[0]))]
    e = v["efter rettelser"]
    return r + ["", (f"Efter rettelserne i læseren er de kanter, der er nye eller har fået andet indhold (bestemmelser, første sætning eller afgørende myndighed), bedømt igen: {v.get('senere runder', 0)} domme"
                     f" med feltet `runde` i de to filer, hver afsagt af to dommere eller af én dommer og et gennemsyn. Den seneste dom pr. kant gælder. Af de kanter, der har en dom, findes {e['n']} i kataloget nu: {e['rigtige']} rigtige, {e['forkerte']} forkerte og"
                     f" {e['n'] - e['rigtige'] - e['forkerte']}, der ikke kan afgøres (præcision {e['praecision']} %). Rettelserne er lavet efter den første måling, så dette tal er til den pæne side."
                     " Genfindingen er ikke målt: en vej til domstolen med andre ord end læserens, eller til en domstol uden node (skifteretten), giver ingen kant.")]


def aendringsdomme(domme: list[dict], ude: list[dict]) -> str:
    """README-sætningen om den blinde bedømmelse af det, kataloget læser af senere ændringsforskrifter (aendringer-domme.jsonl). Den sidste dom pr. slags og id gælder.
    ude: afvigelserne med arten UDE; et dokument holdt ude af hjemmel_for har sin dom under slags indledning, af implementerer_EU under titelfodnote, og af klage og tilsyn under omdoebt, hvis id ender på type, instans og dokument."""
    if not domme:
        return " de er ikke målt på anden måde."
    sidst = {(d["slags"], d["id"]): d for d in domme}
    pr_slags = collections.defaultdict(list)
    for (slags, _), d in sidst.items():
        pr_slags[slags].append(d)
    forkerte = [d for d in sidst.values() if d["dom"] != "right"]
    mangler, kant = [d["id"] for d in forkerte if not d["forkerte"]], [d["id"] for d in forkerte if d["forkerte"]]
    slag = {"hjemmel_for": "indledning", "implementerer_EU": "titelfodnote"}
    type_ = {"klageinstans pr. forskrift": "klageinstans", "tilsynsmyndighed pr. forskrift": "tilsyn"}
    par = [[d for (slags, i), d in sidst.items() if (slags, i) == (slag.get(a["maal"]), a["id"]) or (slags == "omdoebt" and i.endswith(":" + a["id"]) and i.split(":")[1] == type_.get(a["maal"]))] for a in ude]
    holdt, uden = [d for p in par for d in p], sum(not p for p in par)
    en, igen = sum(None in (d.get("dommer_a", ""), d.get("dommer_b", "")) for d in sidst.values()), sum("runde" in d and "dato" not in d for d in domme)
    return (" De læsninger er i stedet bedømt blindt mod de ordrette tekster (`aendringer-domme.jsonl`): leddene er dømt af to sprogmodeller hver for sig (en Haiku-agent og en agent på sessionens hovedmodel"
            + (f"; {en} led har kun den ene models dom" if en else "") + "".join(f"; for {n} led var den anden dommer en {m}-agent" for m, n in collections.Counter(d["dommer_b_model"] for d in sidst.values() if "dommer_b_model" in d).items()) + f"), og de {sum('gennemsyn' in d for d in sidst.values())} led, hvor de ikke begge sagde rigtig, er afgjort af et gennemsyn. "
            + "; ".join(f"{navn[0].upper() + navn[1:] if n == 0 else navn}: {sum(d['dom'] == 'right' for d in pr_slags[slags])} af {len(pr_slags[slags])} {enhed} rigtige"
                        for n, (slags, (navn, enhed)) in enumerate((s, a) for s, a in AENDRING.items() if s in pr_slags)) + "."
            + (f" I {len(mangler)} af de {len(forkerte)} forkerte mangler et led, uden at nogen kant er forkert ({', '.join(mangler)})." if mangler else "")
            + (f" I {len(kant)} er en kant forkert ({', '.join(kant)})." if kant else "")
            + (f" På de dokumenter og mål, der er holdt ude her, er {sum(d['dom'] == 'right' for d in holdt)} af {len(holdt)} domme rigtige" + (f"; {uden} af dem har ingen dom" if uden else "") + "." if ude else "")
            + " Bedømmelsen dækker alle forskrifter og kanter med de to felter, ikke kun dem i facit. Den måler, om det læste er rigtigt, ikke genfinding: en ændringsforskrift, hvis tekst ikke er hentet, ses ikke."
            " Dommene er afsagt 2026-11-28" + (f"; de led, rettelserne samme dag ændrede, er dømt igen ({igen} linjer med `runde`; `MANIFEST.md`, evalueringsafsnittet, nævner rettelserne)" if igen else "")
            + "".join(f"; {n} led er dømt {dag} (feltet `dato`)" for dag, n in sorted(collections.Counter(d["dato"] for d in sidst.values() if "dato" in d).items()))
            + ". Den seneste dom pr. led står sidst i filen og gælder.")


def wilson(k: int, n: int) -> tuple[float, float]:
    """95 %-intervallet (Wilson) for andelen k af n."""
    z, p = 1.96, k / n
    midte, halv = (p + z * z / (2 * n)) / (1 + z * z / n), z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return max(0.0, midte - halv), min(1.0, midte + halv)


def vaegtet(lag: list[tuple[int, int, int]]) -> tuple[float, float, float]:
    """Andelen af rigtige på tværs af lag [(population, rigtige, dømte)], hvert vægtet med sin population, og 95 %-intervallet, sat sammen af lagenes Wilson-intervaller (MOVER)."""
    led = [(n / sum(x[0] for x in lag), k / m, *wilson(k, m)) for n, k, m in lag]
    p = sum(v * a for v, a, _, _ in led)
    return p, p - math.sqrt(sum((v * (a - lo)) ** 2 for v, a, lo, _ in led)), p + math.sqrt(sum((v * (hi - a)) ** 2 for v, a, _, hi in led))


def genfindingsafsnit(linjer: list[dict]) -> list[str]:
    """README-afsnittet om genfinding (genfinding.jsonl). En linje uden id er hovedet for et mål: maal, titel, enhed, note, klasser ({klasse: [art, tekst]}; art er "fundet", "mangler" eller
    "udenfor"), fundet (katalogets eller registry'ets egne fundne, når de ikke står som led) og, når leddene er et udtag, population og froe. De andre linjer er led: maal, id og klasse.
    Genfinding er fundne af fundne plus manglende. For et udtag ganges de manglende, og de led i udtaget, der er fundne, op til populationen; intervallet er 95 %-intervallet (wilson) på andelen af manglende.
    Klasser uden led vises ikke, og et mål uden led får ingen tal. Hovedets felt tal giver tallet et andet navn end "Genfinding" (et mål for præcision: "fundet" er de rigtige, "mangler" de forkerte, der står).
    Med hovedets felt lag ({lag: population}; hvert led har sit lag) er tallet pr. lag med wilson-intervallet, og det samlede er vægtet efter populationen (vaegtet); et lag uden afgjorte led er ikke med i det."""
    r = ["", "## Genfinding", "", ("Målene ovenfor siger, om det, kataloget har læst, er rigtigt. Her er målt, hvad læseren og registry'et går glip af i gældende ret efter rettelserne 2026-11-27 og 2026-11-28"
         " (`genfinding.jsonl`): de led, der har en dom (`dom_a`, `dom_b`), er dømt af to sprogmodeller hver for sig mod de ordrette tekster, og et gennemsyn har afgjort"
         " de led, hvor de var uenige. Medmindre målets note siger andet, er det målt 2026-12-09, og dommerne var en Haiku-agent og en agent på sessionens hovedmodel. De øvrige led er sorteret fra af et filter eller af katalogets egen læser og kontrolleret på et udtag, som målets note siger."
         " \"Fundet\" er det, kataloget eller registry'et har rigtigt, \"mangler\" det, teksterne giver, og som ikke er der, og \"udenfor\" det, der ikke tæller på nogen af siderne.")]
    for h in (x for x in linjer if "id" not in x):
        led = collections.Counter(x["klasse"] for x in linjer if "id" in x and x["maal"] == h["maal"])
        art = collections.Counter()
        for k, antal in led.items():
            art[h["klasser"][k][0]] += antal
        mangler, n = art["mangler"], sum(led.values())
        fundet = h.get("fundet", 0) + (round(art["fundet"] / n * h["population"]) if "population" in h and n else art["fundet"])
        r += ["", f"### {h['titel']}", "", h["note"]]
        if not n:
            r += ["", "Ingen led er dømt."]
            continue
        r += ["", f"| Klasse | {h['enhed'][0].upper() + h['enhed'][1:]} | Tæller som |", "|---|---:|---|"]
        r += [f"| {tekst} | {led[k]} | {a} |" for k, (a, tekst) in h["klasser"].items() if led[k]]
        if "lag" in h:
            pct = lambda x: f"{100 * x:.1f}".replace(".", ",")
            pr_lag = {lag: collections.Counter(h["klasser"][x["klasse"]][0] for x in linjer if "id" in x and x["maal"] == h["maal"] and x["lag"] == lag) for lag in h["lag"]}
            tal = [(op, a["fundet"], a["fundet"] + a["mangler"]) for lag, a in pr_lag.items() for op in [h["lag"][lag]]]
            r += ["", f"| Lag | {h['enhed'][0].upper() + h['enhed'][1:]} i kataloget | Dømt | Rigtige | Forkerte | Præcision | 95 %-interval |", "|---|---:|---:|---:|---:|---:|---:|"]
            r += [f"| {lag} | {op} | {m} | {k} | {m - k} | " + (f"{pct(k / m)} % | {'-'.join(map(pct, wilson(k, m)))} % |" if m else "– | – |") for lag, (op, k, m) in zip(pr_lag, tal)]
            if afgjort := [x for x in tal if x[2]]:
                p, lo, hi = vaegtet(afgjort)
                r += ["", f"Vægtet efter populationen er præcisionen {pct(p)} % (95 %-interval {pct(lo)}-{pct(hi)} %). Vægtene: " + ", ".join(f"{lag} {pct(op / sum(x[0] for x in afgjort))} %" for lag, (op, _, m) in zip(pr_lag, tal) if m) + "."]
        elif "population" in h:
            (lo, hi), op = wilson(mangler, n), h["population"]
            skoen, nedre, oevre = (round(x * op) for x in (mangler / n, lo, hi))
            r += ["", f"Udtaget er {n} af {op} {h['enhed']} (frø {h['froe']}). De {mangler} manglende svarer til omkring {skoen} i hele populationen (95 %-interval {nedre}-{oevre})."
                  + (f" Med de {fundet} fundne er genfindingen omkring {procent(fundet, skoen)} % ({procent(fundet, oevre)}-{procent(fundet, nedre)} %)." if fundet else "")]
        elif fundet + mangler:
            r += ["", f"{h.get('tal', 'Genfinding')}: {fundet} af {fundet + mangler} ({procent(fundet, mangler)} %)."]
    return r


def readme(tal: dict, facit: list[dict], foerste: dict | None = None, stik: dict | None = None, proeve: dict | None = None, ude: list[dict] = (), domme: list[dict] = (), genf: list[dict] = ()) -> str:
    """tal: {runde: maal(...)[0]}; foerste: en kontrolrundes første måling, før noget blev rettet efter den; ude: afvigelserne med arten UDE, hver med sin runde; domme: linjerne i aendringer-domme.jsonl;
    genf: linjerne i genfinding.jsonl."""
    antal = collections.Counter((f["domaene"], f["runde"]) for f in facit)
    domaener = sorted({d for d, _ in antal})
    led = {k: sum(len(f[k]) for f in facit) for k in FELTER}
    r = ["# Evalueringssæt for kæderne", "",
         "Genereret af `pipeline/corpus/eval.py maal`. Facit står i `facit.jsonl`: ét dokument pr. linje med de led, en annotator har læst i dokumentets egen tekst, hvert med et ordret citat.",
         "", "## Udtag", "", f"{len(facit)} gældende danske dokumenter med hentet tekst, trukket tilfældigt pr. domæne: hovedbekendtgørelser med og uden registry-node og vejledninger.",
         "Runde 1 er brugt til at finde og rette fejl i udtrækkene, så dens tal er til den pæne side. Runde 2 er trukket bagefter; dens første måling, før noget blev rettet efter den, står i `kontrol-2.json` og i tabellen nedenfor.",
         "Runde 3 er trukket, efter at læseren af klage- og tilsynsbestemmelser var skrevet, og har love og lovbekendtgørelser med i stedet for vejledninger; dens første måling står i `kontrol-3.json`.",
         "Runde 4 har samme grupper som runde 3 og er trukket, efter at læseren var rettet efter runde 1-3 (\"påser\", \"kontrollerer\", \"er tilsynsmyndighed\", \"styrelsens kontrol med\"); dens første måling står i `kontrol-4.json`. Læseren er siden rettet efter runde 4 og stikprøven nedenfor (2026-11-21 og, for to af stikprøvens fejlklasser, 2026-11-27), så runde 4 er nu også data, læseren er rettet efter.", "",
         "| Domæne | " + " | ".join(f"Runde {n}" for n in tal) + " |", "|---|" + "---:|" * len(tal)]
    r += [f"| {d} | " + " | ".join(str(antal[d, n]) for n in tal) + " |" for d in domaener]
    r += ["", "Led i facit: " + ", ".join(f"{k} {v}" for k, v in led.items()) + f". Frafaldet i kontrollen: {sum(f['frafald'] for f in facit)} led eller paragraffer."
          + f" Rettet efter gennemsyn: {sum('rettet' in f and 'genlaest' not in f for f in facit)} dokumenter. Rettet, fordi opgaven først viste en klippet tekst: {sum('genlaest' in f for f in facit)} dokumenter.", "",
          "## Måling"]
    pct = lambda v: "–" if v is None else f"{v} %"
    holdt = collections.defaultdict(collections.Counter)
    for a in ude:
        holdt[a["maal"]][a["runde"]] += 1
    for n, navn, maalt in [x for nr, t in tal.items() for x in ((nr, "udvikling" if nr == 1 else "kontrol, nuværende stand", t),
                                                               *([(nr, "kontrol, første måling før rettelser efter runden", foerste[nr])] if nr in (foerste or {}) else []))]:
        r += ["", f"### Runde {n} ({navn})", "", "| Mål | Rigtige | Forkerte | Mangler | Præcision | Genfinding |", "|---|---:|---:|---:|---:|---:|"]
        r += [f"| {m} | {v['rigtige']} | {'–' if v['forkerte'] is None else v['forkerte']} | {v['mangler']} | {pct(v['praecision'])} | {pct(v['genfinding'])} |" for m, v in maalt.items()]
    r += ["", "Rigtige og forkerte tæller katalogets eller registry'ets led, mangler tæller facit-led uden modstykke. Præcision er rigtige af rigtige plus forkerte, genfinding er andelen af facit-leddene, der har et modstykke. For vejledninger er kun genfinding målt.",
          *(["", f"Facit er teksten, som den er udstedt, så {len({a['id'] for a in ude})} af de {len(facit)} dokumenter er holdt ude af de mål, hvor kataloget læser kanterne af en senere ændringsforskrift"
             " (feltet `affattet_ved`: hjemmel_for med paragrafnumre og implementerer_EU, det sidste også på katalogpostens `titelfodnote_affattet_ved`, når den nye titelfodnote ikke giver nogen kant;"
             " feltet `omdoebt_ved`: klageinstans pr. forskrift med afgørende myndighed og tilsynsmyndighed pr. forskrift; de to mål også på katalogpostens `foraeldede_kanter`,"
             " når en kant er fjernet efter listen over forældede kanter, og de kanter er dømt under Genfinding nedenfor);"
             " de måles ikke mod facit. \"hjemmel_for, kun Retsinformations felt\" og målene mod registry'et har alle dokumenter med. Holdt ude pr. mål: " + "; ".join(
                 f"{m} {sum(c.values())} (" + ", ".join(f"runde {n}: {c[n]}" for n in tal) + ")" for m, c in sorted(holdt.items())) + "." + aendringsdomme(domme, ude)] if holdt else []),
          *(stikproeveafsnit(stik) if stik else []), *(proevelsesafsnit(proeve) if proeve else []), *(genfindingsafsnit(genf) if genf else []), "", "## Forbehold", "",
          "- Annotatoren er en sprogmodel (Haiku), ikke en jurist. Hvert led er kontrolleret mekanisk: citatet står ordret i dokumentet, nummer og år står i citatet, og paragrafferne står i indledningen. At citatet betyder det, leddet siger, er kun set efter for de afvigelser, der står som rettet efter gennemsyn.",
          "- Annotatoren fik i runde 1-4 først fodnoter klippet ved 3000 tegn og paragraffer klippet ved 1500 tegn. 2026-12-25 fik de 72 klippede opgaver deres fulde tekst, og én annotator læste felterne i de 56 af dem, hvor det kunne betyde noget, igen; de ændrede svar står i `rettelser.json` med feltet `genlaest`. En EU-retsakt, en klageinstans eller en tilsynsmyndighed, der kun er nævnt efter klippet, talte før som en forkert kant. De første målinger af runde 3 og 4 (`kontrol-3.json`, `kontrol-4.json`) er frosset mod det klippede facit, så deres præcision, især 77 % for implementerer_EU i runde 4, er for lav; tallene under \"nuværende stand\" er mod hele teksten.",
          f"- Annotatoren ser indledning og fodnoter og, for forskrifter, de paragraffer, der indeholder et af ordene i `SOEG`; for vejledninger de første {BEGYNDELSE} tegn. En klagebestemmelse med andre ord, eller en henvisning længere nede i en vejledning, er ikke i facit.",
          "- Klage og tilsyn pr. forskrift måler katalogets kanter fra dokumentets egne bestemmelser (metode `bestemmelse`). En kant tæller kun med, når mindst én af dens paragraffer blev vist for annotatoren; kanter fra paragraffer uden et af ordene i `SOEG` (fx \"fører kontrol med\") kan facit ikke indeholde. Facit-led, hvis myndighed ikke er en node, tælles under \"er en node\" og ikke her.",
          "- Læseren af klage- og tilsynsbestemmelser er rettet til efter afvigelserne i runde 1-3 og, 2026-11-21 og 2026-11-27, efter runde 4 og stikprøven uden for de otte domæner. Den første måling af runde 4 (`kontrol-4.json`) og stikprøvens domme er målt før de rettelser og var de uafhængige kontroller; fra nu af er begge data, læseren er rettet efter, og en ny uafhængig måling kræver en ny runde eller stikprøve.",
          "- \"Klagekant mellem de to noder\" måler registry'ets kanter mellem myndigheder, ikke katalogets kanter til den enkelte forskrift.",
          "- En hjemmelskant til den gældende version af en omdøbt lov tæller som forkert, når kataloget ikke kobler den citerede version til den gældende. Fra 2026-11-15 kobles gældende loves versioner efter Retsinformations tidslinje; en lov, der er afløst af en ny hovedlov, kobles ikke til afløseren. Det samme gælder vejledningernes kanter, som Retsinformation fører under lovens gældende version.",
          "- Hjemmel i en tekstanmærkning til finansloven eller et aktstykke er ikke i facit og tælles ikke.",
          "- Udtaget er dokumenter fra 2010 og frem i de otte domæner, fordi ældre dokumenter sjældent har tekst i XML. Tallene siger ikke noget om resten af kataloget.", ""]
    return "\n".join(r)


def selftest() -> None:
    kat = {"status": {"vaerdi": "gældende"}, "retsomraade": "byggeri", "type": "bekendtgørelse", "dokumentrolle": "hoved", "territorium": "DK"}
    t = {"n_tegn": 5}
    assert [gruppe(d, x) for d, x in (({**kat, "id": "lta-1"}, t), ({**kat, "id": "lta-2", "registry_ids": ["b"]}, t), ({**kat, "id": "lta-3"}, {}),
                                      ({**kat, "id": "retsinfo-4", "type": "vejledning"}, t), ({**kat, "id": "lta-5", "dokumentrolle": "ændring"}, t),
                                      ({**kat, "id": "lta-6", "territorium": "GL"}, t))] == ["forskrift", "forskrift-registry", None, "vejledning", None, None]
    mange = [({**kat, "id": f"lta-{n}"}, t) for n in range(30)] + [({**kat, "id": "lta-x", "retsomraade": "skat"}, t)]
    froe, n = RUNDER[0]
    u = udtag(mange, n, froe)
    assert u == udtag(mange, n, froe) != udtag(mange, n, froe + 1) and list(u) == ["byggeri/forskrift"] and len(u["byggeri/forskrift"]) == 7
    assert udtag(mange[:3], n, froe)["byggeri/forskrift"] == ["lta-0", "lta-1", "lta-2"]
    assert udtag([({**kat, "id": "lta-1", "retsomraade": "el-gas-vvs"}, t)], n, froe) == {"el/gas/VVS/forskrift": ["lta-1"]}
    assert [paragraf(b) for b in ("§ 6, stk. 1, litra a-d", "§ 16 C, stk. 9", "§16a", "stk. 2", "§§ 29-31")] == ["§ 6", "§ 16 c", "§ 16 a", None, "§ 29"]
    assert celex("32010L0031") == "eu-dir-2010-31" and celex("32011R0305") == "eu-reg-2011-305" and celex("x") is None
    xml = """<Dokument><Meta/><Indledning><Char>I medfør af § 5, stk. 2, og § 16 C i lov om æbler, jf. lovbekendtgørelse nr. 7 af 1. januar 2020, fastsættes:</Char>
<Nota><Char>1) Bekendtgørelsen gennemfører direktiv 2010/31/EU om æbler.</Char></Nota></Indledning>
<Paragraf><Explicatus>§ 1.</Explicatus><Char>Æbler er frugt.</Char></Paragraf>
<Paragraf><Explicatus>§ 9.</Explicatus><Char>Æblestyrelsens afgørelser kan påklages til Frugtklagenævnet.</Char></Paragraf></Dokument>"""
    opg = opgave({"id": "lta-2020-9", "navn": "Bekendtgørelse om æbler", "type": "bekendtgørelse"}, xml, False)
    assert "[§ 9] § 9. Æblestyrelsens afgørelser" in opg and "Æbler er frugt" not in opg and "gennemfører direktiv 2010/31/EU" in opg.split("== FODNOTER ==")[1]
    assert "TEKSTENS BEGYNDELSE" in opgave({"id": "retsinfo-1", "navn": "V", "type": "vejledning"}, xml, True)
    langt = opgave({"id": "lta-2020-9", "navn": "Bekendtgørelse om æbler", "type": "bekendtgørelse"}, xml.replace("gennemfører direktiv", "gennemfører " + "dele af " * 500 + "direktiv")
                   .replace("Æblestyrelsens afgørelser", "Klagen er skriftlig. " * 200 + "Æblestyrelsens afgørelser"), False)
    led, frafald = kontrol({"eu": [{"type": "direktiv", "aar": 2010, "nr": 31, "citat": "direktiv 2010/31/EU om æbler"}], "klage": [{"klageinstans": "Frugtklagenævnet", "citat": "kan påklages til Frugtklagenævnet"}]}, langt)
    assert len(led["eu"]) == len(led["klage"]) == 1 and not frafald
    with tempfile.TemporaryDirectory() as m, mock.patch.dict(globals(), EVAL=Path(m), UD=Path(m), SVAR=Path(m)):
        (Path(m) / "opgaver").mkdir()
        ids = ["lta-2020-8", "lta-2020-9"]
        for i in ids:
            (Path(m) / "opgaver" / f"{i}.txt").write_text(opg, encoding="utf-8")
        for navn, x in (("udtag", [{"udtag": {"byggeri/forskrift": ids}}]), ("svar-1", [{"id": i} for i in ids]),
                        ("rettelser", {ids[0]: {"begrundelse": "gennemset"}, ids[1]: {"begrundelse": "læst igen", "genlaest": "2026-12-25"}})):
            (Path(m) / f"{navn}.json").write_text(json.dumps(x), encoding="utf-8")
        assert saml()["rettet"] == 2
        assert [(x["rettet"], x.get("genlaest")) for x in map(json.loads, (Path(m) / "facit.jsonl").open(encoding="utf-8"))] == [("gennemset", None), ("læst igen", "2026-12-25")]
    svar = {"hjemmel": [{"type": "lovbekendtgørelse", "nr": 7, "aar": 2020, "bestemmelser": ["§ 5, stk. 2", "§ 16 C", "§ 44"], "citat": "lovbekendtgørelse nr. 7 af 1. januar 2020"},
                        {"type": "lov", "nr": 8, "aar": 2020, "bestemmelser": [], "citat": "lovbekendtgørelse nr. 7 af 1. januar 2020"},
                        {"type": "lov", "nr": 7, "aar": 2020, "bestemmelser": [], "citat": "lov nr. 7 af 1. januar 2020 om pærer"}],
            "eu": [{"type": "direktiv", "aar": 2010, "nr": 31, "citat": "gennemfører direktiv 2010/31/EU om æbler"}],
            "klage": [{"afgoerelse_af": "Æblestyrelsen", "klageinstans": "Frugtklagenævnet", "bestemmelse": "§ 9", "citat": "Æblestyrelsens afgørelser kan påklages   til Frugtklagenævnet."}],
            "tilsyn": [{"myndighed": "Æblestyrelsen", "citat": "fører tilsyn med æblerne"}]}
    led, frafald = kontrol(svar, opg)
    assert led["hjemmel"] == [{"dok": "lta-2020-7", "citat": "lovbekendtgørelse nr. 7 af 1. januar 2020", "bestemmelser": ["§ 5, stk. 2", "§ 16 C"]}] and frafald == 4
    assert led["eu"][0]["retsakt"] == "eu-dir-2010-31" and led["klage"][0]["klageinstans"] == "Frugtklagenævnet" and led["tilsyn"] == [] and led["henviser"] == []
    docs = {"lta-2020-7": {"gaeldende_version": "lta-2025-1"}, "lta-2025-1": {}, "lta-2021-3": {}}
    facit = [{"id": "lta-2020-9", "runde": 1, "gruppe": "forskrift", "domaene": "byggeri", **led, "frafald": frafald},
             {"id": "retsinfo-1", "runde": 1, "gruppe": "vejledning", "domaene": "byggeri", "hjemmel": [], "eu": [], "klage": [], "tilsyn": [], "frafald": 0,
              "henviser": [{"dok": "lta-2020-9", "citat": "x"}, {"dok": "lta-2021-3", "citat": "y"}]}]
    kanter = [{"from": "lta-2025-1", "type": "hjemmel_for", "to": "lta-2020-9", "metode": E.PRAEAMBEL, "from_bestemmelse": ["§ 5, stk. 2", "§ 17"]},
              {"from": "lta-2021-3", "type": "hjemmel_for", "to": "lta-2020-9", "metode": E.METODE},
              {"from": "lta-2020-9", "type": "implementerer_EU", "to": "eu-dir-2010-31"}, {"from": "lta-2020-9", "type": "implementerer_EU", "to": "eu-dir-1999-1"},
              {"from": "retsinfo-1", "type": "henviser_til", "to": "lta-2020-9"}, {"from": "retsinfo-1", "type": "henviser_til", "to": "eu-dir-1999-1"}]
    reg = {"nodes": [{"id": "sty-aeble", "type": "styrelse", "navn": "Æblestyrelsen"}, {"id": "naevn-frugt", "type": "klagenævn", "navn": "Frugtklagenævnet"}],
           "edges": [{"from": "naevn-frugt", "type": "klageinstans", "to": "sty-aeble"}]}
    tal, afv = maal(facit, docs, kanter, reg, {"lta-2020-9": {"eu": ["32010L0031", "32011R0305"]}})
    assert tal["hjemmel_for"] == pr(1, 1, 0) and tal["hjemmel_for, kun Retsinformations felt"] == pr(0, 1, 1) and tal["bestemmelser (paragrafnummer)"] == pr(1, 1, 1)
    assert tal["implementerer_EU"] == pr(1, 1, 0) and tal["EU-retsakter i XML-metadata (ikke brugt til kanter)"] == pr(1, 1, 0) and tal[VEJLEDNING] == pr(1, 0, 1) | {"forkerte": None, "praecision": None}
    assert tal["klageinstans er en node"] == pr(1, 0, 0) == tal["klagekant mellem de to noder"] and pr(0, 0, 0)["praecision"] is None
    assert {"id": "lta-2020-9", "maal": "bestemmelser", "art": "facit uden kant", "led": "lta-2020-7: § 16 c"} in afv and "| hjemmel_for | 1 | 1 | 0 | 50 % | 100 % |" in readme({1: tal}, facit)
    assert f"| {VEJLEDNING} | 1 | – | 1 | – | 50 % |" in readme({1: tal}, facit) and "### Runde 1 (udvikling)" in readme({1: tal}, facit)
    assert "Rettet efter gennemsyn: 1 dokumenter. Rettet, fordi opgaven først viste en klippet tekst: 1 dokumenter." in readme({1: tal}, [{**facit[0], "rettet": "x"}, {**facit[1], "rettet": "y", "genlaest": "2026-12-25"}])
    assert "### Runde 2 (kontrol, første måling før rettelser efter runden)" in readme({1: tal, 2: tal}, facit, {2: tal})
    skift = [{**kanter[0], "affattet_ved": "lta-2026-1"}, *kanter[1:], {"from": "naevn-frugt", "type": "klageinstans", "to": "lta-2020-9", "omdoebt_ved": ["lta-2026-3", "lta-2026-2"]},
             {"from": "sty-aeble", "type": "tilsyn", "to": "lta-2020-9"}]
    tal3, afv3 = maal(facit, docs, skift, reg, {})
    assert not {"hjemmel_for", "bestemmelser (paragrafnummer)", "klageinstans pr. forskrift", "afgørende myndighed på klagekanten"} & set(tal3)
    assert tal3["hjemmel_for, kun Retsinformations felt"] == tal["hjemmel_for, kun Retsinformations felt"] == pr(0, 1, 1)
    assert tal3["implementerer_EU"] == pr(1, 1, 0) and tal3["klageinstans er en node"] == pr(1, 0, 0) and tal3["tilsynsmyndighed pr. forskrift"] == pr(0, 1, 0) and tal3[VEJLEDNING] == tal[VEJLEDNING]
    holdt = [{"runde": 1, **a} for a in afv3 if a["art"] == UDE]
    assert holdt == [{"runde": 1, "id": "lta-2020-9", "maal": "hjemmel_for", "art": UDE, "led": "lta-2026-1"}, {"runde": 1, "id": "lta-2020-9", "maal": "klageinstans pr. forskrift", "art": UDE, "led": "lta-2026-2, lta-2026-3"}]
    assert not any(a["art"] == UDE for a in afv) and UDE not in readme({1: tal}, facit)
    assert "så 1 af de 2 dokumenter er holdt ude" in readme({1: tal3}, facit, ude=holdt) and "Holdt ude pr. mål: hjemmel_for 1 (runde 1: 1); klageinstans pr. forskrift 1 (runde 1: 1)." in readme({1: tal3}, facit, ude=holdt)
    assert readme({1: tal3}, facit, ude=holdt).endswith("klageinstans pr. forskrift 1 (runde 1: 1). de er ikke målt på anden måde.\n\n## Forbehold" + readme({1: tal}, facit).split("## Forbehold")[1])
    dom = lambda slags, i, d="right", forkerte=(), **x: {"slags": slags, "id": i, "dom": d, "forkerte": list(forkerte), "mangler": [], **x}
    liste = [dom("indledning", "lta-2020-9", "wrong", gennemsyn=True), dom("indledning", "lta-2020-8"), dom("omdoebt", "A:klageinstans:naevn-frugt:lta-2020-9", dommer_a={}, dommer_b={}),
             dom("omdoebt", "A:tilsyn:sty-aeble:lta-2020-9", "wrong", ["sty-aeble"]), dom("laeser", "D:203:tilsyn:sty-aeble:lta-2020-7", dommer_a=None, dommer_b={}),
             dom("indledning", "lta-2020-8", "wrong", gennemsyn=True, dommer_a={}, dommer_b=None), dom("indledning", "lta-2020-9", runde=2, dommer_a={}, dommer_b={})]
    bedoemt = aendringsdomme(liste, holdt)
    assert "de 1 led, hvor de ikke begge sagde rigtig" in bedoemt and "Navneskift, gennemgående eller i nævnte paragraffer: 1 af 2 kanter rigtige; ny eller ændret indledning: 1 af 2 forskrifter rigtige; læserens rettelser 2026-11-27 (JGA-201 og JGA-203) og 2026-12-20 (JGA-554): 1 af 1 kanter rigtige." in bedoemt
    assert "I 1 af de 2 forkerte mangler et led, uden at nogen kant er forkert (lta-2020-8). I 1 er en kant forkert (A:tilsyn:sty-aeble:lta-2020-9). På de dokumenter og mål, der er holdt ude her, er 2 af 2 domme rigtige." in bedoemt
    assert "er 0 af 0 domme rigtige; 2 af dem har ingen dom." in aendringsdomme([dom("laeser", "x")], holdt) and "holdt ude her" not in aendringsdomme(liste, [])
    assert "sessionens hovedmodel; 2 led har kun den ene models dom), og de 1 led" in bedoemt and bedoemt.endswith(" Dommene er afsagt 2026-11-28; de led, rettelserne samme dag ændrede, er dømt igen (1 linjer med `runde`;"
                                                                                                                     " `MANIFEST.md`, evalueringsafsnittet, nævner rettelserne). Den seneste dom pr. led står sidst i filen og gælder.")
    sonnet = aendringsdomme([dom("laeser", "x", dommer_a={}, dommer_b={}, dommer_b_model="Sonnet", runde=2, dato="2026-12-20")], [])
    assert "en agent på sessionens hovedmodel; for 1 led var den anden dommer en Sonnet-agent), og" in sonnet and "dømt igen" not in sonnet and sonnet.endswith("2026-11-28; 1 led er dømt 2026-12-20 (feltet `dato`). Den seneste dom pr. led står sidst i filen og gælder.")
    assert aendringsdomme([dom("laeser", "x", dommer_a={}, dommer_b={})], []).endswith("sessionens hovedmodel), og de 0 led, hvor de ikke begge sagde rigtig, er afgjort af et gennemsyn. Læserens rettelser 2026-11-27 (JGA-201 og JGA-203) og 2026-12-20 (JGA-554):"
        " 1 af 1 kanter rigtige. Bedømmelsen dækker alle forskrifter og kanter med de to felter, ikke kun dem i facit. Den måler, om det læste er rigtigt, ikke genfinding: en ændringsforskrift, hvis tekst ikke er hentet, ses ikke."
        " Dommene er afsagt 2026-11-28. Den seneste dom pr. led står sidst i filen og gælder.")
    assert aendringsdomme([dom("laeser", "x"), dom("indledning", "y", dato="2026-12-17"), dom("titelfodnote", "z", dato="2026-12-17")], []).endswith(
        " Dommene er afsagt 2026-11-28; 2 led er dømt 2026-12-17 (feltet `dato`). Den seneste dom pr. led står sidst i filen og gælder.")
    assert bedoemt in readme({1: tal3}, facit, ude=holdt, domme=liste) and "ikke målt på anden måde" not in readme({1: tal3}, facit, ude=holdt, domme=liste)
    tal5, afv5 = maal(facit, docs, [*kanter[:2], {**kanter[2], "affattet_ved": "lta-2026-4"}, *kanter[3:], {"from": "sty-aeble", "type": "tilsyn", "to": "lta-2020-9", "omdoebt_ved": ["lta-2026-5"]}], reg, {})
    assert not {"implementerer_EU", "tilsynsmyndighed pr. forskrift"} & set(tal5) and tal5["hjemmel_for"] == tal["hjemmel_for"] and tal5["klageinstans pr. forskrift"] == tal["klageinstans pr. forskrift"]
    assert [(a["maal"], a["led"]) for a in afv5 if a["art"] == UDE] == [("implementerer_EU", "lta-2026-4"), ("tilsynsmyndighed pr. forskrift", "lta-2026-5")]
    tal6, afv6 = maal(facit, {**docs, "lta-2020-9": {"titelfodnote_affattet_ved": "lta-2026-6"}}, kanter, reg, {})
    assert "implementerer_EU" not in tal6 and tal6["hjemmel_for"] == tal["hjemmel_for"] and [(a["maal"], a["led"]) for a in afv6 if a["art"] == UDE] == [("implementerer_EU", "lta-2026-6")]
    fjernet = [{"from": "naevn-frugt", "type": "klageinstans", "aendret_ved": ["lta-2026-8"]}, {"from": "dom-domstolene", "type": E.PROEVELSE, "aendret_ved": ["lta-2026-9"]}]
    tal7, afv7 = maal(facit, {**docs, "lta-2020-9": {"foraeldede_kanter": fjernet}}, kanter, reg, {})
    assert not {"klageinstans pr. forskrift", "afgørende myndighed på klagekanten"} & set(tal7) and tal7["tilsynsmyndighed pr. forskrift"] == tal["tilsynsmyndighed pr. forskrift"] and tal7["hjemmel_for"] == tal["hjemmel_for"]
    assert [(a["maal"], a["led"]) for a in afv7 if a["art"] == UDE] == [("klageinstans pr. forskrift", "lta-2026-8")]
    afv8 = maal(facit, {**docs, "lta-2020-9": {"foraeldede_kanter": [{"from": "sty-aeble", "type": "tilsyn", "aendret_ved": ["lta-2026-8"]}]}}, kanter, reg, {})[1]
    assert [(a["maal"], a["led"]) for a in afv8 if a["art"] == UDE] == [("tilsynsmyndighed pr. forskrift", "lta-2026-8")]
    navn = lambda *x: [{"id": "lta-2025-9", "runde": 1, "gruppe": "forskrift", "hjemmel": [], "eu": [], "tilsyn": [], "klage": [{"klageinstans": n} for n in x]}]
    tal7, _ = maal(navn("Dansk Vand- og Spildevandsforening", "Kommunalbestyrelsen", "Pærenævnet"), {}, [{"from": "org-danva", "type": "klageinstans", "to": "lta-2025-9"}], reg, {})
    assert tal7["klageinstans er en node"] == pr(2, 0, 1) and tal7["klageinstans pr. forskrift"] == pr(1, 0, 1)
    ret = {**reg, "nodes": [*reg["nodes"], {"id": "dom-landsretterne", "type": "domstol", "navn": "Landsretterne"}]}
    assert maal(navn("landsretten"), {}, [], ret, {})[0]["klageinstans er en node"] == pr(1, 0, 0) and maal(navn("landsretten"), {}, [], reg, {})[0]["klageinstans er en node"] == pr(0, 0, 1)
    afl = {"lta-2007-1": {"gaeldende_version": "lta-2020-2", "afloeser_fra": "lta-2007-1"}, "lta-2020-2": {}}
    f2 = [{"id": "lta-2025-9", "runde": 1, "gruppe": "forskrift", "hjemmel": [{"dok": "lta-2020-2", "bestemmelser": ["§ 2"]}, {"dok": "lta-2007-1", "bestemmelser": ["§ 3"]}],
           "eu": [], "klage": [], "tilsyn": []}]
    k2 = [{"from": lov, "type": "hjemmel_for", "to": "lta-2025-9", "metode": E.METODE, "from_bestemmelse": [b]} for lov, b in (("lta-2007-1", "§ 3"), ("lta-2020-2", "§ 2"))]
    tal2, _ = maal(f2, afl, k2, reg, {})
    assert tal2["hjemmel_for"] == pr(2, 0, 0) and tal2["bestemmelser (paragrafnummer)"] == pr(2, 0, 0), tal2
    docs = {f"lta-2020-{n}": {"id": f"lta-2020-{n}", "navn": f"Lov om pærer {n}", "type": "lovbekendtgørelse", "retsomraade": "skat"} for n in range(1, 5)}
    docs["lta-2021-5"] = {"id": "lta-2021-5", "navn": "Bekendtgørelse om æbler", "type": "bekendtgørelse", "retsomraade": "byggeri"}
    kant = lambda fra, type_, til, **x: {"from": fra, "type": type_, "to": til, "beskrivelse": "Sætningen.", "metode": E.BESTEMMELSE, "to_bestemmelse": ["§ 9"], **x}
    kanter = [kant("naevn-frugt", "klageinstans", f"lta-2020-{n}", afgoerelse_af=["sty-aeble"]) for n in (1, 2, 3)] + [
        kant("naevn-frugt", "klageinstans", "lta-2021-5"), {**kant("naevn-frugt", "klageinstans", "lta-2020-4"), "metode": E.METODE},
        kant("sty-aeble", "tilsyn", "lta-2020-4", to_bestemmelse=["§ 2", "§ 9"])]
    afsnit = {i: [("§ 2", "§ 2. Styrelsen fører tilsyn."), ("§ 9", "§ 9. Klage."), ("§ 9", "§ 9. Ny klage.")] for i in docs}.get
    navne = {"naevn-frugt": "Frugtklagenævnet", "sty-aeble": "Æblestyrelsen"}
    s = stikproeve(kanter, docs, navne, afsnit, 2, 7)
    assert s == stikproeve(kanter[::-1], docs, navne, afsnit, 2, 7) and [x["type"] for x in s] == ["klageinstans", "klageinstans", "tilsyn"]
    assert {x["dokument"]["id"] for x in s[:2]} < {"lta-2020-1", "lta-2020-2", "lta-2020-3"} and len({x["id"] for x in s}) == 3
    assert len({tuple(x["id"] for x in stikproeve(kanter, docs, navne, afsnit, 2, f)) for f in range(20)}) > 1 and s[0]["afgoerelse_af"] == ["Æblestyrelsen"]
    assert s[2] == {"id": "tilsyn|lta-2020-4|sty-aeble", "type": "tilsyn", "dokument": {"id": "lta-2020-4", "type": "lovbekendtgørelse", "nr": 4, "aar": 2020, "titel": "Lov om pærer 4"},
                    "myndighed": "Æblestyrelsen", "saetning": "Sætningen.", "bestemmelser": [{"bestemmelse": "§ 2", "tekst": "§ 2. Styrelsen fører tilsyn."},
                                                                                             {"bestemmelse": "§ 9", "tekst": "§ 9. Klage.\n\n§ 9. Ny klage."}]}
    domme = [{"id": "klageinstans|a|x", "dom": "right", "afgoerelse": "right"}, {"id": "klageinstans|b|x", "dom": "wrong", "afgoerelse": "none"},
             {"id": "klageinstans|c|x", "dom": "cannot-tell", "afgoerelse": "wrong", "gennemsyn": {"dom": "right", "afgoerelse": "wrong", "klasse": "afgoerelse-sammensat-ord"}},
             {"id": "klageinstans|d|x", "dom": "wrong", "afgoerelse": "none", "gennemsyn": {"dom": "wrong", "afgoerelse": "none", "klasse": "domstolsanke"}},
             {"id": "tilsyn|a|y", "dom": "wrong", "afgoerelse": "none", "gennemsyn": {"dom": "right", "afgoerelse": "none"}}, {"id": "tilsyn|b|y", "dom": "cannot-tell", "afgoerelse": "none"}]
    st = stikproevetal(domme, {"klageinstans|a|x", "klageinstans|c|x", "tilsyn|a|y", "tilsyn|b|y"})
    assert st["klageinstans"] == {"n": 4, "rigtige": 2, "forkerte": 2, "kan ikke afgøres": 0, "praecision": 50, "dommernes praecision": 33,
                                  "afgørende myndighed": {"rigtige": 1, "forkerte": 1}, "efter rettelser": {"n": 2, "rigtige": 2, "forkerte": 0, "praecision": 100}}
    assert st["tilsyn"]["praecision"] == 100 and st["tilsyn"]["kan ikke afgøres"] == 1 and st["tilsyn"]["dommernes praecision"] == 0 and "afgørende myndighed" not in st["tilsyn"]
    assert st["ændrede domme"] == 2 and st["klasser"] == {"domstolsanke": 1, "afgoerelse-sammensat-ord": 1}
    ret = [kant("dom-frugt", E.PROEVELSE, "lta-2021-5"), {**kant("dom-frugt", E.PROEVELSE, "lta-2020-1"), "dokumentstatus": "historisk"}]
    assert [x["id"] for x in stikproeve(kanter + ret, docs, {**navne, "dom-frugt": "Frugtretten"}, afsnit, 5, 7, (E.PROEVELSE,))] == [f"{E.PROEVELSE}|lta-2021-5|dom-frugt"]
    pst = stikproevetal([{"id": f"{E.PROEVELSE}|a|x", "dom": "right", "afgoerelse": "none"}, {"id": f"{E.PROEVELSE}|b|x", "dom": "wrong", "afgoerelse": "none"}], {f"{E.PROEVELSE}|a|x"}, (E.PROEVELSE,))
    assert pst[E.PROEVELSE]["praecision"] == 50 and pst[E.PROEVELSE]["efter rettelser"] == {"n": 1, "rigtige": 1, "forkerte": 0, "praecision": 100} and "senere runder" not in pst[E.PROEVELSE]
    to = stikproevetal([{"id": f"{E.PROEVELSE}|a|x", "dom": "wrong", "afgoerelse": "none"}, {"id": f"{E.PROEVELSE}|a|x", "dom": "right", "afgoerelse": "none", "runde": 2},
                        {"id": f"{E.PROEVELSE}|c|x", "dom": "right", "afgoerelse": "none", "runde": 2}], {f"{E.PROEVELSE}|a|x", f"{E.PROEVELSE}|c|x"}, (E.PROEVELSE,))[E.PROEVELSE]
    assert (to["n"], to["praecision"], to["senere runder"]) == (1, 0, 2) and to["efter rettelser"] == {"n": 2, "rigtige": 2, "forkerte": 0, "praecision": 100}
    assert "| 2 | 1 | 1 | 0 | 50 % | 50 % | – |" in readme({1: tal}, facit, None, st, pst) and "## Domstolsprøvelse" not in readme({1: tal}, facit, None, st)
    assert "findes 1 i kataloget nu: 1 rigtige, 0 forkerte og 0, der ikke kan afgøres (præcision 100 %)" in readme({1: tal}, facit, None, st, pst) and "{" not in readme({1: tal}, facit, None, st, pst)
    md = readme({1: tal}, facit, None, st)
    assert "| klageinstans | 4 | 2 | 2 | 0 | 50 % | 33 % | 1 af 2 (50 %) |" in md and "| domstolsanke | 1 |" in md and "2 domme er ændret ved gennemsyn" in md
    g_hoved = {"maal": "m", "titel": "Titel", "enhed": "sætninger", "note": "Note.", "klasser": {"a": ["fundet", "fundet af læseren"], "b": ["mangler", "ikke fundet"], "c": ["udenfor", "tæller ikke"], "d": ["mangler", "uden led"]}}
    g_led = [{"maal": "m", "id": str(n), "klasse": k} for n, k in enumerate("aaabcc")]
    g_afsnit = "\n".join(genfindingsafsnit([g_hoved, *g_led, {"maal": "andet", "id": "x", "klasse": "b"}]))
    assert "### Titel\n\nNote.\n\n| Klasse | Sætninger | Tæller som |" in g_afsnit and "uden led" not in g_afsnit
    assert "| fundet af læseren | 3 | fundet |\n| ikke fundet | 1 | mangler |\n| tæller ikke | 2 | udenfor |\n\nGenfinding: 3 af 4 (75 %)." in g_afsnit
    assert "\n\nPræcision: 3 af 4 (75 %)." in "\n".join(genfindingsafsnit([{**g_hoved, "tal": "Præcision"}, *g_led]))
    g_udtag = "\n".join(genfindingsafsnit([{**g_hoved, "population": 300, "froe": 7, "fundet": 90}, *g_led]))
    assert "Udtaget er 6 af 300 sætninger (frø 7). De 1 manglende svarer til omkring 50 i hele populationen (95 %-interval 9-169). Med de 240 fundne er genfindingen omkring 83 % (59-96 %)." in g_udtag
    g_lag = "\n".join(genfindingsafsnit([{**g_hoved, "tal": "Præcision", "lag": {"x": 900, "y": 100}}, *({"maal": "m", "id": f"{lag}{n}", "klasse": k, "lag": lag} for lag, ks in (("x", "aaab"), ("y", "aac")) for n, k in enumerate(ks))]))
    assert "| x | 900 | 4 | 3 | 1 | 75,0 % | 30,1-95,4 % |\n| y | 100 | 2 | 2 | 0 | 100,0 % | 34,2-100,0 % |" in g_lag
    assert g_lag.endswith("Vægtet efter populationen er præcisionen 77,5 % (95 %-interval 36,5-95,9 %). Vægtene: x 90,0 %, y 10,0 %.")
    g_tomt = [{**g_hoved, "lag": {"x": 900, "y": 100}}, {"maal": "m", "id": "1", "klasse": "c", "lag": "y"}]
    g_uafgjort = "\n".join(genfindingsafsnit([*g_tomt, {"maal": "m", "id": "2", "klasse": "a", "lag": "x"}]))
    assert "| y | 100 | 0 | 0 | 0 | – | – |" in g_uafgjort and g_uafgjort.endswith("Vægtene: x 100,0 %.") and "Vægtet" not in "\n".join(genfindingsafsnit(g_tomt))
    for tomt in (g_hoved, {**g_hoved, "fundet": 5}, {**g_hoved, "population": 300, "froe": 7, "fundet": 90}):
        assert genfindingsafsnit([tomt])[-1] == "Ingen led er dømt."
    assert wilson(0, 10)[0] == 0.0 and wilson(10, 10)[1] == 1.0 and "## Genfinding" not in readme({1: tal}, facit)
    assert readme({1: tal}, facit, genf=[g_hoved, *g_led]).index("## Genfinding") < readme({1: tal}, facit, genf=[g_hoved, *g_led]).index("## Forbehold")
    print("selftest ok")


if __name__ == "__main__":
    kommando = sys.argv[1] if len(sys.argv) > 1 else ""
    if kommando == "selftest":
        selftest()
    elif kommando == "udtag":
        print(json.dumps(skriv_udtag(), ensure_ascii=False))
    elif kommando == "saml":
        print(json.dumps(saml(), ensure_ascii=False))
    elif kommando == "maal":
        docs, tx = poster()
        facit = [json.loads(x) for x in (UD / "facit.jsonl").open(encoding="utf-8")]
        with (E.KAT / "kanter.jsonl").open(encoding="utf-8") as f:
            ids = {x["id"] for x in facit}
            vist = {i: set(re.findall(r"^\[([^\]]+)\]", (EVAL / "opgaver" / f"{i}.txt").read_text(encoding="utf-8"), re.MULTILINE)) for i in ids}
            kanter, findes = [], set()
            for k in map(json.loads, f):
                if k.get("metode") == E.BESTEMMELSE:
                    findes.add(kantid(k))
                if (k["from"] in ids or k["to"] in ids) and (k.get("metode") != E.BESTEMMELSE or set(k["to_bestemmelse"]) & vist[k["to"]]):
                    kanter.append(k)
        reg = E.P.yaml.load(E.P.REG.read_text(encoding="utf-8"), Loader=E.P.yaml.CSafeLoader)
        maalt = {n: maal([f for f in facit if f["runde"] == n], docs, kanter, reg, tx) for n in sorted({f["runde"] for f in facit})}
        tal = {n: t for n, (t, _) in maalt.items()}
        for n in [n for n in tal if n > 1 and not (UD / f"kontrol-{n}.json").exists()]:
            (UD / f"kontrol-{n}.json").write_text(json.dumps(tal[n], ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        foerste = {n: json.loads(f.read_text(encoding="utf-8")) for n in tal if (f := UD / f"kontrol-{n}.json").exists()}
        stik = stikproevetal(list(map(json.loads, f.open(encoding="utf-8"))), findes) if (f := UD / "stikproeve-domme.jsonl").exists() else None
        proeve = stikproevetal(list(map(json.loads, f.open(encoding="utf-8"))), findes, (E.PROEVELSE,)) if (f := UD / f"{E.PROEVELSE}-stikproeve-domme.jsonl").exists() else None
        afvigelser = [{"runde": n, **a} for n, (_, afv) in maalt.items() for a in afv]
        domme = list(map(json.loads, f.open(encoding="utf-8"))) if (f := UD / "aendringer-domme.jsonl").exists() else []
        genf = list(map(json.loads, f.open(encoding="utf-8"))) if (f := UD / "genfinding.jsonl").exists() else []
        (UD / "README.md").write_text(readme(tal, facit, foerste, stik, proeve, [a for a in afvigelser if a["art"] == UDE], domme, genf), encoding="utf-8")
        (EVAL / "afvigelser.jsonl").write_text("".join(map(E.linje, afvigelser)), encoding="utf-8")
        print(json.dumps({**tal, UDE: dict(collections.Counter(f"runde {a['runde']}, {a['maal']}" for a in afvigelser if a["art"] == UDE)), **({"stikprøve": stik} if stik else {}), **({"domstolsprøvelse": proeve} if proeve else {})}, ensure_ascii=False, indent=1))
    elif kommando == "stikproeve":
        proeve = sys.argv[2:] == [E.PROEVELSE]
        if not (f := UD / (f"{E.PROEVELSE}-stikproeve.jsonl" if proeve else "stikproeve.jsonl")).exists():
            docs, _ = poster()
            reg = E.P.yaml.load(E.P.REG.read_text(encoding="utf-8"), Loader=E.P.yaml.CSafeLoader)
            froe, n = PROEVE if proeve else STIKPROEVE
            s = stikproeve(list(map(json.loads, (E.KAT / "kanter.jsonl").open(encoding="utf-8"))), docs, {x["id"]: x["navn"] for x in reg["nodes"]},
                           lambda i: T.afsnit(gzip.decompress(T.sti(i).read_bytes()).decode("utf-8", "replace")), n, froe, *([(E.PROEVELSE,)] if proeve else []))
            f.write_text("".join(map(E.linje, s)), encoding="utf-8")
        print(json.dumps(collections.Counter(json.loads(x)["type"] for x in f.open(encoding="utf-8")), ensure_ascii=False))
    else:
        sys.exit(__doc__)
