"""Power sheet from the KiCad schematic: attach and 5 V to 15 V step, rail start-up order, the two-port MCU supply, pin limits between the rails at 0, 27 and high temperature, and the re-arm latch after a supply dip."""
import sys,os; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
from qsim import *; from style import *
import schematic
NL=chr(10); C=Checks('tb12_power'); LIB='.include ../models/kicad.lib\n'
N=schematic.sheet_netlist(12,'/Power/',{'/USB_VBUS':'usb_vbus','/PGATE':'pgate'}).splitlines(); VB='net__d1201_k'
A8='\n'.join(l for l in schematic.sheet_netlist(8,'/Acquisition/').splitlines() if not l.endswith('K_TPC5161'))+'\n'+'\n'.join(f'RIN{k} ina{k} 0 1k' for k in (1,2,3,4))+'\nRCN cnv 0 1k\nRCK adc_sck 0 1k\nRCR ctl_ret12 v12 500\n'   # reference, threshold string and bus switch load the analog rails and hold their own charge. CTL_RET12: the last control register drives a one, the worst case for the MCU pin behind it
M11=[l for l in schematic.sheet_netlist(11,'/MCU/').splitlines() if l.split()[0] in ('XQ1101','XQ1102','R1118','R1109','R1125','XD1103','XU1105')]; assert len(M11)==7,M11   # re-arm latch, ANA_PG pull-up and VBUS bleed of the data port
# capacitors on the rails outside the power and acquisition sheets, summed from the export (nominal values)
def _rails():
    q={}
    for n in (2,3,4,5,6,7,9,10,11):
        try: part=schematic.part(n,lambda x:None)
        except RuntimeError: continue
        for l in part:
            w=l.split()
            if w[0][0]=='C' and '0' in w[1:3] and (x:=[a for a in w[1:3] if a!='0']) and x[0] in ('vsys','v12','v5','v3','v3m'): q[x[0]]=q.get(x[0],0)+bench_unit(w[3])
    return q
LIM12=120   # mA, the supported load of +12VA
def bench_ohm(s): return float(s.replace('Meg','e6').replace('k','e3').replace('K','e3'))
def bench_unit(s): return float(s[:-1])*{'p':1e-12,'n':1e-9,'u':1e-6}[s[-1]]
VSY='vsys'; CR=_rails(); CP={x:sum(bench_unit(l.split()[3]) for l in N if l[0]=='C' and x in l.split()[1:3] and '0' in l.split()[1:3]) for x in ('vsys','v12','v5','v3','v3m')}   # and on the power sheet itself
print('    rail capacitors outside / on the power sheet (uF):',{k:(round(CR.get(k,0)*1e6,2),round(CP[k]*1e6,2)) for k in CP})
def without(*refs): return '\n'.join(l for l in N if l.split()[0] not in refs)
# rail loads. heavy: estimate with all four channels running. idle: channels and converters asleep, MCU at 5 mA; r3: extra resistor on +3V3A
def load(kind,r3=None):
    """port5: idle, but 25 mA more on +5VA and the +12VA load down to 2 V: the hardest unplug of a port that never gave more than 5 V."""
    a=dict(heavy=(0.09,0.03,0.06,LIM12/1e3),idle=(0.004,0.0005,0.005,0.007),port5=(0.029,0.0005,0.005,0.007))[kind]
    return ''.join(f'BL{n} {n} 0 I = {i}*0.5*(1+tanh((V({n})-{h})*5))\n' for n,i,h in zip(('v5','v3','v3m','v12'),a,(2.5,1.5,1.7,2 if kind=='port5' else 5)))+(f'RX3 v3 0 {r3}\n' if r3 else '')
