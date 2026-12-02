"""Estaciones oficiales (REM San Luis) y su lluvia diaria, separadas de las mediciones de productores.

Carga el catálogo de 59 estaciones REM y la serie histórica de Villa Mercedes (estación 42, 2007–2026).
Permiso de uso y redistribución: Universidad de La Punta (D-006 de Complemento a RotaTerra, 30/11/2026).

Revision ID: 0004
Revises: 0003
Create Date: 2026-12-02
"""
import uuid

import sqlalchemy as sa
from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    from app.domain.rem import FULL_DAY_HOURS, NS, coverage_42, history_42, station_rows

    op.create_table(
        "external_stations",
        sa.Column("id", sa.Uuid, primary_key=True),
        sa.Column("provider", sa.String(20), nullable=False),
        sa.Column("external_id", sa.String(40), nullable=False),
        sa.Column("name", sa.String(160), nullable=False),
        sa.Column("lat", sa.Float, nullable=False),
        sa.Column("lon", sa.Float, nullable=False),
        sa.Column("territory_id", sa.Uuid, sa.ForeignKey("territories.id")),
        sa.Column("operator", sa.String(160), nullable=False),
        sa.Column("attribution", sa.String(255), nullable=False),
        sa.Column("catalog_date", sa.String(20)),
        sa.Column("elevation_m", sa.Integer),
        sa.Column("active", sa.Boolean, nullable=False, server_default=sa.true()),
        sa.UniqueConstraint("provider", "external_id"),
    )
    op.create_index("ix_external_stations_territory_id", "external_stations", ["territory_id"])
    op.create_table(
        "external_observations",
        sa.Column("id", sa.Uuid, primary_key=True),
        sa.Column("station_id", sa.Uuid, sa.ForeignKey("external_stations.id"), nullable=False),
        sa.Column("observation_date", sa.Date, nullable=False),
        sa.Column("rainfall_mm", sa.Numeric(8, 2), nullable=False),
        sa.Column("data_kind", sa.String(20), nullable=False, server_default="GAUGE_OBSERVED"),
        sa.Column("coverage_hours", sa.Integer),
        sa.Column("quality_flag", sa.String(20)),
        sa.Column("source_version", sa.String(120)),
        sa.Column("imported_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("station_id", "observation_date", name="uq_extobs_station_day"),
        sa.CheckConstraint("rainfall_mm >= 0", name="ck_extobs_mm_nonneg"),
    )
    op.create_index("ix_external_observations_station_id", "external_observations", ["station_id"])
    op.create_index("ix_external_observations_observation_date", "external_observations", ["observation_date"])
    op.create_table(
        "external_import_runs",
        sa.Column("id", sa.Uuid, primary_key=True),
        sa.Column("provider", sa.String(20), nullable=False, index=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("date_from", sa.Date, nullable=False),
        sa.Column("date_to", sa.Date, nullable=False),
        *[sa.Column(c, sa.Integer, nullable=False, server_default="0")
          for c in ("stations_ok", "stations_failed", "rows_new", "rows_changed", "rows_discarded")],
        sa.Column("detail", sa.JSON),
    )

    st = sa.table("external_stations", *[sa.column(c) for c in ("id", "provider", "external_id", "name", "lat", "lon",
                                                                 "territory_id", "operator", "attribution", "catalog_date",
                                                                 "elevation_m")])
    op.bulk_insert(st, station_rows())

    ob = sa.table("external_observations", *[sa.column(c) for c in ("id", "station_id", "observation_date", "rainfall_mm",
                                                                     "coverage_hours", "quality_flag", "source_version")])
    sid = uuid.uuid5(NS, "REM/42")
    partial = coverage_42()["parcial"]
    rows = []
    for d, mm in history_42():          # ya sin los ceros falsos (días sin ninguna hora registrada)
        if mm is None:
            continue
        h = partial.get(d.isoformat(), 24)
        rows.append({"id": uuid.uuid5(NS, f"REM/42/{d}"), "station_id": sid, "observation_date": d, "rainfall_mm": mm,
                     "coverage_hours": h, "quality_flag": "PARCIAL" if h < FULL_DAY_HOURS else None,
                     "source_version": "serie histórica 2007–2026 (descarga 22/11/2026; cobertura 02/12/2026)"})
    op.bulk_insert(ob, rows)


def downgrade() -> None:
    op.drop_table("external_import_runs")
    op.drop_table("external_observations")
    op.drop_table("external_stations")
