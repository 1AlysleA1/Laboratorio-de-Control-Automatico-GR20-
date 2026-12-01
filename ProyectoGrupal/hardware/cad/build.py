# Mesa XY con cámara fija (webcam Logitech) y motores 28BYJ-48 + ULN2003
import trimesh, numpy as np, json, base64, os
from trimesh.creation import box as _box, cylinder as _cyl
OUT = os.path.dirname(os.path.abspath(__file__))
STL = os.path.join(OUT, "stl"); os.makedirs(STL, exist_ok=True)
for f in os.listdir(STL):
    if f.endswith(".stl"): os.remove(os.path.join(STL, f))

def box(x0, x1, y0, y1, z0, z1):
    b = _box(extents=[x1-x0, y1-y0, z1-z0]); b.apply_translation([(x0+x1)/2, (y0+y1)/2, (z0+z1)/2]); return b
def cyl(r, h, axis="z", c=(0,0,0), sec=48):
    m = _cyl(radius=r, height=h, sections=sec)
    if axis == "x": m.apply_transform(trimesh.transformations.rotation_matrix(np.pi/2, [0,1,0]))
    if axis == "y": m.apply_transform(trimesh.transformations.rotation_matrix(np.pi/2, [1,0,0]))
    m.apply_translation(c); return m
U = lambda *m: trimesh.boolean.union(list(m), engine="manifold")
D = lambda a, *b: trimesh.boolean.difference([a, *b], engine="manifold")
Z = trimesh.transformations

# ---------- parámetros (mm) ----------
H = 22.0; RS = 30.0; ROD = 8.0; LM = 15.2; TH = 12.0; W = 42.0; CT = 48.0; CL = 50.0
M2, M3, M4, M5 = 2.6, 3.4, 4.4, 5.5
BYJ_OFF = -8.0       # motor montado con el eje 8 mm DEBAJO del centro del cuerpo (la tapa de cables queda arriba)
BYJ_EAR = 17.5       # orejas a ±17.5 mm (35 mm entre agujeros)

def ears(x0, x1):
    e = []
    for s in (1, -1):
        y0, y1 = (W, W+16) if s > 0 else (-W-16, -W)
        e.append(D(box(x0, x1, y0, y1, 0, 6), cyl(M4/2, 20, "z", ((x0+x1)/2, s*(W+8), 3))))
    return e

def soporte_motor():
    # pared de 4 mm (el eje del 28BYJ es corto) + bosses de 12 mm para las varillas
    wall = box(0, 4, -W, W, 0, 44)
    rib = box(0, TH, -W, W, 0, 7)
    top = box(0, TH, -W, W, 38, 44)
    bosses = [cyl(9, TH, "x", (TH/2, s*RS, H)) for s in (1, -1)]
    b = U(wall, rib, top, *bosses, *ears(0, TH))
    cuts = [cyl(5.2, 20, "x", (2, 0, H))]                                   # boss del eje Ø9
    for s in (1, -1):
        cuts.append(cyl(M4/2, 20, "x", (2, s*BYJ_EAR, H-BYJ_OFF)))         # orejas del motor
        cuts.append(cyl(ROD/2+0.05, TH+2, "x", (TH/2, s*RS, H)))           # varillas
        cuts.append(cyl(1.5, 30, "z", (TH/2, s*RS, 40)))                   # prisionero M3
    return D(b, *cuts)

def soporte_extremo():
    b = U(box(0, TH, -W, W, 0, 44), *ears(0, TH))
    cuts = [cyl(4.6, 40, "x", (TH/2, 0, H)), cyl(11.1, 7.2, "x", (TH-3.5, 0, H))]
    for s in (1, -1):
        cuts.append(cyl(ROD/2+0.05, TH+2, "x", (TH/2, s*RS, H)))
        cuts.append(cyl(1.5, 20, "z", (TH/2, s*RS, 40)))
    return D(b, *cuts)

