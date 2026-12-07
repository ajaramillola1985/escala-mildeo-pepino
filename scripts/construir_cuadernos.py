"""Genera los cuadernos .ipynb de la carpeta notebooks/ (para mantenimiento).

    python scripts/construir_cuadernos.py

Edite aquí el contenido y vuelva a ejecutar el script; así los cuadernos
quedan limpios (sin salidas) y consistentes entre sí.
"""
from pathlib import Path

import nbformat as nbf

RAIZ = Path(__file__).resolve().parents[1]
NB = RAIZ / "notebooks"
NB.mkdir(exist_ok=True)

USUARIO = "ajaramillola1985"  # usuario u organización de GitHub dueño del repositorio
REPO = "escala-mildeo-pepino"


def md(t):
    return nbf.v4.new_markdown_cell(t.strip())


def code(t):
    return nbf.v4.new_code_cell(t.strip())


def insignia(nombre):
    url = f"https://colab.research.google.com/github/{USUARIO}/{REPO}/blob/main/notebooks/{nombre}"
    return f"[![Abrir en Colab](https://colab.research.google.com/assets/colab-badge.svg)]({url})"


CONFIG = code(f'''
# @title ⚙️ Configuración (ejecute esta celda primero)
REPO_URL = "https://github.com/{USUARIO}/{REPO}"  # si hizo un fork, cambie el usuario

import os, sys
EN_COLAB = "google.colab" in sys.modules
if EN_COLAB:
    if not os.path.exists("/content/{REPO}/mildeo"):
        !rm -rf /content/{REPO}
        !git clone -q {{REPO_URL}} /content/{REPO}
    if not os.path.exists("/content/{REPO}/mildeo"):
        raise RuntimeError(
            f"No se pudo clonar {{REPO_URL}}. Verifique que la dirección sea correcta y que el "
            "repositorio sea público (GitHub → Settings → General → Danger Zone → Change visibility)."
        )
    os.chdir("/content/{REPO}")
    %pip install -q -r requirements.txt
elif os.path.basename(os.getcwd()) == "notebooks":
    os.chdir("..")
sys.path.insert(0, os.getcwd())
RAIZ_REPO = os.getcwd()   # carpeta del repositorio (scripts de R incluidos)

import numpy as np, pandas as pd, matplotlib.pyplot as plt
import mildeo as md
print("mildeo", md.__version__, "| carpeta de trabajo:", os.getcwd())
''')

DRIVE = code('''
# @title 📁 (Opcional) Conectar Google Drive para usar sus propias fotos
USAR_DRIVE = False  # @param {type:"boolean"}
if USAR_DRIVE and EN_COLAB:
    from google.colab import drive
    drive.mount("/content/drive")
''')


def guardar(nombre, celdas, kernel="python3"):
    nb = nbf.v4.new_notebook()
    nb.cells = celdas
    if kernel == "python3":
        nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
        nb.metadata["language_info"] = {"name": "python"}
    else:
        nb.metadata["kernelspec"] = {"name": "ir", "display_name": "R", "language": "R"}
        nb.metadata["language_info"] = {"name": "R"}
    nb.metadata["colab"] = {"provenance": [], "toc_visible": True}
    nbf.write(nb, NB / nombre)
    print("escrito", NB / nombre)


# ---------------------------------------------------------------------------
# 00 inicio rápido
# ---------------------------------------------------------------------------
guardar("00_inicio_rapido.ipynb", [
    md(f"""
# 00 · Inicio rápido: de la foto a la escala diagramática en 5 minutos
{insignia("00_inicio_rapido.ipynb")}

Este cuaderno recorre **todo el flujo** con las imágenes de ejemplo del
repositorio (hojas **sintéticas** de pepino con mildeo velloso cuya severidad
real se conoce exactamente):

1. Paletas de color → modelo de segmentación (método de *pliman*).
2. Severidad (% de área foliar afectada) de un lote de fotos.
3. Comprobación contra la severidad verdadera (concordancia de Lin).
4. Escala diagramática.
5. Validación con evaluadores (datos simulados).

Para trabajar con **sus fotos de campo** siga los cuadernos 01 → 02 → 03 → 04 y el
`docs/MANUAL_DE_USO.md`.
"""),
    CONFIG,
    md("## 1. Paletas y modelo de segmentación"),
    code('''
PAL = "datos/ejemplo/paletas"
sano    = md.leer_paleta(f"{PAL}/sano.png")
sintoma = md.leer_paleta(f"{PAL}/sintoma.png")
fondo   = md.leer_paleta(f"{PAL}/fondo.png")
modelo = md.ModeloPaletas(sano=sano, sintoma=sintoma, fondo=fondo)
print("Exactitud sobre las paletas:", modelo.precision_entrenamiento())
'''),
    md("## 2. Severidad de una hoja"),
    code('''
res = md.medir_severidad("datos/ejemplo/fotos/hoja_030.jpg", modelo)
print(res.a_dict())
res.mostrar();
'''),
    md("## 3. Lote completo y comprobación contra la severidad verdadera"),
    code('''
tabla = md.medir_lote("datos/ejemplo/fotos", modelo, patron="*.jpg",
                      guardar_procesadas="resultados/ejemplo/procesadas")
real = pd.read_csv("datos/ejemplo/fotos/severidad_real.csv")
comp = tabla.merge(real, left_on="imagen", right_on="hoja")
print(pd.Series(md.lin_ccc(comp["real"], comp["severidad"])).round(3))
plt.scatter(comp["real"], comp["severidad"]); plt.plot([0, 60], [0, 60], "k--")
plt.xlabel("Severidad verdadera (%)"); plt.ylabel("Severidad medida (%)");
'''),
    md("## 4. Escala diagramática"),
    code('''
niveles = md.niveles_sugeridos(tabla["severidad"].min(), tabla["severidad"].max(), metodo="mixto")
print("Niveles propuestos:", niveles)
seleccion = md.seleccionar_por_niveles(tabla, niveles)
display(seleccion[["nivel_objetivo", "imagen", "severidad", "diferencia", "aceptable"]])
md.dibujar_escala(seleccion, modelo, estilo="original", guardar="resultados/ejemplo/escala_original");
'''),
    md("## 5. Validación (estimaciones simuladas de 15 evaluadores)"),
    code('''
from mildeo.validacion import resumen_sesiones, graficar_concordancia
est = pd.read_csv("datos/ejemplo/evaluadores_simulados.csv")
tab = md.evaluar_evaluadores(est, real)
display(resumen_sesiones(tab)[["rho_c", "r", "Cb", "EAM"]])
display(md.comparar_sesiones(tab, "1_sin_escala", "2_con_escala").round(4))
graficar_concordancia(est, real);
'''),
    md("""
**Siguiente paso:** abra `01_construir_paletas.ipynb` para construir las
paletas con sus propias fotos.
"""),
])

# ---------------------------------------------------------------------------
# 01 construcción de paletas
# ---------------------------------------------------------------------------
guardar("01_construir_paletas.ipynb", [
    md(f"""
# 01 · Construcción de paletas de color
{insignia("01_construir_paletas.ipynb")}

Una **paleta** es una muestra de píxeles de una clase: **tejido sano**,
**síntoma** y **fondo**. Con ellas se ajustan los modelos que clasifican cada
píxel de las fotos, igual que en `pliman::measure_disease()`. Si las paletas son
malas, la severidad medida también lo será, por buena que sea la foto.

Este cuaderno sigue el protocolo de la sección 5 del manual:

1. Definir qué es síntoma.
2. Elegir fotos de referencia que cubran la variación del lote.
3. Tomar muestras con uno o varios métodos:
   * **A. Agrupamiento de colores** (recomendado en Colab): la foto se divide en
     grupos de color y usted decide a qué clase pertenece cada grupo.
   * **B. Recortes** hechos con un editor de imágenes (como en pliman).
   * **C. Rectángulos** por coordenadas o con el selector interactivo.
4. Limpiar y revisar el muestrario.
5. Diagnosticar: validación cruzada y gráficos de solapamiento.
6. Probar en fotos nuevas con el **mapa de incertidumbre** y refinar.
7. Guardar las paletas, el registro y el modelo.

Por defecto usa las fotos sintéticas de ejemplo.
"""),
    CONFIG,
    DRIVE,
    md("""
## 1. Definiciones (escríbalas antes de tomar muestras)

La definición de síntoma cambia la severidad: decídala una vez, escríbala en
la metodología y úsela igual en todas las fotos.
"""),
    code('''
ENFERMEDAD         = "velloso"   # @param ["velloso", "polvoso"]
FONDO              = "azul"      # @param ["azul", "negro", "blanco"]
DEFINICION_SINTOMA = "Lesiones angulares cloróticas (amarillas) y necróticas (café) en el haz"  # @param {type:"string"}
PERSONA            = "iniciales"  # @param {type:"string"}
CARPETA_FOTOS      = "datos/ejemplo/fotos"         # @param {type:"string"}
PATRON             = "*.jpg"                       # @param {type:"string"}
CARPETA_PALETAS    = "resultados/mi_ensayo/paletas"  # @param {type:"string"}
# Ejemplo de oídio: ENFERMEDAD="polvoso", CARPETA_FOTOS="datos/ejemplo/oidio/fotos"

from mildeo.severidad import listar_imagenes
fotos = listar_imagenes(CARPETA_FOTOS, PATRON)
os.makedirs(CARPETA_PALETAS, exist_ok=True)
coleccion = md.ColectorPaletas(definicion_sintoma=DEFINICION_SINTOMA, enfermedad=ENFERMEDAD)
print(len(fotos), "fotos en", CARPETA_FOTOS)
'''),
    md("""
## 2. Fotos de referencia

Las muestras deben salir de **varias fotos** (6-10): claras y oscuras, con
poco y con mucho síntoma, de distintas fechas y lotes. La función propone fotos
repartidas a lo largo de esos gradientes; cámbielas si conoce mejor su lote.
Deje otras fotos **fuera** para probar las paletas (paso 6).
"""),
    code('''
N_REFERENCIA = 6        # @param {type:"integer"}
FOTOS_REFERENCIA = ""   # @param {type:"string"}
# @markdown `FOTOS_REFERENCIA`: nombres sin extensión separados por comas (p. ej. `IMG_035, IMG_019, IMG_067`).
# @markdown Vacío = el cuaderno elige `N_REFERENCIA` fotos automáticamente.
from pathlib import Path
from PIL import Image
por_nombre = {f.stem: f for f in fotos}
elegidas = [n.strip() for n in FOTOS_REFERENCIA.split(",") if n.strip()]
if elegidas:
    faltan = [n for n in elegidas if n not in por_nombre]
    if faltan:
        raise ValueError("No están en CARPETA_FOTOS: " + ", ".join(faltan))
    referencia = [por_nombre[n] for n in elegidas]
else:
    referencia = md.elegir_fotos_referencia(fotos, n=N_REFERENCIA)
fig, axs = plt.subplots(1, len(referencia), figsize=(3 * len(referencia), 3))
for ax, f in zip(np.atleast_1d(axs), referencia):
    ax.imshow(Image.open(f)); ax.set_title(f.stem, fontsize=9); ax.axis("off")
prueba = [f for f in fotos if f not in referencia]
print("Fotos de referencia:", [f.stem for f in referencia])
'''),
    md("""
## 3A. Muestras por agrupamiento de colores (k-medias)

Para cada foto de referencia, la hoja se divide en `K` grupos de color y el
fondo en 2. El cuaderno **sugiere** la clase de cada grupo, pero la decisión
es suya: revise cada figura.

* Un grupo que mezcla verde con amarillo o café → aumente `K`.
* Grupos de **transición** (borde hoja-fondo, halos difusos) → `"descartar"`.
* Se excluyen 2 píxeles del borde de cada región (`EROSION`) para no tomar
  colores de transición.
"""),
    code('''
K = 8        # @param {type:"integer"}
EROSION = 2  # @param {type:"integer"}
agrupamientos, sugerencias = {}, {}
for f in referencia:
    ag = md.agrupar_colores(f, k=K, nombre=f.stem)
    agrupamientos[f.stem] = ag
    sugerencias[f.stem] = ag.sugerir_asignacion(fondo=FONDO, enfermedad=ENFERMEDAD)
    ag.mostrar(sugerencias[f.stem]); plt.show()
    print(f.stem, sugerencias[f.stem])
'''),
    md("""
**Corrija aquí** las asignaciones que no estén bien. Copie la línea impresa
bajo la figura y cambie los números de grupo. Ejemplo:

```python
CORRECCIONES = {
    "hoja_014": {"sano": [2, 3, 4, 5, 6, 7], "sintoma": [0, 1], "fondo": [8, 9], "descartar": []},
}
```
"""),
    code('''
CORRECCIONES = {}
for nombre, ag in agrupamientos.items():
    coleccion.quitar(origen=nombre)   # se puede ejecutar varias veces sin duplicar muestras
    asignacion = CORRECCIONES.get(nombre, sugerencias[nombre])
    coleccion.agregar_varias(ag.paletas(asignacion, erosion=EROSION),
                             origen=nombre, persona=PERSONA, metodo="k-medias")
coleccion.resumen()
'''),
    md("""
## 3B. (Opcional) Recortes hechos con un editor de imágenes

Es el método clásico de pliman. En GIMP, Paint, Fotos o ImageJ:

1. Abra una foto de referencia y amplíe (zoom) al 200-400 %.
2. Seleccione un rectángulo **dentro** de una zona de una sola clase, sin
   tocar bordes. Copie y pegue como imagen nueva.
3. Guarde como PNG con el prefijo de la clase: `sano_01.png`,
   `sintoma_amarillo_01.png`, `sintoma_cafe_01.png`, `fondo_01.png`…
4. Repita en varias fotos y súbalos a una carpeta (Drive o panel de archivos
   de Colab).

Los píxeles blancos puros de relleno se descartan solos.
"""),
    code('''
CARPETA_RECORTES = ""  # @param {type:"string"}
if CARPETA_RECORTES:
    recortes = md.leer_recortes(CARPETA_RECORTES)
    coleccion.agregar_varias(recortes, origen="recortes_editor", persona=PERSONA, metodo="editor")
    print({c: len(p) for c, p in recortes.items()})
'''),
    md("""
## 3C. (Opcional) Rectángulos por coordenadas o con el selector

Sirve para agregar colores que faltan, por ejemplo zonas que el mapa de
incertidumbre del paso 6 marcó como dudosas.
"""),
    code('''
from mildeo.visualizacion import mostrar_con_cuadricula, dibujar_cajas, selector_paletas
FOTO_CAJAS = ""   # @param {type:"string"}
# @markdown Nombre de la foto sin extensión (vacío = la primera de referencia). Escriba los rectángulos en `CAJAS`.
CAJAS = {"sano": [], "sintoma": [], "fondo": []}   # p. ej. {"sintoma": [(410, 300, 430, 320)]}
f_cajas = {f.stem: f for f in fotos}.get(FOTO_CAJAS.strip(), referencia[0])
img_cajas = md.leer_imagen(f_cajas)
coleccion.quitar(origen=f_cajas.stem + "_cajas")   # re-ejecutar reemplaza, no duplica
if any(CAJAS.values()):
    dibujar_cajas(img_cajas, CAJAS)
    for clase, lista in CAJAS.items():
        if lista:
            coleccion.agregar(clase, md.paleta_desde_cajas(img_cajas, lista),
                              origen=f_cajas.stem + "_cajas", persona=PERSONA, metodo="cajas")
    display(coleccion.resumen())
else:
    mostrar_con_cuadricula(img_cajas, paso=50);
# Selector interactivo: cajas_sel = selector_paletas(img_cajas)  y luego
# coleccion.agregar("sintoma", md.paleta_desde_cajas(img_cajas, cajas_sel["sintoma"]), origen=FOTO_CAJAS.stem)
'''),
    md("""
## 4. Unir, limpiar y revisar el muestrario

`paletas()` toma como máximo `N_POR_FOTO` píxeles de cada foto, para que todas
pesen parecido. Después se pueden retirar reflejos (brillo muy alto en
"sano") y sombras (brillo muy bajo en "síntoma").

En el muestrario **no debe aparecer** ningún color ajeno a la clase: verde en
"síntoma", amarillo en "sano", azul en "hoja", etc.
"""),
    code('''
N_POR_FOTO = 3000          # @param {type:"integer"}
BRILLO_MAX_SANO = 0.95     # @param {type:"number"}
BRILLO_MIN_SINTOMA = 0.05  # @param {type:"number"}
paletas = coleccion.paletas(n_por_origen=N_POR_FOTO)
paletas["sano"] = md.filtrar_paleta(paletas["sano"], brillo_max=BRILLO_MAX_SANO)
paletas["sintoma"] = md.filtrar_paleta(paletas["sintoma"], brillo_min=BRILLO_MIN_SINTOMA)
md.mostrar_paletas(paletas);
'''),
    md("""
## 5. Diagnóstico

* **Exactitud con validación cruzada** de los dos modelos (fondo vs. hoja y
  sano vs. síntoma). Meta: ≥ 0.97 en ambos y en cada clase.
* **Gráficos**: las nubes de cada clase deben estar separadas. Si se solapan,
  hay colores ambiguos: revise la asignación de grupos, retire esos píxeles o
  pruebe `VARIABLES = "RGB+HSV"`.
"""),
    code('''
VARIABLES = "RGB"  # @param ["RGB", "RGB+HSV"]
diag, _ = md.diagnostico_paletas(paletas, variables=VARIABLES)
diag
'''),
    md("""
## 6. Probar en fotos que no se usaron para las paletas

El **mapa de incertidumbre** marca los píxeles con probabilidad entre 0.2 y
0.8: amarillo = duda entre sano y síntoma; cian = duda entre hoja y fondo.
Unos pocos píxeles dudosos en el borde de las lesiones son normales. Si
aparecen **zonas** dudosas (reflejos, sombras, halos, nervaduras claras):

1. tome muestras de esas zonas con el paso 3C, asignándolas a la clase
   correcta;
2. vuelva a ejecutar los pasos 4 a 6.
"""),
    code('''
modelo = md.ModeloPaletas(paletas["sano"], paletas["sintoma"], paletas.get("fondo"), variables=VARIABLES)
rng = np.random.default_rng(0)
fotos_prueba = list(rng.choice(prueba, size=min(3, len(prueba)), replace=False))
for f in fotos_prueba:
    _, pct = md.mapa_incertidumbre(modelo, f); plt.show()
    md.medir_severidad(f, modelo).mostrar(); plt.show()
'''),
    md("""
## 7. Guardar

Se guardan:

* `sano.png`, `sintoma.png`, `fondo.png` — también sirven en R con
  `pliman::image_import()`;
* `registro_paletas.json` — enfermedad, definición de síntoma, fecha y número
  de píxeles por foto, persona y método (para la sección de métodos);
* `modelo_segmentacion.npz` — el modelo listo para el cuaderno 02.

Si varias personas hacen paletas, cada una puede guardar las suyas y luego
combinarlas con `ColectorPaletas` (la paleta compuesta suele funcionar mejor).
"""),
    code('''
for clase, px in paletas.items():
    md.guardar_paleta(px, f"{CARPETA_PALETAS}/{clase}.png")
import json, datetime
registro = {
    "fecha": datetime.date.today().isoformat(), "enfermedad": ENFERMEDAD, "fondo": FONDO,
    "definicion_sintoma": DEFINICION_SINTOMA, "variables": VARIABLES,
    "filtros": {"brillo_max_sano": BRILLO_MAX_SANO, "brillo_min_sintoma": BRILLO_MIN_SINTOMA},
    "pixeles_por_clase": {c: int(len(p)) for c, p in paletas.items()},
    "diagnostico": json.loads(diag.to_json(orient="records")),  # NaN -> null
    "muestras": coleccion.resumen().to_dict("records"),
}
with open(f"{CARPETA_PALETAS}/registro_paletas.json", "w", encoding="utf-8") as fh:
    json.dump(registro, fh, ensure_ascii=False, indent=2)
modelo.guardar(f"{CARPETA_PALETAS}/modelo_segmentacion.npz")
print(sorted(os.listdir(CARPETA_PALETAS)))
'''),
    md("""
## 8. Medir todas las fotos con estas paletas

Lee las paletas **guardadas** en `CARPETA_PALETAS` (no las de la memoria), así
que funciona aunque Colab se haya reiniciado: basta con ejecutar antes la
configuración, Drive y las definiciones. Mide todas las fotos y guarda
`severidad.csv` y una galería de control junto a las paletas.
"""),
    code('''
# @title 📊 8. Medir todas las fotos con las paletas guardadas
import mildeo.paneles as pn
P = pn.cargar_paletas_de_carpeta(CARPETA_PALETAS)
faltan = [c for c in ("sano", "sintoma", "fondo") if c not in P["pixeles"]]
if faltan:
    raise RuntimeError(f"En {CARPETA_PALETAS} faltan: {', '.join(faltan)}. Ejecute antes el paso 7 (Guardar).")
modelo_final = md.ModeloPaletas(P["pixeles"]["sano"], P["pixeles"]["sintoma"], P["pixeles"]["fondo"])
print("Paletas:", CARPETA_PALETAS, "· exactitud", {k: round(v, 3) for k, v in modelo_final.precision_entrenamiento().items()})
carpeta_proc = Path(CARPETA_PALETAS) / "procesadas"
tabla = md.medir_lote(fotos, modelo_final, guardar_procesadas=carpeta_proc)
tabla = tabla.sort_values("severidad").reset_index(drop=True)
tabla.to_csv(Path(CARPETA_PALETAS) / "severidad.csv", index=False)
pn.grafico_severidad(tabla, guardar=Path(CARPETA_PALETAS) / "grafico_A_severidad.png"); plt.show()
print(f"{len(tabla)} hojas · media {tabla.severidad.mean():.2f} % · mín {tabla.severidad.min():.2f} · máx {tabla.severidad.max():.2f}")
print("Guardado:", Path(CARPETA_PALETAS) / "severidad.csv")
'''),
])

