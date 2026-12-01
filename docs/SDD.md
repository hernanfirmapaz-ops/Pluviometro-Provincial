# ROTARRETA — Red Pluviométrica Regional

## Especificación de requisitos de software (SDD)

**Producto:** Aplicación web y móvil para registro, consulta y análisis de precipitaciones  
**Versión:** 1.0  
**Estado:** Especificación funcional y técnica inicial  
**Región de lanzamiento:** Provincia de San Luis, Argentina  
**Escalabilidad territorial:** Preparada para incorporar otras provincias y regiones  
**Idioma inicial:** Español (Argentina)  
**Unidades:** milímetros (mm)  
**Plataforma recomendada:** WebApp responsive con capacidades PWA y operación móvil  
**Integración futura:** ROTARRETA — motor agronómico, lotes y visor 3D/hidrológico

---

# 1. Visión del producto

Construir una plataforma colaborativa de gestión pluviométrica que permita a productores, asesores, establecimientos agropecuarios y administradores de redes registrar las lluvias medidas en sus pluviómetros, conservar el historial a largo plazo y consultar la distribución espacial y temporal de las precipitaciones.

La aplicación debe convertir mediciones locales —que hoy suelen quedar en cuadernos, planillas o mensajes— en una base de datos georreferenciada, trazable y consultable. Su valor principal será combinar:

1. **Registro confiable:** carga diaria rápida desde celular o computadora.
2. **Historial permanente:** conservación de todos los registros y de sus correcciones, sin eliminación automática por antigüedad.
3. **Contexto geográfico:** mapa provincial con la ubicación de estaciones y pluviómetros.
4. **Análisis espacial:** consulta por punto, zona, departamento, municipio o área de interés, con interpolaciones claramente identificadas.
5. **Análisis temporal:** acumulados, comparaciones, tendencias y reportes.
6. **Alertas configurables:** avisos cuando una medición o un acumulado alcanza un umbral definido por el usuario.

La primera versión se enfocará en San Luis. La arquitectura no debe quedar limitada a sus departamentos ni a sus límites políticos: cada instalación podrá definir otras provincias, regiones, cuencas, establecimientos y zonas personalizadas.

## 1.1. Principio rector

**La medición de un pluviómetro es un dato observado; una estimación satelital o de un modelo meteorológico es un dato estimado. Nunca deben presentarse como equivalentes.**

Toda visualización y exportación debe identificar el origen del dato, su fecha, su unidad, su estado de validación y, cuando corresponda, su resolución espacial y temporal.

## 1.2. Alcance funcional

### Incluido en el producto

- Registro manual de precipitaciones diarias.
- Registro de días con 0,0 mm y distinción explícita de días sin medición.
- Administración de usuarios, establecimientos, pluviómetros y permisos de acceso.
- Geolocalización de pluviómetros y visualización en un mapa interactivo.
- Filtros temporales, territoriales y por estación.
- Acumulados diarios, semanales, mensuales, anuales, por campaña y por período personalizado.
- Mapas de puntos, agregaciones territoriales y superficies interpoladas.
- Gráficos de evolución y comparación histórica.
- Exportación CSV y PDF.
- Alertas configurables por umbrales de lluvia.
- Modo móvil, instalación PWA y carga offline con sincronización posterior.
- Auditoría de modificaciones y trazabilidad de la procedencia de los registros.

### Fuera del MVP, pero contemplado para futuras versiones

- Conexión directa con pluviómetros IoT y estaciones automáticas.
- Integración con radares meteorológicos y redes de terceros.
- Modelos de pronóstico de precipitación.
- Balance hídrico de suelo, evapotranspiración y recomendación de labores.
- Integración completa con el módulo ROTARRETA de lotes, cultivos y simulación 3D de escurrimiento.
- Aplicación nativa publicada en tiendas. La primera etapa utilizará PWA; se podrá empaquetar luego con Capacitor.

---

# 2. Usuarios y permisos

La plataforma debe ser útil para una persona que solo desea anotar la lluvia de su campo y, al mismo tiempo, permitir que una organización administre una red de numerosos pluviómetros.

| Rol | Permisos principales |
|---|---|
| Productor / usuario individual | Crear sus establecimientos, pluviómetros y mediciones; consultar y exportar sus datos; configurar alertas. |
| Colaborador de establecimiento | Cargar mediciones en pluviómetros autorizados; consultar los datos compartidos; no administrar facturación ni usuarios propietarios. |
| Asesor técnico | Acceder a establecimientos y estaciones que le compartan; analizar, comparar y exportar según permiso. |
| Administrador de organización | Invitar usuarios, asignar roles, administrar establecimientos y estaciones, definir visibilidad y revisar registros. |
| Administrador de plataforma | Gestionar catálogos globales, moderación, soporte, parámetros y fuentes externas. No debe modificar mediciones sin dejar auditoría. |
| Visitante / datos públicos | Consultar únicamente estaciones y mapas publicados como públicos, sin acceso a información privada. |

## 2.1. Propiedad y visibilidad de los datos

- Por defecto, una medición y su pluviómetro son privados para su propietario y sus colaboradores autorizados.
- El propietario puede compartir una estación con un asesor, grupo u organización.
- La publicación en el mapa regional requiere consentimiento explícito del responsable del pluviómetro.
- La aplicación debe permitir mostrar públicamente una ubicación aproximada en vez de coordenadas exactas, para proteger establecimientos y domicilios.
- Las estadísticas regionales públicas pueden anonimizarse o agregarse para evitar la identificación de campos privados.
- Los datos nunca deben cambiar de propietario por una invitación o por una exportación.

---

# 3. Experiencia de usuario y navegación

## 3.1. Navegación principal

La interfaz debe priorizar las tareas habituales y utilizar términos conocidos por productores de la región.

Menú recomendado:

1. **Inicio:** resumen de lluvia reciente y accesos rápidos.
2. **Cargar lluvia:** formulario simplificado para una medición.
3. **Mapa:** mapa provincial con estaciones, acumulados y capas.
4. **Historial:** consulta tabular y gráficos por pluviómetro o zona.
5. **Estaciones:** administración de pluviómetros y establecimientos.
6. **Alertas:** reglas de notificación activas.
7. **Informes:** exportación CSV y PDF.
8. **Configuración:** perfil, permisos, unidades, privacidad y preferencias.

En celular, utilizar una barra inferior con las secciones más frecuentes: Inicio, Cargar, Mapa e Historial. Las opciones administrativas pueden estar dentro de un menú secundario.

## 3.2. Pantalla de inicio

Debe mostrar, sin sobrecargar al usuario:

- Lluvia registrada hoy en sus pluviómetros.
- Último registro ingresado y fecha/hora de carga.
- Acumulado de los últimos 7 y 30 días.
- Acumulado del mes y del año calendario.
- Comparación con el período anterior equivalente.
- Cantidad de pluviómetros activos y cuántos tienen datos recientes.
- Alertas recientes.
- Botón destacado **Registrar lluvia**.
- Acceso al mapa regional.

No se debe calcular un promedio de todos los pluviómetros del usuario sin indicar cuáles están incluidos y cuántos tienen datos válidos. Un promedio regional no es una suma de lluvia.

## 3.3. Carga rápida de lluvia

El flujo principal debe poder completarse con pocos pasos y funcionar bien en una pantalla pequeña.

Campos obligatorios:

- Pluviómetro.
- Fecha de observación.
- Lluvia registrada en milímetros.

Campos opcionales:

- Hora de lectura.
- Comentario.
- Fotografía del pluviómetro o de la lectura.
- Nombre de quien realizó la medición, si el usuario tiene permiso para cargar en nombre de otra persona.

Comportamiento:

