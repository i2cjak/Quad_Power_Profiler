"""What the output, the logic pins and the samples see when a channel is switched: restart at a lower voltage with a charged regulator capacitor, change from source to ammeter,
+5VA falling before +12VA, and short reverse-current or panic events between two samples, which the event flag of the channel must report."""
import sys,os; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
from bench import *; from style import *
C=Checks('tb17_restart'); SV='v(sp) v(hold) v(run) v(bleed)'
# 1. Source at 5 V, off, on again at 0.8 V after a pause. The load capacitor is discharged by the test in the pause, so a new load is connected; the charge left inside is the danger.
# An offset of 3 mV in the error amplifier in the direction that keeps the interlock closed longest is included.
LD='RL out 0 3.3k\nVSW swc 0 pwl(0 0 12.21m 0 12.22m 5 {b}m 5 {b1}m 0)\nBSH out 0 I=V(out)*(V(swc)*{g}+1e-9)\n'   # the switch empties the old load within 0.1 ms
def vos(n): return re.sub(r'(?m)^(XU\d10 \S+ \S+ )sp( .*)$',r'\1spo\2'+'\nVOSX spo sp 3m',n)
def restart(cd,off,v0=5.0,v1=0.8):
    t1=12+off; e=f'pwl(0 12 12m 12 12.0001m 0 {t1}m 0 {t1+.0001}m 12)'; a,b=vdac(v0),vdac(v1)
    return chan(f'tb17_re_{cd:g}_{off}'.replace('-','m').replace('.','p'),LD.format(b=12.94,b1=12.95,g=max(0.02,cd/500e-6)),(t1+14)*1e-3,vset=v0,cd=cd,srcen=e,bucken=e,outen=e,vd=f'pwl(0 {a} 12m {a} 12.001m {b})',ic=False,tmax='1u',save=SV,net=vos(CHNET))
# 2. Source at 5 V, off, then the ammeter sequence of the firmware: DAC 0, SRC_EN alone during the last 1 ms of the pause (BUCK_EN and OUT_EN off: the hold empties the loop), AMM_EN and OUT_EN in one word, DAC ramp
def swap(wait,vin):
    t1=8+wait; b='pwl(0 12 8m 12 8.0001m 0)'; s=b if wait<2 else f'pwl(0 12 8m 12 8.0001m 0 {t1-1}m 0 {t1-1+.0001}m 12 {t1}m 12 {t1+.0001}m 0)'; a=f'pwl(0 0 {t1}m 0 {t1+.0001}m 12)'; oe=f'pwl(0 12 8m 12 8.0001m 0 {t1}m 0 {t1+.0001}m 12)'; d=vdac(5.0)
    return chan(f'tb17_swap_{wait}_{vin}'.replace('.','p'),f'RL out 0 3.3k\nVSW swc 0 pwl(0 0 8.02m 0 8.03m 5 {t1-.05}m 5 {t1-.04}m 0)\nBSH out 0 I=V(out)*(V(swc)*0.02+1e-9)',(t1+16)*1e-3,vset=5.0,vin=vin,srcen=s,ammen=a,outen=oe,bucken=b,
        vd=f'pwl(0 {d} 8m {d} 8.001m 0.0005 {t1+1}m 0.0005 {t1+11}m {amm_dac(vin)})',cd=1e-6,ic=False,tmax='1u',save=SV)
# 3. +5VA falls within 3 ms while +12VA stays (harder than the real order, tb12), channel at 5 V and 1 A, with the enables on and with them going off at the same moment. Also when RUN alone falls at +5VA = 4.9 V
def down(tag,v5,temp,en):
    def sup(b):
        b=re.sub(r'(?m)^V5 v5 0 5$',f'V5 v5 0 pwl({v5})',b); assert f'pwl({v5})' in b
        return b.replace('.tran',f'.temp {temp}\n.tran',1)
    e='pwl(0 12 2m 12 2.0001m 0)' if en else 12
    return chan('tb17_down_'+tag,cc('0 1.0'),4.6e-3,vset=5.0,cd=10e-6,srcen=e,bucken=e,outen=e,sup=sup,save=SV+' v(panic_ref) v(a1o_lim)')
