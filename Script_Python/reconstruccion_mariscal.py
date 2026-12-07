"""Reconstrucción histórica Mariscal 84071: métodos numéricos y Open-Meteo.

Un único programa principal. No ejecuta trabajos al importarse.
Calibración 2018-2022, selección 2023-2024 y prueba 2025-2026.
Solo se rellenan las siete variables seleccionadas y solo sus celdas vacías.
"""

from __future__ import annotations
import argparse
import hashlib
import io
import json
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.parse import urlencode
from concurrent.futures import ThreadPoolExecutor
import time
import numpy as np
import pandas as pd

VARIABLES = ("temp", "rhum", "wspd", "wdir", "pres", "cldc", "prcp")
FUENTE = {
    "temp": "era5",
    "wdir": "era5",
    "cldc": "era5",
    "rhum": "ifs",
    "wspd": "ifs",
    "pres": "ifs",
    "prcp": "ifs",
}
SHA_ORIGINAL = "9418a42d0e0bf7cbd7eb506dfd0850a71007bbeb849c0a3d681551013dd04090"
MAPAS = {
    "era5": {
        "temperature_2m": "temp",
        "wind_direction_10m": "wdir",
        "cloud_cover": "cloud_cover_pct",
    },
    "ifs": {
        "relative_humidity_2m": "rhum",
        "wind_speed_10m": "wspd",
        "pressure_msl": "pres",
        "precipitation": "prcp",
    },
}