# ---------------------------------------------------------------------------
# 02 medición de severidad
# ---------------------------------------------------------------------------
guardar("02_medir_severidad.ipynb", [
    md(f"""
# 02 · Medición de severidad
{insignia("02_medir_severidad.ipynb")}

Equivalente en Python de `pliman::measure_disease()`. Usa las paletas
construidas en el cuaderno 01. Si todavía no las tiene, use las de ejemplo.

**Antes de empezar** lea el *Protocolo fotográfico* del manual (sección 4).
"""),
    CONFIG,
    DRIVE,
    code('''
# @title 📷 Carpetas
CARPETA_FOTOS   = "datos/ejemplo/fotos"            # @param {type:"string"}
PATRON          = "*.jpg"                          # @param {type:"string"}
CARPETA_PALETAS = "resultados/mi_ensayo/paletas"   # @param {type:"string"}
CARPETA_SALIDA  = "resultados/mi_ensayo"           # @param {type:"string"}
MAX_LADO        = 1600                             # @param {type:"integer"}
# Con Drive: CARPETA_FOTOS = "/content/drive/MyDrive/mildeo_pepino/fotos"

from mildeo.severidad import listar_imagenes
fotos = listar_imagenes(CARPETA_FOTOS, PATRON)
print(len(fotos), "fotos encontradas; primeras:", [f.name for f in fotos[:5]])
os.makedirs(CARPETA_SALIDA, exist_ok=True)
if not os.path.exists(f"{CARPETA_PALETAS}/sano.png"):
    print("No se encontraron paletas en", CARPETA_PALETAS, "→ se usan las de ejemplo.")
    CARPETA_PALETAS = "datos/ejemplo/paletas"
'''),
    md("""
## 1. Modelo de segmentación

Se ajusta con las paletas. `precision_entrenamiento()` debe ser cercana a 1.
Ajuste `filtro` y `area_min_lesion` según la resolución de sus fotos (manual,
sección 6.1).
"""),
    code('''
sano    = md.leer_paleta(f"{CARPETA_PALETAS}/sano.png")
sintoma = md.leer_paleta(f"{CARPETA_PALETAS}/sintoma.png")
fondo   = md.leer_paleta(f"{CARPETA_PALETAS}/fondo.png")
modelo = md.ModeloPaletas(sano=sano, sintoma=sintoma, fondo=fondo,
                          filtro=5,             # filtro de mediana (píxeles)
                          area_min_lesion=20,   # lesiones menores = ruido
                          variables="RGB")      # o "RGB+HSV" (use la misma del cuaderno 01)
print(modelo.precision_entrenamiento())
modelo.guardar(f"{CARPETA_SALIDA}/modelo_segmentacion.npz")

for f in fotos[:: max(len(fotos) // 4, 1)][:4]:   # revise varias fotos
    md.medir_severidad(f, modelo, max_lado=MAX_LADO).mostrar(estilo="color")
'''),
    md("""
### (Opcional) Método por índices, sin paletas
Útil para explorar o para docencia. En fotos reales el umbral de Otsu puede
fallar con severidades muy bajas (divide el tejido sano en dos grupos);
compare siempre con el método de paletas.
"""),
    code('''
modelo_ind = md.ModeloIndices(indice_hoja="B", indice_sintoma="GLI")  # oídio: indice_sintoma="S"
md.medir_severidad(fotos[0], modelo_ind, max_lado=MAX_LADO).mostrar();
print("Umbrales usados:", modelo_ind.ultimo_umbral)
'''),
    md("""
## 2. Analizar todas las fotos

* `por_hoja=True` si hay varias hojas por foto (como `measure_disease_byl()`).
* `px_por_cm`: si fotografió una regla, para reportar áreas en cm².
"""),
    code('''
tabla = md.medir_lote(fotos, modelo, por_hoja=False, max_lado=MAX_LADO,
                      guardar_procesadas=f"{CARPETA_SALIDA}/procesadas")
tabla.to_csv(f"{CARPETA_SALIDA}/severidad.csv", index=False)
display(tabla.describe().round(2))
tabla["severidad"].plot.hist(bins=20, edgecolor="k"); plt.xlabel("Severidad (%)");
'''),
    md("""
## 3. Control de calidad (obligatorio)

Revise **todas** las imágenes de `procesadas/`. Descarte o corrija las fotos
con sombras, reflejos o fondo mal segmentado. Si son muchas, vuelva al
cuaderno 01 y mejore las paletas. Un mosaico ayuda a revisarlas rápido:
"""),
    code('''
from PIL import Image
proc = sorted(os.listdir(f"{CARPETA_SALIDA}/procesadas"))[:24]
fig, axs = plt.subplots(4, 6, figsize=(18, 12))
for ax in axs.ravel(): ax.axis("off")
for ax, p in zip(axs.ravel(), proc):
    ax.imshow(Image.open(f"{CARPETA_SALIDA}/procesadas/{p}"))
    sev = tabla.loc[tabla.imagen == p[5:-4], "severidad"]
    ax.set_title(f"{p[5:-4]}  {sev.iloc[0]:.1f}%" if len(sev) else p, fontsize=9)
fig.tight_layout()
'''),
    code('''
if EN_COLAB and not CARPETA_SALIDA.startswith("/content/drive"):
    !zip -qr /content/resultados.zip {CARPETA_SALIDA}
    from google.colab import files
    files.download("/content/resultados.zip")
'''),
])
# ---------------------------------------------------------------------------
# 03 escala diagramática
# ---------------------------------------------------------------------------
guardar("03_escala_diagramatica.ipynb", [
    md(f"""
# 03 · Construcción de la escala diagramática (SAD)
{insignia("03_escala_diagramatica.ipynb")}

Usa la tabla `severidad.csv` y el modelo del cuaderno 02. Equivale a
`pliman::sad()`, con la opción adicional de elegir niveles objetivo según las
recomendaciones actuales (Del Ponte et al., 2017).
"""),
    CONFIG,
    DRIVE,
    code('''
CARPETA_SALIDA = "resultados/mi_ensayo"  # @param {type:"string"}
ruta_tabla  = f"{CARPETA_SALIDA}/severidad.csv"
ruta_modelo = f"{CARPETA_SALIDA}/modelo_segmentacion.npz"

if os.path.exists(ruta_tabla) and os.path.exists(ruta_modelo):
    tabla  = pd.read_csv(ruta_tabla)
    modelo = md.cargar_modelo(ruta_modelo)
else:  # sin resultados previos: se usan los datos de ejemplo
    print("No se encontró el cuaderno 02 ejecutado; se usan los datos de ejemplo.")
    pal = "datos/ejemplo/paletas"
    modelo = md.ModeloPaletas(md.leer_paleta(f"{pal}/sano.png"), md.leer_paleta(f"{pal}/sintoma.png"),
                              md.leer_paleta(f"{pal}/fondo.png"))
    tabla = md.medir_lote("datos/ejemplo/fotos", modelo, patron="*.jpg", progreso=False)
os.makedirs(CARPETA_SALIDA, exist_ok=True)
tabla = tabla[tabla["severidad"] > 0]          # las hojas sanas no entran en la escala
print(len(tabla), "hojas | severidad mín = %.2f %% | máx = %.2f %%" % (tabla.severidad.min(), tabla.severidad.max()))
'''),
    md("""
## 1. Elegir los niveles

* `"mixto"` (recomendado): niveles extra bajo 10 % + incrementos lineales ≤ 15 %.
* `"lineal"`, `"logaritmico"`: para comparar.
* O escriba niveles propios, por ejemplo los de González-Acevedo et al. (2026):
  `[2, 4, 8, 16, 24, 32, 40, 47]`.

El máximo debe ser la mayor severidad **observada en campo**, no 100 %.
"""),
    code('''
METODO = "mixto"  # @param ["mixto", "lineal", "logaritmico", "manual"]
NIVELES_MANUALES = [2, 4, 8, 16, 24, 32, 40, 47]
smin, smax = tabla.severidad.min(), tabla.severidad.max()
niveles = NIVELES_MANUALES if METODO == "manual" else md.niveles_sugeridos(smin, smax, METODO)
print("Niveles:", niveles)
'''),
    md("## 2. Seleccionar las hojas reales más cercanas a cada nivel"),
    code('''
seleccion = md.seleccionar_por_niveles(tabla, niveles, tolerancia_rel=0.25, tolerancia_abs=1.0)
display(seleccion[["nivel_objetivo", "imagen", "severidad", "diferencia", "aceptable"]])
if not seleccion["aceptable"].all():
    print("⚠️ Algunos niveles no tienen una hoja cercana: fotografíe más hojas en ese rango "
          "o use el valor real de la hoja elegida como nivel.")
seleccion.to_csv(f"{CARPETA_SALIDA}/escala_seleccion.csv", index=False)
'''),
    md("""
Puede **reemplazar** una hoja si su segmentación o su aspecto no son
representativos (lesiones atípicas, daño mecánico). Cambie el nombre en
`seleccion` o elimine la foto de `tabla` y repita la celda anterior.

Como alternativa, la selección equiespaciada de `pliman::sad()`:
"""),
    code('''
sel_pliman = md.seleccionar_hojas_pliman(tabla, n=8)
display(sel_pliman[["imagen", "severidad"]])
'''),
    md("## 3. Dibujar la escala en tres estilos"),
    code('''
TITULO = "Escala diagramática del mildeo velloso del pepino"  # @param {type:"string"}
for estilo in ["original", "color", "esquema"]:
    md.dibujar_escala(seleccion, modelo, estilo=estilo, ncol=4, titulo=TITULO,
                      guardar=f"{CARPETA_SALIDA}/escala_{estilo}")
    plt.show()
print("Archivos PNG (300 dpi) y PDF en", CARPETA_SALIDA)
'''),
    md("""
## 4. Siguiente paso
La escala **no está lista para usar hasta validarla** con evaluadores
(cuaderno 04). Prepare con ella ~50 imágenes de hojas que cubran todo el
rango y cuya severidad real ya midió.
"""),
])

# ---------------------------------------------------------------------------
# 04 validación
# ---------------------------------------------------------------------------
guardar("04_validacion_escala.ipynb", [
    md(f"""
# 04 · Validación de la escala con evaluadores
{insignia("04_validacion_escala.ipynb")}

1. Preparar sesiones (imágenes en orden aleatorio con nombres neutros).
2. Recoger las estimaciones (sin escala y con escala).
3. Calcular exactitud, precisión y confiabilidad: concordancia de Lin
   (ρc = r · Cb), regresión, error absoluto, ICC y R² entre evaluadores.
"""),
    CONFIG,
    DRIVE,
    md("## 1. Preparar las sesiones de evaluación"),
    code('''
CARPETA_SALIDA = "resultados/validacion"   # @param {type:"string"}
CARPETA_FOTOS  = "datos/ejemplo/fotos"     # @param {type:"string"}
EVALUADORES = [f"E{i:02d}" for i in range(1, 16)]

from mildeo.severidad import listar_imagenes
from mildeo.validacion import preparar_sesion, decodificar_registro
fotos_val = listar_imagenes(CARPETA_FOTOS, "*.jpg")[:50]
for k, sesion in enumerate(["1_sin_escala", "2_con_escala", "3_con_escala"], start=1):
    preparar_sesion(fotos_val, CARPETA_SALIDA, sesion, EVALUADORES, semilla=100 + k)
print(sorted(os.listdir(CARPETA_SALIDA)))
'''),
    md("""
Proyecte cada carpeta de imágenes (`1_sin_escala/`, …) en orden numérico,
con un tiempo fijo por imagen (p. ej. 20-30 s). Cada evaluador anota la
severidad en % (0-100) en `registro_<sesion>.csv` (o en una hoja de
cálculo/formulario con las mismas columnas). En las sesiones con escala, el
evaluador tiene la escala impresa a la vista.

## 2. Cargar las estimaciones

Aquí se usan **datos simulados**. Para sus datos, decodifique cada registro
con su clave y concaténelos.
"""),
    code('''
USAR_SIMULADOS = True  # @param {type:"boolean"}
if USAR_SIMULADOS:
    estimaciones = pd.read_csv("datos/ejemplo/evaluadores_simulados.csv")
else:
    partes = []
    for sesion in ["1_sin_escala", "2_con_escala", "3_con_escala"]:
        reg = pd.read_csv(f"{CARPETA_SALIDA}/registro_{sesion}.csv")
        clave = pd.read_csv(f"{CARPETA_SALIDA}/clave_{sesion}.csv")
        partes.append(decodificar_registro(reg, clave))
    estimaciones = pd.concat(partes, ignore_index=True)

# Severidad real: medida por análisis de imágenes (cuaderno 02)
reales = pd.read_csv("datos/ejemplo/fotos/severidad_real.csv")   # columnas: hoja, real
# Para sus datos: reales = pd.read_csv(".../severidad.csv").rename(columns={"imagen": "hoja", "severidad": "real"})
display(estimaciones.head())
'''),
    md("## 3. Exactitud y precisión por evaluador"),
    code('''
from mildeo.validacion import resumen_sesiones, graficar_concordancia
tab = md.evaluar_evaluadores(estimaciones, reales)
tab.round(3).to_csv(f"{CARPETA_SALIDA}/estadisticos_por_evaluador.csv", index=False)
display(resumen_sesiones(tab))
'''),
    code('''
graficar_concordancia(estimaciones, reales).savefig(f"{CARPETA_SALIDA}/concordancia.png", dpi=200)
'''),
    md("""
## 4. ¿Mejora la escala las estimaciones?
Prueba t pareada y Wilcoxon (mismos evaluadores) entre la sesión sin escala y
cada sesión con escala. Esperado: ρc, r y Cb suben; |u| y el error bajan;
v y b se acercan a 1; a se acerca a 0.
"""),
    code('''
for s in ["2_con_escala", "3_con_escala"]:
    print("1_sin_escala vs", s)
    display(md.comparar_sesiones(tab, "1_sin_escala", s).round(4))
'''),
    md("## 5. Confiabilidad entre evaluadores (reproducibilidad)"),
    code('''
filas = []
for s in sorted(estimaciones.sesion.unique()):
    r2 = md.r2_entre_evaluadores(estimaciones, s)
    filas.append({"sesion": s, "ICC(2,1)": md.icc_2_1(estimaciones, s),
                  "R2_medio_parejas": r2["media"], "prop_parejas_R2>0.90": r2["prop_mayor_0.90"]})
pd.DataFrame(filas).round(3)
'''),
    md("""
## 6. Cómo reportar
Tabla con media (desviación estándar) de ρc, r, Cb, v, u, a, b y EAM por
sesión; valores p de las comparaciones; ICC por sesión; gráfico de
concordancia. Vea la sección 8 del manual para la interpretación.
"""),
])

