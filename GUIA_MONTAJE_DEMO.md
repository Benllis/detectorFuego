# FireWatch — Guía de montaje de la demo (notebook de Benja)

Esta guía sirve para dejar **todo el sistema funcionando en un solo notebook** (el de Benja) y presentar la demo de punta a punta: cámara detecta, el operador confirma en el escritorio, el reporte aparece en el mapa público y el celular manda un reporte ciudadano.

Léela entera una vez y después úsala como checklist. Si algo falla, mira la sección 10 (problemas frecuentes).

*Última revisión: 2 de noviembre de 2026.*

**Estado de las pruebas.** Probado en el notebook de Nicolás: backend, escritorio, mapa público, app móvil con túnel y registro con carnet real. **Aún sin probar:** el script `demo.ps1`, el Mapa 3D con el botón M2 y todo el montaje en el notebook de Benja. Esas tres cosas se prueban el lunes o el martes, no el miércoles.

---

## 1. Qué es cada cosa

```
 Video / cámara ──► CÁMARA ──(alerta + foto)──┐
 (firewatch-project-camara)                   │
                                              ▼
 Celular (app ──► túnel ──► BACKEND  ◄── ESCRITORIO (operador confirma o descarta)
 Android, APK)    Cloudflare  (FastAPI, SQLite, puerto 8100)
                              │
                              └──► MAPA PÚBLICO (http://localhost:8100/mapa/)
                                   muestra solo lo que el operador CONFIRMÓ
```

| Componente | Carpeta | Qué hace | Cómo se levanta |
|---|---|---|---|
| Backend | `firewatch-project-backend` | Es el centro: usuarios, alertas, cámaras, base de datos, mapa público y registro de ciudadanos (con verificación del carnet por OCR). | `python -m app.servidor` |
| Cámara | `firewatch-project-camara` | Lee el video, lo analiza con dos modelos (fuego y humo), confirma con "3 de 5" (fuego) o "2 de 5" (humo) cuadros y manda la alerta al backend. | `python main_multicamera.py` |
| Escritorio | `firewatch-project-desktop` | La pantalla del operador: ve las alertas pendientes, mira la foto y **confirma o descarta**. | `python main.py` |
| Mapa público | `FireMap` (lo sirve el backend) | Mapa para cualquier persona: incendios confirmados, focos de calor NASA, tráfico, compañías de bomberos y grifos cercanos. | Abrir `http://localhost:8100/mapa/` |
| Mapa 3D (simulación) | `firewatch-project-mapa` | El mapa grande del operador: viento, temperatura, vegetación, focos NASA, rutas de bomberos y los botones **Simular propagación** y **Continuación probable (M2)**. Muestra las alertas del backend (rojas pendientes, naranjas confirmadas) y al tocar una permite acercar al foco, trazar la ruta y simular. | `python server.py` y abrir `http://localhost:8080` |
| App móvil | `firewatch-project-movil` | App Android (Ionic + Capacitor) para que un ciudadano se registre con su carnet y reporte fuego o humo con foto y GPS. | Se instala el APK en el celular (ya compilado por Nicolás). |
| Túnel | (programa `cloudflared`) | Le da al celular una dirección `https://...trycloudflare.com` para llegar al backend del notebook desde cualquier red. | `cloudflared tunnel --url http://localhost:8100` |

**Regla de oro del sistema:** la decisión final siempre es de una persona. Una alerta (de la cámara o de un ciudadano) entra como `PENDIENTE` y solo aparece en el mapa público cuando un operador la **confirma**.

---

## 2. La idea del montaje (por qué es simple)

Todo corre en **el mismo notebook**: backend, cámara, escritorio y mapa. Por eso el backend escucha solo en `127.0.0.1` (ese equipo), sin certificado, y el escritorio y la cámara lo encuentran en `http://localhost:8100`, que es el valor por defecto de ambos: **no hay que configurar direcciones ni variables de entorno**.

El único que viene "de afuera" es el celular, y para él se usa el **túnel de Cloudflare**, que le entrega HTTPS válido. Por eso **no hace falta copiar certificados ni la clave privada (`key.pem`)**. La clave privada nunca se comparte; si algún día se quiere HTTPS directo en la red local, cada equipo genera el suyo (sección 12).

---

## 3. Qué viene en Git y qué hay que pasar a mano

