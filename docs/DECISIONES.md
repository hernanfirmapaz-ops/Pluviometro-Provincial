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
| D39 | **Fuente principal de la importación: informe por horas de toda la red** (`ObtenerCsv tipo=InformeTemp`, 00→23 h), un pedido por día en lugar de 59 por estación. Guarda las **horas registradas** de cada estación | Trae la cobertura (el CSV diario no la dice), es ~0,1 s por día y permite cargar la historia por tramos (`/admin/rem/import?from=…&days=400`). Reemplaza la importación por estación de D34 (los horarios del programador siguen igual) | Si el portal cambia el informe: las pruebas usan una respuesta real guardada |
| D40 | **Ceros falsos**: en el CSV diario, "0.00" con temperaturas vacías = día sin registros → sin dato. La copia histórica de la 42 se corrigió con el informe por horas: 32 días pasan de 0 a sin dato (6.923 días con dato) | Verificado: estaciones instaladas en 2012 traen "0.00" en 2008; cortes de la 42 (oct-2009, feb-2012…) también. Un 0 inventado baja medias y esconde cortes (regla 0 ≠ faltante del SDD) | — |
| D41 | Día con **< 20 h registradas = PARCIAL**: se guarda con sus horas y se marca ("*" en la tabla, barra clara en la ficha). No se completa ni se descarta | El total puede quedar corto; descartar perdería lluvia real. 20 h deja pasar cortes breves | Si se quiere un umbral por variable o estación |
| D42 | Día **≥100 mm sin respaldo** de vecinas (ninguna a ≤60 km con día completo llega a 50 mm ni a 1/3 del valor) = **AISLADO** (⚠). Se guarda, no se borra | De 76 días ≥100 mm en 2007–2026, 33 cumplen esto (más 1 imposible) y muestran patrones de falla (horas repetidas, saltos de >190 mm en 1 h); los confirmados por prensa (Merlo 2023, Nueva Galia 2017, Villa de Praga 2025) tienen vecinas altas. Una tormenta muy local real también podría quedar marcada | Con más estaciones (productores, San Luis Agua) el contraste mejora |
| D43 | **Media anual** de referencia = promedio de años 2008–2025 con ≥350 días de ≥20 h, sin el valor imposible ni los AISLADO. Inicio de serie = primer día con horas registradas | La media previa (D38) contaba años rellenos con ceros falsos y extremos falsos (Justo Daract 670 → 594 mm; Batavia 585 → 548 mm) | Al tener la serie completa en la base, calcularla ahí |
| D44 | **Se puede medir con lo que haya**: cada punto declara su medidor — pluviómetro, **lata o recipiente de paredes rectas** (mm directos con una regla), **balde/botella** (volumen en ml + diámetro de la boca → mm = ml ÷ área × 10) o **sin medidor** | Pedido de Hernán (02/12/2026): mucha gente del campo no tiene pluviómetro y mide con una lata de durazno. Un cilindro mide bien en mm sin importar el diámetro; un recipiente que no es cilíndrico necesita la conversión | Si se mide el sesgo de los caseros contra la REM, ajustar el margen del control contra vecinos |
| D45 | Lecturas con calificador: **"rebalsó"** (OVERFLOW: el valor es un mínimo, los acumulados se muestran con "≥") y **"llovió menos de 1 mm"** (TRACE: 0 mm, cuenta como día de lluvia) | Una lata rebalsa con tormentas grandes y con regla no se lee menos de ~1 mm. Ninguno de los dos se inventa como número | — |
| D46 | **Avisos sin medición** ("llovió" / "no llovió", con intensidad poco/moderado/mucho opcional): estados REPORTED_RAIN / REPORTED_DRY. **Nunca suman mm** ni cuentan como "día con dato"; en el mapa se ven como "llovió" o "N d" | Suma gente sin medidor y dice dónde llovió (SDD: no inventar milímetros). Quien tiene medidor también puede usarlo si ese día no leyó. Pasan por la misma cola sin señal | — |
| D38 | Resumen de serie por estación relevado del portal (inicio, días con dato, faltantes, media de años completos, máximo diario) en `rem_series_resumen.json`; la app muestra **media anual** y **datos desde**. Media anual solo con años de ≥ 350 días con dato y sin valores imposibles | Da contexto climático sin cargar 400 mil filas; Bajada Nueva (3) trae 98.302,5 mm el 19/05/2014 → su media no se muestra | Al cargar la serie completa de cada estación |
| D37 | Formato del CSV **verificado contra el portal real** (02/12/2026, navegador en San Luis): separador `;`, fecha **DD/MM/AAAA** (día primero), cp1252. El día en curso viene **parcial** (p. ej. "0.00" a media tarde): se importa solo hasta **ayer** | El conector del Complemento asumía `,` y MM/DD con una muestra armada a mano: con datos reales no lee nada o, peor, cruza día y mes (01/12 → 12 de enero). La serie 42 copiada coincide 323/323 días con el portal (01/01–19/11/2026) | Si el portal cambia el formato: las pruebas usan respuestas reales guardadas |
| D34 | **Importación diaria** (07:17 y 19:47) de los últimos 10 días por GitHub Actions → `POST /admin/rem/import` con `X-Import-Token`. Idempotente: corrige días que la ULP modificó y nunca borra un día con dato | Render free no tiene tareas programadas; 10 días cubren cortes de la red o del servidor | Render Starter → cron propio |
| D35 | **Plan B**: el administrador sube a mano el CSV del portal (`/admin/rem/upload`) | No está probado que Render llegue a clima.sanluis.gob.ar | Si la importación automática funciona estable, queda solo como respaldo |
| D36 | En el mapa, estaciones REM **cuadradas** con borde oscuro y ubicación exacta; las sin dato, cuadradito sin texto. Tabla de referencia ordenable (lluvia, departamento, A–Z) con "con dato / días" | Distinguir red oficial de aportes de productores (redondeados, ±2 km); 59 rótulos no entran a escala provincial | — |

