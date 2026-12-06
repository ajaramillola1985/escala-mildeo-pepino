"""
Validación de la escala diagramática con evaluadores.

Diseño típico (Del Ponte et al., 2017; González-Acevedo et al., 2026):
* 15-20 evaluadores, idealmente sin experiencia previa;
* ~50 imágenes de hojas con severidad real conocida (medida por análisis de
  imágenes) que cubran todo el rango;
* una sesión SIN escala y una o dos sesiones CON escala, con las imágenes en
  orden aleatorio y tiempo fijo por imagen.

Estadísticos por evaluador y sesión (Lin, 1989; Madden et al., 2007):

* ``rho_c`` — coeficiente de correlación de concordancia de Lin (exactitud
  global = precisión × sesgo):  rho_c = r · Cb
* ``r`` — correlación de Pearson (precisión).
* ``Cb`` — factor de corrección de sesgo (exactitud), Cb = 2 / (v + 1/v + u²)
* ``v`` — desplazamiento de escala = σ_est / σ_real (1 = sin sesgo de escala).
* ``u`` — desplazamiento de ubicación = (μ_est − μ_real) / sqrt(σ_est σ_real)
  (0 = sin sesgo; u > 0 sobreestimación).
* ``a``, ``b`` — intercepto y pendiente de estimada = a + b · real, con pruebas
  t de H0: a = 0 y H0: b = 1.
* ``EAM`` — error absoluto medio (puntos porcentuales).

Formato de entrada (formato largo, un renglón por estimación)::

    evaluador, sesion, hoja, estimada
    E01,       sin_escala, H01, 15
    ...

y una tabla de severidad real::

    hoja, real
    H01,  12.4
"""

from __future__ import annotations

import itertools
from typing import Optional

import numpy as np
import pandas as pd
from scipy import stats


def lin_ccc(real, estimada) -> dict:
    """Concordancia de Lin y regresión lineal entre severidad real y estimada."""
    x = np.asarray(real, dtype=float)
    y = np.asarray(estimada, dtype=float)
    ok = np.isfinite(x) & np.isfinite(y)
    x, y = x[ok], y[ok]
    n = len(x)
    mx, my = x.mean(), y.mean()
    sx, sy = x.std(ddof=0), y.std(ddof=0)
    sxy = ((x - mx) * (y - my)).mean()
    r = sxy / (sx * sy)
    rho_c = 2 * sxy / (sx**2 + sy**2 + (mx - my) ** 2)
    v = sy / sx
    u = (my - mx) / np.sqrt(sx * sy)
    cb = 2 / (v + 1 / v + u**2)
    reg = stats.linregress(x, y)
    gl = n - 2
    with np.errstate(divide="ignore", invalid="ignore"):  # ajuste perfecto: error estándar 0
        t_a = reg.intercept / reg.intercept_stderr
        t_b = (reg.slope - 1) / reg.stderr
    salida = {
        "n": n,
        "rho_c": rho_c,
        "r": r,
        "Cb": cb,
        "v": v,
        "u": u,
        "a": reg.intercept,
        "b": reg.slope,
        "p_a0": 2 * stats.t.sf(abs(t_a), gl),
        "p_b1": 2 * stats.t.sf(abs(t_b), gl),
        "R2": reg.rvalue**2,
        "EAM": np.mean(np.abs(y - x)),
    }
    return {k: (int(v) if k == "n" else float(v)) for k, v in salida.items()}


def evaluar_evaluadores(estimaciones: pd.DataFrame, reales: pd.DataFrame,
                        col_evaluador="evaluador", col_sesion="sesion", col_hoja="hoja",
                        col_estimada="estimada", col_real="real") -> pd.DataFrame:
    """Calcula ``lin_ccc`` para cada evaluador en cada sesión."""
    d = estimaciones.merge(reales[[col_hoja, col_real]], on=col_hoja, how="left")
    if d[col_real].isna().any():
        faltan = d.loc[d[col_real].isna(), col_hoja].unique()[:10]
        raise ValueError(f"Hojas sin severidad real: {list(faltan)}")
    filas = []
    for (ev, ses), g in d.groupby([col_evaluador, col_sesion], sort=True):
        fila = {col_evaluador: ev, col_sesion: ses}
        fila.update(lin_ccc(g[col_real], g[col_estimada]))
        filas.append(fila)
    return pd.DataFrame(filas)


