"""Regenerate all derived tables from public per-process and activity data. No GPU required."""
from pathlib import Path
import csv,math,json,statistics as st
from collections import Counter
def rows(name):
 with open(name+'.csv') as f:return list(csv.DictReader(f))
def emit(name,data):
 with open(name+'.csv','w',newline='') as f:
  w=csv.DictWriter(f,list(data[0]));w.writeheader();w.writerows(data)
def med(g,k):return st.median(float(r[k]) for r in g)
def same(a,b):assert math.isclose(float(a),float(b),rel_tol=1e-10,abs_tol=1e-13),(a,b)
plan=json.load(open('plan.json'));ns=plan['trace']
allrows=rows('runs')
tt=[x for x in allrows if x['kind']=='timing']
assert [x['id'] for x in tt]==[f'b{i}-{n}' for i,b in enumerate(plan['order'],1) for n in b]
assert all(x[k]=='PASS' for x in tt for k in ('identity','execution','output','performance'))
assert len(tt)==65 and len(set(x['A'] for x in tt))==1
num=rows('numeric')
for x in tt:
 same(x['ratio'],float(x['T_ms'])/float(x['F_ms']))
 same(x['secondary'],float(x['P_ms'])/float(x['F_ms']))
 checks=[r for r in num if r['id']==x['id']]
 assert len(checks)==6 and all(int(r['count'])==4096*int(x['N']) and int(r['over'])==0 for r in checks)
 assert abs(float(x['end'])-float(x['start']))<120
s=rows('summary')
assert [int(r['N']) for r in s]==ns
for r in s:
 g=[x for x in tt if x['N']==r['N']]
 assert int(r['processes'])==len(g)==5
 assert len(set(x['B'] for x in g))==1
 for k in ['T_ms','P_ms','F_ms','ratio','secondary']:
  q,m,z=st.quantiles([float(x[k]) for x in g],method='inclusive')
  for suffix,v in zip(['','_q1','_q3','_iqr'],[m,q,z,z-q]):same(r[k+suffix],v)
 print(r['N'],'T F R IQR',*(round(float(r[k]),6) for k in ['T_ms','F_ms','ratio','ratio_iqr']), 'Faster',sum(float(x['ratio'])>1 for x in g),'unique P/T/F',*(len(set(x[k] for x in g)) for k in 'PTF'))
print('FP64 outputs compared',3*4096*sum(ns)*5)
# Decompose each block first. Means of logs preserve additivity.
edges=[]
for a,b in list(zip(ns,ns[1:]))+[(64,128),(65,80),(80,96)]:
 data=[]
 for i in range(1,6):
  x,y=[next(z for z in tt if z['id']==f'b{i}-{n}') for n in [a,b]]
  lt=math.log(float(y['T_ms'])/float(x['T_ms']))
  lf=-math.log(float(y['F_ms'])/float(x['F_ms']))
  same(lt+lf,math.log(float(y['ratio'])/float(x['ratio'])))
  data.append((lt,lf))
 t,f=map(st.mean,zip(*data))
 edges.append(dict(N1=a,N2=b,mean_log_T=t,mean_neg_log_F=f,log_ratio_change=t+f,T_factor=math.exp(t),F_factor=math.exp(-f),ratio_factor=math.exp(t+f)))
emit('changes',edges)
print('Endpoint change',edges[-3])
if not Path('controls.csv').exists():raise SystemExit
controls=rows('controls');kernels=rows('kernels')
cfg=json.load(open('control-plan.json'))
for i,trial in enumerate(cfg['order'],1):
 g=[x for x in controls if x['id']==f'c{i}']
 assert [x['variant'] for x in g]==[x.split()[0] for x in trial]
 assert all(int(x['over'])==0 for x in g)
out=[]
for v in sorted(set(x['variant'] for x in controls)):
 g=[x for x in controls if x['variant']==v]
 assert len(g)==5
 x=g[0]
 assert len(set((z['regs'],z['blocks'],z['blocks_no_dynamic'],z['shared']) for z in g))==1
 a,m,b=st.quantiles([float(x['ms']) for x in g],method='inclusive')
 out.append(dict(variant=v,N=x['N'],W=x['W'],shared=x['shared'],regs=x['regs'],blocks=x['blocks'],blocks_no_dynamic=x['blocks_no_dynamic'],median_ms=m,q1=a,q3=b))
emit('control-summary',out)
comparisons=[]
for a,b in [('fast64','pad32768'),('pad32768','pad33280'),('fast64','pad44480'),('fast80','fast80pad'),('fast64','safe64'),('safe64','safe80'),('safe80','safe128'),('fast64','fast128'),('tc64','tc65'),('tc64','tc128'),('fast64','safe65'),('fast80pad','fast128')]:
 v=[]
 for i in range(1,6):
  x,y=[float(next(r['ms'] for r in controls if r['id']==f'c{i}' and r['variant']==k)) for k in (a,b)]
  v.append(y/x)
 q,m,z=st.quantiles(v,method='inclusive')
 comparisons.append(dict(first=a,second=b,median_second_over_first=m,q1=q,q3=z,min=min(v),max=max(v)))
emit('interventions',comparisons)
dispatch=[]
for n in ns:
 p,t,f=[next(k for k in kernels if k['id']==f'a{n}' and k['label']==label) for label in 'PTF']
 assert all(int(x['calls'])==2100 for x in (p,t,f))
 branch='fast' if n%16==0 else 'safe';w=(n+15)//16*16
 x=next(z for z in out if z['variant']==branch+str(w))
 assert x['regs']==f['regs'] and x['shared']==f['dynamic'] and f['threads']=='128' and f['static']=='0'
 b=int(x['blocks'])
 reduction=[k for k in kernels if k['id']==f'a{n}' and k['label']=='T_reduce']
 dispatch.append(dict(N=n,T_stages=1+len(reduction),T_reduce_us=reduction[0]['median_us'] if reduction else '',T_kernel=t['kernel'],T_grid=t['gridX']+'x'+t['gridY'],T_regs=t['regs'],T_smem=int(t['dynamic'])+int(t['static']),F_branch=branch,W=w,F_regs=f['regs'],F_smem=f['dynamic'],blocks_per_sm=b,no_dynamic_ceiling=x['blocks_no_dynamic'],theoretical_occ_pct=100*b*128/1536,grid_blocks=64,capacity=24*b,ceil_grid_over_capacity=math.ceil(64/(24*b))))
emit('dispatch',dispatch)
print('Cross-checked traces, static limits, control ordering and paired latency ratios.')
