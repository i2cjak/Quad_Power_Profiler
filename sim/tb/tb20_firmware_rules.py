"""The protection rules of the firmware, decided from what the instrument measures. sim/fw_rules.py is the reference implementation: it sees VMON (20 readings per millisecond), the current frames of 10 us with range tag and event flag, and FLT_N,
all taken from the simulated circuit. Source mode with the ESR bank: loads that are allowed must never be switched off, shorts must end before a resistor is hurt, also when the samples are unusable or the task stalls.
Loads that switch in step with the sampling, or faster than the amplifier, must not hide heat from the rules: the estimate for a branch is never below its real power, and an overload ends however steady its readings are.
Pulses of 25 to 400 ns, far too short for the amplifier and the event flag, are swept over width, rate, lead inductance and bank: the estimate has to stay above the real power without any assumption about the peak.
The published continuous currents, as printed in DESIGN.md, hold for every resistance of their row, with every calibration error in the unlucky direction, and in the circuit.
The rules of ammeter mode are in tb24_ammeter_rules."""
import sys,os; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
from bench import *; from style import *
import fw_rules as fw
C=Checks('tb20_firmware_rules'); T=2e-3; DMP=f'net__c{CHN+1}47_pad1'; SV=f'v(vmon) v(trip) v(tmr) v(outg) v(amm_g) v({DMP})'
def halt(h): return lambda b: re.sub(r'(?m)^(VCK rclk|VDS dstb) 0 pulse\((.*) ([\d.]+)u\)$',lambda m:f'{m[1]} 0 pulse({m[2]} {m[3]}u {int(h/float(m[3])*1e6)})',b)   # saves time: the range clocks stop at h, the range is locked or settled
CAL=1.0   # range 5 calibrated at 1 A, set below from a run
def rows(d,**k): return fw.ticks(d,lambda x,r:(x-VOFS)/GAIN/reff(r)*np.where(np.asarray(r)==5,CAL,1.0),**k)
LOAD=lambda r:f'BLD out 0 I=V(out)/{r}*min(max((time-{T})/20u,0),1)\nRLK out 0 1meg'
# ---- source mode ----
def src(tag,v,br,load,ts,cd=10e-6,bypass=False,ic=True,outen=None,tmax='20u',h=8e-3): return chan('tb20_'+tag,load,f'{ts}',vset=v,cd=cd,esrcode=[int(bypass)]+[int(k in br) for k in range(1,13)],lock=0 if bypass else 12,ic=ic,sup=halt(h) if ts>h else None,outen=outen,tmax=tmax,save=SV)
PULSE='pwl(0 0 2m 0 2.01m 0.5 22m 0.5 22.01m 0 102m 0 102.01m 0.5 122m 0.5 122.01m 0)'
OK=[('5 V, 100 ohm branch, 100 ohm load','v100',(5.0,(11,),LOAD(100),0.06)),('5 V, 220 ohm branch charges 470 uF from 0 V','v220',(5.0,(12,),'RL out 0 1meg',0.6,470e-6,False,False)),('5 V, 12 ohm branch, 12 ohm load','v12',(5.0,(8,),LOAD(12),0.06)),('5 V, 24 ohm branch, 24 ohm load','v24',(5.0,(9,),LOAD(24),0.06)),
 ('5 V, 3.3 ohm as rule 11 makes it (6.2, 12, 24, 47 and 220 ohm), 9 ohm load','v3r3',(5.0,fw.pick(3.3,5.0)[0],LOAD(9),0.06)),('5 V, 3.3 ohm branch alone, 10 ohm load','v3r3a',(5.0,(6,),LOAD(10),0.06)),('5 V, 12 ohm branch, 3 ohm load','v12_3',(5.0,(8,),LOAD(3),0.06)),
 ('5 V, 0.75 ohm, 0.33 A','v0r75',(5.0,fw.pick(0.75,5.0)[0],cc(f'0 0 {T} 0 {T+1e-5} 0.33'),0.06)),('5 V, 2 ohm, 0.49 A','v2r',(5.0,fw.pick(2.0,5.0)[0],cc(f'0 0 {T} 0 {T+1e-5} 0.49'),0.06)),('5 V, 0.5 ohm, 0.49 A','v0r5',(5.0,fw.pick(0.5,5.0)[0],cc(f'0 0 {T} 0 {T+1e-5} 0.49'),0.06)),('4.2 V, 3.3 ohm, 0.69 A','v3r3b',(4.2,fw.pick(3.3,4.2)[0],cc(f'0 0 {T} 0 {T+1e-5} 0.69'),0.06)),('0.8 V, 1.5 ohm branch, 0.3 A','v08',(0.8,(5,),cc(f'0 0 {T} 0 {T+1e-5} 0.3'),0.06)),('5 V, 6.2 ohm branch, 0.5 A for 20 ms every 100 ms','vpulse',(5.0,(7,),f'VPL pl 0 {PULSE}\nBIL out 0 I = V(pl)*0.5*(1+tanh((V(out)-0.2)*30))\n',0.2)),
 ('3.3 V, all twelve branches, 1 A','vall',(3.3,tuple(range(1,13)),cc(f'0 0 {T} 0 {T+1e-5} 1.0'),0.06)),('3.3 V, bank bypassed, 1 A','vbyp',(3.3,(),cc(f'0 0 {T} 0 {T+1e-5} 1.0'),0.06,10e-6,True)),
 ('5 V, bank bypassed, 470 uF plugged in','vplug',(5.0,(),f'VCS cs 0 pwl(0 0 {T} 0 {T+1e-7} 1)\nBSH out o3 I=V(out,o3)*(1e-9+20*V(cs))\nRB out 0 1k\nCB o3 0 470u\n',0.03,1e-6,True))]
