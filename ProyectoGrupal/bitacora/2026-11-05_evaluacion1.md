# 2026-11-05 · Evaluación 1: modelo discreto y estabilidad

| Campo | Detalle |
|---|---|
| Integrantes | _(completar)_ |
| Issues | — |

## Qué se hizo
- Modelo del 28BYJ-48 (K<sub>s</sub> = 17.6 N·m/rad, inercia reflejada), G<sub>m</sub>(s) de 2.º orden, discretización con ZOH.
- Planta pulso con acumulador de pasos z/(z−1) y latencia de cámara z<sup>−1</sup>: G(z) ≈ 1/(z(z−1)).
- Jury: estable para 0 < K<sub>p</sub> < 1; diseño K<sub>p</sub> = 0.25 (polo doble en 0.5).
- Errores: escalón 0, rampa 1/K<sub>v</sub> = 0.40 mm.
- Script de MATLAB que reproduce todo (probado en Octave).

## Resultado
`docs/evaluacion1/` (PDF + LaTeX), `simulacion/matlab/`.

## Pendiente
Medir la latencia real de la cámara para confirmar el modelo.
