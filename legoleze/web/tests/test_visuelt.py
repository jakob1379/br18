from __future__ import annotations

import html
import re
import unittest
from itertools import pairwise
from urllib.parse import urljoin, urlsplit

import yaml
from byg import FIXTURE, artikel, bygget, dokumenter, element, side, soegeindeks, tekst

SITE = "https://site/"
NODER = {n["id"]: n for n in yaml.safe_load((FIXTURE / "dk-regulering/registry.yaml").read_text(encoding="utf-8"))["nodes"]}
MED_TEKST = "lta-2022-341"
ARBEJDSSPOR = re.compile(r"\bJGA-\d+|\braw/|\.(?:jsonl?|py|yaml|xml)\b")
FOLDET = re.compile(r"(?s)<details\b.*?</details>")


def sider(moenster: str = "**/index.html") -> list[str]:
    rod = bygget() / "site"
    return sorted(f.parent.relative_to(rod).as_posix().removeprefix(".") for f in rod.glob(moenster))


def overskrifter(html_: str) -> list[tuple[int, str]]:
    return [(int(niveau), tekst(titel)) for niveau, titel in re.findall(r"(?s)<h([1-6])\b[^>]*>(.*?)</h\1>", html_)]


class VisueltTest(unittest.TestCase):
    def test_hver_dokumentside_har_forbehold_datadato_og_kildelink(self) -> None:
        dokumentsider = sider("dok/*/index.html")
        self.assertTrue(dokumentsider)
        for sti in dokumentsider:
            with self.subTest(sti):
                dok = dokumenter()[sti.removeprefix("dok/")]
                self.assertIn("Uofficiel gengivelse. Retsinformation er den autoritative kilde.", element(side(bygget(), sti), "footer"))
                banner = re.search(r'(?s)<div class="admonition success">.*?</div>', artikel(bygget(), sti))[0]
                self.assertIn(f"Gældende pr. {'-'.join(reversed(dok['status']['pr'].split('-')))}", tekst(banner))
                self.assertIn(f'href="{dok["kilder"][0].removesuffix("/xml")}"', banner)

    def test_intet_hentes_fra_andre_vaerter(self) -> None:
        for sti in sider():
            hentes = re.findall(r'<(?:script|img|iframe|source|video|audio|embed)\b[^>]*?\s(?:src|srcset)="([^"]*)"', side(bygget(), sti))
            hentes += [
                re.search(r'\shref="([^"]*)"', link)[1]
                for link in re.findall(r"<link\b[^>]*>", side(bygget(), sti))
                if not re.search(r'\srel="?(?:canonical|next|prev|alternate)\b', link)
            ]
            self.assertTrue(hentes)
            with self.subTest(sti):
                self.assertFalse([h for h in hentes if urlsplit(urljoin(SITE, html.unescape(h))).netloc != "site" and not h.startswith("data:")])
        for fil in (bygget() / "site").rglob("*.css"):
            with self.subTest(fil.name):
                stil = fil.read_text(encoding="utf-8")
                adresser = re.findall(r"""(?:url\(\s*|@import\s+)["']?([^"')\s]+)""", stil)
                self.assertFalse([a for a in adresser if a.startswith(("http:", "https:", "//"))])

    def test_intet_visuelt_er_arvet_fra_bygningsreglementets_kopi(self) -> None:
        rod = bygget() / "site"
        self.assertFalse([f for f in rod.rglob("*") if "br18-" in f.name.lower()])
        for fil in rod.rglob("*.css"):
            self.assertNotIn("br18-", fil.read_text(encoding="utf-8").lower(), fil.name)
        for sti in sider():
            with self.subTest(sti):
                kilde = side(bygget(), sti)
                self.assertFalse([v for v in re.findall(r'\s(?:class|id)="([^"]*)"', kilde) if "br18-" in v.lower()])
                self.assertNotIn("Holmens kanal 22", kilde)

    def test_loven_viser_status_relationer_og_tekst_foer_registerets_oplysninger(self) -> None:
        html_ = artikel(bygget(), f"dok/{MED_TEKST}")
        steder = [html_.index(s) for s in ("<h1", "Gældende pr.", ">Oplysninger", ">Regler udstedt med hjemmel i denne", 'id="tekst"', 'id="p1"', ">Fra registeret")]

        self.assertEqual(steder, sorted(steder))
        self.assertRegex(html_[: html_.index(">Oplysninger")], r'<a href="#tekst">Gå til teksten</a>')

    def test_kun_sider_med_tekst_har_en_genvej_til_teksten(self) -> None:
        genveje = {sti: 'href="#tekst">Gå til teksten' in artikel(bygget(), sti) for sti in sider("dok/*/index.html")}

        self.assertEqual(set(genveje.values()), {True, False})
        for sti, genvej in genveje.items():
            with self.subTest(sti):
                self.assertEqual(genvej, "Teksten er ikke hentet." not in tekst(artikel(bygget(), sti)))

    def test_myndighed_og_eu_viser_relationer_foer_registerets_oplysninger(self) -> None:
        proevet = 0
        for moenster in ("myndigheder/*/index.html", "eu/*/index.html"):
            for sti in sider(moenster):
                foer, fra, efter = artikel(bygget(), sti).partition(">Fra registeret")
                if not fra:
                    continue
                with self.subTest(sti):
                    proevet += 1
                    self.assertFalse([t for niveau, t in overskrifter(efter) if niveau == 2])
                    self.assertIn("Status: ", tekst(foer))
        self.assertGreater(proevet, 5)

    def test_arbejdsnoter_staar_kun_i_den_foldede_boks(self) -> None:
        for id, node in NODER.items():
            for mappe in ("myndigheder", "kilder", "eu", "dok"):
                sti = f"{mappe}/{node.get('katalog_id') if mappe == 'dok' else id}"
                if not node.get("note") or not (bygget() / "site" / sti / "index.html").is_file():
                    continue
                with self.subTest(sti):
                    html_ = artikel(bygget(), sti)
                    self.assertIn("Noterne er skrevet, mens registeret blev lavet.", tekst(html_))
                    self.assertNotIn("Noterne er skrevet", tekst(FOLDET.sub(" ", html_)))

    def test_opgavenumre_og_filnavne_staar_kun_paa_hulsiden_uden_for_foldede_bokse(self) -> None:
        med_spor = [sti for sti in sider() if ARBEJDSSPOR.search(re.sub(r"https?://\S+", " ", tekst(FOLDET.sub(" ", artikel(bygget(), sti)))))]

        self.assertLessEqual(set(med_spor), {"om/huller"})

    def test_ukendte_paastande_er_en_kompakt_linje_med_maerke(self) -> None:
        proevet = 0
        for id, node in NODER.items():
            sti = next((s for s in (f"myndigheder/{id}", f"kilder/{id}") if (bygget() / "site" / s / "index.html").is_file()), None)
            if not sti or (node["licens"].get("vaerdi") or node["licens"].get("tekst") or "").casefold() != "ukendt":
                continue
            with self.subTest(id):
                proevet += 1
                html_ = artikel(bygget(), sti)
                self.assertNotIn((3, "Licens"), overskrifter(html_))
                linje = re.search(r"(?s)<li>Licens: ukendt.*?</li>", html_)[0]
                self.assertIn(node["licens"]["sikkerhed"], tekst(linje))
        self.assertTrue(proevet)

    def test_ministerium_uden_ministerium_naevnes_ikke(self) -> None:
        for id, node in NODER.items():
            if node["type"] == "ministerium" and (bygget() / "site/myndigheder" / id).is_dir():
                self.assertNotIn("Intet ministerium", tekst(artikel(bygget(), f"myndigheder/{id}")))

    def test_mange_senere_aendringer_er_foldet_og_taellingen_er_synlig(self) -> None:
        antal = [
            (tegn, len(re.findall(r"<li>", indhold)))
            for sti in sider("dok/*/index.html")
            for tegn, indhold in re.findall(r'(?s)<(details|div) class="(?:admonition )?warning">(.*?)</\1>', artikel(bygget(), sti))
        ]
        self.assertTrue(antal)
        for tegn, raekker in antal:
            self.assertEqual(tegn == "details", raekker > 2)

    def test_overskrifter_springer_ikke_et_niveau_over(self) -> None:
        for sti in sider():
            with self.subTest(sti):
                niveauer = [niveau for niveau, _ in overskrifter(artikel(bygget(), sti))]
                self.assertEqual(niveauer.count(1), 1)
                self.assertFalse([par for par in pairwise(niveauer) if par[1] > par[0] + 1])

    def test_aarssider_er_delt_i_maaneder(self) -> None:
        dok = next(d for d in dokumenter().values() if d["type"] == "lovforslag-som-fremsat" and d["status"]["vaerdi"] == "gældende")
        sted = next(p["location"] for p in soegeindeks(bygget()) if p["location"].endswith(f"#{dok['id']}"))
        html_ = artikel(bygget(), sted.partition("#")[0])
        maaned = {"02": "februar", "10": "oktober"}[dok["datoer"]["udstedt"][5:7]]

        sidste = [t for niveau, t in overskrifter(html_[: html_.index(f'id="{dok["id"]}"')]) if niveau == 2][-1]
        self.assertIn(maaned, sidste.casefold())
        self.assertRegex(tekst(html_), r"\d dokument(?:er)?")

    def test_kildelinks_i_samme_raekke_kan_kendes_fra_hinanden(self) -> None:
        for sti in sider():
            for liste in re.findall(r"kilder: ((?:<a [^>]*>[^<]*</a>(?:, )?)+)", artikel(bygget(), sti)):
                with self.subTest(sti):
                    tekster = re.findall(r">([^<]*)</a>", liste)
                    self.assertEqual(len(tekster), len(set(tekster)))

    def test_forsidens_soegevejledning_beskriver_filteret_som_det_ser_ud(self) -> None:
        self.assertIn("filterikonet til højre i søgefeltet", tekst(artikel(bygget(), "")))


if __name__ == "__main__":
    unittest.main()
