"""
FireWatch · Medición automática de rendimiento con varias cámaras (CPU, memoria y fluidez).

Arma 1, 2, 3, 4... "cámaras" con tus videos de prueba y las hace trabajar como lo hace el programa real:
un hilo de captura por cámara (el mismo CameraThread de camera_manager.py, a la velocidad natural del video) y un
análisis con los dos modelos cada 0,8 s, por turnos entre cámaras, con las mismas opciones de ONNX Runtime
(1 hilo, ejecución secuencial). Por cada cantidad de cámaras mide, durante --seg segundos:
  · CPU del programa y del equipo, y memoria;
  · cuánto demora cada análisis (promedio, p95, máximo) y cuántos turnos se pierden por ir atrasado;
  · cada cuántos segundos se analiza UNA MISMA cámara (lo que importa para confirmar: el fuego necesita verse
    en 3 de las últimas 5 revisiones dentro de 30 s, así que con más de ~10 s entre revisiones deja de confirmar);
  · cuadros por segundo que entrega la captura de cada cámara.
Deja un informe .md. NO incluye la ventana gráfica ni el envío al backend: el programa real usa algo más de CPU
(la fluidez visual de la ventana se mira a mano mientras corre).

Uso (desde firewatch-project-camara, con el .venv-camara activo; no abras la cámara mientras mide):
  python tools\\medir_rendimiento.py
  opciones: --etapas 1,2,3,4   --seg 60   --videos "..\\Videos de prueba"   --salida informe_rendimiento.md
Para una lectura de CPU del equipo completa: pip install psutil (si no está, mide solo el CPU del programa).
"""
import argparse
import glob
import os
import platform
import sys
import threading
import time

import cv2
import numpy as np
import onnxruntime as ort

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, ".."))   # camera_manager y camera_sources
from camera_manager import CameraThread  # noqa: E402

try:
    import psutil
except ImportError:  # el informe lo avisa
    psutil = None

SZ, CONF_A, CONF_B, TILE_MIN_ASPECT, INTERVALO = 416, 0.35, 0.55, 1.5, 0.8


def tiles(h, w):
    lado, mayor = min(h, w), max(h, w)
    if mayor / lado < TILE_MIN_ASPECT:
        return [(0, 0, w, h)]
    n = int(np.ceil((mayor - lado) / (lado * 0.5))) + 1
    pos = np.linspace(0, mayor - lado, n).astype(int)
    return [(0, int(p), w, lado) for p in pos] if h > w else [(int(p), 0, lado, h) for p in pos]


def analizar(frame, sa, sb):
    h, w = frame.shape[:2]
    for x0, y0, tw, th in tiles(h, w):
        crop = frame[y0:y0 + th, x0:x0 + tw]
        rgb = cv2.cvtColor(cv2.resize(crop, (SZ, SZ)), cv2.COLOR_BGR2RGB)
        t = np.expand_dims(np.transpose(rgb.astype(np.float32) / 255.0, (2, 0, 1)), axis=0)
        for s in (sa, sb):
            s.run([s.get_outputs()[0].name], {s.get_inputs()[0].name: t})


def sesiones(modelos):
    o = ort.SessionOptions()
    o.intra_op_num_threads = 1
    o.execution_mode = ort.ExecutionMode.ORT_SEQUENTIAL
    mk = lambda f: ort.InferenceSession(os.path.join(modelos, f), o, providers=["CPUExecutionProvider"])
    return mk("modelo_a_fire.onnx"), mk("modelo_b_smoke.onnx")


def elegir_videos(carpeta, n):
    """Fuego1 y Humo1 primero (son los de la demo); después los de sin_fuego en orden."""
    base = [os.path.join(carpeta, x) for x in ("Fuego1.mp4", "Humo1.mp4") if os.path.isfile(os.path.join(carpeta, x))]
    extra = sorted(glob.glob(os.path.join(carpeta, "sin_fuego", "*.mp4")))
    todos = base + extra
    if not todos:
        sys.exit("No encontré videos .mp4 en " + carpeta)
    return [todos[i % len(todos)] for i in range(n)]


def pct(v, p):
    return float(np.percentile(v, p)) if len(v) else float("nan")


