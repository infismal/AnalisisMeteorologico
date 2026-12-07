
import numpy as np


def validar_datos(matriz, tempFuturas):
    """
    Función que se encarga de recibir una matriz con los valores meteorologicos y el vector de temepraturas futuras 
    luego verifica que estos tengan la estructura que se necesita para aplicar el método de mínimos cuadrados.

    Args:
        matriz (array): Matriz con las ocho variables meteorológicas.
        tempFuturas (array): Vector con las temperaturas futuras.

    Returns:
        tuple: Matriz con las variables meteorológicas y vector de temperaturas futuras convertidos a arreglos numéricos.

    Example:
        >>> matriz = np.ones((10, 8))
        >>> tempFuturas = np.ones(10)
        >>> validar_datos(matriz, tempFuturas)[0].shape
        (10, 8)
    """
    
    #Aquí con el fin de revisar que los datos sean numericos
    #estamos convirtiendo los datos a arreglos de numpy de tipo float
    
    matriz = np.asarray(matriz, dtype=float)
    tempFuturas = np.asarray(tempFuturas, dtype=float)

    # aquí me encaergo de revisar que la matriz sea de dos dimensiones y
    # que tempFuturas sea un vector de una dimensión
    if matriz.ndim != 2:
        return("matriz debe ser una matriz.")

    if tempFuturas.ndim != 1:
        return("tempFuturas debe ser un vector.")

    #Con matriz.shape tengo el número de filas que serían los registros por horas y columnas de la matriz
    # es decir, las ocho variables.
    filas, columnas = matriz.shape

    #Si no son ocho muestro el mensaje de error
    if columnas != 8:
        return("Se requieren exactamente ocho variables.")

    #Si el número de filas no es igual al número de elementos en tempFuturas
    #muestro el error
    if filas != len(tempFuturas):
        return("La matriz de variables meteorológicas y la de temperaturas futuras deben tener la misma cantidad de registros.")

    # reviso que todos sean valores numéricos y que no haya valores faltantes o infinitos.
    if not np.isfinite(matriz).all() or not np.isfinite(tempFuturas).all():
        return("Matriz o tempFuturas contienen valores faltantes o infinitos.")

    return matriz, tempFuturas