# ---------------------------------------------------------------------------
# 05 R / pliman
# ---------------------------------------------------------------------------
guardar("05_comparacion_pliman_R.ipynb", [
    md(f"""
# 05 · Comprobación con pliman en R
{insignia("05_comparacion_pliman_R.ipynb")}

**Abra este cuaderno con el entorno de ejecución R** (Colab: *Entorno de
ejecución → Cambiar tipo de entorno de ejecución → R*).

Mide la severidad de las mismas fotos con `pliman::measure_disease()` y las
mismas paletas, y genera `sad()`. Luego compare con los resultados de Python
(concordancia de Lin) para documentar que la implementación es equivalente.
La instalación de pliman en Colab puede tardar varios minutos.
"""),
    code(f'''
if (!dir.exists("/content/{REPO}")) system("git clone -q https://github.com/{USUARIO}/{REPO} /content/{REPO}")
setwd("/content/{REPO}")
if (!requireNamespace("pliman", quietly = TRUE)) install.packages("pliman")
library(pliman)
packageVersion("pliman")
'''),
    code('''
if (!requireNamespace("EBImage", quietly = TRUE)) { if (!requireNamespace("BiocManager", quietly = TRUE)) install.packages("BiocManager"); BiocManager::install("EBImage", update = FALSE, ask = FALSE) }
source("R/severidad_pliman.R")
res <- medir_con_pliman(carpeta_fotos = "datos/ejemplo/fotos", patron = "hoja",
                        carpeta_paletas = "datos/ejemplo/paletas",
                        carpeta_salida = "resultados/pliman")
head(res$severity)
'''),
    code('''
# Escala diagramática con la función sad() de pliman (8 hojas)
png("resultados/pliman/sad_pliman.png", width = 2400, height = 1400, res = 200)
sad(res, n = 8, ncol = 4)
dev.off()
'''),
    code('''
# Comparación con la severidad verdadera de las hojas sintéticas
real <- read.csv("datos/ejemplo/fotos/severidad_real.csv")
sev <- res$severity
sev$hoja <- sub("\\\\.[^.]*$", "", sev$img)
d <- merge(sev, real, by = "hoja")
ccc <- function(x, y) 2 * cov(x, y) * (length(x) - 1) / length(x) /
  (var(x) * (length(x) - 1) / length(x) + var(y) * (length(y) - 1) / length(y) + (mean(x) - mean(y))^2)
cat("CCC pliman vs verdadera:", round(ccc(d$real, d$symptomatic), 4), "\\n")
write.csv(d, "resultados/pliman/severidad_pliman.csv", row.names = FALSE)
'''),
], kernel="ir")

