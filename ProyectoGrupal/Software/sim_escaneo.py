"""
Simulador de la mesa X-Y (NEMA 17 + A4988 a 1/16) y de la cámara.

Sirve para probar el software de escaneo (Software/laptop_r3/escaner.py) sin
hardware: se usa el mismo escaner.py de la mesa real y solo se cambian la mesa
y la cámara por unas virtuales. La mesa virtual tiene juego mecánico y pierde
pasos de vez en cuando, y la cámara virtual tiene ruido y está girada 2°, para
que el lazo cerrado tenga algo que corregir.

Uso (desde la carpeta ProyectoGrupal):
    python pruebas/software/sim_escaneo.py  # lazo cerrado con el PD
    python pruebas/software/sim_escaneo.py --sin-control # lazo abierto (Config.SIN_CONTROL)

Resultados: fotos, registro.csv, metadata.json y mosaico.png en ./out/ o
./out_sin_control/ (no subirlos al repositorio).
Requiere: pip install numpy opencv-python
"""
import os
import sys
import time

import cv2
import numpy as np

# ______________________________________________________________________________
# Ubicar escaner.py. En el repositorio hay dos carpetas: Software/ (versión
# actual: NEMA 17, 10x10, SIN_CONTROL) y software/ (versión vieja del 28BYJ-48).
# Se usa la primera que tenga la versión actual.
# ______________________________________________________________________________
RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
for carpeta in ("Software", "software"):
    ruta = os.path.join(RAIZ, carpeta, "laptop_r3")
    archivo = os.path.join(ruta, "escaner.py")
    if os.path.exists(archivo) and "SIN_CONTROL" in open(archivo, encoding="utf-8").read():
        sys.path.insert(0, ruta)
        break
else:
    sys.exit("No se encontró la versión actual de escaner.py (con SIN_CONTROL) en "
             "Software/laptop_r3/ ni en software/laptop_r3/.")

from escaner import Config, escanear

# ______________________________________________________________________________
# Parámetros de la simulación
# ___________________________________________________________________________________
MMPP = Config.MM_POR_PASO  # mm por micropaso, el mismo de escaner.py: 8/3200 = 2.5 um
UM_PX = 20.0             # escala de la cámara virtual: 20 um por píxel
JUEGO_MM = 0.02          # juego mecánico (backlash) de la tuerca T8: 20 um
CADA_N_PIERDE = 37       # cada 37 movimientos se pierde el 20 % de los pasos
FRACCION_PERDIDA = 0.8   # el movimiento afectado solo avanza el 80 %
ANG = np.deg2rad(2.0)    # la cámara está girada 2° respecto a los ejes de la mesa
CENTRO_MM = 46.0         # punto de la muestra que queda al centro al iniciar
RUIDO = 3                # desviación estándar del ruido de la cámara (niveles de gris)

rng = np.random.default_rng(0)   # semilla fija: cada corrida da el mismo resultado

# Muestra virtual: textura aleatoria suavizada de 110 x 110 mm (la correlación
# de fase necesita textura para medir el desplazamiento).
S = int(110e3 / UM_PX)
base = (rng.random((S // 8, S // 8)) * 255).astype(np.uint8)
tex = cv2.resize(base, (S, S), interpolation=cv2.INTER_CUBIC)
tex = cv2.GaussianBlur(tex, (0, 0), 2)
tex = cv2.cvtColor(tex, cv2.COLOR_GRAY2BGR)


class MesaSim:
    """Mesa X-Y virtual. Misma interfaz que la mesa real de escaner.py:
    home(), mover(nx, ny) y absoluto(x, y), en micropasos."""

    def __init__(self):
        self.motor = np.array([0.0, 0.0])      # posición que cree el motor (mm)
        self.pos_real = np.array([0.0, 0.0])   # posición real del carro (mm)
        self.nmov = 0

    def _aplicar_juego(self):
        # El carro solo se mueve cuando el motor ya recorrió la holgura.
        for i in range(2):
            d = self.motor[i] - self.pos_real[i]
            if d > JUEGO_MM / 2:
                self.pos_real[i] = self.motor[i] - JUEGO_MM / 2
            elif d < -JUEGO_MM / 2:
                self.pos_real[i] = self.motor[i] + JUEGO_MM / 2

    def home(self):
        self.motor[:] = 1.0
        self.pos_real[:] = 1.0

    def mover(self, nx, ny):
        self.nmov += 1
        d = np.array([nx, ny]) * MMPP
        if self.nmov % CADA_N_PIERDE == 0:     # pasos perdidos de vez en cuando
            d *= FRACCION_PERDIDA
        self.motor += d
        self._aplicar_juego()

    def absoluto(self, x, y):
        self.motor = np.array([x, y]) * MMPP
        self._aplicar_juego()

    def parar(self):
        pass


mesa = MesaSim()


class CamSim:
    """Cámara virtual: recorta de la muestra lo que se vería en la posición real."""

    def foto(self):
        x, y = mesa.pos_real
        # La escena se corre al revés que la mesa; cámara girada ANG y eje Y invertido.
        cx = S / 2 + (-(x - CENTRO_MM) * np.cos(ANG) + (y - CENTRO_MM) * np.sin(ANG)) * 1000 / UM_PX
        cy = S / 2 + ((x - CENTRO_MM) * np.sin(ANG) + (y - CENTRO_MM) * np.cos(ANG)) * 1000 / UM_PX
        M = np.float32([[1, 0, -(cx - 320)], [0, 1, -(cy - 240)]])
        f = cv2.warpAffine(tex, M, (640, 480), flags=cv2.INTER_LINEAR)
        f = np.clip(f.astype(np.int16) + rng.normal(0, RUIDO, f.shape), 0, 255).astype(np.uint8)
        return f, cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)

    def cerrar(self):
        pass


# ________________________________________________________________________________
# Configuración y ejecución
# _________________________________________________________________________________
# Se usan los valores de Config tal como están en escaner.py (8/3200 mm por
# paso, saturación 0.2 mm, cuadrícula 10 x 10, área 17 x 10 mm). Solo se
# cambia lo propio de la simulación:
SIN_CONTROL = "--sin-control" in sys.argv
Config.SIN_CONTROL = SIN_CONTROL  # lazo abierto: lo implementa escaner.posicionar()
Config.ASENTAR_S = 0              # sin esperas: la mesa virtual no vibra
Config.CARPETA = "out_sin_control" if SIN_CONTROL else "out"

t = time.time()
mosaico = escanear(mesa, CamSim(), Config)
print("Modo:", "SIN control (lazo abierto)" if SIN_CONTROL else "CON control (PD)")
print(f"Tiempo de simulación {time.time() - t:.1f} s, movimientos {mesa.nmov}, mosaico {mosaico.shape}")
print("Posición real final (mm):", np.round(mesa.pos_real, 4))
print("Posición que cree el motor (mm):", np.round(mesa.motor, 4))
