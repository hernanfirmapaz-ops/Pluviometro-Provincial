# Red de Estaciones Meteorológicas (REM) de San Luis — tabla de referencia

> Datos: Red de Estaciones Meteorológicas (REM) de San Luis — Universidad de La Punta

Relevamiento del 02/12/2026 sobre el portal oficial (clima.sanluis.gob.ar), desde un navegador en San Luis, más fuentes públicas. Lo que no se pudo verificar dice "sin verificar".

## 1. Ficha de la red

| Campo | Valor |
|---|---|
| Operador | Universidad de La Punta (ULP), Gobierno de San Luis |
| Origen | Creada en 2006 por la Provincia a través de la ULP; en 2011 la auditó el SMN y en 2012 se reubicaron ~10 estaciones y se pasó de 45 a 60 (fuentes 2 y 3). En 2014 se compraron data loggers y sensores de reposición para la red, entonces de 55 estaciones (licitación 61/2013, fuente 4) |
| Estaciones REM hoy | **59** con datos al 01/12/2026 (catálogo verificado contra InfoEstaciones.aspx: N.º, nombre y coordenadas coinciden; < 1 m de diferencia por redondeo en 47 y 88) |
| Tipo | Automáticas: lluvia, temperatura, humedad y viento en todas; radiación, presión o suelo en algunas. Registro horario de lluvia acumulada (resolución 0,1 mm). Marca y modelo del pluviómetro: **sin verificar** |
| Altura | Publicada en cada ficha (Estacion.aspx): 58 de 59. AgroZAL publica "0 m": sin dato |
| Día de lluvia | **Día calendario 00–24 h** (verificado: la suma horaria del 30/11/2026 en Villa Mercedes da los 22,9 mm del dato diario). El portal también da ventanas a elección, p. ej. 9 a 9 h (22,8 mm ese día) |
| Permiso | Uso y redistribución autorizados por la ULP, informado por Hernán Firmapaz el 30/11/2026 (D-006 del Complemento a RotaTerra). Constancia en poder de Hernán. El sitio no publica términos de uso |
| Política de datos | Abierta; citada como ejemplo en una tesis de la UNC (fuente 5) |

## 2. Cómo se obtienen los datos

| Consulta (`clima.sanluis.gob.ar/ObtenerCsv.aspx?…`) | Devuelve | Uso en la app |
|---|---|---|
| `tipo=InformeTemp&fechaDesde=AAAAMMDDhh&fechahasta=AAAAMMDDhh` | **Toda la red** en un pedido: lluvia, **horas registradas**, máx. y mín. de la ventana | **Fuente principal** de la importación diaria (00→23 h). ~0,1 s |
| `tipo=Mensual&estacion=ID&fechaDesde=…&fechahasta=…` | Una estación, una fila por día (fecha DD/MM/AAAA) | Carga manual (plan B), con la regla del cero falso |
| `tipo=pphora&estacion=ID&fechaDesde=AAAAMMDD&fechahasta=…` | Lluvia **acumulada** hora a hora desde el inicio de la ventana | Revisión de extremos (intensidad) |
| `InfoEstaciones.aspx` | Las 104 estaciones del portal (REM, San Luis Agua, pronóstico) con coordenadas | Catálogo |
| `Estacion.aspx?Estacion=ID` | Ficha: altura, condiciones actuales, 30 días, total del año | Altura |

Formato: Windows-1252, separador `;`, decimal con punto. **El día en curso viene parcial.**

## 3. Calidad de los datos — hallazgos

