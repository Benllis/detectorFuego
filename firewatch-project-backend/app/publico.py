"""Datos públicos de FireWatch (sin sesión) y la página web del mapa público.

Qué sale: solo focos que un operador CONFIRMÓ como incendio (tipo, lugar, coordenadas, hora de confirmación),
los focos de calor de la NASA (FIRMS) y el flujo de tráfico de TomTom. NO sale la foto, la cámara, el operador,
los motivos de descarte ni nada de alertas pendientes o descartadas.

El backend hace de pasarela para FIRMS y TomTom: sus claves viven en el .env del servidor (FIRMS_MAP_KEY y
TOMTOM_KEY) y nunca llegan al navegador. Las respuestas se guardan en memoria unos minutos y cada IP tiene un
tope de peticiones, para no agotar la cuota gratuita de esos servicios.

La página (carpeta web/publico del proyecto web) se sirve en /mapa. Todo es de solo lectura.
"""
import csv
import io
import json
import math
import os
import threading
import time
import urllib.request
from pathlib import Path
from typing import Callable, Optional

from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.responses import JSONResponse, Response
from fastapi.staticfiles import StaticFiles

from . import reportes

HORAS_MAX = 168          # una semana
HORAS_POR_DEFECTO = 48
CACHE_FOCOS_S = 10
CACHE_FIRMS_S = 30 * 60
CACHE_TRAFICO_S = 5 * 60
FIRMS_BASE = "https://firms.modaps.eosdis.nasa.gov/api/area/csv"
FIRMS_FUENTES = ("VIIRS_NOAA20_NRT", "VIIRS_SNPP_NRT", "VIIRS_NOAA21_NRT")
CHILE_BBOX = "-76,-56,-66,-17"   # oeste,sur,este,norte
TOMTOM_FLUJO = "https://api.tomtom.com/traffic/map/4/tile/flow/relative"   # .png (raster) y .pbf (vectorial)
CORS = {"Access-Control-Allow-Origin": "*"}


