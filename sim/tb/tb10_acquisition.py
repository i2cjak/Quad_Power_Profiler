"""Acquisition sheet from the KiCad schematic: threshold string start-up and accuracy, ADC input settling after full-scale steps, reference charge kick,
crosstalk through the shared offset tap with all four sense amplifiers connected, DAC bus with the analog supply off, digital timing budget."""
import sys,os; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
from qsim import *; from style import *
import schematic,static
C=Checks('tb10_acquisition'); LSB=4.096/65536
N=schematic.sheet_netlist(8,'/Acquisition/')
DCN='\n'.join(l for l in N.splitlines() if not l.endswith('K_TPC5161'))   # slow tests: converters idle
LIB='.include ../models/kicad.lib\n'
SUP='V12 v12 0 12\nV5 v5 0 pwl(0 0 1m 0 1.5m 5)\nV3 v3 0 pwl(0 0 1m 0 1.6m 3.3)\nV3M v3m 0 pwl(0 0 1m 0 1.6m 3.3)\nVSCK adc_sck 0 0\nVCTL ctl_ret12 0 pwl(0 0 1m 0 1.4m 12)\n'
IC0='v(vcl_sup)=11.7 v(vclamp)=4.68 v(net__u814a_inp)=4.096 v(net__q801_g)=0.05 v(ctl_ret)=3.3 '   # clamp comparator at rest
LIVE=re.sub(r'(?m)^(V5|V3|V3M) (\S+) 0 .*$',lambda m:f'{m.group(1)} {m.group(2)} 0 '+('5' if m.group(1)=='V5' else '3.3'),SUP).replace('VCTL ctl_ret12 0 pwl(0 0 1m 0 1.4m 12)','VCTL ctl_ret12 0 0')
# 1. start-up of reference and threshold taps
d=run('tb10_startup',LIB+DCN+'\n'+SUP+'\n'.join(f'VI{k} ina{k} 0 0.2' for k in (1,2,3,4))+'''
VCNV cnv 0 0
* leakage of D801 ten times the typical 55 uA of a B5819W at 1 V and 75 C (data-sheet curve), from 140 ms on. U801 is taken as unable to sink
ILK v5 vref_adc pwl(0 0 140m 0 140.1m 550u)
.options method=gear reltol=1e-4 abstol=1e-11 vntol=1e-6 cshunt=1e-13
.tran 1u 160m 0 20u uic
.save v(vref) v(vref_adc) v(vlim) v(vthup) v(vtrk) v(vthdn) v(vofs) v(vthrev)
''',refs=False)[0]; t=d['time']
nom={'vref':4.096,'vref_adc':4.096,'vlim':3.547,'vthup':3.297,'vtrk':2.452,'vthdn':0.350,'vofs':0.200,'vthrev':0.100}
late=0
Q=t<0.1395; lk=d; d={k:v[Q] for k,v in d.items()}; t=t[Q]
for k,v in nom.items():
    y=d[f'v({k})']; C.add(f'{k.upper()} settled value',y[-1],'V',v*0.997,v*1.003); w=np.where(np.abs(y/y[-1]-1)>1e-3)[0]; late=max(late,t[w[-1]]-1e-3)
