set -eo pipefail
# Private local installation, no change to system CUDA.
sed -e 's/< WARM_UP_ITERATION/< 1/g' -e 's/BENCHMARK_ITERATION/1/g' diagnostic.cu >probe.cu
diff -u diagnostic.cu probe.cu >probe.diff || test $? = 1
/usr/bin/nvcc -ccbin g++-12 -Icompat/build -Icompat/kernel_benchmark --std=c++14 --use_fast_math -maxrregcount=255 -arch=sm_89 probe.cu -o probe -lcublas -lcusparse -Lcompat/build -lL_API >probe.log 2>&1
bash get-tool.sh
python3 san.py staged-96-memcheck compat-72-memcheck staged-72-memcheck compat-96-memcheck guard-72-memcheck guard-96-memcheck single-96-memcheck staged-65-memcheck |tee san-status
python3 san.py staged-96-racecheck staged-65-racecheck single-96-racecheck |tee race-status
