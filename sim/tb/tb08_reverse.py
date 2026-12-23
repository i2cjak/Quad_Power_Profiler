"""Reverse current: a charger or battery drives the output while the channel is off, unpowered, sourcing or in ammeter mode; at rest and at 1 A, with and without the range clock,
into a supply that can and one that cannot take current back (charge that reaches it, also after 60 ms), with 10 mohm sources, and the recovery afterwards. Rail lift of an unpowered instrument for different loads left on its rails, with one and with four outputs driven."""
import sys,os; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),".."))
from bench import *; from style import *
C=Checks('tb08_reverse'); T=2e-3
def stop_clock(b): return re.sub(r'(?m)^VCK rclk 0 (pulse.*)$',lambda m:f'VCKI rcki 0 {m.group(1)}\nVCKG rckg 0 pwl(0 1 {T} 1 {T+1e-9} 0)\nBCK rclk 0 V=V(rcki)*V(rckg)',b)
BLEED={n:float(l.split()[-1]) for l in schematic.sheet_netlist(12,'/Power/').splitlines() for r,n in (('R1226','v12'),('R1224','v5'),('R1225','v3')) if l.split()[0]==r}; assert len(BLEED)==3,BLEED
def rail(n,extra=1e12):
    """What is left on the rails of an unpowered board: only the bleed resistors R1226, R1224 and R1225, shared by n driven outputs, and extra ohm for whatever else hangs there.
    The rail capacitors, also those on the channel sheet, are cut to 1/1000 so that the rails reach their end value during the run."""
    return lambda b: re.sub(r'(?m)^(C\w+ (?:v12|v5|v3|vref) 0 [\d.]+)(n|u)$',lambda m:m.group(1)+{'u':'n','n':'p'}[m.group(2)],re.sub(r'(?m)^ROFF_(v12|v5|v3) (\S+) 0 .*$',lambda m:f'ROFF_{m.group(1)} {m.group(2)} 0 {n/(1/BLEED[m.group(1)]+1/extra)}',b))
def rev(n,vx,pre=1e-6,rs=0.1,cd=10e-6,gone=None,save2=False,**k):
    """External source vx behind rs connects at T; pre is the load current before that. gone: it disconnects at this time and the load current returns."""
    x,y=(f' {gone} 1 {gone+1e-6} 0',f' {gone} 0 {gone+1e-6} {pre}') if gone else ('','')
    return chan('tb08_'+n,f'VX x0 0 {vx}\nVXS x0 x 0\nVXC xc 0 pwl(0 0 {T} 0 {T+1e-6} 1{x})\nBX x out I=V(x,out)*(1e-12+{1/rs}*V(xc))\n'+cc(f'0 {pre} {T} {pre} {T+1e-6} 0{y}'),k.pop('tstop',6e-3),cd=cd,save='i(vxs) v(rev) v(amm_g)'+(' v(cvs) i(vpa)' if save2 else ''),edit=PROBE if save2 else None,**k)
