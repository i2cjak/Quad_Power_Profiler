"""The rules of ammeter mode (7 and 8a), decided from what the instrument measures: 20 readings of VMON per millisecond, the event flag of every frame and FLT_N, all taken from the simulated circuit. sim/fw_rules.py is the reference implementation.
A lost supply is noticed, load insertions are not mistaken for one, and nothing starts without a supply. A VIN that stays above the start value of rule 7 gives the load at most that value and 80 mV, also when load pulses and errors of the monitor hide it from the program.
A VIN that goes up through the start value while the channel is on (supply turned up, or a wrong supply with much resistance after a load pulse) reaches the load until the regulator takes over: those cases are measured here, not excluded.
Channels 1 and 2 have the bypass switch of the bank in the path; channel 1 runs with it."""
import sys,os; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
from bench import *; from style import *
import fw_rules as fw
C=Checks('tb24_ammeter_rules'); BY=dict(esrcode=[1]+[0]*12) if CHN<3 else {}; RBY=0.0045 if CHN<3 else 0.0; T=2e-3; DMP=f'net__c{CHN+1}47_pad1'; SV=f'v(vmon) v(trip) v(tmr) v(outg) v(amm_g) v({DMP})'
def halt(h): return lambda b: re.sub(r'(?m)^(VCK rclk|VDS dstb) 0 pulse\((.*) ([\d.]+)u\)$',lambda m:f'{m[1]} 0 pulse({m[2]} {m[3]}u {int(h/float(m[3])*1e6)})',b)   # saves time: the range clocks stop at h
def rows(d,**k): return fw.ticks(d,lambda x,r:(x-VOFS)/GAIN/reff(r),**k)
HZ=lambda b,ts,tb=None: re.sub(r'(?m)^RVIN vin0 vin \S+$',f'SVI vin0 vin vic 0 SWVI\nVVI vic 0 pwl(0 1 {ts} 1 {ts+1e-6} 0'+(f' {tb} 0 {tb+1e-6} 1' if tb else '')+')\n.model SWVI SW(Vt=0.5 Vh=0.1 Ron=0.05 Roff=1e9)',b).replace('RVB vin 0 1meg','RVB vin 0 1e9')   # the lead comes off (and is put on again at tb)
def amm(tag,vin,load,ts,cd=10e-6,tb=None,off=None,open_=T,tmax='5u',zero=False):
    e=f'pwl(0 12 {off} 12 {off+1e-6} 0)' if off else None; return chan('tb24_'+tag,load,f'{ts}',vset=5.0,mode='amm',vin=f'pwl(0 {vin} {T} {vin} {T+1e-6} 0'+(f' {tb} 0 {tb+1e-6} {vin}' if tb else '')+')' if zero else vin,vstart=vin,cd=cd,ammen=e,outen=e,tmax=tmax,save=SV,sup=halt(8e-3) if ts>0.02 else None,**BY,edit=None if zero or open_ is None else (lambda b:HZ(b,open_,tb)))
LOSS=[('5 V, 10 ohm load, supply falls to 0 V','l5_10',5.0,'RL out 0 10',0.02,10e-6,True),('5 V, 25 ohm load, supply falls to 0 V','l5_25',5.0,'RL out 0 25',0.03,10e-6,True),('5 V, 100 ohm load and 100 uF, lead comes off','l5_100',5.0,'RL out 0 100',0.12,100e-6,False),('3.3 V, 1 kohm load, lead comes off','l33_1k',3.3,'RL out 0 1k',0.5,10e-6,False),('0.8 V, 1 kohm load, lead comes off','l08_1k',0.8,'RL out 0 1k',0.1,10e-6,False),
 ('0.8 V, 200 nA load, 10 uF, lead comes off','l08_na',0.8,'IL out 0 200n',0.08,10e-6,False),('5 V, 200 nA load, 10 uF, lead comes off','l5_na',5.0,'IL out 0 200n',0.05,10e-6,False),('0.8 V, 200 nA load, 1 uF, lead comes off','l08_na1',0.8,'IL out 0 200n',0.35,1e-6,False),('5 V, 200 nA load, 1 uF, lead comes off','l5_na1',5.0,'IL out 0 200n',0.05,1e-6,False)]   # C247 at VIN has to be emptied first, by R285, the load and what the channel itself takes. With 200 nA the output stays above the falling VIN, the path opens and the event flag calls for a restart instead
