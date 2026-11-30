suppressPackageStartupMessages({
  library(dplyr)
  library(readr)
  library(tidytext)
  library(stringr)
  library(tidyr)
  library(jsonlite)
})

script_path <- sub("--file=", "", grep("--file=", commandArgs(), value=TRUE)[1])
analitica_dir <- normalizePath(file.path(dirname(script_path), ".."), mustWork=FALSE)
data_dir <- file.path(analitica_dir, "data", "originales")
out_dir <- file.path(analitica_dir, "output")
dir.create(out_dir, recursive = TRUE, showWarnings = FALSE)

comentarios_file <- file.path(data_dir, "comentarios.csv")
lexico_file <- file.path(data_dir, "lexicon_es.csv")
comentarios <- read_csv(comentarios_file, show_col_types=FALSE)
lexico <- read_csv(lexico_file, show_col_types=FALSE)

if (!all(c("fecha","modulo","comentario") %in% names(comentarios)))
  stop("comentarios.csv debe tener fecha, modulo y comentario.")
if (!all(c("palabra","sentimiento") %in% names(lexico)))
  stop("lexicon_es.csv debe tener palabra y sentimiento.")

tokens <- comentarios %>%
  mutate(id=row_number(), fecha=as.Date(fecha),
         comentario=str_to_lower(as.character(comentario))) %>%
  unnest_tokens(palabra, comentario) %>%
  inner_join(lexico, by="palabra")

conteo <- tokens %>%
  count(id, sentimiento) %>%
  pivot_wider(names_from=sentimiento, values_from=n, values_fill=0)

resultado <- comentarios %>%
  mutate(id=row_number(), fecha=as.Date(fecha)) %>%
  left_join(conteo, by="id")

if (!"positivo" %in% names(resultado)) resultado$positivo <- 0L
if (!"negativo" %in% names(resultado)) resultado$negativo <- 0L

resultado <- resultado %>%
  mutate(positivo=replace_na(positivo, 0),
         negativo=replace_na(negativo, 0),
         puntaje=positivo-negativo,
         clasificacion=case_when(
           puntaje > 0 ~ "positivo",
           puntaje < 0 ~ "negativo",
           TRUE ~ "neutral"
         ))

write_csv(resultado, file.path(out_dir, "sentimientos_clasificados.csv"))

resumen <- resultado %>%
  count(modulo, clasificacion, name="cantidad")
write_csv(resumen, file.path(out_dir, "resumen_sentimientos.csv"))

mensual <- resultado %>%
  mutate(mes=format(fecha, "%Y-%m")) %>%
  count(mes, clasificacion, name="cantidad")
write_csv(mensual, file.path(out_dir, "sentimientos_mensuales.csv"))

cat(toJSON(list(
  total_comentarios=nrow(resultado),
  resumen=resumen,
  advertencia="Clasificación léxica básica; revisar negaciones, ironía y contexto."
), dataframe="rows", auto_unbox=TRUE, pretty=TRUE))
