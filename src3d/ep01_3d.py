"""Episode 01 in 3D: "What If 4,000 Buses Followed You?"   24 fps, 1280x720 (upscaled to 1080p at merge).
Every shape is appended from assets/*.blend (never rebuilt here). Shot timing comes from ep01_shots.json
(the voice-over timeline of the 2D episode), lip-sync from ep01_lips.json. Text overlays are added at merge.
usage: python3 ep01_3d.py OUTDIR f0 f1 [w h samples]      (f1 exclusive, global frame numbers 0..5932)
       python3 ep01_3d.py --list                           (shot table with frame ranges)"""
import sys, os, math, json, time, random
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
FPS = 24
D = json.load(open(os.path.join(HERE, "ep01_shots.json")))
LIPS = json.load(open(os.path.join(HERE, "ep01_lips.json")))
SH = D["shots"]
NFRAMES = int(math.ceil(D["dur"] * FPS))

def shot_at(tg):
    for i, s in enumerate(SH):
        if s["start"] <= tg < s["start"] + s["dur"] or i == len(SH) - 1:
            return s
    return SH[-1]

if __name__ == "__main__" and "--list" in sys.argv:
    for s in SH:
        print(f'{s["name"]:7s} {int(s["start"]*FPS):5d}-{int((s["start"]+s["dur"])*FPS):5d}  {s["note"][:70]}')
    print("frames", NFRAMES); sys.exit()

import bpy
from mathutils import Vector, Euler
from ruvo3d import (reset, run_pose, stand_pose, wave_pose, render_setup, camera, look_at, instance, world_sky, lights,
                    mat, new_mesh_obj, bm_box, bm_sphere, bm_cyl, tube_curve, link, hexcol, add_outline, lerp, FONT_PATH)
import ruvo_lib as L
import sets3d

def smooth(x):
    x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)
def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))

# ------------------------------------------------------------------ poses
def walk_pose(ph, k=1.0):
    P = run_pose(ph, 0.48 * k)
    P["r_el"] = (-22, 0, 0); P["l_el"] = (-22, 0, 0)
    sp = P["spine"]; P["spine"] = (3, 0, sp[2] * 0.6)
    P["lift"] = P.get("lift", 0) * 0.3
    return P

def sit_pose(look=0.0):
    return {"l_hip": (-86, 0, 4), "r_hip": (-86, 0, -4), "l_knee": (84, 0, 0), "r_knee": (84, 0, 0),
            "l_ank": (-4, 0, 0), "r_ank": (-4, 0, 0),
            "l_sh": (-28, 0, 10), "r_sh": (-28, 0, -10), "l_el": (-35, 0, 0), "r_el": (-35, 0, 0),
            "head": (6, 0, look), "spine": (8, 0, 0), "lift": -0.0}

def drive_pose(look=0.0):
    P = sit_pose(look); P["l_sh"] = (-55, 0, 10); P["r_sh"] = (-55, 0, -10); P["l_el"] = (-60, 0, 0); P["r_el"] = (-60, 0, 0)
    return P

def shrug_pose():
    P = stand_pose(); P["l_sh"] = (-20, 0, 40); P["r_sh"] = (-20, 0, -40); P["l_el"] = (-80, 0, -30); P["r_el"] = (-80, 0, 30)
    P["head"] = (0, 0, 8); return P

def arms_out_pose():
    P = stand_pose(); P["l_sh"] = (0, -85, 0); P["r_sh"] = (0, 85, 0); P["l_el"] = (0, 0, 0); P["r_el"] = (0, 0, 0)
    return P

def whistle_pose():
    P = stand_pose(); P["r_sh"] = (-150, 0, 22); P["r_el"] = (-95, 0, 0); P["head"] = (-6, 0, 0); return P

def point_pose():
    P = stand_pose(); P["r_sh"] = (-95, 0, -5); P["r_el"] = (-5, 0, 0); return P

def watch_pose():
    P = drive_pose(); P["l_sh"] = (-60, 0, 30); P["l_el"] = (-100, 0, -40); P["head"] = (22, 0, 18); return P

def cheer_pose(t):
    P = stand_pose(); a = 150 + 15 * math.sin(t * 9)
    P["l_sh"] = (0, 0, a); P["r_sh"] = (0, 0, -a); P["lift"] = 0.06 * abs(math.sin(t * 9)); return P

def reach_pose(k):
    P = walk_pose(0.25, 0.3); P["r_sh"] = (-80 * k, 0, -10); P["r_el"] = (-10, 0, 0); return P

# ------------------------------------------------------------------ scene state per location
class State:
    pass
S = None
CUR = None

def mk_light(kind, name, energy, loc=None, rot=None, size=1.0, color=(1, 1, 1)):
    ld = bpy.data.lights.new(name, kind); ld.energy = energy; ld.color = color
    if kind == "AREA":
        ld.size = size
    o = bpy.data.objects.new(name, ld); link(o)
    if loc:
        o.location = loc
    if rot:
        o.rotation_euler = rot
    return o

def enter(loc, tod, W, H, SMP):
    global S, CUR
    if CUR == (loc, tod):
        return S
    reset()
    S = State(); S.loc = loc; S.tod = tod; S.cast = {}; S.extra = []
    if loc == "street":
        L.street(tod)
        S.street_objs = [o for o in bpy.data.objects if o.name.split(".")[0].startswith(("wire", "bulb"))]
        S.poles = [o for o in bpy.data.objects if o.name.split(".")[0].startswith(("lamp", "lampb")) and o.type == "MESH"]
    else:
        L.append("sets.blend", [{"bridge": "Bridge", "kitchen": "Kitchen", "city": "City", "park": "Park", "depot": "Depot", "news": "News"}[loc]])
        if loc in ("kitchen", "news"):
            world_sky("morning").node_tree.nodes["Background"].inputs[1].default_value = 0.6
            mk_light("AREA", "ceil", 260 if loc == "kitchen" else 380, (0, 0.5, 3.0), (0, 0, 0), 4.0, (1, 0.96, 0.9))
            mk_light("AREA", "win", 220, (-1.8, 2.8, 1.8), (math.radians(-80), 0, 0), 2.0, (0.9, 0.95, 1.0))
            mk_light("AREA", "key", 160, (2.5, -3.0, 2.4), None, 2.5, (1, 0.97, 0.92))
            look_at(bpy.data.objects["key"], (0, 0.6, 1.0))
        else:
            world_sky(tod); lights(tod)
    S.hero = L.ruvo()
    S.protos = {nm: c for nm, c in zip(["BusA", "BusB", "BusC", "Bus42", "BusAR", "BusBR", "BusCR", "Bus42R", "BusSub", "BusX", "BusX42"],
                L.append("bus.blend", ["BusA", "BusB", "BusC", "Bus42", "BusAR", "BusBR", "BusCR", "Bus42R", "BusSub", "BusX", "BusX42"], link_to_scene=False))}
    S.pool = []
    npool = 560 if loc == "city" else (120 if loc == "depot" else 40)
    for i in range(npool):
        e = instance(S.protos["BusA"], f"bus{i}", (0, -999, -50), 0.0); e.hide_render = True; S.pool.append(e)
    # props (ticket, puncher, whistle, elephants, cats)
    pc = L.append("sets.blend", ["Props"])[0]
    PO = [o for o in pc.all_objects if o is not None]
    S.props = {o.name.split(".")[0]: o for o in PO}
    for nm in ("pr_ticket_t", "pr_star1", "pr_star2"):
        S.props[nm].parent = S.props["pr_ticket"]; S.props[nm].location = Vector(S.props[nm].location) - Vector((0, 0, 0))
    for o in PO:
        o.hide_render = True
    S.prop_coll = pc
    # elephant and cat as instance sources
    S.eleph_coll = bpy.data.collections.new("EleSrc"); S.cat_coll = bpy.data.collections.new("CatSrc")
    for o in PO:
        nm = o.name.split(".")[0]
        if nm.startswith(("el_", "pr_elephant")):
            pc.objects.unlink(o); S.eleph_coll.objects.link(o); o.hide_render = False
        elif nm.startswith(("cat_", "pr_cat")):
            pc.objects.unlink(o); S.cat_coll.objects.link(o); o.hide_render = False
    S.props["pr_elephant"].location = (0, 0, 0); S.props["pr_cat"].location = (0, 0, 0)
    S.ele = [instance(S.eleph_coll, f"ele{i}", (0, -999, -50)) for i in range(16)]
    S.cats = [instance(S.cat_coll, f"cat{i}", (0, -999, -50)) for i in range(5)]
    S.cam = camera(lens=35)
    render_setup(W, H, "CYCLES", SMP, fps=FPS)
    CUR = (loc, tod)
    return S

