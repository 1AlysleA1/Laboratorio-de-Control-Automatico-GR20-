import numpy as np, json
from scipy import signal
# ---------- parámetros físicos
p   = 8e-3          # avance husillo T8 [m/rev]
Ng  = 64            # reducción 28BYJ-48 (hoja de datos 1/64)
TH  = 34.3e-3       # par de autoposicionamiento en el eje de salida [N·m] (hoja de datos)
Nst = 4096          # medios pasos por vuelta de salida
Neq = Nst/8         # ciclos eléctricos por vuelta de salida (8 medios pasos por ciclo) = 512
Ks  = Neq*TH        # rigidez [N·m/rad]
Jr  = 2.0e-8        # inercia del rotor (estimada) [kg·m²]
ms, rs, Ls = 7850*np.pi*(4e-3)**2*0.2, 4e-3, 0.2
Js  = 0.5*ms*rs**2  # husillo
mx  = 0.8           # masa móvil eje X [kg] (estimada)
Jc  = mx*(p/(2*np.pi))**2
J   = Jr*Ng**2 + Js + Jc
wn  = np.sqrt(Ks/J); zeta = 0.3
sig = zeta*wn; wd = wn*np.sqrt(1-zeta**2)
T   = 0.1           # periodo de visión [s]
delta = p/Nst*1e3   # mm por medio paso
vmax = 1000/Nst*p*1e3  # mm/s (1000 medios pasos/s)
umax = vmax*T
Kp  = 0.25
# ---------- ZOH de Gm(s)
e = np.exp(-sig*T)
a1 = -2*e*np.cos(wd*T); a0 = e**2
b1 = 1 - e*(np.cos(wd*T) + sig/wd*np.sin(wd*T))
b0 = e**2 + e*(sig/wd*np.sin(wd*T) - np.cos(wd*T))
# verificación con scipy
num, den, _ = signal.cont2discrete(([wn**2], [1, 2*sig, wn**2]), T, method='zoh')
num = np.squeeze(num)
print("Ks", Ks, "J", J, "Jr*N2", Jr*Ng**2, "Js", Js, "Jc", Jc)
print("wn", wn, "fn", wn/2/np.pi, "sigma", sig, "4/sigma ms", 4/sig*1e3, "e^-sigT", e)
print("a1 a0", a1, a0, " scipy", den)
print("b1 b0", b1, b0, " scipy", num)
print("delta um", delta*1e3, "vmax", vmax, "umax", umax)
# ---------- lazo: L(z) = Kp * z^-1 (cámara) * z/(z-1) (acumulador) * Gm(z) = Kp*Gm/(z-1)
Nm = np.array([b1, b0]); Dm = np.array([1, a1, a0])
P = np.polyadd(np.polymul([1, -1], Dm), Kp*np.concatenate(([0], Nm)))
print("P(z) =", P, "raices", np.roots(P), "|r|", abs(np.roots(P)))
# Jury n=3
def jury(P):
    a = P[::-1]  # a0..an  (P = an z^n + ... + a0)
    n = len(P)-1
    c1 = np.polyval(P, 1) > 0
    c2 = ((-1)**n*np.polyval(P, -1)) > 0
    c3 = abs(a[0]) < a[-1]
    # segunda fila: b_k = a0*a_k - an*a_{n-k}
    b = [a[0]*a[k] - a[n]*a[n-k] for k in range(n)]
    c4 = abs(b[0]) > abs(b[n-1])
    return dict(P1=np.polyval(P, 1), Pm1=(-1)**n*np.polyval(P, -1), a0=a[0], an=a[-1], b=b, ok=c1 and c2 and c3 and c4, conds=(c1,c2,c3,c4))
print("Jury Kp=0.25", jury(P))
# barrido de Kp
ks = np.linspace(0.001, 2.5, 25000); st = []
for k in ks:
    Pk = np.polyadd(np.polymul([1, -1], Dm), k*np.concatenate(([0], Nm)))
    st.append(max(abs(np.roots(Pk))) < 1)
st = np.array(st); kmax = ks[st].max()
print("Kp estable max (con retardo):", kmax)
# sin retardo de cámara: L = Kp*z*Gm/(z-1)
st2 = []
for k in ks:
    Pk = np.polyadd(np.polymul([1, -1], Dm), k*np.polymul([1, 0], Nm)); st2.append(max(abs(np.roots(Pk))) < 1)
print("Kp estable max (sin retardo):", ks[np.array(st2)].max())
# polos/ceros lazo abierto
G_num = Nm; G_den = np.polymul([1, -1], Dm)   # G(z)=Gm/(z-1) incluyendo retardo
print("polos LA", np.roots(G_den), "ceros LA", np.roots(G_num))
Gm1 = Nm.sum()/Dm.sum(); print("Gm(1)", Gm1)
Kv = Kp*Gm1/T; print("Kv", Kv, "ess rampa", 1/Kv)
# ---------- simulación (modelo de diferencias completo, con Gm)
def sim(r, Kp, N, sat=None, q=None):
    # estados: xc acumulado, x por Gm (ecuación en diferencias), y = x[k-1]
    x = np.zeros(N+2); xc = np.zeros(N+2); u = np.zeros(N+2); y = np.zeros(N+2)
    for k in range(N):
        y[k] = x[k-1] if k >= 1 else 0
        uk = Kp*(r[k] - y[k])
        if sat is not None: uk = np.clip(uk, -sat, sat)
        if q is not None: uk = q*np.round(uk/q)
        u[k] = uk; xc[k] = (xc[k-1] if k else 0) + uk
        # x[k+1] = -a1 x[k] - a0 x[k-1] + b1 xc[k] + b0 xc[k-1]
        x[k+1] = -a1*x[k] - a0*(x[k-1] if k else 0) + b1*xc[k] + b0*(xc[k-1] if k else 0)
    return x[:N], u[:N]
N = 20; kk = np.arange(N); t = kk*T
xs, _ = sim(np.ones(N), Kp, N); xr, _ = sim(kk*T*1.0, Kp, N)
print("escalon x[k]", np.round(xs[:12], 4))
print("rampa error final", (kk*T - xr)[-1])
k2 = np.argmax(np.abs(1-xs) < 0.02 * 1 ) ; print("2% en k", [k for k in range(N) if all(abs(1-xs[j])<0.02 for j in range(k,N))][0])
# campo nuevo de 9 mm con saturación y cuantización
N2 = 80; x9, u9 = sim(9*np.ones(N2), Kp, N2, sat=umax, q=delta)
kfin = [k for k in range(N2) if all(abs(9-x9[j]) < 0.005 for j in range(k, N2))][0]
print("9 mm: llega a ±5um en", kfin*T, "s, error final um", (9-x9[-1])*1e3)
json.dump(dict(Ks=Ks, J=J, wn=wn, sig=sig, a1=a1, a0=a0, b1=b1, b0=b0, P=list(P), kmax=kmax, Kv=Kv), open("valores.json", "w"), indent=1)
np.savez("sim.npz", t=t, xs=xs, xr=xr, x9=x9, u9=u9, Nm=Nm, Dm=Dm)
