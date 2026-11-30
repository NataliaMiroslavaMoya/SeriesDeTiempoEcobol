
from pathlib import Path
import pandas as pd
import json
import sys


# =====================================================
# 1. RUTAS
# =====================================================

BASE_DIR = Path(__file__).resolve().parents[3]

CARPETA_RESULTADOS = (
    BASE_DIR / "backend" / "analitica" /
    "resultados"
)

CARPETA_SERIES = CARPETA_RESULTADOS / "series"

CARPETA_REPORTES = CARPETA_RESULTADOS / "reportes"

ARCHIVO = (
    CARPETA_SERIES /
    "serie_mensual_por_fuente.csv"
)


# =====================================================
# 2. CARGAR INFORMACION
# =====================================================

def cargar_series():

    if not ARCHIVO.exists():

        raise FileNotFoundError(
            f"No existe el archivo: {ARCHIVO}"
        )

    datos = pd.read_csv(
        ARCHIVO,
        index_col=0
    )

    if datos.empty:

        raise ValueError(
            "El archivo de series temporales está vacío."
        )

    # Convertir índice a periodo mensual
    datos.index = pd.PeriodIndex(
        datos.index.astype(str),
        freq="M"
    )

    datos = datos.sort_index()

    # Validar meses duplicados
    if datos.index.has_duplicates:

        raise ValueError(
            "Existen periodos mensuales duplicados."
        )

    # Convertir columnas a valores numéricos
    for columna in datos.columns:

        datos[columna] = pd.to_numeric(
            datos[columna],
            errors="coerce"
        )

    if not datos.columns.tolist():

        raise ValueError(
            "No existen fuentes para analizar."
        )

    print("\nSERIES CARGADAS CORRECTAMENTE")
    print("-" * 55)

    print("Fuentes:", list(datos.columns))

    print("Meses:", len(datos))

    print("Periodo inicial:", datos.index.min())

    print("Periodo final:", datos.index.max())

    return datos


# =====================================================
# 3. FUNCION PARA CALCULAR SECUENCIAS
# =====================================================

def calcular_secuencia(periodos):

    if len(periodos) == 0:

        return 0

    consecutivos = 1
    max_consecutivos = 1

    for i in range(1, len(periodos)):

        diferencia = (
            periodos[i].ordinal -
            periodos[i - 1].ordinal
        )

        if diferencia == 1:

            consecutivos += 1

        else:

            consecutivos = 1

        max_consecutivos = max(
            max_consecutivos,
            consecutivos
        )

    return int(max_consecutivos)


# =====================================================
# 4. IDENTIFICAR INTERVALOS SIN REGISTROS
# =====================================================

def obtener_intervalos(periodos):

    intervalos = []

    for i in range(1, len(periodos)):

        diferencia = (
            periodos[i].ordinal -
            periodos[i - 1].ordinal
        )

        if diferencia > 1:

            intervalos.append({

                "ultimo_mes_con_registros": str(
                    periodos[i - 1]
                ),

                "siguiente_mes_con_registros": str(
                    periodos[i]
                ),

                "meses_sin_registros": int(
                    diferencia - 1
                )

            })

    return intervalos


# =====================================================
# 5. DIAGNOSTICAR UNA FUENTE
# =====================================================

