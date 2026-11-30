
from pathlib import Path
import json
import sys

import pandas as pd


# =====================================================
# 1. RUTAS
# =====================================================

BASE_DIR = Path(__file__).resolve().parents[3]

CARPETA_DATOS = (
    BASE_DIR / "backend" / "analitica" / "data"
)

CARPETA_RESULTADOS = (
    BASE_DIR / "backend" / "analitica" / "resultados"
)

CARPETA_REPORTES = (
    CARPETA_RESULTADOS / "reportes"
)

ARCHIVO_DATOS = (
    CARPETA_DATOS /
    "procesados" /
    "alertas_limpias.csv"
)


# =====================================================
# 2. CREAR CARPETAS
# =====================================================

def crear_carpetas():

    CARPETA_REPORTES.mkdir(
        parents=True,
        exist_ok=True
    )


# =====================================================
# 3. CARGAR Y VALIDAR DATOS
# =====================================================

def cargar_datos():

    if not ARCHIVO_DATOS.exists():

        raise FileNotFoundError(
            f"No se encontró el archivo: {ARCHIVO_DATOS}"
        )

    datos = pd.read_csv(ARCHIVO_DATOS)

    columnas_requeridas = [
        "codealerta",
        "datadetec",
        "fonte"
    ]

    faltantes = [
        columna
        for columna in columnas_requeridas
        if columna not in datos.columns
    ]

    if faltantes:

        raise ValueError(
            f"Faltan columnas necesarias: {faltantes}"
        )

    if datos.empty:

        raise ValueError(
            "El archivo de alertas está vacío."
        )

    # Convertir fechas
    datos["datadetec"] = pd.to_datetime(
        datos["datadetec"],
        errors="coerce"
    )

    # Normalizar fuentes
    datos["fonte"] = (
        datos["fonte"]
        .astype("string")
        .str.strip()
        .str.strip("{} ")
        .str.upper()
    )

    datos["fonte"] = datos["fonte"].replace(
        "",
        pd.NA
    )

    # Eliminar registros sin fecha o fuente
    datos = datos.dropna(
        subset=["datadetec", "fonte"]
    ).copy()

    if datos.empty:

        raise ValueError(
            "No existen registros con fecha y fuente válidas."
        )

    # Crear periodo mensual
    datos["periodo"] = (
        datos["datadetec"].dt.to_period("M")
    )

    print("\nDATOS CARGADOS CORRECTAMENTE")
    print("-" * 55)

    print("Registros válidos:", len(datos))

    print(
        "Fuentes encontradas:",
        sorted(datos["fonte"].unique().tolist())
    )

    print(
        "Periodo inicial:",
        datos["periodo"].min()
    )

    print(
        "Periodo final:",
        datos["periodo"].max()
    )

    return datos


# =====================================================
# 4. GENERAR CALENDARIO MENSUAL
# =====================================================

def generar_calendario(datos):

    calendario = pd.period_range(
        start=datos["periodo"].min(),
        end=datos["periodo"].max(),
        freq="M"
    )

    return calendario


# =====================================================
# 5. COBERTURA MENSUAL POR FUENTE
# =====================================================

def analizar_fuentes(datos, calendario):

    print("\nCOBERTURA MENSUAL POR FUENTE")
    print("=" * 60)

    tabla = pd.crosstab(
        datos["periodo"],
        datos["fonte"]
    )

    # Incorporar todos los meses del calendario
    tabla = tabla.reindex(
        calendario,
        fill_value=0
    )

    tabla.index.name = "periodo"

    tabla.index = tabla.index.astype(str)

    print(tabla.to_string())

    ruta = (
        CARPETA_REPORTES /
        "cobertura_mensual_fuente.csv"
    )

    tabla.to_csv(
        ruta,
        encoding="utf-8-sig"
    )

    print("\nTabla guardada:", ruta)

    return tabla


# =====================================================
# 6. RESUMEN GENERAL POR FUENTE
# =====================================================

def resumen_fuentes(datos, tabla):

    print("\nRESUMEN POR FUENTE")
    print("=" * 60)

    resultados = []

    total_meses = len(tabla)

    for fuente in tabla.columns:

        registros = datos[
            datos["fonte"] == fuente
        ]

        cantidad_meses = int(
            (tabla[fuente] > 0).sum()
        )

        meses_sin_registros = int(
            (tabla[fuente] == 0).sum()
        )

        resultados.append({

            "fuente": fuente,

            "total_alertas_registradas": int(
                len(registros)
            ),

            "meses_con_registros": cantidad_meses,

            "meses_sin_registros_en_archivo": (
                meses_sin_registros
            ),

            "total_meses_analizados": total_meses,

            "porcentaje_cobertura_registros": (
                round(
                    cantidad_meses / total_meses * 100,
                    2
                )
                if total_meses > 0 else None
            ),

            "primera_fecha": (
                registros["datadetec"].min().strftime(
                    "%Y-%m-%d"
                )
            ),

            "ultima_fecha": (
                registros["datadetec"].max().strftime(
                    "%Y-%m-%d"
                )
            )

        })

    resumen = pd.DataFrame(resultados)

    print(resumen.to_string(index=False))

    # Guardar resumen CSV
    ruta = (
        CARPETA_REPORTES /
        "resumen_cobertura_fuentes.csv"
    )

    resumen.to_csv(
        ruta,
        index=False,
        encoding="utf-8-sig"
    )

    print("\nResumen guardado:", ruta)

    return resumen


