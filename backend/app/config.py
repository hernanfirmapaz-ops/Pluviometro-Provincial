from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://pluvio:pluvio@localhost:5432/pluvio"
    jwt_secret: str = "CAMBIAR-en-.env"
    jwt_access_minutes: int = 60
    jwt_refresh_days: int = 30
    cors_origins: str = "http://localhost:5173"
    default_timezone: str = "America/Argentina/San_Luis"
    # Correos que reciben el rol administrador al registrarse o iniciar sesión (separados por coma).
    admin_emails: str = ""
    # Consultas por minuto y por IP a la API pública (mapa sin cuenta). 0 = sin límite.
    public_rate_per_minute: int = 120
    # Token del programador diario que dispara la importación REM (GitHub Actions). Vacío = solo administradores.
    import_token: str = ""
    # Recuperación de clave por correo (D50). Sin RESEND_API_KEY no se envían correos: el administrador genera el
    # enlace desde Admin y lo manda por WhatsApp.
    resend_api_key: str = ""
    # Brevo (D51): funciona por HTTPS en el plan gratis de Render (que bloquea SMTP) y acepta como remitente un
    # correo verificado (p. ej. un Gmail de la red) sin dominio propio. Tiene prioridad sobre Resend.
    brevo_api_key: str = ""
    mail_from_email: str = ""
    mail_from_name: str = "Pluviómetro San Luis"
    mail_from: str = "Pluviómetro San Luis <onboarding@resend.dev>"
    app_url: str = "https://pluviometro-web.onrender.com"

    @property
    def admin_email_set(self) -> set[str]:
        return {e.strip().lower() for e in self.admin_emails.split(",") if e.strip()}

    @property
    def cors_list(self) -> list[str]:
        # Acepta "dominio" o "https://dominio" (Render entrega el host sin esquema).
        out = []
        for o in self.cors_origins.split(","):
            o = o.strip().rstrip("/")
            if o:
                out.append(o if o.startswith("http") else "https://" + o)
        return out


settings = Settings()
if len(settings.jwt_secret) < 32 or settings.jwt_secret.startswith("CAMBIAR"):
    raise RuntimeError("JWT_SECRET falta o es débil (mín. 32 caracteres). Configuralo en .env.")

def clean_database_url(raw: str) -> str:
    """Tolera lo que suele pegarse desde Neon: espacios, saltos de línea, comillas y el comando "psql '…'"."""
    s = raw.strip()
    if s.lower().startswith("psql "):
        s = s[5:].strip()
    s = s.strip("'\"").strip()
    if "://" not in s or " " in s:
        # Nunca mostrar el valor: lleva la contraseña.
        raise RuntimeError("DATABASE_URL no tiene el formato postgresql://usuario:clave@host/base?sslmode=require "
                           f"(empieza con {s[:12]!r}…). Pegá solo el enlace de conexión de Neon.")
    return s


settings.database_url = clean_database_url(settings.database_url)
# Los proveedores (Neon, Render) entregan "postgres://" o "postgresql://": usar el driver psycopg 3.
for _p in ("postgres://", "postgresql://"):
    if settings.database_url.startswith(_p):
        settings.database_url = "postgresql+psycopg://" + settings.database_url[len(_p):]