Antes de empezar, **Nicolás hace `git push` de todo** (código del backend, FireMap, app móvil, `demo.ps1` y esta guía) y **Benja hace `git pull`**.

| Qué | ¿Viene en Git? | Qué hacer |
|---|---|---|
| Código de backend, cámara, escritorio, FireMap, app móvil | Sí | `git pull` |
| `models\` (modelos de fuego y humo) | Sí | Tras el `git pull` revisar que existan `models\modelo_a_fire.onnx` y `models\modelo_b_smoke.onnx` (la cámara usa solo los `.onnx`, son 89 MB en total). Si faltan, copiarlos por pendrive o Drive. |
| `Videos de prueba\Fuego1.mp4` y `Humo1.mp4` | **No** (`.gitignore`) | Copiar la carpeta `Videos de prueba` por pendrive o Drive (≈9 MB). |
| `firewatch-project-mapa\data\bomberos\` (`stations.json`, `hydrants.json`, `meta.json`) | **No** (`.gitignore`) | Copiar esa carpeta entera (≈6 MB; la subcarpeta `raw` no hace falta). Sin ella el panel "Cerca de este foco" no muestra compañías ni grifos. Son datos de la SIG de Bomberos, de **uso académico**: solo entre nosotros, no se publican. |
| `.env` del backend (con las claves de NASA FIRMS y TomTom) | **No** (nunca se sube) | Nicolás envía las dos claves **por mensaje privado o pendrive**, y Benja crea su `.env` (sección 4.1). Nunca por un canal público ni dentro de Git. |
| `.env` de la cámara (con la clave de la cámara) | **No** | Se genera en el paso 4.2. |
| `.env` del Mapa 3D (`firewatch-project-mapa\.env`, con las mismas claves de NASA y TomTom) | **No** | Se crea en el paso 4.8. Las claves se pasan igual que las del backend. |
| Base de datos (`data\backend.db`) | **No** (`*.db`) | **No se copia.** Se crea sola al arrancar el backend, vacía y limpia. |
| Certificados (`*.pem`) | **No** | **No hacen falta** en este montaje. No se envía `key.pem`. |
| APK de la app móvil | No | Ya está instalado en el celular de Nicolás. |

---

## 4. Instalación (se hace una sola vez, mejor el lunes o martes)

Requisitos: Windows, Python 3 (**la misma versión que usa Nicolás**: comparen con `python --version`), conexión a internet y permiso para instalar `cloudflared`.

Todas las rutas siguientes parten desde la carpeta raíz del repositorio (`FireWatch`). Se usa **PowerShell**, una ventana por programa.

### 4.1 Backend

```powershell
cd firewatch-project-backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
```

Abrir el archivo `.env` y dejar **exactamente** estas líneas (reemplazando lo que traiga):

```
FIREWATCH_DB=data/backend.db
FIREWATCH_UPLOADS=data/alertas
ADMIN_PASSWORD=ELIGE_UNA_CLAVE_DE_10_O_MAS_CARACTERES
FIRMS_MAP_KEY=PEGAR_AQUI_LA_CLAVE_DE_NASA
TOMTOM_KEY=PEGAR_AQUI_LA_CLAVE_DE_TOMTOM
```

> **Importante:** **no pongas** una línea `FIREWATCH_CORS=` en este `.env`. Si no existe, el backend usa su lista por defecto, que ya permite la app móvil. Si la defines con solo el mapa, la app móvil queda bloqueada y muestra "No hay conexión con el servidor".

Arrancar el backend (este es el comando de siempre, y la variable le dice que hay un túnel delante):

```powershell
$env:FIREWATCH_PROXY_CONFIAR="1"
python -m app.servidor
```

Debe decir que escucha en `http://127.0.0.1:8100`. **Dejar esta ventana abierta.**

Comprobación rápida, en el navegador:

- `http://localhost:8100/salud` debe responder algo con `ok`.
- `http://localhost:8100/publico/estado` debe responder `{"firms":true,"trafico":true,"cerca":true}`. Si alguno sale `false`, falta una clave o la carpeta de bomberos.
- `http://localhost:8100/mapa/` debe abrir el mapa público.

Si faltó el OCR del carnet (solo importa si se va a mostrar el registro): `pip install rapidocr-onnxruntime` con el `.venv` activo.

### 4.2 Registrar la cámara y sacar su clave

El backend solo acepta alertas de cámaras registradas. La clave **se muestra una sola vez**, así que cópiala al tiro.