INS=[('5 V, 470 uF plugged in','i5_470',5.0,470e-6,0.02),('5 V, 1000 uF plugged in','i5_1000',5.0,1000e-6,0.02),('0.8 V, 470 uF plugged in','i08_470',0.8,470e-6,0.02),('0.8 V, 1000 uF plugged in','i08_1000',0.8,1000e-6,0.02)]
def ins(tag,v,cb,ts): return amm(tag,v,f'VCS cs 0 pwl(0 0 {T} 0 {T+1e-7} 1)\nBSH out o3 I=V(out,o3)*(1e-9+20*V(cs))\nRB out 0 1k\nCB o3 0 {cb}\n',ts,1e-6,open_=None,tmax='2u')
def full(): return amm('i08_1A',0.8,cc(f'0 0 {T} 0 {T+1e-5} 1.0'),0.02,open_=None)
# Closed loop: the control bits and the DAC steps of the reference state machine drive the circuit, its decisions come from what the circuit then shows. A decision only depends on the past, so the run is repeated with the new words until they no longer change.
D_W=1e-4   # s, from a decision to the outputs of the control registers
def closed(tag,load,ts,start,vin=5.0,cd=10e-6,edit=None,ic=False,events=(),tmax='10u',v0=0.0,vstart=None,extra='',err=0.0,full=False):
    """err: error of the voltage monitor at the terminal (V). full: the range clocks run at their real speed all the time. start(a): puts the state machine a into its first state at time 0. events: (time, function of a), the user's actions. Returns the waveforms, the list (time, state, word, retries) and the state machine."""
    def replay(d):
        a=fw.Ammeter(); start(a); log=[(0.0,a.state,a.word(),a.tries)]; dac=[(0.0,a.dac())]; ev=sorted(events,key=lambda x:x[0]); q=rows(d) if d is not None else []
        for x in q:
            while ev and ev[0][0]<=x[0]: ev.pop(0)[1](a)
            a.tick(x[1]+err/4,x[2]['flag'],x[3]); log.append((x[0],a.state,a.word(),a.tries)); dac.append((x[0],a.dac()))
        return a,log,dac
    def wave(p,first,dt=1e-6):
        o=[f'0 {first:g}']; y=first
        for t,v in p:
            if v!=y and t>0: o+=[f'{t:.9g} {y:g}',f'{t+dt:.9g} {v:g}']; y=v
        return 'pwl('+' '.join(o)+')' if len(o)>1 else f'{first:g}'
    # first guess: a supply that is there and stays
    n=int(ts/fw.TICK); a=fw.Ammeter(); start(a); log=[(0.0,a.state,a.word(),0)]; dac=[(0.0,a.dac())]
    for k in range(1,n): a.tick(1.0,[False]*100); log.append((k*fw.TICK,a.state,a.word(),0)); dac.append((k*fw.TICK,a.dac()))
    for turn in range(12):
        w=lambda j:wave([(t+(D_W if t else 0),12*x[j]) for t,_,x,_ in log],12*log[0][2][j]); steps=[(t+u+D_W,max(4.096*z,5e-4)) for t,l in dac for u,z in l]
        d=chan('tb24_'+tag,load,f'{ts}',vset=5.0,mode='amm',vin=vin,vd=wave(steps,max(4.096*dac[0][1][0][1],5e-4)),srcen=w(0),ammen=w(1),bucken=w(2),outen=w(3),ic=ic,cd=cd,tmax=tmax,save=SV,sup=None if full else slow(5e-3 if ic else 0),edit=edit,vstart=vstart,extra=extra,**BY)
        a,l2,dac=replay(d); m=min(len(log),len(l2)); same=all(x[2]==y[2] and x[1]==y[1] for x,y in zip(log[:m],l2[:m])); log=l2
        if same: return d,log,a
    raise RuntimeError(f'{tag}: decisions did not settle')
NEW=lambda **k:(lambda a:a.arm(**k))
def running(u):
    def f(a): a.state='run'; a.t=1.0; a.supply=u
    return f
