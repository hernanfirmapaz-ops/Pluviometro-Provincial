import { describe, expect, it } from "vitest";
import { containerMM, dayLabel, dayText } from "./reading";

describe("medidores caseros", () => {
  it("balde: mm = volumen / área de la boca × 10", () => {
    expect(containerMM(500, 30)).toBe(7.1);
    expect(containerMM(0, 20)).toBe(0);
    expect(containerMM(100, 0)).toBeNull();
    expect(containerMM(NaN, 20)).toBeNull();
  });
  it("textos de lecturas", () => {
    expect(dayText({ status: "MISSING", rainfall_mm: null })).toBe("—");
    expect(dayText({ status: "RECORDED_RAIN", rainfall_mm: "0", qualifier: "TRACE" })).toBe("inap.");
    expect(dayText({ status: "RECORDED_RAIN", rainfall_mm: "105", qualifier: "OVERFLOW" })).toBe("≥ 105,0");
    expect(dayText({ status: "REPORTED_RAIN", rainfall_mm: null })).toBe("llovió");
    expect(dayLabel({ status: "REPORTED_RAIN", rainfall_mm: null, qualifier: "HEAVY" })).toBe("Llovió (sin medir) · mucho");
  });
});
