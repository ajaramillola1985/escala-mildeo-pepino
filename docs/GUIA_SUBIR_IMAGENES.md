# Guía para subir sus imágenes y organizar la carpeta de salidas

Esta guía explica cómo llevar sus fotos de hojas de pepino hasta el cuaderno único `mildeo_pepino_completo.ipynb`, y dónde quedan los resultados.

**Resumen**

* **¿Sus fotos ya están en una carpeta de Google Drive?** No tiene que moverlas. En el cuaderno:
  1. desactive `MODO_EJEMPLO`;
  2. deje `ORIGEN_FOTOS = "Una carpeta de mi Google Drive"` y `CARPETA_MIS_FOTOS` vacía;
  3. ejecute la celda **0.2**, que **busca en su Drive las carpetas con fotos** y las numera;
  4. escriba el número de la suya en `NUMERO_DE_CARPETA` y vuelva a ejecutar la 0.2.

  Las fotos se copian a la carpeta del proyecto y los originales no se tocan (§ 5).
* **¿Están sólo en el computador o en el celular?** Súbalas a Drive (§ 2) o directamente a Colab (§ 3).

---

## 1. Prepare la carpeta en su computador

### 1.1 Qué fotos incluir

* Sólo fotos de **hojas para el análisis**: el haz de la hoja, sobre un fondo uniforme. Las condiciones están en la sección 4 del manual.
* **Una enfermedad por proyecto.** Si tiene fotos de mildeo velloso y de oídio, haga dos carpetas de proyecto.
* **No incluya** fotos de prueba, fotos del lote o del cultivo, capturas de pantalla ni fotos borrosas. Muévalas a otra carpeta.

### 1.2 Formato

| Formato | ¿Sirve? | Nota |
|---|---|---|
| JPG / JPEG (`.jpg`, `.JPG`, `.jpeg`) | ✅ Recomendado | Es el formato normal de los celulares Android y de las cámaras. |
| HEIC (iPhone) | ✅ Se convierte | El cuaderno lo convierte a JPG y conserva el original. Para evitarlo, en el iPhone vaya a *Ajustes → Cámara → Formatos → Más compatible*. |
| PNG, TIF | ✅ | Funciona. Cambie `PATRON` a `"*.png"` o `"*.tif"`, y use un solo formato en todo el lote. |
| RAW (`.dng`, `.cr2`, `.nef`) | ❌ | Expórtelas primero a JPG. |

Otros cuidados:

* **No edite** las fotos con filtros, recortes de color ni "mejoras automáticas". Cambian los colores y la medición deja de ser comparable.
* **No reduzca** la resolución. El cuaderno ya reduce la copia de trabajo (`MAX_LADO`) y nunca modifica el original.

### 1.3 Nombres de archivo

Lo ideal es un nombre corto que identifique la hoja, **sin espacios, tildes ni ñ**:

```
2026-03-10_L1_P05_H3.jpg      (fecha_lote_planta_hoja)
T2_R3_H07.jpg                 (tratamiento_repetición_hoja)
```

* Si sus fotos se llaman `IMG_1234.jpg`, puede dejarlas así. Lo importante es anotar en la libreta, o en `metadatos.csv`, a qué lote o tratamiento corresponde cada una.
* Si los nombres tienen espacios o tildes (`Hoja 1 lote ñame.jpg`), active `CORREGIR_NOMBRES` en el cuaderno. Los archivos se renombran solos, y el cambio queda registrado en `resultados/00_revision_fotos/cambios_de_nombre.csv`.
* **Subcarpetas.** Las fotos deben estar sueltas dentro de `fotos/`. Si las tiene en subcarpetas por lote (`Lote 1/`, `Lote 2/`), comprímalas en un `.zip` y súbalas con la opción del § 3. El cuaderno antepone el nombre de la subcarpeta a cada foto (`Lote_1_hoja2.jpg`), así que no se pierde el lote.

### 1.4 Cuántas fotos

* **Para construir la escala:** 100-150 hojas que cubran desde lesiones iniciales hasta las hojas más afectadas.
* **Para la validación:** unas 50 hojas más.
* **Para un ejercicio de clase:** con 30-60 fotos basta para recorrer todo el flujo.

---

## 2. Opción A (recomendada): subir la carpeta a Google Drive

Con esta opción las fotos y los resultados quedan **guardados de forma permanente**. Colab borra todo lo que no esté en Drive al cerrarse.

### 2.1 Cree la carpeta del proyecto

1. Entre a <https://drive.google.com> con la **misma cuenta de Google** que usará en Colab.
2. En **Mi unidad**, haga clic en **+ Nuevo → Carpeta nueva** y llámela `mildeo_pepino`.

