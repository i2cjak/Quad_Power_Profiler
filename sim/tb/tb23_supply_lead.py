"""The supply of ammeter mode with its lead: C247 and R284 at VIN have to keep the load below 1.2 times the supply voltage, 6 V at 5 V, when a live supply steps, drops out or returns.
Leads of 0.1 to 5 uH, always with the least resistance that is allowed for supply, lead and contacts together: 20 mohm and 15 mohm more for every uH. Every lead is crossed with every load capacitor, a step and a return, and the damping parts at the ends of their tolerances:
C247 20 % off, R284 with 0 to 30 mohm of series resistance in the capacitor. Then other step heights and outages, the capacitors inside the channel at the value they keep at 0 V, load capacitors with hardly any resistance and more load current are tried on the worst cases of the first sweep.
The last part leaves the condition on purpose and shows how much it matters."""
import sys,os; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
from bench import *; from style import *
C=Checks('tb23_supply_lead'); T=5e-4; k=CHN+1; INN,INP=f'net__u{k}14a_inn',f'net__u{k}14a_inp'
def tol(c,r,L,rs,kind,cd,i,ci=None,esr=0.01,tm='200n'):
    """kind: s0.8 a step from 0.8 to 5 V in 1 us, b300 an outage of 300 us with edges of 1 us. c, r: C247, and R284 with the resistance of the capacitor. ci: each of the two capacitors at VREG (uF). Returns highest output, time above 5.5 V (us), highest VIN, highest current from the supply, highest input of the detector."""
    if kind[0]=='b': gp=float(kind[1:])*1e-6; v=f'pwl(0 5 {T} 5 {T+1e-6} 0 {T+gp} 0 {T+gp+1e-6} 5)'; stop=T+gp+3e-4
    else: a=float(kind[1:]); v=f'pwl(0 {a} {T} {a} {T+1e-6} 5)'; stop=T+4e-4
    def e(b):
        n=[]
        for x,y in ((r'^RVIN vin0 vin 0.05$',f'RVIN vin0 vinl {rs}\nLVIN vinl vin {L}\nRLV vinl vin 50'),(rf'^(C{k}47 \S+ \S+) \S+$',rf'\g<1> {c:g}'),(rf'^(R{k}84 \S+ \S+) \S+$',rf'\g<1> {r:g}'))+(((rf'^(C{k}(?:14|18) vreg 0) \S+$',rf'\g<1> {ci:g}u'),) if ci else ()): b,m=re.subn('(?m)'+x,y,b); n.append(m)
        assert n==[1,1,1]+[2]*(ci is not None),n; return b
    d=chan(f'tb23_{c*1e6:g}_{r*1e3:g}_{L*1e9:g}_{rs*1e3:g}_{kind}_{cd*1e6:g}_{i*1e6:g}_{ci or 0:g}_{esr*1e3:g}_{tm}'.replace('.','p'),cc(f'0 {i}'),stop,5.0,'amm',v,cd,esr=esr,tmax=tm,save=f'v({INN}) v({INP})',edit=e)
    t=d['time']; w=t>T; q=d['v(out)']; g=np.gradient(t); return q[w].max(),(g*(q>5.5))[w].sum()*1e6,d['v(vin)'][w].max(),(-d['i(vin0)'])[w].max(),max(d[f'v({x})'][w].max() for x in (INN,INP))
least=lambda L,z=0.02,y=1.5e4:round(z+y*L,4); JOBS=int(os.environ.get('QPP_JOBS',24))
def sweep(X):
    X=list(dict.fromkeys(X)); R=pmap([(tol,x) for x in X],JOBS)
    for x,r in zip(X,R):
        if isinstance(r,Exception): print(x); raise r
    return sorted(zip(X,R),key=lambda q:-q[1][0])
