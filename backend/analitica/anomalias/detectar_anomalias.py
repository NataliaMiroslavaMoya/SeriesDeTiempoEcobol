
from pathlib import Path
import json
import sys

import numpy as np
import pandas as pd
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt

from sklearn.ensemble import IsolationForest
from sklearn.neighbors import LocalOutlierFactor
from sklearn.preprocessing import RobustScaler


# =====================================================
# 1. RUTAS DEL PROYECTO
# =====================================================

BASE_DIR = Path(__file__).resolve().parents[3]

ARCHIVO_DATOS = (
    BASE_DIR
    / "backend"
    / "analitica"
    / "resultados"
    / "series"
    / "serie_mensual_bolivia.csv"
)

CARPETA_RESULTADOS = (
    BASE_DIR
    / "backend"
    / "analitica"
    / "resultados"
)

CARPETA_GRAFICAS = CARPETA_RESULTADOS / "graficas"
CARPETA_REPORTES = CARPETA_RESULTADOS / "reportes"

ARCHIVO_JSON = CARPETA_RESULTADOS / "anomalias.json"
ARCHIVO_CSV = CARPETA_RESULTADOS / "anomalias.csv"

ARCHIVO_REPORTE = (
    CARPETA_REPORTES / "reporte_anomalias.json"
)


# =====================================================
# 2. CONFIGURACION
# =====================================================

VARIABLES = [
    "cantidad_alertas",
    "superficie_alertas_ha"
]

UMBRAL_ZSCORE = 2.5
CONTAMINACION = 0.10
RANDOM_STATE = 42


# =====================================================
# 3. CREAR CARPETAS
# =====================================================

def crear_carpetas():

    CARPETA_GRAFICAS.mkdir(
        parents=True,
        exist_ok=True
    )

    CARPETA_REPORTES.mkdir(
        parents=True,
        exist_ok=True
    )


# =====================================================
# 4. CARGAR DATOS
# =====================================================

def cargar_datos():

    print("\nCARGANDO DATOS PARA DETECCION DE ANOMALIAS")

    if not ARCHIVO_DATOS.exists():

        raise FileNotFoundError(
            f"No se encontro el archivo: {ARCHIVO_DATOS}"
        )

    datos = pd.read_csv(
        ARCHIVO_DATOS,
        encoding="utf-8-sig"
    )

    columnas_requeridas = [
        "periodo",
        "cantidad_alertas",
        "superficie_alertas_ha"
    ]

    faltantes = [
        columna
        for columna in columnas_requeridas
        if columna not in datos.columns
    ]

    if faltantes:

        raise ValueError(
            f"Faltan columnas: {faltantes}"
        )

    if datos.empty:

        raise ValueError(
            "El archivo no contiene registros."
        )

    datos["periodo"] = pd.to_datetime(
        datos["periodo"],
        format="%Y-%m",
        errors="coerce"
    )

    for columna in VARIABLES:

        datos[columna] = pd.to_numeric(
            datos[columna],
            errors="coerce"
        )

    datos = datos.dropna(
        subset=columnas_requeridas
    ).copy()

    if len(datos) < 12:

        raise ValueError(
            "Se necesitan al menos 12 registros observados."
        )

    if datos["periodo"].duplicated().any():

        raise ValueError(
            "Existen periodos duplicados."
        )

    if (datos[VARIABLES] < 0).any().any():

        raise ValueError(
            "Se encontraron valores negativos."
        )

    datos = datos.sort_values(
        "periodo"
    ).reset_index(drop=True)

    print("Registros observados:", len(datos))

    print(
        "Periodo inicial:",
        datos["periodo"].min().strftime("%Y-%m")
    )

    print(
        "Periodo final:",
        datos["periodo"].max().strftime("%Y-%m")
    )

    return datos


# =====================================================
# 5. DETECCION Z-SCORE
# =====================================================

def detectar_zscore(datos):

    resultados = datos.copy()

    for variable in VARIABLES:

        promedio = resultados[variable].mean()

        desviacion = resultados[variable].std(
            ddof=0
        )

        if desviacion == 0:

            resultados[
                f"zscore_{variable}"
            ] = 0.0

        else:

            resultados[
                f"zscore_{variable}"
            ] = (
                resultados[variable] - promedio
            ) / desviacion

        resultados[
            f"anomalia_z_{variable}"
        ] = (
            resultados[
                f"zscore_{variable}"
            ].abs() > UMBRAL_ZSCORE
        )

    columnas = [
        f"anomalia_z_{variable}"
        for variable in VARIABLES
    ]

    resultados["anomalia_zscore"] = (
        resultados[columnas].any(axis=1)
    )

    return resultados


# =====================================================
# 6. DETECCION ISOLATION FOREST Y LOF
# =====================================================

