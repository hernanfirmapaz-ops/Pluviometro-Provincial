// Cliente de la API. Tokens en sessionStorage (no se persisten contraseñas).
const BASE = import.meta.env.VITE_API_URL ?? "/api/v1";

export type Gauge = { id: string; establishment_id: string; code: string; name: string; lat: number; lon: number;
  location_source: string; status: string; visibility: string; warnings: string[] };
export type Establishment = { id: string; name: string };
export type DayStatus = "RECORDED_RAIN" | "RECORDED_ZERO" | "MISSING" | "PENDING_REVIEW" | "REJECTED";
export type Day = { date: string; status: DayStatus; rainfall_mm: string | null };
export type Summary = { days_in_period: number; days_with_data: number; days_missing: number; days_with_rain: number;
  days_zero: number; total_observed_mm: string; max_daily_mm: string | null; coverage_pct: number; label: string };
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

const tok = {
  get: (k: "a" | "r") => { try { return sessionStorage.getItem("pl_" + k); } catch { return null; } },
  set: (a: string, r: string) => { try { sessionStorage.setItem("pl_a", a); sessionStorage.setItem("pl_r", r); } catch {} },
  clear: () => { try { sessionStorage.removeItem("pl_a"); sessionStorage.removeItem("pl_r"); } catch {} },
};
export const isLogged = () => !!tok.get("a");
export const logout = () => tok.clear();

async function req<T>(path: string, init: RequestInit = {}, retry = true): Promise<T> {
  const h: Record<string, string> = { "Content-Type": "application/json" };
  const a = tok.get("a");
  if (a) h.Authorization = `Bearer ${a}`;
  const r = await fetch(BASE + path, { ...init, headers: { ...h, ...(init.headers as any) } });
  if (r.status === 401 && retry && tok.get("r")) {
    const rr = await fetch(BASE + "/auth/refresh", { method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ refresh_token: tok.get("r") }) });
    if (rr.ok) { const t = await rr.json(); tok.set(t.access_token, t.refresh_token); return req(path, init, false); }
    tok.clear();
  }
  if (!r.ok) { let d: any; try { d = (await r.json()).detail; } catch { d = r.statusText; } throw new ApiError(r.status, d); }
  if (r.status === 204) return undefined as T;
  return (r.headers.get("content-type") ?? "").includes("json") ? r.json() : (r.text() as any);
}

const post = <T,>(p: string, b: unknown) => req<T>(p, { method: "POST", body: JSON.stringify(b) });

export const api = {
  async register(email: string, password: string, display_name: string) {
    const t = await post<any>("/auth/register", { email, password, display_name }); tok.set(t.access_token, t.refresh_token);
  },
  async login(email: string, password: string) {
    const t = await post<any>("/auth/login", { email, password }); tok.set(t.access_token, t.refresh_token);
  },
  me: () => req<{ display_name: string; email: string }>("/me"),
  establishments: () => req<Establishment[]>("/establishments"),
  createEstablishment: (name: string) => post<Establishment>("/establishments", { name }),
  gauges: () => req<Gauge[]>("/gauges"),
  createGauge: (b: object) => post<Gauge>("/gauges", b),
  createObservation: (b: object) => post<Observation>("/observations", b),
  correct: (id: string, rainfall_mm: string, reason: string) =>
    post<Observation>(`/observations/${id}/corrections`, { rainfall_mm, reason }),
  daily: (g: string, f: string, t: string) => req<Day[]>(`/analytics/gauge/${g}/daily?from=${f}&to=${t}`),
  summary: (g: string, f: string, t: string) => req<Summary>(`/analytics/gauge/${g}/summary?from=${f}&to=${t}`),
  observations: (g: string, f: string, t: string) => req<Observation[]>(`/gauges/${g}/observations?from=${f}&to=${t}`),
  csv: (g: string, f: string, t: string) => req<string>(`/exports/gauge/${g}.csv?from=${f}&to=${t}`),
};

export const todayAR = () => new Intl.DateTimeFormat("en-CA", { timeZone: "America/Argentina/San_Luis" }).format(new Date());
export const addDays = (iso: string, n: number) => {
  const d = new Date(iso + "T12:00:00Z"); d.setUTCDate(d.getUTCDate() + n); return d.toISOString().slice(0, 10);
};
export const fmtMM = (v: string | number | null) =>
  v === null ? "—" : Number(v).toLocaleString("es-AR", { minimumFractionDigits: 1, maximumFractionDigits: 1 });
