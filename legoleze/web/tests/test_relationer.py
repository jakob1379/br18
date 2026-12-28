from __future__ import annotations

import html
import json
import re
import subprocess
import sys
import unittest
from collections import Counter
from functools import cache
from pathlib import Path
from urllib.parse import unquote, urljoin

import yaml
from byg import (
    FIXTURE,
    WEB,
    artikel,
    byg_aendret,
    bygget,
    dokumenter,
    laes_linjer,
    ret_dokument,
    ret_linjer,
    ret_register,
    side,
    soegeindeks,
    tekst,
    tilfoej_dokumenter,
    uden_foldede,
)

KANTER = "dk-regulering/katalog/kanter.jsonl"
REGISTER = yaml.safe_load((FIXTURE / "dk-regulering/registry.yaml").read_text(encoding="utf-8"))
NODER = {n["id"]: n for n in REGISTER["nodes"]}
DOKUMENTER = dokumenter()
GAELDENDE = {id for id, d in DOKUMENTER.items() if d["status"]["vaerdi"] == "gældende"}
LEJELOVEN = "lta-2022-341"
SKABELON = "lta-2013-1604"
IKRAFT = "lta-2023-1699"
NAEVNT_I_FELTET = "lta-2022-1311"
KUN_I_SENERE = "lta-2017-472"
OPHAEVER = "lta-2025-1641"
METODER_UDEN_KILDE = ("maskinelt klassificeret", "overtaget fra den lovgivning, dokumentet hører under")
UDEN_EGNE_REGLER = {25: "lta-2003-89", 26: "lta-2010-1042", 500: "lta-2015-1369", 501: "lta-2020-6"}
MED_TEKST_UDEN_EGNE_REGLER = {10: "lta-2014-1249", 11: "lta-2025-1641"}
KUN_NAEVNT = "Nævnt sammen med"
REGLER = "Regler udstedt med hjemmel i denne"
OVERSKRIFTER = {
    "delegation": ("Har delegeret til", "Har fået delegeret opgaver fra"),
    "domstolsproevelse": ("Prøver afgørelser efter eller fra", "Domstolsprøvelse"),
    "henviser_til": ("Henviser til", "Henvist til af"),
    "implementerer_EU": ("Gennemfører EU-ret", "Gennemført i dansk ret ved"),
    "klageinstans": ("Behandler klager efter eller over", "Klageinstans"),
    "ressortansvar": ("Har ressortansvar for", "Ressort"),
    "tilsyn": ("Fører tilsyn efter eller med", "Tilsyn"),
    "udsteder": ("Har udstedt", "Udstedt af"),
}


def dokument_for(id: str) -> str:
    node = NODER.get(id, {})
    maal = node.get("katalog_id")
    return maal if maal and not (node["status"] == "ophævet" and maal in GAELDENDE) else id


def overskrifter(kant: dict) -> tuple[str, str]:
    til = kant["to"]
    if kant["type"] == "implementerer_EU" and kant["sikkerhed"] == "ukendt":
        return KUN_NAEVNT, KUN_NAEVNT
    if kant["type"] != "hjemmel_for":
        return OVERSKRIFTER[kant["type"]]
    if til.startswith("lta-") or NODER.get(til, {}).get("type") in ("lov", "bekendtgørelse"):
        return REGLER, "Hjemmel"
    return "Andet, der hører under denne", "Lovgivning, dokumentet vedrører" if til in DOKUMENTER else "Hjemmel"


def kanter() -> list[dict]:
    alle = [{"metode": "registry", **k} for k in REGISTER["edges"]] + laes_linjer(FIXTURE / KANTER)
    return [{**k, "from": dokument_for(k["from"]), "to": dokument_for(k["to"])} for k in alle]


def sted(ud: Path, id: str) -> str | None:
    return next((s for s in (f"{mappe}/{id}" for mappe in ("dok", "myndigheder", "kilder", "eu")) if (ud / "site" / s / "index.html").is_file()), None)


def sektion(ud: Path, sti: str, titel: str) -> tuple[int, str] | None:
    fundet = re.search(rf"(?s)<h2\b[^>]*>{re.escape(titel)}(?: \(([\d.]+)\))?(?=\s*<).*?</h2>(.*?)(?=<h2\b|</article>)", artikel(ud, sti))
    return (int((fundet[1] or "0").replace(".", "")), fundet[2]) if fundet else None


def ressortfelt(ud: Path, sti: str) -> str | None:
    """Et enkelt ressort står i dokumentets oplysninger i stedet for i sit eget afsnit."""
    fundet = re.search(r"(?s)<td[^>]*>Ressort</td>\s*<td[^>]*>(.*?)</td>", artikel(ud, sti))
    return fundet[1] if fundet else None


