#!/usr/bin/env bash
# Render a frame range of a scene to numbered PNGs (fNNNN.png). Same result on any Linux box with bpy 5.3.1.
# usage: tools/render.sh <scene_script> <start_frame> <end_frame> <out_dir> [width height samples]
#   end_frame is INCLUSIVE. Frames already in out_dir are skipped, so a stopped render can simply be re-run.
# env:   RUVO_THREADS=N  cap CPU threads (leave cores for other services)   NICE=10  CPU priority (0..19)
#        ENGINE=CYCLES (default) or BLENDER_EEVEE                            PYTHON=path to a python with bpy
# example: RUVO_THREADS=6 tools/render.sh src3d/test3d.py 120 239 renders/test3d
set -euo pipefail
REPO="$(cd "$(dirname "$0")/.." && pwd)"
[ $# -ge 4 ] || { sed -n 2,8p "$0"; exit 1; }
SCENE="$1"; START="$2"; END="$3"; OUT="$4"; shift 4
[ -f "$SCENE" ] || SCENE="$REPO/$SCENE"
PY="${PYTHON:-$REPO/.venv/bin/python}"
mkdir -p "$OUT"; OUT="$(cd "$OUT" && pwd)"
LOG="$OUT/render_${START}_${END}_$(hostname).log"
EXT=png; [ "${RUVO_JPEG:-0}" = "1" ] && EXT=jpg      # RUVO_JPEG=1: smaller frames for upload (tools/push_frames.sh)
# find runs of missing frames and render each run (the scene script takes an exclusive end)
f=$START
while [ "$f" -le "$END" ]; do
  if [ -s "$(printf "%s/f%04d.$EXT" "$OUT" "$f")" ]; then f=$((f+1)); continue; fi
  s=$f
  while [ "$f" -le "$END" ] && [ ! -s "$(printf "%s/f%04d.$EXT" "$OUT" "$f")" ]; do f=$((f+1)); done
  echo "[$(date -u +%H:%M:%S)] rendering $s..$((f-1)) -> $OUT" | tee -a "$LOG"
  nice -n "${NICE:-10}" "$PY" "$REPO/tools/run_scene.py" "$SCENE" "$OUT" "$s" "$f" "$@" 2>&1 \
    | grep --line-buffered -E "^FRAME|Error|Traceback|error" | grep --line-buffered -v CUEW | tee -a "$LOG"
done
n=$(seq "$START" "$END" | while read i; do [ -s "$(printf "%s/f%04d.$EXT" "$OUT" "$i")" ] && echo; done | wc -l)
echo "[$(date -u +%H:%M:%S)] done: $n of $((END-START+1)) frames present in $OUT" | tee -a "$LOG"
