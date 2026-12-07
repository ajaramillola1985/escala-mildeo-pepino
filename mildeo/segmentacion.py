"""
Modelos de segmentación de imágenes de hojas.

Se ofrecen los dos métodos de ``pliman::measure_disease()``:

1. **ModeloPaletas** (recomendado). El usuario aporta paletas de color de
   tejido sano, síntoma y fondo. Como en pliman, se ajustan dos modelos
   lineales generalizados binomiales (regresión logística) sobre los valores
   R, G, B de una muestra de píxeles de cada paleta:

   * modelo 1: fondo (0) frente a hoja = sano + síntoma (1);
   * modelo 2: sano (0) frente a síntoma (1), aplicado sólo dentro de la hoja.

   Luego se aplica un filtro de mediana para eliminar ruido, se rellenan los
   huecos de la hoja y se descartan lesiones menores que un área mínima.

2. **ModeloIndices**. Sin paletas: un índice RGB separa hoja de fondo
   (por defecto "B") y otro separa síntoma de tejido sano (por defecto "GLI"),
   usando el umbral de Otsu o un umbral fijo.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Optional, Union

import numpy as np
from scipy import ndimage as ndi
from skimage.filters import threshold_otsu
from sklearn.linear_model import LogisticRegression

from .indices import calcular_indice, _hsv

try:  # OpenCV acelera el filtro de mediana; si no está, se usa SciPy.
    import cv2  # type: ignore
except Exception:  # pragma: no cover
    cv2 = None


# ---------------------------------------------------------------------------
# utilidades
# ---------------------------------------------------------------------------

def filtro_mediana(mascara: np.ndarray, tam: int) -> np.ndarray:
    """Filtro de mediana sobre una máscara binaria (tam en píxeles; 0 = sin filtro)."""
    if not tam or tam <= 1:
        return mascara.astype(bool)
    k = int(tam) | 1  # tamaño impar
    m = mascara.astype(np.uint8) * 255
    if cv2 is not None:
        out = cv2.medianBlur(m, k)
    else:  # pragma: no cover
        out = ndi.median_filter(m, size=k)
    return out > 127


def quitar_objetos_pequenos(mascara: np.ndarray, area_min: int) -> np.ndarray:
    """Elimina objetos conectados con menos de ``area_min`` píxeles
    (independiente de la versión de scikit-image)."""
    if not area_min or area_min <= 1 or not mascara.any():
        return mascara
    etiquetas, n = ndi.label(mascara)
    areas = np.bincount(etiquetas.ravel())
    areas[0] = 0
    return (areas >= area_min)[etiquetas]


def _caracteristicas(px: np.ndarray, variables: str) -> np.ndarray:
    px = np.asarray(px, dtype=np.float64).reshape(-1, 3)
    if variables == "RGB":
        return px
    if variables == "RGB+HSV":
        h, s, v = _hsv(px[:, 0], px[:, 1], px[:, 2])
        # El tono es circular: se codifica con seno y coseno.
        return np.column_stack([px, np.sin(2 * np.pi * h), np.cos(2 * np.pi * h), s, v])
    raise ValueError("variables debe ser 'RGB' o 'RGB+HSV'")


def _muestra(px: np.ndarray, n: int, rng) -> np.ndarray:
    if len(px) > n:
        return px[rng.choice(len(px), n, replace=False)]
    return px


def _orientar_por_borde(mascara: np.ndarray) -> np.ndarray:
    """Si la máscara 'hoja' toca más el borde de la imagen que su complemento,
    se invierte (la hoja suele estar centrada y rodeada de fondo)."""
    borde = np.concatenate([mascara[0, :], mascara[-1, :], mascara[:, 0], mascara[:, -1]])
    return ~mascara if borde.mean() > 0.5 else mascara


def _limpiar_hoja(hoja: np.ndarray, rellenar: bool, frac_min_objeto: float) -> np.ndarray:
    if rellenar:
        hoja = ndi.binary_fill_holes(hoja)
    etiquetas, n = ndi.label(hoja)
    if n > 1:
        areas = ndi.sum(hoja, etiquetas, index=np.arange(1, n + 1))
        mantener = np.flatnonzero(areas >= frac_min_objeto * areas.max()) + 1
        hoja = np.isin(etiquetas, mantener)
    return hoja


# ---------------------------------------------------------------------------
# modelo de paletas
# ---------------------------------------------------------------------------

@dataclass
class ModeloPaletas:
    """Segmentación por paletas de color (método de pliman con GLM binomial).

    Parámetros
    ----------
    sano, sintoma : arreglos (n, 3) con píxeles RGB en [0, 1] de cada clase.
    fondo : arreglo (n, 3) o None. Si es None, toda la imagen se considera hoja
        (útil cuando la foto ya está recortada a la hoja).
    n_muestra : píxeles muestreados por paleta para ajustar el modelo
        (pliman: ``nsample = 3000``).
    filtro : tamaño del filtro de mediana en píxeles (pliman: ``filter``).
    area_min_lesion : las lesiones con menos píxeles se descartan como ruido.
    frac_min_hoja : objetos 'hoja' menores que esta fracción del mayor se
        descartan (polvo, restos).
    variables : "RGB" (igual que pliman) o "RGB+HSV" (más robusto ante sombras).
    """

    sano: np.ndarray
    sintoma: np.ndarray
    fondo: Optional[np.ndarray] = None
    n_muestra: int = 3000
    filtro: int = 5
    area_min_lesion: int = 20
    frac_min_hoja: float = 0.05
    rellenar_hoja: bool = True
    variables: str = "RGB"
    semilla: int = 123
    _m_fondo: Optional[LogisticRegression] = field(default=None, repr=False)
    _m_sintoma: Optional[LogisticRegression] = field(default=None, repr=False)

    def __post_init__(self):
        self.ajustar()

    # -- ajuste ------------------------------------------------------------
    def ajustar(self):
        rng = np.random.default_rng(self.semilla)
        sano = _muestra(np.asarray(self.sano, float), self.n_muestra, rng)
        sint = _muestra(np.asarray(self.sintoma, float), self.n_muestra, rng)
        if self.fondo is not None:
            fondo = _muestra(np.asarray(self.fondo, float), self.n_muestra, rng)
            X = _caracteristicas(np.vstack([fondo, sano, sint]), self.variables)
            y = np.r_[np.zeros(len(fondo)), np.ones(len(sano) + len(sint))]
            self._m_fondo = LogisticRegression(C=1e4, max_iter=5000).fit(X, y)
        X = _caracteristicas(np.vstack([sano, sint]), self.variables)
        y = np.r_[np.zeros(len(sano)), np.ones(len(sint))]
        self._m_sintoma = LogisticRegression(C=1e4, max_iter=5000).fit(X, y)
        return self

    def precision_entrenamiento(self) -> dict:
        """Exactitud de clasificación sobre las propias paletas (control rápido).
        Valores < 0.95 indican paletas que se solapan en color."""
        out = {}
        Xs = _caracteristicas(np.vstack([self.sano, self.sintoma]), self.variables)
        ys = np.r_[np.zeros(len(self.sano)), np.ones(len(self.sintoma))]
        out["sano_vs_sintoma"] = float(self._m_sintoma.score(Xs, ys))
        if self._m_fondo is not None:
            Xf = _caracteristicas(np.vstack([self.fondo, self.sano, self.sintoma]), self.variables)
            yf = np.r_[np.zeros(len(self.fondo)), np.ones(len(self.sano) + len(self.sintoma))]
            out["fondo_vs_hoja"] = float(self._m_fondo.score(Xf, yf))
        return out

    # -- predicción --------------------------------------------------------
    def probabilidades(self, img: np.ndarray):
        """Probabilidad de 'hoja' y de 'síntoma' para cada píxel (sin filtros).
        Útil para ver dónde duda el modelo (ver ``mapa_incertidumbre``)."""
        alto, ancho = img.shape[:2]
        X = _caracteristicas(img[..., :3].reshape(-1, 3), self.variables)
        if self._m_fondo is not None:
            p_hoja = self._m_fondo.predict_proba(X)[:, 1].reshape(alto, ancho)
        else:
            p_hoja = np.ones((alto, ancho))
        p_sint = self._m_sintoma.predict_proba(X)[:, 1].reshape(alto, ancho)
        return p_hoja, p_sint

    def segmentar(self, img: np.ndarray):
        """Devuelve (mascara_hoja, mascara_sintoma) como arreglos booleanos."""
        alto, ancho = img.shape[:2]
        X = _caracteristicas(img[..., :3].reshape(-1, 3), self.variables)
        if self._m_fondo is not None:
            hoja = (self._m_fondo.predict_proba(X)[:, 1] > 0.5).reshape(alto, ancho)
            hoja = filtro_mediana(hoja, self.filtro)
            hoja = _limpiar_hoja(hoja, self.rellenar_hoja, self.frac_min_hoja)
        else:
            hoja = np.ones((alto, ancho), dtype=bool)
        sint = (self._m_sintoma.predict_proba(X)[:, 1] > 0.5).reshape(alto, ancho)
        sint = filtro_mediana(sint, self.filtro) & hoja
        sint = quitar_objetos_pequenos(sint, self.area_min_lesion)
        return hoja, sint

    # -- persistencia ------------------------------------------------------
    def guardar(self, ruta: Union[str, Path]) -> Path:
        """Guarda las paletas y parámetros en un archivo .npz reutilizable."""
        ruta = Path(ruta).with_suffix(".npz")
        ruta.parent.mkdir(parents=True, exist_ok=True)
        params = {k: v for k, v in asdict(self).items()
                  if k not in ("sano", "sintoma", "fondo", "_m_fondo", "_m_sintoma")}
        np.savez_compressed(
            ruta, tipo="paletas", params=json.dumps(params),
            sano=self.sano, sintoma=self.sintoma,
            fondo=self.fondo if self.fondo is not None else np.empty((0, 3)),
        )
        return ruta


# ---------------------------------------------------------------------------
# modelo de índices
# ---------------------------------------------------------------------------

@dataclass
class ModeloIndices:
    """Segmentación por índices RGB y umbral (método sin paletas de pliman).

    Parámetros
    ----------
    indice_hoja : índice para separar hoja del fondo (pliman ``index_lb``).
        Use None si la imagen ya es sólo la hoja.
    indice_sintoma : índice para separar síntoma de tejido sano
        (pliman ``index_dh``, por defecto "GLI").
    umbral_hoja, umbral_sintoma : "otsu" o un número fijo.
    hoja_mayor : True si la hoja tiene valores del índice MAYORES que el fondo;
        False si menores; "auto" decide por el borde de la imagen.
    sintoma_menor : True si el síntoma tiene valores MENORES que el tejido sano
        (cierto para GLI/NGRDI en mildeo velloso: la clorosis y necrosis bajan
        el verdor). Para colonias blancas de oídio con el índice "S"
        (saturación), también es True.
    """

    indice_hoja: Optional[str] = "B"
    indice_sintoma: str = "GLI"
    umbral_hoja: Union[str, float] = "otsu"
    umbral_sintoma: Union[str, float] = "otsu"
    hoja_mayor: Union[bool, str] = "auto"
    sintoma_menor: bool = True
    filtro: int = 5
    area_min_lesion: int = 20
    frac_min_hoja: float = 0.05
    rellenar_hoja: bool = True
    ultimo_umbral: dict = field(default_factory=dict, repr=False)

    def segmentar(self, img: np.ndarray):
        alto, ancho = img.shape[:2]
        if self.indice_hoja:
            ind = calcular_indice(img, self.indice_hoja)
            t = threshold_otsu(ind) if self.umbral_hoja == "otsu" else float(self.umbral_hoja)
            self.ultimo_umbral["hoja"] = float(t)
            hoja = ind > t
            if self.hoja_mayor == "auto":
                hoja = _orientar_por_borde(hoja)
            elif self.hoja_mayor is False:
                hoja = ~hoja
            hoja = filtro_mediana(hoja, self.filtro)
            hoja = _limpiar_hoja(hoja, self.rellenar_hoja, self.frac_min_hoja)
        else:
            hoja = np.ones((alto, ancho), dtype=bool)
        ind = calcular_indice(img, self.indice_sintoma)
        valores = ind[hoja]
        t = threshold_otsu(valores) if self.umbral_sintoma == "otsu" else float(self.umbral_sintoma)
        self.ultimo_umbral["sintoma"] = float(t)
        sint = (ind < t) if self.sintoma_menor else (ind > t)
        sint = filtro_mediana(sint, self.filtro) & hoja
        sint = quitar_objetos_pequenos(sint, self.area_min_lesion)
        return hoja, sint

    def guardar(self, ruta: Union[str, Path]) -> Path:
        ruta = Path(ruta).with_suffix(".npz")
        ruta.parent.mkdir(parents=True, exist_ok=True)
        params = {k: v for k, v in asdict(self).items() if k != "ultimo_umbral"}
        np.savez_compressed(ruta, tipo="indices", params=json.dumps(params))
        return ruta


def cargar_modelo(ruta: Union[str, Path]):
    """Carga un modelo guardado con ``.guardar()``."""
    d = np.load(Path(ruta), allow_pickle=False)
    params = json.loads(str(d["params"]))
    if str(d["tipo"]) == "paletas":
        fondo = d["fondo"] if d["fondo"].size else None
        return ModeloPaletas(sano=d["sano"], sintoma=d["sintoma"], fondo=fondo, **params)
    if str(d["tipo"]) == "tres_clases":
        fondo = d["fondo"] if d["fondo"].size else None
        return ModeloTresClases(sano=d["sano"], clorosis=d["clorosis"], necrosis=d["necrosis"], fondo=fondo, **params)
    return ModeloIndices(**params)


# ---------------------------------------------------------------------------
# modelo de tres clases de tejido (sano, clorosis, necrosis)
# ---------------------------------------------------------------------------

@dataclass
class ModeloTresClases:
    """Segmentación con tres clases de tejido: sano, clorosis y necrosis.

    Extiende el método de paletas de pliman:

    * modelo 1 (igual que ``ModeloPaletas``): fondo frente a hoja, regresión
      logística binomial sobre R, G, B;
    * modelo 2: regresión logística **multinomial** con tres clases de tejido
      (sano, clorosis, necrosis), aplicada sólo dentro de la hoja.

    Post-procesamiento: filtro de mediana sobre el área sintomática total
    (clorosis + necrosis) y, aparte, sobre la necrosis; se descartan lesiones
    menores que ``area_min_lesion``. Así la clorosis es el área sintomática
    que no es necrótica, y las tres clases suman la hoja completa.

    ``segmentar()`` devuelve (hoja, síntoma total), de modo que el modelo
    funciona con todas las funciones del paquete; ``segmentar_clases()``
    devuelve además las máscaras de clorosis y necrosis.

    Equivalente en R/pliman (ver ``R/escala_tres_clases_pliman.R``): dos
    corridas de ``measure_disease()``: síntoma = clorosis + necrosis (severidad
    total) y síntoma = necrosis con sano = sano + clorosis (severidad
    necrótica); la clorótica es la diferencia.
    """

    sano: np.ndarray
    clorosis: np.ndarray
    necrosis: np.ndarray
    fondo: Optional[np.ndarray] = None
    n_muestra: int = 3000
    filtro: int = 5
    area_min_lesion: int = 20
    frac_min_hoja: float = 0.05
    rellenar_hoja: bool = True
    variables: str = "RGB"
    semilla: int = 123
    _m_fondo: Optional[LogisticRegression] = field(default=None, repr=False)
    _m_tejido: Optional[LogisticRegression] = field(default=None, repr=False)

    CLASES_TEJIDO = ("sano", "clorosis", "necrosis")

    def __post_init__(self):
        self.ajustar()

    def ajustar(self):
        rng = np.random.default_rng(self.semilla)
        pals = [_muestra(np.asarray(p, float), self.n_muestra, rng) for p in (self.sano, self.clorosis, self.necrosis)]
        if self.fondo is not None:
            fondo = _muestra(np.asarray(self.fondo, float), self.n_muestra, rng)
            X = _caracteristicas(np.vstack([fondo] + pals), self.variables)
            y = np.r_[np.zeros(len(fondo)), np.ones(sum(len(p) for p in pals))]
            self._m_fondo = LogisticRegression(C=1e4, max_iter=5000).fit(X, y)
        X = _caracteristicas(np.vstack(pals), self.variables)
        y = np.concatenate([np.full(len(p), i) for i, p in enumerate(pals)])
        self._m_tejido = LogisticRegression(C=1e4, max_iter=5000).fit(X, y)
        return self

    def precision_entrenamiento(self) -> dict:
        X = _caracteristicas(np.vstack([self.sano, self.clorosis, self.necrosis]), self.variables)
        y = np.concatenate([np.full(len(p), i) for i, p in enumerate((self.sano, self.clorosis, self.necrosis))])
        out = {"tejido_3_clases": float(self._m_tejido.score(X, y))}
        if self._m_fondo is not None:
            Xf = _caracteristicas(np.vstack([self.fondo, self.sano, self.clorosis, self.necrosis]), self.variables)
            yf = np.r_[np.zeros(len(self.fondo)), np.ones(len(X))]
            out["fondo_vs_hoja"] = float(self._m_fondo.score(Xf, yf))
        return out

    def probabilidades(self, img: np.ndarray):
        """(p_hoja, p_síntoma) con p_síntoma = p_clorosis + p_necrosis."""
        alto, ancho = img.shape[:2]
        X = _caracteristicas(img[..., :3].reshape(-1, 3), self.variables)
        p_hoja = (self._m_fondo.predict_proba(X)[:, 1].reshape(alto, ancho)
                  if self._m_fondo is not None else np.ones((alto, ancho)))
        p = self._m_tejido.predict_proba(X)
        return p_hoja, (1 - p[:, 0]).reshape(alto, ancho)

    def segmentar_clases(self, img: np.ndarray):
        """Devuelve (hoja, clorosis, necrosis) como máscaras booleanas."""
        alto, ancho = img.shape[:2]
        X = _caracteristicas(img[..., :3].reshape(-1, 3), self.variables)
        if self._m_fondo is not None:
            hoja = (self._m_fondo.predict_proba(X)[:, 1] > 0.5).reshape(alto, ancho)
            hoja = filtro_mediana(hoja, self.filtro)
            hoja = _limpiar_hoja(hoja, self.rellenar_hoja, self.frac_min_hoja)
        else:
            hoja = np.ones((alto, ancho), dtype=bool)
        clase = self._m_tejido.predict(X).reshape(alto, ancho)
        sint = filtro_mediana(clase > 0, self.filtro) & hoja
        sint = quitar_objetos_pequenos(sint, self.area_min_lesion)
        necro = filtro_mediana(clase == 2, self.filtro) & sint
        clor = sint & ~necro
        return hoja, clor, necro

    def segmentar(self, img: np.ndarray):
        hoja, clor, necro = self.segmentar_clases(img)
        return hoja, clor | necro

    def guardar(self, ruta: Union[str, Path]) -> Path:
        ruta = Path(ruta).with_suffix(".npz")
        ruta.parent.mkdir(parents=True, exist_ok=True)
        params = {k: v for k, v in asdict(self).items()
                  if k not in ("sano", "clorosis", "necrosis", "fondo", "_m_fondo", "_m_tejido")}
        np.savez_compressed(ruta, tipo="tres_clases", params=json.dumps(params),
                            sano=self.sano, clorosis=self.clorosis, necrosis=self.necrosis,
                            fondo=self.fondo if self.fondo is not None else np.empty((0, 3)))
        return ruta
