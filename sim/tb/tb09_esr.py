"""Battery ESR emulation, judged at the output terminal: setting grid of rule 11 for units with every path resistance, static resistance, pulsed droop dV = I x R, stability into 10-470 uF up to 220 ohm.
Some static and pulse runs use burden compensation at settings for which rule 11 keeps it off: they test the circuit, not a way to use the instrument.
The resistance at the terminal is the bank plus what is always in series with it: the shunt path in use and the output switch. The firmware subtracts that part from the wanted value."""
import sys,os; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),".."))
from bench import *; from style import *
import fw_rules as fw
C=Checks('tb09_esr'); wa=lambda d,k,a,b: avg(d['time'],d[k],a,b)
def term(c,r,bc): return esr_of(c)+fixed(r,bc)
# the setting grid with rule 11 itself (fw.setting): the calibrated path of the unit, 50 to 65 mohm, and what compensation leaves of it, 3.5 to 18.5 mohm and 1 mohm of divider tolerance each way
VSET=(0.8,3.0,3.7,4.2,5.0); UN=[(z,z-fw.COMP+e) for z in (0.050,0.052,0.0535,0.055,0.0565,0.058,0.061,0.063,0.065) for e in (-1e-3,0,1e-3)]
def grid(z,left,v):
    y=np.sort(fw.CODE_R)+z; k=(y[1:]-y[:-1])/(y[1:]+y[:-1])>0.018; mid=((y[1:]+y[:-1])/2)[k]   # the middle of every gap that is wider than the 2 % of the rule: the worst wish there
    return [(x,fw.setting(x,v,z,left)) for x in np.r_[np.arange(66,1000)/1000,np.geomspace(1,10,300),np.geomspace(10.01,220,100),mid[(mid>1)&(mid<220)]]]
G=[((z,l,v),x,q) for (z,l,v),r in ((j,grid(*j)) for j in ((z,l,v) for z,l in UN for v in VSET)) for x,q in r]; e_=lambda y:max(abs(q[1]/x-1) for _,x,q in y)*100
for a,b,lim in ((0.12,1,2.01),(1,10,3.4),(10,50,9.7),(50,220,38)): y=[g for g in G if a-1e-9<=g[1]<=b and g[2]]; C.add(f'Setting grid of rule 11 at the terminal, {len(UN)} units, setpoints 0.8 to 5 V, {a:g} to {b:g} ohm: largest gap to the wanted value',e_(y),'%',None,lim); C.add('   settings that need burden compensation or are refused',sum(q is None or q[2] for _,x,q in G if a-1e-9<=x<=b),'',None,0,'d')
y=[g for g in G if 0.0749<g[1]<0.1199 and g[0][2]<4.5]; C.add('   0.075 to 0.119 ohm, with compensation where the unit needs it, setpoints up to 4.2 V: largest gap',e_([g for g in y if g[2]]),'%',None,2.01); C.add('   settings that are refused',sum(q is None for *_,q in y),'',None,0,'d')
# real units: resistors within their tolerance (1 %, the 47 ohm part 5 %), switches of 12 to 25 mohm, path of 50 to 65 mohm. The steps between their settings follow from their own branches
rng_=np.random.default_rng(1); TL=np.full(12,0.01); TL[9]=0.05; GAP={}; LOW=[]; bad_=0
for k in range(304):
    if k<4: g_=1/(fw.RBR*(1+(1 if k&1 else -1)*TL)+fw.RF*(1.5 if k&2 else 0.7)); z=0.065 if k&1 else 0.05
    else: g_=1/(fw.RBR*(1+rng_.uniform(-1,1,12)*TL)+fw.RF*rng_.uniform(0.7,1.5,12)); z=rng_.uniform(0.05,0.065)
    y=np.sort(1/(fw.CODES@g_))+z; m=(y[1:]+y[:-1])/2; q=(y[1:]-y[:-1])/(y[1:]+y[:-1]); LOW.append(0.99*(y[0]-fw.COMP+1e-3))
    for a,b in ((0.13,1),(1,10),(10,50),(50,220)):
        w=(m>a)&(m<=b); j=np.where(w)[0][np.argmax(q[w])]; GAP[a]=max(GAP.get(a,0),q[j]); r=fw.setting(m[j],3.0,z,None,g_)[1]; bad_+=abs(abs(r/m[j]-1)-q[j])>1e-6 and q[j]>0.02
