# Pruebas sin hardware

| Prueba | Cómo correrla | Qué verifica |
|---|---|---|
| Firmware R3 en la PC | `cd pruebas/firmware && g++ -std=c++14 -w test_r3.cpp -o test_r3 && ./test_r3` | Homing, movimientos relativos y absolutos, límite por software |
| Escaneo completo virtual | `python pruebas/software/sim_escaneo.py` | Calibración, lazo P, juego, pasos perdidos, ruido, cámara girada 2°, mosaico (resultado en `out/`) |