C.add('Slowest tap within 0.1 % of its final value after +5VA comes up',late*1e3,'ms',None,150)   # firmware waits 200 ms before it enables a channel
C.add('Clamp diode D801 leaking 0.55 mA into the reference (ten times typical at 75 C): VREF moves by',abs(lk['v(vref)'][-1]-d['v(vref)'][-1])*1e3,'mV',None,0.5); C.add('   VREF_ADC moves by',abs(lk['v(vref_adc)'][-1]-d['v(vref_adc)'][-1])/4.096*100,'%',None,0.05)
f,ax=fig(1,h=2.8)
for k,c in zip(('vref_adc','vlim','vthup','vtrk','vthdn','vofs'),S): ax[0].plot(t*1e3,d[f'v({k})'],color=c,label=k.upper())
ax[0].legend(ncol=3); ax[0].set_ylabel('V'); ax[0].set_xlabel('Time after power-up (ms)'); save(f,'tb10_references','Reference and threshold start-up')
# 2. ADC input settling. The amplifier output steps full scale just after each conversion starts; the worst-case sampling capacitor is emptied every time.
T=10e-6; n=65
def settle(delay):
    pts=['0 0.02']; lv=[0.02,4.05]
    for k in range(1,n): a=k*T+1e-6+delay; pts+= [f'{a:.9g} {lv[(k-1)%2]}',f'{a+1e-6:.9g} {lv[k%2]}']
    src='\n'.join(f'VI{k} ix{k} 0 '+(f'pwl({" ".join(pts)})' if k in (1,3) else 'dc '+('3.9' if k==2 else '0.25'))+f'\nXD{k} ix{k} inn{k} v5 0 ina{k} TLV9061G\nRFB{k} ina{k} inn{k} 10' for k in (1,2,3,4))
    ic=' '.join(f'v({a})={b}' for a,b in nom.items())+' v(xu801.t1)=4.096 v(v5)=5 v(v3)=3.3 v(v3m)=3.3 v(v12)=12 '+IC0
    x=run_any(f'tb10_settle_{delay*1e6:.1f}'.replace('.','p'),LIB+N+'\n'+LIVE+src+f'''
VCNV cnv 0 pulse(0 3.3 1u 5n 5n 8.6u {T})
.ic {ic}
.options method=gear reltol=1e-5 abstol=1e-11 vntol=1e-7
.tran 5n {n*T} 0 20n uic
.save v(net__u803_in) v(net__u807_in) v(net__u810_in) v(ina1) v(ina2) v(ina4) v(vref_adc) v(xu803.sa)
''',(('vntol=1e-7','vntol=2e-7'),('reltol=1e-5','reltol=5e-5'),('vntol=1e-7','vntol=1e-7 cshunt=1e-13'),('vntol=1e-7','vntol=1e-7 rshunt=1e12')),refs=False)[0]; return x
K=(0,4e-6); D=dict(zip(K,pmap([(settle,(k,)) for k in K])))
for r in D.values():
    if isinstance(r,Exception): raise r
for dl,x in D.items():
    t=x['time']; g=np.arange(10,n)*T+1e-6-5e-9   # the instant before each CNV edge
    e=lambda k,i:np.abs(np.interp(g,t,x[k])-np.interp(g,t,x[i])).max()
    lab='step right after the previous sample (9 us left)' if dl==0 else 'step 4 us after the previous sample (5 us left)'
    C.add(f'Full-scale {lab}: largest error at the ADC pin',e('v(net__u803_in)','v(ina1)')/LSB,'LSB',None,0.5)
    C.add(f'Steady 3.9 V input beside switching channels, {lab.split(" (")[0]}: largest error',np.abs(np.interp(g,t,x['v(net__u807_in)'])-3.9).max()/LSB,'LSB',None,1)
    vr=np.interp(g,t,x['v(vref_adc)']); C.add(f'Reference change between samples ({"first" if dl==0 else "second"} case)',(vr[-20:].max()-vr[-20:].min())/4.096*65536,'LSB',None,0.5)
