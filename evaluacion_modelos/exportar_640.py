"""
exportar_640.py — Exporta los modelos de fuego y humo a ONNX con entrada de 640 px, SIN tocar los de ..\\models.

Los .onnx que usa el panel están exportados fijos a 416 px. Para saber si a 640 detectan mejor (llamas lejanas,
cámaras fijas) hay que re-exportarlos desde los .pt. Este script copia cada .pt a ..\\models_640 y exporta ahí,
porque Ultralytics escribe el .onnx junto al .pt: exportar sobre ..\\models pisaría los modelos en uso.

Uso (PowerShell, entorno con ultralytics; el de la cámara puede no tenerlo: pip install ultralytics):
    python exportar_640.py
    python exportar_640.py --sz 640 --forzar

Luego:
    python evaluar_modelos.py --yolo datos\\fog_fire_detection\\test --max 300 --modelos ..\\models_640 --sz 640
    python comparar_resultados.py resultados_evaluacion.csv resultados_evaluacion_640.csv

Nota de seguridad: un .pt es un pickle; solo abre los .pt del propio equipo (estos vienen del repositorio).
"""
import argparse
import os
import shutil
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
ORIGEN = os.path.normpath(os.path.join(AQUI, "..", "models"))
NOMBRES = ("modelo_a_fire", "modelo_b_smoke")


def plan(origen, destino, sz, forzar):
    """Qué se va a hacer y qué falta, sin tocar nada. Devuelve (acciones, errores)."""
    if os.path.normcase(os.path.abspath(origen)) == os.path.normcase(os.path.abspath(destino)):
        return [], ["la carpeta de salida no puede ser la de los modelos en uso"]
    acciones, errores = [], []
    for n in NOMBRES:
        pt = os.path.join(origen, n + ".pt")
        if not os.path.isfile(pt):
            errores.append(f"falta {pt}")
            continue
        salida = os.path.join(destino, n + ".onnx")
        if os.path.exists(salida) and not forzar:
            errores.append(f"ya existe {salida} (usa --forzar para reemplazarlo)")
            continue
        acciones.append((pt, os.path.join(destino, n + ".pt"), salida))
    if sz % 32:
        errores.append(f"el tamaño debe ser múltiplo de 32 (se pidió {sz})")
    return acciones, errores


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sz", type=int, default=640)
    ap.add_argument("--origen", default=ORIGEN)
    ap.add_argument("--destino", default=None, help="por defecto ..\\models_<sz>")
    ap.add_argument("--forzar", action="store_true")
    a = ap.parse_args(argv)
    destino = a.destino or os.path.normpath(os.path.join(AQUI, "..", f"models_{a.sz}"))

    acciones, errores = plan(a.origen, destino, a.sz, a.forzar)
    if errores:
        print("No se exportó nada:\n  - " + "\n  - ".join(errores), file=sys.stderr)
        return 2
    try:
        from ultralytics import YOLO
    except ImportError:
        print("Falta ultralytics: pip install ultralytics", file=sys.stderr)
        return 2

    os.makedirs(destino, exist_ok=True)
    for pt, copia, salida in acciones:
        shutil.copy2(pt, copia)                      # se exporta la COPIA: el .onnx queda junto a ella, en destino
        modelo = YOLO(copia)
        try:
            entrenado = (modelo.ckpt or {}).get("train_args", {}).get("imgsz")
            print(f"{os.path.basename(pt)}: entrenado con imgsz={entrenado if entrenado else 'desconocido'}")
        except Exception:  # noqa: BLE001  (solo informativo)
            pass
        ruta = modelo.export(format="onnx", imgsz=a.sz, opset=12, simplify=True, dynamic=False)
        if os.path.abspath(ruta) != os.path.abspath(salida):
            shutil.move(ruta, salida)
        print(f"  → {salida}")
    print(f"\nListo. Los modelos en uso ({a.origen}) no se tocaron.")
    return 0


if __name__ == "__main__":
    for _f in (sys.stdout, sys.stderr):  # Windows: con salida redirigida Python usa cp1252 y fallaba con ← → ≥
        try: _f.reconfigure(encoding="utf-8", errors="replace")
        except Exception: pass
    sys.exit(main())
