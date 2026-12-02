"""Departamentos de San Luis (IGN SIG 250) y departamento de cada pluviómetro.

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-02
"""
import json

import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    from app.domain.territory import locate_department, read_departments

    op.create_table(
        "territories",
        sa.Column("id", sa.Uuid, primary_key=True),
        sa.Column("name", sa.String(160), nullable=False),
        sa.Column("official_name", sa.String(160)),
        sa.Column("territory_type", sa.String(20), nullable=False),
        sa.Column("parent_id", sa.Uuid, sa.ForeignKey("territories.id")),
        sa.Column("official_code", sa.String(40)),
        sa.Column("seat", sa.String(160)),
        sa.Column("boundary", sa.JSON, nullable=False),
        sa.Column("source_name", sa.String(255), nullable=False),
        sa.Column("source_version", sa.String(120)),
        sa.Column("source_date", sa.String(60)),
    )
    op.create_index("ix_territories_territory_type", "territories", ["territory_type"])
    # Geometría PostGIS derivada del GeoJSON, con índice espacial (consultas futuras por zona).
    op.execute("ALTER TABLE territories ADD COLUMN geom geometry(MultiPolygon, 4326)")
    op.execute("CREATE INDEX ix_territories_geom ON territories USING GIST (geom)")

    t = sa.table("territories", *[sa.column(c) for c in ("id", "name", "official_name", "territory_type", "official_code",
                                                          "seat", "boundary", "source_name", "source_version", "source_date")])
    deps = read_departments()
    op.bulk_insert(t, [{k: (json.dumps(v) if k == "boundary" else v) for k, v in d.items()} for d in deps])
    op.execute("UPDATE territories SET geom = ST_Multi(ST_SetSRID(ST_GeomFromGeoJSON(boundary::text), 4326))")

    op.add_column("gauges", sa.Column("territory_id", sa.Uuid, sa.ForeignKey("territories.id")))
    op.create_index("ix_gauges_territory_id", "gauges", ["territory_id"])
    conn = op.get_bind()
    for gid, lat, lon in conn.execute(sa.text("SELECT id, lat, lon FROM gauges")).fetchall():
        tid = locate_department(lat, lon)
        if tid:
            conn.execute(sa.text("UPDATE gauges SET territory_id = :t WHERE id = :g"), {"t": tid, "g": gid})


def downgrade() -> None:
    op.drop_index("ix_gauges_territory_id", "gauges")
    op.drop_column("gauges", "territory_id")
    op.drop_table("territories")
