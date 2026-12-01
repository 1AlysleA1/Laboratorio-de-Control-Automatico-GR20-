import numpy as np, matplotlib, json
matplotlib.use("Agg"); import matplotlib.pyplot as plt
from disenos import charpoly, C_pid, Gn, Gd, T, a1, a0, b1, b0
plt.rcParams.update({"font.family":"serif","font.size":7.2,"axes.linewidth":.6,"lines.linewidth":1.0,"mathtext.fontset":"cm"})
D={"P ($K_p$=0.25)":((0.25,0,0),"tab:blue","-"),"PD (diseño)":((8/27,0,1/27),"tab:red","-"),"PID":((0.375,0.625,0.0625),"tab:green","--")}
def simd(g,r,d=None,sat=None,q=None):
    Kp,Ki,Kd=g; N=len(r); x=np.zeros(N+2); xc=np.zeros(N+2); I=0; ep=0; U=[]
    for k in range(N):
        y=x[k-1] if k>=1 else 0; e=r[k]-y; In=I+Ki*T*e; u=Kp*e+In+Kd*(e-ep)
        us=np.clip(u,-sat,sat) if sat else u
        if sat and us!=u: In=I
        I=In; ep=e
        if q: us=q*np.round(us/q)
        xc[k]=(xc[k-1] if k else 0)+us+(d[k]-(d[k-1] if k else 0) if d is not None else 0)
        x[k+1]=-a1*x[k]-a0*(x[k-1] if k else 0)+b1*xc[k]+b0*(xc[k-1] if k else 0); U.append(us)
    return x[:N],np.array(U)
N=45; k=np.arange(N); t=k*T
d=np.where(k>=22,-0.2,0.0)                 # pasos perdidos: -0.2 mm en t=2.2 s
st=np.ones(N)
fig,ax=plt.subplots(2,1,figsize=(3.45,3.0),sharex=False)
# lazo abierto: se mandan exactamente los pasos del escalón; la perturbación queda
xla=np.where(k>=1,1.0,0)+d
ax[0].step(t,xla,where="post",color="0.45",lw=1,label="Lazo abierto")
for n,(g,c,ls) in D.items():
    x,_=simd(g,st,d); ax[0].step(t,x,where="post",color=c,ls=ls,label=n)
ax[0].axhline(1,color="k",lw=.4,ls=":"); ax[0].set_ylabel("x [mm]"); ax[0].set_ylim(0,1.55); ax[0].set_xlim(0,4.4)
ax[0].annotate("pasos perdidos ($-0.2$ mm)",xy=(2.25,0.8),xytext=(2.6,0.35),fontsize=6,arrowprops=dict(arrowstyle="->",lw=.5)); ax[0].legend(fontsize=5.6,ncol=2,loc="upper right"); ax[0].grid(alpha=.3,lw=.4)
ax[0].set_title("(a) Escalón unitario con perturbación",fontsize=7)
rp=t.copy()
for n,(g,c,ls) in D.items():
    x,_=simd(g,rp); y=np.concatenate([[0],x[:-1]]); ax[1].step(t,rp-y,where="post",color=c,ls=ls,label=n)
ax[1].set_ylabel("$e=r-y$ [mm]"); ax[1].set_xlabel("t [s]"); ax[1].grid(alpha=.3,lw=.4); ax[1].set_xlim(0,4.4)
ax[1].set_title("(b) Error ante rampa de 1 mm/s",fontsize=7); ax[1].legend(fontsize=5.6,loc="upper right")
fig.tight_layout(pad=.3,h_pad=.6); fig.savefig("fig_tiempo.pdf")
# --- plano z: lugar de raíces P y PD (cero fijo en 1/9)
fig,ax=plt.subplots(figsize=(3.45,2.25))
th=np.linspace(0,2*np.pi,400); ax.plot(np.cos(th),np.sin(th),"k--",lw=.6)
ax.plot(np.cos(th)/2,np.sin(th)/2,color="tab:blue",lw=.4,ls=":"); ax.plot(np.cos(th)/3,np.sin(th)/3,color="tab:red",lw=.4,ls=":")
Nm=Gn; Dm=Gd
for K,col,lab in [(np.linspace(0,1.2,900),"tab:blue","LR con P"),]:
    R=np.array([np.roots(np.polyadd(np.polymul([1,0],Gd),kk*np.concatenate(([0],np.polymul([1,0],Gn))))) for kk in K])
