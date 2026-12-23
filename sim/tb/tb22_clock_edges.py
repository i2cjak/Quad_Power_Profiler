"""The clocks ADC_SCK and RCLK and the convert signal CNV as the board really carries them: every piece of line with the impedance that its reference gives it (ground, VSYS, or no copper in the next layer), every layer change, every input on its place.
The edges must pass the input thresholds once, at every receiver, for a fast and a slow driver. The serial data runs the same way, through the resistor of each hop: a chip must have taken the old bit before the new one arrives, although its threshold may differ from that of the chip before it, and the new bit must be there in time.
sim/models/clock_lines.json comes from the saved board (boards/quad_power_profiler/plan/clock_lines.py)."""
import sys,os; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
from qsim import *; from style import *
import json
from scipy.sparse import lil_matrix; from scipy.sparse.linalg import spsolve
C=Checks('tb22_clock_edges'); BOARD=json.load(open(os.path.join(ROOT,'models/clock_lines.json'))); D,VAL=BOARD['nets'],BOARD['values']
# ---- impedance of a 0.15 mm track from the fields: 4 layers, 0.21 mm prepreg (er 4.4), 1.065 mm core (er 4.5), 35 um outer and 15 um inner copper, 20 um solder mask (er 3.8)
def line(ref,s=None):
    """ref: the plane of the next layer is there; s: distance of ground copper beside the track, None: none. Returns impedance (ohm) and delay (ps/mm)."""
    h=0.0175; W,Hh=5.0,3.2; nx,ny=int(W/h)+1,int(Hh/h)+1; j1=int(round(1.2/h)); j2=j1-0
    # y: 0 = far plane (In1), 1.065 core, 15 um, 0.21 prepreg, then the track
    yc=1.065+0.015; yt=yc+0.21; X=np.arange(nx)*h-W/2; Y=np.arange(ny)*h; ground=np.zeros((nx,ny),bool); ground[:,0]=ground[0]=ground[-1]=ground[:,-1]=True
    if ref: ground[:,(Y>=1.065-h/2)&(Y<yc+h/2)]=True
    top=(Y>=yt-h/2)&(Y<=yt+0.035+h/2); sig=np.zeros_like(ground); sig[np.ix_(np.abs(X)<=0.075+1e-9,top)]=True
    if s: ground[np.ix_(np.abs(X)>=0.075+s-1e-9,top)]=True
    ym=(Y[:-1]+Y[1:])/2; er=np.where(ym<1.065,4.5,np.where(ym<yt,4.4,np.where(ym<yt+0.055,3.8,1.0)))
    def cap(e):
        idx=-np.ones((nx,ny),int); fr=~(ground|sig); idx[fr]=np.arange(fr.sum()); n=int(fr.sum()); from scipy.sparse import coo_matrix
        I,J=np.where(fr); r=[];c=[];v=[]; b=np.zeros(n); dia=np.zeros(n); eh=np.r_[e[0],(e[:-1]+e[1:])/2,e[-1]]; k=idx[I,J]
        for di,dj in ((1,0),(-1,0),(0,1),(0,-1)):
            w=eh[J] if di else e[J] if dj==1 else e[J-1]; a,q=I+di,J+dj; dia+=w; t=idx[a,q]; m=t>=0; r.append(k[m]); c.append(t[m]); v.append(-w[m]); b+=w*sig[a,q]
        A=coo_matrix((np.concatenate(v+[dia]),(np.concatenate(r+[k]),np.concatenate(c+[k]))),shape=(n,n)).tocsc(); u=np.zeros((nx,ny)); u[sig]=1; u[fr]=spsolve(A,b)
        q=0.0; I,J=np.where(sig)
        for di,dj in ((1,0),(-1,0),(0,1),(0,-1)): w=eh[J] if di else e[J] if dj==1 else e[J-1]; q+=(w*(1-u[I+di,J+dj])).sum()
        return q*8.854e-12
    c1,c0=cap(er),cap(np.ones_like(er)); return 1/(2.998e8*np.sqrt(c1*c0)),np.sqrt(c1/c0)/0.2998
