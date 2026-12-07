# Guía paso a paso: severidad y escala diagramática a partir de fotos

Esta guía sirve para **cualquier cultivo y cualquier enfermedad foliar**. El ejemplo del repositorio es el mildeo del pepino. Lo único que cambia de una enfermedad a otra son **las fotos** y **las paletas**.

Cuaderno: `notebooks/mildeo_pepino_completo.ipynb`. Ábralo desde el botón **Open in Colab** del README.

Lo que necesita:

- una cuenta de Google con Google Drive;
- sus fotos de hojas;
- un editor de imágenes cualquiera (Paint, GIMP o Fotos) para preparar las paletas.

---

## Antes de empezar: prepare sus carpetas en Google Drive

Organice Drive así (los nombres son sugerencias; puede usar otros):

```
Mi unidad/
├── Fotos campo pepino/        ← sus fotos originales, tal como salieron de la cámara
└── mildeo_pepino/             ← carpeta del proyecto (el cuaderno la crea si no existe)
    └── paletas/               ← sus imágenes de paleta (paso 2)
```

**Para subir la carpeta de fotos:**

1. Entre a <https://drive.google.com>.
2. Abra **Mi unidad** y haga clic en **+ Nuevo → Subir carpeta**.
3. Elija la carpeta de su computador que tiene las fotos.
4. Espere a que el aviso de abajo a la derecha diga que la subida terminó.

Recomendaciones sobre las fotos:

- Use las **fotos originales**. No sirven las que pasaron por WhatsApp, porque se comprimen y cambian de color.
- Cada foto debe mostrar **una hoja sobre un fondo uniforme** (tela o cartulina azul o negra, mate), con luz pareja y sin sombras.
- Se aceptan los formatos JPG, PNG, TIF y HEIC (el de los iPhone).

---

## Paso 0. Configuración y parámetros

1. Abra el cuaderno en Colab y vaya a **Archivo → Guardar una copia en Drive**. Trabaje en esa copia.
2. Ejecute **⚙️ 0. Configuración** con el botón ▶ que aparece a la izquierda de la celda. Tarda alrededor de un minuto.
3. En **🧾 0.1 Parámetros del proyecto**, llene el formulario de la derecha:

   | Campo | Qué poner |
   |---|---|
   | `CULTIVO`, `ENFERMEDAD` | Por ejemplo `tomate` y `tizón temprano`. Sólo se usan en los títulos y en el resumen. |
   | `CARPETA_PROYECTO` | La carpeta de Drive donde se guardarán los resultados, por ejemplo `/content/drive/MyDrive/mildeo_pepino`. |
   | `MAX_LADO`, `FILTRO`, `AREA_MIN_LESION` | Déjelos como están (1600, 5 y 20). |
   | `MODO_EJEMPLO` | Desmarcado. Márquelo sólo si quiere probar con las fotos de ejemplo del repositorio. |

4. Ejecute la celda 0.1. Colab pide **permiso para Google Drive**:
   - pulse **Conectar a Google Drive**;
   - elija su cuenta;
   - marque todas las casillas (**Seleccionar todo**);
   - pulse **Continuar**.

Se crea la carpeta de resultados:

```
mildeo_pepino/resultados/
├── 01_imagenes/     ├── 04_procesadas/   ├── 07_resumen/
├── 02_paletas/      ├── 05_escala/
├── 03_severidad/    └── 06_pliman/
```

---

## Paso 1. Cargar las imágenes

1. Ejecute la celda **📁 1. Panel de imágenes**. Aparece un panel.
2. Pulse **🔎 Buscar en mi Drive**. En uno o dos minutos, la lista **Encontradas** muestra las carpetas de su Drive que tienen imágenes, con cuántas tiene cada una.
3. Elija su carpeta de fotos en la lista. Su ruta aparece en **Ruta**.
   - Si no está en la lista, pegue la ruta a mano. Para copiarla: abra el panel de archivos de Colab (el ícono de carpeta a la izquierda), vaya a `drive › MyDrive › …`, haga clic derecho sobre su carpeta y elija **Copiar ruta**.
