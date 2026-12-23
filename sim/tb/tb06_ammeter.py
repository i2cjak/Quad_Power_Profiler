"""Ammeter mode: total series drop, clamp when VIN rises far above the voltage that the user stated (5.25 V: the setpoint then stays at 5.69 V), and changes of the external supply: lost for good, with the decision of rule 7 from the filtered monitor and a return after it; away for 2 ms, which rule 7 lets pass; contact bounce, and a live step.
On channels 1 and 2 the current also flows through the bypass switch of the bank (Q601, Q701); this test runs channel 1 with it and channel 4 without.
The normal start (supply first, then the ammeter path with a rising setpoint) is in tb15_startup."""
import sys,os; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),".."))
from bench import *; from style import *
import fw_rules as fw
C=Checks('tb06_ammeter'); BY=dict(esrcode=[1]+[0]*12) if CHN<3 else {}
def dc(v,i): d=chan(f'tb06_dc_{v}_{i:g}'.replace('.','p').replace('-','m'),cc(f'0 0 0.5m {i}'),'4m',vset=v,mode='amm',vin=v,cd=1e-7,tmax='500n',tstart='3.5m',rvin=0.001,**BY); return (d['v(vin)']-d['v(out)']).mean(),(d['v(vreg)']-d['v(vs)']).mean(),current(d).mean(),d['i(vis)'].mean(),-d['i(vin0)'].mean()
T=2e-3; DMP=f'net__c{CHN+1}47_pad1'; ED=[('Contact bounce: 5 V returns while the ammeter path is still on, 10 uF at the output','bounce',0,5.0,0),('   same, 0.5 uH of supply lead','bounce_l',0,5.0,0.5e-6),('Supply steps from 0.8 V to 5 V with the ammeter path on','live',0.8,5.0,0),('   same, 0.5 uH of supply lead','live_l',0.8,5.0,0.5e-6),('   same, 0.5 uH of supply lead and 100 uF at the output: the overload cut-off opens the path while the lead carries current','live_lc',0.8,5.0,0.5e-6,100e-6),('   same with 1.5 uH','live_llc',0.8,5.0,1.5e-6,100e-6)]
def edge(l,n,a,b,L,cd=10e-6):
    """VIN steps from a to b in 1 us with AMM_EN on, 50 mohm supply, optional lead inductance."""
    return chan('tb06_'+n,cc('0 10m') if a else 'RL out 0 1k','5m',5.0,'amm',f'pwl(0 {a} {T} {a} {T+1e-6} {b})',cd,save='i(vs3)',tmax='100n',**BY,edit=lambda x:re.sub(r'(?m)^XQ(\d)03 vin ',r'VS3 vin vin3 0\nXQ\g<1>03 vin3 ',re.sub(r'(?m)^RVIN vin0 vin 0.05$',f'RVIN vin0 vinl 0.05\nLVIN vinl vin {L}\nRLV vinl vin 50',x) if L else x))
PIN=lambda x:re.sub(r'(?m)^XQ(\d)03 vin ',r'VS3 vin vin3 0\nXQ\g<1>03 vin3 ',x)
def lost(tag,back=None,off=None):
    """5 V, 10 ohm: the supply falls to 0 V at T and returns at T + back (None: it does not). off: time at which the control word clears AMM_EN and OUT_EN."""
    e=f'pwl(0 12 {off} 12 {off+1e-6} 0)' if off else None; v=f'pwl(0 5 {T} 5 {T+1e-6} 0'+(f' {T+back} 0 {T+back+1e-6} 5' if back else '')+')'
    return chan('tb06_lost_'+tag,'RL out 0 10',T+(back+4.01e-3 if back else 9e-3),5.0,'amm',v,10e-6,ammen=e,outen=e,tmax='200n',save=f'v({DMP}) i(vs3) v(vmon)',edit=PIN,**BY)
def rule7(d,phase,gain):
    """Rule 7 on the filtered monitor of the simulated run: time of the decision, its reason, most readings below 0.60 V in a row, state at the end."""
    g=fw.Ammeter(5.0); g.state='run'; n=m=0; z=None
    for x in fw.ticks(d,lambda x,r:x*0,phase=phase,gain=gain):
        n=n+1 if 4*x[1][-1]<g.LOST else 0; m=max(m,n); g.tick(x[1],x[2]['flag'],x[3])
        if z is None and g.state!='run': z=x[0],g.why or 'restart'
    return (z or (None,None))+(m,g.state)
V=(0.8,3.3,5.0); I=(1e-6,5e-5,7e-4,8e-3,0.1,0.5,1.0,1.2); J=[(dc,(v,i)) for v in V for i in I]+[(chan,('tb06_clamp',cc('0 1m'),'6m',5.0,'amm','pwl(0 5 2m 5 2.02m 9 4m 9 4.02m 5)',1e-6)),(chan,('tb06_clamp_slow',cc('0 1m'),'6m',5.0,'amm','pwl(0 5 2m 5 3m 9 4m 9 5m 5)',1e-6)),*((edge,x) for x in ED),(lost,('long',)),(lost,('short',2e-3))]
J=[(f,a) if f is not chan else (lambda *a:chan(*a,**BY),a) for f,a in J]
R=pmap(J,24)
for r in R:
    if isinstance(r,Exception): raise r
