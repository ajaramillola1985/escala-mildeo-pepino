"""
Organización del proyecto: carpeta de salidas, subida de fotos y revisión.

Estructura que crea ``crear_estructura(carpeta_proyecto)``::

    <carpeta_proyecto>/
    ├── fotos/                      sus fotos de campo (entrada; no se modifican)
    ├── metadatos.csv               una fila por foto (plantilla para completar)
    └── resultados/                 SALIDAS, una subcarpeta por etapa
        ├── 00_revision_fotos/      inventario y hoja de contacto de las fotos
        ├── 01_paletas/             sano.png, sintoma.png, fondo.png, registro, modelo
        ├── 02_severidad/           severidad.csv, severidad_revisada.csv
        │   └── procesadas/         una imagen por hoja con los síntomas en magenta
        ├── 03_escala/              escala_*.png/.pdf y la selección de hojas
        ├── 04_validacion/          sesiones, claves, registros, estadísticos
        ├── 05_pliman/              comparación con pliman (opcional)
        ├── 06_resumen/             resumen del análisis y archivo zip
        └── LEAME.txt               qué contiene cada carpeta

Funciones:

* ``crear_estructura`` — crea las carpetas (sin borrar nada existente).
* ``subir_desde_computador`` — en Colab, sube fotos sueltas o un .zip a ``fotos/``.
* ``revisar_fotos`` — inventario: formato, tamaño, nombres problemáticos,
  duplicados, archivos dañados; convierte HEIC (iPhone) a JPG.
* ``corregir_nombres`` — propone (y si se pide, aplica) nombres sin espacios
  ni tildes, con un registro de los cambios.
* ``hoja_de_contacto`` — mosaico de miniaturas para ver todas las fotos.
* ``plantilla_metadatos`` — crea ``metadatos.csv`` con los nombres de las fotos.
"""

from __future__ import annotations

import hashlib
import re
import shutil
import unicodedata
import zipfile
from datetime import datetime
from pathlib import Path
from typing import Dict, Iterable, Optional, Union

import numpy as np
import pandas as pd

ETAPAS = {
    "revision": ("00_revision_fotos", "Inventario de las fotos (revision_fotos.csv) y hoja de contacto."),
    "paletas": ("01_paletas", "Paletas de color sano.png, sintoma.png, fondo.png (también sirven en R/pliman), "
                              "registro_paletas.json y modelo_segmentacion.npz."),
    "severidad": ("02_severidad", "severidad.csv (todas las fotos), severidad_revisada.csv (sin las excluidas) "
                                  "y la carpeta procesadas/ para el control de calidad."),
    "escala": ("03_escala", "Escala diagramática en PNG (300 dpi) y PDF, en tres estilos, y escala_seleccion.csv."),
    "validacion": ("04_validacion", "Carpetas de imágenes por sesión, clave_<sesion>.csv (NO entregar a evaluadores), "
                                    "registro_<sesion>.csv (para anotar), estimaciones.csv y estadísticos."),
    "pliman": ("05_pliman", "Severidad medida con pliman (R) y comparación con Python (opcional)."),
    "resumen": ("06_resumen", "Resumen del análisis (resumen.txt) y resultados comprimidos."),
}

EXT_IMAGEN = {".jpg", ".jpeg", ".png", ".tif", ".tiff", ".bmp"}
EXT_HEIC = {".heic", ".heif"}

COLUMNAS_METADATOS = ["imagen", "fecha", "finca", "lote", "tratamiento", "planta", "estrato",
                      "edad_hoja", "cultivar", "enfermedad", "observaciones"]


# ---------------------------------------------------------------------------
# estructura
# ---------------------------------------------------------------------------

