// Después de `npx cap add android`: añade al AndroidManifest los permisos de cámara y ubicación si faltan.
// La app usa la cámara dentro del WebView (getUserMedia) y el GPS para ubicar el reporte.
import { readFileSync, writeFileSync, existsSync } from 'node:fs';

const ruta = 'android/app/src/main/AndroidManifest.xml';
if (!existsSync(ruta)) { console.log('Todavía no existe la carpeta android: ejecuta primero  npx cap add android'); process.exit(0); }
let x = readFileSync(ruta, 'utf8');
const lineas = [
  '<uses-permission android:name="android.permission.INTERNET" />',
  '<uses-permission android:name="android.permission.CAMERA" />',
  '<uses-permission android:name="android.permission.ACCESS_FINE_LOCATION" />',
  '<uses-permission android:name="android.permission.ACCESS_COARSE_LOCATION" />',
  '<uses-feature android:name="android.hardware.camera" android:required="false" />',
  '<uses-feature android:name="android.hardware.location.gps" android:required="false" />',
];
const faltan = lineas.filter((l) => !x.includes(l.match(/android:name="([^"]+)"/)[1]));
if (faltan.length) {
  x = x.replace('</manifest>', '    ' + faltan.join('\n    ') + '\n</manifest>');
  writeFileSync(ruta, x);
  console.log('AndroidManifest actualizado:', faltan.length, 'línea(s) añadidas');
} else console.log('AndroidManifest ya tenía los permisos');
