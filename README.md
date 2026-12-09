# Modelado matemático para la predicción de temperatura del aire a corto plazo en el sector del Parque Bicentenario, Quito

**Escuela Politécnica Nacional (EPN)** · **Métodos Numéricos**  
**Área de estudio:** sector del Parque Bicentenario, Quito, Ecuador  
**Estación meteorológica de referencia:** Quito / Mariscal Sucre (84071)  
**Horizontes de predicción:** 1, 3 y 5 horas  
**Métodos principales:** mínimos cuadrados multivariable y eliminación gaussiana con pivoteo parcial  
**Estado:** proyecto en desarrollo — construcción de ecuaciones normales implementada  
**Última actualización documental:** diciembre de 2026

> **Alcance del proyecto:** Se busca desarrollar un modelo matemático capaz de estimar la temperatura del aire para la ubicación meteorológica de referencia. Por el momento, no se ha comprobado que las estimaciones sean igualmente representativas para todo el Parque Bicentenario, la parroquia La Concepción o el Distrito Metropolitano de Quito.

---

## 1. Descripción del proyecto

El presente proyecto tiene como finalidad desarrollar un modelo matemático que permita predecir la temperatura del aire a corto plazo en el sector del Parque Bicentenario, al norte de Quito, mediante la aplicación de los métodos numéricos estudiados en clase.

Para ello, se utilizaron ocho años de registros meteorológicos horarios asociados a la estación histórica Quito / Mariscal Sucre, obtenidos mediante Meteostat. El conjunto de datos comprende desde el **12 de noviembre de 2018 hasta el 11 de noviembre de 2026**, con un total de **70.128 registros horarios**.

Durante el primer bimestre, el trabajo se centró en el análisis de las variables meteorológicas, la identificación de información faltante y la reconstrucción del dataset mediante métodos numéricos y fuentes meteorológicas complementarias.

En el segundo bimestre, se inició la implementación de un modelo lineal multivariable mediante mínimos cuadrados. Para ello, se prepararon los registros meteorológicos, se construyeron las funciones matemáticas necesarias y se implementó un procedimiento que permite obtener las ecuaciones normales correspondientes al ajuste.

**Actualmente, el programa permite generar y mostrar un sistema de nueve ecuaciones normales para el horizonte de tres horas.** La siguiente fase consiste en resolver este sistema mediante eliminación gaussiana con pivoteo parcial, para posteriormente evaluar las predicciones.

## 2. Objetivos

### Objetivo general

Desarrollar un modelo matemático que permita estimar la temperatura del aire a 1, 3 y 5 horas de anticipación, mediante la aplicación de métodos numéricos sobre registros meteorológicos históricos de la estación de referencia Mariscal Sucre.

### Objetivos específicos

- Analizar las variables meteorológicas disponibles y seleccionar aquellas que se utilizarán en el modelo.
- Reconstruir los registros faltantes del dataset, conservando la información original disponible.
- Preparar los registros meteorológicos y construir matrices de entrada y vectores de temperaturas futuras.
- Implementar la función lineal multivariable y el método de mínimos cuadrados para obtener las ecuaciones normales.
- Resolver los sistemas de ecuaciones mediante eliminación gaussiana con pivoteo parcial.
- Evaluar las predicciones para los horizontes de 1, 3 y 5 horas, mediante métricas de error.

## 3. Datos meteorológicos utilizados

### 3.1. Estación de referencia

| Característica | Información |
|---|---|
| Estación | Quito / Mariscal Sucre |
| Identificador Meteostat / WMO | 84071 |
| Latitud de referencia | -0.1500 |
| Longitud de referencia | -78.4833 |
| Elevación de referencia | 2811 m s. n. m. |
| Período de estudio | 12/11/2018 – 11/11/2026 |
| Cantidad de registros | 70.128 |
| Frecuencia | Horaria |
| Zona horaria de trabajo | UTC |

La estación histórica corresponde al sector donde anteriormente funcionaba el aeropuerto Mariscal Sucre y que actualmente forma parte del entorno del Parque Bicentenario.

Es importante mencionar que utilizar la ubicación histórica de una estación como referencia no implica que exista un sensor activo en ese mismo lugar durante todo el período estudiado. Asimismo, los registros complementados mediante productos atmosféricos no deben confundirse con mediciones instrumentales directas.

### 3.2. Variables seleccionadas

