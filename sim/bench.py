"""Channel-level test bench: the channel as drawn in KiCad, started at its operating point (or cold), then the requested load. Used by most testbenches."""
from qsim import *
import schematic, functools, hashlib, threading, fw_rules
_LOCK={}; _GUARD=threading.Lock()
SCH=True; CHN=int(CH); CHNET,BUCK=schematic.channel_netlist(CHN)   # QPP_CHANNEL: which of the four copies
def node(ref,k=1):
    """Net on pin k of a channel 1 part, for example node('C226'), whichever copy of the channel is simulated."""
    m=re.match(r'([A-Z]+)(\d)(\d+)$',ref); r=f'{m[1]}{CHN+1}{m[3]}'
    return next(l.split()[k] for l in CHNET.splitlines() if l.split()[0]==r)
C26=node('C226')   # the integrator node, for the pre-charged start
RS=[1000,82,6.8,0.56,0.05]; GAIN=(2/3)*76; VOFS=0.2; RSW=2*4.1e-3   # RSW: the two output FETs
def vdac(v): return (v/1.5-VOFS*10/797)*797/787          # setpoint seen by the DAC, burden-compensation offset removed
def amm_dac(vin,vstart=None):
    """DAC voltage in ammeter mode: rule 7 keeps the setpoint at 1.06 times the highest voltage of the supply plus 0.12 V as long as the channel is on. The supply is what the test connects, up to 5.25 V."""
    x=[float(q) for q in re.findall(r'[-\d.e]+',vin[vin.index('(')+1:])][1::2] if isinstance(vin,str) else [float(vin)]
    u=max(x+([] if vstart is None else [float(vstart)])); return vdac(1.06*(min(u,5.25) if u>0 else 5.0)+0.12)
CLOCKS='VCK rclk 0 pulse(0 3.3 0.2u 5n 5n 2.45u 5u)\nVDS dstb 0 pulse(0 3.3 14.5u 5n 5n 5u 20u)\n'
def supplies(off,refs=None):
    """Rails, reference taps and clocks. off: no supplies and no clocks, only the protection diodes of the ICs and the loads left on the rails."""
    t='\n'.join(l for l in open(os.path.join(ROOT,'models',refs or ('refs_off.inc' if off else 'refs.inc'))).read().splitlines() if not l.startswith('.'))
    return t+('\nROFF_vsys vsys 0 1k\nVCK rclk 0 0\nVDS dstb 0 0\n' if off else '\nVSYS vsys 0 15\n'+CLOCKS)
def lib(off): return '.include ../models/kicad.lib\n' if not off else '.global v12 v5 v3\n.include ../models/devices_off.lib\n.include ../models/kicad.lib\n'
def unit(s): return float(s[:-1])*{'n':1e-9,'u':1e-6,'m':1e-3}[s[-1]]
def at0(x):
    """A waveform's value at time 0."""
    if not isinstance(x,str): return float(x)
    m=re.match(r'pwl\(0 (\S+)',x); return float(m.group(1)) if m else float(x)
@functools.lru_cache(None)
def settled(vin,vd,bc,oe,net):
    """Every node voltage of an unloaded channel 9 ms after AMM_EN went on with this VIN, as .ic lines: the start delay is over and all filters rest. Kept in out/ for the other test files."""
    text=supplies(False)+f'''VBE bucken 0 0\nVLK lock 0 0\n{lib(False)}VIN0 vin0 0 {vin}\nRVIN vin0 vin 0.05\nRVB vin 0 1meg\nVD vdac 0 {vd}\nVS srcq 0 0\nVA ammq 0 12\nVOE outen 0 {oe}\nVB bcsel 0 {bc}
{net}\nVIS vs viso 0\nCDUT out 0 1u\n.options method=gear reltol=2e-3 abstol=1e-10 vntol=1e-5 itl4=60 cshunt=1e-14\n'''
    h=hashlib.sha256((text+open(os.path.join(ROOT,'models/kicad.lib')).read()).encode()).hexdigest()[:12]; f=os.path.join(OUT,f'settled_{h}.txt')
    with _GUARD: lk=_LOCK.setdefault(h,threading.Lock())
    with lk:   # threads of one run that need the same state wait for the first one; other processes write their own files and put the result in place in one step
        if not os.path.exists(f):
            me=f'settled_{h}_{os.getpid()}'
            for alt in (None,('method=gear','method=trap'),('reltol=2e-3','reltol=1e-3')):
                try: r=rest(me,text if alt is None else text.replace(*alt),'9m'); break
                except (RuntimeError,subprocess.TimeoutExpired) as e: r=None; err=e
            if r is None: raise err
            tmp=f+f'.{os.getpid()}'; open(tmp,'w').write('\n'.join(l for l in r if '#' not in l and 'v(vin0)' not in l.replace(' ',''))); os.replace(tmp,f); os.remove(os.path.join(NET,me+'.cir'))
    return tuple(open(f).read().splitlines())
