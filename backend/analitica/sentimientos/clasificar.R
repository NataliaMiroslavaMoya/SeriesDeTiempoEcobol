
# ============================================================
# ECOBOL - ANALISIS DE SENTIMIENTOS
# Clasificacion de comentarios mediante un lexicon en español
# ============================================================

suppressPackageStartupMessages({
  library(dplyr)
  library(readr)
  library(tidytext)
  library(stringr)
  library(tidyr)
  library(jsonlite)
})

# ============================================================
# 1. CONFIGURACION DE RUTAS
# ============================================================

argumentos <- commandArgs(trailingOnly = FALSE)
archivo_script <- grep("^--file=", argumentos, value = TRUE)

if (length(archivo_script) == 0) {
  stop("No se pudo identificar la ubicacion del script.")
}

script_path <- sub("^--file=", "", archivo_script[1])

script_dir <- normalizePath(
  dirname(script_path),
  winslash = "/",
  mustWork = TRUE
)

analitica_dir <- normalizePath(
  file.path(script_dir, ".."),
  winslash = "/",
  mustWork = TRUE
)

# Buscar los datos en originales o directamente en data
data_originales <- file.path(analitica_dir, "data", "originales")
data_directa <- file.path(analitica_dir, "data")

if (file.exists(file.path(data_originales, "comentarios.csv"))) {
  data_dir <- data_originales
} else {
  data_dir <- data_directa
}

out_dir <- file.path(analitica_dir, "output")

dir.create(
  out_dir,
  recursive = TRUE,
  showWarnings = FALSE
)

comentarios_file <- file.path(data_dir, "comentarios.csv")
lexico_file <- file.path(data_dir, "lexicon_es.csv")

cat("\n============================================\n")
cat("       ANALISIS DE SENTIMIENTOS ECOBOL\n")
cat("============================================\n")

cat("\nDirectorio de analitica:", analitica_dir)
cat("\nDirectorio de datos:", data_dir)
cat("\nDirectorio de resultados:", out_dir, "\n")

# ============================================================
# 2. VERIFICAR ARCHIVOS
# ============================================================

if (!file.exists(comentarios_file)) {
  stop(
    paste("No se encontro el archivo:", comentarios_file)
  )
}

if (!file.exists(lexico_file)) {
  stop(
    paste("No se encontro el archivo:", lexico_file)
  )
}

# ============================================================
# 3. LEER LOS DATOS
# ============================================================

comentarios <- read_csv(
  comentarios_file,
  show_col_types = FALSE
)

lexico <- read_csv(
  lexico_file,
  show_col_types = FALSE
)

# ============================================================
# 4. VALIDAR COLUMNAS
# ============================================================

columnas_comentarios <- c(
  "fecha",
  "modulo",
  "comentario"
)

columnas_lexico <- c(
  "palabra",
  "sentimiento"
)

if (!all(columnas_comentarios %in% names(comentarios))) {
  stop(
    "comentarios.csv debe contener: fecha, modulo y comentario."
  )
}

if (!all(columnas_lexico %in% names(lexico))) {
  stop(
    "lexicon_es.csv debe contener: palabra y sentimiento."
  )
}

# ============================================================
# 5. PREPARAR LOS COMENTARIOS
# ============================================================

comentarios <- comentarios %>%
  mutate(
    id = row_number(),
    fecha = as.Date(fecha),
    modulo = as.character(modulo),
    comentario = str_to_lower(
      str_trim(coalesce(as.character(comentario), ""))
    )
  )

cat("\nTotal de comentarios:", nrow(comentarios), "\n")

# ============================================================
# 6. PREPARAR EL LEXICON
# ============================================================

lexico <- lexico %>%
  mutate(
    palabra = str_to_lower(
      str_trim(as.character(palabra))
    ),
    sentimiento = str_to_lower(
      str_trim(as.character(sentimiento))
    )
  ) %>%
  filter(
    !is.na(palabra),
    palabra != "",
    sentimiento %in% c("positivo", "negativo")
  ) %>%
  distinct(palabra, sentimiento)

