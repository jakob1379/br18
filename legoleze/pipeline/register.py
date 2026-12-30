#!/usr/bin/env python3
"""registry.yaml gennem databasen og tilbage: registeret skal have den form, modellerne kræver, og intet må gå tabt.

    python3 register.py tjek [REGISTRY.yaml]  # form, reglerne i build.py og en rundtur gennem en ny database i hukommelsen; ændrer intet
    python3 register.py diff BASE HEAD [--resume]  # én række i en Markdown-tabel pr. påstand, der er ændret mellem to versioner i git; ændrer intet
    python3 register.py skriv [REGISTRY.yaml]  # skriv filen ud i sin fulde form gennem modellerne, uden ankre; ingen værdi ændres
    python3 register.py selftest

--resume korter tabellen af til GitHubs jobresumé og skriver, hvad der er udeladt; uden den er alt med.
Kræver projektet i legoleze/pyproject.toml (SQLAlchemy og Alembic).
"""
from __future__ import annotations

import contextlib
import copy
import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path
from typing import NamedTuple

import model
import populate
import skema
import yaml
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, event, inspect, select, text
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

ROOT = Path(__file__).resolve().parents[1]
REG = ROOT / "dk-regulering" / "registry.yaml"
FIXTURE = ROOT / "web" / "tests" / "fixture" / "dk-regulering" / "registry.yaml"
MANGLER = object()
# De felter, der tilsammen er navnet på en post i en liste.
NAVNE = {"nodes": ("id",), "edges": ("from", "type", "to"), "huller": ("emne",), "ressortomlaegninger": ("dato", "omraade"), "tidligere_navne": ("navn",)}
ARTER = ("fjernet", "felt fjernet", "ændret", "ny")
# GitHub afviser et jobresumé over 1 MiB. En celle i resuméet har højst LINJER linjer, og en linje viser højst TEGN tegn af en værdi.
RESUME, LINJER, TEGN = 900_000, 12, 300
_spec = importlib.util.spec_from_file_location("build", REG.parent / "scripts" / "build.py")
B = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(B)


class Afvist(Exception):
    pass


class Laeser(yaml.CSafeLoader):
    """CSafeLoader beholder kun den sidste værdi, når et objekt har samme felt to gange; her er det en fejl."""

    def construct_mapping(self, node, deep=False):
        set_ = []
        for noegle, _ in node.value:
            if (noegle.tag, noegle.value) in set_:
                raise yaml.constructor.ConstructorError("i objektet", node.start_mark, f"står feltet {noegle.value!r} to gange", noegle.start_mark)
            set_.append((noegle.tag, noegle.value))
        return super().construct_mapping(node, deep)


def hent(sti: Path) -> dict:
    """Registeret i filen; Afvist, når teksten ikke kan læses, eller et felt står to gange i samme objekt."""
    with sti.open(encoding="utf-8") as fh:
        try:
            return yaml.load(fh, Loader=Laeser)
        except yaml.YAMLError as ex:
            raise Afvist(str(ex)) from ex


@contextlib.contextmanager
def database(migreret: bool = True):
    """En session på en ny, tom database i hukommelsen, bygget af migrationerne eller direkte af modellerne."""
    motor = create_engine("sqlite://")
    event.listen(motor, "connect", lambda forbindelse, _: forbindelse.execute("PRAGMA foreign_keys = ON"))
    try:
        with motor.connect() as forbindelse, Session(forbindelse) as session:
            if migreret:
                config = Config()
                config.set_main_option("script_location", str(Path(__file__).parent / "migrationer").replace("%", "%%"))
                config.attributes["connection"] = forbindelse
                command.upgrade(config, "head")
            else:
                model.Base.metadata.create_all(forbindelse)
            yield session
    finally:
        motor.dispose()


def _post(klasse: type, data: dict, **sted) -> model.Base:
    boern = {r.key: r.mapper.class_ for r in inspect(klasse).relationships}

    def vaerdi(felt: str, v):
        if felt not in boern:
            return v
        return [_post(boern[felt], x, nr=nr) for nr, x in enumerate(v)] if isinstance(v, list) else _post(boern[felt], v)

    return klasse(**sted, noegler=list(data), **{felt: vaerdi(felt, v) for felt, v in data.items()})


def _data(post: model.Base) -> dict:
    mapper = inspect(type(post))
    egne = {"nr", "node", "noegler"}
    felter = dict.fromkeys([*post.noegler, *(a.key for a in mapper.attrs if a.key not in egne)])
    ud = {}
    for felt in felter:
        v = getattr(post, felt)
        if felt in mapper.relationships and v is not None:
            v = [_data(x) for x in v] if isinstance(v, list) else _data(v)
        if v is not None:
            ud[felt] = v
    return ud


