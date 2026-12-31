from __future__ import annotations

import os
import re
import unittest
from collections import Counter
from pathlib import Path

import yaml
from byg import (
    FIXTURE,
    artikel,
    byg,
    byg_aendret,
    bygget,
    del_ved_lovteksten,
    dokumenter,
    element,
    ny_mappe,
    ret_dokument,
    ret_register,
    side,
    soegeindeks,
    tekst,
)

KATALOG = "dk-regulering/katalog"
CAVEAT = "Oplysninger om senere ændringer er ikke fuldstændige."
LEJELOVEN = "lta-2022-341"


def dansk_dato(iso: str) -> str:
    return "-".join(reversed(iso.split("-")))


def filer(rod: Path) -> dict[str, bytes]:
    return {str(f.relative_to(rod)): f.read_bytes() for f in rod.rglob("*") if f.is_file()}


class BygTest(unittest.TestCase):
    def setUp(self) -> None:
        self.dokumenter = dokumenter()
        self.register = yaml.safe_load((FIXTURE / "dk-regulering/registry.yaml").read_text(encoding="utf-8"))
        self.navne = {n["id"]: n["navn"] for n in self.register["nodes"]}

    def dokumentsider(self) -> list[str]:
        return sorted(f.name for f in (bygget() / "site/dok").iterdir())

    def test_lov_i_kraft_viser_oplysninger_med_kilde(self) -> None:
        lov = self.dokumenter[LEJELOVEN]
        ministerium = self.navne[lov["ministerium"]["vaerdi"]]
        html = artikel(bygget(), f"dok/{LEJELOVEN}")
        synlig = tekst(html)

        self.assertEqual(element(html, "h1"), lov["navn"])
        self.assertIn(lov["identifikatorer"]["lovtidende"], synlig)
        self.assertIn(dansk_dato(lov["datoer"]["udstedt"]), synlig)
        self.assertIn(f"Gældende pr. {dansk_dato(lov['status']['pr'])}", synlig)
        self.assertRegex(html, rf'{ministerium}</a> · <a href="[^"]*om/#{lov["ministerium"]["sikkerhed"]}">')
        self.assertIn(f'href="{lov["kilder"][0].removesuffix("/xml")}"', html)

    def test_underskriftssted_og_administrerende_myndighed_har_hver_sin_raekke(self) -> None:
        udsteder = {**self.dokumenter[LEJELOVEN]["udstedt_af"], "vaerdi": "Pærestyrelsen", "metode": "underskriftssted"}
        resultat, ud = byg_aendret(lambda data: ret_dokument(data, LEJELOVEN, udstedt_af=udsteder, administrerende_myndighed="Kvædestyrelsen"))

        self.assertEqual(resultat.returncode, 0, resultat.stderr)
        synlig = tekst(artikel(ud, f"dok/{LEJELOVEN}"))
        self.assertRegex(synlig, r"Udstedt af Pærestyrelsen · \S.*?underskriftsstedet i dokumentets tekst Administrerende myndighed Kvædestyrelsen Emne")

    def test_hver_side_har_eget_dokument_kilde_og_forbehold(self) -> None:
        for id in self.dokumentsider():
            with self.subTest(id):
                html = artikel(bygget(), f"dok/{id}")
                self.assertEqual(self.dokumenter[id]["status"]["vaerdi"], "gældende")
                self.assertIn(f'href="{self.dokumenter[id]["kilder"][0].removesuffix("/xml")}"', html)
                self.assertNotRegex(html, r'retsinformation\.dk[^"]*/xml"')
                self.assertIn(CAVEAT, tekst(html))

    def test_alle_gaeldende_i_lovtidende_har_en_side_og_ingen_ophaevede(self) -> None:
        lovtidende = {i for i in self.dokumenter if i.startswith(("lta-", "ltb-", "ltc-"))}
        gaeldende = {i for i in lovtidende if self.dokumenter[i]["status"]["vaerdi"] == "gældende"}

        self.assertTrue(lovtidende - gaeldende)
        self.assertLessEqual(gaeldende, set(self.dokumentsider()))
        self.assertFalse((lovtidende - gaeldende) & set(self.dokumentsider()))

    def test_forarbejder_og_praksis_faar_ikke_en_dokumentside(self) -> None:
        self.assertFalse([i for i in self.dokumentsider() if i.startswith(("ft-", "fob-"))])
        domme = [i for i, d in self.dokumenter.items() if d["type"] == "dom"]
        self.assertTrue(domme)
        self.assertFalse(set(domme) & set(self.dokumentsider()))

    def test_soegeindekset_har_netop_et_punkt_pr_dokument(self) -> None:
        steder = Counter(p["location"] for p in soegeindeks(bygget()) if p["location"].startswith("dok/"))

        self.assertEqual(steder, Counter(f"dok/{id}/" for id in self.dokumentsider()))

    def test_kaldenavn_staar_foerst_i_soegetitlen_men_ikke_i_overskriften(self) -> None:
        punkt = next(p for p in soegeindeks(bygget()) if p["location"] == f"dok/{LEJELOVEN}/")

        self.assertEqual(punkt["title"], "Lejeloven – Lov om leje")
        self.assertIn(self.dokumenter[LEJELOVEN]["identifikatorer"]["lovtidende"], punkt["text"])
        self.assertIn("Kaldes også Lejeloven", tekst(artikel(bygget(), f"dok/{LEJELOVEN}")))

    def test_aendringsregler_har_deres_eget_maerke(self) -> None:
        for punkt in soegeindeks(bygget()):
            if punkt["location"].startswith("dok/lta-"):
                rolle = self.dokumenter[punkt["location"].split("/")[1]]["dokumentrolle"]
                with self.subTest(punkt["location"]):
                    self.assertEqual(punkt["tags"], ["Regler" if rolle == "hoved" else "Ændringsregler"])

    def test_senere_aendringer_naevnes_efter_type(self) -> None:
        for maal, dok in self.dokumenter.items():
            aendret_af = [d for d in self.dokumenter.values() if maal in (d.get("aendrer") or []) and d["status"]["vaerdi"] == "gældende"]
            if dok["status"]["vaerdi"] != "gældende" or not aendret_af:
                continue
            with self.subTest(maal):
                html = artikel(bygget(), f"dok/{maal}")
                advarsel = re.search(r'(?s)<(div|details) class="(?:admonition )?warning">(?=\s*<[^>]*>Ændret af).*?</\1>', html)[0]
                for d in aendret_af:
                    ikraft = d["type"].startswith("ikrafttrædelse")
                    self.assertIn(f'href="../{d["id"]}/"', html)
                    self.assertEqual(f'href="../{d["id"]}/"' in advarsel, not ikraft)
                    self.assertEqual("Sat i kraft ved" in tekst(html), any(x["type"].startswith("ikrafttrædelse") for x in aendret_af))
                love = sum(d["type"] == "ændringslov" for d in aendret_af)
                bekendtgoerelser = sum(d["type"] == "ændringsbekendtgørelse" for d in aendret_af)
                forventet = (
                    f"{love} senere ændrings{'lov' if love == 1 else 'love'}"
                    if love
                    else f"{bekendtgoerelser} senere ændringsbekendtgørelse{'' if bekendtgoerelser == 1 else 'r'}"
                )
                self.assertRegex(tekst(advarsel), rf"Ændret af {forventet}\b")

    def test_et_dokument_med_en_kommende_ophaevelse_siger_hvornaar_og_ved_hvad(self) -> None:
        ophaevet, aendring, ophaever = "lta-2015-1794", "lta-2016-1246", "lta-2026-1449"
        ventet = {
            ophaevet: ("Ophæves 01-01-2027", "Dokumentet gælder til og med 31-12-2026. Fra 01-01-2027 er det ophævet ved", {ophaever}),
            aendring: (
                "Gælder sandsynligvis kun til og med 31-12-2026",
                "Den regel bliver ophævet 01-01-2027 ved",
                {ophaevet, ophaever},
            ),
        }
        for id, (titel, saetning, links) in ventet.items():
            with self.subTest(id):
                html = artikel(bygget(), f"dok/{id}")
                boks = re.search(r'(?s)<div class="admonition warning">.*?</div>', html)[0]
                self.assertIn("Gældende pr. 25-12-2026", tekst(html))
                self.assertTrue(tekst(boks).startswith(titel), tekst(boks))
                self.assertIn(saetning, tekst(boks))
                self.assertIn("Retsinformation viser allerede dokumentet som historisk, selv om det gælder indtil da.", tekst(boks))
                self.assertEqual(set(re.findall(r'href="\.\./(lta-[\d-]+)/"', boks)), links)
                self.assertEqual("om/#sandsynlig" in boks, id == aendring)
        self.assertIn(f'href="../{ophaevet}/"', artikel(bygget(), f"dok/{ophaever}"))
        self.assertNotIn("Ophæves ", tekst(artikel(bygget(), f"dok/{ophaever}")))
        self.assertIn("Lige nu er det 2 dokumenter.", tekst(artikel(bygget(), "om")))

    def test_ingen_raa_vaerdier_paa_siderne(self) -> None:
        raa = re.compile(r"haiku|opus|praefiks|retsinformation-eksport|\bmin-[a-z]|\\n|\(\s*\*|&quot;|&amp;|None|\{ ", re.IGNORECASE)
        for id in self.dokumentsider():
            with self.subTest(id):
                self.assertIsNone(raa.search(tekst(del_ved_lovteksten(artikel(bygget(), f"dok/{id}"))[0])))

    def test_huller_om_loven_vises_med_kilder_og_navne_i_stedet_for_id(self) -> None:
        node = next(n for n in self.register["nodes"] if n.get("katalog_id") == LEJELOVEN and n["status"] == "aktiv")
        huller = [h for h in self.register["huller"] if node["id"] in h.get("noder", [])]
        self.assertTrue(huller)
        html = artikel(bygget(), f"dok/{LEJELOVEN}")
        for hul in huller:
            self.assertIn(hul["emne"], tekst(html))
            for kilde in hul["kilder"]:
                self.assertIn(f'href="{kilde.removesuffix("/xml")}"', html)
            for id in (n for n in hul["noder"] if n in hul["beskrivelse"] and n != node["id"]):
                self.assertIn(self.navne[id], tekst(html))
                self.assertNotIn(id, tekst(html))

    def test_to_koersler_giver_samme_sider(self) -> None:
        ud = ny_mappe()
        self.assertEqual(byg(FIXTURE, ud).returncode, 0)

        for mappe in ("docs", "tekst"):
            with self.subTest(mappe):
                self.assertTrue(filer(ud / mappe))
                self.assertEqual(filer(ud / mappe), filer(bygget() / mappe))

    def test_cachen_gemmes_men_ikke_naar_laasefilen_er_nyere(self) -> None:
        ud = ny_mappe()
        self.assertEqual(byg(FIXTURE, ud).returncode, 0)
        maerke = ud / ".cache/maerke"
        maerke.touch()

        self.assertEqual(byg(FIXTURE, ud).returncode, 0)
        self.assertTrue(maerke.exists())

        os.utime(ud / ".cache", (0, 0))
        self.assertEqual(byg(FIXTURE, ud).returncode, 0)
        self.assertFalse(maerke.exists())
        self.assertTrue((ud / "site/index.html").exists())

    def test_aendret_titel_slaar_igennem_og_vises_ren(self) -> None:
        raa = r"Lov om <B>&QUOT;prøve&QUOT;</B>\nog [mere]_her_ | {med} `tegn` * & 1 < 2 # (*1) (* 2)"
        ren = 'Lov om "prøve" og [mere] her | {med} `tegn` * & 1 < 2 #'
        id = "lta-2013-1604"
        resultat, ud = byg_aendret(lambda data: ret_dokument(data, id, navn=raa))

        self.assertEqual(resultat.returncode, 0, resultat.stderr)
        html = side(ud, f"dok/{id}")
        self.assertEqual(element(html, "h1"), ren)
        self.assertTrue(element(html, "title").startswith(f"{ren} - "), element(html, "title"))
        punkt = next(p for p in soegeindeks(ud) if p["location"] == f"dok/{id}/")
        self.assertEqual(punkt["title"], ren)

    def test_ophaevet_lov_mister_sin_side(self) -> None:
        id = "lta-2003-89"
        status = {**self.dokumenter[id]["status"], "vaerdi": "historisk"}
        self.assertIn(id, self.dokumentsider())

        resultat, ud = byg_aendret(lambda data: ret_dokument(data, id, status=status))

        self.assertEqual(resultat.returncode, 0, resultat.stderr)
        self.assertFalse((ud / "site/dok" / id).exists())
        self.assertNotIn(f"dok/{id}/", {p["location"] for p in soegeindeks(ud)})

    def test_ophaevet_lov_i_registeret_smitter_ikke_af_paa_afloeseren(self) -> None:
        def ret(register: dict) -> None:
            gammel = next(n for n in register["nodes"] if n["status"] == "ophævet" and n.get("katalog_id") == LEJELOVEN)
            kant = next(k for k in register["edges"] if k["type"] == "ressortansvar" and k["from"] == self.dokumenter[LEJELOVEN]["ministerium"]["vaerdi"])
            register["edges"].insert(0, {**kant, "to": gammel["id"], "sikkerhed": "ukendt"})

        resultat, ud = byg_aendret(lambda data: ret_register(data, ret))

        self.assertEqual(resultat.returncode, 0, resultat.stderr)
        self.assertEqual(artikel(ud, f"dok/{LEJELOVEN}"), artikel(bygget(), f"dok/{LEJELOVEN}"))

    def test_dokument_uden_dato_og_ressort_kan_bygges(self) -> None:
        id = "ltc-1936-10"
        self.assertNotIn("ministerium", self.dokumenter[id])
        resultat, ud = byg_aendret(lambda data: ret_dokument(data, id, datoer={"udstedt": "1753-01-01"}))

        self.assertEqual(resultat.returncode, 0, resultat.stderr)
        synlig = tekst(artikel(ud, f"dok/{id}"))
        self.assertIn("Uden dato", synlig)
        self.assertNotIn("1753", synlig)

    def test_fejl_i_data_stopper_bygget_og_navngiver_aarsagen(self) -> None:
        pointer = "version https://git-lfs.github.com/spec/v1\noid sha256:0\nsize 1\n"
        lov = self.dokumenter[LEJELOVEN]
        udsteder = {**lov["udstedt_af"], "metode": "gætteri"}
        dom = next(i for i, d in self.dokumenter.items() if d["type"] == "dom")
        tilfaelde = {
            "LFS-pointer": (lambda d: (d / KATALOG / "tekst.jsonl").write_text(pointer), "tekst.jsonl"),
            "manglende fil": (lambda d: (d / KATALOG / "kanter.jsonl").unlink(), "kanter.jsonl"),
            "tom fil": (lambda d: (d / "dashboard/omraader.json").write_text(""), "omraader.json"),
            "manglende tekst": (lambda d: next(d.glob("intermediate/corpus/xml/lta/2022-341.*")).unlink(), "2022-341.xml"),
            "ugyldigt register": (lambda d: ret_register(d, lambda r: r["nodes"][0].update(status="sovende")), "sovende"),
            "ukendt domæne": (lambda d: ret_register(d, lambda r: r["nodes"][0].update(domaener=["trolddom"])), "trolddom"),
            "ukendt type": (lambda d: ret_dokument(d, dom, type="orakelsvar"), "orakelsvar"),
            "ukendt etiket": (lambda d: ret_dokument(d, LEJELOVEN, udstedt_af=udsteder), "gætteri"),
            "ukendt emne": (lambda d: ret_dokument(d, LEJELOVEN, retsomraade="magi"), "magi"),
        }
        for navn, (aendring, aarsag) in tilfaelde.items():
            with self.subTest(navn):
                resultat, ud = byg_aendret(aendring)
                self.assertNotEqual(resultat.returncode, 0)
                self.assertIn(aarsag, resultat.stderr)
                self.assertNotIn("Traceback", resultat.stderr)
                self.assertFalse((ud / "site").exists())

    def test_mappe_uden_maerkefil_slettes_ikke(self) -> None:
        ud = ny_mappe()
        (ud / "docs").mkdir()
        fremmed = ud / "docs/index.md"
        fremmed.write_text("fremmed")

        resultat = byg(FIXTURE, ud)

        self.assertNotEqual(resultat.returncode, 0)
        self.assertIn(str(ud), resultat.stderr)
        self.assertEqual(fremmed.read_text(), "fremmed")
        self.assertEqual(list(ud.iterdir()), [ud / "docs"])


if __name__ == "__main__":
    unittest.main()
