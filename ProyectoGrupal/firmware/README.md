# Firmware

Los dos sketches hacen lo mismo y **no necesitan librerías externas**:
- secuencia de medio paso del 28BYJ-48 (4096 pasos por vuelta, 512 por mm);
- rampa de velocidad de 400 a 1000 medios pasos/s;
- homing con los finales de carrera (búsqueda rápida, retroceso, aproximación lenta);
- límite por software de 0 a 92 mm;
- bobinas apagadas 0.3 s después de cada movimiento.

| Placa | Archivo | Comunicación |
|---|---|---|
| Arduino UNO R3 | [`uno_r3/mesa_xy_R3/mesa_xy_R3.ino`](uno_r3/mesa_xy_R3/mesa_xy_R3.ino) | Serie USB 115200: `H`, `M dx dy`, `A x y`, `P`, `V pps`, `S` |
| Prueba de motores | [`prueba_motores/prueba_motores.ino`](prueba_motores/prueba_motores.ino) | Serie 115200: `a`/`s` X ±1 vuelta, `d`/`f` Y ±1 vuelta, `m` X 10 mm, `+`/`-` velocidad, `c` finales, `o` apagar |
| Arduino UNO Q (MCU) | [`uno_q/sketch.ino`](uno_q/sketch.ino) | Bridge de App Lab: `home`, `mover`, `absoluto`, `estado`, `parar`, `velocidad` |

Si un eje se aleja del final de carrera durante el homing, poner `SIGNO_X` o `SIGNO_Y = -1`.

Prueba sin placa: [`../pruebas/firmware`](../pruebas/firmware).

> **Estos sketches son para 28BYJ-48 + ULN2003.** El equipo cambió a **NEMA 17 + A4988** (STEP/DIR, 400 micropasos/mm con 1/16). Falta adaptar el firmware; como referencia está el código anterior con A4988 en [`../legacy/uno_q_a4988`](../legacy/uno_q_a4988).
