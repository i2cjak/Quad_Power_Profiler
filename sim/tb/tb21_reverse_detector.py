"""The fast reverse detector U214 and its input network. Its bias must not charge a supply that cannot take current back, not even with a DUT of 200 nA; VIN has to lose its voltage by itself soon after the supply has been taken off; its inputs must stay below their limit in every step, bounce and power-down;
what it reports while both inputs are above its input range must not matter: the second detector, U208 on the amplifier's output, then has to be enough;
the trip threshold must stay where it was designed, over voltage, temperature and leakage of the clamp D214, and it must never act at rest; and a channel that a reverse event has left open is found and restarted by the rule for EVT.
Supply steps, short outages and a returning supply are followed until the output has come back and scored at the load: R284 and C247 at VIN take up the energy of the lead, so the output has to stay below 6 V. The sweep over leads, loads and tolerances is in tb23_supply_lead.
The last part moves the supply slowly, up and down, with the load current around the current that its capacitors give back: overshoot, lag and returned charge are counted separately."""
import sys,os; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
from bench import *; from style import *
C=Checks('tb21_reverse_detector'); T=2e-3; k=CHN+1
INN,INP=f'net__u{k}14a_inn',f'net__u{k}14a_inp'; DMP=f'net__c{k}47_pad1'; PIN=f'v({INN}) v({INP}) v({DMP})'
PRB=lambda b:re.sub(r'(?m)^XQ(\d)03 vin ',r'VS3 vin vin3 0\nXQ\g<1>03 vin3 ',b)   # a probe of 0 V at the drain of Q203
def path(d): return d['i(vs3)']   # current from VIN into the ammeter path
def corner(b):
    """+12VA 5 % high, bias resistor 1 % low, the loads on the regulated node 1 % high: the most current into VIN."""
    b=re.sub(r'(?m)^V12 v12 0 12$','V12 v12 0 12.6',b); assert '0 12.6' in b
    f=lambda r,x:re.sub(rf'(?m)^(R{k}{r} \S+ \S+) (\S+)$',lambda m:f'{m[1]} {float(m[2])*x:g}',b)
    b=f('95',0.99)
    for r in ('24','29','41','45','78','79','81','82'): b=f(r,1.01)
    return b
def halt(h): return lambda b: re.sub(r'(?m)^(VCK rclk|VDS dstb) 0 pulse\((.*) ([\d.]+)u\)$',lambda m:f'{m[1]} 0 pulse({m[2]} {m[3]}u {int(h/float(m[3])*1e6)})',b)
def nosink(v,esr,bad,cdut=1e-6):
    """A supply of v behind 20 mohm that cannot sink, 1 uF at its terminals, nothing else on VIN; DUT of 200 nA. In the first millisecond the supply holds VIN both ways, so that the run begins at rest."""
    return chan(f'tb21_ns_{v}_{int(bool(esr))}{int(bad)}'.replace('.','p'),'IL out 0 200n',0.1,mode='amm',vin=v,vstart=v,rvin=1e12,cd=cdut,esrcode=[1]+[0]*12 if esr else None,extra=f'BSUP 0 vin I=time<1m ? ({v}-V(vin))/1m : max(0,min(5,({v}-V(vin))/20m))\nCVS vin cvs 1u\nRVS cvs 0 20m\n.ic v(cvs)={v} v(vin)={v} v({DMP})={v}',
        tmax='20u',save=PIN+' v(amm_g)',sup=halt(4e-3),edit=lambda b:(corner(b) if bad else b).replace('RVB vin 0 1meg','RVB vin 0 1e12'))
def live(a,b_,L,cd,cold=False):
    e=lambda x:re.sub(r'(?m)^RVIN vin0 vin 0.05$',f'RVIN vin0 vinl 0.05\nLVIN vinl vin {L}\nRLV vinl vin 50',x) if L else x
    if cold: e0=e; e=lambda x:e0(x).replace('K_BAS40C','K_BAS40X')+'.subckt K_BAS40X a1 a2 k\nD1 a1 k BAS40_HIGH\nD2 a2 k BAS40_HIGH\n.ends\n.temp 0\n'
    return chan(f'tb21_live_{a}_{b_}_{L*1e9:g}_{cd*1e6:g}{"_cold" if cold else ""}'.replace('.','p'),cc('0 10m'),'3m',5.0,'amm',f'pwl(0 {a} {T} {a} {T+1e-6} {b_})',cd,save=PIN,tmax='50n',edit=e)