def indlaes(reg: dict, session: Session) -> None:
    """Læg registeret i databasen; Afvist, når det ikke har modellernes form, eller databasen siger nej."""
    if fejl := skema.fejl(skema.REGISTER, reg, "registry"):
        raise Afvist(*fejl)
    session.add(model.Register(nr=0, noegler=list(reg), **{k: v for k, v in reg.items() if k not in model.SEKTIONER}))
    for sektion, klasse in model.SEKTIONER.items():
        session.add_all(_post(klasse, post, nr=nr) for nr, post in enumerate(reg[sektion]))
        try:
            session.flush()
        except SQLAlchemyError as ex:
            raise Afvist(f"{sektion}: databasen afviser posterne: {ex.orig if isinstance(ex, IntegrityError) else ex}") from ex
    session.expire_all()


def udlaes(session: Session) -> dict:
    """Registeret, som databasen har det, med felterne i tekstens rækkefølge."""
    register = session.scalars(select(model.Register)).one()
    poster = {sektion: [_data(p) for p in session.scalars(select(klasse).order_by(klasse.nr))] for sektion, klasse in model.SEKTIONER.items()}
    return {k: poster[k] if k in poster else getattr(register, k) for k in register.noegler}


def forskelle(foer: dict, efter: dict) -> list[str]:
    """Hvert sted, hvor de to registre ikke er ens; felternes rækkefølge tæller med."""
    ud = [] if list(foer) == list(efter) else [f"registry: sektionerne er {list(foer)} og {list(efter)}"]
    for sektion in foer.keys() & efter.keys():
        a, b = foer[sektion], efter[sektion]
        if sektion not in model.SEKTIONER:
            a, b = [a], [b]
        elif len(a) != len(b):
            ud.append(f"{sektion}: {len(a)} poster er blevet til {len(b)}")
        ud += [f"{sektion}[{nr}]: {x!r:.200} er blevet til {y!r:.200}" for nr, (x, y) in enumerate(zip(a, b, strict=False)) if json.dumps(x) != json.dumps(y)]
    return ud


def rundtur(reg: dict) -> dict:
    with database() as session:
        indlaes(reg, session)
        return udlaes(session)


def tjek(reg: dict) -> list[str]:
    """Hver grund til, at registeret ikke kan godkendes; tom, når det har modellernes form, følger reglerne og er det samme efter databasen."""
    if fejl := skema.fejl(skema.REGISTER, reg, "registry"):
        return fejl
    try:
        fejl = forskelle(reg, rundtur(reg))
    except Afvist as ex:
        fejl = list(ex.args)
    return fejl + B.validate(reg)


def skriv(sti: Path) -> dict:
    """Skriv registeret i filen ud, som det kommer ud af databasen, i samme form som populate.gem; Afvist, og intet skrevet, når noget er galt."""
    raa = sti.read_text(encoding="utf-8")
    reg = hent(sti)
    if fejl := tjek(reg):
        raise Afvist(*fejl)
    ud = rundtur(reg)
    tekst = populate.udskriv(raa, ud)
    if fejl := forskelle(reg, yaml.load(tekst, Loader=Laeser)):
        raise Afvist(*fejl)
    if not populate.erstat(sti, raa, tekst):
        raise Afvist(f"{sti.name} er ændret, siden den blev læst; intet skrevet")
    return ud


class Raekke(NamedTuple):
    """En ændret påstand: sektionen, postens navn (None uden for listerne), feltet (None, når posten selv er påstanden) og påstanden før og efter."""

    sektion: str
    post: tuple | None
    felt: str | tuple | None
    foer: object
    efter: object

    @property
    def art(self) -> str:
        if self.efter is MANGLER:
            return "fjernet"
        if self.foer is MANGLER:
            return "ny"
        return "felt fjernet" if _mister_felt(self.foer, self.efter) else "ændret"


def _json(vaerdi) -> str:
    return json.dumps(vaerdi, ensure_ascii=False, sort_keys=True, default=str)


def _ens(a, b) -> bool:
    return a is b or (a is not MANGLER and b is not MANGLER and _json(a) == _json(b))


def _mister_felt(foer, efter) -> bool:
    return isinstance(foer, dict) and isinstance(efter, dict) and any(k not in efter or _mister_felt(v, efter[k]) for k, v in foer.items())


def _navngivet(liste: str, poster) -> dict:
    """Posterne efter navn; poster med samme navn får hvert sit nummer."""
    ud, antal = {}, Counter()
    for nr, post in enumerate(poster or ()):
        navn = tuple(post.get(k) for k in NAVNE[liste]) if isinstance(post, dict) else (None,)
        if not all(isinstance(x, str) for x in navn):
            raise Afvist(f"{liste}[{nr}]: posten kan ikke kendes uden {' og '.join(NAVNE[liste])} som tekst")
        antal[navn] += 1
        ud[*navn, antal[navn]] = post
    return ud