1. Abrir `http://localhost:8100/docs` (la documentación interactiva del backend).
2. Abrir `POST /login`, **Try it out**, y enviar `{"username": "admin", "password": "LA_CLAVE_QUE_PUSISTE_EN_ADMIN_PASSWORD"}`. Copiar el `token` de la respuesta.
3. Arriba a la derecha, botón **Authorize**, pegar el token y aceptar.
4. Abrir `POST /camaras`, **Try it out**, enviar `{"camara_id": "cam_1", "nombre": "cam_1"}`.
5. Copiar el valor de `clave` de la respuesta.

### 4.3 Cámara

En otra ventana de PowerShell (con tu entorno de la cámara, por ejemplo `.venv-camara`):

```powershell
cd firewatch-project-camara
pip install -r requirements.txt
copy .env.example .env
```

Abrir `firewatch-project-camara\.env` y dejarlo así:

```
FIREWATCH_API_URL=http://localhost:8100
FIREWATCH_KEY_CAM_1=PEGAR_AQUI_LA_CLAVE_DEL_PASO_4.2
```

Arrancar:

```powershell
python main_multicamera.py
```

En el panel, **➕ Agregar → Archivo / URL**, y poner:

- Fuente: la ruta del video, por ejemplo `C:\...\Videos de prueba\Fuego1.mp4`
- Nombre: `cam_1` (tiene que coincidir con la clave del paso 4.2)
- Ubicación: `Plaza de Armas, Santiago`, coordenadas `-33.4372, -70.6506`

El panel debe decir **"Backend: conectado"**. Si dice "clave rechazada", la clave está mal copiada (ver sección 10).

### 4.4 Escritorio

En otra ventana de PowerShell:

```powershell
cd firewatch-project-desktop
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python main.py
```

Iniciar sesión con `admin` y la clave del `ADMIN_PASSWORD`. No hace falta ninguna variable de entorno porque busca el backend en `http://127.0.0.1:8100` por defecto.

### 4.5 Usuario ciudadano de prueba (para el celular)

Como la base de datos empieza vacía, hay que crear la cuenta que usará el celular. **Hazlo después de haber arrancado el backend al menos una vez**: el backend crea a `admin` solo cuando no hay ningún usuario, así que si creas primero a `demo`, `admin` nunca se crea. Con el `.venv` del backend activo, en `firewatch-project-backend`:

```powershell
python tools\crear_ciudadano_demo.py
```

Crea el usuario **`demo`** con la contraseña **`demo-firewatch-1`** (también se puede elegir otro con `--nombre` y `--clave`). Es una cuenta de prueba: sirve para mostrar la app sin hacer el registro con carnet en vivo.

### 4.6 Túnel para el celular

Instalar una sola vez:

```powershell
winget install Cloudflare.cloudflared
```

**Cerrar esa ventana y abrir una nueva** (si no, no reconoce el comando). Luego, con el backend ya corriendo:

```powershell
cloudflared tunnel --url http://localhost:8100
```

Si dice que `cloudflared` no existe, usar la ruta completa:

```powershell
& "C:\Program Files (x86)\cloudflared\cloudflared.exe" tunnel --url http://localhost:8100
```

Muestra una dirección como `https://algo-raro-aqui.trycloudflare.com`. **Esa dirección cambia cada vez que se reinicia el túnel.** Un mensaje de error final sobre "DNS local resolver" es normal y no afecta si dice `Registered tunnel connection`.

Prueba: en el celular, abrir esa dirección con `/publico/estado` al final; debe mostrar el mismo JSON de arriba.

### 4.7 Celular

En la app, en la pantalla de inicio de sesión, tocar **"Servidor"**, pegar la dirección del túnel (sin `/` al final) y guardar. Entrar con `demo` / `demo-firewatch-1`.

### 4.8 Mapa 3D con simulación (`firewatch-project-mapa`)

Es el mapa grande del operador. Además del clima y los focos de la NASA, **muestra en el mapa las alertas del backend** (rojo = pendiente, naranja = confirmada, gris = falso positivo) y, al tocar una, ofrece **Acercar al foco**, **Ruta de bomberos** y **Simular propagación**; también tiene el botón **Continuación probable (M2)**. Es lo que respalda las láminas 8 y 13. Corre con su propio servidor y **no necesita instalar paquetes** (solo Python 3.8 o superior).

