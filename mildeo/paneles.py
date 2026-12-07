"""
Paneles del cuaderno principal: elegir carpetas, ver imágenes y paletas,
y gráficos de severidad. Sirven para cualquier cultivo o enfermedad foliar.

Estructura de salidas (``crear_carpeta_resultados``)::

    <proyecto>/
    ├── config.json            carpetas elegidas (se recuerdan entre sesiones)
    └── resultados/
        ├── 01_imagenes/       inventario y galería de las imágenes originales
        ├── 02_paletas/        paletas usadas (una imagen por clase) y su revisión
        ├── 03_severidad/      tabla de severidad y gráficos A y B
        ├── 04_procesadas/     cada imagen con los síntomas resaltados
        ├── 05_escala/         escala diagramática (PNG 300 dpi y PDF)
        ├── 06_pliman/         comparación con pliman (R)
        └── 07_resumen/        resumen y archivo .zip con todo

Nombres de las paletas: cada archivo de imagen debe EMPEZAR con su clase:
``sano…``, ``sintoma…`` (o ``síntoma…``) y ``fondo…`` — por ejemplo
``sano_1.png``, ``sintoma_amarillo.jpg``, ``fondo.png``. También se aceptan
``healthy…``, ``symptoms…`` y ``background…``. Puede haber varias imágenes por
clase: se unen.
"""

from __future__ import annotations

import json
import os
import re
import time
import unicodedata
from datetime import datetime
from pathlib import Path
from typing import Callable, Dict, Iterable, List, Optional, Union

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from .proyecto import EXT_HEIC, EXT_IMAGEN, RAICES_DRIVE, buscar_carpetas_de_fotos

ETAPAS = {
    "imagenes": ("01_imagenes", "Inventario (inventario_imagenes.csv) y galería de las imágenes originales."),
    "paletas": ("02_paletas", "Paletas usadas: sano.png, sintoma.png, fondo.png (una imagen por clase, también para pliman) y su revisión."),
    "severidad": ("03_severidad", "severidad.csv, grafico_A_severidad.png y grafico_B_sano_sintoma.png."),
    "procesadas": ("04_procesadas", "proc_<imagen>.png: cada hoja con los síntomas resaltados, y galerías."),
    "escala": ("05_escala", "Escala diagramática en tres estilos (PNG 300 dpi y PDF) y escala_seleccion.csv."),
    "pliman": ("06_pliman", "Severidad medida con pliman (R) y comparación con Python."),
    "resumen": ("07_resumen", "resumen.txt y resultados.zip con toda la carpeta de resultados."),
}

VERDE_SANO = "#4f8f3a"
CAFE_SINTOMA = "#8a5a2b"
TINTA = "#222222"
GRIS = "#6b6b6b"


# ---------------------------------------------------------------------------
# carpetas del proyecto
# ---------------------------------------------------------------------------

def crear_carpeta_resultados(carpeta_proyecto: Union[str, Path], verbose: bool = True) -> Dict[str, Path]:
    """Crea ``<proyecto>/resultados/01_…`` a ``07_…`` (no borra nada) y devuelve las rutas."""
    proyecto = Path(carpeta_proyecto)
    rutas = {"proyecto": proyecto, "resultados": proyecto / "resultados", "config": proyecto / "config.json"}
    for clave, (nombre, _) in ETAPAS.items():
        rutas[clave] = rutas["resultados"] / nombre
        rutas[clave].mkdir(parents=True, exist_ok=True)
    leeme = rutas["resultados"] / "LEAME.txt"
    if not leeme.exists():
        texto = [f"Resultados del análisis de severidad — creado {datetime.now():%Y-%m-%d %H:%M}", ""]
        for nombre, desc in ETAPAS.values():
            texto += [f"{nombre}/", f"    {desc}"]
        leeme.write_text("\n".join(texto), encoding="utf-8")
    if verbose:
        print(f"Carpeta del proyecto: {proyecto}")
        for nombre, _ in ETAPAS.values():
            print(f"  resultados/{nombre}/")
    return rutas


def leer_config(rutas) -> dict:
    try:
        return json.loads(Path(rutas["config"]).read_text(encoding="utf-8"))
    except Exception:
        return {}


