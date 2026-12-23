"""Direct current in the copper of the KiCad board: voltage drop of the power path of every channel, current density, and how far the ground of the converters shifts when other channels carry current. Needs pyamg."""
import sys,os,json; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
from qsim import Checks,OUT,PRE,pmap; from style import *
import numpy as np, scipy.sparse as sp, pyamg, math
from pcb import Board,TCU,TDI
C=Checks('tb27_copper'); RHO=1.72e-8*(1+0.0039*30)                 # copper at 50 C
b=Board()
def net_solve(name,feeds,q=2,probes=()):
    """Potential of one net. feeds: (part, pads, A into the net); they add up to zero. q: board pixels (0.1 mm) per cell. Returns mean potential of every feed and probe (V), highest current density of a layer away from the pads (A/mm)."""
    n=b.names[name]; m=b.map==n; vs=[v for v in b.vias if v[4]==n]; jj,ii=np.where(m.any(0)); y0,x0=jj.min()//q*q,ii.min()//q*q; m=m[:,y0:jj.max()+1,x0:ii.max()+1]; m=np.pad(m,((0,0),(0,-m.shape[1]%q),(0,-m.shape[2]%q))); ny,nx=m.shape[1]//q,m.shape[2]//q
    cov=m.reshape(4,ny,q,nx,q).mean((2,4)); idx=-np.ones(cov.shape,int); on=cov>0.3; idx[on]=np.arange(on.sum()); N=int(on.sum()); a_,b_,g_=[],[],[]; h=q*b.px*1e-3
    def L(p,r,g): a_.append(p); b_.append(r); g_.append(np.broadcast_to(g,p.shape).astype(float))
    face={}
    for l in range(4):
        G=TCU[l]/RHO
        for ax,(p,r,cp,cr) in enumerate(((idx[l][:,:-1],idx[l][:,1:],cov[l][:,:-1],cov[l][:,1:]),(idx[l][:-1],idx[l][1:],cov[l][:-1],cov[l][1:]))): w=(p>=0)&(r>=0); g=G*2*cp*cr/np.maximum(cp+cr,1e-9); L(p[w],r[w],g[w]); face[l,ax]=(w,g)
    cell=lambda x,y:(int((y/b.px-y0)/q),int((x/b.px-x0)/q))
    for v in vs:
        j,i=cell(v[0],v[1]); ls=[l for l in b.via_layers(v) if idx[l,j,i]>=0]
        for s,t in zip(ls,ls[1:]): L(np.array([idx[s,j,i]]),np.array([idx[t,j,i]]),math.pi*v[3]*1e-3*20e-6/RHO/sum(TDI[s:t]))
    ext=[]; k=N
    for part,pads,_ in [*feeds,*((p[0],p[1],0) for p in probes)]:   # a pad is one node, joined to the cells under it (or to its hole) by solder
        cs=set()
        for p in b.parts[part]['pads']:
            if p['num'] in pads and p['net']==n:
                xs=[c[0]*b.px for c in p['box']]; ys=[c[1]*b.px for c in p['box']]
                for l in range(4):
                    for y in np.arange(min(ys)+h*500,max(ys),h*1e3):
                        for x in np.arange(min(xs)+h*500,max(xs),h*1e3):
                            j,i=cell(x,y)
                            if (l==0 or any(abs(v[0]-p['x'])<0.01 and abs(v[1]-p['y'])<0.01 for v in vs)) and 0<=j<ny and 0<=i<nx and idx[l,j,i]>=0: cs.add(idx[l,j,i])
        assert cs,(name,part,pads); cs=np.array(sorted(cs)); L(np.full(len(cs),k),cs,1e5/len(cs)); ext.append(k); k+=1
    A,B,G=map(np.concatenate,(a_,b_,g_)); M=sp.coo_matrix((np.r_[-G,-G,G,G],(np.r_[A,B,A,B],np.r_[B,A,A,B])),shape=(k,k)).tocsr()
    nc,lab=sp.csgraph.connected_components(M); keep=np.where(lab==lab[ext[0]])[0]; assert all(lab[e]==lab[ext[0]] for e in ext),(name,'pads not joined'); pos=-np.ones(k,int); pos[keep]=np.arange(len(keep)); M=M[keep][:,keep]; q_=np.zeros(len(keep))
    for e,(_,_,i) in zip(ext,feeds): q_[pos[e]]+=i
    M=(M+sp.csr_matrix(([1.0],([pos[ext[0]]],[pos[ext[0]]])),shape=M.shape)).tocsr(); d=1/np.sqrt(M.diagonal()); D=sp.diags(d); Ms=(D@M@D).tocsr(); ml=pyamg.smoothed_aggregation_solver(Ms,strength=('symmetric',{'theta':0.08}),max_coarse=500); x,info=sp.linalg.cg(Ms,d*q_,rtol=1e-10,maxiter=800,M=ml.aspreconditioner()); assert info==0,name; V=np.full(k,np.nan); V[keep]=d*x
    grid=np.full(cov.shape,np.nan); grid[on]=V[:N]; dens=[]
    for l in range(4): jx=np.zeros((ny,nx)); jy=np.zeros((ny,nx)); (w,g)=face[l,0]; jx[:,:-1]=np.nan_to_num(np.where(w,g*(grid[l][:,:-1]-grid[l][:,1:]),0)); (w,g)=face[l,1]; jy[:-1]=np.nan_to_num(np.where(w,g*(grid[l][:-1]-grid[l][1:]),0)); dens.append(np.hypot(jx,jy)/h*1e-3)
    return np.array([V[e] for e in ext]),float(np.nanpercentile(np.stack(dens)[on],99.9)),grid,(x0*b.px,y0*b.px,q*b.px)