- Mostrar primero el pluviómetro utilizado más recientemente.
- Permitir guardar explícitamente **0,0 mm**.
- Mostrar la unidad `mm` junto al campo numérico.
- Permitir decimales con coma o punto y normalizar el valor internamente.
- No aceptar valores negativos, NaN o texto arbitrario.
- Si el dato es inusualmente alto, advertir y solicitar confirmación, pero no descartarlo automáticamente: puede tratarse de un evento extremo real.
- Advertir si ya existe un registro para el mismo pluviómetro y día pluviométrico.
- Permitir guardar como borrador cuando falten datos requeridos, sin mostrarlo como medición validada.
- Confirmar el guardado con fecha, estación y cantidad registrada.

### Regla crítica: cero no significa ausencia

Cada día debe poder estar en uno de estos estados:

- `RECORDED_RAIN`: medición registrada mayor a cero.
- `RECORDED_ZERO`: medición registrada igual a cero.
- `MISSING`: no se recibió una medición.
- `PENDING_REVIEW`: dato ingresado que necesita revisión.
- `REJECTED`: dato invalidado con motivo, conservado para auditoría.

No se debe completar automáticamente un día sin dato con 0 mm. Esta distinción es indispensable para evitar acumulados falsos y tendencias erróneas.

## 3.4. Configuración del día pluviométrico

No todos los productores leen el pluviómetro a medianoche. La aplicación debe permitir configurar el horario que define el día de medición:

- Opción por defecto: día calendario de 00:00 a 23:59, hora local `America/Argentina/San_Luis`.
- Opción configurable: cierre de lectura, por ejemplo a las 07:00, de modo que el registro se asigne al período transcurrido desde la lectura anterior.
- El sistema debe guardar tanto la fecha pluviométrica asignada como el instante real de carga y, si está disponible, el horario de observación.
- Cada pluviómetro debe conservar su configuración histórica. Cambiar el horario no debe reasignar mediciones antiguas sin una operación explícita y auditada.

## 3.5. Accesibilidad y facilidad de uso

- Español argentino como idioma inicial.
- Tipografía legible y contraste suficiente a plena luz del día.
- Botones grandes y áreas táctiles de al menos 44 × 44 CSS px.
- Etiquetas de texto además de colores e íconos.
- Formularios cortos y con valores por defecto razonables.
- Mensajes de error concretos, no técnicos.
- Diseño responsive para celulares de gama media, tablets y PC.
- Evitar depender exclusivamente de gestos, hover o colores.
- Soportar ampliación de texto y navegación por teclado.
- Considerar dictado de voz del teclado del celular para comentarios, sin hacer obligatorio el uso de micrófono.

---

# 4. Administración de pluviómetros y establecimientos

## 4.1. Estructura territorial y productiva

Jerarquía recomendada:

`Organización → Establecimiento → Pluviómetro → Mediciones`

Un usuario individual puede crear un establecimiento sin pertenecer a una organización.

## 4.2. Datos de un pluviómetro

| Campo | Tipo | Obligatorio | Descripción |
|---|---|---:|---|
| ID | UUID | Sí | Identificador interno estable. |
| Código | Texto | Sí | Código único dentro del propietario/organización. |
| Nombre | Texto | Sí | Ej.: `Casco`, `Lote 12`, `La Aguada`. |
| Establecimiento | Relación | Sí | Establecimiento al que pertenece. |
| Latitud | Decimal | Sí | Coordenada WGS84. |
| Longitud | Decimal | Sí | Coordenada WGS84. |
| Elevación | Decimal / null | No | Metros sobre nivel medio del mar, si está disponible. |
| Tipo | Enumeración | Sí | Manual, automático/IoT, estación oficial, otro. |
| Modelo / fabricante | Texto | No | Identificación del instrumento. |
| Resolución | Decimal | No | Menor incremento medible, por ejemplo 0,2 mm. |
| Fecha de instalación | Fecha | No | Inicio de operación. |
| Estado | Enumeración | Sí | Activo, inactivo, mantenimiento, retirado. |
| Propietario | Relación | Sí | Usuario u organización responsable. |
| Visibilidad | Enumeración | Sí | Privado, compartido, público aproximado. |
| Cierre pluviométrico | Hora | Sí | Define el día al que se asigna la lectura. |
| Observaciones | Texto | No | Información de instalación y entorno. |

Las coordenadas deben poder ingresarse mediante marcador en el mapa, GPS del dispositivo o carga manual. La ubicación GPS debe solicitar permiso al usuario y permitir corrección manual del punto.

## 4.3. Alta de un nuevo pluviómetro

1. El usuario selecciona o crea un establecimiento.
2. Presiona `Agregar pluviómetro`.
3. Escribe un nombre reconocible.
4. Marca su ubicación en el mapa o utiliza la ubicación del teléfono.
5. Configura el tipo de instrumento y horario de lectura.
6. Define la visibilidad.
7. Guarda y realiza, opcionalmente, la primera medición.

El sistema debe ofrecer una vista previa de la posición y permitir mover el marcador antes de confirmar.

---

# 5. Mapa interactivo provincial

El mapa es uno de los componentes principales del producto. En el lanzamiento debe mostrar San Luis, sus límites territoriales y los pluviómetros publicados o visibles para el usuario.

## 5.1. Capas cartográficas

La persona debe poder activar y desactivar capas de forma independiente:

1. **Pluviómetros:** marcadores individuales.
2. **Lluvia acumulada:** símbolos graduados o colores por rango.
3. **Mapa de calor:** superficie interpolada a partir de registros disponibles.
4. **Agregación territorial:** resumen por departamento, municipio o zona personalizada.
5. **Límites administrativos:** provincia y divisiones internas.
6. **Base cartográfica:** calles, localidades, rutas y referencias.

Las capas deben poder consultarse desde una leyenda visible. La leyenda debe indicar el período seleccionado, unidad, método de cálculo y fecha de actualización.

## 5.2. Filtros del mapa

- Período: hoy, últimos 7 días, últimos 30 días, mes, año, campaña y rango personalizado.
- Métrica: lluvia del día, acumulado del período, promedio diario, cantidad de días con lluvia y anomalía respecto de referencia histórica.
- Tipo de estación: pluviómetros manuales, automáticos, estaciones oficiales o estimaciones externas.
- Propietario / red: mis estaciones, compartidas, públicas o toda la red autorizada.
- Departamento, localidad, establecimiento o zona personalizada.
- Calidad del dato: validado, pendiente o todos los estados permitidos al usuario.

## 5.3. Marcadores individuales

Cada marcador debe mostrar una lectura resumida y abrir una ficha con:

- Nombre del pluviómetro.
- Establecimiento y localidad, de acuerdo con los permisos de visibilidad.
- Lluvia del día o período seleccionado.
- Acumulados de 7, 30 y 365 días cuando existan datos.
- Fecha y hora de última medición.
- Estado de la estación.
- Tipo y procedencia de los datos.
- Botón para abrir su historial, si el usuario tiene permisos.

Agrupar marcadores cuando el mapa esté alejado (cluster). Al acercarse, separar puntos para que puedan seleccionarse individualmente.

## 5.4. Mapas de calor e interpolación espacial

El mapa de calor debe representar una **estimación espacial** construida a partir de los pluviómetros disponibles, no una medición directa en cada pixel.

### Métodos contemplados

**MVP — IDW (Inverse Distance Weighting):**

- Método inicial por su facilidad de implementación e interpretación.
- Cada celda se estima ponderando las estaciones cercanas según distancia.
- El exponente de distancia y el radio/número de estaciones vecinas deben ser configurables.
- Debe evitarse extrapolar grandes superficies sin estaciones cercanas.

**Polígonos de Thiessen / Voronoi:**

- Útiles para asignar un área de influencia a cada pluviómetro.
- No representan una variación gradual real; deben mostrarse como zonas de influencia, no como una superficie física exacta.

**Kriging:**