## Pendiente de Fase 2
- ~~Medir con lata, balde o sin medidor~~ ✅ 02/12/2026 (D44–D46).
- ~~Límites y resumen por departamento~~ ✅ 02/12/2026.
- ~~Agrupar marcadores cercanos~~ ✅ 02/12/2026.
- ~~Límite de consultas al mapa público~~ ✅ 02/12/2026.
- ~~Tabla de referencia y capa de la red REM~~ ✅ 02/12/2026 (`docs/REM.md`).
- Capa de cobertura (distancia a la estación con dato más cercana, productores + REM) — SDD §5.4, antes de cualquier mapa interpolado.
- Control contra vecinos: comparar cada lectura con la REM más cercana (≤ 30 km) y avisar diferencias grandes. Para lecturas de la mañana usar la ventana 9→9 h del informe por horas.
- Cargar la serie completa 2007–2026 de las 59 estaciones con `/admin/rem/import?from=…&days=400` (18 tramos) cuando el servidor llegue al portal.

## Pendiente de Fase 1 (próximas entregas)
- ~~PWA instalable + cola offline~~ ✅ 01/12/2026 (prueba e2e `e2e/test_offline.py`).
- Recuperación de contraseña por correo.
- ~~Calendario mensual y filtros por período~~ ✅ 01/12/2026.
- ~~Verificar la migración 0001 contra Postgres/PostGIS real~~ ✅ 01/12/2026 (+ CI en cada PR).
- ~~Edición de pluviómetro y cambio de ubicación~~ ✅ 01/12/2026.

## D47 — Control de cada lectura contra la REM cercana (02/12/2026)
- La importación guarda, además del día calendario (00→23 h), la ventana **9→9 h** que termina ese día (`rainfall_9to9_mm`, `coverage_9to9_hours`; migración 0006). Si esa segunda consulta falla, el día igual se guarda.
- `GET /analytics/gauge/{id}/neighbors`: para cada lectura **medida** (no avisos) busca hasta 3 estaciones REM a **≤30 km** con registro completo (≥20 h) y la compara con 3 ventanas: calendario D, 9→9 que termina D, 9→9 que termina D+1 (no sabemos a qué hora lee cada productor). Se queda con la más parecida.
- Tolerancia: pluviómetro `max(10 mm, 60 % del mayor)`; lata/balde `max(15 mm, 70 %)`. Rebalse: solo cuenta si la REM midió **menos**. Gotas = 0,5 mm.
- Veredicto `COINCIDE` / `DIFERENCIA` / `SIN_REFERENCIA`. **Nunca bloquea ni corrige**: columna "REM cercana" en Historial (✓ o ⚠ revisar). Umbrales iniciales, a calibrar con datos reales.
- Carga histórica: workflow manual `rem-historia.yml` (tramos de 30 días desde 2007-10-16, idempotente).