def etapa(n, carpeta, sa, sb, seg):
    vids = elegir_videos(carpeta, n)
    hilos = [CameraThread(v) for v in vids]
    for h in hilos:
        h.start()
    t0 = time.time()
    while time.time() - t0 < 15 and not all(h.get_frame()[0] for h in hilos):
        time.sleep(0.2)
    listos = sum(1 for h in hilos if h.get_frame()[0])
    proc = psutil.Process() if psutil else None
    if proc:
        proc.cpu_percent(None)
        psutil.cpu_percent(None)
    cpu0 = time.process_time()
    muestras_cpu, muestras_sis, ram = [], [], []
    lat, fin_cam = [], {i: [] for i in range(n)}
    perdidos = ticks = 0
    ocupado = threading.Event()
    frames = {i: 0 for i in range(n)}
    ultimo = {i: hilos[i].last_frame_time for i in range(n)}
    parar = threading.Event()

    def contar():
        while not parar.is_set():
            for i, h in enumerate(hilos):
                if h.last_frame_time != ultimo[i]:
                    ultimo[i] = h.last_frame_time
                    frames[i] += 1
            time.sleep(0.01)
    threading.Thread(target=contar, daemon=True).start()

    def trabajo(i, frame):
        a = time.time()
        try:
            analizar(frame, sa, sb)
            b = time.time()
            lat.append(b - a)
            fin_cam[i].append(b)
        finally:
            ocupado.clear()

    idx, inicio, prox_cpu = -1, time.time(), time.time() + 1
    cpu_prev, t_prev = time.process_time(), time.time()
    while time.time() - inicio < seg:
        ticks += 1
        if ocupado.is_set():
            perdidos += 1
        else:
            idx = (idx + 1) % n
            ok, frame = hilos[idx].get_frame()
            if ok:
                ocupado.set()
                threading.Thread(target=trabajo, args=(idx, frame), daemon=True).start()
        if time.time() >= prox_cpu:
            if proc:
                muestras_cpu.append(proc.cpu_percent(None))
                muestras_sis.append(psutil.cpu_percent(None))
                ram.append(proc.memory_info().rss / 1e6)
            else:
                ahora, c = time.time(), time.process_time()
                muestras_cpu.append(100 * (c - cpu_prev) / max(ahora - t_prev, 1e-6))
                cpu_prev, t_prev = c, ahora
            prox_cpu += 1
        time.sleep(INTERVALO)
    dur = time.time() - inicio
    parar.set()
    for h in hilos:
        h.stop()
    intervalos = [np.diff(v) for v in fin_cam.values() if len(v) > 1]
    todos_int = np.concatenate(intervalos) if intervalos else np.array([])
    nc = os.cpu_count() or 1
    cpu_prog = float(np.mean(muestras_cpu)) if muestras_cpu else float("nan")
    return dict(
        n=n, listos=listos, dur=dur, analisis=len(lat), ticks=ticks, perdidos=perdidos,
        lat_med=float(np.mean(lat)) if lat else float("nan"), lat_p95=pct(lat, 95), lat_max=max(lat) if lat else float("nan"),
        int_med=float(np.mean(todos_int)) if len(todos_int) else float("nan"), int_p95=pct(todos_int, 95),
        fps=[frames[i] / dur for i in range(n)],
        cpu_prog=cpu_prog, cpu_prog_max=float(np.max(muestras_cpu)) if muestras_cpu else float("nan"),
        cpu_prog_norm=cpu_prog / nc,
        cpu_sis=float(np.mean(muestras_sis)) if muestras_sis else None,
        cpu_sis_max=float(np.max(muestras_sis)) if muestras_sis else None,
        ram=float(np.mean(ram)) if ram else None, videos=[os.path.basename(v) for v in vids])


def veredicto(r):
    if r["listos"] < r["n"]:
        return "FALLA: no todas las cámaras abrieron"
    if not r["analisis"]:
        return "FALLA: no hubo análisis"
    i = r["int_med"]
    if i <= 10:
        return "OK"
    return "LÍMITE" if i <= 15 else "NO CONFIRMA"


def f(x, d=1, u=""):
    return "n/d" if x is None or x != x else f"{x:.{d}f}{u}"


