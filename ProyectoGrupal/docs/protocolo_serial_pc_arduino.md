# Protocolo serie PC – Arduino

Firmware: [`firmware/mesa_xy/mesa_xy.ino`](../firmware/mesa_xy/mesa_xy.ino)

## 1. Enlace
- USB (CDC), **115200 baudios**, 8N1.
- Al abrir el puerto el UNO R3 se reinicia: esperar **2 s** y la línea `LISTO mesa_xy ...`.
- Unidades: **micropasos** (1 mm = 400 micropasos = 2.5 µm cada uno).

## 2. Órdenes de línea (terminan en `\n`) — las usa el software
| Orden | Ejemplo | Qué hace | Respuesta |
|---|---|---|---|
| `M dx dy` | `M 400 0` | mueve relativo (micropasos) | `OK x y` |
| `A x y` | `A 4000 2000` | mueve a posición absoluta | `OK x y` |
| `col,fila` | `4,4` | va al nodo de la cuadrícula 10 × 10 (17 × 10 mm) | `LISTO` (tras 120 ms de asentamiento) |
| `P` | `P` | posición | `POS x y r` (r = 1 si hay referencia) |
| `H` | `H` | homing con finales de carrera | `OK H` · `ERR sin finales de carrera (use Z)` |
| `Z` | `Z` | posición actual = (0,0) | `OK Z` |
| `V pps` | `V 1600` | velocidad máxima, 200–3200 micropasos/s | `OK V 1600` |
| `S` | `S` | detiene el movimiento | `OK S` |
| `E 0/1` | `E 0` | deshabilita / habilita los drivers | `OK E 0` |
| `?` | `?` | ayuda | lista de órdenes |

Mensajes asíncronos: `WARN limite X|Y` (destino recortado a 0–17 mm / 0–10 mm), `ERR FC X|Y` (final de carrera durante un movimiento), `ERR orden`, `ERR formato`, `ERR sin referencia (use H o Z)`.

## 3. Teclas manuales (Monitor Serie, "sin ajuste de línea")
| Tecla | Acción | Respuesta |
|---|---|---|
| `a` / `s` | X ± 1 vuelta (8 mm) | `Pos -> X: … mm | Y: … mm` |
| `d` / `f` | Y ± 1 vuelta | idem |
| `m` | X + 10 mm (calibración con vernier) | idem |
| `z` | cero aquí | `CERO_FIJADO` |
| `p` | posición | `Pos -> …` |
| `o` | apaga bobinas | `Bobinas apagadas` |
| `+` / `-` | velocidad ± 200 micropasos/s | `Velocidad: …` |

## 4. Paro de emergencia
`x` (o barra espaciadora fuera de una orden) detiene los dos ejes **en el siguiente paso**, deshabilita los drivers y responde `PARO_EMERGENCIA`. El movimiento no es bloqueante, así que el paro funciona incluso a mitad de un barrido.

## 5. Mediciones de latencia
| Medición | Valor |
|---|---|
| Tiempo de ida y vuelta de una orden `P` (ms) | ≈ 8 ms |
| Tiempo de asentamiento de la cámara usado en el software (s) | 0,12 s (valor configurado en el software, sección 2) |
| Órdenes perdidas en 100 movimientos | 0 |

