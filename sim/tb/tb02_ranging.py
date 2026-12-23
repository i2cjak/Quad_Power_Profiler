"""Log current sweep 100 nA to 1.3 A and back: reconstructed current, burden voltage, range hysteresis. Then the output with nothing or very little connected.
The sweep is slow below 100 uA, because C229 (100 nF ahead of the output) follows the 1 kohm range with a time constant of 0.1 ms."""
import sys,os; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),".."))
from bench import *; from style import *
C=Checks('tb02_ranging')
T0=2e-3; TA=36e-3; TB=12e-3; TU=TA+TB; KA=3.0; KB=np.log10(1.3e4)   # 100 nA to 100 uA in 36 ms, on to 1.3 A in 12 ms, and back
def law(x): return np.where(x<TA,1e-7*10**(KA*x/TA),1e-4*10**(KB*(x-TA)/TB))
def cmd(t): x=t-T0; return np.where(x<0,1e-7,law(np.clip(np.where(x<TU,x,2*TU-x),0,TU)))
SEG=((0,TA),(TA,TU),(TU,TU+TB),(TU+TB,2*TU))   # each piece is a run of its own that starts with 2 ms at its first current, so the four can run side by side
def piece(vset,mode,k):
    a,b=SEG[k]; x=f'max(0,min(TIME-{T0},{b-a}))+{a}'
    ld=f'BSX sx 0 V = {x}\nBSW sw 0 V = V(sx) < {TU} ? V(sx) : {2*TU}-V(sx)\nBIL out 0 I = (V(sw) < {TA} ? 1e-7*10^({KA/TA}*V(sw)) : 1e-4*10^({KB/TB}*(V(sw)-{TA})))*0.5*(1+tanh((V(out)-0.2)*30))'
    return chan(f'tb02_{mode}_{vset}_{k}'.replace('.','p'),ld,T0+b-a,vset=vset,mode=mode,vin=vset if mode=='amm' else 0,cd=1e-9,tmax='1u')
def join(p):
    o={}
    for (a,b),d in zip(SEG,p):
        w=d['time']>=T0
        for k,v in d.items(): o.setdefault(k,[]).append(v[w]+(a if k=='time' else 0))
    return {k:np.concatenate(v) for k,v in o.items()}
cases=[(0.8,'src'),(3.3,'src'),(5.0,'src'),(3.3,'amm')]
R=pmap([(piece,c+(k,)) for c in cases for k in range(4)],16)
for r in R:
    if isinstance(r,Exception): raise r
R=[join(R[4*k:4*k+4]) for k in range(4)]
for c,r in zip(cases,R):
    d=r; t=d['time']; i=d['i(vis)']; m=current(d); rg=rng(d); b=(d['v(vreg)']-d['v(vs)'])*1e3; up=(t>T0+3e-4)&(t<T0+TU); dn=(t>T0+TU)&(t<T0+2*TU-3e-4); lab=f'{c[0]} V '+('source' if c[1]=='src' else 'ammeter')
    # sample as the ADC does, 10 us grid, skip 1 ms after a range change below 100 uA and 0.3 ms above: C229 recharges by the change of the shunt drop (tb03 covers that)
    g=np.arange(T0+3e-4,T0+2*TU-3e-4,10e-6); ig=np.interp(g,t,i); mg=np.interp(g,t,m); rgg=np.interp(g,t,rg); ok=np.ones(len(g),bool)
    ch=np.where(np.abs(np.diff(rgg))>1e-6)[0]
    for c0 in ch: ok[c0:c0+(100 if ig[c0]<2e-4 else 30)]=False
    err=(mg/ig-1)*100; s=ok&(ig>2e-7)&(ig<1.0)
    for lo,hi,l in ((2e-7,1e-6,15),(1e-6,1e-4,5),(1e-4,1e-2,3),(1e-2,1.0,5)):
        q=s&(ig>=lo)&(ig<hi); C.add(f'{lab}: worst reading error {lo*1e6:g} uA to {hi*1e6:g} uA (before calibration)',np.abs(err[q]).max(),'%',None,l)
    C.add(f'{lab}: burden voltage at 1 A',np.interp(1.0,i[up],b[up]),'mV',None,65)
    C.add(f'{lab}: highest burden voltage in the sweep',b[up|dn].max(),'mV',None,80)
    chg=lambda w,s: [i[w][k] for k in np.where(np.diff(rg[w])*s>0)[0]]
    U=chg(up,1); D=chg(dn,-1)
    if c==(3.3,'src'):
        C.add('Range changes on the way up',len(U),'',4,4,'d'); C.add('Range changes on the way down',len(D),'',4,4,'d')
        hy=[U[k]/D[::-1][k] for k in range(4)]; C.add('Smallest up/down switching current ratio (hysteresis)',min(hy),'',1.3,None)
        cm=cmd(g); u=ok&(g<T0+TU); n=ok&(g>T0+TU); bg=np.interp(g,t,b)
        f,ax=fig(3,h=2.2)
        for sel,c2,l2 in ((u,S[0],'Current rising'),(n,S[1],'Current falling')):
            ax[0].loglog(cm[sel],mg[sel],'.',ms=3,color=c2); ax[1].semilogx(cm[sel],bg[sel],'.',ms=3,color=c2,label=l2); ax[2].semilogx(cm[sel],rgg[sel],'.',ms=3,color=c2)
        ax[0].set_ylabel('Reading (A)'); ax[1].set_ylabel('Shunt drop (mV)'); ax[1].legend(loc='upper left',ncol=2,markerscale=4); ax[1].set_ylim(-5,85); ax[2].set_ylabel('Range'); ax[2].set_yticks([1,2,3,4,5]); ax[2].set_xlabel('Load current (A)')
        save(f,'tb02_ranging','Autoranging from 100 nA to 1.3 A and back, 3.3 V source mode')
        print('up',['%.3g'%x for x in U],'down',['%.3g'%x for x in D])
# nothing, or almost nothing, connected: the ranges must stay put
def bare(v,mode,i,bc): 
    return chan(f'tb02_bare_{mode}_{v}_{i:g}_{bc}'.replace('.','p').replace('-','m'),f'RL out 0 {v/i if i else 1e9}\n',7e-3,vset=v,mode=mode,vin=v if mode=='amm' else 0,cd=1e-12,bc=bc,tmax='0.5u',tstart=4e-3)
B=[(v,m,i,bc) for i in (0,30e-6,300e-6,3e-3,40e-3,0.5) for v,m,bc in ((3.3,'src',0),(3.3,'src',12),(5.0,'amm',0))]+[(v,'src',i,0) for v in (0.8,5.0) for i in (0,40e-3)]
tog=lambda d,k:int((np.diff((d[k]>1.65).astype(int))!=0).sum()); n=[]; rip=[]
for b,d in zip(B,pmap([(bare,b) for b in B],14)):
    if isinstance(d,Exception): raise d
    n.append(sum(tog(d,f'v(q{k})') for k in (2,3,4,5))+tog(d,'v(panicn)')+tog(d,'v(revn)')); rip.append(np.ptp(d['v(out)'])*1e3)
    if n[-1] or rip[-1]>5: print('   bare output',b,'edges',n[-1],'ripple mVpp',rip[-1])
C.add(f'Bare output (no load capacitor), {len(B)} cases from no load to 0.5 A: range, panic and reverse-trip edges in 3 ms',sum(n),'edges',0,0,'d'); C.add('   highest output ripple',max(rip),'mV pp',None,5)
sys.exit(0 if C.save() else 1)
