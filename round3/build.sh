set -eo pipefail
for v in "$@";do
 mkdir "$v"
 cp -r compat/csrc "$v/"
 cp -r compat/build "$v/"
 python3 patch.py "$v"
 diff -ruN compat/csrc "$v/csrc" >"$v.diff" || test $? = 1
 make -B -C "$v/build" CUDA_PATH=/usr HOST_COMPILER=g++-12 SMS=89 INCLUDES= >"$v.log" 2>&1
 sha256sum "$v/build/libL_API.so"
 grep -A2 'Function properties for .*R3' "$v.log"
done
