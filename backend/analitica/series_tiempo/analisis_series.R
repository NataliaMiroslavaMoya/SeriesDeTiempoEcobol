
# ============================================================
# ECOBOL
# ANALISIS Y PREDICCION DE SERIES DE TIEMPO
# ============================================================

# 1. PAQUETES
# ------------------------------------------------------------

paquetes <- c("forecast", "jsonlite")

for (paquete in paquetes) {
  if (!requireNamespace(paquete, quietly = TRUE)) {
    stop(
      paste(
        "Falta instalar el paquete:",
        paquete,
        "- Ejecuta install.packages() en R."
      )
    )
  }
}

library(forecast)
library(jsonlite)



# ============================================================
# 2. RUTAS DEL PROYECTO
# ============================================================

# Obtener la ruta del archivo que está ejecutando Rscript
argumentos <- commandArgs(trailingOnly = FALSE)

archivo_script <- grep(
  "^--file=",
  argumentos,
  value = TRUE
)

if (length(archivo_script) == 0) {
  stop("No se pudo identificar la ruta del archivo R.")
}

RUTA_SCRIPT <- sub(
  "^--file=",
  "",
  archivo_script[1]
)

RUTA_SCRIPT <- normalizePath(
  RUTA_SCRIPT,
  winslash = "/",
  mustWork = TRUE
)

# La estructura es:
# Seriesdetiempo/
#   backend/
#     analitica/
#       series_tiempo/
#         analisis_series.R

CARPETA_SCRIPT <- dirname(RUTA_SCRIPT)

BASE_DIR <- normalizePath(
  file.path(
    CARPETA_SCRIPT,
    "..",
    "..",
    ".."
  ),
  winslash = "/",
  mustWork = TRUE
)

# Carpetas de resultados
CARPETA_RESULTADOS <- file.path(
  BASE_DIR,
  "backend",
  "analitica",
  "resultados"
)

CARPETA_SERIES <- file.path(
  CARPETA_RESULTADOS,
  "series"
)

CARPETA_GRAFICAS <- file.path(
  CARPETA_RESULTADOS,
  "graficas"
)

# Archivos de entrada
ARCHIVO_DATOS <- file.path(
  CARPETA_SERIES,
  "serie_mensual_bolivia.csv"
)

# Archivos de salida
ARCHIVO_SERIES_JSON <- file.path(
  CARPETA_RESULTADOS,
  "series.json"
)

ARCHIVO_PREDICCIONES <- file.path(
  CARPETA_RESULTADOS,
  "predicciones.json"
)

ARCHIVO_REPORTE <- file.path(
  CARPETA_RESULTADOS,
  "reportes",
  "reporte_analisis_series.json"
)

# Horizonte de predicción
HORIZONTE <- 6


# Mostrar rutas para verificar
cat("Directorio del proyecto:", BASE_DIR, "\n")
cat("Archivo de datos:", ARCHIVO_DATOS, "\n")


# 3. CREAR CARPETAS
# ------------------------------------------------------------

crear_carpetas <- function() {

  carpetas <- c(
    CARPETA_RESULTADOS,
    CARPETA_SERIES,
    CARPETA_GRAFICAS,
    dirname(ARCHIVO_REPORTE)
  )

  for (carpeta in carpetas) {
    dir.create(
      carpeta,
      recursive = TRUE,
      showWarnings = FALSE
    )
  }
}


# 4. CARGAR Y VALIDAR DATOS
# ------------------------------------------------------------

