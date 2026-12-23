"""Event flags: an overload panic or reverse current as short as 75 ns, at any place between two samples, must be read as a sure high by the flag register at a following CNV edge, and must be gone again
some samples later. Parts and connections come from the channel sheet: diode pair D211, pull-up R290, stretching capacitor C240, the two gate drivers whose four enable inputs hang on REV_N, and the spare Schmitt inverter of U204, here with the limits of its thresholds."""
import sys,os; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
from qsim import *; from style import *
import schematic
C=Checks('tb19_event_capture')
k=int(CH)+1; CHN={l.split()[0]:l for l in schematic.channel_netlist(k-1)[0].splitlines()}
D,R,CP,U=(CHN[x.format(k)] for x in ('XD{}11','R{}90','C{}40','XU{}04')); DRV=[CHN[f'XU{k}{n}'] for n in ('06','07')]; assert all(l.split().count('revn')==2 and l.split()[-1]=='K_UCC27524' for l in DRV),DRV
IDLE=chr(10).join(DRV)+chr(10)+chr(10).join(f'RZ{i} {n} 0 10' for i,n in enumerate(sorted({l.split()[j] for l in DRV for j in (2,4)}-{'0'})))   # the drivers with their inputs low: 20 pF and 200 kohm to +12VA at every enable; assert D.split()[1:4]==['panicn','revn','evtn'],D; assert set(R.split()[1:3])=={'v3','evtn'} and set(CP.split()[1:3])=={'evtn','0'},(R,CP); assert U.split()[13:11:-1]==['evtn','evt'] and U.split()[-1]=='K_HC14',U
T=10e-6; GAP=14; N=40; PH=np.linspace(-T/2,T/2,N,endpoint=False)   # start of the event relative to a CNV edge; an event every fourteenth sample
VIL,VIH=0.30,0.70; SU,HO=8.5e-9,5e-9   # SN74LV165A at 3.3 V: surely low below 0.3 VCC, surely high above 0.7 VCC; parallel input set-up and hold at the CNV edge
def go(name,rx,cx,v3,leak,ron,ilim,vtp,vtn,temp,w,node,again=0):
    """rx, cx: R290 and C240 relative to nominal; leak: current into the line from the gate input; ron, ilim: driver resistance and the current at which the driver saturates; vtp, vtn: thresholds of the Schmitt gate; w: length of the event; node: which comparator; again: a second event of the same length starts that much later."""
    f=lambda l,x:' '.join(l.split()[:-1]+[f'{val(l.split()[-1])*x:g}']); pts=['0 0']
    for i,p in enumerate(PH): a=(GAP*i+2)*T+p; pts+=[f'{a:.12g} 0',f'{a+1e-9:.12g} 5',f'{a+w:.12g} 5',f'{a+w+1e-9:.12g} 0']+([f'{a+again:.12g} 0',f'{a+again+1e-9:.12g} 5',f'{a+again+w:.12g} 5',f'{a+again+w+1e-9:.12g} 0'] if again else [])
    d=run(PRE+f'tb19_{name}',f'''.include ../models/kicad.lib
{D}
{f(R,rx)}
{f(CP,cx)}
XG evtn evt v3 0 HC14G vtp={vtp} vtn={vtn}
CEV evt 0 30p
RPP v3 panicn 1500
RPV v3 revn 1000
CPN panicn 0 25p
CRN revn 0 13.5p
V12 v12 0 12
{IDLE}
.temp {temp}
VP pg 0 pwl({" ".join(pts)})
BP {node} 0 I = V({node})*1e-9+(V(pg) > 2.5 ? min(V({node})*{1/ron:g},{ilim}) : 0)
BLK 0 evtn I = {leak}*min(1,max(0,({v3}-V(evtn))*5))
V3 v3 0 {v3}
.ic v(evtn)={v3} v(panicn)={v3} v(revn)={v3} v(evt)=0
.options method=gear reltol=1e-4 abstol=1e-12 vntol=1e-6 cshunt=1e-15
.tran 5n {(GAP*N+2)*T} 0 40n uic
.save v(evtn) v(evt)
''',refs=False)[0]
    t=d['time']; y=d['v(evt)']/v3; lost=late=most=0; least=99
    for i,p in enumerate(PH):
        a=(GAP*i+2)*T+p+again; e=np.arange(GAP*i+1,GAP*(i+1)+1)*T; e=e[e-SU>a][:GAP-1-int(np.ceil(again/T))]; z=np.array([np.interp(e+x,t,y) for x in (-SU,0,HO)]); hi=z.min(0)>VIH; un=z.max(0)>VIL
        lost+=not hi.any(); late+=hi.any() and np.argmax(hi)>1; most=max(most,int(np.max(np.where(un)[0],initial=-1))+1); least=min(least,int(hi.sum()))
    a=2*T+PH[0]; q=(t>a)&(t<a+(GAP-1)*T); return lost,late,least,most,(np.gradient(t[q])*(y[q]>VIH)).sum(),(t[q]-a,d['v(evtn)'][q],y[q]*v3),np.array([d['v(evtn)'][(t>(GAP*i+2)*T+p)&(t<(GAP*i+2)*T+p+w+20e-9)].min() for i,p in enumerate(PH)]).max()
