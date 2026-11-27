# FireWatch — Resumen de lo realizado en esta sesión

Proyecto: `firewatch-project-mapa` (mapa 3D del capstone FireWatch).
Documentación de detalle: `METODOLOGIA.md` y `README.md` dentro del proyecto.

---

## 1. Resumen ejecutivo

En esta sesión el mapa pasó de ser solo visualización a ser una herramienta de **decisión operativa** (rutas para bomberos, consulta por punto) y de **análisis** (archivo histórico para predecir la propagación del fuego).

| Área | Qué se hizo |
|---|---|
| Combustible y terreno | Grilla de combustible consultable (celdas de 250 m) y modo "Consultar un punto" |
| Riesgo | Modo de mapa de calor combinado: riesgo meteorológico × combustible |
| Rutas de emergencia | Estación más cercana → foco, pasando por grifo o fuente de agua; tráfico en vivo |
| Almacenamiento | Base SQLite local, recolector aparte y log de ingesta con tipos de error |
| Histórico | Descarga de focos FIRMS pasados, agrupación en incendios y clima de cada uno |
| Calidad | Pruebas automáticas en Python y JavaScript, y documentación actualizada |

---

## 2. Grilla de combustible y "Consultar un punto"

**Qué es:** la cobertura vegetal (ESA WorldCover) ahora se guarda como datos consultables, no solo como imagen recoloreada.

- Celdas de **250 m**, alineadas a la esquina suroeste del área (fila 0 = sur, columna 0 = oeste).
- Cada celda guarda la mezcla de coberturas en % y la cobertura dominante.
- **Propensión de combustible (0 a 1):** qué tan fácil arde cada cobertura. Es una **regla del proyecto, no una medición**; falta validarla con incendios reales.

**Consultar un punto** (`js/inspector.js`): con el modo activo, un clic muestra:

- Coordenada exacta (viene de `e.lngLat` de MapLibre).
- Altura, pendiente y exposición: 1 petición a Open-Meteo Elevation (DEM Copernicus 90 m) con 5 puntos (centro y ±200 m).
- Vegetación y propensión de combustible: se lee de la celda de 250 m ya cargada, sin ir a internet.
- Clima actual o del escenario, interpolado desde la grilla de Open-Meteo.
- Riesgo meteorológico y riesgo con combustible.

Si algo falla, el popup sale igual con los datos que sí hay.

**Modo combinado:** nuevo modo de mapa de calor que multiplica riesgo meteorológico por propensión de combustible.

---

## 3. Rutas de emergencia y tráfico

Pensado para que los bomberos tengan la mejor ruta al incendio.

1. Dado un foco, se buscan las **3 estaciones más cercanas**.
2. Se calcula la ruta de cada una y se elige la **más rápida**.
3. La ruta **pasa por un grifo o fuente de agua** antes de llegar al foco.
4. **Tráfico en vivo** con TomTom (capa de flujo de tráfico).

Decisiones:

- Motor de rutas: **OSRM** (servidor demo público) por defecto.
- Notas para el futuro: OpenRouteService y un OSRM/Valhalla propio.
- TomTom: key propia en `.env` (`TOMTOM_KEY`), nivel gratuito (sin tarjeta). Verificado por el usuario: funciona.
- Descartado: UOCT / TransporteInforma (no tienen URLs públicas).
- Pendiente: evitar el humo en la ruta y probar contra OSRM/TomTom reales en todos los casos.

---

## 4. Archivo de datos (SQLite)

**Por qué:** para predecir propagación hacen falta datos acumulados en el tiempo.

- Archivo `data/firewatch.db`, solo biblioteca estándar de Python.
- Lo escriben `server.py` (mapa abierto) y `tools/recolector.py` (aparte, sin mapa).
- Sin duplicados: claves únicas por fuente, hora y coordenada.
- `data/` y `*.db` están en el `.gitignore`.

### Tablas

**Datos medidos o descargados**

| Tabla | Contenido |
|---|---|
| `weather_obs` | Clima por punto y hora: temperatura, humedad, viento, ráfaga, lluvia, VPD, radiación, humedad de suelo, evapotranspiración, altura |
| `fire_detections` | Focos de calor NASA FIRMS: lat/lon, fecha, satélite, confianza, FRP, brillo, día/noche |
| `station_obs` | Mediciones de estaciones DMC (vacía hasta tener token) |

**Terreno y combustible**

| Tabla | Contenido |
|---|---|
| `fuel_areas` | Áreas cargadas: límites, tamaño de celda, fuente |
| `fuel_cells` | Cada celda de 250 m: cobertura dominante, propensión, mezcla en %, altura, pendiente, exposición |

**Incendios reconstruidos**

| Tabla | Contenido |
|---|---|
| `fire_events` | Un registro por incendio: inicio, fin, duración, detecciones, área aproximada, centro, extensión, FRP |
| `fire_event_detections` | Une cada foco con su incendio |
| `backfill_progress` | Qué tramos históricos ya se descargaron (reanudable) |

