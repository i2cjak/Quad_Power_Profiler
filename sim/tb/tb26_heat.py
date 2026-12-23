"""Heat of the instrument in its closed case: power of every part from the simulated channel, copper of the KiCad board, still air. Steady cases, warm-up, faults, and what warming up does to the reading. Needs pyamg."""
import sys,os,json; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
from bench import *; from style import *
import heat, fw_rules as fw
C=Checks('tb26_heat'); K0=273.15
# ---- power of every resistor and power transistor of a channel, averaged over the last 0.5 ms of a run
PQ=[l.split() for l in CHNET.splitlines() if l.startswith('XQ') and l.split()[-1] in ('K_AON7544','K_AO3404A')]; PR=[l.split() for l in CHNET.splitlines() if l.startswith('R')]
def ohm(s): m=re.match(r'([\d.]+)(k|Meg|m)?$',s,re.I); return float(m[1])*{'k':1e3,'K':1e3,'Meg':1e6,'m':1e-3,None:1}[m[2]]
def parts(n,i,**k):
    sv=' '.join(f'v({x})' for x in sorted({x for w in PR for x in w[1:3]}|{x for w in PQ for x in w[1:4]}) if x!='0')+' '+' '.join(f'@m.{w[0].lower()}.m1[id]' for w in PQ)+' i(l201)'
    d=chan('tb26_'+n,f'BL out 0 I={i}*tanh(V(out)*30)\n' if i else 'RL out 0 1e6\n','9m',tstart='8.5m',tmax='200n',save=sv,**k); d={re.sub(r'^i\((@.*)\)$',r'\1',a):b for a,b in d.items()}; t=d['time']; v=lambda x:d[f'v({x})'] if x!='0' else 0*t; a=lambda y:float(np.trapezoid(y,t)/(t[-1]-t[0]))
    P={w[0]:a((v(w[1])-v(w[2]))**2)/ohm(w[3]) for w in PR}|{w[0][1:]:a(np.abs((v(w[1])-v(w[3]))*d[f'@m.{w[0].lower()}.m1[id]'])) for w in PQ}
    vb,il=a(v('vbuck')),abs(a(d['i(l201)'])); P={r:p for r,p in P.items() if p>1e-3}
    if k.get('mode')!='amm':                                     # pre-regulator: conduction (hot switches), 25 ns edges, dead time, own supply; 1.8 times that, which gives 90 % at 5.7 V and 1 A, a little less than TI's curve
        D=vb/15; P['U203']=1.8*((D*0.148+(1-D)*0.078)*1.35*il**2+0.5*15*il*25e-9*5e5+0.03+0.7*il*4e-8*5e5); P['L201']=0.06*1.2*il**2+0.05
    return P
J=[(parts,('s5',1.0),dict(vset=5.0)),(parts,('s08',1.0),dict(vset=0.8)),(parts,('a5',1.0),dict(mode='amm',vin=5.0)),(parts,('idle',0),dict(vset=5.0)),(parts,('bank',0.74),dict(vset=5.0))]
if os.environ.get('QPP_MESH'): CH1=json.loads(os.environ['QPP_MESH'])      # the finer run below gets the powers of this one
else:
    with ThreadPoolExecutor(5) as ex: CH1=dict(zip(('s5','s08','a5','idle','bank'),ex.map(lambda j:j[0](*j[1],**j[2]),J)))
for k,p in CH1.items(): print(f'    one channel, {k}: {sum(p.values()):.2f} W;',', '.join(f'{r} {x:.3f}' for r,x in sorted(p.items(),key=lambda q:-q[1])[:7]))
def ref(r,n): m=re.match(r'([A-Z]+)(21|2)(\d\d)$',r); return f'{m[1]}{n+1}{"1" if m[2]=="21" else ""}{m[3]}'
# supply currents at the data-sheet maximum (tb12), and the parts of the shared sheets
QUI=dict(U202=.036,U205=.015,U206=.022,U207=.022,U208=.010,U209=.080,U211=.007,U210=.036,U212=.030,U213=.030,U214=.005,U201=.002,U204=.002)
SHARED=dict(U1204=.41,U1203=.19,L1202=.04,U1205=.12,U1206=.05,U1207=.14,U1101=.20,U801=.01,U803=.02,U807=.02,U809=.02,U810=.02,U806=.01,U902=.0125,U904=.0125,U906=.0125,U908=.0125,U1208=.0125,U814=.03,U1103=.01)
S=fw.Source
def bank_worst():
    """The direct current and the bank setting with the most heat that rule 12 lets run for ever, by its own bound."""
    best=(0,)
    for v in (3.3,4.2,5.0):
        for t in np.geomspace(0.12,30,250):
            s=fw.setting(t,v)
            if not s: continue
            on=np.array([k+1 in s[0] for k in range(12)]); R,k=fw.bank(on); top=v*R/(R+fw.RPATH); mean=min(S.P_SHARE*(fw.PW[on]/k[on]).min()/top,S.P_BANK*R/top,0.95*top,R); P=k*mean**2
            if P.sum()>best[0]: best=(P.sum(),v,R,mean/R,s[0],P)
    return best
