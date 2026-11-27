# FireMap

Página pública del mapa de FireWatch (para todo el público). Solo lectura: sin sesión ni formularios.

## Qué muestra
- Vista 2D y 3D (con switch) y botón "Ver todo Chile".
- Incendios confirmados por un operador (no sale foto, cámara, operador ni descartes).
- Focos de calor de la NASA (FIRMS), últimas 24 h.
- Tráfico en vivo (TomTom).
- "Acercar al foco" y, para el foco elegido, las 3 compañías de bomberos más cercanas y los grifos en 1,5 km, desde la copia local del SIG Bomberos (firewatch-project-mapa/data/bomberos). Si esa copia no existe, usa OpenStreetMap.
- Sin propagación ni herramientas de bomberos (eso queda solo en el programa de escritorio).

## Archivos
index.html, style.css, app.js (MapLibre desde CDN, sin build).

## Cómo se sirve
El backend la entrega en /mapa (https://IP:8100/mapa/). Por defecto busca esta carpeta (FireMap) al lado de firewatch-project-backend; se puede cambiar con la variable FIREWATCH_WEB.
Endpoints que usa: /publico/focos, /publico/firms, /publico/trafico, /publico/cerca, /publico/estado.
Variables del backend: FIRMS_MAP_KEY y TOMTOM_KEY (en su .env) y, opcional, FIREWATCH_BOMBEROS (carpeta con stations.json y hydrants.json).

## Datos de bomberos
SIG Bomberos de Chile: uso académico, copia local, sin redistribuir; citar la fuente. El backend solo entrega las 3 compañías y los grifos cercanos a un foco, nunca la base completa.
