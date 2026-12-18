import subprocess as sp, os,time,json,hashlib,sys,re,shutil
from pathlib import Path as P
root=P.cwd()
os.environ.update(LD_LIBRARY_PATH=str(root/'compat/build')+':/usr/lib/x86_64-linux-gnu',CUDA_VISIBLE_DEVICES='0')
def sha(p):return hashlib.file_digest(open(p,'rb'),'sha256').hexdigest()
def save(p,x):p.write_text(json.dumps(x,indent=2))
def gpu():return sp.check_output(['nvidia-smi','--query-gpu=uuid,name,temperature.gpu,clocks.sm,power.draw,memory.used','--format=csv,noheader'],text=True).strip()
def run(id,n,kind,v):
 os.environ['LD_LIBRARY_PATH']=str(root/v/'build')+':/usr/lib/x86_64-linux-gnu'
 time.sleep(2)
 g=gpu()
 if int(g.split(',')[2])>=85 or shutil.disk_usage('.').free<1e9 or sp.check_output(['nvidia-smi','--query-compute-apps=pid','--format=csv,noheader']).strip():raise SystemExit('resource stop')
 d=root/'raw'/id;d.mkdir(parents=True)
 exe=root/('traced' if kind=='activity' else 'diagnostic')
 cmd=[str(exe),'4096','4096',str(n),'1']
 libs=[P(x).resolve() for x in re.findall(r'=> (/\S+)',sp.check_output(['ldd',exe],text=True)) if any(y in x for y in ['libcupti','cublas','libL_API','libstdc++'])]+[P('/usr/lib/x86_64-linux-gnu/libcuda.so.1').resolve()]
 def identity():return {str(x):sha(x) for x in [exe]+libs}
 assert (root/v/'build/libL_API.so') in libs
 meta=dict(variant=v,id=id,kind=kind,N=n,argv=cmd,cwd=str(d),seed=12345,sha='15378387cb09634527ab0b20b7abfc9ffd5b62c5',device=g.split(',')[0],build={x:sha(x) for x in ['compat.diff','compat.log','diag.diff','diag.log','reference.cpp','reference','run.py','insert.inc','generate.cu',v+'.resources.csv']+([] if v=='compat' else [v+'.diff',v+'.log','patch.py','helpers.cuh','build.sh'])+(['activity.diff','activity.log','activity.h'] if kind=='activity' else [])},flags=[x for name in [v+'.log','diag.log']+(['activity.log'] if kind=='activity' else []) for x in open(name) if '/usr/bin/nvcc' in x],inputs={'A':sha('ref/A.bin'),'B':sha(f'ref/B{n}.bin')},post=['./reference',str(n),str(d)],ld=os.environ['LD_LIBRARY_PATH'],plan=sha('plan.json') if P('plan.json').exists() else None)
 save(d/'request.json',dict(meta,files=identity()))
 start=time.time();maps=[];actual=[]
 with open(d/'stdout','w') as a,open(d/'stderr','w') as b:
  p=sp.Popen(cmd,cwd=d,stdout=a,stderr=b)
  time.sleep(.32)
  try:
   proc=P('/proc')/str(p.pid)
   actual=(proc/'cmdline').read_bytes().decode().strip('\0').split('\0')
   maps=sorted(set(x.split()[-1] for x in (proc/'maps').read_text().splitlines() if any(str(z) in x for z in libs+[exe])))
  except OSError:pass
  try:rc=p.wait(timeout=120)
  except sp.TimeoutExpired:p.kill();p.wait();rc=124
 end=time.time()
 s=(d/'stdout').read_text(errors='replace')
 postrc=None;ref=None
 if rc==0 and sha(d/'B.bin')==meta['inputs']['B']:
  with open(d/'checks.csv','w') as out,open(d/'post.err','w') as err:
   postrc=sp.run(meta['post'],stdout=out,stderr=err,timeout=120).returncode
  if P(f'ref/R{n}.f64').exists():ref=sha(f'ref/R{n}.f64')
 save(d/'observed.json',dict(meta,postrc=postrc,ref=ref,files=identity(),process=actual,maps=maps,start=start,end=end,before=g,after=gpu(),rc=rc,dimensions=re.findall('Dimensions: (.*)',s),errors=re.findall('Total absolute error: (.*)',s),artifacts={x.name:sha(x) for x in d.iterdir() if x.is_file()}))
 print(id,rc,postrc,round(end-start,2),flush=True)
 if rc or postrc!=0 or 'Test Complete' not in s:raise SystemExit(1)
if __name__=='__main__':
 if sys.argv[1] in ('timing','activity'):
  k=sys.argv[1]
  for id,n,v in json.load(open('plan.json'))[k]:run(id,n,k,v)
 else:run(sys.argv[1],int(sys.argv[2]),sys.argv[3],sys.argv[4])