def carro():
    b = box(-CL/2, CL/2, -W, W, 10, CT)
    cuts = [cyl(5.5, CL+2, "x", (0, 0, H))]
    for s in (1, -1): cuts.append(cyl(LM/2, CL+2, "x", (0, s*RS, H)))
    for a in range(4):
        t = np.pi/4 + a*np.pi/2
        cuts.append(cyl(1.35, 30, "x", (-CL/2, 8*np.cos(t), H+8*np.sin(t))))   # Ø2.7 x 15: el M3x12 rosca en el plástico
    for u in (-15, 15):
        for v in (-18, 18): cuts.append(cyl(M4/2, 60, "z", (u, v, 30)))
    return D(b, *cuts)

def _placa_cuts():
    cuts = []
    for u in (-15, 15):
        for v in (-18, 18): cuts.append(cyl(M4/2, 20, "z", (u, v, 3)))          # al carro inferior (cruzan la unión)
    for sx in (1, -1):
        for y0 in (-100, 100-TH): cuts.append(cyl(M4/2, 20, "z", (sx*(W+8), y0+TH/2, 3)))
    for y0, y1 in ((-62, -30), (30, 62)): cuts.append(box(-28, 28, y0, y1, -1, 7))   # aligerado
    cuts.append(cyl(M4/2, 20, "z", (44, -64, 3)))                                   # final de carrera del eje superior
    return cuts
def placa_intermedia_a():   # mitad delantera (y<0) + lengüeta inferior de 3 mm en la unión
    p = U(box(-60, 60, -110, -24, 0, 6), box(-60, 60, -24.2, 24, 0, 3))
    return D(p, *_placa_cuts())
def placa_intermedia_b():   # mitad trasera (y>0) + lengüeta superior de 3 mm que monta sobre la otra
    p = U(box(-60, 60, 24, 110, 0, 6), box(-60, 60, -24, 24.2, 3, 6))
    return D(p, *_placa_cuts())

CAM_X, CAM_Y, CAM_T = 160, 130, 8
POCKET = (104, 78)            # rebaje para muestras de hasta 100 × 75 mm (portaobjetos grande 75 × 50)
def camilla():   # 160 × 130 × 8: rebaje grande de 104 × 78 × 1.5; tornillos M4 avellanados al ras del fondo
    p = box(-CAM_X/2, CAM_X/2, -CAM_Y/2, CAM_Y/2, 0, CAM_T)
    fl = CAM_T - 1.5
    cuts = [box(-POCKET[0]/2, POCKET[0]/2, -POCKET[1]/2, POCKET[1]/2, fl, CAM_T+1),
            box(-13, 13, -30, 30, -1, CAM_T+1)]                            # ventana de luz 26×60
    for u in (-18, 18):
        for v in (-15, 15):
            cuts.append(cyl(M4/2, 20, "z", (u, v, 3)))
            cone = trimesh.creation.cone(radius=4.2, height=4.2, sections=48)
            cone.apply_transform(Z.rotation_matrix(np.pi, [1, 0, 0])); cone.apply_translation([u, v, fl+0.01])
            cuts.append(cone)
    for u in (-58, 58): cuts.append(cyl(M3/2, 20, "z", (u, 0, 3)))         # pinzas en los extremos
    for v in (-46, 46): cuts.append(cyl(M3/2, 20, "z", (0, v, 3)))         # pinzas laterales (muestras anchas)
    for sx in (-1, 1):
        for sy in (-1, 1): cuts.append(cyl(M3/2, 20, "z", (sx*70, sy*55, 3)))
    # dedales para sacar la muestra con el dedo
    for u in (-POCKET[0]/2, POCKET[0]/2): cuts.append(cyl(7, 3, "z", (u, 22, fl+1.5)))
    return D(p, *cuts)

def pinza():   # 28 mm: llega desde el agujero hasta el borde de la muestra
    return D(box(-6, 6, 0, 28, 0, 3), cyl(M3/2, 10, "z", (0, 5, 1.5)))

def soporte_final_carrera():
    b = U(box(0, 26, -10, 10, 0, 4), box(0, 4, -10, 10, 0, 22))
    return D(b, cyl(M4/2, 10, "z", (16, 0, 2)), cyl(1.1, 10, "x", (2, -4.75, 16)), cyl(1.1, 10, "x", (2, 4.75, 16)))

