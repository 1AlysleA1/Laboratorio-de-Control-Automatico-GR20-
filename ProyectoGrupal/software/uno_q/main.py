"""
Mesa X-Y con Arduino UNO Q - lado Linux (carpeta python/ de App Lab).

La webcam va conectada al UNO Q (por el hub USB-C). Aquí corre la visión
y el lazo cerrado; los motores los mueve el sketch del MCU por el Bridge.
El barrido se hace una vez al arrancar la app; las fotos, registro.csv y
mosaico.png quedan en la carpeta "escaneo" de la app.
"""
import time
from arduino.app_utils import App, Bridge
from escaner import Config, Camara, escanear

# ---- ajustes rápidos ----
Config.CAM_ID   = 0
Config.NX       = 5
Config.NY       = 5
Config.PASO_MM  = None      # None = según el campo medido en la calibración
Config.KP       = 8 / 27    # PD de la Evaluación 2 (polo triple en z = 1/3)
Config.KD       = 1 / 27    # 0 -> control P
Config.CARPETA  = "escaneo"


class MesaBridge:
    """Llama a las funciones que el sketch publica con Bridge.provide_safe."""
    def _esperar(self, timeout):
        t0 = time.time()
        while time.time() - t0 < timeout:
            x, y, ocupado, homed, error = Bridge.call("estado").split(",", 4)
            if ocupado == "0":
                if error and error != "limite":
                    raise RuntimeError("MCU: " + error)
                return int(x), int(y), homed == "1"
            time.sleep(0.01)
        raise TimeoutError("La mesa no terminó el movimiento")

    def home(self):
        Bridge.call("home")
        self._esperar(120)

    def mover(self, nx, ny):
        if not Bridge.call("mover", int(nx), int(ny)):
            raise RuntimeError("MCU rechazó el movimiento (¿falta el homing?)")
        self._esperar(5 + max(abs(nx), abs(ny)) / 300)

    def absoluto(self, x, y):
        if not Bridge.call("absoluto", int(x), int(y)):
            raise RuntimeError("MCU rechazó el movimiento (¿falta el homing?)")
        self._esperar(120)

    def parar(self):
        Bridge.call("parar")


hecho = False

def loop():
    global hecho
    if hecho:
        time.sleep(1)
        return
    hecho = True
    mesa = MesaBridge()
    cam = Camara(Config)
    try:
        escanear(mesa, cam, Config, calibracion="calibracion.json")
    except Exception as e:
        print("ERROR:", e)
    finally:
        mesa.parar()
        cam.cerrar()


App.run(user_loop=loop)
