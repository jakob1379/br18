from __future__ import annotations

import re
import shutil
import subprocess
import sys
import unittest
from collections import Counter
from collections.abc import Callable
from pathlib import Path

from byg import (
    FIXTURE,
    WEB,
    artikel,
    byg_aendret,
    bygget,
    dokumenter,
    ny_mappe,
    side,
    soegeindeks,
    tekst,
    tilfoej_dokumenter,
)

LEJELOVEN = "lta-2022-341"


def kontrol(ud: Path, data: Path = FIXTURE) -> subprocess.CompletedProcess[str]:
    return subprocess.run([sys.executable, str(WEB / "tests/kontrol.py"), str(ud / "site"), str(data)], check=False, capture_output=True, text=True, timeout=300)


def links(ud: Path, sti: str) -> set[str]:
    return set(re.findall(r'href="([^"]*)"', artikel(ud, sti)))


class ListerTest(unittest.TestCase):
    def setUp(self) -> None:
        self.gaeldende = {id: d for id, d in dokumenter().items() if d["status"]["vaerdi"] == "gældende"}
        self.praksis_og_forarbejder = {
            id: p["location"] for p in soegeindeks(bygget()) for id in [p["location"].partition("#")[2]] if id in self.gaeldende
        }

    def antal(self, *typer: str) -> int:
        return sum(d["type"] in typer for d in self.gaeldende.values())

    def test_alt_gaeldende_kan_findes_i_fixturen(self) -> None:
        resultat = kontrol(bygget())

        self.assertEqual(resultat.returncode, 0, resultat.stderr)

    def test_kontrollen_finder_fejl_og_navngiver_dem(self) -> None:
        dom = next(i for i, d in self.gaeldende.items() if d["type"] == "dom")
        historisk = next(i for i, d in dokumenter().items() if d["status"]["vaerdi"] == "historisk")
        lov, forside = f"dok/{LEJELOVEN}/index.html", "index.html"

        def tilfoej(sti: str, html: str) -> Callable[[Path], object]:
            return lambda site: (site / sti).write_text((site / sti).read_text(encoding="utf-8") + html, encoding="utf-8")

        def ny_side(sti: str) -> Callable[[Path], object]:
            return lambda site: shutil.copytree(site / "dok" / LEJELOVEN, site / sti)

        tilfaelde = {
            "slettet dokumentside": (lambda s: (s / lov).unlink(), LEJELOVEN),
            "slettet årsside": (lambda s: next(s.glob("praksis/dom/*/index.html")).unlink(), dom),
            "manglende anker": (lambda s: next(s.glob("praksis/dom/*/index.html")).write_text("<article></article>"), dom),
            "slettet fane": (lambda s: (s / "eu/index.html").unlink(), "link til eu/"),
            "dødt link": (tilfoej(forside, '<a href="findes-ikke/">x</a>'), "findes-ikke/"),
            "forældreløs side": (ny_side("forladt"), "forladt/"),
            "side for historisk dokument": (ny_side(f"dok/{historisk}"), historisk),
            "rå opmærkning": (tilfoej(lov, "<article>[Lov](../lov.md)</article>"), lov.removesuffix("index.html")),
        }
        for navn, (aendring, forventet) in tilfaelde.items():
            with self.subTest(navn):
                ud = ny_mappe()
                shutil.copytree(bygget() / "site", ud / "site")
                aendring(ud / "site")
                resultat = kontrol(ud)
                self.assertNotEqual(resultat.returncode, 0)
                self.assertIn(forventet, resultat.stderr)
                self.assertNotIn("Traceback", resultat.stderr)

    def test_dokumentsiden_og_dens_liste_linker_til_hinanden(self) -> None:
        for id in set(self.gaeldende) - set(self.praksis_og_forarbejder):
            with self.subTest(id):
                krumme = re.search(r'(?s)<p class="broedkrumme".*?</p>', side(bygget(), f"dok/{id}"))[0]
                lag, type_ = re.findall(r'href="\.\./\.\./([^"]*)"', krumme)
                self.assertTrue(type_.startswith(lag))
                self.assertIn(type_.removeprefix(lag), links(bygget(), lag))
                self.assertIn(f"../../dok/{id}/", links(bygget(), type_))

    def test_forsiden_linker_til_alle_lag_i_menuen(self) -> None:
        faner = re.search(r'(?s)<nav class="md-tabs".*?</nav>', side(bygget(), ""))[0]

        self.assertEqual(
            [tekst(f) for f in re.findall(r"(?s)<li.*?</li>", faner)],
            ["Forside", "Emner", "Regler", "Vejledning", "Praksis og forarbejder", "Myndigheder", "EU", "Om data"],
        )

    def test_aendringer_staar_for_sig_paa_siden_med_regler(self) -> None:
        foer, _, efter = artikel(bygget(), "regler").partition("Ændring og ikrafttræden")

        self.assertIn(f"Lovbekendtgørelse ({self.antal('lovbekendtgørelse')})", tekst(foer))
        self.assertNotIn("Ændringslov", tekst(foer))
        self.assertIn(f"Ændringslov ({self.antal('ændringslov')})", tekst(efter))
        self.assertIn(f"Ikrafttrædelsesbekendtgørelse ({self.antal('ikrafttrædelsesbekendtgørelse')})", tekst(efter))

    def test_praksis_og_forarbejder_er_delt_efter_aar_ogsaa_naar_der_er_faa(self) -> None:
        self.assertTrue(self.praksis_og_forarbejder)
        for id, sted in self.praksis_og_forarbejder.items():
            with self.subTest(id):
                dok = self.gaeldende[id]
                udstedt = dok["datoer"].get("udstedt", "1753-01-01")
                aar = "uden-dato" if udstedt == "1753-01-01" else udstedt[:4]
                self.assertRegex(sted, rf"^(praksis|forarbejder)/[a-z0-9-]+/{aar}/#")
                sti = sted.partition("#")[0]
                raekke = re.search(rf'(?s)<h4 id="{id}">.*?</p>', side(bygget(), sti))[0]
                self.assertIn(f'href="{dok["kilder"][0].removesuffix("/xml")}"', raekke)
                self.assertIn("Uden dato" if aar == "uden-dato" else "-".join(reversed(udstedt.split("-"))), tekst(raekke))
                self.assertIn(f"{aar}/", links(bygget(), sti.removesuffix(f"{aar}/")))

    def test_lovforslag_vises_med_nummer_og_samling(self) -> None:
        for id, sted in self.praksis_og_forarbejder.items():
            if lovforslag := self.gaeldende[id].get("lovforslag"):
                samling, nummer = lovforslag.split("-")
                start = int(samling[:4])
                synlig = tekst(artikel(bygget(), sted.partition("#")[0]))
                self.assertIn(f"L {nummer} · samling {start}-{start + 1} ({samling[4]}. samling)", synlig)
                self.assertNotIn(self.gaeldende[id]["identifikatorer"]["accession"], synlig)

    def test_lister_med_dokumentsider_er_ikke_i_soegningen(self) -> None:
        steder = Counter(p["location"] for p in soegeindeks(bygget()))

        self.assertTrue((bygget() / "site/regler/lov/index.html").is_file())
        self.assertFalse([s for s in steder if re.match(r"(regler|vejledning)/.", s)])
        self.assertFalse([s for s, antal in steder.items() if antal > 1])

    def test_en_type_deles_foerst_efter_aar_over_500_dokumenter(self) -> None:
        nye = {}

        def ret(data: Path) -> None:
            nye["lov"] = tilfoej_dokumenter(data, "lta-2013-1604", 500 - self.antal("lov"))
            nye["bekendtgoerelse"] = tilfoej_dokumenter(data, "retsinfo-2025-9886", 501 - self.antal("bekendtgørelse"), type="bekendtgørelse")

        resultat, ud = byg_aendret(ret)

        self.assertEqual(resultat.returncode, 0, resultat.stderr)
        self.assertEqual(len([l for l in links(ud, "regler/lov") if l.startswith("../../dok/")]), 500)
        self.assertEqual([m.name for m in (ud / "site/regler/lov").iterdir()], ["index.html"])

        forside = links(ud, "regler/bekendtgoerelse")
        self.assertFalse([l for l in forside if l.startswith("../../dok/")])
        aarssider = {m.name for m in (ud / "site/regler/bekendtgoerelse").iterdir() if m.is_dir()}
        self.assertEqual({l.strip("/") for l in forside if re.fullmatch(r"\d{4}/", l)}, aarssider)
        fordelt = Counter(l for aar in aarssider for l in links(ud, f"regler/bekendtgoerelse/{aar}") if l.startswith("../../../dok/"))
        self.assertEqual((len(fordelt), set(fordelt.values())), (501, {1}))
        for id in nye["bekendtgoerelse"][:3]:
            self.assertIn(f"../../../dok/{id}/", links(ud, f"regler/bekendtgoerelse/{id.split('-')[1]}"))
            self.assertIn(f"../../regler/bekendtgoerelse/{id.split('-')[1]}/", links(ud, f"dok/{id}"))

        resultat = kontrol(ud, ud.parent / "data")
        self.assertEqual(resultat.returncode, 0, resultat.stderr)

    def test_menupunkt_uden_fil_stopper_bygget(self) -> None:
        rod = ny_mappe()
        shutil.copytree(WEB, rod / "web", ignore=shutil.ignore_patterns(".venv", "build", "tests", "__pycache__"))
        shutil.copytree(WEB.parent / "dk-regulering/scripts", rod / "dk-regulering/scripts")
        opsaetning = rod / "web/zensical.toml"
        opsaetning.write_text(opsaetning.read_text(encoding="utf-8").replace('"eu/index.md"', '"eu/forsvundet.md"'), encoding="utf-8")

        kommando = [sys.executable, str(rod / "web/generator/generate.py"), str(FIXTURE), str(rod / "ud")]
        resultat = subprocess.run(kommando, check=False, capture_output=True, text=True, timeout=300)

        self.assertNotEqual(resultat.returncode, 0)
        self.assertIn("eu/forsvundet.md", resultat.stderr)
        self.assertFalse((rod / "ud").exists())


if __name__ == "__main__":
    unittest.main()
