
"""
ECOBOL - EJECUTOR GENERAL DE ANALITICA

Coordina los procesos de:
- Preparacion de datos
- Analisis exploratorio
- Analisis temporal
- Analisis por fuente
- Diagnostico de cobertura
- Diagnostico de series
- Optimizacion del mapa

Verifica y organiza los resultados para la API Flask.

No reemplaza los archivos originales ni inventa resultados.
"""

import json
import subprocess
import sys

from pathlib import Path
from datetime import datetime


# =====================================================
# 1. RUTAS PRINCIPALES
# =====================================================

BASE_DIR = Path(__file__).resolve().parent

BACKEND_DIR = BASE_DIR.parent

PROCESAMIENTO_DIR = BASE_DIR / "procesamiento"

RESULTADOS_DIR = BASE_DIR / "resultados"

SERIES_DIR = RESULTADOS_DIR / "series"

REPORTES_DIR = RESULTADOS_DIR / "reportes"

GRAFICAS_DIR = RESULTADOS_DIR / "graficas"

MAPAS_DIR = RESULTADOS_DIR / "mapas"

DATA_DIR = BASE_DIR / "data"


# =====================================================
# 2. ARCHIVOS DE PROCESAMIENTO
# =====================================================

PROCESOS = [
    "preparar_datos.py",
    "analisis_exploratorio.py",
    "analisis_temporal.py",
    "analisis_por_fuente.py",
    "diagnostico_cobertura.py",
    "diagnostico_series.py",
    "optimizar_mapa.py"
]


# =====================================================
# 3. ARCHIVOS CSV ESPERADOS
# =====================================================

CSV_ESPERADOS = [
    "serie_mensual_bolivia.csv",
    "serie_mensual_por_fuente.csv",
    "conteos_observados_por_fuente.csv",
    "disponibilidad_por_fuente.csv",
    "series_mensuales_areas.csv",
    "series_mensuales_departamento.csv"
]


# =====================================================
# 4. CREAR CARPETAS NECESARIAS
# =====================================================

def crear_carpetas():

    carpetas = [
        RESULTADOS_DIR,
        SERIES_DIR,
        REPORTES_DIR,
        GRAFICAS_DIR,
        MAPAS_DIR
    ]

    for carpeta in carpetas:
        carpeta.mkdir(parents=True, exist_ok=True)


# =====================================================
# 5. EJECUTAR UN PROCESO PYTHON
# =====================================================

def ejecutar_proceso(nombre):

    archivo = PROCESAMIENTO_DIR / nombre

    if not archivo.exists():

        print(f"[NO ENCONTRADO] {nombre}")

        return {
            "archivo": nombre,
            "estado": "no_encontrado"
        }

    print("\n" + "=" * 60)
    print(f"EJECUTANDO: {nombre}")
    print("=" * 60)

    try:

        resultado = subprocess.run(
            [sys.executable, str(archivo)],
            cwd=str(BACKEND_DIR.parent),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=600
        )

        if resultado.stdout:
            print(resultado.stdout)

        if resultado.stderr:
            print(resultado.stderr)

        if resultado.returncode == 0:

            print(f"[CORRECTO] {nombre}")

            estado = "correcto"

        else:

            print(f"[ERROR] {nombre}")

            estado = "error"

        return {
            "archivo": nombre,
            "estado": estado,
            "codigo_salida": resultado.returncode
        }

    except subprocess.TimeoutExpired:

        print(f"[TIEMPO AGOTADO] {nombre}")

        return {
            "archivo": nombre,
            "estado": "tiempo_agotado"
        }

    except OSError as error:

        print(f"[ERROR DE EJECUCION] {error}")

        return {
            "archivo": nombre,
            "estado": "error",
            "detalle": str(error)
        }


# =====================================================
# 6. COMPROBAR ARCHIVOS CSV
# =====================================================