# =====================================================
# 7. IDENTIFICAR MESES SIN REGISTROS
# =====================================================

def revisar_meses_sin_registros(tabla):

    print("\nMESES SIN REGISTROS")
    print("=" * 60)

    # Meses donde ninguna fuente tiene registros
    meses_sin_registros = tabla[
        tabla.sum(axis=1) == 0
    ]

    print(
        "Meses sin registros de ninguna fuente:",
        len(meses_sin_registros)
    )

    if not meses_sin_registros.empty:

        for mes in meses_sin_registros.index:

            print("-", mes)

    else:

        print(
            "Todos los meses tienen registros "
            "de al menos una fuente."
        )

    # Identificar meses sin registros individualmente
    print("\nDISPONIBILIDAD INDIVIDUAL")

    disponibilidad = tabla.apply(
        lambda columna: columna.map(
            lambda valor:
                "CON_REGISTROS"
                if valor > 0
                else "SIN_REGISTROS_EN_ARCHIVO"
        )
    )

    print(disponibilidad.to_string())

    return meses_sin_registros, disponibilidad


# =====================================================
# 8. GENERAR REPORTE JSON
# =====================================================

def guardar_reporte(
    datos,
    tabla,
    resumen,
    meses_sin_registros,
    disponibilidad
):

    reporte = {

        "tipo_analisis": (
            "Diagnostico de cobertura temporal por fuente"
        ),

        "total_registros_validos": int(len(datos)),

        "periodo_inicio": str(tabla.index.min()),

        "periodo_final": str(tabla.index.max()),

        "total_meses_analizados": int(len(tabla)),

        "meses_sin_registros_de_ninguna_fuente": [
            str(mes)
            for mes in meses_sin_registros.index
        ],

        "cantidad_meses_sin_registros_generales": int(
            len(meses_sin_registros)
        ),

        "advertencia_metodologica": (
            "La ausencia de registros en una fuente "
            "no demuestra que no hayan ocurrido alertas. "
            "Indica que no existen registros disponibles "
            "en el archivo analizado para ese periodo."
        ),

        "fuentes": resumen.to_dict(
            orient="records"
        ),

        "cobertura_mensual": {

            str(mes): {

                str(fuente): int(cantidad)

                for fuente, cantidad in fila.items()

            }

            for mes, fila in tabla.iterrows()

        },

        "disponibilidad_mensual": {

            str(mes): {

                str(fuente): str(estado)

                for fuente, estado in fila.items()

            }

            for mes, fila in disponibilidad.iterrows()

        }

    }

    ruta = (
        CARPETA_REPORTES /
        "reporte_cobertura_fuentes.json"
    )

    with open(
        ruta,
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

    print("\nReporte JSON generado:", ruta)


# =====================================================
# 9. EJECUCIÓN PRINCIPAL
# =====================================================

def main():

    try:

        print("=" * 60)
        print("ECOBOL - DIAGNOSTICO DE COBERTURA")
        print("=" * 60)

        crear_carpetas()

        datos = cargar_datos()

        calendario = generar_calendario(datos)

        tabla = analizar_fuentes(
            datos,
            calendario
        )

        resumen = resumen_fuentes(
            datos,
            tabla
        )

        meses_sin_registros, disponibilidad = (
            revisar_meses_sin_registros(tabla)
        )

        guardar_reporte(
            datos,
            tabla,
            resumen,
            meses_sin_registros,
            disponibilidad
        )

        print("\n" + "=" * 60)
        print("DIAGNOSTICO FINALIZADO CORRECTAMENTE")
        print("=" * 60)

        print("\nARCHIVOS GENERADOS:")

        print(
            "- reportes/cobertura_mensual_fuente.csv"
        )

        print(
            "- reportes/resumen_cobertura_fuentes.csv"
        )

        print(
            "- reportes/reporte_cobertura_fuentes.json"
        )

    except Exception as error:

        print("\nERROR DURANTE EL DIAGNOSTICO:")
        print(error)

        sys.exit(1)


if __name__ == "__main__":

    main()