### 2.2 Suba las fotos

**Desde el navegador (Windows, Mac o Linux):**

1. Abra la carpeta `mildeo_pepino`.
2. En su computador, cambie el nombre de su carpeta de fotos a **`fotos`**.
3. En Drive, haga clic en **+ Nuevo → Subir carpeta** y elija su carpeta `fotos`. También puede **arrastrarla** a la ventana de Drive.
4. Espere a que el panel inferior derecho indique que la subida terminó. Unas 100 fotos de celular (~300-500 MB) tardan varios minutos.

Si ya existe una carpeta `fotos` vacía, también puede entrar en ella y usar **+ Nuevo → Subir archivo**, seleccionando todas las fotos con *Ctrl+A* (*Cmd+A* en Mac).

**Con Google Drive para escritorio** (útil si son muchas fotos o si toma fotos todas las semanas):

1. Instale *Google Drive para escritorio*. Aparece una unidad "Google Drive" en el Explorador de Windows o en el Finder de Mac.
2. Copie su carpeta a `Google Drive/Mi unidad/mildeo_pepino/fotos/`. Se sincroniza sola.

**Desde el celular** (app de Google Drive):

1. Abra la app, entre a `mildeo_pepino` y cree la carpeta `fotos`.
2. Toque **+ → Subir** y seleccione las fotos de la galería.
3. Use **Wi-Fi** y deje la app abierta hasta que termine.

### 2.3 Así debe quedar

```
Mi unidad/
└── mildeo_pepino/
    └── fotos/
        ├── 2026-03-10_L1_P01_H1.jpg
        ├── 2026-03-10_L1_P01_H2.jpg
        └── ...
```

No hace falta crear nada más: el cuaderno crea `resultados/` y `metadatos.csv`.

### 2.4 Varios proyectos

Use una carpeta por proyecto: `mildeo_pepino_velloso_2026A`, `oidio_pepino_finca2`, etc. En el cuaderno basta con cambiar `CARPETA_PROYECTO`.

---

## 3. Opción B: subir las fotos directamente desde el computador a Colab

Es útil para una prueba rápida o si no quiere usar Drive.

1. Comprima su carpeta de fotos en un **.zip**. En Windows: clic derecho → *Enviar a → Carpeta comprimida*. En Mac: clic derecho → *Comprimir*.
2. En el cuaderno, en la etapa 0.1, elija `ORIGEN_FOTOS = "Subir desde este computador"`.
3. Ejecute la celda **0.3**. Aparece el botón **Elegir archivos**: seleccione el `.zip`, o varias fotos sueltas.
4. Espere a que termine la barra de progreso.

Tenga en cuenta tres limitaciones:

* **Si `CARPETA_PROYECTO` está en Drive** (el valor por defecto), las fotos subidas se guardan allí y no se pierden.
* **Si cambia `CARPETA_PROYECTO` a `/content/mildeo_pepino`**, todo es **temporal**: se borra al cerrar Colab o tras un rato de inactividad. Descargue el `.zip` de resultados al final.
* La subida por el navegador es lenta con muchos archivos. Para más de ~50 fotos o de ~200 MB, use Drive.

---

## 4. Opción C: fotos compartidas por el docente (ejercicio de clase)

El docente comparte **una sola carpeta de fotos** y cada estudiante guarda **sus propios resultados**.

**El docente:**

1. Sube las fotos a Drive, por ejemplo a `Curso_Epidemiologia/fotos_mildeo/`.
2. Hace clic derecho → **Compartir** y da acceso de **Lector** a los estudiantes, o comparte con "cualquier persona con el enlace".

**Cada estudiante:**

1. En Drive, va a **Compartidos conmigo**, hace clic derecho sobre la carpeta → **Organizar → Agregar acceso directo** y elige **Mi unidad**. Así Colab puede ver la carpeta.
2. En el cuaderno completa la etapa 0.1 así:

```text
MODO_EJEMPLO       = False
CARPETA_PROYECTO   = /content/drive/MyDrive/mildeo_pepino_<su_nombre>
ORIGEN_FOTOS       = Una carpeta de mi Google Drive
CARPETA_MIS_FOTOS  = /content/drive/MyDrive/fotos_mildeo      (el acceso directo; o déjela vacía y use 0.2)
COPIAR_AL_PROYECTO = True    (cada estudiante trabaja con su copia; la carpeta compartida no se toca)
```

Las fotos se leen de la carpeta compartida sin modificarlas, y los resultados de cada estudiante quedan en su propia `mildeo_pepino_<su_nombre>/resultados/`. Para comparar resultados entre estudiantes, reúna sus archivos `02_severidad/severidad.csv`. Esa comparación es el ejercicio de paletas del § 5.9 del manual.

