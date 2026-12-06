"""
Datos SINTÉTICOS para practicar y para pruebas automáticas.

* ``hoja_sintetica``: dibuja una hoja de pepino estilizada (lobulada, con
  nervaduras) sobre tela azul, con lesiones de:
    - mildeo velloso (Pseudoperonospora cubensis): manchas angulares
      cloróticas a necróticas delimitadas por las nervaduras;
    - mildeo polvoso / oídio (Podosphaera xanthii): colonias blancas
      pulverulentas.
  Como la imagen se genera, se conoce la severidad real EXACTA, lo que permite
  comprobar el método de medición.

* ``simular_evaluadores``: estimaciones visuales simuladas para practicar el
  análisis de validación.

Estas imágenes NO reemplazan las fotos de campo: sirven para aprender el
flujo de trabajo y verificar el código.
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

import numpy as np
import pandas as pd
from PIL import Image
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from skimage.draw import polygon as dibujar_poligono, line as dibujar_linea


def _campo_suave(forma, sigma, rng):
    c = ndi.gaussian_filter(rng.standard_normal(forma), sigma)
    return c / (np.abs(c).max() + 1e-9)


def _silueta(tam, rng):
    """Silueta de hoja de pepino: 5 lóbulos poco profundos y seno basal."""
    cx = tam * (0.5 + rng.uniform(-0.03, 0.03))
    cy = tam * (0.66 + rng.uniform(-0.03, 0.03))
    escala = tam * rng.uniform(0.40, 0.46)
    # puntos de control (ángulo desde la vertical superior, radio relativo)
    ctrl = [
        (0, 1.00), (25, 0.78), (50, 0.92), (75, 0.72), (100, 0.80),
        (125, 0.62), (150, 0.55), (170, 0.30), (180, 0.18),
    ]
    ang = np.array([a for a, _ in ctrl] + [360 - a for a, _ in reversed(ctrl[:-1])], float)
    rad = np.array([r for _, r in ctrl] + [r for _, r in reversed(ctrl[:-1])], float)
    rad = rad * (1 + rng.uniform(-0.06, 0.06, size=len(rad)))
    rad[ang == 0] = rad[ang == 0]
    phi = np.linspace(0, 360, 720, endpoint=False)
    r = np.interp(phi, np.r_[ang, 360], np.r_[rad, rad[0]])
    r = ndi.gaussian_filter1d(r, 3, mode="wrap")
    r *= 1 + 0.012 * np.sin(np.deg2rad(phi) * 60)  # borde finamente dentado
    giro = np.deg2rad(rng.uniform(-12, 12))
    t = np.deg2rad(phi) + giro
    xs = cx + escala * r * np.sin(t)
    ys = cy - escala * r * np.cos(t)
    puntas = [(cx + escala * rr * np.sin(np.deg2rad(a) + giro), cy - escala * rr * np.cos(np.deg2rad(a) + giro))
              for a, rr in [(0, 0.95), (50, 0.88), (-50, 0.88), (100, 0.76), (-100, 0.76)]]
    return xs, ys, (cx, cy), puntas, escala


def _nervaduras(tam, origen, puntas, rng):
    m = np.zeros((tam, tam), bool)
    ox, oy = origen
    for (px, py) in puntas:
        rr, cc = dibujar_linea(int(oy), int(ox), int(py), int(px))
        ok = (rr >= 0) & (rr < tam) & (cc >= 0) & (cc < tam)
        m[rr[ok], cc[ok]] = True
        # nervaduras secundarias
        for f in np.linspace(0.25, 0.8, 4):
            bx, by = ox + f * (px - ox), oy + f * (py - oy)
            ang = np.arctan2(py - oy, px - ox)
            for lado in (-1, 1):
                a2 = ang + lado * np.deg2rad(rng.uniform(35, 55))
                lon = np.hypot(px - ox, py - oy) * rng.uniform(0.18, 0.3) * (1 - f * 0.5)
                ex, ey = bx + lon * np.cos(a2), by + lon * np.sin(a2)
                rr, cc = dibujar_linea(int(by), int(bx), int(ey), int(ex))
                ok = (rr >= 0) & (rr < tam) & (cc >= 0) & (cc < tam)
                m[rr[ok], cc[ok]] = True
    return m


def hoja_sintetica(severidad: float, enfermedad: str = "velloso", tam: int = 800,
                   fondo: str = "azul", semilla: Optional[int] = None) -> dict:
    """Genera una hoja sintética con una severidad objetivo (%).

    Devuelve un diccionario con ``imagen`` (uint8 RGB), ``hoja`` y ``sintoma``
    (máscaras verdaderas) y ``severidad_real`` (%).
    """
    rng = np.random.default_rng(semilla)
    xs, ys, origen, puntas, escala = _silueta(tam, rng)
    hoja = np.zeros((tam, tam), bool)
    rr, cc = dibujar_poligono(ys, xs, shape=hoja.shape)
    hoja[rr, cc] = True
    # pecíolo
    ox, oy = origen
    pec = np.zeros_like(hoja)
    rr, cc = dibujar_linea(int(oy), int(ox), min(int(oy + escala * 0.45), tam - 2), int(ox + rng.uniform(-20, 20)))
    pec[rr, cc] = True
    pec = ndi.binary_dilation(pec, iterations=4)
    hoja |= pec

    nerv = _nervaduras(tam, origen, puntas, rng) & hoja
    nerv_gruesa = ndi.binary_dilation(nerv, iterations=1)

    # --- color base -------------------------------------------------------
    img = np.zeros((tam, tam, 3))
    if fondo == "azul":
        base_fondo = np.array([0.13, 0.27, 0.62])
    elif fondo == "negro":
        base_fondo = np.array([0.06, 0.06, 0.07])
    else:
        base_fondo = np.array([0.93, 0.93, 0.92])
    tex = _campo_suave((tam, tam), 3, rng)[..., None]
    img[:] = base_fondo * (1 + 0.10 * tex)
    verde = np.array([0.20, 0.42, 0.12]) * rng.uniform(0.9, 1.1)
    var = _campo_suave((tam, tam), 25, rng)[..., None]
    grano = _campo_suave((tam, tam), 1.2, rng)[..., None]
    yy, xx = np.mgrid[0:tam, 0:tam] / tam
    luz = (1 + 0.18 * (0.5 - yy) + 0.08 * (xx - 0.5))[..., None]
    col_hoja = verde * (1 + 0.15 * var + 0.06 * grano) * luz
    img[hoja] = col_hoja[hoja]
    img[nerv_gruesa] = (col_hoja * np.array([1.35, 1.30, 1.25]))[nerv_gruesa]

    # --- síntomas ---------------------------------------------------------
    area_hoja = hoja.sum()
    objetivo = area_hoja * severidad / 100.0
    sint = np.zeros_like(hoja)
    lamina = hoja & ~pec

    if severidad > 0 and enfermedad == "velloso":
        # celdas de Voronoi = áreas angulares entre nervaduras
        tam_celda = rng.uniform(16, 24) * tam / 800
        ys_l, xs_l = np.nonzero(lamina)
        n_sem = max(int(len(ys_l) / tam_celda**2), 20)
        idx = rng.choice(len(ys_l), n_sem, replace=False)
        sem = np.column_stack([ys_l[idx], xs_l[idx]])
        arbol = cKDTree(sem)
        _, lab = arbol.query(np.column_stack([ys_l, xs_l]))
        celdas = np.full((tam, tam), -1)
        celdas[ys_l, xs_l] = lab
        celdas[nerv_gruesa] = -1  # las nervaduras limitan las lesiones
        areas = np.bincount(lab, minlength=n_sem)
        # crecimiento en focos a partir de varias celdas iniciales
        n_focos = int(np.clip(1 + severidad / 6, 1, 10))
        elegidas = list(rng.choice(n_sem, n_focos, replace=False))
        acumulada = areas[elegidas].sum()
        candidatas = set()
        for e in elegidas:
            candidatas.update(arbol.query(sem[e], k=7)[1][1:])
        while acumulada < objetivo and len(elegidas) < n_sem:
            candidatas -= set(elegidas)
            if not candidatas or rng.random() < 0.06:
                c = int(rng.integers(n_sem))
            else:
                c = int(rng.choice(sorted(candidatas)))
            if c in elegidas:
                continue
            if acumulada + areas[c] > objetivo * 1.02 and acumulada > objetivo * 0.97:
                break
            elegidas.append(c)
            acumulada += areas[c]
            candidatas.update(arbol.query(sem[c], k=7)[1][1:])
        sint = np.isin(celdas, elegidas) & lamina
        sint = ndi.binary_opening(sint, iterations=1)
        # color de cada lesión: clorótica (amarilla) a necrótica (café)
        p_nec = np.clip(0.15 + severidad / 80, 0.15, 0.85)
        amarillo = np.array([0.78, 0.72, 0.22])
        cafe = np.array([0.42, 0.29, 0.13])
        for c in elegidas:
            m = (celdas == c) & sint
            if not m.any():
                continue
            mezcla = rng.uniform(0.75, 1.0) if rng.random() < p_nec else rng.uniform(0.0, 0.3)
            col = (1 - mezcla) * amarillo + mezcla * cafe
            img[m] = col * (1 + 0.08 * grano[m]) * luz[m]

    elif severidad > 0 and enfermedad == "polvoso":
        ys_l, xs_l = np.nonzero(lamina)
        ruido = _campo_suave((tam, tam), 2.5, rng)
        blanco = np.array([0.86, 0.88, 0.84])
        alpha_total = np.zeros((tam, tam))
        intentos = 0
        while sint.sum() < objetivo and intentos < 5000:
            intentos += 1
            i = rng.integers(len(ys_l))
            cy, cx = ys_l[i], xs_l[i]
            radio = rng.uniform(8, 22 + severidad / 2) * tam / 800
            y0, y1 = int(max(cy - 2 * radio, 0)), int(min(cy + 2 * radio, tam))
            x0, x1 = int(max(cx - 2 * radio, 0)), int(min(cx + 2 * radio, tam))
            yy2, xx2 = np.mgrid[y0:y1, x0:x1]
            d = np.hypot(yy2 - cy, xx2 - cx) / radio + 0.35 * ruido[y0:y1, x0:x1]
            a = np.clip(1.6 - d * 1.2, 0, 1)
            alpha_total[y0:y1, x0:x1] = np.maximum(alpha_total[y0:y1, x0:x1], a)
            sint = (alpha_total > 0.5) & lamina
        alpha = (alpha_total * lamina)[..., None] * 0.9
        img = img * (1 - alpha) + blanco * alpha * luz
        sint = (alpha_total > 0.5) & lamina

    img = np.clip(img + rng.normal(0, 0.012, img.shape), 0, 1)
    img = ndi.gaussian_filter(img, sigma=(0.6, 0.6, 0))
    return {
        "imagen": (img * 255).round().astype(np.uint8),
        "hoja": hoja,
        "sintoma": sint,
        "severidad_real": 100.0 * sint.sum() / hoja.sum(),
    }


def generar_conjunto(carpeta, n: int = 60, sev_min: float = 0.5, sev_max: float = 60.0,
                     enfermedad: str = "velloso", tam: int = 800, semilla: int = 2026,
                     prefijo: str = "hoja") -> pd.DataFrame:
    """Genera ``n`` fotos sintéticas (JPG) con severidades repartidas en escala
    aproximadamente logarítmica entre ``sev_min`` y ``sev_max`` y guarda
    ``severidad_real.csv``."""
    carpeta = Path(carpeta)
    carpeta.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(semilla)
    objetivos = np.exp(rng.uniform(np.log(sev_min), np.log(sev_max), n))
    filas = []
    for i, s in enumerate(sorted(objetivos), start=1):
        h = hoja_sintetica(s, enfermedad=enfermedad, tam=tam, semilla=int(rng.integers(1e9)))
        nombre = f"{prefijo}_{i:03d}"
        Image.fromarray(h["imagen"]).save(carpeta / f"{nombre}.jpg", quality=92)
        filas.append({"hoja": nombre, "real": round(h["severidad_real"], 3)})
    tabla = pd.DataFrame(filas)
    tabla.to_csv(carpeta / "severidad_real.csv", index=False)
    return tabla


def generar_paletas(carpeta, enfermedad: str = "velloso", semilla: int = 7, n_hojas: int = 3,
                    n_px: int = 4000) -> dict:
    """Crea paletas PNG (sano, sintoma, fondo) a partir de hojas sintéticas.
    En la práctica las paletas se recortan de fotos reales (ver manual)."""
    from .paletas import guardar_paleta, paleta_desde_mascara
    carpeta = Path(carpeta)
    rng = np.random.default_rng(semilla)
    sano, sint, fondo = [], [], []
    for _ in range(n_hojas):
        h = hoja_sintetica(rng.uniform(15, 35), enfermedad=enfermedad, semilla=int(rng.integers(1e9)))
        img = h["imagen"]
        # se evita el borde exacto entre clases, como haría una persona al recortar
        nucleo_sano = ndi.binary_erosion(h["hoja"] & ~h["sintoma"], iterations=3)
        nucleo_sint = ndi.binary_erosion(h["sintoma"], iterations=2)
        nucleo_fondo = ndi.binary_erosion(~h["hoja"], iterations=5)
        sano.append(paleta_desde_mascara(img, nucleo_sano, n_px, int(rng.integers(1e6))))
        sint.append(paleta_desde_mascara(img, nucleo_sint, n_px, int(rng.integers(1e6))))
        fondo.append(paleta_desde_mascara(img, nucleo_fondo, n_px, int(rng.integers(1e6))))
    rutas = {
        "sano": guardar_paleta(np.vstack(sano), carpeta / "sano.png"),
        "sintoma": guardar_paleta(np.vstack(sint), carpeta / "sintoma.png"),
        "fondo": guardar_paleta(np.vstack(fondo), carpeta / "fondo.png"),
    }
    return rutas


def simular_evaluadores(reales: pd.DataFrame, n_evaluadores: int = 15, semilla: int = 11,
                        col_hoja: str = "hoja", col_real: str = "real") -> pd.DataFrame:
    """Simula estimaciones visuales SIN escala y CON escala (dos sesiones).

    Sin escala: sobreestimación en severidades bajas, preferencia por múltiplos
    de 5 y gran variación entre evaluadores. Con escala: menor sesgo y error.
    Los datos son ficticios y sólo sirven para practicar el análisis.
    """
    rng = np.random.default_rng(semilla)
    filas = []
    x = reales[col_real].to_numpy(float)
    for e in range(1, n_evaluadores + 1):
        sesgo_mult = rng.lognormal(0.25, 0.25)
        sesgo_mult_escala = rng.lognormal(0.02, 0.06)
        for sesion, (mult, cv, sesgo_bajo, redondeo) in {
            "1_sin_escala": (sesgo_mult, 0.40, 4.0, 5),
            "2_con_escala": (sesgo_mult_escala, 0.15, 0.6, 1),
            "3_con_escala": (sesgo_mult_escala, 0.13, 0.5, 1),
        }.items():
            est = x * mult * rng.lognormal(0, cv, len(x)) + sesgo_bajo * rng.uniform(0, 1, len(x)) * (x < 10)
            if redondeo > 1:
                est = np.where(est > 10, np.round(est / redondeo) * redondeo, np.round(est))
            else:
                est = np.round(est, 0)
            est = np.clip(est, 0, 100)
            for h, v in zip(reales[col_hoja], est):
                filas.append({"evaluador": f"E{e:02d}", "sesion": sesion, "hoja": h, "estimada": float(v)})
    return pd.DataFrame(filas)