cargar_datos <- function() {

  cat("\nCARGANDO DATOS NACIONALES\n")
  cat("--------------------------------------\n")

  if (!file.exists(ARCHIVO_DATOS)) {
    stop(
      paste(
        "No se encontró el archivo:",
        ARCHIVO_DATOS
      )
    )
  }


datos <- read.csv(
  ARCHIVO_DATOS,
  stringsAsFactors = FALSE,
  check.names = FALSE,
  fileEncoding = "UTF-8-BOM"
)

# Limpiar posibles marcas BOM y espacios de los encabezados
names(datos) <- trimws(
  sub("^\ufeff", "", names(datos))
)


  columnas_necesarias <- c(
    "periodo",
    "cantidad_alertas",
    "superficie_alertas_ha"
  )

  faltantes <- setdiff(
    columnas_necesarias,
    names(datos)
  )

  if (length(faltantes) > 0) {
    stop(
      paste(
        "Faltan columnas en el CSV:",
        paste(faltantes, collapse = ", ")
      )
    )
  }

  datos$periodo <- as.Date(
    paste0(datos$periodo, "-01"),
    format = "%Y-%m-%d"
  )

  datos$cantidad_alertas <- suppressWarnings(
    as.numeric(datos$cantidad_alertas)
  )

  datos$superficie_alertas_ha <- suppressWarnings(
    as.numeric(datos$superficie_alertas_ha)
  )

  datos <- datos[
    !is.na(datos$periodo),
    ,
    drop = FALSE
  ]

  datos <- datos[
    order(datos$periodo),
    ,
    drop = FALSE
  ]

  if (nrow(datos) == 0) {
    stop("No existen registros mensuales válidos.")
  }

  if (anyDuplicated(datos$periodo)) {
    stop(
      paste(
        "Existen periodos duplicados.",
        "Revisa serie_mensual_bolivia.csv antes de continuar."
      )
    )
  }

  if (
    any(datos$cantidad_alertas < 0, na.rm = TRUE) ||
    any(datos$superficie_alertas_ha < 0, na.rm = TRUE)
  ) {
    stop("Se encontraron valores negativos en los indicadores.")
  }

  cat("Registros mensuales:", nrow(datos), "\n")
  cat(
    "Periodo inicial:",
    format(min(datos$periodo), "%Y-%m"),
    "\n"
  )
  cat(
    "Periodo final:",
    format(max(datos$periodo), "%Y-%m"),
    "\n"
  )

  datos
}


# 5. COMPLETAR CALENDARIO MENSUAL
# ------------------------------------------------------------

completar_calendario <- function(datos) {

  inicio <- as.Date(
    format(min(datos$periodo), "%Y-%m-01")
  )

  fin <- as.Date(
    format(max(datos$periodo), "%Y-%m-01")
  )

  calendario <- seq(
    from = inicio,
    to = fin,
    by = "month"
  )

  resultado <- merge(
    data.frame(periodo = calendario),
    datos,
    by = "periodo",
    all.x = TRUE,
    sort = TRUE
  )

  resultado
}


# 6. PREPARAR SERIES PARA LOS MODELOS
# ------------------------------------------------------------


preparar_serie <- function(valores, nombre) {

  # Convertir los valores a números
  valores <- as.numeric(valores)

  # Comprobar que existan datos observados
  if (all(is.na(valores))) {
    stop(
      paste("No hay datos válidos para:", nombre)
    )
  }

  # Rechazar valores infinitos, pero permitir NA
  if (any(is.infinite(valores), na.rm = TRUE)) {
    stop(
      paste("Hay valores infinitos en:", nombre)
    )
  }

  # Comprobar cantidad de meses observados
  observados <- sum(!is.na(valores))

  if (observados < 12) {
    stop(
      paste(
        "Se necesitan al menos 12 meses observados para:",
        nombre
      )
    )
  }

  # Interpolar los meses faltantes para ajustar el modelo
  serie_original <- ts(
    valores,
    frequency = 12
  )

  serie_modelo <- forecast::na.interp(
    serie_original
  )

  # Verificar que la interpolación haya funcionado
  if (any(!is.finite(as.numeric(serie_modelo)))) {
    stop(
      paste(
        "No fue posible completar la serie para:",
        nombre
      )
    )
  }

  list(
    serie = serie_modelo,
    meses_imputados = sum(is.na(valores)),
    meses_observados = observados
  )
}


# 7. ESTADISTICAS DESCRIPTIVAS
# ------------------------------------------------------------

estadisticas <- function(valores) {

  valores <- valores[is.finite(valores)]

  if (length(valores) == 0) {
    return(list(
      cantidad = 0,
      promedio = NULL,
      mediana = NULL,
      minimo = NULL,
      maximo = NULL,
      desviacion = NULL
    ))
  }

  list(
    cantidad = length(valores),
    promedio = round(mean(valores), 2),
    mediana = round(median(valores), 2),
    minimo = round(min(valores), 2),
    maximo = round(max(valores), 2),
    desviacion = if (length(valores) > 1) {
      round(sd(valores), 2)
    } else {
      NULL
    }
  )
}


# 8. AJUSTAR Y EVALUAR MODELO
# ------------------------------------------------------------