def guardar_config(rutas, **valores) -> dict:
    cfg = leer_config(rutas)
    cfg.update({k: str(v) for k, v in valores.items()})
    Path(rutas["config"]).write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")
    return cfg


# ---------------------------------------------------------------------------
# imágenes
# ---------------------------------------------------------------------------

def listar_imagenes_carpeta(carpeta: Union[str, Path]) -> List[Path]:
    """Imágenes de una carpeta (JPG/JPEG/PNG/TIF/BMP/HEIC), sin subcarpetas, en orden alfabético."""
    carpeta = Path(carpeta)
    if not carpeta.is_dir():
        return []
    return sorted(p for p in carpeta.iterdir()
                  if p.is_file() and not p.name.startswith(".") and p.suffix.lower() in EXT_IMAGEN | EXT_HEIC)


def miniatura(ruta: Union[str, Path], lado: int = 320):
    """Miniatura rápida (decodifica el JPEG a baja resolución) con la orientación corregida."""
    from PIL import Image, ImageOps
    try:
        import pillow_heif  # type: ignore
        pillow_heif.register_heif_opener()
    except Exception:
        pass
    im = Image.open(ruta)
    try:
        im.draft("RGB", (lado * 2, lado * 2))
    except Exception:
        pass
    im = ImageOps.exif_transpose(im).convert("RGB")
    im.thumbnail((lado, lado))
    return im


def galeria(rutas: Iterable[Union[str, Path]], titulos: Optional[List[str]] = None, ncol: int = 6,
            lado: int = 320, tam: float = 2.4, titulo: Optional[str] = None, guardar: Optional[Union[str, Path]] = None):
    """Mosaico con TODAS las imágenes indicadas y su nombre."""
    rutas = list(rutas)
    if not rutas:
        print("No hay imágenes para mostrar.")
        return None
    titulos = titulos or [Path(r).stem for r in rutas]
    ncol = min(ncol, len(rutas))
    nfil = int(np.ceil(len(rutas) / ncol))
    fig, axs = plt.subplots(nfil, ncol, figsize=(tam * ncol, tam * nfil + (0.5 if titulo else 0)), squeeze=False)
    for ax in axs.ravel():
        ax.axis("off")
    for ax, r, t in zip(axs.ravel(), rutas, titulos):
        try:
            ax.imshow(miniatura(r, lado))
        except Exception:
            ax.text(0.5, 0.5, "no se puede\nabrir", ha="center", va="center", color="#b00020", fontsize=9)
        ax.set_title(t, fontsize=8, color=TINTA)
    if titulo:
        fig.suptitle(titulo, fontsize=12, color=TINTA)
    fig.tight_layout()
    if guardar:
        fig.savefig(guardar, dpi=110, bbox_inches="tight", facecolor="white")
    return fig


def inventario_imagenes(fotos: List[Path]) -> pd.DataFrame:
    """Nombre, formato, tamaño en píxeles y en MB de cada imagen."""
    from PIL import Image
    filas = []
    for f in fotos:
        fila = {"imagen": f.stem, "archivo": f.name, "formato": f.suffix.lower().lstrip("."),
                "MB": round(f.stat().st_size / 1e6, 2), "ancho": None, "alto": None, "legible": True}
        try:
            with Image.open(f) as im:
                fila["ancho"], fila["alto"] = im.size
        except Exception:
            fila["legible"] = False
        filas.append(fila)
    return pd.DataFrame(filas)


# ---------------------------------------------------------------------------
# paletas
# ---------------------------------------------------------------------------

_CLAVES = {
    "sano": {"sano", "sana", "sanos", "healthy"},
    "sintoma": {"sintoma", "sintomas", "symptom", "symptoms", "lesion", "lesiones", "enfermo"},
    "fondo": {"fondo", "background"},
}
_OTRAS = {"clorosis", "necrosis", "y", "and"}


def _tokens(nombre: str) -> List[str]:
    base = unicodedata.normalize("NFKD", Path(nombre).stem).encode("ascii", "ignore").decode().lower()
    return [t for t in re.split(r"[^a-z]+", base) if t]


