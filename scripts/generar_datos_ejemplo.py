"""Genera los datos de ejemplo SINTÉTICOS del repositorio.

    python scripts/generar_datos_ejemplo.py

Crea:
  datos/ejemplo/fotos/hoja_###.jpg        hojas con mildeo velloso (severidad conocida)
  datos/ejemplo/fotos/severidad_real.csv  severidad verdadera de cada hoja
  datos/ejemplo/paletas/{sano,sintoma,fondo}.png
  datos/ejemplo/oidio/...                 versión con mildeo polvoso (oídio)
  datos/ejemplo/evaluadores_simulados.csv estimaciones visuales ficticias
"""
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from mildeo.sinteticas import generar_conjunto, generar_paletas, simular_evaluadores  # noqa: E402

base = RAIZ / "datos" / "ejemplo"
print("Generando hojas con mildeo velloso…")
real = generar_conjunto(base / "fotos", n=50, sev_min=0.5, sev_max=60, enfermedad="velloso", semilla=2026)
generar_paletas(base / "paletas", enfermedad="velloso")
print("Generando hojas con oídio…")
generar_conjunto(base / "oidio" / "fotos", n=12, sev_min=1, sev_max=50, enfermedad="polvoso", semilla=7)
generar_paletas(base / "oidio" / "paletas", enfermedad="polvoso")
print("Simulando evaluadores…")
simular_evaluadores(real, n_evaluadores=15).to_csv(base / "evaluadores_simulados.csv", index=False)
print("Listo:", base)
