"""YouTube banner 2560x1440 from the asset library + text in the safe area (1546x423 centred)."""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from ruvo3d import reset, run_pose, wave_pose, stand_pose, render_setup, camera, look_at, instance
import ruvo_lib as L
OUT = sys.argv[1]
reset()
L.street("sunset")
r = L.ruvo(); r.set_brows("happy"); r.set_mouth("open")
r.pose(run_pose(0.30, 1.0)); r.place((2.6, 11.6, 0), math.radians(160))
protos = L.buses()
for i, (lx, y) in enumerate([(0.0, 1.5), (-3.2, -6.0), (3.2, -10.5), (0.0, -14.0), (-3.2, -22.0), (3.2, -27.0), (0.0, -31.0)]):
    instance(protos[i % 3], f"bus{i}", (lx, y, 0), math.radians(180))
outs = ["mint", "sky", "lilac", "berry", "grandpa", "chief"]
for i in range(8):
    sd = -1 if i % 2 else 1
    p = L.cast(outs[i % 6]); px, py = L.clear_spot(sd * 6.4, 2 + i * 3.6); p.place((px, py, 0.25), sd * math.radians(90))
    p.pose(wave_pose() if i % 2 == 0 else stand_pose()); p.set_mouth("open" if i % 2 == 0 else "smile")
cam = camera(lens=30)
cam.location = (4.4, 17.5, 1.7); look_at(cam, (-1.4, 4.5, 1.45))
render_setup(2560, 1440, "CYCLES", 24)
bpy.context.scene.render.filepath = OUT
bpy.ops.render.render(write_still=True)
print("ok")
