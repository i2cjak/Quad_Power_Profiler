"""Source-regulator loop gain, broken at the feedback tap of the KiCad channel sheet.
1. Each operating point is run in time until it rests and all node voltages are kept.
2. Compact op-amp models: an ordinary AC run from those node voltages.
3. TI macromodels in every amplifier of the loop: they find no DC solution, so small sine tones are injected into the resting circuit and the loop gain is fitted from the response,
   as a frequency-response analyser would do on the bench. The same method run on the compact models checks the method itself.
4. Range 5 held by the LOCK bit with the resistor bank (channels 1 and 2) between shunts and output, at light load: a state that lasts, unlike range 5 at light load without the lock."""
import sys,os; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),".."))
from bench import *; from style import *
import static
C=Checks('tb04_loop')
GATES={1:(0,0,0,0),2:(12,0,0,0),3:(12,12,0,0),4:(12,12,12,0),5:(12,12,12,12)}
flat=lambda a: [y for x in a for y in (x if isinstance(x,tuple) else (x,))]
name=lambda k,*a: (PRE+'tb04_'+k+'_'+'_'.join(f'{x:g}' for x in flat(a))).replace('.','p').replace('-','m').replace('+','')
def circ(ti,v,r):
    """Channel with range r; r = (5, bank, compensation): range 5 locked, with a bank resistance between the sense node and the output pair."""
    if not isinstance(r,tuple): return static.loop(ti,v,vdac(v),GATES[r])
    b=static.loop(ti,v,vdac(v),GATES[r[0]],r[2]); assert b.count('RLINK vs viso 1u')==1; return b.replace('RLINK vs viso 1u',f'RLINK vs viso {r[1]}')
bank=lambda r: r[1] if isinstance(r,tuple) else 0
def settle(ti,v,i,r):   # without the load capacitor, which has no influence on the DC state; the slow nodes start near their end value: with the range held, charging from 0 V would keep the current limit working
    ic=rest(name('rest_ti' if ti else 'rest_c',v,i,r),circ(ti,v,r).replace('VX vfbs vreg dc 0 ac 1','VX vfbs vreg 0')+f'RL out 0 {v/i-bank(r)}\n.ic '+' '.join(f'v({n})={v}' for n in ('vreg','vs'))+' '+' '.join(f'v({n})={v-i*bank(r)}' for n in ('viso','out'))+f' v(gate)={v+1.7} '+' '.join(f'v({n})={v/1.5}' for n in ('sp','err_fb',C26))+'\n','16m')
    vs=float([l for l in ic if ' v(vs)' in l.lower()][0].split('=')[1])
    if abs(vs/v-1)>0.03: raise RuntimeError(f'{v} V, {i} A: not at rest, output at {vs} V')
    return ic
def ac(v,i,cd,r,ic):
    d=run(name('ac',v,i,cd,r),circ(False,v,r)+f'RL out 0 {v/i-bank(r)}\nCD out cdr {cd}\nRCD cdr 0 5m\n'+nodeset(ic)+'\n.ac dec 40 5 20meg\n.save v(vreg) v(vfbs)\n',refs=False)[0]
    return d['frequency'].real,-d['v(vreg)']/d['v(vfbs)']
MULT=np.array([5,7,10,14,20])   # small tones: with 2 mV the regulated node, 16 uF at a few milliamperes, no longer follows linearly and the phase reads up to 4 degrees low
def tones(ti,v,i,cd,r,ic,f0,amp=2e-4):
    """Loop gain at 0.5, 0.7, 1, 1.4 and 2 times f0."""
    fr=f0/10*MULT; T=8/(f0/10); n=['vfbs','ta','tb','tc','td','vreg']; ph=(0,1.1,2.3,3.9,5.2)
    b=circ(ti,v,r).replace('VX vfbs vreg dc 0 ac 1','\n'.join(f'BT{k} {n[k]} {n[k+1]} V={amp}*sin({6.283185307*fr[k]}*TIME+{ph[k]})' for k in range(5)))
    d=run(name('tone_ti' if ti else 'tone_c',v,i,cd,r,f0),b+f'RL out 0 {v/i-bank(r)}\nCD out cdr {cd}\nRCD cdr 0 5m\n'+'\n'.join(ic)+f'\n.options method=gear reltol=1e-5 vntol=1e-7 abstol=1e-11\n.tran {1/(fr[-1]*30)} {T} 0 {1/(fr[-1]*30)} uic\n.save v(vreg) v(vfbs)\n',refs=False,timeout=170)[0]
    t=d['time']; w=t>T*0.5; t=t[w]; M=np.column_stack([np.ones_like(t),t]+[g(2*np.pi*f*t) for f in fr for g in (np.cos,np.sin)])
    p=lambda y: (lambda c:c[2::2]-1j*c[3::2])(np.linalg.lstsq(M,y[w],rcond=None)[0])
    return fr,-p(d['v(vreg)'])/p(d['v(vfbs)'])
