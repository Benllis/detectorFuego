import io
import json
import time

import pytest
from fastapi.testclient import TestClient

from app.main import create_app

JPG = b"\xff\xd8\xff\xe0" + b"0" * 200


@pytest.fixture()
def env(tmp_path, monkeypatch):
    monkeypatch.setenv("ADMIN_PASSWORD", "clave-admin-123")
    monkeypatch.chdir(tmp_path)
    c = TestClient(create_app(str(tmp_path / "t.db"), str(tmp_path / "fotos")))
    tok = c.post("/login", json={"username": "admin", "password": "clave-admin-123"}).json()["token"]
    admin = {"Authorization": f"Bearer {tok}"}
    clave = c.post("/camaras", json={"camara_id": "cam_1", "nombre": "Cam secreta"}, headers=admin).json()["clave"]
    return c, admin, clave


def enviar(c, clave, id_, tipo="FIRE", gps=(-33.5, -70.5)):
    m = {"id_alerta": id_, "camara_id": "cam_1", "ubicacion": "Cerro Renca", "gps": list(gps), "tipo": tipo,
         "fecha_hora": "2026-10-12 15:30:45", "fuego_detectado": True, "humo_detectado": False, "confianza": 0.9}
    r = c.post("/alertas", data={"metadata": json.dumps(m)}, files={"imagen": ("a.jpg", io.BytesIO(JPG), "image/jpeg")},
               headers={"X-Camera-Key": clave})
    assert r.status_code == 201


def test_sin_alertas_devuelve_lista_vacia_sin_sesion(env):
    c, _, _ = env
    r = c.get("/publico/focos")
    assert r.status_code == 200 and r.json()["items"] == [] and r.headers["access-control-allow-origin"] == "*"


def test_solo_las_confirmadas_son_publicas(env):
    c, admin, clave = env
    for i in ("a_pend", "a_conf", "a_desc"):
        enviar(c, clave, i)
    c.patch("/alertas/a_conf", json={"estado": "CONFIRMADA"}, headers=admin)
    c.patch("/alertas/a_desc", json={"estado": "FALSO_POSITIVO", "motivo_descarte": "nube"}, headers=admin)
    items = c.get("/publico/focos").json()["items"]
    assert [x["id"] for x in items] == ["a_conf"]


def test_no_filtra_datos_internos(env):
    c, admin, clave = env
    enviar(c, clave, "a1")
    c.patch("/alertas/a1", json={"estado": "CONFIRMADA"}, headers=admin)
    txt = json.dumps(c.get("/publico/focos").json())
    for prohibido in ("Cam secreta", "cam_1", "admin", "imagen", "motivo", "confianza", "operador"):
        assert prohibido not in txt
    item = c.get("/publico/focos").json()["items"][0]
    assert set(item) == {"id", "tipo", "lugar", "gps", "confirmada"} and item["gps"] == [-33.5, -70.5]


def test_alerta_sin_coordenadas_no_aparece(env):
    c, admin, clave = env
    m = {"id_alerta": "sin_gps", "camara_id": "cam_1", "tipo": "FIRE", "fecha_hora": "2026-10-12 15:30:45"}
    c.post("/alertas", data={"metadata": json.dumps(m)}, files={"imagen": ("a.jpg", io.BytesIO(JPG), "image/jpeg")},
           headers={"X-Camera-Key": clave})
    c.patch("/alertas/sin_gps", json={"estado": "CONFIRMADA"}, headers=admin)
    assert c.get("/publico/focos").json()["items"] == []


def test_ventana_de_horas(env, monkeypatch):
    c, admin, clave = env
    enviar(c, clave, "vieja")
    c.patch("/alertas/vieja", json={"estado": "CONFIRMADA"}, headers=admin)
    import sqlite3
    con = sqlite3.connect("t.db")  # la base temporal de la prueba (el cwd es tmp_path)
    con.execute("UPDATE alertas SET fecha_resolucion='2020-01-01 00:00:00' WHERE id_alerta='vieja'")
    con.commit(); con.close()
    assert c.get("/publico/focos?horas=24").json()["items"] == []


def test_parametro_horas_invalido(env):
    c, _, _ = env
    assert c.get("/publico/focos?horas=0").status_code == 422
    assert c.get("/publico/focos?horas=9999").status_code == 422


def test_no_expone_nada_mas(env):
    c, _, _ = env
    for ruta in ("/alertas", "/reportes", "/camaras"):
        assert c.get(ruta).status_code == 401


# ── FIRMS, tráfico y página ───────────────────────────────────────────
CSV_FIRMS = ("latitude,longitude,bright_ti4,scan,track,acq_date,acq_time,satellite,instrument,confidence,version,bright_ti5,frp,daynight\n"
             "-33.4,-70.6,330.1,0.4,0.4,2026-10-21,1830,N,VIIRS,h,2.0NRT,290.0,12.5,D\n"
             "-33.5,-70.7,320.0,0.4,0.4,2026-10-21,0045,N,VIIRS,l,2.0NRT,290.0,3.1,N\n")


