set -eo pipefail
mkdir -p tools
cd tools
base=https://developer.download.nvidia.com/compute/cuda/redist
curl -fsSL --max-time 25 "$base/redistrib_12.9.1.json" -o versions.json
python3 - <<'PY'
import json
j=json.load(open('versions.json'))['cuda_sanitizer_api']['linux-x86_64']
print(j)
open('path.txt','w').write(j['relative_path'])
open('tool.sha256','w').write(j['sha256']+'  package.tar.xz\n')
PY
curl -fsSL --max-time 120 "$base/$(cat path.txt)" -o package.tar.xz
sha256sum -c tool.sha256
mkdir -p unpack
tar -xf package.tar.xz -C unpack --strip-components=1
find unpack -name compute-sanitizer
