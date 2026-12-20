#!/usr/bin/env bash
# Upload finished frames to the repo so the merging machine can pull them (branch renders-<name>, frames only).
# usage: tools/push_frames.sh <frames_dir> <name>      e.g. tools/push_frames.sh renders/vps vps
set -euo pipefail
REPO="$(cd "$(dirname "$0")/.." && pwd)"; DIR="$(cd "$1" && pwd)"; NAME="$2"; BR="renders-$NAME"
WT="$REPO/.wt-$NAME"
cd "$REPO"
if [ ! -d "$WT" ]; then
  if git ls-remote --exit-code --heads origin "$BR" >/dev/null 2>&1; then
    git fetch --depth 1 origin "$BR" && git worktree add "$WT" "origin/$BR" && git -C "$WT" checkout -B "$BR"
  else
    git worktree add --detach "$WT" && git -C "$WT" checkout --orphan "$BR" && git -C "$WT" rm -rfq . || true
  fi
fi
mkdir -p "$WT/frames"
cp -n "$DIR"/f[0-9][0-9][0-9][0-9].jpg "$WT/frames/" 2>/dev/null || true
cd "$WT"; git add frames
git -c user.name="ruvo-render-$NAME" -c user.email="render@ruvo.local" commit -qm "frames from $NAME: $(ls frames | wc -l) total" || { echo "nothing new"; exit 0; }
git push -q origin "$BR" && echo "pushed $(ls frames | wc -l) frames to $BR"
