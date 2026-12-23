"""Whole-design netlist check of the saved schematic.
1. KiCad's own netlist against plan/netlist_reviewed.txt, the netlist that was reviewed net by net (run with --accept to write a newly reviewed one).
2. The four channel copies and the two ESR copies must have the same connections.
3. No global labels in any sheet."""
import collections, glob, os, re, subprocess, sys, tempfile
K = os.environ.get('KICAD_CLI') or 'kicad-cli'   # the files need KiCad 10.99 or later
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); REF = H + '/plan/netlist_reviewed.txt'
def netlist(sch=H + '/quad_power_profiler.kicad_sch'):
    out = tempfile.mktemp('.net'); subprocess.run([K, 'sch', 'export', 'netlist', '--format', 'kicadsexpr', '-o', out, sch], check=True, capture_output=True)
    t = open(out).read(); os.remove(out); n = {}
    for b in re.split(r'\n\s*\(net\s', t[t.index('(nets'):])[1:]:
        n[re.search(r'\(name "([^"]*)"', b).group(1)] = frozenset(f'{a}.{p}' for a, p in re.findall(r'\(ref "([^"]+)"\)\s*\(pin "([^"]+)"', b))
    return n, dict(re.findall(r'\(comp\s*\(ref "([^"]+)"\)\s*\(value "([^"]*)"', t))
def home(ref):  # reference -> (family, copy, the reference in the first copy)
    a, d = re.match(r'([A-Z]+)(\d+)$', ref).groups()
    if len(d) == 3 and d[0] in '2345': return 'ch', int(d[0]) - 1, a + '2' + d[1:]
    if len(d) == 4 and d[:2] in ('21', '31', '41', '51'): return 'ch', int(d[0]) - 1, a + '21' + d[2:]
    if len(d) == 3 and d[0] in '67': return 'esr', int(d[0]) - 5, a + '6' + d[1:]
    return None, 0, ref
def copies(net, val):
    bad = 0
    for fam, n in (('ch', 4), ('esr', 2)):
        got = []
        for c in range(1, n + 1):
            s = set()
            for pins in net.values():
                q = {(home(p.rsplit('.', 1)[0])[2], p.rsplit('.', 1)[1]) for p in pins if home(p.rsplit('.', 1)[0])[:2] == (fam, c)}
                if q: s.add(frozenset(q))
            v = {home(r)[2]: x for r, x in val.items() if home(r)[:2] == (fam, c)}; got.append((s, v))
        for c in range(1, n):
            # channels 3 and 4 have sense and output switch joined on the root sheet: there two nets of the first copy are one
            a, b = got[0][0], got[c][0]; d = (a - b, b - a)
            if fam == 'ch' and c > 1 and len(d[1]) == 1 and frozenset().union(*d[0]) == next(iter(d[1])) and len(d[0]) == 2: d = ()
            if any(d) or got[0][1] != got[c][1]: bad += 1; print('COPY DIFFERS', fam, c + 1, d, {k: (x, got[c][1].get(k)) for k, x in got[0][1].items() if got[c][1].get(k) != x})
        print(fam, 'copies compared', n, 'nets', len(got[0][0]), 'parts', len(got[0][1]))
    return bad
if __name__ == '__main__':
    net, val = netlist(); net = {k: v for k, v in net.items() if not k.startswith('unconnected-')}
    if '--accept' in sys.argv:
        nat = lambda s: [int(x) if x.isdigit() else x for x in re.split(r'(\d+)', s)]
        open(REF, 'w').write('# reviewed netlist: net name: pins\n' + ''.join(f'{k}: {" ".join(sorted(net[k], key=nat))}\n' for k in sorted(net, key=nat)))
    exp = {}
    for l in open(REF):
        if l[0] != '#': k, p = l.rstrip('\n').rsplit(': ', 1); exp[k] = frozenset(p.split())
    E, A = set(exp.values()), set(net.values()); bn = {v: k for k, v in exp.items()}; an = {v: k for k, v in net.items()}
    print('nets expected', len(E), 'actual', len(A), 'pins', sum(map(len, E)), sum(map(len, A)))
    for v in E - A: print('EXPECTED ONLY', bn[v], sorted(v)[:8])
    for v in A - E: print('ACTUAL ONLY', an[v], sorted(v)[:8])
    bad = copies(net, val) + (E != A)
    g = [f for f in glob.glob(H + '/*.kicad_sch') if '(global_label' in open(f).read()]; print('sheets with global labels', len(g))
    print('WHOLE NETLIST MATCHES' if not bad and not g else 'DIFFERENT'); sys.exit(bool(bad or g))
