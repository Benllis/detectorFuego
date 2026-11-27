import io
import json
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import carnet, ciudadanos
from app.main import create_app

sys.path.insert(0, str(Path(__file__).parent))
JPG = b"\xff\xd8\xff\xe0" + b"0" * 300
RUT = "12.345.678-5"


@pytest.fixture()
def env(tmp_path, monkeypatch):
    monkeypatch.setenv("ADMIN_PASSWORD", "clave-admin-123")
    monkeypatch.chdir(tmp_path)
    c = TestClient(create_app(str(tmp_path / "t.db"), str(tmp_path / "fotos")))
    tok = c.post("/login", json={"username": "admin", "password": "clave-admin-123"}).json()["token"]
    return c, {"Authorization": f"Bearer {tok}"}, tmp_path


def falso(ok=True, motivo="x"):
    llamadas = []

    def f(rut, frente, dorso, flexible=False):
        llamadas.append((rut, len(frente), len(dorso)))
        return carnet.Resultado(ok, motivo if not ok else "")
    f.llamadas = llamadas
    return f


def registrar(c, nombre="Ana Soto", correo="ana@correo.cl", rut=RUT, clave="clave-segura-1", frente=JPG, dorso=JPG):
    meta = {"nombre": nombre, "correo": correo, "rut": rut, "password": clave}
    files = {}
    if frente is not None:
        files["frente"] = ("f.jpg", io.BytesIO(frente), "image/jpeg")
    if dorso is not None:
        files["dorso"] = ("d.jpg", io.BytesIO(dorso), "image/jpeg")
    return c.post("/registro", data={"metadata": json.dumps(meta)}, files=files)


def sesion(c, nombre="Ana Soto", clave="clave-segura-1"):
    r = c.post("/login", json={"username": nombre, "password": clave})
    assert r.status_code == 200 and r.json()["rol"] == "CIUDADANO"
    return {"Authorization": "Bearer " + r.json()["token"]}


# ── registro ────────────────────────────────────────────────────────────
def test_registro_ok_no_guarda_fotos_ni_rut(env, monkeypatch):
    c, _, tmp = env
    f = falso(True)
    monkeypatch.setattr(ciudadanos.carnet, "verificar", f)
    r = registrar(c)
    assert r.status_code == 201 and r.json() == {"ok": True, "username": "Ana Soto"}
    assert f.llamadas == [(RUT, len(JPG), len(JPG))]
    assert not (tmp / "fotos" / "ciudadanos").exists()          # las fotos del carnet no tocan el disco
    assert not list(tmp.rglob("*.jpg"))
    con = sqlite_con(tmp)
    fila = con.execute("SELECT * FROM ciudadanos").fetchone()
    assert fila["rut_mascara"] == "12.***.***-5" and "12345678" not in json.dumps(dict(fila)) and len(fila["rut_hash"]) == 64
    sesion(c)


def sqlite_con(tmp):
    import sqlite3
    con = sqlite3.connect(tmp / "t.db"); con.row_factory = sqlite3.Row
    return con


def test_registro_rechazado_si_el_carnet_no_cuadra(env, monkeypatch):
    c, _, tmp = env
    monkeypatch.setattr(ciudadanos.carnet, "verificar", falso(False, "El RUT de la foto del frente no coincide con el que escribiste."))
    r = registrar(c)
    assert r.status_code == 422 and "no coincide" in r.json()["error"]
    assert c.post("/login", json={"username": "Ana Soto", "password": "clave-segura-1"}).status_code == 401


def test_no_se_repite_rut_nombre_ni_correo(env, monkeypatch):
    c, _, _ = env
    monkeypatch.setattr(ciudadanos.carnet, "verificar", falso(True))
    assert registrar(c).status_code == 201
    assert registrar(c, nombre="Otra Persona", correo="otra@correo.cl").status_code == 409     # mismo RUT
    assert registrar(c, nombre="ana soto", correo="x@correo.cl", rut="11.111.111-1").status_code == 409  # mismo nombre
    assert registrar(c, nombre="Otra Persona", correo="ana@correo.cl", rut="11.111.111-1").status_code == 409  # mismo correo
    assert registrar(c, nombre="admin", correo="a2@correo.cl", rut="11.111.111-1").status_code == 409  # nombre de personal