PROBE=lambda b:re.sub(r'(?m)^XQ(\d)03 vin ',r'VPA vin vina 0\nXQ\g<1>03 vina ',b)   # current from the VIN terminal into the ammeter pair
def halt(t): return lambda b: re.sub(r'(?m)^(VCK rclk|VDS dstb) 0 pulse\((.*) ([\d.]+)u\)$',lambda m:f'{m[1]} 0 pulse({m[2]} {m[3]}u {int(t/float(m[3])*1e6)})',b)   # the clocks stop after t: long runs
off=dict(srcen=0,ammen=0,outen=0,ic=False,tstop=12e-3,tmax='1u'); dead=dict(off,vd=0,off=True)
ONEWAY=lambda v,c:dict(vin=v,vstart=v,rvin=1e9,extra=f'BSUP 0 vin I=max(0,min(5,({v}+0.02-V(vin))/20m))\nCVS vin cvs {c}\nRVS cvs 0 20m\n.ic v(cvs)=0 v(vin)={v}',save2=True)   # a supply that gives current through 20 mohm but takes none, with a capacitor c at the terminal; exactly v at 1 A
K=[('Off, 5.0 V applied','off',dict(n='off_5v',vx=5.0,**off)),
('Off, 4.2 V applied','off',dict(n='off_4v2',vx=4.2,**off)),
('Unpowered, 5.0 V on one output','dead',dict(n='dead_1',vx=5.0,sup=rail(1),**dead)),
('Unpowered, 5.0 V on all four outputs','dead',dict(n='dead_4',vx=5.0,sup=rail(4),**dead)),
('Unpowered, 5.0 V on all four outputs, 0.5 kohm more on every rail','dead',dict(n='dead_4x',vx=5.0,sup=rail(4,500),**dead)),
('Sourcing 3.3 V, 4.2 V applied','on',dict(n='src3v3_4v2',vx=4.2,vset=3.3)),
('Sourcing 3.3 V at 1 A, 5.0 V applied','on',dict(n='src3v3_5v_1A',vx=5.0,vset=3.3,pre=1.0)),
('   same, range clock stopped','on',dict(n='src3v3_5v_1A_noclk',vx=5.0,vset=3.3,pre=1.0,sup=stop_clock)),
('Sourcing 0.8 V at 1 A, 5.0 V applied','on',dict(n='src0v8_5v_1A',vx=5.0,vset=0.8,pre=1.0)),
('Sourcing 0.8 V at 1 A with the range locked, 5.0 V applied','on',dict(n='src0v8_5v_lock',vx=5.0,vset=0.8,pre=1.0,lock=12)),
('Sourcing 0.8 V, 5.0 V applied','on',dict(n='src0v8_5v',vx=5.0,vset=0.8)),
('Ammeter, 3.3 V supply, 5.0 V applied','on',dict(n='amm_5v',vx=5.0,vset=3.3,mode='amm',vin=3.3)),
('Ammeter, 3.3 V supply at 1 A, 5.0 V applied','on',dict(n='amm_5v_1A',vx=5.0,vset=3.3,mode='amm',vin=3.3,pre=1.0)),
('   same, range clock stopped','on',dict(n='amm_5v_1A_noclk',vx=5.0,vset=3.3,mode='amm',vin=3.3,pre=1.0,sup=stop_clock)),
('Ammeter, 0.8 V supply at 1 A, 5.0 V applied','on',dict(n='amm0v8_5v_1A',vx=5.0,vset=0.8,mode='amm',vin=0.8,pre=1.0)),
*((f'Ammeter at 1 A from a {v} V supply that cannot sink, {c*1e6:g} uF, 5.0 V applied','oneway',dict(n=f'amm_oneway_{v*10:.0f}_{c*1e6:.0f}',vx=5.0,vset=v,mode='amm',pre=1.0,**ONEWAY(v,c))) for v in (3.3,0.8) for c in (1e-6,10e-6,100e-6)),
('Ammeter at 1 A from a 0.8 V supply that cannot sink, 100 uF, 5.0 V applied for 60 ms','oneway',dict(n='amm08_oneway_long',vx=5.0,vset=0.8,mode='amm',pre=1.0,tstop=62e-3,tmax='5u',sup=halt(5e-3),**ONEWAY(0.8,100e-6))),
('Ammeter at 1 A, 0.8 V supply, 5.0 V applied, 10 mohm on both sides','on',dict(n='amm_10m',vx=5.0,vset=0.8,mode='amm',vin=0.8,pre=1.0,rs=0.01,rvin=0.01)),
('Ammeter at 1 A, 3.3 V supply, 5.0 V applied for 3 ms','back',dict(n='amm_back',vx=5.0,vset=3.3,mode='amm',vin=3.3,pre=1.0,gone=5e-3,tstop=8e-3)),
('Ammeter, VIN open, 5.0 V applied','open',dict(n='amm_open',vx=5.0,vset=3.3,mode='amm',vin=0,rvin=1e9)),
('Ammeter, VIN open, channel then switched off','open_off',dict(n='amm_open_off',vx=5.0,vset=3.3,mode='amm',vin=0,rvin=1e9,ammen='pwl(0 12 4m 12 4.001m 0)',outen='pwl(0 12 4m 12 4.001m 0)',tstop=14e-3,tmax='1u')),
('Sourcing 3.3 V, 3.35 V applied (no chatter)','small',dict(n='src_small',vx=3.35,vset=3.3)),
('Ammeter, 3.3 V supply, 3.35 V applied (no chatter)','small',dict(n='amm_small',vx=3.35,vset=3.3,mode='amm',vin=3.3))]
R=pmap([(lambda k:rev(**dict(k)),(k,)) for _,_,k in K],12); rows=[]
for (l,g,k),d in zip(K,R):
    if isinstance(d,Exception): raise d
    t=d['time']; i=-d['i(vis)']; a=t>T; dt=np.gradient(t); st=avg(t,i,t[-1]-0.4e-3,t[-1]); q=(np.clip(i,0,None)*dt)[a].sum(); long=dt[a&(i>0.1)].sum(); pk=i[a].max(); iv=d['i(vin0)']
    if '_noclk' in k['n']: l=prev+l.strip().replace('same','')
    else: prev=l
    rows.append((l,st*1e3,pk,long*1e6,q*1e6,d['v(vreg)'][a].max(),d['v(vbuck)'][a].max(),d['v(vin)'][-1],d['v(ina)'][-1]))
    if g in ('off','dead'):
        C.add(l+': steady current past the output switch',abs(st)*1e9,'nA',None,100); C.add('   current into the terminal',avg(t,d['i(vxs)'],t[-1]-0.4e-3,t[-1])*1e6,'uA',None,10)
        if g=='dead':
            for r in ('v12','v5'): C.add(f'   unpowered rail +{ {"v12":"12VA","v5":"5VA"}[r]} lifted to',d[f'v({r})'][a].max()*1e3,'mV',None,300)
        else: C.add('   internal nodes behind the switch: kick from the applied edge through the capacitance of the switch',d['v(vs)'][a].max()*1e3,'mV',None,300); C.add('   internal nodes behind the switch 10 ms later',abs(d['v(vs)'][-1])*1e3,'mV',None,300)
        continue
    if g=='back':
        z=t>5e-3+2e-6; o=d['v(out)']; f0=np.interp(T-1e-6,t,o); C.add(l+', load returns: lowest output',o[z].min(),'V',3.0,None); k=np.where(z&(np.abs(o-f0)>0.02*f0))[0]; C.add('   output within 2 % of its earlier value after',(t[k[-1]]-5e-3)*1e6 if len(k) else 0,'us',None,300); C.add('   ammeter path on again: gate at the end',d['v(amm_g)'][-1],'V',10,None); C.add('   reading at the end over the true current',avg(t,current(d),7.5e-3,8e-3)/avg(t,i*-1,7.5e-3,8e-3)*100,'%',95,105); continue
    if g=='small':
        n=int((np.diff((d['v(revn)'][t>T+5e-5]>1.65).astype(int))!=0).sum()); C.add(l+': switching of the reverse trip after the first 50 us',n,'edges',0,1,'d'); C.add('   steady reverse current',st*1e3,'mA',None,0.6); continue
    C.add(l+': steady reverse current',st*1e3,'mA',None,5); 
    if g=='open_off': C.add('   current past the output switch at the end',abs(st)*1e6,'uA',None,0.1); continue
    C.add('   peak',pk,'A',None,60 if '10 mohm' in l else 25); C.add('   time above 0.1 A',long*1e6,'us',None,5); C.add('   charge that flowed back',q*1e6,'uC',None,250 if '60 ms' in l else 60)   # over a long time the capacitors inside the channel fill through the 1 kohm shunt; when they pass the threshold of the interlock (2.2 V with 0.8 V stated) the output pair opens, the bleeder empties them and it begins again: 3 mA on average
    if 'Sourcing' in l: C.add('   buck rail stays below',d['v(vbuck)'][a].max(),'V',None,6.3)
    if g=='oneway':
        ip=-d['i(vpa)']; Q=np.concatenate([[0],np.cumsum(np.diff(t)*(np.clip(ip,0,None)[1:]+np.clip(ip,0,None)[:-1])/2)])*1e6; f=lambda x:np.interp(x,t,Q)   # charge through the ammeter pair towards VIN
        C.add('   charge that went through the ammeter pair into VIN in the first 20 us',f(T+2e-5)-f(T),'uC',None,20); C.add('   more of it from then to the end',f(t[-1])-f(T+2e-5),'uC',None,1); vc=d['v(vin)']-d['v(cvs)']; v0=np.interp(T,t,vc); C.add('   the capacitor of that supply charges from its working voltage to',vc[a].max(),'V',None,5.2); print(f'    {l}: capacitor from {v0:.3f} to {vc[a].max():.3f} V, terminal up to {d["v(vin)"][a].max():.3f} V')
    if g=='open': C.add('   VIN terminal rises to',d['v(vin)'][-1],'V',None,5.1)
