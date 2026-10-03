# Sistema de visión (OpenCV)

| Script | Uso |
|---|---|
| `prueba_vision.py` | Prueba con cámara USB: ruido, desplazamiento sintético y movimiento manual |
| `prueba_vision_fotos.py` | Igual, pero leyendo fotos de `fotos/quieta` y `fotos/movida` |
| `visualizar.py` | Genera imágenes de 4 paneles por comparación (`resultados_visual/`) |
| `monitor.py` | Monitor web en tiempo real: `python3 monitor.py [fotos | 0 | http://IP-CEL:8080/shot.jpg]` → abrir `http://IP-PLACA:8000` |

Requisitos en la UNO Q: `sudo apt install python3-opencv python3-numpy`
