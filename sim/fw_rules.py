"""Reference implementation of the protection rules that the firmware has to run (DESIGN.md, rules 7, 8a, 9, 11, 12 and 14). The tests feed it with what the instrument really measures in the simulated circuit:
VMON (a quarter of the terminal voltage, MCU converter, 20 readings per millisecond), the frames of 10 us (converter code, the four range bits, event flag) and FLT_N. Nothing else of the circuit is visible to it."""
import numpy as np
TICK=1e-3; FRAME=1e-5                                             # the protection task runs once per millisecond over the frames that came in, and feeds the watchdog only at its end
RBR=np.array([0.1,0.2,0.39,0.75,1.5,3.3,6.2,12,24,47,100,220]); PW=np.array([3,2,2,2,4,2,2,2,2,1,2,0.25]); RF=0.0167   # ESR branches, their rated power (1.5 ohm is two 2 W parts) and the resistance of a branch switch
RPATH=0.0565                                                      # ohm, in series with the bank: shunts of range 5 and the output pair, nominal. Rules 9, 11 and 12 use the calibrated value of the unit
UNITS=(0.050,0.0535,RPATH,0.061,0.065)                            # ohm, the path of real units
COMP=0.0465                                                       # ohm that burden compensation takes off it, +- 1 mohm with the tolerance of its divider. The path that is left is calibrated as well
I_LEAST=0.05                                                      # A. A setting with compensation that may carry less than this for ever is refused: with the errors of the voltages even an idle load could look like too much heat
FULL=6.07                                                         # V at the regulated node with the DAC at full scale
SLOTS=100                                                         # frames that belong to one millisecond, and VMON readings
VSUB=20
WDT=0.1                                                           # s, longest watchdog time with the tolerance of its oscillator (set to 80 ms)
SHIFT=1e-3                                                        # s, longest time from the decision to the strobe of the control registers, and one lost tick
# ---- rule 14: which frames count ----
LOW,HIGH=2/65536*4.096,4.09                                       # V at the converter: one code from either end does not count
def decode(bits):
    """bits: n x 4 array, R2_N to R5_N as read (1 = shunt off). Returns the range 1..5, or 0 for a pattern that cannot be: a wider range always includes the narrower ones (R5_N to R2_N: 1111, 1110, 1100, 1000, 0000)."""
    on=1-np.asarray(bits,int); r=1+on.sum(1); return np.where((np.diff(on,axis=1)<=0).all(1),r,0)
def validity(x,r,flag):
    """The mask that the host and the protection task share. x: volt at the converter, r: decoded range, flag: event flag of the frame."""
    x,r,fl=np.asarray(x),np.asarray(r),np.asarray(flag,bool); bad=fl.copy()
    for k in range(1,6): bad[k:]|=fl[:-k]                          # the frame before a flag and the five after it do not count
    bad[:-1]|=fl[1:]; same=np.ones(len(r),bool); same[1:]&=r[1:]==r[:-1]; same[:-1]&=r[:-1]==r[1:]
    return ~bad&same&(r>0)&(x>LOW)&(x<HIGH)
class Mask:
    """validity() for a running stream. A frame can be judged only when its successor is there, so the protection task works on frames that are one frame old."""
    def __init__(s): s.x,s.r,s.f=np.zeros(0),np.zeros(0,int),np.zeros(0,bool); s.done=0
    def push(s,x,r,flag):
        """New frames in; returns the mask of every frame that can now be judged."""
        s.x,s.r,s.f=np.r_[s.x,x],np.r_[s.r,np.asarray(r,int)],np.r_[s.f,np.asarray(flag,bool)]; ok=validity(s.x,s.r,s.f)[s.done:-1]
        k=max(len(s.x)-6,0); s.x,s.r,s.f=s.x[k:],s.r[k:],s.f[k:]; s.done=len(s.x)-1; return ok   # five frames of history and the one that waits
G0=1/(RBR+RF)                                                     # conductance of every branch with its switch, nominal. Rule 16 measures the real ones
def bank(on,g=None):
    """Resistance of a set of branches and the voltage-to-power factors: power in the resistor of branch k for 1 V times 1 V over the bank. g: the measured conductances of the unit."""
    g=G0 if g is None else np.asarray(g,float); y=np.asarray(on,bool)*g; return 1/y.sum(),y**2*(1/g-RF)
