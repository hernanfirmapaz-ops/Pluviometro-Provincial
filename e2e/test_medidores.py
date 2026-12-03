"""E2E: puntos de medición con lata, balde y sin medidor; "rebalsó", "menos de 1 mm" y "llovió" sin medir (D44–D46).

Requiere API en :8000 y `npx vite preview --port 4173`. Datos de prueba marcados DEMO.
"""
import os, uuid
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from playwright.sync_api import sync_playwright

URL = os.environ.get("APP_URL", "http://localhost:4173")
CHROME = os.environ.get("CHROME")
SHOTS = os.environ.get("SHOTS", "/tmp/shots"); os.makedirs(SHOTS, exist_ok=True)
today = datetime.now(ZoneInfo("America/Argentina/San_Luis")).date()
ago = lambda n: (today - timedelta(days=n)).isoformat()
tag = uuid.uuid4().hex[:6]


def nuevo_punto(pg, campo, nombre, medidor, boca=None, primero=False, shot=None):
    if primero:
        pg.click("text=Agregar punto de medición")
    else:
        pg.click("nav.bnav >> text=Pluviómetros"); pg.click("button:has-text('Agregar')")
    pg.wait_for_selector("text=¿Con qué medís la lluvia?")
    pg.fill("input[placeholder='Ej.: La Aguada']", campo); pg.fill("input[placeholder='Ej.: Casco, Lote 12']", nombre)
    pg.click(f".instr .opt:has-text('{medidor}')")
    if boca:
        pg.fill("input[placeholder='30']", boca)
    pg.locator(".map").click(position={"x": 160, "y": 140})
    if shot:
        pg.locator(".instr").scroll_into_view_if_needed(); pg.screenshot(path=f"{SHOTS}/{shot}", full_page=False)
    pg.click("form button:has-text('Guardar')")
    if not primero:
        pg.wait_for_selector(f".gcard:has-text('{nombre}')"); pg.click("nav.bnav >> text=Cargar")
    pg.wait_for_selector("text=Registrar lluvia")


def elegir(pg, nombre):
    pg.select_option("select", label=[o for o in pg.locator("select option").all_inner_texts() if o.startswith(nombre)][0])


with sync_playwright() as p:
    b = p.chromium.launch(**({"executable_path": CHROME} if CHROME else {}))
    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, locale="es-AR")
    ctx.add_init_script("try { localStorage.setItem('pl_tour_visto', '1') } catch (e) {}")
    pg = ctx.new_page(); errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto(URL + "/#cuenta")
    pg.fill("input[autocomplete=name]", "Medidores DEMO"); pg.fill("input[type=email]", f"med-{tag}@ejemplo.com.ar")
    pg.fill("input[type=password]", "clave-segura-9"); pg.click("text=Crear cuenta y entrar")
    pg.wait_for_selector("text=No hace falta pluviómetro")

    # 1) Lata: guía visible; rebalse y "menos de 1 mm"
    nuevo_punto(pg, f"Lata DEMO {tag}", "Lata", "Lata o recipiente", primero=True, shot="med_1_elegir_lata.png")
    assert "Mide con: Lata" in pg.locator("form").inner_text()
    pg.fill("input[type=date]", ago(1)); pg.fill("input.mm", "110"); pg.check("text=Rebalsó (llovió al menos esto)")
    pg.click("form button:has-text('Guardar')"); pg.wait_for_selector("text=Guardado: al menos 110,0 mm")
    pg.fill("input[type=date]", ago(2)); pg.click("text=Llovió menos de 1 mm"); pg.wait_for_selector("text=llovió menos de 1 mm el")
    pg.wait_for_selector("table.hist >> text=inap.")
    tabla = pg.locator("table.hist").inner_text()
    assert "≥ 110,0" in tabla and "inap." in tabla, tabla
    pg.screenshot(path=f"{SHOTS}/med_2_lata.png", full_page=True)

    # 2) Balde: con la boca, los ml se pasan a mm
    nuevo_punto(pg, f"Balde DEMO {tag}", "Balde", "Balde, botella", boca="30")
    elegir(pg, "Balde")
    pg.fill("input[type=date]", ago(0)); pg.fill("input.mm", "500")
    assert "= 7,1 mm" in pg.locator("form").inner_text()
    pg.click("form button:has-text('Guardar')"); pg.wait_for_selector("text=Guardado: 7,1 mm")

    # 3) Sin medidor: solo "llovió / no llovió", también sin señal
    nuevo_punto(pg, f"Sin medidor DEMO {tag}", "Casa", "No tengo con qué medir")
    elegir(pg, "Casa")
    form = pg.locator("form").inner_text()
    assert "Llovió" in form and pg.locator("input.mm").count() == 0
    pg.screenshot(path=f"{SHOTS}/med_3_sin_medidor.png", full_page=False)
    pg.fill("input[type=date]", ago(0)); pg.click("button.chip:has-text('Mucho')")
    ctx.set_offline(True)
    pg.click("form button:text-is('Llovió')"); pg.wait_for_selector("text=quedó guardado en este celular")
    assert "Llovió (sin medir) · mucho" in pg.locator(".pending").inner_text()
    ctx.set_offline(False)
    pg.wait_for_selector(".pending", state="detached", timeout=30000)
    pg.fill("input[type=date]", ago(1)); pg.click("form button:text-is('No llovió')"); pg.wait_for_selector("text=Guardado: No llovió (sin medir)")
    pg.wait_for_selector("table.hist >> text=no llovió")
    tabla = pg.locator("table.hist").inner_text()
    assert "llovió" in tabla and "no llovió" in tabla, tabla

    # 4) Mapa público: el aviso sin medir se ve, no suma mm
    pg.click("nav.bnav >> text=Mapa"); pg.click("button.chip:text-is('Hoy')")
    fila = pg.locator("table.aportes tbody tr", has_text=f"Sin medidor DEMO {tag}").inner_text()
    assert "llovió" in fila, fila
    pg.locator("table.aportes tbody tr", has_text=f"Sin medidor DEMO {tag}").get_by_role("button").click()
    pg.wait_for_selector(".leaflet-marker-icon .mk.rep")             # se acerca: el aviso se ve como marcador propio
    fila = pg.locator("table.aportes tbody tr", has_text=f"Balde DEMO {tag}").inner_text()
    assert "7,1" in fila, fila
    pg.click("button.chip:text-is('7 días')")
    fila = pg.locator("table.aportes tbody tr", has_text=f"Lata DEMO {tag}").inner_text()
    assert "≥110,0" in fila, fila
    pg.screenshot(path=f"{SHOTS}/med_4_mapa.png", full_page=False)
    assert not errors, errors
    b.close()
print("OK e2e medidores: lata (rebalse, <1 mm), balde (ml→mm), sin medidor (offline) y mapa")
