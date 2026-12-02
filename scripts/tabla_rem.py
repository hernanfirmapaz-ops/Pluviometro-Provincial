"""Genera docs/REM.md (tabla de referencia de la REM San Luis) desde los datos versionados del backend.

Uso: python scripts/tabla_rem.py > docs/REM.md
"""
import json
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))
from app.domain.rem import catalog, coverage_42, series_summary  # noqa: E402
from app.domain.territory import locate_department, read_departments  # noqa: E402

DATA = os.path.join(os.path.dirname(__file__), "..", "backend", "app", "data")
res = json.load(open(os.path.join(DATA, "rem_series_resumen.json"), encoding="utf-8"))
R = series_summary()
fmt = lambda d: f"{d[8:10]}/{d[5:7]}/{d[:4]}" if d else "—"
num = lambda x: f"{x:,.1f}".replace(",", "X").replace(".", ",").replace("X", ".")
names = {d["id"]: d["name"] for d in read_departments()}
c = catalog(); m = c["metadata"]; st = c["stations"]
rows = [(s, names[locate_department(s["lat"], s["lon"])]) for s in st]
byid = {str(s["id"]): s for s in st}
cov = coverage_42()
ext = [(sid, e) for sid, r in R.items() for e in r["extremes"]]
cls = Counter(e["class"].split(" ")[0] for _, e in ext)