BW=bank_worst(); print(f'    hardest bank setting: {BW[1]} V, {BW[2]:.2f} ohm, {BW[3]:.2f} A, branches {BW[4]}, {BW[0]:.2f} W, hardest-worked branch {(BW[5]/fw.PW).max()*100:.0f} % of its rating')
BANKREF=[(1,),(2,),(3,),(4,),(5,39),(6,),(7,),(8,),(9,),(10,),(11,),(12,)]
def case(ch,bank=()):
    """Power by part. ch: what channels 1 to 4 do, bank: channels whose battery bank works at its hardest."""
    P=dict(SHARED)
    for n,k in enumerate(ch,1):
        for r,p in list(QUI.items())+list(CH1[k].items()): P[ref(r,n)]=P.get(ref(r,n),0)+p
        if n in bank:
            for b,p in zip(BANKREF,BW[5]):
                for x in b: P[f'R{n+5}{x:02d}']=float(p)/len(b)
    load={'s5':5.0,'s08':0.8,'a5':0,'idle':0,'bank':5.0*0.74}; own=sum(p for r,p in P.items() if not re.match('R[67]',r)); i=(own+sum(load[k] for k in ch))/15; P['Q1201']=0.047*1.4*i*i; return P
CASES={'Idle, four channels on without a load':case(['idle']*4),'Four channels, ammeter, 1 A':case(['a5']*4),'Four channels, source, 0.8 V, 1 A':case(['s08']*4),'Channel 1 alone, source, 5 V, 1 A':case(['s5']+['idle']*3),
 'Four channels, source, 5 V, 1 A':case(['s5']*4),'The same, both battery banks at the limit of rule 12':case(['bank']*2+['s5']*2,(1,2))}
FET=re.compile(r'Q[2-5](0[1-4]|09|13|14)$')
def model():
    c=heat.Case()
    for r in sorted({r for P in CASES.values() for r in P}|{'Q203','Q204','R607','R608','C247','U1208','R250','R251','R252','R253','R254','R450','R454'}):
        if FET.match(r): c.source(r,5.4,lid=95 if r[2:] in ('01','02') else None,pads=('5',))      # AOS: 5.4 K/W to the pad at most. Gap pad: 60 K/W of plastic, 35 K/W of pad
        elif re.match(r'U([2-5]|12)03$',r): c.source(r,34.4)                                       # TI: junction to board
        elif r=='U1204': c.source(r,8.0,pads=('2',))
        elif re.match(r'R[67]\d\d$|R[2-5]54$',r): c.source(r,15.0,lid=20 if r[1] in '67' else None)      # 2512: from the film through the ceramic to both ends
        elif r=='U1101': c.source(r,8.0,pads=('53',) if any(q['num']=='53' for q in c.b.parts[r]['pads']) else None)
        else: c.source(r,25.0 if r[0] in 'LC' else 40.0)
    c.build(); return c
def maker_board(p=1.0,Ta=298.15):
    """AOS states 60 K/W (typical) and at most 75 K/W for the AON7544 on 1 square inch of FR4 with 2 oz of copper in still air. The same formulas for copper, air and radiation, on that board."""
    n=51; dx=25.4e-3/n; q=np.zeros(n*n+1); q[-1]=p; i=np.arange(n*n).reshape(n,n); net=heat.Net(); g=70e-6*390+1.5e-3*0.8; net.link(i[:,:-1],i[:,1:],g); net.link(i[:-1],i[1:],g); m=slice(23,28); net.link(np.full(25,n*n),i[m,m].ravel(),1/4.5/25); T=np.full(n*n+1,Ta+40)
    for _ in range(8): a=np.zeros(n*n+1); tb=T[:-1].mean(); a[:-1]=(heat.h_out(tb,Ta,25.4e-3/4,0.54)+heat.h_out(tb,Ta,25.4e-3/4,0.27))*heat.EB/heat.EC*dx*dx; T=heat.sp.linalg.spsolve(net.matrix(n*n+1,a).tocsc(),q+a*Ta)
    return (T[-1]-Ta)/p