# ----- soporte de la webcam -----
COL_H = 240; SLOT = (110, 228); JOIN = 100
def _columna_full():
    post = box(-15, 15, -10, 10, 0, COL_H)
    foot = box(-30, 30, -30, 30, 0, 6)
    ribs = [box(-3, 3, -30, -10, 0, 30), box(-3, 3, 10, 30, 0, 30), box(-30, -15, -3, 3, 0, 30), box(15, 30, -3, 3, 0, 30)]
    b = U(post, foot, *ribs)
    slot = U(box(-M5/2, M5/2, -20, 20, SLOT[0], SLOT[1]), cyl(M5/2, 40, "y", (0, 0, SLOT[0])), cyl(M5/2, 40, "y", (0, 0, SLOT[1])))
    cuts = [slot] + [cyl(M4/2, 20, "z", (sx*22, sy*22, 3)) for sx in (1, -1) for sy in (1, -1)]
    return D(b, *cuts)
TEN = box(-9.8, 9.8, -4.8, 4.8, JOIN-15, JOIN)          # espiga 19.6 × 9.6 × 15
SOCK = box(-10.1, 10.1, -5.1, 5.1, JOIN-15.3, JOIN+1)    # hueco con holgura
BOLT = cyl(M4/2, 40, "y", (0, 0, JOIN-7.5))              # perno M4 que atraviesa unión
def columna_inferior():
    b = trimesh.boolean.intersection([_columna_full(), box(-40, 40, -40, 40, -1, JOIN)], engine="manifold")
    return D(b, SOCK, BOLT)
def columna_superior():
    b = trimesh.boolean.intersection([_columna_full(), box(-40, 40, -40, 40, JOIN, COL_H+1)], engine="manifold")
    return D(U(b, TEN), BOLT)

BOLT_Z = (18, 34)   # pernos sobre la barra: 10 mm libres para cabeza + arandela
ARM_L = 110   # de la cara de la columna al centro de la cámara
def brazo_camara():     # placa vertical (2 pernos M5 por la ranura) + barra + paleta donde se engancha la webcam
    plate = box(-20, 20, 0, 6, 0, 40)
    bar = box(-10, 10, -ARM_L+20, 0, 0, 8)
    paddle = box(-30, 30, -ARM_L-22, -ARM_L+20, 0, 6)
    base = box(-20, 20, -45, 0, 0, 8)                    # base ancha: une la barra, la placa y los refuerzos
    def wedge(x0, x1):                                     # refuerzo triangular: 30 mm en la placa → 8 mm a 45 mm
        pts = [(x, y, z) for x in (x0, x1) for (y, z) in ((0, 0), (0, 30), (-45, 0), (-45, 8))]
        return trimesh.convex.convex_hull(np.array(pts, float))
    gus = [wedge(16, 20), wedge(-20, -16)]                 # a los lados: el centro queda libre para los pernos
    b = U(plate, bar, paddle, base, *gus)
    cuts = [cyl(M5/2, 20, "y", (0, 3, BOLT_Z[0])), cyl(M5/2, 20, "y", (0, 3, BOLT_Z[1])),
            cyl(6.6/2, 20, "z", (0, -ARM_L, 3)),
            box(-26, -22, -ARM_L-12, -ARM_L+12, -1, 8), box(22, 26, -ARM_L-12, -ARM_L+12, -1, 8)]
    return D(b, *cuts)

