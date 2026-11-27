# Graph Report - FireWatch  (2026-11-08)

## Corpus Check
- 168 files · ~137,168 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 31 file(s) not represented in the graph (top: (none) 7, .css 6, .example 3)

## Summary
- 2066 nodes · 3932 edges · 151 communities (102 shown, 49 thin omitted)
- Extraction: 94% EXTRACTED · 6% INFERRED · 0% AMBIGUOUS · INFERRED: 217 edges (avg confidence: 0.85)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- carnet.py
- storage.py
- server.py
- zones.js
- servidor.py
- calibrar_propagacion.js
- descargar_datasets.py
- package.json
- routing.js
- js/api.js
- e2e_backend.py
- mvt_encode.py
- db.py
- Contrato de la API v0.1
- publico.py
- m2-layer.js
- FireWatchCentralApp
- test_m2.py
- test_publico.py
- heat-layer.js
- trafico.py
- evaluar_modelos.py
- FireMap/app.js
- alerts-layer.js
- build_fire_events()
- camera_location.py
- FireWatch resumen de la sesion (mapa 3D)
- Actor Admin
- Página de Descarga (descarga.html)
- Documentacion FireWatch (README)
- test_reportes.py
- brand_from_label()
- CameraThread
- FireWatchApp
- spread-model.js
- ingest_bomberos.py
- test_escritorio.py
- fuel-grid.js
- publico/app.js
- test_api.py
- Handler
- src/api.js
- security.py
- Backend
- camera_sources.py
- medir_rendimiento.py
- national.js
- spread-layer.js
- open_meteo()
- comparar_resultados.py
- app/main.py
- fire_features.py
- weather-grid.js
- backend_client.py
- ciudadanos.py
- m2-flow.test.js
- HttpTests
- historico.py
- BaseModel
- __init__.py
- altura_a_malla()
- BackendClient
- api_client.py
- wind-layer.js
- recolector.py
- nasa-firms-layer.js
- overpass()
- App.jsx
- ExampleInstrumentedTest.java
- CameraThread (2)
- national.test.js
- overpass-proxy.test.js
- FuelGrid
- fuel-layer.js
- Registro.jsx
- medir_falsas_alarmas.py
- CameraManager
- .auto_detect_and_add()
- test_backend_client.py
- Actor Instalador
- carnet_sintetico.py
- chile-weather-layer.js
- local-fire-heat.js
- national-heat.js
- route()
- calibrar_indice.js
- CamaraVista.jsx
- Niveles de alerta (fuego+humo, fuego, hu
- Administrador
- Analizar cuadros
- Estructura de desglose de riesgos (RBS)
- plan()
- Los endpoints de /api/store y el guardad
- api_client (cliente REST)
- Actor Admin (2)
- EDT 6. Modelos de fuego y humo (modelos 
- Categoría de riesgo Gestión
- LimiteEnvios
- water-layer.js
- test_historico.py
- scripts
- Estructura de desglose del trabajo (EDT)
- FireMap index.html (mapa publico)
- probar_camara.jpg (imagen negra, captura
- firestations-layer.js
- inspector.js
- map-init.js
- overpass-utils.js
- Mapa de calor de riesgos (R-xx)
- Corrida
- crear()
- LoginWindow
- .reject_alert_dialog()
- hydrants-layer.js
- spread.test.js
- preparar-android.mjs
- camera_manager (hilos, reconexion)
- routing.test.js
- MainActivity.java
- Escritorio (desktop app)
- Actor Sistema (cámara)
- bomberos-local.js
- config.js
- Diagrama de casos de uso
- Actor Cliente potencial
- Interfaz MapLibre (capas y simulacion)
- Internet: APIs externas (clima, FIRMS, O
- Equipo de desarrollo (Windows)
- D5 Cache de datos (store)
- Diagrama de casos de uso (2)
- Actor Cliente potencial (2)
- Sin proxy propio, cambiar X-Forwarded-Fo
- requirements.txt del escritorio
- Arquitectura general de FireWatch (diagr
- Sitio web (3 paginas informativas)
- Diagrama de componentes
- Diagrama de despliegue (estado actual: e
- Secuencia de una alerta (diagram)
- DFD nivel 0 (contexto)
- Modelo de datos (ER diagram)
- CU-10 Generar reporte (opcional)

## God Nodes (most connected - your core abstractions)
1. `create_app()` - 54 edges
2. `FireWatchApp` - 30 edges
3. `FireWatchCentralApp` - 24 edges
4. `payload()` - 21 edges
5. `connect()` - 21 edges
6. `CameraFormDialog` - 18 edges
7. `log_event()` - 18 edges
8. `build_fire_events()` - 16 edges
9. `Guia de montaje de la demo` - 16 edges
10. `CameraThread` - 15 edges

## Surprising Connections (you probably didn't know these)
- `Tunel Cloudflare (cloudflared) para el celular` --semantically_similar_to--> `Tunel necesario por certificado valido en Android`  [INFERRED] [semantically similar]
  GUIA_MONTAJE_DEMO.md → firewatch-project-movil/README.md
- `HTTPS directo en red local (opcional)` --semantically_similar_to--> `HTTPS o red cerrada (salvaguarda de arranque)`  [INFERRED] [semantically similar]
  GUIA_MONTAJE_DEMO.md → firewatch-project-backend/README.md
- `Grilla de combustible 250 m y Consultar un punto` --semantically_similar_to--> `Grilla de combustible consultable (propension 0-1)`  [INFERRED] [semantically similar]
  Claude outputs/FireWatch_resumen_de_la_sesion.md → firewatch-project-mapa/METODOLOGIA.md
- `Rutas de emergencia y trafico (OSRM, TomTom)` --semantically_similar_to--> `Rutas de emergencia y trafico en vivo (OSRM, TomTom)`  [INFERRED] [semantically similar]
  Claude outputs/FireWatch_resumen_de_la_sesion.md → firewatch-project-mapa/METODOLOGIA.md
- `Archivo historico SQLite y recolector` --semantically_similar_to--> `Archivo historico SQLite (firewatch.db) e ingest_log`  [INFERRED] [semantically similar]
  Claude outputs/FireWatch_resumen_de_la_sesion.md → firewatch-project-mapa/METODOLOGIA.md

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **Camera client component modules** — documentacion_02_arquitectura_y_diseno_diagramas_02_componentes_camera_sources, documentacion_02_arquitectura_y_diseno_diagramas_02_componentes_camera_manager, documentacion_02_arquitectura_y_diseno_diagramas_02_componentes_main_multicamera, documentacion_02_arquitectura_y_diseno_diagramas_02_componentes_modelos_onnx, documentacion_02_arquitectura_y_diseno_diagramas_02_componentes_cola_disco_cliente_http [EXTRACTED 1.00]
- **Backend component modules** — documentacion_02_arquitectura_y_diseno_diagramas_02_componentes_main_py, documentacion_02_arquitectura_y_diseno_diagramas_02_componentes_security_py, documentacion_02_arquitectura_y_diseno_diagramas_02_componentes_db_py, documentacion_02_arquitectura_y_diseno_diagramas_02_componentes_carpeta_fotos [EXTRACTED 1.00]
- **Fire detection to alert flow** — documentacion_02_arquitectura_y_diseno_diagramas_01_arquitectura_general_camara_ip, documentacion_02_arquitectura_y_diseno_diagramas_01_arquitectura_general_cliente_camara, documentacion_02_arquitectura_y_diseno_diagramas_01_arquitectura_general_backend_central, documentacion_02_arquitectura_y_diseno_diagramas_01_arquitectura_general_escritorio_operadores [EXTRACTED 1.00]
- **Alert flow: camera client, backend, desktop** — documentacion_02_arquitectura_y_diseno_diagramas_04_secuencia_alerta_cliente_camara, documentacion_02_arquitectura_y_diseno_diagramas_04_secuencia_alerta_backend, documentacion_02_arquitectura_y_diseno_diagramas_04_secuencia_alerta_escritorio [EXTRACTED 1.00]
- **FireWatch data model tables** — documentacion_02_arquitectura_y_diseno_diagramas_06_modelo_de_datos_usuarios, documentacion_02_arquitectura_y_diseno_diagramas_06_modelo_de_datos_sesiones, documentacion_02_arquitectura_y_diseno_diagramas_06_modelo_de_datos_camaras, documentacion_02_arquitectura_y_diseno_diagramas_06_modelo_de_datos_alertas [EXTRACTED 1.00]
- **Flujo de alerta: detección a confirmación** — documentacion_02_arquitectura_y_diseno_diagramas_08_bpmn_alerta_analizar_cuadros, documentacion_02_arquitectura_y_diseno_diagramas_08_bpmn_alerta_confirmar_2_de_4, documentacion_02_arquitectura_y_diseno_diagramas_08_bpmn_alerta_enviar_alerta, documentacion_02_arquitectura_y_diseno_diagramas_08_bpmn_alerta_revisar_foto, documentacion_02_arquitectura_y_diseno_diagramas_08_bpmn_alerta_confirmar_o_descartar [EXTRACTED 1.00]
- **Casos de uso del Operador** — documentacion_02_arquitectura_y_diseno_diagramas_07_casos_de_uso_cu_02, documentacion_02_arquitectura_y_diseno_diagramas_07_casos_de_uso_cu_04, documentacion_02_arquitectura_y_diseno_diagramas_07_casos_de_uso_cu_05, documentacion_02_arquitectura_y_diseno_diagramas_07_casos_de_uso_cu_06 [EXTRACTED 1.00]
- **Ciclo de deteccion y respuesta a incendios** — firewatch_project_web_web_images_6ac5a04d_c168_401c_9ea6_0d1566b8b9ed_descargar_software, firewatch_project_web_web_images_3914af09_ad7b_4459_aeaf_fa9c09e8ec7b, firewatch_project_web_web_images_6ac5a04d_c168_401c_9ea6_0d1566b8b9ed_alerta_de_incendio, firewatch_project_web_web_images_6ac5a04d_c168_401c_9ea6_0d1566b8b9ed_bomberos [INFERRED 0.85]
- **Flujo de alerta: camara, backend, operador, mapa publico** — firewatch_project_camara_readme_cola_alertas, firewatch_project_backend_contrato_api_post_alertas, firewatch_project_backend_contrato_api_patch_alertas, firewatch_project_desktop_readme_confirmar_descartar, firemap_readme [EXTRACTED 0.95]
- **Flujo de reporte ciudadano (app movil a operador)** — firewatch_project_movil_readme, firewatch_project_backend_contrato_api_registro_ciudadano, firewatch_project_backend_contrato_api_ciudadano_reporte, firewatch_project_backend_contrato_api_patch_alertas, guia_montaje_demo_tunel_cloudflare [EXTRACTED 0.95]
- **Fuentes de datos externas del Mapa 3D** — firewatch_project_mapa_metodologia_open_meteo, firewatch_project_mapa_metodologia_esa_worldcover, firewatch_project_mapa_metodologia_nasa_firms, firewatch_project_mapa_metodologia_osm_overpass, firewatch_project_mapa_metodologia_dmc_ema [EXTRACTED 0.95]
- **Browser ONNX inference pipeline** — firewatch_project_web_web_pages_test_ensemble_loop, firewatch_project_web_web_pages_test_ensemble_runmodel, firewatch_project_web_web_pages_test_ensemble_parsesingleclass, firewatch_project_web_web_pages_test_ensemble_nms, firewatch_project_web_web_pages_test_ensemble_iou [EXTRACTED 1.00]
- **Public map layers** — firewatch_project_web_web_publico_index_focos_confirmados, firewatch_project_web_web_publico_index_nasa_firms, firewatch_project_web_web_publico_index_trafico_tomtom, firewatch_project_web_web_publico_index_estaciones_grifos [EXTRACTED 1.00]

## Communities (151 total, 49 thin omitted)

### Community 0 - "carnet.py"
Cohesion: 0.07
Nodes (40): buscar_mrz(), CarnetNoDisponible, decidir(), _decodificar(), digito_oaci(), dv_rut(), enmascarar_rut(), formato_rut() (+32 more)

### Community 1 - "storage.py"
Cohesion: 0.08
Nodes (31): save(), connect(), _epoch(), export_csv(), format_event(), format_log_text(), format_summary(), has_fuel_area() (+23 more)

### Community 2 - "server.py"
Cohesion: 0.08
Nodes (35): bomberos_file(), cache_get(), _cache_path(), cache_put(), cached_fetch(), dmc_catalog(), producer(), dmc_recientes() (+27 more)

### Community 3 - "zones.js"
Cohesion: 0.11
Nodes (40): FUEL_RASTER_VALUES, fuelMosaic, initZones(), ZONES, ZONES_BANDS, ZONES_OVP_OPTS, zonesAddHydrant(), zonesAddStation() (+32 more)

### Community 4 - "servidor.py"
Cohesion: 0.08
Nodes (20): load_env(), ConfigError, configurar(), es_loopback(), main(), cargar_generador(), test_cert_y_llave_van_juntas_y_deben_existir(), test_certificado_generado_sirve_para_https_real() (+12 more)

### Community 5 - "calibrar_propagacion.js"
Cohesion: 0.08
Nodes (25): args, cachePath(), datosAltura(), datosClima(), datosVegetacion(), decodePNG(), DILATAR, DIR (+17 more)

### Community 6 - "descargar_datasets.py"
Cohesion: 0.12
Nodes (12): main(), main(), main(), generar(), main(), main(), main(), main() (+4 more)

### Community 7 - "package.json"
Cohesion: 0.08
Nodes (32): dependencies, @capacitor/android@^6.1.2, @capacitor/camera@^6.0.2, @capacitor/core@^6.1.2, @capacitor/geolocation@^6.0.1, @ionic/react@^8.3.0, @ionic/react-router@^8.3.0, ionicons@^7.4.0 (+24 more)

### Community 8 - "routing.js"
Cohesion: 0.12
Nodes (30): addTrafficRaster(), applyTrafficStyle(), clearEmergencyRoute(), ensureRouteLayers(), fetchRoute(), FW_TRAFFIC_CATEGORY_NAMES, FW_TRAFFIC_COLORS, FW_TRAFFIC_DETAIL (+22 more)

### Community 9 - "js/api.js"
Cohesion: 0.09
Nodes (20): FW, FW_LOG, fwCacheGet(), fwCacheSet(), fwIdb(), fwLog(), refreshArchiveStatus(), renderSourcePanel() (+12 more)

### Community 10 - "e2e_backend.py"
Cohesion: 0.12
Nodes (10): chk(), levantar(), main(), meta(), post_alerta(), puerto(), suite(), main() (+2 more)

### Community 11 - "mvt_encode.py"
Cohesion: 0.10
Nodes (11): encode_tile(), field(), line_geom(), value_msg(), varint(), zz(), Base, DecodeTests (+3 more)

### Community 12 - "db.py"
Cohesion: 0.10
Nodes (22): connect(), init(), alerta_dict(), camara_dict(), create_app(), _alerta(), editar_camara(), get_con() (+14 more)

### Community 13 - "Contrato de la API v0.1"
Cohesion: 0.10
Nodes (28): Contrato de la API v0.1, Autenticacion (X-Camera-Key, Bearer token, bcrypt), POST /ciudadano/reporte, PATCH /alertas/{id} (confirmar o descartar), POST /registro con verificacion de carnet (OCR), POST /reportes (formularios publicos y bomberos), Backend FireWatch v0.1 (README), HTTPS o red cerrada (salvaguarda de arranque) (+20 more)

### Community 14 - "publico.py"
Cohesion: 0.11
Nodes (17): ip_cliente(), cargar_bomberos(), cercanias(), en_vista(), filas_firms(), http_get(), _km(), registrar() (+9 more)

### Community 15 - "m2-layer.js"
Cohesion: 0.12
Nodes (23): clearM2(), FW_M2_ESA, FW_M2_LEVELS, fwM2Bbox(), fwM2BlockCenters(), fwM2Cells(), fwM2ClassGrid(), fwM2Focos() (+15 more)

### Community 17 - "test_m2.py"
Cohesion: 0.14
Nodes (22): env(), payload(), test_bbox_coincide_con_la_malla(), test_bombero_tambien_puede_consultar(), test_datos_invalidos_422(), test_direccion_360_igual_a_0(), test_foco_solo_en_el_borde_no_cuenta(), test_focos_fuera_del_parche_422() (+14 more)

### Community 18 - "test_publico.py"
Cohesion: 0.09
Nodes (11): env(), enviar(), red(), test_cerca_sin_copia_local_es_503(), test_endpoint_bomberos_limites(), test_endpoint_cerca(), test_la_pagina_se_sirve_en_mapa(), test_no_filtra_datos_internos() (+3 more)

### Community 19 - "heat-layer.js"
Cohesion: 0.12
Nodes (13): adjustTempToReference(), combinedFireRisk(), FIRE_COLOR_STOPS, fireRiskIndex(), fireTempToColor(), HEAT_COLOR_STOPS, idx4(), relativeTempToColor() (+5 more)

### Community 20 - "trafico.py"
Cohesion: 0.13
Nodes (16): area_bbox(), decode_tile(), _fields(), format_summary(), line_length_m(), _lines(), _packed(), road_class() (+8 more)

### Community 21 - "evaluar_modelos.py"
Cohesion: 0.13
Nodes (10): listar_carpetas(), listar_yolo(), main(), max_conf(), muestrear(), tamano_entrada(), tiles(), verificar_tamano() (+2 more)

### Community 22 - "FireMap/app.js"
Cohesion: 0.20
Nodes (23): abrirPopup(), acercar(), agregarTraficoVectorial(), alCargar(), aplicarCapas(), aviso(), buscarCerca(), cargarBomberosVista() (+15 more)

### Community 23 - "alerts-layer.js"
Cohesion: 0.17
Nodes (22): alertsFetch(), alertsLogin(), alertsLogout(), alertsNote(), alertsPoll(), alertsRender(), alertsStart(), alertsState (+14 more)

### Community 24 - "build_fire_events()"
Cohesion: 0.13
Nodes (7): build_fire_events(), cluster_detections(), _is_low_confidence(), BackfillTests, Base, det(), EventTests

### Community 25 - "camera_location.py"
Cohesion: 0.16
Nodes (14): buscar_direccion(), _coords_validas(), _fmt_metros(), _get_json(), interpretar_salida_windows(), ubicacion_por_ip(), ubicacion_windows(), UbicacionError (+6 more)

### Community 26 - "FireWatch resumen de la sesion (mapa 3D)"
Cohesion: 0.15
Nodes (23): FireWatch resumen de la sesion (mapa 3D), Archivo historico SQLite y recolector, Historico y eventos de incendio (--historico), Grilla de combustible 250 m y Consultar un punto, Rutas de emergencia y trafico (OSRM, TomTom), SIG Bomberos de Chile (datos uso academico), POST /propagacion/m2 (modelo M2), Metodologia de datos del Mapa 3D (+15 more)

### Community 27 - "Actor Admin"
Cohesion: 0.09
Nodes (24): Actor Admin, Actor Bombero, Actor Instalador, Actor Operador, Actor Sistema (camara), CU-01 Registrar camara, CU-02 Monitorear camaras, CU-03 Detectar y alertar un incendio (+16 more)

### Community 28 - "Página de Descarga (descarga.html)"
Cohesion: 0.10
Nodes (22): Página de Descarga (descarga.html), Módulo de Cámara FireWatch (ZIP v1.0), Requisitos del sistema (Python 3.9, cámara USB/RTSP), Página de Inicio (index.html), Carrusel de detecciones, Equipo: Benjamín Morales y Nicolas Navarro (Duoc UC), Entrenamiento con falsos positivos (nubes, niebla, luces), Modelo A Fuego (P 0.80, R 0.81, mAP50 0.89) (+14 more)

### Community 29 - "Documentacion FireWatch (README)"
Cohesion: 0.10
Nodes (22): Documentacion FireWatch (README), Informe final del capstone (00_Informe_Final), Evaluacion de modelos de fuego y humo (README), Datasets D-Fire, FASDD, FIgLib/HPWREN, Evaluacion a 640 px vs 416 px, POST /alertas (camara), Guia para quien presta su camara, Privacidad y control del dueno de la camara (+14 more)

### Community 30 - "test_reportes.py"
Cohesion: 0.11
Nodes (10): con_foto(), test_bombero_exige_sesion_y_queda_pendiente(), test_contacto_oculto_para_bomberos(), test_el_limite_no_afecta_a_quien_tiene_sesion(), test_el_texto_se_guarda_tal_cual_sin_ejecutarse(), test_filtros_y_paginacion(), test_foto_invalida_o_muy_grande(), test_reporte_con_foto() (+2 more)

### Community 31 - "brand_from_label()"
Cohesion: 0.15
Nodes (7): brand_from_label(), brand_label(), parse_gps(), source_kind(), CameraFormDialog, work(), work()

### Community 32 - "CameraThread"
Cohesion: 0.12
Nodes (3): CameraThread, FireWatchApp, resource_path()

### Community 34 - "spread-model.js"
Cohesion: 0.16
Nodes (16): FW_COMPASS16, fwBuildInput(), fwClamp(), fwCompass16(), fwDirRate(), fwDryness(), fwEccentricity(), fwEffectiveWind() (+8 more)

### Community 35 - "ingest_bomberos.py"
Cohesion: 0.20
Nodes (14): coords(), describe(), extras(), fetch(), main(), norm_hydrants(), norm_key(), norm_stations() (+6 more)

### Community 36 - "test_escritorio.py"
Cohesion: 0.13
Nodes (11): ApiError, al(), caida(), caida2(), con_activa(), falla(), nueva_app(), _RE (+3 more)

### Community 37 - "fuel-grid.js"
Cohesion: 0.11
Nodes (15): fuelFractionsText(), WORLDCOVER_CLASSES, assert, bounds, cls, combined, fs, g (+7 more)

### Community 38 - "publico/app.js"
Cohesion: 0.24
Nodes (18): abrirPopup(), acercar(), alCargar(), aplicarCapas(), aviso(), cargarEstado(), cargarFirms(), cargarFocos() (+10 more)

### Community 39 - "test_api.py"
Cohesion: 0.18
Nodes (10): env(), enviar(), meta(), test_camaras_no_exponen_clave(), test_falso_positivo_exige_motivo(), test_flujo_alerta_completo(), test_no_detection_sin_gps(), test_reintento_no_duplica() (+2 more)

### Community 40 - "Handler"
Cohesion: 0.18
Nodes (5): Handler, _skip(), classify_error(), log_event(), _rotate_text_log()

### Community 41 - "src/api.js"
Cohesion: 0.28
Nodes (15): ApiError, avisar(), cerrarSesion(), esNativa(), getServer(), guardar(), login(), oyentes (+7 more)

### Community 42 - "security.py"
Cohesion: 0.17
Nodes (14): camara_actual(), cambiar_mi_clave(), crear_alerta(), crear_camara(), crear_reporte(), crear_usuario(), login(), usuario_actual() (+6 more)

### Community 43 - "Backend"
Cohesion: 0.12
Nodes (16): Backend, Cliente de camara, Estado PENDIENTE, POST /alertas (JSON+JPG, X-Camera-Key), D1 Alertas y fotos (store), D2 Usuarios y sesiones (store), D3 Camaras y claves (store), D4 Cola de alertas (store) (+8 more)

### Community 44 - "camera_sources.py"
Cohesion: 0.17
Nodes (7): build_rtsp_url(), configure_ffmpeg_for_streams(), mask_source(), open_capture(), probe_source(), split_rtsp(), main()

### Community 45 - "medir_rendimiento.py"
Cohesion: 0.24
Nodes (11): analizar(), elegir_videos(), etapa(), trabajo(), f(), informe(), main(), pct() (+3 more)

### Community 46 - "national.js"
Cohesion: 0.13
Nodes (7): CHILE_EDGES, chileEdgesAt(), chileMaskAlpha(), NATION, NATION_AREA, NationalWeatherGrid, WeatherComposite

### Community 47 - "spread-layer.js"
Cohesion: 0.20
Nodes (16): clearSpread(), drawSpread(), fetchElevationLattice(), initSpread(), runSpread(), SPREAD_BANDS, spreadCard(), spreadCardHTML() (+8 more)

### Community 48 - "open_meteo()"
Cohesion: 0.18
Nodes (3): open_meteo(), LogTests, boom()

### Community 49 - "comparar_resultados.py"
Cohesion: 0.20
Nodes (8): comparar(), leer(), main(), mejor_umbral(), tasas(), Comparar, escribe(), f()

### Community 50 - "app/main.py"
Cohesion: 0.17
Nodes (6): AlertaMeta, CamaraIn, CambioClaveIn, LoginIn, Resolucion, UsuarioIn

### Community 51 - "fire_features.py"
Cohesion: 0.15
Nodes (9): build_m2_matrix(), grid_coords(), predict_grid(), proximity(), rasterize_detections(), slope_aspect(), worldcover_to_fuel(), predecir() (+1 more)

### Community 52 - "weather-grid.js"
Cohesion: 0.21
Nodes (6): bilerp(), clamp(), isNum(), uvToWind(), WeatherGrid, windToUV()

### Community 54 - "ciudadanos.py"
Cohesion: 0.17
Nodes (4): _leer_jpg(), registrar(), reporte(), _secreto()

### Community 55 - "m2-flow.test.js"
Cohesion: 0.12
Nodes (13): assert, ctx, els, fs, grid, layers, map, niveles (+5 more)

### Community 57 - "historico.py"
Cohesion: 0.22
Nodes (6): backfill_fires(), _count_rows(), plan_chunks(), resolve_zone(), run(), sources_for()

### Community 58 - "BaseModel"
Cohesion: 0.21
Nodes (4): RegistroIn, ReporteCiudadanoIn, limpiar(), ReporteIn

### Community 59 - "__init__.py"
Cohesion: 0.20
Nodes (3): cargar(), M2NoDisponible, ruta_modelo()

### Community 60 - "altura_a_malla()"
Cohesion: 0.19
Nodes (6): altura_a_malla(), clases_a_malla(), Grilla, M2In, test_altura_a_malla_constante_y_pendiente(), test_clases_a_malla_cuadrantes()

### Community 62 - "api_client.py"
Cohesion: 0.21
Nodes (7): alertas(), alertas_resueltas(), imagen(), login(), _request(), resolver(), _verify()

### Community 63 - "wind-layer.js"
Cohesion: 0.25
Nodes (3): clampWL(), WindParticleLayer, windSpeedToColor()

### Community 64 - "recolector.py"
Cohesion: 0.18
Nodes (6): slope_aspect_from_grid(), collect_weather(), coords_query(), fetch_elevations(), grid_points(), run_terrain()

### Community 65 - "nasa-firms-layer.js"
Cohesion: 0.24
Nodes (10): ensureFireLayers(), fetchFirmsSource(), FIRE_STATE, firePixels, firePixelsToGeoJSON(), firePixelTimestamp(), formatFireTimeLocal(), loadFirePixels() (+2 more)

### Community 66 - "overpass()"
Cohesion: 0.24
Nodes (4): overpass(), _overpass_post(), producer(), OverpassTests

### Community 67 - "App.jsx"
Cohesion: 0.24
Nodes (9): leer(), misReportes(), sesion(), suscribir(), App(), Reportes(), TEXTO, TIPO (+1 more)

### Community 70 - "national.test.js"
Cohesion: 0.17
Nodes (5): assert, ctx, fs, path, vm

### Community 71 - "overpass-proxy.test.js"
Cohesion: 0.20
Nodes (9): assert, clon(), entorno(), fs, jsonRes(), OK, path, SRC (+1 more)

### Community 73 - "fuel-layer.js"
Cohesion: 0.29
Nodes (9): addFuelCoverLayer(), archiveFuelGrid(), classifyWorldCover(), fetchWorldCoverBitmap(), FUEL_GRID_PROMISES, FUEL_GRIDS_READY, loadFuelGrid(), paintFuelGrid() (+1 more)

### Community 74 - "Registro.jsx"
Cohesion: 0.40
Nodes (6): registro(), Registro(), dvRut(), formatearRut(), limpiarRut(), rutValido()

### Community 75 - "medir_falsas_alarmas.py"
Cohesion: 0.38
Nodes (5): analizar(), main(), medir(), run(), tiles()

### Community 78 - "test_backend_client.py"
Cohesion: 0.29
Nodes (6): cliente(), post_ok(), post_red(), post_ssl(), RE, SSLError

### Community 79 - "Actor Instalador"
Cohesion: 0.25
Nodes (9): Actor Instalador, Actor Operador, CU-01 Registrar cámara, CU-02 Monitorear cámaras, CU-04 Revisar alerta, CU-05 Confirmar o descartar alerta, Confirmar o descartar, Revisar foto (+1 more)

### Community 80 - "carnet_sintetico.py"
Cohesion: 0.31
Nodes (5): dorso(), frente(), _jpg(), test_clave_de_camara(), test_multipart_con_metadata_mala()

### Community 81 - "chile-weather-layer.js"
Cohesion: 0.33
Nodes (6): addChileWeatherLayer(), chileStations, fetchDmcCatalog(), fetchDmcMeasurements(), stationColor(), stationsToGeoJSON()

### Community 82 - "local-fire-heat.js"
Cohesion: 0.39
Nodes (8): addLocalFireHeatZones(), clusterFirePixels(), degToCompass(), localHeatZones, localZoneSummaryHTML(), removeLocalZone(), setLocalFireHeatVisible(), updateLocalZonePopupDensity()

### Community 83 - "national-heat.js"
Cohesion: 0.33
Nodes (4): mercLat(), mercY(), NationalHeatLayer, nationalHeatMode()

### Community 85 - "calibrar_indice.js"
Cohesion: 0.33
Nodes (8): analyze(), clamp01(), CLASSES, EVENTS, fireRiskIndex(), main(), mean(), WEIGHTS

### Community 86 - "CamaraVista.jsx"
Cohesion: 0.44
Nodes (6): enviarReporte(), aJpeg(), CamaraVista, FotoCarnet(), Camara(), react

### Community 87 - "Niveles de alerta (fuego+humo, fuego, hu"
Cohesion: 0.22
Nodes (9): Niveles de alerta (fuego+humo, fuego, humo, normal), draw / drawSet, getCameras / startCam / stopCam, iou, loop (inference loop), nms, parseSingleClass, runModel (+1 more)

### Community 88 - "Administrador"
Cohesion: 0.25
Nodes (8): Administrador, Bombero, Camara IP, Instalador, Operador, Servicios externos, Sistema FireWatch (proceso 0), DFD nivel 1

### Community 89 - "Analizar cuadros"
Cohesion: 0.29
Nodes (7): Analizar cuadros, Enviar alerta, Guardar en cola (reintento), Decisión ¿red?, EDT 3. Cliente de cámara (detección multicámara, cola, reconexión), R-03 Falsas alarmas no medidas (16, crítico), R-05 Caídas de red o cámara (9, medio)

### Community 90 - "Estructura de desglose de riesgos (RBS)"
Cohesion: 0.25
Nodes (8): Estructura de desglose de riesgos (RBS), Categoría de riesgo Externo, Categoría de riesgo Legal y ético, R-07 Secretos expuestos (12, alto), R-08 Licencia del SIG Bomberos (9, medio), R-09 Servicios externos caídos (9, medio), R-10 Privacidad de imágenes (10, alto), Categoría de riesgo Seguridad

### Community 94 - "api_client (cliente REST)"
Cohesion: 0.29
Nodes (7): api_client (cliente REST), Carpeta de fotos (JPG de alertas), Cola en disco + cliente HTTP, db.py (SQLite), login_view (inicio de sesion), main.py (rutas REST), security.py (hash, bcrypt, tokens)

### Community 95 - "Actor Admin (2)"
Cohesion: 0.29
Nodes (7): Actor Admin, Actor Bombero, CU-06 Iniciar sesión, CU-07 Administrar usuarios y cámaras, CU-08 Simular propagación, CU-09 Consultar capas de contexto, EDT 5. Mapa de propagación (modelo, calibración Valparaíso 2024 y Biobío 2023, M2)

### Community 96 - "EDT 6. Modelos de fuego y humo (modelos "
Cohesion: 0.29
Nodes (7): EDT 6. Modelos de fuego y humo (modelos A y B, D-Fire, FASDD), R-01 Modelos con bajo rendimiento (25, crítico), R-06 Caída del backend o la base (8, medio), R-11 M2 predice poco (8, medio), R-12 Calibración con un solo evento (12, alto), R-13 Hardware insuficiente (9, medio), Categoría de riesgo Técnico

### Community 97 - "Categoría de riesgo Gestión"
Cohesion: 0.29
Nodes (7): Categoría de riesgo Gestión, R-02 Material de Benjamin Morales no llega (15, crítico), R-04 Plazo corto (16, crítico), R-14 Pérdida de código (10, alto), R-15 Cambios de alcance (9, medio), R-16 Indisponibilidad de integrante (8, medio), R-17 Rúbrica desconocida (12, alto)

### Community 98 - "LimiteEnvios"
Cohesion: 0.38
Nodes (3): LimiteEnvios, test_limitador_no_crece_sin_limite(), test_limitador_ventana_deslizante()

### Community 99 - "water-layer.js"
Cohesion: 0.33
Nodes (4): addWaterSourcesLayer(), buildOverpassQuery(), waterRivers, waterSources

### Community 101 - "scripts"
Cohesion: 0.29
Nodes (7): scripts, android, android:preparar, build, dev, preview, test

### Community 102 - "Estructura de desglose del trabajo (EDT)"
Cohesion: 0.33
Nodes (6): Estructura de desglose del trabajo (EDT), EDT 2. Backend (API, BD, seguridad, pruebas, reportes, endurecimiento), EDT 8. Calidad y cierre, FireWatch (capstone), EDT 1. Gestión y documentación, EDT 7. Sitio web

### Community 103 - "FireMap index.html (mapa publico)"
Cohesion: 0.33
Nodes (6): FireMap index.html (mapa publico), MapLibre GL (CDN), FireMap (README), Endpoints publicos /publico/*, Mapa 3D index.html, alerts-layer.js (alertas de la central)

### Community 104 - "probar_camara.jpg (imagen negra, captura"
Cohesion: 0.33
Nodes (6): probar_camara.jpg (imagen negra, captura de prueba de camara), Camara de vigilancia frente a incendio forestal, Ciclo de respuesta: descarga, camara, alerta, bomberos, extincion, Alerta de incendio en monitor, Bomberos (camion y extincion), Descargar software de deteccion de incendios

### Community 105 - "firestations-layer.js"
Cohesion: 0.40
Nodes (3): addFireStationsLayer(), buildFireStationsQuery(), fireStations

### Community 106 - "inspector.js"
Cohesion: 0.60
Nodes (5): buildInspectorHTML(), fetchElevations(), fmtCoord(), initInspector(), slopeAspect()

### Community 107 - "map-init.js"
Cohesion: 0.53
Nodes (5): AREA, boundsFromCenterKm(), buildCircleGeoJSON(), camerasGeoJSON(), initMap()

### Community 108 - "overpass-utils.js"
Cohesion: 0.53
Nodes (5): fetchOverpass(), OVERPASS_SERVERS, overpassAttempt(), overpassViaProxy(), sleep()

### Community 109 - "Mapa de calor de riesgos (R-xx)"
Cohesion: 0.40
Nodes (5): Mapa de calor de riesgos (R-xx), Matriz probabilidad x impacto (1-5), R-01 (probabilidad 5, impacto 5, riesgo critico), R-02 (prob 3, impacto 5), R-03 y R-04 (prob 4, impacto 4)

### Community 111 - "crear()"
Cohesion: 0.40
Nodes (4): crear(), env(), test_con_proxy_de_confianza_se_usa_la_ultima_ip(), test_tope_global_frena_a_quien_rota_de_ip()

### Community 112 - "LoginWindow"
Cohesion: 0.50
Nodes (3): LoginWindow, run_app(), start_main_dashboard()

### Community 114 - "hydrants-layer.js"
Cohesion: 0.50
Nodes (3): addHydrantsLayer(), buildHydrantsQuery(), hydrants

### Community 116 - "preparar-android.mjs"
Cohesion: 0.40
Nodes (3): faltan, lineas, x

### Community 117 - "camera_manager (hilos, reconexion)"
Cohesion: 0.50
Nodes (4): camera_manager (hilos, reconexion), camera_sources (marcas, URL, sondeo), main_multicamera (panel y dialogos), Modelos ONNX (A fuego, B humo)

### Community 123 - "Escritorio (desktop app)"
Cohesion: 0.67
Nodes (3): Escritorio (desktop app), GET /alertas (token Bearer), PATCH CONFIRMADA / FALSO_POSITIVO (+ motivo)

### Community 124 - "Actor Sistema (cámara)"
Cohesion: 0.67
Nodes (3): Actor Sistema (cámara), CU-03 Detectar y alertar un incendio, Proceso de la alerta (BPMN simplificado)

## Ambiguous Edges - Review These
- `Diagrama de casos de uso` → `CU-10 Generar reporte (optional, dashed)`  [AMBIGUOUS]
  Documentacion/01_Requisitos/diagrama_casos_de_uso.png · relation: references
- `Backend central (FastAPI + SQLite, puerto 8100)` → `Mapa de propagacion (MapLibre + server.py local)`  [AMBIGUOUS]
  Documentacion/02_Arquitectura_y_Diseno/diagramas/01_arquitectura_general.png · relation: shares_data_with
- `probar_camara.jpg (imagen negra, captura de prueba de camara)` → `Camara de vigilancia frente a incendio forestal`  [AMBIGUOUS]
  firewatch-project-camara/probar_camara.jpg · relation: conceptually_related_to

## Knowledge Gaps
- **115 isolated node(s):** `Diagrama de casos de uso`, `CU-05 Confirmar o descartar alerta`, `CU-07 Administrar usuarios y camaras`, `CU-08 Simular propagacion`, `CU-09 Consultar capas de contexto` (+110 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 659 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **49 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Evaluacion de modelos de fuego y humo (README)` connect `Documentacion FireWatch (README)` to `evaluar_modelos.py`?**
  _High betweenness centrality (0.136) - this node is a cross-community bridge._
- **Are the 3 inferred relationships involving `create_app()` (e.g. with `get_con()` and `ip_cliente()`) actually correct?**
  _`create_app()` has 3 INFERRED edges - model-reasoned connections that need verification._
- **What connects `Diagrama de casos de uso`, `CU-05 Confirmar o descartar alerta`, `CU-07 Administrar usuarios y camaras` to the rest of the system?**
  _115 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `carnet.py` be split into smaller, more focused modules?**
  _Cohesion score 0.07205513784461152 - nodes in this community are weakly interconnected._
- **Why does `Metodologia de datos del Mapa 3D` connect `FireWatch resumen de la sesion (mapa 3D)` to `Documentacion FireWatch (README)`?**
  _High betweenness centrality (0.121) - this node is a cross-community bridge._

### Low-confidence Hints
_AMBIGUOUS edges — the extractor was unsure. Verify before acting on these._

- **What is the exact relationship between `Diagrama de casos de uso` and `CU-10 Generar reporte (optional, dashed)`?**
  _Edge tagged AMBIGUOUS (relation: references) - confidence is low._
- **What is the exact relationship between `Backend central (FastAPI + SQLite, puerto 8100)` and `Mapa de propagacion (MapLibre + server.py local)`?**
  _Edge tagged AMBIGUOUS (relation: shares_data_with) - confidence is low._