def calibrate(rs,rp,rc=None):
    """Rule 16: what the terminal readings of one unit say. rs: resistance at the terminal with each branch alone, (open-circuit voltage - loaded voltage) / current, rp: with branches 1 and 2 together, rc: the same two with burden compensation.
    The bypass is off in all of them, so its switch is not in the result. Three readings give the path: with a = r1^2/(r1+r2) = rs1 - rp and b = r2^2/(r1+r2) = rs2 - rp it follows that r1/r2 = sqrt(a/b).
    Returns the path, what compensation leaves of it, the conductances of the branches with their switches."""
    a,b=rs[0]-rp,rs[1]-rp; path=rs[1]-b*(1+(a/b)**0.5); return path,None if rc is None else path-(rp-rc),1/(np.asarray(rs,float)-path)
ILIM=1.4                                                          # A, highest mean current that the current limiter lets through (1.24 to 1.38 A)
def strain(on,vset,path=RPATH,g=None):
    """Worst case of the hardest-worked branch, as a share of its rating, for 1 A of mean current: the highest voltage over the bank is all that the setpoint can put there."""
    r,k=bank(on,g); return float((k/PW).max()*r*r*vset/(r+path))
CODES=((np.arange(1,4096)[:,None]>>np.arange(12))&1).astype(bool); CODE_R=1/(CODES@(1/(RBR+RF)))
BANK_MIN=float(CODE_R.min())                                      # all twelve branches on
def pick(target,vset,path=RPATH,tol=0.02,g=None):
    """Rule 11: branches for a wanted resistance at the terminal. Of all sets within 2 % of the target (or as close as the closest one) the one whose hardest-worked branch has the easiest life. path: the calibrated one of the unit, with or without compensation. g: its measured conductances."""
    cr=CODE_R if g is None else 1/(CODES@np.asarray(g,float)); e=np.abs((cr+path)/target-1); ok=np.where(e<=max(tol,e.min()+1e-9))[0]; j=min(ok,key=lambda n:(strain(CODES[n],vset,path=path,g=g),e[n])); return tuple(int(k)+1 for k in np.where(CODES[j])[0]),float(cr[j]+path)
