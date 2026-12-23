"""Circuits taken from the KiCad schematic: export the SPICE netlist with kicad-cli, keep the wanted sheets and give the nets the names the benches use.
Part numbers tell the sheet: 2xx..5xx and 21xx..51xx channels 1..4, 6xx/7xx ESR 1/2, 8xx acquisition, 9xx logic inputs, 10xx connectors, 11xx MCU, 12xx power."""
import os,re,subprocess,tempfile,functools
from qsim import ROOT
PROJ=os.environ.get('QPP_PROJECT') or os.path.join(ROOT,'../boards/quad_power_profiler/quad_power_profiler.kicad_sch')   # QPP_PROJECT: a frozen copy, so a long run is not disturbed by drawing
CLI=os.environ.get('KICAD_CLI') or 'kicad-cli'   # the files need KiCad 10.99 or later
RAIL={'+12VA':'v12','+5VA':'v5','+3V3A':'v3','+3V3':'v3m','+6V':'v6','VSYS':'vsys','GND':'0','/VREF':'vref','/VOFS':'vofs','/VLIM':'vlim','/VTH_UP':'vthup','/VTH_DN':'vthdn','/VTRK':'vtrk','/VTH_REV':'vthrev','/ANA_PG':'anapg','/PG_N':'pgn','/RCLK':'rclk','/DNSTB':'dstb'}   # nets that every sheet shares
SIG={'VIN':'vin','VSNS':'vs','VISO':'viso','VOUT':'out','OUT_EN':'outen','REV_N':'revn','VOFS_B':'vofsb','VREG':'vreg','VBUCK':'vbuck','INA':'ina','GATE':'gate','PANIC_N':'panicn','LIMO':'limo','VDAC':'vdac','SRC_EN':'srcen','AMM_EN':'ammen','BUCK_EN':'bucken','BCOMP':'bcsel','LOCK':'lock','EVT_RC':'evtn','EVT':'evt','FLT_N':'fltn','R2_N':'q2','R3_N':'q3','R4_N':'q4','R5_N':'q5','LED_S':'leds','LED_A':'leda','A1O':'a1o','VMON':'vmon','VTH':'vth','TRK':'trk','SGND':'sgnd','SRC_Q':'srcq','AMM_Q':'ammq'}
@functools.lru_cache(None)
def export():
    f=tempfile.NamedTemporaryFile(suffix='.cir',delete=False); f.close()
    subprocess.run([CLI,'sch','export','netlist','--format','spice','-o',f.name,PROJ],check=True,capture_output=True)
    t=re.sub(r'\n\+',' ',open(f.name).read()); os.unlink(f.name); b=[l for l in t.splitlines() if l and l[0] not in '.*']
    for x in filter(None,os.environ.get('QPP_SET','').split(',')):   # what-if values for a trial, for example QPP_SET=R247=33000,C226=10n; use it together with QPP_TAG
        r,v=x.split('='); k=[j for j,l in enumerate(b) if l.split()[0]==r]; assert len(k)==1,x; b[k[0]]=' '.join(b[k[0]].split()[:-1]+[v])
    return b
def clean(x): return re.sub(r'[^A-Za-z0-9_]','_',x.replace('-+_','-inp_').replace('--_','-inn_').lower()).strip('_')   # KiCad names op-amp inputs ...-+_ and ...--_: keep them apart
def last(x): return x.rsplit('/',1)[-1] if x.startswith('/') else ''   # name of a net without the sheet it is defined on
def sheet_of(n): return n//1000 if n>=2000 else n//100   # R2101 is on channel 1 like R201
def part(sheet,node):
    """All simulated parts of one sheet number; node(net) gives the name a net gets in the bench."""
    out=[]; names={}
    for l in export():
        w=l.split(); m=re.search(r'(\d+)$',w[0])
        if not m or sheet_of(int(m.group(1)))!=sheet: continue
        # words before the model or value are nets: two for R, C, L and D, everything but the last word for subcircuits
        k=len(w)-1 if w[0][0]=='X' else 3
        for i in range(1,k):
            n=RAIL.get(w[i]) or node(w[i]) or clean(w[i])
            if names.setdefault(n,w[i])!=w[i] and n!='0': raise RuntimeError(f'two nets would share the name {n}: {w[i]}, {names[n]}')
            w[i]=n
        out.append(' '.join(w))
    if not out: raise RuntimeError(f'no simulated parts with numbers {sheet}xx')
    return out
def channel_netlist(n=1):
    """Channel n; returns the netlist and the name of its buck regulator."""
    port={f'{k}{n}':v for k,v in SIG.items() if k in ('VIN','VSNS','VISO','VOUT','INA','VDAC','VMON','VTH','EVT','FLT_N')}; port.update({f'CH{n}_R{k}_N':f'q{k}' for k in range(2,6)})
    tag=f'/Channel_{n}/'; b=part(n+1,lambda x: port.get(last(x)) or (SIG.get(x[len(tag):]) or clean(x[len(tag):]) if x.startswith(tag) else None))
    ren={}; buck=None
    if n>2:   # channels 3 and 4 have no ESR bank: sense node and output switch are one net there. The benches put their current probe between the two, so the drain of the switch gets its own name
        k=[j for j,l in enumerate(b) if l.split()[0]==f'XQ{n+1}13'][0]; w=b[k].split(); assert w[1]=='vs',w; b[k]=' '.join([w[0],'viso']+w[2:])
    for l in b:
        w=l.split()
        if w[-1]=='K_OPA4991': ren[w[3]]='sp'
        if w[-1]=='K_TPS54202': buck=w[0].lower()
    return '\n'.join(' '.join(ren.get(x,x) for x in l.split()) for l in b),buck
def esr_netlist(n=1):
    """ESR bank n between nodes esr (VSNS) and viso (output switch); gate nodes g0 (bypass) and g1..g12."""
    tag=f'/ESR_{n}/'; return '\n'.join(part(n+5,lambda x: {f'/VSNS{n}':'esr',f'/VISO{n}':'viso'}.get(x) or (x[len(tag):].lower() if x.startswith(tag) else None)))
def sheet_netlist(num,tag,names={}):
    """Any other sheet: names maps KiCad net names to bench names, the rest keep a cleaned-up form."""
    return '\n'.join(part(num,lambda x: names.get(x) or names.get('/'+last(x)) or (clean(x[len(tag):]) if x.startswith(tag) else clean(last(x)) if x.startswith('/') else None)))
