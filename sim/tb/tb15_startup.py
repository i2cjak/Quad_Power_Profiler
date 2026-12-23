"""Switching on, buck dropout, short release and quick off/on, from a cold circuit with nothing pre-charged. The error amplifier gets a 3 mV offset in the direction that winds it up.
Arguments choose groups 1..4 (4: ammeter mode connects an external supply); without them all are run."""
import sys,os; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),".."))
import bench; from bench import *; from style import *
import re
C=Checks('tb15_startup'); G=[int(a) for a in sys.argv[1:]] or [1,2,3,4]; ON='12'; VOS=3e-3
NEW=re.sub(r'(?m)^(XU\d10 \S+ \S+ )sp( .*)$',r'\1spo\2'+f'\nVOSX spo sp {VOS:g}',bench.CHNET); assert NEW!=bench.CHNET
OLD=re.sub(r'(?mi)^(XU\d12) hold ready ',r'\1 holdx readyx ',re.sub(r'(?mi)^D(\d)07 \S+ ',r'D\g<1>07 srcen ',re.sub(r'(?mi)^(XQ\d12|D\d09) .*\n?','',NEW)))+'\nRHX holdx 0 1meg\nRRX readyx 0 1meg'; assert 'holdx readyx' in OLD   # the same circuit without the hold function, for comparison
def short(t0,t1): return f'RL out 0 3.3k\nVSW swc 0 pwl(0 0 {t0} 0 {t0+1e-6} 5 {t1} 5 {t1+1e-6} 0)\nBSH out 0 I=V(out)*(V(swc)>2.5 ? 20 : 1e-9)\n'
def tog(ms): return f'pwl(0 12 12m 12 12.001m 0 {12+ms}m 0 {12+ms+.001}m 12)'
BK='pwl(0 12 12m 12 12.001m 0 16m 0 16.001m 12)'; LATE='pwl(0 0 10m 0 10.001m 12)'
K=[(1,f'All switched on together, {v} V, 1 mA',f'on_{v}',dict(V=v)) for v in (0.8,3.3,5.0)]+[
(1,'All together, 3.3 V, 1 A resistive load','on_1A',dict(V=3.3,load='RL out 0 3.3')),
(1,'All together, 3.3 V into 470 uF','on_470u',dict(V=3.3,cd=470e-6,t='30m')),
(1,'All together, 1.8 V, no load, 1 uF','on_noload',dict(V=1.8,cd=1e-6,load='RL out 0 1meg')),
(1,'Buck ready first, then 0.8 V output, no load, 1 uF','late_0.8',dict(V=0.8,s=LATE,cd=1e-6,load='RL out 0 1meg')),
(1,'Buck ready first, then 3.3 V output','late_3.3',dict(V=3.3,s=LATE)),
(1,'Output on first, buck 10 ms later, 0.8 V','buck_late',dict(V=0.8,b=LATE)),
(2,'Buck drops out for 4 ms, 3.3 V','dropout_3.3',dict(V=3.3,b=BK,t='32m')),
(2,'Buck drops out for 4 ms, 0.8 V','dropout_0.8',dict(V=0.8,b=BK,t='32m')),
(2,'Short circuit released, 3.3 V, 10 uF','short_3.3',dict(V=3.3,load=short(12e-3,16e-3),t='26m')),
(2,'Short circuit released, 5 V, 1 uF','short_5',dict(V=5.0,load=short(12e-3,16e-3),cd=1e-6,t='26m')),
(2,'Off for 1 ms and on again, 3.3 V at 100 mA','offon_3.3',dict(V=3.3,s=tog(1),oe=tog(1),load='RL out 0 33')),
(2,'Off for 1 ms and on again, 0.8 V at 24 mA','offon_0.8',dict(V=0.8,s=tog(1),oe=tog(1),load='RL out 0 33')),
(2,'Off for only 0.1 ms, 3.3 V at 100 mA','offon_fast',dict(V=3.3,s=tog(0.1),oe=tog(0.1),load='RL out 0 33')),
(2,'Load step 1 A and back, 3.3 V, 1 uF','step_3.3',dict(V=3.3,cd=1e-6,load='RL out 0 3.3k\n'+cc('0 0 12m 0 12.001m 1 15m 1 15.001m 0'),t='18m')),
(2,'Load step 1 A and back, 5 V, 10 uF','step_5',dict(V=5.0,load='RL out 0 3.3k\n'+cc('0 0 12m 0 12.001m 1 15m 1 15.001m 0'),t='18m')),
(3,'Without the hold circuit: all together, 0.8 V','old_0.8',dict(V=0.8,net=0)),
(3,'Without the hold circuit: all together, 3.3 V','old_3.3',dict(V=3.3,net=0)),
(3,'Without the hold circuit: all together, 5.0 V','old_5.0',dict(V=5.0,net=0))]
K+=[(3,'SRC_EN alone off for 1 ms while the output switch stays on, 0.8 V (why both bits must change together)','srcen_only',dict(V=0.8,s=tog(1),load='RL out 0 33'))]
K=[k for k in K if k[0] in G]
def case(n,V,s=ON,b=ON,load='RL out 0 3.3k',cd=10e-6,t='22m',net=1,oe=None):
    return bench.chan('tb15_'+n.replace('.','p'),load,t,vset=V,cd=cd,srcen=s,bucken=b,outen=oe,ic=False,tmax='1u',save='v(sp)'+(' v(hold) v(ready) v(run)' if net else ''),net=NEW if net else OLD)