## D48 — Portada, uso sin cuenta y tutorial (02/12/2026)
- **Portada** para quien entra sin cuenta: qué es la app, lluvia del último día en la REM y tres caminos (cargar sin cuenta, mapa, cuenta).
- **Sin cuenta**: se carga lluvia con cualquier medidor, pero queda **solo en ese celular** (localStorage), no va al mapa ni se compara con la REM. Aviso fijo arriba + recordatorio debajo de la lista: "creá tu cuenta para no perderlas".
- Al crear cuenta o ingresar con lecturas pendientes: pantalla "Guardar tus N lecturas" (nombre del punto + ubicación) → crea el punto y las sube con su `client_operation_id` (no se duplican si se reintenta). Lo que falla queda en el celular.
- Sin cuenta también se marca **dónde se mide** (GPS o mapa, queda en el celular) y se usa al crear la cuenta; hay acceso al mapa desde el encabezado.
- **Tutorial** de 5 pasos: se abre solo la primera vez; después con el botón "?" del encabezado.
- `#cuenta` abre directo el registro (útil para compartir por WhatsApp), como `#mapa` abre el mapa.

## D49 — La app se actualiza sola (02/12/2026)
- El service worker nuevo hace `skipWaiting()` al instalarse y la página se recarga sola; además busca versión nueva al volver a la app y cada hora. Antes la versión nueva quedaba "esperando" hasta cerrar todas las pestañas.

## D50 — Clave olvidada y control ✓/⚠ al guardar (03/12/2026)
- **Clave olvidada**: "¿Olvidaste tu clave?" → enlace de un solo uso (`#clave=…`, vale 1 h) por correo vía Resend si `RESEND_API_KEY` está cargada. La respuesta es siempre la misma (no revela qué correos tienen cuenta); máx. 3 pedidos por hora y usuario. Se guarda solo el hash del token.
- **Plan B sin correo**: Admin → "Usuarios · clave olvidada" → enlace de 48 h para mandar por WhatsApp. Cada enlace nuevo anula los anteriores. Todo queda en `audit_log`.
- Al cambiar la clave se cortan las sesiones abiertas en otros equipos (`users.password_changed_at`; tokens con `iat` anterior → 401). Migración 0007.
- **Control al guardar**: después de guardar con conexión, se muestra ✓ / ⚠ frente a la REM más cercana. Como la importación llega hasta ayer, con `live=true` (rango ≤3 días) se pide al portal la ventana 9→9 de ayer/hoy en el momento (un pedido para toda la red, caché 15 min). Nunca bloquea.

## D51 — Correo por Brevo, no por Gmail SMTP (03/12/2026)
- El plan gratis de Render bloquea la salida por los puertos SMTP (25, 465, 587) desde sep/2025: Gmail por SMTP no funciona ahí.
- Se usa **Brevo** por API HTTPS (gratis, 300 correos/día) con un **Gmail de la red verificado como remitente** (`BREVO_API_KEY` + `MAIL_FROM_EMAIL`). Tiene prioridad sobre Resend (que sin dominio propio solo envía al dueño de la cuenta).
- Riesgo: un remitente @gmail.com enviado por un tercero puede caer en Spam. Si pasa seguido → dominio propio verificado en Brevo. El enlace por WhatsApp desde Admin sigue como plan B.

## D52 — Textos para agrónomos, campaña y lluvia normal (03/12/2026)
- "REM" se mantiene, explicada como **Red de Estaciones Meteorológicas** la primera vez en cada pantalla.
- Ventanas de comparación en lenguaje de campo: "día (0 a 24 h)", "lectura de las 9 h de ese día", "lectura de las 9 h del día siguiente".
- El control deja de decir "⚠ revisar": dice **"≠ distinto"** y aclara que en verano la lluvia cambia mucho en pocos km.
- Mapa REM: referencias (— * ⚠) en un recuadro visible; ⚠ = "dato dudoso".
- Historial: período **Campaña (jul–jun)** y **lluvia normal**: media de los mismos días en años anteriores (desde 2008) en la estación REM más cercana (≤30 km), solo años con ≥90 % de días con registro completo y sin días "AISLADO"; mínimo 5 años. El % contra lo normal se muestra si el pluviómetro tiene dato en ≥80 % de los días; ±10 % = dentro de lo normal. `GET /analytics/gauge/{id}/normal` (períodos ≤1 año).