def informe(res, seg, terminado):
    nc = os.cpu_count()
    L = ["# Medición de rendimiento con varias cámaras", ""]
    L.append(f"- Fecha: {time.strftime('%Y-%m-%d %H:%M:%S')} · estado: {'terminado' if terminado else 'EN CURSO (parcial)'}")
    L.append(f"- Equipo: {platform.processor() or platform.machine()} · {nc} hilos lógicos · {platform.system()} {platform.release()}")
    L.append(f"- Software: Python {platform.python_version()}, onnxruntime {ort.__version__}, OpenCV {cv2.__version__}"
             + ("" if psutil else " · sin psutil: CPU del equipo no medido"))
    L.append(f"- Método: {seg:g} s por etapa; análisis con los 2 modelos cada {INTERVALO} s por turnos (1 hilo de ONNX), captura con el CameraThread real a la velocidad del video.")
    L.append("")
    L += ["## Resultados", "",
          "| Cámaras | CPU programa (% de 1 núcleo, media / máx) | CPU programa (% del equipo) | CPU equipo | Memoria | Análisis (media / p95 / máx) | Turnos perdidos | Cada cuánto se revisa cada cámara (media / p95) | Cuadros/s por cámara | Veredicto |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    for r in res:
        fps = f"{np.mean(r['fps']):.0f}" if r["fps"] else "n/d"
        sis = "n/d" if r["cpu_sis"] is None else f"{r['cpu_sis']:.0f} % (máx {r['cpu_sis_max']:.0f})"
        L.append(f"| {r['n']} | {f(r['cpu_prog'],0)} / {f(r['cpu_prog_max'],0)} | {f(r['cpu_prog_norm'],0,' %')} | {sis} | "
                 f"{f(r['ram'],0,' MB') if r['ram'] else 'n/d'} | {f(r['lat_med'],2,' s')} / {f(r['lat_p95'],2)} / {f(r['lat_max'],2)} | "
                 f"{r['perdidos']} de {r['ticks']} | {f(r['int_med'],1,' s')} / {f(r['int_p95'],1)} | {fps} | {veredicto(r)} |")
    L.append("")
    ok = [r["n"] for r in res if veredicto(r) == "OK"]
    L.append("## Conclusión")
    L.append("")
    if res:
        L.append(f"Con esta medición, el equipo sostiene **{max(ok) if ok else 0} cámara(s)** con la confirmación funcionando (cada cámara se revisa al menos cada 10 s)."
                 + (" Con más cámaras, la revisión de cada una se espacia demasiado." if ok and max(ok) < res[-1]["n"] else ""))
    L += ["", "## Cómo leerlo", "",
          "- Cada cámara se revisa cada 0,8 s x (número de cámaras), o más lento si el análisis dura más que 0,8 s. El fuego se confirma con 3 revisiones de las últimas 5 dentro de 30 s, y el humo con 2 de 5: por eso el criterio es: OK hasta 10 s entre revisiones, LÍMITE hasta 15 s, NO CONFIRMA sobre 15 s.",
          "- Turnos perdidos: veces que tocaba analizar y el análisis anterior no había terminado. Si son muchos, el equipo va al límite.",
          "- Cuadros/s: lo que entrega la captura de cada cámara; debería parecerse a los fps del video (25 a 30). Si cae, la captura se está atrasando.",
          "- No incluye la ventana gráfica ni el envío al backend, y los videos son archivos (una cámara IP real agrega decodificación de red). Mira a mano la fluidez de la ventana mientras corre el programa real.",
          "", "## Videos usados en la última etapa", ""]
    if res:
        L += [f"- {v}" for v in res[-1]["videos"]]
    return "\n".join(L) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--etapas", default="1,2,3,4")
    ap.add_argument("--seg", type=float, default=60)
    ap.add_argument("--videos", default=os.path.join(AQUI, "..", "..", "Videos de prueba"))
    ap.add_argument("--modelos", default=os.path.join(AQUI, "..", "..", "models"))
    ap.add_argument("--salida", default=time.strftime("informe_rendimiento_%Y%m%d_%H%M%S.md"))
    a = ap.parse_args()
    etapas = [int(x) for x in a.etapas.split(",") if x.strip()]
    sa, sb = sesiones(a.modelos)
    warm = np.zeros((480, 640, 3), np.uint8)
    for _ in range(3):
        analizar(warm, sa, sb)
    res = []
    print(f"Midiendo {etapas} cámaras, {a.seg:g} s cada una. Informe: {a.salida}")
    try:
        for n in etapas:
            print(f"  etapa con {n} cámara(s)…", flush=True)
            r = etapa(n, a.videos, sa, sb, a.seg)
            res.append(r)
            print(f"    CPU programa {f(r['cpu_prog'],0)} %, revisión cada {f(r['int_med'],1)} s, {veredicto(r)}", flush=True)
            open(a.salida, "w", encoding="utf-8").write(informe(res, a.seg, terminado=(n == etapas[-1])))
    except KeyboardInterrupt:
        print("Cortado por el usuario; el informe queda parcial.")
        open(a.salida, "w", encoding="utf-8").write(informe(res, a.seg, terminado=False))
    print("Listo:", os.path.abspath(a.salida))


if __name__ == "__main__":
    main()