ZG,TG=line(True); ZP,TP=line(True,0.2); ZN,TN=line(False); ZQ,TQ=line(False,0.2)
print(f'    impedance over a plane {ZG:.0f} ohm ({TG:.2f} ps/mm), with ground 0.2 mm beside it {ZP:.0f} ohm; without a plane in the next layer {ZN:.0f} ohm ({TN:.2f} ps/mm), {ZQ:.0f} ohm with ground beside it')
CIN={'U803':8e-12,'U807':8e-12,'U809':8e-12,'U810':8e-12}   # input of a converter, F (5 typical); shift registers 5 pF (1.7 typical), test and pull-down parts nothing
def net(n,zs,cin):
    """Netlist of a net: line pieces of at most 3 mm as L and C (18 ps, the fastest edge takes 800), 1 nH and 0.5 pF for a layer change, 3 nH more in series where the return current has to change between GND and VSYS, 1.5 nH where a gap begins or ends. cin(part): capacitance of an input."""
    c=D[n]; o=[]; k=[0]; nm=lambda i:f'n{i}'
    at={}   # what lies under the line at a node, as far as the pieces before have told
    for j,(a,b,r) in enumerate(c['lines']):
        p=nm(a); last=at.setdefault(a,r[0][0]); end=at.setdefault(b,r[-1][0]); r=[*r,(end,1e-3)] if end!=r[-1][0] else r
        for w,L in r:
            z,t=(zs[1],TN) if w=='gap' else (zs[0],TG)
            for m in range(max(1,int(np.ceil(L/3)))):
                k[0]+=1; q=f'p{k[0]}'; td=L*t*1e-12/max(1,int(np.ceil(L/3))); ex=0 if last==w else 3e-9 if 'VSYS' in (w,last) else 1.5e-9; last=w
                o+=[f'L{k[0]} {p} {q} {z*td+ex:.4g}',f'CA{k[0]} {p} 0 {td/z/2:.4g}',f'CB{k[0]} {q} 0 {td/z/2:.4g}']; p=q
        o.append(f'RK{j} {p} {nm(b)} 1m')
    for j,(a,b,_) in enumerate(c['vias']): o+=[f'LV{j} {nm(a)} {nm(b)} 1n',f'CV{j} {nm(b)} 0 0.5p']
    for j,(a,b) in enumerate(c['joins']): o.append(f'RJ{j} {nm(a)} {nm(b)} 1m')
    for p,a in c['pins'].items():
        r,q=p.split('.'); o.append(f'RP_{r}_{q} {nm(a)} {p.replace(".","_").lower()} 1m')
        if r[0]=='U': o.append(f'C_{r}_{q} {p.replace(".","_").lower()} 0 {cin(r):.4g}')
    return o
