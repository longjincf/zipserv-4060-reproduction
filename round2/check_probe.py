from verify import *
for d in sorted(P('raw').glob('probe*')):
 q=read(d/'request.json');o=read(d/'observed.json')
 for name,h in o['artifacts'].items():require(sha(d/name)==h,'counter-probe artifact')
 n=q['N']
 require(sha(d/'B.bin')==q['inputs']['B'] and 'DECODE_EXACT 16777216' in (d/'stdout').read_text(),'probe input')
 for k in 'PTF':
  m=metrics(bf(d/(k+'.bin'),n*4096),ref(n))
  require(m['over']==0,'counter probe output')
 print(d.name,'profiler',o['rc'],o['status'],'arrays pass FP64, excluded from timing and trace counts')
