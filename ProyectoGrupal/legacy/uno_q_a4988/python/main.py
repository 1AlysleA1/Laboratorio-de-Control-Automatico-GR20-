# ===== UNO Q - Lado Linux: visión + lazo cerrado de posición =====
import os, time
import cv2
import numpy as np
from arduino.app_utils import App, Bridge

# ---------------- Parámetros ----------------
UMBRAL_IGUAL   = 5.0    # % de píxeles cambiados; por debajo -> "imagen igual" (probar 5-10)
UMBRAL_PIXEL   = 25     # diferencia de intensidad (0-255) para contar un píxel como cambiado
PASOS_X, PASOS_Y = 400, 400   # pasos por campo (dar ~20-30 % de traslape)
N_X, N_Y       = 10, 10       # campos del barrido
PX_POR_PASO_X  = 1.2    # calibrar con calibrar()
PX_POR_PASO_Y  = 1.2
SIGNO_X, SIGNO_Y = -1, -1     # sentido imagen vs. motor (lo da calibrar())
TOL_PX         = 3.0    # error de posición aceptable en píxeles
KP             = 0.8    # ganancia proporcional de la corrección
RESP_MIN       = 0.05   # confianza mínima de la correlación de fase
MAX_INTENTOS   = 5
T_ASENT        = 0.25   # s de asentamiento tras mover
CARPETA        = "capturas"

cam = cv2.VideoCapture(0)
os.makedirs(CARPETA, exist_ok=True)

# ---------------- Utilidades ----------------
def capturar():
    for _ in range(3):              # descartar frames viejos del buffer
        cam.grab()
    ok, f = cam.read()
    if not ok:
        raise RuntimeError("Falla de cámara")
    return cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)

def mover(dx, dy):
    Bridge.call("mover", int(dx), int(dy))
    while Bridge.call("ocupado"):
        time.sleep(0.01)
    time.sleep(T_ASENT)

def diferencia_pct(a, b):
    a = cv2.GaussianBlur(a, (5, 5), 0)
    b = cv2.GaussianBlur(b, (5, 5), 0)
    d = cv2.absdiff(a, b)
    return 100.0 * np.count_nonzero(d > UMBRAL_PIXEL) / d.size

def desplazamiento(a, b, esperado):
    """Desplazamiento medido (px) de b respecto a a, desenvuelto hacia el esperado."""
    h, w = a.shape
    win = cv2.createHanningWindow((w, h), cv2.CV_32F)
    (dx, dy), resp = cv2.phaseCorrelate(a.astype(np.float32), b.astype(np.float32), win)
    # la correlación de fase es periódica: elegir la solución más cercana a lo esperado
    dx = min((dx, dx - w, dx + w), key=lambda v: abs(v - esperado[0]))
    dy = min((dy, dy - h, dy + h), key=lambda v: abs(v - esperado[1]))
    return dx, dy, resp

# ---------------- Lazo cerrado por paso ----------------
def paso_controlado(prev, sx, sy):
    esp = (sx * PX_POR_PASO_X * SIGNO_X, sy * PX_POR_PASO_Y * SIGNO_Y)
    mover(sx, sy)
    for i in range(MAX_INTENTOS):
        act = capturar()
        dif = diferencia_pct(prev, act)

        # Perturbación 1: la imagen no cambió -> el eje no se movió
        if dif < UMBRAL_IGUAL:
            print(f"  [!] Imagen igual ({dif:.1f} %) -> reenviando movimiento ({i+1})")
            mover(sx, sy)
            continue

        dx, dy, resp = desplazamiento(prev, act, esp)
        if resp < RESP_MIN:          # muestra sin textura: no se puede medir, se acepta
            print(f"  [~] Correlación baja ({resp:.2f}), se acepta en lazo abierto")
            return act

        ex, ey = esp[0] - dx, esp[1] - dy
        print(f"  dif={dif:.1f} %  medido=({dx:.1f},{dy:.1f})  error=({ex:.1f},{ey:.1f}) px")

        # Perturbación 2: se movió, pero no lo correcto (pasos perdidos, holgura)
        if abs(ex) <= TOL_PX and abs(ey) <= TOL_PX:
            return act
        cx = round(KP * ex / (PX_POR_PASO_X * SIGNO_X))
        cy = round(KP * ey / (PX_POR_PASO_Y * SIGNO_Y))
        print(f"  [c] Corrigiendo ({cx},{cy}) pasos")
        mover(cx, cy)

    raise RuntimeError("No se logró la posición: revisar motor/driver")

# ---------------- Barrido en serpentina ----------------
def barrido():
    Bridge.call("home")
    while Bridge.call("ocupado"):
        time.sleep(0.05)
    time.sleep(T_ASENT)

    prev = capturar()
    cv2.imwrite(f"{CARPETA}/f_0_0.png", prev)

    for j in range(N_Y):
        if j > 0:                                   # bajar una fila
            prev = paso_controlado(prev, 0, PASOS_Y)
            cv2.imwrite(f"{CARPETA}/f_{j}_{(N_X-1) if j % 2 else 0}.png", prev)
        sentido = 1 if j % 2 == 0 else -1
        for k in range(1, N_X):
            col = k if sentido == 1 else N_X - 1 - k
            print(f"Campo fila {j}, col {col}")
            prev = paso_controlado(prev, sentido * PASOS_X, 0)
            cv2.imwrite(f"{CARPETA}/f_{j}_{col}.png", prev)
    print("Barrido completo")

# ---------------- Calibración (correr una vez) ----------------
def calibrar(pasos=200):
    a = capturar(); mover(pasos, 0); b = capturar()
    (dx, _), _ = cv2.phaseCorrelate(a.astype(np.float32), b.astype(np.float32))
    mover(-pasos, pasos); c = capturar()
    (_, dy), _ = cv2.phaseCorrelate(a.astype(np.float32), c.astype(np.float32))
    mover(0, -pasos)
    print(f"PX_POR_PASO_X={abs(dx)/pasos:.3f} SIGNO_X={int(np.sign(dx))}")
    print(f"PX_POR_PASO_Y={abs(dy)/pasos:.3f} SIGNO_Y={int(np.sign(dy))}")

hecho = False
def loop():
    global hecho
    if not hecho:
        # calibrar()   # descomentar la primera vez
        barrido()
        hecho = True
    time.sleep(1)

App.run(user_loop=loop)