**Control**

| Tabla | Contenido |
|---|---|
| `ingest_log` | Cada intento de guardado: fuente, fase, estado (ok / aviso / error / omitido), filas, duración, tipo de error |
| `collector_runs` | Cada ejecución del recolector |

Las tablas no tienen claves foráneas formales: se cruzan por coordenadas y fechas.

### Recolector y log

```
python tools/recolector.py --una-vez          # una pasada
python tools/recolector.py --cada 60          # repetir cada 60 min (mín. 30)
python tools/recolector.py --terreno          # completar altura y pendiente de las celdas
python tools/recolector.py --stats            # filas por tabla
python tools/recolector.py --resumen          # una fila por fuente: OK / avisos / errores
python tools/recolector.py --log 50 --solo-errores
```

Además de la tabla, los eventos quedan en `data/ingest.log`.

---

## 5. Histórico y eventos de incendio

Primeros pasos para predecir hacia dónde se propaga el fuego.

```
python tools/recolector.py --historico
```

Requiere `FIRMS_MAP_KEY` en `.env`. Es reanudable: si se corta, se vuelve a ejecutar.

1. **Focos FIRMS pasados** en tramos de 5 días (máximo de la API); 3 años por defecto. Producto SP (definitivo) para fechas de más de ~150 días y NRT para lo reciente.
2. **Agrupación en incendios:** detecciones a ≤ 2 km y ≤ 48 h entre sí forman un incendio (encadenamiento). Se ignoran las de confianza baja.
3. **Clima de cada incendio** (Open-Meteo archivo, por hora, UTC) en el centroide, desde 7 días antes hasta 1 día después. El archivo tiene ~6 días de retraso: los incendios más recientes se saltan y se completan en otra corrida.

Opciones: `--zona`, `--desde`, `--hasta`, `--solo {focos,eventos,clima}`, `--min-detecciones 3`, `--eventos 15`.

### Limitaciones a tener presentes

- `area_km2_approx` es una **cota superior del área detectada, no el área quemada**.
- El calor industrial o agrícola puede aparecer como incendio.
- El clima es puntual (centroide), no por celda.
- Si Open-Meteo responde 429, el paso del clima se detiene y se retoma después.
- **Nada del histórico ni de las rutas se probó contra las APIs reales**, solo con datos simulados.

---

## 6. Pruebas

| Suite | Resultado |
|---|---|
| `tests/test_historico.py` | 11 pruebas OK |
| `tests/test_storage.py` | 20 pruebas OK |
| `tests/test_route.py` | 6 pruebas OK |
| `tests/fuel-grid.test.js` | 9 pruebas OK |
| `tests/routing.test.js` | 5 pruebas OK |

---

## 7. Archivos nuevos o modificados

- **Nuevos:** `storage.py`, `tools/recolector.py`, `tools/historico.py`, `tests/test_storage.py`, `tests/test_historico.py`, `tests/test_route.py`, `tests/routing.test.js`, `tests/fuel-grid.test.js`, `js/fuel-grid.js`, `js/inspector.js`, `js/routing.js`.
- **Modificados:** `server.py`, `js/main.js`, `js/api.js`, `js/fuel-layer.js`, `index.html`, `css/style.css`, `.env.example`, `.gitignore` (raíz), `METODOLOGIA.md` (§2b, §5e, §5f), `README.md`.
- **Bitácora:** Sesión 12 escrita en `Bitacora_FireWatchj` (única carpeta de `.chrysalis` que se puede tocar).

---

## 8. Pendientes y decisiones abiertas

1. **`git commit`** de todo lo hecho (lo hace el usuario).
2. Correr `--historico` con datos reales y revisar los incendios que arma.
3. Conseguir el **área quemada real** (MODIS MCD64A1 o CONAF) para validar.
4. **Validar la propensión de combustible** con incendios pasados.
5. Token **DMC** y confirmar el esquema real de `getDatosRecientesRedEma`.
6. Decidir sobre **GOES-19** (imágenes cada 10 min; requiere h5py/numpy).
7. Más tablas: `predictions`, `camera_detections`, NDVI, `forecast_snapshots`, `infrastructure_snapshot`, `road_network`.
8. Rutas: evitar el humo; OpenRouteService o OSRM/Valhalla propio.
9. Posible mejora: geocodificación inversa (calle o comuna del punto consultado) con Nominatim.
10. **Backend real cámara ↔ central**, la prioridad más alta de todo FireWatch.

---

## 9. Seguridad

Las keys (`FIRMS_MAP_KEY`, `DMC_USUARIO`/`DMC_TOKEN`, `TOMTOM_KEY`) viven solo en `.env`, que no se sube al repositorio. No compartirlas ni pegarlas en capturas o mensajes.
