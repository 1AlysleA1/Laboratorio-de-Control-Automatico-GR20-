# 2026-11-25 — Cambio a NEMA 17, varilla de 10 mm y evaluaciones 2 y 3

| Campo | Valor |
|---|---|
| Participantes | Equipo GR20 (trabajo compartido) |
| Issues | — |

## Qué se hizo
- Armado de la mesa: prueba de motores 28BYJ-48 con `firmware/prueba_motores`. Problemas encontrados: puerto COM ocupado al subir, salida serie con basura por alimentación y un driver sin LEDs por cableado de pines cruzado.
- No se consiguió varilla de 8 mm ni LM8UU: se pasó a **varilla de 10 mm** con el carro deslizando (agujeros de 10.5 mm).
- Se cambió el motor a **NEMA 17**: nuevos `soporte_motor` y `soporte_extremo` (`hardware/stl/nema17_varilla10`).
- La tuerca T8 antibacklash se usa sin resorte (la visión compensa el juego).
- **Evaluación 2** actualizada al NEMA 17 + A4988: G(z) sigue ≈ 1/(z(z−1)), el PD no cambia; un campo de 9 mm baja de 5.0 s a 1.6 s.
- **Evaluación 3** (análisis en frecuencia) entregada: Bode/Nyquist/Nichols del lazo, compensadores, PID frecuencial, H∞ y matriz de selección.

## Pendiente
- Firmware STEP/DIR para A4988 y fuente de 12 V.
- Ajustar `escaner.py` a 2.5 µm por micropaso y saturación de 1.0 mm.
- Repetir la prueba de motores con el NEMA 17.
