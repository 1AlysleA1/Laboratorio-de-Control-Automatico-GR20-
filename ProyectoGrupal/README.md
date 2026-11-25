# Proyecto grupal: escáner de muestras con mesa X–Y y control por visión

**EL-5409 Laboratorio de Control Automático · Grupo 20 · TEC Alajuela · II Semestre 2026**

> **Trabajo colaborativo del equipo GR20.** El diseño, el código, las simulaciones y los documentos de esta carpeta se desarrollaron en conjunto entre los integrantes del grupo (David, Lesly, Michelle, Oscar y Alexander), repartiendo y revisando las tareas según el plan de trabajo del README principal. Las evaluaciones escritas llevan los nombres de quienes las entregaron.

Mesa X–Y impresa en 3D que mueve una muestra bajo una webcam fija y toma una cuadrícula de **25 fotos (5 × 5)** para armar un mosaico. La posición se controla en **lazo cerrado digital**: la cámara mide cuánto se movió la imagen (correlación de fase) y un controlador **PD** corrige los pasos perdidos y el juego mecánico.

![Mesa X–Y](docs/media/mesa_xy_v1.jpg)

## Cómo funciona

```mermaid
flowchart LR
    R["r[k]<br/>campo siguiente"] --> E(("Σ"))
    E -- "e[k]" --> K["PD: 0.333 e[k] − 0.037 e[k−1]"]
    K --> S["Saturación ±1.0 mm<br/>paso 2.5 µm"]
    S -- "u[k]" --> A["Arduino<br/>acumula pasos<br/>z/(z−1)"]
    A --> M["NEMA 17 + A4988<br/>husillo T8<br/>Gm(s)"]
    M -- "x(t)" --> C["Webcam +<br/>correlación de fase"]
    C -- "latencia z⁻¹" --> Y["y[k]"]
    Y -- "−" --> E
    P["Pasos perdidos,<br/>juego, fricción"] -.-> M
```

| Elemento | Valor |
|---|---|
| Planta pulso | G(z) = G<sub>m</sub>(z)/(z−1) ≈ 1/(z(z−1)) |
| Periodo de muestreo | T = 0.1 s |
| Controlador | PD: K<sub>p</sub> = 8/27, K<sub>d</sub> = 1/27 → polo triple en z = 1/3 (Evaluación 1: P, K<sub>p</sub> = 0.25) |
| Márgenes | Fase 66.4°, ganancia 10.4 dB, M<sub>s</sub> = 1.5 |
| Desempeño | t<sub>s</sub> = 0.6 s sin sobrepaso; error ante rampa 0.34 mm; campo de 9 mm en 1.6 s |
| Motor | NEMA 17 + A4988 a 1/16: 3200 micropasos/vuelta, 2.5 µm por micropaso, 10 mm/s |
| Mecánica | Varilla lisa Ø10, husillo T8 (avance 8 mm), recorrido ≈ 98 × 98 mm |

## Contenido

| Carpeta | Contenido |
|---|---|
| [`hardware/`](hardware) | STL (v1, v2 con luz y piezas para NEMA 17 + varilla 10), CAD, plano de armado, lista de materiales, cableado |
| [`firmware/`](firmware) | Arduino UNO R3 y UNO Q (motores, homing, límites) y sketch de prueba de motores |
| [`software/`](software) | Visión, lazo cerrado y mosaico en Python (laptop o UNO Q) |
| [`simulacion/`](simulacion) | Modelo, Jury, plano z y simulación no lineal (MATLAB y Python) |
| [`docs/`](docs) | Evaluaciones 1, 2 y 3, implementación, especificaciones |
| [`pruebas/`](pruebas) | Pruebas del firmware y del software sin hardware |
| [`bitacora/`](bitacora) | Entradas por sesión (complementa [`BITACORA.md`](BITACORA.md)) |
| [`vision/`](vision) | Pruebas de visión del 28/09 |
| [`legacy/`](legacy) | Código de la primera versión (NEMA 17 + A4988 en UNO Q) |

## Estado

- ✅ Modelo, diseño del controlador y evaluaciones 1–3.
- ✅ Piezas impresas; adaptación a NEMA 17 y varilla de 10 mm.
- 🟡 Firmware STEP/DIR para A4988 (los sketches actuales son para 28BYJ-48).
- ⬜ Integración, pruebas de repetibilidad e informe final (M3–M4).
