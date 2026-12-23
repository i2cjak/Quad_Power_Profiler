# Insertion path of the board into the shell: tilt about x, searched in (tilt, dy, dz). 2D sections in y-z, x-bands.
import json,glob,os,sys,math
import numpy as np
from collections import deque
C=float(sys.argv[1])
rows=[json.loads(l) for f in glob.glob(os.environ["OUT"]+"/fit_*.jsonl") for l in open(f)]
X=lambda i,u:4.7+57.2*i+u; BIG=60
bodies=[]
for r in rows:
    if r=="done" or "hw" in r: continue
    if "plug" in r: continue
    x0,x1,y0,y1,z0,z1=r["box"]
    if x1-x0>200: bodies.append((0,238,0,135,0,1.6,'pcb')); continue
    if abs((z1-z0)-13)<.02 and abs((x1-x0)-12)<.02:
        bodies.append((x0,x1,0,y1,z0,z1,'jack')); xc=(x0+x1)/2; bodies.append((xc-4.75,xc+4.75,y0,0,9.7-4.75,9.7+4.75,'collar')); continue
    if y0<-2 and z0<-1: bodies.append((x0,x1,y0,y1,1.6,z1,'hdr')); bodies.append((x0,x1,2.0,y1,z0,1.6,'tail')); continue
    if z1>1.65: bodies.append((x0,x1,y0,y1,max(z0,-1.4),z1,'part'))
    else: bodies.append((x0,x1,y0,y1,z0,z1,'part'))
S=[]
xs=sorted([(X(i,u)-5.1,X(i,u)+5.1,4.6,14.8) for i in range(4) for u in (6.8,20.3,33.8)]+[(X(i,40.62),X(i,57.02),1.0,7.2) for i in range(4)])
c=-5.
for a,b,z0,z1 in xs:
    S.append((c,a,-3.3,-0.3,-7,BIG)); S.append((a,b,-3.3,-0.3,-7,z0)); S.append((a,b,-3.3,-0.3,z1,BIG)); c=b
S.append((c,243,-3.3,-0.3,-7,BIG))
S.append((-5,243,-10,150,15.2,BIG))
for a,b in ((-5,112.4),(125.6,165.4),(178.6,243)): S.append((a,b,136.2,139.2,-7,BIG))
for a in (112.4,165.4): S+= [(a,a+13.2,136.2,139.2,-7,-0.52),(a,a+13.2,136.2,139.2,6.98,BIG)]
for a,b in ((-5,7.75),(68.75,76.25),(230.25,243)): S.append((a,b,127.25,139,2.6,BIG))
for x in (4,72.5,234): S.append((x-3.75,x+3.75,127.25,134.75,1.6,BIG))
S.append((199.85,205.85,128.5,139,5,BIG))
for i in range(4): S.append((X(i,48.82)-3.5,X(i,48.82)+3.5,13.5,20.5,1.6,BIG)); S.append((X(i,1.5),X(i,8.4),89.65,97.75,3.5,BIG))
for i in range(2): S.append((X(i,.8),X(i,55.2),43.4,51.8,3.35,BIG))
pairs=set()
for s in S:
    q=[]
    for b in bodies:
        if b[1]>s[0] and b[0]<s[1]:
            if b[6]=='collar' and s[2]==-3.3 and s[4]!=-7 and False: pass
            q.append(b[2:7])
    # drop bodies inside a larger one
    q=[p for p in set(q)]
    q=[p for p in q if not any(o!=p and o[0]<=p[0] and o[1]>=p[1] and o[2]<=p[2] and o[3]>=p[3] for o in q)]
    for p in q: pairs.add((p[0],p[1],p[2],p[3],s[2],s[3],s[4],s[5],p[4]=='pcb' and s[4]==1.6))
P=np.array([[*map(float,p)] for p in pairs]); print(len(bodies),"bodies",len(P),"pairs")
by=(P[:,0]+P[:,1])/2; bz=(P[:,2]+P[:,3])/2; hy=(P[:,1]-P[:,0])/2+C; hz=(P[:,3]-P[:,2])/2+np.where(P[:,8]>0,-.002,C)
sy=(P[:,4]+P[:,5])/2; sz=(P[:,6]+P[:,7])/2; gy=(P[:,5]-P[:,4])/2; gz=(P[:,7]-P[:,6])/2
TH=np.arange(0,9.01,.25); DY=np.arange(-1,5.01,.1); DZ=np.concatenate([np.arange(0,-3,-.05),np.arange(-3,-34.1,-.25)])
ok=np.zeros((len(TH),len(DY),len(DZ)),bool)
def free(th,dy,dz):   # rotated about the front edge (y=0,z=0); front stays high, rear hangs low
    a=-math.radians(th); c,s=math.cos(a),math.sin(a)
    cy=c*by-s*bz+dy; cz=s*by+c*bz+dz; dyv=np.abs(cy-sy); dzv=np.abs(cz-sz)
    sep=(dyv>gy+hy*abs(c)+hz*abs(s))|(dzv>gz+hy*abs(s)+hz*abs(c))
    u=np.abs((sy-cy)*c+(sz-cz)*s); v=np.abs(-(sy-cy)*s+(sz-cz)*c)
    sep|=(u>hy+gy*abs(c)+gz*abs(s))|(v>hz+gy*abs(s)+gz*abs(c)); return sep
for i,t in enumerate(TH):
    for j,dy in enumerate(DY): ok[i,j]=free(t,dy,DZ[:,None]).all(1)
j0=int(np.argmin(abs(DY))); start=(0,j0,0); print("seated free:",ok[start])
if not ok[start]:
    m=free(0,0,0.); print(P[~m])
seen={start:None}; dq=deque([start]); goal=None
while dq:
    n=dq.popleft()
    if DZ[n[2]]<=-33.: goal=n; break   # board fully below the rim (tallest part 14.6 under z -7, tilt included)
    for d in ((1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1),(1,0,1),(-1,0,1),(1,1,0),(-1,1,0),(1,-1,0),(1,0,-1),(0,1,1)):
        m=tuple(a+b for a,b in zip(n,d))
        if all(0<=a<b for a,b in zip(m,ok.shape)) and ok[m] and m not in seen: seen[m]=n; dq.append(m)
print("clearance",C,"path out:",goal is not None,"states",len(seen),"max tilt reached",TH[max(s[0] for s in seen)],"lowest dz",DZ[max(s[2] for s in seen)])
if goal:
    p=[]; n=goal
    while n: p.append((TH[n[0]],round(DY[n[1]],2),round(DZ[n[2]],2))); n=seen[n]
    p=p[::-1]; k=[p[0]]+[p[i] for i in range(1,len(p)-1) if tuple(np.subtract(p[i],p[i-1]).round(3))!=tuple(np.subtract(p[i+1],p[i]).round(3))]+[p[-1]]
    print("tilt, dy, dz:",[tuple(map(float,q)) for q in k][:40])
