
from pathlib import Path
import json
import zipfile
import sys

import pandas as pd
import geopandas as gpd


# =====================================================
# 1. RUTAS DEL PROYECTO
# =====================================================

# Este archivo está dentro de backend/analitica/procesamiento
BASE_DIR = Path(__file__).resolve().parents[3]

CARPETA_DATOS = (
    BASE_DIR / "backend" / "analitica" / "data"
)

CARPETA_ORIGINAL = (
    CARPETA_DATOS / "originales" / "mapbiomas_alerta"
)

CARPETA_EXTRAIDA = CARPETA_ORIGINAL / "extraido"

CARPETA_PROCESADOS = (
    CARPETA_DATOS / "procesados"
)

CARPETA_RESULTADOS = (
    BASE_DIR / "backend" / "analitica" / "resultados"
)

CARPETA_SERIES = CARPETA_RESULTADOS / "series"
CARPETA_MAPAS = CARPETA_RESULTADOS / "mapas"
CARPETA_REPORTES = CARPETA_RESULTADOS / "reportes"


# =====================================================
# 2. CREAR CARPETAS
# =====================================================

def crear_carpetas():

    carpetas = [
        CARPETA_EXTRAIDA,
        CARPETA_PROCESADOS,
        CARPETA_SERIES,
        CARPETA_MAPAS,
        CARPETA_REPORTES
    ]

    for carpeta in carpetas:
        carpeta.mkdir(parents=True, exist_ok=True)


# =====================================================
# 3. BUSCAR Y EXTRAER EL SHAPEFILE
# =====================================================



def extraer_archivo():

    print("\nBuscando archivo ZIP de MapBiomas...")
    print("Carpeta:", CARPETA_ORIGINAL)

    # Comprobar si existe la carpeta
    if not CARPETA_ORIGINAL.exists():
        raise FileNotFoundError(
            f"No existe la carpeta: {CARPETA_ORIGINAL}"
        )

    # Mostrar todos los archivos ZIP encontrados
    archivos_zip = list(CARPETA_ORIGINAL.glob("*.zip"))

    print("\nZIP encontrados:", len(archivos_zip))

    for archivo in archivos_zip:
        print(" -", archivo.name)

    if not archivos_zip:
        raise FileNotFoundError(
            "No se encontró el archivo ZIP."
        )

    archivo_zip = archivos_zip[0]

    print("\nArchivo seleccionado:", archivo_zip.name)

    # Extraer archivo
    with zipfile.ZipFile(archivo_zip, "r") as archivo:
        archivo.extractall(CARPETA_EXTRAIDA)

    # Buscar Shapefile
    archivos_shp = list(CARPETA_EXTRAIDA.rglob("*.shp"))

    if not archivos_shp:
        raise FileNotFoundError(
            "No se encontró ningún archivo SHP dentro del ZIP."
        )

    print("\nShapefile encontrado:")
    print(archivos_shp[0])

    print("\nExtracción completada correctamente.")

    return archivos_shp[0]


# =====================================================
# 4. CARGAR INFORMACIÓN GEOGRÁFICA
# =====================================================

def cargar_datos(ruta_shp):

    print("\nCargando información geográfica...")

    datos = gpd.read_file(
        ruta_shp,
        engine="pyogrio"
    )

    if datos.empty:
        raise ValueError("El Shapefile no contiene registros.")

    print("Registros encontrados:", len(datos))
    print("Sistema de coordenadas:", datos.crs)

    return datos


# =====================================================
# 5. LIMPIAR Y VALIDAR CAMPOS
# =====================================================