L = [
    "# Red de Estaciones Meteorológicas (REM) de San Luis — tabla de referencia", "",
    f"> {m['attribution']}", "",
    "Relevamiento del 02/12/2026 sobre el portal oficial (clima.sanluis.gob.ar), desde un navegador en San Luis, más "
    "fuentes públicas. Lo que no se pudo verificar dice \"sin verificar\".", "",
    "## 1. Ficha de la red", "",
    "| Campo | Valor |", "|---|---|",
    f"| Operador | {m['operator']} |",
    "| Origen | Creada en 2006 por la Provincia a través de la ULP; en 2011 la auditó el SMN y en 2012 se reubicaron ~10 "
    "estaciones y se pasó de 45 a 60 (fuentes 2 y 3). En 2014 se compraron data loggers y sensores de reposición para la red, "
    "entonces de 55 estaciones (licitación 61/2013, fuente 4) |",
    "| Estaciones REM hoy | **59** con datos al 01/12/2026 (catálogo verificado contra InfoEstaciones.aspx: N.º, nombre y "
    "coordenadas coinciden; < 1 m de diferencia por redondeo en 47 y 88) |",
    "| Tipo | Automáticas: lluvia, temperatura, humedad y viento en todas; radiación, presión o suelo en algunas. Registro "
    "horario de lluvia acumulada (resolución 0,1 mm). Marca y modelo del pluviómetro: **sin verificar** |",
    "| Altura | Publicada en cada ficha (Estacion.aspx): 58 de 59. AgroZAL publica \"0 m\": sin dato |",
    "| Día de lluvia | **Día calendario 00–24 h** (verificado: la suma horaria del 30/11/2026 en Villa Mercedes da los 22,9 mm "
    "del dato diario). El portal también da ventanas a elección, p. ej. 9 a 9 h (22,8 mm ese día) |",
    "| Permiso | Uso y redistribución autorizados por la ULP, informado por Hernán Firmapaz el 30/11/2026 (D-006 del "
    "Complemento a RotaTerra). Constancia en poder de Hernán. El sitio no publica términos de uso |",
    "| Política de datos | Abierta; citada como ejemplo en una tesis de la UNC (fuente 5) |", "",
    "## 2. Cómo se obtienen los datos", "",
    "| Consulta (`clima.sanluis.gob.ar/ObtenerCsv.aspx?…`) | Devuelve | Uso en la app |", "|---|---|---|",
    "| `tipo=InformeTemp&fechaDesde=AAAAMMDDhh&fechahasta=AAAAMMDDhh` | **Toda la red** en un pedido: lluvia, **horas "
    "registradas**, máx. y mín. de la ventana | **Fuente principal** de la importación diaria (00→23 h). ~0,1 s |",
    "| `tipo=Mensual&estacion=ID&fechaDesde=…&fechahasta=…` | Una estación, una fila por día (fecha DD/MM/AAAA) | Carga "
    "manual (plan B), con la regla del cero falso |",
    "| `tipo=pphora&estacion=ID&fechaDesde=AAAAMMDD&fechahasta=…` | Lluvia **acumulada** hora a hora desde el inicio de la "
    "ventana | Revisión de extremos (intensidad) |",
    "| `InfoEstaciones.aspx` | Las 104 estaciones del portal (REM, San Luis Agua, pronóstico) con coordenadas | Catálogo |",
    "| `Estacion.aspx?Estacion=ID` | Ficha: altura, condiciones actuales, 30 días, total del año | Altura |", "",
    "Formato: Windows-1252, separador `;`, decimal con punto. **El día en curso viene parcial.**", "",
    "## 3. Calidad de los datos — hallazgos", "",
    "| # | Hallazgo | Magnitud | Qué hace la app |", "|---|---|---|---|",
    "| 1 | **Ceros falsos** en el CSV diario: días sin ninguna hora registrada (o anteriores a la instalación) salen como "
    "`0.00` con las temperaturas vacías | Villa Mercedes: 32 días entre 2008 y 2016. Estaciones instaladas en 2011–2016: "
    "años enteros de \"0.00\" antes de existir (p. ej. El Trapiche, 210 días en 2008) | Se toman como sin dato. La copia "
    "histórica de la 42 se corrigió (6.923 días con dato) |",
    "| 2 | **Días parciales**: la estación registró menos de 20 h y el total puede quedar corto | Entre 14 (La Florida - Dique) "
    "y 514 (Martín de Loyola) días por estación; Villa Mercedes 111 | Se guardan con las horas y la marca PARCIAL (\"*\" en "
    "la tabla) |",
    f"| 3 | **Valor imposible** | 1: Bajada Nueva 98.302,5 mm el 19/05/2014 (7 h registradas) | Se descarta (> 400 mm/día) |",
    f"| 4 | **Extremos sin respaldo**: días ≥100 mm con todas las vecinas (≤60 km) muy por debajo | {cls['aislado']} de "
    f"{len(ext)} días ≥100 mm. Batavia (8, casi todos en nov-2015) y Justo Daract (6) concentran la mitad | Se guardan con "
    "la marca AISLADO (⚠) y no entran en la media anual |",
    "| 5 | Patrones de falla en el registro horario | Mismo incremento repetido varias horas (San Miguel 10/12/2009: 50,8 mm "
    "5 h seguidas; Villa Larca 03/01/2011: 51 mm 5 h; Zanjitas 27/09/2010: 118 mm 3 veces) y saltos de 197–234 mm en una "
    "sola hora con vecinas casi secas (La Esquina 14/04/2010, Baldecito 27/12/2009, Justo Daract 05/02/2009) | Explica los AISLADO |",
    f"| 6 | Extremos **confirmados** por vecinas y noticias | {cls['respaldado']} días. Merlo 264,2 y Merlo Alto 267,2 mm "
    "(22/03/2023; la prensa citó 241,7 y 245,3 mm de la REM en 24 h y el SMN 276,6 mm en 48 h; fuentes 6 y 7). Nueva Galia 177,1 "
    "mm (29/03/2017; 380 mm en 48 h según San Luis Solidario, fuente 8). Villa de Praga 192,9 mm (04/03/2025; Tilisarao y "
    "Paso Grande > 120 mm, fuente 9) | Se guardan sin marca |",
    "| 7 | Cobertura muy baja | Filo-Merlo (2.110 m) registró 1 hora el 30/11/2026 | Sale como PARCIAL |",
    "| 8 | Dos totales del año imposibles en San Luis Agua (15.403 mm y 2.383 mm a la fecha) | Red no integrada | — |", "",
    "## 4. Estaciones por departamento", "",
    "| Departamento | Estaciones |", "|---|---:|"]
