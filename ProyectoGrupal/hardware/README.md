# Hardware

| Versión | Carpeta | Diferencia |
|---|---|---|
| v1 | [`stl/v1`](stl/v1) | Camilla de 8 mm |
| v2 con luz | [`stl/v2_luz`](stl/v2_luz) | Camilla de 16.5 mm con tiras LED y difusor (luz desde abajo) |
| **Cambio NEMA 17 + varilla 10 mm** | [`stl/nema17_varilla10`](stl/nema17_varilla10) | Reemplaza `carro`, `soporte_motor` y `soporte_extremo` de v1/v2 (ver abajo) |

Cada carpeta trae `LEEME.txt` con la lista de impresión. Todas las piezas caben en una impresora de 18 × 18 × 18 cm (la más grande mide 160 mm). **Imprimir primero `prueba_tolerancias.stl`.** El CAD paramétrico está en [`cad/build.py`](cad/build.py) y el plano de armado en [`plano_de_armado_v1.pdf`](plano_de_armado_v1.pdf).

![Mesa v1](../docs/media/mesa_xy_v1.jpg)

## Piezas a imprimir (18)

| Pieza | Cant. | Medidas (mm) | v1 (g) | v2 (g) |
|---|---|---|---|---|
| prueba_tolerancias | 1 | 140 × 12 × 40 | 33 | 33 |
| soporte_motor | 2 | 12 × 116 × 44 | 19 | 19 |
| soporte_extremo | 2 | 12 × 116 × 44 | 29 | 29 |
| carro | 2 | 50 × 84 × 38 | 91 | 91 |
| placa_intermedia_a / _b | 1 + 1 | 120 × 134 × 6 | 46 | 46 |
| camilla | 1 | 160 × 130 × 8 (v2: 16.5) | 97 | 170 |
| pinza_portaobjetos | 2 | 12 × 28 × 3 | 1 | 1 |
| soporte_final_carrera | 2 | 26 × 20 × 22 | 2 | 2 |
| columna_inferior | 1 | 60 × 60 × 100 | 58 | 58 |
| columna_superior | 1 | 30 × 20 × 155 | 50 | 49 |
| brazo_camara | 1 | 60 × 138 × 40 | 33 | 33 |
| soporte_drivers | 1 | 50 × 106 × 8 | 12 | 12 |
| **Total** | **18** | | **≈ 660** | **≈ 730** |

## Lista de materiales v1 (≈ ₡66 000)

PDF: [`lista_materiales_v1.pdf`](lista_materiales_v1.pdf)

| Material | Medida | Cant. |
|---|---|---|
| Varilla lisa | Ø 8 × 200 mm | 4 |
| Rodamiento lineal LM8UU | 8 × 15 × 24 mm | 8 |
| Husillo T8 + tuerca de bronce | 200 mm, **avance 8 mm** | 2 |
| Acople flexible | 5 × 8 mm | 2 |
| Rodamiento 608ZZ | 8 × 22 × 7 mm | 2 |
| Fuente | 5 V, 2 A | 1 |
| Final de carrera KW12 con rodillo | 20 × 10 × 6.4 mm | 2 |
| Cables dupont H-H | 20 cm | 1 paquete |
| MDF | 9 mm, 320 × 330 mm | 1 |
| Tornillería | M4 (10/16/30/50, 4 de cabeza plana), M3 × 12/8, prisioneros M3 × 5, M2 × 10, M5 × 40 con mariposa | ver PDF |

**v2 agrega:** 1 m de tira LED COB 5 V USB, acrílico opal de 3 mm a 104 × 78 mm, cargador USB 5 V 1 A y atenuador.

## Cableado

| Desde | Hacia |
|---|---|
| ULN2003 eje X: IN1–IN4 | D4, D5, D6, D7 |
| ULN2003 eje Y: IN1–IN4 | D8, D9, D10, D11 |
| Final de carrera X (NA) | D2 y GND |
| Final de carrera Y (NA) | D3 y GND |
| Fuente 5 V 2 A | "+" y "−" de los dos ULN2003 |
| GND de la fuente | GND del Arduino (**tierra común obligatoria**) |
| Motores 28BYJ-48 | Conector blanco de su ULN2003 |

Esquema de conexión (28BYJ-48 + ULN2003): [`esquema_conexion_28byj.png`](esquema_conexion_28byj.png).

![Final de carrera](../docs/media/final_de_carrera.jpg)

## Cambio a NEMA 17 y varilla de 10 mm

No se consiguió varilla de 8 mm ni LM8UU, así que se usa **varilla lisa de 10 mm** con el carro deslizando directo sobre ella, y el motor pasa a **NEMA 17**. Piezas nuevas en [`stl/nema17_varilla10`](stl/nema17_varilla10):

| Pieza | Cant. | Cambio |
|---|---|---|
| `carro_varilla10` | 2 | Agujeros laterales Ø10.5 (deslizamiento, sin LM8UU); centro Ø11 y M3 de la T8 iguales |
| `soporte_motor_NEMA17_varilla10` | 2 | Pared de 5 mm, centrador Ø23 para el NEMA 17, 4 × M3 a 31 mm, varillas Ø10.1 |
| `soporte_extremo_varilla10` | 2 | Varillas Ø10.1, 608ZZ igual |

- Motor: 4 tornillos **M3 × 8** (M3 × 10 toca fondo). El cuerpo queda 0.85 mm sobre la base.
- Acople 5 × 8 mm de 25 mm; 6 mm de holgura con la tuerca al final del recorrido.
- Engrasar las varillas (grasa de litio).
- Driver **A4988** (o DRV8825/TMC2208) con fuente de **12 V 2 A**; el ULN2003 no sirve para el NEMA 17.