def http_get(url: str, timeout: float = 25) -> bytes:
    """Una sola función para salir a internet (así las pruebas la reemplazan sin red)."""
    req = urllib.request.Request(url, headers={"User-Agent": "FireWatch-Publico/1.0 (proyecto academico)"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def filas_firms(texto: str, satelite: str) -> list[list]:
    """CSV de FIRMS -> [lat, lon, confianza, frp, 'YYYY-MM-DD', 'HHMM', satelite]. Confianza l/n/h."""
    lineas = texto.strip().splitlines()
    if not lineas or "latitude" not in lineas[0]:  # con una clave inválida FIRMS responde 200 con texto plano
        raise PermissionError("FIRMS no devolvió datos: " + texto.strip()[:100])
    out = []
    for r in csv.DictReader(io.StringIO(texto)):
        try:
            conf = (r.get("confidence") or "n").strip().lower()
            if conf not in ("l", "n", "h"):
                conf = "h" if float(conf) >= 80 else "n" if float(conf) >= 30 else "l"
            out.append([round(float(r["latitude"]), 4), round(float(r["longitude"]), 4), conf,
                        round(float(r.get("frp") or 0), 1), r["acq_date"], str(r["acq_time"]).zfill(4), satelite])
        except (KeyError, ValueError):
            continue
    return out


def _km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    return math.hypot((lat1 - lat2) * 111.32, (lon1 - lon2) * 111.32 * math.cos(math.radians(lat1)))


def cargar_bomberos(carpeta: Path) -> Optional[dict]:
    """Copia local del SIG Bomberos (stations.json y hydrants.json de firewatch-project-mapa/data/bomberos).
    Devuelve None si no está descargada. Solo se usan compañías (no las sedes de cuerpo) y grifos con coordenadas."""
    try:
        st = json.loads((carpeta / "stations.json").read_text(encoding="utf-8"))
        hy = json.loads((carpeta / "hydrants.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    cols = hy.get("campos") or []
    try:
        i_lat, i_lon = cols.index("lat"), cols.index("lon")
    except ValueError:
        return None
    comp = [{"nombre": x["name"], "cuerpo": (x.get("extra") or {}).get("nombreCuerpo") or x.get("operator") or "",
             "tel": x.get("phone") or "", "lat": x["lat"], "lon": x["lon"]}
            for x in st.get("items", []) if x.get("kind") == "compania" and x.get("lat") is not None]
    gri = [(g[i_lat], g[i_lon]) for g in hy.get("items", []) if g[i_lat] is not None and g[i_lon] is not None]
    return {"companias": comp, "grifos": gri, "fuente": st.get("fuente", "SIG Bomberos de Chile"),
            "descargado": (st.get("descargado") or "")[:10], "anio_grifos": hy.get("anio")}


def cercanias(datos: dict, lat: float, lon: float, n_comp: int = 3, radio_grifos_km: float = 1.5, max_grifos: int = 40) -> dict:
    comp = sorted(({**c, "dist": round(_km(lat, lon, c["lat"], c["lon"]), 3)} for c in datos["companias"]),
                  key=lambda c: c["dist"])[:n_comp]
    dlat = radio_grifos_km / 111.32
    dlon = radio_grifos_km / (111.32 * max(math.cos(math.radians(lat)), 0.01))
    gri = []
    for glat, glon in datos["grifos"]:
        if abs(glat - lat) <= dlat and abs(glon - lon) <= dlon:
            d = _km(lat, lon, glat, glon)
            if d <= radio_grifos_km:
                gri.append({"lat": glat, "lon": glon, "dist": round(d, 3)})
    gri.sort(key=lambda g: g["dist"])
    return {"estaciones": comp, "grifos_total": len(gri), "grifos": gri[:max_grifos],
            "fuente": datos["fuente"], "descargado": datos["descargado"], "anio_grifos": datos["anio_grifos"]}


def en_vista(datos: dict, o: float, s: float, e: float, n: float, con_grifos: bool,
             max_comp: int = 400, max_grifos: int = 3000) -> dict:
    """Compañías (y, si la vista es pequeña, grifos) dentro de un rectángulo [oeste, sur, este, norte]."""
    comp = [{k: c[k] for k in ("nombre", "cuerpo", "tel", "lat", "lon")} for c in datos["companias"]
            if s <= c["lat"] <= n and o <= c["lon"] <= e][:max_comp]
    gri = []
    if con_grifos:
        gri = [[g[0], g[1]] for g in datos["grifos"] if s <= g[0] <= n and o <= g[1] <= e][:max_grifos]
    return {"estaciones": comp, "grifos": gri, "grifos_incluidos": con_grifos}


def registrar(app: FastAPI, get_con: Callable, ip_cliente: Callable[[Request], str],
              web_dir: Optional[str] = None) -> None:
    cache_focos: dict[int, tuple[float, dict]] = {}
    cache_firms: dict[str, tuple[float, dict]] = {}
    cache_tiles: dict[tuple, tuple[float, bytes]] = {}
    lock = threading.Lock()
    limite_tiles = reportes.LimiteEnvios(int(os.environ.get("FIREWATCH_TILES_POR_MIN", "900")), 60, 20000)
    limite_firms = reportes.LimiteEnvios(30, 60, 600)

    # ── focos confirmados por un operador ─────────────────────────────
    @app.get("/publico/focos")
    def focos_publicos(horas: int = Query(HORAS_POR_DEFECTO, ge=1, le=HORAS_MAX), con=Depends(get_con)):
        ahora = time.time()
        hit = cache_focos.get(horas)
        if hit and ahora - hit[0] < CACHE_FOCOS_S:
            cuerpo = hit[1]
        else:
            desde = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(ahora - horas * 3600))
            filas = con.execute(
                "SELECT id_alerta, tipo, ubicacion, lat, lon, fecha_resolucion FROM alertas "
                "WHERE estado = 'CONFIRMADA' AND lat IS NOT NULL AND lon IS NOT NULL AND fecha_resolucion >= ? "
                "ORDER BY fecha_resolucion DESC LIMIT 500", (desde,)).fetchall()
            items = [{"id": f["id_alerta"], "tipo": f["tipo"], "lugar": f["ubicacion"] or "",
                      "gps": [f["lat"], f["lon"]], "confirmada": f["fecha_resolucion"]} for f in filas]
            cuerpo = {"horas": horas, "total": len(items), "items": items}
            cache_focos[horas] = (ahora, cuerpo)
        return JSONResponse(cuerpo, headers={**CORS, "Cache-Control": "public, max-age=10"})

    # ── focos de calor satelitales (NASA FIRMS) ───────────────────────
    @app.get("/publico/firms")
    def firms_publico(request: Request):
        ahora = time.time()
        if limite_firms.intentar(ip_cliente(request), ahora) is not None:
            raise HTTPException(429, "demasiadas consultas; espera un minuto")
        clave = os.environ.get("FIRMS_MAP_KEY", "").strip()
        if not clave:
            raise HTTPException(503, "los focos de la NASA no están configurados en este servidor")
        with lock:
            hit = cache_firms.get("chile")
        if hit and ahora - hit[0] < CACHE_FIRMS_S:
            return JSONResponse(hit[1], headers=CORS)
        puntos, errores = [], []
        for fuente in FIRMS_FUENTES:
            try:
                txt = http_get(f"{FIRMS_BASE}/{clave}/{fuente}/{CHILE_BBOX}/1").decode("utf-8", "replace")
                puntos += filas_firms(txt, fuente.split("_")[1])
            except Exception as e:  # noqa: BLE001 — una fuente caída no tumba a las demás
                errores.append(f"{fuente}: {str(e)[:80]}")
        if not puntos and errores:
            if hit:  # se prefiere un dato viejo a no mostrar nada
                return JSONResponse({**hit[1], "viejo": True}, headers=CORS)
            raise HTTPException(502, "la NASA no respondió: " + "; ".join(errores))
        vistos, unicos = set(), []
        for p in puntos:
            k = (p[0], p[1], p[4], p[5])
            if k not in vistos:
                vistos.add(k); unicos.append(p)
        cuerpo = {"generado": time.strftime("%Y-%m-%d %H:%M:%S"), "total": len(unicos), "campos":
                  ["lat", "lon", "confianza", "frp", "fecha", "hora_utc", "satelite"], "items": unicos}
        with lock:
            cache_firms["chile"] = (ahora, cuerpo)
        return JSONResponse(cuerpo, headers={**CORS, "Cache-Control": "public, max-age=300"})

    # ── tráfico en vivo (TomTom), como tiles de imagen ────────────────
    @app.get("/publico/trafico/{z}/{x}/{y}.png")
    def trafico(z: int, x: int, y: int, request: Request):
        if not (6 <= z <= 17 and 0 <= x < 2 ** z and 0 <= y < 2 ** z):
            raise HTTPException(404, "tile fuera de rango")
        ahora = time.time()
        if limite_tiles.intentar(ip_cliente(request), ahora) is not None:
            raise HTTPException(429, "demasiadas peticiones de tráfico")
        clave = os.environ.get("TOMTOM_KEY", "").strip()
        if not clave:
            raise HTTPException(503, "el tráfico no está configurado en este servidor")
        hit = cache_tiles.get((z, x, y))
        if hit and ahora - hit[0] < CACHE_TRAFICO_S:
            cuerpo = hit[1]
        else:
            try:
                cuerpo = http_get(f"{TOMTOM_FLUJO}/{z}/{x}/{y}.png?key={clave}&thickness=8")
            except Exception:  # noqa: BLE001 — no se devuelve el error de TomTom: podría traer la URL con la clave
                raise HTTPException(502, "TomTom no respondió")
            with lock:
                if len(cache_tiles) > 1500:
                    cache_tiles.clear()
                cache_tiles[(z, x, y)] = (ahora, cuerpo)
        return Response(cuerpo, media_type="image/png", headers={**CORS, "Cache-Control": "public, max-age=300"})

    # ── estaciones y grifos cercanos a un foco (copia local del SIG Bomberos) ──
    carpeta_bomberos = Path(os.environ.get("FIREWATCH_BOMBEROS", "")
                            or Path(__file__).resolve().parents[2] / "firewatch-project-mapa" / "data" / "bomberos")
    bomberos: dict = {}
    limite_cerca = reportes.LimiteEnvios(60, 60, 5000)

    def datos_bomberos() -> Optional[dict]:
        with lock:
            if "d" not in bomberos:
                bomberos["d"] = cargar_bomberos(carpeta_bomberos)   # una sola vez; None si no está descargada
            return bomberos["d"]

    @app.get("/publico/cerca")
    def cerca(request: Request, lat: float = Query(..., ge=-60, le=-15), lon: float = Query(..., ge=-80, le=-60)):
        if limite_cerca.intentar(ip_cliente(request), time.time()) is not None:
            raise HTTPException(429, "demasiadas consultas; espera un minuto")
        d = datos_bomberos()
        if d is None:
            raise HTTPException(503, "la copia local de bomberos no está disponible en este servidor")
        return JSONResponse(cercanias(d, lat, lon), headers={**CORS, "Cache-Control": "public, max-age=300"})

    limite_vista = reportes.LimiteEnvios(240, 60, 5000)

    @app.get("/publico/bomberos")
    def bomberos_en_vista(request: Request, o: float = Query(..., ge=-85, le=-60), s: float = Query(..., ge=-60, le=-15),
                          e: float = Query(..., ge=-85, le=-60), n: float = Query(..., ge=-60, le=-15)):
        """Compañías en la vista del mapa; los grifos solo si la vista es pequeña (unos 9 km de ancho o menos)."""
        if limite_vista.intentar(ip_cliente(request), time.time()) is not None:
            raise HTTPException(429, "demasiadas consultas; espera un minuto")
        d = datos_bomberos()
        if d is None:
            raise HTTPException(503, "la copia local de bomberos no está disponible en este servidor")
        if e <= o or n <= s or e - o > 8 or n - s > 8:
            raise HTTPException(400, "vista inválida")
        return JSONResponse(en_vista(d, o, s, e, n, (e - o) <= 0.1 and (n - s) <= 0.1),
                            headers={**CORS, "Cache-Control": "public, max-age=120"})

    # ── tráfico vectorial (trae el tipo de vía y el nivel de cada tramo) ──
    cache_vtiles: dict[tuple, tuple[float, bytes]] = {}

    @app.get("/publico/trafico-v/{z}/{x}/{y}.pbf")
    def trafico_vectorial(z: int, x: int, y: int, request: Request):
        if not (6 <= z <= 14 and 0 <= x < 2 ** z and 0 <= y < 2 ** z):
            raise HTTPException(404, "tile fuera de rango")
        ahora = time.time()
        if limite_tiles.intentar(ip_cliente(request), ahora) is not None:
            raise HTTPException(429, "demasiadas peticiones de tráfico")
        clave = os.environ.get("TOMTOM_KEY", "").strip()
        if not clave:
            raise HTTPException(503, "el tráfico no está configurado en este servidor")
        hit = cache_vtiles.get((z, x, y))
        if hit and ahora - hit[0] < CACHE_TRAFICO_S:
            cuerpo = hit[1]
        else:
            try:
                cuerpo = http_get(f"{TOMTOM_FLUJO}/{z}/{x}/{y}.pbf?key={clave}")
            except Exception:  # noqa: BLE001
                raise HTTPException(502, "TomTom no respondió")
            with lock:
                if len(cache_vtiles) > 1500:
                    cache_vtiles.clear()
                cache_vtiles[(z, x, y)] = (ahora, cuerpo)
        extra = {**CORS, "Cache-Control": "public, max-age=300"}
        if cuerpo[:2] == b"\x1f\x8b":     # TomTom a veces entrega el tile ya comprimido
            extra["Content-Encoding"] = "gzip"
        return Response(cuerpo, media_type="application/x-protobuf", headers=extra)

    @app.get("/publico/estado")
    def estado_publico():
        """Qué capas están disponibles en este servidor (para que la página no pida lo que no hay)."""
        return JSONResponse({"firms": bool(os.environ.get("FIRMS_MAP_KEY", "").strip()),
                             "trafico": bool(os.environ.get("TOMTOM_KEY", "").strip()),
                             "cerca": datos_bomberos() is not None}, headers=CORS)

    # ── la página ─────────────────────────────────────────────────────
    raiz = Path(__file__).resolve().parents[2]
    carpeta = Path(web_dir or os.environ.get("FIREWATCH_WEB", "") or raiz / "FireMap")
    if not (carpeta / "index.html").is_file():          # compatibilidad: la primera versión vivía en firewatch-project-web
        carpeta = raiz / "firewatch-project-web" / "web" / "publico"
    if carpeta.is_dir():
        app.mount("/mapa", StaticFiles(directory=str(carpeta), html=True), name="mapa-publico")
