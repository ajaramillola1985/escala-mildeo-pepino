"""
Construcción de la escala diagramática (diagrama de área estándar, SAD).

Flujo:
1. Medir la severidad real de muchas hojas de campo (``medir_lote``).
2. Definir los niveles de la escala (``niveles_sugeridos``) o tomar los de una
   escala publicada.
3. Elegir, para cada nivel, la hoja real cuya severidad medida es la más
   cercana (``seleccionar_por_niveles``), o usar la selección equiespaciada de
   ``pliman::sad()`` (``seleccionar_hojas_pliman``).
4. Dibujar la escala (``dibujar_escala``) con fotos reales, máscaras de color o
   esquema en blanco y negro.

Recomendaciones de diseño (Del Ponte et al., 2017, Phytopathology 107:1161-1174;
Franceschi et al., 2020, Plant Pathology 69:495-505):
* abarcar desde la severidad mínima hasta la máxima observadas en campo;
* usar unos 6 a 10 diagramas;
* preferir incrementos aproximadamente lineales (≤ 15 puntos porcentuales),
  agregando diagramas adicionales en severidades bajas (< 10 %), donde los
  evaluadores cometen proporcionalmente más error;
* preferir fotos a color real o representaciones realistas de los síntomas.
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional, Sequence, Union

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt


# ---------------------------------------------------------------------------
# niveles
# ---------------------------------------------------------------------------

def _redondear(x: float) -> float:
    if x < 1:
        return round(x, 1)
    return float(round(x))


def niveles_sugeridos(sev_min: float, sev_max: float, metodo: str = "mixto",
                      paso_max: float = 15.0, n_lineal: Optional[int] = None) -> list:
    """Propone niveles de severidad (%) para la escala.

    metodo:
      * "mixto" (recomendado): niveles bajos (< 10 %) + incrementos lineales
        hasta el máximo observado, sin superar ``paso_max``.
      * "lineal": niveles equiespaciados entre el mínimo y el máximo.
      * "logaritmico": duplicaciones sucesivas (2, 4, 8, 16, 32, ...) al
        estilo de Horsfall-Barratt; se incluye por comparación con escalas
        antiguas, aunque hoy se prefieren incrementos lineales.
    """
    sev_min = max(float(sev_min), 0.1)
    sev_max = float(sev_max)
    if sev_max <= sev_min:
        raise ValueError("sev_max debe ser mayor que sev_min.")

    if metodo == "logaritmico":
        niveles = [sev_min]
        while niveles[-1] * 2 < sev_max * 0.9:
            niveles.append(niveles[-1] * 2)
        niveles.append(sev_max)

    elif metodo == "lineal":
        n = n_lineal or int(np.clip(np.ceil((sev_max - sev_min) / paso_max) + 1, 6, 10))
        niveles = list(np.linspace(sev_min, sev_max, n))

    elif metodo == "mixto":
        bajos = [v for v in (1, 3, 5) if sev_min < v < min(10, sev_max)]
        inicio_lineal = 10.0 if sev_max > 15 else max(bajos[-1] if bajos else sev_min, sev_min)
        if sev_max > inicio_lineal:
            n_tramos = int(np.ceil((sev_max - inicio_lineal) / paso_max))
            lineales = list(np.linspace(inicio_lineal, sev_max, n_tramos + 1))
        else:
            lineales = [sev_max]
        niveles = [sev_min] + bajos + lineales
    else:
        raise ValueError("metodo debe ser 'mixto', 'lineal' o 'logaritmico'.")

    niveles = sorted({_redondear(float(v)) for v in niveles})
    return niveles


# ---------------------------------------------------------------------------
# selección de hojas
# ---------------------------------------------------------------------------

def seleccionar_hojas_pliman(tabla: pd.DataFrame, n: int, col: str = "severidad") -> pd.DataFrame:
    """Selección de ``pliman::sad()``: se ordenan las hojas por severidad y se
    toman ``n`` posiciones equiespaciadas; siempre se incluyen la de menor y la
    de mayor severidad."""
    t = tabla.dropna(subset=[col]).sort_values(col).reset_index(drop=True)
    if n >= len(t):
        return t.copy()
    pos = np.unique(np.round(np.linspace(0, len(t) - 1, n)).astype(int))
    return t.iloc[pos].reset_index(drop=True)


def seleccionar_por_niveles(tabla: pd.DataFrame, niveles: Sequence[float], col: str = "severidad",
                            tolerancia_rel: float = 0.25, tolerancia_abs: float = 1.0) -> pd.DataFrame:
    """Para cada nivel objetivo elige la hoja medida más cercana (sin repetir).

    Una hoja se considera aceptable si ``|real - objetivo| <= max(tolerancia_abs,
    tolerancia_rel × objetivo)``. Si un nivel no tiene hoja aceptable, la fila
    se marca con ``aceptable = False``: fotografíe más hojas de ese rango o
    ajuste el nivel al valor real de la hoja más cercana.
    """
    t = tabla.dropna(subset=[col]).reset_index(drop=True)
    usadas = set()
    filas = []
    for nivel in niveles:
        dif = (t[col] - nivel).abs()
        dif[list(usadas)] = np.inf
        i = int(dif.idxmin())
        if not np.isfinite(dif[i]):
            break
        usadas.add(i)
        fila = t.loc[i].to_dict()
        fila["nivel_objetivo"] = nivel
        fila["diferencia"] = round(float(t.loc[i, col] - nivel), 3)
        fila["aceptable"] = bool(abs(fila["diferencia"]) <= max(tolerancia_abs, tolerancia_rel * nivel))
        filas.append(fila)
    out = pd.DataFrame(filas)
    cols = ["nivel_objetivo", col, "diferencia", "aceptable"]
    return out[cols + [c for c in out.columns if c not in cols]]


# ---------------------------------------------------------------------------
# dibujo
# ---------------------------------------------------------------------------

def _resultado_de_fila(fila, modelo, max_lado):
    from .severidad import medir_severidad
    nombre = str(fila["imagen"])
    ruta = fila.get("ruta")
    if ruta is None or (isinstance(ruta, float) and np.isnan(ruta)):
        raise ValueError("La tabla debe tener la columna 'ruta' (la produce medir_lote).")
    if "_hoja" in nombre:
        lista = medir_severidad(ruta, modelo, por_hoja=True, max_lado=max_lado)
        for r in lista:
            if r.nombre == nombre:
                return r
        raise ValueError(f"No se encontró {nombre} al volver a segmentar {ruta}.")
    return medir_severidad(ruta, modelo, max_lado=max_lado)


def _cuadrar(img: np.ndarray, fondo=255) -> np.ndarray:
    alto, ancho = img.shape[:2]
    lado = max(alto, ancho)
    out = np.full((lado, lado, 3), fondo, dtype=img.dtype)
    y0, x0 = (lado - alto) // 2, (lado - ancho) // 2
    out[y0:y0 + alto, x0:x0 + ancho] = img
    return out


def dibujar_escala(
    seleccion: Union[pd.DataFrame, list],
    modelo=None,
    estilo: str = "original",
    ncol: int = 4,
    titulo: Optional[str] = "Escala diagramática — mildeo del pepino",
    etiqueta: str = "real",
    decimales: int = 1,
    max_lado: Optional[int] = 1600,
    tam_panel: float = 2.6,
    guardar: Optional[Union[str, Path]] = None,
    dpi: int = 300,
):
    """Dibuja la escala diagramática.

    Parámetros
    ----------
    seleccion : tabla de ``seleccionar_por_niveles``/``seleccionar_hojas_pliman``
        (con columna ``ruta``) o lista de ``ResultadoSeveridad`` ya calculados.
    modelo : el mismo modelo usado para medir (necesario si ``seleccion`` es tabla).
    estilo : "original" (foto real, fondo blanco), "color" (síntomas en
        magenta) o "esquema" (silueta y lesiones en tonos planos, para imprimir).
    etiqueta : "real" muestra la severidad medida de cada hoja (recomendado);
        "nivel" muestra el nivel objetivo redondeado.
    guardar : ruta base sin extensión; se guardan .png y .pdf.
    """
    from .visualizacion import imagen_procesada

    if isinstance(seleccion, pd.DataFrame):
        if modelo is None:
            raise ValueError("Indique el modelo de segmentación usado para medir.")
        filas = seleccion.to_dict("records")
        resultados = [_resultado_de_fila(f, modelo, max_lado) for f in filas]
        objetivos = [f.get("nivel_objetivo") for f in filas]
    else:
        resultados = list(seleccion)
        objetivos = [None] * len(resultados)

    orden = np.argsort([r.severidad for r in resultados])
    resultados = [resultados[i] for i in orden]
    objetivos = [objetivos[i] for i in orden]

    n = len(resultados)
    ncol = min(ncol, n)
    nfil = int(np.ceil(n / ncol))
    fig, axs = plt.subplots(nfil, ncol, figsize=(tam_panel * ncol, tam_panel * nfil + (0.6 if titulo else 0.2)))
    axs = np.atleast_1d(axs).ravel()
    for ax in axs:
        ax.axis("off")
    for ax, r, obj in zip(axs, resultados, objetivos):
        img, hoja, sint = r.recorte(margen=8)
        from .severidad import ResultadoSeveridad
        tmp = ResultadoSeveridad(r.nombre, r.severidad, r.area_hoja_px, r.area_sintoma_px,
                                 r.n_lesiones, r.area_media_lesion_px, imagen=img, hoja=hoja, sintoma=sint)
        panel = _cuadrar(imagen_procesada(tmp, estilo))
        ax.imshow(panel)
        valor = obj if (etiqueta == "nivel" and obj is not None) else r.severidad
        ax.set_title(f"{valor:.{decimales}f} %", fontsize=13, fontweight="bold")
    if titulo:
        fig.suptitle(titulo, fontsize=14)
    fig.tight_layout()
    if guardar:
        base = Path(guardar)
        base.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(base.with_suffix(".png"), dpi=dpi, bbox_inches="tight", facecolor="white")
        fig.savefig(base.with_suffix(".pdf"), bbox_inches="tight", facecolor="white")
    return fig


# ---------------------------------------------------------------------------
# uso de la escala como clases
# ---------------------------------------------------------------------------

def clasificar_en_escala(severidades, niveles: Sequence[float]) -> np.ndarray:
    """Asigna cada severidad al diagrama más cercano de la escala
    (devuelve el número de diagrama, 1 = el de menor severidad; 0 = hoja sana).

    Útil para docencia y para resumir datos, pero recuerde que para análisis
    cuantitativos se recomienda registrar la estimación en % (escala de razón)
    usando la escala sólo como ayuda visual (Bock et al., 2022).
    """
    s = np.asarray(severidades, dtype=float)
    niveles = np.sort(np.asarray(niveles, dtype=float))
    idx = np.abs(s[:, None] - niveles[None, :]).argmin(axis=1) + 1
    idx[s <= 0] = 0
    return idx
