from __future__ import annotations

import gzip
import re
import subprocess
import sys
import tempfile
import unittest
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
)

sys.path.insert(0, str(WEB / "generator"))

import generate
import lovtekst
from data import Data, indlaes

ID = "lta-2000-1"
LEJELOVEN = "lta-2022-341"
URL = "https://www.retsinformation.dk/eli/lta/2000/1"
OVERSKRIFT = "## Tekst { #tekst data-search-exclude }"


def linea(*chars: str) -> str:
    return "<Linea>" + "".join(f"<Char>{c}</Char>" for c in chars) + "</Linea>"


def exitus(tekst_: str, forma: str = "") -> str:
    return f'<Exitus formaForma="{forma}">{linea(tekst_)}</Exitus>'


def exitus_af(indhold: str) -> str:
    return f"<Exitus>{indhold}</Exitus>"


def paragraf(nummer: str, *indhold: str) -> str:
    return f"<Paragraf><Explicatus>{nummer}</Explicatus>{''.join(indhold)}</Paragraf>"


def stk(nummer: str, *indhold: str) -> str:
    betegnelse = f"<Explicatus>{nummer}</Explicatus>" if nummer else ""
    return f"<Stk>{betegnelse}{''.join(indhold)}</Stk>"


def punkt(nummer: str, *indhold: str) -> str:
    return f"<Indentatio><Explicatus>{nummer}</Explicatus>{''.join(indhold)}</Indentatio>"


def celle(*indhold: str, attributter: str = "") -> str:
    return f"<Td {attributter}>{''.join(indhold)}</Td>"


def afsnit(indhold: str, bilag: str = "") -> str:
    return afsnit_af(f"<Dokument><Meta><Year>2000</Year></Meta><DokumentIndhold>{indhold}</DokumentIndhold>{bilag}</Dokument>")


def afsnit_af(xml: str | None) -> str:
    with tempfile.TemporaryDirectory() as mappe:
        (Path(mappe) / "t.xml.gz").write_bytes(gzip.compress((xml or "").encode()))
        dok = {"id": ID, "status": {"vaerdi": "gældende"}, "kilder": [f"{URL}/xml"]}
        katalog = {"docs": [dok], "edges": [], "eu": [], "tekst": [] if xml is None else [{"id": ID, "xml": "t.xml.gz"}]}
        data = Data(Path(mappe), {"nodes": [], "edges": [], "huller": []}, katalog, {}, [])
        return lovtekst.afsnit(data, ID)