PLOAD=28.0   # four channels at 5 V and 1 A: 5.75 V x (1 A + 33 mA of bleeder) x 4 = 23.8 W at the pre-regulators' outputs, 85 % efficiency
CM=lambda x: x.replace('K_LM393','K_LM393_CM').replace('K_LM339','K_LM339_CM')   # comparators with both inputs above their common-mode range give the harmful answer
def attach(n,ptotal=PLOAD,slope=30,k=1,vbus=15,kind='heavy',r3=None,host=0,unplug=None,tend=110,hot=False,temp=27,back=None,rearm=None,ct=(1,1),rs=0.08,do=False,fall=None,sup=None):
    """Cable plugged in at 1 ms (5 V), PD contract raises VBUS at 60 ms with slope in mV/us (USB-PD allows up to 30), channels loaded at 90 ms, cable pulled at unplug (ms). host: a USB host on the data port. k: capacitors on VSYS relative to nominal (DC bias). back: cable plugged in again (ms). rs: resistance of charger and cable. ct: capacitors on +5VA and +3V3A relative to nominal. fall: (start, end) in ms, the port voltage sinks slowly instead of being pulled. sup: tolerance of the 12 V supervisor's divider and reference, +1: trips as early as it can, -1: as late. rearm: firmware takes MC_OE low for 1 ms at this time (ms)."""
    b='\n'.join(N)
    if hot: b=b.replace('B5819W','B5819W_HOT')
    if do: b=b.replace('K_L78M12','K_L78M12_DO')
    if sup: b=re.sub(r'(?m)^(R121[4567] .*) (\S+)$',lambda m:f'{m[1]} {bench_ohm(m[2])*(1+(0.01 if m[1][4] in "56" else -0.01)*sup):g}',b); b,q9=re.subn(r'(?m)^(XU1206 .*) K_TLV75533$',r'\1 K_REFTOL',b); assert q9==1; b+=f'\n.subckt K_REFTOL in gnd en out\nX1 in gnd en out LDOG vo={3.3*(1+0.01*sup)} ilim=0.72 rdo=0.48 ven=0.7 iq=25u tss=450u pmos=1\n.ends'
    b=re.sub(r'(?m)^(C\d+ (?:vsys 0|0 vsys)) ([\d.]+)u$',lambda m:f'{m[1]} {float(m[2])*k:g}u',b); a8=A8; q={VSY:k,'v5':ct[0],'v3':ct[1]}
    for x,f in (('v5',ct[0]),('v3',ct[1])): b,a8=(re.sub(rf'(?m)^(C\d+ (?:{x} 0|0 {x})) ([\d.]+)(n|u)$',lambda m:f'{m[1]} {float(m[2])*f:g}{m[3]}',y) for y in (b,a8))
    return run_any(f'tb12_attach_{n}',LIB+CM(b)+'\n'+CM(a8)+'\n'.join(M11)+'\n'+load(kind,r3)+f'''
VSRC vb0 0 pwl(0 0 1m 0 1.2m 5 {55 if vbus<5 else 60}m 5 {60+max(vbus-5,0)/slope+(1e-3 if vbus<=5 else 0)}m {vbus}{f' {fall[0]}m {vbus} {fall[1]}m 0' if fall else ''})
RSRC vb0 vb2 {rs}
SUN vb2 vb1 un 0 SWU
VUN un 0 pwl(0 1 {unplug or 1e3}m 1 {(unplug or 1e3)+0.001}m 0{f' {back}m 0 {back+0.001}m 1' if back else ''})
.model SWU SW(Vt=0.5 Vh=0.1 Ron=1m Roff=1e8)
VIB vb1 {VB} 0
VHO uxs 0 pwl(0 0 2m 0 2.1m {host})
RHO uxs ux {0.2 if host else 1e9}
VIU ux usb_vbus 0
* sink controller gate: open drain, on 2 ms after VBUS is valid
BGT gdr 0 V = 0.5+0.5*tanh((V({VB})-4)*10)
RGT gdr gd1 1k
CGT gd1 0 3u
SGT net__u1202_gate 0 gd1 0 SWG
.model SWG SW(Vt=0.5 Vh=0.1 Ron=30 Roff=1e9)
* capacitors of the other sheets
{NL.join(f'CCH{x} {x} 0 {v*q.get(x,1):g}' for x,v in CR.items())}
* MC_OE of the MCU: high from 95 ms on, low while its own supply is gone
VOEM oem 0 pwl(0 0 95m 0 95.001m 1{f' {rearm}m 1 {rearm+0.001}m 0 {rearm+1}m 0 {rearm+1.001}m 1' if rearm else ''})
BOEM oex 0 V = V(oem)*(V(v3m) > 1.7 ? V(v3m) : 0)
ROEM oex mc_oe_m 60
RBD vsys 0 1e6
CSC scl 0 40p
CSD sda 0 40p
CEN pg_buf 0 10p
* supply current of U814 at its data-sheet maximum
RCM vcl_sup 0 2k
* channels: constant power taken from VSYS; they stop below 8 V
VPW pw 0 pwl(0 0 90m 0 91m {ptotal})
BCH vsys 0 I = V(pw)/max(V(vsys),8)*0.5*(1+tanh((V(vsys)-6)*4))
.options method=gear reltol=1e-3 abstol=1e-9 vntol=1e-5 itl4=80 cshunt=1e-13
.temp {temp}
.tran 2u {tend}m 0 {10 if not unplug else 5}u uic
.save v({VB}) v(vsys) v(v6) v(v5) v(v3) v(v3m) v(v12) i(vib) v(pgate) v(anapg) v(pgn) v(vref) v(vref_adc) v(usb_vbus) i(viu) v(net__q804_d) v(net__d1203_k) v(ctl_ret) v(mc_oe_m) v(scl) v(sda) v(pg_buf) v(net__u814a_inp) v(vclamp) v(net__q801_g) v(vcl_sup) v(net__u1208a_inp) v(sup_ref)
''',(('cshunt=1e-13','cshunt=1e-11'),('reltol=1e-3','reltol=3e-3'),('method=gear','method=trap'),('.tran 2u','.tran 1u'),('vntol=1e-5','vntol=1e-4 cshunt=1e-10')),refs=False)[0]
def orr(name,v5,usb,hot=False):
    """MCU supply from the power port or the host. hot: the leakage limits of the data sheets at high temperature, which also give the lowest forward voltages."""
    b='\n'.join(l for l in N if l.split()[0] in ('D1203','D1204','D1206','D1207','XU1206','C1220','C1223','C1224','C1221','C1222','R1213','R1224','XU1207','C1225','C1226','R1225','XU1205','C1218','C1219','C1212','C1215','C1202'))
    if hot: b=b.replace('D1N4148','DHOT').replace('B5819W','B5819W_HOT')+'\n.model DHOT D(Is=50u N=1.752 Rs=0.568 Cjo=4p BV=100)'
    return run('tb12_or_'+name,LIB+b+f'''
{v5}
{usb}
VIU ux usb_vbus 0
R1125 usb_vbus 0 10k
BLM v3m 0 I = 0.06*0.5*(1+tanh((V(v3m)-1.7)*5))
RL5 v5 0 100
RL6 v6 0 1k
.options method=gear reltol=1e-3 abstol=1e-10 vntol=1e-5 cshunt=1e-13
.tran 2u 30m 0 10u uic
.save v(v5) v(v6) v(v3m) v(v3) v(net__d1203_k) v(usb_vbus) i(viu)
''',refs=False)[0]
P5=[('p5_host',5.0,'idle',(1,1),False,0,60,None),('p5_host_do',5.0,'idle',(1,1),True,0,60,None),('p5_worst',5.0,'port5',(0.8,1.1),True,0,60,None),('p5_worst_warm',5.0,'port5',(0.8,1.1),True,60,60,None),('p475_host',4.75,'port5',(1,1),False,0,60,None),('p475_worst',4.75,'port5',(0.8,1.1),True,0,60,None),('p5_slow',5.0,'port5',(0.8,1.1),True,0,None,(60,160)),('p5_slower',5.0,'idle',(0.8,1.1),True,0,None,(60,360)),('p15_slow',15,'port5',(0.8,1.1),True,0,None,(100,300)),('p5_back',5.0,'port5',(0.8,1.1),True,0,60,None)]   # a port that gives 5 V only (no contract, or pulled before it)
J=[(attach,(n,0,30,1,v,k,None,5,u,(f[1]+60 if f else 200),False,T,72 if n=='p5_back' else None,None,c,0.08,do,f)) for n,v,k,c,do,T,u,f in P5]+[(attach,('full',)),(attach,('slow',PLOAD,3,0.6)),(attach,('low_vbus',PLOAD,30,1,14.25,'heavy',None,0,None,110,False,27,None,None,(1,1),0.25)),(attach,('low_vbus_do',PLOAD,30,1,14.25,'heavy',None,0,None,110,False,27,None,None,(1,1),0.25,True)),(attach,('low_vbus_trip',PLOAD,30,1,14.15,'heavy',None,0,None,110,False,27,None,None,(1,1),1.0,True)),(attach,('low_vbus_do_tol',PLOAD,30,1,14.25,'heavy',None,0,None,110,False,27,None,None,(1,1),0.25,True,None,1)),(attach,('un_full_late',PLOAD,30,1,15,'heavy',None,0,110,170,False,27,None,None,(1,1),0.08,False,None,-1)),
   (attach,('un_idle',0,30,1,15,'idle',None,0,100,400)),(attach,('un_idle_host',0,30,1,15,'idle',None,5,100,400)),(attach,('un_375',0,30,1,15,'idle',375,0,100,250)),(attach,('un_375_host',0,30,1,15,'idle',375,5,100,250)),
   (attach,('un_full',PLOAD,30,1,15,'heavy',None,0,110,170)),(attach,('un_full_host',PLOAD,30,1,15,'heavy',None,5,110,170)),(attach,('un_hot_host',0,30,1,15,'idle',None,5,100,250,True)),
   (attach,('cold',PLOAD,30,1,15,'heavy',None,0,None,110,False,0)),(attach,('cold_un_full',PLOAD,30,1,15,'heavy',None,0,110,170,False,0)),(attach,('cold_un_idle_host',0,30,1,15,'idle',None,5,100,400,False,0)),(attach,('cold_un_idle_host_tol',0,30,1,15,'idle',None,5,100,400,False,0,None,None,(0.8,1.1))),(attach,('un_idle_tol',0,30,1,15,'idle',None,0,100,400,False,27,None,None,(0.8,1.1))),
   (attach,('dip',PLOAD,30,1,15,'heavy',None,5,110,215,False,27,125,205)),
   (orr,('pd_hot','V6S v6s 0 pwl(0 0 1m 6)\nR6S v6s v6 0.05','*',True)),(orr,('pd_hot_gnd','V6S v6s 0 pwl(0 0 1m 6)\nR6S v6s v6 0.05','RUG ux 0 0.2',True)),
   (orr,('usb','*','VU uxs 0 pwl(0 0 1m 0 1.1m 4.4)\nRU uxs ux 0.2'))]