# ----- soporte de los 2 drivers ULN2003 sin agujeros: bandejas + bridas -----
ULN_C = (24, 70); IN_X, IN_Y = 38, 36          # hueco interior de cada bandeja (placas de ~35 × 32 mm)
def soporte_drivers():
    p = box(0, 50, -6, 100, 0, 3)
    parts, cuts = [p], []
    for cy in ULN_C:
        x0, x1, y0, y1 = 25-IN_X/2, 25+IN_X/2, cy-IN_Y/2, cy+IN_Y/2
        parts += [box(x0-2, x1+2, y0-2, y0, 0, 8), box(x0-2, x1+2, y1, y1+2, 0, 8),      # paredes
                  box(x0-2, x0, y0, y1, 0, 8), box(x1, x1+2, y0, y1, 0, 8),
                  box(x0, x0+3, y0, y1, 0, 5), box(x1-3, x1, y0, y1, 0, 5)]             # repisas: soldaduras al aire
        cuts += [box(x0-2.5, x1+2.5, cy-6, cy-2, 5.5, 9), box(x0-2.5, x1+2.5, cy+2, cy+6, 5.5, 9),  # paso de bridas
                 box(8, 13, y0+4, y1-4, -1, 4)]                                         # salida de cables
        for yy in (cy-4, cy+4): cuts.append(box(x0-5, x0-1.5, yy-2, yy+2, -1, 4)); cuts.append(box(x1+1.5, x1+5, yy-2, yy+2, -1, 4))
    for x, y in ((25, -2.5), (25, 96.5), (10, 47), (40, 47)): cuts.append(cyl(M4/2, 20, "z", (x, y, 1.5)))
    return D(U(*parts), *cuts)

# ----- pieza de prueba de tolerancias (imprimir primero) -----
TOL = {"varilla": [(8.0, 10), (8.1, 22), (8.2, 34), (8.3, 46)], "m4": [(4.2, 58), (4.4, 68), (4.6, 78)],
       "lm8uu": [(15.0, 12), (15.2, 32), (15.4, 52)], "608": [(22.0, 78), (22.2, 102), (22.4, 126)]}
def prueba_tolerancias():
    b = box(0, 140, 0, 12, 0, 40)
    cuts = []
    for d, x in TOL["varilla"] + TOL["m4"]: cuts.append(cyl(d/2, 20, "y", (x, 6, 31)))
    for d, x in TOL["lm8uu"]: cuts.append(cyl(d/2, 20, "y", (x, 6, 12)))
    for d, x in TOL["608"]: cuts.append(cyl(d/2, 7.2, "y", (x, 12-3.5, 12)))
    for i, (d, x) in enumerate(TOL["608"]): cuts.append(cyl(4.6, 20, "y", (x, 6, 12)))
    # muescas de referencia arriba: 1 muesca = primer agujero de cada fila
    cuts.append(box(8, 12, -1, 13, 38, 41))
    return D(b, *cuts)

PARTS = {
 "soporte_motor":        (soporte_motor(), 2),
 "soporte_extremo":      (soporte_extremo(), 2),
 "carro":                (carro(), 2),
 "placa_intermedia_a":   (placa_intermedia_a(), 1),
 "placa_intermedia_b":   (placa_intermedia_b(), 1),
 "camilla":              (camilla(), 1),
 "pinza_portaobjetos":   (pinza(), 2),
 "soporte_final_carrera":(soporte_final_carrera(), 2),
 "columna_inferior":     (columna_inferior(), 1),
 "columna_superior":     (columna_superior(), 1),
 "brazo_camara":         (brazo_camara(), 1),
 "soporte_drivers":      (soporte_drivers(), 1),
 "prueba_tolerancias":   (prueba_tolerancias(), 1),
}
info = {}
for k, (m, n) in PARTS.items():
    pm = m.copy()
    if k in ("carro", "placa_intermedia_b", "columna_superior"): pm.apply_transform(Z.rotation_matrix(np.pi, [1, 0, 0]))
    pm.apply_translation([0, 0, -pm.bounds[0, 2]])
    pm.export(os.path.join(STL, k + ".stl"))
    info[k] = {"ext": [round(float(e), 1) for e in m.extents], "qty": n, "watertight": bool(m.is_watertight),
               "g": round(float(m.volume)/1000 * 1.24 * 0.55, 0)}
    print(k, info[k])

# ---------- herrajes ----------
def motor():   # 28BYJ-48: cuerpo Ø28×19, eje 8 mm arriba del centro; cara en x=0 mirando +x
    body = cyl(14, 19, "x", (-9.5, 0, H-BYJ_OFF))
    ear = box(-1, 0, -21, 21, H-BYJ_OFF-3.5, H-BYJ_OFF+3.5)
    cap = box(-19, -2, -8.5, 8.5, H-BYJ_OFF+12, H-BYJ_OFF+17)
    return U(body, ear, cap, cyl(4.5, 1.5, "x", (0.75, 0, H)), cyl(2.5, 10, "x", (6.5, 0, H)))
