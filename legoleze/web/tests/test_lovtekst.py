from __future__ import annotations

import contextlib
import gzip
import io
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from byg import (
    FIXTURE,
    WEB,
    artikel,
    byg,
    byg_aendret,
    bygget,
    dokumenter,
    ny_mappe,
    ret_linjer,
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


def exitus(tekst_: str, forma: str = "", ex: str = "") -> str:
    return f'<Exitus formaForma="{forma}" formaEx="{ex}">{linea(tekst_)}</Exitus>'


def rubrica(tekst_: str, forma: str = "Tekstoverskrift") -> str:
    return f'<TekstGruppe><Rubrica formaForma="{forma}">{linea(tekst_)}</Rubrica></TekstGruppe>'


def bilag(nummer: str, *indhold: str) -> str:
    return f"<Bilag><Explicatus>{nummer}</Explicatus><BilagIndhold>{''.join(indhold)}</BilagIndhold></Bilag>"


def overskrifter(ud: str) -> list[tuple[int, str]]:
    """Niveau og titel for hver overskrift under "Tekst"."""
    return [(len(m[1]), m[2]) for m in re.finditer(r"^(#+) (.*) \{", ud, re.MULTILINE)][1:]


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
        data = Data(Path(mappe), {"nodes": [], "edges": [], "huller": []}, katalog, {}, {}, [])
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

    def test_overskrifter_i_et_bilag_staar_under_bilagets_titel(self) -> None:
        indhold = exitus("Jurisdiktion", "Kapiteloverskrift") + paragraf("§ 1.") + rubrica("Omkostninger") + exitus("Gebyr", "Overskriftstekst2")

        ud = afsnit(paragraf("§ 1."), bilag("Bilag 1", indhold) + bilag("Bilag 2", paragraf("§ 1.")) + exitus("Efter", "Overskriftstekst1"))

        self.assertEqual(overskrifter(ud), [
            (3, "§ 1."), (2, "Bilag 1"), (3, "Jurisdiktion"), (4, "§ 1."), (3, "Omkostninger"), (4, "Gebyr"), (2, "Bilag 2"), (3, "§ 1."), (2, "Efter"),
        ])

    def test_kapitel_eller_artikel_og_dens_titel_bliver_en_overskrift(self) -> None:
        sager = {
            "rubrica og exitus": rubrica("Artikel 2") + exitus("Skatter", "Kapiteloverskrift"),
            "exitus og rubrica": exitus("Artikel 2", "Tekstoverskrift") + rubrica("Skatter"),
            "to rubrikker": rubrica("Artikel 2", "Kapiteloverskrift") + rubrica("Skatter"),
            "nummer uden overskriftsformat": exitus("Artikel 2", "Kapitelnummer") + exitus("Skatter", "Kapiteloverskrift"),
            "nummer, der ellers er et citat": exitus("Artikel 2", "Kapitelnummer").replace("Artikel", "»Artikel") + exitus("Skatter", "Kapiteloverskrift"),
            "tankestreg i titlen": rubrica("Artikel 2") + rubrica("– Skatter"),
            "tom linje imellem": rubrica("Artikel 2") + exitus("") + exitus("Skatter", "Kapiteloverskrift"),
        }
        for navn, xml in sager.items():
            with self.subTest(navn):
                ud = afsnit(xml + exitus("Brødtekst."))
                self.assertEqual(ud.split("\n\n")[1:], [f"## {'»' * ('citat' in navn)}Artikel 2 – Skatter {{ #artikel-2 data-search-exclude }}", "Brødtekst."])
        for nummer in ("KAPITEL IV", "Kapitel 1 a", "Artikel 107p", "ARTIKEL XI."):
            with self.subTest(nummer):
                self.assertEqual(overskrifter(afsnit(rubrica(nummer) + rubrica("Titel"))), [(2, f"{nummer} – Titel")])

    def test_titlen_faar_nummerets_niveau(self) -> None:
        ud = afsnit(exitus("Kapitel 1", "Overskriftstekst1") + exitus("Regler", "Overskriftstekst2") + exitus("Artikel 1", "Overskriftstekst2") + exitus("Emne", "Overskriftstekst1"))

        self.assertEqual(overskrifter(ud), [(2, "Kapitel 1 – Regler"), (3, "Artikel 1 – Emne")])

    def test_nummer_uden_egen_titel_lige_efter_staar_alene(self) -> None:
        artikel_1 = rubrica("Artikel 1")
        sager = {
            "nyt nummer": (rubrica("Kapitel 1") + artikel_1, [(2, "Kapitel 1"), (2, "Artikel 1")]),
            "nummereret afsnit": (rubrica("Kapitel 1") + rubrica("1.1 Baggrund"), [(2, "Kapitel 1"), (3, "1.1 Baggrund")]),
            "brødtekst imellem": (artikel_1 + exitus("Brødtekst.") + rubrica("Titel"), [(2, "Artikel 1"), (2, "Titel")]),
            "figur imellem": (artikel_1 + '<Exitus><Image src="a.jpg"/></Exitus>' + rubrica("Titel"), [(2, "Artikel 1"), (2, "Titel")]),
            "nyt bilag": (artikel_1 + bilag("Bilag 1", rubrica("Titel")), [(2, "Artikel 1"), (2, "Bilag 1"), (3, "Titel")]),
        }
        for navn, (xml, vist) in sager.items():
            with self.subTest(navn):
                self.assertEqual(overskrifter(afsnit(xml)), vist)
        i_tabel = afsnit(f"<Table><Tr>{celle(exitus('Artikel 1'), exitus('Titel', 'Tekstoverskrift'))}</Tr></Table>")
        self.assertIn("<td>Artikel 1<br>Titel</td>", i_tabel)

    def test_nummerlinje_uden_overskriftsformat_bliver_overskrift_med_anker(self) -> None:
        sager = {
            "Overskriftsnummer": exitus("Artikel 2.", "Overskriftsnummer2") + exitus("Skatter", "Overskriftsnummer2"),
            "Kapitelnummer": exitus("Artikel 2.", "Kapitelnummer") + exitus("Skatter", "Kapitelnummer"),
            "centreret": exitus("Artikel 2.", ex="Center") + exitus("Skatter", ex="Center"),
            "uden format": exitus("Artikel 2.") + exitus("Skatter"),
        }
        note = f"<Nota><Explicatus>1)</Explicatus>{exitus('Note.')}</Nota>"
        self.assertIn("## Artikel 2 [^n1] – Skatter { #artikel-2 ", afsnit(exitus_af(linea("Artikel 2") + note) + exitus("Skatter")))
        for navn, xml in sager.items():
            with self.subTest(navn):
                ud = afsnit(xml + exitus("Brødtekst."))
                self.assertRegex(ud, r"\n#+ Artikel 2\. – Skatter \{ #artikel-2 data-search-exclude \}\n\nBrødtekst\.$")
        for nummer in ("AFSNIT II", "DEL A", "Afdeling 3", "ARTICLE 5.", "UNDERAFSNIT B"):
            with self.subTest(nummer):
                self.assertEqual(overskrifter(afsnit(exitus(nummer, "Afsnitsnummer") + exitus("Brødtekst."))), [(2, nummer)])

    def test_nummerlinjer_uden_niveau_indlejres_efter_deres_ord_og_ankre_hoerer_til_bilaget(self) -> None:
        linjer = ["AFSNIT I", "KAPITEL 1", "Artikel 1", "Artikel 2", "KAPITEL 2", "Artikel 3"]
        indhold = "".join(exitus(t, ex="Center") + exitus("Brødtekst.") for t in linjer)

        ud = afsnit(exitus("Artikel 1"), bilag("Bilag 1", indhold) + bilag("Bilag 2", exitus("Artikel 1")))

        self.assertEqual(overskrifter(ud)[:8], [
            (2, "Artikel 1"), (2, "Bilag 1"), (3, "AFSNIT I"), (4, "KAPITEL 1"), (5, "Artikel 1"), (5, "Artikel 2"), (4, "KAPITEL 2"), (5, "Artikel 3"),
        ])
        for anker in ("artikel-1", "bilag1-artikel-1", "bilag1-kapitel-2", "bilag2-artikel-1"):
            self.assertIn(f"{{ #{anker} data-search-exclude }}", ud)

    def test_nummerlinje_i_en_liste_et_citat_eller_foer_broedtekst_faar_ingen_overskrift_eller_titel(self) -> None:
        ny = f"<Aendring><AendringNyTekst>{exitus('Artikel 5', 'Overskriftsnummer2', 'Center')}</AendringNyTekst></Aendring>"
        for navn, xml in {
            "liste": f"<Index>{punkt('1)', exitus('Artikel 5.'))}{punkt('2)', exitus('Artikel 6.'))}</Index>",
            "rubrica i en liste": f"<Index>{punkt('1)', rubrica('Artikel 5.', ''))}</Index>",
            "ny tekst": ny,
            "anførselstegn": exitus("»Artikel 5", ex="Center"),
            "del af en sætning": exitus("artikel 14") + exitus("Artikel 15,"),
            "ord uden nummer": exitus("Afdelinger") + exitus("Del af"),
        }.items():
            with self.subTest(navn):
                self.assertNotIn("{ #", afsnit(xml).removeprefix(OVERSKRIFT))
        for tekst_ in (
            "Den gælder.", "1. Den gælder", "Stk. 2. …", "I denne aftale forstås ved:", "I dette direktiv forstås ved", "Unionen er en juridisk person.«",
            "De kontraherende stater kan tiltræde denne overenskomst ved", "De kompetente myndigheder i de to stater skal", "Denne konvention finder anvendelse",
            "Med henblik på anvendelsen af denne konvention", "Det i henhold til artikel 52 nedsatte udvalg har ligeledes til opgave",
        ):
            with self.subTest(tekst_):
                self.assertEqual(overskrifter(afsnit(exitus("Artikel 5", ex="Center") + exitus(tekst_, ex="Center"))), [(2, "Artikel 5")])
        for titel in ("Den lovgivning som overenskomsten finder anvendelse på", "Den valuta, som anvendes", "Generelle kriterier for CIU'er", "Borgeren skal medvirke"):
            with self.subTest(titel):
                self.assertEqual(overskrifter(afsnit(exitus("Artikel 5", ex="Center") + exitus(titel, ex="Center"))), [(2, f"Artikel 5 – {titel}")])

    def test_hel_linje_i_fed_eller_kursiv_er_nummerets_titel_trods_punktum_citat_og_laengde(self) -> None:
        def char(tekst_: str, format_: str) -> str:
            return f'<Char formaChar="{format_}">{tekst_}</Char>'

        langt = "Foranstaltninger" + " og tilsyn" * 20
        for titel, format_, tag in (
            ("Forbud mod forskelsbehandling.", "Italic", "em"), ("For alle virksomheder:", "Bold", "strong"), ("»Caching«", "Bold", "strong"), (langt, "Italic", "em"),
        ):
            with self.subTest(titel):
                ud = afsnit(exitus("Artikel 8.") + exitus_af(f"<Linea>{char(titel, format_)}</Linea>"))
                self.assertEqual(overskrifter(ud), [(2, f"Artikel 8. – <{tag}>{titel}</{tag}>")])
        for navn, linje in {
            "kun første ord": char("Forbud", "Italic") + char(" gælder ikke.", ""),
            "fed og kursiv hver for sig": char("Forbud", "Italic") + char(" gælder ikke.", "Bold"),
            "enhed": char("RM.", "Italic"),
            "fortsætter": char("PLACERING AF MATERIEL,", "Bold"),
            "citat": char("»Caching«", ""),
            "lang": char(langt, ""),
            "kun en fodnote": f"<Nota><Explicatus>1)</Explicatus>{exitus('Forbud mod forskelsbehandling.')}</Nota>",
        }.items():
            with self.subTest(navn):
                self.assertEqual(overskrifter(afsnit(exitus("Artikel 8.") + exitus_af(f"<Linea>{linje}</Linea>"))), [(2, "Artikel 8.")])

    def test_overskriftsnummer_er_en_overskrift_undtagen_underskrift_titelblad_og_saetninger(self) -> None:
        under = exitus("1.", "Overskriftsnummer1").replace("</Linea>", f"</Linea>{linea('Forhold')}")

        ud = afsnit(under + exitus("1.1.", "Overskriftsnummer1") + exitus("Prøvetid", "Overskriftstekst2") + exitus("Til nr. 2", "Overskriftsnummer1"))

        self.assertEqual(overskrifter(ud), [(2, "1. Forhold"), (3, "1.1. Prøvetid"), (2, "Til nr. 2")])
        self.assertIn("## 1. Forhold { #nr-1 data-search-exclude }", ud)
        self.assertIn("### 1.1. Prøvetid { #nr-1-1 data-search-exclude }", ud)
        for tekst_ in ("…", "[navn udeladt]", "(modul G)", "af 6. maj 2024", "På klagenævnets vegne", "Kopi til:", "Redegørelsen skal indeholde:",
                       "»§ 7. Arbejdstid", "4.2", "1.3. " + "Alle journaler skal være læselige. " * 4,
                       "8.2. De tekniske krav, der indgår i den danske Radiogrænseflade nr. 00 032, skal overholdes.",
                       "1. A 16,1 som midlertidig tavle skal se ud som vist i figur 1."):
            with self.subTest(tekst_):
                self.assertEqual(overskrifter(afsnit(exitus(tekst_, "Overskriftsnummer1") + exitus("Brødtekst."))), [])
        for tekst_ in ("5.1 Markedsføring skal være saglig.", "7. Markedsføring på internettet.", "4.1 Hændelser, der skal indberettes:"):
            with self.subTest(tekst_):
                self.assertEqual(overskrifter(afsnit(exitus(tekst_, "Overskriftsnummer1") + exitus("Brødtekst."))), [(3 if "." in tekst_.split()[0][:-1] else 2, tekst_)])
        for forma in ("TabelOverskrift", "Kapitelnummer"):
            self.assertEqual(overskrifter(afsnit(exitus("§ 33, stk. 1:", forma))), [])

    def test_bemaerkninger_til_numre_staar_under_deres_paragraf(self) -> None:
        linjer = [("Bemærkninger", "Overskriftstekst1"), ("Til § 1", "Overskriftstekst3"), ("Til nr. 1", "Overskriftsnummer2"), ("Til nr. 2", "Overskriftsnummer2"),
                  ("Til § 2", "Overskriftstekst3"), ("Til nr. 1", "Overskriftsnummer2")]

        ud = afsnit("".join(exitus(t, forma) for t, forma in linjer))

        self.assertEqual([n for n, _ in overskrifter(ud)], [2, 3, 4, 4, 3, 4])

    def test_paragraflinje_i_et_bilag_faar_overskrift_og_bilagets_anker(self) -> None:
        linjer = exitus("KAPITEL 1", ex="Center") + exitus("§ 1", "CParagrafnummer") + exitus("Stk. 1. Enhver.") + exitus("§ 13 b.", ex="Center")

        ud = afsnit(paragraf("§ 1.") + exitus("§ 2."), bilag("Bilag 1", linjer, exitus("”§ 4. […]"), exitus("§ 5,")))

        self.assertEqual(overskrifter(ud), [(3, "§ 1."), (2, "Bilag 1"), (3, "KAPITEL 1"), (4, "§ 1"), (4, "§ 13 b.")])
        self.assertIn("{ #bilag1-p1 data-search-exclude }\n\nStk. 1. Enhver.", ud)
        self.assertIn("{ #bilag1-p13b data-search-exclude }", ud)

    def test_paragraffer_i_en_tabel_med_en_kolonne_bliver_overskrifter(self) -> None:
        def tabel(*celler: str) -> str:
            return f"<Exitus><Table>{''.join(f'<Tr>{celle(c)}</Tr>' for c in celler)}</Table></Exitus>"

        en = tabel(exitus("Kapitel I"), exitus(""), exitus("§ 1.", ex="Center"), exitus("Stk. 1. Den.") + exitus("Stk. 2. Er."), exitus("§ 2."))

        self.assertEqual(afsnit(en).split("\n\n")[1:], [
            "## Kapitel I { #kapitel-i data-search-exclude }",
            "### § 1. { #p1 data-search-exclude }",
            "Stk. 1. Den.",
            "Stk. 2. Er.",
            "### § 2. { #p2 data-search-exclude }",
        ])
        to_kolonner = f"<Exitus><Table><Tr>{celle(exitus('§ 1.'))}{celle(exitus('Bøde'))}</Tr></Table></Exitus>"
        liste = tabel(f"<Exitus><Index>{punkt('1)', exitus('§ 1.'))}</Index></Exitus>")
        note = tabel(exitus_af(f"{linea('§ 7, stk. 1')}<Nota><Explicatus>1)</Explicatus>{exitus('§ 1.')}</Nota>") + exitus("Bøde"))
        for navn, xml in {"to kolonner": to_kolonner, "citat i en vejledning": tabel(exitus("§ 5"), exitus("Personer kan.")), "liste": liste, "note": note}.items():
            with self.subTest(navn):
                ud = afsnit(xml)
                self.assertRegex(ud, r"<table><tr><td>(1\) )?§ ")
                self.assertEqual(overskrifter(ud), [])

    def test_nummeret_bestemmer_niveauet_uanset_rubrica_eller_exitus(self) -> None:
        numre = [rubrica("1. A"), exitus("1.1. B", "Overskriftstekst1"), exitus("1.1.1 C", "Tekstoverskrift"), rubrica("1.2. D"), exitus("2. E", "Kapiteloverskrift")]

        self.assertEqual(overskrifter(afsnit("".join(numre))), [(2, "1. A"), (3, "1.1. B"), (4, "1.1.1 C"), (3, "1.2. D"), (2, "2. E")])
        self.assertEqual([n for n, _ in overskrifter(afsnit(bilag("Bilag 1", *numre)))], [2, 3, 4, 5, 4, 3])

    def test_underafsnit_staar_under_sit_nummer_og_datoer_er_ikke_numre(self) -> None:
        ud = afsnit("".join(exitus(t, "Overskriftstekst" + n) for t, n in (("A", "1"), ("1. B", "2"), ("1.1 C", "2"), ("1.1.2008 D", "1"), ("2.500 E", "1"))))

        self.assertEqual(overskrifter(ud), [(2, "A"), (3, "1. B"), (4, "1.1 C"), (2, "1.1.2008 D"), (2, "2.500 E")])

    def test_unummereret_overskrift_i_nummerets_format_staar_paa_nummerets_niveau(self) -> None:
        ud = afsnit("".join(rubrica(t) for t in ("3 A", "3.1 B", "Hydrologi", "3.1.1 C", "3.2 D", "Kapitel 2: E", "4.1 F", "Til § 1")))

        self.assertEqual(overskrifter(ud), [
            (2, "3 A"), (3, "3.1 B"), (3, "Hydrologi"), (4, "3.1.1 C"), (3, "3.2 D"), (2, "Kapitel 2: E"), (3, "4.1 F"), (2, "Til § 1"),
        ])

    def test_aendringsloves_bestemmelser_faar_en_overskrift_foer_den_foerste(self) -> None:
        def ikraft(tekst_: str, nummer: str) -> str:
            return f"<Ikraft>{exitus(tekst_)}<IkraftCentreretParagraf><Explicatus>{nummer}</Explicatus></IkraftCentreretParagraf></Ikraft>"

        kapitel = f"<Kapitel><Explicatus>Kapitel 1</Explicatus>{paragraf('§ 11.')}</Kapitel>"
        love = "Ikrafttrædelses- og overgangsbestemmelser i ændringslove"

        ud = afsnit(kapitel + ikraft("Lov nr. 560 af 24. juni 2005 indeholder:", "§ 6") + ikraft("Lov nr. 1336 indeholder:", "§ 13"))

        self.assertEqual(overskrifter(ud), [(2, "Kapitel 1"), (3, "§ 11."), (2, love), (3, "§ 6"), (3, "§ 13")])
        for anker in ("ikraft", "ikraft1-p6", "ikraft2-p13"):
            self.assertIn(f"{{ #{anker} data-search-exclude }}", ud)
        self.assertIn(f"## {love} {{ #ikraft data-search-exclude }}\n\nLov nr. 560", ud)
        uden_punktum = afsnit(kapitel + ikraft("Lov nr 278 af 6. maj 1993 indeholder:", "§ 3"))
        self.assertEqual(overskrifter(uden_punktum), [(2, "Kapitel 1"), (3, "§ 11."), (2, love), (3, "§ 3")])
        anordning = afsnit(ikraft("Kongelig anordning nr. 573 af 9. august 1990 indeholder:", "§ 2"))
        self.assertEqual(overskrifter(anordning)[0], (2, "Ikrafttrædelses- og overgangsbestemmelser i ændringsanordninger"))
        self.assertEqual(overskrifter(afsnit(f"<Ikraft>{exitus('1) Matrikul træder i Kraft den 1. Jan. 1844.')}</Ikraft>")), [])
        ny = f"<Aendring><AendringNyTekst>{ikraft('Lov nr. 5 indeholder:', '§ 2')}</AendringNyTekst></Aendring>"
        efter_citat = afsnit(ny + ikraft("Lov nr. 6 indeholder:", "§ 3"))
        self.assertIn(f"\n## {love} {{ #ikraft data-search-exclude }}\n\nLov nr. 6", efter_citat)
        self.assertNotIn("> #", efter_citat)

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
            "<table><tr><td>VOC <sup>&#42;)</sup> <small>&#91;1) et&#93;</small></td></tr>"
            '<tr><td colspan="1">1) et</td></tr></table>',
            ud,
        )

    def test_linjeskifttegn_er_orddeling_mellem_smaa_bogstaver_og_ellers_et_linjeskift(self) -> None:
        sager = {
            "opholdskom¬mune": "opholdskommune",
            "epi¬¬genetisk syg¬dom¬men": "epigenetisk sygdommen",
            "påvirkes på¬den baggrund": "påvirkes på den baggrund",
            "de nye¬skærpede regler": "de nye skærpede regler",
            "etagearealet for¬datacentrets computerrum": "etagearealet for datacentrets computerrum",
            "og¬så der¬for efter¬som uden¬for lige¬som in¬den si¬den": "også derfor eftersom udenfor ligesom inden siden",
            "nye¬ste skal¬len for¬hold": "nyeste skallen forhold",
            "m.v.¬¬Stk. 2.": "m.v.<br><br>Stk. 2.",
            "¬Hvis": "Hvis",
        }
        for tekst_, vist in sager.items():
            with self.subTest(tekst_):
                self.assertEqual(afsnit(exitus(tekst_)).split("\n\n")[1], vist)
        self.assertIn("<td>75<br>400</td>", afsnit(f"<Exitus><Table><Tr>{celle(exitus('75¬400'))}</Tr></Table></Exitus>"))
        self.assertEqual(overskrifter(afsnit(rubrica("Ad nr. 4¬Forslaget"))), [(2, "Ad nr. 4 Forslaget")])

    def test_intet_mellemrum_foer_tegn_efter_et_notetegn(self) -> None:
        note = f"<Nota><Explicatus>1)</Explicatus>{exitus('Note.')}</Nota>"
        kursiv = '<Linea><Char formaChar="Italic">, som</Char></Linea>'
        for efter, vist in {linea("."): ".", linea(" ), og"): "), og", linea("] a"): "&#93; a", kursiv: "<em>, som</em>", linea("som"): " som", linea("..."): " ..."}.items():
            with self.subTest(efter):
                self.assertEqual(afsnit(exitus_af(linea("Loven") + note + efter)).split("\n\n")[1], f"Loven[^n1]{vist}")
        i_tabel = afsnit(f"<Table><Tr>{celle(exitus_af(linea('Loven') + note + linea('.')))}</Tr></Table>")
        self.assertIn("<small>&#91;Note.&#93;</small>.</td>", i_tabel)

    def test_tomme_tabeller_og_raekker_udelades_og_rowspan_foelger_med(self) -> None:
        tom, spaend = celle(exitus("")), 'rowspan="3"'
        tabel = f"<Table><Tr>{tom}{tom}</Tr><Tr>{celle(exitus('a'), attributter=spaend)}{celle(exitus('b'))}</Tr><Tr>{tom}</Tr><Tr>{celle(exitus('c'))}</Tr></Table>"

        self.assertEqual(afsnit(tabel).split("\n\n")[1], '<table><tr><td rowspan="2">a</td><td>b</td></tr><tr><td>c</td></tr></table>')
        self.assertEqual(afsnit(exitus("a") + f"<Table><Tr>{tom}</Tr></Table><Exitus><Table><Tr><Td {spaend}/></Tr></Table></Exitus>" + exitus("b")).split("\n\n")[1:], ["a", "b"])
        tom_med_spaend = f"<Table><Tr><Td {spaend}/><Td/></Tr><Tr>{celle(exitus('b'))}</Tr></Table>"
        self.assertIn('<tr><td rowspan="3"></td><td></td></tr><tr><td>b</td></tr>', afsnit(tom_med_spaend))
        tom_til_sidst = f"<Table><Tr>{celle(exitus('a'))}</Tr><Tr><Td {spaend}/></Tr><Tr><Td/></Tr><Tr><Td/></Tr></Table>"
        self.assertEqual(afsnit(tom_til_sidst).split("\n\n")[1], "<table><tr><td>a</td></tr></table>")
        figur = f"<Table><Tr>{celle('<Exitus><Image/></Exitus>')}</Tr></Table>"
        self.assertIn("<table><tr><td><em>&#91;Figur", afsnit(figur))

    def test_listemaerke_i_en_celle_staar_paa_linje_med_sin_tekst(self) -> None:
        under = f"<Exitus><Index>{punkt('i)', exitus('dybt'))}</Index></Exitus>"
        liste = f"<Exitus><Index>{punkt('a)', exitus('et'), under)}{punkt('b)', exitus(''), exitus('to'))}</Index></Exitus>"

        self.assertIn("<td>a) et<br>i) dybt<br>b) to</td>", afsnit(f"<Table><Tr>{celle(liste)}</Tr></Table>"))

    def test_titelblad_i_flere_rubrikker_bliver_en_overskrift(self) -> None:
        titelblad = ["AFTALE", "MELLEM", "KONGERIGET DANMARKS REGERING OG", "GEORGIENS REGERING", "TIL UNDGÅELSE AF DOBBELTBESKATNING"]

        self.assertEqual(overskrifter(afsnit("".join(map(rubrica, titelblad)) + rubrica("Præambel"))), [(2, " ".join(titelblad)), (2, "Præambel")])
        self.assertEqual(overskrifter(afsnit(rubrica("KONVENTION") + rubrica("om et råd."))), [(2, "KONVENTION om et råd.")])
        self.assertEqual(overskrifter(afsnit(exitus("DIREKTIV", "Overskriftstekst1") + exitus("af 20. maj 1975", "Overskriftstekst1"))), [(2, "DIREKTIV af 20. maj 1975")])
        for linjer in (["For Danmarks regering", "Kristian Jensen", "For Georgiens regering"], ["Hvad loven lægger op til", "Introduktion"],
                       ["Instrumenter", "instrumenter, som opfylder kriterierne"]):
            with self.subTest(linjer):
                self.assertEqual(overskrifter(afsnit("".join(map(rubrica, linjer)))), [(2, linje) for linje in linjer])
        self.assertEqual(len(overskrifter(afsnit(rubrica("AFTALE") + exitus("Brødtekst.") + rubrica("om et råd")))), 2)

    def test_underskrifter_fra_metadata_staar_foer_bilagene(self) -> None:
        def dokument(meta: str, foer: str = "") -> list[str]:
            gruppe = f"<UnderskriftGruppe><UnderskriftStedDato/><Segl>{linea('Under Vor Kongelige Hånd og Segl')}</Segl><Underskriver/></UnderskriftGruppe>"
            xml = f"<Dokument><Meta><DiesSigni>2022-10-09</DiesSigni>{meta}</Meta><DokumentIndhold>{exitus('Loven.')}{foer}</DokumentIndhold>{gruppe}{bilag('Bilag 1')}</Dokument>"
            return afsnit_af(xml).split("\n\n")[2:]

        segl, bilag_1 = "Under Vor Kongelige Hånd og Segl", "## Bilag 1 { #bilag1 data-search-exclude }"
        sign, subsign = '<Signature REFid="sign">{}</Signature>', '<Signature REFid="subsign">{}</Signature>'
        sted = "<PlaceOfSignature>Givet på Amalienborg</PlaceOfSignature>"

        self.assertEqual(
            dokument(subsign.format("P.M.V.\\nE.B.\\nJens *Møller*\\Kontorchef") + sign.format("MARGRETHE R.") + sted),
            ["Givet på Amalienborg, den 9. oktober 2022", segl, "MARGRETHE R.", "P.M.V.<br>E.B.<br>Jens &#42;Møller&#42;<br>Kontorchef", bilag_1],
        )
        self.assertEqual(dokument(sign.format("x") + subsign.format(" ") + "<PlaceOfSignature>x</PlaceOfSignature>"), ["Den 9. oktober 2022", segl, bilag_1])
        self.assertEqual(dokument(sign.format("Rigsadvokaten") + subsign.format("Rigsadvokaten"))[2:], ["Rigsadvokaten", bilag_1])
        ny = f"<Aendring><AendringNyTekst><UnderskriftGruppe>{exitus('Ny tekst')}</UnderskriftGruppe></AendringNyTekst></Aendring>"
        self.assertEqual(dokument(sign.format("Bo Bo"), ny), ["> Ny tekst", "Den 9. oktober 2022", segl, "Bo Bo", bilag_1])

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
            "## Artikel 1 { #artikel-1 data-search-exclude }",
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
            ("ARTIKEL", "1"): "## ARTIKEL 1 { #artikel-1 data-search-exclude }",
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
        tom_raekke = f"<Table><Tr><Trylleformular/></Tr><Tr>{celle(exitus('b'))}</Tr></Table>"
        for xml in (ukendt, f"<Exitus>{ukendt}</Exitus>", f"<Table>{ukendt}</Table>", i_felt, tom_raekke, f"<Exitus><Linea><Char>{ukendt}</Char></Linea></Exitus>"):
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


