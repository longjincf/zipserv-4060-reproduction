from pathlib import Path as P
import csv,sys,subprocess as sp,re,hashlib
def sha(p):return hashlib.sha256(P(p).read_bytes()).hexdigest()
sp.run('g++-12 -O2 occupancy.cpp -lcuda -o occupancy'.split(),check=True)
for v in sys.argv[1:]:
 lib=P(v+'/build/libL_API.so').resolve()
 path=P('modules')/v;path.mkdir(parents=True)
 sp.run(['cuobjdump','-xelf','all',lib],cwd=path,check=True)
 cubin=max(path.glob('*.cubin'),key=lambda p:p.stat().st_size)
 symbols=sp.check_output(['readelf','-Ws',cubin],text=True).splitlines()
 with open(v+'.resources.csv','x') as fp:
  w=csv.writer(fp);w.writerow('variant,W,lib,cubin,symbol,dynamic,regs,local,SM,threadsSM,blocks,noDynamic,at44480'.split(','))
  for size in [80,96]:
   name=('BF16TripleBitmap_MM_Kernel_'+('Safe' if size==80 else 'Fast')) if v=='compat' else 'R3'+('Safe80' if size==80 else 'Fast96')
   sym,=[x.split()[-1] for x in symbols if 'GLOBAL' in x and name in x and f'Li{size//16}ELi0E' in x]
   sh=44480 if v=='pad' else 32192 if size==80 else {'staged':30144,'single':32256}.get(v,36288)
   result=sp.check_output(['./occupancy',cubin,sym,str(sh)],text=True).strip()
   print(v,size,sh,result)
   w.writerow([v,size,sha(lib),sha(cubin),sym,sh,*result.split(',')])