def limpiar_datos(datos):

    print("\nPreparando datos...")

    columnas_necesarias = [
        "codealerta",
        "fonte",
        "department",
        "municipali",
        "natprotect",
        "areaha",
        "anodetec",
        "datadetec",
        "geometry"
    ]

    faltantes = [
        columna
        for columna in columnas_necesarias
        if columna not in datos.columns
    ]

    if faltantes:
        raise ValueError(
            f"Faltan columnas necesarias: {faltantes}"
        )

    datos = datos.copy()

    # Convertir fecha de detección
    datos["datadetec"] = pd.to_datetime(
        datos["datadetec"],
        errors="coerce"
    )

    # Convertir superficie
    datos["areaha"] = pd.to_numeric(
        datos["areaha"],
        errors="coerce"
    )

    # Limpiar textos
    columnas_texto = [
        "fonte",
        "department",
        "municipali",
        "natprotect"
    ]

    for columna in columnas_texto:

        datos[columna] = (
            datos[columna]
            .astype("string")
            .str.strip()
        )

    # Eliminar fechas inválidas
    datos = datos.dropna(
        subset=["datadetec", "geometry"]
    )

    # Eliminar geometrías vacías o inválidas
    datos = datos[
        datos.geometry.notna()
        & ~datos.geometry.is_empty
        & datos.geometry.is_valid
    ].copy()

    # Crear variables temporales
    datos["anio"] = datos["datadetec"].dt.year

    datos["mes"] = datos["datadetec"].dt.month

    datos["periodo"] = (
        datos["datadetec"]
        .dt.to_period("M")
        .astype(str)
    )

    # Limpiar nombres de áreas protegidas
    datos["area_protegida"] = (
        datos["natprotect"]
        .str.strip()
        .str.strip("()")
        .str.strip('"')
    )

    datos["area_protegida"] = (
        datos["area_protegida"]
        .replace("", pd.NA)
    )

    print("Registros válidos:", len(datos))

    return datos


# =====================================================
# 6. GUARDAR TABLA LIMPIA
# =====================================================

def guardar_datos_limpios(datos):

    print("\nGuardando datos procesados...")

    tabla = pd.DataFrame(datos.drop(columns="geometry"))

    ruta_csv = (
        CARPETA_PROCESADOS / "alertas_limpias.csv"
    )

    tabla.to_csv(
        ruta_csv,
        index=False,
        encoding="utf-8-sig"
    )

    print("Archivo generado:", ruta_csv)


# =====================================================
# 7. GENERAR SERIES MENSUALES GENERALES
# =====================================================

def generar_serie_general(datos):

    print("\nGenerando serie mensual general...")

    serie = (
        datos.groupby("periodo")
        .agg(
            cantidad_alertas=("codealerta", "count"),
            superficie_alertas_ha=("areaha", "sum")
        )
        .reset_index()
        .sort_values("periodo")
    )

    ruta = CARPETA_SERIES / "serie_mensual_bolivia.csv"

    serie.to_csv(
        ruta,
        index=False,
        encoding="utf-8-sig"
    )

    print("Serie general guardada:", ruta)

    return serie


# =====================================================
# 8. GENERAR SERIES POR DEPARTAMENTO
# =====================================================

def generar_series_departamento(datos):

    print("\nGenerando series por departamento...")

    datos_validos = datos.dropna(
        subset=["department"]
    )

    serie = (
        datos_validos.groupby(
            ["department", "periodo"]
        )
        .agg(
            cantidad_alertas=("codealerta", "count"),
            superficie_alertas_ha=("areaha", "sum")
        )
        .reset_index()
        .sort_values(["department", "periodo"])
    )

    ruta = (
        CARPETA_SERIES /
        "series_mensuales_departamento.csv"
    )

    serie.to_csv(
        ruta,
        index=False,
        encoding="utf-8-sig"
    )

    print("Series por departamento guardadas.")

    return serie


# =====================================================
# 9. GENERAR SERIES POR ÁREA PROTEGIDA
# =====================================================


