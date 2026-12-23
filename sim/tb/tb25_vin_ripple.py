"""What repeats at VIN: R284 and C247 hang there all the time, also while the channel or the whole instrument is off, so ripple of the supply and pulses of the load flow through them for ever.
The maker of C247 rates its ripple current by frequency (MA25V220M6X8: 2.9 A at 100 kHz and 105 C; 0.7 of it from 10 kHz, 0.3 from 1 kHz, 0.05 from 120 Hz). R284 is a 2 W part."""
import sys,os; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
from bench import *; from style import *
C=Checks('tb25_vin_ripple'); T=5e-4; k=CHN+1; JOBS=int(os.environ.get('QPP_JOBS',24))
RATE=lambda f:2.9*(1.0 if f>=1e5 else 0.7 if f>=1e4 else 0.3 if f>=1e3 else 0.05)
def branch(tag,vin,load,f,rs,L,c,r,n=4,cd=10e-6):
    """The current in C247 over the last whole period: RMS value, power in R284 (0.12 ohm), estimated heat in C247 with the loss factor of its data sheet (tan d 0.10 at 120 Hz, never below 28 mohm) as a share of what the rated ripple makes, and the current as a share of the rating, harmonic by harmonic, and how far VIN moves at the socket."""
    def e(b):
        for x,y in ((r'^RVIN vin0 vin 0.05$',f'RVIN vin0 vinl {rs}\nLVIN vinl vin {L}\nRLV vinl vin 50' if L else f'RVIN vin0 vin {rs}'),(rf'^C{k}47 (\S+) (\S+) \S+$',rf'VCD \g<1> cdx 0\nC{k}47 cdx \g<2> {c:g}'),(rf'^(R{k}84 \S+ \S+) \S+$',rf'\g<1> {r:g}')): b,m=re.subn('(?m)'+x,y,b); assert m==1,(x,m)
        return b
    P=1/f; stop=T+n*P; d=chan('tb25_'+tag,load,f'{stop:.9g}',5.0,'amm',vin,cd,tmax=f'{min(P/200,2e-6)*1e9:.4g}n',save='i(vcd)',edit=e,vstart=5.0); t=d['time']; g=np.linspace(stop-P,stop,40001)[:-1]; i=np.interp(g,t,d['i(vcd)'])
    h=np.abs(np.fft.rfft(i))[1:2000]/len(i)*2**0.5; fh=f*np.arange(1,len(h)+1); esr=np.maximum(0.10/(2*np.pi*fh*2.2e-4),0.028); return float(np.sqrt((h**2).sum())),float((h**2).sum()*0.12),float((h**2*esr).sum()/(2.9**2*0.028)),float(np.sqrt(sum((x/RATE(y))**2 for x,y in zip(h,fh)))),float(np.ptp(np.interp(g,t,d['v(vin)'])))
sq=lambda f,a,b,t0=T:f'pulse({a} {b} {t0} 1u 1u {0.5/f-1e-6:.9g} {1/f:.9g})'
ld=lambda f,t0=T:f'VPL pl 0 {sq(f,0,1.2,t0)}\nBIL out 0 I = V(pl)*0.5*(1+tanh((V(out)-0.2)*30))\n'
W=(2.64e-4,0.12)   # C247 20 % larger, nothing but R284 in series with it: the most current
RP=[(f'r{f}',sq(f,4.925,5.075),cc('0 10m'),f,0.001,0)+W for f in (130,990,1000,3000,9900,10000,30000,90000)]
SL=[('r10',sq(10,4.6,5.4),cc('0 10m'),10,0.001,0)+W+(1,)]
LS=[(f'l{f}_100',5.0,ld(f),f,0.1,1.5e-6)+W for f in (130,300,990)]+[('both990',sq(990,5.0,4.97),ld(990),990,0.1,1.5e-6)+W]   # the last one: ripple of the supply in step with the load
LF=[(f'l{f}_{rs*1e3:g}_{cd*1e6:g}',5.0,ld(f),f,rs,1.5e-6)+W+(4,cd) for f in (1000,3000,10000,90000) for rs in (0.1,1.0) for cd in (1e-6,1e-5)]
NO=[('soft990',5.0,ld(990),990,0.5,1.5e-6)+W,('bad',sq(2000,1.0,4.8),cc('0 5m'),2000,0.05,1.5e-6,2.2e-4,0.148)]
X=RP+SL+LS+LF+NO; RR=pmap([(branch,x) for x in X],JOBS); D={}
for x,r in zip(X,RR):
    if isinstance(r,Exception): print(x); raise r
    D[x[0]]=r; print(f'    {x[0]}: VIN moves by {r[4]:.3f} V, {r[0]:.3f} A rms in C247 ({r[3]*100:.0f} % of its rating), {r[1]:.3f} W in 0.12 ohm, heat in C247 {r[2]*100:.1f} % of the rated one')
