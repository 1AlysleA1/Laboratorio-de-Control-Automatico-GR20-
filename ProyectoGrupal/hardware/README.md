# Hardware

| Contenido | Archivo |
|---|---|
| Piezas impresas de la estructura | [`stl/v1`](stl/v1) (cada carpeta trae `LEEME.txt`) |
| Piezas para NEMA 17 y varilla de 10 mm | [`stl/nema17_varilla10`](stl/nema17_varilla10) |
| CAD paramétrico | [`cad/build.py`](cad/build.py) |
| Plano de armado (estructura) | [`plano_de_armado_v1.pdf`](plano_de_armado_v1.pdf) |
| Electrónica, Vref y mediciones | [`electronica.md`](electronica.md) |
| Esquema de conexión | [`esquema_cnc_shield.png`](esquema_cnc_shield.png) |

Todas las piezas caben en una impresora de 18 × 18 × 18 cm. **Imprimir primero `prueba_tolerancias.stl`.**

![Mesa v1](../docs/media/mesa_xy_v1.jpg)

## Piezas a imprimir

| Pieza | Carpeta | Cant. | Nota |
|---|---|---|---|
| prueba_tolerancias | v1 | 1 | calibrar la impresora |
| **soporte_motor_NEMA17_varilla10** | nema17_varilla10 | 2 | centrador Ø23, 4 × M3 a 31 mm |
| **soporte_extremo_varilla10** | nema17_varilla10 | 2 | 608ZZ, varilla Ø10.1 |
| **carro_varilla10** | nema17_varilla10 | 2 | agujeros Ø10.5 (desliza sobre la varilla) |
| placa_intermedia_a / _b | v1 | 1 + 1 | |
| camilla | v1 | 1 | 160 × 130 × 8 mm |
| pinza_portaobjetos | v1 | 2 | |
| soporte_final_carrera | v1 | 2 | opcional (finales de carrera) |
| columna_inferior · columna_superior · brazo_camara | v1 | 1 c/u | soporte de la cámara |

## Componentes

| Componente | Medida | Cant. |
|---|---|---|
| Motor NEMA 17 (17HS4401 o similar) | 1.8°, ~0.4 N·m | 2 |
| Arduino UNO R3 + CNC Shield V3 | | 1 |
| Driver A4988 con disipador | 1/16 de micropaso | 2 |
| Fuente | 12 V, 2 A + capacitor 100 µF / 25 V | 1 |
| Varilla lisa | Ø 10 × 200 mm | 4 |
| Husillo T8 + tuerca | 200 mm, avance 8 mm | 2 |
| Acople flexible | 5 × 8 mm | 2 |
| Rodamiento 608ZZ | 8 × 22 × 7 mm | 2 |
| Final de carrera KW12 (opcional) | | 2 |
| Tornillería | M3 × 8 (motores), M4, prisioneros M3 | ver `plano_de_armado_v1.pdf` |
| Cámara | Canon (barrido supervisado) o webcam USB (lazo PD) | 1 |

Montaje del motor: 4 tornillos **M3 × 8** (M3 × 10 toca fondo); acople de 25 mm; engrasar las varillas.
