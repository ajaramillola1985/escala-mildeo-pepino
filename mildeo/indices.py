"""
Índices de color RGB, siguiendo las definiciones de `pliman::image_index()`.

Todas las funciones reciben una imagen RGB como arreglo de NumPy de forma
(alto, ancho, 3) con valores en [0, 1] y devuelven un arreglo 2D.

Además de los índices con nombre, se acepta una expresión personalizada
escrita con las letras R, G y B, por ejemplo ``"(G-R)/(G+R)"`` o ``"R*G/B"``,
igual que en pliman.
"""

from __future__ import annotations

import re

import numpy as np

_EPS = 1e-6


def _canales(img: np.ndarray):
    img = np.asarray(img, dtype=np.float64)
    if img.max() > 1.0 + 1e-9:
        img = img / 255.0
    return img[..., 0], img[..., 1], img[..., 2]


def _div(a, b):
    return a / np.where(np.abs(b) < _EPS, _EPS, b)


def _hsv(R, G, B):
    mx = np.maximum(np.maximum(R, G), B)
    mn = np.minimum(np.minimum(R, G), B)
    d = mx - mn
    h = np.zeros_like(mx)
    m = d > _EPS
    idx = m & (mx == R)
    h[idx] = ((G[idx] - B[idx]) / d[idx]) % 6
    idx = m & (mx == G)
    h[idx] = ((B[idx] - R[idx]) / d[idx]) + 2
    idx = m & (mx == B)
    h[idx] = ((R[idx] - G[idx]) / d[idx]) + 4
    h = h / 6.0
    s = np.where(mx > _EPS, d / np.maximum(mx, _EPS), 0.0)
    return h, s, mx


# Diccionario nombre -> (función, descripción)
def _defs():
    return {
        "R": (lambda R, G, B: R, "Canal rojo"),
        "G": (lambda R, G, B: G, "Canal verde"),
        "B": (lambda R, G, B: B, "Canal azul (separa hoja de fondos claros o azules)"),
        "NR": (lambda R, G, B: _div(R, R + G + B), "Rojo normalizado"),
        "NG": (lambda R, G, B: _div(G, R + G + B), "Verde normalizado"),
        "NB": (lambda R, G, B: _div(B, R + G + B), "Azul normalizado"),
        "GB": (lambda R, G, B: _div(G, B), "Razón verde/azul"),
        "RB": (lambda R, G, B: _div(R, B), "Razón rojo/azul"),
        "GR": (lambda R, G, B: _div(G, R), "Razón verde/rojo"),
        "BI": (lambda R, G, B: np.sqrt((R**2 + G**2 + B**2) / 3), "Índice de brillo"),
        "BIM": (lambda R, G, B: np.sqrt((2 * R + 2 * G + 2 * B) / 3), "Brillo modificado"),
        "SCI": (lambda R, G, B: _div(R - G, R + G), "Índice de color del suelo"),
        "GLI": (lambda R, G, B: _div(2 * G - R - B, 2 * G + R + B), "Índice de hoja verde (pliman: index_dh por defecto)"),
        "HI": (lambda R, G, B: _div(2 * R - G - B, G - B), "Índice de tono primario"),
        "NGRDI": (lambda R, G, B: _div(G - R, G + R), "Diferencia normalizada verde-rojo"),
        "SI": (lambda R, G, B: _div(R - B, R + B), "Índice de saturación espectral"),
        "VARI": (lambda R, G, B: _div(G - R, G + R - B), "Índice visible resistente a la atmósfera"),
        "HUE": (lambda R, G, B: np.arctan(_div(2 * (B - G - R), 30.5 * (G - B))), "Tono (definición pliman)"),
        "MGVRI": (lambda R, G, B: _div(G**2 - R**2, G**2 + R**2), "Índice verde-rojo modificado"),
        "GLAI": (lambda R, G, B: _div(25 * (G - R), G + R - B) + 1.25, "Índice de área foliar verde"),
        "CI": (lambda R, G, B: _div(R - B, R), "Índice de coloración"),
        "SHP": (lambda R, G, B: _div(2 * (R - G - B), G - B), "Forma del tono"),
        "EXG": (lambda R, G, B: 2 * G - R - B, "Exceso de verde"),
        "EXR": (lambda R, G, B: 1.4 * R - G, "Exceso de rojo"),
        "H": (lambda R, G, B: _hsv(R, G, B)[0], "Tono HSV (0-1)"),
        "S": (lambda R, G, B: _hsv(R, G, B)[1], "Saturación HSV (útil para colonias blancas de oídio)"),
        "V": (lambda R, G, B: _hsv(R, G, B)[2], "Valor/brillo HSV"),
        "L": (lambda R, G, B: 0.299 * R + 0.587 * G + 0.114 * B, "Luminancia"),
    }


INDICES_DISPONIBLES = {k: v[1] for k, v in _defs().items()}

_PERMITIDO = re.compile(r"^[RGB0-9\.\+\-\*/\(\)\s\^]+$")


def calcular_indice(img: np.ndarray, indice: str) -> np.ndarray:
    """Calcula un índice RGB con nombre o una expresión personalizada.

    Parámetros
    ----------
    img : arreglo (alto, ancho, 3) en [0, 1] o [0, 255].
    indice : nombre (ver ``INDICES_DISPONIBLES``) o expresión con R, G, B,
        por ejemplo ``"(G-R)/(G+R)"``.
    """
    R, G, B = _canales(img)
    defs = _defs()
    clave = indice.strip().upper()
    if clave in defs:
        out = defs[clave][0](R, G, B)
    else:
        expr = indice.strip()
        if not _PERMITIDO.match(expr):
            raise ValueError(
                f"Índice '{indice}' no reconocido. Use uno de {sorted(defs)} "
                "o una expresión con R, G, B y operadores + - * / ^ ( )."
            )
        expr = expr.replace("^", "**")
        with np.errstate(divide="ignore", invalid="ignore"):
            out = eval(expr, {"__builtins__": {}}, {"R": R, "G": G, "B": B})  # noqa: S307
        out = np.asarray(out, dtype=np.float64)
    out = np.nan_to_num(out, nan=0.0, posinf=0.0, neginf=0.0)
    return out
