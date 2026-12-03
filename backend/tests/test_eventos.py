"""Granizo, helada y viento (D54) y cliente del establecimiento (D55)."""
from .conftest import register

API = "/api/v1"


def _punto(client, h, publico=True, cliente=None):
    e = client.post(f"{API}/establishments", json={"name": "La Aguada DEMO", "client_name": cliente}, headers=h).json()
    return client.post(f"{API}/gauges", json={"establishment_id": e["id"], "code": "P1", "name": "Casco DEMO",
                                              "lat": -33.70, "lon": -65.47,
                                              "visibility": "PUBLIC_APPROX" if publico else "PRIVATE"}, headers=h).json()


def test_eventos_alta_cambio_y_baja(client):
    h = register(client)
    g = _punto(client, h)
    ev = {"gauge_id": g["id"], "observation_date": "2026-11-30", "kind": "HAIL", "intensity": "LEVE"}
    a = client.post(f"{API}/events", json=ev, headers=h).json()
    b = client.post(f"{API}/events", json={**ev, "intensity": "FUERTE", "comment": "piedra grande"}, headers=h).json()
    assert a["id"] == b["id"] and b["intensity"] == "FUERTE"                       # uno por punto, día y tipo
    client.post(f"{API}/events", json={**ev, "kind": "WIND", "intensity": "MODERADO"}, headers=h)
    lst = client.get(f"{API}/gauges/{g['id']}/events", params={"from": "2026-11-01", "to": "2026-11-30"}, headers=h).json()
    assert sorted(x["kind"] for x in lst) == ["HAIL", "WIND"]
    assert client.post(f"{API}/events", json={**ev, "kind": "TORNADO"}, headers=h).status_code == 422
    assert client.post(f"{API}/events", json={**ev, "observation_date": "2099-01-01"}, headers=h).status_code == 422
    otro = register(client, "otro@ejemplo.com.ar")
    assert client.post(f"{API}/events", json=ev, headers=otro).status_code == 404
    assert client.delete(f"{API}/events/{a['id']}", headers=otro).status_code == 404
    assert client.delete(f"{API}/events/{a['id']}", headers=h).status_code == 204
    assert len(client.get(f"{API}/gauges/{g['id']}/events", params={"from": "2026-11-01", "to": "2026-11-30"}, headers=h).json()) == 1


def test_eventos_publicos_con_ubicacion_aproximada(client):
    from app.routers.public import today_local
    hoy = today_local().isoformat()
    h = register(client)
    g = _punto(client, h)
    priv = _punto(client, register(client, "priv@ejemplo.com.ar"), publico=False)
    client.post(f"{API}/events", json={"gauge_id": g["id"], "observation_date": hoy, "kind": "FROST", "intensity": "MODERADO"}, headers=h)
    r = client.get(f"{API}/public/events", params={"days": 7}).json()
    assert len(r) == 1 and r[0]["kind"] == "FROST" and "establishment_name" not in r[0]
    assert (r[0]["lat"], r[0]["lon"]) != (-33.70, -65.47)                           # nunca el punto exacto
    assert priv["id"] not in str(r)


def test_cliente_del_establecimiento(client):
    h = register(client)
    g = _punto(client, h, cliente="Juan Pérez DEMO")
    assert client.get(f"{API}/gauges", headers=h).json()[0]["client_name"] == "Juan Pérez DEMO"
    est = g["establishment_id"]
    r = client.patch(f"{API}/establishments/{est}", json={"name": "La Aguada DEMO", "client_name": "Ana Gómez DEMO"}, headers=h)
    assert r.status_code == 200 and r.json()["client_name"] == "Ana Gómez DEMO"
    assert client.get(f"{API}/gauges", headers=h).json()[0]["client_name"] == "Ana Gómez DEMO"


def test_cambiar_cliente_no_borra_la_descripcion(client):
    h = register(client)
    e = client.post(f"{API}/establishments", json={"name": "El Bajo DEMO", "description": "lote 4"}, headers=h).json()
    r = client.patch(f"{API}/establishments/{e['id']}", json={"name": "El Bajo DEMO", "client_name": "Pérez DEMO"}, headers=h).json()
    assert r["description"] == "lote 4" and r["client_name"] == "Pérez DEMO"


def test_mapa_publico_trae_ayer(client):
    """D60: cada pluviómetro público trae también el dato de ayer (además de hoy, 7 y 30 días)."""
    h = register(client)
    g = _punto(client, h)
    post = lambda d, mm, **kw: client.post(f"{API}/observations", json={"gauge_id": g["id"], "observation_date": d,
                                                                       "rainfall_mm": mm, **kw}, headers=h)
    post("2026-11-19", "12.5"); post("2026-11-20", "3")
    p = {x["id"]: x for x in client.get(f"{API}/public/gauges", params={"on": "2026-11-20"}).json()}[g["id"]]
    assert (p["day_mm"], p["yday_status"], p["yday_mm"]) == ("3.00", "RECORDED_RAIN", "12.50")
    assert float(p["d7"]["total_mm"]) == 15.5
    p = {x["id"]: x for x in client.get(f"{API}/public/gauges", params={"on": "2026-11-22"}).json()}[g["id"]]
    assert p["yday_status"] == "MISSING" and p["yday_mm"] is None
    post("2026-11-21", "0", measurement_status="REPORTED_RAIN")
    p = {x["id"]: x for x in client.get(f"{API}/public/gauges", params={"on": "2026-11-22"}).json()}[g["id"]]
    assert p["yday_status"] == "REPORTED_RAIN" and p["yday_mm"] is None
