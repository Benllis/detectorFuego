"""Verificación automática del carnet chileno a partir de dos fotos (frente y dorso).

Qué comprueba (todo en memoria: las fotos NUNCA se guardan en disco):
  1. el RUT que escribió la persona tiene un dígito verificador válido (módulo 11);
  2. ese mismo RUT aparece impreso en la foto del frente (OCR);
  3. el dorso trae la zona de lectura de máquina (3 líneas de 30 caracteres, formato TD1 de la OACI) y sus
     dígitos verificadores cuadran (número de documento, nacimiento, vencimiento y verificador general);
  4. el carnet no está vencido;
  5. si la zona de máquina trae un RUT, es el mismo que escribió la persona.

Qué NO comprueba: que quien se registra sea el dueño del carnet (no hay reconocimiento facial ni consulta al
Registro Civil). Alguien con las fotos del carnet de otra persona pasaría esta validación. Es una limitación
conocida y está documentada en el informe.

El OCR es RapidOCR (pip install rapidocr-onnxruntime): no necesita instalar programas aparte.
"""
import hashlib
import hmac
import re
import threading
import time
from dataclasses import dataclass, field
from datetime import date
from typing import Optional

RUT_RE = re.compile(r"(?<!\d)(\d{1,2})[.\s]?(\d{3})[.\s]?(\d{3})\s*[-–—]?\s*([0-9kK])(?![0-9])")
RUT_PLANO_RE = re.compile(r"^(\d{7,8})([0-9K])$")
_NUM = str.maketrans({"O": "0", "Q": "0", "D": "0", "I": "1", "L": "1", "Z": "2", "S": "5", "B": "8", "G": "6"})
_PESOS = (7, 3, 1)


class CarnetNoDisponible(RuntimeError):
    """Falta el motor de OCR (rapidocr-onnxruntime) en este servidor."""


# ── RUT ────────────────────────────────────────────────────────────────
def dv_rut(cuerpo: str) -> str:
    suma, f = 0, 2
    for d in reversed(cuerpo):
        suma += int(d) * f
        f = 2 if f == 7 else f + 1
    r = 11 - suma % 11
    return "0" if r == 11 else "K" if r == 10 else str(r)


def normalizar_rut(texto: str) -> Optional[str]:
    """'12.345.678-5' -> '123456785'. None si no tiene forma de RUT o el dígito verificador no cuadra."""
    s = re.sub(r"[.\s\-–—]", "", texto or "").upper()
    m = RUT_PLANO_RE.match(s)
    if not m or dv_rut(m.group(1)) != m.group(2):
        return None
    return s


def formato_rut(plano: str) -> str:
    cuerpo, dv = plano[:-1], plano[-1]
    return f"{int(cuerpo):,}".replace(",", ".") + "-" + dv


def enmascarar_rut(plano: str) -> str:
    """12.345.678-5 -> 12.***.***-5 (no se puede reconstruir el RUT, pero sirve para mostrarlo)."""
    f = formato_rut(plano)
    return f[:f.index(".") + 1] + "***.***" + f[-2:]


def hash_rut(plano: str, secreto: bytes) -> str:
    """HMAC con un secreto del servidor: los RUT son pocos (≈20 millones) y un hash simple se invertiría probando todos."""
    return hmac.new(secreto, plano.encode("ascii"), hashlib.sha256).hexdigest()


# ── zona de lectura de máquina (TD1: 3 líneas × 30) ────────────────────
def _val(c: str) -> int:
    if c.isdigit():
        return int(c)
    if c == "<":
        return 0
    return ord(c) - 55 if "A" <= c <= "Z" else 0


def digito_oaci(campo: str) -> int:
    return sum(_val(c) * _PESOS[i % 3] for i, c in enumerate(campo)) % 10


def _num(s: str) -> str:
    return s.translate(_NUM)