def paastande(reg: dict) -> dict:
    """Registeret delt i påstande efter sektion, post og felt. Rækkefølgen af poster og felter er ikke med."""
    ud = {}
    for sektion, indhold in reg.items():
        if sektion == "meta":
            ud |= {(sektion, None, felt): v for felt, v in indhold.items()}
        elif sektion not in NAVNE:
            ud[sektion, None, None] = indhold
        elif sektion != "nodes":
            ud |= {(sektion, navn, None): post for navn, post in _navngivet(sektion, indhold).items()}
        else:
            for navn, post in _navngivet(sektion, indhold).items():
                ud |= {(sektion, navn, felt): v for felt, v in post.items() if felt not in ("id", "tidligere_navne")}
                ud |= {(sektion, navn, ("tidligere_navne", *n)): v for n, v in _navngivet("tidligere_navne", post.get("tidligere_navne")).items()}
    return ud


def raekker(foer: dict, efter: dict) -> list[Raekke]:
    """Én række for hver påstand, der ikke er den samme i de to registre; det fjernede står først."""
    a, b = paastande(foer), paastande(efter)
    ud = [Raekke(*n, a.get(n, MANGLER), b.get(n, MANGLER)) for n in {**a, **b} if not _ens(a.get(n, MANGLER), b.get(n, MANGLER))]
    return sorted(ud, key=lambda r: ARTER.index(r.art))


def anvend(reg: dict, aendringer: list[Raekke]) -> dict:
    """Registeret med rækkernes ændringer; en ny post står til sidst i sin liste."""
    dele = paastande(reg)
    for r in aendringer:
        dele[r[:3]] = r.efter
    ud = {}
    for (sektion, post, felt), v in dele.items():
        if v is MANGLER:
            continue
        if post is None:
            ud.update({sektion: v} if felt is None else {sektion: {**ud.get(sektion, {}), felt: v}})
        elif felt is None:
            ud.setdefault(sektion, {})[post] = v
        else:
            node = ud.setdefault(sektion, {}).setdefault(post, {"id": post[0], "tidligere_navne": []})
            if isinstance(felt, tuple):
                node["tidligere_navne"].append(v)
            else:
                node[felt] = v
    return {k: list(v.values()) if k in NAVNE else v for k, v in ud.items()}


def _uden_orden(reg: dict) -> str:
    lister = {k: sorted(_json({**p, "tidligere_navne": sorted(map(_json, p.get("tidligere_navne") or ()))}) for p in reg.get(k) or ()) for k in model.SEKTIONER}
    return _json({**reg, **lister})


def _afvig(foer, efter, sti: str = ""):
    """Hvert sted i en påstand, der er ændret: stien, værdien før og værdien efter. Af en liste er kun de ændrede led med."""
    if _ens(foer, efter):
        return
    sider = [x for x in (foer, efter) if x is not MANGLER]
    if all(isinstance(x, dict) for x in sider):
        for k in dict.fromkeys(k for x in sider for k in x):
            yield from _afvig(*(MANGLER if x is MANGLER else x.get(k, MANGLER) for x in (foer, efter)), f"{sti}.{k}" if sti else str(k))
        return
    if all(isinstance(x, list) for x in sider):
        vaek, nye = [] if foer is MANGLER else list(foer), []
        for x in [] if efter is MANGLER else efter:
            if x in vaek:
                vaek.remove(x)
            else:
                nye.append(x)
        if vaek or nye:
            if len(vaek) != len(nye):
                vaek, nye = vaek + [MANGLER] * len(nye), [MANGLER] * len(vaek) + nye
            yield from ((sti, x, y) for x, y in zip(vaek, nye, strict=True))
            return
    yield sti, foer, efter


def _md(tekst: str) -> str:
    """Teksten som ren tekst i en celle; en hel adresse bliver et link, og usynlige tegn vises med deres kode."""
    if re.fullmatch(r"https?://[^\s<>|`\\]+", tekst) and tekst.isprintable():
        return f"<{tekst}>"
    tekst = "".join(c if c.isprintable() else repr(c)[1:-1] for c in tekst)
    return re.sub(r"([\\`*_\[\]<>|~&$]|:(?=//))", r"\\\1", tekst).replace("  ", "&nbsp; ")


def _vis(vaerdi, anden, resume: bool) -> str:
    """Værdien som tekst. I resuméet er en lang værdi kortet af til stedet omkring den første forskel fra den anden."""
    a, b = ("" if x is MANGLER else x if isinstance(x, str) else json.dumps(x, ensure_ascii=False, default=str) for x in (vaerdi, anden))
    if not resume or len(a) <= TEGN:
        return _md(a)
    start = max(0, len(os.path.commonprefix([a, b])) - 60)
    rest = a[start + TEGN:]
    hale = f" … [{len(rest)} tegn mere{', som er ens' if b.endswith(rest) else ', også med ændringer' if b else ''}]" if rest else ""
    return _md(("… " if start else "") + a[start:start + TEGN].strip() + hale)


