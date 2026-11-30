
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt
import json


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

ARCHIVO = (
    CARPETA_DATOS /
    "procesados" /
    "alertas_limpias.csv"
)

CARPETA_SERIES = CARPETA_RESULTADOS / "series"
CARPETA_GRAFICAS = CARPETA_RESULTADOS / "graficas"
CARPETA_REPORTES = CARPETA_RESULTADOS / "reportes"


# =====================================================
# 2. CARGAR DATOS
# =====================================================

def cargar_datos():

    if not ARCHIVO.exists():
        raise FileNotFoundError(
            f"No se encontró el archivo: {ARCHIVO}"
        )

    datos = pd.read_csv(ARCHIVO)

    datos["datadetec"] = pd.to_datetime(
        datos["datadetec"],
        errors="coerce"
    )

    datos = datos.dropna(
        subset=["datadetec", "fonte"]
    ).copy()

    datos["periodo"] = (
        datos["datadetec"].dt.to_period("M")
    )

       # Eliminar fuentes vacías
    datos["fonte"] = datos["fonte"].replace("", pd.NA)

    datos = datos.dropna(
        subset=["datadetec", "fonte"]
    ).copy()

    if datos.empty:
        raise ValueError(
            "No existen registros válidos para analizar."
        )

    # Identificar las fuentes encontradas
    fuentes = sorted(datos["fonte"].unique())

    print("\nFuentes encontradas:", fuentes)

    fuentes_esperadas = {"FAN", "GLAD"}
    fuentes_desconocidas = set(fuentes) - fuentes_esperadas

    if fuentes_desconocidas:
        print(
            "ADVERTENCIA: Se encontraron otras fuentes:",
            sorted(fuentes_desconocidas)
        )
    print("\nDATOS CARGADOS CORRECTAMENTE")
    print("Total de registros:", len(datos))
    print("Fuentes encontradas:", datos["fonte"].unique())

    return datos


# =====================================================
# 3. GENERAR SERIES MENSUALES
# =====================================================

def generar_series(datos):

    print("\nGENERANDO SERIES POR FUENTE")
    print("-" * 60)

    calendario = pd.period_range(
        start=datos["periodo"].min(),
        end=datos["periodo"].max(),
        freq="M"
    )

    # Contar alertas por fuente y mes
    tabla = pd.crosstab(
        datos["periodo"],
        datos["fonte"]
    )

    tabla = tabla.reindex(
        calendario,
        fill_value=0
    )

    tabla.index.name = "periodo"

    # Guardar los conteos originales para auditoría
    tabla_conteos = tabla.copy()

    # Diferenciar ausencia de registros de un cero confirmado
    # No se puede confirmar un cero real con este archivo.
    tabla_serie = tabla.astype(float).replace(
        0,
        float("nan")
    )

    tabla_serie.index = tabla_serie.index.astype(str)
    tabla_conteos.index = tabla_conteos.index.astype(str)

    # Guardar serie para análisis
    ruta_serie = (
        CARPETA_SERIES /
        "serie_mensual_por_fuente.csv"
    )

    tabla_serie.to_csv(
        ruta_serie,
        encoding="utf-8-sig"
    )

    # Guardar conteos observados sin modificar
    ruta_conteos = (
        CARPETA_SERIES /
        "conteos_observados_por_fuente.csv"
    )

    tabla_conteos.to_csv(
        ruta_conteos,
        encoding="utf-8-sig"
    )

    # Guardar estado de disponibilidad
    estado = tabla_conteos.copy()

    estado = estado.apply(
    lambda columna: columna.map(
        lambda valor: "CON_REGISTROS"
        if valor > 0
        else "SIN_REGISTROS_EN_ARCHIVO"
    )
)
    ruta_estado = (
        CARPETA_SERIES /
        "disponibilidad_por_fuente.csv"
    )

    estado.to_csv(
        ruta_estado,
        encoding="utf-8-sig"
    )

    print("\nSERIE MENSUAL:")
    print(tabla_serie.to_string())

    print("\nArchivos generados:")
    print(ruta_serie)
    print(ruta_conteos)
    print(ruta_estado)

    return tabla_serie, tabla_conteos


# =====================================================
# 4. GRAFICAR CADA FUENTE
# =====================================================