1. Crear su `.env`:
   ```powershell
   cd firewatch-project-mapa
   copy .env.example .env
   ```
   Abrirlo y pegar `FIRMS_MAP_KEY` y `TOMTOM_KEY` (las mismas del backend). `DMC_USUARIO` y `DMC_TOKEN` (estaciones de la Dirección Meteorológica) son opcionales: sin ellas las 11 estaciones aparecen en gris y el resto funciona.
2. Arrancar y abrir `http://localhost:8080`:
   ```powershell
   python server.py
   ```
3. En el panel **"Alertas"** del mapa, la dirección del backend ya viene como `http://localhost:8100`. Iniciar sesión con `admin`. **Sin esa sesión, el botón M2 no funciona**, porque el modelo corre en el backend.
4. Para probar: tener una alerta en el escritorio (de la cámara o del celular), tocarla en el mapa y usar **Simular propagación** o **Continuación probable (M2)**.

Necesita internet (clima, satélites, tráfico). No hace falta copiar `firewatch-project-mapa\data\firewatch.db` (es el archivo histórico, de 67 MB y opcional).

---

## 5. Referencia rápida: cómo levantar y apagar cada cosa

Cada programa va en **su propia ventana de PowerShell**, desde la carpeta raíz del repositorio (`FireWatch`). Orden de encendido: **backend, túnel, escritorio, cámara**. Para apagar, `Ctrl+C` en la ventana (o cerrar la ventana de la aplicación), empezando por el túnel.

> **Atajo: `demo.ps1`.** En la raíz del repositorio hay un script que levanta todo esto en ese orden, cada programa en su propia ventana (backend, túnel, escritorio, cámara y Mapa 3D), espera a que cada uno responda, copia al portapapeles la dirección del túnel y abre en el navegador el mapa público y el Mapa 3D. El mapa público **no es un proceso aparte**: lo sirve el backend, así que el script solo abre su dirección.
>
> ```powershell
> powershell -ExecutionPolicy Bypass -File .\demo.ps1                       # levanta todo
> powershell -ExecutionPolicy Bypass -File .\demo.ps1 -CrearCiudadanoDemo   # además crea demo / demo-firewatch-1
> powershell -ExecutionPolicy Bypass -File .\demo.ps1 -SinCamara -SinMapa3D # sin esas partes
> powershell -ExecutionPolicy Bypass -File .\demo.ps1 -Detener              # cierra lo que abrió
> ```
>
> Antes de abrir nada revisa que existan el `.venv` y el `.env` del backend, las claves, y la carpeta de bomberos, y avisa si falta algo. **Requiere haber hecho antes la instalación de la sección 4** (entornos, `.env`, clave de la cámara). Si algo no abre, la ventana de ese programa muestra el error.

### Backend (el centro del sistema)

```powershell
cd firewatch-project-backend
.\.venv\Scripts\Activate.ps1
$env:FIREWATCH_PROXY_CONFIAR="1"
python -m app.servidor
```

- **Listo cuando:** dice que escucha en `http://127.0.0.1:8100`, y `http://localhost:8100/salud` responde en el navegador.
- `FIREWATCH_PROXY_CONFIAR` vale solo para esa ventana: si se cierra y se abre otra, hay que volver a escribirla.
- La primera vez, si `ADMIN_PASSWORD` está vacío en el `.env`, imprime la clave de `admin` **una sola vez** (ver sección 6).
- Si el backend se apaga, la cámara guarda las alertas y reintenta cada 10 segundos, y el escritorio avisa que perdió la conexión.

### Túnel (para que el celular llegue al backend)

```powershell
cloudflared tunnel --url http://localhost:8100
```

- **Listo cuando:** muestra una dirección `https://....trycloudflare.com` y la línea `Registered tunnel connection`.
- La dirección **cambia cada vez** que se reinicia: hay que pegarla de nuevo en "Servidor" de la app del celular.
- Si `cloudflared` no se reconoce, abrir una ventana nueva o usar `& "C:\Program Files (x86)\cloudflared\cloudflared.exe" tunnel --url http://localhost:8100`.
- Se apaga con `Ctrl+C`. Mientras esté encendido, el backend es accesible desde internet.

### Escritorio (el operador)

```powershell
cd firewatch-project-desktop
.\.venv\Scripts\Activate.ps1
python main.py
```