def cast(name):
    if name not in S.cast:
        kind = {"grandpa": "grandpa", "chief": "chief", "kid": "sky", "anchor": "navy", "driver": "mint", "baker": "berry",
                "q1": "mint", "q2": "sky", "q3": "lilac", "q4": "berry", "q5": "grandpa"}[name]
        r = L.cast(kind)
        if name == "kid":
            r.j["root"].scale = (0.78, 0.78, 0.78)
        S.cast[name] = r
    return S.cast[name]

def begin_frame():
    for e in S.pool:
        e.hide_render = True
    for e in S.ele + S.cats:
        e.hide_render = True
    for o in S.prop_coll.objects:
        o.hide_render = True
    for r in S.cast.values():
        r.coll.hide_render = True
    S.hero.coll.hide_render = False
    for o in S.extra:
        bpy.data.objects.remove(o, do_unlink=True)
    S.extra = []
    S.cam.data.dof.use_dof = False
    S.nb = 0
    if S.loc == "street":
        for o in S.street_objs:
            o.hide_render = False
        for o in getattr(S, "poles", []):
            o.hide_render = False

def show(name):
    r = cast(name); r.coll.hide_render = False; return r

def bus(proto, x, y, rz, z=0.0, pitch=0.0, roll=0.0):
    e = S.pool[S.nb]; S.nb += 1
    e.instance_collection = S.protos[proto]; e.hide_render = False
    e.location = (x, y, z); e.rotation_euler = (pitch, roll, rz)
    return e

def wobble(tg, seed):
    return 0.015 * math.sin(tg * 9 + seed), 0.005 * math.sin(tg * 7 + seed)

def cam(pos, target, lens=35, dof=None, fstop=2.2, roll=0.0, near=9.0):
    S.cam.location = pos; S.cam.data.lens = lens; look_at(S.cam, target, roll)
    clear_poles(near)
    if dof:
        S.cam.data.dof.use_dof = True
        S.cam.data.dof.focus_distance = (Vector(pos) - Vector(dof)).length
        S.cam.data.dof.aperture_fstop = fstop

def clear_poles(near=9.0):
    """street lamp posts closer than `near` metres that stand inside the frame block the view: hide them"""
    if S.loc != "street" or near <= 0:
        return
    from bpy_extras.object_utils import world_to_camera_view
    bpy.context.view_layer.update()
    sc = bpy.context.scene
    for o in getattr(S, "poles", []):
        p = o.matrix_world.translation
        for zz in (0.5, 1.6, 3.0, 4.6):
            q = world_to_camera_view(sc, S.cam, Vector((p.x, p.y, zz)))
            if 0 < q.z < near and -0.1 < q.x < 1.1 and 0.0 < q.y < 1.0:
                o.hide_render = True; break

def seat(rig, bx, by, rz, pose):
    ox, oy, oz = 0.45, 0.95, 1.12        # matches the driver seat in bus.blend (right of the windscreen glints)
    c, s_ = math.cos(rz), math.sin(rz)
    rig.place((bx + ox * c - oy * s_, by + ox * s_ + oy * c, oz), rz); rig.pose(pose)

def talk(rig, speaker, tg, closed="smile", openm="open"):
    """mouth open/closed from the voice track of that speaker"""
    f = int(tg * FPS)
    for k, v in LIPS.items():
        if v["sp"] == speaker and v["f0"] <= f < v["f0"] + len(v["open"]):
            rig.set_mouth(openm if v["open"][f - v["f0"]] == "1" else closed); return True
    rig.set_mouth(closed); return False

def line_behind(hy, n, lanes=(0.0,), gap=5.0, pitch=13.5, protos=("BusA", "BusB", "BusC"), tg=0.0, rz=math.pi, red=None, start=0, y_dir=1):
    """a convoy following someone at hy along +Y (y_dir=1) or -Y"""
    k = 0
    for row in range(n):
        for li, lx in enumerate(lanes):
            if k >= n:
                return
            gp = gap + row * pitch + (li % 2) * 5.5
            p = protos[(k + start) % len(protos)]
            if red is not None and red(k, row, li):
                p = {"BusA": "BusAR", "BusB": "BusBR", "BusC": "BusCR", "Bus42": "Bus42R"}.get(p, p)
            z, r_ = wobble(tg, k)
            bus(p, lx, hy - gp * y_dir, rz, z, r_)
            k += 1

def hero_at(x, y, rz=math.pi, pose=None, scale=1.0):
    S.hero.place((x, y, 0.0), rz); S.hero.pose(pose or stand_pose()); S.hero.j["root"].scale = (scale,) * 3

def hide_string_lights():
    for o in getattr(S, "street_objs", []):
        o.hide_render = True

def prop(name, loc, rot=(0, 0, 0), scale=1.0):
    o = S.props[name]; o.hide_render = False; o.location = loc; o.rotation_euler = rot; o.scale = (scale,) * 3
    for ch in o.children:
        ch.hide_render = False
    return o

def ground_text(txt, loc, size, color=0xFFC93C, rot=(0, 0, 0)):
    cu = bpy.data.curves.new("gt", "FONT"); cu.body = txt; cu.align_x = "CENTER"; cu.align_y = "CENTER"; cu.size = size; cu.extrude = 0.02
    try:
        cu.font = bpy.data.fonts.load(FONT_PATH, check_existing=True)
    except Exception:
        pass
    o = bpy.data.objects.new("gt", cu); cu.materials.append(mat("gtext" + str(color), color, 0.4, emit=1.5)); link(o)
    o.location = loc; o.rotation_euler = rot; S.extra.append(o); return o

def extra_tube(pts, r, color, emit=0.0):
    o = tube_curve("xt", pts, r, mat("xt" + str(color), color, 0.4, emit=emit), bpy.context.scene.collection); S.extra.append(o); return o

def extra_mesh(bm, color, loc, emit=0.0, ol=0.0):
    o = new_mesh_obj("xm", bm, mat("xm" + str(color) + str(emit), color, 0.4, emit=emit), bpy.context.scene.collection); o.location = loc
    if ol:
        add_outline(o, ol)
    S.extra.append(o); return o

# ------------------------------------------------------------------ the city map (top-down)
GRID = sets3d.GRID
ROUTE = [(0.0, 0.5), (0.0, 2.0), (2.0, 2.0), (2.0, 4.0), (5.0, 4.0), (5.0, 6.6)]     # grid coords: home -> ... -> depot
def route_pts():
    return [(x * GRID, y * GRID) for x, y in ROUTE]
def route_at(u):
    P = route_pts(); segs = [(a, b, math.dist(a, b)) for a, b in zip(P, P[1:])]; tot = sum(s[2] for s in segs)
    d = clamp(u) * tot
    for a, b, l in segs:
        if d <= l:
            k = d / l; return (lerp(a[0], b[0], k), lerp(a[1], b[1], k), math.atan2(b[1] - a[1], b[0] - a[0]))
        d -= l
    a, b, _ = segs[-1]; return (b[0], b[1], math.atan2(b[1] - a[1], b[0] - a[0]))
ROADPTS = None
def city_flood(n, tg, red=None, hx=None, hy=None, empty_behind=None):
    global ROADPTS
    if ROADPTS is None:
        ROADPTS = sets3d.city_road_points(7, 13.0)
        random.Random(3).shuffle(ROADPTS)
    k = 0
    for (x, y, rz) in ROADPTS:
        if k >= min(n, len(S.pool) - 2):
            break
        if hx is not None and math.hypot(x - hx, y - hy) < 9:
            continue
        if empty_behind is not None and empty_behind(x, y):
            continue
        p = ("BusA", "BusB", "BusC")[k % 3]
        if red is not None and red(x, y):
            p = p + "R"
        bus(p, x, y, rz + math.pi)
        k += 1

def star_marker(x, y, z, tg, s=3.0):
    o = extra_mesh(sets3d.star_mesh(s, s * 0.45, s * 0.3), 0xFFC93C, (x, y, z), emit=3.0, ol=0.3)
    o.rotation_euler = (0, 0, tg * 1.2)
    return o

