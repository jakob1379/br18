from __future__ import annotations

import gzip
import html
import json
import os
import re
import shutil
import subprocess
import unittest
from itertools import pairwise
from urllib.parse import urljoin, urlsplit

import yaml
from byg import (
    FIXTURE,
    artikel,
    byg_aendret,
    bygget,
    dokumenter,
    element,
    ny_mappe,
    ret_dokument,
    side,
    soegeindeks,
    tekst,
    uden_foldede,
)
from test_register import kendetegn, sted, uden_mellemrum

SITE = "https://site/"
NODER = {n["id"]: n for n in yaml.safe_load((FIXTURE / "dk-regulering/registry.yaml").read_text(encoding="utf-8"))["nodes"]}
MED_TEKST = "lta-2022-341"
ARBEJDSSPOR = re.compile(r"\bJGA-\d+|\braw/|\.(?:jsonl?|py|yaml|xml)\b")


def sider(moenster: str = "**/index.html") -> list[str]:
    rod = bygget() / "site"
    return sorted(f.parent.relative_to(rod).as_posix().removeprefix(".") for f in rod.glob(moenster))


def overskrifter(html_: str) -> list[tuple[int, str]]:
    return [(int(niveau), tekst(titel)) for niveau, titel in re.findall(r"(?s)<h([1-6])\b[^>]*>(.*?)</h\1>", html_)]


