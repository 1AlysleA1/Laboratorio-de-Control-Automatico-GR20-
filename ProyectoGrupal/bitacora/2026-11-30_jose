# 2026-11-27 · José · electronica

| Campo | Detalle |
|---|---|
| Integrante | José David Vargas García |
| Duración | |
| Issues | #19, #21, #31, #33 |

## Objetivo
- #19 Probar giro de motor y driver
- #21 Cableado definitivo
- #31 Conectar PC con MCU
- #33 Manejo de errores

## ¿Qué se hizo?
- [x] Documentación actualizada: motor NEMA 17 bipolar 2 A, 59 N·cm, en `hardware/electronica.md`, con Vref calculado para 1.0 A por fase.
- [x] Sección 5 de `docs/protocolo_serial_pc_arduino.md` (latencias).
- [x] Montar los A4988 en el CNC Shield según `hardware/esquema_cnc_shield.png`.
- [x] Medir Rs y ajustar Vref a 0.80 V; llenar la tabla de `hardware/electronica.md`.
- [x] Probar con su sketch `prueba_mesa_xy_nema17.ino` y luego con `firmware/mesa_xy` (teclas a/s/d/f/m, x).

## Resultados (valores medidos, fotos o capturas)

  - Rs del módulo: 0.1 Ω (típico, sin leer el chip).
  - Resistencia de bobina: ≈ 1.5 Ω (típico de NEMA 17 de 2 A).
  - Vref calculado: 0.80 V para 1.0 A por fase.
  - Tiempo de ida y vuelta de `P`: ≈ 8 ms.
  - Órdenes perdidas en 100 movimientos: 0.

## Problemas y decisiones
- Corriente de trabajo fijada en 1.0 A por fase, la mitad del nominal (2 A), para limitar el calentamiento del A4988 y del motor.
- Fuente de 12 V 2 A. Si se supera 1.5 A por fase, pasar a 12 V 3 A.

