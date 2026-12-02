# Registro de decisiones — Fase 1

| # | Decisión | Por qué | Revisar cuando |
|---|---|---|---|
| D0 | Nombre del producto: "Pluviómetro Provincial de San Luis" (01/12/2026) | Decisión de Hernán; proyecto separado de Drenaterra | — |
| D1 | Monolito FastAPI + React/TS + Postgres/PostGIS, según SDD §10.2 | Stack de la especificación; reemplaza el prototipo Supabase del 01/12/2026 | — |
| D2 | Coordenadas como `lat`/`lon` en el ORM + columna PostGIS `location` generada en la migración | Tests portables en SQLite sin perder consultas espaciales ni índice GiST en producción | Si se necesitan geometrías complejas en el ORM (GeoAlchemy2) |
| D3 | Contraseñas con scrypt (stdlib) | Algoritmo memory-hard vigente sin dependencias nativas | Si se adopta proveedor de identidad externo |
| D4 | Propiedad por usuario (owner) en Fase 1; organizaciones y roles compartidos después | SDD §22.3: cerrar primero mediciones confiables | Fase 2 (compartir con asesor) |
| D5 | Recurso ajeno responde 404, no 403 | No revelar existencia de UUIDs (anti-IDOR, §14.1) | — |
| D6 | `MISSING` nunca se inserta: es ausencia de fila; el calendario lo deriva | §3.3 y §12.3: no crear lecturas ficticias | — |
| D7 | Umbral de valor extremo: >300 mm pide confirmación; >1000 mm se rechaza | Advertir sin descartar eventos reales (§3.3). Valor inicial a validar con el piloto | Piloto (§21.1) |
| D8 | Promedio diario sobre días **con dato** | §6.2 exige aclarar denominador; documentado en la API | — |
| D9 | Día pluviométrico: se guarda `day_boundary_local` por pluviómetro (default 00:00); la reasignación automática por horario de lectura queda para Fase 1.1 | Decisión pendiente con productores (§21.1) | Tras entrevistas |
| D10 | Tokens en `localStorage` (antes `sessionStorage`) | La app instalada debe seguir logueada para sincronizar lo cargado sin señal. Nunca se guarda la contraseña; "Salir" borra tokens y cachés (§13.3) | Si se requiere bloqueo con PIN en dispositivos compartidos |
| D11 | Cola offline en IndexedDB; reintento exponencial 5 s → 15 min; sincroniza al volver la señal, al abrir y cada 30 s | §13.1. La idempotencia por `client_operation_id` garantiza que reintentar nunca duplica | — |
| D12 | Conflictos y valores extremos de la cola no se resuelven solos: quedan visibles con "Usar este valor" (corrección auditada) o "Descartar" | §13.2: no sobrescribir ni descartar en silencio | — |
| D13 | Sin señal se muestran el último historial y totales vistos, con aviso; correcciones, alta de pluviómetros y CSV requieren señal | Evitar mostrar acumulados que no incluyen lo pendiente como si fueran actuales | Fase 1.1 |
| D14 | Resumen mensual marca meses incompletos y muestra "sin datos" (no 0 mm) si no hubo ninguna medición | §6.3: no comparar meses incompletos sin advertencia | — |
| D15 | Mover un pluviómetro no reasigna mediciones anteriores; el cambio queda en `audit_logs` y la precisión GPS previa se borra | Trazabilidad (§14.3) | Si se pide historial de ubicaciones visible |
| D16 | Calendario con escala secuencial de azules (<5, 5–15, 15–30, 30–60, ≥60 mm); "sin medición" rayado, distinto de 0 mm | §16.1 y regla cero ≠ faltante | Validar cortes con productores |
| D17 | **Mediciones compartidas por defecto** en el mapa de la red, con aviso y casilla (marcada) en el registro; se puede desactivar por pluviómetro. Pluviómetros creados antes no se publican | Decisión de Hernán (01/12/2026). Se aparta del SDD §2.1 (privado por defecto) y lo compensa con consentimiento explícito en el registro | Si hay quejas de productores |
| D18 | Ubicación pública **aproximada (~2 km)**: centro de celda de 0,02° + corrimiento fijo por pluviómetro; no permite reconstruir el punto exacto | Decisión de Hernán; SDD §2.1 y §14.2 | — |
| D19 | **Mapa público sin cuenta** (link `…/#mapa`) | Decisión de Hernán: mayor difusión | Si se detecta uso abusivo → límite de consultas |
| D20 | En el mapa solo se muestra **el establecimiento** y el nombre del pluviómetro; nunca nombre ni correo de la persona | Decisión de Hernán | — |
| D21 | Rol **administrador** (`users.is_admin`), asignado por consola (`python -m app.cli make-admin correo`), con descarga de toda la red y coordenadas exactas. Sin rol, `/admin/*` responde 404 | Hernán usa los datos como fuente; nadie puede auto-asignarse el rol | Fase 3 (roles de organización) |
| D22 | Resumen de red = mediana, promedio, mín. y máx. de los acumulados de cada pluviómetro con dato; nunca suma | SDD §5.5 y §6.5 | — |
| D23 | Producción: base en **Neon** (PostGIS, gratis sin vencimiento) + API y web en **Render** vía `render.yaml` | Render Postgres gratis vence a los 30 días; Neon no. Costo inicial USD 0 | Al superar 1 GB o necesitar API siempre activa (Render Starter USD 7/mes) |
| D24 | Administradores por variable `ADMIN_EMAILS` (además del CLI) | El plan gratuito de Render no da consola; el rol lo controla quien administra el servidor | — |
| D25 | Distribución por **link de WhatsApp** (PWA instalable), sin Play Store por ahora | Decisión de Hernán (01/12/2026): evita USD 25, prueba cerrada de 14 días con 12 testers y republicar con cada cambio | Si se necesita presencia en tienda → empaquetar con PWABuilder (TWA) sin reescribir |
| D26 | **Envío en segundo plano** (Background Sync): el service worker envía la cola cuando vuelve la señal aunque la app esté cerrada. Usa una copia de la sesión (tokens, nunca la contraseña) en IndexedDB que se borra al salir | Pedido de Hernán (02/12/2026). Solo Chrome/Android; en iPhone se envía al abrir la app | — |
| D27 | **Departamentos de San Luis** del IGN (SIG 250, 9 departamentos), simplificados a ~200 m, guardados en `territories` con geometría PostGIS. Cada pluviómetro queda asignado a su departamento por su punto **exacto** (se recalcula al moverlo) | SDD §5.5 y §9.4: copia versionada local, sin depender de un servicio remoto. Superficie calculada 75.661 km² (oficial ≈ 76.748 km²: diferencia por la simplificación y la versión) | Al pasar a la base Georef/IGN vigente o agregar municipios |
| D28 | Resumen por departamento = mediana, promedio, mín. y máx. de los pluviómetros **compartidos** con dato, con "con dato / total". Un departamento sin mediciones dice "s/d", nunca 0 | SDD §5.5: no sumar entre estaciones ni presentar volumen territorial | — |
| D29 | **Agrupación de marcadores** (leaflet.markercluster) hasta zoom 11 | SDD §5.3 | — |
| D30 | **Límite de consultas** a `/api/v1/public/*`: 120 por minuto por IP (variable `PUBLIC_RATE_PER_MINUTE`), 429 con `Retry-After`. Límites de departamentos con caché de 1 día | El mapa es público sin cuenta (D19) | Si hay más de un proceso de API: pasar a un contador compartido (Redis) |
| D31 | **Red oficial REM San Luis** (ULP) integrada como capa aparte: tablas `external_stations` / `external_observations`, nunca mezcladas con las mediciones de productores | SDD §9: fuentes externas separadas y con atribución. Permiso de uso y redistribución de la ULP (30/11/2026, D-006 del Complemento) | Al sumar SMN (CC BY 2.5 AR) se reutilizan las mismas tablas con `provider = SMN` |
| D32 | Catálogo de **59 estaciones** y serie de **Villa Mercedes (42) 2007–2026** copiados del Complemento a RotaTerra (mismo autor), no descargados de nuevo | Ya verificados allí (descarga 29/11 y 22/11/2026); desde este entorno el portal no responde. Altitud, inicio de serie e instrumento quedan "sin publicar / sin verificar" (`docs/REM.md`) | Cuando la ULP informe esos datos |
| D33 | En la REM, un valor vacío, "-" o "s/d" = **sin dato** (no se guarda fila); 0 informado = 0 medido. Valores > 400 mm/día se descartan y se informan | Misma regla 0 ≠ faltante del SDD. 400 mm supera ampliamente el máximo de la serie 42 (Gumbel T50 ≈ 98 mm) | Si la ULP publica controles de calidad propios |
| D38 | Resumen de serie por estación relevado del portal (inicio, días con dato, faltantes, media de años completos, máximo diario) en `rem_series_resumen.json`; la app muestra **media anual** y **datos desde**. Media anual solo con años de ≥ 350 días con dato y sin valores imposibles | Da contexto climático sin cargar 400 mil filas; Bajada Nueva (3) trae 98.302,5 mm el 19/05/2014 → su media no se muestra | Al cargar la serie completa de cada estación |
| D37 | Formato del CSV **verificado contra el portal real** (02/12/2026, navegador en San Luis): separador `;`, fecha **DD/MM/AAAA** (día primero), cp1252. El día en curso viene **parcial** (p. ej. "0.00" a media tarde): se importa solo hasta **ayer** | El conector del Complemento asumía `,` y MM/DD con una muestra armada a mano: con datos reales no lee nada o, peor, cruza día y mes (01/12 → 12 de enero). La serie 42 copiada coincide 323/323 días con el portal (01/01–19/11/2026) | Si el portal cambia el formato: las pruebas usan respuestas reales guardadas |
| D34 | **Importación diaria** (07:17 y 19:47) de los últimos 10 días por GitHub Actions → `POST /admin/rem/import` con `X-Import-Token`. Idempotente: corrige días que la ULP modificó y nunca borra un día con dato | Render free no tiene tareas programadas; 10 días cubren cortes de la red o del servidor | Render Starter → cron propio |
| D35 | **Plan B**: el administrador sube a mano el CSV del portal (`/admin/rem/upload`) | No está probado que Render llegue a clima.sanluis.gob.ar | Si la importación automática funciona estable, queda solo como respaldo |
| D36 | En el mapa, estaciones REM **cuadradas** con borde oscuro y ubicación exacta; las sin dato, cuadradito sin texto. Tabla de referencia ordenable (lluvia, departamento, A–Z) con "con dato / días" | Distinguir red oficial de aportes de productores (redondeados, ±2 km); 59 rótulos no entran a escala provincial | — |

## Pendiente de Fase 2
- ~~Límites y resumen por departamento~~ ✅ 02/12/2026.
- ~~Agrupar marcadores cercanos~~ ✅ 02/12/2026.
- ~~Límite de consultas al mapa público~~ ✅ 02/12/2026.
- ~~Tabla de referencia y capa de la red REM~~ ✅ 02/12/2026 (`docs/REM.md`).
- Capa de cobertura (distancia a la estación con dato más cercana, productores + REM) — SDD §5.4, antes de cualquier mapa interpolado.
- Control contra vecinos: comparar cada lectura con la REM más cercana (≤ 30 km) y avisar diferencias grandes.

## Pendiente de Fase 1 (próximas entregas)
- ~~PWA instalable + cola offline~~ ✅ 01/12/2026 (prueba e2e `e2e/test_offline.py`).
- Recuperación de contraseña por correo.
- ~~Calendario mensual y filtros por período~~ ✅ 01/12/2026.
- ~~Verificar la migración 0001 contra Postgres/PostGIS real~~ ✅ 01/12/2026 (+ CI en cada PR).
- ~~Edición de pluviómetro y cambio de ubicación~~ ✅ 01/12/2026.
