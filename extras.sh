set -e
bash diag.sh >diag.log 2>&1
for n in 8 16 32 64 128 256; do
 python3 run.py d$n "$n" diag || echo "failed d$n"
done
for n in 16 128; do
 python3 run.py t$n "$n" trace || echo "failed t$n"
done
