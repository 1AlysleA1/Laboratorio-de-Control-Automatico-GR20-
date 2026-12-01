# Escáner de muestras con mesa X–Y y control por visión

**EL-5409 Laboratorio de Control Automático · Grupo 20 · TEC, Campus Alajuela · II Semestre 2026**
Profesor: Ing. Luis Carlos Rosales Alpízar

Este repositorio contiene el proyecto final del grupo 20: una mesa X–Y impresa en 3D que mueve una muestra debajo de una cámara fija, toma una cuadrícula de **100 fotos (10 × 10)** y las une en una sola imagen (mosaico). La posición de la mesa se controla en **lazo cerrado digital**: la cámara mide cuánto se movió la imagen y un controlador **PD** corrige los pasos perdidos y el juego mecánico de los motores.

También funciona como bitácora del equipo: cada avance queda registrado en commits, issues y entradas de bitácora.

![Mesa X–Y armada](ProyectoGrupal/docs/fotos/armado/armado/10_mesa_xy_final_perspectiva.jpg)

---

## Contenido

1. [Integrantes](#integrantes)
2. [¿Qué problema resuelve?](#qué-problema-resuelve)
3. [Cómo funciona](#cómo-funciona)
4. [Componentes](#componentes)
5. [Estructura del repositorio](#estructura-del-repositorio)
6. [Cómo usarlo](#cómo-usarlo)
7. [Resultados](#resultados)
8. [Documentación](#documentación)
9. [Organización del trabajo](#organización-del-trabajo)
10. [Recursos](#recursos)

---

## Integrantes

| Integrante | Usuario de GitHub | Área principal |
|---|---|---|
| Santos Alexander López Valles | [@Alex24-arch](https://github.com/Alex24-arch) | Firmware y control |
| José David Vargas García | [@dafta31](https://github.com/dafta31) | Electrónica e integración |
| Oscar Andrés Bolaños Solís | [@Oscar-Electronics](https://github.com/Oscar-Electronics) | Mecánica y pruebas |
| Lesly Mariana Álvarez Álvarez | [@1AlysleA1](https://github.com/1AlysleA1) | Cámara y visión |
| Michelle Gutiérrez Araya | [@Mich-007](https://github.com/Mich-007) | Gestión y documentación |

---

## ¿Qué problema resuelve?

Para fotografiar una muestra completa con una cámara de campo pequeño hay que tomar muchas fotos y moverla entre una y otra. Si se mueve con motores paso a paso en **lazo abierto** (solo mandando pasos), cualquier paso perdido o el juego de la tuerca hacen que las fotos queden desalineadas y el error se acumula.

En este proyecto la cámara se usa también como **sensor de posición**: después de cada movimiento se compara la foto nueva con la anterior, se calcula cuánto se movió realmente la mesa y el controlador corrige la diferencia antes de tomar la siguiente foto.

> **Cambio de planta.** La propuesta original era motorizar la platina de un microscopio (Evaluación 1). Por problemas con la cámara y su conexión a la computadora, el equipo cambió a una mesa X–Y propia con una cámara fija. El modelo y el diseño del controlador se actualizaron en las Evaluaciones 2 y 3.

---

## Cómo funciona

```mermaid
flowchart LR
    R["Referencia r[k]<br/>centro del campo siguiente"] --> E(("Σ"))
    E -- "error e[k]" --> K["Controlador PD<br/>(laptop, Python)"]
    K -- "u[k]: avance en mm<br/>saturado a ±0.2 mm" --> A["Arduino UNO R3<br/>+ CNC Shield"]
    A --> M["2 × NEMA 17 + A4988<br/>husillo T8"]
    M -- "posición x(t)" --> C["Webcam<br/>+ correlación de fase"]
    C -- "medición y[k]<br/>(un periodo de retraso)" --> E
    P["Pasos perdidos,<br/>juego mecánico"] -.-> M
```

En cada periodo (T = 0.1 s):

1. La cámara toma una foto y, con **correlación de fase** (OpenCV), mide el desplazamiento respecto a la foto anterior.
2. Se calcula el error entre la posición deseada y la medida.
3. El controlador PD calcula cuánto avanzar: `u[k] = 0.3333·e[k] − 0.0370·e[k−1]`.
4. El avance se limita a ±0.2 mm, se convierte a micropasos (2.5 µm cada uno) y se envía al Arduino por USB.
5. Cuando el error es menor a 1 píxel se guarda la foto y se pasa al siguiente campo, recorriendo la cuadrícula en **serpentina**.

### Resumen del diseño

| Elemento | Valor |
|---|---|
| Planta discreta | G(z) ≈ 1 / [z(z − 1)] (acumulación de pasos + retraso de la cámara) |
| Periodo de muestreo | T = 0.1 s |
| Controlador elegido | PD por ubicación de polos: K<sub>p</sub> = 8/27, K<sub>d</sub> = 1/27 (polo triple en z = 1/3) |
| Comparado con | P (K<sub>p</sub> = 0.25), PI y PID |
| Estabilidad | Criterio de Jury; margen de fase 66.4°, margen de ganancia 10.4 dB |
| Respuesta | Sin sobrepaso; error en estado estacionario nulo ante escalón |
| Resolución | 2.5 µm por micropaso (NEMA 17 a 1/16 con husillo T8) |

El desarrollo completo está en las [evaluaciones](#documentación).

---

## Componentes

| Parte | Componente |
|---|---|
| Estructura | Piezas impresas en 3D (PLA), varilla lisa de 10 mm, husillo T8 de 8 mm de avance |
| Motores | 2 × NEMA 17 bipolar (2 A, 59 N·cm), trabajando a 1.0 A por fase |
| Drivers | 2 × A4988 a 1/16 de micropaso en CNC Shield V3 (Vref = 0.80 V) |
| Microcontrolador | Arduino UNO R3 |
| Alimentación | Fuente de 12 V, 2 A |
| Sensor | Webcam USB fija sobre la mesa |
| Procesamiento | Laptop con Python 3 (OpenCV, NumPy, pySerial) |

Pines, cálculo del Vref y fotos del cableado: [`ProyectoGrupal/hardware/electronica.md`](ProyectoGrupal/hardware/electronica.md).

---

## Estructura del repositorio

```
├── README.md                     ← este archivo
├── Docs/                         plan de trabajo del curso y propuesta
└── ProyectoGrupal/
    ├── BITACORA.md               índice de la bitácora
    ├── bitacora/                 una entrada por sesión de trabajo
    ├── docs/                     evaluaciones 1–3, informe final, protocolo serial, plan y guion
    ├── hardware/                 piezas STL, plano de armado, electrónica y esquema
    ├── firmware/                 programas del Arduino
    ├── Software/                 programa de la laptop (visión + control)
    ├── simulacion/               modelo, diseño y gráficas (MATLAB y Python)
    ├── pruebas/                  simulador del escaneo y scripts de medición
    └── vision/                   pruebas iniciales de visión (28/09)
```

| Si busca… | Vaya a |
|---|---|
| El modelo y el diseño del controlador | [`ProyectoGrupal/docs/`](ProyectoGrupal/docs) (Evaluaciones 1, 2 y 3) |
| Cómo armar la mesa | [`ProyectoGrupal/hardware/`](ProyectoGrupal/hardware) |
| El código del Arduino | [`ProyectoGrupal/firmware/mesa_xy/`](ProyectoGrupal/firmware/mesa_xy) |
| El código de la laptop | [`ProyectoGrupal/Software/laptop_r3/`](ProyectoGrupal/Software/laptop_r3) |
| Los comandos entre la laptop y el Arduino | [`ProyectoGrupal/docs/protocolo_serial_pc_arduino.md`](ProyectoGrupal/docs/protocolo_serial_pc_arduino.md) |
| Qué hizo el equipo y cuándo | [`ProyectoGrupal/BITACORA.md`](ProyectoGrupal/BITACORA.md) |

---

## Cómo usarlo

### Requisitos

- Python 3.10 o superior.
- Arduino IDE (para cargar el firmware).
- Las librerías de Python:

```bash
pip install opencv-python numpy pyserial
```

### 1. Probar sin hardware (simulador)

No necesita la mesa ni la cámara. Sirve para entender el funcionamiento y ver la diferencia entre trabajar con y sin control.

```bash
cd ProyectoGrupal
python pruebas/software/sim_escaneo.py                # con control PD
python pruebas/software/sim_escaneo.py --sin-control  # sin control (lazo abierto)
```

Los resultados quedan en `out/` y `out_sin_control/`: las fotos, `registro.csv` (error en cada iteración), `metadata.json` y `mosaico.png`.

### 2. Usar la mesa real

1. Cargar [`ProyectoGrupal/firmware/mesa_xy/mesa_xy.ino`](ProyectoGrupal/firmware/mesa_xy/mesa_xy.ino) en el Arduino UNO R3 con el Arduino IDE.
2. Conectar la fuente de 12 V al CNC Shield y el Arduino y la webcam a la laptop por USB.
3. Colocar la mesa en la esquina de inicio (sin finales de carrera, esa posición se toma como 0,0).
4. Correr el programa indicando el puerto del Arduino (en Windows se ve en el Administrador de dispositivos):

```bash
cd ProyectoGrupal/Software/laptop_r3
python escanear_R3.py --puerto COM5                 # escaneo 10 × 10 con control PD
python escanear_R3.py --puerto COM5 --sin-control   # mismo escaneo sin control
python escanear_R3.py --puerto COM5 --manual        # mover a mano con w/a/s/d
```

| Opción | Para qué sirve |
|---|---|
| `--cam 1` | Usar otra cámara si la laptop tiene más de una |
| `--nx 10 --ny 10` | Tamaño de la cuadrícula |
| `--kp 0.25 --kd 0` | Probar el control P en lugar del PD |
| `--carpeta nombre` | Carpeta donde se guardan los resultados |

**Paro de emergencia:** enviar `x` por el monitor serie detiene los dos ejes de inmediato.

---

## Resultados

> _(Completar con los datos medidos en `ProyectoGrupal/pruebas/mediciones/`.)_

| Prueba | Sin control | Con control PD |
|---|---|---|
| Error medio por campo [µm] | | |
| Error máximo [µm] | | |
| Error acumulado al final del barrido [µm] | | |
| Repetibilidad (desviación estándar) [µm] | | |
| Tiempo total del escaneo 10 × 10 [s] | | |

| Mosaico sin control | Mosaico con control |
|---|---|
| _(imagen)_ | _(imagen)_ |

Videos de las pruebas: [`ProyectoGrupal/docs/videos.md`](ProyectoGrupal/docs/videos.md).

---

## Documentación

| Documento | Contenido |
|---|---|
| [Evaluación 1](ProyectoGrupal/docs/evaluacion1) | Modelo del motor, planta discreta, criterio de Jury y control P (propuesta con microscopio) |
| [Evaluación 2](ProyectoGrupal/docs/evaluacion2) | Modelo de la mesa X–Y, diseño por ubicación de polos y comparación P, PI, PD y PID |
| [Evaluación 3](ProyectoGrupal/docs/evaluacion3) | Análisis en frecuencia: Bode, Nyquist, Nichols y márgenes |
| [Informe final](ProyectoGrupal/docs/informe_final) | Informe del proyecto en formato IEEE |
| [Protocolo serial](ProyectoGrupal/docs/protocolo_serial_pc_arduino.md) | Comandos entre la laptop y el Arduino |
| [Plan del equipo](ProyectoGrupal/docs/plan_equipo.md) | Reparto de tareas y calendario |
| [Bitácora](ProyectoGrupal/BITACORA.md) | Registro de cada sesión de trabajo |

---

## Organización del trabajo

El trabajo se organizó con **issues** y **milestones** de GitHub. Cada commit indica el número del issue que avanza (por ejemplo, `#23 homing con A4988`), y cada integrante registra sus sesiones en la bitácora.

| Milestone | Contenido | Avance |
|---|---|---|
| M1 — Factibilidad y diseño | Selección de componentes, protocolo serial, presupuesto, arquitectura | ✅ 9 de 9 |
| M2 — Subsistemas | Mecánica, electrónica, firmware y módulos de software | 🟡 11 de 15 |
| M3 — Integración | Conexión PC–Arduino, lazo completo, cuadrícula 10 × 10, mosaico | 🟡 2 de 5 |
| M4 — Pruebas y entrega | Repetibilidad, error acumulado, informe, presentación, README | ⬜ 0 de 5 |

_Avance al DD/MM/2026._ El detalle está en la pestaña [Issues](https://github.com/1AlysleA1/Laboratorio-de-Control-Automatico-GR20-/issues) y en [Milestones](https://github.com/1AlysleA1/Laboratorio-de-Control-Automatico-GR20-/milestones).

| Integrante | Issues a cargo |
|---|---|
| Alexander | #22, #23, #24, #25 |
| José David | #19, #21, #31, #33 |
| Oscar | #20, #30, #36, #37 |
| Lesly | #26, #27, #29, #32, #35 |
| Michelle | #28, #34, #38, #39, #40 |

---

## Recursos

- Carpeta de Google Drive del grupo (referencias DOI/ISBN, libros y carta al estudiante): https://drive.google.com/drive/folders/1nD4CA9QEoh4x9KC9CmW5UovKb-hPHB3j?usp=sharing
- Plan de trabajo del curso: [`Docs/Proyectos_proyectosgrupales_Plan_de_Trabajo_Control_Automatico.pdf`](Docs/Proyectos_proyectosgrupales_Plan_de_Trabajo_Control_Automatico.pdf)
