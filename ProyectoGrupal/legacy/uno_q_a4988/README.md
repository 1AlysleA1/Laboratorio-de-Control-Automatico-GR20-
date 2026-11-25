# Control de motores (borrador, sin probar en hardware)

- `sketch/sketch.ino`: STM32 de la UNO Q. Pines según **CNC Shield v3** (X: STEP 2/DIR 5, Y: STEP 3/DIR 6, EN 8, finales 9 y 10). AccelStepper + Bridge (`mover`, `ocupado`, `home`, `pos_x`, `pos_y`).
- `python/main.py`: lazo cerrado por visión. Correlación de fase como sensor, control proporcional (KP), reintento si la imagen sale IGUAL.

Estado: pendiente de cableado y pruebas (Fase 3).
