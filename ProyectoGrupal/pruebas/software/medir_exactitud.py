"""
Exactitud del desplazamiento y juego mecánico de la mesa X-Y (lazo abierto).

Para cada eje y cada distancia ordenada:
  1. El usuario pone en cero el calibrador o la regla contra el carro.
  2. El programa avanza +d (orden M del firmware) y pide la lectura.
  3. Regresa -d y pide la lectura del regreso: lo que no vuelve a cero es el
     juego mecánico (más el error de posición).
Cada medición se repite N veces. Calcula:
  error [mm]  = medido - ordenado
  error [%]   = (medido - ordenado) / ordenado x 100
  juego [mm]  = lectura al regresar (debería ser 0)
y guarda exactitud.csv y exactitud_resumen.csv en esta carpeta.

Uso (con el firmware mesa_xy.ino cargado):
    python medir_exactitud.py --puerto COM5
    python medir_exactitud.py --puerto COM5 --x 5 10 --y 5 8 --n 3
"""
import argparse, csv, os, sys
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "..", "software", "laptop_r3"))
from escanear_R3 import MesaSerial

MM_POR_PASO = 8.0 / 3200          # husillo T8, 200 pasos x 16 micropasos = 2.5 um

ap = argparse.ArgumentParser()
ap.add_argument("--puerto", required=True)
ap.add_argument("--x", type=float, nargs="+", default=[5.0, 10.0], help="distancias en X [mm] (recorrido 17 mm)")
ap.add_argument("--y", type=float, nargs="+", default=[5.0, 8.0], help="distancias en Y [mm] (recorrido 10 mm)")
ap.add_argument("--n", type=int, default=3, help="repeticiones de cada distancia")
a = ap.parse_args()


def leer(msg):
    while True:
        t = input(msg).strip().replace(",", ".")
        try:
            return float(t)
        except ValueError:
            print("  Escriba un número, por ejemplo 9.98")


mesa = MesaSerial(a.puerto)
filas = []
try:
    print("Coloque la mesa cerca de la esquina de inicio. Se fija como (0,0).")
    mesa.home()
    for eje, distancias in (("X", a.x), ("Y", a.y)):
        for d in distancias:
            n = int(round(d / MM_POR_PASO))
            for i in range(1, a.n + 1):
                print(f"\nEje {eje}, {d} mm, repetición {i}/{a.n}")
                input("  Ponga el calibrador en cero contra el carro y presione ENTER...")
                mesa.mover(n, 0) if eje == "X" else mesa.mover(0, n)
                med = leer(f"  Lectura después de avanzar {d} mm [mm]: ")
                mesa.mover(-n, 0) if eje == "X" else mesa.mover(0, -n)
                reg = leer("  Lectura después de regresar (debería ser 0) [mm]: ")
                err = med - d
                filas.append([eje, d, i, med, round(err, 4), round(100 * err / d, 3), reg])
                print(f"  error = {err * 1000:+.0f} um ({100 * err / d:+.2f} %), juego = {reg * 1000:+.0f} um")
finally:
    mesa.parar()

with open(os.path.join(AQUI, "exactitud.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["eje", "ordenado_mm", "rep", "medido_mm", "error_mm", "error_pct", "regreso_mm"])
    w.writerows(filas)

print("\nRESUMEN (para la tabla del informe)")
print(f"{'Eje':3} {'Ordenado':>9} {'Medido':>9} {'Error':>9} {'Error %':>8} {'sigma':>8} {'Juego':>8}")
resumen = []
for eje in ("X", "Y"):
    for d in sorted({r[1] for r in filas if r[0] == eje}):
        g = [r for r in filas if r[0] == eje and r[1] == d]
        m = np.array([r[3] for r in g]); j = np.array([r[6] for r in g])
        s = m.std(ddof=1) if len(m) > 1 else 0.0
        fila = [eje, d, m.mean(), m.mean() - d, 100 * (m.mean() - d) / d, s, np.abs(j).mean()]
        resumen.append([fila[0]] + [round(v, 4) for v in fila[1:]])
        print(f"{eje:3} {d:9.3f} {fila[2]:9.3f} {fila[3]:+9.3f} {fila[4]:+8.2f} {s:8.3f} {fila[6]:8.3f}")
with open(os.path.join(AQUI, "exactitud_resumen.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["eje", "ordenado_mm", "medido_media_mm", "error_mm", "error_pct", "sigma_mm", "juego_mm"])
    w.writerows(resumen)
print("Guardado en exactitud.csv y exactitud_resumen.csv")
