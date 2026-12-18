import numpy as np
def numbers(d,n):
 def read(name,size):
  b=np.fromfile(d/(name+'.bin'),dtype='<u2')
  assert len(b)==size
  return (b.astype('<u4')<<16).view('<f4').astype('float64')
 m=k=4096
 a=read('A',m*k).reshape(m,k)
 b=read('B',n*k).reshape(n,k)
 decoded=np.fromfile(d/'decoded.bin',dtype='<u2')
 original=np.fromfile(d/'A.bin',dtype='<u2')
 assert decoded.shape==original.shape
 mismatch=int(np.count_nonzero(decoded!=original))
 v={i:read(i,m*n) for i in 'PTF'}
 idx=np.arange(256)*65537%(m*n)
 ref=np.sum(a[idx%m]*b[idx//m],axis=1,dtype=np.float64)
 rows=[]
 def compare(pair,x,y):
  err=np.abs(x-y)
  den=np.abs(y)
  valid=np.isfinite(x)&np.isfinite(y)
  nz=valid&(den>0)
  rel=np.divide(err,den,out=np.zeros_like(err),where=nz)
  j=int(rel.argmax())
  rows.append(dict(N=n,pair=pair,count=len(x),nan=int((np.isnan(x)|np.isnan(y)).sum()),inf=int((np.isinf(x)|np.isinf(y)).sum()),zero=int((den==0).sum()),near=int((den<2e-5).sum()),max_abs=float(err.max()),sum_abs=float(err.sum()),max_rel=float(rel.max()),ref_at_maxrel=float(y[j]),abs_at_maxrel=float(err[j]),stock_count=int(((rel>1e-4)|((den==0)&(x!=0))).sum()),over=int((err>2e-5+.01*den).sum()),bits_wrong=mismatch,bits_total=len(original)))
 for i,j in ['TP','FP','FT']:compare(i+j,v[i],v[j])
 for i in 'PTF':compare(i+'64',v[i][idx],ref)
 return rows
