"""Genera docs/REM.md (tabla de referencia de la REM San Luis) desde el catálogo versionado.

Uso: python scripts/tabla_rem.py > docs/REM.md
"""
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))
from app.domain.rem import catalog, history_42  # noqa: E402
from app.domain.territory import locate_department, read_departments  # noqa: E402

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
     "| Permiso | Uso y redistribución autorizados por la ULP, informado por Hernán Firmapaz el 30/11/2026 "
     "(D-006 de Complemento a RotaTerra). Constancia en poder de Hernán, fuera del repositorio |",
     "| Términos publicados en el sitio | Ninguno (consulta del 22/11/2026) |",
     "| Datos diarios | `https://clima.sanluis.gob.ar/ObtenerCsv.aspx?tipo=Mensual&estacion=ID&fechaDesde=AAAAMMDD&fechahasta=AAAAMMDD` "
     "(filas diarias, Windows-1252, fecha MM/DD/AAAA) |",
     f"| Serie histórica cargada | Solo estación 42 Villa Mercedes: {h[0][0]:%d/%m/%Y} → {h[-1][0]:%d/%m/%Y}, {len(h)} días en el archivo, "
     f"{len(h) - len(with_data)} sin dato (descarga 22/11/2026) |",
     "| Resto de las estaciones | Se completan con la importación diaria (últimos 10 días) a partir de la publicación |",
     "| Departamento | Asignado por el punto exacto contra los límites IGN (D27) |", "",
     "## Estaciones por departamento\n", "| Departamento | Estaciones |", "|---|---:|"]
L += [f"| {d} | {k} |" for d, k in Counter(d for _, d in rows).most_common()]
L += [f"| **Total** | **{len(st)}** |\n", "## Catálogo\n",
      "| N.º | Estación | Departamento | Latitud | Longitud | Altitud | Inicio de serie | Instrumento |",
      "|---:|---|---|---:|---:|---|---|---|"]
L += [f"| {s['id']} | {s['name']} | {d} | {s['lat']:.5f} | {s['lon']:.5f} | sin publicar | "
      f"{'16/10/2007 (dato cargado)' if s['id'] == 42 else 'sin publicar'} | sin verificar |"
      for s, d in sorted(rows, key=lambda r: r[0]["id"])]
L += ["", "## Qué falta verificar\n", "| Dato | Estado | Cómo obtenerlo |", "|---|---|---|",
      "| Altitud de cada estación | No publicada en InfoEstaciones, Index ni Estacion.aspx | Pedido a la ULP |",
      "| Fecha de inicio de cada serie | No publicada | Descargar la serie completa de cada estación o pedido a la ULP |",
      "| Pluviómetro de balde vs. pluviógrafo (intensidad) | Sin verificar (pregunta abierta n.º 2 del Complemento) | Pedido a la ULP |",
      "| Hora de corte del día de lluvia (00–24 h o 9–9 h) | Sin verificar | Pedido a la ULP. Importa al comparar con los productores, que leen a la mañana |",
      f"| Numeración salteada | Faltan los N.º {', '.join(map(str, [g for g in gaps if g < 61]))} y 61–{max(gaps)} | "
      "Probablemente estaciones dadas de baja; confirmar con la ULP |",
      "| Alcance desde Render | Sin probar: desde el entorno de desarrollo el sitio no responde (proxy) | "
      "Primera importación después de publicar; si falla, carga manual desde Admin |",
      "", "Regenerar: `python scripts/tabla_rem.py > docs/REM.md`."]
print("\n".join(L))