big=lambda r:CIN.get(r,5e-12); small=lambda r:0.4*big(r)
SRC={n:(b+'.2',VAL[a],VAL[b],VAL[c]) for n,a,b,c in (('/ADC_SCK','R1105','R1129','C1115'),('/CNV','R1119','R1127','C1113'),('/RCLK','R1120','R1128','C1114'))}   # start of the line, resistor at the buffer, resistor into the line, capacitor between them
LV=(0.99,1.15,1.35,1.65,1.95,2.15,2.31)
def edges(n,zs,mode):
    """mode 0: slow 74LVC244A (30 ohm, 2.5 ns), capacitor +5 %, 1: fast (8 ohm, 0.8 ns), capacitor -5 %, 2: the same into small input capacitors. One period of 12.8 MHz, both edges. Times at which each input passes the levels LV."""
    ro,tr=((30,2.5e-9),(8,0.8e-9),(8,0.8e-9))[mode]; H=39.06e-9; pins=[p for p in D[n]['pins'] if p[0]=='U']; st,r1,r2,cs=SRC[n]
    d=run(PRE+f'tb22_{n.strip("/").lower()}_{mode}_{zs[0]:.0f}_{zs[1]:.0f}',f'VD d 0 pulse(0 3.3 5n {tr} {tr} {H-tr} {2*H})\nRD d d2 {ro}\nR1 d2 src {r1}\nC1 src 0 {cs*(1.05 if mode==0 else 0.95):.4g}\nR2 src {st.replace(".","_").lower()} {r2}\n'+'\n'.join(net(n,zs,small if mode==2 else big))+f'\n.options reltol=1e-4\n.tran 50p {5e-9+2*H+30e-9} 0 100p\n.save v(d) v(src) '+' '.join(f'v({p.replace(".","_").lower()})' for p in pins)+'\n',refs=False)[0]
    t=d['time']; o={}
    for p in pins:
        v=d[f'v({p.replace(".","_").lower()})']; r={}
        for up,(a,b) in (('up',(5e-9,5e-9+H)),('down',(5e-9+H,5e-9+2*H))):
            s=(t>=a)&(t<=b); x=v[s] if up=='up' else 3.3-v[s]; tt=t[s]-a
            def cr(lv):
                k=np.argmax(x>lv); assert k>0 or x[0]>lv,(n,p,up,lv); return float(tt[k-1]+(lv-x[k-1])/(x[k]-x[k-1])*(tt[k]-tt[k-1])) if k else 0.0
            i0,i1=np.argmax(x>0.99),np.argmax(x>2.31); w=x[i0:i1+1]; back=float((np.maximum.accumulate(w)-w).max()); after=float(x[i1:].min())   # how far the edge turns back between the thresholds, and how low it comes afterwards
            c=[cr(q) for q in LV]; r[up]=dict(cr=c if up=='up' else c[::-1],first=c[0],mid=c[3],last=c[-1],back=back,after=after,over=float(x.max()-3.3),slope=c[-1]-c[0])   # cr is always sorted by the level at the pin
        o[p]=r
    return o
DRV={0:(15,1e-9),1:(60,3e-9),2:(15,1e-9),3:(30,2e-9)}   # output of a chip in the data chain: ohm, s
def data(k,drv,r,rcv,zs,c_):
    """One hop of the serial data: the output drv, its line, the resistor r at its place, the line to the input rcv. Case 0, earliest: strong fast driver, resistor -5 %, 1.4 pF at the input (converter 3), lines -10 %. Cases 1 to 3, latest: slow, fast and middle driver, resistor +5 %, 5 pF (10), lines as they are.
    Returns when the input first leaves the old level by 0.99, 1.15 and 1.35 V (case 0, three times: how early a chip can take the bit for the new one depends on its own threshold), or when it is past 0.99 and 2.31 V at last, however often it rings back before. No clamp diode at the input: that would only damp."""
    late=c_>0; ro,tr=DRV[c_]; a=next(n for n in D if drv in D[n]['pins']); b=next(n for n in D if rcv in D[n]['pins']); c=(lambda q:10e-12 if q in CIN else 5e-12) if late else (lambda q:3e-12 if q in CIN else 1.4e-12); z=zs if late else (zs[0]/0.9,zs[1]/0.9); nn=lambda p:p.replace('.','_').lower(); H=60e-9
    sub=lambda nm,n,ps:[f'.subckt {nm} '+' '.join(nn(p) for p in ps)]+net(n,z,c)+[f'CP{i} {nn(p)} 0 0.15p' for i,p in enumerate(ps)]+['.ends']   # 0.15 pF for a pad
    if a==b: t=sub('la',a,(drv,rcv))+[f'Xa o {nn(rcv)} la']
    else: ra,rb=(next(p for p in D[n]['pins'] if p[0]=='R') for n in (a,b)); t=sub('la',a,(drv,ra))+sub('lb',b,(rb,rcv))+['Xa o ra la',f'RS ra rb {r*(1.05 if late else 0.95):.5g}','CS ra rb 0.04p',f'Xb rb {nn(rcv)} lb']
    d=run(PRE+f'tb22_data{k}_{zs[0]:.0f}_{zs[1]:.0f}_{c_}',f'VD d 0 pulse(0 3.3 5n {tr} {tr} {H-tr} {2*H})\nRD d o {ro}\n'+'\n'.join(t)+f'\n.options reltol=1e-4\n.tran 50p {5e-9+2*H} 0 50p\n.save v({nn(rcv)})\n',refs=False)[0]
    t=d['time']; v=d[f'v({nn(rcv)})']; o=[]
    for a0,x in ((5e-9,v),(5e-9+H,3.3-v)):
        q=(t>=a0)&(t<=a0+H-1e-9); y=x[q]; low=np.where(y<2.31)[0]; o.append(float(t[q][low[-1]]-a0)*1e9 if late else [float(t[q][np.argmax(y>l)]-a0)*1e9 for l in LV[:3]])
    return max(o) if late else np.min(o,0)
