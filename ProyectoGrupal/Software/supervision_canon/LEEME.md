# Barrido supervisado con cámara Canon

| Archivo | Qué hace |
|---|---|
| `buscar_camara.py` | recorre los índices 0–4 y muestra cuál es la Canon (cerrar EOS Utility antes) |
| `control_microscopio_canon.py` | barrido 10 × 10 supervisado (V4): autoenfoque Laplaciano + Tenengrad, pre-escaneo de 9 puntos, punto ancla (4,4) con ORB + NCC + correlación de fase, recolocación guiada, paro con `x`/ESC |
| `ensamblar_muestra.py` | arma `Muestra_Completa.jpg` midiendo el traslape entre fotos vecinas con correlación de fase |
| `requirements.txt` | `pip install -r requirements.txt` (opencv-python, pyserial, numpy) |

## Pasos
1. `python buscar_camara.py` → anotar el índice de la Canon y ponerlo en `INDICE_CAMARA`.
2. Poner el puerto del Arduino en `PUERTO_ARDUINO` (ej. `COM7`). Firmware: `firmware/mesa_xy/mesa_xy.ino` (o la v1).
3. `python control_microscopio_canon.py` → ajustar el encuadre con a/s/d/f y ENTER (fija el cero con `z`).
4. Al terminar: `python ensamblar_muestra.py` (usa la última carpeta `Muestra_*`).

| Parámetro | Valor | Qué controla |
|---|---|---|
| `FACTOR_NITIDEZ_OBJETIVO` | 0.55 | meta de nitidez respecto a la mediana de las últimas 8 fotos |
| `MIN_INLIERS_ORB` | 15 | coincidencias mínimas para dar la muestra por presente |
| `UMBRAL_NCC_PRESENTE` | 0.50 | correlación mínima con la referencia del ancla |
| `TIEMPO_ASENTAMIENTO_S` | 0.6 | tiempo mínimo de lectura tras cada movimiento |
| `TIEMPO_ESTABLE_RECOLOCACION_S` | 3.5 | segundos sin movimiento antes de reanudar |

Reemplaza a la carpeta `ProgramaCamara/` de la raíz (versiones anteriores).
