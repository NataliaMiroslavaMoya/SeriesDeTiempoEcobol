
from pathlib import Path
import json
import sys

import pandas as pd
import matplotlib.pyplot as plt


# =====================================================
# 1. RUTAS DEL PROYECTO
# =====================================================

BASE_DIR = Path(__file__).resolve().parents[3]

CARPETA_RESULTADOS = (
    BASE_DIR / "backend" / "analitica" / "resultados"
)

CARPETA_SERIES = CARPETA_RESULTADOS / "series"
CARPETA_GRAFICAS = CARPETA_RESULTADOS / "graficas"
CARPETA_REPORTES = CARPETA_RESULTADOS / "reportes"


# =====================================================
# 2. CREAR CARPETAS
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
# 3. CARGAR SERIE GENERAL
# =====================================================

def cargar_serie():

    ruta = (
        CARPETA_SERIES /
        "serie_mensual_bolivia.csv"
    )

    if not ruta.exists():
        raise FileNotFoundError(
            f"No se encontró el archivo: {ruta}"
        )

    datos = pd.read_csv(ruta)

    columnas = [
        "periodo",
        "cantidad_alertas",
        "superficie_alertas_ha"
    ]

    faltantes = [
        c for c in columnas
        if c not in datos.columns
    ]

    if faltantes:
        raise ValueError(
            f"Faltan columnas: {faltantes}"
        )

    datos["periodo"] = pd.to_datetime(
        datos["periodo"],
        format="%Y-%m",
        errors="coerce"
    )

    datos["cantidad_alertas"] = pd.to_numeric(
        datos["cantidad_alertas"],
        errors="coerce"
    )

    datos["superficie_alertas_ha"] = pd.to_numeric(
        datos["superficie_alertas_ha"],
        errors="coerce"
    )

    datos = datos.dropna(
        subset=["periodo"]
    )

    datos = datos.sort_values("periodo")

    if datos.empty:
        raise ValueError(
            "La serie mensual no contiene datos válidos."
        )

    print("\nSerie mensual cargada correctamente.")
    print("Meses registrados:", len(datos))

    return datos


# =====================================================
# 4. ANALIZAR COBERTURA TEMPORAL
# =====================================================

def analizar_cobertura(datos):

    print("\nANÁLISIS DE COBERTURA TEMPORAL")
    print("-" * 50)

    fecha_inicio = datos["periodo"].min()
    fecha_final = datos["periodo"].max()

    calendario = pd.date_range(
        start=fecha_inicio,
        end=fecha_final,
        freq="MS"
    )

    periodos_existentes = pd.DatetimeIndex(
        datos["periodo"]
    )

    meses_duplicados = int(
        datos["periodo"].duplicated().sum()
    )

    if meses_duplicados > 0:
        raise ValueError(
            "La serie nacional contiene periodos duplicados. "
            "Se debe revisar el archivo serie_mensual_bolivia.csv "
            "antes de calcular los indicadores."
        )

    meses_faltantes = calendario.difference(
        periodos_existentes
    )

    print("Primer mes:", fecha_inicio.strftime("%Y-%m"))
    print("Último mes:", fecha_final.strftime("%Y-%m"))
    print("Meses esperados:", len(calendario))
    print("Meses registrados:", len(datos))
    print("Meses faltantes:", len(meses_faltantes))
    print("Periodos duplicados:", meses_duplicados)

    if len(meses_faltantes) > 0:

        print("\nMeses sin registros en el CSV:")

        for mes in meses_faltantes:
            print(mes.strftime("%Y-%m"))

    else:

        print("\nNo existen meses faltantes en el CSV.")

    return {
        "fecha_inicio": fecha_inicio.strftime("%Y-%m"),
        "fecha_final": fecha_final.strftime("%Y-%m"),
        "meses_esperados": int(len(calendario)),
        "meses_registrados": int(len(datos)),
        "meses_faltantes": [
            m.strftime("%Y-%m")
            for m in meses_faltantes
        ],
        "cantidad_meses_faltantes": int(
            len(meses_faltantes)
        ),
        "periodos_duplicados": meses_duplicados
    }


# =====================================================
# 5. ESTADÍSTICAS DESCRIPTIVAS
# =====================================================

def estadisticas_descriptivas(datos):

    print("\nESTADÍSTICAS DESCRIPTIVAS")
    print("-" * 50)

    columnas = [
        "cantidad_alertas",
        "superficie_alertas_ha"
    ]

    estadisticas = datos[columnas].describe()

    print(estadisticas)

    resultado = {}

    for columna in columnas:

        valores = datos[columna].dropna()

        if valores.empty:
            resultado[columna] = {
                "media": None,
                "mediana": None,
                "minimo": None,
                "maximo": None,
                "desviacion_estandar": None,
                "valores_disponibles": 0
            }
            continue

        resultado[columna] = {
            "media": float(valores.mean()),
            "mediana": float(valores.median()),
            "minimo": float(valores.min()),
            "maximo": float(valores.max()),
            "desviacion_estandar": (
                float(valores.std())
                if len(valores) > 1 else None
            ),
            "valores_disponibles": int(len(valores))
        }

    return resultado


