from __future__ import annotations

import html
import re
import unittest
from urllib.parse import urljoin, urlsplit

import yaml
from byg import (
    FIXTURE,
    artikel,
    byg_aendret,
    bygget,
    dokumenter,
    laes_linjer,
    ret_register,
    soeg,
    tekst,
    tilfoej_dokumenter,
)

LAGSIDER = ("regler", "vejledning", "praksis", "forarbejder")
MARKERINGER = ("verificeret", "sandsynlig", "ukendt")


def register() -> dict:
    return yaml.safe_load((FIXTURE / "dk-regulering/registry.yaml").read_text(encoding="utf-8"))


def dato(iso: object) -> str:
    return "-".join(reversed(str(iso).split("-")))


def links(html_: str) -> set[str]:
    return {html.unescape(h) for h in re.findall(r'<a [^>]*?href="([^"]*)"', html_)}


def adresse(url: str) -> str:
    return url.removesuffix("/xml") if "retsinformation.dk" in url else url


def uden_links(html_: str) -> str:
    return tekst(re.sub(r"(?s)<a\b.*?</a>", " ", html_))


def afsnit(artikel_: str) -> dict[str, str]:
    """Hver h3 med det, der står under den, indtil næste overskrift."""
    dele = re.split(r"(?=<h[23]\b)", artikel_)
    return {re.search(r"(?s)<h3\b[^>]*>(.*?)</h3>", d)[1]: d for d in dele if d.startswith("<h3")}


def korttal(forside: str, mappe: str) -> int:
    fund = re.search(rf'(?s)href="{mappe}/">[^<]*</a>(?:</strong></p>\s*<hr\s*/?>\s*<p>|: )([\d.]+)', forside)
    return int(fund[1].replace(".", ""))


