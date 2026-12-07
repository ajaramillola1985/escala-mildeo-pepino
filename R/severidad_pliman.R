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

# Comprobaciones previas comunes (rutas absolutas, extensiones, EBImage)
.preparar_pliman <- function(carpeta_fotos, patron) {
  if (!requireNamespace("pliman", quietly = TRUE)) stop("Instale pliman: install.packages('pliman')")
  if (!requireNamespace("EBImage", quietly = TRUE)) {
    stop("pliman necesita EBImage (Bioconductor) para el filtro de mediana:\n",
         "  install.packages('BiocManager'); BiocManager::install('EBImage')")
  }
  if (!dir.exists(carpeta_fotos)) stop("No existe la carpeta de fotos: ", carpeta_fotos)
  archivos <- list.files(carpeta_fotos, pattern = patron)
  ext <- tools::file_ext(archivos)
  validas <- c("png", "jpeg", "jpg", "tiff", "PNG", "JPEG", "JPG", "TIFF")
  if (!length(archivos)) stop("Ninguna foto de ", carpeta_fotos, " coincide con el patrón '", patron, "'")
  if (any(!ext %in% validas)) {
    stop("pliman sólo acepta .jpg, .jpeg, .png y .tiff. Archivos que sobran en la carpeta de fotos: ",
         paste(head(archivos[!ext %in% validas], 5), collapse = ", "),
         ". Use un patrón que los excluya (p. ej. 'DSC') o retírelos.")
  }
  message(length(archivos), " fotos para pliman en ", carpeta_fotos)
  invisible(archivos)
}

medir_con_pliman <- function(carpeta_fotos,
                             carpeta_paletas,
                             patron = ".",
                             carpeta_salida = "resultados/pliman",
                             filtro = 5,
                             redimensionar = FALSE) {
  .preparar_pliman(carpeta_fotos, patron)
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
    filter        = c(filtro, filtro),   # pliman espera dos valores: hoja y lesiones
    resize        = redimensionar,       # % del tamaño original (p. ej. 27); evita "protect(): protection stack overflow"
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
# res <- medir_con_pliman("datos/ejemplo/fotos", "datos/ejemplo/paletas")   # patron "." = todas las fotos
# head(res$severity)          # columnas: img, healthy, symptomatic (%)
# sad(res, n = 8, ncol = 4)   # escala diagramática al estilo pliman
