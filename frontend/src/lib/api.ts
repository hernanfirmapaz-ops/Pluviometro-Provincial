// Cliente de la API. Tokens en localStorage para que la app instalada siga logueada en el campo
// (nunca se guarda la contraseña; "Salir" borra tokens y caché). Ver docs/DECISIONES.md D10.
import { authStore, QUEUE_CHANNEL, SYNC_TAG } from "./idb";
import { idbStore, Pending, Queue, SendResult } from "./queue";
// En producción la API vive en otro dominio: VITE_API_URL completa o VITE_API_HOST (host que entrega Render).
const BASE = import.meta.env.VITE_API_URL
  ?? (import.meta.env.VITE_API_HOST ? `https://${import.meta.env.VITE_API_HOST}/api/v1` : "/api/v1");

export type Gauge = { id: string; establishment_id: string; establishment_name: string; client_name: string | null; code: string; name: string;
  lat: number; lon: number; location_source: string; location_accuracy_m: number | null; status: string; visibility: string;
  notes: string | null; warnings: string[]; instrument: "RAIN_GAUGE" | "CAN" | "CONTAINER" | "NONE"; orifice_diameter_cm: string | null };
export type Month = { month: string; days_in_period: number; days_with_data: number; days_missing: number;
  days_with_rain: number; total_observed_mm: string; max_daily_mm: string | null; coverage_pct: number; complete: boolean };
export type Establishment = { id: string; name: string; description?: string | null; client_name: string | null };
export type EventKind = "HAIL" | "FROST" | "WIND";
export type EventIntensity = "LEVE" | "MODERADO" | "FUERTE";
export type WeatherEventT = { id: string; gauge_id: string; observation_date: string; kind: EventKind; intensity: EventIntensity; comment: string | null };
export type PublicEvent = { observation_date: string; kind: EventKind; intensity: EventIntensity; lat: number; lon: number; department_name: string | null };
export type DayStatus = "RECORDED_RAIN" | "RECORDED_ZERO" | "MISSING" | "PENDING_REVIEW" | "REJECTED" | "REPORTED_RAIN" | "REPORTED_DRY";
export type AdminUser = { id: string; email: string; display_name: string; created_at: string; status: string };
export type Normal = { station: string; km: number; years: number; first_year: number; last_year: number; mean_mm: string; min_mm: string; max_mm: string } | null;
export type NeighborCheck = { date: string; verdict: "COINCIDE" | "DIFERENCIA" | "SIN_REFERENCIA"; station?: string; km?: number; window?: string; rem_mm?: string };
export type Day = { date: string; status: DayStatus; rainfall_mm: string | null; qualifier?: string | null };
export type Summary = { days_in_period: number; days_with_data: number; days_missing: number; days_with_rain: number;
  days_zero: number; total_observed_mm: string; max_daily_mm: string | null; mean_per_observed_day_mm: string | null; coverage_pct: number; label: string };
export type Observation = { id: string; observation_date: string; rainfall_mm: string; measurement_status: string };

export class ApiError extends Error {
  constructor(public status: number, public detail: any) {
    super(typeof detail === "string" ? detail : detail?.message ?? humanize(detail));
  }
}
function humanize(d: any): string {
  if (Array.isArray(d)) return d.map((e) => String(e.msg).replace(/^Value error, /, "")).join(" · ");
  return "Error inesperado.";
}

const ls = {
  get: (k: string) => { try { return localStorage.getItem(k); } catch { return null; } },
  set: (k: string, v: string) => { try { localStorage.setItem(k, v); } catch {} },
  del: (k: string) => { try { localStorage.removeItem(k); } catch {} },
};
const tok = {
  get: (k: "a" | "r") => ls.get("pl_" + k),
  set: (a: string, r: string) => { ls.set("pl_a", a); ls.set("pl_r", r); shareSessionWithSW(); },
  clear: () => { ls.del("pl_a"); ls.del("pl_r"); authStore.clear().catch(() => {}); },
};

/** Copia la sesión a IndexedDB para que el service worker pueda enviar pendientes con la app cerrada. */
export function shareSessionWithSW() {
  const me = cachedMe(), a = tok.get("a"), r = tok.get("r");
  if (!me || !a || !r) return;
  const api_base = new URL(BASE, location.origin).href.replace(/\/$/, "");
  authStore.set({ api_base, access: a, refresh: r, user_id: me.id }).catch(() => {});
}

