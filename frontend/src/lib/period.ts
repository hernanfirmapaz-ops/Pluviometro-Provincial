// Períodos y cálculos de presentación. Las reglas (cero ≠ faltante) vienen ya resueltas por la API;
// acá solo se agrupa para mostrar, sin convertir nunca un día sin dato en 0.
import type { Day } from "./api";

export type Preset = "7d" | "30d" | "mes" | "mes_ant" | "campana" | "anio" | "12m" | "custom";
export const PRESETS: { id: Preset; label: string }[] = [
  { id: "7d", label: "7 días" }, { id: "30d", label: "30 días" }, { id: "mes", label: "Este mes" },
  { id: "mes_ant", label: "Mes anterior" }, { id: "campana", label: "Campaña (jul–jun)" }, { id: "anio", label: "Este año" }, { id: "12m", label: "12 meses" },
  { id: "custom", label: "Elegir fechas" },
];

const iso = (y: number, m: number, d: number) => new Date(Date.UTC(y, m, d)).toISOString().slice(0, 10);
export const addDays = (s: string, n: number) => {
  const d = new Date(s + "T12:00:00Z"); d.setUTCDate(d.getUTCDate() + n); return d.toISOString().slice(0, 10);
};
export const monthStart = (s: string) => s.slice(0, 8) + "01";
export const monthEnd = (s: string) => { const [y, m] = s.split("-").map(Number); return iso(y, m, 0); };
export const addMonths = (s: string, n: number) => { const [y, m] = s.split("-").map(Number); return iso(y, m - 1 + n, 1); };

/** Rango [desde, hasta] de un preset. Nunca pasa de hoy. */
export function presetRange(p: Preset, today: string): [string, string] {
  const [y, m] = today.split("-").map(Number);
  switch (p) {
    case "7d": return [addDays(today, -6), today];
    case "30d": return [addDays(today, -29), today];
    case "mes": return [monthStart(today), today];
    case "mes_ant": return [iso(y, m - 2, 1), iso(y, m - 1, 0)];
    case "campana": return [iso(m >= 7 ? y : y - 1, 6, 1), today];   // campaña agrícola: 1/7 a 30/6
    case "anio": return [iso(y, 0, 1), today];
    case "12m": return [addMonths(today, -11), today];
    default: return [addDays(today, -29), today];
  }
}

export const daysBetween = (a: string, b: string) =>
  Math.round((Date.parse(b + "T12:00:00Z") - Date.parse(a + "T12:00:00Z")) / 864e5) + 1;

/** Celdas de un calendario mensual que empieza el lunes. null = relleno fuera del mes. */
export function monthGrid(month: string): (string | null)[] {
  const first = monthStart(month), last = monthEnd(month);
  const dow = (new Date(first + "T12:00:00Z").getUTCDay() + 6) % 7; // 0 = lunes
  const cells: (string | null)[] = Array(dow).fill(null);
  for (let d = first; d <= last; d = addDays(d, 1)) cells.push(d);
  while (cells.length % 7) cells.push(null);
  return cells;
}

/** Acumulado progresivo: solo suma días con dato válido; en días sin dato la curva se mantiene y se marca. */
export function cumulative(days: Day[]) {
  let acc = 0;
  return days.map((d) => {
    const valid = d.status === "RECORDED_RAIN" || d.status === "RECORDED_ZERO";
    if (valid) acc += Number(d.rainfall_mm);
    return { date: d.date, daily: valid ? Number(d.rainfall_mm) : null, acc: Math.round(acc * 100) / 100, missing: d.status === "MISSING" };
  });
}

/** Escala de color secuencial (azules) por mm. Devuelve índice 0..5; -1 = sin dato. */
export const BREAKS = [0.1, 5, 15, 30, 60];
export function rainClass(d: Day): number {
  if (d.status === "MISSING" || d.status === "REJECTED" || d.rainfall_mm === null) return -1;
  if (d.qualifier === "TRACE") return 1;   // llovió menos de lo medible: día de lluvia
  const v = Number(d.rainfall_mm);
  let i = 0; while (i < BREAKS.length && v >= BREAKS[i]) i++;
  return i;
}

const MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"];
const MESES_L = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"];
export const monthLabel = (ym: string, long = false) => {
  const [y, m] = ym.split("-").map(Number); return `${(long ? MESES_L : MESES)[m - 1]} ${long ? y : String(y).slice(2)}`;
};
export const shortDate = (s: string) => `${Number(s.slice(8))}/${Number(s.slice(5, 7))}`;