def chan(name,load,tstop,vset=3.3,mode='src',vin=0,cd=1e-6,esr=0.01,bc=0,tmax='200n',extra='',save='',srcen=None,ammen=None,rvin=0.05,vd=None,tstart=0,ic=True,off=False,esrcode=None,bucken=None,outen=None,net=None,edit=None,sup=None,lock=0,vstart=None):
    """load goes from node out (the terminal) to ground. outen defaults to on whenever a mode is on. lock: the range lock bit (0, 12 or a waveform). edit: a function applied to the finished netlist text. A run that begins in ammeter mode starts from the settled state for VIN at time 0 (vstart when VIN has another source than vin)."""
    s=srcen if srcen is not None else (12 if mode=='src' else 0); a=ammen if ammen is not None else (12 if mode=='amm' else 0); oe=outen if outen is not None else 0 if off else 12
    vd=vd if vd is not None else (vdac(vset) if mode=='src' else amm_dac(vin,vstart)); ics=''
    if esrcode is None: link='VIS vs viso 0'
    else: link='VIS vs esr 0\n'+schematic.esr_netlist()+'\n'+'\n'.join(f'VG{k} gq{k} 0 {12 if b else 0}' for k,b in enumerate(esrcode))
    if ic:
        sp=((vdac(vset) if isinstance(vd,str) else vd)*787+VOFS*10)/797   # setpoint after its filter, compensation at zero current
        n={BUCK+'.ss':0.7,'vbuck':min(vset+0.75,6.3) if mode=='src' else 0,'ready':9.8 if s==12 else 0,'run':9.2 if s==12 else 0,'hold':0.1 if s==12 else 0,'sp':sp,'vofsb':0.2,'outg':10.9 if oe==12 else 0,'tmr':0,'trip':0}
        if mode=='src' and s==12: n.update({k:vset for k in ('vs','vreg')+(('viso','out') if oe==12 else ())}); n.update({'gate':vset+1.745,'err_fb':sp,C26:sp})
        ics='.ic '+' '.join(f'v({k})={v:g}' for k,v in n.items())
    if ic and at0(a)==12 and at0(s)==0: ics='\n'.join(settled(at0(vin) if vstart is None else vstart,at0(vd),at0(bc),at0(oe),net or CHNET))
    body=supplies(off)+f'''VBE bucken 0 {s if bucken is None else bucken}
VLK lock 0 {lock}
{lib(off)}VIN0 vin0 0 {vin}
RVIN vin0 vin {rvin}
RVB vin 0 1meg
VD vdac 0 {vd}
VS srcq 0 {s}
VA ammq 0 {a}
VOE outen 0 {oe}
VB bcsel 0 {bc}
{net or CHNET}
{link}
CDUT out cde {cd}
RCDUT cde 0 {esr}
{load}
{extra}
{ics}
.options method=gear reltol=2e-3 abstol=1e-10 vntol=1e-5 itl4=60 cshunt=1e-14
.tran 20n {tstop} {tstart} {tmax} uic
.save v(out) v(vs) v(viso) v(vreg) v(ina) v(gate) v(fltn) v(evtn) v(evt) v(q2) v(q3) v(q4) v(q5) i(vis) v(vbuck) v(panicn) v(limo) v(revn) v(trip) v(tmr) v(outg) v(vin) i(vin0) v(v12) v(v5) {save}
'''
    if sup: body=sup(body)
    if edit: body=edit(body)
    # a stiff instant can stop one integration setting; retry with another before giving up
    for alt in (None,('reltol=2e-3','reltol=1e-3'),('method=gear','method=trap'),('vntol=1e-5','vntol=5e-5 chgtol=1e-13'),*((f'{tstart} {tmax} uic',f'{tstart} {x} uic') for x in ('700n','500n','300n') if unit(tmax)>unit(x))):   # the last ones: a smaller largest step
        try: return run(PRE+name,body if alt is None else body.replace(*alt),refs=False)[0]
        except RuntimeError as e: err=e
    raise err
def cc(pts): # current-source load that lets go below 0.2 V so a dead output is not dragged negative
    return f'VPL pl 0 pwl({pts})\nBIL out 0 I = V(pl)*0.5*(1+tanh((V(out)-0.2)*30))\n'
def rng(d):
    q=[d[f'v(q{k})']<1.65 for k in (2,3,4,5)]; return 1+sum(x.astype(int) for x in q)
RON=[None,0.0167,0.0167,0.0167,0.0031]
def reff(r):
    """Nominal parallel resistance of ranges 1..5 with FET on-resistance; the instrument calibrates the real value."""
    g=1/RS[0]; out=[1/g]
    for k in range(1,5): g+=1/(RS[k]+RON[k]); out.append(1/g)
    return np.array(out)[np.asarray(r)-1]
def current(d): return (np.clip(d['v(ina)'],0,4.096)-VOFS)/GAIN/reff(rng(d))   # the ADC clips at 0 and 4.096 V
def avg(t,y,a,b):
    """Time average of y between a and b, whatever the step size."""
    w=(t>=a)&(t<=b); return np.average(y[w],weights=np.gradient(t)[w])

# ---- battery ESR bank ----
RBR=np.array([0.1, 0.2, 0.39, 0.75, 1.5, 3.3, 6.2, 12, 24, 47, 100, 220]); RFET=0.0167; RFIX=float(reff(5))+RSW   # RFIX: 50 mohm shunt path and output switch, always in series with the bank
def esr_of(code):
    """Resistance of a bank setting: code[0] bypass FET, code[1:] the twelve branches (nominal values plus FET on-resistance)."""
    g=(1/0.0045 if code[0] else 0)+sum(1/(r+RFET) for r,b in zip(RBR,code[1:]) if b); return 1/g
def esr_code(target):
    """Branches for a wanted bank resistance, as the firmware picks them (rule 11)."""
    b,_=fw_rules.pick(target,5.0,path=0.0); return [0]+[int(k in b) for k in range(1,13)]
BRES=1-1.5*GAIN*10/797   # part of the shunt drop that burden compensation leaves: 10k from INA against 787k at the setpoint filter
def fixed(r=5,bc=0):
    """What is always in series with the bank: the shunt path of range r (or what compensation leaves of it) and the output switch."""
    return float(reff(r))*(BRES if bc else 1)+RSW
def esr_term(target,r=5,bc=0):
    """Bank setting for a wanted resistance at the terminal while range r is in use: the fixed part is subtracted first."""
    x=target-fixed(r,bc); return [1]+[0]*12 if x<0.03 else esr_code(x)
