# Informe de anti-repetición de alertas

- Estado: terminado
- Ventana: 2026-10-22 00:11:35 a 00:23:37 (12.0 min)
- Backend: https://192.168.1.9:8100
- Enfriamientos usados: humo 600 s, fuego 300 s, crítico 120 s; un incendio se da por terminado tras 180 s sin detecciones

## Resultado

**CUMPLE: las 7 alertas recibidas respetan las reglas** (sin repeticiones dentro del enfriamiento ni niveles menores tras uno mayor).

## Conteo por cámara

| Cámara | SMOKE | FIRE | CRITICAL | Otras | Total |
|---|---|---|---|---|---|
| cam_1 | 1 | 0 | 6 | 0 | 7 |

## Alertas en orden

| Hora | Cámara | Tipo | Desde la anterior | Veredicto | Motivo |
|---|---|---|---|---|---|
| 00:11:42 | cam_1 | SMOKE | - | OK | primera alerta de la cámara |
| 00:11:44 | cam_1 | CRITICAL | 2 s | OK | sube de nivel (SMOKE -> CRITICAL) |
| 00:13:47 | cam_1 | CRITICAL | 123 s | OK | mismo nivel tras el enfriamiento (120 s) |
| 00:15:54 | cam_1 | CRITICAL | 127 s | OK | mismo nivel tras el enfriamiento (120 s) |
| 00:17:54 | cam_1 | CRITICAL | 120 s | OK | mismo nivel tras el enfriamiento (120 s) |
| 00:19:59 | cam_1 | CRITICAL | 124 s | OK | mismo nivel tras el enfriamiento (120 s) |
| 00:22:04 | cam_1 | CRITICAL | 125 s | OK | mismo nivel tras el enfriamiento (120 s) |

## Cómo leerlo

- OK: la alerta sube de nivel o pasó el enfriamiento de su nivel.
- VIOLACION: llegó una alerta del mismo nivel antes del enfriamiento, o de nivel menor sin que pasaran 180 s. Es un defecto a corregir.
- NUEVO_INCIDENTE: nivel menor después de 180 s o más; la cámara pudo dar por terminado el incendio y empezar otro. No es defecto.
- Si reinicias la cámara durante la medición, su memoria de alertas se borra y puede enviar de nuevo de inmediato: no lo cuentes como defecto.
- Este informe solo ve las alertas que llegaron al backend; no mide las que la cámara decidió no enviar.