# ---------------------------------------------------------------------------
# Cuaderno único: todo el flujo en un solo archivo
# ---------------------------------------------------------------------------
CELDAS_COMPLETO_ANTERIOR = ([   # versión anterior: sólo se reutiliza su etapa 0 en el cuaderno del estudio
    md(f"""
# Mildeo del pepino: severidad y escala diagramática (cuaderno único)
{insignia("mildeo_pepino_completo.ipynb")}

Todo el trabajo en un solo cuaderno, de las fotos de campo a la escala validada.
Usa el paquete `mildeo` (metodología de *pliman* en Python).

| Etapa | Qué produce |
|---|---|
| 0. Configuración, fotos y carpeta de salidas | `fotos/`, `metadatos.csv` y `resultados/00_…` a `06_…`; revisión de las fotos |
| 1. Paletas de color | `01_paletas/`: sano.png, sintoma.png, fondo.png, registro y modelo |
| 2. Severidad | `02_severidad/`: severidad.csv e imágenes procesadas para control de calidad |
| 3. Escala diagramática | `03_escala/`: escala_*.png / .pdf (300 dpi) |
| 4. Validación | `04_validacion/`: sesiones, registros, estadísticos y gráficos |
| 5. (Opcional) Comprobación con pliman | `05_pliman/`: severidad medida en R con las mismas paletas |
| 6. Resumen | `06_resumen/`: resumen.txt y resultados comprimidos |

**Cómo usarlo**

1. Ejecute la etapa 0. Con `MODO_EJEMPLO` activado, todo corre con hojas
   **sintéticas** de ejemplo (para aprender). Desactívelo para usar sus fotos
   (en Google Drive o subidas desde su computador; vea la
   [guía para subir imágenes](https://github.com/{USUARIO}/{REPO}/blob/main/docs/GUIA_SUBIR_IMAGENES.md)).
2. Ejecute las celdas en orden (*Entorno de ejecución → Ejecutar todas* también
   funciona). Cada etapa tiene una casilla para activarla o saltarla.
3. Revise siempre las figuras de control: los números sólo valen si la
   segmentación se ve bien.

El detalle de cada paso está en el
[manual de uso](https://github.com/{USUARIO}/{REPO}/blob/main/docs/MANUAL_DE_USO.md).
"""),
    md("# 0. Configuración y parámetros"),
    CONFIG,
    code('''
# @title 🧾 0.1 Parámetros del proyecto
MODO_EJEMPLO = True  # @param {type:"boolean"}
# @markdown **Enfermedad**
ENFERMEDAD = "velloso"  # @param ["velloso", "polvoso"]
FONDO = "azul"          # @param ["azul", "negro", "blanco"]
DEFINICION_SINTOMA = "Lesiones angulares cloróticas (amarillas) y necróticas (café) en el haz"  # @param {type:"string"}
PERSONA = "iniciales"   # @param {type:"string"}
# @markdown ---
# @markdown **Carpeta del proyecto en Google Drive.** Se crea sola si no existe; ahí quedan `fotos/` y `resultados/`.
CARPETA_PROYECTO = "/content/drive/MyDrive/mildeo_pepino"  # @param {type:"string"}
# @markdown **¿Dónde están sus fotos?**
ORIGEN_FOTOS = "Una carpeta de mi Google Drive"  # @param ["Una carpeta de mi Google Drive", "Ya están en la carpeta fotos/ del proyecto", "Subir desde este computador"]
# @markdown Ruta de su carpeta de fotos en Drive. **Déjela vacía** y la celda 0.2 le mostrará las carpetas de su Drive que tienen fotos.
CARPETA_MIS_FOTOS = ""  # @param {type:"string"}
# @markdown Copiar las fotos a `fotos/` del proyecto (los originales no se tocan). Si no se copian, se leen desde su carpeta.
COPIAR_AL_PROYECTO = True  # @param {type:"boolean"}
INCLUIR_SUBCARPETAS = False  # @param {type:"boolean"}
PATRON = "*.jpg"        # @param {type:"string"}
MAX_LADO = 1600         # @param {type:"integer"}

import shutil, json
from pathlib import Path
from PIL import Image
if ENFERMEDAD == "polvoso" and DEFINICION_SINTOMA.startswith("Lesiones angulares"):
    DEFINICION_SINTOMA = "Colonias blancas pulverulentas en el haz"   # valor por defecto para oídio
EJEMPLO_REAL = None
if MODO_EJEMPLO:
    base = "datos/ejemplo" if ENFERMEDAD == "velloso" else "datos/ejemplo/oidio"
    EJEMPLO_REAL = f"{base}/fotos/severidad_real.csv"   # severidad verdadera de las hojas sintéticas
    CARPETA_PROYECTO = f"{'/content/' if EN_COLAB else ''}proyecto_ejemplo_{ENFERMEDAD}"
    ORIGEN_FOTOS, PATRON = "ejemplo", "*.jpg"
elif EN_COLAB and (CARPETA_PROYECTO.startswith("/content/drive") or ORIGEN_FOTOS.startswith("Una carpeta")):
    from google.colab import drive
    drive.mount("/content/drive")   # acepte el permiso con la misma cuenta donde están sus fotos

R = md.crear_estructura(CARPETA_PROYECTO)
if MODO_EJEMPLO and not any(R["fotos"].iterdir()):
    for f in Path(f"{base}/fotos").glob("*.jpg"):
        shutil.copy(f, R["fotos"])
CONFIG_PROYECTO = R["proyecto"] / "config_proyecto.json"

def fijar_rutas(R):
    """Rutas de trabajo: una subcarpeta de resultados por etapa."""
    g = globals()
    g.update(CARPETA_FOTOS=str(R["fotos"]), CARPETA_SALIDA=str(R["resultados"]), CARPETA_PALETAS=str(R["paletas"]),
             CARPETA_SEVERIDAD=str(R["severidad"]), CARPETA_PROCESADAS=str(R["procesadas"]),
             CARPETA_ESCALA=str(R["escala"]), CARPETA_VALIDACION=str(R["validacion"]), CARPETA_PLIMAN=str(R["pliman"]))
fijar_rutas(R)
FOTOS_EXTERNAS = False
'''),
    code('''
# @title 📁 0.2 Vincular su carpeta de fotos de Google Drive
# @markdown Si dejó vacía `CARPETA_MIS_FOTOS`, esta celda **busca en su Drive** las carpetas con fotos y las numera.
# @markdown Escriba aquí el **número** de la suya y vuelva a ejecutar la celda (0 = usar la ruta escrita en 0.1).
NUMERO_DE_CARPETA = 0  # @param {type:"integer"}
if not MODO_EJEMPLO and ORIGEN_FOTOS.startswith("Una carpeta"):
    previa = json.loads(CONFIG_PROYECTO.read_text(encoding="utf-8")) if CONFIG_PROYECTO.exists() else {}
    carpeta = CARPETA_MIS_FOTOS.strip()
    if NUMERO_DE_CARPETA:
        if "candidatas" not in globals():
            candidatas = md.buscar_carpetas_de_fotos()
        carpeta = candidatas.loc[NUMERO_DE_CARPETA, "carpeta"]
    elif not carpeta and previa.get("carpeta_mis_fotos"):
        carpeta = previa["carpeta_mis_fotos"]
        print("Se usa la carpeta elegida la vez anterior:", carpeta)
    if not carpeta:
        print("Buscando carpetas con fotos en su Google Drive (puede tardar 1-2 minutos)…")
        candidatas = md.buscar_carpetas_de_fotos()
        if candidatas.empty:
            raise FileNotFoundError("No se encontraron carpetas con fotos en su Drive. Suba la carpeta "
                                    "(guía docs/GUIA_SUBIR_IMAGENES.md) o elija 'Subir desde este computador'.")
        pd.set_option("display.max_colwidth", 90)
        display(candidatas)
        raise RuntimeError("👉 Escriba el número de su carpeta en NUMERO_DE_CARPETA (arriba) y ejecute de nuevo "
                           "esta celda. También puede copiar la ruta en CARPETA_MIS_FOTOS (celda 0.1).")
    carpeta = Path(carpeta)
    if not carpeta.is_dir():
        raise FileNotFoundError(f"No existe la carpeta {carpeta}. Revise la ruta (Drive distingue mayúsculas) o "
                                "déjela vacía para buscarla.")
    print("📁 Carpeta de sus fotos:", carpeta)
    if COPIAR_AL_PROYECTO:
        md.copiar_fotos(carpeta, R["fotos"], incluir_subcarpetas=INCLUIR_SUBCARPETAS)
    else:
        R = md.crear_estructura(CARPETA_PROYECTO, carpeta, verbose=False)   # se leen en su sitio (sólo lectura)
        FOTOS_EXTERNAS = True
        fijar_rutas(R)
    CONFIG_PROYECTO.write_text(json.dumps({"carpeta_mis_fotos": str(carpeta), "copiadas": COPIAR_AL_PROYECTO},
                                          ensure_ascii=False, indent=2), encoding="utf-8")
print("Fotos que se analizarán:", CARPETA_FOTOS)
'''),
    code('''
# @title 📤 0.3 Subir fotos desde este computador (sólo si eligió esa opción)
# @markdown Se abre un botón *Elegir archivos*: seleccione varias fotos o **un .zip con su carpeta**.
# @markdown Las subcarpetas del zip (p. ej. `Lote 1/`) se anteponen al nombre de cada foto.
if ORIGEN_FOTOS == "Subir desde este computador":
    if not EN_COLAB:
        print(f"Fuera de Colab: copie sus fotos a {CARPETA_FOTOS}")
    else:
        md.subir_desde_computador(CARPETA_FOTOS)
        if not CARPETA_PROYECTO.startswith("/content/drive"):
            print("⚠️ El proyecto no está en Drive: las fotos y resultados se borran al cerrar Colab. "
                  "Descargue los resultados al final (etapa 6).")
else:
    print("No se sube nada desde el computador (origen:", ORIGEN_FOTOS + ").")
'''),
    code('''
# @title 🔎 0.4 Revisar las fotos
CORREGIR_NOMBRES = False  # @param {type:"boolean"}
# @markdown Renombra archivos con espacios, tildes o ñ dentro de `fotos/` del proyecto (guarda un registro).
# @markdown No actúa sobre fotos leídas desde su carpeta original sin copiar.
from mildeo.severidad import listar_imagenes
if CORREGIR_NOMBRES and not FOTOS_EXTERNAS:
    md.corregir_nombres(CARPETA_FOTOS, aplicar=True, carpeta_registro=R["revision"])
revision = md.revisar_fotos(CARPETA_FOTOS, R["revision"])
if len(revision):
    problemas = revision[revision["problemas"] != ""]
    if len(problemas):
        display(problemas[["archivo", "ancho", "alto", "MB", "problemas", "usable"]])
no_usables = set(revision.loc[~revision["usable"], "archivo"]) if len(revision) else set()
fotos = [f for f in listar_imagenes(CARPETA_FOTOS, PATRON) if f.name not in no_usables]
if not fotos:
    raise FileNotFoundError(
        f"No hay fotos '{PATRON}' en {CARPETA_FOTOS}.\\n"
        "• Si sus fotos están en otra carpeta de Drive: en 0.1 elija 'Una carpeta de mi Google Drive', deje vacía "
        "CARPETA_MIS_FOTOS y ejecute 0.2 para buscarla.\\n"
        "• Si son .png, .jpeg o .heic, cambie PATRON (p. ej. '*' para todas).\\n"
        "• Guía: docs/GUIA_SUBIR_IMAGENES.md")
md.hoja_de_contacto(fotos, guardar=R["revision"] / "hoja_de_contacto.jpg"); plt.show()
md.plantilla_metadatos(CARPETA_FOTOS, R["metadatos"], fotos=fotos)
print(f"\\n✅ {len(fotos)} fotos listas para analizar. Salidas en {CARPETA_SALIDA}")
'''),

    # ------------------------------------------------------------------ 1
    md("""
# 1. Paletas de color

Muestras de **tejido sano**, **síntoma** y **fondo** con las que se entrena el
clasificador de píxeles (manual, sección 5). Si ya tiene paletas, desactive
`CONSTRUIR_PALETAS`: se cargarán de `CARPETA_PALETAS`.

## 1.1 Fotos de referencia
Se toman muestras de 6-10 fotos que cubran la variación de luz y de severidad.
Las demás fotos quedan para probar las paletas.
"""),
    code('''
CONSTRUIR_PALETAS = True  # @param {type:"boolean"}
N_REFERENCIA = 6          # @param {type:"integer"}
if CONSTRUIR_PALETAS:
    coleccion = md.ColectorPaletas(definicion_sintoma=DEFINICION_SINTOMA, enfermedad=ENFERMEDAD)
    referencia = md.elegir_fotos_referencia(fotos, n=N_REFERENCIA)
    # Para elegirlas a mano: referencia = [Path(CARPETA_FOTOS) / "nombre.jpg", ...]
    prueba = [f for f in fotos if f not in referencia]
    fig, axs = plt.subplots(1, len(referencia), figsize=(3 * len(referencia), 3))
    for ax, f in zip(np.atleast_1d(axs), referencia):
        ax.imshow(Image.open(f)); ax.set_title(f.stem, fontsize=9); ax.axis("off")
    plt.show()
'''),
    md("""
## 1.2 Muestras por agrupamiento de colores

Cada hoja se divide en `K` grupos de color (y el fondo en 2). Revise la clase
sugerida de cada grupo. Grupos de transición (borde hoja-fondo, halos) →
`"descartar"`. Si un grupo mezcla verde con amarillo/café, suba `K`.
"""),
    code('''
K = 8        # @param {type:"integer"}
EROSION = 2  # @param {type:"integer"}
if CONSTRUIR_PALETAS:
    agrupamientos, sugerencias = {}, {}
    for f in referencia:
        ag = md.agrupar_colores(f, k=K)
        agrupamientos[f.stem] = ag
        sugerencias[f.stem] = ag.sugerir_asignacion(fondo=FONDO, enfermedad=ENFERMEDAD)
        ag.mostrar(sugerencias[f.stem]); plt.show()
        print(f.stem, sugerencias[f.stem])
'''),
    code('''
# @title Correcciones a las asignaciones (copie la línea impresa y cambie los números)
CORRECCIONES = {
    # "hoja_014": {"sano": [2, 3, 4, 5, 6], "sintoma": [0, 1], "fondo": [9], "descartar": [7, 8]},
}
if CONSTRUIR_PALETAS:
    for nombre, ag in agrupamientos.items():
        coleccion.quitar(origen=nombre)          # permite re-ejecutar la celda sin duplicar
        asignacion = CORRECCIONES.get(nombre, sugerencias[nombre])
        coleccion.agregar_varias(ag.paletas(asignacion, erosion=EROSION),
                                 origen=nombre, persona=PERSONA, metodo="k-medias")
    display(coleccion.resumen())
'''),
    md("""
## 1.3 (Opcional) Agregar recortes o rectángulos

* **Recortes** hechos en GIMP/Paint/ImageJ, nombrados `sano_*.png`,
  `sintoma_*.png`, `fondo_*.png`, en una carpeta.
* **Rectángulos** `(x0, y0, x1, y1)` sobre una foto: útiles para agregar las
  zonas que el mapa de incertidumbre (1.5) marque como dudosas. Ejecute una vez
  con `CAJAS` vacío para ver la cuadrícula de coordenadas.
"""),
    code('''
CARPETA_RECORTES = ""   # @param {type:"string"}
FOTO_CAJAS = ""         # @param {type:"string"}
CAJAS = {"sano": [], "sintoma": [], "fondo": []}   # p. ej. {"sintoma": [(410, 300, 430, 320)]}
if CONSTRUIR_PALETAS:
    from mildeo.visualizacion import mostrar_con_cuadricula, dibujar_cajas
    if CARPETA_RECORTES:
        coleccion.quitar(origen="recortes_editor")
        coleccion.agregar_varias(md.leer_recortes(CARPETA_RECORTES), origen="recortes_editor",
                                 persona=PERSONA, metodo="editor")
    if FOTO_CAJAS:
        ruta_cajas = Path(CARPETA_FOTOS) / FOTO_CAJAS
        img_cajas = md.leer_imagen(ruta_cajas, max_lado=MAX_LADO)
        if any(CAJAS.values()):
            dibujar_cajas(img_cajas, CAJAS); plt.show()
            for clase, lista in CAJAS.items():
                coleccion.quitar(origen=f"cajas_{ruta_cajas.stem}", clase=clase)
                if lista:
                    coleccion.agregar(clase, md.paleta_desde_cajas(img_cajas, lista),
                                      origen=f"cajas_{ruta_cajas.stem}", persona=PERSONA, metodo="cajas")
        else:
            mostrar_con_cuadricula(img_cajas, paso=50); plt.show()
'''),
    md("""
## 1.4 Unir, limpiar y diagnosticar

Cada foto aporta como máximo `N_POR_FOTO` píxeles. Revise el muestrario (sin
colores ajenos a cada clase) y la tabla: la exactitud con validación cruzada
debe ser ≥ 0.97 en ambos modelos y en cada clase.
"""),
    code('''
N_POR_FOTO = 3000          # @param {type:"integer"}
BRILLO_MAX_SANO = 0.95     # @param {type:"number"}
BRILLO_MIN_SINTOMA = 0.05  # @param {type:"number"}
VARIABLES = "RGB"          # @param ["RGB", "RGB+HSV"]
if CONSTRUIR_PALETAS:
    paletas = coleccion.paletas(n_por_origen=N_POR_FOTO)
    paletas["sano"] = md.filtrar_paleta(paletas["sano"], brillo_max=BRILLO_MAX_SANO)
    paletas["sintoma"] = md.filtrar_paleta(paletas["sintoma"], brillo_min=BRILLO_MIN_SINTOMA)
    md.mostrar_paletas(paletas); plt.show()
    diag, _ = md.diagnostico_paletas(paletas, variables=VARIABLES); plt.show()
    display(diag)
'''),
    md("""
## 1.5 Prueba en fotos nuevas (mapa de incertidumbre)

Amarillo = duda entre sano y síntoma; cian = duda entre hoja y fondo. Unos
pocos píxeles en el borde de las lesiones son normales. Si aparecen **zonas**
dudosas, agregue muestras de ellas (1.3) y repita 1.4-1.5.
"""),
    code('''
if CONSTRUIR_PALETAS:
    modelo = md.ModeloPaletas(paletas["sano"], paletas["sintoma"], paletas.get("fondo"), variables=VARIABLES)
    rng = np.random.default_rng(0)
    for f in rng.choice(prueba, size=min(3, len(prueba)), replace=False):
        md.mapa_incertidumbre(modelo, f); plt.show()
'''),
    md("## 1.6 Guardar (o cargar) las paletas"),
    code('''
import json, datetime
if CONSTRUIR_PALETAS:
    for clase, px in paletas.items():
        md.guardar_paleta(px, f"{CARPETA_PALETAS}/{clase}.png")
    registro = {
        "fecha": datetime.date.today().isoformat(), "enfermedad": ENFERMEDAD, "fondo": FONDO,
        "definicion_sintoma": DEFINICION_SINTOMA, "variables": VARIABLES,
        "filtros": {"brillo_max_sano": BRILLO_MAX_SANO, "brillo_min_sintoma": BRILLO_MIN_SINTOMA},
        "pixeles_por_clase": {c: int(len(p)) for c, p in paletas.items()},
        "diagnostico": json.loads(diag.to_json(orient="records")),
        "muestras": coleccion.resumen().to_dict("records"),
    }
    with open(f"{CARPETA_PALETAS}/registro_paletas.json", "w", encoding="utf-8") as fh:
        json.dump(registro, fh, ensure_ascii=False, indent=2)
else:
    if not os.path.exists(f"{CARPETA_PALETAS}/sano.png"):
        raise FileNotFoundError(f"No hay paletas en {CARPETA_PALETAS}: active CONSTRUIR_PALETAS.")
    paletas = {c: md.leer_paleta(f"{CARPETA_PALETAS}/{c}.png") for c in ("sano", "sintoma", "fondo")}
    print("Paletas cargadas de", CARPETA_PALETAS)
'''),

    # ------------------------------------------------------------------ 2
    md("""
# 2. Medición de severidad

Severidad (%) = píxeles con síntoma / píxeles de hoja × 100, para cada foto
(equivale a `pliman::measure_disease()`).
"""),
    code('''
FILTRO = 5               # @param {type:"integer"}
AREA_MIN_LESION = 20     # @param {type:"integer"}
POR_HOJA = False         # @param {type:"boolean"}
PX_POR_CM = 0            # @param {type:"number"}
modelo = md.ModeloPaletas(paletas["sano"], paletas["sintoma"], paletas.get("fondo"),
                          filtro=FILTRO, area_min_lesion=AREA_MIN_LESION, variables=VARIABLES
                          if "VARIABLES" in globals() else "RGB")
modelo.guardar(f"{CARPETA_PALETAS}/modelo_segmentacion.npz")
print("Exactitud sobre las paletas:", modelo.precision_entrenamiento())
for f in fotos[:: max(len(fotos) // 3, 1)][:3]:
    md.medir_severidad(f, modelo, max_lado=MAX_LADO).mostrar(); plt.show()
'''),
    code('''
tabla = md.medir_lote(fotos, modelo, por_hoja=POR_HOJA, max_lado=MAX_LADO,
                      px_por_cm=PX_POR_CM or None,
                      guardar_procesadas=CARPETA_PROCESADAS)
tabla.to_csv(f"{CARPETA_SEVERIDAD}/severidad.csv", index=False)
display(tabla.describe().round(2))
tabla["severidad"].plot.hist(bins=20, edgecolor="k"); plt.xlabel("Severidad (%)"); plt.show()
'''),
    md("""
## 2.1 Control de calidad (obligatorio)

Revise las imágenes procesadas (síntomas en magenta). Si hay fotos mal
segmentadas, anótelas en `EXCLUIR` (se quitan de las etapas siguientes) o
vuelva a la etapa 1 y mejore las paletas.
"""),
    code('''
PAGINA = 1  # @param {type:"integer"}
proc = sorted(os.listdir(CARPETA_PROCESADAS))
desde = (PAGINA - 1) * 24
fig, axs = plt.subplots(4, 6, figsize=(18, 12))
for ax in axs.ravel(): ax.axis("off")
for ax, p in zip(axs.ravel(), proc[desde:desde + 24]):
    nombre = p[5:-4]
    ax.imshow(Image.open(f"{CARPETA_PROCESADAS}/{p}"))
    sev = tabla.loc[tabla.imagen == nombre, "severidad"]
    ax.set_title(f"{nombre}  {sev.iloc[0]:.1f}%" if len(sev) else nombre, fontsize=9)
fig.tight_layout(); plt.show()
print(f"Página {PAGINA} de {int(np.ceil(len(proc) / 24))}")
'''),
    code('''
EXCLUIR = []   # p. ej. ["hoja_012", "hoja_047"]
tabla_ok = tabla[~tabla["imagen"].isin(EXCLUIR)].copy()
if "error" in tabla_ok:
    tabla_ok = tabla_ok[tabla_ok["error"].isna()]
tabla_ok.to_csv(f"{CARPETA_SEVERIDAD}/severidad_revisada.csv", index=False)
print(len(tabla_ok), "hojas válidas")
if MODO_EJEMPLO:   # en el ejemplo se conoce la severidad verdadera
    real_ej = pd.read_csv(EJEMPLO_REAL)
    comp = tabla_ok.merge(real_ej, left_on="imagen", right_on="hoja")
    print("Medida vs. verdadera:", {k: round(v, 3) for k, v in md.lin_ccc(comp["real"], comp["severidad"]).items()
                                    if k in ("rho_c", "r", "Cb", "EAM")})
'''),

    # ------------------------------------------------------------------ 3
    md("""
# 3. Escala diagramática

Niveles del mínimo al máximo observado, 6-10 diagramas, incrementos ≤ 15 % y
niveles extra bajo 10 % (`"mixto"`). Para comparar con la escala de
González-Acevedo et al. (2026) elija `"manual"`.
"""),
    code('''
CONSTRUIR_ESCALA = True  # @param {type:"boolean"}
METODO = "mixto"         # @param ["mixto", "lineal", "logaritmico", "manual"]
NIVELES_MANUALES = "2, 4, 8, 16, 24, 32, 40, 47"  # @param {type:"string"}
N_COLUMNAS = 4           # @param {type:"integer"}
TITULO = "Escala diagramática del mildeo del pepino"  # @param {type:"string"}
if CONSTRUIR_ESCALA:
    candidatas = tabla_ok[tabla_ok["severidad"] > 0]
    smin, smax = candidatas["severidad"].min(), candidatas["severidad"].max()
    niveles = ([float(x) for x in NIVELES_MANUALES.split(",")] if METODO == "manual"
               else md.niveles_sugeridos(smin, smax, METODO))
    print(f"Severidad observada: {smin:.2f} – {smax:.2f} %   Niveles: {niveles}")
    seleccion = md.seleccionar_por_niveles(candidatas, niveles)
    display(seleccion[["nivel_objetivo", "imagen", "severidad", "diferencia", "aceptable"]])
    if not seleccion["aceptable"].all():
        print("⚠️ Hay niveles sin hoja cercana: fotografíe más hojas en ese rango o ajuste los niveles.")
'''),
    code('''
# @title Reemplazar hojas no representativas (opcional) y dibujar
REEMPLAZOS = {}   # p. ej. {"hoja_030": "hoja_031"}  (hoja elegida -> hoja que la reemplaza)
if CONSTRUIR_ESCALA:
    for vieja, nueva in REEMPLAZOS.items():
        fila = candidatas[candidatas["imagen"] == nueva].iloc[0]
        i = seleccion.index[seleccion["imagen"] == vieja][0]
        for col in fila.index:
            seleccion.loc[i, col] = fila[col]
        seleccion.loc[i, "diferencia"] = round(fila["severidad"] - seleccion.loc[i, "nivel_objetivo"], 3)
    seleccion.to_csv(f"{CARPETA_ESCALA}/escala_seleccion.csv", index=False)
    for estilo in ["original", "color", "esquema"]:
        md.dibujar_escala(seleccion, modelo, estilo=estilo, ncol=N_COLUMNAS, titulo=TITULO,
                          max_lado=MAX_LADO, guardar=f"{CARPETA_ESCALA}/escala_{estilo}")
        plt.show()
'''),

    # ------------------------------------------------------------------ 4
    md("""
# 4. Validación de la escala

1. **Preparar sesiones**: ~50 hojas que no estén en la escala, en orden
   aleatorio y con nombres neutros (`img_01`…). Proyéctelas a 15-20 evaluadores
   una vez **sin** escala y una o dos veces **con** escala (20-30 s por imagen).
2. **Cargar estimaciones** (formato largo: `evaluador, sesion, hoja, estimada`).
   En `MODO_EJEMPLO` se simulan.
3. **Analizar**: concordancia de Lin (ρc = r · Cb), sesgos v y u, regresión,
   error absoluto, ICC y R² entre evaluadores.
"""),
    code('''
PREPARAR_SESIONES = True  # @param {type:"boolean"}
N_VALIDACION = 50         # @param {type:"integer"}
N_EVALUADORES = 15        # @param {type:"integer"}
from mildeo.validacion import preparar_sesion, decodificar_registro, resumen_sesiones, graficar_concordancia
en_escala = set(seleccion["imagen"]) if CONSTRUIR_ESCALA else set()
pool = tabla_ok[~tabla_ok["imagen"].isin(en_escala)].sort_values("severidad")
idx = np.unique(np.round(np.linspace(0, len(pool) - 1, min(N_VALIDACION, len(pool)))).astype(int))
hojas_val = pool.iloc[idx]
print(len(hojas_val), "hojas para validar, severidad", hojas_val.severidad.min().round(2), "–", hojas_val.severidad.max().round(2), "%")
if PREPARAR_SESIONES:
    evaluadores = [f"E{i:02d}" for i in range(1, N_EVALUADORES + 1)]
    for k, sesion in enumerate(["1_sin_escala", "2_con_escala", "3_con_escala"], start=1):
        if os.path.exists(f"{CARPETA_VALIDACION}/clave_{sesion}.csv"):
            # nunca se sobrescribe una sesión ya preparada (podría tener estimaciones anotadas)
            print(f"{sesion}: ya preparada; se conserva (borre su clave para regenerarla).")
            continue
        preparar_sesion(hojas_val["ruta"], CARPETA_VALIDACION, sesion, evaluadores, semilla=100 + k)
        print(f"{sesion}: preparada.")
    print("Carpetas de sesión, claves y registros en", CARPETA_VALIDACION)
'''),
    code('''
ANALIZAR_VALIDACION = True  # @param {type:"boolean"}
# @markdown Con datos reales: deje vacío para leer los `registro_<sesion>.csv` llenados en
# @markdown la carpeta de validación, o indique un CSV ya en formato largo.
ESTIMACIONES_CSV = ""       # @param {type:"string"}
estimaciones = None
if ANALIZAR_VALIDACION:
    if MODO_EJEMPLO:
        from mildeo.sinteticas import simular_evaluadores
        reales = pd.read_csv(EJEMPLO_REAL)
        reales = reales[reales["hoja"].isin(hojas_val["imagen"])]
        estimaciones = simular_evaluadores(reales, n_evaluadores=N_EVALUADORES)
        print("⚠️ Estimaciones SIMULADAS (modo ejemplo).")
    else:
        reales = hojas_val.rename(columns={"imagen": "hoja", "severidad": "real"})[["hoja", "real"]]
        if ESTIMACIONES_CSV:
            estimaciones = pd.read_csv(ESTIMACIONES_CSV)
        else:
            partes = []
            for sesion in ["1_sin_escala", "2_con_escala", "3_con_escala"]:
                reg = f"{CARPETA_VALIDACION}/registro_{sesion}.csv"
                if os.path.exists(reg):
                    r = pd.read_csv(reg).dropna(subset=["estimada"])
                    if len(r):
                        partes.append(decodificar_registro(r, pd.read_csv(f"{CARPETA_VALIDACION}/clave_{sesion}.csv")))
            estimaciones = pd.concat(partes, ignore_index=True) if partes else None
    if estimaciones is None:
        print("Aún no hay estimaciones: realice las sesiones, llene los registro_<sesion>.csv "
              f"en {CARPETA_VALIDACION} y vuelva a ejecutar esta celda.")
if ANALIZAR_VALIDACION and estimaciones is not None:
    estimaciones.to_csv(f"{CARPETA_VALIDACION}/estimaciones.csv", index=False)
    tab = md.evaluar_evaluadores(estimaciones, reales)
    tab.round(4).to_csv(f"{CARPETA_VALIDACION}/estadisticos_por_evaluador.csv", index=False)
    display(resumen_sesiones(tab))
    graficar_concordancia(estimaciones, reales).savefig(f"{CARPETA_VALIDACION}/concordancia.png", dpi=200)
    plt.show()
'''),
    code('''
if ANALIZAR_VALIDACION and estimaciones is not None:
    sesiones = sorted(estimaciones["sesion"].unique())
    base_ses = [s for s in sesiones if "sin" in s]
    for s in sesiones:
        if base_ses and s != base_ses[0]:
            print(f"{base_ses[0]} vs {s}")
            display(md.comparar_sesiones(tab, base_ses[0], s).round(4))
    conf = []
    for s in sesiones:
        r2 = md.r2_entre_evaluadores(estimaciones, s)
        conf.append({"sesion": s, "ICC(2,1)": md.icc_2_1(estimaciones, s),
                     "R2_medio_parejas": r2["media"], "prop_parejas_R2>0.90": r2["prop_mayor_0.90"]})
    conf = pd.DataFrame(conf).round(3)
    conf.to_csv(f"{CARPETA_VALIDACION}/confiabilidad.csv", index=False)
    display(conf)
'''),

    # ------------------------------------------------------------------ 5
    md("""
# 5. (Opcional) Comprobación con pliman en R

Mide las mismas fotos con `pliman::measure_disease()` y las **mismas paletas**,
desde este cuaderno de Python (vía `rpy2`). La primera vez instala pliman y
puede tardar varios minutos. Si falla, use el cuaderno
`05_comparacion_pliman_R.ipynb` con el entorno de ejecución R.
"""),
    code('''
COMPROBAR_CON_PLIMAN = False  # @param {type:"boolean"}
PATRON_PLIMAN = "."           # @param {type:"string"}
# @markdown `PATRON_PLIMAN`: "." = todas las fotos de la carpeta. Si hay otros archivos, use la parte común del nombre (p. ej. "DSC").
if COMPROBAR_CON_PLIMAN:
    try:
        import rpy2.robjects as ro
    except ImportError:
        %pip install -q rpy2
        import rpy2.robjects as ro
    ro.r('options(repos = "https://cloud.r-project.org")')
    ro.r('if (!requireNamespace("pliman", quietly = TRUE)) install.packages("pliman")')
    ro.r('if (!requireNamespace("EBImage", quietly = TRUE)) { if (!requireNamespace("BiocManager", quietly = TRUE)) install.packages("BiocManager"); BiocManager::install("EBImage", update = FALSE, ask = FALSE) }')
    ro.r(f'setwd("{RAIZ_REPO}")')   # rutas del repositorio en R = las de Python
    ro.r(f'source("{RAIZ_REPO}/R/severidad_pliman.R")')
    ro.r(f'res <- medir_con_pliman("{os.path.abspath(CARPETA_FOTOS)}", "{os.path.abspath(CARPETA_PALETAS)}", '
         f'patron = "{PATRON_PLIMAN}", carpeta_salida = "{os.path.abspath(CARPETA_PLIMAN)}", filtro = {FILTRO})')
    sev_r = pd.read_csv(f"{CARPETA_PLIMAN}/severidad_pliman.csv")
    sev_r["imagen"] = sev_r["img"].astype(str).str.replace(r"\\.[^.]+$", "", regex=True)
    comp_r = tabla_ok.merge(sev_r, on="imagen")
    print(len(comp_r), "fotos comparadas")
    print("Python vs. pliman:", {k: round(v, 4) for k, v in md.lin_ccc(comp_r["symptomatic"], comp_r["severidad"]).items()
                                 if k in ("rho_c", "r", "Cb", "EAM")})
    plt.scatter(comp_r["symptomatic"], comp_r["severidad"]); plt.plot([0, comp_r.severidad.max()], [0, comp_r.severidad.max()], "k--")
    plt.xlabel("Severidad pliman (%)"); plt.ylabel("Severidad mildeo/Python (%)"); plt.show()
'''),

    # ------------------------------------------------------------------ 6
    md("""
# 6. Resumen y descarga

Se escribe `resultados/06_resumen/resumen.txt` y se comprime toda la carpeta
`resultados/` en `06_resumen/resultados_mildeo.zip`. Si el proyecto está en
Drive, todo queda guardado allí; si no, el zip se descarga.
"""),
    code('''
from mildeo.proyecto import escribir_resumen
info = {
    "Proyecto": CARPETA_PROYECTO, "Fotos": CARPETA_FOTOS, "Fotos analizadas": len(fotos),
    "Enfermedad": ENFERMEDAD, "Definición de síntoma": DEFINICION_SINTOMA,
    "Hojas válidas": len(tabla_ok) if "tabla_ok" in globals() else "-",
    "Severidad media (%)": round(tabla_ok["severidad"].mean(), 2) if "tabla_ok" in globals() else "-",
    "Severidad mín–máx (%)": (f"{tabla_ok.severidad.min():.2f}–{tabla_ok.severidad.max():.2f}"
                              if "tabla_ok" in globals() else "-"),
    "Niveles de la escala (%)": (", ".join(f"{v:.1f}" for v in sorted(seleccion["severidad"]))
                                 if CONSTRUIR_ESCALA else "-"),
}
if ANALIZAR_VALIDACION and estimaciones is not None:
    m = tab.groupby("sesion")[["rho_c", "r", "Cb"]].mean().round(3)
    for s, f in m.iterrows():
        info[f"Validación {s}"] = f"rho_c={f.rho_c}, r={f.r}, Cb={f.Cb}"
print(open(escribir_resumen(R, info), encoding="utf-8").read())

zip_base = R["resumen"] / "resultados_mildeo"
if (zip_base.with_suffix(".zip")).exists():
    zip_base.with_suffix(".zip").unlink()
tmp_zip = shutil.make_archive(f"/tmp/resultados_mildeo", "zip", root_dir=CARPETA_SALIDA)
shutil.move(tmp_zip, zip_base.with_suffix(".zip"))
print("\\nCarpeta de salidas:")
for d in sorted(Path(CARPETA_SALIDA).iterdir()):
    if d.is_dir():
        n = sum(1 for _ in d.rglob("*") if _.is_file())
        print(f"  {d.name}/  ({n} archivos)")
if EN_COLAB and not CARPETA_PROYECTO.startswith("/content/drive"):
    from google.colab import files
    files.download(str(zip_base.with_suffix(".zip")))
'''),
])