def comprobar_csv():

    print("\n" + "=" * 60)
    print("VERIFICACION DE ARCHIVOS CSV")
    print("=" * 60)

    resultados = []

    for nombre in CSV_ESPERADOS:

        archivo = SERIES_DIR / nombre

        existe = archivo.exists()

        if existe:

            tamano = round(
                archivo.stat().st_size / 1024,
                2
            )

            print(f"[OK] {nombre} ({tamano} KB)")

        else:

            print(f"[FALTA] {nombre}")

        resultados.append({
            "archivo": nombre,
            "disponible": existe
        })

    return resultados


# =====================================================
# 7. COMPROBAR RESULTADOS JSON
# =====================================================

def comprobar_json():

    archivos = [
        "series.json",
        "predicciones.json",
        "sentimientos.json",
        "anomalias.json"
    ]

    resultados = {}

    print("\n" + "=" * 60)
    print("VERIFICACION DE RESULTADOS JSON")
    print("=" * 60)

    for nombre in archivos:

        archivo = RESULTADOS_DIR / nombre

        if not archivo.exists():

            resultados[nombre] = False

            print(f"[PENDIENTE] {nombre}")

            continue

        try:

            with open(
                archivo,
                "r",
                encoding="utf-8"
            ) as f:

                json.load(f)

            resultados[nombre] = True

            print(f"[OK] {nombre}")

        except (json.JSONDecodeError, OSError):

            resultados[nombre] = False

            print(f"[INVALIDO] {nombre}")

    return resultados


# =====================================================
# 8. GUARDAR REPORTE DE EJECUCION
# =====================================================

def guardar_reporte(
    procesos,
    csv,
    json_resultados
):

    reporte = {

        "proyecto": "EcoBol",

        "fecha_ejecucion": datetime.now().isoformat(
            timespec="seconds"
        ),

        "procesos": procesos,

        "archivos_csv": csv,

        "resultados_json": json_resultados,

        "resumen": {

            "procesos_correctos": sum(
                1
                for p in procesos
                if p["estado"] == "correcto"
            ),

            "procesos_con_error": sum(
                1
                for p in procesos
                if p["estado"] == "error"
            ),

            "csv_disponibles": sum(
                1
                for c in csv
                if c["disponible"]
            ),

            "json_disponibles": sum(
                1
                for disponible in json_resultados.values()
                if disponible
            )
        }
    }

    archivo = REPORTES_DIR / "ejecucion_analitica.json"

    with open(
        archivo,
        "w",
        encoding="utf-8"
    ) as f:

        json.dump(
            reporte,
            f,
            ensure_ascii=False,
            indent=4
        )

    print("\nReporte guardado en:")

    print(archivo)


# =====================================================
# 9. EJECUCION PRINCIPAL
# =====================================================

def main():

    print("\n")
    print("=" * 65)
    print("ECOBOL - SISTEMA GENERAL DE ANALITICA")
    print("=" * 65)

    crear_carpetas()

    procesos_ejecutados = []

    # Ejecutar procesos de procesamiento
    for nombre in PROCESOS:

        resultado = ejecutar_proceso(nombre)

        procesos_ejecutados.append(resultado)

    # Verificar resultados
    csv = comprobar_csv()

    json_resultados = comprobar_json()

    # Guardar reporte
    guardar_reporte(
        procesos_ejecutados,
        csv,
        json_resultados
    )

    print("\n" + "=" * 65)
    print("RESUMEN FINAL DE ECOBOL")
    print("=" * 65)

    print(
        "Procesos ejecutados:",
        len(procesos_ejecutados)
    )

    print(
        "CSV disponibles:",
        sum(1 for c in csv if c["disponible"]),
        "/",
        len(csv)
    )

    print(
        "JSON disponibles:",
        sum(1 for x in json_resultados.values() if x),
        "/",
        len(json_resultados)
    )

    print("\nProceso de analitica finalizado.")


if __name__ == "__main__":
    main()
