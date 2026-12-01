# Plan del equipo GR20 (semanas 16 a 18)

| Integrante | Área | Issues | Entregables en el repo | Sección del informe |
|---|---|---|---|---|
| Santos Alexander López Valles | Firmware y control | #22, #23, #24, #25 | `firmware/mesa_xy/`, `software/laptop_r3/escaner.py` y `escanear_R3.py`, videos de sintonización | Firmware y software · Sintonización |
| José David Vargas García | Electrónica e integración | #19, #21, #31, #33 | `hardware/electronica.md` (pasar el Vref de *calculado* a *medido*), `hardware/esquema_cnc_shield.png`, `firmware/prueba_mesa_xy_nema17/`, fotos del cableado | Actuadores, drivers y potencia |
| Oscar Andrés Bolaños Solís | Mecánica y pruebas | #20, #30, #36, #37 | `pruebas/mediciones/` con CSV y gráficas, videos sin/con control, enlaces en `docs/videos.md` | Mecánica · Pruebas y validación |
| Lesly Mariana Álvarez Álvarez | Cámara y visión | #26, #27, #29, #32, #35 | parte de visión de `software/laptop_r3/escaner.py`, `docs/vision.md` (por crear), mosaico en `datos/` | Correlación de fase · Visión |
| Michelle Gutiérrez Araya | Gestión y documentación | #28, #34, #38, #39, #40 | `docs/informe_final/`, `pruebas/software/sim_escaneo.py`, `docs/guion_presentacion.md`, README | Marco teórico · Consistencia con el modelo |


## Software: estado al 01/12/2026

`software/laptop_r3/escaner.py` (PR #41, ya fusionado) está al día: 8/3200 mm por micropaso (2.5 µm), saturación de 0.2 mm, cuadrícula 10 × 10 (100 fotos), área útil de 17 × 10 mm y modo `SIN_CONTROL` para el video de comparación. `pruebas/software/sim_escaneo.py` usa ese mismo archivo, así que lo que funcione en el simulador corre igual en la mesa.

## Limpieza del repositorio (#40)

| Problema | Qué hacer |
|---|---|
| Hay dos carpetas, `software/` (versión actual: 8/3200, 10 × 10, `SIN_CONTROL`, con `requirements.txt` y `escanear_R3.py`) y `Software/` (versión vieja del 28BYJ-48: 8/4096, 5 × 5, con una copia de `sim_escaneo.py`, `Readme.md` y `supervision_canon/`). En Windows se mezclan al clonar. | Dejar una sola carpeta, `software/`. Mover a ella lo que todavía sirva de `Software/` (`supervision_canon/` y el `Readme.md`), y borrar `Software/laptop_r3/escaner.py` y `Software/sim_escaneo.py` (el simulador bueno es `pruebas/software/sim_escaneo.py`). Revisar antes con Alexander y Lesly. |
| Las bitácoras `bitacora/2026-11-30_Lesly` y `bitacora/2026-11-30_jose` no tienen extensión `.md`, así que GitHub no las muestra con formato. | Renombrarlas a `.md` y actualizar los enlaces de `BITACORA.md`. |
| Hay dos índices de bitácora: `BITACORA.md` y `bitacora/README.md`. | Dejar uno solo (o que `bitacora/README.md` solo remita a `BITACORA.md`). |
| `bitacora/2026-11-03_diseno_mesa_xy.md` y `2026-11-05_evaluacion1.md` dicen "Integrantes: _(completar)_". | Que el equipo complete quién participó. |

## Calendario

| Cuándo | Qué |
|---|---|
| Esta semana | Medir el Vref real · escaneo 10 × 10 en la mesa con tiempo total (#34) · agendar la presentación |
| Semana 16 | Lazo cerrado completo en la mesa · pruebas de repetibilidad y error acumulado · videos sin/con control y de sintonización |
| Semana 17 | Cada quien completa su sección PENDIENTE del informe · Michelle integra · limpieza del repositorio (#40) · bitácora consolidada |
| Semana 18 | Ensayo de la demo con todos (al menos 2 veces, #39) · presentación de al menos 30 min en el laboratorio |

Ya hecho: montaje de los A4988 en el CNC Shield y prueba de los motores (José, 27/11/2026) · firmware v2 `mesa_xy` probado en la mesa (Alexander, 30/11/2026) · escaneos 3 × 3 y 10 × 10 y mosaico (Lesly, 30/11/2026) · PR #41 y #42 fusionados (01/12/2026).

## Reglas de trabajo

- Commits con el número del issue: `#23 homing con A4988`.
- Al terminar un issue, cerrarlo con un comentario breve de cómo se resolvió.
- Los datos medidos (CSV, fotos, mosaicos) se suben tal como salen; nada se edita a mano.
- Los videos van al Drive del grupo y el enlace en `docs/videos.md`.
