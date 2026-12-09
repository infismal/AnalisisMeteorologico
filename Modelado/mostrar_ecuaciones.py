from csv import writer
from time import perf_counter

from sympy import S, linear_eq_to_matrix

import preparar_matrices
from minimosCuadrados import (
    construir_funcion,
    estandarizar_variables,
    minimos_cuadrados,
)


def tabla_ecuaciones(horizonte=3):
    """Prepara los datos, calcula las ecuaciones y muestra el tiempo total."""
    inicio = perf_counter()
    carpeta = preparar_matrices.RUTA_DATASET
    ruta_uv = carpeta / "mariscal_dataset_uv.csv"
    ruta_original = carpeta / "DataSet_Orginal_Mariscal.csv"

    datos = preparar_matrices.cargar_datos_para_matrices(ruta_uv, ruta_original)
    datos_ajuste = datos.iloc[: int(len(datos) * 0.8)]
    matriz, tempFuturas, _ = preparar_matrices.construir_pares(datos_ajuste, horizonte)

    escala = estandarizar_variables(matriz)
    if isinstance(escala, str):
        raise ValueError(escala)
    matriz_estandarizada, _, _ = escala

    ecuaciones = minimos_cuadrados(matriz_estandarizada, tempFuturas)

    # Cada ecuación se muestra como nueve coeficientes y su lado derecho b.
    _, _, incognitas = construir_funcion()
    constantes = {S.true: S.Zero, S.false: S.One}
    sistema = [constantes.get(ecuacion, ecuacion) for ecuacion in ecuaciones]
    coeficientes, lado_derecho = linear_eq_to_matrix(sistema, incognitas)
    matriz_aumentada = coeficientes.row_join(lado_derecho)

    encabezados = [str(incognita) for incognita in incognitas] + ["b"]
    filas = []
    for fila in matriz_aumentada.tolist():
        filas.append([f"{float(valor):.6g}" for valor in fila])

    # Alineamos cada columna con el ancho de su celda más larga.
    anchos = [max(map(len, columna)) for columna in zip(encabezados, *filas)]
    formato = " | ".join(f"{{:>{ancho}}}" for ancho in anchos)

    print(f"Ecuaciones para {horizonte} h (6 cifras significativas)")
    print(formato.format(*encabezados))
    print("-+-".join("-" * ancho for ancho in anchos))
    for fila in filas:
        print(formato.format(*fila))

    ruta_csv = (
        preparar_matrices.RUTA_PROYECTO
        / "resultados"
        / "ecuaciones"
        / f"ecuaciones_{horizonte}h.csv"
    )
    ruta_csv.parent.mkdir(parents=True, exist_ok=True)
    with ruta_csv.open("w", encoding="utf-8", newline="") as archivo:
        escritor = writer(archivo)
        escritor.writerow(encabezados)
        escritor.writerows(filas)
    

    # Refactory: ahora ubicamos el tiempo ya cuando se exportan las ecuaciones
    segundos = perf_counter() - inicio

    # Con el fin de llevar un registro del tiempo de ejcucución, guardamos la info por separado
    ruta_metricas = ruta_csv.with_name(
        f"ejecucion_{horizonte}h.csv"
    )

    with ruta_metricas.open("w", encoding="utf-8", newline="") as archivo:
        escritor = writer(archivo)
        escritor.writerow(["metrica", "valor"])
        escritor.writerow(["horizonte_horas", horizonte])
        escritor.writerow(["registros_ajuste", len(matriz)])
        escritor.writerow(["ecuaciones_generadas", len(ecuaciones)])
        escritor.writerow(["tiempo_segundos", f"{segundos:.3f}"])


    print(f"\nTiempo de preparación, cálculo y exportación: {segundos:.3f} s")
    print(f"CSV de ecuaciones: {ruta_csv}")
    print(f"CSV de ejecución: {ruta_metricas}")

    return ecuaciones


tabla_ecuaciones()
