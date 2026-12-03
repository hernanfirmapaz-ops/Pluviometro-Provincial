/// Service worker propio: caché de la app (como antes) + envío de lecturas pendientes en segundo plano.
// Background Sync: Chrome en Android dispara "sync" cuando vuelve la señal, aunque la app esté cerrada.
// En iPhone no existe; ahí las pendientes se envían al abrir la app.
import { CacheableResponsePlugin } from "workbox-cacheable-response";
import { ExpirationPlugin } from "workbox-expiration";
import { cleanupOutdatedCaches, createHandlerBoundToURL, precacheAndRoute } from "workbox-precaching";
import { NavigationRoute, registerRoute } from "workbox-routing";
import { CacheFirst } from "workbox-strategies";
import { authStore, QUEUE_CHANNEL, SYNC_TAG } from "./lib/idb";
import { idbStore, Pending, Queue, SendResult } from "./lib/queue";

const sw = self as any;

// @ts-ignore: vite-plugin-pwa reemplaza self.__WB_MANIFEST por la lista de archivos al compilar
precacheAndRoute(self.__WB_MANIFEST);
cleanupOutdatedCaches();
registerRoute(new NavigationRoute(createHandlerBoundToURL("/index.html"), { denylist: [/^\/api\//] }));
registerRoute(({ url }: { url: URL }) => /^[abc]\.tile\.openstreetmap\.org$/.test(url.hostname),
  new CacheFirst({ cacheName: "mapa", plugins: [
    new ExpirationPlugin({ maxEntries: 1500, maxAgeSeconds: 30 * 24 * 3600 }),
    new CacheableResponsePlugin({ statuses: [0, 200] })] }));

sw.addEventListener("message", (e: any) => { if (e.data?.type === "SKIP_WAITING") sw.skipWaiting(); });
sw.addEventListener("activate", (e: any) => e.waitUntil(sw.clients.claim()));
// Versión nueva = se activa sola (D49): sin esto quedaba "esperando" y el usuario seguía viendo la versión vieja.
sw.addEventListener("install", () => sw.skipWaiting());

async function post(base: string, token: string, p: Pending) {
  return fetch(base + "/observations", {
    method: "POST",
    headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
    body: JSON.stringify({ gauge_id: p.gauge_id, observation_date: p.observation_date, rainfall_mm: p.rainfall_mm,
      comment: p.comment, client_operation_id: p.client_operation_id, confirm_extreme: p.confirm_extreme,
      ...(p.measurement_status ? { measurement_status: p.measurement_status } : {}),
      ...(p.reading_qualifier ? { reading_qualifier: p.reading_qualifier } : {}) }),
  });
}

/** Envía una lectura con la sesión guardada; si el token venció, lo renueva una vez. */
async function send(p: Pending): Promise<SendResult> {
  const a = await authStore.get();
  if (!a || a.user_id !== p.user_id) return { kind: "auth" };
  try {
    let r = await post(a.api_base, a.access, p);
    if (r.status === 401) {
      const rr = await fetch(a.api_base + "/auth/refresh", { method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ refresh_token: a.refresh }) });
      if (!rr.ok) return { kind: "auth" };
      const t = await rr.json();
      await authStore.set({ ...a, access: t.access_token, refresh: t.refresh_token });
      r = await post(a.api_base, t.access_token, p);
    }
    if (r.ok) return { kind: "ok", obs: await r.json() };
    if (r.status >= 500) return { kind: "network" };
    if (r.status === 401) return { kind: "auth" };
    const d = (await r.json().catch(() => ({})))?.detail;
    if (d?.code === "DUPLICATE_DAY") return { kind: "conflict", message: d.message, existing: { id: d.existing.id, rainfall_mm: d.existing.rainfall_mm } };
    if (d?.code === "EXTREME_VALUE") return { kind: "extreme", message: d.message };
    return { kind: "invalid", message: typeof d === "string" ? d : "No se pudo guardar." };
  } catch {
    return { kind: "network" };
  }
}

const queue = new Queue(idbStore(), send);

async function backgroundSync() {
  const a = await authStore.get();
  if (!a) return;
  const { done, left } = await queue.syncDetailed(a.user_id, true);
  if (done) new BroadcastChannel(QUEUE_CHANNEL).postMessage({ type: "synced", done });
  if (left) throw new Error("sin conexión todavía"); // el navegador reintenta más tarde
}

sw.addEventListener("sync", (e: any) => { if (e.tag === SYNC_TAG) e.waitUntil(backgroundSync()); });

// Avisos "llovió cerca tuyo" (D57): el servidor manda {title, body, url}; al tocarlo se abre la app en Cargar.
sw.addEventListener("push", (e: any) => {
  let d: { title?: string; body?: string; url?: string } = {};
  try { d = e.data?.json() ?? {}; } catch { d = { body: e.data?.text() }; }
  e.waitUntil(sw.registration.showNotification(d.title || "Pluviómetro San Luis", {
    body: d.body || "Llovió cerca de tu campo. ¿Cuánto llovió?", icon: "/icon-192.png", badge: "/icon-192.png",
    tag: "lluvia-cerca", data: { url: d.url || "/" } }));
});
sw.addEventListener("notificationclick", (e: any) => {
  e.notification.close();
  const url = new URL(e.notification.data?.url || "/", sw.location.origin).href;
  e.waitUntil(sw.clients.matchAll({ type: "window", includeUncontrolled: true }).then((ws: any[]) => {
    const w = ws.find((c) => c.url.startsWith(sw.location.origin));
    return w ? w.focus().then(() => w.navigate?.(url)) : sw.clients.openWindow(url);
  }));
});
