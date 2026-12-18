"""Additional untimed validation of every other Safe80 width.
Run after the primary study. Uses only the one-warmup, one-call probe.
"""
from run import *
import random
def prepare():
 base=root/'tails';base.mkdir();(base/'ref').mkdir()
 ns=[i for i in range(65,80) if i not in (65,72)]
 rng=random.Random(406094)
 order=[(n,v) for n in rng.sample(ns,len(ns)) for v in rng.sample(['guard','staged'],2)]
 command=['/usr/bin/nvcc','-ccbin','g++-12','-Icompat/kernel_benchmark','--std=c++14','--use_fast_math','-arch=sm_89','generate.cu','-o','tails/generate','-lcublas']
 sp.run(command,check=True)
 sp.run(['./generate',*map(str,ns)],cwd=base,check=True)
 assert sha(base/'ref/A.bin')==sha('ref/A.bin')
 for name in ['guard','staged','probe','reference','probe.diff','probe.log','diag.diff','diag.log','activity.log','compat.diff','compat.log','run.py','insert.inc','generate.cu','reference.cpp','guard.log','staged.log','guard.diff','staged.diff','guard.resources.csv','staged.resources.csv','patch.py','helpers.cuh','build.sh']:
  (base/name).symlink_to(root/name)
 paths=[*(base/'ref').glob('*.bin'),base/'generate',root/'probe',root/'probe.diff',root/'reference',root/'tailcheck.py',root/'plan.json']
 paths.extend(root/v/'build/libL_API.so' for v in ('staged','guard'))
 p=dict(created=time.time(),kind='numerical only, no timing statistics',warm=1,iters=1,random=406094,order=order,command=command,bindings={str(x.relative_to(root)):sha(x) for x in paths})
 save(base/'plan.json',p)
 (base/'freeze.sha256').write_text(sha(base/'plan.json')+'  plan.json\n')
def validate():
 base=root/'tails'
 p=json.load(open(base/'plan.json'))
 assert all(sha(k)==v for k,v in p['bindings'].items())
 os.chdir(base)
 # Share the manifest collector. Supply the short executable and isolated reference cache.
 s=(root/'run.py').read_text().split("if __name__")[0]
 s=s.replace("exe=root/('traced' if kind=='activity' else 'diagnostic')","exe=(root/'probe').resolve()")
 s=s.replace("(root/v/'build/libL_API.so') in libs","(root/v/'build/libL_API.so').resolve() in libs")
 s=s.replace("['compat.diff',","['probe.diff','probe.log','compat.diff',")
 s=s.replace("meta=dict(variant=v","meta=dict(probe_build=\"nvcc -ccbin g++-12 -Icompat/build -Icompat/kernel_benchmark --std=c++14 --use_fast_math -maxrregcount=255 -arch=sm_89 probe.cu -o probe -lcublas -lcusparse -Lcompat/build -lL_API\",variant=v")
 s=s.replace('time.sleep(2)','time.sleep(1)')
 ns={}
 exec(compile(s,'untimed tail collector','exec'),ns)
 for n,v in p['order']:
  ns['run'](f'check-{v}-{n}',n,'check',v)
if __name__=='__main__':
 if sys.argv[1]=='prepare':prepare()
 else:validate()
