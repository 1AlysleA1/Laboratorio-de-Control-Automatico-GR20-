# 2026-11-30 · Michelle · gestión: plan, guion y simulador

| Campo | Detalle |
|---|---|
| Integrante | Michelle Gutiérrez Araya |
| Duración | |
| Issues | #28, #34, #38, #39, #40 |

## Objetivo
- #28 Simulador del escaneo
- #34 Cuadrícula (5×5 vs 10×10): se usa 10×10 (100 fotos)
- #38 Informe final
- #39 Presentación
- #40 README final y limpieza

## ¿Qué se hizo?
- [x] Revisé el plan del equipo, el guion y el simulador contra lo que hay en `main` (ya con los PR #41 y #42 fusionados, 01/12/2026).
- [x] Simulador (`pruebas/software/sim_escaneo.py`): la versión que estaba en el repositorio buscaba `escaner.py` en una carpeta que no existe y usaba 8/4096 mm por paso. Lo ajusté para que use `software/laptop_r3/escaner.py` con sus mismos valores (2.5 µm por micropaso, 0.2 mm de saturación, 10×10) y su modo `SIN_CONTROL`, que se activa con `--sin-control`. También le agregué comentarios.
- [x] Plan del equipo (`docs/plan_equipo.md`): reparto por integrante, estado del software, tabla de limpieza del repositorio (#40) y calendario hasta la semana 18.
- [x] Guion de la presentación (`docs/guion_presentacion.md`): temas, responsables y tiempos (35 min más preguntas).
- [x] `BITACORA.md`: completé el índice con las 9 entradas que ya estaban en la carpeta `bitacora/`.
- [x] Borrador del informe final revisado; se sube en un PR aparte cuando el equipo complete sus secciones (#38).
- [ ] Correr `pruebas/software/sim_escaneo.py` con y sin `--sin-control`.
- [ ] Repartir las secciones pendientes del informe y agendar la presentación con el Prof. Rosales.

## Resultados (valores medidos, fotos o capturas)
- 

## Problemas y decisiones
- En el repositorio están `software/` (el `escaner.py` actual: 8/3200, 0.2 mm, 10×10, `SIN_CONTROL`) y `Software/` (la versión vieja del 28BYJ-48: 8/4096, 5×5). En Windows las dos carpetas se mezclan al clonar. Por ahora el simulador busca primero la versión actual; la carpeta vieja se limpia en el #40 (detalle en `docs/plan_equipo.md`).
- Se decidió subir el informe final por separado, para no mezclarlo con estos archivos y poder revisarlo con calma cuando todos hayan aportado su parte.
- 

## Próximos pasos
| Tarea | Responsable | Para |
|---|---|---|
| Escaneo 10×10 en la mesa con tiempo total registrado (#34) | Michelle / Lesly | |
| Unificar `Software/` y `software/` y renombrar las bitácoras sin `.md` (#40) | Michelle | Semana 17 |
| Medir el Vref real y actualizar `hardware/electronica.md` | David | |
| Agendar la presentación (≥ 30 min, a más tardar semana 18) | Michelle | |
| Completar las secciones pendientes del informe | Cada responsable | Semana 17 |
