"""Crea (o actualiza la contraseña de) una cuenta de ciudadano de PRUEBA, sin pasar por el registro ni la verificación del carnet.

    python tools/crear_ciudadano_demo.py                       # usuario "demo", contraseña "demo-firewatch-1"
    python tools/crear_ciudadano_demo.py --nombre ana --clave otra-clave-123
    python tools/crear_ciudadano_demo.py --db data/backend.db

Escribe directo en la base de datos, así que solo puede hacerlo quien tenga acceso al equipo del servidor: no es una puerta
trasera de la API ni de la app. La cuenta queda marcada como de prueba (RUT 00.***.***-0) y se puede usar con la app como
cualquier otra. Bórrala o cambia su contraseña antes de dejar el sistema en uso real.
"""
import argparse
import os
import sqlite3
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app import carnet, db, security  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--nombre", default="demo")
    ap.add_argument("--clave", default="demo-firewatch-1")
    ap.add_argument("--db", default=os.environ.get("FIREWATCH_DB", "data/backend.db"))
    a = ap.parse_args()
    if len(a.clave) < 8:
        sys.exit("La contraseña debe tener al menos 8 caracteres.")
    db.init(a.db)
    con = sqlite3.connect(a.db)
    fila = con.execute("SELECT id, rol FROM usuarios WHERE lower(username) = lower(?)", (a.nombre,)).fetchone()
    if fila and fila[1] != "CIUDADANO":
        sys.exit(f"'{a.nombre}' ya existe y es de personal ({fila[1]}); elige otro nombre.")
    h = security.hash_password(a.clave)
    if fila:
        con.execute("UPDATE usuarios SET password_hash = ? WHERE id = ?", (h, fila[0]))
        print(f"Contraseña actualizada para '{a.nombre}'.")
    else:
        cur = con.execute("INSERT INTO usuarios (username, password_hash, nombre_completo, rol) VALUES (?,?,?,'CIUDADANO')",
                          (a.nombre, h, a.nombre))
        rut_h = carnet.hash_rut("DEMO:" + a.nombre.lower(), b"demo")   # no corresponde a ningún RUT real
        con.execute("INSERT INTO ciudadanos (usuario_id, correo, rut_mascara, rut_hash, verificado) VALUES (?,?,?,?,?)",
                    (cur.lastrowid, f"{a.nombre.lower()}@demo.firewatch.local", "00.***.***-0 (cuenta de prueba)", rut_h, time.time()))
        print(f"Cuenta creada: usuario '{a.nombre}'.")
    con.commit()
    con.close()
    print(f"Entra en la app con usuario '{a.nombre}' y la contraseña indicada (por defecto: demo-firewatch-1).")


if __name__ == "__main__":
    main()