- **Listo cuando:** abre la ventana de inicio de sesión. Entrar con `admin` y su clave (sección 6).
- No necesita variables de entorno: busca el backend en `http://127.0.0.1:8100`.
- Si dice "No hay conexión con el servidor FireWatch", el backend no está corriendo.

### Cámara

```powershell
cd firewatch-project-camara
& "$HOME\.venv-camara\Scripts\Activate.ps1"     # o el entorno que use Benja para la cámara
python main_multicamera.py
```

- **Listo cuando:** el panel dice **"Backend: conectado"** y `cam_1` muestra el video con los recuadros de los modelos.
- Necesita el `.env` de la cámara con `FIREWATCH_API_URL=http://localhost:8100` y `FIREWATCH_KEY_CAM_1=<clave>` (paso 4.2 y 4.3).
- Si el backend aún no estaba arriba cuando se abrió, no importa: las alertas quedan en cola y se envían solas cuando responda.

### Mapa público

No se levanta aparte: lo sirve el backend. Abrir `http://localhost:8100/mapa/` en el notebook, o la dirección del túnel con `/mapa/` al final desde otro dispositivo. Se actualiza solo.

### Mapa 3D (simulación y rutas)

```powershell
cd firewatch-project-mapa
python server.py
```

- **Listo cuando:** `http://localhost:8080` carga el mapa 3D y el panel "Estado de las fuentes" muestra las fuentes cargadas.
- No usa el `.venv` del backend: solo necesita Python.
- En el panel "Alertas" hay que iniciar sesión con `admin` (backend en `http://localhost:8100`) para ver las alertas y usar M2.
- Se apaga con `Ctrl+C`.

### App móvil

No se levanta: ya está instalada en el celular. Se abre, se toca **"Servidor"**, se pega la dirección del túnel (sin `/` al final) y se entra con `demo` / `demo-firewatch-1`.

---

## 6. Usuarios y cuentas: qué hay que crear

La base de datos empieza vacía, así que hay que dejar listas estas cuentas. Hay cuatro tipos de usuario:

| Rol | Para qué sirve | Dónde se usa |
|---|---|---|
| `ADMIN` | Todo: confirma y descarta alertas, crea usuarios y registra cámaras. | Escritorio y `http://localhost:8100/docs` |
| `OPERADOR` | Confirma y descarta alertas. | Escritorio |
| `BOMBERO` | Solo mira las alertas (el servidor rechaza si intenta resolverlas). | Escritorio |
| `CIUDADANO` | Solo reporta desde la app móvil. **No ve alertas, cámaras ni reportes de otros.** | App móvil |

### El administrador (`admin`): se crea solo

La primera vez que arranca el backend con la base vacía, crea el usuario **`admin`** con la clave que pusiste en `ADMIN_PASSWORD` del `.env`. Si ese campo está vacío, genera una clave al azar y la imprime **una sola vez** en la ventana del backend: cópiala en ese momento.

> **Ojo:** `ADMIN_PASSWORD` solo se usa cuando la base de datos todavía no tiene usuarios. Si ya arrancó una vez y después cambias esa línea del `.env`, **no cambia la clave**. Para cambiarla estando dentro del sistema, ver "Cambiar una clave" más abajo. Si no hay nada que perder, también se puede cerrar el backend, borrar `firewatch-project-backend\data\backend.db` y arrancar de nuevo (se crea todo desde cero y habrá que repetir los pasos 4.2 y 4.5).

Para la demo **alcanza con `admin`** (puede confirmar y descartar).

### Un operador o un bombero (opcional)

Con el backend corriendo, en `http://localhost:8100/docs`:

1. `POST /login` con `admin` y su clave, copiar el `token` y usar **Authorize** (igual que en el paso 4.2).
2. `POST /usuarios`, **Try it out**, y enviar por ejemplo:

```json
{
  "username": "operador1",
  "password": "una-clave-de-8-o-mas",
  "nombre_completo": "Operador de la demo",
  "rol": "OPERADOR"
}
```

`rol` puede ser `ADMIN`, `OPERADOR` o `BOMBERO`. El usuario debe tener al menos 3 caracteres y la clave al menos 8.

### La cámara (clave de `cam_1`)

La cámara no es un usuario: tiene una **clave propia** que entrega `POST /camaras` (paso 4.2). Se muestra una sola vez y va en `firewatch-project-camara\.env` como `FIREWATCH_KEY_CAM_1`. No existe una forma de volver a ver esa clave; si se pierde, se registra otra cámara con otro id (por ejemplo `cam_2`, con `FIREWATCH_KEY_CAM_2`).

