"""Pruebas de los scripts de evaluación (sin descargar datasets ni exportar nada).
Ejecutar (entorno de la cámara, desde esta carpeta):  python -m pytest -q test_evaluacion.py   o   python test_evaluacion.py"""
import csv, os, subprocess, sys, tempfile, types, unittest

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import comparar_resultados as cmp
import evaluar_modelos as ev
import exportar_640 as exp


class Sesion:
    """Simula una sesión de onnxruntime."""
    def __init__(self, shape, n_salida=3549):
        self.shape, self.n, self.visto = shape, n_salida, None
    def get_inputs(self): return [types.SimpleNamespace(name="images", shape=self.shape)]
    def run(self, _, feed):
        self.visto = list(feed["images"].shape)
        out = np.zeros((1, 5, self.n), np.float32); out[0, 4, 7] = 0.8
        return [out]


class Tamano(unittest.TestCase):
    def test_modelo_fijo_a_416_rechaza_640_con_instrucciones(self):
        msg = ev.verificar_tamano(Sesion([1, 3, 416, 416]), "modelo_a_fire.onnx", 640)
        self.assertIn("fijo a 416", msg); self.assertIn("exportar_640.py", msg); self.assertIn("--sz 640", msg)

    def test_mismo_tamano_pasa(self):
        self.assertIsNone(ev.verificar_tamano(Sesion([1, 3, 416, 416]), "m", 416))
        self.assertIsNone(ev.verificar_tamano(Sesion([1, 3, 640, 640]), "m", 640))

    def test_modelo_dinamico_exige_multiplo_de_32(self):
        dyn = Sesion([1, 3, "height", "width"])
        self.assertIsNone(ev.verificar_tamano(dyn, "m", 640))
        self.assertIn("múltiplo de 32", ev.verificar_tamano(dyn, "m", 600))

    def test_el_recorte_entra_al_modelo_al_tamano_pedido(self):
        s = Sesion([1, 3, 640, 640], n_salida=8400)
        c = ev.max_conf(s, np.zeros((300, 500, 3), np.uint8), 640)
        self.assertEqual(s.visto, [1, 3, 640, 640]); self.assertAlmostEqual(c, 0.8, places=5)
        s2 = Sesion([1, 3, 416, 416]); ev.max_conf(s2, np.zeros((300, 500, 3), np.uint8))
        self.assertEqual(s2.visto, [1, 3, 416, 416])                  # por defecto sigue siendo el del panel


class Comparar(unittest.TestCase):
    def fila(self, fuego, humo, cf, ch): return (fuego, humo, cf, ch)

    def test_solo_compara_imagenes_comunes_y_busca_el_umbral(self):
        a = {"i1": (1, 0, 0.60, 0.0), "i2": (1, 0, 0.30, 0.0), "i3": (0, 0, 0.40, 0.0), "i4": (0, 0, 0.10, 0.0), "solo_a": (1, 0, 0.9, 0)}
        b = {"i1": (1, 0, 0.70, 0.0), "i2": (1, 0, 0.50, 0.0), "i3": (0, 0, 0.20, 0.0), "i4": (0, 0, 0.10, 0.0), "solo_b": (0, 0, 0.9, 0)}
        txt = cmp.comparar(a, b, "416", "640")
        self.assertIn("Imágenes en ambas corridas: 4", txt)
        fa = [a[k] for k in ("i1", "i2", "i3", "i4")]; fb = [b[k] for k in ("i1", "i2", "i3", "i4")]
        self.assertEqual(cmp.tasas(fa, "fuego", 0.35)[:2], (50.0, 50.0))      # 416: acierta i1 de 2; falla i3 de 2
        self.assertEqual(cmp.tasas(fb, "fuego", 0.35)[:2], (100.0, 0.0))      # 640: acierta ambas, ninguna falsa
        self.assertEqual(cmp.mejor_umbral(fb, "fuego"), (0.25, 100.0, 0.0))   # 640: desde 0.25 no hay falsas y acierta todo
        self.assertEqual(cmp.mejor_umbral(fa, "fuego"), (0.45, 50.0, 0.0))    # 416: hay que subir a 0.45 y acierta la mitad
        self.assertIn("actual del panel", txt)

    def test_sin_negativos_no_revienta(self):
        solo_pos = {"i1": (1, 0, 0.6, 0.0)}
        self.assertIsNone(cmp.mejor_umbral(list(solo_pos.values()), "fuego"))
        self.assertIn("FUEGO", cmp.comparar(solo_pos, solo_pos))

    def test_main_lee_csv_reales_y_avisa_si_no_comparten_imagenes(self):
        d = tempfile.mkdtemp()
        def escribe(nombre, filas):
            ruta = os.path.join(d, nombre)
            with open(ruta, "w", newline="", encoding="utf-8") as f:
                w = csv.writer(f); w.writerow(["imagen", "origen", "tiene_fuego", "tiene_humo", "conf_max_fuego", "conf_max_humo"]); w.writerows(filas)
            return ruta
        a = escribe("a.csv", [("x.jpg", "yolo", 1, 0, "0.500", "0.100"), ("y.jpg", "yolo", 0, 0, "0.100", "0.100")])
        b = escribe("b.csv", [("x.jpg", "yolo", 1, 0, "0.700", "0.100"), ("y.jpg", "yolo", 0, 0, "0.050", "0.100")])
        c = escribe("c.csv", [("otra.jpg", "yolo", 1, 0, "0.700", "0.100")])
        self.assertEqual(cmp.main([a, b]), 0)
        self.assertEqual(cmp.main([a, c]), 2)
        self.assertEqual(cmp.main([a, os.path.join(d, "no_existe.csv")]), 2)


