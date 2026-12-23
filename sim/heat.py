"""Heat in the instrument: finite volumes for the four copper layers, lid, base and walls, with the copper of the KiCad board. Still air, natural convection and radiation outside; conduction and radiation across the two air gaps inside.
Every heat source is a node of its own between its pads (thermal resistance junction to board) and, where a gap pad covers it, the lid."""
import math,os
import numpy as np, scipy.sparse as sp
import pyamg
from pcb import Board,W,H,TCU,TDI
KCU,KFR,KFRZ,KAL,KPAD=390.,0.8,0.3,167.,3.0          # W/mK: copper, FR4 in the plane and across, 6061-T6, gap pad
SIG=5.67e-8; EB,EC=0.9,0.85                          # emissivity of solder mask and of anodized aluminium
MM=float(os.environ.get('QPP_CELL','1')); C=MM*1e-3   # cell (mm, m). tb26 repeats one case with 0.5 mm
OX,OY=-5.0,-4.0; NX,NY=round(248/MM),round(143/MM); BX,BY=round(-OX/MM),round(-OY/MM); NBX,NBY=round(W/MM),round(H/MM)   # case outline and the board in it, in cells
TLID,TBASE,HWALL,TW=3e-3,3.5e-3,22.2e-3,3.3e-3; GTOP,GBOT=13.6e-3,6e-3
SCREWS=[(4,17),(53.52,17),(110.72,17),(167.92,17),(225.12,17),(4,131),(72.5,131),(234,131)][1:]   # four front standoffs, three rear ones
POST=[(9.65+57.2*k,93.7,6.5,7.7) for k in range(4)]+[(32.7,47.6,54,8),(89.9,47.6,54,8)]
def air(T): return 0.0262*(T/300)**0.85,1.589e-5*(T/300)**1.75,2.25e-5*(T/300)**1.75     # conductivity, viscosity, diffusivity
def h_out(Ts,Ta,L,c):
    """Free convection (c Ra^1/4 k/L) and radiation from one outer face, W/m2K."""
    Tm=(Ts+Ta)/2; k,nu,al=air(Tm); return c*max(9.81/Tm*max(Ts-Ta,0.1)*L**3/(nu*al),1)**0.25*k/L+EC*SIG*(Ts**2+Ta**2)*(Ts+Ta)
def h_gap(Tb,Tc,g,up):
    """Across an air gap: conduction, cells of moving air when the hot side is below (Hollands), radiation between the faces."""
    Tm=(Tb+Tc)/2; k,nu,al=air(Tm); Nu=1.0
    if up: Ra=max(9.81/Tm*(Tb-Tc)*g**3/(nu*al),1); Nu+=1.44*max(0,1-1708/Ra)+max(0,(Ra/5830)**(1/3)-1)
    return Nu*k/g+4*SIG*Tm**3/(1/EB+1/EC-1)
class Net:
    """Conductances between nodes, collected as triplets."""
    def __init__(s): s.a,s.b,s.g=[],[],[]
    def link(s,a,b,g):
        a,b=np.broadcast_arrays(np.asarray(a),np.asarray(b)); s.a.append(a.ravel()); s.b.append(b.ravel()); s.g.append(np.broadcast_to(g,a.shape).ravel().astype(float))
    def matrix(s,n,diag):
        a,b,g=map(np.concatenate,(s.a,s.b,s.g)); m=sp.coo_matrix((np.r_[-g,-g,g,g],(np.r_[a,b,a,b],np.r_[b,a,a,b])),shape=(n,n)).tocsr(); return m+sp.diags(diag)
