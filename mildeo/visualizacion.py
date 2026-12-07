"""Figuras de control: imágenes procesadas, cuadrícula de coordenadas y
selector interactivo de paletas para Google Colab / Jupyter."""

from __future__ import annotations

from typing import Optional

import numpy as np
import matplotlib.pyplot as plt
from scipy import ndimage as ndi

COLORES = {
    "lesion": (0.85, 0.10, 0.55),   # magenta, contrasta con verde, amarillo y café
    "fondo": (1.0, 1.0, 1.0),
    "sano_esquema": (0.80, 0.86, 0.76),
    "lesion_esquema": (0.18, 0.12, 0.08),
    "clorosis": (1.0, 0.85, 0.0),          # amarillo intenso
    "necrosis": (0.55, 0.0, 0.55),         # morado: contrasta con café, amarillo y verde
    "clorosis_esquema": (0.93, 0.80, 0.30),
    "necrosis_esquema": (0.30, 0.18, 0.08),
    "contorno_hoja": (0.25, 0.30, 0.25),
}


def imagen_procesada(res, estilo: str = "color") -> np.ndarray:
    """Imagen RGB uint8 que muestra la segmentación de un ``ResultadoSeveridad``.

    estilo:
      * "color": foto original, fondo en blanco y síntomas en magenta.
      * "contorno": foto original con el borde de cada lesión dibujado.
      * "esquema": silueta de la hoja en verde pálido y lesiones en marrón
        oscuro, al estilo de las escalas diagramáticas clásicas.
      * "original": foto con el fondo en blanco.
      * "clases": (tres clases) clorosis en amarillo y necrosis en morado.
      Con tres clases, "esquema" pinta la clorosis en ocre y la necrosis en café oscuro.
    """
    img, hoja, sint = res.imagen, res.hoja, res.sintoma
    if img is None:
        raise ValueError("El resultado no conserva la imagen; use conservar_imagenes=True.")
    out = img[..., :3].copy()
    if estilo == "original":
        out[~hoja] = COLORES["fondo"]
    elif estilo == "color":
        out[~hoja] = COLORES["fondo"]
        out[sint] = COLORES["lesion"]
    elif estilo == "contorno":
        borde = sint & ~ndi.binary_erosion(sint, iterations=1)
        borde = ndi.binary_dilation(borde, iterations=1)
        out[borde] = COLORES["lesion"]
    elif estilo == "clases":
        if getattr(res, "necrosis", None) is None:
            raise ValueError("El estilo 'clases' requiere un resultado de ModeloTresClases.")
        out[~hoja] = COLORES["fondo"]
        out[res.clorosis] = COLORES["clorosis"]
        out[res.necrosis] = COLORES["necrosis"]
    elif estilo == "esquema":
        out[:] = COLORES["fondo"]
        out[hoja] = COLORES["sano_esquema"]
        if getattr(res, "necrosis", None) is not None:
            out[res.clorosis] = COLORES["clorosis_esquema"]
            out[res.necrosis] = COLORES["necrosis_esquema"]
        else:
            out[sint] = COLORES["lesion_esquema"]
        borde = hoja & ~ndi.binary_erosion(hoja, iterations=2)
        out[borde] = COLORES["contorno_hoja"]
    else:
        raise ValueError("estilo debe ser 'color', 'clases', 'contorno', 'esquema' u 'original'.")
    return (np.clip(out, 0, 1) * 255).round().astype(np.uint8)


def mostrar_resultado(res, estilo: Optional[str] = None, figsize=(10, 5)):
    """Foto original junto a la segmentación, con la severidad en el título."""
    tres = getattr(res, "tres_clases", False)
    estilo = estilo or ("clases" if tres else "color")
    fig, axs = plt.subplots(1, 2, figsize=figsize)
    axs[0].imshow(res.imagen)
    axs[0].set_title(res.nombre)
    axs[1].imshow(imagen_procesada(res, estilo))
    titulo = f"Severidad = {res.severidad:.2f} %  |  lesiones = {res.n_lesiones}"
    if tres:
        titulo += (f"\nclorosis {res.severidad_clorosis:.2f} % (amarillo)  ·  "
                   f"necrosis {res.severidad_necrosis:.2f} % (morado)")
    axs[1].set_title(titulo)
    for a in axs:
        a.axis("off")
    fig.tight_layout()
    return fig


