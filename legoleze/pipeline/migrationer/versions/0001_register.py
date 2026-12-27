"""Registeret, som det så ud, da databasen kom til: én tabel pr. slags post og én pr. påstandsfelt på en node.

En migration beskriver databasen på sin egen dag, så den bruger ikke skema.py eller model.py.
"""
from alembic import op
from sqlalchemy import (
    JSON,
    Column,
    ForeignKeyConstraint,
    Integer,
    PrimaryKeyConstraint,
    Text,
    UniqueConstraint,
)

revision = "0001"
down_revision = None


def nr() -> Column:
    return Column("nr", Integer, nullable=False)


def tekst(*navne: str, tom: bool = False) -> list[Column]:
    return [Column(navn, Text, nullable=tom) for navn in navne]


def json(*navne: str, tom: bool = False) -> list[Column]:
    return [Column(navn, JSON, nullable=tom) for navn in navne]


def paa_node(tabel: str, *kolonner: Column) -> None:
    op.create_table(tabel, *tekst("node"), *json("noegler"), *kolonner, *tekst("kilde_note", tom=True),
                    PrimaryKeyConstraint("node"), ForeignKeyConstraint(["node"], ["noder.id"]))


def upgrade() -> None:
    belaeg = lambda: (*json("kilder"), *tekst("sikkerhed"))
    op.create_table("register", nr(), *json("noegler", "meta", "regering", "uafklarede_konflikter"), PrimaryKeyConstraint("nr"))
    op.create_table("ressortomlaegninger", nr(), *json("noegler"), *tekst("dato", "omraade", "fra", "til", "retsakt"), *belaeg(),
                    *tekst("kilde_note", tom=True), PrimaryKeyConstraint("nr"))
    op.create_table("noder", nr(), *json("noegler"), *tekst("id", "navn", "type", "ministerium", "status"), *json("domaener", "krydsref_moenstre"),
                    *json("ingest", tom=True), *tekst("note", "katalog_id", tom=True), *json("proveniens", tom=True), PrimaryKeyConstraint("id"))
    op.create_table("tidligere_navne", *tekst("node"), nr(), *json("noegler"), *tekst("navn", "periode"), *belaeg(),
                    *tekst("efterfoelger", "note", "kilde_note", tom=True), PrimaryKeyConstraint("node", "nr"), ForeignKeyConstraint(["node"], ["noder.id"]))
    paa_node("hjemmel", *tekst("tekst"), *belaeg())
    paa_node("dokumenttyper", *json("liste"), *belaeg(), *tekst("note", tom=True))
    paa_node("url", *tekst("vaerdi"), *belaeg())
    paa_node("adgang", *json("vaerdier"), *belaeg(), *tekst("note", "identifikator", tom=True), *json("identifikatorer", "formater", "sprog", tom=True),
             *tekst("regel", tom=True))
    paa_node("identifikatorer", *belaeg(),
             *tekst("eli", "lovtidende", "lovtidende_tidligere", "celex", "journalnr", "andet", "katalog_note", "gaeldende_i_katalog", tom=True),
             *json("senere_aendringer", tom=True), *tekst("aendringer_kontrolleret", tom=True))
    paa_node("licens", *tekst("tekst"), *belaeg(), *tekst("hjemmel", "licens_kode", tom=True), *json("retsgrundlag", tom=True), *tekst("regel", tom=True))
    paa_node("opdatering", *tekst("frekvens"), *belaeg(), *tekst("versionshistorik", "regel", tom=True))
    paa_node("baseline", *belaeg())
    op.create_table("kanter", nr(), *json("noegler"), *tekst("type", "from", "to", "beskrivelse"), *belaeg(), *json("domaener", tom=True),
                    *tekst("gyldig_fra", tom=True), *json("proveniens", tom=True), *tekst("kilde_note", tom=True), PrimaryKeyConstraint("nr"),
                    ForeignKeyConstraint(["from"], ["noder.id"]), ForeignKeyConstraint(["to"], ["noder.id"]), UniqueConstraint("from", "type", "to"))
    op.create_table("huller", nr(), *json("noegler"), *tekst("emne", "type", "beskrivelse"), *json("noder", "kilder", "domaener"),
                    *json("oprindelige_emner", "proveniens", tom=True), PrimaryKeyConstraint("nr"))