def descargar_fuentes(carpeta: Path) -> None:
    """Consulta dos productos fijos, guarda respuestas exactas y metadatos.

    Coordenadas del antiguo aeropuerto, elevación 2811 m, UTC y unidades
    explícitas. Los JSON conservados permiten reproducir sin nuevas consultas.
    """
    carpeta.mkdir(parents=True, exist_ok=True)
    for producto, columnas in MAPAS.items():
        base = {
            "latitude": -0.15,
            "longitude": -78.4833,
            "elevation": 2811,
            "hourly": ",".join(columnas),
            "models": "era5" if producto == "era5" else "ecmwf_ifs",
            "timezone": "UTC",
            "temperature_unit": "celsius",
            "wind_speed_unit": "kmh",
            "precipitation_unit": "mm",
            "cell_selection": "land",
        }

        def anual(year):
            parametros = base | {
                "start_date": max("2018-11-12", f"{year}-01-01"),
                "end_date": min("2026-11-11", f"{year}-12-31"),
            }
            url = "https://archive-api.open-meteo.com/v1/archive?" + urlencode(
                parametros
            )
            cache = carpeta / f"{producto}_{year}_raw.json"
            if cache.exists():
                raw = cache.read_bytes()
            else:
                for intento in range(3):
                    try:
                        with urlopen(
                            Request(
                                url,
                                headers={
                                    "User-Agent": "Mariscal academic numerical reconstruction"
                                },
                            ),
                            timeout=60,
                        ) as response:
                            raw = response.read()
                        break
                    except Exception:
                        if intento == 2:
                            raise
                        time.sleep(2)
                cache.write_bytes(raw)
            data = json.loads(raw)
            if data.get("error"):
                raise ValueError(data)
            if data.get("utc_offset_seconds") != 0:
                raise ValueError("Se requiere UTC")
            print(producto, year, len(data["hourly"]["time"]), "horas", flush=True)
            return data, {
                "url": url,
                "parametros": parametros,
                "sha256_respuesta": hashlib.sha256(raw).hexdigest(),
                **{k: v for k, v in data.items() if k != "hourly"},
            }

        with ThreadPoolExecutor(max_workers=2) as executor:
            respuestas = list(executor.map(anual, range(2018, 2027)))
        unidades = respuestas[0][0]["hourly_units"]
        esperadas = {
            "temperature_2m": "°C",
            "wind_direction_10m": "°",
            "cloud_cover": "%",
            "relative_humidity_2m": "%",
            "wind_speed_10m": "km/h",
            "pressure_msl": "hPa",
            "precipitation": "mm",
        }
        for variable in columnas:
            if unidades[variable] != esperadas[variable]:
                raise ValueError(("Unidad inesperada", variable, unidades[variable]))
        partes = []
        for data, meta in respuestas:
            if data["hourly_units"] != unidades:
                raise ValueError("Las unidades cambiaron entre consultas")
            valores = {"time_UTC": data["hourly"]["time"]}
            valores.update(
                {
                    nombre: data["hourly"][variable]
                    for variable, nombre in columnas.items()
                }
            )
            partes.append(pd.DataFrame(valores))
        df = pd.concat(partes, ignore_index=True)
        if producto == "era5":
            # Octas enteras: redondeo de medias hacia arriba, sin escalar originales.
            df["cldc"] = np.floor(df.cloud_cover_pct * 8 / 100 + 0.5)
        df.to_csv(carpeta / f"{producto}.csv", index=False)
        metadata = {
            "producto": producto,
            "solicitudes": [r[1] for r in respuestas],
            "conversion_nubosidad": "floor(cloud_cover_pct*8/100+0.5)",
            "nota": "Coordenadas de celda devueltas pueden diferir de la estación; elevation controla downscaling.",
        }
        (carpeta / f"{producto}_metadata.json").write_text(
            json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        print(producto, len(df), "filas; nulos", df.isna().sum().to_dict(), flush=True)


def leer_original(path: Path):
    """Lee valores y texto original; ignora únicamente filas totalmente vacías."""
    raw = path.read_bytes()
    huella = hashlib.sha256(raw).hexdigest()
    if huella != SHA_ORIGINAL:
        raise ValueError(
            "El CSV no es el original evaluado; revisar antes de ejecutar."
        )
    texto = pd.read_csv(io.BytesIO(raw), dtype=str, keep_default_na=False)
    vacias = texto.apply(lambda c: c.str.strip().eq("")).all(axis=1)
    texto = texto.loc[~vacias].reset_index(drop=True)
    tiempos = pd.DatetimeIndex(pd.to_datetime(texto.time, utc=True, errors="raise"))
    if tiempos.isna().any() or tiempos.duplicated().any() or not tiempos.is_monotonic_increasing:  # type: ignore
        raise ValueError("Fechas inválidas, duplicadas o desordenadas")
    if not ((tiempos[1:] - tiempos[:-1]) == pd.Timedelta(hours=1)).all():
        raise ValueError("Se requiere continuidad horaria")
    if len(texto) != 70128 or len(texto.columns) != 12:
        raise ValueError("Dimensiones distintas de la fuente evaluada")
    numerico = pd.DataFrame(index=tiempos)
    for c in VARIABLES:
        numerico[c] = pd.to_numeric(
            texto[c].replace("", np.nan), errors="raise"
        ).to_numpy(dtype=float)
    if np.isinf(numerico.to_numpy()).any():
        raise ValueError("Hay valores infinitos")
    return (
        texto,
        numerico,
        {"sha256": huella, "filas_vacias_ignoradas": int(vacias.sum())},
    )


def leer_fuentes(carpeta: Path, index: pd.DatetimeIndex):
    """Alinea por clave fecha UTC y conserva ausencias; nunca une por posición."""
    externos = pd.DataFrame(index=index)
    for producto in MAPAS:
        df = pd.read_csv(carpeta / f"{producto}.csv")
        fechas = pd.DatetimeIndex(
            pd.to_datetime(df.pop("time_UTC"), utc=True, errors="raise")
        )
        if fechas.duplicated().any():
            raise ValueError("Duplicados en " + producto)
        df.index = fechas
        for variable in VARIABLES:
            if FUENTE[variable] == producto:
                externos[variable] = df[variable].reindex(index)
    return externos


def transformar(valores, variable, b=0.0):
    """Transformación final que TAMBIÉN se evalúa en validación.

    RH se acota [0,100]; viento no negativo y conserva calmas modeladas
    exactamente iguales a cero. Nubosidad se acota y redondea a octas.
    No se añade b a precipitación ni a dirección.
    """
    raw = np.asarray(valores, dtype=float)
    z = raw + b
    if variable == "rhum":
        z = np.clip(z, 0, 100)
    elif variable == "wspd":
        z = np.where(raw == 0, 0, np.maximum(z, 0))
    elif variable == "cldc":
        z = np.floor(np.clip(z, 0, 8) + 0.5)
    elif variable == "wdir":
        if b:
            raise ValueError("No se aplica sesgo aditivo a ángulos")
        z = np.mod(raw, 360)
    elif variable == "prcp":
        if b:
            raise ValueError("No se añade lluvia artificial mediante sesgo")
        z = np.where(raw >= 0, raw, np.nan)
    return z


def particiones(index):
    """Cortes UTC fijos; no se reajustan parámetros con prueba."""
    return {
        "calibracion": index < pd.Timestamp("2023-01-01", tz="UTC"),
        "validacion": (index >= pd.Timestamp("2023-01-01", tz="UTC"))
        & (index < pd.Timestamp("2025-01-01", tz="UTC")),
        "prueba": index >= pd.Timestamp("2025-01-01", tz="UTC"),
    }


def calibrar_correcciones(original, externo):
    """b=media(original-externo) en calibración; acepta solo mejora en validación.

    Se evalúa el candidato completo, incluyendo límites y calma, con las mismas
    observaciones que la fuente directa. Dirección y precipitación no se corrigen.
    """
    fases = particiones(original.index)
    filas = []
    coef = []
    elegidas = {}
    modelos = {}
    for variable in VARIABLES:
        y = original[variable].to_numpy()
        raw = externo[variable].to_numpy()
        finitos = np.isfinite(y) & np.isfinite(raw)
        if variable == "wdir":
            finitos &= np.isfinite(original.wspd.to_numpy()) & (
                original.wspd.to_numpy() > 0
            )
        cal = fases["calibracion"] & finitos
        aplica = variable not in ("wdir", "prcp")
        b = float(np.mean(y[cal] - raw[cal])) if aplica and cal.any() else np.nan
        candidatos = {"externo_directo": transformar(raw, variable)}
        if aplica and np.isfinite(b):
            candidatos["externo_aditivo_fisico"] = transformar(raw, variable, b)
        datos = {}
        for fase, mascara in fases.items():
            m = mascara & finitos
            for metodo, z in candidatos.items():
                mm = m & np.isfinite(z)
                r = metricas(errores(y[mm], z[mm], variable == "wdir"))
                fila = {
                    "experimento": "fuente_coincidente",
                    "variable": variable,
                    "particion": fase,
                    "duracion_h": 0,
                    "metodo": metodo,
                    **r,
                    "dias_distintos": int(original.index[mm].floor("D").nunique()),
                    "fuente": FUENTE[variable],
                }
                filas.append(fila)
                datos[(fase, metodo)] = r
        base = datos[("validacion", "externo_directo")]
        mejora = False
        if "externo_aditivo_fisico" in candidatos:
            cor = datos[("validacion", "externo_aditivo_fisico")]
            mejora = bool(
                base["n"] > 0
                and cor["n"] == base["n"]
                and cor["MAE"] < base["MAE"]
                and cor["RMSE"] <= base["RMSE"]
            )
        elegido = "externo_aditivo_fisico" if mejora else "externo_directo"
        elegidas[variable] = elegido
        modelos[variable] = candidatos[elegido]
        ncal = int(cal.sum())
        idx = original.index[cal]
        coef.append(
            {
                "variable": variable,
                "fuente": FUENTE[variable],
                "b": b,
                "n_calibracion": ncal,
                "primera_calibracion_UTC": idx.min().isoformat() if ncal else "",
                "ultima_calibracion_UTC": idx.max().isoformat() if ncal else "",
                "correccion_aplicable": aplica,
                "correccion_seleccionada": mejora,
                "metodo_externo_elegido": elegido,
                "n_validacion": base["n"],
                "MAE_validacion_directo": base["MAE"],
                "MAE_validacion_candidato": datos.get(
                    ("validacion", "externo_aditivo_fisico"), {}
                ).get("MAE", np.nan),
                "mejora_MAE_validacion_pct": (
                    100
                    * (base["MAE"] - datos[("validacion", elegido)]["MAE"])
                    / base["MAE"]
                    if base["MAE"]
                    else np.nan
                ),
                "ajustes_fisicos_calibracion": (
                    int(
                        np.sum(
                            np.isfinite(raw)
                            & fases["calibracion"]
                            & (
                                ~np.isclose(
                                    candidatos.get("externo_aditivo_fisico", raw),  # type: ignore
                                    raw + b,
                                    equal_nan=True,
                                )  # type: ignore
                            )
                        )
                    )
                    if aplica
                    else 0
                ),
            }
        )  # type: ignore
    return pd.DataFrame(coef), pd.DataFrame(filas), elegidas, modelos


def comparar_interpolaciones(original, externos_elegidos, nombres):
    """Mismas máscaras, referencias y n para interpolación y fuente externa.

    Temperatura exige cuatro horas originales a cada lado para ambos métodos.
    Las reglas se seleccionan por MAE de validación; RMSE resuelve empates.
    """
    _, detalle, casos, soportes = evaluar(original)
    bases = detalle.drop_duplicates(["caso_id", "indice_original"])
    externos = []
    for variable, g in bases.groupby("variable"):
        idx = g.indice_original.to_numpy(dtype=int)
        z = np.asarray(externos_elegidos[variable])[idx]
        errors = errores(g.referencia.to_numpy(), z, variable == "wdir")
        for (_, r), pred, err in zip(g.iterrows(), z, errors):
            externos.append(
                {
                    **r.to_dict(),
                    "metodo": nombres[variable],
                    "estimado": pred,
                    "error": err,
                }
            )
    conjunto = pd.concat([detalle, pd.DataFrame(externos)], ignore_index=True)
    # Excluir de TODOS los candidatos un objetivo sin fuente externa disponible.
    cobertura = bases.copy()
    cobertura["finito_externo"] = [
        np.isfinite(externos_elegidos[r.variable][int(r.indice_original)])
        for _, r in bases.iterrows()
    ]
    validas = set(
        zip(
            cobertura.loc[cobertura.finito_externo, "caso_id"],
            cobertura.loc[cobertura.finito_externo, "indice_original"],
        )
    )
    conjunto = conjunto[[(r.caso_id, int(r.indice_original)) in validas for r in conjunto.itertuples()]]  # type: ignore
    filas = []
    for (v, fase, l, metodo), g in conjunto.groupby(
        ["variable", "particion", "duracion_h", "metodo"]
    ):
        filas.append(
            {
                "experimento": "hueco_oculto",
                "variable": v,
                "particion": fase,
                "duracion_h": int(l),  # type: ignore
                "metodo": metodo,
                "bloques": g.caso_id.nunique(),
                **metricas(g.error),
            }
        )
    tabla = pd.DataFrame(filas)
    reglas = {}
    politica = []
    for (v, l), g in tabla[tabla.particion == "validacion"].groupby(
        ["variable", "duracion_h"]
    ):
        externo = g[g.metodo == nombres[v]].iloc[0]
        ganador = g.sort_values(["MAE", "RMSE", "metodo"]).iloc[0]
        reglas[(v, int(l))] = str(ganador.metodo)  # type: ignore
        politica.append(
            {
                "variable": v,
                "duracion_h": int(l),  # type: ignore
                "metodo_elegido": str(ganador.metodo),  # type: ignore
                "n_validacion": int(ganador.n),
                "MAE_validacion": ganador.MAE,
                "RMSE_validacion": ganador.RMSE,
                "mejora_MAE_vs_externo_pct": (
                    100 * (externo.MAE - ganador.MAE) / externo.MAE
                    if externo.MAE
                    else np.nan
                ),
            }
        )
    return tabla, conjunto, casos, soportes, reglas, pd.DataFrame(politica)


def reconstruir(original_texto, original, externo, modelos, nombres, reglas):
    """Rellena SOLO vacíos originales, sin reutilizar las estimaciones como nodos.

    Si el contexto no permite el método seleccionado, usa la fuente externa
    previamente elegida. Una fuente ausente deja pendiente; nunca fabrica cero.
    """
    salida = original_texto.copy(deep=True)
    procedencia = []
    inventario = []
    tiempos = original.index
    n = len(original)
    for v in VARIABLES:
        y = original[v].to_numpy()
        raw = externo[v].to_numpy()
        for bid, (s, e) in enumerate(detectar_huecos(y), 1):
            l = e - s
            metodo = reglas.get((v, l), nombres[v])
            razon = ""
            pred = None
            nodos = np.array([], dtype=int)
            extremos = s > 0 and e < n and np.isfinite(y[s - 1]) and np.isfinite(y[e])
            if metodo in ("lineal", "lagrange4", "circular"):
                if not extremos:
                    razon = "sin_extremos_originales"
                elif v == "temp" and not (
                    s >= 4
                    and e + 4 <= n
                    and np.isfinite(y[s - 4 : s]).all()
                    and np.isfinite(y[e : e + 4]).all()
                ):
                    razon = "contexto_distinto_del_validado"
                elif v == "wdir" and not (
                    (
                        original.wspd.iloc[np.r_[s - 1, s:e, e]].notna()
                        & (original.wspd.iloc[np.r_[s - 1, s:e, e]] > 0)
                    ).all()
                ):
                    razon = "calma_o_velocidad_desconocida"
                else:
                    try:
                        q = np.arange(l, dtype=float)
                        if metodo == "lagrange4":
                            nodos = elegir_nodos(y, s, e)
                            pred = interpolacion_lagrange(nodos - s, y[nodos], q)
                        elif metodo == "circular":
                            nodos = np.array([s - 1, e])
                            pred = interpolacion_circular(-1, y[s - 1], l, y[e], q)
                        else:
                            nodos = np.array([s - 1, e])
                            pred = interpolacion_lineal(-1, y[s - 1], l, y[e], q)
                    except ValueError as ex:
                        razon = str(ex)
                if pred is None:
                    metodo = nombres[v]
            if pred is None:
                pred = np.asarray(modelos[v])[s:e]
            if metodo in ("lineal", "lagrange4", "circular"):
                info_nodos = [
                    {
                        "time_UTC": tiempos[i].isoformat(),
                        "x_h": int(i - s),
                        "y": float(y[i]),
                    }
                    for i in nodos
                ]
            else:
                info_nodos = []
            for j, i in enumerate(range(s, e)):
                valor = float(pred[j])
                estado = (
                    "rellenado"
                    if np.isfinite(valor)
                    else "pendiente_fuente_sin_cobertura"
                )
                if np.isfinite(valor):
                    salida.at[i, v] = str(int(valor)) if v == "cldc" else repr(valor)
                calma = bool(
                    v == "wdir"
                    and pd.notna(original.wspd.iloc[i])
                    and original.wspd.iloc[i] == 0
                )
                procedencia.append(
                    {
                        "time_UTC": tiempos[i].isoformat(),
                        "variable": v,
                        "bloque_id": bid,
                        "duracion_h": l,
                        "valor_original": "",
                        "valor_reconstruido": valor,
                        "metodo": metodo,
                        "fuente": "originales_del_CSV" if info_nodos else FUENTE[v],
                        "valor_externo_sin_corregir": (
                            raw[i] if not info_nodos else np.nan
                        ),
                        "motivo_fallback": razon,
                        "estado": estado,
                        "direccion_no_interpretable_en_calma": calma,
                        "oscilacion_fuera_envolvente_nodos": bool(
                            info_nodos
                            and metodo == "lagrange4"
                            and (valor < np.min(y[nodos]) or valor > np.max(y[nodos]))
                        ),
                        "nodos_originales_json": json.dumps(
                            info_nodos, ensure_ascii=False
                        ),
                        "error_real": "desconocido",
                    }
                )
            inventario.append(
                {
                    "variable": v,
                    "bloque_id": bid,
                    "inicio_UTC": tiempos[s].isoformat(),
                    "fin_UTC": tiempos[e - 1].isoformat(),
                    "duracion_h": l,
                    "extremos_disponibles": bool(extremos),
                    "metodo_aplicado": metodo,
                    "motivo_fallback": razon,
                    "valor_original_anterior": y[s - 1] if s > 0 else np.nan,
                    "valor_original_posterior": y[e] if e < n else np.nan,
                }
            )
    return salida, pd.DataFrame(procedencia), pd.DataFrame(inventario)


def evaluar_lluvia(original, externo):
    """Horas lluviosas/seca y sumas UTC en días con 24 pares originales finitos.

    La API ya entrega milímetros de la hora precedente: NO se diferencia otra vez.
    No demuestra por sí sola el extremo temporal del acumulado de Meteostat.
    """
    filas = []
    diarios = []
    y = original.prcp.to_numpy()
    z = externo.prcp.to_numpy()
    for fase, mascara in particiones(original.index).items():
        m = mascara & np.isfinite(y) & np.isfinite(z)
        for nombre, sub in [
            ("todas_horas", m),
            ("referencia_lluviosa", m & (y > 0)),
            ("referencia_seca", m & (y == 0)),
        ]:
            r = metricas(z[sub] - y[sub])
            filas.append(
                {
                    "particion": fase,
                    "subconjunto": nombre,
                    **r,
                    "fraccion_con_lluvia_modelada": (
                        float(np.mean(z[sub] > 0)) if sub.any() else np.nan
                    ),
                }
            )
        pares = pd.DataFrame(
            {
                "dia": original.index[m].floor("D"),
                "original_mm": y[m],
                "modelo_mm": z[m],
            }
        )
        agg = pares.groupby("dia").agg(
            n=("original_mm", "size"),
            original_mm=("original_mm", "sum"),
            modelo_mm=("modelo_mm", "sum"),
        )
        agg = agg[agg.n == 24].copy()
        agg["error_mm"] = agg.modelo_mm - agg.original_mm
        agg["particion"] = fase
        diarios.append(agg.reset_index())
        filas.append(
            {
                "particion": fase,
                "subconjunto": "acumulado_diario_24pares",
                **metricas(agg.error_mm),
                "suma_original_mm": agg.original_mm.sum(),
                "suma_modelada_mm": agg.modelo_mm.sum(),
            }
        )
    return pd.DataFrame(filas), pd.concat(diarios, ignore_index=True)


def ejecutar(original_path, fuentes, salida):
    """Coordina lectura, validación, selección y reconstrucción auditable."""
    if salida.exists():
        raise FileExistsError("La carpeta de resultados debe ser nueva: " + str(salida))
    texto, original, meta = leer_original(original_path)
    externo = leer_fuentes(fuentes, original.index)  # type: ignore
    coef, met_fuentes, nombres, modelos = calibrar_correcciones(original, externo)
    print("Correcciones seleccionadas", nombres, flush=True)
    met_interp, detalle, mascaras, soportes, reglas, politica = (
        comparar_interpolaciones(original, modelos, nombres)
    )
    print("Política de validación", politica.to_dict("records"), flush=True)
    final, procedencia, bloques = reconstruir(
        texto, original, externo, modelos, nombres, reglas
    )
    lluvia, diarios = evaluar_lluvia(original, externo)  # type: ignore
    for c in texto.columns:
        conocidas = texto[c].ne("")
        if not final.loc[conocidas, c].equals(texto.loc[conocidas, c]):
            raise AssertionError("Se alteraron originales de " + c)
        if c not in VARIABLES and not final[c].equals(texto[c]):
            raise AssertionError("Se alteró columna fuera del alcance")
    nulos_finales = {
        v: int(pd.to_numeric(final[v].replace("", np.nan), errors="raise").isna().sum())
        for v in VARIABLES
    }
    if hashlib.sha256(original_path.read_bytes()).hexdigest() != meta["sha256"]:
        raise AssertionError("Cambió la fuente")
    meta.update(
        {
            "filas": len(final),
            "columnas": list(final.columns),
            "faltantes_iniciales": original.isna().sum().to_dict(),
            "faltantes_finales": nulos_finales,
            "celdas_registradas": len(procedencia),
            "celdas_rellenadas": int((procedencia.estado == "rellenado").sum()),
            "observaciones_originales_modificadas": 0,
            "fuente_original_modificada": False,
            "metodos_aplicados": procedencia.groupby(["variable", "metodo"])
            .size()
            .to_dict(),
            "calmas_direccion_marcadas": int(
                procedencia.direccion_no_interpretable_en_calma.sum()
            ),
            "calibracion": "2018-11-12/2022-12-31 UTC",
            "validacion": "2023-2024 UTC",
            "prueba": "2025-2026 UTC",
            "convencion_precipitacion": "Alineación por etiqueta UTC; API suma hora precedente; extremo Meteostat no certificado.",
            "nota_fuente": "CSV sin *_source: referencia disponible, no sensor puro acreditado.",
            "version_numpy": np.__version__,
            "version_pandas": pd.__version__,
        }
    )
    meta["metodos_aplicados"] = {
        f"{v}:{m}": int(n) for (v, m), n in meta["metodos_aplicados"].items()
    }
    salida.mkdir(parents=True, exist_ok=False)
    final.to_csv(salida / "mariscal_dataset_completo.csv", index=False)
    procedencia.to_csv(salida / "mariscal_procedencia.csv", index=False)
    bloques.to_csv(salida / "bloques_faltantes.csv", index=False)
    coef.to_csv(salida / "coeficientes_correccion.csv", index=False)
    comparacion = pd.concat([met_fuentes, met_interp], ignore_index=True)
    comparacion["mejora_MAE_vs_referencia_pct"] = np.nan
    for _, g in comparacion.groupby(
        ["experimento", "variable", "particion", "duracion_h"]
    ):
        base = g[g.metodo == "externo_directo"]
        if base.empty:
            base = g[g.metodo == nombres[g.variable.iloc[0]]]
        if len(base) and base.MAE.iloc[0] > 0:
            comparacion.loc[g.index, "mejora_MAE_vs_referencia_pct"] = (
                100 * (base.MAE.iloc[0] - g.MAE) / base.MAE.iloc[0]
            )
    comparacion.to_csv(salida / "comparacion_metodos.csv", index=False)
    politica.to_csv(salida / "politica_seleccionada.csv", index=False)
    detalle.to_csv(salida / "validacion_por_valor.csv", index=False)
    mascaras.to_csv(salida / "bloques_ocultados.csv", index=False)
    soportes.to_csv(salida / "soporte_huecos.csv", index=False)
    lluvia.to_csv(salida / "metricas_precipitacion.csv", index=False)
    diarios.to_csv(salida / "acumulados_diarios_comparables.csv", index=False)
    # Verificación adicional de la serialización y de las observaciones intactas.
    disco = pd.read_csv(
        salida / "mariscal_dataset_completo.csv", dtype=str, keep_default_na=False
    )
    if not disco.equals(final):
        raise AssertionError("La lectura de salida no reproduce el texto exportado")
    meta["sha256_resultado"] = hashlib.sha256(
        (salida / "mariscal_dataset_completo.csv").read_bytes()
    ).hexdigest()
    (salida / "auditoria_final.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(meta, ensure_ascii=False, indent=2), flush=True)
    return meta


PARTICIONES = {
    "validacion": ("2023-01-01", "2025-01-01"),
    "prueba": ("2025-01-01", "2026-11-12"),
}


def detectar_huecos(y):
    """Devuelve (inicio, fin exclusivo) de cada bloque NaN original."""
    delta = np.diff(np.r_[False, np.isnan(y), False].astype(np.int8))
    return [
        (int(a), int(b))
        for a, b in zip(np.flatnonzero(delta == 1), np.flatnonzero(delta == -1))
    ]


def interpolacion_lineal(x0, y0, x1, y1, x):
    """Recta entre extremos originales: y0+(y1-y0)*(x-x0)/(x1-x0)."""
    x = np.asarray(x, dtype=float)
    if x1 <= x0 or not np.isfinite([x0, y0, x1, y1]).all():
        raise ValueError("Extremos inválidos para interpolación lineal")
    if (x < x0).any() or (x > x1).any():
        raise ValueError("Se impide extrapolación lineal")
    return y0 + (y1 - y0) / (x1 - x0) * (x - x0)


def interpolacion_lagrange(x_nodos, y_nodos, x):
    """Suma explícita de cuatro bases; no usa biblioteca de interpolación."""
    xn = np.asarray(x_nodos, dtype=float)
    yn = np.asarray(y_nodos, dtype=float)
    x = np.asarray(x, dtype=float)
    if len(xn) != 4 or len(yn) != 4 or len(np.unique(xn)) != 4:
        raise ValueError("Se necesitan cuatro nodos distintos")
    if not np.isfinite(xn).all() or not np.isfinite(yn).all():
        raise ValueError("Nodos no finitos")
    if x.min() < xn.min() or x.max() > xn.max():
        raise ValueError("Se impide extrapolación de Lagrange")
    z = np.zeros(len(x), dtype=float)
    for j in range(4):
        base = np.ones(len(x), dtype=float)
        for k in range(4):
            if j != k:
                base *= (x - xn[k]) / (xn[j] - xn[k])
        z += yn[j] * base
    return z


def interpolacion_circular(x0, y0, x1, y1, x):
    """Interpolación sobre el arco mínimo, con resultado en [0,360)."""
    delta = ((y1 - y0 + 180.0) % 360.0) - 180.0
    # Con extremos exactamente opuestos, no existe un arco mínimo único.
    if np.isclose(abs(delta), 180.0, rtol=0.0, atol=1e-12):
        raise ValueError("Direcciones opuestas; arco mínimo no único")
    return np.mod(interpolacion_lineal(x0, y0, x1, y0 + delta, x), 360.0)


def errores(referencia, estimado, circular=False):
    e = np.asarray(estimado) - np.asarray(referencia)
    return (e + 180.0) % 360.0 - 180.0 if circular else e


def metricas(error):
    e = np.asarray(error, dtype=float)
    e = e[np.isfinite(e)]
    if len(e) == 0:
        return {"n": 0, "MAE": np.nan, "RMSE": np.nan, "sesgo": np.nan}
    return {
        "n": int(len(e)),
        "MAE": float(np.abs(e).mean()),
        "RMSE": float(np.sqrt(np.mean(e**2))),
        "sesgo": float(e.mean()),
    }


def elegir_nodos(original, inicio, fin):
    """Cuatro originales más próximos al centro; empates por orden temporal."""
    validos = np.flatnonzero(np.isfinite(original))
    pool = np.r_[validos[validos < inicio][-4:], validos[validos >= fin][:4]]
    centro = (inicio + fin - 1) / 2.0
    nodos = pool[np.argsort(np.abs(pool - centro), kind="stable")[:4]]
    return np.sort(nodos)


def evaluar(df, max_bloques=200, semilla=20261116):
    """Devuelve métricas, errores por valor, bloques y disponibilidad real.

    Para temperatura se exige contexto idéntico en las dos interpolaciones:
    cuatro valores originales contiguos a cada lado. En otras variables se
    exigen extremos originales contiguos. Las direcciones en calma se excluyen
    como objetivos y como extremos. Cada máscara se evalúa independientemente.
    """
    fechas = pd.DatetimeIndex(df.index)
    if fechas.tz is not None:
        fechas = fechas.tz_convert("UTC").tz_localize(None)
    rng = np.random.default_rng(semilla)
    filas = []
    casos = []
    soportes = []
    longitudes = {"temp": [2, 3, 4, 5]}
    for variable, limite in [("rhum", 12), ("wspd", 6), ("wdir", 2), ("pres", 2)]:
        if variable in df:
            y = df[variable].to_numpy(dtype=float)
            longitudes[variable] = sorted(
                {b - a for a, b in detectar_huecos(y) if b - a <= limite}
            )
    for variable, durations in longitudes.items():
        if variable not in df:
            continue
        y = df[variable].to_numpy(dtype=float)
        n = len(y)
        validos = np.isfinite(y)
        if variable == "wdir":
            if "wspd" not in df:
                continue
            velocidad = df.wspd.to_numpy(dtype=float)
            validos &= np.isfinite(velocidad) & (velocidad > 0)
        for inicio, fin in detectar_huecos(y):
            longitud = fin - inicio
            extremos = inicio > 0 and fin < n and validos[inicio - 1] and validos[fin]
            contexto4 = (
                inicio >= 4
                and fin + 4 <= n
                and validos[inicio - 4 : inicio].all()
                and validos[fin : fin + 4].all()
            )
            soportes.append(
                {
                    "variable": variable,
                    "inicio_UTC": fechas[inicio].isoformat(),
                    "fin_UTC": fechas[fin - 1].isoformat(),
                    "duracion_h": longitud,
                    "extremos_originales_contiguos": bool(extremos),
                    "cuatro_horas_originales_por_lado": bool(contexto4),
                    "valor_anterior": (
                        float(y[inicio - 1])
                        if inicio > 0 and validos[inicio - 1]
                        else None
                    ),
                    "valor_posterior": (
                        float(y[fin]) if fin < n and validos[fin] else None
                    ),
                }
            )
        for split, (lo, hi) in PARTICIONES.items():
            for longitud in durations:
                candidatos = np.flatnonzero((fechas >= lo) & (fechas < hi))  # type: ignore
                elegidos = []
                for s in rng.permutation(candidatos):
                    e = int(s + longitud)
                    s = int(s)
                    if s < 4 or e + 4 > n or fechas[e - 1] >= pd.Timestamp(hi):
                        continue
                    if not validos[s:e].all() or not validos[s - 1] or not validos[e]:
                        continue
                    if variable == "temp" and not validos[s - 4 : e + 4].all():
                        continue
                    if variable == "wdir":
                        delta = ((y[e] - y[s - 1] + 180) % 360) - 180
                        if np.isclose(abs(delta), 180, atol=1e-12, rtol=0):
                            continue
                    if any(abs(s - x) < longitud + 8 for x in elegidos):
                        continue
                    elegidos.append(s)
                    if len(elegidos) >= max_bloques:
                        break
                for s in sorted(elegidos):
                    e = s + longitud
                    q = np.arange(longitud, dtype=float)
                    x0 = -1.0
                    x1 = float(longitud)
                    metodo = "circular" if variable == "wdir" else "lineal"
                    fn = (
                        interpolacion_circular
                        if variable == "wdir"
                        else interpolacion_lineal
                    )
                    pred = {metodo: fn(x0, y[s - 1], x1, y[e], q)}
                    nodos = []
                    if variable == "temp":
                        # La máscara evita consultar los objetivos ocultos.
                        enmascarado = y.copy()
                        enmascarado[s:e] = np.nan
                        nodos = elegir_nodos(enmascarado, s, e)
                        pred["lagrange4"] = interpolacion_lagrange(
                            nodos - s, y[nodos], q
                        )
                    caso_id = f"{variable}_{split}_{longitud}_{s}"
                    casos.append(
                        {
                            "caso_id": caso_id,
                            "variable": variable,
                            "particion": split,
                            "duracion_h": longitud,
                            "inicio_UTC": fechas[s].isoformat(),
                            "fin_UTC": fechas[e - 1].isoformat(),
                            "extremo_izquierdo_UTC": fechas[s - 1].isoformat(),
                            "y_izquierdo": y[s - 1],
                            "extremo_derecho_UTC": fechas[e].isoformat(),
                            "y_derecho": y[e],
                            "nodos_indices": json.dumps([int(x) for x in nodos]),
                        }
                    )
                    for metodo, z in pred.items():
                        err = errores(y[s:e], z, variable == "wdir")
                        for offset, error in enumerate(err):
                            filas.append(
                                {
                                    "caso_id": caso_id,
                                    "variable": variable,
                                    "particion": split,
                                    "duracion_h": longitud,
                                    "metodo": metodo,
                                    "time_UTC": fechas[s + offset].isoformat(),
                                    "indice_original": s + offset,
                                    "referencia": y[s + offset],
                                    "estimado": float(z[offset]),
                                    "error": float(error),
                                }
                            )
    detalle = pd.DataFrame(filas)
    resumen = []
    for keys, g in detalle.groupby(["variable", "particion", "duracion_h", "metodo"]):
        resumen.append(
            dict(zip(["variable", "particion", "duracion_h", "metodo"], keys))
            | {"bloques": int(g.caso_id.nunique())}
            | metricas(g.error)
        )
    return pd.DataFrame(resumen), detalle, pd.DataFrame(casos), pd.DataFrame(soportes)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--original",
        type=Path,
        default=Path(__file__).parent / "fuentes" / "DataSet_Orginal_Mariscal.csv",
    )
    parser.add_argument(
        "--fuentes", type=Path, default=Path(__file__).parent / "fuentes"
    )
    parser.add_argument(
        "--salida", type=Path, default=Path(__file__).parent / "resultados"
    )
    parser.add_argument("--descargar", action="store_true")
    parser.add_argument("--solo-descargar", action="store_true")
    args = parser.parse_args()
    if args.descargar or args.solo_descargar:
        descargar_fuentes(args.fuentes)
    if args.solo_descargar:
        return
    ejecutar(args.original, args.fuentes, args.salida)


if __name__ == "__main__":
    main()
