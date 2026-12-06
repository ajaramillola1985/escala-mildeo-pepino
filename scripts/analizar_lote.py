"""Analiza un lote de fotos desde la línea de comandos.

Ejemplo:
    python scripts/analizar_lote.py --fotos datos/ejemplo/fotos \
        --paletas datos/ejemplo/paletas --salida resultados/cli --escala
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import mildeo as md  # noqa: E402

p = argparse.ArgumentParser(description="Severidad de mildeo en pepino (método de paletas tipo pliman)")
p.add_argument("--fotos", required=True, help="carpeta con las fotos")
p.add_argument("--paletas", required=True, help="carpeta con sano.png, sintoma.png y fondo.png")
p.add_argument("--salida", default="resultados", help="carpeta de resultados")
p.add_argument("--patron", default="*", help="patrón de nombre, p. ej. '*.jpg'")
p.add_argument("--max-lado", type=int, default=1600)
p.add_argument("--filtro", type=int, default=5)
p.add_argument("--area-min-lesion", type=int, default=20)
p.add_argument("--por-hoja", action="store_true", help="varias hojas por foto")
p.add_argument("--escala", action="store_true", help="construir también la escala diagramática")
a = p.parse_args()

pal = Path(a.paletas)
modelo = md.ModeloPaletas(md.leer_paleta(pal / "sano.png"), md.leer_paleta(pal / "sintoma.png"),
                          md.leer_paleta(pal / "fondo.png"), filtro=a.filtro, area_min_lesion=a.area_min_lesion)
print("Exactitud sobre paletas:", modelo.precision_entrenamiento())
salida = Path(a.salida)
salida.mkdir(parents=True, exist_ok=True)
modelo.guardar(salida / "modelo_segmentacion.npz")
tabla = md.medir_lote(a.fotos, modelo, patron=a.patron, por_hoja=a.por_hoja, max_lado=a.max_lado,
                      guardar_procesadas=salida / "procesadas")
tabla.to_csv(salida / "severidad.csv", index=False)
print(tabla["severidad"].describe().round(2))
if a.escala:
    t = tabla[tabla["severidad"] > 0]
    niveles = md.niveles_sugeridos(t["severidad"].min(), t["severidad"].max())
    sel = md.seleccionar_por_niveles(t, niveles)
    sel.to_csv(salida / "escala_seleccion.csv", index=False)
    md.dibujar_escala(sel, modelo, estilo="original", max_lado=a.max_lado, guardar=salida / "escala_original")
    print("Escala con niveles", niveles, "guardada en", salida)
