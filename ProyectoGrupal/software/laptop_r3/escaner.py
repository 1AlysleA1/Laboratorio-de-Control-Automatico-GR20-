"""
Escáner de muestras con mesa X-Y y cámara fija - lógica común.

Visión (correlación de fase) + lazo cerrado PD por eje, tal como en el
artículo (Evaluación 2):  u[k] = Kp e[k] + Kd (e[k] - e[k-1]),  saturado a UMAX
y cuantizado a pasos.
La misma lógica sirve para el Arduino UNO R3 (por USB) y para el UNO Q (Bridge):
solo cambia el objeto "mesa", que debe tener:
    mesa.home()               -> homing de los dos ejes (bloquea hasta terminar)
    mesa.mover(nx, ny)        -> mover relativo en micropasos (bloquea)
    mesa.absoluto(x, y)       -> mover a posición absoluta en micropasos (bloquea)

Modo SIN_CONTROL (para el video comparativo): se manda el avance en lazo
abierto, una sola vez, y la cámara solo mide el error resultante.
Cada foto guarda su metadata (posición, error, nitidez, hora) en metadata.json.
"""
import csv, json, os, time
from datetime import datetime
import cv2
import numpy as np


class Config:
    # ---- control: PD de la Evaluación 2, polo triple en z = 1/3 ----
    #   u[k] = (KP + KD) e[k] - KD e[k-1] = 0.3333 e[k] - 0.0370 e[k-1]
    #   (KD = 0 -> control P de la Evaluación 1 con KP = 0.25)
    KP           = 8 / 27        # 0.296
    KD           = 1 / 27        # 0.037
    MM_POR_PASO  = 8.0 / 3200    # husillo T8 / (200 pasos x 16 micropasos) = 2.5 um (NEMA 17 + A4988)
    UMAX_MM      = 0.2           # saturación: 2 mm/s validados (800 micropasos/s) x T (0.1 s)
    SIN_CONTROL  = False         # True = lazo abierto (para comparar en el video)
    TOL_PX       = 1.0           # se considera "llegó" si el error es menor a 1 píxel
    MAX_ITER     = 150           # iteraciones máximas del lazo por campo
    RESP_MIN     = 0.04          # confianza mínima de la correlación de fase
    # ---- barrido ----
    NX, NY       = 10, 10        # 100 fotos (cuadrícula validada por el equipo)
    PASO_MM      = None          # None = se calcula del campo de la cámara y el traslape
    TRASLAPE     = 0.30          # 30 % de traslape entre fotos vecinas
    INICIO_MM    = (1.0, 1.0)    # inicio del barrido medido desde el cero (H o Z); recorrido útil 17 x 10 mm
    AREA_MM      = (17.0, 10.0)  # recorrido útil validado (igual a AREA_X_MM/AREA_Y_MM del firmware)
    # ---- supervisión (diferencia de imágenes) ----
    UMBRAL_IGUAL = 5.0           # % de píxeles cambiados; menos -> foto repetida
    UMBRAL_PIXEL = 25
    NITIDEZ_MIN  = 60.0          # varianza del Laplaciano; menos -> foto borrosa (ajustar con la muestra)
    REINTENTOS   = 2
    # ---- cámara ----
    CAM_ID       = 0
    ANCHO, ALTO  = 640, 480
    DESCARTAR    = 3             # cuadros viejos del búfer que se tiran antes de medir
    ASENTAR_S    = 0.05          # espera tras mover
    EXPOSICION   = None          # ej. -6 para fijarla (depende de la cámara); None = automática
    CARPETA      = "escaneo"