Para el desarrollo del modelo se seleccionaron las siguientes variables:

| Variable | Descripción | Unidad |
|---|---|---|
| `temp` | Temperatura del aire | °C |
| `rhum` | Humedad relativa | % |
| `wspd` | Rapidez del viento | km/h |
| `wdir` | Dirección del viento | Grados |
| `pres` | Presión atmosférica | hPa |
| `cldc` | Nubosidad | Octas |
| `prcp` | Precipitación | mm |

La variable que se desea predecir es la temperatura del aire en un instante futuro. Para ello, se utilizarán las condiciones meteorológicas conocidas en la hora de origen.

Posteriormente, la dirección del viento se transforma en sus componentes `u` y `v`, por lo que la matriz final contiene **ocho variables predictoras**.

## 4. Reconstrucción del dataset

Durante el primer bimestre se identificaron **100.761 valores faltantes** en las siete variables meteorológicas seleccionadas.

Con el fin de disponer de información para el ajuste del modelo, se realizó la reconstrucción del conjunto de datos mediante distintos procedimientos, dependiendo de la variable y de la cantidad de horas consecutivas sin información.

Se utilizaron:

- Interpolación lineal para determinados intervalos cortos.
- Interpolación polinómica de Lagrange en casos seleccionados.
- Interpolación circular para la dirección del viento.
- Datos complementarios de ERA5 y ECMWF IFS, obtenidos mediante Open-Meteo.
- Correcciones de sesgo en los casos establecidos durante la reconstrucción.

Se conservaron los valores originalmente disponibles y se completaron únicamente las celdas seleccionadas que presentaban información faltante.

El programa encargado de este procedimiento se encuentra en:

`Script_Python/reconstruccion_mariscal.py`

Entre los resultados disponibles en el repositorio se encuentran:

| Archivo | Contenido |
|---|---|
| `DATASET/DataSet_Orginal_Mariscal.csv` | Dataset original |
| `DATASET/mariscal_dataset_completo.csv` | Dataset meteorológico reconstruido |
| `resultados/ejecucion01/mariscal_procedencia.csv` | Información de procedencia de los registros |
| `resultados/ejecucion01/comparacion_metodos.csv` | Comparación de métodos utilizados en la reconstrucción |

También se conservan los datos complementarios de ERA5 e IFS en la carpeta `fuentes/` y en `Open_Meteo/`.

**Importante:** la reconstrucción corresponde a un procedimiento histórico. No debe confundirse con la predicción de temperaturas futuras, que constituye una etapa diferente del proyecto.

## 5. Preparación de los datos meteorológicos

Una vez reconstruido el dataset, se desarrollaron funciones para preparar la información que posteriormente utilizará el método de mínimos cuadrados.

Esta etapa comprende la transformación de la dirección del viento, la división cronológica de los registros y la construcción de las matrices de entrada y los vectores de temperaturas futuras.

### 5.1. Transformación de la dirección del viento

Como se explicó durante el primer avance del proyecto, la dirección del viento se encuentra expresada en grados sexagesimales. Debido a su naturaleza circular, utilizar directamente estos valores puede ocasionar inconvenientes en el modelo matemático.

Por esta razón, se transformó la variable `wdir` en dos componentes cartesianas, siguiendo la convención meteorológica documentada por ECMWF:

\[
\theta=\frac{\alpha\pi}{180}
\]

\[
u=-V\sin(\theta)
\]

\[
v=-V\cos(\theta)
\]

Donde \(V\) representa la rapidez del viento y \(\theta\) corresponde a su dirección expresada en radianes.

Este procedimiento se implementó en `Modelado/preparar_datos.py`, generando el archivo:

`DATASET/mariscal_dataset_uv.csv`

El nuevo conjunto de datos conserva los registros horarios y contiene las ocho variables predictoras seleccionadas:

`temp`, `rhum`, `wspd`, `u`, `v`, `pres`, `cldc` y `prcp`.

### 5.2. División cronológica de los registros

Para el ajuste y la posterior evaluación del modelo, se estableció una división cronológica del dataset.

| Conjunto | Porcentaje aproximado | Registros |
|---|---|---:|
| Ajuste | 80 % | 56.102 |
| Evaluación | 20 % | 14.026 |
| Total | 100 % | 70.128 |

