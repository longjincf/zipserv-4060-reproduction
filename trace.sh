set -eo pipefail
{
 echo '#include "activity.h"'
 sed '/int main(int argc, char\*\* argv)/,/Debug level:/s/    int M_GLOBAL = atoi(argv\[1\]);/    start_trace(); int M_GLOBAL = atoi(argv[1]);/; /int size=M_GLOBAL\*N_GLOBAL;/i\    end_trace();
 ' diagnostic.cu
} > traced.cu
grep 'start_trace(); int' traced.cu
diff -u diagnostic.cu traced.cu >activity.diff || test $? = 1
set -x
/usr/bin/nvcc -ccbin g++-12 -Icompat/build -Icompat/kernel_benchmark --std=c++14 --use_fast_math -maxrregcount=255 -arch=sm_89 traced.cu -o traced -lcublas -lcusparse -lcupti -Lcompat/build -lL_API
sha256sum traced activity.h
