# Firmware

| Placa | Archivo | Para qué |
|---|---|---|
| **Arduino UNO R3 + CNC Shield V3 + 2 × A4988** | [`mesa_xy/mesa_xy.ino`](mesa_xy/mesa_xy.ino) | Firmware único de la mesa: lazo PD desde Python, barrido por cuadrícula y control manual |
| Versión 1 del equipo | [`mesa_xy_v1_equipo/MotoresNema17-CNC.ino`](mesa_xy_v1_equipo/MotoresNema17-CNC.ino) | Primera versión validada en el laboratorio (800 pps, 10 × 10 en 17 × 10 mm). Se conserva como registro; `mesa_xy.ino` la reemplaza y mantiene su protocolo |
| Prueba de motores | [`prueba_mesa_xy_nema17/prueba_mesa_xy_nema17.ino`](prueba_mesa_xy_nema17/prueba_mesa_xy_nema17.ino) | Diagnóstico de drivers, sentido de giro y calibración de 10 mm (José David) |

## `mesa_xy.ino` (v2)

| v1 (`MotoresNema17-CNC.ino`) | v2 (`mesa_xy.ino`) |
|---|---|
| movimiento bloqueante, un eje y luego el otro | no bloqueante, los dos ejes a la vez, con rampa |
| `col,fila`, teclas, paro con `x` | igual, más `M/A/P/H/Z/V/S/E` para el lazo PD |
| cero con `z` | `z`/`Z`, u homing `H` si hay finales de carrera |
| límites 0–17 / 0–10 mm | iguales |

- Pines del CNC Shield V3: STEP X/Y = D2/D3, DIR X/Y = D5/D6, ENABLE = D8, finales X−/Y− = D9/D10.
- 1/16 de micropaso: 3200 micropasos por vuelta, **400 por mm (2.5 µm)**.
- Movimiento no bloqueante con rampa trapezoidal; velocidad validada **800 micropasos/s (2 mm/s)**, ajustable de 200 a 3200 con `V` o `+`/`-`.
- Recorrido útil 17 × 10 mm (límites por software); cuadrícula 10 × 10 para la orden `col,fila`.
- Referencia: `H` (homing, cuando `HAY_FINALES = true`) o `Z` / `z` (posición actual = 0,0).
- **Paro de emergencia** con `x` en cualquier momento.

Protocolo completo: [`../docs/protocolo_serial_pc_arduino.md`](../docs/protocolo_serial_pc_arduino.md).
Programa de la laptop (lazo PD): [`../software/laptop_r3/escanear_R3.py`](../software/laptop_r3/escanear_R3.py).

### Ajustes al armar
| Constante | Cuándo cambiarla |
|---|---|
| `SIGNO_X`, `SIGNO_Y` | si un eje se mueve al revés |
| `HAY_FINALES` | `true` cuando estén instalados los finales de carrera (#20) |
| `AREA_X_MM`, `AREA_Y_MM` | si se valida un recorrido útil distinto de 17 × 10 mm |
| `COLS`, `FILAS` | si la cuadrícula deja de ser 10 × 10 |
| `APAGAR_EN_REPOSO` | `true` (como la v1): libera bobinas al terminar cada movimiento; `false` mantiene el par de retención |
