#!/usr/bin/env bash
# One-time setup for a fresh workspace: Python packages + offline English voice model.
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
pip install --break-system-packages -q kokoro-onnx soundfile cairocffi 2>&1 | grep -v WARNING || true
MODELS="${MODELS_DIR:-$HOME/.cache/mdsgtavi-models}"
mkdir -p "$MODELS"
REL=https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0
[ -s "$MODELS/kokoro.onnx" ] || curl -sSL -o "$MODELS/kokoro.onnx" "$REL/kokoro-v1.0.int8.onnx"
[ -s "$MODELS/voices.bin" ]  || curl -sSL -o "$MODELS/voices.bin"  "$REL/voices-v1.0.bin"
command -v ffmpeg >/dev/null || { echo "ffmpeg missing"; exit 1; }
echo "setup ok: models in $MODELS"
