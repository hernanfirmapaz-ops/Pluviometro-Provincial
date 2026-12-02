import { openDB, tx } from "./idb";

// Cola offline de mediciones (SDD §13).
// - Cada lectura lleva client_operation_id: reenviarla nunca la duplica (la API es idempotente).
// - "Pendiente de sincronización" hasta que el servidor confirma; nunca se muestra como sincronizada antes.
// - Conflictos (ya hay dato ese día) y valores extremos quedan visibles para que la persona decida.

export type PendingStatus = "PENDING" | "CONFLICT" | "NEEDS_CONFIRM" | "ERROR";

export type Pending = {
  client_operation_id: string;
  user_id: string;
  gauge_id: string;
  gauge_name: string;
  observation_date: string;
  rainfall_mm: string;
  /** Reportes sin medición: REPORTED_RAIN / REPORTED_DRY (rainfall_mm = "0"). */
  measurement_status?: string;
  /** TRACE (llovió <1 mm) | OVERFLOW (rebalsó) | LIGHT/MODERATE/HEAVY (intensidad de un reporte). */
  reading_qualifier?: string | null;
  comment: string | null;
  confirm_extreme: boolean;
  created_at: string;
  status: PendingStatus;
  attempts: number;
  next_try_at: number;
  message?: string;
  existing?: { id: string; rainfall_mm: string };
};

export type SendResult =
  | { kind: "ok"; obs: { id: string; rainfall_mm: string; observation_date: string } }
  | { kind: "network" }
  | { kind: "auth" }
  | { kind: "conflict"; message: string; existing: { id: string; rainfall_mm: string } }
  | { kind: "extreme"; message: string }
  | { kind: "invalid"; message: string };

export type Sender = (p: Pending) => Promise<SendResult>;

export interface Store {
  all(): Promise<Pending[]>;
  put(p: Pending): Promise<void>;
  del(id: string): Promise<void>;
  /** Modifica una pendiente solo si todavía existe (atómico). Evita "revivir" una lectura que otro
   *  proceso (la pantalla o el service worker) ya envió y borró. */
  update(id: string, patch: Partial<Pending>): Promise<boolean>;
}

export function memoryStore(): Store {
  const m = new Map<string, Pending>();
  return {
    all: async () => [...m.values()].map((p) => ({ ...p })),
    put: async (p) => { m.set(p.client_operation_id, { ...p }); },
    del: async (id) => { m.delete(id); },
    update: async (id, patch) => { const p = m.get(id); if (!p) return false; m.set(id, { ...p, ...patch }); return true; },
  };
}

export function idbStore(): Store {
  return {
    all: () => tx<Pending[]>("pending", "readonly", (s) => s.getAll() as IDBRequest<Pending[]>),
    put: async (p) => { await tx("pending", "readwrite", (s) => s.put(p)); },
    del: async (id) => { await tx("pending", "readwrite", (s) => s.delete(id)); },
    update: async (id, patch) => {
      const d = await openDB();
      return new Promise<boolean>((res, rej) => {
        const t = d.transaction("pending", "readwrite"); const st = t.objectStore("pending"); let ok = false;
        const g = st.get(id);
        g.onsuccess = () => { if (g.result) { st.put({ ...g.result, ...patch }); ok = true; } };
        t.oncomplete = () => res(ok); t.onerror = () => rej(t.error);
      });
    },
  };
}

export const BACKOFF_BASE_MS = 5_000;
export const BACKOFF_MAX_MS = 15 * 60_000;
export const backoff = (attempts: number) => Math.min(BACKOFF_BASE_MS * 2 ** (attempts - 1), BACKOFF_MAX_MS);

export type NewReading = Omit<Pending, "status" | "attempts" | "next_try_at" | "created_at" | "confirm_extreme"> &
  { confirm_extreme?: boolean };

