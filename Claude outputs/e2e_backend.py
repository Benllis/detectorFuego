"""Verificación punta a punta del backend FireWatch contra un servidor real (HTTP y HTTPS).
Uso: python e2e_backend.py   (desde la carpeta que contiene `be/`, copia de firewatch-project-backend)"""
import json, os, subprocess, sys, time, tempfile, shutil, socket, ssl
import requests
BASE=os.path.join(os.path.dirname(os.path.abspath(__file__)),"be")
sys.path.insert(0,os.path.join(BASE,"tools"))
RES=[]
def chk(nombre, ok, det=""):
    RES.append((nombre,bool(ok),det)); print(("OK   " if ok else "FAIL ")+nombre+(f"  [{det}]" if det else ""))
JPG=bytes.fromhex("ffd8ffe000104a46494600010100000100010000ffdb004300080606070605080707070909080a0c140d0c0b0b0c1912130f141d1a1f1e1d1a1c1c20242e2720222c231c1c2837292c30313434341f27393d38323c2e333432ffc0000b080001000101011100ffc4001f0000010501010101010100000000000000000102030405060708090a0bffc400b5100002010303020403050504040000017d01020300041105122131410613516107227114328191a1082342b1c11552d1f02433627282090a161718191a25262728292a3435363738393a434445464748494a535455565758595a636465666768696a737475767778797a838485868788898a92939495969798999aa2a3a4a5a6a7a8a9aab2b3b4b5b6b7b8b9bac2c3c4c5c6c7c8c9cad2d3d4d5d6d7d8d9dae1e2e3e4e5e6e7e8e9eaf1f2f3f4f5f6f7f8f9faffda0008010100003f00fbfcffd9")
def puerto():
    s=socket.socket(); s.bind(("127.0.0.1",0)); p=s.getsockname()[1]; s.close(); return p