class OmTest(unittest.TestCase):
    def setUp(self) -> None:
        self.ud = bygget()
        self.register = register()
        self.gaeldende = {id: d for id, d in dokumenter().items() if d["status"]["vaerdi"] == "gældende"}
        self.navne = {n["id"]: n["navn"] for n in self.register["nodes"]}
        self.dokument_for = {n["id"]: n["katalog_id"] for n in self.register["nodes"] if n.get("katalog_id")}

    def sider(self, mappe: str) -> set[str]:
        return {f.parent.name for f in (self.ud / "site" / mappe).glob("*/index.html")}

    def test_forsiden_siger_hvad_der_er_hvad_der_mangler_og_at_den_er_uofficiel(self) -> None:
        forside = artikel(self.ud, "")
        synlig = tekst(forside)

        self.assertIn("ikke en officiel kilde. Retsinformation er den autoritative kilde", synlig)
        datoer = sorted(d["status"]["pr"] for d in self.gaeldende.values())
        periode = f"opgjort mellem {dato(datoer[0])} og {dato(datoer[-1])}"
        self.assertNotEqual(datoer[0], datoer[-1])
        self.assertIn(periode, synlig)
        self.assertIn(periode, tekst(artikel(self.ud, "om")))
        self.assertIn("Lovteksten kan ikke søges", synlig)
        self.assertIn("Dokumenter, der har samme markering, men først ophæves senere, er med", synlig)
        self.assertIn("Registerets noter, begrundelser og oplysninger om myndigheder og kilder kan heller ikke søges", synlig)
        med_side = self.sider("dok")
        med_tekst = [t for t in laes_linjer(FIXTURE / "dk-regulering/katalog/tekst.jsonl") if t["n_tegn"] and t["id"] in med_side]
        self.assertIn(f"Vi har teksten til {len(med_tekst)} af {len(med_side)} dokumenter", synlig)
        for side_ in (synlig, tekst(artikel(self.ud, "om"))):
            self.assertIn("Resten er enten ikke hentet, eller også har Retsinformations XML ingen tekst.", side_)
        self.assertLessEqual({"om/", "om/huller/", "om/regeringen/", *(f"{m}/" for m in LAGSIDER)}, links(forside))

        self.assertEqual(sum(korttal(forside, m) for m in LAGSIDER), len(self.gaeldende))
        for mappe in ("myndigheder", "eu", "kilder"):
            self.assertEqual(korttal(forside, mappe), len(self.sider(mappe)), mappe)
        self.assertEqual(korttal(forside, "emner"), len(self.sider("emner") - {"uden-emne"}))

    def test_forsidens_soegeeksempler_finder_dokumentet(self) -> None:
        synlig = tekst(artikel(self.ud, ""))
        kortnavn, nummer, titel = (re.search(rf"{felt}: skriv »(.*?)«", synlig)[1] for felt in ("Kortnavn", "Nummer", "Kun regler"))
        traef = [p["location"] for p in soeg(self.ud, kortnavn)[0]]

        self.assertTrue(traef[0].startswith("dok/"), traef[0])
        self.assertIn(traef[0], [p["location"] for p in soeg(self.ud, nummer)[0]][:10])
        self.assertIn(traef[0], [p["location"] for p in soeg(self.ud, titel, "Regler")[0]][:10])

    def test_et_nyt_dokument_aendrer_tallet_paa_forsiden(self) -> None:
        resultat, ud = byg_aendret(lambda data: tilfoej_dokumenter(data, "lta-2022-341", 2))
        self.assertEqual(resultat.returncode, 0, resultat.stderr)

        self.assertEqual(korttal(artikel(ud, ""), "regler"), korttal(artikel(self.ud, ""), "regler") + 2)

    def test_hvert_hul_og_hver_konflikt_staar_med_alle_kilder(self) -> None:
        sektioner = afsnit(artikel(self.ud, "om/huller"))
        efter_titel = {tekst(h): d for h, d in sektioner.items()}
        alle = dokumenter()

        self.assertEqual(len(sektioner), len(self.register["huller"]) + len(self.register["uafklarede_konflikter"]))
        for hul in self.register["huller"]:
            with self.subTest(hul["emne"]):
                sektion = efter_titel[hul["emne"]]
                self.assertRegex(sektion, r'<h3 id="hul-')
                self.assertLessEqual({adresse(u) for u in hul["kilder"]}, links(sektion))
                for node in hul["noder"]:
                    navne = (self.navne[node], alle[dok]["navn"] if (dok := self.dokument_for.get(node)) else self.navne[node])
                    self.assertTrue(any(navn in tekst(sektion) for navn in navne), node)
        for konflikt in self.register["uafklarede_konflikter"]:
            # Id'er, feltnavne og markeringer bliver skrevet om, så det længste stykke uden dem søges.
            stykke = max(re.split(r"\(?[a-z0-9]+(?:-[a-z0-9]+)+\)?|\(\w+\)|\w+_\w+=?", konflikt), key=len).strip()
            self.assertTrue(any(stykke in tekst(d) for d in sektioner.values()), stykke)

    def test_soegning_paa_et_ord_i_et_hul_aabner_hullet(self) -> None:
        sektioner = afsnit(artikel(self.ud, "om/huller"))
        for ord_ in ("lovversion", "rådgivnings"):
            with self.subTest(ord_):
                [hul] = [d for d in sektioner.values() if ord_ in tekst(d)]
                anker = re.search(r'<h3 id="([^"]+)"', hul)[1]
                self.assertEqual(soeg(self.ud, ord_)[0][0]["location"], f"om/huller/#{anker}")

    def test_regeringen_og_alle_ressortaendringer_staar_med_kilder(self) -> None:
        side_ = artikel(self.ud, "om/regeringen")
        synlig, regering = tekst(side_), self.register["regering"]
        datoer = {tekst(titel): html_ for titel, html_ in afsnit(side_).items() if re.match(r"\d\d-", titel)}

        for parti in regering["partier"]:
            self.assertIn(parti, synlig)
        self.assertLessEqual({adresse(u) for u in regering["kilder"]}, links(side_))
        self.assertNotIn("<table", side_)
        poster = {(dag, post) for dag, html_ in datoer.items() for post in re.split(r'(?=<p class="omraade">)', html_)[1:]}
        self.assertEqual(set(datoer), {dato(a["dato"]) for a in self.register["ressortomlaegninger"]})
        self.assertEqual(len(poster), len(self.register["ressortomlaegninger"]))
        for aendring in self.register["ressortomlaegninger"]:
            [raekke] = [p for dag, p in poster if dag == dato(aendring["dato"]) and f"Område: {aendring['omraade']}" in tekst(p)]
            self.assertRegex(tekst(raekke), r"Fra: .+ → Til: .+ Retsakt: .+ · kilder?: ")
            self.assertIn(aendring["retsakt"], tekst(raekke))
            self.assertLessEqual({adresse(u) for u in aendring["kilder"]}, links(raekke))
            self.assertIn(f"../#{aendring['sikkerhed']}", links(raekke))
            for felt in ("fra", "til"):
                for id in re.findall(r"min-[a-z-]+", aendring[felt]):
                    if id in self.navne:
                        self.assertIn(self.navne[id], tekst(raekke))
                        self.assertIn(f"../../myndigheder/{id}/", links(raekke))

    def test_om_forklarer_markeringerne_og_de_ophoerte_retskilder(self) -> None:
        om = artikel(self.ud, "om")
        for markering in MARKERINGER:
            self.assertIn(f'<h3 id="{markering}"', om)
        alle = dokumenter()
        udgaaede = [n for n in self.register["nodes"] if n.get("katalog_id") and alle[n["katalog_id"]]["status"]["vaerdi"] != "gældende"]
        self.assertTrue(any(n["status"] == "aktiv" for n in udgaaede))
        punkter = [tekst(p) for p in re.findall(r"(?s)<li>.*?</li>", om)]

        for node in udgaaede:
            with self.subTest(node["id"]):
                [punkt] = [p for p in punkter if p.startswith(node["navn"])]
                self.assertEqual(punkt.count(node["navn"]), 1)
                self.assertEqual("selv om dokumentet ikke gælder" in punkt, node["status"] == "aktiv")

    def test_hver_markering_linker_til_sin_forklaring(self) -> None:
        fundet = 0
        for fil in (self.ud / "site").rglob("index.html"):
            side_ = f"https://site/{fil.parent.relative_to(self.ud / 'site').as_posix()}/"
            for href, markering in re.findall(rf'<a [^>]*?href="([^"]*)"[^>]*>({"|".join(MARKERINGER)})</a>', fil.read_text(encoding="utf-8")):
                maal = urlsplit(urljoin(side_, href))
                self.assertEqual((maal.path, maal.fragment), ("/om/", markering), side_)
                fundet += 1
        self.assertTrue(fundet)
        for sti in ("om/huller", "om/regeringen"):
            with self.subTest(sti):
                self.assertNotRegex(uden_links(artikel(self.ud, sti)), rf"\([^()]*\b({'|'.join(MARKERINGER[:2])})\b")

    def test_registerets_noter_vises_uden_datakoder_og_med_markeringer_som_links(self) -> None:
        note = (
            "Sat ud fra henviser_til (lex.dk, sandsynlig), (verificeret af styrelsen) og (ukendt). "
            "Se org-evida. "
            "Kun domstolsproevelse mangler; siden viderestiller til registry.danak.dk."
        )
        resultat, ud = byg_aendret(lambda data: ret_register(data, lambda r: r["huller"][0].update(beskrivelse=note)))
        self.assertEqual(resultat.returncode, 0, resultat.stderr)
        [sektion] = [d for d in afsnit(artikel(ud, "om/huller")).values() if "Sat ud fra" in tekst(d)]

        self.assertIn("»henviser til« (lex.dk", tekst(sektion))
        self.assertIn("Se Evida.", tekst(sektion))
        self.assertIn("Kun domstolsprøvelse mangler; siden viderestiller til registry.danak.dk.", tekst(sektion))
        self.assertLessEqual({f"../#{m}" for m in MARKERINGER}, links(sektion))

    def test_et_navn_foran_sit_eget_id_staar_en_gang_med_link(self) -> None:
        note = "Lå hos Social- og Boligstyrelsen (sty-social-og-boligstyrelsen). Sagen gik til boligretten (dom-boligretten, sandsynlig)."
        resultat, ud = byg_aendret(lambda data: ret_register(data, lambda r: r["huller"][0].update(beskrivelse=note)))
        self.assertEqual(resultat.returncode, 0, resultat.stderr)
        [afsnit_] = [p for p in re.findall(r"(?s)<p>.*?</p>", artikel(ud, "om/huller")) if "Lå hos" in p]

        self.assertEqual(tekst(re.sub(r"</?a\b[^>]*>", "", afsnit_)), f"Lå hos {self.navne['sty-social-og-boligstyrelsen']}. Sagen gik til {self.navne['dom-boligretten']} (sandsynlig).")
        self.assertLessEqual({f"../../myndigheder/{id}/" for id in ("sty-social-og-boligstyrelsen", "dom-boligretten")}, links(afsnit_))

    def test_kilder_hos_samme_vaert_har_navne_en_laeser_forstaar(self) -> None:
        ri, brs, lg = "https://www.retsinformation.dk", "https://www.brs.dk", "https://www.lovguiden.dk/loven"
        navne = {
            f"{ri}/eli/lta/2023/1093/dan/pdf": "Retsinformation (Lovtidende A 2023 nr. 1093, PDF)",
            f"{ri}/eli/mt/1988/85": "Retsinformation (Ministerialtidende 1988 nr. 85)",
            f"{ri}/eli/retsinfo/2018/9632": "Retsinformation (nr. 9632 af 2018)",
            f"{ri}/eli/ft/202412L00116": "Retsinformation (lovforslag L 116 som fremsat, 1. samling 2024-2025)",
            f"{ri}/eli/ft/20252XX00039": "Retsinformation (Folketingstidende, 2. samling 2025-2026)",
            f"{ri}/eli/fob/2009/0901": "Retsinformation (Folketingets Ombudsmand 2009 9-1)",
            f"{ri}/eli/fob/2011/1301/dan/pdf": "Retsinformation (Folketingets Ombudsmand 2011 13-1, PDF)",
            f"{ri}/eli/fob/2011/12011": "Retsinformation (Folketingets Ombudsmand 2011, dokument 12011)",
            f"{ri}/eli/fob/2014/0033": "Retsinformation (Folketingets Ombudsmand 2014 nr. 33)",
            f"{ri}/eli/fob/2026/9066": "Retsinformation (Folketingets Ombudsmand 2026, dokument 9066)",
            f"{ri}/api/pdf/218512": "Retsinformation, link 1",
            f"{ri}/api/pdf/228015": "Retsinformation, link 2",
            f"{brs}/link/f209cd2eb9e0492eb03de08c75cdf637.aspx": "brs.dk, link 1",
            f"{brs}/afgoerelse/537bfdc7-1a9c-4be1-ad5e-707c2ff35617": "brs.dk, link 2",
            f"{brs}/globalassets/default-7a06d3f81d.html": "brs.dk, link 3",
            f"{brs}/om-os": "brs.dk (om os)",
            f"{brs}/en": "brs.dk, link 4",
            f"{brs}/standard/M379300/ds-418-2026": "brs.dk (ds 418 2026)",
            f"{brs}/standard/M251829/ds-418-2011": "brs.dk (ds 418 2011)",
            f"{brs}/en-13501-1-2018": "brs.dk (en 13501 1 2018)",
            f"{brs}/mrf/MRF_2024.144.pdf": "brs.dk (MRF 2024.144)",
            f"{brs}/FOB2011.pdf": "brs.dk (FOB2011)",
            f"{brs}/26ab312/": "brs.dk (26ab312)",
            f"{lg}/naturbeskyttelsesloven/43": "lovguiden.dk (naturbeskyttelsesloven 43)",
            f"{lg}/naturbeskyttelsesloven/35-38": "lovguiden.dk (naturbeskyttelsesloven 35 38)",
            f"{lg}/almenboligloven/58c": "lovguiden.dk (almenboligloven 58c)",
            f"{brs}/media/documents/18-07647.pdf": "brs.dk (18 07647)",
            f"{brs}/eli/dir/2008/56/2024-11-26": "brs.dk (2024 11 26)",
            f"{brs}/udtalelser/2025/2025-2": "brs.dk (2025 2)",
            f"{brs}/rapporter/2010": "brs.dk (rapporter 2010)",
            f"{brs}/boede-til-festjyden-for-overtraedelse-af-fyrvaerkeriloven": "brs.dk (boede til festjyden for overtraedelse af…)",
            f"{brs}/Liste-over-parallelsamfund-pr.-1.-december-2025-og-senere": "brs.dk (Liste over parallelsamfund pr. 1…)",
        }
        resultat, ud = byg_aendret(lambda data: ret_register(data, lambda r: r["huller"][0].update(kilder=list(navne))))
        self.assertEqual(resultat.returncode, 0, resultat.stderr)
        sektion = {tekst(h): d for h, d in afsnit(artikel(ud, "om/huller")).items()}[self.register["huller"][0]["emne"]]

        self.assertEqual(dict(re.findall(r'<a href="(https:[^"]*)">([^<]*)</a>', sektion.partition("Kilder: ")[2])), navne)

    def test_en_arbejdsnote_i_registerets_tekst_stopper_bygget(self) -> None:
        resultat, ud = byg_aendret(lambda data: ret_register(data, lambda r: r["huller"][0].update(beskrivelse="Set i JGA-205. | Se raw/populate/x.json.")))

        self.assertNotEqual(resultat.returncode, 0)
        self.assertIn(self.register["huller"][0]["emne"], resultat.stderr)
        self.assertIn("arbejdsnote", resultat.stderr)
        self.assertFalse((ud / "site").exists())

    def test_ingen_id_er_eller_datakoder_er_synlige(self) -> None:
        koder = [*self.navne, "ingen-api", "kun-pdf", "ikke-fundet"]
        forbudt = re.compile(rf"(?<![\w/.-])(?:{'|'.join(map(re.escape, koder))}|min-[a-z-]+|[a-z]+_[a-z]+)(?![\w/]|-\w)")
        for sti in ("", "om", "om/huller", "om/regeringen"):
            with self.subTest(sti):
                self.assertIsNone(forbudt.search(tekst(artikel(self.ud, sti))))


if __name__ == "__main__":
    unittest.main()
