set -eo pipefail
# Supply an existing clean first-round build directory as the sole argument.
cp -r "$1/compat" "$1/compat.log" "$1/compat.diff" "$1/upstream.sha256" .
bash prepare.sh >prepare.log 2>&1
g++-12 -std=c++14 -O3 -ffp-contract=off reference.cpp -o reference
python3 run.py pilot65 65 pilot
python3 run.py pilot128 128 activity
(date -Is; nvidia-smi --query-gpu=name,uuid,compute_cap,driver_version,memory.total --format=csv; nvcc --version; g++-12 --version; dpkg-query -W libcublas12; df -h .; grep Profiling /proc/driver/nvidia/params) >env.txt