def pre(v,cb): return f'CB o3 0 {cb}\nRB3 o3 out 0.05\n.ic v(o3)={v} v(out)={v} v(cde)={v}'
REV=lambda i,t,w=3e-6:f'IRP 0 out pwl(0 0 {t} 0 {t+1e-6} 3 {t+1e-6+w} 3 {t+2e-6+w} 0)\nBRL out 0 I={i}*0.5*(1+tanh((V(out)-0.05)*60))\n'
def slow(t1):
    """Saves time: from t1 on the range clock and the comparator window run eight times slower. Nothing in these runs is faster than a DAC ramp of 10 ms by then."""
    n=round(t1/20e-6); t1=n*20e-6; return lambda b:b.replace('VCK rclk 0 pulse(0 3.3 0.2u 5n 5n 2.45u 5u)',f'VCK rclk ckx pulse(0 3.3 0.2u 5n 5n 2.45u 5u {max(4*n,1)})\nVCKX ckx 0 pulse(0 3.3 {t1+5.2e-6:g} 5n 5n 20u 40u)').replace('VDS dstb 0 pulse(0 3.3 14.5u 5n 5n 5u 20u)',f'VDS dstb dsx pulse(0 3.3 14.5u 5n 5n 5u 20u {max(n,1)})\nVDSX dsx 0 pulse(0 3.3 {t1+130e-6:g} 5n 5n 20u 160u)')
HZ2=lambda t,tb=None:(lambda b:HZ(b,t,tb))
CL=[('5 V present','c5','RL out 0 1k',0.05,NEW(),dict(vin=5.0),'run',0),('0.8 V present, 1 kohm','c08','RL out 0 1k',0.05,NEW(supply=0.8),dict(vin=0.8),'run',0),('no supply connected','c0','RL out 0 1k',0.06,NEW(),dict(vin=0,edit=HZ2(1e-9)),'latched',0),('no supply, 200 nA load','c0na','IL out 0 200n\nRX out 0 1e9',0.06,NEW(),dict(vin=0,edit=HZ2(1e-9)),'latched',0),
 ('no supply, DUT of 470 uF still at 3.3 V, the user confirms it by mistake','cpre',pre(3.3,470e-6)+'\nIL out 0 200n',0.08,NEW(vmon=0.825,confirmed=True),dict(vin=0,edit=HZ2(1e-9),cd=1e-6),None,2),
 ('3.3 V, 100 uA, reverse pulse of 3 A for 0.5 us','crev',REV(1e-4,3.2e-3,5e-7),0.09,running(3.3),dict(vin=3.3,ic=True),'run',2),('3.3 V, 1 mA, reverse pulse of 3 A for 3 us','crev1',REV(1e-3,3.2e-3),0.06,running(3.3),dict(vin=3.3,ic=True),'run',1),
 ('3.3 V, 3 mA, the same, supply taken away during the retry, 40 mA more from 32 ms on so that C247 is empty soon','closs',REV(3e-3,3.2e-3)+'BL2 out 0 I=0.04*min(max((time-32m)/10u,0),1)*0.5*(1+tanh((V(out)-0.05)*60))\n',0.08,running(3.3),dict(vin=3.3,ic=True,edit=HZ2(9e-3)),'latched',1),
 ('5 V, 25 ohm, lead off for 1 ms','cback','RL out 0 25',0.05,running(5.0),dict(vin=5.0,ic=True,edit=HZ2(3e-3,4e-3)),None,0),
 ('5 V, 1000 uF plugged in','cplug',f'VCS cs 0 pwl(0 0 2.5m 0 {2.5e-3+1e-7} 1)\nBSH out o3 I=V(out,o3)*(1e-9+20*V(cs))\nRB out 0 1k\nCB o3 0 1000u',0.05,running(5.0),dict(vin=5.0,ic=True,cd=1e-6),'run',0),
 ('5 V, 25 ohm, the user disarms','cuser','RL out 0 25',0.02,running(5.0),dict(vin=5.0,ic=True,events=((8.0e-3,lambda a:a.disarm()),)),'off',0)]
def weak(v,cs,v0):
    """A supply of v that cannot sink, with cs at its terminals; VIN, C247 and cs still have v0 from before (cvs is the node between cs and its series resistance)."""
    return dict(vin=v,edit=lambda b:re.sub(r'(?m)^RVIN vin0 vin \S+$',f'RVIN vin0 vin 1e10\nBSUP 0 vin I=max(0,min(5,({v}-V(vin))/.05))\nCVS vin cvs {cs}\nRVS cvs 0 20m',b),extra=f'.ic v(vin)={v0} v({DMP})={v0} v(cvs)=0')
