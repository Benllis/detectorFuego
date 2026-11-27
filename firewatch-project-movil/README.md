# FireWatch · app móvil (ciudadanos)

App Ionic (React) + Capacitor para que cualquier persona registrada reporte un incendio con una foto.
Se abre en el navegador del teléfono o se instala como app Android (APK).

## Qué hace
1. **Registro**: nombre de usuario, correo, RUT, contraseña y dos fotos del carnet (frente y dorso). El servidor lee el carnet con OCR, comprueba que el RUT cuadra y descarta las fotos. Detalle y límites: `firewatch-project-backend/CONTRATO_API.md` §5c.
2. **Entrar**: nombre de usuario y contraseña.
3. **Reportar**: cámara en vivo, "veo fuego / veo humo", botón de captura y ubicación GPS. La foto llega al programa de escritorio como **REPORTE CIUDADANO** y la decide un operador (no pasa por el modelo de IA). Si la confirma, aparece en el mapa público (FireMap).
4. **Mis reportes**: estado de cada reporte (en revisión / confirmado / descartado). **Cuenta**: sus datos (RUT enmascarado) y cerrar sesión.

Solo cuentas de ciudadano pueden entrar: el personal usa el programa de escritorio, y un ciudadano no puede ver alertas, cámaras ni reportes de otros.

## Requisitos
- Node 18 o superior.
- Backend actualizado y con el OCR: `pip install rapidocr-onnxruntime` en el entorno del backend.

## 1. Probar en el navegador (la forma más rápida)
```
cd C:\proyectos\FireWatch\firewatch-project-movil
npm install
npm run build
```
Reinicia el backend: sirve esta app en **`https://IP-DEL-PC:8100/app/`** (la carpeta `dist`; otra ruta con `FIREWATCH_APP`). Ábrela en el teléfono (misma wifi), acepta el aviso del certificado una vez y da permiso de cámara y ubicación. La cámara solo funciona por HTTPS, y esa dirección ya lo es.

## 2. Instalar como app Android (APK)
Necesitas **Android Studio** (trae el SDK y Java) en tu PC.
```
npm install
npx cap add android        # solo la primera vez: crea la carpeta android
npm run android            # compila, sincroniza, añade permisos de cámara/GPS y abre Android Studio
```
En Android Studio: conecta el teléfono por USB con "depuración USB" activada y pulsa Run, o *Build > Build Bundle(s) / APK(s) > Build APK(s)* y pasa el `.apk` al teléfono.

### La app instalada necesita un servidor con certificado válido
Android no deja que una app se conecte a un servidor con certificado autofirmado (el que usa el backend en la red local), y además el teléfono con datos móviles está en otra red que el PC. Las dos cosas se resuelven con un túnel de Cloudflare, que da una dirección pública con certificado válido y no pide cuenta:
```
winget install Cloudflare.cloudflared
cloudflared tunnel --url https://localhost:8100 --no-tls-verify
```
Imprime algo como `https://palabras-al-azar.trycloudflare.com`. Esa dirección se escribe en la app, en **Servidor** (pantalla de entrada o pestaña Cuenta). Cambia cada vez que se reinicia el túnel.

Para el backend, en su `.env` o antes de arrancar: `FIREWATCH_PROXY_CONFIAR=1` (así los límites por IP usan la IP real del visitante y no la del túnel).

Ojo: mientras el túnel está encendido, el backend es accesible desde internet (el login limita intentos, pero no es para dejarlo permanente). Apágalo al terminar la demo.

## Desarrollo
- `npm run dev`: servidor de desarrollo en `http://localhost:5173` (apunta a `https://localhost:8100`, o a lo que pongas en `VITE_API_URL`). La cámara funciona en `localhost`. El backend ya permite los orígenes de la app (`https://localhost`, `capacitor://localhost`); para el servidor de desarrollo añade `http://localhost:5173` a `FIREWATCH_CORS`.
- `npm test`: pruebas de la validación del RUT.

## Estructura
- `src/api.js` cliente de la API (sesión, servidor configurable).
- `src/rut.js` validación y formato del RUT (misma regla que el servidor).
- `src/components/CamaraVista.jsx` cámara en vivo (con respaldo al selector de fotos del teléfono).
- `src/pages/` Login, Registro, Camara, Reportes, Cuenta.
