"""Genera docs/REM.md (tabla de referencia de la REM San Luis) desde el catálogo versionado.

Uso: python scripts/tabla_rem.py > docs/REM.md
"""
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))
from app.domain.rem import catalog, history_42  # noqa: E402
from app.domain.territory import locate_department, read_departments  # noqa: E402

import json  # noqa: E402
RES = os.path.join(os.path.dirname(__file__), "..", "backend", "app", "data", "rem_series_resumen.json")
res = json.load(open(RES, encoding="utf-8")) if os.path.exists(RES) else {"stations": {}}
R = res["stations"]
fmt = lambda d: f"{d[8:10]}/{d[5:7]}/{d[:4]}" if d else "—"
names = {d["id"]: d["name"] for d in read_departments()}
c = catalog(); m = c["metadata"]; st = c["stations"]
rows = [(s, names[locate_department(s["lat"], s["lon"])]) for s in st]
h = history_42(); with_data = [x for _, x in h if x is not None]
ids = {s["id"] for s in st}; gaps = [i for i in range(1, max(ids) + 1) if i not in ids]
L = ["# Red de Estaciones Meteorológicas (REM) de San Luis — tabla de referencia\n",
     f"> {m['attribution']}\n",
     "| Campo | Valor |", "|---|---|",
     f"| Operador | {m['operator']} |",
     f"| Catálogo | {len(st)} estaciones · fuente oficial {m['source_url']} · descarga {m['catalog_date']} |",
     f"| Copia de | `{m['copied_from']}` (mismo autor) |",
     f"| Verificación | {m.get('verified', 'pendiente')} |",
     f"| Series | {res.get('note', 'sin relevar')} |",
     "| Permiso | Uso y redistribución autorizados por la ULP, informado por Hernán Firmapaz el 30/11/2026 "
     "(D-006 de Complemento a RotaTerra). Constancia en poder de Hernán, fuera del repositorio |",
     "| Términos publicados en el sitio | Ninguno (consulta del 22/11/2026) |",
     "| Datos diarios | `https://clima.sanluis.gob.ar/ObtenerCsv.aspx?tipo=Mensual&estacion=ID&fechaDesde=AAAAMMDD&fechahasta=AAAAMMDD`: "
     "filas diarias, Windows-1252, separador `;`, fecha **DD/MM/AAAA**, vacío = sin dato. **El día en curso viene parcial** |",
     f"| Serie histórica cargada | Solo estación 42 Villa Mercedes: {h[0][0]:%d/%m/%Y} → {h[-1][0]:%d/%m/%Y}, {len(h)} días en el archivo, "
     f"{len(h) - len(with_data)} sin dato (descarga 22/11/2026) |",
     "| Resto de las estaciones | Se completan con la importación diaria (últimos 10 días) a partir de la publicación |",
     "| Departamento | Asignado por el punto exacto contra los límites IGN (D27) |", "",
     "## Estaciones por departamento\n", "| Departamento | Estaciones |", "|---|---:|"]
L += [f"| {d} | {k} |" for d, k in Counter(d for _, d in rows).most_common()]
L += [f"| **Total** | **{len(st)}** |\n", "## Catálogo\n",
      "| N.º | Estación | Departamento | Latitud | Longitud | Serie desde | Días con dato | Faltantes | Años completos | Media anual (mm) | Máx. diaria (mm · fecha) |",
      "|---:|---|---|---:|---:|---|---:|---:|---:|---:|---|"]
for s, d in sorted(rows, key=lambda r: r[0]["id"]):
    r = R.get(str(s["id"]), {})
    mxv = r["max"][1] if r.get("max") else -1
    mx = "—" if mxv < 0 else f"{mxv:.1f} · {fmt(r['max'][0])}" + (" ⛔ imposible" if mxv > 400 else " ⚠️ revisar" if mxv >= 200 else "")
    if mxv > 400:
        r = {**r, "mean_full": "— (incluye valores imposibles)"}
    L.append(f"| {s['id']} | {s['name']} | {d} | {s['lat']:.5f} | {s['lon']:.5f} | {fmt(r.get('first'))} | {r.get('n', '—')} | "
             f"{r.get('missing_since_first', '—')} | {r.get('full_years', '—')} | {r.get('mean_full') or '—'} | {mx} |")
L += ["", "Años completos = años calendario cerrados (hasta 2025) con ≥ 350 días con dato; la media anual usa solo esos años.",
      "Faltantes = días sin valor entre el primer dato y el 01/12/2026.",
      "⛔ = valor imposible (> 400 mm/día): la importación lo descarta. ⚠️ = ≥ 200 mm/día: posible, pero hay que contrastarlo con estaciones vecinas "
      "(ej.: 22/03/2023 Merlo 264,2 y Merlo Alto 267,2 mm el mismo día → evento real)."]
L += ["", "## Qué falta verificar\n", "| Dato | Estado | Cómo obtenerlo |", "|---|---|---|",
      "| Altitud de cada estación | No publicada en InfoEstaciones, Index ni Estacion.aspx | Pedido a la ULP |",
      "| Pluviómetro de balde vs. pluviógrafo (intensidad) | Sin verificar (pregunta abierta n.º 2 del Complemento) | Pedido a la ULP |",
      f"| Numeración salteada | Sin N.º {', '.join(map(str, [g for g in gaps if g < 61]))} en la REM. Los N.º 61–69, 77, 78 y 90–98 son de "
      "**San Luis Agua**; 81–84 son puntos de pronóstico. \"Parapente Merlo\" (92) figura en la portada pero no en el listado de estaciones | "
      "Confirmar bajas con la ULP |",
      "| Alcance desde Render | Sin probar. Desde una PC en San Luis responde (02/12/2026, 0,1–0,7 s por consulta corta) | "
      "Primera importación después de publicar; si falla, carga manual desde Admin |",
      "| Hora de corte del día de lluvia (00–24 h o 9–9 h) | Cada fila del portal dice \"00:00:00\": sugiere día calendario, sin confirmar | "
      "Pedido a la ULP. Importa al comparar con los productores, que leen a la mañana |",
      "", "## Otras redes del mismo portal (no integradas)\n",
      "| Red | Estaciones | Qué mide | Estado |", "|---|---:|---|---|",
      "| San Luis Agua (`SLA`) | 41 | Lluvia (diques, embalses, parajes); sin temperatura en la mayoría | Mismo CSV. "
      "**El permiso D-006 cubre la REM, no San Luis Agua**: pedir autorización antes de integrarla. Varias sin datos recientes (p. ej. Mesilla del Cura desde 10/2022) |",
      "| Pronóstico (`PRONO`) | 4 | Puntos de pronóstico (La Candelaria, La Carolina, Luján, Quines) | No son estaciones de medición |",
      "", "Regenerar: `python scripts/tabla_rem.py > docs/REM.md`."]
print("\n".join(L))
