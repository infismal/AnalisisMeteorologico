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

    # Aquí con el fin de revisar que los datos sean numericos
    # estamos convirtiendo los datos a arreglos de numpy de tipo float

    matriz = np.asarray(matriz, dtype=float)
    tempFuturas = np.asarray(tempFuturas, dtype=float)

    # aquí me encaergo de revisar que la matriz sea de dos dimensiones y
    # que tempFuturas sea un vector de una dimensión
    if matriz.ndim != 2:
        return "matriz debe ser una matriz."

    if tempFuturas.ndim != 1:
        return "tempFuturas debe ser un vector."

    # Con matriz.shape tengo el número de filas que serían los registros por horas y columnas de la matriz
    # es decir, las ocho variables.
    filas, columnas = matriz.shape

    # Si no son ocho muestro el mensaje de error
    if columnas != 8:
        return "Se requieren exactamente ocho variables."

    # Si el número de filas no es igual al número de elementos en tempFuturas
    # muestro el error
    if filas != len(tempFuturas):
        return "La matriz de variables meteorológicas y la de temperaturas futuras deben tener la misma cantidad de registros."

    # reviso que todos sean valores numéricos y que no haya valores faltantes o infinitos.
    if not np.isfinite(matriz).all() or not np.isfinite(tempFuturas).all():
        return "Matriz o tempFuturas contienen valores faltantes o infinitos."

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


def minimos_cuadrados(matriz, tempFuturas):
    """Ajusta la función lineal con el procedimiento simbólico del notebook.

    Cada fila de matriz contiene T, H, V, u, v, P, C y R, en ese orden.
    tempFuturas contiene la temperatura correspondiente a cada fila para
    un mismo horizonte. Devuelve los coeficientes [a0, ..., a8], la función
    ajustada y la suma de residuos al cuadrado sobre los datos de ajuste.

    Ejemplo:
        >>> datos = np.vstack((np.zeros((1, 8)), np.eye(8)))
        >>> temperaturas = [12, 13, 14, 15, 16, 17, 18, 19, 20]
        >>> valores, funcion, error = minimos_cuadrados(datos, temperaturas)
        >>> np.allclose(valores, [12, 1, 2, 3, 4, 5, 6, 7, 8])
        True
    """
    # 1. Cada fila debe tener ocho datos y una temperatura futura asociada.
    try:
        datos = validar_datos(matriz, tempFuturas)
    except (TypeError, ValueError, OverflowError) as error:
        raise ValueError("Los datos deben ser numéricos.") from error
    if isinstance(datos, str):
        raise ValueError(datos)
    matriz, ys = datos

    # 2. La función usa ocho variables diferentes y nueve coeficientes.
    funcion, variables, coeficientes = construir_funcion()
    if len(matriz) < len(coeficientes):
        raise ValueError("Se necesitan al menos nueve pares para el ajuste.")
    ys = [sp.Rational(str(valor)) for valor in ys]

    # 3. Como en el notebook, sustituimos los datos y guardamos el residuo
    #    al cuadrado. Aquí cada fila aporta ocho valores en vez de un solo x.
    terminos_error = []
    for i in range(len(matriz)):
        sustituciones = {}
        for variable, dato in zip(variables, matriz[i]):
            sustituciones[variable] = sp.Rational(str(dato))
        valor = funcion.subs(sustituciones)
        resta = ys[i] - valor
        terminos_error.append(resta**2)

    sumatoria = sp.Add(*terminos_error, evaluate=False)
    sumatoria_reducida = sp.expand(sumatoria)

    # 4. Derivamos el error respecto de cada coeficiente y lo igualamos a cero.
    ecuaciones = []
    for coeficiente in coeficientes:
        derivada_parcial = sp.diff(sumatoria_reducida, coeficiente)
        ecuacion = sp.Eq(derivada_parcial, 0)
        ecuaciones.append(ecuacion)

    solucion = sp.solve(ecuaciones, coeficientes, dict=True)[0]
    if len(solucion) != len(coeficientes):
        raise ValueError("No se obtuvo una solución única para los nueve coeficientes.")

    # 5. Evaluamos la suma de errores con la solución racional. Para devolver
    #    la fórmula, convertimos los coeficientes a números de punto flotante.
    error_total = float(sumatoria_reducida.subs(solucion))
    valores_decimales = {}
    for coeficiente in coeficientes:
        valores_decimales[coeficiente] = float(solucion[coeficiente])

    valores = np.array(list(valores_decimales.values()))
    funcion_ajustada = funcion.subs(valores_decimales)
    return valores, funcion_ajustada, error_total
