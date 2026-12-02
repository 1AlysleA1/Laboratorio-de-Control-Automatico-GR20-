# Calibración mecánica de la mesa X–Y (husillo T8 + NEMA 17)

## 1. Resolución teórica
- NEMA 17: 1.8° por paso → 200 pasos/vuelta.
- A4988 a 1/16 (3 jumpers del CNC Shield) → 3200 micropasos/vuelta.
- Husillo T8: 8.0 mm/vuelta.

$$\text{Resolución} = \frac{3200}{8.0} = 400\ \text{micropasos/mm}\quad(2.5\ \mu\text{m por micropaso})$$

- Velocidad validada: 800 micropasos/s = 2.0 mm/s.

## 2. Verificación con vernier (tecla `m` = 4000 micropasos = 10 mm)
Las secciones 2 y 3 se llenan automáticamente con `software/medir_exactitud.py` (guarda `exactitud_resumen.csv` con error en mm y %, σ y juego).

| Eje | Teórico | Medición 1 (mm) | Medición 2 (mm) | Medición 3 (mm) | Error promedio (%) |
|---|---|---|---|---|---|
| X | 10.00 | [LLENAR] | [LLENAR] | [LLENAR] | [LLENAR] |
| Y | 10.00 | [LLENAR] | [LLENAR] | [LLENAR] | [LLENAR] |

Para Y: mandar `M 0 4000` (Enter) después de `z`.

## 3. Juego mecánico (backlash)
Ir 2 mm adelante, volver 2 mm, y medir con la cámara (o reloj comparador) cuánto falta para volver al punto inicial.

| Eje | Juego medido (µm) |
|---|---|
| X | [LLENAR] |
| Y | [LLENAR] |

## 4. Recorrido útil
- X: 0.00 a 17.00 mm (`AREA_X_MM` en el firmware).
- Y: 0.00 a 10.00 mm (`AREA_Y_MM`).
- Si se instalan finales de carrera, medir el recorrido real y actualizar ambos valores aquí y en `escaner.py` (`AREA_MM`).

## 5. Repetibilidad y error acumulado
Ver `software/` (`medir_repetibilidad.py`, `analizar_escaneo.py`) y anotar aquí el resumen:

| Prueba | Sin control | Con control PD |
|---|---|---|
| Repetibilidad: media / desv. / máx (µm) | [LLENAR] | [LLENAR] |
| Error acumulado al final del barrido 10 × 10 (µm) | [LLENAR] | [LLENAR] |

## 6. Medido en el barrido supervisado (video del 23/11/2026)
| Indicador | Valor |
|---|---|
| Escala de la cámara | 21.8 µm/píxel (campo de visión 8.7 × 6.5 mm) |
| Paso entre campos en X (1.889 mm) | 86.6 ± 0.46 px → σ = 10 µm (0.53 %) |
| Desviación máxima de un paso | 16 µm (0.85 %) |
| Giro cámara–mesa | 1.0° |
| Traslape | 78 % (X) / 83 % (Y) |

Detalle en el informe final, sección 11.5.