# loads that pulse once per millisecond, in step with the protection task: amps, width in us
PL=lambda a,w:f'VCX cx 0 PULSE(0 1 {T*1e6+5:g}u 1u 1u {w}u 1000u)\nBPX out 0 I=V(cx)*{a}*0.5*(1+tanh((V(out)-0.2)*30))+V(out)*1e-6'
def mon(x): return lambda b: re.sub(r'(?m)^((C\d28|C\d34) \S+ \S+) (\S+)$',lambda m:f'{m[1]} {bench_c(m[3])*x:g}',b)   # both filters of the voltage monitor slower or faster
def bench_c(s): return float(s[:-1])*dict(p=1e-12,n=1e-9,u=1e-6)[s[-1]] if s[-1].isalpha() else float(s)
def pulse(tag,br,a,w,x=1): return chan('tb20_'+tag,PL(a,w),'0.05',vset=5.0,cd=10e-6,esrcode=[0]+[int(k in br) for k in range(1,13)],lock=12,sup=halt(8e-3),tmax='5u',save=SV,edit=mon(x) if x!=1 else None)
GOOD=[('6.2 ohm branch, 0.60 A for 330 us of every millisecond','q1',(7,),0.60,330,1),('   monitor filter 15 % slower','q1s',(7,),0.60,330,1.15),('   monitor filter 15 % faster','q1f',(7,),0.60,330,0.85),('6.2 and 12 ohm branches, 1.0 A for 250 us','q2',(7,8),1.0,250,1),('3.3 ohm of rule 11, 1.0 A for 400 us','q3',(7,8,9,10,12),1.0,400,1)]
OVER=[('6.2 ohm branch, 0.76 A for 720 us of every millisecond','o1',(7,),0.76,720,1),('6.2 and 12 ohm branches, 1.1 A for 750 us','o2',(7,8),1.1,750,1),('3.3 ohm branch, 1.2 A for 500 us','o3',(6,),1.2,500,1)]
BAD=[('4.3 V, 3.3 ohm branch, output shorted','s3r3',4.3,(6,),0.05),('5 V, 6.2 ohm branch, output shorted','s6r2',5.0,(7,),0.05),('5 V, 12 ohm branch, output shorted','s12',5.0,(8,),0.05),('3 V, 6.2 and 12 ohm branches, output shorted','s6r2_12',3.0,(7,8),0.05),
 ('2 V, 3.3 ohm branch, output shorted','s3r3_2V',2.0,(6,),0.05),('0.8 V, 1.5 ohm branch, output shorted','s1r5_08',0.8,(5,),0.05),('5 V, 100 ohm branch, output shorted','s100',5.0,(11,),0.05),('5 V, 0.1 ohm branch, output shorted','s0r1',5.0,(1,),0.05)]
def bad(tag,v,br,r,off,rel=False):
    """off: OUT_EN goes low 30 ms after the fault; rel: the control registers are released instead (watchdog reset, CTL_OE), OUT_EN then falls through R271 only."""
    e=f'pwl(0 12 {T+30e-3} 12 {T+30e-3+1e-6} 0)'; return chan(f'tb20_{tag}{"_rel" if rel else ""}',LOAD(r),'0.036' if off else '0.03',vset=v,cd=10e-6,esrcode=[0]+[int(k in br) for k in range(1,13)],lock=12,sup=halt(8e-3),outen=e if off and not rel else None,tmax='5u' if off else '20u',save=SV,
        edit=(lambda b:re.sub(r'(?m)^VOE outen 0 .*$',f'VOE oex 0 12\nSOE oex outen oec 0 SWOE\nVOC oec 0 pwl(0 1 {T+30e-3} 1 {T+30e-3+1e-6} 0)\n.model SWOE SW(Vt=0.5 Vh=0.1 Ron=300 Roff=1e9)\nCOE outen 0 10p',b)) if rel else None)
# loads that switch: name, tag, branches, setpoint, peak (A), frequency, share of the period, delay after CNV, load capacitor and its series resistance, how long. The frames are taken at ten places of the period afterwards
def sw(tag,br,v,a,f,du,dly=0.0,cd=1e-9,esr=0.01,ts=0.0065):
    P=1/f; k=max(P/200,2e-8); return chan('tb20_'+tag,f'VCX cx 0 PULSE(0 1 {T+dly:.9g} {k:.4g} {k:.4g} {P*du-k:.6g} {P:.9g})\nBPX out 0 I=V(cx)*{a}*0.5*(1+tanh((V(out)-0.2)*30))+V(out)*1e-6',f'{ts}',vset=v,cd=cd,esr=esr,esrcode=[0]+[int(q in br) for q in range(1,13)],lock=12,sup=halt(3e-3),tmax=f'{min(P*1e6/20,0.5):.4g}u',save=SV)
S33=fw.pick(3.3,5.0)[0]
SW=[('6.2 ohm, 5 V, 0.88 A, 100 kHz in step with CNV, 10 uF behind 2 ohm','wa',((7,),5.0,0.88,1e5,0.5,0,10e-6,2.0,0.0085),'off'),('6.2 ohm, 5 V, 0.66 A, 4.5 us after CNV, 10 uF behind 2 ohm','wb',((7,),5.0,0.66,1e5,0.5,4.5e-6,10e-6,2.0,0.0085),'on'),('6.2 ohm, 5 V, 0.85 A, 8 us after CNV, 1 uF','wc',((7,),5.0,0.85,1e5,0.5,8e-6,1e-6),None),
 ('6.2 ohm, 5 V, 0.78 A, 50 kHz, no capacitor','wd',((7,),5.0,0.78,5e4,0.5),None),('6.2 ohm, 5 V, 0.78 A, 99.9 kHz (beats with CNV at 100 Hz)','we',((7,),5.0,0.78,9.99e4,0.5,0,1e-9,0.01,0.0145),None),('6.2 ohm, 5 V, 0.78 A, 200 kHz','wf',((7,),5.0,0.78,2e5,0.5),None),('6.2 ohm, 5 V, 0.78 A, 333 kHz','wg',((7,),5.0,0.78,3.33e5,0.5),None),('6.2 ohm, 5 V, 0.78 A, 1 MHz','wh',((7,),5.0,0.78,1e6,0.5,0,1e-9,0.01,0.0055),None),
 ('3.3 ohm branch, 5 V, 1.35 A, 100 kHz','wi',((6,),5.0,1.35,1e5,0.5),'off'),('3.3 ohm branch, 5 V, 1.35 A, 333 kHz, a quarter of the time','wj',((6,),5.0,1.35,3.33e5,0.25),None),('3.3 ohm of rule 11, 5 V, 1.35 A, 100 kHz','wk',(S33,5.0,1.35,1e5,0.5),'on'),
 ('12 ohm branch, 5 V, 0.4 A, 100 kHz, 80 %','wl',((8,),5.0,0.4,1e5,0.8),None),('1.5 ohm branch, 5 V, 1.35 A, 100 kHz, 70 %','wm',((5,),5.0,1.35,1e5,0.7),None),('0.75 ohm branch, 5 V, 1.35 A, 100 kHz, 70 %','wn',((4,),5.0,1.35,1e5,0.7),None),('0.39 ohm branch, 5 V, 1.35 A, 333 kHz, 70 %','wo',((3,),5.0,1.35,3.33e5,0.7),None)]