L += [f"| {d} | {k} |" for d, k in Counter(d for _, d in rows).most_common()]
L += [f"| **Total** | **{len(st)}** |", "",
      "## 5. Catálogo", "",
      "| N.º | Estación | Departamento | Lat. | Lon. | Altura (m) | Datos desde | Días con registro | Días parciales | Años completos | "
      "Media anual (mm) | Días ≥100 mm (respaldados / sin respaldo) |",
      "|---:|---|---|---:|---:|---:|---|---:|---:|---:|---:|---|"]
for s, d in sorted(rows, key=lambda r: r[0]["id"]):
    r = R.get(str(s["id"]), {})
    e = r.get("extremes", [])
    ok = sum(1 for x in e if x["class"].startswith("respaldado") or x["class"] == "sin vecinos")
    bad = sum(1 for x in e if x["class"] in ("aislado", "IMPOSIBLE"))
    L.append(f"| {s['id']} | {s['name']} | {d} | {s['lat']:.5f} | {s['lon']:.5f} | {s.get('elevation_m') or '—'} | "
             f"{fmt(r.get('series_from'))} | {r.get('valid_days', '—')} | {r.get('partial_days', '—')} | {r.get('full_years', '—')} | "
             f"{r.get('mean_clean_mm') or '—'} | {f'{ok} / {bad}' if e else '—'} |")
L += ["", "- **Datos desde** = primer día con horas registradas (inicio real). El CSV diario muestra 16/10/2007 para todas "
      "porque rellena con ceros falsos.",
      "- **Años completos** = 2008–2025 con ≥350 días de ≥20 h registradas. **Media anual** = promedio de esos años sin el "
      "valor imposible ni los días sin respaldo. Sin años completos no hay media.",
      "- Varias estaciones se reubicaron en 2012 por recomendación del SMN: la serie puede tener un salto ese año (sin verificar "
      "cuáles).", "",
      "## 6. Días ≥100 mm sin respaldo de vecinas", "",
      "| Estación | Fecha | mm | Vecina más alta (≤60 km) |", "|---|---|---:|---|"]
for sid, e in sorted(ext, key=lambda x: (byid[x[0]]["name"], x[1]["date"])):
    if e["class"] in ("aislado", "IMPOSIBLE"):
        L.append(f"| {byid[sid]['name']} | {fmt(e['date'])} | {num(e['mm'])}{' ⛔' if e['class'] == 'IMPOSIBLE' else ''} | {e['neighbor'] or '—'} |")