# hop, driver, resistor, receiver, its clock pin and the clock pin of the driver, edge that shifts and takes; converters: TPC5161, registers: SN74LV165A
HOPS=[('U803.7','R832','U807.9','U803.8','U807.8','down'),('U807.7','R833','U809.9','U807.8','U809.8','down'),('U809.7','R834','U810.9','U809.8','U810.8','down'),('U802.9','R835','U804.10','U802.2','U804.2','up'),('U804.9','R836','U813.10','U804.2','U813.2','up'),('U813.9','R837','U909.10','U813.2','U909.2','up'),('U909.9','R966','U910.10','U909.2','U910.2','up'),('U810.7','R838','U802.10','U810.8','U802.2',None)]
ZS=[(ZG,ZN),(ZP,ZN),(ZG,1.2*ZN)]; J=[(n,i,m) for n in SRC for i in range(3) for m in (0,1,2)]; JD=[(k,i,l) for k in range(len(HOPS)) for i in range(3) for l in DRV]
A=pmap([(edges,(n,ZS[i],m)) for n,i,m in J]+[(data,(k,HOPS[k][0],VAL.get(HOPS[k][1],0),HOPS[k][2],ZS[i],l)) for k,i,l in JD],int(os.environ.get('QPP_JOBS',10)))
for v in A:
    if isinstance(v,Exception): raise v
R=dict(zip(J,A)); W=dict(zip(JD,A[len(J):])); SCK=[r for (n,_,_),r in R.items() if n=='/ADC_SCK']
for n in SRC:
    q=[(p,e,m,i,r[p][e]) for (a,i,m),r in R.items() if a==n for p in r for e in ('up','down')]; f=lambda k,g:g(q,key=lambda x:x[4][k])
    a=f('back',max); C.add(f'{n[1:]}, 3 drivers, 3 sets of impedances, all receivers: an edge turns back between the input thresholds (0.99 and 2.31 V) by at most',a[4]['back']*1e3,'mV',None,100); print('    worst:',a[:4])
    a=f('after',min); C.add('   lowest level after the edge has passed 2.31 V',a[4]['after'],'V',2.2,None)
    a=f('slope',max); C.add('   longest time between the thresholds',a[4]['slope']*1e9,'ns',None,16); a=f('over',max); C.add('   overshoot beyond the supply (a clamp diode in every input takes it)',a[4]['over'],'V',None,0.5); a=f('last',max); C.add('   latest arrival after the driver switches',a[4]['last']*1e9,'ns',None,25)