def crear_estructura(carpeta_proyecto: Union[str, Path], carpeta_fotos: Optional[Union[str, Path]] = None,
                     verbose: bool = True) -> Dict[str, Path]:
    """Crea la estructura de carpetas del proyecto y devuelve un diccionario de rutas.

    Claves del diccionario: ``proyecto``, ``fotos``, ``resultados``, ``metadatos``,
    ``revision``, ``paletas``, ``severidad``, ``procesadas``, ``escala``,
    ``validacion``, ``pliman``, ``resumen``.

    ``carpeta_fotos`` permite leer las fotos de otro lugar (por ejemplo, una
    carpeta compartida de sólo lectura en un curso); las salidas siempre van a
    ``<carpeta_proyecto>/resultados``. Nunca se borra ni se sobrescribe nada.
    """
    proyecto = Path(carpeta_proyecto)
    rutas: Dict[str, Path] = {
        "proyecto": proyecto,
        "fotos": Path(carpeta_fotos) if carpeta_fotos else proyecto / "fotos",
        "resultados": proyecto / "resultados",
        "metadatos": proyecto / "metadatos.csv",
    }
    for clave, (nombre, _) in ETAPAS.items():
        rutas[clave] = rutas["resultados"] / nombre
    rutas["procesadas"] = rutas["severidad"] / "procesadas"

    nuevas = []
    for clave in ["fotos", "resultados", *ETAPAS.keys(), "procesadas"]:
        if clave == "fotos" and carpeta_fotos:
            continue  # una carpeta de fotos externa no se crea ni se toca
        if not rutas[clave].exists():
            rutas[clave].mkdir(parents=True, exist_ok=True)
            nuevas.append(rutas[clave])

    leeme = rutas["resultados"] / "LEAME.txt"
    if not leeme.exists():
        lineas = [
            "CARPETA DE SALIDAS — análisis de severidad de mildeo en pepino",
            f"Creada: {datetime.now():%Y-%m-%d %H:%M}",
            f"Fotos analizadas: {rutas['fotos']}",
            "",
        ]
        for clave, (nombre, desc) in ETAPAS.items():
            lineas.append(f"{nombre}/")
            lineas.append(f"    {desc}")
        lineas += ["", "Las fotos originales nunca se modifican. Para repetir una etapa, puede borrar su",
                   "subcarpeta y volver a ejecutar esa parte del cuaderno."]
        leeme.write_text("\n".join(lineas), encoding="utf-8")

    if verbose:
        print(f"Proyecto: {proyecto}")
        print(f"  fotos/        ← {'(externa) ' if carpeta_fotos else ''}{rutas['fotos']}")
        print("  resultados/")
        for clave, (nombre, _) in ETAPAS.items():
            print(f"    {nombre}/")
        if nuevas:
            print(f"Se crearon {len(nuevas)} carpetas nuevas; las existentes se conservaron.")
    return rutas


# ---------------------------------------------------------------------------
# subida (Colab)
# ---------------------------------------------------------------------------

def _es_imagen(nombre: str) -> bool:
    return Path(nombre).suffix.lower() in EXT_IMAGEN | EXT_HEIC


def _destino_libre(destino: Path) -> Path:
    if not destino.exists():
        return destino
    i = 2
    while True:
        alt = destino.with_name(f"{destino.stem}_{i}{destino.suffix}")
        if not alt.exists():
            return alt
        i += 1


def extraer_zip(ruta_zip: Union[str, Path], carpeta_fotos: Union[str, Path]) -> list:
    """Extrae sólo las imágenes de un .zip a ``carpeta_fotos`` (sin subcarpetas).

    Si el zip tiene subcarpetas (p. ej. ``Lote 1/``, ``Lote 2/``), su nombre se
    antepone al de la foto (``Lote 1_hoja2.jpg``) para no perder esa
    información ni mezclar fotos con el mismo nombre. Se omite la carpeta
    superior común (la que se crea al comprimir una carpeta).
    """
    carpeta_fotos = Path(carpeta_fotos)
    carpeta_fotos.mkdir(parents=True, exist_ok=True)
    extraidas = []
    with zipfile.ZipFile(ruta_zip) as z:
        miembros = [i for i in z.infolist()
                    if not i.is_dir() and "__MACOSX" not in i.filename
                    and not Path(i.filename).name.startswith(".") and _es_imagen(Path(i.filename).name)]
        partes = [Path(i.filename).parts[:-1] for i in miembros]
        comun = 0
        if partes and all(len(p) > 0 for p in partes) and len({p[0] for p in partes}) == 1:
            comun = 1   # carpeta superior común: no se usa como prefijo
        for info, carpetas in zip(miembros, partes):
            nombre = Path(info.filename).name
            prefijo = "_".join(carpetas[comun:])
            if prefijo:
                nombre = f"{prefijo}_{nombre}"
            destino = _destino_libre(carpeta_fotos / nombre)
            with z.open(info) as src, open(destino, "wb") as dst:
                shutil.copyfileobj(src, dst)
            extraidas.append(destino)
    return extraidas


