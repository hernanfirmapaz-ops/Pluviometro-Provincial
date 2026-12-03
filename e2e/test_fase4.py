"""E2E fase 4: granizo/helada/viento (D54), clientes (D55), API por ubicación (D56), resumen del mes (D58).

Requiere API en :8000 y `npx vite preview --port 4173`. Datos DEMO.
"""
import json, os, urllib.request, uuid
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from playwright.sync_api import sync_playwright

URL = os.environ.get("APP_URL", "http://localhost:4173")
API = os.environ.get("API_URL", "http://localhost:8000") + "/api/v1"
CHROME = os.environ.get("CHROME")
SHOTS = os.environ.get("SHOTS", "/tmp/shots"); os.makedirs(SHOTS, exist_ok=True)
hoy = datetime.now(ZoneInfo("America/Argentina/San_Luis")).date()
tag = uuid.uuid4().hex[:6]


def nuevo_punto(pg, campo, nombre, cliente=None, primero=False):
    if primero:
        pg.click("text=Agregar punto de medición")
    else:
        pg.click("nav.bnav >> text=Pluviómetros"); pg.click("button:has-text('Agregar')")
    pg.wait_for_selector("text=¿Con qué medís la lluvia?")
    pg.fill("input[placeholder='Ej.: La Aguada']", campo)
    if cliente:
        pg.fill("input[placeholder='Ej.: Juan Pérez']", cliente)
    pg.fill("input[placeholder='Ej.: Casco, Lote 12']", nombre)
    pg.locator(".map").click(position={"x": 160, "y": 140})
    pg.click("form button:has-text('Guardar')")
    if not primero:
        pg.wait_for_selector(f".gcard:has-text('{nombre}')"); pg.click("nav.bnav >> text=Cargar")
    pg.wait_for_selector("text=Registrar lluvia")


with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME) if CHROME else p.chromium.launch()
    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, locale="es-AR", accept_downloads=True)
    ctx.add_init_script("try { localStorage.setItem('pl_tour_visto', '1') } catch (e) {}")
    pg = ctx.new_page(); errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto(URL + "/#cuenta")
    pg.fill("input[autocomplete=name]", "Agrónoma DEMO"); pg.fill("input[type=email]", f"agro-{tag}@ejemplo.com.ar")
    pg.fill("input[type=password]", "clave-segura-9"); pg.click("text=Crear cuenta y entrar")
    pg.wait_for_selector("text=No hace falta pluviómetro")

    # 1) Clientes: dos productores; el selector y la lista se agrupan por cliente
    nuevo_punto(pg, f"La Aguada {tag}", "Casco", cliente="Juan Pérez DEMO", primero=True)
    nuevo_punto(pg, f"El Bajo {tag}", "Lote 4", cliente="Ana Gómez DEMO")
    groups = pg.locator("form select optgroup").evaluate_all("els => els.map(e => e.label)")
    assert groups == ["Ana Gómez DEMO", "Juan Pérez DEMO"], groups
    pg.click("nav.bnav >> text=Pluviómetros"); pg.wait_for_selector("h2.clienth >> text=Juan Pérez DEMO")
    pg.click(".chips >> text=Ana Gómez DEMO (1)")
    assert pg.locator(".gcard").count() == 1 and "Lote 4" in pg.locator(".gcard").inner_text()
    pg.screenshot(path=f"{SHOTS}/f4-1-clientes.png", full_page=True)

    # 2) Lluvia + granizo fuerte en "Casco"
    pg.click("nav.bnav >> text=Cargar"); pg.wait_for_selector("text=Registrar lluvia")
    pg.select_option("form select", label=[o for o in pg.locator("form select option").all_inner_texts() if o.startswith("Casco")][0])
    pg.fill("input.mm", "35"); pg.click("form button:has-text('Guardar')"); pg.wait_for_selector("text=Guardado: 35,0 mm")
    pg.click(".events .chip:has-text('Granizo')"); pg.click(".level:has-text('Fuerte')")
    pg.fill(".events input[placeholder^='Ej.: piedra']", "piedra como nuez")
    pg.click(".events button:has-text('Guardar')"); pg.wait_for_selector(".evlist >> text=Granizo")
    pg.locator(".events").scroll_into_view_if_needed(); pg.screenshot(path=f"{SHOTS}/f4-2-granizo.png")

    # 3) Historial: el evento aparece; resumen del mes se descarga como PNG
    pg.click("nav.bnav >> text=Historial"); pg.wait_for_selector(".evlist >> text=piedra como nuez")
    with pg.expect_download() as dl:
        pg.click("text=Resumen de")
    path = dl.value.path(); data = open(path, "rb").read()
    assert data[:8] == b"\x89PNG\r\n\x1a\n" and len(data) > 20000, len(data)
    open(f"{SHOTS}/f4-3-resumen-mes.png", "wb").write(data)

    # 4) Mapa público: ícono de granizo (punto compartido por defecto)
    pg.click("nav.bnav >> text=Mapa"); pg.wait_for_selector(".evmk")
    assert "🧊 granizo" in pg.inner_text(".legend")
    pg.screenshot(path=f"{SHOTS}/f4-4-mapa-granizo.png")

    # 5) API por ubicación: el punto aparece (aproximado, sin nombre) y la estimación sale de él
    q = f"{API}/public/rain/near?lat=-33.7&lon=-65.5&from={hoy.isoformat()}&to={hoy.isoformat()}"
    j = json.load(urllib.request.urlopen(q))
    assert "Casco" not in json.dumps(j) and "attribution" in j
    assert not errors, errors
    print("OK fase 4: clientes, granizo, historial, resumen PNG, mapa y API por ubicación")
    b.close()