# ---- hold and set-up of every hop. The thresholds of the clock and data inputs are taken anywhere between 1.35 and 1.95 V, a different one in every chip and pin; the slow edge of the clock turns that into time.
# That band is an assumption (half the supply, 1.65 V, is typical): the makers only promise a low below 0.99 V and a high above 2.31 V. The checks after the hops repeat the sums for wider bands
later=lambda a,b,e,lo=2,hi=4:max(r[b][e]['cr'][j]-r[a][e]['cr'][i] for r in SCK for i in range(lo,hi+1) for j in range(lo,hi+1))*1e9; T=1e3/12.8
SPEC={'down':(3.5,23,0.5,0),'up':(1.0,18,0.0,6)}   # shortest and longest time from the clock to new data, hold and set-up of the next chip (TPC5161; SN74LV165A at 3.3 V)
for k,(d,r,q,ca,cb,e) in enumerate(HOPS):
    a,b=d.split('.')[0],q.split('.')[0]; mn=min(W[k,i,0][2] for i in range(3)); mx=max(W[k,i,l] for i in range(3) for l in (1,2,3))
    if e:
        dmin,dmax,hold,su=SPEC[e]; sk=later(ca,cb,e); C.add(f'{a} to {b} through {r}, {VAL[r]/1e3:g} k: data arrives later by at least',mn,'ns',1.0,None)
        C.add('   clock at the receiver later than at the sender by at most, any thresholds from 1.35 to 1.95 V',sk,'ns',None,6); C.add('   hold margin',dmin+mn-hold-sk,'ns',0.5,None)
        C.add('   set-up margin at 12.8 MHz, data at a safe level (0.99 and 2.31 V)',T-dmax-mx-su-later(cb,ca,e),'ns',5,None)
    else:   # the last converter puts its bit out on the falling edge, the first register takes it on the rising edge
        w2=max(R_['U802.2']['up']['cr'][i]-R_['U810.8']['down']['cr'][j] for R_ in SCK for i in (2,3,4) for j in (2,3,4))*1e9; w=max(r_['U810.8']['down']['cr'][i]-r_['U802.2']['up']['cr'][j] for r_ in SCK for i in (2,3,4) for j in (2,3,4))*1e9; C.add(f'U810 to U802 through {r}, {VAL[r]:g} ohm (SDO4, half a period): data settled after the output changes, latest of three drivers',mx,'ns',None,6); C.add('   the same with 1 mohm in place of the resistor (the line rings)',max(data(90+l,d,1e-3,q,ZS[0],l) for l in (1,2,3)),'ns',8,None); C.add('   set-up margin at 12.8 MHz',T/2-23-6-mx-w,'ns',2,None); C.add('   hold margin (the other half)',T/2+3.5+mn-w2,'ns',20,None)
RX=1e3/128; rcq=0.7*(22+60)*20e-12*1e9   # one core clock of the MCU (IFTIMING.RXDELAY = 3 against its reset value 2); 22 ohm and the driver into 20 pF
def spread(lo,hi):
    """Hold and set-up margin of all nine transfers when every threshold, of clock and of data, of single pins lies anywhere from LV[lo] to LV[hi], and every other figure is at its worst: the seven hops on the same edge, the last converter to the first register (half a period), the last register to the MCU."""
    o=[]
    for k,(d,r,q,ca,cb,e) in enumerate(HOPS):
        mn=min(W[k,i,0][lo] for i in range(3)); mx=max(W[k,i,l] for i in range(3) for l in (1,2,3)); n=f"{d.split('.')[0]} to {q.split('.')[0]}"
        if e: dmin,dmax,hold,su=SPEC[e]; o.append((n,dmin+mn-hold-later(ca,cb,e,lo,hi),T-dmax-mx-su-later(cb,ca,e,lo,hi)))
        else:
            z=range(lo,hi+1); u8,u2=[r_['U810.8']['down']['cr'] for r_ in SCK],[r_['U802.2']['up']['cr'] for r_ in SCK]
            o.append((n,T/2+3.5+mn-max(b_[i]-a_[j] for a_,b_ in zip(u8,u2) for i in z for j in z)*1e9,T/2-23-6-mx-max(a_[i]-b_[j] for a_,b_ in zip(u8,u2) for i in z for j in z)*1e9))
    u=[r_['U910.2']['up']['cr'] for r_ in SCK]; o.append(('U910 to the MCU',1.5+min(x[lo] for x in u)*1e9+1+0.7-RX,T-5.9-max(x[hi] for x in u)*1e9-18-rcq-5.5-34+RX)); return o
