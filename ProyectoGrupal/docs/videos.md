# Videos

Los videos no se guardan en el repositorio (pesan mucho): se suben al **Google Drive del grupo** y el enlace va en esta tabla. La guía de grabación (manual, un `.bat` por video y qué hacer con los resultados) está en `Guia_videos_GR20.zip`; los comandos son los de la Tabla 20 del informe final.

| # | Video | Qué muestra | Comando (`software/laptop_r3`) | Enlace |
|---|---|---|---|---|
| 1 | **Sin control** | Barrido 3×3 en lazo abierto; se empuja el carro tras la foto 3 y el error queda: mosaico desalineado | `python escanear_R3.py --puerto COM5 --nx 3 --ny 3 --sin-control` | ⬜ |
| 2 | **Con control PD** | Mismo barrido y mismo empujón; el PD (Kp = 8/27, Kd = 1/27) lo corrige: mosaico continuo | `python escanear_R3.py --puerto COM5 --nx 3 --ny 3` | ⬜ |
| 3 | Sintonización P vs. PD | P (Kp = 0.25) y luego PD: ninguno sobrepasa, el PD llega en menos iteraciones | `--nx 3 --ny 1 --kp 0.25 --kd 0` y luego `--nx 3 --ny 1` | ⬜ |
| 4 | Sintonización, ganancia alta | Kp = 0.8: la mesa oscila antes de quedarse quieta (límite Kp < 1) | `--nx 3 --ny 1 --kp 0.8 --kd 0` | ⬜ |
| 5 | Barrido completo 10×10 | Barrido supervisado (23/11/2026): ancla (4,4), autoenfoque y fotos indexadas | `python control_microscopio_canon.py` (`software/supervision_canon`) | ⬜ |
| — | Animación v1 | Funcionamiento esperado (diseño) | — | _(opcional)_ |

## Datos de cada video
Cada corrida de `escanear_R3.py` deja en su carpeta `registro.csv`, `metadata.json`, `mosaico.png` y las fotos. La comparación sin control vs. con control se obtiene con:

```bash
cd pruebas/software
python analizar_escaneo.py <carpeta_video1> <carpeta_video2>
```

que genera `error_acumulado.png` y `error_acumulado.csv` (subirlos a `pruebas/resultados/`).
