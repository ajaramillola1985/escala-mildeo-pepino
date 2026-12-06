import numpy as np
import pandas as pd
import pytest

import mildeo as md
from mildeo.sinteticas import hoja_sintetica, simular_evaluadores
from mildeo.paletas import paleta_desde_mascara
from scipy import ndimage as ndi


@pytest.fixture(scope="module")
def modelo():
    pals = {"sano": [], "sintoma": [], "fondo": []}
    for s in (15, 30):
        h = hoja_sintetica(s, semilla=s)
        pals["sano"].append(paleta_desde_mascara(h["imagen"], ndi.binary_erosion(h["hoja"] & ~h["sintoma"], iterations=3)))
        pals["sintoma"].append(paleta_desde_mascara(h["imagen"], ndi.binary_erosion(h["sintoma"], iterations=2)))
        pals["fondo"].append(paleta_desde_mascara(h["imagen"], ndi.binary_erosion(~h["hoja"], iterations=5)))
    return md.ModeloPaletas(*(np.vstack(pals[k]) for k in ("sano", "sintoma", "fondo")))


@pytest.mark.parametrize("sev", [2, 10, 40])
def test_severidad_cercana_a_la_real(modelo, sev):
    h = hoja_sintetica(sev, semilla=100 + sev)
    r = md.medir_severidad(h["imagen"], modelo)
    assert abs(r.severidad - h["severidad_real"]) < max(1.0, 0.1 * h["severidad_real"])


def test_hoja_sana(modelo):
    h = hoja_sintetica(0, semilla=5)
    assert md.medir_severidad(h["imagen"], modelo).severidad < 0.5


def test_indices():
    img = np.random.default_rng(1).random((10, 10, 3))
    for nombre in md.INDICES_DISPONIBLES:
        assert md.calcular_indice(img, nombre).shape == (10, 10)
    np.testing.assert_allclose(md.calcular_indice(img, "(G-R)/(G+R)"), md.calcular_indice(img, "NGRDI"))
    with pytest.raises(ValueError):
        md.calcular_indice(img, "__import__('os')")


def test_lin_ccc_perfecto_y_ejemplo():
    x = np.array([1, 5, 10, 30.0])
    assert md.lin_ccc(x, x)["rho_c"] == pytest.approx(1)
    m = md.lin_ccc([5, 10, 20, 40], [8, 15, 25, 50])
    assert m["rho_c"] == pytest.approx(0.915, abs=1e-3)
    assert m["rho_c"] == pytest.approx(m["r"] * m["Cb"])


def test_niveles_y_seleccion():
    niv = md.niveles_sugeridos(0.6, 54, "mixto")
    assert niv[0] == 0.6 and niv[-1] == 54 and 6 <= len(niv) <= 10
    assert max(np.diff([v for v in niv if v >= 10])) <= 15
    t = pd.DataFrame({"imagen": [f"h{i}" for i in range(30)], "severidad": np.linspace(0.5, 60, 30)})
    sel = md.seleccionar_por_niveles(t, niv)
    assert sel["imagen"].is_unique
    p = md.seleccionar_hojas_pliman(t, 3)
    assert list(p["imagen"]) == ["h0", "h14", "h29"] or list(p["imagen"]) == ["h0", "h15", "h29"]


def test_validacion_mejora_con_escala():
    real = pd.DataFrame({"hoja": [f"H{i}" for i in range(40)], "real": np.linspace(0.5, 50, 40)})
    est = simular_evaluadores(real, 10)
    tab = md.evaluar_evaluadores(est, real)
    m = tab.groupby("sesion")["rho_c"].mean()
    assert m["2_con_escala"] > m["1_sin_escala"]
    assert 0 < md.icc_2_1(est, "2_con_escala") <= 1


def test_guardar_y_cargar(modelo, tmp_path):
    ruta = modelo.guardar(tmp_path / "m")
    m2 = md.cargar_modelo(ruta)
    h = hoja_sintetica(12, semilla=3)
    assert md.medir_severidad(h["imagen"], m2).severidad == pytest.approx(
        md.medir_severidad(h["imagen"], modelo).severidad)