def kw12():    # microinterruptor KW12 (20 x 10 x 6.4) en la cara del soporte, con palanca y rodillo hacia el carro
    body = box(4, 10.4, -9.5, 9.5, 11, 21)
    lever = box(7, 18, 1, 6, 21.3, 22.1)
    roller = cyl(2.4, 4, "y", (18, 3.5, 24.2), 20)
    pins = [box(5.5, 9, y-1, y+1, 7.5, 11) for y in (-7, 0, 7)]
    return U(body, lever, roller, *pins)
def rod(L): return cyl(ROD/2, L, "x", (0, 0, 0), 24)
def bearing(): return cyl(7.5, 24, "x", (0, 0, 0), 32)
def coupler(): return cyl(10, 25, "x", (0, 0, 0), 32)
def leadscrew(L): return cyl(4, L, "x", (0, 0, 0), 24)
def nut(): return U(cyl(11, 3.5, "x", (0, 0, 0)), cyl(5.1, 12, "x", (6, 0, 0)))

def axis(cpos=0.0):
    G = []; tr = lambda x, y, z: Z.translation_matrix([x, y, z])
    add = lambda n, m, T: G.append((n, m.copy().apply_transform(T)))
    add("soporte_motor", PARTS["soporte_motor"][0], tr(-100, 0, 0))
    add("soporte_extremo", PARTS["soporte_extremo"][0], tr(100-TH, 0, 0))
    add("motor", motor(), tr(-100, 0, 0))
    for s in (1, -1): add("varilla", rod(200), tr(0, s*RS, H))
    add("acople", coupler(), tr(-100+4+12.5, 0, H))
    add("husillo", leadscrew(190), tr(-100+4+13+95, 0, H))
    add("rodamiento", cyl(11, 7, "x", (0, 0, 0)), tr(100-3.5, 0, H))
    add("carro", PARTS["carro"][0], tr(cpos, 0, 0))
    add("tuerca", nut(), tr(cpos-CL/2-1.75, 0, H))
    for s in (1, -1):
        for dx in (-12.5, 12.5): add("lm8uu", bearing(), tr(cpos+dx, s*RS, H))
    add("soporte_final_carrera", PARTS["soporte_final_carrera"][0], tr(-100+TH+8, -W-2, 0))
    add("final_carrera", kw12(), tr(-100+TH+8, -W-2, 0))
    return G

asm = [("base_mdf", box(-160, 160, -150, 180, -9, 0))]
X0, Y0 = 14, 14     # posición central: la cámara queda en el centro del recorrido de ambos ejes
asm += axis(cpos=X0)
zi = CT
for k in ("placa_intermedia_a", "placa_intermedia_b"):
    pi = PARTS[k][0].copy(); pi.apply_translation([X0, 0, zi]); asm.append((k, pi))
R = Z.rotation_matrix(np.pi/2, [0, 0, 1])
for n, m in axis(cpos=Y0):
    m.apply_transform(R); m.apply_translation([X0, 0, zi+6]); asm.append((n, m))
zc = zi+6+CT
cam = PARTS["camilla"][0].copy(); cam.apply_translation([X0, Y0, zc]); asm.append(("camilla", cam))
for sgn in (1, -1):
    pz = PARTS["pinza_portaobjetos"][0].copy()
    pz.apply_transform(Z.rotation_matrix(sgn*np.pi/2, [0, 0, 1]))
    pz.apply_translation([X0 + sgn*63, Y0, zc+CAM_T]); asm.append(("pinza_portaobjetos", pz))
asm.append(("portaobjetos", box(X0-37.5, X0+37.5, Y0-25, Y0+25, zc+CAM_T-1.5, zc+CAM_T-0.4)))
CX, CY = X0, 140
for k in ("columna_inferior", "columna_superior"):
    col = PARTS[k][0].copy(); col.apply_translation([CX, CY, 0]); asm.append((k, col))
