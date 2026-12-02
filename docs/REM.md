# Red de Estaciones Meteorológicas (REM) de San Luis — tabla de referencia

> Datos: Red de Estaciones Meteorológicas (REM) de San Luis — Universidad de La Punta

| Campo | Valor |
|---|---|
| Operador | Universidad de La Punta (ULP), Gobierno de San Luis |
| Catálogo | 59 estaciones · fuente oficial https://clima.sanluis.gob.ar/InfoEstaciones.aspx · descarga 2026-11-29 |
| Copia de | `hernanfirmapaz-ops/Complemento-a-RotaTerra data/rem_sanluis/rem_estaciones.json` (mismo autor) |
| Verificación | 02/12/2026: las 59 estaciones REM de vEstaciones (InfoEstaciones.aspx) coinciden en N.º, nombre y coordenadas (diferencias < 1 m por redondeo en 47 y 88) |
| Series | Relevadas el 02/12/2026 desde el portal (ObtenerCsv, hasta el 01/12/2026), con el navegador de Hernán en San Luis. Solo resumen: la serie completa se carga con la importación. |
| Permiso | Uso y redistribución autorizados por la ULP, informado por Hernán Firmapaz el 30/11/2026 (D-006 de Complemento a RotaTerra). Constancia en poder de Hernán, fuera del repositorio |
| Términos publicados en el sitio | Ninguno (consulta del 22/11/2026) |
| Datos diarios | `https://clima.sanluis.gob.ar/ObtenerCsv.aspx?tipo=Mensual&estacion=ID&fechaDesde=AAAAMMDD&fechahasta=AAAAMMDD`: filas diarias, Windows-1252, separador `;`, fecha **DD/MM/AAAA**, vacío = sin dato. **El día en curso viene parcial** |
| Serie histórica cargada | Solo estación 42 Villa Mercedes: 16/10/2007 → 21/11/2026, 6977 días en el archivo, 22 sin dato (descarga 22/11/2026) |
| Resto de las estaciones | Se completan con la importación diaria (últimos 10 días) a partir de la publicación |
| Departamento | Asignado por el punto exacto contra los límites IGN (D27) |

## Estaciones por departamento

| Departamento | Estaciones |
|---|---:|
| Juan Martín de Pueyrredón | 13 |
| General Pedernera | 10 |
| Gobernador Dupuy | 7 |
| Coronel Pringles | 7 |
| Junín | 6 |
| Belgrano | 5 |
| Chacabuco | 4 |
| Ayacucho | 4 |
| Libertador General San Martín | 3 |
| **Total** | **59** |

## Catálogo