D={j[1]:r for j,r in zip(J,R[:24])}
for v in V: C.add(f'{v} V: VIN to VOUT drop at 1 A',D[v,1.0][0]*1e3,'mV',None,90)
C.add('Highest VIN to VOUT drop, 1 uA to 1.2 A',max(r[0] for r in D.values())*1e3,'mV',None,110)
C.add('Worst reading error, 1 uA to 1.2 A (before calibration)',max(abs(r[2]/r[3]-1) for r in D.values())*100,'%',None,5)
C.add('Extra current taken from VIN (not counted in the reading), without the discharge resistor R285',max(r[4]-r[3]-v/2200 for (v,_),r in D.items())*1e6,'uA',None,600); C.add('   with R285 (2.2 kohm), at 5 V',max(D[5.0,i][4]-D[5.0,i][3] for i in I)*1e3,'mA',None,2.9)
s=R[25]; C.add('5.25 V stated, VIN raised to 9 V over 1 ms: highest output',s['v(out)'][s['time']>2e-3].max(),'V',None,6.6); c=R[24]; t=c['time']; C.add('5.25 V stated, VIN stepped to 9 V in 20 us: highest output',c['v(out)'][t>2e-3].max(),'V',None,8.5); 

for (l,n,a,b,L,*cd),d in zip(ED,R[26:26+len(ED)]):
    t=d['time']; w=t>T; i=np.abs(d['i(vs3)']); q=np.gradient(t); C.add(l+': highest current in the ammeter pair (AON7544: 120 A pulsed)',i[w].max(),'A',None,60); C.add('   time above 5 A',q[w&(i>5)].sum()*1e6,'us',None,60); C.add('   output overshoot',(d['v(out)'][w].max()-b)*1e3,'mV',None,1000 if L else 300); C.add('   highest voltage at the VIN terminal (clamp D201 from 13.3 V)',d['v(vin)'][w].max(),'V',None,12)   # with supply-lead inductance the cut-off can open while the lead carries current: its energy goes into D201; what is on VIN stands 30 V or more, C217 50 V
p,q=R[26+len(ED):]; PH=np.arange(0,1e-3,1e-4); z=[rule7(p,x,g) for x in PH for g in (0.994,1.006)]; t=p['time']
C.add('Supply lost at 0.5 A for good: filtered monitor below 0.60 V after',(t[(t>T)&(4*p['v(vmon)']<0.6)][0]-T)*1e3,'ms',None,1.5); C.add(f'   rule 7 decides ("{z[0][1]}") after, latest of {len(z)} cases (ten places of the tick, monitor 30 mV off both ways)',(max(x[0] or 9 for x in z)-T)*1e3,'ms',2,6); C.add('   with another reason or never',sum(x[1]!='supply lost' for x in z),'',None,0,'d')
off=max(x[0] for x in z)+fw.SHIFT; b=off+1e-3-T; r=lost('off',b,off); t=r['time']; k=t>T+b; C.add(f'   the control word opens the path {(off-T)*1e3:.1f} ms after the loss, the supply returns 1 ms later: highest output then',r['v(out)'][k].max()*1e3,'mV',None,50)
u=max(x[0] for x in z)+3e-4-T; q_=lost('gap',u,off); tq=q_['time']; k_=tq>T+u; s_=t>T+b+5e-6; C.add('   highest current into the channel then, after its first microseconds',np.abs(r['i(vs3)'])[s_].max()*1e3,'mA',None,5); C.add('   the supply returns 0.3 ms after the decision, before the control word opens the path: highest output',q_['v(out)'][k_].max(),'V',None,6); C.add('   time above 4 V then, until the path opens',(np.gradient(tq)*((q_['v(out)']>4)&k_)).sum()*1e3,'ms',None,1.2); C.add('   output 0.6 ms after the path has opened',np.interp(off+6e-4,tq,q_['v(out)']),'V',None,0.6)
C.add('   highest current from the supply (50 mohm), nearly all of it into the empty damping capacitor C247 behind R284',(-r['i(vin0)'])[k].max(),'A',None,40)
z=[rule7(q,x,g) for x in PH for g in (0.994,1.006)]; t=q['time']; k=t>T+2e-3; C.add(f'Supply away for 2 ms, the channel stays armed because rule 7 waits for three low readings: most low readings in a row, {len(z)} cases',max(x[2] for x in z),'',None,2,'d'); C.add('   cases that do not end in the state "run"',sum(x[3]!='run' for x in z),'',None,0,'d')
C.add('   highest output after the return',q['v(out)'][k].max(),'V',None,6.0); C.add('   output 4 ms later: the device under test has its supply again',q['v(out)'][-1],'V',4.85,5.0); C.add('   highest current in the ammeter pair',np.abs(q['i(vs3)'])[k].max(),'A',None,60)
f,ax=fig(1,h=2.8)
for v,cx in zip(V,S): ax[0].semilogx(I,[D[v,i][0]*1e3 for i in I],'o-',color=cx,label=f'{v} V',ms=6)
ax[0].legend(); ax[0].set_ylabel('VIN to VOUT drop (mV)'); ax[0].set_xlabel('Load current (A)'); save(f,'tb06_drop','Ammeter mode series drop at each current')
c=s; t=c['time']
f,ax=fig(2,h=2.1); ax[0].plot(t*1e3,c['v(vin)'],color=S[1],label='VIN'); ax[0].plot(t*1e3,c['v(out)'],color=S[0],label='VOUT'); ax[0].legend(); ax[0].set_ylabel('V'); ax[1].plot(t*1e3,c['v(gate)'],color=S[0]); ax[1].set_ylabel('Gate drive (V)'); ax[1].set_xlabel('Time (ms)'); save(f,'tb06_clamp','Ammeter mode with VIN ramped to 9 V and back')
sys.exit(0 if C.save() else 1)