export type SubmitResult =
  | { result: "synced"; obs: { id: string; rainfall_mm: string; observation_date: string } }
  | { result: "queued" }
  | { result: "conflict"; message: string; existing: { id: string; rainfall_mm: string } }
  | { result: "extreme"; message: string }
  | { result: "invalid"; message: string };

export class Queue {
  private listeners = new Set<() => void>();
  private syncing: Promise<number> | null = null;

  constructor(private store: Store, private send: Sender, private now: () => number = Date.now) {}

  /** Se llama cuando queda algo pendiente (p. ej. para pedir envío en segundo plano). */
  onQueued: () => void = () => {};

  subscribe(fn: () => void) { this.listeners.add(fn); return () => { this.listeners.delete(fn); }; }
  /** Notifica a la pantalla; también lo usa el aviso del service worker. */
  emit() { this.listeners.forEach((f) => f()); }

  async list(user_id: string) {
    return (await this.store.all()).filter((p) => p.user_id === user_id)
      .sort((a, b) => a.created_at.localeCompare(b.created_at));
  }

  /** Intenta enviar ya; si no hay red, guarda en el celular. Conflictos se devuelven a la persona, no se encolan. */
  async submit(r: NewReading): Promise<SubmitResult> {
    const p: Pending = { ...r, confirm_extreme: !!r.confirm_extreme, created_at: new Date(this.now()).toISOString(),
      status: "PENDING", attempts: 0, next_try_at: 0 };
    const res = await this.send(p);
    switch (res.kind) {
      case "ok": return { result: "synced", obs: res.obs };
      case "network":
      case "auth":
        await this.store.put({ ...p, attempts: 1, next_try_at: this.now() + backoff(1) });
        this.emit(); this.onQueued();
        return { result: "queued" };
      case "conflict": return { result: "conflict", message: res.message, existing: res.existing };
      case "extreme": return { result: "extreme", message: res.message };
      case "invalid": return { result: "invalid", message: res.message };
    }
  }

  /** Envía las pendientes listas. force=true ignora la espera (p. ej. al volver la red). Devuelve cuántas se sincronizaron. */
  sync(user_id: string, force = false): Promise<number> {
    if (this.syncing) return this.syncing;
    this.syncing = this.doSync(user_id, force).finally(() => { this.syncing = null; });
    return this.syncing;
  }

  /** Devuelve cuántas se enviaron y si quedaron pendientes por falta de red/sesión. */
  async syncDetailed(user_id: string, force = false) {
    const done = await this.sync(user_id, force);
    const left = (await this.list(user_id)).filter((p) => p.status === "PENDING").length;
    return { done, left };
  }

  private async doSync(user_id: string, force: boolean) {
    let done = 0;
    for (const p of await this.list(user_id)) {
      if (p.status !== "PENDING" || (!force && p.next_try_at > this.now())) continue;
      const res = await this.send(p);
      if (res.kind === "ok") { await this.store.del(p.client_operation_id); done++; continue; }
      if (res.kind === "network" || res.kind === "auth") {
        const attempts = p.attempts + 1;
        await this.store.update(p.client_operation_id, { attempts, next_try_at: this.now() + backoff(attempts),
          message: res.kind === "auth" ? "Iniciá sesión para sincronizar." : undefined });
        break; // sin red o sin sesión: no tiene sentido probar las demás ahora
      }
      const id = p.client_operation_id;
      if (res.kind === "conflict") await this.store.update(id, { status: "CONFLICT", message: res.message, existing: res.existing });
      else if (res.kind === "extreme") await this.store.update(id, { status: "NEEDS_CONFIRM", message: res.message });
      else await this.store.update(id, { status: "ERROR", message: res.message });
    }
    this.emit();
    return done;
  }

  async confirmExtreme(user_id: string, id: string) {
    const p = (await this.list(user_id)).find((x) => x.client_operation_id === id);
    if (!p) return;
    await this.store.update(id, { confirm_extreme: true, status: "PENDING", next_try_at: 0, message: undefined });
    return this.sync(user_id, true);
  }

  async discard(id: string) { await this.store.del(id); this.emit(); }
}
