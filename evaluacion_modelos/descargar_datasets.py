"""
descargar_datasets.py — Baja imágenes de fuego/humo para EVALUAR los modelos (no para entrenarlos).

Uso (PowerShell, entorno de la cámara):
    pip install huggingface_hub                       (una sola vez)
    python descargar_datasets.py                      → baja solo la parte "test" de fog_fire_detection (~3 400 imágenes)
    python descargar_datasets.py --completo           → baja todo (≈1,7 GB)

Qué baja solo y qué no:
  · fog_fire_detection (Hugging Face): automático. Formato YOLO (carpetas train/valid/test con images/ y labels/).
  · D-Fire: sus imágenes están en Google Drive (el repo de GitHub no las trae). Descárgalo a mano desde el enlace
    del README de https://github.com/gaia-solutions-on-demand/DFireDataset y déjalo en datos\\dfire\\ (formato YOLO).
  · FASDD / otros de Roboflow: requieren cuenta e iniciar sesión en el sitio: descarga manual (formato "YOLOv8")
    y deja la carpeta en datos\\<nombre>\\.
  · Tus propias imágenes: datos\\mis_imagenes\\fuego\\, \\humo\\, \\nada\\ (ver README.md).

REVISA LA LICENCIA de cada dataset antes de citarlo en el informe: la ficha de fog_fire_detection dice cc-by-4.0 en
los metadatos y MIT en el texto. Esa base es una compilación de Roboflow: puede solaparse con los datos con que se
entrenaron los modelos, y entonces los resultados saldrían demasiado buenos. Pregúntale a Benja con qué entrenó.
"""
import argparse
import os
import sys

REPO = "jojomoi-meme/fog_fire_detection"
DESTINO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "datos", "fog_fire_detection")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--completo", action="store_true", help="bajar train, valid y test (≈1,7 GB)")
    ap.add_argument("--destino", default=DESTINO)
    a = ap.parse_args()
    try:
        from huggingface_hub import snapshot_download
    except ImportError:
        print("Falta la librería. Ejecuta:  pip install huggingface_hub")
        return 1
    patrones = ["data.yaml", "README.md"] + (["*"] if a.completo else ["test/*", "test/**"])
    print(f"Descargando {REPO} ({'completo' if a.completo else 'solo test'}) en {a.destino} …")
    try:
        snapshot_download(repo_id=REPO, repo_type="dataset", allow_patterns=patrones, local_dir=a.destino)
    except Exception as err:  # noqa: BLE001
        print(f"No se pudo descargar: {type(err).__name__}: {err}")
        print("Alternativa: entra a https://huggingface.co/datasets/jojomoi-meme/fog_fire_detection (pestaña Files and versions),")
        print(f"baja la carpeta test y déjala en {a.destino}\\test\\ (con images\\ y labels\\).")
        return 1
    n = sum(len(f) for _, _, f in os.walk(os.path.join(a.destino, "test", "images")))
    print(f"Listo. Imágenes en test: {n}")
    print("Siguiente paso:  python evaluar_modelos.py --yolo datos\\fog_fire_detection\\test --max 300")
    return 0


if __name__ == "__main__":
    sys.exit(main())
