from pathlib import Path

import numpy as np
import pandas as pd

RUTA_PROYECTO = Path(__file__).resolve().parents[1]
RUTA_DATASET = RUTA_PROYECTO / "DATASET"
RUTA_RESULTADOS = RUTA_PROYECTO / "resultados" / "preparacion_datos"
COLUMNAS_MODELO = ["temp", "rhum", "wspd", "u", "v", "pres", "cldc", "prcp"]


def comprobar_dataset():
    """Comprueba el CSV transformado contra los dos archivos de entrada.

    Args:
        No recibe argumentos.

    Returns:
        tuple: Dataset UV y serie de temperaturas del archivo original.

    Example:
        >>> datos, temperaturas_originales = comprobar_dataset()
    """
    datos = pd.read_csv(RUTA_DATASET / "mariscal_dataset_uv.csv")
    completo = pd.read_csv(RUTA_DATASET / "mariscal_dataset_completo.csv")
    original = pd.read_csv(RUTA_DATASET / "DataSet_Orginal_Mariscal.csv").dropna(how="all")

    for tabla in (datos, completo, original):
        tabla["time"] = pd.to_datetime(tabla["time"], utc=True)
        tabla = tabla.sort_values("time", ignore_index=True)
        assert not tabla["time"].isna().any(), "Fechas inválidas"
        assert not tabla["time"].duplicated().any(), "Fechas duplicadas"
        assert len(tabla) == 70128, "Cantidad inesperada de registros"
        assert tabla["time"].diff().dropna().eq(pd.Timedelta(hours=1)).all()

    assert datos.columns.tolist() == ["time"] + COLUMNAS_MODELO
    assert datos["time"].equals(completo["time"])
    assert datos["time"].equals(original["time"])
    assert np.isfinite(datos[COLUMNAS_MODELO].to_numpy(dtype=float)).all()
    columnas_sin_cambio = ["temp", "rhum", "wspd", "pres", "cldc", "prcp"]
    np.testing.assert_allclose(datos[columnas_sin_cambio], completo[columnas_sin_cambio], rtol=1e-12, atol=1e-12)

    direccion_radianes = completo["wdir"].to_numpy() * np.pi / 180
    velocidad = completo["wspd"].to_numpy()
    np.testing.assert_allclose(datos["u"], -velocidad * np.sin(direccion_radianes), rtol=1e-12, atol=1e-12)
    np.testing.assert_allclose(datos["v"], -velocidad * np.cos(direccion_radianes), rtol=1e-12, atol=1e-12)
    np.testing.assert_allclose(np.hypot(datos["u"], datos["v"]), velocidad, rtol=1e-12, atol=1e-12)

    temperaturas_originales = original.set_index("time")["temp"]
    return datos, temperaturas_originales


def comprobar_tramo(datos_tramo, temperaturas_originales, horizonte, nombre_tramo):
    """Contrasta los archivos generados con los registros correspondientes.

    Args:
        datos_tramo (pd.DataFrame): Registros de ajuste o evaluación.
        temperaturas_originales (pd.Series): Temperaturas originales por fecha.
        horizonte (int): Horas de anticipación.
        nombre_tramo (str): ajuste o evaluacion.

    Returns:
        pd.DataFrame: Fechas de origen y objetivo verificadas.

    Example:
        >>> fechas = comprobar_tramo(datos.iloc[:56102], temperaturas_originales, 1, "ajuste")
    """
    carpeta = RUTA_RESULTADOS / f"horizonte_{horizonte}h"
    matriz = np.load(carpeta / f"X_{nombre_tramo}.npy", allow_pickle=False)
    vector = np.load(carpeta / f"y_{nombre_tramo}.npy", allow_pickle=False)
    fechas = pd.read_csv(carpeta / f"fechas_{nombre_tramo}.csv")
    for columna in ("fecha_origen", "fecha_objetivo"):
        fechas[columna] = pd.to_datetime(fechas[columna], utc=True)

    cantidad_pares = len(datos_tramo) - horizonte
    assert matriz.shape == (cantidad_pares, 8)
    assert vector.shape == (cantidad_pares,)
    assert len(fechas) == cantidad_pares
    assert np.isfinite(matriz).all() and np.isfinite(vector).all()
    assert fechas["fecha_origen"].equals(datos_tramo["time"].iloc[:-horizonte].reset_index(drop=True))
    assert fechas["fecha_objetivo"].equals(datos_tramo["time"].iloc[horizonte:].reset_index(drop=True))
    assert (fechas["fecha_objetivo"] - fechas["fecha_origen"]).eq(pd.Timedelta(hours=horizonte)).all()

    datos_por_fecha = datos_tramo.set_index("time")
    entradas_esperadas = datos_por_fecha.loc[fechas["fecha_origen"], COLUMNAS_MODELO].to_numpy(dtype=float)
    objetivos_esperados = datos_por_fecha.loc[fechas["fecha_objetivo"], "temp"].to_numpy(dtype=float)
    np.testing.assert_allclose(matriz, entradas_esperadas, rtol=1e-12, atol=1e-12)
    np.testing.assert_allclose(vector, objetivos_esperados, rtol=1e-12, atol=1e-12)

    valores_originales = temperaturas_originales.reindex(fechas["fecha_objetivo"]).to_numpy(dtype=float)
    disponibles = np.isfinite(valores_originales)
    np.testing.assert_array_equal(fechas["temperatura_original_disponible"].to_numpy(), disponibles)
    np.testing.assert_allclose(fechas["temperatura_original"], valores_originales, equal_nan=True, rtol=1e-12, atol=1e-12)
    np.testing.assert_allclose(vector[disponibles], valores_originales[disponibles], rtol=0, atol=1e-10)
    return fechas


def main():
    """Ejecuta las pruebas de integridad y alineación de los archivos.

    Args:
        No recibe argumentos.

    Returns:
        None.

    Example:
        >>> main()
    """
    datos, temperaturas_originales = comprobar_dataset()
    print("Dataset UV: correcto (70128 registros, 8 predictores).")
    datos_ajuste = datos.iloc[:56102]
    datos_evaluacion = datos.iloc[56102:]
    assert len(datos_evaluacion) == 14026

    for horizonte in (1, 3, 5):
        fechas_ajuste = comprobar_tramo(datos_ajuste, temperaturas_originales, horizonte, "ajuste")
        fechas_evaluacion = comprobar_tramo(datos_evaluacion, temperaturas_originales, horizonte, "evaluacion")
        assert fechas_ajuste["fecha_objetivo"].max() < fechas_evaluacion["fecha_origen"].min()
        print(f"Horizonte {horizonte} h: correcto (dimensiones, valores, fechas y trazabilidad).")

    print("Todas las pruebas de preparación pasaron correctamente.")


if __name__ == "__main__":
    main()
