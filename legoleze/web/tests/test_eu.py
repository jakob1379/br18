from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

import yaml

from byg import FIXTURE, artikel, byg_aendret, bygget, dokumenter, element, laes_linjer, ret_register, side, soeg, tekst
from kontrol import kontroller

MED_NODE = "eu-dir-2007-60"
UDEN_NODE = "eu-dir-1997-81"
KUN_OPHAEVEDE = "eu-reg-2008-764"
INGEN_TITEL = "Data indeholder ingen titel på retsakten."


def register() -> dict:
    return yaml.safe_load((FIXTURE / "dk-regulering/registry.yaml").read_text(encoding="utf-8"))


def node(id: str) -> dict:
    return next(n for n in register()["nodes"] if n["id"] == id)


def eu_raekker() -> dict[str, dict]:
    return {e["id"]: e for e in laes_linjer(FIXTURE / "dk-regulering/katalog/eu_index.jsonl")}


def links(ud: Path, sti: str) -> list[str]:
    return re.findall(r'href="([^"]*)"', artikel(ud, sti))


class EuTest(unittest.TestCase):
    def test_fra_fanen_eu_naas_begge_retsakter_med_antal_danske_dokumenter(self) -> None:
        faner = re.search(r'(?s)<nav class="md-tabs".*?</nav>', side(bygget(), ""))[0]
        oversigt = artikel(bygget(), "eu")
        gaeldende = {i for i, d in dokumenter().items() if d["status"]["vaerdi"] == "gældende"}
        kanter = laes_linjer(FIXTURE / "dk-regulering/katalog/kanter.jsonl")
        antal = len({k["from"] for k in kanter if k["to"] == UDEN_NODE} & gaeldende)

        self.assertIn('href="./eu/"', faner)
        self.assertIn(f'href="{MED_NODE}/"', oversigt)
        raekke = re.search(rf'(?s)<li>\s*<a href="{UDEN_NODE}/".*?</li>', oversigt)[0]
        self.assertTrue(tekst(raekke).endswith(f", {antal} dokument"), tekst(raekke))

    def test_retsakt_med_node_viser_registerets_navn_og_adresse(self) -> None:
        post = node(MED_NODE)
        indhold = artikel(bygget(), f"eu/{MED_NODE}")

        self.assertIn(post["navn"], tekst(indhold))
        self.assertIn(f"CELEX {post['identifikatorer']['celex']}", tekst(indhold))
        self.assertIn(f'href="{post["url"]["vaerdi"]}"', indhold)
        self.assertNotIn(INGEN_TITEL, tekst(indhold))
        self.assertNotIn("Sikkerhed for CELEX-nummeret", tekst(indhold))

    def test_retsakt_med_node_viser_registerets_paastande(self) -> None:
        self.assertIn(node(MED_NODE)["hjemmel"]["tekst"].split(".")[0], tekst(artikel(bygget(), f"eu/{MED_NODE}")))

    def test_retsakt_med_node_viser_registerets_note(self) -> None:
        self.assertIn(node(MED_NODE)["note"].split(":")[0], tekst(artikel(bygget(), f"eu/{MED_NODE}")))

    def test_retsakt_uden_node_viser_nummer_celex_kilde_og_at_titlen_mangler(self) -> None:
        identifikatorer = eu_raekker()[UDEN_NODE]["identifikatorer"]
        indhold = artikel(bygget(), f"eu/{UDEN_NODE}")

        self.assertIn(f"EU-direktiv 97/81 · CELEX {identifikatorer['celex']}", tekst(indhold))
        self.assertEqual(element(indhold, "h1"), f"EU-direktiv 97/81 (CELEX {identifikatorer['celex']})")
        self.assertIn(INGEN_TITEL, tekst(indhold))
        self.assertIn(f'href="{identifikatorer["kilder"][0]}"', indhold)
        self.assertNotIn("Officiel adresse", tekst(indhold))

    def test_dom_uden_aarstal_i_id_staar_under_aaret_den_er_afsagt(self) -> None:
        id, navn = "eu-dom-c-588-21-p", "EU-Domstolens dom af 5. marts 2024, C-588/21 P"

        def ret(r: dict) -> None:
            skabelon = next(n for n in r["nodes"] if n["id"] == MED_NODE)
            identifikatorer = {**skabelon["identifikatorer"], "celex": "62021CJ0588"}
            r["nodes"].append({**skabelon, "id": id, "navn": navn, "type": "eu-afgørelse", "identifikatorer": identifikatorer})

        resultat, ud = byg_aendret(lambda data: ret_register(data, ret))

        self.assertEqual(resultat.returncode, 0, resultat.stderr)
        aaret = re.search(r"(?s)<h3\b[^>]*>2024.*?(?=<h[23]\b|\Z)", artikel(ud, "eu"))[0]
        self.assertIn(f'href="{id}/"', aaret)
        self.assertIn("EU-afgørelse · CELEX 62021CJ0588", tekst(artikel(ud, f"eu/{id}")))

    def test_soegning_paa_celex_nummer_og_navn_finder_siden(self) -> None:
        soegninger = {
            eu_raekker()[UDEN_NODE]["identifikatorer"]["celex"]: UDEN_NODE,
            "EU-direktiv 97/81": UDEN_NODE,
            node(MED_NODE)["identifikatorer"]["celex"]: MED_NODE,
            "Oversvømmelsesdirektivet": MED_NODE,
        }
        for soegning, id in soegninger.items():
            with self.subTest(soegning):
                self.assertIn(f"eu/{id}/", [p["location"] for p in soeg(bygget(), soegning, "EU")[0]][:3])

    def test_retsakt_kun_naevnt_af_ophaevede_dokumenter_har_ingen_side(self) -> None:
        self.assertIn(KUN_OPHAEVEDE, eu_raekker())
        self.assertFalse((bygget() / "site/eu" / KUN_OPHAEVEDE).exists())
        self.assertNotIn(f"{KUN_OPHAEVEDE}/", links(bygget(), "eu"))

    def test_stor_gruppe_deles_efter_aar_og_noden_viser_huller_status_og_celex_fra_indekset(self) -> None:
        nye = [f"eu-dir-{2000 + i % 3}-{9000 + i}" for i in range(501)]

        def ret(data: Path) -> None:
            katalog = data / "dk-regulering/katalog"
            skabelon = eu_raekker()[UDEN_NODE]
            kant = next(k for k in laes_linjer(katalog / "kanter.jsonl") if k["to"] == UDEN_NODE)
            for navn, poster in (("eu_index", [{**skabelon, "id": i} for i in nye]), ("kanter", [{**kant, "to": i} for i in nye])):
                with (katalog / f"{navn}.jsonl").open("a", encoding="utf-8") as fh:
                    fh.writelines(json.dumps(p, ensure_ascii=False) + "\n" for p in poster)

            def ret_noder(r: dict) -> None:
                post = next(n for n in r["nodes"] if n["id"] == MED_NODE)
                post["status"] = "ophævet"
                del post["identifikatorer"]["celex"]
                r["huller"][0]["noder"] = [MED_NODE]
                r["huller"][0]["emne"] = "Opdigtet hul om retsakten"

            ret_register(data, ret_noder)

        resultat, ud = byg_aendret(ret)

        self.assertEqual(resultat.returncode, 0, resultat.stderr)
        aar = {l.removeprefix("direktiver/").strip("/") for l in links(ud, "eu") if l.startswith("direktiver/")}
        self.assertLessEqual({"2000", "2001", "2002", "1997"}, aar)
        paa_aarssider = [l for a in aar for l in links(ud, f"eu/direktiver/{a}") if l.startswith("../../eu-")]
        self.assertEqual(sorted(l for l in paa_aarssider if l.strip("./") in nye), sorted(f"../../{i}/" for i in nye))
        indhold = tekst(artikel(ud, f"eu/{MED_NODE}"))
        self.assertIn("Ophævet ifølge registeret", indhold)
        self.assertIn("Opdigtet hul om retsakten", indhold)
        identifikatorer = eu_raekker()[MED_NODE]["identifikatorer"]
        self.assertIn(f"CELEX {identifikatorer['celex']}", indhold)
        self.assertIn("Sikkerhed for CELEX-nummeret: ", indhold)
        self.assertIn(identifikatorer["kilde_note"], indhold)
        self.assertEqual(kontroller(ud / "site", ud.parent / "data"), [])


if __name__ == "__main__":
    unittest.main()
