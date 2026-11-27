"""
comparar_resultados.py — Compara dos corridas de evaluar_modelos.py (por ejemplo 416 px contra 640 px).

    python comparar_resultados.py resultados_evaluacion.csv resultados_evaluacion_640.csv

Usa SOLO las imágenes que están en ambos CSV (así la comparación es justa aunque una corrida tenga más imágenes).
Para cada modelo muestra, por umbral, aciertos y falsas de las dos corridas lado a lado. Usa los umbrales del
panel (fuego 0,35; humo 0,55) y además busca el umbral que da cada corrida con ≤ 5 % de falsas.
"""
import argparse
import csv
import sys

UMBRALES = [0.15, 0.20, 0.25, 0.30, 0.35, 0.40, 0.45, 0.50, 0.55, 0.60, 0.70]
PANEL = {"fuego": 0.35, "humo": 0.55}


def leer(ruta):
    with open(ruta, newline="", encoding="utf-8") as f:
        return {r["imagen"]: (int(r["tiene_fuego"]), int(r["tiene_humo"]), float(r["conf_max_fuego"]), float(r["conf_max_humo"]))
                for r in csv.DictReader(f)}


def tasas(filas, modelo, umbral):
    """(% de aciertos entre las imágenes con el objeto, % de falsas entre las que no tienen nada, n con objeto, n sin nada)"""
    col, pos_idx = (2, 0) if modelo == "fuego" else (3, 1)
    pos = [v[col] for v in filas if v[pos_idx]]
    neg = [v[col] for v in filas if not v[0] and not v[1]]
    tp = 100 * sum(c >= umbral for c in pos) / len(pos) if pos else float("nan")
    fp = 100 * sum(c >= umbral for c in neg) / len(neg) if neg else float("nan")
    return tp, fp, len(pos), len(neg)


def mejor_umbral(filas, modelo, max_falsas=5.0):
    """Umbral más bajo (más detección) cuyas falsas no pasan max_falsas; None si ninguno de la lista cumple."""
    for u in UMBRALES:
        tp, fp, _, _ = tasas(filas, modelo, u)
        if fp == fp and fp <= max_falsas:      # fp == fp descarta NaN
            return u, tp, fp
    return None


def comparar(a, b, nombre_a="A", nombre_b="B"):
    comunes = sorted(set(a) & set(b))
    fa, fb = [a[k] for k in comunes], [b[k] for k in comunes]
    salida = [f"Imágenes en ambas corridas: {len(comunes)} (A: {len(a)}, B: {len(b)})"]
    for modelo in ("fuego", "humo"):
        _, _, npos, nneg = tasas(fa, modelo, 0.5)
        salida.append(f"\n=== {modelo.upper()}: {npos} imágenes con el objeto, {nneg} sin nada ===")
        salida.append(f"  umbral |  {nombre_a:>8} aciertos / falsas |  {nombre_b:>8} aciertos / falsas")
        for u in sorted(set(UMBRALES + [PANEL[modelo]])):
            ta, pa, _, _ = tasas(fa, modelo, u)
            tb, pb, _, _ = tasas(fb, modelo, u)
            marca = "  ← actual del panel" if abs(u - PANEL[modelo]) < 1e-9 else ""
            salida.append(f"   {u:.2f}  |  {ta:15.1f} % / {pa:4.1f} % |  {tb:15.1f} % / {pb:4.1f} %{marca}")
        for nombre, filas in ((nombre_a, fa), (nombre_b, fb)):
            m = mejor_umbral(filas, modelo)
            salida.append(f"  Con ≤ 5 % de falsas, {nombre}: " + (f"umbral {m[0]:.2f} → {m[1]:.1f} % de aciertos ({m[2]:.1f} % falsas)" if m else "ningún umbral de la tabla lo logra"))
    salida.append("\nLectura: una mejora real es más aciertos a igual (o menos) falsas. La incertidumbre con unos cientos de imágenes por grupo es de 3 a 5 puntos.")
    return "\n".join(salida)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("csv_a"); ap.add_argument("csv_b")
    ap.add_argument("--nombre-a", default="416 px"); ap.add_argument("--nombre-b", default="640 px")
    a = ap.parse_args(argv)
    try:
        A, B = leer(a.csv_a), leer(a.csv_b)
    except (OSError, KeyError, ValueError) as e:
        print(f"No se pudo leer un CSV: {e}", file=sys.stderr); return 2
    if not set(A) & set(B):
        print("Los dos CSV no comparten ninguna imagen (¿se corrieron con los mismos --yolo/--max?).", file=sys.stderr); return 2
    print(comparar(A, B, a.nombre_a, a.nombre_b))
    return 0


if __name__ == "__main__":
    for _f in (sys.stdout, sys.stderr):  # Windows: con salida redirigida Python usa cp1252 y fallaba con ← → ≥
        try: _f.reconfigure(encoding="utf-8", errors="replace")
        except Exception: pass
    sys.exit(main())
