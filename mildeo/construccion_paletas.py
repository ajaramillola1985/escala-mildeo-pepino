"""
Construcción, limpieza y diagnóstico de paletas de color.

La calidad de la medición depende, ante todo, de las paletas. Este módulo
ofrece herramientas para construirlas de forma ordenada y verificable:

* ``elegir_fotos_referencia`` — escoge fotos que cubren la variación de luz
  y de severidad del lote, de donde se tomarán las muestras.
* ``agrupar_colores`` — agrupa los colores de una foto (k-medias en espacio
  CIE-Lab) para asignar grupos completos a cada clase con un clic de código,
  sin tener que recortar a mano.
* ``ColectorPaletas`` — acumula muestras de muchas fotos (y de varias
  personas), registra su origen y produce paletas balanceadas: ninguna foto
  domina la paleta (Olivoto et al., 2022, mostraron que las paletas
  compuestas funcionan mejor que las individuales).
* ``filtrar_paleta`` — retira reflejos y sombras por brillo/saturación.
* ``mostrar_paletas`` — muestrario visual de cada paleta.
* ``diagnostico_paletas`` — exactitud con validación cruzada, matriz de
  confusión y gráficos de solapamiento de colores entre clases.
* ``mapa_incertidumbre`` — muestra en una foto los píxeles que el modelo
  clasifica con duda (probabilidad cercana a 0.5): ahí faltan muestras.
"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Union

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from scipy import ndimage as ndi

from .indices import _hsv, calcular_indice
from .paletas import guardar_paleta, leer_paleta, _a_float

CLASES = ("sano", "sintoma", "fondo", "clorosis", "necrosis")
COLOR_CLASE = {"sano": "tab:green", "sintoma": "tab:orange", "fondo": "tab:blue", "descartar": "tab:gray",
               "clorosis": "goldenrod", "necrosis": "tab:purple"}


# ---------------------------------------------------------------------------
# 1. elegir fotos de referencia
# ---------------------------------------------------------------------------

def elegir_fotos_referencia(fotos: Sequence[Union[str, Path]], n: int = 6, semilla: int = 1) -> List[Path]:
    """Elige ``n`` fotos que cubren la variación del lote.

    Se calculan, en miniaturas, el brillo medio y la proporción de píxeles no
    verdes (aproximación grosera de la severidad); luego se toman fotos
    repartidas a lo largo de ambos gradientes. Revise la selección y cámbiela
    si hace falta: el objetivo es que las paletas incluyan fotos claras y
    oscuras, con poco y con mucho síntoma.
    """
    from PIL import Image, ImageOps
    fotos = [Path(f) for f in fotos]
    if len(fotos) <= n:
        return fotos
    filas = []
    for f in fotos:
        im = ImageOps.exif_transpose(Image.open(f)).convert("RGB")
        im.thumbnail((160, 160))
        a = np.asarray(im, dtype=float) / 255
        gli = calcular_indice(a, "GLI")
        brillo = a.mean()
        no_verde = float((gli < 0.05).mean())
        filas.append((f, brillo, no_verde))
    t = pd.DataFrame(filas, columns=["foto", "brillo", "no_verde"])
    t["rb"] = t["brillo"].rank(pct=True)
    t["rn"] = t["no_verde"].rank(pct=True)
    rng = np.random.default_rng(semilla)
    elegidas = []
    # mitad de las fotos a lo largo del gradiente de "síntoma", mitad del de brillo
    for col, m in (("rn", int(np.ceil(n / 2))), ("rb", n // 2)):
        for q in np.linspace(0.02, 0.98, m):
            resto = t[~t["foto"].isin(elegidas)]
            elegidas.append(resto.iloc[(resto[col] - q).abs().argsort().iloc[0]]["foto"])
    rng.shuffle(elegidas)
    return elegidas


# ---------------------------------------------------------------------------
# 2. agrupamiento de colores (k-medias)
# ---------------------------------------------------------------------------

class Agrupamiento:
    """Resultado de ``agrupar_colores``: un mapa de grupos de color de la foto."""

    def __init__(self, img, etiquetas, centros_rgb, nombre="", k_hoja=None):
        self.img = img
        # grupos con número >= k_hoja salieron de la región de fondo aproximada
        self.k_hoja = k_hoja if k_hoja is not None else len(centros_rgb)
        self.etiquetas = etiquetas
        self.centros = centros_rgb
        self.k = len(centros_rgb)
        self.nombre = nombre
        self.proporcion = np.bincount(etiquetas.ravel(), minlength=self.k) / etiquetas.size

    def tabla(self) -> pd.DataFrame:
        """Color medio de cada grupo, índices útiles y clase sugerida."""
        R, G, B = self.centros[:, 0], self.centros[:, 1], self.centros[:, 2]
        h, s, v = _hsv(R, G, B)
        gli = calcular_indice(self.centros[None, :, :], "GLI")[0]
        return pd.DataFrame({
            "grupo": np.arange(self.k), "porcentaje": (100 * self.proporcion).round(1),
            "R": (R * 255).round().astype(int), "G": (G * 255).round().astype(int), "B": (B * 255).round().astype(int),
            "tono": (h * 360).round().astype(int), "saturacion": s.round(2), "brillo": v.round(2),
            "GLI": gli.round(3),
        })

    def sugerir_asignacion(self, fondo: str = "azul", enfermedad: str = "velloso",
                           tres_clases: bool = False, brillo_necrosis: float = 0.55) -> Dict[str, List[int]]:
        """Propone qué grupos son sano, síntoma, fondo o "descartar" (¡revísela siempre!).

        "descartar" agrupa colores de transición (borde entre hoja y fondo) que
        no deben entrar en ninguna paleta.

        Reglas simples: el fondo azul tiene B dominante; el negro, brillo muy
        bajo; el blanco, brillo alto y saturación baja. El tejido sano es verde
        (GLI alto). Lo demás es síntoma: amarillo/café en mildeo velloso, o
        blanco grisáceo en oídio.

        Con ``tres_clases=True`` (mildeo velloso) el síntoma se divide en
        **clorosis** (amarillo, brillo ≥ ``brillo_necrosis``) y **necrosis**
        (café, más oscuro). Los grupos intermedios (amarillo pardo) son los que
        más conviene revisar a mano.
        """
        t = self.tabla()
        claves = ("sano", "clorosis", "necrosis", "fondo") if tres_clases else ("sano", "sintoma", "fondo")
        asign = {c: [] for c in claves}
        asign["descartar"] = []
        for _, f in t.iterrows():
            R, G, B, v, s, gli = f.R / 255, f.G / 255, f.B / 255, f.brillo, f.saturacion, f.GLI
            fondo_azul = B > G and B > R
            es_fondo = ((fondo == "azul" and fondo_azul and gli < -0.05) or (fondo == "negro" and v < 0.12)
                        or (fondo == "blanco" and v > 0.85 and s < 0.12))
            if f.grupo >= self.k_hoja:
                # grupo de la región de fondo: sólo puede ser fondo o descartarse.
                # Una tela azul clara puede tener GLI ≈ 0: basta con que el azul domine y no sea sombra.
                if fondo == "azul" and fondo_azul and v >= 0.5:
                    es_fondo = True
                asign["fondo" if es_fondo else "descartar"].append(int(f.grupo))
                continue
            tono = f.tono
            verde = G >= R and G >= B * 0.95 and 75 <= tono <= 180
            if fondo == "azul" and fondo_azul and gli < -0.05:
                clase = "fondo"
            elif fondo == "azul" and fondo_azul:
                clase = "descartar"          # mezcla de borde hoja/tela azul
            elif fondo == "negro" and v < 0.12:
                clase = "fondo"
            elif fondo == "negro" and v < 0.2:
                clase = "descartar"
            elif fondo == "blanco" and v > 0.85 and s < 0.12:
                clase = "fondo"
            elif fondo == "azul" and B > R and gli < 0.25 and not verde:
                clase = "descartar"          # verde azulado: mezcla del borde con la tela
            elif fondo == "azul" and B > R and gli < 0.25 and f.porcentaje < 2:
                clase = "descartar"          # grupo pequeño verde azulado: borde hoja/tela
            elif verde and v > 0.65 and s < 0.15:
                clase = "descartar"          # gris claro: reflejo
            elif (gli > 0.12 and G >= R) or verde:
                clase = "sano"               # verde, también el verde grisáceo de fotos con luz azulada
            elif enfermedad != "polvoso" and 65 <= tono < 75:
                clase = "descartar"          # verde amarillento: transición entre lesión y tejido sano
            elif enfermedad == "polvoso" and s < 0.35 and v > 0.45:
                clase = "sintoma"
            elif enfermedad == "polvoso":
                clase = "sano" if G >= R else "descartar"
            else:
                clase = "sintoma"
            if tres_clases and clase == "sintoma":
                clase = "necrosis" if v < brillo_necrosis else "clorosis"
            asign[clase].append(int(f.grupo))
        return asign

    def mostrar(self, asignacion: Optional[Dict[str, List[int]]] = None, figsize=(15, 5.5)):
        """Foto, mapa de grupos numerados y muestrario de colores."""
        fig, axs = plt.subplots(1, 3, figsize=figsize, gridspec_kw={"width_ratios": [1, 1, 0.55]})
        axs[0].imshow(self.img)
        axs[0].set_title(self.nombre or "Foto")
        mapa = self.centros[self.etiquetas]
        axs[1].imshow(mapa)
        n_f = self.k - self.k_hoja
        axs[1].set_title(f"{self.k_hoja} grupos de hoja + {n_f} de fondo" if n_f else f"{self.k} grupos de color")
        for g in range(self.k):
            m = self.etiquetas == g
            if m.sum() < 30:
                continue
            # número del grupo en un punto interior de su región más grande
            lab, n = ndi.label(m)
            if n == 0:
                continue
            mayor = np.argmax(np.bincount(lab.ravel())[1:]) + 1
            d = ndi.distance_transform_edt(lab == mayor)
            y, x = np.unravel_index(np.argmax(d), d.shape)
            axs[1].text(x, y, str(g), color="white", fontsize=12, fontweight="bold", ha="center", va="center",
                        bbox=dict(boxstyle="circle,pad=0.2", fc="black", alpha=0.6))
        t = self.tabla()
        clase_de = {}
        if asignacion:
            for c, gs in asignacion.items():
                for g in gs:
                    clase_de[g] = c
        axs[2].set_xlim(0, 1)
        axs[2].set_ylim(self.k, 0)
        for i, f in t.iterrows():
            axs[2].add_patch(plt.Rectangle((0, i + 0.08), 0.3, 0.84, color=self.centros[i]))
            txt = f"grupo {int(f.grupo)}: {f.porcentaje:.1f} %\nGLI {f.GLI:+.2f}  brillo {f.brillo:.2f}"
            if i in clase_de:
                txt += f"\n→ {clase_de[i].upper()}"
            axs[2].text(0.35, i + 0.5, txt, va="center", fontsize=8.5,
                        color=COLOR_CLASE.get(clase_de.get(i), "black"))
        for a in axs:
            a.axis("off")
        fig.tight_layout()
        return fig

    def paletas(self, asignacion: Dict[str, List[int]], erosion: int = 2, n_max: Optional[int] = 15000,
                semilla: int = 1) -> Dict[str, np.ndarray]:
        """Extrae los píxeles de cada clase según la asignación de grupos.

        ``erosion`` retira ``n`` píxeles del borde de cada región, para no
        incluir píxeles de transición entre clases (halos, bordes borrosos).
        """
        rng = np.random.default_rng(semilla)
        salida = {}
        for clase, grupos in asignacion.items():
            if clase not in CLASES or not grupos:   # "descartar" no entra en ninguna paleta
                continue
            m = np.isin(self.etiquetas, list(grupos))
            if erosion:
                m = ndi.binary_erosion(m, iterations=int(erosion))
            px = self.img[m]
            if n_max and len(px) > n_max:
                px = px[rng.choice(len(px), n_max, replace=False)]
            salida[clase] = px
        return salida


def agrupar_colores(imagen: Union[str, Path, np.ndarray], k: int = 8, separar_fondo: bool = True,
                    k_fondo: int = 2, indice_fondo: str = "B", max_lado: int = 700,
                    semilla: int = 1, nombre: str = "") -> Agrupamiento:
    """Agrupa los colores de una foto (k-medias en el espacio CIE-Lab).

    Con ``separar_fondo=True`` (recomendado) primero se separa de forma
    aproximada la hoja del fondo con el índice ``indice_fondo`` y el umbral de
    Otsu; luego se forman ``k`` grupos sólo con los píxeles de la hoja y
    ``k_fondo`` grupos con los del fondo. Así el fondo, que suele ocupar la
    mayor parte de la foto, no "consume" grupos y las lesiones pequeñas
    quedan en grupos propios.

    Numeración: grupos de hoja 0…k-1 (ordenados por tono) y de fondo
    k…k+k_fondo-1. Si un grupo mezcla tejido sano con síntoma, aumente ``k``.
    """
    from sklearn.cluster import KMeans
    from skimage.color import rgb2lab
    from .severidad import leer_imagen
    from .segmentacion import ModeloIndices

    if isinstance(imagen, (str, Path)):
        nombre = nombre or Path(imagen).stem
        img = leer_imagen(imagen, max_lado=max_lado)
    else:
        img = _a_float(imagen)[..., :3]
    lab = rgb2lab(img).reshape(-1, 3)
    plano = img.reshape(-1, 3)

    rng = np.random.default_rng(semilla)

    def kmedias(idx, kk, desplazamiento):
        # k-medias completo sobre una submuestra (aísla mejor colores raros,
        # como lesiones iniciales) y luego se asigna cada píxel al centro más cercano
        sub = idx if len(idx) <= 40000 else rng.choice(idx, 40000, replace=False)
        km = KMeans(n_clusters=kk, random_state=semilla, n_init=4).fit(lab[sub])
        etq = km.predict(lab[idx])
        centros = np.array([plano[idx][etq == g].mean(axis=0) if np.any(etq == g) else np.zeros(3)
                            for g in range(kk)])
        orden = np.argsort(_hsv(centros[:, 0], centros[:, 1], centros[:, 2])[0])
        remap = np.empty(kk, int)
        remap[orden] = np.arange(kk)
        return remap[etq] + desplazamiento, centros[orden]

    etiquetas = np.zeros(len(plano), int)
    if separar_fondo:
        hoja, _ = ModeloIndices(indice_hoja=indice_fondo, filtro=5).segmentar(img)
        hoja = hoja.ravel()
        if hoja.sum() < kk_min(k) or (~hoja).sum() < kk_min(k_fondo):
            separar_fondo = False
    if separar_fondo:
        et_h, c_h = kmedias(np.flatnonzero(hoja), k, 0)
        et_f, c_f = kmedias(np.flatnonzero(~hoja), k_fondo, k)
        etiquetas[hoja] = et_h
        etiquetas[~hoja] = et_f
        centros = np.vstack([c_h, c_f])
    else:
        etiquetas, centros = kmedias(np.arange(len(plano)), k, 0)
    return Agrupamiento(img, etiquetas.reshape(img.shape[:2]), centros, nombre,
                        k_hoja=k if separar_fondo else None)


def kk_min(k):
    return max(10 * k, 50)


# ---------------------------------------------------------------------------
# 3. colector de muestras de muchas fotos
# ---------------------------------------------------------------------------

class ColectorPaletas:
    """Acumula muestras de píxeles por clase, con registro de su origen.

    Ejemplo::

        col = ColectorPaletas(definicion_sintoma="clorosis + necrosis")
        col.agregar("sano", pixeles, origen="foto_012", persona="Ana")
        ...
        pal = col.paletas()            # balanceadas por foto
        col.guardar("paletas/")        # PNG compatibles con pliman + registro
    """

    def __init__(self, definicion_sintoma: str = "", enfermedad: str = "velloso"):
        self.definicion_sintoma = definicion_sintoma
        self.enfermedad = enfermedad
        self._bloques: List[dict] = []

    def agregar(self, clase: str, pixeles: np.ndarray, origen: str = "", persona: str = "", metodo: str = ""):
        if clase not in CLASES:
            raise ValueError(f"clase debe ser una de {CLASES}")
        px = np.asarray(pixeles, dtype=float).reshape(-1, 3)
        if len(px) == 0:
            return self
        self._bloques.append({"clase": clase, "origen": str(origen), "persona": persona,
                              "metodo": metodo, "pixeles": px})
        return self

    def agregar_varias(self, paletas: Dict[str, np.ndarray], origen: str = "", persona: str = "", metodo: str = ""):
        for clase, px in paletas.items():
            self.agregar(clase, px, origen=origen, persona=persona, metodo=metodo)
        return self

    def quitar(self, origen: Optional[str] = None, clase: Optional[str] = None):
        """Elimina las muestras de una foto (y opcionalmente de una clase)."""
        self._bloques = [b for b in self._bloques
                         if not ((origen is None or b["origen"] == origen) and (clase is None or b["clase"] == clase))]
        return self

    def resumen(self) -> pd.DataFrame:
        if not self._bloques:
            return pd.DataFrame(columns=["clase", "origen", "persona", "metodo", "pixeles"])
        t = pd.DataFrame([{k: (len(v) if k == "pixeles" else v) for k, v in b.items()} for b in self._bloques])
        return t.groupby(["clase", "origen", "persona", "metodo"], as_index=False)["pixeles"].sum()

    def paletas(self, n_por_origen: Optional[int] = 3000, semilla: int = 1) -> Dict[str, np.ndarray]:
        """Une las muestras de cada clase tomando como máximo ``n_por_origen``
        píxeles de cada foto, para que todas las fotos pesen parecido."""
        rng = np.random.default_rng(semilla)
        salida = {}
        for clase in CLASES:
            por_origen: Dict[str, List[np.ndarray]] = {}
            for b in self._bloques:
                if b["clase"] == clase:
                    por_origen.setdefault(b["origen"], []).append(b["pixeles"])
            partes = []
            for _, lista in por_origen.items():
                px = np.vstack(lista)
                if n_por_origen and len(px) > n_por_origen:
                    px = px[rng.choice(len(px), n_por_origen, replace=False)]
                partes.append(px)
            if partes:
                salida[clase] = np.vstack(partes)
        return salida

    def guardar(self, carpeta: Union[str, Path], n_por_origen: Optional[int] = 3000) -> Dict[str, Path]:
        """Guarda una paleta PNG por clase y ``registro_paletas.json``.

        Con tres clases (clorosis y necrosis) guarda además ``sintoma.png``
        (clorosis + necrosis) y ``sano_y_clorosis.png``, que permiten medir en
        R/pliman la severidad total y la necrótica con dos corridas de
        ``measure_disease()``."""
        carpeta = Path(carpeta)
        carpeta.mkdir(parents=True, exist_ok=True)
        pal = self.paletas(n_por_origen=n_por_origen)
        pal = {**pal, **paletas_combinadas(pal)}
        rutas = {c: guardar_paleta(px, carpeta / f"{c}.png") for c, px in pal.items()}
        registro = {
            "fecha": date.today().isoformat(),
            "enfermedad": self.enfermedad,
            "definicion_sintoma": self.definicion_sintoma,
            "pixeles_por_clase": {c: int(len(px)) for c, px in pal.items()},
            "muestras": self.resumen().to_dict("records"),
        }
        (carpeta / "registro_paletas.json").write_text(json.dumps(registro, ensure_ascii=False, indent=2),
                                                     encoding="utf-8")
        return rutas


def paletas_combinadas(paletas: Dict[str, np.ndarray]) -> Dict[str, np.ndarray]:
    """Con paletas de clorosis y necrosis, construye ``sintoma`` (unión) y
    ``sano_y_clorosis`` para el método de dos corridas en pliman."""
    if "clorosis" in paletas and "necrosis" in paletas:
        return {"sintoma": np.vstack([paletas["clorosis"], paletas["necrosis"]]),
                "sano_y_clorosis": np.vstack([paletas["sano"], paletas["clorosis"]])}
    return {}


def leer_recortes(carpeta: Union[str, Path]) -> Dict[str, np.ndarray]:
    """Lee recortes hechos con un editor de imágenes y nombrados por clase:
    ``sano_*.png``, ``sintoma_*.png``, ``fondo_*.png`` (también .jpg)."""
    carpeta = Path(carpeta)
    salida = {}
    for clase in CLASES:
        archivos = sorted(p for p in carpeta.glob(f"{clase}*") if p.suffix.lower() in (".png", ".jpg", ".jpeg", ".tif", ".tiff"))
        if archivos:
            salida[clase] = leer_paleta(archivos)
    return salida


# ---------------------------------------------------------------------------
# 4. limpieza y visualización
# ---------------------------------------------------------------------------

def filtrar_paleta(pixeles: np.ndarray, brillo_min: Optional[float] = None, brillo_max: Optional[float] = None,
                   saturacion_min: Optional[float] = None, saturacion_max: Optional[float] = None) -> np.ndarray:
    """Retira píxeles por brillo (V de HSV, 0-1) y saturación (0-1).

    Usos típicos:
    * sano: ``brillo_max=0.9`` retira reflejos especulares;
    * síntoma de mildeo velloso: ``brillo_min=0.08`` retira sombras negras;
    * fondo: ``brillo_min=0.05`` retira pliegues muy oscuros de la tela.
    """
    px = np.asarray(pixeles, dtype=float)
    _, s, v = _hsv(px[:, 0], px[:, 1], px[:, 2])
    ok = np.ones(len(px), bool)
    if brillo_min is not None:
        ok &= v >= brillo_min
    if brillo_max is not None:
        ok &= v <= brillo_max
    if saturacion_min is not None:
        ok &= s >= saturacion_min
    if saturacion_max is not None:
        ok &= s <= saturacion_max
    return px[ok]


def muestra_paleta(pixeles: np.ndarray, lado: int = 80, semilla: int = 1) -> np.ndarray:
    """Imagen cuadrada con píxeles de la paleta ordenados por tono y brillo."""
    px = np.asarray(pixeles, dtype=float)
    n = lado * lado
    rng = np.random.default_rng(semilla)
    px = px[rng.choice(len(px), n, replace=len(px) < n)]
    h, s, v = _hsv(px[:, 0], px[:, 1], px[:, 2])
    orden = np.lexsort((v, np.round(h * 12)))
    return px[orden].reshape(lado, lado, 3)


def mostrar_paletas(paletas: Dict[str, np.ndarray], figsize=(10, 3.6)):
    """Muestrario de las paletas, con el número de píxeles de cada una."""
    orden = ("sano", "clorosis", "necrosis", "sintoma", "fondo")
    clases = [c for c in orden if c in paletas]
    if "clorosis" in paletas and "necrosis" in paletas:
        clases = [c for c in clases if c != "sintoma"]
    fig, axs = plt.subplots(1, len(clases), figsize=figsize)
    axs = np.atleast_1d(axs)
    for ax, c in zip(axs, clases):
        ax.imshow(muestra_paleta(paletas[c]))
        ax.set_title(f"{c}  (n = {len(paletas[c]):,})".replace(",", "."))
        ax.axis("off")
    fig.tight_layout()
    return fig


# ---------------------------------------------------------------------------
# 5. diagnóstico
# ---------------------------------------------------------------------------

def diagnostico_paletas(paletas: Dict[str, np.ndarray], variables: str = "RGB", n_max: int = 4000,
                        pliegues: int = 5, semilla: int = 1, graficar: bool = True):
    """Evalúa si las paletas separan bien las clases.

    * Exactitud con validación cruzada (``pliegues`` grupos) de los dos
      modelos que usa la medición: fondo vs. hoja y sano vs. síntoma.
      Valores ≥ 0.97 son buenos; < 0.95 indican colores compartidos.
    * Matriz de confusión de sano vs. síntoma (proporciones por fila).
    * Gráficos: plano R-G, plano tono-saturación y distribución del GLI.

    Devuelve (tabla, figura).
    """
    from sklearn.linear_model import LogisticRegression
    from sklearn.model_selection import StratifiedKFold, cross_val_predict
    from .segmentacion import _caracteristicas

    rng = np.random.default_rng(semilla)
    sub = {}
    for c, px in paletas.items():
        px = np.asarray(px, float)
        sub[c] = px[rng.choice(len(px), min(n_max, len(px)), replace=False)]

    filas = []
    cv = StratifiedKFold(pliegues, shuffle=True, random_state=semilla)

    def evaluar(nombre, X0, X1, etiquetas):
        X = _caracteristicas(np.vstack([X0, X1]), variables)
        y = np.r_[np.zeros(len(X0)), np.ones(len(X1))]
        pred = cross_val_predict(LogisticRegression(C=1e4, max_iter=5000), X, y, cv=cv)
        acierto0 = float((pred[y == 0] == 0).mean())
        acierto1 = float((pred[y == 1] == 1).mean())
        filas.append({"modelo": nombre, "exactitud_cv": round(float((pred == y).mean()), 4),
                      f"acierto_{etiquetas[0]}": round(acierto0, 4), f"acierto_{etiquetas[1]}": round(acierto1, 4)})

    tres = "clorosis" in sub and "necrosis" in sub
    confusion = None
    if tres:
        clases_t = ("sano", "clorosis", "necrosis")
        X = _caracteristicas(np.vstack([sub[c] for c in clases_t]), variables)
        y = np.concatenate([np.full(len(sub[c]), i) for i, c in enumerate(clases_t)])
        pred = cross_val_predict(LogisticRegression(C=1e4, max_iter=5000), X, y, cv=cv)
        fila = {"modelo": "sano / clorosis / necrosis", "exactitud_cv": round(float((pred == y).mean()), 4)}
        for i, c in enumerate(clases_t):
            fila[f"acierto_{c}"] = round(float((pred[y == i] == i).mean()), 4)
        filas.append(fila)
        confusion = pd.crosstab(pd.Series([clases_t[i] for i in y], name="real"),
                                pd.Series([clases_t[i] for i in pred], name="predicha"), normalize="index").round(3)
        evaluar("sano vs. síntoma", sub["sano"], np.vstack([sub["clorosis"], sub["necrosis"]]), ("sano", "sintoma"))
    elif "sano" in sub and "sintoma" in sub:
        evaluar("sano vs. síntoma", sub["sano"], sub["sintoma"], ("sano", "sintoma"))
    if "fondo" in sub and "sano" in sub:
        partes = [sub["sano"]] + ([sub["clorosis"], sub["necrosis"]] if tres else [sub.get("sintoma", np.empty((0, 3)))])
        evaluar("fondo vs. hoja", sub["fondo"], np.vstack(partes), ("fondo", "hoja"))
    tabla = pd.DataFrame(filas)
    if confusion is not None:
        tabla.attrs["confusion"] = confusion   # matriz de confusión: tabla.attrs["confusion"]

    fig = None
    if graficar:
        fig, axs = plt.subplots(1, 3, figsize=(15, 4.4))
        visibles = ("fondo", "sano", "clorosis", "necrosis") if tres else ("fondo", "sano", "sintoma")
        for c in [c for c in visibles if c in sub]:
            px = sub[c][: min(1500, len(sub[c]))]
            h, s, v = _hsv(px[:, 0], px[:, 1], px[:, 2])
            axs[0].scatter(px[:, 0], px[:, 1], s=3, alpha=0.35, color=COLOR_CLASE[c], label=c)
            axs[1].scatter(h * 360, s, s=3, alpha=0.35, color=COLOR_CLASE[c], label=c)
            gli = calcular_indice(px[None, :, :], "GLI")[0]
            axs[2].hist(gli, bins=50, alpha=0.5, density=True, color=COLOR_CLASE[c], label=c)
        axs[0].set_xlabel("R"); axs[0].set_ylabel("G"); axs[0].set_title("Plano rojo-verde")
        axs[1].set_xlabel("Tono (°)"); axs[1].set_ylabel("Saturación"); axs[1].set_title("Plano tono-saturación")
        axs[2].set_xlabel("GLI"); axs[2].set_ylabel("Densidad"); axs[2].set_title("Índice de hoja verde")
        for a in axs:
            a.legend(markerscale=4, fontsize=8)
        fig.suptitle("Las nubes de cada clase deben estar separadas; el solapamiento indica colores ambiguos")
        fig.tight_layout()
    return tabla, fig


def mapa_incertidumbre(modelo, imagen: Union[str, Path, np.ndarray], rango=(0.2, 0.8),
                       max_lado: int = 1200, figsize=(15, 5)):
    """Muestra dónde duda el modelo (probabilidad dentro de ``rango``).

    Los píxeles dudosos aparecen en amarillo (entre sano y síntoma) o en cian
    (entre hoja y fondo). Si se agrupan en zonas concretas —bordes de la hoja,
    reflejos, halos cloróticos— tome muestras de esas zonas y agréguelas a la
    clase correcta. Devuelve (figura, porcentaje de píxeles de hoja dudosos).
    """
    from .severidad import leer_imagen
    img = leer_imagen(imagen, max_lado=max_lado) if isinstance(imagen, (str, Path)) else _a_float(imagen)[..., :3]
    p_hoja, p_sint = modelo.probabilidades(img)
    hoja, _ = modelo.segmentar(img)
    duda_sint = hoja & (p_sint > rango[0]) & (p_sint < rango[1])
    duda_hoja = (p_hoja > rango[0]) & (p_hoja < rango[1])
    pct = 100 * duda_sint.sum() / max(hoja.sum(), 1)

    sobre = img.copy()
    sobre[duda_sint] = (1.0, 0.95, 0.0)
    sobre[duda_hoja] = (0.0, 0.95, 0.95)
    mapa = np.where(hoja, p_sint, np.nan)

    fig, axs = plt.subplots(1, 3, figsize=figsize)
    axs[0].imshow(img); axs[0].set_title("Foto")
    im = axs[1].imshow(mapa, cmap="RdYlGn_r", vmin=0, vmax=1)
    axs[1].set_title("Probabilidad de síntoma (dentro de la hoja)")
    fig.colorbar(im, ax=axs[1], fraction=0.046)
    axs[2].imshow(sobre)
    axs[2].set_title(f"Píxeles dudosos: {pct:.2f} % de la hoja\namarillo = sano/síntoma · cian = hoja/fondo")
    for a in axs:
        a.axis("off")
    fig.tight_layout()
    return fig, float(pct)