FALL='0 5 2m 5 2.3m 3.7 2.9m 1.9 3.8m 0.7 5m 0.18 8m 0.01'
# 4. Events: the channel at 1 A, an external source pushes current back for a short time, or the load steps, at different places in the sample period. The stretcher and Schmitt gate of the channel sheet are in the circuit
ACQ=schematic.sheet_netlist(8,'/Acquisition/'); ADC='\n'.join(l for l in ACQ.splitlines() if l.split()[0] in ('R801','C802','XU803')).replace('ina1','ina').replace('vref_adc','vref').replace('adc_sck','0')   # converter 1 with its sampling switch and input filter
T=3.0e-3; NP=8
def event(kind,mode,w,ph,corner=False):
    """w: length of the disturbance (s), ph: its start after a CNV edge (s). Sample period 10 us, CNV high for 9.2 us: 1 us of conversion wait and 104 clocks. corner: the parts of the stretcher at the limits that make its flag short."""
    ed=(lambda b: re.sub(r'(?m)^(C\d40 .*) 220p$',r'\1 209p\nBLK 0 evtn I = 3.5u*min(1,max(0,(V(v3)-V(evtn))*5))',re.sub(r'(?m)^(R\d90 .*) 330000$',r'\1 326700',re.sub(r'(?m)^V3 v3 0 3.3$','V3 v3 0 3.33',b)))) if corner else None
    t0=T+ph
    ld=dict(rev=f'VX x0 0 5\nVXC xc 0 pwl(0 0 {t0} 0 {t0+1e-6} 1 {t0+1e-6+w} 1 {t0+1.1e-6+w} 0)\nBX x0 out I=V(x0,out)*(1e-12+10*V(xc))\n'+cc(f'0 1.0 {t0} 1.0 {t0+1e-6} 0 {t0+1e-6+w} 0 {t0+1.1e-6+w} 1.0'),
            step=cc(f'0 1m {t0} 1m {t0+1e-7} 1.0 {t0+w} 1.0 {t0+w+1e-7} 1m'))[kind]
    n=f'tb17_ev_{kind}_{mode}_{w*1e6:g}_{ph*1e6:g}{"_c" if corner else ""}'.replace('.','p')
    v=0.8 if mode=='amm' else 3.3; return chan(n,ld+f'VCNV cnv 0 pulse(0 3.3 0 5n 5n 9.2u 10u)\n{ADC}\n',T+1.6e-4,vset=v,mode=mode,vin=0.85 if mode=='amm' else 0,cd=1e-9,tmax='50n',save='v(cnv) v(rev) v(net__u803_in)',edit=ed)
CDS=(1e-11,1e-9,1e-7,1e-6,10e-6,470e-6); PH=[k*10e-6/NP for k in range(NP)]
JR=[(restart,(cd,o)) for cd in CDS for o in (1,10)]; JS=[(swap,x) for x in ((1,0.8),(10,0.8),(25,0.8),(10,3.3),(10,5.0))]
JD=[(down,('cold',FALL,0,0)),(down,('cold_off',FALL,0,1)),(down,('run',"0 4.9",0,1)),(down,('warm',FALL,27,0))]
JE=[(event,(k,m,w,p)) for k,m,w in (('rev','src',0.5e-6),('rev','src',3e-6),('rev','amm',0.5e-6),('rev','amm',2e-6),('step','src',5e-6)) for p in PH]+[(event,(k,m,w,p,True)) for k,m,w in (('rev','src',3e-6),('rev','amm',2e-6)) for p in PH]
part=os.environ.get('QPP_PART'); J=[j for g,x in zip('rsde',(JR,JS,JD,JE)) if not part or g in part for j in x]
R=pmap(J,16)
for j,r in zip(J,R):
    if isinstance(r,Exception): print(j); raise r
