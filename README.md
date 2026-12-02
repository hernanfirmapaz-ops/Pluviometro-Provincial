# Pluviómetro Provincial de San Luis

> Proyecto independiente. La especificación original (`docs/SDD.md`) usa el nombre de trabajo "ROTARRETA"; el nombre oficial del producto es **Pluviómetro Provincial de San Luis**. La integración futura con RotaTerra/Drenaterra (SDD §17) se mantiene.

Registro, historial y trazabilidad de lluvias medidas en pluviómetros. Lanzamiento: San Luis. Especificación completa: `docs/SDD.md`.

**Estado: Fase 1 — primera entrega (SDD §22.1).** Sin interpolación, satélite ni alertas todavía (a propósito).

## Qué incluye

| Área | Implementado |
|---|---|
| Cuentas | Registro, login, refresh, `/me`. Contraseñas con scrypt; JWT de acceso (60 min) y refresh (30 días) |
| Establecimientos y pluviómetros | Alta, consulta y edición, con auditoría. Ubicación por GPS, pin en mapa o manual (WGS84) |
| Mediciones | Carga diaria, cero explícito (`RECORDED_ZERO`) y faltante (`MISSING`) nunca convertido a 0 |
| Calidad | Coma o punto decimal; rechazo de negativos/NaN; valor >300 mm pide confirmación; duplicado por día → 409 con el registro existente |
| Correcciones | Revisiones inmutables (valor anterior, nuevo, motivo, usuario, fecha). Rechazo conserva el dato y lo excluye de los totales |
| Offline (base) | `client_operation_id` idempotente: un reintento no duplica |
| Análisis | Calendario diario con estados, resumen con cobertura (`82 mm · 24/30 días con dato`) |
| Exportación | CSV UTF-8, ISO, punto decimal, faltantes vacíos con estado `MISSING`, cabecera con período y zona horaria |
| Seguridad | Cada consulta filtra por propietario; recurso ajeno = 404 (anti-IDOR) |
| App instalable (PWA) | Ícono en el celular, abre sin señal, mapa visto queda guardado |
| Sin señal | Las lecturas se guardan en el celular (IndexedDB) y se envían solas al volver la señal, **aunque la app esté cerrada** (Android), sin duplicar. Conflictos y valores altos quedan a la vista para decidir |
| Historial | Períodos (7 y 30 días, mes, mes anterior, año, 12 meses, fechas a elección); calendario mensual con colores; gráfico diario + acumulado; tabla; resumen por mes con meses incompletos marcados; CSV del período |
| Pluviómetros | Lista, edición (nombre, código, estado, observaciones) y cambio de ubicación con GPS o mapa, auditado |
| Mapa de aportes | Público, sin cuenta (`/#mapa`): pluviómetros compartidos con lluvia de hoy, 7 y 30 días; ficha con barras de 30 días; lista de aportes ordenada; resumen de red (mediana, promedio, mín–máx). Ubicación aproximada (~2 km), solo nombre del establecimiento |
| Departamentos | Límites del IGN siempre visibles; vista "Departamentos" con color por mediana, etiqueta y ficha (pluviómetros con dato, mediana, mín–máx); cada pluviómetro sabe su departamento |
| Mapa | Marcadores agrupados cuando están cerca; límite de 120 consultas/min por IP a la API pública |
| Medidores | Punto de medición con **pluviómetro, lata, balde/botella** (ml → mm con el ancho de la boca) **o sin medidor**. "Rebalsó" (≥), "llovió menos de 1 mm" y avisos "llovió / no llovió" sin medir, que nunca suman mm. Guía para medir con una lata |
| Red oficial REM | 59 estaciones de la REM San Luis (ULP) con departamento y altura; serie de Villa Mercedes 2007–2026 sin ceros falsos; vista **Red REM** en el mapa (cuadrados, tabla ordenable, ficha de 30 días con media anual); importación diaria de toda la red con horas registradas, días parciales (*) y extremos sin respaldo de vecinas (⚠); carga manual del CSV. Relevamiento y tabla de referencia: [`docs/REM.md`](docs/REM.md) |
| Administrador | Estadísticas y descarga de **todas** las mediciones (incluye privadas) con coordenadas exactas. Asignar rol: `python -m app.cli make-admin correo@dominio` |
| Frontend | React + TS + Vite, móvil primero, barra inferior: Cargar · Historial · Mapa · Pluviómetros |

## Desarrollo local

```bash
cp .env.example .env            # completar JWT_SECRET y contraseña de Postgres
docker compose up -d --build    # Postgres+PostGIS y API en :8000 (aplica migraciones)
cd frontend && npm install && npm run dev   # http://localhost:5173 (proxy /api → :8000)
```

Documentación interactiva de la API: http://localhost:8000/docs

## Tests

```bash
cd backend && pip install -r requirements-dev.txt && pytest -q   # 46 tests API y dominio
cd frontend && npm test                                           # 12 tests (cola offline, períodos)
python e2e/test_offline.py     # e2e sin señal
python e2e/test_segundo_plano.py  # e2e envío con la app cerrada   (API en :8000 + `npx vite preview --port 4173`)
python e2e/test_historial.py   # e2e historial y pluviómetros
python e2e/test_mapa.py        # e2e mapa público, privacidad y admin (requiere DATABASE_URL)
```

En GitHub, cada PR corre todo automáticamente, incluida la migración contra PostGIS y la prueba sin señal.

30 tests: reglas de dominio (cero ≠ faltante, cobertura, no sumar entre estaciones, parseo) y criterios de aceptación SDD §19 #1–#9 y #11 por API. Corren sobre SQLite en memoria; todos los datos de prueba están marcados `DEMO`.

## Estructura

```
backend/
  app/domain/rain.py      reglas críticas (sin dependencias de framework)
  app/models.py           esquema (SDD §11)
  app/routers/            auth · gauges · observations/analytics/exports
  alembic/versions/0001   esquema + PostGIS (geography generada, GiST, CHECKs, revisiones inmutables)
  tests/
frontend/src/
  lib/api.ts · pages/Auth · Home (carga + historial) · NewGauge (mapa/GPS)
```

## API (prefijo `/api/v1`)

`POST /auth/register|login|refresh|logout` · `GET /me` · `GET|POST /establishments` · `GET|PATCH /establishments/{id}` ·
`GET|POST /gauges` · `GET|PATCH /gauges/{id}` · `GET /gauges/{id}/observations?from&to` · `POST /observations` ·
`GET /observations/{id}` · `POST /observations/{id}/corrections|reject` · `GET /observations/{id}/revisions` ·
`GET /analytics/gauge/{id}/daily|summary|monthly?from&to` · `GET /exports/gauge/{id}.csv?from&to`

Público (sin token): `GET /public/gauges` · `GET /public/gauges/{id}/daily?from&to` · `GET /public/network-summary?from&to` · `GET /public/territories` · `GET /public/department-summary?from&to` · `GET /public/rem/stations?on&days` · `GET /public/rem/stations/{n}/daily?from&to`

Administrador: `GET /admin/stats` · `GET /admin/observations.csv?from&to` · `POST /admin/rem/import?days&from` (o `X-Import-Token`) · `POST /admin/rem/upload?external_id` · `GET /admin/rem/runs`

## Despliegue

Guía paso a paso (Neon + Render, USD 0): `docs/DESPLIEGUE.md`. Configuración en `render.yaml`.
