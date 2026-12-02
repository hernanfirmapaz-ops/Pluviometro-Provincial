// Base IndexedDB compartida entre la página y el service worker.
// v1: "pending" (cola de lecturas). v2: + "auth" (sesión para enviar en segundo plano).
export const DB_NAME = "pluviometro";
export const DB_VERSION = 2;

let dbp: Promise<IDBDatabase> | null = null;
export function openDB(): Promise<IDBDatabase> {
  return (dbp ??= new Promise((res, rej) => {
    const r = indexedDB.open(DB_NAME, DB_VERSION);
    r.onupgradeneeded = () => {
      const db = r.result;
      if (!db.objectStoreNames.contains("pending")) db.createObjectStore("pending", { keyPath: "client_operation_id" });
      if (!db.objectStoreNames.contains("auth")) db.createObjectStore("auth");
    };
    r.onsuccess = () => res(r.result);
    r.onerror = () => rej(r.error);
  }));
}

export async function tx<T>(store: string, mode: IDBTransactionMode, fn: (s: IDBObjectStore) => IDBRequest<T>): Promise<T> {
  const d = await openDB();
  return new Promise<T>((res, rej) => {
    const t = d.transaction(store, mode);
    const rq = fn(t.objectStore(store));
    t.oncomplete = () => res(rq.result);
    t.onerror = () => rej(t.error);
  });
}

/** Sesión que usa el service worker para enviar pendientes con la app cerrada. Nunca incluye la contraseña. */
export type SyncAuth = { api_base: string; access: string; refresh: string; user_id: string };
export const authStore = {
  get: () => tx<SyncAuth | undefined>("auth", "readonly", (s) => s.get("session") as IDBRequest<SyncAuth | undefined>),
  set: async (a: SyncAuth) => { await tx("auth", "readwrite", (s) => s.put(a, "session")); },
  clear: async () => { await tx("auth", "readwrite", (s) => s.delete("session")); },
};

/** Aviso entre service worker y página cuando cambia la cola. */
export const QUEUE_CHANNEL = "pl-queue";
export const SYNC_TAG = "pl-sync";
