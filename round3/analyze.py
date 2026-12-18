"""Recompute the round-three paired tables. Standard library only."""
import csv,statistics as st,math,json
from pathlib import Path as P
def rows(f):
 with open(f+'.csv') as fp:return list(csv.DictReader(fp))
def write(f,a):
 with open(f+'.csv','w',newline='') as fp:
  w=csv.DictWriter(fp,list(dict.fromkeys(k for r in a for k in r)));w.writeheader();w.writerows(a)
def same(x,y):assert math.isclose(float(x),float(y),abs_tol=1e-12,rel_tol=1e-10)
def stats(v,name):
 a,b,c=st.quantiles(v,n=4,method='inclusive')
 return {name:b,name+'_q1':a,name+'_q3':c,name+'_iqr':c-a,name+'_min':min(v),name+'_max':max(v)}
def main():
 plan=json.load(open('plan.json'))
 proc=rows('runs');timed=[r for r in proc if r['kind']=='timing']
 assert len(timed)==65
 assert [[r['id'],int(r['N']),r['variant']] for r in timed]==plan['timing']
 assert len({x['id'] for x in timed})==65
 numbers=rows('numeric')
 for x in timed:
  assert all(x[k]=='PASS' for k in ('execution','identity','performance','output'))
  same(x['ratio'],float(x['T_ms'])/float(x['F_ms']))
  checks=[r for r in numbers if r['id']==x['id']]
  assert [r['pair'] for r in checks]==['TP','FP','FT','P64','T64','F64']
  assert all(int(r['count'])==4096*int(x['N']) and int(r['over'])==0 for r in checks)
 def time(n,v):
  return [next(x for x in timed if x['id']==f'b{i}-{v}-{n}') for i in range(1,6)]
 summary=[];paired=[]
 for n in [65,72,96]:
  variants=['compat','guard','staged','pad']+(['single'] if n==96 else [])
  group=[x for x in timed if int(x['N'])==n]
  for k in ['A','B','P','T','F']:assert len({x[k] for x in group})==1
  for v in variants:
   g=time(n,v);r=dict(N=n,variant=v,processes=len(g))
   for key in ('F_ms','T_ms','P_ms','ratio','secondary'):
    r.update(stats([float(x[key]) for x in g],key))
   r.update(wins_vs_T=sum(float(x['ratio'])>1 for x in g),bits_equal_T=sum(x['F']==x['T'] for x in g))
   summary.append(r)
  for u,v in [('guard','staged'),('compat','staged'),('pad','staged'),('guard','compat')]+([('guard','single'),('single','staged')] if n==96 else []):
   a,b=time(n,u),time(n,v)
   ratios=[float(x['F_ms'])/float(y['F_ms']) for x,y in zip(a,b)]
   pct=[100*(1-1/x) for x in ratios]
   paired.append(dict(N=n,numerator=u,denominator=v,blocks=5,**stats(ratios,'speedup'),latency_reduction_pct=st.median(pct),wins=sum(x>1 for x in ratios),**{f'b{i}':z for i,z in enumerate(ratios,1)}))
 write('summary',summary);write('paired',paired)
 print('primary numerical comparisons',sum(int(x['N'])*4096*3 for x in timed))
 print('T and F bit-identical processes',sum(x['T']==x['F'] for x in timed))
 print('max F vs FP64',max(float(x['F64_maxabs']) for x in timed))
 for x in summary:print(x['N'],x['variant'],*(round(x[k],6) for k in ['F_ms','T_ms','ratio','ratio_iqr','wins_vs_T']))
 for x in paired:print(x['N'],x['numerator'],x['denominator'],*(round(x[k],5) for k in ['speedup','speedup_iqr','latency_reduction_pct','wins']))
 if not P('kernels.csv').is_file():return
 activity=rows('kernels');out=[]
 for id,n,v in plan['activity']:
  g=[r for r in activity if r['id']==id]
  assert [x['label'] for x in g]==['P','T','F'] and all(int(x['calls'])==2100 for x in g)
  t,f=g[1:]
  info=next(r for r in rows(v+'.resources') if int(r['W'])==(80 if n<80 else 96))
  assert f['kernel']==info['symbol'] and f['dynamic']==info['dynamic'] and f['regs']==info['regs'] and f['local_bytes']==info['local']=='0'
  assert int(f['threads'])==128 and int(f['gridX'])*int(f['gridY'])==64
  b=int(info['blocks'])
  assert b==(3 if v in ('staged','single') else 2)
  assert info['cubin']==next(r['cubin'] for r in rows('staged.resources')) if v=='pad' else True
  out.append(dict(N=n,variant=v,regs=f['regs'],dynamic_B=f['dynamic'],blocks=b,no_dynamic=info['noDynamic'],ceiling_pct=100*b*128/int(info['threadsSM']),capacity=b*int(info['SM']),T_kernel=t['kernel'],F_kernel=f['kernel'],calls_each=2100))
 write('dispatch',out)
 print('CUPTI launches',sum(int(x['calls']) for x in activity))
 print('T kernel symbols',set(x['T_kernel'] for x in out))
if __name__=='__main__':main()
