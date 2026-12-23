#!/bin/bash
# Builds the complete manufacturing package in mfg/ from the saved KiCad files. Nothing is sent anywhere.
#   boards/quad_power_profiler/plan/make_fab.sh            all outputs
set -e
H=$(cd "$(dirname "$0")/.." && pwd); ROOT=$(cd "$H/../.." && pwd); N=quad_power_profiler
K=${KICAD_CLI:-kicad-cli}; export KICAD_CLI=$K TZ=UTC      # the files need KiCad 10.99 or later. If the STEP file lacks parts, set KICAD10_3DMODEL_DIR to KiCad's 3D models
B=$H/$N.kicad_pcb; S=$H/$N.kicad_sch; O=$ROOT/mfg/$N; G=$O/gerbers; T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
rm -rf "$G"; mkdir -p "$G" "$O/drawings" "$O/reports"
run(){ local l=$1; shift; "$@" >"$T/$l.log" 2>&1 || { echo "FAILED $l"; cat "$T/$l.log"; touch "$T/bad"; }; }
# checks first: all severities, schematic parity, and the reviewed netlist
run drc "$K" pcb drc --severity-all --schematic-parity --format json -o "$O/reports/drc.json" "$B" &
run erc "$K" sch erc --severity-all --format json -o "$O/reports/erc.json" "$S" &
run net python3 "$H/plan/check_all.py" &
# fabrication: KiCad's own page origin for Gerbers, drills and placement alike (board x 30 to 268 mm, y -30 to -165 mm)
run ger "$K" pcb export gerbers --subtract-soldermask -l F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts -o "$G/" "$B" &
run drl "$K" pcb export drill --format excellon --excellon-units mm --excellon-separate-th --drill-origin absolute --generate-map --map-format pdf --generate-report --report-path "$O/reports/drill.rpt" -o "$G/" "$B" &
run pos "$K" pcb export pos --format csv --units mm --side both --exclude-dnp --exclude-bom -o "$T/pos.csv" "$B" &
run bom python3 "$H/plan/make_bom.py" &
# drawings and model
run spdf "$K" sch export pdf -o "$O/drawings/${N}_schematic.pdf" "$S" &
run apdf "$K" pcb export pdf --mode-single -l F.Fab,Edge.Cuts,F.Courtyard -o "$O/drawings/${N}_assembly_top.pdf" "$B" &
run step "$K" pcb export step --subst-models --no-dnp --user-origin 30x165mm -f -o "$H/$N.step" "$B" &
wait; [ -e "$T/bad" ] && exit 1
mv "$G"/*map*.pdf "$O/drawings/"
grep -A200 'Points to watch' "$ROOT/mfg/bom/BOM.md" | sed -n '3,12p' | grep '^-' || true
python3 - "$ROOT" "$T/pos.csv" <<'E'
import csv, json, sys, os, re, hashlib
R, pos = sys.argv[1:]; N = 'quad_power_profiler'; O = f'{R}/mfg/{N}'
rows = [r for r in csv.DictReader(open(f'{R}/mfg/bom/{N}_bom.csv')) if r['Refs']]
nat = lambda s: [int(x) if x.isdigit() else x for x in re.split(r'(\d+)', s)]
rows.sort(key=lambda r: nat(sorted(r['Refs'].split(), key=nat)[0])); B = []
with open(f'{O}/bom.csv', 'w', newline='') as f:
    w = csv.writer(f); w.writerow(['Designator', 'Quantity', 'Value', 'Footprint', 'MPN', 'Manufacturer', 'LCSC', 'Stock', 'Notes'])
    for r in rows:
        d = sorted(r['Refs'].split(), key=nat); B += d
        note = '' if int(r['Stock']) else "CUSTOMER / DISTRIBUTOR SUPPLIED: the fab's stock is 0. Do not substitute."
        w.writerow([','.join(d), r['Qty'], r['Value'], r['Footprint'], r['MPN'], r['Manufacturer'], r['LCSC'], r['Stock'], note]); assert len(d) == int(r['Qty'])
P = []
with open(f'{O}/positions.csv', 'w', newline='') as f:
    w = csv.writer(f); w.writerow(['Designator', 'Mid X', 'Mid Y', 'Rotation', 'Layer'])
    for r in sorted(csv.DictReader(open(pos)), key=lambda r: nat(r['Ref'])):
        a = float(r['Rot']) % 360; x, y = float(r['PosX']), float(r['PosY']); assert 30 < x < 268 and -166 < y < -30, r
        P.append(r['Ref']); w.writerow([r['Ref'], f'{x:.4f}', f'{y:.4f}', f'{a:g}', {'top': 'T', 'bottom': 'B'}[r['Side']]])
assert sorted(B) == sorted(P) and len(set(B)) == len(B), ('BOM and placement differ', set(B) ^ set(P))
d = json.load(open(f'{O}/reports/drc.json')); e = json.load(open(f'{O}/reports/erc.json'))
c = [len(d[k]) for k in ('violations', 'unconnected_items', 'schematic_parity')] + [sum(len(s['violations']) for s in e['sheets'])]
print('DRC violations %d, unconnected %d, parity %d, ERC %d' % tuple(c)); print('parts in BOM and placement file', len(B), 'lines', len(rows), 'at the fab', sum(int(r['Stock']) > 0 for r in rows))
h = {}
for q, _, fs in os.walk(O):
    for x in sorted(fs):
        if x != 'SHA256SUMS': h[os.path.relpath(os.path.join(q, x), O)] = hashlib.sha256(open(os.path.join(q, x), 'rb').read()).hexdigest()
open(f'{O}/SHA256SUMS', 'w').write(''.join(f'{v}  {k}\n' for k, v in sorted(h.items()))); sys.exit(any(c))
E
