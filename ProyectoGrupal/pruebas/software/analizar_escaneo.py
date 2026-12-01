"""
Error de posición acumulado en el barrido 10x10 (issue #37): compara el escaneo
sin control con el escaneo con control PD, a partir del metadata.json que
deja escanear_R3.py en cada carpeta.

Uso:  python analizar_escaneo.py ../../software/laptop_r3/sin_control ../../software/laptop_r3/escaneo
Genera error_acumulado.png y error_acumulado.csv en esta carpeta.
"""
import csv, json, os, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

AQUI = os.path.dirname(os.path.abspath(__file__))
if len(sys.argv) < 2:
    raise SystemExit(__doc__)
fig, ax = plt.subplots(1, 2, figsize=(10, 3.8))
filas = []
for carpeta in sys.argv[1:]:
    m = json.load(open(os.path.join(carpeta, "metadata.json"), encoding="utf-8"))
    fotos = m["fotos"]
    e = np.array([f["error_um"] for f in fotos])             # error de cada movimiento
    acum = np.cumsum(e, axis=0)                               # error acumulado en la posición
    n = [f["foto"] for f in fotos]
    norma = np.linalg.norm(e, axis=1); norma_acum = np.linalg.norm(acum, axis=1)
    ax[0].plot(n, norma, "o-", ms=3, label=m["modo"])
    ax[1].plot(n, norma_acum, "o-", ms=3, label=m["modo"])
    filas.append([m["modo"], round(norma[1:].mean(), 1), round(norma[1:].max(), 1), round(norma_acum[-1], 1)])
    print(f"{m['modo']}: error por foto medio {norma[1:].mean():.1f} um, máx {norma[1:].max():.1f} um; "
          f"acumulado al final {norma_acum[-1]:.1f} um")
ax[0].set_title("Error de cada movimiento"); ax[1].set_title("Error acumulado")
for a in ax:
    a.set_xlabel("foto"); a.set_ylabel("|error| [µm]"); a.grid(alpha=.3); a.legend(fontsize=8)
fig.tight_layout(); fig.savefig(os.path.join(AQUI, "error_acumulado.png"), dpi=150)
with open(os.path.join(AQUI, "error_acumulado.csv"), "w", newline="") as f:
    w = csv.writer(f); w.writerow(["modo", "error_medio_um", "error_max_um", "error_acumulado_final_um"]); w.writerows(filas)
print("Guardado error_acumulado.png y error_acumulado.csv")