### El ciudadano de prueba (para el celular)

```powershell
cd firewatch-project-backend
.\.venv\Scripts\Activate.ps1
python tools\crear_ciudadano_demo.py
```

Crea `demo` / `demo-firewatch-1`. Se puede elegir otro nombre y clave con `--nombre` y `--clave`. Los ciudadanos reales se registran desde la app con la verificación del carnet.

### Cambiar una clave

Con la sesión iniciada en `/docs`, `POST /usuarios/yo/clave` con `{"actual": "...", "nueva": "..."}` (mínimo 8 caracteres, distinta de la actual). Cierra las demás sesiones de ese usuario.

### Después de la demo

Cambiar la clave de `admin`, borrar o cambiar la cuenta `demo` y no dejar cuentas con datos personales en la base que se entregue.

---

## 7. El día de la demo: orden de encendido

Lo ideal es dejarlo todo **encendido y probado antes de que empiece la presentación**.

1. **Internet:** conectar el notebook al **hotspot de un celular** (no al wifi del instituto, que puede bloquear el túnel). Es necesario para el mapa, el tráfico, la NASA y el túnel.
2. **Backend:** ventana 1 → `$env:FIREWATCH_PROXY_CONFIAR="1"` y `python -m app.servidor`.
3. **Túnel:** ventana 2 → `cloudflared tunnel --url http://localhost:8100`. Copiar la dirección nueva.
4. **Celular:** pegar la dirección nueva en "Servidor" de la app e iniciar sesión.
5. **Escritorio:** ventana 3 → `python main.py`, iniciar sesión como `admin`.
6. **Cámara:** ventana 4 → `python main_multicamera.py`, con el video `Fuego1.mp4` cargado como `cam_1`, **pausado o sin iniciar** hasta que se llegue a ese momento de la demo.
7. **Mapa público:** abrir `http://localhost:8100/mapa/` en el navegador.
   - Opcional, para mostrar la simulación: en otra ventana, `cd firewatch-project-mapa` y `python server.py`; abrir `http://localhost:8080` e iniciar sesión con `admin` en el panel «Alertas».
8. Si hay alertas viejas de pruebas, dejar la lista limpia (sin borrar el historial):
   `python tools\limpiar_pendientes.py` (en `firewatch-project-backend`, con el backend corriendo; pide la clave de `admin`).

---

## 8. Guion de la demo (3 a 4 minutos)

1. **La cámara detecta.** Mostrar el panel con el video de fuego: aparecen los recuadros de los modelos y la confirmación "3 de 5 cuadros". Decir que no alerta por un solo cuadro, para evitar falsas alarmas.
2. **Llega la alerta.** En el escritorio aparece la alerta pendiente con la foto, la hora, la cámara y la ubicación. Decir que la decisión final es de la persona.
3. **El operador confirma.** Clic en **Confirmar alerta**.
4. **Mapa público.** Abrir el mapa: el incendio confirmado aparece en la lista y en el mapa; tocar **Acercar al foco** y **Cerca de este foco** para mostrar las compañías de bomberos y grifos más próximos.
5. **Reporte ciudadano.** Con el celular, en la pantalla de cámara, elegir **fuego**, sacar la foto y enviar. En el escritorio aparece como **"REPORTE CIUDADANO"**. Confirmarlo o descartarlo, y mostrar en **"Mis reportes"** del celular cómo cambia el estado (confirmado o descartado, sin mostrar el motivo).
6. **Cierre.** Decir que el registro real exige el carnet (OCR automático, las fotos no se guardan, solo el RUT enmascarado y su hash), y mostrar la captura si el tiempo alcanza.

**Opcional, si sobra tiempo (1 minuto):** en el Mapa 3D (`http://localhost:8080`), ya abierto y con la sesión de `admin` iniciada antes de empezar, tocar la alerta confirmada y mostrar **Acercar al foco**, **Ruta de bomberos** y **Continuación probable (M2)**. Es lo que muestran las láminas 8 y 13.

Plan B si algo falla en vivo: pasar el **video de respaldo** y las **capturas** de la lámina 8.

---

## 9. Checklist antes de presentar (probar el martes con el celular real)