| # | Hallazgo | Magnitud | Qué hace la app |
|---|---|---|---|
| 1 | **Ceros falsos** en el CSV diario: días sin ninguna hora registrada (o anteriores a la instalación) salen como `0.00` con las temperaturas vacías | Villa Mercedes: 32 días entre 2008 y 2016. Estaciones instaladas en 2011–2016: años enteros de "0.00" antes de existir (p. ej. El Trapiche, 210 días en 2008) | Se toman como sin dato. La copia histórica de la 42 se corrigió (6.923 días con dato) |
| 2 | **Días parciales**: la estación registró menos de 20 h y el total puede quedar corto | Entre 14 (La Florida - Dique) y 514 (Martín de Loyola) días por estación; Villa Mercedes 111 | Se guardan con las horas y la marca PARCIAL ("*" en la tabla) |
| 3 | **Valor imposible** | 1: Bajada Nueva 98.302,5 mm el 19/05/2014 (7 h registradas) | Se descarta (> 400 mm/día) |
| 4 | **Extremos sin respaldo**: días ≥100 mm con todas las vecinas (≤60 km) muy por debajo | 33 de 76 días ≥100 mm. Batavia (8, casi todos en nov-2015) y Justo Daract (6) concentran la mitad | Se guardan con la marca AISLADO (⚠) y no entran en la media anual |
| 5 | Patrones de falla en el registro horario | Mismo incremento repetido varias horas (San Miguel 10/12/2009: 50,8 mm 5 h seguidas; Villa Larca 03/01/2011: 51 mm 5 h; Zanjitas 27/09/2010: 118 mm 3 veces) y saltos de 197–234 mm en una sola hora con vecinas casi secas (La Esquina 14/04/2010, Baldecito 27/12/2009, Justo Daract 05/02/2009) | Explica los AISLADO |
| 6 | Extremos **confirmados** por vecinas y noticias | 41 días. Merlo 264,2 y Merlo Alto 267,2 mm (22/03/2023; la prensa citó 241,7 y 245,3 mm de la REM en 24 h y el SMN 276,6 mm en 48 h; fuentes 6 y 7). Nueva Galia 177,1 mm (29/03/2017; 380 mm en 48 h según San Luis Solidario, fuente 8). Villa de Praga 192,9 mm (04/03/2025; Tilisarao y Paso Grande > 120 mm, fuente 9) | Se guardan sin marca |
| 7 | Cobertura muy baja | Filo-Merlo (2.110 m) registró 1 hora el 30/11/2026 | Sale como PARCIAL |
| 8 | Dos totales del año imposibles en San Luis Agua (15.403 mm y 2.383 mm a la fecha) | Red no integrada | — |

## 4. Estaciones por departamento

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

## 5. Catálogo