def route_line(u0=0.0, u1=1.0, color=0xFFC93C):
    pts = [route_at(lerp(u0, u1, i / 40)) for i in range(41)]
    return extra_tube([(x, y, 0.6) for x, y, _ in pts], 1.1, color, emit=2.0)

# ------------------------------------------------------------------ shots
SHOTS = {}
def shot(name, loc, tod="sunset"):
    def deco(fn):
        SHOTS[name] = (loc, tod, fn); return fn
    return deco

# ---------- cold open
@shot("c_01", "bridge", "sunset")
def c_01(t, d, tg):
    hy = 10 + 1.3 * tg
    hero_at(0, hy, math.pi, walk_pose((tg * 1.7) % 1)); S.hero.set_mouth("determined"); S.hero.set_brows("determined")
    line_behind(hy, 16, lanes=(0.0, -3.2), gap=5.0, tg=tg)
    cam((-26 + 2 * t, hy + 2, 7.5 - 0.5 * t), (0, hy - 26, 1.0), 28)

@shot("c_02", "bridge", "sunset")
def c_02(t, d, tg):
    hy = 40 + 1.3 * t
    hero_at(0, hy, math.pi, walk_pose((tg * 1.7) % 1))
    line_behind(hy, 3, gap=5.0, tg=tg)
    cam((1.3, hy + 1.6, 0.22), (-0.2, hy - 3.5, 0.55), 30, dof=(0, hy, 0.2), fstop=4)

@shot("c_03", "bridge", "sunset")
def c_03(t, d, tg):
    hy = 60 + 1.3 * t
    hero_at(0, hy, math.pi, walk_pose((tg * 1.7) % 1)); S.hero.set_mouth("determined"); S.hero.set_brows("determined")
    line_behind(hy, 6, gap=5.0, tg=tg)
    cam((2.3, hy + 0.9, 1.4), (0, hy, 1.32), 55, dof=(0, hy, 1.3), fstop=1.8)

@shot("c_04", "street", "sunset")
def c_04(t, d, tg):
    hy = 5 + 3.0 * t
    hero_at(0, hy, math.pi, run_pose((tg * 1.85) % 1)); S.hero.set_mouth("worried"); S.hero.set_brows("worried")
    line_behind(hy, 20, lanes=(0.0, -3.2, 3.2), gap=4.4, tg=tg)
    cam((0.7, hy + 4.4, 0.5), (0, hy - 3, 1.5), 24, roll=-5)

@shot("c_05", "city", "noon")
def c_05(t, d, tg):
    x, y, a = route_at(0.55)
    city_flood(520, tg, hx=x, hy=y)
    hero_at(x, y, a - math.pi / 2, walk_pose((tg * 1.7) % 1), scale=3.0); star_marker(x, y, 12, tg)
    u = t / d
    cam((x - 40 + 20 * u, y - 110 - 10 * u, 175 - 15 * u), (x, y, 0), 30)

@shot("c_06", "street", "morning")
def c_06(t, d, tg):
    hy = 10 + 1.3 * t
    hero_at(0, hy, math.pi, walk_pose((tg * 1.7) % 1)); S.hero.set_mouth("neutral")
    line_behind(hy, 1, gap=5.0, tg=tg)
    cam((7.5, hy - 2.0 + 0.6 * t, 1.3), (0, hy - 3.0, 1.3), 30)

# ---------- promise
@shot("p_01", "street", "morning")
def p_01(t, d, tg):
    bx, by = 0, 20
    bus("BusX42", bx, by, math.pi)
    g = show("grandpa"); seat(g, bx, by, math.pi, drive_pose(-10)); g.set_mouth("smile")
    u = smooth(t / d)
    cam((1.4 - 0.6 * u, by + 4.6 - 1.2 * u, 2.25), (-0.5, by - 0.9, 2.2), 42, dof=(-0.55, by - 0.85, 2.3), fstop=2.8)

@shot("p_02", "street", "morning")
def p_02(t, d, tg):
    hero_at(0, 10, math.pi, stand_pose()); S.hero.set_mouth("worried"); S.hero.set_brows("worried")
    line_behind(10, 4, gap=5, tg=tg)
    u = smooth(t / d)
    cam((0.3, 10 + 3.2 - 1.2 * u, 1.36), (0, 10, 1.34), 45, dof=(0, 10, 1.35), fstop=2.0)

@shot("p_03", "street", "morning")
def p_03(t, d, tg):
    bx, by = 0, 8
    bus("BusX", bx, by, math.pi)
    dr = show("driver"); seat(dr, bx, by, math.pi, drive_pose() if t < 0.5 else {**drive_pose(), "l_sh": (-30, 0, 40), "r_sh": (-30, 0, -40), "l_el": (-90, 0, -30), "r_el": (-90, 0, 30), "head": (6, 0, 10)})
    dr.set_mouth("worried")
    cam((-0.3, by + 4.0, 2.1), (-0.55, by - 0.85, 2.25), 45)

@shot("p_04", "street", "sunset")
def p_04(t, d, tg):
    ch = show("chief"); ch.place((0, 18, 0), 0); ch.pose(whistle_pose()); ch.set_mouth("neutral"); ch.set_brows("determined")
    S.hero.coll.hide_render = True
    cam((0.5, 14.5, 0.35), (0, 18, 2.0), 22)

@shot("p_05", "kitchen", "morning")
def p_05(t, d, tg):
    S.hero.coll.hide_render = True
    prop("pr_ticket", (0.05, 0.55, 0.81), (0, 0, 0.12), 0.14); S.props["pr_star2"].hide_render = True
    u = smooth(t / d)
    cam((0.06, 0.38, 1.06 - 0.06 * u), (0.05, 0.55, 0.81), 50, dof=(0.05, 0.55, 0.81), fstop=4)

# ---------- world + rule
def kitchen_two(g_pose=None, y_pose=None):
    # both cheated 30 deg toward the camera side (-Y) so faces read in 3/4, never pure profile
    g = show("grandpa"); g.place((-1.0, 0.6, 0.0), math.radians(60)); g.pose(g_pose or sit_pose())
    hero_at(1.0, 0.6, math.radians(-60), y_pose or sit_pose())
    return g

@shot("w_01", "kitchen", "morning")
def w_01(t, d, tg):
    g = kitchen_two(); talk(g, "G", tg); S.hero.set_mouth("smile")
    u = smooth(t / d)
    cam((3.6 - 0.4 * u, -3.2, 1.8), (-0.2, 1.4, 1.1), 24)

@shot("w_02", "kitchen", "morning")
def w_02(t, d, tg):
    kitchen_two()
    b = bus("BusA", 0.0, 3.30, math.radians(90), 2.0); b.scale = (0.072,) * 3
    u = smooth(t / d)
    cam((-0.4, 1.6 - 0.5 * u, 2.15), (-0.4, 3.35, 2.15), 45)

@shot("w_03", "kitchen", "morning")
def w_03(t, d, tg):
    g = kitchen_two(); talk(g, "G", tg); g.set_brows("calm")
    cam((0.45, -0.75, 1.25), (-1.0, 0.6, 1.12), 40, dof=(-1.0, 0.6, 1.2), fstop=2.0)

@shot("w_04", "kitchen", "morning")
def w_04(t, d, tg):
    kitchen_two(y_pose={**sit_pose(), "head": (0, 0, -12 if t > 0.6 else 0)}); S.hero.set_mouth("neutral"); S.hero.set_brows("worried")
    cam((-0.45, -0.75, 1.25), (1.0, 0.6, 1.12), 40, dof=(1.0, 0.6, 1.2), fstop=2.0)

