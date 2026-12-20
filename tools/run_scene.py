"""Runs a scene script (src3d/*.py) with bpy, optionally capping Cycles CPU threads.
usage: python tools/run_scene.py <scene_script.py> <script args...>
env:   RUVO_THREADS=N  -> Cycles uses N threads (default: all cores)"""
import os, sys, runpy
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "src3d"))
import ruvo3d
_orig = ruvo3d.render_setup
def render_setup(*a, **k):
    _orig(*a, **k)
    n = int(os.environ.get("RUVO_THREADS", "0") or 0)
    if n > 0:
        import bpy
        sc = bpy.context.scene
        sc.render.threads_mode = "FIXED"; sc.render.threads = n
ruvo3d.render_setup = render_setup
script = os.path.abspath(sys.argv[1])
sys.argv = [script] + sys.argv[2:]
runpy.run_path(script, run_name="__main__")