- [ ] `/publico/estado` devuelve `firms`, `trafico` y `cerca` en `true`.
- [ ] El panel de la cámara dice **"Backend: conectado"**.
- [ ] La alerta de la cámara llega al escritorio en pocos segundos.
- [ ] Al confirmarla, aparece en el mapa público en menos de 30 segundos.
- [ ] Una alerta **descartada** no aparece en el mapa.
- [ ] Desde el celular (con datos móviles y con wifi) el reporte llega al escritorio como "REPORTE CIUDADANO".
- [ ] "Mis reportes" muestra el estado correcto.
- [ ] El proyector, el cable o adaptador y el hotspot funcionan.
- [ ] Tener a mano el video de respaldo y las capturas.

---

## 10. Problemas frecuentes

| Síntoma | Causa probable | Solución |
|---|---|---|
| `ModuleNotFoundError: bcrypt` o `fastapi` | Se está usando el Python global y no el `.venv` | Activar `.\.venv\Scripts\Activate.ps1` antes de `python` |
| `/app/` responde `{"detail":"Not Found"}` | No existe la carpeta compilada de la app (`firewatch-project-movil\dist`) | Solo afecta a la versión de navegador. Con el APK no se usa. Para generarla: `npm install` y `npm run build` en esa carpeta, y reiniciar el backend. |
| App móvil: "No hay conexión con el servidor" | Túnel caído, dirección mal copiada, o `FIREWATCH_CORS` definido en el `.env` | Probar `/publico/estado` desde el navegador del celular. Revisar que la dirección sea exacta, sin `/` al final. Borrar la línea `FIREWATCH_CORS` del `.env` y reiniciar el backend. |
| Escritorio: "No hay conexión con el servidor FireWatch" | Backend apagado, o apunta a otra dirección | Revisar que el backend esté corriendo. No definir `FIREWATCH_API` si todo corre en el mismo notebook. |
| Cámara: "clave rechazada" | La clave está mal copiada o es de otra base de datos | La clave se muestra una sola vez. Registrar la cámara con otro id (por ejemplo `cam_2`) en `POST /camaras` y usar `FIREWATCH_KEY_CAM_2`, o borrar `data\backend.db` y repetir desde 4.1. |
| `cloudflared` no se reconoce | La ventana de PowerShell es anterior a la instalación | Abrir una ventana nueva, o usar la ruta completa (ver 4.6). |
| El túnel no conecta en el instituto | El wifi institucional bloquea el puerto del túnel | Conectar el notebook al hotspot de un celular. |
| El celular dejó de funcionar tras reiniciar el túnel | La dirección del túnel cambió | Pegar la dirección nueva en "Servidor" de la app. |
| Registro con carnet: "No encontré la zona de lectura" | La foto del dorso salió borrosa o con reflejos | En la pantalla de foto, usar el botón **"Usar la cámara del teléfono (más nítida)"**, con buena luz y sin flash. |
| Registro responde 503 | Falta el OCR | `pip install rapidocr-onnxruntime` en el `.venv` del backend y reiniciar. |
| Lista llena de alertas viejas | Quedaron de pruebas | `python tools\limpiar_pendientes.py` (las marca resueltas, no borra el historial). |
| Windows pregunta por el Firewall | Primera vez que Python o el túnel usan la red | Permitir en redes privadas. |
| `Address already in use` / puerto 8100 ocupado | Quedó otro backend abierto | Cerrar la ventana anterior o reiniciar el notebook. |

---

## 11. Seguridad y cierre

- **El túnel deja el backend accesible desde internet.** Úsenlo solo durante la demo y ciérrenlo con `Ctrl+C` al terminar.
- Las claves de NASA y TomTom, el `.env`, la base de datos y `*.pem` **nunca** se suben a Git (ya están en `.gitignore`). No las pegues en lámina, captura ni chat público.
- Antes de la entrega final: cambiar la contraseña de `admin`, borrar o cambiar la cuenta `demo` y borrar cualquier cuenta con datos personales.
- Los datos de bomberos son de uso académico: no se redistribuyen.
- La verificación del carnet comprueba que el RUT sea válido, que coincida entre el frente y el dorso, y que la zona de lectura (MRZ) sea consistente. **No prueba que quien se registra sea el dueño del carnet** (faltaría una prueba de vida o validar con el Registro Civil). Es un límite conocido y está declarado.

---

## 12. Opcional: HTTPS directo en la red local (no necesario para la demo)

Solo si algún día la cámara, el escritorio o el celular van en **otro equipo** de la misma red. En el equipo del backend, con el `.venv` activo:

