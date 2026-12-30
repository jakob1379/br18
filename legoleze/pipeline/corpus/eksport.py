#!/usr/bin/env python3
"""Retsinformations søgeeksport som kilde til kataloget og til fortegnelsen over administrative forskrifter.

    python3 eksport.py hent       # metadata for alle dokumenter pr. samling -> intermediate/corpus/eksport/<samling>.jsonl
    python3 eksport.py hent lta 2025 [TIL]  # ét kald: samlingens dokumenter fra året (til og med TIL) flettes ind i <samling>.jsonl med feltet Hentet (den dag, svaret blev hentet)
    python3 eksport.py katalog    # ajourfør katalog/retsinformation_<samling>.jsonl og kanter.jsonl fra eksporten (kræver PyYAML)
    python3 eksport.py unavngivne # de navne i klage- og tilsynssætningerne, registry'et ikke har, som TSV (navn, sætninger, dokumenter, eksempel)
    python3 eksport.py selftest

Eksporten er sidens egen "Eksportér søgeresultat" (api/documentsearch/csv). Ét kald giver alle dokumenter i en samling for et
årsinterval med type, titel, ressort, myndighed, status, hjemmel (accessionsnumre), ændringer og ELI-adresse. Intervallerne lægges
efter sitemap-fortegnelsen (populate.py sitemap), så hvert kald giver ca. 3.000 dokumenter, og alle samlinger hentes på under 100 kald.
Kaldene går gennem populate.get, som holder 10,5 sekunder mellem kald til Retsinformation og husker svarene.

Status og ressortfelt dateres med den dag, eksporten blev hentet (eksport/hentet), ikke med den dag, kataloget bygges. En række fra en
delvis hentning har sin egen dato i feltet Hentet, og den bruges i stedet; eksport/hentet ændres ikke af den. Datoen er den dag, populate.get
hentede svaret (cachedag), så et svar fra cachen dateres med den dag, det blev hentet; eksport/hentet er den ældste af kaldenes datoer.

katalog gør fem ting med Lovtidende A: tilføjer de dokumenter, kataloget mangler; sætter status for alle dokumenter til eksportens (se dog Ophævelse nedenfor);
peger lovfamilier på den nyeste gældende version; skriver hjemmel_for-kanter fra eksportens hjemmelsfelt; og sætter ministerium fra
Retsinformations ressortfelt på alle gældende dokumenter, hvor feltet med sikkerhed er aktuelt (populate.ressort). Nye gældende
dokumenter uden et sådant felt får ministerium og retsområde fra den lov, de er udstedt efter eller ændrer. Resten står i
eksport/klassifikation_job.json; svarene læses fra eksport/klassifikation.json. Ressortkanter til dokumenter, der ikke længere gælder, fjernes.

udstedt_af på en bekendtgørelse, ændringsbekendtgørelse eller et cirkulære er underskriftsstedet i den hentede tekst (metode underskriftssted), når teksten har et andet end "x";
ellers står værdien fra eksporten eller nummerpræfikset. Eksportens AdministrerendeMyndighed står i feltet administrerende_myndighed.

En ændringsforskrifts felt aendrer (ret_aendrer) er de dokumenter, Retsinformations felt ÆndrerI nævner, og for ændringsforskrifter fra bulk-høsten desuden dem, et navnematch på titlen peger på
(kanterne med metode titel-navnematch). Et dokument, kun titlen peger på, er ikke med, når ÆndrerI nævner andre dokumenter i kataloget, og hverken dokumentets SenereAendringer eller
ændringsforskriftens egen hentede tekst siger, at det er ændret; kanten bliver så stående som en henvisning uden ordet ændrer (titelkant). ÆndrerI er ikke altid fuldstændigt: LOV nr. 557 af 2012
ændrer efter sin § 2 LBK nr. 885 af 2011, som feltet udelader. Et dokument, der er udstedt efter ændringsforskriften, er aldrig med, heller ikke når ÆndrerI nævner det: feltet nævner nogle gange en
senere lovbekendtgørelse. Det samme gælder en ikrafttrædelsesforskrifts aendrer, som kun kommer fra titlen (undtagelsen er en lov, hjemmelsfeltet nævner; senere_udstedt). En titelkant er verificeret,
når ÆndrerI også nævner dokumentet, og ellers sandsynlig. Et dokument, hvis SenereAendringer nævner ændringsforskriften, uden at ÆndrerI eller titlen nævner det, er også med, når forskriftens egen tekst
bekræfter det (verificeret), eller når teksten ikke er læst og titlen ikke siger "ophævelse af" (sandsynlig). En hovedlov har de dokumenter i aendrer, dens egen tekst ændrer (verificeret), og de gældende, ÆndrerI
nævner, når teksten ikke er læst (sandsynlig). Feltet aendrer_grundlag har metode, sikkerhed og kilder for de par, der kommer sådan med.
Feltet kun_ophaever er de dokumenter i aendrer, forskriftens hentede tekst ophæver uden også at ændre dem (kun_ophaevet_af): ÆndrerI nævner også dem.

De øvrige samlinger (ANDRE: Lovtidende B og C, Ministerialtidende, administrative forskrifter og afgørelser, Folketingets Ombudsmand og
Folketingstidende) skrives som katalog/retsinformation_<samling>.jsonl direkte fra eksporten. Hjemmelsfeltet kobler dem til lovgivningen
(hjemmelkant), og gældende dokumenter får ministerium fra ressortfeltet efter samme regel eller arver ministerium og retsområde fra den
lovgivning, de vedrører. I Folketingstidende har alle dokumenter om samme lovforslag samme nøgle i feltet lovforslag, og den vedtagne tekst
har feltet lov: den lov, den blev til (lovkobling). Lovforslagets dokumenter får en henviser_til-kant til loven (forarbejde, sandsynlig).
Afgørelser, udtalelser og domme får en udsteder-kant fra den instans i registry'et, der har samme navn som eksportens AdministrerendeMyndighed
(myndigheder). For bekendtgørelser bruges feltet ikke: dér er det den myndighed, der administrerer reglerne, ikke altid den, der har udstedt dem.

katalog læser også katalog/tekst.jsonl (tekst.py). For forskrifter, hvis XML er hentet, lægges de bestemmelser i loven, præamblen nævner, på
hjemmel_for-kanten (from_bestemmelse, og citeret_version når præamblen citerer en anden version end Retsinformations), og en lov eller
bekendtgørelse, der kun nævnes i præamblen, får sin egen hjemmel_for-kant (metode praeambel). Et dokument i Lovtidende A får en
implementerer_EU-kant til hver EU-retsakt, dets fodnote siger, det gennemfører (gennemfoerer, metode fodnote, sandsynlig). Et hentet dokument
uden tekst i bulk-høsten får en henviser_til-kant til hvert dokument, dets tekst nævner med nummer og den rigtige dato (metode xml-tekst).
katalog/eu_index.jsonl ajourføres med de retsakter, kun fodnoterne nævner (euindeks). De ældre implementerer_EU-kanter fra bulk-høsten (metode
tekst-samforekomst: retsakten står i samme bestemmelse som "gennemfører") fjernes for dokumenter, hvis tekst er hentet, fordi fodnoten dér er læst,
og sættes ellers til ukendt: i evalueringssættet (eval.py) var de kun rigtige, når fodnoten også nævnte retsakten.

Har en gældende ændringsforskrift i Lovtidende A ved en ændring, der efter ændringsforskriftens egen tekst er trådt i kraft (se Ikrafttræden nedenfor), affattet en gældende forskrifts indledning eller titelfodnote på ny (tekstindeksets felt
indsat; indsat og affattet), læses hjemmel og EU-retsakter af den nye tekst i stedet for forskriftens egen. Forskriftens hjemmel_for-kanter og de implementerer_EU-kanter, den nye fodnote giver, har
så feltet affattet_ved med ændringsforskriften. For kanter med metode praeambel og fodnote er den kilden, og for kanter fra hjemmelsfeltet, hvis bestemmelser er læst af den nye indledning, står den som
kilde efter forskriftens egen side (hjemmelkant, praeambelkant). Forskriften skal stå i ændringsforskriften med nummer og den dato, kataloget har (en ændring, der kun falder på datoen, tælles og
opregnes i katalogs tal), og den seneste ændringsforskrift gælder. Forskriftens fodnoter uden for titlen læses stadig, undtagen en fodnote med samme ordlyd som en erstattet titelfodnote
(fodnotekanter), og forskriften har ændringsforskriften i feltet titelfodnote_affattet_ved, også når den nye fodnote ikke giver nogen kant. Et par i FORKERT_FODNOTE (forskrift, EU-retsakt) giver ingen
kant: den nye fodnotes ordlyd er forvansket i kilden. En ændring af en del af indledningen eller titelfodnoten ("I indledningen ændres »A« til: »B«", "I fodnoten indsættes efter »A«: »B«") læses ind i
forskriftens egen tekst, som den er udstedt, eller i den nye affattelse, i udstedelsesrækkefølge, når ændringsforskriften er gældende og er udstedt efter forskriften og efter den nye affattelse, og ændringen er trådt i
kraft og kan sættes ind ordret (delaendret, delaendringer, delvis; så er den også kilde, og uden ny affattelse er den første af dem affattet_ved); ellers ændrer den intet og står i katalogs tal. En delændring, der
ikke ændrer, hvilke love, bestemmelser eller EU-retsakter læseren finder i teksten, sættes ind uden at blive affattet_ved, titelfodnote_affattet_ved eller kilde. En ændringsforskrift uden hentet tekst, eller en der
ikke er gældende, kan ikke læses; ligger den før en delændring, der er læst ind, står den i katalogs tal. En forskrift uden hentet tekst har ingen egen tekst at sætte ind i.

Bulk-høstens henvisninger, der kun er læst af et navn (metoderne kort, lovom, kort+lovom og titel-navnematch), slår navnet op på den version, hvis titel har det ("(Retsplejeloven)" i en gammel
lovbekendtgørelse). katalog flytter dem til den version af loven, der gjaldt, da dokumentet blev udstedt, når lovfamilien og datoerne viser hvilken, og lader dem ellers stå (ret_navnekanter, versionsvaelger).
En ændringsforskrifts titelkant til en anden forskrift end en lov flyttes til den med samme titel, ÆndrerI nævner, og en kant læst af et lovnavn, som teksten overalt sætter en anden versions nummer på, fjernes.
En xml-tekst-kant udelades, når teksten kun nævner nummeret som en lov, og dokumentet er en anden forskrift om noget andet (anden_type).

Klageinstans-, tilsyns- og domstolsprøvelseskanterne læses af dokumentets tekst, som den er udstedt. Har en senere ændringsforskrift (senere_aendret, hentet tekst) omdøbt en instans
overalt i dokumentet ("Overalt i bekendtgørelsen ændres »A« til: »B«", omdoebninger) eller i nævnte paragraffer ("I § 23, stk. 1, og § 24, stk. 1, ændres »A« til: »B«"; så kun for sætninger i de
paragraffer, og stykke og punktum i ændringen læses ikke), og er hver af ændringsforskriftens navneskift under dokumentet trådt i kraft senest den dag, eksporten er hentet (se Ikrafttræden nedenfor), går kanten fra den nye instans og har feltet omdoebt_ved med ændringsforskriften (omdoeb); beskrivelsen er stadig den oprindelige sætning. Det samme gælder instanserne i
afgoerelse_af. Andre ændringer af en enkelt bestemmelse (ophævet, affattet på ny) læses ikke, et navneskift med en undtagelse, der ikke er en opregning af enkelte bestemmelser ("bortset fra §§ 5-7", "bortset fra kapitel 3"), bruges ikke
(katalogs tal opregner ændringsforskriften), og en ændringsforskrift uden hentet tekst ses ikke: dér er senere_aendret_ved stadig eneste advarsel.

Ikrafttræden læses for hver ændring for sig (sted: ændringsforskriftens paragraf og nummer; ikraftled, ikraftdato): dagen er den seneste blandt de ikrafttrædelsesled, der gælder hele forskriften
("Loven træder i kraft den 1. januar 2026" eller "dagen efter bekendtgørelsen i Lovtidende" med eksportens BekendtgørelsesDato), og dem, der nævner ændringen ("§ 35 træder i kraft den 1. januar 2019",
"Ministeren fastsætter tidspunktet for ikrafttrædelse af § 9 og § 15, nr. 2 og 3"). En ændring er kun trådt i kraft, når dagen kan læses og ikke ligger efter den dag, eksporten er hentet; dagen gættes aldrig.
Et nyt emne med egen dato i samme sætning er et led for sig ("§ 1, nr. 1, træder i kraft den 1. januar 2027, og § 1, nr. 2, den 1. januar 2028"), og en virkningsdato for hele forskriften eller for ændringen
("§ 4 har virkning fra den 1. januar 2030", "finder anvendelse fra den …") udskyder dagen, men er ikke selv en ikrafttræden. Ministerens ikrafttræden læses af de ordlyde, MINISTERDATO opregner (se ikraftled);
en anden ordlyd for, at dagen fastsættes senere, giver intet led, så ændringen står med forskriftens almindelige dag.
Fastsætter ministeren tidspunktet for hele forskriften, er dagen den, en hentet gældende ikrafttrædelsesbekendtgørelse sætter hele loven i kraft ("Lov nr. … af … sættes i kraft.", sat_i_kraft); en
ikrafttrædelsesbekendtgørelse for enkelte paragraffer læses ikke her, så de ændringer står som ikke trådt i kraft. En delændring, som en senere af forskriftens ændringsforskrifter har ophævet, før den trådte i
kraft ("§ 2, nr. 1 og 3, og § 3 ophæves", ophaever), springes over. katalogs tal opregner de ændringsforskrifter, hvor en ændring af indledning, titelfodnote eller navn ikke kan læses som trådt i kraft.

Ophævelse: Retsinformation markerer et dokument som historisk, når den ophævende forskrift udstedes, ikke når ophævelsen virker. Et markeret dokument forbliver gældende i kataloget, når en gældende
forskrifts hentede tekst ophæver hele dokumentet med nummer og dato (ophaevede, ophaevelser_i_tekst; en forkert dag, en henvisning uden nummer og, uden for Lovtidende, "erstatter", "afløser" og
"bortfalder" tæller, når Retsinformations felter også forbinder de to), og dagen for den ophævelse kan læses (ophaevelsesdag, forskriftsdag) og ligger efter den dag,
eksporten er hentet (hold_i_kraft). status har så feltet ophaeves: dag, vaerdi (den ophævende forskrift), paragraf, ophaevelse og ikrafttraeden (ordlyden), historisk_markeret, kilder, sikkerhed og metode;
datoer.historisk_markeret står også. Fastsætter ministeren, hvornår den ophævende paragraf træder i kraft, er dagen den, en hentet gældende ikrafttrædelsesbekendtgørelse sætter netop den paragraf i kraft
("§ 40 i lov om …, jf. lovbekendtgørelse nr. … af …, sættes i kraft."; sat_i_kraft_ved er bekendtgørelsen). En ændringsforskrift, der er markeret samme dag som den holdte forskrift, den ændrer efter ÆndrerI, eller tidligst den dag, den ophævende forskrift blev udstedt, følger den (feltet foelger i stedet for ordlyden, sandsynlig,
metode aendret-forskrift). En lov med en nyere gældende lovbekendtgørelse holdes ikke: den nyere er den samme lov. Dagen gættes aldrig: uden en læst tekst, uden en dag eller med to mulige dage følger
dokumentet markeringen. Det gør det også, når det selv først træder i kraft senere, og når markeringen er ældre end den ophævende forskrift, så den må komme af noget andet. En vejledning, der erstatter en anden uden
at nævne en dag, giver ingen dag. katalogs tal opregner de dokumenter, der holdes, dem, der blev historiske i kørslen (målt mod det katalog, der lå der før), med grunden, og, uanset det tidligere katalog,
dem, der er markeret det seneste halve år, og hvor en senere gældende forskrift i Retsinformations felter ikke er hentet. En senere kørsel på en nyere eksport ophæver selv holdet. En hjemmel_for-kant fra en
forskrift, der først træder i kraft senere, har feltet gyldig_fra med dagen (dater_hjemmel).

De kanter, en senere ændringsforskrift har gjort forkert på en måde, læseren ikke følger (bestemmelsen ophævet eller affattet på ny, rollen lagt hos en anden instans), rettes efter en liste, der
føres i hånden: raw/populate/2026-12-17-foraeldede-kanter.tsv (FORAELDEDE) med kolonnerne kant (fra|type|dokument), aendret_ved (ændringsforskrifterne, adskilt af komma), ny_node, ny_bestemmelse,
ny_saetning og grund (ændringsforskriftens ordlyd). Kanten fjernes, og dokumentet får den i feltet foraeldede_kanter (ret_foraeldede). Kun en række med ny_saetning giver en kant fra den nye instans,
og kun når sætningen står ordret i en hentet ændringsforskrift, der er trådt i kraft; ellers står den nye instans alene i feltets ny_instans. katalog stopper på en række, hvis kant ikke længere
findes, så listen ikke forældes i stilhed: følger læseren senere selv ændringen, skal rækken fjernes.

En historisk lov eller lovbekendtgørelse uden gældende version får feltet afloeser, når en af dens kandidater (kandidater: hovedlove i dens
SenereAendringer, der selv nævner den i ÆndrerI) har en ophævelsesbestemmelse, der nævner den med nummer og dato (afloeser, i kandidatens hentede
tekst). Lovfamilien fortsætter så til afløserens gældende version (foelg_afloeser: gaeldende_version og afloeser_fra), også på hjemmel_for-kanterne.
Kandidater uden hentet tekst hentes af tekst.py hent (trinnet afloeser) og står indtil da ubekræftede. En lov, der kun rydder en forældet lov
op, er ikke afløser: de læste par står i raw/populate/2026-11-21-afloeser-oprydning.tsv, og familien fortsætter ikke til dem.
"""
from __future__ import annotations

import collections
import contextlib
import csv
import datetime
import functools
import hashlib
import importlib.util
import io
import json
import os
import re
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent


def modul(navn: str, sti: Path):
    spec = importlib.util.spec_from_file_location(navn, sti)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


P = modul("populate", HERE.parent / "populate.py")
X = modul("extract", HERE / "extract.py")
K = modul("katalog", HERE / "katalog.py")

L = HERE.parents[1]
KAT = L / "dk-regulering" / "katalog"
OPRYDNING = L / "raw" / "populate" / "2026-11-21-afloeser-oprydning.tsv"
FORAELDEDE = L / "raw" / "populate" / "2026-12-17-foraeldede-kanter.tsv"
EKS = L / "intermediate" / "corpus" / "eksport"
TL = L / "intermediate" / "corpus" / "tidslinjer.jsonl"
TIDSLINJEFELTER = ("href", "documentTypeId", "isMainLaw", "isHistoric", "signatureDate")
SAMLINGER = {"lta": 1, "ltb": 2, "ltc": 3, "mt": 4, "retsinfo": 5, "ft": 6, "fob": 7}
ANDRE = ("ltb", "ltc", "mt", "retsinfo", "fob", "ft")
PRAKSIS = {"endelig-adm-afgørelse", "afgørelse", "udtalelse", "udtalelser", "dom", "kommentar"}
METODE = "retsinformation-eksport"
UNDERSKRIFT = "underskriftssted"
UNDERSKREVNE = ("bekendtgørelse", "ændringsbekendtgørelse", "cirkulære")
UDEN_FELT = {"arvet": "overtaget fra den lovgivning, dokumentet hører under", "haiku": "maskinelt klassificeret ud fra dokumentets titel, type og myndighed"}
PRAEAMBEL = "praeambel"
FODNOTE = "fodnote"
XMLTEKST = "xml-tekst"
TITELMATCH = "titel-navnematch"
NAVNEMETODER = {"kort", "lovom", "kort+lovom", TITELMATCH}
VERSIONSFELTER = ("gaeldende_version", "nyeste_version_afloeser_mangler")
AENDRERFELT = "aendrer-i"
SENEREFELT = "senere-aendringer"
SAMFOREKOMST = "tekst-samforekomst"
BESTEMMELSE = "bestemmelse"
PROEVELSE = "domstolsproevelse"
TYPER = {"Anordningsbekendtgørelse": "bekendtgørelse-af-anordning"}
LOVE = ("lov", "lovbekendtgørelse")
FORSKRIFTER = {"bekendtgørelse", "ændringsbekendtgørelse", "ikrafttrædelsesbekendtgørelse", "anordning", "ændringsanordning", "ikrafttrædelsesanordning",
               "bekendtgørelse-af-anordning"}


def intervaller(aar: dict, loft: int = 3000) -> list[tuple[str, str, int]]:
    """Sammenhængende årsintervaller (fra, til, antal) med højst loft dokumenter hver, medmindre ét år alene har flere.
    Første interval har ingen nedre og sidste ingen øvre grænse, så dokumenter fra år uden for fortegnelsen også kommer med."""
    start, cur, n = [], [], 0
    for y in sorted(aar):
        if cur and n + aar[y] > loft:
            start.append((cur[0], n))
            cur, n = [], 0
        cur.append(y)
        n += aar[y]
    start += [(cur[0], n)] if cur else []
    return [("" if i == 0 else fra, str(int(start[i + 1][0]) - 1) if i + 1 < len(start) else "", antal) for i, (fra, antal) in enumerate(start)]


def linje(d: dict) -> str:
    """Én JSON-linje. NEL, U+2028 og U+2029 skrives som escapes, så læsere, der regner dem for linjeskift (str.splitlines), ikke deler posten."""
    return json.dumps(d, ensure_ascii=False).translate({0x85: "\\u0085", 0x2028: "\\u2028", 0x2029: "\\u2029"}) + "\n"


def raekker(raw: bytes) -> list[dict]:
    """Eksportens rækker som dicts uden tomme felter; filen er UTF-16 uden BOM med semikolon som skilletegn."""
    text = raw.decode("utf-16-le" if raw[1:2] == b"\x00" else "utf-8-sig").lstrip("﻿")
    return [{k: v for k, v in r.items() if v and k != "Rank"} for r in csv.DictReader(io.StringIO(text), delimiter=";")]


def cachedag(url: str) -> str:
    """Den dag, populate.get hentede svaret: cachefilens tid. Et svar fra cachen kan være op til syv dage gammelt."""
    return str(datetime.date.fromtimestamp((P.CACHE / (hashlib.sha1(url.encode()).hexdigest() + ".raw")).stat().st_mtime))


def hentedag(r: dict | None, idag: str) -> str:
    """Datoen for en eksportrække: feltet Hentet fra en delvis hentning, ellers den fulde eksports dato."""
    return (r or {}).get("Hentet", idag)


def hent(samling: str | None = None, fra: str | None = None, til: str | None = None) -> dict:
    if samling:
        fil = EKS / f"{samling}.jsonl"
        if samling not in SAMLINGER or not fra:
            raise SystemExit(f"brug: eksport.py hent SAMLING ÅR [TIL], SAMLING en af {', '.join(SAMLINGER)}")
        if not fil.exists():
            raise SystemExit(f"{fil} findes ikke: en delvis hentning fletter ind i den fulde eksport, så kør først eksport.py hent")
        url = f"{P.RI}/api/documentsearch/csv?ppm={SAMLINGER[samling]}&yl={fra}" + f"&yh={til}" * bool(til)
        status, raw = P.get(url)
        if status != "ok":
            raise SystemExit(f"{samling} {fra}-{til or ''}: {status}")
        ud = {r["EliUrl"]: r for r in map(json.loads, fil.open(encoding="utf-8"))}
        nye = {r["EliUrl"]: {**r, "Hentet": cachedag(url)} for r in raekker(raw) if r.get("EliUrl")}
        stats = {samling: {"nye": len(nye.keys() - ud.keys()), "ajourført": len(nye.keys() & ud.keys()), "uændrede": len(ud.keys() - nye.keys())}}
        ud.update(nye)
        fil.write_text("".join(linje(ud[k]) for k in sorted(ud)), encoding="utf-8")
        return stats
    aar = collections.defaultdict(collections.Counter)
    for line in P.SITEMAP.open(encoding="utf-8"):
        dele = json.loads(line)["eli"].split("/")
        aar[dele[2]][dele[3][:4]] += 1
    EKS.mkdir(parents=True, exist_ok=True)
    stats, dage = {}, [str(datetime.date.today())]
    for navn, ppm in SAMLINGER.items():
        ud = {}
        for y1, y2, _ in intervaller(aar[navn]):
            status, raw = P.get(url := f"{P.RI}/api/documentsearch/csv?ppm={ppm}" + f"&yl={y1}" * bool(y1) + f"&yh={y2}" * bool(y2))
            if status != "ok":
                raise SystemExit(f"{navn} {y1}-{y2}: {status}")
            dage.append(cachedag(url))
            ud.update((r["EliUrl"], r) for r in raekker(raw) if r.get("EliUrl"))
        (EKS / f"{navn}.jsonl").write_text("".join(linje(ud[k]) for k in sorted(ud)), encoding="utf-8")
        stats[navn] = {"eksport": len(ud), "sitemap": sum(aar[navn].values()), "gældende": sum(r.get("Historisk") != "True" for r in ud.values())}
    (EKS / "hentet").write_text(min(dage), encoding="utf-8")
    return stats


def dato(s: str | None) -> str | None:
    return f"{s[:4]}-{s[4:6]}-{s[6:8]}" if s and len(s) >= 8 else None


def nid(eli: str) -> str:
    return eli.rstrip("/").split("/eli/")[1].replace("/", "-")


def eliside(i: str) -> str:
    """Dokumentets side hos Retsinformation, hvor felterne i eksporten også står; for Lovtidende A er katalogpostens kilde dokumentets XML."""
    return f"{P.RI}/eli/{i.replace('-', '/')}"


def titelnoegle(navn: str) -> str:
    return P.norm(re.sub(r"\(\*\s*\d+\)", " ", navn)).removeprefix("bekendtgørelse af ")


def henvist(tekst: str | None, ids: dict) -> list[str]:
    """Katalog-id'er for de dokumenter i Lovtidende A, en liste af betegnelser ("LBK nr 1031 af 06/09/2024,…") nævner med nummer og dato. Et cirkulære eller en vejledning uden for Lovtidende A
    ("CIR nr 100 af 11/06/1979") kan have samme nummer og år som et dokument i Lovtidende A, men ikke samme dato."""
    fundet = ((f"lta-{m[4]}-{m[1]}", f"{m[4]}-{m[3]}-{m[2]}") for m in re.finditer(r"\b[A-ZÆØÅ]{3} nr (\d+) af (\d\d)/(\d\d)/(\d{4})", tekst or ""))
    return list(dict.fromkeys(i for i, dag in fundet if i in ids and ids[i]["datoer"].get("udstedt") == dag))


@functools.lru_cache(8)
def aendrede(xml: str) -> set[tuple[str, str]]:
    """(katalog-id, dato) for de forskrifter, en ændringsforskrift ændrer efter sin egen tekst: basisforskriften i hver linje "I ... foretages følgende ændring(er):" (basisforskrift), også når ledsætningen
    er delt i to linjer ("I lov nr. 460 af 12. juni 2009 om ændring af ... andre love." og "(Konsekvenser af ...) foretages følgende ændringer:")."""
    linjer = [ren(x) for x in re.findall(r"(?s)<Linea\b[^>/]*>(.*?)</Linea>", egen(xml))]
    return {b for foer, x in zip(["", *linjer], linjer) if INDLEDT.search(x) and (b := basisforskrift(x) or (basisforskrift(f"{foer} {x}") if foer.startswith("I ") and not foer.endswith(":") else None))}


def samme_forskrift(a: dict, b: dict) -> bool:
    """Er a og b det samme dokument eller to versioner af samme lov (samme titel)?"""
    return a["id"] == b["id"] or {a["type"], b["type"]} <= set(LOVE) and titelnoegle(a["navn"]) == titelnoegle(b["navn"])


def bekraeftet(maal: str, xml: str | None, ids: dict) -> bool | None:
    """Ændrer en forskrift maal efter sin egen hentede tekst (aendrede)? Også når teksten nævner en anden version af samme lov (samme titel), for en ændringslov ændrer loven og kan være skrevet, før den
    nyeste lovbekendtgørelse kom: LOV nr. 1322 af 20. november 2025 ændrer lov om ejendomskreditselskaber, "jf. lovbekendtgørelse nr. 285 af 1. marts 2023", også som LBK nr. 1539 af 18. november 2025.
    None, når forskriften ikke er hentet eller er uden tekst."""
    if "<Linea" not in egen(xml or ""):
        return None
    baser = [ids[b] for b, dag in aendrede(xml) if b in ids and ids[b]["datoer"].get("udstedt") == dag]
    return any(samme_forskrift(b, ids[maal]) for b in baser)


def grundlag(d: dict, maal: str, felt: str, laest: bool | None) -> dict:
    """Et led i dokumentfeltet aendrer_grundlag: hvor et dokument i aendrer kommer fra, når det ikke er en ændringsforskrifts ÆndrerI eller titel. Kilden er siden for det dokument, hvis felt siger det, og så forskriftens tekst,
    når den bekræfter det (bekraeftet); ellers er ledet sandsynligt."""
    return {"til": maal, "metode": felt + "+tekst" * bool(laest), "sikkerhed": "verificeret" if laest else "sandsynlig", "kilder": [eliside(d["id"] if felt == AENDRERFELT else maal), *(d["kilder"][:1] if laest else [])]}


def senere_udstedt(maal: str, fra: str, ids: dict, eks: dict) -> bool:
    """Er maal udstedt efter fra? En lov, fra selv er udstedt efter ifølge hjemmelsfeltet, tæller ikke som senere: BEK nr. 1467 af 15. december 2004 sætter LOV nr. 1429 af 22. december 2004 i kraft."""
    egen_lov = ids[maal].get("type") == "lov" and eks.get(maal, {}).get("ACCN", "-") in eks.get(fra, {}).get("HjemmelVedroerer", "").split(",")
    return ids[maal]["datoer"].get("udstedt", "") > ids[fra]["datoer"].get("udstedt", "9") and not egen_lov


def ret_aendrer(docs: list[dict], titler: dict, eks: dict, ids: dict, xml) -> collections.Counter:
    """Sæt aendrer på ændringsforskrifterne, ikrafttrædelsesforskrifterne og hovedlovene. Et dokument udstedt efter forskriften er aldrig med, for det kan den ikke have ændret.
    En ændringsforskrift har de dokumenter, titlen peger på (titler), når de ikke er modsagt, og så dem, Retsinformations ÆndrerI nævner. Et dokument fra titlen er modsagt, når ÆndrerI nævner dokumenter
    i kataloget, men ikke det, dets SenereAendringer ikke nævner ændringsforskriften, og ændringsforskriftens hentede tekst (xml(id), None når den ikke er hentet) ikke ændrer det med nummer og dato
    (aendrede): titlen nævner også love, der ikke ændres ("Konsekvensrettelser som følge af lov om leje"). Dokumenter, kun deres egen SenereAendringer siger, at den har ændret, er også med: verificeret, når
    forskriftens tekst bekræfter det (bekraeftet), udeladt, når teksten er læst uden at gøre det (feltet nævner også forskrifter, der ophæver dokumentet), og ellers sandsynlig, medmindre titlen siger
    "ophævelse af" (aendrer_grundlag, grundlag).
    En ikrafttrædelsesforskrift har de dokumenter, titlen peger på.
    En hovedlov kan også ændre andre love ("§ 40. I lov om ... foretages følgende ændring:"), men dens ÆndrerI og dokumenternes SenereAendringer nævner også alt det, den ophæver. Et dokument er kun med, når
    lovens tekst bekræfter det (verificeret), eller når teksten ikke er læst, ÆndrerI nævner det, og det stadig gælder (sandsynlig; aendrer_grundlag). Bekendtgørelser, lovbekendtgørelser og ophævelser får
    ingen: deres felter nævner det, de afløser.
    Returnerer antallet af par fra hver kilde og af udeladte par."""
    tal, senere = collections.Counter(), collections.defaultdict(list)
    for m in ids:
        for i in henvist(eks.get(m, {}).get("SenereAendringer"), ids) if m.startswith("lta-") else ():
            senere[i].append(m)
    for d in docs:
        d.pop("aendrer_grundlag", None)
        if d["dokumentrolle"] == "ikrafttræden" and (titel := titler.get(d["id"])):
            d["aendrer"] = [m for m in titel if not senere_udstedt(m, d["id"], ids, eks)]
            tal["ikrafttrædelsesforskriftens titel"] += len(d["aendrer"])
            tal["udstedt efter ikrafttrædelsesforskriften og udeladt"] += len(titel) - len(d["aendrer"])
            if not d["aendrer"]:
                del d["aendrer"]
        hovedlov = d["type"] == "lov" and d["dokumentrolle"] == "hoved"
        if d["dokumentrolle"] != "ændring" and not hovedlov:
            continue
        i = d["id"]
        kilder = [m for m in henvist(eks.get(i, {}).get("ÆndrerI"), ids) if m != i], titler.get(i, [])
        felt, titel = ([m for m in k if not senere_udstedt(m, i, ids, eks)] for k in kilder)
        beholdt = [m for m in titel if not felt or m in felt or m in senere[i] or (m, ids[m]["datoer"].get("udstedt")) in aendrede(xml(i) or "")]
        d["aendrer"] = [] if hovedlov else list(dict.fromkeys(beholdt + felt))
        if not hovedlov:
            tal.update({"fra ÆndrerI": len(felt), "kun fra titlen": len(set(beholdt) - set(felt)), "fra titlen, modsagt og udeladt": len(titel) - len(beholdt),
                        "udstedt efter ændringsforskriften og udeladt": len(set().union(*kilder) - {*felt, *titel})})
        for m in dict.fromkeys(felt + senere[i]):
            if m in (i, *d["aendrer"]) or senere_udstedt(m, i, ids, eks):
                continue
            laest = bekraeftet(m, xml(i), ids)
            med = laest or laest is None and (m in felt and ids[m]["status"]["vaerdi"] == "gældende" if hovedlov else "ophævelse af" not in d["navn"].lower())
            tal[("hovedlove, " if hovedlov else "kun fra SenereAendringer, ") + ("bekræftet af teksten" if laest else "teksten ikke læst" if med else "udeladt, teksten eller titlen siger andet")] += 1
            if med:
                d["aendrer"].append(m)
                d.setdefault("aendrer_grundlag", []).append(grundlag(d, m, AENDRERFELT if m in felt else SENEREFELT, laest))
        if not d["aendrer"]:
            del d["aendrer"]
    return tal


def lovnavne(titel: str) -> set[str]:
    """De navne, en tekst kan nævne en lov ved efter dens titel: det korte navn i bestemt form ("retsplejeloven" af "(Retsplejeloven)", "postloven" af "Postlov") og emnet ("om rettens pleje"),
    uden fodnotemærker, "Bekendtgørelse af" (også "aflov" og "af_lov", som står i nogle titler) og et afsluttende "m.v."."""
    t = " ".join(re.sub(r"\(\*\s*\d*\)|(?<=\w|\))\d+\)", " ", titel.lower().replace("\\n", " ")).split()).strip(" .")
    kort = re.search(r"\(([a-zæøå\- ]*lov)(?:en)?\)$", t)
    t = re.sub(r"^bekendtgørelse af[ _]*", "", t[:kort.start()] if kort else t).strip(" .,")
    om = re.match(r"lov(?:en)? (om .+)$", t)
    return {n.strip().removesuffix("en") + "en" for n in ([kort[1]] if kort else []) + ([t] if re.fullmatch(r"[a-zæøå\-]+lov(?:en)?", t) else [])} | (
        {re.sub(r"(?: (?:m|v|mv|mm|fl|mfl))+$", "", P.norm(om[1]))} if om else set())


def baerer(a: set[str], b: set[str]) -> bool:
    """Har to love (lovnavne) samme navn, eller fortsætter b's navn a's ("om miljøvurdering af planer og programmer" og "… og af konkrete projekter (VVM)")?"""
    return bool(a & b) or any(y.startswith(x + " ") for x in a for y in b if x.startswith("om "))


def versionsvaelger(ids: dict, laes, bekendtgjort):
    """vaelg(lov, dag, nr): den version af loven, et dokument udstedt dag mener, når det kun nævner loven ved navn, eller None, når lovfamilien eller datoerne ikke afgør det.
    Det er den senest udstedte blandt lovens versioner (samme tidslinje, eller samme familie og samme navn), en afløser med samme navn eller navnet fulgt af flere ord ("om miljøvurdering af planer og programmer" og
    "… og af konkrete projekter (VVM)") og en anden lov med samme korte navn, som har en tidslinje og er begyndt, efter at loven fik sin sidste version.
    None, når den seneste ikke kan regnes med: en afløser med et andet navn, en version i familien uden navnet, en anden lov med samme korte navn uden tidslinje eller fra samme tid som loven, eller en version,
    Retsinformation har markeret som historisk før dag: da er loven afløst eller ophævet. 1. januar 1900 er en ukendt dato: så er det None, når en lov med samme navn, som ikke er
    blandt versionerne, er udstedt før dag ("højskoleloven" i 2020 er ikke versionen fra 2000), og ellers lovens sidste version, også når loven kan være ophævet ("lov om social bistand"). None også, når versionen har et andet navn, og en sådan anden lov er kommet til siden:
    "børneloven" er efter 2001 børneloven og ikke den lov om børns forsørgelse, tidslinjen fører den gamle børnelov videre til. En version udstedt samme dag som dokumentet med et højere nummer end nr
    er ikke udstedt endnu; for love er nr None, for love og lovbekendtgørelser udstedt samme dag nævner hinanden uanset nummer. En ny hovedlov tæller først, når den er
    trådt i kraft (ikraftled); None, når det ikke kan læses, eller når kun en del af den er trådt i kraft. Love for Grønland og Færøerne vælges kun mellem hinanden."""
    udstedt, nummer = lambda i: ids[i]["datoer"].get("udstedt", ""), lambda i: (udstedt(i), int(i.rsplit("-", 1)[1]))
    familie = lambda i: ids[i].get("gaeldende_version") or ids[i].get("nyeste_version_afloeser_mangler") or i
    navne = {i: lovnavne(d["navn"]) for i, d in ids.items() if d["type"] in LOVE and d.get("dokumentrolle") == "hoved" and udstedt(i)}
    led, bred, kort = (collections.defaultdict(list) for _ in range(3))
    for i, navn in navne.items():
        led[lovled(ids, i)].append(i)
        bred[familie(i)].append(i)
        for n in navn:
            if n.endswith("loven") and " " not in n:
                kort[n].append(i)
    tidslinje = lambda i: ids[i].get("familie_metode") == "tidslinje"
    samme = lambda t, v: baerer(navne[t], navne[v])

    @functools.lru_cache(None)
    def versioner(t: str) -> dict[str, bool]:
        ud = {v: tidslinje(t) and tidslinje(v) or samme(t, v) or samme(v, t) for v in led[lovled(ids, t)]}
        sidst = max(map(udstedt, ud))
        ud = {**{v: samme(t, v) for v in bred[familie(t)]}, **ud}
        for w in [w for n in sorted(navne[t]) for w in kort.get(n, ()) if w not in ud]:
            if w not in ud:
                efter = sidst < min(map(udstedt, led[lovled(ids, w)]))
                ud.update((v, efter and tidslinje(v)) for v in led[lovled(ids, w)] if v not in ud)
        return {v: ok for v, ok in ud.items() if ids[v]["territorium"] == ids[t]["territorium"]}

    @functools.lru_cache(None)
    def navnet_overtaget(v: str) -> str:
        return min((udstedt(w) for w in navne if udstedt(w) > udstedt(v) and samme(v, w) and ids[w]["territorium"] == ids[v]["territorium"]), default="9")

    @functools.lru_cache(None)
    def ikraft(v: str) -> list[str | None]:
        return [dag for _, dag, *_ in ikraftled(x, bekendtgjort(v))] if (x := laes(v)) else []

    def vaelg(lov: str, dag: str, nr: int | None = None) -> str | None:
        mulige = [v for v in versioner(lov) if udstedt(v) < dag or udstedt(v) == dag and (nr is None or v == lov or nummer(v)[1] < nr)] if lov in navne and dag else []
        while mulige:
            v = max(mulige, key=nummer)
            historisk = ids[v]["datoer"].get("historisk_markeret", "")
            if not versioner(lov)[v] or "1900-01-01" < historisk < dag or historisk == "1900-01-01" and navnet_overtaget(v) <= dag:
                return None
            if not (samme(lov, v) or samme(v, lov)) and any(not ok for m, ok in versioner(lov).items() if udstedt(lov) < udstedt(m) <= dag):
                return None
            if v == lov or ids[v]["type"] != "lov" or len(mulige) == 1:
                return v
            dage = ikraft(v)
            if not dage or None in dage or min(dage) <= dag < max(dage):
                return None
            if max(dage) <= dag:
                return v
            mulige.remove(v)
        return None

    return vaelg


def kun_nummereret(xml: str, navne: set[str], antal: int) -> set[str] | None:
    """Katalog-id'erne på de versioner, teksten sætter nummer på, når hver omtale af loven ved navn (navne: lovnavne) følges af et nummer ("elsikkerhedsloven, jf. lovbekendtgørelse nr. 26 af 10. januar 2019");
    None, når loven også nævnes uden nummer, eller når færre omtaler end antal er fundet."""
    x = ren(xml)
    navn = "|".join(r"[\W_]+".join(map(re.escape, n.split())) + ("s?" if n.endswith("loven") else "") for n in sorted(navne, key=len, reverse=True))
    ud = [re.match(r"(?:\s+m\.?\s?[mv]\.?)?(?:\s+\([^)]*\))?,?\s+(?:jf\.\s+)?(?:lov|lovbekendtgørelse)\s+nr\.\s*(\d+)\s+af\s+(?:\d{1,2}\.\s+\w+\s+|[\d./-]+?)(\d{4})\b", x[m.end():m.end() + 160], re.IGNORECASE)
          for m in re.finditer(rf"\b(?:{navn})\b", x, re.IGNORECASE)] if navn else []
    return {f"lta-{m[2]}-{m[1]}" for m in ud} if ud and len(ud) >= antal and all(ud) else None


def anden_type(xml: str, d: dict) -> bool:
    """Nævner teksten nummeret kun som en lov ("lovbekendtgørelse nr. 1077 af 28. august 2024"), mens d, som har nummeret og datoen, ikke er en lov, og står ingen af ordene i d's titel (6 bogstaver eller flere,
    ikke dokumenttypen) i de 200 tegn på hver side? Så er nummeret eller årstallet en skrivefejl i kilden, og det er ikke d, teksten mener."""
    if d["type"] in (*LOVE, "ændringslov"):
        return False
    nr = re.compile(rf"\b(\w+)\s+nr\.?\s*{d['id'].rsplit('-', 1)[1]}\s+af\s", re.IGNORECASE)
    lov = lambda x: bool(ord_ := [m[1].lower() for m in nr.finditer(x)]) and all(o.startswith(("lov", "lbk")) for o in ord_)
    if not lov(xml):
        return False
    x = ren(xml).lower()
    titel = {w for w in re.findall(r"\w{6,}", d["navn"].lower()) if not re.fullmatch(r"bekendtgørelsen?|ændring|ikrafttræden|anordning", w)}
    return lov(x) and not any(titel & set(re.findall(r"\w+", x[max(0, m.start() - 200):m.end() + 200])) for m in nr.finditer(x))


def ret_navnekanter(kanter: list[dict], ids: dict, eks: dict, laes, bekendtgjort) -> tuple[list[dict], collections.Counter]:
    """Kanterne med de henvisninger rettet, som bulk-høsten har læst alene af et navn (NAVNEMETODER), og antallet pr. udfald. En henvisning til en lov flyttes til den version, der gjaldt, da dokumentet blev udstedt
    (versionsvaelger), og står, som den er, når det ikke kan afgøres. Er det dokumentet selv, fjernes kanten, når den gik til en version udstedt efter dokumentet, eller når den hentede tekst ikke nævner
    nummeret; uden hentet tekst står den, for en lovbekendtgørelse nævner selv sin forgænger. En titelkant fra en ændringsforskrift står også, når ÆndrerI nævner den version, den går til, eller en
    tredje, og en fra en ikrafttrædelsesforskrift, når loven siden har skiftet det navn, der står i titlen, for titlen gengiver en ældre ændringslovs titel; til andet end en lov flyttes den til den ene forskrift med samme titel, ÆndrerI nævner, udstedt senest samme dag som ændringsforskriften, når hverken ÆndrerI eller SenereAendringer kobler de to. En kant læst af lovens navn i teksten fjernes, når den hentede
    tekst alle steder sætter en anden versions nummer på navnet, og dokumentet har kanten til den version (kun_nummereret). Findes kanten, der flyttes til, i forvejen, bliver den stående, og omtalerne
    og metoderne lægges sammen, når den også er læst af navnet; en titelkant går dog forud, for ret_aendrer læser titlens dokumenter ved den."""
    vaelg, tal = versionsvaelger(ids, laes, bekendtgjort), collections.Counter()
    kerne = lambda i: re.sub(r"(?: (?:m|v|mv|mm))+$", "", P.norm(re.sub(r"\([^)]*\)|\d+\)", " ", ids[i]["navn"])))
    gentaget = re.compile(r"(?<=nævner loven )\d+")
    ud, plads, nummereret = [], {}, collections.defaultdict(set)

    def maal(e: dict) -> str:
        fra, til = e["from"], e["to"]
        felt = henvist(eks.get(fra, {}).get("ÆndrerI"), ids) if e["metode"] == TITELMATCH else []
        if ids[til]["type"] not in LOVE:
            samme = [m for m in felt if ids[m]["type"] not in LOVE and ids[m].get("dokumentrolle") == "hoved" and kerne(m) == kerne(til)
                     and "" < ids[m]["datoer"].get("udstedt", "") <= ids[fra]["datoer"].get("udstedt", "")]
            if len(samme) != 1 or ids[fra].get("dokumentrolle") != "ændring" or fra in henvist(eks.get(til, {}).get("SenereAendringer"), ids):
                return til
            tal["titelkanter flyttet til den forskrift, ÆndrerI nævner"] += 1
            return samme[0]
        ny = vaelg(til, ids[fra]["datoer"].get("udstedt", ""), None if ids[fra]["type"] in (*LOVE, "ændringslov") else int(fra.rsplit("-", 1)[1]))
        if ny and ny != til and (til in felt or ny not in felt and any(lovled(ids, m) in {lovled(ids, til), lovled(ids, ny)} for m in felt)
                                 or e["metode"] == TITELMATCH and ids[fra].get("dokumentrolle") == "ikrafttræden" and ids[til]["datoer"]["udstedt"] <= ids[fra]["datoer"]["udstedt"]
                                 and not baerer(navne := lovnavne(ids[til]["navn"]), lovnavne(ids[ny]["navn"])) and any(n.startswith("om ") and n in P.norm(ids[fra]["navn"]) for n in navne)):
            ny = None
        if ny == fra and ids[til]["datoer"]["udstedt"] <= ids[fra]["datoer"]["udstedt"] and ("<Paragraf" not in (x := laes(fra) or "") or re.search(
                rf"\bnr\.?\s*{til.rsplit('-', 1)[1]}\s+af\s[^,;()]{{0,20}}\b{til[4:8]}\b", ren(x))):
            tal["navnekanter til en lov, der står: versionen er dokumentet selv, og teksten nævner den anden version med nummer eller er ikke hentet"] += 1
            return til
        tal["navnekanter til en lov, " + ("der står: familien eller datoerne afgør ikke versionen" if ny is None else "der allerede går til den gældende version" if ny == til else "flyttet til den version, der gjaldt")] += 1
        return ny or til

    for e in kanter:
        if e["type"] != "henviser_til":
            ud.append(e)
            continue
        flyttet = e.get("metode") in NAVNEMETODER and e["from"] in ids and e["to"] in ids and (ny := maal(e)) != e["to"]
        if flyttet and ny == e["from"]:
            tal["heraf fjernet: versionen er dokumentet selv"] += 1
            continue
        if flyttet:
            e = {**{k: v for k, v in e.items() if k not in VERSIONSFELTER}, "to": ny, **{k: ids[ny][k] for k in VERSIONSFELTER if ids[ny].get(k)}}
            if ids[ny]["datoer"].get("historisk_markeret") == "1900-01-01":
                e["beskrivelse"] = e["beskrivelse"].replace("versionen der gjaldt ved udstedelsen", "lovens seneste version ved udstedelsen")
        noegle = e["from"], e["to"]
        if noegle in plads and (flyttet or plads[noegle][1]):
            foer = ud[n := plads[noegle][0]]
            tal["heraf lagt sammen med en kant, der fandtes"] += 1
            if TITELMATCH in (e["metode"], foer["metode"]):
                ud[n] = e if e["metode"] == TITELMATCH else foer
            elif {e["metode"], foer["metode"]} <= NAVNEMETODER:
                ud[n] = {**foer, "metode": "+".join(sorted({*foer["metode"].split("+"), *e["metode"].split("+")})), "beskrivelse": gentaget.sub(str(sum(int(gentaget.search(k["beskrivelse"])[0]) for k in (foer, e))), foer["beskrivelse"])}
            elif foer["metode"] in NAVNEMETODER:
                ud[n] = e
            continue
        plads[noegle] = len(ud), flyttet
        ud.append(e)
    for e in ud:
        if e["type"] == "henviser_til" and e["metode"] not in NAVNEMETODER:
            nummereret[e["from"]].add(e["to"])

    def andet_nummer(e: dict) -> bool:
        if e["type"] != "henviser_til" or e["metode"] not in NAVNEMETODER - {TITELMATCH} or e["to"] not in ids:
            return False
        andre = {m for m in nummereret[e["from"]] - {e["to"]} if m in ids and ids[m]["type"] in LOVE and lovled(ids, m) == lovled(ids, e["to"])}
        x = laes(e["from"]) if andre else None
        return bool(x and (v := kun_nummereret(x, set().union(*(lovnavne(ids[i]["navn"]) for i in {e["to"], *andre})), int(gentaget.search(e["beskrivelse"])[0]))) and v <= andre)

    beholdt = [e for e in ud if not andet_nummer(e)]
    tal["navnekanter fjernet: teksten sætter overalt en anden versions nummer på navnet"] = len(ud) - len(beholdt)
    return beholdt, tal


def titelkant(e: dict, ids: dict, eks: dict) -> dict:
    """En kant fra en ændringsforskrifts titel er verificeret, når Retsinformations ÆndrerI også nævner dokumentet, og ellers sandsynlig, og det er en kant fra en ikrafttrædelsesforskrifts titel altid. Den
    siger kun, at navnet står i titlen, når dokumentet ikke er med i forskriftens aendrer (ret_aendrer). Kilden til en verificeret kant er forskriftens side, hvor ÆndrerI står, som for hjemmelsfeltet
    (hjemmelkant). Metoden er den samme i alle tilfælde, for ret_aendrer læser titlens dokumenter ved den."""
    fra, til = e["from"], e["to"]
    d = ids.get(fra, {})
    if e.get("metode") != TITELMATCH or d.get("dokumentrolle") not in ("ændring", "ikrafttræden"):
        return e
    ikraft = d["dokumentrolle"] == "ikrafttræden"
    if til in d.get("aendrer", []) and ikraft:
        tekst = "sætter i kraft (ifølge titlen; versionen der gjaldt på tidspunktet)"
    elif til in d.get("aendrer", []):
        if til in henvist(eks.get(fra, {}).get("ÆndrerI"), ids):
            return {**e, "beskrivelse": "ændrer (ifølge titlen og Retsinformations felt ÆndrerI)", "kilder": [eliside(fra)], "sikkerhed": "verificeret"}
        tekst = "ændrer (ifølge titlen; versionen der gjaldt på tidspunktet)"
    elif senere_udstedt(til, fra, ids, eks):
        tekst = f"navnet står i titlen (navnematch); dokumentet er udstedt efter {'ikrafttrædelses' if ikraft else 'ændrings'}forskriften"
    else:
        tekst = "navnet står i titlen (navnematch); hverken ÆndrerI eller SenereAendringer hos Retsinformation nævner ændringen"
    return {**e, "beskrivelse": tekst, "kilder": d["kilder"], "sikkerhed": "sandsynlig"}


def post(r: dict, idag: str) -> dict:
    """En katalogpost ud fra eksportens række. Lovtidende-betegnelse, dokumentrolle og tekstfelter findes kun for Lovtidende A; i de
    andre samlinger er typen Retsinformations egen dokumenttype, når den ikke er en af katalogets. I Folketingstidende er id'et år og
    samling (5 cifre), en art (et ciffer for dokumenter om et lovforslag), et bogstav og et løbenummer; feltet lovforslag er år og samling
    plus lovforslagets nummer, så fremsat og vedtaget tekst, betænkninger og ændringsforslag om samme lovforslag får samme nøgle."""
    i = nid(r["EliUrl"])
    samling, *_, nr = i.split("-")
    aar, lta = i.split("-")[1][:4], samling == "lta"
    typ = TYPER.get(r["DokumentType"]) or X.norm_type(r["DokumentType"], r["Titel"])
    if typ == "ukendt" and not lta:
        typ = re.sub(r"[^a-zæøå0-9]+", "-", re.sub(r"\(\d sp\)", "", r["DokumentType"].lower())).strip("-")
    u = dato(r.get("UnderskriftDato")) or (f"{aar}-01-01" if lta else None)
    sag = re.search(r"\d+", r.get("Nummer", "")) if samling == "ft" and nr[5].isdigit() else None
    omraade = {"Kun Grønland": "GL", "Kun Færøerne": "FO", "Kun Grønland og Færøerne": "GL+FO"}.get(r.get("GeografiskDækning"))
    udsteder = r.get("AdministrerendeMyndighed") or r.get("Ressort")
    datoer = {"udstedt": u, "historisk_markeret": dato(r.get("HistoriskDato")), "ri_registreret": dato(r.get("PubliceretTidspunkt")),
              "ri_aendret": dato(r.get("SidstPubliceretTidspunkt"))}
    return {
        "id": i, "navn": r["Titel"], "type": typ, "kilder": [eliside(i) + "/xml" * lta],
        "status": {"vaerdi": "historisk" if r.get("Historisk") == "True" else "gældende", "pr": hentedag(r, idag), "sikkerhed": "verificeret"},
        "identifikatorer": {**({"lovtidende": f"{X.ABBR[typ]} nr. {nr} af {u[8:]}/{u[5:7]}/{u[:4]}"} if lta else {}), "document_id": r.get("DokumentId"),
                            "accession": r.get("ACCN"), "sikkerhed": "verificeret"},
        "datoer": {k: v for k, v in datoer.items() if v},
        "territorium": omraade if omraade and K.territorium(r["Titel"]) == "DK" else K.territorium(r["Titel"]),
        **({"dokumentrolle": K.rolle({"type": typ, "titel": r["Titel"]})} if lta else {}),
        "udstedt_af": {"vaerdi": udsteder or "ukendt", "metode": METODE if udsteder else "ingen", "praefiks": (r.get("DokumentId") or "")[:2],
                       "sikkerhed": "verificeret" if udsteder else "ukendt"},
        **({"n_paragraffer": 0, "n_definitioner": 0} if lta else {}),
        **({"lovforslag": f"{nr[:5]}-{int(sag[0])}"} if sag else {}),
    }


def lovkobling(ft: list[dict], love: list[dict]) -> dict:
    """{id på den vedtagne tekst: lov-id}: den lov, hvis titel er den vedtagne teksts uden "Forslag til", og som er underskrevet fra 3 dage
    før til 60 dage efter vedtagelsen. Vedtagne tekster med ingen eller flere sådanne love kobles ikke."""
    titel = lambda t: re.sub(r"\W+", " ", re.sub(r"(?i)^\s*forslag\s+til\s+", "", t.replace("\\n", " ")).lower()).strip()
    dag = lambda d: datetime.date.fromisoformat(d["datoer"]["udstedt"])
    kand = collections.defaultdict(list)
    for d in love:
        kand[titel(d["navn"])].append(d)
    ud = {}
    for d in ft:
        if d["type"] == "lovforslag-som-vedtaget" and d["datoer"].get("udstedt"):
            hit = [x["id"] for x in kand.get(titel(d["navn"]), []) if -3 <= (dag(x) - dag(d)).days <= 60]
            if len(hit) == 1:
                ud[d["id"]] = hit[0]
    return ud


def hjemmelkant(d: dict, lov: dict, citeret: list | None = None, ved: list | None = None) -> dict:
    """Kanten mellem et dokument og den lovgivning, Retsinformation fører det under: hjemmel_for fra loven til forskrifter og vejledninger,
    henviser_til fra afgørelser, udtalelser og domme (PRAKSIS) til loven. citeret er præamblens henvisninger til samme lov (populate.praeambelhjemmel):
    bestemmelserne skrives i from_bestemmelse og den citerede version i citeret_version, når den er en anden end Retsinformations. ved er katalogposterne for den ændringsforskrift,
    der har affattet præamblen på ny, og de senere, der har ændret en del af den (katalog): kanten får affattet_ved med den første, og er bestemmelserne læst af den nye præambel,
    står ændringsforskrifterne som kilder efter dokumentets egen side."""
    praksis, gv = d["type"] in PRAKSIS, lov.get("gaeldende_version")
    tekst = ("hjemmel ifølge Retsinformation (den lovversion, Retsinformation fører forskriften under)" if d["id"].startswith("lta-")
             else "lovgivning, dokumentet vedrører, ifølge Retsinformation (den version, Retsinformation fører dokumentet under)")
    fra = {"from_bestemmelse": list(dict.fromkeys(b for _, bs in citeret for b in bs)),
           **({"citeret_version": citeret[0][0]} if citeret[0][0] != lov["id"] else {})} if citeret and not praksis else {}
    return {"from": d["id"] if praksis else lov["id"], "type": "henviser_til" if praksis else "hjemmel_for", "to": lov["id"] if praksis else d["id"],
            "beskrivelse": tekst, "kilder": [eliside(d["id"]), *(k for v in (ved or []) if fra for k in v["kilder"][:1])], "sikkerhed": "verificeret", "metode": METODE,
            **({"gaeldende_version": gv} if gv else {}), **fra, **({"affattet_ved": ved[0]["id"]} if ved else {})}


def praeambelkant(d: dict, lov: dict, bestemmelser: list[str], ved: list | None = None, egen: bool = False) -> dict:
    """hjemmel_for fra en lov eller bekendtgørelse, som kun dokumentets præambel nævner (metode praeambel). ved som i hjemmelkant: så er ændringsforskrifterne kilden i stedet for dokumentet.
    egen: ændringsforskrifterne har kun ændret en del af dokumentets egen præambel, så dokumentet står som kilde foran dem."""
    return {"from": lov["id"], "type": "hjemmel_for", "to": d["id"], "beskrivelse": "hjemmel ifølge forskriftens præambel" + (f", som en ændringsforskrift har {'ændret' if egen else 'affattet'} den" if ved else ""),
            "kilder": tekstkilder(d, ved, egen), "sikkerhed": "verificeret", "metode": PRAEAMBEL,
            **({"gaeldende_version": gv} if (gv := lov.get("gaeldende_version")) else {}), "from_bestemmelse": list(dict.fromkeys(bestemmelser)), **({"affattet_ved": ved[0]["id"]} if ved else {})}


def dater_hjemmel(kanter: list[dict], ids: dict, egen_dag, idag: str) -> int:
    """gyldig_fra på hver hjemmel_for-kant fra en forskrift, der efter sin egen tekst først træder i kraft efter idag (egen_dag: dagen; "" eller None, når den ikke er læst): Retsinformation flytter
    hjemmelsfeltet til den nye lov, når den udstedes. En lovbekendtgørelse samler gældende bestemmelser og dateres ikke. Returnerer antallet."""
    hjemmel = [e for e in kanter if e["type"] == "hjemmel_for"]
    dage = {i: egen_dag(i) for i in {e["from"] for e in hjemmel} if i in ids and ids[i]["type"] != "lovbekendtgørelse"}
    for e in hjemmel:
        e.pop("gyldig_fra", None)
        if (dag := dage.get(e["from"])) and dag > idag:
            e["gyldig_fra"] = dag
    return sum("gyldig_fra" in e for e in hjemmel)


def fodnotekant(d: dict, retsakt: str, ved: list | None = None, egen: bool = False) -> dict:
    """implementerer_EU fra dokumentet til en EU-retsakt, dets fodnote siger, det gennemfører (metode fodnote). ved og egen som i praeambelkant, for den titelfodnote, retsakten er læst af."""
    return {"from": d["id"], "type": "implementerer_EU", "to": retsakt, "beskrivelse": "dokumentets fodnote siger, at det gennemfører retsakten"
            + (f" (titelfodnoten, som en ændringsforskrift har {'ændret' if egen else 'affattet'} den)" if ved else ""),
            "kilder": tekstkilder(d, ved, egen), "sikkerhed": "sandsynlig", "metode": FODNOTE, **({"affattet_ved": ved[0]["id"]} if ved else {})}


def tekstkilder(d: dict, ved: list | None, egen: bool) -> list[str]:
    """Kilderne til en kant læst af en indledning eller titelfodnote: dokumentets egen side, når teksten er dets egen (uden ændringsforskrifter, eller egen: kun en del er ændret), og så ændringsforskrifternes."""
    return [k for v in [*([] if ved and not egen else [d]), *(ved or [])] for k in v["kilder"][:1]]


def myndigheder(reg: dict) -> dict:
    """{normaliseret navn: (node-id, er det nuværende navn)} for registry'ets instanser, med og uden parentes i navnet, med tidligere navne og med ministerens titel for hvert ministerium.
    Instansens eget navn går forud for et tidligere navn på en anden instans; et navn, flere instanser ellers deler, er udeladt, og det er et fællesnavn uden sin parentes også (FAELLESNAVNE: hver
    uddannelse kan have et "eksamensudvalg", ikke kun revisorernes)."""
    ud = collections.defaultdict(set)
    for n in reg["nodes"]:
        if n["type"] in P.B.INSTANCE_TYPES:
            for navn, nu in [(n["navn"], True), *((t["navn"], False) for t in n.get("tidligere_navne") or [])]:
                ud[P.norm(navn)].add((n["id"], nu))
                kort = P.norm(re.sub(r"\([^)]*\)", "", navn))
                ud[kort if kort not in FAELLESNAVNE else P.norm(navn)].add((n["id"], nu))
    valg = {k: nu if len(nu := {x for x in v if x[1]}) == 1 else v for k, v in ud.items()}
    navne = {k: max(v, key=lambda x: x[1]) for k, v in valg.items() if k and len({i for i, _ in v}) == 1}
    return {**{re.sub(r"ministeriet\b", "ministeren", k): v for k, v in navne.items() if v[0].startswith("min-")}, **navne}


def instansnavne(reg: dict) -> dict:
    """{normaliseret navn: node-id} for de navne, læseren kender: myndigheder og ALIAS."""
    return {**{k: v[0] for k, v in myndigheder(reg).items()}, **ALIAS}


FAELLESNAVNE = {"eksamensudvalget"}
ALIAS = {"kommunalbestyrelsen": "kommune-alle", "kommunen": "kommune-alle", "kommunalbestyrelserne": "kommune-alle", "regionsrådet": "region-alle",
         "rigspolitichefen": "sty-rigspolitiet", "biskoppen": "tilsyn-biskopperne", "socialtilsynet": "tilsyn-socialtilsynene",
         "ankestyrelsens beskæftigelsesudvalg": "sty-ankestyrelsen", "taksationsmyndighederne": "naevn-taksationsmyndighederne",
         "overtaksationskommissionen": "naevn-taksationsmyndighederne", "kirkeministeren": "min-sundhed-og-kirke",
         "direktoratet for kriminalforsorgen": "sty-danmarks-faengsler", "styrelsen for danmarks fængsler": "sty-danmarks-faengsler",
         "politiklagemyndigheden": "sty-politiklagemyndigheden", "det uafhængige tilsyn med bevismidler": "tilsyn-bevismiddeltilsynet",
         "dansk vand og spildevandsforening": "org-danva", "de taksationsmyndigheder": "naevn-taksationsmyndighederne",
         "de ekspropriations og taksationsmyndigheder": "naevn-ekspropriationskommissionerne", "ekspropriations og taksationsmyndighederne": "naevn-ekspropriationskommissionerne",
         "huslejenævnet": "naevn-huslejenaevn", "skatteankenævnene": "naevn-skatteankenaevn", "vurderingsankenævnene": "naevn-vurderingsankenaevn",
         "motorankenævnene": "naevn-motorankenaevn", "skatteankeforvaltningen": "sty-skatteankestyrelsen", "patentankenævnet": "naevn-ankenaevnet-patenter-varemaerker", "statsadvokaten": "sty-statsadvokaterne",
         "provstiudvalget": "tilsyn-provstiudvalgene", "trafik og byggestyrelsen": "sty-trafik-bygge-og-boligstyrelsen", "københavns kommune": "kommune-alle"}
SAETNING = re.compile(r"(?<=[.;])\s+(?=[A-ZÆØÅ])")
KLAGE = re.compile(r"(?:\b(?:påklages?|klages|indbringes?|anke[sr]?)\b(?P<m>[^.;]{0,160}?)\b(?:til|for)|\bklager? til)\s+(?P<end>(?:en\s+)?anden administrativ myndighed end\s+)?",
                   re.IGNORECASE)
ANDET_END_KLAGE = re.compile(r"\btilladelse\s+til\s+anke\b[^,;]*$|\b(?:ansøgning(?:en)?|kopi\s+af\b[^,;]*|indbringe[rs]?\s+opsigelsen)\s+(?:til|for)\s+$|\boplysning\s+om,\s+at\b[^,;]*$|\bved\s+lov,?\s+kan\s+påklages\s+til\s+$",
                             re.IGNORECASE)
SAG = re.compile(r"\b(?:sag(?:en|er|erne)?|tvist(?:en|er|erne)?|(?:erstatnings)?spørgsmål(?:et)?)\b", re.IGNORECASE)
BEHANDLER = re.compile(r"\s+(?:behandler|afgør|træffer afgørelse (?:i|om)) klager\b", re.IGNORECASE)
TILSYN = re.compile(r"\b(?:(?:kan|skal)\s+)?(?:fører?|udøver|varetager)\s+(?P<m>(?:(?!ikke\b|hverken\b)[\w,-]+\s+){0,7}?)(?:tilsyn|kontrol)(?:et|len)?\b", re.IGNORECASE)
TILSYN_AF = re.compile(r"\b(?:tilsyn|kontrol)(?:et|len)?\b[^.;]{0,120}?\b(?:føres|udøves|varetages|foretages|udføres)\s+af\s+", re.IGNORECASE)
KONTROL = re.compile(r"\b(?:(?:kan|skal)\s+)?(?:(?:påser?|kontrollerer?)(?!\s+ikke\b)(?=(?:(?!,\s+(?:og|men|eller|samt)\s).)*?\b(?:at\b.*?\b)?(?:overhold|efterlev|lovlig))|er\s+(?:(?!ikke\b)\w+\s+){0,2}?tilsynsmyndighed(?:en)?)\b|(?<=s)\s+(?:tilsyn|kontrol)\s+med\b",
                     re.IGNORECASE)
LED = (KLAGE, BEHANDLER, TILSYN, TILSYN_AF, KONTROL)
UBESTEMT = ("dom-domstolene", "retten")
RETSVERBUM = r"indbringe[sr]?|indbragt|prøve[st]|forelagt|forelægge[sr]?"
DOMSTOLSLED = re.compile(rf"\b(?P<v>{RETSVERBUM})\b(?P<m>(?:(?!\b(?:{RETSVERBUM})\b)[^.;]){{0,200}}?)(?:\b(?:for|ved|af)|(?<=forelagt)|(?<=forelægges))\s+"
                         r"(?=(?:(?:de|den|en)\s+)?(?:almindelige\s+|særlige\s+|københavns\s+|østre\s+|vestre\s+)?(?:\w+-\s+og\s+)?\w*(?:domstol|ret(?:ten|terne)?\b))", re.IGNORECASE)
RET = {"retten": "retten", "den ret": "retten", "byretten": "dom-byretterne", "byret": "dom-byretterne", "københavns byret": "dom-byretterne", "landsretten": "dom-landsretterne",
       "landsret": "dom-landsretterne", "østre landsret": "dom-landsretterne", "vestre landsret": "dom-landsretterne", "almindelige domstole": "dom-domstolene",
       "familieretten": "dom-byretterne", "familieret": "dom-byretterne"}
KRAEVER = re.compile(r"\b(?:forlange|kræve|begære)s?\b(?:,\s+at\b[^,]*|[^;]{0,160})$", re.IGNORECASE)
BISAETNING = re.compile(r"\s*(?:hvis|såfremt|når|uanset\s+(?:om|at)|indtil|medmindre)\b(?!.*,\s+(?:kan|skal)\b)", re.IGNORECASE)
BEMYNDIGELSE = re.compile(r"\bfastsætte[rs]?\b[^.;]*\b(?:regler|bestemmelser)\b|\b(?:regler|bestemmelser)\s+om\b", re.IGNORECASE)
BETINGET = re.compile(r"\b(?:hvis|såfremt|når|(?:inden|før)(?!\s+(?:\d|for\b|en\b|et\b|to\b|tre\b|fire\b|fem\b|seks\b|otte\b))|medmindre|indtil|hvorvidt|uanset om)\b|\b(?:der|som|hvor|(?<!efter )at)\b(?![^,]*\b(?:kan|skal)\b)", re.IGNORECASE)
GRAENSE = re.compile(r"\b(?:ikke|først|tidligst|kun|på ny|fornyet)\b", re.IGNORECASE)
RETSMIDDEL = re.compile(r"\b(?:kære|anke(?!styrelse|nævn))", re.IGNORECASE)
RETSAFGJORT = re.compile(r"\bdom(?:me|men|mens)?\b|(?<!skatte)rette(?:n|r)s\s+(?:afgørelse|beslutning|kendelse)", re.IGNORECASE)
PRIVAT = re.compile(r"\b(?:skønsm[aæ]nd|revisor)(?:en|er|erne|ene)?s\s+(?:afgørelse|vurdering)", re.IGNORECASE)
KLAGER_OVER = re.compile(r"\bklager?\s+over\b.*?(?=\b(?:kan|skal)\b|$)", re.IGNORECASE)
RETSSAG = re.compile(r"\bsagen\b", re.IGNORECASE)
TIL_AFGOERELSE = re.compile(r"\btil\s+afgørelse\b", re.IGNORECASE)
AFGJORT = re.compile(r"\b(?:afgørelse|beslutning|påbud|forbud|afslag|afslå|pålæg|tilbagekaldelse|inddragelse|fratagelse|frihedsberøvelse|kendelse|lovlighed|indgreb)", re.IGNORECASE)
HEROM = re.compile(r"\bspørgsmålet\s+herom\b", re.IGNORECASE)
FRIST = re.compile(r"\b(?:senest|inden)\b[^.;]{0,80}?\b(?:dage|uger?|måned(?:er)?|år|døgn|søgnedage)\b", re.IGNORECASE)
SENERE_END = re.compile(r"[^.;,]{0,40}?,?\s+senere\s+end\s+[^.;,]{0,40}?\b(?:dage|uger?|måned(?:er)?|år)\b", re.IGNORECASE)
AF = re.compile(r"[^.;,]{0,40}?\s+af\s+")
TILBAGE = {"styrelsens": "sty-", "nævnets": "naevn-", "tilsynets": "tilsyn-"}
AFGOERELSE = {"afgørelse", "afgørelsen", "afgørelser", "afgørelserne"}
OVERGANG = re.compile(r"\bfærdigbehandles\b", re.IGNORECASE)
TIL_BRUG = re.compile(r"\btil brug for\s+(?:[^\s,;]+\s+){0,5}[^\s,;]+$", re.IGNORECASE)
OMTALT = re.compile(r"\b(?:til brug for|(?:nødvendig|relevant)[et]? for|finder anvendelse på|gebyr til\b[^;]*?\bfor)\s+(?:[^\s,;]+\s+){0,5}[^\s,;]+$", re.IGNORECASE)
SOM_FOERER = re.compile(r"\bsom\s+(?:[A-ZÆØÅ]|kommunalbestyrelse|kommunen|regionsråd|politi)[^,.;:]{0,90}$")
HVOR_ER = re.compile(r"\bhvor\s+(?:[A-ZÆØÅ]|kommunalbestyrelse|kommunen|regionsråd|politi)[^,.;:]{0,90}$")
PRIVATKLAGE = re.compile(r"\bklager?\s+(?:til\b[^.;]*?\s)?over,?\s+(?:1\)\s+)?(?:(?:at\s+)?(?:(?:de|en|et|kollektive|praktiserende)\s+)*(?:\w*virksomheder|\w*selskaber|personer|advokat|landinspektør|revisor)\b"
                         r"|manglende\s+adgang\s+til\s+(?!aktindsigt)|at\s+forhandlinger\b|priser\s+og\s+betingelser\b|afslag\s+på\s+an(?:modning|søgning)(?:er)?\s+om\s+adgang\b(?!\s+til\s+(?:akt|dokument|oplysning))"
                         r"|virksomhedens\s+afgørelser\b)|(?:virksomheder|selskaber)s\s+(?:efterlevelse|overholdelse)\s+af\b|\baftale\s+mellem\s+en\s+forbruger\s+og\s+en\s+erhvervsdrivende", re.IGNORECASE)
PRIVATNAEVN = {"naevn-tvistighedsnaevnet", "naevn-ankenaevnet-paa-energiomraadet", "naevn-ligebehandlingsnaevnet", "naevn-advokatnaevnet", "naevn-landinspektoernaevnet", "naevn-revisornaevnet",
               "naevn-disciplinaernaevnet-ejendomsmaeglere"}
FORBEHOLD = re.compile(r"\b(?:undtagen|undtaget|bortset fra|med undtagelse af)\b", re.IGNORECASE)
DOEMT = re.compile(r"\s+med,?\s+(?:at\s+)?(?:den\s+(?:betinget\s+)?(?:dømte|prøveløsladte|indsatte)s?|dømtes|personer,\s+(?:som|der)\s+i\s+henhold\s+til\s+dom(?:men)?)\b", re.IGNORECASE)
PLIGT = re.compile(r"^([^,]*?)\s+har\s+pligt\s+til\s+at\s*$")
NYT_LED = r"(?:(?!,\s+og\s+(?!om\b|regler\b)).)*?"
REGLER_OM_AT = re.compile(rf"\bfastsætte[rs]?\b{NYT_LED}\b(?:regler|bestemmelser)\b{NYT_LED}\b(?:om|herunder),?\s+(?:at|hvorvidt)\b", re.IGNORECASE)
KAN_BESTEMME = re.compile(r"\bkan\s+(?:\w+\s+){0,2}?bestemme,?\s+at\b(?:(?!;|,\s+(?:(?:kan|skal|men|idet)\b|og\s+(?!at\b))).)*$", re.IGNORECASE)
REGLER_OM_ADGANG = re.compile(rf"\bfastsætte[rs]?\b{NYT_LED}\b(?:regler|bestemmelser)\b(?:(?!;|,\s+(?:(?:men|idet)\b|og\s+(?!om\b|regler\b|\w+s\s+adgang\b))).)*?\badgang(?:en)?\s+til\s+at\s*$", re.IGNORECASE)
BEMYNDIGET = re.compile("|".join(r.pattern for r in (REGLER_OM_AT, KAN_BESTEMME, REGLER_OM_ADGANG)), re.IGNORECASE)


FORLED = {"den", "det", "de", "en", "et", "anden", "andre", "vedkommende", "pågældende", "kompetente", "relevante", "overordnede"}


def frase(tekst: str, bagfra: bool = False) -> str:
    """Det navn, der står forrest (eller bagerst) i tekst, normaliseret: ord med stort begyndelsesbogstav, ord efter bindestreg, "og" og "for" mellem dem,
    og ordet efter et forled som "den" eller "kompetente". Til fortegnelsen over de navne, læseren ikke kender."""
    w = re.findall(r"[\w/]+-?|[^\w\s]", re.sub(r"-\s*,", "-", tekst[-200:] if bagfra else tekst[:200]))[::-1 if bagfra else 1]
    w = w[:next((i for i, x in enumerate(w) if not re.match(r"\w", x)), len(w))]
    ud = w[:1]
    for x in w[1:]:
        a = x if bagfra else ud[-1]
        if not (x[:1].isupper() or a.endswith("-") or x in ("og", "for") or (not bagfra and a.lower() in FORLED)
                or (not bagfra and ud[-1] == "og" and len(ud) > 1 and ud[-2].endswith("-"))):
            break
        ud.append(x)
    while ud and ud[-1] in ("og", "for"):
        ud.pop()
    return P.norm(" ".join(ud[::-1] if bagfra else ud))


def laeser(reg: dict):
    """(klager, tilsyn, ukendte): tre funktioner, der læser én sætning mod registry'ets instansnavne (myndigheder, med ALIAS og genitiv-s).
    klager(sætning) giver [(klageinstans, afgørende myndighed eller None)] for "kan påklages til X", "kan indbringes for X", "klage til X",
    "ikke … anden administrativ myndighed end X" og "X behandler klager"; ikke for "kan ikke påklages til X", ikke for domstolene under ét, ikke når
    det er en sag, en tvist eller et (erstatnings)spørgsmål, der indbringes, ikke når det er noget andet end en klage, der går til X (ANDET_END_KLAGE: "Ansøgning om tilladelse til anke skal indgives til X",
    "ansøgningen til X", "skal kopi af notitsen sendes til X", "skal udlejeren indbringe opsigelsen for X", "oplysning om, at beregningen kan indbringes for X" og "der ved lov kan påklages til X", som er en anden lovs klagevej), ikke for en sætning, der opregner andre forskrifter, ikke i en overgangsregel ("færdigbehandles"),
    ikke i en bemyndigelse til at åbne klageadgangen (REGLER_OM_AT: "ministeren kan fastsætte regler om, at afgørelser kan påklages til X"; "afgørelser efter regler fastsat i medfør af § 5
    kan påklages til X" er en klageadgang, og det er et nyt led efter ", og" også: "ministeren fastsætter regler om gebyr, og X's afgørelser om, at gebyret ikke er betalt, kan påklages til Y"; kun ", og om" og ", og regler" fører bemyndigelsen videre;
    KAN_BESTEMME: "ministeren kan bestemme, at sådanne afgørelser kan påklages til X", også efter ", og at", men ikke når at-sætningen er sluttet med ", kan" eller ", skal" ("afgørelser om opgaver, som
    ministeren kan bestemme, at Y varetager, kan påklages til X") eller et nyt led er begyndt med ", og", ", men", ", idet" eller semikolon; REGLER_OM_ADGANG: "fastsætte(r) regler om … adgang(en) til at klage til X", hvor ", og avleres
    adgang til at" stadig er bemyndigelsen, mens ", og avleren har adgang til at klage til X" er et nyt led og en klagevej, ligesom efter ", men", ", idet" og semikolon) og ikke for det, der ankes til
    eller indbringes for en domstol (det sidste er domstolsprøvelse, ikke klage; "kan påklages til" en domstol er stadig klage). De afgørende myndigheder er instanserne i samme sætning i formen "X's afgørelser" (ikke et sammensat ord som "X's afgørelseskompetence")
    eller "truffet af X", og en instans, der står lige efter en af dem med "og" eller "eller"; én tupel pr. afgørende myndighed. tilsyn(sætning) giver instanserne i "X fører tilsyn",
    "X kan føre kontrol", "fører X tilsyn", "tilsynet føres af X", "X påser, at", "X kontrollerer", "kontrollerer X" (efter et komma
    eller uden instans foran), "X er tilsynsmyndighed", "X har pligt til at føre tilsyn" (PLIGT: kun når X står før sætningens første komma, så "Det er en betingelse, at X har pligt til at føre tilsyn" ikke er med) og "X's kontrol (tilsyn) med" (ikke "til brug for X's tilsyn med"), hvor "styrelsens", "nævnets" og "tilsynets" er den sidste
    styrelse, det sidste nævn eller tilsyn (også en instans, hvis navn ender på "tilsynet"), sætningen har nævnt før; "påser" og "kontrollerer" kun, når verbets sætningsled
    eller den at-sætning, der følger det, taler om at overholde eller efterleve noget, eller om lovlighed; ikke "påser ikke", "er ikke tilsynsmyndighed", "fører ikke tilsyn" og "fører hverken tilsyn",
    og ikke "fører tilsyn (kontrol) med den dømte", "med, at den dømte", "den betinget dømte", "den prøveløsladte" eller "den indsatte", heller ikke i genitiv ("den dømtes overholdelse af",
    "dømtes overholdelse af") og ikke "tilsyn med personer, som (der) i henhold til dom(men)" (DOEMT): det er tilsyn med en person under straffuldbyrdelse, ikke med at regler overholdes. Kun ordene lige efter "med" læses, så "den indsatte kapital" falder også fra.
    Flertal ("de indsatte", "de indsattes forhold i institutionerne") og "tilsyn og kontrol med den dømte" er ikke med i reglen og giver stadig en kant.
    En instans, der står sidst i leddet før verbet ("X behandler klager", "X fører tilsyn"), læses ikke, når den står efter "i" eller "ved" ("Beboerklagenævnet i Københavns Kommune behandler klager"); "Direktøren for X fører tilsyn" er X.
    Med egen=True giver klager og tilsyn kun de instanser, sætningen selv lægger klagen eller tilsynet hos, og ikke dem, den omtaler: en klage, hvis genstand er en privat eller en privats adfærd, og ikke en
    myndigheds afgørelse (PRIVATKLAGE: "klager over postvirksomheder", "over, at en revisor", "over manglende adgang til", "over priser og betingelser", "over afslag på anmodning om adgang til systemet",
    men ikke "over påbud", "over afslag på hjælp" eller "over energimærkningsfirmaets honorar"; "Netvirksomheders afgørelser kan påklages til X" er en klagevej), en sætning uden en
    afgørende myndighed om et nævn, som behandler klager over private i første instans (PRIVATNAEVN: tvister mellem private, forbrugerklager og disciplinærsager; "Afgørelser truffet af kommunen kan påklages til
    Ligebehandlingsnævnet" er en klagevej), og et tilsyn, der er givet et andet sted ("de selskaber, som X fører tilsyn med", SOM_FOERER; "i sager, hvor X er tilsynsmyndighed", HVOR_ER, men ikke "Hvor X er
    tilsynsmyndighed, …" først i sætningen og ikke efter "undtagen" og lignende, FORBEHOLD; "nødvendige (relevante) for", "finder anvendelse på" og "Gebyr til … for" foran "X's tilsyn med", OMTALT). Fem af
    ordlydene er kun set i ét dokument hver og er i praksis enkeltundtagelser: "klage over virksomhedens afgørelser", "virksomheders efterlevelse af", "aftale mellem en forbruger og en erhvervsdrivende",
    "finder anvendelse på" og "Gebyr til … for". Det samme gælder FAELLESNAVNE. I en lov (lov=True) tæller et
    omtalt tilsyn med: loven er selv det sted, tilsynet er givet ("de virksomheder, som X fører tilsyn med efter denne lov"), mens en bekendtgørelse kan omtale et tilsyn efter andre regler. En kant kræver én
    sætning, der står prøven; de øvrige sætninger om samme instans tæller stadig med i kantens bestemmelser.
    ukendte(sætning) giver navnet (frase) de steder, hvor klager eller tilsyn venter en instans, men ikke finder én i registry'et.
    proevelse(sætning) giver [(domstol, afgørende myndighed eller None)], hvor sætningen giver en særlig vej til en domstol for en afgørelse (DOMSTOLSLED: indbringes for,
    forlanges indbragt for, prøvet af eller ved, forelægges, forelægge for): "kan (af X) indbringes for boligretten", "kan forlanges (kræves, begæres) indbragt for domstolene", "skal på begæring
    indbringes for domstolene af anklagemyndigheden", "indbringes efter anmodning for retten", "kan kræve, at beslutningen forelægges retten". Domstolen er en domstolsnode, en af formerne
    i RET (familieretten er byretten, jf. registry'ets kant fra byretterne til Familieretshuset) eller "retten": den, der kalder, sætter "retten" til den ene bestemte domstol, dokumentets
    øvrige veje og procesregler nævner, og ellers til domstolene under ét (retsveje). Domstolene under ét og "retten" er kun med, når sætningen har et krav ("forlanges indbragt"), en pligt
    (skal, eller nutid uden "kan") eller en frist (FRIST, eller SENERE_END lige efter domstolen: "kan ikke indbringes for domstolene senere end 3 måneder efter", hvor "ikke" hører til fristen
    og ikke er en grænse); "kan indbringes for domstolene" alene er den almindelige adgang efter grundlovens § 63. Ikke med: sætninger uden et ord for en afgørelse
    (AFGJORT, herunder en myndigheds indgreb; "spørgsmålet herom" tæller kun sammen med et krav, HEROM: "Spørgsmålet herom kan forlanges indbragt for domstolene";
    "sager kan indbringes for Arbejdsretten"), grænser (GRAENSE: ikke, først, tidligst, kun, på ny), betingelses- og relativsætninger (BETINGET, BISAETNING: "hvis afgørelsen indbringes",
    "inden sagen indbringes", "fristen for at indbringe", "Indbringes afgørelsen …,"), bemyndigelser til at fastsætte regler (BEMYNDIGELSE) og vejen fra én domstol til en anden (RETSMIDDEL: anke og
    kære; RETSAFGJORT: en dom eller rettens afgørelse; PRIVAT: skønsmænds og revisorers afgørelse i en tvist mellem private) og "til afgørelse" som eneste ord for en afgørelse
    (retten afgør sagen i første instans). Læsningen begynder ved det sidste verbum før domstolen ("kan ikke indbringes for anden administrativ myndighed, men kan forlanges indbragt
    for domstolene" er en vej). Den afgørende myndighed læses som i klager, uden det, der
    står efter "klager over" ("Ankestyrelsens afgørelse i sager om klager over afgørelser truffet af X": kun Ankestyrelsen). led="sag" giver i stedet tillæggene: de sætninger, hvor det er
    sagen, der indbringes eller forelægges ("Sagen indbringes for retten af styrelsen", "skal politiet senest inden 24 timer forelægge sagen for retten"; ikke "til afgørelse", hvor retten
    afgør sagen i første instans), dem, hvor en instans i registry'et har pligt til at indbringe sagerne ("Sager omfattet af dette kapitel indbringes for Københavns Byret af justitsministeren";
    ikke "kan indbringes", og ikke uden instansen efter "af"), og dem, hvor en afgørelse kan indbringes for "retten"
    uden krav, pligt eller frist. De tæller kun sammen med en vej fra samme dokument til samme domstol."""
    navne = instansnavne(reg)
    laengde = max(len(k.split()) for k in navne)
    retter = {**{k: v for k, v in navne.items() if v.startswith("dom-")}, **{k: v for k, v in RET.items() if v in {"retten"} | {n["id"] for n in reg["nodes"]}}}

    def ved(w: list[str], i: int) -> tuple[str | None, int, bool]:
        for n in range(min(laengde, len(w) - i), 0, -1):
            k = " ".join(w[i:i + n])
            if k in navne or k.removesuffix("s") in navne:
                return navne.get(k) or navne[k.removesuffix("s")], n, k not in navne
        return None, 0, False

    def sidst(tekst: str) -> str | None:
        w = P.norm(tekst).split()
        if w and w[-1] in TILBAGE:
            ud, i = None, 0
            while i < len(w) - 1:
                node, n, _ = ved(w, i)
                ud = node if node and (node.startswith(TILBAGE[w[-1]]) or w[-1] == "tilsynets" and w[i + n - 1].removesuffix("s").endswith("tilsynet")) else ud
                i += n or 1
            return ud
        i = next((i for i in range(max(0, len(w) - laengde), len(w)) if ved(w, i)[1] == len(w) - i), None)
        return None if i is None or not ved(w, i)[2] and w[max(0, i - 1):i] in (["i"], ["ved"]) else ved(w, i)[0]

    def foerst(tekst: str) -> str | None:
        return ved(P.norm(tekst[:200]).split(), 0)[0]

    def navn(tekst: str, bagfra: bool) -> str | None:
        return sidst(tekst) if bagfra else foerst(tekst)

    def afgoerer(saetning: str, til: str) -> list[str]:
        w, ud, i, slut = P.norm(saetning).split(), [], 0, -1
        while i < len(w):
            node, n, genitiv = ved(w, i)
            if node and node != til and ((genitiv and any(x in AFGOERELSE for x in w[i + n:i + n + 4])) or (ud and w[slut:i] in (["og"], ["eller"], ["og", "af"], ["eller", "af"]))
                                         or w[max(0, i - 2):i] in (["truffet", "af"], ["afgørelser", "af"], ["afgørelse", "af"], ["meddelt", "af"])):
                ud.append(node)
                slut = i + n
            i += n or 1
        return list(dict.fromkeys(ud))

    def steder(saetning: str, egen: bool = False) -> tuple[list[tuple[str, bool]], list[tuple[str, bool]]]:
        ophaever = re.match(r"(?:Bekendtgørelse|Lov|Lovbekendtgørelse) nr\.", saetning)
        klage = [] if ophaever or OVERGANG.search(saetning) or egen and PRIVATKLAGE.search(saetning) else [
            *((saetning[m.end():], False) for m in KLAGE.finditer(saetning)
              if (m["end"] or not (re.search(r"\bikke\b[^,]{0,40}$", saetning[:m.start()]) or re.search(r"\bikke\b", m["m"] or "") or SAG.search(saetning[:m.end()])))
              and not (m[0][:4].lower() in ("anke", "indb") and (foerst(saetning[m.end():]) or "").startswith("dom-")) and not BEMYNDIGET.search(saetning[:m.start()]) and not ANDET_END_KLAGE.search(saetning[:m.end()])),
            *((saetning[:m.start()], True) for m in BEHANDLER.finditer(saetning) if not BEMYNDIGET.search(saetning[:m.start()]))]
        tils = [(m["m"], False) if len(m["m"].split()) > 2 or foerst(m["m"]) else (PLIGT.sub(r"\1", saetning[:m.start()]), True) for m in TILSYN.finditer(saetning)
                if not DOEMT.match(saetning, m.end()) and not (egen and SOM_FOERER.search(saetning[:m.start()]) and not FORBEHOLD.search(saetning[:m.start()]) and re.match(r"\s+med\b", saetning[m.end():]))]
        paa = [(saetning[m.end():], False) if m[0].lower().endswith(("påse", "påser", "kontrollere", "kontrollerer")) and (saetning[:m.start()].rstrip().endswith(",")
               or not sidst(saetning[:m.start()]) and foerst(saetning[m.end():])) else (saetning[:m.start()], True) for m in KONTROL.finditer(saetning)
               if not (ophaever or re.fullmatch(r"\s+(?:tilsyn|kontrol)\s+med", m[0], re.IGNORECASE) and (OMTALT if egen else TIL_BRUG).search(saetning[:m.start()])
                       or egen and "tilsynsmyndighed" in m[0].lower() and HVOR_ER.search(saetning[:m.start()]) and not FORBEHOLD.search(saetning[:m.start()]))]
        return klage, tils + [(saetning[m.end():], False) for m in TILSYN_AF.finditer(saetning)] + paa

    def klager(saetning: str, egen: bool = False) -> list[tuple[str, str | None]]:
        til = [navn(*x) for x in steder(saetning, egen)[0]]
        return [(t, a) for t in dict.fromkeys(til) if t and t != "dom-domstolene" for a in afgoerer(saetning, t) or ([] if egen and t in PRIVATNAEVN else [None])]

    def tilsyn(saetning: str, egen: bool = False, lov: bool = False) -> list[str]:
        return [x for x in dict.fromkeys(navn(*x) for x in steder(saetning, egen and not lov)[1]) if x]

    def ukendte(saetning: str) -> list[str]:
        return [f for f in dict.fromkeys(frase(*x) for led in steder(saetning) for x in led if not navn(*x)) if f]

    def ret(tekst: str) -> str | None:
        w = P.norm(tekst[:80]).split()
        til = next((retter[k] for a in range(1 + (w[:1] in (["de"], ["den"], ["en"]))) for n in (3, 2, 1) if (k := " ".join(w[a:a + n])) in retter), None)
        return None if til == "retten" and w[1:3] == ["til", "at"] else til

    def proevelse(saetning: str, led: str = "afgoerelse") -> list[tuple[str, str | None]]:
        ud = []
        for m in DOMSTOLSLED.finditer(saetning):
            til, foer, hertil, v = ret(saetning[m.end():]), saetning[:m.start()], saetning[:m.end()], m["v"].lower()
            if not til:
                continue
            sidst, modal = foer.rsplit(",", 1)[-1], list(re.finditer(r"\b(?:kan|skal|kunne)\b", foer, re.IGNORECASE))
            krav = bool(re.search(r"\bkan\b", foer, re.IGNORECASE) and KRAEVER.search(foer))
            maade = krav or v not in ("indbragt", "prøvet", "forelagt") and bool(foer.strip()) and not BETINGET.search(sidst) and sidst.strip() not in ("eller", "og") and (
                bool(modal) or v in ("indbringes", "indbringer", "forelægges", "forelægger"))
            pligt = not krav and (not modal or modal[-1][0].lower() == "skal")
            efter = foer[modal[-1].start():].split(",")[0] if modal else ""
            senere, af = bool(SENERE_END.match(saetning, m.end())), AF.match(saetning, m.end())
            saerlig = til not in UBESTEMT or krav or pligt or bool(FRIST.search(saetning)) or senere
            afgjort = AFGJORT.search(TIL_AFGOERELSE.sub("", hertil)) or krav and HEROM.search(foer)
            sager = pligt and re.match(r"Sager\b", foer) and af and not (foerst(saetning[af.end():]) or "dom-").startswith("dom-")
            emne = afgjort and saerlig if led == "afgoerelse" else (RETSSAG.search(hertil) or sager) and saerlig and not TIL_AFGOERELSE.search(saetning) or til == "retten" and afgjort
            graense = f"{efter} {sidst} {m['m']}"
            if (maade and emne and not RETSMIDDEL.search(saetning) and not RETSAFGJORT.search(hertil) and not PRIVAT.search(saetning)
                    and not BISAETNING.match(foer) and not BEMYNDIGELSE.search(hertil) and not GRAENSE.search(re.sub(r"\bikke\b", "", graense) if senere else graense)):
                ud += [(til, a) for a in [x for x in afgoerer(KLAGER_OVER.sub("", saetning), til) if not x.startswith("dom-")] or [None]]
        return list(dict.fromkeys(ud))

    return klager, tilsyn, ukendte, proevelse


EUNAEVNT = re.compile("|".join(r.pattern for r in (X.R_DIR, X.R_REG_OLD, X.R_REG_NEW, X.R_DEC)), re.IGNORECASE)
SLUT = re.compile(r"notificeret|(?:medtaget|henvist til) visse|Ifølge artikel")
KAEDE = re.compile(r"ændret ved|senest ved|og ved\b")
TITEL = re.compile(r"ændring af|ophævelse af|i henhold til|\b(?:for|om) gennemførelse af")


def gennemfoerer(noter: list[str]) -> list[str]:
    """EU-retsakter (katalog-id), som en fodnote siger, at dokumentet gennemfører. Læst fra "gennemfører" til notens slutning eller til
    informationsproceduren ("notificeret") og gengivne forordninger ("medtaget" eller "henvist til visse bestemmelser"). En retsakt efter "som ændret ved" eller
    "senest ved" er en ændringsretsakt og er ikke med, og det er de følgende heller ikke, før teksten igen siger "dele af" eller "gennemfører" (også når ændringsretsakten ikke selv genkendes: "forordning 2019/1381/EU"),
    eller der efter en henvisning til EU-Tidende kommer en retsakt, hvis egen titel ikke begynder med "om ændring af".
    Retsakter i en anden retsakts titel (efter "om ændring af", "om ophævelse af", "i henhold til" eller "om (for) gennemførelse af" og frem til henvisningen til EU-Tidende
    eller en slutparentes) er heller ikke med. "beslutning (afgørelse) nr. 2009/965/EF" læses som "beslutning 2009/965/EF", når tallet efter "nr." er et årstal (19xx eller 20xx) og tallet efter
    skråstregen ikke er det (BESLUTNING_NR); ellers står nummeret først efter "nr." ("afgørelse nr. 1673/2006/EF"), og retsakten læses ikke. Et nummer fra 1900 til 2099 foran et tocifret år læses derfor forkert (ingen kendt forekomst)."""
    ud = []
    for note in (BESLUTNING_NR.sub(r"\1 ", x) for x in noter):
        for start in (m.end() for m in X.R_GF.finditer(note)):
            slut = SLUT.search(note, start)
            led, pos, kaede, titel = note[start:slut.start() if slut else len(note)], 0, False, False
            for m in EUNAEVNT.finditer(led):
                mellem, pos = led[pos:m.start()], m.end()
                aendrer = re.match(r"[^,;]{0,60}?\bom ændring af", led[m.end():])
                efter = re.split(r"(?i)tidende", mellem)
                hale = re.split(r"dele af|gennemfører", mellem)[-1]
                kaede = bool(KAEDE.search(hale)) or (kaede and hale == mellem and (len(efter) == 1 or bool(aendrer)))
                titel = bool(TITEL.search(efter[-1])) or (titel and len(efter) == 1 and ")" not in mellem)
                if not kaede and not titel:
                    ud += [K.eu_id(k)[0] for k in X.eu_refs(m[0])]
    return list(dict.fromkeys(ud))


def fodnotekanter(t: dict, ny: tuple | None) -> tuple[dict, list[str]]:
    """({EU-retsakt: ændringsforskrift eller None}, udeladte retsakter) for ét dokument: de retsakter, dets fodnoter siger, det gennemfører (t: tekstindeksets række; ny: (ændringsforskrift,
    nye titelfodnoter) fra affattet, eller None). Har en ændringsforskrift affattet eller ophævet titelfodnoten, læses de nye titelfodnoter i stedet for dokumentets egne (de første n_titelnoter),
    og en fodnote længere nede med samme ordlyd som en af de erstattede læses heller ikke: en lovbekendtgørelse gengiver den ændringslov, der satte fodnoten ind, med dens egen titelfodnote.
    Retsakterne fra den nye fodnote har ændringsforskriften som værdi. Et par i FORKERT_FODNOTE (dokument, retsakt) er udeladt: fodnotens ordlyd i kilden er forvansket, eller to blinde dommere har fundet kanten forkert, og ingen smal regel retter læsningen
    (en anden ændringsretsakt efter "som ændret ved A og", en retsakt i en anden retsakts titel uden for TITEL)."""
    ved, titel = ny or (None, [])
    n, uden = t.get("n_titelnoter", 0) if ved else 0, lambda x: re.sub(r"^\d+\)\s*", "", x)
    gamle = {uden(x) for x in t.get("noter", [])[:n]}
    alle = {**dict.fromkeys(gennemfoerer([x for x in t.get("noter", [])[n:] if uden(x) not in gamle])), **dict.fromkeys(gennemfoerer(titel), ved)}
    return {e: a for e, a in alle.items() if (t["id"], e) not in FORKERT_FODNOTE}, [e for e in alle if (t["id"], e) in FORKERT_FODNOTE]


def euindeks(kanter: list[dict], ids: dict) -> None:
    """Ajourfører katalog/eu_index.jsonl: antal implementerer_EU-kanter pr. retsakt, og en post for hver retsakt, kun en fodnote nævner
    (fra: fodnote; n_dok og n_gaeldende tæller dér de dokumenter, hvis fodnote nævner den)."""
    fra = collections.defaultdict(set)
    for e in kanter:
        if e["type"] == "implementerer_EU":
            fra[e["to"]].add(e["from"])
    celex = lambda c: {"celex": c, "kilder": [K.CELEX_HELP], "sikkerhed": "sandsynlig", "kilde_note": K.CELEX_NOTE}
    eu = {r["id"]: {**r, "identifikatorer": celex(r["identifikatorer"]["celex"])} for r in map(json.loads, (KAT / "eu_index.jsonl").open(encoding="utf-8")) if r.get("fra") != FODNOTE}
    for eid in sorted(set(fra) - set(eu)):
        t, aar, nr = eid.split("-")[1:]
        eu[eid] = {"id": eid, "type": {"dir": "eu-direktiv", "reg": "eu-forordning", "dec": "eu-afgørelse"}[t],
                   "identifikatorer": celex(K.eu_id(f"{t}:{aar}/{nr}")[1]),
                   "registry_id": None, "n_dok": len(fra[eid]), "n_gaeldende": sum(ids[i]["status"]["vaerdi"] == "gældende" for i in fra[eid]), "fra": FODNOTE}
    (KAT / "eu_index.jsonl").write_text("".join(linje({**r, "n_implementerer": len(fra.get(r["id"], ()))}) for r in eu.values()), encoding="utf-8")


def anden_instans(titel: str, node: str, instanser: dict) -> bool:
    """Nævner titlen en anden instans end node som den, der har truffet afgørelsen ("Ligebehandlingsnævnets afgørelse om ...")? Så er Retsinformations felt om den administrerende myndighed ikke
    udstederen. Et ministerium tæller ikke: det kan være sekretariat for nævnet. En titel som "Finanstilsynets afgørelse i henhold til ..." nævner den afgørelse, sagen handler om."""
    m = re.match(r"(.{3,120}?)s (?:afgørelse|kendelse|udtalelse) (?:om|i sag)\b", titel, re.IGNORECASE)
    navngivet = instanser.get(P.norm(m[1]), (node,))[0] if m else node
    return navngivet != node and not any(x.startswith("min-") for x in (navngivet, node))


def ressortkant(d: dict) -> dict | None:
    """ressortansvar fra dokumentets ministerium (klassificer). Metoden er Retsinformations eksport, når ministeriet er læst i dens felt, og ellers den, ministeriet er fundet med (UDEN_FELT).
    Et ministerium fundet på anden vis (fx fra registeret) giver ingen kant her: den ville stå som oplyst af Retsinformation."""
    m = d["ministerium"]
    if m["metode"] not in ("retsinformation", *UDEN_FELT):
        return None
    return {"from": m["vaerdi"], "type": "ressortansvar", "to": d["id"], "beskrivelse": f"Nuværende ressort, {UDEN_FELT[m['metode']]}" if m["metode"] in UDEN_FELT else f"Nuværende ressort ({m['metode']})",
            "kilder": d["kilder"] if m["sikkerhed"] == "verificeret" else [], "sikkerhed": m["sikkerhed"], "metode": m["metode"] if m["metode"] in UDEN_FELT else METODE}


def udstederkant(d: dict, node: str, nuvaerende: bool) -> dict:
    """udsteder fra den instans, Retsinformation fører som administrerende myndighed for en afgørelse eller udtalelse; sandsynlig, når navnet er et
    tidligere navn. Feltet føres ajour: en ældre afgørelse kan stå under den myndighed, der har overtaget området."""
    return {"from": node, "type": "udsteder", "to": d["id"], "kilder": d["kilder"], "sikkerhed": "verificeret" if nuvaerende else "sandsynlig", "metode": METODE,
            "beskrivelse": "administrerende myndighed for afgørelsen eller udtalelsen ifølge Retsinformation" + ("" if nuvaerende else " (under et tidligere navn)")}


def forkort(s: str) -> str:
    """Sætningen, skåret ved et mellemrum og med " …", når den er over 400 tegn."""
    return s if len(s) <= 400 else s[:399].rsplit(" ", 1)[0] + " …"


def bestemmelseskant(d: dict, node: str, type_: str, udsagn: dict, senere: list[str]) -> dict:
    """Klageinstans-, tilsyns- eller domstolsprøvelseskanten fra node til dokumentet d, læst i dets egne bestemmelser (udsagn: her er (bestemmelse, sætning)-parrene,
    afgoerelse_af de myndigheder, hvis afgørelser klagen gælder, omdoebt_ved de ændringsforskrifter, hvis gennemgående navneskift har flyttet kanten eller en afgørende myndighed til en anden
    instans end den, sætningen nævner (omdoeb); senere: senere_aendret). Er d ikke gældende efter katalogets status (pr. statusdatoen),
    får kanten dokumentstatus med dokumentets status, så den kan frasorteres uden opslag i dokumentet."""
    return {"from": node, "type": type_, "to": d["id"], "beskrivelse": forkort(udsagn["her"][0][1]), "kilder": d["kilder"][:1], "sikkerhed": "sandsynlig",
            "metode": BESTEMMELSE, "to_bestemmelse": list(dict.fromkeys(par for par, _ in udsagn["her"])),
            **({"afgoerelse_af": list(dict.fromkeys(udsagn["afgoerelse_af"]))} if udsagn["afgoerelse_af"] else {}), **({"senere_aendret_ved": senere} if senere else {}),
            **({"omdoebt_ved": list(dict.fromkeys(o))} if (o := udsagn.get("omdoebt_ved")) else {}),
            **({"dokumentstatus": d["status"]["vaerdi"]} if d["status"]["vaerdi"] != "gældende" else {})}


def foej(led: dict, skift: list, navne: dict, type_: str, til: str, fra: str | None, par: str, saetning: str, egen: bool = True) -> None:
    """Lægger ét læst udsagn (sætningen i par: instansen til, den afgørende myndighed fra) i led under den instans, til er blevet til efter navneskiftene i skift (omdoeb), til bestemmelseskant.
    egen: giver sætningen selv klagevejen eller tilsynet (laeser)? Et led uden en eneste egen sætning bliver ikke til en kant (klage_og_tilsyn)."""
    (til, v), (fra, w) = omdoeb(til, par, saetning, skift, navne), omdoeb(fra, par, saetning, skift, navne)
    led[til, type_]["afgoerelse_af"] += [fra] if fra else []
    led[til, type_]["her"].append((par, saetning))
    led[til, type_]["egen"].append(egen)
    led[til, type_]["omdoebt_ved"] += v + w


def klage_og_tilsyn(saetninger: list, lov: bool, klager, tilsyn, skift: list, navne: dict) -> dict:
    """Klage- og tilsynsleddene (foej) i et dokuments sætninger [(paragraf, sætning)]; lov: er dokumentet en lov (laeser)? Kun de led, hvor mindst én sætning selv giver klagevejen eller tilsynet."""
    led = collections.defaultdict(lambda: collections.defaultdict(list))
    for par, saetning in saetninger:
        for til, fra in klager(saetning):
            foej(led, skift, navne, "klageinstans", til, fra, par, saetning, (til, fra) in klager(saetning, egen=True))
        for myndighed in tilsyn(saetning):
            foej(led, skift, navne, "tilsyn", myndighed, None, par, saetning, myndighed in tilsyn(saetning, egen=True, lov=lov))
    for noegle in [k for k, udsagn in led.items() if not any(udsagn["egen"])]:
        del led[noegle]
    return led


def ret_foraeldede(kanter: list[dict], liste: list[dict], ids: dict, noder: set, tekst) -> list[dict]:
    """Kanterne efter listen over forældede kanter (FORAELDEDE; liste: dens rækker): en klageinstans-, tilsyns- eller domstolsprøvelseskant fra dokumentets egne bestemmelser, som en senere
    ændringsforskrift (aendret_ved) har gjort forkert, fjernes, og dokumentet får den i feltet foraeldede_kanter (from, type, aendret_ved og ny_instans, når rollen nu ligger hos en anden instans).
    Har rækken en ny sætning, skal den stå ordret i en af ændringsforskrifterne (tekst(a): ændringsforskriftens tekst, når den er hentet og trådt i kraft, ellers None), og den nye instans får kanten
    med sætningen som beskrivelse, ændringsforskriften som kilde og feltet affattet_ved, medmindre den har kanten i forvejen. Uden ny sætning lægges ingen kant ind. En række stopper kørslen, når dens
    kant ikke findes, en ændringsforskrift ikke står i kantens senere_aendret_ved, den nye instans ikke er en node, eller sætningen ikke kan findes: rækken er da selv forældet."""
    for r in liste:
        (fra, type_, til), ved, ny = r["kant"].split("|"), r["aendret_ved"].split(","), r["ny_node"]
        gammel = next((e for e in kanter if (e["from"], e["type"], e["to"], e.get("metode")) == (fra, type_, til, BESTEMMELSE)), None)
        kilde = next((a for a in ved if r["ny_saetning"] and r["ny_saetning"] in (tekst(a) or "")), None)
        fejl = ("kanten findes ikke i kataloget" if not gammel else "en ændringsforskrift står ikke i kantens senere_aendret_ved" if not set(ved) <= set(gammel.get("senere_aendret_ved", []))
                else "den nye instans er ikke en node" if (ny or r["ny_saetning"]) and ny not in noder
                else "den nye sætning står ikke i en hentet ændringsforskrift, der er trådt i kraft" if r["ny_saetning"] and not kilde else None)
        if fejl:
            raise SystemExit(f"{FORAELDEDE.name}: {r['kant']}: {fejl}; ret eller fjern rækken")
        kanter = [e for e in kanter if e is not gammel]
        ids[til].setdefault("foraeldede_kanter", []).append({"from": fra, "type": type_, "aendret_ved": ved, **({"ny_instans": ny} if ny else {})})
        if kilde and not any((e["from"], e["type"], e["to"]) == (ny, type_, til) for e in kanter):
            kanter.append({**{k: v for k, v in gammel.items() if k not in ("afgoerelse_af", "omdoebt_ved")}, "from": ny, "beskrivelse": r["ny_saetning"], "kilder": ids[kilde]["kilder"][:1],
                           "to_bestemmelse": [r["ny_bestemmelse"]], "affattet_ved": kilde})
    return kanter


def tidslinjer(statusser: tuple = ("ok",)) -> list[dict]:
    """Rækkerne i den hentede tidslinjefil med en af statusserne; tom, når filen ikke findes."""
    return [r for r in map(json.loads, TL.open(encoding="utf-8")) if r["status"] in statusser] if TL.exists() else []


def lovversioner(tl: list[dict]) -> list[str]:
    """Katalog-id'er for lovens egne versioner i en tidslinje: hovedloven og lovbekendtgørelserne. Ændringslove og andre hovedlove, der har
    ændret loven, står også i tidslinjen, men er ikke versioner af den."""
    return [nid(e["href"]) for e in tl if (e.get("documentTypeId") == 30 or e.get("isMainLaw")) and "/eli/" in (e.get("href") or "")]


def retter_direkte(maal: str, xml: str, ids: dict) -> bool:
    """Har forskriftens egen tekst (saetninger) en sætning, der nævner maal med nummer og dato (også med en forkert dag, eller en anden version af samme lov: samme_forskrift) og retter i det uden linjen
    "I ... foretages følgende ændring(er):" (RETTELSE: "I lov nr. X ... ændres § 3 således:", "§ 3 i bekendtgørelse nr. X ... affattes således:") eller ophæver en del af det ("§ 1, stk. 1, i lov om taxikørsel m.v.,
    jf. lovbekendtgørelse nr. 107 af 30. januar 2013, ophæves den 1. marts 2018" i lov nr. 1538 af 19. december 2017, der ophæver resten senere)? En sætning, der begynder med "I lov nr. X ..." eller et sted i maal (STEDET:
    "I § 3 i lov nr. X ... bliver stk. 3 til stk. 2"), er en rettelse uanset verbet, medmindre den kun siger, at stedet gælder, eller hvad det fastsætter (GAELDER). Læst bredt, så en rettelse hellere læses for meget end overses. Ikke en
    rettelse: et citat, et nummer fra "som ændret ved" (egne_henvisninger), en ledsætning ("der ændres ved § 5", "indtil de erstattes af nye regler") og regler udstedt i medfør af maal (HJEMMEL_I)."""
    aar, nr = maal.split("-")[-2:]
    for s in (LEDSAETNING.sub("", CITAT.sub("»«", s)) for enhed in saetninger(xml) for s in enhed):
        for foer, m in egne_henvisninger(s, NUMMER):
            dag = henvist_dag(m)
            naevnt = ([aar, nr] == [dag[:4], m[1]] if m[1] else ids[maal]["datoer"].get("udstedt") == dag) or (b := ids.get(f"lta-{dag[:4]}-{m[1]}")) and samme_forskrift(b, ids[maal])
            delvis_ = re.search(r"\bophæve[sr]\b", s) and (EN_DEL.search(re.split(r"\bophæve[sr]\b|[:;]", s[:m.start()])[-1]) or DELVIS_EFTER.search(s, m.end()))
            stedet = STEDET.fullmatch(s[:m.start()]) and not GAELDER.search(s)
            if naevnt and (SAMME.search(s, m.end()) or not HJEMMEL_I.search(foer) and (RETTELSE.search(s) or RETTER_I.search(foer) or stedet or delvis_)):
                return True
    return False


def kun_ophaevet_af(ophaevet: dict, ids: dict, xml) -> dict:
    """{dokument: de forskrifter, der ophæver det (ophaevet: ophaevelser_i_tekst), når deres egen tekst (xml(id)) ikke viser, at de også ændrer det (bekraeftet, retter_direkte)}. Lov nr. 871 af 21. juni 2022 ophæver
    lov nr. 691 af 8. juni 2018 i § 32 og ændrer den i § 34: den er ikke med. Feltet aendrer afgør det ikke, for ÆndrerI nævner også det, en ændringsforskrift kun ophæver."""
    return {x: {o["vaerdi"] for o in ophaevelser if not bekraeftet(x, xml(o["vaerdi"]), ids) and not retter_direkte(x, xml(o["vaerdi"]), ids)} for x, ophaevelser in ophaevet.items()}


def senere_aendret(udstedt: str, tl: list[dict] | None, felt: str | None, ids: dict, ophaevere: set = frozenset()) -> list[str]:
    """Katalog-id'er for de love, der har ændret dokumentet og er underskrevet efter udstedt. Med tidslinje: ændringslovene (documentTypeId 20)
    og de andre hovedlove, der har ændret loven (10 uden isMainLaw); ikrafttrædelsesbekendtgørelser (90) og lovens egne versioner tæller ikke.
    Uden tidslinje (bekendtgørelser): eksportens felt SenereAendringer. Ingen, når udstedt mangler. ophaevere er de forskrifter, der
    kun ophæver dokumentet (kun_ophaevet_af), uanset om det holdes i kraft: de står begge steder, men ændrer det ikke."""
    if not udstedt:
        return []
    if tl is not None:
        kand = [(nid(e["href"]), "-".join(reversed(e["signatureDate"].split("/")))) for e in tl
                if (e.get("documentTypeId") == 20 or (e.get("documentTypeId") == 10 and not e.get("isMainLaw"))) and "/eli/" in (e.get("href") or "")]
    else:
        kand = [(i, ids[i]["datoer"].get("udstedt", "")) for i in henvist(felt, ids)]
    return list(dict.fromkeys(i for i, u in kand if i in ids and i not in ophaevere and u > udstedt))


NAVNEPAR = r"»([^«»]*)«(?: ændres)? til: »([^«»]*)«"
OVERALT = re.compile(rf"Overalt i (?:denne )?(?:lov|bekendtgørelse)(?:n|en)?(?P<u>,? bortset fra [^»]*?)?,? ændres (?P<par>{NAVNEPAR}(?:(?:,? og|,) {NAVNEPAR})*)")
UNDTAGET = re.compile(r",? bortset fra(?: i)?(?:,? (?:og )?(?:§ \d+(?: [a-z])?|stk\. \d+|nr\. \d+|\d+\. pkt\.|litra [a-z]))+")
INDLEDT = re.compile(r"foretages\b.*følgende ændring")
BASIS = re.compile(r"\bnr\. ?(\d+)\.? af (\d{1,2})\. ?(\w+) (\d{4})")
DELLED = r"(?:ændres )?»([^«»]*)«(?: ændres)? til: »([^«»]*)«|(?:indsættes )?efter:? »([^«»]*)«(?: indsættes)?: »([^«»]*)«|udgår »([^«»]*)«"
DELHOVED = {"praeambel": r"(?i:I indledningen|I (?:lovens|bekendtgørelsens) indledning)", "noter": r"I fodnote(?:n| (?P<nr>\d+))(?: til (?:lovens|bekendtgørelse\w*) (?:titel|overskrift)\b|(?! til\b))"}
ISAETNING = r"(?:(?:nr|stk|pkt|jf|\d)\.|[^.;»«])"
DAG = r"(?:den\.? |d\. )?(\d{1,2})\. (" + "|".join(X.MONTHS) + r") (?:i )?(\d{4})"
IKRAFT = re.compile(rf"træder (?:{ISAETNING}{{0,80}}? )??i kraft(?: {DAG}| (dagen efter bekendtgørelsen i Lovtidende))?")
VIRKNING = re.compile(rf"(?:(?<![Mm]ed )virkning|anvendelse) fra(?: og med)? {DAG}")
ELLIPSE = re.compile(rf"§§?(?:[\d ,.–-]|\b(?:nr|stk|pkt|og|litra|[a-z])\b)*? {DAG}")
AFFATTET = re.compile(r"(?P<praeambel>Indledningen(?: til bekendtgørelsen)? affatt?es)|Fodnoten(?: til (?:lovens|bekendtgørelse\w*) titel)? affattes"
                      r"|Som fodnote til (?:lovens|bekendtgørelsens) (?:titel|overskrift) indsættes|(?P<udgaar>Fodnoten til (?:lovens|bekendtgørelsens) titel (?:udgår|ophæves))")
MINISTERDATO = re.compile(rf"fastsætter? tidspunktet for|fastsætter?\b(?:(?!\bregler\b){ISAETNING})*?\b(?:tidspunkt\w* for\b{ISAETNING}*?ikrafttræde|ikrafttrædelsestidspunkt)"
                          rf"|ikrafttræde\w* fastsættes|(?i:ikrafttræde)\w* (?:af|for)\b{ISAETNING}*? fastsættes (?:af|ved)\b|sættes i kraft af\b")
BESTEMT = re.compile(r"\bfastsætte(?!lse)|\bbestemmer?\b|\bnærmere bestemmelse\b")
SKEL = re.compile(r"(?<=[.;])(?<!\bnr\.)(?<!\bjf\.)(?<!\bstk\.)(?<!\bpkt\.)\s+(?=[A-ZÆØÅ§])")
NRLISTE = r"\d+(?:[-–]\d+)?(?:(?:,| og) (?:nr\. ?)?\d+(?:[-–]\d+)?(?!\. pkt))*"
PARHENV = re.compile(rf"§§ (?P<flere>\d+(?: [a-z]\b)?(?:(?:[-–]|,| og) ?\d+(?: [a-z]\b)?)*)|§ (?P<en>\d+)(?P<bogstav> [a-hj-zæøå]\b)?(?:, nr\. ?(?P<nr>{NRLISTE}))?")
REST = re.compile(rf"{PARHENV.pattern}|stk\. ?{NRLISTE}|\d+\. pkt\.|(?:kapitel|bilag) \d+")
STED = re.compile(r"<\w+\b[^>]*>\s*<Explicatus>[^<\d]*(\d+)")
SAT = re.compile(r"(?:Lov nr\.|§ (\d+) i lov) [^§]* sættes i kraft\.")
ETSTED = r"(?:§ \d+(?: [a-zA-Z])?|stk\. \d+(?:-\d+)?|nr\. \d+(?:-\d+)?|\d+\. pkt\.|litra [a-z]|\d+(?:-\d+)?)"
INAEVNT = re.compile(rf"(?:Overalt i|To steder i|I) (?P<s>§ \d+(?: [a-zA-Z])?(?:(?:, og|,| og) {ETSTED})*),? ændres (?P<par>{NAVNEPAR}(?:(?:,? og|,) {NAVNEPAR})*)")
BESLUTNING_NR = re.compile(r"(?i)\b(afgørelse|beslutning) nr\. ?(?=(?:19|20)\d\d/(?!(?:19|20)\d\d\b))")
FORKERT_FODNOTE = {("lta-2020-357", "eu-dir-2013-17"), ("lta-2005-1233", "eu-dir-2011-62"), ("lta-2010-1021", "eu-dir-2011-15"), ("lta-2022-978", "eu-reg-2012-1024"), ("lta-2023-774", "eu-reg-2012-1024"),
                   ("lta-2015-1280", "eu-dir-2008-57"), ("lta-2012-827", "eu-dir-2011-62"), ("lta-2026-785", "eu-reg-2012-1024"), ("lta-2026-786", "eu-reg-2012-1024")}
NAEVNT = {"praeambel": P.praeambelhjemmel, "noter": lambda t: gennemfoerer(t.split("\n"))}


def egen(xml: str) -> str:
    """En ændringsforskrifts egen XML: uden den tekst, den indsætter i andre forskrifter (AendringNyTekst), og uden bilag."""
    return re.sub(r"(?s)<Bilag\b.*", "", P.NYTEKST.sub("", xml))


def ren(xml: str) -> str:
    """Teksten i et stykke XML på én linje, uden mærker og uden usynlige tegn (de står også inde i citerede navne)."""
    return " ".join(re.sub(r"[\u200b-\u200d\u2060\ufeff\u00ad]", "", re.sub(r"<[^>]+>", " ", xml)).split())


def basisforskrift(indledning: str) -> tuple[str, str] | None:
    """(katalog-id, dato) for den forskrift, linjen "I ... foretages (efter bemyndigelse) følgende ændring(er):" ændrer: nummer og dato efter "jf. lovbekendtgørelse", ellers de første i linjen
    ("I lov om tillæg til lov nr. 475 af 1. oktober 1945 ..., jf. lovbekendtgørelse nr. 282 af 14. marts 2013" er lovbekendtgørelsen; "nr. 41. af" læses som nr. 41), læst før "som ændret ved" og
    "med de ændringer". None, når linjen ikke har nummer og dato, og for en forskrift "som sat i kraft for" Grønland eller Færøerne: den ændrede tekst er ikke den danske forskrifts."""
    foer = re.split(r"ændret|med de ændringer", indledning)[0]
    b = None if "sat i kraft for" in indledning else re.search(r"jf\. lovbekendtgørelse " + BASIS.pattern, foer) or BASIS.search(foer)
    return b and (f"lta-{b[4]}-{int(b[1])}", f"{b[4]}-{X.MONTHS.get(b[3].lower(), 0):02d}-{int(b[2]):02d}")


def fejlcitat(praeambel: str, ids: dict) -> set[str]:
    """De katalog-id'er, en henvisning "lov (lovbekendtgørelse) nr. … af <dato>" i præamblen rammer forkert: katalogets dokument med det nummer og år er ikke en lov og er udstedt en anden dag
    ("lov nr. 2 af 28. december 2022" er ikke BEK nr. 2 af 3. januar 2022). En lov med en anden dato er en skrivefejl i datoen og er ikke med.
    Kaldestedet fjerner alle præamblens henvisninger til id'et, også en rigtig henvisning til samme dokument i samme præambel (ingen kendt forekomst)."""
    return {i for b in re.finditer(r"\blov(?:bekendtgørelse)? " + BASIS.pattern, praeambel)
            if (i := f"lta-{b[4]}-{int(b[1])}") in ids and "lov" not in ids[i]["type"] and ids[i]["datoer"].get("udstedt") != f"{b[4]}-{X.MONTHS.get(b[3].lower(), 0):02d}-{int(b[2]):02d}"}


def sted(xml: str, pos: int) -> tuple[str, str]:
    """(paragraf, nummer) i ændringsforskriften for den ændring, der står ved pos i dens XML: tallet i mærkaten på den seneste AendringCentreretParagraf ("§ 3") og på det seneste AendringsNummer
    efter den ("1."). "" for den del, der ikke kan læses: en paragraf uden mærkat, en ændring uden nummer."""
    par, nr = xml.rfind("<AendringCentreretParagraf", 0, pos), xml.rfind("<AendringsNummer", 0, pos)
    tal = lambda i: (m := STED.match(xml, i)) and m[1] or ""
    return tal(par) if par >= 0 else "", tal(nr) if nr > par else ""


def saetninger(xml: str) -> list[list[str]]:
    """Sætningerne i en forskrifts egen tekst (egen), samlet pr. stykke eller paragraf og uden mærkater ("§ 5", "Stk. 2."). En sætning ender ved punktum eller semikolon foran et stort bogstav eller
    et paragraftegn; punktummet i "nr.", "jf.", "stk." og "pkt." ender den ikke."""
    return [SKEL.split(ren(e)) for e in re.split(r"<(?:Stk|\w*Paragraf)\b[^>]*>", re.sub(r"(?s)<Explicatus\b.*?</Explicatus>", "", egen(xml)))]


def naevner(tekst: str, par: str, nr: str) -> bool:
    """Om teksten nævner ændringsforskriftens egen § par, nr. nr: "§ 3", "§ 1, nr. 2, 9-11 og 15", "§§ 1-4", "§§ 3, 12 og 16" (PARHENV). Læst bredt, så en ændring hellere tæller som nævnt end
    overses: en paragraf uden "nr." nævner alle dens numre, et tomt nr er nævnt af enhver henvisning til paragraffen, og en anden lovs paragraf med samme tal ("minimumsbeskatningslovens § 53")
    tæller med. En paragraf med bogstav ("§ 55 a") er aldrig ændringsforskriftens egen; "§ 2 i lov om" er § 2."""
    tal = lambda liste: {str(i) for a, b in re.findall(r"(\d+)(?:[-–](\d+))?", liste) for i in range(int(a), int(b or a) + 1)}
    return any(par in tal(m["flere"]) if m["flere"] else m["en"] == par and not m["bogstav"] and (not m["nr"] or not nr or nr in tal(m["nr"])) for m in PARHENV.finditer(tekst))


@functools.cache
def ophaevelser(xml: str) -> tuple:
    """(basis, ordlyd, sted) for hver ændring i en ændringsforskrift med ordlyden "§ … ophæves" ("§ 2, nr. 1 og 3, og § 3 ophæves"; ikke en ophævelse af et stykke eller punktum, "§ 69, stk. 2, ophæves", som ikke er en hel ændring): basis er "katalog-id|dato" for den forskrift, ændringen står
    under (basisforskrift, i linjen "I lov nr. … af … om ændring af … foretages følgende ændring(er):"), og sted ændringens eget sted (sted)."""
    ud, b, e = [], None, egen(xml)
    for m in re.finditer(r"(?s)<AendringDefinition\b[^>/]*>(.*?)</AendringDefinition>|<Linea\b[^>/]*>(.*?)</Linea>|<(?:AendringCentreret)?Paragraf\b", e):
        if m[2] is not None and INDLEDT.search(linje_ := ren(m[2])):
            b = basisforskrift(linje_)
        elif m[1] is None and m[2] is None:
            b = None
        elif m[1] is not None and b and re.fullmatch(r"§(?:(?!stk\.|pkt\.)[^»«])* ophæves\.?", d := ren(m[1])):
            ud.append(("|".join(b), d, sted(e, m.start())))
    return tuple(ud)


def ophaever(xml: str, basis: str, sted_: tuple[str, str]) -> tuple[str, str] | None:
    """Stedet i ændringsforskriften xml for den ændring, der ophæver ændringen sted_ i ændringsforskriften basis ("katalog-id|dato"), eller None: den første af dens ophævelser (ophaevelser) under
    basis, der nævner stedet (naevner)."""
    return next((s for b, d, s in ophaevelser(xml) if b == basis and naevner(d, *sted_)), None)


def omdoebninger(xml: str, traadt=None, navne: dict | None = None) -> list[tuple]:
    """Navneskiftene i en ændringsforskrift: (basis, undtagne paragrafnumre, gammelt navn, nyt navn) for hvert par i en ændring med ordlyden
    "Overalt i loven (bekendtgørelsen)[, bortset fra § N,] ændres »A« til: »B«[, og »As« (ændres) til: »Bs«]", og (basis, set(), gammelt navn, nyt navn, de nævnte paragraffer) for et navneskift
    i nævnte paragraffer: "I § 23, stk. 1, og § 24, stk. 1, ændres »A« til: »B«", også "Overalt i § 60" og "To steder i § 5" (INAEVNT). basis er katalog-id'et for den forskrift, ændringen står under
    (basisforskrift, i linjen "I ... foretages følgende ændring(er):" før den i samme paragraf), så en forskrift, der ændrer flere, kun omdøber i den, navneskiftet står under; uden en sådan
    linje i paragraffen læses navneskiftet ikke. Med traadt (funktion af stedet, se sted) er kun de ændringer med, den siger ja til.
    Af en opregning læses parrene, så langt de står som »A« til: »B«
    (»A« og »As« til: »B« og »Bs« læses ikke, og heller ikke et par, hvor et anførselstegn mangler). Undtagelsen læses kun som en opregning af enkelte bestemmelser (UNDTAGET: "bortset fra i § 22 og § 8, stk. 3");
    hvert tal i den tæller som en undtaget paragraf. Er den noget andet (et interval "§§ 5-7", et kapitel, et bilag), er de undtagne None, og navneskiftet må ikke bruges.
    De nævnte paragraffer er hver "§ N" i opregningen, med små bogstaver ("16 c"); stykke, nummer og punktum i den læses ikke, så navneskiftet gælder hele paragraffen. En opregning med andet end
    enkelte paragraffer og deres stykker, numre, punktummer og litra ("§§ 5-7", "§ 5 og bilag 1", "overskriften til § 5") læses ikke. Ordlyden "I § N ændres »A« til: »B«" bruges om enhver ordændring, så med
    navne (instansnavne) er et par i nævnte paragraffer kun med, når det gamle eller det nye navn er en instans' navn; et navneskift i nævnte paragraffer mellem to navne, registry'et ikke har, ses da ikke."""
    ud, basis, e = [], None, egen(xml)
    for m in re.finditer(r"(?s)<AendringDefinition\b[^>/]*>(.*?)</AendringDefinition>|<Linea\b[^>/]*>(.*?)</Linea>|<(?:AendringCentreret)?Paragraf\b", e):
        if m[2] is not None and INDLEDT.search(indledning := ren(m[2])):
            basis = (b := basisforskrift(indledning)) and b[0]
        elif m[1] is None and m[2] is None:
            basis = None
        elif m[1] is not None and basis and (o := OVERALT.match(d := ren(m[1])) or INAEVNT.match(d)) and (not traadt or traadt(sted(e, m.start()))):
            u, kun = o.groupdict().get("u"), [{k.lower() for k in re.findall(r"§ (\d+(?: [a-zA-Z])?)(?![\w-])", o["s"])}] if "s" in o.groupdict() else []
            ud += [(basis, set(re.findall(r"\d+", u or "")) if not u or UNDTAGET.fullmatch(u) else None, g, n, *kun) for g, n in re.findall(NAVNEPAR, o["par"])
                   if not kun or navne is None or bag_navnet(P.norm(g), navne) or bag_navnet(P.norm(n), navne)]
    return ud


def gaeldende_skift(senere: list[str], navneskift: dict, basis: set) -> tuple[list, set, set]:
    """Et dokuments navneskift til omdoeb: (skift, de ændringsforskrifter, der ikke kan læses som trådt i kraft, og dem, hvis undtagelse ikke kan læses). senere er dokumentets senere
    ændringsforskrifter, ældste først, navneskift {ændringsforskrift: (de af dens navneskift, der er trådt i kraft, alle dens navneskift)} (omdoebninger med og uden traadt) og basis dokumentet og
    dets versioner. Med i skift er kun de navneskift, der står under dokumentet, i en ændringsforskrift, hvis navneskift under dokumentet alle er trådt i kraft, og hvis undtagelse kan læses. Et
    navneskift, der venter under en anden forskrift i samme ændringsforskrift, holder ikke dokumentets tilbage; venter ét af dem under dokumentet, bruges ingen af dem."""
    her = lambda l: [x[1:] for x in l if x[0] in basis]
    par = [(a, her(navneskift[a][1]), her(navneskift[a][0])) for a in senere]
    return ([(a, l) for a, k, t in par if (l := [x for x in k if x[0] is not None]) and k == t], {a for a, k, t in par if k != t}, {a for a, k, t in par if any(x[0] is None for x in k)})


def delaendret(xml: str, basis: str, tekst: str, felt: str = "praeambel", traadt=None) -> tuple[str, bool]:
    """En indledning (felt "praeambel") eller en forskrifts titelfodnoter (felt "noter", én pr. linje) efter de ændringer af en del af den, ændringsforskriften xml har under forskriften basis
    ("katalog-id|dato"): (teksten, om en ændring ikke kunne læses). En ændring hører til indledningen, når den begynder med "I indledningen" eller "I bekendtgørelsens (lovens) indledning", og til
    titelfodnoten, når den begynder med "I fodnoten", "I fodnote 1" eller "I fodnoten (fodnote 1) til lovens (bekendtgørelsens) titel" (DELHOVED; "I fodnoten til § 5" gør ikke); med et nummer er det
    kun den titelfodnote, der begynder med nummeret, der ændres. Den læses kun, når resten af dens ordlyd er led af formen "ændres »A« til: »B«",
    "indsættes efter »A«: »B«" ("efter »A« indsættes: »B«") eller "udgår »A«" med "og" eller komma imellem (DELLED), og hvert »A« står netop ét sted i teksten, når dets led sættes ind; ellers
    ("udgår 2. pkt.", et »A«, der ikke står der eller står to steder, en fodnote med et nummer, titlen ikke har, en forskrift uden tekst, eller en ændringsforskrift, der nævner forskriften med en
    anden dato end katalogets) er teksten uændret af hele ændringen. Det indsatte får et mellemrum foran sig, når det ikke begynder med et skilletegn. Kun det indsatte renses for dobbelte mellemrum
    og mellemrum foran skilletegn, og hvor noget udgår, fjernes ét mellemrum foran et mellemrum eller skilletegn; resten af teksten står, som den er.
    Med traadt (funktion af ændringens sted, se sted) læses en ændring kun, når den siger True; ved False er teksten uændret af ændringen, som om den ikke kunne læses (den er ikke trådt i kraft),
    og ved None springes ændringen over uden at tælle som ulæst (den er ophævet, før den trådte i kraft)."""
    b, ulaest, hoved, taet, e = None, False, DELHOVED[felt], lambda x: re.sub(r" ([,.;:])", r"\1", re.sub(r"  +", " ", x)), egen(xml)
    for m in re.finditer(r"(?s)<AendringDefinition\b[^>/]*>(.*?)</AendringDefinition>|<Linea\b[^>/]*>(.*?)</Linea>|<(?:AendringCentreret)?Paragraf\b", e):
        if m[2] is not None and INDLEDT.search(linje_ := ren(m[2])):
            b = basisforskrift(linje_)
        elif m[1] is None and m[2] is None:
            b = None
        elif m[1] is not None and b and b[0] == basis.split("|")[0] and (h := re.match(hoved, d := ren(m[1]))) and (kraft := traadt(sted(e, m.start())) if traadt else True) is not None:
            linjer, nr = tekst.split("\n"), h.groupdict().get("nr")
            her = [i for i, x in enumerate(linjer) if x.startswith(f"{nr})")] if nr else []
            nyt = (linjer[her[0]] if len(her) == 1 else None if nr else tekst) if kraft and "|".join(b) == basis and re.fullmatch(rf"{hoved} (?:{DELLED})(?:(?:,? og|,) (?:{DELLED}))*\.?", d) else None
            for g, n, efter, ind, ud in re.findall(DELLED, d) if nyt is not None else ():
                foer, gl, rest = nyt.partition(g or efter or ud) if nyt is not None and nyt.count(g or efter or ud) == 1 else ("", "", "")
                sat = taet(n) if g else f"{efter}{'' if ind[:1] in ',.;:)' else ' '}{taet(ind)}" if efter else ""
                nyt = (foer[:-1] if not sat and foer.endswith(" ") and rest[:1] in (" ", ",", ".", ";", ":") else foer) + sat + rest if gl else None
            ulaest |= nyt is None
            tekst = tekst if nyt is None else "\n".join([*linjer[:her[0]], nyt, *linjer[her[0] + 1:]]) if nr else nyt
    return tekst, ulaest


def indsat(xml: str, traadt=None) -> list[tuple[str, str, str]]:
    """De nye indledninger og titelfodnoter, en ændringsforskrift sætter ind i en anden forskrift: (basis, "praeambel" eller "noter", den indsatte XML) for hver ændring med ordlyden
    "Indledningen (til bekendtgørelsen) affattes således:", "Fodnoten (til lovens/bekendtgørelsens titel) affattes således:", "Som fodnote til lovens (bekendtgørelsens) titel indsættes:" eller
    "Fodnoten til lovens (bekendtgørelsens) titel udgår (ophæves)" (tom XML). basis er "katalog-id|dato" for den forskrift, ændringen står under (basisforskrift, i linjen
    "I ... foretages følgende ændring(er):" i samme paragraf). Står forskriften dér uden nummer og dato, læses ændringen ikke. Den nye tekst er ændringens
    AendringNyTekst eller, når den mangler, citatet efter » i ændringens egen ordlyd. Ændringer i en del af indledningen eller fodnoten ("I indledningen ændres »A« til: »B«"; dem læser delaendret) og af
    en indledning eller fodnote inde i forskriften ("I bilag 1 affattes indledningen til pkt. 2", "Fodnoten til § 5 affattes") læses ikke. Med traadt (funktion af ændringens sted, se sted)
    er kun de ændringer med, den siger ja til."""
    ud, basis, venter = [], None, None
    for m in re.finditer(r"(?s)<AendringNyTekst\b[^>/]*>(.*?)</AendringNyTekst>|<AendringDefinition\b[^>/]*>(.*?)</AendringDefinition>|<Linea\b[^>/]*>(.*?)</Linea>|<(?:AendringCentreret)?Paragraf\b", xml):
        if m[3] is not None:
            if INDLEDT.search(indledning := ren(m[3])):
                basis = "|".join(basisforskrift(indledning) or ()) or None
        elif m[2] is not None:
            a = AFFATTET.match(ren(m[2])) if basis and (not traadt or traadt(sted(xml, m.start()))) else None
            felt, ny = a and ("praeambel" if a["praeambel"] else "noter"), re.sub(r"«(?:\s|<[^>]+>)*$", "", m[2].partition("»")[2])
            ud += [(basis, felt, ny)] if a and (ny.strip() or a["udgaar"]) else []
            venter = (basis, felt) if a and not ny.strip() and not a["udgaar"] else None
        elif m[1] is None:
            basis = None
        elif venter and m[1].strip():
            ud, venter = [*ud, (*venter, m[1])], None
    return ud


def affattet(hentet: list[dict], ids: dict, kraft: set) -> dict:
    """{"praeambel": {forskrift: (ændringsforskrift, ny indledning)}, "noter": {forskrift: (ændringsforskrift, nye titelfodnoter)}, "fejldateret": [...]} fra tekstindeksets felt indsat (tekst.py, indsat):
    den indledning og de titelfodnoter, en gældende forskrift har fået ved en gældende ændringsforskrift i Lovtidende A, hvis ændring er trådt i kraft (kraft: (ændringsforskrift, "katalog-id|dato",
    felt) for de ændringer, i_kraft siger ja til for ændringens sted; et lovforslag i Folketingstidende har samme ordlyd, men er ikke en ændringsforskrift).
    Forskriften skal stå i kataloget med det nummer og den dato, ændringsforskriften nævner, og være gældende, og dens gældende version må ikke være udstedt efter ændringsforskriften
    (så har den nye version selv teksten). Har flere ændringsforskrifter affattet samme indledning eller fodnote, gælder den senest udstedte, og af to fra samme dag den med det højeste nummer.
    En fodnote, der udgår, giver en tom liste. "fejldateret" opregner de ændringer, der ikke er læst, alene fordi ændringsforskriften nævner forskriften med en anden dato end katalogets."""
    ud, udstedt = {"praeambel": {}, "noter": {}, "fejldateret": []}, lambda i: ids[i]["datoer"].get("udstedt", "")
    for t in sorted((t for t in hentet if t.get("indsat") and t["id"].startswith("lta-") and ids[t["id"]]["status"]["vaerdi"] == "gældende"),
                    key=lambda t: (udstedt(t["id"]), *map(int, t["id"].split("-")[1:]))):
        for p in (p for p in t["indsat"] if (t["id"], p["i"], "praeambel" if "praeambel" in p else "noter") in kraft):
            b, dag = p["i"].split("|")
            ok = b in ids and b != t["id"] and ids[b]["status"]["vaerdi"] == "gældende" and udstedt(ids[b].get("gaeldende_version") or b) <= udstedt(t["id"])
            ud["fejldateret"] += [f"{t['id']} i {b}: {'indledning' if 'praeambel' in p else 'titelfodnote'}, forskriften dateret {dag}"] if ok and udstedt(b) != dag else []
            if ok and udstedt(b) == dag:
                ud["praeambel"].update({b: (t["id"], p["praeambel"])} if p.get("praeambel") else {})
                ud["noter"].update({b: (t["id"], p["noter"])} if "noter" in p else {})
    return ud


def delaendringer(tekst: str, basis: str, efter: str, senere: list[dict], xml, idag: str, bekendtgjort, felt: str = "praeambel", sat=lambda a: None) -> tuple[str, list[str], set]:
    """En indledning eller en forskrifts titelfodnoter (felt som i delaendret) efter de senere ændringer af en del af den: (teksten, de ændringsforskrifter, der har ændret, hvad teksten nævner, ældste
    først, og dem, hvis ændring ikke kan læses eller ikke er trådt i kraft). tekst er forskriftens egen tekst, som den er udstedt, og efter den dag, forskriften er udstedt, eller teksten, som en ændringsforskrift har
    affattet den, og den dag, den ændringsforskrift er udstedt; basis er forskriften ("katalog-id|dato") og senere katalogposterne for
    forskriftens senere ændringsforskrifter. Kun en ændringsforskrift, der er udstedt efter den dag, er gældende og er hentet (xml(id) giver dens XML, None når den ikke er hentet), læses (delaendret), i udstedelsesrækkefølge
    og for samme dag i nummerorden, og kun en ændring, der selv er trådt i kraft senest idag (ikraftdato for ændringens sted; bekendtgjort(id) giver ændringsforskriftens bekendtgørelsesdato og sat(id) den dag, en hentet
    ikrafttrædelsesbekendtgørelse har sat den i kraft), ændrer teksten. En ændring, som en senere af forskriftens ændringsforskrifter har ophævet (ophaever) senest den dag, den selv skulle træde i kraft, er aldrig trådt i kraft
    og springes over; en ophævelse i en forskrift, der ikke ændrer denne forskrift, ses ikke. En ændring, der ikke ændrer, hvilke love, bestemmelser eller EU-retsakter læseren
    finder i teksten (NAEVNT: "efter forhandling med", en ny ændringsretsakt efter "som ændret ved"), sættes ind, men står ikke blandt ændringsforskrifterne, så den hverken bliver affattet_ved eller kilde.
    En ændringsforskrift, der ikke er hentet eller ikke er gældende, kan ikke læses: ligger den før en, der står blandt ændringsforskrifterne, står den blandt dem, der ikke kan læses."""
    dag, ved, fejl, uset = lambda d: d["datoer"].get("udstedt", ""), [], set(), set()
    laes = lambda d: xml(d["id"]) if d["status"]["vaerdi"] == "gældende" else None
    raekke = sorted((d for d in senere if dag(d) > efter), key=lambda d: (dag(d), *map(int, d["id"].split("-")[1:])))
    for n, c in enumerate(raekke):
        if (x := laes(c)) is None:
            uset.add(c["id"])
            continue

        def traadt(s: tuple[str, str], c: dict = c, x: str = x, n: int = n) -> bool | None:
            egen_dag = ikraftdato(x, bekendtgjort(c["id"]), s, sat(c["id"]))
            for r in raekke[n + 1:] if egen_dag else ():
                if (rx := laes(r)) and (o := ophaever(rx, f"{c['id']}|{dag(c)}", s)) and (slut := ikraftdato(rx, bekendtgjort(r["id"]), o, sat(r["id"]))) and slut <= egen_dag:
                    return None
            return bool(egen_dag) and egen_dag <= idag

        nyt, ulaest = delaendret(x, basis, tekst, felt, traadt)
        fejl |= {c["id"]} if ulaest else set()
        if nyt != tekst and NAEVNT[felt](nyt) != NAEVNT[felt](tekst):
            ved, fejl = [*ved, c["id"]], fejl | uset
        tekst = nyt
    return tekst, ved, fejl


def delvis(b: str, ids: dict, senere: list[str], ny: dict, udstedt_tekst: dict, xml, idag: str, bekendtgjort, sat=lambda a: None) -> tuple[dict, set]:
    """De senere ændringer af en del af forskriften b's indledning og titelfodnoter: ({felt: (ændringsforskriften, der har affattet teksten på ny, eller None; ændringsforskrifterne, der har ændret en
    del af den; den nye tekst)} for de felter, hvor en delændring har ændret, hvad teksten nævner, og katalogs tal for dem, der ikke kan læses). senere er b's senere ændringsforskrifter
    (senere_aendret), ny resultatet af affattet og udstedt_tekst b's egen indledning og egne titelfodnoter (tom uden hentet tekst); xml, idag, bekendtgjort og sat som i delaendringer. En ændringsforskrift, der er
    udstedt før b's gældende version, læses ikke: den nye version har selv teksten."""
    udstedt = lambda i: ids[i]["datoer"].get("udstedt", "")
    sen, ud, fejl = [ids[c] for c in senere if udstedt(ids[b].get("gaeldende_version") or b) <= udstedt(c)], {}, set()
    for felt in ("praeambel", "noter") if sen else ():
        a, foer = ny[felt].get(b) or (None, udstedt_tekst.get(felt) or ("" if felt == "praeambel" else []))
        tekst, ved, ulaest = delaendringer(foer if felt == "praeambel" else "\n".join(foer), f"{b}|{udstedt(b)}", udstedt(a or b), sen, xml, idag, bekendtgjort, felt, sat)
        fejl |= {f"{c} i {b}: {'indledning' if felt == 'praeambel' else 'titelfodnote'}" for c in ulaest}
        ud.update({felt: (a, ved, tekst if felt == "praeambel" else tekst.split("\n"))} if ved else {})
    return ud, fejl


def retsveje(retsled: list, proevelse) -> list[tuple[str, str | None, str, str]]:
    """(domstol, afgørende myndighed, paragraf, sætning) for de veje til en domstol, et dokuments domstolssætninger giver (retsled: tekstindeksets felt domstol; proevelse fra laeser): først
    afgørelserne, så tillæggene (led "sag"), der kun tæller sammen med en vej fra samme dokument til samme domstol. "retten" er den ene bestemte domstol, dokumentets veje og procesregler nævner,
    og ellers domstolene under ét; i et tillæg er "retten" dog den bestemte domstol, sætningen lige før i samme paragraf giver en vej til ("… begære kravet indbragt for den byret, som har
    pådømt straffesagen. Sagen indbringes for retten af vedkommende statsadvokat.")."""
    navngivne = {til for _, s in retsled for led in ("afgoerelse", "sag") for til, _ in proevelse(s, led)} - set(UBESTEMT)
    under_et = next(iter(navngivne)) if len(navngivne) == 1 else "dom-domstolene"
    ud = [(under_et if til == "retten" else til, fra, par, s) for par, s in retsled for til, fra in proevelse(s)]
    veje = {v[0] for v in ud}
    for (fpar, fs), (par, s) in zip([(None, ""), *retsled], retsled):
        foer = {til for til, _ in proevelse(fs)} - set(UBESTEMT) if fpar == par else set()
        for til, fra in proevelse(s, "sag"):
            til = (next(iter(foer)) if len(foer) == 1 else under_et) if til == "retten" else til
            if til in veje and not any((v[0], *v[2:]) == (til, par, s) for v in ud):
                ud.append((til, fra, par, s))
    return ud


@functools.cache
def ikraftled(xml: str, bekendtgjort: str | None = None) -> tuple[tuple[str, str | None, bool], ...]:
    """Leddene i en forskrifts ikrafttrædelsesregler: (emne, dag eller None, om ministeren fastsætter dagen, om leddet er en virkningsdato) for hvert "træder … i kraft" (IKRAFT) i dens sætninger (saetninger). Emnet er sætningen
    frem til datoen: uden paragraftegn gælder leddet hele forskriften ("Loven træder i kraft"), ellers de ændringer, det nævner (naevner). Dagen er datoen lige efter "i kraft" eller dagen efter
    bekendtgjort for "dagen efter bekendtgørelsen i Lovtidende", ellers None; None også, når sætningen siger "ophæves" ("træder i kraft den 1. januar 2023 og ophæves den 1. januar 2024").
    Et nyt emne med egen dato efter et led i samme sætning er et led for sig ("§ 1, nr. 1, træder i kraft den 1. januar 2027, og § 1, nr. 2, den 1. januar 2028"; ELLIPSE: paragraftegn, kun henvisningens ord
    og tal, og en dato). En virkningsdato ("har virkning fra den 1. januar 2030", "får virkning fra og med den …", "finder anvendelse fra den …"; VIRKNING, ikke "med virkning fra") er et led med mærket
    virkning: det kan udskyde dagen, men er ikke en ikrafttræden. Ikke læst: en virkning uden dato lige efter ("har virkning fra og med indkomståret 2027") og en senere dato uden paragraftegn i samme
    sætning ("og fra den 31. december 2024 for …").
    En sætning, hvor ministeren fastsætter tidspunktet (MINISTERDATO: "fastsætter [efter forhandling med …] tidspunktet for ikrafttræden af", "fastsætter ikrafttrædelsestidspunktet for", "Tidspunktet for
    ikrafttræden af §§ 18-20 fastsættes af", "Ikrafttrædelsen af § 4 fastsættes ved", "sættes i kraft af"; ikke "fastsætte nærmere regler om … tidspunktet for"; en anden ordlyd for, at dagen fastsættes
    senere, læses ikke og giver intet led), eller hvor "træder i kraft" står sammen med "fastsætte" (ikke "fastsættelse": "finder anvendelse ved fastsættelse af vederlaget"), "bestemmer" eller "nærmere bestemmelse" (BESTEMT), er ét led uden dag med
    hele sætningen som emne; står den uden paragraftegn lige efter en sådan sætning i samme stykke ("Ministeren kan herunder fastsætte, at bestemmelserne træder i kraft på forskellige tidspunkter"),
    hører den til leddet før og er ikke med."""
    ud = []
    for enhed in saetninger(xml):
        foer = False
        for s in enhed:
            minister = bool(MINISTERDATO.search(s) or IKRAFT.search(s) and BESTEMT.search(s))
            ud += [(s, None, True, False)] if minister and not (foer and "§" not in s) else []
            pos, led, dato = 0, [] if minister else sorted([*IKRAFT.finditer(s), *VIRKNING.finditer(s)], key=lambda m: m.start()), lambda m, s=s: None if "ophæves" in s else f"{m[3]}-{X.MONTHS[m[2]]:02d}-{int(m[1]):02d}"
            for n, m in enumerate(led):
                efter = m.re is IKRAFT and m[4]
                dag = dato(m) if m[3] else (datetime.date.fromisoformat(bekendtgjort) + datetime.timedelta(1)).isoformat() if efter and bekendtgjort and "ophæves" not in s else None
                ud.append((s[pos:m.start(1) if m[1] else m.start(4) if efter else m.end()], dag, False, m.re is VIRKNING))
                pos = m.end()
                for e in ELLIPSE.finditer(s, pos, led[n + 1].start() if n + 1 < len(led) else len(s)):
                    ud.append((s[e.start():e.start(1)], dato(e), False, m.re is VIRKNING))
                    pos = e.end()
            foer = minister
    return tuple(ud)


def ikraftdato(xml: str, bekendtgjort: str | None = None, sted_: tuple[str, str] = ("", ""), sat: str | None = None) -> str | None:
    """Den dag, ændringen sted_ (paragraf, nummer; se sted) i en ændringsforskrift træder i kraft efter forskriftens egen tekst, eller None, når dagen ikke kan læses: den seneste dag blandt de led
    (ikraftled), der gælder ændringen. Det gør hvert led for hele forskriften og hvert led, der nævner ændringen (naevner), også kun en del af den ("§ 53, stk. 8, som affattet ved denne lovs § 1,
    nr. 9"). Et led, hvis emne har et tal, der ikke kan læses som en henvisning (REST), gælder enhver ændring, og det gør alle led, når ændringens paragraf ikke kendes. Har et af dem ingen dag, eller
    gælder intet led ændringen, er svaret None: dagen gættes aldrig. Et led, hvor ministeren fastsætter tidspunktet for hele forskriftens ikrafttræden, har dagen sat: den dag, en hentet
    ikrafttrædelsesbekendtgørelse har sat hele forskriften i kraft (sat_i_kraft), None uden en sådan. En ikrafttrædelsesbekendtgørelse for enkelte paragraffer læses ikke, så en ændring, ministeren
    sætter i kraft for sig, har ingen dag. En ændring, der både står under hele forskriftens dag og er nævnt med en tidligere dag, får den seneste af dem, også når den tidligere alene gælder.
    En virkningsdato gælder kun hele forskriften eller den ændring, den nævner (ikke efter et tal, der ikke kan læses: "§ 9 a, for svin under 40 kg, finder anvendelse fra"), og tæller kun sammen med
    et ikrafttrædelsesled: gælder kun virkningsdatoer ændringen, er svaret None."""
    led = [(sat if minister and "§" not in e else d, virkning) for e, d, minister, virkning in ikraftled(xml, bekendtgjort)
           if "§" not in e or not sted_[0] or not virkning and re.search(r"\d", REST.sub("", e)) or naevner(e, *sted_)]
    return max(d for d, _ in led) if not all(virkning for _, virkning in led) and all(d for d, _ in led) else None


def sat_i_kraft(xml: str, bekendtgjort: str | None = None) -> dict:
    """{"katalog-id|dato": dag} for de love, en ikrafttrædelsesbekendtgørelse sætter i kraft i deres helhed: en sætning med ordlyden "Lov nr. … af … om … sættes i kraft." uden paragraftegn (SAT);
    {"katalog-id|dato|paragraf": dag} for én hel paragraf ("§ 40 i lov om …, jf. lovbekendtgørelse nr. … af …, sættes i kraft."), som kun bruges til dagen for en ophævelse (ophaevelser_i_tekst). Dagen er den ene dag, bekendtgørelsen selv træder i kraft (ét led for hele bekendtgørelsen). "§ 1, nr. 5, i lov nr. … sættes i kraft", "sættes i kraft den …, jf. dog stk. 2" og en
    bekendtgørelse med flere ikrafttrædelsesled læses ikke. Kaldestedet ser efter, at loven står i kataloget med den dato."""
    led = ikraftled(xml, bekendtgjort)
    dag = led[0][1] if len(led) == 1 and "§" not in led[0][0] and not led[0][3] else None
    return {"|".join([*b, *filter(None, [m[1]])]): dag for e in saetninger(xml) for s in e if (m := SAT.fullmatch(s)) and (b := basisforskrift(s))} if dag else {}


def i_kraft(xml: str, idag: str, bekendtgjort: str | None = None, sted: tuple[str, str] | None = None, sat: str | None = None) -> bool:
    """Med sted (paragraf, nummer): om den ændring i ændringsforskriften er trådt i kraft senest idag (ikraftdato; sat som dér). Uden sted:
    Om en ændringsforskrift efter sin egen tekst er trådt i kraft i sin helhed senest idag: den har mindst ét ikrafttrædelsesled, og hvert led (ikraftled), også en virkningsdato og et nyt emne med egen
    dato i samme sætning, har en dag, der ikke ligger efter idag. Det har hvert "træder i kraft", også med ord imellem ("træder dog først i kraft",
    "træder tidligst i kraft", "Dog træder § 1, nr. 4, i kraft"; IKRAFT: op til 80 tegn i samme sætning, med punktum kun i "nr.", "stk.", "pkt.", "jf." og efter et ciffer), med en dato lige efter sig ("den 30. maj 2026" eller "1. oktober 2019"), der ikke ligger
    efter idag, eller ordlyden "dagen efter bekendtgørelsen i Lovtidende", når forskriften er bekendtgjort før idag (bekendtgjort: eksportens BekendtgørelsesDato; katalog bruger udstedelsesdatoen
    for de rækker fra før 2010, der mangler den, og en forskrift er aldrig bekendtgjort før den dag); et led, ministeren fastsætter dagen for, og en sætning, der også siger "ophæves", har ingen dag.
    False også uden bekendtgjort, for "træder i kraft på forskellige tidspunkter", "træder dog i kraft efter ministerens nærmere bestemmelse" og en dato før "i kraft" ("træder den 1. juli 2027 i kraft"),
    og for en forskrift, hvor kun en anden del end den, der spørges om, venter: teksten læses under ét, ikke paragraf for paragraf. Ord imellem, der ikke er en ikrafttræden ("Udlægget træder således i kraft, hvis"),
    giver også False. Ikke læst, så en senere dato dér ikke ses: et "træder" med et andet forkortelsespunktum ("m.v.", "kap.") eller mere end 80 tegn før "i kraft"."""
    if sted is not None:
        return bool(dag := ikraftdato(xml, bekendtgjort, sted, sat)) and dag <= idag
    led = ikraftled(xml, bekendtgjort)
    return not all(virkning for *_, virkning in led) and all(dag and dag <= idag for _, dag, *_ in led)


def bag_navnet(navn: str, navne: dict) -> str | None:
    """Instansen bag et normaliseret navn i et navneskift: "direktøren for X" er X."""
    return navne.get(navn) or navne.get(navn.removeprefix("direktøren for "))


def omdoeb(node: str | None, par: str | None, saetning: str, skift: list[tuple[str, list[tuple[set, str, str]]]], navne: dict) -> tuple[str | None, list[str]]:
    """Den instans, node er blevet til efter de gennemgående navneskift i skift ([(ændringsforskrift, [(undtagne paragrafnumre, gammelt navn, nyt navn)])], ældste først; navne: instansnavne),
    og de ændringsforskrifter, der har flyttet den. Et navneskift flytter noden, når det gamle navn er nodens og står i sætningen, det nye navn er en anden node, og paragraffen ikke er
    undtaget ("bortset fra § 22"). Det næste navneskift læses mod det nye navn (A til B, senere B til C). Er det nye navn et andet navn på samme node, eller kendes det ikke, bliver noden stående,
    men sætningen har nu det nye navn, så et senere navneskift fra det navn til en anden node flytter den (A til A2, senere A2 til C); de ændringsforskrifter, der kun skiftede navnet, står da
    også i listen. Flytter et af en ændringsforskrifts navneskift noden, går det forud for dem, der kun skifter navnet. Et navneskift med et fjerde led (de nævnte paragraffer, se omdoebninger)
    gælder kun, når par er en af dem: "§ 16 C," er "16 c", og "§ 23 a" er ikke "23"."""
    s, ved, nr, egne, lag = f" {P.norm(saetning)} ", [], (re.findall(r"\d+", par or "") or [""])[0], set(), []
    her = " ".join(re.findall(r"\d+|[a-zæøå]+", (par or "").lower()))
    for a, klausuler in skift:
        kand = [(g, n) for u, g, n, *kun in ((u, P.norm(g), P.norm(n), *k) for u, g, n, *k in klausuler)
                if node and (bag_navnet(g, navne) == node or g in egne) and g != n and f" {g}" in s and nr not in u and (not kun or her in kun[0])]
        hop = next((x for x in kand if (bag_navnet(x[1], navne) or node) != node), kand[0] if kand else None)
        if hop:
            s, egne, lag = s.replace(f" {hop[0]}", f" {hop[1]}"), {hop[1]}, [*lag, a]
            if (ny := bag_navnet(hop[1], navne) or node) != node:
                node, ved, egne, lag = ny, [*ved, *lag], set(), []
    return node, ved


def familier(docs: list[dict], blev_historisk: set, kaeder: list[list[str]] = ()) -> dict:
    """Peg lovfamilier på den nyeste gældende version; returnér {gammel version: ny version} for dem, der er flyttet på titlen. En lov med
    hentet tidslinje (kaeder: versionerne pr. lov) samles efter den og får familie_metode "tidslinje": er ingen version gældende, peger de
    ældre på den nyeste. Er ingen af tidslinjens versioner gældende, bliver en gældende version med samme titel, nyere end tidslinjen og ikke i
    nogen tidslinje (udstedt efter at tidslinjen blev hentet), tidslinjens gældende version. Andre love samles på titlen."""
    ids = {d["id"]: d for d in docs}
    gaeldende = collections.defaultdict(list)
    for d in docs:
        if d["status"]["vaerdi"] == "gældende" and d["type"] in LOVE and d["dokumentrolle"] == "hoved":
            gaeldende[titelnoegle(d["navn"])].append(d)
    hoved, i_kaede = {}, {i for kaede in kaeder for i in kaede}
    udstedt = lambda i: ids[i]["datoer"].get("udstedt", "")
    for kaede in kaeder:
        v = [i for i in kaede if i in ids]
        g = [i for i in v if ids[i]["status"]["vaerdi"] == "gældende"]
        nu = max(g or v, key=udstedt, default=None)
        senere = [d["id"] for d in gaeldende[titelnoegle(ids[nu]["navn"])] if d["id"] not in i_kaede and udstedt(d["id"]) > max(map(udstedt, v))] if nu and not g else []
        hoved.update(dict.fromkeys(v, max(senere, key=udstedt, default=nu)))

    def nyere(g: dict) -> str | None:
        kand = [d for d in gaeldende[titelnoegle(g["navn"])] if d["datoer"].get("udstedt", "") > g["datoer"].get("udstedt", "")]
        return max(kand, key=lambda d: d["datoer"]["udstedt"])["id"] if kand else None

    ompeg = {}
    for d in docs:
        if d["id"] in hoved:
            for k in ("gaeldende_version", "nyeste_version_afloeser_mangler", "afloeser_mangler"):
                d.pop(k, None)
            d["familie_metode"] = "tidslinje"
            if (nu := hoved[d["id"]]) != d["id"]:
                d["gaeldende_version" if ids[nu]["status"]["vaerdi"] == "gældende" else "nyeste_version_afloeser_mangler"] = nu
            continue
        g = d.get("gaeldende_version") or d.pop("nyeste_version_afloeser_mangler", None)
        if not g and d["status"]["vaerdi"] == "historisk" and d["type"] in LOVE and (d.get("afloeser_mangler") or d["id"] in blev_historisk):
            g = d["id"]
        if not g:
            continue
        if ids[g]["status"]["vaerdi"] == "gældende":
            if g != d["id"]:
                d["gaeldende_version"] = g
            continue
        ny = ompeg[g] = ompeg.get(g) or nyere(ids[g])
        d.pop("gaeldende_version", None)
        d.pop("afloeser_mangler", None)
        if ny:
            d["gaeldende_version"] = ny
        elif g == d["id"]:
            d["afloeser_mangler"] = True
        else:
            d["nyeste_version_afloeser_mangler"] = g
    return {g: ny for g, ny in ompeg.items() if ny}


def kandidater(ids: dict, eks: dict) -> dict:
    """{historisk lov eller lovbekendtgørelse uden gældende version: de hovedlove (type lov), der står i dens SenereAendringer og selv nævner
    den i ÆndrerI}. Listerne skelner ikke ophævelse fra ændring; afløseren bekræftes af ophævelsesbestemmelsen (afloeser)."""
    ud = {}
    for i, d in ids.items():
        if i.startswith("lta-") and d["type"] in LOVE and d["status"]["vaerdi"] == "historisk" and not d.get("gaeldende_version"):
            k = [c for c in henvist(eks.get(i, {}).get("SenereAendringer"), ids) if ids[c]["type"] == "lov" and i in henvist(eks.get(c, {}).get("ÆndrerI"), ids)]
            ud.update({i: k} if k else {})
    return ud


LOVNR = re.compile(r"\b(lov|lovbekendtgørelse)\s+nr\.\s*(\d+)\s+af\s+(\d{1,2})\.\s*(" + "|".join(X.MONTHS) + r")\s+(\d{4})", re.IGNORECASE)
LISTE = re.compile(r"\bophæves\b[^.]*:\s*$")
DELVIS = re.compile(r"§|\bkapitel\b|\bafsnit\b|\bstk\.", re.IGNORECASE)
UNDTAGEN = re.compile(r"\bbortset fra\b|\bmed undtagelse af\b", re.IGNORECASE)
DELVIS_EFTER = re.compile(r"\bophæves\s+(?:§|kapitel\b|afsnit\b|stk\.|(?:følgende\s+)?bestemmelser)", re.IGNORECASE)
OPHAEVES_VED = re.compile(r"(?:(?!\bophæves\b).)*\b(?:der|som)\s+(?:\w+\s+)?ophæves\s+(?:ved|i\s+medfør\s+af)\s+§", re.IGNORECASE | re.DOTALL)
FORSKRIFT = r"(?:§[^;:]*?\bi\s+|§\s*\d+\s+)?(?:(?:kongelig\s+)?\w*(?:lov|bekendtgørelse|anordning|cirkulære|vejledning|skrivelse)(?:n|en|t|et)?\s*)?"
GENNEM = re.compile(rf"\b(?:(?:affattet|ændret)(?:\s+(?:bl\.a\.?|blandt andet))?|senest)\s+ved(?:\s+(?:bl\.a\.?|blandt andet))?\s+{FORSKRIFT}$", re.IGNORECASE)
GENNEM_OGSAA = re.compile(rf"(?:,|\s+og|,?(?:\s+og)?\s+ved)\s+{FORSKRIFT}", re.IGNORECASE)
CITAT = re.compile(r"»[^«]*«")
RETTENDE = r"ændres|(?:ny)?affattes|indsættes|indføjes|tilføjes|udgår|slettes|erstattes|rettes\b|sættes\b(?! i kraft)|forlænges|forkortes|udskydes|udelades"
LEDSAETNING = re.compile(rf"\b(?:der|som)\s+(?:samtidig\s+)?(?:{RETTENDE}|ophæves)\b|\bindtil (?:de|den|det|disse|der)\b(?! \d)[^,;]*", re.IGNORECASE)
RETTELSE = re.compile(rf"\b(?:{RETTENDE}|får (?:følgende|e[nt] ny)|følgende ændring|foretages\b.*\bændring|ændring\w*\b.*\bforetages)|^I (?!medfør|henhold).*:\s*(?:\d+\.)?$", re.IGNORECASE)
HJEMMEL_I = re.compile(rf"\b(?:medfør af|henhold til|hjemmel i|(?:fastsat|udstedt|meddelt|truffet|givet) efter)\b(?:(?!\b(?:{RETTENDE}|ophæves|foretages|fastsættes)\b).)*$", re.IGNORECASE)
RETTER_I = re.compile(r"\b(?:ændrer|affatter|indsætter|tilføjer|sletter|retter|forlænger|forkorter|udskyder|erstatter(?= §))\b", re.IGNORECASE)
SAMME = re.compile(rf"\b(?:{RETTENDE})\b.*\bi samme (?:lov|bekendtgørelse|anordning|cirkulære|vejledning|skrivelse)\b", re.IGNORECASE)
STEDET = re.compile(r"(?:I |(?=§|kapitel|afsnit|bilag|stk\.))(?:(?:§|kapitel|afsnit|bilag|stk\.)[^:;]*?\b(?:i|til) )?\w*(?:lov|bekendtgørelse|anordning|cirkulære|vejledning|skrivelse)\b[^:;]*", re.IGNORECASE)
GAELDER = re.compile(r"^(?!.*\bikke længere\b).*\b(?:finder\b.*\banvendelse|gælder|anvendes|forbliver|opretholdes|er der fastsat)\b", re.IGNORECASE)
EN_DEL = re.compile(rf"{DELVIS.pattern}|\bbilag\b", re.IGNORECASE)
BEVAR = re.compile(r"\b(?:fastsat|udstedt)\s+(?:i henhold til|i medfør af|efter|med hjemmel i)\b.*\bforbliver i kraft\b", re.IGNORECASE)


def punktsaetninger(afsnit: list[tuple[str | None, str]]):
    """(sætning, linjen den står i, linjen før opregningen, paragraf, paragraffens tekst) for hver sætning i en forskrifts tekst (afsnit: tekst.afsnit), hvor en linje, der er delt midt i en sætning
    (også efter en forkortelse: "Bekendtgørelse nr." og "168 af 5. marts 2018"), er samlet igen. Linjen før opregningen er den seneste foregående linje, der ikke er et punkt ("1) ...")."""
    for par, tekst in afsnit:
        linjer = []
        for x in tekst.split("\n"):
            if linjer and not re.match(r"\d+\)", x) and (not re.search(r"[.:;]\s*$", linjer[-1]) or re.match(r"\d+(?![\d)])", x)):
                linjer[-1] += " " + x
            else:
                linjer.append(x)
        for n, linje_ in enumerate(linjer):
            intro = next((x for x in reversed(linjer[:n]) if not re.match(r"\d+\)", x)), "")
            for s in SAETNING.split(linje_):
                yield s, linje_, intro, par, tekst


def egne_henvisninger(s: str, nummer: re.Pattern) -> list[tuple[str, re.Match]]:
    """(teksten siden forrige henvisning, henvisningen) for hver henvisning (nummer) i en sætning, der ikke er fra "som affattet ved" eller "som ændret ved", heller ikke den næste i rækken (GENNEM, GENNEM_OGSAA)."""
    egne, slut, gennem = [], 0, False
    for m in nummer.finditer(s):
        mellem, slut = s[slut:m.start()], m.end()
        gennem = bool(GENNEM.search(mellem) or gennem and GENNEM_OGSAA.fullmatch(mellem))
        egne += [] if gennem else [(mellem, m)]
    return egne


def ophaevede(afsnit: list[tuple[str | None, str]], nummer: re.Pattern, verbum: str = r"ophæve[sr]") -> list[tuple]:
    """(henvisning, sætning, paragraf, paragraffens tekst, linjen før opregningen eller "") for hver henvisning (nummer: et mønster for nummer og dato) i en forskrifts ophævelsesbestemmelser:
    "... nr. X af <dato> ... ophæves", "Bekendtgørelsen ophæver ... nr. X af <dato>" eller et punkt under "... ophæves ...:". Ikke en ophævelse: en bemyndigelse ("kan" før henvisningen), en delvis ophævelse (bortset fra, med undtagelse af, enkelte paragraffer, også efter henvisningen: "I lov nr. X ... ophæves § 5"), en ledsætning, der henviser til selve ophævelsen
    ("bestemmelserne i lov nr. X ..., der ophæves ved § 5": § 5 siger, om det er hele loven, og læses for sig), et nummer
    fra "som affattet ved" eller "som ændret ved" (også de næste i rækken: "som ændret ved bekendtgørelse nr. X af <dato> og bekendtgørelse nr. Y af <dato>"), regler, der "forbliver i kraft, indtil de ophæves", og linjen "I lov nr. … foretages følgende ændringer". verbum: de ord, der tæller som ophævelse."""
    ud, ophaeve = [], re.compile(rf"\b(?:{verbum})\b")
    skel = re.compile(nummer.pattern + rf"|{ophaeve.pattern}|\bsamt\b|:|;", re.IGNORECASE)
    for s, linje_, intro, par, tekst in punktsaetninger(afsnit):
        liste = "ophæves" not in s and LISTE.search(intro) and re.match(r"\d+\)", linje_)
        if not (ophaeve.search(s) or liste) or UNDTAGEN.search(s) or "forbliver i kraft" in ophaeve.split(intro if liste else s)[0] or INDLEDT.search(s) or re.search(r"\bkan ophæves\b", s):
            continue
        egne = [m for _, m in egne_henvisninger(s, nummer)]
        for m, naeste in zip(egne, [*egne[1:], None]):
            pre, efter = s[:m.start()], s[m.end():naeste.start() if naeste else None]
            led = skel.split(pre)[-1]
            delvis_ = DELVIS.search(led) or DELVIS_EFTER.search(efter)
            if not re.search(r"\bkan\b", pre + (intro if liste else "")) and not delvis_ and not OPHAEVES_VED.match(s, m.end()):
                ud.append((m, s, par, tekst, intro if liste else ""))
    return ud


def afloeser(gammel: dict, kandidat: dict, afsnit: list[tuple[str | None, str]]) -> dict | str:
    """Afløserfeltet til den gamle lov, når kandidatens egen tekst (afsnit: tekst.afsnit) har en ophævelsesbestemmelse, der nævner den med
    nummer og dato: "Lov nr. X af <dato> ... ophæves", "Lov om ..., jf. lovbekendtgørelse nr. X af <dato>, ophæves" eller et punkt under
    "... ophæves ...:". Ikke en ophævelse: en bemyndigelse (kan), en delvis ophævelse (bortset fra, med undtagelse af, enkelte paragraffer) og et
    nummer fra "som affattet ved" eller "som ændret ved" (ophaevede). En lovbekendtgørelse gentager bestemmelser fra de love, der har ændret den, så kun
    en hovedlov (type lov) kan være afløser, og ikke en ren ophævelseslov ("Lov om ophævelse af ..."). bevarer_regler er den sætning, der lader
    regler fastsat efter den gamle lov forblive i kraft. Returnerer "uden-tekst" uden afsnit og ellers "afvist", når ingen bestemmelse holder."""
    if not afsnit:
        return "uden-tekst"
    if kandidat["type"] != "lov" or kandidat["navn"].startswith("Lov om ophævelse af"):
        return "afvist"
    nr, dag = gammel["id"].split("-")[2], gammel["datoer"].get("udstedt")
    nyt = lambda m: m[2] == nr and f"{m[5]}-{X.MONTHS[m[4].lower()]:02d}-{int(m[3]):02d}" == dag and {"lov": "lov"}.get(m[1].lower(), "lovbekendtgørelse") == gammel["type"]
    fund = next((x[1:] for x in ophaevede(afsnit, LOVNR) if nyt(x[0])), None)
    if not fund:
        return "afvist"
    bevar = next((s for s, *_ in punktsaetninger(afsnit) if BEVAR.search(s) and any(nyt(m) for m in LOVNR.finditer(s))), None)
    if not bevar:
        bevar = next((s for p, t in afsnit if p == fund[1] for s in SAETNING.split(" ".join(t.split())) if BEVAR.search(s)), None)
    return {"vaerdi": kandidat["id"], "ophaevelse": fund[0], "paragraf": fund[1], "paragraf_tekst": fund[2], "kilder": kandidat["kilder"][:1], "sikkerhed": "verificeret",
            "metode": "ophaevelsesbestemmelse", "bevarer_regler": bevar}


NUMMER = re.compile(r"(?:\bnr\.?\s*(\d+)\.?|\b(?:vejledning|cirkulære|cirkulæreskrivelse|skrivelse|BL \d+-\d+, \d+\. udgave))\s+af\s+(?:(?:den\s+)?(\d{1,2})\.?\s*(" + "|".join(X.MONTHS)
                    + r")\s+(\d{4})|(\d{1,2})/(\d{1,2})/(\d{4}))", re.IGNORECASE)
AFLOEST = r"ophæve[sr]|bortfalder|erstatter|afløser"
OPHAEVES_DEN = re.compile(rf"\bophæves (?:med virkning )?(?:fra (?:og med )?|pr\. )?{DAG}|^(?:Stk\. \d+\. )?(?:Med virkning )?(?:[Ff]ra (?:og med )?|[Pp]r\. )?[Dd]en (\d{{1,2}})\. ({'|'.join(X.MONTHS)}) (\d{{4}}) ophæves"
                          rf"|\bbortfalder, da \w+ {DAG} erstattes\b")
EGENVIRKNING = re.compile(rf"\b(?:Ophævelsen|Vejledningen|Cirkulæret|Cirkulæreskrivelsen|Skrivelsen|Denne (?:vejledning|cirkulæreskrivelse|skrivelse|BL)|Dette cirkulære)\b"
                          rf"(?:(?!\b(?:der|som|ikke)\b|[,§]).)*?\b(?:har virkning|gældende|gælder|finder anvendelse) fra(?: og med)? {DAG}")
NYUDSTEDT = datetime.timedelta(180)
EGET_EMNE = re.compile(r"\b(?:denne|dette|ikrafttræde(?:n|lsen|lsestidspunktet)(?! af)|(?:cirkulæreskrivelse|bekendtgørelse|lov|anordning|vejledning|skrivelse|bestemmelse|cirkulære|regulativ|regler|reglement)(?:n|en|et|t|ne|rne|ns|ens|ets|ts)?)\b", re.IGNORECASE)
ANDEN_DAG = re.compile(rf"\bophæves\b.*(?:{DAG}|\budgangen af\b|\bnår\b|\btidspunkt)")


def forskriftsdag(xml: str, paragraf: str | None, bekendtgjort: str | None = None, sat: str | None = None, sat_par: str | None = None) -> str | None:
    """Den ene dag, en bestemmelse i paragraf træder i kraft efter forskriftens egne ikrafttrædelsesled (ikraftled): leddene for hele forskriften og dem, der nævner paragraffen. Et led, der nævner
    paragraffen uden stykke eller nummer ("Loven træder i kraft den 1. januar 2027, jf. dog stk. 2. … § 31 træder i kraft den 1. juli 2028"), går forud for de andre. None, når dagen ikke kan
    læses: intet led, et led uden dag (ministeren fastsætter den, og hverken sat, for hele forskriften, eller sat_par, for paragraffen, giver den), to forskellige dage, eller en senere virkningsdato. Et led uden dag om noget andet end forskriften
    ("senest samtidig med, at arbejdsfordelingen træder i kraft") tæller ikke (EGET_EMNE)."""
    nr = re.findall(r"\d+", paragraf or "")[:1]
    led = [((sat_par if "§" in e else sat) if minister else d, virkning, e) for e, d, minister, virkning in ikraftled(xml, bekendtgjort)
           if (nr and naevner(e, nr[0], "") if "§" in e else d or EGET_EMNE.search(e))]
    led = [x for x in led if "§" in x[2] and not re.search(rf"\b{nr[0]}, (?:stk|nr)\.", x[2])] or led
    dage, virkninger = ({d for d, v, _ in led if v is virkning} for virkning in (False, True))
    dag = next(iter(dage)) if len(dage) == 1 else None
    return dag if dag and all(v and v <= dag for v in virkninger) else None


def henvist_dag(m: re.Match) -> str:
    """Datoen i en henvisning (NUMMER)."""
    return f"{m[4]}-{X.MONTHS[m[3].lower()]:02d}-{int(m[2]):02d}" if m[4] else f"{m[7]}-{int(m[6]):02d}-{int(m[5]):02d}"


def ophaevelsesdag(xml: str, ordlyd: str, paragraf: str | None, bekendtgjort: str | None = None, sat: str | None = None, sat_par: str | None = None) -> str | None:
    """Den dag, en ophævelsesbestemmelse (ordlyd: sætningen, med linjen før opregningen foran, i paragraf) i forskriften xml virker fra: datoen i bestemmelsen selv ("ophæves den 1. februar 2027"),
    ellers den dag, den træder i kraft (forskriftsdag). En vejledning eller et cirkulære uden et ikrafttrædelsesled har den ene dag, det siger, at det selv eller ophævelsen har virkning fra ("Cirkulæret har
    virkning fra den 1. januar 2027", "Vejledningen er gældende fra …"; EGENVIRKNING, ikke i en forskrift med bestemmelser i paragraffer). None, når dagen ikke kan læses, også når bestemmelsen har et andet
    tidspunkt ("ophæves med udgangen af 2027")."""
    rest = " ".join(NUMMER.sub("", ordlyd).split())
    if m := OPHAEVES_DEN.search(rest):
        dag, maaned, aar = [g for g in m.groups() if g]
        return f"{aar}-{X.MONTHS[maaned]:02d}-{int(dag):02d}"
    if ANDEN_DAG.search(rest):
        return None
    egne = [s for enhed in saetninger(xml) for s in enhed]
    if paragraf or any(IKRAFT.search(s) and EGET_EMNE.search(s) for s in egne):
        return forskriftsdag(xml, paragraf, bekendtgjort, sat, sat_par)
    dage = {f"{m[3]}-{X.MONTHS[m[2]]:02d}-{int(m[1]):02d}" for s in egne for m in EGENVIRKNING.finditer(s)}
    return dage.pop() if len(dage) == 1 else None


def nummerindeks(ids: dict) -> dict:
    """{(nummer, udstedelsesdato): katalog-id} for de dokumenter uden for Folketingstidende og Ombudsmanden, der er alene om nummeret og datoen."""
    numre = collections.defaultdict(list)
    for i, d in ids.items():
        if not i.startswith(("ft-", "fob-")) and d["datoer"].get("udstedt"):
            numre[i.rsplit("-", 1)[1], d["datoer"]["udstedt"]].append(i)
    return {noegle: i[0] for noegle, i in numre.items() if len(i) == 1}


def senere_i_felterne(ids: dict, eks: dict, numre: dict) -> dict:
    """{dokument: de gældende dokumenter, der er udstedt samme dag eller senere, og som Retsinformations felter SenereAendringer eller ÆndrerI forbinder med det}. Felterne skelner ikke ophævelse fra ændring."""
    ud, nr = collections.defaultdict(set), re.compile(r"\bnr (\d+) af (\d\d)/(\d\d)/(\d{4})")
    for i, r in eks.items():
        for felt in ("SenereAendringer", "ÆndrerI") if i in ids else ():
            for m in nr.finditer(r.get(felt, "")):
                if j := numre.get((m[1], f"{m[4]}-{m[3]}-{m[2]}")):
                    x, y = (i, j) if felt == "SenereAendringer" else (j, i)
                    if x != y and ids[y]["status"]["vaerdi"] == "gældende" and ids[y]["datoer"].get("udstedt", "") >= ids[x]["datoer"].get("udstedt", ""):
                        ud[x].add(y)
    return ud


def ophaevelser_i_tekst(tekster, ids: dict, numre: dict, felter: dict, afsnit, bekendtgjort, sat: dict) -> dict:
    """{dokument: [ophævelser]} efter forskrifternes egen tekst (tekster: (id, XML)): hver henvisning med nummer og dato i en ophævelsesbestemmelse (ophaevede), når netop ét dokument i kataloget har det
    nummer og den dato (numre: nummerindeks) og ikke er udstedt efter forskriften. Tre ordlyde læses kun, når Retsinformations felter også forbinder netop ét dokument med forskriften (felter:
    senere_i_felterne): en henvisning med nummeret og året, men en forkert dag ("nr. 1399 af 29. november 2025" for den 27. november), en henvisning uden nummer ("cirkulære af 14. april 2021", "BL 9-15,
    5. udgave af 13. marts 2023") og, uden for Lovtidende, "bortfalder", "erstatter" og "afløser" (AFLOEST). En ophævelse har den ophævende forskrift (vaerdi), dagen (ophaevelsesdag, None når den ikke kan
    læses), paragraffen, bestemmelsens ordlyd (ophaevelse), de sætninger, forskriften eller paragraffen træder i kraft efter (ikrafttraeden: dem med dagen, når den er skrevet ud), og sikkerheden: sandsynlig
    uden et rigtigt nummer med dato. Fastsætter ministeren, hvornår paragraffen træder i kraft, og har en ikrafttrædelsesbekendtgørelse sat den i kraft (sat[forskrift, paragraf]: dagen, bekendtgørelsen og
    dens ordlyd), er dagen og ikrafttraeden derfra, og sat_i_kraft_ved er bekendtgørelsen. En dato i det ophævede dokuments titel ("satser pr. 1. januar 2026") er ikke ophævelsens dag. En lovbekendtgørelse gentager bestemmelser fra de love, der har ændret den, og et lovforslag og en afgørelse ophæver ikke; de læses ikke."""
    ud, forbundne = collections.defaultdict(list), collections.defaultdict(list)
    for x, senere in felter.items():
        for y in senere:
            forbundne[y].append(x)
    for y, xml in tekster:
        d, lovtidende = ids.get(y), y.startswith("lt")
        if not d or y.startswith(("ft-", "fob-")) or d["type"] in PRAKSIS or d["type"].startswith(("lovbekendtgørelse", "bekendtgørelse-af")) or "phæve" not in xml and (lovtidende or not forbundne[y]):
            continue
        dele = [*afsnit(xml), *([] if lovtidende or "<Paragraf" not in xml else afsnit(re.sub(r"(?s)<Paragraf\b.*?</Paragraf>", "", xml)))]
        for m, s, par, _, intro in ophaevede([(p, re.sub(r"[\u200b-\u200d\u2060\ufeff\u00ad]", "", t.replace("\xa0", " "))) for p, t in dele], NUMMER, *([] if lovtidende else [AFLOEST])):
            dag, ordlyd = henvist_dag(m), " ".join(f"{intro} {s}".split())
            x = numre.get((m[1], dag))
            if not x or not re.search(r"\bophæve[sr]\b", ordlyd) and x not in forbundne[y]:
                x = next(iter(naer), y) if len(naer := [i for i in forbundne[y] if (i.split("-")[1:] == [dag[:4], m[1]] if m[1] else ids[i]["datoer"].get("udstedt") == dag)]) == 1 else y
            if x != y and ids[x]["datoer"].get("udstedt", "") <= d["datoer"].get("udstedt", "") and all(o["vaerdi"] != y for o in ud[x]):
                titel = re.sub(r"^.*? om | \([^()]*\)$", "", ids[x]["navn"])
                nr = re.findall(r"\d+", par or "")[:1]
                sat_dag, sat_ved, sat_ordlyd = sat.get((y, *nr), (None, None, None))
                fra = ophaevelsesdag(xml, ordlyd.replace(titel, ""), par, bekendtgjort(y), sat.get(y), sat_dag)
                led = [e for enhed in saetninger(xml) for e in enhed if IKRAFT.search(e) and (EGET_EMNE.search(e) or nr and naevner(e, nr[0], "")) or not lovtidende and EGENVIRKNING.search(e)]
                skrevet = re.compile(rf"\b{int(fra[8:])}\.?\s*{list(X.MONTHS)[int(fra[5:7]) - 1]}\s+(?:i )?{fra[:4]}\b" if fra else r"(?!)")
                ud[x].append({"vaerdi": y, "dag": fra, "paragraf": par, "ophaevelse": ordlyd, "ikrafttraeden": ([e for e in led if skrevet.search(e)] or led)[:3],
                              "sikkerhed": "verificeret" if numre.get((m[1], dag)) == x else "sandsynlig", **({"ikrafttraeden": sat_ordlyd, "sat_i_kraft_ved": sat_ved} if fra and fra == sat_dag else {})})
    return {x: o for x, o in ud.items() if o}


def ophaevelsesfelt(x: dict, ophaevelser: list[dict], ids: dict, idag: str, egen_dag, felter: set = frozenset()) -> dict | str:
    """Statusfeltet ophaeves for et dokument, Retsinformation har markeret som historisk, fordi en forskrift ophæver det fra en dag, der ikke er kommet (idag: den dag, eksporten er hentet), eller
    "grund: enkeltheder", når dokumentet følger Retsinformations markering. ophaevelser: dem, teksterne har af dokumentet (ophaevelser_i_tekst); egen_dag(id): den dag, dokumentet selv træder i kraft,
    "" når dets tekst ikke er hentet, og None, når dagen ikke kan læses; felter: senere_i_felterne for dokumentet. Kun en gældende forskrifts ophævelse giver feltet. En forskrift, der selv er historisk,
    tæller med på to måder: er dens ophævelse trådt i kraft, er dokumentet ophævet, og er markeringen fra før den gældende forskrift, skal den ophævelse, markeringen kom af, være læst. Et dokument,
    der selv først træder i kraft senere, holdes ikke. Feltet er sandsynligt, når ophævelsen er det, og når dokumentet er nyudstedt (NYUDSTEDT), og dets egen dag ikke er læst; en lovbekendtgørelse samler kun gældende bestemmelser."""
    gyldige, markeret = [o for o in ophaevelser if ids[o["vaerdi"]]["status"]["vaerdi"] == "gældende"], x["datoer"].get("historisk_markeret")
    if sket := sorted((o["dag"], o["vaerdi"]) for o in ophaevelser if o["dag"] and o["dag"] <= idag):
        return f"ophævelsen er trådt i kraft: {sket[0][0]} ved {sket[0][1]}"
    if not gyldige:
        return f"ingen hentet gældende forskrift ophæver dokumentet med nummer og dato: {'Retsinformation nævner ' + ', '.join(sorted(felter)) if felter else 'Retsinformation nævner ingen senere gældende'}"
    if ulaest := [o["vaerdi"] for o in ophaevelser if not o["dag"]]:
        return f"ophævelsens dag kan ikke læses: {', '.join(ulaest)}"
    if not markeret or all(ids[o["vaerdi"]]["datoer"]["udstedt"] > markeret for o in ophaevelser):
        return f"markeret som historisk, før den ophævende forskrift blev udstedt: {markeret}, {', '.join(o['vaerdi'] for o in ophaevelser)}"
    egen_ = egen_dag(x["id"])
    if egen_ and egen_ > idag:
        return f"dokumentet træder først selv i kraft senere: {egen_}"
    ulaest = not egen_ and x["type"] != "lovbekendtgørelse" and x["datoer"].get("udstedt", "") > str(datetime.date.fromisoformat(idag) - NYUDSTEDT)
    o = min(gyldige, key=lambda o: o["dag"])
    return {**o, "historisk_markeret": markeret, "kilder": [ids[i]["kilder"][0] for i in (o["vaerdi"], o.get("sat_i_kraft_ved")) if i], "sikkerhed": "sandsynlig" if ulaest else o["sikkerhed"], "metode": "ophaevelsesbestemmelse"}


def hold_i_kraft(ids: dict, eks: dict, ophaevet: dict, felter: dict, idag: str, egen_dag, kaeder: list[list[str]] = ()) -> tuple[dict, dict]:
    """({dokument: statusfeltet ophaeves}, {dokument: grund}) for de dokumenter i Lovtidende, Ministerialtidende og Retsinformations øvrige samlinger, Retsinformation har markeret som historiske
    (ophaevelsesfelt). En lov med en nyere gældende lovbekendtgørelse (samme tidslinje i kaeder eller samme titel) holdes ikke: den nyere er den samme lov. En ændringsforskrift følger den forskrift, den
    ændrer efter ÆndrerI, når den er markeret samme dag som den eller tidligst den dag, den ophævende forskrift blev udstedt (Retsinformation markerer dem ikke altid samme dag), for ophævelsen nævner den sjældent; så har feltet foelger med forskriften i stedet for en ordlyd og er sandsynligt."""
    lbk, udstedt = collections.defaultdict(str), lambda i: ids[i]["datoer"].get("udstedt", "")
    noegler = {i: [n] for n, kaede in enumerate(kaeder) for i in kaede}
    loves = lambda i: [*noegler.get(i, []), titelnoegle(ids[i]["navn"])]
    for i, d in ids.items():
        if d["type"] == "lovbekendtgørelse" and d["status"]["vaerdi"] == "gældende":
            for k in loves(i):
                lbk[k] = max(lbk[k], udstedt(i))
    nyere = lambda i: ids[i]["type"] in LOVE and any(lbk.get(k, "") > udstedt(i) for k in loves(i))
    hold, grunde, konsolideret = {}, {}, "loven har en nyere gældende lovbekendtgørelse: "
    historiske = [d for i, d in ids.items() if d["status"]["vaerdi"] == "historisk" and not i.startswith(("ft-", "fob-"))]
    for d in historiske:
        u = konsolideret + "dokumentet er en ældre udgave" if nyere(d["id"]) else ophaevelsesfelt(d, ophaevet.get(d["id"], []), ids, hentedag(eks.get(d["id"]), idag), egen_dag, felter.get(d["id"], ()))
        (grunde if isinstance(u, str) else hold)[d["id"]] = u
    for d in historiske:
        i, markeret = d["id"], d["datoer"].get("historisk_markeret")
        if d.get("dokumentrolle") != "ændring" or i in hold:
            continue
        maal = [m for m in henvist(eks.get(i, {}).get("ÆndrerI"), ids) if m != i]
        if x := next((m for m in maal if m in hold and "foelger" not in hold[m] and markeret and (markeret == hold[m]["historisk_markeret"] or markeret >= udstedt(hold[m]["vaerdi"]))), None):
            if grunde[i].startswith("ophævelsen er trådt i kraft"):
                continue
            if (dag := egen_dag(i)) and dag > hentedag(eks.get(i), idag):
                grunde[i] = f"dokumentet træder først selv i kraft senere: {dag}"
                continue
            del grunde[i]
            hold[i] = {**{k: hold[x][k] for k in ("vaerdi", "dag", "kilder")}, "historisk_markeret": markeret, "foelger": x, "sikkerhed": "sandsynlig", "metode": "aendret-forskrift"}
        elif grunde[i].startswith("ingen hentet") and maal:
            grunde[i] = (konsolideret + "ændringsloven ændrer en ældre udgave" if any(map(nyere, maal)) else f"ændringsforskriften ændrer en forskrift, der også er historisk: {', '.join(maal)}"
                         if all(ids[m]["status"]["vaerdi"] == "historisk" and m not in hold for m in maal) else grunde[i])
    return hold, grunde


def foelg_afloeser(ids: dict, fund: dict) -> int:
    """Skriv afløserfeltet (fund: {gammel lov: afloeser}) og lad lovfamilien fortsætte: den gamle lovs familie (den selv eller den version,
    nyeste_version_afloeser_mangler peger på, og dens øvrige versioner) får afløserens gældende version som gaeldende_version og afloeser_fra
    (familiens nyeste version), også gennem flere afløsere i træk. Returnerer antallet af dokumenter, der har fået en gældende version."""
    hoved = lambda i: ids[i].get("nyeste_version_afloeser_mangler") or i
    videre = {hoved(o): f["vaerdi"] for o, f in fund.items()}
    medlem = collections.defaultdict(list)
    for d in ids.values():
        if d.get("nyeste_version_afloeser_mangler") in videre:
            medlem[d["nyeste_version_afloeser_mangler"]].append(d)

    def maal(s: str) -> str | None:
        for _ in range(20):
            d = ids[s]
            if d["status"]["vaerdi"] == "gældende" or d.get("gaeldende_version"):
                return d.get("gaeldende_version") or s
            if hoved(s) not in videre:
                return None
            s = videre[hoved(s)]
        return None

    for o, f in fund.items():
        ids[o]["afloeser"] = f
    flyttet = 0
    for h, s in videre.items():
        if t := maal(s):
            for d in [ids[h], *medlem[h]]:
                d.pop("afloeser_mangler", None)
                d.pop("nyeste_version_afloeser_mangler", None)
                d.update(gaeldende_version=t, afloeser_fra=h)
                flyttet += 1
    return flyttet


def lovled(ids: dict, i: str) -> str:
    """Lovfamilien, men med en lov og dens afløser som to led: paragrafnumre gælder kun inden for samme lov."""
    d = ids.get(i) or {}
    return d.get("afloeser_fra") or d.get("gaeldende_version") or d.get("nyeste_version_afloeser_mangler") or i


def nulstil_afloeser(docs: list[dict]) -> None:
    """Fjern sidste kørsels afløserfelter, så familier og afloeser regner forfra."""
    for d in docs:
        d.pop("afloeser", None)
        if h := d.pop("afloeser_fra", None):
            d.pop("gaeldende_version", None)
            d.update({"afloeser_mangler": True} if h == d["id"] else {"nyeste_version_afloeser_mangler": h})


def kandidatplan() -> list[str]:
    """Kandidatlovene fra det skrevne katalog i hente-rækkefølge: først kandidaterne til de gamle love, en gældende forskrift har hjemmel i
    (hjemmel_for til en lovfamilie uden gældende version, og love med afloeser_mangler), så resten; nyeste først inden for hver."""
    ids = {d["id"]: d for d in map(json.loads, (KAT / "retsinformation_lta.jsonl").open(encoding="utf-8"))}
    kand = kandidater(ids, {nid(r["EliUrl"]): r for r in map(json.loads, (EKS / "lta.jsonl").open(encoding="utf-8"))})
    brugt = {d["id"] for d in ids.values() if d.get("afloeser_mangler")}
    for e in map(json.loads, (KAT / "kanter.jsonl").open(encoding="utf-8")):
        if e["type"] == "hjemmel_for" and e["from"] in kand and not e.get("gaeldende_version") and ids.get(e["to"], {}).get("status", {}).get("vaerdi") == "gældende":
            brugt |= {e["from"], ids[e["from"]].get("nyeste_version_afloeser_mangler")}
    foerst = sorted({c for g in brugt & kand.keys() for c in kand[g]}, reverse=True)
    return foerst + sorted({c for k in kand.values() for c in k} - set(foerst), reverse=True)


def klassificer(docs: list[dict], foraeldre: dict, eks: dict, reg: dict, svar: dict, idag: str) -> list[dict]:
    """Sæt ministerium fra Retsinformations ressortfelt på alle gældende dokumenter, hvor feltet med sikkerhed er aktuelt, også når en
    klassifikation siger noget andet. Giv derefter gældende dokumenter uden klassifikation ministerium og retsområde fra forældre og svar;
    returnér dem, der stadig mangler noget."""
    ids = {d["id"]: d for d in docs}
    ministerier = {n["navn"]: n["id"] for n in reg["nodes"] if n["type"] == "ministerium" and n.get("status") == "aktiv"}
    for d in docs:
        felt = P.ressort({"Status": "Valid", "Ministry": eks.get(d["id"], {}).get("Ressort"), "DiesSigni": d["datoer"].get("udstedt", "")}, reg)
        if d["status"]["vaerdi"] == "gældende" and ministerier.get(felt):
            d["ministerium"] = {"vaerdi": ministerier[felt], "sikkerhed": "verificeret", "metode": "retsinformation", "pr": hentedag(eks.get(d["id"]), idag)}
    mangler = [d for d in docs if d["status"]["vaerdi"] == "gældende" and not ((d.get("ministerium") or {}).get("vaerdi") and d.get("retsomraade"))]

    def klasse(i: str) -> tuple:
        d = ids.get(i) or {}
        g = ids.get(d.get("gaeldende_version")) or {}
        return (d.get("ministerium") or g.get("ministerium") or {}).get("vaerdi"), d.get("retsomraade") or g.get("retsomraade")

    aendret = True
    while aendret:
        aendret = False
        for d in mangler:
            arv = [klasse(p) for p in foraeldre.get(d["id"], [])]
            for felt, vaerdier in (("ministerium", [m for m, _ in arv if m and m not in ("ukendt", "ingen")]), ("retsomraade", [o for _, o in arv if o])):
                if vaerdier and not d.get(felt):
                    valgt = collections.Counter(vaerdier).most_common(1)[0][0]
                    d[felt] = {"vaerdi": valgt, "sikkerhed": "sandsynlig", "metode": "arvet"} if felt == "ministerium" else valgt
                    aendret = True
    for d in mangler:
        s = svar.get(d["id"], {})
        if s.get("ministerium") in ministerier.values() and not d.get("ministerium"):
            d["ministerium"] = {"vaerdi": s["ministerium"], "sikkerhed": "sandsynlig", "metode": "haiku"}
        if s.get("retsomraade") and not d.get("retsomraade"):
            d["retsomraade"] = s["retsomraade"]
    return [d for d in mangler if not (d.get("ministerium") and d.get("retsomraade"))]


def daekning(docs: list[dict], kanter: list[dict], med: set) -> dict:
    """Dashboardets tal pr. retsområde for gældende dokumenter: dokumenttal og de fem målte lag. Lagene tæller kun danske hoveddokumenter;
    med er de forskrifter, der har en hjemmel_for-kant."""
    lov = {e["from"] for e in kanter if e["type"] == "henviser_til" and e["to"].startswith("lta-") and e.get("beskrivelse", "").startswith("nævner loven")}
    tal = collections.defaultdict(collections.Counter)
    for d in docs:
        if d["status"]["vaerdi"] != "gældende":
            continue
        c = tal[d.get("retsomraade") or "ikke-klassificeret"]
        c["gaeldende_alle"] += 1
        if d.get("territorium") != "DK":
            c["gl_fo"] += 1
        elif d.get("dokumentrolle") != "hoved":
            c["aendring_ikraft_ophaev"] += 1
        else:
            forskrift = d["type"] in FORSKRIFTER
            c.update(gaeldende=1, udsteder=d["udstedt_af"]["vaerdi"] != "ukendt", lovhenv=d["id"] in lov, registry=bool(d.get("registry_ids")),
                     ressort=(d.get("ministerium") or {}).get("sikkerhed") in ("verificeret", "sandsynlig"), regulering=forskrift,
                     hjemmel=forskrift and d["id"] in med, love=d["type"] in ("lov", "lovbekendtgørelse", "ændringslov"))
    return tal


def dashboard(tal: dict, docs: list[dict], reg: dict) -> None:
    """Skriv katalogets tal i dashboard/omraader.json, maalt.json og fremdrift.json; de vurderede lag og manglerne røres ikke."""
    dash = L / "dashboard"

    def ret(navn: str, fn) -> None:
        rows = json.loads((dash / navn).read_text(encoding="utf-8"))
        for row in rows:
            fn(row)
        (dash / navn).write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")

    def lag(row: dict) -> None:
        c = tal[row["omraade"]]
        row["taeller"], row["naevner"] = c[row["lag"]], c["regulering" if row["lag"] == "hjemmel" else "gaeldende"]
        row["daekning"] = round(100 * row["taeller"] / row["naevner"]) if row["naevner"] else None

    gd = sum(c["gaeldende_alle"] for c in tal.values())
    klass = sum(bool(d.get("retsomraade")) for d in docs if d["status"]["vaerdi"] == "gældende")
    sikre = collections.Counter(n[f]["sikkerhed"] for n in reg["nodes"] for f in P.B.CLAIM_FIELDS) + collections.Counter(e["sikkerhed"] for e in reg["edges"])
    mangler = json.loads((dash / "mangler.json").read_text(encoding="utf-8"))
    nyt = {"katalog_dokumenter": (len(docs), None), "katalog_gaeldende": (gd, len(docs)), "normative_dk": (sum(c["gaeldende"] for c in tal.values()), gd),
           "klassificeret": (klass, gd), "klassificeret_pct": (round(100 * klass / gd), 100), "registry_noder": (len(reg["nodes"]), None),
           "registry_verificeret_pct": (round(100 * sikre["verificeret"] / sum(sikre.values())), 100),
           "mangler_loest": (sum(m["status"] != "åben" for m in mangler), len(mangler))}
    ret("omraader.json", lambda row: row.update({k: tal[row["omraade"]][k] for k in ("gaeldende", "gaeldende_alle", "gl_fo", "aendring_ikraft_ophaev", "love", "regulering")}))
    ret("maalt.json", lag)
    ret("fremdrift.json", lambda row: row.update(zip(("vaerdi", "total"), nyt.get(row["metric"], (row["vaerdi"], row["total"])))))


def katalog() -> dict:
    idag = (EKS / "hentet").read_text(encoding="utf-8").strip()
    eks = {nid(r["EliUrl"]): r for s in ("lta", *ANDRE) for r in map(json.loads, (EKS / f"{s}.jsonl").open(encoding="utf-8"))}
    docs = [d for d in map(json.loads, (KAT / "retsinformation_lta.jsonl").open(encoding="utf-8")) if "seed_fil" in d]
    stats = collections.Counter(katalog_foer=len(docs))
    foer_historisk = {d["id"] for s in ("lta", *ANDRE) if (KAT / f"retsinformation_{s}.jsonl").exists() for d in map(json.loads, (KAT / f"retsinformation_{s}.jsonl").open(encoding="utf-8")) if d["status"]["vaerdi"] == "historisk"}
    blev_historisk = set()
    for d in docs:
        r = eks.get(d["id"])
        if r is None:
            stats["uden for eksporten"] += 1
            continue
        ny = "historisk" if r.get("Historisk") == "True" else "gældende"
        if ny != d["status"]["vaerdi"]:
            stats[f"status {d['status']['vaerdi']} → {ny}"] += 1
            blev_historisk |= {d["id"]} if ny == "historisk" else set()
            d["datoer"].pop("historisk_markeret", None)
            if ny == "historisk" and dato(r.get("HistoriskDato")):
                d["datoer"]["historisk_markeret"] = dato(r["HistoriskDato"])
        d["status"] = {**{k: v for k, v in d["status"].items() if k != "ophaeves"}, "vaerdi": ny, "pr": hentedag(r, idag)}
    kendte = {d["id"] for d in docs}
    fra_eksport = [post(r, idag) for i, r in sorted(eks.items()) if i not in kendte]
    nye = [d for d in fra_eksport if d["id"].startswith("lta-")]
    andre = [d for d in fra_eksport if not d["id"].startswith("lta-")]
    stats["nye med ukendt type (udeladt)"] = sum(d["type"] == "ukendt" for d in nye)
    nye = [d for d in nye if d["type"] != "ukendt"]
    stats["nye dokumenter"] = len(nye)
    stats["heraf gældende"] = sum(d["status"]["vaerdi"] == "gældende" for d in nye)
    docs += nye
    alle = andre + docs
    ids = {d["id"]: d for d in alle}
    accession = {d["identifikatorer"].get("accession"): d["id"] for d in alle}
    T, titler, laest_xml = modul("tekst", HERE / "tekst.py"), collections.defaultdict(list), {}
    raa = lambda c: T.gzip.decompress(T.sti(c).read_bytes()).decode("utf-8", "replace") if T.sti(c).exists() else None
    laes = lambda c: laest_xml[c] if c in laest_xml else laest_xml.setdefault(c, raa(c))
    bekendtgjort = lambda a: dato(eks.get(a, {}).get("BekendtgørelsesDato")) or ids[a]["datoer"].get("udstedt")
    familie = lambda i: ids[i].get("gaeldende_version") or ids[i].get("nyeste_version_afloeser_mangler") or i
    tls = [r["tidslinje"] for r in tidslinjer()]
    tekstfil = KAT / "tekst.jsonl"
    hentet = [t for t in map(json.loads, tekstfil.open(encoding="utf-8")) if t["id"] in ids] if tekstfil.exists() else []
    udstedt = lambda i: ids[i]["datoer"].get("udstedt", "")
    underskrevet = {t["id"]: t["underskrevet_af"] for t in hentet if t.get("underskrevet_af") not in (None, "x")}
    for d in alle:
        if d["type"] in UNDERSKREVNE and d["id"] in underskrevet:
            d["udstedt_af"] = {**d["udstedt_af"], "vaerdi": underskrevet[d["id"]], "metode": UNDERSKRIFT, "sikkerhed": "verificeret"}
        if d["id"] in eks:
            d.pop("administrerende_myndighed", None)
            if myndighed := eks[d["id"]].get("AdministrerendeMyndighed"):
                d["administrerende_myndighed"] = myndighed
    kaeder = [lovversioner(tl) for tl in tls]

    def satte() -> dict:
        ud = {}
        for t in hentet:
            if ids[t["id"]].get("dokumentrolle") == "ikrafttræden" and ids[t["id"]]["status"]["vaerdi"] == "gældende" and (x := laes(t["id"])):
                for noegle, dag in sat_i_kraft(x, bekendtgjort(t["id"])).items():
                    b, dato_, *par = noegle.split("|")
                    if b in ids and udstedt(b) == dato_:
                        ordlyd = [s for e in saetninger(x) for s in e if SAT.fullmatch(s) or IKRAFT.search(s)]
                        ud.update({(v, *par): (dag, t["id"], ordlyd) for v in next((k for k in kaeder if b in k), [b])} if par else {b: dag})
        return ud

    numre, sat = nummerindeks(ids), satte()
    felter = senere_i_felterne(ids, eks, numre)
    ophaevet = ophaevelser_i_tekst(((t["id"], raa(t["id"]) or "") for t in hentet), ids, numre, felter, T.afsnit, bekendtgjort, sat)
    egen_dag = lambda i: forskriftsdag(x, None, bekendtgjort(i), sat.get(i)) if (x := raa(i)) else ""
    hold, grunde = hold_i_kraft(ids, eks, ophaevet, felter, idag, egen_dag, kaeder)
    for i, felt in hold.items():
        ids[i]["status"].update(vaerdi="gældende", ophaeves=felt)
        ids[i]["datoer"]["historisk_markeret"] = felt["historisk_markeret"]
    stats["status gældende → historisk"] -= len(blev_historisk & hold.keys())
    blev_historisk -= hold.keys()
    stats["historiske hos Retsinformation, men i kraft, fordi ophævelsen først virker efter statusdagen (status.ophaeves)"] = {
        "antal": len(hold), "heraf ændringsforskrifter, der følger den forskrift, de ændrer": sum("foelger" in h for h in hold.values()), "heraf historiske i kataloget før": len(hold.keys() & foer_historisk),
        "dokumenter": {i: f"{h['dag']} ved {h['vaerdi']}" for i, h in sorted(hold.items())}}
    blev = {i: g for i, g in sorted(grunde.items()) if i not in foer_historisk}
    stats["blev historiske i kataloget (eller kom til som historiske) og følger Retsinformations markering"] = {
        "antal": len(blev), "grunde": dict(collections.Counter(g.split(":")[0] for g in blev.values())), "dokumenter": blev}
    nyligt = str(datetime.date.fromisoformat(idag) - NYUDSTEDT)
    uhentet = {i: ys for i in sorted(grunde) if ids[i]["datoer"].get("historisk_markeret", "") > nyligt and (ys := sorted(y for y in felter.get(i, ()) if not T.sti(y).exists()))}
    stats["historiske, markeret det seneste halve år, hvor en senere gældende forskrift ikke er hentet, uanset kataloget før"] = {"antal": len(uhentet), "dokumenter": uhentet}
    nulstil_afloeser(docs)
    for i in hold:
        ids[i].pop("afloeser_mangler", None)
    ompeg = familier(docs, blev_historisk, kaeder)
    stats["lovfamilier flyttet til ny gældende version"] = len(ompeg)
    stats["love samlet efter Retsinformations tidslinje"] = sum(d.get("familie_metode") == "tidslinje" for d in docs)
    fund, udfald = {}, collections.Counter()
    oprydning = {tuple(r.split("\t")[:2]) for r in OPRYDNING.read_text(encoding="utf-8").splitlines()[1:]}
    for o, cs in kandidater(ids, eks).items():
        u = [afloeser(ids[o], ids[c], T.afsnit(T.gzip.decompress(T.sti(c).read_bytes()).decode("utf-8", "replace"))) if T.sti(c).exists() else "ikke-hentet" for c in cs]
        bek = [x for x in u if isinstance(x, dict)]
        ok = sorted((x for x in bek if (o, x["vaerdi"]) not in oprydning), key=lambda x: ids[x["vaerdi"]]["datoer"].get("udstedt", ""))
        fund.update({o: ok[0]} if ok else {})
        udfald["bekræftet" if ok else "oprydning" if bek else "ikke-hentet" if "ikke-hentet" in u else "uden-tekst" if "uden-tekst" in u else "afvist"] += 1
        udfald["flere bekræftede"] += len(ok) > 1
    stats["love med afløserkandidater"] = dict(udfald)
    stats["dokumenter ført videre til afløserens gældende version"] = foelg_afloeser(ids, fund)
    gamle, navnetal = ret_navnekanter([e for e in map(json.loads, (KAT / "kanter.jsonl").open(encoding="utf-8")) if e.get("metode") not in (METODE, PRAEAMBEL, FODNOTE, XMLTEKST, BESTEMMELSE, *UDEN_FELT)],
                                    ids, eks, raa, bekendtgjort)
    stats["henvisninger ved navn"] = dict(navnetal)
    for e in gamle:
        if e.get("metode") == TITELMATCH:
            titler[e["from"]].append(e["to"])
    stats["ændrede dokumenter (aendrer)"] = dict(ret_aendrer(docs, titler, eks, ids, laes))
    ophaevere = kun_ophaevet_af(ophaevet, ids, raa)
    for d in docs:
        d.pop("kun_ophaever", None)
        if kun := [m for m in d.get("aendrer", []) if d["id"] in ophaevere.get(m, ())]:
            d["kun_ophaever"] = kun
    stats["heraf dokumenter, forskriften kun ophæver (kun_ophaever)"] = sum(len(d.get("kun_ophaever", [])) for d in docs)

    hjemmel = {i: [accession[a] for a in r.get("HjemmelVedroerer", "").split(",") if a in accession and accession[a] != i] for i, r in eks.items() if i in ids}
    versioner = collections.defaultdict(list)
    for d in docs:
        if d["type"] in LOVE and d["dokumentrolle"] == "hoved":
            versioner[titelnoegle(d["navn"])].append(d)

    def forgaenger(d: dict) -> list[str]:
        aeldre = [v for v in versioner[titelnoegle(d["navn"])] if v["datoer"].get("udstedt", "") < d["datoer"].get("udstedt", "")] if d["type"] in LOVE else []
        return [max(aeldre, key=lambda v: v["datoer"]["udstedt"])["id"]] if aeldre else []

    kob = lovkobling(andre, [d for d in docs if d["type"] in ("lov", "ændringslov") and d["datoer"].get("udstedt")])
    sag = collections.defaultdict(list)
    for i, lov in kob.items():
        ids[i]["lov"] = lov
        sag[ids[i]["lovforslag"]].append(lov)
    stats["lovforslag koblet til lov"] = len(sag)
    foraeldre = {d["id"]: [*hjemmel.get(d["id"], []), *(d.get("aendrer", []) if d.get("dokumentrolle") != "hoved" else []), *forgaenger(d), *sag.get(d.get("lovforslag"), [])] for d in nye + andre}
    reg = P.yaml.load(P.REG.read_text(encoding="utf-8"), Loader=P.yaml.CSafeLoader)
    svarfil = EKS / "klassifikation.json"
    omraader = {o["omraade"] for o in json.loads((L / "dashboard" / "omraader.json").read_text(encoding="utf-8"))}
    svar = json.loads(svarfil.read_text(encoding="utf-8")) if svarfil.exists() else {}
    foer = {d["id"]: (d.get("ministerium") or {}).get("vaerdi") for d in alle}
    rest = [d for d in klassificer(alle, foraeldre, eks, reg, {i: {**v, "retsomraade": v.get("retsomraade") if v.get("retsomraade") in omraader else None} for i, v in svar.items()}, idag) if d["id"].startswith("lta-")]
    stats["gældende uden fuld klassifikation"] = len(rest)
    ri = {d["id"] for d in alle if d["status"]["vaerdi"] == "gældende" and (d.get("ministerium") or {}).get("metode") == "retsinformation"}
    stats["ministerium fra Retsinformations ressortfelt"] = sum(i.startswith("lta-") for i in ri)
    stats["heraf rettet fra et andet ministerium"] = sum(foer[i] not in (None, ids[i]["ministerium"]["vaerdi"]) for i in ri)
    (EKS / "klassifikation_job.json").write_text(json.dumps(
        [{"id": d["id"], "navn": d["navn"], "type": d["type"], "ressortfelt": eks.get(d["id"], {}).get("Ressort"), "myndighed": eks.get(d["id"], {}).get("AdministrerendeMyndighed"),
          "ministerium": (d.get("ministerium") or {}).get("vaerdi"), "retsomraade": d.get("retsomraade")} for d in rest], ensure_ascii=False, indent=1), encoding="utf-8")

    kanter = [titelkant(e, ids, eks) for e in gamle if not (e["type"] == "ressortansvar" and (e["to"] in ri or ids.get(e["to"], {}).get("status", {}).get("vaerdi") == "historisk"))]
    for e in kanter:
        if e["type"] == "henviser_til" and (e.get("gaeldende_version") or e["to"]) in ompeg:
            e["gaeldende_version"] = ompeg[e.get("gaeldende_version") or e["to"]]
        if (ids.get(e["to"], {}).get("familie_metode") == "tidslinje" or "afloeser_fra" in ids.get(e["to"], {})) and e["type"] == "henviser_til":
            for k in ("gaeldende_version", "nyeste_version_afloeser_mangler"):
                e.pop(k, None)
                if ids[e["to"]].get(k):
                    e[k] = ids[e["to"]][k]
    aendrer = [t["id"] for t in hentet if t.get("indsat") and t["id"].startswith("lta-") and ids[t["id"]]["status"]["vaerdi"] == "gældende"]
    sat = satte()
    stats["love sat i kraft i deres helhed ved en hentet ikrafttrædelsesbekendtgørelse"] = {b: dag for b, dag in sat.items() if isinstance(b, str)}
    traadt = lambda a: lambda s: i_kraft(laes(a), idag, bekendtgjort(a), s, sat.get(a))
    kraft, ikke_kraft = set(), set()
    for a in aendrer:
        hver, gaelder = indsat(laes(a)), indsat(laes(a), traadt(a))
        kraft |= {(a, b, felt) for b, felt, _ in gaelder}
        ikke_kraft |= {a} if len(gaelder) < len(hver) else set()
    ny = affattet(hentet, ids, kraft)
    stats["forskrifter med indledning affattet ved en ændringsforskrift"] = len(ny["praeambel"])
    stats["forskrifter med titelfodnote affattet ved en ændringsforskrift"] = len(ny["noter"])
    dele, egne, delfejl = {"praeambel": {}, "noter": {}}, set(), set()
    tidslinje_for = {i: tl for tl in tls for i in lovversioner(tl)}
    senere_til = lambda i: senere_aendret(udstedt(i), tidslinje_for.get(i), eks.get(i, {}).get("SenereAendringer"), ids, ophaevere.get(i, frozenset()))
    udstedt_tekst = {t["id"]: {"praeambel": t.get("praeambel", ""), "noter": t.get("noter", [])[:t.get("n_titelnoter", 0)]} for t in hentet if t["id"].startswith("lta-") and ids[t["id"]]["status"]["vaerdi"] == "gældende"}
    for b in sorted(udstedt_tekst.keys() | ny["praeambel"].keys() | ny["noter"].keys()):
        laest, fejl = delvis(b, ids, senere_til(b), ny, udstedt_tekst.get(b, {}), laes, idag, bekendtgjort, sat.get)
        delfejl |= fejl
        for felt, (a, ved, tekst) in laest.items():
            dele[felt][b], ny[felt][b] = ved, (a or ved[0], tekst)
            egne |= set() if a else {(felt, b)}
    for d in docs:
        d.pop("titelfodnote_affattet_ved", None)
        d.pop("foraeldede_kanter", None)
    for b, (a, _) in ny["noter"].items():
        ids[b]["titelfodnote_affattet_ved"] = a
    stats["forskrifter med en senere ændring af en del af indledningen læst ind"] = dele["praeambel"]
    stats["forskrifter med en senere ændring af en del af titelfodnoten læst ind"] = dele["noter"]
    stats["senere ændringer af en del af en indledning eller titelfodnote, der ikke kan læses eller ikke er trådt i kraft"] = sorted(delfejl)
    stats["ændringsforskrifter med ny indledning eller titelfodnote, der ikke kan læses som trådt i kraft"] = sorted(ikke_kraft)
    stats["nye indledninger og titelfodnoter, der ikke er læst, fordi ændringsforskriften daterer forskriften forkert"] = {"antal": len(ny["fejldateret"]), "ændringer": ny["fejldateret"]}
    praeambel = {**{t["id"]: t["praeambel"] for t in hentet if "praeambel" in t}, **{b: x for b, (_, x) in ny["praeambel"].items()}}
    findes = {(e["from"], e["type"], e["to"]) for e in kanter}
    for i in sorted(hjemmel):
        if ids[i]["type"] in FORSKRIFTER or not i.startswith("lta-"):
            citeret = [(c, b) for c, b in P.praeambelhjemmel(praeambel.get(i, "")) if c in ids and c != i and c not in fejlcitat(praeambel.get(i, ""), ids)]
            love, ved = list(dict.fromkeys(hjemmel[i])), [ids[a] for a in dict.fromkeys((ny["praeambel"][i][0], *dele["praeambel"].get(i, [])))] if i in ny["praeambel"] else None
            kanter += [hjemmelkant(ids[i], ids[lov], [x for x in citeret if lovled(ids, x[0]) == lovled(ids, lov)], ved) for lov in love]
            stats["præamblens henvisninger"] += len(citeret)
            stats["hjemmelsfeltets dokumenter uden for præamblen"] += sum(all(familie(c) != familie(lov) for c, _ in citeret) for lov in love) if citeret else 0
            stats["forskrifter med læst præambel"] += bool(citeret)
            stats["præamblens henvisninger genfundet i hjemmelsfeltet"] += sum(any(familie(c) == familie(lov) for lov in love) for c, _ in citeret)
            kun = collections.defaultdict(list)
            for c, b in citeret:
                if (c, "hjemmel_for", i) not in findes and all(lovled(ids, c) != lovled(ids, lov) for lov in love):
                    kun[c] += b
            kanter += [praeambelkant(ids[i], ids[c], b, ved, ("praeambel", i) in egne) for c, b in kun.items()]
    stats["hjemmel_for med bestemmelser"] = sum("from_bestemmelse" in e for e in kanter)
    stats["heraf kun fra præamblen"] = sum(e.get("metode") == PRAEAMBEL for e in kanter)
    for d in andre:
        love = [d["lov"]] if "lov" in d else [] if d["type"] == "lovforslag-som-vedtaget" else sag.get(d.get("lovforslag"), [])
        kanter += [{"from": d["id"], "type": "henviser_til", "to": lov, "beskrivelse": "forarbejde til loven (koblet på den vedtagne teksts titel og dato)",
                    "kilder": d["kilder"], "sikkerhed": "sandsynlig", "metode": METODE} for lov in dict.fromkeys(love)]
    laest = {t["id"] for t in hentet if t.get("n_tegn") and t["id"].startswith("lta-")} | set(ny["noter"])
    stats["implementerer_EU fra samforekomst fjernet (fodnoten er læst)"] = sum(e.get("metode") == SAMFOREKOMST and e["from"] in laest for e in kanter)
    kanter = [{**e, "sikkerhed": "ukendt"} if e.get("metode") == SAMFOREKOMST else e for e in kanter if not (e.get("metode") == SAMFOREKOMST and e["from"] in laest)]
    findes = {(e["from"], e["type"], e["to"]) for e in kanter}
    stats["henviser_til udeladt: teksten kalder nummeret en lov, og dokumentet er en anden forskrift"] = []
    for t in [*hentet, *({"id": b} for b in sorted(ny["noter"].keys() - {t["id"] for t in hentet}))]:
        i, d = t["id"], ids[t["id"]]
        eu, fejl = fodnotekanter(t, ny["noter"].get(i)) if i.startswith("lta-") else ({}, [])
        stats["implementerer_EU udeladt som kendt fejl i fodnotens ordlyd (FORKERT_FODNOTE)"] += len(fejl)
        for eid, a in eu.items():
            if (i, "implementerer_EU", eid) not in findes:
                kanter.append(fodnotekant(d, eid, [ids[x] for x in dict.fromkeys((a, *dele["noter"].get(i, [])))] if a else None, ("noter", i) in egne))
        for noegle, n in (t.get("naevner") or {}).items() if not d.get("n_paragraffer") else ():
            c, dag = noegle.split("|")
            if c in ids and c != i and ids[c]["datoer"].get("udstedt") == dag and (i, "henviser_til", c) not in findes:
                if anden_type(raa(i) or "", ids[c]):
                    stats["henviser_til udeladt: teksten kalder nummeret en lov, og dokumentet er en anden forskrift"].append(f"{i} → {c}")
                    continue
                kanter.append({"from": i, "type": "henviser_til", "to": c, "beskrivelse": f"nævner dokumentet (nr. og dato) {n} gang(e) i den hentede tekst",
                               "kilder": d["kilder"][:1], "sikkerhed": "verificeret", "metode": XMLTEKST,
                               **({"gaeldende_version": gv} if (gv := ids[c].get("gaeldende_version")) else {})})
    klager, tilsyn, _, proevelse = laeser(reg)
    navne, navneskift, uden_node, venter, undtaget = instansnavne(reg), {}, set(), set(), set()
    for t in hentet:
        hoved = t["id"].startswith("lta-") and ids[t["id"]].get("dokumentrolle") == "hoved"
        senere = senere_til(t["id"]) if hoved else []
        basis = {t["id"], *lovversioner(tidslinje_for.get(t["id"], []))}
        ordnet = sorted(senere, key=udstedt) if t.get("klage_tilsyn") or t.get("domstol") else []
        for a in ordnet:
            if a not in navneskift:
                navneskift[a] = (omdoebninger(laes(a) or "", traadt(a), navne), omdoebninger(laes(a) or "", None, navne))
        skift, v, u = gaeldende_skift(ordnet, navneskift, basis)
        venter, undtaget = venter | v, undtaget | u
        uden_node |= {f"{g} → {n} ({a} i {t['id']})" for a, klausuler in skift for _, g, n, *_ in klausuler if bool(bag_navnet(P.norm(g), navne)) != bool(bag_navnet(P.norm(n), navne))}
        led = klage_og_tilsyn(t.get("klage_tilsyn", []) if hoved else [], ids[t["id"]]["type"] in LOVE, klager, tilsyn, skift, navne)
        for til, fra, par, saetning in retsveje(t.get("domstol", []) if hoved else [], proevelse):
            foej(led, skift, navne, PROEVELSE, til, fra, par, saetning)
        kanter += [bestemmelseskant(ids[t["id"]], node, type_, udsagn, senere) for (node, type_), udsagn in led.items() if (node, type_, t["id"]) not in findes]
    rettet = list(csv.DictReader(FORAELDEDE.open(encoding="utf-8", newline=""), delimiter="\t", quoting=csv.QUOTE_NONE))
    kanter = ret_foraeldede(kanter, rettet, ids, {n["id"] for n in reg["nodes"]}, lambda a: ren(x) if (x := laes(a)) and i_kraft(x, idag, bekendtgjort(a)) else None)
    stats["forældede kanter fjernet efter listen (FORAELDEDE)"] = len(rettet)
    stats["heraf med kant fra den nye instans efter ændringsforskriftens sætning"] = sum(e.get("metode") == BESTEMMELSE and "affattet_ved" in e for e in kanter)
    stats["klageinstans fra dokumentets bestemmelser"] = sum(e.get("metode") == BESTEMMELSE and e["type"] == "klageinstans" for e in kanter)
    stats["heraf med afgørende myndighed"] = sum(e.get("metode") == BESTEMMELSE and e["type"] == "klageinstans" and "afgoerelse_af" in e for e in kanter)
    stats["tilsyn fra dokumentets bestemmelser"] = sum(e.get("metode") == BESTEMMELSE and e["type"] == "tilsyn" for e in kanter)
    stats["domstolsproevelse fra dokumentets bestemmelser"] = sum(e.get("metode") == BESTEMMELSE and e["type"] == PROEVELSE for e in kanter)
    stats["heraf klage og tilsyn fra en tekst, der siden er ændret"] = sum(e.get("metode") == BESTEMMELSE and "senere_aendret_ved" in e for e in kanter)
    stats["heraf klage og tilsyn fra et dokument, der ikke er gældende"] = sum(e.get("metode") == BESTEMMELSE and "dokumentstatus" in e for e in kanter)
    stats["heraf med en instans omdøbt overalt ved en senere ændring"] = sum("omdoebt_ved" in e for e in kanter)
    stats["heraf omdøbt i et gældende dokument"] = sum("omdoebt_ved" in e and "dokumentstatus" not in e for e in kanter)
    stats["navneskift (gennemgående eller i nævnte paragraffer) med en instans uden node"] = {"antal": len(uden_node), "navne": sorted(uden_node)}
    stats["ændringsforskrifter med navneskift, der ikke kan læses som trådt i kraft"] = sorted(venter)
    stats["ændringsforskrifter med navneskift, hvis undtagelse ikke kan læses"] = sorted(undtaget)
    stats["implementerer_EU fra fodnoter"] = sum(e.get("metode") == FODNOTE for e in kanter)
    stats["henviser_til fra hentet tekst"] = sum(e.get("metode") == XMLTEKST for e in kanter)
    euindeks(kanter, ids)
    instans = {**{k: (v, True) for k, v in ALIAS.items()}, **myndigheder(reg)}
    for d in andre:
        fra = instans.get(P.norm(eks[d["id"]].get("AdministrerendeMyndighed", ""))) if d["type"] in PRAKSIS or d["id"].startswith("fob-") else None
        if fra and (d["id"].startswith("fob-") or not anden_instans(d["navn"], fra[0], instans)):
            kanter.append(udstederkant(d, *fra))
    stats["udsteder-kanter"] = sum(e["type"] == "udsteder" for e in kanter)
    nye_ids = {d["id"] for d in nye}
    for d in alle:
        m = d.get("ministerium") or {}
        if d["status"]["vaerdi"] == "gældende" and m.get("vaerdi") and (d["id"] in ri or d["id"] in nye_ids):
            kanter += filter(None, [ressortkant(d)])
    stats["hjemmel_for fra en forskrift, der først træder i kraft efter statusdagen (gyldig_fra)"] = dater_hjemmel(kanter, ids, egen_dag, idag)
    stats["hjemmel_for-kanter"] = sum(e["type"] == "hjemmel_for" for e in kanter)
    for d in docs:
        d.pop("registry_ids", None)
    for n in reg["nodes"]:
        if n.get("katalog_id") in ids:
            ids[n["katalog_id"]].setdefault("registry_ids", []).append(n["id"])
    stats["dokumenter koblet til registry"] = sum("registry_ids" in d for d in alle)

    med = {e["to"] for e in kanter if e["type"] == "hjemmel_for"}
    kid = {n["id"]: n.get("katalog_id") for n in reg["nodes"]}
    med |= {kid[e["to"]] for e in reg["edges"] if e["type"] == "hjemmel_for" and kid.get(e["to"])}
    tal = daekning(docs, kanter, med)
    stats["gældende danske forskrifter"] = sum(c["regulering"] for c in tal.values())
    stats["heraf med hjemmel_for"] = sum(c["hjemmel"] for c in tal.values())
    dashboard(tal, docs, reg)
    (KAT / "retsinformation_lta.jsonl").write_text("".join(map(linje, docs)), encoding="utf-8")
    (KAT / "kanter.jsonl").write_text("".join(map(linje, kanter)), encoding="utf-8")
    koblet = {e["from"] if e["type"] == "henviser_til" else e["to"] for e in kanter if e.get("metode") == METODE and e["type"] in ("hjemmel_for", "henviser_til")}
    for s in ANDRE:
        ds = [d for d in andre if d["id"].startswith(s + "-")]
        gd = [d for d in ds if d["status"]["vaerdi"] == "gældende"]
        (KAT / f"retsinformation_{s}.jsonl").write_text("".join(map(linje, ds)), encoding="utf-8")
        stats[s] = {"dokumenter": len(ds), "gældende": len(gd), "gældende koblet til lovgivning": sum(d["id"] in koblet for d in gd),
                    "ministerium": dict(collections.Counter((d.get("ministerium") or {}).get("metode", "ingen") for d in gd)),
                    "med retsområde": sum(bool(d.get("retsomraade")) for d in gd), "koblet til registry": sum("registry_ids" in d for d in ds)}
    return dict(stats)


def unavngivne() -> str:
    """Navnene på de steder i klage- og tilsynssætningerne (tekst.jsonl), hvor læseren venter en instans uden at finde én, for de dokumenter, katalog læser:
    antal sætninger og dokumenter pr. navn, flest dokumenter først, og et eksempel."""
    reg = P.yaml.load(P.REG.read_text(encoding="utf-8"), Loader=P.yaml.CSafeLoader)
    hoved = {d["id"] for d in map(json.loads, (KAT / "retsinformation_lta.jsonl").open(encoding="utf-8")) if d.get("dokumentrolle") == "hoved"}
    ukendte = laeser(reg)[2]
    saetninger, dok, eks = collections.Counter(), collections.defaultdict(set), {}
    for t in map(json.loads, (KAT / "tekst.jsonl").open(encoding="utf-8")):
        for par, saetning in t.get("klage_tilsyn", []) if t["id"] in hoved else ():
            for f in ukendte(saetning):
                saetninger[f] += 1
                dok[f].add(t["id"])
                eks.setdefault(f, f"{t['id']} {par}: {saetning[:200]}")
    raekker = sorted(saetninger, key=lambda f: (-len(dok[f]), -saetninger[f], f))
    return "navn\tsætninger\tdokumenter\teksempel\n" + "".join(f"{f}\t{saetninger[f]}\t{len(dok[f])}\t{eks[f]}\n" for f in raekker)


def proevekatalog(idag: str, eksport: list[dict], xml: dict, tekster: list[dict], noder: list[dict]) -> tuple[list[dict], list[dict], dict]:
    """Kanterne, dokumenterne og reguleringskortets data (viz_kat.py) fra en hel kørsel af katalog i en midlertidig mappe: rækkerne i eksporten, der er hentet idag, de hentede tekster (xml: {id: tekst}) med deres rækker i tekst.jsonl og registry'ets noder."""
    navne = ("L", "KAT", "EKS", "TL", "OPRYDNING", "FORAELDEDE", "modul")
    gem, reg, tmp = {n: globals()[n] for n in navne}, P.REG, Path(tempfile.mkdtemp())
    T = modul("tekst", HERE / "tekst.py")
    T.XML = tmp / "xml"
    globals().update(L=tmp, KAT=tmp, EKS=tmp / "eksport", TL=tmp / "tidslinjer.jsonl", OPRYDNING=tmp / "oprydning.tsv", FORAELDEDE=tmp / "foraeldede.tsv", modul=lambda navn, sti: T)
    P.REG = tmp / "registry.yaml"
    filer = {"registry.yaml": json.dumps({"nodes": noder, "edges": []}), "oprydning.tsv": "gammel\tny\n", "foraeldede.tsv": "kant\taendret_ved\n", "kanter.jsonl": "", "eu_index.jsonl": "", "retsinformation_lta.jsonl": "",
             "tekst.jsonl": "".join(map(linje, tekster)), "eksport/hentet": idag, **{f"eksport/{s}.jsonl": "".join(linje(r) for r in eksport if nid(r["EliUrl"]).startswith(s + "-")) for s in ("lta", *ANDRE)},
             **{f"dashboard/{n}.json": "[]" for n in ("omraader", "maalt", "fremdrift", "mangler")}}
    try:
        for navn, indhold in filer.items():
            (tmp / navn).parent.mkdir(exist_ok=True)
            (tmp / navn).write_text(indhold, encoding="utf-8")
        for i, x in xml.items():
            T.sti(i).parent.mkdir(parents=True, exist_ok=True)
            T.sti(i).write_bytes(T.gzip.compress(x.encode()))
        katalog()
        kanter = [json.loads(x) for x in (tmp / "kanter.jsonl").open(encoding="utf-8")]
        docs = [json.loads(x) for f in sorted(tmp.glob("retsinformation_*.jsonl")) for x in f.open(encoding="utf-8")]
        kort = tmp / "kort"
        for mappe in (kort / "data", kort / "dk-regulering"):
            mappe.mkdir(parents=True)
        (kort / "dk-regulering" / "katalog").symlink_to(tmp)
        shutil.copy(HERE.parent / "viz_kat.py", kort)
        with contextlib.redirect_stdout(io.StringIO()):
            gem["modul"]("viz_kat", kort / "viz_kat.py")
        return kanter, docs, json.loads((kort / "data" / "viz_kat.json").read_text(encoding="utf-8"))
    finally:
        globals().update(gem)
        P.REG = reg
        shutil.rmtree(tmp)


def selftest() -> None:
    assert intervaller({"2001": 2000, "2002": 900, "2004": 2500, "2005": 100}) == [("", "2003", 2900), ("2004", "", 2600)]
    assert intervaller({}) == [] and intervaller({"1999": 5}) == [("", "", 5)]
    assert linje({"a": "æ\u2029b\x85c"}) == '{"a": "æ\\u2029b\\u0085c"}\n' and json.loads(linje({"a": "æ\u2029b"})) == {"a": "æ\u2029b"}
    csvtekst = '"Rank";"DokumentType";"Titel";"Historisk";"EliUrl"\r\n"B";"Bekendtgørelse";"Bekendtgørelse om æbler";"";"https://retsinformation.dk/eli/lta/2026/5"\r\n'
    assert raekker(csvtekst.encode("utf-16-le")) == [{"DokumentType": "Bekendtgørelse", "Titel": "Bekendtgørelse om æbler", "EliUrl": "https://retsinformation.dk/eli/lta/2026/5"}]
    global EKS, KAT
    gem, tmp, kald = (EKS, P.get, P.CACHE, P.SITEMAP), Path(tempfile.mkdtemp()), []
    EKS, P.CACHE, P.SITEMAP = tmp / "eksport", tmp / "cache", tmp / "sitemap.jsonl"
    tre_dage = (datetime.datetime.now() - datetime.timedelta(days=3)).timestamp()

    def falsk(url: str) -> tuple[str, bytes]:
        kald.append(url)
        P.CACHE.mkdir(exist_ok=True)
        f = P.CACHE / (hashlib.sha1(url.encode()).hexdigest() + ".raw")
        f.write_bytes(b"")
        os.utime(f, (tre_dage, tre_dage))
        return "ok", (csvtekst + '"A";"Bekendtgørelse";"Bekendtgørelse om pærer";"";"https://retsinformation.dk/eli/lta/2026/6"\r\n').encode("utf-16-le")

    P.get = falsk
    try:
        for args in (("lta",), ("x", "2025"), ("lta", "2025")):
            try:
                hent(*args)
                raise AssertionError(args)
            except SystemExit as ex:
                assert "eksport.py hent" in str(ex) and not kald
        EKS.mkdir()
        (EKS / "hentet").write_text("2026-11-12", encoding="utf-8")
        (EKS / "lta.jsonl").write_text(linje({"EliUrl": "https://retsinformation.dk/eli/lta/2026/5", "Historisk": "False"}) + linje({"EliUrl": "https://retsinformation.dk/eli/lta/2001/2"}), encoding="utf-8")
        assert hent("lta", "2025") == {"lta": {"nye": 1, "ajourført": 1, "uændrede": 1}} and kald == [P.RI + "/api/documentsearch/csv?ppm=1&yl=2025"]
        flettet = {r["EliUrl"][-6:]: r for r in map(json.loads, (EKS / "lta.jsonl").open(encoding="utf-8"))}
        assert flettet["2026/5"] == {"DokumentType": "Bekendtgørelse", "Titel": "Bekendtgørelse om æbler", "EliUrl": "https://retsinformation.dk/eli/lta/2026/5",
                                     "Hentet": str(datetime.date.fromtimestamp(tre_dage))}
        assert flettet["2001/2"] == {"EliUrl": "https://retsinformation.dk/eli/lta/2001/2"} and (EKS / "hentet").read_text(encoding="utf-8") == "2026-11-12"
        assert hent("lta", "2013", "2013")["lta"]["nye"] == 0 and kald[-1] == P.RI + "/api/documentsearch/csv?ppm=1&yl=2013&yh=2013"
        P.SITEMAP.write_text(json.dumps({"eli": "/eli/lta/2026/5"}) + "\n", encoding="utf-8")
        assert hent()["lta"]["eksport"] == 2 and (EKS / "hentet").read_text(encoding="utf-8") == str(datetime.date.fromtimestamp(tre_dage))
    finally:
        EKS, P.get, P.CACHE, P.SITEMAP = gem
        shutil.rmtree(tmp)
    assert post({**flettet["2026/5"], "Hentet": "2026-11-23"}, "2026-11-12")["status"]["pr"] == "2026-11-23"
    r = {"DokumentType": "Ændringsbekendtgørelse", "Titel": "Bekendtgørelse om ændring af bekendtgørelse om æbler for Grønland", "Ressort": "Æbleministeriet", "Nummer": "5",
         "DokumentId": "AB000001", "ACCN": "B20260000505", "UnderskriftDato": "20260702", "PubliceretTidspunkt": "20260704", "Historisk": "True", "HistoriskDato": "20261001",
         "GeografiskDækning": "Kun Grønland", "EliUrl": "https://retsinformation.dk/eli/lta/2026/5"}
    d = post(r, "2026-11-12")
    assert (d["id"], d["type"], d["dokumentrolle"], d["territorium"], d["status"]["vaerdi"]) == ("lta-2026-5", "ændringsbekendtgørelse", "ændring", "GL", "historisk")
    assert d["identifikatorer"]["lovtidende"] == "BEK nr. 5 af 02/07/2026" and d["datoer"] == {"udstedt": "2026-07-02", "historisk_markeret": "2026-10-01", "ri_registreret": "2026-07-04"}
    assert d["udstedt_af"] == {"vaerdi": "Æbleministeriet", "metode": METODE, "praefiks": "AB", "sikkerhed": "verificeret"} and "seed_fil" not in d
    assert post({**r, "DokumentType": "Anordningsbekendtgørelse", "GeografiskDækning": ""}, "x")["type"] == "bekendtgørelse-af-anordning"
    v = post({"DokumentType": "Cirkulære (1 sp)", "Titel": "Cirkulære om æbler", "Ressort": "Æbleministeriet", "DokumentId": "AB000002", "ACCN": "C20260990109",
              "UnderskriftDato": "20260702", "Historisk": "False", "EliUrl": "https://retsinformation.dk/eli/retsinfo/2026/9901"}, "2026-11-12")
    assert (v["id"], v["type"], v["kilder"]) == ("retsinfo-2026-9901", "cirkulære", [P.RI + "/eli/retsinfo/2026/9901"])
    assert "dokumentrolle" not in v and "lovtidende" not in v["identifikatorer"] and v["datoer"] == {"udstedt": "2026-07-02"}
    afg = post({**r, "DokumentType": "Endelig adm. afgørelse", "UnderskriftDato": "", "EliUrl": "https://retsinformation.dk/eli/mt/2001/12"}, "x")
    assert (afg["id"], afg["type"], "udstedt" in afg["datoer"]) == ("mt-2001-12", "endelig-adm-afgørelse", False)
    lov = {"id": "lta-2020-7", "gaeldende_version": "lta-2024-1031"}
    assert [(k["from"], k["type"], k["to"], k.get("gaeldende_version")) for k in (hjemmelkant(v, lov), hjemmelkant(afg, lov), hjemmelkant(d, {"id": "lta-2019-1"}))] == [
        ("lta-2020-7", "hjemmel_for", "retsinfo-2026-9901", "lta-2024-1031"), ("mt-2001-12", "henviser_til", "lta-2020-7", "lta-2024-1031"),
        ("lta-2019-1", "hjemmel_for", "lta-2026-5", None)]
    assert hjemmelkant(d, lov)["beskrivelse"].startswith("hjemmel ifølge") and hjemmelkant(afg, lov)["kilder"] == [P.RI + "/eli/mt/2001/12"]
    med = hjemmelkant(d, lov, [("lta-2010-3", ["§ 1", "§ 2"]), ("lta-2010-3", ["§ 2", "§ 4"])])
    assert (med["from_bestemmelse"], med["citeret_version"]) == (["§ 1", "§ 2", "§ 4"], "lta-2010-3") and "from_bestemmelse" not in hjemmelkant(afg, lov, [("lta-2020-7", ["§ 1"])])
    assert "citeret_version" not in hjemmelkant(d, lov, [("lta-2020-7", ["§ 1"])]) and "from_bestemmelse" not in hjemmelkant(d, lov, [])
    aendr = [{"id": "lta-2026-7", "kilder": ["k7", "x"]}, {"id": "lta-2026-8", "kilder": ["k8"]}]
    ny = hjemmelkant(d, lov, [("lta-2010-3", ["§ 1"])], aendr)
    assert (ny["kilder"], ny["affattet_ved"], ny["citeret_version"]) == ([P.RI + "/eli/lta/2026/5", "k7", "k8"], "lta-2026-7", "lta-2010-3") and list(ny)[-1] == "affattet_ved"
    assert hjemmelkant(d, lov, [], aendr)["kilder"] == [P.RI + "/eli/lta/2026/5"] and hjemmelkant(d, lov, [], aendr)["affattet_ved"] == "lta-2026-7"
    assert med["kilder"] == [P.RI + "/eli/lta/2026/5"] and "affattet_ved" not in med
    pk = praeambelkant(d, lov, ["§ 5", "§ 5", "§ 6"], aendr[:1])
    assert (pk["from"], pk["to"], pk["kilder"], pk["affattet_ved"], pk["from_bestemmelse"], pk["gaeldende_version"]) == ("lta-2020-7", "lta-2026-5", ["k7"], "lta-2026-7", ["§ 5", "§ 6"], "lta-2024-1031")
    assert pk["beskrivelse"] == "hjemmel ifølge forskriftens præambel, som en ændringsforskrift har affattet den" and praeambelkant(d, lov, ["§ 5"], aendr)["kilder"] == ["k7", "k8"]
    pk = praeambelkant(d, lov, ["§ 5"], aendr, True)
    assert (pk["kilder"], pk["affattet_ved"], pk["beskrivelse"]) == ([d["kilder"][0], "k7", "k8"], "lta-2026-7", "hjemmel ifølge forskriftens præambel, som en ændringsforskrift har ændret den")
    pk = praeambelkant(d, {"id": "lta-2019-1"}, ["§ 5"])
    assert pk["kilder"] == d["kilder"][:1] and pk["beskrivelse"] == "hjemmel ifølge forskriftens præambel" and not {"affattet_ved", "gaeldende_version"} & set(pk) and pk["metode"] == PRAEAMBEL
    assert fodnotekant(d, "eu-dir-2012-27") == {"from": "lta-2026-5", "type": "implementerer_EU", "to": "eu-dir-2012-27", "beskrivelse": "dokumentets fodnote siger, at det gennemfører retsakten",
                                                "kilder": d["kilder"][:1], "sikkerhed": "sandsynlig", "metode": FODNOTE}
    fk = fodnotekant(d, "eu-dir-2012-27", aendr)
    assert (fk["kilder"], fk["affattet_ved"], fk["beskrivelse"]) == (["k7", "k8"], "lta-2026-7", "dokumentets fodnote siger, at det gennemfører retsakten (titelfodnoten, som en ændringsforskrift har affattet den)")
    fk = fodnotekant(d, "eu-dir-2012-27", aendr[1:], True)
    assert (fk["kilder"], fk["affattet_ved"], fk["beskrivelse"]) == ([d["kilder"][0], "k8"], "lta-2026-8", "dokumentets fodnote siger, at det gennemfører retsakten (titelfodnoten, som en ændringsforskrift har ændret den)")
    ft = [post({"DokumentType": t, "Titel": n, "Nummer": nr, "UnderskriftDato": u, "EliUrl": "https://retsinformation.dk/eli/ft/" + k}, "x")
          for t, n, nr, u, k in (("Lovforslag som vedtaget", "Forslag til Lov om æbler\\n(Flere æbler)", "17 B", "20260601", "202523LB0017"),
                                 ("Lovforslag som fremsat", "Forslag til Lov om æbler og pærer", "17", "20260301", "202522L00017"),
                                 ("Lovforslag som vedtaget", "Forslag til Lov om pærer", "18", "20260601", "202523L00018"),
                                 ("Beslutningsforslag som fremsat", "Forslag til folketingsbeslutning om æbler", "17", "20260301", "20252BB00017"))]
    assert [(x["id"], x["type"], x.get("lovforslag")) for x in ft[:2]] == [("ft-202523LB0017", "lovforslag-som-vedtaget", "20252-17"), ("ft-202522L00017", "lovforslag-som-fremsat", "20252-17")]
    assert ft[0]["kilder"] == [P.RI + "/eli/ft/202523LB0017"] and "lovforslag" not in ft[3] and nid("https://retsinformation.dk/eli/lta/2026/5/") == "lta-2026-5"
    love = [{"id": i, "navn": n, "datoer": {"udstedt": u}} for i, n, u in (("l1", "Lov om æbler (Flere æbler)", "2026-06-09"), ("l2", "Lov om pærer", "2026-06-02"),
                                                                           ("l3", "Lov om pærer", "2026-06-20"), ("l4", "Lov om æbler (Flere æbler)", "2025-06-09"))]
    assert lovkobling(ft, love) == {"ft-202523LB0017": "l1"}
    udstedt = {i: {"datoer": {"udstedt": dag}} for i, dag in (("lta-2024-1031", "2024-09-06"), ("lta-2020-7", "2020-01-01"), ("lta-1979-100", "1979-03-14"))}
    assert henvist("LBK nr 1031 af 06/09/2024,VEJ nr 9139 af 25/02/2019,LOV nr 7 af 01/01/2020,CIR nr 100 af 11/06/1979", udstedt) == ["lta-2024-1031", "lta-2020-7"]
    lovene = {i: {"id": i, "navn": "Lov " + i, "type": "lov", "datoer": {"udstedt": dag}} for i, dag in (("lta-2019-928", "2019-09-04"), ("lta-2022-341", "2022-03-22"), ("lta-2010-5", "2010-01-07"), ("lta-2011-885", "2011-08-08"),
                                                                        ("lta-2024-335", "2024-04-09"), ("lta-2004-1429", "2004-12-22"))}
    lovene["lta-2024-335"]["type"] = "lovbekendtgørelse"
    aendring = lambda i, rolle="ændring": {"id": i, "navn": "Lov om ændring af lov om pærer", "type": "ændringslov", "dokumentrolle": rolle, "kilder": [i + "/xml"], "datoer": {"udstedt": f"{i[4:8]}-03-22"}}
    lbk, leje = "LBK nr 928 af 04/09/2019", "lta-2022-341"
    titler = {"lta-2022-344": ["lta-2019-928", leje, "lta-2010-5"], "lta-2022-345": [leje], "lta-2022-346": [leje], "lta-2022-347": [leje], "lta-2022-348": [leje], "lta-2012-557": ["lta-2011-885"],
              "lta-2012-558": ["lta-2011-885"], "lta-2022-351": [leje], "lta-2022-352": ["lta-2019-928", "lta-2024-335"],
              "lta-2004-1467": ["lta-2004-1429"], "lta-2022-354": [leje, "lta-2024-335"], "lta-2022-355": ["lta-2024-335"]}
    felter = {**{i: {"ÆndrerI": lbk} for i in ("lta-2022-344", "lta-2022-347", "lta-2022-348", "lta-2022-349")}, **{i: {"ÆndrerI": "LOV nr 5 af 07/01/2010"} for i in ("lta-2012-557", "lta-2012-558")},
              "lta-2022-346": {"ÆndrerI": "DSK nr 18105 af 27/11/1986"},
              "lta-2010-5": {"SenereAendringer": "LOV nr 344 af 22/03/2022"}, "lta-2022-351": {"ÆndrerI": "LBK nr 335 af 09/04/2024"}, "lta-2022-352": {"ÆndrerI": lbk + ",LBK nr 335 af 09/04/2024"},
              "lta-2022-353": {"ÆndrerI": "LBK nr 335 af 09/04/2024"},
              "lta-2004-1429": {"ACCN": "A20040142930"}, "lta-2004-1467": {"HjemmelVedroerer": "A20040142930"}, "lta-2024-335": {"ACCN": "A2"}, "lta-2022-355": {"HjemmelVedroerer": "A1,A2"}}
    paragraf2 = lambda dag: (f"<Linea><Char>I lov om finansiel virksomhed, jf. lovbekendtgørelse nr. 885 af {dag}, som ændret ved lov nr. 341 af 22. marts 2022, foretages følgende ændringer:</Char></Linea>"
                             "<AendringNyTekst><Linea><Char>I lov nr. 5 af 7. januar 2010 om pærer foretages følgende ændring:</Char></Linea></AendringNyTekst>")
    tekster = {"lta-2012-557": paragraf2("8. august 2011"), "lta-2012-558": paragraf2("9. august 2011")}
    assert aendrede(tekster["lta-2012-557"]) == {("lta-2011-885", "2011-08-08")}
    titeldocs = [{**aendring("lta-2022-344"), "aendrer": ["lta-1999-1"]}, *map(aendring, ("lta-2022-345", "lta-2022-346")), {**aendring("lta-2022-347", "ikrafttræden"), "aendrer": [leje]},
                 *map(aendring, ("lta-2022-348", "lta-2022-349", "lta-2012-557", "lta-2012-558", "lta-2022-350", "lta-2022-351", "lta-2022-352", "lta-2022-353")),
                 *(aendring(i, "ikrafttræden") for i in ("lta-2004-1467", "lta-2022-354")), {**aendring("lta-2022-355", "ikrafttræden"), "aendrer": ["lta-2024-335"]}]
    ids = {**lovene, **{d["id"]: d for d in titeldocs}}
    for _ in range(2):
        assert ret_aendrer(titeldocs, titler, felter, ids, tekster.get) == {"fra ÆndrerI": 6, "kun fra titlen": 5, "fra titlen, modsagt og udeladt": 3,
                                                                                "udstedt efter ændringsforskriften og udeladt": 3, "ikrafttrædelsesforskriftens titel": 3,
                                                                                "udstedt efter ikrafttrædelsesforskriften og udeladt": 2}
        assert [d.get("aendrer") for d in titeldocs] == [["lta-2019-928", "lta-2010-5"], [leje], [leje], [leje], ["lta-2019-928"], ["lta-2019-928"], ["lta-2011-885", "lta-2010-5"], ["lta-2010-5"], None,
                                                        [leje], ["lta-2019-928"], None, ["lta-2004-1429"], [leje], None]
    todelt = ("<Linea><Char>I lov nr. 460 af 12. juni 2009 om ændring af lov om pærer og andre love.</Char></Linea><Linea><Char>(Konsekvenser) foretages følgende ændringer:</Char></Linea>"
              "<Linea><Char>I medfør af lov nr. 5 af 7. januar 2010 fastsættes:</Char></Linea><Linea><Char>Der foretages følgende ændring:</Char></Linea>")
    assert aendrede(todelt) == {("lta-2009-460", "2009-06-12")}
    fig = {i: {"id": i, "navn": navn, "type": typ, "datoer": {"udstedt": dag}} for i, navn, typ, dag in (
        ("lta-2018-9", "Lov om figner", "lov", "2018-01-02"), ("lta-2020-9", "Bekendtgørelse af lov om figner", "lovbekendtgørelse", "2020-01-02"), ("lta-2020-8", "Bekendtgørelse om figner", "bekendtgørelse", "2020-01-02"),
        ("lta-2023-9", "Bekendtgørelse af lov om figner", "lovbekendtgørelse", "2023-01-02"))}
    figner = lambda henvisning: f"<Linea><Char>I lov om figner, jf. {henvisning}, foretages følgende ændring:</Char></Linea>"
    tekster = {"lta-2022-1": figner("lovbekendtgørelse nr. 9 af 2. januar 2020"), "lta-2022-2": figner("lov nr. 9 af 2. januar 2018"), "lta-2022-3": "<Linea><Char>Lovbekendtgørelse nr. 9 af 2. januar 2020 ophæves.</Char></Linea>",
               "lta-2022-5": "<Titel>Kun metadata</Titel>"}
    figdocs = [aendring(f"lta-2022-{n}") for n in range(1, 7)]
    figdocs[5]["navn"] = "Lov om ændring af lov om pærer og om ophævelse af lov om figner"
    felter_fig = {"lta-2022-1": {"ÆndrerI": "BEK nr 8 af 02/01/2020"}, **{m: {"SenereAendringer": ",".join(f"LOV nr {n} af 22/03/2022" for n in range(1, 7))} for m in ("lta-2020-9", "lta-2023-9")},
                  "lta-2020-8": {"SenereAendringer": "LOV nr 1 af 22/03/2022"}}
    for _ in range(2):
        assert ret_aendrer(figdocs, {}, felter_fig, fig | {d["id"]: d for d in figdocs}, tekster.get) == {"fra ÆndrerI": 1, "kun fra titlen": 0, "fra titlen, modsagt og udeladt": 0, "udstedt efter ændringsforskriften og udeladt": 0,
                                                                                                          "kun fra SenereAendringer, bekræftet af teksten": 2, "kun fra SenereAendringer, teksten ikke læst": 2,
                                                                                                          "kun fra SenereAendringer, udeladt, teksten eller titlen siger andet": 2}
        assert [d.get("aendrer") for d in figdocs] == [["lta-2020-8", "lta-2020-9"], ["lta-2020-9"], None, ["lta-2020-9"], ["lta-2020-9"], None]
        assert [d.get("aendrer_grundlag") for d in figdocs[:4]] == [*([{"til": "lta-2020-9", "metode": "senere-aendringer+tekst", "sikkerhed": "verificeret", "kilder": [P.RI + "/eli/lta/2020/9", f"lta-2022-{n}/xml"]}] for n in (1, 2)), None,
                                                                    [{"til": "lta-2020-9", "metode": "senere-aendringer", "sikkerhed": "sandsynlig", "kilder": [P.RI + "/eli/lta/2020/9"]}]]
    for d in fig.values():
        d["status"] = {"vaerdi": "historisk" if d["id"] == "lta-2018-9" else "gældende"}
    hovedlove = [{**aendring(f"lta-2022-{n}", "hoved"), "navn": "Lov om dadler", "type": typ} for n, typ in ((1, "lov"), (3, "lov"), (4, "lov"), (4, "bekendtgørelse"))]
    alle = "LBK nr 9 af 02/01/2020,LOV nr 9 af 02/01/2018"
    for _ in range(2):
        tal = ret_aendrer(hovedlove, {}, {**{f"lta-2022-{n}": {"ÆndrerI": alle} for n in (1, 3, 4)}, "lta-2020-8": {"SenereAendringer": "LOV nr 4 af 22/03/2022"}}, fig | {d["id"]: d for d in hovedlove}, tekster.get)
        assert {k: n for k, n in tal.items() if n} == {"hovedlove, bekræftet af teksten": 2, "hovedlove, teksten ikke læst": 1, "hovedlove, udeladt, teksten eller titlen siger andet": 4}
        assert [d.get("aendrer") for d in hovedlove] == [["lta-2020-9", "lta-2018-9"], None, ["lta-2020-9"], None]
        assert hovedlove[0]["aendrer_grundlag"][0] == {"til": "lta-2020-9", "metode": "aendrer-i+tekst", "sikkerhed": "verificeret", "kilder": [P.RI + "/eli/lta/2022/1", "lta-2022-1/xml"]}
        assert hovedlove[2]["aendrer_grundlag"] == [{"til": "lta-2020-9", "metode": "aendrer-i", "sikkerhed": "sandsynlig", "kilder": [P.RI + "/eli/lta/2022/4"]}]
    foer = {"beskrivelse": "x", "sikkerhed": "x", "metode": TITELMATCH}
    kilde = lambda fra, til: titelkant({"from": fra, "to": til, **foer, "kilder": ["x"]}, ids, felter)["kilder"]
    assert kilde("lta-2022-344", "lta-2019-928") == [P.RI + "/eli/lta/2022/344"] and kilde("lta-2022-344", leje) == ["lta-2022-344/xml"] and kilde("lta-2004-1467", "lta-2004-1429") == ["lta-2004-1467/xml"]
    kant = lambda fra, til: tuple(titelkant({"from": fra, "to": til, **foer}, ids, felter)[k] for k in foer)
    gaettet = "ændrer (ifølge titlen; versionen der gjaldt på tidspunktet)", "sandsynlig", TITELMATCH
    assert kant("lta-2022-344", "lta-2019-928") == kant("lta-2022-352", "lta-2019-928") == ("ændrer (ifølge titlen og Retsinformations felt ÆndrerI)", "verificeret", TITELMATCH)
    assert kant("lta-2012-557", "lta-2011-885") == kant("lta-2022-346", leje) == kant("lta-2022-344", "lta-2010-5") == kant("lta-2022-351", leje) == gaettet
    assert kant("lta-2022-344", leje) == ("navnet står i titlen (navnematch); hverken ÆndrerI eller SenereAendringer hos Retsinformation nævner ændringen", *gaettet[1:])
    assert kant("lta-2022-352", "lta-2024-335") == ("navnet står i titlen (navnematch); dokumentet er udstedt efter ændringsforskriften", *gaettet[1:])
    assert kant("lta-2022-347", leje) == kant("lta-2004-1467", "lta-2004-1429") == ("sætter i kraft (ifølge titlen; versionen der gjaldt på tidspunktet)", *gaettet[1:])
    assert kant("lta-2022-354", "lta-2024-335") == ("navnet står i titlen (navnematch); dokumentet er udstedt efter ikrafttrædelsesforskriften", *gaettet[1:])
    assert kant("lta-2019-928", leje) == tuple(foer.values())

    assert lovnavne("Bekendtgørelse af LOV OM FRUGTENS PLEJE m.v. (Frugtplejeloven) (* 1)") == {"om frugtens pleje", "frugtplejeloven"}
    assert lovnavne("Bekendtgørelse aflov om frugtens pleje") == lovnavne("Bekendtgørelse af _lov om frugtens pleje") == {"om frugtens pleje"}
    assert lovnavne("Postlov") == lovnavne("Bekendtgørelse af postloven") == {"postloven"} and lovnavne("Bekendtgørelse af momsafgiftsloven (momsloven)1)") == {"momsafgiftsloven", "momsloven"}
    lovpost = lambda i, navn, dag, typ="lovbekendtgørelse", **mere: {"id": i, "navn": navn, "type": typ, "dokumentrolle": "hoved", "territorium": "DK", "datoer": {"udstedt": dag}, **mere}
    tlaes = {"familie_metode": "tidslinje"}
    love = {d["id"]: d for d in (
        lovpost("lta-1992-9", "Bekendtgørelse af lov om frugtens pleje (Frugtplejeloven)", "1992-11-10", gaeldende_version="lta-2016-9", **tlaes), lovpost("lta-2016-9", "Bekendtgørelse af lov om frugtens pleje", "2016-10-13", **tlaes),
        lovpost("lta-2005-9", "Bekendtgørelse af lov om frugtens pleje", "2005-01-01", gaeldende_version="lta-2016-9", **tlaes), lovpost("lta-2017-4", "Frugtplejelov", "2017-06-01", "lov", **tlaes) | {"territorium": "GL"},
        lovpost("lta-1989-3", "Bekendtgørelse af æbleloven", "1989-01-01"), lovpost("lta-2010-3", "Æblelov", "2010-06-01", "lov", gaeldende_version="lta-2024-3", **tlaes),
        lovpost("lta-2024-2", "Bekendtgørelse af æblelov", "2024-01-01", gaeldende_version="lta-2024-3", **tlaes), lovpost("lta-2024-3", "Bekendtgørelse af æblelov", "2024-01-01", **tlaes),
        lovpost("lta-1984-5", "Bekendtgørelse af lov om pærer (Pæreloven)", "1984-01-01", gaeldende_version="lta-2024-5"), lovpost("lta-1999-5", "Bekendtgørelse af lov om pærer", "1999-01-01", gaeldende_version="lta-2024-5"),
        lovpost("lta-2024-5", "Bekendtgørelse af lov om pærer", "2024-01-01"), lovpost("lta-2000-5", "Pærelov", "2000-01-01", "lov"),
        lovpost("lta-2007-7", "Lov om torvesalg", "2007-01-01", "lov", gaeldende_version="lta-2017-7", afloeser_fra="lta-2007-7"), lovpost("lta-2017-7", "Lov om markedsføring", "2017-01-01", "lov"),
        lovpost("lta-1987-8", "Bekendtgørelse af lov om figner", "1987-01-01", nyeste_version_afloeser_mangler="lta-1994-8"), lovpost("lta-1994-8", "Bekendtgørelse af lov om figner", "1994-01-01"),
        lovpost("lta-1995-6", "Bekendtgørelse af lov om blommers retsstilling (Blommeloven)", "1995-01-01", gaeldende_version="lta-2009-6", **tlaes), lovpost("lta-2001-6", "Blommelov", "2001-01-01", "lov"),
        lovpost("lta-2009-6", "Bekendtgørelse af lov om blommers forsørgelse", "2009-01-01", **tlaes),
        lovpost("lta-1990-2", "Bekendtgørelse af kvædeloven", "1990-01-01", gaeldende_version="lta-2005-2"), lovpost("lta-2005-2", "Bekendtgørelse af kvædeloven", "2005-01-01"), lovpost("lta-2000-2", "Kvædelov", "2000-01-01", "lov", gaeldende_version="lta-2010-2", **tlaes),
        lovpost("lta-2010-2", "Bekendtgørelse af kvædelov", "2010-01-01", **tlaes),
        lovpost("lta-1990-7", "Bekendtgørelse af lov om hindbær", "1990-01-01", nyeste_version_afloeser_mangler="lta-1996-7"), lovpost("lta-1996-7", "Bekendtgørelse af lov om hindbær", "1996-01-01"),
        lovpost("lta-2004-7", "Lov om hindbær og jordbær", "2004-01-01", "lov"), lovpost("lta-2002-7", "Lov om hindbær", "2002-01-01", "lov") | {"territorium": "GL"},
        lovpost("lta-1990-4", "Bekendtgørelse af mispelloven", "1990-01-01"), lovpost("lta-2000-4", "Bekendtgørelse af mispellov", "2000-01-01"),
        lovpost("lta-2003-4", "Lov om nøddeselskaber", "2003-01-01", "lov", gaeldende_version="lta-2015-4", **tlaes), lovpost("lta-2015-4", "Bekendtgørelse af lov om mandelselskaber", "2015-01-01", **tlaes),
        lovpost("lta-2019-4", "Bekendtgørelse af lov om nøddeselskaber", "2019-01-01", **tlaes, gaeldende_version="lta-2015-4"))}
    love["lta-1994-8"]["datoer"]["historisk_markeret"], love["lta-1996-7"]["datoer"]["historisk_markeret"] = "1995-10-20", "1900-01-01"
    kraft = {"lta-2010-3": "<Linea><Char>Loven træder i kraft den 1. januar 2011.</Char></Linea>"}
    vaelg = versionsvaelger(love, kraft.get, lambda i: love[i]["datoer"]["udstedt"])
    assert vaelg("lta-1992-9", "2017-01-01") == vaelg("lta-1992-9", "2018-01-01") == "lta-2016-9" and vaelg("lta-2016-9", "2000-01-01") == "lta-1992-9" and vaelg("lta-2016-9", "2017-01-01") == "lta-2016-9" and vaelg("lta-2016-9", "1990-01-01") is None
    assert vaelg("lta-1992-9", "2016-10-13") == vaelg("lta-1992-9", "2016-10-13", 10) == vaelg("lta-2016-9", "2016-10-13", 8) == "lta-2016-9" and vaelg("lta-1992-9", "2016-10-13", 8) == "lta-2005-9"
    assert vaelg("lta-1989-3", "2025-01-01") == "lta-2024-3" and vaelg("lta-1989-3", "2012-01-01") == "lta-2010-3" and vaelg("lta-1989-3", "2010-08-01") == "lta-1989-3"
    assert versionsvaelger(love, lambda i: None, lambda i: None)("lta-1989-3", "2012-01-01") is None
    delvist = versionsvaelger(love, {"lta-2010-3": "<Linea><Char>§§ 1-3 træder i kraft den 1. januar 2011.</Char></Linea><Linea><Char>§§ 4-9 træder i kraft den 1. januar 2013.</Char></Linea>"}.get, lambda i: love[i]["datoer"]["udstedt"])
    assert delvist("lta-1989-3", "2010-08-01") == "lta-1989-3" and delvist("lta-1989-3", "2012-01-01") is None and delvist("lta-1989-3", "2013-06-01") == "lta-2010-3"
    assert vaelg("lta-1995-6", "2000-01-01") == "lta-1995-6" and vaelg("lta-1995-6", "2010-01-01") is None and vaelg("lta-1990-2", "2011-01-01") is vaelg("lta-1990-4", "2011-01-01") is None
    assert vaelg("lta-1990-7", "2003-01-01") == "lta-1996-7" and vaelg("lta-1990-7", "2012-01-01") is None and vaelg("lta-2003-4", "2018-01-01") == "lta-2015-4"
    assert vaelg("lta-1984-5", "1999-06-01") == "lta-1999-5" and vaelg("lta-1984-5", "2005-01-01") is None and vaelg("lta-1984-5", "2025-01-01") == "lta-2024-5"
    assert vaelg("lta-2007-7", "2018-01-01") is None and vaelg("lta-1987-8", "1995-01-01") == "lta-1994-8" and vaelg("lta-1987-8", "2001-01-01") is None

    omtalt = "I frugtplejeloven, jf. lovbekendtgørelse nr. 9 af 10. november 1992, og i lov om frugtens pleje, jf. lovbekendtgørelse nr. 9 af 10. november 1992, "
    assert kun_nummereret(f"<Char>{omtalt}ændres.</Char>", {"om frugtens pleje", "frugtplejeloven"}, 2) == {"lta-1992-9"}
    assert kun_nummereret(f"<Char>{omtalt}ændres. Frugtplejelovens § 3 gælder.</Char>", {"om frugtens pleje", "frugtplejeloven"}, 2) is kun_nummereret(omtalt, {"om frugtens pleje", "frugtplejeloven"}, 3) is None

    navne_ids = love | {d["id"]: d for d in (lovpost("lta-2017-1", "Bekendtgørelse om torve", "2017-01-01", "bekendtgørelse"), lovpost("lta-2017-2", "Bekendtgørelse om boder", "2017-01-01", "bekendtgørelse"),
                                             lovpost("lta-2019-1", "Bekendtgørelse om ændring af bekendtgørelse om personel", "2019-01-01", "ændringsbekendtgørelse") | {"dokumentrolle": "ændring"},
                                             lovpost("lta-1994-1", "Bekendtgørelse om personel", "1994-01-01", "bekendtgørelse"), lovpost("lta-1998-1", "Bekendtgørelse om personel (* 1)", "1998-01-01", "bekendtgørelse"),
                                             lovpost("lta-1995-1", "Bekendtgørelse om heste", "1995-01-01", "bekendtgørelse"))}
    navnekant = lambda fra, til, metode, n=1: {"from": fra, "type": "henviser_til", "to": til, "metode": metode, "beskrivelse": f"nævner loven {n} gang(e) i teksten (navnematch)"}
    gamle = [navnekant("lta-2017-1", "lta-1992-9", "kort"), navnekant("lta-2017-1", "lta-2016-9", "lovom", 2), navnekant("lta-2016-9", "lta-1992-9", "kort"), navnekant("lta-2017-2", "lta-2016-9", "kort"),
             navnekant("lta-2017-2", "lta-1992-9", "nr+dato"), navnekant("lta-2017-2", "lta-2007-7", "lovom"), navnekant("lta-2019-1", "lta-1994-1", TITELMATCH), navnekant("lta-2019-1", "lta-1995-1", TITELMATCH)]
    nye, tal = ret_navnekanter(gamle, navne_ids, {"lta-2019-1": {"ÆndrerI": "BEK nr 1 af 01/01/1998"}}, {"lta-2016-9": "<Paragraf>Frugten plejes.</Paragraf>", "lta-2017-2": "<Char>I frugtplejeloven, jf. lovbekendtgørelse nr. 9 af 10. november 1992, ændres.</Char>"}.get, lambda i: None)
    assert [(e["from"], e["to"], e["metode"]) for e in nye] == [("lta-2017-1", "lta-2016-9", "kort+lovom"), ("lta-2017-2", "lta-1992-9", "nr+dato"), ("lta-2017-2", "lta-2007-7", "lovom"),
                                                               ("lta-2019-1", "lta-1998-1", TITELMATCH), ("lta-2019-1", "lta-1995-1", TITELMATCH)]
    assert "nævner loven 3 gang(e)" in nye[0]["beskrivelse"] and tal["heraf fjernet: versionen er dokumentet selv"] == 1 and ret_navnekanter(nye, navne_ids, {}, lambda i: None, lambda i: None)[0] == nye
    assert "gaeldende_version" not in nye[0]

    navne_ids |= {d["id"]: d for d in (lovpost("lta-2018-1", "Lov om ændring af lov om frugtens pleje", "2018-01-01", "ændringslov") | {"dokumentrolle": "ændring"},
                                       lovpost("lta-2018-2", "Anordning om ikrafttræden af lov om ændring af lov om nøddeselskaber", "2018-01-01", "ikrafttrædelsesanordning") | {"dokumentrolle": "ikrafttræden"},
                                       lovpost("lta-2018-3", "Bekendtgørelse om ikrafttræden af lov om ændring af nøddeselskabsloven", "2018-01-01", "ikrafttrædelsesbekendtgørelse") | {"dokumentrolle": "ikrafttræden"},
                                       lovpost("lta-2018-4", "Anordning om ikrafttræden af lov om ændring af lov om frugtens pleje", "2018-01-01", "ikrafttrædelsesanordning") | {"dokumentrolle": "ikrafttræden"},
                                       lovpost("lta-2003-1", "Bekendtgørelse om saft", "2003-01-01", "bekendtgørelse"), lovpost("lta-2016-8", "Bekendtgørelse om plukning", "2016-10-13", "bekendtgørelse"),
                                       lovpost("lta-2021-1", "Bekendtgørelse om personel", "2021-01-01", "bekendtgørelse"))}

    def rettet(*kanter, eks=None, tekst=None):
        return [(e["to"], e["metode"]) for e in ret_navnekanter([navnekant(*k) for k in kanter], navne_ids, eks or {}, (tekst or {}).get, lambda i: None)[0]]

    selv, titel = ("lta-2016-9", "lta-1992-9", "kort"), ("lta-2018-1", "lta-1992-9", TITELMATCH)
    paragraf = "<Paragraf><Char>Frugten plejes, jf. lovbekendtgørelse nr. {} af 10. november 1992.</Char></Paragraf>"
    assert rettet(selv) == rettet(selv, tekst={"lta-2016-9": "<Meta>Frugtplejeloven</Meta>"}) == rettet(selv, tekst={"lta-2016-9": paragraf.format(9)}) == [("lta-1992-9", "kort")]
    assert rettet(selv, tekst={"lta-2016-9": paragraf.format(19)}) == rettet(("lta-1992-9", "lta-2016-9", "kort")) == []
    assert rettet(titel) == rettet(titel, (*titel[:2], "kort")) == rettet((*titel[:2], "kort"), titel) == [("lta-2016-9", TITELMATCH)]
    assert rettet(titel, eks={"lta-2018-1": {"ÆndrerI": "LBK nr 9 af 10/11/1992"}}) == rettet(titel, eks={"lta-2018-1": {"ÆndrerI": "LBK nr 9 af 01/01/2005"}}) == [("lta-1992-9", TITELMATCH)]
    assert rettet(titel, eks={"lta-2018-1": {"ÆndrerI": "LBK nr 9 af 10/11/1992,LBK nr 9 af 13/10/2016"}}) == [("lta-1992-9", TITELMATCH)]
    assert rettet(("lta-2018-2", "lta-2003-4", TITELMATCH)) == [("lta-2003-4", TITELMATCH)] and rettet(("lta-2018-2", "lta-2003-4", "lovom")) == [("lta-2015-4", "lovom")]
    assert rettet(("lta-2018-2", "lta-2019-4", TITELMATCH)) == rettet(("lta-2018-3", "lta-2003-4", TITELMATCH)) == [("lta-2015-4", TITELMATCH)]
    assert rettet(("lta-2018-4", "lta-1992-9", TITELMATCH)) == [("lta-2016-9", TITELMATCH)]
    assert rettet(("lta-2016-8", "lta-1992-9", "kort")) == [("lta-2005-9", "kort")]
    personel = ("lta-2019-1", "lta-1994-1", TITELMATCH), {"lta-2019-1": {"ÆndrerI": "BEK nr 1 af 01/01/1998"}}
    assert rettet(personel[0], eks=personel[1]) == [("lta-1998-1", TITELMATCH)] and rettet(personel[0], eks=personel[1] | {"lta-1994-1": {"SenereAendringer": "BEK nr 1 af 01/01/2019"}}) == [("lta-1994-1", TITELMATCH)]
    assert rettet(personel[0], eks={"lta-2019-1": {"ÆndrerI": "BEK nr 1 af 01/01/2021"}}) == [("lta-1994-1", TITELMATCH)]
    to_numre = {"lta-2017-2": "<Char>I frugtplejeloven, jf. lovbekendtgørelse nr. 9 af 10. november 1992, og i frugtplejeloven, jf. lovbekendtgørelse nr. 9 af 1. januar 2005, ændres.</Char>"}
    assert rettet(("lta-2017-2", "lta-2016-9", "kort"), ("lta-2017-2", "lta-1992-9", "nr+dato"), tekst=to_numre) == [("lta-2016-9", "kort"), ("lta-1992-9", "nr+dato")]
    hindbaer = navnekant("lta-2003-1", "lta-1990-7", "lovom") | {"beskrivelse": "nævner loven 1 gang(e) i teksten (navnematch; versionen der gjaldt ved udstedelsen)"}
    assert [e["beskrivelse"] for e in ret_navnekanter([hindbaer], navne_ids, {}, lambda i: None, lambda i: None)[0]] == ["nævner loven 1 gang(e) i teksten (navnematch; lovens seneste version ved udstedelsen)"]

    faerge, skaerm = ({"id": "lta-2024-1077", "type": "bekendtgørelse", "navn": navn} for navn in ("Bekendtgørelse om stabilitetskrav til passagerskibe", "Bekendtgørelse om arbejdsløshedsforsikring for skærmfolk"))
    forsikring = "<Char>I lov om arbejdsløshedsforsikring, jf. lovbekendtgørelse nr. 1077 af 28. august 2024, anvendes.</Char>"
    assert anden_type(forsikring, faerge) and not anden_type(forsikring, skaerm) and not anden_type(forsikring.replace("jf. lovb", "jf. b"), faerge) and not anden_type(forsikring, faerge | {"type": "lovbekendtgørelse"})

    def lov(i, navn, aar, status, **mere):
        return {"id": i, "navn": navn, "type": "lovbekendtgørelse", "dokumentrolle": "hoved", "status": {"vaerdi": status}, "datoer": {"udstedt": f"{aar}-01-01"}, **mere}

    fam = [lov("a", "Bekendtgørelse af æbleloven (* 1)", 2020, "historisk", gaeldende_version="b"), lov("b", "Bekendtgørelse af æbleloven", 2025, "historisk"),
           lov("c", "Bekendtgørelse af æbleloven", 2026, "gældende"), lov("p", "Bekendtgørelse af pæreloven", 2019, "historisk", nyeste_version_afloeser_mangler="q"),
           lov("q", "Bekendtgørelse af pæreloven", 2024, "historisk", afloeser_mangler=True), lov("k", "Bekendtgørelse af kirsebærloven", 2024, "historisk")]
    assert familier(fam, {"b", "k"}) == {"b": "c"}
    assert [x.get("gaeldende_version") for x in fam] == ["c", "c", None, None, None, None] and fam[3]["nyeste_version_afloeser_mangler"] == "q"
    assert fam[4]["afloeser_mangler"] and fam[5]["afloeser_mangler"] and "afloeser_mangler" not in fam[1]
    tl = [{"href": "/eli/lta/1998/452", "documentTypeId": 30}, {"href": "/eli/lta/2001/228", "documentTypeId": 20}, {"href": "/eli/lta/1996/485", "documentTypeId": 10, "isMainLaw": False},
          {"href": "/eli/lta/1975/323", "documentTypeId": 10, "isMainLaw": True}, {"href": None, "documentTypeId": 30}]
    klager, tilsyn, _, _ = laeser({"nodes": [{"id": "naevn-frugt", "type": "nævn", "navn": "Frugtklagenævnet"}, {"id": "sty-aeble", "type": "styrelse", "navn": "Æblestyrelsen"},
                                       {"id": "dom-domstolene", "type": "domstol", "navn": "Domstolene"}, {"id": "naevn-ae-og-p", "type": "nævn", "navn": "Æble- og Pærenævnet"}]})
    for saetning, ventet in (("Æblestyrelsens afgørelser efter § 4 kan påklages til Frugtklagenævnet.", [("naevn-frugt", "sty-aeble")]),
                             ("Afgørelser efter bekendtgørelsen kan indbringes for Æble- og Pærenævnet inden 4 uger.", [("naevn-ae-og-p", None)]),
                             ("Afgørelser efter § 4 kan ikke påklages til Frugtklagenævnet.", []),
                             ("Ansøgning om tilladelse til anke skal indgives til Frugtklagenævnet inden 14 dage efter dommens afsigelse.", []),
                             ("Hvis det er avleren, der ønsker at anke, skal den samtidig med ansøgningen til Frugtklagenævnet sende underretning til modparten.", []),
                             ("Hvis der klages over personale i plantagen, skal kopi af notitsen sendes til Frugtklagenævnet.", []),
                             ("Beregningen skal sammen med oplysning om, at beregningen kan indbringes for Frugtklagenævnet, være kommet frem til lejerne.", []),
                             ("Gør lejeren indsigelse, skal udlejeren indbringe opsigelsen for Frugtklagenævnet senest 6 uger efter fristens udløb.", []),
                             ("Afgørelser truffet af Æblestyrelsen, der ved lov, kan påklages til Frugtklagenævnet, kan ikke påklages til ministeren.", []),
                             ("Afslag på ansøgning om tilladelse kan påklages til Frugtklagenævnet.", [("naevn-frugt", None)]),
                             ("Æblestyrelsens afgørelse om opsigelse kan påklages til Frugtklagenævnet.", [("naevn-frugt", "sty-aeble")]),
                             ("Afgørelsen skal indeholde oplysning om klagefrist og kan påklages til Frugtklagenævnet.", [("naevn-frugt", None)]),
                             ("Afgørelser kan ikke indbringes for anden administrativ myndighed end Frugtklagenævnet.", [("naevn-frugt", None)]),
                             ("Frugtklagenævnet behandler klager over afgørelser truffet af kommunalbestyrelsen.", [("naevn-frugt", "kommune-alle")]),
                             ("Klage til Frugtklagenævnet over kommunalbestyrelsens afgørelser indgives skriftligt.", [("naevn-frugt", "kommune-alle")]),
                             ("Klagen sendes til Æblestyrelsen.", []), ("Kommunalbestyrelsen skal indbringe en sag for Frugtklagenævnet.", []), ("Afgørelsen kan indbringes for domstolene.", []),
                             ("Bekendtgørelse nr. 3 af 2. maj 2017 om klage til Frugtklagenævnet ophæves.", []),
                             ("Frugtklagenævnet behandler klager over afgørelser truffet af kommunalbestyrelsen eller af Æblestyrelsen.", [("naevn-frugt", "kommune-alle"), ("naevn-frugt", "sty-aeble")]),
                             ("Kommunalbestyrelsens og Æblestyrelsens afgørelser kan ikke indbringes for anden administrativ myndighed end Frugtklagenævnet.",
                              [("naevn-frugt", "kommune-alle"), ("naevn-frugt", "sty-aeble")]),
                             ("Afgørelser truffet af Æblestyrelsen eller kommunalbestyrelsen kan påklages til Frugtklagenævnet.", [("naevn-frugt", "sty-aeble"), ("naevn-frugt", "kommune-alle")]),
                             ("Frugtklagenævnet behandler klager over frugt, der falder uden for Æblestyrelsens afgørelseskompetence.", [("naevn-frugt", None)]),
                             ("Klager over afgørelser truffet før den 1. januar 2007, som indbringes for Frugtklagenævnet, færdigbehandles efter de hidtil gældende regler.", []),
                             ("Æbleministeren kan fastsætte regler om, at afgørelser, der er truffet af Æblestyrelsen, jf. stk. 1, kan påklages til Frugtklagenævnet.", []),
                             ("Æbleministeren fastsætter nærmere regler om klageadgang, herunder om, at Frugtklagenævnet behandler klager over Æblestyrelsens afgørelser.", []),
                             ("Æbleministeren kan fastsætte regler om klageadgang, herunder at klager ikke kan indbringes for anden administrativ myndighed end Frugtklagenævnet.", []),
                             ("Æbleministeren kan fastsætte regler om klageadgang, herunder hvorvidt afgørelser kan indbringes for Frugtklagenævnet.", []),
                             ("Æbleministeren kan fastsætte bestemmelser om, at afgørelser kan påklages til Frugtklagenævnet.", []), ("Der fastsættes regler om, at afgørelser kan påklages til Frugtklagenævnet.", []),
                             ("Æbleministeren kan fastsætte regler om gebyr, og om, at afgørelser kan påklages til Frugtklagenævnet.", []),
                             ("Æbleministeren kan fastsætte regler om, i hvilke tilfælde tilladelse kan meddeles, og regler om, at afgørelser kan påklages til Frugtklagenævnet.", []),
                             ("Æbleministeren fastsætter regler om gebyr, og Æblestyrelsens afgørelser om, at gebyret ikke er betalt, kan påklages til Frugtklagenævnet.", [("naevn-frugt", "sty-aeble")]),
                             ("Afgørelser efter § 5, hvorefter ministeren fastsætter regler om gebyrer, og afgørelser om, at en tilladelse bortfalder, kan påklages til Frugtklagenævnet.", [("naevn-frugt", None)]),
                             ("Klage over afgørelser truffet efter regler fastsat i medfør af § 5 kan påklages til Frugtklagenævnet.", [("naevn-frugt", None)]),
                             ("Klager over afgørelser om opgaver, som Æblestyrelsen i medfør af § 5 kan fastsætte regler om, kan indbringes for Frugtklagenævnet.", [("naevn-frugt", None)]),
                             ("Æbleministeren kan bestemme, at sådanne afgørelser kan påklages til Frugtklagenævnet, eller at sådanne afgørelser ikke kan påklages til anden administrativ myndighed.", []),
                             ("Æbleministeren kan herunder bestemme, at afgørelser efter § 3, § 4 og § 5 kan påklages til Frugtklagenævnet.", []),
                             ("Æbleministeren kan bestemme, at gebyret bortfalder, og at afgørelser herom kan påklages til Frugtklagenævnet.", []),
                             ("Afgørelser om de opgaver, som æbleministeren kan bestemme, at Æblestyrelsen varetager, kan påklages til Frugtklagenævnet.", [("naevn-frugt", None)]),
                             ("Æbleministeren kan bestemme, at gebyret bortfalder, og Æblestyrelsens afgørelser herom kan påklages til Frugtklagenævnet.", [("naevn-frugt", "sty-aeble")]),
                             ("Kommunalbestyrelsen kan bestemme, at tilladelsen bortfalder, men afgørelsen kan påklages til Frugtklagenævnet.", [("naevn-frugt", None)]),
                             ("Kommunalbestyrelsen kan bestemme, at arbejdet standses; afgørelsen kan påklages til Frugtklagenævnet.", [("naevn-frugt", None)]),
                             ("Æbleministeren kan bestemme, at gebyret bortfalder, idet afgørelser herom dog kan påklages til Frugtklagenævnet.", [("naevn-frugt", None)]),
                             ("Æbleministeren kan fastsætte regler om adgangen til at klage til Frugtklagenævnet, herunder om opsættende virkning af klage.", []),
                             ("Æbleministeren fastsætter regler om ordningen, herunder regler om registrering af avlere og om adgang til at klage til Frugtklagenævnet over afgørelser truffet i medfør af disse regler.", []),
                             ("Æblestyrelsen fastsætter nærmere regler om tilsyn med foreninger, herunder Æblestyrelsens mulighed for at anmode om oplysninger, og avleres adgang til at klage til Frugtklagenævnet over foreningernes beslutninger.", []),
                             ("Æbleministeren fastsætter regler om gebyr, og avleren har adgang til at klage til Frugtklagenævnet.", [("naevn-frugt", None)]),
                             ("Æbleministeren fastsætter regler om tilsyn, men avleren har adgang til at klage til Frugtklagenævnet.", [("naevn-frugt", None)]),
                             ("Æbleministeren fastsætter regler om gebyr; avleren har adgang til at klage til Frugtklagenævnet.", [("naevn-frugt", None)]),
                             ("Æbleministeren fastsætter regler om gebyr, idet avleren har adgang til at klage til Frugtklagenævnet.", [("naevn-frugt", None)]),
                             ("Efter regler, som æbleministeren fastsætter, har avleren adgang til at klage til Frugtklagenævnet.", [("naevn-frugt", None)]),
                             ("Æblestyrelsens afgørelser kan påklages til Frugtklagenævnet, og æbleministeren kan fastsætte regler om, at klagen har opsættende virkning.", [("naevn-frugt", "sty-aeble")])):
        assert klager(saetning) == ventet, (saetning, klager(saetning))
    for saetning, ventet in (("Æblestyrelsen fører tilsyn med, at reglerne overholdes.", ["sty-aeble"]), ("I disse sager fører kommunalbestyrelsen tilsyn med anlægget.", ["kommune-alle"]),
                             ("Tilsynet med overholdelsen føres af Æblestyrelsen.", ["sty-aeble"]), ("Æblestyrelsen varetager tilsynet.", ["sty-aeble"]),
                             ("Virksomheder under tilsyn af Æblestyrelsen skal indberette.", []), ("Den, der fører tilsyn, skal have adgang.", []), ("Æblestyrelsen kan føre kontrol og tilsyn med frugten.", ["sty-aeble"]),
                             ("Æblestyrelsen påser, at reglerne overholdes.", ["sty-aeble"]), ("Æblestyrelsen kontrollerer, at kravet overholdes.", ["sty-aeble"]),
                             ("Ved syn kontrollerer Æblestyrelsen, at kravene overholdes.", ["sty-aeble"]), ("Æblestyrelsen påser, at ansøgningen indeholder oplysningerne.", []),
                             ("Æblestyrelsen påser, at betingelserne for tilskud er opfyldt.", []), ("Bekendtgørelse nr. 3 af 2. maj 2017 om Æblestyrelsens tilsyn med frugt ophæves.", []),
                             ("Når en afgørelse er indbragt for Frugtklagenævnet, påser Æblestyrelsen, at fristen overholdes.", ["sty-aeble"]), ("Enhver, der ejer eller kontrollerer virksomheden, skal oplyse det.", []),
                             ("Æblestyrelsen er dog tilsynsmyndighed for frugtplantager.", ["sty-aeble"]),
                             ("Kommunalbestyrelsen er ikke tilsynsmyndighed for frugtplantager.", []), ("Æblestyrelsen påser ikke, at reglerne overholdes.", []),
                             ("Æblestyrelsen kontrollerer ansøgningen, og ansøgeren skal overholde fristen.", []),
                             ("Æblestyrelsen fører ikke tilsyn med frugtplantager.", []), ("Tilsynet med frugtplantager udøves ikke af Æblestyrelsen.", []),
                             ("Æblestyrelsen fører ikke længere tilsyn med frugtplantager.", []), ("Æblestyrelsen fører hverken tilsyn eller kontrol med frugten.", []),
                             ("Modtageren skal give de oplysninger, der har betydning for Æblestyrelsens kontrol med, at vilkårene overholdes.", ["sty-aeble"]),
                             ("Æblestyrelsens tilsyn med plantagerne sker ved stikprøver.", ["sty-aeble"]),
                             ("Avleren skal efter anmodning fra Æblestyrelsen give de oplysninger, der har betydning for styrelsens kontrol med, at vilkårene overholdes.", ["sty-aeble"]),
                             ("Kommunalbestyrelsen skal give de oplysninger, der har betydning for styrelsens kontrol med, at vilkårene overholdes.", []), ("Avlerens kontrol med egen frugt dokumenteres.", []),
                             ("Afgørelsen sendes desuden til Æblestyrelsen til brug for Æblestyrelsens tilsyn med frugt efter frugtloven.", []),
                             ("Under fuldbyrdelsen fører Æblestyrelsen tilsyn med den dømte, herunder med overholdelsen af vilkårene for tilladelsen.", []),
                             ("Æblestyrelsen skal føre kontrol med, at den betinget dømte udfører den fastsatte samfundstjeneste.", []),
                             ("Æblestyrelsen fører tilsyn med den prøveløsladte.", []), ("Æblestyrelsen fører kontrol med, at den indsatte overholder vilkårene.", []),
                             ("Æblestyrelsen fører tilsyn med den dømtes overholdelse af forbud efter stk. 1.", []), ("Æblestyrelsen fører tilsyn med dømtes overholdelse af forbud efter stk. 1.", []),
                             ("Æblestyrelsen fører tilsyn med de indsattes forhold i institutionerne.", ["sty-aeble"]), ("Æblestyrelsen fører tilsyn med den indsattegruppe, der arbejder i plantagen.", ["sty-aeble"]),
                             ("Æblestyrelsen fører tilsyn med dømte personers arbejdsgivere.", ["sty-aeble"]), ("Æblestyrelsen fører tilsyn med de indsatser, kommunen iværksætter.", ["sty-aeble"]),
                             ("Æblestyrelsen fører tilsyn med de institutioner, hvor den dømte afsoner.", ["sty-aeble"]),
                             ("Æblestyrelsen fører et kriminalpræventivt tilsyn med personer, som i henhold til dom eller kendelse skal undergives tilsyn af de sociale myndigheder.", []),
                             ("Æblestyrelsen fører tilsyn med personer, som i henhold til dommen skal undergives tilsyn.", []), ("Æblestyrelsen fører tilsyn med personer, der i henhold til dom er undergivet tilsyn.", []),
                             ("Æblestyrelsen fører tilsyn med personer, som i henhold til tilladelse dyrker æbler.", ["sty-aeble"]),
                             ("Kommunalbestyrelsen har pligt til at føre tilsyn med, hvordan de kommunale opgaver løses, jf. § 15.", ["kommune-alle"]),
                             ("Det er en betingelse, at kommunalbestyrelsen har pligt til at føre tilsyn med driften af det pågældende byggeri.", []),
                             ("Æblestyrelsen har ikke pligt til at føre tilsyn med frugten.", []), ("Avleren har pligt til at føre tilsyn med frugten.", [])):
        assert tilsyn(saetning) == ventet, (saetning, tilsyn(saetning))
    for saetning, egen in (("Plukkeren kan ligeledes klage til Æblestyrelsen over manglende adgang til plantagen.", False), ("Plukkeren kan klage til Æblestyrelsen over plantagens manglende afgørelse.", True),
                           ("Plukkeren kan klage til Æblestyrelsen over 1) afslag på anmodning om adgang, jf. § 9.", False), ("Plukkeren kan klage til Æblestyrelsen over 1) at forhandlinger ikke sker.", False),
                           ("Plukkeren kan klage til Æblestyrelsen over kommunens afslag på hjælp efter § 5.", True), ("Plukkeren kan klage til Æblestyrelsen over påbud og forbud efter § 5.", True),
                           ("Æblestyrelsen behandler klager over priser og betingelser, jf. § 9.", False), ("Klager over vilkår og betingelser, som fastsættes efter § 5, kan indbringes for Æblestyrelsen.", True),
                           ("Æblestyrelsen behandler klager over plantagevirksomheder, herunder klager mellem dem.", False), ("Klage over plantagevirksomhedernes godkendelse kan indbringes for Æblestyrelsen.", True),
                           ("Klager over, at en praktiserende landinspektør har tilsidesat sine pligter, kan indbringes for Æblestyrelsen.", False), ("Klager over personer, som plukker æbler, kan indbringes for Æblestyrelsen.", False),
                           ("Plantagen skal oplyse, at klage over virksomhedens afgørelser kan indbringes for Æblestyrelsen.", False), ("Plantagevirksomheders afgørelser om levering kan påklages til Æblestyrelsen.", True),
                           ("Klager over selskaber vedrørende oplysningspligten kan indbringes for Æblestyrelsen.", False), ("Klager over kommunens afgørelser om selskaber kan indbringes for Æblestyrelsen.", True),
                           ("Æblestyrelsen behandler klager over afslag på anmodninger om adgang til systemet.", False), ("Æblestyrelsen behandler klager over afslag på anmodninger om adgang til dokumenter.", True),
                           ("Æblestyrelsen behandler klager over afslag på anmodninger om aktindsigt.", True), ("Plukkeren kan klage til Æblestyrelsen over manglende adgang til aktindsigt.", True), ("De kollektive plantagevirksomheders efterlevelse af deres oplysningspligt efter § 2 kan påklages til Æblestyrelsen.", False),
                           ("Forbrugere kan indbringe klager, der udspringer af en aftale mellem en forbruger og en erhvervsdrivende, for Æblestyrelsen.", False),
                           ("En klage til Æblestyrelsen indgives skriftligt til den myndighed, der har truffet afgørelsen.", True)):
        assert [t for t, _ in klager(saetning)] == ["sty-aeble"] and [t for t, _ in klager(saetning, egen=True)] == ["sty-aeble"] * egen, saetning
    for saetning, egen in (("Udgifterne betales af de plantager, som Æblestyrelsen fører tilsyn med efter § 4.", False), ("Æblestyrelsen fører tilsyn med de plantager, som Frugtfonden støtter.", True),
                           ("Som led i kontrollen fører Æblestyrelsen tilsyn med plantagerne.", True), ("Afgørelsen sendes i sager, hvor Æblestyrelsen er tilsynsmyndighed, til ejeren.", False),
                           ("Hvor Æblestyrelsen er tilsynsmyndighed, sender styrelsen udkastet til ejeren.", True), ("Bekendtgørelsen finder anvendelse på Æblestyrelsens tilsyn med frugt.", False),
                           ("Gebyr til Æblestyrelsen efter § 3 for Æblestyrelsens tilsyn med frugt kan fradrages.", False), ("Avleren betaler gebyr, og Æblestyrelsens tilsyn med frugt sker ved stikprøver.", True),
                           ("Kommunen giver de oplysninger, der er nødvendige for Æblestyrelsens tilsyn med frugt.", False), ("Notatet er relevant for Æblestyrelsens kontrol med frugt.", False),
                           ("Avleren vejer frugten, undtagen for anlæg, hvor Æblestyrelsen er tilsynsmyndighed.", True), ("Kommunen vejer frugten, bortset fra den frugt, som Æblestyrelsen fører tilsyn med.", True)):
        assert tilsyn(saetning) == tilsyn(saetning, egen=True, lov=True) == ["sty-aeble"] and tilsyn(saetning, egen=True) == ["sty-aeble"] * egen, saetning
    private = {"naevn-tvistighedsnaevnet": "Tvistighedsnævnet", "naevn-ankenaevnet-paa-energiomraadet": "Ankenævnet på Energiområdet", "naevn-ligebehandlingsnaevnet": "Ligebehandlingsnævnet",
               "naevn-advokatnaevnet": "Advokatnævnet", "naevn-landinspektoernaevnet": "Landinspektørnævnet", "naevn-revisornaevnet": "Revisornævnet", "naevn-disciplinaernaevnet-ejendomsmaeglere": "Disciplinærnævnet for Ejendomsmæglere"}
    tvist = laeser({"nodes": [{"id": i, "type": "nævn", "navn": navn} for i, navn in (*private.items(), ("naevn-frugt", "Frugtklagenævnet"), ("naevn-e", "Eksamensudvalget (pæreeksamen)"))]})[0]
    for i, navn in private.items():
        assert tvist(f"En klage kan indbringes for {navn} af den, der har retlig interesse i sagen.") == [(i, None)] and tvist(f"En klage kan indbringes for {navn} af den, der har retlig interesse i sagen.", egen=True) == []
        assert tvist(f"Afgørelser truffet af kommunen kan påklages til {navn}.", egen=True) == [(i, "kommune-alle")]
    assert tvist("Afgørelsen kan indbringes for eksamensudvalget.") == [] and tvist("En klage kan indbringes for Frugtklagenævnet af den, der har retlig interesse i sagen.", egen=True) == [("naevn-frugt", None)]
    omtale, klagevej = ("§ 1", "Klager over selskaber kan indbringes for Æblestyrelsen."), ("§ 2", "Kommunens afgørelser kan påklages til Æblestyrelsen.")
    som = ("§ 3", "Udgifterne betales af de plantager, som Æblestyrelsen fører tilsyn med.")
    par = lambda lov, *saetninger: {type_: [p for p, _ in u["her"]] for (_, type_), u in klage_og_tilsyn(saetninger, lov, klager, tilsyn, [], {}).items()}
    assert par(False, omtale, som) == {} and par(True, omtale, som) == {"tilsyn": ["§ 3"]} and par(False, omtale, klagevej) == {"klageinstans": ["§ 1", "§ 2"]}
    klager, tilsyn, ukendte, _ = laeser({"nodes": [{"id": "naevn-frugt", "type": "nævn", "navn": "Frugtklagenævnet"}, {"id": "min-ae", "type": "ministerium", "navn": "Æbleministeriet",
                                                "tidligere_navne": [{"navn": "Frugt- og Bærministeriet"}]}, {"id": "min-p", "type": "ministerium", "navn": "Ministeriet for Pærer"}]})
    for saetning, ventet in (("Afgørelser kan påklages til Pærestyrelsen inden 4 uger.", ["pærestyrelsen"]), ("Afgørelser kan påklages til Frugtklagenævnet.", []),
                             ("Afgørelser efter § 4 kan ikke påklages til Pærestyrelsen.", []), ("Styrelsen for Pæresikkerhed behandler klager over afgørelser.", ["styrelsen for pæresikkerhed"]),
                             ("Tilsynet føres af den kompetente myndighed.", ["den kompetente myndighed"]), ("Kirsebær-, blomme- og sveskeministeren fører tilsyn med loven.", ["kirsebær blomme og sveskeministeren"]),
                             ("Afgørelsen kan påklages til Rigsfrugtchefen, og Pærenævnet fører tilsyn.", ["rigsfrugtchefen", "pærenævnet"]), ("Afgørelsen kan påklages til æbleministeren.", []),
                             ("Tilsynet føres af (jf. § 3) Pærestyrelsen.", [])):
        assert ukendte(saetning) == ventet, (saetning, ukendte(saetning))
    assert klager("Afgørelsen kan påklages til frugt- og bærministeren.") == [("min-ae", None)] and tilsyn("Ministeren for Pærer fører tilsyn.") == ["min-p"]
    assert klager("Æbleministerens afgørelser kan påklages til Frugtklagenævnet.") == [("naevn-frugt", "min-ae")]
    to = laeser({"nodes": [{"id": "sty-ae-og-p", "type": "styrelse", "navn": "Æble- og Pærestyrelsen"}, {"id": "sty-p", "type": "styrelse", "navn": "Pærestyrelsen"}]})[1]
    assert to("Avleren skal efter anmodning fra Æble- og Pærestyrelsen give oplysninger til styrelsens kontrol med, at vilkårene overholdes.") == ["sty-ae-og-p"]
    assert to("Sagen sendes til brug for Æble- og Pærestyrelsens tilsyn med frugt efter frugtloven.") == []
    assert tilsyn("Avleren giver Æblestyrelsen og Frugtklagenævnet de oplysninger, der har betydning for nævnets kontrol med, at vilkårene overholdes.") == ["naevn-frugt"]
    ft = laeser({"nodes": [{"id": "sty-frugttilsynet", "type": "styrelse", "navn": "Frugttilsynet"}, {"id": "sty-p", "type": "styrelse", "navn": "Pærestyrelsen"}]})[1]
    assert ft("Avleren giver Frugttilsynet og Pærestyrelsen de oplysninger, der har betydning for tilsynets kontrol med, at vilkårene overholdes.") == ["sty-frugttilsynet"]
    ret = laeser({"nodes": [{"id": "dom-hoejesteret", "type": "domstol", "navn": "Højesteret"}, {"id": "naevn-frugt", "type": "nævn", "navn": "Frugtklagenævnet"}]})[0]
    assert ret("Dommen kan ankes til Højesteret.") == [] == ret("Fristen for ansøgning om tilladelse til anke til Højesteret er udløbet.")
    assert ret("Klagerettens afgørelse kan indbringes for Højesteret efter reglerne om kære.") == [] and ret("Afgørelsen kan ankes til Frugtklagenævnet.") == [("naevn-frugt", None)]
    assert ret("Frugtklagenævnets afgørelse kan indbringes for Højesteret.") == [] and ret("En advarsel kan påklages til Højesteret.") == [("dom-hoejesteret", None)]
    proevelse = laeser({"nodes": [{"id": "dom-hoejesteret", "type": "domstol", "navn": "Højesteret"}, {"id": "naevn-frugt", "type": "nævn", "navn": "Frugtklagenævnet"},
                                  {"id": "dom-domstolene", "type": "domstol", "navn": "Domstolene (byret, landsret, Højesteret)"}, {"id": "dom-byretterne", "type": "domstol", "navn": "Byretterne"},
                                  {"id": "dom-soe", "type": "domstol", "navn": "Sø- og Handelsretten"}]})[3]
    for saetning, ventet in (("Frugtklagenævnets afgørelse kan af hver af parterne indbringes for Højesteret.", [("dom-hoejesteret", "naevn-frugt")]),
                             ("En afgørelse efter stk. 1 kan af den, afgørelsen vedrører, forlanges indbragt for domstolene.", [("dom-domstolene", None)]),
                             ("Afgørelsen kan indbringes for domstolene.", []), ("Afgørelsen kan indbringes for domstolene senest 8 uger efter, at den er meddelt.", [("dom-domstolene", None)]),
                             ("Afgørelser kan ikke indbringes for domstolene, før den endelige administrative afgørelse foreligger.", []),
                             ("Hvis afgørelsen indbringes for domstolene, kan offentliggørelse ikke ske.", []), ("Indbringes afgørelsen for byretten, skal nævnet orienteres.", []),
                             ("Klageren vejledes om fristen for at indbringe afgørelsen for domstolene.", []), ("Sager om æbler kan indbringes for Sø- og Handelsretten.", []),
                             ("Klagerettens afgørelse kan indbringes for Højesteret efter reglerne om kære.", []), ("Byrettens afgørelse kan indbringes for Højesteret.", []),
                             ("En afgørelse om tilbagekaldelse skal på begæring indbringes for domstolene af anklagemyndigheden.", [("dom-domstolene", None)]),
                             ("Tilsynsmyndighedens afgørelse om forlængelse indbringes efter anmodning fra den dømte for retten.", [("retten", None)]),
                             ("Politiet skal, hvis blokeringen ikke ophæves, inden 24 timer indbringe spørgsmålet om lovligheden af beslutningen for byretten.", [("dom-byretterne", None)]),
                             ("Den, hvis førerret er inddraget, kan forlange inddragelsen prøvet af retten.", [("retten", None)]),
                             ("Klageren kan kræve Frugtklagenævnets afgørelse forelagt retten.", [("retten", "naevn-frugt")]),
                             ("Afgørelser efter § 112 kan ikke på ny indbringes for retten.", []), ("Afslag kan tidligst indbringes for domstolene 1 år efter afgørelsen.", []),
                             ("Udlændingen kan kræve, at politiets beslutning om isolation forelægges retten til afgørelse.", [("retten", None)]),
                             ("Afgørelsen kan indbringes for Sø- og Handelsretten.", [("dom-soe", None)]), ("Afgørelsen om retten til at føre skib kan prøves af retten til at føre skib.", []),
                             ("Uanset om den pågældende har krævet afgørelsen forelagt for retten, anses forældrene som parter.", []),
                             ("Hvis en afgørelse, som er sendt til nævnet, påklages eller indbringes for domstolene inden 4 uger, skal nævnet orienteres.", []),
                             ("Hvis ansøgningen afslås, kan ansøgeren forlange afgørelsen prøvet ved domstolene.", [("dom-domstolene", None)]),
                             ("Der kan beskikkes en advokat for den, der kræver en afgørelse om opholdsforbud indbragt for retten.", []),
                             ("Ministeren kan fastsætte regler om, at tilbagekaldelse skal kunne forlanges indbragt for domstolene.", []),
                             ("Offentliggøres afgørelsen inden fristens udløb, eller indbringes afgørelsen for domstolene, skal det fremgå.", []),
                             ("Modtager nævnet anmodning om, at afgørelsen prøves af retten, indbringer nævnet afgørelsen for retten.", [("retten", None)]),
                             ("Afslår ministeren at meddele beskikkelse, kan den pågældende forlange spørgsmålet indbragt for retten.", [("retten", None)]),
                             ("Påbud kan af virksomheden og den person, som påbuddet vedrører, forlanges indbragt for domstolene.", [("dom-domstolene", None)]),
                             ("Støttes anmodningen på, at indgrebet ikke længere er nødvendigt, skal styrelsen, hvis blokeringen ikke ophæves, snarest muligt indbringe spørgsmålet for retten.", [("retten", None)]),
                             ("Styrelsen skal, hvis blokeringen ikke ophæves, snarest muligt indbringe spørgsmålet for retten.", []),
                             ("En afgørelse kan ikke indbringes for domstolene senere end 3 måneder efter, at afgørelsen er truffet.", [("dom-domstolene", None)]),
                             ("En afgørelse, der er påklaget, kan ikke indbringes for domstolene, senere end 1 måned efter at klagen er afgjort.", [("dom-domstolene", None)]),
                             ("Afgørelsen kan ikke indbringes for domstolene, hvis den er truffet senere end 3 måneder efter ansøgningen.", []),
                             ("Afgørelsen kan kun indbringes for domstolene senere end 3 måneder efter, at den er truffet.", []),
                             ("Spørgsmålet herom kan forlanges indbragt for domstolene.", [("dom-domstolene", None)]), ("Spørgsmålet herom kan indbringes for domstolene.", []),
                             ("Spørgsmålet kan forlanges indbragt for domstolene.", [])):
        assert proevelse(saetning) == ventet, (saetning, proevelse(saetning))
    for saetning, ventet in (("Er den indsatte overført, kan sagen i stedet indbringes for byretten i den retskreds, hvor institutionen ligger.", [("dom-byretterne", None)]),
                             ("Er den dømte ikke frihedsberøvet, indbringes sagen for byretten.", [("dom-byretterne", None)]), ("Sagen kan indbringes for domstolene.", []), ("Sagen kan indbringes for retten.", []),
                             ("Æblestyrelsen indbringer sagen for domstolene inden 4 uger efter modtagelse af anmodning herom.", [("dom-domstolene", None)]),
                             ("Hvis beløbet ikke er betalt, indbringer selskabet sagen for domstolene.", []), ("Sagen kan ikke indbringes for retten.", []),
                             ("Frugtklagenævnets afgørelse kan indbringes for retten af den sagkyndige.", [("retten", "naevn-frugt")]),
                             ("Styrelsen skal indbringe sagen for byretten til afgørelse efter kapitel 13.", []),
                             ("Fremsætter den, ransagningen retter sig mod, anmodning herom, skal politiet snarest muligt og senest inden 24 timer forelægge sagen for retten.", [("retten", None)]),
                             ("Politiet kan forelægge sagen for retten.", []),
                             ("Sager omfattet af dette kapitel indbringes for Københavns Byret af Frugtklagenævnet eller den, nævnet bemyndiger hertil.", [("dom-byretterne", None)]),
                             ("Sager om æbler indbringes for byretten.", []), ("Sager om æbler kan indbringes for byretten af Frugtklagenævnet.", []),
                             ("Sager om æbler indbringes for byretten af den sagkyndige.", [])):
        assert proevelse(saetning) == [] and proevelse(saetning, "sag") == ventet, (saetning, proevelse(saetning, "sag"))
    for saetning, ventet in (("Afgørelser truffet af sekretariatet vil i lighed med andre afgørelser kunne indbringes for retten.", []), ("Skønsmændenes afgørelse kan indbringes for byretten.", []),
                             ("Frugtklagenævnets afgørelse i sager om klager over afgørelser truffet af kommunalbestyrelsen kan inden 4 uger kræves forelagt for retten.", [("retten", "naevn-frugt")]),
                             ("Nævnets afgørelse kan indbringes for retten af den sagkyndige.", []), ("Nævnets afgørelse kan inden 4 uger indbringes for retten.", [("retten", None)]),
                             ("Styrelsens afgørelse efter § 5 kan indbringes for familieretten.", [("dom-byretterne", None)]),
                             ("Frugtklagenævnets afgørelse kan af den sagkyndige indbringes eller begæres indbragt for retten.", [("retten", "naevn-frugt")]),
                             ("En afgørelse kan ikke indbringes for anden administrativ myndighed, men kan af den, afgørelsen vedrører, forlanges indbragt for domstolene.", [("dom-domstolene", None)]),
                             ("Afgørelser efter kapitel 2 kan alene indbringes for Københavns Byret.", [("dom-byretterne", None)]), ("Afgørelsen kan inden 4 uger indbringes for byretterne.", [("dom-byretterne", None)]),
                             ("Styrelsens afgørelse kan af den dømte forlanges indbragt for den ret, der har påkendt sagen.", [("retten", None)]),
                             ("Politiets nægtelse af at ophæve et pålæg skal efter begæring forelægges retten.", [("retten", None)]),
                             ("Nævnets afgørelse kan senest 4 uger efter at den er meddelt indbringes for byretten.", [("dom-byretterne", None)]),
                             ("Uanset stk. 1 kan nævnets afgørelse indbringes for byretten.", [("dom-byretterne", None)]),
                             ("Frugtklagenævnets afgørelse kan af den sagkyndige forlanges indbragt for retten.", [("retten", "naevn-frugt")]),
                             ("Afgørelsen kan indbringes for retten senest 2 uger efter modtagelsen af revisorernes afgørelse.", []),
                             ("Styrelsen skal indbringe sagen til afgørelse for byretten efter kapitel 13.", [])):
        assert proevelse(saetning) == ventet, (saetning, proevelse(saetning))
    assert proevelse("Sagen kan efter ankefristens udløb indbringes for byretten.", "sag") == [] == proevelse("Er der strid mellem flere retters afgørelser, kan det indbringes for byretten.")
    assert proevelse("Ankenævnets afgørelse kan indbringes for byretten.") == [("dom-byretterne", None)]
    vej = [("§ 9", "Afgørelsen kan inden 4 uger indbringes for byretterne."), ("§ 9", "Fremsættes anmodning herom, skal nævnet senest inden 24 timer forelægge sagen for retten."),
           ("§ 10", "Fremsættes anmodning herom, skal nævnet senest inden 24 timer forelægge sagen for retten."), ("§ 12", "Frugtklagenævnets afgørelse kan af hver af parterne indbringes for Højesteret."),
           ("§ 13", "En afgørelse efter stk. 1 kan af den, afgørelsen vedrører, forlanges indbragt for domstolene."), ("§ 13", "Æblestyrelsen indbringer sagen for domstolene inden 4 uger efter modtagelse af anmodning herom.")]
    assert retsveje(vej, proevelse) == [("dom-byretterne", None, *vej[0]), ("dom-hoejesteret", "naevn-frugt", *vej[3]), ("dom-domstolene", None, *vej[4]), ("dom-byretterne", None, *vej[1]),
                                        ("dom-domstolene", None, *vej[2]), ("dom-domstolene", None, *vej[5])]
    assert retsveje([vej[0], ("§ 10", "Nævnets afgørelse kan inden 4 uger indbringes for retten."), vej[2]], proevelse) == [("dom-byretterne", None, *vej[0]), ("dom-byretterne", None, "§ 10", "Nævnets afgørelse kan inden 4 uger indbringes for retten."),
                                                                                                                              ("dom-byretterne", None, *vej[2])]
    assert retsveje(vej[1:3], proevelse) == [] == retsveje([], proevelse)
    kirke = {"nodes": [{"id": "min-by-land-og-kirke", "type": "ministerium", "navn": "By-, Land- og Kirkeministeriet", "status": "nedlagt", "tidligere_navne": [{"navn": "Kirkeministeriet"}]}]}
    assert laeser(kirke)[1]("Kirkeministeren fører tilsyn med provstiudvalgene.") == ["min-sundhed-og-kirke"] and laeser(kirke)[1]("Direktoratet for Kriminalforsorgen fører tilsyn.") == ["sty-danmarks-faengsler"]
    assert laeser(kirke)[0]("Afgørelsen kan påklages til Styrelsen for Danmarks Fængsler.") == [("sty-danmarks-faengsler", None)]
    assert laeser(kirke)[0]("Politiklagemyndigheden behandler klager over politiet, jf. kapitel 93 b.") == [("sty-politiklagemyndigheden", None)]
    assert laeser(kirke)[1]("Det Uafhængige Tilsyn med Bevismidler fører tilsyn med politiets behandling af tekniske beviser.") == ["tilsyn-bevismiddeltilsynet"]
    assert laeser(kirke)[0]("Afgørelser truffet af Dansk Vand- og Spildevandsforening kan påklages til Politiklagemyndigheden.") == [("sty-politiklagemyndigheden", "org-danva")]
    assert laeser(kirke)[0]("Afgørelser truffet af Branchefællesskabet for arbejdsmiljø i bygge og anlæg kan påklages til Politiklagemyndigheden.") == [("sty-politiklagemyndigheden", None)]
    assert laeser(kirke)[0]("Afgørelsen kan påklages til branchefællesskabet.") == [] == laeser(kirke)[1]("Tilsynsmyndigheden kontrollerer teleudbyderes overholdelse af loven.") == laeser(kirke)[1]("Ladepunktsoperatører kontrollerer, at ladepunktet overholder kravene.")
    assert klager("Klage til taksationsmyndighederne skal være indgivet inden 4 uger.") == [("naevn-taksationsmyndighederne", None)]
    for saetning, ventet in (("Afgørelsen kan påklages til de taksationsmyndigheder, der er nævnt i §§ 105 og 106 i lov om offentlige veje m.v.", [("naevn-taksationsmyndighederne", None)]),
                             ("Afgørelserne kan påklages til de ekspropriations- og taksationsmyndigheder, der er nedsat i henhold til lov om fremgangsmåden ved ekspropriation.", [("naevn-ekspropriationskommissionerne", None)]),
                             ("Afgørelser, der kan påklages til ekspropriations- og taksationsmyndighederne, er endelige.", [("naevn-ekspropriationskommissionerne", None)]),
                             ("I tilfælde af uenighed mellem skadelidte og vejmyndigheden indbringes erstatningsspørgsmålet for de taksationsmyndigheder, der er nævnt i §§ 105 og 106.", []),
                             ("Grundejernes Investeringsfonds afgørelse efter stk. 1 kan indbringes for huslejenævnet.", [("naevn-huslejenaevn", None)]),
                             ("Skatteankenævnene afgør klager over forskudsregistrering.", [("naevn-skatteankenaevn", None)]),
                             ("Vurderingsankenævnene afgør klager over vurderinger.", [("naevn-vurderingsankenaevn", None)]),
                             ("Motorankenævnene afgør klager over værdifastsættelser.", [("naevn-motorankenaevn", None)]),
                             ("En klage kan henvises og sendes som klage til skatteankeforvaltningen.", [("sty-skatteankestyrelsen", None)]),
                             ("Statsadvokaten behandler klager over tilhold, opholdsforbud og bortvisning.", [("sty-statsadvokaterne", None)]),
                             ("Afgørelser truffet af godkendelsessekretariatet kan påklages til Trafik- og Byggestyrelsen.", [("sty-trafik-bygge-og-boligstyrelsen", None)]),
                             ("Afgørelsen kan påklages til landsretten.", []),
                             ("Beboerklagenævnet i Københavns Kommune behandler klager over udlejerens afgørelser.", []), ("Direktøren for Politiklagemyndigheden behandler klager over politiet.", [("sty-politiklagemyndigheden", None)]),
                             ("Retspræsidenten ved Københavns Byret behandler klager over dommernes adfærd.", []),
                             ("Anke og kære af boligrettens afgørelser sker til landsretten.", []),
                             ("Bestemmelser om sagsomkostninger kan indbringes særskilt for landsret ved kære.", []),
                             ("Familieretshusets afgørelser efter denne lov kan indbringes for familieretten.", []),
                             ("Afgørelser efter kapitel 2 kan alene indbringes for Københavns Byret.", []),
                             ("Afgørelsen kan ikke påklages til statsadvokaten.", []),
                             ("Afgørelsen kan påklages til Ankenævnet for huslejenævnene i Københavns Kommune.", [])):
        assert laeser(kirke)[0](saetning) == ventet, (saetning, laeser(kirke)[0](saetning))
    for saetning, ventet in (("Tilsynet med menighedsrådenes økonomiske forvaltning varetages af provstiudvalget og stiftsøvrigheden.", ["tilsyn-provstiudvalgene"]),
                             ("Tilsynet med selskabets overholdelse af reglerne varetages af Københavns Kommune for Cityringens byggepladser.", ["kommune-alle"]),
                             ("Tilsagnshaver skal oplyse om forhold af betydning for Havnaturfondens kontrol med at fastsatte vilkår overholdes.", []),
                             ("Borgerrådgiveren i Københavns Kommune fører tilsyn med, at reglerne overholdes.", []), ("Præsidenten for Vestre Landsret fører tilsyn med, at reglerne overholdes.", []),
                             ("Told- og skatteforvaltningen fører tilsyn med ordningen.", [])):
        assert laeser(kirke)[1](saetning) == ventet, (saetning, laeser(kirke)[1](saetning))
    assert laeser(kirke)[2]("Familieretshusets afgørelser kan indbringes for familieretten eller for Københavns Byret.") == ["familieretten"] and laeser(kirke)[2]("Anke sker til landsretten.") == ["landsretten"]
    assert klager("Regionsrådets afgørelser kan påklages til Frugtklagenævnet.") == [("naevn-frugt", "region-alle")]
    assert tilsyn("Tilsyn med menighedsrådenes funktion udøves af biskoppen.") == ["tilsyn-biskopperne"] and tilsyn("Rigspolitichefen fører tilsyn med politidirektørerne.") == ["sty-rigspolitiet"]
    assert lovversioner(tl) == ["lta-1998-452", "lta-1975-323"]
    byg = [{"href": "/eli/lta/2016/1178", "documentTypeId": 30, "signatureDate": "25/09/2016"}, {"href": "/eli/lta/2014/1", "documentTypeId": 20, "signatureDate": "01/01/2014"},
           {"href": "/eli/lta/2018/734", "documentTypeId": 20, "signatureDate": "08/06/2018"}, {"href": "/eli/lta/2019/9", "documentTypeId": 10, "isMainLaw": False, "signatureDate": "01/03/2019"},
           {"href": "/eli/lta/2020/5", "documentTypeId": 90, "signatureDate": "01/01/2020"}, {"href": "/eli/lta/2018/734", "documentTypeId": 20, "signatureDate": "08/06/2018"},
           {"href": "/eli/lta/2021/7", "documentTypeId": 20, "signatureDate": "01/01/2021"}, {"href": "/eli/lta/2025/1", "documentTypeId": 30, "signatureDate": "01/01/2025"}]
    kendt = {i: {"datoer": {"udstedt": u}} for i, u in (("lta-2014-1", "2014-01-01"), ("lta-2018-734", "2018-06-08"), ("lta-2019-9", "2019-03-01"), ("lta-2020-5", "2020-01-01"),
                                                        ("lta-2025-1", "2025-01-01"), ("lta-2024-3", "2024-03-01"), ("lta-2010-2", "2010-01-01"))}
    assert senere_aendret("2016-09-25", byg, None, kendt) == ["lta-2018-734", "lta-2019-9"]
    assert senere_aendret("2025-01-01", byg, "LOV nr 3 af 01/03/2024", kendt) == []
    assert senere_aendret("2020-01-01", None, "BEK nr 3 af 01/03/2024,BEK nr 2 af 01/01/2010", kendt) == ["lta-2024-3"] and senere_aendret("2020-01-01", None, None, kendt) == []
    assert senere_aendret("2016-09-25", byg, None, kendt, {"lta-2019-9"}) == ["lta-2018-734"] and senere_aendret("2020-01-01", None, "BEK nr 3 af 01/03/2024", kendt, {"lta-2024-3"}) == []
    assert senere_aendret("", byg, None, kendt) == [] == senere_aendret("", None, "BEK nr 3 af 01/03/2024", kendt)
    omdoebt = [lov("s", "Bekendtgørelse af lov om sommerhuse", 2013, "historisk", afloeser_mangler=True), lov("u", "Bekendtgørelse af lov om udlejning", 2024, "gældende"),
               lov("g", "Bekendtgørelse af gammel lov", 1990, "historisk", gaeldende_version="u"), lov("h", "Bekendtgørelse af den gamle lov", 1995, "historisk")]
    assert familier(omdoebt, set(), [["s", "u", "findes-ikke"], ["g", "h"]]) == {}
    assert [(x.get("gaeldende_version"), x.get("nyeste_version_afloeser_mangler"), x.get("afloeser_mangler")) for x in omdoebt] == [("u", None, None), (None, None, None), (None, "h", None), (None, None, None)]
    assert all(x["familie_metode"] == "tidslinje" for x in omdoebt) and "familie_metode" not in fam[0]
    straf = [lov("f1", "Bekendtgørelse af lov om fuldbyrdelse af straf m.v.", 2019, "historisk"), lov("f2", "Bekendtgørelse af lov om fuldbyrdelse af straf m.v.", 2023, "historisk"),
             lov("f3", "Bekendtgørelse af lov om fuldbyrdelse af straf m.v.", 2026, "gældende"), lov("f0", "Bekendtgørelse af lov om fuldbyrdelse af straf m.v.", 2010, "gældende"),
             lov("z1", "Bekendtgørelse af lov om zoner", 2020, "gældende"), lov("z2", "Bekendtgørelse af lov om zoner", 2026, "gældende")]
    assert familier(straf, set(), [["f1", "f2"], ["z1"]]) == {}
    assert [x.get("gaeldende_version") for x in straf] == ["f3", "f3", None, None, None, None] and "familie_metode" not in straf[2]
    indfoed = [{**lov(f"i{n}", "Lov om indfødsrets meddelelse", aar, "gældende"), "type": "lov"} for n, aar in ((1, 2024), (2, 2025), (3, 2026))]
    assert familier(indfoed, set(), [["i1"], ["i2"]]) == {} and [x.get("gaeldende_version") for x in indfoed] == [None, None, None]
    gl = {"lta-2013-155": {**lov("lta-2013-155", "Lov om visse produkter", 2013, "historisk"), "type": "lov"},
          "lta-2010-9": lov("lta-2010-9", "Bekendtgørelse af æbleloven", 2010, "historisk", gaeldende_version="lta-2024-1"),
          "lta-2024-500": {**lov("lta-2024-500", "Lov om produkter", 2024, "gældende"), "type": "lov"},
          "lta-2015-10": {**lov("lta-2015-10", "Lov om ændring af lov om visse produkter", 2015, "historisk"), "type": "ændringslov", "dokumentrolle": "ændring"},
          "lta-2020-3": {**lov("lta-2020-3", "Lov om pærer", 2020, "gældende"), "type": "lov"}, "lta-2024-1": lov("lta-2024-1", "Bekendtgørelse af æbleloven", 2024, "gældende")}
    rows = {"lta-2013-155": {"SenereAendringer": "LOV nr 10 af 01/01/2015,LOV nr 3 af 01/01/2020,LOV nr 500 af 01/01/2024"},
            "lta-2010-9": {"SenereAendringer": "LOV nr 500 af 01/01/2024"}, "lta-2015-10": {"ÆndrerI": "LOV nr 155 af 01/01/2013"},
            "lta-2020-3": {"ÆndrerI": "LOV nr 1 af 01/01/2019"}, "lta-2024-500": {"ÆndrerI": "LOV nr 155 af 01/01/2013,LBK nr 9 af 01/01/2010"}}
    assert kandidater(gl, rows) == {"lta-2013-155": ["lta-2024-500"]}
    gammel, ny, lbk = gl["lta-2013-155"] | {"datoer": {"udstedt": "2013-02-20"}}, gl["lta-2024-500"] | {"kilder": [P.RI + "/eli/lta/2024/500/xml"]}, gl["lta-2010-9"] | {"datoer": {"udstedt": "2010-03-04"}}
    bevar = "Regler, der er fastsat i henhold til lov nr. 155 af 20. februar 2013, forbliver i kraft, indtil de ophæves."
    for tekster, gl_, kand, ventet in (
            ([("§ 40", f"§ 40. Loven træder i kraft den 1. juli 2024.\nStk. 2. Lov nr. 155 af 20. februar 2013 om visse produkter ophæves.\nStk. 3. {bevar}")], gammel, ny,
             ("Lov nr. 155 af 20. februar 2013 om visse produkter ophæves.", "§ 40", bevar)),
            ([("§ 9", "§ 9. Lov om æbler, jf. lovbekendtgørelse nr. 9 af 4. marts 2010, ophæves.")], lbk, ny, ("Lov om æbler, jf. lovbekendtgørelse nr. 9 af 4. marts 2010, ophæves.", "§ 9", None)),
            ([("§ 9", "§ 9. Samtidig ophæves:\n1) lov nr. 3 af 1. maj 1999 om pærer,\n2) lov om æbler, jf. lovbekendtgørelse nr. 9 af 4. marts 2010.")], lbk, ny,
             ("2) lov om æbler, jf. lovbekendtgørelse nr. 9 af 4. marts 2010.", "§ 9", None)),
            ([("§ 9", "§ 9. Følgende love ophæves ved lovens ikrafttræden:\n1) Lov om æbler, jf. lovbekendtgørelse nr. 9 af 4. marts 2010.")], lbk, ny,
             ("1) Lov om æbler, jf. lovbekendtgørelse nr. 9 af 4. marts 2010.", "§ 9", None)),
            ([("§ 9", "§ 9. Ministeren kan fastsætte, at lov nr. 155 af 20. februar 2013 ophæves.")], gammel, ny, "afvist"),
            ([("§ 9", "§ 9. Lov om æbler, jf. lovbekendtgørelse nr. 9 af 4. marts 2010, ophæves, bortset fra §§ 8-11.")], lbk, ny, "afvist"),
            ([("§ 9", "§ 9. Lov om æbler, jf. lovbekendtgørelse nr. 9 af 4. marts 2010, ophæves med undtagelse af § 3.")], lbk, ny, "afvist"),
            ([("§ 9", "§ 9. § 2 og § 5 i lov nr. 155 af 20. februar 2013 ophæves.")], gammel, ny, "afvist"),
            ([("§ 9", "§ 9. Retsplejelovens § 7, jf. lovbekendtgørelse nr. 9 af 4. marts 2010, ophæves.")], lbk, ny, "afvist"),
            ([("§ 9", "§ 9. § 14\ni lov om æbler og pærer, jf. lovbekendtgørelse nr. 9 af 4. marts 2010, ophæves.")], lbk, ny, "afvist"),
            ([("§ 9", ("§ 9. Lov om pærer, jf. lovbekendtgørelse nr. 2 af 4. marts 2009, som ændret ved § 3 i lov nr. 1 af 1. maj 2009, og lov om æbler og\n"
                       "pærer, jf. lovbekendtgørelse nr. 9 af 4. marts 2010, ophæves."))], lbk, ny,
             ("Lov om pærer, jf. lovbekendtgørelse nr. 2 af 4. marts 2009, som ændret ved § 3 i lov nr. 1 af 1. maj 2009, og lov om æbler og pærer, jf. lovbekendtgørelse nr. 9 af 4. marts 2010, ophæves.", "§ 9", None)),
            ([("§ 9", "§ 9. Lov om visse produkter, som affattet ved lov nr. 155 af 20. februar 2013, ophæves.")], gammel, ny, "afvist"),
            ([("§ 9", "§ 9. Lov om visse produkter, som ændret ved lov nr. 155 af 20. februar 2013, ophæves.")], gammel, ny, "afvist"),
            ([("§ 9", "§ 9. Lov nr. 9 af 4. marts 2010 om pærer, som ændret ved lov nr. 1 af 1. maj 2009 og lov nr. 155 af 20. februar 2013, ophæves.")], gammel, ny, "afvist"),
            ([("§ 9", "§ 9. Lov nr. 155 af 20. februar 2013 om visse produkter ophæves.")], gammel, gl["lta-2024-1"], "afvist"),
            ([("§ 1", "§ 1. Lov nr. 155 af 20. februar 2013 om visse produkter ophæves.")], gammel, ny | {"navn": "Lov om ophævelse af lov om visse produkter"}, "afvist"),
            ([("§ 9", "§ 9. Lov nr. 155 af 20. februar 2012 om visse produkter ophæves.")], gammel, ny, "afvist"),
            ([], gammel, ny, "uden-tekst")):
        u = afloeser(gl_, kand, tekster)
        assert (u if isinstance(u, str) else (u["ophaevelse"], u["paragraf"], u.get("bevarer_regler"))) == ventet, (tekster, u)
    u = afloeser(gammel, ny, [("§ 40", "§ 40. Lov nr. 155 af 20. februar 2013 om visse produkter ophæves.")])
    assert u == {"vaerdi": "lta-2024-500", "ophaevelse": "Lov nr. 155 af 20. februar 2013 om visse produkter ophæves.", "paragraf": "§ 40",
                 "paragraf_tekst": "§ 40. Lov nr. 155 af 20. februar 2013 om visse produkter ophæves.", "kilder": [P.RI + "/eli/lta/2024/500/xml"],
                 "sikkerhed": "verificeret", "metode": "ophaevelsesbestemmelse", "bevarer_regler": None}
    pdl = [{**lov("lta-2000-429", "Lov om behandling af personoplysninger", 2000, "historisk", afloeser_mangler=True), "type": "lov"},
           lov("lta-2001-1", "Bekendtgørelse af lov om behandling af personoplysninger", 2001, "historisk", nyeste_version_afloeser_mangler="lta-2000-429"),
           {**lov("lta-2018-502", "Databeskyttelsesloven", 2018, "historisk", gaeldende_version="lta-2024-289"), "type": "lov"},
           lov("lta-2024-289", "Bekendtgørelse af databeskyttelsesloven", 2024, "gældende"), {**lov("lta-1990-5", "Lov om x", 1990, "historisk", afloeser_mangler=True), "type": "lov"}]
    pids = {d["id"]: d for d in pdl}
    fund = {"lta-2001-1": {"vaerdi": "lta-2018-502"}, "lta-1990-5": {"vaerdi": "lta-2000-429"}}
    assert foelg_afloeser(pids, fund) == 3
    assert [(d.get("gaeldende_version"), d.get("afloeser_fra"), "afloeser_mangler" in d or "nyeste_version_afloeser_mangler" in d) for d in pdl] == [
        ("lta-2024-289", "lta-2000-429", False), ("lta-2024-289", "lta-2000-429", False), ("lta-2024-289", None, False), (None, None, False), ("lta-2024-289", "lta-1990-5", False)]
    assert pdl[1]["afloeser"] == {"vaerdi": "lta-2018-502"} and "afloeser" not in pdl[0]
    assert [lovled(pids, i) for i in pids] == ["lta-2000-429", "lta-2000-429", "lta-2024-289", "lta-2024-289", "lta-1990-5"] and lovled(pids, "x") == "x"
    nulstil_afloeser(pdl)
    assert [(d.get("gaeldende_version"), d.get("afloeser_mangler"), d.get("nyeste_version_afloeser_mangler"), "afloeser" in d) for d in pdl] == [
        (None, True, None, False), (None, None, "lta-2000-429", False), ("lta-2024-289", None, None, False), (None, None, None, False), (None, True, None, False)]
    reg = {"regering": {"dannet": "2026-06-03"}, "nodes": [{"id": "min-ae", "type": "ministerium", "status": "aktiv", "navn": "Æbleministeriet"}]}
    inst = [{"id": "naevn-ae", "type": "nævn", "navn": "Æblenævnet (ÆN)", "tidligere_navne": [{"navn": "Frugtnævnet"}, {"navn": "Det Gamle Nævn"}]},
            {"id": "naevn-p", "type": "nævn", "navn": "Pærenævnet", "tidligere_navne": [{"navn": "Det Gamle Nævn"}]}, {"id": "lov-x", "type": "lov", "navn": "Lovnævnet"}]
    uk = [udstederkant(afg, "naevn-ae", nu) for nu in (True, False)]
    assert [(k["from"], k["to"], k["sikkerhed"], k["beskrivelse"].endswith("Retsinformation")) for k in uk] == [("naevn-ae", "mt-2001-12", "verificeret", True),
                                                                                                                ("naevn-ae", "mt-2001-12", "sandsynlig", False)]
    assert uk[1]["beskrivelse"] == uk[0]["beskrivelse"] + " (under et tidligere navn)" and uk[0]["kilder"] == [P.RI + "/eli/mt/2001/12"]
    her = {"her": [("§ 5", "Afgørelser kan påklages til Æblenævnet."), ("§ 6", "Klage over Pærenævnet indgives til Æblenævnet."), ("§ 5", "x")], "afgoerelse_af": ["naevn-p", "naevn-p"]}
    lov12 = {"id": "lta-2012-1", "kilder": ["k1", "k2"], "status": {"vaerdi": "gældende", "pr": "2026-11-23"}}
    assert bestemmelseskant(lov12, "naevn-ae", "klageinstans", her, ["lta-2018-734"]) == {
        "from": "naevn-ae", "type": "klageinstans", "to": "lta-2012-1", "beskrivelse": "Afgørelser kan påklages til Æblenævnet.", "kilder": ["k1"], "sikkerhed": "sandsynlig",
        "metode": BESTEMMELSE, "to_bestemmelse": ["§ 5", "§ 6"], "afgoerelse_af": ["naevn-p"], "senere_aendret_ved": ["lta-2018-734"]}
    ophaevet = bestemmelseskant({**lov12, "status": {"vaerdi": "historisk", "pr": "2026-11-23"}}, "naevn-ae", "tilsyn", {"her": her["her"][:1], "afgoerelse_af": []}, [])
    assert ophaevet["dokumentstatus"] == "historisk" and not {"afgoerelse_af", "senere_aendret_ved"} & set(ophaevet)
    assert bestemmelseskant(lov12, "naevn-ae", "tilsyn", {**her, "omdoebt_ved": ["lta-2026-7", "lta-2026-7"]}, ["lta-2026-7"])["omdoebt_ved"] == ["lta-2026-7"]
    gl, bliver = bestemmelseskant(lov12, "naevn-ae", "klageinstans", her, ["lta-2018-734"]), bestemmelseskant(lov12, "naevn-ae", "tilsyn", her, ["lta-2018-734"])
    raekke = lambda **f: {"kant": "naevn-ae|klageinstans|lta-2012-1", "aendret_ved": "lta-2018-734", "ny_node": "", "ny_bestemmelse": "", "ny_saetning": "", "grund": "§ 5 ophæves", **f}
    kat12 = lambda: {"lta-2012-1": dict(lov12), "lta-2018-734": {"id": "lta-2018-734", "kilder": ["k734", "k735"]}}
    flyt, aendring = raekke(ny_node="naevn-p", ny_bestemmelse="§ 9", ny_saetning="Afgørelser kan påklages til Pærenævnet."), lambda a: "§ 9 affattes således: Afgørelser kan påklages til Pærenævnet. § 2"
    assert ret_foraeldede([gl, bliver], [raekke()], k12 := kat12(), set(), lambda a: None) == [bliver] and k12["lta-2012-1"]["foraeldede_kanter"] == [{"from": "naevn-ae", "type": "klageinstans", "aendret_ved": ["lta-2018-734"]}]
    assert ret_foraeldede([gl, bliver], [flyt], k12 := kat12(), {"naevn-p"}, aendring) == [bliver, {
        "from": "naevn-p", "type": "klageinstans", "to": "lta-2012-1", "beskrivelse": "Afgørelser kan påklages til Pærenævnet.", "kilder": ["k734"], "sikkerhed": "sandsynlig",
        "metode": BESTEMMELSE, "to_bestemmelse": ["§ 9"], "senere_aendret_ved": ["lta-2018-734"], "affattet_ved": "lta-2018-734"}]
    assert k12["lta-2012-1"]["foraeldede_kanter"] == [{"from": "naevn-ae", "type": "klageinstans", "aendret_ved": ["lta-2018-734"], "ny_instans": "naevn-p"}]
    assert ret_foraeldede([gl, {**bliver, "from": "naevn-p", "type": "klageinstans"}], [flyt], kat12(), {"naevn-p"}, aendring) == [{**bliver, "from": "naevn-p", "type": "klageinstans"}]
    assert ret_foraeldede([gl], [raekke(ny_node="naevn-p")], k12 := kat12(), {"naevn-p"}, lambda a: None) == [] and k12["lta-2012-1"]["foraeldede_kanter"][0]["ny_instans"] == "naevn-p"
    for kanter_, r, tekst_ in (([bliver], raekke(), aendring), ([{**gl, "metode": METODE}], raekke(), aendring), ([gl], raekke(aendret_ved="lta-2018-734,lta-2099-1"), aendring),
                               ([gl], raekke(ny_node="naevn-findes-ikke"), aendring), ([gl], flyt, lambda a: None), ([gl], {**flyt, "ny_saetning": "Afgørelser kan påklages til Blommenævnet."}, aendring)):
        try:
            ret_foraeldede(kanter_, [r], kat12(), {"naevn-p"}, tekst_)
            raise AssertionError(r)
        except SystemExit as ex:
            assert FORAELDEDE.name in str(ex) and r["kant"] in str(ex), ex
    aen = lambda d, nyt="": f"<AendringsNummer><Aendring><AendringDefinition><Exitus>{d}</Exitus></AendringDefinition><AendringAktion><AendringNyTekst>{nyt}</AendringNyTekst></AendringAktion></Aendring></AendringsNummer>"
    ikr = lambda x: f"<IkraftCentreretParagraf><Stk><Exitus><Linea><Char>{x}</Char></Linea></Exitus></Stk></IkraftCentreretParagraf><Bilag><Char>Direktivet træder i kraft på tyvendedagen.</Char></Bilag>"
    aexml = ("<Linea><Char>I bekendtgørelse nr. 12 af 3. marts 2015 om æbler, som ændret ved bekendtgørelse nr. 40 af 1. maj 2019, foretages følgende ændringer:</Char></Linea>"
             + aen("<Linea><Char>Overalt i bekendtgørelsen ændres »Frugt\u200dstyrelsen« til:</Char></Linea><Linea><Char>»Æblestyrelsen«, og »Frugtstyrelsens« ændres til: »Æblestyrelsens«.</Char></Linea>")
             + aen('<Linea><Char>I </Char><Char signiChar="AendringURN">§ 3</Char><Char> og § 7 ændres »Æblestyrelsen« til: »Pærestyrelsen«.</Char></Linea>')
             + aen("<Linea><Char>§ 9 affattes således:</Char></Linea>", "<Paragraf><Char>Overalt i loven ændres »Æblestyrelsen« til: »Pærestyrelsen«. Reglen træder i kraft den 1. januar 2030.</Char></Paragraf>")
             + "<Linea><Char>I lov om pærer, jf. lovbekendtgørelse nr. 77 af 2. februar 2020, foretages følgende ændring:</Char></Linea>"
             + aen('<Linea><Char>Overalt i</Char><Char signiChar="AendringURN">§ 60</Char><Char>ændres »Frugtnævnet« til: »Pærenævnet«.</Char></Linea>')
             + aen("<Linea><Char>Overalt i loven, bortset fra i § 22 og § 8, stk. 3, ændres »Frugtnævnet« til: »Pærenævnet«, »Nævnet« og »nævnet« til: »Klagenævnet«.</Char></Linea>")
             + "<Linea><Char>I lov om blommer foretages følgende ændring:</Char></Linea>" + aen("<Linea><Char>Overalt i loven ændres »Frugtnævnet« til: »Pærenævnet«.</Char></Linea>"))
    assert omdoebninger(aexml) == [("lta-2015-12", set(), "Frugtstyrelsen", "Æblestyrelsen"), ("lta-2015-12", set(), "Frugtstyrelsens", "Æblestyrelsens"),
                                   ("lta-2015-12", set(), "Æblestyrelsen", "Pærestyrelsen", {"3", "7"}), ("lta-2020-77", set(), "Frugtnævnet", "Pærenævnet", {"60"}),
                                   ("lta-2020-77", {"22", "8", "3"}, "Frugtnævnet", "Pærenævnet")]
    assert omdoebninger(aen("<Linea><Char>Overalt i loven ændres »Frugtnævnet« til: »Pærenævnet«.</Char></Linea>")) == []
    assert [basisforskrift(x) for x in (
        "I bekendtgørelse nr. 41. af 21. januar 1998 om personel i redningsberedskabet som ændret ved § 7, stk. 2, i bekendtgørelse nr. 49 af 27. januar 2006 foretages følgende ændring:",
        "I lov om tillæg til lov nr. 475 af 1. oktober 1945 om erstatning til besættelsestidens ofre, jf. lovbekendtgørelse nr. 282 af 14. marts 2013, foretages følgende ændring:",
        "I lov om dykkerarbejde og dykkermateriel m.v., jf. lovbekendtgørelse nr. 18 af 7. januar 2000, som sat i kraft for Grønland ved anordning nr. 728 af 19. august 2003, foretages følgende ændringer:",
        "I bekendtgørelse nr. 1289 af 15. november 2013 om æbler foretages efter bemyndigelse følgende ændringer:", "I lov om blommer foretages følgende ændring:",
        "I bekendtgørelse nr. 12 af 3. marts 2015 om æbler udstedt i medfør af lov om frugt, som ændret ved lov nr. 5 af 3. maj 2021, jf. lovbekendtgørelse nr. 9 af 1. juni 2021, foretages følgende ændring:")] == [
            ("lta-1998-41", "1998-01-21"), ("lta-2013-282", "2013-03-14"), None, ("lta-2013-1289", "2013-11-15"), None, ("lta-2015-12", "2015-03-03")]
    par = lambda x: f"<AendringCentreretParagraf><Linea><Char>{x}</Char></Linea>"
    overalt = lambda u="": aen(f"<Linea><Char>Overalt i bekendtgørelsen{u} ændres »Frugtstyrelsen« til: »Æblestyrelsen«.</Char></Linea>")
    frugt = lambda b, u=set(): [(b, u, "Frugtstyrelsen", "Æblestyrelsen")]
    assert omdoebninger(par("I bekendtgørelse nr. 1289 af 15. november 2013 om æbler foretages efter bemyndigelse følgende ændringer:") + overalt()) == frugt("lta-2013-1289")
    assert omdoebninger(par("I bekendtgørelse nr. 12 af 3. marts 2015 om æbler foretages følgende ændring:") + overalt() + par("Bekendtgørelse nr. 77 af 2. februar 2020 om pærer ændres således:") + overalt()) == frugt("lta-2015-12")
    assert omdoebninger(par("I lov om dykkerarbejde, jf. lovbekendtgørelse nr. 18 af 7. januar 2000, som sat i kraft for Grønland ved anordning nr. 728 af 19. august 2003, foretages følgende ændring:") + overalt()) == []
    assert omdoebninger(par("I bekendtgørelse nr. 12 af 3. marts 2015 om æbler foretages følgende ændringer:") + aen(
        "<Linea><Char>§ 9 affattes således:</Char></Linea>", "<Linea><Char>I bekendtgørelse nr. 99 af 1. maj 2019 om pærer foretages følgende ændring:</Char></Linea>") + overalt()) == frugt("lta-2015-12")
    assert [omdoebninger(par("I bekendtgørelse nr. 12 af 3. marts 2015 om æbler foretages følgende ændring:") + overalt(u))[0][1] for u in (
        ", bortset fra § 10 a,", ", bortset fra i § 2, nr. 14, 1. pkt., og nr. 18, 3. pkt.,", ", bortset fra §§ 5-7,", ", bortset fra §§ 5 til 7,", ", bortset fra i kapitel 3,", ", bortset fra i bilag 1,")] == [
            {"10"}, {"2", "14", "1", "18", "3"}, None, None, None, None]
    kun = lambda x: omdoebninger(par("I bekendtgørelse nr. 12 af 3. marts 2015 om æbler foretages følgende ændring:") + aen(f"<Linea><Char>{x} ændres »Frugtstyrelsen« til: »Æblestyrelsen«.</Char></Linea>"))
    assert [kun(x)[0][4] for x in ("I § 23, stk. 1, og § 24, stk. 1,", "I § 8, stk. 1 og 2, og § 9, stk. 1, 1. pkt., og stk. 2,", "I § 16 C, stk. 4, nr. 2,", "To steder i § 5")] == [
        {"23", "24"}, {"8", "9"}, {"16 c"}, {"5"}]
    assert not any(kun(x) for x in ("I §§ 5-7", "I §§ 5 og 7", "I § 5-7", "I bilag 1", "I overskriften til § 5", "I § 5 og bilag 1", "I kapitel 3", "I § 5 og overskriften før § 7"))
    apar = lambda nr, x: f"<AendringCentreretParagraf><Explicatus>§ {nr}</Explicatus><Linea><Char>{x}</Char></Linea>"
    anr = lambda nr, d, nyt="": aen(f"<Linea><Char>{d}</Char></Linea>", nyt).replace("<AendringsNummer>", f"<AendringsNummer><Explicatus>{nr}.</Explicatus>")
    ikp = lambda *stk: "<IkraftCentreretParagraf><Explicatus>§ 40</Explicatus>" + "".join(
        f"<Stk><Explicatus>Stk. {n}.</Explicatus><Exitus><Linea><Char>{x}</Char></Linea></Exitus></Stk>" for n, x in enumerate(stk, 1)) + "</IkraftCentreretParagraf>"
    tokl = (apar(1, "I bekendtgørelse nr. 12 af 3. marts 2015 om æbler foretages følgende ændringer:") + anr(1, "Overalt i bekendtgørelsen ændres »Frugtstyrelsen« til: »Æblestyrelsen«.")
          + anr(2, "I § 23 ændres »Frugtnævnet« til: »Pærenævnet«."))
    assert sted(tokl, tokl.index("Overalt")) == ("1", "1") and sted(tokl, tokl.index("I § 23")) == ("1", "2") and sted(tokl, 0) == ("", "") == sted(aexml, len(aexml))
    assert sted(tokl + "<AendringCentreretParagraf><Linea>", len(tokl) + 40) == ("", "") and sted(tokl + apar(2, "I lov om pærer foretages følgende ændring:"), len(tokl) + 99) == ("2", "")
    assert omdoebninger(tokl, None, {"pærenævnet": "x"}) == omdoebninger(tokl) == omdoebninger(tokl, None, {"frugtnævnet": "x"}) and omdoebninger(tokl, None, {"frugtstyrelsen": "x"}) == omdoebninger(tokl)[:1]
    assert {len(x) for x in omdoebninger(aexml)} == {4, 5} and {len(x) for x in omdoebninger(aexml, None, {})} == {4}
    assert omdoebninger(tokl, lambda s: s == ("1", "2")) == [("lta-2015-12", set(), "Frugtnævnet", "Pærenævnet", {"23"})] and len(omdoebninger(tokl, lambda s: True)) == 2 == len(omdoebninger(tokl))
    syv = [*frugt("lta-2015-12"), *frugt("lta-2020-77"), *frugt("lta-2015-12", None)]
    ns = {"lta-2025-6": ([], []), "lta-2026-7": (syv, syv), "lta-2027-1": ([], frugt("lta-2015-12")), "lta-2027-2": (frugt("lta-2015-12"), [*frugt("lta-2015-12"), *frugt("lta-2020-77")])}
    assert gaeldende_skift(["lta-2027-2"], ns, {"lta-2015-12"}) == ([("lta-2027-2", [(set(), "Frugtstyrelsen", "Æblestyrelsen")])], set(), set()) and gaeldende_skift(["lta-2027-2"], ns, {"lta-2020-77"}) == ([], {"lta-2027-2"}, set())
    assert gaeldende_skift(["lta-2025-6", "lta-2026-7", "lta-2027-1"], ns, {"lta-2015-12"}) == ([("lta-2026-7", [(set(), "Frugtstyrelsen", "Æblestyrelsen")])], {"lta-2027-1"}, {"lta-2026-7"})
    assert gaeldende_skift(["lta-2026-7"], ns, {"lta-2019-1"}) == ([], set(), set()) == gaeldende_skift([], ns, {"lta-2015-12"})
    assert i_kraft(aexml + ikr("Bekendtgørelsen træder i kraft den 30. maj 2026."), "2026-11-12") and not i_kraft(aexml + ikr("Bekendtgørelsen træder i kraft den 1. januar 2027."), "2026-11-12")
    assert i_kraft(aexml + ikr("Loven træder i kraft den 1. juli 2024, jf. dog stk. 2. Stk. 2. § 2 træder i kraft den 1. januar 2025."), "2026-11-12") and not i_kraft(aexml, "2026-11-12")
    efter = "Loven træder i kraft dagen efter bekendtgørelsen i Lovtidende"
    assert not any(i_kraft(aexml + ikr(x), "2026-11-12", "2021-03-28") for x in (
        "Loven træder i kraft den 1. juli 2024, jf. dog stk. 2. Stk. 2. § 2 træder i kraft den 1. januar 2027.", efter + ", jf. dog stk. 2. Stk. 2. § 2 træder i kraft den 1. januar 2027.",
        "Loven træder i kraft den 1. juli 2024. Stk. 2. Ministeren fastsætter tidspunktet for ikrafttræden af § 2.", "Tidspunktet for lovens ikrafttræden fastsættes af ministeren.",
        efter + ". Stk. 2. Ministeren fastsætter tidspunktet for ikrafttræden af § 2.", "Loven træder i kraft ved bekendtgørelsen i Lovtidende.", "§ 2 træder i kraft på forskellige tidspunkter.",
        "Loven træder i kraft den 1. juli 2024. Stk. 2. § 2 træder dog først i kraft den 1. januar 2030.", "Loven træder i kraft den 1. juli 2024. Stk. 2. § 1, nr. 4, træder dog i kraft den 1. januar 2030.",
        "Loven træder i kraft den 1. juli 2024. Stk. 2. § 2 træder tidligst i kraft den 1. januar 2030.", "Bekendtgørelsen træder i kraft den 12. november 2008. Dog træder § 1, nr. 4, i kraft den 1. juli 2027.",
        "Loven træder i kraft den 1. marts 2012. §§ 70 og 71 træder dog i kraft efter justitsministerens nærmere bestemmelse.", "Loven træder i kraft den 1. juli 2024. Dog træder § 2, stk. 1, 1. pkt., i kraft den 1. januar 2030.",
        "Loven træder i kraft den 1. juli 2024. Stk. 2. § 2 træder den 1. januar 2030 i kraft.", "Loven træder i kraft den 1. juli 2024. Stk. 2. § 2 træder " + "æ" * 80 + " i kraft den 1. januar 2030."))
    assert all(i_kraft(aexml + ikr(f"Loven træder i kraft den 1. juli 2024. Stk. 2. § 2 træder {x} i kraft den 1. januar 2030."), "2026-11-12") for x in ("æ" * 81, "for så vidt angår gebyrer m.v.", "sammen med kap. 3"))
    assert all(i_kraft(aexml + ikr(x), "2026-11-12") for x in (
        "Loven træder i kraft den 1. juli 2024. Stk. 2. § 2 træder dog først i kraft den 1. januar 2025.", "Bekendtgørelsen træder i kraft den 12. november 2008. Dog træder § 1, nr. 4, i kraft den 1. juli 2009.",
        "Bekendtgørelsen træder i stedet for bekendtgørelse nr. 5. Den træder i kraft den 12. november 2026.", "Bekendtgørelsen træder i kraft den 12. november 2026."))
    assert [i_kraft(aexml + ikr(efter + "."), "2026-11-12", dag) for dag in ("2021-03-28", "2026-11-11", "2026-11-12", "2026-11-13", None)] == [True, True, False, False, False]
    assert i_kraft(aexml + ikr(efter + ", jf. dog stk. 2. Stk. 2. § 1 træder i kraft den 1. februar 2026."), "2026-11-12", "2026-01-20") and not i_kraft(aexml + ikr(efter + "."), "2026-11-12")
    assert i_kraft(aexml + ikr("Bekendtgørelsen træder i kraft 1. oktober 2019."), "2026-11-12") and not i_kraft(aexml + ikr("Bekendtgørelsen træder i kraft 1. januar 2027."), "2026-11-12")
    led409 = ikp("Loven træder i kraft den 1. maj 2025, jf. dog stk. 2 og 3.",
                 "§ 1, nr. 1-14, skatteindberetningslovens § 55 a, stk. 1, som affattet ved denne lovs § 1, nr. 15, § 1, nr. 16-18, § 2, nr. 1, 3 og 4, og § 3 træder i kraft den 1. januar 2026.",
                 "Skatteindberetningslovens § 55 a, stk. 2 og 3, som affattet ved denne lovs § 1, nr. 15, træder i kraft den 1. januar 2028.")
    klausul = lambda x, idag, *steder, **f: [i_kraft(x, idag, sted=s, **f) for s in steder]
    assert klausul(led409, "2026-12-20", ("3", "1"), ("1", "14"), ("1", "15"), ("2", "2"), ("2", "3"), ("4", "1"), ("55", "1")) == [True, True, False, True, True, True, True] and not i_kraft(led409, "2026-12-20")
    assert klausul(led409, "2025-12-31", ("3", "1"), ("2", "2"), ("2", "4"), ("1", "")) == [False, True, False, False] and klausul(led409, "2025-04-30", ("2", "2")) == [False]
    assert [ikraftdato(led409, None, s) for s in (("3", "1"), ("2", "2"), ("1", "15"), ("", "1"))] == ["2026-01-01", "2025-05-01", "2028-01-01", "2028-01-01"]
    led1711 = ikp("Loven træder i kraft den 1. april 2019, jf. dog stk. 2-4.", "§ 35 træder i kraft den 1. januar 2019.", "Børne- og socialministeren fastsætter tidspunktet for ikrafttræden af § 9.",
                  "Justitsministeren fastsætter tidspunktet for ikrafttræden af § 15, nr. 2 og 3. Ministeren kan herunder fastsætte, at bestemmelserne træder i kraft på forskellige tidspunkter.")
    assert klausul(led1711, "2026-12-20", ("35", "1"), ("9", "1"), ("15", "2"), ("15", "1"), ("2", "6")) == [True, False, False, True, True] and klausul(led1711, "2019-02-01", ("35", "1")) == [False]
    assert klausul(led1711, "2026-12-20", ("9", "1"), ("15", "3"), sat="2020-01-01") == [False, False] and not i_kraft(led1711, "2026-12-20")
    led710 = "<Paragraf><Explicatus>§ 7</Explicatus><Stk><Linea><Char>Erhvervsministeren fastsætter tidspunktet for lovens ikrafttræden.</Char></Linea></Stk></Paragraf>" + ikp(
        "Loven gælder ikke for Færøerne og Grønland, jf. dog stk. 2.", "§§ 2-4 kan ved kongelig anordning helt eller delvis sættes i kraft for Grønland. Lovens bestemmelser kan sættes i kraft på forskellige tidspunkter.")
    assert klausul(led710, "2026-12-20", ("2", "1")) == [False] and klausul(led710, "2026-12-20", ("2", "1"), ("6", ""), sat="2025-09-01") == [True, True] and klausul(led710, "2026-12-20", ("2", "1"), sat="2027-01-01") == [False]
    assert klausul(ikp("Klimaministeren fastsætter tidspunktet for lovens ikrafttræden og kan herunder fastsætte, at dele af loven træder i kraft på forskellige tidspunkter."), "2026-12-20", ("1", "1"), sat="2025-09-01") == [True]
    led729 = ikp(efter + ", jf. dog stk. 2-4.", "§ 2, nr. 11, træder i kraft den 5. december 2026.", "Erhvervsministeren fastsætter tidspunktet for ikrafttrædelse af § 7.", "§ 5, nr. 2 og 3, træder i kraft den 10. januar 2030.")
    assert klausul(led729, "2026-12-20", ("5", "1"), ("5", "2"), ("7", "1"), ("2", "11"), ("12", "1"), bekendtgjort="2026-09-01") == [True, False, False, True, True]
    assert klausul(led729, "2026-12-01", ("2", "11"), ("2", "1"), bekendtgjort="2026-09-01") == [False, True] and klausul(led729, "2026-12-20", ("5", "1"), ("12", "1")) == [False, False]
    assert klausul(ikp("§ 5 træder i kraft ved bekendtgørelsen i Lovtidende.", "§§ 1-4 træder i kraft den 1. juli 2021."), "2026-12-20", ("2", "1"), ("5", "1"), ("6", "1")) == [True, False, False]
    assert klausul(ikp("Bekendtgørelsen træder i kraft den 12. november 2008. Dog træder § 1, nr. 4, i kraft den 1. juli 2027."), "2026-12-20", ("1", "4"), ("1", "5")) == [False, True]
    assert klausul(ikp("Loven træder i kraft den 1. juli 2024.", "§ 1, nr. 5, træder i kraft den 1. januar 2023 og ophæves den 1. januar 2024."), "2026-12-20", ("1", "5"), ("1", "6")) == [False, True]
    assert klausul(ikp("Loven træder i kraft den 1. juli 2024.", "§ 1, nr. 5 samt 7, træder i kraft den 1. januar 2030."), "2026-12-20", ("1", "7"), ("2", "1")) == [False, False]
    assert klausul(ikp("Loven træder i kraft den 1. juli 2024.", "§ 1, nr. 12, 15 og nr. 43, og § 3, nr. 2-4, træder i kraft den 1. januar 2030."), "2026-12-20", ("1", "43"), ("3", "3"), ("1", "13"), ("3", "5")) == [
        False, False, True, True]
    assert klausul(ikp("Loven træder i kraft den 1. juli 2024.", "Loven finder ikke anvendelse for klager over afgørelser, der træffes, før loven træder i kraft."), "2026-12-20", ("1", "1")) == [False]
    assert klausul(ikp("Loven træder i kraft den 1. juli 2024.", "Ministeren kan fastsætte, at § 19 i lov om æbler som affattet ved denne lovs § 1, nr. 10, træder i kraft på et andet tidspunkt."), "2026-12-20", ("1", "10"), ("1", "9")) == [
        False, True]
    g26 = "Loven træder i kraft den 1. juli 2026."
    ell = ikp(g26, "§ 1, nr. 1, træder i kraft den 1. januar 2027, og § 1, nr. 2, den 1. januar 2028.", "§ 5 træder i kraft den 1. januar 2027, § 6 den 1. januar 2028 og § 7 1. januar 2029.",
              "§ 11 træder i kraft den 1. januar 2027, og § 12 den 1. januar 2028, og § 13 træder i kraft den 1. januar 2029.")
    assert [ikraftdato(ell, None, s) for s in (("1", "1"), ("1", "2"), ("1", "3"), ("5", "1"), ("6", "1"), ("7", "1"), ("8", "1"), ("12", "1"), ("13", "1"))] == [
        "2027-01-01", "2028-01-01", "2026-07-01", "2027-01-01", "2028-01-01", "2029-01-01", "2026-07-01", "2028-01-01", "2029-01-01"]
    assert not i_kraft(ikp(g26, "§ 1, nr. 1, træder i kraft den 1. august 2026, og § 1, nr. 2, den 1. januar 2028."), "2026-12-20") and i_kraft(ikp(g26, "§ 1, nr. 1, træder i kraft den 1. august 2026."), "2026-12-20")
    assert all(klausul(ikp(g26, f"§ 4 {x} den 1. januar 2030."), "2026-12-20", ("4", "1"), ("5", "1")) == [False, True] and not i_kraft(ikp(g26, f"§ 4 {x} den 1. januar 2030."), "2026-12-20")
               for x in ("har virkning fra", "får virkning fra og med", "finder anvendelse fra"))
    assert klausul(ikp(g26, "§ 4 har virkning fra den 1. januar 2025.", "Overtagelsen efter § 5 sker med virkning fra den 1. januar 2030.", "§ 6 har virkning fra og med indkomståret 2030.",
                       "Med virkning fra den 1. januar 2030 nedlægges nævnet efter § 7."), "2026-12-20", ("4", "1"), ("5", "1"), ("6", "1"), ("7", "1")) == [True, True, True, True]
    kun_virkning = ikp("Bekendtgørelsen har virkning fra den 1. september 2022.", "§ 2 har virkning fra den 1. januar 2023, og § 3 den 1. januar 2024.")
    assert klausul(kun_virkning, "2026-12-20", ("1", "1"), ("2", "1"), ("3", "1")) == [False, False, False] and not i_kraft(kun_virkning, "2026-12-20")
    assert [ikraftdato(ikp(g26, "§ 2 har virkning fra den 1. januar 2027, og § 3 den 1. januar 2028."), None, s) for s in (("2", "1"), ("3", "1"), ("4", "1"))] == ["2027-01-01", "2028-01-01", "2026-07-01"]
    assert [ikraftdato(ikp(g26, "§ 2 træder i kraft den 1. januar 2027, jf. § 4, stk. 2, i lov nr. 558 af 27. maj 2030."), None, s) for s in (("2", "1"), ("4", "1"))] == ["2027-01-01", "2026-07-01"]
    assert klausul(ikp(g26, "Bestemmelsen i § 9 a, for svin under 40 kg, finder anvendelse fra den 1. april 2031.", "For virksomheder, der inden den 1. januar 2025 har haft anlæg, har § 1, nr. 2, 5 og 6, virkning fra den 1. januar 2035."),
                   "2026-12-20", ("1", "1"), ("9", "1"), ("1", "5"), ("", "1")) == [True, True, False, False]
    assert all(klausul(ikp(g26, x), "2026-12-20", ("2", "1"), ("7", "1"), sat="2026-08-01") == [False, True] and not i_kraft(ikp(g26, x), "2026-12-20") for x in (
        "Justitsministeren fastsætter efter forhandling med erhvervsministeren tidspunktet for ikrafttræden af §§ 1-3.", "Ikrafttrædelsen af § 2 fastsættes ved kongelig anordning.",
        "Erhvervsministeren fastsætter efter høring af skatteministeren tidspunktet for ikrafttrædelsen af §§ 2-4, 19 og 20.", "Tidspunktet for ikrafttræden af §§ 2-4 fastsættes af klima-, energi- og forsyningsministeren.",
        "§ 2 sættes i kraft af ministeren.", "Erhvervs- og vækstministeren fastsætter ikrafttrædelsestidspunktet for § 75 a i lov om æbler som affattet ved denne lovs § 2, nr. 1.", "Ikrafttrædelsestidspunktet for § 2 fastsættes af ministeren."))
    assert klausul(ikp(g26, "Tidspunktet for ikrafttræden af §§ 18-20 og kapitlerne 3-6 og 12 fastsættes af klima-, energi- og forsyningsministeren."), "2026-12-20", ("18", "1"), ("2", "1")) == [False, False]
    assert all(klausul(ikp(g26, x), "2026-12-20", ("2", "1")) == [True] and i_kraft(ikp(g26, x), "2026-12-20") for x in (
        "Kulturministeren kan fastsætte nærmere overgangsbestemmelser i forbindelse med lovens ikrafttræden.", "Efter lovens ikrafttræden kan der fastsættes regler efter § 2.",
        "Sundhedsministeren kan fastsætte nærmere regler om påbud efter § 2 og om tidspunktet for disses ikrafttræden.", "Senest 5 år efter lovens ikrafttræden fastsætter kulturministeren den fremtidige støtte efter § 2.",
        "Dagpenge efter § 2 og efter anordning om ikrafttræden af lov om forsikring mod følger af ulykkestilfælde fastsættes til det dobbelte af grundrenten."))
    assert klausul(ikp("Loven træder i kraft efter erhvervsministerens nærmere bestemmelse."), "2026-12-20", ("1", "1"), sat="2025-09-01") == [True]
    vederlag = ikp("Bekendtgørelsen træder i kraft den 1. januar 2024, således at dens bestemmelser finder anvendelse ved fastsættelse af vederlaget i sager, hvor arbejdet er udført efter dette tidspunkt.")
    assert klausul(vederlag, "2026-12-20", ("1", "1")) == [True] and i_kraft(vederlag, "2026-12-20") and ikraftdato(vederlag, None, ("1", "1")) == "2024-01-01"
    assert klausul(ikp("Loven træder i kraft på det tidspunkt, som ministeren fastsætter."), "2026-12-20", ("1", "1")) == [False] and not i_kraft(ikp("Loven træder i kraft på det tidspunkt, som ministeren fastsætter."), "2026-12-20")
    assert klausul(ikp("Ministeren fastsætter tidspunktet for lovens ikrafttræden. Ministeren kan herunder bestemme, at ændringerne træder i kraft på forskellige tidspunkter."), "2026-12-20", ("1", "1"), sat="2025-09-01") == [True]
    assert all(klausul(ikp(g26, f"§ 3 i lov om æbler, jf. {x} 2, {fork} A, træder i kraft den 1. januar 2030."), "2026-12-20", ("3", "1"), ("4", "1")) == [False, True]
               for x, fork in (("bilag", "nr."), ("kapitel", "stk."), ("bilag", "jf."), ("bilag", "1. pkt.")))
    ordre = lambda *par: "".join(f"<Paragraf><Explicatus>§ {n}.</Explicatus><Stk><Linea><Char>{x}</Char></Linea></Stk></Paragraf>" for n, x in enumerate(par, 1))
    lov710 = "Lov nr. 710 af 20. juni 2025 om ændring af lov om Det Centrale Virksomhedsregister, selskabsloven og forskellige andre love (Begrænsning af adgangen til oplysninger om reelle ejere) sættes i kraft."
    assert sat_i_kraft(ordre(lov710, "Bekendtgørelsen træder i kraft den 1. september 2025.")) == {"lta-2025-710|2025-06-20": "2025-09-01"}
    lov40 = "§ 40 i lov om æbler, jf. lovbekendtgørelse nr. 22 af 8. januar 2026, sættes i kraft."
    assert sat_i_kraft(ordre(lov40, "Bekendtgørelsen træder i kraft den 1. januar 2027.")) == {"lta-2026-22|2026-01-08|40": "2027-01-01"}
    assert not any(sat_i_kraft(ordre(x, y)) for x, y in (
        ("§ 1, nr. 5 og 6, i lov nr. 368 af 9. april 2019 om ændring af lov om sommerhuse og campering m.v. sættes i kraft.", "Bekendtgørelsen træder i kraft den 10. januar 2021."),
        ("Lov nr. 275 af 27. marts 2017 om Haagerkonventionen af 2007 og § 9 i lov nr. 1711 af 27. december 2018 om ændring af forældreansvarsloven sættes i kraft.", "Bekendtgørelsen træder i kraft den 1. juli 2025."),
        ("Lov nr. 1387 af 5. oktober 2022 om en indefrysningsordning sættes i kraft den 1. november 2022, jf. dog stk. 2.", "Bekendtgørelsen træder i kraft den 1. november 2022."),
        (lov710, "Bekendtgørelsen træder i kraft den 1. september 2025, jf. dog stk. 2. § 1 træder i kraft den 1. januar 2027."), (lov710, "Ministeren fastsætter tidspunktet for bekendtgørelsens ikrafttræden."),
        (lov710, "Bekendtgørelsen har virkning fra den 1. september 2025."),
        (lov710.replace("sættes i kraft", "ophæves"), "Bekendtgørelsen træder i kraft den 1. september 2025.")))
    indl = lambda x: f"<AendringCentreretParagraf><Linea><Char>{x}</Char></Linea>"
    nyxml = (indl("I bekendtgørelsen nr. 12 af 3. marts 2015 om æbler, som ændret ved bekendtgørelse nr. 40 af 1. maj 2019, foretages efter bemyndigelse følgende ændringer:")
             + aen("<Linea><Char>Indledningen</Char><Char> affattes således:</Char></Linea>", "<Indledning><Char>I medfør af § 5 i lov om æbler fastsættes:</Char></Indledning>")
             + aen("<Linea><Char>Fodnoten til bekendtgørelsens titel affattes således:</Char></Linea>").replace("<AendringNyTekst>", "<AendringNyTekst /><AendringNyTekst><Nota>1) Ny note.</Nota>")
             + aen("<Linea><Char>I indledningen ændres »§ 5« til: »§ 6«.</Char></Linea>") + aen("<Linea><Char>I bilag 1 affattes indledningen til pkt. 2 således:</Char></Linea>", "<Char>x</Char>")
             + aen("<Linea><Char>Fodnoten til § 5 affattes således:</Char></Linea>", "<Nota>2) y</Nota>") + aen("<Linea><Char>§ 9 affattes således:</Char></Linea>", "<Paragraf><Indledning>z</Indledning></Paragraf>")
             + indl("I lov om pærer, jf. lovbekendtgørelse nr. 77 af 2. februar 2020, foretages følgende ændringer:") + aen("<Linea><Char>Fodnoten til lovens titel ophæves.</Char></Linea>")
             + aen("<Linea><Char>Indledningen affattes således: »I medfør af § 1 fastsættes:«</Char></Linea>")
             + indl("Bekendtgørelsen træder i kraft den 1. juli 2026.") + aen("<Linea><Char>Indledningen affattes således:</Char></Linea>", "<Indledning>u</Indledning>")
             + indl("I lov om blommer, som ændret ved lov nr. 5 af 3. maj 2021, foretages følgende ændring:") + aen("<Linea><Char>Fodnoten til lovens titel affattes således: »1) Loven gennemfører direktiv 2012/27/EU.«</Char></Linea>"))
    assert indsat(nyxml) == [("lta-2015-12|2015-03-03", "praeambel", "<Indledning><Char>I medfør af § 5 i lov om æbler fastsættes:</Char></Indledning>"), ("lta-2015-12|2015-03-03", "noter", "<Nota>1) Ny note.</Nota>"),
                             ("lta-2020-77|2020-02-02", "noter", ""), ("lta-2020-77|2020-02-02", "praeambel", "I medfør af § 1 fastsættes:")] and indsat(aexml) == []
    tom = indl("I bekendtgørelse nr. 12 af 3. marts 2015 om æbler foretages følgende ændringer:") + aen("<Linea><Char>Indledningen affattes således:</Char></Linea>")
    assert indsat(tom + aen("<Linea><Char>§ 9 affattes således:</Char></Linea>", "<Paragraf>z</Paragraf>")) == []
    assert indsat(tom.replace("<AendringNyTekst>", "<AendringNyTekst></AendringNyTekst><AendringNyTekst>a</AendringNyTekst><AendringNyTekst>b")) == [("lta-2015-12|2015-03-03", "praeambel", "a")]
    assert indsat(tom.replace("affattes", "affates").replace("<AendringNyTekst>", "<AendringNyTekst>a</AendringNyTekst><AendringNyTekst>b")) == [("lta-2015-12|2015-03-03", "praeambel", "a")]
    affat = apar(1, "I bekendtgørelse nr. 12 af 3. marts 2015 om æbler foretages følgende ændringer:") + anr(1, "Indledningen affattes således:", "a") + anr(2, "Fodnoten til bekendtgørelsens titel affattes således:", "<Nota>b</Nota>")
    assert indsat(affat, lambda s: s == ("1", "2")) == [("lta-2015-12|2015-03-03", "noter", "<Nota>b</Nota>")] and indsat(affat, lambda s: False) == [] and len(indsat(affat)) == 2
    ikkelov = {"lta-2022-2": {"type": "bekendtgørelse", "datoer": {"udstedt": "2022-01-03"}}, "lta-2022-9": {"type": "ændringslov", "datoer": {"udstedt": "2022-05-01"}}, "lta-2022-7": {"type": "bekendtgørelse", "datoer": {"udstedt": "2022-03-03"}}}
    assert fejlcitat("I medfør af § 1 i midlertidig bevillingslov, lov nr. 2 af 28. december 2022, § 3 i lov nr. 9 af 2. maj 2022, § 5 i bekendtgørelse nr. 7 af 4. marts 2022 og § 6 i lov nr. 8 af 1. juni 2022 fastsættes:", ikkelov) == {"lta-2022-2"}
    assert indsat(indl("I lov om dykkerarbejde, jf. lovbekendtgørelse nr. 18 af 7. januar 2000, som sat i kraft for Grønland ved anordning nr. 728 af 19. august 2003, foretages følgende ændring:")
                  + aen("<Linea><Char>Fodnoten til lovens titel ophæves.</Char></Linea>")) == []
    dele = lambda x: indl("I bekendtgørelse nr. 12 af 3. marts 2015 om æbler, som ændret ved bekendtgørelse nr. 40 af 1. maj 2019, foretages følgende ændringer:") + aen(f"<Linea><Char>{x}</Char></Linea>")
    gl, en = "I medfør af § 5 i lov om æbler, jf. lovbekendtgørelse nr. 7 af 1. januar 2020, fastsættes:", dele("I indledningen ændres »jf. lovbekendtgørelse nr. 7 af 1. januar 2020« til: »jf. lovbekendtgørelse nr. 9 af 2. februar 2024«.")
    assert delaendret(en, "lta-2015-12|2015-03-03", gl) == ("I medfør af § 5 i lov om æbler, jf. lovbekendtgørelse nr. 9 af 2. februar 2024, fastsættes:", False)
    assert delaendret(en, "lta-2020-77|2020-02-02", gl) == (gl, False) == delaendret(dele("I § 3 ændres »§ 5« til: »§ 6«."), "lta-2015-12|2015-03-03", gl) == delaendret(aexml, "lta-2015-12|2015-03-03", gl)
    assert delaendret(dele("I indledningen ændres »§ 5« til: »§ 6«, og »nr. 7« ændres til: »nr. 8«."), "lta-2015-12|2015-03-03", gl) == (gl.replace("§ 5", "§ 6").replace("nr. 7", "nr. 8"), False)
    assert all(delaendret(dele(x), "lta-2015-12|2015-03-03", gl) == (gl, True) for x in (
        "I indledningen ændres »§ 5« til: »§ 6«, og efter »pærer« indsættes: »og æbler«.", "I indledningen ændres »§ 8« til: »§ 9«.", "I indledningen ændres »lov« til: »anordning«.", "I indledningen udgår 2. pkt.",
        "I indledningen til bilag 2 ændres »§ 5« til: »§ 6«."))
    assert delaendret(dele("I Indledningen indsættes efter »§ 5«: », § 5 a,« og efter »nr. 7 af 1. januar 2020,«: »som ændret ved lov nr. 9 af 2. februar 2024,«."), "lta-2015-12|2015-03-03", gl) == (
        "I medfør af § 5, § 5 a, i lov om æbler, jf. lovbekendtgørelse nr. 7 af 1. januar 2020, som ændret ved lov nr. 9 af 2. februar 2024, fastsættes:", False)
    assert delaendret(dele("I indledningen ændres »§ 5« til: »§ 6«, og efter »æbler« indsættes: »og pærer«."), "lta-2015-12|2015-03-03", gl) == ("I medfør af § 6 i lov om æbler og pærer, jf. lovbekendtgørelse nr. 7 af 1. januar 2020, fastsættes:", False)
    assert delaendret(dele("I indledningen udgår », jf. lovbekendtgørelse nr. 7 af 1. januar 2020«."), "lta-2015-12|2015-03-03", gl) == ("I medfør af § 5 i lov om æbler, fastsættes:", False)
    fod = "1) Bekendtgørelsen gennemfører direktiv 2012/27/EU, EU-Tidende 2012, nr. L 315, side 1.\n2) Bekendtgørelsen har været notificeret."
    assert delaendret(dele("I fodnoten til bekendtgørelsens titel indsættes efter »side 1«: », og direktiv 2000/53/EF«."), "lta-2015-12|2015-03-03", fod, "noter") == (fod.replace("side 1", "side 1, og direktiv 2000/53/EF"), False)
    assert delaendret(dele("I fodnoten udgår »direktiv 2012/27/EU, «, og »notificeret« ændres til: »anmeldt«."), "lta-2015-12|2015-03-03", fod, "noter") == (
        "1) Bekendtgørelsen gennemfører EU-Tidende 2012, nr. L 315, side 1.\n2) Bekendtgørelsen har været anmeldt.", False)
    assert delaendret(dele("I fodnoten ændres »direktiv 2012/28/EU« til: »direktiv 2012/27/EU«."), "lta-2015-12|2015-03-03", fod, "noter") == (fod, True) and delaendret(dele("I fodnoten indsættes efter »side 1«: »x«."), "lta-2015-12|2015-03-03", "", "noter") == ("", True)
    assert delaendret(dele("I fodnoten til § 5 ændres »side 1« til: »side 2«."), "lta-2015-12|2015-03-03", fod, "noter") == (fod, False) == delaendret(en, "lta-2015-12|2015-03-03", fod, "noter")
    assert delaendret(dele("I fodnoten ændres »side 1« til: »side 2«."), "lta-2015-12|2015-03-03", gl) == (gl, False)
    skaev = "I medfør af § 5 i lov om æbler , jf. lov nr. 7 af 1. januar 2020, fastsættes:"
    assert delaendret(dele("I indledningen ændres »§ 5« til: »§ 6 ,  stk. 2«."), "lta-2015-12|2015-03-03", skaev) == ("I medfør af § 6, stk. 2 i lov om æbler , jf. lov nr. 7 af 1. januar 2020, fastsættes:", False)
    assert delaendret(dele("I indledningen udgår »i lov om æbler«."), "lta-2015-12|2015-03-03", gl) == ("I medfør af § 5, jf. lovbekendtgørelse nr. 7 af 1. januar 2020, fastsættes:", False)
    assert delaendret(en, "lta-2015-12|2015-03-04", gl) == (gl, True) and delaendret(dele("I § 3 ændres »§ 5« til: »§ 6«."), "lta-2015-12|2015-03-04", gl) == (gl, False)
    assert delaendret(dele("I bekendtgørelsens indledning ændres »§ 5« til: »§ 6«."), "lta-2015-12|2015-03-03", gl) == (gl.replace("§ 5", "§ 6"), False)
    assert delaendret(dele("I fodnote 1 til bekendtgørelsens titel ændres »side 1« til: »side 2«."), "lta-2015-12|2015-03-03", fod, "noter") == (fod.replace("side 1", "side 2"), False)
    assert delaendret(dele("I fodnote 2 ændres »notificeret« til: »anmeldt«."), "lta-2015-12|2015-03-03", fod, "noter") == (fod.replace("notificeret", "anmeldt"), False)
    assert all(delaendret(dele(x), "lta-2015-12|2015-03-03", fod, "noter") == (fod, True) for x in ("I fodnote 2 til bekendtgørelsens titel ændres »side 1« til: »side 2«.", "I fodnote 3 ændres »side 1« til: »side 2«."))
    assert delaendret(dele("I fodnote 1 til § 5 ændres »side 1« til: »side 2«."), "lta-2015-12|2015-03-03", fod, "noter") == (fod, False)
    fod3 = lambda til="direktiv 2000/53/EF": apar(3, "I bekendtgørelse nr. 12 af 3. marts 2015 om æbler foretages følgende ændring:") + anr(1, f"I fodnoten ændres »direktiv 2012/27/EU« til: »{til}«.")
    aeb = "lta-2015-12|2015-03-03"
    assert delaendret(fod3(), aeb, fod, "noter", lambda s: s == ("3", "1")) == (fod.replace("2012/27/EU", "2000/53/EF"), False) and delaendret(fod3(), aeb, fod, "noter", lambda s: s != ("3", "1")) == (fod, True)
    ophaev = lambda x: apar(4, "I bekendtgørelse nr. 8 af 1. juni 2026 om ændring af bekendtgørelse om æbler foretages følgende ændringer:") + anr(1, x)
    assert [ophaever(ophaev(x), "lta-2026-8|2026-06-01", ("3", "1")) for x in ("§ 2, nr. 1 og 3, og § 3 ophæves.", "§ 3, nr. 1, ophæves.", "§ 3, nr. 2, ophæves.", "§ 2 ophæves.", "I § 3 ændres »a« til: »b«.", "§ 3, stk. 2, ophæves.",
                                                                                 "§ 3, stk. 1, 2. pkt., ophæves.")] == [("4", "1"), ("4", "1"), None, None, None, None, None] and ophaever(ophaev("§ 3 ophæves."), "lta-2026-7|2026-05-01", ("3", "1")) is None and ophaever(ophaev("§ 3 ophæves."), "lta-2026-8|2026-06-02", ("3", "1")) is None
    dok = lambda i, dag, status="gældende", **mere: {"id": i, "status": {"vaerdi": status}, "datoer": {"udstedt": dag}, **mere}
    kat = {d["id"]: d for d in (dok("lta-2015-12", "2015-03-03"), dok("lta-2020-77", "2020-02-02", gaeldende_version="lta-2026-9"), dok("lta-2026-9", "2026-09-01"), dok("lta-2014-3", "2014-01-01", "historisk"),
                                dok("lta-2026-8", "2026-06-01"), dok("lta-2026-7", "2026-05-01"), dok("lta-2025-6", "2025-06-01"), dok("lta-2024-5", "2024-05-01", "historisk"), dok("ft-20261L00009", "2026-10-01"))}
    ind = lambda a, *poster: {"id": a, "indsat": [{"i": i, felt: v} for i, felt, v in poster]}
    sen, ny9 = [kat[i] for i in ("lta-2026-8", "lta-2026-7", "lta-2025-6", "lta-2024-5")], gl.replace("nr. 7 af 1. januar 2020", "nr. 9 af 2. februar 2024")
    dl = lambda efter, ikraft, hentet=("lta-2026-8", "lta-2026-7", "lta-2025-6", "lta-2024-5"): delaendringer(gl, aeb, efter, sen, {i: en + ikr(ikraft) for i in hentet}.get, "2026-11-12", lambda c: None)
    assert dl("2026-05-01", "Bekendtgørelsen træder i kraft den 1. juli 2026.") == (ny9, ["lta-2026-8"], set()) and dl("2026-06-01", "Bekendtgørelsen træder i kraft den 1. juli 2026.") == (gl, [], set())
    assert dl("2026-05-01", "Bekendtgørelsen træder i kraft den 1. januar 2027.") == (gl, [], {"lta-2026-8"}) and dl("2026-05-01", "Bekendtgørelsen træder i kraft den 1. juli 2026.", ("lta-2026-7", "lta-2025-6")) == (gl, [], set())
    assert dl("2024-01-01", "Bekendtgørelsen træder i kraft den 1. juli 2026.") == (ny9, ["lta-2025-6"], {"lta-2024-5", "lta-2026-7", "lta-2026-8"})
    assert dl("2024-01-01", "Bekendtgørelsen træder i kraft den 1. juli 2026.", ("lta-2026-8",)) == (ny9, ["lta-2026-8"], {"lta-2024-5", "lta-2025-6", "lta-2026-7"})
    uden = {"lta-2026-7": dele("I indledningen indsættes efter »lov om æbler«: »og efter forhandling med pæreministeren«."), "lta-2026-8": en}
    assert delaendringer(gl, aeb, "2026-01-01", sen[:2], lambda c: uden[c] + ikr("Bekendtgørelsen træder i kraft den 1. juli 2026."), "2026-11-12", lambda c: None) == (
        ny9.replace("lov om æbler", "lov om æbler og efter forhandling med pæreministeren"), ["lta-2026-8"], set())
    samme = [dok("lta-2026-10", "2026-05-01"), dok("lta-2026-9", "2026-05-01")]
    trin = {"lta-2026-9": dele("I indledningen ændres »§ 5« til: »§ 6«."), "lta-2026-10": dele("I indledningen ændres »§ 6« til: »§ 8«.")}
    assert delaendringer(gl, aeb, "2015-03-03", samme, lambda c: trin[c] + ikr("Bekendtgørelsen træder i kraft den 1. juli 2026."), "2026-11-12", lambda c: None) == (gl.replace("§ 5", "§ 8"), ["lta-2026-9", "lta-2026-10"], set())
    fdl = lambda ikraft, fra="direktiv 2012/27/EU", til="direktiv 2000/53/EF": delaendringer(fod, aeb, "2015-03-03", sen[:1], {"lta-2026-8": dele(f"I fodnoten ændres »{fra}« til: »{til}«.") + ikr(ikraft)}.get, "2026-11-12", lambda c: None, "noter")
    assert fdl("Bekendtgørelsen træder i kraft den 1. juli 2026.") == (fod.replace("2012/27/EU", "2000/53/EF"), ["lta-2026-8"], set()) and fdl("Bekendtgørelsen træder i kraft den 1. januar 2027.") == (fod, [], {"lta-2026-8"})
    assert fdl("Bekendtgørelsen træder i kraft den 1. juli 2026.", "side 1", "side 1, som ændret ved direktiv 2000/53/EF") == (fod.replace("side 1", "side 1, som ændret ved direktiv 2000/53/EF"), [], set())
    led3 = lambda dag: ikp("Bekendtgørelsen træder i kraft den 1. juli 2026, jf. dog stk. 2.", f"§ 3 træder i kraft den {dag}.")
    kdl = lambda dag, **f: delaendringer(fod, aeb, "2015-03-03", sen[:1], {"lta-2026-8": fod3() + led3(dag)}.get, "2026-11-12", lambda c: None, "noter", **f)
    assert kdl("1. oktober 2026") == (fod.replace("2012/27/EU", "2000/53/EF"), ["lta-2026-8"], set()) and kdl("1. januar 2028") == (fod, [], {"lta-2026-8"})
    min8 = {"lta-2026-8": fod3() + ikp("Ministeren fastsætter tidspunktet for bekendtgørelsens ikrafttræden.")}.get
    assert [delaendringer(fod, aeb, "2015-03-03", sen[:1], min8, "2026-11-12", lambda c: None, "noter", sat=s.get)[1:] for s in ({}, {"lta-2026-8": "2026-08-01"}, {"lta-2026-8": "2027-01-01"}, {"lta-2026-7": "2026-08-01"})] == [
        ([], {"lta-2026-8"}), (["lta-2026-8"], set()), ([], {"lta-2026-8"}), ([], {"lta-2026-8"})]
    sen9 = [kat["lta-2026-8"], dok("lta-2026-90", "2026-09-01")]
    igen = lambda ophaevelse, dag9="1. oktober 2026": {"lta-2026-8": fod3() + led3("1. oktober 2026"), "lta-2026-90": fod3("direktiv 2009/41/EF").replace("§ 3<", "§ 1<") + ophaev(ophaevelse) + ikp(
        f"Bekendtgørelsen træder i kraft den {dag9}.")}.get
    rdl = lambda *a: delaendringer(fod, aeb, "2015-03-03", sen9, igen(*a), "2026-11-12", lambda c: None, "noter")
    assert rdl("§ 3 ophæves.") == (fod.replace("2012/27/EU", "2009/41/EF"), ["lta-2026-90"], set()) == rdl("§ 2, nr. 4, og § 3, nr. 1, ophæves.", "30. september 2026")
    assert rdl("§ 2 ophæves.") == (fod.replace("2012/27/EU", "2000/53/EF"), ["lta-2026-8"], {"lta-2026-90"}) == rdl("§ 3 ophæves.", "2. oktober 2026") == rdl("§ 3 ophæves.", "1. januar 2027")
    xml8 = lambda c: en + ikr("Bekendtgørelsen træder i kraft den 1. juli 2026.") if c == "lta-2026-8" else None
    ingen = {"praeambel": {}, "noter": {}}
    assert delvis("lta-2015-12", kat, ["lta-2026-8"], ingen, {"praeambel": gl, "noter": []}, xml8, "2026-11-12", lambda c: None) == ({"praeambel": (None, ["lta-2026-8"], ny9)}, set())
    assert delvis("lta-2015-12", kat, ["lta-2026-8", "lta-2026-7"], {"praeambel": {"lta-2015-12": ("lta-2026-7", gl)}, "noter": {}}, {}, xml8, "2026-11-12", lambda c: None) == ({"praeambel": ("lta-2026-7", ["lta-2026-8"], ny9)}, set())
    assert delvis("lta-2015-12", kat, ["lta-2026-8", "lta-2026-7"], ingen, {"praeambel": gl}, xml8, "2026-11-12", lambda c: None) == ({"praeambel": (None, ["lta-2026-8"], ny9)}, {"lta-2026-7 i lta-2015-12: indledning"})
    assert delvis("lta-2015-12", kat, ["lta-2026-8"], ingen, {"praeambel": gl}, lambda c: xml8(c).replace("2026.", "2027."), "2026-11-12", lambda c: None) == ({}, {"lta-2026-8 i lta-2015-12: indledning"})
    en77 = lambda c: indl("I bekendtgørelse nr. 77 af 2. februar 2020 om pærer foretages følgende ændring:") + aen("<Linea><Char>I fodnoten ændres »direktiv 2012/27/EU« til: »direktiv 2000/53/EF«.</Char></Linea>") + ikr("Bekendtgørelsen træder i kraft den 1. juli 2026.")
    assert delvis("lta-2020-77", {**kat, "lta-2020-77": dok("lta-2020-77", "2020-02-02")}, ["lta-2026-8"], ingen, {"noter": fod.split("\n")}, en77, "2026-11-12", lambda c: None) == (
        {"noter": (None, ["lta-2026-8"], fod.replace("2012/27/EU", "2000/53/EF").split("\n"))}, set())
    assert delvis("lta-2020-77", kat, ["lta-2026-8"], ingen, {"noter": fod.split("\n")}, en77, "2026-11-12", lambda c: None) == ({}, set()) == delvis("lta-2015-12", kat, [], ingen, {"praeambel": gl}, xml8, "2026-11-12", lambda c: None)
    rk = [ind("lta-2026-8", (aeb, "praeambel", "ny 8")), {"id": "lta-2015-12", "praeambel": "gammel", "noter": ["1) gammel"]}, ind("lta-2024-5", (aeb, "praeambel", "historisk ændringsforskrift")),
          ind("ft-20261L00009", (aeb, "praeambel", "lovforslag")),
          ind("lta-2026-7", (aeb, "praeambel", "ny 7"), (aeb, "noter", ["n7"]), ("lta-2015-12|2015-03-04", "praeambel", "forkert dato"), ("lta-2019-1|2019-01-01", "noter", ["ikke i kataloget"]),
              ("lta-2014-3|2014-01-01", "noter", ["historisk forskrift"]), ("lta-2020-77|2020-02-02", "noter", ["nyere version"]), ("lta-2026-7|2026-05-01", "noter", ["sig selv"])),
          ind("lta-2025-6", (aeb, "praeambel", "ny 6"), (aeb, "noter", []))]
    kr = lambda *a: {(t["id"], p["i"], "praeambel" if "praeambel" in p else "noter") for t in rk if t["id"] in a for p in t.get("indsat", [])}
    assert affattet(rk, kat, kr("lta-2026-7", "lta-2025-6", "lta-2024-5", "ft-20261L00009")) == {"praeambel": {"lta-2015-12": ("lta-2026-7", "ny 7")}, "noter": {"lta-2015-12": ("lta-2026-7", ["n7"])},
                                                                                               "fejldateret": ["lta-2026-7 i lta-2015-12: indledning, forskriften dateret 2015-03-04"]}
    assert affattet(rk, kat, kr("lta-2026-8", "lta-2026-7"))["praeambel"] == {"lta-2015-12": ("lta-2026-8", "ny 8")} and affattet(rk, kat, set()) == {"praeambel": {}, "noter": {}, "fejldateret": []}
    assert affattet(rk, kat, kr("lta-2025-6")) == {"praeambel": {"lta-2015-12": ("lta-2025-6", "ny 6")}, "noter": {"lta-2015-12": ("lta-2025-6", [])}, "fejldateret": []} and affattet(rk, kat, kr("lta-2024-5")) == affattet(rk, kat, set())
    assert affattet(rk, kat, kr("lta-2026-7") - {("lta-2026-7", aeb, "noter")}) == {"praeambel": {"lta-2015-12": ("lta-2026-7", "ny 7")}, "noter": {}, "fejldateret": ["lta-2026-7 i lta-2015-12: indledning, forskriften dateret 2015-03-04"]}
    samme = {**kat, "lta-2026-100": dok("lta-2026-100", "2026-07-01"), "lta-2026-11": dok("lta-2026-11", "2026-07-01")}
    assert affattet([ind("lta-2026-100", (aeb, "praeambel", "nr. 100")), ind("lta-2026-11", (aeb, "praeambel", "nr. 11"))], samme, {("lta-2026-100", aeb, "praeambel"), ("lta-2026-11", aeb, "praeambel")})["praeambel"] == {
        "lta-2015-12": ("lta-2026-100", "nr. 100")}
    nv = {"frugtstyrelsen": "sty-frugt", "frugtkontoret": "sty-frugt", "æblestyrelsen": "sty-aeble", "pærestyrelsen": "sty-p"}
    skift = [("lta-2026-7", [(set(), "Frugtstyrelsen", "Æblestyrelsen"), (set(), "Frugtstyrelsens", "Æblestyrelsens")])]
    assert omdoeb("sty-frugt", "§ 6", "Frugtstyrelsen fører tilsyn.", skift, nv) == ("sty-aeble", ["lta-2026-7"]) == omdoeb("sty-frugt", "§ 8", "Frugtstyrelsens afgørelser kan påklages.", skift, nv)
    assert omdoeb("sty-frugt", "§ 6", "Frugtkontoret fører tilsyn.", skift, nv) == ("sty-frugt", []) and omdoeb("sty-p", "§ 6", "Pærestyrelsen og Frugtstyrelsen fører tilsyn.", skift, nv) == ("sty-p", [])
    assert omdoeb(None, "§ 6", "Frugtstyrelsen fører tilsyn.", skift, nv) == (None, []) and omdoeb("sty-frugt", "§ 6", "Frugtstyrelsen fører tilsyn.", [], nv) == ("sty-frugt", [])
    assert omdoeb("sty-frugt", "§ 22", "Frugtstyrelsen fører tilsyn.", [("lta-2026-7", [({"22"}, "Frugtstyrelsen", "Æblestyrelsen")])], nv) == ("sty-frugt", [])
    assert omdoeb("sty-frugt", "§ 6", "Frugtstyrelsen fører tilsyn.", [("lta-2026-7", [(set(), "Frugtstyrelsen", "Bærstyrelsen")])], nv) == ("sty-frugt", [])
    assert omdoeb("sty-frugt", "§ 6", "Frugtstyrelsen fører tilsyn.", [*skift, ("lta-2027-1", [(set(), "Æblestyrelsen", "Pærestyrelsen")])], nv) == ("sty-p", ["lta-2026-7", "lta-2027-1"])
    til_p = lambda mellem: [("lta-2020-1", [(set(), "Frugtstyrelsen", mellem)]), ("lta-2024-1", [(set(), mellem, "Pærestyrelsen")])]
    assert omdoeb("sty-frugt", "§ 6", "Frugtstyrelsen fører tilsyn.", til_p("Frugtkontoret"), nv) == ("sty-p", ["lta-2020-1", "lta-2024-1"]) == omdoeb("sty-frugt", "§ 6", "Frugtstyrelsen fører tilsyn.", til_p("Bærstyrelsen"), nv)
    assert omdoeb("sty-frugt", "§ 6", "Frugtstyrelsen fører tilsyn.", til_p("Frugtkontoret")[:1], nv) == ("sty-frugt", []) == omdoeb("sty-frugt", "§ 6", "Frugtkontoret fører tilsyn.", [("lta-2026-7", [(set(), "Frugtkontoret", "Frugtstyrelsen")])], nv)
    assert omdoeb("sty-frugt", "§ 6", "Frugtstyrelsen og Bærstyrelsen fører tilsyn.", [("lta-2026-7", [(set(), "Bærstyrelsen", "Pærestyrelsen")])], nv) == ("sty-frugt", [])
    assert omdoeb("sty-frugt", "§ 6", "Frugtstyrelsen og Frugtkontoret fører tilsyn.", [("lta-2026-7", [(set(), "Frugtkontoret", "Frugtstyrelsen"), (set(), "Frugtstyrelsen", "Æblestyrelsen")])], nv) == ("sty-aeble", ["lta-2026-7"])
    i23 = [("lta-2026-7", [(set(), "Frugtstyrelsen", "Æblestyrelsen", {"23", "24", "16 c"})])]
    assert [omdoeb("sty-frugt", p, "Afgørelser kan påklages til Frugtstyrelsen.", i23, nv) for p in ("§ 23", "§ 24", "§ 16 C,", "§ 25", "§ 23 a", "§ 16", "§ 2", None)] == [
        *[("sty-aeble", ["lta-2026-7"])] * 3, *[("sty-frugt", [])] * 5]
    ministre = myndigheder({"nodes": [{"id": i, "type": "ministerium", "navn": n} for i, n in (("min-erhverv", "Erhvervsministeriet"), ("min-miljoe", "Miljøministeriet"), ("min-natur", "Ministeriet for Natur og Dyrevelfærd"))]})
    nh = {**{k: v[0] for k, v in ministre.items()}, "nævnenes hus": "sty-nh"}
    til_nh = [par("I bekendtgørelse nr. 65 af 16. januar 2019 om behandling af forbrugerklager i Nævnenes Hus samt Forbrugerklagenævnet foretages følgende ændringer:")
              + aen(f"<Linea><Char>I § 8, stk. 3, 1. pkt., ændres »{g}« til: »{n}«.</Char></Linea>") for g, n in (
                  ("erhvervsministeren", "direktøren for Nævnenes Hus"), ("Erhvervsministeren", "Direktøren for Nævnenes Hus"), ("ministeren.", "direktøren for Nævnenes Hus."), ("Ministeren", "Direktøren for Nævnenes Hus"))]
    assert [len(omdoebninger(x, None, nh)) for x in til_nh] == [1] * 4
    assert [omdoeb("min-erhverv", "§ 8", "Erhvervsministeren fører tilsyn.", [("lta-2026-1117", [k[1:] for k in omdoebninger(x, None, nh)])], nh)[0] for x in til_nh[:2]] == ["sty-nh"] * 2
    assert [bag_navnet(P.norm(n), nh) for n in ("Miljøministeren", "Ministeren for natur og dyrevelfærd", "Ministeren", "direktøren for Frugtkontoret")] == ["min-miljoe", "min-natur", None, None]
    led = collections.defaultdict(lambda: collections.defaultdict(list))
    foej(led, skift, nv, "tilsyn", "sty-frugt", None, "§ 6", "Frugtstyrelsen fører tilsyn.")
    foej(led, skift, nv, "klageinstans", "sty-p", "sty-frugt", "§ 8", "Frugtstyrelsens afgørelser kan påklages til Pærestyrelsen.")
    foej(led, [], nv, "klageinstans", "sty-p", "sty-frugt", "§ 9", "Frugtstyrelsens afgørelser kan også påklages til Pærestyrelsen.", egen=False)
    assert {k: dict(v) for k, v in led.items()} == {("sty-aeble", "tilsyn"): {"afgoerelse_af": [], "her": [("§ 6", "Frugtstyrelsen fører tilsyn.")], "egen": [True], "omdoebt_ved": ["lta-2026-7"]}, ("sty-p", "klageinstans"): {
        "afgoerelse_af": ["sty-aeble", "sty-frugt"], "her": [("§ 8", "Frugtstyrelsens afgørelser kan påklages til Pærestyrelsen."), ("§ 9", "Frugtstyrelsens afgørelser kan også påklages til Pærestyrelsen.")], "egen": [True, False], "omdoebt_ved": ["lta-2026-7"]}}
    note = ("1) Bekendtgørelsen indeholder bestemmelser, der gennemfører dele af Europa-Parlamentets og Rådets direktiv 2012/27/EU af 25. oktober 2012 om energieffektivitet, "
            "om ændring af direktiv 2009/125/EF og 2010/30/EU samt om ophævelse af direktiv 2004/8/EF og 2006/32/EF, EU-Tidende 2012, nr. L 315, side 1, som ændret ved "
            "Rådets direktiv 2013/12/EU af 13. maj 2013, EU-Tidende 2013, nr. L 141, side 28, og senest ved Europa-Parlamentets og Rådets direktiv 2018/2002/EU, og dele "
            "af Rådets direktiv 98/24/EF af 7. april 1998 (fjortende særdirektiv i henhold til direktiv 89/391/EØF, artikel 16, stk. 1), EF-Tidende 1998, nr. L 131, "
            "side 11. I bekendtgørelsen er der medtaget visse bestemmelser fra forordning (EU) 2016/426. Bekendtgørelsen har som udkast været notificeret i "
            "overensstemmelse med Europa-Parlamentets og Rådets direktiv (EU) 2015/1535.")
    assert gennemfoerer([note, "2) Ressortansvaret er overført."]) == ["eu-dir-2012-27", "eu-dir-1998-24"] and gennemfoerer([]) == []
    assert gennemfoerer([("1) Bekendtgørelsen gennemfører dele af direktiv 2012/19/EU, EU-Tidende 2012, nr. L 197, side 38. I bekendtgørelsen er der henvist til visse "
                          "bestemmelser fra forordning (EU) 2024/1157, EU-Tidende 2024, nr. L 190, side 1.")]) == ["eu-dir-2012-19"]
    assert gennemfoerer([("1) Bekendtgørelsen gennemfører direktiv 2018/2001/EU om vedvarende energi, EU-Tidende 2018, nr. L 328, s. 82, og direktiv (EU) 2023/2413 om ændring af "
                         "direktiv (EU) 2018/2001, forordning (EU) 2018/1999 og direktiv 98/70/EF og om ophævelse af direktiv (EU) 2015/652, EU-Tidende, L af 31. oktober 2023, "
                         "som ændret ved direktiv (EU) 2023/958 om passende gennemførelse af en ordning, EU-Tidende 2023, side 115 og ved direktiv (EU) 2023/959.")]) == ["eu-dir-2018-2001", "eu-dir-2023-2413"]
    assert gennemfoerer([("1) Bekendtgørelsen gennemfører direktiv 2013/64/EU om ændring af direktiv 91/271/EØF og direktiv 2000/60/EF, EU-tidende 2013, nr. L 353, side 8, dele af "
                         "direktiv 2000/60/EF om vandpolitiske foranstaltninger, EF-Tidende 2000, nr. L 327, side 1.")]) == ["eu-dir-2013-64", "eu-dir-2000-60"]
    assert gennemfoerer([("1) Bekendtgørelsen gennemfører direktiv 89/656/EØF (tredje særdirektiv i henhold til artikel 16, stk. 1, i direktiv 89/391/EØF), EF-Tidende 1989, nr. L 393, "
                         "side 18, som ændret ved direktiv 2007/30/EF af 20. juni 2007 om ændring af Rådets direktiv 89/391/EØF, EU-Tidende 2007, nr. L 165, side 21, og Rådets "
                         "direktiv 89/686/EØF af 21. december 1989 om personlige værnemidler, EF-Tidende 1989, nr. L 399, side 18.")]) == ["eu-dir-1989-656", "eu-dir-1989-686"]
    assert gennemfoerer([("1) Bekendtgørelsen gennemfører dele af direktiv 2005/36/EF, EU-tidende 2005, nr. L 255, side 22, som ændret ved Kommissionens forordning (EU) nr. "
                         "623/2012, EU-tidende 2012 nr. L 180, side 9 og Europa-Parlamentets og Rådets direktiv 2013/55/EU af 20. november 2013 om ændring af direktiv 2005/36/EF.")]) == ["eu-dir-2005-36"]
    assert gennemfoerer([("1) Loven gennemfører direktiv 2002/15/EF, EF-Tidende 2002, nr. L 80, side 35, og dele af direktiv 2006/22/EF om minimumsbetingelser for gennemførelse af forordning (EF) nr. 561/2006 "
                         "samt direktiv 2002/15/EF, EU-Tidende 2006, nr. L 102, side 35, og bekendtgørelsen er udstedt til gennemførelse af direktiv 2014/67/EU.")]) == ["eu-dir-2002-15", "eu-dir-2006-22", "eu-dir-2014-67"]
    assert gennemfoerer([("1) Bekendtgørelsen indeholder bestemmelser, der gennemfører dele af Europa-Parlamentets og Rådets direktiv(EU) 2023/1791 af 13. september 2023 om energieffektivitet og om ændring af "
                         "forordning (EU) 2023/995 (omarbejdning)EU-Tidende 2023, nr. L 231, side 1, samt ophævelse af direktiv 2012/27/EU af 25. oktober 2012 om energieffektivitet.")]) == ["eu-dir-2023-1791"]
    uden = "1) Loven gennemfører dele af direktiv 2001/18/EF, EF-Tidende 2001, nr. L 106, side 1, som ændret senest ved Europa-Parlamentets og Rådets forordning 2019/1381/EU, EU-Tidende 2019, nr. L 231, side 1, "
    assert gennemfoerer([uden + "dele af direktiv 2004/35/EF, EU-Tidende 2004, nr. L 143, side 56, som ændret senest ved forordning 2019/1010/EU, EU-Tidende 2019, nr. L 170, side 115, og dele af direktiv 2009/41/EF."]) == [
        "eu-dir-2001-18", "eu-dir-2004-35", "eu-dir-2009-41"] and gennemfoerer([uden + "og Rådets direktiv 2013/17/EU af 13. maj 2013 om ændring af visse direktiver, EU-Tidende 2013, nr. L 158, side 193."]) == ["eu-dir-2001-18"]
    assert [gennemfoerer([f"1) Bekendtgørelsen gennemfører Kommissionens {x} af 30. november 2009, EU-Tidende 2009, nr. L 341, side 1."]) for x in (
        "beslutning nr. 2009/965/EF", "beslutning 2009/965/EF", "afgørelse nr. 1673/2006/EF", "afgørelse nr. 1982/2006/EF", "beslutning nr. 280/2004/EF")] == [["eu-dec-2009-965"], ["eu-dec-2009-965"], [], [], []]
    biler = "Loven indeholder bestemmelser, der gennemfører direktiv 2000/53/EF om udrangerede køretøjer, EF-Tidende 2000, nr. L 269, side 34."
    lbk = {"id": "lta-2017-224", "n_titelnoter": 1, "noter": [f"1) {biler}", "2) Kapitel 3 a er ophævet.", f"4) {biler}", "5) Loven gennemfører direktiv 2012/19/EU, EU-Tidende 2012, nr. L 197, side 38."]}
    ny27 = ("lta-2026-7", ["1) Loven gennemfører direktiv 2012/27/EU, EU-Tidende 2012, nr. L 315, side 1, og direktiv 2012/19/EU, EU-Tidende 2012, nr. L 197, side 38."])
    assert fodnotekanter(lbk, None) == ({"eu-dir-2000-53": None, "eu-dir-2012-19": None}, []) and fodnotekanter(lbk, ("lta-2025-1773", [])) == ({"eu-dir-2012-19": None}, [])
    assert fodnotekanter(lbk, ny27) == ({"eu-dir-2012-19": "lta-2026-7", "eu-dir-2012-27": "lta-2026-7"}, []) == fodnotekanter({"id": "lta-2020-9"}, ny27)
    assert fodnotekanter({**lbk, "n_titelnoter": 0}, ("lta-2025-1773", [])) == fodnotekanter(lbk, None) and fodnotekanter({"id": "lta-2020-9"}, None) == ({}, [])
    assert fodnotekanter({"id": "lta-2020-357"}, ("lta-2024-474", [f"1) {biler[:-1]}, og Rådets direktiv 2013/17/EU af 13. maj 2013."])) == ({"eu-dir-2000-53": "lta-2024-474"}, ["eu-dir-2013-17"])
    assert fodnotekanter({"id": "lta-2020-358", "noter": [f"1) {biler[:-1]}, og Rådets direktiv 2013/17/EU af 13. maj 2013."]}, None) == ({"eu-dir-2000-53": None, "eu-dir-2013-17": None}, [])
    imi = "1) Bekendtgørelsen gennemfører dele af direktiv 2005/36/EF, EU-Tidende 2005, nr. L 255, side 22, som senest ændret ved direktiv (EU) 2024/782, EU-Tidende, L af 31. maj 2024 og forordning (EU) nr. 1024/2012, EU-Tidende 2012, nr. L 316, side 1."
    assert [fodnotekanter({"id": i, "noter": [imi], "n_titelnoter": 1}, None) for i in ("lta-2026-785", "lta-2026-786", "lta-2026-787")] == [
        *[({"eu-dir-2005-36": None}, ["eu-reg-2012-1024"])] * 2, ({"eu-dir-2005-36": None, "eu-reg-2012-1024": None}, [])]
    assert ("lta-2012-827", "eu-dir-2011-62") in FORKERT_FODNOTE and ("lta-2012-827", "eu-dir-2001-83") not in FORKERT_FODNOTE
    delt = [{"id": "naevn-nm", "type": "klagenævn", "navn": "Frugtklagenævnet"}, {"id": "naevn-ny", "type": "klagenævn", "navn": "Æbleklagenævnet",
                                                                                "tidligere_navne": [{"navn": "Frugtklagenævnet (æblesager)"}, {"navn": "Bærnævnet"}]},
            {"id": "naevn-ny2", "type": "klagenævn", "navn": "Pæreklagenævnet", "tidligere_navne": [{"navn": "Bærnævnet"}]}]
    assert myndigheder({"nodes": delt})["frugtklagenævnet"] == ("naevn-nm", True) and "bærnævnet" not in myndigheder({"nodes": delt})
    assert myndigheder({"nodes": [{"id": "min-ae", "type": "ministerium", "navn": "Æbleministeriet", "tidligere_navne": [{"navn": "Frugtministeriet"}]}]}) == {
        "æbleministeriet": ("min-ae", True), "frugtministeriet": ("min-ae", False), "æbleministeren": ("min-ae", True), "frugtministeren": ("min-ae", False)}
    assert myndigheder({"nodes": inst}) == {"æblenævnet æn": ("naevn-ae", True), "æblenævnet": ("naevn-ae", True), "frugtnævnet": ("naevn-ae", False), "pærenævnet": ("naevn-p", True)}
    ny = [{"id": "n1", "status": {"vaerdi": "gældende"}, "datoer": {"udstedt": "2026-07-02"}}, {"id": "n2", "status": {"vaerdi": "gældende"}, "datoer": {"udstedt": "2026-01-02"}},
          {"id": "n3", "status": {"vaerdi": "gældende"}, "datoer": {"udstedt": "2026-01-02"}}, {"id": "c", "status": {"vaerdi": "gældende"}, "datoer": {},
                                                                                              "ministerium": {"vaerdi": "min-ae"}, "retsomraade": "frugt"}]
    ny[3]["gaeldende_version"] = "n1"
    ny += [{"id": "o", "status": {"vaerdi": "gældende"}, "datoer": {"udstedt": "2026-07-02"}, "ministerium": {"vaerdi": "min-pære", "sikkerhed": "sandsynlig"}, "retsomraade": "frugt"},
           {"id": "h", "status": {"vaerdi": "historisk"}, "datoer": {"udstedt": "2026-07-02"}, "ministerium": {"vaerdi": "min-pære"}}]
    felt = {i: {"Ressort": "Æbleministeriet"} for i in ("n1", "n2", "o", "h")}
    felt["o"]["Hentet"] = "2026-11-23"
    rest = klassificer(ny, {"n1": ["c"], "n2": ["n1"]}, felt, reg, {"n3": {"ministerium": "min-ae"}}, "2026-11-12")
    assert ny[0]["ministerium"] == {**ny[4]["ministerium"], "pr": "2026-11-12"} == {"vaerdi": "min-ae", "sikkerhed": "verificeret", "metode": "retsinformation", "pr": "2026-11-12"}
    assert ny[4]["ministerium"]["pr"] == "2026-11-23"
    assert ny[5]["ministerium"] == {"vaerdi": "min-pære"} and ny[0]["retsomraade"] == "frugt"
    assert ny[1]["ministerium"] == {"vaerdi": "min-ae", "sikkerhed": "sandsynlig", "metode": "arvet"} and ny[1]["retsomraade"] == "frugt"
    assert ny[2]["ministerium"]["metode"] == "haiku" and [x["id"] for x in rest] == ["n3"]
    bek = {"id": "b1", "type": "bekendtgørelse", "status": {"vaerdi": "gældende"}, "territorium": "DK", "dokumentrolle": "hoved", "retsomraade": "frugt",
           "udstedt_af": {"vaerdi": "X"}, "ministerium": {"sikkerhed": "verificeret"}, "registry_ids": ["bek-x"]}
    r_kant = lambda metode, sikkerhed: ressortkant({"id": "lta-2026-5", "kilder": ["k"], "ministerium": {"vaerdi": "min-ae", "sikkerhed": sikkerhed, "metode": metode}})
    assert r_kant("retsinformation", "verificeret") == {"from": "min-ae", "type": "ressortansvar", "to": "lta-2026-5", "beskrivelse": "Nuværende ressort (retsinformation)", "kilder": ["k"],
                                                        "sikkerhed": "verificeret", "metode": METODE}
    assert [(k["metode"], k["sikkerhed"], k["kilder"], "(" in k["beskrivelse"]) for k in (r_kant("arvet", "sandsynlig"), r_kant("haiku", "sandsynlig"))] == [
        ("arvet", "sandsynlig", [], False), ("haiku", "sandsynlig", [], False)]
    assert r_kant("registry", "sandsynlig") is None
    lig = {"ligebehandlingsnævnet": ("naevn-lig", True), "ankenævnet for su": ("naevn-su", True), "æbleministeriet": ("min-ae", True)}
    assert anden_instans("Ligebehandlingsnævnets afgørelse om alder", "naevn-su", lig) and not any(anden_instans(t, n, lig) for t, n in (
        ("Ligebehandlingsnævnets afgørelse om alder", "naevn-lig"), ("Ligebehandlingsnævnets afgørelse om alder", "min-ae"), ("Æbleministeriets afgørelse om alder", "naevn-su"),
        ("Ukendtnævnets afgørelse om alder", "naevn-su"), ("Ligebehandlingsnævnets afgørelse i henhold til tidligere kendelse", "naevn-su"), ("Afgørelse om Ligebehandlingsnævnets afgørelse", "naevn-su")))
    assert forkort("a" * 400) == "a" * 400 and forkort("æble " * 100) == "æble " * 79 + "…"
    rigtig, KAT = KAT, Path(tempfile.mkdtemp())
    (KAT / "eu_index.jsonl").write_text(linje({"id": "eu-dir-1992-43", "identifikatorer": {"celex": "31992L0043", "kilder": [], "sikkerhed": "verificeret"}}), encoding="utf-8")
    euindeks([{"type": "implementerer_EU", "from": "lta-1-1", "to": e} for e in ("eu-dir-1992-43", "eu-dir-2024-1788")], {"lta-1-1": {"status": {"vaerdi": "gældende"}}})
    eu = [json.loads(x) for x in (KAT / "eu_index.jsonl").open(encoding="utf-8")]
    shutil.rmtree(KAT)
    KAT = rigtig
    assert [(x["identifikatorer"]["celex"], x["identifikatorer"]["sikkerhed"], x["identifikatorer"]["kilde_note"]) for x in eu] == [
        (c, "sandsynlig", K.CELEX_NOTE) for c in ("31992L0043", "32024L1788")]
    afsnit_ = lambda x: [(ren(re.search(r"<Explicatus>(.*?)</Explicatus>", p)[1]).rstrip("."), "\n".join(ren(c) for c in re.findall(r"<Char>(.*?)</Char>", p))) for p in re.findall(r"<Paragraf>(.*?)</Paragraf>", x)]
    forskrift = lambda *par: "".join(f"<Paragraf><Explicatus>§ {n}.</Explicatus>" + "".join(f"<Stk><Linea><Char>{c}</Char></Linea></Stk>" for c in linjer) + "</Paragraf>" for n, *linjer in par)
    i2027, op = "Bekendtgørelsen træder i kraft den 1. januar 2027.", "Bekendtgørelse nr. 7 af 1. februar 2020 om æbler ophæves."
    for linjer, ventet in (((9, i2027, op),), "2027-01-01"), (((9, i2027, "Bekendtgørelse nr. 7 af 1. februar 2020 om æbler ophæves den 1. marts 2027."),), "2027-03-01"), (((9, i2027, op.replace("ophæves", "ophæves d. 1. marts 2027")),), "2027-03-01"), (((9, i2027, op.replace("ophæves", "ophæves med udgangen af 2027")),), None), \
            (((2, "Styrelsen fastsætter vilkår om tidspunkt og ikrafttrædelsen af tilskuddets bortfald."), (9, i2027, op)), "2027-01-01"), \
            (((2, "Aftalen anmeldes, før den træder i kraft."), (9, i2027, op)), "2027-01-01"), (((9, "Ministeren fastsætter tidspunktet for lovens ikrafttræden.", op),), None), (((9, "Bekendtgørelsen træder i kraft den 1. januar i 2027.", op),), "2027-01-01"), \
            (((8, op), (9, i2027, "§ 8 træder i kraft den 1. juli 2028.")), "2028-07-01"), (((8, op), (9, i2027, "§ 8, stk. 3, træder i kraft den 1. juli 2028.")), None), (((8, op), (9, i2027, "§ 3 træder i kraft den 1. juli 2028.")), "2027-01-01"), \
            (((9, "Bekendtgørelsen træder i kraft den 1. december 2026.", "Bekendtgørelsen har virkning fra den 1. januar 2027.", op),), None), (((9, "Bekendtgørelsen træder i kraft dagen efter bekendtgørelsen i Lovtidende.", op),), "2026-12-18"):
        x_ = forskrift(*linjer)
        (_, s_, par, _, intro), = ophaevede(afsnit_(x_), NUMMER)
        assert ophaevelsesdag(x_, f"{intro} {s_}", par, "2026-12-17") == ventet, linjer
    assert [m[1] for m, *_ in ophaevede([("§ 9", "§ 9.\nFølgende bekendtgørelser ophæves:\n1)\nBekendtgørelse nr. 7 af 1. februar 2020 om æbler.\n2)\nBekendtgørelse nr. 8 af 1. februar 2020 om pærer.")], NUMMER)] == ["7", "8"]
    for ogsaa in ("Bekendtgørelsen ophæver bekendtgørelse nr. 7 af 1. februar 2020 om æbler.", "Bekendtgørelse nr. 7 af den 1 februar 2020 om æbler, der kan spises, ophæves.", "Bekendtgørelse nr.\n7 af 1. februar 2020 om æbler ophæves.",
                  "Bekendtgørelse nr. 7 af 1. februar 2020 om æbler ophæves, idet dog § 3 forbliver i kraft.", "Bekendtgørelse nr. 7 af 1. februar 2020 om æbler, som ændret ved bekendtgørelse nr. 40 af 1. maj 2020, ophæves.",
                  "Bekendtgørelse nr. 7 af 1. februar 2020, som senest ændret ved § 3 i bekendtgørelse nr. 40 af 1. maj 2020, bekendtgørelse nr. 41 af 1. maj 2021 og § 2 i bekendtgørelse nr. 42 af 1. maj 2022, ophæves."):
        assert [m[1] for m, *_ in ophaevede([("§ 9", ogsaa)], NUMMER)] == ["7"], ogsaa
    assert [m[1] for m, *_ in ophaevede([("§ 9", "Bekendtgørelse nr. 7 af 1. februar 2020, som ændret ved bekendtgørelse nr. 40 af 1. maj 2020, og bekendtgørelse nr. 8 af 1. februar 2020 ophæves.")], NUMMER)] == ["7", "8"]
    a, b = "nr. 40 af 1. maj 2020", "nr. 41 af 1. maj 2021"
    for kaede in (f"som ændret ved lov {a} om pærer og senest ved § 3 i lov {b}", f"som ændret ved lov {a} om pærer, og senest ved lov {b}", f"der senest ved bekendtgørelse {b} er ændret",
                  f"som ændret ved § 2 i lov {a} og ved lov {b}", f"som ændret ved lov {a}, ved § 2 i lov {b}", f"som ændret ved lov {a}, og ved bekendtgørelse {b}",
                  f"som ændret bl.a ved § 3 i lov {a}", f"som ændret ved blandt andet bekendtgørelse {a}", f"som ændret ved kongelig anordning {a}", f"som ændret ved bekendtgørelsen {a}",
                  f"som ændret ved lov {a} og senest ved § 4 lov {b}"):
        assert [m[1] for _, m in egne_henvisninger(f"I lov nr. 7 af 1. februar 2020, {kaede}, ophæves § 3.", NUMMER)] == ["7"], kaede
    for hele in ("Lov nr. 7 af 1. februar 2020 om æbler ophæves ved § 8 i denne lov.", "Lov nr. 7 af 1. februar 2020 om æbler ophæves, og regler udstedt efter lov nr. 9 af 1. februar 2020, der ophæves ved § 8, forbliver i kraft."):
        assert [m[1] for m, *_ in ophaevede([("§ 9", hele)], NUMMER)] == ["7"], hele
    for ikke in ("Bekendtgørelse nr. 7 af 1. februar 2020 kan ophæves af ministeren.", "Bekendtgørelse nr. 7 af 1. februar 2020 ophæves, bortset fra § 3.", "§ 3 i bekendtgørelse nr. 7 af 1. februar 2020 ophæves.", "Ministeren kan bestemme, at bekendtgørelse nr. 7 af 1. februar 2020 ophæves.",
                 "Regler udstedt efter bekendtgørelse nr. 7 af 1. februar 2020 forbliver i kraft, indtil de ophæves.", "I lov nr. 7 af 1. februar 2020 om æbler foretages følgende ændringer: § 5 ophæves.",
                 "Regler udstedt i medfør af de bestemmelser i lov om æbler, jf. lovbekendtgørelse nr. 7 af 1. februar 2020, der ophæves ved § 8, nr. 6, forbliver i kraft.",
                 *(f"{led} lov nr. 7 af 1. februar 2020{og}, {ved} § 8, forbliver i kraft." for led in ("De regler i", "Bestemmelserne i", "De hidtidige bestemmelser i", "De bestemmelser om tilsyn i", "Regler udstedt i medfør af")
                   for og in ("", " og lov nr. 9 af 1. februar 2020") for ved in ("der ophæves ved", "som samtidig ophæves ved")),
                 "Lov nr. 7 af 1. februar 2020 om æbler, der ophæves i medfør af § 55, gælder for sager fra 2025.", "I lov om æbler, jf. lovbekendtgørelse nr. 7 af 1. februar 2020, som senest ændret ved lov nr. 40 af 1. maj 2020, ophæves § 108.", "I bekendtgørelse nr. 7 af 1. februar 2020 om æbler udgår eller ophæves følgende bestemmelser:"):
        assert ophaevede([("§ 9", ikke)], NUMMER) == [], ikke
    hd = lambda i, status="historisk", markeret="2026-12-17", type_="bekendtgørelse", u=None, rolle="hoved", navn="Bekendtgørelse om æbler": {"id": i, "navn": navn, "type": type_, "dokumentrolle": rolle, "kilder": [f"https://x.dk/{i}"],
        "status": {"vaerdi": status}, "datoer": {"udstedt": u or f"{i.split('-')[1]}-02-01", **({"historisk_markeret": markeret} if status == "historisk" else {})}}
    hids = {d["id"]: d for d in (hd("lta-2020-7"), hd("lta-2021-3", type_="ændringsbekendtgørelse", rolle="ændring", markeret="2026-12-16"), hd("lta-2022-4", type_="ændringsbekendtgørelse", rolle="ændring", markeret="2026-12-15"), hd("lta-2026-99", "gældende", u="2026-12-16"))}
    heks = {"lta-2021-3": {"ÆndrerI": "BEK nr 7 af 01/02/2020"}, "lta-2022-4": {"ÆndrerI": "BEK nr 7 af 01/02/2020"}, "lta-2020-7": {"SenereAendringer": "BEK nr 3 af 01/02/2021,BEK nr 99 af 16/12/2026"}}

    def holdt(tekster: dict, ids: dict = hids, idag: str = "2026-12-25", egen_dag=lambda i: "", sat: dict | None = None) -> tuple[dict, dict]:
        numre = nummerindeks(ids)
        felter = senere_i_felterne(ids, heks, numre)
        return hold_i_kraft(ids, heks, ophaevelser_i_tekst(tekster.items(), ids, numre, felter, afsnit_, lambda i: ids[i]["datoer"]["udstedt"], sat or {}), felter, idag, egen_dag)

    y = {"lta-2026-99": forskrift((9, i2027, op))}
    h, g = holdt(y)
    assert h["lta-2020-7"] == {"vaerdi": "lta-2026-99", "dag": "2027-01-01", "paragraf": "§ 9", "ophaevelse": op, "ikrafttraeden": [i2027], "historisk_markeret": "2026-12-17", "kilder": ["https://x.dk/lta-2026-99"],
                               "sikkerhed": "verificeret", "metode": "ophaevelsesbestemmelse"}
    assert h["lta-2021-3"] == {"vaerdi": "lta-2026-99", "dag": "2027-01-01", "historisk_markeret": "2026-12-16", "kilder": ["https://x.dk/lta-2026-99"], "foelger": "lta-2020-7", "sikkerhed": "sandsynlig", "metode": "aendret-forskrift"}
    assert h.keys() == {"lta-2020-7", "lta-2021-3"} and g.keys() == {"lta-2022-4"}
    to = {**hids, **{i: hd(i, type_="ændringsbekendtgørelse", rolle="ændring", markeret=m) for i, m in (("lta-2021-3", "2026-12-10"), ("lta-2022-4", "2026-12-09"))}, "lta-2020-7": hd("lta-2020-7", markeret="2026-12-10"), "lta-2026-97": hd("lta-2026-97", "gældende", u="2026-12-10")}
    assert holdt({**y, "lta-2026-97": y["lta-2026-99"]}, to)[0].keys() == {"lta-2020-7", "lta-2021-3"}
    mellem = {**to, "lta-2022-4": hd("lta-2022-4", type_="ændringsbekendtgørelse", rolle="ændring", markeret="2026-12-12")}
    assert holdt({**y, "lta-2026-97": y["lta-2026-99"]}, mellem)[0].keys() == {"lta-2020-7", "lta-2021-3"}
    assert holdt({"lta-2026-99": forskrift((8, op), (9, i2027, "§ 8 træder i kraft den 1. juli 2028."))})[0]["lta-2020-7"]["ikrafttraeden"] == ["§ 8 træder i kraft den 1. juli 2028."]
    minister = {"lta-2026-99": forskrift((8, "Loven træder i kraft den 1. juli 2020, jf. dog stk. 2.", "Ministeren fastsætter tidspunktet for ikrafttrædelse af § 9."), (9, op))}
    h = holdt(minister, {**hids, "lta-2026-98": hd("lta-2026-98", "gældende")}, sat={("lta-2026-99", "9"): ("2027-01-01", "lta-2026-98", [i2027])})[0]["lta-2020-7"]
    assert (h["dag"], h["sat_i_kraft_ved"], h["ikrafttraeden"], h["kilder"]) == ("2027-01-01", "lta-2026-98", [i2027], ["https://x.dk/lta-2026-99", "https://x.dk/lta-2026-98"])
    assert holdt(minister)[1]["lta-2020-7"] == "ophævelsens dag kan ikke læses: lta-2026-99"
    h, g = holdt(y, idag="2027-01-01")
    assert not h and g["lta-2020-7"] == "ophævelsen er trådt i kraft: 2027-01-01 ved lta-2026-99"
    aebler = "nr. 7 af 1. februar 2020 om æbler"
    lids = {d["id"]: d for d in (hd("lta-2020-7", type_="lov", navn="Lov om æbler"), hd("lta-2021-8", type_="lovbekendtgørelse", navn="Bekendtgørelse af lov om æbler"), hd("lta-2026-99", "gældende", type_="lov", navn="Lov om frugt", u="2026-12-16"))}

    def kun_ophaevet(saetning: str) -> bool:
        xml = forskrift((8, "Loven træder i kraft den 1. januar 2027."), (9, f"Lov {aebler} ophæves."), (10, saetning))
        fund = ophaevelser_i_tekst([("lta-2026-99", xml)], lids, nummerindeks(lids), {}, afsnit_, lambda i: lids[i]["datoer"]["udstedt"], {})
        assert fund.keys() == {"lta-2020-7"}, saetning
        return kun_ophaevet_af(fund, lids, lambda i: xml) == {"lta-2020-7": {"lta-2026-99"}}

    for retter in (f"I lov {aebler} foretages følgende ændring:", f"I lov {aebler} ændres § 3 således:", f"§ 3 i lov {aebler} affattes således:", f"I § 3, stk. 2, i lov {aebler} indsættes »frisk«.",
                   f"I lov {aebler}, som ændret ved lov nr. 40 af 1. maj 2020, udgår § 3.", "I lov om æbler, jf. lovbekendtgørelse nr. 8 af 1. februar 2021, ændres »frisk« til: »ny«.", f"I medfør af § 5 i lov om frugt ændres § 3 i lov {aebler}.",
                   f"§ 3 i lov {aebler}, ophæves den 1. juli 2026.", f"I lov {aebler} ophæves § 3.", f"§ 3 i lov nr. 9 af 1. februar 2020 og lov {aebler} ophæves.", f"Bilag 1 til lov {aebler} ophæves.", f"I lov {aebler}:",
                   f"I § 3 i lov {aebler} rettes »5 kr.« til »6 kr.«.", f"I § 3 i lov {aebler} sættes »6 kr.« i stedet for »5 kr.«.", f"Fristen i § 3 i lov {aebler} forlænges til den 1. januar 2030.", f"§ 3 i lov {aebler} udskydes til den 1. januar 2030.",
                   f"§ 3 i lov {aebler} finder ikke længere anvendelse og udelades.", f"§ 3 i lov {aebler} gælder ikke længere.", f"Denne lov ændrer § 3 i lov {aebler}.", f"I § 3 i lov {aebler} bliver stk. 3 til stk. 2.", f"I henhold til overgangsreglen i lov {aebler}, ændres § 3 i samme lov."):
        assert not kun_ophaevet(retter), retter
    for naevner_ in (f"Regler udstedt i medfør af lov {aebler} forbliver i kraft, indtil de ophæves eller erstattes af nye regler.", f"Regler udstedt i medfør af § 3 i lov {aebler} ophæves.", f"Loven gælder ikke for sager efter lov {aebler}.",
                     f"Bestemmelserne i lov {aebler}, der ændres ved § 8, gælder for ansøgninger fra 2025.", f"I lov nr. 9 af 1. februar 2020 om pærer, som ændret bl.a. ved § 1 i lov nr. 40 af 1. maj 2020 og § 2 i lov {aebler}, ændres § 3.", f"I lov nr. 9 af 1. februar 2020 om pærer ændres »lov {aebler}« til: »denne lov«.",
                     f"§ 3 i lov {aebler} finder fortsat anvendelse for sager fra 2025.", f"I § 3 i lov {aebler} er der fastsat regler om frister.", f"Tilladelser til sætteskippere efter lov {aebler} bevarer deres gyldighed.", f"Lov {aebler} sættes i kraft for Grønland."):
        assert kun_ophaevet(naevner_), naevner_
    raekke = lambda i, type_, titel, dag, markeret="", **k: {"EliUrl": f"https://retsinformation.dk/eli/{i.replace('-', '/')}", "DokumentType": type_, "Titel": titel, "UnderskriftDato": dag, "ACCN": i,
                                                             **({"Historisk": "True", "HistoriskDato": markeret} if markeret else {"Historisk": "False"}), **k}
    eksport = [raekke("lta-2020-7", "Bekendtgørelse", "Bekendtgørelse om æbler", "20200201", "20261217", SenereAendringer="BEK nr 3 af 01/02/2021,BEK nr 99 af 16/12/2026"),
               raekke("lta-2021-3", "Ændringsbekendtgørelse", "Bekendtgørelse om ændring af bekendtgørelse om æbler", "20210201", "20261217", ÆndrerI="BEK nr 7 af 01/02/2020"),
               raekke("lta-2026-99", "Bekendtgørelse", "Bekendtgørelse om frugt", "20261216"),
               raekke("lta-2018-691", "Lov", "Lov om pærer", "20180608", "20220621", SenereAendringer="LOV nr 871 af 21/06/2022"),
               raekke("lta-2022-871", "Lov", "Lov om dadler", "20220621", ÆndrerI="LOV nr 691 af 08/06/2018"),
               raekke("lta-2025-5", "Bekendtgørelse", "Bekendtgørelse om figner", "20250102", "20261217", SenereAendringer="BEK nr 6 af 16/12/2026"),
               raekke("lta-2026-6", "Ændringsbekendtgørelse", "Bekendtgørelse om ændring af bekendtgørelse om figner", "20261216", ÆndrerI="BEK nr 5 af 02/01/2025"),
               raekke("lta-2025-8", "Bekendtgørelse", "Bekendtgørelse om blommer", "20250102", "20261217", SenereAendringer="BEK nr 9 af 16/12/2026"),
               raekke("lta-2026-9", "Ændringsbekendtgørelse", "Bekendtgørelse om ændring af bekendtgørelse om blommer", "20261216", ÆndrerI="BEK nr 8 af 02/01/2025")]
    xml = {"lta-2026-99": y["lta-2026-99"], "lta-2026-6": forskrift((1, i2027, "Bekendtgørelse nr. 5 af 2. januar 2025 om figner ophæves.")),
           "lta-2026-9": forskrift((1, "I bekendtgørelse nr. 8 af 2. januar 2025 om blommer ændres § 3 således:", "1. Prisen er 5 kr."), (2, i2027, "Bekendtgørelse nr. 8 af 2. januar 2025 om blommer ophæves.")),
           "lta-2022-871": forskrift((31, "Loven træder i kraft den 1. juli 2022."), (32, "Lov nr. 691 af 8. juni 2018 om pærer ophæves."), (34, "I lov nr. 691 af 8. juni 2018 om pærer foretages følgende ændring:", "1. § 5 ophæves."))}
    klage = [{"id": i, "klage_tilsyn": [["§ 4", "Afgørelser efter § 3 kan påklages til Frugtnævnet."]]} for i in ("lta-2020-7", "lta-2018-691", "lta-2025-5", "lta-2025-8")]
    frugtnaevn = {"id": "naevn-frugt", "navn": "Frugtnævnet", "type": "nævn", **{f: {"sikkerhed": "ukendt"} for f in P.B.CLAIM_FIELDS}}
    for dag in ("2026-12-25", "2027-01-01"):
        kanter, docs, kort = proevekatalog(dag, eksport, xml, klage + [{"id": i} for i in xml], [frugtnaevn])
        fundet = {e["to"]: e.get("senere_aendret_ved") for e in kanter if e["type"] == "klageinstans"}
        assert fundet == {"lta-2020-7": ["lta-2021-3"], "lta-2018-691": ["lta-2022-871"], "lta-2025-5": None, "lta-2025-8": ["lta-2026-9"]}, (dag, fundet)
        assert {d["id"]: (d["aendrer"], d.get("kun_ophaever")) for d in docs if "aendrer" in d} == {"lta-2021-3": (["lta-2020-7"], None), "lta-2022-871": (["lta-2018-691"], None), "lta-2026-6": (["lta-2025-5"], ["lta-2025-5"]), "lta-2026-9": (["lta-2025-8"], None)}, (dag, docs)
        assert {r[0]: r[12] for r in kort["rows"] if r[0] in ("2022-871", "2026-6", "2026-9")} == {"2022-871": "2018-691", "2026-6": "", "2026-9": "2025-8"}, (dag, kort)
    titler_ = {"lta-2026-1": "Bekendtgørelse", "lta-2026-2": "Ændringsbekendtgørelse", "retsinfo-2026-3": "Cirkulære (1 sp)", "lta-2026-4": "Lov"}
    underskrevne = [raekke(i, t, f"{t} om kvæder", "20260102", Ressort="Æbleministeriet", **({"AdministrerendeMyndighed": "Kvædestyrelsen"} if i != "lta-2026-4" else {})) for i, t in titler_.items()]
    steder = {"lta-2026-1": "Pærestyrelsen", "lta-2026-2": "x", "retsinfo-2026-3": "Pærestyrelsen", "lta-2026-4": "Pærestyrelsen"}
    docs = proevekatalog("2026-12-25", underskrevne, {}, [{"id": i, "underskrevet_af": v} for i, v in steder.items()], [frugtnaevn])[1]
    assert {d["id"]: (d["udstedt_af"]["vaerdi"], d["udstedt_af"]["metode"], d.get("administrerende_myndighed")) for d in docs} == {
        "lta-2026-1": ("Pærestyrelsen", UNDERSKRIFT, "Kvædestyrelsen"), "lta-2026-2": ("Kvædestyrelsen", METODE, "Kvædestyrelsen"),
        "retsinfo-2026-3": ("Pærestyrelsen", UNDERSKRIFT, "Kvædestyrelsen"), "lta-2026-4": ("Æbleministeriet", METODE, None)}, docs
    assert holdt({})[1]["lta-2020-7"] == "ingen hentet gældende forskrift ophæver dokumentet med nummer og dato: Retsinformation nævner lta-2026-99"
    for tekst_, andre_, egen_, grund in ((y, {"lta-2020-7": hd("lta-2020-7", markeret="2026-12-01")}, "", "markeret som historisk, før"), (y, {"lta-2026-99": hd("lta-2026-99", u="2026-12-16")}, "", "ingen hentet gældende"),
                                         (y, {}, "2027-01-01", "dokumentet træder først selv i kraft senere"), ({"lta-2026-99": forskrift((9, op))}, {}, "", "ophævelsens dag kan ikke læses: lta-2026-99")):
        h, g = holdt(tekst_, {**hids, **andre_}, egen_dag=lambda i, e=egen_: e)
        assert not h and g["lta-2020-7"].startswith(grund), (grund, g)
    sen = holdt(y, egen_dag=lambda i: "2027-01-01" if i == "lta-2021-3" else "")
    assert sen[0].keys() == {"lta-2020-7"} and sen[1]["lta-2021-3"] == "dokumentet træder først selv i kraft senere: 2027-01-01"
    nyudstedt = {**hids, "lta-2020-7": hd("lta-2020-7", u="2026-12-03")}
    y3 = {"lta-2026-99": y["lta-2026-99"].replace("1. februar 2020", "3. december 2026")}
    assert [holdt(y3, nyudstedt, egen_dag=lambda i, e=e: e)[0]["lta-2020-7"]["sikkerhed"] for e in ("", None, "2026-12-04")] == ["sandsynlig", "sandsynlig", "verificeret"]
    vids = {d["id"]: d for d in (hd("retsinfo-2026-9601", u="2026-06-19", type_="vejledning", navn="Vejledning om satser pr. 1. januar 2026 (Til kommunerne)"), hd("retsinfo-2026-10413", "gældende", u="2026-12-16", type_="vejledning"))}
    heks["retsinfo-2026-9601"] = {"SenereAendringer": "VEJ nr 10413 af 16/12/2026"}
    fra, om = "har virkning fra den 1. januar 2027.", "af 19. juni 2026 om satser pr. 1. januar 2026"
    for linjer_, ventet in ((("Denne vejledning erstatter den tidligere vejledning nr. 9601 " + om + ".", "Denne vejledning " + fra), "verificeret"), (("Vejledningen er gældende fra 1. januar 2027 og erstatter vejledning nr. 9601 af 19/06/2026.",), "verificeret"),
                            (("Cirkulæret " + fra, "Samtidig ophæves Frugtministeriets cirkulære " + om + "."), "sandsynlig"), (("BL 9-15, 5. udgave af 19. juni 2026, ophæves.", "Denne BL træder i kraft den 1. januar 2027."), "sandsynlig"),
                            (("Vejledning nr. 9601 af 9. juni 2026 ophæves.", "Ophævelsen " + fra), "sandsynlig"), (("Vejledning nr. 9601 af 19. juni 2026 bortfalder, da vejledningen den 1. januar 2027 erstattes af en bekendtgørelse.",), "verificeret"),
                            (("Vejledningen erstatter vejledning nr. 9601 " + om + ".",), None), (("Vejledningen erstatter kapitel 2 i vejledning nr. 9601 " + om + ".", "Vejledningen " + fra), None),
                            (("Vejledningen erstatter vejledning nr. 9601 " + om + ".", "Vejledningen beskriver regler, der " + fra), None), (("Vejledningen erstatter vejledning nr. 9602 af 9. juni 2026.", "Vejledningen " + fra), None)):
        h = holdt({"retsinfo-2026-10413": forskrift((1, *linjer_)).replace("§ 1.", "")}, vids)[0].get("retsinfo-2026-9601", {})
        assert (h.get("dag"), h.get("sikkerhed")) == (ventet and "2027-01-01", ventet), linjer_
    del heks["retsinfo-2026-9601"]
    skaev = {"lta-2026-99": forskrift((9, i2027, op.replace("1. februar", "3. februar")))}
    assert holdt(skaev)[0]["lta-2020-7"]["sikkerhed"] == "sandsynlig" and not holdt({"lta-2026-99": skaev["lta-2026-99"].replace("2020", "2021")})[0]
    hjem = [{"type": "hjemmel_for", "from": i} for i in ("lta-2026-99", "lta-2020-7", "lta-1-1")]
    assert dater_hjemmel(hjem, hids, {"lta-2026-99": "2027-01-01", "lta-2020-7": "2020-03-01"}.get, "2026-12-25") == 1 and hjem[0]["gyldig_fra"] == "2027-01-01"
    assert dater_hjemmel(hjem, hids, {"lta-2026-99": "2027-01-01"}.get, "2027-01-01") == 0 and "gyldig_fra" not in hjem[0]
    lov_ = lambda i, status, **k: hd(i, status, type_="lovbekendtgørelse", navn="Bekendtgørelse af lov om æbler", **k)
    lids = {"lta-2020-7": lov_("lta-2020-7", "historisk"), "lta-2026-99": hids["lta-2026-99"]}
    assert "lta-2020-7" in holdt(y, lids)[0] and holdt(y, {**lids, "lta-2026-98": lov_("lta-2026-98", "gældende")})[1]["lta-2020-7"].startswith("loven har en nyere gældende lovbekendtgørelse")
    maalt = [bek, {**bek, "id": "b2", "ministerium": {"sikkerhed": "ukendt"}, "registry_ids": []}, {**bek, "id": "l1", "type": "lov"}, {**bek, "id": "g1", "territorium": "GL"},
             {**bek, "id": "a1", "dokumentrolle": "ændring"}, {**bek, "id": "h1", "status": {"vaerdi": "historisk"}}, {**bek, "id": "u1", "retsomraade": None}]
    tal = daekning(maalt, [{"from": "b2", "type": "henviser_til", "to": "lta-1-1", "beskrivelse": "nævner loven"}], {"b1", "l1"})
    assert dict(tal["frugt"]) == {"gaeldende_alle": 5, "gaeldende": 3, "udsteder": 3, "lovhenv": 1, "registry": 2, "ressort": 2, "regulering": 2, "hjemmel": 1, "love": 1,
                                  "gl_fo": 1, "aendring_ikraft_ophaev": 1} and tal["ikke-klassificeret"]["gaeldende"] == 1
    print("selftest ok")


if __name__ == "__main__":
    kommando = sys.argv[1] if len(sys.argv) > 1 else ""
    if kommando == "selftest":
        selftest()
    elif kommando in ("hent", "katalog"):
        print(json.dumps(hent(*sys.argv[2:5]) if kommando == "hent" else katalog(), ensure_ascii=False, indent=1))
    elif kommando == "unavngivne":
        sys.stdout.write(unavngivne())
    else:
        sys.exit(__doc__)