# ===================================================================== cámara
class Camara:
    def __init__(self, cfg):
        self.cfg = cfg
        self.cap = cv2.VideoCapture(cfg.CAM_ID)
        if not self.cap.isOpened():
            raise RuntimeError("No se pudo abrir la cámara (revisar CAM_ID o la conexión)")
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, cfg.ANCHO)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, cfg.ALTO)
        self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        if cfg.EXPOSICION is not None:   # exposición fija: evita falsas "fotos distintas"
            self.cap.set(cv2.CAP_PROP_AUTO_EXPOSURE, 1)
            self.cap.set(cv2.CAP_PROP_EXPOSURE, cfg.EXPOSICION)
        self.cap.set(cv2.CAP_PROP_AUTO_WB, 0)

    def foto(self):
        """Devuelve (color, gris) con un cuadro fresco."""
        time.sleep(self.cfg.ASENTAR_S)
        for _ in range(self.cfg.DESCARTAR):
            self.cap.grab()
        ok, f = self.cap.read()
        if not ok:
            raise RuntimeError("Falla de captura")
        return f, cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)

    def cerrar(self):
        self.cap.release()


# ===================================================================== visión
def desplazamiento_px(ref, img, esperado=(0.0, 0.0)):
    """Corrimiento (dx, dy) en píxeles de img respecto a ref + confianza.
    La correlación de fase es periódica: se elige la solución más cercana a 'esperado'."""
    h, w = ref.shape
    win = cv2.createHanningWindow((w, h), cv2.CV_32F)
    (dx, dy), resp = cv2.phaseCorrelate(ref.astype(np.float32), img.astype(np.float32), win)
    dx = min((dx, dx - w, dx + w), key=lambda v: abs(v - esperado[0]))
    dy = min((dy, dy - h, dy + h), key=lambda v: abs(v - esperado[1]))
    return np.array([dx, dy]), resp


def nitidez(gris):
    """Varianza del Laplaciano: alta = foto enfocada, baja = borrosa o sin textura."""
    return float(cv2.Laplacian(gris, cv2.CV_64F).var())


def diferencia_pct(a, b, umbral_pixel=25):
    a = cv2.GaussianBlur(a, (5, 5), 0)
    b = cv2.GaussianBlur(b, (5, 5), 0)
    return 100.0 * np.count_nonzero(cv2.absdiff(a, b) > umbral_pixel) / a.size


# ===================================================================== calibración
def calibrar(mesa, cam, cfg, mm=1.0):
    """Mueve 1 mm en X y 1 mm en Y y mide cuánto se corre la imagen.
    Devuelve C (2x2): columna 0 = píxeles por mm de X, columna 1 = píxeles por mm de Y.
    Así se obtienen escala, signo y giro de la cámara de una sola vez."""
    pasos = int(round(mm / cfg.MM_POR_PASO))
    C = np.zeros((2, 2))
    for eje in (0, 1):
        _, ref = cam.foto()
        mesa.mover(pasos if eje == 0 else 0, pasos if eje == 1 else 0)
        _, img = cam.foto()
        d, resp = desplazamiento_px(ref, img)
        mesa.mover(-pasos if eje == 0 else 0, -pasos if eje == 1 else 0)
        if resp < cfg.RESP_MIN:
            raise RuntimeError("Calibración: la muestra no tiene textura suficiente (resp=%.3f)" % resp)
        C[:, eje] = d / mm
    um_px = 1000.0 / np.mean(np.linalg.norm(C, axis=0))
    campo = (cfg.ANCHO * um_px / 1000.0, cfg.ALTO * um_px / 1000.0)
    print(f"Calibración: C = {np.round(C, 2).tolist()} px/mm  ->  {um_px:.1f} um/px, "
          f"campo de la cámara {campo[0]:.1f} x {campo[1]:.1f} mm")
    return C, campo