def subir_desde_computador(carpeta_fotos: Union[str, Path]) -> list:
    """Abre el diálogo de Colab para subir fotos sueltas o un .zip con la carpeta
    de fotos, y las deja en ``carpeta_fotos``. Funciona sólo en Google Colab.

    Para muchas fotos (más de ~50 o más de ~200 MB) es más rápido y seguro
    subirlas a Google Drive (ver docs/GUIA_SUBIR_IMAGENES.md).
    """
    from google.colab import files  # type: ignore
    carpeta_fotos = Path(carpeta_fotos)
    carpeta_fotos.mkdir(parents=True, exist_ok=True)
    subidos = files.upload()
    guardadas = []
    for nombre, contenido in subidos.items():
        ruta_tmp = Path("/tmp") / nombre
        ruta_tmp.write_bytes(contenido)
        if nombre.lower().endswith(".zip"):
            guardadas += extraer_zip(ruta_tmp, carpeta_fotos)
        elif _es_imagen(nombre):
            destino = _destino_libre(carpeta_fotos / nombre)
            shutil.move(str(ruta_tmp), destino)
            guardadas.append(destino)
        else:
            print(f"Se ignoró {nombre}: no es imagen ni .zip")
        if ruta_tmp.exists():
            ruta_tmp.unlink()
    print(f"{len(guardadas)} imágenes guardadas en {carpeta_fotos}")
    return guardadas


# ---------------------------------------------------------------------------
# revisión
# ---------------------------------------------------------------------------

def nombre_seguro(nombre: str) -> str:
    """Quita tildes, ñ, espacios y caracteres especiales de un nombre de archivo."""
    p = Path(nombre)
    base = unicodedata.normalize("NFKD", p.stem).encode("ascii", "ignore").decode()
    base = re.sub(r"[^A-Za-z0-9_\-]+", "_", base).strip("_") or "foto"
    return base + p.suffix.lower().replace(".jpeg", ".jpg")


def _md5(ruta: Path, bloque: int = 1 << 20) -> str:
    h = hashlib.md5()
    with open(ruta, "rb") as fh:
        for trozo in iter(lambda: fh.read(bloque), b""):
            h.update(trozo)
    return h.hexdigest()


def _registrar_heif():
    try:
        import pillow_heif  # type: ignore
        pillow_heif.register_heif_opener()
        return True
    except Exception:
        return False


def convertir_heic(carpeta_fotos: Union[str, Path], calidad: int = 95) -> list:
    """Convierte las fotos HEIC/HEIF (formato del iPhone) a JPG en la misma carpeta.
    Los archivos HEIC originales se conservan. Requiere ``pip install pillow-heif``."""
    from PIL import Image, ImageOps
    if not _registrar_heif():
        raise ImportError("Instale pillow-heif:  %pip install pillow-heif")
    nuevas = []
    for ruta in sorted(Path(carpeta_fotos).iterdir()):
        if ruta.suffix.lower() in EXT_HEIC:
            destino = ruta.with_suffix(".jpg")
            if destino.exists():
                continue
            im = ImageOps.exif_transpose(Image.open(ruta)).convert("RGB")
            im.save(destino, quality=calidad)
            nuevas.append(destino)
    return nuevas


