"""
evaluar_modelos.py — Mide qué tan bien detectan los modelos de fuego (A) y humo (B), con el MISMO recorte por
recuadros que usa el panel, y cómo cambian aciertos y falsos positivos según el umbral.

Uso (PowerShell, entorno de la cámara, desde esta carpeta):
    python evaluar_modelos.py --yolo datos\\fog_fire_detection\\test --max 300
    python evaluar_modelos.py --carpetas datos\\mis_imagenes
    (se pueden usar ambas a la vez)

  --yolo DIR      dataset YOLO (DIR\\images y DIR\\labels; clase 0 = fuego, 1 = humo). La verdad de cada imagen sale
                  de sus etiquetas: "tiene fuego", "tiene humo" o "no tiene nada" (archivo de etiquetas vacío o ausente).
  --carpetas DIR  DIR\\fuego, DIR\\humo, DIR\\nada (y opcional DIR\\fuego_humo).
  --max N         máximo de imágenes por grupo (fuego, humo, nada), al azar con semilla fija.

  --sz N          tamaño de entrada en píxeles (por defecto 416, el que usa el panel hoy). Los modelos de ..\\models
                  están exportados FIJOS a 416: para evaluar a 640 hay que exportarlos antes con exportar_640.py y
                  pasar --modelos ..\\models_640 --sz 640. Si el tamaño no coincide con el del modelo, se detiene
                  con un mensaje (no deja que se evalúe "a 640" algo que en realidad corre a 416).
  --modelos DIR   carpeta con modelo_a_fire.onnx y modelo_b_smoke.onnx (por defecto ..\\models).

Resultado: tabla por umbral con
   aciertos  = % de imágenes con el objeto donde el modelo detecta algo,
   falsas    = % de imágenes SIN nada donde el modelo igual detecta algo,
y un CSV (resultados_evaluacion.csv) con la confianza máxima de cada imagen.
Es por IMAGEN, que es lo que importa para la alerta (no se mide la precisión de la caja).
"""
import argparse
import csv
import os
import random
import sys

import cv2
import numpy as np
import onnxruntime as ort

AQUI = os.path.dirname(os.path.abspath(__file__))
MODELOS = os.path.normpath(os.path.join(AQUI, "..", "models"))
SZ_PANEL = 416  # el tamaño con el que corre hoy el panel de cámaras
EXT = (".jpg", ".jpeg", ".png", ".bmp", ".webp")
UMBRAL_A, UMBRAL_B = 0.35, 0.55  # los que usa hoy el panel


def tiles(img, min_aspect=1.5):
    """Igual que FireWatchApp._tiles del panel."""
    h, w = img.shape[:2]
    lado, mayor = min(h, w), max(h, w)
    if mayor / lado < min_aspect:
        return [img]
    n = int(np.ceil((mayor - lado) / (lado * 0.5))) + 1
    pos = np.linspace(0, mayor - lado, n).astype(int)
    return [img[p:p + lado, :] if h > w else img[:, p:p + lado] for p in pos]


def tamano_entrada(sess):
    """Lado cuadrado fijo de la entrada del modelo ONNX, o None si es dinámica."""
    shape = sess.get_inputs()[0].shape            # [1, 3, alto, ancho]; las dimensiones dinámicas vienen como texto/None
    h, w = shape[2], shape[3]
    return int(h) if isinstance(h, int) and h == w else None


def verificar_tamano(sess, nombre, sz):
    """Devuelve un mensaje de error si el modelo no admite `sz`, o None si está bien."""
    fijo = tamano_entrada(sess)
    if fijo is not None and fijo != sz:
        return (f"{nombre} está exportado fijo a {fijo} px y se pidió {sz}. Expórtalo a {sz} con exportar_640.py "
                f"(deja los .onnx en ..\\models_640) y vuelve a correr con --modelos ..\\models_640 --sz {sz}.")
    if fijo is None and sz % 32:
        return f"{nombre}: con entrada dinámica el tamaño debe ser múltiplo de 32 (se pidió {sz})."
    return None


def max_conf(sess, crop, sz=SZ_PANEL):
    rgb = cv2.cvtColor(cv2.resize(crop, (sz, sz)), cv2.COLOR_BGR2RGB)
    t = np.expand_dims(np.transpose(rgb.astype(np.float32) / 255.0, (2, 0, 1)), 0)
    out = sess.run(None, {sess.get_inputs()[0].name: t})[0][0]
    if out.shape[0] < out.shape[1]:
        out = out.T
    return float(out[:, 4].max())


def listar_yolo(raiz):
    imgs = os.path.join(raiz, "images")
    labs = os.path.join(raiz, "labels")
    if not os.path.isdir(imgs):
        sys.exit(f"No existe {imgs}")
    items = []
    for f in sorted(os.listdir(imgs)):
        if not f.lower().endswith(EXT):
            continue
        lab = os.path.join(labs, os.path.splitext(f)[0] + ".txt")
        clases = set()
        if os.path.isfile(lab):
            for linea in open(lab, encoding="utf-8", errors="ignore"):
                p = linea.split()
                if p and p[0].isdigit():
                    clases.add(int(p[0]))
        items.append((os.path.join(imgs, f), 0 in clases, 1 in clases, "yolo"))
    return items


