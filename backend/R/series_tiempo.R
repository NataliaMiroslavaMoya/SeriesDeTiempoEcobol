suppressPackageStartupMessages({
  library(forecast)
  library(ggplot2)
  library(dplyr)
  library(tidyr)
  library(readr)
  library(lubridate)
  library(jsonlite)
})

args <- commandArgs(trailingOnly = TRUE)
area_solicitada <- if (length(args) >= 1) args[1] else "Madidi"

script_path <- sub("--file=", "", grep("--file=", commandArgs(), value=TRUE)[1])
# El script está en backend/analitica/R; subimos un nivel hasta backend/analitica.
analitica_dir <- normalizePath(file.path(dirname(script_path), ".."), mustWork=FALSE)
data_file <- file.path(analitica_dir, "data", "alertas_mensuales.csv")
out_dir <- file.path(analitica_dir, "output")
dir.create(out_dir, recursive=TRUE, showWarnings=FALSE)

if (!file.exists(data_file)) stop("No existe data/alertas_mensuales.csv")

datos <- read_csv(data_file, show_col_types=FALSE)
requeridas <- c("fecha", "area", "alertas")
if (!all(requeridas %in% names(datos))) stop("El CSV debe contener: fecha, area, alertas")

datos <- datos %>%
  mutate(fecha=as.Date(fecha), area=as.character(area), alertas=as.numeric(alertas)) %>%
  filter(area == area_solicitada) %>%
  arrange(fecha)

if (nrow(datos) < 24) stop("Se necesitan al menos 24 meses para un análisis mensual inicial.")
if (any(is.na(datos$fecha)) || any(is.na(datos$alertas))) stop("Hay fechas o valores vacíos.")
if (any(datos$alertas < 0)) stop("El número de alertas no puede ser negativo.")
if (anyDuplicated(datos$fecha)) stop("Hay meses duplicados para esta área.")

# Verifica continuidad mensual; no inventa ceros para meses ausentes.
fechas_esperadas <- seq(min(datos$fecha), max(datos$fecha), by="month")
if (length(fechas_esperadas) != nrow(datos) ||
    !all(format(fechas_esperadas, "%Y-%m") == format(datos$fecha, "%Y-%m"))) {
  stop("La serie tiene meses ausentes. Verifica la fuente antes de modelar; no se rellenan automáticamente.")
}

inicio <- c(as.integer(format(min(datos$fecha), "%Y")),
            as.integer(format(min(datos$fecha), "%m")))
serie <- ts(datos$alertas, start=inicio, frequency=12)

# Gráfico histórico
p1 <- autoplot(serie) +
  labs(title=paste("Alertas forestales mensuales -", area_solicitada),
       x="Año", y="Cantidad de alertas") +
  theme_minimal()
ggsave(file.path(out_dir, paste0("historico_", area_solicitada, ".png")),
       p1, width=9, height=5, dpi=130)

# Descomposición STL, requiere al menos dos ciclos anuales.
if (length(serie) >= 24) {
  descomp <- stl(serie, s.window="periodic", robust=TRUE)
  png(file.path(out_dir, paste0("stl_", area_solicitada, ".png")),
      width=1200, height=800, res=130)
  plot(descomp, main=paste("Descomposición STL -", area_solicitada))
  dev.off()
}

# Validación temporal: reserva los últimos 12 meses.
h <- 12
train <- window(serie, end=time(serie)[length(serie)-h])
test <- tail(serie, h)

fit_arima <- auto.arima(train, seasonal=TRUE, stepwise=FALSE, approximation=FALSE)
pred_arima <- forecast(fit_arima, h=h)

metricas <- data.frame(
  modelo="ARIMA",
  MAE=mean(abs(as.numeric(test)-as.numeric(pred_arima$mean))),
  RMSE=sqrt(mean((as.numeric(test)-as.numeric(pred_arima$mean))^2))
)

# Holt-Winters solo si el ajuste puede realizarse.
fit_hw <- tryCatch(HoltWinters(train), error=function(e) NULL)
if (!is.null(fit_hw)) {
  pred_hw <- forecast(fit_hw, h=h)
  metricas <- bind_rows(metricas, data.frame(
    modelo="Holt-Winters",
    MAE=mean(abs(as.numeric(test)-as.numeric(pred_hw$mean))),
    RMSE=sqrt(mean((as.numeric(test)-as.numeric(pred_hw$mean))^2))
  ))
}

# Línea base ingenua estacional: compara con el mismo mes del año anterior.
pred_naive <- snaive(train, h=h)
metricas <- bind_rows(metricas, data.frame(
  modelo="Naive estacional",
  MAE=mean(abs(as.numeric(test)-as.numeric(pred_naive$mean))),
  RMSE=sqrt(mean((as.numeric(test)-as.numeric(pred_naive$mean))^2))
))
metricas <- arrange(metricas, RMSE)
write_csv(metricas, file.path(out_dir, paste0("metricas_", area_solicitada, ".csv")))

# Reajusta el mejor tipo de modelo con toda la serie y pronostica 12 meses.
mejor <- metricas$modelo[1]
if (mejor == "ARIMA") {
  modelo_final <- auto.arima(serie, seasonal=TRUE)
  pronostico <- forecast(modelo_final, h=12)
} else if (mejor == "Holt-Winters") {
  modelo_final <- HoltWinters(serie)
  pronostico <- forecast(modelo_final, h=12)
} else {
  pronostico <- snaive(serie, h=12)
}

fechas_futuras <- seq(max(datos$fecha) %m+% months(1), by="month", length.out=12)
pred_df <- data.frame(
  fecha=fechas_futuras,
  area=area_solicitada,
  modelo=mejor,
  prediccion=as.numeric(pronostico$mean),
  limite_inferior=as.numeric(pronostico$lower[,2]),
  limite_superior=as.numeric(pronostico$upper[,2])
)
write_csv(pred_df, file.path(out_dir, paste0("pronostico_", area_solicitada, ".csv")))

p2 <- autoplot(pronostico) +
  labs(title=paste("Pronóstico de alertas -", area_solicitada),
       x="Año", y="Alertas estimadas") +
  theme_minimal()
ggsave(file.path(out_dir, paste0("pronostico_", area_solicitada, ".png")),
       p2, width=9, height=5, dpi=130)

cat(toJSON(list(
  area=area_solicitada,
  observaciones=nrow(datos),
  mejor_modelo=mejor,
  metricas=metricas,
  pronostico=pred_df
), dataframe="rows", auto_unbox=TRUE, pretty=TRUE))
