"""Current-sense amplifier with TI macromodels: gain, bandwidth, noise, common-mode error, compact-model check."""
import sys,os; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
from bench import *; from style import *
C=Checks('tb01_afe_ti')
import static   # the amplifier parts are taken from the KiCad channel sheet
def ckt(ti,name,body):
    return run(PRE+name,static.afe(ti).replace(' vs ',' vsns ')+body,refs=False)
def afe(name,vcm,vb,ti,an,save='.save v(ina) v(adc)'):
    return ckt(ti,name,f'''
VS vsns 0 {vcm}
VB vreg vsns dc {vb} ac 1
.options gmin=1e-12
{an}
{save}
''')
f,ax=fig(2,h=2.4)
bw={}
for ti,lab,c in ((True,'TI macromodels',S[0]),(False,'Compact models used for long transients',S[1])):
    d=afe('tb01_ac_ti' if ti else 'tb01_ac_compact',3.3,0.03,ti,'.ac dec 50 100 10meg')[0]; fr=d['frequency'].real; m=np.abs(d['v(adc)']); ph=np.unwrap(np.angle(d['v(adc)']))*57.2958
    bw[ti]=np.interp(-m[0]/2**.5,-m,fr); ax[0].semilogx(fr,20*np.log10(m),color=c,label=lab); ax[1].semilogx(fr,ph,color=c)
    if ti: g0=m[0]
ax[0].set_ylabel('Gain (dB)'); ax[0].legend(loc='lower left'); ax[1].set_ylabel('Phase (deg)'); ax[1].set_xlabel('Frequency (Hz)'); ax[0].set_ylim(-40,40)
save(f,'tb01_afe_response','Current-sense amplifier, shunt voltage to ADC input')
C.add('Gain, shunt voltage to ADC',g0,'V/V',50.2,51.2); C.add('-3 dB bandwidth, TI models',bw[True]/1e3,'kHz',60,200); C.add('Compact/TI bandwidth ratio',bw[False]/bw[True],'',0.8,1.25)
# noise referred to the shunt
n=ckt(True,'tb01_noise','''
VS vsns 0 3.3
VB vreg vsns dc 0.0002 ac 1
.noise v(adc) vb dec 50 0.1 2meg
''')
sp=[p for p in n if 'frequency' in p][0]; k=[x for x in sp if 'onoise_spectrum' in x][0]; fr=sp['frequency'].real; e=np.abs(sp[k])
rti=e/g0; full=np.sqrt(np.trapezoid(rti**2,fr)); adcn=1.25e-6*0.6  # ADC transition noise about 0.6 LSB
tot=np.hypot(full,adcn)
f,ax=fig(1,h=2.8); ax[0].loglog(fr,rti*1e9,color=S[0]); ax[0].set_ylabel('nV/√Hz at the shunt'); ax[0].set_xlabel('Frequency (Hz)'); save(f,'tb01_noise','Input-referred noise density')
C.add('Noise per sample at the shunt (full bandwidth)',tot*1e6,'uV rms',None,12)
C.add('Noise per sample, lowest range (1 kohm)',tot/1000*1e9,'nA rms',None,100)
x=np.logspace(-1,np.log10(50),200); lf=np.interp(x,fr,rti); C.add('Noise after 10 ms averaging, lowest range',np.sqrt(np.trapezoid(lf**2,x))/1000*1e9,'nA rms',None,10)
C.add('ADC step on the lowest range',4.096/65536/g0/1000*1e9,'nA',None,100)
r=[];v=[0.8,1.8,3.3,5.0]
for x in v:
    d=afe(f'tb01_cm_{x}'.replace('.','p'),x,0.05,True,'.op')[0]; r.append((d['v(ina)'][0]-0.2)/0.05)
C.add('Gain spread across 0.8-5.0 V output',(max(r)-min(r))/np.mean(r)*100,'%',None,0.5)
d=ckt(True,'tb01_overload','''
VS vsns 0 5
VB vreg vsns pulse(0.03 0.75 3u 50n 50n 8u 100u)
CVX vreg 0 10p
.options method=gear reltol=2e-3 abstol=1e-9 vntol=2e-5 chgtol=1e-13 cshunt=1e-14
.tran 20n 30u 0 50n
.save v(ina) v(adc) v(vreg)
''')[0]
t=d['time']*1e6; a=d['v(adc)']; fin=a[-1]; late=t>11.1; ts=t[late][np.where(np.abs(a[late]-fin)>0.001*1.52)[0][-1]]-11.1
C.add('ADC input maximum in overload',a.max(),'V',None,5.05); C.add('ADC input minimum in overload',a.min(),'V',-0.05,None); C.add('Recovery from 0.75 V overload to 0.1 %',ts,'us',None,20)
f,ax=fig(1,h=2.8); ax[0].plot(t,a,color=S[0]); limit(ax[0],5.0,'+5VA supply'); ax[0].set_ylabel('ADC input (V)'); ax[0].set_xlabel('Time (us)'); save(f,'tb01_overload','ADC input during a 0.75 V shunt overload at 5 V output')
sys.exit(0 if C.save() else 1)
