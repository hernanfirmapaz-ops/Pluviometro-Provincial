"""Recuperación de clave (D50)."""
import time
from datetime import datetime, timedelta, timezone

from app import password_reset as pr
from app.config import settings
from app.models import AuditLog, PasswordReset, User

from .conftest import register

API = "/api/v1"


def _token_from(sent: list) -> str:
    return sent[-1][2].split("#clave=")[1]


def test_olvide_y_reset(client, monkeypatch):
    sent = []
    monkeypatch.setattr(pr, "send_email", lambda to, name, url: sent.append((to, name, url)) or True)
    h_vieja = register(client)
    # Mismo mensaje exista o no el correo (no revela cuentas); a uno inexistente no se manda nada
    a = client.post(f"{API}/auth/forgot", json={"email": "nadie@ejemplo.com.ar"})
    b = client.post(f"{API}/auth/forgot", json={"email": "ANA@ejemplo.com.ar"})
    assert a.status_code == b.status_code == 200 and a.json() == b.json() and len(sent) == 1
    assert sent[0][0] == "ana@ejemplo.com.ar" and sent[0][2].startswith(settings.app_url)
    tok = _token_from(sent)
    s = client.session_factory()
    assert s.query(PasswordReset).one().token_hash != tok            # solo se guarda el hash

    assert client.post(f"{API}/auth/reset", json={"token": tok, "password": "corta"}).status_code == 422
    time.sleep(1.1)                                                   # la sesión vieja quedó un segundo antes
    r = client.post(f"{API}/auth/reset", json={"token": tok, "password": "clave-nueva-22"})
    assert r.status_code == 200 and r.json()["access_token"]
    assert client.get(f"{API}/me", headers=h_vieja).status_code == 401            # sesiones viejas cortadas
    assert client.get(f"{API}/me", headers={"Authorization": f"Bearer {r.json()['access_token']}"}).status_code == 200
    assert client.post(f"{API}/auth/reset", json={"token": tok, "password": "otra-clave-33"}).status_code == 400  # un solo uso
    assert client.post(f"{API}/auth/login", json={"email": "ana@ejemplo.com.ar", "password": "clave-segura-1"}).status_code == 401
    assert client.post(f"{API}/auth/login", json={"email": "ana@ejemplo.com.ar", "password": "clave-nueva-22"}).status_code == 200
    acts = {a.action for a in s.query(AuditLog).all()}
    assert {"PASSWORD_RESET_REQUESTED", "PASSWORD_RESET_DONE"} <= acts


def test_vencido_reemplazado_y_limite(client, monkeypatch):
    sent = []
    monkeypatch.setattr(pr, "send_email", lambda to, name, url: sent.append((to, name, url)) or True)
    register(client)
    client.post(f"{API}/auth/forgot", json={"email": "ana@ejemplo.com.ar"}); t1 = _token_from(sent)
    client.post(f"{API}/auth/forgot", json={"email": "ana@ejemplo.com.ar"}); t2 = _token_from(sent)
    assert client.post(f"{API}/auth/reset", json={"token": t1, "password": "clave-nueva-22"}).status_code == 400  # anulado
    s = client.session_factory()
    r = s.query(PasswordReset).filter(PasswordReset.used_at.is_(None)).one()
    r.expires_at = datetime.now(timezone.utc) - timedelta(minutes=1); s.commit()
    assert client.post(f"{API}/auth/reset", json={"token": t2, "password": "clave-nueva-22"}).status_code == 400  # vencido
    client.post(f"{API}/auth/forgot", json={"email": "ana@ejemplo.com.ar"})
    client.post(f"{API}/auth/forgot", json={"email": "ana@ejemplo.com.ar"})
    assert len(sent) == 3                                              # máx. 3 por hora


def test_sin_resend_no_envia(client, monkeypatch):
    monkeypatch.setattr(settings, "resend_api_key", "")
    assert pr.send_email("a@b.com", "A", "https://x") is False


def test_enlace_del_administrador(client, monkeypatch):
    monkeypatch.setattr(settings, "admin_emails", "hernan@ejemplo.com.ar")
    adm = register(client, "hernan@ejemplo.com.ar", "Hernán")
    ana = register(client)
    assert client.get(f"{API}/admin/users", headers=ana).status_code == 404
    lst = client.get(f"{API}/admin/users", params={"q": "ANA"}, headers=adm).json()
    assert [u["email"] for u in lst] == ["ana@ejemplo.com.ar"]
    r = client.post(f"{API}/admin/users/{lst[0]['id']}/reset-link", headers=adm).json()
    tok = r["url"].split("#clave=")[1]
    assert client.post(f"{API}/auth/reset", json={"token": tok, "password": "clave-nueva-22"}).status_code == 200
    s = client.session_factory()
    assert s.query(PasswordReset).one().via == "ADMIN"
    assert s.query(User).filter_by(email="ana@ejemplo.com.ar").one().password_changed_at is not None


def test_proveedor_de_correo(monkeypatch):
    for k, v in (("brevo_api_key", ""), ("mail_from_email", ""), ("resend_api_key", "")):
        monkeypatch.setattr(settings, k, v)
    assert pr._request("a@b.com", "A", "https://x/#clave=t") is None
    monkeypatch.setattr(settings, "resend_api_key", "re_x")
    assert pr._request("a@b.com", "A", "https://x").full_url == "https://api.resend.com/emails"
    monkeypatch.setattr(settings, "brevo_api_key", " xkeysib-x ")
    assert pr._request("a@b.com", "A", "https://x").full_url == "https://api.resend.com/emails"   # falta el remitente
    monkeypatch.setattr(settings, "mail_from_email", "pluviometrosanluis@gmail.com")
    r = pr._request("ana@ejemplo.com.ar", "Ana", "https://x/#clave=t")
    import json
    body = json.loads(r.data)
    assert r.full_url == "https://api.brevo.com/v3/smtp/email" and r.get_header("Api-key") == "xkeysib-x"
    assert body["sender"]["email"] == "pluviometrosanluis@gmail.com" and body["to"][0]["email"] == "ana@ejemplo.com.ar"
    assert "https://x/#clave=t" in body["textContent"]
