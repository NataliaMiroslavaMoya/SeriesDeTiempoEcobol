
from pathlib import Path
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import json


# =====================================================
# 1. RUTAS
# =====================================================

BASE_DIR = Path(__file__).resolve().parents[3]

CARPETA_SERIES = (
    BASE_DIR / "backend" / "analitica" /
    "resultados" / "series"
)

CARPETA_GRAFICAS = (
    BASE_DIR / "backend" / "analitica" /
    "resultados" / "graficas"
)

CARPETA_REPORTES = (
    BASE_DIR / "backend" / "analitica" /
    "resultados" / "reportes"
)

ARCHIVO = (
    CARPETA_SERIES / "serie_mensual_por_fuente.csv"
)

CARPETA_GRAFICAS.mkdir(parents=True, exist_ok=True)
CARPETA_REPORTES.mkdir(parents=True, exist_ok=True)


# =====================================================
# 2. CARGAR DATOS
# =====================================================

def cargar_datos():

    if not ARCHIVO.exists():
        raise FileNotFoundError(
            f"No se encontró el archivo: {ARCHIVO}"
        )

    datos = pd.read_csv(
        ARCHIVO,
        index_col=0
    )

    datos.index = pd.PeriodIndex(
        datos.index.astype(str),
        freq="M"
    )

    datos = datos.sort_index()

    # Evitar errores si alguna columna contiene texto
    for columna in datos.columns:
        datos[columna] = pd.to_numeric(
            datos[columna],
            errors="coerce"
        )

    if datos.empty:
        raise ValueError("El archivo no contiene datos.")

    if datos.index.has_duplicates:
        raise ValueError(
            "Existen meses duplicados en la serie temporal."
        )

    print("\nDATOS CARGADOS CORRECTAMENTE")
    print("Meses analizados:", len(datos))
    print("Fuentes:", list(datos.columns))
    print(
        "Periodo:",
        datos.index.min(),
        "hasta",
        datos.index.max()
    )

    return datos


# =====================================================
# 3. FUNCIONES AUXILIARES
# =====================================================

def convertir_numero(valor):

    if valor is None or pd.isna(valor):
        return None

    return float(valor)


def obtener_intervalos_faltantes(serie):

    periodos_observados = serie[
        serie.notna()
    ].index

    intervalos = []

    for i in range(1, len(periodos_observados)):

        anterior = periodos_observados[i - 1]
        actual = periodos_observados[i]

        diferencia = (
            actual.ordinal - anterior.ordinal
        )

        if diferencia > 1:

            intervalos.append({
                "desde": str(anterior),
                "hasta": str(actual),
                "meses_sin_registros": int(
                    diferencia - 1
                )
            })

    return intervalos


# =====================================================
# 4. ANALISIS ESTADISTICO POR FUENTE
# =====================================================