def generar_series_areas(datos):

    print("\nGenerando series por área protegida...")

    datos_areas = datos.dropna(
        subset=["area_protegida"]
    ).copy()

    # Separar las alertas que pertenecen a varias áreas.
    # Una misma alerta podrá aparecer en cada área asociada.
    datos_areas["area_protegida"] = (
        datos_areas["area_protegida"]
        .astype("string")
        .str.split(",")
    )

    datos_areas = datos_areas.explode(
        "area_protegida"
    )

    datos_areas["area_protegida"] = (
        datos_areas["area_protegida"]
        .str.strip()
    )

    datos_areas = datos_areas[
        datos_areas["area_protegida"].notna()
        & (datos_areas["area_protegida"] != "")
    ].copy()

    serie = (
        datos_areas.groupby(
            ["area_protegida", "periodo"]
        )
        .agg(
            cantidad_alertas=("codealerta", "count"),
            superficie_alertas_ha=("areaha", "sum")
        )
        .reset_index()
        .sort_values(
            ["area_protegida", "periodo"]
        )
    )

    ruta = (
        CARPETA_SERIES /
        "series_mensuales_areas.csv"
    )

    serie.to_csv(
        ruta,
        index=False,
        encoding="utf-8-sig"
    )

    print("Series por área protegida guardadas.")
    print("Áreas identificadas:", serie["area_protegida"].nunique())

    return serie



# =====================================================
# 10. GENERAR GEOJSON PARA EL MAPA
# =====================================================

def generar_geojson(datos):

    print("\nPreparando mapa geográfico...")

    geo = datos.to_crs("EPSG:4326").copy()

    columnas = [
        "codealerta",
        "fonte",
        "department",
        "municipali",
        "area_protegida",
        "areaha",
        "datadetec",
        "periodo"
    ]

    geo = geo[columnas + ["geometry"]]

    # Convertir fechas a texto
    geo["datadetec"] = (
        geo["datadetec"].dt.strftime("%Y-%m-%d")
    )

    # Evitar valores nulos no válidos en JSON
    geo = geo.astype({
        "areaha": "float64"
    })

    ruta = CARPETA_MAPAS / "alertas_bolivia.geojson"

    geo.to_file(
        ruta,
        driver="GeoJSON",
        encoding="utf-8", engine="pyogrio"
    )

    print("GeoJSON generado:", ruta)


# =====================================================
# 11. GENERAR REPORTE DE CALIDAD
# =====================================================

def generar_reporte(datos, serie):

    print("\nGenerando reporte de calidad...")

    fechas = datos["datadetec"]

    reporte = {
        "total_registros": int(len(datos)),

        "fecha_inicial": str(
            fechas.min().date()
        ),

        "fecha_final": str(
            fechas.max().date()
        ),

        "departamentos": sorted(
            datos["department"]
            .dropna()
            .unique()
            .tolist()
        ),

        "cantidad_departamentos": int(
            datos["department"].nunique()
        ),

        "fuentes": (
            datos["fonte"]
            .value_counts()
            .to_dict()
        ),

        "registros_sin_area_protegida": int(
            datos["area_protegida"].isna().sum()
        ),

        "registros_sin_superficie": int(
            datos["areaha"].isna().sum()
        ),

        "meses_con_registros": int(
            serie["periodo"].nunique()
        ),

        "total_superficie_alertas_ha": float(
            datos["areaha"].sum()
        )
    }

    ruta = (
        CARPETA_REPORTES /
        "reporte_calidad.json"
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

    print("Reporte guardado:", ruta)


# =====================================================
# 12. EJECUTAR TODO EL PROCESAMIENTO
# =====================================================

def main():

    try:

        print("=" * 55)
        print("ECOBOL - PROCESAMIENTO DE DATOS AMBIENTALES")
        print("=" * 55)

        crear_carpetas()

        ruta_shp = extraer_archivo()

        datos = cargar_datos(ruta_shp)

        datos = limpiar_datos(datos)

        guardar_datos_limpios(datos)

        serie_general = generar_serie_general(datos)

        generar_series_departamento(datos)

        generar_series_areas(datos)

        generar_geojson(datos)

        generar_reporte(
            datos,
            serie_general
        )

        print("\n" + "=" * 55)
        print("PROCESAMIENTO FINALIZADO CORRECTAMENTE")
        print("=" * 55)

        print("\nArchivos generados:")
        print("- alertas_limpias.csv")
        print("- serie_mensual_bolivia.csv")
        print("- series_mensuales_departamento.csv")
        print("- series_mensuales_areas.csv")
        print("- alertas_bolivia.geojson")
        print("- reporte_calidad.json")

    except Exception as error:

        print("\nERROR DURANTE EL PROCESAMIENTO:")
        print(error)

        sys.exit(1)


if __name__ == "__main__":
    main()
