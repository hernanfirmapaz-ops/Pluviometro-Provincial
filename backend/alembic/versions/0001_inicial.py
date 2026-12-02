"""Esquema inicial Fase 1 + PostGIS.

Revision ID: 0001
Create Date: 2026-12-01
"""
from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

DDL = """
CREATE TABLE users (
	id UUID NOT NULL, 
	email VARCHAR(320) NOT NULL, 
	display_name VARCHAR(120) NOT NULL, 
	password_hash VARCHAR(255) NOT NULL, 
	timezone VARCHAR(64) NOT NULL, 
	locale VARCHAR(16) NOT NULL, 
	status VARCHAR(16) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id)
);

CREATE UNIQUE INDEX ix_users_email ON users (email);

CREATE TABLE audit_logs (
	id UUID NOT NULL, 
	actor_user_id UUID, 
	action VARCHAR(60) NOT NULL, 
	entity_type VARCHAR(60) NOT NULL, 
	entity_id UUID NOT NULL, 
	before_data JSON, 
	after_data JSON, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(actor_user_id) REFERENCES users (id)
);

CREATE TABLE establishments (
	id UUID NOT NULL, 
	owner_user_id UUID NOT NULL, 
	name VARCHAR(160) NOT NULL, 
	description TEXT, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(owner_user_id) REFERENCES users (id)
);

CREATE INDEX ix_establishments_owner_user_id ON establishments (owner_user_id);

CREATE TABLE gauges (
	id UUID NOT NULL, 
	establishment_id UUID NOT NULL, 
	owner_user_id UUID NOT NULL, 
	code VARCHAR(40) NOT NULL, 
	name VARCHAR(120) NOT NULL, 
	gauge_type VARCHAR(20) NOT NULL, 
	manufacturer VARCHAR(120), 
	model VARCHAR(120), 
	resolution_mm NUMERIC(4, 2), 
	lat FLOAT NOT NULL, 
	lon FLOAT NOT NULL, 
	location_source VARCHAR(10) NOT NULL, 
	location_accuracy_m INTEGER, 
	elevation_m FLOAT, 
	installed_at DATE, 
	decommissioned_at DATE, 
	status VARCHAR(16) NOT NULL, 
	visibility VARCHAR(20) NOT NULL, 
	day_boundary_local TIME WITHOUT TIME ZONE NOT NULL, 
	timezone VARCHAR(64) NOT NULL, 
	notes TEXT, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (establishment_id, code), 
	FOREIGN KEY(establishment_id) REFERENCES establishments (id), 
	FOREIGN KEY(owner_user_id) REFERENCES users (id)
);

CREATE INDEX ix_gauges_establishment_id ON gauges (establishment_id);

CREATE INDEX ix_gauges_owner_user_id ON gauges (owner_user_id);

CREATE TABLE rain_observations (
	id UUID NOT NULL, 
	gauge_id UUID NOT NULL, 
	observation_date DATE NOT NULL, 
	rainfall_mm NUMERIC(8, 2) NOT NULL, 
	measurement_status VARCHAR(20) NOT NULL, 
	observed_at TIMESTAMP WITH TIME ZONE, 
	recorded_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	recorded_by_user_id UUID NOT NULL, 
	source_type VARCHAR(20) NOT NULL, 
	source_reference VARCHAR(255), 
	validation_status VARCHAR(20) NOT NULL, 
	comment TEXT, 
	client_operation_id UUID, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT uq_obs_gauge_day UNIQUE (gauge_id, observation_date), 
	FOREIGN KEY(gauge_id) REFERENCES gauges (id), 
	FOREIGN KEY(recorded_by_user_id) REFERENCES users (id), 
	UNIQUE (client_operation_id)
);

CREATE INDEX ix_rain_observations_observation_date ON rain_observations (observation_date);

CREATE INDEX ix_rain_observations_gauge_id ON rain_observations (gauge_id);

CREATE TABLE observation_revisions (
	id UUID NOT NULL, 
	observation_id UUID NOT NULL, 
	revision_number INTEGER NOT NULL, 
	previous_payload JSON, 
	new_payload JSON NOT NULL, 
	reason TEXT NOT NULL, 
	changed_by_user_id UUID NOT NULL, 
	changed_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (observation_id, revision_number), 
	FOREIGN KEY(observation_id) REFERENCES rain_observations (id), 
	FOREIGN KEY(changed_by_user_id) REFERENCES users (id)
);

CREATE INDEX ix_observation_revisions_observation_id ON observation_revisions (observation_id);
"""

POSTGIS = """
CREATE EXTENSION IF NOT EXISTS postgis;
CREATE EXTENSION IF NOT EXISTS citext;
ALTER TABLE users ALTER COLUMN email TYPE CITEXT;
-- Geografía derivada de lat/lon (WGS84) para consultas espaciales e índice GiST.
ALTER TABLE gauges ADD COLUMN location GEOGRAPHY(Point, 4326)
  GENERATED ALWAYS AS (ST_SetSRID(ST_MakePoint(lon, lat), 4326)::geography) STORED;
CREATE INDEX ix_gauges_location ON gauges USING GIST (location);
ALTER TABLE gauges ADD CONSTRAINT ck_gauges_lat CHECK (lat BETWEEN -90 AND 90);
ALTER TABLE gauges ADD CONSTRAINT ck_gauges_lon CHECK (lon BETWEEN -180 AND 180);
-- Reglas críticas también en la base (defensa en profundidad).
ALTER TABLE rain_observations ADD CONSTRAINT ck_obs_mm_nonneg CHECK (rainfall_mm >= 0);
ALTER TABLE rain_observations ADD CONSTRAINT ck_obs_status CHECK (measurement_status IN
  ('RECORDED_RAIN','RECORDED_ZERO','PENDING_REVIEW','REJECTED'));
ALTER TABLE rain_observations ADD CONSTRAINT ck_obs_zero CHECK
  (measurement_status <> 'RECORDED_ZERO' OR rainfall_mm = 0);
ALTER TABLE rain_observations ADD CONSTRAINT ck_obs_rain CHECK
  (measurement_status <> 'RECORDED_RAIN' OR rainfall_mm > 0);
CREATE INDEX ix_obs_gauge_date_desc ON rain_observations (gauge_id, observation_date DESC);
CREATE INDEX ix_obs_status ON rain_observations (measurement_status, validation_status);
-- Revisiones inmutables: sin UPDATE ni DELETE.
CREATE OR REPLACE FUNCTION forbid_change() RETURNS trigger AS $$
BEGIN RAISE EXCEPTION 'observation_revisions es inmutable'; END; $$ LANGUAGE plpgsql;
CREATE TRIGGER trg_revisions_immutable BEFORE UPDATE OR DELETE ON observation_revisions
  FOR EACH ROW EXECUTE FUNCTION forbid_change();
"""


def upgrade() -> None:
    op.execute(DDL)
    op.execute(POSTGIS)


def downgrade() -> None:
    op.execute("DROP FUNCTION IF EXISTS forbid_change() CASCADE")
    for t in ['observation_revisions', 'rain_observations', 'gauges', 'establishments', 'audit_logs', 'users']:
        op.execute(f"DROP TABLE IF EXISTS {t} CASCADE")