def diagnosticar_fuente(serie, fuente):

    # Registros disponibles
    observados = serie.dropna()

    # Meses con valores positivos
    positivos = serie[serie > 0]

    # Periodos de disponibilidad
    periodos_observados = observados.index

    # Periodos con alertas positivas
    periodos_positivos = positivos.index

    total_meses = len(serie)

    meses_con_datos = int(
        serie.notna().sum()
    )

    meses_sin_datos = int(
        serie.isna().sum()
    )

    meses_positivos = int(
        (serie > 0).sum()
    )

    meses_cero = int(
        (serie == 0).sum()
    )

    # Porcentaje de disponibilidad
    porcentaje_disponibilidad = (
        meses_con_datos / total_meses * 100
        if total_meses > 0 else None
    )

    # Secuencias de disponibilidad
    secuencia_disponibilidad = calcular_secuencia(
        periodos_observados
    )

    # Secuencias de meses con alertas
    secuencia_alertas = calcular_secuencia(
        periodos_positivos
    )

    # Intervalos entre registros positivos
    intervalos_alertas = obtener_intervalos(
        periodos_positivos
    )

    # Intervalos entre meses con datos disponibles
    intervalos_disponibilidad = obtener_intervalos(
        periodos_observados
    )

    # Total de alertas observadas
    total_alertas = (
        int(observados.sum())
        if not observados.empty else 0
    )

    # Primer y último mes con registros
    primer_mes = (
        str(periodos_observados.min())
        if len(periodos_observados) > 0
        else None
    )

    ultimo_mes = (
        str(periodos_observados.max())
        if len(periodos_observados) > 0
        else None
    )

    resultado = {

        "fuente": fuente,

        "total_alertas_observadas": total_alertas,

        "total_meses_analizados": int(
            total_meses
        ),

        "meses_con_datos_disponibles": (
            meses_con_datos
        ),

        "meses_sin_datos_en_archivo": (
            meses_sin_datos
        ),

        "meses_con_alertas_positivas": (
            meses_positivos
        ),

        "meses_con_cero_observado": (
            meses_cero
        ),

        "porcentaje_disponibilidad": (
            round(porcentaje_disponibilidad, 2)
            if porcentaje_disponibilidad is not None
            else None
        ),

        "mayor_secuencia_meses_disponibles": (
            secuencia_disponibilidad
        ),

        "mayor_secuencia_meses_con_alertas": (
            secuencia_alertas
        ),

        "primer_mes_con_datos": primer_mes,

        "ultimo_mes_con_datos": ultimo_mes,

        "intervalos_sin_disponibilidad": (
            intervalos_disponibilidad
        ),

        "intervalos_entre_meses_con_alertas": (
            intervalos_alertas
        ),

        "observacion": (
            "La ausencia de registros no demuestra "
            "la ausencia de alertas forestales."
        )

    }

    return resultado


# =====================================================
# 6. DIAGNOSTICAR TODAS LAS FUENTES
# =====================================================

def diagnosticar(datos):

    resultados = {}

    print("\n")
    print("=" * 65)
    print("ECOBOL - DIAGNOSTICO DE SERIES TEMPORALES")
    print("=" * 65)

    for fuente in datos.columns:

        resultado = diagnosticar_fuente(
            datos[fuente],
            fuente
        )

        resultados[fuente] = resultado

        print(f"\nFUENTE: {fuente}")
        print("-" * 55)

        for clave, valor in resultado.items():

            print(f"{clave}: {valor}")

    return resultados


# =====================================================
# 7. GUARDAR REPORTE JSON
# =====================================================

def guardar_reporte(resultados):

    ruta = (
        CARPETA_REPORTES /
        "diagnostico_series_temporales.json"
    )

    with open(
        ruta,
        "w",
        encoding="utf-8"
    ) as archivo:

        json.dump(
            resultados,
            archivo,
            indent=4,
            ensure_ascii=False,
            allow_nan=False
        )

    print("\nReporte generado:")
    print(ruta)


# =====================================================
# 8. GENERAR RESUMEN CSV
# =====================================================

def guardar_resumen_csv(resultados):

    resumen = pd.DataFrame(
        resultados
    ).T

    # Excluir listas de intervalos del resumen tabular
    columnas = [
        "total_alertas_observadas",
        "total_meses_analizados",
        "meses_con_datos_disponibles",
        "meses_sin_datos_en_archivo",
        "meses_con_alertas_positivas",
        "meses_con_cero_observado",
        "porcentaje_disponibilidad",
        "mayor_secuencia_meses_disponibles",
        "mayor_secuencia_meses_con_alertas",
        "primer_mes_con_datos",
        "ultimo_mes_con_datos"
    ]

    resumen = resumen[columnas]

    ruta = (
        CARPETA_REPORTES /
        "resumen_diagnostico_series.csv"
    )

    resumen.to_csv(
        ruta,
        encoding="utf-8-sig"
    )

    print("\nResumen CSV generado:")
    print(ruta)


# =====================================================
# 9. EJECUCION PRINCIPAL
# =====================================================

def main():

    try:

        print("=" * 65)
        print("ECOBOL - DIAGNOSTICO DE SERIES")
        print("=" * 65)

        CARPETA_REPORTES.mkdir(
            parents=True,
            exist_ok=True
        )

        datos = cargar_series()

        resultados = diagnosticar(datos)

        guardar_reporte(resultados)

        guardar_resumen_csv(resultados)

        print("\n")
        print("=" * 65)
        print("DIAGNOSTICO FINALIZADO CORRECTAMENTE")
        print("=" * 65)

    except Exception as error:

        print("\nERROR EN EL DIAGNOSTICO:")
        print(error)

        sys.exit(1)


if __name__ == "__main__":

    main()
