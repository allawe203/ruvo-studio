"""Build the fixed Blender asset library ONCE (re-run only when a design changes).
   python3 build_assets.py            -> assets/ruvo.blend, cast.blend, bus.blend, street_set.blend
Episode scripts never rebuild these: they append them with ruvo_lib.py, so every shape is identical in every episode."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from ruvo3d import *

A = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets")
os.makedirs(A, exist_ok=True)
# optional: build only some files, e.g.  python3 build_assets.py bus sets
ONLY = set(a for a in sys.argv[1:] if not a.startswith("-"))
def want(k):
    return not ONLY or k in ONLY

def save(path, colls):
    bpy.context.preferences.filepaths.save_version = 0
    for c in colls:
        c.asset_mark()
        c.use_fake_user = True
    try:
        bpy.ops.file.pack_all()          # fonts + images travel inside the .blend (identical on Linux and Windows)
    except Exception as e:
        print("pack_all:", e)
    bpy.ops.wm.save_as_mainfile(filepath=path, compress=True)
    print("saved", path)

# 1 Ruvo (main character, antenna = permanent signature)
if want("ruvo"):
    reset()
    ch = Character("Ruvo", "hero"); ch.pose(stand_pose())
    save(os.path.join(A, "ruvo.blend"), [ch.coll])

if want("cast"):
    # 2 cast: side characters, each its own collection
    reset()
    cs = []
    for nm in ["mint", "sky", "lilac", "berry", "grandpa", "chief", "navy"]:
        c = Character("Cast_" + nm, nm, antenna=False); c.pose(stand_pose()); cs.append(c.coll)
    save(os.path.join(A, "cast.blend"), cs)

if want("bus"):
    # 3 buses (three liveries/numbers, drivers inside)
    reset()
    bs = []
    for nm, num, drv, kw in [("BusA", "42", "mint", {}), ("BusB", "17", "sky", {}), ("BusC", "8", "lilac", {}),
                             ("Bus42", "42", "grandpa", {}), ("BusAR", "42", "mint", {"red": True}), ("BusBR", "17", "sky", {"red": True}),
                             ("BusCR", "8", "lilac", {"red": True}), ("Bus42R", "42", "grandpa", {"red": True}), ("BusSub", "17", "berry", {"side_text": "SUBSCRIBE"}), ("BusX", "17", None, {}), ("BusX42", "42", None, {})]:
        c = build_bus(nm, num, drv, **kw); bpy.context.scene.collection.children.link(c); bs.append(c)
    save(os.path.join(A, "bus.blend"), bs)

if want("sets"):
    # 3b locations + props (sets3d.py)
    import sets3d
    reset()
    sets = [sets3d.build_bridge(), sets3d.build_kitchen(), sets3d.build_city(), sets3d.build_park(), sets3d.build_depot(), sets3d.build_news(), sets3d.build_props()]
    save(os.path.join(A, "sets.blend"), sets)

if want("street"):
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
