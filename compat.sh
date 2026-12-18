set -eo pipefail
cp -r upstream compat
cd compat
for f in csrc/L_API.cu kernel_benchmark/{utils.h,test_mm.cu}; do
sed -i -E 's/__bfloat16_as_ushort\(([^)]+)\)/static_cast<__nv_bfloat16_raw>(\1).x/g;s/__ushort_as_bfloat16\(([^)]+)\)/__nv_bfloat16(__nv_bfloat16_raw{\1})/g' "$f"
done
cd ..
diff -ru upstream compat >compat.diff || test $? = 1
sed 's/^cd upstream$/cd compat/;s@/upstream/build@/compat/build@g' build.sh | bash