def test_construccion_paletas(tmp_path):
    from PIL import Image
    fotos = []
    for i, s in enumerate((3, 12, 30)):
        h = hoja_sintetica(s, semilla=200 + i, tam=500)
        f = tmp_path / f"h{i}.jpg"
        Image.fromarray(h["imagen"]).save(f, quality=92)
        fotos.append(f)
    ref = md.elegir_fotos_referencia(fotos, n=2)
    assert len(ref) == 2
    col = md.ColectorPaletas(definicion_sintoma="clorosis + necrosis")
    for f in fotos:
        ag = md.agrupar_colores(f, k=6)
        asign = ag.sugerir_asignacion()
        assert set(asign) == {"sano", "sintoma", "fondo", "descartar"}
        col.agregar_varias(ag.paletas(asign), origen=f.stem)
    pal = col.paletas(n_por_origen=1000)
    assert all(len(pal[c]) <= 3000 for c in pal)
    tabla, _ = md.diagnostico_paletas(pal, graficar=False)
    assert (tabla["exactitud_cv"] > 0.95).all()
    rutas = col.guardar(tmp_path / "pal")
    assert (tmp_path / "pal" / "registro_paletas.json").exists() and len(rutas) == 3
    m = md.ModeloPaletas(pal["sano"], pal["sintoma"], pal["fondo"])
    h = hoja_sintetica(20, semilla=999, tam=500)
    assert abs(md.medir_severidad(h["imagen"], m).severidad - h["severidad_real"]) < 2.5
    _, pct = md.mapa_incertidumbre(m, h["imagen"])
    assert 0 <= pct < 20
    assert len(md.filtrar_paleta(pal["sano"], brillo_max=0.0)) == 0


def test_proyecto_estructura_y_revision(tmp_path):
    import zipfile
    from PIL import Image
    h = hoja_sintetica(10, semilla=1, tam=900)
    zpath = tmp_path / "fotos.zip"
    src = tmp_path / "src"
    (src / "Mis fotos" / "Lote 1").mkdir(parents=True)
    (src / "Mis fotos" / "Lote 2").mkdir(parents=True)
    Image.fromarray(h["imagen"]).save(src / "Mis fotos" / "Lote 1" / "hoja ñ 1.JPG")
    Image.fromarray(h["imagen"]).save(src / "Mis fotos" / "Lote 2" / "hoja ñ 1.JPG")   # duplicada
    (src / "Mis fotos" / "Lote 2" / "rota.jpg").write_bytes(b"x")
    with zipfile.ZipFile(zpath, "w") as z:
        for f in src.rglob("*"):
            if f.is_file():
                z.write(f, f.relative_to(src))
    R = md.crear_estructura(tmp_path / "proy", verbose=False)
    for clave in ("revision", "paletas", "severidad", "procesadas", "escala", "validacion", "pliman", "resumen"):
        assert R[clave].is_dir()
    assert (R["resultados"] / "LEAME.txt").exists()
    nombres = sorted(p.name for p in md.extraer_zip(zpath, R["fotos"]))
    assert nombres == ["Lote 1_hoja ñ 1.JPG", "Lote 2_hoja ñ 1.JPG", "Lote 2_rota.jpg"]
    cambios = md.corregir_nombres(R["fotos"], aplicar=True, carpeta_registro=R["revision"])
    assert len(cambios) == 3 and (R["revision"] / "cambios_de_nombre.csv").exists()
    t = md.revisar_fotos(R["fotos"], R["revision"])
    assert t["usable"].sum() == 1
    assert t["problemas"].str.contains("duplicada").sum() == 1
    assert t["problemas"].str.contains("no se puede abrir").sum() == 1
    from mildeo.severidad import listar_imagenes
    assert len(listar_imagenes(R["fotos"], "*.jpg")) == 3        # .jpg sin distinguir mayúsculas
    md.plantilla_metadatos(R["fotos"], R["metadatos"], fotos=[R["fotos"] / "Lote_1_hoja_n_1.jpg"])
    assert list(pd.read_csv(R["metadatos"])["imagen"]) == ["Lote_1_hoja_n_1"]
    R2 = md.crear_estructura(tmp_path / "proy", verbose=False)    # re-ejecutar no borra nada
    assert len(list(R2["fotos"].iterdir())) == 3