HI=[('0.8 V stated, the supply gives 5 V, 1 kohm','chi08','RL out 0 1k',0.045,NEW(supply=0.8),dict(vin=5.0),0.8),('3.3 V stated, the supply gives 5 V, 0.5 A','chi33',cc('0 0.5'),0.045,NEW(supply=3.3),dict(vin=5.0),3.3),
 ('0.8 V supply that cannot sink, 100 uF, turned down from 5 V a moment before, 1 kohm','cst08','RL out 0 1k',0.045,NEW(supply=0.8),weak(0.8,100e-6,5.0),0.8),('1.8 V supply that cannot sink, 1 uF, VIN still at 5 V from another supply, 200 nA','cst18','IL out 0 200n\nRX out 0 1e9',0.045,NEW(supply=1.8),weak(1.8,1e-6,5.0),1.8)]
OKS=[('0.8 V stated, 2 % more there, 1 A','cok08',cc('0 1.0'),0.04,NEW(supply=0.8),dict(vin=0.816),0.8),('5 V stated, 2 % more there, 10 mA','cok5',cc('0 0.01'),0.045,NEW(supply=5.0),dict(vin=5.1),5.0)]
# load pulses that pull the terminal down just when the program looks, with the monitor 28 mV low (review 8, X2): the program may be fooled, the load must not see more than the setpoint
def pul(a,i1=1.0,b=24.02,i0=1e-3): return cc(f'0 {i0} {a}m {i0} {a+.001:g}m {i1} {b}m {i1} {b+.001:g}m {i0}')
PER=lambda p,w,i1=1.0:f'VPL pl 0 pulse(1m {i1} {p}m 1u 1u {w}m 1m)\nBIL out 0 I = V(pl)*0.5*(1+tanh((V(out)-0.2)*30))\n'
def again8a(a): a.arm(supply=0.8); a.re=True   # a reconnect after a reverse event
FO=[('0.8 V stated, the supply gives 5 V, load pulse of 1 A for 0.42 ms at the first look','cf1',pul(23.6),0.031,NEW(supply=0.8),dict(vin=5.0),0.8),('   pulse of 0.8 ms','cf2',pul(23.6,b=24.4),0.031,NEW(supply=0.8),dict(vin=5.0),0.8),
 ('0.8 V supply that cannot sink, 100 uF there and C247 still at 5 V, pulse of 1 A','cf3',pul(23.6),0.031,NEW(supply=0.8),weak(0.8,100e-6,5.0),0.8),('   50 us earlier','cf4',pul(23.55),0.031,NEW(supply=0.8),weak(0.8,100e-6,5.0),0.8),('   50 us later','cf5',pul(23.65),0.031,NEW(supply=0.8),weak(0.8,100e-6,5.0),0.8),('   1.2 A','cf6',pul(23.6,1.2),0.031,NEW(supply=0.8),weak(0.8,100e-6,5.0),0.8),
 ('0.8 V stated, the supply gives 5 V, 1 A for 0.42 ms of every millisecond','cf7',PER(20.6,0.42),0.031,NEW(supply=0.8),dict(vin=5.0),0.8),('   the same during a reconnect by rule 8a','cf8',PER(20.6,0.42),0.036,again8a,dict(vin=5.0),0.8),('3.3 V stated, the supply gives 5 V, 1 A for 0.42 ms of every millisecond','cf9',PER(20.6,0.42),0.031,NEW(supply=3.3),dict(vin=5.0),3.3)]
