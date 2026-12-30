"""Databasens tabeller over registeret, dannet af felterne i skema.py: én tabel pr. slags post og én pr. påstandsfelt på en node.

Et felt af en anden form, et ukendt felt og et manglende felt bliver afvist. Et valgfrit felt, posten ikke har, er tomt (NULL).
"""
from __future__ import annotations

import datetime

import skema
from sqlalchemy import (
    JSON,
    Column,
    ForeignKey,
    ForeignKeyConstraint,
    Integer,
    PrimaryKeyConstraint,
    Table,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, relationship
from sqlalchemy.types import TypeDecorator


class Form(TypeDecorator):
    impl = Text
    cache_ok = False

    def __init__(self, form):
        super().__init__()
        self.form = form
        if form is int:
            self.impl = Integer()
        elif form not in (str, datetime.date) and not isinstance(form, set):
            self.impl = JSON(none_as_null=True)

    def process_bind_param(self, value, dialect):
        if value is not None and (fejl := skema.fejl(self.form, value, "værdien")):
            raise ValueError("; ".join(fejl))
        return value


class Base(DeclarativeBase):
    pass


def _tabel(navn: str, objekt: skema.Objekt, noegle: list[Column], *regler, uden=()) -> Table:
    # noegler er felternes rækkefølge i teksten, så en skrivning kun flytter de linjer, der er ændret.
    return Table(navn, Base.metadata, *noegle, Column("noegler", Form([str]), nullable=False),
                 *(Column(felt, Form(form), nullable=felt not in objekt.kraevet) for felt, form in objekt.felter.items() if felt not in uden), *regler)


def _nr() -> Column:
    return Column("nr", Integer, primary_key=True, autoincrement=False)


def _node_id() -> Column:
    return Column("node", ForeignKey("noder.id"), primary_key=True)


class TidligereNavn(Base):
    __table__ = _tabel("tidligere_navne", skema.TIDLIGERE_NAVN, [_node_id(), _nr()])


PAASTANDE = {felt: type(felt.capitalize(), (Base,), {"__table__": _tabel(felt, form, [_node_id()])})
             for felt, form in {**skema.PAASTANDE, "baseline": skema.BASELINE, "ikraft": skema.IKRAFT}.items()}


class Node(Base):
    __table__ = _tabel("noder", skema.NODE, [Column("nr", Integer, nullable=False)], PrimaryKeyConstraint("id"), uden={*PAASTANDE, "tidligere_navne"})
    tidligere_navne = relationship(TidligereNavn, order_by=TidligereNavn.__table__.c.nr, cascade="all, delete-orphan", lazy="selectin")
    locals().update({felt: relationship(klasse, uselist=False, cascade="all, delete-orphan", lazy="selectin") for felt, klasse in PAASTANDE.items()})


class Kant(Base):
    __table__ = _tabel("kanter", skema.KANT, [_nr()], ForeignKeyConstraint(["from"], ["noder.id"]), ForeignKeyConstraint(["to"], ["noder.id"]),
                       UniqueConstraint("from", "type", "to"))


class Hul(Base):
    __table__ = _tabel("huller", skema.HUL, [_nr()])


class Omlaegning(Base):
    __table__ = _tabel("ressortomlaegninger", skema.OMLAEGNING, [_nr()])


SEKTIONER = {"ressortomlaegninger": Omlaegning, "nodes": Node, "edges": Kant, "huller": Hul}


class Register(Base):
    __table__ = _tabel("register", skema.REGISTER, [_nr()], uden=SEKTIONER)
