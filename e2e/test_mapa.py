"""E2E: mapa de aportes público, privacidad y panel de administrador.

Requiere API en :8000 (Postgres), `npx vite preview --port 4173` y DATABASE_URL para el CLI de admin.
Datos de prueba marcados DEMO.
"""
import os, subprocess, sys, uuid
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
import httpx
from playwright.sync_api import sync_playwright

URL = os.environ.get("APP_URL", "http://localhost:4173")
API = URL + "/api/v1"
CHROME = os.environ.get("CHROME")
SHOTS = os.environ.get("SHOTS", "/tmp/shots"); os.makedirs(SHOTS, exist_ok=True)
BACKEND = os.path.join(os.path.dirname(__file__), "..", "backend")
hoy = datetime.now(ZoneInfo("America/Argentina/San_Luis")).date()
d = lambda n: (hoy - timedelta(days=n)).isoformat()
tag = uuid.uuid4().hex[:6]

def productor(nombre, campo, pluvios, consent=True):
    c = httpx.Client(base_url=API, timeout=20)
    t = c.post("/auth/register", json={"email": f"{tag}-{campo.split()[0].lower()}@ejemplo.com.ar", "password": "clave-segura-9",
                                       "display_name": nombre, "share_consent": consent}).json()
    h = {"Authorization": "Bearer " + t["access_token"]}
    e = c.post("/establishments", json={"name": campo}, headers=h).json()
    ids = []
    for code, lat, lon, vis, serie in pluvios:
        g = c.post("/gauges", json={"establishment_id": e["id"], "code": code, "name": code.title(), "lat": lat, "lon": lon,
                                    "visibility": vis}, headers=h).json()
        for n, mm in serie.items():
            r = c.post("/observations", json={"gauge_id": g["id"], "observation_date": d(n), "rainfall_mm": mm}, headers=h)
            assert r.status_code == 201, r.text
        ids.append(g["id"])
    return ids

# Tres productores: dos comparten, uno privado. Coordenadas exactas que NO deben aparecer en el mapa.
productor(f"Ana Gómez DEMO {tag}", f"Estancia Norte {tag}", [("casco", -33.21357, -65.71357, "PUBLIC_APPROX", {0: "12", 1: "0", 3: "35"})])
productor(f"Luis Díaz DEMO {tag}", f"La Aguada {tag}", [("lote", -34.11357, -65.21357, "PUBLIC_APPROX", {1: "8", 5: "4"})])
productor(f"Privado DEMO {tag}", f"Reservado {tag}", [("priv", -33.61357, -66.11357, "PRIVATE", {0: "99"})], consent=False)

with sync_playwright() as p:
    b = p.chromium.launch(**({"executable_path": CHROME} if CHROME else {}))
    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, accept_downloads=True)
    ctx.add_init_script("try { localStorage.setItem('pl_tour_visto', '1') } catch (e) {}")
    pg = ctx.new_page(); errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))

    # 1) Mapa público, sin cuenta, desde el link #mapa
    pg.goto(URL + "/#mapa"); pg.wait_for_selector("text=Aportes · 7 días")
    pg.wait_for_selector(f"text=Estancia Norte {tag}")
    rows = pg.locator("table.aportes tbody tr")
    texto = pg.locator("body").inner_text()
    assert f"Reservado {tag}" not in texto, "pluviómetro privado visible"
    for secreto in ["Ana Gómez", "Luis Díaz", "13357", "21357", "11357"]:
        assert secreto not in texto and secreto not in pg.content(), secreto
    fila = rows.filter(has_text=f"Estancia Norte {tag}").inner_text()
    assert "47,0" in fila and "3/7 d" in fila, fila                              # 12+0+35 en 7 días, 3 días con dato
    orden = [r.split("\n")[0] for r in rows.all_inner_texts()]
    assert orden.index(f"Estancia Norte {tag}") < orden.index(f"La Aguada {tag}"), "ordenado de mayor a menor"
    pg.wait_for_selector(".leaflet-marker-icon .mk, .leaflet-marker-icon .cl")   # marcadores o grupos
    pg.screenshot(path=f"{SHOTS}/mapa_1_publico.png", full_page=True)

    wa = pg.locator("a.wa").get_attribute("href")
    assert wa.startswith("https://wa.me/?text=") and "%23mapa" in wa, wa      # link al mapa listo para WhatsApp
    pg.click(f"text=La Aguada {tag}"); pg.wait_for_selector(".ficha")
    assert "12,0" in pg.locator(".ficha .mini").inner_text()
    pg.click("text=Hoy"); pg.wait_for_selector(".mk.r-1")     # La Aguada no midió hoy → "s/d", no 0
    pg.screenshot(path=f"{SHOTS}/mapa_2_ficha_hoy.png", full_page=True)
    assert "mediana" in pg.locator(".netsum").inner_text()
    # "Ayer" (D60): La Aguada midió 8 mm ayer; Estancia Norte, 0
    pg.click(".chips >> text=Ayer"); pg.wait_for_selector("text=Aportes · ayer")
    rows = pg.locator("table.aportes tbody tr")
    assert "8,0" in rows.filter(has_text=f"La Aguada {tag}").inner_text()
    assert "0,0" in rows.filter(has_text=f"Estancia Norte {tag}").inner_text()
    assert "8,0" in pg.locator(".ficha .mini").inner_text()                     # la ficha también muestra "ayer"

    # Vista por departamento: 9 departamentos con límites del IGN; la ficha resume sin sumar.
    pg.click(".seg >> text=Departamentos"); pg.wait_for_selector(".deplbl")
    assert pg.locator(".deplbl").count() == 9
    pg.click("table.aportes >> text=General Pedernera"); pg.wait_for_selector("text=No es la lluvia total caída en el departamento")
    assert "Instituto Geográfico Nacional" in pg.locator(".leaflet-control-attribution").inner_text()
    pg.screenshot(path=f"{SHOTS}/mapa_4_departamentos.png", full_page=True)
    pg.click(".seg >> text=Pluviómetros"); pg.wait_for_selector(".leaflet-marker-icon .mk, .leaflet-marker-icon .cl")

    # 2) Registro con consentimiento → admin por CLI → panel
    pg.click("text=Ingresar o registrarme")
    pg.fill("input[autocomplete=name]", "Hernán DEMO"); email = f"{tag}-admin@ejemplo.com.ar"
    pg.fill("input[type=email]", email); pg.fill("input[type=password]", "clave-segura-9")
    assert pg.locator(".check input").is_checked()
    pg.click("text=Crear cuenta y entrar"); pg.wait_for_selector("text=Agregar punto de medición")
    subprocess.run([sys.executable, "-m", "app.cli", "make-admin", email], cwd=BACKEND, check=True, env=os.environ)
    pg.reload(); pg.click("header >> text=Admin"); pg.wait_for_selector("text=Administración de la red")
    with pg.expect_download() as dl:
        pg.click("text=Descargar CSV")
    csv = open(dl.value.path(), encoding="utf-8").read()
    assert "-33.21357" in csv and "-33.61357" in csv and "99.00" in csv, "el admin ve todo, exacto e incluso privado"
    pg.screenshot(path=f"{SHOTS}/mapa_3_admin.png", full_page=True)
    assert not errors, errors
    print("OK mapa de aportes, privacidad y admin")
    b.close()