FO=[x[:5]+(dict(x[5],err=-0.028,full=True,tmax='3u'),x[6]) for x in FO]
LATE=[('3.3 V stated and there, then turned up to 5 V by 1 V per ms, 10 mA','cr33',cc('0 0.01'),0.013,running(3.3),dict(vin='pwl(0 3.3 4m 3.3 5.7m 5)',vstart=3.3,ic=True,full=True,tmax='2u'),3.3),('0.8 V stated and there, then turned up to 5 V by 1 V per ms, 10 mA','cr08',cc('0 0.01'),0.014,running(0.8),dict(vin='pwl(0 0.8 4m 0.8 8.2m 5)',vstart=0.8,ic=True,full=True,tmax='2u'),0.8)]
def soft(v,rs): return dict(vin=v,edit=lambda b:re.sub(r'(?m)^RVIN vin0 vin \S+$',f'RVIN vin0 vin {rs:g}',b),full=True,tmax='3u')
SAG=[(f'{u} V stated, {v} V there behind {(v-lo)/1.0:.2f} ohm, a load of 1 A for {b-a:.1f} ms pulls VIN down and ends','csag'+f'{u}{v}'.replace('.',''),pul(a,b=b),round(b/1e3+0.0092,4),NEW(supply=u),soft(v,(v-lo)/1.0),u,v) for u,v,lo,a,b in ((0.8,1.2,0.83,22.4,24.8),(0.8,1.8,0.83,22.4,24.8),(0.8,2.5,0.84,22.4,28.4),(0.8,3.3,0.84,22.4,30.4),(0.8,5.0,0.84,12.0,28.4),(3.3,5.0,3.33,22.4,28.4))]   # the pulse is long enough for C247 to follow: five times 220 uF and that resistance, or more. The softest supply takes so long that rule 7 sees the wrong voltage meanwhile; there the load draws its current before the ramp begins
SAG+=[('   the same with 1.8 V for a stated 0.8 V during a reconnect by rule 8a','csagr',pul(23.2,b=24.8),0.034,again8a,soft(1.8,0.97),0.8,1.8)]
FO+=[('0.8 V stated, the supply gives 5 V, 0.1 uF at the load, pulse of 1.2 A for 0.8 ms','cf10',pul(23.6,1.2,24.4),0.031,NEW(supply=0.8),dict(vin=5.0,cd=1e-7,err=-0.028,full=True,tmax='3u'),0.8)]
JUMP=('0.8 V stated and there, then a jump to 5 V in 1 us, 10 mA','cj08',cc('0 0.01'),0.045,running(0.8),dict(vin='pwl(0 0.8 4m 0.8 4.001m 5)',vstart=0.8,ic=True,tmax='2u'),0.8)
CL+=[x[:6]+('latched' if x in HI+LATE or x is JUMP else 'run' if x in OKS else None,0) for x in HI+OKS+FO+LATE+[JUMP]+SAG]
def cl(x): return closed(x[1],x[2],x[3],x[4],**x[5])
J=[(amm,(t,v,l,ts,cd,None,None,T,'100u' if ts>1 else '20u' if ts>0.09 else '5u',z)) for _,t,v,l,ts,cd,z in LOSS]+[(ins,x[1:]) for x in INS]+[(full,())]+[(cl,(x,)) for x in CL]
N=list(range(len(J))); N.sort(key=lambda k:-(J[k][0] is cl)); R_=pmap([J[k] for k in N],30); R=[None]*len(J)   # the longest ones first
for k,r in zip(N,R_):
    if isinstance(r,Exception): print(J[k][1][0]); raise r
    R[k]=r
r_loss,r_ins,r_full,r_cl=R[:len(LOSS)],R[len(LOSS):len(LOSS)+len(INS)],R[len(LOSS)+len(INS):][:1],R[len(LOSS)+len(INS)+1:]
def guard_amm(d,gain=1.0):
    g=fw.Ammeter(); g.state='run'
    for x in rows(d,gain=gain):
        if not g.tick(x[1],x[2]['flag'])[1]: return x[0],g.why or 'restart by rule 8a'
    return None,None
SEEN=[]
for (l,t,v,ld,ts,cd,z),d in zip(LOSS,r_loss):
    tt,why=guard_amm(d,gain=1.02); SEEN.append((t,v,ld,cd,z,tt)); C.add(f'Supply lost: {l}: noticed after ("{why}")',(tt-T)*1e3 if tt else 1e9,'ms',None,dict(l5_10=10,l5_25=10,l5_100=100,l33_1k=400,l08_1k=100,l08_na=20,l5_na=20,l08_na1=200,l5_na1=20)[t])
for (l,t,v,cb,ts),d in zip(INS,r_ins):
    tt,why=guard_amm(d,gain=0.98); C.add(f'Not a lost supply: {l}: latched off'+(f' ({why})' if why else ''),int(why is not None and 'restart' not in why),'',None,0,'d'); C.add('   time below the limit of 0.6 V (3 ms allowed)',(np.gradient(d['time'])*((d['v(vmon)']*4*0.98<0.6)&(d['time']>T))).sum()*1e3,'ms',None,2)