4. Pulse **✅ Usar esta carpeta**.
5. Revise la **galería**: deben aparecer **todas** sus fotos con su nombre. Si alguna no se puede abrir, se indica.

Se guardan `01_imagenes/inventario_imagenes.csv` y `galeria_imagenes.jpg`. Las fotos originales **no se modifican**. La próxima vez, el cuaderno recuerda la carpeta y la carga sola.

---

## Paso 2. Cargar las paletas

Una **paleta** es una imagen pequeña que contiene **sólo una clase de color**. Con ellas el programa aprende a distinguir, píxel por píxel, el tejido sano, el síntoma y el fondo.

### Cómo preparar las paletas (cualquier enfermedad)

1. Abra 5 a 10 de sus fotos en un editor de imágenes. Elija fotos con luz y severidad distintas.
2. Recorte rectángulos pequeños, de unos 20 a 100 píxeles de lado, **dentro** de zonas de una sola clase. No incluya bordes entre clases.
3. Guarde cada recorte como PNG o JPG. El **nombre debe empezar** con su clase:

| Clase | Qué recortar | Nombres de ejemplo |
|---|---|---|
| **sano** | Tejido verde sano: claro, oscuro y nervaduras | `sano_1.png`, `sano_nervadura.png` |
| **sintoma** | Todo lo que va a contar como enfermedad: manchas amarillas, cafés, colonias blancas… | `sintoma_1.png`, `sintoma_cafe.png` |
| **fondo** | La tela o cartulina de fondo | `fondo_1.png` |

4. Haga **varios recortes por clase** (3 a 10), de fotos distintas. Todos los de una clase se unen.
5. Ponga todos los recortes en una carpeta de Drive, por ejemplo `mildeo_pepino/paletas`.

Para otra enfermedad, decida primero **qué cuenta como síntoma** (¿la clorosis?, ¿sólo la necrosis?, ¿las colonias del hongo?) y recorte de acuerdo con esa decisión. Escríbala en su metodología.

### En el cuaderno

1. Ejecute **🎨 2. Panel de paletas**.
2. Pulse **🔎 Buscar en mi Drive**. La lista muestra las carpetas que tienen archivos `sano…`, `sintoma…` y `fondo…`, con cuántos hay de cada clase.
3. Elija su carpeta y pulse **✅ Usar esta carpeta**.
4. Revise lo que aparece:
   - una fila por clase con **todas las paletas cargadas**;
   - la **exactitud**, que debe ser de 0.97 o más;
   - **tres fotos de prueba** ya segmentadas, con el síntoma en magenta.

Si la segmentación se ve mal, mejore los recortes: más variedad, sin bordes, con la clase correcta. Luego pulse otra vez **Usar esta carpeta**.

Se guardan en `02_paletas/` una imagen por clase (`sano.png`, `sintoma.png`, `fondo.png`, que también usa pliman) y el modelo de segmentación.

---

## Paso 3. Cálculo de severidad

Ejecute las dos celdas del paso 3.

- **Tabla:** para cada imagen muestra la severidad (% del área de la hoja con síntoma), el área de la hoja, el área sintomática y el número de lesiones. Encima aparece un resumen: número de hojas, media, desviación estándar, mínimo, mediana y máximo.
- **Gráfico A:** una barra por hoja con su % de área sintomática, ordenadas de menor a mayor, y una **línea punteada en la media**.
- **Gráfico B:** barras apiladas al 100 % que muestran, en cada hoja, la parte **sana (verde)** y la **sintomática (café)**.

Archivos que se guardan en `03_severidad/`:

- `severidad.csv`
- `resumen_severidad.csv`
- `grafico_A_severidad.png`
- `grafico_B_sano_sintoma.png`

---

## Paso 4. Imágenes procesadas

Muestra **todas las hojas** con el área sintomática en **magenta**, ordenadas por severidad y con su porcentaje.

- **Revíselas una por una.** Si alguna quedó mal (sombras o reflejos marcados como síntoma, o fondo dentro de la hoja), tiene dos opciones:
  - escriba su nombre en **EXCLUIR** (por ejemplo `DSC_3490, DSC_3512`) para que no entre en la escala ni en el resumen;
  - o mejore las paletas (paso 2) y repita desde el paso 3.
