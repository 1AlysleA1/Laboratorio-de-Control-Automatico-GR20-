# ===== Prueba de procesamiento con FOTOS (sin cámara) =====
# Estructura esperada:
#   fotos/quieta/  -> 5-10 fotos SIN mover el celular ni la muestra
#   fotos/movida/  -> 5-10 fotos moviendo la muestra un poco entre cada una (en orden)
# Correr:  python3 prueba_vision_fotos.py
import os, csv, glob, time
import cv2
import numpy as np

ANCHO        = 640      # se reescala a este ancho (las fotos del celular son enormes)
UMBRAL_PIXEL = 25
UMBRAL_IGUAL = 5.0      # % para decidir IGUAL / DISTINTA
CARPETA_OUT  = "resultados_fotos"
os.makedirs(CARPETA_OUT, exist_ok=True)

def cargar(carpeta):
    rutas = sorted(glob.glob(os.path.join(carpeta, "*.jp*g")) +
                   glob.glob(os.path.join(carpeta, "*.png")))
    if not rutas:
        raise SystemExit(f"No hay fotos en {carpeta}")
    imgs = []
    for r in rutas:
        img = cv2.imread(r, cv2.IMREAD_GRAYSCALE)
        h, w = img.shape
        img = cv2.resize(img, (ANCHO, int(h * ANCHO / w)), interpolation=cv2.INTER_AREA)
        imgs.append((os.path.basename(r), img))
    # todas del mismo tamaño (por si alguna salió rotada)
    h0, w0 = imgs[0][1].shape
    return [(n, cv2.resize(i, (w0, h0))) for n, i in imgs]

def diferencia_pct(a, b):
    a = cv2.GaussianBlur(a, (5, 5), 0)
    b = cv2.GaussianBlur(b, (5, 5), 0)
    return 100.0 * np.count_nonzero(cv2.absdiff(a, b) > UMBRAL_PIXEL) / a.size

def desplazamiento(a, b):
    h, w = a.shape
    win = cv2.createHanningWindow((w, h), cv2.CV_32F)
    (dx, dy), resp = cv2.phaseCorrelate(a.astype(np.float32), b.astype(np.float32), win)
    return dx, dy, resp

def nitidez(img):
    return cv2.Laplacian(img, cv2.CV_64F).var()

log = open(f"{CARPETA_OUT}/resultados.csv", "w", newline="")
w = csv.writer(log)
w.writerow(["prueba", "foto", "dif_pct", "dx", "dy", "resp", "nitidez", "tiempo_ms"])

def comparar(prueba, nombre, a, b):
    t0 = time.perf_counter()
    d = diferencia_pct(a, b)
    dx, dy, r = desplazamiento(a, b)
    t = (time.perf_counter() - t0) * 1000
    estado = "IGUAL" if d < UMBRAL_IGUAL else "DISTINTA"
    w.writerow([prueba, nombre, f"{d:.2f}", f"{dx:.2f}", f"{dy:.2f}", f"{r:.3f}", f"{nitidez(b):.1f}", f"{t:.1f}"])
    print(f"  {nombre:25s} dif={d:5.1f} % ({estado:8s}) desp=({dx:6.1f},{dy:6.1f}) px  resp={r:.2f}  {t:.0f} ms")
    return d

# ---------- A: ruido (fotos quietas vs la primera) ----------
print("\n[A] Fotos quietas:")
quietas = cargar("fotos/quieta")
ref = quietas[0][1]
difs = [comparar("A_quieta", n, ref, img) for n, img in quietas[1:]]

# ---------- B: desplazamiento sintético ----------
print("\n[B] Desplazamiento sintético conocido:")
for tx, ty in [(5, 0), (0, 10), (20, -15), (50, 30)]:
    M = np.float32([[1, 0, tx], [0, 1, ty]])
    mov = cv2.warpAffine(ref, M, (ref.shape[1], ref.shape[0]), borderMode=cv2.BORDER_REFLECT)
    dx, dy, r = desplazamiento(ref, mov)
    w.writerow(["B_sintetico", f"{tx},{ty}", "", f"{dx:.2f}", f"{dy:.2f}", f"{r:.3f}", "", ""])
    print(f"  real=({tx},{ty})  medido=({dx:.1f},{dy:.1f})  error=({tx-dx:.1f},{ty-dy:.1f}) px")

# ---------- C: fotos movidas (cada una vs la anterior) ----------
print("\n[C] Fotos movidas (consecutivas):")
movidas = cargar("fotos/movida") if os.path.isdir("fotos/movida") else []
for (n0, a), (n1, b) in zip(movidas, movidas[1:]):
    comparar("C_movida", f"{n0}->{n1}", a, b)

log.close()
print("\n===== RESUMEN =====")
if difs:
    rmax = max(difs)
    print(f"Ruido máximo entre fotos quietas: {rmax:.2f} %")
    if rmax < 2:   print("OK: umbral de 5 % con buen margen.")
    elif rmax < 5: print("Justo: use umbral cercano a 10 %.")
    else:          print("Mucho ruido: celular se movió o cambió la exposición.")
print(f"CSV en ./{CARPETA_OUT}/resultados.csv")
