"""Itemised, costed parts list from the KiCad schematic: reads symbols with kicad-cli, prices from mfg/bom/prices.json, writes mfg/bom/quad_power_profiler_bom.csv and BOM.md."""
import csv,json,os,re,subprocess,tempfile
H=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.join(H,'../../..'); OUT=os.path.join(ROOT,'mfg/bom')
CLI=os.environ.get('KICAD_CLI') or 'kicad-cli'
P=json.load(open(OUT+'/prices.json')); parts=P['parts']; tmp=tempfile.mktemp('.csv')
subprocess.run([CLI,'sch','export','bom','--fields','Reference,Value,Footprint,Manufacturer,MPN,LCSC,${QUANTITY}','--labels','Refs,Value,Footprint,Manufacturer,MPN,LCSC,Qty','--group-by','MPN,Value,Footprint','--ref-range-delimiter','','-o',tmp,os.path.join(H,'../quad_power_profiler.kicad_sch')],check=True,capture_output=True)
R=list(csv.DictReader(open(tmp))); os.unlink(tmp); UNITS=(1,10,100); rows=[]; warn=[]
def price(t,q): return [p for n,p in t if n<=max(q,t[0][0])][-1]
def sheet(ref):
    n=int(re.search(r'\d+',ref).group()); s=n//1000 if n>=2000 else n//100; return 'channels' if s<6 else 'ESR banks' if s<8 else {8:'acquisition',9:'logic inputs',10:'connectors',11:'MCU',12:'power'}[s]
bysheet={}
for r in R:
    q=int(r['Qty']); k=r['LCSC'] or r['MPN']; p=parts.get(k)
    if not p or not p['tiers']: warn.append(f"no price for {r['MPN']} {k}"); continue
    a=lambda s:re.sub(r'[^A-Z0-9]','',s.upper())
    if a(r['MPN']) not in a(p['model']) and a(p['model']) not in a(r['MPN']): warn.append(f"{r['Refs'][:20]}: schematic says {r['MPN']}, catalogue says {p['model']}")
    u=[price(p['tiers'],q*n) for n in UNITS]
    for x in r['Refs'].split(','): bysheet[sheet(x)]=bysheet.get(sheet(x),0)+u[0]
    rows.append(dict(Refs=r['Refs'].replace(',',' '),Qty=q,Value=r['Value'],Manufacturer=r['Manufacturer'] or p['manufacturer'],MPN=r['MPN'],LCSC=r['LCSC'],Footprint=r['Footprint'].split(':')[-1],Stock=p['stock'],**{f'Unit price @{n}':x for n,x in zip(UNITS,u)},**{f'Line cost @{n}':round(x*q,4) for n,x in zip(UNITS,u)}))
    if p['stock']<q*10: warn.append(f"{r['MPN']}: stock {p['stock']}, {q*10} needed for 10 units")
rows.sort(key=lambda r:-r['Line cost @1']); T=[sum(r[f'Line cost @{n}'] for r in rows) for n in UNITS]
with open(OUT+'/quad_power_profiler_bom.csv','w',newline='') as f:
    w=csv.DictWriter(f,rows[0].keys()); w.writeheader(); w.writerows(rows); f.write(',%d,TOTAL,,,,,,,,,%s\n'%(sum(r['Qty'] for r in rows),','.join(f'{x:.2f}' for x in T)))
md=[f'# Costed parts list','',f"{sum(r['Qty'] for r in rows)} parts, {len(rows)} lines, generated from the KiCad schematic by `boards/quad_power_profiler/plan/make_bom.py`. Prices in US dollars, catalogue snapshot of {P['as_of']}, at the price break for the whole build quantity. Bare board, assembly, shipping and tax are not included.",'','| Build quantity | Parts for one 4-channel unit | Per channel | Under $80 |','|---|---|---|---|']
md+=[f'| {n} | **${t:.2f}** | ${t/4:.2f} | {"yes" if t<80 else "NO"} |' for n,t in zip(UNITS,T)]
md+=['','## Cost by part of the circuit (1 unit)','','| Block | Cost |','|---|---|']+[f'| {k} | ${v:.2f} |' for k,v in sorted(bysheet.items(),key=lambda x:-x[1])]
md+=['','## Points to watch','']+([f'- {x}' for x in warn] or ['- none'])
md+=['','## Items','','| Qty | Value | MPN | Maker | Catalogue code | Unit @1 | Unit @10 | Unit @100 | Line @1 | Line @10 | Line @100 | Stock | References |','|---|---|---|---|---|---|---|---|---|---|---|---|---|']
md+=['| '+' | '.join(str(x) for x in (r['Qty'],r['Value'],r['MPN'],r['Manufacturer'],r['LCSC'],*[f"{r[f'Unit price @{n}']:.4f}" for n in UNITS],*[f"{r[f'Line cost @{n}']:.3f}" for n in UNITS],r['Stock'],r['Refs']))+' |' for r in rows]
open(OUT+'/BOM.md','w').write('\n'.join(md)+'\n'); print('totals',[round(t,2) for t in T],'parts',sum(r['Qty'] for r in rows),bysheet); print('\n'.join(warn))
