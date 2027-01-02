#!/usr/bin/env python3
"""Før de daterede ændringer i skiftelisten (SKIFTELISTE i populate.py) ind i registry.yaml på deres dag.

    python3 skift.py proev [DATO] [--alle] [--laeser]   # øvelse i hukommelsen: hvad ville blive ført ind pr. DATO (i dag, når den mangler), og hvad holdes ude
                                                        # og hvorfor; --alle tager også hver kommende dag i listen i rækkefølge. Skriver intet
    python3 skift.py anvend [DATO] [--laeser]           # samme afgørelse; skriver registry.yaml og journalen raw/populate/DATO-skift.kontrol.json.
                                                        # DATO må ikke ligge efter i dag
    python3 skift.py citater [--kun-cache]              # slå hvert citat i listens skift op på sin side og skriv udfaldet og dagen på citatet i listen;
                                                        # --kun-cache bruger kun de sider, der er hentet inden for 7 dage, og henter intet
    python3 skift.py forfaldne [DATO]                   # koden er 1, når en godkendt post med dag til og med DATO (i dag) kan føres ind og ikke er det, eller når
                                                        # registeret eller listen er forkert; en godkendt post, der kun venter på et åbent spørgsmål
                                                        # eller en anden post, nævnes med sin grund og giver ikke 1. Skriver intet
    python3 skift.py selftest

En post føres ind, når dens dag er kommet, og
1. den ikke er ført ind før (registeret har dens ret_til, eller en journal nævner den),
2. dens seneste dom i reviewer er »holder«,
3. hvert af dens citater er genfundet ordret af citater. Et citat uden opslag tæller ikke som genfundet. Med --laeser er læserens »holder« nok for et citat uden
   opslag; et citat, der er slået op og ikke fundet, holder altid posten ude,
4. intet åbent spørgsmål (listens aabne) nævner dens element eller en ende af dens relation,
5. registeret stadig har dens nu.
Poster i samme lovændring føres ind sammen eller slet ikke; se grupper(). En post kan selv nævne sin lovændring i feltet lovaendring (tekst).
To navne, der kun er næsten ens, afvises, og rapporten nævner en post, der er alene om sit navn.
Har en af dem en anden dag end de andre, og nævner intet citat den dag, holdes de alle ude; se uden_dag(). Passer en godkendt post hverken med
nu eller ret_til, eller består registeret ikke kontrollen bagefter, skrives intet, og koden er 1. Poster, der holdes ude, er ikke en fejl.
Kræver projektet i legoleze/pyproject.toml (SQLAlchemy og Alembic).
"""
from __future__ import annotations

import contextlib
import copy
import datetime
import hashlib
import io
import json
import re
import sys
import tempfile
from collections import Counter, defaultdict
from pathlib import Path
from typing import NamedTuple
from zoneinfo import ZoneInfo

import populate as P
import register as R
from skema import CLAIM_FIELDS, EMPTY, PRIMARY, foraeldet

HOLDT = {"dom": "ikke godkendt af den seneste læser", "citat": "et citat er ikke slået op eller ikke genfundet", "spoergsmaal": "rører et åbent spørgsmål",
         "dato": "lovændringens poster har ikke samme dag",
         "journal": "står som ført ind i en journal, men registeret har den gamle værdi", "passer-ikke": "registeret har hverken nu eller ret_til",
         "venter": "venter på en anden post"}
AFVENTER = {"spoergsmaal", "venter", "passer-ikke"}
MAANEDER = ("januar", "februar", "marts", "april", "maj", "juni", "juli", "august", "september", "oktober", "november", "december")
SIDST = "efter de andre poster"
HENVISNING = re.compile(r"\bpost (\d+)(?:-(\d+))?(?: og (\d+))?")


def adresse(url: str) -> str:
    return re.sub(r"^https?://(?:www\.)?|/(?:pdf|xml|html)?$", "", url)


# ---------------------------------------------------------------- citater

def noegle(b: dict) -> str:
    return hashlib.sha1(f"{b['url']}\n{b['citat']}".encode()).hexdigest()[:12]


def genfundet(b: dict) -> bool | None:
    """Udfaldet af det seneste opslag; None, når citatet ikke er slået op, eller citatet eller adressen er rettet siden."""
    o = b.get("opslag") or {}
    return o["genfundet"] if o.get("noegle") == noegle(b) else None


