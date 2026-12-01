# Sistema de visión

Hay dos programas, con funciones distintas:

| Programa | Para qué | Autoría |
|---|---|---|
| [`software/laptop_r3/escaner.py`](../software/laptop_r3/escaner.py) + `escanear_R3.py` | **Lazo cerrado PD** de posición con correlación de fase (lo que se diseñó en las evaluaciones y se mide en las pruebas) | Equipo |
| [`software/supervision_canon/`](../software/supervision_canon) (`control.py`, `buscar_camara.py`, `ensamblar_muestra.py`) | **Barrido supervisado** con la cámara Canon: autoenfoque Laplaciano + Tenengrad, pre-escaneo de 9 puntos, punto ancla central (`(2,2)` en 5×5 / `(4,4)` en 10×10) con ORB + NCC + correlación de fase, detección de muestra movida, salida con `ESC` y carpetas por muestra | Lesly |

Los dos usan el mismo firmware (`firmware/mesa_xy`): `escaner.py` con las órdenes `M/A/P`, y el programa Canon con `col,fila → LISTO` (además de `z` para fijar origen, `o` para liberar bobinas y `x` para paro). La arquitectura del programa Canon está en [`arquitectura_lazo_cerrado_vision.md`](arquitectura_lazo_cerrado_vision.md).

## `escaner.py`

| Función | Qué hace | Issue |
|---|---|---|
| `Camara.foto()` | descarta cuadros viejos del búfer y devuelve una foto fresca (color y gris) | #26 |
| `desplazamiento_px()` | correlación de fase con ventana de Hanning: corrimiento subpíxel entre dos fotos + confianza | #32 |
| `calibrar()` | mueve 1 mm en X y en Y y obtiene la matriz C (px/mm) con escala, signo y giro de la cámara | #30 |
| `nitidez()` | varianza del Laplaciano; si es menor a `NITIDEZ_MIN` la foto se marca BORROSA | #27 |
| `diferencia_pct()` | % de píxeles distintos; si la foto es casi igual a la anterior, se repite el movimiento | #33 |
| `posicionar()` | lazo PD por eje (o lazo abierto con `SIN_CONTROL`) | #32 |
| `escanear()` | barrido en serpentina 10 × 10 dentro de 17 × 10 mm | #29 |
| `armar_mosaico()` | pega las fotos según la posición medida y promedia los traslapes | #35 |

## Barrido supervisado y ensamblaje (`control.py` y `ensamblar_muestra.py`)

| Componente / Archivo | Qué hace |
|---|---|
| `control.py` | barrido supervisado en cuadrícula configurada (actualmente `5 × 5` con centro ancla `(2,2)`), espera de asentamiento de cámara, evaluación de nitidez (Laplaciano + Tenengrad), verificación de presencia/alineación y guardado en `fotos_microscopio/Muestra_XX_AAAA-MM-DD_HH-MM-SS/` |
| `ensamblar_muestra.py` | selecciona subcarpetas de `fotos_microscopio/`, normaliza tamaño/faltantes en grilla `5 × 5`, concatena con `cv2.hconcat` y `cv2.vconcat`, permite salir o cambiar de muestra con `ESC` y guarda `<Nombre_de_la_Muestra>_Completa.jpg` en Imágenes (`Pictures\Muestras_Microscopio`) |

## Salidas de cada escaneo

| Archivo | Contenido |
|---|---|
| `foto_01.png … foto_25.png` | fotos de cada campo (en `escanear_R3.py`) |
| `Foto(x,y).jpg` | fotos de cada cuadro dentro de `fotos_microscopio/Muestra_XX_AAAA-MM-DD_HH-MM-SS/` (en `control.py`) |
| `metadata.json` | por foto: fila, columna, posición pedida y medida (mm), error (µm), iteraciones, nitidez, diferencia y hora |
| `registro.csv` | cada iteración del lazo: referencia, medición, error y confianza |
| `mosaico.png` / `_Completa.jpg` | imagen panorámica ensamblada |

## Ajustes

- `NITIDEZ_MIN` / `UMBRAL_MIN_ABSOLUTO`: tomar 5 fotos enfocadas y 5 desenfocadas de la muestra, ver los valores que imprime la consola y poner el umbral entre ambos grupos.
- `EXPOSICION`: fijarla (por ejemplo -6) si la imagen parpadea; con exposición automática la diferencia entre fotos sube sin que la mesa se mueva.
- `TRASLAPE`: 30 % deja margen para que la correlación de fase tenga textura común entre campos vecinos.
- `TIEMPO_ASENTAMIENTO_S` y `UMBRAL_ESCENA_ESTABLE`: ajustar si la cámara presenta latencia o búfer atrasado tras cada movimiento en `control.py`.