ajustar_modelo <- function(serie, nombre) {

  cat("\nAJUSTANDO MODELO:", nombre, "\n")
  cat("--------------------------------------\n")

  cantidad <- length(serie)

  # Se reserva una parte final para evaluar el pronóstico.
  # Con menos de 18 meses no se realiza evaluación separada.
  if (cantidad >= 18) {

    prueba <- min(
      6,
      max(3, floor(cantidad * 0.20))
    )

    entrenamiento <- head(
      serie,
      cantidad - prueba
    )

    validacion <- tail(
      serie,
      prueba
    )

    modelo_prueba <- forecast::auto.arima(
      entrenamiento,
      seasonal = length(entrenamiento) >= 24,
      stepwise = TRUE,
      approximation = FALSE
    )

    pronostico_prueba <- forecast::forecast(
      modelo_prueba,
      h = prueba
    )

    errores <- forecast::accuracy(
      pronostico_prueba,
      validacion
    )

    fila <- if (is.matrix(errores)) {
      errores[nrow(errores), ]
    } else {
      errores
    }

    rmse <- unname(fila["RMSE"])
    mae <- unname(fila["MAE"])
    mape <- unname(fila["MAPE"])

    if (!is.finite(rmse)) rmse <- NA_real_
    if (!is.finite(mae)) mae <- NA_real_
    if (!is.finite(mape)) mape <- NA_real_

  } else {

    rmse <- NA_real_
    mae <- NA_real_
    mape <- NA_real_
  }

  # Ajuste definitivo con todos los datos disponibles
  modelo <- forecast::auto.arima(
    serie,
    seasonal = cantidad >= 24,
    stepwise = TRUE,
    approximation = FALSE
  )

  pronostico <- forecast::forecast(
    modelo,
    h = HORIZONTE,
    level = c(80, 95)
  )

  cat("Modelo seleccionado:", as.character(modelo), "\n")

  list(
    modelo = modelo,
    pronostico = pronostico,
    nombre = nombre,
    evaluacion = list(
      RMSE = if (is.finite(rmse)) round(rmse, 2) else NULL,
      MAE = if (is.finite(mae)) round(mae, 2) else NULL,
      MAPE = if (is.finite(mape)) round(mape, 2) else NULL
    )
  )
}


# 9. CONSTRUIR RESULTADOS DE PREDICCION
# ------------------------------------------------------------

construir_predicciones <- function(
  resultado,
  fechas_futuras
) {

  p <- resultado$pronostico

  data.frame(
    periodo = format(fechas_futuras, "%Y-%m"),
    valor_estimado = round(as.numeric(p$mean), 2),
    limite_inferior_80 = round(as.numeric(p$lower[, "80%"]), 2),
    limite_superior_80 = round(as.numeric(p$upper[, "80%"]), 2),
    limite_inferior_95 = round(as.numeric(p$lower[, "95%"]), 2),
    limite_superior_95 = round(as.numeric(p$upper[, "95%"]), 2)
  )
}


# 10. GENERAR GRAFICAS
# ------------------------------------------------------------


generar_grafica <- function(
  fechas,
  valores,
  resultado,
  nombre_archivo,
  titulo,
  eje_y
) {

  archivo <- file.path(
    CARPETA_GRAFICAS,
    nombre_archivo
  )

  p <- resultado$pronostico

  fechas_futuras <- seq(
    from = max(fechas),
    by = "month",
    length.out = HORIZONTE + 1
  )[-1]

  prediccion <- pmax(
    0,
    as.numeric(p$mean)
  )

  inferior95 <- pmax(
    0,
    as.numeric(p$lower[, "95%"])
  )

  superior95 <- pmax(
    0,
    as.numeric(p$upper[, "95%"])
  )

  limite_y <- range(
    c(
      valores,
      inferior95,
      superior95
    ),
    finite = TRUE
  )

  png(
    filename = archivo,
    width = 1400,
    height = 750,
    res = 120
  )

  on.exit(dev.off(), add = TRUE)

  plot(
    fechas,
    valores,
    type = "n",
    xlim = range(c(fechas, fechas_futuras)),
    ylim = c(
      min(0, limite_y[1]),
      limite_y[2] * 1.10
    ),
    main = titulo,
    xlab = "Periodo",
    ylab = eje_y
  )

  # Intervalo de confianza del 95 %
  polygon(
    c(
      fechas_futuras,
      rev(fechas_futuras)
    ),
    c(
      inferior95,
      rev(superior95)
    ),
    col = adjustcolor(
      "skyblue",
      alpha.f = 0.25
    ),
    border = NA
  )

  # Datos históricos: se mantienen los meses faltantes
  # como interrupciones de la línea
  lines(
    fechas,
    valores,
    col = "darkgreen",
    lwd = 2
  )

  points(
    fechas,
    valores,
    col = "darkgreen",
    pch = 16,
    cex = 0.6
  )

  # Predicción
  lines(
    fechas_futuras,
    prediccion,
    col = "blue",
    lwd = 2,
    lty = 2
  )

  points(
    fechas_futuras,
    prediccion,
    col = "blue",
    pch = 17
  )

  # Separación entre histórico y pronóstico
  abline(
    v = max(fechas),
    col = "gray40",
    lty = 3
  )

  legend(
    "topleft",
    legend = c(
      "Datos historicos",
      "Prediccion",
      "Intervalo de confianza 95%"
    ),
    col = c(
      "darkgreen",
      "blue",
      "skyblue"
    ),
    lty = c(1, 2, 1),
    lwd = c(2, 2, 8),
    bty = "n"
  )
}

