# Simulación

| Archivo | Qué hace |
|---|---|
| [`matlab/mesa_xy_control_digital.m`](matlab/mesa_xy_control_digital.m) | Parámetros → G(s) → c2d → G(z) → Jury → barrido de Kp → plano z → escalón y rampa → simulación no lineal → barrido 5×5. Correr sección por sección. Requiere Control System Toolbox (en Octave corre con `pkg load control`). |
| [`python/modelo.py`](python/modelo.py) | Mismos cálculos en Python (verificación independiente) |
| [`python/figs.py`](python/figs.py) | Figuras del artículo |

Resultados clave: estable para 0 < Kp < 1 (sin latencia de cámara: < 2), Kp = 0.25 → polo doble en 0.5, Kv = 2.5 s⁻¹.