R=pmap([((lambda kw,n:case(n,**kw)),(k[3],k[2])) for k in K]); D={}
for (g,l,n,kw),d in zip(K,R):
    if isinstance(d,Exception): raise d
    D[n]=d; t=d['time']*1e3; o=d['v(out)']; V=kw['V']; pk=(o.max()/V-1)*100
    if g==3: print(f'      {l}: peak {o[t>5].max() if n=="srcen_only" else o.max():.2f} V'); continue
    lim=5 if 'step' in n or n=='offon_fast' else 3
    C.add(l+': highest output above the setpoint',pk,'%',None,lim,'.2f')
    if n.startswith('step'):
        w=t>11; C.add('   headroom of the buck stays above the 0.2 V trip point',(d['v(vbuck)']-d['v(vs)'])[w].min(),'V',0.35,None,'.3f'); C.add('   hold signal stays off',d['v(hold)'][w].max(),'V',None,0.5,'.2f')
    else: C.add('   output at the end, error',abs(o[-1]/V-1)*100,'%',None,3,'.2f')
def amm(n,v,cd,soft,vos=VOS,load='RL out 0 330'):
    """Ammeter mode from a cold, switched-off channel whose DAC stood at the setpoint of rule 7 for this supply. soft: DAC to 0 and SRC_EN on for 1 ms with BUCK_EN and OUT_EN off (the hold empties the loop), then AMM_EN and OUT_EN on and SRC_EN off in one word, 1 ms later the DAC ramp of 10 ms."""
    q=bench.amm_dac(v); d=f'pwl(0 {q} 1m {q} 1.001m 0.0005 3m 0.0005 13m {q})' if soft else q; s='pwl(0 0 1m 0 1.001m 12 2m 12 2.0001m 0)' if soft else 0; e='pwl(0 0 2m 0 2.0001m 12)'
    return bench.chan('tb15_'+n,load,18e-3,mode='amm',vin=v,vset=v,cd=cd,vd=d,srcen=s,ammen=e,outen=e,bucken='0',ic=False,tmax='0.5u',net=NEW if vos>0 else NEW.replace(f'{VOS:g}',f'{-VOS:g}'))
if 4 in G:
    J=[('Ammeter, 5 V, 10 uF',('amm_soft',5.0,10e-6,1)),('Ammeter, 5 V, 10 uF, opposite amplifier offset',('amm_soft_neg',5.0,10e-6,1,-VOS)),('Ammeter, 5 V, 470 uF',('amm_soft_470u',5.0,470e-6,1)),('Ammeter, 0.8 V, 10 uF',('amm_soft_0p8',0.8,10e-6,1)),('Ammeter, 3.3 V, 1 A resistive load',('amm_soft_1A',3.3,10e-6,1,VOS,'RL out 0 3.3')),('Ammeter switched on directly, 5 V, 10 uF',('amm_direct',5.0,10e-6,0))]
    A=pmap([(amm,a) for _,a in J])
    for (l,a),d in zip(J,A):
        if isinstance(d,Exception): raise d
        t=d['time']*1e3; w=t>1.5; i=(-d['i(vin0)'])[w].max(); v=d['v(vin)'][w].min()
        if not a[3]: print(f'      {l}: input current {i:.1f} A, supply pulled down to {v:.2f} V (why the soft sequence is needed)'); continue
        C.add(l+': peak input current while connecting',i,'A',None,1.5,'.2f'); C.add('   supply dips by',(a[1]-v)*1e3,'mV',None,100,'.0f'); C.add('   output at the end below the supply',(a[1]-d['v(out)'][-1])*1e3,'mV',None,120,'.0f')
if 1 in G and 3 in G:
    f,ax=fig(3,h=1.7)
    for a,v in zip(ax,(0.8,3.3,5.0)):
        for n,c,l in ((f'old_{v:g}' if v!=5 else 'old_5.0',S[1],'Without the hold circuit'),(f'on_{v}',S[0],'With it')): d=D[n]; a.plot(d['time']*1e3,d['v(out)'],color=c,label=l)
        limit(a,v,f'Setpoint {v} V'); a.set_ylabel('VOUT (V)'); a.set_xlim(0,15); a.set_ylim(0,None)
    ax[0].legend(ncol=2,loc='upper right',bbox_to_anchor=(1,1.35)); ax[-1].set_xlabel('Time after all enables (ms)'); save(f,'tb15_startup','Switching a cold channel on, 1 mA load')
C.save() if len(G)==4 else None; sys.exit(0 if all(r[-1]=='PASS' for r in C.rows) else 1)
