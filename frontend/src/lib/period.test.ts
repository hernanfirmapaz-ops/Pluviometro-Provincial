import { describe, expect, it } from "vitest";
import type { Day } from "./api";
import { cumulative, daysBetween, monthGrid, presetRange, rainClass } from "./period";

const day = (date: string, status: Day["status"], mm: string | null): Day => ({ date, status, rainfall_mm: mm });

describe("períodos", () => {
  it("presets relativos a hoy", () => {
    expect(presetRange("7d", "2026-12-01")).toEqual(["2026-11-25", "2026-12-01"]);
    expect(presetRange("mes", "2026-12-01")).toEqual(["2026-12-01", "2026-12-01"]);
    expect(presetRange("campana", "2026-12-01")).toEqual(["2026-07-01", "2026-12-01"]);   // campaña 26/27
    expect(presetRange("campana", "2027-03-15")).toEqual(["2026-07-01", "2027-03-15"]);
    expect(presetRange("campana", "2026-07-01")).toEqual(["2026-07-01", "2026-07-01"]);
    expect(presetRange("mes_ant", "2026-03-15")).toEqual(["2026-02-01", "2026-02-28"]);
    expect(presetRange("mes_ant", "2026-01-10")).toEqual(["2025-12-01", "2025-12-31"]);
    expect(presetRange("anio", "2026-12-01")).toEqual(["2026-01-01", "2026-12-01"]);
    expect(presetRange("12m", "2026-12-01")).toEqual(["2026-01-01", "2026-12-01"]);
    expect(daysBetween("2026-11-25", "2026-12-01")).toBe(7);
  });

  it("calendario empieza el lunes y completa semanas", () => {
    const g = monthGrid("2026-12-01"); // 1/12/2026 es martes
    expect(g[0]).toBeNull(); expect(g[1]).toBe("2026-12-01");
    expect(g.length % 7).toBe(0); expect(g.filter(Boolean)).toHaveLength(31);
    expect(monthGrid("2027-02-01").filter(Boolean)).toHaveLength(28);
  });

  it("acumulado no suma días sin dato ni rechazados", () => {
    const c = cumulative([day("a", "RECORDED_RAIN", "10"), day("b", "MISSING", null), day("c", "RECORDED_ZERO", "0"),
      day("d", "REJECTED", "50"), day("e", "RECORDED_RAIN", "2.5")]);
    expect(c.map((x) => x.acc)).toEqual([10, 10, 10, 10, 12.5]);
    expect(c.map((x) => x.daily)).toEqual([10, null, 0, null, 2.5]);
    expect(c[1].missing).toBe(true);
  });

  it("color: sin dato ≠ cero", () => {
    expect(rainClass(day("a", "MISSING", null))).toBe(-1);
    expect(rainClass(day("a", "RECORDED_ZERO", "0"))).toBe(0);
    expect(rainClass(day("a", "RECORDED_RAIN", "0.2"))).toBe(1);
    expect(rainClass(day("a", "RECORDED_RAIN", "80"))).toBe(5);
  });
});
