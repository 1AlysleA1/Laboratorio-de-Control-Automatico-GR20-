# =====================================================================
# SECCIÓN 1: IMPORTACIÓN DE LIBRERÍAS
# =====================================================================
import cv2                          # OpenCV: captura de cámara, procesamiento de imagen y ventanas
import serial                       # pyserial: comunicación por puerto serie con el Arduino
import time                         # Manejo de tiempos, pausas y cronómetros
import os                           # Manejo de carpetas, archivos y detección del sistema operativo
import sys                          # Permite cerrar el programa con sys.exit()
from collections import deque       # Cola con tamaño máximo (se usa para el historial de nitidez)
from datetime import datetime       # Fecha y hora para nombrar carpetas y archivos de depuración
import numpy as np                  # Cálculo numérico sobre imágenes (matrices)
if os.name == 'nt':                 # Si el sistema operativo es Windows ('nt')...
    import msvcrt                   # ...permite leer teclas directamente desde la consola
    import winsound                 # ...permite emitir pitidos de alerta

# =====================================================================
# SECCIÓN 2: DESCRIPCIÓN GENERAL DEL PROGRAMA
# =====================================================================
#  SISTEMA DE VISIÓN Y BARRIDO AUTOMÁTICO (LAZO CERRADO) 
#  Novedades:
#   - Espera de asentamiento REAL tras cada movimiento (vacía el búfer de la
#     cámara y espera a que la escena deje de cambiar) -> ya no se guardan
#     fotogramas atrasados del cuadro vecino.
#   - Punto ANCLA ubicado en el centro (4,4) de la muestra: si hay desacuerdo
#     o al finalizar cada fila, consulta el centro (4,4) donde está la muestra.
#   - Modo diagnóstico: guarda en 'debug_alertas' las imágenes del desacuerdo.
#   - PARO DE EMERGENCIA: 'x' o 'ESC'

# =====================================================================
# SECCIÓN 3: CONFIGURACIÓN DE LA CONEXIÓN (ARDUINO Y CÁMARA)
# =====================================================================
PUERTO_ARDUINO = 'COM7'             # Puerto serie donde está conectado el Arduino
BAUDIOS = 115200                    # Velocidad de comunicación (debe coincidir con el Arduino)
INDICE_CAMARA = 0                   # Número de la cámara (esto puede cambiar segun como se conecte la cámara)

# =====================================================================
# SECCIÓN 4: CONFIGURACIÓN DEL ENFOQUE
# =====================================================================
UMBRAL_MIN_ABSOLUTO = 120.0         # Nitidez mínima absoluta (piso para zonas muy lisas)
FACTOR_NITIDEZ_OBJETIVO = 0.55      # La meta de nitidez es el 55% de la mediana de nitidez reciente
MAX_CICLOS_ENFOQUE = 3              # Máximo de ciclos de autoenfoque por cada cuadro

# =====================================================================
# SECCIÓN 5: SINCRONIZACIÓN CON LA CÁMARA (ESTOS VALORES SON AJUSTABLES)
# =====================================================================
TIEMPO_ASENTAMIENTO_S = 0.6         # Segundos mínimos leyendo la cámara tras mover (sube si hay latencia)
UMBRAL_ESCENA_ESTABLE = 3.0         # Diferencia media (0-255) entre fotogramas para decir "escena quieta"
MAX_REINTENTOS_CUADRO = 3           # Reintentos de un cuadro antes de pedir ayuda al usuario
GUARDAR_DEBUG = True                # True = guarda imágenes de cada desacuerdo en 'debug_alertas'

# =====================================================================
# SECCIÓN 6: PARÁMETROS DE DETECCIÓN DE PRESENCIA / MOVIMIENTO
# =====================================================================
MIN_INLIERS_ORB = 15                # Coincidencias ORB mínimas para fiarse del resultado de ORB
UMBRAL_NCC_PRESENTE = 0.50          # Correlación (NCC) mínima para considerar que la muestra está presente
UMBRAL_RESP_FASE = 0.15             # Respuesta mínima de correlación de fase para considerar presencia
TOLERANCIA_DESPLAZAMIENTO_PX = 12.0 # Desfase máximo permitido (en imagen 640x480) para estar "alineada"
TOLERANCIA_GIRO_GRADOS = 2.5        # Giro máximo permitido en grados para estar "alineada"
TIEMPO_ESTABLE_RECOLOCACION_S = 3.5 # Segundos seguidos alineada y sin manos antes de reanudar
TILES_ENTRE_SOSPECHAS = 3           # Mínimo de cuadros entre dos chequeos de ancla por sospecha

# =====================================================================
# SECCIÓN 7: PUNTO ANCLA (CENTRO DE LA MUESTRA)
# =====================================================================
ANCLA_X = 4                         # Coordenada X del cuadro usado como referencia fija
ANCLA_Y = 4                         # Coordenada Y del cuadro usado como referencia fija

# =====================================================================
# SECCIÓN 8: TAMAÑO DE LA MATRIZ Y CARPETAS
# =====================================================================
filas = 10                          # Número de filas del barrido (eje Y)
columnas = 10                       # Número de columnas del barrido (eje X)
carpeta_base = "fotos_microscopio"  # Carpeta principal donde se guardan todas las muestras
carpeta_debug = "debug_alertas"     # Carpeta donde se guardan imágenes de diagnóstico
os.makedirs(carpeta_base, exist_ok=True)  # Crea la carpeta principal (si ya existe no da error)
if GUARDAR_DEBUG:                   # Si el modo diagnóstico está activado...
    os.makedirs(carpeta_debug, exist_ok=True)  # ...crea también la carpeta de diagnóstico

# =====================================================================
# SECCIÓN 9: CONEXIÓN CON EL ARDUINO
# =====================================================================
try:                                # Intenta conectarse; si falla, se captura el error abajo
    arduino = serial.Serial(PUERTO_ARDUINO, BAUDIOS, timeout=0.1)  # Abre el puerto serie (espera máx. 0.1 s por lectura)
    time.sleep(2)                   # Espera 2 s porque el Arduino UNO se reinicia al abrir el puerto
    arduino.reset_input_buffer()    # Borra cualquier dato basura que haya llegado del Arduino
    print(f"[OK] Conectado a Arduino en {PUERTO_ARDUINO} a {BAUDIOS} baudios.")  # Informa conexión exitosa
except Exception as e:              # Si hubo cualquier error al conectar...
    print(f"[ERROR] No se pudo abrir {PUERTO_ARDUINO}: {e}")  # ...muestra el motivo
    sys.exit(1)                     # ...y cierra el programa con código de error

# =====================================================================
# SECCIÓN 10: CONEXIÓN E INICIALIZACIÓN DE LA CÁMARA
# =====================================================================
camara = cv2.VideoCapture(INDICE_CAMARA, cv2.CAP_DSHOW)  # Abre la cámara usando DirectShow (Windows)
if not camara.isOpened():           # Si la cámara no se pudo abrir...
    print(f"[ERROR] No se pudo abrir la cámara en índice {INDICE_CAMARA}.")  # ...avisa el error
    arduino.close()                 # ...cierra el puerto del Arduino
    sys.exit(1)                     # ...y termina el programa
camara.set(cv2.CAP_PROP_AUTOFOCUS, 1)    # Activa el autoenfoque de la cámara
camara.set(cv2.CAP_PROP_BUFFERSIZE, 1)   # Pide al driver un búfer de 1 fotograma (menos latencia, si lo respeta)

# =====================================================================
# SECCIÓN 11: HERRAMIENTAS DE VISIÓN (DETECTORES Y FILTROS)
# =====================================================================
ORB = cv2.ORB_create(nfeatures=1500)             # Detector de puntos característicos (máx. 1500 puntos)
BF = cv2.BFMatcher(cv2.NORM_HAMMING)             # Comparador de puntos característicos (distancia Hamming)
CLAHE = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))  # Mejora de contraste local para imágenes poco contrastadas
VENTANA_HANNING = cv2.createHanningWindow((160, 120), cv2.CV_32F)  # Ventana que suaviza bordes en la correlación de fase


# =====================================================================
# SECCIÓN 12: UTILIDAD - ALERTA SONORA
# =====================================================================
def alerta_sonora():
    try:                            # Intenta emitir el sonido
        if os.name == 'nt':         # Si es Windows...
            winsound.Beep(1300, 250)    # ...pitido agudo (1300 Hz durante 250 ms)
            winsound.Beep(900, 250)     # ...pitido más grave (900 Hz durante 250 ms)
        else:                       # Si no es Windows...
            print('\a', end='', flush=True)  # ...envía el carácter "campana" a la terminal
    except Exception:               # Si algo falla con el sonido...
        pass                        # ...se ignora (no es crítico)


