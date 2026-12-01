# Cuaderno de actas — Proyecto final

| # | Fecha | Tema | Resultado |
|---|---|---|---|
| 01 | 28/09/2026 | [Validación del sistema de visión en Arduino UNO Q](bitacora/2026-09-28_vision_uno_q.md) |  Sensor de visión validado (ruido 0.69 %, error sintético 0 px, 275 ms/comparación) |
| 02 | 03/11/2026 | [Diseño de la mesa X–Y impresa en 3D](bitacora/2026-11-03_diseno_mesa_xy.md) |  18 piezas, versiones v1 y v2, revisión de choques |
| 03 | 05/11/2026 | [Evaluación 1: modelo discreto y estabilidad](bitacora/2026-11-05_evaluacion1.md) |  G(z) ≈ 1/(z(z−1)); estable para 0 < Kp < 1; Kp = 0.25 |
| 04 | 09/11/2026 | [Código de control y plan de trabajo](bitacora/2026-11-09_codigo_y_plan.md) |  Firmware R3/UNO Q y software probados en simulación |
| 05 | 25/11/2026 | [Cambio a NEMA 17, varilla de 10 mm y evaluaciones 2 y 3](bitacora/2026-11-25_nema17_y_evaluaciones.md) |  Piezas nuevas, Ev. 2 actualizada, Ev. 3 entregada |
| 06 | 27/11/2026 | [Electrónica: A4988 en CNC Shield y prueba de motores (José)](bitacora/2026-11-30_jose_electronica.md) |  Vref calculado 0.80 V (1.0 A/fase), 0 órdenes perdidas en 100 movimientos |
| 07 | 30/11/2026 | [Firmware v2 `mesa_xy` en la mesa (Alexander)](bitacora/2026-11-30_alexander_firmware.md) |  Ambos NEMA 17 sin perder pasos a 800 pps; parser y paro de emergencia OK |
| 08 | 30/11/2026 | [Visión: captura, nitidez y mosaico (Lesly)](bitacora/2026-11-30_Lesly) |  Escaneos 3×3 y 10×10; mosaico armado con `ensamblar_muestra.py` |
| 09 | 30/11/2026 | [Gestión: plan del equipo, guion y simulador (Michelle)](bitacora/2026-11-30_michelle_gestion.md) |  Plan y guion listos; simulador alineado con `escaner.py` (10×10, modo sin control) |
| 10 | 01/12/2026 | [Gestión: README, rutas, medición de exactitud y orden de la bitácora (Michelle)](bitacora/2026-12-01_michelle_gestion.md) |  README actualizado, rutas corregidas, `medir_exactitud.py` agregado, copias repetidas de la bitácora borradas |