def _celle(linjer: list[str], resume: bool) -> str:
    if resume and len(linjer) > LINJER:
        linjer = [*linjer[:LINJER], f"… og {len(linjer) - LINJER} linjer mere"]
    return "<br>".join(linjer)


def _kilder(foer: dict, efter: dict, kendt: bool, resume: bool) -> list[str]:
    a, b = (x if isinstance(x, list) else [x] for x in (foer.get("kilder", []), efter.get("kilder", [])))
    if not kendt:
        return [_vis(k, MANGLER, resume) for k in a + b]
    orden = ["samme kilder i en anden rækkefølge eller et andet antal:"] if a != b and set(map(_json, a)) == set(map(_json, b)) else []
    return [*orden, *(f"fjernet: {_vis(k, MANGLER, resume)}" for k in a if k not in b), *(f"ny: {_vis(k, MANGLER, resume)}" for k in b if k not in a),
            *(_vis(k, MANGLER, resume) for k in b if k in a)]


def _raekke(r: Raekke, navne: dict, resume: bool) -> str:
    kendt = r.art not in ("ny", "fjernet")
    foer, efter, kilder, sikkerhed = r.foer, r.efter, [], ""
    if all(x is MANGLER or isinstance(x, dict) for x in (foer, efter)):
        foer, efter = ({} if x is MANGLER else x for x in (foer, efter))
        kilder = _kilder(foer, efter, kendt, resume)
        maerker = [_vis(x.get("sikkerhed", "") or "intet", MANGLER, resume) for x in (foer, efter)]
        sikkerhed = " → ".join(dict.fromkeys(maerker)) if kendt else maerker[r.foer is MANGLER]
        sikkerhed = "" if sikkerhed == "intet" else sikkerhed
        skjult = {"kilder", "sikkerhed", *(NAVNE[r.sektion] if r.post and r.felt is None else ())}
        foer, efter = ({k: v for k, v in x.items() if k not in skjult} for x in (foer, efter))
    afvig = sorted(_afvig(foer, efter), key=lambda x: x[2] is not MANGLER)
    sider = [[(f"**{_vis(sti, MANGLER, resume)}:** " if sti else "") + _vis(x[side], x[1 - side], resume) for sti, *x in afvig if x[side] is not MANGLER]
             for side in (0, 1)]
    if kendt and not afvig:
        sider = [["uændret"], ["uændret"]]

    match r.sektion, r.post:
        case sektion, None:
            post, felt = sektion, r.felt or ""
        case "nodes", (id_, _):
            post, felt = f"{navne.get(id_)} ({id_})", r.felt if isinstance(r.felt, str) else r.felt[0]
        case "edges", (fra, type_, til, _):
            post, felt = f"{fra} → {til}", type_
        case sektion, (*navn, _):
            post, felt = " ".join(navn), sektion
    celler = [r.art, _vis(post, MANGLER, resume), _vis(felt, MANGLER, resume), *(_celle(x, resume) for x in (*sider, kilder)), sikkerhed]
    return f"| {' | '.join(x or '–' for x in celler)} |\n"


def tabel(foer: dict, efter: dict, resume: bool = False) -> str:
    """Tabellen over de ændrede påstande i Markdown; Afvist, når rækkerne ikke fører fra det ene register til det andet."""
    alle = raekker(foer, efter)
    if _uden_orden(anvend(foer, alle)) != _uden_orden(efter):
        raise Afvist("tabellen dækker ikke alle ændringer mellem de to versioner")
    if not alle:
        return "### Ændrede påstande i registeret\n\nIngen påstand er ændret. Rækkefølgen af poster og felter er ikke sammenlignet.\n"

    def optalt(liste: list[Raekke]) -> str:
        antal = Counter(r.art for r in liste)
        return ", ".join(f"{antal[art]} {art}" for art in ARTER if antal[art])

    navne = {n["id"]: n.get("navn") for reg in (foer, efter) for n in reg.get("nodes") or ()}
    linjer, plads = [], RESUME
    for r in alle:
        linje = _raekke(r, navne, resume)
        plads -= len(linje.encode())
        if resume and plads < 0:
            break
        linjer.append(linje)
    ud = f"### Ændrede påstande i registeret\n\n{len(alle)} rækker: {optalt(alle)}. Rækkefølgen af poster og felter er ikke sammenlignet.\n\n"
    if resume:
        ud += "Lange værdier er kortet af. Alt står i tabellen fra `register.py diff BASE HEAD` i et checkout.\n\n"
    if udeladt := alle[len(linjer):]:
        ud += f"**Tabellen er ikke hel: {len(udeladt)} af {len(alle)} rækker er udeladt ({optalt(udeladt)}), fordi GitHub ikke viser et større resumé.**\n\n"
    return ud + "| Ændring | Post | Felt | Før | Efter | Kilder | Sikkerhed |\n|---|---|---|---|---|---|---|\n" + "".join(linjer)


