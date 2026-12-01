# 2026-11-03 · Diseño de la mesa X–Y impresa en 3D

| Campo | Detalle |
|---|---|
| Integrantes | _(completar)_ |
| Issues | — |

## Contexto
Se cambió la planta: en lugar de mover la platina del microscopio con motores NEMA17, se diseñó una **mesa X–Y propia** con cámara fija (webcam Logitech), motores 28BYJ-48 con ULN2003 y Arduino UNO R3. Restricción: impresora de 18 × 18 × 18 cm.

## Qué se hizo
- Diseño paramétrico de 18 piezas (ejes apilados con varillas de 8 mm, LM8UU y husillo T8).
- Camilla de 160 × 130 mm con rebaje de 104 × 78 mm para muestras de hasta 100 × 75 mm (25 fotos).
- Versión 2 con luz LED desde abajo dentro de la camilla.
- Revisión final por simulación: choques en todo el recorrido, alineación de 36 tornillos.

## Problemas y decisiones
- El final de carrera hacía clic 1 mm antes del choque → movido junto al motor (8 mm de margen).
- La cámara no quedaba centrada en el recorrido → columna corrida 4 mm y brazo de 138 mm. Recorrido final de ~98 × 98 mm.
- Los tornillos de la brida T8 tocaban fondo → agujeros de 2.7 × 15 mm, M3 × 12 sin tuerca.
- Perno M5 × 30 muy corto → M5 × 40; refuerzos del brazo rediseñados.

## Resultado
STL en `hardware/stl/v1` y `v2_luz`, lista de materiales (≈ ₡66 000 la v1), animaciones del funcionamiento.
