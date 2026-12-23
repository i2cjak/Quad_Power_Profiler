import json,glob,os
fs=glob.glob(os.environ["OUT"]+"/fit_*.jsonl"); L=[json.loads(l) for f in fs for l in open(f)]
print("shards complete:",sum(r=="done" for r in L),"of",os.environ["N"])
B=[r for r in L if r!="done" and "body" in r and "pcb" not in r]; H=[r for r in L if r!="done" and "hw" in r]
print(len(B),"board bodies,",len(H),"hardware bodies")
for k in ("shell","base","hardware"):
    o=[r for r in B if r.get(k+"_overlap_mm3",0)>0.05]; c=[r for r in B if r[k]<1e-3]; m=min(B,key=lambda r:r[k])
    print(f"{k}: {len(o)} board bodies overlap, {len(c)} only touch (gap pads on their parts), smallest clearance {m[k]} mm (body box {m['box']})")
    for r in o[:20]: print("   overlap",r["box"],r[k+"_overlap_mm3"])
for k in ("shell","base"):
    o=[r for r in H if r[k+"_overlap_mm3"]>1e-3]; print(f"hardware in {k}: {len(o)} overlap",[(r['box'],r[k+'_overlap_mm3']) for r in o][:8])
for r in L:
    if r!="done" and "plug" in r: print(f"plug gauge, {r['plug']}: overlap {r['overlap_mm3']} mm3, clearance {r['clear_mm']} mm; opening 0.1 mm too small and 0.1 mm off its place: overlap {r['worst_overlap_mm3']} mm3, clearance {r['worst_clear_mm']} mm")
