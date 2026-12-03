import { Gauge } from "./api";

// Vista por cliente (D55): un agrónomo anota de qué productor es cada establecimiento y la app agrupa.
export const NO_CLIENT = "Sin cliente asignado";

/** Grupos {cliente, puntos} ordenados alfabéticamente; "sin cliente" al final. */
export function byClient(list: Gauge[]): { client: string; gauges: Gauge[] }[] {
  const m = new Map<string, Gauge[]>();
  for (const g of list) {
    const k = g.client_name?.trim() || NO_CLIENT;
    m.set(k, [...(m.get(k) ?? []), g]);
  }
  return [...m.entries()].sort(([a], [b]) => (a === NO_CLIENT ? 1 : b === NO_CLIENT ? -1 : a.localeCompare(b, "es")))
    .map(([client, gauges]) => ({ client, gauges }));
}

export const hasClients = (list: Gauge[]) => list.some((g) => g.client_name?.trim());
