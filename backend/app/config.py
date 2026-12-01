from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://pluvio:pluvio@localhost:5432/pluvio"
    jwt_secret: str = "CAMBIAR-en-.env"
    jwt_access_minutes: int = 60
    jwt_refresh_days: int = 30
    cors_origins: str = "http://localhost:5173"
    default_timezone: str = "America/Argentina/San_Luis"


settings = Settings()
if len(settings.jwt_secret) < 32 or settings.jwt_secret.startswith("CAMBIAR"):
    raise RuntimeError("JWT_SECRET falta o es débil (mín. 32 caracteres). Configuralo en .env.")
