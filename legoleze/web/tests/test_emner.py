from __future__ import annotations

import json
import posixpath
import re
import unittest
from collections import Counter
from pathlib import Path

import yaml
from byg import (
    FIXTURE,
    artikel,
    byg_aendret,
    bygget,
    dokumenter,
    laes_linjer,
    ret_dokument,
    side,
    soegeindeks,
    tekst,
    tilfoej_dokumenter,
)

MASKINELT = "Emnerne er tildelt maskinelt og kan være forkerte."
LEJELOVEN = "lta-2022-341"


def links(ud: Path, sti: str) -> list[str]:
    hrefs = re.findall(r'<a\b[^>]*?\shref="([^"#:]+)"', artikel(ud, sti))
    return [posixpath.normpath(posixpath.join(sti, h)) for h in hrefs]


def emneinddeling(data: Path) -> dict[str, dict]:
    return {o["omraade"]: o for o in json.loads((data / "dashboard/omraader.json").read_text(encoding="utf-8"))}


def emnesider(ud: Path) -> list[str]:
    return [f"emner/{m.name}" for m in (ud / "site/emner").iterdir() if m.is_dir()]


def dokumenter_under(ud: Path, hub: str) -> list[str]:
    """Dokumenterne, man når fra emnesiden via en liste og eventuelt en årsside."""
    fundet = []
    for liste in (l for l in links(ud, hub) if l.startswith(f"{hub}/")):
        videre = links(ud, liste)
        for aarsside in (l for l in videre if l.startswith(f"{liste}/")):
            fundet += [l for l in links(ud, aarsside) if l.startswith("dok/")]
        fundet += [l for l in videre if l.startswith("dok/")]
    return [l.removeprefix("dok/") for l in fundet]


def henvisninger(data: Path, id: str) -> int:
    alle = dokumenter(data)
    register = yaml.safe_load((data / "dk-regulering/registry.yaml").read_text(encoding="utf-8"))
    dokument = {
        n["id"]: n["katalog_id"]
        for n in register["nodes"]
        if n.get("katalog_id") and not (n["status"] == "ophævet" and alle.get(n["katalog_id"], {}).get("status", {}).get("vaerdi") == "gældende")
    }
    kanter = [*register["edges"], *laes_linjer(data / "dk-regulering/katalog/kanter.jsonl")]
    fra = {
        dokument.get(k["from"], k["from"])
        for k in kanter
        if k["type"] == "henviser_til" and dokument.get(k["to"], k["to"]) == id
    }
    return sum(f not in alle or alle[f]["status"]["vaerdi"] == "gældende" for f in fra)


def mest_henviste(ud: Path, slug: str) -> list[tuple[str, int]]:
    afsnit = re.search(r'(?s)<h2\b[^>]*\bid="mest-henviste".*?<ul>(.*?)</ul>', artikel(ud, f"emner/{slug}"))[1]
    return [
        (re.search(r'href="[^"]*dok/([^/"]+)/"', punkt)[1], int(re.search(r"([\d.]+) henvisning", tekst(punkt))[1].replace(".", "")))
        for punkt in re.findall(r"(?s)<li>.*?</li>", afsnit)
    ]


