import csv,sqlite3
from verify import P,get,sha,plan
from trace_check import inspect
def rows(name):return list(csv.DictReader(open(name+'.csv')))
for k,h in plan['binding'].items():assert sha(P(k))==h
for d in P('raw').iterdir():
 if not d.is_dir():continue
 q=get(d/'request.json')
 for x,h in q['files'].items():
  path=P(x).relative_to(P(q['cwd']).parents[1]) if x.startswith(str(P(q['cwd']).parents[1])+'/') else None
  if path:assert sha(path)==h
for n in [16,128]:
 d=P('raw')/f'a{n}'
 groups=inspect(n)
 assert [r['count'] for r in groups]==[2100]*3
 assert 'BF16TripleBitmap_MM_Kernel_Fast' in groups[2]['kernel']
 assert len(set(x.split(',')[4] for x in (d/'stderr').read_text().splitlines() if x.startswith('GPU,')))==6300
 db=sqlite3.connect(f'file:converted/t{n}.sqlite?mode=ro',uri=True)
 print(n,'Nsight activity tables',list(db.execute("select name from sqlite_master where name like 'CUPTI_ACTIVITY%'")))
for n in plan['diag']:
 d=P('raw')/f'd{n}'
 assert sha(d/'A.bin')==sha(d/'decoded.bin')
 assert 'MODE 2' in (d/'stdout').read_text() and 'MODE 0' in (d/'stdout').read_text()
for r in rows('numeric'):
 if r['pair'] in ['TP','FP','FT']:
  a=next(x for x in rows('runs') if x['id']=='d'+r['N'])
  assert a[r['pair']+'_count']==r['stock_count']
for a,b in zip(rows('full'),rows('worst'),strict=True):
 assert all(v==b[k] for k,v in a.items())
assert sum(int(r['elements']) for r in rows('full'))==6193152
print('Archived binaries, CUPTI mapping, A bits, printed counts and full reference tables checked')
