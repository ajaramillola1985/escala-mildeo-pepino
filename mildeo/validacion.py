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
    if n < 3 or x.std() == 0 or y.std() == 0:   # sin variación: los estadísticos no están definidos
        return {k: (n if k == "n" else float("nan")) for k in
                ("n", "rho_c", "r", "Cb", "v", "u", "a", "b", "p_a0", "p_b1", "R2", "EAM")} | {"EAM": float(np.mean(np.abs(y - x))) if n else float("nan")}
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


# ---------------------------------------------------------------------------
# comparación de escalas: 9 frente a 5 clases
# ---------------------------------------------------------------------------

def kappa_ponderado(clase_real, clase_asignada, n_clases: int, pesos: str = "cuadratico") -> float:
    """Kappa de Cohen ponderado entre la clase verdadera y la asignada.

    pesos: "cuadratico" (penaliza más los errores de varias clases) o "lineal".
    Ojo: kappa depende del número de clases, así que NO se compara
    directamente entre una escala de 9 y una de 5; úsese dentro de cada escala
    y compárense las escalas con estadísticos en % (ρc, EAM).
    """
    a = np.asarray(clase_real, dtype=int) - 1
    b = np.asarray(clase_asignada, dtype=int) - 1
    k = int(n_clases)
    obs = np.zeros((k, k))
    np.add.at(obs, (a, b), 1)
    obs /= obs.sum()
    esp = np.outer(obs.sum(axis=1), obs.sum(axis=0))
    i, j = np.indices((k, k))
    w = ((i - j) / (k - 1)) ** 2 if pesos == "cuadratico" else np.abs(i - j) / (k - 1)
    return float(1 - (w * obs).sum() / (w * esp).sum())


def prueba_equivalencia_pareada(x, y, margen: float, alfa: float = 0.05) -> dict:
    """Prueba de equivalencia de dos pruebas t unilaterales (TOST) para datos
    pareados: ¿la diferencia media (y − x) está dentro de ±``margen``?

    H0: |μ_y − μ_x| ≥ margen (no equivalentes) — H1: |μ_y − μ_x| < margen.
    Se declara equivalencia si ambos p unilaterales < alfa, lo que equivale a
    que el intervalo de confianza al (1 − 2·alfa) quede dentro de ±margen.
    Una diferencia "no significativa" en una prueba t común NO demuestra
    igualdad; por eso se usa esta prueba.
    """
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    d = y - x
    n = len(d)
    m = d.mean()
    se = d.std(ddof=1) / np.sqrt(n)
    gl = n - 1
    p_inf = stats.t.sf((m + margen) / se, gl)       # H0: diferencia <= -margen
    p_sup = stats.t.cdf((m - margen) / se, gl)      # H0: diferencia >= +margen
    t_crit = stats.t.ppf(1 - alfa, gl)
    return {
        "n": n, "diferencia_media": float(m), "ee": float(se),
        f"ic_{int(100 * (1 - 2 * alfa))}_inf": float(m - t_crit * se),
        f"ic_{int(100 * (1 - 2 * alfa))}_sup": float(m + t_crit * se),
        "margen": margen, "p_tost": float(max(p_inf, p_sup)),
        "equivalentes": bool(max(p_inf, p_sup) < alfa),
        "p_t_diferencia": float(stats.ttest_rel(y, x).pvalue) if n > 1 else float("nan"),
    }


def comparar_escalas(tabla: pd.DataFrame, escala_a: str, escala_b: str, col_escala: str = "sesion",
                     col_evaluador: str = "evaluador",
                     margenes: Optional[dict] = None, alfa: float = 0.05) -> pd.DataFrame:
    """Equivalencia entre dos escalas (p. ej. "9_clases" y "5_clases") para
    cada estadístico de ``evaluar_evaluadores`` (pareado por evaluador).

    ``margenes`` = diferencia máxima que se considera sin importancia práctica
    para cada estadístico; por defecto ρc y r: 0.05; Cb: 0.03; EAM: 1.0 punto
    porcentual. Deben fijarse ANTES de recoger los datos (pre-registro).
    """
    margenes = margenes or {"rho_c": 0.05, "r": 0.05, "Cb": 0.03, "EAM": 1.0}
    a = tabla[tabla[col_escala] == escala_a].set_index(col_evaluador)
    b = tabla[tabla[col_escala] == escala_b].set_index(col_evaluador)
    comunes = a.index.intersection(b.index)
    filas = []
    for est, margen in margenes.items():
        r = prueba_equivalencia_pareada(a.loc[comunes, est], b.loc[comunes, est], margen, alfa)
        filas.append({"estadistico": est, f"media_{escala_a}": a.loc[comunes, est].mean(),
                      f"media_{escala_b}": b.loc[comunes, est].mean(), **r})
    return pd.DataFrame(filas)


