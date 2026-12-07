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
    componentes: bool = True,
    numerar: bool = False,
    prefijo_clase: str = "Clase ",
):
    """Dibuja la escala diagramática.

    Parámetros
    ----------
    seleccion : tabla de ``seleccionar_por_niveles``/``seleccionar_hojas_pliman``
        (con columna ``ruta``) o lista de ``ResultadoSeveridad`` ya calculados.
    modelo : el mismo modelo usado para medir (necesario si ``seleccion`` es tabla).
    estilo : "original" (foto real, fondo blanco), "color" (síntomas en
        magenta), "clases" (tres clases: clorosis amarilla, necrosis morada) o
        "esquema" (silueta y lesiones en tonos planos, para imprimir).
    etiqueta : "real" muestra la severidad medida de cada hoja (recomendado);
        "nivel" muestra el nivel objetivo redondeado.
    guardar : ruta base sin extensión; se guardan .png y .pdf.
    componentes : con ``ModeloTresClases``, escribe bajo cada diagrama la
        severidad clorótica y la necrótica.
    numerar : antepone el número de clase ("Clase 3: 12.0 %"), útil cuando la
        escala se usa para asignar clases.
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
    extra = 0.35 if (componentes and any(r.tres_clases for r in resultados)) else 0.0
    fig, axs = plt.subplots(nfil, ncol, figsize=(tam_panel * ncol, (tam_panel + extra) * nfil + (0.6 if titulo else 0.2)))
    axs = np.atleast_1d(axs).ravel()
    for ax in axs:
        ax.axis("off")
    for k, (ax, r, obj) in enumerate(zip(axs, resultados, objetivos), start=1):
        tmp = r.recortado(margen=8)
        panel = _cuadrar(imagen_procesada(tmp, estilo))
        ax.imshow(panel)
        valor = obj if (etiqueta == "nivel" and obj is not None) else r.severidad
        encabezado = f"{prefijo_clase}{k}: " if numerar else ""
        ax.set_title(f"{encabezado}{valor:.{decimales}f} %", fontsize=13, fontweight="bold")
        if componentes and r.tres_clases:
            ax.text(0.5, -0.04, f"clorosis {r.severidad_clorosis:.{decimales}f} % · necrosis {r.severidad_necrosis:.{decimales}f} %",
                    transform=ax.transAxes, ha="center", va="top", fontsize=9.5)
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


# ---------------------------------------------------------------------------
# escalas con un número fijo de clases (p. ej. 9 frente a 5)
# ---------------------------------------------------------------------------

def niveles_n(sev_min: float, sev_max: float, n: int, frac_bajos: float = 0.4,
              umbral_bajo: float = 10.0) -> list:
    """Exactamente ``n`` niveles entre el mínimo y el máximo observados.

    Una fracción ``frac_bajos`` de los niveles (redondeada) se reparte en
    progresión geométrica por debajo de ``umbral_bajo`` (10 %), donde los
    evaluadores cometen más error relativo; el resto se reparte en forma
    lineal desde ``umbral_bajo`` hasta el máximo (Franceschi et al., 2020).

    Ejemplo (mín. 0.6 %, máx. 49 %): n = 9 → 0.6, 1.2, 2.4, 4.9, 10, 20, 29, 39, 49;
    n = 5 → 0.6, 2.4, 10, 30, 49.
    """
    if n < 2:
        raise ValueError("n debe ser al menos 2")
    sev_min = max(float(sev_min), 0.1)
    sev_max = float(sev_max)
    if sev_max <= umbral_bajo * 1.5:
        return [_redondear(float(v)) for v in np.geomspace(sev_min, sev_max, n)]
    n_bajos = max(1, int(round(n * frac_bajos)))
    n_alt = n - n_bajos
    bajos = list(np.geomspace(sev_min, umbral_bajo, n_bajos + 1)[:-1]) if sev_min < umbral_bajo else []
    altos = list(np.linspace(umbral_bajo, sev_max, n_alt)) if n_alt > 1 else [sev_max]
    niveles = [_redondear(float(v)) for v in bajos + altos]
    return sorted(dict.fromkeys(niveles))


def subescala(seleccion: pd.DataFrame, posiciones: Sequence[int] = (0, 2, 4, 6, 8),
              col: str = "severidad") -> pd.DataFrame:
    """Escala reducida ANIDADA en otra: toma los diagramas de las ``posiciones``
    indicadas (en orden de severidad). Con 9 diagramas y las posiciones por
    defecto se obtiene la escala de 5 clases con las MISMAS fotos, de modo que
    la comparación 9 vs. 5 aísla el efecto del número de clases."""
    t = seleccion.sort_values(col).reset_index(drop=True)
    return t.iloc[list(posiciones)].reset_index(drop=True)


def limites_de_clase(niveles: Sequence[float]) -> np.ndarray:
    """Límites entre clases consecutivas = punto medio entre diagramas vecinos.
    La clase k (1..n) va de ``limites[k-1]`` a ``limites[k]`` (0 y 100 en los extremos)."""
    v = np.sort(np.asarray(niveles, dtype=float))
    return np.r_[0.0, (v[:-1] + v[1:]) / 2, 100.0]


def clase_de_severidad(severidades, niveles: Sequence[float]) -> np.ndarray:
    """Clase verdadera (1..n) de cada severidad: el diagrama más cercano."""
    lim = limites_de_clase(niveles)
    s = np.clip(np.asarray(severidades, dtype=float), 0, 100)
    return np.clip(np.searchsorted(lim, s, side="right"), 1, len(lim) - 1)


def severidad_de_clase(clases, niveles: Sequence[float], metodo: str = "diagrama") -> np.ndarray:
    """Convierte una clase asignada (1..n) a porcentaje para poder compararla
    con la severidad real.

    metodo:
      * "diagrama": la severidad del diagrama de esa clase (lo que el evaluador
        vio en la escala);
      * "punto_medio": el punto medio del intervalo de la clase (conversión
        clásica de escalas ordinales; Chiang et al., 2020).
    """
    v = np.sort(np.asarray(niveles, dtype=float))
    c = np.asarray(clases, dtype=int)
    if c.min() < 1 or c.max() > len(v):
        raise ValueError(f"Las clases deben estar entre 1 y {len(v)}")
    if metodo == "diagrama":
        return v[c - 1]
    lim = limites_de_clase(v)
    if len(v) > 1:   # la última clase se cierra a media distancia del diagrama anterior, no en 100 %
        lim[-1] = min(100.0, v[-1] + (v[-1] - v[-2]) / 2)
    return (lim[c - 1] + lim[c]) / 2