def kundgjort(bekendtgjort: str = "20230308", **meta: str) -> tuple[str, str] | None:
    felter = {"AnnouncedIn": "Lovtidende A", "DiesSigni": "2023-03-07", "DiesEdicti": "2023-03-08", "Republished": "Nej", **meta}
    xml = f"<Dokument><Meta>{''.join(f'<{tag}>{v}</{tag}>' for tag, v in felter.items() if v)}</Meta></Dokument>"
    with tempfile.TemporaryDirectory() as mappe:
        fil = Path(mappe) / "t.xml.gz"
        fil.write_bytes(gzip.compress(xml.encode()))
        return lovtekst.kundgjort(fil, bekendtgjort)


class KundgjortTest(unittest.TestCase):
    def test_kundgoerelsesdagen_og_hvor(self) -> None:
        self.assertEqual(kundgjort(), ("2023-03-08", "Lovtidende A"))
        self.assertEqual(kundgjort(AnnouncedIn="Ministerialtidende", DiesEdicti="2023-03-07"), ("2023-03-07", "Ministerialtidende"))
        self.assertEqual(kundgjort(DiesSigni="2023-03-06", DiesEdicti="2023-03-06", Republished=""), ("2023-03-06", "Lovtidende A"))
        self.assertEqual(kundgjort(bekendtgjort="20100322", DiesSigni="2009-09-07", DiesEdicti="2010-03-21"), ("2010-03-21", "Lovtidende A"))
        self.assertEqual(kundgjort(DiesSigni=""), ("2023-03-08", "Lovtidende A"))

    def test_upaalidelig_dag_vises_ikke(self) -> None:
        sager = [
            {"bekendtgjort": "19670526", "DiesSigni": "1967-05-18", "DiesEdicti": "2015-03-04"},
            {"bekendtgjort": "20241116", "DiesSigni": "1984-02-22", "DiesEdicti": "2024-11-15"},
            {"bekendtgjort": ""},
            {"bekendtgjort": "abc"},
            {"bekendtgjort": "20230399"},
            {"bekendtgjort": 20230308},
            {"DiesEdicti": "2023-03-06"},
            {"DiesEdicti": "2023-03-05"},
            {"DiesEdicti": "2023-03-09"},
            {"DiesEdicti": "2023-03-10"},
            {"Republished": "Ja"},
            {"AnnouncedIn": "Retsinformation"},
            {"AnnouncedIn": ""},
            {"DiesEdicti": ""},
        ]

        for meta in sager:
            with self.subTest(meta):
                self.assertIsNone(kundgjort(**meta))

    def test_siden_viser_kun_dagen_naar_eksporten_har_den_samme(self) -> None:
        data = ny_mappe() / "data"
        shutil.copytree(FIXTURE, data)

        def ret_xml(id: str, tag: str, dag: str) -> None:
            fil = data / f"intermediate/corpus/xml/lta/{id.removeprefix('lta-')}.xml.gz"
            xml, antal = re.subn(rf"(<{tag}>)[^<]*", rf"\g<1>{dag}", gzip.decompress(fil.read_bytes()).decode())
            self.assertEqual(antal, 1)
            fil.write_bytes(gzip.compress(xml.encode()))

        ret_xml("lta-2015-1369", "DiesSigni", "2015-08-25")
        ret_xml("lta-2022-341", "DiesEdicti", "2022-03-23")
        eksport = {"B20150136905": "20151203", "A20250164130": "20251215", "A20220034130": "", "B19380024705": "abc"}
        ret_linjer(data / "intermediate/corpus/eksport/lta.jsonl", lambda p: p.update({"BekendtgørelsesDato": eksport.get(p["ACCN"], p["BekendtgørelsesDato"])}))
        sider, _ = generate.saml(indlaes(data))

        sager = {
            "ens dage": ("lta-2014-1249", ["28-11-2014 i Lovtidende A"]),
            "længe efter underskriften": ("lta-2015-1369", ["03-12-2015 i Lovtidende A"]),
            "genudgivelse": ("lta-2025-1641", []),
            "uden dag i eksporten": ("lta-2022-341", []),
            "ulæselig dag i eksporten": ("lta-1938-247", []),
        }
        for navn, (id, dage) in sager.items():
            with self.subTest(navn):
                self.assertEqual(re.findall(r"\| Kundgjort \| (.*) \|", sider[f"dok/{id}.md"]), dage)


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

    def test_build_sh_kender_ankrene_i_et_uddrag_og_stopper_ved_et_doedt_link(self) -> None:
        rod = ny_mappe()
        web, ud, lov = rod / "web", rod / "ud", f"dok/{LEJELOVEN}.md"
        shutil.copytree(WEB, web, ignore=shutil.ignore_patterns(".venv", "build", "tests"))
        (web / ".venv").symlink_to(WEB / ".venv")
        (rod / "dk-regulering").symlink_to(WEB.parent / "dk-regulering")
        link = web / "assets/link.md"
        link.write_text(f"# Link\n\n[paragraf]({lov}#p2) [stykke]({lov}#p2-stk1)\n", encoding="utf-8")

        resultat = byg(FIXTURE, ud, web)

        self.assertEqual(resultat.returncode, 0, resultat.stdout + resultat.stderr)
        self.assertNotIn("#p2 ", (ud / "docs" / lov).read_text(encoding="utf-8"))
        for anker in ("p2", "p2-stk1"):
            self.assertIn(f'id="{anker}"', side(ud, f"dok/{LEJELOVEN}"))
            self.assertIn(f'href="../dok/{LEJELOVEN}/#{anker}"', artikel(ud, "link"))

        with link.open("a", encoding="utf-8") as fh:
            fh.write(f"\n[væk]({lov}#p2-vaek)\n")
        resultat = byg(FIXTURE, ud, web)

        self.assertNotEqual(resultat.returncode, 0)
        self.assertRegex(re.sub(r"\x1b\[[\d;]*m", "", resultat.stdout + resultat.stderr), r"link\.md:5:")

    def test_ny_lovtekst_vises_naar_der_bygges_igen_med_cachen(self) -> None:
        rod = ny_mappe()
        data, ud = rod / "data", rod / "ud"
        shutil.copytree(FIXTURE, data)
        fil, side_ = data / "intermediate/corpus/xml/lta/2014-1249.xml.gz", ud / "docs/dok/lta-2014-1249.md"

        def byg_med(ord_: str) -> tuple[str, str]:
            fil.write_bytes(gzip.compress(f"<Dokument><DokumentIndhold>{exitus(ord_)}</DokumentIndhold></Dokument>".encode()))
            resultat = byg(data, ud)
            self.assertEqual(resultat.returncode, 0, resultat.stderr)
            return side_.read_text(encoding="utf-8"), tekst(artikel(ud, "dok/lta-2014-1249"))

        markdown, vist = byg_med("qzxfoer")
        self.assertIn("qzxfoer", vist)
        (ud / ".cache/maerke").touch()
        ny_markdown, vist = byg_med("qzxefter")

        self.assertTrue((ud / ".cache/maerke").exists())
        self.assertEqual(ny_markdown, markdown)
        self.assertIn("qzxefter", vist)
        self.assertNotIn("qzxfoer", vist)

    def test_ukendt_ordpar_ved_linjeskifttegn_meldes_med_dokument_og_dele(self) -> None:
        data = ny_mappe() / "data"
        shutil.copytree(FIXTURE, data)

        self.assertNotIn("Ukendte ordpar", self.generator_svar(data))
        tabel = f"<Table><Tr>{celle(exitus('ord¬ord'))}</Tr></Table>"
        xml = f"<Dokument><DokumentIndhold>{exitus('Ved¬den lejlighed, på¬den dag, syg¬dom¬men, Stk¬2 og en¬to¬tre.')}{tabel}</DokumentIndhold></Dokument>"
        (data / "intermediate/corpus/xml/lta/2014-1249.xml.gz").write_bytes(gzip.compress(xml.encode()))
        self.assertIn("Ukendte ordpar ved ¬ i lovteksten: 2\n  lta-2014-1249: Ved¬den, en¬to¬tre\n", self.generator_svar(data))

    def generator_svar(self, data: Path) -> str:
        with contextlib.redirect_stdout(io.StringIO()) as svar:
            generate.main(str(data), str(ny_mappe()))
        return svar.getvalue()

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
