# =============================================================================
# Escala diagramática de TRES CLASES de tejido (sano, clorosis, necrosis)
# para el mildeo velloso del pepino — construcción en R con pliman
# =============================================================================
# Es la versión en R del flujo de Python (paquete `mildeo`). Usa las MISMAS
# paletas PNG, guardadas por el cuaderno de Python en 01_paletas/:
#   sano.png, clorosis.png, necrosis.png, fondo.png,
#   sintoma.png (= clorosis + necrosis) y sano_y_clorosis.png
#
# Método de dos corridas de pliman::measure_disease():
#   corrida 1: sano  vs. síntoma (clorosis + necrosis)  -> severidad TOTAL
#   corrida 2: sano + clorosis vs. necrosis             -> severidad NECRÓTICA
#   severidad CLORÓTICA = total - necrótica
#
# Uso:
#   source("R/escala_tres_clases_pliman.R")
#   sev <- medir_tres_clases_pliman("fotos", "resultados/01_paletas", patron = ".",
#                                   salida = "resultados/05_pliman")
#   n9  <- niveles_n(min(sev$sev_total), max(sev$sev_total), 9)
#   s9  <- seleccionar_por_niveles(sev, n9);  s5 <- subescala(s9)
#   dibujar_escala_r(s9, "fotos", "resultados/05_pliman/escala_9_clases_R.png")
#   comparar_con_python(sev, "resultados/02_severidad/severidad.csv")
#
# Referencia: Olivoto, T., Andrade, S.M.P. & Del Ponte, E.M. (2022). Tropical
# Plant Pathology 47, 95-104.
# =============================================================================

# ----------------------------------------------------------------------------
# 0. Comprobaciones previas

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

# ----------------------------------------------------------------------------
# 1. Medición en tres clases
# ----------------------------------------------------------------------------
medir_tres_clases_pliman <- function(carpeta_fotos, carpeta_paletas, patron = ".",
                                     salida = "resultados/05_pliman", filtro = 5) {
  .preparar_pliman(carpeta_fotos, patron)
  dir.create(salida, recursive = TRUE, showWarnings = FALSE)
  pal <- function(nombre) pliman::image_import(file.path(carpeta_paletas, paste0(nombre, ".png")))
  fondo <- pal("fondo")

  correr <- function(sano, sintoma, subcarpeta) {
    pliman::measure_disease(
      pattern = patron, dir_original = carpeta_fotos,
      img_healthy = sano, img_symptoms = sintoma, img_background = fondo,
      filter = c(filtro, filtro), save_image = TRUE,   # pliman espera dos valores: hoja y lesiones
      dir_processed = file.path(salida, subcarpeta),
      plot = FALSE, verbose = FALSE
    )
  }
  dir.create(file.path(salida, "total"), showWarnings = FALSE)
  dir.create(file.path(salida, "necrosis"), showWarnings = FALSE)
  total <- correr(pal("sano"), pal("sintoma"), "total")
  necro <- correr(pal("sano_y_clorosis"), pal("necrosis"), "necrosis")

  t1 <- total$severity[, c("img", "symptomatic")]
  t2 <- necro$severity[, c("img", "symptomatic")]
  names(t1)[2] <- "sev_total"
  names(t2)[2] <- "sev_necrosis"
  sev <- merge(t1, t2, by = "img")
  sev$sev_clorosis <- pmax(sev$sev_total - sev$sev_necrosis, 0)
  sev$prop_necrosis <- ifelse(sev$sev_total > 0, sev$sev_necrosis / sev$sev_total, NA)
  sev$imagen <- sub("\\.[^.]*$", "", sev$img)
  sev <- sev[, c("imagen", "sev_total", "sev_clorosis", "sev_necrosis", "prop_necrosis")]
  write.csv(sev, file.path(salida, "severidad_tres_clases_pliman.csv"), row.names = FALSE)
  sev
}

# ----------------------------------------------------------------------------
# 2. Niveles y selección de hojas (mismas reglas que mildeo/escala.py)
# ----------------------------------------------------------------------------
.redondear <- function(x) ifelse(x < 1, round(x, 1), round(x))

# Exactamente n niveles: ~40 % en progresión geométrica bajo 10 %, el resto lineal hasta el máximo
niveles_n <- function(sev_min, sev_max, n, frac_bajos = 0.4, umbral_bajo = 10) {
  sev_min <- max(sev_min, 0.1)
  if (sev_max <= umbral_bajo * 1.5) {
    return(unique(.redondear(exp(seq(log(sev_min), log(sev_max), length.out = n)))))
  }
  n_bajos <- max(1, round(n * frac_bajos))
  n_alt <- n - n_bajos
  bajos <- if (sev_min < umbral_bajo) head(exp(seq(log(sev_min), log(umbral_bajo), length.out = n_bajos + 1)), -1) else numeric(0)
  altos <- if (n_alt > 1) seq(umbral_bajo, sev_max, length.out = n_alt) else sev_max
  unique(sort(.redondear(c(bajos, altos))))
}

