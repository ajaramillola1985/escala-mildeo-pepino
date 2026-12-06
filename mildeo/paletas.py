"""
Paletas de color: muestras de píxeles de cada clase (tejido sano, síntoma, fondo).

En pliman, una paleta es simplemente una imagen pequeña que contiene sólo
píxeles de una clase (por ejemplo, recortes de tejido sano). Aquí una paleta
se representa como un arreglo (n_píxeles, 3) con valores RGB en [0, 1].

Las paletas se pueden:
* leer de archivos de imagen recortados con cualquier editor (como en pliman);
* extraer de rectángulos ("cajas") marcados sobre una foto;
* extraer de una máscara binaria.

``guardar_paleta`` escribe la paleta como imagen PNG cuadrada, de modo que la
misma paleta puede usarse en R con ``pliman::image_import()``.
"""

from __future__ import annotations

from pathlib import Path
from typing import Iterable, Sequence

import numpy as np
from PIL import Image


def _a_float(img: np.ndarray) -> np.ndarray:
    img = np.asarray(img)
    if img.dtype == np.uint8:
        return img.astype(np.float64) / 255.0
    img = img.astype(np.float64)
    return img / 255.0 if img.max() > 1.0 + 1e-9 else img


def leer_paleta(rutas: str | Path | Sequence[str | Path], descartar_blanco: bool = True) -> np.ndarray:
    """Lee una o varias imágenes de paleta y devuelve sus píxeles (n, 3).

    Se descartan los píxeles transparentes (PNG con canal alfa) y, si
    ``descartar_blanco`` es True, los píxeles blancos puros (relleno típico al
    recortar), igual que hace pliman.
    """
    if isinstance(rutas, (str, Path)):
        rutas = [rutas]
    bloques = []
    for ruta in rutas:
        im = Image.open(ruta)
        if im.mode in ("RGBA", "LA") or (im.mode == "P" and "transparency" in im.info):
            im = im.convert("RGBA")
            arr = np.asarray(im)
            visibles = arr[..., 3] > 0
            px = arr[..., :3][visibles]
        else:
            px = np.asarray(im.convert("RGB")).reshape(-1, 3)
        px = px.astype(np.float64) / 255.0
        if descartar_blanco:
            px = px[~np.all(px >= 0.999, axis=1)]
        bloques.append(px)
    pal = np.vstack(bloques)
    if len(pal) == 0:
        raise ValueError(f"La paleta {rutas} no contiene píxeles válidos.")
    return pal


def paleta_desde_cajas(img: np.ndarray, cajas: Iterable[Sequence[int]]) -> np.ndarray:
    """Extrae píxeles de rectángulos ``(x0, y0, x1, y1)`` en coordenadas de píxel.

    Use ``mildeo.severidad.mostrar_con_cuadricula()`` para ubicar coordenadas.
    """
    img = _a_float(img)
    bloques = []
    for (x0, y0, x1, y1) in cajas:
        x0, x1 = sorted((int(x0), int(x1)))
        y0, y1 = sorted((int(y0), int(y1)))
        bloques.append(img[y0:y1, x0:x1, :3].reshape(-1, 3))
    pal = np.vstack(bloques)
    if len(pal) == 0:
        raise ValueError("Las cajas no contienen píxeles; revise las coordenadas.")
    return pal


def paleta_desde_mascara(img: np.ndarray, mascara: np.ndarray, n_max: int | None = 20000,
                         semilla: int = 1) -> np.ndarray:
    """Extrae píxeles de ``img`` donde ``mascara`` es verdadera (submuestreo opcional)."""
    img = _a_float(img)
    px = img[..., :3][np.asarray(mascara, dtype=bool)]
    if n_max is not None and len(px) > n_max:
        rng = np.random.default_rng(semilla)
        px = px[rng.choice(len(px), n_max, replace=False)]
    return px


def guardar_paleta(pixeles: np.ndarray, ruta: str | Path) -> Path:
    """Guarda una paleta (n, 3) como imagen PNG cuadrada (compatible con pliman)."""
    pixeles = np.asarray(pixeles, dtype=np.float64)
    lado = int(np.ceil(np.sqrt(len(pixeles))))
    relleno = lado * lado - len(pixeles)
    if relleno:
        # Se rellena repitiendo píxeles de la propia paleta (no con blanco),
        # para no introducir colores ajenos a la clase.
        extra = pixeles[np.arange(relleno) % len(pixeles)]
        pixeles = np.vstack([pixeles, extra])
    arr = (np.clip(pixeles, 0, 1).reshape(lado, lado, 3) * 255).round().astype(np.uint8)
    ruta = Path(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(arr).save(ruta)
    return ruta