- Incorporación futura cuando existan densidad y distribución suficientes de estaciones y se pueda ajustar/validar el variograma.
- No activar automáticamente por ser un método más sofisticado. Debe evaluarse el error mediante validación cruzada.

### Reglas de integridad del mapa de calor

- Utilizar únicamente estaciones con medición válida para el período seleccionado.
- No interpolar una estación cuyo dato sea `MISSING`.
- Mostrar la cantidad de pluviómetros usados y la fecha de actualización.
- Mostrar la distancia a la estación válida más cercana o una capa de cobertura.
- Atenuar o enmascarar zonas fuera del alcance de observaciones.
- Mostrar un aviso cuando haya pocas estaciones o una distribución espacial deficiente.
- No presentar decimales excesivos: la precisión visual no debe superar la precisión de la medición y del método.
- Permitir consultar los puntos fuente que contribuyeron a una celda o región.
- Conservar en metadatos el algoritmo, parámetros, versión y estaciones usadas para producir cada raster.
- No extrapolar fuera del polígono de estudio sin indicarlo.

### Cobertura mínima recomendada

La cantidad de pluviómetros necesaria depende de la extensión, la variabilidad de la lluvia y la distribución espacial. No debe existir una regla universal como “tres estaciones siempre bastan”.

La aplicación debe calcular indicadores de cobertura, por ejemplo:

- Número de estaciones con dato válido.
- Separación media entre estaciones.
- Distancia a la estación más cercana.
- Porcentaje del área dentro del radio máximo de interpolación.
- Distribución espacial (concentración en una zona o vacíos).

Si la red es insuficiente, el mapa debe priorizar los marcadores y las estadísticas por estación en lugar de dibujar un mapa de calor engañoso.

## 5.5. Agregación por zonas

Permitir visualizar estadísticas por:

- Provincia.
- Departamento.
- Municipio o gobierno local, cuando la cartografía y los datos estén disponibles.
- Localidad.
- Establecimiento.
- Cuenca o subcuenca, en una versión posterior.
- Polígonos dibujados o importados por el usuario.

En cada zona mostrar como mínimo:

- Número de pluviómetros con datos válidos.
- Total de estaciones registradas y porcentaje de cobertura.
- Promedio, mediana, mínimo y máximo de precipitación entre estaciones.
- Dispersión (desvío estándar o rango intercuartílico, si el tamaño de muestra lo permite).
- Período evaluado.

**Advertencia estadística:** sumar la precipitación de varios pluviómetros de una zona no representa la lluvia caída sobre esa zona. La estadística por defecto debe utilizar promedio/mediana y describir que resume estaciones, no volumen de agua territorial. Un promedio ponderado por área solo debe agregarse como producto metodológico explícito y documentado.

---

# 6. Historial, análisis y tendencias

## 6.1. Consultas básicas

El usuario podrá consultar la historia de un pluviómetro, un establecimiento, un grupo de estaciones o una zona autorizada.

Filtros:

- Fecha inicial y final.
- Estación o conjunto de estaciones.
- Establecimiento.
- Zona geográfica.
- Estado de validación.
- Tipo de fuente.

Vistas:

- Tabla diaria.
- Calendario mensual con lluvia por día.
- Barras de lluvia diaria.
- Acumulado progresivo del período.
- Comparación de períodos.
- Resumen mensual/anual.

## 6.2. Indicadores mínimos

- Precipitación diaria (mm).
- Acumulado del período (mm).
- Cantidad de días con lluvia registrada.
- Cantidad de días con registro cero.
- Días sin dato.
- Mayor precipitación diaria del período.
- Promedio diario del período (debe aclarar si el denominador son días calendario o días con dato).
- Máxima racha de días consecutivos sin lluvia, solo si la cobertura de registros es suficiente.
- Acumulado mensual, anual y por campaña.

## 6.3. Comparaciones históricas

- Mes actual contra el mismo mes de años anteriores.
- Acumulado de campaña contra campañas previas.
- Período seleccionado contra el mismo período del año anterior.
- Acumulado a la fecha contra mediana histórica del mismo día del año, cuando haya suficiente cantidad de años completos.

La referencia histórica debe indicar el rango de años utilizado, cantidad de años con datos y porcentaje de completitud. No comparar años incompletos sin advertencia.

## 6.4. Tendencias

En la primera versión se implementarán:

- Gráficos de acumulados mensuales y anuales.
- Media móvil configurable.
- Comparación interanual.
- Percentiles históricos (p. ej., P10, P50 y P90) si el tamaño de muestra es adecuado.

En versiones posteriores se podrán incorporar pruebas de tendencia (por ejemplo Mann–Kendall y pendiente de Sen), siempre que se documenten supuestos, datos faltantes, autocorrelación, longitud de serie y significancia. No mostrar una línea de tendencia como evidencia de cambio climático sin un análisis apropiado.

## 6.5. Cálculo de acumulados

Para una estación `s` y un período `P`:

`rainfall_total(s, P) = Σ rainfall_mm(d)`

La suma debe incluir solo mediciones válidas y confirmadas para días pluviométricos dentro del período. El sistema debe mostrar cuántos días tenían medición y cuántos quedaron sin dato.

La aplicación no debe interpretar un día faltante como 0 mm. Si el usuario selecciona un período de 30 días y hay 24 días observados, mostrar, por ejemplo, `Acumulado observado: 82 mm · 24/30 días con dato`, no dar a entender que la cobertura fue completa.

Para un grupo de estaciones:

- Calcular el acumulado individual por estación.
- Resumir esos acumulados mediante media, mediana, mínimo y máximo.
- Mostrar el número de estaciones incluidas.
- No sumar entre estaciones para presentar “lluvia total regional”.

---

# 7. Alertas y notificaciones

Cada usuario debe poder crear reglas de alerta desde una estación, un grupo de estaciones o una zona que tenga permiso para consultar.

## 7.1. Tipos de reglas

- Lluvia diaria mayor o igual a `X mm`.
- Lluvia diaria mayor que `X mm`.
- Acumulado de los últimos `N` días mayor o igual a `X mm`.
- Acumulado mensual o por campaña mayor o igual a `X mm`.
- Precipitación menor o igual a `X mm` en una fecha/ventana, si existe un registro válido. No confundir con falta de medición.
- Ausencia de carga durante `N` días en un pluviómetro esperado, como alerta de calidad/operación, no como alerta meteorológica.

## 7.2. Configuración

Una regla contiene:

- Nombre.
- Estaciones o zona a monitorear.
- Métrica y ventana temporal.
- Operador (`>=`, `>`, `<=`, `<`).
- Umbral en mm.
- Canal de notificación.
- Horario de silencio (opcional).
- Frecuencia máxima y período de enfriamiento para evitar avisos repetidos.
- Fecha de inicio y vencimiento opcional.
- Estado activo/inactivo.

## 7.3. Canales

Prioridad de implementación:

1. Notificación dentro de la aplicación.
2. Push notification web/PWA, con permiso explícito del usuario.
3. Correo electrónico.
4. WhatsApp o SMS mediante proveedor externo, como integración opcional sujeta a costos, credenciales y consentimiento.

No prometer WhatsApp gratuito ni enviar mensajes sin opt-in.

## 7.4. Motor de reglas

- Evaluar una regla cuando se confirma una nueva medición o se recalcula un acumulado afectado.
- Evitar múltiples avisos por el mismo cruce de umbral.
- Guardar el evento disparador, el cálculo utilizado y el resultado de envío.
- Si una medición se corrige, reevaluar la regla y registrar la reevaluación; no borrar la notificación histórica.
- Las reglas territoriales deben identificar qué estaciones contribuyeron al resultado.
- El sistema debe manejar idempotencia para no enviar duplicados por reintentos.

---

# 8. Exportación e informes

## 8.1. Exportación CSV

Permitir descargar las mediciones filtradas respetando los permisos del usuario.