Se mantuvo el orden cronológico, utilizando los registros más antiguos para el ajuste y reservando los más recientes para la evaluación.

### 5.3. Construcción de las matrices

Posteriormente, se desarrolló la función `construir_pares()` en `Modelado/preparar_matrices.py`, encargada de relacionar las variables meteorológicas de una hora determinada con la temperatura correspondiente a un instante futuro.

Para cada registro se utiliza el siguiente vector de entrada:

\[
\mathbf{x}_t=
\begin{bmatrix}
T_t&H_t&V_t&u_t&v_t&P_t&C_t&R_t
\end{bmatrix}
\]

Mientras que la temperatura futura se define como:

\[
y_t^{(h)}=T_{t+h},\qquad h\in\{1,3,5\}
\]

Por ejemplo, para el horizonte de tres horas, las variables meteorológicas registradas a las 06:00 se relacionan con la temperatura registrada a las 09:00.

Las matrices generadas tienen las siguientes dimensiones:

| Horizonte | Matriz de ajuste | Matriz de evaluación |
|---|---|---|
| 1 hora | 56.101 × 8 | 14.025 × 8 |
| 3 horas | 56.099 × 8 | 14.023 × 8 |
| 5 horas | 56.097 × 8 | 14.021 × 8 |

Cada matriz se encuentra asociada a un vector con la misma cantidad de temperaturas futuras.

Además, el módulo conserva información sobre las fechas de origen y destino de cada pareja, así como la disponibilidad de la temperatura en el dataset original. Esto permitirá distinguir posteriormente entre temperaturas originalmente registradas y temperaturas reconstruidas.

## 6. Implementación matemática del modelo

Para la construcción del modelo se emplearon las librerías **NumPy y SymPy**, siguiendo los procedimientos de mínimos cuadrados desarrollados durante las clases de Métodos Numéricos.

Las funciones principales están implementadas en:

`Modelado/minimosCuadrados.py`

### 6.1. Validación de los datos

La función `validar_datos()` recibe la matriz con los valores meteorológicos y el vector de temperaturas futuras, para comprobar que ambos tengan la estructura necesaria antes de aplicar mínimos cuadrados.

Entre las verificaciones realizadas se encuentran las dimensiones de los arreglos, la presencia de las ocho variables meteorológicas, la cantidad de registros y la existencia de valores faltantes o infinitos.

### 6.2. Estandarización de las variables

La función `estandarizar_variables()` permite transformar los valores meteorológicos para trabajar con escalas comparables, debido a que las variables presentan diferentes unidades y magnitudes.

Para ello, se calcula la media y la desviación estándar de cada columna, aplicando:

\[
z_{ij}=\frac{x_{ij}-\mu_j}{\sigma_j}
\]

Donde \(x_{ij}\) es el valor de un registro, mientras que \(\mu_j\) y \(\sigma_j\) representan la media y desviación estándar de la variable correspondiente.

La función devuelve la matriz estandarizada junto con las medias y desviaciones calculadas.

Esta transformación se realiza sobre las variables de entrada, mientras que las temperaturas futuras se mantienen en grados Celsius.

Como referencia metodológica para este procedimiento se considera el trabajo de Van den Berg et al. (2006), que estudia la utilidad de centrar y escalar variables de distintas magnitudes.

### 6.3. Construcción de la función multivariable

Tal y como se ha trabajado en el notebook de la materia, se emplea SymPy para construir las expresiones simbólicas que se utilizarán en los métodos posteriores.

La función `construir_funcion()` define ocho variables meteorológicas y nueve coeficientes desconocidos, desde \(a_0\) hasta \(a_8\), para construir la siguiente función:

\[
\widehat{T}_{t+h}
=
a_0+a_1T_t+a_2H_t+a_3V_t+a_4u_t+
a_5v_t+a_6P_t+a_7C_t+a_8R_t
\]

En la implementación actual, los predictores utilizados para construir las ecuaciones normales se encuentran estandarizados.

Los coeficientes deberán calcularse para cada horizonte de predicción, por lo que posteriormente se obtendrán tres conjuntos diferentes.

### 6.4. Método de mínimos cuadrados

La función `minimos_cuadrados()` recibe la matriz estandarizada y el vector de temperaturas futuras.

A partir de estos datos se construye la suma de los errores al cuadrado:

\[
E=\sum_{i=1}^{n}
\left(T_{i+h}-\widehat{T}_{i+h}\right)^2
\]

