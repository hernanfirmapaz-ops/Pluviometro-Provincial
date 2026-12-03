"""E2E: historial (calendario, gráfico, tabla, por mes, filtros) y edición de pluviómetro.

Requiere API en :8000 y `npx vite preview --port 4173`. Datos de prueba marcados DEMO.
"""
import os, uuid
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from playwright.sync_api import sync_playwright

URL = os.environ.get("APP_URL", "http://localhost:4173")
CHROME = os.environ.get("CHROME")
SHOTS = os.environ.get("SHOTS", "/tmp/shots"); os.makedirs(SHOTS, exist_ok=True)
today = datetime.now(ZoneInfo("America/Argentina/San_Luis")).date()  # misma fecha que usa la app
ago = lambda n: (today - timedelta(days=n)).isoformat()

# Serie sintética: lluvias, ceros y huecos (días sin medición) en este mes y los dos anteriores.
SERIE = {ago(0): "3", ago(1): "0", ago(2): "18,5", ago(4): "0", ago(5): "42", ago(9): "7", ago(12): "0",
         ago(35): "25", ago(36): "0", ago(40): "65", ago(70): "12"}

with sync_playwright() as p:
    b = p.chromium.launch(**({"executable_path": CHROME} if CHROME else {}))
    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2)
    ctx.add_init_script("try { localStorage.setItem('pl_tour_visto', '1') } catch (e) {}")
    pg = ctx.new_page(); errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto(URL + "/#cuenta")
    pg.fill("input[autocomplete=name]", "Historial DEMO"); pg.fill("input[type=email]", f"hist-{uuid.uuid4().hex[:8]}@ejemplo.com.ar")
    pg.fill("input[type=password]", "clave-segura-9"); pg.click("text=Crear cuenta y entrar")
    pg.click("text=Agregar punto de medición")
    pg.fill("input[placeholder='Ej.: La Aguada']", "La Aguada DEMO"); pg.fill("input[placeholder='Ej.: Casco, Lote 12']", "Casco")
    pg.locator(".map").click(position={"x": 160, "y": 140}); pg.click("button:has-text('Guardar')")
    pg.wait_for_selector("text=Registrar lluvia")
    pg.evaluate("""async (serie) => {
        const h = {Authorization: 'Bearer ' + localStorage.getItem('pl_a'), 'Content-Type': 'application/json'};
        const g = (await (await fetch('/api/v1/gauges', {headers: h})).json())[0];
        for (const [d, mm] of Object.entries(serie)) {
            const r = await fetch('/api/v1/observations', {method: 'POST', headers: h,
                body: JSON.stringify({gauge_id: g.id, observation_date: d, rainfall_mm: mm})});
            if (!r.ok) throw new Error(await r.text());
        }
    }""", SERIE)

    # Invitar por WhatsApp desde Cargar
    href = pg.locator("a.wa", has_text="Invitar por WhatsApp").get_attribute("href")
    assert href.startswith("https://wa.me/?text=") and "llovi%C3%B3%20en%20tu%20campo" in href, href
    pg.locator(".invite").scroll_into_view_if_needed(); pg.screenshot(path=f"{SHOTS}/share_1_invitar.png")

    # Historial: calendario del mes, con 0 ≠ sin medición
    pg.click("nav.bnav >> text=Historial"); pg.wait_for_selector(".grid7 .cell")
    pg.wait_for_selector("text=acumulado observado")
    total30 = sum(float(v.replace(",", ".")) for d, v in SERIE.items() if d >= ago(29))
    big = pg.locator(".big b").inner_text()
    assert big == f"{total30:.1f}".replace(".", ",") + " mm", (big, total30)
    pg.screenshot(path=f"{SHOTS}/hist_1_calendario.png", full_page=True)
    miss, zero = pg.locator(".cell.r-1").count(), pg.locator(".cell.r0").count()
    pg.click("[aria-label='Mes anterior']"); pg.wait_for_timeout(600)
    miss += pg.locator(".cell.r-1").count(); zero += pg.locator(".cell.r0").count()
    assert miss > 0 and zero > 0, (miss, zero)   # "sin medición" y "0 mm" se ven distintos
    pg.screenshot(path=f"{SHOTS}/hist_1b_calendario_mes_anterior.png", full_page=True)

    pg.click("role=tab[name='Gráfico']"); pg.wait_for_selector(".chart svg .bar")
    pg.screenshot(path=f"{SHOTS}/hist_2_grafico.png", full_page=True)

    pg.click("text=12 meses"); pg.click("role=tab[name='Por mes']"); pg.wait_for_selector(".mrow")
    assert pg.locator(".mrow").count() >= 3
    txt = pg.locator(".mbars").inner_text()
    assert "incompleto" in txt and "sin datos" in txt, txt   # mes sin mediciones ≠ 0 mm
    pg.screenshot(path=f"{SHOTS}/hist_3_por_mes.png", full_page=True)

    pg.click("text=Elegir fechas")
    pg.fill("input[type=date] >> nth=0", ago(5)); pg.fill("input[type=date] >> nth=1", ago(1))
    pg.click("role=tab[name='Tabla']"); pg.wait_for_timeout(700)
    assert pg.locator(".big b").inner_text() == "60,5 mm", pg.locator(".big b").inner_text()   # 42+0+18,5+0 ; día 3 sin dato
    assert "1 sin medición" in pg.locator(".cov").inner_text()
    pg.screenshot(path=f"{SHOTS}/hist_4_tabla_fechas.png", full_page=True)

    # Pluviómetros: editar nombre y mover ubicación
    pg.click("nav.bnav >> text=Pluviómetros"); pg.wait_for_selector("text=Editar o mover")
    pg.click("text=Editar o mover"); pg.fill("input[maxlength='120']", "Casco norte")
    pg.locator(".map").click(position={"x": 250, "y": 200})
    pg.wait_for_selector("text=La ubicación cambia desde ahora")
    pg.click("text=Guardar cambios"); pg.wait_for_selector("h2:has-text('Casco norte')")
    assert "marcado en mapa" in pg.locator(".gcard").inner_text()
    pg.screenshot(path=f"{SHOTS}/hist_5_pluviometros.png", full_page=True)
    assert not errors, errors
    print("OK historial y pluviómetros")
    b.close()
