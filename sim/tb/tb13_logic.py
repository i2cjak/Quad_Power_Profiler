"""Logic-input sheet from the KiCad schematic: threshold from 0.8 V to 5 V logic, delay, wrong-voltage protection, 1 to 16 inputs driven on an unpowered instrument with the real rail loads."""
import sys,os; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
from qsim import *; from style import *
import schematic
C=Checks('tb13_logic')
N=[l for l in schematic.sheet_netlist(9,'/Logic_inputs/').splitlines()]
ONE=[l for l in N if re.search(r'\b(d1_\d|l1_\d|vth1|net__rn901\w+)\b',l) or l.split()[0] in ('C901','XU901')]   # the four inputs of channel 1; the other three groups are identical
def bench(name,body,tran,off=False,save='v(d1_0) v(l1_0) v(net__rn901a_r1_2) v(vth1)'):
    sup='V5 v5 0 {}\nV3 v3 0 {}\n'.format(*((0,0) if off else (5,3.3)))
    return run('tb13_'+name.replace('.','p'),('.global v12 v5 v3\nV12 v12 0 0\n.include ../models/devices_off.lib\n' if off else '')+'.include ../models/kicad.lib\n'+'\n'.join(ONE)+'\nCLK l1_0 0 15p\nCST net__rn901a_r1_2 0 5p\n'+sup+body+f'\n.options method=gear reltol=1e-4 vntol=1e-6 abstol=1e-11\n.tran {tran} uic\n.save {save}\n',refs=False)[0]
LV=[0.8,1.2,1.8,2.5,3.3,5.0]; OTH='\n'.join(f'RD{k} d1_{k} 0 100k' for k in (1,2,3))
def thr(v): return bench(f'thr_{v}',f'VD d1_0 0 pwl(0 0 1m {v} 2m 0)\nVT vth1s 0 {v/2}\nRT vth1s vth1 6.7k\nCT vth1 0 100n\n.ic v(vth1)={v/2}\n{OTH}','1u 2m 0 1u')
def dly(v): return bench(f'dly_{v}',f'VDS dsrc 0 pulse(0 {v} 2u 5n 5n 1u 2u)\nRDS dsrc d1_0 100\nVT vth1 0 {v/2}\n{OTH}','1n 12u 0 5n')
def abuse(v): return bench(f'abuse_{v}',f'VDS dsrc 0 pwl(0 0 1u {v})\nRDS dsrc d1_0 1\nVT vth1 0 1.65\n{OTH}','10n 200u 0 0.5u',save='v(d1_0) v(l1_0) v(net__rn901a_r1_2) i(vds)')
def unp(n,v=5.0):
    """Unpowered: n of the 16 inputs driven at v. The rails carry nothing but their bleed resistors R1224 (+5VA) and R1225 (+3V3A)."""
    drv='\n'.join(f'RDS{k} {"dsrc" if k<n else "0"} d{k//4+1}_{k%4} 1' for k in range(16))+'\n'+'\n'.join(f'RVT{k} vth{k} 0 10k' for k in (1,2,3,4))
    return run(f'tb13_off_{n}','.global v12 v5 v3\nV12 v12 0 0\n.include ../models/devices_off.lib\n.include ../models/kicad.lib\n'+'\n'.join(N)+f'\nVDS dsrc 0 pwl(0 0 200u {v})\nRB5 v5 0 470\nRB3 v3 0 150\n{drv}\n.options method=gear reltol=1e-3 vntol=1e-5 abstol=1e-11 cshunt=1e-12\n.tran 1u 6m 0 20u uic\n.save i(vds) v(v5) v(v3) v(net__rn901a_r1_2) v(l1_0) v(vth1)\n',refs=False)[0]
def pat(vth,w):
    """Self test of rule 13: the four inputs of a channel jump from word w to its complement, 0 and 3.3 V; vth: threshold (half the output voltage, behind 6.7 kohm)."""
    return bench(f'pat_{vth:g}_{w}','\n'.join(f'VDS{k} dsrc{k} 0 pwl(0 {3.3*(w>>k&1)} 20u {3.3*(w>>k&1)} 20.1u {3.3*(1-(w>>k&1))})\nRDS{k} dsrc{k} d1_{k} 100' for k in range(4))+f'\nVT vth1s 0 {vth}\nRT vth1s vth1 6.7k\nCT vth1 0 100n\n.ic v(vth1)={vth}\n'+'\n'.join(f'CLK{k} l1_{k} 0 15p' for k in (1,2,3)),'10n 40u 0 20n',save=' '.join(f'v(l1_{k})' for k in range(4))+' v(vth1) v(net__rn901a_r1_2)')
PAT=[0b0101,0b1010,0b0001,0b0010,0b0100,0b1000]
J=[(thr,(v,)) for v in LV]+[(dly,(v,)) for v in LV]+[(abuse,(5.5,)),(abuse,(-0.5,)),(unp,(1,)),(unp,(4,)),(unp,(16,))]+[(pat,(x,w)) for x in (1.65,0.0) for w in PAT]
R=pmap(J)
for r in R:
    if isinstance(r,Exception): raise r
