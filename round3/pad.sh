set -eo pipefail
mkdir pad
cp -r staged/{csrc,build} pad/
sed -i -E 's/const int bytes = max\((.*)\);/const int bytes = max(44480, max(\1));/' pad/csrc/L_API.cu
diff -ruN compat/csrc pad/csrc >pad.diff || test $? = 1
make -B -C pad/build CUDA_PATH=/usr HOST_COMPILER=g++-12 SMS=89 INCLUDES= >pad.log 2>&1
sha256sum pad/build/libL_API.so
