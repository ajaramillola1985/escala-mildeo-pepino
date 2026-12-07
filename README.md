# escala-mildeo-pepino

**Severidad del mildeo en pepino (*Cucumis sativus*) a partir de fotografías de campo, y construcción y validación de una escala diagramática.** El análisis se hace en Python dentro de Google Colab, siguiendo la metodología del paquete R [pliman](https://tiagoolivoto.github.io/pliman/).

El repositorio cubre las dos enfermedades que en español se llaman "mildeo": el **mildeo velloso** (*Pseudoperonospora cubensis*) y el **mildeo polvoso u oídio** (*Podosphaera xanthii*).

### ▶️ Cuaderno único (recomendado)

Todo el trabajo en un solo cuaderno de Colab: paletas → severidad → escala → validación (y comprobación opcional con pliman).

[![Abrir en Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/ajaramillola1985/escala-mildeo-pepino/blob/main/notebooks/mildeo_pepino_completo.ipynb)  `notebooks/mildeo_pepino_completo.ipynb`

### 🔬 Cuaderno del estudio: tres clases de tejido y escala de 9 vs. 5 clases

Separa la clorosis de la necrosis (sano, clorosis y necrosis), construye una escala de 9 clases y otra de 5 clases anidada en ella, con Python y con R (pliman), y prueba si las dos escalas son equivalentes. Para eso usa un diseño cruzado con evaluadores, la prueba de equivalencia TOST y un modelo mixto.

[![Abrir en Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/ajaramillola1985/escala-mildeo-pepino/blob/main/notebooks/estudio_tres_clases_9vs5.ipynb)  `notebooks/estudio_tres_clases_9vs5.ipynb` · scripts `R/escala_tres_clases_pliman.R` y `R/analisis_validacion.R`

### Cuadernos por etapas (opcional)

Las mismas etapas en cuadernos separados, útiles para clase o para repetir una sola etapa.

| Cuaderno | Abrir |
|---|---|
| 00 · Inicio rápido (flujo completo con datos de ejemplo) | [![Abrir en Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/ajaramillola1985/escala-mildeo-pepino/blob/main/notebooks/00_inicio_rapido.ipynb) |
| 01 · Construcción de paletas de color | [![Abrir en Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/ajaramillola1985/escala-mildeo-pepino/blob/main/notebooks/01_construir_paletas.ipynb) |
| 02 · Medición de severidad | [![Abrir en Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/ajaramillola1985/escala-mildeo-pepino/blob/main/notebooks/02_medir_severidad.ipynb) |
| 03 · Escala diagramática | [![Abrir en Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/ajaramillola1985/escala-mildeo-pepino/blob/main/notebooks/03_escala_diagramatica.ipynb) |
| 04 · Validación con evaluadores | [![Abrir en Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/ajaramillola1985/escala-mildeo-pepino/blob/main/notebooks/04_validacion_escala.ipynb) |
| 05 · Comprobación con pliman (entorno R) | [![Abrir en Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/ajaramillola1985/escala-mildeo-pepino/blob/main/notebooks/05_comparacion_pliman_R.ipynb) |

> Si hace un *fork* de este repositorio, cambie `ajaramillola1985` por su usuario en los enlaces y en `scripts/construir_cuadernos.py` (sección 2 del manual).

📘 **[Manual de uso](docs/MANUAL_DE_USO.md)** · 📤 **[Guía para subir sus imágenes](docs/GUIA_SUBIR_IMAGENES.md)** · 📚 **[Revisión de escalas existentes](docs/revision_escalas.md)**

![Segmentación](docs/img/segmentacion_ejemplo.jpg)

![Escala de ejemplo](docs/img/escala_ejemplo.jpg)

*Ambas figuras se hicieron con hojas sintéticas de ejemplo; no corresponden a datos reales.*

## Flujo de trabajo

1. **Fotografiar** 100-150 hojas sobre un fondo azul o negro mate, con luz difusa, y **subirlas** a Google Drive (vea la [guía](docs/GUIA_SUBIR_IMAGENES.md)). La etapa 0 del cuaderno revisa las fotos y crea la carpeta de salidas `resultados/00_…` a `06_…`.
2. **Paletas de color** de tejido sano, síntoma y fondo. El cuaderno 01 y la sección 5 del manual guían todo el proceso:
   * definir qué es síntoma;
   * elegir fotos de referencia;
   * tomar muestras por agrupamiento de colores (k-medias), por recortes de un editor o por rectángulos;
   * balancear las muestras entre fotos y limpiar reflejos y sombras;
   * diagnosticar con validación cruzada y gráficos de solapamiento;
   * refinar con un mapa de píxeles dudosos en fotos nuevas.
3. **Modelo**: dos regresiones logísticas sobre los valores RGB, igual que `pliman::measure_disease()`.
4. **Severidad** de cada hoja, con imágenes de control de calidad.
5. **Escala**: niveles recomendados, que van del mínimo al máximo observado, de 6 a 10 diagramas, con incrementos de 15 % o menos y niveles extra por debajo de 10 %. Se elige la hoja real más cercana a cada nivel y se dibuja en uno de tres estilos.
6. **Validación**: 15-20 evaluadores estiman la severidad sin escala y con escala. Se calculan la concordancia de Lin (ρc, r, Cb, v, u), la regresión, el error absoluto medio, el ICC y el R² entre evaluadores.

## ¿Ya existen escalas?

* **Mildeo velloso del pepino:** hay una escala validada. González-Acevedo et al. (2026, *Rev. Mex. Fitopatol.* 44(2)) proponen 8 diagramas dibujados a mano: 2, 4, 8, 16, 24, 32, 40 y 47 %. Con la escala, ρc pasó de 0.15 a 0.90-0.93.
* **Oídio del pepino:** no se encontró ninguna escala validada que funcione bien. Una tesis mexicana sobre la cenicilla concluyó que su escala era poco precisa. La referencia más cercana es la de oídio en sandía de Nascimento et al. (2020).

Los detalles y todas las citas están en [docs/revision_escalas.md](docs/revision_escalas.md).

## Estructura

```
mildeo/               paquete Python
  indices.py          índices RGB (como image_index de pliman)
  paletas.py          lectura y guardado de paletas
  construccion_paletas.py  k-medias, colector de muestras, limpieza, diagnóstico, mapa de incertidumbre
  segmentacion.py     ModeloPaletas (GLM) y ModeloIndices (Otsu)
  severidad.py        medir_severidad / medir_lote
  escala.py           niveles, selección de hojas, dibujo de la escala (sad)
  proyecto.py         carpeta de salidas, subida y revisión de fotos
  validacion.py       Lin, regresión, ICC, preparación de sesiones
  visualizacion.py    figuras de control y selector interactivo
  sinteticas.py       hojas y evaluadores sintéticos (práctica y pruebas)
notebooks/            cuadernos de Colab 00-05
R/severidad_pliman.R  el mismo análisis con pliman
scripts/              línea de comandos, datos de ejemplo, generación de cuadernos
datos/ejemplo/        imágenes SINTÉTICAS con severidad conocida + paletas
datos/plantillas/     plantillas CSV de metadatos y estimaciones
docs/                 manual y revisión bibliográfica
tests/                pruebas automáticas (pytest)
```

## Uso rápido en Python

```python
import mildeo as md
m = md.ModeloPaletas(md.leer_paleta("paletas/sano.png"),
                     md.leer_paleta("paletas/sintoma.png"),
                     md.leer_paleta("paletas/fondo.png"))
tabla = md.medir_lote("fotos", m, patron="*.jpg", guardar_procesadas="procesadas")
sel = md.seleccionar_por_niveles(tabla, md.niveles_sugeridos(tabla.severidad.min(), tabla.severidad.max()))
md.dibujar_escala(sel, m, estilo="original", guardar="escala")
```

Por línea de comandos:

```bash
python scripts/analizar_lote.py --fotos fotos --paletas paletas --salida resultados --patron "*.jpg" --escala
```

## Cómo citar

Si usa este repositorio, cite también pliman:

* Olivoto, T., Andrade, S.M.P. y Del Ponte, E.M. (2022). Measuring plant disease severity in R: introducing and evaluating the pliman package. *Tropical Plant Pathology* 47: 95-104.

Vea también `CITATION.cff`.

Licencia MIT.