Posteriormente, mediante SymPy, se calculan las derivadas parciales respecto a los nueve coeficientes desconocidos:

\[
\frac{\partial E}{\partial a_j}=0,
\qquad j=0,1,\ldots,8
\]

Como resultado, se obtiene un sistema de **nueve ecuaciones normales**, que posteriormente será resuelto mediante eliminación gaussiana.

En esta etapa no se calculan todavía los coeficientes definitivos del modelo.

## 7. Ejecución y resultados del avance actual

Para integrar los módulos desarrollados se utiliza el archivo:

`Modelado/mostrar_ecuaciones.py`

Este programa se encarga de cargar los datos preparados, seleccionar el conjunto de ajuste, construir los pares temporales, estandarizar las variables y ejecutar la función de mínimos cuadrados.

Finalmente, utiliza `linear_eq_to_matrix()` de SymPy para ordenar las ecuaciones obtenidas en una matriz aumentada:

\[
[A\mid b]
\]

Para el modelo planteado, esta matriz contiene **nueve filas y diez columnas**, correspondientes a los nueve coeficientes desconocidos y los términos independientes.

### Resultado disponible

En la rama principal del repositorio se encuentra el archivo:

`resultados/ecuaciones/ecuaciones_3h.csv`

Este contiene las ecuaciones normales expresadas mediante sus coeficientes numéricos, para el horizonte de predicción de **tres horas**.

El archivo utiliza seis cifras significativas para mostrar los valores. Por esta razón, su contenido sirve como evidencia de la construcción del sistema, pero no debería utilizarse como única fuente de precisión para resolverlo posteriormente.

El procedimiento actual trabaja con 56.099 pares de entrenamiento para dicho horizonte.

**Este es el avance significativo alcanzado hasta el momento:** obtener las ecuaciones normales a partir del dataset meteorológico reconstruido, sin resolver todavía el sistema.

### Registro del tiempo de ejecución

También se desarrolló, en la rama `ismaModify`, una mejora para registrar el tiempo empleado en la preparación, construcción y exportación de las ecuaciones, junto con el horizonte y la cantidad de registros procesados.

