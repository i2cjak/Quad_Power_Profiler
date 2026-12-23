"""Current steps across decades: output disturbance, settling of the reading, charge accuracy on a pulsed profile."""
import sys,os; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),".."))
from bench import *; from style import *
C=Checks('tb03_range_transients')
T=3e-3
CI=float(re.search(r'(?m)^C\d29 \S+ \S+ ([\d.]+)n',CHNET)[1])*1e-9   # capacitor between the shunts and the output switch: it adds its own charging current to what the shunts carry
def shunt(d): return d['i(vis)']+CI*np.gradient(d['v(vs)'],d['time'])
def settle(a,cd,mode): return r'''
BSET vreg out I=(V(vreg,out)-1e-3)*(TIME < 2.8e-3 ? 5 : 0)
''' if a<=1e-6 and cd>5e-6 and mode=='src' else ''   # 10 uF behind the 1 kohm range settles with 10 ms: hold it at its final voltage for the first 2.8 ms, or the test sees its own start
def win(a,b,cd): return 1e-3 if b<=1e-3 and cd>5e-6 else 4e-4   # here the load capacitor feeds the step first and the range changes only after about 0.6 ms
def stp(a,b,cd,v=3.3,mode='src'):
    W=win(a,b,cd)
    n=f'tb03_{mode}_{v}_{a:g}_{b:g}_{cd:g}'.replace('.','p').replace('-','m')
    return chan(n,cc(f'0 {a} {T} {a} {T+2e-7} {b} {T+W} {b} {T+W+2e-7} {a}')+settle(a,cd,mode),T+W+4e-4,vset=v,mode=mode,vin=v if mode=='amm' else 0,cd=cd)
steps=[(1e-6,1e-3),(1e-5,1e-2),(1e-4,1e-1),(1e-6,0.1),(1e-6,1.0),(1e-2,1.0)]
jobs=[(stp,(a,b,cd)) for a,b in steps for cd in (1e-6,10e-6)]+[(stp,(1e-6,1.0,10e-6,3.3,'amm'))]
R=pmap(jobs,12)
for j,d in zip(jobs,R):
    if isinstance(d,Exception): raise d
    a,b,cd=j[1][:3]; mode=j[1][4] if len(j[1])>4 else 'src'; t=d['time']; o=d['v(out)']; v0=np.interp(T-1e-6,t,o); w=(t>T)&(t<T+win(a,b,cd)); dip=(v0-o[w].min())*1e3; i=d['i(vis)']; m=current(d)
    slow=win(a,b,cd)>5e-4; r=rng(d); t0=t[w][np.where(r[w]!=np.interp(T-1e-6,t,r))[0][0]] if slow else T
    e=np.abs(m[w]/i[w]-1); bad=np.where((e>0.05)&(t[w]>=t0))[0]; ts=(t[w][bad[-1]]-t0)*1e6 if len(bad) else 0
    C.add(f'{"Ammeter" if mode=="amm" else "Source"} {a*1e6:g} uA to {b*1e3:g} mA, {cd*1e6:g} uF load capacitor: output dip',dip,'mV',None,450)
    if slow:   # the capacitor carries the step until its voltage has dropped by one range's trip level, so the instrument's own current is a slow ramp through zero first
        q=(t>T)&(t<t0-2e-6); C.add('   the load capacitor carries the step first; range change after',(t0-T)*1e6,'us',None,1000); C.add('   reading error on that ramp against the shunt current',np.abs(m[q]-shunt(d)[q]).max()*1e6,'uA',None,2); C.add('   part of the load current that comes from the 22 nF inside the instrument during the ramp',np.median(np.abs(shunt(d)[q]-i[q]))*1e6,'uA',None,5)
    C.add('   time '+('from the range change ' if slow else '')+'until the reading stays within 5 % of the true output current',ts,'us',None,200)
