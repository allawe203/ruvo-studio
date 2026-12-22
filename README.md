# Ruvo Studio

ملفات قناة الكرتون **Ruvo**: مكتبة الأصول ثلاثية الأبعاد (Blender)، سكربتات المشاهد، وأدوات رندر توزّع الإطارات بين أكثر من جهاز ثم تجمعها في فيديو واحد.

## What's here

| path | what |
|---|---|
| `assets/*.blend` | the fixed asset library: `ruvo.blend` (Ruvo + rig), `cast.blend`, `bus.blend`, `street_set.blend`. See `assets/README.md`. |
| `src3d/ruvo3d.py` | builders for every shape, poses, camera, `render_setup` |
| `src3d/ruvo_lib.py` | appends the library into a scene (never rebuilds shapes) |
| `src3d/build_assets.py` | rebuilds `assets/*.blend` after a design change |
| `src3d/test3d.py` | the 10 s 3D test scene (24 fps, frames 0..239) |
| `src3d/test3d_sfx.py` | its sound (no instruments; needs `src/sfx.py` + voice models) |
| `src/rig.py`, `src/poses.py`, `src/sfx.py` | shared helpers the 3D scripts import (run-cycle splines, sound synthesis) |
| `src3d/stills3d.py`, `banner3d.py`, `banner_text.py` | profile picture, model sheet, banner |
| `docs/style-guide.md`, `docs/script.md` | style rules and the episode 1 script |
| `tools/` | install, machine check, render, split, merge |

## Blender version

Everything was built and tested with **Blender 5.3.1 as a Python module: `bpy==5.3.1` from PyPI, Python 3.13** (Linux wheel `manylinux_2_28_x86_64`, ~430 MB).
Use exactly this version on every machine that renders part of a video, so all frames match.
Render engine: **Cycles on CPU**, 1280x720, 10 samples + OpenImageDenoise (about 16 s per frame on a 4-core cloud box).

## Install (any Linux x86_64)

```bash
# once, as root: system libraries bpy needs + ffmpeg
sudo apt-get update && sudo apt-get install -y libxrender1 libxxf86vm1 libxfixes3 libxi6 libxkbcommon0 libsm6 libgl1 libegl1 ffmpeg git

git clone https://github.com/allawe203/ruvo-studio.git && cd ruvo-studio
tools/install.sh                 # uv + Python 3.13 venv in .venv + bpy==5.3.1 (no root)
WITH_TTS=1 tools/install.sh      # optional: voice models, only where the audio is built
```

## Render a share of the frames

```bash
tools/check_machine.sh                       # cores, RAM, load, disk
BENCH=1 tools/check_machine.sh               # + times 2 frames, to compare machine speed

python3 tools/split.py 0 239 cloud=4 vps=8   # split frames by speed (or core count)

# render frames 80..239 (end is inclusive) into renders/vps
RUVO_THREADS=6 NICE=10 tools/render.sh src3d/test3d.py 80 239 renders/vps
```

- `RUVO_THREADS` caps CPU threads so other services on the machine keep some cores. Default: all cores.
- `NICE` lowers CPU priority (default 10). Frames already rendered are skipped, so a stopped render just restarts.
- Optional 3 more args: `width height samples` (default 1280 720 10).
- Long renders: run inside `tmux` or with `nohup ... &` so they survive a disconnect.

## Merge

Copy every machine's frames to one place (or keep separate folders), then:

```bash
.venv/bin/python src3d/test3d_sfx.py test3d.wav          # build the sound (needs WITH_TTS=1 install)
tools/merge.sh test3d.mp4 24 test3d.wav renders/cloud renders/vps
```

`merge.sh` stops if a frame is missing in the middle and prints which ones.
Use `-` instead of a wav for a silent video.

### Shared queue with work stealing (all machines busy until the end)

`tools/render_queue.py <name> <up:FRAME|down:FRAME> <out_dir> [W H SAMPLES] [--push]`
claims 30-frame chunks on the `claims` branch (a push lands only if nobody pushed in between, so no chunk is
rendered twice), renders them, and when its own direction runs out takes any chunk still free anywhere.
- laptop: `$env:RUVO_JPEG="1"; $env:RUVO_THREADS="8"; .venv\Scripts\python.exe tools\render_queue.py laptop up:0 renders\laptop --push`
- vps:    `RUVO_JPEG=1 RUVO_THREADS=3 NICE=10 .venv/bin/python tools/render_queue.py vps up:1860 renders/vps --push`
- cloud:  `RUVO_JPEG=1 python tools/render_queue.py cloud down:5932 <out_dir>`

### Render presets (measured Dec 22 on the 4-core cloud CPU, 10 s test scene)

| preset | engine | size | samples | s/frame | look |
|---|---|---|---|---|---|
| standard (ep01) | Cycles + OIDN denoise | 1280x720 -> 1080p | 10 | ~26 | reference |
| **fast** | Cycles + OIDN denoise | 960x540 -> 1080p (ffmpeg lanczos) | 4 | ~7.7 | almost identical at viewing size |
| eevee | Eevee, TAA 8 | 960x540 | 8 | ~45 on CPU (no GPU) | lighter, flatter shadows; needs its own light setup; only worth it on a GPU |

Fast preset: `python src3d/<scene>.py OUT F0 F1 960 540 4` (the merge step upscales to 1080p).