def graficar_fuentes(tabla):

    print("\nGENERANDO GRAFICOS")

    for fuente in tabla.columns:

        serie = tabla[fuente]

        plt.figure(figsize=(13, 5))

        plt.plot(
            tabla.index,
            serie,
            marker="o",
            linewidth=2
        )

        plt.title(
            f"Alertas registradas por mes - {fuente}"
        )

        plt.xlabel("Periodo")
        plt.ylabel("Cantidad de alertas registradas")

        plt.xticks(rotation=60)

        plt.grid(
            True,
            linestyle="--",
            alpha=0.5
        )

        plt.tight_layout()

        ruta = (
            CARPETA_GRAFICAS /
            f"alertas_mensuales_{fuente.lower()}.png"
        )

        plt.savefig(
            ruta,
            dpi=300,
            bbox_inches="tight"
        )

        plt.close()

        print("Gráfico guardado:", ruta)


# =====================================================
# 5. COMPARAR FUENTES
# =====================================================

def comparar_fuentes(tabla_conteos, datos):

    print("\nCOMPARACION DE FUENTES")
    print("=" * 60)

    resultados = []

    total_meses = len(tabla_conteos)

    for fuente in tabla_conteos.columns:

        serie = tabla_conteos[fuente]

        total = int(serie.sum())

        meses_con_registros = int(
            (serie > 0).sum()
        )

        meses_sin_registros = int(
            (serie == 0).sum()
        )

        registros_fuente = datos[
            datos["fonte"] == fuente
        ]

        primer_registro = (
            str(registros_fuente["periodo"].min())
        )

        ultimo_registro = (
            str(registros_fuente["periodo"].max())
        )

        print(f"\nFuente: {fuente}")
        print("Total de alertas:", total)

        print(
            "Meses con registros:",
            meses_con_registros
        )

        print(
            "Meses sin registros en el archivo:",
            meses_sin_registros
        )

        print(
            "Total de meses analizados:",
            total_meses
        )

        resultados.append({

            "fuente": fuente,

            "total_alertas": total,

            "meses_con_registros": meses_con_registros,

            "meses_sin_registros_en_archivo": (
                meses_sin_registros
            ),

            "total_meses_analizados": total_meses,

            "primer_mes_con_registros": primer_registro,

            "ultimo_mes_con_registros": ultimo_registro

        })

    resumen = pd.DataFrame(resultados)

    ruta = (
        CARPETA_REPORTES /
        "comparacion_fuentes.csv"
    )

    resumen.to_csv(
        ruta,
        index=False,
        encoding="utf-8-sig"
    )

    print("\nResumen guardado:", ruta)

    return resumen


# =====================================================
# 6. GENERAR REPORTE DE CALIDAD
# =====================================================

def generar_reporte(tabla_conteos, resumen):

    reporte = {

        "tipo_analisis": "Comparacion y disponibilidad por fuente",

        "periodo_inicio": str(tabla_conteos.index.min()),

        "periodo_final": str(tabla_conteos.index.max()),

        "meses_totales": len(tabla_conteos),

        "advertencia": (
            "La ausencia de registros no demuestra "
            "que no hayan ocurrido alertas. "
            "Los meses sin registros se consideran "
            "informacion no disponible."
        ),

        "fuentes": resumen.to_dict(
            orient="records"
        )

    }

    ruta = (
        CARPETA_REPORTES /
        "reporte_calidad_fuentes.json"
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
            ensure_ascii=False
        )

    print("\nReporte de calidad generado:")
    print(ruta)


# =====================================================
# 7. EJECUTAR
# =====================================================

def main():

    print("=" * 60)
    print("ECOBOL - ANALISIS INDIVIDUAL POR FUENTE")
    print("=" * 60)

    for carpeta in [
        CARPETA_SERIES,
        CARPETA_GRAFICAS,
        CARPETA_REPORTES
    ]:

        carpeta.mkdir(
            parents=True,
            exist_ok=True
        )

    datos = cargar_datos()

    tabla_serie, tabla_conteos = generar_series(datos)

    graficar_fuentes(tabla_serie)

    resumen = comparar_fuentes(
        tabla_conteos,
        datos
    )

    generar_reporte(
        tabla_conteos,
        resumen
    )

    print("\n" + "=" * 60)
    print("ANALISIS FINALIZADO CORRECTAMENTE")
    print("=" * 60)


if __name__ == "__main__":
    main()