| N.º | Estación | Departamento | Lat. | Lon. | Altura (m) | Datos desde | Días con registro | Días parciales | Años completos | Media anual (mm) | Días ≥100 mm (respaldados / sin respaldo) |
|---:|---|---|---:|---:|---:|---|---:|---:|---:|---:|---|
| 1 | Alto Pelado | General Pedernera | -33.83756 | -66.13864 | 720 | 16/10/2007 | 6855 | 161 | 11 | 475 | — |
| 2 | Anchorena | Gobernador Dupuy | -35.67310 | -65.42411 | 320 | 30/11/2007 | 6920 | 116 | 15 | 544 | 1 / 0 |
| 3 | Bajada Nueva | Gobernador Dupuy | -35.16846 | -66.49468 | 359 | 30/11/2007 | 6674 | 275 | 11 | 379 | 1 / 1 |
| 4 | Baldecito | Belgrano | -32.34821 | -66.20278 | 595 | 16/10/2007 | 6969 | 61 | 16 | 446 | 0 / 2 |
| 5 | Batavia | Gobernador Dupuy | -34.77845 | -65.68851 | 384 | 16/10/2007 | 6763 | 281 | 10 | 548 | 1 / 8 |
| 6 | Beazley | Juan Martín de Pueyrredón | -33.75676 | -66.64833 | 402 | 16/10/2007 | 6928 | 100 | 14 | 386 | — |
| 7 | Buena Esperanza | Gobernador Dupuy | -34.75682 | -65.25261 | 325 | 16/10/2007 | 6912 | 123 | 15 | 612 | 0 / 1 |
| 8 | Concarán | Chacabuco | -32.55445 | -65.24881 | 669 | 16/10/2007 | 6976 | 88 | 17 | 560 | — |
| 9 | Desaguadero | Juan Martín de Pueyrredón | -33.40499 | -67.14940 | 459 | 16/10/2007 | 6948 | 172 | 12 | 313 | — |
| 10 | El Amago | Coronel Pringles | -32.72055 | -66.16280 | 1710 | 16/10/2007 | 6914 | 126 | 14 | 786 | 3 / 2 |
| 12 | Fraga | Coronel Pringles | -33.50133 | -65.79225 | 683 | 16/10/2007 | 6940 | 105 | 14 | 486 | 1 / 0 |
| 13 | Justo Daract | General Pedernera | -33.85085 | -65.17382 | 413 | 16/10/2007 | 6754 | 138 | 10 | 594 | 1 / 5 |
| 14 | La Angelina | General Pedernera | -34.36133 | -65.32747 | 370 | 19/10/2007 | 6773 | 117 | 13 | 594 | — |
| 15 | La Calera | Belgrano | -32.87713 | -66.84113 | 675 | 24/10/2007 | 6915 | 93 | 14 | 333 | 0 / 1 |
| 16 | La Cumbre | Juan Martín de Pueyrredón | -33.34238 | -66.12125 | 1019 | 16/10/2007 | 6930 | 89 | 17 | 624 | — |
| 17 | La Esquina | General Pedernera | -33.14587 | -65.37258 | 1177 | 16/10/2007 | 6875 | 109 | 13 | 630 | 0 / 2 |
| 19 | La Punilla | General Pedernera | -33.14373 | -65.08370 | 955 | 16/10/2007 | 6971 | 131 | 15 | 617 | — |
| 20 | La Punta | Juan Martín de Pueyrredón | -33.15642 | -66.31473 | 830 | 16/10/2007 | 6974 | 78 | 16 | 598 | 2 / 0 |
| 21 | La Toma | Coronel Pringles | -33.05243 | -65.61933 | 879 | 16/10/2007 | 6958 | 69 | 16 | 558 | — |
| 22 | La Tranca | Belgrano | -32.33969 | -67.26620 | 500 | 31/10/2007 | 6694 | 507 | 11 | 259 | — |
| 23 | Lafinur | Junín | -32.05826 | -65.34197 | 459 | 16/10/2007 | 6857 | 85 | 14 | 527 | — |
| 26 | Martín de Loyola | Gobernador Dupuy | -35.71217 | -66.35322 | 346 | 29/02/2008 | 6168 | 514 | 7 | 511 | — |
| 27 | Merlo | Junín | -32.33348 | -65.01432 | 860 | 16/10/2007 | 6852 | 162 | 13 | 753 | 2 / 0 |
| 28 | Naschel | Chacabuco | -32.91946 | -65.37194 | 872 | 19/10/2007 | 6895 | 129 | 11 | 651 | — |
| 29 | Nogolí | Belgrano | -32.91880 | -66.32607 | 815 | 16/10/2007 | 6863 | 76 | 15 | 528 | — |
| 30 | Nueva Galia | Gobernador Dupuy | -35.11305 | -65.25683 | 300 | 16/10/2007 | 6891 | 46 | 16 | 606 | 1 / 1 |
| 31 | Paso Grande | Libertador General San Martín | -32.87672 | -65.63421 | 969 | 16/10/2007 | 6790 | 124 | 14 | 593 | — |
| 32 | San Francisco | Ayacucho | -32.60059 | -66.12823 | 805 | 16/10/2007 | 6734 | 189 | 13 | 588 | 3 / 0 |
| 34 | San Martín | Libertador General San Martín | -32.41002 | -65.67489 | 930 | 17/10/2007 | 6915 | 170 | 13 | 661 | — |
| 35 | Santa Rosa | Junín | -32.34359 | -65.20872 | 589 | 16/10/2007 | 6966 | 54 | 17 | 620 | 2 / 0 |
| 36 | San Miguel | Ayacucho | -32.14099 | -65.81574 | 449 | 19/10/2007 | 6820 | 214 | 11 | 553 | 2 / 1 |
| 37 | Tilisarao | Chacabuco | -32.73375 | -65.29536 | 759 | 16/10/2007 | 6909 | 49 | 15 | 553 | 1 / 0 |
| 38 | Unión | Gobernador Dupuy | -35.15460 | -65.94489 | 372 | 16/10/2007 | 6904 | 204 | 13 | 606 | — |
| 39 | Villa de Praga | Libertador General San Martín | -32.53259 | -65.64681 | 994 | 16/10/2007 | 6871 | 152 | 13 | 662 | 2 / 0 |
| 40 | Villa Gral. Roca | Belgrano | -32.66487 | -66.45049 | 649 | 16/10/2007 | 6948 | 79 | 17 | 384 | — |
| 41 | Villa Larca | Chacabuco | -32.61817 | -64.98036 | 1048 | 16/10/2007 | 6871 | 234 | 13 | 622 | 1 / 3 |
| 42 | Villa Mercedes | General Pedernera | -33.67859 | -65.50464 | 486 | 16/10/2007 | 6933 | 111 | 15 | 605 | — |
| 43 | Zanjitas | Juan Martín de Pueyrredón | -33.80497 | -66.41587 | 513 | 16/10/2007 | 6910 | 208 | 13 | 464 | 1 / 1 |
| 44 | Navia | Juan Martín de Pueyrredón | -34.77453 | -66.58580 | 377 | 30/11/2007 | 6347 | 486 | 8 | 473 | 1 / 2 |
| 45 | Valle de Pancanta | Coronel Pringles | -32.87029 | -66.10596 | 1598 | 07/12/2007 | 6898 | 139 | 14 | 715 | 2 / 1 |
| 46 | San Luis Rural | Juan Martín de Pueyrredón | -33.33604 | -66.43529 | 602 | 23/05/2011 | 5652 | 125 | 12 | 568 | 1 / 0 |
| 47 | El Trapiche | Coronel Pringles | -33.10292 | -66.05738 | 1073 | 01/03/2012 | 5380 | 59 | 12 | 808 | 1 / 0 |
| 48 | Merlo Alto | Junín | -32.35308 | -64.96828 | 1111 | 24/02/2012 | 5259 | 142 | 10 | 915 | 1 / 0 |
| 49 | Coronel Alzogaray | General Pedernera | -33.46051 | -65.42903 | 699 | 27/12/2011 | 5244 | 167 | 7 | 658 | 1 / 0 |
| 50 | La Botija | Ayacucho | -32.23766 | -66.57863 | 413 | 26/01/2012 | 5383 | 133 | 11 | 364 | — |
| 51 | Potrero de los Funes | Juan Martín de Pueyrredón | -33.23122 | -66.22822 | 963 | 10/05/2012 | 5309 | 41 | 12 | 749 | — |
| 52 | Soven | General Pedernera | -34.17522 | -65.33552 | 402 | 17/01/2012 | 5378 | 241 | 9 | 610 | 0 / 1 |
| 53 | Quebrada de las Higueritas | Ayacucho | -32.39472 | -65.91894 | 652 | 16/02/2012 | 5129 | 50 | 9 | 625 | 3 / 0 |
| 54 | Los Coros | Juan Martín de Pueyrredón | -33.63525 | -66.51341 | 430 | 18/01/2012 | 5201 | 45 | 10 | 479 | 1 / 0 |
| 55 | Estancia Grande | Coronel Pringles | -33.19227 | -66.13736 | 1076 | 11/04/2012 | 5140 | 76 | 11 | 721 | — |
| 56 | Las Chacras | Juan Martín de Pueyrredón | -33.26172 | -66.24302 | 865 | 30/11/2011 | 5349 | 57 | 11 | 642 | 1 / 0 |
| 58 | Aeropuerto San Luis | Juan Martín de Pueyrredón | -33.27592 | -66.35336 | 768 | 25/08/2015 | 4111 | 84 | 9 | 598 | — |
| 59 | Aeropuerto Valle del Conlara | Junín | -32.37891 | -65.18014 | 622 | 02/06/2015 | 4188 | 46 | 10 | 688 | 2 / 0 |
| 60 | Villa Reynolds | General Pedernera | -33.72545 | -65.38582 | 482 | 09/11/2016 | 3670 | 32 | 9 | 603 | — |
| 85 | Donovan | Juan Martín de Pueyrredón | -33.33761 | -66.23207 | 850 | 18/03/2019 | 2812 | 35 | 6 | 500 | 1 / 0 |
| 86 | Varela | Juan Martín de Pueyrredón | -34.12250 | -66.46389 | 660 | 29/11/2018 | 2772 | 36 | 6 | 386 | 0 / 1 |
| 87 | La Florida - Dique | Coronel Pringles | -33.11420 | -66.00410 | 1030 | 10/12/2019 | 2548 | 14 | 6 | 728 | 1 / 1 |
| 88 | AgroZAL | General Pedernera | -33.64506 | -65.37941 | — | 22/04/2021 | 2049 | 23 | 4 | 559 | 1 / 0 |
| 89 | Filo-Merlo | Junín | -32.37750 | -64.92583 | 2110 | 02/09/2025 | 232 | 35 | 0 | — | — |