g=lambda S_,k:max(D[x[0]][k] for x in S_)
C.add('VIN moves by 0.15 V peak to peak at the socket, square, 130 Hz to 90 kHz, C247 20 % larger: highest current in C247 as a share of its rating, harmonic by harmonic',g(RP,3)*100,'%',None,100); C.add('   highest power in R284 (2 W)',g(RP,1),'W',None,1.0); C.add('   0.8 V at 10 Hz, with the factor for 120 Hz, the lowest that the maker gives: share of the rating',g(SL,3)*100,'%',None,100)
C.add('Load pulses of 0 and 1.2 A, 130 to 990 Hz, supply and lead of 0.1 ohm, once with 30 mV of ripple in step: VIN moves by',g(LS,4),'V',None,0.16); C.add('   highest current in C247 as a share of its rating',g(LS,3)*100,'%',None,100)
C.add('Load pulses of 0 and 1.2 A, 1 to 90 kHz, supply of 0.1 and 1 ohm, 1 and 10 uF at the load: highest current in C247 as a share of its rating',g(LF,3)*100,'%',None,100); C.add('   highest RMS current in C247',g(LF,0),'A',None,0.87); C.add('   highest power in R284 (2 W)',g(LF,1),'W',None,1.0)
C.add('Not allowed: load pulses of 1.2 A at 990 Hz from a supply of 0.5 ohm: current in C247 as a share of its rating',D['soft990'][3]*100,'%',None,400); C.add('   VIN moves by',D['soft990'][4],'V',0.3,None); C.add('   heat in C247, estimated with its loss factor, as a share of what the rated ripple current makes',D['soft990'][2]*100,'%',None,20)
C.add('Not allowed: a supply that switches between 1 and 4.8 V at 2 kHz: power in R284 (2 W)',D['bad'][1],'W',None,6); C.add('   RMS current in C247 (0.87 A allowed)',D['bad'][0],'A',None,10)
f,ax=fig(1,h=2.6)
for l,S_,cx in (('VIN moves by 0.15 V',RP,S[0]),('1.2 A load pulses, supply of 0.1 ohm',LS[:3]+[x for x in LF if x[4]==0.1 and x[-1]==1e-5],S[1]),('1.2 A load pulses, supply of 1 ohm',[x for x in LF if x[4]==1.0 and x[-1]==1e-5],S[2])): ax[0].semilogx([x[3] for x in S_],[D[x[0]][3]*100 for x in S_],'o-',color=cx,label=l)
ax[0].axhline(100,color=S[3],lw=1); ax[0].set_ylim(0,125); ax[0].legend(ncol=3,loc='upper center'); ax[0].set_ylabel('Current in C247 (% of rating)'); ax[0].set_xlabel('Frequency (Hz)'); save(f,'tb25_ripple','What repeats at VIN: current in C247 as a share of its rating')
sys.exit(0 if C.save() else 1)