@shot("w_05", "kitchen", "morning")
def w_05(t, d, tg):
    kitchen_two()
    if "sepia" not in S.__dict__:
        img = os.path.join(HERE, "..", "assets", "img", "horse_bus_sepia.png")
        if os.path.exists(img):
            m = bpy.data.materials.new("sepia"); m.use_nodes = True
            tex = m.node_tree.nodes.new("ShaderNodeTexImage"); tex.image = bpy.data.images.load(img)
            m.node_tree.links.new(tex.outputs[0], m.node_tree.nodes["Principled BSDF"].inputs["Base Color"])
            S.sepia = m
        else:
            S.sepia = mat("sepiaflat", 0xC9A27A, 0.8)
    o = extra_mesh(bm_box(1.0, 0.01, 0.59), 0xFFFFFF, (-0.4, 3.315, 2.15))
    o.data.materials.clear(); o.data.materials.append(S.sepia)
    # UVs for the image: project from the front
    import bmesh as _bm
    bm = _bm.new(); bm.from_mesh(o.data); uv = bm.loops.layers.uv.new()
    for f in bm.faces:
        for lp in f.loops:
            lp[uv].uv = (lp.vert.co.x / 1.0 + 0.5, lp.vert.co.z / 0.59 + 0.5)
    bm.to_mesh(o.data); bm.free()
    u = smooth(t / d)
    cam((-0.4, 1.55 + 0.2 * u, 2.15), (-0.4, 3.35, 2.15), 50)      # gentle push-in, whole picture (and its "1830s") stays in frame

@shot("w_06", "kitchen", "morning")
def w_06(t, d, tg):
    kitchen_two()
    prop("pr_ticket", (0.0, 0.5, 0.81), (0, 0, 0.1), 0.14); S.props["pr_star2"].hide_render = True
    S.props["pr_star1"].hide_render = t < 1.3
    k = smooth((t - 0.6) / 0.6) - smooth((t - 1.4) / 0.4)
    prop("pr_punch", (-0.028, 0.49, 0.83 + 0.10 * (1 - k)), (0, 0, 0.1), 0.14)
    cam((0.09, 0.26, 0.97), (-0.01, 0.5, 0.82), 42, dof=(0.0, 0.5, 0.81), fstop=4)

@shot("w_07", "kitchen", "morning")
def w_07(t, d, tg):
    g = kitchen_two(g_pose={**sit_pose(), "r_sh": (-70, 0, -10), "r_el": (-10, 0, 0)}); talk(g, "G", tg)
    S.hero.set_mouth("open" if t > 0.4 else "smile"); S.hero.set_brows("happy")
    cam((0.0, -2.0, 1.3), (0.0, 0.6, 1.2), 35)

@shot("w_08", "street", "morning")
def w_08(t, d, tg):
    by = 24 - 4.0 * smooth((t - 0.6) / 3.0) * 3
    bus("Bus42", 3.2, by, 0.0)
    hero_at(5.6, 22, math.radians(90), wave_pose() if (int(t * 3) % 2 == 0) else {**wave_pose(), "r_el": (0, 0, 70)}); S.hero.set_mouth("open")
    cam((6.0, 13.0, 1.5), (3.0, 22, 1.6), 28)

@shot("w_09", "street", "morning")
def w_09(t, d, tg):
    bx, by = 3.2, 30
    bus("BusX42", bx, by, 0.0)
    g = show("grandpa"); seat(g, bx, by, 0.0, drive_pose(-8)); talk(g, "G", tg)
    cam((bx + 1.9, by - 2.0, 2.2), (bx + 0.55, by + 0.85, 2.3), 40, dof=(bx + 0.55, by + 0.85, 2.3), fstop=2.6)

@shot("w_10", "street", "morning")
def w_10(t, d, tg):
    hero_at(0, 12, math.radians(170), stand_pose()); S.hero.set_mouth("neutral")
    by = 12 - 5.0 - 30 * (1 - smooth(t / 2.2))
    bus("BusB", 0, by, math.pi)
    cam((5.5, 18.0, 1.4), (0, 9, 1.2), 30)

@shot("w_11", "street", "morning")
def w_11(t, d, tg):
    hy = 14 + 1.3 * t
    hero_at(0, hy, math.pi, walk_pose((tg * 1.7) % 1)); S.hero.set_mouth("neutral")
    line_behind(hy, 1, gap=5, tg=tg, protos=("BusB",))
    cam((7.0, hy - 2.5, 1.2), (0, hy - 2.5, 1.2), 30)

@shot("w_12", "street", "morning")
def w_12(t, d, tg):
    hy = 16
    hero_at(0, hy, math.pi, stand_pose()); S.hero.set_mouth("neutral")
    line_behind(hy, 1, gap=5, tg=tg, protos=("BusB",))
    cam((1.6, hy - 1.0, 0.3), (0.3, hy - 4.5, 0.9), 22)

@shot("w_13", "street", "morning")
def w_13(t, d, tg):
    hero_at(0, 16, 0.0, {**stand_pose(), "r_sh": (0, 140, 0), "r_el": (0, 0, 35 + 20 * math.sin(tg * 9))}); talk(S.hero, "Y", tg, closed="worried"); S.hero.set_brows("worried")
    bus("BusB", 0.3, 19.2, 0.0)          # right behind him, front toward us
    cam((0.9, 12.6, 1.6), (0, 16, 1.6), 34, dof=(0, 16, 1.35), fstop=2.8)

@shot("w_14", "street", "morning")
def w_14(t, d, tg):
    bx, by = 0, 11
    bus("BusX", bx, by, math.pi)
    dr = show("driver"); seat(dr, bx, by, math.pi, shrug_pose() if False else drive_pose(6)); talk(dr, "D", tg)
    cam((-1.6, by + 3.0, 2.1), (-0.55, by - 0.85, 2.3), 45)

@shot("w_15", "street", "morning")
def w_15(t, d, tg):
    hy = 20 + 1.3 * t
    hero_at(0, hy, math.pi, walk_pose((tg * 1.7) % 1))
    line_behind(hy, 1, gap=5, tg=tg, protos=("BusB",))
    if t > 1.2:
        extra_tube([(0.9, hy - 0.2, 0.08), (0.9, hy - 5.0, 0.08)], 0.06, 0xFFC93C, emit=2.0)
        ground_text("5 m", (1.0, hy - 2.6, 0.12), 0.9, rot=(0, 0, math.radians(90)))
    if t > 3.0:
        extra_tube([(-0.9, hy + 0.6, 0.6), (-0.9, hy + 2.2, 0.6)], 0.07, 0xFFFFFF, emit=2.0)
    cam((9.0, hy - 2.6, 4.0), (0, hy - 2.6, 0.6), 30)

@shot("w_16", "street", "morning")
def w_16(t, d, tg):
    bx, by = 1.6, 22
    k = smooth((t - 1.0) / 0.5)
    b = bus("BusB", bx, by + 2.5 * k, math.pi)
    hero_at(bx + 2.3 - 0.6 * smooth(t / 0.9), by - 0.9 - 2.5 * k * 0.0, math.radians(90), reach_pose(smooth(t / 0.9)) if t < 1.2 else {**stand_pose(), "head": (10, 0, 0)})
    S.hero.set_mouth("open" if t < 1.1 else "worried"); S.hero.set_brows("happy" if t < 1.1 else "worried")
    cam((bx + 6.0, by - 6.5, 1.4), (bx + 1.2, by - 0.9, 1.4), 32)

# ---------- escalation
@shot("e_01", "street", "morning")
def e_01(t, d, tg):
    hy = 30 + 1.3 * t
    hero_at(0, hy, math.pi, walk_pose((tg * 1.7) % 1)); S.hero.set_mouth("smile")
    line_behind(hy, 7, lanes=(0.0, -3.2), gap=5, tg=tg)
    cam((4.6, hy + 6.0, 3.0), (0, hy - 10, 0.8), 26)

@shot("e_02", "street", "morning")
def e_02(t, d, tg):
    bread = mat("bread", 0xD99A4E, 0.7)
    for i, nm in enumerate(["q1", "q2", "q3", "q4", "q5"]):
        r = show(nm); r.place((8.8, 30 + i * 1.1, 0.25), math.radians(-90 + 8 * math.sin(i)))
        r.pose({**stand_pose(), "r_sh": (-50, 0, -8), "r_el": (-60, 0, 0)}); r.set_mouth("open" if (int(tg * 2) + i) % 3 == 0 else "smile")
        b = extra_mesh(bm_sphere(1, 16, 8, (0.06, 0.2, 0.06)), 0xD99A4E, (8.8 - 0.32, 30 + i * 1.1 - 0.25, 1.05), ol=0.01)
    hero_at(2.0, 32, math.pi, walk_pose((tg * 1.7) % 1))
    line_behind(32, 4, gap=5, tg=tg)
    cam((5.2, 27.0, 1.5), (8.8, 32, 1.1), 35)

