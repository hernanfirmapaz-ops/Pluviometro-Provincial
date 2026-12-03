import uuid
from datetime import date, datetime, time
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from .domain.rain import MeasurementStatus, RainValueError, parse_mm


class RegisterIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    display_name: str = Field(min_length=2, max_length=120)
    share_consent: bool = Field(default=True, description="Acepta compartir sus pluviómetros en el mapa de la red")


class ForgotIn(BaseModel):
    email: EmailStr


class ResetIn(BaseModel):
    token: str = Field(min_length=20, max_length=200)
    password: str = Field(min_length=8, max_length=128)


class LoginIn(BaseModel):
    email: EmailStr
    password: str


class TokenOut(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class RefreshIn(BaseModel):
    refresh_token: str


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    email: str
    display_name: str
    timezone: str
    is_admin: bool = False
    share_consent_at: datetime | None = None


class EstablishmentIn(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    description: str | None = None
    client_name: str | None = Field(default=None, max_length=160)   # productor/cliente (D55)


class EstablishmentOut(EstablishmentIn):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    created_at: datetime


class GaugeIn(BaseModel):
    establishment_id: uuid.UUID
    code: str = Field(min_length=1, max_length=40)
    name: str = Field(min_length=1, max_length=120)
    lat: float = Field(ge=-90, le=90)
    lon: float = Field(ge=-180, le=180)
    location_source: Literal["GPS", "MAP", "MANUAL"] = "MANUAL"
    location_accuracy_m: int | None = Field(default=None, ge=0)
    gauge_type: Literal["MANUAL", "IOT", "OFFICIAL", "OTHER"] = "MANUAL"
    instrument: Literal["RAIN_GAUGE", "CAN", "CONTAINER", "NONE"] = "RAIN_GAUGE"
    orifice_diameter_cm: Decimal | None = Field(default=None, ge=3, le=100)
    manufacturer: str | None = None
    model: str | None = None
    resolution_mm: Decimal | None = Field(default=None, gt=0, le=10)
    elevation_m: float | None = None
    installed_at: date | None = None
    visibility: Literal["PRIVATE", "SHARED", "PUBLIC_APPROX"] = "PUBLIC_APPROX"
    day_boundary_local: time = time(0, 0)
    notes: str | None = None


class GaugePatch(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    lat: float | None = Field(default=None, ge=-90, le=90)
    lon: float | None = Field(default=None, ge=-180, le=180)
    location_source: Literal["GPS", "MAP", "MANUAL"] | None = None
    location_accuracy_m: int | None = Field(default=None, ge=0)
    code: str | None = Field(default=None, min_length=1, max_length=40)
    status: Literal["ACTIVE", "INACTIVE", "MAINTENANCE", "RETIRED"] | None = None
    visibility: Literal["PRIVATE", "SHARED", "PUBLIC_APPROX"] | None = None
    notes: str | None = None
    instrument: Literal["RAIN_GAUGE", "CAN", "CONTAINER", "NONE"] | None = None
    orifice_diameter_cm: Decimal | None = Field(default=None, ge=3, le=100)


class GaugeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    establishment_id: uuid.UUID
    code: str
    name: str
    lat: float
    lon: float
    location_source: str
    gauge_type: str
    instrument: str = "RAIN_GAUGE"
    orifice_diameter_cm: Decimal | None = None
    status: str
    visibility: str
    day_boundary_local: time
    timezone: str
    location_accuracy_m: int | None = None
    notes: str | None = None
    establishment_name: str = ""
    client_name: str | None = None
    department_name: str | None = None
    warnings: list[str] = []


class ObservationIn(BaseModel):
    gauge_id: uuid.UUID
    observation_date: date
    rainfall_mm: Decimal
    measurement_status: MeasurementStatus | None = None  # si falta, se deduce de rainfall_mm
    observed_at: datetime | None = None
    comment: str | None = Field(default=None, max_length=2000)
    client_operation_id: uuid.UUID | None = None
    confirm_extreme: bool = False
    reading_qualifier: Literal["TRACE", "OVERFLOW", "LIGHT", "MODERATE", "HEAVY"] | None = None

    @field_validator("rainfall_mm", mode="before")
    @classmethod
    def _mm(cls, v):
        try:
            return parse_mm(v)
        except RainValueError as e:
            raise ValueError(str(e))


class CorrectionIn(BaseModel):
    rainfall_mm: Decimal
    reason: str = Field(min_length=3, max_length=1000)
    comment: str | None = None
    confirm_extreme: bool = False
    reading_qualifier: Literal["TRACE", "OVERFLOW"] | None = None

    @field_validator("rainfall_mm", mode="before")
    @classmethod
    def _mm(cls, v):
        try:
            return parse_mm(v)
        except RainValueError as e:
            raise ValueError(str(e))


class RejectIn(BaseModel):
    reason: str = Field(min_length=3, max_length=1000)


class ObservationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    gauge_id: uuid.UUID
    observation_date: date
    rainfall_mm: Decimal
    measurement_status: str
    reading_qualifier: str | None = None
    observed_at: datetime | None
    recorded_at: datetime
    source_type: str
    validation_status: str
    comment: str | None
    client_operation_id: uuid.UUID | None


class RevisionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    revision_number: int
    previous_payload: dict | None
    new_payload: dict
    reason: str
    changed_by_user_id: uuid.UUID
    changed_at: datetime


class DayOut(BaseModel):
    date: date
    status: MeasurementStatus
    rainfall_mm: Decimal | None  # None cuando MISSING o reporte sin medición — nunca 0
    qualifier: str | None = None  # TRACE | OVERFLOW ("al menos") | LIGHT | MODERATE | HEAVY


class SummaryOut(BaseModel):
    gauge_id: uuid.UUID
    date_from: date
    date_to: date
    days_in_period: int
    days_with_data: int
    days_missing: int
    days_with_rain: int
    days_zero: int
    total_observed_mm: Decimal
    max_daily_mm: Decimal | None
    mean_per_observed_day_mm: Decimal | None = Field(
        description="Promedio sobre días CON dato (no días calendario).")
    coverage_pct: float
    label: str


class MonthOut(BaseModel):
    month: str  # YYYY-MM
    days_in_period: int = Field(description="Días del mes dentro del rango consultado")
    days_with_data: int
    days_missing: int
    days_with_rain: int
    total_observed_mm: Decimal
    max_daily_mm: Decimal | None
    coverage_pct: float
    complete: bool = Field(description="True si todos los días del mes en el rango tienen dato")


class Period(BaseModel):
    total_mm: Decimal | None = Field(description="Acumulado observado; None si no hubo ningún día con dato")
    days_with_data: int
    days_in_period: int
    at_least: bool = False          # algún día rebalsó: el total es un mínimo
    days_reported_rain: int = 0     # días con "llovió" sin medir (no suman mm)


class PublicGaugeOut(BaseModel):
    id: uuid.UUID
    establishment_name: str
    name: str
    lat: float = Field(description="Latitud APROXIMADA (celda de ~2 km)")
    lon: float = Field(description="Longitud APROXIMADA (celda de ~2 km)")
    location_precision: str = "APPROX_2KM"
    department_id: uuid.UUID | None = None
    department_name: str | None = None
    gauge_type: str
    instrument: str = "RAIN_GAUGE"
    last_observation_date: date | None
    last_rainfall_mm: Decimal | None
    day_status: str
    day_mm: Decimal | None
    day_qualifier: str | None = None
    yday_status: str = "MISSING"          # ayer (D60)
    yday_mm: Decimal | None = None
    yday_qualifier: str | None = None
    d7: Period
    d30: Period


class NetworkSummaryOut(BaseModel):
    date_from: date
    date_to: date
    stations_public: int
    stations_with_data: int
    mean: float | None
    median: float | None
    min: float | None
    max: float | None
    note: str = "Resume acumulados por estación. No es la suma de lluvia de la región."


class TerritoryOut(BaseModel):
    id: uuid.UUID
    name: str
    short_name: str
    label_lat: float
    label_lon: float
    seat: str | None
    territory_type: str
    geometry: dict


class TerritoriesOut(BaseModel):
    attribution: str
    territories: list[TerritoryOut]


class DepartmentSummaryOut(BaseModel):
    id: uuid.UUID
    name: str
    stations_public: int
    stations_with_data: int
    median: float | None
    mean: float | None
    min: float | None
    max: float | None


class DepartmentSummariesOut(BaseModel):
    date_from: date
    date_to: date
    note: str = ("Resumen de los acumulados de cada pluviómetro del departamento (mediana, promedio, mínimo, máximo). "
                 "No es la lluvia total caída en el departamento.")
    departments: list[DepartmentSummaryOut]


class RemDayOut(DayOut):
    coverage_hours: int | None = None   # horas registradas por la estación ese día (24 = completo)
    quality_flag: str | None = None     # PARCIAL (<20 h: el total puede quedar corto) | AISLADO (≥100 mm sin respaldo)


class RemStationOut(BaseModel):
    external_id: str
    name: str
    lat: float
    lon: float
    elevation_m: int | None = None
    department_name: str | None
    partial_days: int = 0
    isolated_days: int = 0
    active: bool
    day_mm: Decimal | None          # lluvia del último día; None = sin dato (nunca 0)
    period_mm: Decimal | None       # acumulado del período sobre días con dato; None si no hubo ninguno
    days_with_data: int
    days_in_period: int
    last_data_date: date | None
    series_from: date | None
    portal_series_from: date | None = None   # inicio de la serie en el portal de la ULP
    mean_annual_mm: int | None = None        # media de años completos (≥350 días de ≥20 h), sin imposibles ni aislados
    full_years: int | None = None
    partial_days_history: int | None = None
    isolated_extremes: int | None = None


class RemStationsOut(BaseModel):
    provider: str
    attribution: str
    date_from: date
    date_to: date
    last_import_at: datetime | None
    stations: list[RemStationOut]


EventKind = Literal["HAIL", "FROST", "WIND"]
EventIntensity = Literal["LEVE", "MODERADO", "FUERTE"]


class EventIn(BaseModel):
    gauge_id: uuid.UUID
    observation_date: date
    kind: EventKind
    intensity: EventIntensity
    comment: str | None = Field(default=None, max_length=500)


class EventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    gauge_id: uuid.UUID
    observation_date: date
    kind: str
    intensity: str
    comment: str | None = None


class PublicEventOut(BaseModel):
    observation_date: date
    kind: str
    intensity: str
    lat: float
    lon: float
    department_name: str | None = None