# =====================================================================
# SECCIÓN 13: UTILIDAD - MEDICIÓN DE NITIDEZ
# =====================================================================
def calcular_nitidez_precisa(frame):
    h, w = frame.shape[:2]          # Obtiene alto (h) y ancho (w) de la imagen
    roi = frame[int(h * 0.15):int(h * 0.85), int(w * 0.15):int(w * 0.85)]  # Recorta el 70% central (donde está la muestra)
    gris = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)       # Convierte el recorte a escala de grises
    gris_suave = cv2.GaussianBlur(gris, (3, 3), 0)     # Suaviza ligeramente para no confundir ruido con nitidez
    laplaciano = cv2.Laplacian(gris_suave, cv2.CV_64F).var()   # Varianza del Laplaciano: mide cuántos bordes finos hay
    sobelx = cv2.Sobel(gris_suave, cv2.CV_64F, 1, 0, ksize=3)  # Gradiente horizontal (bordes verticales)
    sobely = cv2.Sobel(gris_suave, cv2.CV_64F, 0, 1, ksize=3)  # Gradiente vertical (bordes horizontales)
    tenengrad = np.mean(sobelx ** 2 + sobely ** 2)     # Energía media del gradiente (mide bordes fuertes)
    return (laplaciano * 0.7) + (tenengrad * 0.05)     # Índice combinado de nitidez (mayor = más nítida)


# =====================================================================
# SECCIÓN 14: UTILIDAD - LECTURA DE TECLADO
# =====================================================================
def leer_tecla_global(espera_ms=30):
    tecla = cv2.waitKey(espera_ms) & 0xFF   # Espera una tecla en la ventana de OpenCV (máx. espera_ms milisegundos)
    if tecla != 255:                # 255 significa "ninguna tecla"; si es distinto, sí hubo una tecla...
        return tecla                # ...se devuelve esa tecla
    if os.name == 'nt' and msvcrt.kbhit():  # Si es Windows y hay una tecla pendiente en la consola...
        ch = msvcrt.getch()         # ...lee esa tecla de la consola
        if ch in [b'\x00', b'\xe0']:    # Si es una tecla especial (flechas, F1, etc.)...
            msvcrt.getch()          # ...descarta el segundo byte que la acompaña
            return 255              # ...y devuelve "ninguna tecla"
        return ord(ch)              # Convierte el carácter en su código numérico y lo devuelve
    return 255                      # Si no hubo ninguna tecla, devuelve 255


# =====================================================================
# SECCIÓN 15: UTILIDAD - PARO DE EMERGENCIA
# =====================================================================
def activar_paro_emergencia(motivo="Usuario presionó tecla de paro"):
    print(f"\n!!! PARO DE EMERGENCIA ACTIVADO ({motivo}) !!!")  # Informa que se activó el paro y por qué
    try:                            # Intenta avisar al Arduino
        arduino.write(b'x')         # Envía 'x' al Arduino para que detenga los motores
        arduino.flush()             # Fuerza el envío inmediato del dato
        time.sleep(0.1)             # Pequeña pausa para que el Arduino lo procese
    except Exception:               # Si falla la comunicación...
        pass                        # ...se ignora para poder seguir cerrando todo
    camara.release()                # Libera la cámara
    cv2.destroyAllWindows()         # Cierra todas las ventanas de OpenCV
    arduino.close()                 # Cierra el puerto serie
    sys.exit(0)                     # Termina el programa


def revisar_paro(espera_ms=10, motivo="Tecla 'x'/ESC"):
    tecla = leer_tecla_global(espera_ms)    # Lee una tecla (si hay)
    if tecla in [ord('x'), ord('X'), 27]:   # Si fue 'x', 'X' o ESC (27)...
        activar_paro_emergencia(motivo)     # ...activa el paro de emergencia
    return tecla                    # Devuelve la tecla leída por si se necesita


# =====================================================================
# SECCIÓN 16: COMUNICACIÓN - MOVER LA MESA Y ESPERAR "LISTO"
# =====================================================================
def mover_y_esperar(x, y):
    arduino.reset_input_buffer()    # Borra datos viejos del Arduino para no confundir respuestas
    arduino.write(f"{x},{y}\n".encode())    # Envía la coordenada "x,y" terminada en salto de línea
    t_inicio = time.time()          # Guarda la hora de inicio para controlar el tiempo máximo
    while True:                     # Bucle de espera hasta que el Arduino responda
        tecla = leer_tecla_global(10)       # Lee teclado (por si el usuario quiere parar)
        if tecla in [ord('x'), ord('X'), 27]:   # Si presionó 'x' o ESC...
            activar_paro_emergencia("Tecla 'x'/ESC durante movimiento")  # ...paro de emergencia
        if arduino.in_waiting > 0:  # Si el Arduino mandó algo...
            respuesta = arduino.readline().decode(errors='ignore').strip()  # ...lo lee y lo convierte a texto limpio
            if respuesta == "LISTO":    # Si dijo "LISTO"...
                return True         # ...el movimiento terminó, se sale de la función
            elif "PARO_EMERGENCIA" in respuesta:    # Si el Arduino reporta paro...
                activar_paro_emergencia("Confirmado desde Arduino")  # ...se detiene todo también aquí
        if time.time() - t_inicio > 15.0:   # Si pasaron más de 15 s sin respuesta...
            activar_paro_emergencia("Timeout: Arduino no respondió a tiempo")  # ...se asume fallo y se detiene


# =====================================================================
# SECCIÓN 17: UTILIDAD - CONTROL DEL AUTOENFOQUE DE LA CÁMARA
# =====================================================================
def forzar_ciclo_autoenfoque():
    camara.set(cv2.CAP_PROP_AUTOFOCUS, 0)   # Apaga el autoenfoque un instante...
    time.sleep(0.08)                # ...espera 80 ms...
    camara.set(cv2.CAP_PROP_AUTOFOCUS, 1)   # ...y lo vuelve a encender para que busque el foco desde cero


def bloquear_enfoque():
    camara.set(cv2.CAP_PROP_AUTOFOCUS, 0)   # Apaga el autoenfoque: el lente se queda fijo donde está


# =====================================================================
# SECCIÓN 18: SINCRONIZACIÓN - ESPERAR A QUE LA ESCENA SE ASIENTE
# =====================================================================
def esperar_escena_estable(min_s=TIEMPO_ASENTAMIENTO_S, max_s=3.0, consecutivos=4):
    """
    Lee fotogramas de forma continua (vaciando el búfer atrasado de la cámara) durante
    al menos min_s segundos y hasta que la escena deje de cambiar. Garantiza que el
    siguiente fotograma que se use corresponde a la posición ACTUAL de la mesa.
    """
    t0 = time.time()                # Hora de inicio de la espera
    previo = None                   # Fotograma anterior (todavía no hay)
    calmados = 0                    # Contador de fotogramas seguidos casi idénticos
    while (time.time() - t0) < max_s:   # Repite mientras no se agote el tiempo máximo
        ret, f = camara.read()      # Lee un fotograma de la cámara
        if not ret:                 # Si no se pudo leer...
            continue                # ...salta a la siguiente vuelta
        g = cv2.resize(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY), (160, 120)).astype(np.float32)  # Lo pasa a gris y lo reduce a 160x120
        if previo is not None:      # Si ya hay un fotograma previo para comparar...
            d = float(np.mean(np.abs(g - previo)))  # ...calcula la diferencia media entre ambos
            calmados = calmados + 1 if d < UMBRAL_ESCENA_ESTABLE else 0  # Suma 1 si casi no cambió; si cambió, reinicia el contador
        previo = g                  # Guarda el fotograma actual como "previo" para la siguiente vuelta
        revisar_paro(1)             # Revisa si el usuario pidió paro de emergencia
        if (time.time() - t0) >= min_s and calmados >= consecutivos:  # Si pasó el tiempo mínimo y hay suficientes fotogramas quietos...
            return True             # ...la escena ya está asentada
    return False                    # Se agotó el tiempo máximo sin lograr estabilidad


# =====================================================================
# SECCIÓN 19: DIAGNÓSTICO - GUARDAR IMÁGENES DE DEPURACIÓN
# =====================================================================
def guardar_debug(nombre, ref, act):
    if not GUARDAR_DEBUG:           # Si el modo diagnóstico está apagado...
        return                      # ...no hace nada
    try:                            # Intenta guardar las imágenes
        marca = datetime.now().strftime("%H-%M-%S")     # Hora actual como parte del nombre del archivo
        cv2.imwrite(os.path.join(carpeta_debug, f"{marca}_{nombre}_ref.jpg"), ref)    # Guarda la foto de referencia
        cv2.imwrite(os.path.join(carpeta_debug, f"{marca}_{nombre}_vivo.jpg"), act)   # Guarda el fotograma en vivo
    except Exception:               # Si falla el guardado...
        pass                        # ...se ignora (es solo diagnóstico)


