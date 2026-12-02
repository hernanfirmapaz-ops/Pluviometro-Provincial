"""Departamentos (IGN SIG 250): ubicación de pluviómetros y resumen por departamento."""
from datetime import timedelta

from app.domain.territory import locate_department, read_departments
from app.routers.public import today_local

from .conftest import make_gauge, register

API = "/api/v1"
NOMBRE = {d["id"]: d["name"] for d in read_departments()}


def d(n):
    return (today_local() - timedelta(days=n)).isoformat()


def obs(client, h, gid, day, mm):
    assert client.post(f"{API}/observations", json={"gauge_id": gid, "observation_date": day, "rainfall_mm": mm},
                       headers=h).status_code == 201


def test_nueve_departamentos_y_ciudades_conocidas():
    assert len(read_departments()) == 9
    casos = {(-33.6757, -65.4578): "General Pedernera",          # Villa Mercedes
             (-33.3017, -66.3378): "Juan Martín de Pueyrredón",  # San Luis capital
             (-32.3466, -65.0139): "Junín",                      # Merlo
             (-34.7590, -65.2533): "Gobernador Dupuy"}           # Buena Esperanza
    for (lat, lon), nombre in casos.items():
        assert NOMBRE[locate_department(lat, lon)] == nombre, (lat, lon)
    assert locate_department(-34.6, -58.4) is None              # Buenos Aires: fuera de San Luis


def test_pluviometro_queda_en_su_departamento_y_cambia_al_moverlo(client):
    h = register(client)
    g = make_gauge(client, h, lat=-33.6757, lon=-65.4578)
    assert g["department_name"] == "General Pedernera"
    g2 = client.patch(f"{API}/gauges/{g['id']}", json={"lat": -32.3466, "lon": -65.0139}, headers=h).json()
    assert g2["department_name"] == "Junín"
    fuera = make_gauge(client, h, code="BA", lat=-34.6, lon=-58.4)
    assert fuera["department_name"] is None


def test_limites_publicos(client):
    r = client.get(f"{API}/public/territories")
    assert r.status_code == 200 and "max-age" in r.headers["cache-control"]
    data = r.json()
    assert "Instituto Geográfico Nacional" in data["attribution"]
    assert len(data["territories"]) == 9 and data["territories"][0]["geometry"]["type"] == "MultiPolygon"
    for t in data["territories"]:   # la etiqueta cae dentro de su propio departamento
        assert NOMBRE[locate_department(t["label_lat"], t["label_lon"])] == t["name"], t["name"]
    assert {t["short_name"] for t in data["territories"]} >= {"Pueyrredón", "Gral. Pedernera"}


def test_resumen_por_departamento_no_suma_y_cuenta_cobertura(client):
    h = register(client)
    a = make_gauge(client, h, code="A", lat=-33.6757, lon=-65.4578)   # General Pedernera
    b = make_gauge(client, h, code="B", lat=-33.70, lon=-65.30)       # General Pedernera
    c = make_gauge(client, h, code="C", lat=-33.60, lon=-65.60)       # General Pedernera, sin datos
    m = make_gauge(client, h, code="M", lat=-32.3466, lon=-65.0139)   # Junín
    e = client.get(f"{API}/establishments", headers=h).json()[0]
    priv = client.post(f"{API}/gauges", json={"establishment_id": e["id"], "code": "P", "name": "Privado",
                                              "lat": -33.65, "lon": -65.40, "visibility": "PRIVATE"}, headers=h).json()
    assert {a["department_name"], b["department_name"], c["department_name"]} == {"General Pedernera"}
    obs(client, h, a["id"], d(1), 10); obs(client, h, a["id"], d(2), 5)
    obs(client, h, b["id"], d(1), 40)
    obs(client, h, m["id"], d(1), 0)
    obs(client, h, priv["id"], d(1), 99)
    r = client.get(f"{API}/public/department-summary?from={d(6)}&to={d(0)}").json()
    deps = {x["name"]: x for x in r["departments"]}
    assert len(deps) == 9 and "No es la lluvia total" in r["note"]
    gp = deps["General Pedernera"]
    assert gp["stations_public"] == 3 and gp["stations_with_data"] == 2           # el privado no cuenta
    assert gp["median"] == 27.5 and gp["min"] == 15.0 and gp["max"] == 40.0     # 15 y 40 → mediana 27,5; nunca 55
    assert deps["Junín"]["stations_with_data"] == 1 and deps["Junín"]["median"] == 0.0   # 0 mm medido ≠ sin dato
    assert deps["Ayacucho"]["stations_public"] == 0 and deps["Ayacucho"]["median"] is None
    p = client.get(f"{API}/public/gauges").json()
    assert {x["department_name"] for x in p} == {"General Pedernera", "Junín"}
    assert client.get(f"{API}/public/department-summary?from={d(0)}&to={d(400)}").status_code == 422