# 11. GENERAR JSON DE SERIES HISTORICAS
# ------------------------------------------------------------

guardar_series_json <- function(
  datos,
  alertas,
  superficie,
  pred_alertas,
  pred_superficie
) {

  historico <- list(
    periodos = format(datos$periodo, "%Y-%m"),
    cantidad_alertas = as.list(
      ifelse(
        is.na(datos$cantidad_alertas),
        NA,
        datos$cantidad_alertas
      )
    ),
    superficie_alertas_ha = as.list(
      ifelse(
        is.na(datos$superficie_alertas_ha),
        NA,
        datos$superficie_alertas_ha
      )
    )
  )

  resultado <- list(
    modulo = "series_tiempo",
    unidad_temporal = "mensual",
    pais = "Bolivia",
    historico = historico,
    estadisticas = list(
      alertas = estadisticas(datos$cantidad_alertas),
      superficie_ha = estadisticas(datos$superficie_alertas_ha)
    ),
    modelos = list(
      alertas = list(
        nombre = as.character(alertas$modelo),
        evaluacion = alertas$evaluacion
      ),
      superficie_ha = list(
        nombre = as.character(superficie$modelo),
        evaluacion = superficie$evaluacion
      )
    ),
    predicciones = list(
      horizonte_meses = HORIZONTE,
      alertas = pred_alertas,
      superficie_ha = pred_superficie
    )
  )

  jsonlite::write_json(
    resultado,
    ARCHIVO_SERIES_JSON,
    auto_unbox = TRUE,
    pretty = TRUE,
    na = "null",
    digits = 10
  )
}


# 12. GUARDAR JSON DE PREDICCIONES
# ------------------------------------------------------------

guardar_predicciones_json <- function(
  pred_alertas,
  pred_superficie,
  alertas,
  superficie
) {

  resultado <- list(
    modulo = "predicciones",
    metodo = "ARIMA automatico",
    horizonte_meses = HORIZONTE,
    fecha_generacion = format(
      Sys.time(),
      "%Y-%m-%d %H:%M:%S"
    ),
    alertas = pred_alertas,
    superficie_ha = pred_superficie,
    evaluacion = list(
      alertas = alertas$evaluacion,
      superficie_ha = superficie$evaluacion
    ),
    advertencia = paste(
      "Las predicciones son estimaciones estadísticas",
      "y no representan valores observados."
    )
  )

  jsonlite::write_json(
    resultado,
    ARCHIVO_PREDICCIONES,
    auto_unbox = TRUE,
    pretty = TRUE,
    na = "null",
    digits = 10
  )
}


# 13. REPORTE GENERAL
# ------------------------------------------------------------