d=r_full[0]; tt,why=guard_amm(d,gain=0.98); C.add('Not a lost supply: 0.8 V and 1 A, VMON reads 2 % low: switched off',int(tt is not None),'',None,0,'d'); C.add('   lowest reading over the limit of 0.6 V',(4*0.98*d['v(vmon)'][d['time']>1e-3].min()-0.6)*1e3,'mV',50,None)
for (l,t,ld,ts,st,kw,want,tr),(d,log,a) in zip(CL,r_cl):
    path=[]; [path.append(x[1]) for x in log if not path or path[-1]!=x[1]]; print(f'    {l}: {" > ".join(path)}; retries {a.tries}')
    w=(d['time']>2e-3)&~((d['time']>4e-3)&(d['time']<4.006e-3)&(t=='cback')); ibk=np.abs(d['i(vin0)'][w]).max()   # not the first 5 us of a lead that is put on: the input capacitors charge
    if want: C.add(f'Rules and circuit together: {l}: ends in the state "{log[-1][1]}"'+(f' ({a.why})' if a.why else ''),int(log[-1][1]==want),'(1: as intended)',1,None,'d')
    for x in HI+OKS+FO+LATE:
        if x[1]==t: top=fw.Ammeter(x[6]).top(); C.add((l+' (monitor 28 mV low, ends in "'+log[-1][1]+'"): ' if x in FO else '   ')+'highest voltage at the output against what was stated',(d['v(out)'].max()/x[6]-1)*100,'%',None,{0.8:125,3.3:34}[x[6]] if x in LATE else (100*((top+0.08)/x[6]-1) if x in FO else {0.8:24,1.8:16,3.3:12,5.0:3}[x[6]]))   # a load pulse that ends lets the regulator rise by up to 80 mV for a moment; a supply that is turned up above the stated voltage is ahead of the regulator until that has left its end position; print(f'    highest output {d["v(out)"].max():.3f} V, setpoint of rule 7 {top:.3f} V')
    for x in SAG:
        if x[1]==t: g_=np.gradient(d['time']); u=fw.Ammeter(x[6]).top()+0.1; C.add(l+f' (ends in "{log[-1][1]}"): highest voltage at the output against the {x[7]} V of the supply',d['v(out)'].max()/x[7]*100,'%',None,101); C.add('   highest voltage at the output',d['v(out)'].max(),'V',None,x[7]*1.01); o=d['v(out)']; m_=int(np.argmax(o)); C.add('   the regulator takes over: from passing the setpoint to the highest voltage',(d['time'][m_]-d['time'][:m_][o[:m_]<u-0.1][-1])*1e3,'ms',None,3); C.add(f'   time above {u:.2f} V, 0.1 V over the setpoint; 10 uF at the load and 1 mA keep the voltage longer than the regulator needs',(g_*(o>u)).sum()*1e3,'ms',None,10); C.add('   lowest VIN during the pulse',d['v(vin)'][d['time']>22.5e-3].min(),'V',0.7*x[6],None); C.add('   the user is told why ("supply too high")',int(a.why=='supply too high'),'(1: yes)',1,None,'d')
    if t=='cj08': g_=np.gradient(d['time']); C.add('   highest voltage at the output: the regulator needs a moment to take over',d['v(out)'].max(),'V',None,5.3); C.add('   time above 1.1 V',(g_*(d['v(out)']>1.1)).sum()*1e3,'ms',None,5)
    if t in [x[1] for x in HI+LATE+[JUMP]]: C.add('   the user is told why ("supply too high")',int(a.why=='supply too high'),'(1: yes)',1,None,'d')
    if t=='cpre': C.add(f'Rules and circuit together: {l}: ever shown as running',int(any(x[1]=='run' for x in log)),'',None,0,'d'); C.add('   retries in 80 ms (the event flag shows the missing supply)',a.tries,'',2,None,'d')
    if t in('crev','crev1','closs'): C.add('   retries',a.tries,'',tr,6,'d'); C.add('   highest current at the supply terminal',ibk,'A',None,10)
    if t=='cplug': C.add('   restarts',a.tries,'',None,2,'d'); C.add('   output at the end',d['v(out)'][-1],'V',4.85,5.05)
    if t in('crev','crev1'): C.add('   output at the end',d['v(out)'][-1],'V',0.97*3.3,1.01*3.3)
    if t=='cback': C.add(f'Rules and circuit together: {l}, back before the 3 ms are over: ends with the output at',d['v(out)'][-1],'V',4.85,5.05); C.add('   highest current at the supply terminal',ibk,'A',None,10)
    if t=='cuser': C.add('   output current afterwards',np.abs(d['i(vis)'][d['time']>8.6e-3]).max()*1e3,'mA',None,1)