LEAD=lambda L:lambda x:re.sub(r'(?m)^RVIN vin0 vin 0.05$',f'RVIN vin0 vinl 0.05\nLVIN vinl vin {L}\nRLV vinl vin 50',x) if L else x
def after(a,b_,L,cd,i,stop,cold=False):
    """A supply step seen from the load, until the output has recovered."""
    return chan(f'tb21_after_{a}_{L*1e9:g}_{cd*1e6:g}_{i*1e6:g}{"_cold" if cold else ""}'.replace('.','p'),cc(f'0 {i}'),stop,5.0,'amm',f'pwl(0 {a} {T} {a} {T+1e-6} {b_})',cd,save=PIN,tmax='50n',
        edit=lambda x:LEAD(L)(x).replace('K_BAS40C','K_BAS40X')+'.subckt K_BAS40X a1 a2 k\nD1 a1 k BAS40_HIGH\nD2 a2 k BAS40_HIGH\n.ends\n.temp 0\n' if cold else LEAD(L)(x))
def back(gap,cd,i):
    """The supply is short-circuited for a moment and returns at once, 1.5 uH lead."""
    return chan(f'tb21_back_{gap*1e6:g}_{cd*1e6:g}_{i*1e3:g}'.replace('.','p'),cc(f'0 {i}'),T+gap+1.5e-3,5.0,'amm',f'pwl(0 5 {T} 5 {T+1e-6} 0 {T+gap} 0 {T+gap+1e-6} 5)',cd,save=PIN,tmax='100n',edit=LEAD(1.5e-6))
def slow(a,b_,cd,i):
    """The supply moves by 1 V per millisecond with the channel on, 1.5 uH lead."""
    tr=abs(b_-a)*1e-3; return chan(f'tb21_slow_{a}_{b_}_{cd*1e6:g}_{i*1e6:g}'.replace('.','p'),cc(f'0 {i}'),T+tr+1.5e-3,5.0,'amm',f'pwl(0 {a} {T} {a} {T+tr} {b_})',cd,save=PIN+' i(vs3)',tmax='500n' if b_>a else '200n',edit=lambda b:PRB(LEAD(1.5e-6)(b)))
def damp(c,r): return lambda b:re.sub(rf'(?m)^(C{k}47 \S+ \S+) \S+$',rf'\g<1> {c:g}',re.sub(rf'(?m)^(R{k}84 \S+ \S+) \S+$',rf'\g<1> {r:g}',b))
FALL='0 5 2m 5 2.3m 3.7 2.9m 1.9 3.8m 0.7 5m 0.18 8m 0.01'   # +5VA goes while +12VA stays: harder than the real order (tb12)
def down(mode,off):
    e='pwl(0 12 2m 12 2.0001m 0)' if off else 12; kw=dict(ammen=e,vin=5.0) if mode=='amm' else dict(srcen=e,bucken=e)
    return chan(f'tb21_down_{mode}_{int(off)}','RL out 0 1meg',5e-3,vset=5.0,mode=mode,cd=10e-6,outen=e,save=PIN,tmax='500n',sup=lambda b:re.sub(r'(?m)^V5 v5 0 5$',f'V5 v5 0 pwl({FALL})',b),**kw)
def stuck(tag,i,v):
    """A reverse pulse in ammeter mode leaves the DUT capacitor above the supply. The channel stays open, also when the DUT has fallen below the supply: its own loads (0.3 mA) then come from the DUT and keep the flag up.
    The rule: EVT high for 1 ms at a stretch -> the normal start sequence again (off for 10 ms, SRC_EN alone for 1 ms, AMM_EN with the DAC at 0, ramp of 10 ms), with OUT_EN after the ramp because the terminal is not empty."""
    z=(T+1.2e-3)*1e3; n=lambda x:f'{z+x:.4f}m'
    return chan('tb21_stuck_'+tag,f'IR 0 out pwl(0 -{i} {T} -{i} {T+1e-6} 3 {T+4e-6} 3 {T+5e-6} -{i})',n(32),vset=5.0,mode='amm',vin=v,cd=10e-6,tmax='2u',save=PIN+' v(amm_g) v(outg)',srcen=f'pwl(0 0 {n(10)} 0 {n(10.0001)} 12 {n(11)} 12 {n(11.0001)} 0)',bucken=0,
        ammen=f'pwl(0 12 {n(0)} 12 {n(0.0001)} 0 {n(11)} 0 {n(11.0001)} 12)',outen=f'pwl(0 12 {n(0)} 12 {n(0.0001)} 0 {n(22.5)} 0 {n(22.5001)} 12)',vd=f'pwl(0 {amm_dac(v)} {n(0)} {amm_dac(v)} {n(0.001)} 0.0005 {n(12)} 0.0005 {n(22)} {amm_dac(v)})')