def raekker(html_: str) -> list[str]:
    """De yderste punkter; en række kan selv have en foldet liste."""
    fundne, dybde, start = [], 0, 0
    for m in re.finditer(r"<(/?)li>", html_):
        dybde += -1 if m[1] else 1
        if not m[1] and dybde == 1:
            start = m.end()
        elif m[1] and dybde == 0:
            fundne.append(html_[start : m.start()])
    return fundne


def uden_mellemrum(tekst_: str) -> str:
    return "".join(tekst_.split())


def maal(raekke: str, sti: str) -> list[str]:
    """Adresserne på de links, rækken har, uden skråstreg til sidst."""
    adresser = (urljoin(f"/{sti}/", html.unescape(h)) for h in re.findall(r'href="([^"]*)"', raekke))
    return [unquote(a.removeprefix("/").replace("/#", "#").rstrip("/")) for a in adresser]


def viser(raekke: str, sti: str, id: str) -> bool:
    foerste = raekke.split(" · ")[0]
    if id not in GAELDENDE and id in DOKUMENTER:
        kilde = DOKUMENTER[id]["kilder"][0].removesuffix("/xml")
        return kilde in maal(foerste, sti) and "(ikke gældende)" in tekst(foerste)
    return maal(foerste, sti)[:1] == [sted(bygget(), id)] or any(m.endswith(f"#{id}") for m in maal(foerste, sti)[:1])


@cache
def aendret() -> tuple[Path, list[str]]:
    """Grupper på 10, 11, 25, 26, 500 og 501 rækker og de kanter, fixturen ikke har."""
    nye = []

    def ret(data: Path) -> None:
        nye.extend(tilfoej_dokumenter(data, SKABELON, 501))
        skabelon = next(k for k in laes_linjer(data / KANTER) if k["from"] == SKABELON and k["type"] == "hjemmel_for")
        henvisning = next(k for k in laes_linjer(data / KANTER) if k["type"] == "henviser_til" and k["sikkerhed"] == "verificeret")
        ekstra = [{**skabelon, "from": lov, "to": id, "kilder": DOKUMENTER[lov]["kilder"]} for antal, lov in [*UDEN_EGNE_REGLER.items(), *MED_TEKST_UDEN_EGNE_REGLER.items()] for id in nye[:antal]]
        ekstra += [
            {**skabelon, "from": "lta-1938-247", "to": "lta-1974-252"},
            {**skabelon, "from": LEJELOVEN, "to": "lta-2017-472", "from_bestemmelse": ["§ 9999, stk. 1", "§ 2"], "kilder": ["https://example.org/tredje-side"]},
            {**skabelon, "from": "lta-2018-1142", "to": "lta-2017-472", "from_bestemmelse": ["§ 2"], "kilder": [], "sikkerhed": "sandsynlig"},
            {**henvisning, "from": "lta-2018-1518", "to": "lta-2023-1558"},
            {**henvisning, "from": "lta-1983-365", "to": "lta-2017-472"},
            *({**henvisning, "from": fra, "to": "retsinfo-2025-9886"} for fra in ("lta-1983-365", "lta-2024-1170")),
        ]
        with (data / KANTER).open("a", encoding="utf-8") as fh:
            fh.writelines(json.dumps(k, ensure_ascii=False) + "\n" for k in ekstra)
        ret_linjer(data / KANTER, lambda k: k.update(kilder=[*k["kilder"], "https://example.org/note"]) if k["metode"] == "fodnote" else None)
        ret_linjer(data / KANTER, lambda k: k.update(sikkerhed="verificeret") if (k["from"], k["to"], k["metode"]) == (NAEVNT_I_FELTET, LEJELOVEN, "titel-navnematch") else None)
        for id, sikkerhed, metode in ((NAEVNT_I_FELTET, "sandsynlig", "senere-aendringer"), ("lta-2023-1793", "verificeret", "senere-aendringer+tekst")):
            grundlag = {"til": KUN_I_SENERE, "metode": metode, "sikkerhed": sikkerhed, "kilder": DOKUMENTER[KUN_I_SENERE]["kilder"]}
            ret_dokument(data, id, aendrer=[*DOKUMENTER[id]["aendrer"], KUN_I_SENERE], aendrer_grundlag=[grundlag])
        ret_dokument(data, OPHAEVER, aendrer=[*DOKUMENTER[OPHAEVER]["aendrer"], KUN_I_SENERE], kun_ophaever=[KUN_I_SENERE])
        ret_dokument(data, IKRAFT, kun_ophaever=DOKUMENTER[IKRAFT]["aendrer"])
        ret_linjer(data / KANTER, lambda k: k.update(senere_aendret_ved=nye[:3]) if (k["from"], k["to"]) == ("naevn-huslejenaevn", LEJELOVEN) else None)
        ret_linjer(data / KANTER, lambda k: k.update(senere_aendret_ved=[LEJELOVEN, IKRAFT]) if (k["from"], k["to"]) == ("dom-boligretten", "lta-2019-929") else None)

    resultat, ud = byg_aendret(ret)
    if resultat.returncode or "No issues found" not in resultat.stdout + resultat.stderr:
        raise AssertionError(resultat.stdout + resultat.stderr)
    return ud, nye