Columnas mínimas:

- `observation_date`
- `rainfall_mm`
- `measurement_status`
- `pluviometer_id`
- `pluviometer_code`
- `pluviometer_name`
- `establishment_name`
- `latitude`
- `longitude`
- `observed_at`
- `recorded_at`
- `source_type`
- `validation_status`
- `comment`

Características:

- UTF-8.
- Encabezados claros.
- Separador configurable o estándar documentado.
- Fechas en formato ISO `YYYY-MM-DD`.
- Decimales con punto para intercambio entre sistemas.
- Valores faltantes vacíos y estado explícito; no convertirlos en cero.
- Incluir filtros aplicados y zona horaria en metadatos o archivo README adjunto.

## 8.2. Informe PDF

El PDF debe ser presentable para compartir con un asesor o equipo de trabajo.

Contenido recomendado:

1. Título del informe y organización/establecimiento.
2. Fecha de generación y período analizado.
3. Mapa con pluviómetros incluidos.
4. Tabla de acumulados por estación.
5. Resumen estadístico de la red.
6. Gráfico diario y acumulado.
7. Comparación histórica cuando corresponda.
8. Indicadores de cobertura y días sin dato.
9. Fuente, metodología y advertencias.

El PDF debe distinguir con claridad mediciones observadas, estimaciones e interpolaciones.

---

# 9. Fuentes externas y datos meteorológicos

Las fuentes externas son complementarias. No deben sobrescribir mediciones manuales ni integrarse silenciosamente en los acumulados observados.

## 9.1. Servicio Meteorológico Nacional (SMN)

Investigar e implementar un adaptador para la API pública del SMN. La documentación consultada describe recursos de georreferenciación de localidades/estaciones e históricos con precipitación asociada a estaciones.

- Documentación Swagger localizada: https://api-test.smn.gob.ar/v1/swagger-ui.html
- OpenAPI referenciado por la documentación: https://api-test.smn.gob.ar/v1/api-docs

**Condición de implementación:** las URLs anteriores corresponden al entorno de prueba publicado en la documentación consultada. Antes de integrarlo en producción, confirmar con el SMN el endpoint productivo, autenticación, límites, disponibilidad, licencia y formato vigente. No desarrollar contra una ruta supuesta.

Cuando esté disponible, importar registros oficiales en una tabla de observaciones externas con su estación, fecha, valor, unidad, identificador de fuente y versión de importación.

## 9.2. NASA GPM IMERG

NASA GPM IMERG ofrece productos globales de precipitación con resolución espacial aproximada de 0,1° (del orden de 10 km) y resolución temporal de 30 minutos, además de productos diarios y mensuales.

- Portal oficial: https://gpm.nasa.gov/data/imerg
- Directorio de productos: https://gpm.nasa.gov/data/directory
- FAQ de GPM: https://gpm.nasa.gov/resources/faq

Uso propuesto:

- Contextualizar eventos regionales y cubrir áreas sin pluviómetros como estimación satelital.
- Comparar patrones espaciales con la red de instrumentos.
- No usarlo como reemplazo de un pluviómetro de campo ni atribuirle precisión local que su resolución no permite.
- Registrar versión del producto, corrida (Early/Late/Final), unidad, timestamp y latencia.

## 9.3. Open-Meteo / ERA5 / ERA5-Land / modelos

La API histórica de Open-Meteo documenta precipitación histórica derivada de reanálisis y modelos, con distintas resoluciones y períodos.

- Documentación: https://open-meteo.com/en/docs/historical-weather-api
- API de archivo: https://archive-api.open-meteo.com/v1/archive

Uso propuesto:

- Comparaciones de contexto histórico y control auxiliar de consistencia.
- No etiquetar estas estimaciones como lecturas de pluviómetro.
- Mantener separado el dataset y sus metadatos.
- Revisar términos de uso, atribución, condiciones comerciales y límites antes de definir el proveedor de producción.

## 9.4. Límites administrativos y cartografía

- API Georef Argentina y descargas GeoJSON: https://www.argentina.gob.ar/georef/descarga-de-la-base-completa
- Referencia de API Georef v2: https://www.argentina.gob.ar/georef/referencia-completa-de-la-api-georef-v-2
- Servicio de capas provinciales IGN: https://ide.ign.gob.ar/geoservicios/rest/services/servicio_fondos/mapserver/0

Para San Luis se debe descargar o consumir la geometría oficial de provincia y departamentos. Preferir almacenar una copia versionada de los polígonos requeridos en PostGIS para evitar que el mapa dependa de un servicio remoto en cada carga.

Cada capa debe conservar fuente, fecha de descarga, versión y sistema de referencia. Para almacenamiento geográfico usar WGS84 (`EPSG:4326`) y para cálculos de distancia/área usar una proyección métrica adecuada a la región, documentando la transformación.

---

# 10. Arquitectura de software

## 10.1. Decisión de arquitectura

Desarrollar inicialmente un **monolito modular**, con API REST y procesamiento geoespacial desacoplado por módulos internos. Evitar microservicios prematuros.

La interfaz web debe ser una PWA responsive. Esta decisión permite una única base de código para escritorio y móvil, instalación en pantalla de inicio y captura offline. Si más adelante se requieren funciones nativas avanzadas o publicación en tiendas, empaquetar la PWA con Capacitor sin reescribir el dominio.

## 10.2. Stack propuesto

| Capa | Tecnología recomendada | Responsabilidad |
|---|---|---|
| Frontend | React + TypeScript + Vite | Interfaz de usuario. |
| UI | Tailwind CSS + componentes accesibles | Diseño responsive y consistente. |
| Estado / datos | TanStack Query | Caché, sincronización y estados de carga. |
| Formularios | React Hook Form + Zod | Validación de formularios. |
| PWA / offline | Workbox o plugin PWA de Vite + IndexedDB | Cache de aplicación y cola offline. |
| Mapa | MapLibre GL JS | Capas, puntos, clusters, polígonos y raster. |
| Gráficos | Apache ECharts o Recharts | Series temporales y comparaciones. |
| Backend | Python + FastAPI | API y reglas de negocio. |
| ORM / migraciones | SQLAlchemy + Alembic | Persistencia y evolución de esquema. |
| Base de datos | PostgreSQL + PostGIS | Datos transaccionales y geoespaciales. |
| Raster / geoprocesamiento | GDAL + Rasterio + NumPy / SciPy | Interpolación y superficies de lluvia. |
| Tareas programadas | APScheduler al inicio; Celery/RQ + Redis si escala | Alertas, importaciones y generación de informes. |
| Archivos | Almacenamiento compatible con S3 | Fotografías y documentos exportados. |
| PDF | Playwright HTML-to-PDF o ReportLab | Informes reproducibles. |
| Despliegue | Docker + proveedor cloud | Entornos reproducibles. |
| Monitoreo | Logs estructurados + Sentry / OpenTelemetry | Errores, rendimiento y trazabilidad. |

Las tecnologías son una propuesta de referencia. Se pueden reemplazar por equivalentes siempre que se mantengan los requisitos de trazabilidad, geografía, seguridad, operación offline y portabilidad.

## 10.3. Diagrama lógico

```mermaid
flowchart TB
    U[Productor / asesor / administrador] --> PWA[WebApp PWA React]
    PWA --> API[API FastAPI]
    PWA <--> IDB[IndexedDB: cola offline]
    API --> AUTH[Autenticación y permisos]
    API --> DB[(PostgreSQL + PostGIS)]
    API --> OBJ[Almacenamiento de archivos]
    API --> JOB[Procesos en segundo plano]
    JOB --> DB
    JOB --> RASTER[Procesamiento raster / IDW]
    JOB --> ALERT[Motor de alertas]
    JOB --> EXT[Adaptadores SMN / NASA / Open-Meteo]
    RASTER --> OBJ
    ALERT --> PUSH[Push / Email / proveedor externo]
    DB --> API
```

