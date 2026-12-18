from pathlib import Path as P
import subprocess,collections,json,csv
from verify import sha,save
def inspect(n):
 d=P('raw')/('a'+str(n))
 obs=json.loads((d/'observed.json').read_text())
 for k in ['stderr','stdout','request.json']:assert sha(d/k)==obs['artifacts'][k]
 err=(d/'stderr').read_text().splitlines()
 entries=sorted([x.split(',',8) for x in err if x.startswith('GPU,')],key=lambda x:int(x[2]))
 print(n,'kernel records',len(entries),'lost counters',[x for x in err if x.startswith('DROPPED')])
 assert obs['rc']==0 and 'DROPPED,0' in err
 assert all(x[1]=='0' and 0<int(x[2])<int(x[3]) for x in entries)
 names={x[-1] for x in entries}
 demangled=dict(zip(names,subprocess.check_output(['c++filt',*names],text=True).splitlines()))
 counts=collections.Counter((demangled[x[8]],x[5],x[6],x[7]) for x in entries)
 print(counts.most_common(10))
 return [dict(N=n,kernel=k,gridX=g,gridY=h,dynamic_bytes=s,count=c) for (k,g,h,s),c in counts.items()]
if __name__=='__main__':save('trace-kernels',inspect(16)+inspect(128))
