"""Protection: overload latch (time, energy, hot-plug limit, reset), dead shorts in source mode that make the regulator retry until firmware ends it, a short behind one ESR branch that firmware has to end, charging 470 uF through 220 ohm without a trip,
and the current that the control registers, the mode switch and the small FETs carry at every mode change."""
import sys,os; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
from bench import *; from style import *
import static
C=Checks('tb16_protection'); T=2e-3; SV='v(trip) v(tmr) v(outg)'
SW=lambda r:f'VCS cs 0 pwl(0 0 {T} 0 {T+1e-7} 1)\nBSH out o3 I=V(out,o3)*(1e-9+{1/r}*V(cs))\nRB out 0 1k\n'
HALT=lambda b: re.sub(r'(?m)^(VCK rclk|VDS dstb) 0 pulse\((.*) ([\d.]+)u\)$',lambda m:f'{m[1]} 0 pulse({m[2]} {m[3]}u {int((T+4e-3)/float(m[3])*1e6)})',b)   # saves time: the clocks stop 4 ms after the event, the range (then the 50 mohm one) holds
def mk(n,mode,v,load,ts,cd): return chan('tb16_'+n,load,T+ts,vset=v,mode=mode,vin=v if mode=='amm' else 0,cd=cd,tmax='2u',save=SV,sup=HALT if ts>12e-3 else None)
def over(n,mode,v,r,ts,cd=10e-6): return mk(n,mode,v,SW(r)+'VO3 o3 0 0\n',ts,cd)
def plug(n,mode,v,cb,ts): return mk(n,mode,v,SW(0.05)+f'CB o3 0 {cb}\n',ts,1e-6)
OV=[('Ammeter 5 V into 1.5 ohm','amm5_1R5','amm',5.0,1.5,14e-3),('Ammeter 5 V shorted (50 mohm)','amm5_short','amm',5.0,0.05,14e-3),('Ammeter 0.8 V into 0.3 ohm','amm08_0R3','amm',0.8,0.3,50e-3),('Source 3.3 V into 1.5 ohm','src33_1R5','src',3.3,1.5,26e-3),
('Source 5 V shorted (50 mohm)','src5_short','src',5.0,0.05,50e-3),('Source 3.3 V shorted (50 mohm)','src33_short','src',3.3,0.05,60e-3),('Source 0.8 V into 0.35 ohm','src08_0R35','src',0.8,0.35,60e-3),('Source 0.8 V shorted (50 mohm)','src08_short','src',0.8,0.05,60e-3)]
PL=[('Ammeter 5 V, 470 uF hot-plugged','amm5_470u','amm',5.0,470e-6,10e-3,0),('Source 5 V, 470 uF hot-plugged','src5_470u','src',5.0,470e-6,16e-3,0),('Ammeter 5 V, 1000 uF hot-plugged','amm5_1000u','amm',5.0,1000e-6,12e-3,0),('Ammeter 5 V, 2200 uF hot-plugged','amm5_2200u','amm',5.0,2200e-6,14e-3,1)]
# ESR bank: a short behind the 6.2 ohm branch alone stays below the current limit. The energy counter of the firmware ends it (tb20: 126 ms, and 0.1 s of the watchdog at most); here it lasts 0.5 s. 220 ohm into 470 uF is allowed and must not trip the latch
FW=0.5
def bank(n,k,load,ts,cd,ic,h): return chan('tb16_'+n,load,ts,vset=5.0,cd=cd,tmax='20u',ic=ic,lock=12,esrcode=[int(j==k) for j in range(13)],outen=f'pwl(0 12 {T+FW} 12 {T+FW+1e-6} 0)' if n=='g7_short' else None,save=SV+' v(esr)',sup=lambda b:re.sub(r'(?m)^(VCK rclk|VDS dstb) 0 pulse\((.*) ([\d.]+)u\)$',lambda m:f'{m[1]} 0 pulse({m[2]} {m[3]}u {int(h/float(m[3])*1e6)})',b))
BK=[('g7_short',7,SW(0.05)+'VO3 o3 0 0\n',0.55,10e-6,True,6e-3),('r220_470u',12,'RL out 0 1meg\n',0.45,470e-6,False,20e-3)]
# mode changes at 5 V: probes in the pins of U211 and in the drains of Q216, Q217
def probe(b):
    x=[l for l in b.splitlines() if re.match(r'XU\d11 ',l)][0]; w=x.split(); y=w[:]; add=[]
    for k in (1,2,3,4,5,10,11,12,14,15): y[k]=f'pu{k}'; add.append(f'VPU{k} {w[k]} pu{k} 0')
    b=b.replace(x,' '.join(y)+'\n'+'\n'.join(add))
    for q in ('16','17'): b=re.sub(rf'(?m)^XQ(\d){q} (\S+) ',rf'VPQ{q} \2 pq{q} 0\nXQ\g<1>{q} pq{q} ',b)
    b=re.sub(r'(?m)^(VS|VA) (srcq|ammq) 0 (.*)$',r'\1 \2s 0 \3\nR\1 \2s \2 300',b)   # the control register drives these lines through about 300 ohm; the probes VS and VA then carry its output current
    return b.replace('.save ','.save i(vpu1) i(vpu2) i(vpu15) i(vpu3) i(vpu4) i(vpu5) i(vpu10) i(vpu11) i(vpu12) i(vpu14) i(vpq16) i(vpq17) i(vs) i(va) ')
