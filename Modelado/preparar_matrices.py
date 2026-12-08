from pathlib import Path

import numpy as np
import pandas as pd

RUTA_PROYECTO = Path(__file__).resolve().parents[1]
RUTA_DATASET = RUTA_PROYECTO / "DATASET"
COLUMNAS_MODELO = ["temp", "rhum", "wspd", "u", "v", "pres", "cldc", "prcp"]


def cargar_datos_para_matrices(ruta_uv, ruta_original):
    """Carga el dataset transformado e identifica temperaturas originales.

    Args:
        ruta_uv (Path): CSV con las componentes u y v.
        ruta_original (Path): CSV anterior a la reconstrucción.

    Returns:
        pd.DataFrame: Datos ordenados y marca de temperatura original.

    Example:
        >>> datos = cargar_datos_para_matrices(
        ...     RUTA_DATASET / "mariscal_dataset_uv.csv",
        ...     RUTA_DATASET / "DataSet_Orginal_Mariscal.csv")
    """
    datos = pd.read_csv(ruta_uv)
    datos["time"] = pd.to_datetime(datos["time"], utc=True)
    datos = datos.sort_values("time").reset_index(drop=True)

    if datos.empty or datos["time"].isna().any() or datos["time"].duplicated().any():
        raise ValueError("Fechas inválidas o duplicadas en el dataset UV.")
    if not datos["time"].diff().dropna().eq(pd.Timedelta(hours=1)).all():
        raise ValueError("La serie temporal no es continua.")
    if not np.isfinite(datos[COLUMNAS_MODELO].to_numpy(dtype=float)).all():
        raise ValueError("Existen predictores faltantes o infinitos.")

    originales = pd.read_csv(ruta_original).dropna(how="all")
    originales = originales[["time", "temp"]].copy()
    originales["time"] = pd.to_datetime(originales["time"], utc=True)
    if originales["time"].isna().any() or originales["time"].duplicated().any():
        raise ValueError("Fechas inválidas o duplicadas en el CSV original.")
    if not pd.Index(datos["time"]).equals(pd.Index(originales["time"].sort_values())):
        raise ValueError("Los datasets no contienen las mismas fechas.")
    temperaturas_originales = originales.set_index("time")["temp"]
    datos["temp_original"] = datos["time"].map(temperaturas_originales)
    datos["temperatura_original_disponible"] = np.isfinite(datos["temp_original"])
    disponibles = datos["temperatura_original_disponible"]
    if not np.allclose(datos.loc[disponibles, "temp"],
                       datos.loc[disponibles, "temp_original"], rtol=0, atol=1e-10):
        raise ValueError("Se detectaron temperaturas originales modificadas.")
    return datos


def construir_pares(datos_tramo, horizonte):
    """Empareja predictores actuales con temperaturas futuras en un tramo.

    Args:
        datos_tramo (pd.DataFrame): Serie horaria validada y ordenada.
        horizonte (int): Número de horas de anticipación (1, 3 o 5).

    Returns:
        tuple: Matriz X, vector y y DataFrame con fechas y trazabilidad.

    Example:
        >>> X, y, fechas = construir_pares(datos, 3)
    """
    if horizonte not in (1, 3, 5) or len(datos_tramo) <= horizonte:
        raise ValueError("Horizonte inválido o tramo demasiado corto.")
    entradas = datos_tramo.iloc[:-horizonte].reset_index(drop=True)
    objetivos = datos_tramo.iloc[horizonte:].reset_index(drop=True)
    if not (objetivos["time"] - entradas["time"]).eq(pd.Timedelta(hours=horizonte)).all():
        raise ValueError("Error de alineación temporal.")
    matriz = entradas[COLUMNAS_MODELO].to_numpy(dtype=float)
    temperaturas_futuras = objetivos["temp"].to_numpy(dtype=float)
    fechas = pd.DataFrame({
        "fecha_origen": entradas["time"],
        "fecha_objetivo": objetivos["time"],
        "temperatura_original_disponible": objetivos["temperatura_original_disponible"],
        "temperatura_original": objetivos["temp_original"]
    })
    if matriz.shape != (len(datos_tramo) - horizonte, 8):
        raise ValueError("Dimensiones incorrectas en la matriz.")
    if temperaturas_futuras.shape != (len(matriz),) or not np.isfinite(temperaturas_futuras).all():
        raise ValueError("Vector de temperaturas incorrecto.")
    return matriz, temperaturas_futuras, fechas
