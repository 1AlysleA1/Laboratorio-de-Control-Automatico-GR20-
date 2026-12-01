import cv2
import serial
import time
import os
import sys
from collections import deque
from datetime import datetime
import numpy as np
if os.name == 'nt':
    import msvcrt
    import winsound

# =====================================================================
#  SISTEMA DE VISIÓN Y BARRIDO AUTOMÁTICO (LAZO CERRADO) - V4
#  Novedades:
#   - Espera de asentamiento REAL tras cada movimiento (vacía el búfer de la
#     cámara y espera a que la escena deje de cambiar) -> ya no se guardan
#     fotogramas atrasados del cuadro vecino.
#   - Punto ANCLA ubicado en el centro (4,4) de la muestra: si hay desacuerdo
#     o al finalizar cada fila, consulta el centro (4,4) donde está la muestra.
#   - Modo diagnóstico: guarda en 'debug_alertas' las imágenes del desacuerdo.
#   - PARO DE EMERGENCIA: 'x' o 'ESC'
# =====================================================================

PUERTO_ARDUINO = 'COM7'
BAUDIOS = 115200
INDICE_CAMARA = 0
UMBRAL_MIN_ABSOLUTO = 120.0
FACTOR_NITIDEZ_OBJETIVO = 0.55
MAX_CICLOS_ENFOQUE = 3

# ---- Sincronización con la cámara (AJUSTABLES) ----
TIEMPO_ASENTAMIENTO_S = 0.6     # Mínimo de lectura continua tras mover (sube si tu cámara tiene mucha latencia)
UMBRAL_ESCENA_ESTABLE = 3.0     # Diferencia media (0-255) entre fotogramas para considerar la escena quieta
MAX_REINTENTOS_CUADRO = 3       # Reintentos de un cuadro antes de pedir intervención
GUARDAR_DEBUG = True            # Guarda imágenes de cada desacuerdo en 'debug_alertas'

# ---- Detección de presencia / movimiento (AJUSTABLES) ----
MIN_INLIERS_ORB = 15
UMBRAL_NCC_PRESENTE = 0.50
UMBRAL_RESP_FASE = 0.15
TOLERANCIA_DESPLAZAMIENTO_PX = 12.0
TOLERANCIA_GIRO_GRADOS = 2.5
TIEMPO_ESTABLE_RECOLOCACION_S = 3.5  # Segundos continuos alineada y sin manos antes de reanudar
TILES_ENTRE_SOSPECHAS = 3

# Coordenadas del punto ANCLA en el centro de la muestra (en lugar de la esquina 0,0)
ANCLA_X = 4
ANCLA_Y = 4

filas = 10
columnas = 10
carpeta_base = "fotos_microscopio"
carpeta_debug = "debug_alertas"
os.makedirs(carpeta_base, exist_ok=True)
if GUARDAR_DEBUG:
    os.makedirs(carpeta_debug, exist_ok=True)

# 1. Conexión Serial con Arduino
try:
    arduino = serial.Serial(PUERTO_ARDUINO, BAUDIOS, timeout=0.1)
    time.sleep(2)
    arduino.reset_input_buffer()
    print(f"[OK] Conectado a Arduino en {PUERTO_ARDUINO} a {BAUDIOS} baudios.")
except Exception as e:
    print(f"[ERROR] No se pudo abrir {PUERTO_ARDUINO}: {e}")
    sys.exit(1)

# 2. Inicialización de la Cámara
camara = cv2.VideoCapture(INDICE_CAMARA, cv2.CAP_DSHOW)
if not camara.isOpened():
    print(f"[ERROR] No se pudo abrir la cámara en índice {INDICE_CAMARA}.")
    arduino.close()
    sys.exit(1)
camara.set(cv2.CAP_PROP_AUTOFOCUS, 1)
camara.set(cv2.CAP_PROP_BUFFERSIZE, 1)  # Reduce latencia si el driver lo respeta

ORB = cv2.ORB_create(nfeatures=1500)
BF = cv2.BFMatcher(cv2.NORM_HAMMING)
CLAHE = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
VENTANA_HANNING = cv2.createHanningWindow((160, 120), cv2.CV_32F)


# =====================================================================
#  UTILIDADES BÁSICAS
# =====================================================================
def alerta_sonora():
    try:
        if os.name == 'nt':
            winsound.Beep(1300, 250)
            winsound.Beep(900, 250)
        else:
            print('\a', end='', flush=True)
    except Exception:
        pass


def calcular_nitidez_precisa(frame):
    h, w = frame.shape[:2]
    roi = frame[int(h * 0.15):int(h * 0.85), int(w * 0.15):int(w * 0.85)]
    gris = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
    gris_suave = cv2.GaussianBlur(gris, (3, 3), 0)
    laplaciano = cv2.Laplacian(gris_suave, cv2.CV_64F).var()
    sobelx = cv2.Sobel(gris_suave, cv2.CV_64F, 1, 0, ksize=3)
    sobely = cv2.Sobel(gris_suave, cv2.CV_64F, 0, 1, ksize=3)
    tenengrad = np.mean(sobelx ** 2 + sobely ** 2)
    return (laplaciano * 0.7) + (tenengrad * 0.05)


