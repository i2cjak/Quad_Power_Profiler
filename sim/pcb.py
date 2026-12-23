"""Read-only view of the KiCad board for the heat and voltage-drop tests: copper of every layer as a map of net numbers, vias, pads and parts. Coordinates in mm as in mech/: x to the right, y to the rear, board corner at (0, 0)."""
import os,re,math
import numpy as np
from PIL import Image,ImageDraw
Image.MAX_IMAGE_PIXELS=None
ROOT=os.path.dirname(os.path.abspath(__file__)); BOARD=os.path.join(ROOT,'../boards/quad_power_profiler/quad_power_profiler.kicad_pcb')
X0,Y0=30.0,165.0; W,H=238.0,135.0; CU=('F.Cu','In1.Cu','In2.Cu','B.Cu')
TCU=(35e-6,15.2e-6,15.2e-6,35e-6); TDI=(0.2104e-3,1.065e-3,0.2104e-3)   # copper and dielectric thickness of the stackup in the board file (m)
def sexp(t):
    """S-expression text to nested lists."""
    st=[[]]
    for m in re.finditer(r'"((?:[^"\\]|\\.)*)"|([()])|([^\s()"]+)',t):
        if m[2]=='(': st.append([])
        elif m[2]==')': x=st.pop(); st[-1].append(x)
        else: st[-1].append(m[1] if m[1] is not None else m[3])
    return st[0][0]
def kids(e,k): return [x for x in e if isinstance(x,list) and x and x[0]==k]
def kid(e,k): x=kids(e,k); return x[0] if x else None
def nums(e): return [float(v) for v in e[1:] if isinstance(v,str) and re.match(r'-?[\d.]+$',v)]
class Board:
    def __init__(s,px=0.1):
        t=sexp(open(BOARD).read()); s.px=px; s.nx,s.ny=round(W/px),round(H/px); s.names={'':0}; im={l:Image.new('I',(s.nx,s.ny),0) for l in CU}; dr={l:ImageDraw.Draw(i) for l,i in im.items()}
        P=lambda x,y:((x-X0)/px-0.5,(Y0-y)/px-0.5)                    # picture row 0 is y = 0, the front edge
        net=lambda e:s.names.setdefault((kid(e,'net') or ['',''])[-1],len(s.names)); on=lambda ls:[c for c in CU if c in ls or '*.Cu' in ls or ('F&B.Cu' in ls and c in ('F.Cu','B.Cu'))]
        for z in kids(t,'zone'):
            n=net(z)
            for f in kids(z,'filled_polygon'):
                l=kid(f,'layer')[1]
                if l in CU and n: dr[l].polygon([P(*nums(p)) for p in kids(kid(f,'pts'),'xy')],fill=n)
        def seg(l,a,b,w,n):
            r=w/2/px; (xa,ya),(xb,yb)=P(*a),P(*b); d=math.hypot(xb-xa,yb-ya) or 1; ux,uy=(yb-ya)/d*r,(xa-xb)/d*r
            dr[l].polygon([(xa+ux,ya+uy),(xb+ux,yb+uy),(xb-ux,yb-uy),(xa-ux,ya-uy)],fill=n)
            for x,y in ((xa,ya),(xb,yb)): dr[l].ellipse((x-r,y-r,x+r,y+r),fill=n)
        for e in kids(t,'segment'): seg(kid(e,'layer')[1],nums(kid(e,'start')),nums(kid(e,'end')),nums(kid(e,'width'))[0],net(e))
        s.narcs=len(kids(t,'arc')); s.vias=[]; s.parts={}
        for v in kids(t,'via'): s.vias.append((*nums(kid(v,'at'))[:2],nums(kid(v,'size'))[0],nums(kid(v,'drill'))[0],net(v)))
        for f in kids(t,'footprint'):
            ref=next(p[2] for p in kids(f,'property') if p[1]=='Reference'); tr=kid(f,'transform'); a=nums(kid(tr,'translate'))+nums(kid(tr,'rotate')); th=math.radians(a[2]); c,q=math.cos(th),math.sin(th); pads=[]
            for p in kids(f,'pad'):
                at=nums(kid(p,'at')); x,y=a[0]+at[0]*c+at[1]*q,a[1]-at[0]*q+at[1]*c; w,h=nums(kid(p,'size')); g=math.radians(at[2] if len(at)>2 else 0); ls=on(kid(p,'layers')); n=net(p) if kid(p,'net') else 0; box=[]
                for sx,sy in ((-1,-1),(1,-1),(1,1),(-1,1)): dx,dy=sx*w/2,sy*h/2; box.append(P(x+dx*math.cos(g)+dy*math.sin(g),y-dx*math.sin(g)+dy*math.cos(g)))
                for l in ls: dr[l].polygon(box,fill=n or 1)
                if ls: pads.append(dict(num=p[1],net=n,box=box,x=x-X0,y=Y0-y,w=w,h=h))
                d=kid(p,'drill')
                if p[2]=='thru_hole' and d and nums(d): s.vias.append((x,y,min(w,h),nums(d)[0],n))
            s.parts[ref]=dict(x=a[0]-X0,y=Y0-a[1],pads=pads)
        for x,y,d,_,n in s.vias:                                     # a via has a pad on both outer layers; inside it only touches copper of its own net
            for l in ('F.Cu','B.Cu'): r=d/2/px; u,w=P(x,y); dr[l].ellipse((u-r,w-r,u+r,w+r),fill=n or 1)
        s.map=np.stack([np.array(im[l],dtype=np.int32) for l in CU]); s.num={v:k for k,v in s.names.items()}
        s.vias=[(x-X0,Y0-y,d,dr_,n) for x,y,d,dr_,n in s.vias]
    def via_layers(s,v):
        """Copper layers that this via touches."""
        x,y,d,dr_,n=v; out=[]
        for l in range(4):
            r=dr_/2+0.15; hit=0
            for k in range(8):
                i,j=int((x+r*math.cos(k*math.pi/4))/s.px),int((y+r*math.sin(k*math.pi/4))/s.px)
                if 0<=i<s.nx and 0<=j<s.ny and s.map[l,j,i]==n and n: hit+=1
            if hit>=4 or l in (0,3): out.append(l)
        return out
    def pad_cells(s,p,cell):
        """Cells of a coarser grid (cell in mm) under a pad, with their share of its area."""
        xs=[q[0] for q in p['box']]; ys=[q[1] for q in p['box']]; m={}
        for j in range(max(0,round(min(ys))),min(s.ny,round(max(ys))+1)):
            for i in range(max(0,round(min(xs))),min(s.nx,round(max(xs))+1)): k=(int((j+0.5)*s.px/cell),int((i+0.5)*s.px/cell)); m[k]=m.get(k,0)+1
        t=sum(m.values()); return {k:v/t for k,v in m.items()}
if __name__=='__main__':
    b=Board(); print(b.map.shape,'copper share per layer',[(round(float((b.map[l]>0).mean()),3)) for l in range(4)],len(b.vias),'plated holes',len(b.parts),'parts',b.narcs,'arcs'); from collections import Counter; print(Counter(tuple(b.via_layers(v)) for v in b.vias).most_common(8))
    for r in ('Q201','U203','R254','L201','R601','U1204'): print(r,b.parts[r]['x'],b.parts[r]['y'],[(p['num'],b.num[p['net']],round(p['w'],2),round(p['h'],2)) for p in b.parts[r]['pads']][:9])