## 10.4. Módulos backend

- `identity`: usuarios, organizaciones, roles y sesiones.
- `territory`: provincias, departamentos, localidades y zonas personalizadas.
- `establishments`: establecimientos y permisos.
- `gauges`: pluviómetros, ubicación, configuración e historial de estado.
- `observations`: mediciones, validación, correcciones y auditoría.
- `spatial`: clusters, consultas geográficas, estadísticas zonales e interpolaciones.
- `analytics`: acumulados, comparaciones y series temporales.
- `alerts`: reglas, evaluación, eventos y canales de entrega.
- `exports`: CSV y PDF.
- `integrations`: SMN, IMERG, Open-Meteo y otras fuentes.
- `sync`: operaciones offline, idempotencia y resolución de conflictos.
- `audit`: bitácora de acciones sensibles.

---

# 11. Modelo de datos

La base de datos debe ser relacional, con claves UUID, integridad referencial, timestamps en UTC y fechas pluviométricas interpretadas en la zona horaria de la estación. El almacenamiento espacial debe utilizar PostGIS.

## 11.1. Entidades principales

### `users`

- `id UUID PK`
- `email CITEXT UNIQUE`
- `display_name`
- `password_hash` o referencia al proveedor de identidad
- `timezone`
- `locale`
- `created_at`
- `updated_at`
- `status`

### `organizations`

- `id UUID PK`
- `name`
- `slug UNIQUE`
- `created_at`

### `organization_members`

- `organization_id FK`
- `user_id FK`
- `role`
- `status`
- `created_at`
- PK compuesta (`organization_id`, `user_id`)

### `establishments`

- `id UUID PK`
- `owner_user_id FK NULL`
- `organization_id FK NULL`
- `name`
- `description NULL`
- `territory_id FK NULL`
- `location GEOGRAPHY(Point, 4326) NULL`
- `created_at`
- `updated_at`

### `establishment_members`

- `establishment_id FK`
- `user_id FK`
- `role`
- `created_at`
- PK compuesta (`establishment_id`, `user_id`)

### `gauges`

- `id UUID PK`
- `establishment_id FK`
- `owner_user_id FK NULL`
- `code`
- `name`
- `gauge_type`
- `manufacturer NULL`
- `model NULL`
- `resolution_mm NULL`
- `location GEOGRAPHY(Point, 4326)`
- `elevation_m NULL`
- `installed_at DATE NULL`
- `decommissioned_at DATE NULL`
- `status`
- `visibility`
- `day_boundary_local TIME`
- `timezone`
- `created_at`
- `updated_at`
- UNIQUE (`establishment_id`, `code`)

### `rain_observations`

Representa la versión vigente de la medición para facilitar consultas rápidas.

- `id UUID PK`
- `gauge_id FK`
- `observation_date DATE`
- `rainfall_mm NUMERIC(8,2)`
- `measurement_status`
- `observed_at TIMESTAMPTZ NULL`
- `recorded_at TIMESTAMPTZ`
- `recorded_by_user_id FK`
- `source_type` (`MANUAL`, `IOT`, `OFFICIAL_IMPORT`, `OTHER`)
- `source_reference NULL`
- `validation_status`
- `comment NULL`
- `photo_object_key NULL`
- `client_operation_id UUID NULL`
- `created_at`
- `updated_at`
- UNIQUE (`gauge_id`, `observation_date`) para la versión vigente.

### `observation_revisions`

Historial inmutable de cada alta, corrección o invalidación.

- `id UUID PK`
- `observation_id FK`
- `revision_number INT`
- `previous_payload JSONB NULL`
- `new_payload JSONB`
- `reason TEXT`
- `changed_by_user_id FK`
- `changed_at TIMESTAMPTZ`
- UNIQUE (`observation_id`, `revision_number`)

### `territories`

- `id UUID PK`
- `name`
- `territory_type` (`PROVINCE`, `DEPARTMENT`, `MUNICIPALITY`, `LOCALITY`, `CUSTOM_ZONE`, `BASIN`)
- `parent_id FK NULL`
- `official_code NULL`
- `boundary GEOMETRY(MultiPolygon, 4326)`
- `source_name`
- `source_version`
- `source_date`

### `custom_zones`

- `id UUID PK`
- `owner_user_id FK NULL`
- `organization_id FK NULL`
- `name`
- `boundary GEOMETRY(MultiPolygon, 4326)`
- `visibility`
- `created_at`

### `alert_rules`

- `id UUID PK`
- `owner_user_id FK`
- `name`
- `scope_type` (`GAUGE`, `ESTABLISHMENT`, `ZONE`)
- `scope_id UUID`
- `metric`
- `window_days INT NULL`
- `operator`
- `threshold_mm NUMERIC(8,2)`
- `channel_config JSONB`
- `quiet_hours JSONB NULL`
- `cooldown_minutes INT`
- `active BOOLEAN`
- `starts_at TIMESTAMPTZ NULL`
- `expires_at TIMESTAMPTZ NULL`
- `created_at`

### `alert_events`

- `id UUID PK`
- `alert_rule_id FK`
- `trigger_key TEXT UNIQUE`
- `calculated_value NUMERIC(10,2)`
- `threshold_value NUMERIC(10,2)`
- `evaluation_payload JSONB`
- `status`
- `triggered_at TIMESTAMPTZ`

### `notification_deliveries`

- `id UUID PK`
- `alert_event_id FK`
- `channel`
- `destination_reference`
- `provider_message_id NULL`
- `status`
- `attempt_count`
- `sent_at NULL`
- `last_error NULL`

### `external_observations`

- `id UUID PK`
- `source_provider`
- `source_station_id NULL`
- `source_product NULL`
- `location GEOGRAPHY(Point, 4326) NULL`
- `observation_start TIMESTAMPTZ`
- `observation_end TIMESTAMPTZ`
- `rainfall_mm NUMERIC(10,3)`
- `data_kind` (`GAUGE_OBSERVED`, `SATELLITE_ESTIMATE`, `MODEL_REANALYSIS`, `RADAR_ESTIMATE`)
- `source_version NULL`
- `quality_flag NULL`
- `raw_metadata JSONB`
- `imported_at TIMESTAMPTZ`

### `spatial_products`

- `id UUID PK`
- `product_type` (`IDW_RASTER`, `THIESSEN_POLYGONS`, `KRIGING_RASTER`, `ZONE_SUMMARY`)
- `period_start DATE`
- `period_end DATE`
- `method_name`
- `method_parameters JSONB`
- `input_gauge_ids UUID[]`
- `input_observation_hash TEXT`
- `coverage_metadata JSONB`
- `raster_object_key NULL`
- `created_at`
- `algorithm_version`

### `audit_logs`

- `id UUID PK`
- `actor_user_id FK NULL`
- `action`
- `entity_type`
- `entity_id UUID`
- `before_data JSONB NULL`
- `after_data JSONB NULL`
- `ip_hash NULL`
- `created_at`

## 11.2. Retención histórica

El requisito funcional es **no borrar automáticamente registros pluviométricos por antigüedad**.

Para sostenerlo:

- No implementar políticas de expiración sobre mediciones ni revisiones.
- Particionar `rain_observations` por año o mes cuando el volumen lo justifique.
- Mantener índices adecuados por `gauge_id`, `observation_date`, estado y ubicación.
- Conservar revisiones y auditoría según política de gobernanza.
- Ejecutar backups automatizados, cifrados y con pruebas periódicas de restauración.
- Documentar que “historial ilimitado” significa retención lógica sin vencimiento automático, no capacidad física infinita: el almacenamiento, copias y costos deben dimensionarse y monitorearse.
- Las solicitudes de eliminación por privacidad o normativa deben tener un procedimiento de gobernanza independiente y no convertirse en limpieza automática por antigüedad.

