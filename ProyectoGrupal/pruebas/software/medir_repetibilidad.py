"""
Repetibilidad de posición de la mesa X-Y (issue #36).

Va N veces a un punto lejano y regresa al mismo punto P; en cada regreso la
cámara mide cuánto quedó corrida la imagen respecto a la foto de referencia.
  - sin --con-control: el regreso es solo con los pasos del motor (lazo abierto)
  - con --con-control: tras el regreso el PD corrige con la cámara
Guarda repetibilidad_<modo>.csv y muestra media, desviación estándar y máximo.

Uso:  python medir_repetibilidad.py --puerto COM5 --n 10
      python medir_repetibilidad.py --puerto COM5 --n 10 --con-control
"""
import argparse, csv, os, sys
import numpy as np
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "..", "software", "laptop_r3"))
from escaner import Config, Camara, calibrar, desplazamiento_px, posicionar
from escanear_R3 import MesaSerial

ap = argparse.ArgumentParser()
ap.add_argument("--puerto", required=True)
ap.add_argument("--cam", type=int, default=0)
ap.add_argument("--n", type=int, default=10, help="número de idas y vueltas")
ap.add_argument("--dist", type=float, default=20.0, help="mm que se aleja en X y en Y en cada ida")
ap.add_argument("--con-control", action="store_true")
a = ap.parse_args()

Config.CAM_ID = a.cam
mesa, cam = MesaSerial(a.puerto), Camara(Config)
mm = lambda v: int(round(v / Config.MM_POR_PASO))
P = (mm(Config.INICIO_MM[0]), mm(Config.INICIO_MM[1]))
Q = (P[0] + mm(a.dist), P[1] + mm(a.dist))
modo = "con_control" if a.con_control else "sin_control"
try:
    mesa.home(); mesa.absoluto(*P)
    C, _ = calibrar(mesa, cam, Config); Cinv = np.linalg.inv(C)
    _, ref = cam.foto()
    filas = []
    for i in range(1, a.n + 1):
        mesa.absoluto(*Q); mesa.absoluto(*P)
        if a.con_control:
            _, img, _, it = posicionar(mesa, cam, Config, ref, np.zeros(2), C, Cinv)
        else:
            _, img = cam.foto(); it = 0
        d_px, resp = desplazamiento_px(ref, img)
        e_um = Cinv @ d_px * 1000
        filas.append([i, round(e_um[0], 1), round(e_um[1], 1), round(float(np.linalg.norm(e_um)), 1), it, round(resp, 3)])
        print(f"{i:2d}: error = ({e_um[0]:7.1f}, {e_um[1]:7.1f}) um   |e| = {np.linalg.norm(e_um):6.1f} um")
    nombre = os.path.join(AQUI, f"repetibilidad_{modo}.csv")
    with open(nombre, "w", newline="") as f:
        w = csv.writer(f); w.writerow(["i", "ex_um", "ey_um", "e_norma_um", "iteraciones", "resp"]); w.writerows(filas)
    e = np.array([r[3] for r in filas])
    print(f"\n{modo}: media {e.mean():.1f} um, desviación estándar {e.std(ddof=1):.1f} um, máximo {e.max():.1f} um")
    print("Guardado en", nombre)
finally:
    mesa.parar(); cam.cerrar()