BANDS=((2,4),(1,5),(0,6)); SP=[spread(*q) for q in BANDS]; print('    hold / set-up margin (ns) with thresholds of single pins, clock and data, anywhere from 1.35 to 1.95 | 1.15 to 2.15 | 0.99 to 2.31 V')
for z in zip(*SP): print(f'    MARGIN {z[0][0]}: '+' | '.join(f'{h:.2f} / {u:.2f}' for _,h,u in z))
# The makers do not say how far the thresholds of real chips lie apart, so none of this is a guarantee. In the narrow band every transfer has to work; for the wider ones the figures say how far a pair of extreme chips could miss, which only the pattern test of the finished board (DESIGN.md, rule 13) can show
C.add('Every threshold, clock and data, from 1.35 to 1.95 V (assumed for real chips): least hold margin of the nine transfers',min(x[1] for x in SP[0]),'ns',0.5,None); C.add('   least set-up margin',min(x[2] for x in SP[0]),'ns',2,None)
for q,z,l1,l2 in (('1.15 to 2.15 V',SP[1],-1,-3),('0.99 to 2.31 V, all that the makers allow',SP[2],-4,-5)):
    w=min(z,key=lambda x:x[1]); C.add(f'Thresholds from {q}: least hold margin (negative: such a pair of chips would shift a bit; {w[0]})',w[1],'ns',l1,None); w=min(z,key=lambda x:x[2]); C.add(f'   least set-up margin ({w[0]})',w[2],'ns',l2,None)
# ---- back into the MCU: SCK leaves P2, passes U1103, reaches U910; its bit goes through R965, U1104 and into P2.04. IFTIMING.RXDELAY = 3 takes each bit one core clock (7.8 ns) later than the reset value 2
u=[r['U910.2']['up']['cr'] for r in SCK]; g=min(x[2] for x in u)*1e9; h=max(x[4] for x in u)*1e9; 
C.add('Clock at U910 after U1103 switches, 1.35 to 1.95 V: earliest',g,'ns',3,None); C.add('   latest',h,'ns',None,16)
C.add('Last register to the MCU with RXDELAY = 3: set-up margin (U1103 5.9 ns, register 18, U1104 5.5, MCU 34)',T-5.9-h-18-rcq-5.5-34+RX,'ns',5,None); C.add('   hold margin (least delays of U1103 1.5 ns, register 1, U1104 0.7; MCU 0)',1.5+g+1+0.7-RX,'ns',0.3,None)
u=[(r[p]['up']['cr'][i]*1e9) for (n,_,m),r in R.items() if n=='/CNV' for p in ('U803.6','U807.6','U809.6','U810.6') for i in (3,)]; v=[max(x)-min(x) for x in [[r[p]['up']['cr'][3]*1e9 for p in ('U803.6','U807.6','U809.6','U810.6')] for (n,_,m),r in R.items() if n=='/CNV']]; C.add('CNV: the four converters start within, same threshold',max(v)*1e3,'ps',None,2000)
v=max(r[p]['up']['cr'][i]-r[q]['up']['cr'][j] for (n,_,_),r in R.items() if n=='/CNV' for p in ('U803.6','U807.6','U809.6','U810.6') for q in ('U803.6','U807.6','U809.6','U810.6') for i in (2,3,4) for j in (2,3,4)); C.add('   thresholds from 1.35 to 1.95 V',v*1e9,'ns',None,10)
sys.exit(0 if C.save() else 1)