@shot("e_03", "street", "noon")
def e_03(t, d, tg):
    bus("BusA", -3.2, 30, math.pi)
    for i in range(2):
        e = S.ele[i]; e.hide_render = False; e.location = (0.6 + i * 3.6, 23 + 2.2 * i, 0); e.rotation_euler = (0, 0, math.radians(60 - 8 * i))
    S.hero.coll.hide_render = True
    cam((5.4, 14.0, 2.0), (0.2, 26, 1.9), 22)

@shot("e_04", "street", "noon")
def e_04(t, d, tg):
    hy = 40 + 1.3 * t
    hero_at(0, hy, math.pi, walk_pose((tg * 1.7) % 1)); S.hero.set_mouth("smile")
    for i in range(14):
        e = S.ele[i]; e.hide_render = False
        row, col = divmod(i, 2)
        e.location = (-1.6 + 3.2 * col, hy - 6 - row * 5.0, 0.06 * abs(math.sin(tg * 5 + i))); e.rotation_euler = (0, 0, math.pi)
    cam((4.6, hy + 9.0, 4.0), (0, hy - 12, 1.0), 26)

@shot("e_05", "park", "noon")
def e_05(t, d, tg):
    park_ring(tg, 28)
    cam((0.0, -6, 110 - 6 * t), (0, 0, 0), 30)

