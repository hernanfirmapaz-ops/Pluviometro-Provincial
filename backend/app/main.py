from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import settings
from .ratelimit import PublicRateLimit
from .routers import admin, auth, avisos, events, gauges, observations, public, rain_api, rem

app = FastAPI(title="Pluviómetro Provincial de San Luis", version="0.1.0",
              description="Fase 1 — registro, historial y trazabilidad de mediciones de lluvia.")
app.add_middleware(PublicRateLimit)
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_list,
                   allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

for r in (auth.router, gauges.router, observations.router, events.router, public.router, rain_api.router, avisos.router, admin.router, rem.router):
    app.include_router(r, prefix="/api/v1")


@app.get("/health")
def health():
    return {"status": "ok"}
