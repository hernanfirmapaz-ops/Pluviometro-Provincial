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

# Los proveedores (Neon, Render) entregan "postgres://" o "postgresql://": usar el driver psycopg 3.
for _p in ("postgres://", "postgresql://"):
    if settings.database_url.startswith(_p):
        settings.database_url = "postgresql+psycopg://" + settings.database_url[len(_p):]
