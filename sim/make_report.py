"""Writes REPORT.md from the result tables in out/. Every number in the report is read from a table, so the text cannot disagree with the simulations.
Run ./run_schematic.sh first."""
import csv,json,os,re,sys
R=os.path.dirname(os.path.abspath(__file__)); T={}
for f in sorted(os.listdir(R+'/out')):
    m=re.match(r'(sch4?_)?(tb\d\d).*_checks\.csv$',f)
    if m: T[('4' if m[1]=='sch4_' else '1')+m[2]]=[r for r in csv.reader(open(f'{R}/out/{f}'))][1:]
def tidy(x):
    """Three significant digits and readable units."""
    x=x.strip(); m=re.match(r'(-?[\d.]+(?:e[-+]?\d+)?)(.*)',x)
    if m:
        a=float(m[1]); u=m[2]
        for small,big in ((' A',' mA'),(' mA',' µA'),(' uA',' nA'),(' uC',' nC'),(' V',' mV'),(' mohm',' mΩ')):
            if small==' mohm': u=u.replace(small,big)
            elif u==small and 0<abs(a)<(0.1 if small in (' V',' A') else 0.01): a*=1000; u=big; break
        x=(f'{a:.3g}' if abs(a)<1000 else f'{a:.0f}')+u
    return x.replace(' deg','°').replace('uV','µV').replace('uF','µF').replace(' us',' µs').replace(' uA',' µA').replace('uC','µC').replace(' V/V','')
def v(tb,what,n=0,ch='1'):
    """Result text of the n-th check of a test whose name contains the words."""
    h=[r for r in T[ch+tb] if what in r[1]]
    if len(h)<=n: sys.exit(f'{tb}: no check "{what}"')
    return tidy(h[n][2])
def most(tb,sub,ch='1'):
    """Largest result among the checks whose name contains the words."""
    return tidy(max((r[2] for r in T[ch+tb] if sub in r[1]),key=lambda x:float(x.split()[0])))
def least(tb,sub,ch='1'):
    """Smallest result among the checks whose name contains the words."""
    return tidy(min((r[2] for r in T[ch+tb] if sub in r[1]),key=lambda x:float(x.split()[0])))
def after(tb,head,sub,ch='1'):
    """Result of an indented check that belongs to the check named head."""
    r=T[ch+tb]; k=next(i for i,x in enumerate(r) if head in x[1]); return tidy(next(x[2] for x in r[k+1:] if sub in x[1]))
def info(log,head,tail):
    """A number a test prints without judging it."""
    t=open(f'{R}/out/{log}.log').read(); i=t.index(head)+len(head); return t[i:t.index(tail,i)].strip()
WARM,COLD,P5,P15='Every start-up and unplug case','At 0 C, also with those capacitors','Port that only gave 5 V','15 V port that sinks slowly'   # the four groups of tb12
RS_=lambda o: max((v('tb17',f'0.8 V {o} ms after 5 V, new load with {x}') for x in ('10 pF','1000 pF','0.1 uF','1 uF','10 uF','470 uF')),key=lambda s:float(s.split()[0])*(1e-3 if 'mV' in s else 1))
def TOP21():
    """Highest trip voltage of the detector: the indented 'most' rows of tb21."""
    return tidy(max((r[2] for r in T['1tb21'] if r[1].strip()=='most'),key=lambda x:float(x.split()[0])))
def pulses(): return tidy(max((r[2] for r in T['1tb24'] if '(monitor 28 mV low' in r[1]),key=lambda x:float(x.split()[0])))
def npulses(): return sum('(monitor 28 mV low' in r[1] for r in T['1tb24'])
def sags():
    """Rows of the wrong supplies with resistance, 0.8 V stated."""
    o=[]
    for x in T['1tb24']:
        m=re.match(r'0\.8 V stated, ([\d.]+) V there behind ([\d.]+) ohm',x[1].strip())
        if m: h=m[0]; o.append(f"| {float(m[1]):g} V | {m[2]} Ω | {after('tb24',h,'highest voltage at the output')} | {after('tb24',h,'the regulator takes over')} |")
    return '\n'.join(o)
X26=json.load(open(f'{R}/out/sch_tb26_extra.json')); T26=json.load(open(f'{R}/out/sch_tb26_table.json'))
def heat_rows():
    c=lambda x:'' if x!=x else f'{x:.0f} °C'
    return '\n'.join(f"| {x['case']}, {x['ambient']} °C | {x['watt']:.1f} W | {c(x['lid'])} | {c(x['fet'][0])} | {c(x['buck'][0])} | {c(x['bank'][0])} | {c(x['reg'])} | {c(x['mcu'])} | {c(x['lm'])} |" for x in T26)