- Para ver una hoja en grande, al lado de la foto original, escriba su nombre en **VER_IMAGEN**.

Se guardan en `04_procesadas/`: `proc_<imagen>.png` para cada hoja y las galerías.

---

## Paso 5. Escala diagramática

La escala se arma con **hojas reales**: para cada nivel se elige la hoja medida más cercana. La escala va del mínimo al máximo que usted observó.

| Opción | Cuándo usarla |
|---|---|
| `mixto` (recomendado) | Niveles extra por debajo de 10 % e incrementos lineales hasta el máximo. |
| `lineal` / `logaritmico` | Para comparar con escalas antiguas. |
| `manual` | Para usar sus propios niveles, escritos en `NIVELES_MANUALES`. |

Revise la tabla de selección:

- `aceptable = False` significa que no hay una hoja suficientemente cercana a ese nivel. Necesita más fotos en ese rango.
- Para cambiar una hoja poco representativa, escriba en `REEMPLAZAR` el par `elegida>nueva`, por ejemplo `DSC_3490>DSC_3502`.

Se guarda en `05_escala/` la escala en tres estilos, cada uno en PNG a 300 dpi y en PDF:

- **original:** fotos reales;
- **color:** el síntoma resaltado;
- **esquema:** en tonos planos, para imprimir.

Se guarda también `escala_seleccion.csv`.

---

## Paso 6. Comparación con pliman (opcional)

1. Marque **COMPARAR_CON_PLIMAN** y ejecute la celda.
2. La primera vez se instalan pliman y EBImage en R, y tarda de 5 a 10 minutos.
3. pliman mide las mismas fotos con las **mismas paletas**, reducidas al mismo tamaño que usa Python. Esa reducción también evita el error de R *protect(): protection stack overflow*.
4. Al final se muestra la **concordancia de Lin (ρc)** entre Python y pliman, y un gráfico con la línea 1:1. Un ρc de 0.98 o más indica que los dos métodos son equivalentes.

pliman no lee fotos HEIC. Si su carpeta tiene alguna, conviértala antes a JPG.

Se guardan en `06_pliman/`:

- `severidad_pliman.csv`
- `comparacion_python_pliman.csv`
- `comparacion_python_pliman.png`
- las imágenes procesadas por pliman

---

## Paso 7. Resumen y descarga

Escribe `07_resumen/resumen.txt` con lo siguiente:

- el cultivo y la enfermedad;
- las carpetas usadas y el número de fotos;
- la severidad: media, desviación estándar, mínimo, mediana y máximo;
- los niveles de la escala;
- la concordancia con pliman, si la hizo.

Además, crea `07_resumen/resultados.zip` con **toda** la carpeta `resultados/` y lo descarga a su computador. Los resultados quedan también en Google Drive.

---

## Problemas frecuentes

| Problema | Solución |
|---|---|
| No aparece el panel | Ejecute antes las celdas 0 y 0.1. Si aun así no aparece: **Entorno de ejecución → Reiniciar sesión** y repita desde el paso 0. |
| La búsqueda no encuentra mi carpeta | Pegue la ruta a mano (vea el paso 1). Si la carpeta está en "Compartidos conmigo", primero cree un acceso directo: clic derecho → **Organizar → Agregar acceso directo → Mi unidad**. |
| "Faltan paletas de: …" | Ningún archivo empieza con ese nombre. Renómbrelos como `sano_…`, `sintoma_…` o `fondo_…`. |
| Exactitud de las paletas menor de 0.97 | Algún recorte mezcla clases, por ejemplo un borde de lesión dentro de "sano". Rehaga esos recortes. |
| El síntoma marca sombras o reflejos | Agregue recortes de esas sombras o reflejos a la paleta **sano**, o tome las fotos con luz difusa. |
| `No module named 'mildeo'` o `name … is not defined` | Colab se reinició. Ejecute de nuevo desde el paso 0; el cuaderno recuerda sus carpetas. |
| La escala tiene niveles con `aceptable = False` | Faltan hojas con esa severidad. Fotografíe más hojas o use `METODO = "manual"` con niveles que sí tenga. |