def analizar_fuente(serie, fuente):

    observados = serie.dropna()

    periodos = observados.index

    if observados.empty:
        return {
            "fuente": fuente,
            "total_registros_observados": 0,
            "meses_con_datos": 0,
            "meses_sin_registros_en_archivo": len(serie),
            "observacion": "No existen registros observados."
        }

    # -------------------------------------------------
    # ESTADISTICAS DESCRIPTIVAS
    # -------------------------------------------------

    total = observados.sum()
    media = observados.mean()
    mediana = observados.median()
    desviacion = observados.std()

    minimo = observados.min()
    maximo = observados.max()

    mes_maximo = str(observados.idxmax())
    mes_minimo = str(observados.idxmin())

    # -------------------------------------------------
    # VARIABILIDAD
    # -------------------------------------------------

    coef_variacion = None

    if media != 0 and not pd.isna(desviacion):

        coef_variacion = (
            desviacion / media
        ) * 100

    # -------------------------------------------------
    # CAMBIOS ENTRE MESES CONSECUTIVOS OBSERVADOS
    # -------------------------------------------------

    diferencias = []
    variaciones_porcentuales = []

    for i in range(1, len(periodos)):

        anterior = periodos[i - 1]
        actual = periodos[i]

        # Solo comparar meses consecutivos
        if actual.ordinal - anterior.ordinal == 1:

            valor_anterior = observados.loc[anterior]
            valor_actual = observados.loc[actual]

            diferencias.append(
                float(valor_actual - valor_anterior)
            )

            if valor_anterior != 0:

                porcentaje = (
                    (valor_actual - valor_anterior)
                    / valor_anterior
                ) * 100

                variaciones_porcentuales.append(
                    float(porcentaje)
                )

    cambio_absoluto_medio = (
        np.mean(np.abs(diferencias))
        if diferencias else None
    )

    cambio_porcentual_medio = (
        np.mean(variaciones_porcentuales)
        if variaciones_porcentuales else None
    )

    # -------------------------------------------------
    # TENDENCIA LINEAL DESCRIPTIVA
    # -------------------------------------------------

    pendiente = None
    r2 = None

    if len(observados) >= 2:

        # Usamos el tiempo real entre meses observados.
        x = np.array([
            periodo.ordinal - periodos[0].ordinal
            for periodo in periodos
        ], dtype=float)

        y = observados.to_numpy(dtype=float)

        pendiente, intercepto = np.polyfit(
            x,
            y,
            1
        )

        predichos = pendiente * x + intercepto

        suma_error = np.sum(
            (y - predichos) ** 2
        )

        suma_total = np.sum(
            (y - np.mean(y)) ** 2
        )

        if suma_total > 0:

            r2 = 1 - (
                suma_error / suma_total
            )

        else:
            r2 = None

    # -------------------------------------------------
    # INTERPRETACION DE LA TENDENCIA
    # -------------------------------------------------

    if pendiente is None:

        interpretacion = (
            "No hay suficientes observaciones "
            "para estimar una tendencia."
        )

    elif pendiente > 0:

        interpretacion = (
            "Tendencia lineal descriptiva creciente."
        )

    elif pendiente < 0:

        interpretacion = (
            "Tendencia lineal descriptiva decreciente."
        )

    else:

        interpretacion = (
            "Tendencia lineal descriptiva estable."
        )

    # -------------------------------------------------
    # RESULTADO
    # -------------------------------------------------

    resultado = {

        "fuente": fuente,

        "total_registros_observados": int(total),

        "total_meses_analizados": int(len(serie)),

        "meses_con_datos": int(
            serie.notna().sum()
        ),

        "meses_sin_registros_en_archivo": int(
            serie.isna().sum()
        ),

        "meses_con_valor_cero_observado": int(
            (serie == 0).sum()
        ),

        "media_mensual": convertir_numero(media),

        "mediana_mensual": convertir_numero(mediana),

        "desviacion_estandar": convertir_numero(
            desviacion
        ),

        "valor_minimo": convertir_numero(minimo),

        "valor_maximo": convertir_numero(maximo),

        "mes_valor_minimo": mes_minimo,

        "mes_valor_maximo": mes_maximo,

        "coeficiente_variacion_porcentual": (
            convertir_numero(coef_variacion)
        ),

        "cambio_absoluto_medio_meses_consecutivos": (
            convertir_numero(cambio_absoluto_medio)
        ),

        "cambio_porcentual_medio_meses_consecutivos": (
            convertir_numero(cambio_porcentual_medio)
        ),

        "pendiente_lineal_registros_por_mes": (
            convertir_numero(pendiente)
        ),

        "r2_tendencia_lineal": convertir_numero(r2),

        "interpretacion_tendencia": interpretacion,

        "primer_mes_observado": str(periodos.min()),

        "ultimo_mes_observado": str(periodos.max()),

        "intervalos_sin_registros": (
            obtener_intervalos_faltantes(serie)
        )
    }

    return resultado


# =====================================================
# 5. GENERAR GRAFICAS INDIVIDUALES
# =====================================================

def generar_grafica_individual(datos, fuente):

    serie = datos[fuente]

    observados = serie.dropna()

    if observados.empty:
        print(
            f"No se generó gráfica para {fuente}: "
            "no existen observaciones."
        )
        return

    fechas = datos.index.to_timestamp()

    plt.figure(figsize=(12, 5))

    # Serie original: NaN conserva las discontinuidades
    plt.plot(
        fechas,
        serie.to_numpy(),
        marker="o",
        linewidth=1.8,
        label="Registros observados"
    )

    # Tendencia lineal descriptiva
    if len(observados) >= 2:

        periodos = observados.index

        x = np.array([
            periodo.ordinal - periodos[0].ordinal
            for periodo in periodos
        ], dtype=float)

        y = observados.to_numpy(dtype=float)

        pendiente, intercepto = np.polyfit(
            x,
            y,
            1
        )

        tendencia = pendiente * x + intercepto

        plt.plot(
            periodos.to_timestamp(),
            tendencia,
            linestyle="--",
            linewidth=2,
            label="Tendencia lineal descriptiva"
        )

    plt.title(
        f"Evolución mensual de alertas - {fuente}"
    )

    plt.xlabel("Mes")
    plt.ylabel("Cantidad de registros")

    plt.grid(
        True,
        alpha=0.3
    )

    plt.legend()
    plt.xticks(rotation=45)
    plt.tight_layout()

    ruta = (
        CARPETA_GRAFICAS /
        f"analisis_temporal_{fuente.lower()}.png"
    )

    plt.savefig(
        ruta,
        dpi=300,
        bbox_inches="tight"
    )

    plt.close()

    print("Gráfica generada:", ruta)