C.add('Real units, 304 with resistors within their tolerance and switches of 12 to 25 mohm, 0.13 to 1 ohm: largest step from a wanted value to the next setting (the rule itself accepts 2 %)',GAP[0.13]*100,'%',None,2.0)
for a,b,lim in ((1,10,4.0),(10,50,10.5),(50,220,39)): C.add(f'   {a} to {b} ohm',GAP[a]*100,'%',None,lim)
C.add('   lowest value that every one of them reaches with compensation',max(LOW)*1e3,'mohm',None,80); C.add('   worst wishes where rule 11 does not take the nearest setting',bad_,'',None,0,'d')
print('    lowest setting of a unit of 50, 56.5 and 65 mohm: without compensation',[min(x for (z,l,v),x,q in G if z==u and q and not q[2]) for u in (0.05,0.0565,0.065)],'with it, up to 4.2 V',[min(x for (z,l,v),x,q in G if z==u and l==z-fw.COMP and v<4.5 and q) for u in (0.05,0.0565,0.065)],'at 5 V',[min(x for (z,l,v),x,q in G if z==u and l==z-fw.COMP and v==5 and q) for u in (0.05,0.0565,0.065)])
UP=np.array([61e-6,61e-3/75.8,61e-3/6.25,61e-3/0.528])   # current at which ranges 1..4 hand over to the next one
def use(i): return 1+int((UP<i).sum())                    # range in use at a rising current i
V0=3.8
def static(r,bc):
    """1 mA, then a load current; the open-circuit value is the regulator node at rest."""
    hi=min(1.0,1.6/r); k=use(hi); c=esr_term(r,k,bc); T=3e-3 if not bc else 8e-3; w=max(4e-3 if not bc else 12e-3,8*r*10e-6)
    d=chan(f'tb09_dc_{r:g}_{bc}',cc(f'0 1e-3 {T} 1e-3 {T+1e-5} {hi}'),T+w,vset=V0,bc=12*bc,cd=10e-6,esrcode=c,tmax='1u'); t=d['time']; a,b=T+w-1e-3,T+w
    v0=wa(d,'v(vreg)',T-5e-4,T-2e-5)-(bc*(1-BRES)*(wa(d,'v(vreg)',T-5e-4,T-2e-5)-wa(d,'v(vs)',T-5e-4,T-2e-5))); i=wa(d,'i(vis)',a,b)
    return r,bc,term(c,int(round(avg(t,rng(d).astype(float),a,b))),bc),(v0-wa(d,'v(out)',a,b))/i,i
SHOWN=[(r,0) for r in (0.06,0.12,0.15,0.3,0.5,1,2,5,10,30,100,220)]+[(r,1) for r in (0.066,0.08,0.1,0.15,0.5,1,10,100)]
# name, open-circuit voltage, wanted resistance, DUT capacitor, pulse current, length, idle current, compensation
PULSE=[('Coin cell, 3.0 V 10 ohm, 15 mA x 3 ms',3.0,10,10e-6,0.015,3e-3,10e-6,0),('Two alkaline cells, 3.0 V 0.5 ohm, 500 mA x 2 ms',3.0,0.5,47e-6,0.5,2e-3,20e-6,0),
('Li-ion cell, 3.8 V 150 mohm, 1 A x 0.6 ms',3.8,0.15,10e-6,1.0,0.6e-3,1e-3,0),('Li-ion pouch, 3.8 V 70 mohm, 1 A x 8 ms, burden compensation on',3.8,0.07,10e-6,1.0,8e-3,1e-3,1),('Aged Li-ion cell, 3.8 V 1 ohm, 1 A x 2 ms',3.8,1.0,100e-6,1.0,2e-3,1e-3,0)]
def pulse(n,v,r,cd,i,w,i0,bc,t0=6e-3):
    c=esr_term(r,use(i),bc); return chan(n,cc(f'0 {i0} {t0} {i0} {t0+2e-6} {i} {t0+w} {i} {t0+w+2e-6} {i0}'),t0+w+3e-3,vset=v,cd=cd,bc=12*bc,esrcode=c,tmax='500n'),t0