def leer_tecla_global(espera_ms=30):
    tecla = cv2.waitKey(espera_ms) & 0xFF
    if tecla != 255:
        return tecla
    if os.name == 'nt' and msvcrt.kbhit():
        ch = msvcrt.getch()
        if ch in [b'\x00', b'\xe0']:
            msvcrt.getch()
            return 255
        return ord(ch)
    return 255


def activar_paro_emergencia(motivo="Usuario presionó tecla de paro"):
    print(f"\n!!! PARO DE EMERGENCIA ACTIVADO ({motivo}) !!!")
    try:
        arduino.write(b'x')
        arduino.flush()
        time.sleep(0.1)
    except Exception:
        pass
    camara.release()
    cv2.destroyAllWindows()
    arduino.close()
    sys.exit(0)


def revisar_paro(espera_ms=10, motivo="Tecla 'x'/ESC"):
    tecla = leer_tecla_global(espera_ms)
    if tecla in [ord('x'), ord('X'), 27]:
        activar_paro_emergencia(motivo)
    return tecla


def mover_y_esperar(x, y):
    arduino.reset_input_buffer()
    arduino.write(f"{x},{y}\n".encode())
    t_inicio = time.time()
    while True:
        tecla = leer_tecla_global(10)
        if tecla in [ord('x'), ord('X'), 27]:
            activar_paro_emergencia("Tecla 'x'/ESC durante movimiento")
        if arduino.in_waiting > 0:
            respuesta = arduino.readline().decode(errors='ignore').strip()
            if respuesta == "LISTO":
                return True
            elif "PARO_EMERGENCIA" in respuesta:
                activar_paro_emergencia("Confirmado desde Arduino")
        if time.time() - t_inicio > 15.0:
            activar_paro_emergencia("Timeout: Arduino no respondió a tiempo")


def forzar_ciclo_autoenfoque():
    camara.set(cv2.CAP_PROP_AUTOFOCUS, 0)
    time.sleep(0.08)
    camara.set(cv2.CAP_PROP_AUTOFOCUS, 1)


def bloquear_enfoque():
    camara.set(cv2.CAP_PROP_AUTOFOCUS, 0)


def esperar_escena_estable(min_s=TIEMPO_ASENTAMIENTO_S, max_s=3.0, consecutivos=4):
    """
    Lee fotogramas de forma continua (vaciando el búfer atrasado de la cámara) durante
    al menos min_s segundos y hasta que la escena deje de cambiar. Garantiza que el
    siguiente fotograma que se use corresponde a la posición ACTUAL de la mesa.
    """
    t0 = time.time()
    previo = None
    calmados = 0
    while (time.time() - t0) < max_s:
        ret, f = camara.read()
        if not ret:
            continue
        g = cv2.resize(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY), (160, 120)).astype(np.float32)
        if previo is not None:
            d = float(np.mean(np.abs(g - previo)))
            calmados = calmados + 1 if d < UMBRAL_ESCENA_ESTABLE else 0
        previo = g
        revisar_paro(1)
        if (time.time() - t0) >= min_s and calmados >= consecutivos:
            return True
    return False


def guardar_debug(nombre, ref, act):
    if not GUARDAR_DEBUG:
        return
    try:
        marca = datetime.now().strftime("%H-%M-%S")
        cv2.imwrite(os.path.join(carpeta_debug, f"{marca}_{nombre}_ref.jpg"), ref)
        cv2.imwrite(os.path.join(carpeta_debug, f"{marca}_{nombre}_vivo.jpg"), act)
    except Exception:
        pass