def modelo_mixto_error(estimaciones: pd.DataFrame, reales: pd.DataFrame, col_escala: str = "escala",
                       col_periodo: Optional[str] = "periodo", col_secuencia: Optional[str] = "secuencia",
                       col_evaluador: str = "evaluador", col_hoja: str = "hoja",
                       col_estimada: str = "estimada", col_real: str = "real"):
    """Modelo lineal mixto del error absoluto para un diseño cruzado:

        |estimada − real| ~ escala + periodo + secuencia + (1 | evaluador) + (1 | hoja)

    con efectos aleatorios cruzados de evaluador y hoja (statsmodels MixedLM
    con componentes de varianza). Devuelve el resultado ajustado; el
    coeficiente de la escala, con su IC al 90 %, sirve para la prueba de
    equivalencia del EAM (ver ``equivalencia_desde_modelo``).
    En R el modelo equivalente es lme4::lmer(abs_error ~ escala + periodo +
    secuencia + (1|evaluador) + (1|hoja)).
    """
    import statsmodels.formula.api as smf
    d = estimaciones.merge(reales[[col_hoja, col_real]], on=col_hoja)
    d["error_abs"] = (d[col_estimada] - d[col_real]).abs()
    d = d.drop(columns=[c for c in ("grupo",) if c in d]).assign(grupo=1)
    fijos = [f"C({col_escala})"] + [f"C({c})" for c in (col_periodo, col_secuencia) if c and c in d]
    vc = {"evaluador": f"0 + C({col_evaluador})", "hoja": f"0 + C({col_hoja})"}
    modelo = smf.mixedlm("error_abs ~ " + " + ".join(fijos), d, groups="grupo", vc_formula=vc, re_formula="0")
    import warnings
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")      # avisos de convergencia propios del ajuste con un solo grupo
        return modelo.fit(reml=True)


def equivalencia_desde_modelo(ajuste, termino: str, margen: float, alfa: float = 0.05) -> dict:
    """Equivalencia (TOST) a partir del coeficiente de un modelo ajustado:
    equivalentes si el IC al (1 − 2·alfa) del coeficiente cae dentro de ±margen."""
    coef = float(ajuste.params[termino])
    ic = ajuste.conf_int(alpha=2 * alfa).loc[termino]
    return {"termino": termino, "estimacion": coef, "ic_inf": float(ic[0]), "ic_sup": float(ic[1]),
            "margen": margen, "equivalentes": bool(ic[0] > -margen and ic[1] < margen)}


def potencia_equivalencia(n_evaluadores: int, sd_diferencia: float, margen: float,
                          diferencia_real: float = 0.0, alfa: float = 0.05,
                          n_sim: int = 5000, semilla: int = 1) -> float:
    """Potencia (por simulación) de la prueba TOST pareada: probabilidad de
    declarar equivalencia con ``n_evaluadores`` cuando la diferencia real entre
    escalas es ``diferencia_real`` y la desviación estándar de las diferencias
    por evaluador es ``sd_diferencia`` (estimada en un piloto)."""
    rng = np.random.default_rng(semilla)
    exitos = 0
    for _ in range(n_sim):
        d = rng.normal(diferencia_real, sd_diferencia, n_evaluadores)
        r = prueba_equivalencia_pareada(np.zeros(n_evaluadores), d, margen, alfa)
        exitos += r["equivalentes"]
    return exitos / n_sim


# ---------------------------------------------------------------------------
# diseño cruzado (9 vs. 5 clases): preparación y lectura de registros
# ---------------------------------------------------------------------------

