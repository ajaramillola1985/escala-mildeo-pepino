# Manual de uso — `escala-mildeo-pepino`

Severidad del mildeo en pepino a partir de fotografías de campo y construcción y validación de una escala diagramática. El trabajo se hace con Python en Google Colab, siguiendo la metodología del paquete R **pliman**.

---

## Contenido

1. [Qué hace el proyecto](#1-qué-hace-el-proyecto)
2. [Primeros pasos: GitHub y Google Colab](#2-primeros-pasos-github-y-google-colab)
3. [Organización de datos en Google Drive](#3-organización-de-datos-en-google-drive)
4. [Muestreo y protocolo fotográfico](#4-muestreo-y-protocolo-fotográfico)
5. [Construcción de paletas de color](#5-construcción-de-paletas-de-color)
6. [Medición de severidad](#6-medición-de-severidad)
7. [Construcción de la escala diagramática](#7-construcción-de-la-escala-diagramática)
8. [Validación de la escala](#8-validación-de-la-escala)
9. [Comprobación con pliman en R](#9-comprobación-con-pliman-en-r)
10. [Uso en clase: práctica sugerida](#10-uso-en-clase-práctica-sugerida)
11. [Referencia rápida de funciones](#11-referencia-rápida-de-funciones)
12. [Problemas frecuentes](#12-problemas-frecuentes)
13. [Referencias](#13-referencias)

---

## 1. Qué hace el proyecto

```
Fotos de campo ──► Paletas (sano / síntoma / fondo) ──► Modelo de segmentación
      │                                                     │
      └────────────────────────► Severidad real de cada hoja (%) ◄┘
                                          │
                     ┌────────────────────┴────────────────────┐
                     ▼                                         ▼
     Escala diagramática (6-10 hojas reales)     Datos para epidemiología
                     │                           (progreso temporal, AUDPC,
                     ▼                            comparación de tratamientos)
     Validación con evaluadores (sin / con escala)
```

**Severidad** es el porcentaje del área de la hoja con síntomas:

$$\text{Severidad (\%)} = \frac{\text{píxeles con síntoma}}{\text{píxeles de hoja (sanos + con síntoma)}} \times 100$$

El repositorio sirve para dos cosas:

* Medir la **severidad real** de muchas hojas con análisis de imágenes. Ese valor es la referencia para construir y validar la escala, y también se puede usar como variable respuesta en ensayos.
* Construir la **escala diagramática**, también llamada *standard area diagram set* o SAD. Es la ayuda visual que usan los evaluadores en campo cuando no se puede fotografiar cada hoja.

### Relación con pliman

| pliman (R) | mildeo (Python) |
|---|---|
| `image_import()` de paletas | `leer_paleta()` |
| `measure_disease(img_healthy, img_symptoms, img_background)` | `medir_severidad()` / `medir_lote()` con `ModeloPaletas` |
| `measure_disease(index_lb, index_dh)` | `ModeloIndices(indice_hoja, indice_sintoma)` |
| `measure_disease_byl()` | `medir_severidad(..., por_hoja=True)` |
| `image_index()` | `calcular_indice()` |
| `sad(object, n)` | `seleccionar_hojas_pliman()` + `dibujar_escala()` |
| `measure_disease_iter()` (paletas interactivas) | `agrupar_colores()`, `selector_paletas()`, `ColectorPaletas`, `diagnostico_paletas()`, `mapa_incertidumbre()` |

Igual que pliman, el método de paletas ajusta dos **modelos lineales generalizados binomiales**, es decir, regresiones logísticas sobre los valores R, G y B de los píxeles:

1. fondo frente a hoja;
2. tejido sano frente a síntoma, sólo dentro de la hoja.

Después se aplica un filtro de mediana, se rellenan los huecos de la hoja y se eliminan las lesiones más pequeñas que un área mínima. Además, `mildeo` añade varias herramientas que pliman no trae:

* niveles de escala recomendados y selección de hojas por nivel objetivo;
* tres estilos de dibujo de la escala;
* el módulo de validación con evaluadores, que calcula la concordancia de Lin, la regresión, el ICC y el R² entre evaluadores.

> **Nota:** los resultados de `mildeo` y de pliman deben ser muy parecidos, pero no idénticos, porque cambian detalles como el filtro de mediana y el muestreo de píxeles. El cuaderno 05 sirve para documentar esa concordancia con sus propias fotos.

---

## 2. Primeros pasos: GitHub y Google Colab

### 2.1 Publicar el repositorio en GitHub (una sola vez)

1. Cree una cuenta en <https://github.com> si no la tiene.
2. Cree un repositorio nuevo, **vacío**, llamado `escala-mildeo-pepino`. Haga clic en *New repository* y no marque *Add a README*.
3. En su computador, descomprima el proyecto y ejecute:

   ```bash
   cd escala-mildeo-pepino
   git init
   git add .
   git commit -m "Versión inicial"
   git branch -M main
   git remote add origin https://github.com/ajaramillola1985/escala-mildeo-pepino.git
   git push -u origin main
   ```

   Si no usa la terminal, también puede arrastrar los archivos en GitHub con *Add file → Upload files*.
4. Los enlaces y los cuadernos ya apuntan a `ajaramillola1985/escala-mildeo-pepino`. **Si otra persona hace un *fork***, debe cambiar ese usuario por el suyo en:
   * `README.md`;
   * `scripts/construir_cuadernos.py` (variable `USUARIO`), y luego ejecutar `python scripts/construir_cuadernos.py`;
   * o directamente en la celda de configuración de cada cuaderno (variable `REPO_URL`).

   Si el repositorio es **privado**, Colab no podrá clonarlo sin credenciales. Para uso docente se recomienda hacerlo público.

### 2.2 Abrir un cuaderno en Colab

* Use la insignia **"Open in Colab"** del README, o
* entre a <https://colab.research.google.com>, vaya a *Archivo → Abrir cuaderno → GitHub*, escriba su usuario y elija el cuaderno.

Ejecute siempre primero la celda **⚙️ Configuración**. Esa celda:

1. clona el repositorio en `/content/escala-mildeo-pepino`;
2. instala las dependencias;
3. importa el paquete `mildeo`.

### 2.3 Cuaderno único y cuadernos por etapas

**Cuaderno único (recomendado): `mildeo_pepino_completo.ipynb`.** Hace todo el trabajo en un solo archivo, con estas etapas:

0. Parámetros del proyecto, en un solo formulario.
1. Paletas de color (§ 5).
2. Severidad y control de calidad (§ 6).
3. Escala diagramática (§ 7).
4. Validación con evaluadores (§ 8).
5. Comprobación opcional con pliman (§ 9).
6. Resumen y descarga.

Cómo se usa:

* Con `MODO_EJEMPLO` activado, todo corre con las hojas sintéticas de ejemplo. Desactívelo e indique `CARPETA_PROYECTO`, una carpeta en Drive que contenga la subcarpeta `fotos/`. Los resultados se guardan en `CARPETA_PROYECTO/resultados/`.
* Cada etapa tiene una casilla para activarla o saltarla: `CONSTRUIR_PALETAS`, `CONSTRUIR_ESCALA`, `PREPARAR_SESIONES`, `ANALIZAR_VALIDACION` y `COMPROBAR_CON_PLIMAN`. Si ya tiene paletas guardadas, desactive `CONSTRUIR_PALETAS` y se cargarán de `resultados/paletas/`.
* La validación se hace en dos visitas al cuaderno:
  1. En la primera ejecución se preparan las sesiones y se generan las plantillas `registro_<sesion>.csv`.
  2. Después de las sesiones con los evaluadores, llene esas plantillas y vuelva a ejecutar el cuaderno. Las sesiones ya preparadas **no se sobrescriben**.
* *Entorno de ejecución → Ejecutar todas* funciona de principio a fin.

**Cuadernos por etapas.** Las mismas etapas también están en cuadernos separados:


| Cuaderno | Para qué | Tiempo aprox. |
|---|---|---|
| `00_inicio_rapido` | Ver el flujo completo con datos de ejemplo | 5 min |
| `01_construir_paletas` | Construir, diagnosticar y refinar las paletas de color (§ 5) | 30-90 min |
| `02_medir_severidad` | Segmentación y severidad de todas las fotos, control de calidad (§ 6) | 10-30 min |
| `03_escala_diagramatica` | Elegir niveles y hojas, dibujar la escala (§ 7) | 10 min |
| `04_validacion_escala` | Preparar sesiones y analizar evaluadores (§ 8) | 15 min + sesiones |
| `05_comparacion_pliman_R` | Comprobar con pliman (entorno R) (§ 9) | 15 min |

Los datos de ejemplo en `datos/ejemplo/` son **sintéticos**: hojas dibujadas por computador con severidad conocida y evaluadores simulados. Sirven para aprender el flujo y comprobar el código. **No deben usarse como resultados.**

### 2.4 Sin Colab (en su computador)

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
jupyter lab notebooks/
# o por línea de comandos:
python scripts/analizar_lote.py --fotos mis_fotos --paletas mis_paletas --salida resultados
```

---

## 3. Organización de datos y carpeta de salidas

La guía [`GUIA_SUBIR_IMAGENES.md`](GUIA_SUBIR_IMAGENES.md) explica paso a paso cómo subir sus fotos. Cubre tres casos: subirlas a Google Drive desde el navegador, la app de escritorio o el celular; subir un `.zip` directamente a Colab; y usar una carpeta compartida por el docente.

La etapa 0 del cuaderno único crea esta estructura:

```
MyDrive/mildeo_pepino/
├── fotos/                       # sus fotos originales (nunca se modifican)
├── metadatos.csv                # una fila por foto, para completar
└── resultados/
    ├── 00_revision_fotos/       # inventario, hoja de contacto, cambios de nombre
    ├── 01_paletas/
    ├── 02_severidad/  (procesadas/)
    ├── 03_escala/
    ├── 04_validacion/
    ├── 05_pliman/
    ├── 06_resumen/              # resumen.txt y resultados_mildeo.zip
    └── LEAME.txt
```

Antes del análisis, la etapa 0 revisa las fotos:

* detecta archivos dañados, duplicados, fotos de baja resolución y nombres con espacios o tildes;
* convierte las fotos HEIC del iPhone a JPG;
* muestra una hoja de contacto con todas las fotos.

Fuera del cuaderno se puede hacer lo mismo con `md.crear_estructura(carpeta)` y `md.revisar_fotos(carpeta_fotos)`.

**Nombre de archivo:** use un nombre sin espacios ni tildes que identifique la foto, con la forma `fecha_lote_planta_hoja`, por ejemplo `2026-03-10_L1_P05_H3.jpg`.

**Metadatos** (`metadatos.csv`): `imagen, fecha, finca, lote, tratamiento, planta, estrato (bajo/medio/alto), edad_hoja, cultivar, enfermedad (velloso/polvoso), observaciones`. Para cruzarlos con la severidad:

```python
datos = tabla_ok.merge(pd.read_csv(R["metadatos"]), on="imagen")
```

---

## 4. Muestreo y protocolo fotográfico

### 4.1 Cuántas hojas y cuáles

* **Para construir la escala:** fotografíe al menos **100-150 hojas** con síntomas que cubran **todo el rango** de severidad observado, desde lesiones iniciales hasta las hojas más afectadas que no se han caído. González-Acevedo et al. (2026) usaron 150. Para lograr ese rango:
  * muestree varios lotes y fechas;
  * incluya los distintos estratos de la planta;
  * use variedades o tratamientos distintos.
* **Para la validación:** necesita otras **~50 hojas**, o un subconjunto de las anteriores, distribuidas a lo largo del rango. Que **no sean** las mismas hojas que forman la escala.
* **Separe las enfermedades:** no mezcle hojas con mildeo velloso y con oídio en la misma escala. Si una hoja tiene ambas, anótelo y exclúyala.
* **Considere la cara de la hoja:** el mildeo velloso se ve como clorosis y necrosis en el **haz**, y como esporulación en el **envés**. Fotografíe el **haz**, salvo que el objetivo sea la esporulación.

### 4.2 Cómo fotografiar

| Aspecto | Recomendación | Por qué |
|---|---|---|
| Fondo | Tela o cartulina **mate** de color **azul** o **negro**. No use fondo blanco para el oídio. | Contrasta con el verde, el amarillo y el café. Con fondo blanco, las colonias blancas del oídio se confunden con él. |
| Luz | Difusa: sombra, día nublado o bajo una sombrilla. Sin flash. | El sol directo y el flash producen reflejos que se clasifican como síntoma y sombras que parecen necrosis. |
| Cámara | Paralela a la hoja (vista cenital), a unos 30 cm, con la hoja llenando la mayor parte del cuadro. | Evita la distorsión del área. |
| Hoja | Desprendida y extendida. Si se dobla, use un vidrio antirreflejo o cinta en el pecíolo. Debe estar seca. | Los pliegues y el agua cambian el color y el área. |
| Escala física | Una regla o un cuadrado de 1 cm × 1 cm junto a la hoja (opcional). | Permite expresar las áreas en cm² (`px_por_cm`). |
| Rótulo | Una etiqueta con el código visible en la primera foto, o el nombre del archivo apuntado en la libreta. | Trazabilidad. |
| Formato | JPG en máxima calidad o RAW+JPG, con la misma cámara y el mismo modo durante todo el muestreo. Desactive filtros y "embellecimiento". | La consistencia del color hace que las paletas sirvan para todas las fotos. |
| Varias hojas | Si pone varias hojas en una foto, que no se toquen. Luego use `por_hoja=True`. | Así se segmenta cada hoja por separado. |

**Fotos *in situ*** (hoja en la planta): son posibles, pero el fondo complejo de suelo, otras hojas y cielo hace fallar la segmentación por color. Si fotografía en la planta, ponga detrás de la hoja una tabla con el fondo azul o negro.

---

## 5. Construcción de paletas de color

> Cuaderno: **`01_construir_paletas.ipynb`**. Funciones: módulo `mildeo.construccion_paletas`.

### 5.1 Qué es una paleta y por qué importa

Una **paleta** es una muestra de píxeles que representa una clase. Para medir la severidad hacen falta tres:

| Clase | Qué incluye | Qué **no** incluye |
|---|---|---|
| **sano** | Tejido verde sin síntomas: verde claro y oscuro, nervaduras, zonas algo sombreadas o con brillo suave | Reflejos blancos fuertes, bordes de lesiones, clorosis |
| **síntoma** | Todo lo que se contará como enfermedad, según la definición del § 5.2 | Daño mecánico, insectos, tierra, otra enfermedad |
| **fondo** | El material sobre el que está la hoja (tela, cartulina) y sus pliegues | El pecíolo, la regla, la etiqueta (tápelos o recórtelos de la foto) |

Con los píxeles de las paletas se ajustan **dos regresiones logísticas** sobre R, G y B, igual que en pliman:

* el **modelo 1** aprende a separar el fondo de la hoja;
* el **modelo 2** aprende a separar el tejido sano del síntoma.

Después, cada píxel de cada foto se asigna a la clase más probable. Por eso **el modelo sólo sabe lo que las paletas le enseñan**. Si un color que aparece en las fotos falta en las paletas, por ejemplo la necrosis café oscura o la luz de una tarde nublada, el modelo lo clasificará por aproximación, y a veces mal.

### 5.2 Antes de muestrear: escriba las definiciones

| | Mildeo velloso (*P. cubensis*) | Oídio (*P. xanthii*) |
|---|---|---|
| **Síntoma** | Decida y escriba si incluye **la clorosis y la necrosis**, o **sólo la necrosis**. La escala de González-Acevedo et al. (2026) usó la necrosis. | Las colonias blancas pulverulentas. La clorosis que pueda haber debajo de ellas normalmente no se cuenta. |
| **Trampas de color** | El amarillo del envejecimiento natural y de la deficiencia nutricional se parece a la clorosis del mildeo. Las sombras se parecen a la necrosis. | Los reflejos de luz y los tricomas brillantes se parecen a las colonias jóvenes. **Nunca use fondo blanco.** |
| **Cara de la hoja** | Haz | Haz |
| **Fondo sugerido** | Azul o negro mate | Azul o negro mate |

Escriba la definición en la celda `DEFINICION_SINTOMA` del cuaderno. Queda guardada en `registro_paletas.json` y debe aparecer igual en la sección de métodos.

### 5.3 Elija las fotos de referencia

* Tome las muestras de **6-10 fotos**. Deben ser fotos claras y oscuras, con poco y con mucho síntoma, de distintas fechas, lotes, cámaras y personas que fotografiaron. `elegir_fotos_referencia(fotos, n=6)` propone fotos repartidas a lo largo de los gradientes de brillo y de síntoma; cambie las que quiera.
* Deje **fuera** otras fotos para probar las paletas (§ 5.8). Si se prueba con las mismas fotos de donde salieron las muestras, el resultado es optimista.
* Si el muestreo duró varias semanas o cambió de cámara, incluya al menos una foto de cada fecha y de cada cámara.

### 5.4 Tome las muestras: tres métodos que se pueden combinar

| Método | Cómo funciona | Ventajas | Limitaciones |
|---|---|---|---|
| **A. Agrupamiento de colores** (recomendado en Colab) | `agrupar_colores(foto, k=8)` separa la hoja del fondo y forma *k* grupos de color con k-medias en el espacio CIE-Lab. Usted asigna cada grupo a una clase. | Rápido, no exige recortar a mano y toma todos los píxeles de cada color. | Si un grupo mezcla clases hay que aumentar *k*. Requiere revisar cada figura. |
| **B. Recortes con un editor** (el método clásico de pliman) | Recorta rectángulos de cada clase en GIMP, Paint, Fotos o ImageJ y los lee con `leer_recortes()`. | Control total, y funciona igual en R. | Lento, y tiende a tomar pocos píxeles de los colores raros. |
| **C. Rectángulos en el cuaderno** | Cuadrícula de coordenadas (`mostrar_con_cuadricula`) o selector con deslizadores (`selector_paletas`). | Ideal para **agregar** colores que faltan, como las zonas dudosas del mapa de incertidumbre. | Poco práctico para construir la paleta completa. |

#### Método A paso a paso

1. Ejecute la celda 3A. Para cada foto de referencia verá tres paneles: la foto, el mapa de grupos numerados y un muestrario con el color medio, el GLI, el brillo y la **clase sugerida** de cada grupo.
2. Revise la sugerencia:
   * los grupos amarillos y café deben ir a **síntoma** en el mildeo velloso;
   * los blancos grisáceos, a **síntoma** en el oídio;
   * los verdes, a **sano**;
   * la tela, a **fondo**.
3. Mande a **"descartar"** los grupos de transición: los colores mezclados del borde entre la hoja y la tela, o los halos difusos que no son claramente ni sanos ni síntoma.
4. Si un grupo mezcla verde con amarillo o con café, suba `K` a 10-12 y repita.
5. Copie la línea de asignación impresa, corríjala en `CORRECCIONES` y ejecute la celda siguiente.

Se descartan automáticamente 2 píxeles del borde de cada región (`EROSION`), para no tomar colores de transición.

![Agrupamiento de colores](img/paletas_kmeans.jpg)

*Agrupamiento de colores de una hoja sintética. Los grupos 0-2 (amarillo y café) se asignan a síntoma, los grupos verdes a sano, los grupos 7 y 8 (mezcla del borde con la tela) a "descartar" y el grupo 9 a fondo.*

#### Método B paso a paso (GIMP; es similar en otros editores)

1. Abra la foto de referencia y amplíe al 200-400 %.
2. Con la *Selección rectangular*, marque un área **dentro** de una zona de una sola clase, sin tocar bordes.
3. Haga *Editar → Copiar* y luego *Archivo → Crear → Desde el portapapeles*.
4. Exporte como PNG con el prefijo de la clase: `sano_01.png`, `sintoma_cafe_01.png`, `sintoma_amarillo_02.png`, `fondo_01.png`.
5. Repita en varias fotos. Incluya **varios recortes pequeños de cada tono** en vez de uno grande.
6. Suba los archivos a una carpeta e indique su ruta en `CARPETA_RECORTES`.

En Paint funciona igual con *Seleccionar → Recortar → Guardar como*. En ImageJ: *Rectangle → Image → Crop → Save As PNG*.

### 5.5 Cuántos píxeles, y cómo balancear

* Cada modelo se ajusta con unos 3000 píxeles por clase, igual que `nsample = 3000` en pliman. Es más importante **cubrir todos los tonos** que acumular muchos píxeles.
* `ColectorPaletas` registra de qué foto, de qué persona y con qué método salió cada muestra. Al unir las muestras con `paletas(n_por_origen=3000)`, toma **como máximo 3000 píxeles de cada foto**. Así una foto con mucha tela o con una lesión enorme no domina la paleta.
* Revise `coleccion.resumen()`: cada clase debe tener muestras de **varias** fotos.

### 5.6 Limpie y revise el muestrario

* `filtrar_paleta()` retira píxeles por brillo o por saturación (escala 0-1). Los usos típicos son:
  * `sano`: `brillo_max = 0.9-0.95`, para quitar reflejos;
  * `sintoma` del mildeo velloso: `brillo_min = 0.05-0.08`, para quitar sombras negras;
  * `fondo`: `brillo_min = 0.05`, para quitar pliegues muy oscuros.

  Para el **oídio no** filtre el brillo alto de la paleta de síntoma, porque ese brillo es el propio síntoma.
* `mostrar_paletas(paletas)` dibuja un muestrario ordenado por tono (figura siguiente). **Mírelo:** no debe haber verde en "síntoma", amarillo o café en "sano", ni azul o negro en la hoja.

![Muestrario de paletas](img/paletas_muestrario.jpg)

### 5.7 Diagnostique

`diagnostico_paletas(paletas)` devuelve una tabla y una figura.

**La tabla** muestra la exactitud de los dos modelos con **validación cruzada** en 5 grupos: el modelo se ajusta con una parte de los píxeles y se evalúa con el resto. Meta: **≥ 0.97**, tanto en el total como en cada clase (`acierto_sano`, `acierto_sintoma`, etc.). Si una clase tiene un acierto bajo, hay colores de esa clase que se confunden con otra.

**La figura** tiene tres paneles:

* **Plano rojo-verde:** las nubes de cada clase deben estar separadas.
* **Plano tono-saturación:** el sano está alrededor de 90-120°; el síntoma del mildeo velloso, alrededor de 30-60° (amarillo y café); el fondo azul, alrededor de 220°. En el oídio, el síntoma tiene **saturación baja**.
* **Histograma del GLI:** el sano tiene un GLI alto y el síntoma un GLI más bajo. Una zona de solapamiento amplia indica que habrá errores.

![Diagnóstico de paletas](img/paletas_diagnostico.jpg)

Si el diagnóstico es malo:

1. revise las asignaciones de grupos o los recortes;
2. retire los píxeles ambiguos;
3. pruebe `VARIABLES = "RGB+HSV"`, que agrega el tono, la saturación y el brillo al modelo;
4. y si nada de eso basta, mejore la iluminación de las fotos.

### 5.8 Pruebe en fotos nuevas y refine

El diagnóstico mide si las paletas se separan **entre sí**. Falta comprobar que funcionan en **fotos que no se usaron** para construirlas. Para eso, en el paso 6 del cuaderno:

1. Ejecute `mapa_incertidumbre(modelo, foto)`. Muestra la probabilidad de síntoma y marca los píxeles **dudosos**, es decir, los que tienen una probabilidad entre 0.2 y 0.8:
   * en **amarillo**, los que dudan entre sano y síntoma;
   * en **cian**, los que dudan entre hoja y fondo.
   ![Mapa de incertidumbre](img/paletas_incertidumbre.jpg)
2. Que el borde de las lesiones aparezca con un poco de amarillo es normal. Lo que indica que faltan muestras son las **zonas** dudosas: reflejos, sombras del borde, halos cloróticos o nervaduras claras.
3. Tome muestras de esas zonas con el método C y asígnelas a la clase correcta según su definición. Luego repita los pasos 4 a 6.
4. **Puede dejar de refinar** cuando se cumplan tres condiciones:
   * en las fotos de prueba, los píxeles dudosos son pocos (como orientación, menos de 2-3 % de la hoja) y están sólo en los bordes de las lesiones;
   * la segmentación se ve correcta a simple vista;
   * agregar más muestras ya no cambia la severidad de las fotos de prueba en más de unas décimas de punto.
5. **Para publicar:** delinee a mano las lesiones de 10-20 hojas (en ImageJ o GIMP) y compárelas con la medición automática usando `md.lin_ccc(manual, automatico)`. Así queda documentada la exactitud del método.

### 5.9 Paletas de varias personas

Olivoto et al. (2022) mostraron que una paleta **compuesta**, armada con las de varias personas, funcionó mejor que las individuales. Para hacer una:

```python
col = md.ColectorPaletas(definicion_sintoma="...")
for persona in ["ana", "luis", "marta"]:
    for clase in ("sano", "sintoma", "fondo"):
        col.agregar(clase, md.leer_paleta(f"paletas_{persona}/{clase}.png"), origen=persona, persona=persona)
pal = col.paletas(n_por_origen=4000)   # cada persona pesa lo mismo
```

Para la docencia es un buen ejercicio que cada estudiante mida el mismo lote con **sus** paletas, y luego comparar las severidades entre estudiantes con `md.lin_ccc()`. Así se ve que la subjetividad no desaparece con el análisis de imágenes: se traslada a la construcción de las paletas.

### 5.10 Cuándo rehacer o ampliar las paletas

Rehaga o amplíe las paletas cuando cambie cualquiera de estas cosas:

* la cámara o el celular;
* el fondo;
* las condiciones de luz (de nublado a sol filtrado, o de campo a laboratorio);
* el cultivar, si su verde es distinto;
* el estado de la epidemia: por ejemplo, al inicio predominan las lesiones cloróticas y al final la necrosis.

También conviene **revisar los mapas de incertidumbre** de algunas fotos de cada nueva fecha de muestreo.

### 5.11 Qué guardar y qué reportar

El cuaderno guarda en `CARPETA_PALETAS`:

* `sano.png`, `sintoma.png` y `fondo.png`, que se leen también en R con `pliman::image_import()`;
* `registro_paletas.json`, con la fecha, la enfermedad, la definición de síntoma, los filtros, el diagnóstico y el número de píxeles por foto, por persona y por método;
* `modelo_segmentacion.npz`, el modelo que usa el cuaderno 02.

En la sección de métodos reporte:

* la definición de síntoma;
* el número de fotos de referencia y de píxeles por clase;
* el método de muestreo;
* la exactitud con validación cruzada;
* la concordancia con la delineación manual, si la hizo;
* la cita de pliman y de este repositorio.

### 5.12 Lista de chequeo

- [ ] Escribí la definición de síntoma (¿clorosis + necrosis o sólo necrosis?).
- [ ] Las fotos de referencia cubren la variación de luz, de severidad, de fechas y de cámaras.
- [ ] Separé fotos de prueba que no se usan para las paletas.
- [ ] Cada clase tiene muestras de varias fotos (`coleccion.resumen()`).
- [ ] El muestrario no tiene colores ajenos a cada clase.
- [ ] La validación cruzada da ≥ 0.97 en ambos modelos y en cada clase.
- [ ] En las fotos de prueba, los píxeles dudosos están sólo en los bordes de las lesiones.
- [ ] Guardé las paletas, el registro y el modelo en Drive.

### 5.13 Errores comunes

| Lo que se observa | Causa probable | Qué hacer |
|---|---|---|
| Lesiones pequeñas no detectadas | En la paleta de síntoma faltan los tonos de las lesiones iniciales (clorosis tenue) | Agregue muestras de lesiones iniciales; suba `K`; revise `area_min_lesion` |
| Borde de la hoja marcado como síntoma | Sombra o mezcla con el fondo en el borde | Mande los grupos de borde a "descartar"; agregue borde sano a "sano"; mejore la luz |
| Nervaduras claras marcadas como síntoma (mildeo velloso) | No hay nervaduras en la paleta de sano | Agregue muestras de nervaduras a "sano" |
| Reflejos contados como oídio | Hay reflejos en la paleta de síntoma o faltan en la de sano | Agregue los reflejos a "sano"; use luz difusa; considere `RGB+HSV` |
| La severidad cambia mucho al cambiar de persona | Paletas individuales, cada una con un sesgo | Use una paleta compuesta (§ 5.9) |
| Funciona en unas fechas y falla en otras | La luz o el estado de la epidemia cambiaron | Agregue fotos de referencia de esas fechas (§ 5.10) |

---

## 6. Medición de severidad

### 6.1 Parámetros principales

| Parámetro | Valor por defecto | Qué hace | Cuándo cambiarlo |
|---|---|---|---|
| `max_lado` | 1600 | Reduce la foto hasta que su lado mayor mida este valor. La severidad no cambia y el análisis se acelera. | Súbalo a 2500-3000 si las lesiones iniciales son diminutas. |
| `filtro` | 5 | Tamaño del filtro de mediana en píxeles; elimina píxeles sueltos. | Auméntelo si hay mucho "ruido" en el resultado; redúzcalo si se pierden lesiones pequeñas. |
| `area_min_lesion` | 20 | Las lesiones con menos píxeles se descartan. | Ajústelo según la resolución de la foto. |
| `frac_min_hoja` | 0.05 | Descarta objetos de "hoja" pequeños, como polvo o restos. | Rara vez. |
| `rellenar_hoja` | True | Rellena los huecos dentro de la hoja. | Póngalo en False si los agujeros (tejido caído) no deben contarse como hoja. |
| `por_hoja` | False | Da un resultado por cada hoja de la foto. | Cuando hay varias hojas por foto. |
| `px_por_cm` | None | Reporta las áreas en cm². | Si incluyó una regla. Mida los píxeles por cm en la imagen **ya reducida**. |

### 6.2 Salida

`medir_lote()` devuelve una tabla con estas columnas:

* `imagen`, `severidad` (%);
* `area_hoja_px`, `area_sana_px`, `area_sintoma_px`;
* `n_lesiones` y `area_media_lesion_px`;
* `ruta`.

Con `guardar_procesadas` se guarda además una imagen por hoja con los síntomas en **magenta**.

### 6.3 Control de calidad: obligatorio

**Revise todas las imágenes procesadas** antes de usar los números. Los errores típicos son:

* sombras en el borde de la hoja marcadas como síntoma;
* reflejos marcados como oídio;
* parte del fondo dentro de la hoja.

Hay dos formas de corregirlos:

* **Si son pocas fotos,** exclúyalas y anote el motivo.
* **Si son muchas,** mejore las paletas (§ 5.6-5.8) y repita el análisis.

Para validar formalmente la medición, puede delinear a mano las lesiones de 10-20 hojas con ImageJ o GIMP y calcular `md.lin_ccc(manual, automatico)`. Lo esperable es un ρc > 0.95.

### 6.4 Método por índices (sin paletas)

`ModeloIndices(indice_hoja="B", indice_sintoma="GLI")`:

1. separa la hoja del fondo con el índice B y el umbral de Otsu;
2. separa el síntoma del tejido sano con el índice GLI.

Para el oídio use `indice_sintoma="S"`: la saturación, porque las colonias blancas tienen saturación baja.

Tiene una **limitación importante**: Otsu siempre divide en dos grupos. En hojas casi sanas, por lo tanto, puede "inventar" síntomas. Úselo sólo para explorar o enseñar, o fije el umbral con `umbral_sintoma=<valor>` después de calibrarlo.

`md.INDICES_DISPONIBLES` lista todos los índices. También se aceptan expresiones propias, por ejemplo `"(G-R)/(G+R)"`.

---

## 7. Construcción de la escala diagramática

### 7.1 Criterios

Siguen a Del Ponte et al. (2017) y Franceschi et al. (2020):

* **Rango:** del mínimo al **máximo observado en campo**, no a 100 %.
* **Número de diagramas:** 6-10.
* **Incrementos:** aproximadamente lineales, de 15 puntos porcentuales o menos, con diagramas **extra por debajo de 10 %**. En ese rango los evaluadores sobreestiman más y una diferencia de pocos puntos importa en epidemiología.
* **Imágenes:** fotos reales a color (estilo `"original"`), que representen la forma, el tamaño y la distribución típicas de las lesiones.
* **Etiqueta:** la severidad **medida** de cada hoja, no un valor redondeado que no corresponde a la imagen.

### 7.2 Pasos (cuaderno 03)

1. `niveles_sugeridos(min, max, "mixto")` propone los niveles. Puede escribir niveles propios, por ejemplo los de la escala mexicana, para hacer la comparación.
2. `seleccionar_por_niveles(tabla, niveles)` elige la hoja medida más cercana a cada nivel. La columna `aceptable` indica si la diferencia está dentro de la tolerancia, que es el mayor de 1 punto o 25 % del nivel. Si un nivel no tiene hoja aceptable:
   * fotografíe más hojas en ese rango, o
   * use como nivel el valor real de la hoja elegida.
3. **Revise visualmente las hojas elegidas.** Reemplace las atípicas, como las que tienen daño mecánico, otra enfermedad o lesiones de forma rara.
4. `dibujar_escala(seleccion, modelo, estilo=...)` dibuja la escala en uno de tres estilos:
   * `"original"`: foto real sobre fondo blanco. Es el estilo recomendado.
   * `"color"`: los síntomas resaltados en magenta. Sirve para docencia.
   * `"esquema"`: silueta y lesiones en tonos planos, para imprimir en blanco y negro.

   Se guardan un PNG a 300 dpi y un PDF.
5. La alternativa estilo pliman es `seleccionar_hojas_pliman(tabla, n=8)`. Elige hojas equiespaciadas en el orden de severidad, incluidas siempre la mínima y la máxima.

### 7.3 Impresión

* Imprima la escala a color en tamaño carta.
* Plastifíquela para usarla en campo.
* Incluya en el pie: enfermedad, patógeno, cultivo, la definición de síntoma usada, la fuente y la fecha.

---

### 7.4 Escala de tres clases de tejido (clorosis y necrosis) y escalas de 9 y 5 clases

En el mildeo velloso, la lesión pasa de amarilla (clorosis) a café (necrosis). Con `ModeloTresClases` cada píxel de la hoja se clasifica como sano, clorótico o necrótico. Así se obtienen tres severidades (total, clorótica y necrótica) y la proporción necrótica de la lesión.

```python
m = md.ModeloTresClases(sano, clorosis, necrosis, fondo)    # paletas de cada clase
r = md.medir_severidad("foto.jpg", m); r.mostrar()           # clorosis en amarillo, necrosis en morado
r.severidad, r.severidad_clorosis, r.severidad_necrosis
ag.sugerir_asignacion(tres_clases=True)                      # k-medias: el síntoma se divide en clorosis y necrosis
```

Escalas con un número fijo de clases:

* `md.niveles_n(min, max, 9)` da 9 niveles: unos 4 por debajo de 10 % y el resto lineales hasta el máximo.
* `md.subescala(seleccion9)` arma la escala de 5 clases **con las mismas fotos** (diagramas 1, 3, 5, 7 y 9).
* `dibujar_escala(..., numerar=True)` rotula cada diagrama como "Clase k" y, debajo, escribe la clorosis y la necrosis.

En R se hace lo mismo con `R/escala_tres_clases_pliman.R`. Como `measure_disease()` distingue dos clases, se hacen dos corridas:

1. sano frente a clorosis + necrosis, que da la severidad total;
2. sano + clorosis frente a necrosis, que da la severidad necrótica.

La severidad clorótica es la diferencia. El cuaderno guarda las paletas combinadas (`sintoma.png` y `sano_y_clorosis.png`) que necesitan esas corridas.

Todo el estudio está en `notebooks/estudio_tres_clases_9vs5.ipynb`. La § 8.5 explica la validación de 9 frente a 5 clases.

---

## 8. Validación de la escala

### 8.1 Diseño (cuaderno 04)

* **Evaluadores:** 15-20, idealmente **sin experiencia** previa en estimar severidad. Es el caso más exigente. Antes de empezar, explíqueles qué es síntoma y cómo estimar el porcentaje.
* **Imágenes:** ~50 hojas con severidad real conocida que cubran el rango y que no formen parte de la escala.
* **Sesiones:**
  1. **Sin escala.**
  2. **Con escala**, una o dos semanas después.
  3. **Con escala** otra vez, para medir la repetibilidad. Es opcional pero recomendable.

  En cada sesión las imágenes van en un orden aleatorio distinto y se muestran durante un tiempo fijo (20-30 s).
* **Preparación:** `preparar_sesion()` copia las imágenes con nombres neutros (`img_01`…), en orden aleatorio, y genera dos archivos:
  * la **clave**, que no se entrega a los evaluadores;
  * la **plantilla de registro**.

  La estimación se registra en **porcentaje** (0-100), no en clases.

### 8.2 Estadísticos

Para cada evaluador y sesión, comparando la severidad estimada (*y*) con la real (*x*):

| Estadístico | Fórmula / significado | Ideal |
|---|---|---|
| **ρc** (concordancia de Lin) | $\rho_c = \dfrac{2 s_{xy}}{s_x^2 + s_y^2 + (\bar{y}-\bar{x})^2} = r \cdot C_b$ — exactitud global | 1 |
| **r** (Pearson) | Precisión: qué tan cerca de una recta están los puntos | 1 |
| **Cb** | $C_b = 2/(v + 1/v + u^2)$ — qué tan cerca de la recta 1:1 está esa recta (exactitud) | 1 |
| **v** | $s_y / s_x$ — sesgo de escala. Si v > 1, el evaluador exagera las diferencias entre hojas. | 1 |
| **u** | $(\bar{y}-\bar{x})/\sqrt{s_x s_y}$ — sesgo de ubicación. Si u > 0, el evaluador sobreestima. | 0 |
| **a, b** | Recta $y = a + b x$, con prueba t de $H_0: a=0$ y de $H_0: b=1$ | a = 0, b = 1 |
| **EAM** | Error absoluto medio, en puntos porcentuales | 0 |
| **ICC(2,1)** | Correlación intraclase: confiabilidad entre evaluadores (acuerdo absoluto) | 1 |
| **R² entre parejas** | Reproducibilidad clásica, usada en escalas brasileñas | 1 |

**Ejemplo numérico** (para clase). Real *x* = 5, 10, 20, 40; estimada *y* = 8, 15, 25, 50.

* Medias: $\bar{x} = 18.75$ y $\bar{y} = 24.5$.
* Varianzas (con *n*):
  * $s_x^2 = [(−13.75)^2 + (−8.75)^2 + 1.25^2 + 21.25^2]/4 = (189.06 + 76.56 + 1.56 + 451.56)/4 = 179.69$
  * $s_y^2 = [(−16.5)^2 + (−9.5)^2 + 0.5^2 + 25.5^2]/4 = (272.25 + 90.25 + 0.25 + 650.25)/4 = 253.25$
* Covarianza: $s_{xy} = [(−13.75)(−16.5) + (−8.75)(−9.5) + (1.25)(0.5) + (21.25)(25.5)]/4 = (226.88 + 83.13 + 0.63 + 541.88)/4 = 213.13$
* Concordancia de Lin: $\rho_c = 2(213.13) / (179.69 + 253.25 + 5.75^2) = 426.25 / 466.0 = 0.915$
* Pearson: $r = 213.13 / \sqrt{179.69 \cdot 253.25} = 213.13 / 213.32 = 0.999$
* Factor de sesgo: $C_b = 0.915 / 0.999 = 0.916$

El evaluador es muy **preciso**, porque sus estimaciones caen casi en una recta (r ≈ 1). Sin embargo, **sobreestima** (u > 0), y por eso pierde **exactitud** (Cb < 1). Puede comprobarlo con `md.lin_ccc([5,10,20,40], [8,15,25,50])`.

### 8.3 Interpretación

* Compare cada estadístico **sin** y **con** escala con `comparar_sesiones()`, que aplica una prueba t pareada y la de Wilcoxon. La escala es útil si ρc, r y Cb **aumentan** significativamente y si el error, |u| y la distancia de v y b a 1 **disminuyen**.
* Como referencia, la escala mexicana de mildeo velloso llevó ρc de 0.15 a 0.90-0.93 (González-Acevedo et al., 2026). La escala de oídio en sandía llevó Cb de 0.83 a 0.98 (Nascimento et al., 2020).
* Mire también el **gráfico de errores**. Lo deseable es que los errores con escala sean pequeños y no aumenten en las severidades bajas.
* Si la escala no mejora la exactitud en algún rango, agregue o cambie diagramas en ese rango y repita la validación.

### 8.4 Cómo reportar

Incluya:

* la tabla de media (DE) de cada estadístico por sesión;
* los valores *p* de las comparaciones;
* el ICC por sesión;
* el gráfico de concordancia;
* la figura de la escala;
* la descripción de la definición de síntoma, del protocolo fotográfico y del método de medición, con la cita de pliman y de este repositorio.

### 8.5 ¿Es igual una escala de 9 clases que una de 5? (diseño cruzado y equivalencia)

**Diseño.** Hay una sesión sin escala y luego dos periodos cruzados:

| Grupo | Periodo 1 | Periodo 2 |
|---|---|---|
| A | escala de 9 clases | escala de 5 clases |
| B | escala de 5 clases | escala de 9 clases |

En cada periodo, el evaluador anota la **clase** y la **severidad en %**. El cuaderno prepara las sesiones con `md.preparar_estudio_cruzado()`, que asigna los grupos al azar, y lee los registros llenados con `md.leer_estudio_cruzado()`.

**Equivalencia, no "ausencia de diferencia".** Que una prueba t no encuentre diferencias no demuestra que las escalas sean iguales. Lo correcto es fijar **antes de recoger datos** un margen sin importancia práctica (por ejemplo ±0.05 en ρc, o ±1 punto porcentual en el error absoluto medio) y aplicar la prueba de equivalencia TOST. Las escalas son equivalentes si el intervalo de confianza al 90 % de la diferencia cae completo dentro del margen.

```python
tab = md.evaluar_evaluadores(estimaciones, reales)
md.comparar_escalas(tab, "9_clases", "5_clases", margenes={"rho_c": 0.05, "EAM": 1.0})
md.evaluar_clases(estimaciones, reales, {"9": niveles9, "5": niveles5})   # acierto, kappa, ρc de la clase
md.potencia_equivalencia(n_evaluadores=30, sd_diferencia=0.06, margen=0.05)
```

Además se ajusta un modelo mixto del error absoluto, con escala, periodo y secuencia como efectos fijos y efectos aleatorios de evaluador y de hoja (`modelo_mixto_error`; en R, `lme4::lmer`). El kappa depende del número de clases, así que se informa dentro de cada escala y no se usa para comparar una escala con la otra. El análisis completo también está en R, en `R/analisis_validacion.R`: con los mismos datos, Python y R dan los mismos resultados.

---

## 9. Comprobación con pliman en R

1. Abra `05_comparacion_pliman_R.ipynb` en Colab y cambie el entorno a **R** en *Entorno de ejecución → Cambiar tipo de entorno de ejecución*.
2. El cuaderno instala pliman y ejecuta `R/severidad_pliman.R`. Ese script mide las mismas fotos con las **mismas paletas** usando `measure_disease()`, y genera la escala con `sad()`.
3. Compare la severidad de pliman con la de Python mediante la concordancia de Lin. Un ρc > 0.98 indica que los dos métodos son intercambiables.

El script `R/severidad_pliman.R` también se puede ejecutar en RStudio.

> El cuaderno de R no se probó en el entorno donde se construyó este repositorio. Si una versión nueva de pliman cambia algún argumento, consulte `?measure_disease`.

---

## 10. Uso en clase: práctica sugerida

**Objetivo:** que los estudiantes comprendan la diferencia entre exactitud y precisión, y para qué sirven las escalas diagramáticas.

**Duración:** 2 sesiones de 2 h.

1. **Sesión 1, estimación sin ayuda.** Proyecte 20-30 hojas de `datos/ejemplo/fotos` preparadas con `preparar_sesion()`, 20 s por hoja. Cada estudiante anota la severidad en %.
2. Explique el concepto de severidad, presente la escala generada en el cuaderno 03 y muestre el método de paletas en vivo (cuaderno 00).
3. **Sesión 2, estimación con la escala.** Use las mismas hojas en otro orden.
4. Entre todos, analicen sus propios datos en el cuaderno 04. ¿Mejoró ρc? ¿Quiénes sobreestiman (u > 0)? ¿En qué rango hay más error?
5. **Preguntas de análisis:**
   * ¿Por qué un evaluador puede tener r alto y ρc bajo?
   * ¿Qué pasaría con la curva de progreso y el AUDPC si todos los evaluadores sobreestiman en 5 puntos?
   * ¿Por qué se agregan diagramas por debajo de 10 %?
   * ¿Qué cambia si la clorosis se cuenta como síntoma?

---

## 11. Referencia rápida de funciones

```python
import mildeo as md

# Proyecto y fotos
R = md.crear_estructura("carpeta_proyecto")       # fotos/, metadatos.csv, resultados/00_… a 06_…
md.subir_desde_computador(R["fotos"])             # Colab: fotos sueltas o .zip
md.revisar_fotos(R["fotos"], R["revision"]); md.corregir_nombres(R["fotos"], aplicar=True)
md.hoja_de_contacto(fotos); md.plantilla_metadatos(R["fotos"], R["metadatos"])

# Paletas
md.leer_paleta("sano.png" | ["a.png", "b.png"])
md.paleta_desde_cajas(img, [(x0, y0, x1, y1), ...])
md.paleta_desde_mascara(img, mascara)
md.guardar_paleta(pixeles, "sano.png")

# Construcción de paletas
ref = md.elegir_fotos_referencia(fotos, n=6)
ag = md.agrupar_colores("foto.jpg", k=8); a = ag.sugerir_asignacion(fondo="azul", enfermedad="velloso")
ag.mostrar(a); ag.tabla(); pal_foto = ag.paletas(a, erosion=2)
col = md.ColectorPaletas(definicion_sintoma="..."); col.agregar_varias(pal_foto, origen="foto")
col.agregar("sintoma", pixeles, origen="foto", persona="AB", metodo="cajas"); col.resumen()
pal = col.paletas(n_por_origen=3000); col.guardar("paletas/")
md.leer_recortes("recortes/")                       # sano_*.png, sintoma_*.png, fondo_*.png
md.filtrar_paleta(pal["sano"], brillo_max=0.95); md.mostrar_paletas(pal)
tabla_diag, fig = md.diagnostico_paletas(pal, variables="RGB")
fig, pct_dudoso = md.mapa_incertidumbre(modelo, "foto_prueba.jpg")

# Modelos
m = md.ModeloPaletas(sano, sintoma, fondo, filtro=5, area_min_lesion=20, variables="RGB")
m.precision_entrenamiento(); m.guardar("modelo.npz"); m = md.cargar_modelo("modelo.npz")
mi = md.ModeloIndices(indice_hoja="B", indice_sintoma="GLI", umbral_sintoma="otsu")

# Severidad
img = md.leer_imagen("foto.jpg", max_lado=1600)
r = md.medir_severidad("foto.jpg", m, por_hoja=False, px_por_cm=None); r.mostrar(); r.a_dict()
tabla = md.medir_lote("carpeta", m, patron="*.jpg", guardar_procesadas="procesadas")

# Escala
niv = md.niveles_sugeridos(min, max, metodo="mixto" | "lineal" | "logaritmico")
sel = md.seleccionar_por_niveles(tabla, niv)            # o md.seleccionar_hojas_pliman(tabla, n=8)
md.dibujar_escala(sel, m, estilo="original" | "color" | "esquema", guardar="escala")
md.clasificar_en_escala(severidades, niv)

# Tres clases de tejido y escalas de 9 vs. 5 clases
m3 = md.ModeloTresClases(sano, clorosis, necrosis, fondo)
md.niveles_n(min, max, 9); md.subescala(sel9); md.clase_de_severidad(sev, niveles); md.severidad_de_clase(clases, niveles)
md.preparar_estudio_cruzado(fotos, carpeta, evaluadores); md.leer_estudio_cruzado(carpeta)
md.comparar_escalas(tab, "9_clases", "5_clases"); md.evaluar_clases(est, reales, {"9": n9, "5": n5})
md.prueba_equivalencia_pareada(x, y, margen); md.kappa_ponderado(real, asignada, k); md.potencia_equivalencia(n, sd, margen)

# Validación
md.lin_ccc(real, estimada)
tab = md.evaluar_evaluadores(estimaciones, reales)      # columnas: evaluador, sesion, hoja, estimada / hoja, real
md.comparar_sesiones(tab, "1_sin_escala", "2_con_escala")
md.icc_2_1(estimaciones, "2_con_escala"); md.r2_entre_evaluadores(estimaciones, "2_con_escala")
from mildeo.validacion import preparar_sesion, decodificar_registro, resumen_sesiones, graficar_concordancia

# Datos sintéticos
from mildeo.sinteticas import hoja_sintetica, generar_conjunto, generar_paletas, simular_evaluadores
```

---

## 12. Problemas frecuentes

| Síntoma | Causa probable | Solución |
|---|---|---|
| "No se encontró el bloc de notas" (error 404) al abrir desde Colab, o `git clone` falla | El enlace o `REPO_URL` tiene un usuario equivocado, el repositorio es privado o el archivo no está en la rama `main` | Revise que la dirección sea `github.com/ajaramillola1985/escala-mildeo-pepino` (o la de su fork), que el repositorio sea público y que la carpeta `notebooks/` esté subida |
| `ModuleNotFoundError: mildeo` | No se ejecutó la celda de configuración | Ejecute la primera celda; luego *Entorno de ejecución → Reiniciar* y vuelva a ejecutar |
| Todo el fondo sale como hoja | No hay paleta de fondo, o el fondo es parecido a la hoja | Agregue la paleta de fondo y use un fondo azul o negro |
| Borde de la hoja marcado como síntoma | Sombra o halo en el borde | Mejore la luz; agregue píxeles del borde sano a la paleta "sano"; aumente `filtro` |
| Reflejos contados como oídio | Luz directa o hoja mojada | Luz difusa; agregue los reflejos a la paleta "sano" o retírelos de "síntoma" |
| Severidad > 0 en hojas sanas | Ruido o pequeñas manchas | Aumente `area_min_lesion`; revise la paleta de síntoma |
| Muy lento | Fotos muy grandes | Use `max_lado=1600` o menos |
| Colab se desconectó y se perdieron los resultados | Se guardaron en `/content` | Guarde en Drive (`CARPETA_SALIDA` en MyDrive) |
| Un nivel de la escala aparece `aceptable = False` | No hay hojas con esa severidad | Fotografíe más hojas en ese rango o ajuste el nivel |
| El selector interactivo no aparece | Los widgets no están habilitados | En Colab se habilitan solos; en Jupyter instale `ipywidgets` |

---

## 13. Referencias

* Bock, C.H., Chiang, K.-S. y Del Ponte, E.M. (2022). Plant disease severity estimated visually: a century of research, best practices, and opportunities for improving methods and practices to maximize accuracy. *Tropical Plant Pathology* 47: 25-42. https://doi.org/10.1007/s40858-021-00439-z
* Del Ponte, E.M., Pethybridge, S.J., Bock, C.H., Michereff, S.J., Machado, F.J. y Spolti, P. (2017). Standard area diagrams for aiding severity estimation: scientometrics, pathosystems, and methodological trends in the last 25 years. *Phytopathology* 107: 1161-1174.
* Franceschi, V.T., Alves, K.S., Mazaro, S.M., Godoy, C.V., Duarte, H.S.S. y Del Ponte, E.M. (2020). A new standard area diagram set for assessment of severity of soybean rust improves accuracy of estimates and optimizes resource use. *Plant Pathology* 69: 495-505. https://doi.org/10.1111/ppa.13148
* González-Acevedo, J.C., Domínguez-Monge, S., Guillén-Sánchez, D., López-Martínez, V., Juárez-López, P., Alia-Tejacal, I. y Mendoza-García, J.D. (2026). Diseño y validación de una escala diagramática para evaluar la severidad del mildiú del pepino. *Revista Mexicana de Fitopatología* 44(2). https://doi.org/10.18781/R.MEX.FIT.2601-1
* Lin, L.I. (1989). A concordance correlation coefficient to evaluate reproducibility. *Biometrics* 45: 255-268.
* Madden, L.V., Hughes, G. y van den Bosch, F. (2007). *The Study of Plant Disease Epidemics*. APS Press.
* Michereff, S.J., Noronha, M.A., Lima, G.S.A., Albert, Í.C.L., Melo, E.A. y Gusmão, L.O. (2009). Escala diagramática para avaliação da severidade do míldio do meloeiro. *Horticultura Brasileira* 27(1): 76-79. https://doi.org/10.1590/S0102-05362009000100015
* Nascimento, F.A., Duarte, H.S.S., Souza, F.F., Ishikawa, F.H. y Capucho, A.S. (2020). Development and validation of a standard area diagram set to assess powdery mildew severity on watermelon leaves. *Ciência Rural* 50(10): e20200281. https://doi.org/10.1590/0103-8478cr20200281
* Olivoto, T., Andrade, S.M.P. y Del Ponte, E.M. (2022). Measuring plant disease severity in R: introducing and evaluating the pliman package. *Tropical Plant Pathology* 47: 95-104.
* Shrout, P.E. y Fleiss, J.L. (1979). Intraclass correlations: uses in assessing rater reliability. *Psychological Bulletin* 86: 420-428.

La revisión completa de las escalas existentes está en [`revision_escalas.md`](revision_escalas.md).