class Exportar(unittest.TestCase):
    def carpetas(self, con_pt=True):
        d = tempfile.mkdtemp(); o = os.path.join(d, "models"); os.makedirs(o)
        if con_pt:
            for n in exp.NOMBRES:
                for ext, contenido in ((".pt", b"x"), (".onnx", b"ORIGINAL")):
                    with open(os.path.join(o, n + ext), "wb") as f:
                        f.write(contenido)
        return d, o, os.path.join(d, "models_640")

    def test_nunca_exporta_sobre_los_modelos_en_uso(self):
        _, o, _ = self.carpetas()
        acciones, errores = exp.plan(o, o, 640, True)
        self.assertEqual(acciones, []); self.assertTrue(errores)

    def test_plan_normal_deja_la_salida_en_la_carpeta_nueva(self):
        _, o, dest = self.carpetas()
        acciones, errores = exp.plan(o, dest, 640, False)
        self.assertEqual(errores, [])
        self.assertTrue(all(s.startswith(dest) and c.startswith(dest) for _, c, s in acciones))

    def test_no_pisa_una_exportacion_existente_sin_forzar(self):
        _, o, dest = self.carpetas(); os.makedirs(dest)
        with open(os.path.join(dest, "modelo_a_fire.onnx"), "wb") as f:
            f.write(b"x")
        _, errores = exp.plan(o, dest, 640, False)
        self.assertTrue(any("--forzar" in e for e in errores))
        _, errores = exp.plan(o, dest, 640, True)
        self.assertEqual(errores, [])

    def test_falta_el_pt_y_tamano_invalido(self):
        _, o, dest = self.carpetas(con_pt=False)
        _, errores = exp.plan(o, dest, 640, False)
        self.assertEqual(len(errores), 2)
        _, errores = exp.plan(self.carpetas()[1], dest, 600, False)
        self.assertTrue(any("múltiplo de 32" in e for e in errores))


class Corrida(unittest.TestCase):
    """Corre el script de verdad con el modelo ONNX de ..\\models (se omite si no está)."""
    def setUp(self):
        self.modelos = os.path.normpath(os.path.join(AQUI, "..", "models"))
        if not os.path.isfile(os.path.join(self.modelos, "modelo_a_fire.onnx")) or not os.path.isfile(os.path.join(self.modelos, "modelo_b_smoke.onnx")):
            self.skipTest("no están los modelos ONNX en ..\\models")
        import cv2
        self.d = tempfile.mkdtemp()
        for sub in ("fuego", "nada"):
            os.makedirs(os.path.join(self.d, sub))
            for i in range(2):
                cv2.imwrite(os.path.join(self.d, sub, f"{i}.jpg"), (np.random.RandomState(i).rand(240, 320, 3) * 255).astype(np.uint8))

    def correr(self, *extra):
        return subprocess.run([sys.executable, os.path.join(AQUI, "evaluar_modelos.py"), "--carpetas", self.d, *extra],
                              capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300)

    def test_416_funciona_y_640_se_detiene_con_aviso(self):
        csv416 = os.path.join(self.d, "r416.csv")
        r = self.correr("--csv", csv416)
        self.assertEqual(r.returncode, 0, r.stderr); self.assertTrue(os.path.isfile(csv416))
        r = self.correr("--sz", "640", "--csv", os.path.join(self.d, "r640.csv"))
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("fijo a 416", r.stderr + r.stdout)
        self.assertFalse(os.path.exists(os.path.join(self.d, "r640.csv")))      # no deja resultados de algo que no corrió a 640


if __name__ == "__main__":
    unittest.main(verbosity=1)