R=pmap(J)
for r in R:
    if isinstance(r,Exception): raise r
R=dict(zip([j[1][0] for j in J],R)); S2=R['slow']; d=R['full']; t=d['time']*1e3; end=(t>105); at1=lambda k,x:np.interp(x,t,d[k])
C.add('Peak current from the 5 V port when the cable is plugged in',d['i(vib)'][t<50].max(),'A',None,1.5)   # about 1 ms while the 12 V boost fills its capacitors; PD chargers give 3 A at 5 V
C.add('Steady current from a 5 V port, channels off',at1('i(vib)',55),'A',None,0.5); w=(t>59)&(t<80); C.add('Peak current during the 5 V to 15 V step, fastest slope allowed by USB-PD (30 mV/us), capacitors at nominal value',d['i(vib)'][w].max(),'A',None,6)   # capacitor charging, for less than 1 ms; the input FET is rated 27 A pulsed
C.add('   capacitors behind the port at nominal value (USB-PD allows a sink 100 uF, which the source has to charge during the step)',(CR['vsys']+CP['vsys']+sum(bench_unit(l.split()[3]) for l in N if l[0]=='C' and VB in l.split()[1:3] and '0' in l.split()[1:3]))*1e6,'uF',None,100)
t2=S2['time']*1e3; C.add('   same with a 3 mV/us charger and capacitors reduced by DC bias',S2['i(vib)'][(t2>59)&(t2<80)].max(),'A',None,3)
C.add('VSYS with all channels at full power',d['v(vsys)'][end].mean(),'V',14.2,15); C.add('Port current with all channels at full power (3 A contract)',d['i(vib)'][end].mean(),'A',None,2.7); q=R['low_vbus']; w=q['time']>0.105; C.add('   same from a charger that gives only 14.25 V, 0.25 ohm of cable',q['i(vib)'][w].mean(),'A',None,2.7); C.add('      VSYS then',q['v(vsys)'][w].mean(),'V',13.4,None); C.add('      +12VA then (its regulator may be in dropout; the supervisor trips at 10.40 V)',q['v(v12)'][w].min(),'V',11.4,None)
C.add('Loss in the input FET at full power',(d[f'v({VB})']-d['v(vsys)'])[end].mean()*d['i(vib)'][end].mean(),'W',None,0.4)
for k,l,v,tol in (('v6','+6V',6.0,0.04),('v5','+5VA',5.0,0.01),('v3','+3V3A',3.3,0.01),('v3m','+3V3',3.3,0.01),('v12','+12VA',12.0,0.03)):
    y=d[f'v({k})']; C.add(f'{l} at full load',y[end].mean(),'V',v*(1-tol),v*(1+tol)); C.add('   highest value during start-up, 5 V to 15 V step and load step',y.max(),'V',None,8 if k=='v6' else v*1.06)   # +6V only feeds parts rated 16 V or more
