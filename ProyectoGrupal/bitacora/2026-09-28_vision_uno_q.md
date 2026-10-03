# Acta 01 — Validación del sistema de visión en Arduino UNO Q

| Campo | Detalle |
|---|---|
| **Fecha** | 28/09/2026 |
| **Proyecto** | Barrido X/Y de microscopio con motores paso a paso y realimentación por visión |
| **Integrantes presentes** | Alexander _(agregar si participó alguien más)_ |
| **Responsable del acta** | Alexander |

## 1. Objetivo de la sesión
Validar el **sensor del lazo cerrado** (procesamiento de imágenes) antes de integrar los motores:
1. Configurar el Arduino UNO Q y su entorno Linux.
2. Medir el ruido entre imágenes sin movimiento para definir el umbral de comparación.
3. Verificar que la correlación de fase mide desplazamientos correctamente.
4. Medir el tiempo de procesamiento en la placa.

## 2. Actividades realizadas
1. Instalación de **Arduino App Lab 0.10.0** en Windows y configuración inicial de la UNO Q (actualización de software, nombre `Alexander`, Wi-Fi 2.4 GHz, credenciales Linux).
2. Verificación de red: PC (5 GHz) y placa (2.4 GHz) en la misma LAN, `ping` sin pérdidas. IP de la placa: `192.168.100.81`.
3. Instalación de `python3-opencv` y `python3-numpy` en Debian (trixie) de la placa.
4. Toma de 18 fotos con celular fijo: 9 sin movimiento y 9 moviendo una tarjeta.
5. Conversión HEIC → JPG, transferencia por `scp` y ejecución de `../vision/prueba_vision_fotos.py` en la UNO Q.
6. Generación de imágenes de análisis con `../vision/visualizar.py` y visualización en el navegador de la PC.
7. Monitor en tiempo real (`../vision/monitor.py`): servidor web en la UNO Q con los paneles del procesamiento y el historial de comparaciones.

## 3. Método de procesamiento (OpenCV)
| Etapa | Función | Propósito |
|---|---|---|
| Preprocesado | `cvtColor`, `resize` (640 px) | Escala de grises, reducir datos |
| Filtro pasa-bajas | `GaussianBlur 5×5` | Eliminar ruido del sensor |
| Detector de cambio | `absdiff` + umbral 25 → % píxeles | Decidir IGUAL / DISTINTA |
| Sensor de posición | `createHanningWindow` + `phaseCorrelate` | Medir desplazamiento (dx, dy) con precisión subpíxel |
| Calidad | Varianza del Laplaciano | Detectar fotos borrosas |

## 4. Resultados

| Prueba | PC (x86) | **UNO Q** | Criterio | Estado |
|---|---|---|---|---|
| A. Ruido (fotos quietas) | 0.71 % | **0.69 %** | < 2 % | ✅ |
| A. Desplazamiento en reposo | < 1.2 px | **< 1.0 px** | ≈ 0 px | ✅ |
| B. Error con desplazamiento sintético | 0.0 px | **0.0 px** | < 1 px | ✅ |
| C. Desplazamientos detectados (movidas) | −3 a −26 px | **−3.1 a −25.7 px** | Detectar todos | ✅ |
| C. Confianza de correlación (`resp`) | — | **0.73 – 0.85** | > 0.05 | ✅ |
| Tiempo por comparación (640×1138) | ~20 ms | **~275 ms** | < 500 ms | ✅ |

Figuras: `../datos/2026-09-28_prueba_vision/visual/`
- `quieta_01.jpg`: caso IGUAL (0.0 %, círculo sobre la cruz).
- `movida_01.jpg`: caso DISTINTA (6.5 %, desplazamiento −25.7 px).
- `movida_03.jpg`: caso donde el % da IGUAL (3.1 %) pero la correlación sí detecta −6.6 px.

## 5. Decisiones tomadas
1. **Umbral de comparación: 5 %** (ruido máximo 0.69 % → margen > 4 puntos). Rango ajustable 5–10 %.
2. **La correlación de fase es el sensor principal** del lazo; el % de diferencia se usa solo como detector rápido de "no hubo movimiento".
3. **Plataforma: Arduino UNO Q (4 GB)**: el procesamiento (~275 ms) no es el cuello de botella del ciclo mover → asentar → foto.
4. **Software 100 % código abierto**: Python 3, OpenCV (Apache 2.0), NumPy (BSD), Debian Linux.

## 6. Problemas encontrados y solución
| Problema | Causa | Solución |
|---|---|---|
| Arduino IDE mostraba "Arduino Uno" | La UNO Q se gestiona con App Lab, no con el IDE | Usar Arduino App Lab |
| App Lab no avanzaba en la configuración | Botón *Next* fuera de la ventana | Maximizar la ventana |
| `sudo` rechazó la contraseña | Se pegaron varios comandos juntos | Ejecutar comandos uno por uno |
| `scp` no copiaba el archivo | Se ejecutó dentro de la placa | `scp` se corre en PowerShell (Windows) |
| Primer set "quieto" mostró movimiento | Grupos de fotos intercambiados | Reclasificar por hora de captura |
| Movimientos pequeños (3–11 px) daban < 5 % | La tarjeta ocupa poca área de la imagen | Usar la correlación de fase como sensor; en el microscopio se mueve todo el campo |

## 7. Pendientes
- [ ] Conectar la cámara web USB (UVC, según la propuesta de componentes) a la UNO Q y verificar `/dev/video0`.
- [ ] Montar CNC Shield v3 + DRV8825 + NEMA 17 sobre la UNO Q (Fase 3), ajustar Vref y probar el Bridge Python ↔ STM32.
- [ ] Calibración px/paso y validación del modelo discreto de la planta.
- [ ] Pruebas de lazo cerrado con perturbaciones.
- [ ] Copiar a este repositorio el `resultados.csv` generado en la UNO Q (`~/prueba/resultados_fotos/`).
