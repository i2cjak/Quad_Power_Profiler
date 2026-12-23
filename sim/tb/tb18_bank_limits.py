"""ESR bank in continuous use and in faults: power in every branch resistor. Shorts behind the 3.3 and 6.2 ohm branches stay below the current limit; the energy counter of the firmware ends them (rule 12, tested in tb20 with the measured signals).
Here they last 0.5 s. Loads that must stay on for as long as the user wants keep every branch below 95 % of its rated power."""
import sys,os; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
from bench import *; from style import *
C=Checks('tb18_bank_limits'); T=2e-3
PW=[3,2,2,2,2,2,2,2,2,1,2,0.25]                       # rated power of each branch part (W); the 1.5 ohm branch is two 0.75 ohm parts of 2 W in series
HALT=lambda b: re.sub(r'(?m)^(VCK rclk|VDS dstb) 0 pulse\((.*) ([\d.]+)u\)$',lambda m:f'{m[1]} 0 pulse({m[2]} {m[3]}u {int(8e-3/float(m[3])*1e6)})',b)   # saves time: the clocks stop at 8 ms, the range is locked
FW=0.5; SHARE=0.95                                     # longer than firmware ever needs, and the share of the rated power that it allows for ever
def bank(codes,v,rl,t):
    """Source at v through the branches in codes (1..12), a load of rl ohm comes on at T; for t above 0.5 s the output is switched off 0.5 s later."""
    d=chan(f'tb18_{"_".join(map(str,codes))}_{v}_{rl}'.replace('.','p'),f'BLD out 0 I=V(out)/{rl}*min(max((time-{T})/200u,0),1)\nRLK out 0 1meg',f'{t}',vset=v,cd=10e-6,esrcode=[int(k in codes) for k in range(13)],lock=12,sup=HALT,outen=f'pwl(0 12 {T+FW} 12 {T+FW+1e-6} 0)' if t>FW else None,tmax='50u')
    x=d['time']; off=np.where((x>T)&(d['v(trip)']>6))[0]; e=x[off[0]] if len(off) else min(x[-1],T+FW); dv=d['v(vs)']-d['v(viso)']; w=(x>T+4e-3)&(x<e-1e-3) if e>T+8e-3 else (x>T)&(x<e); g=np.gradient(x)
    return dict(cut=(e-T)*1e3 if len(off) else None,i=np.average(d['i(vis)'][w],weights=g[w]),dv=np.average(dv[w],weights=g[w]),q=lambda k:(dv**2*g)[(x>T)&(x<e+5e-3)].sum()/RBR[k-1],out=np.interp(e-1e-4,x,d['v(out)']),d=d)
R_=lambda k: RBR[k-1]
SHORT=[(6,4.3),(7,5.0),(8,5.0)]                       # branch alone, output shorted by 50 mohm, highest voltage that stays below the current limit
CONT=[(4,1.1,0.05),(5,2.02,0.05),(9,5.0,0.05),(10,5.0,0.05),(11,5.0,0.05),(12,5.0,0.05)]   # these may stay for ever, a shorted output included
VALID=[(9,5.0,24),(11,5.0,100),(8,5.0,30),(6,5.0,10.0)]                # ordinary loads close to these limits
MIX=[((1,2,3,4,5,6,7,8),1.0,0.05),((5,6,7,8,9,10,11,12),2.0,0.05)]    # many branches in parallel into a short: the current limit has to end it
J=[(bank,((k,),v,0.05,0.52)) for k,v in SHORT]+[(bank,((k,),v,r,0.12)) for k,v,r in CONT]+[(bank,((k,),v,r,0.12)) for k,v,r in VALID]+[(bank,(c,v,r,0.1)) for c,v,r in MIX]
R=pmap(J,16)
for j,r in zip(J,R):
    if isinstance(r,Exception): print(j[1]); raise r
S_,K_,V_,M_=R[:3],R[3:9],R[9:13],R[13:]
for (k,v),r in zip(SHORT,S_):
    C.add(f'{R_(k):g} ohm branch alone, {v} V, output shorted: power in the resistor, over what firmware allows for ever',r['dv']**2/R_(k),'W',SHARE*PW[k-1],6); C.add('   energy in the resistor in 0.5 s (five times its rating for 1 s: '+f'{5*PW[k-1]:g} J)',r['q'](k),'J',None,5*PW[k-1])
for (k,v,x),r in zip(CONT,K_):
    p=r['dv']**2/R_(k); C.add(f'{R_(k):g} ohm branch alone, {v} V, output shorted: may last, power in the branch ({"two parts of 2 W" if k==5 else f"{PW[k-1]:g} W part"})',p,'W',None,0.7*PW[k-1]*(2 if k==5 else 1)); C.add('   trip line',r['d']['v(trip)'].max(),'V',None,1)
for (k,v,x),r in zip(VALID,V_):
    C.add(f'{R_(k):g} ohm branch, {v} V into {x:g} ohm: trip line stays low',r['d']['v(trip)'].max(),'V',None,1); C.add('   output voltage over the divider value',r['out']/(v*x/(x+R_(k)+0.09))*100,'%',98,101.5); C.add('   power in the branch',r['dv']**2/R_(k),'W',None,0.8*PW[k-1])
for (c,v,x),r in zip(MIX,M_):
    C.add(f'{len(c)} branches in parallel ({R_(c[0]):g} to {R_(c[-1]):g} ohm), {v} V, output shorted: latched off after',r['cut'] or 1e9,'ms',0.5,60); C.add('   highest energy in one resistor',max(r['q'](k)/PW[k-1] for k in c),'J per W',None,2)
# highest continuous power, whatever the load: up to 1.5 ohm the current limit sets it, 3.3 to 12 ohm the energy counter of the firmware, from 24 ohm the 5 V of the source. Fast pulses: tb20
IL=1.35   # highest continuous current of the limiter (tb07)
for k in range(1,13):
    v=min(IL*R_(k),5.0); p=v*v/R_(k); p=min(p,SHARE*PW[k-1]) if k in (6,7,8) else p; C.add(f'{R_(k):g} ohm branch: highest power that can last',p/(2 if k==5 else 1),'W',None,PW[k-1])
f,ax=fig(2,h=2.1,sharex=False); d=S_[1]['d']; t=(d['time']-T)*1e3; ax[0].plot(t,d['i(vis)'],color=S[0]); ax[0].set_ylabel('A'); ax[0].set_title('6.2 ohm branch, 5 V, output shorted: output current until firmware ends it')
d=V_[1]['d']; t=(d['time']-T)*1e3; ax[1].plot(t,d['v(out)'],color=S[0],label='VOUT (V)'); ax[1].plot(t,d['v(trip)'],color=S[3],label='TRIP (V)'); ax[1].legend(ncol=2); ax[1].set_title('100 ohm branch, 5 V into 100 ohm: stays on'); ax[1].set_xlabel('Time after the load comes on (ms)'); save(f,'tb18_bank','ESR bank: faults end, ordinary loads stay')
sys.exit(0 if C.save() else 1)