def sheet(cov,t,k,kf,tf,q):
    """Conductance between neighbouring cells of a layer along both axes, from its fine copper map: side by side across the way of the heat, in series along it. q: fine pixels per cell."""
    out=[]
    for ax in (0,1):
        c=cov if ax==1 else cov.T; ny,nx=c.shape; strip=c.reshape(ny//q,q,nx).mean(1)*t*k+tf*kf      # W/K of a strip one pixel long and one cell wide
        r=1/strip; r=np.roll(np.pad(r,((0,0),(0,q))),-(q//2),1)[:,:nx]; n=nx//q; g=1/(r.reshape(ny//q,n,q).mean(2)); g=g[:,:n-1]; out.append(g if ax==1 else g.T)
    return out[1],out[0]
class Case:
    def __init__(s,board=None):
        b=s.b=board or Board(); q=round(MM/b.px); s.net=Net(); L=s.net.link; s.n=0
        def grid(ny,nx): i=np.arange(s.n,s.n+ny*nx).reshape(ny,nx); s.n+=ny*nx; return i
        s.lid=grid(NY,NX); s.cu=[grid(NBY,NBX) for _ in range(4)]; s.base=grid(NY,NX); s.cap=[]
        for l in range(4):
            gx,gy=sheet((b.map[l]>0).astype(np.float32),TCU[l],KCU,KFR,sum(TDI)/4,q); i=s.cu[l]; L(i[:,:-1],i[:,1:],gx); L(i[:-1],i[1:],gy)
        for l in range(3): L(s.cu[l],s.cu[l+1],KFRZ*C*C/TDI[l])
        for v in b.vias:                                              # plated 20 um; a barrel only counts where it touches copper of its net
            i,j=int(v[0]/MM),int(v[1]/MM); ls=b.via_layers(v); A=math.pi*v[3]*1e-3*20e-6
            if 0<=i<NBX and 0<=j<NBY:
                for a,c in zip(ls,ls[1:]): L([s.cu[a][j,i]],[s.cu[c][j,i]],KCU*A/sum(TDI[a:c]))
        for i,t in ((s.lid,TLID),(s.base,TBASE)): L(i[:,:-1],i[:,1:],KAL*t); L(i[:-1],i[1:],KAL*t)
        rim=[(0,i) for i in range(NX)]+[(j,NX-1) for j in range(1,NY)]+[(NY-1,i) for i in range(NX-2,-1,-1)]+[(j,0) for j in range(NY-2,0,-1)]; jj,ii=np.array(rim).T
        s.wall=np.arange(s.n,s.n+len(rim)); s.n+=len(rim); L(s.wall,np.roll(s.wall,-1),KAL*TW*HWALL/C); L(s.wall,s.lid[jj,ii],KAL*TW*C/(HWALL/2)); L(s.wall,s.base[jj,ii],1/(HWALL/2/(KAL*TW*C)+1/(2000*TW*C)))   # the seam to the base: 2000 W/m2K
        def sel(x,y,w,ox=0,oy=0): j,i,k=int((y-w/2-oy)/MM),int((x-w/2-ox)/MM),round(w/MM); return np.s_[j:j+k,i:i+k]
        for x,y in SCREWS:                                            # steel standoff between board and base, its stud and the boss to the lid
            top,bot=s.cu[0][sel(x,y,5)].ravel(),s.cu[3][sel(x,y,5)].ravel(); a=s.base[sel(x,y,5,OX,OY)].ravel(); l=s.lid[sel(x,y,5,OX,OY)].ravel(); L(bot,a,1/8/len(a)); L(top,l,1/12/len(a))
        s.src={}; s.top=[]
    def source(s,ref,r,lid=None,pads=None):
        """Node for the heat of one part. r: junction to its pads (K/W), lid: junction to the gap pad's post in the lid."""
        p=s.b.parts[ref]; k=s.n; s.n+=1; s.src[ref]=k; ps=[q for q in p['pads'] if pads is None or q['num'] in pads]; A=sum(q['w']*q['h'] for q in ps)
        for q in ps:
            for (j,i),f in s.b.pad_cells(q,MM).items():
                if 0<=i<NBX and 0<=j<NBY: s.net.link([k],[s.cu[0][j,i]],q['w']*q['h']/A*f/r)
        if lid: s.net.link([k],[s.lid[int((p['y']-OY)/MM),int((p['x']-OX)/MM)]],1/lid)
    def build(s):
        """Matrix without the air, once. Heat capacity per node for runs in time."""
        s.A0=s.net.matrix(s.n,np.zeros(s.n)); c=np.zeros(s.n); c[s.lid]=2.43e6*TLID*C*C; c[s.base]=2.43e6*TBASE*C*C; c[s.wall]=2.43e6*TW*HWALL*C
        for l in range(4): c[s.cu[l]]=(3.45e6*TCU[l]*(s.b.map[l]>0).mean()+1.9e6*sum(TDI)/4)*C*C
        for k in s.src.values(): c[k]=0.02
        s.cth=c
    def air(s,T,Ta,desk=1.5):
        """Matrix of the air paths at the temperatures T, and the conductance to the room per node."""
        m=lambda i:float(T[i].mean()); n=Net(); inner=np.s_[BY:BY+NBY,BX:BX+NBX]; n.link(s.cu[0],s.lid[inner],h_gap(m(s.cu[0]),m(s.lid),GTOP,True)*C*C); n.link(s.cu[3],s.base[inner],h_gap(m(s.cu[3]),m(s.base),GBOT,False)*C*C)
        g=np.zeros(s.n); g[s.lid]=h_out(m(s.lid),Ta,0.045,0.54)*C*C; g[s.wall]=h_out(m(s.wall),Ta,0.0277,0.59)*0.0277*C; g[s.base]=desk*C*C   # below: 3 mm of air and the desk
        return n.matrix(s.n,g),g
    def solve(s,P,Ta,T=None,rounds=4,desk=1.5):
        """Steady temperatures (K) for the powers P (W by part) in a room at Ta."""
        T=np.full(s.n,Ta+20.) if T is None else T.copy(); q=np.zeros(s.n)
        for r,p in P.items(): q[s.src[r]]+=p
        for k in range(rounds):
            M,g=s.air(T,Ta,desk); A=(s.A0+M).tocsr(); d=1/np.sqrt(A.diagonal()); D=sp.diags(d); As=(D@A@D).tocsr()
            if k==0: ml=pyamg.smoothed_aggregation_solver(As,strength=('symmetric',{'theta':0.08}),max_coarse=500)
            x,info=sp.linalg.cg(As,d*(q+g*Ta),x0=T/d,rtol=1e-9,maxiter=300,M=ml.aspreconditioner()); T=d*x
        s.balance=float((g*(T-Ta)).sum()/max(q.sum(),1e-9)); return T
    def run(s,P,Ta,T0,times,desk=1.5):
        """Temperatures at the given times (s) after the powers changed to P, backward Euler."""
        T=T0.copy(); q=np.zeros(s.n); out=[]; t=0.0
        for r,p in P.items(): q[s.src[r]]+=p
        for tn in times:
            dt=tn-t; t=tn; M,g=s.air(T,Ta,desk); A=(s.A0+M+sp.diags(s.cth/dt)).tocsr(); d=1/np.sqrt(A.diagonal()); D=sp.diags(d); As=(D@A@D).tocsr(); ml=pyamg.smoothed_aggregation_solver(As,strength=('symmetric',{'theta':0.08}),max_coarse=500) if dt>0.05 else None
            x,_=sp.linalg.cg(As,d*(q+g*Ta+s.cth/dt*T),x0=T/d,rtol=1e-8,maxiter=2000,M=ml.aspreconditioner() if ml else None); T=d*x; out.append(T)
        return out