- **Datos desde** = primer día con horas registradas (inicio real). El CSV diario muestra 16/10/2007 para todas porque rellena con ceros falsos.
- **Años completos** = 2008–2025 con ≥350 días de ≥20 h registradas. **Media anual** = promedio de esos años sin el valor imposible ni los días sin respaldo. Sin años completos no hay media.
- Varias estaciones se reubicaron en 2012 por recomendación del SMN: la serie puede tener un salto ese año (sin verificar cuáles).

## 6. Días ≥100 mm sin respaldo de vecinas

| Estación | Fecha | mm | Vecina más alta (≤60 km) |
|---|---|---:|---|
| Bajada Nueva | 19/05/2014 | 98.302,5 ⛔ | Navia 0 mm a 45 km |
| Baldecito | 27/12/2009 | 275,2 | San Francisco 33 a 29 km |
| Baldecito | 03/01/2011 | 237,6 | San Francisco 21,2 a 29 km |
| Batavia | 27/09/2010 | 102,7 | Nueva Galia 29,8 a 54 km |
| Batavia | 12/08/2015 | 118,0 | La Angelina 6,3 a 57 km |
| Batavia | 29/10/2015 | 118,0 | Buena Esperanza 11,6 a 40 km |
| Batavia | 09/11/2015 | 212,0 | Buena Esperanza 28,3 a 40 km |
| Batavia | 12/11/2015 | 136,0 | Buena Esperanza 28,3 a 40 km |
| Batavia | 16/11/2015 | 309,0 | Buena Esperanza 20,6 a 40 km |
| Batavia | 17/11/2015 | 129,0 | Buena Esperanza 1 a 40 km |
| Batavia | 26/11/2015 | 239,0 | Buena Esperanza 45 a 40 km |
| Buena Esperanza | 12/03/2011 | 134,9 | La Angelina 9,4 a 45 km |
| El Amago | 11/05/2012 | 146,4 | Valle de Pancanta 0 a 17 km |
| El Amago | 19/12/2013 | 115,7 | Villa Gral. Roca 36,9 a 28 km |
| Justo Daract | 05/02/2009 | 251,2 | Villa Mercedes 19,6 a 36 km |
| Justo Daract | 21/08/2013 | 158,4 | Coronel Alzogaray 0 a 49 km |
| Justo Daract | 28/10/2013 | 186,4 | Villa Mercedes 17,3 a 36 km |
| Justo Daract | 24/11/2013 | 193,1 | Villa Mercedes 3,8 a 36 km |
| Justo Daract | 07/11/2014 | 111,8 | Villa Mercedes 0 a 36 km |
| La Calera | 25/10/2024 | 120,2 | Villa Gral. Roca 0 a 43 km |
| La Esquina | 25/11/2008 | 191,9 | La Toma 11,1 a 25 km |
| La Esquina | 14/04/2010 | 197,5 | Naschel 0,4 a 25 km |
| La Florida - Dique | 08/12/2021 | 120,1 | El Trapiche 32 a 5 km |
| Navia | 10/01/2013 | 124,7 | Bajada Nueva 0 a 45 km |
| Navia | 11/01/2013 | 156,9 | Bajada Nueva 1,3 a 45 km |
| Nueva Galia | 01/04/2016 | 105,0 | Batavia 31,2 a 54 km |
| San Miguel | 10/12/2009 | 273,8 | Lafinur 11 a 46 km |
| Soven | 05/03/2026 | 106,9 | La Angelina 21,5 a 21 km |
| Valle de Pancanta | 23/12/2008 | 100,3 | Villa Gral. Roca 17,9 a 39 km |
| Varela | 08/04/2026 | 101,6 | Zanjitas 0 a 36 km |
| Villa Larca | 07/02/2008 | 188,1 | Merlo 12,1 a 32 km |
| Villa Larca | 06/01/2009 | 157,1 | Santa Rosa 5,8 a 37 km |
| Villa Larca | 03/01/2011 | 264,7 | Tilisarao 24,4 a 32 km |
| Zanjitas | 27/09/2010 | 377,6 | Beazley 20,4 a 22 km |

