import { describe, expect, it } from "vitest";
import { backoff, memoryStore, Pending, Queue, SendResult } from "./queue";

// Servidor simulado con idempotencia por client_operation_id y unicidad pluviómetro+día (como la API real).
function fakeServer() {
  const byOp = new Map<string, any>();
  const byDay = new Map<string, any>();
  let online = true;
  let loseResponse = false;
  let calls = 0;
  const send = async (p: Pending): Promise<SendResult> => {
    calls++;
    if (!online) return { kind: "network" };
    if (byOp.has(p.client_operation_id)) return { kind: "ok", obs: byOp.get(p.client_operation_id) };
    if (Number(p.rainfall_mm.replace(",", ".")) > 300 && !p.confirm_extreme) return { kind: "extreme", message: "alto" };
    const k = p.gauge_id + p.observation_date;
    if (byDay.has(k)) return { kind: "conflict", message: "dup", existing: byDay.get(k) };
    const obs = { id: "o" + byDay.size, rainfall_mm: p.rainfall_mm, observation_date: p.observation_date };
    byOp.set(p.client_operation_id, obs); byDay.set(k, obs);
    if (loseResponse) { loseResponse = false; return { kind: "network" }; } // llegó al servidor pero se cortó la respuesta
    return { kind: "ok", obs };
  };
  return { send, rows: () => byDay.size, setOnline: (v: boolean) => { online = v; },
    loseNext: () => { loseResponse = true; }, calls: () => calls };
}

const reading = (n: number, extra: Partial<Pending> = {}) => ({
  client_operation_id: "op-" + n, user_id: "u1", gauge_id: "g1", gauge_name: "Casco",
  observation_date: `2026-12-0${n}`, rainfall_mm: "12.4", comment: null, ...extra,
});

describe("cola offline", () => {
  it("con red sincroniza de inmediato y no guarda nada", async () => {
    const s = fakeServer(); const st = memoryStore(); const q = new Queue(st, s.send);
    expect((await q.submit(reading(1))).result).toBe("synced");
    expect(await st.all()).toHaveLength(0);
  });

  it("sin red queda pendiente y se sincroniza al volver, sin duplicar", async () => {
    const s = fakeServer(); const q = new Queue(memoryStore(), s.send);
    s.setOnline(false);
    expect((await q.submit(reading(1))).result).toBe("queued");
    expect((await q.submit(reading(2))).result).toBe("queued");
    expect((await q.list("u1")).map((p) => p.status)).toEqual(["PENDING", "PENDING"]);
    s.setOnline(true);
    expect(await q.sync("u1", true)).toBe(2);
    expect(await q.sync("u1", true)).toBe(0);
    expect(s.rows()).toBe(2);
    expect(await q.list("u1")).toHaveLength(0);
  });

  it("si se pierde la respuesta, el reintento no duplica (idempotencia)", async () => {
    const s = fakeServer(); const q = new Queue(memoryStore(), s.send);
    s.loseNext();
    expect((await q.submit(reading(1))).result).toBe("queued");
    expect(await q.sync("u1", true)).toBe(1);
    expect(s.rows()).toBe(1);
  });

  it("respeta la espera exponencial salvo que se fuerce", async () => {
    let t = 1_000_000; const s = fakeServer(); const q = new Queue(memoryStore(), s.send, () => t);
    s.setOnline(false); await q.submit(reading(1)); s.setOnline(true);
    expect(await q.sync("u1")).toBe(0);            // todavía no le toca
    t += backoff(1); expect(await q.sync("u1")).toBe(1);
    expect([backoff(1), backoff(2), backoff(3), backoff(20)]).toEqual([5000, 10000, 20000, 900000]);
  });

  it("un conflicto al sincronizar queda visible, no se descarta en silencio", async () => {
    const s = fakeServer(); const q = new Queue(memoryStore(), s.send);
    await q.submit(reading(1, { client_operation_id: "online" }));
    s.setOnline(false); await q.submit(reading(1, { client_operation_id: "offline", rainfall_mm: "20" })); s.setOnline(true);
    await q.sync("u1", true);
    const [p] = await q.list("u1");
    expect(p.status).toBe("CONFLICT");
    expect(p.existing?.rainfall_mm).toBe("12.4");
    expect(s.rows()).toBe(1);
  });

  it("valor extremo pendiente pide confirmación y luego se envía", async () => {
    const s = fakeServer(); const q = new Queue(memoryStore(), s.send);
    s.setOnline(false); await q.submit(reading(1, { rainfall_mm: "350" })); s.setOnline(true);
    await q.sync("u1", true);
    expect((await q.list("u1"))[0].status).toBe("NEEDS_CONFIRM");
    await q.confirmExtreme("u1", "op-1");
    expect(await q.list("u1")).toHaveLength(0);
    expect(s.rows()).toBe(1);
  });

  it("cada usuario ve y sincroniza solo sus pendientes", async () => {
    const s = fakeServer(); const q = new Queue(memoryStore(), s.send);
    s.setOnline(false);
    await q.submit(reading(1)); await q.submit(reading(2, { user_id: "u2" }));
    s.setOnline(true);
    expect(await q.sync("u1", true)).toBe(1);
    expect(await q.list("u1")).toHaveLength(0);
    expect(await q.list("u2")).toHaveLength(1);
  });

  it("sin red corta el lote en el primer fallo (no martilla el servidor)", async () => {
    const s = fakeServer(); const q = new Queue(memoryStore(), s.send);
    s.setOnline(false); for (const n of [1, 2, 3]) await q.submit(reading(n));
    const before = s.calls(); await q.sync("u1", true);
    expect(s.calls() - before).toBe(1);
  });

  it("pantalla y service worker sincronizando a la vez no reviven ni duplican lecturas", async () => {
    const s = fakeServer(); const st = memoryStore();
    const pantalla = new Queue(st, s.send), sw = new Queue(st, s.send);
    s.setOnline(false); for (const n of [1, 2, 3]) await pantalla.submit(reading(n)); s.setOnline(true);
    // El service worker arranca con la lista vieja: simulamos que el envío de la pantalla ocurre en el medio.
    const lenta: typeof s.send = async (p) => { await pantalla.sync("u1", true); return { kind: "network" }; };
    await new Queue(st, lenta).sync("u1", true);
    expect(await st.all()).toHaveLength(0);   // no reaparece como "pendiente" algo ya enviado
    await sw.sync("u1", true);
    expect(await st.all()).toHaveLength(0);
    expect(s.rows()).toBe(3);
  });
});
