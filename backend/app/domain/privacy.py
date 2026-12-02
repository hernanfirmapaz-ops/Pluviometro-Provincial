"""Ubicación aproximada para el mapa público (SDD §2.1, §14.2).

El punto se lleva al centro de una celda de 0,02° (~2,2 km N-S, ~1,9 km E-O en San Luis) y se le suma
un corrimiento fijo derivado del id del pluviómetro (hasta ~0,4 km) para que dos pluviómetros de la misma
celda no queden superpuestos. El resultado no depende de las coordenadas exactas dentro de la celda,
así que no permite reconstruirlas. Es determinístico: el punto público no "salta" entre consultas.
"""
import hashlib
import math
import uuid

CELL_DEG = 0.02
JITTER_DEG = 0.004


def approx_location(gauge_id: uuid.UUID, lat: float, lon: float) -> tuple[float, float]:
    clat = (math.floor(lat / CELL_DEG) + 0.5) * CELL_DEG
    clon = (math.floor(lon / CELL_DEG) + 0.5) * CELL_DEG
    h = hashlib.sha256(gauge_id.bytes).digest()
    jlat = (h[0] / 255 - 0.5) * 2 * JITTER_DEG
    jlon = (h[1] / 255 - 0.5) * 2 * JITTER_DEG
    return round(clat + jlat, 4), round(clon + jlon, 4)


def km_between(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = math.radians
    a = math.sin(r(lat2 - lat1) / 2) ** 2 + math.cos(r(lat1)) * math.cos(r(lat2)) * math.sin(r(lon2 - lon1) / 2) ** 2
    return 2 * 6371 * math.asin(math.sqrt(a))
