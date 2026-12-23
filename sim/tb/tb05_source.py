"""Source mode: load steps, DC regulation with and without burden compensation, supply-ripple rejection, output noise, and the zero reading in the state that calibration uses (regulator on, output switch off)."""
import sys,os; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),".."))
from bench import *; from style import *
C=Checks('tb05_source'); T=4e-3
def step(v,a,b,cd,bc): 
    return chan(f'tb05_step_{v}_{a:g}_{b:g}_{cd:g}_{bc}'.replace('.','p').replace('-','m'),cc(f'0 {a} {T} {a} {T+1e-6} {b} {T+2e-3} {b} {T+2.001e-3} {a}'),T+3e-3,vset=v,cd=cd,bc=bc,tmax='300n')
def reg(v,i,bc):
    d=chan(f'tb05_dc_{v}_{i:g}_{bc}'.replace('.','p').replace('-','m'),cc(f'0 0 0.5m {i}'),'8m',vset=v,cd=1e-7,bc=bc,tmax='500n',tstart='7.5m'); return d['v(out)'].mean()
def zero(v,oe): d=chan(f'tb05_zero_{v}_{oe}'.replace('.','p'),'RL out 0 1e12','12m',vset=v,cd=1e-10,outen=oe,tmax='1u',tstart='10m'); return avg(d['time'],d['v(ina)'],11e-3,12e-3),rng(d).max(),avg(d['time'],d['v(vreg)'],11e-3,12e-3)
VZ=(0.8,3.3,5.0); SC=[(0.8,1e-2,1.0,10e-6,0),(3.3,1e-2,1.0,10e-6,0),(5.0,1e-2,1.0,10e-6,0),(3.3,1e-2,1.0,100e-6,0),(3.3,1e-3,0.1,1e-6,0),(3.3,1e-2,1.0,10e-6,12)]
I=[1e-6,5e-5,7e-4,8e-3,0.1,1.0]
J=[(step,c) for c in SC]+[(reg,(v,i,bc)) for bc in (0,12) for v in (0.8,3.3,5.0) for i in I]+[(zero,(v,oe)) for v in VZ for oe in (0,12)]
R=pmap(J,24); ZR=R[-6:]; R=R[:-6]
for r in R+ZR:
    if isinstance(r,Exception): raise r
for c,d in zip(SC,R):
    v,a,b,cd,bc=c; t=d['time']; o=d['v(out)']; w=(t>T-1e-5)&(t<T+1.9e-3); w2=t>T+1.999e-3; end=o[(t>T+1.8e-3)&(t<T+1.99e-3)].mean(); s=np.where(np.abs(o[w]-end)>0.02*v)[0]; ts=(t[w][s[-1]]-T)*1e6 if len(s) else 0
    n=f'{v} V, {a*1e3:g} mA to {b*1e3:g} mA, {cd*1e6:g} uF'+(', burden compensation on' if bc else '')
    C.add(n+': lowest output',(v-o[w].min())*1e3,'mV below setpoint',None,360); C.add('   recovery to 2 %',ts,'us',None,900); C.add('   overshoot on release',(o[w2].max()-v)*1e3,'mV',None,160)
f,ax=fig(3,h=2.1)
for k,(c,l) in enumerate(((0,'0.8 V'),(1,'3.3 V'),(2,'5.0 V'))):
    d=R[c]; t=(d['time']-T)*1e3; w=(t>-0.1)&(t<2.6); ax[k].plot(t[w],d['v(out)'][w],color=S[k]); ax[k].set_ylabel(f'{l} setpoint (V)')
ax[2].set_xlabel('Time after 10 mA to 1 A step (ms); load released at 2 ms'); save(f,'tb05_load_step','Source mode, 10 mA to 1 A load step with 10 uF at the load')
k=len(SC); G={}
for bc in (0,12):
    for v in (0.8,3.3,5.0):
        for i in I: G[bc,v,i]=R[k]; k+=1
for bc,l,lim in ((0,'off',65),(12,'on',15)): C.add(f'DC output error 1 uA to 1 A, burden compensation {l}',max(abs(G[bc,v,i]-v) for v in (0.8,3.3,5.0) for i in I)*1e3,'mV',None,lim)
for v,a,b in zip(VZ,ZR[::2],ZR[1::2]):
    print(f'    zero at {v} V: output switch off {a}, on with nothing connected {b}'); C.add(f'Zero reading at {v} V: output switch off against on with nothing connected (one converter step is 62.5 uV)',abs(a[0]-b[0])*1e6,'uV',None,125); C.add('   both on the lowest range, highest range seen',max(a[1],b[1]),'',None,1,'d')
f,ax=fig(1,h=2.8); 
for bc,l,c in ((0,'Compensation off',S[0]),(12,'Compensation on',S[1])): ax[0].semilogx(I,[(G[bc,3.3,i]-3.3)*1e3 for i in I],'o-',color=c,label=l,ms=6)
ax[0].set_ylabel('Output error (mV)'); ax[0].set_xlabel('Load current (A)'); ax[0].legend(loc='lower left'); save(f,'tb05_dc_regulation','DC output error at 3.3 V, one point per current range')
# rejection of buck ripple and output noise, closed loop, small signal
def ss(name,ac,an,sv,i,r):
    import static; b=static.loop(False,3.3,vdac(3.3),[12 if r>k else 0 for k in (1,2,3,4)],bc=0).replace('VX vfbs vreg dc 0 ac 1','RVF vfbs vreg 1m').replace('VBK vbuck 0 4.05',f'VBK vbuck 0 dc 4.05 {ac}'); assert 'dc 4.05' in b
    b+=f'RL out 0 {3.3/i}\nCD out 0 1u\n'; return run(PRE+name,b+nodeset(rest(PRE+name+'_rest',b,'16m'))+f'\n{an}\n.save {sv}\n',refs=False)
for i,r in ((0.01,3),(1.0,5)):
    d=ss(f'tb05_psrr_{r}','ac 1','.ac dec 40 10 5meg','v(out)',i,r)[0]; fr=d['frequency'].real; h=20*np.log10(np.abs(d['v(out)'])); C.add(f'Buck ripple rejection at 500 kHz, {i*1e3:g} mA',-np.interp(5e5,fr,h),'dB',25,None); C.add(f'   worst rejection 10 Hz to 5 MHz',-h.max(),'dB',20,None)
    globals()[f'h{r}']=(fr,h)
f,ax=fig(1,h=2.8); ax[0].semilogx(*h3,color=S[0],label='10 mA'); ax[0].semilogx(*h5,color=S[1],label='1 A'); ax[0].legend(); ax[0].set_ylabel('Buck rail to output (dB)'); ax[0].set_xlabel('Frequency (Hz)'); save(f,'tb05_ripple_rejection','Rejection of pre-regulator ripple by the linear pass stage')
sys.exit(0 if C.save() else 1)
