from run import *
import random
variants=[]
for w in [64,80,96,112,128]:
 mem=11712+256*w
 variants.extend([f'fast{w} Fast {w} {w} {mem}',f'safe{w} Safe 64 {w} {mem}',f'tc{w} T {w} 0 0'])
for sh in (32192,32768,33280,36288,44480,53248):
 variants.append(f'pad{sh} Fast 64 64 {sh}')
variants.extend(['tc65 T 65 0 0','safe65 Safe 65 80 32192','fast80pad Fast 80 80 44480'])
def freeze():
 rng=random.Random(406091)
 paths=['control','control.inc','fused.cubin','control.diff','control.log','controls.py','ref/R64.f64','plan.json']
 with open('control-plan.json','x') as f:
  json.dump(dict(created=time.time(),order=[rng.sample(variants,len(variants)) for i in range(5)],seed=406091,blocks=5,warm=30,iters=400,purpose='supplement; randomized same-prefix trials, N64 A/B plus zero columns. Check every variant against R64 and zero padding; compare paired medians. Do not pool with timing series.',bindings={p:sha(p) for p in paths}),f,indent=2)
def execute(i,order):
 id=f'c{i}'
 s=P('run.py').read_text().split("if __name__")[0]
 s=s.replace("exe=root/('traced' if kind=='activity' else 'diagnostic')","exe=root/'control'")
 s=s.replace("['compat.diff',","['control-plan.json','control.log','control.diff','control.inc','controls.py','fused.cubin','compat.diff',")
 s=s.replace("flags=[x for name in ['compat.log',","flags=[x for name in ['control.log','compat.log',")
 s=s.replace(" save(d/'request.json',"," (d/'order.txt').write_text("+repr('\n'.join(order)+'\n')+")\n meta.update(order=sha(d/'order.txt'))\n save(d/'request.json',")
 ns={'__name__':'ctrl'}
 exec(compile(s,'control_runner','exec'),ns)
 ns['run'](id,64,'control')
if __name__=='__main__':
 if sys.argv[1]=='freeze':freeze()
 else:
  p=json.load(open('control-plan.json'))
  assert all(sha(k)==v for k,v in p['bindings'].items())
  for i,order in enumerate(p['order'],1):execute(i,order)
