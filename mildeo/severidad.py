"""
Medición de severidad (% de área foliar sintomática), equivalente a
``pliman::measure_disease()`` y ``pliman::measure_disease_byl()``.

    severidad (%) = píxeles con síntoma / píxeles de hoja (sano + síntoma) × 100
"""

from __future__ import annotations

import glob
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, List, Optional, Union

import numpy as np
import pandas as pd
from PIL import Image, ImageOps
from scipy import ndimage as ndi

try:  # fotos HEIC del iPhone: PIL las abre si está pillow-heif
    import pillow_heif  # type: ignore
    pillow_heif.register_heif_opener()
except Exception:  # pragma: no cover
    pass

EXTENSIONES = (".jpg", ".jpeg", ".png", ".tif", ".tiff", ".bmp", ".JPG", ".JPEG", ".PNG", ".TIF", ".TIFF", ".BMP", ".heic", ".HEIC", ".heif", ".HEIF")


def leer_imagen(ruta: Union[str, Path], max_lado: Optional[int] = 1600) -> np.ndarray:
    """Lee una foto como arreglo RGB en [0, 1].

    * Corrige la orientación EXIF (fotos de celular giradas).
    * Si ``max_lado`` no es None, reduce la imagen para que su lado mayor no
      supere ese valor. La severidad es una proporción, así que no cambia con
      la escala; sí acelera mucho el análisis de fotos de 12+ megapíxeles.
    """
    im = Image.open(ruta)
    im = ImageOps.exif_transpose(im).convert("RGB")
    if max_lado and max(im.size) > max_lado:
        f = max_lado / max(im.size)
        im = im.resize((round(im.size[0] * f), round(im.size[1] * f)), Image.Resampling.LANCZOS)
    return np.asarray(im, dtype=np.float64) / 255.0


@dataclass
class ResultadoSeveridad:
    """Resultado de una hoja analizada."""

    nombre: str
    severidad: float
    area_hoja_px: int
    area_sintoma_px: int
    n_lesiones: int
    area_media_lesion_px: float
    ruta: Optional[str] = None
    px_por_cm: Optional[float] = None
    imagen: Optional[np.ndarray] = field(default=None, repr=False)
    hoja: Optional[np.ndarray] = field(default=None, repr=False)
    sintoma: Optional[np.ndarray] = field(default=None, repr=False)
    # sólo con ModeloTresClases:
    area_clorosis_px: Optional[int] = None
    area_necrosis_px: Optional[int] = None
    clorosis: Optional[np.ndarray] = field(default=None, repr=False)
    necrosis: Optional[np.ndarray] = field(default=None, repr=False)

    @property
    def tres_clases(self) -> bool:
        return self.area_necrosis_px is not None

    @property
    def severidad_clorosis(self) -> Optional[float]:
        return 100.0 * self.area_clorosis_px / self.area_hoja_px if self.tres_clases and self.area_hoja_px else None

    @property
    def severidad_necrosis(self) -> Optional[float]:
        return 100.0 * self.area_necrosis_px / self.area_hoja_px if self.tres_clases and self.area_hoja_px else None

    @property
    def area_sana_px(self) -> int:
        return self.area_hoja_px - self.area_sintoma_px

    def a_dict(self) -> dict:
        d = {
            "imagen": self.nombre,
            "severidad": round(self.severidad, 3),
            "area_hoja_px": self.area_hoja_px,
            "area_sana_px": self.area_sana_px,
            "area_sintoma_px": self.area_sintoma_px,
            "n_lesiones": self.n_lesiones,
            "area_media_lesion_px": round(self.area_media_lesion_px, 1),
        }
        if self.tres_clases:
            d["sev_clorosis"] = round(self.severidad_clorosis, 3)
            d["sev_necrosis"] = round(self.severidad_necrosis, 3)
            d["prop_necrosis"] = round(self.area_necrosis_px / self.area_sintoma_px, 3) if self.area_sintoma_px else None
            d["area_clorosis_px"] = self.area_clorosis_px
            d["area_necrosis_px"] = self.area_necrosis_px
        if self.px_por_cm:
            c = self.px_por_cm ** 2
            d["area_hoja_cm2"] = round(self.area_hoja_px / c, 3)
            d["area_sintoma_cm2"] = round(self.area_sintoma_px / c, 3)
        if self.ruta:
            d["ruta"] = self.ruta
        return d

    def recorte(self, margen: int = 10):
        """Devuelve (imagen, hoja, síntoma) recortados al rectángulo de la hoja."""
        sl = self._caja(margen)
        return (self.imagen[sl], self.hoja[sl], self.sintoma[sl])

    def _caja(self, margen: int = 10):
        ys, xs = np.nonzero(self.hoja)
        y0, y1 = max(ys.min() - margen, 0), min(ys.max() + margen + 1, self.hoja.shape[0])
        x0, x1 = max(xs.min() - margen, 0), min(xs.max() + margen + 1, self.hoja.shape[1])
        return (slice(y0, y1), slice(x0, x1))

    def recortado(self, margen: int = 10) -> "ResultadoSeveridad":
        """Copia del resultado recortada al rectángulo de la hoja (conserva las clases)."""
        from dataclasses import replace
        sl = self._caja(margen)
        cortar = lambda a: None if a is None else a[sl]
        return replace(self, imagen=cortar(self.imagen), hoja=cortar(self.hoja), sintoma=cortar(self.sintoma),
                       clorosis=cortar(self.clorosis), necrosis=cortar(self.necrosis))

    def mostrar(self, **kw):
        from .visualizacion import mostrar_resultado
        return mostrar_resultado(self, **kw)