C.add('Check of the method: AON7544 on the test board of its maker, 60 K/W typical, 75 K/W at most',maker_board(),'K/W',50,75)
c=model(); W_={k:sum(P.values()) for k,P in CASES.items()}
def T(t,r): return t[c.src[r]]-K0
LM=['U212','U213','U312','U313','U412','U413','U512','U513','U902','U904','U906','U908','U1208','U814']   # commercial grade, 0 to 70 C
def board_at(t,r): p=c.b.parts[r]; return t[c.cu[0][int(p['y']/heat.MM),int(p['x']/heat.MM)]]-K0
R={}; HOT=list(CASES)[-1]; FULL=list(CASES)[-2]; IDLE=list(CASES)[0]; SOLO=list(CASES)[3]
def one(k,Ta): t=c.solve(CASES[k],Ta+K0); return t,c.balance
if os.environ.get('QPP_MESH'):                                      # called by the test itself with a finer grid: only the hottest case
    t,_=one(HOT,25); print('MESH',json.dumps([T(t,r) for r in ('Q401','U403','R608','U1204')]+[float(t[c.lid].max())-K0])); sys.exit(0)
fine=subprocess.Popen([sys.executable,os.path.abspath(__file__)],env=os.environ|dict(QPP_MESH=json.dumps(CH1),QPP_CELL='0.5'),stdout=subprocess.PIPE,text=True)
for k in CASES: R[k,25],bal=one(k,25); C.add(f'{k}: heat that leaves the case against heat made',bal*100,'%',99.9,100.1,'.5g') if k==list(CASES)[-1] else None
for k in (HOT,FULL): R[k,40],_=one(k,40)
def row(k,Ta):
    t=R[k,Ta]; q=lambda f:max((T(t,r),r) for r in c.src if f(r)); f=q(FET.match); u=q(lambda r:re.match(r'U([2-5]|12)03$',r)); b=q(lambda r:re.match(r'R[67]\d\d$',r)) if any(re.match('R[67]',r) for r in CASES[k]) else (float('nan'),'')
    l=max(max(board_at(t,r),T(t,r) if r in CASES[k] else 0) for r in LM); return dict(case=k,ambient=Ta,watt=W_[k],lid=float(t[c.lid].max())-K0,base=float(t[c.base].max())-K0,board=float(t[c.cu[0]].max())-K0,fet=f,buck=u,bank=b,lm=l,mcu=T(t,'U1101'),reg=T(t,'U1204'),cap=max(board_at(t,r) for r in ('C247','C347','C447','C547')))
TAB=[row(k,a) for k,a in R]
for x in TAB: print('    '+json.dumps(x,default=lambda v:v if isinstance(v,str) else round(float(v),2)))
json.dump(TAB,open(os.path.join(OUT,PRE+'tb26_table.json'),'w'),default=float)
for k in (FULL,HOT):
    x=next(q for q in TAB if q['case']==k and q['ambient']==40); n=k+', 40 C room'
    C.add(n+': hottest point of the case',x['lid'],'C',None,70); C.add(f'   hottest transistor ({x["fet"][1]}, 150 C allowed)',x['fet'][0],'C',None,150); C.add(f'   hottest converter ({x["buck"][1]}, 125 C allowed)',x['buck'][0],'C',None,125)
    if k==HOT: C.add(f'   hottest battery resistor, film ({x["bank"][1]}, 155 C allowed)',x['bank'][0],'C',None,155)
    C.add('   12 V regulator (125 C allowed)',x['reg'],'C',None,125); C.add('   MCU (105 C allowed)',x['mcu'],'C',None,105); C.add('   capacitors at VIN (105 C allowed)',x['cap'],'C',None,105); print(f'    warmest LM339 or LM393 in a 40 C room: {x["lm"]:.1f} C at the board; their makers give 0 to 70 C of air')
x=json.loads(fine.communicate()[0].split('MESH')[1]); y=[T(R[HOT,25],r) for r in ('Q401','U403','R608','U1204')]+[float(R[HOT,25][c.lid].max())-K0]; C.add('Hottest case with cells of 0.5 mm instead of 1 mm: largest change of a temperature (transistor, converter, resistor, regulator, lid)',max(abs(a-b) for a,b in zip(x,y)),'K',None,5)
hot25=next(q for q in TAB if q['case']==HOT and q['ambient']==25); C.add(f'{HOT}, 25 C room: hottest point of the case',hot25['lid'],'C',None,60)
# highest room temperature at which the LM339 and LM393 stay inside 70 C: the rise hardly depends on the room
def room(k): x25,x40=(next(q for q in TAB if q['case']==k and q['ambient']==a)['lm'] for a in (25,40)); return 25+(70-x25)*15/(x40-x25)
ROOM={k:room(k) for k in (FULL,HOT)}
for k in ROOM: C.add(f'{k}: highest room temperature with every LM339 and LM393 at 70 C or less',ROOM[k],'C',30,None)
# ---- what warming up does to the reading: parts that set the accuracy of channel 1, against idle
SENSE=[r for n in (2,3,4,5) for r in (f'R{n}50',f'R{n}51',f'R{n}52',f'R{n}53',f'R{n}54',f'U{n}02',f'U{n}05')]+['U801']
for r in SENSE:
    if r not in c.src: c.src[r]=None
