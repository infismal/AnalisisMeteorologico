from pathlib import Path

import numpy as np
import pandas as pd

RUTA_PROYECTO = Path(__file__).resolve().parents[1]
RUTA_DATASET = RUTA_PROYECTO / "DATASET"
RUTA_RESULTADOS = RUTA_PROYECTO / "resultados" / "preparacion_datos"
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


def guardar_pares(matriz, temperaturas_futuras, fechas, carpeta, nombre_tramo):
    """Exporta matrices, vectores y fechas de un tramo.

    Args:
        matriz (np.ndarray): Ocho variables predictoras.
        temperaturas_futuras (np.ndarray): Vector objetivo en grados Celsius.
        fechas (pd.DataFrame): Fechas de origen, objetivo y trazabilidad.
        carpeta (Path): Directorio de salida.
        nombre_tramo (str): Nombre del tramo, ajuste o evaluacion.

    Returns:
        None.

    Example:
        >>> guardar_pares(X, y, fechas, RUTA_RESULTADOS, "ajuste")
    """
    carpeta.mkdir(parents=True, exist_ok=True)
    np.save(carpeta / f"X_{nombre_tramo}.npy", matriz)
    np.save(carpeta / f"y_{nombre_tramo}.npy", temperaturas_futuras)
    fechas.to_csv(carpeta / f"fechas_{nombre_tramo}.csv", index=False)


def main():
    """Genera los conjuntos de ajuste y evaluación para los tres horizontes.

    Args:
        No recibe argumentos.

    Returns:
        None.

    Example:
        >>> main()
    """
    datos = cargar_datos_para_matrices(
        RUTA_DATASET / "mariscal_dataset_uv.csv",
        RUTA_DATASET / "DataSet_Orginal_Mariscal.csv"
    )
    limite_ajuste = int(len(datos) * 0.8)
    datos_ajuste = datos.iloc[:limite_ajuste]
    datos_evaluacion = datos.iloc[limite_ajuste:]
    print("Registros de ajuste:", len(datos_ajuste))
    print("Registros de evaluación:", len(datos_evaluacion))

    for horizonte in (1, 3, 5):
        carpeta = RUTA_RESULTADOS / f"horizonte_{horizonte}h"
        X_ajuste, y_ajuste, fechas_ajuste = construir_pares(datos_ajuste, horizonte)
        X_evaluacion, y_evaluacion, fechas_evaluacion = construir_pares(datos_evaluacion, horizonte)
        if fechas_ajuste["fecha_objetivo"].max() >= fechas_evaluacion["fecha_origen"].min():
            raise ValueError("Existe un cruce temporal entre los tramos.")
        guardar_pares(X_ajuste, y_ajuste, fechas_ajuste, carpeta, "ajuste")
        guardar_pares(X_evaluacion, y_evaluacion, fechas_evaluacion, carpeta, "evaluacion")
        print(f"\nHorizonte: {horizonte} h")
        print("X_ajuste:", X_ajuste.shape, "y_ajuste:", y_ajuste.shape)
        print("X_evaluacion:", X_evaluacion.shape, "y_evaluacion:", y_evaluacion.shape)
        print("Objetivos originales para evaluar:", fechas_evaluacion["temperatura_original_disponible"].sum())
    print("\nMatrices generadas correctamente.")


if __name__ == "__main__":
    main()
