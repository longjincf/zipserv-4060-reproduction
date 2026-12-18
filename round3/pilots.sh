set -eo pipefail
for x in compat-72 staged-72 staged-65 staged-96 single-96 guard-96 guard-72;do
 python3 run.py p-$x "${x#*-}" pilot "${x%-*}" || echo "failed $x"
done