# ---------------------------------------------------------------------------
# Cuaderno del estudio: tres clases de tejido y escala de 9 vs. 5 clases
# ---------------------------------------------------------------------------
ETAPA0 = [nbf.v4.new_code_cell(c.source) for c in CELDAS_COMPLETO_ANTERIOR
          if c.cell_type == "code" and c.source.lstrip().startswith(("# @title 🧾 0.1", "# @title 📁 0.2", "# @title 📤 0.3", "# @title 🔎 0.4"))]
assert len(ETAPA0) == 4

guardar("estudio_tres_clases_9vs5.ipynb", [
    md(f"""
# Estudio: escala de tres clases de tejido para el mildeo velloso del pepino — 9 vs. 5 clases
{insignia("estudio_tres_clases_9vs5.ipynb")}

Cuaderno único del estudio descrito en el documento de diseño:

| Etapa | Qué hace | Salida |
|---|---|---|
| 0 | Fotos, revisión y carpeta de salidas | `resultados/00_revision_fotos/` |
| 1 | Paletas de **tres clases**: sano, clorosis, necrosis (+ fondo) | `01_paletas/` |
| 2 | Severidad total, clorótica y necrótica; verificación manual | `02_severidad/` |
| 3 | Escala de **9 clases** y escala de **5 clases anidada** | `03_escala/` |
| 4 | Validación cruzada: sin escala → 9 / 5 → 5 / 9; equivalencia (TOST) | `04_validacion/` |
| 5 | La misma construcción y el mismo análisis en **R** (pliman, lme4) | `05_pliman/` |
| 6 | Resumen | `06_resumen/` |

Con `MODO_EJEMPLO` todo corre con hojas **sintéticas** (severidades verdaderas
conocidas) y evaluadores **simulados**. Desactívelo para usar sus 160 fotos.
"""),
    md("# 0. Configuración, fotos y carpeta de salidas"),
    CONFIG,
    *ETAPA0,

    # ---------------------------------------------------------------- 1
    md("""
# 1. Paletas de tres clases de tejido

Se toman muestras de **sano**, **clorosis** (amarillo), **necrosis** (café) y
**fondo**. Las paletas definen qué es cada clase: revise con cuidado los grupos
de color intermedios (amarillo pardo), que son la frontera clorosis/necrosis.
"""),
    code('''
CONSTRUIR_PALETAS = True  # @param {type:"boolean"}
N_REFERENCIA = 8          # @param {type:"integer"}
K = 10                    # @param {type:"integer"}
BRILLO_NECROSIS = 0.55    # @param {type:"number"}
# @markdown `BRILLO_NECROSIS`: grupos de síntoma más oscuros que este brillo (0-1) se sugieren como necrosis.
if CONSTRUIR_PALETAS:
    coleccion = md.ColectorPaletas(definicion_sintoma=DEFINICION_SINTOMA, enfermedad="velloso")
    referencia = md.elegir_fotos_referencia(fotos, n=N_REFERENCIA)
    prueba = [f for f in fotos if f not in referencia]
    agrupamientos, sugerencias = {}, {}
    for f in referencia:
        ag = md.agrupar_colores(f, k=K)
        agrupamientos[f.stem] = ag
        sugerencias[f.stem] = ag.sugerir_asignacion(fondo=FONDO, tres_clases=True, brillo_necrosis=BRILLO_NECROSIS)
        ag.mostrar(sugerencias[f.stem]); plt.show()
        print(f.stem, sugerencias[f.stem])
'''),
    code('''
# @title Correcciones (copie la línea impresa y cambie los números de grupo)
CORRECCIONES = {
    # "hoja_014": {"sano": [3, 4, 5, 6, 7, 8], "clorosis": [1, 2], "necrosis": [0], "fondo": [11], "descartar": [9, 10]},
}
EROSION = 2  # @param {type:"integer"}
CARPETA_RECORTES = ""  # @param {type:"string"}
# @markdown Recortes de un editor: `sano_*.png`, `clorosis_*.png`, `necrosis_*.png`, `fondo_*.png`.
if CONSTRUIR_PALETAS:
    for nombre, ag in agrupamientos.items():
        coleccion.quitar(origen=nombre)
        coleccion.agregar_varias(ag.paletas(CORRECCIONES.get(nombre, sugerencias[nombre]), erosion=EROSION),
                                 origen=nombre, persona=PERSONA, metodo="k-medias")
    if CARPETA_RECORTES:
        coleccion.quitar(origen="recortes_editor")
        coleccion.agregar_varias(md.leer_recortes(CARPETA_RECORTES), origen="recortes_editor", persona=PERSONA, metodo="editor")
    display(coleccion.resumen())
'''),
    code('''
# @title Unir, limpiar y diagnosticar
N_POR_FOTO = 3000          # @param {type:"integer"}
BRILLO_MAX_SANO = 0.95     # @param {type:"number"}
VARIABLES = "RGB"          # @param ["RGB", "RGB+HSV"]
if CONSTRUIR_PALETAS:
    paletas = coleccion.paletas(n_por_origen=N_POR_FOTO)
    paletas["sano"] = md.filtrar_paleta(paletas["sano"], brillo_max=BRILLO_MAX_SANO)
    md.mostrar_paletas(paletas); plt.show()
    diag, _ = md.diagnostico_paletas(paletas, variables=VARIABLES); plt.show()
    display(diag)
    print("Matriz de confusión (proporción por fila):"); display(diag.attrs.get("confusion"))
'''),
    code('''
# @title Modelo de tres clases, prueba en fotos nuevas y guardado
from mildeo.construccion_paletas import paletas_combinadas
import json, datetime
if CONSTRUIR_PALETAS:
    modelo = md.ModeloTresClases(paletas["sano"], paletas["clorosis"], paletas["necrosis"], paletas.get("fondo"),
                                 variables=VARIABLES)
    for f in np.random.default_rng(0).choice(prueba, size=min(3, len(prueba)), replace=False):
        md.mapa_incertidumbre(modelo, f); plt.show()
        md.medir_severidad(f, modelo).mostrar(); plt.show()
    todas = {**paletas, **paletas_combinadas(paletas)}
    for clase, px in todas.items():
        md.guardar_paleta(px, f"{CARPETA_PALETAS}/{clase}.png")
    with open(f"{CARPETA_PALETAS}/registro_paletas.json", "w", encoding="utf-8") as fh:
        json.dump({"fecha": datetime.date.today().isoformat(), "enfermedad": "velloso", "tres_clases": True,
                   "definicion_sintoma": DEFINICION_SINTOMA, "variables": VARIABLES,
                   "pixeles_por_clase": {c: int(len(p)) for c, p in todas.items()},
                   "diagnostico": json.loads(diag.to_json(orient="records")),
                   "muestras": coleccion.resumen().to_dict("records")}, fh, ensure_ascii=False, indent=2)
    modelo.guardar(f"{CARPETA_PALETAS}/modelo_segmentacion.npz")
else:
    modelo = md.cargar_modelo(f"{CARPETA_PALETAS}/modelo_segmentacion.npz")
    VARIABLES = modelo.variables
print(type(modelo).__name__, modelo.precision_entrenamiento())
print(sorted(os.listdir(CARPETA_PALETAS)))
'''),

    # ---------------------------------------------------------------- 2
    md("""
# 2. Severidad total, clorótica y necrótica
"""),
    code('''
tabla = md.medir_lote(fotos, modelo, max_lado=MAX_LADO, guardar_procesadas=CARPETA_PROCESADAS)
tabla.to_csv(f"{CARPETA_SEVERIDAD}/severidad.csv", index=False)
display(tabla[["severidad", "sev_clorosis", "sev_necrosis", "prop_necrosis", "n_lesiones"]].describe().round(2))
fig, axs = plt.subplots(1, 2, figsize=(12, 4.5))
axs[0].hist(tabla["severidad"], bins=25, color="0.5", edgecolor="k"); axs[0].set_xlabel("Severidad total (%)"); axs[0].set_ylabel("Hojas")
axs[1].scatter(tabla["severidad"], tabla["prop_necrosis"], s=14, color="tab:purple")
axs[1].set_xlabel("Severidad total (%)"); axs[1].set_ylabel("Proporción necrótica de la lesión")
fig.tight_layout(); plt.show()
'''),
    code('''
# @title Control de calidad (síntomas: clorosis en amarillo, necrosis en morado)
PAGINA = 1  # @param {type:"integer"}
proc = sorted(os.listdir(CARPETA_PROCESADAS)); desde = (PAGINA - 1) * 24
fig, axs = plt.subplots(4, 6, figsize=(18, 12))
for ax in axs.ravel(): ax.axis("off")
for ax, p in zip(axs.ravel(), proc[desde:desde + 24]):
    nombre = p[5:-4]; f = tabla[tabla.imagen == nombre]
    ax.imshow(Image.open(f"{CARPETA_PROCESADAS}/{p}"))
    if len(f): ax.set_title(f"{nombre}\\n{f.severidad.iloc[0]:.1f}% (C {f.sev_clorosis.iloc[0]:.1f} / N {f.sev_necrosis.iloc[0]:.1f})", fontsize=8)
fig.tight_layout(); plt.show()
print(f"Página {PAGINA} de {int(np.ceil(len(proc) / 24))}")
'''),
    code('''
EXCLUIR = []   # p. ej. ["hoja_012"]
tabla_ok = tabla[~tabla["imagen"].isin(EXCLUIR)].copy()
if "error" in tabla_ok:
    tabla_ok = tabla_ok[tabla_ok["error"].isna()]
tabla_ok.to_csv(f"{CARPETA_SEVERIDAD}/severidad_revisada.csv", index=False)
print(len(tabla_ok), "hojas válidas")
'''),
    md("""
## 2.1 Verificación contra la delineación manual

Delinee a mano las tres clases en ~15 hojas (ImageJ o GIMP) y anote en
`02_severidad/delineacion_manual.csv` las columnas
`imagen, sev_total_manual, sev_clorosis_manual, sev_necrosis_manual`.
En `MODO_EJEMPLO` se usa la severidad verdadera de las hojas sintéticas.
"""),
    code('''
ruta_manual = f"{CARPETA_SEVERIDAD}/delineacion_manual.csv"
if MODO_EJEMPLO:
    manual = pd.read_csv(EJEMPLO_REAL).rename(columns={"hoja": "imagen", "real": "sev_total_manual",
                                                      "real_clorosis": "sev_clorosis_manual", "real_necrosis": "sev_necrosis_manual"})
elif os.path.exists(ruta_manual):
    manual = pd.read_csv(ruta_manual)
else:
    manual = None
    pd.DataFrame(columns=["imagen", "sev_total_manual", "sev_clorosis_manual", "sev_necrosis_manual"]).to_csv(ruta_manual, index=False)
    print("Se creó la plantilla", ruta_manual, "— complétela y vuelva a ejecutar esta celda.")
if manual is not None and len(manual):
    comp = tabla_ok.merge(manual, on="imagen")
    verif = pd.DataFrame({c: md.lin_ccc(comp[f"{m}_manual"], comp[a]) for c, m, a in
                          [("total", "sev_total", "severidad"), ("clorosis", "sev_clorosis", "sev_clorosis"),
                           ("necrosis", "sev_necrosis", "sev_necrosis")]}).T[["n", "rho_c", "r", "Cb", "EAM"]].round(3)
    verif.to_csv(f"{CARPETA_SEVERIDAD}/verificacion_manual.csv"); display(verif)
    print("Criterio: rho_c ≥ 0.95 en cada componente.")
'''),

    # ---------------------------------------------------------------- 3
    md("""
# 3. Escalas de 9 clases y de 5 clases (anidada)

9 niveles entre el mínimo y el máximo observados (≈40 % geométricos bajo 10 %,
el resto lineales). La escala de 5 clases usa los diagramas 1, 3, 5, 7 y 9:
las mismas fotos, para aislar el efecto del número de clases.
"""),
    code('''
N_MAYOR = 9                      # @param {type:"integer"}
POSICIONES_MENOR = "1, 3, 5, 7, 9"  # @param {type:"string"}
candidatas = tabla_ok[tabla_ok["severidad"] > 0]
smin, smax = candidatas["severidad"].min(), candidatas["severidad"].max()
niveles_obj = md.niveles_n(smin, smax, N_MAYOR)
print(f"Severidad observada {smin:.2f}–{smax:.2f} % → niveles objetivo: {niveles_obj}")
s9 = md.seleccionar_por_niveles(candidatas, niveles_obj)
display(s9[["nivel_objetivo", "imagen", "severidad", "sev_clorosis", "sev_necrosis", "diferencia", "aceptable"]])
if not s9["aceptable"].all():
    print("⚠️ Hay niveles sin hoja cercana: amplíe el rango con más fotos o ajuste los niveles.")
'''),
    code('''
# @title Reemplazos (opcional), escala menor y dibujo
REEMPLAZOS = {}   # {"hoja_elegida": "hoja_que_la_reemplaza"}
for vieja, nueva in REEMPLAZOS.items():
    fila = candidatas[candidatas["imagen"] == nueva].iloc[0]
    i = s9.index[s9["imagen"] == vieja][0]
    for col in fila.index:
        s9.loc[i, col] = fila[col]
s9 = s9.sort_values("severidad").reset_index(drop=True)
s5 = md.subescala(s9, [int(x) - 1 for x in POSICIONES_MENOR.split(",")])
niveles9, niveles5 = list(s9["severidad"]), list(s5["severidad"])   # cada clase = severidad medida de su diagrama
tabla_niveles = pd.concat([s9.assign(escala=str(len(s9)), clase=range(1, len(s9) + 1)),
                           s5.assign(escala=str(len(s5)), clase=range(1, len(s5) + 1))])
tabla_niveles = tabla_niveles.rename(columns={"severidad": "nivel"})[["escala", "clase", "nivel", "imagen", "sev_clorosis", "sev_necrosis"]]
tabla_niveles.to_csv(f"{CARPETA_ESCALA}/niveles.csv", index=False)
display(tabla_niveles.round(2))
for sel, n in ((s9, len(s9)), (s5, len(s5))):
    for estilo in ("original", "clases", "esquema"):
        md.dibujar_escala(sel, modelo, estilo=estilo, ncol=5, numerar=True, max_lado=MAX_LADO,
                          titulo=f"Mildeo velloso del pepino — escala de {n} clases",
                          guardar=f"{CARPETA_ESCALA}/escala_{n}_clases_{estilo}")
        if estilo == "original":
            plt.show()
        else:
            plt.close()
print(sorted(os.listdir(CARPETA_ESCALA)))
'''),

    # ---------------------------------------------------------------- 4
    md("""
# 4. Validación: diseño cruzado y equivalencia 9 vs. 5

1. Sesión 0 sin escala → periodo 1 (grupo A: 9 clases; B: 5) → periodo 2 (cruzado).
2. Cada evaluador anota la **clase** y la **severidad en %**.
3. Equivalencia con TOST pareado por evaluador (márgenes fijados de antemano)
   y modelo mixto del error absoluto.
"""),
    code('''
# @title 4.1 Preparar las sesiones
N_VALIDACION = 50     # @param {type:"integer"}
N_EVALUADORES = 30    # @param {type:"integer"}
pool = tabla_ok[~tabla_ok["imagen"].isin(s9["imagen"])].sort_values("severidad")
idx = np.unique(np.round(np.linspace(0, len(pool) - 1, min(N_VALIDACION, len(pool)))).astype(int))
hojas_val = pool.iloc[idx]
evaluadores = [f"E{i:02d}" for i in range(1, N_EVALUADORES + 1)]
asignacion = md.preparar_estudio_cruzado(hojas_val["ruta"], CARPETA_VALIDACION, evaluadores,
                                         escalas=(str(len(s9)), str(len(s5))))
display(asignacion.groupby(["grupo", "secuencia"]).size().rename("evaluadores"))
print(len(hojas_val), "hojas de validación;", "sesiones en", CARPETA_VALIDACION)
'''),
    code('''
# @title 4.2 Potencia de la prueba de equivalencia
DE_PILOTO = 0.06   # @param {type:"number"}
# @markdown DE de la diferencia de rho_c (escala menor − mayor) por evaluador, estimada en el piloto.
MARGEN_RHO = 0.05  # @param {type:"number"}
pot = pd.DataFrame([{"evaluadores": n, "dif_real_0": md.potencia_equivalencia(n, DE_PILOTO, MARGEN_RHO, 0.0, n_sim=2000),
                     "dif_real_0.02": md.potencia_equivalencia(n, DE_PILOTO, MARGEN_RHO, 0.02, n_sim=2000)}
                    for n in (10, 15, 20, 25, 30, 40)])
display(pot.round(2))
'''),
    code('''
# @title 4.3 Estimaciones de los evaluadores
if MODO_EJEMPLO:
    from mildeo.sinteticas import simular_estudio_9_5
    reales = pd.read_csv(EJEMPLO_REAL)
    reales = reales[reales["hoja"].isin(hojas_val["imagen"])]
    estimaciones = simular_estudio_9_5(reales, niveles9, niveles5, n_evaluadores=N_EVALUADORES)
    print("⚠️ Estimaciones SIMULADAS (modo ejemplo).")
else:
    reales = hojas_val.rename(columns={"imagen": "hoja", "severidad": "real"})[["hoja", "real"]]
    estimaciones = md.leer_estudio_cruzado(CARPETA_VALIDACION)
    print(len(estimaciones), "estimaciones leídas;", estimaciones.groupby("sesion").size().to_dict())
hay_datos = len(estimaciones) > 0 and estimaciones["sesion"].nunique() >= 2
if hay_datos:   # archivos para el análisis en R (etapa 5)
    estimaciones.to_csv(f"{CARPETA_VALIDACION}/estimaciones.csv", index=False)
    reales.to_csv(f"{CARPETA_VALIDACION}/reales.csv", index=False)
    tabla_niveles[["escala", "clase", "nivel"]].to_csv(f"{CARPETA_VALIDACION}/niveles.csv", index=False)
else:
    print("Aún no hay datos suficientes: realice las sesiones, llene los registros y vuelva a ejecutar.")
'''),
    code('''
# @title 4.4 Exactitud, efecto de la escala y equivalencia
from mildeo.validacion import resumen_sesiones, graficar_concordancia, modelo_mixto_error, equivalencia_desde_modelo
E9, E5 = f"{len(s9)}_clases", f"{len(s5)}_clases"
if hay_datos:
    tab = md.evaluar_evaluadores(estimaciones, reales)
    tab.round(4).to_csv(f"{CARPETA_VALIDACION}/estadisticos_por_evaluador.csv", index=False)
    display(resumen_sesiones(tab))
    for s in (E9, E5):
        print(f"Sin escala vs. {s}"); display(md.comparar_sesiones(tab, "0_sin_escala", s).round(4))
    equiv = md.comparar_escalas(tab, E9, E5, margenes={"rho_c": MARGEN_RHO, "r": 0.05, "Cb": 0.03, "EAM": 1.0})
    equiv.round(4).to_csv(f"{CARPETA_VALIDACION}/equivalencia_9_vs_5.csv", index=False)
    print(f"Equivalencia {E9} vs {E5} (TOST pareado; IC 90 % dentro de ±margen):")
    display(equiv[["estadistico", f"media_{E9}", f"media_{E5}", "diferencia_media", "ic_90_inf", "ic_90_sup",
                   "margen", "p_tost", "equivalentes"]].round(4))
    graficar_concordancia(estimaciones, reales, orden_sesiones=["0_sin_escala", E9, E5]).savefig(
        f"{CARPETA_VALIDACION}/concordancia.png", dpi=200); plt.show()
'''),
    code('''
# @title 4.5 Modelo mixto del error absoluto (diseño cruzado)
if hay_datos:
    con_escala = estimaciones[estimaciones["sesion"] != "0_sin_escala"]
    ajuste = modelo_mixto_error(con_escala, reales)
    print(ajuste.summary())
    termino = [t for t in ajuste.params.index if t.startswith("C(escala)")][0]
    eq_m = equivalencia_desde_modelo(ajuste, termino, margen=1.0)
    print("Equivalencia del EAM (margen ±1 punto):", eq_m)
    print("Nota: con efectos cruzados statsmodels puede avisar 'Converged: No'; los coeficientes se "
          "confirman con lme4 en R (etapa 5), que es el ajuste de referencia.")
'''),
    code('''
# @title 4.6 Evaluación por clases (ordinal) y confiabilidad
if hay_datos and estimaciones["clase"].notna().any():
    niveles_por_escala = {str(len(s9)): niveles9, str(len(s5)): niveles5}
    cl = md.evaluar_clases(estimaciones, reales, niveles_por_escala)
    cl.round(4).to_csv(f"{CARPETA_VALIDACION}/evaluacion_por_clases.csv", index=False)
    display(cl.groupby("escala")[["acierto_exacto", "acierto_mas_menos_1", "kappa_cuadratico", "rho_c_clase"]].agg(["mean", "std"]).round(3))
    print("Kappa NO se compara entre escalas (depende del número de clases). Equivalencia de rho_c de la clase convertida a %:")
    a = cl[cl.escala == str(len(s9))].set_index("evaluador")["rho_c_clase"]
    b = cl[cl.escala == str(len(s5))].set_index("evaluador")["rho_c_clase"]
    comunes = a.index.intersection(b.index)
    print(md.prueba_equivalencia_pareada(a[comunes], b[comunes], MARGEN_RHO))
    conf = pd.DataFrame([{"sesion": s, "ICC(2,1)": md.icc_2_1(estimaciones, s)} for s in sorted(estimaciones.sesion.unique())])
    conf.to_csv(f"{CARPETA_VALIDACION}/confiabilidad.csv", index=False); display(conf.round(3))
'''),

    # ---------------------------------------------------------------- 5
    md("""
# 5. Construcción y análisis en R (pliman y lme4)

Se ejecutan, desde este cuaderno (vía `rpy2`), los scripts
`R/escala_tres_clases_pliman.R` (dos corridas de `measure_disease()`, niveles,
selección y dibujo de las escalas) y `R/analisis_validacion.R` (Lin, TOST,
kappa y `lme4::lmer`). La primera vez instala los paquetes (varios minutos).
También puede correr los scripts en RStudio con las mismas carpetas.
"""),
    code('''
CONSTRUIR_EN_R = False   # @param {type:"boolean"}
ANALIZAR_EN_R = False    # @param {type:"boolean"}
PATRON_PLIMAN = "."      # @param {type:"string"}
# @markdown `PATRON_PLIMAN`: "." = todas las fotos. Si hay otros archivos en la carpeta, use la parte común del nombre (p. ej. "DSC").
if CONSTRUIR_EN_R or ANALIZAR_EN_R:
    try:
        import rpy2.robjects as ro
    except ImportError:
        %pip install -q rpy2
        import rpy2.robjects as ro
    ro.r('options(repos = "https://cloud.r-project.org")')
    ro.r(f'setwd("{RAIZ_REPO}")')   # rutas del repositorio en R = las de Python
    CARPETA_FOTOS, CARPETA_PALETAS, CARPETA_PLIMAN, CARPETA_SEVERIDAD, CARPETA_VALIDACION = (
        os.path.abspath(c) for c in (CARPETA_FOTOS, CARPETA_PALETAS, CARPETA_PLIMAN, CARPETA_SEVERIDAD, CARPETA_VALIDACION))
if CONSTRUIR_EN_R:
    ro.r('if (!requireNamespace("pliman", quietly = TRUE)) install.packages("pliman")')
    ro.r('if (!requireNamespace("EBImage", quietly = TRUE)) { if (!requireNamespace("BiocManager", quietly = TRUE)) install.packages("BiocManager"); BiocManager::install("EBImage", update = FALSE, ask = FALSE) }')
    ro.r(f'source("{RAIZ_REPO}/R/escala_tres_clases_pliman.R")')
    ro.r(f'sev <- medir_tres_clases_pliman("{CARPETA_FOTOS}", "{CARPETA_PALETAS}", patron = "{PATRON_PLIMAN}", salida = "{CARPETA_PLIMAN}")')
    ro.r(f'n9 <- niveles_n(min(sev$sev_total[sev$sev_total > 0]), max(sev$sev_total), {len(s9)}); s9 <- seleccionar_por_niveles(sev[sev$sev_total > 0, ], n9); s5 <- subescala(s9)')
    ro.r(f'dibujar_escala_r(s9, "{CARPETA_FOTOS}", "{CARPETA_PLIMAN}/escala_9_clases_R.png")')
    ro.r(f'dibujar_escala_r(s5, "{CARPETA_FOTOS}", "{CARPETA_PLIMAN}/escala_5_clases_R.png", ncol = 5)')
    ro.r(f'write.csv(comparar_con_python(sev, "{CARPETA_SEVERIDAD}/severidad.csv"), "{CARPETA_PLIMAN}/concordancia_python_R.csv")')
    print(pd.read_csv(f"{CARPETA_PLIMAN}/concordancia_python_R.csv", index_col=0).round(4))
    s9_r = list(ro.r("s9$imagen"))
    print("Mismas hojas en la escala de 9 (Python vs R):", s9_r == list(s9["imagen"]), s9_r)
if ANALIZAR_EN_R and hay_datos:
    ro.r('if (!requireNamespace("lme4", quietly = TRUE)) install.packages("lme4")')
    ro.r(f'source("{RAIZ_REPO}/R/analisis_validacion.R")')
    ro.r(f'res <- analizar_validacion("{CARPETA_VALIDACION}/estimaciones.csv", "{CARPETA_VALIDACION}/reales.csv", "{CARPETA_VALIDACION}/niveles.csv")')
    ro.r(f'write.csv(res$equivalencia, "{CARPETA_PLIMAN}/equivalencia_R.csv", row.names = FALSE)')
    print(pd.read_csv(f"{CARPETA_PLIMAN}/equivalencia_R.csv").round(4))
    print(ro.r("round(lme4::fixef(res$modelo), 4)"))
'''),

    # ---------------------------------------------------------------- 6
    md("# 6. Resumen"),
    code('''
from mildeo.proyecto import escribir_resumen
info = {"Fotos analizadas": len(tabla_ok), "Definición de síntoma": DEFINICION_SINTOMA,
        "Severidad total mín–máx (%)": f"{tabla_ok.severidad.min():.2f}–{tabla_ok.severidad.max():.2f}",
        "Escala de 9 clases (%)": ", ".join(f"{v:.1f}" for v in niveles9),
        "Escala de 5 clases (%)": ", ".join(f"{v:.1f}" for v in niveles5)}
if hay_datos:
    for _, f in equiv.iterrows():
        info[f"Equivalencia {f.estadistico}"] = (f"dif {f.diferencia_media:+.3f} [IC90 {f.ic_90_inf:+.3f}; {f.ic_90_sup:+.3f}], "
                                                 f"margen ±{f.margen} → {'equivalentes' if f.equivalentes else 'NO equivalentes'}")
print(open(escribir_resumen(R, info), encoding="utf-8").read())
zip_base = R["resumen"] / "resultados_estudio"
tmp = shutil.make_archive("/tmp/resultados_estudio", "zip", root_dir=CARPETA_SALIDA)
shutil.move(tmp, zip_base.with_suffix(".zip"))
if EN_COLAB and not CARPETA_PROYECTO.startswith("/content/drive"):
    from google.colab import files
    files.download(str(zip_base.with_suffix(".zip")))
'''),
])