def val(s): return float(s[:-1])*{'k':1e3,'n':1e-9,'p':1e-12,'u':1e-6,'g':1e9}[s[-1].lower()] if s[-1].isalpha() else float(s)
# corners: R290, C240, +3V3A, leakage of the gate input into the line (that of the diodes comes with their model: 2 x 3 uA at 60 C), driver, thresholds, temperature
CN=dict(nominal=(1,1,3.3,0.2e-6,25,0.08,1.80,0.98,27),short=(0.99,0.95,3.33,0.5e-6,40,0.08,1.22,0.61,60),weak=(0.99,1.05,3.33,0.5e-6,56.3,0.035,1.22,0.61,60),weak_cold=(0.99,1.05,3.33,0,56.3,0.035,1.22,0.61,0),weak_27=(0.99,1.05,3.33,0.5e-6,56.3,0.035,1.22,0.61,27),long=(1.01,1.05,3.27,-0.5e-6,20,0.08,2.36,1.47,60),long_cold=(1.01,1.05,3.27,-0.5e-6,20,0.08,2.36,1.47,0))
J=[(go,(f'{c}_{w*1e9:.0f}_{n}',*v,w,n)) for c,v in CN.items() for w in (75e-9,200e-9,5e-6) for n in ('panicn','revn')]+[(go,(f'{c}_pair{g*1e6:.0f}_{n}',*CN[c],75e-9,n,g)) for c in ('weak_cold','short','long') for g in (12e-6,25e-6) for n in ('panicn','revn')]; Z=pmap(J,24)
for j,r in zip(J,Z):
    if isinstance(r,Exception): print(j[1]); raise r
    print(f'    {j[1][0]}: {N} events, lost {r[0]}, one sample late {r[1]}, samples surely high at least {r[2]}, not surely low at most {r[3]}, high for {r[4]*1e6:.1f} us, line pulled down to {r[6]:.2f} V or less')
S_=[r for j,r in zip(J,Z) if '_5000_' not in j[1][0] and '_pair' not in j[1][0]]; P_=[r for j,r in zip(J,Z) if '_pair' in j[1][0]]; Z1=[r for j,r in zip(J,Z) if '_pair' not in j[1][0]]
C.add(f'Events of 75 ns, 200 ns and 5 us at {N} places between two samples, both comparators with their real loads, seven corners from 0 to 60 C, {N*len(Z1)} in all: lost',sum(r[0] for r in Z1),'',None,0,'d')
C.add('   lowest voltage a 75 ns event reaches at the gate, slowest corner (falling threshold 0.61 V at least)',max(r[6] for j,r in zip(J,Z) if j[1][0].startswith('weak') and '_75_' in j[1][0]),'V',None,0.58)
C.add('   shortest time EVT is surely high (one sample period is 10 us)',min(r[4] for r in Z1)*1e6,'us',11,None)
C.add('   events first seen more than one sample late',sum(r[1] for r in Z1),'',None,0,'d'); C.add(f'   a second 75 ns event 12 or 25 us after the first, {N*len(P_)} pairs: second one lost',sum(r[0] for r in P_),'',None,0,'d'); C.add('   samples after a 75 or 200 ns event until the flag is surely gone again, most',max(r[3] for r in S_),'',None,11,'d')
f,ax=fig(2,h=2.0)
for c,s in zip(('nominal','short','long'),S):
    x=Z[[j[1][0] for j in J].index(f'{c}_75_panicn')][5]; l=dict(nominal='Nominal',short='Shortest corner',long='Longest corner')[c]; ax[0].plot(x[0]*1e6,x[1],color=s,label=l); ax[1].plot(x[0]*1e6,x[2],color=s,label=l)
ax[0].legend(loc='lower right',ncol=3); ax[0].set_ylabel('EVT_RC (V)'); ax[1].set_ylabel('EVT (V)'); ax[1].set_xlabel('Time after a 75 ns event (us)'); save(f,'tb19_events','Event flag: a 75 ns event stays visible for more than one sample')
sys.exit(0 if C.save() else 1)