def clase_de_paleta(nombre: str) -> Optional[str]:
    """Clase de un archivo de paleta según cómo EMPIEZA su nombre (sano…, sintoma…, fondo…).
    Devuelve None si no corresponde o si el nombre mezcla clases (p. ej. ``sano_y_clorosis``)."""
    tok = _tokens(nombre)
    if not tok or _OTRAS & set(tok[1:]):
        return None
    for clase, palabras in _CLAVES.items():
        if tok[0] in palabras:
            return clase
    return None


def buscar_carpetas_de_paletas(raices: Iterable[Union[str, Path]] = RAICES_DRIVE, profundidad: int = 5,
                               limite_segundos: float = 120) -> pd.DataFrame:
    """Carpetas que contienen imágenes con nombres de paleta (sano…, sintoma…, fondo…)."""
    t0, filas = time.time(), []
    for raiz in raices:
        raiz = Path(raiz)
        if not raiz.exists():
            continue
        base = len(raiz.parts)
        for dirpath, dirnames, filenames in os.walk(raiz):
            if time.time() - t0 > limite_segundos:
                break
            dirnames[:] = sorted(d for d in dirnames if not d.startswith(".") and d != "resultados")
            if len(Path(dirpath).parts) - base >= profundidad:
                dirnames[:] = []
            clases = {}
            for f in filenames:
                if Path(f).suffix.lower() in EXT_IMAGEN:
                    c = clase_de_paleta(f)
                    if c:
                        clases[c] = clases.get(c, 0) + 1
            if clases:
                filas.append({"carpeta": dirpath, "sano": clases.get("sano", 0), "sintoma": clases.get("sintoma", 0),
                              "fondo": clases.get("fondo", 0)})
    t = pd.DataFrame(filas, columns=["carpeta", "sano", "sintoma", "fondo"])
    t.index = t.index + 1
    return t


def cargar_paletas_de_carpeta(carpeta: Union[str, Path]) -> dict:
    """Lee las paletas de una carpeta según el nombre de cada archivo.

    Devuelve ``{"archivos": {clase: [rutas]}, "pixeles": {clase: arreglo (n, 3)},
    "ignorados": [nombres]}``. Varias imágenes de una misma clase se unen.
    """
    from .paletas import leer_paleta
    carpeta = Path(carpeta)
    archivos: Dict[str, List[Path]] = {"sano": [], "sintoma": [], "fondo": []}
    ignorados = []
    for f in sorted(carpeta.iterdir()) if carpeta.is_dir() else []:
        if not f.is_file() or f.suffix.lower() not in EXT_IMAGEN:
            continue
        c = clase_de_paleta(f.name)
        (archivos[c].append(f) if c else ignorados.append(f.name))
    pixeles = {c: leer_paleta(v) for c, v in archivos.items() if v}
    return {"carpeta": carpeta, "archivos": archivos, "pixeles": pixeles, "ignorados": ignorados}


def mostrar_paletas_cargadas(paletas: dict, guardar: Optional[Union[str, Path]] = None, lado: int = 220):
    """Una fila por clase con cada imagen de paleta cargada, y el número de píxeles."""
    clases = [c for c in ("sano", "sintoma", "fondo")]
    ncol = max(1, max(len(paletas["archivos"][c]) for c in clases))
    ncol = min(ncol, 8)
    fig, axs = plt.subplots(3, ncol + 1, figsize=(2.2 * (ncol + 1), 2.5 * 3), squeeze=False,
                            gridspec_kw={"width_ratios": [0.9] + [1] * ncol})
    nombres = {"sano": "Tejido sano", "sintoma": "Síntoma", "fondo": "Fondo"}
    for i, c in enumerate(clases):
        for ax in axs[i]:
            ax.axis("off")
        n = len(paletas["pixeles"].get(c, []))
        txt = f"{nombres[c]}\n{len(paletas['archivos'][c])} imagen(es)\n{n:,} píxeles".replace(",", ".")
        axs[i, 0].text(0.0, 0.5, txt if n else f"{nombres[c]}\n⚠️ FALTA", va="center", fontsize=11,
                       color=TINTA if n else "#b00020", fontweight="bold")
        for ax, f in zip(axs[i, 1:], paletas["archivos"][c][:ncol]):
            ax.imshow(miniatura(f, lado))
            ax.set_title(f.name, fontsize=7.5, color=GRIS)
        if len(paletas["archivos"][c]) > ncol:
            axs[i, -1].text(1.02, 0.5, f"+{len(paletas['archivos'][c]) - ncol}", transform=axs[i, -1].transAxes,
                            fontsize=10, color=GRIS)
    fig.suptitle(f"Paletas cargadas de {paletas['carpeta']}", fontsize=11, color=TINTA)
    fig.tight_layout()
    if guardar:
        fig.savefig(guardar, dpi=110, bbox_inches="tight", facecolor="white")
    return fig


