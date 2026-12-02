#!/usr/bin/env bash
set -euo pipefail
export PATH="$HOME/.local/bin:$PATH"
cd "$(dirname "$0")/.."
export UV_CACHE_DIR="$HOME/.iris-light/training/uv-cache"
export HF_HOME="$HOME/.iris-light/training/huggingface"
envdir="$HOME/.iris-light/training/iris-mk0-b1-venv"
mkdir -p "$HF_HOME" reports/iris-mk0/preparation
if [ ! -f "$envdir/pyvenv.cfg" ]; then uv venv --python 3.12 "$envdir"; fi
uv pip install --python "$envdir/bin/python" unsloth jsonschema pytest
uv pip check --python "$envdir/bin/python"
uv pip freeze --python "$envdir/bin/python" > requirements-wsl.lock.txt
"$envdir/bin/python" -c 'import sys, importlib.metadata as m; print(sys.version); print({n:m.version(n) for n in ["torch","transformers","unsloth","trl","peft","triton","bitsandbytes","jsonschema"]})'