def revisar_fotos(carpeta_fotos: Union[str, Path], carpeta_salida: Optional[Union[str, Path]] = None,
                  lado_min: int = 800, convertir_heic_a_jpg: bool = True) -> pd.DataFrame:
    """Inventario y control de las fotos antes del análisis.

    Revisa cada archivo de imagen y anota en la columna ``problemas``:
    * ``no se puede abrir``      archivo dañado o formato no compatible;
    * ``HEIC``                   formato del iPhone (se convierte a JPG si se pide);
    * ``baja resolución``        lado mayor < ``lado_min`` píxeles;
    * ``nombre con espacios/tildes``  puede dar problemas; ver ``corregir_nombres``;
    * ``duplicada de X``         mismo contenido que otra foto;
    * ``PNG/TIF``                se acepta, pero use el mismo formato en todo el lote.

    Si ``carpeta_salida`` se indica, guarda ``revision_fotos.csv`` allí.
    """
    from PIL import Image
    carpeta_fotos = Path(carpeta_fotos)
    if not carpeta_fotos.exists():
        raise FileNotFoundError(f"No existe la carpeta {carpeta_fotos}")
    heif_ok = _registrar_heif()
    if convertir_heic_a_jpg and any(p.suffix.lower() in EXT_HEIC for p in carpeta_fotos.iterdir()):
        if heif_ok:
            nuevas = convertir_heic(carpeta_fotos)
            if nuevas:
                print(f"Se convirtieron {len(nuevas)} fotos HEIC a JPG (los HEIC originales se conservan).")
        else:
            print("Hay fotos HEIC: instale pillow-heif (%pip install pillow-heif) o expórtelas como JPG.")

    filas, hashes = [], {}
    otros = []
    for ruta in sorted(carpeta_fotos.iterdir()):
        if ruta.is_dir() or ruta.name.startswith("."):
            continue
        ext = ruta.suffix.lower()
        if ext not in EXT_IMAGEN | EXT_HEIC:
            otros.append(ruta.name)
            continue
        fila = {"archivo": ruta.name, "formato": ext.lstrip("."), "MB": round(ruta.stat().st_size / 1e6, 2),
                "ancho": None, "alto": None, "problemas": []}
        if ext in EXT_HEIC:
            fila["problemas"].append("HEIC" + (" (convertida a JPG)" if ruta.with_suffix(".jpg").exists() else ""))
        try:
            with Image.open(ruta) as im:
                im.verify()
            with Image.open(ruta) as im:
                ancho, alto = im.size
                orient = im.getexif().get(274, 1)
            if orient in (5, 6, 7, 8):
                ancho, alto = alto, ancho
            fila["ancho"], fila["alto"] = ancho, alto
            if max(ancho, alto) < lado_min:
                fila["problemas"].append("baja resolución")
        except Exception:
            if ext not in EXT_HEIC or heif_ok:
                fila["problemas"].append("no se puede abrir")
        if not re.fullmatch(r"[A-Za-z0-9_\-]+\.[A-Za-z0-9]+", ruta.name):
            fila["problemas"].append("nombre con espacios/tildes")
        if ext in (".png", ".tif", ".tiff", ".bmp"):
            fila["problemas"].append("PNG/TIF")
        try:
            h = _md5(ruta)
            if h in hashes:
                fila["problemas"].append(f"duplicada de {hashes[h]}")
            else:
                hashes[h] = ruta.name
        except Exception:
            pass
        filas.append(fila)

    t = pd.DataFrame(filas)
    if t.empty:
        print(f"No hay imágenes en {carpeta_fotos}.")
        return t
    t["problemas"] = t["problemas"].apply(lambda l: "; ".join(l))
    t["usable"] = ~t["problemas"].str.contains("no se puede abrir|duplicada", regex=True) & \
        ~t["formato"].isin(["heic", "heif"])

    n = len(t)
    formatos = t["formato"].value_counts().to_dict()
    print(f"{n} imágenes en {carpeta_fotos}  |  formatos: {formatos}")
    if t["ancho"].notna().any():
        lados = t[["ancho", "alto"]].max(axis=1)
        print(f"Tamaño (lado mayor): {int(lados.min())}–{int(lados.max())} píxeles; "
              f"peso total {t['MB'].sum():.0f} MB")
    for clave in ["no se puede abrir", "duplicada", "baja resolución", "nombre con espacios/tildes", "HEIC", "PNG/TIF"]:
        k = int(t["problemas"].str.contains(clave, regex=False).sum())
        if k:
            print(f"  ⚠️ {clave}: {k}")
    if otros:
        print(f"  (se ignoraron {len(otros)} archivos que no son imágenes: {otros[:5]}{'…' if len(otros) > 5 else ''})")
    if len(set(formatos) - {"heic", "heif"}) > 1:
        print("  ⚠️ Hay varios formatos de imagen: el cuaderno usa PATRON para elegir cuáles analizar.")
    if carpeta_salida:
        Path(carpeta_salida).mkdir(parents=True, exist_ok=True)
        t.to_csv(Path(carpeta_salida) / "revision_fotos.csv", index=False)
    return t