# ---------------------------------------------------------------------------
# Cuaderno principal (v0.6): 0 configuración → 7 resumen, con paneles
# ---------------------------------------------------------------------------
GUIA = f"https://github.com/{USUARIO}/{REPO}/blob/main/docs/GUIA_PASO_A_PASO.md"
guardar("mildeo_pepino_completo.ipynb", [
    md(f"""
# Severidad de enfermedades foliares y escala diagramática a partir de fotos
{insignia("mildeo_pepino_completo.ipynb")}

Ejemplo: **mildeo del pepino**. Sirve para cualquier cultivo o enfermedad foliar.
Método de paletas de color de *pliman* (Olivoto et al., 2022), en Python.

| Paso | Qué hace | Dónde queda |
|---|---|---|
| **0** | Configuración y parámetros | `resultados/` en su carpeta del proyecto |
| **1** | Elegir la carpeta de imágenes y verlas todas | `01_imagenes/` |
| **2** | Elegir la carpeta de paletas y verlas | `02_paletas/` |
| **2B** | Calibrar las paletas (opcional): k-medias, balance, validación cruzada, píxeles dudosos | `02_paletas/calibracion/` |
| **2C** | Modelo: dos regresiones logísticas sobre RGB (como pliman) | `02_paletas/` |
| **3** | Severidad: tabla, gráfico A y gráfico B | `03_severidad/` |
| **4** | Imágenes procesadas con la paleta | `04_procesadas/` |
| **5** | Escala diagramática | `05_escala/` |
| **6** | Comparación con pliman (opcional) | `06_pliman/` |
| **7** | Resumen y descarga | `07_resumen/` |

**Cómo usarlo:** ejecute las celdas **una por una, de arriba abajo**, con el
botón ▶ de cada celda. En los pasos 1 y 2 aparece un panel para elegir la
carpeta. Guía completa: [GUIA_PASO_A_PASO.md]({GUIA}).
"""),

    # ------------------------------------------------------------------ 0
    md("# 0. Configuración y parámetros"),
    code(f'''
# @title ⚙️ 0. Configuración (instala todo; ejecútela primero)
REPO_URL = "https://github.com/{USUARIO}/{REPO}"

import os, sys, shutil
EN_COLAB = "google.colab" in sys.modules
if EN_COLAB:
    if not os.path.exists("/content/{REPO}/mildeo"):
        !rm -rf /content/{REPO}
        !git clone -q {{REPO_URL}} /content/{REPO}
    os.chdir("/content/{REPO}")
    %pip install -q -r requirements.txt
    try:
        from google.colab import output, data_table
        output.enable_custom_widget_manager()
        data_table.enable_dataframe_formatter()
    except Exception:
        pass
elif os.path.basename(os.getcwd()) == "notebooks":
    os.chdir("..")
sys.path.insert(0, os.getcwd())
RAIZ_REPO = os.getcwd()

import numpy as np, pandas as pd, matplotlib.pyplot as plt
from pathlib import Path
import mildeo as md
import mildeo.paneles as pn
print("✅ Listo. mildeo", md.__version__)
'''),
    code('''
# @title 🧾 0.1 Parámetros del proyecto
# @markdown **Cultivo y enfermedad** (sólo para los títulos y el resumen)
CULTIVO = "pepino"            # @param {type:"string"}
ENFERMEDAD = "mildeo velloso"  # @param {type:"string"}
# @markdown **Carpeta del proyecto en Google Drive**: aquí se guardan los resultados. Se crea sola.
CARPETA_PROYECTO = "/content/drive/MyDrive/mildeo_pepino"  # @param {type:"string"}
# @markdown **Análisis** (valores recomendados; vea la guía antes de cambiarlos)
MAX_LADO = 1600         # @param {type:"integer"}
FILTRO = 5              # @param {type:"integer"}
AREA_MIN_LESION = 20    # @param {type:"integer"}
# @markdown **Modo ejemplo**: márquelo sólo para probar con las imágenes de ejemplo del repositorio.
MODO_EJEMPLO = False    # @param {type:"boolean"}

if MODO_EJEMPLO:
    CARPETA_PROYECTO = ("/content/" if EN_COLAB else "") + "proyecto_ejemplo"
    CARPETA_IMAGENES = os.path.abspath("datos/ejemplo/fotos")
    CARPETA_PALETAS = os.path.abspath("datos/ejemplo/paletas")
elif EN_COLAB and CARPETA_PROYECTO.startswith("/content/drive"):
    from google.colab import drive
    drive.mount("/content/drive")   # acepte el permiso con su cuenta de Google

R = pn.crear_carpeta_resultados(CARPETA_PROYECTO)
config = pn.leer_config(R)
if not MODO_EJEMPLO:   # carpetas elegidas la vez anterior (si las hay)
    CARPETA_IMAGENES = config.get("carpeta_imagenes", "")
    CARPETA_PALETAS = config.get("carpeta_paletas", "")
fotos, paletas, modelo, tabla = [], None, None, None
'''),

    # ------------------------------------------------------------------ 1
    md("""
# 1. Cargar las imágenes

1. Suba a Google Drive la carpeta con sus fotos originales (en el navegador:
   **+ Nuevo → Subir carpeta**).
2. Ejecute la celda de abajo. Aparece un panel.
3. Pulse **🔎 Buscar en mi Drive**, elija su carpeta en la lista y pulse
   **✅ Usar esta carpeta**. También puede pegar la ruta en *Ruta*.
4. Revise la galería: deben verse **todas** sus fotos.

Las fotos no se modifican. La próxima vez, el cuaderno recuerda la carpeta.
"""),
    code('''
# @title 📁 1. Panel de imágenes
def usar_imagenes(carpeta):
    global fotos, CARPETA_IMAGENES
    encontradas = pn.listar_imagenes_carpeta(carpeta)
    if not encontradas:
        print(f"❌ No hay imágenes (.jpg, .png, .tif, .heic) en {carpeta}. Elija la carpeta que contiene las fotos.")
        return
    fotos, CARPETA_IMAGENES = encontradas, str(carpeta)
    inventario = pn.inventario_imagenes(fotos)
    inventario.to_csv(R["imagenes"] / "inventario_imagenes.csv", index=False)
    malas = inventario.loc[~inventario["legible"], "archivo"].tolist()
    print(f"✅ {len(fotos)} imágenes en {carpeta}")
    if malas:
        print("⚠️ No se pudieron abrir:", malas)
        fotos = [f for f in fotos if f.name not in malas]
    pn.galeria(fotos, ncol=6, titulo=f"Imágenes originales ({len(fotos)})",
               guardar=R["imagenes"] / "galeria_imagenes.jpg")
    if not MODO_EJEMPLO:
        pn.guardar_config(R, carpeta_imagenes=carpeta)

panel_imagenes = pn.panel_carpeta(
    "1. Imágenes originales", usar_imagenes, CARPETA_IMAGENES, buscar=md.buscar_carpetas_de_fotos,
    ayuda="Elija la carpeta de Google Drive donde están sus fotos.")
'''),

    # ------------------------------------------------------------------ 2
    md("""
# 2. Cargar las paletas

Una paleta es una imagen pequeña con píxeles de **una sola clase**. Prepárelas
recortando de sus fotos, con cualquier editor (Paint, GIMP, Fotos), varios
trozos de:

| Clase | Nombre del archivo (debe **empezar** así) |
|---|---|
| Tejido sano | `sano…` → `sano_1.png`, `sano_2.png` |
| Síntoma | `sintoma…` → `sintoma_1.png`, `sintoma_cafe.png` |
| Fondo | `fondo…` → `fondo_1.png` |

Póngalas en una carpeta de Drive (p. ej. `mildeo_pepino/paletas`), ejecute la
celda y elija esa carpeta en el panel. Se muestran todas las paletas cargadas
y tres fotos de prueba ya segmentadas.
"""),
    code('''
# @title 🎨 2. Panel de paletas
def usar_paletas(carpeta):
    global paletas, modelo, CARPETA_PALETAS
    P = pn.cargar_paletas_de_carpeta(carpeta)
    pn.mostrar_paletas_cargadas(P, guardar=R["paletas"] / "paletas_cargadas.png")
    if P["ignorados"]:
        print("ℹ️ Se ignoraron (el nombre no empieza con sano, sintoma o fondo):", ", ".join(P["ignorados"]))
    faltan = [c for c in ("sano", "sintoma", "fondo") if c not in P["pixeles"]]
    if faltan:
        print("❌ Faltan paletas de:", ", ".join(faltan))
        return
    paletas, CARPETA_PALETAS = P, str(carpeta)
    for clase, px in P["pixeles"].items():          # una imagen por clase (también para pliman)
        md.guardar_paleta(px, R["paletas"] / f"{clase}.png")
    modelo = md.ModeloPaletas(P["pixeles"]["sano"], P["pixeles"]["sintoma"], P["pixeles"]["fondo"],
                              filtro=FILTRO, area_min_lesion=AREA_MIN_LESION)
    modelo.guardar(R["paletas"] / "modelo_segmentacion.npz")
    ex = modelo.precision_entrenamiento()
    print(f"✅ Paletas listas. Exactitud: sano/síntoma {ex['sano_vs_sintoma']:.3f} · "
          f"fondo/hoja {ex['fondo_vs_hoja']:.3f} (ideal ≥ 0.97)")
    if min(ex.values()) < 0.97:
        print("⚠️ Hay colores parecidos entre clases: revise que cada recorte tenga una sola clase.")
    if not MODO_EJEMPLO:
        pn.guardar_config(R, carpeta_paletas=carpeta)
    for f in fotos[:: max(len(fotos) // 3, 1)][:3]:   # prueba rápida en tres fotos
        md.medir_severidad(f, modelo, max_lado=MAX_LADO).mostrar()
        plt.show()

if not fotos:
    print("⚠️ Primero elija la carpeta de imágenes en el paso 1.")
panel_paletas = pn.panel_carpeta(
    "2. Paletas de color", usar_paletas, CARPETA_PALETAS, buscar=pn.buscar_carpetas_de_paletas,
    etiqueta=lambda r: f"(sano {r.sano} · síntoma {r.sintoma} · fondo {r.fondo})",
    ayuda="Elija la carpeta con sus imágenes de paleta: sano…, sintoma…, fondo….")
'''),

    # ------------------------------------------------------------------ 2B
    md("""
# 2B. Calibrar las paletas (opcional, muy recomendado)

Las paletas del paso 2 funcionan si sus recortes cubren **toda** la variación
de color de las fotos. Si las fotos se tomaron en días, horas o con cámaras
distintas, unas paletas hechas con pocas fotos fallan en las demás: el modelo
confunde el verde claro con síntoma, o el síntoma con sombra. Esta sección
construye y revisa las paletas con un protocolo completo (sección 5 del
manual):

| Paso | Qué hace |
|---|---|
| **2B.1** | Definir qué es síntoma |
| **2B.2** | Elegir fotos de referencia que cubran todo el lote |
| **2B.3** | Tomar muestras: **A** agrupamiento de colores (k-medias), **B** recortes de un editor, **C** rectángulos |
| **2B.4** | Balancear las muestras entre fotos y limpiar reflejos y sombras |
| **2B.5** | Diagnosticar: validación cruzada y gráficos de solapamiento |
| **2B.6** | Refinar con el mapa de píxeles dudosos en fotos nuevas |
| **2C** | Modelo: dos regresiones logísticas sobre RGB, igual que `pliman::measure_disease()` |

Al terminar, las paletas calibradas **reemplazan** las del paso 2: se guardan
en `02_paletas/` (`sano.png`, `sintoma.png`, `fondo.png`, que también usa
pliman en el paso 6) y el paso 3 las usa. Si no quiere calibrar, salte a 3.
"""),
    md("""
## 2B.1 Definir qué es síntoma

Decida **antes** de tomar muestras qué color cuenta como enfermedad, escríbalo
y úselo igual en todas las fotos. Cambiar la definición cambia la severidad.

* **Mildeo velloso:** lesiones angulares amarillas (cloróticas) y café
  (necróticas) entre nervaduras. ¿Cuenta el halo amarillo pálido? Decídalo.
* **Mildeo polvoso (oídio):** colonias blancas o grises sobre el haz.
* **Otra enfermedad:** describa color y forma de la lesión típica.
"""),
    code('''
# @title 🧪 2B.1 Definición de síntoma y datos de la calibración
TIPO_SINTOMA = "velloso"   # @param ["velloso", "polvoso"]
# @markdown `velloso`: síntoma amarillo/café · `polvoso`: síntoma blanco/gris (sólo orienta las sugerencias de 2B.3A)
COLOR_FONDO = "azul"       # @param ["azul", "negro", "blanco"]
DEFINICION_SINTOMA = "Lesiones angulares cloróticas (amarillas) y necróticas (café) en el haz"  # @param {type:"string"}
PERSONA = "iniciales"      # @param {type:"string"}
if not fotos:
    raise RuntimeError("Primero elija la carpeta de imágenes en el paso 1.")
coleccion = md.ColectorPaletas(definicion_sintoma=DEFINICION_SINTOMA, enfermedad=TIPO_SINTOMA)
CAL = R["paletas"] / "calibracion"
CAL.mkdir(exist_ok=True)
print(f"Calibración con {len(fotos)} fotos. Definición: {DEFINICION_SINTOMA}")
'''),
    md("""
## 2B.2 Fotos de referencia

Las muestras deben salir de **6 a 10 fotos** que cubran el lote: claras y
oscuras, con poco y con mucho síntoma, y **de cada día o sesión de fotos**.
El cuaderno propone fotos repartidas en esos gradientes. Si sabe que sus fotos
vienen de grupos distintos (por ejemplo, dos días de muestreo), agregue a mano
al menos una de cada grupo en `AGREGAR`. Las demás fotos quedan para probar
en 2B.6.
"""),
    code('''
# @title 🖼️ 2B.2 Elegir fotos de referencia
N_REFERENCIA = 8   # @param {type:"integer"}
AGREGAR = ""       # @param {type:"string"}
QUITAR = ""        # @param {type:"string"}
# @markdown `AGREGAR` / `QUITAR`: nombres separados por comas, sin extensión (p. ej. `IMG_003, IMG_030`)
referencia = md.elegir_fotos_referencia(fotos, n=N_REFERENCIA)
por_nombre = {f.stem: f for f in fotos}
for n in [x.strip() for x in AGREGAR.split(",") if x.strip()]:
    if n in por_nombre and por_nombre[n] not in referencia:
        referencia.append(por_nombre[n])
    elif n not in por_nombre:
        print("⚠️ No existe:", n)
quitar = {x.strip() for x in QUITAR.split(",") if x.strip()}
referencia = [f for f in referencia if f.stem not in quitar]
prueba = [f for f in fotos if f not in referencia]
pn.galeria(referencia, ncol=min(len(referencia), 4), lado=360, tam=3,
           titulo=f"Fotos de referencia ({len(referencia)})", guardar=CAL / "fotos_referencia.jpg")
plt.show()
print("Referencia:", ", ".join(f.stem for f in referencia), f"· quedan {len(prueba)} fotos para probar")
'''),
    md("""
## 2B.3 Tomar muestras

Puede usar uno o varios métodos; todas las muestras se juntan.

### A. Agrupamiento de colores (k-medias), recomendado

Cada foto de referencia se divide en `K` grupos de color dentro de la hoja y 2
en el fondo. El cuaderno **sugiere** la clase de cada grupo; usted la revisa en
la figura.

* Un grupo que mezcla verde con amarillo o café → aumente `K` (10–12).
* Grupos de **transición** (borde hoja-fondo, halos difusos) → `descartar`.
* `EROSION` quita 2 píxeles del borde de cada región para no tomar colores
  de transición.
"""),
    code('''
# @title 🎯 2B.3A Agrupamiento de colores (k-medias)
K = 8          # @param {type:"integer"}
EROSION = 2    # @param {type:"integer"}
agrupamientos, sugerencias = {}, {}
for f in referencia:
    ag = md.agrupar_colores(md.leer_imagen(f, max_lado=700), k=K, nombre=f.stem)
    agrupamientos[f.stem] = ag
    sugerencias[f.stem] = ag.sugerir_asignacion(fondo=COLOR_FONDO, enfermedad=TIPO_SINTOMA)
    ag.mostrar(sugerencias[f.stem]); plt.show()
    print(f'"{f.stem}": {sugerencias[f.stem]},')
'''),
    md("""
**Corrija las asignaciones que no estén bien.** Copie la línea impresa bajo la
figura dentro de `CORRECCIONES` y cambie los números de grupo. Ejemplo:

```python
CORRECCIONES = {
    "IMG_003": {"sano": [2, 3, 4, 5, 6, 7], "sintoma": [0, 1], "fondo": [8, 9], "descartar": []},
}
```
"""),
    code('''
# @title ✅ 2B.3A Aceptar las asignaciones (con sus correcciones)
CORRECCIONES = {}
for nombre, ag in agrupamientos.items():
    coleccion.quitar(origen=nombre)   # evita duplicar si ejecuta la celda otra vez
    asignacion = CORRECCIONES.get(nombre, sugerencias[nombre])
    coleccion.agregar_varias(ag.paletas(asignacion, erosion=EROSION),
                             origen=nombre, persona=PERSONA, metodo="k-medias")
display(coleccion.resumen())
'''),
    md("""
### B. Recortes hechos con un editor (método clásico de pliman)

Si en el paso 2 ya cargó una carpeta de recortes (`sano_…`, `sintoma_…`,
`fondo_…`), puede sumarlos aquí. También puede indicar otra carpeta.
Cómo hacer recortes: abra la foto, amplíe al 200–400 %, seleccione un
rectángulo **dentro** de una zona de una sola clase, sin bordes, y guárdelo
como PNG con el nombre de la clase al inicio.
"""),
    code('''
# @title ✂️ 2B.3B Sumar recortes de un editor
USAR_RECORTES_PASO_2 = True   # @param {type:"boolean"}
OTRA_CARPETA_RECORTES = ""    # @param {type:"string"}
coleccion.quitar(origen="recortes_editor")
if USAR_RECORTES_PASO_2 and paletas is not None:
    coleccion.agregar_varias(paletas["pixeles"], origen="recortes_editor", persona=PERSONA, metodo="editor")
if OTRA_CARPETA_RECORTES:
    extra = pn.cargar_paletas_de_carpeta(OTRA_CARPETA_RECORTES)
    coleccion.agregar_varias(extra["pixeles"], origen="recortes_editor", persona=PERSONA, metodo="editor")
display(coleccion.resumen())
'''),
    md("""
### C. Rectángulos por coordenadas

Sirve para agregar colores que faltan, sobre todo las zonas que el mapa de
píxeles dudosos (2B.6) marque. Ejecute primero con `CAJAS` vacío para ver la
foto con una cuadrícula y leer las coordenadas `(x0, y0, x1, y1)`.
"""),
    code('''
# @title ▭ 2B.3C Rectángulos por coordenadas
FOTO_CAJAS = ""   # @param {type:"string"}
# @markdown Nombre de la foto sin extensión (vacío = la primera de referencia)
CAJAS = {"sano": [], "sintoma": [], "fondo": []}   # p. ej. {"sano": [(410, 300, 430, 320)], ...}
from mildeo.visualizacion import mostrar_con_cuadricula, dibujar_cajas
f_cajas = por_nombre.get(FOTO_CAJAS.strip(), referencia[0])
img_cajas = md.leer_imagen(f_cajas, max_lado=MAX_LADO)
if any(CAJAS.values()):
    dibujar_cajas(img_cajas, CAJAS); plt.show()
    for clase, lista in CAJAS.items():
        if lista:
            coleccion.agregar(clase, md.paleta_desde_cajas(img_cajas, lista),
                              origen=f_cajas.stem + "_cajas", persona=PERSONA, metodo="cajas")
    display(coleccion.resumen())
else:
    mostrar_con_cuadricula(img_cajas, paso=50); plt.show()
'''),
    md("""
## 2B.4 Balancear y limpiar

* **Balancear:** de cada foto (u origen) se toman como máximo `N_POR_FOTO`
  píxeles por clase, para que ninguna foto domine la paleta.
* **Limpiar:** se quitan los reflejos (píxeles casi blancos) de *sano* y las
  sombras (casi negros) de *síntoma*.

Revise el muestrario: **no debe aparecer** verde en *síntoma*, amarillo o café
en *sano*, ni azul en ninguna clase de hoja.
"""),
    code('''
# @title ⚖️ 2B.4 Balancear y limpiar
N_POR_FOTO = 3000          # @param {type:"integer"}
BRILLO_MAX_SANO = 0.95     # @param {type:"number"}
BRILLO_MIN_SINTOMA = 0.05  # @param {type:"number"}
pal_cal = coleccion.paletas(n_por_origen=N_POR_FOTO)
faltan = [c for c in ("sano", "sintoma", "fondo") if c not in pal_cal or len(pal_cal[c]) == 0]
if faltan:
    raise RuntimeError("Faltan muestras de: " + ", ".join(faltan) + ". Vuelva a 2B.3.")
pal_cal["sano"] = md.filtrar_paleta(pal_cal["sano"], brillo_max=BRILLO_MAX_SANO)
pal_cal["sintoma"] = md.filtrar_paleta(pal_cal["sintoma"], brillo_min=BRILLO_MIN_SINTOMA)
md.mostrar_paletas(pal_cal)
plt.savefig(CAL / "muestrario.png", dpi=150, bbox_inches="tight"); plt.show()
print({c: len(p) for c, p in pal_cal.items()}, "píxeles por clase")
'''),
    md("""
## 2B.5 Diagnóstico

* **Validación cruzada** (5 pliegues) de los dos modelos: fondo vs. hoja y
  sano vs. síntoma. Meta: exactitud **≥ 0.97** en ambos y en cada clase.
* **Gráficos de solapamiento:** las nubes de cada clase (plano rojo-verde,
  tono-saturación e índice GLI) deben estar separadas. Si se solapan, hay
  colores ambiguos: revise las asignaciones de 2B.3, quite esos píxeles o
  pruebe `VARIABLES = "RGB+HSV"` (más robusto ante sombras, pero pliman no lo
  tiene, y la comparación del paso 6 ya no sería con el mismo modelo).
"""),
    code('''
# @title 🩺 2B.5 Validación cruzada y solapamiento
VARIABLES = "RGB"   # @param ["RGB", "RGB+HSV"]
diag, fig_diag = md.diagnostico_paletas(pal_cal, variables=VARIABLES)
fig_diag.savefig(CAL / "diagnostico_solapamiento.png", dpi=150, bbox_inches="tight"); plt.show()
diag.to_csv(CAL / "diagnostico_validacion_cruzada.csv", index=False)
display(diag)
if (diag.select_dtypes("number") < 0.97).any().any():
    print("⚠️ Algún valor < 0.97: hay colores compartidos entre clases. Revise 2B.3 y 2B.4.")
else:
    print("✅ Las clases se separan bien.")
'''),
    md("""
## 2B.6 Refinar con el mapa de píxeles dudosos

Se ajusta un modelo provisional y se mide, en fotos que **no** se usaron para
las paletas, qué porcentaje de la hoja queda con probabilidad de síntoma entre
0.2 y 0.8 (el modelo "duda"). Luego se muestran las fotos con más duda:

* **amarillo** = duda entre sano y síntoma; **cian** = duda entre hoja y fondo;
* unos pocos píxeles dudosos en el borde de las lesiones son normales;
* si aparecen **zonas** dudosas (reflejos, sombras, verde claro, nervaduras),
  agregue esa foto en `AGREGAR` (2B.2) o tome rectángulos de esas zonas (2B.3C)
  con la clase correcta, y repita 2B.3A → 2B.6.

Como guía, menos de 2–3 % de píxeles dudosos por foto es un buen resultado.
"""),
    code('''
# @title 🔍 2B.6 Mapa de píxeles dudosos en fotos nuevas
N_REVISAR = 20   # @param {type:"integer"}
N_MOSTRAR = 3    # @param {type:"integer"}
modelo_cal = md.ModeloPaletas(pal_cal["sano"], pal_cal["sintoma"], pal_cal["fondo"], variables=VARIABLES,
                              filtro=FILTRO, area_min_lesion=AREA_MIN_LESION)
dudas = pn.fotos_mas_dudosas(modelo_cal, prueba or fotos, n_revisar=N_REVISAR)
dudas.to_csv(CAL / "pixeles_dudosos.csv", index=False)
display(dudas[["imagen", "dudosos_pct"]])
for _, fila in dudas.head(N_MOSTRAR).iterrows():
    fig_m, pct = md.mapa_incertidumbre(modelo_cal, fila.ruta, max_lado=MAX_LADO)
    fig_m.savefig(CAL / f"dudosos_{fila.imagen}.png", dpi=110, bbox_inches="tight"); plt.show()
print("Fotos con más duda: agréguelas en AGREGAR (2B.2) y repita si sus zonas dudosas son grandes.")
'''),
    # ------------------------------------------------------------------ 2C
    md("""
# 2C. Modelo: dos regresiones logísticas sobre RGB

Es el mismo modelo de `pliman::measure_disease()`. Cada píxel tiene tres
valores de color, R, G y B, entre 0 y 1. Con las paletas se ajustan **dos
regresiones logísticas** (modelos lineales generalizados binomiales):

1. **Fondo vs. hoja**, con todos los píxeles de las tres paletas:
   logit P(hoja) = b₀ + b_R·R + b_G·G + b_B·B
2. **Sano vs. síntoma**, sólo con los píxeles de hoja:
   logit P(síntoma) = c₀ + c_R·R + c_G·G + c_B·B

En cada foto se aplica primero el modelo 1 (P > 0.5 = hoja), luego el
modelo 2 dentro de la hoja (P > 0.5 = síntoma). Después se aplica el filtro de
mediana (`FILTRO`), se rellenan los huecos de la hoja y se quitan las manchas
menores de `AREA_MIN_LESION` píxeles. Severidad = píxeles de síntoma ÷
píxeles de hoja × 100.

Esta celda ajusta el modelo **final** con las paletas calibradas, muestra sus
coeficientes, lo guarda y reemplaza el del paso 2.
"""),
    code('''
# @title 🧮 2C. Ajustar y guardar el modelo calibrado
modelo = md.ModeloPaletas(pal_cal["sano"], pal_cal["sintoma"], pal_cal["fondo"], variables=VARIABLES,
                          filtro=FILTRO, area_min_lesion=AREA_MIN_LESION)
coef = pn.tabla_modelo(modelo)
coef.to_csv(R["paletas"] / "coeficientes_modelo.csv", index=False)
display(coef)
ex = modelo.precision_entrenamiento()
print(f"Exactitud sobre las paletas: fondo/hoja {ex['fondo_vs_hoja']:.3f} · sano/síntoma {ex['sano_vs_sintoma']:.3f}")
for clase in ("sano", "sintoma", "fondo"):              # reemplaza las paletas del paso 2 (también para pliman)
    md.guardar_paleta(pal_cal[clase], R["paletas"] / f"{clase}.png")
modelo.guardar(R["paletas"] / "modelo_segmentacion.npz")
import json, datetime
registro = {
    "fecha": datetime.date.today().isoformat(), "cultivo": CULTIVO, "enfermedad": ENFERMEDAD,
    "definicion_sintoma": DEFINICION_SINTOMA, "persona": PERSONA, "fondo": COLOR_FONDO, "variables": VARIABLES,
    "fotos_referencia": [f.stem for f in referencia], "k": K, "erosion": EROSION, "n_por_foto": N_POR_FOTO,
    "filtros": {"brillo_max_sano": BRILLO_MAX_SANO, "brillo_min_sintoma": BRILLO_MIN_SINTOMA},
    "pixeles_por_clase": {c: int(len(p)) for c, p in pal_cal.items()},
    "validacion_cruzada": json.loads(diag.to_json(orient="records")),
    "coeficientes": json.loads(coef.to_json(orient="records")),
    "pixeles_dudosos_mediana_pct": float(dudas["dudosos_pct"].median()),
    "muestras": json.loads(coleccion.resumen().to_json(orient="records")),
}
with open(R["paletas"] / "registro_paletas.json", "w", encoding="utf-8") as fh:
    json.dump(registro, fh, ensure_ascii=False, indent=2)
if VARIABLES != "RGB":
    print("ℹ️ Usó RGB+HSV: pliman (paso 6) sólo usa RGB, así que la comparación no será con el mismo modelo.")
print("✅ Modelo calibrado guardado en 02_paletas/. Los pasos 3 a 7 usarán este modelo.")
'''),

    # ------------------------------------------------------------------ 3
    md("""
# 3. Cálculo de severidad

Severidad (%) = área con síntoma ÷ área de la hoja × 100, en cada imagen.
"""),
    code('''
# @title 📊 3. Tabla de severidad
if not fotos or modelo is None:
    raise RuntimeError("Primero elija las imágenes (paso 1) y las paletas (paso 2).")
tabla = md.medir_lote(fotos, modelo, max_lado=MAX_LADO, guardar_procesadas=R["procesadas"])
tabla = tabla.sort_values("severidad").reset_index(drop=True)
tabla.to_csv(R["severidad"] / "severidad.csv", index=False)
s = tabla["severidad"]
resumen_sev = pd.DataFrame({"hojas": [len(s)], "media": [s.mean()], "desv_est": [s.std()], "minimo": [s.min()],
                            "mediana": [s.median()], "maximo": [s.max()]}).round(2)
resumen_sev.to_csv(R["severidad"] / "resumen_severidad.csv", index=False)
display(resumen_sev)
display(tabla[["imagen", "severidad", "area_hoja_px", "area_sintoma_px", "n_lesiones"]].round(2))
'''),
    code('''
# @title 📈 3. Gráficos A y B
if tabla is None:
    raise RuntimeError("Primero ejecute el paso 3 (cálculo de severidad).")
pn.grafico_severidad(tabla, guardar=R["severidad"] / "grafico_A_severidad.png"); plt.show()
pn.grafico_sano_sintoma(tabla, guardar=R["severidad"] / "grafico_B_sano_sintoma.png"); plt.show()
'''),

    # ------------------------------------------------------------------ 4
    md("""
# 4. Imágenes procesadas con la paleta

Cada hoja con el área sintomática en **magenta** y el fondo en blanco,
ordenadas de menor a mayor severidad. Revíselas: si alguna está mal segmentada
(sombras, reflejos, fondo dentro de la hoja), escriba su nombre en `EXCLUIR`
para que no entre en la escala ni en el resumen, o mejore las paletas (paso 2).
"""),
    code('''
# @title 🖼️ 4. Galería de imágenes procesadas
if tabla is None:
    raise RuntimeError("Primero ejecute el paso 3 (cálculo de severidad).")
pn.galeria_procesadas(tabla, R["procesadas"], guardar_en=R["procesadas"])
'''),
    code('''
# @title Ver una imagen en detalle y excluir imágenes mal segmentadas
VER_IMAGEN = ""   # @param {type:"string"}
EXCLUIR = ""      # @param {type:"string"}
# @markdown `VER_IMAGEN`: nombre sin extensión (p. ej. DSC_3490). `EXCLUIR`: nombres separados por comas.
if tabla is None:
    raise RuntimeError("Primero ejecute el paso 3 (cálculo de severidad).")
if VER_IMAGEN:
    ruta = next((f for f in fotos if f.stem == VER_IMAGEN.strip()), None)
    if ruta:
        md.medir_severidad(ruta, modelo, max_lado=MAX_LADO).mostrar(); plt.show()
    else:
        print("No se encontró", VER_IMAGEN)
excluir = {x.strip() for x in EXCLUIR.split(",") if x.strip()}
tabla_ok = tabla[~tabla["imagen"].isin(excluir)].copy()
tabla_ok.to_csv(R["severidad"] / "severidad_revisada.csv", index=False)
print(f"{len(tabla_ok)} hojas para la escala y el resumen" + (f" (excluidas: {', '.join(sorted(excluir))})" if excluir else ""))
'''),

    # ------------------------------------------------------------------ 5
    md("""
# 5. Escala diagramática

Se eligen hojas reales cuya severidad medida está más cerca de cada nivel.
`mixto` (recomendado): niveles extra por debajo de 10 % e incrementos lineales
hasta el máximo observado. Con `manual` puede escribir sus propios niveles.
"""),
    code('''
# @title 📐 5. Escala diagramática
METODO = "mixto"   # @param ["mixto", "lineal", "logaritmico", "manual"]
NIVELES_MANUALES = "2, 4, 8, 16, 24, 32, 40, 47"   # @param {type:"string"}
REEMPLAZAR = ""    # @param {type:"string"}
# @markdown `REEMPLAZAR`: para cambiar una hoja de la escala, escriba `elegida>nueva` (p. ej. `DSC_3490>DSC_3502`).
if "tabla_ok" not in globals():
    raise RuntimeError("Primero ejecute los pasos 3 y 4.")
candidatas = tabla_ok[tabla_ok["severidad"] > 0]
smin, smax = candidatas["severidad"].min(), candidatas["severidad"].max()
niveles = ([float(x) for x in NIVELES_MANUALES.split(",")] if METODO == "manual"
           else md.niveles_sugeridos(smin, smax, METODO))
seleccion = md.seleccionar_por_niveles(candidatas, niveles)
for par in [p for p in REEMPLAZAR.split(",") if ">" in p]:
    vieja, nueva = (x.strip() for x in par.split(">"))
    fila = candidatas[candidatas["imagen"] == nueva]
    if len(fila) and (seleccion["imagen"] == vieja).any():
        i = seleccion.index[seleccion["imagen"] == vieja][0]
        for col in fila.columns:
            seleccion.loc[i, col] = fila.iloc[0][col]
seleccion.to_csv(R["escala"] / "escala_seleccion.csv", index=False)
print(f"Severidad observada: {smin:.1f} – {smax:.1f} %  ·  niveles: {niveles}")
display(seleccion[["nivel_objetivo", "imagen", "severidad", "diferencia", "aceptable"]].round(2))
titulo = f"Escala diagramática — {ENFERMEDAD} en {CULTIVO}"
for estilo in ("original", "color", "esquema"):
    md.dibujar_escala(seleccion, modelo, estilo=estilo, ncol=4, titulo=titulo, max_lado=MAX_LADO,
                      guardar=R["escala"] / f"escala_{estilo}")
    plt.show() if estilo == "original" else plt.close()
print("Guardada en", R["escala"], "(estilos original, color y esquema; PNG 300 dpi y PDF)")
'''),

    # ------------------------------------------------------------------ 6
    md("""
# 6. Comparación con pliman (opcional)

Mide las mismas imágenes con `pliman::measure_disease()` en R, con las mismas
paletas, y compara con Python. La primera vez instala pliman y EBImage
(5-10 minutos). Las fotos se reducen al mismo tamaño que en Python, lo que
también evita el error de R *protect(): protection stack overflow*.
"""),
    code('''
# @title 🔁 6. Comparación con pliman
COMPARAR_CON_PLIMAN = False   # @param {type:"boolean"}
if COMPARAR_CON_PLIMAN and tabla is None:
    raise RuntimeError("Primero ejecute el paso 3 (cálculo de severidad).")
if COMPARAR_CON_PLIMAN:
    inv = pd.read_csv(R["imagenes"] / "inventario_imagenes.csv")
    lado = inv[["ancho", "alto"]].max(axis=1).median()
    reduccion = int(min(100, round(MAX_LADO / lado * 100)))
    print(f"pliman reducirá las fotos al {reduccion} % (lado mayor ≈ {MAX_LADO} px, como en Python).")
    try:
        import rpy2.robjects as ro
    except ImportError:
        %pip install -q rpy2
        import rpy2.robjects as ro
    ro.r('options(repos = "https://cloud.r-project.org")')
    ro.r('if (!requireNamespace("pliman", quietly = TRUE)) install.packages("pliman")')
    ro.r('if (!requireNamespace("EBImage", quietly = TRUE)) { if (!requireNamespace("BiocManager", quietly = TRUE)) install.packages("BiocManager"); BiocManager::install("EBImage", update = FALSE, ask = FALSE) }')
    ro.r(f'setwd("{RAIZ_REPO}"); source("{RAIZ_REPO}/R/severidad_pliman.R")')
    ro.r(f'res <- medir_con_pliman("{os.path.abspath(CARPETA_IMAGENES)}", "{os.path.abspath(R["paletas"])}", patron = ".", '
         f'carpeta_salida = "{os.path.abspath(R["pliman"])}", filtro = {FILTRO}, '
         f'redimensionar = {reduccion if reduccion < 100 else "FALSE"})')
    sev_r = pd.read_csv(R["pliman"] / "severidad_pliman.csv")
    sev_r["imagen"] = sev_r["img"].astype(str).str.replace(r"\\.[^.]+$", "", regex=True)
    comp = tabla.merge(sev_r[["imagen", "symptomatic"]].rename(columns={"symptomatic": "severidad_pliman"}), on="imagen")
    comp.to_csv(R["pliman"] / "comparacion_python_pliman.csv", index=False)
    conc = md.lin_ccc(comp["severidad_pliman"], comp["severidad"])
    print(f"{len(comp)} imágenes · concordancia de Lin ρc = {conc['rho_c']:.3f} · r = {conc['r']:.3f} · "
          f"diferencia media absoluta = {conc['EAM']:.2f} puntos")
    fig, ax = plt.subplots(figsize=(5.5, 5.5))
    tope = max(comp["severidad"].max(), comp["severidad_pliman"].max()) * 1.05
    ax.plot([0, tope], [0, tope], "--", color="#888888", lw=1, label="línea 1:1")
    ax.scatter(comp["severidad_pliman"], comp["severidad"], s=22, color=pn.CAFE_SINTOMA)
    ax.set_xlabel("Severidad con pliman (%)"); ax.set_ylabel("Severidad con Python (%)")
    ax.set_title(f"Python vs. pliman: ρc = {conc['rho_c']:.3f}", loc="left"); ax.legend(frameon=False)
    fig.savefig(R["pliman"] / "comparacion_python_pliman.png", dpi=200, bbox_inches="tight"); plt.show()
else:
    conc = None
    print("Comparación con pliman desactivada (marque COMPARAR_CON_PLIMAN para hacerla).")
'''),

    # ------------------------------------------------------------------ 7
    md("# 7. Resumen y descarga de datos"),
    code('''
# @title 📦 7. Resumen y descarga
if "seleccion" not in globals():
    raise RuntimeError("Primero ejecute los pasos 3, 4 y 5.")
lineas = [
    f"Análisis de severidad — {ENFERMEDAD} en {CULTIVO}",
    f"Fecha: {pd.Timestamp.now():%Y-%m-%d %H:%M}",
    f"Imágenes: {CARPETA_IMAGENES} ({len(fotos)} fotos)",
    f"Paletas: {CARPETA_PALETAS}",
    f"Hojas en el resumen: {len(tabla_ok)}",
    f"Severidad (%): media {tabla_ok.severidad.mean():.2f} · DE {tabla_ok.severidad.std():.2f} · "
    f"mín {tabla_ok.severidad.min():.2f} · mediana {tabla_ok.severidad.median():.2f} · máx {tabla_ok.severidad.max():.2f}",
    "Escala diagramática (%): " + ", ".join(f"{v:.1f}" for v in sorted(seleccion["severidad"])),
]
if conc:
    lineas.append(f"Python vs. pliman: ρc = {conc['rho_c']:.3f}, r = {conc['r']:.3f}")
texto = "\\n".join(lineas)
(R["resumen"] / "resumen.txt").write_text(texto, encoding="utf-8")
print(texto)
destino = R["resumen"] / "resultados.zip"
if destino.exists():
    destino.unlink()   # no meter el zip anterior dentro del nuevo
zip_tmp = shutil.make_archive("/tmp/resultados", "zip", root_dir=R["resultados"], base_dir=".")
shutil.move(zip_tmp, destino)
print("\\nCarpetas de resultados:")
for d in sorted(R["resultados"].iterdir()):
    if d.is_dir():
        print(f"  {d.name}/  ({sum(1 for x in d.rglob('*') if x.is_file())} archivos)")
if EN_COLAB:
    from google.colab import files
    files.download(str(destino))   # descarga el .zip a su computador
'''),
])