asm.append(("perno_m4_columna", cyl(2, 26, "y", (CX, CY, JOIN-7.5), 16)))
zA = 190
arm = PARTS["brazo_camara"][0].copy(); arm.apply_translation([CX, CY-10-6, zA]); asm.append(("brazo_camara", arm))
camy = CY-16-ARM_L
web = U(box(CX-36, CX+36, camy-14, camy+14, zA-30, zA), cyl(7, 4, "z", (CX, camy, zA-32)))
asm.append(("webcam", web))
for dz in BOLT_Z: asm.append(("perno_m5", cyl(2.5, 40, "y", (CX, CY-6, zA+dz), 16)))
TE = Z.concatenate_matrices(Z.translation_matrix([-54, -148, 0]), Z.rotation_matrix(np.pi/2, [0, 0, 1]))
for n, m in [("soporte_drivers", PARTS["soporte_drivers"][0].copy())] + [("uln2003", box(25-16, 25+16, cy-17.5, cy+17.5, 5, 6.6)) for cy in ULN_C]:
    m.apply_transform(TE); asm.append((n, m))

for k, (m, n) in PARTS.items():
    assert max(m.extents) <= 172, (k, m.extents)
full = trimesh.util.concatenate([m for _, m in asm])
full.export(os.path.join(STL, "ensamble_mesa_xy.stl"))

def pack(m):
    return {"v": base64.b64encode(m.vertices.astype(np.float32).tobytes()).decode(),
            "i": base64.b64encode(m.faces.astype(np.uint32).tobytes()).decode()}
data = {"parts": {}, "asm": {}, "anchors": {}}
for k, (m, n) in PARTS.items():
    mm = m.copy(); b = mm.bounds; mm.apply_translation([-(b[0,0]+b[1,0])/2, -(b[0,1]+b[1,1])/2, -b[0,2]])
    data["parts"][k] = {**pack(mm), **info[k]}
for g in sorted(set(n for n, _ in asm)):
    data["asm"][g] = pack(trimesh.util.concatenate([m for n, m in asm if n == g]))
for n, m in asm:
    b = m.bounds; data["anchors"].setdefault(n, []).append([round(float((b[0,0]+b[1,0])/2),1), round(float((b[0,1]+b[1,1])/2),1), round(float(b[1,2]),1)])
data["asm_ext"] = [round(float(e), 1) for e in full.extents]
open(os.path.join(OUT, "mesa_xy.js"), "w").write("window.MESA=" + json.dumps(data) + ";")
json.dump(info, open(os.path.join(OUT, "info.json"), "w"), indent=1)
print("ensamble", data["asm_ext"], "camilla z", zc+5, "lente z", zA-34, "distancia", zA-34-(zc+5))

# ---------- datos para la animación: cada malla con su etapa (fija / x / xy) ----------
MOV = {"carro", "tuerca", "lm8uu"}
UPPER_AXIS = {"soporte_motor", "soporte_extremo", "motor", "varilla", "acople", "husillo", "rodamiento", "soporte_final_carrera", "final_carrera"}
anim = {}
for n, m in asm:
    zmin = float(m.bounds[0, 2])
    if n in MOV: st = "x" if zmin < zi else "xy"
    elif n in ("placa_intermedia_a", "placa_intermedia_b"): st = "x"
    elif n in UPPER_AXIS: st = "x" if zmin >= zi + 5 else "fijo"
    elif n in ("camilla", "pinza_portaobjetos", "portaobjetos"): st = "xy"
    else: st = "fijo"
    anim.setdefault(st + "|" + n, []).append(m)
out = {k: pack(trimesh.util.concatenate(v)) for k, v in anim.items()}
out["_info"] = {"lens": [CX, camy, zA-34], "slide_top": zc + CAM_T - 0.4, "slide_c": [X0, Y0], "slide": [75, 50]}
open(os.path.join(OUT, "anim_data.js"), "w").write("window.ANIM=" + json.dumps(out) + ";")
print("anim", sorted(anim.keys()))