@pytest.fixture()
def red(monkeypatch):
    """Reemplaza la salida a internet por respuestas falsas y cuenta las llamadas."""
    from app import publico
    llamadas = []

    def falso(url, timeout=25):
        llamadas.append(url)
        if "tomtom" in url:
            return b"\x89PNG-falso"
        return CSV_FIRMS.encode()
    monkeypatch.setattr(publico, "http_get", falso)
    return llamadas


def test_firms_sin_clave_da_503(env, monkeypatch):
    monkeypatch.delenv("FIRMS_MAP_KEY", raising=False)
    c, _, _ = env
    assert c.get("/publico/firms").status_code == 503


def test_firms_une_satelites_sin_duplicar_y_usa_cache(env, red, monkeypatch):
    monkeypatch.setenv("FIRMS_MAP_KEY", "CLAVE-SECRETA")
    c, _, _ = env
    r = c.get("/publico/firms")
    assert r.status_code == 200
    j = r.json()
    assert j["total"] == 2 and j["campos"][0] == "lat" and j["items"][0][:3] == [-33.4, -70.6, "h"]
    assert len(red) == 3                        # un pedido por satélite
    assert "CLAVE-SECRETA" not in r.text        # la clave nunca sale al navegador
    c.get("/publico/firms")
    assert len(red) == 3                        # el segundo salió del caché


def test_firms_clave_invalida_no_se_pasa_como_dato(env, monkeypatch):
    from app import publico
    monkeypatch.setenv("FIRMS_MAP_KEY", "mala")
    monkeypatch.setattr(publico, "http_get", lambda url, timeout=25: b"Invalid MAP_KEY.")
    c, _, _ = env
    assert c.get("/publico/firms").status_code == 502


def test_trafico_sin_clave_y_fuera_de_rango(env, monkeypatch):
    monkeypatch.delenv("TOMTOM_KEY", raising=False)
    c, _, _ = env
    assert c.get("/publico/trafico/10/300/400.png").status_code == 503
    assert c.get("/publico/trafico/3/1/1.png").status_code == 404     # zoom demasiado bajo
    assert c.get("/publico/trafico/10/5000/1.png").status_code == 404  # x fuera de rango


def test_trafico_devuelve_imagen_y_cachea(env, red, monkeypatch):
    monkeypatch.setenv("TOMTOM_KEY", "TT-SECRETA")
    c, _, _ = env
    r = c.get("/publico/trafico/12/1300/2500.png")
    assert r.status_code == 200 and r.headers["content-type"] == "image/png" and "TT-SECRETA" not in r.text
    c.get("/publico/trafico/12/1300/2500.png")
    assert len(red) == 1


def test_trafico_error_de_tomtom_no_filtra_la_clave(env, monkeypatch):
    from app import publico

    def falla(url, timeout=25):
        raise RuntimeError("fallo en " + url)
    monkeypatch.setattr(publico, "http_get", falla)
    monkeypatch.setenv("TOMTOM_KEY", "TT-SECRETA")
    c, _, _ = env
    r = c.get("/publico/trafico/12/1300/2500.png")
    assert r.status_code == 502 and "TT-SECRETA" not in r.text


def test_estado_publico_dice_que_capas_hay(env, monkeypatch, tmp_path):
    monkeypatch.setenv("FIRMS_MAP_KEY", "x"); monkeypatch.delenv("TOMTOM_KEY", raising=False)
    monkeypatch.setenv("FIREWATCH_BOMBEROS", str(tmp_path / "no_existe"))
    c, _, _ = env
    assert c.get("/publico/estado").json() == {"firms": True, "trafico": False, "cerca": False}


def test_la_pagina_se_sirve_en_mapa(tmp_path, monkeypatch):
    web = tmp_path / "w"; web.mkdir(); (web / "index.html").write_text("<h1>mapa</h1>")
    monkeypatch.setenv("ADMIN_PASSWORD", "clave-admin-123"); monkeypatch.setenv("FIREWATCH_WEB", str(web))
    monkeypatch.chdir(tmp_path)
    c = TestClient(create_app(str(tmp_path / "t.db"), str(tmp_path / "f")))
    assert c.get("/mapa/").status_code == 200 and "mapa" in c.get("/mapa/").text
    assert c.get("/mapa/../app/main.py").status_code in (404, 400)


def test_cercanias_calculo():
    from app import publico
    datos = {"companias": [{"nombre": "A", "cuerpo": "X", "tel": "", "lat": -33.45, "lon": -70.65},
                           {"nombre": "B", "cuerpo": "X", "tel": "", "lat": -33.50, "lon": -70.65},
                           {"nombre": "C", "cuerpo": "X", "tel": "", "lat": -34.0, "lon": -70.65}],
             "grifos": [(-33.4505, -70.65), (-33.46, -70.65), (-33.60, -70.65)], "fuente": "f", "descargado": "2026-10-12", "anio_grifos": 2019}
    r = publico.cercanias(datos, -33.45, -70.65, n_comp=2)
    assert [c["nombre"] for c in r["estaciones"]] == ["A", "B"]
    assert r["grifos_total"] == 2 and r["grifos"][0]["dist"] < 0.1