# =====================================================
# 6. GRÁFICO DE ALERTAS MENSUALES
# =====================================================

def grafico_alertas(datos):
    calendario = pd.date_range(
        start=datos["periodo"].min(),
        end=datos["periodo"].max(),
        freq="MS"
    )

    datos_grafica = (
        datos.set_index("periodo")
        .reindex(calendario)
    )

    datos_grafica.index.name = "periodo"
    print("\nGenerando gráfico de alertas...")

    plt.figure(figsize=(13, 6))

    plt.plot(
        datos["periodo"],
        datos["cantidad_alertas"],
        marker="o",
        linewidth=2
    )

    plt.title(
        "Cantidad mensual de alertas ambientales en Bolivia"
    )

    plt.xlabel("Periodo")
    plt.ylabel("Cantidad de alertas")

    plt.xticks(rotation=45)

    plt.grid(
        True,
        linestyle="--",
        alpha=0.5
    )

    plt.tight_layout()

    ruta = (
        CARPETA_GRAFICAS /
        "alertas_mensuales_bolivia.png"
    )

    plt.savefig(
        ruta,
        dpi=300,
        bbox_inches="tight"
    )

    plt.close()

    print("Gráfico guardado:", ruta)


# =====================================================
# 7. GRÁFICO DE SUPERFICIE DE ALERTAS
# =====================================================

def grafico_superficie(datos):

    print("\nGenerando gráfico de superficie...")

    plt.figure(figsize=(13, 6))

    plt.plot(
        datos["periodo"],
        datos["superficie_alertas_ha"],
        marker="o",
        linewidth=2
    )

    plt.title(
        "Superficie registrada en polígonos de alertas"
    )

    plt.xlabel("Periodo")
    plt.ylabel("Superficie registrada (ha)")

    plt.xticks(rotation=45)

    plt.grid(
        True,
        linestyle="--",
        alpha=0.5
    )

    plt.tight_layout()

    ruta = (
        CARPETA_GRAFICAS /
        "superficie_alertas_mensuales.png"
    )

    plt.savefig(
        ruta,
        dpi=300,
        bbox_inches="tight"
    )

    plt.close()

    print("Gráfico guardado:", ruta)


# =====================================================
# 8. GRÁFICO POR DEPARTAMENTO
# =====================================================

def grafico_departamentos():

    print("\nGenerando gráfico por departamento...")

    ruta_csv = (
        CARPETA_SERIES /
        "series_mensuales_departamento.csv"
    )

    if not ruta_csv.exists():

        print("No se encontró el CSV de departamentos.")
        return

    datos = pd.read_csv(ruta_csv)

    resumen = (
        datos.groupby("department")[
            "cantidad_alertas"
        ]
        .sum()
        .sort_values(ascending=False)
    )

    plt.figure(figsize=(11, 6))

    resumen.plot(
        kind="bar"
    )

    plt.title(
        "Distribución de alertas por departamento"
    )

    plt.xlabel("Departamento")
    plt.ylabel("Cantidad de alertas")

    plt.xticks(rotation=45)

    plt.grid(
        axis="y",
        linestyle="--",
        alpha=0.5
    )

    plt.tight_layout()

    ruta = (
        CARPETA_GRAFICAS /
        "alertas_por_departamento.png"
    )

    plt.savefig(
        ruta,
        dpi=300,
        bbox_inches="tight"
    )

    plt.close()

    print("Gráfico guardado:", ruta)


# =====================================================
# 9. GUARDAR REPORTE DEL ANÁLISIS
# =====================================================

def guardar_reporte(
    cobertura,
    estadisticas,
    datos
):

    reporte = {
        "tipo_analisis": "Analisis exploratorio",
        "total_meses": int(len(datos)),
        "total_alertas": int(
            datos["cantidad_alertas"].sum()
        ),
        "cobertura_temporal": cobertura,
        "estadisticas_descriptivas": estadisticas
    }

    ruta = (
        CARPETA_REPORTES /
        "reporte_analisis_exploratorio.json"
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

    print("\nReporte guardado:", ruta)


# =====================================================
# 10. EJECUTAR ANÁLISIS
# =====================================================

def main():

    try:

        print("=" * 55)
        print("ECOBOL - ANALISIS EXPLORATORIO")
        print("=" * 55)

        crear_carpetas()

        datos = cargar_serie()

        cobertura = analizar_cobertura(
            datos
        )

        estadisticas = estadisticas_descriptivas(
            datos
        )

        grafico_alertas(datos)

        grafico_superficie(datos)

        grafico_departamentos()

        guardar_reporte(
            cobertura,
            estadisticas,
            datos
        )

        print("\n" + "=" * 55)
        print("ANALISIS EXPLORATORIO FINALIZADO")
        print("=" * 55)

        print("\nArchivos generados:")
        print("- alertas_mensuales_bolivia.png")
        print("- superficie_alertas_mensuales.png")
        print("- alertas_por_departamento.png")
        print("- reporte_analisis_exploratorio.json")

    except Exception as error:

        print("\nERROR DURANTE EL ANALISIS:")
        print(error)

        sys.exit(1)


if __name__ == "__main__":
    main()
