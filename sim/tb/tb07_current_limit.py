"""Current limit and short circuits in both modes."""
import sys,os; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),".."))
from bench import *; from style import *
C=Checks('tb07_current_limit'); T=2e-3
def ov(n,r,mode,v): return chan(n,f'BSH out o3 I=V(out,o3)*(1e-9+{1/r}*V(cs))\nVCS cs 0 pwl(0 0 {T} 0 {T+1e-7} 1 {T+3e-3} 1 {T+3.0001e-3} 0)\nVO3 o3 0 0\nRB out 0 1k\n',T+11e-3,vset=v,mode=mode,vin=v if mode=='amm' else 0,cd=10e-6)
K=[('tb07_src_overload',1.5,'src',3.3),('tb07_src_short',0.05,'src',3.3),('tb07_src5_short',0.05,'src',5.0),('tb07_amm_overload',2.0,'amm',5.0),('tb07_amm_short',0.05,'amm',5.0),('tb07_src08_overload',0.35,'src',0.8)]
R=pmap([(ov,k) for k in K],12)
for k,d in zip(K,R):
    if isinstance(d,Exception): raise d
    t=d['time']; i=d['i(vis)']; w=(t>T+1.5e-3)&(t<T+2.9e-3); dt=np.gradient(t); av=(i*dt)[w].sum()/dt[w].sum(); n=f'{"Ammeter" if k[2]=="amm" else "Source"} {k[3]} V into {k[1]} ohm'
    C.add(n+': average current once limiting',av,'A',0.0 if k[1]<0.1 else 1.2,1.6)
    sup=d['v(vin)'] if k[2]=='amm' else d['v(vbuck)']; pw=((sup-d['v(vreg)'])*i); q=(t>T)&(t<T+3e-3); C.add('   mean power in the pass transistors during the first 3 ms (100 ms single-pulse rating is 11 W)',(pw*dt)[q].sum()/3e-3,'W',None,11)
    e=((i**2*0.05*dt)[(t>T)&(t<T+3e-3)]).sum(); C.add('   energy in the 50 mohm shunt over 3 ms',e*1e3,'mJ',None,60)
    hi=(t>T)&(t<T+3e-3)&(i>5); C.add('   highest current before the limiter acts',i[(t>T)&(t<T+3e-3)].max(),'A',None,60); C.add('   total time above 5 A during the first 0.1 ms',dt[hi&(t<T+1e-4)].sum()*1e6,'us',None,100)
    fl=np.where((t>T)&((d['v(fltn)']<1)|(d['v(evt)']>2.3)))[0]; C.add('   first report in the data frame (event flag or fault line) after',(t[fl[0]]-T)*1e6 if len(fl) else 9e9,'us',None,1500)
    # A dead short empties the loop and the start-up hold restarts the channel through its 1 ms soft start, so measure how long that takes
    # The regulated node counts for that: at the small load that stays, the output lies below it by the burden voltage of whichever range the channel comes to rest in
    a=t>T+3.001e-3; ta,o,g=t[a],d['v(out)'][a]/k[3]*100,d['v(vreg)'][a]/k[3]*100; low=np.where((g<95)|(g>106))[0]; rec=(ta[low[-1]]-T-3e-3)*1e3 if len(low) else 0
    C.add('   time after the fault clears until the regulated node stays within 95 to 106 % of setpoint',rec,'ms',None,5); C.add('   highest output after the fault clears',o.max(),'% of setpoint',None,115); e8=ta>T+10.9e-3; C.add('   regulated node 8 ms after the fault clears',g[e8].mean(),'% of setpoint',98,102); C.add('   burden voltage between it and the output then',(g-o)[e8].mean()*k[3]*10,'mV',-2,70)
f,ax=fig(2,h=2.3)
for a,(k,l) in zip(ax,((0,'Source 3.3 V into 1.5 ohm (A)'),(4,'Ammeter 5 V into 0.05 ohm (A)'))):
    d=R[k]; t=(d['time']-T)*1e3; w=(t>-0.2)&(t<3.5); a.plot(t[w],d['i(vis)'][w],color=S[0]); a.set_ylabel(l)
ax[1].set_xlabel('Time after the fault (ms)'); save(f,'tb07_limit','Current limiter: overload regulates, a dead short is chopped')
sys.exit(0 if C.save() else 1)
