// FireMap · Mapa público de FireWatch. Solo lectura: no hay sesión ni formularios.
// Datos del mismo servidor que sirve esta página:
//   /publico/focos   incendios confirmados por un operador
//   /publico/firms   focos de calor de la NASA
//   /publico/trafico tiles de tráfico (TomTom)
//   /publico/cerca   compañías de bomberos y grifos cercanos a un foco (copia local del SIG Bomberos)
// Si /publico/cerca no está disponible, se usa OpenStreetMap (Overpass) como respaldo.
(function () {
  'use strict';
  const $ = (id) => document.getElementById(id);
  const ESTILO = 'https://tiles.openfreemap.org/styles/liberty';
  const DEM = 'https://tiles.mapterhorn.com/tilejson.json';
  const SANTIAGO = { centro: [-70.65, -33.45], zoom: 10 };
  const CHILE = { centro: [-71.0, -35.5], zoom: 3.7 };
  const OVERPASS = ['https://overpass-api.de/api/interpreter', 'https://overpass.kumi.systems/api/interpreter'];
  const TIPOS = { FIRE: 'Fuego', SMOKE: 'Humo', CRITICAL: 'Fuego y humo' };
  const movil = () => window.matchMedia('(max-width: 760px)').matches;

  let map, modo3d = false, focos = [], seleccion = null, cargado = false, cercaCargada = false;
  const estado = { firms: true, trafico: true, cerca: true, bomberos: true };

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
  const fmtKm = (d) => (d < 1 ? Math.round(d * 1000) + ' m' : d.toFixed(1).replace('.', ',') + ' km');
  function hace(textoFecha) {                  // "2026-10-21 20:04:43" (hora del servidor) -> "hace 12 min"
    const t = Date.parse(String(textoFecha).replace(' ', 'T'));
    if (Number.isNaN(t)) return String(textoFecha);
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
    map = new maplibregl.Map({ container: 'map', style: ESTILO, center: SANTIAGO.centro, zoom: SANTIAGO.zoom, attributionControl: { compact: true }, maxPitch: 75,
      locale: { 'GeolocateControl.FindMyLocation': 'Ir a mi ubicación', 'GeolocateControl.LocationNotAvailable': 'Ubicación no disponible',
        'NavigationControl.ZoomIn': 'Acercar', 'NavigationControl.ZoomOut': 'Alejar', 'NavigationControl.ResetBearing': 'Orientar al norte' } });
    map.addControl(new maplibregl.NavigationControl({ visualizePitch: true }), 'bottom-right');
    map.addControl(new maplibregl.GeolocateControl({
      positionOptions: { enableHighAccuracy: true, timeout: 15000 }, trackUserLocation: false, showUserLocation: true, showAccuracyCircle: true,
      fitBoundsOptions: { maxZoom: 15 } }), 'bottom-right');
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
    agregarTraficoVectorial();
    map.addSource('bomb', { type: 'geojson', data: vacio() });
    map.addLayer({ id: 'firms', type: 'circle', source: 'firms', paint: {
      'circle-radius': ['interpolate', ['linear'], ['zoom'], 3, 3, 8, 5, 13, 8],
      'circle-color': ['match', ['get', 'conf'], 'h', '#f59e0b', 'n', '#f59e0b', '#fbbf6a'],
      'circle-opacity': 0.95, 'circle-stroke-width': 2, 'circle-stroke-color': '#fff' } });
    map.addLayer({ id: 'bomb-gri', type: 'circle', source: 'bomb', filter: ['==', ['get', 'clase'], 'grifo'], minzoom: 14, paint: {
      'circle-radius': ['interpolate', ['linear'], ['zoom'], 14, 2.5, 17, 6], 'circle-color': '#0891b2', 'circle-stroke-width': 1.5, 'circle-stroke-color': '#fff' } });
    map.addLayer({ id: 'bomb-est', type: 'circle', source: 'bomb', filter: ['==', ['get', 'clase'], 'estacion'], minzoom: 8, paint: {
      'circle-radius': ['interpolate', ['linear'], ['zoom'], 8, 4, 14, 8], 'circle-color': '#2563eb', 'circle-stroke-width': 2, 'circle-stroke-color': '#fff' } });
    map.addLayer({ id: 'cerca', type: 'circle', source: 'cerca', paint: {
      'circle-radius': ['match', ['get', 'clase'], 'estacion', 9, 6],
      'circle-color': ['match', ['get', 'clase'], 'estacion', '#2563eb', '#0891b2'],
      'circle-stroke-width': 2, 'circle-stroke-color': '#fff' } });
    map.addLayer({ id: 'focos-halo', type: 'circle', source: 'focos', paint: { 'circle-radius': 26, 'circle-color': '#d92d20', 'circle-opacity': 0.22 } });
    map.addLayer({ id: 'focos', type: 'circle', source: 'focos', paint: { 'circle-radius': 11, 'circle-color': '#d92d20', 'circle-stroke-width': 4, 'circle-stroke-color': '#fff' } });

    for (const capa of ['focos', 'firms', 'cerca', 'bomb-est', 'bomb-gri']) {
      map.on('click', capa, (e) => abrirPopup(capa, e));
      map.on('mouseenter', capa, () => { map.getCanvas().style.cursor = 'pointer'; });
      map.on('mouseleave', capa, () => { map.getCanvas().style.cursor = ''; });
    }
    pulso();
    aplicarCapas();
    cargarFocos(); cargarFirms(); cargarEstado();
    map.on('moveend', () => { clearTimeout(alCargar._t); alCargar._t = setTimeout(cargarBomberosVista, 350); });
    cargarBomberosVista();
    setInterval(cargarFocos, 30000);
    setInterval(cargarFirms, 30 * 60000);
    setInterval(() => { if (focos.length) pintarLista(); }, 60000);
  }

  // ── tráfico: mismo estilo del mapa interno (vectorial, solo vías principales por defecto) ──
  const TIPOS_VIA = { principales: ['motorway', 'international road', 'major road', 'trunk', 'primary'],
    secundarias: ['motorway', 'international road', 'major road', 'trunk', 'primary', 'secondary road', 'secondary'], todas: null };
  const nivel = ['coalesce', ['to-number', ['get', 'traffic_level']], 1];
  const bajo = (k) => ['downcase', ['to-string', ['coalesce', ['get', k], '']]];
  function filtroVias() {
    const t = TIPOS_VIA[$('c-vias').value];
    return t ? ['any', ['in', bajo('road_type'), ['literal', t]], ['in', bajo('road_category'), ['literal', t]]] : null;
  }
  function agregarTraficoVectorial() {
    const grande = ['in', bajo('road_type'), ['literal', ['motorway', 'international road']]];
    const w = (px) => ['case', grande, px * 1.5, px];
    map.addSource('trafico', { type: 'vector', minzoom: 6, maxzoom: 14, attribution: 'Tráfico © TomTom', tiles: [location.origin + '/publico/trafico-v/{z}/{x}/{y}.pbf'] });
    map.addLayer({ id: 'trafico', type: 'line', source: 'trafico', 'source-layer': 'Traffic flow', layout: { visibility: 'none', 'line-cap': 'round', 'line-join': 'round' },
      filter: filtroVias(), paint: {
        'line-color': ['interpolate', ['linear'], nivel, 0, '#b5403f', 0.3, '#d27a45', 0.6, '#d9b85a', 0.85, '#5aa87a', 1, '#5aa87a'],
        'line-width': ['interpolate', ['exponential', 1.4], ['zoom'], 8, w(1), 11, w(2), 14, w(3.8), 17, w(8)],
        // lo lento (naranja/rojo) se ve firme; lo fluido (verde) queda tenue para no tapar el mapa
        'line-opacity': ['let', 'g', ['max', 0, ['min', 1, ['/', ['-', nivel, 0.6], 0.25]]], ['+', ['*', ['-', 1, ['var', 'g']], 0.85], ['*', ['var', 'g'], 0.4]]] } });
    map.on('error', (e) => {            // si los tiles vectoriales no cargan, se cae al raster
      if (!e || e.sourceId !== 'trafico' || agregarTraficoVectorial.respaldo) return;
      agregarTraficoVectorial.respaldo = true;
      const visible = map.getLayoutProperty('trafico', 'visibility');
      map.removeLayer('trafico'); map.removeSource('trafico');
      map.addSource('trafico', { type: 'raster', tileSize: 256, minzoom: 6, maxzoom: 17, attribution: 'Tráfico © TomTom', tiles: [location.origin + '/publico/trafico/{z}/{x}/{y}.png'] });
      map.addLayer({ id: 'trafico', type: 'raster', source: 'trafico', layout: { visibility: visible }, paint: { 'raster-opacity': 0.6, 'raster-saturation': -0.45 } });
    });
  }

  // ── estaciones y grifos de la vista actual (los grifos solo al acercar bastante) ──
  let vistaBomb = '';
  async function cargarBomberosVista() {
    if (!cargado || !estado.cerca || !estado.bomberos || map.getZoom() < 8) return;
    const b = map.getBounds(), q = `o=${b.getWest().toFixed(4)}&s=${b.getSouth().toFixed(4)}&e=${b.getEast().toFixed(4)}&n=${b.getNorth().toFixed(4)}`;
    if (q === vistaBomb) return;
    vistaBomb = q;
    try {
      const d = await pedir('/publico/bomberos?' + q);
      map.getSource('bomb').setData({ type: 'FeatureCollection', features: [
        ...d.estaciones.map((s) => punto(s.lon, s.lat, { clase: 'estacion', nombre: s.nombre, cuerpo: s.cuerpo || '', tel: s.tel || '' })),
        ...d.grifos.map((g) => punto(g[1], g[0], { clase: 'grifo' }))] });
    } catch (e) {
      if (e.status === 503) { estado.bomberos = false; }       // sin copia local: queda la búsqueda por foco (OpenStreetMap)
      vistaBomb = '';
    }
  }

  function pulso() {                           // late suave del halo; se apaga si el usuario prefiere menos movimiento
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    const t0 = performance.now();
    (function paso(t) {
      if (map.getLayer('focos-halo')) {
        const f = ((t - t0) % 1800) / 1800;
        map.setPaintProperty('focos-halo', 'circle-radius', 22 + 16 * f);
        map.setPaintProperty('focos-halo', 'circle-opacity', 0.30 * (1 - f));
      }
      requestAnimationFrame(paso);
    })(t0);
  }

  function abrirPopup(capa, e) {
    const f = e.features[0], p = f.properties, c = el('div');
    if (capa === 'focos') {
      c.append(el('div', 'pop-t', 'Incendio confirmado'));
      c.append(el('div', 'pop-s', TIPOS[p.tipo] || 'Incendio'));
      if (p.lugar) c.append(el('div', 'pop-m', p.lugar));
      c.append(el('div', 'pop-m', 'Confirmado por un operador ' + hace(p.confirmada)));
    } else if (capa === 'firms') {
      const conf = { h: 'alta', n: 'normal', l: 'baja' }[p.conf] || 'normal';
      c.append(el('div', 'pop-t neutro', 'Foco de calor satelital (NASA)'));
      c.append(el('div', 'pop-m', 'Satélite ' + p.sat + ' · confianza ' + conf));
      c.append(el('div', 'pop-m', 'Detectado ' + p.fecha + ' ' + String(p.hora).slice(0, 2) + ':' + String(p.hora).slice(2) + ' UTC'));
      c.append(el('div', 'pop-m', 'No siempre es un incendio: puede ser una quema agrícola o industria.'));
    } else {
      c.append(el('div', 'pop-t neutro', p.clase === 'estacion' ? (p.nombre || 'Compañía de bomberos') : 'Grifo'));
      if (p.clase !== 'estacion') c.append(el('div', 'pop-m', 'Dato del SIG Bomberos (2019): puede estar desactualizado.'));
      if (p.cuerpo) c.append(el('div', 'pop-m', 'Cuerpo de Bomberos de ' + p.cuerpo));
      if (p.dist !== undefined && p.dist !== '') c.append(el('div', 'pop-m', 'A ' + fmtKm(Number(p.dist)) + ' del foco'));
      if (p.tel) c.append(el('div', 'pop-m', 'Teléfono: ' + p.tel));
    }
    new maplibregl.Popup({ offset: 14, closeButton: true }).setLngLat(f.geometry.coordinates.slice()).setDOMContent(c).addTo(map);
  }

  // ── vista 2D / 3D ─────────────────────────────────────────────────
  function vista(tres) {
    modo3d = tres;
    $('v2d').classList.toggle('on', !tres); $('v3d').classList.toggle('on', tres);
    $('v2d').setAttribute('aria-pressed', String(!tres)); $('v3d').setAttribute('aria-pressed', String(tres));
    if (!cargado) return;
    if (tres) {
      map.setTerrain({ source: 'dem', exaggeration: 1.4 });
      map.setSky({ 'sky-color': '#a9c9e6', 'horizon-color': '#eef1f0', 'fog-color': '#e9e3d4', 'sky-horizon-blend': 0.5, 'horizon-fog-blend': 0.5, 'fog-ground-blend': 0.6 });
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
      if (seleccion && !focos.some((f) => f.id === seleccion.id)) limpiarSeleccion();
      map.getSource('focos').setData({ type: 'FeatureCollection', features: focos.map((f) => punto(f.gps[1], f.gps[0], { id: f.id, tipo: f.tipo, lugar: f.lugar, confirmada: f.confirmada })) });
      pintarLista();
      $('est-actualizado').textContent = 'Actualizado a las ' + new Date().toLocaleTimeString('es-CL', { hour: '2-digit', minute: '2-digit' });
    } catch (e) {
      aviso('No se pudo consultar los incendios confirmados. Se reintentará solo.');
    }
  }

  function pintarLista() {
    $('n-focos').textContent = String(focos.length);
    const visibles = seleccion ? focos.filter((f) => f.id === seleccion.id) : focos;
    $('nota-focos').textContent = focos.length ? 'Un incendio aparece aquí solo cuando un operador revisa la imagen de una cámara y confirma que es real.'
      : 'No hay incendios confirmados en las últimas 48 horas. Un incendio aparece aquí solo cuando un operador revisa la imagen de una cámara y confirma que es real.';
    $('btn-todos').hidden = !seleccion;
    const ul = $('lista-focos'); ul.replaceChildren();
    for (const f of visibles) {
      const li = el('li', seleccion && seleccion.id === f.id ? 'sel' : '');
      li.append(el('span', 't', (TIPOS[f.tipo] || 'Incendio') + (f.lugar ? ' · ' + f.lugar : '')));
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
      $('est-firms').textContent = j.total + ' en 24 h';
    } catch (e) {
      if (e.status === 503) { estado.firms = false; $('c-firms').checked = false; $('c-firms').disabled = true; $('est-firms').textContent = 'no disponible en este servidor'; aplicarCapas(); }
      else { $('est-firms').textContent = 'sin datos ahora'; }
    }
  }

  async function cargarEstado() {
    try {
      const s = await pedir('/publico/estado');
      if (!s.trafico) { estado.trafico = false; $('c-trafico').disabled = true; $('c-trafico').checked = false; $('est-trafico').textContent = 'no disponible en este servidor'; aplicarCapas(); }
    } catch (_) { /* si falla, el tráfico simplemente no cargará */ }
  }

  // ── acercar al foco y lo que hay cerca ────────────────────────────
  function acercar(f) {
    seleccion = f;
    pintarLista();
    const m = movil();
    $('panel').classList.toggle('abierto', m);
    $('btn-panel').setAttribute('aria-expanded', String(m));
    map.flyTo({ center: [f.gps[1], f.gps[0]], zoom: 15, pitch: modo3d ? 62 : 0, duration: 1600,
      padding: m ? { top: 70, bottom: Math.round(window.innerHeight * 0.5), left: 0, right: 0 } : { top: 0, bottom: 0, left: 376, right: 0 } });
    cercanias(f);
  }

  function limpiarSeleccion() {
    seleccion = null; cercaCargada = false;
    $('cercanias').hidden = true;
    if (map && map.getSource('cerca')) map.getSource('cerca').setData(vacio());
    pintarLista();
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

  // Devuelve { estaciones: [{nombre,cuerpo,tel,lon,lat,dist}], grifos: [{lon,lat,dist}], grifosTotal, fuente }
  async function buscarCerca(lat, lon) {
    try {
      const d = await pedir(`/publico/cerca?lat=${lat}&lon=${lon}`);
      return { estaciones: d.estaciones, grifos: d.grifos, grifosTotal: d.grifos_total,
        fuente: 'Datos del SIG Bomberos de Chile' + (d.anio_grifos ? ' (grifos ' + d.anio_grifos + ')' : '') + ': pueden estar incompletos o desactualizados.' };
    } catch (e) {
      if (e.status !== 503 && e.status !== 404) throw e;                // si el servidor no tiene la copia local, se usa OpenStreetMap
    }
    const q = `[out:json][timeout:25];(nwr["amenity"="fire_station"](around:8000,${lat},${lon});node["emergency"="fire_hydrant"](around:1500,${lat},${lon}););out center tags;`;
    const d = await overpass(q), origen = [lon, lat], est = [], gri = [];
    for (const x of d.elements || []) {
      const c = x.center || (x.type === 'node' ? { lat: x.lat, lon: x.lon } : null);
      if (!c) continue;
      const t = x.tags || {}, dist = km(origen, [c.lon, c.lat]);
      if (t.amenity === 'fire_station') est.push({ nombre: t.name || t['name:es'] || 'Estación de bomberos', cuerpo: '', tel: t.phone || t['contact:phone'] || '', lon: c.lon, lat: c.lat, dist });
      else if (t.emergency === 'fire_hydrant') gri.push({ lon: c.lon, lat: c.lat, dist });
    }
    est.sort((a, b) => a.dist - b.dist); gri.sort((a, b) => a.dist - b.dist);
    return { estaciones: est.slice(0, 3), grifos: gri.slice(0, 40), grifosTotal: gri.length, fuente: 'Datos de OpenStreetMap: pueden estar incompletos.' };
  }

  async function cercanias(f) {
    const caja = $('cercanias'), cuerpo = $('cercanias-cuerpo');
    caja.hidden = false; cuerpo.replaceChildren(el('p', 'nota', 'Buscando compañías de bomberos y grifos…'));
    map.getSource('cerca').setData(vacio()); cercaCargada = false;
    const [lat, lon] = f.gps;
    try {
      const r = await buscarCerca(lat, lon);
      if (!seleccion || seleccion.id !== f.id) return;                  // el usuario ya eligió otro foco
      if (estado.cerca) {
        map.getSource('cerca').setData({ type: 'FeatureCollection', features: [
          ...r.estaciones.map((s) => punto(s.lon, s.lat, { clase: 'estacion', nombre: s.nombre, cuerpo: s.cuerpo || '', tel: s.tel || '', dist: s.dist })),
          ...r.grifos.map((g) => punto(g.lon, g.lat, { clase: 'grifo', dist: g.dist }))] });
        cercaCargada = true;
      }
      cuerpo.replaceChildren();
      if (!r.estaciones.length) cuerpo.append(el('p', 'nota', 'No hay compañías registradas cerca de este foco.'));
      for (const s of r.estaciones) {
        const fila = el('div', 'cerc'); fila.append(el('span', 'ic'), el('span', 'n', s.nombre), el('span', 'd', fmtKm(s.dist))); cuerpo.append(fila);
      }
      const fg = el('div', 'cerc');
      fg.append(el('span', 'ic g'), el('span', 'n', r.grifosTotal ? r.grifosTotal + (r.grifosTotal === 1 ? ' grifo' : ' grifos') + ' en 1,5 km' : 'Sin grifos registrados en 1,5 km'),
        el('span', 'd', r.grifosTotal ? 'más cercano ' + fmtKm(r.grifos[0].dist) : ''));
      cuerpo.append(fg, el('p', 'nota', r.fuente));
    } catch (e) {
      if (!seleccion || seleccion.id !== f.id) return;
      cuerpo.replaceChildren(el('p', 'nota', 'No se pudo consultar las cercanías ahora. Prueba de nuevo en un momento.'));
    }
  }

  // ── capas y controles ─────────────────────────────────────────────
  function vis(id, on) { if (map.getLayer(id)) map.setLayoutProperty(id, 'visibility', on ? 'visible' : 'none'); }
  function aplicarCapas() {
    vis('focos', $('c-focos').checked); vis('focos-halo', $('c-focos').checked);
    vis('firms', $('c-firms').checked && estado.firms);
    vis('trafico', $('c-trafico').checked && estado.trafico);
    estado.cerca = $('c-cerca').checked;
    vis('cerca', estado.cerca); vis('bomb-est', estado.cerca); vis('bomb-gri', estado.cerca);
    if (estado.cerca) { vistaBomb = ''; cargarBomberosVista(); }
    if (estado.cerca && seleccion && !cercaCargada) cercanias(seleccion);
  }

  document.addEventListener('DOMContentLoaded', () => {
    iniciarMapa();
    $('v2d').addEventListener('click', () => vista(false));
    $('v3d').addEventListener('click', () => vista(true));
    $('btn-chile').addEventListener('click', () => { if (cargado) { limpiarSeleccion(); map.flyTo({ center: CHILE.centro, zoom: CHILE.zoom, pitch: 0, bearing: 0, padding: { top: 0, bottom: 0, left: 0, right: 0 } }); } });
    $('btn-todos').addEventListener('click', () => {
      limpiarSeleccion();
      if (cargado) map.flyTo({ center: SANTIAGO.centro, zoom: SANTIAGO.zoom, pitch: modo3d ? 62 : 0, padding: { top: 0, bottom: 0, left: 0, right: 0 } });
    });
    $('btn-panel').addEventListener('click', () => {
      const ab = $('panel').classList.toggle('abierto'); $('btn-panel').setAttribute('aria-expanded', String(ab));
    });
    for (const id of ['c-focos', 'c-firms', 'c-trafico', 'c-cerca']) $(id).addEventListener('change', () => { if (cargado) aplicarCapas(); });
    $('c-vias').addEventListener('change', () => { if (cargado && map.getLayer('trafico') && map.getLayer('trafico').type === 'line') map.setFilter('trafico', filtroVias()); });
    $('c-firms').addEventListener('change', () => { if ($('c-firms').checked && cargado) cargarFirms(); });
  });
})();