/** Pide al navegador que envíe la cola apenas haya señal (Android/Chrome). En iPhone no existe: no hace nada. */
export async function requestBackgroundSync(): Promise<boolean> {
  try {
    const reg: any = await navigator.serviceWorker?.ready;
    if (!reg?.sync) return false;
    await reg.sync.register(SYNC_TAG);
    return true;
  } catch { return false; }
}
export type Me = { id: string; display_name: string; email: string; is_admin: boolean; share_consent_at: string | null };
export const isLogged = () => !!tok.get("r");
export const cachedMe = (): Me | null => { try { return JSON.parse(ls.get("pl_me") ?? "null"); } catch { return null; } };
export const logout = () => { tok.clear(); for (const k of ["pl_me", "pl_gauges", "pl_last_gauge"]) ls.del(k);
  try { Object.keys(localStorage).filter((k) => k.startsWith("pl_hist_")).forEach(ls.del); } catch {} };
/** Error de red (sin señal, servidor inalcanzable): la lectura debe quedar en el celular. */
export const isNetworkError = (e: unknown) => e instanceof TypeError || (e instanceof ApiError && e.status >= 500);

// Pedidos en curso (D53): alimenta el indicador de carga del mapa y la barra superior.
let inFlight = 0;
const busySubs = new Set<(n: number) => void>();
export const busy = {
  get: () => inFlight,
  subscribe(f: (n: number) => void) { busySubs.add(f); return () => { busySubs.delete(f); }; },
};
const setBusy = (d: number) => { inFlight = Math.max(0, inFlight + d); busySubs.forEach((f) => f(inFlight)); };

async function req<T>(path: string, init: RequestInit = {}, retry = true): Promise<T> {
  setBusy(1);
  try { return await reqRaw<T>(path, init, retry); } finally { setBusy(-1); }
}

async function reqRaw<T>(path: string, init: RequestInit = {}, retry = true): Promise<T> {
  if (typeof navigator !== "undefined" && navigator.onLine === false) throw new TypeError("offline");
  const h: Record<string, string> = init.body instanceof FormData ? {} : { "Content-Type": "application/json" };
  const a = tok.get("a");
  if (a) h.Authorization = `Bearer ${a}`;
  const r = await fetch(BASE + path, { ...init, headers: { ...h, ...(init.headers as any) } });
  if (r.status === 401 && retry && tok.get("r")) {
    const rr = await fetch(BASE + "/auth/refresh", { method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ refresh_token: tok.get("r") }) });
    if (rr.ok) { const t = await rr.json(); tok.set(t.access_token, t.refresh_token); return reqRaw(path, init, false); }
    tok.clear();
  }
  if (!r.ok) { let d: any; try { d = (await r.json()).detail; } catch { d = r.statusText; } throw new ApiError(r.status, d); }
  if (r.status === 204) return undefined as T;
  return (r.headers.get("content-type") ?? "").includes("json") ? r.json() : (r.text() as any);
}

const post = <T,>(p: string, b: unknown) => req<T>(p, { method: "POST", body: JSON.stringify(b) });