def sense(t,r): return board_at(t,r) if c.src[r] is None or r[0]=='R' and not r.endswith('54') else T(t,r)
RISE={k:{r:sense(R[k,25],r)-sense(R[IDLE,25],r) for r in SENSE} for k in (SOLO,FULL,HOT)}
WARM=25   # K, what tb14 takes
for k,d in RISE.items():
    if k==SOLO: continue
    r=max(d,key=d.get); C.add(f'{k}: warm-up of the amplifiers, their resistors, the reference and the shunts against idle, warmest ({r})',d[r],'K',None,WARM)
d=RISE[SOLO]; own=max(d[r] for r in ('U202','U205')); mcu=T(R[SOLO,25],'U1101')-T(R[IDLE,25],'U1101'); C.add(f'{SOLO}: warm-up of its amplifiers',own,'K',None,WARM); C.add('   while the MCU, whose thermometer rule 17 uses, warms up by',mcu,'K',None,5); C.add('   amplifiers of channels 2 to 4',max(v for r,v in d.items() if r[0]=='U' and r[1] in '345'),'K',None,5)
c.src={r:k for r,k in c.src.items() if k is not None}
# ---- warm-up from cold
TM=[60,180,360,600,900,1500,2400,3600,5400,7200,10800]; t0=np.full(c.n,25+K0); WU=c.run(CASES[HOT],25+K0,t0,TM); lid=[float(x[c.lid].mean())-K0 for x in WU]; end=float(R[HOT,25][c.lid].mean())-K0; f=(np.array([25]+lid)-25)/(end-25); t63,t90=(float(np.interp(p,f,[0]+TM)) for p in (0.632,0.9))
C.add('Warm-up from cold: 63 % of the final temperature after',t63/60,'min',10,120); C.add('   90 % after',t90/60,'min',20,300)
# ---- faults on top of the hottest steady state in a 40 C room
def pulse(r,p,ts):
    P=dict(CASES[HOT]); P[r]=P.get(r,0)+p; return [T(x,r) for x in c.run(P,40+K0,R[HOT,40],ts)]
a=pulse('Q203',3.6,[1e-3,2e-3,5e-3,1e-2,2e-2,5e-2]); C.add('Ammeter shorted: 3.6 W in one pass transistor for 50 ms, six times as long as until the latch opens: junction',a[-1],'C',None,150)
a=pulse('R607',3.9,[2e-2,5e-2,0.1,0.2,0.4]); C.add('Short behind the 6.2 ohm branch: 3.9 W for 0.4 s, until the firmware ends it (tb20): film',a[-1],'C',None,155)
a=pulse('R608',2.2,[5e-2,0.1,0.25,0.5,1.0]); C.add('Short behind the 12 ohm branch: 2.2 W more for 1 s: film',a[-1],'C',None,155)
json.dump(dict(solo=[own,mcu],rise={k:{r:round(v,2) for r,v in d.items()} for k,d in RISE.items()},t63=t63,t90=t90,bank=[float(BW[0]),BW[1],float(BW[2]),float(BW[3])],room=ROOM,warm=[TM,lid]),open(os.path.join(OUT,PRE+'tb26_extra.json'),'w'))
# ---- pictures
f,ax=plt.subplots(2,1,figsize=(8.2,9.6)); t=R[HOT,25]
for a,i,l in ((ax[0],c.cu[0],'Board, top copper'),(ax[1],c.lid,'Lid, seen from above')):
    y=t[i]-K0; e=[0,238,0,135] if i is c.cu[0] else [heat.OX,heat.OX+248,heat.OY,heat.OY+143]; m=a.imshow(y,origin='lower',extent=e,cmap='inferno',interpolation='bilinear'); a.set_title(l); a.grid(False); a.set_xlabel('mm from the left'); a.set_ylabel('mm from the front'); plt.colorbar(m,ax=a,shrink=0.85,label='°C')
save(f,'tb26_map',f'Hottest permitted use, {W_[HOT]:.1f} W of heat, 25 °C room')
f,ax=fig(1,h=2.8); ax[0].plot([0]+[x/60 for x in TM],[25]+lid,'o-',color='#257de0'); ax[0].axhline(end,color=LIM,lw=1); ax[0].set_xlabel('Time (min)'); ax[0].set_ylabel('Lid, mean (°C)'); save(f,'tb26_warmup','Warm-up from cold, hottest permitted use, 25 °C room')
sys.exit(0 if C.save() else 1)