def corregir_nombres(carpeta_fotos: Union[str, Path], aplicar: bool = False,
                     carpeta_registro: Optional[Union[str, Path]] = None) -> pd.DataFrame:
    """Propone nombres sin espacios, tildes ni símbolos (``aplicar=False``) o los
    aplica renombrando los archivos (``aplicar=True``). Guarda un registro
    ``cambios_de_nombre.csv`` (nombre anterior → nuevo) para no perder la
    trazabilidad con la libreta de campo."""
    carpeta_fotos = Path(carpeta_fotos)
    cambios = []
    usados = {p.name for p in carpeta_fotos.iterdir()}
    for ruta in sorted(carpeta_fotos.iterdir()):
        if ruta.is_dir() or not _es_imagen(ruta.name):
            continue
        if re.fullmatch(r"[A-Za-z0-9_\-]+\.[A-Za-z0-9]+", ruta.name):
            continue
        nuevo = nombre_seguro(ruta.name)
        destino = carpeta_fotos / nuevo
        i = 2
        while destino.name in usados and destino.name != ruta.name:
            destino = carpeta_fotos / f"{Path(nuevo).stem}_{i}{Path(nuevo).suffix}"
            i += 1
        usados.add(destino.name)
        cambios.append({"anterior": ruta.name, "nuevo": destino.name})
        if aplicar:
            ruta.rename(destino)
    t = pd.DataFrame(cambios, columns=["anterior", "nuevo"])
    if aplicar and len(t):
        reg = Path(carpeta_registro or carpeta_fotos) / "cambios_de_nombre.csv"
        previo = pd.read_csv(reg) if reg.exists() else pd.DataFrame(columns=["anterior", "nuevo"])
        pd.concat([previo, t]).to_csv(reg, index=False)
        print(f"{len(t)} archivos renombrados; registro en {reg}")
    elif len(t):
        print(f"{len(t)} archivos tienen nombres problemáticos (use aplicar=True para renombrarlos).")
    else:
        print("Todos los nombres de archivo están bien.")
    return t


def hoja_de_contacto(fotos: Iterable[Union[str, Path]], ncol: int = 8, max_fotos: int = 48,
                     guardar: Optional[Union[str, Path]] = None):
    """Mosaico de miniaturas con el nombre de cada foto."""
    import matplotlib.pyplot as plt
    from PIL import Image, ImageOps
    fotos = list(fotos)[:max_fotos]
    if not fotos:
        print("No hay fotos para mostrar.")
        return None
    nfil = int(np.ceil(len(fotos) / ncol))
    fig, axs = plt.subplots(nfil, ncol, figsize=(2.1 * ncol, 2.3 * nfil))
    axs = np.atleast_1d(axs).ravel()
    for ax in axs:
        ax.axis("off")
    for ax, f in zip(axs, fotos):
        try:
            im = ImageOps.exif_transpose(Image.open(f)).convert("RGB")
            im.thumbnail((300, 300))
            ax.imshow(im)
        except Exception:
            ax.text(0.5, 0.5, "no se puede\nabrir", ha="center", va="center", color="red")
        ax.set_title(Path(f).stem[:22], fontsize=7)
    fig.tight_layout()
    if guardar:
        fig.savefig(guardar, dpi=110, bbox_inches="tight")
    return fig


def plantilla_metadatos(carpeta_fotos: Union[str, Path], ruta: Union[str, Path], patron: str = "*",
                        fotos: Optional[Iterable[Union[str, Path]]] = None) -> pd.DataFrame:
    """Crea ``metadatos.csv`` con una fila por foto para completar en Excel o
    Google Sheets. Si ya existe, sólo agrega las fotos nuevas (no borra nada).
    ``fotos`` permite pasar la lista de fotos utilizables (tras ``revisar_fotos``)."""
    from .severidad import listar_imagenes
    ruta = Path(ruta)
    lista = list(fotos) if fotos is not None else listar_imagenes(carpeta_fotos, patron)
    nombres = [Path(p).stem for p in lista]
    if ruta.exists():
        t = pd.read_csv(ruta, dtype=str)
        nuevos = [n for n in nombres if n not in set(t["imagen"])]
        if nuevos:
            t = pd.concat([t, pd.DataFrame({"imagen": nuevos})], ignore_index=True)
            t.to_csv(ruta, index=False)
            print(f"metadatos.csv: se agregaron {len(nuevos)} fotos nuevas.")
        return t
    t = pd.DataFrame({c: [""] * len(nombres) for c in COLUMNAS_METADATOS})
    t["imagen"] = nombres
    t.to_csv(ruta, index=False)
    print(f"Se creó {ruta} con {len(nombres)} filas: complételo (fecha, lote, tratamiento…).")
    return t


def escribir_resumen(rutas: Dict[str, Path], texto: Dict[str, object]) -> Path:
    """Escribe ``06_resumen/resumen.txt`` con los parámetros y resultados clave."""
    lineas = [f"Resumen del análisis — {datetime.now():%Y-%m-%d %H:%M}", ""]
    for k, v in texto.items():
        lineas.append(f"{k}: {v}")
    destino = rutas["resumen"] / "resumen.txt"
    destino.write_text("\n".join(lineas), encoding="utf-8")
    return destino