C.add('Lowest +6V during the 5 V to 15 V step and channel load step',d['v(v6)'][t>61].min(),'V',4.2,None); C.add('Lowest +5VA after 90 ms',d['v(v5)'][t>90].min(),'V',4.9,None)
r90=lambda k,v:t[np.where(d[f'v({k})']>0.9*v)[0][0]]-1
C.add('MCU rail up after plugging in',r90('v3m',3.3),'ms',None,50); C.add('MCU rail on a 5 V port, before any PD contract',at1('v(v3m)',55),'V',3.2,3.4)
f,ax=fig(3,h=2.0); ax[0].plot(t,d[f'v({VB})'],color=S[3],label='Port'); ax[0].plot(t,d['v(vsys)'],color=S[0],label='VSYS'); ax[0].legend(loc='lower right'); ax[0].set_ylabel('V'); ax[1].plot(t,d['i(vib)'],color=S[1]); ax[1].set_ylabel('Port current (A)')
for k,l,c in (('v12','+12VA',S[4]),('v6','+6V',S[1]),('v5','+5VA',S[3]),('v3m','+3V3',S[2])): ax[2].plot(t,d[f'v({k})'],color=c,label=l)
ax[2].legend(ncol=4,loc='upper right',bbox_to_anchor=(1,0.62)); ax[2].set_ylabel('Rails (V)'); ax[2].set_xlabel('Time (ms): plug-in at 1, 15 V contract at 60, channels at full load from 90'); save(f,'tb12_startup','Power-up from a USB-C charger')
# order of the rails: limits of the ICs that sit on two of them
al=['full','slow','low_vbus','un_idle','un_idle_host','un_375','un_375_host','un_full','un_full_host','un_hot_host','dip','un_idle_tol','un_full_late']; cold=['cold','cold_un_full','cold_un_idle_host','cold_un_idle_host_tol']; mx=lambda f,ks=al: max((f(R[k]),k) for k in ks)
def rule(txt,f,hi,ks=al): v,k=mx(f,ks); C.add(txt+f' (worst case: {k})',v*1e3,'mV',None,hi*1e3)
rule('Every start-up and unplug case, one with the capacitors of +5VA 20 % low and those of +3V3A 10 % high: +3V3A above +5VA',lambda d:(d['v(v3)']-d['v(v5)']).max(),0.25)
rule('   +3V3A above the MCU rail',lambda d:(d['v(v3)']-d['v(v3m)']).max(),0.3)
rule('   ANA_PG above the MCU rail',lambda d:(d['v(anapg)']-d['v(v3m)']).max(),0.3)
rule('   converter reference above +5VA (300 mV allowed)',lambda d:(d['v(vref_adc)']-d['v(v5)']).max(),0.25)
rule('   MCU pin behind the 12 V control return above the MCU rail',lambda d:(d['v(ctl_ret)']-d['v(v3m)']).max(),0.3)
rule('   MCU pins SCL and SDA above the MCU rail (300 mV allowed), clamp D1103',lambda d:max((d['v(scl)']-d['v(v3m)']).max(),(d['v(sda)']-d['v(v3m)']).max()),0.25)
rule('   DAC side of the I2C bus above +5VA',lambda d:(d['v(net__q804_d)']-d['v(v5)']).max(),0.3)
rule('At 0 C, also with those capacitors: +3V3A above +5VA (converters and regulator allow 300 mV)',lambda d:(d['v(v3)']-d['v(v5)']).max(),0.25,cold)
rule('   converter reference above +5VA (300 mV allowed)',lambda d:(d['v(vref_adc)']-d['v(v5)']).max(),0.25,cold)
rule('   +3V3A above the MCU rail (only the 5.5 V tolerant input of U1104 sees it, the MCU pins on that rail are clamped)',lambda d:(d['v(v3)']-d['v(v3m)']).max(),0.4,cold)
rule('   MCU pin behind the 12 V control return above the MCU rail',lambda d:(d['v(ctl_ret)']-d['v(v3m)']).max(),0.3,cold)
rule('   MCU pins SCL and SDA above the MCU rail (300 mV allowed), clamp D1103',lambda d:max((d['v(scl)']-d['v(v3m)']).max(),(d['v(sda)']-d['v(v3m)']).max()),0.25,cold)
five=[x[0] for x in P5 if x[1]<6]; sink=[x[0] for x in P5 if x[1]>6]
rule('Port that only gave 5 V or 4.75 V, unplugged, sinking slowly or put back after 12 ms, 0 and 60 C, regulator with 2 V and 2.5 V of dropout: converter reference above +5VA (300 mV allowed)',lambda d:(d['v(vref_adc)']-d['v(v5)'])[d['time']>0.03].max(),0.25,five)
rule('   +3V3A above +5VA',lambda d:(d['v(v3)']-d['v(v5)']).max(),0.25,five)
rule('15 V port that sinks slowly to zero, within 0.2 s, 0 C, those capacitors, regulator with 2.5 V of dropout: converter reference above +5VA (300 mV allowed)',lambda d:(d['v(vref_adc)']-d['v(v5)'])[d['time']>0.03].max(),0.25,sink)
rule('   +3V3A above +5VA',lambda d:(d['v(v3)']-d['v(v5)']).max(),0.25,sink)
def cm(d):
    """Voltage left between the comparator's supply less 2 V and its lower input, while it has to act: +5VA between 4.5 and 2.5 V after the supply went."""
    q=(d['time']>0.0601)&(d['v(v5)']<4.5)&(d['v(v5)']>2.5)&(d['v(vref_adc)']>0.5); return (d['v(vcl_sup)']-2-np.minimum(d['v(net__u814a_inp)'],d['v(vclamp)']))[q].min(initial=9)