def fra_git(version: str) -> dict | None:
    """Registeret i en version i git, læst som build.py læser det; None, når versionen ikke har filen."""
    def git(*args: str) -> str:
        svar = subprocess.run(["git", "-C", str(REG.parent), *args], capture_output=True, encoding="utf-8", check=False)
        if svar.returncode:
            raise Afvist(f"{version}: {svar.stderr.strip()}")
        return svar.stdout

    commit = git("rev-parse", "--verify", "--end-of-options", f"{version}^{{commit}}").strip()
    if not git("ls-tree", "--name-only", commit, "--", REG.name):
        return None
    try:
        reg = yaml.load(git("show", f"{commit}:./{REG.name}"), Loader=yaml.CSafeLoader)
    except yaml.YAMLError as ex:
        raise Afvist(f"{version}: {ex}") from ex
    if not isinstance(reg, dict) or not isinstance(reg.get("meta"), dict):
        raise Afvist(f"{version}: {REG.name} er ikke et register")
    return reg


def diff(base: str, head: str, resume: bool) -> str:
    foer, efter = fra_git(base), fra_git(head)
    if efter is None:
        raise Afvist(f"{head}: {REG.name} findes ikke")
    if foer is None:
        return f"### Ændrede påstande i registeret\n\n{REG.name} findes ikke i {base}, så hele registeret er nyt, og der er ingen tabel.\n"
    return tabel(foer, efter, resume)


def _objekter(vaerdi, sti: tuple = ()):
    if isinstance(vaerdi, dict):
        yield sti, vaerdi
    par = vaerdi.items() if isinstance(vaerdi, dict) else (("[]", v) for v in vaerdi) if isinstance(vaerdi, list) else ()
    for k, v in par:
        yield from _objekter(v, (*sti, k))


def _tabeller(session: Session) -> list:
    raekker = session.execute(text("SELECT type, name, sql FROM sqlite_master WHERE tbl_name != 'alembic_version' ORDER BY type, name")).all()
    return [(art, navn, _led(sql)) for art, navn, sql in raekker]


def _led(sql: str | None) -> list[str]:
    """Kolonnerne og reglerne i en tabel uden rækkefølge, for en tilføjet kolonne står til sidst; rækkefølgen inden for én regel, som en sammensat nøgle, er med."""
    hoved, _, led = (sql or "").rpartition(")")[0].partition("(")
    return [hoved, *sorted(" ".join(x.split()) for x in re.split(r",(?![^()]*\))", led))]


