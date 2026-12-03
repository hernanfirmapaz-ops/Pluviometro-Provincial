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
    # Al cambiar la clave se invalidan las sesiones emitidas antes (D50)
    password_changed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, onupdate=now)


class PasswordReset(Base):
    """Enlace de un solo uso para elegir una clave nueva (D50). Se guarda solo el hash del token."""
    __tablename__ = "password_resets"
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), index=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    via: Mapped[str] = mapped_column(String(16))          # EMAIL | ADMIN
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class Establishment(Base):
    __tablename__ = "establishments"
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    owner_user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), index=True)
    name: Mapped[str] = mapped_column(String(160))
    description: Mapped[str | None] = mapped_column(Text)
    client_name: Mapped[str | None] = mapped_column(String(160))   # productor/cliente, para agrónomos (D55)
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
    instrument: Mapped[str] = mapped_column(String(20), default="RAIN_GAUGE")  # RAIN_GAUGE|CAN|CONTAINER|NONE (D44)
    orifice_diameter_cm: Mapped[Decimal | None] = mapped_column(Numeric(5, 1))  # boca del balde/botella (CONTAINER)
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
    reading_qualifier: Mapped[str | None] = mapped_column(String(12))  # TRACE|OVERFLOW|LIGHT|MODERATE|HEAVY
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


class ExternalStation(Base):
    """Estación de una red oficial (REM San Luis; más adelante SMN). Datos aparte de los de productores (SDD §9)."""
    __tablename__ = "external_stations"
    __table_args__ = (UniqueConstraint("provider", "external_id"),)
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    provider: Mapped[str] = mapped_column(String(20))           # REM | SMN
    external_id: Mapped[str] = mapped_column(String(40))
    name: Mapped[str] = mapped_column(String(160))
    lat: Mapped[float] = mapped_column(Float)
    lon: Mapped[float] = mapped_column(Float)
    territory_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("territories.id"), index=True)
    operator: Mapped[str] = mapped_column(String(160))
    attribution: Mapped[str] = mapped_column(String(255))
    catalog_date: Mapped[str | None] = mapped_column(String(20))
    elevation_m: Mapped[int | None] = mapped_column(Integer)
    active: Mapped[bool] = mapped_column(Boolean, default=True)


class ExternalObservation(Base):
    """Lluvia diaria de una estación oficial. Solo días con valor: un día sin fila es "sin medición", nunca 0."""
    __tablename__ = "external_observations"
    __table_args__ = (UniqueConstraint("station_id", "observation_date", name="uq_extobs_station_day"),)
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    station_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("external_stations.id"), index=True)
    observation_date: Mapped[date] = mapped_column(Date, index=True)
    rainfall_mm: Mapped[Decimal] = mapped_column(Numeric(8, 2))
    data_kind: Mapped[str] = mapped_column(String(20), default="GAUGE_OBSERVED")
    coverage_hours: Mapped[int | None] = mapped_column(Integer)      # horas registradas ese día (24 = completo)
    # Ventana de lectura de la mañana: de las 9 h del día anterior a las 9 h de este día (como lee un productor).
    rainfall_9to9_mm: Mapped[Decimal | None] = mapped_column(Numeric(8, 2))
    coverage_9to9_hours: Mapped[int | None] = mapped_column(Integer)
    quality_flag: Mapped[str | None] = mapped_column(String(20))     # PARCIAL | AISLADO
    source_version: Mapped[str | None] = mapped_column(String(120))
    imported_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, onupdate=now)


class ExternalImportRun(Base):
    """Registro de cada importación desde una red oficial (para ver fallas y "actualizado al")."""
    __tablename__ = "external_import_runs"
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    provider: Mapped[str] = mapped_column(String(20), index=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    date_from: Mapped[date] = mapped_column(Date)
    date_to: Mapped[date] = mapped_column(Date)
    stations_ok: Mapped[int] = mapped_column(Integer, default=0)
    stations_failed: Mapped[int] = mapped_column(Integer, default=0)
    rows_new: Mapped[int] = mapped_column(Integer, default=0)
    rows_changed: Mapped[int] = mapped_column(Integer, default=0)
    rows_discarded: Mapped[int] = mapped_column(Integer, default=0)
    detail: Mapped[dict | None] = mapped_column(JSON)


class WeatherEvent(Base):
    """Granizo, helada o viento fuerte en un punto de medición y un día (D54)."""
    __tablename__ = "weather_events"
    __table_args__ = (UniqueConstraint("gauge_id", "observation_date", "kind", name="uq_event_gauge_day_kind"),)
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    gauge_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("gauges.id"), index=True)
    observation_date: Mapped[date] = mapped_column(Date, index=True)
    kind: Mapped[str] = mapped_column(String(10))          # HAIL | FROST | WIND
    intensity: Mapped[str] = mapped_column(String(10))     # LEVE | MODERADO | FUERTE
    comment: Mapped[str | None] = mapped_column(Text)
    recorded_by_user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, onupdate=now)


class PushSubscription(Base):
    """Suscripción Web Push de un navegador (D57). Un usuario puede tener varios celulares."""
    __tablename__ = "push_subscriptions"
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), index=True)
    endpoint: Mapped[str] = mapped_column(Text, unique=True)
    p256dh: Mapped[str] = mapped_column(String(200))
    auth: Mapped[str] = mapped_column(String(100))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class PushSent(Base):
    """Avisos enviados: uno por punto de medición y día como máximo (D57)."""
    __tablename__ = "push_sent"
    __table_args__ = (UniqueConstraint("gauge_id", "observation_date", "kind", name="uq_push_gauge_day_kind"),)
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    gauge_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("gauges.id"), index=True)
    observation_date: Mapped[date] = mapped_column(Date)
    kind: Mapped[str] = mapped_column(String(20))           # RAIN_NEARBY
    detail: Mapped[dict | None] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
