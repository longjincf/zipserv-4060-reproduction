from run import *
for arg in sys.argv[1:]:
 v,n,tool=arg.split('-')
 d=root/'sanity'/('cs-'+arg);d.mkdir(parents=True)
 time.sleep(2)
 g=gpu()
 if int(g.split(',')[2])>=85 or shutil.disk_usage('.').free<1e9 or sp.check_output(['nvidia-smi','--query-compute-apps=pid','--format=csv,noheader']).strip():raise SystemExit('resource stop')
 os.environ['LD_LIBRARY_PATH']=str(root/v/'build')+':/usr/lib/x86_64-linux-gnu'
 needle='BF16TripleBitmap_MM_Kernel' if v=='compat' else 'R3'
 cmd=[str(root/'tools/unpack/compute-sanitizer/compute-sanitizer'),'--tool',tool,'--kernel-name','kns='+needle,'--launch-count','1','--error-exitcode','92','--log-file','sanitizer.txt',str(root/'probe'),'4096','4096',n,'1']
 files=[root/'probe',root/v/'build/libL_API.so',P('probe.diff'),P(v+'.diff'),P('ref/A.bin'),P(f'ref/B{n}.bin'),P(f'ref/R{n}.f64'),P(cmd[0])]
 save(d/'request.json',dict(id=d.name,argv=cmd,before=g,ld=os.environ['LD_LIBRARY_PATH'],files={str(p):sha(p) for p in files},kind='sanitizer only',sha='15378387cb09634527ab0b20b7abfc9ffd5b62c5'))
 start=time.time()
 with open(d/'stdout','w') as a,open(d/'stderr','w') as b:
  try:rc=sp.run(cmd,cwd=d,stdout=a,stderr=b,timeout=120).returncode
  except sp.TimeoutExpired:rc=124
 post=None
 if (d/'F.bin').exists():
  with open(d/'checks.csv','w') as out:post=sp.run(['./reference',n,str(d)],stdout=out).returncode
 save(d/'observed.json',dict(rc=rc,post=post,start=start,end=time.time(),argv=cmd,after=gpu(),artifacts={x.name:sha(x) for x in d.iterdir() if x.is_file()}))
 print(arg,rc,post,flush=True)
