"""
Mesa X-Y con Arduino UNO R3 - programa de la laptop.

Uso:
    pip install -r requirements.txt
    python escanear_R3.py --puerto COM5           (Windows)
    python escanear_R3.py --puerto /dev/ttyACM0   (Linux)
Opciones:  --cam 1   --nx 5 --ny 5   --paso 9   --kp 0.25   --manual
"""
import argparse, os, sys, time
import serial
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "escaner"))
from escaner import Config, Camara, escanear


class MesaSerial:
    """Habla con el sketch mesa_xy_R3.ino por USB."""
    def __init__(self, puerto, baud=115200):
        self.s = serial.Serial(puerto, baud, timeout=0.2)
        time.sleep(2.0)                      # el R3 se reinicia al abrir el puerto
        self._esperar("LISTO", 5)

    def _orden(self, txt, espera="OK", timeout=30):
        self.s.reset_input_buffer()
        self.s.write((txt + "\n").encode())
        return self._esperar(espera, timeout)

    def _esperar(self, prefijo, timeout):
        t0 = time.time()
        while time.time() - t0 < timeout:
            l = self.s.readline().decode(errors="ignore").strip()
            if not l:
                continue
            if l.startswith("ERR"):
                raise RuntimeError("Arduino: " + l)
            if l.startswith("WARN"):
                print("  Arduino:", l)
            if l.startswith(prefijo):
                return l
        raise TimeoutError(f"Arduino no respondió '{prefijo}' en {timeout} s")

    def home(self):
        self._orden("H", "OK H", timeout=120)

    def mover(self, nx, ny):
        pasos = max(abs(nx), abs(ny))
        self._orden(f"M {nx} {ny}", "OK", timeout=5 + pasos / 300)

    def absoluto(self, x, y):
        self._orden(f"A {x} {y}", "OK", timeout=120)

    def posicion(self):
        _, x, y, h = self._orden("P", "POS").split()
        return int(x), int(y), h == "1"

    def parar(self):
        self._orden("S", "OK S")


def manual(mesa, cam):
    """Modo manual para probar: w/a/s/d mueven 1 mm, q sale."""
    import cv2
    print("Modo manual: w/a/s/d = mover 1 mm, h = homing, q = salir")
    mesa.home()
    while True:
        color, _ = cam.foto()
        cv2.imshow("camara", color)
        k = cv2.waitKey(30) & 0xFF
        mov = {ord('d'): (512, 0), ord('a'): (-512, 0), ord('w'): (0, 512), ord('s'): (0, -512)}
        if k in mov:
            mesa.mover(*mov[k]); print(mesa.posicion())
        elif k == ord('h'):
            mesa.home()
        elif k == ord('q'):
            break
    cv2.destroyAllWindows()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--puerto", required=True)
    ap.add_argument("--cam", type=int, default=0)
    ap.add_argument("--nx", type=int, default=5)
    ap.add_argument("--ny", type=int, default=5)
    ap.add_argument("--paso", type=float, default=None, help="mm entre fotos (por defecto: según el campo)")
    ap.add_argument("--kp", type=float, default=8/27)
    ap.add_argument("--kd", type=float, default=1/27, help="0 = control P de la Evaluación 1")
    ap.add_argument("--manual", action="store_true")
    a = ap.parse_args()

    Config.CAM_ID, Config.NX, Config.NY, Config.PASO_MM, Config.KP, Config.KD = a.cam, a.nx, a.ny, a.paso, a.kp, a.kd
    if not 0 < Config.KP < 1:
        raise SystemExit("Kp debe estar entre 0 y 1 (fuera de ese rango el lazo es inestable)")
    mesa = MesaSerial(a.puerto)
    cam = Camara(Config)
    try:
        if a.manual:
            manual(mesa, cam)
        else:
            escanear(mesa, cam, Config, calibracion="calibracion.json")
    finally:
        mesa.parar()
        cam.cerrar()
