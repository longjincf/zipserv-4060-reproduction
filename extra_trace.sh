set -e
bash trace.sh >activity.log 2>&1
for n in 16 128; do
 python3 supplement.py a$n "$n" activity || echo "failed a$n"
done
