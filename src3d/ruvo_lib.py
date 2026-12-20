"""Load the fixed Ruvo asset library into an episode scene (append, never rebuild)."""
import bpy, os, math
from ruvo3d import run_pose, stand_pose, wave_pose, render_setup, camera, look_at, instance, hide_source

A = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets")

def append(blend, names, link_to_scene=True):
    path = os.path.join(A, blend)
    with bpy.data.libraries.load(path, link=False) as (src, dst):
        dst.collections = list(names)
    out = []
    for c in dst.collections:
        if link_to_scene:
            bpy.context.scene.collection.children.link(c)
        out.append(c)
    return out

class Rig:
    """a character appended from ruvo.blend / cast.blend, ready to pose"""
    def __init__(self, coll, base):
        self.coll, self.j, self.mouths, self.brows = coll, {}, {}, {}
        for ob in coll.all_objects:
            nm = ob.name.split(".")[0]
            if not nm.startswith(base + "_"):
                continue
            key = nm[len(base) + 1:]
            if ob.type == "EMPTY":
                self.j[key] = ob
            elif key.startswith("mouth_") and not key.endswith("_tongue"):
                self.mouths[key[6:]] = ob
            elif key.endswith("_brow"):
                self.brows[key[:-5]] = ob
        self.leg = self.j["root"].get("leg", 0.0) or self.j["pelvis"].location.z
        self.set_mouth("smile")

    def pose(self, P):
        for key, ob in self.j.items():
            if key == "root":
                continue
            ob.rotation_euler = tuple(math.radians(a) for a in P.get(key, (0, 0, 0)))
        self.j["pelvis"].location.z = self.leg + P.get("lift", 0.0)

    def set_mouth(self, kind):
        for k, ob in self.mouths.items():
            for o in [ob] + list(ob.children):
                o.hide_render = o.hide_viewport = (k != kind)

    def set_brows(self, kind="calm"):
        rot = {"calm": 0, "determined": -0.25, "worried": 0.3, "happy": 0.1}[kind]
        for nm, br in self.brows.items():
            sd = 1 if nm == "eyeL" else -1
            br.rotation_euler = (0, sd * rot * 0.5, 0)

    def place(self, loc, rot_z=0.0):
        self.j["root"].location = loc; self.j["root"].rotation_euler = (0, 0, rot_z)

def ruvo():
    return Rig(append("ruvo.blend", ["Ruvo"])[0], "Ruvo")

def cast(kind):
    return Rig(append("cast.blend", ["Cast_" + kind])[0], "Cast_" + kind)

def buses():
    """returns bus collections usable as instance sources (not rendered themselves)"""
    return append("bus.blend", ["BusA", "BusB", "BusC"], link_to_scene=False)

def street(tod="morning"):
    st = append("street_set.blend", ["Street"])[0]
    path = os.path.join(A, "street_set.blend")
    with bpy.data.libraries.load(path, link=False) as (src, dst):
        dst.worlds = ["Sky_" + tod]
        dst.objects = [f"Sun_{tod}", f"Fill_{tod}"]
    bpy.context.scene.world = dst.worlds[0]
    for o in dst.objects:
        bpy.context.scene.collection.objects.link(o)
    return st

def clear_spot(x, y, min_gap=1.6):
    """nudge a sidewalk spot along the street so a person never stands inside a tree or lamp"""
    posts = [o.location for o in bpy.data.objects if o.name.split(".")[0].startswith(("trunk", "lamp")) and not o.name.startswith("lampb")]
    for _ in range(6):
        hit = [p for p in posts if abs(p.x - x) < 1.2 and abs(p.y - y) < min_gap]
        if not hit:
            break
        y = hit[0].y + min_gap * (1 if y >= hit[0].y else -1) + 0.05
    return x, y
