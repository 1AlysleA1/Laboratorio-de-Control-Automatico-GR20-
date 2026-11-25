# Estrategia de implementación (Semana 15) · borrador

> Responsable: Oscar Bolaños. Revisar con mediciones reales y pasar al informe final.

## 1. Naturaleza de la implementación: digital y programada

El controlador se implementa **en software** porque las tres partes del lazo ya son digitales:

| Parte | Por qué es digital |
|---|---|
| Sensor | La posición se mide en imágenes, que llegan cada T = 0.1 s. No hay señal continua que procesar. |
| Actuador | Un motor paso a paso se mueve en incrementos (medios pasos). Recibe pulsos, no un voltaje proporcional. |
| Controlador | La ley u[k] = K<sub>p</sub>(r − y[k]) con saturación y cuantización es una ecuación en diferencias: se programa en Python. |

Un controlador analógico (amplificador operacional) no tendría señal continua de posición que procesar ni podría generar pasos. Por eso se descarta.

**Reparto de tareas entre procesadores:**

| Procesador | Tarea | Motivo |
|---|---|---|
| Laptop (o Linux del UNO Q) | Captura, correlación de fase, control P, supervisión 5–10 %, mosaico | OpenCV requiere un procesador de aplicaciones; el ATmega328P (2 KB de RAM) no puede guardar ni una imagen |
| Arduino UNO R3 (o MCU del UNO Q) | Secuencia de medio paso, rampa de velocidad, homing, límites | Tiempo real en µs: la secuencia de pasos no puede depender del sistema operativo |

## 2. Actuador: motor 28BYJ-48 y cantidad de pulsos

| Dato | Valor | De dónde sale |
|---|---|---|
| Ángulo de medio paso del rotor | 5.625° | Hoja de datos |
| Reducción | 1:64 | Hoja de datos |
| Medios pasos por vuelta de salida | 64 × 64 = **4096** | 360° / (5.625°/64) |
| Avance del husillo T8 | 8 mm/rev | 4 entradas × 2 mm |
| **Pulsos por mm** | 4096 / 8 = **512 medios pasos/mm** | |
| **Resolución** | 8 mm / 4096 = **1.953 µm** | |
| Velocidad máxima usada | 1000 medios pasos/s → **1.95 mm/s** | Con rampa; sin rampa arranca a 400 pasos/s (límite de arranque >600 Hz de la hoja de datos) |
| Pasos por campo de 9 mm | 9 × 512 = 4608 | 4.6 s a velocidad máxima |
| Avance máximo por periodo (saturación) | 1000 × 0.1 = 100 medios pasos = **0.195 mm** | |
| Par de autoposicionamiento | ≥ 34.3 mN·m | Hoja de datos |
| Fuerza en la mesa | F = 2π·T·η/p ≈ 2π × 0.034 × 0.3 / 0.008 ≈ **8 N** | Eficiencia de husillo η ≈ 0.3 (supuesta) |
| Fuerza necesaria | < 1 N (fricción de LM8UU con ~0.8 kg) | Margen > 8 veces |

## 3. Driver ULN2003 y potencia eléctrica

| Dato | Valor |
|---|---|
| Resistencia por fase | 50 Ω (hoja de datos) |
| Caída en el ULN2003 (Darlington) | ≈ 1 V |
| Corriente por fase | (5 − 1) V / 50 Ω ≈ **80 mA** |
| Fases encendidas a la vez (medio paso) | 1 o 2 → hasta **160 mA por motor** |
| Dos motores moviéndose | ≈ **0.32 A** pico |
| Potencia | 5 V × 0.32 A ≈ **1.6 W** |
| Límite del ULN2003 | 500 mA por canal → margen de 6 veces |
| Corriente desde los pines del Arduino | ≈ 1 mA por entrada |
| **Fuente elegida** | **5 V, 2 A** → margen de 6 veces; no se alimenta desde el USB del Arduino |

**Calor:** cada motor disipa hasta unos 0.6 W cuando está energizado. El firmware **apaga las bobinas 0.3 s después de cada movimiento**. Lo puede hacer porque el husillo no se devuelve solo (no es *backdrivable*), así que la mesa queda en su lugar.

## 4. Aislamiento y protección

- El ULN2003 tiene **diodos de rueda libre** internos (pin COM a +5 V) que absorben el pico inductivo al apagar cada bobina.
- **Tierra común** entre la fuente de 5 V y el Arduino. Sin ella, las entradas del ULN2003 no tienen referencia.
- No hace falta optoaislamiento: todo trabaja a 5 V, con corrientes bajas y sin cargas de red eléctrica.
- **UNO Q:** sus pines son de 3.3 V. Basta para saturar los Darlington del ULN2003 a 80 mA por fase.

## 5. Sensores de seguridad

- 2 finales de carrera KW12 (contacto NA a GND, `INPUT_PULLUP`) definen el cero de cada eje (*homing*). Hacen clic 8 mm antes del choque mecánico.
- Límite por software: 0 a 92 mm desde el final de carrera.
- Supervisión por diferencia de imágenes: si la foto difiere menos de 5–10 % de la anterior, la mesa no se movió y se reintenta.

## 6. Pendiente de medir para el informe

- [ ] Corriente real por motor con multímetro (en reposo, moviéndose y con bobinas apagadas).
- [ ] Velocidad máxima sin perder pasos (subir `VMAX` hasta que falle y dejar 20 % de margen).
- [ ] Latencia real de la cámara en cuadros.
