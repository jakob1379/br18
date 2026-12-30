from __future__ import annotations

import html
import re
import unittest
from pathlib import Path
from urllib.parse import unquote, urlsplit

import yaml
from byg import (
    FIXTURE,
    artikel,
    byg_aendret,
    bygget,
    dokumenter,
    laes_linjer,
    ret_register,
    side,
    soeg,
    soegeindeks,
    tekst,
)

REGISTER = yaml.safe_load((FIXTURE / "dk-regulering/registry.yaml").read_text(encoding="utf-8"))
NODER = {n["id"]: n for n in REGISTER["nodes"]}
EU = {e["id"] for e in laes_linjer(FIXTURE / "dk-regulering/katalog/eu_index.jsonl")}
KENDTE_ID = "|".join(map(re.escape, sorted({*NODER, *EU, *dokumenter()}, key=len, reverse=True)))
ID = re.compile(rf"(?<![\w/.-])(?:{KENDTE_ID})(?![\w/]|-\w)")
OMSKREVET = re.compile(rf" \((?:{KENDTE_ID})\)|{ID.pattern}|\bmin-[a-z-]+[a-z]|(?<![\w/.-])[a-z]+(?:_[a-z]+)+(?![\w/]|\.\w)|\b[Rr]egistry(?:'ets|'et)?\b|domstolsproevelse")
BINDENDE = {
    "bindende": "bindende",
    "vejledende": "vejledende",
    "blandet": "både bindende og vejledende",
    "ukendt": "ukendt, om de er bindende",
}
OVERSKRIFT = {
    "url": "Officiel adresse",
    "hjemmel": "Hjemmel",
    "dokumenttyper": "Dokumenttyper",
    "adgang": "Adgang",
    "identifikatorer": "Identifikatorer",
    "licens": "Licens",
    "opdatering": "Opdatering",
}
NOTEFELTER = ("note", "katalog_note", "kilde_note")
IKKE_GAELDENDE = "bek-raad-el-og-gasteknisk-sikkerhed"


def findes(ud: Path, sti: str) -> bool:
    return (ud / "site" / sti / "index.html").is_file()


def sted(node: dict) -> str | None:
    dok = dokumenter().get(node.get("katalog_id"))
    if dok and not (node["status"] == "ophævet" and dok["status"]["vaerdi"] == "gældende"):
        if dok["status"]["vaerdi"] == "gældende":
            return f"dok/{dok['id']}"
        if node["status"] != "aktiv":
            return None
    return next((s for s in (f"{m}/{node['id']}" for m in ("myndigheder", "kilder", "eu")) if findes(bygget(), s)), None)


def links(html_: str) -> list[str]:
    return [unquote(html.unescape(h)) for h in re.findall(r'href="([^"]*)"', html_)]


def uden_mellemrum(tekst_: str) -> str:
    return "".join(tekst_.split())


def kendetegn(note: str) -> str:
    """Det længste stykke af en note, som siden viser ordret."""
    return uden_mellemrum(max(OMSKREVET.split(" ".join(note.split())), key=len)).casefold()


def underafsnit(html_: str) -> dict[str, str]:
    afsnit = {}
    for overskrift, indhold in re.findall(r"(?s)<h3\b[^>]*>(.*?)</h3>(.*?)(?=<h[1-3]\b|</article>)", html_):
        afsnit.setdefault(tekst(overskrift), indhold)
    for punkt in re.findall(r"(?s)<li>(.*?)</li>", html_.partition(">Fra registeret")[2].partition("<h3")[0]):
        for navn in re.sub(r" \([^)]*\)", "", tekst(punkt).partition(":")[0]).split(", "):
            afsnit.setdefault(navn, punkt)
    if boks := re.search(r"(?s)<p\b[^>]*>\s*Officiel adresse: .*?(?=</div>)", html_):
        afsnit.setdefault("Officiel adresse", boks[0])
    return afsnit


def arbejdsnoter(html_: str) -> str:
    fundet = re.search(r"(?s)<details class=\"note\">\s*<summary>(?:\d+ noter? fra registeret|\d+ kendte? hul).*?</details>", html_)
    return fundet[0] if fundet else ""