# =====================================================================
# SECCIÓN 20: PANEL VISUAL (DASHBOARD DE 4 PANELES)
# =====================================================================
def generar_dashboard(anterior, actual, x, y, enfoque, mensaje_estado=""):
    w, h = 400, 300                 # Tamaño de cada panel
    ant_r = cv2.resize(anterior, (w, h))    # Redimensiona la foto anterior
    act_r = cv2.resize(actual, (w, h))      # Redimensiona la foto actual
    gray_ant = cv2.cvtColor(ant_r, cv2.COLOR_BGR2GRAY)  # Foto anterior en gris
    gray_act = cv2.cvtColor(act_r, cv2.COLOR_BGR2GRAY)  # Foto actual en gris
    (dx, dy), resp = cv2.phaseCorrelate(np.float32(gray_ant), np.float32(gray_act))  # Calcula cuánto se desplazó una respecto a la otra

    # --- Panel 1: foto anterior ---
    panel1 = ant_r.copy()           # Copia de la foto anterior
    cv2.putText(panel1, "1. Foto Anterior", (10, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 2)  # Título del panel

    # --- Panel 2: foto actual con flecha de desplazamiento ---
    panel2 = act_r.copy()           # Copia de la foto actual
    cv2.putText(panel2, f"2. Actual d=({dx:.1f}, {dy:.1f}) px", (10, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 255, 0), 2)  # Título con el desplazamiento
    cx, cy = w // 2, h // 2         # Centro del panel
    cv2.arrowedLine(panel2, (cx, cy), (int(cx - dx), int(cy - dy)), (0, 255, 0), 2, tipLength=0.3)  # Flecha que indica hacia dónde se movió

    # --- Panel 3: diferencia entre ambas fotos ---
    diff = cv2.absdiff(gray_ant, gray_act)  # Diferencia absoluta píxel a píxel
    _, mask = cv2.threshold(diff, 30, 255, cv2.THRESH_BINARY)  # Marca como "cambiado" todo píxel con diferencia > 30
    porcentaje = (np.sum(mask > 0) / mask.size) * 100   # Porcentaje de píxeles que cambiaron
    estado = "DISTINTA" if porcentaje > 5 else "IGUAL"  # Si cambió más del 5%, se considera distinta
    panel3 = act_r.copy()           # Copia de la foto actual
    panel3[mask > 0] = [0, 0, 255]  # Pinta de rojo los píxeles que cambiaron
    cv2.putText(panel3, f"3. Dif {porcentaje:.1f}% -> {estado}", (10, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 255, 0), 2)  # Título con el porcentaje

    # --- Panel 4: gráfico de correlación ---
    panel4 = np.zeros((h, w, 3), dtype=np.uint8)    # Imagen negra del tamaño del panel
    panel4[:] = [180, 40, 0]        # La rellena de azul
    cv2.drawMarker(panel4, (cx, cy), (255, 255, 255), cv2.MARKER_CROSS, 20, 1)  # Cruz blanca en el centro (posición ideal)
    cv2.circle(panel4, (int(cx - dx), int(cy - dy)), 6, (0, 255, 255), 2)       # Círculo amarillo en la posición medida
    cv2.putText(panel4, f"4. Correlacion resp={resp:.2f}", (10, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 2)  # Título con la calidad de la correlación

    dashboard = cv2.hconcat([panel1, panel2, panel3, panel4])  # Une los 4 paneles en una sola imagen horizontal
    cv2.putText(dashboard, f"Cuadro: ({x},{y}) | Nitidez: {enfoque:.0f} | {mensaje_estado}",
                (10, 55), cv2.FONT_HERSHEY_SIMPLEX, 0.58, (0, 255, 255), 2)     # Barra de telemetría: cuadro, nitidez y estado
    cv2.putText(dashboard, "MODO 100% AUTOMATICO | PARO DE EMERGENCIA: Presione 'X' o 'ESC'",
                (10, h - 12), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 0, 255), 2)   # Recordatorio de la tecla de paro
    return dashboard                # Devuelve la imagen final para mostrarla


# =====================================================================
# SECCIÓN 21: DETECCIÓN - PREPARAR IMAGEN PARA COMPARAR
# =====================================================================
def preparar_gris(img):
    g = cv2.cvtColor(cv2.resize(img, (640, 480)), cv2.COLOR_BGR2GRAY)  # Reduce a 640x480 y pasa a gris (tamaño estándar para comparar)
    g = cv2.GaussianBlur(g, (3, 3), 0)  # Suaviza un poco para reducir el ruido
    return CLAHE.apply(g)           # Mejora el contraste local y devuelve la imagen lista


# =====================================================================
# SECCIÓN 22: DETECCIÓN - COMPARAR DOS IMÁGENES (NÚCLEO DEL SISTEMA)
# =====================================================================
def comparar_imagenes(ref, act):
    g1, g2 = preparar_gris(ref), preparar_gris(act)     # Prepara ambas imágenes (referencia y actual)
    r = {"inliers": 0, "dx": 0.0, "dy": 0.0, "giro": 0.0, "ncc": 0.0, "resp": 0.0,
         "presente": False, "alineada": False}          # Diccionario de resultados, con valores iniciales

    # --- Método 1: baja frecuencia (robusto al desenfoque) ---
    b1 = cv2.GaussianBlur(cv2.resize(g1, (160, 120)), (0, 0), 2.0)  # Referencia reducida y muy suavizada
    b2 = cv2.GaussianBlur(cv2.resize(g2, (160, 120)), (0, 0), 2.0)  # Actual reducida y muy suavizada
    r["ncc"] = float(np.nan_to_num(cv2.matchTemplate(b1, b2, cv2.TM_CCOEFF_NORMED)[0][0]))  # Correlación normalizada (1 = idénticas)
    (sx, sy), resp = cv2.phaseCorrelate(np.float32(b1), np.float32(b2), VENTANA_HANNING)    # Desplazamiento (sx, sy) y calidad (resp)
    r["resp"] = float(resp)         # Guarda la calidad de la correlación de fase
    r["dx"], r["dy"] = float(sx) * 4.0, float(sy) * 4.0     # Escala el desplazamiento de 160x120 a 640x480 (x4)

    # --- Método 2: puntos característicos ORB + RANSAC (refinamiento) ---
    usado_orb = False               # Indica si se logró un resultado confiable con ORB
    k1, d1 = ORB.detectAndCompute(g1, None)     # Puntos y descriptores de la referencia
    k2, d2 = ORB.detectAndCompute(g2, None)     # Puntos y descriptores de la imagen actual
    if d1 is not None and d2 is not None and len(k1) >= 10 and len(k2) >= 10:   # Solo si hay suficientes puntos en ambas
        try:                        # Protege contra errores internos de OpenCV
            pares = BF.knnMatch(d1, d2, k=2)    # Para cada punto busca sus 2 mejores candidatos en la otra imagen
            buenos = [p[0] for p in pares if len(p) == 2 and p[0].distance < 0.75 * p[1].distance]  # Se queda con coincidencias claras (prueba de razón 0.75)
            if len(buenos) >= 6:    # Si hay al menos 6 buenas coincidencias...
                p1 = np.float32([k1[m.queryIdx].pt for m in buenos])    # Posiciones de los puntos en la referencia
                p2 = np.float32([k2[m.trainIdx].pt for m in buenos])    # Posiciones de los mismos puntos en la actual
                M, inl = cv2.estimateAffinePartial2D(p1, p2, method=cv2.RANSAC, ransacReprojThreshold=3.0)  # Estima desplazamiento+giro descartando falsas coincidencias
                if M is not None and inl is not None:   # Si se obtuvo una transformación válida...
                    r["inliers"] = int(inl.sum())       # Cuenta las coincidencias consistentes
                    giro = float(np.degrees(np.arctan2(M[1, 0], M[0, 0])))  # Calcula el giro en grados
                    c2 = M @ np.array([320.0, 240.0, 1.0])  # Transforma el centro de la imagen para medir el desplazamiento real
                    dx_o, dy_o = float(c2[0] - 320.0), float(c2[1] - 240.0)  # Desplazamiento del centro en X e Y
                    if r["inliers"] >= MIN_INLIERS_ORB and abs(giro) <= 10.0 and np.hypot(dx_o, dy_o) <= 200:  # Filtro de cordura: suficientes puntos, giro y salto razonables
                        r["dx"], r["dy"], r["giro"] = dx_o, dy_o, giro  # Se usa el resultado de ORB (más preciso)
                        usado_orb = True    # Marca que ORB fue confiable
        except cv2.error:           # Si OpenCV falla en algún paso...
            pass                    # ...se ignora y se queda con el método 1

    # --- Decisión final ---
    r["presente"] = usado_orb or r["ncc"] >= UMBRAL_NCC_PRESENTE or r["resp"] >= UMBRAL_RESP_FASE  # Está presente si cualquiera de los métodos lo confirma
    desfase = float(np.hypot(r["dx"], r["dy"]))     # Distancia total desplazada (hipotenusa de dx y dy)
    r["alineada"] = r["presente"] and desfase <= TOLERANCIA_DESPLAZAMIENTO_PX \
        and abs(r["giro"]) <= TOLERANCIA_GIRO_GRADOS    # Alineada = presente + desfase y giro dentro de la tolerancia
    return r                        # Devuelve todos los resultados


# =====================================================================
# SECCIÓN 23: DETECCIÓN - DESCRIPCIÓN EN TEXTO DEL RESULTADO
# =====================================================================
def describir(r):
    if r is None:                   # Si no hay resultado...
        return "SIN DATOS"          # ...lo indica
    datos = f"[coinc={r['inliers']} ncc={r['ncc']:.2f} fase={r['resp']:.2f}]"   # Texto con los valores medidos (útil para ajustar umbrales)
    if not r["presente"]:           # Si no se detecta la muestra...
        return f"MUESTRA RETIRADA O MUY DESPLAZADA {datos}"
    if not r["alineada"]:           # Si está pero fuera de posición...
        return f"MUESTRA MOVIDA dx={r['dx']:.1f} dy={r['dy']:.1f} giro={r['giro']:.1f} {datos}"
    return f"OK {datos}"            # Si está y alineada, todo bien


# =====================================================================
# SECCIÓN 24: DETECCIÓN - EVALUAR VARIOS FOTOGRAMAS (VOTACIÓN)
# =====================================================================
def evaluar_frames(ref, n=5, pausa=0.05):
    resultados = []                 # Lista donde se guardan las comparaciones
    ultimo = None                   # Último fotograma leído
    for _ in range(n):              # Repite n veces
        ret, f = camara.read()      # Lee un fotograma
        if ret:                     # Si se leyó bien...
            ultimo = f              # ...lo recuerda como el último
            resultados.append(comparar_imagenes(ref, f))    # ...y lo compara con la referencia
        time.sleep(pausa)           # Pausa corta entre fotogramas
        revisar_paro(1)             # Revisa paro de emergencia
    if not resultados:              # Si no se logró ninguna comparación...
        return False, None, None    # ...se reporta fallo
    alineadas = sum(1 for r in resultados if r["alineada"])     # Cuenta cuántos fotogramas salieron alineados
    ok = alineadas >= (len(resultados) + 1) // 2    # Decide por mayoría
    mejor = max(resultados, key=lambda r: r["inliers"] + r["ncc"] * 10 + r["resp"] * 10)  # Elige el resultado más representativo
    return ok, mejor, ultimo        # Devuelve: ¿ok?, mejor resultado, último fotograma


# =====================================================================
# SECCIÓN 25: FIRMA VISUAL DE LA MUESTRA (COLOR Y BORDES)
# =====================================================================
def extraer_firma_muestra(frame):
    h, w = frame.shape[:2]          # Alto y ancho de la imagen
    roi = frame[int(h * 0.15):int(h * 0.85), int(w * 0.15):int(w * 0.85)]  # Recorta la zona central
    hsv = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)      # Convierte a HSV (tono, saturación, brillo)
    hist = cv2.calcHist([hsv], [0, 1], None, [16, 16], [0, 180, 0, 256])   # Histograma de color (tono y saturación)
    cv2.normalize(hist, hist, 0, 1, cv2.NORM_MINMAX)    # Normaliza el histograma entre 0 y 1
    gris = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)    # Versión en gris del recorte
    densidad_bordes = np.mean(cv2.Canny(gris, 40, 120) > 0)     # Proporción de píxeles que son bordes
    return hist, densidad_bordes    # Devuelve la firma: color y cantidad de bordes


