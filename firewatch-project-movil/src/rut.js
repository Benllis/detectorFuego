// RUT chileno: limpieza, dígito verificador (módulo 11) y formato. Misma regla que usa el servidor.
export function limpiarRut(t) {
  return String(t || '').replace(/[^0-9kK]/g, '').toUpperCase().slice(0, 9);
}

export function dvRut(cuerpo) {
  let suma = 0, f = 2;
  for (let i = cuerpo.length - 1; i >= 0; i--) {
    suma += Number(cuerpo[i]) * f;
    f = f === 7 ? 2 : f + 1;
  }
  const r = 11 - (suma % 11);
  return r === 11 ? '0' : r === 10 ? 'K' : String(r);
}

export function rutValido(t) {
  const s = limpiarRut(t);
  if (!/^\d{7,8}[0-9K]$/.test(s)) return false;
  return dvRut(s.slice(0, -1)) === s[s.length - 1];
}

/** Da formato mientras se escribe: 12345678K -> 12.345.678-K */
export function formatearRut(t) {
  const s = limpiarRut(t);
  if (s.length < 2) return s;
  const cuerpo = s.slice(0, -1).replace(/\B(?=(\d{3})+(?!\d))/g, '.');
  return `${cuerpo}-${s[s.length - 1]}`;
}