def selftest() -> None:
    reg = hent(FIXTURE)
    assert tjek(reg) == [], tjek(reg)

    def afvist(ord_: str, r: dict | None = None) -> None:
        r = reg if r is None else r
        try:
            rundtur(r)
        except Afvist as ex:
            assert any(ord_ in x for x in ex.args), (ord_, ex.args)
        else:
            raise AssertionError(f"ikke afvist: {ord_}")
        assert any(ord_ in x for x in tjek(r)), ord_

    niveauer = {sti: post for sti, post in _objekter(reg)}
    assert {(), ("meta",), ("regering",), ("ressortomlaegninger", "[]"), ("nodes", "[]"), ("nodes", "[]", "url"), ("nodes", "[]", "dokumenttyper", "liste", "[]"),
            ("nodes", "[]", "identifikatorer", "senere_aendringer", "[]"), ("nodes", "[]", "tidligere_navne", "[]"), ("nodes", "[]", "ingest"),
            ("nodes", "[]", "proveniens", "[]"), ("edges", "[]"), ("huller", "[]")} <= niveauer.keys()
    for post in niveauer.values():
        post["ukendt_felt"] = "x"
        afvist("ukendt felt 'ukendt_felt'")
        del post["ukendt_felt"]

    def galt(*sti, **felter) -> dict:
        """En kopi af fixturen, hvor posten på stien har fået felterne; None fjerner feltet."""
        r = post = copy.deepcopy(reg)
        for trin in sti:
            post = post[trin]
        post.update(felter)
        for felt in [k for k, v in felter.items() if v is None]:
            del post[felt]
        return r

    node, kant = reg["nodes"][0], reg["edges"][0]
    for sti, felt in (((), "huller"), (("meta",), "titel"), (("nodes", 0), "status"), (("nodes", 0), "licens"), (("nodes", 0, "hjemmel"), "tekst"),
                      (("nodes", 0, "url"), "kilder"), (("nodes", 0, "dokumenttyper", "liste", 0), "bindende"), (("edges", 0), "sikkerhed"), (("huller", 0), "emne")):
        afvist(f"felt mangler: {felt}", galt(*sti, **{felt: None}))
    for ord_, r in {
        f"nodes[{node['id']}].note: skal være tekst, fik 5": galt("nodes", 0, note=5),
        "ukendt værdi 'måske'": galt("nodes", 0, "url", sikkerhed="måske"),
        "ukendt værdi 'lovv'": galt("nodes", 0, type="lovv"),
        "kilder: skal være en liste": galt("edges", 0, kilder="https://x.dk"),
        "hjemmel: skal være et objekt": galt("nodes", 0, hjemmel="§ 1"),
        "FOREIGN KEY": galt("edges", 0, to="findes-ikke"),
        "UNIQUE constraint failed: kanter": {**reg, "edges": [*reg["edges"], {**kant, "beskrivelse": "igen"}]},
        "nodes: databasen afviser": {**reg, "nodes": [*reg["nodes"], node]},
    }.items():
        afvist(ord_, r)
    tom = copy.deepcopy(reg)
    tom["nodes"][0]["note"] = None
    afvist("skal være tekst, fik None", tom)
    assert any("verificeret uden kilde" in x for x in tjek(galt("edges", 0, kilder=[], sikkerhed="verificeret")))

    nr = next(nr for nr, n in enumerate(reg["nodes"]) if n["identifikatorer"].get("eli") and n["status"] == "aktiv" and "afloeses_af" not in n["identifikatorer"])
    peger = reg["nodes"][nr]["identifikatorer"]["eli"]
    ikraft = {"dag": "2027-01-01", "kilder": [peger], "sikkerhed": "sandsynlig"}
    ny = galt("nodes", nr, ikraft=ikraft)
    kommende = ny["nodes"][nr]["identifikatorer"]["afloeses_af"] = {
        "betegnelse": "BEK nr. 1 af 01/12/2026", "eli": "https://x.dk/", "dag": "2999-01-01", "citat": "Bekendtgørelsen træder i kraft den 1. januar 2999.",
        "siden": "2026-12-30", "kontrolleret": "2026-12-30", "kilder": ["https://x.dk/", peger], "sikkerhed": "sandsynlig"}
    ny["meta"].pop("skema", None)
    assert any("meta.skema" in x for x in tjek(ny))
    ny["meta"]["skema"] = "0002"
    assert tjek(ny) == [], tjek(ny)
    for dag in ("2027-02-30", "1/1/2027", "20270101"):
        ny["nodes"][nr]["ikraft"] = {**ikraft, "dag": dag}
        afvist("skal være en dag", ny)
    for ord_, aendret in (("ikraft: verificeret uden kilde", {"kilder": []}), ("ikraft: verificeret uden citat", {}), ("ikraft: hører til et andet dokument", {"kilder": ["https://y.dk/"]})):
        ny["nodes"][nr]["ikraft"] = {**ikraft, "sikkerhed": "verificeret", **aendret}
        assert any(ord_ in x for x in tjek(ny)), ord_
    ny["nodes"][nr]["ikraft"] = ikraft
    for ord_, vaek, aendret in (("enten dag og citat eller grund", "citat", {}), ("enten dag og citat eller grund", "", {"grund": "x"}), ("verificeret uden kilde", "", {"kilder": [], "sikkerhed": "verificeret"}),
                                ("afloeses_af: hører til et andet dokument", "", {"kilder": ["https://x.dk/"]}), ("felt mangler: kontrolleret", "kontrolleret", {})):
        ny["nodes"][nr]["identifikatorer"]["afloeses_af"] = {k: v for k, v in {**kommende, **aendret}.items() if k != vaek}
        assert any(ord_ in x for x in tjek(ny)), ord_
    afvist("ukendt værdi '0003'", galt("meta", skema="0003"))

    for ens, sql in ((True, "CREATE TABLE t (b TEXT, a TEXT, UNIQUE (a, b, c, d))"), (False, "CREATE TABLE t (a TEXT, b TEXT, UNIQUE (a, c, b, d))")):
        assert (_led("CREATE TABLE t (a TEXT, b TEXT, UNIQUE (a, b, c, d))") == _led(sql)) is ens, sql
    with database() as session, database(migreret=False) as af_modellerne:
        assert _tabeller(session) == _tabeller(af_modellerne), "migrationerne og modellerne giver ikke den samme database"
        indlaes(reg, session)
        n = session.get(model.Node, node["id"])
        n.licens.tekst = "ny tekst"
        session.flush()
        ventet = copy.deepcopy(reg)
        ventet["nodes"][0]["licens"]["tekst"] = "ny tekst"
        efter = udlaes(session)
        assert forskelle(ventet, efter) == [] and len(forskelle(reg, efter)) == 1
        n.note = 5
        try:
            session.flush()
        except SQLAlchemyError as ex:
            assert "skal være tekst" in str(ex)
        else:
            raise AssertionError("modellen tog imod et tal som note")
    assert len(forskelle(reg, {**reg, "nodes": [dict(reversed(node.items())), *reg["nodes"][1:]]})) == 1
    assert len(forskelle(reg, {**reg, "edges": reg["edges"][1:]})) >= 1
    with tempfile.TemporaryDirectory() as mappe:
        sti = Path(mappe) / "registry.yaml"
        linje = f"  navn: {node['navn']}\n"
        tekst = FIXTURE.read_text(encoding="utf-8")
        assert linje in tekst
        sti.write_text(tekst.replace(linje, f"  navn: Et andet navn\n{linje}", 1), encoding="utf-8")
        try:
            hent(sti)
        except Afvist as ex:
            assert "feltet 'navn' to gange" in str(ex), ex
        else:
            raise AssertionError("et felt, der står to gange, blev læst uden fejl")
    _selftest_tabel(reg, galt)
    _selftest_skriv(reg, galt)
    print("selftest ok")


