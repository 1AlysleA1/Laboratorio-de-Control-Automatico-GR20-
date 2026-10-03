# ===== Prueba de procesamiento de imágenes (sin motores) =====
# Correr en PC o en la UNO Q por SSH:  python3 prueba_vision.py
import os, csv, time
import cv2
import numpy as np

CAM_ID       = 0
UMBRAL_PIXEL = 25        # diferencia de intensidad para contar un píxel como cambiado
N_RUIDO      = 10        # fotos para medir el ruido base
CARPETA      = "prueba_vision"
os.makedirs(CARPETA, exist_ok=True)

cam = cv2.VideoCapture(CAM_ID)
if not cam.isOpened():
    raise SystemExit("No se detecta la cámara (revisar CAM_ID o conexión)")
cam.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
cam.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
print(f"Resolución: {int(cam.get(cv2.CAP_PROP_FRAME_WIDTH))}x{int(cam.get(cv2.CAP_PROP_FRAME_HEIGHT))}")

def capturar():
    for _ in range(3):
        cam.grab()
    ok, f = cam.read()
    if not ok:
        raise RuntimeError("Falla de captura")
    return cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)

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

log = open(f"{CARPETA}/resultados.csv", "w", newline="")
w = csv.writer(log)
w.writerow(["prueba", "i", "dif_pct", "dx", "dy", "resp", "nitidez"])

# ---------- Prueba A: ruido base (muestra quieta) ----------
input("\n[A] Ruido base: deje la muestra QUIETA y presione Enter...")
ref = capturar()
cv2.imwrite(f"{CARPETA}/A_ref.png", ref)
difs = []
for i in range(N_RUIDO):
    time.sleep(0.3)
    img = capturar()
    t0 = time.perf_counter()
    d = diferencia_pct(ref, img)
    dx, dy, r = desplazamiento(ref, img)
    t_ms = (time.perf_counter() - t0) * 1000
    difs.append(d)
    w.writerow(["A_ruido", i, f"{d:.2f}", f"{dx:.2f}", f"{dy:.2f}", f"{r:.3f}", f"{nitidez(img):.1f}"])
    print(f"  foto {i}: dif={d:.2f} %  desp=({dx:.2f},{dy:.2f}) px  proceso={t_ms:.0f} ms")
ruido_max = max(difs)
print(f"  -> Ruido promedio {np.mean(difs):.2f} %, máximo {ruido_max:.2f} %")
print(f"  -> Nitidez de referencia: {nitidez(ref):.1f}")

# ---------- Prueba B: desplazamiento sintético (valida el algoritmo) ----------
print("\n[B] Desplazamiento sintético conocido:")
for tx, ty in [(5, 0), (0, 10), (20, -15), (50, 30)]:
    M = np.float32([[1, 0, tx], [0, 1, ty]])
    mov = cv2.warpAffine(ref, M, (ref.shape[1], ref.shape[0]), borderMode=cv2.BORDER_REFLECT)
    dx, dy, r = desplazamiento(ref, mov)
    d = diferencia_pct(ref, mov)
    w.writerow(["B_sintetico", f"{tx},{ty}", f"{d:.2f}", f"{dx:.2f}", f"{dy:.2f}", f"{r:.3f}", ""])
    print(f"  real=({tx},{ty})  medido=({dx:.1f},{dy:.1f})  error=({tx-dx:.1f},{ty-dy:.1f}) px  dif={d:.1f} %")

# ---------- Prueba C: movimiento manual real ----------
print("\n[C] Movimiento real: mueva la muestra un poco a mano en cada paso.")
prev = ref
for i in range(5):
    input(f"  Mueva la muestra ({i+1}/5) y presione Enter...")
    time.sleep(0.3)
    img = capturar()
    cv2.imwrite(f"{CARPETA}/C_{i}.png", img)
    d = diferencia_pct(prev, img)
    dx, dy, r = desplazamiento(prev, img)
    estado = "IGUAL" if d < 5 else "DISTINTA"
    w.writerow(["C_manual", i, f"{d:.2f}", f"{dx:.2f}", f"{dy:.2f}", f"{r:.3f}", f"{nitidez(img):.1f}"])
    print(f"    dif={d:.1f} % ({estado})  desp=({dx:.1f},{dy:.1f}) px  confianza={r:.2f}")
    prev = img

# ---------- Resumen ----------
log.close()
cam.release()
print("\n===== RESUMEN =====")
print(f"Ruido máximo: {ruido_max:.2f} %")
if ruido_max < 2:
    print("OK: un umbral de 5 % tiene buen margen.")
elif ruido_max < 5:
    print("Justo: use umbral cercano a 10 % o suba UMBRAL_PIXEL.")
else:
    print("Mucho ruido: mejore iluminación/enfoque o suba UMBRAL_PIXEL antes de seguir.")
print(f"Datos e imágenes en ./{CARPETA}/")
