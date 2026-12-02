# Publicar la app (Neon + Render)

Costo inicial: **USD 0**. Tiempo: ~20 minutos. No hace falta instalar nada en la PC.

| Pieza | Servicio | Plan |
|---|---|---|
| Base de datos (PostgreSQL + PostGIS) | Neon | Free (permanente, 1 GB) |
| API | Render, web service Docker | Free (se duerme tras 15 min sin uso; despierta en ~1 min) |
| Web / app del celular | Render, static site | Free (siempre activa) |

## 1. Base de datos en Neon
1. Entrar a https://neon.com y crear cuenta (con GitHub o Google).
2. **Create project** → nombre `pluviometro-san-luis`, Postgres 16 o superior, región **AWS São Paulo** (la más cercana).
3. En **Connect**, copiar la *connection string* (empieza con `postgresql://` y termina con `sslmode=require`).

## 2. Aprobar la Fase 1–2 en GitHub
En https://github.com/hernanfirmapaz-ops/Pluviometro-Provincial/pull/1 → **Merge pull request**. Render publica la rama `main`.

## 3. API y web en Render
1. Entrar a https://render.com y crear cuenta **con GitHub**.
2. **New → Blueprint** → elegir el repositorio `Pluviometro-Provincial` → Render lee `render.yaml`.
3. Completar las dos variables que pide:
   - `DATABASE_URL`: la cadena de Neon del paso 1.
   - `ADMIN_EMAILS`: tu correo (con ese correo quedás como administrador al registrarte).
4. **Apply**. La primera publicación tarda ~5–10 min. La API crea sola las tablas (migraciones).

## 3 bis. Importación diaria de la REM
1. En Render → `pluviometro-api` → **Environment** → copiar el valor de `IMPORT_TOKEN` (lo genera Render).
2. En GitHub → repo → **Settings → Secrets and variables → Actions → New repository secret**:
   - `API_URL` = `https://pluviometro-api.onrender.com`
   - `IMPORT_TOKEN` = el valor copiado.
3. **Actions → Importación diaria REM San Luis → Run workflow** para la primera carga.
4. Si termina con "OK 0" (el servidor no llega a clima.sanluis.gob.ar): usar **Admin → Red oficial REM → Carga manual**.

## 4. Comprobar
- API: `https://pluviometro-api.onrender.com/health` → `{"status":"ok"}`.
- App: `https://pluviometro-web.onrender.com` → registrarse con el correo de `ADMIN_EMAILS` → aparece **Admin** arriba.
- Mapa público: `https://pluviometro-web.onrender.com/#mapa` → **Red REM**: 59 estaciones.

(Si Render asigna otro nombre porque el elegido estaba ocupado, los links cambian; la conexión entre web y API se configura sola.)

## Compartir por WhatsApp
- Link para productores: `https://pluviometro-web.onrender.com` (en la app: **Cargar → Invitar por WhatsApp**).
- Link del mapa: `https://pluviometro-web.onrender.com/#mapa` (en la app: **Mapa → Compartir mapa por WhatsApp**).
- Al pegar el link en WhatsApp aparece una vista previa con imagen y título. Si no aparece la imagen: en Render, `pluviometro-web` → Environment → `SITE_URL` = `https://pluviometro-web.onrender.com` y *Manual Deploy*.
- Quien abre el link desde WhatsApp ve un aviso para instalarla (abrir en Chrome → Agregar a pantalla principal).

## Mantenimiento
- Cada cambio aprobado en `main` se publica solo.
- Para que la API no se duerma: en Render, servicio `pluviometro-api` → *Instance type* → **Starter** (USD 7/mes).
- Copias de seguridad: Neon guarda historial de cambios (restauración por punto en el tiempo, según plan).
- Si la conexión web→API falla (CORS): en `pluviometro-api` → Environment → `CORS_ORIGINS` = dominio de la web; en `pluviometro-web` → `VITE_API_HOST` = dominio de la API, y volver a publicar.