## 11.3. Índices recomendados

- `rain_observations(gauge_id, observation_date DESC)`.
- `rain_observations(observation_date)`.
- `rain_observations(measurement_status, validation_status)`.
- Índice GiST en `gauges.location`.
- Índice GiST en `territories.boundary`.
- `alert_rules(owner_user_id, active)`.
- `external_observations(source_provider, observation_start)`.
- Restricciones únicas para idempotencia de sincronización.

---

# 12. API REST propuesta

Prefijo inicial: `/api/v1`.

## 12.1. Autenticación

- `POST /auth/register`
- `POST /auth/login`
- `POST /auth/refresh`
- `POST /auth/logout`
- `GET /me`

Implementar proveedor de identidad seguro o autenticación propia con contraseñas hasheadas mediante algoritmo vigente, rotación/expiración de refresh tokens y protección contra fuerza bruta.

## 12.2. Establecimientos y pluviómetros

- `GET /establishments`
- `POST /establishments`
- `GET /establishments/{id}`
- `PATCH /establishments/{id}`
- `GET /gauges`
- `POST /gauges`
- `GET /gauges/{id}`
- `PATCH /gauges/{id}`
- `GET /gauges/{id}/observations`
- `GET /gauges/nearby?lat=&lon=&radius_m=`

## 12.3. Mediciones

- `POST /observations`
- `POST /observations/bulk`
- `GET /observations/{id}`
- `PATCH /observations/{id}`
- `POST /observations/{id}/corrections`
- `POST /observations/{id}/validate`
- `POST /observations/{id}/reject`

Toda operación de alta o corrección debe incluir clave idempotente cuando pueda originarse desde una cola offline.

Ejemplo de carga:

```json
{
  "gauge_id": "UUID",
  "observation_date": "2026-12-01",
  "rainfall_mm": 18.5,
  "measurement_status": "RECORDED_RAIN",
  "observed_at": "2026-12-01T07:10:00-03:00",
  "source_type": "MANUAL",
  "comment": "Lectura de la mañana",
  "client_operation_id": "UUID"
}
```

Ejemplo de día sin lluvia:

```json
{
  "gauge_id": "UUID",
  "observation_date": "2026-12-02",
  "rainfall_mm": 0,
  "measurement_status": "RECORDED_ZERO",
  "source_type": "MANUAL",
  "client_operation_id": "UUID"
}
```

Un día sin medición no debe enviarse como una medición de `0`; debe permanecer ausente o representarse con un estado `MISSING` en una consulta de calendario, sin insertar falsamente una lectura observada.

## 12.4. Analítica

- `GET /analytics/gauge/{id}/summary?from=&to=`
- `GET /analytics/gauge/{id}/daily?from=&to=`
- `GET /analytics/establishment/{id}/summary?from=&to=`
- `GET /analytics/territory/{id}/summary?from=&to=`
- `GET /analytics/compare?gauge_ids=&from=&to=`

## 12.5. Mapa y productos espaciales

- `GET /map/gauges?bbox=&from=&to=&metric=`
- `GET /map/territories?type=`
- `GET /map/zone-summary?territory_id=&from=&to=`
- `POST /spatial-products/interpolate`
- `GET /spatial-products/{id}`
- `GET /spatial-products/{id}/raster`

La consulta de marcadores debe soportar bounding box, paginación, clustering del lado servidor cuando sea necesario y filtros por permisos.

## 12.6. Alertas

- `GET /alerts/rules`
- `POST /alerts/rules`
- `PATCH /alerts/rules/{id}`
- `DELETE /alerts/rules/{id}` (desactivar o archivar, no borrar eventos históricos)
- `GET /alerts/events`
- `POST /alerts/test-delivery`

## 12.7. Exportaciones

- `POST /exports/csv`
- `POST /exports/pdf`
- `GET /exports/{id}/status`
- `GET /exports/{id}/download`

Para consultas grandes, la exportación debe ejecutarse en segundo plano, mostrar estado y proporcionar un enlace temporal de descarga protegido por autorización.

---

# 13. Funcionamiento offline y sincronización

La carga en zonas rurales puede ocurrir con conectividad débil o inexistente. La PWA debe permitir guardar mediciones localmente y sincronizarlas cuando vuelva la conexión.

## 13.1. Comportamiento offline

- La aplicación ya abierta debe permitir registrar una medición sin conexión.
- Guardar operaciones pendientes en IndexedDB.
- Cada operación tendrá `client_operation_id` UUID.
- Mostrar estado `Pendiente de sincronización` hasta confirmar con el servidor.
- No mostrar la operación como sincronizada si solo está guardada localmente.
- Reintentar con backoff exponencial y límite razonable.
- Mostrar conflictos y permitir resolverlos sin descartar datos silenciosamente.

## 13.2. Conflictos

Si otro usuario ya cargó una medición para el mismo pluviómetro y fecha:

- No sobrescribir silenciosamente.
- Mostrar el registro existente y el nuevo valor.
- Permitir descartar el duplicado, proponer corrección o enviar a revisión, según permisos.
- Registrar quién tomó la decisión.

## 13.3. Seguridad del almacenamiento local

- No persistir contraseñas.
- Proteger datos locales sensibles en la medida que permita la plataforma.
- Borrar tokens al cerrar sesión o revocar acceso.
- Informar que los datos offline de un dispositivo compartido pueden quedar visibles para quien tenga acceso al equipo.

---

# 14. Seguridad, privacidad y calidad

## 14.1. Seguridad

- HTTPS obligatorio.
- Control de acceso por recurso, no solo por pantalla.
- Aislamiento por organización/propietario en cada consulta.
- Protección contra IDOR: conocer un UUID no debe otorgar acceso.
- Validación de archivos, límites de tamaño y escaneo de contenido cuando corresponda.
- Límites de frecuencia para endpoints sensibles.
- Sanitización de comentarios y metadatos.
- Gestión de secretos mediante variables seguras o secret manager.
- Backups cifrados y acceso restringido.
- Logs sin contraseñas, tokens ni datos personales innecesarios.

## 14.2. Privacidad

- Solicitar consentimiento explícito para publicar ubicación o mediciones.
- Permitir retirar la publicación sin eliminar el historial privado.
- No mostrar coordenadas exactas de estaciones privadas.
- Documentar finalidad, acceso, exportación y conservación de datos.
- Definir condiciones de servicio y política de privacidad antes del lanzamiento público.

## 14.3. Calidad de datos

Validaciones automáticas:

- Valor numérico y no negativo.
- Unidad conocida y convertida a mm.
- Fecha coherente con el calendario y la configuración de la estación.
- Duplicado por estación/día.
- Lectura extrema: advertencia, no eliminación automática.
- Ubicación dentro del área esperada: advertencia si la estación está fuera de la región de trabajo.
- Fuente y usuario de carga registrados.
- Coherencia entre `measurement_status` y `rainfall_mm`.

Ejemplos de coherencia:

- `RECORDED_ZERO` exige `rainfall_mm = 0`.
- `RECORDED_RAIN` exige `rainfall_mm > 0`.
- `MISSING` no representa una observación numérica y no debe computar como cero.
- `REJECTED` no participa de los indicadores por defecto.

---

# 15. Requisitos no funcionales

