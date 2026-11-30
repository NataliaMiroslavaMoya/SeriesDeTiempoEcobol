
"""
API del modulo de analitica de EcoBol.
Integra resultados JSON, archivos CSV y mapa GeoJSON.
"""

import json
from pathlib import Path

import pandas as pd
from flask import Blueprint, jsonify, request


# ==================================================
# CONFIGURACION
# ==================================================

analitica_bp = Blueprint("analitica", __name__)

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
RESULTADOS_DIR = BASE_DIR / "resultados"
SERIES_DIR = RESULTADOS_DIR / "series"
OUTPUT_DIR = BASE_DIR / "output" 

# Archivos CSV que ya existen en el proyecto
ARCHIVOS_CSV = {
    "bolivia": "serie_mensual_bolivia.csv",
    "fuentes": "serie_mensual_por_fuente.csv",
    "conteos_fuentes": "conteos_observados_por_fuente.csv",
    "disponibilidad": "disponibilidad_por_fuente.csv",
    "areas": "series_mensuales_areas.csv",
    "departamentos": "series_mensuales_departamento.csv"
}


# ==================================================
# FUNCIONES PARA LEER ARCHIVOS
# ==================================================

def leer_json(nombre):
    """Lee un archivo JSON de la carpeta resultados."""

    archivo = RESULTADOS_DIR / nombre

    if not archivo.exists():
        return None

    try:
        with open(archivo, "r", encoding="utf-8") as f:
            return json.load(f)

    except (json.JSONDecodeError, OSError):
        return None


def leer_csv(nombre):
    """
    Lee un CSV de resultados y lo convierte a una lista
    de diccionarios compatible con jsonify.
    """

    archivo = SERIES_DIR / nombre

    if not archivo.exists():
        return None

    try:
        df = pd.read_csv(archivo)

        # Convertir NaN a null para que el JSON sea válido
        contenido = df.to_json(
            orient="records",
            force_ascii=False
        )

        return json.loads(contenido)

    except (OSError, ValueError, pd.errors.ParserError):
        return None


def obtener_areas_csv():
    """
    Obtiene los nombres de las áreas protegidas desde
    series_mensuales_areas.csv.

    Algunas filas pueden contener más de un nombre
    separado por comas.
    """

    datos = leer_csv(ARCHIVOS_CSV["areas"])

    if datos is None:
        return []

    areas = set()

    for fila in datos:
        nombre = fila.get("area_protegida")

        if not nombre:
            continue

        # Separar los nombres compuestos
        partes = str(nombre).split(",")

        for parte in partes:
            nombre_limpio = parte.strip()

            if nombre_limpio:
                areas.add(nombre_limpio)

    return sorted(areas)


def sumar_columna(datos, columna):
    """
    Suma una columna numérica.
    Devuelve None si no existen valores disponibles.
    """

    if not datos:
        return None

    valores = []

    for fila in datos:
        valor = fila.get(columna)

        if valor is None:
            continue

        try:
            valores.append(float(valor))
        except (TypeError, ValueError):
            continue

    if not valores:
        return None

    total = sum(valores)

    if total.is_integer():
        return int(total)

    return round(total, 2)


# ==================================================
# ESTADO DEL MODULO
# ==================================================

@analitica_bp.route("/api/analitica/estado", methods=["GET"])
def estado_analitica():

    csv_disponibles = {
        clave: (SERIES_DIR / archivo).exists()
        for clave, archivo in ARCHIVOS_CSV.items()
    }

    return jsonify({
        "estado": "correcto",
        "modulo": "EcoBol Analitica",

        "modulos": [
            "series_tiempo",
            "sentimientos",
            "anomalias",
            "predicciones",
            "mapa"
        ],

        "datos_disponibles": {
            "series": (RESULTADOS_DIR / "series.json").exists(),
            "predicciones": (RESULTADOS_DIR / "predicciones.json").exists(),
            "sentimientos": (RESULTADOS_DIR / "sentimientos.json").exists(),
            "anomalias": (RESULTADOS_DIR / "anomalias.json").exists(),
            "csv": all(csv_disponibles.values()),
            "mapa": (
                RESULTADOS_DIR /
                "mapas" /
                "alertas_bolivia_optimizado.geojson"
            ).exists()
        },

        "archivos_csv": csv_disponibles,

        "nota": "Los resultados se consultan desde los archivos procesados."
    })


# ==================================================
# AREAS PROTEGIDAS
# ==================================================

@analitica_bp.route("/api/analitica/areas", methods=["GET"])
def obtener_areas():

    areas = obtener_areas_csv()

    return jsonify({
        "estado": "correcto" if areas else "sin_datos",
        "total": len(areas),
        "areas": areas
    })


