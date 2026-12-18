import csv,math,statistics as st
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D
def table(name):
 with open(name+'.csv') as f:return list(csv.DictReader(f))
def cols(a,key):return np.array([float(x[key]) for x in a])
s=table('summary');runs=[x for x in table('runs') if x['kind']=='timing']
ns=[int(x['N']) for x in s];ix=np.arange(len(ns))
ink='#183148';teal='#007a76';orange='#bd4b24';slate='#66788b';sky='#366cba'
plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.left':False,'axes.spines.right':False,'axes.spines.bottom':False,'text.color':ink,'axes.labelcolor':ink,'xtick.color':ink,'ytick.color':ink,'font.family':'DejaVu Sans'})
def style(ax):
 ax.grid(axis='y',color='#e4eaf0');ax.set_axisbelow(True)
 ax.tick_params(length=0,pad=7)
def title(fig,heading,sub,footer):
 fig.text(.072,.926,heading,weight='bold',size=18)
 fig.text(.073,.877,sub,size=11,color=slate)
 fig.text(.073,.028,footer,size=9,color=slate)
fig,(ax,bot)=plt.subplots(2,1,figsize=(10.6,7.3),gridspec_kw={'height_ratios':[1,1]})
fig.subplots_adjust(left=.104,right=.968,bottom=.144,top=.79,hspace=.21)
title(fig,'The fused kernel wins at 64 and 80 columns','The cuBLAS time falls at 65. The fused path briefly recovers at 80 before slowing again.','RTX 4060 Laptop 8 GB   /   synthetic BF16   /   M = K = 4096   /   SplitK = 1   /   5 processes per width   /   categorical N axis')
for a in [ax,bot]:
 style(a);a.set_xlim(-.55,len(ns)-.45);a.set_xticks(ix)
 for j,n in enumerate(ns):
  if n%16==0:a.axvspan(j-.43,j+.43,color='#eff7f5',zorder=-2)
ax.set_xticklabels([]);ax.set_ylabel('Median latency (µs)')
for key,color,marker,label in [('T_ms',sky,'o','cuBLAS (TC label)'),('F_ms',teal,'s','Fused')]:
 v=cols(s,key)*1e3
 ax.plot(ix,v,color=color,marker=marker,ms=6,lw=1.7,label=label)
 ax.errorbar(ix,v,[v-cols(s,key+'_q1')*1e3,cols(s,key+'_q3')*1e3-v],fmt='none',color=color,capsize=4)
ax.set_ylim(140,350);ax.legend(loc='upper left',ncol=2,frameon=False)
bot.axhline(1,ls='--',color=slate,lw=1)
bot.set_xticklabels([str(n) for n in ns]);bot.set_ylim(.54,1.82);bot.set_ylabel('TC / fused (×)')
for j,n in enumerate(ns):
 g=[float(x['ratio']) for x in runs if int(x['N'])==n]
 m=st.median(g);c=teal if m>1 else orange
 bot.scatter(j+np.linspace(-.2,.2,len(g)),g,color=c,s=17)
 bot.text(j,m+.074 if m>=1 else m-.131,f'{m:.2f}',ha='center',color=c,weight='bold')
bot.set_xlabel('Output columns N     •     shading marks Fast dispatch     •     dots show processes, labels show medians',labelpad=11)
fig.savefig('widths.png',dpi=180)
from pathlib import Path
if not Path('dispatch.csv').exists():raise SystemExit
d=table('dispatch');c=table('controls')
g=[x for x in table('control-summary') if x['variant']=='fast64' or x['variant'].startswith('pad')]
g.sort(key=lambda x:int(x['shared']))
fig,(ax,bot)=plt.subplots(2,1,figsize=(10.6,7.5),gridspec_kw={'height_ratios':[.85,1.15]})
fig.subplots_adjust(left=.1,right=.96,bottom=.15,top=.78,hspace=.45)
title(fig,'Resource limits and the fixed-width test','Top: driver limits for the traced fused kernels. Bottom: extra shared memory reserved on the same Fast64 binary.','RTX 4060 Laptop 8 GB   /   synthetic BF16   /   M = K = 4096   /   5 independent control processes   /   shared-memory sizes are categorical')
for a in [ax,bot]:style(a)
ax.set_xticks(ix,ns);ax.set_xlabel('Output columns N');ax.set_yticks([0,1,2,3]);ax.set_ylim(0,3.6)
ax.set_ylabel('Max blocks / SM')
ax.bar(ix,cols(d,'blocks_per_sm'),color=[teal if int(x['blocks_per_sm'])==3 else sky for x in d],width=.66)
ax.axhline(64/24,color=orange,ls='--',lw=1.2)
ax.text(12.5,2.92,'64 blocks / 24 SMs',ha='right',color=orange,fontsize=9)
for j,x in enumerate(g):
 v=[float(a['ms'])*1e3 for a in c if a['variant']==x['variant']]
 m=st.median(v);color={1:orange,2:sky,3:teal}[int(x['blocks'])]
 bot.scatter(j+np.linspace(-.15,.15,len(v)),v,color=color,s=25)
 bot.text(j,m+16,f'{m:.1f} µs',ha='center',weight='bold',color=color)
bot.set_xticks(range(len(g)),[f"{int(x['shared']):,}\n{x['blocks']} blocks/SM" for x in g])
bot.set_xlabel('Dynamic shared memory reserved per block (bytes)',labelpad=10)
bot.set_ylim(0,1.2*max(float(r['ms'])*1e3 for r in c if r['variant'] in [x['variant'] for x in g]))
bot.set_ylabel('Fast64 latency (µs)')
fig.savefig('resources.png',dpi=180)
