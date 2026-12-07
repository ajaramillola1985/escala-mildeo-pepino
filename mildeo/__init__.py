"""
mildeo — Severidad de mildeo en pepino y construcción de escalas diagramáticas
a partir de fotografías de campo.

Implementación en Python de la lógica de análisis de imágenes del paquete R
`pliman` (Olivoto et al., 2022): segmentación por paletas de color con modelos
lineales generalizados (binomial) o por índices RGB con umbral de Otsu, cálculo
de severidad (% de área foliar sintomática) y generación de diagramas de área
estándar (SAD).

Módulos
-------
indices       Índices RGB (NGRDI, GLI, B, VARI, ...), como image_index() de pliman.
paletas       Lectura/creación de paletas de color (sano, síntoma, fondo).
construccion_paletas  Agrupamiento de colores, colector de muestras de varias
              fotos, limpieza, diagnóstico y mapa de incertidumbre.
segmentacion  Modelos de segmentación: ModeloPaletas y ModeloIndices.
severidad     medir_severidad() y medir_lote(), equivalentes a measure_disease().
escala        Selección de hojas y dibujo de la escala diagramática (como sad()).
proyecto      Carpeta de salidas por etapa, subida y revisión de las fotos.
validacion    Concordancia de Lin, regresión, confiabilidad entre evaluadores.
sinteticas    Hojas sintéticas con severidad conocida (para práctica y pruebas).
"""

from .indices import calcular_indice, INDICES_DISPONIBLES
from .paletas import leer_paleta, paleta_desde_cajas, paleta_desde_mascara, guardar_paleta
from .construccion_paletas import (
    ColectorPaletas,
    agrupar_colores,
    elegir_fotos_referencia,
    leer_recortes,
    filtrar_paleta,
    mostrar_paletas,
    diagnostico_paletas,
    mapa_incertidumbre,
)
from .proyecto import (
    crear_estructura,
    revisar_fotos,
    corregir_nombres,
    hoja_de_contacto,
    plantilla_metadatos,
    subir_desde_computador,
    extraer_zip,
    buscar_carpetas_de_fotos,
    copiar_fotos,
)
from . import paneles
from .segmentacion import ModeloPaletas, ModeloIndices, ModeloTresClases, cargar_modelo
from .severidad import leer_imagen, medir_severidad, medir_lote, ResultadoSeveridad
from .escala import (
    niveles_sugeridos,
    seleccionar_hojas_pliman,
    seleccionar_por_niveles,
    dibujar_escala,
    clasificar_en_escala,
    niveles_n,
    subescala,
    limites_de_clase,
    clase_de_severidad,
    severidad_de_clase,
)
from .validacion import (
    lin_ccc,
    evaluar_evaluadores,
    comparar_sesiones,
    icc_2_1,
    r2_entre_evaluadores,
    kappa_ponderado,
    prueba_equivalencia_pareada,
    comparar_escalas,
    potencia_equivalencia,
    preparar_estudio_cruzado,
    leer_estudio_cruzado,
    evaluar_clases,
)

__version__ = "0.6.0"