if (nrow(lexico) == 0) {
  stop("El lexicon no contiene palabras positivas o negativas validas.")
}

cat("Palabras del lexicon:", nrow(lexico), "\n")

# ============================================================
# 7. TOKENIZACION Y COMPARACION
# ============================================================

tokens <- comentarios %>%
  select(id, comentario) %>%
  unnest_tokens(
    output = palabra,
    input = comentario
  )

tokens_clasificados <- tokens %>%
  inner_join(
    lexico,
    by = "palabra"
  )

cat(
  "Palabras encontradas en el lexicon:",
  nrow(tokens_clasificados),
  "\n"
)

# ============================================================
# 8. CONTAR PALABRAS POSITIVAS Y NEGATIVAS
# ============================================================

conteo <- tokens_clasificados %>%
  count(id, sentimiento) %>%
  pivot_wider(
    names_from = sentimiento,
    values_from = n,
    values_fill = 0
  )

# Crear columnas aunque no se encuentre alguna categoria
if (!"positivo" %in% names(conteo)) {
  conteo$positivo <- integer(nrow(conteo))
}

if (!"negativo" %in% names(conteo)) {
  conteo$negativo <- integer(nrow(conteo))
}

# ============================================================
# 9. CLASIFICAR LOS COMENTARIOS
# ============================================================

resultado <- comentarios %>%
  left_join(
    conteo,
    by = "id"
  ) %>%
  mutate(
    positivo = replace_na(positivo, 0L),
    negativo = replace_na(negativo, 0L),

    puntaje = positivo - negativo,

    clasificacion = case_when(
      puntaje > 0 ~ "positivo",
      puntaje < 0 ~ "negativo",
      TRUE ~ "neutral"
    )
  )

# ============================================================
# 10. GENERAR RESUMEN POR SENTIMIENTO
# ============================================================

resumen_general <- resultado %>%
  count(
    clasificacion,
    name = "cantidad"
  ) %>%
  complete(
    clasificacion = c("positivo", "negativo", "neutral"),
    fill = list(cantidad = 0)
  )

# ============================================================
# 11. RESUMEN POR MODULO
# ============================================================

resumen_modulos <- resultado %>%
  count(
    modulo,
    clasificacion,
    name = "cantidad"
  )

# ============================================================
# 12. RESUMEN MENSUAL
# ============================================================

resumen_mensual <- resultado %>%
  mutate(
    mes = if_else(
      is.na(fecha),
      "Sin fecha",
      format(fecha, "%Y-%m")
    )
  ) %>%
  count(
    mes,
    clasificacion,
    name = "cantidad"
  )

# ============================================================
# 13. GUARDAR ARCHIVOS CSV
# ============================================================

write_csv(
  resultado,
  file.path(out_dir, "sentimientos_clasificados.csv")
)

write_csv(
  resumen_modulos,
  file.path(out_dir, "resumen_sentimientos.csv")
)

write_csv(
  resumen_mensual,
  file.path(out_dir, "sentimientos_mensuales.csv")
)

# ============================================================
# 14. MOSTRAR RESULTADOS
# ============================================================

cat("\n============================================\n")
cat("          RESULTADOS DEL ANALISIS\n")
cat("============================================\n")

print(resumen_general)

cat("\nComentarios por modulo:\n")
print(resumen_modulos)

cat("\nComentarios por mes:\n")
print(resumen_mensual)

cat("\nArchivos generados correctamente:\n")
cat("- sentimientos_clasificados.csv\n")
cat("- resumen_sentimientos.csv\n")
cat("- sentimientos_mensuales.csv\n")

cat("\nUbicacion:", out_dir, "\n")

cat("\nAdvertencia: clasificacion lexica basica.")
cat("\nNo identifica completamente negaciones, ironia ni contexto.\n")

cat("\n============================================\n")
cat("       PROCESAMIENTO FINALIZADO\n")
cat("============================================\n")
