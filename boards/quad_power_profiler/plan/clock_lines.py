"""Takes the converter clock, the convert signal and the data between the shift registers out of the saved board as chains of line pieces, for sim/tb/tb22_clock_edges.py.
Every piece knows what lies in the next copper layer, 0.21 mm away: GND (F.Cu over In1, B.Cu over In2, In2 over B.Cu), VSYS, or a gap (no fill, or a track). A via is one step from layer to layer, however many tracks meet at it. Needs shapely. Usage: clock_lines.py [board]  ->  sim/models/clock_lines.json"""
import re,sys,os,json,math
from shapely.geometry import Polygon,Point
from shapely.strtree import STRtree
H=os.path.dirname(os.path.abspath(__file__)); P=sys.argv[1] if len(sys.argv)>1 else H+'/../quad_power_profiler.kicad_pcb'; T=open(P).read()
NETS=['/ADC_SCK','/CNV','/RCLK','/Acquisition/SDO1','/Acquisition/SDO2','/Acquisition/SDO3','/Acquisition/SDO4','/Acquisition/SR1','/Acquisition/SR2','/RNG_SER','/Logic inputs/SL1',
'Net-(U803-SDO)','Net-(U810-SDO)','Net-(U807-SDO)','Net-(U809-SDO)','Net-(U802-Q7)','Net-(U804-Q7)','Net-(U813-Q7)','Net-(U909-Q7)']
TOK=re.compile(r'"(?:[^"\\]|\\.)*"|[()]|[^\s()]+')
def sx(t):
    st=[[]]
    for m in TOK.finditer(t):
        s=m.group()
        if s=='(': st.append([])
        elif s==')': x=st.pop(); st[-1].append(x)
        else: st[-1].append(s[1:-1] if s[0]=='"' else s)
    return st[0][0]
B=sx(T); g=lambda l,k:next((x for x in l if isinstance(x,list) and x and x[0]==k),None); ga=lambda l,k:[x for x in l if isinstance(x,list) and x and x[0]==k]; F=lambda l:[float(v) for v in l[1:] if not isinstance(v,list)]
seg=[(F(g(s,'start')),F(g(s,'end')),g(s,'layer')[1],g(s,'net')[-1]) for s in ga(B,'segment')]; via=[(F(g(v,'at'))[:2],float(g(v,'size')[1]),g(v,'net')[-1]) for v in ga(B,'via')]; assert not [a for a in ga(B,'arc') if g(a,'net')[-1] in NETS]
NEXT={'F.Cu':'In1.Cu','In1.Cu':'F.Cu','In2.Cu':'B.Cu','B.Cu':'In2.Cu'}; fill={l:[] for l in NEXT}
for z in ga(B,'zone'):
    n=g(z,'net'); n=n[-1] if n else ''
    for f in ga(z,'filled_polygon'):
        l=g(f,'layer')[1]
        if l in fill: q=Polygon([(float(x[1]),float(x[2])) for x in g(f,'pts')[1:]]).buffer(0); fill[l].append((n,q))
tree={l:STRtree([q for _,q in v]) for l,v in fill.items()}
def under(x,y,l):
    r=NEXT[l]
    for i in tree[r].query(Point(x,y).buffer(0.07)):
        n,q=fill[r][i]
        if n in('GND','VSYS') and q.contains(Point(x,y)): return n
    return 'gap'
SER=['R1105','R1129','C1115','R1119','R1127','C1113','R1120','R1128','C1114','R832','R833','R834','R835','R836','R837','R966','R838']; val={}   # the parts in series and their capacitors: values from the board
num=lambda t:(lambda m:float(m[1])*{'R':1,'k':1e3,'pF':1e-12,'nF':1e-9}[m[2]])(re.fullmatch(r'([\d.]+)(R|k|pF|nF)',t))
pads=[]
for f in ga(B,'footprint'):
    tr=g(f,'transform'); at=F(g(tr,'translate')) if tr else F(g(f,'at')); a=float((g(tr,'rotate') or [0,0])[1]) if tr else (at[2] if len(at)>2 else 0); a=math.radians(a); ref=[x for x in ga(f,'property') if x[1]=='Reference'][0][2]
    if ref in SER: val[ref]=num([x for x in ga(f,'property') if x[1]=='Value'][0][2])
    for p in ga(f,'pad'):
        n=g(p,'net')
        if n and n[-1] in NETS: q=F(g(p,'at')); r=math.radians(q[2] if len(q)>2 else 0); pads.append((ref,p[1],n[-1],at[0]+q[0]*math.cos(a)+q[1]*math.sin(a),at[1]-q[0]*math.sin(a)+q[1]*math.cos(a),F(g(p,'size')),r))