def park_ring(tg, n, speed=0.10, cam_hero=False):
    for ring, rr in enumerate((24.0, 28.4)):
        m = min(n // 2, int(2 * math.pi * rr / 13.5))        # >= 13.5 m per 11 m bus: no overlaps
        for i in range(m):
            a = i / m * 2 * math.pi + tg * speed * (1 if ring == 0 else 0.92)
            bus(("BusA", "BusB", "BusC")[(i + ring) % 3], rr * math.cos(a), rr * math.sin(a), a + math.pi)
    a = tg * 0.10 + 0.04
    hero_at(20.4 * math.cos(a), 20.4 * math.sin(a), a + math.pi, walk_pose((tg * 1.7) % 1))

@shot("e_06", "park", "noon")
def e_06(t, d, tg):
    park_ring(tg, 26)
    a = tg * 0.10 + 0.04; hx, hy = 20.4 * math.cos(a), 20.4 * math.sin(a)
    S.hero.set_mouth("open"); S.hero.set_brows("happy")
    cam((hx * 0.86 - 2.0 * math.sin(a), hy * 0.86 + 2.0 * math.cos(a), 0.5), (hx * 1.2, hy * 1.2, 2.0), 22)

@shot("e_07", "park", "noon")
def e_07(t, d, tg):
    park_ring(tg, 26)
    a = t * 0.25
    cam((60 * math.cos(a), 60 * math.sin(a), 70), (0, 0, 0), 30)

@shot("e_08", "park", "noon")
def e_08(t, d, tg):
    k = show("kid"); k.place((0, -36.2, 0.0), 0); k.pose(cheer_pose(tg)); talk(k, "K", tg, closed="open")
    park_ring(tg, 26)
    cam((1.0, -39.5, 1.1), (0, -36.2, 1.0), 40, dof=(0, -36.2, 1.0), fstop=2.0)

@shot("e_09", "park", "noon")
def e_09(t, d, tg):
    park_ring(tg, 26)
    a = tg * 0.10 + 0.04; hx, hy = 20.4 * math.cos(a), 20.4 * math.sin(a)
    S.hero.place((hx, hy, 0), math.atan2(-hy, -hx) - math.pi / 2 + math.pi); S.hero.pose(stand_pose())
    S.hero.set_mouth("smile"); S.hero.set_brows("happy")
    dx, dy = -hx / 20.4, -hy / 20.4
    cam((hx + dx * 2.6, hy + dy * 2.6, 1.36), (hx, hy, 1.33), 45, dof=(hx, hy, 1.33), fstop=2.0)
    S.hero.place((hx, hy, 0), math.atan2(dy, dx) + math.pi / 2)

@shot("e_10", "city", "noon")
def e_10(t, d, tg):
    x, y, a = route_at(0.35)
    city_flood(int(lerp(150, 540, smooth(t / 1.6))), tg, hx=x, hy=y)
    hero_at(x, y, a - math.pi / 2, walk_pose((tg * 1.7) % 1), scale=3.0); star_marker(x, y, 12, tg)
    cam((x + 30, y - 120, 190 - 10 * t), (x, y + 10, 0), 30)

@shot("e_11", "street", "noon")
def e_11(t, d, tg):
    hy = 10 + 1.4 * t
    hero_at(0, hy, math.pi, walk_pose((tg * 1.7) % 1)); S.hero.set_mouth("smile")
    line_behind(hy, 24, lanes=(0.0, -3.2, 3.2), gap=5, tg=tg)
    cam((0.4, hy + 3.6, 0.7), (0, hy - 6, 1.6), 24)

@shot("e_12", "street", "noon")
def e_12(t, d, tg):
    hy = 20 + 1.3 * t
    hero_at(0, hy, math.pi, walk_pose((tg * 1.7) % 1)); S.hero.set_mouth("smile")
    bus("BusSub", 0, hy - 5, math.pi)
    line_behind(hy - 18.5, 2, gap=0, tg=tg)
    cam((9.0, hy - 9.0, 1.8), (0, hy - 9.5, 2.0), 30)

# ---------- twist
@shot("t_01", "news", "noon")
def t_01(t, d, tg):
    S.hero.coll.hide_render = True
    a = show("anchor"); a.place((0, 0.95, 0.42), 0); a.pose(sit_pose()); talk(a, "A", tg)
    cam((0.5, -4.9 + 0.25 * smooth(t / d), 1.75), (0, 1.2, 1.95), 32)

@shot("t_02", "street", "noon")
def t_02(t, d, tg):
    S.hero.coll.hide_render = True
    ch = show("chief"); ch.place((0, 18, 0), 0); ch.pose(whistle_pose()); ch.set_mouth("neutral")
    w = prop("pr_whistle", (0.02, 17.72, 1.18), (0, math.radians(90), math.radians(-90)), 1.0)
    cam((0.35, 16.6, 1.32), (0.0, 17.8, 1.22), 70, dof=(0, 17.75, 1.2), fstop=2.2)

@shot("t_03", "street", "noon")
def t_03(t, d, tg):
    hero_at(0, 16, math.pi, stand_pose()); S.hero.set_mouth("worried"); S.hero.set_brows("worried")
    line_behind(16, 18, lanes=(0.0, -3.2, 3.2), gap=5, tg=tg)
    ch = show("chief"); ch.place((0, 20.5, 0), 0.95); ch.pose(whistle_pose() if t < 1.2 else point_pose()); ch.set_brows("determined")
    cam((4.2, 22.8, 1.0), (0.0, 18.3, 1.7), 24)

@shot("t_04", "street", "noon")
def t_04(t, d, tg):
    ch = show("chief"); ch.place((0, 20.5, 0), 0); ch.pose(arms_out_pose() if t < 0.3 else point_pose()); talk(ch, "C", tg, closed="determined"); ch.set_brows("determined")
    cam((0.3, 17.4, 1.5), (0, 20.5, 1.45), 45, dof=(0, 20.5, 1.4), fstop=2.0)

@shot("t_05", "street", "noon")
def t_05(t, d, tg):
    hy = 16
    hero_at(0, hy, math.pi, stand_pose()); S.hero.set_mouth("worried")
    for i in range(6):
        stop = clamp((t - 0.18 * i) / 0.4)
        bus(("BusAR" if stop > 0.5 else "BusA", "BusBR" if stop > 0.5 else "BusB", "BusCR" if stop > 0.5 else "BusC")[i % 3],
            0, hy - 5 - i * 13.5 - 1.5 * (1 - stop), math.pi, 0, -0.03 * (1 - abs(2 * stop - 1)) if 0 < stop < 1 else 0)
    cam((5.6, hy - 6, 1.5), (0, hy - 34, 1.4), 24)

@shot("t_06a", "street", "noon")
def t_06a(t, d, tg):
    hy = 16
    hero_at(0, hy, math.pi, stand_pose())
    wave = 4 + t * 9
    line_behind(hy, 30, lanes=(0.0, -3.2, 3.2), gap=5, tg=0, red=lambda k, row, li: row < wave)
    u = smooth(t / d)
    cam((4.6, hy - 4 - 14 * u, 8 + 5 * u), (0, hy - 28 - 20 * u, 1.0), 30)

@shot("t_06", "city", "noon")
def t_06(t, d, tg):
    x, y, a = route_at(0.45)
    r0 = 10 + t * 45
    city_flood(540, tg, red=lambda bx, by: math.hypot(bx - x, by - y) < r0, hx=x, hy=y)
    hero_at(x, y, a, stand_pose(), scale=3.0); star_marker(x, y, 12, tg)
    cam((x + 10, y - 80, 110), (x, y + 10, 0), 30)

@shot("t_07", "city", "noon")
def t_07(t, d, tg):
    x, y, a = route_at(0.45)
    city_flood(540, tg, red=lambda bx, by: True, hx=x, hy=y)
    hero_at(x, y, a, stand_pose(), scale=3.0)
    ang = t * 0.08
    cam((119 + 200 * math.sin(ang), 119 - 200 * math.cos(ang), 150), (119, 119, 0), 32)

@shot("t_08", "street", "noon")
def t_08(t, d, tg):
    S.hero.coll.hide_render = True
    for row in range(3):
        for li, lx in enumerate((-3.2, 0.0, 3.2)):
            bus(("BusAR", "BusBR", "BusCR")[(row + li) % 3], lx, 20 - row * 13.5, math.pi)
    for li, lx in enumerate((-3.2, 0.0, 3.2)):
        bus("BusX", lx, 34, math.pi) if False else None
    px = -3.2 + 6.4 * smooth(t / d)
    cam((px, 27.0, 2.2), (px + 0.3, 20, 2.0), 35)

@shot("t_09", "street", "noon")
def t_09(t, d, tg):
    S.hero.coll.hide_render = True
    bx, by = 0, 30
    bus("BusX42", bx, by, math.pi)
    for li, lx in enumerate((-3.2, 3.2)):
        bus(("BusAR", "BusBR")[li], lx, by + 1.0, math.pi)
    bus("BusCR", 0, by - 13.5, math.pi)
    g = show("grandpa"); seat(g, bx, by, math.pi, watch_pose() if t > 0.8 else drive_pose()); g.set_mouth("worried"); g.set_brows("worried")
    u = smooth(t / d)
    cam((-0.2, by + 6.0 - 2.0 * u, 2.4), (-0.55, by - 0.85, 2.3), 40, dof=(-0.55, by - 0.85, 2.3), fstop=2.6)

# ---------- low point
@shot("l_01", "bridge", "sunset")
def l_01(t, d, tg):
    hero_at(0.4, 80, math.pi, sit_pose(), 1.0); S.hero.j["root"].location.z = -0.18; S.hero.set_mouth("worried"); S.hero.set_brows("worried")
    line_behind(80, 12, lanes=(0.0, -3.2), gap=6, tg=0, red=lambda *a: True)
    cam((14 - 0.5 * t, 92, 4.0), (0, 76, 1.0), 30)

def bridge_kerb():
    extra_mesh(bm_box(2.8, 0.7, 0.34), 0xC9CDE6, (0.9, 79.95, 0.17), ol=0.012)

@shot("l_02", "bridge", "sunset")
def l_02(t, d, tg):
    bridge_kerb()
    hero_at(0.4, 80, math.pi, sit_pose(-6)); S.hero.j["root"].location.z = -0.18; S.hero.set_mouth("worried"); S.hero.set_brows("worried")
    line_behind(80, 6, gap=6, tg=0, red=lambda *a: True)
    u = smooth(t / d)
    cam((0.7, 83.2 - 1.3 * u, 1.05), (0.4, 80, 1.05), 45 + 10 * u, dof=(0.4, 80, 1.1), fstop=1.8)

@shot("l_03", "bridge", "sunset")
def l_03(t, d, tg):
    bridge_kerb()
    hero_at(0.4, 80, math.pi, sit_pose()); S.hero.j["root"].location.z = -0.18; S.hero.set_mouth("worried")
    line_behind(80, 10, lanes=(0.0, -3.2), gap=6, tg=0, red=lambda *a: True)
    g = show("grandpa"); walk_t = smooth(t / (d * 0.8))
    if t < d * 0.82:
        g.place((2.2, 60 + 19 * walk_t, 0), math.pi); g.pose(walk_pose((tg * 1.5) % 1))
    else:
        g.place((1.4, 80, -0.18), math.pi); g.pose(sit_pose())
    cam((8.0, 86, 2.0), (0.8, 74, 1.0), 30)

@shot("l_04", "bridge", "sunset")
def l_04(t, d, tg):
    bridge_kerb()
    hero_at(0.4, 80, math.pi, sit_pose(12)); S.hero.j["root"].location.z = -0.18; S.hero.set_mouth("neutral"); S.hero.set_brows("calm")
    g = show("grandpa"); g.place((1.4, 80, -0.18), math.pi); g.pose({**sit_pose(-12), "r_sh": (-60, 0, 20), "r_el": (-30, 0, 0)}); talk(g, "G", tg)
    line_behind(80, 6, gap=6, tg=0, red=lambda *a: True)
    cam((0.9, 83.6, 1.1), (0.9, 80, 1.0), 35)

@shot("l_05", "city", "sunset")
def l_05(t, d, tg):
    x, y, a = route_at(0.45)
    city_flood(540, tg, red=lambda *a: True, hx=x, hy=y)
    hero_at(x, y, a, stand_pose(), scale=3.0); star_marker(x, y, 14 + math.sin(t * 3), tg, 4.0)
    cam((x - 20, y - 130, 170), (x, y, 0), 32)

@shot("l_06", "bridge", "sunset")
def l_06(t, d, tg):
    g = show("grandpa"); g.place((1.4, 80, -0.18), math.pi); g.pose(sit_pose(-12)); talk(g, "G", tg); g.set_brows("calm")
    hero_at(0.4, 80, math.pi, sit_pose(12)); S.hero.j["root"].location.z = -0.18
    line_behind(80, 6, gap=6, tg=0, red=lambda *a: True)
    cam((2.0, 82.4, 1.15), (1.4, 80, 1.1), 50, dof=(1.4, 80, 1.1), fstop=2.0)

@shot("l_07", "bridge", "sunset")
def l_07(t, d, tg):
    hero_at(0.4, 80, math.pi, sit_pose()); S.hero.j["root"].location.z = -0.18
    S.hero.set_mouth("neutral" if t < 1.2 else "open"); S.hero.set_brows("calm" if t < 1.2 else "happy")
    line_behind(80, 6, gap=6, tg=0, red=lambda *a: True)
    u = smooth(t / d)
    cam((0.5, 82.4 - 0.8 * u, 1.05), (0.4, 80, 1.05), 60 + 25 * u, dof=(0.4, 80, 1.1), fstop=1.8)

@shot("l_08", "bridge", "sunset")
def l_08(t, d, tg):
    bridge_kerb()
    k = smooth(t / 0.8)
    P = sit_pose() if k < 0.5 else stand_pose()
    if t > 0.9:
        P = point_pose()
    hero_at(0.4, 80, math.pi, P); S.hero.j["root"].location.z = -0.18 * (1 - k)
    talk(S.hero, "Y", tg, closed="determined"); S.hero.set_brows("determined")
    line_behind(80, 10, lanes=(0.0, -3.2), gap=6, tg=0, red=lambda *a: True)
    cam((1.0, 82.5, 0.35), (0.4, 79, 1.8), 24)

@shot("l_09", "city", "sunset")
def l_09(t, d, tg):
    x, y, a = route_at(0.45)
    city_flood(400, tg, red=lambda *a: True, hx=x, hy=y)
    route_line(0.45, min(1.0, 0.45 + 0.55 * smooth(t / 1.4)))
    hero_at(x, y, a, stand_pose(), scale=3.0); star_marker(x, y, 12, tg)
    cam((150, -40, 300), (150, 120, 0), 30)

@shot("l_10", "street", "sunset")
def l_10(t, d, tg):
    bx, by = 1.6, 22
    k = smooth((t - 0.9) / 0.5)
    bus("BusBR", bx, by + 2.0 * k, math.pi)
    hero_at(bx + 2.3 - 0.6 * smooth(t / 0.8), by - 0.9, math.radians(90), reach_pose(smooth(t / 0.8)) if t < 1.0 else {**stand_pose(), "head": (10, 0, 0)})
    S.hero.set_mouth("open" if t < 1.0 else "neutral"); S.hero.set_brows("happy" if t < 1.0 else "determined")
    cam((bx + 6.0, by - 6.5, 1.4), (bx + 1.2, by - 0.9, 1.4), 32)

@shot("l_11", "bridge", "sunset")
def l_11(t, d, tg):
    hy = 80 + 2.0 * t * t
    hero_at(0, hy, math.pi, run_pose((tg * 1.85) % 1))
    for i in range(6):
        age = t - i * 0.12
        if age > 0:
            extra_mesh(bm_sphere(0.03 + 0.10 * age, 10, 6), 0xE9E6F7, (0.25 * math.sin(i * 2.1), 80 - 0.15 * i - 0.6 * age, 0.05 + 0.15 * age))
    cam((1.2, 78.0, 0.2), (0, 80.5, 0.25), 40, dof=(0, 80, 0.2), fstop=3)

# ---------- climax
@shot("x_01", "bridge", "sunset")
def x_01(t, d, tg):
    hy = 90 + 3.0 * t
    hero_at(0, hy, math.pi, run_pose((tg * 1.85) % 1)); S.hero.set_mouth("determined"); S.hero.set_brows("determined")
    line_behind(hy, 16, lanes=(0.0, -3.2), gap=4.4, tg=tg)
    cam((6.0, hy + 3.5 - 0.5 * t, 2.2), (0.6, hy - 4.0, 1.0), 24)

@shot("x_02", "street", "sunset")
def x_02(t, d, tg):
    hy = 20 + 3.0 * t
    hero_at(0, hy, math.pi, run_pose((tg * 1.85) % 1)); S.hero.set_mouth("determined"); S.hero.set_brows("determined")
    line_behind(hy, 22, lanes=(0.0, -3.2, 3.2), gap=4.4, tg=tg)
    cam((0.6, hy + 4.2, 0.55), (0, hy - 3, 1.5), 22, roll=4)

@shot("x_03", "street", "sunset")
def x_03(t, d, tg):
    hy = 50 + 3.0 * t
    hero_at(0, hy, math.pi, run_pose((tg * 1.85) % 1)); S.hero.set_mouth("determined")
    line_behind(hy, 6, gap=4.4, tg=tg)
    cam((7.2, hy + 1.0, 1.2), (0, hy - 3.0, 1.2), 30)

@shot("x_04", "city", "sunset")
def x_04(t, d, tg):
    u = 0.55 + 0.05 * t
    x, y, a = route_at(u)
    # buses only on the route ahead of... behind the hero (they follow); every other road is empty
    for i in range(28):
        bx, by, ba = route_at(u - 0.012 - i * 0.012)
        bus(("BusA", "BusB", "BusC")[i % 3], bx, by, ba - math.pi / 2)
    hero_at(x, y, a - math.pi / 2, run_pose((tg * 1.85) % 1), scale=3.0)
    cam((x + 60, y - 60, 90), (x - 10, y - 10, 0), 30)

@shot("x_05", "city", "sunset")
def x_05(t, d, tg):
    u = 0.62 + 0.05 * t
    x, y, a = route_at(u)
    for i in range(160):
        bx, by, ba = route_at(u - 0.008 - i * 0.0062)
        if u - 0.008 - i * 0.0062 < 0:
            break
        bus(("BusA", "BusB", "BusC")[i % 3], bx + (2.2 if i % 2 else -2.2) * math.sin(ba), by - (2.2 if i % 2 else -2.2) * math.cos(ba) * 0, ba - math.pi / 2)
    hero_at(x, y, a - math.pi / 2, run_pose((tg * 1.85) % 1), scale=3.0); star_marker(x, y, 12, tg)
    cam((119, 60, 330), (119, 140, 0), 30)

@shot("x_06", "street", "sunset")
def x_06(t, d, tg):
    ch = show("chief"); ch.place((0, 30, 0), 0.5); ch.pose(arms_out_pose()); talk(ch, "C", tg, closed="determined"); ch.set_brows("determined")
    hy = 23 + 2.2 * t
    hero_at(0, hy, math.pi, run_pose((tg * 1.85) % 1))
    line_behind(hy, 6, gap=4.4, tg=tg)
    cam((9.5, 23.0, 1.4), (0.0, 25.6, 1.5), 30)

@shot("x_07", "street", "sunset")
def x_07(t, d, tg):
    ch = show("chief"); ch.place((0, 30, 0), 0); ch.pose({**arms_out_pose(), "head": (0, 0, math.degrees(t * 2.6) % 360 - 180)})
    hide_string_lights()
    a = t * 2.6
    hero_at(1.9 * math.cos(a), 30 + 1.9 * math.sin(a), a + math.pi, run_pose((tg * 1.85) % 1))
    for i in range(5):          # one neat ring inside the road, evenly spaced, all driving the same way round
        b = a - 1.0 - i * (2 * math.pi / 5)
        o = bus(("BusA", "BusB", "BusC")[i % 3], 4.0 * math.cos(b), 30 + 4.0 * math.sin(b), b + math.pi); o.scale = (0.36,) * 3
    cam((0, 29.95, 130), (0, 30, 0), 300)

@shot("x_08", "street", "sunset")
def x_08(t, d, tg):
    ch = show("chief"); ch.place((0, 30, 0), 0)
    ch.pose({**stand_pose(), "head": (0, 12 * math.sin(t * 6), 25 * math.sin(t * 4)), "spine": (0, 6 * math.sin(t * 3), 0)}); ch.set_mouth("worried"); ch.set_brows("worried")
    for i in range(5):
        a = t * 3 + i * 2 * math.pi / 5
        st = extra_mesh(sets3d.star_mesh(0.09, 0.04, 0.03), 0xFFC93C, (0.32 * math.cos(a), 30 + 0.32 * math.sin(a), 1.95), emit=2.5, ol=0.006)
        st.rotation_euler = (math.radians(90), 0, math.radians(-20) + 0.3 * math.sin(t * 5 + i))
    S.hero.coll.hide_render = True
    cam((1.0, 27.2, 1.5), (0, 30, 1.55), 40)

@shot("x_09", "depot", "sunset")
def x_09(t, d, tg):
    hy = -40 + 3.4 * t
    hero_at(4, hy, math.pi, run_pose((tg * 1.85) % 1)); S.hero.set_mouth("open"); S.hero.set_brows("happy")
    for row in range(8):
        for li, lx in enumerate((-3.2, 0.0, 3.2, 6.4, 9.6)):
            bus(("BusA", "BusB", "BusC")[(row + li) % 3], 4 + lx - 3.2, hy - 6 - row * 13.5, math.pi)
    cam((20, hy + 20, 9), (4, hy - 10, 0), 28)

@shot("x_10", "street", "sunset")
def x_10(t, d, tg):
    hide_string_lights()
    by = 10 + 12 * t
    bus("Bus42", 0, by, math.pi)
    S.hero.coll.hide_render = True
    cam((6.5, by + 4.0, 1.2), (0, by - 4, 1.6), 24)

@shot("x_11", "depot", "sunset")
def x_11(t, d, tg):
    S.hero.coll.hide_render = True
    sec = 57 + min(2, int(t / (d / 3.0)))
    for o in bpy.data.objects:
        if o.get("clock") == "m":
            o.rotation_euler = (0, math.radians(-6 * (59 + sec / 60.0)) * 0 + math.radians(-354 - sec * 0.1), 0)
    cam((34, 145, 11), (34, 154.6, 11), 60)

@shot("x_12", "depot", "sunset")
def x_12(t, d, tg):
    S.hero.coll.hide_render = False
    hero_at(16.5, 21.5, math.radians(-90), stand_pose()); S.hero.set_mouth("open"); S.hero.set_brows("happy")
    k = smooth(t / 2.2)
    bus("Bus42", 14, 21 - 40 * (1 - k), math.pi)
    cam((14.5, 30, 0.6), (14, 18, 1.8), 24)

@shot("x_13", "depot", "sunset")
def x_13(t, d, tg):
    g = show("grandpa"); g.place((13.0, 23.2, 0), math.pi - 0.35); g.pose(cheer_pose(tg)); g.set_mouth("open"); g.set_brows("happy")
    hero_at(15.0, 23.4, math.pi + 0.35, cheer_pose(tg + 0.3)); S.hero.set_mouth("open"); S.hero.set_brows("happy")
    bus("Bus42", 14, 20.6, math.pi)
    u = smooth(t / d)
    cam((14.2, 29.5 - 0.8 * u, 1.45), (14.0, 22.8, 1.75), 30)

@shot("x_14", "depot", "sunset")
def x_14(t, d, tg):
    g = show("grandpa"); g.place((13.0, 22.5, 0), math.pi - 0.35); g.pose(stand_pose()); talk(g, "G", tg); g.set_brows("happy")
    hero_at(15.0, 23.0, math.pi + 0.35, stand_pose())
    bus("Bus42", 14, 19.5, math.pi)
    cam((13.6, 25.2, 1.38), (13.0, 22.5, 1.38), 50, dof=(13.0, 22.5, 1.38), fstop=2.0)

def depot_lot(tg, kneel=None, flash=None):
    k = 0
    for row in range(8):
        for col in range(13):
            x = -84 + col * 14; y = 40 + row * 15
            kn = kneel(x, y) if kneel else 0.0
            e = bus(("BusA", "BusB", "BusC")[(row + col) % 3], x, y, 0.0, -0.12 * kn, 0.08 * kn)
            if flash and flash(x, y):
                for sd in (-1, 1):
                    extra_mesh(bm_sphere(0.35, 10, 6), 0xFFFBE0, (x + sd * 0.92, y - 0.2, 0.97 - 0.12 * kn), emit=25.0)
            k += 1

@shot("x_15", "depot", "sunset")
def x_15(t, d, tg):
    g = show("grandpa"); g.place((0, 22, 0), math.pi); g.pose(stand_pose()); g.set_mouth("open"); g.set_brows("happy")
    hero_at(1.4, 22, math.pi, stand_pose())
    wave = -20 + t * 40
    depot_lot(tg, kneel=lambda x, y: smooth((wave - (y - 40) * 0.5 - abs(x) * 0.3) / 6))
    cam((0, 12, 12), (0, 80, 1), 26)

@shot("x_16", "depot", "sunset")
def x_16(t, d, tg):
    g = show("grandpa"); g.place((0.8, 34.5, 0), 0.0); g.pose(stand_pose() if t < 3 else wave_pose()); g.set_mouth("open"); g.set_brows("happy")
    S.hero.coll.hide_render = True
    depot_lot(tg, kneel=lambda x, y: 1.0)
    cam((-0.9, 29.2, 0.35), (0.4, 40.5, 2.0), 24)

@shot("x_17", "depot", "sunset")
def x_17(t, d, tg):
    g = show("grandpa"); g.place((0, 22, 0), math.pi); g.pose(cheer_pose(tg)); g.set_mouth("open")
    hero_at(1.4, 22, math.pi, cheer_pose(tg + 0.2)); S.hero.set_mouth("open")
    pat = [(0.0, 0.18), (0.32, 0.18), (0.64, 0.7)]
    on = any(a <= (t % 1.8) < a + b for a, b in pat)
    depot_lot(tg, kneel=lambda x, y: 1.0, flash=(lambda x, y: on))
    cam((-6, 8, 6), (0, 70, 1), 26)

# ---------- ending
@shot("z_01", "depot", "sunset")
def z_01(t, d, tg):
    S.hero.coll.hide_render = True
    prop("pr_ticket", (14.0, 20.0, 1.1), (math.radians(90), 0, 0), 0.14)
    S.props["pr_star2"].hide_render = t < 1.8
    k = smooth((t - 1.1) / 0.5) - smooth((t - 1.9) / 0.4)
    prop("pr_punch", (14.028, 20.0 + 0.02 + 0.03 * (1 - k), 1.092), (math.radians(90), 0, 0), 0.14)
    cam((14.0, 19.72, 1.11), (14.0, 20.0, 1.1), 50, dof=(14.0, 20.0, 1.1), fstop=4)

@shot("z_02", "depot", "sunset")
def z_02(t, d, tg):
    g = show("grandpa"); g.place((13.1, 23.2, 0), math.pi - 0.6); g.pose(stand_pose()); talk(g, "G", tg); g.set_brows("happy")
    hero_at(14.9, 23.4, math.pi + 0.6, stand_pose()); S.hero.set_mouth("smile"); S.hero.set_brows("happy")
    bus("Bus42", 14, 20.6, math.pi)
    u = smooth(t / d)
    cam((14.6 - 0.3 * u, 28.2, 1.45), (14.0, 22.9, 1.7), 34)

@shot("z_03", "depot", "sunset")
def z_03(t, d, tg):
    S.hero.coll.hide_render = True
    off = t * 18
    depot_lot(tg, flash=lambda x, y: (x + 84) / 14 + (y - 40) / 15 * 13 > off)
    cam((0, -10, 25), (0, 90, 0), 30)

@shot("z_04", "street", "morning")
def z_04(t, d, tg):
    hero_at(-2.9, 15.1, math.pi + 0.36, stand_pose() if t < 1.2 else walk_pose((tg * 1.7) % 1)); S.hero.set_mouth("open"); S.hero.set_brows("happy")
    if t > 1.2:          # smiles at us while the bus arrives, then turns and walks to the open door
        S.hero.place((-2.9 + 0.9 * (t - 1.2), 15.1, 0), math.radians(90))
    by = 16 - 0.9 - 20 * (1 - smooth(t / 0.9))
    bus("BusB", 0, by + 0.9, math.pi)
    op = smooth((t - 0.9) / 0.35)
    if op > 0.01:            # door slides open: dark doorway grows, door panel slides back along the side
        extra_mesh(bm_box(0.04, 1.0 * op, 2.0), 0x1A1C33, (-1.335, 15.1, 0.32 + 1.33))
        extra_mesh(bm_box(0.04, 1.1, 2.1), 0x2E66B5, (-1.37, 15.1 - 1.05 * op, 0.32 + 1.35), ol=0.012)
    cam((-5.0, 20.5, 1.5), (-1.6, 14.8, 1.4), 30)

@shot("z_05", "street", "morning")
def z_05(t, d, tg):
    hero_at(0, 16, 0.0, stand_pose()); S.hero.set_mouth("smile"); S.hero.set_brows("happy")
    line_behind(16, 1, gap=5, tg=tg)
    u = smooth(t / d)
    cam((0.2, 13.2 + 0.6 * u, 1.36), (0, 16, 1.34), 45, dof=(0, 16, 1.34), fstop=2.0)

@shot("z_06", "street", "morning")
def z_06(t, d, tg):
    hy = 16 + 1.0 * t
    hero_at(0, hy, math.pi, walk_pose((tg * 1.7) % 1)); S.hero.set_mouth("worried")
    for i in range(5):
        if t > 0.6 + 0.4 * i:
            c = S.cats[i]; c.hide_render = False
            c.location = (-1.6 + 0.8 * i, hy - 1.2 - 0.5 * i, 0); c.rotation_euler = (0, 0, math.pi)
    cam((0.8, hy + 3.0, 0.9), (0, hy - 1.5, 0.6), 30)

@shot("end_card", "street", "sunset")
def end_card(t, d, tg):          # the logo card is drawn at merge; render a soft street backdrop
    S.hero.coll.hide_render = True
    cam((0, -10, 3), (0, 40, 4), 30)

# ------------------------------------------------------------------ render loop
if __name__ == "__main__":
    OUT, F0, F1 = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    W, H, SMP = (int(sys.argv[4]), int(sys.argv[5]), int(sys.argv[6])) if len(sys.argv) > 6 else (1280, 720, 10)
    os.makedirs(OUT, exist_ok=True)
    JPEG = os.environ.get("RUVO_JPEG", "0") == "1"
    FL = [int(x) for x in os.environ.get("RUVO_FRAMES", "").split()]      # optional explicit frame list (QC)
    for f in (FL or range(F0, min(F1, NFRAMES))):
        p = os.path.join(OUT, f"f{f:04d}." + ("jpg" if JPEG else "png"))
        if os.path.exists(p) and os.path.getsize(p) > 0:
            continue
        tg = f / FPS
        s = shot_at(tg)
        loc, tod, fn = SHOTS[s["name"]]
        enter(loc, tod, W, H, SMP)
        begin_frame()
        fn(tg - s["start"], s["dur"], tg)
        if JPEG:
            ims = bpy.context.scene.render.image_settings; ims.file_format = "JPEG"; ims.quality = 95; ims.color_mode = "RGB"
        bpy.context.scene.render.filepath = p
        t0 = time.time(); bpy.ops.render.render(write_still=True)
        print("FRAME", f, s["name"], round(time.time() - t0, 1), flush=True)