def parsear_mrz(lineas: list[str]) -> Optional[dict]:
    """Recibe 3 líneas y devuelve {'ok', 'errores', 'vence', 'rut', ...} o None si no parece una zona TD1."""
    if len(lineas) != 3 or any(len(x) != 30 for x in lineas):
        return None
    l1, l2, l3 = lineas
    l1 = l1[:14] + _num(l1[14]) + l1[15:]
    l2 = l2[:7].translate(_NUM) + l2[7] + l2[8:15].translate(_NUM) + l2[15:29] + _num(l2[29])
    errores = []
    if digito_oaci(l1[5:14]) != int(l1[14]) if l1[14].isdigit() else True:
        errores.append("número de documento")
    if not (l2[:7].isdigit() and digito_oaci(l2[:6]) == int(l2[6])):
        errores.append("fecha de nacimiento")
    if not (l2[8:15].isdigit() and digito_oaci(l2[8:14]) == int(l2[14])):
        errores.append("fecha de vencimiento")
    compuesto = l1[5:30] + l2[:7] + l2[8:15] + l2[18:29]
    if not (l2[29].isdigit() and digito_oaci(compuesto) == int(l2[29])):
        errores.append("verificador general")
    vence = None
    if l2[8:14].isdigit():
        aa, mm, dd = int(l2[8:10]), int(l2[10:12]), int(l2[12:14])
        try:
            vence = date(2000 + aa, mm, dd)
        except ValueError:
            errores.append("fecha de vencimiento")
    rut = None
    for campo in (l1[15:30], l2[18:29]):
        limpio = campo.replace("<", "").replace(" ", "")
        if RUT_PLANO_RE.match(limpio) and dv_rut(limpio[:-1]) == limpio[-1]:
            rut = limpio
            break
    return {"ok": not errores, "errores": errores, "vence": vence, "rut": rut, "pais": l1[2:5]}


def _limpiar_linea(t: str) -> str:
    return re.sub(r"[^A-Z0-9<]", "", t.upper().replace("«", "<").replace("‹", "<").replace(" ", ""))


def buscar_mrz(textos: list[str]) -> Optional[list[str]]:
    """Entre las líneas leídas por el OCR, toma las 3 que parecen la zona de máquina (se ajustan a 30 caracteres)."""
    cand = []
    for t in textos:
        s = _limpiar_linea(t)
        if len(s) >= 24 and (s.count("<") >= 3 or s.startswith("ID") or "CHL" in s):
            cand.append(s)
    if len(cand) < 3:
        return None
    ajustar = lambda x: (x + "<" * 30)[:30]
    # el OCR lee la zona dos veces (imagen completa y recorte ampliado): se busca la combinación de 3 líneas que cuadre
    from itertools import combinations
    for i, j, k in combinations(range(len(cand)), 3):
        trio = [ajustar(cand[i]), ajustar(cand[j]), ajustar(cand[k])]
        m = parsear_mrz(trio)
        if m and m["ok"]:
            return trio
    # ninguna cuadra: se devuelven las 3 de largo más cercano a 30 (sirve para decir "no pude validar")
    elegidas = sorted(sorted(range(len(cand)), key=lambda i: abs(len(cand[i]) - 30))[:3])
    return [ajustar(cand[i]) for i in elegidas]


# ── OCR ────────────────────────────────────────────────────────────────
_motor = None
_motor_lock = threading.Lock()
_cupo = threading.Semaphore(2)   # el OCR usa CPU: como mucho 2 verificaciones a la vez


def _ocr_motor():
    global _motor
    with _motor_lock:
        if _motor is None:
            try:
                from rapidocr_onnxruntime import RapidOCR
            except ImportError as e:
                raise CarnetNoDisponible("falta instalar rapidocr-onnxruntime en el servidor") from e
            _motor = RapidOCR()
        return _motor


def _decodificar(datos: bytes):
    import cv2
    import numpy as np
    img = cv2.imdecode(np.frombuffer(datos, np.uint8), cv2.IMREAD_COLOR)
    if img is None:
        raise ValueError("la imagen no se pudo leer")
    h, w = img.shape[:2]
    if max(h, w) > 1800:
        e = 1800 / max(h, w)
        img = cv2.resize(img, (int(w * e), int(h * e)), interpolation=cv2.INTER_AREA)
    return img


def _leer(img) -> list[str]:
    res, _ = _ocr_motor()(img)
    if not res:
        return []
    # orden de arriba a abajo; cada elemento es [caja, texto, confianza]
    res.sort(key=lambda r: (min(p[1] for p in r[0]), min(p[0] for p in r[0])))
    return [r[1] for r in res]


def textos_frente(datos: bytes) -> list[str]:
    return _leer(_decodificar(datos))


