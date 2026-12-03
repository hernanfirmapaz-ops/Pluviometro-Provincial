"""API de lluvia por ubicación para RotaTerra (D56)."""
from datetime import date, timedelta
from pathlib import Path

from app.rem_import import import_rem
from app.routers.public import today_local

from .conftest import register

API = "/api/v1"
INFORME = (Path(__file__).parent / "rem_informe_30-11-2026_real.csv").read_bytes()   # VM 22,90 mm


def test_lluvia_cerca_combina_rem_y_pluviometros(client):
    import_rem(client.session_factory(), date(2026, 11, 30), date(2026, 11, 30), fetch_day=lambda d: INFORME)
    h = register(client)
    e = client.post(f"{API}/establishments", json={"name": "Campo DEMO"}, headers=h).json()
    mk = lambda code, lat, vis="PUBLIC_APPROX": client.post(f"{API}/gauges", json={"establishment_id": e["id"], "code": code, "name": code,
                                                                   "lat": lat, "lon": -65.47, "visibility": vis}, headers=h).json()
    a, b, priv = mk("A", -33.70), mk("B", -33.71), mk("C", -33.69, "PRIVATE")
    post = lambda g, d, mm, st=None: client.post(f"{API}/observations", json={"gauge_id": g["id"], "observation_date": d,
                                                                             "rainfall_mm": mm, **({"measurement_status": st} if st else {})}, headers=h)
    post(a, "2026-11-30", "20"); post(b, "2026-11-30", "26"); post(priv, "2026-11-30", "99")
    post(a, "2026-11-29", "0", "REPORTED_RAIN")
    r = client.get(f"{API}/public/rain/near", params={"lat": -33.70, "lon": -65.47, "from": "2026-11-28", "to": "2026-11-30"})
    assert r.status_code == 200
    j = r.json()
    assert j["rem"]["name"] == "Villa Mercedes" and float(j["rem"]["daily"][2]["mm"]) == 22.9 and j["rem"]["daily"][2]["complete"]
    assert len(j["gauges"]) == 2 and "99" not in str(j["gauges"])                      # el privado no aparece
    assert all("name" not in g and "id" not in g for g in j["gauges"])                   # sin nombres ni ids
    est = {x["date"]: x for x in j["estimate"]}
    assert float(est["2026-11-30"]["mm"]) == 23.0 and "mediana de 2" in est["2026-11-30"]["source"]
    assert est["2026-11-29"]["mm"] is None and est["2026-11-29"]["source"] == "sin dato"   # aviso sin medir: no se inventa
    rep = [g["daily"][1] for g in j["gauges"] if g["daily"][1]["status"] == "REPORTED_RAIN"]   # el orden depende de la
    assert len(rep) == 1 and rep[0]["mm"] is None                                              # ubicación aproximada


def test_lluvia_cerca_solo_rem_y_rangos(client):
    import_rem(client.session_factory(), date(2026, 11, 30), date(2026, 11, 30), fetch_day=lambda d: INFORME)
    j = client.get(f"{API}/public/rain/near", params={"lat": -33.68, "lon": -65.45, "from": "2026-11-30", "to": "2026-11-30"}).json()
    assert j["gauges"] == [] and j["estimate"][0]["source"].startswith("REM Villa Mercedes")
    lejos = client.get(f"{API}/public/rain/near", params={"lat": -24.0, "lon": -60.0, "from": "2026-11-30", "to": "2026-11-30"}).json()
    assert lejos["rem"] is None and lejos["estimate"][0]["mm"] is None
    fut = (today_local() + timedelta(days=1)).isoformat()
    assert client.get(f"{API}/public/rain/near", params={"lat": -33.7, "lon": -65.4, "from": "2026-01-01", "to": fut}).status_code == 422
    assert client.get(f"{API}/public/rain/near", params={"lat": -33.7, "lon": -65.4, "from": "2024-01-01", "to": "2025-12-31"}).status_code == 422
