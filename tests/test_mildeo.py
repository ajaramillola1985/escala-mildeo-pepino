import os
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


def test_tres_clases_y_escalas_9_5(tmp_path):
    from mildeo.sinteticas import simular_estudio_9_5
    pals = {k: [] for k in ("sano", "clorosis", "necrosis", "fondo")}
    for s in (20, 35):
        h = hoja_sintetica(s, semilla=s + 1, tam=600)
        img = h["imagen"]
        pals["sano"].append(paleta_desde_mascara(img, ndi.binary_erosion(h["hoja"] & ~h["sintoma"], iterations=3)))
        pals["clorosis"].append(paleta_desde_mascara(img, ndi.binary_erosion(h["clorosis"], iterations=2)))
        pals["necrosis"].append(paleta_desde_mascara(img, ndi.binary_erosion(h["necrosis"], iterations=2)))
        pals["fondo"].append(paleta_desde_mascara(img, ndi.binary_erosion(~h["hoja"], iterations=5)))
    m = md.ModeloTresClases(*(np.vstack(pals[k]) for k in ("sano", "clorosis", "necrosis", "fondo")))
    h = hoja_sintetica(30, semilla=77, tam=600)
    r = md.medir_severidad(h["imagen"], m)
    assert abs(r.severidad - h["severidad_real"]) < 2
    assert abs(r.severidad_clorosis - h["severidad_clorosis"]) < 2
    assert abs(r.severidad_necrosis - h["severidad_necrosis"]) < 2
    assert r.area_clorosis_px + r.area_necrosis_px == r.area_sintoma_px
    assert {"sev_clorosis", "sev_necrosis", "prop_necrosis"} <= set(r.a_dict())
    m2 = md.cargar_modelo(m.guardar(tmp_path / "m3"))
    assert type(m2).__name__ == "ModeloTresClases"
    # niveles y clases
    n9, n5 = md.niveles_n(0.6, 50, 9), md.niveles_n(0.6, 50, 5)
    assert len(n9) == 9 and len(n5) == 5 and set(n5) <= set(n9)
    assert list(md.clase_de_severidad([0.6, 50, 0, 100], n9)) == [1, 9, 1, 9]
    t = pd.DataFrame({"imagen": [f"h{i}" for i in range(60)], "severidad": np.geomspace(0.5, 55, 60)})
    s9 = md.seleccionar_por_niveles(t, n9)
    s5 = md.subescala(s9)
    assert list(s5["imagen"]) == list(s9.sort_values("severidad")["imagen"].iloc[[0, 2, 4, 6, 8]])
    # equivalencia
    rng = np.random.default_rng(1)
    x = rng.normal(0.95, 0.02, 25)
    assert md.prueba_equivalencia_pareada(x, x + rng.normal(0, 0.005, 25), 0.05)["equivalentes"]
    assert not md.prueba_equivalencia_pareada(x, x - 0.1 + rng.normal(0, 0.005, 25), 0.05)["equivalentes"]
    assert md.kappa_ponderado([1, 2, 3], [1, 2, 3], 3) == pytest.approx(1)
    # estudio simulado de punta a punta
    real = pd.DataFrame({"hoja": [f"H{i}" for i in range(30)], "real": np.geomspace(0.8, 45, 30)})
    est = simular_estudio_9_5(real, n9, n5, n_evaluadores=10)
    tab = md.evaluar_evaluadores(est, real)
    eq = md.comparar_escalas(tab, "9_clases", "5_clases")
    assert set(eq["estadistico"]) == {"rho_c", "r", "Cb", "EAM"}
    cl = md.evaluar_clases(est, real, {"9": n9, "5": n5})
    assert set(cl["escala"]) == {"9", "5"} and cl["kappa_cuadratico"].between(0, 1).all()
    from PIL import Image
    fotos = []
    for i in range(3):
        f = tmp_path / f"v{i}.jpg"
        Image.fromarray(h["imagen"]).save(f)
        fotos.append(f)
    asig = md.preparar_estudio_cruzado(fotos, tmp_path / "val", [f"E{i}" for i in range(6)])
    assert (asig["grupo"] == "A").sum() == 3
    reg = pd.read_csv(tmp_path / "val" / "registro_periodo_1.csv", dtype={"escala": str})
    assert len(reg) == 18 and set(reg["escala"]) == {"9", "5"}


def test_buscar_y_copiar_carpetas(tmp_path):
    from PIL import Image
    h = hoja_sintetica(5, semilla=2, tam=300)
    origen = tmp_path / "MyDrive" / "Fotos mildeo" / "Lote 1"
    origen.mkdir(parents=True)
    for i in range(4):
        Image.fromarray(h["imagen"]).save(origen / f"IMG_{i}.jpg")
    (tmp_path / "MyDrive" / "vacia").mkdir()
    t = md.buscar_carpetas_de_fotos([tmp_path / "MyDrive"])
    assert len(t) == 1 and t.loc[1, "fotos"] == 4 and t.loc[1, "carpeta"].endswith("Lote 1")
    destino = tmp_path / "proy" / "fotos"
    assert len(md.copiar_fotos(origen.parent, destino, incluir_subcarpetas=True)) == 4
    assert len(md.copiar_fotos(origen.parent, destino, incluir_subcarpetas=True)) == 0   # no duplica
    assert sorted(p.name for p in destino.iterdir())[0] == "Lote 1_IMG_0.jpg"
    assert len(list(origen.iterdir())) == 4   # originales intactos


# ---------------------------------------------------------------- paneles (v0.6)
def test_paneles_clase_de_paleta():
    from mildeo import paneles as pn
    assert pn.clase_de_paleta("sano_1.png") == "sano"
    assert pn.clase_de_paleta("Sano grande.JPG") == "sano"
    assert pn.clase_de_paleta("síntoma café 1.png") == "sintoma"
    assert pn.clase_de_paleta("Fondo_1.jpg") == "fondo"
    assert pn.clase_de_paleta("sano_y_clorosis.png") is None
    assert pn.clase_de_paleta("clorosis.png") is None
    assert pn.clase_de_paleta("notas.txt") is None


def test_paneles_carpetas_paletas_y_graficos(tmp_path):
    import matplotlib
    matplotlib.use("Agg")
    import numpy as np
    import pandas as pd
    from PIL import Image
    from mildeo import paneles as pn

    rutas = pn.crear_carpeta_resultados(str(tmp_path / "proy"), verbose=False)
    for etapa in pn.ETAPAS:
        assert os.path.isdir(rutas[etapa])
    pn.guardar_config(rutas, carpeta_imagenes="/x")
    assert pn.leer_config(rutas)["carpeta_imagenes"] == "/x"

    pal = tmp_path / "paletas"
    pal.mkdir()
    for nombre, color in [("sano_1.png", (40, 140, 40)), ("sintoma_1.png", (150, 100, 40)),
                          ("fondo_1.png", (20, 20, 120)), ("clorosis.png", (200, 200, 50))]:
        Image.new("RGB", (20, 20), color).save(pal / nombre)
    p = pn.cargar_paletas_de_carpeta(str(pal))
    assert set(p["pixeles"]) == {"sano", "sintoma", "fondo"}
    assert any("clorosis" in f for f in p["ignorados"])

    tabla = pd.DataFrame({"imagen": [f"h{i}" for i in range(6)],
                          "severidad": np.linspace(1, 30, 6)})
    pn.grafico_severidad(tabla, guardar=str(tmp_path / "a.png"))
    pn.grafico_sano_sintoma(tabla, guardar=str(tmp_path / "b.png"))
    assert (tmp_path / "a.png").exists() and (tmp_path / "b.png").exists()