def test_validaciones_de_entrada(env, monkeypatch):
    c, _, _ = env
    f = falso(True)
    monkeypatch.setattr(ciudadanos.carnet, "verificar", f)
    assert registrar(c, rut="12.345.678-9").status_code == 422          # dígito verificador malo
    assert registrar(c, clave="corta").status_code == 422
    assert registrar(c, correo="no-es-correo").status_code == 422
    assert registrar(c, nombre="<script>").status_code == 422
    assert registrar(c, frente=None).status_code == 422
    assert registrar(c, dorso=b"%PDF-1.4").status_code == 422
    assert registrar(c, frente=b"\xff\xd8\xff" + b"0" * (4 * 1024 * 1024)).status_code == 413
    assert f.llamadas == []                                              # nada de eso llegó al OCR


def test_registro_sin_ocr_instalado_es_503(env, monkeypatch):
    c, _, _ = env

    def sin(*a, **k):
        raise carnet.CarnetNoDisponible("x")
    monkeypatch.setattr(ciudadanos.carnet, "verificar", sin)
    assert registrar(c).status_code == 503


def test_limite_de_registros_por_ip(env, monkeypatch):
    c, _, _ = env
    monkeypatch.setattr(ciudadanos.carnet, "verificar", falso(False, "no"))
    codigos = [registrar(c, nombre=f"Persona {i}", correo=f"p{i}@c.cl").status_code for i in range(10)]
    assert codigos[:8] == [422] * 8 and codigos[8] == 429


# ── el ciudadano NO ve datos internos ───────────────────────────────────
def test_ciudadano_no_accede_a_alertas_camaras_ni_reportes(env, monkeypatch):
    c, admin, _ = env
    monkeypatch.setattr(ciudadanos.carnet, "verificar", falso(True))
    registrar(c)
    h = sesion(c)
    for ruta in ("/alertas", "/alertas/x", "/alertas/x/imagen", "/camaras", "/reportes", "/reportes/x", "/reportes/x/imagen"):
        assert c.get(ruta, headers=h).status_code == 403, ruta
    assert c.post("/propagacion/m2", json={}, headers=h).status_code in (403, 422)
    assert c.patch("/alertas/x", json={"estado": "CONFIRMADA"}, headers=h).status_code == 403
    assert c.post("/usuarios", json={"username": "zzz", "password": "12345678", "nombre_completo": "z", "rol": "ADMIN"}, headers=h).status_code == 403
    assert c.get("/alertas", headers=admin).status_code == 200      # el personal sigue igual


# ── reportes con foto ───────────────────────────────────────────────────
def enviar(c, h, tipo="FIRE", gps=(-33.45, -70.65), img=JPG):
    return c.post("/ciudadano/reporte", data={"metadata": json.dumps({"tipo": tipo, "gps": list(gps)})},
                  files={"imagen": ("a.jpg", io.BytesIO(img), "image/jpeg")}, headers=h)


def test_reporte_llega_como_alerta_pendiente_y_el_operador_lo_resuelve(env, monkeypatch):
    c, admin, _ = env
    monkeypatch.setattr(ciudadanos.carnet, "verificar", falso(True))
    registrar(c); h = sesion(c)
    r = enviar(c, h)
    assert r.status_code == 201 and r.json()["estado"] == "EN_REVISION"
    idr = r.json()["id_alerta"]
    pend = c.get("/alertas?estado=PENDIENTE", headers=admin).json()["items"]
    assert [a["id_alerta"] for a in pend] == [idr] and pend[0]["camara_id"] == "CIUDADANO" and pend[0]["gps"] == [-33.45, -70.65]
    assert c.get(f"/alertas/{idr}/imagen", headers=admin).status_code == 200
    assert c.get("/ciudadano/mis-reportes", headers=h).json()["items"][0]["estado"] == "EN_REVISION"
    c.patch(f"/alertas/{idr}", json={"estado": "FALSO_POSITIVO", "motivo_descarte": "era una quema autorizada"}, headers=admin)
    mis = c.get("/ciudadano/mis-reportes", headers=h).json()
    assert mis["items"][0]["estado"] == "DESCARTADO" and "quema" not in json.dumps(mis)     # no se filtra el motivo
    # confirmado => sale en el mapa público, sin datos de la persona
    enviar(c, h, "SMOKE")
    nuevo = c.get("/alertas?estado=PENDIENTE", headers=admin).json()["items"][0]["id_alerta"]
    c.patch(f"/alertas/{nuevo}", json={"estado": "CONFIRMADA"}, headers=admin)
    pub = c.get("/publico/focos").json()["items"]
    assert len(pub) == 1 and set(pub[0]) == {"id", "tipo", "lugar", "gps", "confirmada"} and "Ana" not in json.dumps(pub)