x=D[0]; t=x['time']*1e6; w=(t>300)&(t<325); f,ax=fig(2,h=2.2)
ax[0].plot(t[w],x['v(ina1)'][w],color=S[0],label='Amplifier output'); ax[0].plot(t[w],x['v(net__u803_in)'][w],color=S[1],label='ADC pin'); ax[0].legend(); ax[0].set_ylabel('V')
ax[1].plot(t[w],(x['v(net__u807_in)'][w]-3.9)*1e3,color=S[2]); ax[1].set_ylabel('Steady channel,\nerror (mV)'); ax[1].set_xlabel('Time (us)'); save(f,'tb10_settling','ADC input settling at 100 kSPS, full-scale steps')
# 3. offset tap shared by four complete sense amplifiers: channels 1 to 3 jump, channel 4 measures 200 nA
def four(tag,vq,vb,agg):
    """vq: output voltage of the quiet channel; vb: shunt voltage of the quiet channel; agg: what the other three shunts do (at 5 V output, the largest load on the tap)."""
    t=[]
    for n in (1,2,3,4):
        ch=dict((l.split()[0].upper().lstrip('X') if l[0]=='X' else l.split()[0].upper(),l) for l in schematic.channel_netlist(n)[0].splitlines())
        for r in static.AFE:
            w=ch[r[0]+str(n+1)+r[2:]].split(); t.append(' '.join([w[0]]+[x if x in ('0','v5','v12','vofs') else f'{x}_{n}' for x in w[1:-1]]+w[-1:]))
        t+=[f'RI{n} ina_{n} ina{n} 1m',f'VS{n} vs_{n} 0 '+(str(vq) if n==4 else '5'),f'VB{n} vreg_{n} vs_{n} '+(str(vb) if n==4 else agg)]
    ic=' '.join(f'v({a})={b}' for a,b in nom.items())+' v(xu801.t1)=4.096 v(v5)=5 v(v3)=3.3 v(v3m)=3.3 v(v12)=12 v(vref_adc)=4.096 '+IC0
    return run(PRE+'tb10_four_'+tag,LIB+DCN+'\n'+LIVE+'\n'.join(t)+f"""
VCNV cnv 0 0
.ic {ic}
.options method=gear reltol=1e-5 abstol=1e-12 vntol=1e-7 cshunt=1e-13
.tran 20n 60m 40m 2u uic
.save v(vofs) v(ina4) v(ina1) v(net__u810_in) v(vlim) v(vthdn)
""",refs=False)[0]
STEP='pulse(0 0.058 50m 100n 100n 5m 10m)'
R=pmap([(four,x) for x in (('step5',5,2e-4,STEP),('step0v8',0.8,2e-4,STEP),('sync5',5,2e-4,'pulse(0 0.058 50m 100n 100n 5u 10u)'))])
for x in R:
    if isinstance(x,Exception): raise x
G=(2/3)*76
for (l,x) in zip(('5 V, one step','0.8 V, one step','5 V, steps repeating with the sample clock'),R):
    t=x['time']; y=x['v(net__u810_in)']; b=np.average(y[t<49.9e-3],weights=np.gradient(t)[t<49.9e-3]); a=t>50e-3; pk=np.abs(y[a]-b).max(); q=t>54e-3 if 'one' in l else t>58e-3; q&=t<(54.9e-3 if 'one' in l else 1)
    C.add(f'Three channels jump 0 to 1.2 A, quiet channel at 200 nA and {l}: largest change of its reading',pk/G/1000*1e9,'nA',None,20); C.add('   change that stays',abs(np.average(y[q],weights=np.gradient(t)[q])-b)/G/1000*1e9,'nA',None,5)
x=R[0]; t=x['time']; C.add('Shared offset tap: movement during that step',np.ptp(x['v(vofs)'])*1e6,'uV',None,200); C.add('Offset tap with four amplifiers connected at 5 V',x['v(vofs)'][0]*1e3,'mV',199.4,200.6)
# 4. DAC bus: analog supply off (only the bleed resistors R1224 and R1225), then on. 40 pF a side: 10 pF for the chip pin and 30 pF of copper, on top of the switch
def bus(n,v5,data):
    """off: worst mistake of the firmware, the internal pull-ups of the MCU (11k at least) stay on while the analog rails are dead."""
    return run(PRE+'tb10_bus_'+n,LIB+DCN+'\n'+re.sub(r'(?m)^V5 .*$','V5 v5 0 5' if v5 else 'RB5 v5 0 470',LIVE.replace('V3 v3 0 3.3','V3 v3 0 3.3' if v5 else 'RB3 v3 0 150\nRPD v3m sda 11k\nRPC v3m scl 11k'))+f"""
VCNV cnv 0 0
RI1 ina1 0 1k
RI2 ina2 0 1k
RI3 ina3 0 1k
RI4 ina4 0 1k
CDA net__q804_d 0 40p
CDC net__q803_d 0 40p
CMA sda 0 40p
CMC scl 0 40p
VDR drv 0 {data}
BSD sda 0 I = V(drv) > 1.65 ? V(sda)*0.02 : 0
BSC scl 0 I = V(drv) > 1.65 ? V(scl)*0.02 : 0
.ic {IC0+' '.join(f'v({a})={b}' for a,b in nom.items())+' v(xu801.t1)=4.096' if v5 else 'v(vcl_sup)=11.7'} v(v5)={5 if v5 else 0} v(v3m)=3.3 v(sda)={3.3 if v5 else 0} v(scl)={3.3 if v5 else 0} v(net__q804_d)={5 if v5 else 0} v(net__q803_d)={5 if v5 else 0}
.options method=gear reltol=1e-4 cshunt=1e-13
.tran 5n 400u 0 20n uic
.save v(sda) v(net__q804_d) v(v5) v(v3) v(scl) v(net__q803_d)
""",refs=False)[0]
off,on=pmap([(bus,('dead',False,'pulse(0 3.3 100u 5n 5n 1.25u 2.5u)')),(bus,('live',True,'pulse(0 3.3 100u 5n 5n 1.25u 2.5u)'))])
for x in (off,on):
    if isinstance(x,Exception): raise x