def detectar_modelos(datos):

    resultados = datos.copy()

    X = resultados[VARIABLES].values

    escalador = RobustScaler()

    X_escalado = escalador.fit_transform(X)

    # ---------------------------------------------
    # ISOLATION FOREST
    # ---------------------------------------------

    modelo_if = IsolationForest(
        n_estimators=200,
        contamination=CONTAMINACION,
        random_state=RANDOM_STATE
    )

    predicciones_if = modelo_if.fit_predict(
        X_escalado
    )

    resultados["anomalia_isolation_forest"] = (
        predicciones_if == -1
    )

    resultados["puntuacion_isolation_forest"] = (
        -modelo_if.decision_function(X_escalado)
    )

    # ---------------------------------------------
    # LOCAL OUTLIER FACTOR
    # ---------------------------------------------

    vecinos = min(
        5,
        len(resultados) - 1
    )

    modelo_lof = LocalOutlierFactor(
        n_neighbors=vecinos,
        contamination=CONTAMINACION
    )

    predicciones_lof = modelo_lof.fit_predict(
        X_escalado
    )

    resultados["anomalia_lof"] = (
        predicciones_lof == -1
    )

    resultados["puntuacion_lof"] = (
        -modelo_lof.negative_outlier_factor_
    )

    return resultados


# =====================================================
# 7. COMBINAR RESULTADOS
# =====================================================

def combinar_resultados(datos):

    columnas_metodos = [
        "anomalia_zscore",
        "anomalia_isolation_forest",
        "anomalia_lof"
    ]

    datos["cantidad_metodos"] = (
        datos[columnas_metodos].sum(axis=1)
    )

    datos["es_anomalia"] = (
        datos["cantidad_metodos"] >= 2
    )

    def clasificar(fila):

        cantidad = fila["cantidad_metodos"]

        if cantidad == 3:

            return "Coincidencia de tres metodos"

        elif cantidad == 2:

            return "Coincidencia de dos metodos"

        elif cantidad == 1:

            return "Detectada por un metodo"

        return "Comportamiento habitual"

    datos["clasificacion"] = datos.apply(
        clasificar,
        axis=1
    )

    return datos


# =====================================================
# 8. GRAFICAS DE ANOMALIAS
# =====================================================

def generar_grafica(
    datos,
    variable,
    titulo,
    nombre_archivo
):

    plt.figure(figsize=(13, 6))

    normales = datos[
        ~datos["es_anomalia"]
    ]

    anomalias = datos[
        datos["es_anomalia"]
    ]

    plt.plot(
        datos["periodo"],
        datos[variable],
        linewidth=1.8,
        alpha=0.8,
        label="Serie observada"
    )

    plt.scatter(
        normales["periodo"],
        normales[variable],
        s=35,
        label="Comportamiento habitual"
    )

    plt.scatter(
        anomalias["periodo"],
        anomalias[variable],
        s=100,
        marker="X",
        label="Anomalia detectada"
    )

    for _, fila in anomalias.iterrows():

        plt.annotate(
            fila["periodo"].strftime("%Y-%m"),
            (
                fila["periodo"],
                fila[variable]
            ),
            xytext=(5, 8),
            textcoords="offset points",
            fontsize=8
        )

    plt.title(titulo)
    plt.xlabel("Periodo")
    plt.ylabel(variable.replace("_", " ").title())

    plt.grid(alpha=0.25)
    plt.legend()
    plt.xticks(rotation=45)

    plt.tight_layout()

    ruta = (
        CARPETA_GRAFICAS / nombre_archivo
    )

    plt.savefig(
        ruta,
        dpi=160,
        bbox_inches="tight"
    )

    plt.close()

    print("Grafica generada:", nombre_archivo)


# =====================================================
# 9. COMPARACION DE METODOS
# =====================================================

def generar_grafica_comparacion(datos):

    metodos = [
        "anomalia_zscore",
        "anomalia_isolation_forest",
        "anomalia_lof",
        "es_anomalia"
    ]

    nombres = [
        "Z-Score",
        "Isolation Forest",
        "LOF",
        "Coincidencia"
    ]

    cantidades = [
        int(datos[metodo].sum())
        for metodo in metodos
    ]

    plt.figure(figsize=(10, 5))

    barras = plt.bar(
        nombres,
        cantidades
    )

    plt.title(
        "Comparacion de metodos de deteccion"
    )

    plt.xlabel("Metodo")
    plt.ylabel("Cantidad de meses detectados")

    plt.grid(
        axis="y",
        alpha=0.25
    )

    for barra, cantidad in zip(
        barras,
        cantidades
    ):

        plt.text(
            barra.get_x() + barra.get_width() / 2,
            barra.get_height(),
            str(cantidad),
            ha="center",
            va="bottom"
        )

    plt.tight_layout()

    ruta = (
        CARPETA_GRAFICAS
        / "comparacion_anomalias.png"
    )

    plt.savefig(
        ruta,
        dpi=160,
        bbox_inches="tight"
    )

    plt.close()

    print("Grafica generada: comparacion_anomalias.png")


# =====================================================
# 10. GUARDAR CSV Y JSON
# =====================================================

