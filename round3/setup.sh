#!/usr/bin/env bash
# Run in a fresh directory with only the round-3 scripts, headers and compatibility diff.
set -eo pipefail
if test -e plan.json || test -e raw || test -e compat; then echo 'Use an empty experiment directory.'; exit 1; fi
(date -Is; nvidia-smi --query-gpu=name,uuid,compute_cap,driver_version,memory.total --format=csv; nvcc --version; g++-12 --version; dpkg-query -W libcublas12; df -h .; grep Profiling /proc/driver/nvidia/params) >env.txt
if [ "$#" -eq 1 ];then
 cp -r "$1"/{compat,compat.log,diagnostic,diagnostic.cu,traced,traced.cu,activity.log,activity.diff,diag.log,diag.diff,reference,upstream.sha256} .
 mkdir ref
 cp "$1"/ref/{A.bin,B65.bin,B72.bin,B96.bin,R65.f64,R72.f64,R96.f64} ref
else
 git clone https://github.com/HPMLL/ZipServ_ASPLOS26 src
 mkdir compat ref
 git -C src archive 15378387cb09634527ab0b20b7abfc9ffd5b62c5 | tar xf - -C compat
 (cd compat; sha256sum -c ../upstream.sha256; git apply ../compat.diff)
 make -B -C compat/build CUDA_PATH=/usr HOST_COMPILER=g++-12 SMS=89 INCLUDES= >compat.log 2>&1
 bash diag.sh >diag.log 2>&1
 bash trace.sh >activity.log 2>&1
 g++-12 -std=c++14 -O3 -ffp-contract=off reference.cpp -o reference
 nvcc -ccbin g++-12 -Icompat/kernel_benchmark --std=c++14 --use_fast_math -arch=sm_89 generate.cu -o generate -lcublas
 ./generate 65 72 96
 # Compute the reference only from input files. No benchmark is launched.
 sed '/ bool pass=true;/,$d' reference.cpp >precompute.cpp
 echo ' return 0;}' >>precompute.cpp
 g++-12 -std=c++14 -O3 -ffp-contract=off precompute.cpp -o precompute
 for n in 65 72 96;do
  mkdir "pre$n"
  cp "ref/B$n.bin" "pre$n/B.bin"
  ./precompute "$n" "pre$n"
 done
fi
bash build.sh staged guard single
bash pad.sh
python3 occupancy.py compat guard staged single pad
bash pilots.sh | tee pilots