def textos_dorso(datos: bytes) -> list[str]:
    """Se lee la imagen completa y, aparte, el tercio inferior ampliado y con contraste (ahí está la zona de máquina)."""
    import cv2
    img = _decodificar(datos)
    textos = _leer(img)
    h = img.shape[0]
    inf = img[int(h * 0.55):, :]
    gris = cv2.cvtColor(inf, cv2.COLOR_BGR2GRAY)
    gris = cv2.resize(gris, None, fx=1.6, fy=1.6, interpolation=cv2.INTER_CUBIC)
    gris = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)).apply(gris)
    textos += _leer(cv2.cvtColor(gris, cv2.COLOR_GRAY2BGR))
    return textos


# ── decisión ───────────────────────────────────────────────────────────
@dataclass
class Resultado:
    ok: bool
    motivo: str = ""                         # mensaje para la persona (sin datos del carnet)
    detalle: dict = field(default_factory=dict)   # para diagnóstico (tools/probar_carnet.py); no se guarda ni se devuelve por la API


def ruts_en(textos: list[str]) -> list[str]:
    out = []
    for t in textos + [" ".join(textos)]:
        for m in RUT_RE.finditer(t):
            p = normalizar_rut("".join(m.groups()))
            if p and p not in out:
                out.append(p)
    return out


def decidir(rut_ingresado: str, textos_f: list[str], textos_d: list[str], hoy: Optional[date] = None,
            flexible: bool = False) -> Resultado:
    """Reglas de la verificación (separado del OCR para poder probarlas sin imágenes).

    flexible=True: si la zona de máquina no se puede leer pero el dorso muestra el mismo RUT, se acepta igual.
    Es menos estricto; sirve si el OCR no logra leer bien la zona de máquina con la cámara del celular."""
    hoy = hoy or date.today()
    plano = normalizar_rut(rut_ingresado)
    d: dict = {"rut_valido": bool(plano)}
    if not plano:
        return Resultado(False, "El RUT no es válido: revisa los números y el dígito verificador.", d)
    en_frente = ruts_en(textos_f)
    d["ruts_frente"] = [enmascarar_rut(x) for x in en_frente]
    if plano not in en_frente:
        if en_frente:
            return Resultado(False, "El RUT de la foto del frente no coincide con el que escribiste.", d)
        return Resultado(False, "No pude leer el RUT en la foto del frente. Sácala con buena luz, sin reflejos y con el carnet completo.", d)
    lineas = buscar_mrz(textos_d)
    mrz = parsear_mrz(lineas) if lineas else None
    d["mrz_encontrada"] = bool(lineas)
    if mrz:
        d["mrz_errores"] = mrz["errores"]
        d["mrz_vence"] = mrz["vence"].isoformat() if mrz["vence"] else None
        d["mrz_tiene_rut"] = bool(mrz["rut"])
    if mrz and mrz["ok"]:
        if mrz["vence"] and mrz["vence"] < hoy:
            return Resultado(False, "El carnet está vencido.", d)
        if mrz["rut"] and mrz["rut"] != plano:
            return Resultado(False, "El RUT del dorso no coincide con el que escribiste.", d)
        return Resultado(True, "", d)
    en_dorso = ruts_en(textos_d)
    d["ruts_dorso"] = [enmascarar_rut(x) for x in en_dorso]
    if flexible and plano in en_dorso:
        d["modo"] = "flexible"
        return Resultado(True, "", d)
    if lineas:
        return Resultado(False, "No pude validar la zona de lectura del dorso (las tres líneas de letras y signos <). "
                                "Vuelve a sacar la foto más cerca, sin reflejos y con el dorso derecho.", d)
    return Resultado(False, "No encontré la zona de lectura en la foto del dorso. Debe verse completa la parte de abajo del carnet.", d)


def verificar(rut_ingresado: str, frente: bytes, dorso: bytes, flexible: bool = False) -> Resultado:
    """OCR de las dos fotos y decisión. Lanza CarnetNoDisponible si falta el motor de OCR."""
    with _cupo:
        try:
            tf, td = textos_frente(frente), textos_dorso(dorso)
        except ValueError as e:
            return Resultado(False, "Una de las fotos no se pudo leer. Sácala de nuevo.", {"error": str(e)})
    return decidir(rut_ingresado, tf, td, flexible=flexible)
