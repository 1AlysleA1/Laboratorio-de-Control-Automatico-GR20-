# Especificaciones de desempeño

Son las metas contra las que se valida el sistema en la Semana 16. Las que salen del diseño se comprobaron en simulación (`simulacion/matlab`); las físicas se miden con `registro.csv`.

| # | Especificación | Meta | Cómo se verifica | Simulación |
|---|---|---|---|---|
| E1 | Estabilidad | Todos los polos con \|z\| < 1 | Jury y raíces de P(z) | ✅ \|z\| = 0.5 |
| E2 | Sobrepaso ante un cambio de campo | 0 % | Gráfica y[k] de `registro.csv` | ✅ 0 % |
| E3 | Error en estado estable (escalón) | < 1 píxel (~20 µm con lente macro) | Error final de cada foto | ✅ 0 (±1 µm de cuantización) |
| E4 | Tiempo de asentamiento de la parte lineal | < 1 s (10 periodos) | Iteraciones después de salir de saturación | ✅ 0.8 s |
| E5 | Rechazo de pasos perdidos y juego | El error vuelve a < 1 px | Perturbar a mano y medir | ✅ |
| E6 | Barrido completo | 25 fotos sin fotos repetidas | Supervisión de 5–10 % | ✅ |
| E7 | Tiempo total del barrido | < 5 min | Cronómetro | ✅ ~2.5 min (estimado) |
| E8 | Mejora frente a lazo abierto | Error con control < error sin control | Comparar los dos modos | ⬜ |
