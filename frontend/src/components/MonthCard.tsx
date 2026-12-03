import { useState } from "react";
import { api, Day, fmtMM, Gauge, isNetworkError, todayAR } from "../lib/api";
import { monthEnd, monthLabel } from "../lib/period";

const W = 1080, H = 1350;

/** Dibuja la imagen del resumen del mes (D58). Exportada para pruebas. */
export function drawMonth(cv: HTMLCanvasElement, o: { title: string; place: string; days: Day[]; normal: number | null; site: string }) {
  cv.width = W; cv.height = H;
  const c = cv.getContext("2d")!;
  const g = c.createLinearGradient(0, 0, W, H); g.addColorStop(0, "#0b3d75"); g.addColorStop(0.6, "#1258a8"); g.addColorStop(1, "#2f7d4f");
  c.fillStyle = g; c.fillRect(0, 0, W, H);
  const measured = o.days.filter((d) => d.rainfall_mm !== null && (d.status === "RECORDED_RAIN" || d.status === "RECORDED_ZERO"));
  const total = measured.reduce((s, d) => s + Number(d.rainfall_mm), 0);
  const rainy = measured.filter((d) => Number(d.rainfall_mm) > 0).length;
  const max = measured.reduce((m, d) => Math.max(m, Number(d.rainfall_mm)), 0);
  c.fillStyle = "#fff"; c.textBaseline = "top";
  c.font = "700 46px system-ui, sans-serif"; c.globalAlpha = 0.85; c.fillText("💧 Lluvia del mes", 80, 80); c.globalAlpha = 1;
  c.font = "800 84px system-ui, sans-serif"; c.fillText(o.title, 80, 140);
  c.font = "500 42px system-ui, sans-serif"; c.globalAlpha = 0.9; fit(c, o.place, 80, 248, W - 160); c.globalAlpha = 1;
  c.font = "800 220px system-ui, sans-serif"; const t = fmtMM(String(Math.round(total * 10) / 10)); c.fillText(t, 70, 330);
  const tw = c.measureText(t).width; c.font = "700 80px system-ui, sans-serif"; c.fillText("mm", 90 + tw, 455);
  let y = 590;
  const coverage = o.days.length ? measured.length / o.days.length : 0;
  if (o.normal && o.normal > 0 && coverage >= 0.8) {          // mismo criterio que el Historial (D52)
    const pct = Math.round((total / o.normal - 1) * 100);
    c.font = "700 50px system-ui, sans-serif";
    c.fillText(`${pct > 0 ? "+" : ""}${pct} % ${Math.abs(pct) <= 10 ? "· normal" : pct < 0 ? "· más seco que lo normal" : "· más lluvioso que lo normal"}`, 80, y);
    c.font = "500 36px system-ui, sans-serif"; c.globalAlpha = 0.85; c.fillText(`Normal: ${fmtMM(String(Math.round(o.normal)))} mm (estación REM cercana)`, 80, y + 64); c.globalAlpha = 1;
    y += 140;
  }
  c.font = "600 40px system-ui, sans-serif";
  c.fillText(`${rainy} ${rainy === 1 ? "día" : "días"} con lluvia · máximo ${fmtMM(String(max))} mm`, 80, y);
  if (coverage < 1) { c.font = "500 34px system-ui, sans-serif"; c.globalAlpha = 0.85;
    c.fillText(`${measured.length} de ${o.days.length} días con lectura`, 80, y + 56); c.globalAlpha = 1; }
  // Barras diarias
  const top = 860, bottom = 1150, left = 80, right = W - 80, n = o.days.length || 1, bw = (right - left) / n;
  const scale = Math.max(max, 10);
  c.fillStyle = "#ffffff33"; c.fillRect(left, bottom, right - left, 3);
  o.days.forEach((d, i) => {
    const x = left + i * bw + bw * 0.15, w = bw * 0.7;
    if (d.rainfall_mm === null || d.status === "MISSING") { c.fillStyle = "#ffffff40"; c.fillRect(x, bottom - 6, w, 6); return; }
    const h = Math.max(4, (Number(d.rainfall_mm) / scale) * (bottom - top));
    c.fillStyle = Number(d.rainfall_mm) > 0 ? "#9fd3ff" : "#ffffff55"; c.fillRect(x, bottom - h, w, h);
  });
  c.fillStyle = "#fff"; c.font = "500 30px system-ui, sans-serif"; c.globalAlpha = 0.8;
  c.fillText("1", left, bottom + 14); const last = String(n); c.fillText(last, right - c.measureText(last).width, bottom + 14);
  c.globalAlpha = 1; c.font = "700 38px system-ui, sans-serif"; c.fillText("Pluviómetro Provincial de San Luis", 80, 1230);
  c.font = "500 32px system-ui, sans-serif"; c.globalAlpha = 0.85; c.fillText(`Cargá tu lluvia gratis: ${o.site}`, 80, 1282); c.globalAlpha = 1;
}

function fit(c: CanvasRenderingContext2D, s: string, x: number, y: number, max: number) {
  let t = s; while (c.measureText(t).width > max && t.length > 4) t = t.slice(0, -2);
  c.fillText(t === s ? s : t + "…", x, y);
}

/** Botón "Resumen del mes para WhatsApp": arma la imagen y la comparte (o la descarga si el celular no deja). */
export default function MonthCard({ gauge, month }: { gauge: Gauge; month: string }) {
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState("");
  const today = todayAR();
  const end = monthEnd(month) < today ? monthEnd(month) : today;
  async function go() {
    setBusy(true); setMsg("");
    try {
      const [days, normal] = await Promise.all([api.daily(gauge.id, month, end), api.normal(gauge.id, month, end).catch(() => null)]);
      const cv = document.createElement("canvas");
      drawMonth(cv, { title: monthLabel(month, true), place: `${gauge.establishment_name} · ${gauge.name}`, days,
        normal: normal ? Number(normal.mean_mm) : null, site: location.host });
      const blob: Blob = await new Promise((r) => cv.toBlob((b) => r(b!), "image/png"));
      const file = new File([blob], `lluvia-${month.slice(0, 7)}-${gauge.code}.png`, { type: "image/png" });
      const text = `Lluvia de ${monthLabel(month, true)} en ${gauge.establishment_name}. Cargá la tuya: ${location.origin}/`;
      if (navigator.canShare?.({ files: [file] })) {
        try { await navigator.share({ files: [file], text }); } catch { /* cancelado */ }
      } else {
        const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = file.name; a.click();
        setTimeout(() => URL.revokeObjectURL(a.href), 2000);
        setMsg("Imagen descargada: mandala por WhatsApp desde tu galería.");
      }
    } catch (e) { setMsg(isNetworkError(e) ? "Necesita conexión." : "No se pudo armar la imagen."); }
    finally { setBusy(false); }
  }
  return (
    <div className="monthcard">
      <button className="sec" onClick={go} disabled={busy}>{busy ? "Armando…" : `📤 Resumen de ${monthLabel(month, true)} para WhatsApp`}</button>
      {msg && <p className="mut" role="status">{msg}</p>}
    </div>);
}