z0=1/9
Ks=np.linspace(0,1.2,1500)
RP=np.array([np.sort_complex(np.roots(charpoly(kk,0,0))) for kk in Ks])
RD=np.array([np.sort_complex(np.roots(charpoly(kk*(1-z0),0,kk*z0))) for kk in Ks])
for i in range(RP.shape[1]): ax.plot(RP[:,i].real,RP[:,i].imag,".",ms=.6,color="tab:blue",label="LR P" if i==0 else None)
for i in range(RD.shape[1]): ax.plot(RD[:,i].real,RD[:,i].imag,".",ms=.6,color="tab:red",label="LR PD (cero en 1/9)" if i==0 else None)
for n,(g,c,ls) in D.items():
    r=np.roots(charpoly(*g)); r=r[abs(r)>1e-3]; ax.plot(r.real,r.imag,"*",color=c,ms=7,mec="k",mew=.3,label="LC "+n.split(" (")[0])
ax.plot([1],[0],"kx",ms=5); ax.plot([1/9],[0],"o",mfc="none",mec="tab:red",ms=4)
ax.set_aspect("equal"); ax.set_xlim(-1.1,1.1); ax.set_ylim(-1.05,1.05); ax.grid(alpha=.3,lw=.4)
ax.set_xlabel("Re{z}"); ax.set_ylabel("Im{z}"); ax.legend(fontsize=5.3,loc="lower left",ncol=1,framealpha=.9)
fig.tight_layout(pad=.3); fig.savefig("fig_planoz2.pdf")
# --- Bode de L(e^{jwT})
fig,ax=plt.subplots(2,1,figsize=(3.45,2.5),sharex=True)
w=np.logspace(-1,np.log10(np.pi/T*0.995),2000); z=np.exp(1j*w*T)
for n,(g,c,ls) in D.items():
    cn,cd=C_pid(*g); L=np.polyval(np.polymul(cn,Gn),z)/np.polyval(np.polymul(cd,Gd),z)
    ax[0].semilogx(w,20*np.log10(abs(L)),color=c,ls=ls,label=n); ax[1].semilogx(w,np.degrees(np.unwrap(np.angle(L))),color=c,ls=ls)
ax[0].axhline(0,color="k",lw=.4); ax[1].axhline(-180,color="k",lw=.4)
ax[0].set_ylabel("|L| [dB]"); ax[1].set_ylabel("∠L [°]"); ax[1].set_xlabel("ω [rad/s]"); ax[0].legend(fontsize=5.6)
ax[0].set_ylim(-30,40); ax[1].set_ylim(-300,-60)
for a in ax: a.grid(alpha=.3,lw=.4,which="both")
fig.tight_layout(pad=.3); fig.savefig("fig_bode.pdf")
# --- no lineal: cambio de campo de 9 mm
for n,(g,c,ls) in D.items():
    x,u=simd(g,9*np.ones(120),sat=1.0,q=8/3200)
    kf=[kk for kk in range(120) if all(abs(9-x[j])<0.005 for j in range(kk,120))]
    print(n,"9 mm: ±5um en", kf[0]*T if kf else None, "s; sobrepaso um", round((x.max()-9)*1000,1))
# recuperación de perturbación
for n,(g,c,ls) in D.items():
    x,_=simd(g,st,d); kk=[j for j in range(22,N) if all(abs(1-x[i])<0.02 for i in range(j,N))]
    print(n,"recupera 2% en", round((kk[0]-22)*T,2),"s tras perturbación")
