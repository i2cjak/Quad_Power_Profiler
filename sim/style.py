"""Shared plot style: one y axis per panel, thin lines, hairline grid, direct labels or a legend."""
import os, matplotlib; from qsim import PRE; matplotlib.use('Agg'); import matplotlib.pyplot as plt
S=['#257de0','#f47230','#00b894','#f2a600','#ee7fac','#008a17','#6a4ce2','#ec4647']; INK='#191919'; INK2='#666666'; GRID='#e4e4e4'; LIM='#8a8a8a'
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'axes.edgecolor':GRID,'axes.labelcolor':INK2,'text.color':INK,'xtick.color':INK2,'ytick.color':INK2,'axes.grid':True,'grid.color':GRID,'grid.linewidth':0.7,'axes.spines.top':False,'axes.spines.right':False,'lines.linewidth':1.6,'axes.titlesize':10,'axes.titleweight':'bold','axes.titlelocation':'left','legend.frameon':False,'figure.facecolor':'white','axes.axisbelow':True,'xtick.major.size':0,'ytick.major.size':0,'axes.prop_cycle':matplotlib.cycler(color=S)})
P=os.path.join(os.path.dirname(os.path.abspath(__file__)),'plots'); os.makedirs(P,exist_ok=True)
def fig(n,w=8.2,h=2.1,sharex=True,cols=1):
    f,a=plt.subplots(n,cols,figsize=(w,h*n+0.6),sharex=sharex,squeeze=False); return f,(a[:,0] if cols==1 else a)
def limit(ax,y,text,x=0.995,va='bottom'):
    ax.axhline(y,color=LIM,lw=1); ax.annotate(text,(x,y),xycoords=('axes fraction','data'),ha='right',va=va,color=INK2,fontsize=8)
def save(f,name,title):
    f.suptitle(title,x=0.01,ha='left',fontsize=11,fontweight='bold'); f.tight_layout(rect=(0,0,1,0.97)); f.savefig(os.path.join(P,PRE+name+'.png'),dpi=130); plt.close(f)