S3=('1','2','3'); D5=('5',)
def path(n):
    """The copper of channel n between its parts, for 1 A: (net, from, to)."""
    p=n+1; e=n+5; r=lambda k:f'Q{p}{k}'; mid=lambda k:b.num[next(q['net'] for q in b.parts[k]['pads'] if q['num']=='1')]; dr=lambda k:b.num[next(q['net'] for q in b.parts[k]['pads'] if q['num']=='5')]
    src=[(f'/Channel {n}/VBUCK',(f'L{p}01',('2',)),(r('01'),D5)),(mid(r('01')),(r('01'),S3),(r('02'),S3)),(f'/Channel {n}/VREG',(r('02'),D5),(r('09'),S3))]; am=[(f'/VIN{n}',(f'J10{5*n-4:02d}',('1',)),(r('03'),D5)),(mid(r('03')),(r('03'),S3),(r('04'),S3)),(f'/Channel {n}/VREG',(r('04'),D5),(r('09'),S3))]
    t=[(dr(r('09')),(r('09'),D5),(f'R{p}54',('1',)))]
    t+=[(f'/VSNS{n}',(f'R{p}54',('2',)),(f'Q{e}01',D5)),(f'/VISO{n}',(f'Q{e}01',S3),(r('13'),D5))] if n<3 else [(f'/VSNS{n}',(f'R{p}54',('2',)),(r('13'),D5))]
    t+=[(mid(r('13')),(r('13'),S3),(r('14'),S3)),(f'/VOUT{n}',(r('14'),D5),(f'J10{5*n-3:02d}',('1',)))]; return src,am,t
def drop(j): x,a,z=j; V,d,*_=net_solve(x,[(*a,1.0),(*z,-1.0)]); return V[0]-V[1],d
JB=[(n,k,j) for n in (1,2,3,4) for k,js in zip(('src','amm','both'),path(n)) for j in js]; RS=pmap([(drop,(j,)) for _,_,j in JB],8)
for r in RS:
    if isinstance(r,Exception): raise r