XWRONG=lambda w:f"""
.subckt K_AIP3206X p1 p2 p3 p4 p5 p6 p7 p8
XA p3 p2 p1 p4 p8 CMPX
Rs p8 p4 20k
.ends
.subckt CMPX p n o gnd vcc
Rp p 0 1e12
Rn n 0 1e12
Cp p 0 2.9p
Cn n 0 2.9p
Bd d 0 V = 0.5+0.5*tanh((V(p)-V(n)+2m*(V(q)-0.5))*2000)
Rd d q 500
Cq q 0 80p
Bz z 0 V = 0.25*(1+tanh((V(p)-V(vcc)-0.2)*500))*(1+tanh((V(n)-V(vcc)-0.2)*500))
Rz z 0 1k
Bh 0 h I = V(z)>V(h) ? (V(z)-V(h))/10 : (V(z)-V(h))/1k
Ch h 0 10n
Rh h 0 1g
Be e 0 V = V(h)>0.1 ? {w} : V(q)
Re e 0 1k
B1 o gnd I = V(vcc,gnd) > 2 ? V(o,gnd)*(1e-9+0.04*0.5*(1-tanh((V(e)-0.5)*12))) : V(o,gnd)*1e-9
Co o gnd 5p
.ends
.subckt K_BAS40X a1 a2 k
D1 a1 k BAS40_HIGH
D2 a2 k BAS40_HIGH
.ends
"""
def wrong(w,a,b_,L,rev,stop=2.4e-3):
    """The maker states nothing about U214 while both inputs are more than 0.2 V above its supply. Here it is as wrong as it can be then, and for 23 us after that: w=1 it stays silent, w=0 it reports a reversal that is not there, (w,x): it changes from w to the other answer x after the step.
    rev: a reverse pulse of 3 A for 20 us that begins at this time after the step, or a DUT that turns into a stiff source of 5.5 V then."""
    e=lambda x:PRB(re.sub(r'(?m)^RVIN vin0 vin 0.05$',f'RVIN vin0 vinl 0.05\nLVIN vinl vin {L}\nRLV vinl vin 50',x).replace('K_BAS40C','K_BAS40X').replace('K_AIP3206','K_AIP3206X')+XWRONG(w if isinstance(w,int) else f'(time<{T+w[1]:.9g} ? {w[0]} : {1-w[0]})')); t0=T+(rev[0] if rev else 0)
    ld='' if not rev else f'IRV 0 out pwl(0 0 {t0} 0 {t0+5e-7} 3 {t0+20e-6} 3 {t0+20.5e-6} 0)\n' if rev[1]=='pulse' else f'VSW sw 0 pwl(0 0 {t0} 0 {t0+1e-7} 1)\nBSS out o9 I=V(out,o9)*(1e-9+20*V(sw))\nVS9 o9 0 5.5\n'
    return chan(f'tb21_wrong_{w if isinstance(w,int) else f"{w[0]}at{w[1]*1e6:g}"}_{a}_{L*1e9:g}_{"none" if not rev else f"{rev[1]}{rev[0]*1e6:g}"}_{stop*1e3:g}'.replace('.','p'),cc('0 10m')+ld,stop,5.0,'amm',f'pwl(0 {a} {T} {a} {T+1e-6} {b_})' if a!=b_ else a,10e-6,save=PIN+' v(amm_g) i(vs3)',tmax='50n' if stop<3e-3 else '100n',edit=e)
