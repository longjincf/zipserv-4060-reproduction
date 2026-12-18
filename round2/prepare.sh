set -eo pipefail
mkdir ref
bash diag.sh >diag.log 2>&1
bash trace.sh >activity.log 2>&1
nvcc -ccbin g++-12 -Icompat/kernel_benchmark --std=c++14 --use_fast_math -arch=sm_89 generate.cu -o generate -lcublas
./generate 64 65 72 80 81 88 96 97 104 112 113 120 128
sha256sum ref/*.bin