got=lambda f:[(a,r) for (g,a),r in zip(J,R) if g is f]
for (cd,off),d in got(restart):
    t=d['time']*1e3; o=d['v(out)']; w=t>12+off; k=np.argmax(np.where(w,o,0)); x=np.gradient(t)[w&(o>1.0)].sum()*1e3
    l=f'Restart at 0.8 V {off} ms after 5 V, new load with '+(f'{cd*1e6:g} uF' if cd>=1e-7 else f'{cd*1e12:g} pF'); v=np.interp(12+off,t,d['v(vreg)'])
    C.add(l+': highest output voltage',o[k],'V',None,1.15 if off==1 and cd<1e-7 else 0.88)   # 1 ms is less than the 10 ms firmware has to wait: only the interlock works then
    C.add('   output at the end, less the drop of 0.24 mA in range 2',o[-1],'V',0.775,0.81); print(f'      regulator capacitor at the enable: {v:.3f} V, peak {t[k]-12-off:.3f} ms later')
for (wait,vin),d in got(swap):
    t=d['time']*1e3; t1=8+wait; w=t>t1; o=d['v(out)']; l=f'Source at 5 V, {wait} ms off, then ammeter from {vin} V'
    if wait<10: print(f'    {l}: highest output {o[w].max():.2f} V, VIN pushed to {d["v(vin)"][w].max():.3f} V (below the 10 ms the firmware has to wait)'); continue
    C.add(l+': highest output voltage',o[w].max(),'V',None,vin*1.02+0.03); C.add('   VIN terminal rises to',d['v(vin)'][w].max(),'V',None,vin+0.03); C.add('   peak current from the external supply',(-d['i(vin0)'])[w].max(),'A',None,1.5); C.add('   output at the end',o[-1],'V',vin*0.97,vin*1.01)
for (tag,v5,temp,en),d in got(down):
    w=d['time']>1.9e-3; l=f'{dict(cold="+5VA falls, +12VA stays",cold_off="+5VA falls as the channel is switched off",run="Channel switched off at +5VA = 4.9 V",warm="+5VA falls, +12VA stays")[tag]}, {temp} C'
    for n,m in (('panic_ref','PANIC reference pin of U208'),('a1o_lim','PANIC input pin of U208')): C.add(l+f': {m} above +5VA' if n=='panic_ref' else f'   {m} above +5VA',(d[f'v({n})']-d['v(v5)'])[w].max()*1e3,'mV',None,500)
E_=got(event); A_=[]; B_=[]; F_=[]; miss=nev=rej=0
for (kind,mode,w,ph,*cor),d in E_:
    t=d['time']; g=np.arange(T-7e-5,t[-1]-2e-6,1e-5); hold=g-5e-9; at=lambda k:np.interp(hold,t,d[k])   # the state just before each CNV edge: what the converter keeps and the registers have loaded
    r=1+sum((at(f'v(q{k})')<1.65).astype(int) for k in (2,3,4,5)); x=at('v(net__u803_in)'); m=(np.clip(x,0,4.096)-VOFS)/GAIN/reff(r); fl=at('v(evt)')>2.31
    tag=np.r_[False,(r[1:-1]==r[:-2])&(r[1:-1]==r[2:]),False]&(x<4.09)&(x>0.03); bad=fl.copy(); bad[:-1]|=fl[1:]; [bad.__setitem__(slice(h,None),bad[h:]|fl[:-h]) for h in range(1,6)]; clean=~bad;   # the host does not use the sample before a flag and the five after the last one
    i=d['i(vis)']; ref=m[1]/np.interp(g[1],t,i)   # gain of this unit from a sample before the event
    for k in np.where(tag)[0]:
        z=(t>g[k]-3e-6)&(t<=g[k]); lo,hi=i[z].min(),i[z].max(); steady=hi-lo<0.02*max(abs(hi),1e-6); y=m[k]/ref
        e=abs(y/i[z].mean()-1) if steady else max(y-hi*1.02,lo*0.98-y,0)/max(abs(hi),1e-6); F_.append(e); A_.append(e) if clean[k] else 0
    rej=max(rej,int((~(tag&clean))[1:-1].sum())); ev=(d['v(panicn)']<1)|(d['v(revn)']<1)   # every low pulse of PANIC_N or REV_N must be in the flag of one of the next two samples
    for q in np.where(np.diff(ev.astype(int))==1)[0]:
        if t[q]<T-5e-6 or t[q]>g[-2]: continue
        nev+=1; k=np.searchsorted(g,t[q]); miss+=not fl[k:k+2].any(); B_.append((np.where(~ev[q+2:])[0][0:1].sum() and t[q+2+np.where(~ev[q+2:])[0][0]]-t[q]))