| Categoría | Requisito objetivo inicial |
|---|---|
| Rendimiento | Inicio y navegación principal fluidos en teléfonos de gama media. |
| API | Objetivo p95 menor a 500 ms para consultas simples bajo carga normal, excluyendo exportaciones y cálculos raster. |
| Mapa | Cargar puntos dentro del área visible mediante bbox; no descargar toda la provincia en cada movimiento. |
| Disponibilidad | Objetivo inicial 99,5 % mensual, sujeto a infraestructura contratada. |
| Escalabilidad | Soportar múltiples organizaciones y crecimiento de cientos a decenas de miles de estaciones. |
| Historial | Sin purga automática de mediciones por antigüedad. |
| Recuperación | Backups automáticos y pruebas documentadas de restauración. Definir RPO/RTO con el operador antes de producción. |
| Compatibilidad | Últimas versiones estables de Chrome, Edge, Firefox y Safari móvil compatibles. |
| Accesibilidad | Contraste, teclado, labels, foco visible y objetivos táctiles adecuados. |
| Observabilidad | Logs estructurados, métricas de API, errores y latencia de procesos. |
| Portabilidad | Docker y migraciones versionadas; no atar reglas de negocio a un proveedor cloud. |

---

# 16. Diseño visual y lenguaje

La aplicación debe transmitir confianza, claridad y utilidad agronómica. Evitar estética de aplicación meteorológica de consumo si perjudica la lectura de datos.

## 16.1. Paleta conceptual

- Azul: agua, precipitación y capas meteorológicas.
- Verde: estado correcto, vegetación o condiciones favorables, sin usarlo como única señal.
- Amarillo/naranja: advertencia o rango intermedio.
- Rojo: umbral crítico o evento extremo.
- Grises: topografía, datos secundarios y límites.

Los colores del mapa deben ser secuenciales y perceptualmente ordenados, con leyenda numérica en mm. Evitar usar colores tipo “semáforo” para una variable continua si inducen a confundir categorías con valores.

## 16.2. Lenguaje de interfaz

Usar expresiones directas:

- `Registrar lluvia`
- `Lluvia acumulada`
- `Última lectura`
- `Sin medición`
- `0 mm registrados`
- `Estaciones incluidas`
- `Cobertura de datos`
- `Mapa estimado por interpolación IDW`

Evitar presentar “No llovió” cuando el sistema solo sabe que no se cargó una lectura.

---

# 17. Integración futura con ROTARRETA

Este módulo debe poder funcionar como producto independiente y, a la vez, convertirse en una fuente de información pluviométrica para ROTARRETA.

## 17.1. Casos de integración

- Asociar cada pluviómetro a un establecimiento y, opcionalmente, a uno o varios lotes cercanos.
- Consultar lluvia acumulada por lote y períodos agronómicos.
- Exponer series temporales a los módulos de planificación de cultivos.
- Aportar precipitación observada y estimada al visor 3D/hidrológico.
- Contrastar lluvia local con escurrimiento modelado, sin confundir precipitación con agua infiltrada o escurrida.

## 17.2. Contrato de datos para ROTARRETA

La integración debe devolver, como mínimo:

- Identificador de estación.
- Coordenadas y precisión de ubicación autorizada.
- Fecha/intervalo de observación.
- Precipitación en mm.
- Tipo de dato: observado, satelital o reanálisis.
- Estado de validación.
- Fuente y versión.
- Cobertura del período y días faltantes.

El motor agronómico debe poder elegir explícitamente si usa medición local, promedio de estaciones cercanas o estimación externa. Nunca debe recibir un único valor sin metadatos de fuente y calidad.

---

# 18. Plan de desarrollo por fases

## Fase 0 — Descubrimiento y validación

- Entrevistar productores y asesores de San Luis.
- Identificar cómo leen los pluviómetros: horario, unidad, frecuencia y forma actual de registro.
- Relevar qué redes existentes pueden compartir datos.
- Definir política de propiedad y publicación.
- Confirmar acceso productivo y condiciones de la API del SMN.
- Obtener polígonos territoriales oficiales.
- Probar el flujo de carga con usuarios de distinta experiencia tecnológica.

**Entregable:** decisiones funcionales cerradas, prototipo navegable y diccionario de datos.

## Fase 1 — MVP de registro e historial

- Login y recuperación de cuenta.
- Establecimientos y pluviómetros.
- Geolocalización manual/GPS.
- Carga diaria y cero explícito.
- Tabla histórica y calendario.
- Edición con auditoría.
- Exportación CSV.
- PWA responsive.
- Registro offline y sincronización básica.

**Criterio de salida:** un productor puede crear una estación, cargar y consultar mediciones de distintos días, incluso después de recuperar conexión.

## Fase 2 — Mapa regional

- Mapa de San Luis.
- Límites oficiales y localidades.
- Marcadores individuales y clusters.
- Filtros por fecha y tipo de estación.
- Ficha de pluviómetro.
- Resumen por departamento y zona.
- Capa de cobertura y cantidad de estaciones válidas.

**Criterio de salida:** un usuario puede identificar las estaciones visibles, consultar el valor y el período sin confundir estaciones sin dato con estaciones en cero.

## Fase 3 — Analítica, reportes y alertas

- Acumulados por ventanas temporales.
- Gráficos comparativos.
- Indicadores de calidad y cobertura.
- Exportación PDF.
- Alertas internas, push y correo.
- Historial de notificaciones.

**Criterio de salida:** los umbrales configurados disparan notificaciones una sola vez por cruce y dejan trazabilidad.

## Fase 4 — Interpolación y fuentes externas

- Raster IDW.
- Polígonos Thiessen como capa opcional.
- Cobertura y límites de interpolación.
- Adaptador de datos SMN, si las condiciones de acceso lo permiten.
- Integración de IMERG como estimación independiente.
- Comparación observación vs estimación.

**Criterio de salida:** cada mapa estimado indica algoritmo, fuentes, período, estaciones de entrada y cobertura.

## Fase 5 — Integración con ROTARRETA y expansión

- API de consulta para lotes.
- Asociación a cuencas y lotes.
- API para visor 3D/hidrológico.
- Nuevas provincias y redes colaborativas.
- Conexión IoT y estaciones automáticas.
- Aplicación nativa empaquetada, si la adopción lo justifica.

---

# 19. Criterios de aceptación del MVP

El desarrollo no se considerará terminado por el solo hecho de que la interfaz se vea correctamente. Deben cumplirse estos escenarios:

1. Un usuario puede registrarse e iniciar sesión.
2. Puede crear un establecimiento y un pluviómetro con coordenadas válidas.
3. Puede cargar 12,4 mm para una fecha y consultar el mismo valor posteriormente.
4. Puede registrar 0 mm y el sistema lo distingue de un día sin lectura.
5. Si no carga un día, el acumulado no incorpora cero ficticio y muestra la cobertura.
6. No puede consultar datos privados de otro usuario mediante modificación de una URL o UUID.
7. Si dos usuarios intentan cargar el mismo pluviómetro y día, el sistema detecta el conflicto.
8. Una corrección preserva el valor original, el nuevo valor, el motivo, el usuario y la fecha de cambio.
9. El histórico permite filtrar por estación y período y exportar CSV con fechas y unidades correctas.
10. El mapa muestra únicamente estaciones para las que el usuario tiene acceso o que son públicas.
11. En móvil, la carga puede realizarse con conectividad intermitente y sincronizarse luego sin duplicarse.
12. Los acumulados por red indican cantidad de estaciones y no suman lluvia entre estaciones como si fuera volumen regional.
13. Un mapa de calor, cuando se implemente, identifica su método y estaciones fuente y se desactiva o advierte ante cobertura insuficiente.
14. Una alerta por umbral deja evento y registro de entrega, y no se repite indefinidamente por el mismo cruce.
15. El PDF y CSV contienen período, unidades, filtros y procedencia de los datos.
16. Los registros antiguos no se eliminan por políticas automáticas de retención.

---

# 20. Plan de pruebas

## 20.1. Pruebas unitarias

- Conversión y validación de unidades.
- Cálculo de acumulados.
- Diferencia entre cero y faltante.
- Límites y comparadores del motor de alertas.
- Control de permisos por propietario y organización.
- Cálculo de cobertura temporal.
- Generación de IDs idempotentes.

## 20.2. Pruebas de integración

