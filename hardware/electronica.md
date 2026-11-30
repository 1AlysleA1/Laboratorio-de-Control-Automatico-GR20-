# Electrónica: Arduino UNO R3 + CNC Shield V3 + A4988 + NEMA 17

Esquema: [`esquema_cnc_shield.png`](esquema_cnc_shield.png) · Firmware: [`../firmware/mesa_xy/`](../firmware/mesa_xy) · Protocolo: [`../docs/protocolo_serial_pc_arduino.md`](../docs/protocolo_serial_pc_arduino.md)

## Motores

NEMA 17 bipolar, **2 A por fase**, **59 N·cm (84 oz·in)**, cuerpo de 48 mm, 4 cables con conector para impresora 3D.

## Conexiones (fijas por el CNC Shield V3)

| Señal | Eje X | Eje Y | Nota |
|---|---|---|---|
| STEP | D2 | D3 | un pulso = un micropaso |
| DIR | D5 | D6 | sentido de giro |
| ENABLE | D8 | D8 | compartido; LOW = habilitado |
| Micropaso | 3 jumpers | 3 jumpers | M0, M1, M2 puestos = 1/16 |
| Motor | conector X (2B 2A 1A 1B) | conector Y | pares de bobina: ≈ 1.5 Ω entre cables |
| Final de carrera | X− (D9) | Y− (D10) | señal + GND; poner `HAY_FINALES = true` en el firmware |
| Potencia | bornera 12 V | bornera 12 V | solo motores; con 100 µF / 25 V |

La lógica se alimenta por el USB del Arduino. El zócalo Z queda vacío.

## Por qué estos componentes (para el informe)

- **Pulsos:** 200 pasos/vuelta × 16 micropasos = 3200 micropasos/vuelta. Con husillo T8 de 8 mm: **400 micropasos/mm → 2.5 µm por micropaso**.
- **Velocidad:** validada a 800 micropasos/s = 2 mm/s; en un periodo de control (T = 0.1 s) la mesa avanza como máximo 0.2 mm. Se puede subir hasta 3200 micropasos/s (8 mm/s) con `V` si no se pierden pasos.
- **Corriente:** el A4988 regula la corriente de cada bobina por troceado (*chopper*). Con L ≈ 3.2 mH y R ≈ 1.5 Ω, L/R ≈ 2.1 ms ≪ T, así que la corriente llega a su valor de régimen en cada paso.
- **Motor:** el NEMA 17 de 2 A y 59 N·cm tiene par de sobra para una mesa XY de este tamaño. Se trabaja a 1.0 A por fase, la mitad del nominal, lo que reduce calentamiento del motor y del driver y deja margen para no perder pasos.
- **Fuente:** 12 V da margen de tensión para que la corriente suba rápido a velocidad alta. Con 1.0 A por fase, el troceado toma de la fuente bastante menos que la corriente de bobina; una fuente de **12 V 2 A** es suficiente. Si se sube la corriente por encima de 1.5 A por fase, conviene una de **12 V 3 A**.

## Ajuste del Vref (límite de corriente)

`I_max = Vref / (8 · Rs)`  →  `Vref = 8 · Rs · I_max`

1. Ver el valor de **Rs** impreso junto al chip: `R100` = 0.1 Ω, `R068` = 0.068 Ω, `R050` = 0.05 Ω.
2. Elegir `I_max` = **1.0 A** (la mitad del nominal del motor, 2 A; el A4988 sin ventilador se calienta por encima de ~1.2 A).
3. Con Rs = 0.1 Ω: **Vref = 8 · 0.1 · 1.0 = 0.80 V** (hasta 0.96 V si el motor pierde pasos).
4. Medir con el multímetro entre el tornillo del potenciómetro y GND, con VMOT conectado y **el motor desconectado**. Girar suave.

## Mediciones

| Medición | Eje X | Eje Y |
|---|---|---|
| Rs del módulo (Ω) | 0.1  | 0.1 |
| Vref ajustado (V) | 0.80 (calculado) | 0.80 (calculado) |
| Corriente calculada (A) | 1.0 | 1.0 |
| Resistencia de bobina A / B (Ω) | ≈ 1.5 / ≈ 1.5 | ≈ 1.5 / ≈ 1.5 |
| Velocidad máxima sin perder pasos (micropasos/s) | ≈ 3200 | ≈ 3200 |
| Temperatura del A4988 tras 5 min (°C) | < 60 | < 60 |

## Lista de verificación antes de energizar

- [ ] Capacitor de 100 µF con la polaridad correcta en VMOT.
- [ ] 3 jumpers de micropaso puestos bajo X y bajo Y.
- [ ] A4988 insertado con la orientación correcta (pin EN del driver sobre EN del shield).
- [ ] Motores conectados **antes** de encender los 12 V (nunca conectar/desconectar con VMOT encendido).
- [ ] Disipador puesto en cada A4988.
- [ ] Vref ajustado a 0.80 V antes de conectar el motor al driver.
