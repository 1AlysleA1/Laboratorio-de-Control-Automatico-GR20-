import numpy as np, json
from disenos import charpoly, sim, metr, Gn, Gd, C_pid, T, a1, a0, b1, b0
D = {"LA":None, "P":(0.25,0,0), "PD":(8/27,0,1/27), "PID":(0.375,0.625,0.0625)}
def jury(P):
    a=list(P/P[0]); n=len(a)-1; rows=[]; c=[("|a_n|<a_0",abs(a[n]),1.0,abs(a[n])<1),("P(1)>0",np.polyval(P,1),0,np.polyval(P,1)>0),("(-1)^nP(-1)>0",(-1)**n*np.polyval(P,-1),0,(-1)**n*np.polyval(P,-1)>0)]
    w=a
    while len(w)>3:
        L=len(w)-1; nw=[w[L]*w[k+1]-w[L-1-k]*w[0] for k in range(L)]
        c.append((f"|w_last|>|w_0| (fila {len(rows)+1})",abs(nw[-1]),abs(nw[0]),abs(nw[-1])>abs(nw[0]))); rows.append(nw); w=nw
    return c,rows
def margenes(Kp,Ki,Kd):
    cn,cd=C_pid(Kp,Ki,Kd); w=np.logspace(-2,np.log10(np.pi/T*0.999),20000); z=np.exp(1j*w*T)
    L=np.polyval(np.polymul(cn,Gn),z)/np.polyval(np.polymul(cd,Gd),z)
    mag=np.abs(L); ph=np.unwrap(np.angle(L))
    ic=np.where(np.diff(np.sign(mag-1)))[0]; wc=w[ic[0]]; PM=180+np.degrees(ph[ic[0]])
    ip=np.where(np.diff(np.sign(ph+np.pi)))[0]; GM=-20*np.log10(mag[ip[0]]) if len(ip) else np.inf; wp=w[ip[0]] if len(ip) else None
    return dict(wc=round(wc,3),PM=round(PM,1),GM_dB=round(GM,2),w180=round(wp,3) if wp else None)
N=60; k=np.arange(N); st=np.ones(N); rp=k*T
out={}
for n,g in D.items():
    if g is None: continue
    P=charpoly(*g); c,rows=jury(P)
    xs,_,_=sim(*g,st); xr,yr,_=sim(*g,rp)
    # perturbación: pasos perdidos de -0.1 mm en k=30 (escalón de salida)
    out[n]=dict(raices=[complex(np.round(r,4)) for r in np.roots(P)], P=[float(f"{x:.7g}") for x in P], jury=[(a,float(f"{b:.6g}"),float(f"{cc:.6g}"),bool(d)) for a,b,cc,d in c],
                **metr(xs,st), ramp_meas=round((rp-yr)[-1],4), **margenes(*g))
    print(n,json.dumps(out[n],default=str))
# rango estable de Kd para PD con Kp fijo y de Kp con Kd fijo
for Kp in [8/27]:
    kds=np.linspace(-0.5,1,3001); ok=[max(abs(np.roots(charpoly(Kp,0,kd))))<1 for kd in kds]; kds=kds[np.array(ok)]
    print("PD estable Kd en",kds.min().round(3),kds.max().round(3),"con Kp=",round(Kp,4))
# región de estabilidad PD (Kp,Kd) para el modelo simplificado z^3-z^2+(Kp+Kd)z-Kd
json.dump(out,open("analisis.json","w"),indent=1,default=str)
