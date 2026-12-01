# 2026-12-01 · Michelle · gestión: README, rutas, medición de exactitud y orden de la bitácora

| Campo | Detalle |
|---|---|
| Integrante | Michelle Gutiérrez Araya |
| Duración | |
| Issues | #36, #38, #39, #40 |

Continúa la entrada del 30/11/2026 ([`2026-11-30_michelle_gestion.md`](2026-11-30_michelle_gestion.md)).

## Objetivo
- #40 README final y limpieza del repositorio
- #36 Apoyo a la medición de repetibilidad y exactitud
- #38 y #39 Preparar el informe final y la presentación

## ¿Qué se hizo?
- [x] Se fusionó el PR #43 (plan del equipo, guion de la presentación y simulador actualizado).
- [x] Se actualizó el `README.md` principal (PR #44): descripción del proyecto, integrantes, funcionamiento del lazo, componentes, estructura del repositorio, cómo usarlo y organización del trabajo.
- [x] Corrección de rutas: la versión actual de `escaner.py` quedó en `software/laptop_r3/` (minúscula) y la vieja en `Software/`. Se corrigieron las rutas en `README.md`, `docs/plan_equipo.md`, `docs/guion_presentacion.md` y en los comentarios de `pruebas/software/sim_escaneo.py`, que ahora busca primero en `software/`.
- [x] Se agregó `pruebas/software/medir_exactitud.py` (#36): mide el error de desplazamiento en mm y en %, la desviación estándar y el juego mecánico con calibrador.
- [x] `BITACORA.md`: se corrigieron los enlaces a la bitácora de José (`2026-11-30_jose_electronica.md`) y a la mía.
- [x] Se borraron dos copias repetidas de mi bitácora del 30/11 que se habían subido con nombres incorrectos (`2026-11-02michelle_gestion_informe.md` y `2026-11-10 michelle_gestion_informe.md`). Queda solo `2026-11-30_michelle_gestion.md`.
- [x] Se preparó una guía de repaso para la presentación (funcionamiento del lazo, modelo, diseño del PD, Jury, márgenes y preguntas de práctica) para repartirla al equipo.
- [ ] Unificar `software/` y `Software/` en una sola carpeta (#40).
- [ ] Corregir en `BITACORA.md` el enlace de la fila 08 al nuevo nombre de la bitácora de Lesly (`2026-11-30_lesly_vision.md`), con su visto bueno.

## Resultados (valores medidos, fotos o capturas)
- Todavía no hay mediciones de la mesa real en el repositorio. Los programas ya están listos: `escanear_R3.py` (con y sin `--sin-control`), `analizar_escaneo.py`, `medir_repetibilidad.py` y `medir_exactitud.py`.
- 

## Problemas y decisiones
- En Windows las carpetas `software/` y `Software/` se mezclan al clonar, y Git marca como modificados archivos que nadie tocó. Esos archivos no se deben subir hasta unificar las carpetas.
- Se detectó una diferencia en el Kp de la Evaluación 1: el documento del repositorio usa Kp = 0.25 y los cálculos del microscopio usaban Kp = 0.8. Queda por acordar con el equipo cuál se presenta.
- Los cálculos de la Evaluación 2 suponen 10 mm/s y la mesa real se validó a 2 mm/s. El diseño del PD no cambia, pero se debe aclarar en el informe.
- 

## Próximos pasos
| Tarea | Responsable | Para |
|---|---|---|
| Escaneos 10×10 con y sin control, repetibilidad y exactitud en la mesa real (#34, #36, #37) | Alexander / Lesly / Oscar | |
| Subir los datos medidos a `pruebas/mediciones/` | Oscar | |
| Acordar el Kp de la Evaluación 1 que se presenta | Todo el equipo | |
| Unificar `software/` y `Software/` (#40) | Michelle | Semana 17 |
| Completar las secciones pendientes del informe e integrarlo (#38) | Cada responsable / Michelle | Semana 17 |
| Agendar la presentación y hacer 2 ensayos (#39) | Michelle | Semana 18 |
