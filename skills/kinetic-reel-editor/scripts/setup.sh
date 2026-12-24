#!/usr/bin/env bash
# One-time setup. Safe to run again. Works on Linux, macOS and Windows (Git Bash).
set -e
cd "$(dirname "$0")/.."
command -v ffmpeg >/dev/null || { echo "ffmpeg is missing. Install it (apt install ffmpeg / brew install ffmpeg / winget install ffmpeg)"; exit 1; }
python3 -c "" 2>/dev/null || { python -c "import sys; sys.exit(sys.version_info < (3, 9))" 2>/dev/null || { echo "Python 3.9 or newer is missing. Install it from python.org"; exit 1; }; python3() { python "$@"; }; echo "note: this computer has no python3 command, so type python instead"; }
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