def cross(f,T):
    """Crossover and phase margin from a few points around it."""
    m=20*np.log10(abs(T)); k=np.where((m[:-1]>0)&(m[1:]<=0))[0]
    if not len(k): return None
    k=k[-1]; a=m[k]/(m[k]-m[k+1]); ph=np.unwrap(np.angle(T)); return f[k]*(f[k+1]/f[k])**a,((180+np.degrees(ph[k]+a*(ph[k+1]-ph[k]))+180)%360)-180
OP=[(v,i,r) for v in (0.8,3.3,5.0) for i,r in ((1e-6,1),(3e-4,2),(5e-3,3),(6e-2,4),(8e-3,5),(0.1,5),(0.5,5),(1.0,5))]; CD=(1e-9,1e-6,10e-6,100e-6,470e-6)
def must(x):
    for y in x:
        if isinstance(y,Exception): raise y
    return x
REST=dict(zip(OP,must(pmap([(settle,(False,)+o) for o in OP],24))))
P=[(v,i,cd,r) for v,i,r in OP for cd in CD]; R=dict(zip(P,must(pmap([(ac,p+(REST[p[0],p[1],p[3]],)) for p in P],24)))); M={p:loop_margins(*R[p]) for p in P}
ok={p:m for p,m in M.items() if m[0]}; w=min(ok,key=lambda p:ok[p][1]); g=min((p for p in ok if ok[p][2] is not None),key=lambda p:ok[p][2])
print('lowest phase margin at',w,ok[w],'; lowest gain margin at',g,ok[g])
C.add(f'Lowest phase margin over {len(P)} cases (0.8-5 V, 1 uA-1 A, 1 nF-470 uF, all ranges)',ok[w][1],'deg',30,None); C.add('   in steady ranges only (range 5 carrying at least 60 mA)',min(m[1] for p,m in ok.items() if not (p[3]==5 and p[1]<0.06)),'deg',45,None); C.add('Lowest gain margin over the same cases',ok[g][2],'dB',6,None)
f,ax=fig(2,h=2.4)
for p,l,c in (((3.3,1e-6,10e-6,1),'1 uA',S[0]),((3.3,5e-3,10e-6,3),'5 mA',S[1]),((3.3,0.1,10e-6,5),'100 mA',S[2]),((3.3,1.0,10e-6,5),'1 A',S[3])):
    fr,T=R[p]; ax[0].semilogx(fr,20*np.log10(np.abs(T)),color=c,label=l); a=180+np.degrees(np.unwrap(np.angle(T))); ax[1].semilogx(fr,a-360*round((a[np.searchsorted(fr,M[p][0])]-M[p][1])/360),color=c)
limit(ax[0],0,'unity gain'); ax[0].set_ylabel('Loop gain (dB)'); ax[0].legend(ncol=4,loc='upper right'); ax[1].set_ylabel('180 deg + phase'); ax[1].set_xlabel('Frequency (Hz)'); ax[0].set_ylim(-60,90)
# TI macromodels: all voltages, five operating points, three load capacitors; plus the method check on the compact models
OQ=[(v,i,r) for v in (0.8,3.3,5.0) for i,r in ((1e-6,1),(5e-3,3),(6e-2,4),(8e-3,5),(1.0,5))]; Q=[(v,i,cd,r) for v,i,r in OQ for cd in (1e-9,10e-6,470e-6)]
RT=dict(zip(OQ,pmap([(settle,(True,)+o) for o in OQ],15)))
def near(ti,p,work):
    """work(point, resting voltages); some amplifier models refuse to start from the exact stored point, then the same test runs at an output voltage up to 1 % away."""
    for k in (1,1.003,0.997,1.01):
        q=(p[0]*k,)+p[1:]; ic=(RT if ti else REST)[p[0],p[1],p[3]]
        try:
            if k!=1: ic=settle(ti,q[0],q[1],q[3])
            if isinstance(ic,Exception): raise ic
            return work(q,ic)
        except RuntimeError as e: err=e
    raise err
def one(ti,p):
    def work(q,ic):
        f0=M[p][0]
        for _ in range(3):   # move the tones if the crossover is outside them
            fr,T=tones(ti,*q,ic,f0); x=cross(fr,T)
            if x: return x,(fr,T)
            f0*=2 if abs(T[-1])>1 else 0.5
        raise RuntimeError(f'no crossover near {M[p][0]:.0f} Hz')
    return near(ti,p,work)
