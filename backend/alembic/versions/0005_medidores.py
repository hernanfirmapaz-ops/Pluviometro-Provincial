"""Medidores caseros y reportes sin medición (D44–D46).

- gauges.instrument: RAIN_GAUGE (pluviómetro) | CAN (lata o cilindro) | CONTAINER (balde/botella) | NONE (sin medidor)
- gauges.orifice_diameter_cm: boca del recipiente cuando no es cilíndrico
- rain_observations.reading_qualifier: TRACE | OVERFLOW | LIGHT | MODERATE | HEAVY
- estados REPORTED_RAIN / REPORTED_DRY: "llovió / no llovió" sin milímetros (nunca suman)

Revision ID: 0005
Revises: 0004
Create Date: 2026-12-02
"""
import sqlalchemy as sa
from alembic import op

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("gauges", sa.Column("instrument", sa.String(20), nullable=False, server_default="RAIN_GAUGE"))
    op.add_column("gauges", sa.Column("orifice_diameter_cm", sa.Numeric(5, 1)))
    op.add_column("rain_observations", sa.Column("reading_qualifier", sa.String(12)))
    op.execute("""
ALTER TABLE gauges ADD CONSTRAINT ck_gauges_instrument CHECK (instrument IN ('RAIN_GAUGE','CAN','CONTAINER','NONE'));
ALTER TABLE gauges ADD CONSTRAINT ck_gauges_orifice CHECK
  (orifice_diameter_cm IS NULL OR orifice_diameter_cm BETWEEN 3 AND 100);
ALTER TABLE rain_observations DROP CONSTRAINT ck_obs_status;
ALTER TABLE rain_observations ADD CONSTRAINT ck_obs_status CHECK (measurement_status IN
  ('RECORDED_RAIN','RECORDED_ZERO','PENDING_REVIEW','REJECTED','REPORTED_RAIN','REPORTED_DRY'));
ALTER TABLE rain_observations DROP CONSTRAINT ck_obs_rain;
ALTER TABLE rain_observations ADD CONSTRAINT ck_obs_rain CHECK
  (measurement_status <> 'RECORDED_RAIN' OR rainfall_mm > 0 OR reading_qualifier = 'TRACE');
ALTER TABLE rain_observations ADD CONSTRAINT ck_obs_reported CHECK
  (measurement_status NOT IN ('REPORTED_RAIN','REPORTED_DRY') OR rainfall_mm = 0);
ALTER TABLE rain_observations ADD CONSTRAINT ck_obs_qualifier CHECK (reading_qualifier IS NULL
  OR (reading_qualifier = 'TRACE' AND measurement_status = 'RECORDED_RAIN' AND rainfall_mm = 0)
  OR (reading_qualifier = 'OVERFLOW' AND measurement_status = 'RECORDED_RAIN')
  OR (reading_qualifier IN ('LIGHT','MODERATE','HEAVY') AND measurement_status = 'REPORTED_RAIN'));
""")


def downgrade() -> None:
    op.execute("""
DELETE FROM observation_revisions WHERE false;
ALTER TABLE rain_observations DROP CONSTRAINT ck_obs_qualifier;
ALTER TABLE rain_observations DROP CONSTRAINT ck_obs_reported;
ALTER TABLE rain_observations DROP CONSTRAINT ck_obs_rain;
ALTER TABLE rain_observations DROP CONSTRAINT ck_obs_status;
ALTER TABLE gauges DROP CONSTRAINT ck_gauges_orifice;
ALTER TABLE gauges DROP CONSTRAINT ck_gauges_instrument;
""")
    # Las filas nuevas no entran en las reglas anteriores: el downgrade exige que no existan.
    op.execute("""
DO $$ BEGIN
  IF EXISTS (SELECT 1 FROM rain_observations WHERE measurement_status IN ('REPORTED_RAIN','REPORTED_DRY')
             OR reading_qualifier = 'TRACE') THEN
    RAISE EXCEPTION 'Hay reportes sin medición o trazas: no se puede volver a 0004 sin borrarlos.';
  END IF;
END $$;
ALTER TABLE rain_observations ADD CONSTRAINT ck_obs_status CHECK (measurement_status IN
  ('RECORDED_RAIN','RECORDED_ZERO','PENDING_REVIEW','REJECTED'));
ALTER TABLE rain_observations ADD CONSTRAINT ck_obs_rain CHECK (measurement_status <> 'RECORDED_RAIN' OR rainfall_mm > 0);
""")
    op.drop_column("rain_observations", "reading_qualifier")
    op.drop_column("gauges", "orifice_diameter_cm")
    op.drop_column("gauges", "instrument")