def maal_i_telefonbredde(sti: str, udtryk: str) -> list:
    """Siden vises i en ramme på 390 px, fordi Chromium ikke kan gøre sit eget vindue så smalt."""
    rod = ny_mappe() / "site"
    shutil.copytree(bygget() / "site", rod)
    (rod / "maal.html").write_text(
        f"""<iframe src="{sti}/index.html" style="width:390px;height:844px" onload="const doc = this.contentDocument;
        doc.querySelectorAll('details').forEach(d => d.open = true);
        document.body.dataset.maal = JSON.stringify({udtryk})"></iframe>""",
        encoding="utf-8",
    )
    dom = subprocess.run(
        [os.environ["CHROMIUM_PATH"], "--headless", "--no-sandbox", "--disable-gpu", "--allow-file-access-from-files",
         f"--user-data-dir={rod.parent / 'profil'}", "--virtual-time-budget=5000", "--dump-dom", (rod / "maal.html").as_uri()],
        check=True, capture_output=True, text=True, timeout=120,
    ).stdout
    return json.loads(html.unescape(re.search(r'data-maal="([^"]*)"', dom)[1]))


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

    def test_status_siger_naar_dokumentet_foerst_traeder_i_kraft_senere(self) -> None:
        id = "lta-2014-1249"
        status = {**dokumenter()[id]["status"], "pr": "2014-11-30"}
        resultat, ud = byg_aendret(lambda data: ret_dokument(data, id, status=status))
        saetning = "Ifølge teksten: »Bekendtgørelsen træder i kraft den 1. december 2014.«"

        self.assertEqual(resultat.returncode, 0, resultat.stderr)
        self.assertRegex(tekst(artikel(ud, f"dok/{id}")), rf"Gældende pr\. 30-11-2014 [^!]*{saetning}")
        self.assertNotIn("Ifølge teksten", tekst(artikel(bygget(), f"dok/{id}")))

    def test_status_viser_hele_saetningen_om_ikrafttraeden_i_andre_ordlyde(self) -> None:
        ordlyde = {
            "lta-2022-341": ("Loven træder i kraft den 1. juli 2022.", "Loven træder i kraft den 1. januar 2027, jf. dog stk. 2."),
            "lta-2025-1641": ("Loven træder i kraft den 1. januar 2026.", 'Loven træder i kraft 1. januar 2027 og kaldes "æbleloven".'),
            "lta-2014-1249": ("Bekendtgørelsen træder i kraft den 1. december 2014.", "Denne BL er gældende fra den 1. januar 2027 og gælder kun æbler."),
            "lta-2015-1369": ("Bekendtgørelsen træder i kraft den 31. december 2015.", "Pærer er frugt. Cirkulæreskrivelsen har virkning fra den 1. januar 2027."),
        }

        def ret(data) -> None:
            for id, (foer, efter) in ordlyde.items():
                fil = data / f"intermediate/corpus/xml/lta/{id.removeprefix('lta-')}.xml.gz"
                xml = gzip.decompress(fil.read_bytes()).decode()
                self.assertIn(foer, xml)
                fil.write_bytes(gzip.compress(xml.replace(foer, efter).encode()))

        resultat, ud = byg_aendret(ret)

        self.assertEqual(resultat.returncode, 0, resultat.stderr)
        for id, (_, efter) in ordlyde.items():
            with self.subTest(id):
                self.assertIn(f"Ifølge teksten: »{efter.removeprefix('Pærer er frugt. ')}«", tekst(artikel(ud, f"dok/{id}")))

    def test_status_viser_ikrafttraeden_med_en_fodnote_foer_eller_efter_saetningen(self) -> None:
        note = "</Char><Nota><Explicatus>1)</Explicatus><Exitus><Linea><Char>En note.</Char></Linea></Exitus></Nota><Char>"
        ny = "Loven træder i kraft den 1. januar 2027."
        ordlyde = {
            "lta-2022-341": ("Loven træder i kraft den 1. juli 2022.", ny + note),
            "lta-2025-1641": ("Loven træder i kraft den 1. januar 2026.", f"{ny}{note} Pærer er frugt."),
            "lta-2014-1249": ("Bekendtgørelsen træder i kraft den 1. december 2014.", f"Pærer er frugt.{note} {ny}"),
        }

        def ret(data) -> None:
            for id, (foer, efter) in ordlyde.items():
                fil = data / f"intermediate/corpus/xml/lta/{id.removeprefix('lta-')}.xml.gz"
                xml = gzip.decompress(fil.read_bytes()).decode()
                self.assertIn(foer, xml)
                fil.write_bytes(gzip.compress(xml.replace(foer, efter).encode()))

        resultat, ud = byg_aendret(ret)

        self.assertEqual(resultat.returncode, 0, resultat.stderr)
        for id in ordlyde:
            with self.subTest(id):
                self.assertIn(f"Ifølge teksten: »{ny}«", tekst(artikel(ud, f"dok/{id}")))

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
                indhold = tekst(artikel(bygget(), sti))
                self.assertEqual(genvej, not any(b in indhold for b in ("Teksten er ikke hentet.", "Retsinformations XML har ingen tekst.")))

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
            if not node.get("note") or not (sti := sted(node)):
                continue
            with self.subTest(id):
                html_, note = artikel(bygget(), sti), kendetegn(node["note"])
                aaben = tekst(uden_foldede(html_))
                self.assertNotRegex(aaben, r"\d+ noter? fra registeret")
                self.assertIn(note, uden_mellemrum(tekst(html_)).casefold())
                self.assertNotIn(note, uden_mellemrum(aaben).casefold())
                for punkt in soegeindeks(bygget()):
                    if punkt["location"].partition("#")[0] == f"{sti}/":
                        self.assertNotIn(note, uden_mellemrum(tekst(punkt["text"])).casefold())

    def test_opgavenumre_og_filnavne_staar_kun_paa_hulsiden_uden_for_foldede_bokse(self) -> None:
        med_spor = [sti for sti in sider() if ARBEJDSSPOR.search(re.sub(r"https?://\S+", " ", tekst(uden_foldede(artikel(bygget(), sti)))))]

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
                [linje] = [t for p in re.findall(r"(?s)<li>(.*?)</li>", html_) if "Licens" in (t := tekst(p)).partition(":")[0]]
                self.assertTrue(linje.endswith(f": {node['licens']['sikkerhed']}"), linje)
        self.assertTrue(proevet)

    def test_ministerium_uden_ministerium_naevnes_ikke(self) -> None:
        for id, node in NODER.items():
            if node["type"] == "ministerium" and (bygget() / "site/myndigheder" / id).is_dir():
                self.assertNotIn("Intet ministerium", tekst(artikel(bygget(), f"myndigheder/{id}")))

    def test_mange_senere_aendringer_er_foldet_og_taellingen_er_synlig(self) -> None:
        antal = set()
        for sti in sider("dok/*/index.html"):
            for tegn, indhold in re.findall(r'(?s)<(details|div) class="(?:admonition )?warning">(.*?)</\1>', artikel(bygget(), sti)):
                with self.subTest(sti):
                    raekker = len(re.findall(r"<li>", indhold))
                    antal.add(raekker)
                    self.assertEqual(tegn == "details", raekker > 2)
                    titel = tekst(re.search(r"(?s)<(summary|p)\b.*?</\1>", indhold)[0])
                    self.assertEqual(sum(map(int, re.findall(r"\b(\d+) (?:senere )?ændrings", titel))), raekker)
        self.assertLessEqual({2, 3}, antal)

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

    def test_kildelinks_er_ord_og_ikke_koder(self) -> None:
        navne = {html.unescape(n) for sti in sider() for n in re.findall(r'href="https?://[^"]*">([^<]*)</a>', artikel(bygget(), sti))}

        self.assertIn("Retsinformation (Lovtidende A 2010 nr. 961, PDF)", navne)
        self.assertFalse([n for n in navne if re.search(r"\((?:\w+/|[\d ]+\))|\.(?:html?|aspx)\)|[0-9a-f]{8} [0-9a-f]{4}", n)])

    def test_en_pdf_kilde_navngives_uden_filendelse(self) -> None:
        navne = [n for sti in sider() for n in re.findall(r'href="[^"]*\.pdf">([^<]*)</a>', artikel(bygget(), sti))]

        self.assertTrue([n for n in navne if "(" in n])
        self.assertFalse([n for n in navne if ".pdf" in n.lower()])

    def test_en_adresse_der_slutter_paa_pdf_kaldes_pdf(self) -> None:
        navne = [n for sti in sider() for n in re.findall(r'href="[^"]*/(?:pdf|PDF)(?:\?[^"]*)?">([^<]*)</a>', artikel(bygget(), sti)) if not n.startswith("http")]

        self.assertTrue([n for n in navne if ", PDF)" in n])
        self.assertFalse([n for n in navne if re.search(r"/pdf\b|\bpdf\b", n)])

    def test_foldede_linjer_kan_rammes_med_en_finger_paa_en_telefon(self) -> None:
        sti = next(s for s in sider("myndigheder/*/index.html") if "Periode og kilder</summary>" in artikel(bygget(), s))

        hoejder = maal_i_telefonbredde(sti, "[...doc.querySelectorAll('details.diskret > summary')].map(s => s.getBoundingClientRect().height)")

        self.assertTrue(hoejder)
        self.assertGreaterEqual(min(hoejder), 44)

    def test_indholdsknappen_daekker_ikke_teksten_paa_en_telefon(self) -> None:
        knap, top, titel = maal_i_telefonbredde(
            f"dok/{MED_TEKST}",
            "['.md-sidebar--secondary .md-sidebar-button', '.md-header', '.md-header__title'].map(v => doc.querySelector(v).getBoundingClientRect())",
        )

        self.assertGreater(knap["height"], 0)
        self.assertLessEqual(knap["bottom"], top["bottom"])
        self.assertTrue(knap["left"] >= titel["right"] or knap["right"] <= titel["left"], (knap, titel))

    def test_bog_og_afsnit_er_stoerre_end_kapitel_og_mindre_end_tekst(self) -> None:
        tekst_, bog, afsnit, kapitel, ikraft = maal_i_telefonbredde(
            f"dok/{MED_TEKST}",
            """['tekst', 'bog1', 'afs1', 'kap1', 'ikraft'].map(id => {
                const h2 = doc.getElementById(id) || doc.querySelector('article').appendChild(Object.assign(doc.createElement('h2'), {id}));
                return parseFloat(getComputedStyle(h2).fontSize);
            })""".replace("\n", " "),
        )

        self.assertGreater(tekst_, bog)
        self.assertGreater(bog, afsnit)
        self.assertGreater(afsnit, kapitel)
        self.assertEqual(kapitel, ikraft)

    def test_markeringer_staar_ikke_i_parentes(self) -> None:
        for sti in sider():
            with self.subTest(sti):
                self.assertNotRegex(artikel(bygget(), sti), r'\(<a href="[^"]*om/#(?:verificeret|sandsynlig|ukendt)">')

    def test_forsidens_soegevejledning_beskriver_filteret_som_det_ser_ud(self) -> None:
        self.assertIn("filterikonet til højre i søgefeltet", tekst(artikel(bygget(), "")))


if __name__ == "__main__":
    unittest.main()