class Source:
    """Source mode. Rule 12 never trusts the current samples for the heat in the bank: the amplifier filters them and a load can run in step with them. The mean voltage over the bank comes from VMON, which is filtered by hardware and cannot alias,
    and for any waveform between 0 and V the mean of the square is at most mean x V. So power of a branch <= mean x highest voltage over the bank / resistance.
    The highest voltage is the whole setpoint, shared between bank and path. No lower peak is ever assumed, neither from steady readings nor from a missing event flag: a load in step with the samples, or pulses too short for the amplifier and for U208C, would prove it wrong."""
    COLLAPSE,T_COLLAPSE=0.75,50e-3                                # rule 9: the regulated node is below 75 % of its setpoint for 50 ms, even if the bank and the path drop as much as the limiter allows
    P_SHARE,E_PER_W=0.95,0.4                                      # rule 12: energy above 95 % of the rated power of a branch, 0.4 J per watt of rating. The 5 % are for the tolerances of the resistors
    P_BANK,E_BANK=4.0,30.0                                        # the whole bank: 4 W on average, 30 J above it
    V_ERR=0.03                                                    # V, largest error of the setpoint, and of setpoint and 4 x VMON together, after calibration (rule 16). Added to the drop
    SHORT,T_SHORT=0.05,1.0                                        # terminal below 5 % of the setpoint for 1 s: a short, whatever the bank can stand
    T_BLIND=50e-3                                                 # less than half of the 100 frames of a millisecond usable, for this long
    T_FLT=20e-3                                                   # FLT_N is also low while the limiter charges a capacitor; the latch keeps it low
    BURDEN=0.15                                                   # V, the ranging never leaves more than this over the shunts while it runs free
    def __init__(s,vset,branches=(),bypass=True,path=RPATH,g=None):
        s.vset=vset; s.on=np.array([k+1 in branches for k in range(12)]); s.active=bool(s.on.any()) and not bypass; s.path=path
        s.bank,s.k=bank(s.on,g) if s.active else (0.0,np.zeros(12))
        s.e=np.zeros(12); s.eb=0.0; s.drop=ILIM*(s.bank+s.path) if s.active else s.BURDEN; s._rest()
    def _rest(s): s.low=s.zero=s.blind=s.flt=0.0; s.why=None
    def cool(s,t):
        """The channel was off for t seconds: the resistors keep their heat over a short restart."""
        s.e=np.maximum(s.e-s.P_SHARE*PW*t,0); s.eb=max(s.eb-s.P_BANK*t,0); s._rest()
    def measure(s,vmon,f):
        """One millisecond. vmon: its readings (V), None if there are none. f has the arrays r (range), flag (event) and ok (the common mask of rule 14). A missing frame is a frame that does not count.
        Returns mean voltage at the terminal, highest voltage that the regulated node can have then, at least half of the frames usable.
        The frames only answer one question: does the converter work. No voltage and no power is worked out from the current, because a load can run in step with the samples."""
        n=min(len(f['r']),SLOTS); good=f['ok'][:n]&((f['r'][:n]==5) if s.active else (f['r'][:n]>0)); vt=0.0 if vmon is None else 4*float(np.mean(vmon))
        return vt,vt+s.drop,vmon is not None and good.sum()>=SLOTS/2
    def heat(s,vt):
        """Rule 12: upper bound of the power in every branch resistor and in the whole bank, whatever the waveform of the load is."""
        r=s.bank/(s.bank+s.path); top=(s.vset+s.V_ERR)*r; mean=min(max(s.vset+s.V_ERR-vt,0.0)*r,top); return s.k*mean*top,mean*top/s.bank
    def count(s,m,fault=False,dt=TICK):
        if s.why: return s.why
        vt,reg,see=m; s.blind=0.0 if see else s.blind+dt; s.flt=s.flt+dt if fault else 0.0
        if s.flt>=s.T_FLT-1e-9: s.why='FLT_N'
        if s.active:
            P,PB=s.heat(vt); s.e=np.maximum(s.e+(P-s.P_SHARE*PW)*dt,0); s.eb=max(s.eb+(PB-s.P_BANK)*dt,0)
            if (s.e>s.E_PER_W*PW).any(): s.why='branch power'
            if s.eb>s.E_BANK: s.why='bank power'
        s.low=s.low+dt if reg<s.COLLAPSE*s.vset else 0.0; s.zero=s.zero+dt if vt<s.SHORT*s.vset else 0.0
        if s.low>=s.T_COLLAPSE-1e-9: s.why='regulator collapsed'
        if s.zero>=s.T_SHORT-1e-9: s.why='terminal shorted'
        if s.active and s.blind>=s.T_BLIND-1e-9: s.why=s.why or 'no measurement'
        return s.why
    def tick(s,vmon,f,fault=False): return s.count(s.measure(vmon,f),fault)
def permitted(on,vset,path=RPATH,g=None):
    """Largest mean load current (A, over 0.1 s) that rule 12 lets run for ever with these branches, whatever the waveform. Rounded down to 10 mA. It holds with VMON and setpoint off by V_ERR in the unlucky direction, on top of the V_ERR that the rule adds by itself,
    with branches 1 % above their value, and with 2 % left for ripple and rounding. Never so much that the terminal could read as a short (below 5 % of the setpoint) with the same errors."""
    S=Source; on=np.asarray(on,bool); r,k=bank(on,g); f=r/(r+path); top=(vset+S.V_ERR)*f; mean=min(S.P_SHARE*(PW[on]/k[on]).min()/top,S.P_BANK*r/top)
    i=min(1.0,((1-S.SHORT)*vset-S.V_ERR)/(1.01*r+path),0.98*(mean/f-2*S.V_ERR)/(1.01*r+path) if mean<top else 9.0); return float(np.floor(i*100+1e-9)/100)
def setting(target,vset,path=RPATH,left=None,g=None):
    """Rule 11 as a whole, for one unit. path: its calibrated path, left: what burden compensation leaves of it, g: the conductances of its branches (all from rule 16). Compensation is on only for values that the bank cannot reach without it.
    Returns branches, resistance at the terminal, compensation on, path in use, permitted mean current. None: this unit cannot do it (value too low, or too much heat at this setpoint)."""
    low=BANK_MIN if g is None else 1/np.sum(g); comp=target<low+path; z=(path-COMP if left is None else left) if comp else path
    if target<0.99*(low+z): return None
    b,r=pick(target,vset,z,g=g); i=permitted([k+1 in b for k in range(12)],vset,z,g); return None if comp and i<I_LEAST-1e-9 else (b,r,comp,z,i)