## D53 — Indicador de carga (03/12/2026)
- Todo pedido a la API pasa por un contador de pedidos en curso. Con algo en curso: **barra fina arriba** en cualquier pantalla y **ruedita "Cargando datos…" sobre el mapa**; "Cargando…" pasa a ser una ruedita con texto.
- Aparece a los 250 ms (no parpadea en respuestas rápidas). Siempre dice solo **"Cargando datos…"**, aunque tarde (servidor de Render dormido): al productor no le interesa el motivo (pedido de Hernán).

## D54 — Granizo, helada y viento fuerte (03/12/2026)
- Tabla `weather_events` (punto, día, tipo HAIL/FROST/WIND, intensidad LEVE/MODERADO/FUERTE, comentario); uno por punto, día y tipo. Se carga en Cargar (con conexión), se ve en el Historial y en el mapa público (íconos 🧊❄️💨, últimos 7–30 días, misma ubicación aproximada ±2 km, sin nombre). Intensidad descripta en lenguaje de campo (p. ej. granizo fuerte = daño grave en el cultivo).

## D55 — Vista por cliente (03/12/2026)
- `establishments.client_name` opcional ("Productor / cliente"). Si hay clientes cargados: selector agrupado por cliente en Cargar e Historial, y lista de puntos con filtro y títulos por cliente. PATCH de establecimiento ya no borra campos que no se mandan.

## D56 — Lluvia por ubicación para otras apps (03/12/2026)
- `GET /public/rain/near?lat&lon&from&to` (≤366 días): REM más cercana (≤30 km), pluviómetros compartidos a ≤15 km (ubicación aproximada, sin nombres ni ids) y `estimate` diario: mediana de pluviómetros medidos a ≤10 km (sin rebalses) → si no, REM con día completo y sin marca → si no, `null` "sin dato". Propuesta de uso en el Complemento: spec 037 (PR #183 de ese repo, a aprobar).

## D57 — Aviso "llovió cerca tuyo" (03/12/2026)
- Web Push con claves VAPID derivadas de `JWT_SECRET` (nada que cargar en Render). El usuario activa los avisos en Cargar. El programador diario (07:17, **09:23** y 19:47) llama `POST /admin/alerts/run`: si cerca de un punto llovió ≥5 mm (REM ≤30 km: ventana 9→9 de hoy después de las 9 h, si no el día de ayer completo y no dudoso; o mediana de productores a ≤10 km) y el usuario no cargó ni hoy ni ayer → un aviso por usuario y día. Suscripciones vencidas (404/410) se borran. En Cargar se muestra el mismo aviso como cartel.

## D58 — Resumen del mes como imagen (03/12/2026)
- Historial → Calendario → "📤 Resumen de <mes> para WhatsApp": imagen 1080×1350 hecha en el celular (total, días con lluvia, máximo, barras diarias y % contra lo normal solo si hay lecturas en ≥80 % de los días). Se comparte con el menú del celular o se descarga.

## D59 — Copia de seguridad semanal (03/12/2026)
- `backup.yml`: domingos 05:23 y a mano. `pg_dump` (cliente PostgreSQL 18) → verificación con `pg_restore --list` → cifrado AES-256 (gpg) con `BACKUP_PASSPHRASE` → artifact 90 días. El repo es público: nunca se sube sin cifrar. Restauración probada localmente.

## D60 — "Ayer" en el mapa (03/12/2026)
- Nuevo período **Ayer** entre "Hoy" y "7 días" (pedido de Hernán): pluviómetros (`yday_status`, `yday_mm`, `yday_qualifier` en `/public/gauges`), departamentos, resumen de la red y estaciones REM (`/public/rem/stations?days=1&on=<ayer>`). La ficha de cada pluviómetro muestra hoy, ayer, 7 y 30 días.