CD=(10e-6,47e-6,100e-6,470e-6)
ST=[(r,bc,cd,1.0 if r<2 else 0.2) for r,bc in ((0.06,0),(0.112,0),(0.3,0),(1,0),(10,0),(0.02,1),(0.07,1),(0.3,1)) for cd in CD]
def stab(r,bc,cd,i):
    c=esr_term(r,use(i),bc); tau=max((esr_of(c)+0.06)*cd,2e-5); w=max(8*tau,1e-3 if not bc else 10e-3); t0=max(3e-3 if not bc else 6e-3,4*tau)
    d=chan(f'tb09_st_{r:g}_{bc}_{cd*1e6:g}',cc(f'0 1e-3 {t0} 1e-3 {t0+1e-6} {i}'),t0+w,vset=V0,cd=cd,esr=0.005,bc=12*bc,esrcode=c,tmax='500n' if w<3e-3 else '2u'); return d,t0,w
# 30, 100 and 220 ohm into 470 uF take up to 0.8 s: the range clock runs 40 times slower there, which delays the range steps by 0.2 ms at most
SLOW=[(30,0.05),(100,0.015),(220,0.007)]
slow=lambda b: re.sub(r'(?m)^VCK rclk .*$','VCK rclk 0 pulse(0 3.3 10u 5n 5n 100u 200u)',re.sub(r'(?m)^VDS dstb .*$','VDS dstb 0 pulse(0 3.3 580u 5n 5n 200u 800u)',b))
def long(r,i):
    c=esr_term(r,use(i),0); w=8*term(c,use(i),0)*470e-6; t0=2e-3; d=chan(f'tb09_long_{r:g}',cc(f'0 1e-6 {t0} 1e-6 {t0+1e-6} {i}'),t0+w,vset=V0,cd=470e-6,esr=0.005,esrcode=c,tmax='20u',sup=slow); return d,t0,w,term(c,use(i),0)
# a setting is right for one range only: small pulses would stay in a lower range with more shunt resistance. The range lock holds the 50 mohm range
LK=[(0,0,0.1),(1,0,0.1),(1,0,1.0),(1,1,0.1),(1,1,1.0)]   # lock, compensation, pulse current
def lock(on,bc,i):
    c=esr_term(0.15,5,bc); d=chan(f'tb09_lock_{on}_{bc}_{i:g}'.replace('.','p'),cc(f'0 1m 6m 1m 6.001m {i} 14m {i}'),14e-3,vset=V0,cd=10e-6,esrcode=c,bc=12*bc,lock=12*on,tmax='500n'); a=wa(d,'v(out)',5.5e-3,5.95e-3); f=lambda x,y:(a-wa(d,'v(out)',x,y))/(i-1e-3)
    return f(6.15e-3,6.25e-3),f(7.5e-3,8e-3) if not bc else f(13.5e-3,14e-3),d
# range locked, almost no load, large load capacitor: the least damped state of the regulator. A pulse and its end must not make the output ring
QU=[(v,r,cd) for v,r in ((0.8,0.112),(1.2,0.112),(3.8,0.15)) for cd in (100e-6,470e-6)]
def quiet(v,r,cd):
    c=esr_term(r,5,0); d=chan(f'tb09_quiet_{v:g}_{cd*1e6:g}'.replace('.','p'),cc('0 10u 8m 10u 8.001m 0.1 18m 0.1 18.001m 10u'),34e-3,vset=v,cd=cd,esr=0.005,esrcode=c,lock=12,tmax='2u'); t=d['time']; o=d['v(out)']
    a=wa(d,'v(out)',7e-3,7.9e-3); b=wa(d,'v(out)',16e-3,17.9e-3); on=(t>8.05e-3)&(t<17.9e-3); off=t>18.05e-3
    st=lambda x,y,z: abs(o[(t>x)&(t<y)]-z).max()*1e3; return (b-o[on].min())*1e3,(o[off].max()-a)*1e3,max(st(11e-3,17.9e-3,b),st(21e-3,34e-3,a)),(a-b)/(0.1-10e-6)  # o[(t>6e-3)&(t<7.9e-3)])*1e3,(a-b)/(0.1-10e-6)
