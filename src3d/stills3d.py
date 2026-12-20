"""stills from the asset library: profile picture, turnaround, expressions.  python3 stills3d.py WHAT OUT"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from ruvo3d import reset, stand_pose, wave_pose, render_setup, camera, look_at, link, hexcol
import ruvo_lib as L
WHAT, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)

def studio(world=0.32):
    w = bpy.data.worlds.new("Studio"); bpy.context.scene.world = w; w.use_nodes = True
    bg = w.node_tree.nodes["Background"]; bg.inputs[0].default_value = (0.92, 0.94, 1.0, 1); bg.inputs[1].default_value = world
    for nm, en, sz, loc, col in [("Key", 200, 2.0, (-2.4, -2.6, 2.9), (1, 0.98, 0.95)), ("Rim", 220, 1.4, (2.0, 2.0, 2.4), (0.85, 0.9, 1.0)),
                                 ("Fill", 45, 3.0, (2.6, -2.4, 1.1), (0.95, 0.97, 1.0))]:
        ld = bpy.data.lights.new(nm, "AREA"); ld.energy = en; ld.size = sz; ld.color = col
        o = bpy.data.objects.new(nm, ld); link(o); o.location = loc; look_at(o, (0, 0, 1.0))

def shoot(path, w, h, smp=48):
    sc = bpy.context.scene
    render_setup(w, h, "CYCLES", smp)
    sc.render.film_transparent = True; sc.render.image_settings.color_mode = "RGBA"
    sc.render.filepath = path; bpy.ops.render.render(write_still=True)

reset(); studio()
r = L.ruvo()
cam = camera(lens=85)
if WHAT == "profile":
    P = stand_pose(); P["spine"] = (0, 0, -8); P["head"] = (-3, 0, 6); P["l_sh"] = (4, 0, 7); P["r_sh"] = (4, 0, -7)
    r.pose(P); r.set_mouth("open"); r.set_brows("happy")
    cam.location = (0.34, -3.05, 1.42); look_at(cam, (0.0, 0, 1.32))
    shoot(os.path.join(OUT, "profile.png"), 1600, 1600, 64)
elif WHAT == "turn":
    r.pose(stand_pose()); r.set_mouth("smile")
    cam.data.lens = 60
    for ang in (0, 35, 90, 145, 180):
        a = math.radians(ang)
        cam.location = (4.6 * math.sin(a), -4.6 * math.cos(a), 1.0); look_at(cam, (0, 0, 0.86))
        shoot(os.path.join(OUT, f"turn_{ang:03d}.png"), 700, 1100, 32)
elif WHAT == "faces":
    r.pose(stand_pose())
    cam.location = (0.25, -2.6, 1.36); look_at(cam, (0, 0, 1.30)); cam.data.lens = 85
    for mouth, brows in [("smile", "calm"), ("open", "happy"), ("determined", "determined"), ("worried", "worried")]:
        r.set_mouth(mouth); r.set_brows(brows)
        shoot(os.path.join(OUT, f"face_{mouth}.png"), 700, 700, 32)