def generar_dashboard(anterior, actual, x, y, enfoque, mensaje_estado=""):
    w, h = 400, 300
    ant_r = cv2.resize(anterior, (w, h))
    act_r = cv2.resize(actual, (w, h))
    gray_ant = cv2.cvtColor(ant_r, cv2.COLOR_BGR2GRAY)
    gray_act = cv2.cvtColor(act_r, cv2.COLOR_BGR2GRAY)
    (dx, dy), resp = cv2.phaseCorrelate(np.float32(gray_ant), np.float32(gray_act))

    panel1 = ant_r.copy()
    cv2.putText(panel1, "1. Foto Anterior", (10, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 2)

    panel2 = act_r.copy()
    cv2.putText(panel2, f"2. Actual d=({dx:.1f}, {dy:.1f}) px", (10, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 255, 0), 2)
    cx, cy = w // 2, h // 2
    cv2.arrowedLine(panel2, (cx, cy), (int(cx - dx), int(cy - dy)), (0, 255, 0), 2, tipLength=0.3)

    diff = cv2.absdiff(gray_ant, gray_act)
    _, mask = cv2.threshold(diff, 30, 255, cv2.THRESH_BINARY)
    porcentaje = (np.sum(mask > 0) / mask.size) * 100
    estado = "DISTINTA" if porcentaje > 5 else "IGUAL"
    panel3 = act_r.copy()
    panel3[mask > 0] = [0, 0, 255]
    cv2.putText(panel3, f"3. Dif {porcentaje:.1f}% -> {estado}", (10, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 255, 0), 2)

    panel4 = np.zeros((h, w, 3), dtype=np.uint8)
    panel4[:] = [180, 40, 0]
    cv2.drawMarker(panel4, (cx, cy), (255, 255, 255), cv2.MARKER_CROSS, 20, 1)
    cv2.circle(panel4, (int(cx - dx), int(cy - dy)), 6, (0, 255, 255), 2)
    cv2.putText(panel4, f"4. Correlacion resp={resp:.2f}", (10, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 2)

    dashboard = cv2.hconcat([panel1, panel2, panel3, panel4])
    cv2.putText(dashboard, f"Cuadro: ({x},{y}) | Nitidez: {enfoque:.0f} | {mensaje_estado}",
                (10, 55), cv2.FONT_HERSHEY_SIMPLEX, 0.58, (0, 255, 255), 2)
    cv2.putText(dashboard, "MODO 100% AUTOMATICO | PARO DE EMERGENCIA: Presione 'X' o 'ESC'",
                (10, h - 12), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 0, 255), 2)
    return dashboard


# =====================================================================
#  DETECCIÓN DE PRESENCIA Y MOVIMIENTO (ROBUSTA AL DESENFOQUE)
# =====================================================================
def preparar_gris(img):
    g = cv2.cvtColor(cv2.resize(img, (640, 480)), cv2.COLOR_BGR2GRAY)
    g = cv2.GaussianBlur(g, (3, 3), 0)
    return CLAHE.apply(g)


def comparar_imagenes(ref, act):
    g1, g2 = preparar_gris(ref), preparar_gris(act)
    r = {"inliers": 0, "dx": 0.0, "dy": 0.0, "giro": 0.0, "ncc": 0.0, "resp": 0.0,
         "presente": False, "alineada": False}

    b1 = cv2.GaussianBlur(cv2.resize(g1, (160, 120)), (0, 0), 2.0)
    b2 = cv2.GaussianBlur(cv2.resize(g2, (160, 120)), (0, 0), 2.0)
    r["ncc"] = float(np.nan_to_num(cv2.matchTemplate(b1, b2, cv2.TM_CCOEFF_NORMED)[0][0]))
    (sx, sy), resp = cv2.phaseCorrelate(np.float32(b1), np.float32(b2), VENTANA_HANNING)
    r["resp"] = float(resp)
    r["dx"], r["dy"] = float(sx) * 4.0, float(sy) * 4.0

    usado_orb = False
    k1, d1 = ORB.detectAndCompute(g1, None)
    k2, d2 = ORB.detectAndCompute(g2, None)
    if d1 is not None and d2 is not None and len(k1) >= 10 and len(k2) >= 10:
        try:
            pares = BF.knnMatch(d1, d2, k=2)
            buenos = [p[0] for p in pares if len(p) == 2 and p[0].distance < 0.75 * p[1].distance]
            if len(buenos) >= 6:
                p1 = np.float32([k1[m.queryIdx].pt for m in buenos])
                p2 = np.float32([k2[m.trainIdx].pt for m in buenos])
                M, inl = cv2.estimateAffinePartial2D(p1, p2, method=cv2.RANSAC, ransacReprojThreshold=3.0)
                if M is not None and inl is not None:
                    r["inliers"] = int(inl.sum())
                    giro = float(np.degrees(np.arctan2(M[1, 0], M[0, 0])))
                    c2 = M @ np.array([320.0, 240.0, 1.0])
                    dx_o, dy_o = float(c2[0] - 320.0), float(c2[1] - 240.0)
                    if r["inliers"] >= MIN_INLIERS_ORB and abs(giro) <= 10.0 and np.hypot(dx_o, dy_o) <= 200:
                        r["dx"], r["dy"], r["giro"] = dx_o, dy_o, giro
                        usado_orb = True
        except cv2.error:
            pass

    r["presente"] = usado_orb or r["ncc"] >= UMBRAL_NCC_PRESENTE or r["resp"] >= UMBRAL_RESP_FASE
    desfase = float(np.hypot(r["dx"], r["dy"]))
    r["alineada"] = r["presente"] and desfase <= TOLERANCIA_DESPLAZAMIENTO_PX \
        and abs(r["giro"]) <= TOLERANCIA_GIRO_GRADOS
    return r


def describir(r):
    if r is None:
        return "SIN DATOS"
    datos = f"[coinc={r['inliers']} ncc={r['ncc']:.2f} fase={r['resp']:.2f}]"
    if not r["presente"]:
        return f"MUESTRA RETIRADA O MUY DESPLAZADA {datos}"
    if not r["alineada"]:
        return f"MUESTRA MOVIDA dx={r['dx']:.1f} dy={r['dy']:.1f} giro={r['giro']:.1f} {datos}"
    return f"OK {datos}"


def evaluar_frames(ref, n=5, pausa=0.05):
    resultados = []
    ultimo = None
    for _ in range(n):
        ret, f = camara.read()
        if ret:
            ultimo = f
            resultados.append(comparar_imagenes(ref, f))
        time.sleep(pausa)
        revisar_paro(1)
    if not resultados:
        return False, None, None
    alineadas = sum(1 for r in resultados if r["alineada"])
    ok = alineadas >= (len(resultados) + 1) // 2
    mejor = max(resultados, key=lambda r: r["inliers"] + r["ncc"] * 10 + r["resp"] * 10)
    return ok, mejor, ultimo


# ----------------- Firma / mapa global (pre-escaneo) -----------------
def extraer_firma_muestra(frame):
    h, w = frame.shape[:2]
    roi = frame[int(h * 0.15):int(h * 0.85), int(w * 0.15):int(w * 0.85)]
    hsv = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)
    hist = cv2.calcHist([hsv], [0, 1], None, [16, 16], [0, 180, 0, 256])
    cv2.normalize(hist, hist, 0, 1, cv2.NORM_MINMAX)
    gris = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
    densidad_bordes = np.mean(cv2.Canny(gris, 40, 120) > 0)
    return hist, densidad_bordes


