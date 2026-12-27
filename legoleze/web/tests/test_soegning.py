from __future__ import annotations

import re
import unittest

from byg import bygget, dokumenter, side, soeg

MAERKER = {"Regler", "Ændringsregler", "Vejledning", "Praksis", "Forarbejder", "Myndigheder", "Kilder", "EU", "Huller", "Emner"}


class SoegningTest(unittest.TestCase):
    def setUp(self) -> None:
        self.gaeldende = {id: d for id, d in dokumenter().items() if d["status"]["vaerdi"] == "gældende"}

    def steder(self, soegning: str, maerke: str = "") -> list[str]:
        return [punkt["location"] for punkt in soeg(bygget(), soegning, maerke)[0]]

    def test_officiel_titel_med_maerket_regler_giver_hovedloven(self) -> None:
        love = [i for i, d in self.gaeldende.items() if d["type"] in ("lov", "lovbekendtgørelse")]
        self.assertTrue(love)
        for id in love:
            with self.subTest(id):
                self.assertIn(f"dok/{id}/", self.steder(self.gaeldende[id]["navn"], "Regler")[:10])

    def test_filteret_regler_skjuler_aendringslove(self) -> None:
        aendringer = {f"dok/{i}/" for i, d in self.gaeldende.items() if d.get("dokumentrolle", "hoved") != "hoved"}
        uden_filter, maerker = soeg(bygget(), "lov om leje")

        self.assertTrue(aendringer & {p["location"] for p in uden_filter})
        self.assertFalse(aendringer & set(self.steder("lov om leje", "Regler")))
        self.assertLessEqual({"Regler", "Ændringsregler", "Forarbejder"}, set(maerker))
        self.assertLessEqual(set(maerker), MAERKER)

    def test_lovforslagets_nummer_og_samling_giver_lovforslaget(self) -> None:
        forslag = {i: d["lovforslag"] for i, d in self.gaeldende.items() if d["type"] == "lovforslag-som-fremsat"}
        self.assertTrue(forslag)
        for id, noegle in forslag.items():
            samling, nummer = noegle.split("-")
            soegning = f"L {nummer} {samling[:4]}-{int(samling[:4]) + 1}"
            with self.subTest(soegning):
                self.assertTrue(any(s.endswith(f"#{id}") for s in self.steder(soegning, "Forarbejder")[:10]))

    def test_kaldenavn_giver_loven_foerst(self) -> None:
        for kaldenavn, id in {"Lejeloven": "lta-2022-341", "Markedsføringsloven": "lta-2024-1420"}.items():
            with self.subTest(kaldenavn):
                self.assertEqual(self.steder(kaldenavn)[0], f"dok/{id}/")

    def test_titlen_paa_en_dom_aabner_dommens_raekke(self) -> None:
        id, dom = next((i, d) for i, d in self.gaeldende.items() if d["type"] == "dom")
        sted = self.steder(re.sub(r"\(\*.*?\)", "", dom["navn"]))[0]

        self.assertTrue(sted.endswith(f"#{id}"), sted)
        self.assertIn(f'id="{id}"', side(bygget(), sted.partition("#")[0]))


if __name__ == "__main__":
    unittest.main()