def _selftest_skriv(reg: dict, galt) -> None:
    delt = copy.deepcopy(reg)
    delt["edges"][1]["kilder"] = delt["edges"][0]["kilder"]
    hoved = "# første linje\n# anden linje\n"

    def henvisninger(tekst: str) -> list:
        return [x for x in yaml.parse(tekst, Loader=yaml.CSafeLoader) if getattr(x, "anchor", None)]

    with tempfile.TemporaryDirectory() as mappe:
        sti = Path(mappe) / "registry.yaml"
        sti.write_text(hoved + yaml.dump(delt, allow_unicode=True, sort_keys=False), encoding="utf-8")
        assert len(henvisninger(sti.read_text(encoding="utf-8"))) == 2
        skriv(sti)
        foerste = sti.read_bytes()
        tekst = foerste.decode()
        assert tekst.startswith(hoved) and not henvisninger(tekst) and forskelle(delt, hent(sti)) == []
        skriv(sti)
        assert sti.read_bytes() == foerste
        genvej = Path(mappe) / "genvej.yaml"
        genvej.symlink_to(sti)
        skriv(genvej)
        assert genvej.is_symlink() and sti.read_bytes() == foerste
        genvej.unlink()
        # PyYAML læser U+0085 i en tekst over flere linjer tilbage som et linjeskift.
        for ord_, r in (("skal være tekst", galt("nodes", 0, note=5)), ("er blevet til", galt("nodes", 0, note="a\x85b\nc"))):
            sti.write_text(yaml.dump(r, sort_keys=False), encoding="utf-8")
            foer = sti.read_bytes()
            try:
                skriv(sti)
            except Afvist as ex:
                assert any(ord_ in x for x in ex.args), (ord_, ex.args)
                assert sti.read_bytes() == foer and list(Path(mappe).iterdir()) == [sti]
            else:
                raise AssertionError(f"skrevet trods fejl: {ord_}")

        sti.write_text(yaml.dump(reg, allow_unicode=True, sort_keys=False), encoding="utf-8")
        udskriv = populate.udskriv

        def en_anden_skriver(raa: str, r: dict) -> str:
            sti.write_text(raa + "# en anden\n", encoding="utf-8")
            return udskriv(raa, r)

        populate.udskriv = en_anden_skriver
        try:
            skriv(sti)
        except Afvist as ex:
            assert "ændret, siden den blev læst" in str(ex), ex
            assert sti.read_text(encoding="utf-8").endswith("# en anden\n") and list(Path(mappe).iterdir()) == [sti]
        else:
            raise AssertionError("skrevet oven i en anden skrivning")
        finally:
            populate.udskriv = udskriv