# Para cada nivel, la hoja medida más cercana (sin repetir)
seleccionar_por_niveles <- function(tabla, niveles, col = "sev_total",
                                    tolerancia_rel = 0.25, tolerancia_abs = 1) {
  usadas <- integer(0)
  filas <- lapply(niveles, function(nv) {
    dif <- abs(tabla[[col]] - nv)
    dif[usadas] <- Inf
    i <- which.min(dif)
    usadas <<- c(usadas, i)
    fila <- tabla[i, , drop = FALSE]
    fila$nivel_objetivo <- nv
    fila$diferencia <- round(tabla[[col]][i] - nv, 3)
    fila$aceptable <- abs(fila$diferencia) <= max(tolerancia_abs, tolerancia_rel * nv)
    fila
  })
  out <- do.call(rbind, filas)
  rownames(out) <- NULL
  out
}

# Escala anidada: diagramas 1, 3, 5, 7 y 9 de la escala de 9
subescala <- function(seleccion, posiciones = c(1, 3, 5, 7, 9), col = "sev_total") {
  s <- seleccion[order(seleccion[[col]]), ]
  s[posiciones, , drop = FALSE]
}

limites_de_clase <- function(niveles) {
  v <- sort(niveles)
  c(0, (head(v, -1) + tail(v, -1)) / 2, 100)
}

clase_de_severidad <- function(sev, niveles) {
  lim <- limites_de_clase(niveles)
  pmin(pmax(findInterval(pmin(pmax(sev, 0), 100), lim), 1), length(niveles))
}

severidad_de_clase <- function(clase, niveles, metodo = c("diagrama", "punto_medio")) {
  metodo <- match.arg(metodo)
  v <- sort(niveles)
  if (metodo == "diagrama") return(v[clase])
  lim <- limites_de_clase(v)
  if (length(v) > 1) lim[length(lim)] <- min(100, v[length(v)] + (v[length(v)] - v[length(v) - 1]) / 2)
  (lim[clase] + lim[clase + 1]) / 2
}

# ----------------------------------------------------------------------------
# 3. Dibujo de la escala con pliman
# ----------------------------------------------------------------------------
# Usa las fotos originales; con carpeta_procesadas se usan las imágenes
# procesadas por pliman (síntomas coloreados).
dibujar_escala_r <- function(seleccion, carpeta_fotos, archivo_png, col = "sev_total",
                             ncol = 5, extension = ".jpg", carpeta_procesadas = NULL) {
  s <- seleccion[order(seleccion[[col]]), ]
  carpeta <- if (is.null(carpeta_procesadas)) carpeta_fotos else carpeta_procesadas
  imgs <- lapply(s$imagen, function(n) {
    cand <- list.files(carpeta, pattern = paste0("^(proc_)?", n, "\\."), full.names = TRUE)
    if (!length(cand)) cand <- file.path(carpeta_fotos, paste0(n, extension))
    pliman::image_import(cand[1])
  })
  etiquetas <- sprintf("Clase %d: %.1f %%  (C %.1f / N %.1f)", seq_len(nrow(s)), s[[col]],
                       s$sev_clorosis, s$sev_necrosis)
  png(archivo_png, width = 600 * ncol, height = 650 * ceiling(nrow(s) / ncol), res = 150)
  pliman::image_combine(imgs, labels = etiquetas, ncol = ncol, col = "black")
  dev.off()
  invisible(archivo_png)
}

# ----------------------------------------------------------------------------
# 4. Concordancia Python vs. R (H1)
# ----------------------------------------------------------------------------
lin_ccc <- function(x, y) {
  ok <- is.finite(x) & is.finite(y); x <- x[ok]; y <- y[ok]
  mx <- mean(x); my <- mean(y)
  sx2 <- mean((x - mx)^2); sy2 <- mean((y - my)^2); sxy <- mean((x - mx) * (y - my))
  r <- sxy / sqrt(sx2 * sy2)
  rc <- 2 * sxy / (sx2 + sy2 + (mx - my)^2)
  c(n = length(x), rho_c = rc, r = r, Cb = rc / r, EAM = mean(abs(y - x)))
}

comparar_con_python <- function(sev_r, csv_python) {
  py <- read.csv(csv_python)
  d <- merge(sev_r, py, by = "imagen")
  rbind(
    total    = lin_ccc(d$severidad,    d$sev_total),
    clorosis = lin_ccc(d$sev_clorosis.y, d$sev_clorosis.x),
    necrosis = lin_ccc(d$sev_necrosis.y, d$sev_necrosis.x)
  )
}