D={}
for (n,k,j),(v,d) in zip(JB,RS): D.setdefault(n,{}).setdefault(k,[]).append((j[0],j[1][0],j[2][0],v*1e3,d)); print(f'    channel {n} {k}: {j[0]} {j[1][0]} to {j[2][0]}: {v*1e3:.2f} mOhm, up to {d:.2f} A/mm')
tot={(n,m):sum(x[3] for x in D[n][m]+D[n]['both']) for n in D for m in ('src','amm')}
GRET=[net_solve('GND',[(f'J10{5*n-2:02d}',('1',),1.0),('J1201',('A1','A12','B1','B12'),-1.0)],q=5) for n in (1,4)]
C.add('Copper of the channel in ammeter mode, socket VIN to socket VOUT without the parts, worst channel, 1 A',max(tot[n,'amm'] for n in D),'mV',None,15); C.add('   source mode, converter coil to socket VOUT',max(tot[n,'src'] for n in D),'mV',None,20)
after=max(D[n]['both'][-1][3] for n in D); C.add('   part of it after the last transistor, at the socket VOUT',after,'mV',None,5)
C.add('Highest current density at 1 A, 99.9 % of the copper of each net',max(d for _,d in RS),'A/mm',None,2.0)
C.add('Ground from the socket GND to the USB-C port, 1 A, channel 1 or 4',max(abs(g[0][0]-g[0][1]) for g in GRET)*1e3,'mV',None,5)
# ---- ground of the converters. Every channel takes 1 A from its regulator; the current comes back at the socket GND, (1-D) of it goes into the regulator, D to the USB-C port
REFG='R824'; assert {b.num[q['net']] for q in b.parts[REFG]['pads']}=={'GND','/VTH_REV'}   # bottom of the divider that makes the offset and the thresholds
ADC=('U803','U807','U809','U810')
def shift(on,vout=5.0):
    f=[]; t=0
    for n in on: dd=(vout+0.73)/15; f+=[(f'J10{5*n-2:02d}',('1',),1.0),(f'U{n+1}03',('1',),-(1-dd))]; t+=dd
    f.append(('J1201',('A1','A12','B1','B12'),-t)); V,_,g,o=net_solve('GND',f,q=5,probes=[(REFG,[q['num'] for q in b.parts[REFG]['pads'] if b.num[q['net']]=='GND'])]+[(a,('4',)) for a in ADC]); V=V[len(f):]; return (V[1:]-V[0])*1e6,g,o
SH=pmap([(shift,((n,),v)) for v in (5.0,0.8) for n in (1,2,3,4)]+[(shift,((1,2,3,4),5.0))],5); LSB=62.5
for r in SH:
    if isinstance(r,Exception): raise r
for (v,n),r in zip([(v,n) for v in (5.0,0.8) for n in (1,2,3,4)]+[(5.0,'all')],SH): print(f'    1 A on channel {n} at {v} V: converters 1 to 4 see their ground {np.round(r[0],1)} uV above that of the offset reference')
own=max(abs(SH[k][0][m]) for k in range(8) for m in range(4) if m!=k%4); sum_=max(sum(abs(SH[k+o][0][m]) for k in range(4) if k!=m) for o in (0,4) for m in range(4))
C.add('Ground of a converter against the offset reference, 1 A on one other channel',own,'uV',None,LSB*4); C.add('   the three other channels together',sum_,'uV',None,LSB*8)
IN1=sum_*1e-6/(76*2/3)/1000*1e9; C.add('   the same as a current in range 1 (1 kohm)',IN1,'nA',None,20)
json.dump(dict(path={n:{k:[(x[0],x[1],x[2],round(x[3],3),round(x[4],3)) for x in v] for k,v in d.items()} for n,d in D.items()},tot={f'{n}_{m}':round(v,2) for (n,m),v in tot.items()},shift=[[round(float(y),2) for y in r[0]] for r in SH],nA=IN1),open(os.path.join(OUT,PRE+'tb27_extra.json'),'w'))
g,o=SH[-1][1],SH[-1][2]; f,ax=plt.subplots(1,1,figsize=(8.2,4.9)); z=(g[1]-np.nanmedian(g[1]))*1e3; m=ax.imshow(z,origin='lower',extent=[o[0],o[0]+z.shape[1]*o[2],o[1],o[1]+z.shape[0]*o[2]],cmap='RdBu_r',vmin=-np.nanpercentile(abs(z),99.5),vmax=np.nanpercentile(abs(z),99.5)); ax.grid(False); ax.set_xlabel('mm from the left'); ax.set_ylabel('mm from the front'); plt.colorbar(m,ax=ax,shrink=0.85,label='mV')
for a in ADC: ax.plot(b.parts[a]['x'],b.parts[a]['y'],'k^',ms=5)
ax.plot(b.parts[REFG]['x'],b.parts[REFG]['y'],'ko',ms=5); save(f,'tb27_ground','Ground plane, four channels at 5 V and 1 A (triangles: converters, dot: offset reference)')
sys.exit(0 if C.save() else 1)
