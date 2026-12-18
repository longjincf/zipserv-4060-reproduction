"""Offline verifier for the round-two private measurement package. Python 3.12 + numpy."""
from pathlib import Path as P
from collections import Counter
from functools import lru_cache
import csv,hashlib,json,math,re,shutil,statistics as st,sys,tempfile
import numpy as np
def sha(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(p):return json.loads(P(p).read_text())
def table(p):
 with open(p) as f:return list(csv.DictReader(f))
def save(p,rows):
 if not rows:return
 with open(p,'w',newline='') as f:
  w=csv.DictWriter(f,list(dict.fromkeys(k for r in rows for k in r)));w.writeheader();w.writerows(rows)
def require(cond,reason):
 if not cond:raise ValueError(reason)
def needed(cond,reason):
 if not cond:raise FileNotFoundError(reason)
def bf(p,count):
 a=np.fromfile(p,dtype='<u2')
 require(len(a)==count,'array length')
 x=(a.astype('<u4')<<16).view('<f4').astype('<f8')
 require(np.isfinite(x).all(),'nonfinite BF16')
 return x
plan=read('plan.json')
cp=read('control-plan.json')
ph=sha('plan.json')
order={f'b{i}-{n}':n for i,block in enumerate(plan['order'],1) for n in block}
trace={f'a{n}':n for n in plan['trace']}
ctrl={f'c{i}':64 for i in range(1,6)}
expected={'pilot65':65,'pilot128':128,**order,**trace,**ctrl}
def freeze_check():
 for file,tag,cfg in [('plan.json','freeze.sha256',plan),('control-plan.json','control.freeze',cp)]:
  require(sha(file)==P(tag).read_text().split()[0],'plan changed')
  for path,h in cfg['bindings'].items():require(sha(path)==h,path+' differs from plan')
@lru_cache(None)
def A():return bf('ref/A.bin',4096**2).reshape(4096,4096)
@lru_cache(None)
def ref(n):
 # Different traversal and independent sample spanning every column.
 y=np.fromfile(f'ref/R{n}.f64','<f8')
 require(len(y)==4096*n and np.isfinite(y).all(),'reference invalid')
 b=bf(f'ref/B{n}.bin',4096*n).reshape(n,4096)
 rng=np.random.default_rng(8466+n)
 i=rng.integers(4096,size=n*4);j=np.repeat(np.arange(n),4)
 v=np.sum(A()[i]*b[j],axis=1,dtype=np.float64)
 require(np.allclose(v,y[j*4096+i],rtol=0,atol=1e-13),'FP64 reference mismatch')
 return y
def metrics(x,y):
 e=np.abs(x-y);v=np.abs(y)
 rel=np.divide(e,v,out=np.zeros_like(e),where=v>0)
 return dict(count=len(e),over=int((e>2e-5+.01*v).sum()),near=int((v<2e-5).sum()),zero=int((v==0).sum()),maxabs=float(e.max()),maxrel=float(rel.max()),stock=int(((rel>1e-4)|((v==0)&(e!=0))).sum()))
def activities(d,n):
 lines=(d/'stderr').read_text().splitlines()
 needed(lines.count('DROPPED,0')==1,'CUPTI drop count')
 a=sorted([l.split(',',14) for l in lines if l.startswith('GPU,')],key=lambda t:int(t[2]))
 needed(len(a) in (6300,8400),'activity count '+str(len(a)))
 require(len({r[4] for r in a})==len(a) and all(r[1]=='0' and int(r[3])>int(r[2])>0 for r in a),'activity timestamps or IDs')
 rows=[]
 middle=a[2100:-2100]
 stages=len(middle)//2100
 groups={'P':a[:2100],'T':middle[::stages],'F':a[-2100:]}
 if stages==2:
  groups['T_reduce']=middle[1::2]
  require(all('splitKreduce_kernel' in x[-1] for x in groups['T_reduce']),'unidentified extra activity')
 require(all('gemm' in x[-1].lower() for x in groups['T']+groups['P']),'cuBLAS dispatch not identified')
 for label,group in groups.items():
  variants=Counter(tuple(x[5:]) for x in group)
  needed(len(variants)==1,'mixed launch types in segment')
  x=group[0];gx,gy,dyn,reg,bx,by,bz,static,local=map(int,x[5:14])
  name=x[14]
  if label=='F':
   w=((n+15)//16)*16; branch='Fast' if w==n else 'Safe'
   require(f'Kernel_{branch}' in name and f'Li4ELi1ELi{w//16}ELi0E' in name and (gx,gy,bx,by,bz,dyn)==(1,64,128,1,1,11712+256*w),'fused launch mismatch')
  gap=span=''
  if label=='T':
   last=groups.get('T_reduce',group)
   span=st.median((int(y[3])-int(z[2]))/1000 for z,y in zip(group[100:],last[100:]))
   if stages==2:gap=st.median((int(y[2])-int(z[3]))/1000 for z,y in zip(group[100:],last[100:]))
  rows.append(dict(id=d.name,N=n,label=label,T_span_us=span,T_gap_us=gap,calls=len(group),kernel=name,gridX=gx,gridY=gy,threads=bx*by*bz,regs=reg,dynamic=dyn,static=static,local_bytes=local,median_us=st.median((int(r[3])-int(r[2]))/1000 for r in group[100:])))
 return rows
def intervention(d,r):
 seq=cp['order'][int(d.name[1:])-1]
 require(seq==(d/'order.txt').read_text().splitlines() and r['order']==sha(d/'order.txt'),'order conflict')
 arr=table(d/'control.csv')
 require(len(arr)==len(seq),'control count')
 b=(d/'B.bin').read_bytes()
 require((d/'padded.bin').read_bytes()==b+bytes(len(b)),'prefix or padding')
 for i,(spec,x) in enumerate(zip(seq,arr)):
  tag,branch,n,w,sh=spec.split()
  require([x[k] for k in ('seq','variant','N','W','shared')]==[str(i),tag,n,w,sh],'variant metadata')
  y=bf(d/(tag+'.bin'),int(n)*4096)
  m=metrics(y[:64*4096],ref(64))
  require(m['over']==0 and not np.any(y[64*4096:]),'control tolerance or padding')
  require(0<float(x['ms'])<math.inf,'control latency')
  x.update(id=d.name,over=m['over'],maxabs=m['maxabs'])
 return arr
PASS='PASS';UNK='INDETERMINATE';BAD='REJECT';NA='UNSUPPORTED'
def check(d):
 id=d.name;n=expected.get(id);kind='timing' if id in order else 'activity' if id in trace or id=='pilot128' else 'control' if id in ctrl else 'pilot'
 r=dict(id=id,N=n,kind=kind,identity=UNK,execution=UNK,output=UNK,performance=UNK if kind=='timing' else NA,reason='')
 num=[];events=[];controls=[];field='identity'
 try:
  q=read(d/'request.json');o=read(d/'observed.json')
  for k in ['files','id','N','kind','device','build','flags','argv','post','sha','seed','cwd','plan','ld','inputs']:
   needed(k in q and k in o,'missing '+k)
   require(o[k]==q[k],k+' conflict')
  require((q['id'],q['kind'],q['N'],q['seed'],q['sha'])==(id,kind,n,12345,plan['commit']),'request outside plan')
  require(q['plan']==(None if id in plan['pilot'] else ph),'wrong design')
  needed(o['process'] and o['maps'],'process evidence missing')
  exe={'activity':'traced','control':'control'}.get(kind,'diagnostic')
  root=P(q['cwd']).parents[1]
  require(q['argv']==o['process']==[str(root/exe),'4096','4096',str(n),'1'] and q['post']==['./reference',str(n),q['cwd']],'argv mismatch')
  require(q['device'] in P('env.txt').read_text() and all(o[k].startswith(q['device']) for k in ['before','after']),'GPU mismatch')
  needed(set(q['files'])<=set(o['maps']),'library mapping missing')
  require(all(q['files'][str(root/x)]==sha(x) for x in [exe,'compat/build/libL_API.so']),'archived binary mismatch')
  needed(all(any(k in p for p in q['files']) for k in ['libcublas.so','libcublasLt.so','libcuda.so','libstdc++']),'library identity missing')
  for k,h in q['build'].items():require(sha(k)==h,k+' digest')
  needed({'request.json','stdout','stderr','bf16_triplebm_res.csv','checks.csv','B.bin','P.bin','T.bin','F.bin'}<=o['artifacts'].keys(),'artifact list incomplete')
  for k,h in o['artifacts'].items():require(sha(d/k)==h,'digest '+k)
  require(q['inputs']=={'A':sha('ref/A.bin'),'B':sha(f'ref/B{n}.bin')} and sha(d/'B.bin')==q['inputs']['B'],'input mismatch')
  require(o['ref']==sha(f'ref/R{n}.f64'),'reference hash')
  r.update(identity=PASS,start=o['start'],end=o['end'],rc=o['rc'],postrc=o['postrc'],temperature_start=int(o['before'].split(',')[2]),temperature_end=int(o['after'].split(',')[2]),clock_end=int(o['after'].split(',')[3].split()[0]))
  field='execution';s=(d/'stdout').read_text()
  require(o['rc']==0 and 'Test Complete' in s and 'Cublas Error' not in s and 'Cuda Error' not in s,'exit or API error')
  require(o['dimensions']==[f'M=4096, K=4096, N={n}, SPLIT_K=1'] and o['dimensions'][0] in s,'program shape')
  needed(re.findall(r'MODE (\d+)',s)==['2','0'],'mode readback')
  if kind=='activity':events=activities(d,n)
  raw=table(d/'bf16_triplebm_res.csv')
  require([x['Kernel'] for x in raw]==['cuBLAS','cuBLAS_TC','CompGEMM'] and all([x[k] for k in ('M','K','N','SplitK')]==q['argv'][1:] for x in raw),'CSV shape/duplication')
  r.update(execution=PASS)
  field='output'
  needed(f'INPUT_HOST_DEVICE_MATCH 16777216 {4096*n}' in s and 'DECODE_EXACT 16777216' in s,'input or decode evidence')
  require(o['postrc']==0,'reference checker failure')
  vals={k:bf(d/(k+'.bin'),4096*n) for k in 'PTF'}
  vals['64']=ref(n)
  checks=table(d/'checks.csv')
  require([z['pair'] for z in checks]==['TP','FP','FT','P64','T64','F64'],'pair labels')
  for j,x in enumerate(checks):
   key=x['pair'];m=metrics(vals[key[0]],vals[key[1:]])
   require(all(math.isclose(float(x[k]),v,rel_tol=1e-12,abs_tol=1e-15) for k,v in m.items()),'checker disagreement')
   if j<3:
    title=['CuBLAS TC vs non-TC comparison results','Triple bitmap vs non-TC CuBLAS','Triple bitmap vs TC CuBLAS'][j]
    found=re.search(re.escape(title)+r':\s+Total absolute error: (\S+)\s+Max relative error: (\S+)\s+Average relative error: (\S+)\s+Significant error element count: (\d+)',s)
    needed(found,'missing original error segment')
    require(int(found[4])==m['stock'] and all(math.isfinite(float(found[t])) for t in [1,2,3]),'stock error inconsistency')
    m.update(L1=found[1],avgrel=found[3])
   num.append(dict(id=id,N=n,pair=key,**m))
   require(m['over']==0,'tolerance exceeded')
  if kind=='control':controls=intervention(d,o)
  r.update(output=PASS,A=q['inputs']['A'],B=q['inputs']['B'],F=sha(d/'F.bin'),P=sha(d/'P.bin'),T=sha(d/'T.bin'),FT_stock=num[2]['stock'],FT_maxabs=num[2]['maxabs'],F64_maxabs=num[5]['maxabs'])
  if kind=='timing':
   field='performance'
   p,t,f=[float(x['Duration(ms)']) for x in raw]
   require(all(0<v<math.inf for v in (p,t,f)) and 'Flush buffer size: 67108864' in s,'timing protocol')
   r.update(performance=PASS,P_ms=p,T_ms=t,F_ms=f,ratio=t/f,secondary=p/f)
  r['reason']='all applicable checks passed'
 except (FileNotFoundError,KeyError) as e:r['reason']=str(e)
 except (ValueError,IndexError) as e:r[field]=BAD;r['reason']=str(e)
 return r,num,events,controls
def summarize(rows):
 summary=[]
 for n in plan['trace']:
  g=[r for r in rows if r['performance']==PASS and r['N']==n]
  if len(g)<2:continue
  x=dict(N=n,processes=len(g),branch='Safe' if n%16 else 'Fast',tile=16*((n+15)//16))
  for k in ['ratio','secondary','T_ms','F_ms','P_ms']:
   v=[r[k] for r in g];q,m,z=st.quantiles(v,method='inclusive')
   x.update({k:m,k+'_q1':q,k+'_q3':z,k+'_iqr':z-q})
  x.update(FT_stock=st.median(r['FT_stock'] for r in g),max_F64=max(r['F64_maxabs'] for r in g))
  summary.append(x)
 return summary
def main():
 freeze_check()
 rows=[];num=[];a=[];c=[]
 for id in expected:
  d=P('raw')/id
  if '--partial' in sys.argv and not (d/'observed.json').exists():continue
  r,y,z,w=check(d);rows.append(r);num+=y;a+=z;c+=w
  if r['output']!=PASS:print(id,r['reason'])
 rows.sort(key=lambda r:r.get('start',math.inf))
 save('runs.csv',rows);save('numeric.csv',num);save('kernels.csv',a);save('controls.csv',c)
 save('summary.csv',summarize(rows))
 print(Counter(tuple(r[k] for k in ['kind','identity','execution','output','performance']) for r in rows))
 if '--test' in sys.argv:
  src=P('raw')/next(iter(order))
  require(check(src)[0]['performance']==PASS,'positive control')
  for failure in ['missing','binding','array']:
   with tempfile.TemporaryDirectory() as tmp:
    d=shutil.copytree(src,P(tmp)/src.name)
    if failure=='missing':(d/'stdout').unlink()
    elif failure=='binding':
     o=read(d/'observed.json');o['files'][o['argv'][0]]='0'*64;(d/'observed.json').write_text(json.dumps(o))
    else:
     with open(d/'F.bin','r+b') as fp:fp.write(b'\xc0\x7f')
     o=read(d/'observed.json');o['artifacts']['F.bin']=sha(d/'F.bin');(d/'observed.json').write_text(json.dumps(o))
    result=check(d)[0]
    print(failure,result['identity'],result['output'],result['reason'])
    require(result['performance']!=PASS and (result['identity']==UNK if failure=='missing' else BAD in result.values()),'negative control')
 if '--partial' not in sys.argv:
  require([r['id'] for r in rows if r['kind']=='timing']==list(order),'actual order')
  require(all(x['start']>=y['end']+2 for y,x in zip(rows,rows[1:])),'cooldown')
  require(all(r['output']==PASS and (r['kind']!='timing' or r['performance']==PASS) for r in rows),'incomplete verification')
  print('Full order, time separation, input identity and numerical checks passed.')
if __name__=='__main__':main()