up=[];dn=[]
for v,d in zip(LV,R):
    w=d['time']>2e-5; t=d['time'][w]; x=d['v(d1_0)'][w]; l=d['v(l1_0)'][w]<1.65; k=np.where(np.diff(l.astype(int))!=0)[0]; up.append(x[k[0]]); dn.append(x[k[-1]])
    C.add(f'{v} V logic: input counted as high above',x[k[0]]/v*100,'% of the supply',45,55); C.add('   counted as low below',x[k[-1]]/v*100,'% of the supply',45,55)
    lo=d['v(l1_0)'][w][(t>0.9e-3)&(t<1.1e-3)].max(); C.add('   low level into the shift register',lo,'V',None,0.8)
for v,d in zip(LV,R[6:12]):
    w=d['time']>1e-6; t=d['time'][w]; x=d['v(d1_0)'][w]>v/2; y=d['v(l1_0)'][w]<1.65; e=lambda q,s:t[np.where(np.diff(q.astype(int))==s)[0]]
    a,b=e(x,1),e(y,1); a2,b2=e(x,-1),e(y,-1); m=min(len(a),len(b)); D1=(b[:m]-a[:m]).max(); m=min(len(a2),len(b2)); D2=(b2[:m]-a2[:m]).max(); C.add(f'{v} V logic: slowest edge delay',max(D1,D2)*1e6,'us',None,5)   # half a sample period; logic inputs are sampled at 100 kSPS; C.add('   difference between edges',abs(D1-D2)*1e6,'us',None,3)
a,b=R[12:14]
C.add('5.5 V on an input (outside the 0 to 5 V range, survives): current into the pin',abs(a['i(vds)'][-1])*1e6,'uA',None,100); C.add('   comparator pin (36 V allowed, whatever its supply is)',a['v(net__rn901a_r1_2)'][-1],'V',None,5.6); C.add('-0.5 V on an input: comparator pin',b['v(net__rn901a_r1_2)'][-1],'V',-0.6,None); C.add('   current out of the pin',abs(b['i(vds)'][-1])*1e6,'uA',None,2000); C.add('   current through the 100 kohm if the comparator pin clamps at -0.3 V',(0.5-0.3)/100e3*1e6,'uA',None,50)   # the data sheet allows 50 mA
for n,o in zip((1,4,16),R[14:17]):
    C.add(f'5 V on {n} of 16 inputs, instrument unpowered: current into each',abs(o['i(vds)'][-1])/n*1e6,'uA',None,100); C.add('   comparator pin: absolute voltage (36 V allowed with its supply at 0 V, no diode to the supply)',o['v(net__rn901a_r1_2)'].max(),'V',None,5.3); C.add('   +5VA lifted to',o['v(v5)'][-1]*1e3,'mV',None,300); C.add('   +3V3A lifted to',o['v(v3)'][-1]*1e3,'mV',None,300)
def word(d,t): return sum(int(np.interp(t,d['time'],d[f'v(l1_{k})'])>1.65)<<k for k in range(4))
wrong=sum((word(d,19e-6)!=15-w)+(word(d,30e-6)!=w) for w,d in zip(PAT,R[17:23])); C.add('Pattern test of rule 13, channel on at 3.3 V, six words and their complements with 0 and 3.3 V: words that do not arrive inverted within 10 us',wrong,'',None,0,'d')
C.add('   distance of both levels at the comparator from the threshold, least',min(abs(np.interp(t,d['time'],d['v(net__rn901a_r1_2)'])-np.interp(t,d['time'],d['v(vth1)'])) for d in R[17:23] for t in (19e-6,30e-6)),'V',1.0,None)
C.add('   the same with the channel off, threshold 0 V: distance of the low level (the comparator is only specified from 9 mV on, so the test needs a channel that is on)',min(abs(np.interp(t,d['time'],d['v(net__rn901a_r1_2)'])-np.interp(t,d['time'],d['v(vth1)'])) for d in R[23:29] for t in (19e-6,30e-6))*1e3,'mV',None,9)
C.add('Limits of the comparator pin with 5 V logic: highest voltage',max(R[k]['v(net__rn901a_r1_2)'].max() for k in (5,11)),'V',None,5.3)
f,ax=fig(1,h=3.0); ax[0].plot(LV,up,'o-',color=S[0],ms=6,label='Switching level (no hysteresis)'); ax[0].plot(LV,[v*0.3 for v in LV],color=LIM,lw=1); ax[0].plot(LV,[v*0.7 for v in LV],color=LIM,lw=1); ax[0].annotate('70 % of supply',(5,3.5),ha='right',va='bottom',color=INK2,fontsize=8); ax[0].annotate('30 % of supply',(5,1.5),ha='right',va='top',color=INK2,fontsize=8); ax[0].legend(); ax[0].set_ylabel('Switching level (V)'); ax[0].set_xlabel('Channel output voltage, also the logic supply (V)'); save(f,'tb13_thresholds','Logic input thresholds follow the channel voltage')
sys.exit(0 if C.save() else 1)
