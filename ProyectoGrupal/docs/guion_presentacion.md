# Guion de la presentación final (≥ 30 min)

| # | Tema | Quién | Min | Apoyo |
|---|---|---|---|---|
| 1 | Problema y objetivo: escanear una muestra con 100 fotos (cuadrícula 10×10); por qué se cambió del microscopio a la mesa X–Y | Michelle | 3 | foto de la mesa, propuesta del profesor |
| 2 | Mecánica: piezas impresas, varilla de 10 mm, husillo T8, finales de carrera | Oscar | 4 | `hardware/plano_de_armado_v1.pdf`, fotos del armado |
| 3 | Electrónica: NEMA 17, A4988 en CNC Shield, Vref, fuente de 12 V, esquema | David | 4 | `hardware/esquema_cnc_shield.png`, `hardware/electronica.md` |
| 4 | Modelo de la planta y G(z) ≈ 1/(z(z−1)) | Alexander | 4 | Evaluaciones 1 y 2 |
| 5 | Diseño del PD, Jury y márgenes (Bode, Nyquist, Nichols) | Michelle | 4 | Evaluaciones 2 y 3, figuras del informe final |
| 6 | Visión: correlación de fase, calibración, fotos repetidas, mosaico | Lesly | 4 | `software/laptop_r3/escaner.py`, `docs/vision.md` (por crear) |
| 7 | **Demo en vivo**: homing, escaneo sin control y con control | Todos | 6 | mesa + laptop |
| 8 | Resultados: repetibilidad, error acumulado, sintonización | Oscar / Alexander | 4 | `pruebas/mediciones/`, gráficas y tablas |
| 9 | Conclusiones, problemas encontrados y mejoras | Michelle | 2 | |
| 10 | Preguntas (evaluación individual) | Todos | — | cada uno domina su parte y la de un compañero |

Total: 35 minutos más preguntas.

## Antes del día

- Ensayo completo con la mesa.
- Baterías y cargadores; fuente de 12 V y cable USB de repuesto.
- Muestra con textura (la correlación de fase no funciona sobre fondo liso) y cámara enfocada.
- Respaldo en video por si la demo falla (enlaces en `docs/videos.md`).
- Puntos que pueden preguntar: por qué cambian los números entre la Evaluación 1 (microscopio, Kp = 0.8, sin latencia) y la Evaluación 2 (mesa, latencia de un periodo, P óptimo Kp = 0.25 y PD con polo triple en z = 1/3).