def test_reporte_validaciones_y_limite(env, monkeypatch):
    c, _, _ = env
    monkeypatch.setattr(ciudadanos.carnet, "verificar", falso(True))
    registrar(c); h = sesion(c)
    assert enviar(c, h, gps=(40.0, -3.0)).status_code == 422             # fuera de Chile
    assert enviar(c, h, tipo="CRITICAL").status_code == 422
    assert enviar(c, h, img=b"GIF89a").status_code == 422
    assert c.post("/ciudadano/reporte", data={"metadata": json.dumps({"tipo": "FIRE", "gps": [-33, -70]})}, headers=h).status_code == 422
    assert enviar(c, {}).status_code == 401
    assert [enviar(c, h).status_code for _ in range(6)] == [201] * 5 + [429]


def test_el_personal_no_usa_los_endpoints_de_ciudadano(env):
    c, admin, _ = env
    assert c.post("/ciudadano/reporte", data={"metadata": "{}"}, headers=admin).status_code == 403
    assert c.get("/ciudadano/mis-reportes", headers=admin).status_code == 403


# ── el motor de reglas y el OCR ─────────────────────────────────────────
def test_rut_utilidades():
    assert carnet.dv_rut("12345678") == "5" and carnet.normalizar_rut("12.345.678-5") == "123456785"
    assert carnet.normalizar_rut("12.345.678-9") is None and carnet.normalizar_rut("abc") is None
    assert carnet.normalizar_rut("7.654.321-K") is None or carnet.dv_rut("7654321") == "6"
    assert carnet.enmascarar_rut("123456785") == "12.***.***-5"
    assert carnet.hash_rut("123456785", b"a") != carnet.hash_rut("123456785", b"b")


def test_mrz_digitos_y_decision_sin_imagenes():
    from datetime import date
    import carnet_sintetico as s
    ok = s.mrz_valida()
    assert carnet.parsear_mrz(ok)["ok"]
    malo = [ok[0], ok[1][:8] + "2" + ok[1][9:], ok[2]]
    assert not carnet.parsear_mrz(malo)["ok"]
    frente = ["REPUBLICA DE CHILE", "RUN 12.345.678-5"]
    hoy = date(2026, 10, 24)
    assert carnet.decidir("12.345.678-5", frente, ok, hoy).ok
    assert "vencido" in carnet.decidir("12.345.678-5", frente, s.mrz_valida(vence="200101"), hoy).motivo
    assert "frente no coincide" in carnet.decidir("11.111.111-1", frente, ok, hoy).motivo
    assert "No pude leer el RUT" in carnet.decidir("12.345.678-5", ["REPUBLICA DE CHILE"], ok, hoy).motivo
    assert "dorso no coincide" in carnet.decidir("12.345.678-5", frente, s.mrz_valida(rut="111111111"), hoy).motivo
    sin_mrz = ["FECHA DE EMISION", "RUN 12.345.678-5"]
    assert "zona de lectura" in carnet.decidir("12.345.678-5", frente, sin_mrz, hoy).motivo
    assert carnet.decidir("12.345.678-5", frente, sin_mrz, hoy, flexible=True).ok          # modo flexible: mismo RUT en el dorso
    assert not carnet.decidir("12.345.678-5", frente, ["FECHA DE EMISION"], hoy, flexible=True).ok


@pytest.mark.skipif(pytest.importorskip("rapidocr_onnxruntime", reason="sin OCR") is None, reason="sin OCR")
def test_ocr_de_punta_a_punta_con_imagenes_sinteticas():
    from datetime import date
    import carnet_sintetico as s
    f, d = s.frente(), s.dorso(s.mrz_valida())
    assert carnet.verificar("12.345.678-5", f, d).ok
    r = carnet.verificar("11.111.111-1", f, d)
    assert not r.ok and "no coincide" in r.motivo
    assert not carnet.verificar("12.345.678-5", f, s.dorso(s.mrz_valida(vence="200101"))).ok
    assert not carnet.verificar("12.345.678-5", b"\xff\xd8\xff basura", d).ok


def test_la_app_compilada_se_sirve_en_app(tmp_path, monkeypatch):
    web = tmp_path / "dist"; web.mkdir(); (web / "index.html").write_text("<h1>app</h1>")
    monkeypatch.setenv("FIREWATCH_APP", str(web)); monkeypatch.setenv("ADMIN_PASSWORD", "clave-admin-123")
    monkeypatch.chdir(tmp_path)
    c = TestClient(create_app(str(tmp_path / "t.db"), str(tmp_path / "fotos")))
    assert c.get("/app/").status_code == 200 and "app" in c.get("/app/").text
