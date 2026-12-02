"""Límite de consultas por IP para la API pública (sin cuenta). En memoria, por proceso.

Ventana deslizante simple: hasta `limit` pedidos cada 60 s por IP. Al pasarse responde 429 con Retry-After.
Con un solo proceso (Render free/starter) alcanza; con varios procesos, cada uno cuenta por separado.
"""
import threading
import time
from collections import deque

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

from .config import settings

WINDOW = 60.0
_HITS: dict[str, deque] = {}


def reset() -> None:
    """Vacía los contadores (tests)."""
    _HITS.clear()


class PublicRateLimit(BaseHTTPMiddleware):
    def __init__(self, app, prefix: str = "/api/v1/public"):
        super().__init__(app)
        self.prefix = prefix
        self.hits = _HITS
        self.lock = threading.Lock()
        self.last_sweep = time.monotonic()

    async def dispatch(self, request, call_next):
        limit = settings.public_rate_per_minute
        if limit <= 0 or not request.url.path.startswith(self.prefix):
            return await call_next(request)
        ip = request.client.host if request.client else "?"
        now = time.monotonic()
        with self.lock:
            q = self.hits.setdefault(ip, deque())
            while q and now - q[0] > WINDOW:
                q.popleft()
            if len(q) >= limit:
                retry = int(WINDOW - (now - q[0])) + 1
                return JSONResponse({"detail": "Demasiadas consultas. Probá de nuevo en un minuto."},
                                    status_code=429, headers={"Retry-After": str(retry)})
            q.append(now)
            if now - self.last_sweep > WINDOW:  # limpiar IPs inactivas
                for k in [k for k, v in self.hits.items() if not v or now - v[-1] > WINDOW]:
                    del self.hits[k]
                self.last_sweep = now
        return await call_next(request)
