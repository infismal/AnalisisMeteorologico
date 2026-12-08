git status --short# Preparación de datos meteorológicos

**Responsable:** Leandro Álava  
**Proyecto:** Predicción de temperatura a corto plazo en el Parque Bicentenario de Quito — Métodos Numéricos, EPN.

## 1. Objetivo

Se preparó el conjunto de datos meteorológicos para el ajuste por mínimos cuadrados a 1, 3 y 5 horas. Se transformó la dirección del viento y se organizaron las entradas y temperaturas futuras sin modificar los archivos de entrada.

## 2. Archivos y requisitos

- `DATASET/mariscal_dataset_completo.csv`: serie reconstruida de entrada.
- `DATASET/DataSet_Orginal_Mariscal.csv`: serie anterior a la reconstrucción, utilizada para identificar temperaturas originales.
- `preparar_datos.py`: valida los registros, calcula las componentes del viento y exporta el dataset UV.
- `preparar_matrices.py`: genera los pares temporales y guarda matrices, vectores y fechas.
- `pruebas_preparacion.py`: verifica los resultados generados.

Se utilizó Python 3.13.17 con NumPy y Pandas. Para instalar las dependencias:

```bash
python -m pip install numpy pandas
```

## 3. Transformación del viento

La dirección meteorológica indica de dónde procede el viento. Para evitar utilizar directamente una variable circular, se convirtió `wdir` de grados a radianes y se calcularon las componentes horizontales:

$$\theta=\frac{\pi\,wdir}{180}$$

$$u=-wspd\sin(\theta),\qquad v=-wspd\cos(\theta)$$

La componente `u` corresponde al eje este-oeste y `v` al eje norte-sur. Ambas mantienen las unidades de la rapidez original (km/h). Se comprobó que la magnitud del vector coincide numéricamente con `wspd`.

Se generó `DATASET/mariscal_dataset_uv.csv` con 70.128 registros horarios, nueve columnas (incluida `time` en UTC) y cero valores faltantes. El orden de los ocho predictores es:

```text
temp, rhum, wspd, u, v, pres, cldc, prcp
```

## 4. Preparación temporal

Se dividieron los registros cronológicamente en 56.102 para ajuste (80 % aproximado) y 14.026 para evaluación (20 % aproximado). Dentro de cada tramo se emparejaron los predictores en el instante `t` con la temperatura en `t+h`, para `h = 1, 3, 5` horas. No se mezclaron los registros ni se permitieron pares que cruzaran el límite entre los dos tramos.

| Horizonte | X_ajuste | y_ajuste | X_evaluacion | y_evaluacion |
|---|---|---|---|---|
| 1 h | (56101, 8) | (56101,) | (14025, 8) | (14025,) |
| 3 h | (56099, 8) | (56099,) | (14023, 8) | (14023,) |
| 5 h | (56097, 8) | (56097,) | (14021, 8) | (14021,) |

## 5. Ejecución

Desde la raíz del repositorio, ejecutar en el siguiente orden:

```bash
python preparacion_datos/preparar_datos.py
python preparacion_datos/preparar_matrices.py
python preparacion_datos/pruebas_preparacion.py
```

## 6. Resultados para la integración

Los arreglos NumPy se guardan en `resultados/preparacion_datos/horizonte_1h/`, `horizonte_3h/` y `horizonte_5h/`. Cada carpeta contiene:

- `X_ajuste.npy` y `y_ajuste.npy`.
- `X_evaluacion.npy` y `y_evaluacion.npy`.
- `fechas_ajuste.csv` y `fechas_evaluacion.csv`, con fechas de origen y objetivo, indicador `temperatura_original_disponible` y valor `temperatura_original`.

Ejemplo de lectura desde la raíz del repositorio:

```python
import numpy as np
from pathlib import Path

ruta = Path("resultados/preparacion_datos/horizonte_1h")
X_ajuste = np.load(ruta / "X_ajuste.npy", allow_pickle=False)
y_ajuste = np.load(ruta / "y_ajuste.npy", allow_pickle=False)
```

Para evaluar las predicciones contra temperaturas originales se debe utilizar el indicador de disponibilidad del archivo de fechas correspondiente. En la ejecución realizada, se identificaron 14.025, 14.023 y 14.021 objetivos originales disponibles en evaluación, respectivamente.

## 7. Verificación y alcance

Las pruebas ejecutadas comprobaron las dimensiones, los valores, la alineación temporal, las componentes del viento y la trazabilidad respecto al CSV original. Los tres horizontes pasaron las verificaciones.

Esta etapa no estandariza los predictores, no agrega la columna del intercepto y no calcula coeficientes ni errores predictivos. Los arreglos quedan disponibles para la fase de modelado. La identificación de temperaturas originales se refiere a su disponibilidad en el archivo previo a la reconstrucción; no acredita por sí sola la existencia de mediciones instrumentales independientes. La validación de la disponibilidad operativa de los predictores reconstruidos y de la precisión del pronóstico corresponde a etapas posteriores.