# ---------------------------------------------------------------------------
# panel interactivo para elegir una carpeta
# ---------------------------------------------------------------------------

def panel_carpeta(titulo: str, al_elegir: Callable[[Path], None], carpeta_inicial: str = "",
                  buscar: Callable[[], pd.DataFrame] = buscar_carpetas_de_fotos,
                  etiqueta: Optional[Callable] = None, ayuda: str = ""):
    """Panel con: lista de carpetas encontradas en Drive, ruta escrita a mano,
    botón «Usar esta carpeta» y un área donde se muestra el resultado.

    ``al_elegir(carpeta)`` se ejecuta al pulsar el botón y también al abrir el
    panel si ``carpeta_inicial`` existe (así «Ejecutar todas» funciona con la
    carpeta elegida la vez anterior).
    """
    from IPython.display import display
    try:
        import ipywidgets as w
    except ImportError:  # sin widgets: sólo la carpeta inicial
        if carpeta_inicial and Path(carpeta_inicial).is_dir():
            al_elegir(Path(carpeta_inicial))
        else:
            print("Instale ipywidgets o escriba la ruta de la carpeta en los parámetros.")
        return None

    estilo = {"description_width": "110px"}
    ancho = w.Layout(width="98%")
    lista = w.Dropdown(options=[("(pulse «Buscar en mi Drive»)", "")], description="Encontradas:", style=estilo, layout=ancho)
    ruta = w.Text(value=str(carpeta_inicial or ""), description="Ruta:", placeholder="/content/drive/MyDrive/…",
                  style=estilo, layout=ancho)
    b_buscar = w.Button(description="🔎 Buscar en mi Drive", layout=w.Layout(width="220px"))
    b_usar = w.Button(description="✅ Usar esta carpeta", button_style="success", layout=w.Layout(width="220px"))
    estado = w.HTML()
    salida = w.Output()

    def _buscar(_=None):
        estado.value = "<i>Buscando carpetas en su Google Drive… (puede tardar 1-2 minutos)</i>"
        t = buscar()
        if t.empty:
            estado.value = "<b>No se encontraron carpetas.</b> Escriba la ruta a mano."
            return
        rotulo = etiqueta or (lambda r: f"({r.fotos} imágenes)" if hasattr(r, "fotos") else "")
        opciones = [(f"{r.carpeta.replace('/content/drive/', '')}   {rotulo(r)}", r.carpeta) for r in t.itertuples()]
        lista.options = opciones
        estado.value = f"{len(opciones)} carpeta(s) encontrada(s). Elija una en la lista y pulse «Usar esta carpeta»."

    def _sincronizar(cambio):
        if cambio["new"]:
            ruta.value = cambio["new"]

    def _usar(_=None, en_panel=True):
        carpeta = Path(ruta.value.strip())
        if not carpeta.is_dir():
            estado.value = f"<b style='color:#b00020'>❌ No existe la carpeta:</b> {carpeta}"
            return
        estado.value = f"<b>Carpeta elegida:</b> {carpeta}"
        if en_panel:            # clic en el botón: el resultado aparece dentro del panel
            with salida:
                salida.clear_output(wait=True)
                al_elegir(carpeta)
                plt.show()
        else:                   # carpeta recordada: el resultado aparece debajo de la celda
            al_elegir(carpeta)
            plt.show()

    lista.observe(_sincronizar, names="value")
    b_buscar.on_click(_buscar)
    b_usar.on_click(_usar)
    cabeza = w.HTML(f"<h3 style='margin:4px 0'>{titulo}</h3><div style='color:#555'>{ayuda}</div>")
    display(w.VBox([cabeza, w.HBox([b_buscar, b_usar]), lista, ruta, estado, salida]))
    if carpeta_inicial and Path(carpeta_inicial).is_dir():
        _usar(en_panel=False)
    return {"lista": lista, "ruta": ruta, "usar": _usar, "buscar": _buscar, "salida": salida}