PART={l.split()[0]:l for l in CHNET.splitlines()}; STG=[PART[x.format(k)] for x in ('R{}94','R{}95','R{}96','R{}97','R{}98','C{}44','C{}45','XD{}14','XU{}14')]; assert PART[f'XD{k}14'].split()[-1]=='K_BAS40C'
def level(m,v,temp,slew,v12=12,v5=5.0,dv=0.3):
    """The detector stage alone: VREG held at v, the sense node and its buffer rise from there at slew (V/s). Returns the voltage between the inputs at rest and the level at which REV_N falls, both in mV."""
    t0=20e-3 if slew>1e3 else 2e-3; ts=t0+dv/slew*1.1+5e-6; L=[l.replace('K_BAS40C','K_BAS40X') for l in STG]
    d=run(PRE+f'tb21_level_{m}_{v}_{temp}_{slew:g}_{v12}_{v5}'.replace('.','p').replace('+',''),f""".include ../models/kicad.lib
.subckt K_BAS40X a1 a2 k
D1 a1 k BAS40{m}
D2 a2 k BAS40{m}
.ends
{chr(10).join(L)}
V12 v12 0 {v12}
V5 v5 0 {v5}
V3 v3 0 3.3
RREV v3 revn 1000
CREV revn 0 95p
VR vreg 0 {v}
VSS vs 0 pwl(0 {v} {t0} {v} {t0+dv/slew} {v+dv})
EA a1o 0 vs 0 1
.temp {temp}
.options method=gear reltol=1e-4 abstol=1e-13
.tran {min(1e-6,dv/slew/200)} {ts} {max(0,t0-1e-4)} {min(20e-6,dv/slew/200)}
.save v(vs) v(revn) v({INN}) v({INP})
""",refs=False)[0]
    t=d['time']; q=np.where((d['v(revn)']<1.65)&(t>=t0))[0]; r0=(d[f'v({INP})']-d[f'v({INN})'])[t<t0][-1]; return r0*1e3,(np.interp(t[q[0]],t,d['v(vs)'])-v)*1e3 if len(q) else 1e9,float(d['v(revn)'][t<t0].min())
def warm(v,temp,m):
    """The whole channel at rest with 200 nA, at temperature, with a clamp of model m."""
    return chan(f'tb21_warm_{v}_{temp}{m}'.replace('.','p'),'IL out 0 200n',6e-3,mode='amm',vin=v,vstart=v,cd=1e-6,tmax='5u',save=PIN+' v(amm_g)',edit=lambda b:b.replace('K_BAS40C','K_BAS40X')+f'.subckt K_BAS40X a1 a2 k\nD1 a1 k BAS40{m}\nD2 a2 k BAS40{m}\n.ends\n.temp {temp}\n')
