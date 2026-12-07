# =============================================================================
# Análisis de la validación: escala de 9 clases vs. 5 clases (diseño cruzado)
# =============================================================================
# Entrada (formato largo, la produce el cuaderno de Python o se llena a mano):
#   estimaciones.csv : evaluador, secuencia, periodo, sesion, escala, hoja, estimada, clase
#   reales.csv       : hoja, real            (severidad total medida por imágenes)
#   niveles.csv      : escala, clase, nivel  (severidad de cada diagrama)
#
# Uso:
#   source("R/analisis_validacion.R")
#   res <- analizar_validacion("estimaciones.csv", "reales.csv", "niveles.csv")
#   res$equivalencia ; res$modelo
# Paquetes opcionales: lme4 (modelo mixto). Lo demás usa sólo R base.
# =============================================================================

lin_ccc <- function(x, y) {
  ok <- is.finite(x) & is.finite(y); x <- x[ok]; y <- y[ok]
  mx <- mean(x); my <- mean(y)
  sx <- sqrt(mean((x - mx)^2)); sy <- sqrt(mean((y - my)^2)); sxy <- mean((x - mx) * (y - my))
  r <- sxy / (sx * sy)
  rc <- 2 * sxy / (sx^2 + sy^2 + (mx - my)^2)
  v <- sy / sx; u <- (my - mx) / sqrt(sx * sy)
  ajuste <- lm(y ~ x)
  c(n = length(x), rho_c = rc, r = r, Cb = rc / r, v = v, u = u,
    a = unname(coef(ajuste)[1]), b = unname(coef(ajuste)[2]), EAM = mean(abs(y - x)))
}

# Prueba de equivalencia pareada (TOST): ¿|media(y - x)| < margen?
tost_pareado <- function(x, y, margen, alfa = 0.05) {
  d <- y - x; n <- length(d); m <- mean(d); ee <- sd(d) / sqrt(n); gl <- n - 1
  p_inf <- pt((m + margen) / ee, gl, lower.tail = FALSE)
  p_sup <- pt((m - margen) / ee, gl)
  tc <- qt(1 - alfa, gl)
  data.frame(n = n, diferencia_media = m, ic90_inf = m - tc * ee, ic90_sup = m + tc * ee,
             margen = margen, p_tost = max(p_inf, p_sup), equivalentes = max(p_inf, p_sup) < alfa)
}

kappa_ponderado <- function(real, asignada, k, pesos = c("cuadratico", "lineal")) {
  pesos <- match.arg(pesos)
  obs <- table(factor(real, 1:k), factor(asignada, 1:k)); obs <- obs / sum(obs)
  esp <- outer(rowSums(obs), colSums(obs))
  i <- row(obs); j <- col(obs)
  w <- if (pesos == "cuadratico") ((i - j) / (k - 1))^2 else abs(i - j) / (k - 1)
  1 - sum(w * obs) / sum(w * esp)
}

clase_de_severidad <- function(sev, niveles) {
  v <- sort(niveles); lim <- c(0, (head(v, -1) + tail(v, -1)) / 2, 100)
  pmin(pmax(findInterval(pmin(pmax(sev, 0), 100), lim), 1), length(v))
}

analizar_validacion <- function(f_estimaciones, f_reales, f_niveles,
                                margenes = c(rho_c = 0.05, r = 0.05, Cb = 0.03, EAM = 1.0)) {
  est <- read.csv(f_estimaciones); real <- read.csv(f_reales); niv <- read.csv(f_niveles)
  d <- merge(est, real, by = "hoja")

  # 1. Estadísticos por evaluador y sesión (estimación en %)
  grupos <- split(d, interaction(d$evaluador, d$sesion, drop = TRUE))
  por_ev <- do.call(rbind, lapply(grupos, function(g)
    data.frame(evaluador = g$evaluador[1], sesion = g$sesion[1], t(lin_ccc(g$real, g$estimada)))))
  rownames(por_ev) <- NULL

  # 2. Equivalencia 9 vs 5 (pareada por evaluador)
  a <- por_ev[por_ev$sesion == "9_clases", ]; b <- por_ev[por_ev$sesion == "5_clases", ]
  ab <- merge(a, b, by = "evaluador", suffixes = c("_9", "_5"))
  equiv <- do.call(rbind, lapply(names(margenes), function(e)
    cbind(estadistico = e, tost_pareado(ab[[paste0(e, "_9")]], ab[[paste0(e, "_5")]], margenes[[e]]))))

  # 3. Evaluación por clases: clase asignada vs. clase verdadera
  clases <- do.call(rbind, lapply(c("9", "5"), function(k) {
    nv <- niv$nivel[niv$escala == k]
    g <- d[d$escala == k & !is.na(d$clase), ]
    g$clase_real <- clase_de_severidad(g$real, nv)
    g$sev_clase <- sort(nv)[g$clase]
    do.call(rbind, lapply(split(g, g$evaluador), function(h) data.frame(
      evaluador = h$evaluador[1], escala = k,
      acierto_exacto = mean(h$clase == h$clase_real),
      acierto_mas_menos_1 = mean(abs(h$clase - h$clase_real) <= 1),
      kappa_cuadratico = kappa_ponderado(h$clase_real, h$clase, length(nv)),
      rho_c_clase = lin_ccc(h$real, h$sev_clase)[["rho_c"]])))
  }))
  ab_c <- merge(clases[clases$escala == "9", ], clases[clases$escala == "5", ], by = "evaluador", suffixes = c("_9", "_5"))
  equiv_clases <- tost_pareado(ab_c$rho_c_clase_9, ab_c$rho_c_clase_5, margenes[["rho_c"]])

  # 4. Modelo mixto del error absoluto (diseño cruzado)
  modelo <- NULL
  if (requireNamespace("lme4", quietly = TRUE)) {
    dm <- d[d$escala %in% c("9", "5"), ]
    dm$error_abs <- abs(dm$estimada - dm$real)
    dm$escala <- factor(dm$escala, levels = c("9", "5"))
    modelo <- lme4::lmer(error_abs ~ escala + factor(periodo) + secuencia + (1 | evaluador) + (1 | hoja), data = dm)
  }
  list(por_evaluador = por_ev, equivalencia = equiv, clases = clases,
       equivalencia_clases = equiv_clases, modelo = modelo)
}
