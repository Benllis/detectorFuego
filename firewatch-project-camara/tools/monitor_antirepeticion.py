"""
FireWatch · Monitor de anti-repetición de alertas.

Mientras la cámara corre (por ejemplo con Fuego1.mp4), este programa consulta cada pocos segundos la lista de
alertas del backend y, al terminar el tiempo (por defecto 10 min), deja un informe .md con:
  · cuántas alertas llegaron, por cámara y tipo, y la hora de cada una;
  · el tiempo entre alertas consecutivas;
  · si se cumplieron las reglas de la cámara: solo se reenvía si SUBE de nivel (humo -> fuego -> crítico)
    o si pasó el enfriamiento del mismo nivel; un nivel inferior tras uno superior no se envía.

El .md se reescribe en cada consulta: puedes abrirlo (o mandármelo) en cualquier momento, aunque cortes con Ctrl+C.

Uso (desde firewatch-project-camara, con el .venv-camara activo y el backend + la cámara ya corriendo):
  python tools\\monitor_antirepeticion.py
  opciones: --minutos 10   --cada 5   --api https://IP:8100   --ca C:\\ruta\\cert.pem   --camara cam_1
            --salida informe.md   --cooldown-critical 600
Usuario y clave: variables FIREWATCH_USER y FIREWATCH_PASS; si faltan, los pide (la clave no se ve ni se guarda).
Empieza a contar desde el momento en que lo lanzas: las alertas anteriores se ignoran. Lánzalo ANTES de
iniciar la cámara, o justo al iniciarla.
"""
import argparse
import getpass
import os
import sys
import time

PRIO = {"SMOKE": 1, "FIRE": 2, "CRITICAL": 3}
RESET_INCIDENTE = 180  # s sin ver nada: la cámara da por terminado el incendio


def revisar(alertas, cooldown):
    """alertas: lista de dicts con camara_id, tipo, timestamp (epoch). Devuelve filas con su veredicto.
    Veredicto: OK / VIOLACION / NUEVO_INCIDENTE (posible: pasó el tiempo de reinicio, no se puede probar mal)."""
    filas, ultimo = [], {}
    for a in sorted(alertas, key=lambda x: x["timestamp"]):
        cam, tipo, t = a["camara_id"], a["tipo"], a["timestamp"]
        prev = ultimo.get(cam)
        fila = dict(a, delta=None, veredicto="OK", motivo="primera alerta de la cámara")
        if prev:
            d = t - prev["timestamp"]
            fila["delta"] = d
            p0, p1 = PRIO.get(prev["tipo"], 0), PRIO.get(tipo, 0)
            if p1 > p0:
                fila["motivo"] = f"sube de nivel ({prev['tipo']} -> {tipo})"
            elif p1 == p0:
                cd = cooldown.get(tipo, 600)
                if d >= cd:
                    fila["motivo"] = f"mismo nivel tras el enfriamiento ({int(cd)} s)"
                else:
                    fila["veredicto"] = "VIOLACION"
                    fila["motivo"] = f"mismo nivel a los {d:.0f} s; el enfriamiento es {int(cd)} s"
            else:
                if d >= RESET_INCIDENTE:
                    fila["veredicto"] = "NUEVO_INCIDENTE"
                    fila["motivo"] = (f"nivel menor ({prev['tipo']} -> {tipo}) tras {d:.0f} s: posible incidente nuevo "
                                      f"(pasaron más de {RESET_INCIDENTE} s)")
                else:
                    fila["veredicto"] = "VIOLACION"
                    fila["motivo"] = f"nivel menor ({prev['tipo']} -> {tipo}) a los {d:.0f} s, sin pasar {RESET_INCIDENTE} s"
        ultimo[cam] = a
        filas.append(fila)
    return filas


def hora(t):
    return time.strftime("%H:%M:%S", time.localtime(t))


