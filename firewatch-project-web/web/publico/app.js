// FireWatch · Mapa público. Solo lectura: no hay sesión ni formularios.
// Datos: /publico/focos (incendios confirmados por un operador), /publico/firms (NASA) y /publico/trafico (TomTom),
// todos del mismo servidor que sirve esta página. Estaciones y grifos cercanos: OpenStreetMap vía Overpass.
(function () {
  'use strict';
  const $ = (id) => document.getElementById(id);
  const ESTILO = 'https://tiles.openfreemap.org/styles/liberty';
  const DEM = 'https://tiles.mapterhorn.com/tilejson.json';
  const SANTIAGO = { centro: [-70.65, -33.45], zoom: 8.5 };
  const CHILE = { centro: [-71.0, -35.5], zoom: 3.7 };
  const OVERPASS = ['https://overpass-api.de/api/interpreter', 'https://overpass.kumi.systems/api/interpreter'];
  const TIPOS = { FIRE: 'Fuego', SMOKE: 'Humo', CRITICAL: 'Fuego y humo' };

  let map, modo3d = false, focos = [], seleccion = null, cargado = false, cercaCargada = false;
  const estado = { firms: true, trafico: true };

  // ── utilidades ────────────────────────────────────────────────────
  function el(tag, clase, texto) {            // siempre textContent: lo que viene del servidor nunca se interpreta como HTML
    const n = document.createElement(tag);
    if (clase) n.className = clase;
    if (texto !== undefined) n.textContent = texto;
    return n;
  }
  function aviso(msg) {
    const t = $('aviso-red');
    if (!msg) { t.hidden = true; return; }
    t.textContent = msg; t.hidden = false;
    clearTimeout(aviso._t); aviso._t = setTimeout(() => { t.hidden = true; }, 7000);
  }
  function km(a, b) {                          // haversine, [lon, lat]
    const R = 6371, r = Math.PI / 180;
    const dLat = (b[1] - a[1]) * r, dLon = (b[0] - a[0]) * r;
    const x = Math.sin(dLat / 2) ** 2 + Math.cos(a[1] * r) * Math.cos(b[1] * r) * Math.sin(dLon / 2) ** 2;
    return 2 * R * Math.asin(Math.sqrt(x));
  }
  const fmtKm = (d) => (d < 1 ? Math.round(d * 1000) + ' m' : d.toFixed(1) + ' km');
  function hace(textoFecha) {                  // "2026-10-21 20:04:43" (hora del servidor) -> "hace 12 min"
    const t = Date.parse(textoFecha.replace(' ', 'T'));
    if (Number.isNaN(t)) return textoFecha;
    const m = Math.max(0, Math.round((Date.now() - t) / 60000));
    if (m < 1) return 'hace instantes';
    if (m < 60) return 'hace ' + m + ' min';
    if (m < 48 * 60) return 'hace ' + Math.round(m / 60) + ' h';
    return 'hace ' + Math.round(m / 1440) + ' días';
  }
  async function pedir(url, ms = 15000) {
    const ctl = new AbortController();
    const to = setTimeout(() => ctl.abort(), ms);
    try {
      const r = await fetch(url, { signal: ctl.signal, cache: 'no-store' });
      if (!r.ok) { const e = new Error('HTTP ' + r.status); e.status = r.status; throw e; }
      return await r.json();
    } finally { clearTimeout(to); }
  }
  const vacio = () => ({ type: 'FeatureCollection', features: [] });
  const punto = (lon, lat, props) => ({ type: 'Feature', properties: props, geometry: { type: 'Point', coordinates: [lon, lat] } });

  // ── mapa ──────────────────────────────────────────────────────────
  function iniciarMapa() {
    map = new maplibregl.Map({ container: 'map', style: ESTILO, center: SANTIAGO.centro, zoom: SANTIAGO.zoom, attributionControl: { compact: true } });
    map.addControl(new maplibregl.NavigationControl({ visualizePitch: true }), 'bottom-right');
    map.addControl(new maplibregl.ScaleControl({ unit: 'metric' }), 'bottom-left');
    map.on('error', (e) => { if (e && e.error && !cargado) aviso('No se pudo cargar el mapa base. Revisa tu conexión a internet.'); });
    map.on('load', alCargar);
  }

  function alCargar() {
    cargado = true;
    map.addSource('dem', { type: 'raster-dem', url: DEM });
    map.addSource('firms', { type: 'geojson', data: vacio() });
    map.addSource('focos', { type: 'geojson', data: vacio() });
    map.addSource('cerca', { type: 'geojson', data: vacio() });
    map.addSource('trafico', { type: 'raster', tileSize: 256, minzoom: 6, maxzoom: 17, attribution: 'Tráfico © TomTom',
      tiles: [location.origin + '/publico/trafico/{z}/{x}/{y}.png'] });
    map.addLayer({ id: 'trafico', type: 'raster', source: 'trafico', layout: { visibility: 'none' }, paint: { 'raster-opacity': 0.85, 'raster-saturation': -0.3 } });
    map.addLayer({ id: 'firms', type: 'circle', source: 'firms', paint: {
      'circle-radius': ['interpolate', ['linear'], ['zoom'], 3, 2.5, 8, 5, 13, 9],
      'circle-color': ['match', ['get', 'conf'], 'h', '#ff5a1f', 'n', '#ff8a3d', '#ffc08a'],
      'circle-opacity': 0.85, 'circle-stroke-width': 1, 'circle-stroke-color': '#fff' } });
    map.addLayer({ id: 'cerca', type: 'circle', source: 'cerca', paint: {
      'circle-radius': ['match', ['get', 'clase'], 'estacion', 9, 5],
      'circle-color': ['match', ['get', 'clase'], 'estacion', '#3b82f6', '#38bdf8'],
      'circle-stroke-width': 2, 'circle-stroke-color': '#fff' } });
    map.addLayer({ id: 'focos-halo', type: 'circle', source: 'focos', paint: { 'circle-radius': 22, 'circle-color': '#e5231b', 'circle-opacity': 0.22, 'circle-blur': 0.6 } });
    map.addLayer({ id: 'focos', type: 'circle', source: 'focos', paint: { 'circle-radius': 9, 'circle-color': '#e5231b', 'circle-stroke-width': 3, 'circle-stroke-color': '#fff' } });

    for (const capa of ['focos', 'firms', 'cerca']) {
      map.on('click', capa, (e) => abrirPopup(capa, e));
      map.on('mouseenter', capa, () => { map.getCanvas().style.cursor = 'pointer'; });
      map.on('mouseleave', capa, () => { map.getCanvas().style.cursor = ''; });
    }
    pulso();
    aplicarCapas();
    cargarFocos(); cargarFirms(); cargarEstado();
    setInterval(cargarFocos, 30000);
    setInterval(cargarFirms, 30 * 60000);
    setInterval(() => { if (focos.length) pintarLista(); }, 60000);
  }

  function pulso() {                           // late suave del halo; se apaga si el usuario prefiere menos movimiento
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    const t0 = performance.now();
    (function paso(t) {
      if (map.getLayer('focos-halo')) {
        const f = ((t - t0) % 1800) / 1800;
        map.setPaintProperty('focos-halo', 'circle-radius', 18 + 14 * f);
        map.setPaintProperty('focos-halo', 'circle-opacity', 0.30 * (1 - f));
      }
      requestAnimationFrame(paso);
    })(t0);
  }

  function abrirPopup(capa, e) {
    const f = e.features[0], p = f.properties, c = el('div');
    if (capa === 'focos') {
      c.append(el('div', 'pop-t', 'Incendio confirmado · ' + (TIPOS[p.tipo] || 'Incendio')));
      if (p.lugar) c.append(el('div', 'pop-m', p.lugar));
      c.append(el('div', 'pop-m', 'Confirmado por un operador ' + hace(p.confirmada)));
    } else if (capa === 'firms') {
      const conf = { h: 'alta', n: 'normal', l: 'baja' }[p.conf] || 'normal';
      c.append(el('div', 'pop-t', 'Foco de calor satelital (NASA)'));
      c.append(el('div', 'pop-m', 'Satélite ' + p.sat + ' · confianza ' + conf));
      c.append(el('div', 'pop-m', 'Detectado ' + p.fecha + ' ' + p.hora.slice(0, 2) + ':' + p.hora.slice(2) + ' UTC'));
      c.append(el('div', 'pop-m', 'No siempre es un incendio: puede ser una quema agrícola o industria.'));
    } else {
      c.append(el('div', 'pop-t', p.clase === 'estacion' ? (p.nombre || 'Estación de bomberos') : 'Grifo'));
      c.append(el('div', 'pop-m', 'A ' + fmtKm(Number(p.dist)) + ' del foco'));
      if (p.tel) c.append(el('div', 'pop-m', 'Teléfono: ' + p.tel));
    }
    new maplibregl.Popup({ offset: 12, closeButton: true }).setLngLat(f.geometry.coordinates.slice()).setDOMContent(c).addTo(map);
  }

  // ── vista 2D / 3D ─────────────────────────────────────────────────
  function vista(tres) {
    modo3d = tres;
    $('v2d').classList.toggle('on', !tres); $('v3d').classList.toggle('on', tres);
    $('v2d').setAttribute('aria-pressed', String(!tres)); $('v3d').setAttribute('aria-pressed', String(tres));
    if (!cargado) return;
    if (tres) {
      map.setTerrain({ source: 'dem', exaggeration: 1.4 });
      map.easeTo({ pitch: 62, bearing: -20, duration: 900 });
    } else {
      map.easeTo({ pitch: 0, bearing: 0, duration: 700 });
      map.once('moveend', () => { if (!modo3d) map.setTerrain(null); });
    }
  }

  // ── datos ─────────────────────────────────────────────────────────
  async function cargarFocos() {
    try {
      const j = await pedir('/publico/focos?horas=48');
      focos = j.items;
      map.getSource('focos').setData({ type: 'FeatureCollection', features: focos.map((f) => punto(f.gps[1], f.gps[0], { id: f.id, tipo: f.tipo, lugar: f.lugar, confirmada: f.confirmada })) });
      pintarLista();
      $('est-actualizado').textContent = 'Actualizado a las ' + new Date().toLocaleTimeString('es-CL', { hour: '2-digit', minute: '2-digit' });
    } catch (e) {
      aviso('No se pudo consultar los incendios confirmados. Se reintentará solo.');
    }
  }

  function pintarLista() {
    $('n-focos').textContent = String(focos.length);
    $('nota-focos').hidden = focos.length > 0 ? true : false;
    $('nota-focos').textContent = focos.length ? '' : 'No hay incendios confirmados en las últimas 48 horas. Un foco aparece aquí cuando un operador revisa la imagen de una cámara y confirma que es un incendio.';
    const ul = $('lista-focos'); ul.replaceChildren();
    for (const f of focos) {
      const li = el('li'); li.append(el('span', 't', (TIPOS[f.tipo] || 'Incendio') + (f.lugar ? ' · ' + f.lugar : '')));
      li.append(el('span', 'm', 'Confirmado ' + hace(f.confirmada)));
      const b = el('button', null, 'Acercar al foco'); b.type = 'button';
      b.addEventListener('click', () => acercar(f));
      li.append(b); ul.append(li);
    }
  }

  async function cargarFirms() {
    if (!estado.firms) return;
    try {
      const j = await pedir('/publico/firms', 30000);
      map.getSource('firms').setData({ type: 'FeatureCollection', features: j.items.map((r) => punto(r[1], r[0], { conf: r[2], frp: r[3], fecha: r[4], hora: r[5], sat: r[6] })) });
      $('est-firms').textContent = '(' + j.total + ' en 24 h)';
    } catch (e) {
      if (e.status === 503) { estado.firms = false; $('c-firms').checked = false; $('c-firms').disabled = true; $('est-firms').textContent = '(no disponible en este servidor)'; aplicarCapas(); }
      else { $('est-firms').textContent = '(sin datos ahora)'; }
    }
  }

  async function cargarEstado() {
    try {
      const s = await pedir('/publico/estado');
      if (!s.trafico) { estado.trafico = false; $('c-trafico').disabled = true; $('est-trafico').textContent = '(no disponible en este servidor)'; }
    } catch (_) { /* si falla, el tráfico simplemente no cargará */ }
  }

  // ── acercar al foco y lo que hay cerca ────────────────────────────
  function acercar(f) {
    seleccion = f;
    if (window.innerWidth <= 760) $('panel').classList.remove('abierto');
    map.flyTo({ center: [f.gps[1], f.gps[0]], zoom: 14.5, pitch: modo3d ? 62 : 0, duration: 1600 });
    cercanias(f);
  }

  async function overpass(consulta) {
    let ultimo;
    for (const url of OVERPASS) {
      const ctl = new AbortController(); const to = setTimeout(() => ctl.abort(), 25000);
      try {
        const r = await fetch(url, { method: 'POST', body: 'data=' + encodeURIComponent(consulta), headers: { 'Content-Type': 'application/x-www-form-urlencoded' }, signal: ctl.signal });
        if (!r.ok) throw new Error('HTTP ' + r.status);
        return await r.json();
      } catch (e) { ultimo = e; } finally { clearTimeout(to); }
    }
    throw ultimo;
  }

  async function cercanias(f) {
    const caja = $('cercanias'), cuerpo = $('cercanias-cuerpo');
    caja.hidden = false; cuerpo.replaceChildren(el('span', null, 'Buscando estaciones de bomberos y grifos…'));
    map.getSource('cerca').setData(vacio()); cercaCargada = false;
    const [lat, lon] = f.gps;
    const q = `[out:json][timeout:25];(nwr["amenity"="fire_station"](around:8000,${lat},${lon});node["emergency"="fire_hydrant"](around:1500,${lat},${lon}););out center tags;`;
    try {
      const d = await overpass(q);
      if (!seleccion || seleccion.id !== f.id) return;     // el usuario ya eligió otro foco
      const origen = [lon, lat], est = [], gri = [];
      for (const e of d.elements || []) {
        const c = e.center || (e.type === 'node' ? { lat: e.lat, lon: e.lon } : null);
        if (!c) continue;
        const t = e.tags || {}, dist = km(origen, [c.lon, c.lat]);
        if (t.amenity === 'fire_station') est.push({ nombre: t.name || t['name:es'] || 'Estación de bomberos', tel: t.phone || t['contact:phone'] || '', lon: c.lon, lat: c.lat, dist });
        else if (t.emergency === 'fire_hydrant') gri.push({ lon: c.lon, lat: c.lat, dist });
      }
      est.sort((a, b) => a.dist - b.dist); gri.sort((a, b) => a.dist - b.dist);
      if ($('c-cerca').checked) {
        map.getSource('cerca').setData({ type: 'FeatureCollection', features: [
          ...est.slice(0, 5).map((s) => punto(s.lon, s.lat, { clase: 'estacion', nombre: s.nombre, tel: s.tel, dist: s.dist })),
          ...gri.slice(0, 40).map((g) => punto(g.lon, g.lat, { clase: 'grifo', dist: g.dist }))] });
        cercaCargada = true;
      }
      cuerpo.replaceChildren();
      cuerpo.append(el('div', 'pop-t', 'Estaciones de bomberos más cercanas'));
      if (!est.length) cuerpo.append(el('div', null, 'No hay estaciones mapeadas en 8 km a la redonda.'));
      for (const s of est.slice(0, 3)) {
        const fila = el('div', 'cerc-item'); fila.append(el('span', null, s.nombre), el('span', null, fmtKm(s.dist))); cuerpo.append(fila);
      }
      const g = el('div', null, gri.length ? gri.length + ' grifo(s) en 1,5 km; el más cercano a ' + fmtKm(gri[0].dist) + '.' : 'No hay grifos mapeados en 1,5 km.');
      g.style.marginTop = '.5rem'; cuerpo.append(g);
      cuerpo.append(el('div', 'nota', 'Datos de OpenStreetMap: pueden estar incompletos.'));
    } catch (e) {
      cuerpo.replaceChildren(el('span', null, 'No se pudo consultar las estaciones y grifos cercanos. Prueba de nuevo en un momento.'));
    }
  }

  // ── capas y controles ─────────────────────────────────────────────
  function vis(id, on) { if (map.getLayer(id)) map.setLayoutProperty(id, 'visibility', on ? 'visible' : 'none'); }
  function aplicarCapas() {
    vis('focos', $('c-focos').checked); vis('focos-halo', $('c-focos').checked);
    vis('firms', $('c-firms').checked && estado.firms);
    vis('trafico', $('c-trafico').checked && estado.trafico);
    vis('cerca', $('c-cerca').checked);
    if ($('c-cerca').checked && seleccion && !$('cercanias').hidden && !cercaCargada) cercanias(seleccion);
  }

  document.addEventListener('DOMContentLoaded', () => {
    iniciarMapa();
    $('v2d').addEventListener('click', () => vista(false));
    $('v3d').addEventListener('click', () => vista(true));
    $('btn-chile').addEventListener('click', () => { if (cargado) map.flyTo({ center: CHILE.centro, zoom: CHILE.zoom, pitch: 0, bearing: 0 }); });
    $('btn-panel').addEventListener('click', () => $('panel').classList.toggle('abierto'));
    for (const id of ['c-focos', 'c-firms', 'c-trafico', 'c-cerca']) $(id).addEventListener('change', () => { if (cargado) aplicarCapas(); });
    $('c-firms').addEventListener('change', () => { if ($('c-firms').checked && cargado) cargarFirms(); });
  });
})();