# =====================================================
# 6. GRAFICA COMPARATIVA
# =====================================================

def generar_grafica_comparativa(datos):

    plt.figure(figsize=(13, 6))

    for fuente in datos.columns:

        plt.plot(
            datos.index.to_timestamp(),
            datos[fuente],
            marker="o",
            linewidth=1.8,
            label=fuente
        )

    plt.title(
        "Comparación mensual de registros por fuente"
    )

    plt.xlabel("Mes")
    plt.ylabel("Cantidad de registros")

    plt.grid(
        True,
        alpha=0.3
    )

    plt.legend(title="Fuente")

    plt.xticks(rotation=45)

    plt.tight_layout()

    ruta = (
        CARPETA_GRAFICAS /
        "comparacion_temporal_fuentes.png"
    )

    plt.savefig(
        ruta,
        dpi=300,
        bbox_inches="tight"
    )

    plt.close()

    print("Gráfica comparativa generada:", ruta)


# =====================================================
# 7. GENERAR REPORTE
# =====================================================

def generar_reporte(resultados):

    ruta_json = (
        CARPETA_REPORTES /
        "reporte_analisis_temporal.json"
    )

    with open(
        ruta_json,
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

    # Resumen estadístico en CSV
    resumen = pd.DataFrame(
        resultados
    ).T

    ruta_csv = (
        CARPETA_REPORTES /
        "resumen_analisis_temporal.csv"
    )

    resumen.to_csv(
        ruta_csv,
        encoding="utf-8-sig"
    )

    print("\nREPORTES GENERADOS")
    print(ruta_json)
    print(ruta_csv)


# =====================================================
# 8. MOSTRAR RESUMEN
# =====================================================

def mostrar_resumen(resultados):

    print("\n")
    print("=" * 65)
    print("RESUMEN DEL ANALISIS TEMPORAL")
    print("=" * 65)

    for fuente, datos in resultados.items():

        print(f"\nFUENTE: {fuente}")
        print("-" * 50)

        print(
            "Total de registros:",
            datos["total_registros_observados"]
        )

        print(
            "Meses con datos:",
            datos["meses_con_datos"]
        )

        print(
            "Meses sin registros en archivo:",
            datos["meses_sin_registros_en_archivo"]
        )

        print(
            "Media mensual:",
            datos["media_mensual"]
        )

        print(
            "Desviacion estandar:",
            datos["desviacion_estandar"]
        )

        print(
            "Valor maximo:",
            datos["valor_maximo"]
        )

        print(
            "Mes del valor maximo:",
            datos["mes_valor_maximo"]
        )

        print(
            "Pendiente lineal:",
            datos["pendiente_lineal_registros_por_mes"]
        )

        print(
            "R2:",
            datos["r2_tendencia_lineal"]
        )

        print(
            "Tendencia:",
            datos["interpretacion_tendencia"]
        )


# =====================================================
# 9. EJECUCION PRINCIPAL
# =====================================================

def main():

    print("=" * 65)
    print("ECOBOL - ANALISIS TEMPORAL")
    print("=" * 65)

    # Cargar datos
    datos = cargar_datos()

    resultados = {}

    print("\nANALIZANDO FUENTES")
    print("-" * 65)

    # Analizar cada fuente
    for fuente in datos.columns:

        resultados[fuente] = analizar_fuente(
            datos[fuente],
            fuente
        )

        print(f"Analisis completado: {fuente}")

        generar_grafica_individual(
            datos,
            fuente
        )

    # Grafica comparativa
    print("\nGENERANDO COMPARACION")

    generar_grafica_comparativa(datos)

    # Mostrar resultados
    mostrar_resumen(resultados)

    # Guardar reportes
    generar_reporte(resultados)

    print("\n")
    print("=" * 65)
    print("ANALISIS TEMPORAL FINALIZADO CORRECTAMENTE")
    print("=" * 65)


if __name__ == "__main__":

    main()

