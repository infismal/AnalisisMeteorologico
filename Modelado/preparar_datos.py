from pathlib import Path

import numpy as np
import pandas as pd

RUTA_PROYECTO = Path(__file__).resolve().parents[1]
RUTA_DATASET = RUTA_PROYECTO / "DATASET"

COLUMNAS_ORIGINALES = ["temp", "rhum", "wspd", "wdir", "pres", "cldc", "prcp"]

COLUMNAS_MODELO = ["temp", "rhum", "wspd", "u", "v", "pres", "cldc", "prcp"]


def cargar_dataset(ruta_archivo):
    """
    Carga y verifica el dataset meteorológico.

    Args:
        ruta_archivo (Path): Ruta del archivo CSV.

    Returns:
        pd.DataFrame: Datos ordenados cronológicamente.

    Example:
        >>> datos = cargar_dataset(
        ...     RUTA_DATASET / "mariscal_dataset_completo.csv"
        ... )
    """
    datos = pd.read_csv(ruta_archivo)

    datos["time"] = pd.to_datetime(datos["time"], utc=True)

    datos = datos.sort_values("time").reset_index(drop=True)

    if datos["time"].isna().any():
        raise ValueError("Existen fechas invalidas.")

    if datos["time"].duplicated().any():
        raise ValueError("Existen fechas duplicadas.")

    diferencias = datos["time"].diff().dropna()

    if not diferencias.eq(pd.Timedelta(hours=1)).all():
        raise ValueError("La serie no es continua.")

    valores = datos[COLUMNAS_ORIGINALES].to_numpy(dtype=float)

    if not np.isfinite(valores).all():
        raise ValueError("Existen valores faltantes o infinitos.")

    return datos


def calcular_componentes_viento(datos):
    """
    Transforma la direccion del viento en sus
    componentes horizontales u y v.

    Args:
        datos (pd.DataFrame): Dataset meteorologico.

    Returns:
        pd.DataFrame: Dataset con las componentes u y v.

    Example:
        >>> datos_uv = calcular_componentes_viento(datos)
    """
    datos_transformados = datos.copy()

    velocidad_viento = datos_transformados["wspd"]
    direccion_grados = datos_transformados["wdir"]

    direccion_radianes = np.deg2rad(direccion_grados)

    datos_transformados["u"] = -velocidad_viento * np.sin(direccion_radianes)

    datos_transformados["v"] = -velocidad_viento * np.cos(direccion_radianes)

    magnitud_viento = np.hypot(datos_transformados["u"], datos_transformados["v"])

    if not np.allclose(magnitud_viento, velocidad_viento):
        raise ValueError("Error en las componentes del viento.")

    return datos_transformados[["time"] + COLUMNAS_MODELO].copy()


def crear_csv_uv(
    ruta_entrada=RUTA_DATASET / "mariscal_dataset_completo.csv",
    ruta_salida=RUTA_DATASET / "mariscal_dataset_uv.csv",
):
    """Crea el CSV con los ocho predictores y devuelve su ruta."""
    datos = cargar_dataset(ruta_entrada)
    datos_uv = calcular_componentes_viento(datos)
    ruta_salida = Path(ruta_salida)
    datos_uv.to_csv(ruta_salida, index=False)
    return ruta_salida
