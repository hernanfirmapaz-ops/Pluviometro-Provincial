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
| D10 | Tokens en `sessionStorage` | No persistir credenciales (§13.3); costo: re-login al cerrar el navegador | Al agregar PWA offline |

## Pendiente de Fase 1 (próximas entregas)
- PWA instalable + cola offline en IndexedDB (la API ya es idempotente).
- Recuperación de contraseña por correo.
- Vista calendario mensual y filtros por período en el frontend.
- Verificar la migración 0001 contra Postgres/PostGIS real (no se pudo ejecutar en el entorno de desarrollo).
- Edición de pluviómetro y "cambiar ubicación" desde la interfaz.
