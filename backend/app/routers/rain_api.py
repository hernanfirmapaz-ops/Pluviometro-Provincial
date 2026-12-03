"""Lluvia por ubicación para otras apps (RotaTerra, Complemento a RotaTerra) — D56.

GET /public/rain/near?lat&lon&from&to: serie diaria con la estación REM más cercana (≤30 km), los pluviómetros
compartidos a ≤15 km (ubicación aproximada, sin nombres) y una estimación por día con su fuente declarada. Nunca se
inventa un valor: sin dato = null y la fuente lo dice.
"""
from datetime import date, timedelta
from decimal import Decimal
from statistics import median

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import get_db
from ..domain import neighbors as nb
from ..domain import rem
from ..domain.privacy import approx_location
from ..domain.rain import MeasurementStatus, day_value
from ..models import ExternalObservation, ExternalStation, RainObservation
from .public import _public_gauges, today_local
from .rem import ATTR

router = APIRouter(tags=["lluvia por ubicación"])
GAUGE_RADIUS_KM = 15
ESTIMATE_RADIUS_KM = 10
MAX_DAYS = 366
MEASURED = (MeasurementStatus.RECORDED_RAIN, MeasurementStatus.RECORDED_ZERO)


@router.get("/public/rain/near")
def rain_near(lat: float = Query(ge=-90, le=90), lon: float = Query(ge=-180, le=180),
              date_from: date = Query(alias="from"), date_to: date = Query(alias="to"), db: Session = Depends(get_db)):
    if date_from > date_to or date_to > today_local() or (date_to - date_from).days >= MAX_DAYS:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, f"Rango inválido: hasta {MAX_DAYS} días y sin fechas futuras.")
    days = [date_from + timedelta(days=i) for i in range((date_to - date_from).days + 1)]

    # Estación REM más cercana con algún dato en el período
    rem_out = None
    for s, k in nb.nearby(db.scalars(select(ExternalStation).where(ExternalStation.active)).all(), lat, lon):
        rows = {e.observation_date: e for e in db.scalars(select(ExternalObservation).where(
            ExternalObservation.station_id == s.id, ExternalObservation.observation_date.between(date_from, date_to)))}
        if rows:
            rem_out = {"station_id": s.external_id, "name": s.name, "km": round(k, 1), "lat": s.lat, "lon": s.lon,
                       "daily": [_rem_day(d, rows.get(d)) for d in days]}
            break

    # Pluviómetros compartidos cercanos (ubicación aproximada ±2 km; sin nombre ni dueño)
    near = []
    for g in _public_gauges(db):
        alat, alon = approx_location(g.id, g.lat, g.lon)
        k = rem.km(lat, lon, alat, alon)
        if k <= GAUGE_RADIUS_KM:
            near.append((g, round(k, 1), alat, alon))
    near.sort(key=lambda x: x[1])
    obs = {}
    if near:
        for o in db.scalars(select(RainObservation).where(RainObservation.gauge_id.in_([g.id for g, *_ in near]),
                                                         RainObservation.observation_date.between(date_from, date_to))):
            obs[(o.gauge_id, o.observation_date)] = o
    gauges_out = []
    for i, (g, k, alat, alon) in enumerate(near, 1):
        daily = []
        for d in days:
            o = obs.get((g.id, d))
            if o is None:
                daily.append({"date": d, "status": "MISSING", "mm": None, "instrument": g.instrument}); continue
            st, mm = day_value(MeasurementStatus(o.measurement_status), o.rainfall_mm)
            daily.append({"date": d, "status": st.value, "mm": mm, "qualifier": o.reading_qualifier, "instrument": g.instrument})
        gauges_out.append({"ref": f"P{i}", "km": k, "lat": alat, "lon": alon, "instrument": g.instrument, "daily": daily})

    # Estimación diaria: mediana de pluviómetros medidos a ≤10 km; si no hay, la REM con día completo y sin marca
    est = []
    for j, d in enumerate(days):
        vals = [Decimal(x["daily"][j]["mm"]) for x in gauges_out if x["km"] <= ESTIMATE_RADIUS_KM
                and x["daily"][j]["status"] in {m.value for m in MEASURED} and x["daily"][j].get("qualifier") != "OVERFLOW"]
        if vals:
            est.append({"date": d, "mm": round(Decimal(median(vals)), 1),
                        "source": f"mediana de {len(vals)} pluviómetro(s) a ≤{ESTIMATE_RADIUS_KM} km"}); continue
        r = rem_out["daily"][j] if rem_out else None
        if r and r["mm"] is not None and r["complete"] and r["flag"] is None:
            est.append({"date": d, "mm": r["mm"], "source": f"REM {rem_out['name']} ({rem_out['km']} km)"})
        else:
            est.append({"date": d, "mm": None, "source": "sin dato"})

    return {"location": {"lat": lat, "lon": lon}, "date_from": date_from, "date_to": date_to,
            "estimate": est, "rem": rem_out, "gauges": gauges_out,
            "notes": ["Pluviómetros: ubicación aproximada (±2 km), sin nombres. 'REPORTED_*' = aviso sin medir (mm = null).",
                      "REM: día de 0 a 24 h; 'complete' = ≥20 h registradas; flag PARCIAL/AISLADO según D33.",
                      "Estimación: nunca se inventa un valor; sin fuente válida = null."],
            "attribution": [ATTR, "Pluviómetro Provincial de San Luis — aportes de productores"]}


def _rem_day(d: date, e: ExternalObservation | None) -> dict:
    if e is None:
        return {"date": d, "mm": None, "hours": 0, "complete": False, "flag": None, "mm_9to9": None}
    return {"date": d, "mm": e.rainfall_mm, "hours": e.coverage_hours, "complete": (e.coverage_hours or 0) >= rem.FULL_DAY_HOURS,
            "flag": e.quality_flag, "mm_9to9": e.rainfall_9to9_mm}
