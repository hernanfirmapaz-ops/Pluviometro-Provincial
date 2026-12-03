"""REM San Luis (Universidad de La Punta): catálogo, lectura de los CSV oficiales, cobertura y control de calidad.

Formatos REALES de clima.sanluis.gob.ar/ObtenerCsv.aspx, verificados el 02/12/2026 desde un navegador en San Luis
(cp1252, separador ';', decimal con punto):

* tipo=InformeTemp&fechaDesde=AAAAMMDDhh&fechahasta=AAAAMMDDhh → UNA fila por estación (las 59) con
  "Estación";"Precipitación (mm)";"Horas Calculadas";"Máxima";"Mínima" para la ventana pedida. Es la fuente principal:
  un pedido por día trae toda la red y dice cuántas horas registró cada estación (00→23 = día calendario, 24 h).
* tipo=Mensual&estacion=ID → una fila por día, fecha DD/MM/AAAA (día primero). OJO: un día sin ninguna hora
  registrada (o anterior a la instalación) aparece como "0.00" con las temperaturas vacías: es un CERO FALSO.
  Temperaturas vacías = día incompleto. El día en curso también viene parcial.
"""
from __future__ import annotations

import csv
import gzip
import json
import math
import unicodedata
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path
from urllib.request import Request, urlopen

DATA = Path(__file__).resolve().parent.parent / "data"
CSV_URL = "https://clima.sanluis.gob.ar/ObtenerCsv.aspx"
MAX_PLAUSIBLE_DAILY_MM = Decimal("400")   # más que esto en un día = error de sensor (Bajada Nueva 19/05/2014: 98.302,5 mm)
FULL_DAY_HOURS = 20                        # con menos horas registradas el día es PARCIAL (el total puede quedar corto)
SUSPECT_MM = Decimal("100")                # desde acá se contrasta con las estaciones vecinas
NEIGHBOR_KM = 60
FLAG_PARTIAL = "PARCIAL"
FLAG_ISOLATED = "AISLADO"                  # ≥100 mm y ninguna vecina con dato completo llega a max(50 mm, 1/3 del valor)

NS = __import__("uuid").UUID("0b6f1e9a-5a51-4c3c-9d5e-2f6b1d0c7a42")


def station_uuid(external_id: str | int):
    import uuid
    return uuid.uuid5(NS, f"REM/{external_id}")


def catalog() -> dict:
    return json.loads((DATA / "rem_estaciones.json").read_text(encoding="utf-8"))


def station_rows() -> list[dict]:
    """Filas de external_stations para las 59 estaciones (las usa la migración 0004 y los tests)."""
    from .territory import locate_department
    c = catalog(); m = c["metadata"]
    return [{"id": station_uuid(s["id"]), "provider": "REM", "external_id": str(s["id"]), "name": s["name"],
             "lat": s["lat"], "lon": s["lon"], "territory_id": locate_department(s["lat"], s["lon"]),
             "operator": m["operator"], "attribution": m["attribution"], "catalog_date": m["catalog_date"],
             "elevation_m": s.get("elevation_m")}
            for s in c["stations"]]


def name_key(s: str) -> str:
    """Clave de nombre sin tildes ni mayúsculas ("Concarán" → "concaran")."""
    s = unicodedata.normalize("NFD", s.strip().strip('"'))
    return " ".join("".join(c for c in s if not unicodedata.combining(c)).lower().split())


def _date(s: str) -> date | None:
    """DD/MM/AAAA[ hh:mm:ss] (formato del portal) o AAAA-MM-DD (copias normalizadas)."""
    s = s.strip().strip('"').split(" ")[0]
    try:
        if "/" in s:
            d, m, y = (int(x) for x in s.split("/"))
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


def _rows(content: bytes | str) -> list[list[str]]:
    text = content.decode("cp1252", errors="replace") if isinstance(content, bytes) else content
    lines = [ln for ln in text.splitlines() if ln.strip() and not ln.startswith("#")]
    if not lines:
        return []
    delim = ";" if lines[0].count(";") >= lines[0].count(",") else ","
    return list(csv.reader(lines, delimiter=delim))


@dataclass(frozen=True)
class DailyValue:
    day: date
    mm: Decimal | None        # None = sin dato
    complete: bool | None     # False = día incompleto (temperaturas vacías); None = el archivo no lo dice


def parse_csv_days(content: bytes | str) -> list[DailyValue]:
    """CSV diario de una estación. Con columnas de temperatura: temperaturas vacías = día incompleto; si además la
    lluvia es 0.00 es un cero falso y se devuelve como sin dato."""
    rows = _rows(content)
    if not rows:
        return []
    head = [h.strip().strip('"').lower() for h in rows[0]]
    i_f = next((i for i, h in enumerate(head) if "fecha" in h), -1)
    i_p = next((i for i, h in enumerate(head) if "precip" in h or "lluvia" in h), -1)
    i_t = [i for i, h in enumerate(head) if h.startswith("temp")]
    if i_f < 0 or i_p < 0:
        return []
    # Solo si la estación mide temperatura (alguna fila la trae) las temperaturas vacías indican día incompleto.
    if i_t and not any(any(i < len(r) and r[i].strip() for i in i_t) for r in rows[1:]):
        i_t = []
    out: dict[date, DailyValue] = {}
    for r in rows[1:]:
        if len(r) <= max(i_f, i_p):
            continue
        d = _date(r[i_f])
        if not d:
            continue
        mm = _mm(r[i_p])
        complete = None
        if i_t:
            complete = any(i < len(r) and r[i].strip() for i in i_t)
            if not complete and mm is not None and mm == 0:
                mm = None   # cero falso: día sin registros
        out[d] = DailyValue(d, mm, complete)
    return [out[k] for k in sorted(out)]