Esta modificación se encuentra en el Pull Request [#2](https://github.com/infismal/AnalisisMeteorologico/pull/2), pendiente de integración en `main` al momento de esta actualización.

El archivo de métricas propuesto es:

`resultados/ecuaciones/ejecucion_3h.csv`

El tiempo de ejecución depende del equipo y del entorno utilizado, por lo que no se considera un valor fijo del algoritmo.

## 8. Estructura del repositorio

Las principales carpetas y archivos utilizados son:

```text
AnalisisMeteorologico/
│
├── DATASET/
│   ├── DataSet_Orginal_Mariscal.csv
│   ├── mariscal_dataset_completo.csv
│   └── mariscal_dataset_uv.csv
│
├── fuentes/
│   ├── DataSet_Orginal_Mariscal.csv
│   ├── era5.csv
│   └── ifs.csv
│
├── Open_Meteo/
│   ├── era5.csv
│   └── ifs.csv
│
├── Script_Python/
│   ├── reconstruccion_mariscal.py
│   ├── EXPLICACION_CODIGO.txt
│   └── uso_script.txt
│
├── Modelado/
│   ├── preparar_datos.py
│   ├── preparar_matrices.py
│   ├── minimosCuadrados.py
│   └── mostrar_ecuaciones.py
│
├── resultados/
│   ├── ejecucion01/
│   │   ├── mariscal_dataset_completo.csv
│   │   ├── mariscal_procedencia.csv
│   │   └── comparacion_metodos.csv
│   │
│   └── ecuaciones/
│       └── ecuaciones_3h.csv
│
└── README.md
```

En el esquema se muestran los archivos principales de trabajo y los resultados disponibles en `main`. No se incluyen archivos temporales de Python ni configuraciones locales del editor.

## 9. Instrucciones de ejecución

Los siguientes comandos deben ejecutarse desde la carpeta principal del repositorio.

### 9.1. Actualizar el repositorio

```bash
git pull origin main
```

### 9.2. Instalar las librerías principales

```bash
python -m pip install numpy pandas sympy
```

Estas son las dependencias externas necesarias para los módulos de preparación y modelado descritos en este README.

### 9.3. Reconstruir el dataset

El repositorio ya contiene el dataset reconstruido, por lo que no es necesario repetir este paso para mostrar las ecuaciones normales.

Si se desea reproducir la reconstrucción desde el archivo original, se puede utilizar:

```bash
python Script_Python/reconstruccion_mariscal.py --original fuentes/DataSet_Orginal_Mariscal.csv --fuentes fuentes --salida resultados/nueva_ejecucion
```

La carpeta indicada en `--salida` debe ser nueva.

### 9.4. Generar las componentes del viento

Desde la raíz del proyecto:

```bash
python -c "from Modelado.preparar_datos import crear_csv_uv; print(crear_csv_uv())"
```

Este comando genera o actualiza `DATASET/mariscal_dataset_uv.csv`.

Como el archivo ya está disponible en el repositorio, tampoco es necesario repetir este procedimiento si no se ha modificado el dataset reconstruido.

### 9.5. Generar las ecuaciones normales

Para ejecutar el procedimiento integrado:

```bash
python Modelado/mostrar_ecuaciones.py
```

Actualmente, el programa ejecuta por defecto el horizonte de tres horas.

Durante el procedimiento se realiza la preparación de las entradas, estandarización de las variables, construcción de las ecuaciones normales y exportación del resultado a CSV.

La ejecución puede requerir varios minutos debido al procesamiento simbólico de los registros mediante SymPy.

## 10. Estado actual de las fases

| Fase | Actividad | Estado |
|---|---|---|
| 1 | Recopilación de registros meteorológicos históricos | Completada |
| 2 | Análisis y selección de variables meteorológicas | Completada |
| 3 | Reconstrucción de valores faltantes | Completada |
| 4 | Preparación de datos, validación y estandarización | Implementada |
| 5 | Construcción de ecuaciones normales mediante mínimos cuadrados | Implementada con resultado exportado para 3 horas |
| 6 | Resolución mediante eliminación gaussiana con pivoteo parcial | Pendiente |
| 7 | Integración final y evaluación del modelo predictivo | Pendiente |

La implementación de los módulos permite avanzar hacia la construcción del modelo, pero todavía no se dispone de una función predictiva con coeficientes calculados y evaluados.

## 11. Próximas actividades

Las siguientes actividades se contemplan para continuar con el desarrollo del proyecto:

1. Verificar la reproducibilidad y consistencia numérica de las ecuaciones normales.
2. Completar y comprobar la generación de ecuaciones para los horizontes de 1 y 5 horas.
3. Implementar eliminación gaussiana con pivoteo parcial para resolver los sistemas obtenidos.
4. Determinar los nueve coeficientes correspondientes a cada horizonte.
5. Utilizar los coeficientes para estimar las temperaturas futuras.
6. Comparar las predicciones con los registros reservados para evaluación.
7. Calcular métricas como MAE, RMSE y sesgo.
8. Analizar las limitaciones numéricas y meteorológicas de los resultados.

### Consideraciones numéricas

La implementación actual de mínimos cuadrados utiliza expresiones simbólicas de SymPy para representar los errores individuales y calcular las derivadas parciales.

Debido a la cantidad de registros, este procedimiento puede requerir un tiempo considerable de ejecución.

Como posible mejora posterior, se contempla estudiar la construcción matricial de las ecuaciones normales y comparar su costo computacional con el procedimiento simbólico implementado.

Asimismo, se deberá considerar la precisión de los valores numéricos y la estabilidad del sistema antes de aplicar eliminación gaussiana.

## 12. Evaluación prevista

Una vez calculados los coeficientes del modelo, se utilizará el conjunto de evaluación para comparar las temperaturas estimadas con los valores de referencia.

### Error absoluto medio (MAE)

\[
MAE=\frac{1}{n}\sum_{i=1}^{n}|T_i-\widehat{T}_i|
\]

### Raíz del error cuadrático medio (RMSE)

\[
RMSE=\sqrt{\frac{1}{n}\sum_{i=1}^{n}(T_i-\widehat{T}_i)^2}
\]

### Sesgo

\[
Sesgo=\frac{1}{n}\sum_{i=1}^{n}(\widehat{T}_i-T_i)
\]

Los resultados se calcularán por separado para los horizontes de 1, 3 y 5 horas.

También se contempla comparar el desempeño del modelo con una predicción sencilla basada en la persistencia de la temperatura actual:

\[
\widehat{T}_{t+h}^{\,persistencia}=T_t
\]

Para interpretar los resultados será importante distinguir las temperaturas observadas originalmente de aquellas que fueron reconstruidas mediante métodos numéricos o fuentes complementarias.

## 13. Principales retos del proyecto

Durante el desarrollo se han identificado los siguientes retos:

**Reconstrucción de información faltante.** El dataset original presentaba períodos sin información, por lo que fue necesario seleccionar procedimientos de reconstrucción según las características de cada variable.

**Representación de la dirección del viento.** Debido a que esta variable se expresa mediante ángulos, se decidió trabajar con sus componentes cartesianas para evitar problemas derivados de su naturaleza circular.

**Preparación de los registros temporales.** Fue necesario relacionar correctamente cada registro meteorológico con su temperatura futura, evitando mezclar los períodos de ajuste y evaluación.

**Implementación de mínimos cuadrados multivariable.** A diferencia de los ejemplos de una sola variable estudiados inicialmente, el modelo requiere trabajar con ocho predictores y nueve coeficientes desconocidos.

**Costo computacional.** La construcción simbólica de las ecuaciones normales puede tomar varios minutos debido al número de registros procesados.

**Evaluación de los resultados.** La precisión predictiva todavía debe comprobarse con registros no utilizados durante el ajuste, considerando también el origen de los datos reconstruidos.

## 14. Integrantes y contribuciones

| Integrante | Contribuciones |
|---|---|
| **Leandro Álava** | Preparación de los registros meteorológicos, transformación de la dirección del viento en componentes U y V, y construcción de matrices para los tres horizontes |
| **Ismael Heredia** | Validación de datos, estandarización de variables y construcción simbólica de la función lineal multivariable; desarrollo de mejoras para el registro de ejecución |
| **Adrián Muñoz** | Reconstrucción del dataset, implementación del procedimiento de mínimos cuadrados y generación de las ecuaciones normales |

La integración de estos módulos permite disponer de un flujo de procesamiento que va desde los registros meteorológicos reconstruidos hasta las ecuaciones necesarias para calcular los coeficientes del modelo.

Los aportes y modificaciones pueden consultarse mediante el historial de commits y los Pull Requests del repositorio.

## 15. Limitaciones del estudio

El proyecto utiliza una estación histórica como referencia y registros complementados mediante fuentes atmosféricas, por lo que los resultados deben interpretarse considerando su procedencia.

ERA5 e IFS corresponden a productos meteorológicos modelados y no deben considerarse automáticamente equivalentes a observaciones instrumentales directas.

La proximidad geográfica entre el Parque Bicentenario y otros sectores de Quito tampoco garantiza que presenten exactamente las mismas condiciones meteorológicas. Por esta razón, una ampliación del área de aplicación requeriría mediciones independientes y una validación adicional.

Finalmente, aunque ya se cuenta con una implementación para construir las ecuaciones normales, todavía no se han obtenido ni evaluado los coeficientes definitivos del modelo predictivo.

## 16. Referencias principales

**Meteostat.** *Quito / Mariscal Sucre, estación 84071.*  
https://meteostat.net/es/station/84071

**Open-Meteo.** *Historical Weather API Documentation.*  
https://open-meteo.com/en/docs/historical-weather-api

**Hersbach, H., et al. (2020).** *The ERA5 global reanalysis.* Quarterly Journal of the Royal Meteorological Society.  
https://doi.org/10.1002/qj.3803

**ECMWF.** *ERA5 hourly time-series data on single levels from 1940 to present.*  
https://www.ecmwf.int/en/forecasts/datasets/era5-hourly-time-series-data-single-levels-1940-present

**Van den Berg, R. A., et al. (2006).** *Centering, scaling, and transformations: improving the biological information content of metabolomics data.* BMC Genomics, 7, 142.  
https://doi.org/10.1186/1471-2164-7-142

**Stewart, I. D., y Oke, T. R. (2012).** *Local Climate Zones for Urban Temperature Studies.* Bulletin of the American Meteorological Society.  
https://doi.org/10.1175/BAMS-D-11-00019.1

---

**Escuela Politécnica Nacional — Métodos Numéricos — 2026**

*El presente README se actualizará conforme se implementen las siguientes fases, se integren nuevas contribuciones y se obtengan resultados verificables del modelo predictivo.*
