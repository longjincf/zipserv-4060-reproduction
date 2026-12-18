set -eo pipefail
mkdir -p modules
if ! ls modules/*-1.sm_89.cubin >/dev/null 2>&1; then
 (cd modules; cuobjdump -xelf all ../compat/build/libL_API.so)
fi
cp modules/*-1.sm_89.cubin fused.cubin
sed -e 's/< WARM_UP_ITERATION/< 10/g' -e 's/BENCHMARK_ITERATION/30/g' -e '/cudaFree(decoded);/r control.inc' diagnostic.cu >control.cu
diff -u diagnostic.cu control.cu >control.diff || test $? = 1
set -x
/usr/bin/nvcc -ccbin g++-12 -Icompat/build -Icompat/kernel_benchmark --std=c++14 --use_fast_math -maxrregcount=255 -arch=sm_89 control.cu -o control -lcublas -lcusparse -Lcompat/build -lL_API -lcuda
sha256sum control fused.cubin
