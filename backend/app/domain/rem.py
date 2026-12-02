"""REM San Luis (Universidad de La Punta): catálogo de estaciones, lectura del CSV oficial e importación.

Formato del CSV de clima.sanluis.gob.ar/ObtenerCsv.aspx (Windows-1252): columnas "Fecha" (MM/DD/AAAA hh:mm:ss),
"Precipitación", temperaturas. Un valor vacío, "-" o "s/d" = sin dato (nunca 0). Parser adaptado del conector de
Complemento a RotaTerra (geoprocessing/rainfall/rem_sanluis.py), del mismo autor.
"""
from __future__ import annotations

import csv
import gzip
import io
import json
import math
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Callable
from urllib.request import Request, urlopen

DATA = Path(__file__).resolve().parent.parent / "data"
CSV_URL = "https://clima.sanluis.gob.ar/ObtenerCsv.aspx"
MAX_PLAUSIBLE_DAILY_MM = Decimal("400")  # por encima se descarta como error de transmisión (se informa)


NS = __import__("uuid").UUID("0b6f1e9a-5a51-4c3c-9d5e-2f6b1d0c7a42")


def station_uuid(external_id: str | int):
    import uuid
    return uuid.uuid5(NS, f"REM/{external_id}")


def station_rows() -> list[dict]:
    """Filas de external_stations para las 59 estaciones (las usa la migración 0004 y los tests)."""
    from .territory import locate_department
    c = catalog(); m = c["metadata"]
    return [{"id": station_uuid(s["id"]), "provider": "REM", "external_id": str(s["id"]), "name": s["name"],
             "lat": s["lat"], "lon": s["lon"], "territory_id": locate_department(s["lat"], s["lon"]),
             "operator": m["operator"], "attribution": m["attribution"], "catalog_date": m["catalog_date"]}
            for s in c["stations"]]


def catalog() -> dict:
    return json.loads((DATA / "rem_estaciones.json").read_text(encoding="utf-8"))


def _date(s: str) -> date | None:
    s = s.strip().strip('"').split(" ")[0]
    try:
        if "/" in s:
            m, d, y = (int(x) for x in s.split("/"))
            return date(y, m, d)
        y, m, d = (int(x) for x in s.split("-"))
        return date(y, m, d)
    except (ValueError, TypeError):
        return None


def _mm(s: str) -> Decimal | None:
    v = s.strip().strip('"').replace(",", ".")
    if not v or v in ("-",) or v.lower() in ("s/d", "null", "nan"):
        return None
    try:
        d = Decimal(v)
    except Exception:
        return None
    if not d.is_finite() or d < 0:
        return None
    return d.quantize(Decimal("0.01"))


def parse_csv(content: bytes | str) -> list[tuple[date, Decimal | None]]:
    """Devuelve (fecha, mm | None) por fila, ordenado. None = sin dato ese día."""
    text = content.decode("cp1252", errors="replace") if isinstance(content, bytes) else content
    rows = [r for r in csv.reader(io.StringIO(text)) if r and not r[0].startswith("#")]
    if not rows:
        return []
    head = [h.strip().strip('"').lower() for h in rows[0]]
    i_f = next((i for i, h in enumerate(head) if "fecha" in h), -1)
    i_p = next((i for i, h in enumerate(head) if "precip" in h or "lluvia" in h), -1)
    if i_f < 0 or i_p < 0:
        return []
    out = {}
    for r in rows[1:]:
        if len(r) <= max(i_f, i_p):
            continue
        d = _date(r[i_f])
        if d:
            out[d] = _mm(r[i_p])
    return sorted(out.items())


def history_42() -> list[tuple[date, Decimal | None]]:
    """Serie histórica de Villa Mercedes (estación 42), copia versionada (D-006)."""
    with gzip.open(DATA / "rem_42_diaria.csv.gz", "rt", encoding="utf-8") as f:
        return parse_csv(f.read())


def fetch_station(external_id: str, d1: date, d2: date, timeout: float = 20) -> bytes:
    url = f"{CSV_URL}?tipo=Mensual&estacion={external_id}&fechaDesde={d1:%Y%m%d}&fechahasta={d2:%Y%m%d}"
    req = Request(url, headers={"User-Agent": "PluviometroProvincialSanLuis/1.0", "Accept": "text/csv"})
    with urlopen(req, timeout=timeout) as r:  # noqa: S310 (URL fija del organismo)
        return r.read()


def fetch_many(ids: list[str], d1: date, d2: date, fetcher: Callable[[str, date, date], bytes] = fetch_station,
               workers: int = 6) -> dict[str, list[tuple[date, Decimal | None]] | Exception]:
    """Descarga en paralelo (pocas conexiones a la vez para no cargar el servidor de la ULP)."""
    def one(i):
        try:
            return i, parse_csv(fetcher(i, d1, d2))
        except Exception as e:  # una estación caída no frena al resto
            return i, e
    with ThreadPoolExecutor(max_workers=workers) as ex:
        return dict(ex.map(one, ids))


def km(lat1, lon1, lat2, lon2) -> float:
    r = math.radians
    a = math.sin(r(lat2 - lat1) / 2) ** 2 + math.cos(r(lat1)) * math.cos(r(lat2)) * math.sin(r(lon2 - lon1) / 2) ** 2
    return 2 * 6371 * math.asin(math.sqrt(a))


def default_window(today: date, days: int) -> tuple[date, date]:
    return today - timedelta(days=days - 1), today