guardar_reporte <- function(
  datos,
  serie_alertas,
  serie_superficie,
  resultado_alertas,
  resultado_superficie
) {

  meses_calendario <- nrow(datos)

  meses_observados_alertas <- sum(
    !is.na(datos$cantidad_alertas)
  )

  meses_observados_superficie <- sum(
    !is.na(datos$superficie_alertas_ha)
  )

  reporte <- list(
    modulo = "Analisis de series de tiempo",

    fecha_generacion = format(
      Sys.time(),
      "%Y-%m-%d %H:%M:%S"
    ),

    periodo_inicial = format(
      min(datos$periodo),
      "%Y-%m"
    ),

    periodo_final = format(
      max(datos$periodo),
      "%Y-%m"
    ),

    meses_calendario = meses_calendario,

    meses_observados_alertas =
      meses_observados_alertas,

    meses_observados_superficie =
      meses_observados_superficie,

    meses_imputados_alertas =
      serie_alertas$meses_imputados,

    meses_imputados_superficie =
      serie_superficie$meses_imputados,

    modelo_alertas = as.character(
      resultado_alertas$modelo
    ),

    modelo_superficie = as.character(
      resultado_superficie$modelo
    ),

    evaluacion_alertas =
      resultado_alertas$evaluacion,

    evaluacion_superficie =
      resultado_superficie$evaluacion,

    horizonte_prediccion_meses = HORIZONTE,

    fecha_ultimo_dato = format(
      max(datos$periodo),
      "%Y-%m"
    ),

    pronostico_desde = format(
      seq(
        from = max(datos$periodo),
        by = "month",
        length.out = HORIZONTE + 1
      )[2],
      "%Y-%m"
    ),

    pronostico_hasta = format(
      seq(
        from = max(datos$periodo),
        by = "month",
        length.out = HORIZONTE + 1
      )[HORIZONTE + 1],
      "%Y-%m"
    ),

    observacion = paste(
      "Los meses faltantes se interpolaron unicamente",
      "para ajustar los modelos.",
      "Los datos historicos originales se conservaron",
      "como valores nulos."
    )
  )

  jsonlite::write_json(
    reporte,
    ARCHIVO_REPORTE,
    auto_unbox = TRUE,
    pretty = TRUE,
    na = "null"
  )
}


# 14. EJECUCION PRINCIPAL
# ------------------------------------------------------------

main <- function() {

  cat("\n")
  cat("====================================================\n")
  cat(" ECOBOL - ANALISIS DE SERIES DE TIEMPO\n")
  cat("====================================================\n")

  crear_carpetas()

  datos <- cargar_datos()

  datos <- completar_calendario(datos)

  # Preparar indicadores nacionales
  serie_alertas <- preparar_serie(
    datos$cantidad_alertas,
    "Cantidad de alertas"
  )

  serie_superficie <- preparar_serie(
    datos$superficie_alertas_ha,
    "Superficie afectada"
  )

  # Ajustar modelos
  resultado_alertas <- ajustar_modelo(
    serie_alertas$serie,
    "Cantidad de alertas"
  )

  resultado_superficie <- ajustar_modelo(
    serie_superficie$serie,
    "Superficie afectada"
  )

  # Fechas futuras
  ultimo_periodo <- max(datos$periodo)

  fechas_futuras <- seq(
    from = ultimo_periodo,
    by = "month",
    length.out = HORIZONTE + 1
  )[-1]

  # Resultados
  pred_alertas <- construir_predicciones(
    resultado_alertas,
    fechas_futuras
  )

  pred_superficie <- construir_predicciones(
    resultado_superficie,
    fechas_futuras
  )

  # Evitar predicciones negativas
  columnas_numericas <- setdiff(
    names(pred_alertas),
    "periodo"
  )

  for (columna in columnas_numericas) {
    pred_alertas[[columna]] <- pmax(
      0,
      pred_alertas[[columna]]
    )
  }

  columnas_numericas <- setdiff(
    names(pred_superficie),
    "periodo"
  )

  for (columna in columnas_numericas) {
    pred_superficie[[columna]] <- pmax(
      0,
      pred_superficie[[columna]]
    )
  }

  # Guardar resultados
  guardar_series_json(
    datos,
    resultado_alertas,
    resultado_superficie,
    pred_alertas,
    pred_superficie
  )

  guardar_predicciones_json(
    pred_alertas,
    pred_superficie,
    resultado_alertas,
    resultado_superficie
  )

  guardar_reporte(
    datos,
    serie_alertas,
    serie_superficie,
    resultado_alertas,
    resultado_superficie
  )

  # Gráficas históricas y predicciones
  generar_grafica(
    datos$periodo,
    datos$cantidad_alertas,
    resultado_alertas,
    "serie_alertas_prediccion.png",
    "Alertas forestales: histórico y predicción",
    "Cantidad de alertas"
  )

  generar_grafica(
    datos$periodo,
    datos$superficie_alertas_ha,
    resultado_superficie,
    "serie_superficie_prediccion.png",
    "Superficie afectada: histórico y predicción",
    "Superficie (hectáreas)"
  )

  cat("\n")
  cat("====================================================\n")
  cat(" ANALISIS FINALIZADO CORRECTAMENTE\n")
  cat("====================================================\n")

  cat("\nArchivos generados:\n")
  cat("- series.json\n")
  cat("- predicciones.json\n")
  cat("- reporte_analisis_series.json\n")
  cat("- serie_alertas_prediccion.png\n")
  cat("- serie_superficie_prediccion.png\n")
}


# Ejecutar
main()