# =====================================================================
# SECCIÓN 26: PRE-ESCANEO (RECONOCIMIENTO PREVIO DE LA MUESTRA)
# =====================================================================
def pre_escanear_mapa_muestra(frame_inicial):
    print("\n--- PRE-ESCANEO ENFOCADO DE RECONOCIMIENTO DE LA MATRIZ ---")  # Aviso de inicio
    puntos_clave = [(0, 0), (4, 0), (9, 0), (9, 4), (ANCLA_X, ANCLA_Y), (0, 4), (0, 9), (4, 9), (9, 9)]  # 9 puntos que recorre: esquinas, bordes y centro
    histogramas_mapa, bordes_mapa, nitideces_mapa = [], [], []   # Listas para guardar lo observado
    foto_ancla_central = None       # Aquí se guardará la foto del centro (ancla)

    hist_0, bordes_0 = extraer_firma_muestra(frame_inicial)     # Firma de la imagen inicial (calibración)
    histogramas_mapa.append(hist_0) # Guarda su histograma
    bordes_mapa.append(bordes_0)    # Guarda su densidad de bordes

    for idx, (px, py) in enumerate(puntos_clave):   # Recorre cada punto clave
        mover_y_esperar(px, py)     # Mueve la mesa a ese punto
        esperar_escena_estable()    # Espera a que la imagen se asiente
        forzar_ciclo_autoenfoque()  # Reinicia el autoenfoque
        mejor_scan, mejor_nit_scan = None, -1.0     # Mejor fotograma y su nitidez (aún ninguno)
        t_scan = time.time()        # Hora de inicio del escaneo de este punto
        while (time.time() - t_scan) < 1.3:     # Durante 1.3 s busca el fotograma más nítido
            ret, f_tmp = camara.read()  # Lee un fotograma
            if not ret:             # Si falló la lectura...
                continue            # ...intenta de nuevo
            n_tmp = calcular_nitidez_precisa(f_tmp)     # Mide su nitidez
            if n_tmp > mejor_nit_scan:  # Si es el más nítido hasta ahora...
                mejor_nit_scan = n_tmp  # ...guarda su nitidez
                mejor_scan = f_tmp.copy()   # ...y guarda el fotograma
            vista = f_tmp.copy()    # Copia para dibujar información encima
            cv2.rectangle(vista, (10, 10), (vista.shape[1] - 10, 85), (180, 90, 0), -1)     # Barra azul de fondo para el texto
            cv2.putText(vista, f"PRE-ESCANEO ({idx + 1}/{len(puntos_clave)}) -> Punto ({px},{py}) | Nit:{n_tmp:.0f}",
                        (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.62, (255, 255, 255), 2)   # Texto: progreso y nitidez
            cv2.putText(vista, "Registrando referencia nitida de la muestra... | Paro: [X]",
                        (20, 70), cv2.FONT_HERSHEY_SIMPLEX, 0.50, (0, 255, 255), 2)     # Texto explicativo
            cv2.imshow('Analisis de Desplazamiento', vista)     # Muestra la ventana
            revisar_paro(20, "Cancelado durante pre-escaneo")   # Permite parar en cualquier momento

        if mejor_scan is not None:  # Si se obtuvo un buen fotograma...
            h_pt, b_pt = extraer_firma_muestra(mejor_scan)  # ...extrae su firma
            histogramas_mapa.append(h_pt)   # Guarda el histograma de este punto
            bordes_mapa.append(b_pt)        # Guarda la densidad de bordes
            nitideces_mapa.append(mejor_nit_scan)   # Guarda su nitidez
            if (px, py) == (ANCLA_X, ANCLA_Y):      # Si es el punto central (ancla)...
                foto_ancla_central = mejor_scan.copy()  # ...guarda esa foto como referencia fija

    mover_y_esperar(0, 0)           # Regresa la mesa al origen
    esperar_escena_estable()        # Espera a que se asiente
    mapa = {                        # Diccionario con el "perfil" de la muestra
        "histogramas": histogramas_mapa,    # Colores observados
        "min_bordes": min(bordes_mapa) if bordes_mapa else 0.01,    # Menor cantidad de bordes vista
        "nitidez_mediana": float(np.median(nitideces_mapa)) if nitideces_mapa else UMBRAL_MIN_ABSOLUTO,  # Nitidez típica
        "foto_ancla": foto_ancla_central if foto_ancla_central is not None else frame_inicial.copy(),    # Foto de referencia del centro
    }
    print(f"[OK] Mapa registrado ({len(histogramas_mapa)} zonas, nitidez mediana: {mapa['nitidez_mediana']:.1f}).")  # Resumen
    return mapa                     # Devuelve el perfil de la muestra


# =====================================================================
# SECCIÓN 27: SOSPECHA RÁPIDA DE AUSENCIA DE MUESTRA
# =====================================================================
def sospecha_ausencia(frame, mapa):
    hist, bordes = extraer_firma_muestra(frame)     # Firma de color y bordes del fotograma actual
    mejor = max(cv2.compareHist(h, hist, cv2.HISTCMP_CORREL) for h in mapa["histogramas"])  # Mayor parecido de color con cualquier zona mapeada
    poca_textura = bordes < max(0.006, mapa["min_bordes"] * 0.5)    # ¿Hay muy pocos bordes comparado con la muestra?
    return (poca_textura and mejor < 0.60) or mejor < 0.30  # Sospecha si: poca textura y color dudoso, o color totalmente desconocido


# =====================================================================
# SECCIÓN 28: VERIFICACIÓN DE ESTABILIDAD TRAS GUARDAR UNA FOTO
# =====================================================================
def verificar_estabilidad(foto_guardada, mapa, nombre_dbg="tile"):
    """
    Con el foco bloqueado y la escena asentada, compara la foto guardada con fotogramas frescos.
    Doble ronda. Si falla, el llamador consulta el ancla central antes de alarmar.
    """
    r, ultimo = None, None          # Resultado y último fotograma (aún ninguno)
    for intento in range(2):        # Hasta 2 rondas de verificación
        esperar_escena_estable(min_s=0.4 if intento == 0 else 0.8)  # Espera asentamiento (más tiempo en la 2ª ronda)
        ok, r, ultimo = evaluar_frames(foto_guardada, n=5, pausa=0.05)  # Compara la foto con 5 fotogramas frescos
        if ok:                      # Si coincide...
            return True, r          # ...todo bien
    if r is not None and not r["presente"] and ultimo is not None:  # Si falló y parece "no presente"...
        if not sospecha_ausencia(ultimo, mapa) and r["ncc"] > 0.20:    # ...pero la imagen aún luce como la muestra...
            print(f"[AVISO] Baja coincidencia pero la muestra luce presente (posible desenfoque). {describir(r)}")  # ...se asume desenfoque
            return True, r          # ...y se da por buena
    if ultimo is not None:          # Si realmente falló...
        guardar_debug(nombre_dbg, foto_guardada, ultimo)    # ...guarda imágenes para diagnóstico
    return False, r                 # Reporta que no es estable


# =====================================================================
# SECCIÓN 29: RECUPERACIÓN GUIADA (CUANDO LA MUESTRA SE MOVIÓ/RETIRÓ)
# =====================================================================
def gestionar_recuperacion(ref, px, py, motivo, info=None):
    print(f"\n[ALERTA] {motivo} -> {describir(info)}")   # Muestra el motivo de la alerta
    print("         Recoloque la muestra y retire las manos (esperará 3.5s estable).")  # Instrucción al usuario
    print("         [ENTER] = continuar ya | [R] = aceptar nueva posición y REINICIAR desde (0,0).")  # Opciones disponibles
    alerta_sonora()                 # Pitido de alerta
    mover_y_esperar(px, py)         # Lleva la mesa a la posición de referencia
    esperar_escena_estable()        # Espera a que se asiente
    forzar_ciclo_autoenfoque()      # Reinicia el autoenfoque

    t_estable_inicio = None         # Hora en que empezó la estabilidad (aún no)
    prev_gris = None                # Fotograma anterior para detectar movimiento (manos)
    t_beep = time.time()            # Hora del último pitido
    while True:                     # Bucle hasta que se resuelva
        ret, frame = camara.read()  # Lee un fotograma
        if not ret:                 # Si falló la lectura...
            continue                # ...reintenta

        # Verificar que no haya movimiento (ej. dedos acomodando el portaobjetos)
        g_act = cv2.resize(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY), (160, 120)).astype(np.float32)  # Fotograma actual en gris reducido
        sin_movimiento = True       # Asume que no hay movimiento
        if prev_gris is not None:   # Si hay fotograma anterior...
            sin_movimiento = float(np.mean(np.abs(g_act - prev_gris))) < 2.2    # ...compara: poca diferencia = sin movimiento
        prev_gris = g_act           # Guarda este fotograma para la siguiente vuelta

        r = comparar_imagenes(ref, frame)   # Compara el fotograma en vivo con la referencia
        lista_para_continuar = r["alineada"] and sin_movimiento     # Lista si está alineada y nadie la toca

        if lista_para_continuar:    # Si está lista...
            if t_estable_inicio is None:    # ...y es la primera vez...
                t_estable_inicio = time.time()  # ...empieza a contar el tiempo
            tiempo_ok = time.time() - t_estable_inicio  # Segundos que lleva estable
        else:                       # Si no está lista...
            t_estable_inicio = None # ...reinicia el cronómetro
            tiempo_ok = 0.0         # ...y el tiempo acumulado

        fantasma = cv2.resize(ref, (frame.shape[1], frame.shape[0]))    # Foto de referencia al tamaño del fotograma
        vista = cv2.addWeighted(fantasma, 0.35, frame, 0.65, 0)     # Mezcla: referencia "fantasma" (35%) + imagen en vivo (65%)
        color = (0, 160, 0) if lista_para_continuar else (0, 0, 180)    # Verde si está lista, rojo si no
        cv2.rectangle(vista, (10, 10), (vista.shape[1] - 10, 115), color, -1)   # Barra de fondo del mensaje
        cv2.putText(vista, f"ALERTA: {motivo}", (20, 38), cv2.FONT_HERSHEY_SIMPLEX, 0.68, (255, 255, 255), 2)  # Motivo de la alerta
        cv2.putText(vista, describir(r), (20, 68), cv2.FONT_HERSHEY_SIMPLEX, 0.54, (0, 255, 255), 2)           # Estado detectado

        if lista_para_continuar:    # Mensaje según el estado
            estado_txt = f"RETIRE LAS MANOS -> Reanudando en {max(0.0, TIEMPO_ESTABLE_RECOLOCACION_S - tiempo_ok):.1f}s | [ENTER] ya | [R] reiniciar"
        else:
            estado_txt = "Acomode con la imagen fantasma | [ENTER] forzar continuar | [R] reiniciar | [X] paro"
        cv2.putText(vista, estado_txt, (20, 98), cv2.FONT_HERSHEY_SIMPLEX, 0.46, (255, 255, 255), 1)    # Instrucción en pantalla
        cv2.imshow('Analisis de Desplazamiento', vista)     # Muestra la ventana

        tecla = leer_tecla_global(40)   # Lee el teclado
        if tecla in [ord('x'), ord('X'), 27]:   # 'x' o ESC...
            activar_paro_emergencia("Cancelado esperando recolocación")  # ...paro de emergencia
        if tecla in [ord('r'), ord('R')]:       # 'R'...
            return "REINICIAR"      # ...acepta la nueva posición y reinicia el barrido
        if tecla in [13, 32] and r["presente"]:  # ENTER o ESPACIO (si la muestra está presente)...
            print("[OK] Continuación confirmada manualmente por el usuario.")
            return "CONTINUAR"      # ...continúa manualmente

        if not r["alineada"] and (time.time() - t_beep) > 3.5:  # Si sigue mal colocada y pasaron 3.5 s del último pitido...
            alerta_sonora()         # ...vuelve a pitar
            t_beep = time.time()    # ...y registra la hora del pitido

        if tiempo_ok >= TIEMPO_ESTABLE_RECOLOCACION_S:  # Si estuvo estable el tiempo requerido...
            print("[OK] Muestra estabilizada en su posición original. Continuando.")
            return "CONTINUAR"      # ...se reanuda automáticamente