def _selftest_tabel(reg: dict, galt) -> None:
    def linjer(efter: dict, foer: dict = reg, resume: bool = True) -> list[list[str]]:
        tekst = tabel(foer, efter, resume)
        ud = [re.split(r"(?<!\\) ?\| ?", x)[1:-1] for x in tekst.splitlines() if x.startswith("| ")][1:]
        assert all(len(x) == 7 for x in ud), ud
        return ud

    node, kant = reg["nodes"][0], reg["edges"][0]
    assert "Ingen påstand er ændret" in tabel(reg, {**copy.deepcopy(reg), "nodes": [dict(reversed(n.items())) for n in reversed(reg["nodes"])]})

    tre = galt("nodes", 0, note="en ny note", katalog_id=None, status="ukendt")
    foer = galt("nodes", 0, katalog_id="lta-2026-1")
    foer["nodes"][0].pop("note", None)
    ud = linjer(tre, foer)
    assert [(x[0], x[2], x[3], x[4]) for x in ud] == [
        ("fjernet", "katalog\\_id", "lta-2026-1", "–"), ("ændret", "status", node["status"], "ukendt"), ("ny", "note", "–", "en ny note")], ud
    assert all(node["id"] in x[1] for x in ud)

    mistet = galt("nodes", 0, status="ukendt")
    del mistet["nodes"][0]["opdatering"]["versionshistorik"]
    ud = linjer(mistet)
    assert [(x[0], x[2]) for x in ud] == [("felt fjernet", "opdatering"), ("ændret", "status")] and ud[0][3].startswith("**versionshistorik:**"), ud

    ud = linjer(galt("edges", 0, kilder=["https://x.dk/ny_side"], sikkerhed="ukendt"))
    assert len(ud) == 1 and ud[0][1:5] == [f"{kant['from']} → {kant['to']}", kant["type"].replace("_", "\\_"), "uændret", "uændret"], ud
    assert "ny: <https://x.dk/ny_side>" in ud[0][5] and f"fjernet: <{kant['kilder'][0]}>" in ud[0][5] and ud[0][6] == f"{kant['sikkerhed']} → ukendt", ud
    assert len(kant["kilder"]) > 1
    [x] = linjer(galt("edges", 0, kilder=kant["kilder"][::-1]))
    assert x[3:5] == ["uændret", "uændret"] and x[5].startswith("samme kilder i en anden rækkefølge") and "ny:" not in x[5], x
    assert [x[0] for x in linjer({**reg, "edges": reg["edges"][1:]})] == ["fjernet"]
    navn = {"navn": "Et ældre navn", "periode": "2001", "kilder": [], "sikkerhed": "ukendt"}
    ud = linjer(galt("nodes", 0, tidligere_navne=[navn, *node["tidligere_navne"]]))
    assert [(x[0], x[2], x[6]) for x in ud] == [("ny", "tidligere\\_navne", "ukendt")] and "Et ældre navn" in ud[0][4], ud

    farlig = "a | b\n<img src=x> *c* `d`\u200b"
    [x] = linjer(galt("nodes", 0, note=farlig))
    assert x[4] == r"a \| b\\n\<img src=x\> \*c\* \`d\`\\u200b", x[4]
    lang = "ord " * 300
    par = galt("nodes", 0, note=lang + "før" + lang), galt("nodes", 0, note=lang + "nu" + lang + "slut")
    [x] = linjer(par[1], par[0])
    assert "før" in x[3] and "nu" in x[4] and "tegn mere, også med ændringer" in x[4] and len(x[4]) < TEGN + 100, x
    [x] = linjer(par[1], par[0], resume=False)
    assert x[4].endswith("slut") and "tegn mere" not in x[4]

    mange = {**reg, "huller": [{**reg["huller"][0], "emne": f"emne {nr}", "beskrivelse": "æ" * 1000} for nr in range(3000)]}
    kort, hel = tabel(reg, mange, resume=True), tabel(reg, mange)
    vist = len(linjer(mange))
    i_alt = len(linjer(mange, resume=False))
    assert len(kort.encode()) < 2**20 and vist < i_alt == 3000 + len(reg["huller"]) and len(hel) > len(kort)
    assert f"{i_alt - vist} af {i_alt} rækker er udeladt ({i_alt - vist} ny)" in kort and "udeladt" not in hel

    for version, ord_ in (("findes-ikke", "findes-ikke"), ("--help", "--help")):
        try:
            fra_git(version)
        except Afvist as ex:
            assert ord_ in str(ex), ex
        else:
            raise AssertionError(f"versionen {version} blev læst")


def main() -> int:
    match sys.argv[1:]:
        case ["selftest"]:
            selftest()
        case ["tjek", *sti] if len(sti) < 2:
            try:
                reg = hent(Path(sti[0]) if sti else REG)
                fejl = tjek(reg)
            except Afvist as ex:
                fejl = ex.args
            if fejl:
                print(f"{len(fejl)} fejl", *fejl, sep="\n  - ", file=sys.stderr)
                return 1
            print(f"OK: {len(reg['nodes'])} noder, {len(reg['edges'])} kanter og {len(reg['huller'])} huller er de samme efter en tur gennem databasen")
        case ["skriv", *sti] if len(sti) < 2:
            try:
                reg = skriv(Path(sti[0]) if sti else REG)
            except Afvist as ex:
                print(f"{len(ex.args)} fejl, intet skrevet", *ex.args, sep="\n  - ", file=sys.stderr)
                return 1
            print(f"Skrevet: {len(reg['nodes'])} noder, {len(reg['edges'])} kanter og {len(reg['huller'])} huller")
        case ["diff", base, head, *resume] if resume in ([], ["--resume"]):
            try:
                print(diff(base, head, bool(resume)), end="")
            except Afvist as ex:
                print(ex, file=sys.stderr)
                return 1
        case _:
            sys.exit(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main())
