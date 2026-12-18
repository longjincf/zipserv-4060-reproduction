"""Regenerate both public figures without private arrays."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from analyze import rows
import numpy as np
ink='#162f48';muted='#566d82';teal='#00786f';blue='#3267b0';rust='#b45728';gray='#97a7b5'
plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.left':False,'axes.spines.right':False,'axes.spines.bottom':False,'text.color':ink,'axes.labelcolor':ink,'xtick.color':ink,'ytick.color':ink,'font.family':'DejaVu Sans'})
s=rows('summary');data=rows('runs');pairs=rows('paired')
def get(n,v,k='F_ms'):
 return float(next(r for r in s if r['N']==str(n) and r['variant']==v)[k])
def ratio(n,base):
 return float(next(r for r in pairs if r['N']==str(n) and r['numerator']==base and r['denominator']=='staged')['speedup'])
def group(n,v):
 return np.array([float(x['F_ms'])*1000 for x in data if x['kind']=='timing' and x['N']==str(n) and x['variant']==v])
def style(ax):
 ax.tick_params(length=0,pad=6);ax.grid(axis='x',color='#e5ebf1',linewidth=.9);ax.set_axisbelow(True)
def frame(title,desc):
 fig,ax=plt.subplots(figsize=(10.2,6.25));fig.subplots_adjust(left=.21,right=.94,bottom=.18,top=.76)
 fig.text(.052,.91,title,weight='bold',size=17)
 fig.text(.053,.85,desc,color=muted,size=10.3)
 fig.text(.053,.045,'RTX 4060 Laptop 8 GB     /     Synthetic BF16     /     M = K = 4096     /     SplitK = 1     /     5 randomized blocks',size=9,color=muted)
 style(ax);return fig,ax
fig,ax=frame('Both optimized kernels beat the cuBLAS reference','Median latency in microseconds. Each reference comes from the corresponding optimized process.')
labels=['N = 65','N = 72','N = 96']
for i,n in enumerate([65,72,96]):
 for j,(name,v,k,col) in enumerate([('Compatibility','compat','F_ms',gray),('Guarded','guard','F_ms',ink),('cuBLAS (TC label)','staged','T_ms',blue),('Optimized','staged','F_ms',teal)]):
  x=get(n,v,k)*1000;y=i*5+j
  ax.barh(y,x,height=.74,color=col,label=name if i==0 else None)
  ax.text(x+3,y,f'{x:.1f}',va='center',size=9,color=ink)
 ax.text(-55,i*5+1.15,labels[i],weight='bold',fontsize=12)
 ax.text(-55,i*5+2.4,f"{ratio(n,'guard'):.2f}× vs guard",color=teal,size=9)
ax.set_xlim(0,320);ax.set_yticks([]);ax.invert_yaxis();ax.set_xlabel('Latency (µs)     •     lower is faster',labelpad=10)
ax.legend(frameon=False,ncol=4,loc='lower left',bbox_to_anchor=(-.2,1.01),fontsize=9)
fig.savefig('latency.png',dpi=190)
fig,ax=frame('The same GPU binary slows down with a larger reservation','Each line connects two independent processes in one block. Only the launch reservation changes.')
for i,n in enumerate([65,72,96]):
 a,b=group(n,'staged'),group(n,'pad')
 for j,(x,y) in enumerate(zip(a,b)):
  yy=i+(j-2)*.104
  ax.plot([x,y],[yy,yy],color='#bfd0da',lw=1.6)
  ax.scatter(x,yy,color=teal,s=26,zorder=3);ax.scatter(y,yy,color=rust,s=26,zorder=3)
 ax.text(-.19,i+.035,f'N = {n}',transform=ax.get_yaxis_transform(),fontsize=12,weight='bold')
 ax.text(-.19,i-.13,f"{ratio(n,'pad'):.2f}×",transform=ax.get_yaxis_transform(),color=teal)
 ax.text(np.median(a),i+.315,f'{np.median(a):.1f} µs',color=teal,ha='center',size=9)
 ax.text(np.median(b),i+.315,f'{np.median(b):.1f} µs',color=rust,ha='center',size=9)
ax.set_xlim(175,317);ax.set_ylim(-.42,2.45);ax.set_yticks([]);ax.set_xlabel('Fused kernel latency (µs)',labelpad=10)
ax.legend(handles=[Line2D([],[],marker='o',ls='',color=c,label=l) for c,l in [(teal,'Optimized  •  ceiling 3 blocks/SM'),(rust,'44,480 bytes  •  ceiling 2 blocks/SM')]],loc='lower left',bbox_to_anchor=(-.19,1),ncol=2,frameon=False)
fig.savefig('reservation.png',dpi=190)