# ---------------------------------------------------------------------------
# encontrar y vincular la carpeta de fotos en Google Drive
# ---------------------------------------------------------------------------

RAICES_DRIVE = ("/content/drive/MyDrive", "/content/drive/Shareddrives", "/content/drive/.shortcut-targets-by-id")


def buscar_carpetas_de_fotos(raices: Iterable[Union[str, Path]] = RAICES_DRIVE, profundidad: int = 4,
                             min_fotos: int = 3, limite_segundos: float = 120,
                             excluir: Iterable[str] = ("resultados", "procesadas", "1_sin_escala", "2_con_escala",
                                                       "3_con_escala", "0_sin_escala", "periodo_1", "periodo_2")
                             ) -> pd.DataFrame:
    """Recorre Google Drive (ya montado) y lista las carpetas que contienen fotos.

    Devuelve una tabla con el número de la carpeta, la ruta completa, cuántas
    imágenes tiene (por extensión), su tamaño y tres nombres de ejemplo,
    ordenada por número de fotos. Se omiten las carpetas de resultados del
    propio proyecto. En unidades muy grandes la búsqueda se detiene a los
    ``limite_segundos`` y lo avisa.
    """
    import os
    import time
    t0 = time.time()
    excluir = {e.lower() for e in excluir}
    filas, cortado = [], False
    for raiz in raices:
        raiz = Path(raiz)
        if not raiz.exists():
            continue
        base = len(raiz.parts)
        for dirpath, dirnames, filenames in os.walk(raiz):
            if time.time() - t0 > limite_segundos:
                cortado = True
                break
            nivel = len(Path(dirpath).parts) - base
            dirnames[:] = sorted(d for d in dirnames if not d.startswith(".") and d.lower() not in excluir)
            if nivel >= profundidad:
                dirnames[:] = []
            imgs = [f for f in filenames if Path(f).suffix.lower() in EXT_IMAGEN | EXT_HEIC and not f.startswith(".")]
            if len(imgs) >= min_fotos:
                try:
                    mb = sum(os.path.getsize(os.path.join(dirpath, f)) for f in imgs[:400]) / 1e6
                except OSError:
                    mb = float("nan")
                filas.append({"carpeta": dirpath, "fotos": len(imgs), "MB_aprox": round(mb, 0),
                              "ejemplos": ", ".join(sorted(imgs)[:3])})
    t = pd.DataFrame(filas, columns=["carpeta", "fotos", "MB_aprox", "ejemplos"])
    t = t.sort_values("fotos", ascending=False).reset_index(drop=True)
    t.index = t.index + 1
    t.index.name = "numero"
    if cortado:
        print(f"⚠️ La búsqueda se detuvo a los {limite_segundos:.0f} s: si no ve su carpeta, escriba su ruta.")
    return t


def copiar_fotos(origen: Union[str, Path], destino: Union[str, Path], patron: str = "*",
                 incluir_subcarpetas: bool = False) -> list:
    """Copia las imágenes de ``origen`` a ``destino`` (la carpeta ``fotos/`` del
    proyecto) sin modificar ni borrar los originales. No vuelve a copiar las
    que ya están (mismo nombre y tamaño). Con ``incluir_subcarpetas`` antepone
    el nombre de la subcarpeta al de la foto (``Lote 1_IMG_0001.jpg``)."""
    import fnmatch
    origen, destino = Path(origen), Path(destino)
    destino.mkdir(parents=True, exist_ok=True)
    archivos = origen.rglob("*") if incluir_subcarpetas else origen.iterdir()
    copiadas = []
    for f in sorted(archivos):
        if not f.is_file() or f.name.startswith(".") or f.suffix.lower() not in EXT_IMAGEN | EXT_HEIC:
            continue
        if not fnmatch.fnmatch(f.name.lower(), patron.lower()) and f.suffix.lower() not in EXT_HEIC:
            continue
        rel = f.relative_to(origen)
        nombre = "_".join(rel.parts) if incluir_subcarpetas and len(rel.parts) > 1 else f.name
        d = destino / nombre
        if d.exists() and d.stat().st_size == f.stat().st_size:
            continue
        shutil.copy2(f, _destino_libre(d))
        copiadas.append(d)
    print(f"{len(copiadas)} fotos copiadas a {destino}")
    return copiadas
