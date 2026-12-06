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
N_REFERENCIA = 6  # @param {type:"integer"}
referencia = md.elegir_fotos_referencia(fotos, n=N_REFERENCIA)
# Para elegirlas a mano: referencia = [Path(CARPETA_FOTOS) / "nombre.jpg", ...]
from pathlib import Path
from PIL import Image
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
    ag = md.agrupar_colores(f, k=K)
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
FOTO_CAJAS = referencia[0]
img_cajas = md.leer_imagen(FOTO_CAJAS)
CAJAS = {"sano": [], "sintoma": [], "fondo": []}   # p. ej. {"sintoma": [(410, 300, 430, 320)]}
if any(CAJAS.values()):
    dibujar_cajas(img_cajas, CAJAS)
    for clase, lista in CAJAS.items():
        if lista:
            coleccion.agregar(clase, md.paleta_desde_cajas(img_cajas, lista),
                              origen=FOTO_CAJAS.stem, persona=PERSONA, metodo="cajas")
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
source("R/severidad_pliman.R")
res <- medir_con_pliman(carpeta_fotos = "datos/ejemplo/fotos",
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