class EmnerTest(unittest.TestCase):
    def setUp(self) -> None:
        self.dokumenter = dokumenter()
        self.emner = emneinddeling(FIXTURE)
        self.sider = sorted(f.name for f in (bygget() / "site/dok").iterdir())

    def slug(self, id: str) -> str:
        return self.dokumenter[id].get("retsomraade") or "uden-emne"

    def test_hvert_dokument_findes_under_netop_sit_eget_emne(self) -> None:
        under = {h: dokumenter_under(bygget(), h) for h in links(bygget(), "emner") if h.startswith("emner/")}

        fundet = Counter((id, h.removeprefix("emner/")) for h, ids in under.items() for id in ids)

        self.assertEqual(fundet, Counter((id, self.slug(id)) for id in self.sider))
        self.assertEqual(sorted(under), sorted(emnesider(bygget())))

    def test_oversigten_har_grupper_raekkefoelge_og_antal(self) -> None:
        antal = Counter(self.slug(id) for id in self.sider)
        uden_emne = antal.pop("uden-emne")
        ventet = sorted(antal, key=lambda s: self.emner[s]["orden"])
        html = artikel(bygget(), "emner")
        synlig = tekst(html)

        faner = re.search(r'(?s)<nav class="md-tabs".*?</nav>', side(bygget(), ""))[0]

        self.assertRegex(faner, r'href="(\./)?emner/"')
        self.assertEqual(links(bygget(), "emner"), [f"emner/{s}" for s in [*ventet, "uden-emne"]])
        for slug in ventet:
            self.assertIn(f"{self.emner[slug]['navn']} ({antal[slug]})", synlig)
        self.assertIn(f"Uden emne ({uden_emne})", synlig)
        grupper = list(dict.fromkeys(self.emner[s]["gruppe"] for s in ventet))
        self.assertEqual([tekst(h) for h in re.findall(r"(?s)<h2\b[^>]*>(.*?)</h2>", html)], [*grupper, "Øvrige"])
        self.assertTrue(tekst(html.split("</h2>")[-1]).startswith(f"Uden emne ({uden_emne})"))

    def test_saetningen_om_maskinel_inddeling_staar_paa_hvert_emne(self) -> None:
        for hub in emnesider(bygget()):
            with self.subTest(hub):
                self.assertIn(MASKINELT, tekst(artikel(bygget(), hub)))

    def test_mest_henviste_love_staar_med_antal_i_raekkefoelge(self) -> None:
        for slug in ("bolig", "kultur-medier"):
            with self.subTest(slug):
                love = [
                    id for id in self.sider
                    if self.slug(id) == slug and self.dokumenter[id]["type"] in ("lov", "lovbekendtgørelse")
                ]
                vist = mest_henviste(bygget(), slug)

                self.assertEqual(dict(vist), {id: n for id in love if (n := henvisninger(FIXTURE, id))})
                self.assertEqual([n for _, n in vist], sorted((n for _, n in vist), reverse=True))

    def test_love_uden_henvisninger_staar_ikke_som_mest_henviste(self) -> None:
        self.assertEqual(henvisninger(FIXTURE, "lta-2018-1142"), 0)
        self.assertNotIn('id="mest-henviste"', artikel(bygget(), "emner/arbejdsmarked"))

    def test_en_kilde_staar_paa_emnet_for_sine_domaener(self) -> None:
        for slug in ("bolig", "beredskab-brand"):
            with self.subTest(slug):
                self.assertIn("kilder/kilde-retsinformation", links(bygget(), f"emner/{slug}"))
        self.assertNotIn("kilder/kilde-retsinformation", links(bygget(), "emner/kultur-medier"))

    def test_emnesider_kan_soeges_paa_navnet_og_lister_er_udeladt(self) -> None:
        punkter = {p["location"]: p["title"] for p in soegeindeks(bygget()) if p["location"].startswith("emner/")}
        navne = {f"emner/{s}/": o["navn"] for s, o in self.emner.items()} | {"emner/uden-emne/": "Uden emne", "emner/": "Emner"}

        self.assertEqual(punkter, {sti: navne[sti] for sti in ["emner/", *(f"{h}/" for h in emnesider(bygget()))]})

    def test_over_500_dokumenter_i_et_emne_deles_efter_aar(self) -> None:
        def ret(data: Path) -> None:
            love = tilfoej_dokumenter(data, "lta-2013-1604", 501, retsomraade="udlaendinge")
            kant = {"from": LEJELOVEN, "type": "henviser_til", "beskrivelse": "", "kilder": [], "sikkerhed": "sandsynlig", "metode": "haiku-klassifikation"}
            with (data / "dk-regulering/katalog/kanter.jsonl").open("a", encoding="utf-8") as fh:
                fh.writelines(json.dumps({**kant, "to": id}) + "\n" for id in love[:30])
            tilfoej_dokumenter(data, "retsinfo-2025-9886", 500, retsomraade="udlaendinge")
            ret_dokument(data, "ft-202114L00485", status={**self.dokumenter["ft-202114L00485"]["status"], "vaerdi": "historisk"})

        resultat, ud = byg_aendret(ret)

        self.assertEqual(resultat.returncode, 0, resultat.stderr)
        hub = "emner/udlaendinge"
        regler = links(ud, f"{hub}/regler")
        self.assertFalse([l for l in regler if l.startswith("dok/")])
        self.assertEqual(len([l for l in regler if re.fullmatch(rf"{hub}/regler/\d{{4}}", l)]), 10)
        self.assertEqual(len([l for l in links(ud, f"{hub}/vejledning") if l.startswith("dok/")]), 500)
        self.assertEqual([m.name for m in (ud / "site" / hub / "vejledning").iterdir()], ["index.html"])
        under = dokumenter_under(ud, hub)
        self.assertEqual((len(under), len(set(under))), (1001, 1001))
        self.assertEqual(len(mest_henviste(ud, "udlaendinge")), 25)
        self.assertEqual(dict(mest_henviste(ud, "bolig"))[LEJELOVEN], henvisninger(FIXTURE, LEJELOVEN) - 1)
        navn = self.emner["udlaendinge"]["navn"]
        for sti in ["emner", hub, f"{hub}/regler", f"{hub}/regler/2000", f"{hub}/vejledning"]:
            with self.subTest(sti):
                synlig = tekst(artikel(ud, sti))
                self.assertIn(navn, synlig)
                self.assertNotIn("udlaendinge", synlig)
        krumme = re.search(r'(?s)<p class="broedkrumme".*?</p>', artikel(ud, f"{hub}/regler/2000"))[0]
        self.assertEqual(tekst(krumme), f"Emner › {navn} › Regler › 2000")

    def test_ukendt_emne_stopper_bygget(self) -> None:
        resultat, _ = byg_aendret(lambda data: ret_dokument(data, LEJELOVEN, retsomraade="findes-ikke"))

        self.assertNotEqual(resultat.returncode, 0)
        self.assertIn("findes-ikke", resultat.stderr)
        self.assertNotIn("Traceback", resultat.stderr)


if __name__ == "__main__":
    unittest.main()
