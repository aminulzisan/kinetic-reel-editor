#!/usr/bin/env bash
# One-time setup. Safe to run again. Works on Linux and macOS.
set -e
cd "$(dirname "$0")/.."
command -v ffmpeg >/dev/null || { echo "ffmpeg is missing. Install it (apt install ffmpeg / brew install ffmpeg)"; exit 1; }
PIP="python3 -m pip install -q"; python3 -m pip install --help 2>/dev/null | grep -q break-system-packages && PIP="$PIP --break-system-packages"
need=""; for m in numpy:numpy scipy:scipy cv2:opencv-python-headless PIL:pillow onnxruntime:onnxruntime sherpa_onnx:sherpa-onnx soundfile:soundfile playwright:playwright; do
  python3 -c "import ${m%%:*}" 2>/dev/null || need="$need ${m##*:}"; done
[ -n "$need" ] && $PIP $need 2>&1 | grep -v WARNING || true
python3 - <<'P' || python3 -m playwright install chromium
from playwright.sync_api import sync_playwright as S
with S() as p: p.chromium.launch().close()
P
python3 - <<'P'
import sys; sys.path.insert(0, "scripts")
from common import fetch
import matte; matte.ready(); print("ready")
P