# rule 16 in the circuit: the branches one by one, the first two together, without and with compensation, bypass off, range locked. The resistors of this unit are not the nominal ones
RCAL=np.array([0.1,0.2,0.39,0.75,1.5,3.3,6.2,12,24,47,100,220]); DEV=(0.01,-0.01,0.007,-0.01,0.01,-0.008,0.01,0.01,-0.01,0.005,-0.01,0.01); MORE=np.array([4e-3,0,4e-3,0,0,4e-3]+[0]*6); WISH=(0.075,0.08,0.09,0.1,0.11,0.12,0.13,0.15,0.2,0.3,0.5,1.0,2.0,3.3,10.0,35.5,100.0,220.0)
def unit_(b):
    for k in range(12):
        n=0
        for r,share in ((601+k,1.0),(639,0.0)) if k==4 else ((601+k,1.0),):   # branch 5 is two parts in series
            b,m=re.subn(rf'(?m)^(R{r} \S+ \S+) (\S+)$',lambda q:f'{q[1]} {float(q[2])*(1+DEV[k])+(MORE[k] if share else 0):g}',b); n+=m
        assert n==(2 if k==4 else 1),(k,n)
    return b
def cal(tag,br,i,bc,r=0.0):
    """What a fixture sees: the voltage at the terminal without load and with its own current i, once the reading is stable. r: rough resistance, for the time that 10 uF at the terminal need (ten time constants). The current inside of the instrument is not used."""
    T=2e-3; w=(0.012 if bc else 0.005)+10*r*10e-6; d=chan('tb09_cal_'+tag,cc(f'0 0 {T} 0 {T+1e-5} {i}'),f'{T+w:g}',vset=3.3,bc=12*bc,cd=10e-6,esrcode=[0]+[int(k in br) for k in range(1,13)],lock=12,tmax='1u',edit=unit_); e=d['time'][-1]
    return (wa(d,'v(out)',T-5e-4,T-2e-5)-wa(d,'v(out)',e-1e-3,e))/i,i
CAL=[(f'b{k}',(k,),min(1.0,1.5/RCAL[k-1]),0,RCAL[k-1]) for k in range(1,13)]+[('both',(1,2),1.0,0),('both_c',(1,2),1.0,1)]
def go(kind,*a): return dict(c=cal,s=static,p=pulse,t=stab,l=long,k=lock,q=quiet)[kind](*a)
jobs=[('c',)+x for x in CAL]+[('q',)+x for x in QU]+[('l',)+x for x in SLOW]+[('k',)+x for x in LK]+[('s',)+x for x in SHOWN]+[('p',f'tb09_pulse_{k}')+p[1:] for k,p in enumerate(PULSE)]+[('t',)+x for x in ST]
part=os.environ.get('QPP_PART')   # for trying one kind of test: s, p, t or l
jobs=[j for j in jobs if not part or j[0] in part]
R=pmap([(go,j) for j in jobs],16)
for j,r in zip(jobs,R):
    if isinstance(r,Exception): print(j); raise r
got=lambda k:[(j[1:],r) for j,r in zip(jobs,R) if j[0]==k]
import csv
A=[r for _,r in got('s')]
if got('c'):
    P0=[r[0] for _,r in got('c')]; bcal=fw.calibrate(P0[:12],P0[12],P0[13]); print('    calibration at the terminal: path %.2f mohm, with compensation %.2f mohm, branches'%(bcal[0]*1e3,bcal[1]*1e3),np.round(1/bcal[2],4))
    real=RCAL*np.array([1+x for x in DEV])   # the resistors of this unit
    C.add('Calibration of rule 16, from readings at the terminal alone, on a unit with resistors up to 1 % off and 4 mohm more in three branches: largest error of a branch',max(abs((1/bcal[2]-fw.RF-MORE)/real-1))*100,'%',None,1.5); C.add('   path of the unit',bcal[0]*1e3,'mohm',50,65); C.add('   what compensation leaves of it',bcal[1]*1e3,'mohm',3.5,18.5)
    X=[(w,fw.setting(w,3.3,bcal[0],bcal[1],bcal[2])) for w in WISH]; X=[(w,q) for w,q in X if q]; Y=pmap([(cal,(f'set_{w*1e3:g}'.replace('.','p'),q[0],min(1.0,q[4],1.5/w),int(q[2]),w)) for w,q in X],12)
    for y in Y:
        if isinstance(y,Exception): raise y
    for (w,q),y in zip(X,Y): print(f'    wanted {w*1e3:.4g} mohm: branches {q[0]}, compensation {int(q[2])}, reported {q[1]*1e3:.2f}, measured {y[0]*1e3:.2f} mohm at {y[1]:.3g} A')
    for l,c_ in (('without compensation',False),('with compensation',True)):
        z=[(w,q[1],y[0]) for (w,q),y in zip(X,Y) if q[2]==c_]; C.add(f'   {len(z)} settings of rule 11 with that calibration, {min(x[0] for x in z):g} to {max(x[0] for x in z):g} ohm, {l}: resistance in the circuit against what the instrument reports',max(abs(x[2]/x[1]-1) for x in z)*100,'%',None,1.0 if not c_ else 2.0); C.add('   against the wanted value, up to 10 ohm',max(abs(x[2]/x[0]-1) for x in z if x[0]<=10)*100,'%',None,4.0)