def _resultado(nombre, img, hoja, sint, ruta, px_por_cm, conservar, clor=None, necro=None):
    area_hoja = int(hoja.sum())
    area_sint = int(sint.sum())
    sev = 100.0 * area_sint / area_hoja if area_hoja else float("nan")
    _, n_les = ndi.label(sint)
    media = area_sint / n_les if n_les else 0.0
    return ResultadoSeveridad(
        nombre=nombre, severidad=sev, area_hoja_px=area_hoja, area_sintoma_px=area_sint,
        n_lesiones=int(n_les), area_media_lesion_px=float(media), ruta=ruta, px_por_cm=px_por_cm,
        imagen=img if conservar else None,
        hoja=hoja if conservar else None,
        sintoma=sint if conservar else None,
        area_clorosis_px=None if clor is None else int(clor.sum()),
        area_necrosis_px=None if necro is None else int(necro.sum()),
        clorosis=clor if (conservar and clor is not None) else None,
        necrosis=necro if (conservar and necro is not None) else None,
    )


def medir_severidad(
    imagen: Union[str, Path, np.ndarray],
    modelo,
    por_hoja: bool = False,
    max_lado: Optional[int] = 1600,
    px_por_cm: Optional[float] = None,
    nombre: Optional[str] = None,
    conservar_imagenes: bool = True,
) -> Union[ResultadoSeveridad, List[ResultadoSeveridad]]:
    """Mide la severidad en una imagen.

    Parámetros
    ----------
    imagen : ruta de la foto o arreglo RGB.
    modelo : ``ModeloPaletas`` o ``ModeloIndices``.
    por_hoja : si True y hay varias hojas en la foto, devuelve una lista con un
        resultado por hoja (como ``measure_disease_byl()``), ordenadas de
        arriba-izquierda a abajo-derecha.
    px_por_cm : resolución conocida (p. ej. midiendo una regla en la foto)
        para reportar áreas en cm². Debe corresponder a la imagen ya reducida.
    """
    ruta = None
    if isinstance(imagen, (str, Path)):
        ruta = str(imagen)
        nombre = nombre or Path(imagen).stem
        img = leer_imagen(imagen, max_lado=max_lado)
    else:
        img = np.asarray(imagen, dtype=np.float64)
        if img.max() > 1.0 + 1e-9:
            img = img / 255.0
        nombre = nombre or "imagen"
    clor = necro = None
    if hasattr(modelo, "segmentar_clases"):          # ModeloTresClases
        hoja, clor, necro = modelo.segmentar_clases(img)
        sint = clor | necro
    else:
        hoja, sint = modelo.segmentar(img)

    if not por_hoja:
        return _resultado(nombre, img, hoja, sint, ruta, px_por_cm, conservar_imagenes, clor, necro)

    etiquetas, n = ndi.label(hoja)
    objetos = ndi.find_objects(etiquetas)
    orden = sorted(range(n), key=lambda i: (objetos[i][0].start // 50, objetos[i][1].start))
    resultados = []
    for k, i in enumerate(orden, start=1):
        sl = objetos[i]
        h = etiquetas[sl] == (i + 1)
        resultados.append(
            _resultado(f"{nombre}_hoja{k}", img[sl], h, sint[sl] & h, ruta, px_por_cm, conservar_imagenes,
                       None if clor is None else clor[sl] & h, None if necro is None else necro[sl] & h)
        )
    return resultados


def listar_imagenes(carpeta: Union[str, Path], patron: str = "*") -> List[Path]:
    """Lista las imágenes de una carpeta cuyo nombre coincide con ``patron``.
    La comparación no distingue mayúsculas: ``"*.jpg"`` también encuentra
    ``.JPG`` y ``.jpeg`` (formatos habituales de cámaras y celulares)."""
    import fnmatch
    carpeta = Path(carpeta)
    if not carpeta.is_dir():
        return []
    patrones = {patron.lower()}
    if patron.lower().endswith(".jpg"):
        patrones.add(patron.lower()[:-4] + ".jpeg")
    rutas = [p for p in carpeta.iterdir()
             if p.is_file() and p.suffix in EXTENSIONES + (".jpeg", ".Jpg")
             and any(fnmatch.fnmatch(p.name.lower(), pt) for pt in patrones)]
    return sorted(rutas)


def medir_lote(
    imagenes: Union[str, Path, Iterable[Union[str, Path]]],
    modelo,
    patron: str = "*",
    por_hoja: bool = False,
    max_lado: Optional[int] = 1600,
    px_por_cm: Optional[float] = None,
    guardar_procesadas: Optional[Union[str, Path]] = None,
    estilo_procesada: Optional[str] = None,
    progreso: bool = True,
) -> pd.DataFrame:
    """Mide la severidad en muchas fotos y devuelve una tabla (DataFrame).

    ``imagenes`` puede ser una carpeta (se usa ``patron``) o una lista de rutas.
    Si ``guardar_procesadas`` es una carpeta, se guarda allí una imagen por hoja
    con los síntomas resaltados, para revisar visualmente la segmentación
    (paso obligatorio antes de usar los datos).
    """
    if isinstance(imagenes, (str, Path)) and Path(imagenes).is_dir():
        rutas = listar_imagenes(imagenes, patron)
    elif isinstance(imagenes, (str, Path)):
        rutas = [Path(imagenes)]
    else:
        rutas = [Path(p) for p in imagenes]
    if not rutas:
        raise FileNotFoundError(f"No se encontraron imágenes en {imagenes} con el patrón '{patron}'.")

    if guardar_procesadas:
        from .visualizacion import imagen_procesada
        guardar_procesadas = Path(guardar_procesadas)
        guardar_procesadas.mkdir(parents=True, exist_ok=True)

    iterador = rutas
    if progreso:
        try:
            from tqdm.auto import tqdm
            iterador = tqdm(rutas, desc="Analizando")
        except Exception:
            pass

    filas = []
    for ruta in iterador:
        try:
            res = medir_severidad(ruta, modelo, por_hoja=por_hoja, max_lado=max_lado,
                                  px_por_cm=px_por_cm, conservar_imagenes=bool(guardar_procesadas))
        except Exception as e:  # una foto dañada no detiene el lote
            filas.append({"imagen": Path(ruta).stem, "ruta": str(ruta), "error": str(e)})
            continue
        lista = res if isinstance(res, list) else [res]
        for r in lista:
            filas.append(r.a_dict())
            if guardar_procesadas:
                arr = imagen_procesada(r, estilo=estilo_procesada or ("clases" if r.tres_clases else "color"))
                Image.fromarray(arr).save(guardar_procesadas / f"proc_{r.nombre}.png")
    return pd.DataFrame(filas)