def pre_escanear_mapa_muestra(frame_inicial):
    print("\n--- PRE-ESCANEO ENFOCADO DE RECONOCIMIENTO DE LA MATRIZ ---")
    puntos_clave = [(0, 0), (4, 0), (9, 0), (9, 4), (ANCLA_X, ANCLA_Y), (0, 4), (0, 9), (4, 9), (9, 9)]
    histogramas_mapa, bordes_mapa, nitideces_mapa = [], [], []
    foto_ancla_central = None

    hist_0, bordes_0 = extraer_firma_muestra(frame_inicial)
    histogramas_mapa.append(hist_0)
    bordes_mapa.append(bordes_0)

    for idx, (px, py) in enumerate(puntos_clave):
        mover_y_esperar(px, py)
        esperar_escena_estable()
        forzar_ciclo_autoenfoque()
        mejor_scan, mejor_nit_scan = None, -1.0
        t_scan = time.time()
        while (time.time() - t_scan) < 1.3:
            ret, f_tmp = camara.read()
            if not ret:
                continue
            n_tmp = calcular_nitidez_precisa(f_tmp)
            if n_tmp > mejor_nit_scan:
                mejor_nit_scan = n_tmp
                mejor_scan = f_tmp.copy()
            vista = f_tmp.copy()
            cv2.rectangle(vista, (10, 10), (vista.shape[1] - 10, 85), (180, 90, 0), -1)
            cv2.putText(vista, f"PRE-ESCANEO ({idx + 1}/{len(puntos_clave)}) -> Punto ({px},{py}) | Nit:{n_tmp:.0f}",
                        (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.62, (255, 255, 255), 2)
            cv2.putText(vista, "Registrando referencia nitida de la muestra... | Paro: [X]",
                        (20, 70), cv2.FONT_HERSHEY_SIMPLEX, 0.50, (0, 255, 255), 2)
            cv2.imshow('Analisis de Desplazamiento', vista)
            revisar_paro(20, "Cancelado durante pre-escaneo")

        if mejor_scan is not None:
            h_pt, b_pt = extraer_firma_muestra(mejor_scan)
            histogramas_mapa.append(h_pt)
            bordes_mapa.append(b_pt)
            nitideces_mapa.append(mejor_nit_scan)
            if (px, py) == (ANCLA_X, ANCLA_Y):
                foto_ancla_central = mejor_scan.copy()

    mover_y_esperar(0, 0)
    esperar_escena_estable()
    mapa = {
        "histogramas": histogramas_mapa,
        "min_bordes": min(bordes_mapa) if bordes_mapa else 0.01,
        "nitidez_mediana": float(np.median(nitideces_mapa)) if nitideces_mapa else UMBRAL_MIN_ABSOLUTO,
        "foto_ancla": foto_ancla_central if foto_ancla_central is not None else frame_inicial.copy(),
    }
    print(f"[OK] Mapa registrado ({len(histogramas_mapa)} zonas, nitidez mediana: {mapa['nitidez_mediana']:.1f}).")
    return mapa


def sospecha_ausencia(frame, mapa):
    hist, bordes = extraer_firma_muestra(frame)
    mejor = max(cv2.compareHist(h, hist, cv2.HISTCMP_CORREL) for h in mapa["histogramas"])
    poca_textura = bordes < max(0.006, mapa["min_bordes"] * 0.5)
    return (poca_textura and mejor < 0.60) or mejor < 0.30


def verificar_estabilidad(foto_guardada, mapa, nombre_dbg="tile"):
    """
    Con el foco bloqueado y la escena asentada, compara la foto guardada con fotogramas frescos.
    Doble ronda. Si falla, el llamador consulta el ancla central antes de alarmar.
    """
    r, ultimo = None, None
    for intento in range(2):
        esperar_escena_estable(min_s=0.4 if intento == 0 else 0.8)
        ok, r, ultimo = evaluar_frames(foto_guardada, n=5, pausa=0.05)
        if ok:
            return True, r
    if r is not None and not r["presente"] and ultimo is not None:
        if not sospecha_ausencia(ultimo, mapa) and r["ncc"] > 0.20:
            print(f"[AVISO] Baja coincidencia pero la muestra luce presente (posible desenfoque). {describir(r)}")
            return True, r
    if ultimo is not None:
        guardar_debug(nombre_dbg, foto_guardada, ultimo)
    return False, r


# ----------------- Recuperación guiada -----------------
def gestionar_recuperacion(ref, px, py, motivo, info=None):
    print(f"\n[ALERTA] {motivo} -> {describir(info)}")
    print("         Recoloque la muestra y retire las manos (esperará 3.5s estable).")
    print("         [ENTER] = continuar ya | [R] = aceptar nueva posición y REINICIAR desde (0,0).")
    alerta_sonora()
    mover_y_esperar(px, py)
    esperar_escena_estable()
    forzar_ciclo_autoenfoque()

    t_estable_inicio = None
    prev_gris = None
    t_beep = time.time()
    while True:
        ret, frame = camara.read()
        if not ret:
            continue

        # Verificar que no haya movimiento (ej. dedos acomodando el portaobjetos)
        g_act = cv2.resize(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY), (160, 120)).astype(np.float32)
        sin_movimiento = True
        if prev_gris is not None:
            sin_movimiento = float(np.mean(np.abs(g_act - prev_gris))) < 2.2
        prev_gris = g_act

        r = comparar_imagenes(ref, frame)
        lista_para_continuar = r["alineada"] and sin_movimiento

        if lista_para_continuar:
            if t_estable_inicio is None:
                t_estable_inicio = time.time()
            tiempo_ok = time.time() - t_estable_inicio
        else:
            t_estable_inicio = None
            tiempo_ok = 0.0

        fantasma = cv2.resize(ref, (frame.shape[1], frame.shape[0]))
        vista = cv2.addWeighted(fantasma, 0.35, frame, 0.65, 0)
        color = (0, 160, 0) if lista_para_continuar else (0, 0, 180)
        cv2.rectangle(vista, (10, 10), (vista.shape[1] - 10, 115), color, -1)
        cv2.putText(vista, f"ALERTA: {motivo}", (20, 38), cv2.FONT_HERSHEY_SIMPLEX, 0.68, (255, 255, 255), 2)
        cv2.putText(vista, describir(r), (20, 68), cv2.FONT_HERSHEY_SIMPLEX, 0.54, (0, 255, 255), 2)

        if lista_para_continuar:
            estado_txt = f"RETIRE LAS MANOS -> Reanudando en {max(0.0, TIEMPO_ESTABLE_RECOLOCACION_S - tiempo_ok):.1f}s | [ENTER] ya | [R] reiniciar"
        else:
            estado_txt = "Acomode con la imagen fantasma | [ENTER] forzar continuar | [R] reiniciar | [X] paro"
        cv2.putText(vista, estado_txt, (20, 98), cv2.FONT_HERSHEY_SIMPLEX, 0.46, (255, 255, 255), 1)
        cv2.imshow('Analisis de Desplazamiento', vista)

        tecla = leer_tecla_global(40)
        if tecla in [ord('x'), ord('X'), 27]:
            activar_paro_emergencia("Cancelado esperando recolocación")
        if tecla in [ord('r'), ord('R')]:
            return "REINICIAR"
        if tecla in [13, 32] and r["presente"]:  # ENTER o ESPACIO para confirmar manualmente
            print("[OK] Continuación confirmada manualmente por el usuario.")
            return "CONTINUAR"

        if not r["alineada"] and (time.time() - t_beep) > 3.5:
            alerta_sonora()
            t_beep = time.time()

        if tiempo_ok >= TIEMPO_ESTABLE_RECOLOCACION_S:
            print("[OK] Muestra estabilizada en su posición original. Continuando.")
            return "CONTINUAR"