def resumen_sesiones(tabla: pd.DataFrame, col_sesion="sesion") -> pd.DataFrame:
    """Media y desviación estándar de cada estadístico por sesión."""
    cols = ["rho_c", "r", "Cb", "v", "u", "a", "b", "R2", "EAM"]
    return tabla.groupby(col_sesion)[cols].agg(["mean", "std"]).round(3)


def comparar_sesiones(tabla: pd.DataFrame, antes: str, despues: str,
                      col_evaluador="evaluador", col_sesion="sesion",
                      estadisticos=("rho_c", "r", "Cb", "v", "u", "a", "b", "EAM")) -> pd.DataFrame:
    """Compara cada estadístico entre dos sesiones con los mismos evaluadores
    (prueba t pareada y prueba de rangos con signo de Wilcoxon)."""
    a = tabla[tabla[col_sesion] == antes].set_index(col_evaluador)
    b = tabla[tabla[col_sesion] == despues].set_index(col_evaluador)
    comunes = a.index.intersection(b.index)
    a, b = a.loc[comunes], b.loc[comunes]
    filas = []
    for est in estadisticos:
        dif = b[est] - a[est]
        t = stats.ttest_rel(b[est], a[est])
        try:
            wil = stats.wilcoxon(b[est], a[est]).pvalue
        except ValueError:
            wil = np.nan
        filas.append({
            "estadistico": est,
            f"media_{antes}": a[est].mean(),
            f"media_{despues}": b[est].mean(),
            "diferencia_media": dif.mean(),
            "p_t_pareada": t.pvalue,
            "p_wilcoxon": wil,
            "n_evaluadores": len(comunes),
        })
    return pd.DataFrame(filas)


def _tabla_ancha(estimaciones, sesion, col_evaluador, col_sesion, col_hoja, col_estimada):
    d = estimaciones[estimaciones[col_sesion] == sesion]
    return d.pivot_table(index=col_hoja, columns=col_evaluador, values=col_estimada).dropna()


def icc_2_1(estimaciones: pd.DataFrame, sesion: str, col_evaluador="evaluador",
            col_sesion="sesion", col_hoja="hoja", col_estimada="estimada") -> float:
    """Coeficiente de correlación intraclase ICC(2,1) (Shrout y Fleiss, 1979):
    modelo de dos vías aleatorio, acuerdo absoluto, un evaluador.
    Mide la confiabilidad (reproducibilidad) entre evaluadores."""
    X = _tabla_ancha(estimaciones, sesion, col_evaluador, col_sesion, col_hoja, col_estimada).to_numpy()
    n, k = X.shape
    media = X.mean()
    ms_filas = k * ((X.mean(axis=1) - media) ** 2).sum() / (n - 1)
    ms_cols = n * ((X.mean(axis=0) - media) ** 2).sum() / (k - 1)
    sse = ((X - X.mean(axis=1, keepdims=True) - X.mean(axis=0, keepdims=True) + media) ** 2).sum()
    ms_error = sse / ((n - 1) * (k - 1))
    return float((ms_filas - ms_error) / (ms_filas + (k - 1) * ms_error + k * (ms_cols - ms_error) / n))


def r2_entre_evaluadores(estimaciones: pd.DataFrame, sesion: str, col_evaluador="evaluador",
                         col_sesion="sesion", col_hoja="hoja", col_estimada="estimada") -> dict:
    """R² de todas las parejas de evaluadores (reproducibilidad clásica,
    p. ej. Michereff et al., 2009). Devuelve media, mínimo, máximo y la
    proporción de parejas con R² > 0.90."""
    W = _tabla_ancha(estimaciones, sesion, col_evaluador, col_sesion, col_hoja, col_estimada)
    r2 = [np.corrcoef(W[a], W[b])[0, 1] ** 2 for a, b in itertools.combinations(W.columns, 2)]
    r2 = np.array(r2)
    return {"media": float(r2.mean()), "min": float(r2.min()), "max": float(r2.max()),
            "prop_mayor_0.90": float((r2 > 0.90).mean()), "n_parejas": int(len(r2))}