# ---------------------------------------------------------------------------
# gráficos de severidad
# ---------------------------------------------------------------------------

def _eje_hojas(ax, nombres, n):
    ax.set_xlim(-0.6, n - 0.4)
    if n <= 120:
        ax.set_xticks(range(n))
        ax.set_xticklabels(nombres, rotation=90, fontsize=6.5 if n > 40 else 8, color=GRIS)
    else:
        ax.set_xticks([])
    ax.set_xlabel(f"Hojas ({n}), ordenadas de menor a mayor severidad", color=GRIS)


def _estilo(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.spines["left"].set_color("#bbbbbb")
    ax.spines["bottom"].set_color("#bbbbbb")
    ax.tick_params(colors=GRIS)
    ax.grid(axis="y", color="#e6e6e6", linewidth=0.8)
    ax.set_axisbelow(True)


def grafico_severidad(tabla: pd.DataFrame, col: str = "severidad", guardar: Optional[Union[str, Path]] = None):
    """Gráfico A: % de área sintomática de cada hoja, de menor a mayor, con la media punteada."""
    t = tabla.dropna(subset=[col]).sort_values(col).reset_index(drop=True)
    n, media = len(t), t[col].mean()
    fig, ax = plt.subplots(figsize=(max(8, min(22, 0.16 * n + 3)), 4.8))
    ax.bar(range(n), t[col], width=0.8, color=CAFE_SINTOMA, edgecolor="white", linewidth=0.4)
    ax.axhline(media, color=TINTA, linestyle="--", linewidth=1.2)
    ax.text(-0.4, media, f"media = {media:.1f} %", va="bottom", ha="left", fontsize=10, color=TINTA,
            bbox=dict(facecolor="white", edgecolor="none", pad=1.5))
    ax.set_ylabel("Área foliar sintomática (%)", color=TINTA)
    ax.set_ylim(0, max(t[col].max() * 1.08, 1))
    _eje_hojas(ax, t["imagen"], n)
    _estilo(ax)
    ax.set_title(f"A. Severidad por hoja: media {media:.1f} %, de {t[col].min():.1f} a {t[col].max():.1f} %",
                 loc="left", fontsize=12, color=TINTA)
    fig.tight_layout()
    if guardar:
        fig.savefig(guardar, dpi=200, bbox_inches="tight", facecolor="white")
    return fig


def grafico_sano_sintoma(tabla: pd.DataFrame, col: str = "severidad", guardar: Optional[Union[str, Path]] = None):
    """Gráfico B: barras apiladas al 100 %: parte sana (verde) y sintomática (café) de cada hoja."""
    t = tabla.dropna(subset=[col]).sort_values(col).reset_index(drop=True)
    n = len(t)
    sint = t[col].to_numpy()
    sano = 100 - sint
    fig, ax = plt.subplots(figsize=(max(8, min(22, 0.16 * n + 3)), 4.8))
    ax.bar(range(n), sano, width=0.8, color=VERDE_SANO, edgecolor="white", linewidth=0.4, label="Tejido sano")
    ax.bar(range(n), sint, bottom=sano, width=0.8, color=CAFE_SINTOMA, edgecolor="white", linewidth=0.4,
           label="Área sintomática")
    ax.set_ylim(0, 100)
    ax.set_ylabel("Área de la hoja (%)", color=TINTA)
    _eje_hojas(ax, t["imagen"], n)
    _estilo(ax)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.32 if n <= 120 else -0.12), ncol=2, frameon=False)
    ax.set_title("B. Composición de cada hoja: tejido sano y área sintomática (suman 100 %)",
                 loc="left", fontsize=12, color=TINTA)
    fig.tight_layout()
    if guardar:
        fig.savefig(guardar, dpi=200, bbox_inches="tight", facecolor="white")
    return fig


