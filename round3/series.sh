set -eo pipefail
python3 freeze.py
sha256sum plan.json >freeze.sha256
python3 run.py timing |tee sequence
python3 run.py activity |tee activities