---

## 5. En el cuaderno: etapa 0

1. Abra el cuaderno en Colab y ejecute la celda **⚙️ Configuración**.

2. **0.1 Parámetros del proyecto**
   * Desactive `MODO_EJEMPLO`.
   * Elija la enfermedad, el fondo y la definición de síntoma.
   * `CARPETA_PROYECTO` es la carpeta de Drive donde se guardará **todo el trabajo**. Por defecto es `MyDrive/mildeo_pepino`, y **se crea sola** si no existe, con `fotos/`, `resultados/` y `metadatos.csv`.
   * En `ORIGEN_FOTOS` elija una opción:

     | Opción | Cuándo usarla |
     |---|---|
     | **Una carpeta de mi Google Drive** | Sus fotos ya están en Drive, en cualquier carpeta. |
     | **Ya están en la carpeta fotos/ del proyecto** | Las subió directamente a `mildeo_pepino/fotos/`. |
     | **Subir desde este computador** | Las tiene en el computador y prefiere no pasar por Drive (§ 3). |

   * Si elige "Una carpeta de mi Google Drive", configure también:
     * `CARPETA_MIS_FOTOS`: déjela **vacía** para buscar la carpeta, o pegue su ruta (ver el recuadro de abajo).
     * `COPIAR_AL_PROYECTO`: **activada** (recomendado), copia las fotos a `fotos/` del proyecto sin tocar los originales; así se pueden corregir los nombres. **Desactivada**, las fotos se leen desde su carpeta original, que no se modifica.
     * `INCLUIR_SUBCARPETAS`: actívela si sus fotos están repartidas en subcarpetas (`Lote 1/`, `Lote 2/`…). El nombre de la subcarpeta se antepone al de cada foto.

   Al ejecutar la celda, Colab pide **permiso para acceder a Google Drive**: acepte con la misma cuenta donde están las fotos.

3. **0.2 Vincular su carpeta de fotos de Google Drive**
   * Con `CARPETA_MIS_FOTOS` vacía, la celda **recorre su Drive** (Mi unidad, unidades compartidas y accesos directos) y muestra una tabla numerada. Cada fila trae la ruta de la carpeta, cuántas fotos tiene, su tamaño y tres nombres de ejemplo. La celda termina con un aviso en rojo que pide elegir; **es normal**.
   * Escriba el número de su carpeta en `NUMERO_DE_CARPETA` y ejecute de nuevo la celda. Las fotos se copian a `mildeo_pepino/fotos/`; si vuelve a ejecutarla, no se duplican.
   * La carpeta elegida queda guardada en `mildeo_pepino/config_proyecto.json`. En la próxima sesión, el cuaderno la recuerda aunque deje todo vacío.

4. **0.3 Subir fotos:** sólo actúa si eligió "Subir desde este computador".

5. **0.4 Revisar las fotos.** Genera un informe con estos avisos:

   | Aviso | Qué significa | Qué hacer |
   |---|---|---|
   | `no se puede abrir` | Archivo dañado, o no es una imagen | Vuelva a copiar la foto original. Se excluye del análisis. |
   | `duplicada de X` | La misma foto está dos veces | Se excluye la copia. |
   | `baja resolución` | Lado mayor < 800 píxeles | Se analiza igual. Use la foto original del celular, no una enviada por WhatsApp. |
   | `nombre con espacios/tildes` | Puede causar errores | Active `CORREGIR_NOMBRES` y repita la celda. |
   | `HEIC (convertida a JPG)` | Foto de iPhone | Ya quedó un JPG al lado. |
   | `PNG/TIF` | Formato distinto de JPG | Use un solo formato por lote y ajuste `PATRON`. |

   También muestra una **hoja de contacto** con todas las fotos, y crea `metadatos.csv` para completar (§ 7).

6. Si todo está bien, el informe termina con **"✅ N fotos listas para analizar"**.

> **Cómo copiar la ruta de una carpeta de Drive en Colab.** Después de ejecutar la celda 0.1, Drive queda montado:
> 1. abra el panel de archivos de Colab (ícono de carpeta, a la izquierda);
> 2. vaya a `drive › MyDrive › …` hasta su carpeta;
> 3. haga clic derecho sobre ella y elija **Copiar ruta**;
> 4. péguela en `CARPETA_MIS_FOTOS`.
>
> Las rutas de Drive empiezan por `/content/drive/MyDrive/`.

> **Fotos enviadas por WhatsApp:** WhatsApp comprime las fotos y altera sus colores. Pase las fotos del celular al computador por cable, por Google Fotos o por Drive.

---

## 6. La carpeta de salidas