v,k=min((cm(R[k]),k) for k in five+sink+al+cold); C.add(f'   reference clamp U814: lower input under the end of its common-mode range while +5VA falls from 4.5 to 2.5 V, every case (worst: {k})',v*1e3,'mV',300,None)
C.add('   highest supply of the clamp (its parts stand 25 V)',max(R[k]['v(vcl_sup)'].max() for k in five+sink+al+cold),'V',None,16)
v,k=mx(lambda d:(d['v(v12)']-d['v(vsys)']).max(),al+cold+five+sink); C.add(f'+12VA above VSYS after an unplug, back-bias of the 12 V regulator (worst case: {k})',v,'V',None,5)
# supervisor: buffer U1103 and the MCU may only see "good" while all three analog rails are good; the converters need 4.5 V
good=lambda d:(d['v(v12)']>9.6)&(d['v(v5)']>4.5)&(d['v(v3)']>2.85)
def bad(d):
    t=d['time']; b=(d['v(v3m)']>2)&(d['v(anapg)']>0.5*d['v(v3m)'])&~good(d); return (np.gradient(t)*b).sum()*1e3   # ms
def on(d): return (d['v(v3)']>1.65)&(d['v(pg_buf)']<0.5*d['v(v3)'])&~good(d)   # buffer U1103 enabled while a rail is bad: PG_N through the Schmitt gate U1105
def buf(d):
    q=on(d)&(d['time']>0.06); return (np.gradient(d['time'])*q).sum()*1e3   # rails up once: every dip and unplug
