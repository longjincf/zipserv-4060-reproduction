from pathlib import Path as P
import csv,hashlib,json,re,sys,shutil,tempfile,math,statistics as st
from numeric import numbers
def sha(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def get(p):return json.loads(p.read_text())
plan=get(P('plan.json'))
ph=sha('plan.json')
assert ph==P('freeze.sha256').read_text().split()[0]
order=[f'b{i}-{n}' for i,l in enumerate(plan['order'],1) for n in l]
def save(name,rows):
 if not rows:return
 with open(name+'.csv','w',newline='') as f:
  w=csv.DictWriter(f,list(dict.fromkeys(k for r in rows for k in r)))
  w.writeheader();w.writerows(rows)
ok='PASS';bad='REJECT';unk='INDETERMINATE';na='UNSUPPORTED'
def check(d):
 r=dict(id=d.name,identity=unk,execution=unk,output=unk,performance=unk,reason='missing manifest')
 num=[]
 if not all((d/p).is_file() for p in ['request.json','observed.json']):return r,num
 q=get(d/'request.json');o=get(d/'observed.json')
 n=q['N'];kind=q['kind']
 r.update(kind=kind,N=n,start=o['start'],rc=o['rc'],elements=n*4096)
 key=['id','kind','N','argv','cwd','seed','sha','device','build','flags','ld','plan','files']
 if any(not q.get(k) or not o.get(k) for k in key if k!='plan'):
  r['reason']='missing binding';return r,num
 mismatch=any(q[k]!=o[k] for k in key) or q['sha']!=plan['commit'] or q['id']!=d.name or q['seed']!=12345 or q['argv'][-4:]!=['4096','4096',str(n),'1'] or (kind!='pilot' and q['plan']!=ph)
 if kind in ('diag','activity'):
  log=P('diag.log' if kind=='diag' else 'activity.log')
  if not log.exists():r.update(reason='missing build log');return r,num
  mismatch |= q['files'].get(q['argv'][0],'?') not in log.read_text()
 if kind=='timing':mismatch |= d.name not in order or not d.name.endswith('-'+str(n))
 for k,h in plan['binding'].items():
  if k.startswith('compat/'):
   if kind not in ('diag','activity') or k.endswith('.so'):mismatch |= not any(x.endswith('/'+k) and y==h for x,y in q['files'].items())
  elif P(k).exists():mismatch |= sha(k)!=h
 for x,h in q['build'].items():
  if not P(x).exists():r['reason']='missing build record';return r,num
  mismatch |= sha(x)!=h
 if o['process'] and kind!='trace':mismatch |= o['process']!=q['argv']
 if mismatch:
  r.update(identity=bad,reason='binding conflict');return r,num
 artifacts=o.get('artifacts',{})
 for x in set(artifacts)|{'request.json','stdout','stderr','bf16_triplebm_res.csv'}:
  if x not in artifacts or not (d/x).is_file():r.update(reason='missing '+x);return r,num
  if sha(d/x)!=artifacts[x]:r.update(identity=bad,reason='digest conflict '+x);return r,num
 mapped=set(q['files'])<=set(o['maps'])
 r['identity']=ok if mapped and o['process'] and o['before'].startswith(q['device']) and o['after'].startswith(q['device']) else unk
 s=(d/'stdout').read_text()
 if o['rc'] or 'Test Complete' not in s or 'Cublas Error' in s or 'Cuda Error' in s:
  r.update(execution=bad,reason='exit or API failure');return r,num
 if o['dimensions']!=[f'M=4096, K=4096, N={n}, SPLIT_K=1'] or 'Dimensions: '+o['dimensions'][0] not in s:
  r.update(identity=bad,reason='shape conflict');return r,num
 data=list(csv.DictReader(open(d/'bf16_triplebm_res.csv')))
 if len(data)!=3 or [x['Kernel'] for x in data]!=['cuBLAS','cuBLAS_TC','CompGEMM'] or any([x[k] for k in ('M','K','N','SplitK')]!=q['argv'][-4:] for x in data):
  r.update(performance=bad,reason='CSV shape or duplication');return r,num
 times=[float(x['Duration(ms)']) for x in data]
 if not all(math.isfinite(x) and x>0 for x in times):r.update(performance=bad,reason='invalid latency');return r,num
 p,t,f=times
 r.update(P_ms=p,T_ms=t,F_ms=f,TC_ratio=t/f,nonTC_ratio=p/f)
 for label,name in zip(['TP','FP','FT'],['CuBLAS TC vs non-TC comparison results','Triple bitmap vs non-TC CuBLAS','Triple bitmap vs TC CuBLAS']):
  match=re.search(re.escape(name)+r':\s+Total absolute error: (\S+)\s+Max relative error: (\S+)\s+Average relative error: (\S+)\s+Significant error element count: (\d+)',s)
  if not match:r.update(reason='incomplete error sections');return r,num
  for k,v in zip(('L1','maxrel','avgrel','count'),match.groups()):
   r[label+'_'+k]=int(v) if k=='count' else float(v)
   if not math.isfinite(float(v)):r.update(output=bad,reason='nonfinite print');return r,num
 r['execution']=ok
 r['reason']='completed benchmark; no full arrays or per-call status'
 if kind=='timing' and r['identity']==ok:r['performance']=ok
 if kind!='timing':r['performance']=na
 if kind=='diag':
  if not all((d/(x+'.bin')).exists() for x in ['A','B','decoded','P','T','F']):return r,num
  num=numbers(d,n)
  fail=any(x['nan'] or x['inf'] or x['over'] or x['bits_wrong'] for x in num)
  r.update(output=bad if fail else ok,reason='diagnostic screen exceeded' if fail else 'finite, full pairs, sampled FP64 and exact A')
 if kind=='activity':
  log=(d/'stderr').read_text().splitlines()
  gpu=[x.split(',',8) for x in log if x.startswith('GPU,')]
  complete='DROPPED,0' in log and len(gpu)==6300 and all(x[1]=='0' and 0<int(x[2])<int(x[3]) for x in gpu)
  r.update(execution=ok if complete else unk,reason='CUPTI independent trace; see kernel counts')
 if kind=='trace':
  r.update(execution=unk,reason='wrapper; inspect trace coverage separately')
 return r,num
def main():
 rows=[];num=[]
 for d in sorted(P('raw').iterdir()):
  if d.is_dir():
   r,a=check(d);rows.append(r);num+=a
 rows.sort(key=lambda r:r.get('start',1e20))
 save('runs',rows);save('numeric',num)
 actual=[r['id'] for r in rows if r.get('kind')=='timing']
 print('planned',len(order),'actual',len(actual),'ordered',actual==order)
 summary=[]
 for n in sorted(plan['diag']):
  group=[r for r in rows if r.get('N')==n and r['performance']==ok]
  if not group:continue
  a=dict(N=n,processes=len(group),confirmed=sum(r['output']==ok for r in group))
  for key in ['P_ms','T_ms','F_ms','TC_ratio','nonTC_ratio','FT_count','FT_maxrel']:
   v=[r[key] for r in group]
   a[key]=st.median(v)
   if len(v)>1:
    q,_,z=st.quantiles(v,n=4,method='inclusive')
    a[key+'_q1']=q;a[key+'_q3']=z;a[key+'_iqr']=z-q
  summary.append(a)
 save('summary',summary)
 from collections import Counter
 print(Counter((r.get('kind'),r['identity'],r['execution'],r['output'],r['performance']) for r in rows))
 if '--test' in sys.argv:
  src=P('raw')/order[0]
  assert check(src)[0]['performance']==ok
  for case in ['missing','wrong']:
   with tempfile.TemporaryDirectory() as tmp:
    d=shutil.copytree(src,P(tmp)/src.name)
    if case=='missing':(d/'stdout').unlink()
    else:
     path=d/'observed.json';o=get(path);o['files'][o['argv'][0]]='0'*64;path.write_text(json.dumps(o))
    r=check(d)[0];print(case,r['identity'],r['reason'])
    assert r['identity']==(unk if case=='missing' else bad) and r['performance']!=ok
if __name__=='__main__':main()
