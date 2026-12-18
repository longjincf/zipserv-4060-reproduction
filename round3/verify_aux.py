"""Verify extra untimed tail tests and sanitizer records in a private archive."""
from verify import *
def sanity():
 rows=[]
 for d in sorted(P('sanity').iterdir()):
  q=read(d/'request.json');o=read(d/'observed.json')
  for k,h in o['artifacts'].items():require(sha(d/k)==h,'sanitizer artifact')
  require(q['argv']==o['argv'],'sanitizer arguments')
  s=(d/'sanitizer.txt').read_text()
  if d.name.startswith('cs-'):
   n=int(q['argv'][-2])
   require(o['rc']==o['post']==0 and ('ERROR SUMMARY: 0 errors' in s or '0 hazards displayed (0 errors, 0 warnings)' in s),'sanitizer check')
   require(sha(d/'B.bin')==sha(f'ref/B{n}.bin'),'probe input mismatch')
   for k in 'PTF':require(metrics(bf(d/(k+'.bin'),n*4096),ref(n))['over']==0,'probe numerical')
   result=PASS;reason='one matching launch clean'
  else:
   require(o['rc']!=0,'unexpected probe')
   result=UNK;reason='instrumentation unavailable'
  rows.append(dict(id=d.name,rc=o['rc'],result=result,reason=reason))
 save('sanitizers.csv',rows)
 print('sanitizer attempts',Counter(r['result'] for r in rows))
def tails():
 t=P('tails');cfg=read(t/'plan.json')
 require(sha(t/'plan.json')==(t/'freeze.sha256').read_text().split()[0],'tail plan')
 for x,h in cfg['bindings'].items():require(sha(x)==h,'tail hash '+x)
 require(sha('ref/A.bin')==sha(t/'ref/A.bin'),'A identity')
 out=[]
 for n,v in cfg['order']:
  d=t/'raw'/f'check-{v}-{n}'
  q=read(d/'request.json');o=read(d/'observed.json')
  require(q['plan']==sha(t/'plan.json') and q['variant']==v and q['N']==n,'tail configuration')
  require(q['files']==o['files'] and q['argv']==o['process'] and set(q['files'])<=set(o['maps']),'tail process identity')
  for name in ['probe',v+'/build/libL_API.so']:
   require(any(x.endswith('/'+name) and h==sha(name) for x,h in q['files'].items()),'tail executable')
  require(o['rc']==o['postrc']==0,'tail execution')
  for name,h in o['artifacts'].items():require(sha(d/name)==h,'tail artifact')
  require(sha(d/'B.bin')==sha(t/f'ref/B{n}.bin')==q['inputs']['B'] and o['ref']==sha(t/f'ref/R{n}.f64'),'tail input or reference')
  require('DECODE_EXACT 16777216' in (d/'stdout').read_text() and 'INPUT_HOST_DEVICE_MATCH' in (d/'stdout').read_text(),'decode check')
  y=np.fromfile(t/f'ref/R{n}.f64','<f8')
  b=bf(d/'B.bin',n*4096).reshape(n,4096)
  i=(np.arange(n)*97+13)%4096
  require(np.isfinite(y).all() and np.allclose(np.sum(A()[i]*b,axis=1),y[np.arange(n)*4096+i],rtol=0,atol=1e-13),'tail FP64 sample')
  arrays={k:bf(d/(k+'.bin'),n*4096) for k in 'PTF'}
  vals=[metrics(arrays[k],y) for k in 'PTF']+[metrics(arrays[k],arrays[l]) for k,l in ('TP','FP','FT')]
  require(all(x['over']==0 for x in vals),'tail tolerance')
  out.append(dict(id=d.name,N=n,variant=v,result=PASS,B=sha(d/'B.bin'),F=sha(d/'F.bin'),T=sha(d/'T.bin'),F64_maxabs=vals[2]['maxabs'],over=vals[2]['over']))
 for n in {r['N'] for r in out}:
  g=[r for r in out if r['N']==n]
  require(len(g)==2 and g[0]['F']==g[1]['F'] and g[0]['B']==g[1]['B'],'tail mismatch')
 require(len(out)==26,'missing coverage')
 save('tails.csv',out)
 print('non-timing tail checks',len(out),'match T',sum(r['F']==r['T'] for r in out))
if __name__=='__main__':
 sanity()
 if '--sanity' not in sys.argv:tails()
