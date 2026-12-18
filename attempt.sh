#!/bin/bash
set -eo pipefail
base=$PWD
if [ ! -d upstream ]; then
 git clone https://github.com/HPMLL/ZipServ_ASPLOS26 src
 git -C src archive 15378387cb09634527ab0b20b7abfc9ffd5b62c5 > src.tar
 mkdir upstream && tar xf src.tar -C upstream
fi
cd upstream
source ./Init.sh
export LD_LIBRARY_PATH=/usr/lib/x86_64-linux-gnu CPLUS_INCLUDE_PATH=/usr/include CONDA_PREFIX=/usr
opts=(CUDA_PATH=/usr HOST_COMPILER=g++-12 SMS=89)
make -C build "${opts[@]}" INCLUDES=-I/usr/include
cd kernel_benchmark
source ./test_env
export LD_LIBRARY_PATH="$MY_PATH/build:/usr/lib/x86_64-linux-gnu" CPLUS_INCLUDE_PATH=/usr/include
echo "$LInfer_HOME $MY_PATH $LD_LIBRARY_PATH $CPLUS_INCLUDE_PATH"
make test_mm "${opts[@]}" INCLUDES="-I/usr/include -I$MY_PATH/build"
ldd ./test_mm
sha256sum ./test_mm ../build/libL_API.so