if A:
    with open(os.path.join(OUT,PRE+'tb09_static.csv'),'w',newline='') as f: csv.writer(f).writerows([('wanted_ohm','compensation','calculated_ohm','measured_ohm','current_A')]+[[f'{x:.5g}' for x in a] for a in A])
    for a in A: print('   wanted %.4g compensation %d calculated %.5g measured %.5g at %.3g A'%a)
    for bc,t in ((0,'compensation off'),(1,'compensation on')):
        q=[a for a in A if a[1]==bc]; C.add(f'Resistance at the terminal up to 1 ohm, {t}: largest distance from the calculated value',max(abs(a[3]-a[2]) for a in q if a[0]<=1)*1e3,'mohm',None,5); C.add(f'Resistance at the terminal above 1 ohm, {t}: largest distance from the calculated value',max(abs(a[3]/a[2]-1) for a in q if a[0]>1)*100,'%',None,2)
    C.add('Lowest resistance at the terminal, bank bypassed, compensation off',A[0][3]*1e3,'mohm',None,65)
P_=[r for _,r in got('p')]
for p,(d,t0) in zip(PULSE,P_):
    _,v,r,cd,i,w,i0,bc=p; a=(t0-2e-4,t0-1e-5); b=(t0+w-0.15*w,t0+w-1e-5); idle=wa(d,'v(out)',*a); on=wa(d,'v(out)',*b); ii=wa(d,'i(vis)',*b); v0=wa(d,'v(vreg)',*a)-bc*(1-BRES)*(wa(d,'v(vreg)',*a)-wa(d,'v(vs)',*a))
    print(f'    {p[0]}: open circuit {v0:.4f} V, idle {idle:.4f} V, end of pulse {on:.4f} V, dV from open circuit {(v0-on)*1e3:.1f} mV, I x R {ii*r*1e3:.1f} mV')
    C.add(p[0]+': terminal voltage against open circuit minus I x R wanted',(on-(v0-ii*r))*1e3,'mV',-max(5,40*ii*r),max(5,40*ii*r)); C.add('   terminal voltage at idle against open circuit',(idle-v0)*1e3,'mV',-65,1)
Q_=got('q')
if Q_:
    for a,x in Q_: print('    locked, 10 uA to 100 mA and back, %g V, %g ohm, %g F: dip below the final value %.2f mV, rise above the idle value %.2f mV, distance from the final values later than 3 ms %.2f mV, resistance %.1f mohm'%(a+x[:3]+(x[3]*1e3,)))
    C.add('Range locked, 10 uA to 100 mA and back, 100 and 470 uF, 0.8 to 3.8 V: largest dip below the final value',max(x[0] for _,x in Q_),'mV',None,25); C.add('   largest rise above the idle value after the pulse',max(x[1] for _,x in Q_),'mV',None,25); C.add('   still away from the final value 3 ms after an edge',max(x[2] for _,x in Q_),'mV',None,2)
worst=0; ring=0; end=0; T_=got('t')
for (r,bc,cd,i),(d,t0,w) in T_:
    t=d['time']; v=d['v(out)']; vr=d['v(vreg)']; e=t>t0+0.9*w; fin=avg(t,v,t0+0.9*w,t0+w); un=(fin-v[t>t0].min())*1e3; mv=(vr[e].max()-vr[e].min())*1e3; pp=(v[e].max()-v[e].min())*1e3
    worst=max(worst,un); ring=max(ring,mv); end=max(end,pp); print(f'    R={r:g} compensation {bc} C={cd*1e6:g}uF I={i}: undershoot below the final value {un:.1f} mV, movement over the last 10 % {pp:.2f} mV (regulator node {mv:.2f})')
