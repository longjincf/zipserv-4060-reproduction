"""Emit standalone variants without editing the baseline source."""
from pathlib import Path as P
import re,sys
variant=sys.argv[1]
assert variant in ('guard','staged','single')
src=P(variant)/'csrc'
k=(src/'L_Kernel.cuh').read_text()
api=(src/'L_API.cu').read_text()
def kernel(name):
 i=k.rindex('template',0,k.index('__global__ void BF16TripleBitmap_MM_Kernel_'+name))
 return k[i:k.index('\n}',i)+2]
def once(s,a,b):
 assert s.count(a)==1,(s.count(a),a)
 return s.replace(a,b)
def generate(safe):
 # Guard-only control uses the original Safe80/Fast96 machine-level algorithm.
 body=kernel('Safe' if safe and variant=='guard' else 'Fast')
 name='R3Safe80' if safe else 'R3Fast96'
 body=re.sub('BF16TripleBitmap_MM_Kernel_(Safe|Fast)',name,body)
 # The upstream last two offset prefetches are never consumed. Keep
 # offset reads within [0,NumIter], including the final sentinel.
 body=body.replace('[(tile_id_k+2)*2','[min(tile_id_k+2,NumIter)*2').replace('[(tile_id_k+3)*2','[min(tile_id_k+3,NumIter)*2')
 if variant=='guard':return body
 body=body.replace('__global__ void','__global__ void __launch_bounds__(128,3)')
 if safe:
  body=body.replace('CopyTileFromGlobalToShared_X_64_BF16<TilingConfig::TILE_N2, TilingConfig>(', 'R3Copy80(')
  body=once(body,'smem_B, BTileGlobalPTR, K_Global);','smem_B, BTileGlobalPTR, K_Global, N_Global);')
  body=once(body,'smem_write_B_PTR, BTileGlobalPTR, K_Global, GlobalCopy);','smem_write_B_PTR, BTileGlobalPTR, K_Global, N_Global, GlobalCopy);')
  body=once(body,'i < TilingConfig::TILE_N2;', 'i < N_Global;')
 else:
  if variant=='staged':
   body=once(body,'smem_B + (TILE_K * TilingConfig::TILE_N * 2)','smem_B + 3*96*32')
   body=re.sub(r' = smem_B \+ \(\(tile_id_k \+ 1\).*?;', ' = smem_B + (1+((tile_id_k+1)&1))*96*32;',body)
   body=re.sub(r' = smem_B \+ \(\(tile_id_k\).*?;', ' = smem_B + (1+(tile_id_k&1))*96*32;',body)
   body=once(body,'CopyTileFromGlobalToShared_X_64_BF16<TilingConfig::TILE_N2, TilingConfig>(\n        smem_B, BTileGlobalPTR, K_Global);','R3Half(smem_B,BTileGlobalPTR,K_Global);\n    R3Half(smem_B+96*32,BTileGlobalPTR+32,K_Global);')
   body=once(body,'CopyTileFromGlobalToShared_X_64_BF16<TilingConfig::TILE_N2, TilingConfig>(\n            smem_write_B_PTR, BTileGlobalPTR, K_Global, GlobalCopy);','if(GlobalCopy) R3Half(smem_write_B_PTR,BTileGlobalPTR+32,K_Global);')
   body=body.replace('LoadNextSlice<TilingConfig>', 'R3Slice<TilingConfig>')
   body=once(body,'smem_read_B_PTR, warp_start_row, warp_start_col, 1);','smem_B, warp_start_row, warp_start_col, 1);\n        __syncthreads();\n        R3Half(smem_B,BTileGlobalPTR,K_Global,GlobalCopy);\n        cp_async_group_commit();')
   body=once(body,'smem_write_B_PTR, warp_start_row, warp_start_col, 0);','smem_B, warp_start_row, warp_start_col, 0);')
  else:
   # Single-buffer compressed sign and mantissa. Refill only after slice 3.
   for op in ('write','read'):
    body=re.sub('smem_'+op+'_SignMantissa = smem_SignMantissa .*?;', 'smem_'+op+'_SignMantissa = smem_SignMantissa;',body)
   start=body.index('        CopyCompressedDataToShared<TilingConfig>(')
   end=body.index('cp_async_group_commit();',start)+len('cp_async_group_commit();')
   copy=body[start:end]
   body=body[:start]+body[end:]
   body=once(body,'// 6. Compute tile 2','__syncthreads();\n'+copy+'\n        // 6. Compute tile 2')
 return body
addition=('#include "helpers.cuh"\n' if variant!='guard' else '')+generate(True)+'\n'+generate(False)+'\n'
(src/'R3.cuh').write_text(addition)
if variant!='guard':(src/'helpers.cuh').write_text(P('helpers.cuh').read_text())
api=once(api,'#include "./L_Kernel.cuh"','#include "./L_Kernel.cuh"\n#include "R3.cuh"')
new=''
for i,name,cond in [(5,'R3Safe80','N_Global > 64 && N_Global < 80'),(6,'R3Fast96','N_Global == 96')]:
 b=2*64*16*i
 sign='2*max_high_freq_count'
 if i==6 and variant=='staged':b=3*96*32
 if i==6 and variant=='single':sign='max_high_freq_count'
 new+=f'''
    if (M_Global==4096 && K_Global==4096 && Split_K==1 && {cond}) {{
        using C = TilingConfigBF16TripleBitmap<4,1,{i}>;
        const int bytes = max({sign} + 4*max_full_count + {2*b} + 3072, {68*i*16*4});
        auto status = cudaFuncSetAttribute({name}<C>, cudaFuncAttributeMaxDynamicSharedMemorySize,bytes);
        if(status!=cudaSuccess)return status;
        {name}<C><<<dim3(1,64),128,bytes,stream>>>(
            SignMantissa,CompressedFull,Bitmap1,Bitmap2,Bitmap3,TileOffsets_Median,TileOffsets_Global,
            max_high_freq_count,max_full_count,start_exp,B,OutputPTR,M_Global,N_Global,K_Global,Split_K);
        return cudaGetLastError();
    }}
'''
api=once(api,'    if (N_Global <= 8) {',new+'    if (N_Global <= 8) {')
(src/'L_API.cu').write_text(api)