CK=[Q[k] for k in (1,8,12,20,28,38,44)]; X=pmap([(one,(True,p)) for p in Q]+[(one,(False,p)) for p in CK],24); pmt=[]; dif=[]; bad=0
for p,x in zip(Q,X):
    if isinstance(x,Exception): bad+=1; print('no result for',p,str(x)[:120]); continue
    (fc,pm),_=x; pmt.append(pm); dif.append(abs(pm-M[p][1])); print(f'TI {p}: crossover {fc/1e3:.2f} kHz, phase margin {pm:.1f} deg; compact model {M[p][0]/1e3:.2f} kHz, {M[p][1]:.1f} deg')
C.add(f'TI amplifier models, {len(Q)} cases (0.8-5 V, 1 uA-1 A, 1 nF-470 uF): lowest phase margin',min(pmt),'deg',30,None); C.add('   largest difference to the compact models',max(dif),'deg',None,10); C.add('   cases without a result',bad,'',None,0)
for p,x in zip(CK,X[len(Q):]): print(f'method {p}: tones {x[0][1]:.2f} deg, AC run {M[p][1]:.2f} deg')
C.add('Method check: injected tones against the AC run, compact models',max(abs(x[0][1]-M[p][1]) for p,x in zip(CK,must(X[len(Q):]))),'deg',None,1)
# gain margin with the TI models where it is smallest: tones around the frequency at which the phase reaches -180 deg
G=sorted((p for p in Q if M[p][2] is not None),key=lambda p:M[p][2])[:3]
def gm(p):
    fr,T=R[p]; ph=np.degrees(np.unwrap(np.angle(T))); ph-=360*round((ph[np.searchsorted(fr,M[p][0])]+180-M[p][1])/360); f180=fr[np.where((ph<=-180)&(fr>M[p][0]))[0][0]]
    f,T=near(True,p,lambda q,ic: tones(True,*q,ic,f180)); a=np.degrees(np.unwrap(np.angle(T))); a-=360*round((a[2]+180)/360); return -float(np.interp(180,-a,20*np.log10(abs(T)))),f180
for p,x in zip(G,pmap([(gm,(p,)) for p in G],3)): C.add(f'TI amplifier models, {p[0]} V, {p[1]:g} A, {p[2]*1e6:g} uF: gain margin (compact model gives {M[p][2]:.1f} dB)',*( (x[0],'dB',6,None) if not isinstance(x,Exception) else (0,'dB (no result)',6,None)))
# the range lock: light load, bank in circuit. Bank 0.055 ohm is the lowest setting of the twelve branches, 4.5 mohm the bypass
OL=[(v,i,(5,rb,bc)) for v in (0.8,1.8,3.3,5.0) for i in (1e-6,1e-3,8e-3) for rb in (0.0045,0.055,0.3,3,30,220) if i*rb<0.5*v for bc in (0,1)]; CL=(10e-6,100e-6,470e-6)
REST.update(zip(OL,must(pmap([(settle,(False,)+o) for o in OL],24)))); PL=[(v,i,cd,r) for v,i,r in OL for cd in CL]; ML={p:loop_margins(*x) for p,x in zip(PL,must(pmap([(ac,p+(REST[p[0],p[1],p[3]],)) for p in PL],24)))}
w=min(ML,key=lambda p:ML[p][1]); print('locked: lowest phase margin at',w,ML[w]); on=[p for p in PL if p[3][1]>0.05]
C.add(f'Range 5 locked, {len(on)} cases with the bank in circuit (0.8-5 V, 1 uA-8 mA, 55 mohm-220 ohm, 10-470 uF): lowest phase margin',min(ML[p][1] for p in on),'deg',30,None)
C.add('   the same with the bank bypassed',min(ML[p][1] for p in PL if p[3][1]<0.05),'deg',30,None); C.add('   from 1.8 V up, bank in circuit',min(ML[p][1] for p in on if p[0]>=1.8),'deg',45,None); C.add('   lowest gain margin',min(m[2] for m in ML.values() if m[2] is not None),'dB',6,None)
M.update(ML); QL=sorted(on,key=lambda p:ML[p][1])[:4]+[min((p for p in on if p[0]==v),key=lambda p:ML[p][1]) for v in (1.8,3.3,5.0)]; OT=list(dict.fromkeys((p[0],p[1],p[3]) for p in QL)); RT.update(zip(OT,pmap([(settle,(True,)+o) for o in OT],8)))
XL=must(pmap([(one,(True,p)) for p in QL],8))
for p,x in zip(QL,XL): print(f'TI locked {p}: phase margin {x[0][1]:.1f} deg; compact model {ML[p][1]:.1f} deg')
C.add(f'   TI amplifier models, the {len(QL)} worst of these cases: lowest phase margin',min(x[0][1] for x in XL),'deg',30,None)
save(f,'tb04_loop','Source loop gain at 3.3 V with 10 uF at the load')
sys.exit(0 if C.save() else 1)