class AfsnitTest(unittest.TestCase):
    def test_symboltegn_oversaettes_i_broedtekst_haevet_skrift_og_tabel(self) -> None:
        haevet = '<Exitus><Linea><Char>3,3\uf0b410</Char><Char formaChar="Superscript">\uf02a\uf01e</Char></Linea></Exitus>'
        tabel = f"<Table><Tr>{celle(exitus(chr(0xF0A8) + ' Ja'))}</Tr></Table>"

        ud = afsnit(exitus("139\uf0b0C og \uf0a3 1/3, L \uf01e≥ 37 m") + haevet + f"<Exitus>{tabel}</Exitus>")

        self.assertIn("139°C og ≤ 1/3, L ≥ 37 m", ud)
        self.assertIn("3,3×10<sup>∗</sup>", ud)
        self.assertIn("<td>☐ Ja</td>", ud)

    def test_ukendt_privattegn_stopper_bygningen(self) -> None:
        with self.assertRaisesRegex(SystemExit, r"U\+F0AA.*lta-2000-1"):
            afsnit(exitus("a \uf0aa b"))

    def test_symboler_mellemrum_og_kildenumre_holder_ikke_teksten_paa_siden(self) -> None:
        note = f"<Nota><Explicatus>[11]</Explicatus>{exitus('note')}</Nota>"
        symboler = "".join(map(chr, lovtekst.SYMBOLER))
        tabel = f"<Table><Tr>{celle(exitus(symboler))}</Tr></Table>"

        paa_siden, uddrag = lovtekst.uddrag(afsnit(f"<Exitus>{linea(symboler, '', 'ord')}{note}{tabel}</Exitus>"), "dok/x.md")

        self.assertEqual(paa_siden, f'{OVERSKRIFT}\n\n--8<-- "dok/x.md"')
        self.assertIn("[^n1]: &#91;11&#93; note", uddrag)
        self.assertIn("☐ ord", uddrag)

    def test_kapitel_paragraf_og_stk_faar_overskrifter_og_ankre(self) -> None:
        kapitel = f"<Kapitel><Explicatus>Kapitel 1</Explicatus><Rubrica>{linea('Formål')}</Rubrica>{{}}</Kapitel>"

        ud = afsnit(kapitel.format(paragraf("§ 12 a.", stk("", exitus("Første.")), stk("Stk. 2.", exitus("Andet.")))))

        self.assertEqual(ud.split("\n\n"), [
            OVERSKRIFT,
            "## Kapitel 1 – Formål { #kap1 data-search-exclude }",
            "### § 12 a. { #p12a data-search-exclude }",
            '<span id="p12a-stk1"></span> Første.',
            '<span id="p12a-stk2"><em>Stk. 2.</em></span> Andet.',
        ])

    def test_overskrift_springer_aldrig_et_niveau_over_og_ens_overskrifter_faar_ens_niveau(self) -> None:
        ud = afsnit(exitus("a", "Overskriftstekst3") + exitus("b", "Overskriftstekst3") + exitus("c", "Overskriftstekst2") + exitus("d", "Overskriftstekst3"))

        self.assertEqual(re.findall(r"^(#+) (\w)", ud, re.MULTILINE), [("##", "T"), ("###", "a"), ("###", "b"), ("###", "c"), ("####", "d")])

    def test_mellemrubrik_kan_kendes_fra_anden_fed_tekst(self) -> None:
        ud = afsnit(f"<ParagrafGruppe><Rubrica>{linea('Formål')}</Rubrica>{paragraf('§ 1.')}</ParagrafGruppe>")

        self.assertIn('<strong class="mellemrubrik">Formål</strong>\n\n### § 1.', ud)

    def test_liste_beholder_sine_egne_numre_og_indlejres(self) -> None:
        under = f"<Exitus><Index>{punkt('a)', exitus('dybt'))}</Index></Exitus>"
        liste = f"<Index>{punkt('1)', exitus('et'), under)}{punkt('2)', exitus('to'))}</Index>"

        ud = afsnit(paragraf("§ 2.", stk("Stk. 3.", f"<Exitus>{linea('Der gælder:')}{liste}</Exitus>")))

        self.assertIn('- <span class="nr" id="p2-stk3-nr1">1)</span> et\n\n    - <span class="nr" id="p2-stk3-nr1-lita">a)</span> dybt', ud)
        self.assertIn('\n\n- <span class="nr" id="p2-stk3-nr2">2)</span> to', ud)

    def test_interval_af_paragraffer_faar_et_anker_pr_naevnt_nummer(self) -> None:
        ud = afsnit(paragraf("§§ 3-5.") + paragraf("§§ 9 a-9 c."))

        self.assertIn('### §§ 3-5. { #p3 data-search-exclude }\n\n<span id="p5"></span>', ud)
        self.assertIn('### §§ 9 a-9 c. { #p9a data-search-exclude }\n\n<span id="p9c"></span>', ud)

    def test_tabel_bliver_html_med_sammenlagte_felter_fod_og_tabelnote(self) -> None:
        note = f"<Nota><Explicatus>*)</Explicatus>{exitus('brugsklart')}</Nota>"
        hoved = celle(f"<Exitus>{linea('VOC')}{note}</Exitus>", attributter='colspan="2" rowspan="2" align="left"')
        tabel = f"<Table><Rubrica>{linea('Grænser')}</Rubrica><Tr>{hoved}</Tr><Exitus>{linea('Fod')}</Exitus></Table>"

        ud = afsnit(f"<Exitus>{tabel}</Exitus>")

        self.assertIn(
            '<table><caption>Grænser</caption><tr><td colspan="2" rowspan="2">VOC <sup>&#42;)</sup> <small>&#91;brugsklart&#93;</small></td></tr>'
            '<tr><td colspan="2">Fod</td></tr></table>',
            ud,
        )

    def test_liste_i_tabelnote_og_tabelfod(self) -> None:
        liste = f"<Exitus><Index>{punkt('1)', exitus('et'))}</Index></Exitus>"
        note = f"<Nota><Explicatus>*)</Explicatus>{liste}</Nota>"
        hoved = celle(f"<Exitus>{linea('VOC')}{note}</Exitus>")

        ud = afsnit(f"<Exitus><Table><Tr>{hoved}</Tr>{liste}</Table></Exitus>")

        self.assertIn(
            "<table><tr><td>VOC <sup>&#42;)</sup> <small>&#91;1)<br>et&#93;</small></td></tr>"
            '<tr><td colspan="1">1)<br>et</td></tr></table>',
            ud,
        )

    def test_linjeskifttegn_bryder_linjen_i_tabeller_men_ikke_i_broedteksten(self) -> None:
        ud = afsnit(exitus("syg¬dom") + f"<Exitus><Table><Tr>{celle(exitus('75¬400'))}</Tr></Table></Exitus>")

        self.assertIn("syg¬dom", ud)
        self.assertIn("<td>75<br>400</td>", ud)

    def test_figurer_der_mangler_henviser_til_retsinformation_en_gang(self) -> None:
        figur = '<Image src="CK808_1_0.jpg"/>'
        vist = "<em>&#91;Figur ikke medtaget&#93;</em>"

        ud = afsnit(f"<Exitus>{figur}</Exitus><Exitus><Table><Tr>{celle(f'<Exitus>{figur}</Exitus>')}</Tr></Table></Exitus>")

        henvisning = f"Figurer er ikke medtaget. Se dem på [Retsinformation]({URL})."
        self.assertEqual(ud, f"{OVERSKRIFT}\n\n{henvisning}\n\n{vist}\n\n<table><tr><td>{vist}</td></tr></table>")
        self.assertNotIn("Figur", afsnit(exitus("a")))

    def test_bog_og_stk_uden_punktum_faar_nummer_i_ankeret(self) -> None:
        boeger = "".join(f"<Bog><Explicatus>{b}</Explicatus></Bog>" for b in ("Første bog.", "Bog 2"))

        ud = afsnit(boeger + paragraf("§ 3.", stk("Stk 1.", exitus("a"))))

        for anker in ("#bog1 ", "#bog2 ", 'id="p3-stk1"'):
            self.assertIn(anker, ud)

    def test_tabel_i_tabel(self) -> None:
        indre = f"<Table><Tr>{celle(exitus('inde'))}</Tr></Table>"

        ud = afsnit(f"<Exitus><Table><Tr>{celle(f'<Exitus>{indre}</Exitus>')}</Tr></Table></Exitus>")

        self.assertIn("<table><tr><td><table><tr><td>inde</td></tr></table></td></tr></table>", ud)

    def test_traktat_traktattabel_og_afslutning_viser_deres_tekst(self) -> None:
        def tabel(ord_: str) -> str:
            return f"<TraktatTabel><Exitus><Table><Tr>{celle(exitus(ord_))}</Tr></Table></Exitus></TraktatTabel>"

        traktat = f"<Traktat><TekstGruppe>{exitus('Artikel 1')}</TekstGruppe>{tabel('indlejret')}</Traktat>"

        ud = afsnit(traktat + tabel("alene") + f"<Afslutning>{exitus('Udfærdiget i Haag.')}</Afslutning>")

        self.assertEqual(ud.split("\n\n")[1:], [
            "Artikel 1",
            "<table><tr><td>indlejret</td></tr></table>",
            "<table><tr><td>alene</td></tr></table>",
            "Udfærdiget i Haag.",
        ])

    def test_fodnote_i_teksten_nummereres_og_staar_nederst(self) -> None:
        note = f"<Nota><Explicatus>1)</Explicatus>{exitus('Gennemfører direktivet.')}</Nota>"
        tabelnote = f"<Nota><Explicatus>2)</Explicatus><Exitus><Table><Tr>{celle(exitus('celle'))}</Tr></Table></Exitus></Nota>"

        ud = afsnit(f"<Exitus>{linea('Loven.')}{note}{linea('Mere.')}{tabelnote}</Exitus>")

        self.assertIn("Loven.[^n1] Mere.[^n2]", ud)
        self.assertTrue(ud.endswith("[^n1]: Gennemfører direktivet.\n\n[^n2]: <table><tr><td>celle</td></tr></table>"), ud)

    def test_tom_char_giver_et_mellemrum_mellem_ord_men_deler_ikke_ord(self) -> None:
        kursiv = '<Char formaChar="Italic">mindst en</Char><Char></Char><Char formaChar="Italic">gang om ugen</Char>'
        sager = {
            ("område", "inden for"): "område inden for",
            ("for ", "tiden"): "for tiden",
            ("for", " tiden"): "for tiden",
            ("stk. 4,", "2. pkt."): "stk. 4, 2. pkt.",
            ("ij", ", som"): "ij, som",
            ("(", "tal)"): "(tal)",
            ("udgår: »", "efter«"): "udgår: »efter«",
            ("kolonnen ”", "Prøvning”"): "kolonnen ”Prøvning”",
            ("sektoren", "«."): "sektoren«.",
            ("infundibul-i-", "formis"): "infundibul-i-formis",
            ("afvikling -", "kapitel"): "afvikling - kapitel",
            ("Claw back", "-klausul"): "Claw back-klausul",
            ("SKM2017.", "437."): "SKM2017.437.",
            ("S", "KTST"): "SKTST",
            ("SO", "2"): "SO2",
            ("NO", "x"): "NOx",
            ("dybgang d", "s"): "dybgang ds",
            ("Bilag", "2"): "Bilag 2",
            ("ARTIKEL", "1"): "ARTIKEL 1",
            ("§ 4", "a"): "§ 4 a",
            ("§ 10 a", "i"): "§ 10 a i",
            ("I", "EU"): "I EU",
        }
        for chars, vist in sager.items():
            with self.subTest(chars):
                self.assertEqual(afsnit(exitus_af(linea(chars[0], "", chars[1]))).split("\n\n")[1], vist)
        ud = afsnit(exitus_af(f"<Linea>{kursiv}</Linea>") + exitus_af('<Linea><Char>C</Char><Char></Char><Char formaChar="Subscript">0</Char></Linea>'))

        self.assertIn("<em>mindst en</em> <em>gang om ugen</em>", ud)
        self.assertIn("C<sub>0</sub>", ud)
        for efter, vist in {
            "e-fortrængningskrav": "<sub>2</sub>e-fortrængningskrav",
            "0": "<sub>2</sub>0",
            "er antallet": "<sub>2</sub> er antallet",
        }.items():
            with self.subTest(efter):
                xml = f'<Linea><Char formaChar="Subscript">2</Char><Char></Char><Char>{efter}</Char></Linea>'
                self.assertEqual(afsnit(exitus_af(xml)).split("\n\n")[1], vist)

    def test_fodnote_beholder_kildens_nummer_naar_det_afviger_fra_det_nye(self) -> None:
        stjerne = f"<Nota><Explicatus>*)</Explicatus>{exitus('Stjerne.')}</Nota>"
        en = f"<Nota><Explicatus>1)</Explicatus>{exitus('Et.')}</Nota>"
        tre = f"<Nota><Explicatus>(3)</Explicatus>{exitus('Tre.')}</Nota>"

        ud = afsnit(exitus_af(f"{linea('A')}{stjerne}{linea(' (se note 1)')}{en}{linea(' B')}{tre}"))

        self.assertTrue(ud.endswith("[^n1]: &#42;) Stjerne.\n\n[^n2]: 1) Et.\n\n[^n3]: Tre."), ud)

    def test_bilag_med_gentagne_paragraffer_faar_entydige_ankre(self) -> None:
        indhold = paragraf("§ 1.", stk("", exitus("a"))) + paragraf("§ 1.", stk("", exitus("b")))
        bilag = f"<Bilag><Explicatus>Bilag 1</Explicatus><BilagIndhold>{indhold}</BilagIndhold></Bilag>"

        ud = afsnit(paragraf("§ 1."), bilag + bilag)

        for anker in ("p1", "bilag1", "bilag1-p1", "bilag1-p1-x2", "bilag1-x2", "bilag1-x2-p1"):
            self.assertIn(f"{{ #{anker} data-search-exclude }}", ud)
        self.assertIn('<span id="bilag1-p1-x2-stk1"></span> b', ud)
        ankre = re.findall(r'\{ #([\w-]+)|id="([^"]+)"', ud)
        self.assertEqual(len(ankre), len(set(ankre)))

    def test_citeret_ny_tekst_er_et_citat_uden_overskrifter_og_ankre(self) -> None:
        ny = f"<Kapitel><Explicatus>Kapitel 2</Explicatus>{paragraf('§ 9.', stk('Stk. 2.', exitus('ny tekst')))}</Kapitel>"
        aendring = f"<AendringsNummer><Explicatus>1.</Explicatus><Aendring><AendringAktion><AendringNyTekst>{ny}</AendringNyTekst></AendringAktion></Aendring></AendringsNummer>"

        ud = afsnit(f"<AendringCentreretParagraf><Explicatus>§ 1</Explicatus>{aendring}</AendringCentreretParagraf>")

        self.assertIn('<span id="p1-nr1"><strong>1.</strong></span>', ud)
        citat = ud[ud.index("\n> ") :]
        self.assertIn("> <strong>Kapitel 2</strong>\n>\n> <strong>§ 9.</strong>\n>\n> <span><em>Stk. 2.</em></span> ny tekst", citat)
        self.assertNotIn("{ #", citat)
        self.assertNotIn("id=", citat)

    def test_tegn_med_betydning_i_markdown_og_html_undslippes(self) -> None:
        ud = afsnit(exitus("1. *a* [b](c) {d} | &lt;e&gt; &amp;amp;") + exitus("- f") + exitus("!!! g") + exitus("h\u00ad\u200bi\u00a0j"))

        self.assertEqual(ud.split("\n\n")[1:], [
            "1&#46; &#42;a&#42; &#91;b&#93;(c) &#123;d&#125; &#124; &lt;e&gt; &amp;amp;",
            "&#45; f",
            "&#33;!! g",
            "hi j",
        ])

    def test_ukendt_element_stopper_med_navn_og_dokument(self) -> None:
        ukendt = "<Trylleformular>bare tekst</Trylleformular>"
        i_felt = f"<Exitus><Table><Tr>{celle(ukendt)}</Tr></Table></Exitus>"
        for xml in (ukendt, f"<Exitus>{ukendt}</Exitus>", f"<Table>{ukendt}</Table>", i_felt, f"<Exitus><Linea><Char>{ukendt}</Char></Linea></Exitus>"):
            with self.subTest(xml), self.assertRaises(SystemExit) as fejl:
                afsnit(xml)
            self.assertIn("Trylleformular", str(fejl.exception))
            self.assertIn(ID, str(fejl.exception))

    def test_uden_tekst_og_for_lang_tekst_henviser_til_retsinformation(self) -> None:
        link = f"[Retsinformation]({URL})."
        sager = {
            f"Retsinformations XML har ingen tekst. Se dokumentet på {link}": afsnit_af("<Dokument><Meta/></Dokument>"),
            f"Teksten er ikke hentet. Læs den på {link}": afsnit_af(None),
            f"Teksten er for lang til at blive vist her. Læs den på {link}": afsnit(exitus("x" * 2_000_001)),
        }

        for besked, ud in sager.items():
            with self.subTest(besked):
                self.assertEqual(ud, f"{OVERSKRIFT}\n\n{besked}")
                self.assertFalse(lovtekst.er_vist(ud))