Criterio: ≥100 mm y ninguna estación a ≤60 km con día completo llega a 50 mm ni a 1/3 del valor. Puede marcar una tormenta muy local real: por eso se marca, no se borra.

## 7. Estaciones que no están en el catálogo actual

| N.º | Nombre | Red en el portal | Datos (informe por horas) |
|---:|---|---|---|
| 11 | El Durazno | REM1 | 16/10/2007 → 10/04/2024 |
| 18 | La Florida | REM1 | 16/10/2007 → 22/01/2020 (la reemplaza 87 La Florida - Dique, desde 10/12/2019) |
| 25 | Luján | REM | 16/10/2007 → 13/08/2015 |
| 92 | Parapente Merlo | REM | Figura en la portada; sin datos en el listado de estaciones |
| — | San Luis | — | 16/10/2007 → 01/08/2014 |
| — | Pioneros Siglo XXI | — | 30/11/2007 → 18/09/2008 |
| 133 | Est Nueva Version | TEST | 01/08/2017 → 10/11/2019 |
| 64, 72, 73, 74 | San Martín, La Brea, Los Ruartes, Balde de Quines | TEST | Pruebas |
| 67, 80, 93 | Frías, Test, Embalse Cruz de Piedra | DESACTIVADA | — |
| 24, 33, 57 | — | — | No aparecen en ningún listado |

