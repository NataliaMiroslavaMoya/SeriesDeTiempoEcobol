
from pathlib import Path
import geopandas as gpd
import json
import sys


# =====================================================
# 1. RUTAS DEL PROYECTO
# =====================================================

BASE_DIR = Path(__file__).resolve().parents[3]

CARPETA_MAPAS = (
    BASE_DIR / "backend" / "analitica" /
    "resultados" / "mapas"
)

ARCHIVO_ORIGINAL = (
    CARPETA_MAPAS / "alertas_bolivia.geojson"
)

ARCHIVO_OPTIMIZADO = (
    CARPETA_MAPAS / "alertas_bolivia_optimizado.geojson"
)

ARCHIVO_REPORTE = (
    BASE_DIR / "backend" / "analitica" /
    "resultados" / "reportes" /
    "reporte_optimizacion_mapa.json"
)

# Tolerancia en metros para la simplificación
TOLERANCIA_METROS = 30


# =====================================================
# 2. VALIDAR ARCHIVO ORIGINAL
# =====================================================

def validar_archivo():

    if not ARCHIVO_ORIGINAL.exists():

        raise FileNotFoundError(
            f"No existe el mapa original: {ARCHIVO_ORIGINAL}"
        )

    if ARCHIVO_ORIGINAL.stat().st_size == 0:

        raise ValueError(
            "El archivo GeoJSON original está vacío."
        )


# =====================================================
# 3. CARGAR MAPA
# =====================================================

def cargar_mapa():

    print("\nLEYENDO ARCHIVO GEOGRÁFICO")
    print("-" * 55)

    gdf = gpd.read_file(
        ARCHIVO_ORIGINAL
    )

    if gdf.empty:

        raise ValueError(
            "El mapa original no contiene alertas."
        )

    if gdf.crs is None:

        raise ValueError(
            "El GeoJSON no tiene un sistema de coordenadas definido. "
            "No se puede transformar con seguridad."
        )

    print("Alertas originales:", len(gdf))

    print("Sistema de coordenadas:", gdf.crs)

    return gdf


# =====================================================
# 4. LIMPIAR GEOMETRÍAS
# =====================================================

def limpiar_geometrias(gdf):

    print("\nVALIDANDO GEOMETRÍAS")
    print("-" * 55)

    cantidad_original = len(gdf)

    # Eliminar geometrías nulas y vacías
    gdf = gdf[
        gdf.geometry.notna()
    ].copy()

    gdf = gdf[
        ~gdf.geometry.is_empty
    ].copy()

    # Corregir geometrías inválidas cuando sea posible
    invalidas_antes = int(
        (~gdf.geometry.is_valid).sum()
    )

    if invalidas_antes > 0:

        print(
            "Geometrías inválidas encontradas:",
            invalidas_antes
        )

        gdf["geometry"] = gdf.geometry.make_valid()

    # Eliminar geometrías que sigan siendo inválidas
    gdf = gdf[
        gdf.geometry.notna()
    ].copy()

    gdf = gdf[
        ~gdf.geometry.is_empty
    ].copy()

    invalidas_finales = int(
        (~gdf.geometry.is_valid).sum()
    )

    if invalidas_finales > 0:

        raise ValueError(
            "Existen geometrías inválidas que no pudieron corregirse."
        )

    eliminadas = cantidad_original - len(gdf)

    print("Alertas eliminadas:", eliminadas)

    print("Alertas válidas:", len(gdf))

    return gdf, eliminadas, invalidas_antes


# =====================================================
# 5. SIMPLIFICAR GEOMETRÍAS
# =====================================================

def simplificar_geometrias(gdf):

    print("\nSIMPLIFICANDO GEOMETRÍAS")
    print("-" * 55)

    # Para Bolivia utilizamos una proyección métrica
    # adecuada para operaciones de simplificación.
    gdf_proyectado = gdf.to_crs(
        epsg=32719
    )

    gdf_proyectado["geometry"] = (
        gdf_proyectado.geometry.simplify(
            tolerance=TOLERANCIA_METROS,
            preserve_topology=True
        )
    )

    # Regresar a coordenadas geográficas
    gdf_final = gdf_proyectado.to_crs(
        epsg=4326
    )

    print(
        "Tolerancia aplicada:",
        TOLERANCIA_METROS,
        "metros"
    )

    return gdf_final