class Ammeter:
    """Ammeter mode, rules 7 and 8a. word() gives the control bits SRC_EN, AMM_EN, BUCK_EN, OUT_EN of the state, dac() the setpoint as a share of full scale. Only the user takes it from latched or off to a start: leads connected, supply on.
    A start: pause (all off), prepare (SRC_EN alone), path (AMM_EN with the DAC at 0), ramp, qualify, run. A reconnect after a reverse event runs through the same states with OUT_EN off until the ramp has ended.
    The user states the highest voltage of the supply. The DAC never goes higher than a little above it, as long as the channel is on: with a right supply the regulator is out of its range and the pass transistor is a closed switch,
    with a VIN that is higher (set wrongly, or charge left in C247 or in the supply from before) the regulator holds the load there, whatever this program decides; the program only tells the user and switches off.
    One case is outside of that: a VIN that goes up through the setpoint while the channel is on. The regulator then needs up to about a millisecond to leave its end position, and the load follows VIN until then. That happens when the supply is turned up, and when a load pulse pulls down a wrong supply of some 0.3 ohm or more and ends. So the stated voltage has to be the highest that the supply reaches without load.
    Order of the decisions: disarm by the user, fault, lost supply, retry, supply too high."""
    GOOD,T_GOOD=0.65,20e-3                                        # V at the terminal that has to be there within 20 ms after OUT_EN and the full DAC
    LOST,T_LOST=0.60,3e-3                                         # V at the terminal; lower for 3 ms: supply lost. The lowest valid output is 0.8 V - 65 mV at 1 A
    CHARGED=0.30                                                  # V at the terminal before a start: the device under test may hold it by itself
    T_EVT,T_FLT=1e-3,20e-3
    T_HIGH=3e-3                                                   # terminal above high() for so long, during a start or later: VIN is higher than the user said
    NEXT=dict(pause=('prepare',10e-3),prepare=('path',1e-3),path=('ramp',1e-3),ramp=('close',10e-3),close=('qualify',1e-3)); STEP=1e-4   # the DAC goes up by 1 % every 0.1 ms, from a timer
    def __init__(s,supply=5.0): s.state='off'; s.t=s.low=s.flt=s.evt=s.over=0.0; s.why=None; s.re=False; s.tries=0; s.supply=supply
    def top(s): return 1.06*s.supply+0.12                         # V, highest setpoint: above what a right supply has, with the errors of setpoint and supply
    def high(s): return 1.021*s.supply+0.042                      # V at the terminal that a right supply does not reach, and that the regulator at top() exceeds with up to 1 A of load
    def arm(s,vmon=0.0,confirmed=False,sourced=False,supply=5.0):
        """The user asks for a start. A terminal that already has a voltage cannot show whether the supply is there: the user has to confirm it. supply: the voltage of the supply as the user states it, 0.8 to 5.25 V."""
        s.supply=supply
        if 4*(vmon or 0.0)>s.CHARGED and not confirmed: s.state='ask'; return
        s.state,s.t,s.low,s.flt,s.evt,s.over,s.why,s.re,s.tries='pause',-15e-3 if sourced else 0.0,0.0,0.0,0.0,0.0,None,False,0
    def disarm(s): s.__init__(s.supply)
    def _go(s,x): s.state,s.t=x,0.0
    def tick(s,vmon,flags,fault=False,dt=TICK):
        """flags: the event flags of the frames of this millisecond."""
        if s.state in('off','latched','ask'): return s.word()
        s.t+=dt; r=np.zeros(1) if vmon is None else 4*np.ravel(vmon); v,m=float(r[-1]),float(r.mean());   # the last reading for a supply that is lost or there, the mean of the millisecond for one that is too high
        s.flt=s.flt+dt if fault else 0.0
        fl=np.asarray(flags,bool); k=int(np.argmin(fl[::-1])) if len(fl) and not fl.all() else len(fl); s.evt=k*FRAME if k<len(fl) else s.evt+k*FRAME   # how long EVT has been high without a gap
        if s.flt>=s.T_FLT-1e-9: s._go('latched'); s.why='FLT_N'
        elif s.state in s.NEXT:
            if s.t>=s.NEXT[s.state][1]-1e-9: s._go(s.NEXT[s.state][0]); s.low=s.over=0.0
        else:
            s.low=s.low+dt if v<s.LOST else 0.0; s.over=s.over+dt if m>s.high() and s.evt==0 else 0.0
            if s.state=='run' and s.low>=s.T_LOST-1e-9: s._go('latched'); s.why='supply lost'
            elif s.state=='qualify' and s.t>=s.T_GOOD-1e-9 and v<s.GOOD: s._go('latched'); s.why='no supply'
            elif s.state=='qualify' and s.evt>=s.T_EVT-1e-9 and s.low>=s.T_LOST-1e-9: s._go('latched'); s.why='no supply'   # the path is open and the terminal is lower than any supply may be: nothing to start again with
            elif s.evt>=s.T_EVT-1e-9 and v>=s.LOST: s._go('pause'); s.re=True; s.tries+=1; s.evt=0.0   # the path is open, the device under test holds the terminal: start again. Shown to the user, who may disarm
            elif s.over>=s.T_HIGH-1e-9: s._go('latched'); s.why='supply too high'
            elif s.state=='qualify' and v>=s.GOOD and s.evt==0 and s.over==0: s._go('run'); s.re=False
        return s.word()
    def word(s):
        on=s.state in('path','ramp','close','qualify','run'); return int(s.state=='prepare'),int(on),0,int(on and not(s.re and s.state in('path','ramp','close')))
    def dac(s):
        """Setpoint now and, during the ramp, the steps of the coming millisecond: list of (seconds from now, share)."""
        q=s.top()/FULL; n=round(s.t/s.STEP); m=range(round(TICK/s.STEP))
        return [(k*s.STEP,min((n+k+1)/100,1.0)*q) for k in m] if s.state=='ramp' else [(0.0,q if s.state in('close','qualify','run') else 0.0)]
