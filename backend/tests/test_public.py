"""Mapa de aportes (público) y panel de administrador."""
import uuid
from datetime import timedelta

from app.domain.privacy import approx_location, km_between
from app.routers.public import today_local

from .conftest import make_gauge, register

API = "/api/v1"


def obs(client, h, gid, day, mm):
    r = client.post(f"{API}/observations", json={"gauge_id": gid, "observation_date": day, "rainfall_mm": mm}, headers=h)
    assert r.status_code == 201, r.text


def d(n):
    return (today_local() - timedelta(days=n)).isoformat()


def test_ubicacion_aproximada_estable_y_cercana():
    gid = uuid.uuid4()
    lat, lon = -33.67891, -65.45678
    a = approx_location(gid, lat, lon)
    assert a == approx_location(gid, lat, lon), "debe ser determinística"
    assert a != (round(lat, 4), round(lon, 4))
    assert km_between(lat, lon, *a) < 2.5
    # Dos puntos distintos dentro de la misma celda dan el mismo punto público: no se puede reconstruir el exacto.
    assert approx_location(gid, -33.6705, -65.4505) == approx_location(gid, -33.6795, -65.4595)


def test_mapa_publico_sin_login_y_sin_datos_privados(client):
    h = register(client, "prod@ejemplo.com.ar", "Juan Pérez DEMO")
    pub = make_gauge(client, h, code="PUB", lat=-33.67891, lon=-65.45678)
    e = client.get(f"{API}/establishments", headers=h).json()[0]
    priv = client.post(f"{API}/gauges", json={"establishment_id": e["id"], "code": "PRIV", "name": "Privado",
                                              "lat": -33.5, "lon": -65.3, "visibility": "PRIVATE"}, headers=h).json()
    obs(client, h, pub["id"], d(0), "12,5")
    obs(client, h, pub["id"], d(1), 0)
    obs(client, h, pub["id"], d(20), 30)
    obs(client, h, priv["id"], d(0), 99)

    r = client.get(f"{API}/public/gauges")          # sin token
    assert r.status_code == 200
    data = r.json()
    assert [g["id"] for g in data] == [pub["id"]], "el privado no aparece"
    g = data[0]
    assert g["establishment_name"] == "Campo DEMO" and g["location_precision"] == "APPROX_2KM"
    assert (g["lat"], g["lon"]) != (-33.67891, -65.45678)
    assert km_between(-33.67891, -65.45678, g["lat"], g["lon"]) < 2.5
    assert g["day_status"] == "RECORDED_RAIN" and g["day_mm"] == "12.50"
    assert g["d7"] == {"total_mm": "12.50", "days_with_data": 2, "days_in_period": 7, "at_least": False, "days_reported_rain": 0}
    assert g["d30"]["total_mm"] == "42.50" and g["d30"]["days_with_data"] == 3
    texto = r.text
    for secreto in ["Juan", "prod@", "-33.67891", "-65.45678", "99.00"]:
        assert secreto not in texto, secreto

    assert client.get(f"{API}/public/gauges/{priv['id']}/daily?from={d(5)}&to={d(0)}").status_code == 404
    daily = client.get(f"{API}/public/gauges/{pub['id']}/daily?from={d(2)}&to={d(0)}").json()
    assert [x["status"] for x in daily] == ["MISSING", "RECORDED_ZERO", "RECORDED_RAIN"]


def test_sin_dato_no_es_cero_en_el_mapa(client):
    h = register(client)
    g = make_gauge(client, h)
    p = client.get(f"{API}/public/gauges").json()[0]
    assert p["day_status"] == "MISSING" and p["day_mm"] is None
    assert p["d30"]["total_mm"] is None and p["last_observation_date"] is None


def test_dejar_de_compartir_y_retirado_salen_del_mapa(client):
    h = register(client)
    g = make_gauge(client, h)
    assert len(client.get(f"{API}/public/gauges").json()) == 1
    client.patch(f"{API}/gauges/{g['id']}", json={"visibility": "PRIVATE"}, headers=h)
    assert client.get(f"{API}/public/gauges").json() == []
    client.patch(f"{API}/gauges/{g['id']}", json={"visibility": "PUBLIC_APPROX", "status": "RETIRED"}, headers=h)
    assert client.get(f"{API}/public/gauges").json() == []