NS=[(v,e,b) for v,e,b in ((0.8,0,0),(0.8,0,1),(0.8,1,0),(0.8,1,1),(1.8,0,1),(3.3,0,1),(5.0,0,1))]
LV=[(0.8,5.0,L,c) for L in (0,0.5e-6,1.5e-6) for c in (10e-6,100e-6)]+[(0.0,5.0,0.5e-6,10e-6),(0.8,3.3,0.5e-6,10e-6)]+[(a,5.0,L,10e-6,True) for a in (0.0,0.8) for L in (0.5e-6,1.5e-6)]
DN=[('amm',0),('amm',1),('src',0),('src',1)]; ST=[('33',1e-3,3.3),('08',1e-3,0.8),('5',1e-3,5.0),('light',1e-5,3.3)]
J=[(nosink,x) for x in NS]+[(live,x) for x in LV]+[(down,x) for x in DN]+[(stuck,x) for x in ST]
WM=[(v,x,m) for v in (0.8,3.3,5.0) for x,m in ((60,'_LEAK'),(60,''),(0,'_HIGH'))]; LE=[(m,v,x,s_,12,5.0) for m in ('','_LEAK') for v in (0.8,3.3,5.0) for x in (0,27,60) for s_ in (0.15e6,10)]+[('_LEAK',5.0,60,s_,11.4,4.95) for s_ in (0.15e6,10)]+[('_LEAK',5.0,60,s_,12.6,5.05) for s_ in (0.15e6,10)]
J+=[(warm,x) for x in WM]+[(level,x) for x in LE]
RV=[None,(5e-6,'pulse'),(20e-6,'pulse'),(60e-6,'pulse'),(20e-6,'source')]; WR=[(w,0.8,5.0,L,r) for L in (0.5e-6,1.5e-6) for r in RV for w in (1,0)]; WS=[(w,5.0,5.0,0.5e-6,(0,'source'),7e-3) for w in (1,0)]
WL=[(1,0.8,5.0,L,None,11e-3) for L in (0.5e-6,1.5e-6)]; WC=[((w,x),0.8,5.0,L,None) for L in (0.5e-6,1.5e-6) for w in (1,0) for x in (5e-6,14e-6,40e-6)]
AF=[(0.8,5.0,1.5e-6,10e-6,1e-2,11e-3),(0.8,5.0,1.5e-6,10e-6,1e-2,5e-3,True),(0.8,5.0,1.5e-6,1e-6,1e-2,5e-3),(0.8,5.0,1.5e-6,10e-6,2e-7,5e-3)]; BK=[(2e-5,1e-6,0.3),(3e-4,1e-6,0.3),(3e-4,10e-6,0.3),(1e-3,10e-6,0.3)]
SL=[(0.8,5.0,c,i) for c in (1e-6,10e-6,470e-6) for i in (2e-7,1e-2,0.5)]+[(5.0,3.3,c,i) for c,i in ((1e-6,2e-7),(1e-6,9e-4),(10e-6,1e-2),(10e-6,9e-3),(10e-6,5e-3),(1e-4,2e-7),(1e-4,0.05),(1e-4,0.09),(4.7e-4,0.2),(4.7e-4,0.4),(4.7e-4,0.45),(4.7e-4,0.47),(4.7e-4,0.5))]
J+=[(wrong,x) for x in WR+WS+WL+WC]+[(after,x) for x in AF]+[(back,x) for x in BK]+[(slow,x) for x in SL]
def drain(off):
    """The channel is off and the supply has been unplugged: C247 at the upper end of its tolerance, R285 1 % high, nothing else on VIN. off: the instrument has no power either."""
    return chan(f'tb21_drain_{off}','RL out 0 1meg',2.05,mode='amm',vin=0,vstart=5.0,rvin=1e12,ammen=0,bucken=0,outen=0,ic=False,off=bool(off),cd=1e-6,save=PIN,tmax='2m',sup=halt(4e-3),extra=f'.ic v(vin)=5 v({DMP})=5',edit=lambda b:re.sub(rf'(?m)^(R{k}85 \S+ \S+) \S+$',r'\g<1> 2222',damp(2.64e-4,0.12)(b)).replace('RVB vin 0 1meg','RVB vin 0 1e12'))
J+=[(drain,(o,)) for o in (0,1)]
R=pmap(J,int(os.environ.get('QPP_JOBS',24)))
for j,r in zip(J,R):
    if isinstance(r,Exception): print(j[1]); raise r
for (v,e,b),d in zip(NS,R):
    t=d['time']; i=avg(t,(v-d['v(vin)'])/20e-3,0.05,0.1); l=f'{v} V supply that cannot sink, 200 nA DUT, '+('ESR bank bypassed' if e else 'direct path')+(', worst tolerances' if b else '')
    C.add(l+': current that the supply has to give (negative would lift it)',i*1e6,'uA',5,600+v/2200*1e6); C.add('   the channel is still on at the end: gate voltage of the pass FET over the supply',(d['v(amm_g)']-d['v(vin)'])[-1],'V',5,None); C.add('   VIN over its setting after 0.1 s, highest',(d['v(vin)'][t>1e-3].max()-v)*1e3,'mV',None,2)
for (a,b_,L,c,*q),d in zip(LV,R[len(NS):]):
    w=d['time']>T; C.add(f'Supply steps from {a} to {b_} V, {L*1e6:g} uH lead, {c*1e6:g} uF'+(', 0 C, clamp diodes with the highest forward voltage' if q else '')+': highest voltage at the detector inputs (+5VA + 0.5 V allowed)',max(d[f'v({INN})'][w].max(),d[f'v({INP})'][w].max()),'V',None,5.45 if q else 5.35); C.add('   lowest',min(d[f'v({INN})'][w].min(),d[f'v({INP})'][w].min()),'V',-0.3,None)