# more than the instrument is made for: peaks far above the current limit, too short for the limiter. At exactly 100 kHz the readings can be perfectly steady (review 6, U1)
S75=fw.pick(0.75,5.0)[0]
HOT=[(f'{RBR[k-1]:g} ohm branch, 5 V, 3.1 A, {f/1e3:g} kHz, 40 %',f'x{k}_{f/1e3:g}'.replace('.','p'),((k,),5.0,3.1,f,0.4,0,1e-9,0.01,0.0055)) for k in (3,4,5) for f in (2.03e4,1e5,3.01e5,1.003e6)]
HOT+=[('0.75 ohm of rule 11, 5 V, 3.1 A, 100 kHz, 40 %','xs1',(S75,5.0,3.1,1e5,0.4,0,1e-9,0.01,0.0055)),('0.75 ohm of rule 11, 5 V, 3.6 A, 100 kHz, 27 %','xs2',(S75,5.0,3.6,1e5,0.27,0,1e-9,0.01,0.0055)),('0.39 ohm branch, 5 V, 4.0 A, 100 kHz, 31 %','xs3',((3,),5.0,4.0,1e5,0.31,0,1e-9,0.01,0.0055))]
# pulses that are over before U208C has answered (review 7, V1): a sink of 9 A for 89 ns every microsecond. They raise no flag when the divider of U208C is off in the unlucky direction, and every reading is steady
T1=1e-4   # s, the load starts early in the runs that need very small steps: the channel begins them already settled at its setpoint
def unlucky(b):
    """The divider of U208C with every resistor 1 % off, all in the direction that lets the highest peak through, and 5 mV of offset (as 0.45 % more at R229)."""
    k=CHN+1
    for n,x in (('24',1.01),('29',0.9855),('23',0.99),('27',0.99),('28',1.01)): b2=re.sub(rf'(?m)^(R{k}{n} \S+ \S+) (\S+)$',lambda m:f'{m[1]} {float(m[2])*x:g}',b); assert b2!=b,n; b=b2
    return b
SPIKE=[(w,9.0) for w in (0.43,0.249,0.3)]
def spike(w,a):
    return chan(f'tb20_spike_{w}'.replace('.','p'),f'VCX cx 0 PULSE(0 1 {T1} 4n 4n 84.888889n 1u)\nBPX out 0 I=V(cx)*{a}*0.5*(1+tanh((V(out)-0.2)*30))+V(out)*1e-6','0.0025',vset=5.0,cd=1e-10,esrcode=[0]+[int(q in fw.pick(w,5.0)[0]) for q in range(1,13)],lock=12,sup=halt(1.5e-3),tmax='0.02u',save=SV,edit=unlucky)
ALL=tuple(range(1,13)); SETS=[(1,),(3,),fw.pick(0.249,5.0)[0],fw.pick(0.43,5.0)[0],ALL]
def short(br,L,w,P,ron=0.02):
    """A switch of 20 mohm that is closed for w of every P seconds, behind a lead of L; an avalanche clamp at the switch takes the energy of the lead. Returns the bound of rule 12 over the real power, the real power as a share of the rating, highest current in the bank, highest voltage over the bank as a share of what the rule assumes."""
    ld=f'VCX cx 0 PULSE(0 1 {T1} 3n 3n {w-3e-9:.4g} {P:.9g})\n'+(f'LLD out outl {L}\nRLD out outl 100\nCLD outl 0 100p\nDCL 0 outl DCLX\n.model DCLX D(IS=1p N=1.2 BV=12 IBV=1m RS=0.2 CJO=100p)\n' if L else 'RLD out outl 1m\n')+f"GSW outl 0 cur='V(outl)*(1e-9+V(cx)/{ron})'\nRLK out 0 1meg"
    d=chan(f'tb20_short_{"_".join(map(str,br)) if len(br)<12 else "all"}_{L*1e9:g}_{w*1e9:g}_{P*1e9:g}'.replace('.','p'),ld,T1+1.6e-4,vset=5.0,cd=1e-10,esrcode=[0]+[int(q in br) for q in range(1,13)],lock=12,tmax=f'{min(w/12,8e-9)*1e9:.3g}n',edit=unlucky)
    t=d['time']; e=t[-1]-1e-9; a=e-round(4e-5/P)*P; u=d['v(vs)']-d['v(viso)']; g=fw.Source(5.0,br,False); s=t>a; real=(g.k*avg(t,u*u,a,e))[g.on]; b=g.heat(avg(t,d['v(out)'],a,e))[0][g.on]
    return float((b/real).min()*100),float((real/fw.PW[g.on]).max()*100),float(u[s].max()/g.bank),float(u[s].max()/((5+g.V_ERR)*g.bank/(g.bank+g.path))*100),float(100*np.average(d['v(evt)'][s]>1.65,weights=np.gradient(t)[s]))
SHORT_=[(b,L,w,1e-6) for b in SETS for L in (0,1e-8,3e-8) for w in (4e-8,8.5e-8,1.5e-7)]+[(b,L,w,P) for b in ((1,),SETS[3]) for L,w,P in ((1e-8,2.5e-8,3e-7),(1e-7,1e-7,3e-7),(1e-7,4e-7,3e-6),(1e-6,4e-7,3e-6))]
def burst():
    """0.39 ohm branch, 5 V: 5 A pulses at 100 kHz for 0.4 ms of every millisecond, 3 A pulses in the rest. The first ones raise the flag; the converter still works in more than half of the frames."""
    return chan('tb20_burst',f'VCX cx 0 PULSE(0 1 {T} 50n 50n 2.2u 10u)\nVCB cb 0 PULSE(0 1 {T} 1u 1u 398u 1000u)\nBPX out 0 I=V(cx)*(3+2*V(cb))*0.5*(1+tanh((V(out)-0.2)*30))+V(out)*1e-6','0.0085',vset=5.0,cd=1e-9,esrcode=[0,0,0,1]+[0]*9,lock=12,sup=halt(3e-3),tmax='0.25u',save=SV)