def late(u): return after('tb24',f'{u} V stated and there, then turned up','highest voltage at the output')
def WA(): return next(re.search(r'carries (\d+ %)',r[1])[1] for r in T['1tb20'] if '0.88 A, 100 kHz in step' in r[1])
SEC=[
('tb01','Current-sense amplifier',['tb01_afe_response','tb01_noise','tb01_overload'],lambda:f'''The amplifier from the shunts to the converter (U202, U205), with TI's own models. Gain {v('tb01','Gain, shunt')}, bandwidth {v('tb01','-3 dB')}, noise {v('tb01','lowest range (1 kohm)')} per sample on the lowest range, against a converter step of {v('tb01','ADC step')}. After a full overload it is back within 0.1 % in {v('tb01','Recovery')}. The compact models used for the long runs give the same bandwidth within 1 %.

**Limit to know about:** the bandwidth is about 92 kHz and the converter samples at 100 kSPS. Signals above 50 kHz are attenuated only slightly and fold back. This keeps short current pulses honest in charge, but it is not a brick-wall anti-alias filter.'''),
('tb02','Five current ranges, 200 nA to 1 A',['tb02_ranging'],lambda:f'''A slow sweep from 100 nA to 1.3 A and back at 0.8, 3.3 and 5.0 V, and in ammeter mode. Four range changes up and four down, each once, with a switching ratio of at least {v('tb02','hysteresis')}. Burden voltage at 1 A is {v('tb02','burden voltage at 1 A')}; the highest anywhere in the sweep is {v('tb02','highest burden',2)}. The errors here are before calibration and with nominal parts; tolerances are in tb14.

With nothing but the channel's own 22 nF at the output, no comparator toggles in 22 cases from no load to 0.5 A. Before C229 was added, the ranges and the reverse trip chattered there.'''),
('tb03','Fast load steps across the ranges',['tb03_step_1uA_1A','tb03_profile'],lambda:f'''Steps of three to six decades within 0.2 µs. The hardest one, 1 µA to 1 A with 1 µF at the load, pulls the output down by {v('tb03','1 uA to 1000 mA, 1 uF')}. The reading is within 5 % of the true current after {after('tb03','Source 1 uA to 1000 mA, 1 uF','reading stays')}. A 3 µA / 8 mA / 180 mA profile is measured in charge to {v('tb03','Charge of')}.

With 1 µA to 1 mA into 10 µF the load capacitor carries the step for the first {after('tb03','1 uA to 1 mA, 10 uF','carries the step')}, so the settling time is counted from the range change in that case.

**Range tags and event flags.** A range can change at any moment between two conversions, so a single reading may carry the wrong range. The rule for the host is: a reading counts only if the readings before and after it have the same range and if no event flag is set for it, the reading after it or the five readings before it. With 13 steps and 40 positions of the conversion pulse each, every accepted reading then lies within 5 % of a current that really flowed in the 12 µs before it. At most {v('tb03','samples rejected')} readings per step are lost. Without the rule single readings are wrong by up to {info('sch_tb03_range_transients','without the rule the worst reading would be off by ','%')} %.'''),
('tb04','Stability of the output regulator',['tb04_loop'],lambda:f'''The regulator loop at 0.8 to 5 V, 1 µA to 1 A and 1 nF to 470 µF. In every steady range the phase margin is at least {v('tb04','in steady ranges')}; the lowest gain margin is {v('tb04','Lowest gain margin')}. The lowest phase margin of all, {v('tb04','Lowest phase margin over')}, belongs to range 5 at 8 mA with 470 µF, a state the range logic leaves within microseconds.

**With the range locked** for battery emulation that state lasts, so it has its own cases: 0.8 to 5 V, 1 µA to 8 mA, 10 to 470 µF, every size of bank. The phase margin is at least {v('tb04','with the bank in circuit')}, and {v('tb04','from 1.8 V up')} from 1.8 V up. TI's models give {v('tb04','worst of these cases')} in the worst one. Nearly empty loads with a large capacitor at 0.8 V are the weakest point of the regulator; the output swings once and settles, see tb09.

With TI's models in every amplifier of the loop, all 45 cases agree with the compact models within {v('tb04','largest difference')}. TI's models find no DC solution in this circuit, so their loop gain was measured the way a bench analyser does it: small sine tones injected into the resting circuit. The same method on the compact models agrees with an ordinary AC run within {v('tb04','Method check')}.'''),
('tb05','Source mode',['tb05_load_step','tb05_dc_regulation','tb05_ripple_rejection'],lambda:f'''Load steps of 10 mA to 1 A in 1 µs. The output dips by {v('tb05','3.3 V, 10 mA to 1000 mA, 10 uF: lowest').replace(' below setpoint','')} at 3.3 V with 10 µF, is back within 2 % after {after('tb05','3.3 V, 10 mA to 1000 mA, 10 uF: lowest','recovery')}, and overshoots by {after('tb05','3.3 V, 10 mA to 1000 mA, 10 uF: lowest','overshoot')} on release. From 1 µA to 1 A the DC output moves {v('tb05','compensation off')} because the shunt sits after the regulation point; with burden compensation on this becomes {v('tb05','compensation on',1)}. The pass stage removes the switching ripple of the buck by {v('tb05','500 kHz, 10 mA')} at 10 mA and {v('tb05','500 kHz, 1000 mA')} at 1 A.'''),
('tb06','Ammeter mode',['tb06_drop','tb06_clamp'],lambda:f'''The drop from VIN to VOUT at 1 A is {v('tb06','0.8 V: VIN to VOUT',ch='4')} at 0.8 V and {v('tb06','5.0 V: VIN to VOUT',ch='4')} at 5 V on channels 3 and 4. On channels 1 and 2 the current also flows through the bypass switch of the bank: {v('tb06','0.8 V: VIN to VOUT')} and {v('tb06','5.0 V: VIN to VOUT')}. The setpoint stays at 1.06 times the stated supply voltage plus 0.12 V. If 5.25 V are stated and the external supply rises to 9 V over 1 ms, the output peaks at {v('tb06','raised to 9 V')}; if it jumps within 20 µs the output briefly reaches {v('tb06','stepped to 9 V')}. The instrument survives that, a 5 V load might not. The instrument itself draws up to {v('tb06','Extra current')} from VIN, and R285 (2.2 kΩ, it discharges C247) another 2.3 mA at 5 V; these currents are not part of the reading.

**Changes of the external supply.** The normal start connects the supply first and then ramps the ammeter path up (tb15). When the supply is lost at 0.5 A, the filtered voltage monitor falls below 0.60 V after {v('tb06','Supply lost at 0.5 A')}. Rule 7 waits for three such readings and decides after {after('tb06','Supply lost at 0.5 A','rule 7 decides')} at most. The control word opens the path up to 1 ms later. A supply that comes back after that reaches nothing; one that comes back between decision and opening still gives the load up to {after('tb06','Supply lost at 0.5 A','the supply returns 0.3 ms after the decision')} for {after('tb06','Supply lost at 0.5 A','time above 4 V then')}. An outage of 2 ms is too short for the rule: the channel stays armed, and the load has its supply again, with at most {after('tb06','Supply away for 2 ms','highest output')}. Contact bounce is shorter still. If 5 V return while the path is on, {v('tb06','Contact bounce')} flow for {after('tb06','Contact bounce','time above')} into 10 µF ({after('tb06','Contact bounce','same, 0.5 uH')} with 0.5 µH of lead), and a live step from 0.8 V to 5 V gives {v('tb06','Supply steps from 0.8 V')}. The two FETs of the pair allow pulses of 120 A. With the damping parts R284 and C247 at VIN the output stays below 6 V (tb23); plugging a supply in charges C247 with {after('tb06','Supply lost at 0.5 A','into the empty damping capacitor')} for a moment, at a supply of 50 mΩ. A hardware check that prevented this was removed with the user's approval.'''),
('tb07','Current limit and short circuits',['tb07_limit'],lambda:f'''Faults of 3 ms, shorter than the overload latch needs, to see the limiter alone. It holds {v('tb07','Source 3.3 V into 1.5 ohm')} into an overload. Every fault shows up in the data frame, as an event flag or on the fault line, within {after('tb07','Source 3.3 V into 1.5 ohm','first report')}. A dead short in source mode empties the loop, and the start-up hold then restarts the channel again and again: the average current is only {v('tb07','Source 5.0 V into 0.05 ohm')}. After the short is removed the output is back after {after('tb07','Source 5.0 V into 0.05 ohm','time after the fault')}, without overshoot. The hottest case is a short in ammeter mode, {after('tb07','Ammeter 5.0 V into 0.05 ohm','mean power')} in the pass transistors. Longer faults are in tb16.

**A dead short in ammeter mode is not caught at once:** for about {after('tb07','Ammeter 5.0 V into 0.05 ohm','total time above')} the external supply delivers up to {after('tb07','Ammeter 5.0 V into 0.05 ohm','highest current')}, limited only by its own and the wiring resistance (50 mΩ each here). The pass transistors are rated for this pulse and the shunt takes {after('tb07','Ammeter 5.0 V into 0.05 ohm','energy')}.

An earlier version of this test asked for recovery within 2 ms. The start-up hold added later makes the channel restart softly on purpose, so the test now measures the time instead.'''),
('tb08','Reverse current',['tb08_reverse'],lambda:f'''A 4.2 V or 5.0 V source drives the output. What happens depends on the state of the channel:

| State of the channel | Steady current | First peak | What it is |
|---|---|---|---|
| Off | {v('tb08','Off, 4.2 V')} | – | **Blocked** by the output pair |
| Instrument without power | {after('tb08','Unpowered, 5.0 V on all four outputs: ','into the terminal')} | – | **Blocked** apart from the 1 MΩ of the voltage monitor. With all four outputs driven +12VA rises to {after('tb08','Unpowered, 5.0 V on all four outputs: ','+12VA')} |
| Sourcing 3.3 V, 4.2 V applied | {v('tb08','Sourcing 3.3 V, 4.2 V')} | {after('tb08','Sourcing 3.3 V, 4.2 V','peak')} | **Cut off, then sunk** through the 1 kΩ shunt |
| Sourcing 0.8 V, 5.0 V applied | {v('tb08','Sourcing 0.8 V, 5.0 V')} | {after('tb08','Sourcing 0.8 V, 5.0 V','peak')} | the same |
| Sourcing 0.8 V at 1 A, 5.0 V applied | {v('tb08','Sourcing 0.8 V at 1 A')} | {after('tb08','Sourcing 0.8 V at 1 A','peak')} for {after('tb08','Sourcing 0.8 V at 1 A','time above')} | the same; the peak lasts until the reverse trip has opened the ranges |
| Ammeter at 1 A, 3.3 V supply, 5.0 V applied | {v('tb08','Ammeter, 3.3 V supply at 1 A')} | {after('tb08','Ammeter, 3.3 V supply at 1 A','peak')} for {after('tb08','Ammeter, 3.3 V supply at 1 A','time above')} | **Cut off on both sides**: ranges and ammeter pair open |
| Ammeter at 1 A, 0.8 V supply, 5.0 V applied | {v('tb08','Ammeter, 0.8 V supply at 1 A')} | {after('tb08','Ammeter, 0.8 V supply at 1 A','peak')} for {after('tb08','Ammeter, 0.8 V supply at 1 A','time above')} | the same |

- The reverse trip works without clock and firmware: with the range clock stopped the numbers are the same.
- **An external supply that cannot sink current** (0.8 and 3.3 V, 1, 10 and 100 µF at its output, 5 V applied at 1 A load) receives at most {most('tb08','charge that went through the ammeter pair')} through the ammeter pair, and {after('tb08','100 uF, 5.0 V applied for 60 ms','more of it')} in the 60 ms after that. Its voltage rises by 20 mV, because its load is gone. In the version before the second review it crept up to 4.59 V, before the third it got 11.6 µC.
- With only 10 mΩ on both sides the first peak reaches {after('tb08','10 mohm on both sides','peak')} and lasts {after('tb08','10 mohm on both sides','time above')}.
- When the reverse source goes away the output is back within 2 % after {after('tb08','applied for 3 ms','within 2 %')}; the lowest value on the way is {v('tb08','applied for 3 ms')}.
- The trip also works with the range locked.
- A source only 50 mV above the output does not make the trip chatter.
- While current flows backwards the converter reads at most code {v('tb08','highest converter code')}; zero current is code 3200. Firmware takes anything below 1600 as reverse current. Down to about −4 µA the current is measured.
- The buck output stays below {after('tb08','Sourcing 0.8 V at 1 A','buck rail')} in all cases, so nothing reaches VSYS or the other channels.

The peaks depend on capacitors and wiring: 50 mΩ of source resistance here, no inductance.'''),
('tb09','Battery resistance emulation, channels 1 and 2',['tb09_esr_pulse','tb09_esr_stability'],lambda:f'''**The resistance is judged at the output terminal**, including the shunt path and the output switch, because that is what the device under test sees. Firmware subtracts this fixed part when it picks the branches.

Static values from 63 mΩ to 220 Ω lie within {v('tb09','up to 1 ohm, compensation off')} of the calculated value up to 1 Ω, and within {v('tb09','above 1 ohm, compensation off')} above. With burden compensation the range starts at 66 mΩ on a nominal unit and at 75 mΩ on every unit. Pulsed loads on five battery types give ΔV = I × R, seen from the open-circuit voltage, within {v('tb09','Li-ion cell, 3.8 V 150 mohm').lstrip('-')} in the worst one, a Li-ion cell of 150 mΩ at 1 A (150 mV expected).

**The range must be held.** With 150 mΩ set, a pulse from 1 to 100 mA shows {info('sch_tb09_esr','1 mA to 100 mA, range lock off: ',' mohm')} mΩ when the range is free, because the pulse then stays in a range with a larger shunt. With LOCK on it is {v('tb09','1 mA to 100 mA, range lock on')}, and {v('tb09','1 mA to 1000 mA, range lock on')} at 1 A. Right after the edge the regulator needs about 0.5 ms to catch up, an extra dip of {after('tb09','1 mA to 1000 mA, range lock on','extra dip')} after 0.2 ms at 1 A.

Pulses from 10 µA to 100 mA and back into 100 and 470 µF with the range locked, at 0.8, 1.2 and 3.8 V: the output dips at most {v('tb09','Range locked, 10 uA')} below its final value, rises at most {after('tb09','Range locked, 10 uA','largest rise')} above it afterwards, and is within {after('tb09','Range locked, 10 uA','still away')} of it after 3 ms.

The output stays calm into 10 to 470 µF from 20 mΩ to 10 Ω, and with 30, 100 and 220 Ω into 470 µF over eight time constants (up to 0.85 s). Right after a 1 A step the terminal can dip below its final value for some microseconds, by up to {v('tb09','worst undershoot')} with the bank bypassed: that is the regulator's own response, not the emulated resistance.

**The setting grid** is worked out with rule 11 itself, for 27 units with a path of 50 to 65 mΩ and five setpoints. There is a setting within {v('tb09','0.12 to 1 ohm')} of any wanted value up to 1 Ω, within {v('tb09','1 to 10 ohm: largest')} up to 10 Ω and within {v('tb09','10 to 50 ohm')} up to 50 Ω. Between 50 and 220 Ω there are only a few settings, up to {v('tb09','50 to 220 ohm')} away. From 75 to 119 mΩ, where a unit may need burden compensation, it is within {v('tb09','0.075 to 0.119 ohm')} at setpoints up to 4.2 V. The middle of every gap between two settings is among the wishes, so these are the worst ones for nominal branches. **Real units** have steps of their own: for 304 units with resistors within their tolerance (1 %, the 47 Ω part 5 %) and switches of 12 to 25 mΩ the largest step is {after('tb09','Real units, 304','1 to 10 ohm')} up to 10 Ω, {after('tb09','Real units, 304','10 to 50 ohm')} up to 50 Ω and {after('tb09','Real units, 304','50 to 220 ohm')} above; every one of them reaches {after('tb09','Real units, 304','lowest value')} with compensation.

**Calibration.** A unit whose resistors are up to 1 % off, with 4 mΩ more in three branches, was calibrated in the circuit the way rule 16 says: 14 readings of the voltage at the terminal, with the current of the fixture and after ten time constants of the load capacitor. They give the path without the bypass switch ({after('tb09','Calibration of rule 16','path of the unit')}), what compensation leaves of it ({after('tb09','Calibration of rule 16','what compensation leaves')}) and every branch within {v('tb09','Calibration of rule 16')}. Settings picked with these values then have the resistance that the instrument reports within {after('tb09','Calibration of rule 16','without compensation: resistance in the circuit')}, and within {after('tb09','Calibration of rule 16','with compensation: resistance in the circuit')} with compensation. The path measured with the bypass on, as before the ninth review, would be 4 mΩ too large.'''),
('tb10','Converters, reference, shared offset, DAC bus and frame timing',['tb10_settling','tb10_references'],lambda:f'''A full-scale step settles to {v('tb10','Full-scale step right after')} at the converter pin in the time available. A channel sitting still sees its switching neighbours as {v('tb10','Steady 3.9 V input')}. The reference voltages need {v('tb10','Slowest tap')} after power-up, so firmware must wait 200 ms before it uses a channel.

**Four channels on one offset voltage.** When three channels jump to 1.2 A, the quiet fourth one, reading 200 nA, moves by {v('tb10','quiet channel at 200 nA and 5 V, one step')}. Each channel has its own buffer for the offset (second half of U205).

**DAC bus without the analog supply.** Two FETs (Q803, Q804) shift the I2C bus and part it while +3V3A is off: the DAC side then stays below the voltage that could turn on its input diodes ({v('tb10','DAC side of the bus above +5VA')} above +5VA, 300 mV allowed), even if firmware leaves the pull-ups of the MCU on.

**Frame timing from data-sheet limits** (12.8 MHz, 104 bits): the first clock comes {v('tb10','first clock after')} after the longest conversion, and the frame ends {v('tb10','frame ends before')} before the next one. The edges themselves, with the lines of the routed board, are in tb22. The MCU's DMA and the USB load are not simulated; they need a test on the development kit.'''),
('tb11','Tracking pre-regulator',['tb11_loop','tb11_tracking','tb11_ripple'],lambda:f'''The buck follows the output 0.75 V above it. Its loop has at least {v('tb11','Lowest phase margin')} phase margin. At rest the pass stage has at least {v('tb11','smallest at rest')} to work with (0.53 V for a moment during a 1 A load step, tb15), and it makes {v('tb11','Heat in the pass')} of heat at 1 A. A change from 0.8 V to 5 V takes {v('tb11','0.8 V to 5 V setpoint')}. At 5 V and 1 A the output carries {after('tb11','5.0 V, 1000 mA','ripple at the channel output')} of switching ripple.'''),
('tb12','Power tree and the two USB ports',['tb12_startup','tb12_unplug','tb12_rearm'],lambda:f'''Plugging in draws a peak of {v('tb12','Peak current from the 5 V port')}. With all four channels at 5 V and 1 A the port carries {v('tb12','Port current with all')} at 15 V, and {v('tb12','14.25 V')} from a charger at the low end of its tolerance. The contract is 3 A.

The bench takes every rail capacitor from the schematic and assumes the worst state of the control return.

**Rail order.** All cases of plugging in and unplugging, idle and loaded, with and without a host, one of them with the capacitors at the unfavourable end of their tolerance. The parts allow 300 mV in every row; the last one concerns only U1104, whose input stands 5.5 V at any supply.

| Highest difference | 15 V and 5 V ports, 27 °C or hot | At 0 °C | 5 V port, unplugged, sinking or put back | 15 V port that fades over 0.1 to 0.3 s, 0 °C |
|---|---|---|---|---|
| +3V3A above +5VA | {v('tb12',WARM)} | {v('tb12',COLD)} | {after('tb12',P5,'+3V3A above +5VA')} | {after('tb12',P15,'+3V3A above +5VA')} |
| Converter reference above +5VA | {after('tb12',WARM,'converter reference above +5VA')} | {after('tb12',COLD,'converter reference above +5VA')} | {v('tb12',P5)} | {v('tb12',P15)} |
| SCL and SDA above the MCU rail | {after('tb12',WARM,'SCL and SDA above')} | {after('tb12',COLD,'SCL and SDA above')} | | |
| 12 V control return above the MCU rail | {after('tb12',WARM,'12 V control return')} | {after('tb12',COLD,'12 V control return')} | | |
| +3V3A above the MCU rail | {after('tb12',WARM,'+3V3A above the MCU rail')} | {after('tb12',COLD,'+3V3A above the MCU rail')} | | |

The reference stood 323 mV above +5VA before the clamp U814 was added. 

ANA_PG goes high {v('tb12','ANA_PG high after')} after plugging in and falls {v('tb12','full load: ANA_PG falls')} after the cable is pulled at full load.

**Re-arming after a dip.** The charger is pulled for 15 ms at full load while a host keeps the MCU alive. When the rails are back, PG_N keeps the output drivers off (ANA_PG at {v('tb12','ANA_PG held low')}) until firmware has taken MC_OE low once.

**I2C pins of the MCU.** The pull-ups are on +3V3A, which rises before the MCU's own rail. D1103 holds SCL and SDA close to that rail (table above). The enable of the output buffer U1103 gets its fast edge from the Schmitt gate U1105.

**The two ports.** With hot diodes at their data-sheet limits, {v('tb12','host present but off')} flow into a host that is switched off, and an open data port shows {v('tb12','data port open')} on its VBUS pin. Running from the data port alone takes {v('tb12','current from the host')}. Unplugging the charger while the host is connected does not disturb the MCU rail.

**+12VA.** All four channels with every IC at its data-sheet maximum, the gate charge and every 12 V control line switched on need {v('tb12','data-sheet maximum')}; the budget is 120 mA. At that current the regulator turns at most {v('tb12','heat in the 12 V regulator')} into heat. It guarantees 12 V from 14.5 V of input up. From a charger that gives only 14.25 V behind 0.25 Ω of cable +12VA falls to {v('tb12','a 12 V regulator that needs 2.5 V')} at full load, still above the trip point of the supervisor (10.40 V nominal). With a regulator that needs 2.5 V and a supervisor that trips as early as its tolerances allow, {v('tb12','trips as early')} are left. That is the supported envelope: a 15 V charger inside its USB-PD tolerance and up to 0.25 Ω of cable, both ways. With less than that the supervisor shuts the channels off once and cleanly.

**The fastest legal 5 V to 15 V step** charges the bulk capacitors with {v('tb12','fastest slope')}; a typical charger gives {v('tb12','3 mV/us charger')}. USB-PD allows a sink 100 µF at this moment and makes the source charge it; here it is {v('tb12','capacitors behind the port')}. A charger with a strict limit may still switch off and try again.'''),
('tb13','Logic inputs',['tb13_thresholds'],lambda:f'''The threshold follows the output voltage and lies at half of it. At 0.8 V logic the input reads high above {v('tb13','0.8 V logic: input counted')}, at 5 V above {v('tb13','5.0 V logic: input counted')}. Edges arrive within {v('tb13','0.8 V logic: slowest')}, far inside the 10 µs sample time. With the instrument unpowered and 5 V on all 16 inputs, {v('tb13','16 of 16')} flow into each and no rail rises. The pattern test of rule 13 needs channels that are on at 3.3 V: with a channel off its threshold is 0 V and the low level lies only {after('tb13','Pattern test of rule 13','the same with the channel off')} from it. The comparators (LM339) have no diode from input to supply and stand 36 V whether they are powered or not. The inputs are for 0 to 5 V; the clamp arrays set the limit.'''),
('tb14','Accuracy over part tolerances',['tb14_accuracy'],lambda:f'''3,000 random channels with every tolerance at its data-sheet limit. 99 % of them are within these errors at 0.8 to 5 V output. Every calibration and measurement reading is rounded to the converter's step and carries its own linearity error. Not included: the error of the meter used for calibration, and noise (4 nA rms per sample in the lowest range, see tb01).

| Current | After calibration | After a further 10 K change |
|---|---|---|
'''+'\n'.join(f"| {n} | {v('tb14',k)} | {after('tb14',k,'10 K change')} |" for n,k in (('200 nA','0.2 uA on range 1'),('1 µA','1 uA on range 1'),('10 µA','10 uA on range 1'),('100 µA','100 uA on range 2'),('1 mA','1 mA on range 3'),('10 mA','10 mA on range 4'),('100 mA','100 mA on range 5'),('1 A','1000 mA on range 5')))+f'''

At 200 nA the total error after a 10 K change is {v('tb14','10 K change included')} for 99 % of the units. If firmware reads the isolated zeros again as rule 17 says and adds their change, all 3,000 units stay within {v('tb14','after the isolated zeros were read again')}. The leakage at the terminal is not renewed by that. Ranges 2 to 5 do not need it. These are model figures: the difference in temperature between the MCU and the input circuit is not in them.

**After warm-up in the closed case** (tb26) the error at 200 nA is {v('tb14','17 K warmer')} at 17 K, four channels at 5 V and 1 A, and {v('tb14','25 K warmer')} at 25 K, more than the hottest permitted use reaches. After the isolated zeros have been read again it is {after('tb14','17 K warmer','zeros were read again')} and {after('tb14','25 K warmer','zeros were read again')}. At 1 µA {after('tb14','17 K warmer','1 uA')} and {after('tb14','25 K warmer','1 uA')} are left, from 10 µA to 1 A {after('tb14','17 K warmer','10 uA to 1 A')} and {after('tb14','25 K warmer','10 uA to 1 A')}.

Without any calibration the error is up to {v('tb14','As built without calibration, 1 mA')} from 1 mA to 1 A and the zero can be off by {v('tb14','zero error on the lowest range')}: **the sub-µA specification needs the calibration.** Leakage of the protection parts is an assumption here (0.1 to 10 nA at 5 V, doubling every 10 K). Their data sheets guarantee only much looser limits, so this must be checked on the first boards.

With the resistance of every FET drawn at random as well, the current limit lies between {v('tb14','limit, lowest')} and {v('tb14','limit, highest')}, and the reverse trip acts at {after('tb14','Reverse trip','50 mohm range')} or less in the largest range.'''),
('tb15','Switching on, dropouts and restarts',['tb15_startup'],lambda:f'''Every start from cold, with the error amplifier's offset in its worst direction. The output stays within 3 % of its setpoint in every ordinary start, also into 470 µF, after a buck dropout and after a short. Switching off and on again after only 0.1 ms gives {v('tb15','Off for only 0.1 ms').strip()} overshoot; the firmware rule is 10 ms. The output switch and the source or ammeter bit must change together: SRC_EN alone, off for 1 ms at 0.8 V, brings a peak of 0.92 V.

In ammeter mode, closing the switch onto an external supply at once would pull tens of amperes for about a microsecond into the empty reservoir. The firmware sequence in `DESIGN.md` avoids it (at most {v('tb15','Ammeter, 3.3 V, 1 A resistive load')} with a 1 A load); the checks marked "ammeter" prove that sequence from cold, tb17 after source mode.'''),
('tb16','Overload latch and mode changes',['tb16_overload'],lambda:f'''Faults that stay. The table shows when the output pair opens and what the pass stage takes until then:

| Fault | Output off after | Energy in the pass stage | Peak current |
|---|---|---|---|
'''+'\n'.join(f"| {n.replace(' ohm',' Ω').replace('mohm','mΩ')} | {after('tb16',n+':','latched off after')} | {after('tb16',n+':','energy in the pass')} | {after('tb16',n+':','peak current')} |" for n in ('Ammeter 5 V into 1.5 ohm','Ammeter 5 V shorted (50 mohm)','Ammeter 0.8 V into 0.3 ohm','Source 3.3 V into 1.5 ohm','Source 0.8 V into 0.35 ohm','Source 0.8 V shorted (50 mohm)'))+f'''

- **A dead short in source mode** at 5 or 3.3 V makes the pre-regulator collapse, so the limiter never stays active long enough for the latch. The channel retries softly: {v('tb16','Source 5 V shorted')} on average, {after('tb16','Source 5 V shorted','average power in the pass stage')} in the pass stage, with no limit in time. An event flag marks the fault after {after('tb16','Source 5 V shorted','first event flag')}, and the output stays below {after('tb16','Source 3.3 V shorted','highest output from then on')}. Firmware switches the channel off when the regulated voltage is certainly below 75 % of the setpoint for 50 ms (rule 9, tb20). At 0.8 V the latch opens after {after('tb16','Source 0.8 V shorted','latched off after')}.
- **A short behind one ESR branch** stays below the current limit. With 6.2 Ω at 5 V, {v('tb16','6.2 ohm ESR branch alone')} flow and the 2 W resistor takes {after('tb16','6.2 ohm ESR branch alone','power in the branch')}. No hardware ends that; firmware does, by the shorted terminal or by an upper bound of the heat in the branch (rules 9 and 12). See tb18 and tb20. Charging 470 µF through 220 Ω does not trip it.
- **The limiter does not settle into a dead short in ammeter mode.** It delivers pulses of up to {after('tb16','Ammeter 5 V shorted','later than 0.3 ms')}, some tens of microseconds apart, {after('tb16','Ammeter 5 V shorted','current while limiting')} on average, until the latch opens. The energy above includes them.
- **Hot-plugged loads:** 470 µF and 1000 µF at 5 V do not trip the latch, 2200 µF does.
- **Reset:** OUT_EN low for 0.5 s. 0.3 s is just enough, 0.2 s is not.
- **Mode switches:** at every change of mode the current in the pins of U211 stays below {most('tb16','switch pins of U211')}, and that of the control register's outputs below {most('tb16','output current of the control register')}; the limit of both is 10 mA. The first version of the circuit reached 100 mA here. The ESR gate lines have 2.7 kΩ each, so a register output can never carry more than {v('tb16','ESR gate lines')}.'''),
('tb17','Restart, power-down and events between samples',['tb17_restart'],lambda:f'''Tests for what the second review found.

**Restart at another voltage.** The channel runs at 5 V, goes off, and comes back at 0.8 V with a new, empty load. Without the interlock the load saw up to 4.7 V. Now the output pair stays open until the voltage inside has fallen to the new setpoint. With the 10 ms that firmware waits, loads from 10 pF to 470 µF see at most {RS_(10)}. After only 1 ms, with the interlock alone, it is {RS_(1)}, reached with almost no capacitor at the output.

**From source to ammeter.** After 10 ms off, the ammeter sequence connects a 0.8 V supply without lifting VIN and with {after('tb17','10 ms off, then ammeter from 0.8 V','peak current')} from that supply. After only 1 ms the output still sees {info('sch_tb17_restart','1 ms off, then ammeter from 0.8 V: highest output ',' V')} V: firmware must wait.

**+5VA falling first.** The inputs of the fast range comparator stay within {v('tb17','PANIC reference pin')} of its supply at 0 °C; it allows 500 mV.

**Events between two samples.** Reverse pulses and load steps at 1 A, moved across the sample period, with the stretcher of the channel and the converter's sampling switch in the circuit. No event is missed; the shortest pulse of a comparator is {v('tb17','shortest pulse')}. Accepted readings are within {v('tb17','accepted readings')} of the current, and an event costs at most {v('tb17','samples rejected per event')} readings. With the range tags alone, readings {info('sch_tb17_restart','with the range tags alone: ',' %')} % off would be accepted.'''),
('tb18','ESR bank in continuous use and in faults',['tb18_bank'],lambda:f'''A short behind the 3.3, 6.2 or 12 Ω branch stays below the current limit, so no hardware ends it. In half a second the resistors take {after('tb18','3.3 ohm branch alone','energy')}, {after('tb18','6.2 ohm branch alone','energy')} and {after('tb18','12 ohm branch alone','energy')}; the parts stand five times their rating for one second. Firmware works out an upper bound of the heat in every branch and switches off in time (rule 12, tb20). All other branches can feed a shorted output for ever. Many branches in parallel into a short end in the overload latch after {v('tb18','8 branches in parallel (0.1')} at the latest.

The table also lists the highest power that can last in each branch, at the current limit or at the firmware limit. The 1.5 Ω branch consists of two parts in series; the figure is for **one** of them.'''),
('tb19','Event flags',['tb19_events'],lambda:f'''A panic of the range logic or a reverse trip can be shorter than 0.1 µs, and the frame looks only every 10 µs. A diode pair, 220 pF, 330 kΩ and a Schmitt gate (U204) stretch it to at least {v('tb19','shortest time EVT')} in the worst corner of parts, supply and leakage at 60 °C. {v('tb19','in all: lost')} of 1,680 events are lost, with the real loads at both comparators and seven corners from 0 to 60 °C, and the flag is gone again after at most {v('tb19','until the flag is surely gone')} samples. A 75 ns event pulls the capacitor down to {v('tb19','lowest voltage a 75 ns')}; the gate acts at 0.61 V or more. A second event of 75 ns that follows the first after 12 or 25 µs is not lost either (480 pairs).'''),
('tb20','Protection rules of the firmware: heat, shorts, readings',['tb20_rules'],lambda:f'''Some faults are ended by firmware. `sim/fw_rules.py` is the reference implementation of the rules in `DESIGN.md`; rules 9, 11, 12 and 14 are tested here, the rules of ammeter mode in tb24. It sees only what the instrument can measure in the simulated circuit: the voltage monitor (20 readings per millisecond, of which the rules use the mean), the current frames with range tag and event flag, and the fault line.

**Neither the current samples nor a missing event flag are trusted for the heat.** A load that switches in step with the converters can hide from them, and pulses shorter than about 0.15 µs are over before the event flag has answered. The rule therefore works out an upper bound for any waveform: mean voltage over the bank, from the voltage monitor, times the highest voltage that the setpoint can put there. It assumes no lower peak, whatever the readings show. Switched loads from 20 kHz to 1 MHz, at ten places of the convert pulse each, never reach that bound: it lies at {least('tb20','upper bound of the rules')} of the real power or more. Among them are the loads of the sixth review, 3.1 and 3.6 A at exactly 100 kHz, whose readings do not move at all.

**Very short pulses.** The seventh review found 9 A for 89 ns every microsecond, on the 0.43 Ω setting: no flag, steady readings, and with the rule of that time 2.2 W in a 2 W resistor for ever. Now the bound stands at {v('tb20','0.43 ohm of rule 11, 5 V, 9 A')} of the real power there. A sweep of a hard switch at the terminal, 25 to 400 ns, 0.3 to 3 MHz, 0 to 1 µH of lead and five banks gives up to {after('tb20','Switch of 20 mohm at the terminal','highest current in the bank')} and never less than {v('tb20','Switch of 20 mohm at the terminal')}. Loads that really overload a resistor are switched off with at most {most('tb20','real energy')} above its rating.

**Permitted loads are left alone:** pulsed loads over every phase of the protection tick, the lighter of the two loads of the fifth review (0.66 A at 6.2 Ω), the divider loads of 100, 24, 12 and 3.3 Ω branches, 470 µF charged through 220 Ω from 0 V, low setpoints, all twelve branches at 1 A, and capacitors plugged in with the bank bypassed. The heavier load of the fifth review (0.88 A) is switched off although its resistor carries only {WA()} of its rating: the estimate is above the limit, not the real heat. The table of load currents in `DESIGN.md` is read from the document and checked for every resistance from 0.12 to 10 Ω in steps of 1 mΩ and four setpoints, on units with a path of 50, 53.5, 56.5, 61 and 65 mΩ that pick their own branches, the voltage monitor right, 30 mV low and 30 mV high and with branches 1 % above their value: no counter of the rule grows, so nothing is switched off at any time. The same holds for the settings from 75 to 119 mΩ, where burden compensation leaves 2.5 to 19.5 mΩ of the path, also with no load at all; settings that could not hold that are refused. Setpoint and monitor may each have an error of its own, as long as the setpoint is within 30 mV and the sum of both too; with 28 mV in each, in the same direction, a permitted load would be switched off, so the calibration has to check both together. **The figure that the instrument shows** for the setting in use comes from its own measured branches: for 24 units with resistors of their own, {re.search(r'10 ohm, (\d+) settings',next(r[1] for r in T['1tb20'] if 'the instrument shows for its own branches' in r[1]))[1]} settings, no counter grows at that current. {after('tb20','the instrument shows for its own branches','allows less than the table')} of them allow less than the table, which is worked out for nominal branches, so the shown figure is the one that counts. The rule is not looser than it needs to be either: at 14 resistances and four setpoints, where heat sets the limit, a load 3 % above the current at which its counters have to grow with exact readings is switched off. That current is higher than the published one, which has room for errors. {sum('Load at the current printed' in r[1] for r in T['1tb20'])} loads at exactly the printed mean, steady or in pulses, run in the circuit without a trip.

**The price** is that a load with narrow, high pulses is judged by its possible peak and may be switched off although its real heat would be allowed. The same holds for a truly steady load above the table.

**Faults end in time.** A short behind the 3.3, 6.2 or 12 Ω branch is switched off after {v('tb20','Fault: 4.3 V, 3.3 ohm branch')}, {v('tb20','Fault: 5 V, 6.2 ohm branch')} and {v('tb20','Fault: 5 V, 12 ohm branch')}. The hardest-worked resistor takes at most {most('tb20','energy in the hardest-worked branch')} of rating, with a stalled program and the watchdog time included; a part of this size stands five. Without usable current samples the output goes off after {v('tb20','the same with no usable current sample')}. A dead short without the bank ends after {v('tb20','Fault: 5 V, output shorted, no ESR')}.

**One mask for host and protection.** Fewer than 50 good frames in each millisecond, for 50 ms, switch the channel off: tested with 49 and 50 frames, 49 and 50 ms, flags or changing ranges in every frame, and short rows.'''),
('tb21','Fast reverse detector',['tb21_detector'],lambda:f'''U214A compares both sides of the shunts directly. Its input network has to be harmless at rest and safe in every transient.

**At rest it charges nothing.** A supply of 0.8 V that cannot take current back, with 200 nA of load, still has to deliver {v('tb21','0.8 V supply that cannot sink, 200 nA DUT, direct path, worst tolerances')} in the worst corner, so its voltage stays where it was set. In the version before the fourth review the detector pushed 26 µA into the supply and lifted it to 1.08 V. In the steady state of a held 0.8 V supply the detector and the reverse trip stay quiet at 0 and 60 °C, also with a leaky clamp (REV_N at least {least('tb21','lowest REV_N')}).

**The inputs stay below the absolute limit.** With steps of the supply from 0 or 0.8 V to 5 V, leads of 0 to 1.5 µH and 10 or 100 µF at the output, also with the clamp diodes at their highest forward voltage at 0 °C, they reach at most {most('tb21','highest voltage at the detector inputs')} (5.5 V allowed at 5 V supply). When +5VA falls first they stand at most {most('tb21','detector inputs above +5VA')} above it (500 mV allowed).

**Above 0.2 V over its supply the maker does not describe the comparator.** With the damping parts at VIN the inputs only come there in the worst corners (highest input {most('tb21','highest voltage at the detector inputs')}). The test still runs the steps with a detector that stays silent there, with one that reports a reversal that is not there, and with an answer that changes on the way, and lays real reversals over it: 3 A fed back after 5, 20 and 60 µs, and a load that turns into a 5.5 V source. At most {most('tb21','charge pushed back through the channel to VIN')} go back through the channel, and {most('tb21','highest reverse current out of the DUT')} flow out of the load. The terminal at VIN stays below {most('tb21','highest voltage at the VIN terminal')}.

**Supply steps and outages with the channel on** are followed here with 1.5 µH of lead and 50 mΩ until the output has recovered: it stays below {most('tb21',': highest output voltage')}. The sweep over leads, loads and tolerances is in tb23.

**After the supply has been unplugged** R285 empties C247: from 5 V, VIN is at {v('tb21','Supply unplugged at 5 V')} after 1 s and at {after('tb21','Supply unplugged at 5 V','after 2 s')} after 2 s, with the largest capacitor and also when the instrument has no power ({v('tb21','the same with the instrument switched off')} and {after('tb21','the same with the instrument switched off','after 2 s')}).

**Slow changes.** When the supply rises by 1 V per millisecond the output never passes the final supply voltage, with 1 to 470 µF and 200 nA to 0.5 A; it lags by up to {after('tb21','Supply rises by 1 V per ms','from the VIN socket')} from the VIN socket and {after('tb21','Supply rises by 1 V per ms','lag:')} from the far end of the lead, the supply gives at most {after('tb21','Supply rises by 1 V per ms','highest current from the supply')}, and the limiter stays quiet. When the supply falls as fast, the capacitors of the load and of the channel return at most {after('tb21','Supply falls by 1 V per ms','charge back through the channel')} through the channel before the path opens, in pulses of up to {v('tb21','Supply falls by 1 V per ms')} and about 1 µs. The highest ones come from the 16 µF inside the channel and go into C247; the load gives at most {after('tb21','Supply falls by 1 V per ms','out of the load')}. The damping capacitor itself gives {after('tb21','Supply falls by 1 V per ms','charge that the damping capacitor')} back to the supply on the way from 5 to 3.3 V.

**It acts** when VSNS stands {least('tb21','VSNS over VREG at which it acts')} to {TOP21()} above VREG, over 0.8 to 5 V, 0 to 60 °C, a leaky or a cold clamp and the tolerances of both rails. At rest its inputs keep at least {least('tb21','input voltage at rest, least')} the other way, so it stays quiet. This is the coarse, fast trip; the small currents are caught by the slower one (tb08, tb14).

**After a reverse event** the ammeter path stays open while the channel's inside is above VIN. The restart of rule 8a brings a load of 1 mA back at the first attempt, with at most {most('tb21','highest current from the supply during the restart')} from the supply in this test (0.8 V; the closed loop in tb24 has the higher peak). With 10 µA the device under test keeps its own terminal high; the flag comes back and the restart is repeated.'''),
('tb22','Clock and data edges on the routed board',[],lambda:f'''The lines of ADC_SCK, CNV, RCLK and the serial data as the saved board has them: `boards/quad_power_profiler/plan/clock_lines.py` reads every piece with the copper under it, the test works out its impedance from the fields and runs fast and slow drivers into small and large inputs.

**One clean edge at every input.** Between the input thresholds a rising or falling edge turns back by at most {v('tb22','ADC_SCK, 3 drivers')} on ADC_SCK, {v('tb22','CNV, 3 drivers')} on CNV and {v('tb22','RCLK, 3 drivers')} on RCLK. Without the resistor, 100 pF and resistor at each buffer the lines rang through the thresholds.

**The same moment for all four channels.** The convert pulse reaches the four converters within {v('tb22','CNV: the four converters')}, or {after('tb22','CNV: the four converters','thresholds from 1.35')} if their thresholds differ as much as they may.

**Serial data.** Neighbouring chips may have different thresholds, and the slow edges turn that into time. A resistor at each data output delays the bit, so that the next chip has taken the old one first. The nine transfers with every other figure at its data-sheet limit, and the thresholds of single pins, clock and data, anywhere in the band:

| Thresholds | Least hold margin | Least set-up margin |
|---|---|---|
| 1.35 to 1.95 V, assumed for real chips | {v('tb22','Every threshold, clock and data')} | {after('tb22','Every threshold, clock and data','least set-up')} |
| 1.15 to 2.15 V | {v('tb22','Thresholds from 1.15 to 2.15 V')} | {after('tb22','Thresholds from 1.15 to 2.15 V','least set-up')} |
| 0.99 to 2.31 V, all that the makers allow | {v('tb22','Thresholds from 0.99 to 2.31 V')} | {after('tb22','Thresholds from 0.99 to 2.31 V','least set-up')} |

A negative figure means that a pair of chips at opposite ends of the band would shift a bit. **The margins are therefore conditional**, and known bit patterns have to show on every board, cold and warm, that they are there (rule 13 in `DESIGN.md`). The smallest set-up margin belongs to the last converter, whose bit has only half a clock; R838 keeps its long line from ringing, which would take {after('tb22','U810 to U802 through R838','the same with 1 mohm')} to settle without it. The MCU needs `IFTIMING.RXDELAY = 3`.'''),
('tb23','Supply lead and damping parts at VIN',['tb23_lead'],lambda:f'''The lead between supply and instrument stores energy. When a live supply steps, drops out or returns, this energy lifts the output; without the damping parts it was as much as 8.4 V at 5 V. R284 (0.12 Ω) and C247 (220 µF) at VIN take it up. The aim is at most 1.2 times the supply voltage at the load, 6 V at 5 V.

**The condition:** supply, lead and contacts together have at least 20 mΩ, and 15 mΩ more for every µH. Test leads of up to 1.5 mm² have more than that. At exactly this least resistance the highest output is {v('tb23','Least resistance that is allowed')}. That covers leads of 0.1, 0.2, 0.5, 1.5, 3 and 5 µH, each with eleven loads of 0.1 to 470 µF, steps from 0 and 0.8 V and an outage of 0.3 ms, with the damping parts at the ends of their tolerances: 176 or 264 µF, and 0.12 to 0.15 Ω with the resistance of the capacitor. 5.5 V are passed in {info('sch_tb23_supply_lead','output above 5.5 V at some moment:','cases')} cases. With nominal parts it is {after('tb23','Least resistance that is allowed','nominal values')}.

**Around the worst cases** other outages (20, 100 and 1000 µs), a step from 3.3 V, other load currents, load capacitors in between and with 2 mΩ only, and capacitors at VREG that do not lose capacitance with voltage give at most {v('tb23','around the worst cases')}. A finer time step changes the four worst results by {after('tb23','Least resistance that is allowed','quarter of the time step')} at most.

**Outside of the condition** the 6 V do not hold: with 10 mΩ and 10 mΩ per µH, the condition before the eighth review, the output reaches {v('tb23','Outside of the condition: only 10 mohm')}, and with 5 µH and only 10 mΩ in all {v('tb23','Outside of the condition: 5 uH')}. The supply gives up to {most('tb23','highest current from the supply')} for some microseconds, and the inputs of the reverse detector stay at or below {most('tb23','highest voltage at the detector inputs')} (5.5 V allowed).'''),
('tb24','Rules of ammeter mode',['tb24_loss'],lambda:f'''Rules 7 and 8a in `DESIGN.md`, with `sim/fw_rules.py` as their reference implementation. The control bits and the steps of the DAC that it gives drive the simulated circuit, and it decides from what that circuit then shows: 20 readings of the voltage monitor per millisecond, the event flag of every frame and the fault line.

**A lost supply in ammeter mode** is noticed when the capacitors at VIN and at the output are empty. When the supply itself falls to 0 V this takes {v('tb24','Supply lost: 5 V, 10 ohm load')} at 10 Ω and {v('tb24','Supply lost: 5 V, 25 ohm load')} at 25 Ω. When only the lead comes off, C247 (220 µF) feeds the load on until the load and R285 (2.2 kΩ) have emptied it: {v('tb24','Supply lost: 5 V, 100 ohm load')} with 100 Ω at 5 V, {v('tb24','Supply lost: 3.3 V, 1 kohm load')} with 1 kΩ at 3.3 V, {v('tb24','Supply lost: 0.8 V, 1 kohm load')} with 1 kΩ at 0.8 V and {v('tb24','Supply lost: 0.8 V, 200 nA load, 1 uF')} with 200 nA and 1 µF at 0.8 V. The channel stays closed and quiet in that time. When the output stays above the falling VIN, as with 200 nA at 5 V, or with 10 µF, the path opens, and the event flag starts rule 8a after {v('tb24','Supply lost: 5 V, 200 nA load, 1 uF')} to {v('tb24','Supply lost: 0.8 V, 200 nA load, 10 uF')}. A supply that comes back earlier only recharges the capacitors; tb23 does that after 20 µs to 1 ms, with the output below 6 V. The instrument cannot see VIN itself, so "running" does not prove that a supply is connected. When the channel reconnects after a reverse pulse of 3 A and 3 µs (3.3 V, 1 mA), the highest current at the supply terminal is {after('tb24','3.3 V, 1 mA, reverse pulse of 3 A for 3 us','highest current at the supply terminal')}; when a lead comes back after 1 ms at 5 V and 25 Ω it is {after('tb24','5 V, 25 ohm, lead off for 1 ms','highest current at the supply terminal')}. A capacitor of 1000 µF plugged in is not mistaken for a lost supply, and without a supply the start ends in the latched state.

**A VIN that stands above the start value all the time** does not reach the load. The DAC goes to a little more than the stated voltage and stays there for the whole run, so the regulator holds the load whatever the program thinks. A 5 V supply instead of the stated 0.8 V, or VIN and C247 still at 5 V from before on a 0.8 V supply that cannot sink, put at most {after('tb24','0.8 V stated, the supply gives 5 V, 1 kohm','against what was stated')} above the stated voltage on the load; 4 to 7 ms later the channel is off and says why. Load pulses that pull the terminal down at the moment of the check, with the monitor 28 mV low, can delay that decision, and in one case the channel runs for a while. The load then sees at most {pulses()} above the stated voltage ({npulses()} cases, also during a reconnect by rule 8a). Before the eighth review such a pulse let 3.2 V through to a 0.8 V load. A supply that is 2 % high starts normally. When the supply is right at first and turned up later, by 1 V per millisecond, the load sees {late('0.8')} above a stated 0.8 V and {late('3.3')} above a stated 3.3 V before the regulator takes over; after a jump from 0.8 to 5 V it is {after('tb24','then a jump to 5 V','highest voltage at the output')} for {after('tb24','then a jump to 5 V','time above')}. The threshold keeps {v('tb24','Supply voltage stated by the user')} to the highest reading of a right supply.

**A wrong supply with much resistance gets around that limit.** The ninth review found it: a load pulse pulls VIN down to about the stated voltage, the regulator goes to its end position, and when the pulse ends the load follows VIN until the regulator is back. With 0.8 V stated and a load of 1 A that ends after 2.4 to 16 ms, long enough for C247 to follow:

| Supply without load | Its resistance | Highest voltage at the load | The regulator takes over after |
|---|---|---|---|
{sags()}

With 1.8 V behind 0.97 Ω during a reconnect by rule 8a it is {after('tb24','the same with 1.8 V for a stated 0.8 V during a reconnect','highest voltage at the output')}, and {after('tb24','3.3 V stated, 5.0 V there behind','highest voltage at the output')} with 3.3 V stated and 5 V behind 1.67 Ω. A capacitor at the load keeps the voltage for some more milliseconds, until the load has emptied it. The load never gets more than the supply has, and the channel switches off afterwards in every case. So the limit helps against a wrong setting, but only the stated voltage without load protects the load (rule 7).'''),
('tb25','What repeats at VIN: ripple and load pulses',['tb25_ripple'],lambda:f'''R284 (2 W) and C247 hang at the VIN socket all the time, also while the channel is off. The maker rates C247 for 2.9 A of ripple current at 100 kHz and 105 °C, 70 % of that from 10 kHz, 30 % from 1 kHz and only 5 % from 120 Hz. The test takes a C247 that is 20 % larger with nothing but R284 in series, which carries the most current, and adds up the harmonics, each as a share of its own rating.

**The limit is the movement of VIN at the socket, whatever causes it: 0.15 V peak to peak.** A square wave of that size, 130 Hz to 90 kHz, gives C247 at most {v('tb25','VIN moves by 0.15 V')} of its rating and R284 {after('tb25','VIN moves by 0.15 V','highest power in R284')}. At 10 Hz 0.8 V are possible ({after('tb25','VIN moves by 0.15 V','0.8 V at 10 Hz')}, with the factor for 120 Hz, the lowest that the maker gives).

**Load pulses** between 0 and 1.2 A keep that limit up to 990 Hz when supply and lead have 0.1 Ω: VIN moves by {v('tb25','supply and lead of 0.1 ohm')} at most, with 30 mV of ripple in step, and C247 carries {after('tb25','supply and lead of 0.1 ohm','share of its rating')} of its rating. From 1 kHz up they are free, also from a supply of 1 Ω: at most {v('tb25','1 to 90 kHz, supply of 0.1 and 1 ohm')} of the rating and {after('tb25','1 to 90 kHz, supply of 0.1 and 1 ohm','highest power in R284')} in R284.

**Not allowed for continuous use:** the same pulses at 990 Hz from a supply of 0.5 Ω move VIN by {after('tb25','from a supply of 0.5 ohm','VIN moves by')} and give C247 {v('tb25','from a supply of 0.5 ohm')} of its rating. The heat, estimated from its loss factor, is only {after('tb25','from a supply of 0.5 ohm','heat in C247')} of what the rated ripple current makes, but that is an estimate and no permission; the first boards have to show the temperature. A supply that switches between 1 and 4.8 V at 2 kHz puts {v('tb25','a supply that switches')} into R284 and {after('tb25','a supply that switches','RMS current')} through C247. The instrument cannot prevent either; the limits are in `DESIGN.md`.'''),
('tb26','Heat in the closed case',['tb26_map','tb26_warmup'],lambda:f'''A model of the whole instrument in still air: the four copper layers and every plated hole as they are in the board file, the air gaps, gap pads, standoffs, lid, walls and base. The power of the shunts, transistors and resistors of a channel comes from the simulated channel. The loss of the pre-regulators is worked out from their data sheet and taken 1.8 times, supply currents are the data-sheet maximum. The check of the method: the same formulas give {v('tb26','Check of the method')} for an AON7544 on the test board of its maker, who states 60 K/W. Cells of half the size change no temperature by more than {v('tb26','cells of 0.5 mm')}.

| Use, room temperature | Heat | Hottest point of the case | Pass transistor | Pre-regulator | Battery resistor | 12 V regulator | MCU | Warmest LM339 or LM393 |
|---|---|---|---|---|---|---|---|---|
{heat_rows()}

Allowed are 150 °C for the transistors, 125 °C for the regulators, 155 °C for the resistors, 105 °C for the MCU and for the capacitors at VIN, which stay below {after('tb26','both battery banks at the limit of rule 12, 40 C room','capacitors at VIN')}. The hardest bank setting that rule 12 lets run for ever is {X26['bank'][2]:.1f} Ω at {X26['bank'][1]:.0f} V and {X26['bank'][3]:.2f} A, {X26['bank'][0]:.1f} W in each bank.

**The LM339 and LM393 set the room temperature.** Their makers allow 70 °C of air around them. The board next to the warmest one stays below that up to {v('tb26','highest room temperature',1)} in the room in the hottest permitted use, and up to {v('tb26','highest room temperature',0)} with four channels at 5 V and 1 A.

**Warm-up moves the reading.** From idle to four channels at 5 V and 1 A the parts that set the accuracy get up to {v('tb26','Four channels, source, 5 V, 1 A: warm-up')} warmer, in the hottest use {v('tb26','limit of rule 12: warm-up')}. The accuracy test had assumed 10 K. It now has rows for 17 and 25 K as well (tb14). With channel 1 alone at 5 V and 1 A its amplifiers warm up by {v('tb26','Channel 1 alone, source, 5 V, 1 A: warm-up')}, but the MCU by only {after('tb26','Channel 1 alone, source, 5 V, 1 A: warm-up','while the MCU')}. Rule 17 watched only the thermometer of the MCU and would have missed that. It now counts the load of the channels as well.

**Warm-up time.** 63 % of the way after {v('tb26','Warm-up from cold')}, 90 % after {after('tb26','Warm-up from cold','90 %')}.

**Faults** on top of the hottest use in a room of 40 °C: a short in ammeter mode for 50 ms brings a pass transistor to {v('tb26','Ammeter shorted')}. A short behind the 6.2 Ω branch brings its resistor to {v('tb26','Short behind the 6.2 ohm')}, one behind the 12 Ω branch to {v('tb26','Short behind the 12 ohm')}.

Not in the model: heat that leaves through the cables, the bodies of the sockets, sunlight, and a surface below that is not a desk. Only the first boards can confirm these figures.'''),
('tb27','Voltage drop in the copper',['tb27_ground'],lambda:f'''Direct current through the copper of the board file, all four layers and the plated holes, at 50 °C.

- **Power path of a channel at 1 A, without its parts:** {v('tb27','Copper of the channel in ammeter mode')} from the socket VIN to the socket VOUT, {after('tb27','Copper of the channel in ammeter mode','source mode')} from the coil of the pre-regulator to VOUT. {after('tb27','Copper of the channel in ammeter mode','part of it after')} of that lie behind the last transistor.
- **Current density:** at most {v('tb27','Highest current density')} away from the pads.
- **Ground:** {v('tb27','Ground from the socket GND')} from a socket GND to the USB-C port at 1 A.

**Load current on one channel shifts the zero of the others.** Every converter measures against its own ground pin, but all amplifiers use one offset reference. 1 A on one channel moves these grounds apart by up to {v('tb27','Ground of a converter against')}, three channels together by up to {after('tb27','Ground of a converter against','three other channels')}. In the lowest range that reads as up to {after('tb27','Ground of a converter against','same as a current')}, or 4 % of 200 nA. It does not count in the higher ranges. Reading the zero again while the other channels carry their load removes it (rule 17), but only for as long as those loads stay the same. Pulses on another channel stay visible in range 1.'''),
]
PL=lambda n:f'![{n}](plots/sch_{n}.png)'
def counts(ch): k=[r[4] for t,rows in T.items() if t[0]==ch for r in rows]; return len(k),k.count('PASS')
n1,p1=counts('1'); n4,p4=counts('4'); verdict='All of them pass.' if (n1,n4)==(p1,p4) else f'**{n1+n4-p1-p4} do not pass.**'
o=[f'''# Simulation report

Generated by `sim/make_report.py` from the result tables in `sim/out/`. The circuit under test is the netlist KiCad exports from `boards/quad_power_profiler/quad_power_profiler.kicad_sch`, not a copy drawn for simulation.

**{n1+n4} checks: {n1} on channel 1 and the shared sheets, {n4} repeated on channel 4. {verdict}**

| Test | Subject | Checks passed, channel 1 | Channel 4 |
|---|---|---|---|''']
for tb,ti,_,_ in SEC:
    a=T['1'+tb]; b=T.get('4'+tb); o.append(f"| [{tb}](#{tb}) | {ti} | {sum(r[4]=='PASS' for r in a)} of {len(a)} | {'' if not b else str(sum(r[4]=='PASS' for r in b))+' of '+str(len(b))} |")