def listar_carpetas(raiz):
    items = []
    for sub, fuego, humo in (("fuego", True, False), ("humo", False, True), ("fuego_humo", True, True), ("nada", False, False)):
        d = os.path.join(raiz, sub)
        if os.path.isdir(d):
            for f in sorted(os.listdir(d)):
                if f.lower().endswith(EXT):
                    items.append((os.path.join(d, f), fuego, humo, "carpetas"))
    return items


def muestrear(items, maximo, semilla=7):
    if not maximo:
        return items
    rnd = random.Random(semilla)
    grupos = {}
    for it in items:
        grupos.setdefault((it[1], it[2], it[3]), []).append(it)
    out = []
    for g in grupos.values():
        rnd.shuffle(g)
        out += g[:maximo]
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--yolo"); ap.add_argument("--carpetas")
    ap.add_argument("--max", type=int, default=0)
    ap.add_argument("--sz", type=int, default=SZ_PANEL, help="tamaño de entrada (416 = el del panel; 640 requiere exportar_640.py)")
    ap.add_argument("--modelos", default=MODELOS)
    ap.add_argument("--csv", default=None, help="por defecto resultados_evaluacion.csv (416) o resultados_evaluacion_<sz>.csv")
    a = ap.parse_args()
    if a.csv is None:  # un nombre por tamaño: una corrida nueva no pisa los resultados de otra
        a.csv = os.path.join(AQUI, "resultados_evaluacion.csv" if a.sz == SZ_PANEL else f"resultados_evaluacion_{a.sz}.csv")
    if not a.yolo and not a.carpetas:
        ap.error("indica --yolo y/o --carpetas")

    items = []
    if a.yolo:
        items += muestrear(listar_yolo(a.yolo), a.max)
    if a.carpetas:
        items += muestrear(listar_carpetas(a.carpetas), a.max)
    if not items:
        sys.exit("No se encontraron imágenes.")

    opts = ort.SessionOptions(); opts.intra_op_num_threads = 2
    A = ort.InferenceSession(os.path.join(a.modelos, "modelo_a_fire.onnx"), opts, providers=["CPUExecutionProvider"])
    B = ort.InferenceSession(os.path.join(a.modelos, "modelo_b_smoke.onnx"), opts, providers=["CPUExecutionProvider"])

    for nombre, sess in (("modelo_a_fire.onnx", A), ("modelo_b_smoke.onnx", B)):
        error = verificar_tamano(sess, nombre, a.sz)
        if error:
            sys.exit(error)
    print(f"Evaluando a {a.sz} px con los modelos de: {a.modelos}")

    filas = []
    for i, (path, fuego, humo, origen) in enumerate(items, 1):
        img = cv2.imread(path)
        if img is None:
            continue
        ts = tiles(img)
        ca = max(max_conf(A, t, a.sz) for t in ts)
        cb = max(max_conf(B, t, a.sz) for t in ts)
        filas.append((path, origen, int(fuego), int(humo), ca, cb))
        if i % 50 == 0 or i == len(items):
            print(f"  {i}/{len(items)} imágenes", flush=True)

    with open(a.csv, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["imagen", "origen", "tiene_fuego", "tiene_humo", "conf_max_fuego", "conf_max_humo"])
        w.writerows([(p, o, fu, hu, f"{ca:.3f}", f"{cb:.3f}") for p, o, fu, hu, ca, cb in filas])

    def tabla(nombre, idx_conf, idx_pos, actual, umbrales):
        pos = [r[idx_conf] for r in filas if r[idx_pos]]
        neg = [r[idx_conf] for r in filas if not r[2] and not r[3]]
        print(f"\n=== {nombre}: {len(pos)} imágenes con el objeto, {len(neg)} sin nada ===")
        if not pos or not neg:
            print("  (faltan imágenes de un grupo: no se puede calcular la tabla completa)")
        print("  umbral | aciertos | falsas positivas")
        for u in sorted(set(umbrales + [actual])):
            tp = 100 * np.mean([c >= u for c in pos]) if pos else float("nan")
            fp = 100 * np.mean([c >= u for c in neg]) if neg else float("nan")
            marca = "  ← actual del panel" if abs(u - actual) < 1e-9 else ""
            print(f"   {u:.2f}  |  {tp:5.1f} % |  {fp:5.1f} %{marca}")

    barrido = [0.15, 0.20, 0.25, 0.30, 0.35, 0.40, 0.45, 0.50, 0.55, 0.60, 0.70]
    tabla("FUEGO (modelo A)", 4, 2, UMBRAL_A, barrido)
    tabla("HUMO (modelo B)", 5, 3, UMBRAL_B, barrido)
    print(f"\nDetalle por imagen en: {a.csv}")
    print("Nota: las imágenes del panel además exigen 2 detecciones en 4 revisiones, así que en uso real las falsas bajan.")


if __name__ == "__main__":
    for _f in (sys.stdout, sys.stderr):  # Windows: con salida redirigida Python usa cp1252 y fallaba con ← → ≥
        try: _f.reconfigure(encoding="utf-8", errors="replace")
        except Exception: pass
    main()
