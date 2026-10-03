# ===== Monitor en tiempo real (UNO Q -> navegador de la PC) =====
# Uso:
#   python3 monitor.py                          -> reproduce las fotos de ./fotos (simulación)
#   python3 monitor.py http://IP-CEL:8080/shot.jpg   -> celular con app IP Webcam
#   python3 monitor.py 0                        -> cámara USB
# Luego abrir en la PC:  http://192.168.100.81:8000
import sys, os, glob, time, json, threading, urllib.request
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
import cv2
import numpy as np

ANCHO, UMBRAL_PIXEL, UMBRAL_IGUAL = 640, 25, 5.0
PANEL_W, PUERTO, PERIODO = 320, 8000, 1.0   # PERIODO: s entre capturas
cv2.setNumThreads(4)

# ---------------- Fuente de imágenes ----------------
fuente = sys.argv[1] if len(sys.argv) > 1 else "fotos"

def generador_fotos():
    rutas = sorted(glob.glob("fotos/quieta/*.jpg")) + sorted(glob.glob("fotos/movida/*.jpg"))
    if not rutas:
        raise SystemExit("No hay fotos en ./fotos/quieta ni ./fotos/movida")
    while True:
        for r in rutas:
            yield cv2.imread(r)

def generador_url(url):
    while True:
        try:
            data = urllib.request.urlopen(url, timeout=3).read()
            yield cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
        except Exception as e:
            print("Error leyendo celular:", e); time.sleep(1)

def generador_cam(idx):
    cam = cv2.VideoCapture(idx)
    while True:
        for _ in range(3): cam.grab()
        ok, f = cam.read()
        if ok: yield f

if fuente == "fotos":            frames = generador_fotos()
elif fuente.startswith("http"):  frames = generador_url(fuente)
else:                            frames = generador_cam(int(fuente))

# ---------------- Procesamiento ----------------
def gris(img):
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    h, w = g.shape
    return cv2.resize(g, (ANCHO, int(h * ANCHO / w)), interpolation=cv2.INTER_AREA)

def panel(img, titulo, color=(255, 255, 255)):
    h, w = img.shape[:2]
    p = cv2.resize(img, (PANEL_W, int(h * PANEL_W / w)))
    if p.ndim == 2: p = cv2.cvtColor(p, cv2.COLOR_GRAY2BGR)
    cv2.rectangle(p, (0, 0), (PANEL_W, 26), (0, 0, 0), -1)
    cv2.putText(p, titulo, (6, 19), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1, cv2.LINE_AA)
    return p