def wake(d):
    q=on(d)&(d['time']<=0.06); return (np.gradient(d['time'])*q).sum()*1e3, d['v(v12)'][q].max(initial=0), d['v(v3m)'][q].max(initial=0)
v,k=mx(bad); C.add(f'Supervisor: time ANA_PG says good while an analog rail is bad, all cases (worst: {k})',v,'ms',None,0.5)
v,k=mx(buf,al+cold); C.add(f'   time the clock buffer stays enabled when an analog rail goes bad, +5VA below the 4.5 V of the converters included (worst: {k})',v*1e3,'us',None,1)
# plugging in: the comparators wake at 2 V and find ANA_PG still pulled up. The buffer is on until C1231 is empty; the MCU is in reset, R814 and R1118 hold MC_OE low, and the gate drivers do not work below 3.9 V
v,k=mx(lambda d:wake(d)[0],al+cold); C.add(f'   plugging in: single pulse of the clock buffer when the supervisor wakes, MCU still in reset (worst: {k})',v*1e3,'us',None,5); C.add('      highest +12VA during it (the gate drivers need 3.9 V)',max(wake(R[k])[1] for k in al+cold),'V',None,3.9); C.add('      highest MCU rail during it (reset ends at firmware start, tens of ms later)',max(wake(R[k])[2] for k in al+cold),'V',None,2.2)
v5=min(float(np.interp(d['time'][np.where((d['time']>0.1)&(d['v(pg_buf)']>0.5*d['v(v3)']))[0][0]]+1e-6,d['time'],d['v(v5)'])) for d in (R['un_full'],R['un_full_host'],R['cold_un_full'],R['un_full_late'])); C.add('   +5VA when the clock buffer is off after unplugging at full load, 1 us for its outputs added, lowest',v5,'V',4.55,None)
C.add('   ANA_PG high after plugging in',t_pg:=float(d['time'][np.where((d['v(anapg)']>2.5)&(d['v(v3m)']>3))[0][0]]*1e3-1),'ms',None,100); C.add('   ANA_PG with all channels at full power',d['v(anapg)'][end].min(),'V',3.1,3.4)
for k,l in (('un_full','full load'),('un_idle','idle')):
    x=R[k]; w=x['time']*1e3; u=110 if k=='un_full' else 100; a=(w>u)&(x['v(anapg)']<0.5*x['v(v3m)']); q=a.argmax(); C.add(f'   cable pulled at {l}: ANA_PG falls after',w[q]-u,'ms',None,300); print('      rails at that moment: +12VA %.2f, +5VA %.2f, +3V3A %.2f, +3V3 %.2f V'%tuple(x[f'v({n})'][q] for n in ('v12','v5','v3','v3m')))