# pulses with exactly the mean current that the table of DESIGN.md allows, 1 kHz: resistance, setpoint, low and high current as shares of the mean
LIM=[(3,4.2,0.4624,1.5376),(0.75,5.0,0.4286,1.5714),(2,5.0,0.3,1.7),(3.3,3.7,0.6,1.4),(1,5.0,0.2,1.8),(0.249,4.2,0.4,1.6),(0.43,3.7,1.0,1.0),(0.42,5.0,1.0,1.0),(0.15,5.0,0.7,1.3),(0.08,3.7,0.5,1.5),(0.1,4.2,1.0,1.0)]
SETP=(3.0,3.7,4.2,5.0)
def table():
    """The table of permitted currents as it is printed in DESIGN.md: (lowest and highest resistance of the row, the four currents)."""
    o=[]
    for l in open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','DESIGN.md')):
        m=re.match(r'\| ([\d.]+) to ([\d.]+) Ω \|((?: [\d.]+ A \|){4})\s*$',l)
        if m: o.append((float(m[1]),float(m[2]),[float(x) for x in re.findall(r'([\d.]+) A',m[3])]))
    assert len(o)>8,'table of DESIGN.md not found'; return o
TABLE=table()
def table_comp():
    """The rows of the same table for burden compensation; None: no current that every unit allows, some of them refuse the setting."""
    o=[(float(a),float(b),[None if x=='per unit' else float(x[:-2]) for x in c]) for a,b,*c in re.findall(r'(?m)^\| ([\d.]+) to ([\d.]+) Ω, compensation on \| (.*?) \| (.*?) \| (.*?) \| (.*?) \|$',open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','DESIGN.md')).read())]
    assert o,'rows with compensation not found in DESIGN.md'; return o
def printed(w,v): return min(i[SETP.index(v)] for a,b,i in (TABLE if w>=0.12 else table_comp()) if a<=w<=b)
def lim(w,v,lo,hi):
    b,_,comp,*_=fw.setting(w,v); m=printed(w,v); return chan(f'tb20_lim_{w}_{v}'.replace('.','p'),f'VCX cx 0 PULSE({lo*m} {hi*m} {T} 1u 1u 499u 1000u)\nBPX out 0 I=V(cx)*0.5*(1+tanh((V(out)-0.2)*30))','0.0145',vset=v,cd=10e-6,esrcode=[0]+[int(k in b) for k in range(1,13)],lock=12,bc=12*comp,sup=halt(3e-3),tmax='2u',save=SV)
RETRY=[('5 V, output shorted, no ESR','r5',5.0),('3.3 V, output shorted, no ESR','r33',3.3)]
def retry(tag,v): return chan('tb20_'+tag,LOAD(0.05),'0.03',vset=v,cd=10e-6,tmax='2u',save=SV)
J=[(src,(t,)+a) for _,t,a in OK]+[(pulse,x[1:]) for x in GOOD+OVER]+[(sw,(x[1],)+x[2]) for x in SW+HOT]+[(bad,(t,v,b,r,False)) for _,t,v,b,r in BAD]+[(bad,(t+'_o',v,b,r,True)) for _,t,v,b,r in BAD[:3]]+[(bad,(t+'_o',v,b,r,True,True)) for _,t,v,b,r in BAD[:3]]+[(retry,x[1:]) for x in RETRY]+[(spike,x) for x in SPIKE]+[(short,x) for x in SHORT_]+[(burst,())]+[(lim,x) for x in LIM]
R=pmap(J,30)
for j,r in zip(J,R):
    if isinstance(r,Exception): print(j[1][0]); raise r
def take(n):
    global R; x,R=R[:n],R[n:]; return x
r_ok,r_good,r_over,r_sw,r_hot,r_bad,r_off,r_rel,r_ret,r_spike,r_short,r_burst,r_lim=(take(n) for n in (len(OK),len(GOOD),len(OVER),len(SW),len(HOT),len(BAD),3,3,len(RETRY),len(SPIKE),len(SHORT_),1,len(LIM)))
d=r_ok[[x[1] for x in OK].index('vbyp')]; w=d['time']>0.02; CAL=avg(d['time'],d['i(vis)'],0.02,0.06)/avg(d['time'],(d['v(ina)']-VOFS)/GAIN/reff(5),0.02,0.06); C.add('Calibration of range 5 at 1 A: correction of the nominal gain',(CAL-1)*100,'%',-6,6)
GUARD=lambda a:fw.Source(a[0],a[1],bypass=len(a)>5 and a[5])
for (l,t,a),d in zip(OK,r_ok):
    g=GUARD(a); q=rows(d); tt,why=fw.decide(g,q,hold=0 if t in('vpulse','vplug','v220') else 60.0,loop=10); C.add(f'Allowed: {l}: switched off by the rules'+(f' ({why} at {tt*1e3:.0f} ms)' if tt else ''),int(tt is not None),'',None,0,'d')
PHASE=np.arange(0,1e-3,5e-5)   # place of the protection tick in the period of the load
def share(v,br,q):
    """The upper bound of rule 12 for the hardest-worked branch, as a share of its rating, mean over the rows."""
    g=fw.Source(v,br,False); m=[g.measure(a,f) for _,a,f,_ in q]; return float(np.mean([max(g.heat(x[0])[0]/fw.PW) for x in m]))
def worst(d,br):
    """Real power of the hardest-worked branch over the last whole periods, as a share of its rating."""
    t=d['time']; b=t[-1]-1e-6; a=b-(1e-2 if t[-1]>0.012 else 1e-3); u=d['v(vs)']-d['v(viso)']; return max(avg(t,u**2,a,b)*RBR[k-1]/(RBR[k-1]+fw.RF)**2/fw.PW[k-1] for k in br)
def true_power(d,br): u=(d['v(vs)']-d['v(viso)']); return max(avg(d['time'],u**2,0.02+5e-6,0.045+5e-6)*RBR[k-1]/(RBR[k-1]+fw.RF)**2/fw.PW[k-1] for k in br)
for (l,t,br,a,w,x),d in zip(GOOD,r_good):
    n=0; lo=9
    for p in PHASE:
        q=rows(d,phase=p); tt,why=fw.decide(fw.Source(5.0,br,False),q,hold=60.0,loop=30); n+=tt is not None; g=fw.Source(5.0,br,False); lo=min(lo,min([g.measure(v,f)[1] for _,v,f,_ in q][8:])/5)
    C.add(f'Allowed pulses: {l}: hardest-worked branch carries {true_power(d,br)*100:.0f} % of its rating; switched off in one minute, at {len(PHASE)} places of the tick',n,'',None,0,'d'); C.add('   highest voltage that the regulated node can have, share of the setpoint, least (the rule acts below 75 %)',lo*100,'%',85,None)
for (l,t,br,a,w,x),d in zip(OVER,r_over):
    z=[fw.decide(fw.Source(5.0,br,False),rows(d,phase=p),hold=60.0,loop=30) for p in PHASE]; P=true_power(d,br); late=max((tt if tt else 1e9)-T+fw.SHIFT for tt,_ in z)
    C.add(f'Overload in pulses: {l}: hardest-worked branch at {P*100:.0f} % of its rating, switched off after at most ("{z[0][1]}")',late,'s',None,2.5); C.add('   its energy until then, watchdog time added on top',P*(late+fw.WDT),'J per W',None,5)
    est=[share(5.0,br,rows(d,phase=p)[10:40]) for p in PHASE]; C.add('   upper bound of the rules against the real power, least',min(est)/P*100,'%',100,None)
for (l,t,x,want),d in zip(SW,r_sw):
    P=worst(d,x[0]); z=[]; est=[]
    for p in np.arange(10)*1e-6:
        q=rows(d,t0=p,phase=2e-3-p+1e-3); est.append(share(x[1],x[0],q)); z.append(fw.decide(fw.Source(x[1],x[0],False),q,hold=20.0,loop=10 if t=='we' else 1))
    C.add(f'Switched load: {l}: hardest-worked branch carries {P*100:.0f} % of its rating; upper bound of the rules against that, least of ten places of CNV',min(est)/P*100,'%',100,None); tt=[a for a,_ in z]; print(f'    switched off after: {[None if a is None else round(float(a-T),2) for a in tt]} {set(b for _,b in z)}, bound {min(est)*100:.0f} to {max(est)*100:.0f} % of the rating')
    if want=='on' or max(est)<=0.95: C.add('   switched off within 20 s, at ten places',sum(a is not None for a in tt),'',None,0,'d')
    elif want=='off' or min(est)>0.97: C.add('   latest time to the control word ("branch power")',max(a if a else 1e9 for a in tt)-T+fw.SHIFT,'s',None,20); C.add('   real energy of the hardest-worked branch until then, watchdog time added on top, above its rating',max(P-1,0)*(max(a if a else 1e9 for a in tt)-T+fw.SHIFT+fw.WDT),'J per W',None,0.6)
def off_after(tt): return (max(tt) if all(x is not None for x in tt) else 1e9)-T+fw.SHIFT
for (l,t,x),d in zip(HOT,r_hot):
    P=worst(d,x[0]); z=[]; est=[]; sp=[]
    for p in np.arange(10)*1e-6:
        q=rows(d,t0=p,phase=3e-3-p); est.append(share(x[1],x[0],q)); z.append(fw.decide(fw.Source(x[1],x[0],False),q,hold=20.0)); y=np.concatenate([f['i'] for _,_,f,_ in q]); sp.append((y.max()-y.min())*1e3)
    print(f'    {l}: readings spread over {min(sp):.0f} to {max(sp):.0f} mA, switched off for {set(b for _,b in z)}')
    C.add(f'Not a permitted load: {l}: hardest-worked branch carries {P*100:.0f} % of its rating; upper bound of the rules against that, least of ten places of CNV',min(est)/P*100,'%',100,None)
    if P>1: C.add('   latest time to the control word, ten places',off_after([a for a,_ in z]),'s',None,2); C.add('   real energy above the rating until then, watchdog time added on top',(P-1)*(off_after([a for a,_ in z])+fw.WDT),'J per W',None,0.6)
for (w,a),d in zip(SPIKE,r_spike):
    br=fw.pick(w,5.0)[0]; g=fw.Source(5.0,br,False); P=worst(d,br); z=[]; est=[]
    for p in np.arange(10)*1e-6: q=rows(d,t0=p,phase=1e-3-p); est.append(share(5.0,br,q)); z.append(fw.decide(fw.Source(5.0,br,False),q,hold=60.0)); fl=sum(int(f['flag'].sum()) for _,_,f,_ in q)
    u=(d['v(vs)']-d['v(viso)'])/g.bank; k=d['time']>1.4e-3; C.add(f'{w:g} ohm of rule 11, 5 V, {a:g} A for 89 ns every microsecond, no event flag (peak in the bank {u[k].max():.1f} A, flags seen: {fl}): hardest-worked branch carries {P*100:.0f} % of its rating; upper bound of the rules against that, least of ten places of CNV',min(est)/P*100,'%',100,None)
    if P>fw.Source.P_SHARE: C.add('   latest time to the control word, ten places',off_after([x for x,_ in z]),'s',None,2); C.add('   real energy above the rating until then, watchdog time added on top',max(P-1,0)*(off_after([x for x,_ in z])+fw.WDT),'J per W',None,0.6)
C.add(f'Switch of 20 mohm at the terminal, closed for 25 to 400 ns, 0.3 to 3 MHz, 0 to 1 uH of lead, five banks, {len(SHORT_)} cases: upper bound of the rules against the real power of a branch, least',min(x[0] for x in r_short),'%',100,None); C.add('   highest voltage over the bank against the one that the rules assume',max(x[3] for x in r_short),'%',None,100)
C.add('   highest current in the bank',max(x[2] for x in r_short),'A',10,None); C.add('   highest current in a case that raises no event flag at all: no peak may be taken for impossible',max((x[2] for x in r_short if x[4]<1),default=0),'A',5,None)
print('    branches, lead (nH), closed (ns), period (ns): bound/real %, real power % of rating, peak A, flag %'); [print(f'    {x[0] if len(x[0])<12 else "all"} {x[1]*1e9:g} {x[2]*1e9:g} {x[3]*1e9:g}: {y[0]:.0f} {y[1]:.0f} {y[2]:.1f} {y[4]:.0f}') for x,y in zip(SHORT_,r_short)]
d=r_burst[0]; P=worst(d,(3,)); q=rows(d,phase=2e-3); g=fw.Source(5.0,(3,),False); z=[fw.decide(fw.Source(5.0,(3,),False),rows(d,phase=2e-3+p),hold=20.0,loop=3) for p in PHASE[::4]]
C.add(f'0.39 ohm branch, 5 V, peaks of 5 A that raise the flag in a part of every millisecond: hardest-worked branch carries {P*100:.0f} % of its rating; upper bound of the rules against the real power',share(5.0,(3,),q)/P*100,'%',100,None)
C.add(f'   latest time to the control word ({z[0][1]})',off_after([a for a,_ in z]),'s',None,2); C.add('   real energy above the rating until then, watchdog time added on top',max(P-1,0)*(off_after([a for a,_ in z])+fw.WDT),'J per W',None,0.6)
for (w,v,lo,hi),d in zip(LIM,r_lim):
    b,_,comp,path_,_=fw.setting(w,v); m=printed(w,v); n=0; ex=[]
    for e in (-1,0,1):
        for p in PHASE[::4]:
            q=[(a,x+e*fw.Source.V_ERR/4,f,c) for a,x,f,c in rows(d,phase=4e-3+p)][-9:]; g=fw.Source(v,b,False,path_); n+=fw.decide(fw.Source(v,b,False,path_),q,hold=150.0,loop=len(q))[0] is not None; h=[g.heat(g.measure(x,f)[0])[0] for _,x,f,_ in q]; ex.append(max((np.mean(h,0)/fw.PW)[g.on])/fw.Source.P_SHARE*100)
    C.add(f'Load at the current printed in DESIGN.md: {w:g} ohm{" with burden compensation" if comp else ""}, {v} V, '+(f'{lo*m:.2f} and {hi*m:.2f} A in turn, 1 kHz' if hi>lo else 'steady')+f', mean {avg(d["time"],d["i(vis)"],4.5e-3,13.5e-3):.3f} A: switched off within 150 s, VMON right, 30 mV low and 30 mV high',n,'',None,0,'d'); C.add('   heat that the rule counts for the hardest-worked branch against what may last, most',max(ex),'%',None,100)
TAIL={}
for (l,t,v,b,r),d,e in zip(BAD[:3],r_off,r_rel):
    for k,x in (('low',d),('released',e)): i=np.abs(x['i(vis)']); tm=x['time']; TAIL[t,k]=(tm[np.where(i>1e-3)[0][-1]]-T-30e-3)*1e6
C.add('Time from the control word to the last milliampere at the output, three shorted branches',max(v for (t,k),v in TAIL.items() if k=='low'),'us',None,200); C.add('   same when a reset releases the control registers',max(v for (t,k),v in TAIL.items() if k=='released'),'us',None,1000)
for (l,t,v,b,r),d in zip(BAD,r_bad):
    q=rows(d); tt,why=fw.decide(fw.Source(v,b,False),q,hold=5.0,loop=10); t0=tt-T+fw.SHIFT if tt else 1e9; late=t0+fw.WDT; dv=max(q[-1][2]['i'].mean()*fw.Source(v,b,False).bank,avg(d['time'],d['v(vs)']-d['v(viso)'],T+0.01,0.03))
    C.add(f'Fault: {l}: reason to switch off "{why}", time to the control word',t0*1e3,'ms',None,1050); C.add('   energy in the hardest-worked branch, watchdog time added on top (a 2512 part stands five times its rating for 1 s)',max((dv**2/RBR[k-1]/fw.PW[k-1])*(late+1e-3) for k in b),'J per W',None,5)
    t2,w2=fw.decide(fw.Source(v,b,False),fw.blind(q),hold=5.0,loop=10); C.add('   the same with no usable current sample',(t2-T)*1e3 if t2 else 1e9,'ms',None,60)
for (l,t,v),d in zip(RETRY,r_ret):
    tt,why=fw.decide(fw.Source(v),rows(d),hold=1.0,loop=10); C.add(f'Fault: {l}: reason "{why}", time to the control word',(tt-T+fw.SHIFT)*1e3 if tt else 1e9,'ms',None,60)
# the user starts again and again after a cut-off: the counters keep the heat of the resistors
q=rows(r_bad[1]); g=fw.Source(5.0,(7,),False); on=0.0; tot=0.0
while tot<1.0:
    for k in range(5000):
        x=q[min(k+4,len(q)-1)]; on+=fw.TICK; tot+=fw.TICK
        if g.tick(*x[1:]): break
    on+=fw.SHIFT; tot+=25e-3; g.cool(25e-3)
C.add('6.2 ohm branch, output shorted, started again 25 ms after every cut-off: energy in the first second',on*(5.0/6.27)**2*6.2/fw.PW[6],'J per W',None,5)
# ---- rule 14: which frames count ----
U=lambda n,x=1.0,r=5,fl=False:(np.full(n,float(x)),np.full(n,r),np.full(n,fl,bool)); B=[[int(c) for c in f'{k:04b}'[::-1]] for k in range(16)]; leg={'1111':1,'1110':2,'1100':3,'1000':4,'0000':5}
C.add('The 16 patterns of the range bits: decoded wrongly',sum(int(fw.decode([b])[0])!=leg.get(f'{k:04b}',0) for k,b in enumerate(B)),'',None,0,'d')
x,r,fl=U(200); bad_=[int(fw.validity(*U(201,1.0,int(fw.decode([[1,0,1,1]])[0]))).sum()),int(fw.validity(x,np.tile([4,5],100),fl).sum()),int(fw.validity(*U(201,0.0)).sum()),int(fw.validity(*U(201,4.096)).sum())]
C.add('Frames accepted from a stream with an impossible pattern, with a range change in every frame, at the lower and at the upper end of the converter',sum(bad_),'',None,0,'d'); C.add('   from a good stream of 200 frames',int(fw.validity(x,r,fl).sum()),'',200,200,'d')
f1=fl.copy(); f1[100]=True; r1=r.copy(); r1[150:]=4; C.add('   one flagged frame and one range change in it: frames left out (7 and 2)',200-int(fw.validity(x,r1,f1).sum()),'',9,9,'d')
def row(n=100,i=0.05,r=None,x=1.0,flag=None):
    """Frames of one millisecond with the common mask of rule 14."""
    r=np.full(n,5) if r is None else np.asarray(r); x=np.full(n,float(x)) if np.isscalar(x) else x; fl=np.zeros(n,bool) if flag is None else np.asarray(flag,bool); return dict(i=np.full(n,float(i)),r=r,x=x,flag=fl,ok=fw.validity(x,r,fl))
def lasts(f,br=(11,),v=0.75,k=200):
    """Milliseconds until the guard stops, k: it does not."""
    g=fw.Source(5.0,br,False); n=0
    while n<k and not g.tick(v,f): n+=1
    return n+1 if n<k else k
def usable(m,n=100): return row(n,r=np.r_[np.full(m+1 if m<n else m,5),np.full(max(n-m-1,0),4)])   # m good frames, the rest in another range: the frame at the border does not count
C.add('Usable frames of range 5 in the two test rows (50 and 49, written together)',sum(int((f['ok']&(f['r']==5)).sum())*k for f,k in ((usable(50),100),(usable(49),1))),'',5049,5049,'d')
C.add('50 of 100 frames of each millisecond usable: time until "no measurement" (200: never)',lasts(usable(50)),'ms',200,None,'d'); C.add('   49 of 100',lasts(usable(49)),'ms',50,50,'d')
def blinded(k):
    g=fw.Source(5.0,(11,),False); [g.tick(0.75,usable(49)) for _ in range(k)]; g.tick(0.75,row()); return int(g.why is not None)
C.add('   49 milliseconds like that and then a good one: stopped',blinded(49),'',None,0,'d'); C.add('   50 milliseconds',blinded(50),'',1,None,'d')
C.add('All tags of range 1 and the event flag up in every frame: time until "no measurement"',lasts(row(r=np.full(100,1),flag=np.ones(100,bool))),'ms',50,50,'d'); C.add('   tags changing in every frame',lasts(row(r=np.tile([4,5],50))),'ms',50,50,'d'); C.add('   only 90 frames, 45 of them of range 5',lasts(row(90,r=np.tile([4,5],45))),'ms',50,50,'d'); C.add('   only 49 frames, all good',lasts(row(49)),'ms',50,50,'d'); C.add('   an event in every tenth frame',lasts(row(flag=np.arange(100)%10==0)),'ms',50,50,'d')
rg=np.random.default_rng(5); n=20037; x=rg.choice([1.0,2.0,0.0,4.096],n,p=[.48,.48,.02,.02]); r=np.repeat(rg.choice([5,5,5,4,0],n),rg.integers(1,30,n))[:n]; fl=rg.random(n)<0.02; m=fw.Mask(); o=[]; a=0
while a<n: k=int(rg.integers(1,160)); o.append(m.push(x[a:a+k],r[a:a+k],fl[a:a+k])); a+=k
C.add('The mask worked out in pieces of 1 to 160 frames against the mask of the whole stream (20037 frames): differences',int((np.concatenate(o)!=fw.validity(x,r,fl)[:-1]).sum()),'',None,0,'d')
def border(k):
    """An event in the last or the first frame of a millisecond: frames of its neighbour that do not count."""
    m=fw.Mask(); f=np.zeros(300,bool); f[k]=True; z=np.concatenate([m.push(np.full(100,1.0),np.full(100,5),f[j:j+100]) for j in (0,100,200)]); return [int((~z[j:j+100]).sum()) for j in (0,100)]
C.add('Event in the last frame of a millisecond: frames of the next one that do not count',border(99)[1],'',5,5,'d'); C.add('   event in the first frame: frames of the one before',border(100)[0],'',1,1,'d')
g1,g2=fw.Source(5.0,(7,),False),fw.Source(5.0,(7,),False)
for k in range(400): g1.tick(0.7,row(i=0.35)); g2.tick(0.7,row(i=0.35 if k%2 else 0.0))
C.add('Heat of a branch does not depend on the current readings: difference of the energy with right and with wrong readings',abs(g1.e[6]-g2.e[6]),'J',None,1e-9)
g=fw.Source(5.0,(3,),False); y=[g.heat(g.measure(1.1,f)[0])[0][2] for f in (row(),row(flag=np.ones(100,bool)))]; C.add('Heat of a branch does not depend on the event flag either: difference',abs(y[1]-y[0]),'W',None,1e-9)
# ---- the table of DESIGN.md: load currents that rule 12 permits for ever. A little below it nothing may happen, a little above it the rule has to act
def holds(on,v,i,err,t=150.0,path=fw.RPATH,strict=True,g=None):
    """Every reading steady. True: no counter of the rules grows, so the load may stay for ever. strict: a counter that still grows after t seconds counts as switched off."""
    g=fw.Source(v,tuple(np.where(on)[0]+1),False,path,g); vt=v-i*(1.01*g.bank+g.path)-err; m=(vt,vt+g.drop,True); z=None
    for _ in range(int(t/fw.TICK)):
        if g.count(m): return False
        y=(tuple(g.e),g.eb,g.low,g.zero)
        if y==z: return True
        z=y
    return not strict
E_=fw.Source.V_ERR; ONS=lambda b:np.array([k+1 in b for k in range(12)])
def scan(x):
    """One setpoint, every resistance that is a whole number of milliohms, picked by five units with their own path: the most that a branch set may carry, and what the printed table says for it."""
    v,lo,hi=x; o={}
    for z in fw.UNITS:
        for m in range(lo,hi):
            b,_,comp,_,p=fw.setting(m/1000,v,z); assert not comp; i=printed(m/1000,v); q=o.get((b,z),(0,0,p)); o[b,z]=max(q[:2],(i,m))+(p,)
    bad=[(m,i,q,z) for (b,z),(i,m,p) in o.items() for q in (-E_,0,E_) if not holds(ONS(b),v,i,q,path=z)]+[(m,i,'above permitted()',z) for (b,z),(i,m,p) in o.items() if i>p+1e-9]
    return bad,min(p-i for i,m,p in o.values()),len(o)
JS=[(v,a,200 if a==120 else min(a+(100 if a<1000 else 900),10001)) for v in SETP for a in [120]+list(range(200,1000,100))+list(range(1000,10001,900))]; r_t=pmap([(scan,(x,)) for x in JS],24)
for x,r in zip(JS,r_t):
    if isinstance(r,Exception): print(x); raise r
print('    distinct pairs of branch set and unit per setpoint:',[sum(r[2] for x,r in zip(JS,r_t) if x[0]==v) for v in SETP]); w_=[(x[0],)+y for x,r in zip(JS,r_t) for y in r[0]]; print('    ',w_[:20])
C.add('Permitted load currents as printed in DESIGN.md, for every resistance from 0.12 to 10 ohm in steps of 1 mohm and four setpoints, on units of 50, 53.5, 56.5, 61 and 65 mohm that pick with their own path, VMON right, 30 mV low and 30 mV high, branches 1 % above their value: cases where a counter of rule 12 grows',len(w_),'',None,0,'d')
bad_=[]; n=ref=0; row_=table_comp()
for m in range(75,120):
    c=next(c for a,b_,c in row_ if m<b_*1000-1e-6)
    for v,i in zip(SETP,c):
        for z in fw.UNITS:
            for e in (-1e-3,0,1e-3):
                q=fw.setting(m/1000,v,z,z-fw.COMP+e); n+=1
                if q is None: ref+=1; bad_+=[(m,v,z,'refused, but in the table')]*(i is not None); continue
                if i is not None and i>q[4]+1e-9: bad_.append((m,v,z,i,'above permitted()'))
                bad_+=[(m,v,z,e,x,y) for y in (-E_,0,E_) for x in (0,q[4]) if not holds(ONS(q[0]),v,x,y,path=q[3])]
print('     with compensation, wrong:',bad_[:10],f'refused {ref} of {n}, all at',{v for v in SETP for m in range(75,120) for z in fw.UNITS if fw.setting(m/1000,v,z,z-fw.COMP-1e-3) is None},'V'); C.add(f'   the same for the rows with burden compensation, {n} settings of 15 units (3.5 to 18.5 mohm left of the path and 1 mohm of divider tolerance), also with no load at all: cases where a counter grows or the table says something else',len(bad_),'',None,0,'d')
# real units with their own measured branches: the current that the instrument shows for the setting in use (setting()) has to hold, whatever the printed table says. The resistors are within their tolerance, the calibration is up to 1 % wrong
def real(k):
    rng=np.random.default_rng(k); tl=np.full(12,0.01); tl[9]=0.05; s=1 if k&1 else -1; g=1/(fw.RBR*(1+(s*tl if k<2 else rng.uniform(-1,1,12)*tl))+fw.RF*(1.0 if k<2 else rng.uniform(0.7,1.5,12))); z=0.065 if k<2 else rng.uniform(0.05,0.065); bad=[]; n=0; less=0
    for w in np.r_[0.832,0.121,np.geomspace(0.08,10,40)]:
        for v in SETP:
            q=fw.setting(w,v,z,z-fw.COMP,g)
            if q is None: continue
            n+=1; less+=q[4]<(printed(w,v) or 0)-1e-9; bad+=[(k,w,v,e) for e in (-E_,0,E_) if not holds(ONS(q[0]),v,q[4],e,path=q[3],g=g)]
    return bad,n,less
r_=pmap([(real,(k,)) for k in range(24)],24)
for r in r_:
    if isinstance(r,Exception): raise r
print('     real units, wrong:',[x for r in r_ for x in r[0]][:10]); C.add(f'Current that the instrument shows for its own branches, 24 real units with a calibration of their own, 0.08 to 10 ohm, {sum(r[1] for r in r_)} settings: cases where a counter grows',sum(len(r[0]) for r in r_),'',None,0,'d'); C.add('   settings where a real unit allows less than the table for nominal branches: the shown current counts',sum(r[2] for r in r_)/sum(r[1] for r in r_)*100,'%',None,25)
# setpoint and monitor with errors of their own (rule 16): the sum decides whether a printed current holds, and the error of the setpoint whether the bound still covers the real heat
def two(es,em,w=0.075,v=4.2,left=0.0100):
    q=fw.setting(w,v,fw.RPATH,left); on=ONS(q[0]); i=printed(w,v); r=fw.bank(on)[0]; g=fw.Source(v,q[0],False,q[3]); vt=v+es-i*(r+q[3]); P,PB=g.heat(vt+em)
    d=v+es-vt; top=(v+es)*r/(r+q[3]); m=d*r/(r+q[3]); return holds(on,v,i,-(es+em),path=q[3]),float(PB/(m*top/r))
ER=[(a/1e3,b/1e3) for a in range(-60,61,5) for b in range(-60,61,5)]; o_={x:two(*x) for x in ER}; in_=[x for x in ER if abs(x[0])<=0.0301 and abs(sum(x))<=0.0301]
C.add(f'Setpoint and monitor each with an error of its own, 0.075 ohm with compensation, 4.2 V, printed current, {len(in_)} pairs with the setpoint within 30 mV and the sum within 30 mV: cases where a counter grows',sum(not o_[x][0] for x in in_),'',None,0,'d'); C.add('   the bound of the heat over what any load can make of it with these voltages, least',round(min(o_[x][1] for x in in_)*100,6),'%',100,None)   # exactly 100 % at the edge: setpoint 30 mV high, monitor right
C.add('   both 28 mV low, which a check of the monitor alone would pass: the rule switches a permitted load off (1: yes)',int(not two(-0.028,-0.028)[0]),'',1,None,'d')
loose=[]; n=0; S_=fw.Source
for w in (0.2,0.249,0.3,0.42,0.5,0.75,1,1.5,2,3,3.3,5,6.8,10):
    for v in SETP:
        b,rt=fw.pick(w,v); on=np.array([k+1 in b for k in range(12)]); r_,k_=fw.bank(on); f_=r_/(r_+fw.RPATH); top=(v+S_.V_ERR)*f_; m_=min(S_.P_SHARE*(fw.PW[on]/k_[on]).min()/top,S_.P_BANK*r_/top); x=(m_/f_-S_.V_ERR)/(1.01*r_+fw.RPATH)   # where rule 12 has to begin to count when every reading is right
        if m_<top and 1.03*x<min(1.24,0.93*v/rt):
            n+=1
            if holds(on,v,1.03*x,0,400,strict=False): loose.append((w,v,x))   # 400 s: where the whole bank sets the limit, 3 % more is only 0.12 W, and the 30 J take 254 to 260 s
print('     too loose:',loose); C.add(f'   3 % above the current at which the rule has to act with exact readings, {n} cases where heat decides: not switched off within 400 s',len(loose),'',None,0,'d')
f,ax=fig(1,h=2.6); d=r_bad[1]; q=rows(d); g=fw.Source(5.0,(7,),False); e=[]; k=0
for k in range(400):
    x=q[min(k,len(q)-1)]; why=g.tick(*x[1:]); e.append(g.e[6]/(0.4*fw.PW[6])*100)
    if why: break
ax[0].plot(np.arange(len(e)),e,color=S[0],label='6.2 ohm branch, 5 V, output shorted'); d=r_ok[2]; q=rows(d); g=fw.Source(5.0,(8,),False); e=[]
for k in range(400): x=q[min(k,len(q)-1)]; g.tick(*x[1:]); e.append(g.e[7]/(0.4*fw.PW[7])*100)
ax[0].plot(np.arange(len(e)),e,color=S[1],label='12 ohm branch, 5 V into 12 ohm'); ax[0].axhline(100,color=S[3],lw=1); ax[0].legend(); ax[0].set_ylabel('Energy counter (% of limit)'); ax[0].set_xlabel('Time (ms)')
save(f,'tb20_rules','Heat rule of the firmware: what it counts and when it acts')
sys.exit(0 if C.save() else 1)
