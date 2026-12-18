"""Optional occupancy counter check, outside all timed series."""
from run import *
for n in [64,65,80,96,128]:
 d=root/'raw'/f'probe{n}'
 time.sleep(2)
 g=gpu()
 if int(g.split(',')[2])>=85 or shutil.disk_usage('.').free<1e9 or sp.check_output(['nvidia-smi','--query-compute-apps=pid','--format=csv,noheader']).strip():raise SystemExit('resource stop')
 d.mkdir()
 exe=root/'diagnostic'
 cmd=['/usr/bin/ncu','--kernel-name','regex:BF16TripleBitmap_MM_Kernel','--launch-skip','100','--launch-count','1','--metrics','sm__warps_active.avg.pct_of_peak_sustained_active','--csv',str(exe),'4096','4096',str(n),'1']
 q=json.load(open(root/'raw'/f'b1-{n}'/'request.json'))
 q.update(id=d.name,cwd=str(d),kind='counter probe',argv=cmd,post=None,profiler_sha=sha(cmd[0]),probe_sha=sha('probe.py'),before=g)
 save(d/'request.json',q)
 start=time.time()
 with open(d/'stdout','w') as a,open(d/'stderr','w') as b:
  try:rc=sp.run(cmd,cwd=d,stdout=a,stderr=b,timeout=120).returncode
  except sp.TimeoutExpired:rc=124
 s=(d/'stdout').read_text(errors='replace')+(d/'stderr').read_text(errors='replace')
 status='PASS' if rc==0 and 'sm__warps_active.avg.pct_of_peak_sustained_active' in s and 'ERROR' not in s else 'INDETERMINATE'
 save(d/'observed.json',dict(start=start,end=time.time(),argv=cmd,rc=rc,after=gpu(),status=status,artifacts={x.name:sha(x) for x in d.iterdir() if x.is_file()}))
 print(n,status,rc,flush=True)
 if status!='PASS':break
