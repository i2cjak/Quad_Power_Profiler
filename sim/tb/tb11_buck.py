"""Tracking buck of the KiCad channel sheet: loop margins, headroom while the output is stepped, and switching ripple from the buck to the output."""
import sys,os; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
import bench; from bench import *; from style import *
import static
C=Checks('tb11_buck'); C.tb='tb11_buck'
ONLY=sys.argv[1:]   # optional part numbers, for a quick look at one part
if ONLY: C.tb+='_part'+''.join(ONLY)
# 1. loop gain, broken at the top of the feedback divider
def part1():
    PARTS=['U203','L201','C207','C213','C211','R216','C209','R217','R212','R204','R206']
    def loop(vin,vo,i,co=20):
        n='\n'.join(static.CH[r] for r in PARTS if r in static.CH).replace(' 20u',f' {co}u'); n=re.sub(r'(?m)^(R216|C209) vbuck ',r'\1 vfbt ',n); assert n.count('vfbt')==2
        x=vo-0.75; trk=2.452+(2.452-x)*66.5/100   # TRK amplifier: 100k from the output sense, 66.5k feedback
        b=f'''.include ../models/kicad.lib
    {n}
    VS vsys 0 {vin}
    VT trk 0 {trk}
    VB bucken 0 12
    RL vbuck 0 {vo/i}
    VX vfbt vbuck dc 0 ac 1
    '''; nm=f'tb11_loop_{vin}_{vo}_{i}_{co}'.replace('.','p')
        # a plain DC solution would find the regulator switched off, because its soft start and enable have memory: hence optran
        d=run(nm,b+'\n.ac dec 40 10 250k\n.save v(vbuck) v(vfbt)\n',refs=False,optran=os.environ.get('QPP_SETTLE','500n 25m'))[0]; f=d['frequency'].real; return vo,d['v(vbuck)'][0].real,loop_margins(f,-d['v(vbuck)']/d['v(vfbt)']),f,-d['v(vbuck)']/d['v(vfbt)']
    P=[(a,b,i,co) for a in (9,15) for b in (1.55,4.05,5.75) for i in (0.3,1.0) for co in (12,20)]; R=pmap([(loop,p) for p in P])
    for r in R:
        if isinstance(r,Exception): raise r
    fcs=[r[2][0] for r in R]; pms=[r[2][1] for r in R]; gms=[r[2][2] for r in R if r[2][2] is not None]
    for p,r in zip(P,R): print('loop',p,'fc %.0f Hz pm %.1f gm %s'%(r[2][0],r[2][1],r[2][2]))
    C.add('Lowest crossover (9-15 V in, 1.55-5.75 V out, 0.3-1 A, 2x12 to 2x20 uF)',min(fcs)/1e3,'kHz',5,None); C.add('Highest crossover',max(fcs)/1e3,'kHz',None,100); C.add('Lowest phase margin',min(pms),'deg',45,None)
    if gms: C.add('Lowest gain margin below 250 kHz',min(gms),'dB',8,None)
    f,ax=fig(2,h=2.2)
    for k,(p,c) in enumerate((((15,1.55,1.0,20),S[0]),((15,4.05,1.0,20),S[1]),((15,5.75,1.0,20),S[2]))):
        r=R[P.index(p)]; ax[0].semilogx(r[3],20*np.log10(np.abs(r[4])),color=c,label=f'{p[1]} V'); ax[1].semilogx(r[3],180+np.unwrap(np.angle(r[4]))*57.2958,color=c)
    limit(ax[0],0,'unity gain'); ax[0].legend(ncol=3); ax[0].set_ylabel('Loop gain (dB)'); ax[1].set_ylabel('180 deg + phase'); ax[1].set_xlabel('Frequency (Hz)'); save(f,'tb11_loop','Tracking buck loop gain at 15 V in, 1 A')
# 2. whole channel, averaged buck: headroom of the linear stage at rest and while the setpoint moves
def part2():
    def dc(v,i): d=chan(f'tb11_dc_{v}_{i:g}'.replace('.','p'),cc(f'0 0 0.5m {i}'),'8m',vset=v,cd=1e-6,tmax='500n',tstart='7.5m'); return (d['v(vbuck)']-d['v(vreg)']).mean()
    def slew(cd,i): return chan(f'tb11_slew_{cd*1e6:g}',cc(f'0 0 0.5m {i}'),'16m',vset=0.8,cd=cd,tmax='500n',vd=f'pwl(0 {vdac(0.8)} 4m {vdac(0.8)} 4.01m {vdac(5.0)} 10m {vdac(5.0)} 10.01m {vdac(0.8)})')
    J=[(dc,(v,i)) for v in (0.8,3.3,5.0) for i in (0.001,1.0)]+[(slew,(10e-6,0.5))]; Q=pmap(J)
    for r in Q:
        if isinstance(r,Exception): raise r
    h=Q[:6]; C.add('Buck headroom above VREG, smallest at rest (0.8-5 V, 1 mA-1 A)',min(h)*1e3,'mV',550,None); C.add('Buck headroom above VREG, largest at rest',max(h)*1e3,'mV',None,900)
    C.add('Heat in the pass stage at 1 A (largest headroom plus shunt path)',max(h[1::2])*1.0+0.06,'W',None,1.0)
    d=Q[6]; t=d['time']*1e3; o=d['v(out)']; b=d['v(vbuck)']; up=(t>4)&(t<10); s=np.where(np.abs(o[up]-o[(t>9.5)&(t<10)].mean())>0.05)[0]; C.add('0.8 V to 5 V setpoint step, 10 uF and 0.5 A: settling to 1 %',t[up][s[-1]]-4,'ms',None,6)   # the setpoint is ramped by 10k x 100 nF on purpose
    C.add('   overshoot',(o[up].max()-o[(t>9.5)&(t<10)].mean())*1e3,'mV',None,100); dn=t>10.01; s=np.where(np.abs(o[dn]-o[-1])>0.02)[0]; C.add('5 V to 0.8 V step: settling to 20 mV',t[dn][s[-1]]-10,'ms',None,6)
    f,ax=fig(1,h=2.8); w=t>3.5; ax[0].plot(t[w]-4,b[w],color=S[1],label='Buck output'); ax[0].plot(t[w]-4,o[w],color=S[0],label='Channel output'); ax[0].legend(); ax[0].set_ylabel('V'); ax[0].set_xlabel('Time after setpoint step (ms)'); save(f,'tb11_tracking','Buck tracking: 0.8 V to 5 V and back, 10 uF, 0.5 A')
