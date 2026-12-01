"""
Arma el mosaico de una muestra escaneada con control_microscopio_canon.py.

A diferencia de pegar las fotos lado a lado, mide con correlación de fase
cuánto se corre la imagen entre fotos vecinas (las fotos se traslapan) y
coloca cada foto en su lugar; en los traslapes promedia.

Uso:  python ensamblar_muestra.py fotos_microscopio/Muestra_01_2026-11-25_10-00-00
      (sin argumento usa la carpeta de muestra más reciente)
"""
import glob, os, re, sys
import cv2
import numpy as np

COLS, FILAS = 10, 10
ESCALA_VISTA = 5          # reducción para mostrar en pantalla


def carpeta_muestra():
    if len(sys.argv) > 1:
        return sys.argv[1]
    cand = sorted(glob.glob(os.path.join("fotos_microscopio", "Muestra_*")), key=os.path.getmtime)
    if not cand:
        raise SystemExit("No hay carpetas Muestra_* en fotos_microscopio/. Indique la carpeta como argumento.")
    return cand[-1]


def leer_fotos(carpeta):
    fotos = {}
    for ruta in glob.glob(os.path.join(carpeta, "Foto(*,*).jpg")):
        m = re.search(r"Foto\((\d+),(\d+)\)\.jpg$", ruta)
        if m:
            fotos[(int(m.group(1)), int(m.group(2)))] = cv2.imread(ruta)
    return fotos


def corrimiento(a, b):
    """Corrimiento (dx, dy) en píxeles de la escena entre dos fotos vecinas y su confianza."""
    ga = cv2.cvtColor(a, cv2.COLOR_BGR2GRAY).astype(np.float32)
    gb = cv2.cvtColor(b, cv2.COLOR_BGR2GRAY).astype(np.float32)
    ventana = cv2.createHanningWindow(ga.shape[::-1], cv2.CV_32F)
    (dx, dy), resp = cv2.phaseCorrelate(ga, gb, ventana)
    return np.array([dx, dy]), resp


def main():
    carpeta = carpeta_muestra()
    fotos = leer_fotos(carpeta)
    if not fotos:
        raise SystemExit(f"No se encontraron fotos Foto(x,y).jpg en {carpeta}")
    h, w = next(iter(fotos.values())).shape[:2]
    print(f"{len(fotos)} fotos en {carpeta} ({w} x {h} px)")

    # Paso medio entre columnas y entre filas (mediana de los vecinos confiables)
    pasos_x, pasos_y = [], []
    for (x, y), img in fotos.items():
        if (x + 1, y) in fotos:
            d, r = corrimiento(img, fotos[(x + 1, y)])
            if r > 0.1: pasos_x.append(-d)
        if (x, y + 1) in fotos:
            d, r = corrimiento(img, fotos[(x, y + 1)])
            if r > 0.1: pasos_y.append(-d)
    if pasos_x and pasos_y:
        vx, vy = np.median(pasos_x, axis=0), np.median(pasos_y, axis=0)
        print(f"Paso medido: columna {np.round(vx, 1)} px, fila {np.round(vy, 1)} px")
    else:
        vx, vy = np.array([w, 0.0]), np.array([0.0, h])
        print("Aviso: poca textura para medir el traslape; se pegan las fotos lado a lado.")

    # Posición de cada foto y tamaño del lienzo
    pos = {k: k[0] * vx + k[1] * vy for k in fotos}
    p = np.array(list(pos.values()))
    p0 = p.min(axis=0)
    ancho, alto = int(np.ceil(p[:, 0].max() - p0[0] + w)), int(np.ceil(p[:, 1].max() - p0[1] + h))
    suma = np.zeros((alto, ancho, 3), np.float32)
    peso = np.zeros((alto, ancho, 1), np.float32)
    for k, img in fotos.items():
        x0, y0 = np.round(pos[k] - p0).astype(int)
        suma[y0:y0 + h, x0:x0 + w] += img
        peso[y0:y0 + h, x0:x0 + w] += 1
    mosaico = (suma / np.maximum(peso, 1)).astype(np.uint8)

    salida = os.path.join(carpeta, "Muestra_Completa.jpg")
    cv2.imwrite(salida, mosaico)
    print(f"Mosaico de {ancho} x {alto} px guardado en {salida}")
    cv2.imshow("Muestra ensamblada", cv2.resize(mosaico, (ancho // ESCALA_VISTA, alto // ESCALA_VISTA)))
    print("Presione cualquier tecla en la ventana para salir.")
    cv2.waitKey(0)
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