# ==================================================
# NUEVO ENDPOINT GENERAL DEL DASHBOARD
# ==================================================

@analitica_bp.route("/api/analitica/dashboard", methods=["GET"])
def obtener_dashboard():

    # Leer los seis archivos CSV
    bolivia = leer_csv(ARCHIVOS_CSV["bolivia"])
    fuentes = leer_csv(ARCHIVOS_CSV["fuentes"])
    conteos_fuentes = leer_csv(ARCHIVOS_CSV["conteos_fuentes"])
    disponibilidad = leer_csv(ARCHIVOS_CSV["disponibilidad"])
    areas = leer_csv(ARCHIVOS_CSV["areas"])
    departamentos = leer_csv(ARCHIVOS_CSV["departamentos"])

    archivos = {
        "bolivia": bolivia,
        "fuentes": fuentes,
        "conteos_fuentes": conteos_fuentes,
        "disponibilidad": disponibilidad,
        "areas": areas,
        "departamentos": departamentos
    }

    # Identificar archivos faltantes
    faltantes = [
        clave
        for clave, contenido in archivos.items()
        if contenido is None
    ]

    # Calcular indicadores nacionales
    total_alertas = sumar_columna(
        bolivia,
        "cantidad_alertas"
    )

    total_superficie = sumar_columna(
        bolivia,
        "superficie_alertas_ha"
    )

    # Calcular totales por fuente utilizando
    # los conteos observados, no los valores NaN.
    total_fan = sumar_columna(
        conteos_fuentes,
        "FAN"
    )

    total_glad = sumar_columna(
        conteos_fuentes,
        "GLAD"
    )

    # Construir respuesta
    respuesta = {
        "estado": "correcto" if not faltantes else "datos_incompletos",

        "mensaje": (
            "Datos del dashboard cargados correctamente."
            if not faltantes
            else "Algunos archivos CSV no están disponibles."
        ),

        "archivos_faltantes": faltantes,

        "indicadores": {
            "total_alertas": total_alertas,
            "superficie_total_ha": total_superficie,
            "total_alertas_fan": total_fan,
            "total_alertas_glad": total_glad,
            "cantidad_areas_protegidas": len(
                obtener_areas_csv()
            ),
            "cantidad_departamentos": (
                len({
                    fila.get("department")
                    for fila in departamentos
                    if fila.get("department")
                })
                if departamentos is not None
                else 0
            )
        },

        "series_temporales": {
            "bolivia": bolivia,
            "por_fuente": fuentes,
            "conteos_observados": conteos_fuentes
        },

        "disponibilidad": disponibilidad,

        "areas_protegidas": {
            "nombres": obtener_areas_csv(),
            "series": areas
        },

        "departamentos": departamentos,

        "nota": (
            "Los valores no disponibles se conservan como null. "
            "Las series de áreas protegidas pueden contener nombres "
            "compuestos y no deben sumarse sin revisar posibles "
            "duplicaciones."
        )
    }

    return jsonify(respuesta)



# ==================================================
# SERIES DE TIEMPO
# ==================================================

@analitica_bp.route("/api/analitica/series", methods=["GET"])
def analizar_series():

    resultado = leer_json("series.json")

    if resultado is None:
        return jsonify({
            "estado": "sin_datos",
            "mensaje": "Todavia no existen resultados de series de tiempo."
        }), 404

    # Comprobar que el archivo tenga la estructura esperada
    historico = resultado.get("historico", {})

    if not isinstance(historico, dict):
        return jsonify({
            "estado": "error",
            "mensaje": "La estructura del historico no es valida."
        }), 500

    periodos = historico.get("periodos", [])
    alertas = historico.get("cantidad_alertas", [])
    superficie = historico.get("superficie_alertas_ha", [])

    if not (
        len(periodos) == len(alertas) == len(superficie)
    ):
        return jsonify({
            "estado": "error",
            "mensaje": "Los periodos y las series tienen longitudes diferentes."
        }), 500

    return jsonify({
        "estado": "correcto",
        "mensaje": "Series de tiempo cargadas correctamente.",
        "datos": resultado
    })

# ==================================================
# PREDICCIONES
# ==================================================

@analitica_bp.route("/api/analitica/predicciones", methods=["GET"])
def obtener_predicciones():

    resultado = leer_json("predicciones.json")

    if resultado is None:
        return jsonify({
            "estado": "sin_datos",
            "mensaje": "Todavia no existen predicciones."
        })

    return jsonify(resultado)