def say(l,z,lim=6.0):
    x,r=z[0]; C.add(f'{l}, {len(z)} cases: highest output voltage at 5 V (at {x[0]*1e6:g} uF, {x[1]:g} ohm, {x[2]*1e6:g} uH, {x[3]*1e3:g} mohm, load {x[5]*1e6:g} uF, {x[6]:g} A, {x[4]})',r[0],'V',None,lim); print(f'    output above 5.5 V at some moment: {sum(r[1]>0 for _,r in z)} of {len(z)} cases, longest {max(r[1] for _,r in z):.0f} us')
    C.add('   highest voltage at the VIN terminal',max(r[2] for _,r in z),'V',None,12); C.add('   highest current from the supply',max(r[3] for _,r in z),'A',None,100); C.add('   highest voltage at the detector inputs (5.5 V allowed)',max(r[4] for _,r in z),'V',None,5.5)
LL=(1e-7,2e-7,5e-7,1.5e-6,3e-6,5e-6); LO=[(1e-7,2e-7),(1e-6,1e-2),(2.2e-6,0.3),(3.3e-6,0.3),(4.7e-6,1e-2),(1e-5,1e-2),(2.2e-5,1e-2),(4.7e-5,1e-2),(1e-4,1e-2),(2.2e-4,1e-2),(4.7e-4,0.5)]; PARTS=((1.76e-4,0.12),(1.76e-4,0.15),(2.64e-4,0.12)); KD=('s0','s0.8','b300')
A=sweep([(c,r,L,least(L),q,cd,i) for c,r in PARTS for L in LL for cd,i in LO for q in KD]+[(2.2e-4,0.135,L,least(L),q,cd,i) for L in LL for cd,i in LO for q in KD[1:]])
say('Least resistance that is allowed (20 mohm and 15 mohm per uH), leads of 0.1 to 5 uH, 0.1 to 470 uF at the load, damping parts nominal and at the ends of their tolerances, steps from 0 and 0.8 V and outage of 300 us',A); C.add('   the same with the damping parts at their nominal values',max(r[0] for x,r in A if x[0]==2.2e-4),'V',None,5.8)
W=[]; [W.append(x) for x,_ in A if x[0]<2e-4 and (x[2],x[4]) not in [(y[2],y[4]) for y in W]]; W=W[:12]   # the worst case of every lead and kind
B=sweep([x[:4]+(q,)+x[5:] for x in W for q in ('b20','b100','b1000','s3.3')]+[x+(14.0,) for x in W]+[x+(None,0.002) for x in W]+[x[:5]+(cd,i) for x in W for cd,i in ((x[5],0.3 if x[6]<0.1 else 1e-2),(x[5]*1.5,x[6]),(x[5]/1.5,x[6]))]+[x[:3]+(x[3]+0.04,)+x[4:] for x in W]); say('   around the worst cases: outages of 20, 100 and 1000 us, step from 3.3 V, capacitors at VREG without voltage derating, load capacitor of 2 mohm, other load currents, capacitors in between, 40 mohm more in the lead',B)
z=sweep([x+(None,0.01,'50n') for x in W[:4]]); y=dict(A); C.add('   the four worst cases with a quarter of the time step: change of the highest output',max(abs(r[0]-y[x[:7]][0]) for x,r in z)*1e3,'mV',None,20)
D=sweep([(1.76e-4,r,L,least(L,0.01,1e4),q,cd,i) for r in (0.12,0.15) for L in (1e-7,2e-7,5e-7,5e-6) for cd,i in LO[1:9:2] for q in ('s0.8','b300')]); say('Outside of the condition: only 10 mohm and 10 mohm per uH',D,6.5)
D=sweep([(1.76e-4,0.12,5e-6,0.01,'s0.8',cd,i) for cd,i in LO]); say('Outside of the condition: 5 uH and only 10 mohm in all',D,7.0)
f,ax=fig(1,h=2.8)
for r,cx in zip(((1.76e-4,0.12),(1.76e-4,0.15),(2.64e-4,0.12)),S): ax[0].semilogx([L*1e6 for L in LL],[max(q[0] for x,q in A if x[:2]==r and x[2]==L) for L in LL],'o-',color=cx,label=f'{r[0]*1e6:g} uF, {r[1]:g} ohm')
ax[0].axhline(6,color=S[3],lw=1); ax[0].legend(); ax[0].set_ylabel('Highest output (V)'); ax[0].set_xlabel('Inductance of the supply lead (uH), least resistance that is allowed'); save(f,'tb23_lead','Supply step or return in ammeter mode: highest output over all loads')
sys.exit(0 if C.save() else 1)
