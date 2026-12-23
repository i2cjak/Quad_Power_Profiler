"""Current accuracy over part tolerances, 3000 random channels: as built, after the factory calibration, and with +-10 K drift afterwards.
Every reading that calibration or a measurement uses is rounded to the 62.5 uV step of the converter and carries its own linearity error.
Resistor values are read from the KiCad channel sheet; tolerances and drifts are the data-sheet limits of the fitted parts, drawn evenly between the limits."""
import sys,os; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
from qsim import *; from style import *
import static
C=Checks('tb14_accuracy'); C.tb='tb14_accuracy'; rnd=np.random.default_rng(20261222); N=3000
val=lambda r:float(static.CH[r].split()[-1].lower().replace('meg','e6'))
u=lambda lim,shape=(N,):rnd.uniform(-lim,lim,shape)
# reference, relative tolerance, drift in ppm/K (RT series 0.1 %, 25 ppm; 6.8 ohm 1 %, 200 ppm; 0.56 ohm 1 %, taken as 300 ppm; 50 mohm 1 %, 50 ppm)
RES={'R250':(1e-3,25),'R251':(1e-3,25),'R252':(1e-2,200),'R253':(1e-2,300),'R254':(1e-2,50),'R203':(1e-3,25),'R205':(1e-3,25),'R209':(1e-3,25),'R210':(1e-3,25),'R211':(1e-3,25),'R214':(1e-3,25)}
R0={r:val(r)*(1+u(t)) for r,(t,_) in RES.items()}; TC={r:u(p*1e-6) for r,(_,p) in RES.items()}
RON=[None]+[x*(1+u(0.25)) for x in (0.0183,0.0183,0.0183)]+[rnd.uniform(0.0034,0.0085,N)]   # range FETs at 7 V gate drive: AO3404A 18.3 mohm +-25 %, AON7544 between its typical value at 10 V (3.4 mohm) and its limit at 4.5 V (8.5 mohm); +0.4 %/K with temperature
RTYP=(0.0183,0.0183,0.0183,0.0048)
VOA,VOB=u(25e-6),u(25e-6); DA,DB=u(0.5e-6),u(0.5e-6)      # OPA2192 offset and drift
VOT,DT=u(1.6e-3),u(1.5e-6)                                 # TLV9062 offset and drift
VR,DR=4.096*(1+u(2e-3)),u(75e-6)                           # REF3040
OFS,DOF=0.2*(1+u(0.01)),u(50e-6); OBUF=u(1.6e-3)           # offset tap and its buffer
LSB=4.096/65536; LEAK=rnd.uniform(0.1e-9,10e-9,N) # converter linearity limit; clamp-diode and FET leakage at 5 V, doubling every 10 K (assumed, checked by zero calibration)
def ina(i,v,r,dT,leak=1):
    """Voltage the converter reports (in units of a perfect 4.096 V reference) for load current i, output v, range r."""
    q=lambda n:R0[n]*(1+TC[n]*dT); g=1/q('R250')
    for k,n in enumerate(('R251','R252','R253','R254'),1):
        if r>k: g=g+1/(q(n)+RON[k]*(1+0.004*dT))
    it=i+leak*LEAK*v/5*2**(dT/10); vb=it/g; a1=v+VOA+DA*dT; b=a1+(v+vb+VOB+DB*dT-a1)*(1+q('R205')/q('R203'))
    of=OFS*(1+DOF*dT)+OBUF; p=(b/q('R209')+of/q('R211'))/(1/q('R209')+1/q('R211'))+VOT+DT*dT; k=q('R214')/q('R210'); o=p*(1+k)-a1*k
    return np.clip(o,0,4.096)*4.096/(VR*(1+DR*dT))
