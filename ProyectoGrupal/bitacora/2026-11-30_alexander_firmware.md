# 2026-11-30 · Santos · firmware

| Campo | Detalle |
|---|---|
| Integrante | Santos Alexander López Valles (Alex24-arch) |
| Fecha | 30 de noviembre de 2026 |
| Issues | #22, #23, #24, #25 |

## Objetivo
- #22 Control de motor con aceleración
- #23 Homing de ambos ejes
- #24 Parser del protocolo serial
- #25 Máquina de estados

## Qué se hizo
- [x] Se cargó `firmware/mesa_xy/mesa_xy.ino` (v2) en el Arduino UNO R3 con CNC Shield V3 y 2×A4988 (1/16).
- [x] Se probaron los comandos `?`, `Z`, `M 4000 0`, `4,4` y el paro de emergencia con `x`.
- [x] Se verificó el sentido de cada eje (SIGNO_X / SIGNO_Y) y la referencia de cero.
- [x] Prueba de escaneo con `escanear_R3.py`.

## Resultados
- Los dos motores NEMA17 responden y se mueven a la vez, con rampa trapezoidal y sin perder pasos a 800 pps.
- El parser responde `LISTO` a cada comando `col,fila`, y el paro con `x` detiene ambos ejes de inmediato.
- Los dos ejes se mueven en el sentido correcto.
- Sin finales de carrera (`HAY_FINALES = false`), el homing se hace con `Z` y fija el cero en la posición actual.
- **Resultado general: el firmware v2 funciona correctamente en la mesa.**

## Problemas y decisiones
- Antes, el motor 2 no se movía y todos los comandos llegaban al driver de Y. Se corrigió con los pines del CNC Shield (STEP D2/D3, DIR D5/D6, EN D8).
- Se cambió el motor 28BYJ por un NEMA17 y las varillas de 8 mm por varillas de 10 mm (agujeros de 10.5 mm en el carro y en los soportes).
- El espacio solo funciona como paro fuera de una línea, para no cortar comandos como `M 400 0`.

## Próximos pasos
| Tarea | Responsable | Para |
|---|---|---|
| Hacer merge del PR #41 a `main` | Michelle | Lo antes posible |
| Escaneo 10×10 con la Canon y comparar lazo abierto con PD | Lesly / Oscar | Informe final |
| Agregar fotos y video de la prueba a `docs/` | Equipo | Informe final |
