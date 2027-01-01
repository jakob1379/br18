from __future__ import annotations

import html
import json
import re
import shutil
import subprocess
import tempfile
from collections.abc import Callable
from functools import cache
from pathlib import Path

import yaml

WEB = Path(__file__).resolve().parents[1]
FIXTURE = Path(__file__).resolve().parent / "fixture"

_midlertidig = tempfile.TemporaryDirectory(prefix="legoleze-web-")


def ny_mappe() -> Path:
    return Path(tempfile.mkdtemp(dir=_midlertidig.name))


def byg(data: Path, ud: Path, web: Path = WEB) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["bash", str(web / "build.sh"), str(data), str(ud)], capture_output=True, text=True, timeout=300)


@cache
def bygget() -> Path:
    ud = ny_mappe()
    resultat = byg(FIXTURE, ud)
    if resultat.returncode or "No issues found" not in resultat.stdout + resultat.stderr:
        raise AssertionError(f"Fixturen kan ikke bygges:\n{resultat.stdout}\n{resultat.stderr}")
    return ud


def byg_aendret(aendring: Callable[[Path], object]) -> tuple[subprocess.CompletedProcess[str], Path]:
    rod = ny_mappe()
    shutil.copytree(FIXTURE, rod / "data")
    aendring(rod / "data")
    return byg(rod / "data", rod / "ud"), rod / "ud"


def laes_linjer(fil: Path) -> list[dict]:
    return [json.loads(linje) for linje in fil.read_text(encoding="utf-8").splitlines()]


def ret_linjer(fil: Path, ret: Callable[[dict], object]) -> None:
    poster = laes_linjer(fil)
    for post in poster:
        ret(post)
    fil.write_text("".join(json.dumps(p, ensure_ascii=False) + "\n" for p in poster), encoding="utf-8")


def dokumenter(data: Path = FIXTURE) -> dict[str, dict]:
    return {d["id"]: d for fil in sorted((data / "dk-regulering/katalog").glob("retsinformation_*.jsonl")) for d in laes_linjer(fil)}


def ret_dokument(data: Path, id: str, **felter) -> None:
    samling = id.split("-")[0]
    ret_linjer(data / f"dk-regulering/katalog/retsinformation_{samling}.jsonl", lambda d: d.update(felter) if d["id"] == id else None)


def tilfoej_dokumenter(data: Path, skabelon: str, antal: int, **felter) -> list[str]:
    """Opdigtede kopier af et dokument, fordelt på årene 2000-2009."""
    samling = skabelon.split("-")[0]
    fil = data / f"dk-regulering/katalog/retsinformation_{samling}.jsonl"
    original = {k: v for k, v in dokumenter(data)[skabelon].items() if k != "registry_ids"}
    nye = []
    for i in range(antal):
        aar = 2000 + i % 10
        id = f"{samling}-{aar}-{90000 + i}"
        identifikatorer = {"document_id": id, "accession": id, "sikkerhed": "verificeret"}
        datoer = {"udstedt": f"{aar}-01-01"}
        kilder = [f"https://www.retsinformation.dk/eli/{samling}/{aar}/{90000 + i}"]
        nye.append({**original, "id": id, "navn": f"Opdigtet dokument {i}", "identifikatorer": identifikatorer, "datoer": datoer, "kilder": kilder, **felter})
    with fil.open("a", encoding="utf-8") as fh:
        fh.writelines(json.dumps(d, ensure_ascii=False) + "\n" for d in nye)
    return [d["id"] for d in nye]


def ret_register(data: Path, ret: Callable[[dict], object]) -> None:
    fil = data / "dk-regulering/registry.yaml"
    register = yaml.safe_load(fil.read_text(encoding="utf-8"))
    ret(register)
    fil.write_text(yaml.safe_dump(register, allow_unicode=True, sort_keys=False), encoding="utf-8")


def soeg(ud: Path, soegning: str, maerke: str = "") -> tuple[list[dict], dict[str, int]]:
    """Træffene i rækkefølge og antal træf pr. mærke, fra sitets egen søgning."""
    kommando = ["node", str(Path(__file__).with_name("soeg.cjs")), str(ud / "site"), soegning, maerke]
    svar = json.loads(subprocess.run(kommando, capture_output=True, text=True, timeout=60, check=True).stdout)
    return svar["traef"], svar["maerker"]


def side(ud: Path, sti: str) -> str:
    return (ud / "site" / sti / "index.html").read_text(encoding="utf-8")


def tekst(html_: str) -> str:
    uden = re.sub(r'(?s)<(script|style)\b.*?</\1>|<a class="headerlink".*?</a>|<[^>]+>', " ", html_)
    return " ".join(html.unescape(uden).split())


def uden_foldede(html_: str) -> str:
    """Det, en læser ser uden at folde noget ud. Bokse kan ligge i hinanden, så de inderste fjernes først."""
    while (uden := re.sub(r"(?s)<details\b(?:(?!<details\b).)*?</details>", " ", html_)) != html_:
        html_ = uden
    return html_


def element(html_: str, navn: str) -> str:
    return tekst(re.search(rf"(?s)<{navn}\b[^>]*>(.*?)</{navn}>", html_)[1])


def artikel(ud: Path, sti: str) -> str:
    return re.search(r"(?s)<article\b.*?</article>", side(ud, sti))[0]


def del_ved_lovteksten(artikel_: str) -> tuple[str, str]:
    """Lovteksten kan selv indeholde det, der ligner rå opmærkning, fx (*)."""
    foer, *lovtekst = re.split(r'(?=<h2\b[^>]*\bid="tekst")', artikel_, maxsplit=1)
    return foer, "".join(lovtekst)


def soegeindeks(ud: Path) -> list[dict]:
    return json.loads((ud / "site/search.json").read_text(encoding="utf-8"))["items"]