RNG=[(1,1e-7,6.0e-5),(2,3.9e-5,8.0e-4),(3,4.7e-4,9.7e-3),(4,5.6e-3,0.115),(5,6.0e-2,1.0)]
Rnom=[1/sum(1/x for x in [val('R250')]+[val(n)+RTYP[m] for m,n in enumerate(('R251','R252','R253','R254'))][:k]) for k in range(5)]; G=50.667
V=(0.8,3.3,5.0); T0={}
def raw(i,v,r,dT): return (ina(i,v,r,dT)-0.2)/G/Rnom[r-1]
# calibration at 25 C: zero with nothing connected at 0.8 V and 5 V, then one full-scale current per range at 3.3 V
def adc(x): return np.round((x+u(2.5)*LSB)/LSB)*LSB   # one converter reading: a linearity error drawn for this code, then rounding. Averaging many samples removes noise but not this, taken as the worst case (without noise nothing averages the rounding out either)
# Isolated zeros (state CAL: regulator on, output switch off, range tag checked, clocks stopped): one stored reading per voltage at calibration, one new reading per voltage later
ISO0={v:adc(ina(0,v,1,0,0)) for v in (0.8,5.0)}; ISO={x:{v:adc(ina(0,v,1,x,0)) for v in (0.8,5.0)} for x in (-10,10)}
Z={(r,v):adc(ina(0,v,r,0)) for r,_,_ in RNG for v in (0.8,5.0)}; FS={r:adc(ina(RNG[r-1][2],3.3,r,0)) for r,_,_ in RNG}
def cal(i,v,r,dT,again=False):
    """again: the isolated zeros at 0.8 V and 5 V were read once more at the present temperature and compared with the stored ones, like for like; between them the change is interpolated. That renews the amplifier part of the zero, not the leakage at the terminal."""
    z=Z[r,0.8]+(Z[r,5.0]-Z[r,0.8])*(v-0.8)/4.2; z3=Z[r,0.8]+(Z[r,5.0]-Z[r,0.8])*2.5/4.2; ifs=RNG[r-1][2]; k=ifs/(FS[r]-z3); d=0
    if again: c0,c1=(ISO[dT][x]-ISO0[x] for x in (0.8,5.0)); d=c0+(c1-c0)*(v-0.8)/4.2
    return (adc(ina(i,v,r,dT))-z-d)*k
f,ax=fig(1,h=3.4); worst={}
for name,fn,dT,c in (('As built, no calibration',raw,0,S[1]),('Calibrated, 10 K warmer or colder',cal,10,S[3]),('Calibrated, at calibration temperature',cal,0,S[0])):
    xs=[];ys=[]
    for r,lo,hi in RNG:
        I=np.geomspace(lo,hi,14); e=np.array([max(np.percentile(np.abs(fn(i,v,r,s*dT)/i-1),99) for v in V for s in ((1,-1) if dT else (1,))) for i in I])*100
        for i,x in zip(I,e): worst[name,r,round(i,12)]=x
        xs+=list(I)+[np.nan]; ys+=list(e)+[np.nan]
    ax[0].loglog(xs,ys,color=c,label=name)
def at_i(name,r,i): return max(np.percentile(np.abs((raw if name=='raw' else cal)(i,v,r,s*(10 if name=='drift' else 0))/i-1),99) for v in V for s in (1,-1))*100
for i,r,l1,l2 in ((2e-7,1,15,20),(1e-6,1,5,10),(1e-5,1,1,2),(6e-5,1,1,1),(1e-4,2,1,1.5),(8e-4,2,1,1),(1e-3,3,1,2),(9e-3,3,1,1),(1e-2,4,1,2),(0.1,4,1,1.5),(0.1,5,1,2),(1.0,5,1,2)):
    n=f'{i*1e6:g} uA' if i<1e-3 else f'{i*1e3:g} mA'; C.add(f'{n} on range {r}: calibrated, 99 % of units within',at_i('cal',r,i),'%',None,l1); C.add('   after a 10 K change',at_i('drift',r,i),'%',None,l2)