for (m,o),d in zip(DN,R[len(NS)+len(LV):]): C.add(f'+5VA falls, +12VA stays, {"ammeter" if m=="amm" else "source"} at 5 V, enables {"go off with it" if o else "stay on"}: detector inputs above +5VA',max((d[f'v({x})']-d['v(v5)'])[d['time']>1.9e-3].max() for x in (INN,INP))*1e3,'mV',None,450)
E=len(NS)+len(LV)+len(DN)+len(ST)
for (v,x,m),d in zip(WM,R[E:]): C.add(f'At rest with 200 nA in ammeter mode at {v} V, {x} C'+(', leaky clamp' if m=='_LEAK' else ', clamp with the highest forward voltage' if m else '')+': lowest REV_N (falls when the detector acts)',d['v(revn)'][d['time']>1e-4].min(),'V',3.0,None); C.add('   gate voltage of the pass FET over the supply',(d['v(amm_g)']-d['v(vin)'])[-1],'V',5,None)
z=list(zip(LE,R[E+len(WM):E+len(WM)+len(LE)])); q=R[E+len(WM)+len(LE):]; r_wl,r_wc,r_af,r_bk,r_sl,r_dr=(q[a:b] for a,b in (lambda c:zip(c,c[1:]))(np.cumsum([len(WR+WS)]+[len(x) for x in (WL,WC,AF,BK,SL,(0,1))]))); q=q[:len(WR+WS)]; say={1:'silent',0:'reporting a reversal that is not there'}
for (w,a,b_,L,rev),d in zip(WR,q):
    t=d['time']; g=np.gradient(t); s=t>T; iv,io=path(d),d['i(vis)']
    l=f'0.8 to 5 V, {L*1e6:g} uH lead, '+('' if not rev else f'DUT feeds back 3 A for 20 us from {rev[0]*1e6:g} us, ' if rev[1]=='pulse' else f'DUT becomes a 5.5 V source after {rev[0]*1e6:g} us, ')+f'detector U214 {say[w]} while above its input range'
    C.add(l+': highest voltage at the detector inputs (5.5 V allowed)',max(d[f'v({x})'][s].max() for x in (INN,INP)),'V',None,5.5)
    C.add('   charge pushed back through the channel to VIN',-(np.minimum(iv,0)*g)[s].sum()*1e6,'uC',None,60); C.add('   highest reverse current out of the DUT',-io[s].min(),'A',None,6); C.add('   highest voltage at the VIN terminal (clamp 21 V, transistors 30 V)',d['v(vin)'][s].max(),'V',None,12)
for (w,*_),d in zip(WS,q[len(WR):]):
    t=d['time']; g=np.gradient(t); s=t>T+0.5e-3; iv,io=-d['i(vin0)'],d['i(vis)']
    C.add(f'5 V supply, DUT becomes a stiff 5.5 V source and stays, detector U214 {say[w]}: highest reverse current out of the DUT',-io[t>T].min(),'A',None,15); C.add('   average current pushed back into the supply later',-(iv*g)[s].sum()/g[s].sum()*1e3,'mA',None,20); C.add('   output flag for the event is up at the end',d['v(evt)'][-1],'V',2.5,None)
# ---- after a step, seen from the load
def seen(d,first,end=None):
    """Highest output, time above 5.5 V, output at the end, detector inputs."""
    t=d['time']; g=np.gradient(t); s=t>T; v=d['v(out)']; both=np.minimum(d[f'v({INN})'],d[f'v({INP})'])>5.2
    C.add(first+': highest output voltage',v[s].max(),'V',None,6.0); C.add('   time above 5.5 V',(g*(v>5.5))[s].sum()*1e3,'ms',None,3.0); C.add('   time with both detector inputs above their range',(g*both)[s].sum()*1e3,'ms',None,6.5)
    C.add('   highest voltage at the detector inputs (5.5 V allowed)',max(d[f'v({x})'][s].max() for x in (INN,INP)),'V',None,5.5); C.add('   highest voltage at the VIN terminal (clamp 21 V, transistors 30 V)',d['v(vin)'][s].max(),'V',None,12)
    if end: C.add('   output at the end of the run',v[-1],'V',4.9,end)