def informe(filas, inicio, fin, api, cooldown, terminado, camara):
    viol = [f for f in filas if f["veredicto"] == "VIOLACION"]
    nuevos = [f for f in filas if f["veredicto"] == "NUEVO_INCIDENTE"]
    dur = fin - inicio
    L = ["# Informe de anti-repetición de alertas", ""]
    L.append(f"- Estado: {'terminado' if terminado else 'EN CURSO (parcial)'}")
    L.append(f"- Ventana: {time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(inicio))} a "
             f"{time.strftime('%H:%M:%S', time.localtime(fin))} ({dur/60:.1f} min)")
    L.append(f"- Backend: {api}" + (f" · solo la cámara {camara}" if camara else ""))
    L.append(f"- Enfriamientos usados: humo {int(cooldown['SMOKE'])} s, fuego {int(cooldown['FIRE'])} s, "
             f"crítico {int(cooldown['CRITICAL'])} s; un incendio se da por terminado tras {RESET_INCIDENTE} s sin detecciones")
    L.append("")
    L.append("## Resultado")
    L.append("")
    if not filas:
        L.append("No llegó ninguna alerta en la ventana. Si la cámara estaba corriendo con un video con fuego, revisa su "
                 "panel (Backend: conectado) y que la clave de la cámara sea la correcta.")
    elif viol:
        L.append(f"**REVISAR: {len(viol)} alerta(s) repetida(s) que no debieron enviarse** de {len(filas)} recibidas.")
    else:
        L.append(f"**CUMPLE: las {len(filas)} alertas recibidas respetan las reglas** (sin repeticiones dentro del enfriamiento "
                 "ni niveles menores tras uno mayor)." + (f" Hay {len(nuevos)} que podrían ser un incidente nuevo." if nuevos else ""))
    L.append("")
    cont = {}
    for f in filas:
        cont.setdefault(f["camara_id"], {}).setdefault(f["tipo"], 0)
        cont[f["camara_id"]][f["tipo"]] += 1
    if cont:
        L += ["## Conteo por cámara", "", "| Cámara | SMOKE | FIRE | CRITICAL | Otras | Total |", "|---|---|---|---|---|---|"]
        for cam, c in sorted(cont.items()):
            otras = sum(v for k, v in c.items() if k not in PRIO)
            L.append(f"| {cam} | {c.get('SMOKE',0)} | {c.get('FIRE',0)} | {c.get('CRITICAL',0)} | {otras} | {sum(c.values())} |")
        L.append("")
        L += ["## Alertas en orden", "", "| Hora | Cámara | Tipo | Desde la anterior | Veredicto | Motivo |", "|---|---|---|---|---|---|"]
        for f in filas:
            d = "-" if f["delta"] is None else f"{f['delta']:.0f} s"
            L.append(f"| {hora(f['timestamp'])} | {f['camara_id']} | {f['tipo']} | {d} | {f['veredicto']} | {f['motivo']} |")
        L.append("")
    L += ["## Cómo leerlo", "",
          "- OK: la alerta sube de nivel o pasó el enfriamiento de su nivel.",
          "- VIOLACION: llegó una alerta del mismo nivel antes del enfriamiento, o de nivel menor sin que pasaran 180 s. Es un defecto a corregir.",
          "- NUEVO_INCIDENTE: nivel menor después de 180 s o más; la cámara pudo dar por terminado el incendio y empezar otro. No es defecto.",
          "- Si reinicias la cámara durante la medición, su memoria de alertas se borra y puede enviar de nuevo de inmediato: no lo cuentes como defecto.",
          "- Este informe solo ve las alertas que llegaron al backend; no mide las que la cámara decidió no enviar.", ""]
    return "\n".join(L)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--minutos", type=float, default=10)
    ap.add_argument("--cada", type=float, default=5)
    ap.add_argument("--api", default=os.environ.get("FIREWATCH_API_URL") or os.environ.get("FIREWATCH_API") or "http://localhost:8100")
    ap.add_argument("--ca", default=os.environ.get("FIREWATCH_CA_BUNDLE", ""))
    ap.add_argument("--camara", default="")
    ap.add_argument("--salida", default="")
    ap.add_argument("--cooldown-smoke", type=float, default=600)
    ap.add_argument("--cooldown-fire", type=float, default=300)
    ap.add_argument("--cooldown-critical", type=float, default=float(os.environ.get("FIREWATCH_COOLDOWN_CRITICAL", "600")))
    a = ap.parse_args()
    import requests
    api = a.api.rstrip("/")
    verify = a.ca if a.ca else True
    user = os.environ.get("FIREWATCH_USER") or input("Usuario (admin u operador): ").strip()
    pw = os.environ.get("FIREWATCH_PASS") or getpass.getpass("Clave: ")
    r = requests.post(api + "/login", json={"username": user, "password": pw}, timeout=15, verify=verify)
    if r.status_code != 200:
        sys.exit(f"No se pudo iniciar sesión ({r.status_code}): {r.text[:200]}")
    H = {"Authorization": "Bearer " + r.json()["token"]}
    cooldown = {"SMOKE": a.cooldown_smoke, "FIRE": a.cooldown_fire, "CRITICAL": a.cooldown_critical}
    inicio = time.time()
    salida = a.salida or time.strftime("informe_antirepeticion_%Y%m%d_%H%M%S.md")
    print(f"Monitoreando {a.minutos:g} min en {api}. Informe: {salida} (se actualiza solo; Ctrl+C para cortar).")
    vistas = {}
    fallos = 0
    try:
        while True:
            try:
                params = {"limit": 200}
                if a.camara:
                    params["camara_id"] = a.camara
                rr = requests.get(api + "/alertas", params=params, headers=H, timeout=15, verify=verify)
                rr.raise_for_status()
                for it in rr.json()["items"]:
                    if it.get("timestamp", 0) >= inicio - 5:
                        vistas[it["id_alerta"]] = it
                fallos = 0
            except Exception as e:  # noqa: BLE001
                fallos += 1
                print(f"  consulta fallida ({fallos}): {e}")
            ahora = time.time()
            terminado = ahora - inicio >= a.minutos * 60
            filas = revisar(list(vistas.values()), cooldown)
            with open(salida, "w", encoding="utf-8") as f:
                f.write(informe(filas, inicio, ahora, api, cooldown, terminado, a.camara))
            print(f"  {hora(ahora)} · {len(filas)} alerta(s) · {sum(1 for x in filas if x['veredicto']=='VIOLACION')} repetida(s)", flush=True)
            if terminado:
                break
            time.sleep(a.cada)
    except KeyboardInterrupt:
        print("Cortado por el usuario; el informe queda parcial.")
    print("Listo:", os.path.abspath(salida))


if __name__ == "__main__":
    main()