def test_resumen_de_red_no_suma(client):
    h = register(client)
    a = make_gauge(client, h, code="A")
    b = make_gauge(client, h, code="B")
    c = make_gauge(client, h, code="C")
    obs(client, h, a["id"], d(1), 10)
    obs(client, h, b["id"], d(1), 30)
    s = client.get(f"{API}/public/network-summary?from={d(6)}&to={d(0)}").json()
    assert s["stations_public"] == 3 and s["stations_with_data"] == 2
    assert s["mean"] == 20.0 and s["median"] == 20.0 and s["min"] == 10.0 and s["max"] == 30.0
    assert "sum" not in s and "total" not in s


def test_consentimiento_en_registro(client):
    h = register(client)
    assert client.get(f"{API}/me", headers=h).json()["share_consent_at"] is not None
    r = client.post(f"{API}/auth/register", json={"email": "no@ejemplo.com.ar", "password": "clave-segura-1",
                                                  "display_name": "Sin compartir", "share_consent": False})
    me = client.get(f"{API}/me", headers={"Authorization": f"Bearer {r.json()['access_token']}"}).json()
    assert me["share_consent_at"] is None and me["is_admin"] is False


def test_admin_descarga_todo_con_coordenadas_exactas(client):
    from app.models import User
    from app.db import get_db
    from app.main import app
    h = register(client, "prod@ejemplo.com.ar", "Juan Pérez DEMO")
    ha = register(client, "hernan@ejemplo.com.ar", "Hernán DEMO")
    e = client.post(f"{API}/establishments", json={"name": "La Aguada DEMO"}, headers=h).json()
    priv = client.post(f"{API}/gauges", json={"establishment_id": e["id"], "code": "PRIV", "name": "Privado",
                                              "lat": -33.51234, "lon": -65.31234, "visibility": "PRIVATE"}, headers=h).json()
    obs(client, h, priv["id"], d(0), "7,5")
    url = f"{API}/admin/observations.csv?from={d(3)}&to={d(0)}"
    assert client.get(url, headers=ha).status_code == 404, "sin rol admin no existe"
    assert client.get(url).status_code == 401
    db = next(app.dependency_overrides[get_db]())
    u = db.query(User).filter_by(email="hernan@ejemplo.com.ar").one(); u.is_admin = True; db.commit()
    r = client.get(url, headers=ha)
    assert r.status_code == 200
    lines = r.text.strip().splitlines()
    assert lines[1].startswith("observation_date,rainfall_mm")
    assert "-33.51234" in lines[2] and "7.50" in lines[2] and "Juan Pérez DEMO" in lines[2] and "PRIVATE" in lines[2]
    st = client.get(f"{API}/admin/stats", headers=ha).json()
    assert st["users"] == 2 and st["gauges"] == 1 and st["gauges_public"] == 0 and st["observations"] == 1


def test_admin_por_variable_de_entorno(client, monkeypatch):
    from app.config import settings
    monkeypatch.setattr(settings, "admin_emails", "Hernan@Ejemplo.com.ar, otro@x.com")
    h = register(client, "hernan@ejemplo.com.ar", "Hernán DEMO")
    assert client.get(f"{API}/me", headers=h).json()["is_admin"] is True
    h2 = register(client, "comun@ejemplo.com.ar", "Común DEMO")
    assert client.get(f"{API}/me", headers=h2).json()["is_admin"] is False
    assert client.get(f"{API}/admin/stats", headers=h).status_code == 200


def test_cors_y_url_de_base():
    from app.config import Settings
    s = Settings(cors_origins="pluvio-web.onrender.com, https://otro.ar/", jwt_secret="x" * 40)
    assert s.cors_list == ["https://pluvio-web.onrender.com", "https://otro.ar"]


def test_limite_de_consultas_publicas(client, monkeypatch):
    from app.config import settings
    monkeypatch.setattr(settings, "public_rate_per_minute", 5)
    codes = [client.get(f"{API}/public/gauges").status_code for _ in range(7)]
    assert codes[:5] == [200] * 5 and codes[5:] == [429, 429]
    r = client.get(f"{API}/public/territories")
    assert r.status_code == 429 and int(r.headers["retry-after"]) >= 1 and "Demasiadas" in r.json()["detail"]
    h = register(client, "lim@ejemplo.com.ar")
    assert client.get(f"{API}/gauges", headers=h).status_code == 200, "la API con cuenta no se limita"