- API y PostGIS.
- Alta/corrección de mediciones y auditoría.
- Sincronización offline con duplicados.
- Exportación CSV y PDF.
- Entrega de notificaciones.
- Importación de fuentes externas con unidades y timestamps.

## 20.3. Pruebas geoespaciales

- Coordenadas fuera de rango.
- Marcadores duplicados o muy próximos.
- Puntos sobre límites provinciales.
- Polígonos inválidos.
- Interpolación con red densa, dispersa y muy escasa.
- Detección de vacíos espaciales.
- Reproyección para medir distancias y áreas.

## 20.4. Pruebas de campo

Realizar un piloto con productores de al menos tres contextos:

- Usuario que solo registra un pluviómetro.
- Establecimiento con varios pluviómetros.
- Grupo de productores que comparte mediciones regionales.

Medir tasa de errores de carga, tiempo para registrar una lectura, cantidad de días sin dato, facilidad de interpretación del mapa y utilidad de las alertas.

---

# 21. Riesgos y decisiones que deben validarse

| Riesgo | Impacto | Mitigación |
|---|---|---|
| Poca densidad de pluviómetros | Mapa de calor engañoso | Mostrar cobertura y limitar interpolación. |
| Diferentes horarios de lectura | Acumulados no comparables | Configuración por estación y fecha pluviométrica explícita. |
| Días faltantes tratados como cero | Sesgo en estadísticas | Estados separados y tests obligatorios. |
| Duplicados o correcciones invisibles | Pérdida de confianza | Claves únicas, revisiones inmutables y auditoría. |
| Ubicación de campos expuesta | Riesgo de privacidad | Visibilidad privada por defecto y coordenadas aproximadas en público. |
| Dependencia de API externa | Interrupciones o cambios | Adaptadores, caché, importación desacoplada y monitoreo. |
| Diferencias entre mediciones y satélite/modelo | Comparaciones erróneas | Separación de tipos de datos y metadatos visibles. |
| Baja conectividad rural | Pérdida de cargas | PWA offline, cola persistente e idempotencia. |
| Costos de almacenamiento histórico | Aumento operativo | Particionado, monitoreo y planificación de backups sin purgar registros. |
| Uso incorrecto de promedios regionales | Mala interpretación | Mostrar n de estaciones, cobertura y metodología. |

## 21.1. Decisiones pendientes para el piloto

Estas decisiones no bloquean la arquitectura, pero deben resolverse con productores antes de cerrar el diseño de interfaz:

- ¿El día pluviométrico habitual será calendario o lectura matutina (por ejemplo 07:00)?
- ¿Qué nivel de precisión tienen los pluviómetros de uso común en la zona: 0,2 mm, 1 mm u otro?
- ¿Las mediciones serán privadas por defecto o se invitará a compartirlas en la red regional?
- ¿Qué departamentos/localidades se priorizarán en el piloto de San Luis?
- ¿Qué canales de alerta son realmente útiles y accesibles para los productores?
- ¿Qué formato de campaña agrícola necesitan: año calendario, campaña gruesa/fina o rango personalizado?
- ¿Qué reglas se utilizarán para validar lecturas extremas sin descartar eventos reales?

---

# 22. Instrucciones para el equipo de desarrollo o agente de programación

1. Leer esta especificación completa antes de generar código.
2. No construir toda la plataforma en una sola entrega. Seguir las fases y validar cada una.
3. Empezar por el modelo de datos, autenticación, permisos, pluviómetros y mediciones.
4. Implementar pruebas para la diferencia entre `0 mm` y `sin dato` antes de construir los gráficos.
5. Implementar auditoría de correcciones desde el primer MVP; no agregarla al final.
6. Mantener los datos observados separados de los datos externos estimados.
7. No crear un mapa de calor hasta que estén implementados la cobertura, el método de interpolación y las advertencias.
8. No usar datos ficticios como si fueran datos reales. Los datos de demostración deben estar marcados como `DEMO`.
9. No hardcodear departamentos, coordenadas, estaciones o claves de API en los componentes frontend.
10. Mantener secretos y credenciales fuera del repositorio.
11. Crear migraciones de base de datos versionadas y un archivo `.env.example`.
12. Entregar README con instalación local, ejecución, tests, variables de entorno, estructura del proyecto y procedimiento de despliegue.
13. Proporcionar un conjunto pequeño de datos sintéticos para pruebas automatizadas, con identificación explícita de que son datos de prueba.
14. Documentar toda fórmula espacial o temporal, sus unidades y limitaciones.
15. Antes de producción, ejecutar pruebas de permisos, sincronización offline, restauración de backups y calidad de los informes.

## 22.1. Primera entrega de código esperada

La primera entrega implementable debe incluir:

- Repositorio con frontend React/TypeScript y backend FastAPI.
- Docker Compose para desarrollo local con PostgreSQL/PostGIS.
- Migraciones iniciales.
- Registro/login.
- Alta de establecimiento y pluviómetro.
- Formulario móvil de carga diaria.
- Distinción funcional entre lluvia cero y día faltante.
- Tabla histórica por estación.
- Pruebas automáticas de reglas críticas.
- README y `.env.example`.

No incluir todavía interpolación, integración satelital ni un motor complejo de alertas. Es preferible cerrar primero una base de datos de mediciones confiable.

---

# 23. Referencias técnicas y fuentes

Las siguientes referencias fueron consultadas para orientar la arquitectura. Verificar vigencia, términos de uso, autenticación y disponibilidad productiva durante la implementación.

1. **Servicio Meteorológico Nacional (SMN), API para datos del público:** https://api-test.smn.gob.ar/v1/swagger-ui.html  
   La documentación localizada describe recursos de históricos con precipitación por estación, georreferenciación, reportes meteorológicos y pronóstico. El entorno de prueba no debe asumirse como endpoint de producción.
2. **NASA Global Precipitation Measurement — IMERG:** https://gpm.nasa.gov/data/imerg  
   Productos de precipitación mult satélite con datos de 30 minutos, diarios y mensuales.
3. **NASA GPM — Directorio de datos:** https://gpm.nasa.gov/data/directory  
   Versiones, latencias, resoluciones y formatos de los productos IMERG.
4. **NASA GPM — FAQ:** https://gpm.nasa.gov/resources/faq  
   Describe la resolución aproximada de 0,1° y 30 minutos de IMERG.
5. **Open-Meteo — Historical Weather API:** https://open-meteo.com/en/docs/historical-weather-api  
   Documentación de precipitación histórica basada en reanálisis/modelos y sus resoluciones.
6. **Argentina — descarga completa de Georef:** https://www.argentina.gob.ar/georef/descarga-de-la-base-completa  
   Descargas de provincias, departamentos, municipios y localidades en GeoJSON y otros formatos.
7. **Argentina — referencia API Georef v2:** https://www.argentina.gob.ar/georef/referencia-completa-de-la-api-georef-v-2  
   Recursos y documentación de la API geográfica nacional.
8. **IGN — capa provincial:** https://ide.ign.gob.ar/geoservicios/rest/services/servicio_fondos/mapserver/0  
   Servicio de entidades provinciales en formatos de consulta geográfica.

---

# 24. Resultado esperado

Al finalizar las primeras fases, un productor de San Luis deberá poder abrir la aplicación desde su celular, registrar en segundos la lluvia de uno o varios pluviómetros, consultar su historial sin perder registros anteriores, localizar estaciones en un mapa provincial, comparar acumulados y recibir avisos cuando se cumplan umbrales definidos.

La red regional deberá evolucionar de forma gradual: primero consolidar observaciones confiables; después sumar analítica y visualización espacial; finalmente incorporar estimaciones satelitales, interpolación avanzada e integración con el motor agronómico y el visor 3D de ROTARRETA.

**Prioridad absoluta: calidad, trazabilidad y cobertura de los datos antes que complejidad visual.**
