#!/usr/bin/env python3
"""registry.yaml gennem databasen og tilbage: registeret skal have den form, modellerne kræver, og intet må gå tabt.

    python3 register.py tjek [REGISTRY.yaml]  # form, reglerne i build.py og en rundtur gennem en ny database i hukommelsen; ændrer intet
    python3 register.py selftest

Kræver projektet i legoleze/pyproject.toml (SQLAlchemy og Alembic).
"""
from __future__ import annotations

import contextlib
import copy
import importlib.util
import json
import sys
import tempfile
from pathlib import Path

import model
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


def _objekter(vaerdi, sti: tuple = ()):
    if isinstance(vaerdi, dict):
        yield sti, vaerdi
    par = vaerdi.items() if isinstance(vaerdi, dict) else (("[]", v) for v in vaerdi) if isinstance(vaerdi, list) else ()
    for k, v in par:
        yield from _objekter(v, (*sti, k))


def _tabeller(session: Session) -> list:
    # shortcut: teksten skal være ens, også kolonnernes rækkefølge; sammenlign kolonnerne som mængder, når en migration tilføjer en kolonne til en tabel.
    return session.execute(text("SELECT type, name, sql FROM sqlite_master WHERE tbl_name != 'alembic_version' ORDER BY type, name")).all()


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
    print("selftest ok")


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
        case _:
            sys.exit(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main())