# =====================================================================
# SECCIÓN 30: SUPERVISIÓN CON EL PUNTO ANCLA CENTRAL
# =====================================================================
def supervisar_ancla(ancla_ref, motivo):
    """Regresa al centro (ANCLA_X, ANCLA_Y) y compara con la foto original. Retorna 'OK', 'CONTINUAR' o 'REINICIAR'."""
    print(f"[SUPERVISION] {motivo}: verificando ancla central ({ANCLA_X},{ANCLA_Y})...")  # Aviso de la verificación
    mover_y_esperar(ANCLA_X, ANCLA_Y)   # Lleva la mesa al punto ancla (centro)
    esperar_escena_estable()            # Espera a que se asiente
    forzar_ciclo_autoenfoque()          # Reinicia el autoenfoque
    t0 = time.time()                    # Hora de inicio del enfoque
    while (time.time() - t0) < 1.4:     # Durante 1.4 s deja enfocar mostrando un mensaje
        ret, f = camara.read()          # Lee un fotograma
        if ret:                         # Si se leyó bien...
            v = f.copy()                # ...copia para dibujar encima
            cv2.putText(v, f"VERIFICANDO ANCLA CENTRAL ({ANCLA_X},{ANCLA_Y}) - {motivo}", (15, 35),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.65, (0, 255, 255), 2)   # Texto informativo
            cv2.imshow('Analisis de Desplazamiento', v)     # Muestra la ventana
        revisar_paro(20, "Paro durante verificación de ancla")  # Permite parar
    bloquear_enfoque()                  # Congela el enfoque para comparar con imagen estable
    esperar_escena_estable(min_s=0.3)   # Espera un instante a que todo esté quieto

    ok, r, ultimo = evaluar_frames(ancla_ref, n=6, pausa=0.05)  # Compara 6 fotogramas con la foto ancla original
    if not ok:                          # Si no coincide...
        esperar_escena_estable(min_s=0.8)   # ...espera más...
        ok, r, ultimo = evaluar_frames(ancla_ref, n=6, pausa=0.05)  # ...y lo intenta una segunda vez
    if ok:                              # Si coincide...
        print(f"[OK] Ancla central coincide. {describir(r)}")
        return "OK"                     # ...la muestra sigue en su lugar
    if ultimo is not None:              # Si no coincide...
        guardar_debug("ancla", ancla_ref, ultimo)   # ...guarda imágenes de diagnóstico
    return gestionar_recuperacion(ancla_ref, ANCLA_X, ANCLA_Y, f"{motivo}: ancla central no coincide", r)  # ...y pasa a recuperación guiada


