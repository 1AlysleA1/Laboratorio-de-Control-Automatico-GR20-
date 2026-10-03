# ===== Visualización del procesamiento =====
# Genera una imagen por comparación con 4 paneles:
#   1) Foto anterior  2) Foto actual + flecha de desplazamiento
#   3) Mapa de diferencias (rojo = píxeles cambiados)  4) Superficie de correlación de fase
# Correr:  python3 visualizar.py   -> resultados_visual/
import os, glob
import cv2
import numpy as np

ANCHO, UMBRAL_PIXEL, UMBRAL_IGUAL = 640, 25, 5.0
PANEL_W = 320                      # ancho de cada panel en la imagen final
OUT = "resultados_visual"
os.makedirs(OUT, exist_ok=True)

def cargar(carpeta):
    imgs = []
    for r in sorted(glob.glob(os.path.join(carpeta, "*.jp*g")) + glob.glob(os.path.join(carpeta, "*.png"))):
        g = cv2.imread(r, cv2.IMREAD_GRAYSCALE)
        h, w = g.shape
        imgs.append((os.path.splitext(os.path.basename(r))[0],
                     cv2.resize(g, (ANCHO, int(h * ANCHO / w)), interpolation=cv2.INTER_AREA)))
    return imgs

def superficie_correlacion(a, b):
    """Calcula la correlación de fase 'a mano' con FFT para poder dibujarla."""
    h, w = a.shape
    win = cv2.createHanningWindow((w, h), cv2.CV_32F)
    Fa = np.fft.fft2(a.astype(np.float32) * win)
    Fb = np.fft.fft2(b.astype(np.float32) * win)
    R = Fb * np.conj(Fa)
    R /= np.abs(R) + 1e-9                     # espectro cruzado normalizado (solo fase)
    c = np.abs(np.fft.fftshift(np.fft.ifft2(R)))
    return c                                   # pico en (centro + desplazamiento)

def panel(img, titulo, color=(255, 255, 255)):
    h, w = img.shape[:2]
    p = cv2.resize(img, (PANEL_W, int(h * PANEL_W / w)))
    if p.ndim == 2:
        p = cv2.cvtColor(p, cv2.COLOR_GRAY2BGR)
    cv2.rectangle(p, (0, 0), (PANEL_W, 26), (0, 0, 0), -1)
    cv2.putText(p, titulo, (6, 19), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1, cv2.LINE_AA)
    return p

def comparar(nombre, a, b):
    # --- Diferencia ---
    ga, gb = cv2.GaussianBlur(a, (5, 5), 0), cv2.GaussianBlur(b, (5, 5), 0)
    mask = cv2.absdiff(ga, gb) > UMBRAL_PIXEL
    dif = 100.0 * np.count_nonzero(mask) / mask.size
    igual = dif < UMBRAL_IGUAL
    mapa = cv2.cvtColor(b, cv2.COLOR_GRAY2BGR) // 3
    mapa[mask] = (0, 0, 255)

    # --- Correlación de fase ---
    win = cv2.createHanningWindow((a.shape[1], a.shape[0]), cv2.CV_32F)
    (dx, dy), resp = cv2.phaseCorrelate(a.astype(np.float32), b.astype(np.float32), win)
    c = superficie_correlacion(a, b)
    h, w = c.shape
    cy, cx = h // 2, w // 2
    r = 60                                          # zoom al centro de la superficie
    zona = c[cy - r:cy + r, cx - r:cx + r]
    zona = cv2.normalize(zona, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8)
    L = min(h, w)                                   # cuadro del mapa de calor
    cuad = cv2.applyColorMap(cv2.resize(zona, (L, L), interpolation=cv2.INTER_NEAREST), cv2.COLORMAP_JET)
    s = L / (2 * r)
    cv2.drawMarker(cuad, (L // 2, L // 2), (255, 255, 255), cv2.MARKER_CROSS, 30, 2)
    cv2.circle(cuad, (int(L / 2 + dx * s), int(L / 2 + dy * s)), 18, (255, 255, 255), 3)
    calor = np.zeros((h, w, 3), np.uint8)           # mismo tamaño que las fotos
    y0, x0 = (h - L) // 2, (w - L) // 2
    calor[y0:y0 + L, x0:x0 + L] = cuad

    # --- Flecha de desplazamiento sobre la foto actual ---
    act = cv2.cvtColor(b, cv2.COLOR_GRAY2BGR)
    c0 = (b.shape[1] // 2, b.shape[0] // 2)
    k = 4 if max(abs(dx), abs(dy)) < 40 else 1       # amplifica flechas pequeñas
    cv2.arrowedLine(act, c0, (int(c0[0] + dx * k), int(c0[1] + dy * k)), (0, 255, 0), 6, tipLength=0.3)

    estado, col = ("IGUAL", (0, 200, 255)) if igual else ("DISTINTA", (0, 255, 0))
    fila = cv2.hconcat([
        panel(a, "1. Anterior"),
        panel(act, f"2. Actual  d=({dx:.1f},{dy:.1f}) px", (0, 255, 0)),
        panel(mapa, f"3. Diferencia {dif:.1f}% -> {estado}", col),
        panel(calor, f"4. Correlacion  resp={resp:.2f}"),
    ])
    pie = np.zeros((34, fila.shape[1], 3), np.uint8)
    cv2.putText(pie, nombre, (8, 23), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1, cv2.LINE_AA)
    cv2.imwrite(f"{OUT}/{nombre}.jpg", cv2.vconcat([fila, pie]))
    print(f"  {nombre}: {estado} dif={dif:.1f}% d=({dx:.1f},{dy:.1f}) px")

for grupo in ["quieta", "movida"]:
    fotos = cargar(f"fotos/{grupo}")
    print(f"\n[{grupo}]")
    for i, ((n0, a), (n1, b)) in enumerate(zip(fotos, fotos[1:]), 1):
        comparar(f"{grupo}_{i:02d}", a, b)

print(f"\nImágenes en ./{OUT}/  (ver en el navegador con: python3 -m http.server 8000)")
