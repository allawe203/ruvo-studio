#!/usr/bin/env bash
# Join frame folders from several machines (+ optional audio) into one MP4.
# usage: tools/merge.sh <out.mp4> <fps> <audio.wav|-> <frames_dir> [frames_dir ...]
# Every fNNNN.png from all folders goes into one sequence; it stops if a frame is missing in the middle.
# example: tools/merge.sh test3d.mp4 24 test3d.wav renders/cloud renders/vps
set -euo pipefail
[ $# -ge 4 ] || { sed -n 2,5p "$0"; exit 1; }
OUTMP4="$1"; FPS="$2"; AUDIO="$3"; shift 3
TMP=$(mktemp -d); trap 'rm -rf "$TMP"' EXIT
for d in "$@"; do
  for p in "$d"/f[0-9][0-9][0-9][0-9].png; do [ -e "$p" ] && ln -sf "$(cd "$(dirname "$p")" && pwd)/$(basename "$p")" "$TMP/"; done
done
mapfile -t nums < <(ls "$TMP" | sed -E 's/^f0*([0-9]+)\.png$/\1/' | sort -n)
[ ${#nums[@]} -gt 0 ] || { echo "no frames found"; exit 1; }
first=${nums[0]}; last=${nums[-1]}
missing=$(comm -23 <(seq "$first" "$last" | sort) <(printf '%s\n' "${nums[@]}" | sort) | sort -n | tr '\n' ' ')
if [ -n "$missing" ]; then echo "missing frames: $missing"; [ "${ALLOW_GAPS:-0}" = "1" ] || exit 1; fi
echo "frames $first..$last (${#nums[@]}) at $FPS fps"
args=(-y -loglevel error -framerate "$FPS" -start_number "$first" -i "$TMP/f%04d.png")
[ "$AUDIO" != "-" ] && args+=(-i "$AUDIO")
args+=(-c:v libx264 -preset slow -crf 18 -pix_fmt yuv420p -movflags +faststart)
[ "$AUDIO" != "-" ] && args+=(-c:a aac -b:a 192k -shortest)
ffmpeg "${args[@]}" "$OUTMP4"
echo "wrote $OUTMP4"