# ==================================================
# SENTIMIENTOS
# ==================================================

@analitica_bp.route("/api/analitica/sentimientos", methods=["GET"])
def analizar_sentimientos():

    archivo_clasificados = OUTPUT_DIR / "sentimientos_clasificados.csv"
    archivo_resumen = OUTPUT_DIR / "resumen_sentimientos.csv"
    archivo_mensual = OUTPUT_DIR / "sentimientos_mensuales.csv"

    # Comprobar que exista el resultado principal
    if not archivo_clasificados.exists():
        return jsonify({
            "estado": "sin_datos",
            "mensaje": "Todavía no existen comentarios clasificados. Ejecuta el análisis en R."
        }), 404

    try:
        # Leer los resultados generados por R
        df = pd.read_csv(archivo_clasificados)
        df = df.fillna("")

        # Comprobar las columnas necesarias
        columnas = {"comentario", "clasificacion"}

        if not columnas.issubset(df.columns):
            return jsonify({
                "estado": "error",
                "mensaje": "El CSV de comentarios no contiene las columnas necesarias."
            }), 500

        total = len(df)

        # Distribución general de sentimientos
        conteos = (
            df["clasificacion"]
            .astype(str)
            .str.lower()
            .value_counts()
        )

        resumen = []

        for sentimiento in ["positivo", "negativo", "neutral"]:
            cantidad = int(conteos.get(sentimiento, 0))

            porcentaje = (
                round(cantidad / total * 100, 2)
                if total > 0 else 0
            )

            resumen.append({
                "sentimiento": sentimiento,
                "cantidad": cantidad,
                "porcentaje": porcentaje
            })

        # Leer resumen por módulo
        por_modulo = []

        if archivo_resumen.exists():
            modulo_df = pd.read_csv(archivo_resumen)
            modulo_df = modulo_df.fillna("")

            por_modulo = json.loads(
                modulo_df.to_json(
                    orient="records",
                    force_ascii=False
                )
            )

        # Leer evolución mensual
        mensual = []

        if archivo_mensual.exists():
            mensual_df = pd.read_csv(archivo_mensual)
            mensual_df = mensual_df.fillna("")

            mensual = json.loads(
                mensual_df.to_json(
                    orient="records",
                    force_ascii=False
                )
            )

        # Convertir los comentarios a registros JSON
        registros = json.loads(
            df.to_json(
                orient="records",
                force_ascii=False
            )
        )

        return jsonify({
            "estado": "correcto",
            "metodo": "Clasificación léxica basada en diccionario",
            "total_comentarios": total,
            "total_categorias": len(conteos),
            "resumen": resumen,
            "distribucion": resumen,
            "por_modulo": por_modulo,
            "mensual": mensual,
            "registros": registros,
            "advertencia": (
                "Clasificación léxica básica. Puede presentar limitaciones "
                "ante negaciones, ironía y expresiones cuyo significado "
                "depende del contexto."
            )
        })

    except (OSError, ValueError, pd.errors.ParserError) as error:
        return jsonify({
            "estado": "error",
            "mensaje": "No se pudieron procesar los resultados de sentimientos.",
            "detalle": str(error)
        }), 500


# ==================================================
# DETECCION DE ANOMALIAS
# ==================================================

@analitica_bp.route("/api/analitica/anomalias", methods=["GET"])
def detectar_anomalias():

    resultado = leer_json("anomalias.json")

    if resultado is None:
        return jsonify({
            "estado": "sin_datos",
            "mensaje": "Todavia no existen resultados de anomalias."
        })

    return jsonify(resultado)


# ==================================================
# MAPA INTERACTIVO DE BOLIVIA
# ==================================================

@analitica_bp.route("/api/analitica/mapa", methods=["GET"])
def obtener_mapa():

    archivo_geojson = (
        RESULTADOS_DIR /
        "mapas" /
        "alertas_bolivia_optimizado.geojson"
    )

    if not archivo_geojson.exists():
        return jsonify({
            "estado": "sin_datos",
            "mensaje": "No se encontró el GeoJSON optimizado."
        }), 404

    try:
        with open(archivo_geojson, "r", encoding="utf-8") as archivo:
            datos = json.load(archivo)

        if datos.get("type") != "FeatureCollection":
            return jsonify({
                "estado": "error",
                "mensaje": "Estructura GeoJSON no válida."
            }), 500

        return jsonify(datos)

    except (json.JSONDecodeError, OSError) as error:
        return jsonify({
            "estado": "error",
            "mensaje": "Error al leer el mapa.",
            "detalle": str(error)
        }), 500