export const api = {
  async register(email: string, password: string, display_name: string, share_consent = true) {
    const t = await post<any>("/auth/register", { email, password, display_name, share_consent }); tok.set(t.access_token, t.refresh_token);
  },
  async login(email: string, password: string) {
    const t = await post<any>("/auth/login", { email, password }); tok.set(t.access_token, t.refresh_token);
  },
  forgot: (email: string) => post<{ detail: string }>("/auth/forgot", { email }),
  async reset(token: string, password: string) {
    const t = await post<any>("/auth/reset", { token, password }); tok.set(t.access_token, t.refresh_token);
  },
  adminUsers: (q: string) => req<AdminUser[]>(`/admin/users?q=${encodeURIComponent(q)}`),
  adminResetLink: (id: string) => post<{ url: string; expires_at: string }>(`/admin/users/${id}/reset-link`, {}),
  async me(): Promise<Me> {
    try { const m = await req<Me>("/me"); ls.set("pl_me", JSON.stringify(m)); shareSessionWithSW(); return m; }
    catch (e) { const c = cachedMe(); if (isNetworkError(e) && c) return c; throw e; }
  },
  establishments: () => req<Establishment[]>("/establishments"),
  createEstablishment: (name: string, client_name: string | null = null) => post<Establishment>("/establishments", { name, client_name }),
  updateEstablishment: (id: string, name: string, client_name: string | null) =>
    req<Establishment>(`/establishments/${id}`, { method: "PATCH", body: JSON.stringify({ name, client_name }) }),
  events: (g: string, f: string, t: string) => req<WeatherEventT[]>(`/gauges/${g}/events?from=${f}&to=${t}`),
  saveEvent: (b: { gauge_id: string; observation_date: string; kind: EventKind; intensity: EventIntensity; comment?: string | null }) =>
    post<WeatherEventT>("/events", b),
  deleteEvent: (id: string) => req<void>(`/events/${id}`, { method: "DELETE" }),
  pushKey: () => req<{ public_key: string }>("/push/key"),
  pushSubscribe: (s: PushSubscriptionJSON) => post<{ ok: boolean }>("/push/subscribe", s),
  pushUnsubscribe: (endpoint: string) => post<{ ok: boolean }>("/push/unsubscribe", { endpoint }),
  nearbyRain: () => req<{ gauge_id: string; gauge_name: string; date: string; mm: string; source: string }[]>("/alerts/nearby"),
  /** Lista de pluviómetros; sin señal devuelve la última copia guardada en el celular. */
  async gauges(): Promise<{ list: Gauge[]; offline: boolean }> {
    try { const g = await req<Gauge[]>("/gauges"); ls.set("pl_gauges", JSON.stringify(g)); return { list: g, offline: false }; }
    catch (e) {
      if (!isNetworkError(e)) throw e;
      try { return { list: JSON.parse(ls.get("pl_gauges") ?? "[]"), offline: true }; } catch { return { list: [], offline: true }; }
    }
  },
  createGauge: (b: object) => post<Gauge>("/gauges", b),
  patchGauge: (id: string, b: object) => req<Gauge>(`/gauges/${id}`, { method: "PATCH", body: JSON.stringify(b) }),
  monthly: (g: string, f: string, t: string) => req<Month[]>(`/analytics/gauge/${g}/monthly?from=${f}&to=${t}`),
  adminStats: () => req<{ users: number; gauges: number; gauges_public: number; observations: number;
    last_observation_date: string | null }>("/admin/stats"),
  adminCsv: (f: string, t: string) => req<string>(`/admin/observations.csv?from=${f}&to=${t}`),
  remRuns: () => req<RemRun[]>("/admin/rem/runs"),
  remImport: (days: number) => req<RemRun>(`/admin/rem/import?days=${days}`, { method: "POST" }),
  remUpload: (id: string, f: File) => { const fd = new FormData(); fd.append("file", f);
    return req<RemRun>(`/admin/rem/upload?external_id=${encodeURIComponent(id)}`, { method: "POST", body: fd }); },
  createObservation: (b: object) => post<Observation>("/observations", b),
  correct: (id: string, rainfall_mm: string, reason: string) =>
    post<Observation>(`/observations/${id}/corrections`, { rainfall_mm, reason }),
  daily: (g: string, f: string, t: string) => req<Day[]>(`/analytics/gauge/${g}/daily?from=${f}&to=${t}`),
  normal: (g: string, f: string, t: string) => req<Normal>(`/analytics/gauge/${g}/normal?from=${f}&to=${t}`),
  neighbors: (g: string, f: string, t: string, live = false) =>
    req<NeighborCheck[]>(`/analytics/gauge/${g}/neighbors?from=${f}&to=${t}${live ? "&live=true" : ""}`),
  summary: (g: string, f: string, t: string) => req<Summary>(`/analytics/gauge/${g}/summary?from=${f}&to=${t}`),
  observations: (g: string, f: string, t: string) => req<Observation[]>(`/gauges/${g}/observations?from=${f}&to=${t}`),
  csv: (g: string, f: string, t: string) => req<string>(`/exports/gauge/${g}.csv?from=${f}&to=${t}`),
};

async function sendObservation(p: Pending): Promise<SendResult> {
  try {
    const obs = await api.createObservation({ gauge_id: p.gauge_id, observation_date: p.observation_date,
      rainfall_mm: p.rainfall_mm, comment: p.comment, client_operation_id: p.client_operation_id,
      confirm_extreme: p.confirm_extreme, ...(p.measurement_status ? { measurement_status: p.measurement_status } : {}),
      ...(p.reading_qualifier ? { reading_qualifier: p.reading_qualifier } : {}) });
    return { kind: "ok", obs };
  } catch (e) {
    if (isNetworkError(e)) return { kind: "network" };
    if (e instanceof ApiError) {
      if (e.status === 401) return { kind: "auth" };
      if (e.detail?.code === "DUPLICATE_DAY") return { kind: "conflict", message: e.message,
        existing: { id: e.detail.existing.id, rainfall_mm: e.detail.existing.rainfall_mm } };
      if (e.detail?.code === "EXTREME_VALUE") return { kind: "extreme", message: e.message };
      return { kind: "invalid", message: e.message };
    }
    return { kind: "network" };
  }
}