## 8. Otras redes del mismo portal (no integradas)

| Red | Estaciones | Qué mide | Estado |
|---|---:|---|---|
| San Luis Agua (`SLA`) | 41 en el listado + 5 `SLA1` | Lluvia en diques, embalses y parajes; sin humedad | Mismo formato. **El permiso D-006 cubre la REM, no San Luis Agua.** San Luis Agua S.E. anunció en 2016 un plan de monitoreo telemétrico con datos abiertos (fuente 10). Varias estaciones sin datos recientes; totales anuales imposibles en 2 |
| Pronóstico (`PRONO`) | 4 | Puntos de pronóstico | No miden |
| INTA | 0 | La leyenda del mapa la menciona, pero no hay estaciones listadas | — |

## 9. Pendiente de la ULP

| Pregunta | Por qué importa |
|---|---|
| Marca y modelo del pluviómetro y del data logger | Resolución, subregistro con lluvia intensa |
| Qué estaciones se reubicaron en 2012 y adónde | Saltos en la serie y en la media |
| ¿Hay control de calidad propio? ¿Se corrigen los ceros falsos y los extremos marcados? | Evitar duplicar trabajo |
| Fecha de instalación de cada estación | Confirmar los inicios relevados |
| Permiso para San Luis Agua (con San Luis Agua S.E.) | 41 pluviómetros más |

## 10. Fuentes

1. Portal REM: https://clima.sanluis.gob.ar (Index, InfoEstaciones, Estacion, informes y ObtenerCsv), relevado el 02/12/2026.
2. ULP, "San Luis ya cuenta con su pronóstico meteorológico propio": http://noticias.ulp.edu.ar/tecnologia/san-luis-ya-cuenta-con-su-pronostico-meteorologico-propio-2578
3. "La REM de San Luis ampliará su infraestructura" (2012): https://www.hd-tecnologia.com/la-rem-de-san-luis-ampliara-su-infraestructura/
4. Agencia de Noticias San Luis (2014): https://agenciasanluis.com/2014/07/20/199725-el-funcionamiento-de-la-rem-sera-perfeccionado-con-nueva-tecnologia/
5. Tesis FaMAF-UNC (Gulich, Lighezzolo): https://www.famaf.unc.edu.ar/documents/1328/21-Gulich-Lighezzolo.pdf
6. Meteored, temporal en Merlo (03/2023): https://www.meteored.com.ar/noticias/actualidad/fuertes-temporales-con-el-regreso-de-las-lluvias-en-argentina-san-luis-merlo-cordoba-buenos-aires-alerta-tiempo-pronostico.html
7. Diario de Cuyo, 23/03/2023: https://www.diariodecuyo.com.ar/noticias/asisten-a-130-familias-por-tormenta-34947.html
8. Infocampo, 30/03/2017: https://www.infocampo.com.ar/?p=365569
9. Cadena 3, 05/03/2025: https://www.cadena3.com/noticia/radioinforme-3/lluvias-intensas-causan-evacuaciones-y-danos-en-infraestructura-en-san-luis_408564
10. Garbero y Guzmán Durán (2016), Water Practice and Technology 11:144, doi:10.2166/wpt.2016.020
11. SMN, Nota Técnica 2021-98 (control de calidad de datos pluviométricos en tiempo real), como referencia de método.

Regenerar: `python scripts/tabla_rem.py > docs/REM.md`. Cobertura de la 42: 54 días sin registros y 111 parciales (`backend/app/data/rem_42_cobertura.json`).
