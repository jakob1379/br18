"""Ikrafttrædelsesdagen for det dokument, en node peger på (tabellen ikraft), og det kommende dokument (identifikatorer.afloeses_af)."""
from alembic import op
from sqlalchemy import JSON, Column, ForeignKeyConstraint, PrimaryKeyConstraint, Text

revision = "0002"
down_revision = "0001"


def upgrade() -> None:
    op.create_table("ikraft", Column("node", Text, nullable=False), Column("noegler", JSON, nullable=False), Column("dag", Text, nullable=False),
                    Column("citat", Text, nullable=True),
                    Column("kilder", JSON, nullable=False), Column("sikkerhed", Text, nullable=False), Column("kilde_note", Text, nullable=True),
                    PrimaryKeyConstraint("node"), ForeignKeyConstraint(["node"], ["noder.id"]))
    op.add_column("identifikatorer", Column("afloeses_af", JSON, nullable=True))
