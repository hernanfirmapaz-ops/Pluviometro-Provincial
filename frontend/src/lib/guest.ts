import { Instrument, Qualifier } from "./reading";

// Modo invitado (D48): se carga lluvia sin cuenta; queda SOLO en este celular (localStorage) y no aparece en el mapa.
// Al crear cuenta o ingresar, se ofrece pasar todo a un punto de medición de la cuenta.
export type GuestReading = { id: string; date: string; status: "RECORDED_RAIN" | "RECORDED_ZERO" | "REPORTED_RAIN" | "REPORTED_DRY";
  mm: string; qualifier?: Qualifier | null; saved_at: string };
export type GuestPos = { lat: number; lon: number; src: "GPS" | "MAP" | "MANUAL"; acc?: number };
export type GuestData = { instrument: Instrument; diameter_cm?: number | null; pos?: GuestPos | null; readings: GuestReading[] };

const KEY = "pl_guest";
const empty = (): GuestData => ({ instrument: "RAIN_GAUGE", readings: [] });

export const guest = {
  get(): GuestData {
    try { const g = JSON.parse(localStorage.getItem(KEY) ?? "null"); return g && Array.isArray(g.readings) ? g : empty(); }
    catch { return empty(); }
  },
  set(g: GuestData) { try { localStorage.setItem(KEY, JSON.stringify(g)); } catch { /* sin espacio: se pierde */ } },
  /** Una lectura por día: la nueva reemplaza a la anterior de esa fecha. */
  add(r: Omit<GuestReading, "id" | "saved_at">) {
    const g = guest.get();
    g.readings = [...g.readings.filter((x) => x.date !== r.date),
      { ...r, id: crypto.randomUUID(), saved_at: new Date().toISOString() }].sort((a, b) => b.date.localeCompare(a.date));
    guest.set(g); return g;
  },
  remove(id: string) { const g = guest.get(); g.readings = g.readings.filter((x) => x.id !== id); guest.set(g); return g; },
  clear() { try { localStorage.removeItem(KEY); } catch { /* nada */ } },
  count: () => guest.get().readings.length,
};

const TOUR = "pl_tour_visto";
export const tourSeen = { get: () => { try { return !!localStorage.getItem(TOUR); } catch { return true; } },
  set: () => { try { localStorage.setItem(TOUR, "1"); } catch { /* nada */ } } };