ON='pwl(0 0 2m 0 2.0001m 12 4m 12 4.0001m 0)'; OFF='pwl(0 12 4m 12 4.0001m 0)'
MD=[('Ammeter on and off','g_amm',dict(mode='amm',vin=5.0,ammen=ON,srcen=0,outen=ON,ic=False)),('Source on and off','g_src',dict(srcen=ON,bucken=12,outen=ON,ic=False)),('Ammeter off while running','g_amm_off',dict(mode='amm',vin=5.0,ammen=OFF,outen=OFF)),('Source off while running','g_src_off',dict(srcen=OFF,bucken=12,outen=OFF)),
('Source to ammeter in one step','g_swap',dict(vin=5.0,srcen=OFF,ammen='pwl(0 0 4m 0 4.0001m 12)',bucken=12))]
def mode(n,k): return chan('tb16_'+n,cc('0 0.1'),7e-3,vset=5.0,cd=10e-6,edit=probe,tmax='200n',**k)
# reset of the latch: only its own parts, driven at LIMO and OUT_EN
LP=['R271','R272','R273','R274','C239','D210','U212','R292']
def reset(ms):
    n='\n'.join(static.CH[r] for r in LP)
    return run(PRE+f'tb16_reset_{ms}',supplies(False).replace(CLOCKS,'')+'\n.include ../models/kicad.lib\n'+n+f'''
RX1 a1o_lim 0 1meg
RX2 net__u212a_inp 0 1meg
RX3 run_div 0 1meg
RX4 hold v12 10k
RX5 ready v12 10k
VL limo 0 pwl(0 0 5m 0 5.01m 11 40m 11 40.01m 0.02)
VOE outen 0 pwl(0 12 100m 12 100.01m 0 {100+ms}m 0 {100+ms+0.01}m 12)
.options method=gear reltol=1e-3 abstol=1e-11 vntol=1e-5
.tran 5u {150+ms}m 0 100u uic
.save v(trip) v(tmr) v(fltn)
'''.replace('.include ../models/kicad.lib\n.include','.include'),refs=False)[0]
RT=(200,300,400,500)
import time
def tim(f,*a):
    s=time.time(); r=f(*a); print(f'    {a[0]}: {time.time()-s:.0f} s',flush=True) if os.environ.get('QPP_TIME') else 0; return r
R=pmap([(tim,(over,)+x[1:]) for x in OV]+[(tim,(plug,)+x[1:6]) for x in PL]+[(tim,(mode,)+x[1:]) for x in MD]+[(tim,(bank,)+x) for x in BK]+[(tim,(reset,m)) for m in RT],16)
for r in R:
    if isinstance(r,Exception): raise r
