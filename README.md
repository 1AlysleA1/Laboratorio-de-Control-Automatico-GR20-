# Laboratorio de Control Automatico — Repositorio Oficial del GR #2

## Descripción del Repositorio
Este repositorio está destinado exclusivamente al desarrollo, documentación y registro de las actividades prácticas y tareas directas realizadas en el laboratorio. Funciona como un entorno de trabajo colaborativo y como soporte digital de la bitácora (cuaderno de ingeniería), garantizando la trazabilidad, el orden y la transparencia en cada etapa del desarrollo.

## Integrantes del Equipo
* **David**
* **Lesly**
* **Michelle**
* **Oscar**
* **Alexander**

## Propósito del Repositorio
* **Control de Versiones:** Centralizar el código, diseños y esquemáticos desarrollados durante las sesiones de laboratorio.
* **Respaldo de Bitácora:** Documentar el avance cronológico, pruebas, análisis de datos y hallazgos técnicos.
* **Trabajo Colaborativo:** Facilitar la integración y revisión del trabajo entre los miembros del equipo.

## Link del Google Drive
Este es el Google Drive para guardar referencias ya sean DOI o ISBN, tambien agregue los libros y la carta al estudiante.
https://drive.google.com/drive/folders/1nD4CA9QEoh4x9KC9CmW5UovKb-hPHB3j?usp=sharing

# Plan de trabajo del proyecto

## M1 — Factibilidad y diseño

| Milestone | Responsabilidad | Responsable | Issue | Apoyo / colaboración |
|---|---|---|---|---|
| M1 | Confirmar captura de la cámara desde la PC | I4 | #1 | I5 |
| M1 | Medir torque de las perillas X e Y | I1 | #2 | I2 |
| M1 | Medir recorrido, vueltas y backlash | I1 | #3 | I3 |
| M1 | Seleccionar motores, drivers y fuente | I2 | #4 | I1, I3 |
| M1 | Seleccionar microcontrolador y definir pinout | I3 | #5 | I2 |
| M1 | Definir protocolo serial PC–MCU | I5 | #6 | I3, I4 |
| M1 | Elaborar BOM y presupuesto | I5 | #7 | I1, I2 |
| M1 | Crear diagrama de bloques y arquitectura del sistema | I5 | #8 | Todos |
| M1 | Definir criterio objetivo de foto adecuada | I4 | #9 | I5 |

## M2 — Desarrollo de subsistemas

| Milestone | Responsabilidad | Responsable | Issue | Apoyo / colaboración |
|---|---|---|---|---|
| M2 | Diseñar e imprimir soportes de motores | I1 | #10 | I2 |
| M2 | Diseñar acople banda/polea del eje X | I1 | #11 | I2 |
| M2 | Diseñar acople banda/polea del eje Y | I1 | #12 | I2 |
| M2 | Probar giro del motor y driver en protoboard | I2 | #13 | I3 |
| M2 | Instalar finales de carrera de referencia | I2 | #14 | I3 |
| M2 | Realizar cableado definitivo con protecciones | I2 | #15 | I3 |
| M2 | Programar motor paso a paso con aceleración | I3 | #16 | I2 |
| M2 | Implementar homing de ambos ejes | I3 | #17 | I1 |
| M2 | Implementar parser del protocolo serial | I3 | #18 | I5 |
| M2 | Implementar máquina de estados | I3 | #19 | I5 |
| M2 | Crear módulo de captura y guardado de tiles | I4 | #20 | I5 |
| M2 | Implementar evaluación de calidad de imagen | I4 | #21 | I5 |
| M2 | Crear simulador del MCU para desarrollo en paralelo | I5 | #22 | I3 |
| M2 | Crear orquestador del barrido en serpentina | I4 | #23 | I3, I5 |
| M2 | Calibrar pasos por cuadro y traslape | I1 | #24 | I3, I4 |
| M2 | Diseñar y validar cuadrícula con identificadores | I1, I4 | #35* | I2 |

## M3 — Integración del sistema

| Milestone | Responsabilidad | Responsable | Issue | Apoyo / colaboración |
|---|---|---|---|---|
| M3 | Conectar PC con MCU: GOTO y DONE reales | I3 | #25 | I2, I5 |
| M3 | Ejecutar lazo completo en cuadrícula 3×3 | I4 | #26 | I3, I5 |
| M3 | Implementar manejo de errores y pausa para reenfoque | I4 | #27 | I3, I5 |
| M3 | Escalar a cuadrícula 10×10 | I5 | #28 | I3, I4, I1 |
| M3 | Crear y validar el mosaico final | I4 | #29 | I5 |
| M3 | Implementar y sintonizar PID de posición en X e Y | I3 | #36* | I1, I2 |

## M4 — Pruebas y entrega

| Milestone | Responsabilidad | Responsable | Issue | Apoyo / colaboración |
|---|---|---|---|---|
| M4 | Medir repetibilidad de posición | I2 | #30 | I1, I3 |
| M4 | Medir error de posición acumulado | I2 | #31 | I1, I3 |
| M4 | Elaborar informe final | I5 | #32 | Todos |
| M4 | Preparar presentación y demostración final | I5 | #33 | Todos |
| M4 | Finalizar README y limpiar el repositorio | I5 | #34 | I4 |

---