def supervisar_ancla(ancla_ref, motivo):
    """Regresa al centro (ANCLA_X, ANCLA_Y) y compara con la foto original. Retorna 'OK', 'CONTINUAR' o 'REINICIAR'."""
    print(f"[SUPERVISION] {motivo}: verificando ancla central ({ANCLA_X},{ANCLA_Y})...")
    mover_y_esperar(ANCLA_X, ANCLA_Y)
    esperar_escena_estable()
    forzar_ciclo_autoenfoque()
    t0 = time.time()
    while (time.time() - t0) < 1.4:
        ret, f = camara.read()
        if ret:
            v = f.copy()
            cv2.putText(v, f"VERIFICANDO ANCLA CENTRAL ({ANCLA_X},{ANCLA_Y}) - {motivo}", (15, 35),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.65, (0, 255, 255), 2)
            cv2.imshow('Analisis de Desplazamiento', v)
        revisar_paro(20, "Paro durante verificación de ancla")
    bloquear_enfoque()
    esperar_escena_estable(min_s=0.3)

    ok, r, ultimo = evaluar_frames(ancla_ref, n=6, pausa=0.05)
    if not ok:
        esperar_escena_estable(min_s=0.8)
        ok, r, ultimo = evaluar_frames(ancla_ref, n=6, pausa=0.05)
    if ok:
        print(f"[OK] Ancla central coincide. {describir(r)}")
        return "OK"
    if ultimo is not None:
        guardar_debug("ancla", ancla_ref, ultimo)
    return gestionar_recuperacion(ancla_ref, ANCLA_X, ANCLA_Y, f"{motivo}: ancla central no coincide", r)


# =====================================================================
#  ENFOQUE RÁPIDO
# =====================================================================
def captura_rapida(n=4):
    """Fotograma más nítido de n lecturas con el foco actual (la escena ya está asentada)."""
    mejor, mejor_n = None, -1.0
    for _ in range(n):
        ret, f = camara.read()
        if not ret:
            continue
        v = calcular_nitidez_precisa(f)
        if v > mejor_n:
            mejor_n, mejor = v, f.copy()
        revisar_paro(1)
    if mejor is None:
        _, mejor = camara.read()
        mejor_n = calcular_nitidez_precisa(mejor)
    return mejor, mejor_n