def galeria_procesadas(tabla: pd.DataFrame, carpeta_procesadas: Union[str, Path], ncol: int = 6,
                       por_pagina: int = 36, guardar_en: Optional[Union[str, Path]] = None, mostrar: bool = True):
    """Galerías de las imágenes procesadas (síntomas resaltados), ordenadas por
    severidad, con el % de cada hoja. Si hay muchas, se divide en páginas."""
    t = tabla.dropna(subset=["severidad"]).sort_values("severidad").reset_index(drop=True)
    carpeta = Path(carpeta_procesadas)
    rutas = [carpeta / f"proc_{n}.png" for n in t["imagen"]]
    titulos = [f"{n}  {s:.1f} %" for n, s in zip(t["imagen"], t["severidad"])]
    figs = []
    for p, i in enumerate(range(0, len(rutas), por_pagina), start=1):
        destino = Path(guardar_en) / f"galeria_procesadas_{p:02d}.jpg" if guardar_en else None
        fig = galeria(rutas[i:i + por_pagina], titulos[i:i + por_pagina], ncol=ncol,
                      titulo=f"Imágenes procesadas (síntomas en magenta) — página {p}", guardar=destino)
        figs.append(fig)
        if mostrar:
            plt.show()
        else:
            plt.close(fig)
    return figs


# ---------------------------------------------------------------- calibración de paletas (paso 2B)
def porcentaje_dudoso(modelo, foto: Union[str, Path], max_lado: int = 800, rango=(0.2, 0.8)) -> float:
    """% de los píxeles de hoja en que el modelo duda entre sano y síntoma
    (probabilidad de síntoma dentro de ``rango``). No dibuja nada."""
    from .severidad import leer_imagen
    img = leer_imagen(foto, max_lado=max_lado)
    _, p_sint = modelo.probabilidades(img)
    hoja, _ = modelo.segmentar(img)
    duda = hoja & (p_sint > rango[0]) & (p_sint < rango[1])
    return float(100 * duda.sum() / max(hoja.sum(), 1))


def fotos_mas_dudosas(modelo, fotos: List[Path], n_revisar: int = 15, max_lado: int = 800,
                      semilla: int = 0) -> pd.DataFrame:
    """Calcula el % de píxeles dudosos en ``n_revisar`` fotos repartidas en el
    lote y las ordena de mayor a menor duda. Las primeras son las que más
    necesitan muestras nuevas."""
    fotos = list(fotos)
    if len(fotos) > n_revisar:
        idx = np.linspace(0, len(fotos) - 1, n_revisar).round().astype(int)
        fotos = [fotos[i] for i in idx]
    filas = [{"imagen": Path(f).stem, "dudosos_pct": round(porcentaje_dudoso(modelo, f, max_lado), 2),
              "ruta": str(f)} for f in fotos]
    return pd.DataFrame(filas).sort_values("dudosos_pct", ascending=False).reset_index(drop=True)


def tabla_modelo(modelo) -> pd.DataFrame:
    """Coeficientes de las dos regresiones logísticas del modelo de paletas.

    logit(P) = b0 + bR·R + bG·G + bB·B, con R, G, B entre 0 y 1.
    * Modelo 1 (fondo vs. hoja): P = probabilidad de que el píxel sea hoja.
    * Modelo 2 (sano vs. síntoma): P = probabilidad de síntoma, sólo dentro de la hoja.
    Un píxel se asigna a la clase cuando P > 0.5 (igual que pliman).
    """
    nombres = {"RGB": ["R", "G", "B"], "RGB+HSV": ["R", "G", "B", "H_sen", "H_cos", "S", "V"]}
    var = nombres.get(getattr(modelo, "variables", "RGB"), None)
    filas = []
    for etiqueta, m, p in [("1. fondo vs. hoja", modelo._m_fondo, "P(hoja)"),
                           ("2. sano vs. síntoma", modelo._m_sintoma, "P(síntoma)")]:
        if m is None:
            continue
        coef = m.coef_[0]
        v = var if var and len(var) == len(coef) else [f"x{i + 1}" for i in range(len(coef))]
        fila = {"modelo": etiqueta, "respuesta": p, "intercepto": round(float(m.intercept_[0]), 3)}
        fila.update({f"coef_{n}": round(float(c), 3) for n, c in zip(v, coef)})
        filas.append(fila)
    return pd.DataFrame(filas)
