#!/usr/bin/env bash
# Sophon-Realtime-4B-Flash on RTX 16 GB (fp8 thinker). Run inside WSL Ubuntu.
# First start: ~10–15 min (kernel compile). Later: ~5–8 min.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
FLASH="${HOME}/voice-labs/sophon-realtime/flash"
cd "$FLASH"

# 16 GB gaming GPU settings (InferenceKey-validated pattern)
export SOPHON_THINKER_QUANTIZATION=fp8
export SOPHON_STAGE_GPU_MEMORY=0.44,0.30,0.075
export SOPHON_THINKER_MAX_MODEL_LEN=4096
export SOPHON_MAX_SESSIONS=2
export GPU="${GPU:-0}"
export PORT="${PORT:-8000}"
export MPS="${MPS:-1}"

if [[ ! -f model/thinker/config.json ]]; then
  echo "Missing weights at $FLASH/model — run: hf download adventists-ai/Sophon-Realtime-4B-Flash --local-dir ./model"
  exit 1
fi

echo "Starting Sophon-4B-Flash (fp8 / 16GB) on port $PORT ..."
bash start.sh