def vaerdier(noegle: str, v) -> tuple[list[str], list[str]]:
    """Det, læseren skal kunne se, og det, der skal kunne klikkes på."""
    if noegle == "liste":
        return [s for post in v for s in (post["type"], BINDENDE[post["bindende"]], post.get("note", ""))], []
    if noegle == "senere_aendringer":
        return [a["betegnelse"] for a in v], [a["eli"] for a in v]
    if noegle == "afloeses_af":
        return [v["betegnelse"], v.get("citat") or v["grund"], v["sikkerhed"], *("-".join(reversed(v[k].split("-"))) for k in ("dag", "kontrolleret") if k in v)], v["kilder"]
    if noegle == "vaerdier":
        return [{"ikke-relevant": "Ikke relevant"}.get(a, a) for a in v], []
    if noegle == "sprog":
        return [{"da": "dansk"}.get(s, s) for s in v], []
    if noegle == "aendringer_kontrolleret":
        return ["-".join(reversed(str(v).split("-")))], []
    if noegle in ("efterfoelger", "gaeldende_i_katalog"):
        maal = NODER.get(v) or dokumenter()[v]
        side_ = sted(maal) if v in NODER else None
        return [dokumenter()[maal["katalog_id"]]["navn"] if side_ and side_.startswith("dok/") else maal["navn"]], []
    ud = [], []
    for x in map(str, v if isinstance(v, list) else [v]):
        ud[x.startswith("http") and " " not in x].append(x)
    return ud