def parse_csv(content: bytes | str) -> list[tuple[date, Decimal | None]]:
    """(fecha, mm | None) por día, aplicando la regla del cero falso."""
    return [(v.day, v.mm) for v in parse_csv_days(content)]


def parse_informe(content: bytes | str) -> dict[str, tuple[Decimal | None, int]]:
    """Informe por horas de toda la red → {clave de nombre: (mm | None, horas registradas)}."""
    rows = _rows(content)
    if not rows:
        return {}
    head = [name_key(h) for h in rows[0]]
    try:
        i_n = next(i for i, h in enumerate(head) if h.startswith("estacion"))
        i_p = next(i for i, h in enumerate(head) if h.startswith("precip"))
        i_h = next(i for i, h in enumerate(head) if h.startswith("horas"))
    except StopIteration:
        return {}
    out = {}
    for r in rows[1:]:
        if len(r) <= max(i_n, i_p, i_h):
            continue
        try:
            hours = int(r[i_h].strip() or 0)
        except ValueError:
            hours = 0
        out[name_key(r[i_n])] = (_mm(r[i_p]) if hours > 0 else None, hours)
    return out


def coverage_42() -> dict:
    p = DATA / "rem_42_cobertura.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {"sin_dato": [], "parcial": {}}


def history_42() -> list[tuple[date, Decimal | None]]:
    """Serie histórica de Villa Mercedes (estación 42), copia versionada (D-006), sin los ceros falsos (días sin
    ninguna hora registrada según el informe por horas del portal)."""
    with gzip.open(DATA / "rem_42_diaria.csv.gz", "rt", encoding="utf-8") as f:
        rows = parse_csv(f.read())
    no_data = {date.fromisoformat(d) for d in coverage_42()["sin_dato"]}
    return [(d, None if d in no_data else mm) for d, mm in rows]


def series_summary() -> dict:
    """Resumen de la serie de cada estación (relevado del portal el 02/12/2026, ver docs/REM.md)."""
    p = DATA / "rem_series_resumen.json"
    return json.loads(p.read_text(encoding="utf-8"))["stations"] if p.exists() else {}


def _get(url: str, timeout: float) -> bytes:
    req = Request(url, headers={"User-Agent": "PluviometroProvincialSanLuis/1.0", "Accept": "text/csv"})
    with urlopen(req, timeout=timeout) as r:  # noqa: S310 (URL fija del organismo)
        return r.read()


def fetch_day(d: date, timeout: float = 20) -> bytes:
    """Toda la red para un día calendario (00 a 23 h). ~0,1 s por pedido."""
    return _get(f"{CSV_URL}?tipo=InformeTemp&fechaDesde={d:%Y%m%d}00&fechahasta={d:%Y%m%d}23", timeout)


def fetch_9to9(d: date, timeout: float = 20) -> bytes:
    """Toda la red, de las 9 h del día anterior a las 8:59 h de `d` (24 h): la ventana de una lectura de la mañana."""
    p = d - timedelta(days=1)
    return _get(f"{CSV_URL}?tipo=InformeTemp&fechaDesde={p:%Y%m%d}09&fechahasta={d:%Y%m%d}08", timeout)


def fetch_station(external_id: str, d1: date, d2: date, timeout: float = 60) -> bytes:
    return _get(f"{CSV_URL}?tipo=Mensual&estacion={external_id}&fechaDesde={d1:%Y%m%d}&fechahasta={d2:%Y%m%d}", timeout)


def km(lat1, lon1, lat2, lon2) -> float:
    r = math.radians
    a = math.sin(r(lat2 - lat1) / 2) ** 2 + math.cos(r(lat1)) * math.cos(r(lat2)) * math.sin(r(lon2 - lon1) / 2) ** 2
    return 2 * 6371 * math.asin(math.sqrt(a))


def isolated(mm: Decimal, me: tuple[float, float], neighbors: list[tuple[float, float, Decimal | None, int]]) -> bool | None:
    """¿Un valor ≥100 mm sin respaldo de las vecinas (≤60 km, día completo)? None = no hay vecinas para contrastar.
    Criterio surgido de revisar los 76 días ≥100 mm de 2007–2026 (docs/REM.md)."""
    near = [n for n in neighbors if n[2] is not None and n[3] >= FULL_DAY_HOURS and km(me[0], me[1], n[0], n[1]) <= NEIGHBOR_KM]
    if not near:
        return None
    best = max(n[2] for n in near)
    return best < max(Decimal("50"), mm / 3)


def default_window(today: date, days: int) -> tuple[date, date]:
    return today - timedelta(days=days - 1), today