z=max(np.percentile(np.abs(cal(0,v,1,0)),99) for v in V)*1e9; C.add('Zero error on the lowest range after calibration, 99 % of units',z,'nA',None,20)
q=np.array([np.abs(cal(2e-7,v,1,x*10)-2e-7) for v in V for x in (1,-1)])*1e9; C.add('200 nA on the lowest range, rounding, linearity and a 10 K change included: total error, 99 % of units',max(np.percentile(y,99) for y in q),'nA',None,40)
q5=np.array([np.abs(cal(2e-7,v,1,x*10,True)-2e-7) for v in V for x in (1,-1)])*1e9; C.add('   largest of all 3000 units after the isolated zeros were read again (firmware rule 17: after 5 K)',q5.max(),'nA',None,40); print(f'    largest of all units after 10 K without a new zero reading: {q.max():.1f} nA')
C.add('   one step of the converter',LSB/G/Rnom[0]*1e9,'nA',None,2)
C.add('As built without calibration, 1 mA to 1 A',max(at_i('raw',r,i) for i,r in ((1e-3,3),(9e-3,3),(1e-2,4),(0.1,4),(0.1,5),(1.0,5))),'%',None,12); C.add('As built without calibration, zero error on the lowest range',max(np.percentile(np.abs(raw(1e-12,v,1,0)),99) for v in V)*1e6,'uA',None,2)
ax[0].legend(); ax[0].set_ylabel('Error, 99 % of units (%)'); ax[0].set_xlabel('Load current (A), one line piece per range'); save(f,'tb14_accuracy','Current accuracy over part tolerances, 0.8 V to 5 V output')
# thresholds: range switching must stay in order over the tolerances of the 1 % divider string and comparators
D={'R803':5490,'R804':2490,'R805':8450,'R806':21000,'R807':1500,'R808':1000,'R824':1000}
for k,x in D.items(): assert [l for l in __import__('schematic').sheet_netlist(8,'/Acquisition/').splitlines() if l.startswith(k+' ')][0].split()[-1]==f'{x:g}',k
d={k:x*(1+u(0.01)) for k,x in D.items()}; tot=sum(d.values()); ref=4.096*(1+u(2e-3)); tap=lambda *k:ref*sum(d[x] for x in k)/tot
of=tap('R808','R824'); up=tap('R805','R806','R807','R808','R824')+u(5e-3); dn=tap('R807','R808','R824')+u(5e-3); lim=tap('R804','R805','R806','R807','R808','R824')+u(1e-3)
g5=G*(1+u(4e-3)); zero=of+OBUF+(1+2/3)*VOT+g5*(VOB-VOA)   # what INA shows at zero current: tap, its buffer, both amplifier offsets
Rd=[]; g=1/R0['R250']; Rd.append(1/g)
for k,n in enumerate(('R251','R252','R253','R254'),1): g=g+1/(R0[n]+RON[k]); Rd.append(1/g)   # shunt path of every unit in every range
after=np.array([(up-zero)*Rd[k+1]/Rd[k]+zero for k in range(4)]).T; C.add('Smallest gap between the reading after an upshift and the downshift level',(after-dn[:,None]).min()*1e3,'mV',5,None)
C.add('Smallest gap between the upshift level and the current limit level',(lim-up).min()*1e3,'mV',50,None)
ilim=(lim-zero)/g5/Rd[4]; C.add('Current limit, lowest unit',ilim.min(),'A',1.2,None); C.add('   middle of the units',np.median(ilim),'A',1.25,1.5); C.add('Current limit, highest unit',ilim.max(),'A',None,1.6); C.add('Burden of the shunt path at 1 A, highest unit',Rd[4].max()*1e3,'mV',None,65)
# reverse trip: INA below VTH_REV (comparator +-5 mV)
vr=tap('R824')+u(5e-3); m=(zero-vr)/g5; C.add('Reverse trip: shunt voltage at which it acts, least',m.min()*1e3,'mV',1.5,None); C.add('   most',m.max()*1e3,'mV',None,2.6); C.add('   reverse current in the 50 mohm range at the trip point, highest unit',(m/Rd[4]).max()*1e3,'mA',None,60); C.add('   distance between zero current and the trip level, lowest unit',(zero-vr).min()*1e3,'mV',50,None)
# warm-up of the closed case (tb26): 17 K with four channels at 5 V and 1 A, up to 23 K with both battery banks at their limit
W={}
for dT,l in ((17,(35,16)),(25,(55,27))):
    ISO[dT]={v:adc(ina(0,v,1,dT,0)) for v in (0.8,5.0)}
    for i,r in ((2e-7,1),(1e-6,1),(1e-5,1),(1e-4,2),(1e-3,3),(1e-2,4),(0.1,5),(1.0,5)): W[dT,i]=[max(np.percentile(np.abs(cal(i,v,r,dT,z)/i-1),99) for v in V)*100 for z in (False,r==1)]
    C.add(f'{dT} K warmer than at the zero reading: 200 nA, 99 % of units within',W[dT,2e-7][0],'%',None,l[0]); C.add('   after the isolated zeros were read again',W[dT,2e-7][1],'%',None,l[1])
    C.add('   1 uA, zeros read again',W[dT,1e-6][1],'%',None,6); C.add('   10 uA to 1 A',max(W[dT,i][1] for i in (1e-5,1e-4,1e-3,1e-2,0.1,1.0)),'%',None,3)
sys.exit(0 if C.save() else 1)