for (w,a,b_,L,*_),d in zip(WL,r_wl): seen(d,f'{a} to {b_} V, {L*1e6:g} uH lead, 10 uF, 10 mA, detector U214 silent while above its input range, 9 ms after the step',5.1)
for x,d in zip(AF,r_af): seen(d,f'{x[0]:g} to {x[1]:g} V in 1 us, {x[2]*1e6:g} uH lead, {x[3]*1e6:g} uF, '+('200 nA' if x[4]<1e-6 else '10 mA')+(', 0 C, clamp diodes with the highest forward voltage' if len(x)>6 else '')+f', {(x[5]-T)*1e3:g} ms after the step',5.1 if x[5]>1e-2 else None)
for (gp,c,i),d in zip(BK,r_bk): seen(d,f'5 V supply gone for {gp*1e6:g} us and back, 1.5 uH lead, {c*1e6:g} uF, {i:g} A')
for L in (0.5e-6,1.5e-6):
    y=[(x[0],d) for x,d in zip(WC,r_wc) if x[3]==L]; m=lambda f:max(f(d) for _,d in y)
    C.add(f'0.8 to 5 V, {L*1e6:g} uH lead, answer of U214 changes 5, 14 or 40 us after the step, both ways: highest voltage at the VIN terminal (clamp 21 V, transistors 30 V)',m(lambda d:d['v(vin)'][d['time']>T].max()),'V',None,12); C.add('   highest output voltage',m(lambda d:d['v(out)'][d['time']>T].max()),'V',None,6.0); C.add('   highest voltage at the detector inputs (5.5 V allowed)',m(lambda d:max(d[f'v({q})'][d['time']>T].max() for q in (INN,INP))),'V',None,5.5)
for l,d in zip(('Supply unplugged at 5 V, channel off: VIN after 1 s','   the same with the instrument switched off: VIN after 1 s'),r_dr): v_=lambda x:np.interp(x,d['time'],d['v(vin)']); C.add(l,v_(1.0),'V',None,1.2); C.add('   after 2 s',v_(2.0),'V',None,0.3)
# ---- slow changes
up=[(x,d) for x,d in zip(SL,r_sl) if x[1]>x[0]]; dn=[(x,d) for x,d in zip(SL,r_sl) if x[1]<x[0]]; g_=lambda d:np.gradient(d['time'])
C.add('Supply rises by 1 V per ms from 0.8 to 5 V, channel on, 1.5 uH lead, 1 to 470 uF, 200 nA to 0.5 A: highest output over the final supply voltage',max(d['v(out)'].max()-5 for _,d in up)*1e3,'mV',None,25); C.add('   lag: largest drop from the supply itself, at the far end of the lead (50 mohm), to the output (0.5 A and 470 uF, at up to 1 A)',max((np.clip(x[0]+(d['time']-T)*1e3,x[0],x[1])-d['v(out)'])[d['time']>T].max() for x,d in up)*1e3,'mV',None,200); C.add('   largest drop from the VIN socket to the output on the way',max((d['v(vin)']-d['v(out)'])[d['time']>T].max() for _,d in up)*1e3,'mV',None,150); C.add('   lowest output at the end',min(d['v(out)'][-1] for _,d in up),'V',4.9,None); C.add('   highest current from the supply, with that of the damping capacitor',max((-d['i(vin0)'])[d['time']>T].max() for _,d in up),'A',None,1.5)
C.add('   limiter active (FLT_N low)',max((g_(d)*(d['v(fltn)']<1.65))[d['time']>T].sum() for _,d in up)*1e6,'us',None,0); C.add('   event flag with 10 mA or more',max((g_(d)*(d['v(evt)']>1.65))[d['time']>T].sum() for x,d in up if x[3]>1e-3)*1e6,'us',None,0); C.add('   highest voltage at the detector inputs (specified up to 5.2 V)',max(d[f'v({q})'].max() for _,d in up for q in (INN,INP)),'V',None,5.2)
bq=[((np.maximum(-path(d),0)*g_(d))[d['time']>T].sum()*1e6,(np.maximum(-path(d),0))[d['time']>T].max()*1e3,x) for x,d in dn]; print('    supply falls, 1 V per ms: load, returned through the channel:',[f'{x[2]*1e6:g} uF {x[3]:g} A: {q:.1f} uC, {i:.0f} mA' for q,i,x in bq])
C.add(f'Supply falls by 1 V per ms from 5 to 3.3 V, {len(dn)} loads around the current that their capacitors give back: highest current back through the channel, in pulses of about 1 us (the 16 uF at VREG, up to 0.15 V over VIN, give their charge to C247 behind 0.12 ohm)',max(q[1] for q in bq),'mA',None,1100); C.add('   highest current out of the load meanwhile',max(np.maximum(-d['i(vis)'],0)[d['time']>T].max() for _,d in dn)*1e3,'mA',None,300); C.add(f'   charge back through the channel, most (at {max(bq)[2][2]*1e6:g} uF and {max(bq)[2][3]:g} A)',max(bq)[0],'uC',None,80); C.add('   charge that the damping capacitor gives back to the supply (220 uF times the change)',max(((np.maximum(d['i(vin0)'],0)*g_(d))[d['time']>T].sum()*1e6-0) for _,d in dn),'uC',None,450); C.add('   output never above where it began by more than',max(d['v(out)'][d['time']>T].max()-5 for _,d in dn)*1e3,'mV',None,10)
for v in (0.8,3.3,5.0):
    q=[r for l,r in z if l[1]==v]; C.add(f'Detector alone at {v} V, 0 to 60 C, normal and leaky clamp'+(', rails 1 % and 5 % off' if v==5 else '')+': input voltage at rest, least',min(r[0] for r in q),'mV',20,None)
    for f_,n in ((0.15e6,'0.15 V/us'),(10,'slow rise')): y=[r[1] for l,r in z if l[1]==v and l[3]==f_]; C.add(f'   VSNS over VREG at which it acts, {n}: least',min(y),'mV',15,None); C.add('      most',max(y),'mV',None,125)