L += ["", "Criterio: ≥100 mm y ninguna estación a ≤60 km con día completo llega a 50 mm ni a 1/3 del valor. Puede marcar una "
      "tormenta muy local real: por eso se marca, no se borra.", "",
      "## 7. Estaciones que no están en el catálogo actual", "",
      "| N.º | Nombre | Red en el portal | Datos (informe por horas) |", "|---:|---|---|---|",
      "| 11 | El Durazno | REM1 | 16/10/2007 → 10/04/2024 |",
      "| 18 | La Florida | REM1 | 16/10/2007 → 22/01/2020 (la reemplaza 87 La Florida - Dique, desde 10/12/2019) |",
      "| 25 | Luján | REM | 16/10/2007 → 13/08/2015 |",
      "| 92 | Parapente Merlo | REM | Figura en la portada; sin datos en el listado de estaciones |",
      "| — | San Luis | — | 16/10/2007 → 01/08/2014 |",
      "| — | Pioneros Siglo XXI | — | 30/11/2007 → 18/09/2008 |",
      "| 133 | Est Nueva Version | TEST | 01/08/2017 → 10/11/2019 |",
      "| 64, 72, 73, 74 | San Martín, La Brea, Los Ruartes, Balde de Quines | TEST | Pruebas |",
      "| 67, 80, 93 | Frías, Test, Embalse Cruz de Piedra | DESACTIVADA | — |",
      "| 24, 33, 57 | — | — | No aparecen en ningún listado |", "",
      "## 8. Otras redes del mismo portal (no integradas)", "",
      "| Red | Estaciones | Qué mide | Estado |", "|---|---:|---|---|",
      "| San Luis Agua (`SLA`) | 41 en el listado + 5 `SLA1` | Lluvia en diques, embalses y parajes; sin humedad | Mismo formato. "
      "**El permiso D-006 cubre la REM, no San Luis Agua.** San Luis Agua S.E. anunció en 2016 un plan de monitoreo telemétrico "
      "con datos abiertos (fuente 10). Varias estaciones sin datos recientes; totales anuales imposibles en 2 |",
      "| Pronóstico (`PRONO`) | 4 | Puntos de pronóstico | No miden |",
      "| INTA | 0 | La leyenda del mapa la menciona, pero no hay estaciones listadas | — |", "",
      "## 9. Pendiente de la ULP", "",
      "| Pregunta | Por qué importa |", "|---|---|",
      "| Marca y modelo del pluviómetro y del data logger | Resolución, subregistro con lluvia intensa |",
      "| Qué estaciones se reubicaron en 2012 y adónde | Saltos en la serie y en la media |",
      "| ¿Hay control de calidad propio? ¿Se corrigen los ceros falsos y los extremos marcados? | Evitar duplicar trabajo |",
      "| Fecha de instalación de cada estación | Confirmar los inicios relevados |",
      "| Permiso para San Luis Agua (con San Luis Agua S.E.) | 41 pluviómetros más |", "",
      "## 10. Fuentes", "",
      "1. Portal REM: https://clima.sanluis.gob.ar (Index, InfoEstaciones, Estacion, informes y ObtenerCsv), relevado el 02/12/2026.",
      "2. ULP, \"San Luis ya cuenta con su pronóstico meteorológico propio\": http://noticias.ulp.edu.ar/tecnologia/san-luis-ya-cuenta-con-su-pronostico-meteorologico-propio-2578",
      "3. \"La REM de San Luis ampliará su infraestructura\" (2012): https://www.hd-tecnologia.com/la-rem-de-san-luis-ampliara-su-infraestructura/",
      "4. Agencia de Noticias San Luis (2014): https://agenciasanluis.com/2014/07/20/199725-el-funcionamiento-de-la-rem-sera-perfeccionado-con-nueva-tecnologia/",
      "5. Tesis FaMAF-UNC (Gulich, Lighezzolo): https://www.famaf.unc.edu.ar/documents/1328/21-Gulich-Lighezzolo.pdf",
      "6. Meteored, temporal en Merlo (03/2023): https://www.meteored.com.ar/noticias/actualidad/fuertes-temporales-con-el-regreso-de-las-lluvias-en-argentina-san-luis-merlo-cordoba-buenos-aires-alerta-tiempo-pronostico.html",
      "7. Diario de Cuyo, 23/03/2023: https://www.diariodecuyo.com.ar/noticias/asisten-a-130-familias-por-tormenta-34947.html",
      "8. Infocampo, 30/03/2017: https://www.infocampo.com.ar/?p=365569",
      "9. Cadena 3, 05/03/2025: https://www.cadena3.com/noticia/radioinforme-3/lluvias-intensas-causan-evacuaciones-y-danos-en-infraestructura-en-san-luis_408564",
      "10. Garbero y Guzmán Durán (2016), Water Practice and Technology 11:144, doi:10.2166/wpt.2016.020",
      "11. SMN, Nota Técnica 2021-98 (control de calidad de datos pluviométricos en tiempo real), como referencia de método.", "",
      f"Regenerar: `python scripts/tabla_rem.py > docs/REM.md`. Cobertura de la 42: {len(cov['sin_dato'])} días sin registros "
      f"y {len(cov['parcial'])} parciales (`backend/app/data/rem_42_cobertura.json`)."]
print("\n".join(L))
