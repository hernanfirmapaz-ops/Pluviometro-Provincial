import { fmtMM } from "./api";

// Medidores y lecturas (D44–D46): pluviómetro, lata/cilindro, balde/botella o sin medidor.
export type Instrument = "RAIN_GAUGE" | "CAN" | "CONTAINER" | "NONE";
export type Qualifier = "TRACE" | "OVERFLOW" | "LIGHT" | "MODERATE" | "HEAVY";

export const INSTRUMENTS: { id: Instrument; label: string; help: string }[] = [
  { id: "RAIN_GAUGE", label: "Pluviómetro", help: "Se lee directo en mm." },
  { id: "CAN", label: "Lata o recipiente de paredes rectas", help: "Medí con una regla la altura del agua desde el fondo: 1 mm de agua = 1 mm de lluvia." },
  { id: "CONTAINER", label: "Balde, botella u otro recipiente", help: "Volcá el agua en una jarra medidora: con el volumen y el ancho de la boca la app calcula los mm." },
  { id: "NONE", label: "No tengo con qué medir", help: "Igual podés avisar si llovió o no: sirve para saber dónde llovió (no suma mm)." },
];
export const instrumentLabel = (i?: string) => INSTRUMENTS.find((x) => x.id === i)?.label ?? "Pluviómetro";
export const INTENSITY: { id: Qualifier; label: string }[] = [
  { id: "LIGHT", label: "Poco" }, { id: "MODERATE", label: "Moderado" }, { id: "HEAVY", label: "Mucho" },
];

/** Recipiente no cilíndrico: mm = volumen (ml = cm³) / área de la boca (cm²) × 10. */
export function containerMM(volumeMl: number, diameterCm: number): number | null {
  if (!(volumeMl >= 0) || !(diameterCm > 0)) return null;
  const area = Math.PI * (diameterCm / 2) ** 2;
  return Math.round((volumeMl / area) * 10 * 10) / 10;
}

type DayLike = { status: string; rainfall_mm: string | null; qualifier?: string | null };

/** Valor corto para tablas y marcadores. */
export function dayText(d: DayLike): string {
  if (d.status === "MISSING") return "—";
  if (d.status === "REPORTED_RAIN") return "llovió";
  if (d.status === "REPORTED_DRY") return "no llovió";
  if (d.qualifier === "TRACE") return "inap.";
  if (d.qualifier === "OVERFLOW") return "≥ " + fmtMM(d.rainfall_mm);
  return fmtMM(d.rainfall_mm);
}

const STATUS: Record<string, string> = {
  RECORDED_RAIN: "Lluvia", RECORDED_ZERO: "0 mm registrados", MISSING: "Sin medición",
  PENDING_REVIEW: "En revisión", REJECTED: "Invalidado", REPORTED_RAIN: "Llovió (sin medir)", REPORTED_DRY: "No llovió (sin medir)",
};
const QUAL: Record<string, string> = {
  TRACE: "menos de 1 mm, no se pudo medir", OVERFLOW: "rebalsó: al menos ese valor",
  LIGHT: "poco", MODERATE: "moderado", HEAVY: "mucho",
};
export function dayLabel(d: DayLike): string {
  const s = STATUS[d.status] ?? d.status;
  return d.qualifier ? `${s} · ${QUAL[d.qualifier] ?? d.qualifier}` : s;
}