def buscar_pico_enfoque_en_ciclo(frame_anterior, x, y, ciclo_num, objetivo_nitidez):
    forzar_ciclo_autoenfoque()
    mejor_frame, mejor_nitidez = None, -1.0
    historial = []
    frame_prev_gris = None
    t_inicio = time.time()

    while (time.time() - t_inicio) < 1.5:
        ret, frame = camara.read()
        if not ret:
            continue
        if frame_anterior is None:
            frame_anterior = frame.copy()

        nit = calcular_nitidez_precisa(frame)
        gris = cv2.cvtColor(cv2.resize(frame, (320, 240)), cv2.COLOR_BGR2GRAY)
        quieto = True
        if frame_prev_gris is not None:
            diff = cv2.absdiff(frame_prev_gris, gris)
            quieto = ((np.sum(diff > 15) / diff.size) * 100) < 1.2
        frame_prev_gris = gris
        historial.append(nit)

        if quieto and nit > mejor_nitidez:
            mejor_nitidez, mejor_frame = nit, frame.copy()

        msg = f"AUTOENFOQUE (ciclo {ciclo_num}/{MAX_CICLOS_ENFOQUE}) | Actual:{nit:.0f} / Meta:{objetivo_nitidez:.0f}"
        cv2.imshow('Analisis de Desplazamiento', generar_dashboard(frame_anterior, frame, x, y, nit, msg))
        revisar_paro(15, "Tecla 'x'/ESC durante búsqueda de enfoque")

        t = time.time() - t_inicio
        if t > 0.6 and len(historial) >= 6 and quieto:
            ult = historial[-4:]
            meseta = (max(ult) - min(ult)) <= 0.04 * max(max(ult), 1.0)
            if meseta and np.mean(ult) >= 0.9 * mejor_nitidez:
                break

    if mejor_frame is None:
        _, mejor_frame = camara.read()
        mejor_nitidez = calcular_nitidez_precisa(mejor_frame)
    return mejor_frame, mejor_nitidez


def borrar_fotos(carpeta, solo_fila=None):
    for nombre in os.listdir(carpeta):
        if solo_fila is None or nombre.endswith(f",{solo_fila}).jpg"):
            try:
                os.remove(os.path.join(carpeta, nombre))
            except OSError:
                pass


# =====================================================================
#  BUCLE PRINCIPAL DE MÚLTIPLES MUESTRAS
# =====================================================================
numero_muestra = 1