# 3. switching ripple: the buck parts of the sheet with the switching model, then its output waveform played into the whole channel
def part3():
    PARTS=['U203','L201','C207','C213','C211','R216','C209','R217','R212','R204','R206','C201','C203']
    def buck(v,i):
        n='\n'.join(static.CH[r] for r in PARTS if r in static.CH).replace('K_TPS54202','K_TPS54202SW').replace('L201 ','L201 ').replace(' trk ',' trk '); trk=2.452+(2.452-v)*0.665
        body=f""".include ../models/kicad.lib
        {n}
        VS vs0 0 15
        RS vs0 vsys 50m
        VT trk 0 {trk}
        VB bucken 0 12
        IL vbuck 0 {i}
        .ic v(vbuck)={v+0.75} v(vsys)=15 v(xu203.ss)=0.7 v(net__u203_fb)=0.596
        .options method=gear reltol=2e-3 abstol=1e-9 vntol=2e-5 itl4=80 cshunt=1e-13
        .tran 10n 2.2m 1.9m 20n uic
        .save v(vbuck) i(l201) v(vsys)
        """
        for alt in (None,('reltol=2e-3','reltol=1e-3'),('.tran 10n 2.2m 1.9m 20n','.tran 5n 2.2m 1.9m 13n'),('method=gear','method=trap')):   # a switching edge can stop one integration setting
            try: return run(f'tb11_sw_{v}_{i:g}'.replace('.','p'),body if alt is None else body.replace(*alt),refs=False)[0]
            except RuntimeError as e: err=e
        raise err
    W=[(0.8,1.0),(3.3,1.0),(5.0,1.0),(3.3,0.02)]; Z=pmap([(buck,p) for p in W])
    for r in Z:
        if isinstance(r,Exception): raise r
    base=bench.CHNET; bench.CHNET='\n'.join(l for l in base.splitlines() if l.split()[0] not in ('XU203','L201','C207','C213','C211'))
    def play(v,i,r):
        g=np.arange(1.9e-3,2.2e-3,40e-9); w=np.interp(g,r['time'],r['v(vbuck)']); n=len(g)
        pts=' '.join(f'{k*40e-9:.9g} {x:.6f}' for k,x in enumerate(w)); pts='\n+ '.join(pts[a:b] for a,b in _cut(pts))
        return chan(f'tb11_play_{v}_{i:g}'.replace('.','p'),cc(f'0 {i}'),'3.29m',vset=v,cd=1e-6,tmax='100n',tstart='3.1m',extra=f'VBK vbuck 0 pwl({pts}) r=0\nRSWD net__u203_boot 0 1meg\nRFD net__u203_fb 0 1meg')
    def _cut(p):
        o=[]; a=0
        while a<len(p):
            b=len(p) if len(p)-a<400 else p.rindex(' ',a,a+400); o.append((a,b)); a=b
        return o
    Y=pmap([(play,p+(r,)) for p,r in zip(W,Z)]); bench.CHNET=base
    for r in Y:
        if isinstance(r,Exception): raise r
    for p,z,r in zip(W,Z,Y):
        b=z['v(vbuck)']; o=r['v(out)']; n=f'{p[0]} V, {p[1]*1e3:g} mA'; m=current(r); g=np.arange(3.1e-3,3.29e-3,1e-6); q=np.interp(g,r['time'],m)
        C.add(f'{n}: buck ripple',(b.max()-b.min())*1e3,'mV pp',None,60); C.add('   ripple at the channel output',(o.max()-o.min())*1e3,'mV pp',None,5); C.add('   ripple of the current reading',(q.max()-q.min())/p[1]*100,'% of load pp',None,2)
    z=Z[1]; r=Y[1]; t0=2.18e-3; w=z['time']>t0; f,ax=fig(3,h=1.8,sharex=False); ax[0].plot((z['time'][w]-t0)*1e6,z['i(l201)'][w],color=S[2]); ax[0].set_ylabel('Inductor (A)'); ax[1].plot((z['time'][w]-t0)*1e6,(z['v(vbuck)'][w]-z['v(vbuck)'][w].mean())*1e3,color=S[1]); ax[1].set_ylabel('Buck ripple (mV)')
    t=(r['time']-3.27e-3)*1e6; w=t>0; ax[2].plot(t[w],(r['v(out)'][w]-r['v(out)'][w].mean())*1e3,color=S[0]); ax[2].set_ylabel('Output ripple (mV)'); ax[2].set_xlabel('Time (us)'); save(f,'tb11_ripple','Switching ripple at 3.3 V, 1 A')
for k in (ONLY or '123'): globals()['part'+k]()
sys.exit(0 if C.save() else 1)