def procesar(ref, act):
    t0 = time.perf_counter()
    ga, gb = cv2.GaussianBlur(ref, (5, 5), 0), cv2.GaussianBlur(act, (5, 5), 0)
    mask = cv2.absdiff(ga, gb) > UMBRAL_PIXEL
    dif = 100.0 * np.count_nonzero(mask) / mask.size
    h, w = ref.shape
    win = cv2.createHanningWindow((w, h), cv2.CV_32F)
    (dx, dy), resp = cv2.phaseCorrelate(ref.astype(np.float32), act.astype(np.float32), win)
    t_ms = (time.perf_counter() - t0) * 1000

    # Superficie de correlación (solo para visualizar)
    Fa = np.fft.fft2(ref.astype(np.float32) * win); Fb = np.fft.fft2(act.astype(np.float32) * win)
    R = Fb * np.conj(Fa); R /= np.abs(R) + 1e-9
    c = np.abs(np.fft.fftshift(np.fft.ifft2(R)))
    r = 60; cy, cx = h // 2, w // 2
    zona = cv2.normalize(c[cy - r:cy + r, cx - r:cx + r], None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8)
    L = min(h, w)
    cuad = cv2.applyColorMap(cv2.resize(zona, (L, L), interpolation=cv2.INTER_NEAREST), cv2.COLORMAP_JET)
    s = L / (2 * r)
    cv2.drawMarker(cuad, (L // 2, L // 2), (255, 255, 255), cv2.MARKER_CROSS, 30, 2)
    cv2.circle(cuad, (int(L / 2 + dx * s), int(L / 2 + dy * s)), 18, (255, 255, 255), 3)
    calor = np.zeros((h, w, 3), np.uint8)
    calor[(h - L) // 2:(h - L) // 2 + L, (w - L) // 2:(w - L) // 2 + L] = cuad

    mapa = cv2.cvtColor(act, cv2.COLOR_GRAY2BGR) // 3; mapa[mask] = (0, 0, 255)
    img_act = cv2.cvtColor(act, cv2.COLOR_GRAY2BGR)
    c0 = (w // 2, h // 2); k = 4 if max(abs(dx), abs(dy)) < 40 else 1
    cv2.arrowedLine(img_act, c0, (int(c0[0] + dx * k), int(c0[1] + dy * k)), (0, 255, 0), 6, tipLength=0.3)

    igual = dif < UMBRAL_IGUAL
    estado, col = ("IGUAL", (0, 200, 255)) if igual else ("DISTINTA", (0, 255, 0))
    fila = cv2.hconcat([panel(ref, "1. Referencia"),
                        panel(img_act, f"2. Actual d=({dx:.1f},{dy:.1f})", (0, 255, 0)),
                        panel(mapa, f"3. Dif {dif:.1f}% -> {estado}", col),
                        panel(calor, f"4. Correlacion resp={resp:.2f}")])
    return fila, dict(dif=round(dif, 2), dx=round(dx, 1), dy=round(dy, 1),
                      resp=round(resp, 2), estado=estado, ms=round(t_ms))

# ---------------- Estado compartido ----------------
jpeg_actual = b""
historial, contador = [], {"IGUAL": 0, "DISTINTA": 0}
lock = threading.Lock()

def bucle():
    global jpeg_actual
    ref = gris(next(frames)); n = 0
    while True:
        act = gris(next(frames))
        if act.shape != ref.shape: act = cv2.resize(act, (ref.shape[1], ref.shape[0]))
        fila, info = procesar(ref, act)
        n += 1; info["n"] = n; info["hora"] = time.strftime("%H:%M:%S")
        ok, buf = cv2.imencode(".jpg", fila, [cv2.IMWRITE_JPEG_QUALITY, 80])
        with lock:
            jpeg_actual = buf.tobytes()
            contador[info["estado"]] += 1
            historial.insert(0, info); del historial[50:]
        print(f"#{n} {info['estado']:8s} dif={info['dif']:5.1f}% d=({info['dx']},{info['dy']}) {info['ms']} ms")
        if info["estado"] == "DISTINTA":
            ref = act           # imagen nueva aceptada -> pasa a ser la referencia
        time.sleep(PERIODO)

# ---------------- Servidor web ----------------
HTML = """<!doctype html><html><head><meta charset="utf-8"><title>Monitor UNO Q</title>
<style>body{background:#111;color:#eee;font-family:sans-serif;margin:16px}
img{max-width:100%;border:1px solid #333}.c{display:flex;gap:24px;margin:10px 0;font-size:20px}
.IGUAL{color:#fc3}.DISTINTA{color:#4f4}table{border-collapse:collapse;font-size:14px}
td,th{padding:4px 10px;border-bottom:1px solid #333;text-align:right}</style></head><body>
<h2>Monitor de procesamiento - Arduino UNO Q</h2>
<img src="/stream">
<div class="c"><span>Comparaciones: <b id="n">0</b></span>
<span class="DISTINTA">DISTINTA: <b id="d">0</b></span><span class="IGUAL">IGUAL: <b id="i">0</b></span></div>
<table><thead><tr><th>#</th><th>Hora</th><th>Estado</th><th>Dif %</th><th>dx</th><th>dy</th><th>resp</th><th>ms</th></tr></thead>
<tbody id="t"></tbody></table>
<script>
async function act(){try{const r=await fetch('/estado');const s=await r.json();
n.textContent=s.contador.IGUAL+s.contador.DISTINTA;d.textContent=s.contador.DISTINTA;i.textContent=s.contador.IGUAL;
t.innerHTML=s.historial.map(h=>`<tr><td>${h.n}</td><td>${h.hora}</td><td class="${h.estado}">${h.estado}</td><td>${h.dif}</td><td>${h.dx}</td><td>${h.dy}</td><td>${h.resp}</td><td>${h.ms}</td></tr>`).join('');}catch(e){}}
setInterval(act,500);</script></body></html>"""

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        if self.path == "/":
            self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers(); self.wfile.write(HTML.encode())
        elif self.path == "/estado":
            with lock: data = json.dumps({"contador": contador, "historial": historial})
            self.send_response(200); self.send_header("Content-Type", "application/json")
            self.end_headers(); self.wfile.write(data.encode())
        elif self.path == "/stream":
            self.send_response(200)
            self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=frame")
            self.end_headers()
            try:
                while True:
                    with lock: j = jpeg_actual
                    if j:
                        self.wfile.write(b"--frame\r\nContent-Type: image/jpeg\r\n\r\n" + j + b"\r\n")
                    time.sleep(0.3)
            except (BrokenPipeError, ConnectionResetError):
                pass
        else:
            self.send_response(404); self.end_headers()

threading.Thread(target=bucle, daemon=True).start()
print(f"Fuente: {fuente}\nAbrir en la PC:  http://<ip-de-la-placa>:{PUERTO}\n(Ctrl+C para detener)")
ThreadingHTTPServer(("0.0.0.0", PUERTO), Handler).serve_forever()
