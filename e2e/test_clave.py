"""E2E: clave olvidada (D50). Pedido por correo (respuesta neutra) y enlace del administrador → clave nueva.

Requiere API en :8000, `npx vite preview --port 4173` y DATABASE_URL. Datos DEMO.
"""
import json, os, urllib.request, uuid
import sqlalchemy as sa
from playwright.sync_api import sync_playwright

URL = os.environ.get("APP_URL", "http://localhost:4173")
API = os.environ.get("API_URL", "http://localhost:8000") + "/api/v1"
CHROME = os.environ.get("CHROME")
SHOTS = os.environ.get("SHOTS", "/tmp/shots"); os.makedirs(SHOTS, exist_ok=True)
INIT = "try { localStorage.setItem('pl_tour_visto', '1') } catch (e) {}"


def post(path, body):
    r = urllib.request.Request(API + path, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(r))


tag = uuid.uuid4().hex[:8]
adm, ana = f"adm-{tag}@ejemplo.com.ar", f"ana-{tag}@ejemplo.com.ar"
post("/auth/register", {"email": adm, "password": "clave-admin-1", "display_name": "Admin DEMO"})
post("/auth/register", {"email": ana, "password": "clave-vieja-1", "display_name": f"Ana {tag} DEMO"})
with sa.create_engine(os.environ["DATABASE_URL"]).begin() as c:
    c.execute(sa.text("update users set is_admin = true where email = :e"), {"e": adm})

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME) if CHROME else p.chromium.launch()
    errors = []

    def page():
        ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, locale="es-AR")
        ctx.add_init_script(INIT); pg = ctx.new_page(); pg.on("pageerror", lambda e: errors.append(str(e))); return pg

    # 1) "¿Olvidaste tu clave?": la respuesta no revela si el correo existe
    pg = page(); pg.goto(URL + "/#cuenta"); pg.click("text=Ya tengo cuenta"); pg.click("text=¿Olvidaste tu clave?")
    pg.fill("input[type=email]", ana); pg.click("text=Mandarme el enlace")
    pg.wait_for_selector("text=Si ese correo tiene cuenta")
    pg.screenshot(path=f"{SHOTS}/clave-1-olvide.png")

    # 2) El administrador genera el enlace (para WhatsApp)
    pa = page(); pa.goto(URL + "/#cuenta"); pa.click("text=Ya tengo cuenta")
    pa.fill("input[type=email]", adm); pa.fill("input[type=password]", "clave-admin-1"); pa.click("button:has-text('Entrar')")
    pa.click("header >> text=Admin"); pa.wait_for_selector("text=Usuarios · clave olvidada")
    pa.fill("input[aria-label='Buscar usuario']", tag); pa.click("form >> text=Buscar")
    pa.on("dialog", lambda d: d.accept())
    pa.click(f"li:has-text('{ana}') >> text=Enlace de clave")
    url = pa.input_value("input[aria-label='Enlace de clave nueva']")
    assert "#clave=" in url and pa.locator("a:has-text('WhatsApp')").get_attribute("href").startswith("https://wa.me/")
    pa.screenshot(path=f"{SHOTS}/clave-2-admin.png", full_page=True)

    # 3) Ana abre el enlace, elige clave nueva y queda adentro; la vieja ya no sirve
    pg.goto(URL + "/#clave=" + url.split("#clave=")[1]); pg.reload()
    pg.wait_for_selector("text=Elegí una clave nueva")
    pg.fill("input[autocomplete=new-password] >> nth=0", "clave-nueva-22"); pg.fill("input[autocomplete=new-password] >> nth=1", "clave-nueva-22")
    pg.click("text=Guardar y entrar"); pg.wait_for_selector("text=Bienvenido"); pg.screenshot(path=f"{SHOTS}/clave-3-adentro.png")
    try:
        post("/auth/login", {"email": ana, "password": "clave-vieja-1"}); raise AssertionError("la clave vieja sigue sirviendo")
    except urllib.error.HTTPError as e:
        assert e.code == 401
    assert post("/auth/login", {"email": ana, "password": "clave-nueva-22"})["access_token"]
    # 4) El enlace es de un solo uso
    pg.goto(URL + "/#clave=" + url.split("#clave=")[1]); pg.reload()
    pg.fill("input[autocomplete=new-password] >> nth=0", "otra-clave-33"); pg.fill("input[autocomplete=new-password] >> nth=1", "otra-clave-33")
    pg.click("text=Guardar y entrar"); pg.wait_for_selector("text=El enlace venció o ya se usó")
    assert not errors, errors
    print("OK clave olvidada (correo neutro + enlace del administrador + un solo uso)")
    b.close()