# =====================================================================
# SECCIÓN 31: ENFOQUE RÁPIDO - CAPTURA CON EL FOCO ACTUAL
# =====================================================================
def captura_rapida(n=4):
    """Fotograma más nítido de n lecturas con el foco actual (la escena ya está asentada)."""
    mejor, mejor_n = None, -1.0         # Mejor fotograma y su nitidez (aún ninguno)
    for _ in range(n):                  # Lee n fotogramas
        ret, f = camara.read()          # Lee un fotograma
        if not ret:                     # Si falló...
            continue                    # ...salta al siguiente
        v = calcular_nitidez_precisa(f) # Mide su nitidez
        if v > mejor_n:                 # Si es el más nítido hasta ahora...
            mejor_n, mejor = v, f.copy()    # ...lo guarda
        revisar_paro(1)                 # Revisa paro de emergencia
    if mejor is None:                   # Si ninguna lectura funcionó...
        _, mejor = camara.read()        # ...intenta una última lectura
        mejor_n = calcular_nitidez_precisa(mejor)   # ...y mide su nitidez
    return mejor, mejor_n               # Devuelve el mejor fotograma y su nitidez


# =====================================================================
# SECCIÓN 32: ENFOQUE - CICLO DE AUTOENFOQUE CON DETECCIÓN DE PICO
# =====================================================================
def buscar_pico_enfoque_en_ciclo(frame_anterior, x, y, ciclo_num, objetivo_nitidez):
    forzar_ciclo_autoenfoque()          # Reinicia el autoenfoque para buscar el foco
    mejor_frame, mejor_nitidez = None, -1.0     # Mejor fotograma y su nitidez
    historial = []                      # Historial de nitidez de este ciclo
    frame_prev_gris = None              # Fotograma anterior (para detectar quietud)
    t_inicio = time.time()              # Hora de inicio del ciclo

    while (time.time() - t_inicio) < 1.5:   # Máximo 1.5 s por ciclo
        ret, frame = camara.read()      # Lee un fotograma
        if not ret:                     # Si falló...
            continue                    # ...reintenta
        if frame_anterior is None:      # Si aún no hay foto anterior (primer cuadro)...
            frame_anterior = frame.copy()   # ...usa este fotograma para poder dibujar el panel

        nit = calcular_nitidez_precisa(frame)   # Mide la nitidez actual
        gris = cv2.cvtColor(cv2.resize(frame, (320, 240)), cv2.COLOR_BGR2GRAY)  # Versión pequeña en gris
        quieto = True                   # Asume que la imagen está quieta
        if frame_prev_gris is not None: # Si hay fotograma anterior...
            diff = cv2.absdiff(frame_prev_gris, gris)   # ...calcula la diferencia
            quieto = ((np.sum(diff > 15) / diff.size) * 100) < 1.2  # ...quieta si cambió menos del 1.2% de los píxeles
        frame_prev_gris = gris          # Guarda este fotograma para la siguiente vuelta
        historial.append(nit)           # Agrega la nitidez al historial

        if quieto and nit > mejor_nitidez:  # Si está quieta y es la más nítida hasta ahora...
            mejor_nitidez, mejor_frame = nit, frame.copy()  # ...la guarda como la mejor

        msg = f"AUTOENFOQUE (ciclo {ciclo_num}/{MAX_CICLOS_ENFOQUE}) | Actual:{nit:.0f} / Meta:{objetivo_nitidez:.0f}"  # Mensaje de estado
        cv2.imshow('Analisis de Desplazamiento', generar_dashboard(frame_anterior, frame, x, y, nit, msg))  # Muestra el panel
        revisar_paro(15, "Tecla 'x'/ESC durante búsqueda de enfoque")   # Permite parar

        t = time.time() - t_inicio      # Tiempo transcurrido en el ciclo
        if t > 0.6 and len(historial) >= 6 and quieto:  # Pasado 0.6 s, con datos suficientes y quieta...
            ult = historial[-4:]        # ...toma las últimas 4 nitideces
            meseta = (max(ult) - min(ult)) <= 0.04 * max(max(ult), 1.0)  # ...¿variaron menos del 4%? (pico estable)
            if meseta and np.mean(ult) >= 0.9 * mejor_nitidez:  # Si hay meseta cerca del máximo...
                break                   # ...el foco ya se estabilizó: termina el ciclo antes

    if mejor_frame is None:             # Si no se obtuvo ningún fotograma válido...
        _, mejor_frame = camara.read()  # ...toma uno de emergencia
        mejor_nitidez = calcular_nitidez_precisa(mejor_frame)   # ...y mide su nitidez
    return mejor_frame, mejor_nitidez   # Devuelve el mejor fotograma y su nitidez


# =====================================================================
# SECCIÓN 33: UTILIDAD - BORRAR FOTOS (TODAS O DE UNA FILA)
# =====================================================================
def borrar_fotos(carpeta, solo_fila=None):
    for nombre in os.listdir(carpeta):  # Recorre todos los archivos de la carpeta
        if solo_fila is None or nombre.endswith(f",{solo_fila}).jpg"):  # Si se piden todas, o el nombre termina en ",fila).jpg"
            try:                        # Intenta borrar
                os.remove(os.path.join(carpeta, nombre))    # Elimina el archivo
            except OSError:             # Si no se puede borrar...
                pass                    # ...se ignora


# =====================================================================
# SECCIÓN 34: BUCLE PRINCIPAL - UNA ITERACIÓN POR CADA MUESTRA
# =====================================================================
numero_muestra = 1                      # Contador de muestras (empieza en la #1)

