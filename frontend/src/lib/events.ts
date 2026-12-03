import { EventIntensity, EventKind } from "./api";

// Granizo, helada y viento fuerte (D54): textos y criterio de intensidad en lenguaje de campo.
export const EVENT_KINDS: { id: EventKind; icon: string; label: string; levels: Record<EventIntensity, string> }[] = [
  { id: "HAIL", icon: "🧊", label: "Granizo", levels: {
    LEVE: "Piedra chica, sin daño a la vista", MODERADO: "Daño en hojas o espigas", FUERTE: "Daño grave en el cultivo" } },
  { id: "FROST", icon: "❄️", label: "Helada", levels: {
    LEVE: "Escarcha, sin daño", MODERADO: "Hojas quemadas", FUERTE: "Plantas muertas o muy dañadas" } },
  { id: "WIND", icon: "💨", label: "Viento fuerte", levels: {
    LEVE: "Fuerte, sin daño", MODERADO: "Plantas volcadas en partes", FUERTE: "Vuelco generalizado o daños en instalaciones" } },
];
export const INTENSITIES: { id: EventIntensity; label: string }[] = [
  { id: "LEVE", label: "Leve" }, { id: "MODERADO", label: "Moderado" }, { id: "FUERTE", label: "Fuerte" },
];
export const kindOf = (k: EventKind) => EVENT_KINDS.find((x) => x.id === k)!;
export const intensityLabel = (i: EventIntensity) => INTENSITIES.find((x) => x.id === i)!.label.toLowerCase();