d=R[jobs.index((stp,(1e-6,1.0,10e-6)))]; t=(d['time']-T)*1e6; w=(t>-20)&(t<180)
f,ax=fig(4,h=1.9); ax[0].plot(t[w],d['i(vis)'][w],color=S[0],label='Current leaving the instrument'); ax[0].plot(t[w],current(d)[w],color=S[1],label='Reading'); ax[0].legend(loc='center right'); ax[0].set_ylabel('A'); ax[1].plot(t[w],d['v(out)'][w],color=S[0]); ax[1].set_ylabel('Output (V)'); ax[2].plot(t[w],(d['v(vreg)']-d['v(vs)'])[w]*1e3,color=S[0]); ax[2].set_ylabel('Shunt drop (mV)'); ax[3].plot(t[w],rng(d)[w],color=S[0]); ax[3].set_ylabel('Range'); ax[3].set_xlabel('Time after the load step (us)'); ax[3].set_yticks([1,2,3,4,5])
save(f,'tb03_step_1uA_1A','Load step 1 uA to 1 A, 3.3 V source mode, 10 uF at the load')
# pulsed device profile: 3 uA sleep, 8 mA wake, 180 mA burst
pr='0 3u 4m 3u 4.001m 8m 4.6m 8m 4.6002m 0.18 5m 0.18 5.0002m 8m 5.5m 8m 5.501m 3u'
d=chan('tb03_profile',cc(pr),'12m',vset=3.3,cd=4.7e-6,tmax='500n'); t=d['time']; g=np.arange(3e-3,12e-3,10e-6); i=np.interp(g,t,d['i(vis)']); m=np.interp(g,t,current(d)); q=np.trapezoid(d['i(vis)'][t>3e-3],t[t>3e-3]); qm=np.sum(m)*10e-6
C.add('Charge of a 3 uA / 8 mA / 180 mA profile, 100 ksps reading vs true',(qm/q-1)*100,'%',-3,3)
f,ax=fig(2,h=2.4); ax[0].semilogy(g*1e3,np.clip(i,1e-7,None),color=S[0],label='True'); ax[0].semilogy(g*1e3,np.clip(m,1e-7,None),color=S[1],lw=1,label='100 ksps reading'); ax[0].set_ylabel('Current (A)'); ax[0].legend(loc='upper right'); ax[1].plot(t[t>3e-3]*1e3,d['v(out)'][t>3e-3],color=S[0]); ax[1].set_ylabel('Output (V)'); ax[1].set_xlabel('Time (ms)')
save(f,'tb03_profile','Sleep / wake / burst profile measured across five decades')
# Range tags. Range bits change on RCLK, or at any moment when the panic comparator acts; the shift registers copy them at the CNV edge. Rule for the host: a reading counts only
# if its tag equals the tag before and after it and the event flag (EVT, stretched by the channel after PANIC_N or REV_N went low) is clear for it, the sample after it and the two before it. The waveforms above are sampled at 100 ksps with 40 different positions of CNV against the step; a bit caught between 0.3 and 0.7 of its supply is taken as wrong.
def tags(d,t0,t1):
    t=d['time']; w=(t>t0-1e-4)&(t<t1+1e-4); t=t[w]; ina=d['v(ina)'][w]; evt=d['v(evt)'][w]; tr=np.interp; bits=[d[f'v(q{k})'][w] for k in (2,3,4,5)]; it=shunt(d)[w]; iv=d['i(vis)'][w]; q=np.concatenate([[0],np.cumsum(np.diff(t)*(iv[1:]+iv[:-1])/2)]); out=[]
    for ph in np.arange(40)*0.25e-6:
        g=np.arange(t0-5e-5+ph,t1,10e-6); b=np.array([tr(g,t,x) for x in bits]); r=1+(b<1.65).sum(0); bad=((b>1.0)&(b<2.3)).any(0); r=np.where(bad,0,r); m=(np.clip(tr(g,t,ina),0,4.096)-VOFS)/GAIN/reff(np.maximum(r,1))
        fl=np.array([tr(x-8e-9,t,evt)>2.31 for x in g]); fl=fl|np.roll(fl,1)|np.roll(fl,2)|np.roll(fl,-1)
        ok=~fl[1:-1]&(r[1:-1]==r[:-2])&(r[1:-1]==r[2:])&(r[1:-1]>0)&(tr(g[1:-1],t,ina)<4.09)&(tr(g[1:-1],t,ina)>0.03); gg=g[1:-1]; mm=m[1:-1]; tru=(tr(gg+5e-6,t,q)-tr(gg-5e-6,t,q))/10e-6
        lo=np.array([it[(t>x-1.2e-5)&(t<x+2e-6)].min() for x in gg]); hi=np.array([it[(t>x-1.2e-5)&(t<x+2e-6)].max() for x in gg]); e=np.maximum(np.maximum(mm-hi*1.05,lo*0.95-mm),0)/np.maximum(hi,1e-6); naive=np.maximum(np.maximum(m[1:-1]-hi*1.05,lo*0.95-m[1:-1]),0)/np.maximum(hi,1e-6)
        fill=np.interp(gg,gg[ok],mm[ok]); out.append((e[ok].max(),naive.max(),(~ok).sum(),(fill.sum()*10e-6)/(tr(gg[-1]+5e-6,t,q)-tr(gg[0]-5e-6,t,q))-1))
    return np.array(out)
Z={(j[1][0],j[1][1],j[1][2],j[1][4] if len(j[1])>4 else 'src'):d for j,d in zip(jobs,R)}; X=[]
for (a,b,cd,mode),d in Z.items():
    x=tags(d,T,T+win(a,b,cd)); X.append(x); print(f'    {mode} {a:g} to {b:g} A, {cd*1e6:g} uF: accepted readings outside the current range of their sample by {x[:,0].max()*100:.1f} %, without the rule {x[:,1].max()*100:.0f} %, rejected {x[:,2].min():.0f} to {x[:,2].max():.0f}, charge error {x[:,3].min()*100:.1f} to {x[:,3].max()*100:.1f} %')
C.add('Range tags, 13 steps x 40 positions of CNV: accepted readings outside the span of the shunt current in the 12 us before their CNV edge, by more than 5 %',max(x[:,0].max() for x in X)*100,'% of the current',None,5)
print(f'    without the rule the worst reading would be off by {max(x[:,1].max() for x in X)*100:.0f} %'); C.add('   samples rejected per step, at most',max(x[:,2].max() for x in X),'',None,18,'.0f')
sys.exit(0 if C.save() else 1)
