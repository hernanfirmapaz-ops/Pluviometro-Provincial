"""Reglas críticas del dominio pluviométrico.

- Cero no es ausencia: RECORDED_ZERO (0 mm medido) ≠ MISSING (sin medición).
- Un día faltante nunca se computa como 0 mm.
- Entre estaciones se resume (media/mediana/mín/máx), nunca se suma.
"""
from __future__ import annotations

import math
import statistics
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation
from enum import Enum


class MeasurementStatus(str, Enum):
    RECORDED_RAIN = "RECORDED_RAIN"
    RECORDED_ZERO = "RECORDED_ZERO"
    MISSING = "MISSING"
    PENDING_REVIEW = "PENDING_REVIEW"
    REJECTED = "REJECTED"


# Estados que se guardan como fila. MISSING nunca se inserta: es la ausencia de fila.
STORABLE = {MeasurementStatus.RECORDED_RAIN, MeasurementStatus.RECORDED_ZERO,
            MeasurementStatus.PENDING_REVIEW, MeasurementStatus.REJECTED}
# Estados que computan en acumulados por defecto.
VALID_FOR_TOTALS = {MeasurementStatus.RECORDED_RAIN, MeasurementStatus.RECORDED_ZERO}

MAX_PLAUSIBLE_MM = Decimal("300")  # advertencia, no rechazo (eventos extremos reales)
HARD_MAX_MM = Decimal("1000")      # límite físico de sanidad del dato


class RainValueError(ValueError):
    pass


def parse_mm(value: str | float | int | Decimal) -> Decimal:
    """Acepta coma o punto decimal. Rechaza negativos, NaN, infinitos y texto."""
    if isinstance(value, bool):
        raise RainValueError("Valor no numérico.")
    raw = str(value).strip().replace(",", ".")
    try:
        d = Decimal(raw)
    except InvalidOperation as e:
        raise RainValueError("Ingresá un número en mm, por ejemplo 12,4.") from e
    if not d.is_finite():
        raise RainValueError("Valor no válido.")
    if d < 0:
        raise RainValueError("La lluvia no puede ser negativa.")
    if d > HARD_MAX_MM:
        raise RainValueError(f"Valor fuera de rango (> {HARD_MAX_MM} mm).")
    return d.quantize(Decimal("0.01"))


def status_for(mm: Decimal) -> MeasurementStatus:
    return MeasurementStatus.RECORDED_ZERO if mm == 0 else MeasurementStatus.RECORDED_RAIN


def check_coherence(status: MeasurementStatus, mm: Decimal | None) -> None:
    if status == MeasurementStatus.MISSING:
        raise RainValueError("MISSING no se guarda como medición: es la ausencia de dato.")
    if status == MeasurementStatus.RECORDED_ZERO and mm != 0:
        raise RainValueError("RECORDED_ZERO exige 0 mm.")
    if status == MeasurementStatus.RECORDED_RAIN and (mm is None or mm <= 0):
        raise RainValueError("RECORDED_RAIN exige más de 0 mm.")


def is_extreme(mm: Decimal) -> bool:
    return mm > MAX_PLAUSIBLE_MM


@dataclass(frozen=True)
class DayValue:
    day: date
    status: MeasurementStatus
    mm: Decimal | None


def calendar(start: date, end: date, rows: dict[date, tuple[MeasurementStatus, Decimal]]) -> list[DayValue]:
    """Expande el período día por día. Los días sin fila quedan MISSING con mm=None (nunca 0)."""
    if end < start:
        raise ValueError("Fecha final anterior a la inicial.")
    out, d = [], start
    while d <= end:
        if d in rows:
            st, mm = rows[d]
            out.append(DayValue(d, st, mm))
        else:
            out.append(DayValue(d, MeasurementStatus.MISSING, None))
        d += timedelta(days=1)
    return out


@dataclass(frozen=True)
class Summary:
    days_in_period: int
    days_with_data: int
    days_missing: int
    days_with_rain: int
    days_zero: int
    total_observed_mm: Decimal
    max_daily_mm: Decimal | None
    mean_per_observed_day_mm: Decimal | None
    coverage_pct: float

    @property
    def label(self) -> str:
        return (f"Acumulado observado: {self.total_observed_mm.normalize():f} mm · "
                f"{self.days_with_data}/{self.days_in_period} días con dato")


def summarize(days: list[DayValue]) -> Summary:
    valid = [d for d in days if d.status in VALID_FOR_TOTALS]
    total = sum((d.mm for d in valid), Decimal("0"))
    n = len(days)
    return Summary(
        days_in_period=n,
        days_with_data=len(valid),
        days_missing=sum(1 for d in days if d.status == MeasurementStatus.MISSING),
        days_with_rain=sum(1 for d in valid if d.status == MeasurementStatus.RECORDED_RAIN),
        days_zero=sum(1 for d in valid if d.status == MeasurementStatus.RECORDED_ZERO),
        total_observed_mm=total,
        max_daily_mm=max((d.mm for d in valid), default=None),
        # denominador: días CON DATO (no días calendario) — documentado en el campo
        mean_per_observed_day_mm=(total / len(valid)).quantize(Decimal("0.01")) if valid else None,
        coverage_pct=round(100 * len(valid) / n, 1) if n else 0.0,
    )


def summarize_stations(totals: list[Decimal]) -> dict:
    """Resumen entre estaciones. Nunca suma: la suma no es lluvia regional."""
    if not totals:
        return {"n_stations": 0, "mean": None, "median": None, "min": None, "max": None}
    fl = [float(t) for t in totals]
    return {
        "n_stations": len(fl),
        "mean": round(statistics.fmean(fl), 1),
        "median": round(statistics.median(fl), 1),
        "min": round(min(fl), 1),
        "max": round(max(fl), 1),
    }


def in_san_luis_region(lat: float, lon: float) -> bool:
    """Caja aproximada de San Luis + margen. Solo advertencia, no bloqueo."""
    return -36.2 <= lat <= -31.8 and -67.6 <= lon <= -64.7


def valid_wgs84(lat: float, lon: float) -> bool:
    return (not math.isnan(lat) and not math.isnan(lon)
            and -90 <= lat <= 90 and -180 <= lon <= 180)
