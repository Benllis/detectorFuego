// Cliente de la API de FireWatch (ver firewatch-project-backend/CONTRATO_API.md §5c).
import { Capacitor } from '@capacitor/core';

const K_SERVER = 'fw_server', K_TOKEN = 'fw_token', K_USER = 'fw_user';
const guardar = (k, v) => { try { v == null ? localStorage.removeItem(k) : localStorage.setItem(k, v); } catch { /* sin almacenamiento */ } };
const leer = (k) => { try { return localStorage.getItem(k); } catch { return null; } };

export const esNativa = () => Capacitor.isNativePlatform();

/** Dirección del servidor. En la app instalada hay que configurarla; en el navegador, si la página la sirve el propio backend (/app), es su mismo origen. */
export function getServer() {
  const v = leer(K_SERVER);
  if (v) return v;
  if (esNativa()) return '';
  return import.meta.env.DEV ? (import.meta.env.VITE_API_URL || 'https://localhost:8100') : location.origin;
}
export function setServer(v) {
  guardar(K_SERVER, String(v || '').trim().replace(/\/+$/, '') || null);
}

export class ApiError extends Error {
  constructor(msg, status) { super(msg); this.status = status; }
}

// ── sesión ─────────────────────────────────────────────────────────────
const oyentes = new Set();
export const sesion = () => ({ token: leer(K_TOKEN), usuario: leer(K_USER) });
export function suscribir(fn) { oyentes.add(fn); return () => oyentes.delete(fn); }
function avisar() { oyentes.forEach((f) => f(sesion())); }
export function cerrarSesion() { guardar(K_TOKEN, null); guardar(K_USER, null); avisar(); }

async function pedir(metodo, ruta, { json, form, auth = true, ms = 30000 } = {}) {
  const base = getServer();
  if (!base) throw new ApiError('Falta la dirección del servidor. Tócala en "Servidor" e ingrésala.', 0);
  const headers = {};
  const { token } = sesion();
  if (auth && token) headers.Authorization = `Bearer ${token}`;
  let body;
  if (json) { headers['Content-Type'] = 'application/json'; body = JSON.stringify(json); }
  if (form) body = form;
  const ctl = new AbortController();
  const t = setTimeout(() => ctl.abort(), ms);
  let r;
  try {
    r = await fetch(base + ruta, { method: metodo, headers, body, signal: ctl.signal });
  } catch (e) {
    throw new ApiError(e.name === 'AbortError'
      ? 'El servidor tardó demasiado en responder. Intenta de nuevo.'
      : 'No hay conexión con el servidor. Revisa tu internet y la dirección del servidor.', 0);
  } finally { clearTimeout(t); }
  let datos = null;
  try { datos = await r.json(); } catch { /* sin cuerpo JSON */ }
  if (!r.ok) {
    if (r.status === 401 && auth && token) cerrarSesion();
    throw new ApiError((datos && datos.error) || `Error ${r.status}`, r.status);
  }
  return datos;
}

export async function ping() { return pedir('GET', '/salud', { auth: false, ms: 8000 }); }

export async function login(nombre, password) {
  const d = await pedir('POST', '/login', { json: { username: nombre, password }, auth: false });
  if (d.rol !== 'CIUDADANO') {
    throw new ApiError('Esta app es solo para ciudadanos. El personal de FireWatch usa el programa de escritorio.', 403);
  }
  guardar(K_TOKEN, d.token); guardar(K_USER, nombre);
  avisar();
  return d;
}

export async function registro({ nombre, correo, rut, password }, frente, dorso) {
  const f = new FormData();
  f.append('metadata', JSON.stringify({ nombre, correo, rut, password }));
  f.append('frente', frente, 'frente.jpg');
  f.append('dorso', dorso, 'dorso.jpg');
  return pedir('POST', '/registro', { form: f, auth: false, ms: 90000 });   // el OCR del carnet puede tardar unos segundos
}

export async function enviarReporte(tipo, gps, foto) {
  const f = new FormData();
  f.append('metadata', JSON.stringify({ tipo, gps }));
  f.append('imagen', foto, 'foto.jpg');
  return pedir('POST', '/ciudadano/reporte', { form: f, ms: 60000 });
}
export const misReportes = () => pedir('GET', '/ciudadano/mis-reportes');
export const yo = () => pedir('GET', '/ciudadano/yo');