def test_endpoint_cerca(env, tmp_path, monkeypatch):
    import json as j
    d = tmp_path / "bom"; d.mkdir()
    (d / "stations.json").write_text(j.dumps({"fuente": "SIG", "descargado": "2026-10-12T00:00:00", "items": [
        {"kind": "compania", "name": "Primera de Santiago", "operator": "Santiago", "phone": "1", "lat": -33.44, "lon": -70.65, "extra": {"nombreCuerpo": "Santiago"}},
        {"kind": "cuerpo", "name": "Santiago", "lat": -33.44, "lon": -70.65}]}))
    (d / "hydrants.json").write_text(j.dumps({"anio": 2019, "campos": ["id", "lat", "lon"], "items": [["g", -33.4405, -70.65]]}))
    monkeypatch.setenv("FIREWATCH_BOMBEROS", str(d))
    c2 = TestClient(create_app(str(tmp_path / "t2.db"), str(tmp_path / "f2")))
    r = c2.get("/publico/cerca?lat=-33.44&lon=-70.65")
    assert r.status_code == 200 and r.json()["estaciones"][0]["nombre"] == "Primera de Santiago" and r.json()["grifos_total"] == 1
    assert c2.get("/publico/estado").json()["cerca"] is True
    assert c2.get("/publico/cerca?lat=10&lon=-70").status_code == 422


def test_cerca_sin_copia_local_es_503(env, tmp_path, monkeypatch):
    monkeypatch.setenv("FIREWATCH_BOMBEROS", str(tmp_path / "no_existe"))
    c2 = TestClient(create_app(str(tmp_path / "t3.db"), str(tmp_path / "f3")))
    assert c2.get("/publico/cerca?lat=-33.4&lon=-70.6").status_code == 503


def test_bomberos_en_vista_y_grifos_solo_en_zoom_cercano():
    from app import publico
    datos = {"companias": [{"nombre": "A", "cuerpo": "X", "tel": "", "lat": -33.45, "lon": -70.65},
                           {"nombre": "Z", "cuerpo": "X", "tel": "", "lat": -20.0, "lon": -70.0}],
             "grifos": [(-33.451, -70.651)]}
    r = publico.en_vista(datos, -70.7, -33.5, -70.6, -33.4, False)
    assert [c["nombre"] for c in r["estaciones"]] == ["A"] and r["grifos"] == []
    r = publico.en_vista(datos, -70.7, -33.5, -70.6, -33.4, True)
    assert r["grifos"] == [[-33.451, -70.651]]


def test_endpoint_bomberos_limites(env, tmp_path, monkeypatch):
    import json as j
    d = tmp_path / "bom2"; d.mkdir()
    (d / "stations.json").write_text(j.dumps({"items": [{"kind": "compania", "name": "P", "lat": -33.44, "lon": -70.65, "extra": {}}]}))
    (d / "hydrants.json").write_text(j.dumps({"campos": ["id", "lat", "lon"], "items": [["g", -33.4405, -70.65]]}))
    monkeypatch.setenv("FIREWATCH_BOMBEROS", str(d))
    c2 = TestClient(create_app(str(tmp_path / "t4.db"), str(tmp_path / "f4")))
    chica = c2.get("/publico/bomberos?o=-70.66&s=-33.45&e=-70.64&n=-33.43").json()
    assert len(chica["estaciones"]) == 1 and len(chica["grifos"]) == 1
    grande = c2.get("/publico/bomberos?o=-72&s=-34&e=-70&n=-33").json()
    assert len(grande["estaciones"]) == 1 and grande["grifos"] == []
    assert c2.get("/publico/bomberos?o=-60&s=-34&e=-70&n=-33").status_code == 400


def test_trafico_vectorial_cache_y_sin_clave(env, monkeypatch):
    from app import publico
    c, _, _ = env
    monkeypatch.delenv("TOMTOM_KEY", raising=False)
    assert c.get("/publico/trafico-v/12/1300/2500.pbf").status_code == 503
    monkeypatch.setenv("TOMTOM_KEY", "TT-SECRETA")
    llamadas = []
    monkeypatch.setattr(publico, "http_get", lambda url, timeout=25: (llamadas.append(url), b"PBF")[1])
    assert c.get("/publico/trafico-v/12/1300/2500.pbf").content == b"PBF"
    c.get("/publico/trafico-v/12/1300/2500.pbf")
    assert len(llamadas) == 1 and c.get("/publico/trafico-v/15/1/1.pbf").status_code == 404
