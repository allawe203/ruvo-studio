"""Build the fixed Blender asset library ONCE (re-run only when a design changes).
   python3 build_assets.py            -> assets/ruvo.blend, cast.blend, bus.blend, street_set.blend
Episode scripts never rebuild these: they append them with ruvo_lib.py, so every shape is identical in every episode."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from ruvo3d import *

A = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets")
os.makedirs(A, exist_ok=True)

def save(path, colls):
    bpy.context.preferences.filepaths.save_version = 0
    for c in colls:
        c.asset_mark()
        c.use_fake_user = True
    bpy.ops.wm.save_as_mainfile(filepath=path, compress=True)
    print("saved", path)

# 1 Ruvo (main character, antenna = permanent signature)
reset()
ch = Character("Ruvo", "hero"); ch.pose(stand_pose())
save(os.path.join(A, "ruvo.blend"), [ch.coll])

# 2 cast: side characters, each its own collection
reset()
cs = []
for nm in ["mint", "sky", "lilac", "berry", "grandpa", "chief"]:
    c = Character("Cast_" + nm, nm, antenna=False); c.pose(stand_pose()); cs.append(c.coll)
save(os.path.join(A, "cast.blend"), cs)

# 3 buses (three liveries/numbers, drivers inside)
reset()
bs = []
for nm, num, drv in [("BusA", "42", "mint"), ("BusB", "17", "sky"), ("BusC", "8", "lilac")]:
    c = build_bus(nm, num, drv); bpy.context.scene.collection.children.link(c); bs.append(c)
save(os.path.join(A, "bus.blend"), bs)

# 4 street set + skies/lights for three times of day
reset()
st = build_street(260, seed=7)
for tod in ("morning", "noon", "sunset"):
    w = world_sky(tod); w.name = "Sky_" + tod; w.use_fake_user = True
lt = bpy.data.collections.new("Lights"); bpy.context.scene.collection.children.link(lt)
for tod in ("morning", "noon", "sunset"):
    so, fo = lights(tod)
    for o in (so, fo):
        bpy.context.scene.collection.objects.unlink(o); lt.objects.link(o); o.name = f"{o.name}_{tod}"
save(os.path.join(A, "street_set.blend"), [st, lt])
