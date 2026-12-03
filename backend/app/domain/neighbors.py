"""Control contra la red oficial (D47): cada lectura de un productor se compara con las estaciones REM cercanas.

No bloquea ni corrige nada: marca "DIFERENCIA" para que el productor (y el administrador) revise la lectura.
Como no sabemos aún a qué hora lee cada productor, se acepta la lectura si coincide con CUALQUIERA de tres ventanas de
la estación: el día calendario, la ventana 9→9 h que termina ese día y la que termina el día siguiente (cubre a quien
anota la lluvia de ayer con la fecha de hoy y viceversa). Umbrales iniciales, a calibrar con datos reales.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal

from .rem import FULL_DAY_HOURS, km

RADIUS_KM = 30
MAX_STATIONS = 3
# (tolerancia absoluta mm, tolerancia relativa al mayor de los dos): más margen para medidores caseros
TOLERANCE = {"RAIN_GAUGE": (Decimal(10), Decimal("0.6")), "CAN": (Decimal(15), Decimal("0.7")),
             "CONTAINER": (Decimal(15), Decimal("0.7"))}
TRACE_MM = Decimal("0.5")


@dataclass(frozen=True)
class Window:
    label: str          # "día (0 a 24 h)", "lectura de las 9 h de ese día", "lectura de las 9 h del día siguiente"
    mm: Decimal


@dataclass(frozen=True)
class StationRef:
    name: str
    km: float
    windows: list[Window]


def windows_for(rows: dict, d: date) -> list[Window]:
    """rows: {fecha: (mm día, horas, mm 9a9, horas 9a9)} de una estación. Solo ventanas con registro completo."""
    out = []
    r = rows.get(d)
    if r and r[0] is not None and (r[1] or 0) >= FULL_DAY_HOURS:
        out.append(Window("día (0 a 24 h)", Decimal(r[0])))
    if r and r[2] is not None and (r[3] or 0) >= FULL_DAY_HOURS:
        out.append(Window("lectura de las 9 h de ese día", Decimal(r[2])))
    n = rows.get(d + timedelta(days=1))
    if n and n[2] is not None and (n[3] or 0) >= FULL_DAY_HOURS:
        out.append(Window("lectura de las 9 h del día siguiente", Decimal(n[2])))
    return out


def _close(own: Decimal, rem_mm: Decimal, instrument: str, overflow: bool) -> tuple[bool, Decimal]:
    abs_tol, rel = TOLERANCE.get(instrument, TOLERANCE["RAIN_GAUGE"])
    diff = max(Decimal(0), own - rem_mm) if overflow else abs(own - rem_mm)   # rebalse: puede haber llovido más
    return diff < max(abs_tol, rel * max(own, rem_mm)), diff


def compare(own_mm: Decimal, qualifier: str | None, instrument: str, refs: list[StationRef]) -> dict:
    """Veredicto para una lectura medida. refs: estaciones a ≤30 km, de la más cercana a la más lejana."""
    refs = [r for r in refs if r.windows][:MAX_STATIONS]
    if not refs:
        return {"verdict": "SIN_REFERENCIA"}
    own = TRACE_MM if qualifier == "TRACE" else Decimal(own_mm)
    overflow = qualifier == "OVERFLOW"
    best = None
    for r in refs:
        for w in r.windows:
            ok, diff = _close(own, w.mm, instrument, overflow)
            if best is None or diff < best[1]:
                best = (r, diff, w, ok)
    r, _, w, ok = best
    return {"verdict": "COINCIDE" if ok else "DIFERENCIA", "station": r.name, "km": round(r.km, 1),
            "window": w.label, "rem_mm": w.mm}


def nearby(stations, lat: float, lon: float) -> list[tuple[object, float]]:
    near = sorted(((s, km(lat, lon, s.lat, s.lon)) for s in stations), key=lambda x: x[1])
    return [(s, k) for s, k in near if k <= RADIUS_KM][:MAX_STATIONS]


# --- 9 a 9 h en vivo (D50): la importación llega hasta ayer, pero quien lee a la mañana compara con la ventana
# que terminó hoy a las 9. Se pide al portal una vez cada 15 min como máximo (toda la red en un solo pedido).
_LIVE: dict = {}
LIVE_TTL_S = 900


def live_9to9(d: date, fetch) -> dict:
    """{clave de estación: (mm, horas)} de la ventana 9→9 que termina `d`; {} si el portal no responde."""
    import time

    from .rem import parse_informe
    hit = _LIVE.get(d)
    if hit and time.monotonic() - hit[0] < LIVE_TTL_S:
        return hit[1]
    try:
        data = parse_informe(fetch(d))
    except Exception:
        data = {}
    _LIVE[d] = (time.monotonic(), data)
    return data


# --- Lluvia normal (D52): media histórica de la estación REM más cercana para las mismas fechas de otros años ---
NORMAL_MIN_COVERAGE = 0.9      # un año cuenta si la estación tuvo dato completo en ≥90 % de los días del período


def shift_year(d: date, years: int) -> date:
    try:
        return d.replace(year=d.year + years)
    except ValueError:          # 29/02 en año no bisiesto
        return d.replace(year=d.year + years, day=28)


def normal(series: dict, d1: date, d2: date, first_year: int, last_year: int) -> dict | None:
    """series: {fecha: mm} solo con días de registro completo. Para cada año Y, suma [d1, d2] corrido a Y.
    Devuelve media, mínimo y máximo de los años con cobertura suficiente; None si hay menos de 5 años."""
    n_days = (d2 - d1).days + 1
    totals = []
    for y in range(first_year, last_year + 1):
        a, b = shift_year(d1, y - d2.year), shift_year(d2, y - d2.year)
        vals = [series[a + timedelta(days=i)] for i in range((b - a).days + 1) if a + timedelta(days=i) in series]
        if len(vals) >= NORMAL_MIN_COVERAGE * n_days:
            totals.append((y, sum(vals, Decimal(0))))
    if len(totals) < 5:
        return None
    vals = [t for _, t in totals]
    return {"years": len(totals), "first_year": totals[0][0], "last_year": totals[-1][0],
            "mean_mm": round(sum(vals, Decimal(0)) / len(vals), 1), "min_mm": min(vals), "max_mm": max(vals)}