# ===================================================================== lazo cerrado
def posicionar(mesa, cam, cfg, ref_gris, r_mm, C, Cinv, log=None, campo_id=0):
    """Lleva la mesa a un desplazamiento r_mm (vector X,Y en mm) respecto a la foto ref.
    y[k] = posición medida por la cámara;  u[k] = Kp e[k] + Kd (e[k] - e[k-1]),
    saturado y cuantizado (PD de la Evaluación 2)."""
    r_mm = np.asarray(r_mm, float)
    if cfg.SIN_CONTROL:                       # lazo abierto: un solo movimiento, sin corrección
        n = np.round(r_mm / cfg.MM_POR_PASO).astype(int)
        mesa.mover(int(n[0]), int(n[1]))
        color, img = cam.foto()
        d_px, resp = desplazamiento_px(ref_gris, img, C @ r_mm)
        y_mm = Cinv @ d_px if resp >= cfg.RESP_MIN else r_mm.copy()
        if log is not None:
            e = r_mm - y_mm
            log.writerow([campo_id, 0, *np.round(r_mm, 4), *np.round(y_mm, 4), *np.round(e, 4), round(resp, 3)])
        return color, img, y_mm, 1
    y_mm = np.zeros(2)
    abierto = np.zeros(2)          # lo comandado (para el caso sin textura)
    e_ant = None
    for k in range(cfg.MAX_ITER):
        color, img = cam.foto()
        esperado = C @ y_mm
        d_px, resp = desplazamiento_px(ref_gris, img, esperado)
        if resp >= cfg.RESP_MIN:
            y_mm = Cinv @ d_px                 # medición de la cámara
        else:
            y_mm = abierto.copy()              # sin textura: se confía en los pasos
        e = r_mm - y_mm
        e_px = np.linalg.norm(C @ e)
        if log is not None:
            log.writerow([campo_id, k, *np.round(r_mm, 4), *np.round(y_mm, 4), *np.round(e, 4), round(resp, 3)])
        if e_px < cfg.TOL_PX:
            return color, img, y_mm, k
        de = np.zeros(2) if e_ant is None else e - e_ant
        e_ant = e
        u = np.clip(cfg.KP * e + cfg.KD * de, -cfg.UMAX_MM, cfg.UMAX_MM)   # PD + saturación
        n = np.round(u / cfg.MM_POR_PASO).astype(int)             # cuantización a micropasos
        if not n.any():                                           # error menor a 1 paso
            n = np.sign(e).astype(int) * (np.abs(e) > cfg.MM_POR_PASO / 2)
            if not n.any():
                return color, img, y_mm, k
        mesa.mover(int(n[0]), int(n[1]))
        abierto += n * cfg.MM_POR_PASO
    print("  [!] No llegó a la tolerancia en MAX_ITER iteraciones")
    return color, img, y_mm, cfg.MAX_ITER


# ===================================================================== mosaico
def armar_mosaico(fotos, posiciones_mm, C):
    """Pega las fotos según la posición medida de cada una (promedia los traslapes)."""
    h, w = fotos[0].shape[:2]
    offs = [-(C @ p) for p in posiciones_mm]       # la escena se corre al revés que la mesa
    offs = np.array(offs) - np.min(offs, axis=0)
    W = int(np.ceil(offs[:, 0].max())) + w
    H = int(np.ceil(offs[:, 1].max())) + h
    acc = np.zeros((H, W, 3), np.float32); peso = np.zeros((H, W, 1), np.float32)
    for f, (ox, oy) in zip(fotos, offs):
        x0, y0 = int(round(ox)), int(round(oy))
        acc[y0:y0 + h, x0:x0 + w] += f.astype(np.float32)
        peso[y0:y0 + h, x0:x0 + w] += 1
    return (acc / np.maximum(peso, 1)).astype(np.uint8)