A=R[:len(OV)]; P=R[len(OV):len(OV)+len(PL)]; M=R[len(OV)+len(PL):-len(RT)-len(BK)]; G7,R22=R[-len(RT)-len(BK):-len(RT)]; RS_=R[-len(RT):]
for (l,n,m,v,r,ts),d in zip(OV,A):
    t=d['time']; a=t>T; dt=np.gradient(t); i=d['i(vis)']; src='v(vbuck)' if m=='src' else 'v(vin)'; p=(d[src]-d['v(vreg)'])*i; k=np.where(a&(d['v(trip)']>6))[0]
    if n in ('src5_short','src33_short'):   # the buck rail collapses at once and the start-up hold retries softly; the limiter is never active long enough for the latch, and nothing gets warm
        ev=np.diff((d['v(evt)']>1.65).astype(int)); u=t[1:][ev>0]; u=u[u>T]; e=t[-1]-T; C.add(l+', the channel retries: average current',avg(t,i,T+1e-3,t[-1])*1e3,'mA',None,1000); C.add('   average power in the pass stage',(p*dt)[t>T+1e-3].sum()/(e-1e-3),'W',None,0.5); C.add('   peak current',i[a].max(),'A',None,45); C.add('   average power in the 50 mohm shunt',(i*i*dt)[t>T+1e-3].sum()*0.05/(e-1e-3)*1e3,'mW',None,100)
        C.add('   first event flag after',(u[0]-T)*1e6 if len(u) else 1e9,'us',None,5); C.add('   highest output from then on (firmware switches off when VMON stays below 75 % of the setpoint)',d['v(out)'][t>T+1e-3].max()/v*100,'% of setpoint',None,25); continue
    short='short' in n; f0=np.where(a&(d['v(fltn)']<1))[0]; C.add(l+': FLT_N low after',(t[f0[0]]-T)*1e3 if len(f0) else 1e9,'ms',None,60)   # at the latest when the latch acts; the event flag of the frame reports a short within microseconds (tb07)
    if len(k):
        C.add('   output latched off after',(t[k[0]]-T)*1e3,'ms',0.5,60); C.add('   current while limiting',avg(t,i,T+(t[k[0]]-T)*0.4,T+(t[k[0]]-T)*0.9),'A',None if short else 1.1,1.6); C.add('   fault line afterwards',d['v(fltn)'][-1],'V',None,0.5); C.add('   current through the output afterwards',abs(avg(t,i,t[-1]-5e-4,t[-1]))*1e3,'mA',None,1)
    else: C.add('   output latched off after',1e9,'ms',0.5,60)
    C.add('   energy in the pass stage',(p*dt)[a].sum()*1e3,'mJ',None,80); C.add('   peak current',i[a].max(),'A',None,45); b=t>T+3e-4; C.add('   highest current later than 0.3 ms after the fault',i[b].max(),'A',None,10); C.add('   energy in the 50 mohm shunt',(i*i*dt)[a].sum()*48,'mJ',None,30)
d=G7; t=d['time']; e=T+FW; p=(d['v(esr)']-d['v(viso)'])**2/6.2; dt=np.gradient(t)
C.add('5 V shorted behind the 6.2 ohm ESR branch alone: current (below the current limit)',avg(t,d['i(vis)'],T+0.1,e-1e-3),'A',None,1.2); C.add('   power in the branch until firmware switches the output off',avg(t,p,T+0.05,e-1e-3),'W',None,4.2); C.add('   energy in the 1 W 2512 resistor in 0.5 s (five times its rating for 1 s: 5 J)',(p*dt)[t>T].sum(),'J',None,2.5); C.add('   current after that',abs(avg(t,d['i(vis)'],t[-1]-5e-3,t[-1]))*1e3,'mA',None,1)
d=R22; C.add('5 V through the 220 ohm branch into 470 uF from 0 V: trip line stays low',d['v(trip)'].max(),'V',None,1); C.add('   charged to the end value',d['v(out)'][-1]/5*100,'%',97,None)
# registers that drive the ESR gates: 2.7 kohm arrays in the lines, also with 12.36 V and a 5 % low resistor
C.add('ESR gate lines: highest current a register output can carry (12.36 V over 2.7 kohm - 5 %)',12.36/2.565,'mA',None,10)
for (l,n,m,v,cb,ts,trip),d in zip(PL,P):
    t=d['time']; x=d['v(trip)'].max()>6
    if trip: C.add(l+': the latch trips (documented limit)',float(x),'',1,None); continue
    C.add(l+': latch stays quiet, highest timer voltage (trips at 0.35 V)',d['v(tmr)'].max(),'V',None,0.33); C.add('   charged to the end value',d['v(out)'][-1]/v*100,'%',97,None)