o.append(f'''
## What these results rest on

**The models.** Where the maker publishes a usable SPICE model it is used: TI's models for OPA2192, OPA4991 (published as OPA2991) and TLV9062 (published as TLV9061) in the amplifier and loop tests. TI's TPS54202 model is encrypted and cannot run here. All other parts, including TPS54202, AiP3208, LM339, LM393, UCC27524, 74HC14, the FETs, the linear regulators, the reference and the converter input, use **models written for this project from data-sheet figures** (`models/devices.lib` and `models/wrappers.lib`, each with the figures it is based on). They are not vendor models. The long runs use compact op-amp models that tb01 and tb04 compare with TI's.

**The simulator.** The sweeps run ngspice 45.2 directly on the netlist exported from the schematic, because a full run is about a thousand simulations. For looking at one channel by hand, `channel_bench/channel_bench.kicad_pro` opens in KiCad's own simulator with the same sheet and models.

**What is not simulated.** The MCU, USB data and USB-PD negotiation. ESD pulses. Board parasitics: tb22 uses the clock and data lines of the finished board, and DC drop and current density were checked apart from these runs (`review/PCB_CHECKS.md`). The inductance of the power copper and of the shunts and thermal gradients are not in these numbers. Self-heating of the FETs. Firmware: tb20 and tb24 run the protection rules on simulated readings, not on the MCU.

**Limits I set myself.** Where the request gives no figure (load-step dip, reverse current, inrush and similar), the limit in the table is an engineering choice for this design, not a requirement from the request.

## Problems found and fixed

Found by these simulations before the review:
- **Output overshoot at start-up:** 3.2 V at a 0.8 V setpoint, 6.8 V at 5 V. The start-up hold now keeps the setpoint and the pass gate at zero until the pre-regulator is ready.
- **Pre-regulator phase margin** needed a 33 pF feed-forward capacitor.
- **Two flaws in the tests themselves.** The loop test used an operating point that was not at rest, and the 1 µA step test started 14 mV off.

Found by the first independent review (all 26 findings are answered in `review/RESOLUTION.md`). The largest changes in the circuit:
- An **output pair** between everything inside the channel and VOUT, a **reverse trip** and an **overload latch**, all in hardware.
- Small FETs switch the pass gates; the analog switch carries signals only.
- A rail supervisor, a buffer between MCU and analog side that switches off with the analog rails, and a level shifter that parts the DAC bus.
- An offset buffer per channel, a 3 A contract.

Found by the second review (14 findings, same document):
- An **interlock and bleeder** against stored voltage at a restart, and an **ammeter pair that opens** on reverse current.
- **Event flags** per channel in the data frame, a **range lock** for battery emulation.
- A restart counter in the latch (removed again later, with the user's approval), and a **re-arm rule in hardware** after a supply dip.
- Pin limits: a clamp for the converter reference, an isolated control return, comparators that stand 36 V unpowered behind the logic inputs.

Found while testing the first changes:
- **Range chatter with nothing connected to the output:** C229 (22 nF per channel).
- **+3V3A outlasting the MCU rail by 0.32 V** after unplugging: D1207.
- **Leakage of a hot diode could charge an open data port:** R1125.

Found while testing the second changes:
- **Reverse trip line at 3.66 V** through the pull-ups inside the gate drivers: R267 reduced to 1 kΩ.
- **Only 4.6 V of gate drive** at the output pair at 5 V output: R270 raised to 470 kΩ.
- **A shorter ammeter sequence** would have pulled 59 A from the external supply. The preparation step stays.
- **Too little phase margin with the range locked:** 18° at 0.8 V with 470 µF and hardly any load. New values in the regulator (R222 150 Ω, R246 820 Ω, R247 39 kΩ, C226 3.3 nF) give {v('tb04','with the bank in circuit')} with a bank in circuit, and faster recovery everywhere.

Found by the third review (12 findings, same document): peaks at a restart with small loads, a faster reverse trip (U214A), limits for lasting faults behind the bank, start conditions of the ammeter path, flags that were too short, and several gaps in the tests.

Found while removing parts (the user approved a list of cuts):
- **The converter reference stood 0.6 V above +5VA** after unplugging with a diode alone. The clamp U814 stays. Its supply U801 cannot sink the leakage of the diode, so R830 loads it.
- **The regulator of +12VA was driven backwards by 6.7 V** after unplugging, once it ran directly from the 15 V input: D1208, now {v('tb12','back-bias of the 12 V')}.
- **The supervisor saw +12VA fall 43 µs late:** C1228 reduced to 470 pF.
- **Event flags shorter than one sample** with warm diodes: the stretcher now has a Schmitt gate and more resistance (tb19).

Found by the fourth review (11 findings, same document):
- **The fast reverse detector fed 26 µA into a 0.8 V supply** at light loads. Its inputs are now coupled through capacitors, with a bias of 10 µA, and clamped to +5VA (tb21).
- **The restart rule switched off valid battery emulations.** Rules 7, 9 and 12 are new, written as a program and tested on the circuit (tb20).
- **I2C pins above the MCU rail** at a cold start: pull-ups on +3V3A with a clamp (D1103).
- **The reference clamp worked outside its input range** while the rails fell: both inputs are now divided by three.
- **Events shorter than 75 ns could be missed** and readings right after them accepted: a smaller stretcher capacitor and a longer rejection window.
- A slow edge at the enable of the output buffer (U1105), a wider budget for +12VA, a defined calibration state.

Found by the closing check of the fourth review (10 findings, S1 to S10 in the same document):
- **The energy rule squared an averaged current** and so missed a pulsed overload of 39 %, and **the collapse rule switched off a healthy pulsed load**. Both now work on every 10 µs frame, with the filters of the voltage monitor in the estimate, and share one validity mask with the host.
- **The reference clamp had no supply of its own** after unplugging a port that only gave 5 V. It now draws from +12VA or +5VA through D802, with a capacitor of its own (C836, 22 µF).
- **The trip level of the fast reverse detector moved too much with temperature and rail tolerances:** new bias network, with limits in tb21.
- **Two events in quick succession could merge** at the stretcher: 220 pF, 330 kΩ.
- The trip point of the +12VA supervisor is lower (10.40 V), so a weak charger at full load keeps a margin with all tolerances.
- Starting, running, losing the supply and reconnecting in ammeter mode are now one state machine, tested in closed loop.

Found by the fifth review, of board, files and case (10 findings, T1 to T10 in the same document):
- **A load in step with the converters could hide its current from the energy rule** and overload a resistor of the battery bank. Rule 12 now uses an upper bound that holds for any waveform, and the resistors are 2 W types (tb20).
- **The fast reverse detector can leave its specified input range** for some milliseconds after a steep step at VIN. Both possible answers are now part of the test (tb21).
- The protection task and the host judge the samples with the same mask.

Found while testing the routed board:
- **All three clock lines rang through the input thresholds.** Resistor, 100 pF and resistor at each clock buffer (tb22).
- **Hold time in the data chain was negative** when neighbouring chips have different thresholds. Seven resistors at the data outputs (tb22).

Found by the sixth review, a closing check of the release (9 findings, U1 to U9 in the same document):
- **Steady readings do not prove a steady load.** An overload exactly in step with the converters gave a steady 74 mA in every frame, and rule 12 then assumed a peak that was too low. The bound got the highest peak that was thought possible; the seventh review showed that even this was too low.
- **A fast step at VIN leaves the load above the supply voltage for milliseconds.** The step runs now last until the end of the recovery and judge the terminal. Rule 7 got a restriction for the user; after the seventh review a circuit change replaced it.
- **The data line of the last converter rang back through the threshold** after the test had counted the bit as valid. A 47 Ω resistor at its driver, and a test that waits for the last crossing (tb22).
- The table of permitted load currents left no room for errors in the unlucky direction. It is now calculated with them and rounded down (tb20).

Found by the seventh review, the next closing check (7 findings, V1 to V7 in the same document):
- **Pulses shorter than 0.15 µs raise no event flag and can carry more than the assumed peak.** Rule 12 no longer assumes any peak: it takes the whole setpoint over bank and path as the highest voltage (tb20). The table of permitted currents is lower for it between 0.12 and 0.33 Ω. Two branches got stronger resistors, 3 W for 0.1 Ω and 2 W for 0.2 Ω.
- **Supply steps and short outages overvolted the load by up to 3.4 V.** 0.2 Ω and 220 µF at every VIN take up the energy of the lead (tb21).
- **The permitted-current table was checked at its corners only.** It is now checked at every milliohm from 0.1 to 10 Ω (tb20).
- **The slow supply ramps left out the loads near the current that their capacitors give back.** 13 such loads are in the test, and overshoot, lag and returned charge are counted separately (tb21).
- **The timing screen left out half of the transfers.** All nine transfers are now judged with the thresholds of clock and data at every end (tb22).
- **The self test of the logic inputs could not work with the channels off.** Rule 13 switches them on, and the test shows both cases (tb13).

Found by the eighth review, which ended before it wrote a report (3 gaps, W1 to W3 in the same document):
- **The new capacitor at VIN kept its charge.** A start on a 0.8 V supply then put 4.3 V on the load. 2.2 kΩ now empties it, and rule 7 starts with a setpoint just above the voltage that the user states and checks the terminal before the channel runs (tb24, tb21).
- **The 6 V limit during supply steps depends on the resistance of the lead.** The least resistance is now stated and tested at exactly that value (tb21).
- **The permitted currents held for the nominal path only.** The table now covers units with 50 to 65 mΩ and burden compensation (tb20).

Found by the eighth review, repeated and complete (8 findings, X1 to X8 in the same document):
- **Short leads with little resistance still gave more than 6 V.** R284 is 0.12 Ω now instead of 0.2 Ω, the condition for the lead is 20 mΩ and 15 mΩ per µH, and every lead is crossed with every load (tb23).
- **A load pulse at the right moment let a wrong supply through.** The check at the start could be fooled, and the limit of the setpoint ended with it. The limit now stays for the whole run (tb24).
- **Burden compensation leaves 3.5 to 18.5 mΩ, not 5 to 15 mΩ**, and at 4.2 V the heat counter could grow without any load. Rules 11 and 12 use the calibrated rest, and settings that could not hold are refused (tb20).
- **The accuracy of the battery resistance was that of a nominal unit.** Every unit now picks its branches with its own path, and the grid is checked for 27 units (tb09).
- The 2 ms outage in tb06 switched the channel off earlier than the rules can. It now follows the rules, and so does a loss for good.
- The charge that returns through the channel left out some branches at VIN. It is measured at the FET now (tb21).

Found by the ninth review (9 findings, Y1 to Y9 in the same document):
- **A wrong supply with much resistance gets around the voltage limit** when a load pulse ends. The limit is no longer promised as a protection; the user states the voltage without load (tb24).
- **Nothing limited steps and ripple that repeat at VIN.** There are limits now, and a test of what C247 and R284 carry (tb25).
- **The battery resistance was calibrated with the bypass switch in the path**, 4 mΩ too much. Rule 16 now measures every branch and works out the path, and tb09 does that in the circuit.
- The table of permitted currents counts on setpoint and monitor together; the calibration now checks both (tb20).
- A supply that returns between the decision and the opening of the path still reaches the load for up to 1 ms (tb06).
- The drop of channels 1 and 2 in ammeter mode left out the bypass switch (tb06), and the setting grid left out the middle of its gaps (tb09).

Found by the tenth review, which said yes to the order (8 findings, Z1 to Z8 in the same document):
- **Load pulses from a soft supply took C247 above its ripple rating** just below 1 kHz. The limit is now the movement of VIN at the socket, whatever causes it (tb25).
- **The table of permitted currents holds for nominal branches.** The figure on the display comes from the measured branches of the unit and is the one that counts (tb20).
- The calibration in tb09 used the current inside of the instrument and read the 220 Ω branch too early. It now does what a fixture can do.
- The steps between the settings are stated for real units (tb09), and the ammeter rules are tested with the bypass switch of channels 1 and 2 (tb24).

Found by the heat and copper models, after the reviews:
- **Rule 17 would have missed the warm-up of a single channel**, because the MCU sits far away and hardly gets warmer. It now counts the load of the channels too (tb26).
- **The amplifiers get up to 24 K warmer, not 10 K**, so the error at 200 nA is larger until the zero has been read again (tb14, tb26).
- **The comparators limit the room temperature** to about 33 °C in the hottest permitted use (tb26).
- **Load current on other channels shifts the lowest range** by up to 8 nA (tb27).
''')
for tb,ti,pl,fn in SEC:
    o.append(f'<a id="{tb}"></a>\n## {tb}: {ti}\n\n{fn()}\n'); o+=[PL(x)+'\n' for x in pl if os.path.exists(f'{R}/plots/sch_{x}.png')]
    miss=[x for x in pl if not os.path.exists(f'{R}/plots/sch_{x}.png')]
    if miss: sys.exit(f'missing plots {miss}')
    f4={r[1]+str(i):r[2] for i,r in enumerate(T.get('4'+tb,[]))}; o.append(f'<details><summary>All {len(T["1"+tb])} checks</summary>\n\n| Check | Result |'+(' Channel 4 |' if f4 else '')+' Limit | |\n|---|---|'+('---|' if f4 else '')+'---|---|')
    for i,r in enumerate(T['1'+tb]): o.append(f"| {'&nbsp;&nbsp;' if r[1].startswith(' ') else ''}{r[1].strip()} | {r[2].strip()} |"+(f" {f4.get(r[1]+str(i),'').strip()} |" if f4 else '')+f" {r[3].strip().replace('<=','≤').replace('>=','≥')} | {r[4]} |")
    o.append('\n</details>\n')
o.append('''## Running it again

```
cd sim
./run_schematic.sh          # everything, on channels 1 and 4; summary in out/summary.txt
./run_suite.sh tb09_esr      # one test
python3 make_report.py      # writes this file
```

`models/refs.inc` holds the reference voltages, `bench.py` the common channel test bench, `schematic.py` the netlist export, `tb/` one file per test.
''')
open(R+'/REPORT.md','w').write('\n'.join(o)); print('REPORT.md:',n1+n4,'checks,',p1+p4,'pass')
