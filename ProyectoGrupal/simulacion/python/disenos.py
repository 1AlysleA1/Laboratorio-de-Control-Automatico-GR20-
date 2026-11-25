import numpy as np, json
v=json.load(open("valores.json")); a1,a0,b1,b0=v["a1"],v["a0"],v["b1"],v["b0"]; T=0.1
Nm=np.array([b1,b0]); Dm=np.array([1,a1,a0])
# G(z)=Nm/((z-1)Dm)  (incluye latencia de cámara)
Gn=Nm; Gd=np.polymul([1,-1],Dm)
def C_pid(Kp,Ki,Kd):
    q=Ki*T
    num=np.polyadd(np.polyadd(Kp*np.array([1,-1,0]), q*np.array([1,0,0])), Kd*np.array([1,-2,1]))
    den=np.array([1,-1,0]) if Ki else np.array([1,0])   # z(z-1) o z
    if not Ki: num=np.polyadd(Kp*np.array([1,0]), Kd*np.array([1,-1]))
    return num,den
def charpoly(Kp,Ki,Kd):
    cn,cd=C_pid(Kp,Ki,Kd); return np.polyadd(np.polymul(cd,Gd), np.polymul(cn,Gn))
def sim(Kp,Ki,Kd,r,sat=None,q=None,aw=True,ret=True):
    N=len(r); x=np.zeros(N+2); xc=np.zeros(N+2); y=np.zeros(N); u=np.zeros(N); I=0; eprev=0
    for k in range(N):
        y[k]=x[k-1] if (k>=1 and ret) else (x[k] if not ret else 0)
        e=r[k]-y[k]
        Inew=I+Ki*T*e
        uk=Kp*e+Inew+Kd*(e-eprev)
        us=uk
        if sat is not None: us=np.clip(uk,-sat,sat)
        if aw and us!=uk: Inew=I            # anti-windup: no integrar si satura
        I=Inew; eprev=e
        if q: us=q*np.round(us/q)
        u[k]=us; xc[k]=(xc[k-1] if k else 0)+us
        x[k+1]=-a1*x[k]-a0*(x[k-1] if k else 0)+b1*xc[k]+b0*(xc[k-1] if k else 0)
    return x[:N],y,u
def metr(x,r):
    e=r-x; N=len(x)
    os=max(0,(x.max()-r[-1])/r[-1]*100)
    ks=[k for k in range(N) if all(abs(e[j])<=0.02*abs(r[-1]) for j in range(k,N))]
    return dict(OS=round(os,2), ts=round(ks[0]*T,2) if ks else None, IAE=round(np.abs(e).sum()*T,4))
dis={"P (Eval.1)":(0.25,0,0),"PD (polo triple 1/3)":(8/27,0,1/27),"PI":None,"PID (polo cuádruple 0.5)":(0.375,0.625,0.0625)}
# PI por ubicación: char = z(z-1)Dm... aproximado: z^2(z-1)^2? con G≈1/(z(z-1)), C=(q0 z + q1)/(z-1): char z(z-1)^2 + q0 z + q1 -> z^3-2z^2+(1+q0)z+q1 ; suma raíces=2 -> triple 2/3
# (z-2/3)^3 = z^3-2z^2+4/3 z-8/27 -> q0=1/3, q1=-8/27 -> Kp=-q1=8/27, Ki T = q0-Kp = 1/27
dis["PI"]=(8/27,(1/27)/T,0)
N=60; kk=np.arange(N); st=np.ones(N); rp=kk*T
res={}
for n,(Kp,Ki,Kd) in dis.items():
    P=charpoly(Kp,Ki,Kd); rts=np.roots(P)
    xs,_,_=sim(Kp,Ki,Kd,st); xr,yr,_=sim(Kp,Ki,Kd,rp)
    # Kv con y medido
    ess_r=(rp-yr)[-1]
    res[n]=dict(Kp=Kp,Ki=Ki,Kd=Kd,P=list(np.round(P,7)),maxz=round(max(abs(rts)),4),**metr(xs,st),ess_ramp_meas=round(ess_r,4),ess_ramp_real=round((rp-xr)[-1],4))
    print(n,res[n])
json.dump(res,open("res.json","w"),indent=1)