def chain(net):
    N=[]; E=[]
    def node(x,y,l):
        for i,(u,v,m) in enumerate(N):
            if m==l and math.hypot(u-x,v-y)<0.02: return i
        N.append((x,y,l)); return len(N)-1
    S=[(node(*a,l),node(*b,l),a,b,l) for a,b,l,n in seg if n==net]
    for i,j,a,b,l in S:
        L=math.dist(a,b)
        if L<1e-6: continue
        on=sorted({(round(((x-a[0])*(b[0]-a[0])+(y-a[1])*(b[1]-a[1]))/L/L,6),k) for k,(x,y,m) in enumerate(N) if m==l and abs((x-a[0])*(b[1]-a[1])-(y-a[1])*(b[0]-a[0]))/L<0.07 and -1e-6<=((x-a[0])*(b[0]-a[0])+(y-a[1])*(b[1]-a[1]))/L/L<=1+1e-6})
        for (t0,k0),(t1,k1) in zip(on,on[1:]):
            d=(t1-t0)*L; m=max(1,math.ceil(d/0.05)); run=[]
            for q in range(m):
                t=t0+(t1-t0)*(q+.5)/m; w=under(a[0]+t*(b[0]-a[0]),a[1]+t*(b[1]-a[1]),l)
                if run and run[-1][0]==w: run[-1][1]+=d/m
                else: run.append([w,d/m])
            E.append((k0,k1,[(w,round(x,3)) for w,x in run]))
    V=[]; J=[]; pin={}; Z=list(NEXT)
    for p,s,n in via:
        if n!=net: continue
        gnd=min(math.dist(p,q) for q,_,m in via if m=='GND'); h={l:[k for k,(x,y,m) in enumerate(N) if m==l and math.hypot(x-p[0],y-p[1])<s/2] for l in Z}; J+=[(q[0],k) for q in h.values() for k in q[1:]]   # tracks of one layer that meet in the via: joined
        q=[h[l][0] for l in Z if h[l]]; V+=[(a,b,round(gnd,2)) for a,b in zip(q,q[1:])]   # one step for each pair of layers it connects
    for r,num,n,x,y,s,rot in pads:
        if n!=net: continue
        h=[k for k,(u,v,l) in enumerate(N) if l=='F.Cu' and abs((u-x)*math.cos(rot)-(v-y)*math.sin(rot))<s[0]/2+.05 and abs((u-x)*math.sin(rot)+(v-y)*math.cos(rot))<s[1]/2+.05]; assert h,(r,num); pin[f'{r}.{num}']=h[0]; J+=[(h[0],k) for k in h[1:]]
    return dict(lines=E,vias=V,joins=J,pins=pin)
def longest(c):
    """Longest way without a break along the line over which the next layer has no fill, vias and joints included (mm)."""
    E=[]; far=10**6
    for a,b,*_ in c['vias']+c['joins']: E.append((a,b,0.0))
    for a,b,run in c['lines']:
        last=a
        for w,x in run:
            far+=1; n=b if (w,x)==run[-1] else far; 
            if w=='gap': E.append((last,n,x))
            last=n
    G={}
    for a,b,x in E: G.setdefault(a,[]).append((b,x)); G.setdefault(b,[]).append((a,x))
    best=0.0
    for s in G:
        d={s:0.0}; q=[s]
        while q:
            u=q.pop()
            for v,x in G[u]:
                if v not in d: d[v]=d[u]+x; q.append(v)
        best=max(best,max(d.values()))
    return best
O={n:chain(n) for n in NETS}
def reach(c):
    E=[(a,b) for a,b,_ in c['lines']]+[(a,b) for a,b,_ in c['vias']]+c['joins']; s={next(iter(c['pins'].values()))}
    while True:
        m=s|{b for a,b in E if a in s}|{a for a,b in E if b in s}
        if m==s: return all(p in s for p in c['pins'].values())
        s=m
for n,c in O.items():
    assert reach(c),n; t={}
    for *_,r in c['lines']:
        for w,x in r: t[w]=t.get(w,0)+x
    print(n,{k:round(v,1) for k,v in t.items()},'mm,',len(c['vias']),'layer changes, longest gap',round(longest(c),2),'mm, farthest GND via',max([v[2] for v in c['vias']],default=0),'mm; pins',sorted(c['pins']))
assert len(val)==len(SER); print(val)
json.dump(dict(nets=O,values=val),open(H+'/../../../sim/models/clock_lines.json','w'),separators=(',',':'))