def levantar(tmp, https=False, extra=None):
    p=puerto(); env=dict(os.environ, FIREWATCH_DB=os.path.join(tmp,"t.db"), FIREWATCH_UPLOADS=os.path.join(tmp,"up"),
        ADMIN_PASSWORD="admin-prueba-1", FIREWATCH_PORT=str(p), FIREWATCH_HOST="127.0.0.1")
    if https:
        sys.path.insert(0,os.path.join(BASE,"tools"))
        import generar_certificado as g
        from pathlib import Path
        g.generar([], [], 30, Path(tmp)/"certs")
        env["FIREWATCH_SSL_CERT"]=os.path.join(tmp,"certs","cert.pem"); env["FIREWATCH_SSL_KEY"]=os.path.join(tmp,"certs","key.pem")
    env.update(extra or {})
    pr=subprocess.Popen([sys.executable,"-m","app.servidor"],cwd=BASE,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    esq="https" if https else "http"; url=f"{esq}://127.0.0.1:{p}"
    verify=os.path.join(tmp,"certs","cert.pem") if https else True
    for _ in range(60):
        try:
            if requests.get(url+"/salud",timeout=1,verify=verify).ok: return pr,url,verify
        except Exception: time.sleep(0.5)
    pr.kill(); raise RuntimeError("no levantó: "+pr.stdout.read().decode()[:500])
def meta(id_, cam="cam_t", tipo="FIRE", **kw):
    m={"id_alerta":id_,"camara_id":cam,"camara_nombre":"Cam prueba","ubicacion":"Prueba","gps":[-33.0,-71.0],"tipo":tipo,
       "timestamp":time.time(),"fecha_hora":time.strftime("%Y-%m-%d %H:%M:%S"),"fuego_detectado":tipo in("FIRE","CRITICAL"),
       "humo_detectado":tipo in("SMOKE","CRITICAL"),"confianza":0.8}; m.update(kw); return m
def post_alerta(u,key,m,v):
    return requests.post(u+"/alertas",data={"metadata":json.dumps(m)},files={"imagen":("a.jpg",JPG,"image/jpeg")},headers={"X-Camera-Key":key},verify=v)
def suite(u,v,tag):
    H=lambda t:{"Authorization":"Bearer "+t}
    chk(f"[{tag}] /salud responde", requests.get(u+"/salud",verify=v).json().get("ok") is True)
    r=requests.post(u+"/login",json={"username":"admin","password":"mala"},verify=v); chk(f"[{tag}] login con clave mala -> 401", r.status_code==401)
    r=requests.post(u+"/login",json={"username":"admin","password":"admin-prueba-1"},verify=v); chk(f"[{tag}] login admin ok", r.status_code==200 and r.json()["rol"]=="ADMIN")
    adm=r.json()["token"]
    for nom,rol in (("op1","OPERADOR"),("bom1","BOMBERO")):
        r=requests.post(u+"/usuarios",json={"username":nom,"password":"clave-segura-1","nombre_completo":nom,"rol":rol},headers=H(adm),verify=v); chk(f"[{tag}] admin crea {rol}", r.status_code==201,r.text[:80])
    op=requests.post(u+"/login",json={"username":"op1","password":"clave-segura-1"},verify=v).json()["token"]
    bom=requests.post(u+"/login",json={"username":"bom1","password":"clave-segura-1"},verify=v).json()["token"]
    r=requests.post(u+"/camaras",json={"camara_id":"cam_t","nombre":"Cam prueba","ubicacion":"Prueba","gps":[-33.0,-71.0]},headers=H(op),verify=v); chk(f"[{tag}] operador NO puede crear cámaras (403)", r.status_code==403,str(r.status_code))
    r=requests.post(u+"/camaras",json={"camara_id":"cam_t","nombre":"Cam prueba","ubicacion":"Prueba","gps":[-33.0,-71.0]},headers=H(adm),verify=v); chk(f"[{tag}] admin crea cámara y recibe clave", r.status_code==201 and "clave" in r.json()); key=r.json()["clave"]
    r=post_alerta(u,"clave-falsa",meta("a_mala"),v); chk(f"[{tag}] clave de cámara incorrecta -> 401", r.status_code==401,str(r.status_code))
    r=post_alerta(u,key,meta("a_otra",cam="otra"),v); chk(f"[{tag}] clave no corresponde a otra cámara -> 403", r.status_code==403,str(r.status_code))
    r=post_alerta(u,key,meta("alerta_f1"),v); chk(f"[{tag}] cámara envía alerta FIRE -> 201 PENDIENTE", r.status_code==201 and r.json()["estado"]=="PENDIENTE",r.text[:80])
    r=post_alerta(u,key,meta("alerta_f1"),v); chk(f"[{tag}] reintento del mismo id NO duplica (200)", r.status_code==200)
    r=post_alerta(u,key,meta("alerta_s1",tipo="SMOKE"),v); chk(f"[{tag}] alerta SMOKE -> 201", r.status_code==201)
    r=post_alerta(u,key,meta("alerta_c1",tipo="CRITICAL"),v); chk(f"[{tag}] alerta CRITICAL -> 201", r.status_code==201)
    r=post_alerta(u,key,meta("alerta_n1",tipo="NO_DETECTION",fuego_detectado=False,humo_detectado=False,confianza=None),v); chk(f"[{tag}] foto manual NO_DETECTION -> 201", r.status_code==201,r.text[:80])
    r=requests.post(u+"/alertas",data={"metadata":json.dumps(meta("alerta_x"))},files={"imagen":("a.txt",b"no soy jpg","image/jpeg")},headers={"X-Camera-Key":key},verify=v); chk(f"[{tag}] archivo que no es JPG -> 422", r.status_code==422)
    r=requests.get(u+"/alertas",verify=v); chk(f"[{tag}] listar alertas sin sesión -> 401", r.status_code==401)
    r=requests.get(u+"/alertas",params={"estado":"PENDIENTE"},headers=H(op),verify=v); d=r.json(); chk(f"[{tag}] el operador ve 4 alertas PENDIENTES (sin duplicados)", r.status_code==200 and d["total"]==4,str(d.get("total")))
    r=requests.get(u+"/alertas/alerta_f1/imagen",headers=H(op),verify=v); chk(f"[{tag}] la foto de la alerta se descarga (JPG)", r.status_code==200 and r.content[:3]==b"\xff\xd8\xff")
    r=requests.get(u+"/alertas/alerta_f1/imagen",verify=v); chk(f"[{tag}] la foto sin sesión -> 401", r.status_code==401)
    r=requests.patch(u+"/alertas/alerta_f1",json={"estado":"CONFIRMADA"},headers=H(op),verify=v); chk(f"[{tag}] operador CONFIRMA alerta", r.status_code==200 and r.json()["estado"]=="CONFIRMADA" and r.json()["operador_resolucion"]=="op1",r.text[:100])
    r=requests.patch(u+"/alertas/alerta_s1",json={"estado":"FALSO_POSITIVO"},headers=H(op),verify=v); chk(f"[{tag}] descartar SIN motivo -> 422", r.status_code==422)
    r=requests.patch(u+"/alertas/alerta_s1",json={"estado":"FALSO_POSITIVO","motivo_descarte":"Vapor de chimenea"},headers=H(op),verify=v); chk(f"[{tag}] descartar CON motivo", r.status_code==200 and r.json()["motivo_descarte"]=="Vapor de chimenea")
    r=requests.patch(u+"/alertas/alerta_c1",json={"estado":"CONFIRMADA"},headers=H(bom),verify=v); chk(f"[{tag}] BOMBERO no resuelve alertas (403)", r.status_code==403,str(r.status_code))
    r=requests.get(u+"/alertas",params={"estado":"PENDIENTE"},headers=H(op),verify=v); chk(f"[{tag}] quedan 2 pendientes tras resolver 2", r.json()["total"]==2,str(r.json()["total"]))
    # reportes públicos: 5 por IP/hora
    r=requests.post(u+"/reportes",json={"origen":"BOMBERO","descripcion":"Humo en el cerro","gps":[-33.0,-71.0]},verify=v); chk(f"[{tag}] reporte de BOMBERO sin sesión -> 401", r.status_code==401)
    cods=[requests.post(u+'/reportes',json={'origen':'USUARIO','descripcion':'Humo en el cerro','gps':[-33.0,-71.0]},verify=v).status_code for _ in range(5)]
    chk(f"[{tag}] reportes públicos: el envío sin sesión cuenta para el límite: 4 pasan y el 5º -> 429", cods==[201]*4+[429],str(cods))

    # bloqueo por intentos
    cods=[requests.post(u+"/login",json={"username":"op1","password":"x"},verify=v).status_code for _ in range(7)]
    chk(f"[{tag}] bloqueo tras 5 intentos fallidos (429)", 429 in cods and cods[:5]==[401]*5,str(cods))
    r=requests.post(u+"/login",json={"username":"op1","password":"clave-segura-1"},verify=v); chk(f"[{tag}] con la clave correcta sigue bloqueado durante el castigo", r.status_code==429,str(r.status_code))
def main():
    t1=tempfile.mkdtemp(); pr,u,v=levantar(t1)
    try: suite(u,v,"HTTP")
    finally: pr.kill()
    t2=tempfile.mkdtemp(); pr,u,v=levantar(t2,https=True)
    try:
        chk("[HTTPS] el servidor sirve por https", u.startswith("https"))
        suite(u,v,"HTTPS")
        try: requests.get(u.replace("https","http")+"/salud",timeout=2); ok=False
        except Exception: ok=True
        chk("[HTTPS] por http plano ya no responde", ok)
    finally: pr.kill()
    # salvaguarda: expuesto a la red sin certificado se niega
    sys.path.insert(0,BASE)
    from app import servidor
    try: servidor.configurar({"FIREWATCH_HOST":"0.0.0.0"}); ok=False
    except servidor.ConfigError: ok=True
    chk("se niega a escuchar en la red SIN https (salvaguarda)", ok)
    n=len(RES); f=[r for r in RES if not r[1]]
    print(f"\nRESUMEN: {n-len(f)}/{n} comprobaciones OK"); json.dump(RES,open("resultado_e2e.json","w"),ensure_ascii=False,indent=1)
    sys.exit(1 if f else 0)
main()
