#!/usr/bin/env bash
# Prints what this machine can give to a render: cores, RAM, current load, free disk.
# With BENCH=1 it also renders 2 frames of the 10 s test to time one frame (Cycles, 1280x720, 10 samples).
set -uo pipefail
REPO="$(cd "$(dirname "$0")/.." && pwd)"
echo "host:      $(hostname)"
echo "cpu:       $(lscpu | sed -n 's/^Model name:[[:space:]]*//p') | cores(nproc)=$(nproc)"
echo "ram:       $(free -h | awk '/^Mem:/{print $2" total, "$7" available"}')"
echo "load avg:  $(cut -d' ' -f1-3 /proc/loadavg)  (1/5/15 min; compare with nproc)"
echo "disk free: $(df -h "$REPO" | awk 'NR==2{print $4}') at $REPO"
echo "top cpu users:"; ps -eo pcpu,pmem,comm --sort=-pcpu | head -6
if [ "${BENCH:-0}" = "1" ]; then
  out=$(mktemp -d)
  "$REPO/tools/render.sh" src3d/test3d.py 120 121 "$out" 2>&1 | grep FRAME
  echo "(seconds per frame above; frames in $out)"
fi