def guardar_resultados(datos):

    columnas = [
        "periodo",
        "cantidad_alertas",
        "superficie_alertas_ha",
        "zscore_cantidad_alertas",
        "zscore_superficie_alertas_ha",
        "anomalia_z_cantidad_alertas",
        "anomalia_z_superficie_alertas_ha",
        "anomalia_zscore",
        "anomalia_isolation_forest",
        "puntuacion_isolation_forest",
        "anomalia_lof",
        "puntuacion_lof",
        "cantidad_metodos",
        "es_anomalia",
        "clasificacion"
    ]

    salida = datos[columnas].copy()

    salida["periodo"] = (
        salida["periodo"].dt.strftime("%Y-%m")
    )

    salida.to_csv(
        ARCHIVO_CSV,
        index=False,
        encoding="utf-8-sig"
    )

    registros = salida.to_dict(
        orient="records"
    )

    anomalías = [
        registro
        for registro in registros
        if registro["es_anomalia"]
    ]

    resultado_json = {
        "modulo": "deteccion_anomalias",
        "pais": "Bolivia",
        "unidad": "mensual",

        "metodos": [
            "Z-Score",
            "Isolation Forest",
            "Local Outlier Factor"
        ],

        "configuracion": {
            "umbral_zscore": UMBRAL_ZSCORE,
            "contaminacion": CONTAMINACION,
            "criterio_combinado": (
                "Al menos dos de los tres metodos"
            )
        },

        "total_registros_observados": len(salida),

        "total_anomalias_combinadas": len(anomalías),

        "resultados": registros,

        "anomalias": anomalías,

        "advertencia": (
            "Las detecciones son resultados exploratorios. "
            "No representan por si mismas deforestacion "
            "confirmada ni identifican sus causas."
        )
    }

    with open(
        ARCHIVO_JSON,
        "w",
        encoding="utf-8"
    ) as archivo:

        json.dump(
            resultado_json,
            archivo,
            indent=4,
            ensure_ascii=False,
            allow_nan=False
        )

    # ---------------------------------------------
    # REPORTE
    # ---------------------------------------------

    primer_periodo = salida["periodo"].iloc[0]
    ultimo_periodo = salida["periodo"].iloc[-1]

    calendario_completo = pd.period_range(
        start=primer_periodo,
        end=ultimo_periodo,
        freq="M"
    )

    meses_sin_observacion = (
        len(calendario_completo) - len(salida)
    )

    reporte = {

        "modulo": "deteccion_anomalias",

        "fecha_inicial": primer_periodo,

        "fecha_final": ultimo_periodo,

        "meses_observados": len(salida),

        "meses_sin_observacion": meses_sin_observacion,

        "meses_detectados_por_zscore": int(
            salida["anomalia_zscore"].sum()
        ),

        "meses_detectados_por_isolation_forest": int(
            salida["anomalia_isolation_forest"].sum()
        ),

        "meses_detectados_por_lof": int(
            salida["anomalia_lof"].sum()
        ),

        "meses_con_coincidencia": len(anomalías),

        "criterio_combinado": (
            "Se considera anomalia cuando coinciden "
            "al menos dos metodos."
        ),

        "observacion": (
            "Los meses sin observacion no se consideran "
            "meses con cero alertas."
        )
    }

    with open(
        ARCHIVO_REPORTE,
        "w",
        encoding="utf-8"
    ) as archivo:

        json.dump(
            reporte,
            archivo,
            indent=4,
            ensure_ascii=False,
            allow_nan=False
        )

    print("\nARCHIVOS GUARDADOS CORRECTAMENTE")


# =====================================================
# 11. EJECUCION PRINCIPAL
# =====================================================

def main():

    try:

        crear_carpetas()

        datos = cargar_datos()

        print("\nAPLICANDO Z-SCORE")

        datos = detectar_zscore(datos)

        print(
            "APLICANDO ISOLATION FOREST Y LOF"
        )

        datos = detectar_modelos(datos)

        print("\nCOMBINANDO RESULTADOS")

        datos = combinar_resultados(datos)

        print("\nGENERANDO GRAFICAS")

        generar_grafica(
            datos,
            "cantidad_alertas",
            "Deteccion de anomalias en cantidad de alertas",
            "anomalias_alertas.png"
        )

        generar_grafica(
            datos,
            "superficie_alertas_ha",
            "Deteccion de anomalias en superficie afectada",
            "anomalias_superficie.png"
        )

        generar_grafica_comparacion(datos)

        guardar_resultados(datos)

        print("\nRESUMEN DE DETECCION")
        print("--------------------------------")

        print(
            "Meses observados:",
            len(datos)
        )

        print(
            "Z-Score:",
            int(datos["anomalia_zscore"].sum())
        )

        print(
            "Isolation Forest:",
            int(
                datos["anomalia_isolation_forest"].sum()
            )
        )

        print(
            "LOF:",
            int(datos["anomalia_lof"].sum())
        )

        print(
            "Coincidencia de metodos:",
            int(datos["es_anomalia"].sum())
        )

        print("\nFASE DE DETECCION FINALIZADA")

    except Exception as error:

        print("\nERROR EN DETECCION DE ANOMALIAS:")
        print(error)

        sys.exit(1)


if __name__ == "__main__":
    main()
