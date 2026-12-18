from run import *
import random,csv
for id in 'compat-72 staged-72 staged-65 staged-96 single-96 guard-96 guard-72'.split():
 o=json.load(open(f'raw/p-{id}/observed.json'))
 assert o['rc']==o['postrc']==0 and set(o['files'])==set(o['maps'])
variants=['compat','guard','staged','pad','single']
groups=[(n,v) for n in [65,72,96] for v in variants if n==96 or v!='single']
rng=random.Random(406093)
timing=[[f'b{i}-{v}-{n}',n,v] for i in range(1,6) for n,v in rng.sample(groups,len(groups))]
activity=[[f'a-{v}-{n}',n,v] for n,v in groups]
paths=['diagnostic','traced','reference','reference.cpp','run.py','helpers.cuh','patch.py','build.sh','pad.sh','occupancy.cpp','occupancy.py','freeze.py','diag.diff','activity.diff','activity.h','insert.inc','generate.cu']+[str(p) for p in sorted(P('ref').iterdir())]
for v in variants:
 paths.extend([v+'/build/libL_API.so',v+'.diff',v+'.log',v+'.resources.csv'])
assert sha('compat/build/libL_API.so')=='cfac901c497ecd96807e60b3ca47b73c2e665a13cb744c4b671b80116ee90007'
def cubin(v):return next(csv.DictReader(open(v+'.resources.csv')))['cubin']
assert cubin('staged')==cubin('pad')
p=dict(time=time.time(),commit='15378387cb09634527ab0b20b7abfc9ffd5b62c5',M=4096,K=4096,split=1,seed=12345,blocks=5,random=406093,timing=timing,activity=activity,warm=100,iters=2000,primary='guard F/staged F within block at 65,72,96. Guard clamps unused offset lookahead. Also compat F/staged F and same-process T/F. Report medians and inclusive quartiles. Success: all five numerical checks, no spills, driver ceiling >=3 and median speedup vs guard >1; cuBLAS speedup separate.',secondary='same cubin pad vs staged; second Fast96 single implementation vs guard. Pilot-selected staged is primary, no exclusions for latency.',output='all final P/T/F finite, exact input host/device, independent decode exact, all full pairs and all FP64 comparisons abs <= 2e-5+0.01*abs(ref), near <2e-5. Require F byte equality against guard within block for optimization claim.',stop='2s cooling, before each stop on >=85C or other compute jobs or free<1GB. 120s timeout; stop on failed execution or reference check. Keep failures. Retries fresh IDs only.',bindings={k:sha(k) for k in paths})
with open('plan.json','x') as f:json.dump(p,f,indent=2)
