"""Ciudadanos registrados (app móvil): registro con verificación automática del carnet y reportes con foto.

- POST /registro                 público (límite por IP). Multipart: `metadata` (JSON) + `frente` + `dorso` (JPG).
                                 Las fotos del carnet se leen en memoria y se descartan: nunca se escriben en disco.
                                 De la persona queda: nombre de usuario, correo, RUT enmascarado y un HMAC del RUT
                                 (para impedir dos cuentas con el mismo RUT).
- POST /ciudadano/reporte        rol CIUDADANO. Foto + tipo (fuego/humo) + ubicación GPS. Entra como una alerta
                                 PENDIENTE (camara_id "CIUDADANO") y la resuelve un operador en el programa de escritorio,
                                 igual que las de las cámaras. No hay modelo de IA en este camino.
- GET  /ciudadano/mis-reportes   estado de sus propios reportes (sin motivos internos).
- GET  /ciudadano/yo             datos de su cuenta.

El rol CIUDADANO inicia sesión con POST /login como cualquiera, pero main.py le cierra alertas, cámaras y reportes.
"""
import json
import os
import re
import secrets
import time
from pathlib import Path
from typing import Literal, Optional

from fastapi import Depends, FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, ValidationError, field_validator

from . import carnet, reportes, security

MAX_FOTO_CARNET = 3 * 1024 * 1024
MAX_FOTO_REPORTE = 3 * 1024 * 1024
NOMBRE_RE = re.compile(r"^[A-Za-zÁÉÍÓÚÜÑáéíóúüñ0-9][A-Za-zÁÉÍÓÚÜÑáéíóúüñ0-9 ._-]{1,38}[A-Za-zÁÉÍÓÚÜÑáéíóúüñ0-9]$")
CORREO_RE = re.compile(r"^[^@\s]{1,64}@[^@\s]{1,120}\.[^@\s]{2,20}$")
CHILE = (-57.0, -17.0, -76.0, -66.0)   # sur, norte, oeste, este (con margen)


class RegistroIn(BaseModel):
    nombre: str = Field(min_length=3, max_length=40)
    correo: str = Field(max_length=190)
    rut: str = Field(min_length=7, max_length=15)
    password: str = Field(min_length=8, max_length=128)

    @field_validator("nombre")
    @classmethod
    def _nombre(cls, v: str) -> str:
        v = re.sub(r"\s+", " ", reportes.limpiar(v))
        if not NOMBRE_RE.match(v):
            raise ValueError("usa solo letras, números, espacios, punto, guion o guion bajo")
        return v

    @field_validator("correo")
    @classmethod
    def _correo(cls, v: str) -> str:
        v = reportes.limpiar(v).lower()
        if not CORREO_RE.match(v):
            raise ValueError("el correo no es válido")
        return v


class ReporteCiudadanoIn(BaseModel):
    tipo: Literal["FIRE", "SMOKE"]
    gps: list[float] = Field(min_length=2, max_length=2)

    @field_validator("gps")
    @classmethod
    def _gps(cls, v: list[float]) -> list[float]:
        lat, lon = v
        if not (CHILE[0] <= lat <= CHILE[1] and CHILE[2] <= lon <= CHILE[3]):
            raise ValueError("la ubicación está fuera de Chile")
        return v


def _secreto(carpeta: Path) -> bytes:
    """Secreto para el HMAC del RUT: FIREWATCH_PEPPER, o un archivo generado una vez junto a la base de datos."""
    env = os.environ.get("FIREWATCH_PEPPER", "").strip()
    if env:
        return env.encode("utf-8")
    ruta = carpeta / "pepper.key"
    if not ruta.is_file():
        carpeta.mkdir(parents=True, exist_ok=True)
        ruta.write_text(secrets.token_hex(32), encoding="ascii")
    return ruta.read_text(encoding="ascii").strip().encode("ascii")