def preparar_estudio_cruzado(imagenes, carpeta_salida, evaluadores, escalas=("9", "5"), semilla: int = 1):
    """Prepara las tres sesiones del diseño cruzado con dos secuencias.

    * Asigna al azar los evaluadores a dos grupos del mismo tamaño:
      grupo A = secuencia 9-5 (periodo 1 con la escala de 9 clases), grupo B = 5-9.
    * Crea una carpeta de imágenes por sesión (``0_sin_escala``, ``periodo_1``,
      ``periodo_2``) con las MISMAS hojas en un orden aleatorio distinto y nombres
      neutros, más su clave (``clave_<sesion>.csv``, no se entrega).
    * Escribe ``registro_<sesion>.csv`` con columnas evaluador, grupo, secuencia,
      periodo, sesion, escala, img, clase, estimada (clase y estimada vacías).
    * Escribe ``asignacion_grupos.csv``.

    No sobrescribe sesiones ya preparadas. Devuelve la tabla de asignación.
    """
    from pathlib import Path
    carpeta = Path(carpeta_salida)
    carpeta.mkdir(parents=True, exist_ok=True)
    f_asig = carpeta / "asignacion_grupos.csv"
    if f_asig.exists():
        asig = pd.read_csv(f_asig, dtype={"escala_periodo_1": str, "escala_periodo_2": str})
    else:
        rng = np.random.default_rng(semilla)
        orden = list(rng.permutation(list(evaluadores)))
        mitad = int(np.ceil(len(orden) / 2))
        a, b = escalas
        asig = pd.DataFrame([{"evaluador": e, "grupo": "A" if i < mitad else "B",
                              "secuencia": f"{a}-{b}" if i < mitad else f"{b}-{a}",
                              "escala_periodo_1": a if i < mitad else b,
                              "escala_periodo_2": b if i < mitad else a} for i, e in enumerate(orden)])
        asig = asig.sort_values("evaluador").reset_index(drop=True)
        asig.to_csv(f_asig, index=False)
    for k, (sesion, periodo) in enumerate([("0_sin_escala", 0), ("periodo_1", 1), ("periodo_2", 2)], start=1):
        if (carpeta / f"clave_{sesion}.csv").exists():
            continue
        clave = preparar_sesion(imagenes, carpeta, sesion, evaluadores=[], semilla=semilla * 100 + k)
        filas = []
        for _, ev in asig.iterrows():
            escala = "ninguna" if periodo == 0 else ev[f"escala_periodo_{periodo}"]
            for img in clave["img"]:
                filas.append({"evaluador": ev.evaluador, "grupo": ev.grupo, "secuencia": ev.secuencia,
                              "periodo": periodo, "sesion": sesion, "escala": escala, "img": img,
                              "clase": "", "estimada": ""})
        pd.DataFrame(filas).to_csv(carpeta / f"registro_{sesion}.csv", index=False)
    return asig


def leer_estudio_cruzado(carpeta) -> pd.DataFrame:
    """Lee los ``registro_<sesion>.csv`` llenados y los decodifica con sus claves.

    Devuelve el formato largo que usan ``evaluar_evaluadores`` (columna
    ``sesion`` = ``0_sin_escala``, ``9_clases`` o ``5_clases``) y
    ``modelo_mixto_error`` (columnas escala, periodo, secuencia)."""
    from pathlib import Path
    carpeta = Path(carpeta)
    partes = []
    for sesion in ("0_sin_escala", "periodo_1", "periodo_2"):
        f_reg, f_clave = carpeta / f"registro_{sesion}.csv", carpeta / f"clave_{sesion}.csv"
        if not (f_reg.exists() and f_clave.exists()):
            continue
        reg = pd.read_csv(f_reg, dtype={"escala": str})
        reg = reg[pd.to_numeric(reg["estimada"], errors="coerce").notna()]
        if reg.empty:
            continue
        reg = reg.merge(pd.read_csv(f_clave), on="img", how="left")
        reg["estimada"] = reg["estimada"].astype(float)
        reg["clase"] = pd.to_numeric(reg["clase"], errors="coerce")
        reg["sesion"] = np.where(reg["escala"] == "ninguna", "0_sin_escala", reg["escala"] + "_clases")
        partes.append(reg[["evaluador", "grupo", "secuencia", "periodo", "sesion", "escala", "hoja", "clase", "estimada"]])
    if not partes:
        return pd.DataFrame(columns=["evaluador", "grupo", "secuencia", "periodo", "sesion", "escala", "hoja", "clase", "estimada"])
    return pd.concat(partes, ignore_index=True)


def evaluar_clases(estimaciones: pd.DataFrame, reales: pd.DataFrame, niveles_por_escala: dict,
                   col_real: str = "real", metodo: str = "diagrama") -> pd.DataFrame:
    """Evaluación ordinal por evaluador y escala: acierto exacto, acierto ±1
    clase, kappa ponderado cuadrático y ρc de la clase convertida a %.

    ``niveles_por_escala`` = {"9": [niveles…], "5": [niveles…]} (severidad de cada diagrama).
    """
    from .escala import clase_de_severidad, severidad_de_clase
    d = estimaciones.dropna(subset=["clase"]).merge(reales[["hoja", col_real]], on="hoja")
    filas = []
    for (ev, esc), g in d.groupby(["evaluador", "escala"]):
        niv = niveles_por_escala[str(esc)]
        cr = clase_de_severidad(g[col_real], niv)
        ca = g["clase"].astype(int).to_numpy()
        filas.append({"evaluador": ev, "escala": str(esc),
                      "acierto_exacto": float((cr == ca).mean()),
                      "acierto_mas_menos_1": float((np.abs(cr - ca) <= 1).mean()),
                      "kappa_cuadratico": kappa_ponderado(cr, ca, len(niv)),
                      "rho_c_clase": lin_ccc(g[col_real], severidad_de_clase(ca, niv, metodo))["rho_c"]})
    return pd.DataFrame(filas)
