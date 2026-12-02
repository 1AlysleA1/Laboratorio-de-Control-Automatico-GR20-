# Software (visión + control)

| Carpeta | Qué es |
|---|---|
| [`laptop_r3/`](laptop_r3) | **Lazo cerrado PD** (Evaluaciones 1–2): `escanear_R3.py` + `escaner.py` (cámara, correlación de fase, calibración, PD, nitidez, metadata y mosaico) |
| [`supervision_canon/`](supervision_canon) | **Barrido supervisado** con la cámara Canon: autoenfoque, punto ancla (4,4), detección de muestra movida |
| [`../vision/`](../vision) | Pruebas de visión del 28/09 |

Pruebas y documentación de visión: [`../vision/`](../vision) · Firmware: [`../firmware/mesa_xy`](../firmware/mesa_xy)

## Lazo de control
```
y[k] = desplazamiento medido por la cámara (mm)
e[k] = r − y[k]
u[k] = sat(Kp e[k] + Kd (e[k] − e[k−1]), ±0.2 mm)   ->   round(u / 2.5 µm) micropasos
```
PD de la Evaluación 2 por defecto (Kp = 8/27, Kd = 1/27). `--kd 0 --kp 0.25` = P de la Evaluación 1. La saturación de 0.2 mm sale de los 2 mm/s validados × T = 0.1 s.

## Uso
```bash
cd software/laptop_r3
pip install -r requirements.txt
python escanear_R3.py --puerto COM5 --manual        # w/a/s/d mueven 1 mm
python escanear_R3.py --puerto COM5                 # 10 x 10 con control PD
python escanear_R3.py --puerto COM5 --sin-control   # lazo abierto, para el video
```
Sin finales de carrera, la posición al arrancar queda como (0,0): colocar la mesa en la esquina de inicio.
Resultados en `escaneo/` o `sin_control/`: fotos, `metadata.json`, `registro.csv` y `mosaico.png`.