while True:                             # Bucle infinito: se repite por cada muestra hasta que el usuario salga
    fecha_muestra = datetime.now().strftime(f"Muestra_{numero_muestra:02d}_%Y-%m-%d_%H-%M-%S")  # Nombre de carpeta: número + fecha y hora
    carpeta_fotos = os.path.join(carpeta_base, fecha_muestra)   # Ruta completa de la carpeta de esta muestra
    os.makedirs(carpeta_fotos, exist_ok=True)   # Crea la carpeta

    print(f"\n=======================================================")   # Encabezado informativo
    print(f" PREPARANDO MUESTRA #{numero_muestra}")
    print(f" Carpeta destino: {carpeta_fotos}")
    print(f"=======================================================")
    print("1. La cámara autoenfocará automáticamente la esquina inicial.")    # Instrucciones para el usuario
    print("2. Use a/s (X) y d/f (Y) si desea ajustar el encuadre inicial.")
    print("3. Presione ENTER para fijar el CERO y arrancar el barrido 10x10.")
    print("4. Presione 'x' o 'ESC' en cualquier momento para PARO DE EMERGENCIA.\n")

    # =================================================================
    # SECCIÓN 35: FASE 1 - ENFOQUE INICIAL Y CALIBRACIÓN DEL CERO
    # =================================================================
    camara.set(cv2.CAP_PROP_AUTOFOCUS, 1)   # Reactiva el autoenfoque (quedó bloqueado de la muestra anterior)
    forzar_ciclo_autoenfoque()              # Reinicia el autoenfoque
    nitidez_referencia = UMBRAL_MIN_ABSOLUTO    # Nitidez de referencia inicial (valor mínimo)
    frame_calibracion = None                # Foto de calibración (aún no hay)

    while True:                             # Bucle de vista previa hasta que el usuario presione ENTER
        ret, frame = camara.read()          # Lee un fotograma
        if not ret:                         # Si falló...
            continue                        # ...reintenta
        enfoque = calcular_nitidez_precisa(frame)   # Mide la nitidez actual
        vista_previa = frame.copy()         # Copia para dibujar encima
        cv2.putText(vista_previa, f"MUESTRA #{numero_muestra} | NITIDEZ: {enfoque:.0f} (Listo al dar ENTER)",
                    (15, 35), cv2.FONT_HERSHEY_SIMPLEX, 0.70, (0, 255, 0), 2)   # Muestra número de muestra y nitidez
        cv2.putText(vista_previa, "Mover: [A/S] X [D/F] Y | Re-enfocar: [R] | INICIAR AUTO: [ENTER] | Salir: [X]",
                    (15, 70), cv2.FONT_HERSHEY_SIMPLEX, 0.50, (255, 255, 255), 2)   # Muestra las teclas disponibles
        cv2.imshow('Analisis de Desplazamiento', vista_previa)  # Muestra la ventana
        tecla = leer_tecla_global(30)       # Lee el teclado

        if tecla in [ord('x'), ord('X'), 27]:   # 'x' o ESC...
            activar_paro_emergencia("Cancelado en preparación")     # ...paro de emergencia
        elif tecla in [13, 32]:             # ENTER o ESPACIO: fijar el cero y arrancar
            arduino.write(b'z')             # Le dice al Arduino que la posición actual es el origen (0,0)
            nitidez_referencia = max(enfoque, UMBRAL_MIN_ABSOLUTO)  # Guarda la nitidez actual como referencia
            frame_calibracion = frame.copy()    # Guarda la foto de calibración
            print(f"[CALIBRADO] Nitidez de referencia inicial: {nitidez_referencia:.1f}")
            time.sleep(0.2)                 # Pequeña pausa
            break                           # Sale de la vista previa
        elif tecla in [ord('a'), ord('s'), ord('d'), ord('f')]:     # Teclas de ajuste manual de la mesa
            arduino.write(bytes([tecla]))   # Envía la tecla al Arduino para mover la mesa
        elif tecla in [ord('r'), ord('R')]: # 'R': volver a enfocar
            forzar_ciclo_autoenfoque()      # Reinicia el autoenfoque

    # =================================================================
    # SECCIÓN 36: FASE 1.5 - PRE-ESCANEO DE LA MUESTRA
    # =================================================================
    mapa_global_muestra = pre_escanear_mapa_muestra(frame_calibracion)  # Recorre 9 puntos y registra el perfil de la muestra
    historial_nitidez = deque([mapa_global_muestra["nitidez_mediana"]], maxlen=8)   # Historial de las últimas 8 nitideces (empieza con la mediana del mapa)
    nitidez_referencia = float(np.median(historial_nitidez))    # La referencia es la mediana del historial

    # =================================================================
    # SECCIÓN 37: FASE 2 - BARRIDO SUPERVISADO 10x10
    # =================================================================
    reiniciar_muestra_actual = True     # Bandera: True para entrar al bucle (también sirve para reiniciar el barrido)

    while reiniciar_muestra_actual:     # Se repite si hay que reiniciar el barrido completo
        reiniciar_muestra_actual = False    # Se apaga la bandera; solo se reactiva si hace falta reiniciar
        print(f"--- INICIANDO BARRIDO 10x10 PARA MUESTRA #{numero_muestra} ---")
        frame_anterior = None           # Foto del cuadro anterior (para el panel)
        ancla_ref = mapa_global_muestra["foto_ancla"].copy()    # Foto de referencia del centro (ancla)
        tiles_desde_chequeo = 0         # Cuadros transcurridos desde el último chequeo de ancla
        reintentos_tile = {}            # Contador de reintentos por cuadro

        # --- Chequeo inicial en el centro: ¿la muestra se movió tras el pre-escaneo? ---
        mover_y_esperar(ANCLA_X, ANCLA_Y)   # Va al punto ancla
        esperar_escena_estable()            # Espera a que se asiente
        forzar_ciclo_autoenfoque()          # Reinicia el autoenfoque
        time.sleep(1.2)                     # Da tiempo a enfocar
        bloquear_enfoque()                  # Congela el enfoque
        esperar_escena_estable(min_s=0.3)   # Espera a que todo esté quieto
        ok_ini, r_ini, ult_ini = evaluar_frames(ancla_ref, n=6, pausa=0.05)     # Compara con la foto ancla del pre-escaneo
        if not ok_ini:                      # Si no coincide...
            esperar_escena_estable(min_s=0.8)   # ...espera más...
            ok_ini, r_ini, ult_ini = evaluar_frames(ancla_ref, n=6, pausa=0.05)     # ...y reintenta
        if not ok_ini:                      # Si sigue sin coincidir...
            if ult_ini is not None:         # ...guarda imágenes de diagnóstico
                guardar_debug("calibracion", ancla_ref, ult_ini)
            accion = gestionar_recuperacion(ancla_ref, ANCLA_X, ANCLA_Y,
                                            "Muestra cambió desde la calibración", r_ini)   # ...y pasa a recuperación guiada
            if accion == "REINICIAR":       # Si el usuario acepta la nueva posición...
                mover_y_esperar(0, 0)       # ...regresa al origen
                esperar_escena_estable()    # ...espera a que se asiente
                ret_n, f_n = camara.read()  # ...lee un fotograma nuevo
                if ret_n:                   # ...si se leyó bien...
                    frame_calibracion = f_n.copy()  # ...lo usa como nueva calibración
                mapa_global_muestra = pre_escanear_mapa_muestra(frame_calibracion)  # ...repite el pre-escaneo
                ancla_ref = mapa_global_muestra["foto_ancla"].copy()    # ...y actualiza la foto ancla
        else:                               # Si coincidió...
            print(f"[OK] Posición central ({ANCLA_X},{ANCLA_Y}) verificada. {describir(r_ini)}")

        # -------------------- Recorrido de filas (eje Y) --------------------
        y = 0                               # Empieza en la fila 0
        while y < filas and not reiniciar_muestra_actual:   # Recorre filas mientras no se pida reiniciar
            x = 0                           # Cada fila empieza en la columna 0
            # ------------------ Recorrido de columnas (eje X) ------------------
            while x < columnas and not reiniciar_muestra_actual:    # Recorre columnas mientras no se pida reiniciar
                mover_y_esperar(x, y)       # Mueve la mesa al cuadro (x, y)
                esperar_escena_estable()    # Vacía el búfer y espera a que la escena se asiente

                meta_nitidez = max(UMBRAL_MIN_ABSOLUTO * 0.6, nitidez_referencia * FACTOR_NITIDEZ_OBJETIVO)  # Calcula la nitidez que debe alcanzar este cuadro

                # 1) Intento rápido con el foco del cuadro anterior
                mejor_global_frame, mejor_global_nitidez = captura_rapida()     # Toma el fotograma más nítido sin autoenfoque
                ciclo = 0                   # Ciclos de autoenfoque usados (ninguno aún)

                # 2) Autoenfoque SOLO si hace falta
                while mejor_global_nitidez < meta_nitidez and ciclo < MAX_CICLOS_ENFOQUE:   # Mientras no alcance la meta y queden ciclos
                    ciclo += 1              # Cuenta un ciclo más
                    cand_frame, cand_nit = buscar_pico_enfoque_en_ciclo(
                        frame_anterior, x, y, ciclo, meta_nitidez)  # Ejecuta un ciclo de autoenfoque
                    if cand_nit > mejor_global_nitidez:     # Si este ciclo mejoró el resultado...
                        mejor_global_nitidez = cand_nit     # ...actualiza la mejor nitidez
                        mejor_global_frame = cand_frame.copy()  # ...y el mejor fotograma

                bloquear_enfoque()          # Congela el enfoque tras elegir el mejor fotograma
                if mejor_global_nitidez < meta_nitidez:     # Si no se alcanzó la meta...
                    print(f"[AVISO] Cuadro ({x},{y}): mejor nitidez {mejor_global_nitidez:.1f} < meta {meta_nitidez:.1f}; se acepta el mejor resultado.")

                # 3) Sospecha de ausencia -> confirmar con el ancla central
                if (ancla_ref is not None and tiles_desde_chequeo >= TILES_ENTRE_SOSPECHAS
                        and sospecha_ausencia(mejor_global_frame, mapa_global_muestra)):    # Si pasaron suficientes cuadros y la foto parece "sin muestra"
                    estado = supervisar_ancla(ancla_ref, f"Sospecha en cuadro ({x},{y})")  # Consulta el ancla central
                    tiles_desde_chequeo = 0     # Reinicia el contador de chequeo
                    if estado == "REINICIAR":   # El usuario aceptó nueva posición: reinicio total
                        borrar_fotos(carpeta_fotos)     # Borra todas las fotos
                        mover_y_esperar(0, 0)           # Regresa al origen
                        esperar_escena_estable()        # Espera a que se asiente
                        ret_n, f_n = camara.read()      # Lee un fotograma nuevo
                        if ret_n:                       # Si se leyó bien...
                            frame_calibracion = f_n.copy()  # ...lo usa como nueva calibración
                        mapa_global_muestra = pre_escanear_mapa_muestra(frame_calibracion)  # Repite el pre-escaneo
                        reiniciar_muestra_actual = True # Activa la bandera de reinicio
                        break                           # Sale del bucle de columnas
                    if estado == "CONTINUAR":   # La muestra estuvo alterada: se repite la fila
                        print(f"[REPETIR] Se repite la fila {y} desde x=0.")
                        borrar_fotos(carpeta_fotos, solo_fila=y)    # Borra las fotos de esta fila
                        x = 0                   # Vuelve a la primera columna
                    continue                    # Retoma el bucle (reintenta el cuadro o la fila)

                if frame_anterior is None:      # Si es el primer cuadro...
                    frame_anterior = mejor_global_frame.copy()  # ...usa esta foto como "anterior" para el panel

                nombre_archivo = f"Foto({x},{y}).jpg"   # Nombre del archivo con las coordenadas
                ruta_completa = os.path.join(carpeta_fotos, nombre_archivo)     # Ruta completa del archivo
                cv2.imwrite(ruta_completa, mejor_global_frame)  # Guarda la foto en disco

                # 4) Verificar con fotogramas frescos (foco bloqueado, doble ronda)
                estable, r_est = verificar_estabilidad(mejor_global_frame, mapa_global_muestra, f"({x},{y})")   # Comprueba que la foto coincide con lo que ve la cámara ahora
                if not estable:                 # Si hay desacuerdo...
                    n_ret = reintentos_tile.get((x, y), 0) + 1  # Suma un reintento para este cuadro
                    reintentos_tile[(x, y)] = n_ret             # Lo registra
                    try:                        # Intenta borrar la foto dudosa
                        os.remove(ruta_completa)
                    except OSError:             # Si no se puede...
                        pass                    # ...se ignora

                    if n_ret > MAX_REINTENTOS_CUADRO:   # Si ya se reintentó demasiado...
                        # Desacuerdo persistente: pedir intervención del usuario
                        accion = gestionar_recuperacion(mejor_global_frame, x, y,
                                                        f"Cuadro ({x},{y}) inestable tras {MAX_REINTENTOS_CUADRO} reintentos", r_est)  # Recuperación guiada
                        if accion == "REINICIAR":       # Si el usuario acepta nueva posición...
                            borrar_fotos(carpeta_fotos) # ...borra todo
                            mover_y_esperar(0, 0)       # ...regresa al origen
                            esperar_escena_estable()    # ...espera a que se asiente
                            ret_n, f_n = camara.read()  # ...lee un fotograma nuevo
                            if ret_n:                   # ...si se leyó bien...
                                frame_calibracion = f_n.copy()  # ...lo usa como nueva calibración
                            mapa_global_muestra = pre_escanear_mapa_muestra(frame_calibracion)  # ...repite el pre-escaneo
                            reiniciar_muestra_actual = True     # ...activa el reinicio
                            break                       # ...sale del bucle de columnas
                        reintentos_tile[(x, y)] = 0     # Si continúa, reinicia el contador de este cuadro
                        continue                        # Reintenta el cuadro

                    # Primero se descarta que la muestra se haya movido: consultar el ancla central
                    if ancla_ref is not None and not (x == ANCLA_X and y == ANCLA_Y):   # Si hay ancla y este cuadro no es el ancla
                        print(f"[REINTENTO {n_ret}] Desacuerdo en ({x},{y}): {describir(r_est)}. Consultando ancla central...")
                        estado = supervisar_ancla(ancla_ref, f"Desacuerdo en cuadro ({x},{y})")     # Consulta el ancla
                        tiles_desde_chequeo = 0     # Reinicia el contador de chequeo
                        if estado == "REINICIAR":   # Reinicio total solicitado
                            borrar_fotos(carpeta_fotos)     # Borra todas las fotos
                            mover_y_esperar(0, 0)           # Regresa al origen
                            esperar_escena_estable()        # Espera a que se asiente
                            ret_n, f_n = camara.read()      # Lee un fotograma nuevo
                            if ret_n:                       # Si se leyó bien...
                                frame_calibracion = f_n.copy()  # ...nueva calibración
                            mapa_global_muestra = pre_escanear_mapa_muestra(frame_calibracion)  # Repite el pre-escaneo
                            reiniciar_muestra_actual = True # Activa el reinicio
                            break                           # Sale del bucle de columnas
                        if estado == "CONTINUAR":   # La muestra estuvo alterada: se repite la fila
                            print(f"[REPETIR] Se repite la fila {y} desde x=0.")
                            borrar_fotos(carpeta_fotos, solo_fila=y)    # Borra las fotos de la fila
                            x = 0                   # Vuelve a la primera columna
                        # estado == "OK": la muestra NO se movió; era un fotograma atrasado -> retomar el cuadro
                    else:                           # Si no hay ancla disponible o este cuadro es el ancla...
                        print(f"[REINTENTO {n_ret}] Desacuerdo en ({x},{y}); se retoma el cuadro.")
                    continue                        # Retoma el cuadro (no avanza x)

                if x == ANCLA_X and y == ANCLA_Y:   # Si este es el cuadro del centro...
                    ancla_ref = mejor_global_frame.copy()   # ...actualiza la foto ancla con esta imagen enfocada

                reintentos_tile.pop((x, y), None)   # Cuadro exitoso: borra su contador de reintentos
                historial_nitidez.append(mejor_global_nitidez)  # Agrega su nitidez al historial
                nitidez_referencia = float(np.median(historial_nitidez))    # Recalcula la referencia (mediana)
                print(f"[OK] {fecha_muestra}/{nombre_archivo} | Nitidez: {mejor_global_nitidez:.1f} (Ciclos AF: {ciclo})")  # Informa el resultado

                dashboard = generar_dashboard(
                    frame_anterior, mejor_global_frame, x, y, mejor_global_nitidez,
                    f"MUESTRA #{numero_muestra} - GUARDADA ({mejor_global_nitidez:.0f})")   # Genera el panel visual
                cv2.imshow('Analisis de Desplazamiento', dashboard)     # Lo muestra
                cv2.waitKey(30)             # Pequeña pausa para refrescar la ventana

                frame_anterior = mejor_global_frame.copy()  # Esta foto será la "anterior" del siguiente cuadro
                tiles_desde_chequeo += 1    # Suma un cuadro al contador de chequeo
                x += 1                      # Avanza a la siguiente columna

            if reiniciar_muestra_actual:    # Si se pidió reinicio dentro del bucle de columnas...
                break                       # ...sale también del bucle de filas

            # --- ANCLA CENTRAL al final de cada fila ---
            estado = supervisar_ancla(ancla_ref, f"Fin de fila {y}")    # Verifica que la muestra siga en su sitio
            tiles_desde_chequeo = 0         # Reinicia el contador de chequeo
            if estado == "REINICIAR":       # Reinicio total solicitado
                borrar_fotos(carpeta_fotos) # Borra todas las fotos
                mover_y_esperar(0, 0)       # Regresa al origen
                esperar_escena_estable()    # Espera a que se asiente
                ret_n, f_n = camara.read()  # Lee un fotograma nuevo
                if ret_n:                   # Si se leyó bien...
                    frame_calibracion = f_n.copy()  # ...nueva calibración
                mapa_global_muestra = pre_escanear_mapa_muestra(frame_calibracion)  # Repite el pre-escaneo
                reiniciar_muestra_actual = True     # Activa el reinicio
                break                       # Sale del bucle de filas
            elif estado == "CONTINUAR":     # La muestra se alteró durante la fila
                print(f"[REPETIR] La muestra se alteró durante la fila {y}. Se repite esa fila.")
                borrar_fotos(carpeta_fotos, solo_fila=y)    # Borra las fotos de esa fila
                continue                    # Repite la misma fila (sin avanzar y)
            y += 1                          # Todo bien: avanza a la siguiente fila

    # =================================================================
    # SECCIÓN 38: FINAL DE LA MUESTRA
    # =================================================================
    print(f"\n--- MUESTRA #{numero_muestra} COMPLETADA (100 fotos en '{carpeta_fotos}') ---")  # Informa que terminó
    print("Regresando mesa al origen (0,0)...")
    mover_y_esperar(0, 0)               # Regresa la mesa al origen
    arduino.write(b'o')                 # Le dice al Arduino que apague las bobinas del motor

    # =================================================================
    # SECCIÓN 39: FASE 3 - ESPERA PARA NUEVA MUESTRA O SALIR
    # =================================================================
    print("\nCambie el portaobjetos si desea escanear otra muestra.")   # Instrucciones al usuario
    print("Presione [N] o [ENTER] para nueva muestra, o [X]/[ESC] para salir.")

    iniciar_otra = False                # Bandera: ¿el usuario quiere otra muestra?
    while True:                         # Bucle de espera
        ret, frame = camara.read()      # Lee un fotograma
        if ret:                         # Si se leyó bien...
            pantalla_fin = frame.copy() # ...copia para dibujar encima
            cv2.putText(pantalla_fin, f"MUESTRA #{numero_muestra} FINALIZADA (100 FOTOS GUARDADAS)",
                        (15, 35), cv2.FONT_HERSHEY_SIMPLEX, 0.68, (0, 255, 0), 2)   # Mensaje de finalización
            cv2.putText(pantalla_fin, "Nueva muestra: [N] o [ENTER] | Salir: [X] o [ESC]",
                        (15, 70), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 2)   # Opciones disponibles
            cv2.imshow('Analisis de Desplazamiento', pantalla_fin)  # Muestra la ventana

        tecla_fin = leer_tecla_global(50)   # Lee el teclado
        if tecla_fin in [ord('n'), ord('N'), 13, 32]:   # 'N', ENTER o ESPACIO: nueva muestra
            numero_muestra += 1         # Aumenta el número de muestra
            iniciar_otra = True         # Marca que se quiere otra muestra
            break                       # Sale de la espera
        elif tecla_fin in [ord('x'), ord('X'), ord('q'), ord('Q'), 27]:     # 'x', 'q' o ESC: salir
            break                       # Sale de la espera

    if not iniciar_otra:                # Si no se quiere otra muestra...
        break                           # ...sale del bucle principal

# =====================================================================
# SECCIÓN 40: CIERRE ORDENADO DEL PROGRAMA
# =====================================================================
camara.release()                        # Libera la cámara
cv2.destroyAllWindows()                 # Cierra todas las ventanas de OpenCV
arduino.close()                         # Cierra el puerto serie del Arduino
print("Proceso finalizado correctamente.")  # Mensaje final

camara.release()
cv2.destroyAllWindows()
arduino.close()