class RelationerTest(unittest.TestCase):
    maxDiff = None

    def raekke(self, ud: Path, sti: str, titel: str, id: str) -> str:
        fundet = sektion(ud, sti, titel)
        if titel == "Ressort" and not fundet and (felt := ressortfelt(ud, sti)):
            return felt
        self.assertIsNotNone(fundet, f"{titel} mangler på {sti}")
        self.assertEqual(fundet[0], len(raekker(fundet[1])))
        fundne = [r for r in raekker(fundet[1]) if viser(r, sti, id)]
        self.assertEqual(len(fundne), 1, f"{id} under {titel} på {sti}")
        return fundne[0]

    def test_hver_relation_staar_paa_begge_sider_med_maerke_og_kilder(self) -> None:
        samlet: dict[tuple, list[dict]] = {}
        for kant in kanter():
            samlet.setdefault((kant["from"], kant["to"], kant["type"]), []).append(kant)
        vist = 0
        for (fra, til, type_), ens in samlet.items():
            fra_register = [k for k in ens if k["metode"] == "registry"]
            egne = {k for e in (fra, til) if e in DOKUMENTER for k in (DOKUMENTER[e]["kilder"][0].removesuffix("/xml"),)}
            kilder = {k.removesuffix("/xml") if "retsinformation.dk" in k else k for kant in ens for k in kant["kilder"]}
            for egen, anden, titel in ((fra, til, overskrifter(ens[0])[0]), (til, fra, overskrifter(ens[0])[1])):
                if not (sti := sted(bygget(), egen)) or (type_ == "henviser_til" and egen == til and anden in DOKUMENTER and anden not in GAELDENDE):
                    continue
                with self.subTest(side=sti, titel=titel, anden=anden):
                    raekke = self.raekke(bygget(), sti, titel, anden)
                    vist += 1
                    maerke = f"om#{ens[0]['sikkerhed']}"
                    i_oplysninger = raekke == ressortfelt(bygget(), sti)
                    if titel == KUN_NAEVNT:
                        self.assertNotIn("ukendt", tekst(raekke))
                        self.assertIn(f"Under »{KUN_NAEVNT}« er det ukendt, om det ene gennemfører det andet.", tekst(artikel(bygget(), sti)))
                    elif ens[0]["sikkerhed"] != "verificeret" or i_oplysninger:
                        self.assertIn(maerke, maal(raekke, sti))
                    else:
                        self.assertFalse([m for m in maal(raekke, sti) if m.startswith("om#")])
                        self.assertIn("En sammenhæng uden markering er verificeret.", tekst(artikel(bygget(), sti)))
                    self.assertEqual(bool(fra_register) or any(k["metode"] == "registry" for k in ens), "fra registeret" in tekst(raekke))
                    for kilde in kilder if fra_register or i_oplysninger else kilder - egne:
                        self.assertIn(kilde, [html.unescape(h) for h in re.findall(r'href="([^"]*)"', raekke)])
                    if not kilder:
                        self.assertTrue(tekst(raekke).endswith("kilde ikke angivet" if i_oplysninger else METODER_UDEN_KILDE), tekst(raekke))
                        if not i_oplysninger:
                            self.assertRegex(tekst(artikel(bygget(), sti)), r"En række, der kun er (?:maskinelt|overtaget) [^.]*, har ingen kilde\.")
                    elif not i_oplysninger and not fra_register and kilder <= egne:
                        self.assertRegex(tekst(artikel(bygget(), sti)), r"En række uden kilde bygger (?:ellers )?på dokumentets egen side")
        self.assertGreater(vist, len(samlet))

    def test_ophaevet_hjemmel_vises_med_gaeldende_udgave_naar_den_kendes(self) -> None:
        med_udgave = Counter()
        for kant in kanter():
            if kant["type"] != "hjemmel_for" or kant["from"] in GAELDENDE or kant["from"] not in DOKUMENTER or kant["to"] not in GAELDENDE:
                continue
            sti, lov = f"dok/{kant['to']}", DOKUMENTER[kant["from"]]
            raekke = self.raekke(bygget(), sti, "Hjemmel", kant["from"])
            self.assertIn(lov["identifikatorer"]["lovtidende"], tekst(raekke))
            udgave = kant.get("gaeldende_version")
            med_udgave[bool(udgave)] += 1
            self.assertEqual("gældende udgave:" in tekst(raekke), bool(udgave))
            if udgave:
                self.assertIn(f"dok/{udgave}", maal(raekke, sti))
        self.assertTrue(med_udgave[True] and med_udgave[False])

    def test_relation_i_register_og_katalog_er_en_raekke_med_registerets_maerke(self) -> None:
        registeret = {(k["from"], k["to"], k["type"]): k for k in kanter() if k["metode"] == "registry" and "domaener" in k}
        faelles = [
            (registeret[n], k)
            for k in laes_linjer(FIXTURE / KANTER)
            if (n := (k["from"], k["to"], k["type"])) in registeret and k["sikkerhed"] != registeret[n]["sikkerhed"] and k["metode"] != "registry"
        ]
        self.assertTrue(faelles)
        for fra_register, fra_katalog in faelles:
            sti = sted(bygget(), fra_register["to"])
            raekke = self.raekke(bygget(), sti, overskrifter(fra_register)[1], fra_register["from"])
            maerker = [m for m in maal(raekke, sti) if m.startswith("om#")]
            self.assertEqual(maerker, [] if fra_register["sikkerhed"] == "verificeret" and raekke != ressortfelt(bygget(), sti) else [f"om#{fra_register['sikkerhed']}"])
            self.assertNotIn(fra_katalog["sikkerhed"], tekst(raekke))
            self.assertIn("fra registeret, også ", tekst(raekke))

    def test_ministeriets_side_har_dokumenter_der_kun_har_det_i_feltet(self) -> None:
        med_kant = {(k["from"], k["to"]) for k in kanter() if k["type"] == "ressortansvar"}
        uden = [(m, id) for id in sorted(GAELDENDE) if (m := (DOKUMENTER[id].get("ministerium") or {}).get("vaerdi")) in NODER and (m, id) not in med_kant]
        self.assertTrue(uden)
        for ministerium, id in uden:
            with self.subTest(id):
                self.raekke(bygget(), f"myndigheder/{ministerium}", "Har ressortansvar for", id)

    def test_paragraf_linker_kun_naar_siden_har_ankeret(self) -> None:
        ankre = set(re.findall(r'\bid="([^"]*)"', side(bygget(), f"dok/{LEJELOVEN}")))
        for sti, titel, id, paragraf, anker in (
            ("dok/lta-2022-752", "Hjemmel", LEJELOVEN, "§ 113, stk. 4", "p113-stk4"),
            (f"dok/{LEJELOVEN}", REGLER, "lta-2022-752", "§ 113, stk. 4 i dette dokument", "p113-stk4"),
            ("myndigheder/naevn-huslejenaevn", "Behandler klager efter eller over", LEJELOVEN, "§ 123", "p123"),
        ):
            raekke = self.raekke(bygget(), sti, titel, id)
            self.assertIn(paragraf, tekst(raekke))
            self.assertEqual(f"dok/{LEJELOVEN}#{anker}" in maal(raekke, sti), anker in ankre)

        ud, _ = aendret()
        raekke = self.raekke(ud, "dok/lta-2017-472", "Hjemmel", LEJELOVEN)
        self.assertIn("§ 9999, stk. 1", tekst(raekke))
        self.assertNotIn("p9999", raekke)
        self.assertEqual(f"dok/{LEJELOVEN}#p2" in maal(raekke, "dok/lta-2017-472"), "p2" in ankre)
        uden_tekst = self.raekke(ud, "dok/lta-2017-472", "Hjemmel", "lta-2018-1142")
        self.assertIn("§ 2", tekst(uden_tekst))
        self.assertNotIn("#p", uden_tekst)

    def test_senere_aendringer_og_dokumentets_status_vises(self) -> None:
        aendrede = [k for k in kanter() if k.get("senere_aendret_ved")]
        self.assertEqual({"dokumentstatus" in k for k in aendrede}, {True, False})
        for kant in aendrede:
            sti = sted(bygget(), kant["from"])
            raekke = self.raekke(bygget(), sti, overskrifter(kant)[0], kant["to"])
            self.assertIn("dokumentet er senere ændret ved", tekst(raekke).lower())
            for id in kant["senere_aendret_ved"]:
                self.assertIn(f"dok/{id}", maal(raekke, sti))
            self.assertEqual("(ikke gældende)" in tekst(raekke), "dokumentstatus" in kant)

    def test_mange_senere_aendringer_i_en_raekke_er_foldet_med_antal(self) -> None:
        ud, nye = aendret()
        ventede = ["lta-2025-1641", "lta-2023-1793", "lta-2022-1311", *reversed(nye[:3])]
        for sti, titel, id in ((f"dok/{LEJELOVEN}", "Klageinstans", "naevn-huslejenaevn"), ("myndigheder/naevn-huslejenaevn", "Behandler klager efter eller over", LEJELOVEN)):
            raekke = self.raekke(ud, sti, titel, id)
            aaben, foldet = raekke.split("<details", 1)
            self.assertIn(f"<summary>Dokumentet er ændret ved {len(ventede)} regler</summary>", foldet)
            self.assertNotIn('class="note"', raekke)
            self.assertEqual([[m for m in maal(p, sti) if m.startswith("dok/")] for p in raekker(foldet)], [[f"dok/{i}"] for i in ventede])
            self.assertFalse(set(maal(aaben, sti)) & {f"dok/{i}" for i in ventede})
            self.assertIn("sandsynlig", tekst(aaben))

    def test_en_ikrafttraedelsesbekendtgoerelse_i_retsinformations_liste_vises_i_raekken(self) -> None:
        sti = "myndigheder/dom-boligretten"
        raekke = self.raekke(aendret()[0], sti, "Prøver afgørelser efter eller fra", "lta-2019-929")
        self.assertEqual({f"dok/{LEJELOVEN}", f"dok/{IKRAFT}"} - set(maal(raekke, sti)), set())

    def test_advarslen_og_raekkerne_viser_den_samme_liste_over_aendringer(self) -> None:
        sammenlignet = 0
        for ud in (bygget(), aendret()[0]):
            for fil in sorted((ud / "site/dok").glob("*/index.html")):
                sti = f"dok/{fil.parent.name}"
                html_ = artikel(ud, sti)
                fundet = re.search(r'(?s)<(details|div) class="(?:admonition )?warning">(?=\s*<[^>]*>Ændret af)(.*?)</\1>', html_)
                advarsel = [(maal(r, sti), tekst(r)) for r in raekker(fundet[2])] if fundet else []
                titel = tekst(re.search(r"(?s)<(summary|p)\b.*?</\1>", fundet[2])[0]) if fundet else ""
                with self.subTest(sti):
                    self.assertEqual(sum(map(int, re.findall(r"\b\d+\b", titel))), len(advarsel))
                    for antal, liste in re.findall(r"(?s)<summary>Dokumentet er (?:senere )?ændret ved (\d+) regler</summary><ul>(.*?)</ul>", html_):
                        self.assertEqual(int(antal), len(advarsel))
                        self.assertEqual([(maal(r, sti), tekst(r)) for r in raekker(liste)], advarsel)
                        sammenlignet += 1
                    for r in re.findall(r"(?s)dokumentet er (?:senere )?ændret ved (.*?)(?: · |</li>)", html_):
                        self.assertEqual("; ".join(t for _, t in advarsel), tekst(r))
                        sammenlignet += 1
        self.assertGreaterEqual(sammenlignet, 4)

    def test_hver_aendring_har_sin_kilde(self) -> None:
        html_ = artikel(aendret()[0], f"dok/{LEJELOVEN}")
        linjer = [tekst(r) for r in raekker(re.search(r'(?s)<details class="warning">.*?</details>', html_)[0])]
        titelmatch = [r for r in linjer if "sandsynlig" in r and r.endswith("fundet ved at sammenligne titler")]
        self.assertEqual(len(titelmatch), 2)
        self.assertTrue(all(r.endswith("oplyst af Retsinformation") for r in linjer if r not in titelmatch))
        self.assertIn("Ændret af 3 ændringslove og 3 love", tekst(html_))

    def test_en_titelkant_som_retsinformation_bekraefter_er_ikke_et_gaet(self) -> None:
        sti = f"dok/{LEJELOVEN}"
        advarsel = re.search(r'(?s)<details class="warning">.*?</details>', artikel(aendret()[0], sti))[0]
        for id, gaet in ((NAEVNT_I_FELTET, False), ("lta-2023-1793", True)):
            linje = next(r for r in raekker(advarsel) if viser(r, sti, id))
            self.assertEqual("oplyst af Retsinformation" in tekst(linje), not gaet)
            for raekke in (linje, self.raekke(aendret()[0], sti, "Henvist til af", id)):
                self.assertEqual("sandsynlig" in tekst(raekke), gaet)

    def test_en_aendring_som_kun_det_aendrede_dokument_naevner_er_sandsynlig_indtil_teksten_bekraefter_den(self) -> None:
        advarsel = re.search(r'(?s)<div class="admonition warning">.*?</div>', artikel(aendret()[0], f"dok/{KUN_I_SENERE}"))[0]
        linjer = {id: tekst(next(r for r in raekker(advarsel) if viser(r, f"dok/{KUN_I_SENERE}", id))) for id in (NAEVNT_I_FELTET, "lta-2023-1793")}
        self.assertTrue(linjer[NAEVNT_I_FELTET].endswith("sandsynlig oplyst af Retsinformation på det ændrede dokument"))
        self.assertTrue(linjer["lta-2023-1793"].endswith(", oplyst af Retsinformation"))

    def test_en_forskrift_der_kun_ophaever_dokumentet_staar_ikke_som_en_aendring(self) -> None:
        sti = f"dok/{KUN_I_SENERE}"
        advarsel = re.search(r'(?s)<div class="admonition warning">.*?</div>', artikel(aendret()[0], sti))[0]
        self.assertIn("Ændret af 2 senere ændringslove", tekst(advarsel))
        self.assertFalse([r for r in raekker(advarsel) if viser(r, sti, OPHAEVER)])

    def test_en_ikrafttraedelsesforskrift_der_ogsaa_ophaever_staar_stadig_som_den_der_saetter_i_kraft(self) -> None:
        sti = f"dok/{DOKUMENTER[IKRAFT]['aendrer'][0]}"
        html = artikel(aendret()[0], sti)
        self.assertIn("Sat i kraft ved", tekst(html))
        self.assertIn(IKRAFT, " ".join(maal(html, sti)))

    def test_registerets_begrundelse_staar_foldet_under_raekken_paa_begge_sider(self) -> None:
        egne_ord = [k for k in kanter() if k["metode"] == "bestemmelse" or "domaener" in k]
        vist = 0
        for kant in egne_ord:
            # Id'er bliver til navne og feltnavne til ord, så det længste stykke uden dem søges.
            stykke = uden_mellemrum(max(re.split(r"\(?\b[a-zæøå]+(?:-[a-zæøå0-9]+)+\)?|\b(?:verificeret|sandsynlig)\b", kant["beskrivelse"]), key=len))
            for egen, anden, titel in ((kant["from"], kant["to"], overskrifter(kant)[0]), (kant["to"], kant["from"], overskrifter(kant)[1])):
                if not (sti := sted(bygget(), egen)):
                    continue
                with self.subTest(side=sti, titel=titel, anden=anden):
                    raekke = self.raekke(bygget(), sti, titel, anden)
                    vist += 1
                    self.assertIn("<summary>Begrundelse</summary>", raekke)
                    self.assertIn(stykke, uden_mellemrum(tekst(raekke)))
                    self.assertNotIn(stykke, uden_mellemrum(tekst(uden_foldede(raekke))))
                    self.assertFalse([p["location"] for p in soegeindeks(bygget()) if p["location"].startswith(f"{sti}/") and stykke in uden_mellemrum(p["text"])])
        self.assertGreater(vist, len(egne_ord))

    def test_raekken_viser_hvornaar_sammenhaengen_gaelder_fra_og_kildens_note(self) -> None:
        vist = 0
        for kant in kanter():
            for felt, ventet in (("gyldig_fra", "gældende fra " + "-".join(reversed(kant.get("gyldig_fra", "").split("-")))), ("kilde_note", kant.get("kilde_note"))):
                if not kant.get(felt):
                    continue
                for egen, anden, titel in ((kant["from"], kant["to"], overskrifter(kant)[0]), (kant["to"], kant["from"], overskrifter(kant)[1])):
                    if not (sti := sted(bygget(), egen)):
                        continue
                    with self.subTest(side=sti, titel=titel, anden=anden, felt=felt):
                        vist += 1
                        self.assertIn(uden_mellemrum(ventet), uden_mellemrum(tekst(self.raekke(bygget(), sti, titel, anden))))
        self.assertGreater(vist, 2)

    def test_ministeriets_side_siger_en_gang_hvilke_raekker_der_ingen_kilde_har(self) -> None:
        synlig = tekst(artikel(bygget(), "myndigheder/min-boern-aeldre-og-bolig"))

        self.assertGreater(len(re.findall("sandsynlig (?:maskinelt|overtaget)", synlig)), 2)
        self.assertEqual(synlig.count(f"En række, der kun er {' eller '.join(METODER_UDEN_KILDE)}, har ingen kilde."), 1)
        self.assertNotIn("kilde ikke angivet", synlig)
        self.assertIn(
            "En række, der kun er maskinelt klassificeret, har ingen kilde. En række uden kilde bygger ellers på dokumentets egen side på Retsinformation.",
            tekst(artikel(bygget(), "myndigheder/min-erhverv")),
        )

    def test_ukendt_udsteder_naevnes_en_gang(self) -> None:
        felter = re.findall(r"(?s)<tr>\s*<td[^>]*>(.*?)</td>\s*<td[^>]*>(.*?)</td>", artikel(bygget(), "dok/lta-1938-247"))

        self.assertEqual([tekst(vaerdi) for felt, vaerdi in felter if tekst(felt) == "Udstedt af"], ["Ukendt"])

    def test_et_praefiks_som_flere_ministerier_har_brugt_fastslaar_ikke_udstederen(self) -> None:
        self.assertIn(
            "Udstedt af Ikke fastslået: Social- og Ældreministeriet, Social-, Bolig- og Ældreministeriet eller Social- og Boligministeriet · sandsynlig",
            tekst(artikel(bygget(), "dok/lta-2025-1641")),
        )

    def test_den_faste_saetning_om_direktivet_staar_en_gang_over_raekkerne(self) -> None:
        fast = "Retsinformation fører forskriften blandt dem, der implementerer direktivet."

        def ret(data: Path) -> None:
            ret_register(data, lambda r: next(e for e in r["edges"] if e["type"] == "implementerer_EU").update(beskrivelse=fast))

        resultat, ud = byg_aendret(ret)

        self.assertEqual(resultat.returncode, 0, resultat.stderr)
        indhold = tekst(artikel(ud, "eu/eu-dir-2007-60"))
        self.assertNotIn(fast, indhold)
        self.assertEqual(indhold.count("bygger på, at Retsinformation fører forskriften blandt dem, der gennemfører direktivet."), 1)
        self.assertNotIn("bygger på, at Retsinformation fører forskriften", tekst(artikel(bygget(), "eu/eu-dir-2007-60")))

    def test_den_faste_saetning_om_direktivet_gaelder_kun_nogle_raekker_naar_en_raekke_staar_uden_begrundelse(self) -> None:
        fast = "Retsinformation fører forskriften blandt dem, der implementerer direktivet."

        def ret(data: Path) -> None:
            def aendr(register: dict) -> None:
                kant = next(e for e in register["edges"] if e["type"] == "implementerer_EU")
                register["edges"].append({**kant, "from": "lov-ejerlejlighedsloven", "beskrivelse": ""})
                kant.update(beskrivelse=fast)

            ret_register(data, aendr)

        resultat, ud = byg_aendret(ret)

        self.assertEqual(resultat.returncode, 0, resultat.stderr)
        self.assertIn("Nogle rækker bygger på, at Retsinformation fører forskriften blandt dem, der gennemfører direktivet.", tekst(artikel(ud, "eu/eu-dir-2007-60")))

    def test_ressort_i_oplysningerne_siger_altid_kilden_eller_at_den_mangler(self) -> None:
        proevet = uden_kilde = 0
        for id, dok in DOKUMENTER.items():
            if (felt := ressortfelt(bygget(), f"dok/{id}") if sted(bygget(), id) == f"dok/{id}" else None) and "myndigheder/" in felt:
                with self.subTest(id):
                    proevet += 1
                    self.assertRegex(tekst(felt), r"kilder?: \S|kilde ikke angivet$")
                    uden_kilde += tekst(felt).endswith("kilde ikke angivet") and any(m in tekst(felt) for m in METODER_UDEN_KILDE)
                    if dok["ministerium"]["metode"] == "retsinformation":
                        self.assertIn(f'href="{dok["kilder"][0].removesuffix("/xml")}"', felt)
        self.assertTrue(proevet)
        self.assertTrue(uden_kilde)

    def test_forklaringen_om_markeringer_passer_paa_raekkerne(self) -> None:
        proevet = 0
        for fil in (bygget() / "site").rglob("index.html"):
            sti = fil.parent.relative_to(bygget() / "site").as_posix()
            html_ = artikel(bygget(), sti)
            if "En sammenhæng uden markering er verificeret." not in html_:
                continue
            with self.subTest(sti):
                proevet += 1
                self.assertEqual(html_.count("En sammenhæng uden markering er verificeret."), 1)
                relationer = html_[html_.index("En sammenhæng uden markering") :].split('id="tekst"')[0].split('id="fra-registeret"')[0]
                self.assertNotRegex(re.sub(r'(?s)<details class="diskret">.*?</details>', " ", relationer), r'href="[^"]*om/#verificeret"')
        self.assertTrue(proevet)

    def test_kilde_paa_en_tredje_side_er_et_synligt_link(self) -> None:
        ud, _ = aendret()
        for sti, titel, id, kilde in (
            ("dok/lta-2017-472", "Hjemmel", LEJELOVEN, "https://example.org/tredje-side"),
            (f"dok/{LEJELOVEN}", REGLER, "lta-2017-472", "https://example.org/tredje-side"),
            ("dok/lta-2015-1369", "Gennemfører EU-ret", "eu-dir-2004-42", "https://example.org/note"),
        ):
            raekke = self.raekke(ud, sti, titel, id)
            self.assertRegex(raekke, rf'<a href="{re.escape(kilde)}">example\.org</a>')
        self.assertIn("kilde ikke angivet", tekst(self.raekke(ud, "dok/lta-2017-472", "Hjemmel", "lta-2018-1142")))

    def test_gaeldende_staar_foerst_selv_om_det_er_aeldre(self) -> None:
        ud, _ = aendret()
        sti = "dok/lta-1974-252"
        foerste, anden = raekker(sektion(ud, sti, "Hjemmel")[1])

        self.assertTrue(viser(foerste, sti, "lta-1938-247"))
        self.assertIn("(ikke gældende)", tekst(anden))

    def test_kun_henvisninger_fra_dokumenter_der_ikke_gaelder_udelades_og_taelles(self) -> None:
        ud, _ = aendret()
        udeladt = "1 henvisning fra dokumenter, der ikke er gældende, er ikke vist."
        antal, indhold = sektion(ud, "dok/lta-2023-1558", "Henvist til af")
        self.assertEqual(antal, sektion(bygget(), "dok/lta-2023-1558", "Henvist til af")[0])
        self.assertIn(udeladt, tekst(indhold))
        self.assertNotIn("Lov om erhvervsfremme", tekst(indhold))

        antal, indhold = sektion(ud, "dok/lta-2017-472", "Henvist til af")
        self.assertEqual((antal, tekst(indhold)), (0, udeladt))
        self.assertNotIn("(0)", tekst(artikel(ud, "dok/lta-2017-472")))

    def test_er_nogle_henvisninger_fra_ophaevede_dokumenter_vist_er_de_udeladte_andre(self) -> None:
        antal, indhold = sektion(aendret()[0], "dok/retsinfo-2025-9886", "Henvist til af")

        self.assertEqual(antal, 1)
        self.assertIn("(ikke gældende)", tekst(raekker(indhold)[0]))
        self.assertIn("1 anden henvisning fra dokumenter, der ikke er gældende, er ikke vist.", tekst(indhold))

    def test_en_raekkes_markering_efterfoelges_ikke_af_komma(self) -> None:
        markerede = [
            punkt
            for fil in (bygget() / "site").rglob("index.html")
            for punkt in re.findall(r"(?s)<(?:li|td)>.*?</(?:li|td)>", fil.read_text(encoding="utf-8"))
            if re.search(r'om/#\w+">\w+</a>', punkt)
        ]

        self.assertTrue(markerede)
        self.assertFalse([p for p in markerede if re.search(r'om/#\w+">\w+</a>,', p)])

    def test_relationerne_er_ikke_i_soegeindekset(self) -> None:
        for ud in (bygget(), aendret()[0]):
            for punkt in soegeindeks(ud):
                self.assertNotRegex(punkt["text"], r"fra registeret, |En række uden|er ikke vist")

    def test_store_grupper_foldes_over_10_foran_en_lovtekst_ellers_over_25_og_deles_efter_aar_over_500(self) -> None:
        ud, nye = aendret()
        for antal, lov in [*MED_TEKST_UDEN_EGNE_REGLER.items(), *list(UDEN_EGNE_REGLER.items())[:3]]:
            sti = f"dok/{lov}"
            with self.subTest(antal):
                fundet, indhold = sektion(ud, sti, REGLER)
                self.assertEqual(fundet, antal)
                self.assertEqual({m for r in raekker(indhold) for m in maal(r, sti) if m.startswith("dok/")}, {f"dok/{id}" for id in nye[:antal]})
                self.assertEqual(re.findall(r"<details\b[^>]*>", indhold), [] if antal in (10, 25) else ['<details class="note">'])
                self.assertEqual("Teksten er ikke hentet." in artikel(ud, sti), antal in (25, 26))
                self.assertEqual([f.name for f in (ud / "site" / sti).iterdir()], ["index.html"])

        sti = f"dok/{UDEN_EGNE_REGLER[501]}"
        fundet, indhold = sektion(ud, sti, REGLER)
        self.assertEqual(fundet, 501)
        aarssider = maal(indhold, sti)
        self.assertEqual(sorted(aarssider), [f"{sti}/regler-udstedt-med-hjemmel-i-denne/{aar}" for aar in range(2000, 2010)])
        fordelt = Counter()
        lov = DOKUMENTER[UDEN_EGNE_REGLER[501]]
        for aarsside in aarssider:
            html_ = artikel(ud, aarsside)
            self.assertIn(f"Gældende pr. {'-'.join(reversed(lov['status']['pr'].split('-')))}", tekst(html_))
            self.assertIn(f'href="{lov["kilder"][0].removesuffix("/xml")}">Læs på Retsinformation', html_)
            self.assertIn(sti, maal(html_, aarsside))
            self.assertIn("En sammenhæng uden markering er verificeret. En række uden kilde bygger på", tekst(html_))
            for raekke in raekker(html_):
                fordelt.update(m for m in maal(raekke, aarsside) if m.startswith("dok/"))
                self.assertIn(f"af {aarsside[-4:]}", tekst(raekke))
        self.assertEqual(fordelt, Counter(f"dok/{id}" for id in nye))
        self.assertFalse([p["location"] for p in soegeindeks(ud) if p["location"].rstrip("/") in aarssider])

        kontrol = subprocess.run(
            [sys.executable, str(WEB / "tests/kontrol.py"), str(ud / "site"), str(ud.parent / "data")], check=False, capture_output=True, text=True, timeout=300
        )
        self.assertEqual(kontrol.returncode, 0, kontrol.stderr)


if __name__ == "__main__":
    unittest.main()