# ===================================================================== barrido completo
def escanear(mesa, cam, cfg=Config, calibracion=None):
    os.makedirs(cfg.CARPETA, exist_ok=True)
    t0 = time.time()
    print("Homing...")
    mesa.home()
    x0, y0 = (int(round(v / cfg.MM_POR_PASO)) for v in cfg.INICIO_MM)
    mesa.absoluto(x0, y0)

    if calibracion and os.path.exists(calibracion):
        C = np.array(json.load(open(calibracion))["C"])
        campo = json.load(open(calibracion))["campo_mm"]
    else:
        C, campo = calibrar(mesa, cam, cfg)
        if calibracion:
            json.dump({"C": C.tolist(), "campo_mm": list(campo)}, open(calibracion, "w"), indent=1)
    Cinv = np.linalg.inv(C)
    paso = cfg.PASO_MM or round(min(campo) * (1 - cfg.TRASLAPE), 2)
    lim = min((cfg.AREA_MM[0] - cfg.INICIO_MM[0]) / max(cfg.NX - 1, 1), (cfg.AREA_MM[1] - cfg.INICIO_MM[1]) / max(cfg.NY - 1, 1))
    if paso > lim:
        print(f"Aviso: con paso {paso} mm la cuadrícula no cabe en {cfg.AREA_MM} mm; se usa {lim:.2f} mm (más traslape)")
        paso = round(lim, 2)
    print(f"Paso entre fotos: {paso} mm  ({cfg.NX} x {cfg.NY} = {cfg.NX * cfg.NY} fotos)")

    f_log = open(os.path.join(cfg.CARPETA, "registro.csv"), "w", newline="")
    log = csv.writer(f_log)
    log.writerow(["campo", "k", "r_x", "r_y", "y_x", "y_y", "e_x", "e_y", "resp"])

    modo = "SIN CONTROL (lazo abierto)" if cfg.SIN_CONTROL else f"PD (Kp={cfg.KP:.3f}, Kd={cfg.KD:.3f})"
    print("Modo:", modo)
    color, gris = cam.foto()
    fotos, pos = [color], [np.zeros(2)]
    cv2.imwrite(os.path.join(cfg.CARPETA, "foto_01.png"), color)
    meta = [{"foto": 1, "fila": 0, "col": 0, "r_mm": [0, 0], "y_mm": [0, 0], "error_um": [0, 0],
             "iteraciones": 0, "nitidez": round(nitidez(gris), 1), "diferencia_pct": None,
             "hora": datetime.now().isoformat(timespec="seconds")}]
    print("Foto 1 / %d" % (cfg.NX * cfg.NY))
    col = 0

    for j in range(cfg.NY):
        for i in range(1, cfg.NX) if j == 0 else range(cfg.NX):
            # serpentina: filas pares van a +X, impares a -X; al cambiar de fila se sube en Y
            if i == 0:
                r = np.array([0.0, paso])
            else:
                r = np.array([paso if j % 2 == 0 else -paso, 0.0])
                col += 1 if j % 2 == 0 else -1
            nro = len(fotos) + 1
            for intento in range(cfg.REINTENTOS + 1):
                color, img, y_mm, iters = posicionar(mesa, cam, cfg, gris, r, C, Cinv, log, nro)
                dif = diferencia_pct(gris, img, cfg.UMBRAL_PIXEL)
                if dif >= cfg.UMBRAL_IGUAL:
                    break
                print(f"  IGUAL ({dif:.1f} %) -> reintentar movimiento ({intento + 1})")
            nit = nitidez(img)
            aviso = "  [!] BORROSA" if nit < cfg.NITIDEZ_MIN else ""
            print(f"Foto {nro} / {cfg.NX * cfg.NY}: {iters} iteraciones, "
                  f"error final {np.round((r - y_mm) * 1000, 1)} um, diferencia {dif:.1f} %, nitidez {nit:.0f}{aviso}")
            meta.append({"foto": nro, "fila": j, "col": col, "r_mm": np.round(r, 4).tolist(),
                         "y_mm": np.round(y_mm, 4).tolist(), "error_um": np.round((r - y_mm) * 1000, 1).tolist(),
                         "iteraciones": int(iters), "nitidez": round(nit, 1), "diferencia_pct": round(dif, 1),
                         "hora": datetime.now().isoformat(timespec="seconds")})
            # Sin control el programa no sabe dónde quedó la mesa: pega la foto donde supone
            # que está (lo comandado). Con control usa la posición medida por la cámara.
            pos.append(pos[-1] + (r if cfg.SIN_CONTROL else y_mm))
            fotos.append(color); gris = img
            cv2.imwrite(os.path.join(cfg.CARPETA, "foto_%02d.png" % nro), color)

    f_log.close()
    json.dump({"modo": modo, "paso_mm": paso, "C_px_mm": C.tolist(), "fotos": meta},
              open(os.path.join(cfg.CARPETA, "metadata.json"), "w"), indent=1, ensure_ascii=False)
    mosaico = armar_mosaico(fotos, pos, C)
    cv2.imwrite(os.path.join(cfg.CARPETA, "mosaico.png"), mosaico)
    print(f"Listo en {time.time() - t0:.0f} s. Fotos, registro.csv, metadata.json y mosaico.png en ./{cfg.CARPETA}/")
    return mosaico
