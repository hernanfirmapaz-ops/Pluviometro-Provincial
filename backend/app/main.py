from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import settings
from .routers import auth, gauges, observations

app = FastAPI(title="Pluviómetro Provincial de San Luis", version="0.1.0",
              description="Fase 1 — registro, historial y trazabilidad de mediciones de lluvia.")
app.add_middleware(CORSMiddleware, allow_origins=[o.strip() for o in settings.cors_origins.split(",")],
                   allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

for r in (auth.router, gauges.router, observations.router):
    app.include_router(r, prefix="/api/v1")


@app.get("/health")
def health():
    return {"status": "ok"}
