set -eo pipefail
src=compat/kernel_benchmark/test_mm.cu
python3 - <<'PY'
from pathlib import Path
import re
s=Path("compat/kernel_benchmark/test_mm.cu").read_text()
s=s.replace('    cudaFree(D_BF16TripleBitmap);',Path('insert.inc').read_text()+'    cudaFree(D_BF16TripleBitmap);')
s=re.sub(r'(?m)^([ ]*)cublasGemmEx\(([^;]+)\);',r'\1checkCublasError(cublasGemmEx(\2),__LINE__);',s)
s=re.sub(r'cublasSetMathMode\(handle, (\w+)\);',r'{checkCublasError(cublasSetMathMode(handle, \1),__LINE__); cublasMath_t mode; checkCublasError(cublasGetMathMode(handle,&mode),__LINE__);printf("MODE %d\\n",(int)mode);}',s)
s=re.sub(r'BF16TripleBitmap_MM_API\(([^;]+)\);',r'if(BF16TripleBitmap_MM_API(\1)!=cudaSuccess) return 74;',s)
Path('diagnostic.cu').write_text(s)
PY
diff -u "$src" diagnostic.cu >diag.diff || test $? = 1
set -x
/usr/bin/nvcc -ccbin g++-12 -Icompat/build -Icompat/kernel_benchmark --std=c++14 --use_fast_math -maxrregcount=255 -arch=sm_89 diagnostic.cu -o diagnostic -lcublas -lcusparse -Lcompat/build -lL_API
sha256sum diagnostic