g=fw.Ammeter(); g.arm(vmon=0.2); C.add('Start with 0.8 V already at the terminal: the state machine asks first',int(g.state=='ask'),'',1,None,'d')
def order(fault,vt,ev):
    g=fw.Ammeter(); g.state='run'; g.low=2e-3; g.evt=0.5e-3; g.flt=19.5e-3 if fault else 0; g.tick(vt/4,[ev]*100,fault); return g.state,g.why
C.add('Fault, lost supply and event flag in the same millisecond: order of the decisions wrong',int(order(True,0.1,True)!=('latched','FLT_N'))+int(order(False,0.1,True)!=('latched','supply lost'))+int(order(False,3.0,True)!=('pause',None)),'',None,0,'d')
n=fw.Ammeter(); n.arm(); D=[]
for k in range(30):
    n.tick(1.0,[False]*100); D+=[z for _,z in n.dac()]
C.add('Largest step of the DAC during a start',max(np.diff([0.0]+D))*100,'%',None,1.01)
# second pass: the control word comes at the time that the rule found, the lead is put on again 1 ms later
def again(x):
    t,v,ld,cd,z,tt=x; off=tt+fw.SHIFT; tb=off+1e-3; return tb,amm(t+'_back',v,ld,round(tb+4e-3,5),cd,tb=tb,off=off,tmax='20u' if tb>0.1 else '2u',zero=z)
S5=[x for x in SEEN if x[-1] and x[-1]<0.2]
for x,r in zip(S5,pmap([(again,(x,)) for x in S5],8)):
    if isinstance(r,Exception): print(x); raise r
    tb,d=r; w=d['time']>tb+5e-6; C.add(f'Lead back 1 ms after the control word ({x[0]}): highest current at the output',np.abs(d['i(vis)'][w]).max()*1e3,'mA',None,1); idmp=(d['v(vin)']-d[f'v({DMP})'])/0.12; C.add('   highest current from the supply into the channel, without that of the damping capacitor',np.abs(-d['i(vin0)']-idmp)[w].max()*1e3,'mA',None,30); C.add('   highest current from the supply (50 mohm) into C247 behind R284',idmp[d['time']>tb].max(),'A',None,40)
a_=lambda u:fw.Ammeter(u); gap=[min(f_(u) for u in np.arange(0.8,5.251,0.01)) for f_ in (lambda u:a_(u).high()-1.02*u-fw.Source.V_ERR,lambda u:a_(u).top()-fw.UNITS[-1]-RBY-fw.Source.V_ERR-a_(u).high())]
C.add('Supply voltage stated by the user, 0.8 to 5.25 V: distance of the threshold "supply too high" from what a supply that is 2 % high can read, with 30 mV of error in VMON, least',gap[0]*1e3,'mV',5,None); C.add('   from what the regulator holds when VIN is too high (1 A, path of 65 mohm and the bypass switch, setpoint and VMON together 30 mV low as rule 16 allows), least',gap[1]*1e3,'mV',3,None)
f,ax=fig(1,h=2.6)
for (l,t,*_),d,c in zip(LOSS[:2]+[LOSS[3]],[r_loss[0],r_loss[1],r_loss[3]],S): ax[0].plot((d['time']-T)*1e3,4*d['v(vmon)'],color=c,label=l)
ax[0].axhline(0.6,color=S[3],lw=1); ax[0].set_xlim(-1,30); ax[0].legend(); ax[0].set_ylabel('4 x VMON (V)'); ax[0].set_xlabel('Time after the supply is lost (ms)'); save(f,'tb24_loss','A supply that is lost in ammeter mode: what the program sees')
sys.exit(0 if C.save() else 1)