C.add('Analog supply off, pull-ups of the MCU left on by mistake: DAC side of the bus above +5VA',max((off[f'v(net__{q}_d)']-off['v(v5)']).max() for q in ('q803','q804'))*1e3,'mV',None,300); C.add('   +5VA lifted by the bus',off['v(v5)'].max()*1e3,'mV',None,50); C.add('   +3V3A lifted by the bus',off['v(v3)'].max()*1e3,'mV',None,100)
t=on['time']; w=t>200e-6; k=lambda n:on[n][w]
C.add('Analog supply on, 400 kHz: high level at the DAC (needs 3.5 V)',k('v(net__q804_d)').max(),'V',3.7,None); C.add('   low level at the DAC (needs 1.5 V)',k('v(net__q804_d)').min(),'V',None,0.6); C.add('   high level at the MCU',k('v(sda)').max(),'V',2.9,3.6)
y=on['v(net__q804_d)']; e=np.where((y[:-1]<1.5)&(y[1:]>=1.5)&(t[1:]>250e-6))[0][0]; C.add('   rise time at the DAC, 1.5 to 3.5 V',(t[np.where((y>=3.5)&(t>t[e]))[0][0]]-t[e])*1e9,'ns',None,300)
# 5. digital timing at 100 kSPS: SPI mode 0, SCK 12.8 MHz, first clock 1 us after CNV, CNV high through the read-out. Data-sheet limits:
P=1e3/12.8; H=P/2; lead=1000; bits=104   # ns; 16 logic, 8 flags, 16 range, 4 x 16 converter bits
conv,dsdo,hsdo,hsdi,ssdi=853,23,3.5,0.5,0      # TPC5161: conversion, clock fall to data, data hold, chain input hold and set-up
su165,cq165,cqmin,h165=6,18,1,0                # SN74LV165A at 3.3 V: SER set-up, clock to QH, its minimum, SER hold
buf,suh=5.9,34                                 # 74LVC244A delay; nRF54LM20A P2 pins: data set-up of the SPI master
g17=5.5; rcq=0.7*(22+60)*20e-12*1e9            # 74LVC1G17 in the data line at 3.3 V; 22 ohm, output resistance and 20 pF of trace and pin
C.add('Timing: first clock after the longest conversion',lead-conv,'ns',50,None)
C.add('Timing: frame ends before the next conversion (CNV low at least 100 ns)',10000-lead-bits*P,'ns',500,None)
C.add('Timing: converter to converter, set-up margin',P-dsdo-ssdi,'ns',10,None); C.add('Timing: converter to converter, hold margin',hsdo-hsdi,'ns',1,None)
C.add('Timing: last converter to the first shift register, set-up margin',H-dsdo-su165,'ns',5,None); C.add('Timing: register to register, set-up margin',P-cq165-su165,'ns',10,None); C.add('Timing: register to register, hold margin before clock skew and the resistor in the data line (tb22 has the full sum)',cqmin-h165,'ns',0.5,None)
C.add('Timing: last register to the MCU, set-up margin including the clock buffer, the data buffer U1104 and its line, before the delay of the clock line (tb22 has the full sum)',P-buf-cq165-rcq-g17-suh,'ns',5,None)
C.add('Data rate of the frames',bits/8/10e-6/1e6,'MB/s',None,20)
sys.exit(0 if C.save() else 1)
