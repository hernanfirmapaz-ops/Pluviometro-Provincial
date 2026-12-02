"""Departamentos de San Luis (IGN SIG 250) y ubicación de cada pluviómetro en su departamento."""
import json
import uuid
from functools import lru_cache
from pathlib import Path

from shapely.geometry import Point, shape
from shapely.prepared import prep

DATA = Path(__file__).resolve().parent.parent / "data" / "san_luis_departamentos.geojson"
# Id estable por departamento (derivado del id de la fuente) para que migración, tests y datos coincidan.
NS = uuid.UUID("6f1d3c56-2a8e-4f0b-9c2e-5a1b7d9e0c11")


def read_departments() -> list[dict]:
    fc = json.loads(DATA.read_text(encoding="utf-8"))
    meta = fc["metadata"]
    return [{
        "id": uuid.uuid5(NS, f"san_luis/departamento/{f['properties']['source_id']}"),
        "name": f["properties"]["name"], "official_name": f["properties"]["official_name"],
        "seat": f["properties"]["cabecera"], "territory_type": "DEPARTMENT",
        "official_code": str(f["properties"]["source_id"]), "boundary": f["geometry"],
        "source_name": meta["source_name"], "source_version": "SIG 250", "source_date": meta["source_date"],
    } for f in fc["features"]]


@lru_cache(maxsize=1)
def _index():
    return [(d["id"], prep(shape(d["boundary"]))) for d in read_departments()]


SHORT = {"Libertador General San Martín": "Lib. Gral. San Martín", "Juan Martín de Pueyrredón": "Pueyrredón",
         "General Pedernera": "Gral. Pedernera", "Coronel Pringles": "Cnel. Pringles", "Gobernador Dupuy": "Gdor. Dupuy"}


@lru_cache(maxsize=64)
def label_point(geometry_json: str) -> tuple[float, float]:
    """Punto interior más alejado del borde (para poner la etiqueta dentro del departamento)."""
    from shapely.ops import polylabel
    g = shape(json.loads(geometry_json))
    part = max(getattr(g, "geoms", [g]), key=lambda x: x.area)
    p = polylabel(part, tolerance=0.005)
    return round(p.y, 4), round(p.x, 4)


def locate_department(lat: float, lon: float) -> uuid.UUID | None:
    """Departamento que contiene el punto exacto, o None si está fuera de San Luis."""
    p = Point(lon, lat)
    for tid, g in _index():
        if g.covers(p):
            return tid
    return None
