#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
if (( $# > 1 )) || [[ $# == 1 && $1 != --full ]]; then
  echo "Usage: bash scripts/verify.sh [--full]" >&2
  exit 2
fi
py=${PYTHON:-python3}
if ! command -v "$py" >/dev/null; then py=python; fi
"$py" - <<'PYTHON'
from pathlib import Path
import subprocess

def require(ok, message):
    if not ok:
        raise SystemExit(message)

for doc in ['README.md', 'CHANGELOG.md']:
    require(Path(doc).read_text(encoding="utf-8").strip(), f"Empty {doc}")
revision = subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], text=True).strip()
print("Revision", revision)
files = subprocess.check_output(["git", "ls-files", "-z", "*.py", "*.pyw"]).decode().split("\0")
sources = [Path(f) for f in files if f and ("/" not in f or f.split("/")[0] in [])]
require(sources, "No tracked Python sources found")
for path in sources:
    compile(path.read_bytes(), str(path), "exec")
print("Syntax checked", len(sources), "files")
PYTHON
for file in static/*.js; do node --check "$file"; done
if [[ ${1:-} == --full ]]; then
  "$py" -m unittest tests
  node quantities.test.cjs
fi