for (tag,i,v),d in zip(ST,R[len(NS)+len(LV)+len(DN):E]):
    t=d['time']; z=T+1.2e-3; ev=d['v(evt)']; l=f'Ammeter at {v} V, {i*1e3:g} mA, reverse pulse of 3 A for 3 us, restart by the EVT rule'; w=t>z+1e-4
    C.add(l+': the flag calls for it, high in the last millisecond before',100*np.average((ev>1.65)[(t>z-1e-3)&(t<z)],weights=np.gradient(t)[(t>z-1e-3)&(t<z)]),'%',99,None); C.add('   highest current from the supply during the restart',(-d['i(vin0)'])[w].max(),'A',None,10)
    if i<1e-4: C.add('   DUT still above the supply: the flag comes back, the next restart follows',ev[-1],'V',2.5,None); C.add('   current that the channel takes from the DUT then',-d['i(vis)'][-1]*1e3,'mA',None,1); continue
    C.add('   current of the DUT flows again at the end',d['i(vis)'][-1]*1e3,'mA',0.95*i*1e3,1.05*i*1e3); C.add('   event flag gone',ev[-1],'V',None,0.5); C.add('   output at the end',d['v(out)'][-1],'V',0.97*v,1.01*v)
f,ax=fig(2,h=2.2,sharex=False); d=R[len(NS)+2]; t=(d['time']-T)*1e6; w=(t>-2)&(t<60); ax[0].plot(t[w],d['v(vs)'][w],color=S[0],label='Sense node'); ax[0].plot(t[w],d[f'v({INN})'][w],color=S[1],label='Detector input -'); ax[0].plot(t[w],d[f'v({INP})'][w],color=S[3],label='Detector input +'); ax[0].legend(ncol=3); ax[0].set_ylabel('V'); ax[0].set_xlabel('Time after the supply steps from 0.8 to 5 V, 0.5 uH lead (us)')
for x,c in ((1,S[0]),(3,S[1])): d=R[x]; ax[1].plot(d['time']*1e3,(d['v(vin)']-NS[x][0])*1e3,color=c,label=['direct path','ESR bank bypassed'][NS[x][1]])
ax[1].legend(); ax[1].set_ylabel('VIN - setting (mV)'); ax[1].set_xlabel('Time (ms), 0.8 V supply that cannot sink, 200 nA, worst tolerances'); save(f,'tb21_detector','Reverse detector: input range and what its bias does to a weak supply')
sys.exit(0 if C.save() else 1)
