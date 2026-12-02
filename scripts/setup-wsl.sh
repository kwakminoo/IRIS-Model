#!/usr/bin/env bash
set -euo pipefail
export PATH="$HOME/.local/bin:$PATH"
cd "$(dirname "$0")/.."
storage="${IRIS_TRAINING_HOME:-$HOME/.iris-light/training}"
export UV_CACHE_DIR="$storage/uv-cache"
export HF_HOME="$storage/huggingface"
envdir="$storage/iris-mk0-b1-venv"
mkdir -p "$HF_HOME" reports/iris-mk0/preparation
if [ ! -f "$envdir/pyvenv.cfg" ]; then uv venv --python 3.12 "$envdir"; fi
if [ -f requirements-wsl.lock.txt ]; then
  uv pip install --python "$envdir/bin/python" -r requirements-wsl.lock.txt
else
  uv pip install --python "$envdir/bin/python" unsloth jsonschema pytest
fi
uv pip check --python "$envdir/bin/python"
uv pip freeze --python "$envdir/bin/python" > requirements-wsl.lock.txt
"$envdir/bin/python" -c 'import sys, importlib.metadata as m; print(sys.version); print({n:m.version(n) for n in ["torch","transformers","unsloth","trl","peft","triton","bitsandbytes","jsonschema"]})'