```powershell
python tools\generar_certificado.py --ip LA_IP_DEL_EQUIPO
```

Crea `certs\cert.pem` (público) y `certs\key.pem` (**privado: no se comparte**). En el `.env` del backend:

```
FIREWATCH_HOST=0.0.0.0
FIREWATCH_SSL_CERT=certs/cert.pem
FIREWATCH_SSL_KEY=certs/key.pem
```

A los otros equipos se les pasa **solo `cert.pem`**, y se configuran así:

- Escritorio: `$env:FIREWATCH_API="https://LA_IP:8100"` y `$env:FIREWATCH_CA_BUNDLE="C:\ruta\cert.pem"`.
- Cámara (`.env`): `FIREWATCH_API_URL=https://LA_IP:8100` y `FIREWATCH_CA_BUNDLE=C:\ruta\cert.pem`.
- Túnel: `cloudflared tunnel --url https://localhost:8100 --no-tls-verify`.

El certificado solo vale para `localhost`, `127.0.0.1` y la IP indicada: si la IP cambia, se genera de nuevo con `--forzar`.

---

## 13. Dónde está el detalle

- `firewatch-project-backend\README.md` y `CONTRATO_API.md`: rutas, errores, seguridad, verificación del carnet.
- `firewatch-project-camara\README.md`: cómo decide la cámara y límites de los modelos.
- `firewatch-project-desktop\README.md`: el escritorio.
- `firewatch-project-movil\README.md`: la app móvil y cómo compilar el APK.

---

## 14. Enlaces útiles

### Direcciones locales (con todo encendido en el notebook)

| Qué | Dirección |
|---|---|
| Mapa público | `http://localhost:8100/mapa/` |
| Mapa 3D (simulación y rutas) | `http://localhost:8080` |
| Documentación interactiva del backend (login, crear usuarios y cámaras) | `http://localhost:8100/docs` |
| Estado del backend | `http://localhost:8100/salud` |
| Estado de las fuentes del mapa público (debe dar `firms`, `trafico` y `cerca` en `true`) | `http://localhost:8100/publico/estado` |
| Mapa público desde el celular | `https://LA-DIRECCION-DEL-TUNEL/mapa/` |
| Comprobar el túnel desde el celular | `https://LA-DIRECCION-DEL-TUNEL/publico/estado` |

### Descargas e instalación (por si falta algo en el notebook)

| Qué | Dónde |
|---|---|
| Python | https://www.python.org/downloads/ |
| Git | https://git-scm.com/downloads |
| Repositorio de FireWatch | https://github.com/SirSkeleton/FireWatch |
| `cloudflared` (túnel). Se instala con `winget install Cloudflare.cloudflared` | https://github.com/cloudflare/cloudflared/releases |
| Node.js (solo si hay que recompilar la app móvil) | https://nodejs.org |
| Android Studio (solo si hay que recompilar el APK) | https://developer.android.com/studio |

### Claves de las APIs (gratuitas), por si hay que sacar una nueva

| Clave | Dónde se pide | Dónde se pega |
|---|---|---|
| `FIRMS_MAP_KEY` (focos de calor NASA) | https://firms.modaps.eosdis.nasa.gov/api/map_key/ | `.env` del backend y `.env` del Mapa 3D |
| `TOMTOM_KEY` (tráfico y rutas) | https://developer.tomtom.com | `.env` del backend y `.env` del Mapa 3D |
| `DMC_USUARIO` y `DMC_TOKEN` (estaciones meteorológicas, opcional) | https://climatologia.meteochile.gob.cl (sección de web services) | `.env` del Mapa 3D |

### Fuentes de datos que usa el sistema (para citar o para responder preguntas)

| Fuente | Se usa en | Dónde |
|---|---|---|
| OpenStreetMap, vía OpenFreeMap | Mapa base, calles, edificios | https://openfreemap.org |
| NASA FIRMS | Focos de calor satelitales | https://firms.modaps.eosdis.nasa.gov |
| TomTom | Tráfico en vivo y rutas | https://developer.tomtom.com |
| Open-Meteo | Viento, temperatura y humedad | https://open-meteo.com |
| Dirección Meteorológica de Chile | Estaciones meteorológicas | https://climatologia.meteochile.gob.cl |

Las atribuciones completas de cada fuente están en `firewatch-project-mapa\README.md`.