if T_: C.add('10-470 uF, 20 mohm to 10 ohm: worst undershoot past the settled droop',worst,'mV',None,260); C.add('10-470 uF, 20 mohm to 10 ohm: movement of the regulator when settled',ring,'mV',None,3); C.add('10-470 uF, 20 mohm to 10 ohm: movement of the terminal when settled',end,'mV',None,3)
L_=got('l')
for (r,i),(d,t0,w,rt) in L_:
    t=d['time']-t0; v=d['v(out)']; ii=wa(d,'i(vis)',t0+0.95*w,t0+w); v0=wa(d,'v(vreg)',t0-5e-4,t0-1e-5); fin=avg(t,v,0.98*w,w); C.add(f'{r:g} ohm into 470 uF after eight time constants ({w*1e3:.0f} ms): resistance at the terminal',(v0-fin)/ii,'ohm',rt*0.98,rt*1.02)
    un=(fin-v[t>0].min())*1e3; C.add('   undershoot past the final value',un,'mV',None,5); m=(v0-np.interp(rt*470e-6,t,v))/(v0-fin); C.add('   part of the droop reached after one time constant (0.632 for a pure R and C)',m,'',0.58,0.68)
K_=got('k')
for (on,bc,i),(a,b,d) in K_:
    l=f'150 mohm setting, 1 mA to {i*1e3:g} mA'+(', burden compensation on' if bc else ''); r=b   # settled value: 1.5 ms after the edge, with compensation 7.5 ms (1 ms filter of the setpoint)
    if on: C.add(l+', range lock on: incremental resistance',r*1e3,'mohm',140,160); C.add('   extra dip 0.2 ms after the edge while the regulator catches up',(a-b)*(i-1e-3)*1e3,'mV',None,70 if bc else 25); C.add('   range during the whole pulse',float(rng(d)[d['time']>5e-3].min()),'',5,5)
    else: print(f'    {l}, range lock off: {r*1e3:.0f} mohm, because the pulse stays in a lower range (firmware rule: lock the range while a bank is in use)')
if part: sys.exit(0 if all(r[-1]=='PASS' for r in C.rows) else 1)
f,ax=fig(5,h=1.7,sharex=False)
for a,p,(d,t0) in zip(ax,PULSE,P_):
    t=(d['time']-t0)*1e3; k=(t>-0.5)&(t<p[5]*1e3+2); a.plot(t[k],d['v(out)'][k],label='VOUT'); a.set_title(p[0]+f', {p[3]*1e6:g} uF at the DUT'); a.set_ylabel('V'); limit(a,p[1]-p[4]*p[2],'open-circuit value minus I x R')
ax[-1].set_xlabel('Time (ms)'); save(f,'tb09_esr_pulse','ESR emulation: pulsed droop at the terminal follows I x R')
f,ax=fig(6,h=1.7,sharex=False)
for a,(r,bc) in zip(ax,((0.06,0),(0.07,1),(0.3,0),(1,0),(10,0))):
    for (rr,b,cd,i),(d,t0,w) in [z for z in T_ if z[0][0]==r and z[0][1]==bc]:
        t=(d['time']-t0)*1e3; k=(t>-0.1)&(t<(6 if r>=1 or bc else 1)); a.plot(t[k],d['v(out)'][k],label=f'{cd*1e6:g} uF',color=S[CD.index(cd)])
    a.set_title(f'{r*1e3:g} mohm'*(r<1)+f'{r:g} ohm'*(r>=1)+(' with burden compensation' if bc else '')+f', step to {1 if r<2 else 0.2:g} A'); a.set_ylabel('V')
for ((r,i),(d,t0,w,rt)),c in zip(L_,S): t=(d['time']-t0)*1e3; ax[5].plot(t,d['v(out)'],label=f'{r:g} ohm, {i*1e3:g} mA',color=c)
ax[5].set_title('470 uF behind high resistances'); ax[5].legend(ncol=3); ax[5].set_ylabel('V')
ax[0].legend(ncol=4,loc='upper right',bbox_to_anchor=(1,1.35)); ax[-1].set_xlabel('Time after the load step (ms)'); save(f,'tb09_esr_stability','ESR emulation into 10-470 uF: no ringing')
sys.exit(0 if C.save() else 1)