| N.º | Estación | Departamento | Latitud | Longitud | Serie desde | Días con dato | Faltantes | Años completos | Media anual (mm) | Máx. diaria (mm · fecha) |
|---:|---|---|---:|---:|---|---:|---:|---:|---:|---|
| 1 | Alto Pelado | General Pedernera | -33.83756 | -66.13864 | 16/10/2007 | 6914 | 73 | 17 | 474 | 84.7 · 18/01/2010 |
| 2 | Anchorena | Gobernador Dupuy | -35.67310 | -65.42411 | 16/10/2007 | 6973 | 14 | 18 | 540 | 124.9 · 05/03/2026 |
| 3 | Bajada Nueva | Gobernador Dupuy | -35.16846 | -66.49468 | 30/11/2007 | 6798 | 144 | 15 | — (incluye valores imposibles) | 98302.5 · 19/05/2014 ⛔ imposible |
| 4 | Baldecito | Belgrano | -32.34821 | -66.20278 | 16/10/2007 | 6981 | 6 | 18 | 476 | 275.2 · 27/12/2009 ⚠️ revisar |
| 5 | Batavia | Gobernador Dupuy | -34.77845 | -65.68851 | 16/10/2007 | 6870 | 117 | 17 | 585 | 309.0 · 16/11/2015 ⚠️ revisar |
| 6 | Beazley | Juan Martín de Pueyrredón | -33.75676 | -66.64833 | 16/10/2007 | 6939 | 48 | 17 | 372 | 79.9 · 29/02/2024 |
| 7 | Buena Esperanza | Gobernador Dupuy | -34.75682 | -65.25261 | 16/10/2007 | 6929 | 58 | 17 | 604 | 134.9 · 12/03/2011 |
| 8 | Concarán | Chacabuco | -32.55445 | -65.24881 | 16/10/2007 | 6982 | 5 | 18 | 551 | 91.8 · 22/03/2023 |
| 9 | Desaguadero | Juan Martín de Pueyrredón | -33.40499 | -67.14940 | 16/10/2007 | 6969 | 18 | 18 | 289 | 70.0 · 01/12/2017 |
| 10 | El Amago | Coronel Pringles | -32.72055 | -66.16280 | 16/10/2007 | 6952 | 35 | 17 | 800 | 249.9 · 01/03/2024 ⚠️ revisar |
| 12 | Fraga | Coronel Pringles | -33.50133 | -65.79225 | 16/10/2007 | 6969 | 18 | 18 | 461 | 106.5 · 25/02/2025 |
| 13 | Justo Daract | General Pedernera | -33.85085 | -65.17382 | 16/10/2007 | 6872 | 115 | 16 | 670 | 251.2 · 05/02/2009 ⚠️ revisar |
| 14 | La Angelina | General Pedernera | -34.36133 | -65.32747 | 16/10/2007 | 6882 | 105 | 16 | 561 | 86.6 · 10/01/2024 |
| 15 | La Calera | Belgrano | -32.87713 | -66.84113 | 16/10/2007 | 6947 | 40 | 18 | 350 | 120.2 · 25/10/2024 |
| 16 | La Cumbre | Juan Martín de Pueyrredón | -33.34238 | -66.12125 | 16/10/2007 | 6958 | 29 | 18 | 626 | 77.9 · 21/03/2008 |
| 17 | La Esquina | General Pedernera | -33.14587 | -65.37258 | 16/10/2007 | 6914 | 73 | 17 | 624 | 197.5 · 14/04/2010 |
| 19 | La Punilla | General Pedernera | -33.14373 | -65.08370 | 16/10/2007 | 6979 | 8 | 18 | 622 | 84.0 · 27/11/2024 |
| 20 | La Punta | Juan Martín de Pueyrredón | -33.15642 | -66.31473 | 16/10/2007 | 6982 | 5 | 18 | 602 | 117.1 · 28/01/2021 |
| 21 | La Toma | Coronel Pringles | -33.05243 | -65.61933 | 16/10/2007 | 6967 | 20 | 18 | 566 | 83.4 · 18/12/2024 |
| 22 | La Tranca | Belgrano | -32.33969 | -67.26620 | 16/10/2007 | 6890 | 97 | 17 | 231 | 58.9 · 02/01/2021 |
| 23 | Lafinur | Junín | -32.05826 | -65.34197 | 16/10/2007 | 6937 | 50 | 17 | 510 | 96.3 · 05/03/2026 |
| 26 | Martín de Loyola | Gobernador Dupuy | -35.71217 | -66.35322 | 29/02/2008 | 6168 | 683 | 10 | 496 | 114.6 · 31/03/2019 |
| 27 | Merlo | Junín | -32.33348 | -65.01432 | 16/10/2007 | 6919 | 68 | 16 | 720 | 264.2 · 22/03/2023 ⚠️ revisar |
| 28 | Naschel | Chacabuco | -32.91946 | -65.37194 | 16/10/2007 | 6934 | 53 | 18 | 591 | 91.9 · 29/11/2009 |
| 29 | Nogolí | Belgrano | -32.91880 | -66.32607 | 16/10/2007 | 6924 | 63 | 16 | 534 | 99.0 · 23/12/2009 |
| 30 | Nueva Galia | Gobernador Dupuy | -35.11305 | -65.25683 | 16/10/2007 | 6927 | 60 | 17 | 607 | 177.1 · 29/03/2017 |
| 31 | Paso Grande | Libertador General San Martín | -32.87672 | -65.63421 | 16/10/2007 | 6857 | 130 | 16 | 598 | 94.5 · 03/03/2025 |
| 32 | San Francisco | Ayacucho | -32.60059 | -66.12823 | 16/10/2007 | 6881 | 106 | 15 | 577 | 130.4 · 01/03/2015 |
| 34 | San Martín | Libertador General San Martín | -32.41002 | -65.67489 | 16/10/2007 | 6939 | 48 | 18 | 618 | 96.7 · 12/01/2020 |
| 35 | Santa Rosa | Junín | -32.34359 | -65.20872 | 16/10/2007 | 6981 | 6 | 18 | 614 | 191.5 · 25/01/2011 |
| 36 | San Miguel | Ayacucho | -32.14099 | -65.81574 | 16/10/2007 | 6901 | 86 | 16 | 507 | 273.8 · 10/12/2009 ⚠️ revisar |
| 37 | Tilisarao | Chacabuco | -32.73375 | -65.29536 | 16/10/2007 | 6940 | 47 | 17 | 558 | 119.2 · 04/03/2025 |
| 38 | Unión | Gobernador Dupuy | -35.15460 | -65.94489 | 16/10/2007 | 6957 | 30 | 18 | 597 | 143.0 · 22/04/2012 |
| 39 | Villa de Praga | Libertador General San Martín | -32.53259 | -65.64681 | 16/10/2007 | 6925 | 62 | 17 | 610 | 192.9 · 04/03/2025 |
| 40 | Villa Gral. Roca | Belgrano | -32.66487 | -66.45049 | 16/10/2007 | 6975 | 12 | 18 | 381 | 90.3 · 13/11/2011 |
| 41 | Villa Larca | Chacabuco | -32.61817 | -64.98036 | 16/10/2007 | 6923 | 64 | 17 | 645 | 264.7 · 03/01/2011 ⚠️ revisar |
| 42 | Villa Mercedes | General Pedernera | -33.67859 | -65.50464 | 16/10/2007 | 6965 | 22 | 18 | 598 | 85.6 · 29/03/2008 |
| 43 | Zanjitas | Juan Martín de Pueyrredón | -33.80497 | -66.41587 | 16/10/2007 | 6971 | 16 | 18 | 462 | 377.6 · 27/09/2010 ⚠️ revisar |
| 44 | Navia | Juan Martín de Pueyrredón | -34.77453 | -66.58580 | 30/11/2007 | 6347 | 595 | 12 | 476 | 162.3 · 29/03/2017 |
| 45 | Valle de Pancanta | Coronel Pringles | -32.87029 | -66.10596 | 16/10/2007 | 6943 | 44 | 18 | 734 | 116.5 · 23/12/2009 |
| 46 | San Luis Rural | Juan Martín de Pueyrredón | -33.33604 | -66.43529 | 16/10/2007 | 6493 | 494 | 14 | 576 | 103.6 · 04/02/2014 |
| 47 | El Trapiche | Coronel Pringles | -33.10292 | -66.05738 | 16/10/2007 | 6324 | 663 | 13 | 801 | 147.0 · 25/03/2020 |
| 48 | Merlo Alto | Junín | -32.35308 | -64.96828 | 16/10/2007 | 6408 | 579 | 12 | 889 | 267.2 · 22/03/2023 ⚠️ revisar |
| 49 | Coronel Alzogaray | General Pedernera | -33.46051 | -65.42903 | 16/10/2007 | 6486 | 501 | 13 | 658 | 117.9 · 22/01/2022 |
| 50 | La Botija | Ayacucho | -32.23766 | -66.57863 | 16/10/2007 | 6611 | 376 | 14 | 334 | 85.3 · 02/01/2021 |
| 51 | Potrero de los Funes | Juan Martín de Pueyrredón | -33.23122 | -66.22822 | 16/10/2007 | 6342 | 645 | 13 | 751 | 84.5 · 28/01/2021 |
| 52 | Soven | General Pedernera | -34.17522 | -65.33552 | 16/10/2007 | 6480 | 507 | 14 | 566 | 106.9 · 05/03/2026 |
| 53 | Quebrada de las Higueritas | Ayacucho | -32.39472 | -65.91894 | 16/10/2007 | 6228 | 759 | 10 | 626 | 178.4 · 27/01/2023 |
| 54 | Los Coros | Juan Martín de Pueyrredón | -33.63525 | -66.51341 | 16/10/2007 | 6553 | 434 | 12 | 489 | 104.0 · 15/04/2019 |
| 55 | Estancia Grande | Coronel Pringles | -33.19227 | -66.13736 | 16/10/2007 | 6221 | 766 | 11 | 721 | 91.3 · 25/03/2020 |
| 56 | Las Chacras | Juan Martín de Pueyrredón | -33.26172 | -66.24302 | 16/10/2007 | 6353 | 634 | 12 | 672 | 100.8 · 03/02/2015 |
| 58 | Aeropuerto San Luis | Juan Martín de Pueyrredón | -33.27592 | -66.35336 | 16/10/2007 | 5806 | 1181 | 10 | 619 | 70.3 · 25/11/2026 |
| 59 | Aeropuerto Valle del Conlara | Junín | -32.37891 | -65.18014 | 16/10/2007 | 5892 | 1095 | 10 | 688 | 139.2 · 12/02/2024 |
| 60 | Villa Reynolds | General Pedernera | -33.72545 | -65.38582 | 16/10/2007 | 5750 | 1237 | 9 | 603 | 78.3 · 22/01/2022 |
| 85 | Donovan | Juan Martín de Pueyrredón | -33.33761 | -66.23207 | 18/03/2019 | 2812 | 4 | 6 | 500 | 136.1 · 25/02/2025 |
| 86 | Varela | Juan Martín de Pueyrredón | -34.12250 | -66.46389 | 29/11/2018 | 2772 | 153 | 6 | 386 | 101.6 · 08/04/2026 |
| 87 | La Florida - Dique | Coronel Pringles | -33.11420 | -66.00410 | 10/12/2019 | 2548 | 1 | 6 | 748 | 120.1 · 08/12/2021 |
| 88 | AgroZAL | General Pedernera | -33.64506 | -65.37941 | 22/04/2021 | 2049 | 1 | 4 | 559 | 103.0 · 22/01/2022 |
| 89 | Filo-Merlo | Junín | -32.37750 | -64.92583 | 02/09/2025 | 232 | 224 | 0 | — | 86.6 · 05/03/2026 |