def citater(kun_cache: bool, i_dag: str) -> int:
    raa = P.SKIFTELISTE.read_text(encoding="utf-8")
    liste = json.loads(raa)
    sider, uden = {}, []
    for url in P.urls({"skift": liste["skift"]}):
        status, tekst = P.fetch(url) if not kun_cache or P.gemt(url)[2] else ("ukendt", "ikke i cachen")
        if status == "ukendt":
            uden.append(f"  ikke slået op: {url} ({tekst[:80]})")
        else:
            sider[url] = (status, f" {P.norm(tekst)} ")
    tal, mangler = Counter(), []
    for nr, post in enumerate(liste["skift"]):
        for b in post["belaeg"]:
            if b["url"] in sider:
                status, tekst = sider[b["url"]]
                fundet = status == "ok" and f" {P.norm(b['citat'])} " in tekst
                b["opslag"] = {"genfundet": fundet, "dag": i_dag, "noegle": noegle(b)}
                if not fundet:
                    mangler.append(f"  ikke genfundet: post {nr} {post['element']} {post['felt']}: {b['url']}: {b['citat'][:100]}")
            tal[genfundet(b)] += 1
    if P.SKIFTELISTE.read_text(encoding="utf-8") != raa:
        raise R.Afvist("skiftelisten er ændret, mens citaterne blev slået op; intet skrevet")
    P.SKIFTELISTE.write_text(json.dumps(liste, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{tal[True]} citater genfundet, {tal[False]} ikke genfundet, {tal[None]} uden opslag; {len(sider)} sider læst", *uden, *mangler, sep="\n")
    return 1 if mangler else 0


# ---------------------------------------------------------------- hvad der føres ind

def retsakt(s: dict, i: int) -> str | int:
    """Den retsakt, posten citerer først; en post uden citat står for sig selv."""
    return adresse(s["belaeg"][0]["url"]) if s["belaeg"] else i


def naevnte_dage(skift: list[dict]) -> list[set[str]]:
    """For hver post de af listens dage, dens citater nævner."""
    skrevet = {d: f" {int(d[8:])} {MAANEDER[int(d[5:7]) - 1]} {d[:4]} " for d in {s["dato"] for s in skift}}
    return [{d for b in s["belaeg"] for d, ord_ in skrevet.items() if ord_ in f" {P.norm(b['citat'])} "} for s in skift]


def uden_dag(skift: list[dict]) -> set[int]:
    """Posterne, hvis dag kan være skrevet forkert: hverken deres egne citater eller citaterne i de andre poster med samme dag og retsakt nævner
    den. En post, der er sat til en anden af retsaktens rigtige dage, er ikke med; den nævner rapporten, når dens citater viser det."""
    kendt = {(s["dato"], retsakt(s, i)) for i, (s, dage) in enumerate(zip(skift, naevnte_dage(skift), strict=True)) if s["dato"] in dage}
    return {i for i, s in enumerate(skift) if (s["dato"], retsakt(s, i)) not in kendt}


def navne(skift: list[dict]) -> list[str | None]:
    """Hver posts lovaendring. Et navn, der ikke er ren tekst, eller som kun ved tegn eller store bogstaver skiller sig fra et andet, ville dele
    en lovændring i to og afvises."""
    fejl, foerste = [], {}
    for i, s in enumerate(skift):
        if "lovaendring" not in s:
            continue
        navn = s["lovaendring"]
        if not isinstance(navn, str) or not navn or navn != navn.strip():
            fejl.append(f"post {i}: lovaendring skal være tekst uden mellemrum først eller sidst, ikke {navn!r}")
            continue
        j = foerste.setdefault(P.norm(navn), i)
        if skift[j]["lovaendring"] != navn:
            fejl.append(f"post {j} og {i}: lovaendring er næsten ens; skriv det samme navn eller to, der er tydeligt forskellige: {skift[j]['lovaendring']!r} og {navn!r}")
    if fejl:
        raise R.Afvist("feltet lovaendring i skiftelisten er forkert", *fejl)
    return [s.get("lovaendring") for s in skift]


def grupper(skift: list[dict]) -> list[list[int]]:
    """Posterne delt i lovændringer. Poster med samme dag og samme tekst i lovaendring er én lovændring, og ingen af reglerne nedenfor
    forbinder dem med andre poster. For poster uden feltet gælder: To poster med samme dag hører sammen, når de
    citerer den samme retsakt først, har samme element, eller den enes bemaerkning henviser til den anden (»post 503«), og en relation hører
    sammen med den post, der opretter en af dens ender eller ændrer dens status. En post, hvis bemaerkning siger, at den føres ind
    »efter de andre poster«, og de andre poster på dens element er en gruppe for sig (se afhaengigheder). En post, hvis dag kan være
    skrevet forkert (uden_dag), hører sammen med de samme poster på alle listens dage, så en forkert dag ikke deler en lovændring.
    De to sidste regler og en post med lovaendring: Er dens dag usikker, hører den sammen med posterne med samme lovaendring på alle listens
    dage. Skal den føres ind »efter de andre poster«, bliver den i sin lovændring, og hele lovændringen venter på de andre poster den dag."""
    alle, usikre = {s["dato"] for s in skift}, uden_dag(skift)
    dage = [alle if i in usikre else {s["dato"]} for i, s in enumerate(skift)]
    navngivet = navne(skift)
    leder = list(range(len(skift)))

    def rod(i: int) -> int:
        while leder[i] != i:
            i = leder[i]
        return i

    sidst = {(d, s["element"]) for i, s in enumerate(skift) if not navngivet[i] and SIDST in s.get("bemaerkning", "") for d in dage[i]}
    skifter = {(d, s["element"]) for i, s in enumerate(skift) if not navngivet[i] and s["felt"] in ("node", "status") for d in dage[i]}
    foerste: dict[tuple, int] = {}
    for i, s in enumerate(skift):
        element = s["element"]
        noegler = [(d, "lovaendring", navngivet[i]) if navngivet[i] else (d, element) for d in dage[i]]
        if not navngivet[i] and (s["dato"], element) not in sidst:
            noegler += [(d, "retsakt", retsakt(s, i)) for d in dage[i]]
            for a, b, c in HENVISNING.findall(s.get("bemaerkning", "")):
                for j in (*range(int(a), int(b or a) + 1), *([int(c)] if c else [])):
                    if j < len(skift) and not navngivet[j] and dage[i] & dage[j] and (skift[j]["dato"], skift[j]["element"]) not in sidst:
                        leder[rod(i)] = rod(j)
        if not navngivet[i] and s["felt"] == "kant":
            noegler += [(d, ende) for d in dage[i] for ende in element.split("|")[::2] if (d, ende) in skifter]
        for k in noegler:
            leder[rod(i)] = rod(foerste.setdefault(k, i))
    ud = defaultdict(list)
    for i in range(len(skift)):
        ud[rod(i)].append(i)
    return [ud[rod(i)] for i in range(len(skift))]


def afhaengigheder(i: int, skift: list[dict], gruppe: list[list[int]]) -> set[int]:
    """De andre poster, der skal være ført ind, før eller samtidig med at post i føres ind."""
    s, sti = skift[i], P.led(skift[i]["felt"])
    ud = set(gruppe[i])
    if any(SIDST in skift[j].get("bemaerkning", "") for j in gruppe[i]):
        ud |= {j for j, t in enumerate(skift) if t["dato"] == s["dato"] and not any(SIDST in skift[k].get("bemaerkning", "") for k in gruppe[j])}
    for j, t in enumerate(skift):
        samme_felt = t["dato"] <= s["dato"] and t["element"] == s["element"] and all(a == b for a, b in zip(P.led(t["felt"]), sti, strict=False))
        opretter_ende = t["felt"] == "node" and t["dato"] <= s["dato"] and s["felt"] == "kant" and s["ret_til"] and t["element"] in s["element"].split("|")[::2]
        if samme_felt or opretter_ende:
            ud.add(j)
    return ud - {i}


def egne_grunde(s: dict, aabne: list[dict], laeser: bool) -> dict[str, str]:
    """Betingelse 2-4 for én post: {art: grund} for hver, der ikke er opfyldt."""
    ud = {}
    dom = (s.get("reviewer") or ["ingen dom"])[-1].split(":")[0]
    if dom != "holder":
        ud["dom"] = f"den seneste dom er »{dom}«"
    fundet = [genfundet(b) for b in s["belaeg"]]
    if False in fundet or not fundet:
        ud["citat"] = f"{fundet.count(False)} af {len(fundet)} citater er ikke genfundet"
    elif None in fundet and not laeser:
        ud["citat"] = f"{fundet.count(None)} af {len(fundet)} citater er ikke slået op"
    dele = {s["element"], *s["element"].split("|")}
    if emner := [a["emne"] for a in aabne if dele & set([a["element"]] if isinstance(a["element"], str) else a["element"])]:
        ud["spoergsmaal"] = f"rører det åbne spørgsmål »{'« og »'.join(emner)}«"
    return ud


class Afgoerelse(NamedTuple):
    faerdige: set
    klar: list
    holdt: dict
    fejl: list


def afgoer(reg: dict, liste: dict, dag: str, foerte: set[int], laeser: bool, gruppe: list[list[int]]) -> Afgoerelse:
    """Posterne, hvis dag er kommet: dem, der ikke skal gøres noget ved, dem, der kan føres ind, dem, der holdes ude ({post: {art: grund}}),
    og de godkendte, som ikke kan føres ind, fordi registeret hverken har nu eller ret_til (de står også i holdt)."""
    skift, poster = liste["skift"], P.steder(reg)
    usikre = uden_dag(skift)
    faerdige, holdt, uvis, venter = set(), {}, [], []
    for i, s in enumerate(skift):
        if s["dato"] > dag:
            continue
        er_nu, er_ret_til = P.skiftet(poster, s)
        if s["nu"] == s["ret_til"] or not er_nu and (er_ret_til or i in foerte):
            faerdige.add(i)
            continue
        venter.append(i)
        holdt[i] = egne_grunde(s, liste["aabne"], laeser)
        if len(dage := Counter(skift[j]["dato"] for j in gruppe[i])) > 1:
            tvivl = [j for j in gruppe[i] if j in usikre]
            tvivl = [j for j in tvivl if skift[j]["dato"] != dage.most_common(1)[0][0]] or tvivl
            holdt[i]["dato"] = f"{HOLDT['dato']}, og citaterne bekræfter ikke dagen for {', '.join(f'post {j} ({skift[j]['dato']})' for j in tvivl)}"
        if not er_nu:
            uvis.append(i)
            holdt[i]["passer-ikke"] = HOLDT["passer-ikke"]
        elif i in foerte:
            holdt[i]["journal"] = HOLDT["journal"]
    kraever = {i: afhaengigheder(i, skift, gruppe) - faerdige for i in venter}
    fejl = [i for i in uvis if "dom" not in holdt[i] and all(skift[j]["dato"] == skift[i]["dato"] for j in kraever[i] - set(gruppe[i]))]
    aarsag = {i: {i} for i in venter if holdt[i]}
    koe = list(aarsag)
    while koe:
        j = koe.pop()
        for i in venter:
            if j in kraever[i] and i not in aarsag:
                aarsag[i] = aarsag[j]
                koe.append(i)
    for i, foerst in aarsag.items():
        if not holdt[i]:
            egne = sorted(j for j in kraever[i] if any(a != "venter" for a in holdt[j])) or sorted(foerst)
            holdt[i]["venter"] = f"venter på post {', '.join(map(str, egne[:12]))}{f' og {len(egne) - 12} mere' * (len(egne) > 12)}"
    return Afgoerelse(faerdige, [i for i in venter if i not in aarsag], {i: holdt[i] for i in venter if i in aarsag}, fejl)


# ---------------------------------------------------------------- hvordan det føres ind

def maerke(paastand: dict, belaeg: list[dict]) -> str:
    """Mærket på en påstand, listen ikke selv giver et: verificeret, når hver kilde og hver adresse i påstanden har et citat, der er genfundet,
    og en af dem er en officiel side; ellers sandsynlig."""
    fundet = {adresse(b["url"]) for b in belaeg if genfundet(b)}
    kilder = paastand["kilder"]
    adresser = {adresse(v) for v in [*kilder, *paastand.values()] if isinstance(v, str) and v.startswith("http")}
    return "verificeret" if kilder and adresser <= fundet and any(P.site(k) in PRIMARY for k in kilder) else "sandsynlig"


def udfyldt(s: dict, poster: dict[str, dict], reg: dict) -> object:
    """Postens ret_til med det, registeret kræver, og listen ikke nævner: mærker, på en ny relation emnerne fra dens ene ende (samme regel
    som populate.ajour) og på en ny node de felter, ingen har undersøgt. poster er registerets poster med de nye noder."""
    def med_maerke(p: dict) -> dict:
        p = {**p, "kilder": p.get("kilder") or list(dict.fromkeys(b["url"] for b in s["belaeg"]))}
        return p if "sikkerhed" in p else {**p, "sikkerhed": maerke(p, s["belaeg"])}

    til = copy.deepcopy(s["ret_til"])
    if s["felt"] == "tidligere_navne":
        return [med_maerke(p) for p in til]
    if s["felt"] == "kant" and til:
        if gammel := poster.get(s["element"]):
            return med_maerke({**gammel, **til})
        fra, typ, mod = s["element"].split("|")
        return {**med_maerke(til), "domaener": til["domaener"] if "domaener" in til else poster.get(mod if typ == "hjemmel_for" else fra, {}).get("domaener", [])}
    if s["felt"] != "node" or not til:
        return til
    node = {k: til[k] for k in ("id", "navn", "type", "ministerium", "status")} | {"domaener": til.get("domaener", []), "tidligere_navne": til.get("tidligere_navne", [])}
    for felt in CLAIM_FIELDS:
        node[felt] = {**copy.deepcopy(EMPTY[felt]), **med_maerke(til[felt])} if felt in til else P.uden_fund(node, felt, reg["nodes"])
    return {**node, "krydsref_moenstre": [], "note": "", **{k: v for k, v in til.items() if k not in node}}


def sat(post, sti: list[str], vaerdi):
    """En kopi af posten med værdien sat på stien; None fjerner feltet. Posten selv røres ikke, for to poster kan dele et objekt i filen."""
    if not sti:
        return vaerdi
    foerste, *rest = sti
    if isinstance(post, list):
        nr = int(foerste)
        if nr >= len(post) or not rest and vaerdi is None:
            raise R.Afvist(f"led {nr} i en liste kan ikke sættes")
        return [*post[:nr], sat(post[nr], rest, vaerdi), *post[nr + 1:]]
    ny = dict(post or {})
    if rest or vaerdi is not None:
        ny[foerste] = sat(ny.get(foerste), rest, vaerdi)
    else:
        ny.pop(foerste, None)
    return ny


def nedsatte(skift: list[dict], klar: list[int]) -> set[tuple]:
    """Mærkerne (element og sti) på de påstande, posterne ændrer, uden at alle deres citater er genfundet; de kan ikke længere være
    verificeret. Et mærke, listen selv giver, er ikke med."""
    ud, givet = set(), set()
    for s in (skift[i] for i in klar):
        sti, element = tuple(P.led(s["felt"])), s["element"]
        kant = "|" in element and not element.startswith("hul: ")
        if not kant and sti[:1] not in {(c,) for c in CLAIM_FIELDS}:
            continue
        paastand = () if kant else sti[:1]
        maerket = (element, *paastand, "sikkerhed")
        if sti == maerket[1:] or sti == paastand and "sikkerhed" in (s["ret_til"] or {}):
            givet.add(maerket)
        elif not all(map(genfundet, s["belaeg"])):
            ud.add(maerket)
    return ud - givet


def foer_ind(reg: dict, skift: list[dict], klar: list[int]) -> tuple[dict, dict[int, object]]:
    """Et nyt register med posterne ført ind, og den værdi, hver af dem gav; reg røres ikke."""
    poster, skrevet = P.steder(reg), {}
    orden = {"node": 0, "kant": 1}
    for i in sorted(klar, key=lambda i: (skift[i]["ret_til"] is None and not P.led(skift[i]["felt"]), orden.get(skift[i]["felt"], 2), i)):
        s = skift[i]
        sti, gammel = P.led(s["felt"]), poster.get(s["element"])
        if sti and gammel is None:
            raise R.Afvist(f"post {i}: {s['element']} findes ikke i registeret")
        skrevet[i] = udfyldt(s, poster, reg)
        ny = sat(gammel, sti, skrevet[i])
        if ny is None:
            del poster[s["element"]]
        else:
            poster[s["element"]] = ny
    for element, *sti in nedsatte(skift, klar):
        paastand = poster.get(element) if len(sti) == 1 else poster[element].get(sti[0])
        if paastand and paastand["sikkerhed"] == "verificeret":
            poster[element] = sat(poster[element], sti, "sandsynlig")
            skrevet |= {i: {**skrevet[i], "sikkerhed": "sandsynlig"} for i in klar if (skift[i]["element"], skift[i]["felt"]) == (element, "kant") and skrevet[i]}
    for element in dict.fromkeys(skift[i]["element"] for i in klar):
        for sti in foraeldet(poster.get(element) or {}):
            poster[element] = sat(poster[element], [*sti], None)
    liste = lambda sektion: [p for navn, p in poster.items() if sektion == ("huller" if navn.startswith("hul: ") else "edges" if "|" in navn else "nodes")]
    return {**reg, **{sektion: liste(sektion) for sektion in ("nodes", "edges", "huller")}}, skrevet


def aendrede(foer, efter, sti: tuple):
    """Stien til hvert sted, hvor de to værdier ikke er ens; en liste, der har fået en anden længde, er ændret som helhed."""
    if isinstance(foer, dict) and isinstance(efter, dict):
        for k in {**foer, **efter}:
            yield from aendrede(foer.get(k), efter.get(k), (*sti, k))
    elif isinstance(foer, list) and isinstance(efter, list) and len(foer) == len(efter):
        for nr, (a, b) in enumerate(zip(foer, efter, strict=True)):
            yield from aendrede(a, b, (*sti, str(nr)))
    elif foer != efter:
        yield sti


def kontrol(foer: dict, efter: dict, skift: list[dict], klar: list[int]) -> list[str]:
    """Hver grund til ikke at skrive: en ændring, ingen af posterne står for, en post, hvis ret_til ikke er der, og alt, register.tjek finder."""
    stier = defaultdict(list)
    for i in klar:
        stier[skift[i]["element"]].append(tuple(P.led(skift[i]["felt"])))
    for element, *sti in nedsatte(skift, klar):
        stier[element].append(tuple(sti))
    fejl, foer_poster, poster = [], P.steder(foer), P.steder(efter)
    for element in stier.keys() & foer_poster.keys() & poster.keys():
        a, b = foer_poster[element], poster[element]
        if "identifikatorer" in a:
            stier[element] += foraeldet({**a, "status": b.get("status"), "identifikatorer": {**a["identifikatorer"], "eli": (b.get("identifikatorer") or {}).get("eli")}})
    for r in R.raekker(foer, efter):
        navn = {"nodes": lambda p: p[0], "edges": lambda p: "|".join(p[:3]), "huller": lambda p: f"hul: {p[0]}"}.get(r.sektion, str)(r.post)
        felt = () if r.felt is None else (r.felt if isinstance(r.felt, str) else r.felt[0],)
        stederne = [felt] if felt == ("tidligere_navne",) else aendrede(r.foer, r.efter, felt)
        fejl += [f"{navn} {'.'.join(sti)}: ændringen hører ikke til en post, der føres ind" for sti in stederne
                 if not any(sti[:len(egen)] == egen for egen in stier[navn])]
    fejl += [f"post {i}: {skift[i]['element']} {skift[i]['felt']} har ikke fået sin ret_til" for i in klar if not P.skiftet(poster, skift[i])[1]]
    return fejl + R.tjek(efter)


class Trin(NamedTuple):
    dag: str
    afgoerelse: Afgoerelse
    skrevet: dict
    efter: dict
    fejl: list


def journaler() -> list[Path]:
    return sorted(P.SKIFTELISTE.parent.glob("*-skift.kontrol.json"))


def foert_ind(skift: list[dict]) -> set[int]:
    """Posterne, en journal siger er ført ind."""
    linjer = defaultdict(list)
    for fil in journaler():
        for j in json.loads(fil.read_text(encoding="utf-8"))["anvendt"]:
            linjer[j["dato"], j["element"], j["felt"]].append(j["efter"])
    return {i for i, s in enumerate(skift) if any(P.rummer(v, s["ret_til"]) for v in linjer[s["dato"], s["element"], s["felt"]])}


def forloeb(reg: dict, liste: dict, dag: str, alle: bool, laeser: bool, foerte: set[int]):
    """Ét trin for hver af listens dage til og med dag, i rækkefølge, og med alle også for de kommende; hvert trin bygger på det forrige."""
    skift, gruppe = liste["skift"], grupper(liste["skift"])
    foerte = set(foerte)
    for d in sorted({s["dato"] for s in skift if alle or s["dato"] <= dag}):
        a = afgoer(reg, liste, d, foerte, laeser, gruppe)
        fejl = [f"post {i}: {skift[i]['element']} {skift[i]['felt']}: {HOLDT['passer-ikke']}" for i in a.fejl]
        efter, skrevet = reg, {}
        if a.klar:
            try:
                efter, skrevet = foer_ind(reg, skift, a.klar)
                fejl += kontrol(reg, efter, skift, a.klar)
            except R.Afvist as ex:
                fejl += ex.args
        foerte |= skrevet.keys()
        yield Trin(d, a, skrevet, efter, fejl)
        reg = efter


# ---------------------------------------------------------------- det, en person læser

def gruppenavn(gruppe: list[int], skift: list[dict]) -> str:
    return skift[gruppe[0]].get("lovaendring") or Counter(skift[i]["belaeg"][0]["kilde"].split(",")[0] if skift[i]["belaeg"] else "uden citat" for i in gruppe).most_common(1)[0][0]


def rapport(trin: Trin, skift: list[dict], gruppe: list[list[int]], siden: str) -> str:
    """Trinnet i Markdown. Poster, der allerede blev holdt ude på en tidligere dag (til og med siden), er kun talt."""
    a, d = trin.afgoerelse, trin.dag
    nye = [i for i, s in enumerate(skift) if siden < s["dato"] <= d]
    gamle = [i for i in a.holdt if skift[i]["dato"] <= siden]
    navn = lambda i: f"post {i} {skift[i]['element']} ({skift[i]['felt']})"
    holdt = [i for i in nye if i in a.holdt]
    arter = Counter(art for i in holdt for art in a.holdt[i])
    alene = [i for i in holdt if a.holdt[i].keys() == {"venter"}]
    ud = [f"### {d}", "", f"{len(nye)} poster: {len([i for i in a.klar if i in nye])} føres ind, {len(holdt)} holdes ude, {len([i for i in nye if i in a.faerdige])} kræver intet (ført ind før, eller ændrer intet)."]
    if tidligere := [i for i in a.klar if i not in nye]:
        ud.append(f"Desuden føres {len(tidligere)} poster fra tidligere dage ind.")
    if gamle:
        ud.append(f"{len(gamle)} poster fra tidligere dage holdes stadig ude.")
    if holdt:
        ud += ["", f"Grunde (en post kan have flere): {', '.join(f'{HOLDT[art]} {arter[art]}' for art in HOLDT if arter[art])}. {len(alene)} poster holdes kun ude, fordi de venter på andre."]
    if a.klar:
        ud += ["", "Kontrol af registeret bagefter: " + ("OK." if not trin.fejl else "FEJL, så intet må skrives.")]
    dage = naevnte_dage(skift)
    if anden := [f"{navn(i)}: {', '.join(sorted(dage[i]))}" for i in nye if dage[i] and d not in dage[i] and skift[i]["dato"] == d]:
        ud += ["", f"**Se efter, om dagen er rigtig: {len(anden)} poster citerer en anden af listens dage og ikke {d}**", "", *(f"- {x}" for x in anden)]
    if alene_om := [f"{navn(i)}: {skift[i]['lovaendring']}" for i in nye if "lovaendring" in skift[i] and len(gruppe[i]) == 1]:
        ud += ["", f"**Se efter, om navnet er stavet rigtigt: {len(alene_om)} poster er alene om deres lovaendring**", "", *(f"- {x}" for x in alene_om)]
    nye_noder = {skift[i]["element"] for i, v in trin.skrevet.items() if skift[i]["felt"] == "node" and v}
    if uden_emner := [n["id"] for n in trin.efter["nodes"] if n["id"] in nye_noder and not n["domaener"]]:
        ud += ["", f"**Nye noder uden emner, som en person skal udfylde: {len(uden_emner)}**", "", *(f"- {x}" for x in uden_emner)]
    if trin.fejl:
        ud += ["", f"**{len(trin.fejl)} fejl**", "", *(f"- {x}" for x in trin.fejl[:200])]
    for art in ("føres ind", "holdes ude"):
        dele = {id(gruppe[i]): gruppe[i] for i in (a.klar if art == "føres ind" else holdt)}
        if dele:
            ud += ["", f"**Lovændringer, der {art}: {len(dele)}**", ""]
        for g in dele.values():
            if art == "føres ind":
                ind = [i for i in g if i in a.klar]
                ud += [f"- {gruppenavn(g, skift)}: {len(ind)} poster", f"  - {', '.join(map(navn, ind))}"]
                continue
            ude = [i for i in g if i in a.holdt]
            ud.append(f"- {gruppenavn(g, skift)}: {len(ude)} poster")
            grunde = defaultdict(list)
            for i in ude:
                grunde["; ".join(a.holdt[i].values())].append(i)
            ud += [f"  - {grund}: {', '.join(map(navn, poster))}" for grund, poster in grunde.items()]
    return "\n".join(ud) + "\n"


def godkendte_ude(a: Afgoerelse) -> list[int]:
    """Posterne, hvis dag er kommet, som den seneste læser har godkendt, og som registeret ikke har."""
    return sorted(i for i in (*a.klar, *a.holdt) if "dom" not in a.holdt.get(i, {}))


def forfaldne(trin: Trin | None, skift: list[dict], i_dag: str) -> str:
    """Advarslen om godkendte poster, hvis dag var før i dag, og som registeret endnu ikke har."""
    poster = [i for i in godkendte_ude(trin.afgoerelse) if skift[i]["dato"] < i_dag] if trin else []
    if not poster:
        return ""
    klar = [i for i in poster if i in trin.afgoerelse.klar]
    return (f"### Advarsel: {len(poster)} godkendte poster er forfaldne og ikke ført ind\n\n"
            f"{len(klar)} af dem kan føres ind nu med `skift.py anvend`; resten holdes ude af grundene nedenfor.\n\n"
            + "".join(f"- {skift[i]['dato']} post {i} {skift[i]['element']} ({skift[i]['felt']})\n" for i in poster) + "\n")


def tjek_forfaldne(dag: str) -> int:
    """Koden er 1, når en godkendt post kan føres ind, når en holdes ude af en grund uden for AFVENTER, og når et trin har fejl. »passer-ikke«
    er i AFVENTER, fordi posten kan bygge på en tilbageholdt post fra en tidligere dag; gør den ikke det, står den i trinnets fejl."""
    reg, liste = R.hent(P.REG), json.loads(P.SKIFTELISTE.read_text(encoding="utf-8"))
    skift = liste["skift"]
    klar, fejl, holdt = {}, {}, {}
    for trin in forloeb(reg, liste, dag, False, False, foert_ind(skift)):
        a = trin.afgoerelse
        klar |= dict.fromkeys(a.klar)
        fejl |= dict.fromkeys(trin.fejl)
        holdt = {i: a.holdt[i] for i in godkendte_ude(a) if i in a.holdt and i not in a.fejl}
    linje = lambda i: f"{skift[i]['dato']} post {i} {skift[i]['element']} ({skift[i]['felt']})" + (f": {'; '.join(holdt[i].values())}" if i in holdt else "")
    forkerte = [*fejl, *(linje(i) for i in holdt if holdt[i].keys() - AFVENTER)]
    venter = [linje(i) for i in holdt if not holdt[i].keys() - AFVENTER]
    for overskrift, linjer in (("Kan føres ind og er ikke ført ind", [linje(i) for i in klar]), ("Fejl i registeret eller skiftelisten", forkerte), ("Holdes ude", venter)):
        if linjer:
            print(f"### {overskrift}\n", *(f"- {x}" for x in linjer), "", sep="\n")
    print(f"Pr. {dag}: {len(klar)} godkendte poster kan føres ind og er ikke ført ind; {len(venter)} holdes ude; {len(forkerte)} fejl")
    return 1 if klar or forkerte else 0


def proev(dag: str, alle: bool, laeser: bool, i_dag: str) -> int:
    reg, liste = R.hent(P.REG), json.loads(P.SKIFTELISTE.read_text(encoding="utf-8"))
    skift = liste["skift"]
    gruppe, foerte = grupper(skift), foert_ind(skift)
    if dage := [s["dato"] for s in skift if s["dato"] < i_dag]:
        print(forfaldne(Trin(max(dage), afgoer(reg, liste, max(dage), foerte, laeser, gruppe), {}, reg, []), skift, i_dag), end="")
    print(f"## Daterede ændringer pr. {dag}{' og alle kommende dage' * alle}\n\nEt citat uden opslag {'tæller, når læseren har godkendt posten' if laeser else 'holder posten ude'}.\n")
    siden, galt = "", False
    for trin in forloeb(reg, liste, dag, alle, laeser, foerte):
        print(rapport(trin, skift, gruppe, siden))
        siden, galt = trin.dag, galt or bool(trin.fejl)
    if not siden:
        print(f"Ingen post i listen gælder pr. {dag}.")
    return 1 if galt else 0


def anvend(dag: str, laeser: bool, i_dag: str) -> int:
    if dag > i_dag:
        raise R.Afvist(f"{dag} er ikke kommet endnu; brug proev")
    raa, reg = P.REG.read_text(encoding="utf-8"), R.hent(P.REG)
    liste = json.loads(P.SKIFTELISTE.read_text(encoding="utf-8"))
    skift = liste["skift"]
    gruppe, siden, trin = grupper(skift), "", None
    anvendt, efter = [], reg
    for trin in forloeb(reg, liste, dag, False, laeser, foert_ind(skift)):
        print(rapport(trin, skift, gruppe, siden))
        if trin.fejl:
            raise R.Afvist("intet skrevet", *trin.fejl)
        siden, efter = trin.dag, trin.efter
        anvendt += [{"post": i, **{k: skift[i][k] for k in ("dato", "element", "felt")}, "lovaendring": gruppenavn(gruppe[i], skift), "efter": v} for i, v in trin.skrevet.items()]
    if trin is None:
        print(f"Ingen post i listen gælder pr. {dag}.")
        return 0
    fil = P.SKIFTELISTE.parent / f"{dag}-skift.kontrol.json"
    tidligere = json.loads(fil.read_text(encoding="utf-8")) if fil.exists() else {"anvendt": []}
    holdt = [{"post": i, **{k: skift[i][k] for k in ("dato", "element", "felt")}, "lovaendring": gruppenavn(gruppe[i], skift), "grund": list(g.values())}
             for i, g in trin.afgoerelse.holdt.items()]
    journal = {"dag": dag, "anvendt": tidligere["anvendt"] + [{**j, "citater": "læser" if laeser else "opslag"} for j in anvendt], "holdt_ude": holdt}
    maal, ny_journal = P.REG.resolve(), journal != tidligere and (anvendt or holdt or fil.exists())
    kladder = [maal.with_name(maal.name + ".tmp"), fil.with_name(fil.name + ".tmp")]
    try:
        if anvendt:
            stemplet = {**efter, "meta": {**efter["meta"], "opdateret": f"{i_dag} (daterede ændringer pr. {dag} ført ind med pipeline/skift.py)"}}
            kladder[0].write_text(P.udskriv(raa, stemplet), encoding="utf-8")
            if {**R.hent(kladder[0]), "meta": None} != {**efter, "meta": None}:
                raise R.Afvist("den skrevne fil var ikke det kontrollerede register; intet skrevet")
        if ny_journal:
            kladder[1].write_text(json.dumps(journal, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        if anvendt and maal.read_text(encoding="utf-8") != raa:
            raise R.Afvist("registry.yaml er ændret, siden den blev læst; intet skrevet")
        if anvendt:
            kladder[0].replace(maal)
        if ny_journal:
            kladder[1].replace(fil)
    finally:
        for k in kladder:
            k.unlink(missing_ok=True)
    print(f"{len(anvendt)} poster ført ind, {len(holdt)} holdt ude; {'journal: ' + fil.name if fil.exists() else 'ingen journal'}")
    return 0


# ---------------------------------------------------------------- selftest

def selftest() -> None:
    reg = R.hent(R.FIXTURE)
    poster = P.steder(reg)
    ri = P.RI + "/eli/lta/2026/"
    lov, bek = ri + "9001", ri + "9002"
    citat = "Loven træder i kraft den 1. januar 2027 og afløser den tidligere lov"
    dag, senere = "2027-01-01", "2027-01-20"

    def post(element: str, felt: str, til, retsakt: str = lov, dato: str = dag, **andet) -> dict:
        nu = poster.get(element)
        for navn in P.led(felt):
            nu = nu[int(navn)] if isinstance(nu, list) else nu.get(navn)
        b = {"kilde": f"LOV nr. {retsakt[-4:]} af 15/12/2026, § 1", "url": retsakt, "citat": citat}
        b["opslag"] = {"genfundet": True, "dag": "2026-12-28", "noegle": noegle(b)}
        return {"dato": dato, "slags": "tekst", "element": element, "felt": felt, "nu": copy.deepcopy(nu), "ret_til": til, "belaeg": [b],
                "reviewer": ["ikke-kontrolleret: ny", "holder: Ordret."], **andet}

    ophaevet, raad = "bek-raad-el-og-gasteknisk-sikkerhed", "raad-el-og-gasteknisk-sikkerhed"
    hul, rettet_hul = (f"hul: {h['emne']}" for h in reg["huller"][:2])
    kant = "lov-lejeloven|hjemmel_for|dom-boligretten"
    ny_kant = {"from": "lov-ny", "type": "hjemmel_for", "to": raad, "beskrivelse": "Loven nedsætter rådet.", "kilder": [lov]}
    gruppe_a = [
        post("lov-ny|hjemmel_for|" + raad, "kant", ny_kant),
        post("lov-ny", "node", {"id": "lov-ny", "type": "lov", "navn": "Lov om el og gas", "ministerium": "min-erhverv", "status": "aktiv",
                                "url": {"vaerdi": lov, "kilder": [lov]}, "identifikatorer": {"eli": lov, "lovtidende": "LOV nr. 9001 af 15/12/2026"}}),
        post("org-ny", "node", {"id": "org-ny", "type": "offentlig-virksomhed", "navn": "Den nye institution", "ministerium": "min-social", "status": "aktiv",
                                "domaener": ["social"], "url": {"vaerdi": "https://ny.dk/", "kilder": [lov]}}),
        post(ophaevet, "status", "ophævet"),
        post(ophaevet, "note", "Ophævet 1/1/2027. Regler om igangværende sager gælder fortsat."),
        post(f"{ophaevet}|hjemmel_for|{raad}", "kant", None),
        post(hul, "hul", None),
    ]
    gruppe_b = [
        post(kant, "beskrivelse", "Lejelovens § 200, som ændret.", bek),
        post("lov-lejeloven", "hjemmel.tekst", "Ny tekst om hjemlen.", bek),
        post("lov-lejeloven", "identifikatorer.lovtidende_tidligere", "LBK nr. 1 af 01/01/2020", bek),
        post("lov-lejeloven", "tidligere_navne", [*poster["lov-lejeloven"]["tidligere_navne"], {"navn": "Lov om leje", "periode": "–31/12/2026", "kilder": [bek]}], bek),
        post("min-social|ressortansvar|sty-social-og-boligstyrelsen", "kant",
             {**poster["min-social|ressortansvar|sty-social-og-boligstyrelsen"], "beskrivelse": "Ny beskrivelse.", "kilder": [bek]}, bek),
        post("lov-lejeloven", "dokumenttyper.liste[0].note", "Ændret i den nye lov.", bek),
        post(rettet_hul, "beskrivelse", "Hullet er skrevet om.", bek),
        post(rettet_hul, "kilder", [bek], bek),
        post("lov-lejeloven", "url.vaerdi", poster["lov-lejeloven"]["url"]["vaerdi"], bek),
    ]
    sidste = post(f"hul: {reg['huller'][2]['emne']}", "beskrivelse", "Alle ændringer er ført ind.", ri + "9003", bemaerkning="Føres ind efter de andre poster for 1/1/2027.")
    kommende = [post("lov-lejeloven", "note", "Først den 20.", bek, senere), post(kant, "kant", None, bek, senere)]
    for s in kommende:
        s["belaeg"][0]["citat"] = "Reglerne træder i kraft den 20. januar 2027"
        s["belaeg"][0]["opslag"]["noegle"] = noegle(s["belaeg"][0])
    kommende[1]["nu"]["beskrivelse"] = "Lejelovens § 200, som ændret."
    liste = {"skift": [*gruppe_a, *gruppe_b, sidste, *kommende], "aabne": []}
    a, b, nr_sidste, uaendret = set(range(7)), set(range(7, 16)), 16, 15

    def udfald(l: dict, r: dict = reg, pr: str = dag, laeser: bool = False, foerte=frozenset()) -> Trin:
        *_, trin = forloeb(r, l, pr, False, laeser, foerte)
        return trin

    def med(nr: int, **felter) -> dict:
        l = copy.deepcopy(liste)
        l["skift"][nr].update(felter)
        return l

    trin = udfald(liste)
    assert trin.fejl == [] and set(trin.skrevet) == a | b - {uaendret} | {nr_sidste} and trin.afgoerelse.holdt == {}, trin
    efter = P.steder(trin.efter)
    assert R.hent(R.FIXTURE) == reg
    ny = efter["lov-ny"]
    assert (ny["url"]["sikkerhed"], ny["identifikatorer"]["kilder"], ny["identifikatorer"]["sikkerhed"]) == ("verificeret", [lov], "verificeret")
    assert ny["adgang"]["regel"] == "retsinformation-adgang" and ny["hjemmel"]["sikkerhed"] == "ukendt" and ny["domaener"] == []
    assert efter["org-ny"]["url"]["sikkerhed"] == "sandsynlig", "intet citat er slået op på institutionens egen adresse"
    assert efter["lov-ny|hjemmel_for|" + raad] == {**ny_kant, "sikkerhed": "verificeret", "domaener": poster[raad]["domaener"]} and poster[raad]["domaener"]
    tilsyn = lambda **andet: post("org-ny|tilsyn|" + raad, "kant", {"from": "org-ny", "type": "tilsyn", "to": raad, "beskrivelse": "Tilsyn.", "kilder": [lov], **andet})
    for ekstra, emner in (({}, ["social"]), ({"domaener": ["bolig"]}, ["bolig"])):
        t = udfald({**liste, "skift": [tilsyn(**ekstra), gruppe_a[2]]})
        assert t.fejl == [] and P.steder(t.efter)["org-ny|tilsyn|" + raad]["domaener"] == emner, (t.fejl, emner)
    assert "ingen domaener" in "".join(udfald({**liste, "skift": [tilsyn(domaener=[]), gruppe_a[2]]}).fejl)
    assert "**Nye noder uden emner, som en person skal udfylde: 1**\n\n- lov-ny\n" in rapport(trin, liste["skift"], grupper(liste["skift"]), "")
    assert efter[ophaevet] == {**poster[ophaevet], "status": "ophævet", "note": gruppe_a[4]["ret_til"]} and f"{ophaevet}|hjemmel_for|{raad}" not in efter
    assert hul not in efter and (efter[rettet_hul]["beskrivelse"], efter[rettet_hul]["kilder"]) == ("Hullet er skrevet om.", [bek])
    lejelov = efter["lov-lejeloven"]
    assert (lejelov["hjemmel"], lejelov["identifikatorer"]["lovtidende_tidligere"]) == ({**poster["lov-lejeloven"]["hjemmel"], "tekst": "Ny tekst om hjemlen."}, "LBK nr. 1 af 01/01/2020")
    assert lejelov["tidligere_navne"][-1]["sikkerhed"] == "verificeret" and lejelov.get("note") == poster["lov-lejeloven"].get("note")
    assert efter[kant] == {**poster[kant], "beskrivelse": "Lejelovens § 200, som ændret."}
    assert kontrol(reg, trin.efter, liste["skift"], sorted(trin.skrevet)[1:])[0].startswith("lov-ny|hjemmel_for|"), "en ændring uden en post skal findes"
    uden_note = P.steder(udfald({**liste, "skift": [post(ophaevet, "note", None)]}).efter)[ophaevet]
    assert "note" not in uden_note

    lejelov_eli = poster["lov-lejeloven"]["identifikatorer"]["eli"]
    peger = copy.deepcopy(reg)
    node = P.steder(peger)["lov-lejeloven"]
    peger["meta"]["skema"] = "0002"
    node["ikraft"] = {"dag": "2022-07-01", "kilder": [lejelov_eli], "sikkerhed": "sandsynlig"}
    node["identifikatorer"]["afloeses_af"] = {"betegnelse": "LOV nr. 9001 af 15/12/2026", "eli": lov, "grund": "teksten siger ikke, hvornår hele dokumentet træder i kraft",
                                              "siden": "2026-12-30", "kontrolleret": "2026-12-30", "kilder": [lov, lejelov_eli], "sikkerhed": "sandsynlig"}
    for skiftet_, vaek in ((post("lov-lejeloven", "identifikatorer.eli", bek), {"ikraft", "afloeses_af"}), (post("lov-lejeloven", "status", "ophævet"), {"afloeses_af"}),
                           (post("lov-lejeloven", "note", "En note."), set())):
        t = udfald({**liste, "skift": [skiftet_]}, peger)
        n = P.steder(t.efter)["lov-lejeloven"]
        assert t.fejl == [] and {"ikraft", "afloeses_af"} - n.keys() - n["identifikatorer"].keys() == vaek, (t.fejl, vaek)

    def ude(l: dict, holdt: set, grund: str, **kw) -> Trin:
        t = udfald(l, **kw)
        assert t.fejl == [] and set(t.afgoerelse.holdt) == holdt, (t.fejl, t.afgoerelse.holdt)
        assert grund in rapport(t, l["skift"], grupper(l["skift"]), "")
        return t

    ude(med(3, reviewer=["holder: ja", "forkert: nej"]), a | {nr_sidste}, f"den seneste dom er »forkert«: post 3 {ophaevet} (status)")
    uden_opslag = [{k: v for k, v in gruppe_b[1]["belaeg"][0].items() if k != "opslag"}]
    b_ude = b - {uaendret} | {nr_sidste}
    ude(med(8, belaeg=uden_opslag), b_ude, "1 af 1 citater er ikke slået op: post 8 lov-lejeloven (hjemmel.tekst)")
    t = udfald(med(10, belaeg=uden_opslag), laeser=True)
    assert t.afgoerelse.holdt == {} and P.steder(t.efter)["lov-lejeloven"]["tidligere_navne"][-1]["sikkerhed"] == "sandsynlig"
    ude(med(8, belaeg=[{**gruppe_b[1]["belaeg"][0], "citat": "et andet citat"}]), b_ude, "citater er ikke slået op")
    ikke = {**gruppe_b[1]["belaeg"][0], "opslag": {**gruppe_b[1]["belaeg"][0]["opslag"], "genfundet": False}}
    ude(med(8, belaeg=[ikke]), b_ude, "1 af 1 citater er ikke genfundet", laeser=True)
    ude({**liste, "aabne": [{"emne": "Hvornår?", "element": [raad]}]}, a | {nr_sidste}, "rører det åbne spørgsmål »Hvornår?«")
    ude(liste, a | {nr_sidste}, "står som ført ind i en journal", foerte={3})

    ude(med(8, dato="2027-01-02"), b - {8, uaendret} | {nr_sidste}, "har ikke samme dag, og citaterne bekræfter ikke dagen for post 8 (2027-01-02): post 7 ")
    ude(med(1, dato=senere), a - {1} | {nr_sidste}, "bekræfter ikke dagen for post 1 (2027-01-20)")
    assert "poster citerer" not in rapport(trin, liste["skift"], grupper(liste["skift"]), "")
    tidlig = med(17, dato=dag)
    assert f"1 poster citerer en anden af listens dage og ikke {dag}**\n\n- post 17 lov-lejeloven (note): {senere}\n" in rapport(udfald(tidlig), tidlig["skift"], grupper(tidlig["skift"]), "")
    ude(med(17, dato="2026-12-01"), {17}, "bekræfter ikke dagen for post 17 (2026-12-01)", pr="2026-12-01")
    t = udfald(med(8, dato="2027-01-02", nu="en helt anden tekst"), pr="2027-01-02")
    assert t.afgoerelse.fejl == [8], "en forkert dag må ikke skjule, at registeret er et andet"

    def navngiv(navne: dict[int, str], **felter) -> dict:
        l = copy.deepcopy(liste)
        for nr, navn in navne.items():
            l["skift"][nr]["lovaendring"] = navn
        l["skift"][min(navne)].update(felter)
        return l

    nej = {"reviewer": ["forkert: nej"]}
    t = ude(navngiv({3: "Rådet ophæves"}, **nej), {3, nr_sidste}, "- Rådet ophæves: 1 poster\n")
    assert a - {3} <= set(t.skrevet), "samme retsakt, samme element og en ende, der skifter status, forbinder ikke med en navngiven post"
    ude(navngiv({3: "Rådet ophæves"}, bemaerkning="Se post 7.", **nej), {3, nr_sidste}, "Rådet ophæves")
    l = navngiv({3: "Rådet ophæves"}, **nej)
    l["skift"][7]["bemaerkning"] = "Se post 3."
    ude(l, {3, nr_sidste}, "Rådet ophæves")
    ude(navngiv({3: "Fælles", 8: "Fælles"}, **nej), {3, 8, nr_sidste}, "- Fælles: 2 poster\n")
    l = navngiv({3: "Fælles", 8: "Fælles"})
    assert "- Fælles: 2 poster\n" in rapport(udfald(l), l["skift"], grupper(l["skift"]), "")
    ude(navngiv({8: "Hjemlen", 14: "Hjemlen"}, dato="2027-01-02"), {14, nr_sidste}, "bekræfter ikke dagen for post 8 (2027-01-02)")
    ude(navngiv({7: "Hullet", nr_sidste: "Hullet"}, **nej), {7, nr_sidste}, "- Hullet: 2 poster\n")
    l = navngiv({7: "Hullet", nr_sidste: "Hullet"})
    l["skift"][3].update(nej)
    ude(l, a | {7, nr_sidste}, "- Hullet: 2 poster\n")
    ude(navngiv({0: "Relationen"}, **nej), {0, nr_sidste}, "- Relationen: 1 poster")
    ude(navngiv({3: "Fælles", 8: "Fæles"}, **nej), {3, nr_sidste}, f"2 poster er alene om deres lovaendring**\n\n- post 3 {ophaevet} (status): Fælles\n- post 8 ")
    l = navngiv({3: "Fælles", 8: "Fælles"})
    assert "alene om" not in rapport(udfald(l), l["skift"], grupper(l["skift"]), "")
    for navn, ord_ in (("Fælles ", "post 8: "), ("", "post 8: "), (["Fælles"], "post 8: "), (None, "post 8: "), ("Fælles.", "post 3 og 8: "), ("fælles", "post 3 og 8: ")):
        try:
            udfald(navngiv({3: "Fælles", 8: navn}, **nej))
        except R.Afvist as ex:
            assert ex.args[1].startswith(ord_), ex.args
        else:
            raise AssertionError(f"ikke afvist: {navn!r}")
    l = navngiv({3: "Rådet ophæves"})
    l["skift"].append(post(f"{ophaevet}|henviser_til|lov-lejeloven", "kant", {"from": ophaevet, "type": "henviser_til", "to": "lov-lejeloven", "beskrivelse": "Henviser."},
                           ri + "9004", **nej))
    ude(l, {nr_sidste, 19}, "den seneste dom er »forkert«: post 19")
    l = navngiv({nr_sidste: "Hullet"})
    l["skift"].append(post(sidste["element"], "kilder", [lov], **nej))
    ude(l, a | {nr_sidste, 19}, "- Hullet: 1 poster")
    l = navngiv({1: "Den nye lov"}, **nej)
    l["skift"].append({**gruppe_a[4], "element": "lov-ny", "nu": None, "ret_til": "En note.", "lovaendring": "Noten"})
    ude(l, a | {nr_sidste, 19}, "- Noten: 1 poster")

    linje = rapport(trin, liste["skift"], grupper(liste["skift"]), "")
    assert all(f"post {i} {liste['skift'][i]['element']} ({liste['skift'][i]['felt']})" in linje for i in trin.skrevet), linje

    l = copy.deepcopy(liste)
    for i in (*b, *a):
        l["skift"][i]["belaeg"][0].pop("opslag")
    t = udfald(l, laeser=True)
    efter = P.steder(t.efter)
    ressort = "min-social|ressortansvar|sty-social-og-boligstyrelsen"
    maerker = lambda p: (p["lov-lejeloven"]["hjemmel"]["sikkerhed"], p["lov-lejeloven"]["identifikatorer"]["sikkerhed"], p[kant]["sikkerhed"])
    assert t.fejl == [] and maerker(poster) == ("verificeret",) * 3 and maerker(efter) == ("sandsynlig",) * 3, (t.fejl, maerker(poster), maerker(efter))
    assert efter["lov-lejeloven"]["url"] == poster["lov-lejeloven"]["url"], "en påstand, ingen post ændrer, beholder sit mærke"
    assert efter[ressort]["sikkerhed"] == t.skrevet[11]["sikkerhed"] == P.steder(trin.efter)[ressort]["sikkerhed"], "et mærke, listen selv giver, står ved magt"

    drevet = med(8, nu="en helt anden tekst")
    t = udfald(drevet)
    assert t.afgoerelse.fejl == [8] and t.fejl and not b & set(t.skrevet)
    t = udfald({**liste, "skift": [post("lov-lejeloven", "hjemmel.tekst", 5)]})
    assert any("skal være tekst" in x for x in t.fejl), t.fejl

    alle = list(forloeb(reg, liste, dag, True, False, set()))
    assert [x.dag for x in alle] == [dag, senere] and [x.fejl for x in alle] == [[], []] and kant not in P.steder(alle[1].efter)
    t = ude(med(7, reviewer=["forkert: nej"]), b_ude | {17, 18}, "venter på post 7", pr=senere)
    assert t.afgoerelse.fejl == [], "en post, der bygger på en tilbageholdt post, er ikke en fejl"

    gamle = P.REG, P.SKIFTELISTE, P.CACHE
    with tempfile.TemporaryDirectory() as mappe:
        P.REG, P.SKIFTELISTE, P.CACHE = (Path(mappe) / navn for navn in ("registry.yaml", "liste.json", "cache"))
        try:
            _selftest_filer(reg, liste, med, drevet, dag)
        finally:
            P.REG, P.SKIFTELISTE, P.CACHE = gamle
    print("selftest ok")


def _selftest_filer(reg: dict, liste: dict, med, drevet: dict, dag: str) -> None:
    def skriv_liste(l: dict) -> None:
        P.SKIFTELISTE.write_text(json.dumps(l, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    def koer(funktion, *args) -> tuple[int, str]:
        with contextlib.redirect_stdout(io.StringIO()) as ud:
            kode = funktion(*args)
        return kode, ud.getvalue()

    def filer() -> dict[str, bytes]:
        return {f.name: f.read_bytes() for f in P.REG.parent.iterdir() if f.is_file()}

    def afvist(ord_: str, *args) -> None:
        foer = filer()
        try:
            koer(anvend, *args)
        except R.Afvist as ex:
            assert any(ord_ in x for x in ex.args), ex.args
        else:
            raise AssertionError(f"ikke afvist: {ord_}")
        assert filer() == foer

    P.REG.write_text("# a\n# b\n" + P.yaml.safe_dump({**reg, "meta": {**reg["meta"], "metode": []}}, allow_unicode=True, sort_keys=False), encoding="utf-8")
    oprindelig = P.REG.read_bytes()
    skriv_liste(drevet)
    foer = filer()
    assert koer(proev, dag, False, False, dag)[0] == 1 and filer() == foer
    afvist("registeret har hverken nu eller ret_til", dag, False, dag)
    skriv_liste(liste)
    afvist("er ikke kommet endnu", dag, False, "2026-12-31")
    assert koer(anvend, "2026-12-31", False, dag)[0] == 0 and filer().keys() == foer.keys()

    skriv_liste(liste)
    assert koer(tjek_forfaldne, "2026-12-31")[0] == 0
    kode, ud = koer(tjek_forfaldne, dag)
    assert kode == 1 and "16 godkendte poster kan føres ind og er ikke ført ind; 0 holdes ude" in ud and filer().keys() == foer.keys(), ud
    spoergsmaal = [{"emne": "Hvornår?", "element": ["raad-el-og-gasteknisk-sikkerhed"]}]
    skriv_liste({**liste, "aabne": spoergsmaal})
    kode, ud = koer(tjek_forfaldne, dag)
    assert kode == 1 and "8 godkendte poster kan føres ind og er ikke ført ind; 8 holdes ude" in ud, ud
    skriv_liste({"skift": liste["skift"][:7], "aabne": spoergsmaal})
    kode, ud = koer(tjek_forfaldne, dag)
    assert kode == 0 and "0 godkendte poster kan føres ind og er ikke ført ind; 7 holdes ude" in ud, ud
    assert all(f"post {i} " in ud for i in range(7)) and "rører det åbne spørgsmål »Hvornår?«" in ud, ud

    class Ur(datetime.datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(2026, 12, 31, 23, 30, tzinfo=datetime.UTC).astimezone(tz)

    ur, argumenter, datetime.datetime, sys.argv = datetime.datetime, sys.argv, Ur, ["skift.py", "forfaldne"]
    try:
        kode, ud = koer(main)
    finally:
        datetime.datetime, sys.argv = ur, argumenter
    assert kode == 0 and f"Pr. {dag}: " in ud, "i dag er dagen i Danmark, også når den i UTC er dagen før"

    senere = liste["skift"][18]["dato"]
    skriv_liste(liste)
    kode, ud = koer(tjek_forfaldne, senere)
    assert kode == 1 and "18 godkendte poster kan føres ind og er ikke ført ind; 0 holdes ude; 0 fejl" in ud, "hver dag bygger på den forrige, som i anvend"
    skriv_liste({"skift": [liste["skift"][7], liste["skift"][18]], "aabne": [{"emne": "Hvornår?", "element": [liste["skift"][7]["element"]]}]})
    kode, ud = koer(tjek_forfaldne, senere)
    assert kode == 0 and "; 2 holdes ude; 0 fejl" in ud, ud
    en, to = liste["skift"][8], liste["skift"][9]
    b = en["belaeg"][0]
    for poster, antal, grund in (([{**en, "nu": "en helt anden tekst"}], 1, "registeret har hverken nu eller ret_til"),
                                 ([{**en, "belaeg": [{**b, "opslag": {**b["opslag"], "genfundet": False}}]}], 1, "1 af 1 citater er ikke genfundet"),
                                 ([{**en, "belaeg": [{**b, "citat": "et andet citat"}]}], 1, "1 af 1 citater er ikke slået op"),
                                 ([{**en, "dato": "2027-01-02"}, to], 2, "har ikke samme dag")):
        skriv_liste({"skift": poster, "aabne": []})
        kode, ud = koer(tjek_forfaldne, "2027-01-02")
        assert kode == 1 and f"Pr. 2027-01-02: 0 godkendte poster kan føres ind og er ikke ført ind; 0 holdes ude; {antal} fejl" in ud and grund in ud, ud

    skriv_liste(med(8, reviewer=["forkert: nej"]))
    kode, ud = koer(proev, "2027-01-02", True, False, "2027-01-02")
    assert kode == 0 and "Advarsel: 15 godkendte poster er forfaldne" in ud and "7 af dem kan føres ind nu" in ud, ud
    hent = R.hent
    R.hent = lambda sti: {"meta": {}} if sti.name.endswith(".tmp") else hent(sti)
    try:
        afvist("ikke det kontrollerede register", dag, False, dag)
    finally:
        R.hent = hent
    assert koer(anvend, dag, False, dag)[0] == 0
    halvt = filer()
    journal = json.loads(halvt[f"{dag}-skift.kontrol.json"])
    assert {x["post"] for x in journal["anvendt"]} == set(range(7))
    assert {x["post"]: x["grund"] for x in journal["holdt_ude"]}[8] == ["den seneste dom er »forkert«"] and len(journal["holdt_ude"]) == 9
    assert koer(anvend, dag, False, dag)[0] == 0 and filer() == halvt

    skriv_liste(liste)
    assert koer(anvend, "2027-01-02", False, "2027-01-02")[0] == 0
    helt = R.hent(P.REG)
    kode, ud = koer(tjek_forfaldne, "2027-01-02")
    assert kode == 0 and "0 godkendte poster kan føres ind og er ikke ført ind; 0 holdes ude" in ud, ud
    ventet = list(forloeb(reg, liste, dag, False, False, set()))[-1].efter
    assert R.raekker({**ventet, "meta": {}}, {**helt, "meta": {}}) == [], "det, der blev holdt ude, føres ind senere, når det er godkendt"
    foer = filer()
    assert koer(anvend, "2027-01-02", False, "2027-01-02")[0] == 0 and filer() == foer
    helt["nodes"] = [{**n, "status": "ukendt"} if n["id"] == "lov-ny" else n for n in helt["nodes"]]
    assert afgoer(helt, liste, dag, foert_ind(liste["skift"]), False, grupper(liste["skift"])).fejl == [], "en ført post må ændres bagefter"
    assert afgoer(helt, liste, dag, set(), False, grupper(liste["skift"])).fejl == [1]
    P.REG.write_text("# a\n# b\n" + P.yaml.safe_dump(helt, allow_unicode=True, sort_keys=False), encoding="utf-8")
    assert "; 0 holdes ude" in koer(tjek_forfaldne, "2027-01-02")[1], "en post, en journal nævner, er ikke forfalden"
    P.REG.write_bytes(oprindelig)
    kode, ud = koer(tjek_forfaldne, dag)
    assert kode == 1 and ": 0 godkendte poster" in ud and "står som ført ind i en journal, men registeret har den gamle værdi" in ud, ud

    P.CACHE.mkdir()
    b = [{"kilde": "x", "url": u, "citat": c} for u, c in (("https://a.dk/1", "ordret som det står"), ("https://a.dk/1", "noget andet end siden siger"), ("https://a.dk/2", "ordret"),
                                                          ("https://a.dk/1", "Reglerne i loven her træder i kraft den 1. januar 2031"), ("https://a.dk/1", "Loven træder i kraft den 1. januar 2029"))]
    P.gemt("https://a.dk/1")[1].write_text("<p>Her er det ordret som det står på siden. Reglerne i loven her træder i kraft den 1. januar 2027. Loven træder i kraft den 1. juli 2027. § 2 træder i kraft den 1. januar 2029.</p>", encoding="utf-8")
    skriv_liste({"skift": [{**liste["skift"][0], "belaeg": b}], "aabne": []})
    netvaerk, P.urllib.request.urlopen = P.urllib.request.urlopen, None
    try:
        kode, ud = koer(citater, True, "2026-12-28")
    finally:
        P.urllib.request.urlopen = netvaerk
    fundet = json.loads(P.SKIFTELISTE.read_text(encoding="utf-8"))["skift"][0]["belaeg"]
    assert kode == 1 and [genfundet(x) for x in fundet] == [True, False, None, False, False] and fundet[0]["opslag"]["dag"] == "2026-12-28", (ud, fundet)
    assert "1 citater genfundet, 3 ikke genfundet, 1 uden opslag" in ud and "ikke slået op: https://a.dk/2" in ud, ud


def main() -> int:
    i_dag = str(datetime.datetime.now(ZoneInfo("Europe/Copenhagen")).date())
    kommando, *args = sys.argv[1:] or [""]
    flag, resten = {a for a in args if a.startswith("--")}, [a for a in args if not a.startswith("--")]
    kendt = {"proev": {"--alle", "--laeser"}, "anvend": {"--laeser"}, "citater": {"--kun-cache"}, "forfaldne": set(), "selftest": set()}.get(kommando)
    dag = resten[0] if resten else i_dag
    if kendt is None or flag - kendt or len(resten) > (kommando in ("proev", "anvend", "forfaldne")):
        sys.exit(__doc__)
    try:
        if str(datetime.date.fromisoformat(dag)) != dag:
            raise ValueError
    except ValueError:
        sys.exit(f"{dag!r} er ikke en dag på formen 2027-01-01")
    try:
        match kommando:
            case "proev":
                return proev(dag, "--alle" in flag, "--laeser" in flag, i_dag)
            case "anvend":
                return anvend(dag, "--laeser" in flag, i_dag)
            case "citater":
                return citater("--kun-cache" in flag, i_dag)
            case "forfaldne":
                return tjek_forfaldne(dag)
    except R.Afvist as ex:
        print(*ex.args, sep="\n  - ", file=sys.stderr)
        return 1
    selftest()
    return 0


if __name__ == "__main__":
    sys.exit(main())