while True:
    fecha_muestra = datetime.now().strftime(f"Muestra_{numero_muestra:02d}_%Y-%m-%d_%H-%M-%S")
    carpeta_fotos = os.path.join(carpeta_base, fecha_muestra)
    os.makedirs(carpeta_fotos, exist_ok=True)

    print(f"\n=======================================================")
    print(f" PREPARANDO MUESTRA #{numero_muestra}")
    print(f" Carpeta destino: {carpeta_fotos}")
    print(f"=======================================================")
    print("1. La cámara autoenfocará automáticamente la esquina inicial.")
    print("2. Use a/s (X) y d/f (Y) si desea ajustar el encuadre inicial.")
    print("3. Presione ENTER para fijar el CERO y arrancar el barrido 10x10.")
    print("4. Presione 'x' o 'ESC' en cualquier momento para PARO DE EMERGENCIA.\n")

    # ---------------- FASE 1: CALIBRACIÓN ----------------
    camara.set(cv2.CAP_PROP_AUTOFOCUS, 1)
    forzar_ciclo_autoenfoque()
    nitidez_referencia = UMBRAL_MIN_ABSOLUTO
    frame_calibracion = None

    while True:
        ret, frame = camara.read()
        if not ret:
            continue
        enfoque = calcular_nitidez_precisa(frame)
        vista_previa = frame.copy()
        cv2.putText(vista_previa, f"MUESTRA #{numero_muestra} | NITIDEZ: {enfoque:.0f} (Listo al dar ENTER)",
                    (15, 35), cv2.FONT_HERSHEY_SIMPLEX, 0.70, (0, 255, 0), 2)
        cv2.putText(vista_previa, "Mover: [A/S] X [D/F] Y | Re-enfocar: [R] | INICIAR AUTO: [ENTER] | Salir: [X]",
                    (15, 70), cv2.FONT_HERSHEY_SIMPLEX, 0.50, (255, 255, 255), 2)
        cv2.imshow('Analisis de Desplazamiento', vista_previa)
        tecla = leer_tecla_global(30)

        if tecla in [ord('x'), ord('X'), 27]:
            activar_paro_emergencia("Cancelado en preparación")
        elif tecla in [13, 32]:
            arduino.write(b'z')
            nitidez_referencia = max(enfoque, UMBRAL_MIN_ABSOLUTO)
            frame_calibracion = frame.copy()
            print(f"[CALIBRADO] Nitidez de referencia inicial: {nitidez_referencia:.1f}")
            time.sleep(0.2)
            break
        elif tecla in [ord('a'), ord('s'), ord('d'), ord('f')]:
            arduino.write(bytes([tecla]))
        elif tecla in [ord('r'), ord('R')]:
            forzar_ciclo_autoenfoque()

    # ---------------- FASE 1.5: PRE-ESCANEO ----------------
    mapa_global_muestra = pre_escanear_mapa_muestra(frame_calibracion)
    historial_nitidez = deque([mapa_global_muestra["nitidez_mediana"]], maxlen=8)
    nitidez_referencia = float(np.median(historial_nitidez))

    # ---------------- FASE 2: BARRIDO SUPERVISADO ----------------
    reiniciar_muestra_actual = True

    while reiniciar_muestra_actual:
        reiniciar_muestra_actual = False
        print(f"--- INICIANDO BARRIDO 10x10 PARA MUESTRA #{numero_muestra} ---")
        frame_anterior = None
        ancla_ref = mapa_global_muestra["foto_ancla"].copy()
        tiles_desde_chequeo = 0
        reintentos_tile = {}

        # --- CHEQUEO INICIAL EN EL CENTRO: ¿la muestra se movió tras el pre-escaneo? ---
        mover_y_esperar(ANCLA_X, ANCLA_Y)
        esperar_escena_estable()
        forzar_ciclo_autoenfoque()
        time.sleep(1.2)
        bloquear_enfoque()
        esperar_escena_estable(min_s=0.3)
        ok_ini, r_ini, ult_ini = evaluar_frames(ancla_ref, n=6, pausa=0.05)
        if not ok_ini:
            esperar_escena_estable(min_s=0.8)
            ok_ini, r_ini, ult_ini = evaluar_frames(ancla_ref, n=6, pausa=0.05)
        if not ok_ini:
            if ult_ini is not None:
                guardar_debug("calibracion", ancla_ref, ult_ini)
            accion = gestionar_recuperacion(ancla_ref, ANCLA_X, ANCLA_Y,
                                            "Muestra cambió desde la calibración", r_ini)
            if accion == "REINICIAR":
                mover_y_esperar(0, 0)
                esperar_escena_estable()
                ret_n, f_n = camara.read()
                if ret_n:
                    frame_calibracion = f_n.copy()
                mapa_global_muestra = pre_escanear_mapa_muestra(frame_calibracion)
                ancla_ref = mapa_global_muestra["foto_ancla"].copy()
        else:
            print(f"[OK] Posición central ({ANCLA_X},{ANCLA_Y}) verificada. {describir(r_ini)}")

        y = 0
        while y < filas and not reiniciar_muestra_actual:
            x = 0
            while x < columnas and not reiniciar_muestra_actual:
                mover_y_esperar(x, y)
                esperar_escena_estable()   # <- vacía el búfer y espera a que la escena se asiente

                meta_nitidez = max(UMBRAL_MIN_ABSOLUTO * 0.6, nitidez_referencia * FACTOR_NITIDEZ_OBJETIVO)

                # 1) Intento rápido con el foco del cuadro anterior
                mejor_global_frame, mejor_global_nitidez = captura_rapida()
                ciclo = 0

                # 2) Autoenfoque SOLO si hace falta
                while mejor_global_nitidez < meta_nitidez and ciclo < MAX_CICLOS_ENFOQUE:
                    ciclo += 1
                    cand_frame, cand_nit = buscar_pico_enfoque_en_ciclo(
                        frame_anterior, x, y, ciclo, meta_nitidez)
                    if cand_nit > mejor_global_nitidez:
                        mejor_global_nitidez = cand_nit
                        mejor_global_frame = cand_frame.copy()

                bloquear_enfoque()
                if mejor_global_nitidez < meta_nitidez:
                    print(f"[AVISO] Cuadro ({x},{y}): mejor nitidez {mejor_global_nitidez:.1f} < meta {meta_nitidez:.1f}; se acepta el mejor resultado.")

                # 3) Sospecha de ausencia sobre la foto ya enfocada -> confirmar con el ancla central
                if (ancla_ref is not None and tiles_desde_chequeo >= TILES_ENTRE_SOSPECHAS
                        and sospecha_ausencia(mejor_global_frame, mapa_global_muestra)):
                    estado = supervisar_ancla(ancla_ref, f"Sospecha en cuadro ({x},{y})")
                    tiles_desde_chequeo = 0
                    if estado == "REINICIAR":
                        borrar_fotos(carpeta_fotos)
                        mover_y_esperar(0, 0)
                        esperar_escena_estable()
                        ret_n, f_n = camara.read()
                        if ret_n:
                            frame_calibracion = f_n.copy()
                        mapa_global_muestra = pre_escanear_mapa_muestra(frame_calibracion)
                        reiniciar_muestra_actual = True
                        break
                    if estado == "CONTINUAR":   # la muestra estuvo alterada: repetir la fila completa
                        print(f"[REPETIR] Se repite la fila {y} desde x=0.")
                        borrar_fotos(carpeta_fotos, solo_fila=y)
                        x = 0
                    continue

                if frame_anterior is None:
                    frame_anterior = mejor_global_frame.copy()

                nombre_archivo = f"Foto({x},{y}).jpg"
                ruta_completa = os.path.join(carpeta_fotos, nombre_archivo)
                cv2.imwrite(ruta_completa, mejor_global_frame)

                # 4) Verificar con fotogramas frescos (foco bloqueado, doble ronda)
                estable, r_est = verificar_estabilidad(mejor_global_frame, mapa_global_muestra, f"({x},{y})")
                if not estable:
                    n_ret = reintentos_tile.get((x, y), 0) + 1
                    reintentos_tile[(x, y)] = n_ret
                    try:
                        os.remove(ruta_completa)
                    except OSError:
                        pass

                    if n_ret > MAX_REINTENTOS_CUADRO:
                        # Desacuerdo persistente: pedir intervención del usuario
                        accion = gestionar_recuperacion(mejor_global_frame, x, y,
                                                        f"Cuadro ({x},{y}) inestable tras {MAX_REINTENTOS_CUADRO} reintentos", r_est)
                        if accion == "REINICIAR":
                            borrar_fotos(carpeta_fotos)
                            mover_y_esperar(0, 0)
                            esperar_escena_estable()
                            ret_n, f_n = camara.read()
                            if ret_n:
                                frame_calibracion = f_n.copy()
                            mapa_global_muestra = pre_escanear_mapa_muestra(frame_calibracion)
                            reiniciar_muestra_actual = True
                            break
                        reintentos_tile[(x, y)] = 0
                        continue

                    # Primero se descarta que la muestra se haya movido: consultar el ancla central
                    if ancla_ref is not None and not (x == ANCLA_X and y == ANCLA_Y):
                        print(f"[REINTENTO {n_ret}] Desacuerdo en ({x},{y}): {describir(r_est)}. Consultando ancla central...")
                        estado = supervisar_ancla(ancla_ref, f"Desacuerdo en cuadro ({x},{y})")
                        tiles_desde_chequeo = 0
                        if estado == "REINICIAR":
                            borrar_fotos(carpeta_fotos)
                            mover_y_esperar(0, 0)
                            esperar_escena_estable()
                            ret_n, f_n = camara.read()
                            if ret_n:
                                frame_calibracion = f_n.copy()
                            mapa_global_muestra = pre_escanear_mapa_muestra(frame_calibracion)
                            reiniciar_muestra_actual = True
                            break
                        if estado == "CONTINUAR":
                            print(f"[REPETIR] Se repite la fila {y} desde x=0.")
                            borrar_fotos(carpeta_fotos, solo_fila=y)
                            x = 0
                        # estado == "OK": la muestra NO se movió; era un fotograma atrasado -> retomar el cuadro
                    else:
                        print(f"[REINTENTO {n_ret}] Desacuerdo en ({x},{y}); se retoma el cuadro.")
                    continue

                if x == ANCLA_X and y == ANCLA_Y:
                    ancla_ref = mejor_global_frame.copy()

                reintentos_tile.pop((x, y), None)
                historial_nitidez.append(mejor_global_nitidez)
                nitidez_referencia = float(np.median(historial_nitidez))
                print(f"[OK] {fecha_muestra}/{nombre_archivo} | Nitidez: {mejor_global_nitidez:.1f} (Ciclos AF: {ciclo})")

                dashboard = generar_dashboard(
                    frame_anterior, mejor_global_frame, x, y, mejor_global_nitidez,
                    f"MUESTRA #{numero_muestra} - GUARDADA ({mejor_global_nitidez:.0f})")
                cv2.imshow('Analisis de Desplazamiento', dashboard)
                cv2.waitKey(30)

                frame_anterior = mejor_global_frame.copy()
                tiles_desde_chequeo += 1
                x += 1

            if reiniciar_muestra_actual:
                break

            # --- ANCLA CENTRAL al final de cada fila ---
            estado = supervisar_ancla(ancla_ref, f"Fin de fila {y}")
            tiles_desde_chequeo = 0
            if estado == "REINICIAR":
                borrar_fotos(carpeta_fotos)
                mover_y_esperar(0, 0)
                esperar_escena_estable()
                ret_n, f_n = camara.read()
                if ret_n:
                    frame_calibracion = f_n.copy()
                mapa_global_muestra = pre_escanear_mapa_muestra(frame_calibracion)
                reiniciar_muestra_actual = True
                break
            elif estado == "CONTINUAR":
                print(f"[REPETIR] La muestra se alteró durante la fila {y}. Se repite esa fila.")
                borrar_fotos(carpeta_fotos, solo_fila=y)
                continue
            y += 1

    print(f"\n--- MUESTRA #{numero_muestra} COMPLETADA (100 fotos en '{carpeta_fotos}') ---")
    print("Regresando mesa al origen (0,0)...")
    mover_y_esperar(0, 0)
    arduino.write(b'o')

    # ---------------- FASE 3 ----------------
    print("\nCambie el portaobjetos si desea escanear otra muestra.")
    print("Presione [N] o [ENTER] para nueva muestra, o [X]/[ESC] para salir.")

    iniciar_otra = False
    while True:
        ret, frame = camara.read()
        if ret:
            pantalla_fin = frame.copy()
            cv2.putText(pantalla_fin, f"MUESTRA #{numero_muestra} FINALIZADA (100 FOTOS GUARDADAS)",
                        (15, 35), cv2.FONT_HERSHEY_SIMPLEX, 0.68, (0, 255, 0), 2)
            cv2.putText(pantalla_fin, "Nueva muestra: [N] o [ENTER] | Salir: [X] o [ESC]",
                        (15, 70), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 2)
            cv2.imshow('Analisis de Desplazamiento', pantalla_fin)

        tecla_fin = leer_tecla_global(50)
        if tecla_fin in [ord('n'), ord('N'), 13, 32]:
            numero_muestra += 1
            iniciar_otra = True
            break
        elif tecla_fin in [ord('x'), ord('X'), ord('q'), ord('Q'), 27]:
            break

    if not iniciar_otra:
        break

camara.release()
cv2.destroyAllWindows()
arduino.close()
print("Proceso finalizado correctamente.")