async def _leer_jpg(arch: Optional[UploadFile], maximo: int, nombre: str) -> bytes:
    if arch is None:
        raise HTTPException(422, f"falta la foto: {nombre}")
    datos = await arch.read(maximo + 1)
    if len(datos) > maximo:
        raise HTTPException(413, f"la foto ({nombre}) supera {maximo // (1024 * 1024)} MB")
    if not datos.startswith(b"\xff\xd8\xff"):
        raise HTTPException(422, f"la foto ({nombre}) debe ser un JPG")
    return datos


def registrar(app: FastAPI, get_con, ip_cliente, usuario_actual, uploads: Path) -> None:
    secreto = _secreto(uploads.parent)
    limite_registro = reportes.LimiteEnvios(int(os.environ.get("FIREWATCH_REGISTRO_MAX", "8")), 3600, 200)
    limite_reporte = reportes.LimiteEnvios(int(os.environ.get("FIREWATCH_CIUDADANO_MAX", "5")), 600, 300)
    carpeta = uploads / "ciudadanos"

    def ciudadano(u=Depends(usuario_actual)):
        if u["rol"] != "CIUDADANO":
            raise HTTPException(403, "esta acción es solo para cuentas de ciudadano")
        return u

    @app.post("/registro", status_code=201)
    async def registro(request: Request, metadata: str = Form(...), frente: UploadFile = File(None),
                       dorso: UploadFile = File(None), con=Depends(get_con)):
        espera = limite_registro.intentar(ip_cliente(request), security.now())
        if espera is not None:
            raise HTTPException(429, f"demasiados intentos de registro; prueba de nuevo en {espera} s",
                                headers={"Retry-After": str(espera)})
        try:
            datos = RegistroIn.model_validate(json.loads(metadata))
        except (json.JSONDecodeError, ValidationError) as e:
            if isinstance(e, ValidationError):
                err = e.errors()[0]
                raise HTTPException(422, f"dato inválido ({'.'.join(str(x) for x in err['loc'])}): "
                                         f"{str(err['msg']).removeprefix('Value error, ')}")
            raise HTTPException(422, "metadata inválida")
        plano = carnet.normalizar_rut(datos.rut)
        if not plano:
            raise HTTPException(422, "El RUT no es válido: revisa los números y el dígito verificador.")
        # se comprueba antes del OCR (que es lo caro) que no esté ya registrado
        if con.execute("SELECT 1 FROM usuarios WHERE lower(username) = lower(?)", (datos.nombre,)).fetchone():
            raise HTTPException(409, "ese nombre ya está en uso: agrega un apellido o un número")
        rut_h = carnet.hash_rut(plano, secreto)
        if con.execute("SELECT 1 FROM ciudadanos WHERE rut_hash = ?", (rut_h,)).fetchone():
            raise HTTPException(409, "ese RUT ya tiene una cuenta")
        if con.execute("SELECT 1 FROM ciudadanos WHERE correo = ?", (datos.correo,)).fetchone():
            raise HTTPException(409, "ese correo ya tiene una cuenta")
        f = await _leer_jpg(frente, MAX_FOTO_CARNET, "frente del carnet")
        d = await _leer_jpg(dorso, MAX_FOTO_CARNET, "dorso del carnet")
        flexible = os.environ.get("FIREWATCH_CARNET_MODO", "").strip().lower() == "flexible"
        try:
            res = await run_in_threadpool(carnet.verificar, datos.rut, f, d, flexible)
        except carnet.CarnetNoDisponible:
            raise HTTPException(503, "la verificación del carnet no está disponible en este servidor")
        del f, d     # las fotos solo existieron en memoria
        if not res.ok:
            raise HTTPException(422, res.motivo)
        cur = con.execute("INSERT INTO usuarios (username, password_hash, nombre_completo, rol) VALUES (?,?,?,?)",
                          (datos.nombre, security.hash_password(datos.password), datos.nombre, "CIUDADANO"))
        con.execute("INSERT INTO ciudadanos (usuario_id, correo, rut_mascara, rut_hash, verificado) VALUES (?,?,?,?,?)",
                    (cur.lastrowid, datos.correo, carnet.enmascarar_rut(plano), rut_h, security.now()))
        con.commit()
        return {"ok": True, "username": datos.nombre}

    # la app móvil compilada (npm run build) también se puede abrir en el navegador del teléfono: /app/ (mismo origen y HTTPS que la API)
    web = Path(os.environ.get("FIREWATCH_APP", "") or Path(__file__).resolve().parents[2] / "firewatch-project-movil" / "dist")
    if (web / "index.html").is_file():
        app.mount("/app", StaticFiles(directory=str(web), html=True), name="app-movil")

    @app.get("/ciudadano/yo")
    def yo(con=Depends(get_con), u=Depends(ciudadano)):
        r = con.execute("SELECT c.correo, c.rut_mascara FROM ciudadanos c JOIN usuarios x ON x.id = c.usuario_id "
                        "WHERE x.username = ?", (u["username"],)).fetchone()
        return {"username": u["username"], "correo": r["correo"] if r else None, "rut": r["rut_mascara"] if r else None}

    @app.post("/ciudadano/reporte", status_code=201)
    async def reporte(request: Request, metadata: str = Form(...), imagen: UploadFile = File(None),
                      con=Depends(get_con), u=Depends(ciudadano)):
        try:
            rep = ReporteCiudadanoIn.model_validate(json.loads(metadata))
        except (json.JSONDecodeError, ValidationError) as e:
            if isinstance(e, ValidationError):
                err = e.errors()[0]
                raise HTTPException(422, f"dato inválido ({'.'.join(str(x) for x in err['loc'])}): "
                                         f"{str(err['msg']).removeprefix('Value error, ')}")
            raise HTTPException(422, "metadata inválida")
        datos = await _leer_jpg(imagen, MAX_FOTO_REPORTE, "foto del incendio")
        espera = limite_reporte.intentar(u["username"], security.now())
        if espera is not None:
            raise HTTPException(429, f"enviaste varios reportes seguidos; espera {espera} s",
                                headers={"Retry-After": str(espera)})
        id_alerta = "ciu_" + secrets.token_hex(6)
        carpeta.mkdir(parents=True, exist_ok=True)
        ruta = carpeta / f"{id_alerta}.jpg"
        ruta.write_bytes(datos)
        ahora = time.time()
        uid = con.execute("SELECT id FROM usuarios WHERE username = ?", (u["username"],)).fetchone()["id"]
        con.execute(
            "INSERT INTO alertas (id_alerta, camara_id, camara_nombre, ubicacion, lat, lon, tipo, timestamp, fecha_hora, "
            "fuego_detectado, humo_detectado, confianza, imagen_path, recibida) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (id_alerta, "CIUDADANO", "Reporte ciudadano", "Reporte ciudadano", rep.gps[0], rep.gps[1], rep.tipo, ahora,
             time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(ahora)), int(rep.tipo == "FIRE"),
             int(rep.tipo == "SMOKE"), None, str(ruta), ahora))
        con.execute("INSERT INTO reportes_ciudadanos (id_alerta, usuario_id) VALUES (?,?)", (id_alerta, uid))
        con.commit()
        return {"id_alerta": id_alerta, "estado": "EN_REVISION"}

    @app.get("/ciudadano/mis-reportes")
    def mis_reportes(con=Depends(get_con), u=Depends(ciudadano)):
        filas = con.execute(
            "SELECT a.id_alerta, a.tipo, a.fecha_hora, a.estado FROM alertas a "
            "JOIN reportes_ciudadanos r ON r.id_alerta = a.id_alerta JOIN usuarios x ON x.id = r.usuario_id "
            "WHERE x.username = ? ORDER BY a.recibida DESC LIMIT 20", (u["username"],)).fetchall()
        nombre = {"PENDIENTE": "EN_REVISION", "CONFIRMADA": "CONFIRMADO", "FALSO_POSITIVO": "DESCARTADO"}
        return {"items": [{"id": f["id_alerta"], "tipo": f["tipo"], "fecha_hora": f["fecha_hora"],
                           "estado": nombre.get(f["estado"], f["estado"])} for f in filas]}
