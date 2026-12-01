# Software (visión + control)

| Carpeta | Qué es |
|---|---|
| [`laptop_r3/`](laptop_r3) | Programa de la laptop para el Arduino UNO R3 (USB). `escaner.py` es la lógica común: cámara, correlación de fase, calibración, lazo PD, supervisión y mosaico |
| [`uno_q/`](uno_q) | App de App Lab para el UNO Q (`main.py` + copia de `escaner.py`) |
| [`../vision/`](../vision) | Pruebas de visión del 28/09 (ruido, correlación, monitor web) |

## Lazo de control (igual al del artículo)
```
y[k]  = desplazamiento medido por la cámara (mm)
e[k]  = r - y[k]
u[k]  = sat(Kp e[k] + Kd (e[k] − e[k−1]), ±0.195 mm)  ->  pasos del motor
```
PD de la Evaluación 2 por defecto (Kp = 8/27, Kd = 1/27). Con `--kd 0 --kp 0.25` se usa el P de la Evaluación 1.

## Laptop + R3
```bash
cd software/laptop_r3
pip install -r requirements.txt
python escanear_R3.py --puerto COM5 --manual   # prueba con w/a/s/d
python escanear_R3.py --puerto COM5            # 25 fotos
```
Resultados en `escaneo/`: `foto_01..25.png`, `mosaico.png`, `registro.csv` (r, y, e por iteración).

## UNO Q (App Lab)
1. Crear una app nueva. `firmware/uno_q/sketch.ino` va en `sketch/`.
2. `software/uno_q/main.py`, `escaner.py` y `requirements.txt` van en `python/`.
3. Correr la app: homing → calibración → 25 fotos → mosaico.

## Pendiente
- Modo `--sin-control` para la comparación del video.

> **Motor nuevo (NEMA 17 + A4988, 1/16 micropaso):** el lazo y las ganancias no cambian; cambian la saturación (±1.0 mm por periodo, 10 mm/s) y el tamaño del paso (2.5 µm). Ajustar esas constantes en `escaner.py` cuando el firmware STEP/DIR esté listo.
