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

WEB = Path(__file__).resolve().parents[1]
FIXTURE = Path(__file__).resolve().parent / "fixture"

_midlertidig = tempfile.TemporaryDirectory(prefix="legoleze-web-")


def ny_mappe() -> Path:
    return Path(tempfile.mkdtemp(dir=_midlertidig.name))


def byg(data: Path, ud: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["bash", str(WEB / "build.sh"), str(data), str(ud)], capture_output=True, text=True, timeout=300)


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


def side(ud: Path, sti: str) -> str:
    return (ud / "site" / sti / "index.html").read_text(encoding="utf-8")


def tekst(html_: str) -> str:
    uden = re.sub(r'(?s)<(script|style)\b.*?</\1>|<a class="headerlink".*?</a>|<[^>]+>', " ", html_)
    return " ".join(html.unescape(uden).split())


def element(html_: str, navn: str) -> str:
    return tekst(re.search(rf"(?s)<{navn}\b[^>]*>(.*?)</{navn}>", html_)[1])


def artikel(ud: Path, sti: str) -> str:
    return re.search(r"(?s)<article\b.*?</article>", side(ud, sti))[0]


def soegeindeks(ud: Path) -> list[dict]:
    return json.loads((ud / "site/search.json").read_text(encoding="utf-8"))["items"]
