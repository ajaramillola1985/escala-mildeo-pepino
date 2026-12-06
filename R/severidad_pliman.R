# =============================================================================
# Severidad del mildeo del pepino con pliman (R) — script de comprobación
# =============================================================================
# Reproduce en R el análisis del paquete Python `mildeo` usando las MISMAS
# paletas (las paletas PNG guardadas por Python se leen con image_import()).
#
# Uso:
#   install.packages("pliman")
#   source("R/severidad_pliman.R")
#   res <- medir_con_pliman("datos/ejemplo/fotos", "datos/ejemplo/paletas")
#   sad(res, n = 8, ncol = 4)
#
# Referencia: Olivoto, T., Andrade, S.M.P. & Del Ponte, E.M. (2022). Measuring
# plant disease severity in R: introducing and evaluating the pliman package.
# Tropical Plant Pathology 47, 95-104.
# =============================================================================

library(pliman)

medir_con_pliman <- function(carpeta_fotos,
                             carpeta_paletas,
                             patron = "hoja",
                             carpeta_salida = "resultados/pliman",
                             filtro = 5) {
  dir.create(carpeta_salida, recursive = TRUE, showWarnings = FALSE)
  sano    <- image_import(file.path(carpeta_paletas, "sano.png"))
  sintoma <- image_import(file.path(carpeta_paletas, "sintoma.png"))
  fondo   <- image_import(file.path(carpeta_paletas, "fondo.png"))

  res <- measure_disease(
    pattern       = patron,
    dir_original  = carpeta_fotos,
    img_healthy   = sano,
    img_symptoms  = sintoma,
    img_background = fondo,
    filter        = filtro,
    save_image    = TRUE,
    dir_processed = carpeta_salida,
    show_contour  = FALSE,
    col_lesions   = "magenta",
    plot          = FALSE,
    verbose       = FALSE
  )
  write.csv(res$severity, file.path(carpeta_salida, "severidad_pliman.csv"), row.names = FALSE)
  res
}

# Ejemplo (descomente):
# res <- medir_con_pliman("datos/ejemplo/fotos", "datos/ejemplo/paletas")
# head(res$severity)          # columnas: img, healthy, symptomatic (%)
# sad(res, n = 8, ncol = 4)   # escala diagramática al estilo pliman