def kundgjort(**meta: str) -> tuple[str, str] | None:
    felter = {"AnnouncedIn": "Lovtidende A", "DiesSigni": "2023-03-07", "DiesEdicti": "2023-03-08", "Republished": "Nej", **meta}
    xml = f"<Dokument><Meta>{''.join(f'<{tag}>{v}</{tag}>' for tag, v in felter.items() if v)}</Meta></Dokument>"
    with tempfile.TemporaryDirectory() as mappe:
        fil = Path(mappe) / "t.xml.gz"
        fil.write_bytes(gzip.compress(xml.encode()))
        return lovtekst.kundgjort(fil)


class KundgjortTest(unittest.TestCase):
    def test_kundgoerelsesdagen_og_hvor(self) -> None:
        self.assertEqual(kundgjort(), ("2023-03-08", "Lovtidende A"))
        self.assertEqual(kundgjort(AnnouncedIn="Ministerialtidende", DiesEdicti="2023-03-07"), ("2023-03-07", "Ministerialtidende"))
        self.assertEqual(kundgjort(DiesEdicti="2023-04-06", Republished=""), ("2023-04-06", "Lovtidende A"))

    def test_upaalidelig_dag_vises_ikke(self) -> None:
        sager = [
            {"DiesSigni": "1967-05-18", "DiesEdicti": "2015-03-04"},
            {"DiesEdicti": "2023-03-06"},
            {"DiesEdicti": "2023-04-07"},
            {"Republished": "Ja"},
            {"AnnouncedIn": "Retsinformation"},
            {"AnnouncedIn": ""},
            {"DiesSigni": ""},
            {"DiesEdicti": ""},
        ]

        for meta in sager:
            with self.subTest(meta):
                self.assertIsNone(kundgjort(**meta))