def graficar_concordancia(estimaciones: pd.DataFrame, reales: pd.DataFrame, col_sesion="sesion",
                          col_hoja="hoja", col_estimada="estimada", col_real="real",
                          col_evaluador="evaluador", orden_sesiones: Optional[list] = None):
    """Gráfico de estimada vs. real (con la recta 1:1) y de errores, por sesión."""
    import matplotlib.pyplot as plt
    d = estimaciones.merge(reales[[col_hoja, col_real]], on=col_hoja)
    d["error"] = d[col_estimada] - d[col_real]
    sesiones = orden_sesiones or sorted(d[col_sesion].unique())
    fig, axs = plt.subplots(2, len(sesiones), figsize=(4.2 * len(sesiones), 8), squeeze=False)
    lim = max(d[col_real].max(), d[col_estimada].max()) * 1.05
    for j, s in enumerate(sesiones):
        g = d[d[col_sesion] == s]
        ax = axs[0, j]
        ax.scatter(g[col_real], g[col_estimada], s=10, alpha=0.45)
        ax.plot([0, lim], [0, lim], "k--", lw=1, label="1:1")
        m = lin_ccc(g[col_real], g[col_estimada])
        ax.set_title(f"{s}\nρc = {m['rho_c']:.2f} | r = {m['r']:.2f} | Cb = {m['Cb']:.2f}", fontsize=10)
        ax.set_xlim(0, lim); ax.set_ylim(0, lim)
        ax.set_xlabel("Severidad real (%)"); ax.set_ylabel("Severidad estimada (%)")
        ax = axs[1, j]
        ax.scatter(g[col_real], g["error"], s=10, alpha=0.45, color="tab:orange")
        ax.axhline(0, color="k", lw=1)
        ax.set_ylim(-lim / 2, lim / 2)
        ax.set_xlabel("Severidad real (%)"); ax.set_ylabel("Error (estimada − real)")
    fig.tight_layout()
    return fig


def preparar_sesion(imagenes, carpeta_salida, sesion: str, evaluadores, semilla: int = 1):
    """Prepara una sesión de evaluación visual.

    * Copia las imágenes a ``carpeta_salida/sesion`` con nombres neutros
      (``img_01.jpg``, ``img_02.jpg``, ...) en orden aleatorio, para que el
      evaluador no conozca la hoja ni su severidad.
    * Escribe ``clave_<sesion>.csv`` (img -> hoja original): ¡no la entregue a
      los evaluadores!
    * Escribe ``registro_<sesion>.csv`` para anotar las estimaciones
      (columnas evaluador, sesion, img, estimada).

    Use una semilla distinta en cada sesión para cambiar el orden.
    """
    import shutil
    from pathlib import Path
    rutas = [Path(p) for p in imagenes]
    rng = np.random.default_rng(semilla)
    orden = rng.permutation(len(rutas))
    destino = Path(carpeta_salida) / sesion
    destino.mkdir(parents=True, exist_ok=True)
    clave = []
    for k, i in enumerate(orden, start=1):
        nuevo = f"img_{k:02d}{rutas[i].suffix.lower()}"
        shutil.copy(rutas[i], destino / nuevo)
        clave.append({"img": Path(nuevo).stem, "hoja": rutas[i].stem})
    clave = pd.DataFrame(clave)
    clave.to_csv(Path(carpeta_salida) / f"clave_{sesion}.csv", index=False)
    registro = pd.DataFrame([{"evaluador": e, "sesion": sesion, "img": c, "estimada": ""}
                             for e in evaluadores for c in clave["img"]])
    registro.to_csv(Path(carpeta_salida) / f"registro_{sesion}.csv", index=False)
    return clave


def decodificar_registro(registro: pd.DataFrame, clave: pd.DataFrame) -> pd.DataFrame:
    """Convierte un registro llenado (columna ``img``) a formato con ``hoja``."""
    d = registro.merge(clave, on="img", how="left")
    return d[["evaluador", "sesion", "hoja", "estimada"]]