class RegisterTest(unittest.TestCase):
    def vist(self, html_: str, forventet: str) -> None:
        synlig = uden_mellemrum(tekst(html_)).casefold()
        for stykke in OMSKREVET.split(" ".join(forventet.split())):
            self.assertIn(uden_mellemrum(stykke).casefold(), synlig)

    def paastand(self, html_: str, paastand: dict) -> None:
        mark = paastand["sikkerhed"]
        self.assertRegex(html_, rf'href="[^"]*om/#{mark}">{mark}</a>')
        hrefs = links(html_)
        for url in paastand["kilder"]:
            if (urlsplit(url).hostname or "").endswith("retsinformation.dk"):
                url = url.removesuffix("/xml")
            self.assertIn(unquote(url), hrefs)
        if not paastand["kilder"] and mark != "ukendt":
            self.assertIn("ikke angivet", tekst(html_))
        for noegle, v in paastand.items():
            if noegle in ("kilder", "sikkerhed", "regel", "navn", *NOTEFELTER) or v in (None, "", []):
                continue
            synlige, klikbare = vaerdier(noegle, v)
            for s in synlige:
                self.vist(html_, s)
            for url in klikbare:
                self.assertTrue(any(unquote(url.removesuffix("/xml")) in h for h in hrefs), f"{noegle}: {url}")

    def test_alle_paastande_staar_med_markering_og_kilder(self) -> None:
        uden_side = []
        for id, node in NODER.items():
            if not (s := sted(node)):
                uden_side.append(node)
                continue
            with self.subTest(id):
                indhold = artikel(bygget(), s)
                afsnit = underafsnit(indhold)
                for felt, overskrift in OVERSKRIFT.items():
                    with self.subTest(felt):
                        self.paastand(afsnit[overskrift], node[felt])
                        for notefelt in NOTEFELTER:
                            self.vist(arbejdsnoter(indhold), node[felt].get(notefelt) or "")
                if navne := node.get("tidligere_navne"):
                    oeverst = s.startswith(("myndigheder/", "kilder/"))
                    self.assertEqual("Tidligere navne" in afsnit, not oeverst)
                    punkter = re.findall(r"(?s)<li>.*?</li>", indhold.split("<h2")[0] if oeverst else afsnit["Tidligere navne"])
                    self.assertEqual(len(punkter), len(navne))
                    for punkt, navn in zip(punkter, navne):
                        self.vist(punkt, navn["navn"])
                        self.paastand(punkt, navn)
                if note := node.get("note"):
                    self.vist(arbejdsnoter(indhold), note)
                for hul in REGISTER["huller"]:
                    if id in (hul.get("noder") or []):
                        self.vist(arbejdsnoter(indhold), hul["beskrivelse"])
        for node in uden_side:
            dok = dokumenter().get(node.get("katalog_id"))
            self.assertTrue(node["status"] == "ophævet" or (dok and dok["status"]["vaerdi"] != "gældende" and node["status"] != "aktiv"), node["id"])

    def test_kommende_dokument_vises_med_dag_eller_grund(self) -> None:
        holdt = {id: n for id, n in NODER.items() if "afloeses_af" in n["identifikatorer"]}

        self.assertEqual({"dag" in n["identifikatorer"]["afloeses_af"] for n in holdt.values()}, {True, False})
        for id, node in holdt.items():
            with self.subTest(id):
                [punkt] = [p for p in re.findall(r"(?s)<li>.*?</li>", artikel(bygget(), sted(node))) if tekst(p).startswith("Afløses af")]
                for s in vaerdier("afloeses_af", node["identifikatorer"]["afloeses_af"])[0]:
                    self.vist(punkt, s)
                self.assertIn("træder i kraft" if "dag" in node["identifikatorer"]["afloeses_af"] else "ikke fastslået", tekst(punkt))

    def test_aktiv_node_med_dokument_der_ikke_gaelder_har_side_med_banner(self) -> None:
        dok = dokumenter()[NODER[IKKE_GAELDENDE]["katalog_id"]]
        self.assertNotEqual(dok["status"]["vaerdi"], "gældende")
        html_ = artikel(bygget(), f"kilder/{IKKE_GAELDENDE}")
        banner = re.search(r'(?s)<div class="admonition warning">.*?</div>', html_)[0]

        self.assertIn("Retsinformation markerer dokumentet som ikke gældende", tekst(banner))
        self.assertIn("Registeret fører stadig retskilden som aktiv", tekst(banner))
        self.assertIn(dok["kilder"][0].removesuffix("/xml"), links(banner))
        self.assertIn(f">{dok['status']['sikkerhed']}</a>", banner)
        [hul] = [h for h in REGISTER["huller"] if h["emne"] == "Retsakter, der står som aktive i registeret, men ikke som gældende i registerets dokumentfortegnelse"]
        self.vist(banner, hul["beskrivelse"])
        kanter = [k for k in REGISTER["edges"] if IKKE_GAELDENDE in (k["from"], k["to"])]
        self.assertTrue(kanter)
        for kant in kanter:
            for kilde in kant["kilder"]:
                self.assertIn(kilde.removesuffix("/xml"), links(html_))
        for sti in ("kilder", "myndigheder/raad-el-og-gasteknisk-sikkerhed", "om"):
            with self.subTest(sti):
                naevnt = artikel(bygget(), sti)
                self.assertTrue(any(h.endswith(f"{IKKE_GAELDENDE}/") for h in links(naevnt)))
        [punkt] = [p for p in soegeindeks(bygget()) if p["location"] == f"kilder/{IKKE_GAELDENDE}/"]
        self.assertNotIn("Retsinformation markerer", tekst(punkt["text"]))
        self.assertNotIn("Registerets kendte hul", tekst(punkt["text"]))

    def test_dokument_der_ikke_gaelder_har_ingen_side_uden_aktiv_node(self) -> None:
        def ret(register: dict) -> None:
            next(n for n in register["nodes"] if n["id"] == IKKE_GAELDENDE)["status"] = "ophævet"

        resultat, ud = byg_aendret(lambda data: ret_register(data, ret))

        self.assertEqual(resultat.returncode, 0, resultat.stderr)
        for dok in (d for d in dokumenter().values() if d["status"]["vaerdi"] != "gældende"):
            self.assertFalse(findes(ud, f"dok/{dok['id']}"), dok["id"])
        self.assertFalse(findes(ud, f"kilder/{IKKE_GAELDENDE}"))
        self.assertNotIn(IKKE_GAELDENDE, " ".join(p["location"] for p in soegeindeks(ud)))

    def test_lov_med_registernode_har_kun_en_side(self) -> None:
        med_dokument = {id: s for id, n in NODER.items() if (s := sted(n)) and s.startswith("dok/")}

        self.assertTrue(med_dokument)
        for id, s in med_dokument.items():
            with self.subTest(id):
                self.assertFalse(findes(bygget(), f"kilder/{id}"))
                self.assertFalse(findes(bygget(), f"myndigheder/{id}"))
                self.assertIn("Fra registeret", tekst(artikel(bygget(), s)))

    def test_fra_fanen_myndigheder_naas_ogsaa_de_nedlagte(self) -> None:
        faner = re.search(r'(?s)<nav class="md-tabs".*?</nav>', side(bygget(), ""))[0]
        self.assertIn("./myndigheder/", links(faner))
        aktive, _, ophoerte = artikel(bygget(), "myndigheder").partition("Nedlagte og omdøbte")
        sider = [p.name for p in (bygget() / "site/myndigheder").iterdir() if p.is_dir()]
        self.assertEqual({NODER[id]["type"] for id in sider} & {"ministerium", "nævn"}, {"ministerium", "nævn"})
        nedlagte = [id for id in sider if NODER[id]["status"] == "nedlagt"]
        self.assertTrue(nedlagte)
        for id in sider:
            with self.subTest(id):
                ophoert = NODER[id]["status"] in ("nedlagt", "omdøbt", "ophævet")
                self.assertIn(f"{id}/", links(ophoerte if ophoert else aktive))
                self.assertIn(f"Status: {NODER[id]['status'].capitalize()}", tekst(artikel(bygget(), f"myndigheder/{id}")))

    def test_kilder_er_i_menuen_og_viser_alle_kildesider(self) -> None:
        sider = {p.name for p in (bygget() / "site/kilder").iterdir() if p.is_dir()}
        oversigt = artikel(bygget(), "kilder")

        self.assertIn("./kilder/", links(side(bygget(), "")))
        self.assertTrue(sider)
        self.assertEqual({h.strip("/") for h in links(oversigt) if re.fullmatch(r"[a-z0-9-]+/", h)}, sider)
        grupper = re.findall(r"(?s)<h2\b[^>]*>(.*?)</h2>", oversigt)
        self.assertTrue(tekst(grupper[0]).startswith("Datakilde"))

    def test_navn_og_tidligere_navne_kan_soeges_men_ikke_paastande_og_arbejdsnoter(self) -> None:
        indeks = soegeindeks(bygget())
        for id, node in NODER.items():
            s = sted(node)
            if not s or not s.startswith(("myndigheder/", "kilder/")):
                continue
            with self.subTest(id):
                punkter = [p for p in indeks if p["location"].partition("#")[0] == f"{s}/"]
                self.assertEqual(len(punkter), 1)
                self.assertEqual(punkter[0]["title"], node["navn"])
                self.assertNotRegex(tekst(punkter[0]["text"]), r"Sikkerhed:|kilder?:")
                self.assertNotRegex(tekst(punkter[0]["text"]), r"\d+ noter? fra registeret")
                if note := node.get("note"):
                    self.assertNotIn(kendetegn(note), uden_mellemrum(tekst(punkter[0]["text"])).casefold())
                maerke = "Myndigheder" if s.startswith("myndigheder/") else "Kilder"
                for navn in node.get("tidligere_navne") or []:
                    traef, _ = soeg(bygget(), navn["navn"], maerke)
                    self.assertIn(f"{s}/", [t["location"] for t in traef[:10]], navn["navn"])

    def test_ingen_raa_vaerdier_eller_arbejdsdata_vises(self) -> None:
        for id, node in NODER.items():
            if not (s := sted(node)):
                continue
            with self.subTest(id):
                synlig = re.sub(r"https?://\S+", " ", tekst(artikel(bygget(), s).split('id="tekst"')[0]))
                self.assertIsNone(OMSKREVET.search(synlig))
                for token in ("privat-organisation", "offentlig-virksomhed", "dokumentkilde", "eu-direktiv", "kritik:", "krydsref_moenstre"):
                    self.assertNotIn(token, synlig)
                if begrundelse := (node.get("ingest") or {}).get("begrundelse"):
                    self.assertNotIn(uden_mellemrum(begrundelse), uden_mellemrum(synlig))

    def test_sporet_bag_teksten_vises_ikke(self) -> None:
        spor = [p["tekst"] for liste in ("nodes", "edges", "huller") for post in REGISTER[liste] for p in post.get("proveniens", [])]

        self.assertEqual(len(spor), 3)
        for fil in (bygget() / "site").rglob("*.html"):
            for linje in spor:
                self.assertNotIn(html.unescape(linje), html.unescape(fil.read_text(encoding="utf-8")), fil)

    def test_tidligere_navn_oeverst_paa_siden_har_markering(self) -> None:
        sider = {s: n for n in NODER.values() if n.get("tidligere_navne") and (s := sted(n)) and s.startswith(("myndigheder/", "kilder/"))}

        self.assertTrue(sider)
        for s, node in sider.items():
            with self.subTest(node["id"]):
                foer = artikel(bygget(), s).split("<h2")[0]
                antal = len(node["tidligere_navne"])
                langt = sum(len(navn["navn"]) for navn in node["tidligere_navne"]) > 120
                self.assertEqual(f"<summary>Tidligere navne ({antal})</summary>" in foer, langt)
                linje = foer[foer.index("Tidligere navne") :]
                marker = re.findall(r'<a href="[^"]*om/#(\w+)">\1</a>', linje)
                self.assertEqual(marker, [navn["sikkerhed"] for navn in node["tidligere_navne"]])
                self.assertEqual(linje.count("<summary>Periode og kilder</summary>"), antal)
                self.assertEqual(tekst(artikel(bygget(), s)).count("Tidligere navne"), 1)

    def test_boksen_med_arbejdsnoter_taeller_noter_og_huller(self) -> None:
        proevet = set()
        for id, node in NODER.items():
            if not (s := sted(node)):
                continue
            ens = [n for n in NODER.values() if sted(n) == s]
            noter = sum(bool(n.get("note")) + sum(bool(n[felt].get(f)) for felt in OVERSKRIFT for f in NOTEFELTER) for n in ens)
            huller = sum(any(n["id"] in (h.get("noder") or []) for n in ens) for h in REGISTER["huller"])
            if not noter + huller:
                continue
            with self.subTest(id):
                proevet.add((noter > 0, huller > 0))
                dele = [f"{noter} {'note' if noter == 1 else 'noter'} fra registeret"] if noter else []
                dele += [f"{huller} {'kendt hul' if huller == 1 else 'kendte huller'}"] if huller else []
                self.assertIn(f"<summary>{' og '.join(dele)}</summary>", artikel(bygget(), s))
        self.assertLessEqual({(True, True), (True, False)}, proevet)

    def test_kort_linje_beholder_feltnavne_og_store_bogstaver(self) -> None:
        id = next(i for i, n in NODER.items() if n["type"] == "dokumentkilde" and n["status"] == "aktiv")
        svar = {"kilder": [], "sikkerhed": "ukendt"}

        def ret(register: dict) -> None:
            node = next(n for n in register["nodes"] if n["id"] == id)
            node["licens"] = {"vaerdi": "Ukendt (Djøf Forlag)", **svar}
            node["opdatering"] = {"frekvens": "Ukendt", "versionshistorik": "ukendt", **svar}

        resultat, ud = byg_aendret(lambda data: ret_register(data, ret))

        self.assertEqual(resultat.returncode, 0, resultat.stderr)
        punkter = [tekst(p) for p in re.findall(r"(?s)<li>(.*?)</li>", artikel(ud, f"kilder/{id}"))]
        self.assertIn("Licens: ukendt (Djøf Forlag)", punkter)
        self.assertIn("Opdatering (Hyppighed, Opdatering og versioner): ukendt", punkter)

    def test_ministeriet_har_samme_markering_som_ressortkanten(self) -> None:
        def ret(register: dict) -> None:
            kant = next(e for e in register["edges"] if (e["type"], e["to"]) == ("ressortansvar", "sty-social-og-boligstyrelsen"))
            kant["sikkerhed"] = "sandsynlig"

        resultat, ud = byg_aendret(lambda data: ret_register(data, ret))

        self.assertEqual(resultat.returncode, 0, resultat.stderr)
        linjer = [tekst(re.search(r"(?s)<p>Ministerium: .*?</p>", artikel(rod, "myndigheder/sty-social-og-boligstyrelsen"))[0]) for rod in (bygget(), ud)]
        self.assertEqual(linjer[1], f"{linjer[0]} · sandsynlig")

    def test_oplysninger_med_samme_manglende_svar_staar_paa_en_linje(self) -> None:
        punkter = [tekst(p) for p in re.findall(r"(?s)<li>(.*?)</li>", artikel(bygget(), "myndigheder/org-almene-boligorganisationer"))]

        self.assertIn("Officiel adresse: ikke fundet · ukendt", punkter)
        self.assertIn("Adgang, Licens, Opdatering (Hyppighed, Opdatering og versioner): ukendt", punkter)

    def test_en_manglende_kilde_naevnes_ikke_ved_et_ukendt_svar_men_ved_andre(self) -> None:
        punkter = [
            tekst(p) for id, node in NODER.items() if (s := sted(node))
            for p in re.findall(r"(?s)<li>(.*?)</li>", artikel(bygget(), s).partition(">Fra registeret")[2].partition("<h3")[0])
        ]

        self.assertFalse([p for p in punkter if re.search(r"ukendt · ukendt|ukendt · kilde ikke angivet", p, re.IGNORECASE)])
        self.assertIn("Licens: ikke relevant (instans) · sandsynlig · kilde ikke angivet", punkter)
        self.assertNotIn("Kilder: kilde ikke angivet", tekst(artikel(bygget(), "myndigheder/sty-bolig-og-planstyrelsen")))

    def test_officiel_adresse_er_en_kort_linje(self) -> None:
        proevet = 0
        for id, node in NODER.items():
            adresse = node["url"].get("vaerdi") or ""
            if not (s := sted(node)) or not adresse.startswith("http"):
                continue
            with self.subTest(id):
                proevet += 1
                html_ = artikel(bygget(), s)
                self.assertNotRegex(html_, r"<h3[^>]*>Officiel adresse")
                self.assertNotIn(f">{adresse}</a>", underafsnit(html_)["Officiel adresse"])
                self.assertEqual(tekst(html_).count("Officiel adresse:"), 1)
        self.assertTrue(proevet)

    def test_ukendt_sprog_stopper_bygningen(self) -> None:
        id = next(i for i, n in NODER.items() if (sted(n) or "").startswith("kilder/") and "regel" not in n["adgang"])

        def ret(register: dict) -> None:
            next(n for n in register["nodes"] if n["id"] == id)["adgang"]["sprog"] = ["da", "xx"]

        resultat, _ = byg_aendret(lambda data: ret_register(data, ret))

        self.assertNotEqual(resultat.returncode, 0)
        self.assertIn("Ukendt sprog: 'xx'", resultat.stdout + resultat.stderr)

    def test_manglende_adresse_er_tekst(self) -> None:
        id = next(i for i, n in NODER.items() if n["type"] == "dokumentkilde" and n["status"] == "aktiv")

        def ret(register: dict) -> None:
            node = next(n for n in register["nodes"] if n["id"] == id)
            node["url"] = {"vaerdi": "ikke fundet", "kilder": [], "sikkerhed": "ukendt"}

        resultat, ud = byg_aendret(lambda data: ret_register(data, ret))

        self.assertEqual(resultat.returncode, 0, resultat.stderr)
        afsnit = underafsnit(artikel(ud, f"kilder/{id}"))["Officiel adresse"]
        self.assertIn("ikke fundet", tekst(afsnit))
        self.assertEqual(len(links(afsnit)), 1)


if __name__ == "__main__":
    unittest.main()