import csv
with open(os.path.join(OUT,PRE+'tb08_table.csv'),'w',newline='') as f: csv.writer(f).writerows([('case','steady_mA','peak_A','time_above_0.1A_us','charge_uC','vreg_max_V','vbuck_max_V','vin_final_V','adc_in_V')]+[[r[0]]+[f'{x:.4g}' for x in r[1:]] for r in rows])
for r in rows: print('   ',r[0],['%.4g'%x for x in r[1:]])
on=[r for r in rows if r[0].startswith(('Sourcing','Ammeter')) and 'switched off' not in r[0] and 'for 3 ms' not in r[0]]; C.add('Reading while reversed, highest converter code (normal zero is about 3200)',max(r[8] for r in on if '3.35' not in r[0])/4.096*65536,'',None,1600,'.0f')
N={k['n']:i for i,(_,_,k) in enumerate(K)}
f,ax=fig(4,h=1.9,sharex=False)
for a,(n,l,x0,x1) in zip(ax,(('amm_5v_1A','Ammeter, 3.3 V supply at 1 A, 5.0 V applied: current into the instrument',-5,20),('amm0v8_5v_1A','Ammeter, 0.8 V supply at 1 A, 5.0 V applied: current into the instrument',-5,20),('src0v8_5v_1A','Sourcing 0.8 V at 1 A, 5.0 V applied',-50,1000),('dead_1','Unpowered, 5.0 V applied',-500,10000))):
    d=R[N[n]]; t=(d['time']-T)*1e6; w=(t>x0)&(t<x1); a.set_title(l)
    if x1==20: a.plot(t[w],-d['i(vis)'][w],color=S[0]); a.set_ylabel('A')
    else: a.plot(t[w],d['v(out)'][w],color=S[0],label='VOUT'); a.plot(t[w],d['v(vreg)'][w],color=S[1],label='Internal node ahead of the shunts'); a.plot(t[w],d['v(vbuck)'][w],color=S[2],label='Buck rail'); a.set_ylabel('V')
ax[2].legend(ncol=3,loc='upper right',bbox_to_anchor=(1,1.35)); ax[3].set_xlabel('Time after the external source connects (us)'); save(f,'tb08_reverse','Reverse drive: the shunt switches open within microseconds')
sys.exit(0 if C.save() else 1)
