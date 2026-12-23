# Fit of the enclosure against the exported board STEP. Run by run_checks.sh with freecadcmd, one shard per process.
# Clearance of every board body to the shell, base and bought hardware, from the enclosure faces near it.
import FreeCAD as App, Part, json, os, sys
P=os.environ["MECH"]+"/"; OUT=os.environ["OUT"]; K=int(os.environ["K"]); N=int(os.environ["N"]); R=1.6
def rd(f):
    s=Part.Shape(); s.read(f); return s
enc={"shell":rd(P+"enclosure_shell.step").Solids,"base":rd(P+"enclosure_base.step").Solids,"hardware":rd(P+"enclosure_hardware.step").Solids}
board=rd(os.environ["BOARD"]).Solids
def gap(a,b): return max(b.XMin-a.XMax,a.XMin-b.XMax,b.YMin-a.YMax,a.YMin-b.YMax,b.ZMin-a.ZMax,a.ZMin-b.ZMax)
def bb(b): return [round(v,2) for v in (b.XMin,b.XMax,b.YMin,b.YMax,b.ZMin,b.ZMax)]
F={k:[(f,f.BoundBox) for s in ss for f in s.Faces] for k,ss in enc.items()}
S={k:[(s,s.BoundBox) for s in ss] for k,ss in enc.items()}
out=open(f"{OUT}/fit_{K}.jsonl","w")
def common(s,b,k): return round(sum(s.common(e).Volume for e,eb in S[k] if gap(b,eb)<0),4)
for i,s in enumerate(board):
    if i%N!=K: continue
    b=s.BoundBox; r={"body":i,"box":bb(b)}
    if b.XLength>200: r["pcb"]=True
    else:
        for k in enc:
            d=min((s.distToShape(f)[0] for f,fb in F[k] if gap(b,fb)<R),default=99)
            r[k]=round(d,4)
            if d<1e-4: r[k+"_overlap_mm3"]=common(s,b,k)
    out.write(json.dumps(r)+"\n")
if K==0:   # bought hardware against shell and base
    for i,(s,b) in enumerate(S["hardware"]):
        r={"hw":i,"box":bb(b)}
        for k in ("shell","base"): r[k+"_overlap_mm3"]=common(s,b,k)
        out.write(json.dumps(r)+"\n")
    # Plug gauges, sharp-cornered boxes: largest USB-C overmold of the standard, housing of a 2 x 6 cable socket
    V=App.Vector
    G=[(f"USB-C overmold at x {x}",Part.makeBox(12.35,12,6.5,V(x-6.175,133,3.23-3.25))) for x in (119,172)]
    G+=[(f"2 x 6 cable socket at x {x}",Part.makeBox(15.24,12,5.08,V(x-7.62,-12,1.6))) for x in (53.52,110.72,167.92,225.12)]
    s=enc["shell"][0]
    for n,g in G:
        # the same with the opening at its worst: 0.1 mm too small in width and height, and 0.1 mm off its place towards one corner
        b=g.BoundBox; w=[]
        for u in (0.0708,-0.0708):
            for v in (0.0708,-0.0708):
                h=Part.makeBox(b.XLength+0.1,b.YLength,b.ZLength+0.1,V(b.XMin-0.05+u,b.YMin,b.ZMin-0.05+v)); w.append((round(s.distToShape(h)[0],3),round(s.common(h).Volume,5)))
        out.write(json.dumps({"plug":n,"overlap_mm3":round(s.common(g).Volume,4),"clear_mm":round(s.distToShape(g)[0],3),"worst_clear_mm":min(w)[0],"worst_overlap_mm3":max(q for _,q in w)})+"\n")
out.write('"done"\n'); out.close(); sys.stdout.flush(); os._exit(0)