def mostrar_con_cuadricula(img: np.ndarray, paso: int = 100, figsize=(9, 9)):
    """Muestra la foto con una cuadrícula numerada para leer coordenadas (x, y)
    y definir las cajas de las paletas."""
    fig, ax = plt.subplots(figsize=figsize)
    ax.imshow(img)
    alto, ancho = img.shape[:2]
    ax.set_xticks(np.arange(0, ancho, paso))
    ax.set_yticks(np.arange(0, alto, paso))
    ax.grid(color="white", alpha=0.6, linewidth=0.6)
    ax.tick_params(labelsize=7)
    plt.setp(ax.get_xticklabels(), rotation=90)
    ax.set_xlabel("x (píxeles)")
    ax.set_ylabel("y (píxeles)")
    fig.tight_layout()
    return fig


def dibujar_cajas(img: np.ndarray, cajas: dict, figsize=(8, 8)):
    """Dibuja sobre la foto las cajas de cada clase: {'sano': [...], 'sintoma': [...], 'fondo': [...]}."""
    from matplotlib.patches import Rectangle
    colores = {"sano": "lime", "sintoma": "magenta", "fondo": "cyan"}
    fig, ax = plt.subplots(figsize=figsize)
    ax.imshow(img)
    for clase, lista in cajas.items():
        for (x0, y0, x1, y1) in lista:
            ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fill=False,
                                   edgecolor=colores.get(clase, "yellow"), linewidth=2))
            ax.text(x0, y0 - 3, clase, color=colores.get(clase, "yellow"), fontsize=8)
    ax.axis("off")
    fig.tight_layout()
    return fig


def selector_paletas(img: np.ndarray, cajas: Optional[dict] = None):
    """Selector interactivo (ipywidgets) para marcar rectángulos de cada clase.

    Uso en Colab::

        cajas = selector_paletas(img)   # mueva los deslizadores y pulse "Agregar"
        # ... al terminar, las cajas quedan en el diccionario `cajas`

    Devuelve el diccionario ``{'sano': [...], 'sintoma': [...], 'fondo': [...]}``
    que se va llenando mientras usa los controles.
    """
    import ipywidgets as w
    from IPython.display import display
    from matplotlib.patches import Rectangle

    try:  # en Colab hay que habilitar el gestor de widgets
        from google.colab import output  # type: ignore
        output.enable_custom_widget_manager()
    except Exception:
        pass

    alto, ancho = img.shape[:2]
    cajas = cajas if cajas is not None else {"sano": [], "sintoma": [], "fondo": []}
    xs = w.IntRangeSlider(value=[ancho // 3, ancho // 3 + 40], min=0, max=ancho, description="x",
                          layout=w.Layout(width="95%"))
    ys = w.IntRangeSlider(value=[alto // 3, alto // 3 + 40], min=0, max=alto, description="y",
                          layout=w.Layout(width="95%"))
    clase = w.ToggleButtons(options=["sano", "sintoma", "fondo"], description="Clase")
    boton = w.Button(description="Agregar caja", button_style="success")
    deshacer = w.Button(description="Quitar última", button_style="warning")
    salida = w.Output()
    info = w.HTML()

    colores = {"sano": "lime", "sintoma": "magenta", "fondo": "cyan"}

    def dibujar(*_):
        with salida:
            salida.clear_output(wait=True)
            fig, axs = plt.subplots(1, 2, figsize=(11, 5.5), gridspec_kw={"width_ratios": [2, 1]})
            axs[0].imshow(img)
            for c, lista in cajas.items():
                for (x0, y0, x1, y1) in lista:
                    axs[0].add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fill=False,
                                               edgecolor=colores[c], linewidth=1.5))
            x0, x1 = xs.value
            y0, y1 = ys.value
            axs[0].add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fill=False,
                                       edgecolor="yellow", linewidth=2, linestyle="--"))
            axs[0].axis("off")
            axs[1].imshow(img[y0:max(y1, y0 + 1), x0:max(x1, x0 + 1)])
            axs[1].set_title("Vista ampliada de la caja")
            axs[1].axis("off")
            plt.show()
        info.value = " | ".join(f"<b>{c}</b>: {len(v)} cajas" for c, v in cajas.items())

    def agregar(_):
        x0, x1 = xs.value
        y0, y1 = ys.value
        if x1 > x0 and y1 > y0:
            cajas[clase.value].append((x0, y0, x1, y1))
        dibujar()

    def quitar(_):
        if cajas[clase.value]:
            cajas[clase.value].pop()
        dibujar()

    xs.observe(dibujar, names="value")
    ys.observe(dibujar, names="value")
    boton.on_click(agregar)
    deshacer.on_click(quitar)
    display(w.VBox([clase, xs, ys, w.HBox([boton, deshacer]), info, salida]))
    dibujar()
    return cajas