Años completos = años calendario cerrados (hasta 2025) con ≥ 350 días con dato; la media anual usa solo esos años.
Faltantes = días sin valor entre el primer dato y el 01/12/2026.
⛔ = valor imposible (> 400 mm/día): la importación lo descarta. ⚠️ = ≥ 200 mm/día: posible, pero hay que contrastarlo con estaciones vecinas (ej.: 22/03/2023 Merlo 264,2 y Merlo Alto 267,2 mm el mismo día → evento real).

## Qué falta verificar

| Dato | Estado | Cómo obtenerlo |
|---|---|---|
| Altitud de cada estación | No publicada en InfoEstaciones, Index ni Estacion.aspx | Pedido a la ULP |
| Pluviómetro de balde vs. pluviógrafo (intensidad) | Sin verificar (pregunta abierta n.º 2 del Complemento) | Pedido a la ULP |
| Numeración salteada | Sin N.º 11, 18, 24, 25, 33, 57 en la REM. Los N.º 61–69, 77, 78 y 90–98 son de **San Luis Agua**; 81–84 son puntos de pronóstico. "Parapente Merlo" (92) figura en la portada pero no en el listado de estaciones | Confirmar bajas con la ULP |
| Alcance desde Render | Sin probar. Desde una PC en San Luis responde (02/12/2026, 0,1–0,7 s por consulta corta) | Primera importación después de publicar; si falla, carga manual desde Admin |
| Hora de corte del día de lluvia (00–24 h o 9–9 h) | Cada fila del portal dice "00:00:00": sugiere día calendario, sin confirmar | Pedido a la ULP. Importa al comparar con los productores, que leen a la mañana |

## Otras redes del mismo portal (no integradas)

| Red | Estaciones | Qué mide | Estado |
|---|---:|---|---|
| San Luis Agua (`SLA`) | 41 | Lluvia (diques, embalses, parajes); sin temperatura en la mayoría | Mismo CSV. **El permiso D-006 cubre la REM, no San Luis Agua**: pedir autorización antes de integrarla. Varias sin datos recientes (p. ej. Mesilla del Cura desde 10/2022) |
| Pronóstico (`PRONO`) | 4 | Puntos de pronóstico (La Candelaria, La Carolina, Luján, Quines) | No son estaciones de medición |

Regenerar: `python scripts/tabla_rem.py > docs/REM.md`.