# =====================================================
# 6. SELECCIONAR CAMPOS
# =====================================================

def seleccionar_columnas(gdf):

    columnas = [

        "codealerta",
        "fonte",
        "department",
        "municipali",
        "natprotect",
        "areaha",
        "datadetec",
        "periodo",
        "geometry"

    ]

    columnas_disponibles = [
        columna
        for columna in columnas
        if columna in gdf.columns
    ]

    gdf = gdf[columnas_disponibles].copy()

    print("\nCAMPOS CONSERVADOS")

    print(columnas_disponibles)

    return gdf


# =====================================================
# 7. GUARDAR MAPA OPTIMIZADO
# =====================================================

def guardar_mapa(gdf):

    print("\nGUARDANDO MAPA OPTIMIZADO")
    print("-" * 55)

    gdf.to_file(
        ARCHIVO_OPTIMIZADO,
        driver="GeoJSON",
        index=False
    )

    if not ARCHIVO_OPTIMIZADO.exists():

        raise RuntimeError(
            "No se pudo generar el GeoJSON optimizado."
        )

    if ARCHIVO_OPTIMIZADO.stat().st_size == 0:

        raise RuntimeError(
            "El archivo GeoJSON generado está vacío."
        )

    tamano_mb = (
        ARCHIVO_OPTIMIZADO.stat().st_size /
        1024 / 1024
    )

    print("Mapa guardado:", ARCHIVO_OPTIMIZADO)

    print("Alertas conservadas:", len(gdf))

    print("Tamaño final:", round(tamano_mb, 2), "MB")

    return tamano_mb


# =====================================================
# 8. GENERAR REPORTE
# =====================================================

def generar_reporte(
    originales,
    optimizados,
    eliminadas,
    invalidas,
    tamano
):

    reporte = {

        "tipo_proceso": "Optimizacion de mapa de alertas",

        "archivo_original": str(
            ARCHIVO_ORIGINAL.name
        ),

        "archivo_optimizado": str(
            ARCHIVO_OPTIMIZADO.name
        ),

        "alertas_originales": int(originales),

        "alertas_optimizadas": int(optimizados),

        "geometrias_eliminadas": int(eliminadas),

        "geometrias_invalidas_detectadas": int(invalidas),

        "tolerancia_simplificacion_metros": (
            TOLERANCIA_METROS
        ),

        "sistema_coordenadas_final": "EPSG:4326",

        "tamano_final_mb": round(tamano, 2)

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
            ensure_ascii=False
        )

    print("\nReporte generado:", ARCHIVO_REPORTE)


# =====================================================
# 9. EJECUCIÓN PRINCIPAL
# =====================================================

def optimizar_mapa():

    try:

        print("=" * 60)
        print("ECOBOL - OPTIMIZACION DEL MAPA")
        print("=" * 60)

        CARPETA_MAPAS.mkdir(
            parents=True,
            exist_ok=True
        )

        ARCHIVO_REPORTE.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        validar_archivo()

        gdf = cargar_mapa()

        total_original = len(gdf)

        gdf, eliminadas, invalidas = (
            limpiar_geometrias(gdf)
        )

        gdf = simplificar_geometrias(gdf)

        gdf = seleccionar_columnas(gdf)

        tamano = guardar_mapa(gdf)

        generar_reporte(
            total_original,
            len(gdf),
            eliminadas,
            invalidas,
            tamano
        )

        print("\n" + "=" * 60)
        print("OPTIMIZACION FINALIZADA CORRECTAMENTE")
        print("=" * 60)

    except Exception as error:

        print("\nERROR DURANTE LA OPTIMIZACION:")
        print(error)

        sys.exit(1)


if __name__ == "__main__":

    optimizar_mapa()