# re-arm: supply dip of 15 ms at full load, a host keeps the MCU alive and MC_OE stays high. The drivers must stay off after the rails are back until firmware takes MC_OE low
x=R['dip']; w=x['time']*1e3; g=good(x); a=(w>111)&(w<204); low=x['v(anapg)']<0.5; C.add('Supply dip of 15 ms with a host connected: lowest +12VA',x['v(v12)'][a].min(),'V',None,10.0); C.add('   lowest MCU rail',x['v(v3m)'][a].min(),'V',3.0,None)
b=a&g&(w>140); assert b.any(); C.add('   rails good again, MC_OE still high: ANA_PG held low, highest value',x['v(anapg)'][b].max(),'V',None,0.8); C.add('   PG_N keeps the drivers off, lowest value',x['v(pgn)'][b].min(),'V',2.3,None); C.add('   ANA_PG after firmware took MC_OE low once',x['v(anapg)'][w>212].min(),'V',3.0,None); C.add('   drivers enabled again: PG_N',x['v(pgn)'][w>212].max(),'V',None,0.4)
f,ax=fig(2,h=2.2); q=(w>105)&(w<214)
for n,c,m in (('v12',S[4],'+12VA'),('v5',S[3],'+5VA'),('v3m',S[2],'+3V3')): ax[0].plot(w[q]-110,x[f'v({n})'][q],color=c,label=m)
for n,c,m in (('anapg',S[1],'ANA_PG'),('pgn',S[0],'PG_N'),('mc_oe_m',S[2],'MC_OE')): ax[1].plot(w[q]-110,x[f'v({n})'][q],color=c,label=m)
for a in ax: a.set_ylabel('V'); a.legend(ncol=3,loc='center right')
ax[1].set_xlabel('Time after the cable is pulled (ms); it is back after 15 ms, MC_OE goes low at 95 ms'); save(f,'tb12_rearm','Supply dip: the output drivers stay off until firmware re-arms them')
# two-port MCU supply
a,g,b=R['pd_hot'],R['pd_hot_gnd'],R['usb']
C.add('Power port only, hot diodes, data port open: voltage on its VBUS pin',a['v(usb_vbus)'].max()*1e3,'mV',None,800); C.add('Power port only, hot diodes, host present but off: current pushed into it',max(-g['i(viu)'].min(),0)*1e6,'uA',None,100); C.add('   MCU rail',a['v(v3m)'][-1],'V',3.2,3.4)
C.add('Data port only (4.4 V at the pin): MCU rail',b['v(v3m)'][-1],'V',3.2,3.4); C.add('   +5VA lifted through the diode',b['v(v5)'].max()*1e3,'mV',None,100); C.add('   +3V3A lifted',b['v(v3)'].max()*1e3,'mV',None,100); C.add('   current from the host (60 mA MCU load; D1204 is rated 150 mA)',b['i(viu)'][-1]*1e3,'mA',None,100)
x=R['un_hot_host']; w=x['time']*1e3; C.add('Charger unplugged while the host is connected: lowest MCU rail',min(R[k]['v(v3m)'][R[k]['time']>0.02].min() for k in ('un_idle_host','un_375_host','un_full_host','un_hot_host')),'V',3.0,None); C.add('Both ports connected: current drawn from the host',np.interp(95,w,x['i(viu)'])*1e3,'mA',None,2)
f,ax=fig(2,h=2.4,sharex=False)
for a,k,u,l in ((ax[0],'un_full',110,'Cable pulled at full load'),(ax[1],'un_idle',100,'Cable pulled at idle')):
    x=R[k]; w=x['time']*1e3-u; q=(w>-5)&(w<(50 if k=='un_full' else 290))
    for n,c,m in (('v12',S[4],'+12VA'),('v5',S[3],'+5VA'),('v3',S[0],'+3V3A'),('v3m',S[2],'+3V3'),('anapg',S[1],'ANA_PG')): a.plot(w[q],x[f'v({n})'][q],color=c,label=m)
    a.set_title(l); a.set_ylabel('V')