# ---- what the instrument measures in a simulated run ----
def frames(d,t0=0.0,period=FRAME):
    """Converter voltage, decoded range, event flag and validity every 10 us."""
    t=d['time']; g=np.arange(t0,t[-1],period); at=lambda k:np.interp(g,t,d[k]); x=np.clip(np.round(at('v(ina)')/62.5e-6)*62.5e-6,0,4.096)
    r=decode(np.stack([at(f'v(q{k})')>1.65 for k in(2,3,4,5)],1).astype(int)); fl=at('v(evt)')>1.65; return g,x,r,fl,validity(x,r,fl)
def ticks(d,amps,t0=0.0,vmon='v(vmon)',gain=1.0,phase=0.0):
    """One row per protection tick: time, the 20 readings of VMON in it (converter error as gain), the frames of the millisecond, FLT_N low. amps(x,r): current from code and range."""
    g,x,r,fl,ok=frames(d,t0); t=d['time']; q=np.where(r>0,r,5); i=amps(x,q); out=[]
    for a in np.arange(t0+phase,t[-1]-TICK,TICK):
        lo,hi=np.searchsorted(g,(a-1e-9,a+TICK-1e-9)); w=slice(lo,hi); out.append((a+TICK,np.interp(a+TICK*(np.arange(VSUB)+1)/VSUB,t,d[vmon])*gain,dict(i=i[w],r=r[w],x=x[w],flag=fl[w],ok=ok[w]),bool(np.interp(a+TICK,t,d['v(fltn)'])<1)))
    return out
def spoil(rows,f):
    """f(k): changes to the arrays of row k."""
    return [(a,v,dict(q,**f(k,q)),b) for k,(a,v,q,b) in enumerate(rows)]
def blind(rows): return [(a,v,dict(f,r=np.zeros_like(f['r']),ok=np.zeros(len(f['r']),bool)),b) for a,v,f,b in rows]   # every range pattern impossible
def decide(guard,rows,hold=0.0,loop=1):
    """Time and reason of the first decision to switch off. hold: the last rows (loop: how many, a whole number of periods of the load) go on like that for so many seconds."""
    for tt,v,f,b in rows:
        if guard.tick(v,f,b): return tt,guard.why
    if hold:
        last=rows[-loop:]
        m=[(guard.measure(v,f),b) for tt,v,f,b in last]
        z=lambda: np.r_[guard.e,guard.eb,guard.low,guard.zero,guard.blind,guard.flt]; old=z()
        for k in range(int(hold/TICK)):
            if guard.count(*m[k%loop]): return tt+(k+1)*TICK,guard.why
            if k%loop==loop-1:
                new=z()
                if np.array_equal(new,old): return None,None      # the same state a whole period later: it stays like that for ever
                old=new
    return None,None
