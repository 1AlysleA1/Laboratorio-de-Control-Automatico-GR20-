import sys, numpy as np, cv2, time
import os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "software", "escaner"))
import escaner
from escaner import Config, escanear
UM_PX = 20.0; MMPP = 8/4096
rng = np.random.default_rng(0)
# muestra virtual: textura de 110 x 110 mm
S = int(110e3/UM_PX)
base = (rng.random((S//8, S//8))*255).astype(np.uint8)
tex = cv2.resize(base, (S, S), interpolation=cv2.INTER_CUBIC)
tex = cv2.GaussianBlur(tex, (0,0), 2)
tex = cv2.cvtColor(tex, cv2.COLOR_GRAY2BGR)
ANG = np.deg2rad(2.0)
class MesaSim:
    def __init__(s): s.motor = np.array([0.0, 0.0]); s.pos_real = np.array([0.0,0.0]); s.juego = 0.02; s.nmov=0
    def _aplicar(s):
        for i in range(2):  # holgura
            d = s.motor[i] - s.pos_real[i]
            if d > s.juego/2: s.pos_real[i] = s.motor[i]-s.juego/2
            elif d < -s.juego/2: s.pos_real[i] = s.motor[i]+s.juego/2
    def home(s): s.motor[:] = 1.0; s.pos_real[:] = 1.0
    def mover(s, nx, ny):
        s.nmov += 1
        d = np.array([nx, ny])*MMPP
        if s.nmov % 37 == 0: d *= 0.8   # pasos perdidos de vez en cuando
        s.motor += d; s._aplicar()
    def absoluto(s, x, y): s.motor = np.array([x, y])*MMPP; s._aplicar()
    def parar(s): pass
mesa = MesaSim()
class CamSim:
    def foto(s):
        x, y = mesa.pos_real  # mm; la cámara ve el punto (x,y) de la muestra en el centro
        # la escena se corre al revés que la mesa; cámara girada 2° y eje Y invertido
        cx = S/2 + (-(x-46)*np.cos(ANG) + (y-46)*np.sin(ANG))*1000/UM_PX
        cy = S/2 + ((x-46)*np.sin(ANG) + (y-46)*np.cos(ANG))*1000/UM_PX
        M = np.float32([[1,0,-(cx-320)],[0,1,-(cy-240)]])
        f = cv2.warpAffine(tex, M, (640,480), flags=cv2.INTER_LINEAR)
        f = np.clip(f.astype(np.int16) + rng.normal(0,3,f.shape), 0, 255).astype(np.uint8)
        return f, cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)
    def cerrar(s): pass
Config.CARPETA = "out"; Config.ASENTAR_S = 0
t=time.time(); m = escanear(mesa, CamSim(), Config); print("tiempo sim", time.time()-t, "movimientos", mesa.nmov, "mosaico", m.shape)
print("posicion real final", mesa.pos_real)
