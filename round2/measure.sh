set -eo pipefail
python3 freeze.py
sha256sum plan.json >freeze.sha256
python3 run.py series |tee sequence
python3 run.py activities |tee activities
