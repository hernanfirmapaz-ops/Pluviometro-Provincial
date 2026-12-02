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

## Pendiente de Fase 1 (próximas entregas)
- ~~PWA instalable + cola offline~~ ✅ 01/12/2026 (prueba e2e `e2e/test_offline.py`).
- Recuperación de contraseña por correo.
- ~~Calendario mensual y filtros por período~~ ✅ 01/12/2026.
- ~~Verificar la migración 0001 contra Postgres/PostGIS real~~ ✅ 01/12/2026 (+ CI en cada PR).
- ~~Edición de pluviómetro y cambio de ubicación~~ ✅ 01/12/2026.