La etapa 0 crea esta estructura, y cada etapa del cuaderno guarda sus resultados en su subcarpeta. **Nunca se modifican las fotos originales** ni se borran resultados anteriores.

```
mildeo_pepino/
├── fotos/                         ← sus fotos (entrada)
├── metadatos.csv                  ← una fila por foto, para completar
└── resultados/                    ← SALIDAS
    ├── LEAME.txt                  qué contiene cada carpeta
    ├── 00_revision_fotos/         revision_fotos.csv, hoja_de_contacto.jpg, cambios_de_nombre.csv
    ├── 01_paletas/                sano.png, sintoma.png, fondo.png, registro_paletas.json, modelo_segmentacion.npz
    ├── 02_severidad/              severidad.csv, severidad_revisada.csv
    │   └── procesadas/            proc_<foto>.png (síntomas en magenta, para control de calidad)
    ├── 03_escala/                 escala_original/_color/_esquema (.png 300 dpi y .pdf), escala_seleccion.csv
    ├── 04_validacion/             1_sin_escala/, 2_con_escala/, 3_con_escala/ (imágenes para proyectar),
    │                              clave_*.csv (¡no entregar!), registro_*.csv (para anotar),
    │                              estimaciones.csv, estadisticos_por_evaluador.csv, confiabilidad.csv, concordancia.png
    ├── 05_pliman/                 comparación con pliman (opcional)
    └── 06_resumen/                resumen.txt, resultados_mildeo.zip
```

Algunos consejos:

* **Repetir una etapa:** puede borrar su subcarpeta (por ejemplo `03_escala/`) y volver a ejecutar esa parte del cuaderno.
* **Validación:** las sesiones ya preparadas en `04_validacion/` no se sobrescriben, para no perder las estimaciones anotadas. Para regenerarlas, borre el `clave_<sesion>.csv` correspondiente.
* **Compartir resultados:** `06_resumen/resultados_mildeo.zip` contiene toda la carpeta `resultados/`.

### Crear la carpeta de salidas sin el cuaderno

```python
import mildeo as md
R = md.crear_estructura("/content/drive/MyDrive/mildeo_pepino")
R["severidad"]        # → .../resultados/02_severidad
md.revisar_fotos(R["fotos"], R["revision"])
```

---

## 7. Metadatos (recomendado)

`metadatos.csv` tiene una fila por foto con estas columnas:

`imagen, fecha, finca, lote, tratamiento, planta, estrato, edad_hoja, cultivar, enfermedad, observaciones`

Ábralo con Google Sheets (doble clic en Drive) o con Excel, complételo y guárdelo **como CSV** con el mismo nombre. Si más adelante agrega fotos, el cuaderno sólo añade las filas nuevas.

Con los metadatos, los resultados se pueden analizar por tratamiento, lote o fecha:

```python
datos = tabla_ok.merge(pd.read_csv(R["metadatos"]), on="imagen")
datos.groupby("tratamiento")["severidad"].describe()
```

---

## 8. Problemas frecuentes

| Problema | Solución |
|---|---|
| `No hay fotos '*.jpg' en …/fotos` | La carpeta `fotos/` del proyecto está vacía. Si sus fotos están en otra carpeta de Drive, elija "Una carpeta de mi Google Drive" y use la celda 0.2 para encontrarla. Si sus fotos son `.png`, `.heic` o de otro tipo, cambie `PATRON` (`"*"` toma todas). |
| La celda 0.2 no encuentra mi carpeta | Puede estar en "Compartidos conmigo" sin acceso directo (créelo: clic derecho → *Organizar → Agregar acceso directo → Mi unidad*), o a más de 4 niveles de profundidad: pegue la ruta en `CARPETA_MIS_FOTOS`. |
| `drive.mount` pide permisos otra vez o falla | Use la misma cuenta de Google en Colab y en Drive. Pruebe *Entorno de ejecución → Desconectar y borrar entorno de ejecución* y vuelva a empezar. |
| La carpeta compartida no aparece en `/content/drive/MyDrive` | Falta el acceso directo: *Compartidos conmigo → clic derecho → Organizar → Agregar acceso directo → Mi unidad*. |
| La subida a Drive se quedó a medias | Compare el número de fotos en Drive con el de su computador. El informe de la celda 0.4 dice cuántas encontró. Vuelva a subir las que falten. |
| `Permission denied` al renombrar | La carpeta es de sólo lectura (compartida): deje `CORREGIR_NOMBRES = False`. |
| Colab se desconectó a mitad del análisis | Si el proyecto está en Drive, los resultados de las etapas ya terminadas siguen allí. Vuelva a ejecutar la etapa 0 y continúe. Para no repetir la etapa 1, desactive `CONSTRUIR_PALETAS`. |
