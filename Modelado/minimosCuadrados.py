import sympy as sp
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


def estandarizar_variables(matriz):
    """
    Función encargada de estandarizar las ocho variables meteorológicas
    usando su media y desviación estándar.

    Args:
        matriz (array): Matriz con las ocho variables meteorológicas.

    Returns:
        tuple: Matriz estandarizada, medias y desviaciones
        estándar de las ocho variables.
        str: Mensaje de error si alguna desviación es cero.

    Example:
        >>> matriz = np.array([[10, 20], [12, 30], [14, 40]])
        >>> estandarizar_variables(matriz)[0].shape
        (3, 2)
    """

    # Aquí se calcula la media, ubico axis = 0, para que 
    # calcule la media de cada columna, con 1, sacaría la de la fila.
    medias = np.mean(matriz, axis=0)

    # Aquí se calcula la desviación estándar
    desviaciones = np.std(matriz, axis=0)

    # Como vamos a dividir para la desviación, aquí reviso que no haya ninguna 
    # igual a cero.
    if np.any(desviaciones == 0):
        return "Existen variables con desviación estándar igual a cero."

    # Aquí se aplica la formula de la estandarización.
    matrizEstandarizada = (matriz - medias) / desviaciones

    return matrizEstandarizada, medias, desviaciones


def construir_funcion():
    """
    Se encarga de construir la función lineal multivariable con las ocho
    variables meteorológicas y los nueve coeficientes a_n desconocidos.

    Args:
        No pide argumentos

    Returns:
        tuple: La función en forma simbolica, las variables meteorológicas
        y los coeficientes a_n.

    Example:
        >>> funcion, variables, coeficientes = construir_funcion()
        >>> len(coeficientes)
        9
    """

    # Aqui estamos creando los símbolos de las ocho variables meteorológicas.
    variables = sp.symbols("T H V u v P C R")

    # Aquí están los nueve coeficientes que se van a calcular
    coeficientes = sp.symbols("a0:9")

    # Con el fin de seguir la estrucutra de la función
    # primero va el coeficiente a0
    funcion = coeficientes[0]

    # Dado que ya estamos construyendo la funcion
    # sumamos la multiplicacion del coeficiente con la variable meteorológica correspondiente.
    for i in range(len(variables)):
        funcion += coeficientes[i + 1] * variables[i]

    return funcion, variables, coeficientes