ax[0].legend(ncol=5,loc='upper right'); ax[1].set_xlabel('Time after the cable is pulled (ms)'); save(f,'tb12_unplug','Order in which the rails fall')
# 12 V budget: supply currents at the data-sheet maximum over temperature, plus every resistor on +12VA or on a control net that is driven to 12 V as if its other end were at ground (LEDs: 2 V)
ic=dict(OPA2192=2*1.5,OPA4991=4*0.75,UCC27524=2*1.2,LM339=2.5,LM393=2.5,HEF4094_and_4053=2*0.6,gate_charge=5*25e-9*1e4*1e3); NET12=re.compile(r'\+12VA|/Channel_\d/(BCOMP|BUCK_EN|AMM_Q|SRC_Q|LOCK|OUT_EN|AMM_EN|SRC_EN|OUTG|LED_A|LED_S|AMM_G)|/ESR_\d/GQ?\d+')
rs=[l.split() for l in schematic.export() if l[0]=='R' and 'Net-_U211-A0_' not in l.replace('U311','U211').replace('U411','U211').replace('U511','U211') and sum(bool(NET12.fullmatch(x)) for x in l.split()[1:3])==1]; ires=sum((10 if '/LED_' in ' '.join(w) else 12)/bench_ohm(w[3]) for w in rs)*1e3
i12=4*sum(ic.values())+ires+4*0.6+0.6+2.5; print(f'    +12VA budget: ICs of a channel {sum(ic.values()):.1f} mA, {len(rs)} resistors and LEDs of the whole board {ires:.1f} mA, ESR registers 2.4 mA, level shifter 0.6 mA, reference comparator 2.5 mA')
C.add('+12VA load with every IC at its data-sheet maximum and every 12 V control line on',i12,'mA',None,LIM12); C.add(f'   heat in the 12 V regulator at {LIM12} mA, 15.75 V in, 11.4 V out, 6 mA ground current',(15.75-11.4)*LIM12+15.75*6,'mW',None,650)
q=R['low_vbus_do']; w=q['time']>0.105; C.add('Charger at 14.25 V, 0.25 ohm of cable, full load, and a 12 V regulator that needs 2.5 V: +12VA',q['v(v12)'][w].min(),'V',10.95,None); C.add('   ANA_PG stays good, lowest',q['v(anapg)'][w].min(),'V',3.0,None); C.add('   PG_N stays low, highest',q['v(pgn)'][w].max(),'V',None,0.4)
q=R['low_vbus_do_tol']; w=q['time']>0.105; C.add('   the same with a supervisor that trips as early as its tolerances allow: distance of +12VA to its trip level',(q['v(net__u1208a_inp)'][w]-q['v(sup_ref)'][w]).min()*1e3,'mV at the comparator',10,None); C.add('      PG_N stays low, highest',q['v(pgn)'][w].max(),'V',None,0.4); q=R['low_vbus_trip']; w=q['time']>0.105; C.add('   0.1 V less at the charger than it may give, 1 ohm of cable: the supervisor shuts the channels off cleanly, changes of PG_N after the load came',np.count_nonzero(np.diff((q['v(pg_buf)'][q['time']>0.0905]>1.65).astype(int))),'',None,1,'d')
sys.exit(0 if C.save() else 1)
