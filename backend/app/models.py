"""Modelo de datos — Fase 1 (SDD §11).

Las coordenadas se guardan como lat/lon (WGS84, EPSG:4326). En PostgreSQL la migración
agrega además una columna PostGIS `location GEOGRAPHY(Point,4326)` generada a partir de
lat/lon, con índice GiST, para consultas espaciales. Esto mantiene el ORM portable para tests.
"""
import uuid
from datetime import date, datetime, time, timezone
from decimal import Decimal

from sqlalchemy import (JSON, Boolean, Date, DateTime, Float, ForeignKey, Integer, Numeric, String, Text, Time,
                        UniqueConstraint, Uuid)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base


def now() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    email: Mapped[str] = mapped_column(String(320), unique=True, index=True)
    display_name: Mapped[str] = mapped_column(String(120))
    password_hash: Mapped[str] = mapped_column(String(255))
    timezone: Mapped[str] = mapped_column(String(64), default="America/Argentina/San_Luis")
    locale: Mapped[str] = mapped_column(String(16), default="es-AR")
    status: Mapped[str] = mapped_column(String(16), default="ACTIVE")
    is_admin: Mapped[bool] = mapped_column(Boolean, default=False)
    share_consent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, onupdate=now)


class Establishment(Base):
    __tablename__ = "establishments"
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    owner_user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), index=True)
    name: Mapped[str] = mapped_column(String(160))
    description: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, onupdate=now)
    gauges: Mapped[list["Gauge"]] = relationship(back_populates="establishment")


class Territory(Base):
    """Provincia, departamento, municipio, cuenca o zona propia (SDD §11). Geometría en GeoJSON (EPSG:4326)."""
    __tablename__ = "territories"
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(160))
    official_name: Mapped[str | None] = mapped_column(String(160))
    territory_type: Mapped[str] = mapped_column(String(20), index=True)  # PROVINCE|DEPARTMENT|MUNICIPALITY|LOCALITY|CUSTOM_ZONE|BASIN
    parent_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("territories.id"))
    official_code: Mapped[str | None] = mapped_column(String(40))
    seat: Mapped[str | None] = mapped_column(String(160))  # cabecera
    boundary: Mapped[dict] = mapped_column(JSON)
    source_name: Mapped[str] = mapped_column(String(255))
    source_version: Mapped[str | None] = mapped_column(String(120))
    source_date: Mapped[str | None] = mapped_column(String(60))


class Gauge(Base):
    __tablename__ = "gauges"
    __table_args__ = (UniqueConstraint("establishment_id", "code"),)
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    establishment_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("establishments.id"), index=True)
    owner_user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), index=True)
    code: Mapped[str] = mapped_column(String(40))
    name: Mapped[str] = mapped_column(String(120))
    gauge_type: Mapped[str] = mapped_column(String(20), default="MANUAL")  # MANUAL|IOT|OFFICIAL|OTHER
    manufacturer: Mapped[str | None] = mapped_column(String(120))
    model: Mapped[str | None] = mapped_column(String(120))
    resolution_mm: Mapped[Decimal | None] = mapped_column(Numeric(4, 2))
    lat: Mapped[float] = mapped_column(Float)
    lon: Mapped[float] = mapped_column(Float)
    location_source: Mapped[str] = mapped_column(String(10), default="MANUAL")  # GPS|MAP|MANUAL
    location_accuracy_m: Mapped[int | None] = mapped_column(Integer)
    territory_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("territories.id"), index=True)  # departamento
    elevation_m: Mapped[float | None] = mapped_column(Float)
    installed_at: Mapped[date | None] = mapped_column(Date)
    decommissioned_at: Mapped[date | None] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(16), default="ACTIVE")
    visibility: Mapped[str] = mapped_column(String(20), default="PUBLIC_APPROX")  # PRIVATE|SHARED|PUBLIC_APPROX
    day_boundary_local: Mapped[time] = mapped_column(Time, default=time(0, 0))
    timezone: Mapped[str] = mapped_column(String(64), default="America/Argentina/San_Luis")
    notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, onupdate=now)
    establishment: Mapped[Establishment] = relationship(back_populates="gauges")


class RainObservation(Base):
    """Versión vigente de la medición. El historial inmutable está en ObservationRevision."""
    __tablename__ = "rain_observations"
    __table_args__ = (UniqueConstraint("gauge_id", "observation_date", name="uq_obs_gauge_day"),)
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    gauge_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("gauges.id"), index=True)
    observation_date: Mapped[date] = mapped_column(Date, index=True)
    rainfall_mm: Mapped[Decimal] = mapped_column(Numeric(8, 2))
    measurement_status: Mapped[str] = mapped_column(String(20))
    observed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    recorded_by_user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"))
    source_type: Mapped[str] = mapped_column(String(20), default="MANUAL")
    source_reference: Mapped[str | None] = mapped_column(String(255))
    validation_status: Mapped[str] = mapped_column(String(20), default="UNVALIDATED")
    comment: Mapped[str | None] = mapped_column(Text)
    client_operation_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, onupdate=now)


class ObservationRevision(Base):
    __tablename__ = "observation_revisions"
    __table_args__ = (UniqueConstraint("observation_id", "revision_number"),)
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    observation_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("rain_observations.id"), index=True)
    revision_number: Mapped[int] = mapped_column(Integer)
    previous_payload: Mapped[dict | None] = mapped_column(JSON)
    new_payload: Mapped[dict] = mapped_column(JSON)
    reason: Mapped[str] = mapped_column(Text)
    changed_by_user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"))
    changed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class AuditLog(Base):
    __tablename__ = "audit_logs"
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    actor_user_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id"))
    action: Mapped[str] = mapped_column(String(60))
    entity_type: Mapped[str] = mapped_column(String(60))
    entity_id: Mapped[uuid.UUID] = mapped_column(Uuid)
    before_data: Mapped[dict | None] = mapped_column(JSON)
    after_data: Mapped[dict | None] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