if E_:
    C.add(f'Reverse pulses of 0.5 to 3 us and load steps of 5 us at 1 A, {len(E_)} cases over the sample period: pulses on PANIC_N or REV_N',nev,'',1,None,'d'); C.add('   shortest pulse (tb19 tests the stretcher with 75 ns)',min(B_)*1e9,'ns',75,None); C.add('   events that no sample reports',miss,'',None,0,'d')
    C.add('   accepted readings (flag and range tags) against the current in the last 3 us before their CNV edge: largest error',max(A_)*100,'%',None,2); print(f'    with the range tags alone: {max(F_)*100:.0f} %'); C.add('   samples rejected per event, at most',rej,'',None,18,'d')
if part: sys.exit(0 if all(r[-1]=='PASS' for r in C.rows) else 1)
f,ax=fig(3,h=2.0,sharex=False)
for (cd,off),d in got(restart):
    if off==10 and cd not in (1e-9,1e-7): ax[0].plot(d['time']*1e3-22,d['v(out)'],color=S[(1e-11,1e-6,10e-6,470e-6).index(cd)],label='10 pF' if cd<1e-7 else f'{cd*1e6:g} uF')
ax[0].set_xlim(-0.5,4); ax[0].set_ylim(-0.1,1.4); ax[0].legend(ncol=3); ax[0].set_title('Output after a restart at 0.8 V, 10 ms after 5 V'); ax[0].set_ylabel('V')
d=[r for a,r in got(restart) if a==(1e-6,10)][0]; t=d['time']*1e3-12; ax[1].plot(t,d['v(vreg)'],color=S[0],label='Regulator capacitor'); ax[1].plot(t,d['v(out)'],color=S[1],label='Output'); ax[1].plot(t,d['v(outg)']/2,color=S[3],label='Output switch gate / 2'); ax[1].set_xlim(-1,14); ax[1].legend(ncol=3); ax[1].set_title('Discharge and interlock, 5 V to 0.8 V, 1 uF'); ax[1].set_ylabel('V')
a,d=[x for x in E_ if x[0][0]=='rev' and x[0][1]=='amm' and x[0][2]>1e-6][2]; t=(d['time']-T)*1e6; w=(t>-15)&(t<60); ax[2].plot(t[w],d['i(vis)'][w],color=S[0],label='Output current (A)'); ax[2].plot(t[w],d['v(evtn)'][w],color=S[1],label='EVT_RC (V)'); ax[2].plot(t[w],d['v(evt)'][w],color=S[3],label='EVT (V)'); ax[2].plot(t[w],d['v(cnv)'][w]*0.3-2,color=S[2],lw=1,label='CNV'); ax[2].legend(ncol=4); ax[2].set_xlabel('Time (us)'); ax[2].set_title('Reverse pulse of 4 us at 1 A: the flag stays high over the next CNV edges'); save(f,'tb17_restart','Restart, interlock and event flags')
sys.exit(0 if C.save() else 1)
