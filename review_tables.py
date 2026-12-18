"""Offline consistency checks for the derived public tables only."""
import csv,math,statistics as st,json
def rows(name):
 with open(name+'.csv') as f:return list(csv.DictReader(f))
def same(x,y):
 if not math.isclose(float(x),float(y),rel_tol=1e-10,abs_tol=1e-12):raise ValueError((x,y))
plan=json.load(open('plan.json'))
timed=[x for x in rows('runs') if x['kind']=='timing']
assert [r['id'] for r in timed]==[f'b{i}-{n}' for i,b in enumerate(plan['order'],1) for n in b]
assert len(timed)==30
for r in timed:
 assert r['performance']=='PASS' and r['rc']=='0'
 for tag,col in [('TC_ratio','T_ms'),('nonTC_ratio','P_ms')]:
  same(r[tag],float(r[col])/float(r['F_ms']))
 for p in ['TP','FT','FP']:assert 0<=int(r[p+'_count'])<=int(r['elements'])==int(r['N'])*4096
for s in rows('summary'):
 v=[r for r in timed if r['N']==s['N']]
 assert len(v)==int(s['processes'])==5
 for k in ['TC_ratio','nonTC_ratio','T_ms','P_ms','F_ms','FT_count','FT_maxrel']:
  a,b,c=st.quantiles([float(r[k]) for r in v],method='inclusive')
  for suffix,value in [('',b),('_q1',a),('_q3',c),('_iqr',c-a)]:same(s[k+suffix],value)
print('30 process rows: order, ratios, denominators, medians and quartiles consistent')
