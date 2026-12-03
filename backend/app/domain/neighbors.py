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
    label: str          # "día", "9 a 9 h (lectura de ese día)", "9 a 9 h (lectura del día siguiente)"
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
        out.append(Window("día calendario", Decimal(r[0])))
    if r and r[2] is not None and (r[3] or 0) >= FULL_DAY_HOURS:
        out.append(Window("9 a 9 h que termina ese día", Decimal(r[2])))
    n = rows.get(d + timedelta(days=1))
    if n and n[2] is not None and (n[3] or 0) >= FULL_DAY_HOURS:
        out.append(Window("9 a 9 h que termina al día siguiente", Decimal(n[2])))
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