export const queue = new Queue(idbStore(), sendObservation);
queue.onQueued = () => { requestBackgroundSync(); };
// Si el service worker envió pendientes en segundo plano, la pantalla se actualiza.
try { new BroadcastChannel(QUEUE_CHANNEL).onmessage = () => queue.emit(); } catch {}

export const todayAR = () => new Intl.DateTimeFormat("en-CA", { timeZone: "America/Argentina/San_Luis" }).format(new Date());
export const addDays = (iso: string, n: number) => {
  const d = new Date(iso + "T12:00:00Z"); d.setUTCDate(d.getUTCDate() + n); return d.toISOString().slice(0, 10);
};
export const fmtMM = (v: string | number | null) =>
  v === null || v === "" ? "—" : Number(String(v).replace(",", ".")).toLocaleString("es-AR", { minimumFractionDigits: 1, maximumFractionDigits: 1 });

export const lastGauge = {
  get: () => { try { return localStorage.getItem("pl_last_gauge") ?? ""; } catch { return ""; } },
  set: (id: string) => { try { localStorage.setItem("pl_last_gauge", id); } catch {} },
};

export type PeriodAgg = { total_mm: string | null; days_with_data: number; days_in_period: number;
  at_least?: boolean; days_reported_rain?: number };
export type PublicGauge = { id: string; establishment_name: string; name: string; lat: number; lon: number;
  location_precision: string; department_id: string | null; department_name: string | null; gauge_type: string; last_observation_date: string | null; last_rainfall_mm: string | null;
  day_status: DayStatus; day_mm: string | null; d7: PeriodAgg; d30: PeriodAgg; instrument?: string; day_qualifier?: string | null;
  yday_status: DayStatus; yday_mm: string | null; yday_qualifier?: string | null };
export type Territory = { id: string; name: string; short_name: string; label_lat: number; label_lon: number; seat: string | null; territory_type: string; geometry: GeoJSON.MultiPolygon };
export type DepartmentSummary = { id: string; name: string; stations_public: number; stations_with_data: number;
  median: number | null; mean: number | null; min: number | null; max: number | null };
export type NetworkSummary = { stations_public: number; stations_with_data: number; mean: number | null;
  median: number | null; min: number | null; max: number | null; note: string };

/** Mapa de aportes: no requiere cuenta. */
export type RemRun = { started_at: string; date_from: string; date_to: string; stations_ok: number; stations_failed: number;
  rows_new: number; rows_changed: number; rows_discarded: number; detail: { failed?: Record<string, string>; discarded?: unknown[] } | null };
export type RemStation = { external_id: string; name: string; lat: number; lon: number; department_name: string | null;
  active: boolean; day_mm: string | null; period_mm: string | null; days_with_data: number; days_in_period: number;
  last_data_date: string | null; series_from: string | null; portal_series_from: string | null;
  mean_annual_mm: number | null; full_years: number | null; elevation_m: number | null;
  partial_days: number; isolated_days: number; partial_days_history: number | null; isolated_extremes: number | null };
export type RemDay = Day & { coverage_hours: number | null; quality_flag: "PARCIAL" | "AISLADO" | null };
export type RemStations = { provider: string; attribution: string; date_from: string; date_to: string;
  last_import_at: string | null; stations: RemStation[] };

export const publicApi = {
  gauges: () => req<PublicGauge[]>("/public/gauges"),
  events: (days: number) => req<PublicEvent[]>(`/public/events?days=${days}`),
  daily: (id: string, f: string, t: string) => req<Day[]>(`/public/gauges/${id}/daily?from=${f}&to=${t}`),
  summary: (f: string, t: string) => req<NetworkSummary>(`/public/network-summary?from=${f}&to=${t}`),
  territories: () => req<{ attribution: string; territories: Territory[] }>("/public/territories"),
  departments: (f: string, t: string) =>
    req<{ note: string; departments: DepartmentSummary[] }>(`/public/department-summary?from=${f}&to=${t}`),
  rem: (days: number, on?: string) => req<RemStations>(`/public/rem/stations?days=${days}${on ? `&on=${on}` : ""}`),
  remDaily: (id: string, f: string, t: string) => req<RemDay[]>(`/public/rem/stations/${id}/daily?from=${f}&to=${t}`),
};