def slow(t,i,w,h=20e-9):
    """Highest average over 20 ns: anything shorter only charges the pin capacitance of the switch itself."""
    q=np.concatenate([[0],np.cumsum(np.diff(t)*(i[1:]+i[:-1])/2)]); return np.abs((np.interp(t+h,t,q)-q)/h)[w].max()
for (l,n,k),d in zip(MD,M):
    w=d['time']>1.9e-3; u=max(slow(d['time'],d[f'i(vpu{q})'],w) for q in (1,2,3,4,5,10,11,12,14,15)); g=max(np.abs(d[f'i({x})'][w]).max() for x in ('vs','va')); q=max(np.abs(d[f'i(vpq{x})'][w]).max() for x in ('16','17')); C.add(l+', 5 V: peak current in the switch pins of U211, averaged over 20 ns',u*1e3,'mA',None,10); C.add('   peak output current of the control register',g*1e3,'mA',None,10); C.add('   peak current in Q216 and Q217 (rated 220 mA)',q*1e3,'mA',None,200)
for ms,d in zip(RT,RS_):
    t=d['time']; w=t>0.1+ms*1e-3+20e-3; print(f'    OUT_EN low for {ms} ms: latch afterwards {"still set" if d["v(trip)"][w].max()>6 else "cleared"}, timer at {np.interp(0.1+ms*1e-3,t,d["v(tmr)"]):.2f} V')
d=RS_[-1]; t=d['time']; w=t>0.62; C.add('Latch stays set until OUT_EN goes low',d['v(trip)'][(t>0.05)&(t<0.1)].min(),'V',9,None); C.add('Latch cleared by holding OUT_EN low for 0.5 s: trip line afterwards',d['v(trip)'][w].max(),'V',None,0.5); C.add('   timer when OUT_EN returns (trips at 0.35 V)',np.interp(0.6,t,d['v(tmr)']),'V',None,0.25); C.add('   fault line released',d['v(fltn)'][w].min(),'V',3,None)
f,ax=fig(3,h=1.8,sharex=False)
for a,k,l in ((ax[0],1,'Ammeter 5 V shorted'),(ax[1],3,'Source 3.3 V into 1.5 ohm')):
    d=A[k]; t=(d['time']-T)*1e3; a.plot(t,d['i(vis)'],color=S[0],label='Output current (A)'); a.plot(t,d['v(tmr)']*4,color=S[1],label='Timer voltage x 4 (V)'); a.set_title(l); a.set_ylim(-0.1,7.5 if 'short' in l else 3); a.set_xlim(-0.5,None)
ax[0].legend(ncol=2); d=RS_[-1]; ax[2].plot(d['time']*1e3,d['v(trip)'],color=S[3],label='TRIP'); ax[2].plot(d['time']*1e3,d['v(tmr)'],color=S[1],label='Timer'); ax[2].set_title('Latch set at 5 ms overload, OUT_EN low from 100 to 600 ms'); ax[2].legend(ncol=2); ax[2].set_ylabel('V'); ax[2].set_xlabel('Time (ms)'); save(f,'tb16_overload','Overload latch')
sys.exit(0 if C.save() else 1)
