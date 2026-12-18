import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np,csv
rows=list(csv.DictReader(open('runs.csv')))
ns=[8,16,32,64,128,256]
series=[[r for r in rows if r['performance']=='PASS' and int(r['N'])==n] for n in ns]
assert all(len(g)==5 for g in series)
def canvas(title,subtitle):
 fig,ax=plt.subplots(figsize=(9,5.2))
 fig.subplots_adjust(left=.11,right=.96,top=.76,bottom=.22)
 fig.text(.055,.9,title,fontsize=17,color='#122943',weight='bold')
 fig.text(.055,.835,subtitle,fontsize=10,color='#435572')
 fig.text(.055,.045,'RTX 4060 Laptop 8 GB   /   Synthetic BF16   /   M = K = 4096   /   SplitK = 1   /   5 processes per N',fontsize=9,color='#435572')
 ax.spines[:].set_visible(False)
 ax.grid(axis='y',color='#e2e8f0')
 ax.set_axisbelow(True)
 ax.tick_params(length=0,pad=7)
 ax.set_xticks(range(6),ns)
 ax.set_xlabel('N  (output columns)',labelpad=9)
 ax.set_xlim(-.5,5.5)
 return fig,ax
fig,ax=canvas('Relative kernel latency by output width','Points show paired process ratios. Bars span Q1 to Q3. Values above 1 favor the fused kernel.')
ax.axhline(1,ls='--',color='#536277',lw=1)
for key,color,offset,label in [('TC_ratio','#006c79',-.14,'TC / fused'),('nonTC_ratio','#a44b23',.14,'non-TC / fused')]:
 for i,g in enumerate(series):
  a=[float(r[key]) for r in g]
  lo,med,hi=np.quantile(a,[.25,.5,.75])
  x=i+offset
  ax.vlines(x,lo,hi,lw=6,color=color)
  ax.scatter(x+np.linspace(-.085,.085,len(a)),a,s=19,color=color,alpha=.75,label=label if i==0 else None)
  ax.text(x,hi+.13,f'{med:.2f}',ha='center',color=color,fontsize=9)
ax.set_ylabel('cuBLAS time / fused time (×)')
ax.set_ylim(0,5.05)
ax.legend(ncol=2,frameon=False,loc='upper left')
fig.savefig('speed.png',dpi=180)
fig,ax=canvas('How often BF16 outputs differ','Upstream relative threshold > 0.0001, including zero-reference mismatches. Descriptive only.')
for j,(key,label,color) in enumerate([('TP','TC vs non-TC','#65758d'),('FP','Fused vs non-TC','#ab5126'),('FT','Fused vs TC','#006c79')]):
 a=[np.median([100*int(r[key+'_count'])/int(r['elements']) for r in g]) for g in series]
 x=np.arange(6)+.24*(j-1)
 ax.bar(x,a,.22,label=label,color=color)
 if j==2:
  for u,v in zip(x,a):ax.text(u,v+.012,f'{v:.2f}',ha='center',fontsize=9,color=color)
ax.set_ylabel('Median share of M × N (%)')
ax.set_ylim(0,.6)
ax.legend(frameon=False,ncol=3,loc='upper left')
fig.savefig('error.png',dpi=180)
