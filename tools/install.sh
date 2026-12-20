#!/usr/bin/env bash
# Sets up everything a machine needs to render Ruvo scenes: a Python 3.13 venv with bpy (= Blender as a module)
# Usage: tools/install.sh            (run from anywhere; no root needed for this part)
set -euo pipefail
REPO="$(cd "$(dirname "$0")/.." && pwd)"
BPY_VERSION="5.3.1"          # the exact Blender build the assets were made and tested with
cd "$REPO"

# 1) system libraries bpy needs on a headless Linux box + ffmpeg (needs root, so only checked here)
missing=()
for lib in libXrender.so.1 libXxf86vm.so.1 libXfixes.so.3 libXi.so.6 libxkbcommon.so.0 libSM.so.6 libGL.so.1 libEGL.so.1; do
  ldconfig -p | grep -q "$lib" || missing+=("$lib")
done
command -v ffmpeg >/dev/null || missing+=("ffmpeg")
if [ ${#missing[@]} -gt 0 ]; then
  echo "Missing system packages: ${missing[*]}"
  echo "Install them once as root (Debian/Ubuntu):"
  echo "  sudo apt-get update && sudo apt-get install -y libxrender1 libxxf86vm1 libxfixes3 libxi6 libxkbcommon0 libsm6 libgl1 libegl1 ffmpeg"
  [ "${IGNORE_MISSING:-0}" = "1" ] || exit 1
fi

# 2) uv (fetches Python 3.13 itself, even if the system has an older Python)
if ! command -v uv >/dev/null; then
  curl -LsSf https://astral.sh/uv/install.sh | sh
  export PATH="$HOME/.local/bin:$PATH"
fi

# 3) venv + bpy (the wheel is ~430 MB)
[ -d .venv ] || uv venv -p 3.13 .venv
uv pip install --python .venv/bin/python "bpy==${BPY_VERSION}" numpy soundfile pillow skia-python
.venv/bin/python -c "import bpy; print('bpy', bpy.app.version_string, 'OK')"

# 4) optional: voice models for the sound scripts (kokoro, ~350 MB). Only needed where audio is built.
if [ "${WITH_TTS:-0}" = "1" ]; then
  uv pip install --python .venv/bin/python kokoro-onnx
  mkdir -p tts
  base=https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0
  [ -f tts/kokoro-v1.0.onnx ] || curl -L -o tts/kokoro-v1.0.onnx "$base/kokoro-v1.0.onnx"
  [ -f tts/voices-v1.0.bin ]  || curl -L -o tts/voices-v1.0.bin  "$base/voices-v1.0.bin"
fi
echo "Ready. Next: tools/check_machine.sh"