def lovtekstdel(id: str) -> str:
    html = artikel(bygget(), f"dok/{id}")
    return html[html.index('<h2 id="tekst"') :]


class BygningTest(unittest.TestCase):
    def test_loven_viser_kapitler_og_paragraffer_i_raekkefoelge_og_kapitlerne_i_indholdsfortegnelsen(self) -> None:
        overskrifter = re.findall(r'<h[23] id="((?:kap|p)\w+)">\s*(?:§ |Kapitel )', lovtekstdel("lta-2022-341"))
        numre = [int(re.match(r"p(\d+)", a)[1]) for a in overskrifter if a.startswith("p")]

        self.assertEqual(overskrifter[:3], ["kap1", "p1", "p2"])
        self.assertEqual(numre, sorted(numre))
        self.assertIn("kap2", overskrifter)
        html = side(bygget(), "dok/lta-2022-341")
        menu = html[html.index("md-sidebar--secondary") : html.index("<article")]
        self.assertEqual([a for a in overskrifter if a.startswith("kap")], re.findall(r'href="#(kap[^"]+)"', menu))

    def test_faktaboksen_viser_kundgoerelsesdagen_naar_den_er_paalidelig(self) -> None:
        self.assertRegex(tekst(artikel(bygget(), "dok/lta-2014-1249")), r"Udstedt 25-11-2014 Kundgjort 28-11-2014 i Lovtidende A ")
        self.assertNotIn("Kundgjort", tekst(artikel(bygget(), "dok/lta-2022-341")))

    def test_anker_aabner_paragraffen(self) -> None:
        self.assertRegex(lovtekstdel("lta-2022-341"), r'<h3 id="p2">§ 2\.')

    def test_tabel_med_sammenlagte_felter_og_fodnote_med_link(self) -> None:
        html = lovtekstdel("lta-2015-1369")

        self.assertRegex(html, r'<td colspan="\d+"')
        maal = re.findall(r'class="footnote-ref" href="#([^"]+)"', html)
        self.assertTrue(maal)
        for id in maal:
            self.assertIn(f'<li id="{id}">', html)

    def test_aendringslov_viser_den_nye_tekst_som_citat(self) -> None:
        citater = re.findall(r"(?s)<blockquote>.*?</blockquote>", lovtekstdel("lta-2025-1641"))

        self.assertTrue(any("§ 144 a" in tekst(c) for c in citater))
        self.assertNotRegex("".join(citater), r"<h\d|id=\"p\d")

    def test_side_uden_tekst_siger_det(self) -> None:
        sager = {
            "lta-1938-247": "Retsinformations XML har ingen tekst. Se dokumentet på Retsinformation",
            "lta-2013-1604": "Teksten er ikke hentet. Læs den på Retsinformation",
        }
        for id, besked in sager.items():
            with self.subTest(id):
                html = lovtekstdel(id)
                self.assertIn(besked, tekst(html))
                self.assertIn(f'href="{dokumenter()[id]["kilder"][0].removesuffix("/xml")}"', html)

    def test_lovteksten_vises_bogstaveligt_og_er_ikke_i_soegeindekset(self) -> None:
        id = "lta-2014-1249"
        ond = "a *b* _c_ [d](e) {#f} # | &lt;script&gt; &amp;amp; `g` qzxord"
        vist = "a *b* _c_ [d](e) {#f} # | <script> &amp; `g` qzxord"
        tabel = f"<Table><Tr>{celle(exitus(ond))}</Tr></Table>"
        ny = f"<Aendring><AendringNyTekst><Exitus>{tabel}</Exitus></AendringNyTekst></Aendring>"
        liste = f"<Index>{punkt('1)', exitus(ond), f'<Exitus>{tabel}</Exitus>')}</Index>"
        note = f"<Nota><Explicatus>1)</Explicatus>{exitus(ond)}</Nota>"
        indhold = exitus(ond, "Tekstoverskrift") + f"<Exitus>{linea(ond)}{note}{tabel}{liste}</Exitus>" + ny
        xml = f"<Dokument><DokumentIndhold>{indhold}</DokumentIndhold></Dokument>"
        fil = f"intermediate/corpus/xml/{id.replace('-', '/', 1)}.xml.gz"

        resultat, ud = byg_aendret(lambda data: (data / fil).write_bytes(gzip.compress(xml.encode())))

        self.assertEqual(resultat.returncode, 0, resultat.stderr)
        html = artikel(ud, f"dok/{id}")
        html = html[html.index('<h2 id="tekst"') :]
        self.assertEqual(tekst(html).count(vist), 7)
        self.assertNotRegex(html, r"<script|<pre|<code")
        self.assertEqual(html.count("<table"), 3)
        self.assertNotIn("qzxord", str(soegeindeks(ud)))

    def test_strict_melder_links_ved_og_i_lovteksten_uanset_formen(self) -> None:
        former = {
            "link": "[x](link-vaek.md)",
            "anker": "[x](link.md#anker-vaek)",
            "definition": "[x][a^b]\n\n[a^b]: definition-vaek.md",
            "html": 'ord <a href="html-vaek.md">x</a>',
            "mellemrum": "[x](<mellemrum vaek.md>)",
            "billede": "![x](billede-vaek.png)",
            "ydre": "[a [x](https://eksempel.dk) b](ydre-vaek.md)",
            "note": "ord[^n1]\n\n[^n1]: [x](note-vaek.md)",
        }
        sider, uddrag = generate.saml(indlaes(FIXTURE))
        lov = f"dok/{LEJELOVEN}.md"
        sider[lov] = sider[lov].replace("## Fra registeret", "[x](register-vaek.md)\n\n## Fra registeret")
        for navn, form in former.items():
            sti = f"dok/{navn}.md"
            afsnit_, uddrag[sti] = lovtekst.uddrag(f"{OVERSKRIFT}\n\n{form}", sti)
            sider[sti] = f"# {navn}\n\n{afsnit_}\n"

        resultat, _ = self.byg_sider(sider, uddrag)

        self.assertNotEqual(resultat.returncode, 0)
        meldt = re.sub(r"\x1b\[[\d;]*m", "", resultat.stdout + resultat.stderr)
        self.assertIn("register-vaek.md", meldt)
        for navn in former:
            with self.subTest(navn):
                self.assertIn(f"dok/{navn}.md:", meldt)

    def test_to_sider_med_samme_filnavn_viser_hver_sin_lovtekst(self) -> None:
        sider, uddrag = generate.saml(indlaes(FIXTURE))
        for mappe in ("dok", "om"):
            sti = f"{mappe}/ens.md"
            afsnit_, uddrag[sti] = lovtekst.uddrag(f"{OVERSKRIFT}\n\nTeksten fra {mappe}.", sti)
            sider[sti] = f"# Ens\n\n{afsnit_}\n"

        resultat, ud = self.byg_sider(sider, uddrag)

        self.assertEqual(resultat.returncode, 0, resultat.stdout + resultat.stderr)
        for mappe in ("dok", "om"):
            self.assertIn(f"Teksten fra {mappe}.", tekst(artikel(ud, f"{mappe}/ens")))

    def byg_sider(self, sider: dict[str, str], uddrag: dict[str, str]) -> tuple[subprocess.CompletedProcess[str], Path]:
        ud = ny_mappe()
        generate.skriv(ud, sider, uddrag)
        kommando = [sys.executable, "-m", "zensical", "build", "--strict", "-f", str(ud / "zensical.toml")]
        return subprocess.run(kommando, check=False, cwd=ud, capture_output=True, text=True, timeout=120), ud


if __name__ == "__main__":
    unittest.main()
