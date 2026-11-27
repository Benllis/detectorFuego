"""Prueba la verificación del carnet con TUS fotos, en tu propio PC (nada se envía a ningún servidor ni se guarda).

    python tools/probar_carnet.py frente.jpg dorso.jpg 12.345.678-5
    python tools/probar_carnet.py frente.jpg dorso.jpg 12.345.678-5 --flexible

Muestra si el carnet pasaría el registro y, si no, por qué (qué RUT leyó, si encontró la zona de lectura del dorso,
qué dígitos verificadores fallaron). Los RUT salen enmascarados. Sirve para ajustar cómo sacar la foto.
Requiere: pip install rapidocr-onnxruntime
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app import carnet  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("frente"); ap.add_argument("dorso"); ap.add_argument("rut")
    ap.add_argument("--flexible", action="store_true", help="aceptar el dorso si muestra el mismo RUT aunque la zona de lectura no cuadre")
    a = ap.parse_args()
    try:
        r = carnet.verificar(a.rut, Path(a.frente).read_bytes(), Path(a.dorso).read_bytes(), flexible=a.flexible)
    except carnet.CarnetNoDisponible:
        sys.exit("Falta el OCR: pip install rapidocr-onnxruntime")
    print("RESULTADO:", "ACEPTADO" if r.ok else "RECHAZADO")
    if r.motivo:
        print("Motivo:", r.motivo)
    print("Detalle:")
    for k, v in r.detalle.items():
        print(f"  {k}: {v}")


if __name__ == "__main__":
    main()
