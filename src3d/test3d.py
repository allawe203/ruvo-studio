"""10 s 3D test, built ONLY from the asset library (assets/*.blend).
usage: python3 test3d.py OUTDIR f0 f1 [w h samples]"""
import sys, math, time, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector
from ruvo3d import reset, run_pose, stand_pose, wave_pose, render_setup, camera, look_at, instance
import ruvo_lib as L

OUT, F0, F1 = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
W, H, SMP = (int(sys.argv[4]), int(sys.argv[5]), int(sys.argv[6])) if len(sys.argv) > 6 else (1280, 720, 10)
FPS = 24
ENGINE = os.environ.get("ENGINE", "CYCLES")
SPEED, FREQ = 3.0, 1.85
os.makedirs(OUT, exist_ok=True)

reset()
L.street("morning")
hero = L.ruvo(); hero.set_brows("determined")
protos = L.buses()
lanes = [0.0, -3.2, 3.2]
BUSES = []
k = 0
for row in range(7):
    for li, lx in enumerate(lanes):
        if row == 0 and li != 0:
            continue
        gap = 4.2 + row * 13.5 + (li % 2) * 5.5
        e = instance(protos[k % 3], f"bus{row}_{li}", (lx, 0, 0), math.pi)
        BUSES.append((e, lx, gap, 0.6 * k))
        k += 1
outs = ["mint", "sky", "lilac", "berry", "grandpa", "chief"]
for i in range(12):
    sd = -1 if i % 2 else 1
    p = L.cast(outs[i % len(outs)])
    px, py = L.clear_spot(sd * (6.0 + 1.2 * ((i * 7) % 3)), 4 + i * 5.3)
    p.place((px, py, 0.25), sd * math.radians(90) + math.radians(20 * ((i % 3) - 1)))
    p.pose(wave_pose() if i % 3 == 0 else stand_pose())
    p.set_mouth("open" if i % 3 == 0 else ("smile" if i % 2 else "neutral"))

cam = camera(lens=28); cd = cam.data
STRING_LIGHTS = [o for o in bpy.data.objects if o.name.split(".")[0].startswith(("wire", "bulb"))]
sc = bpy.context.scene
render_setup(W, H, ENGINE, SMP, fps=FPS)

def smooth(t):
    t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)

def set_frame(f):
    t = f / FPS
    hy = 2.0 + SPEED * t
    hero.pose(run_pose((t * FREQ) % 1.0, 1.0))
    hero.place((0, hy, 0), math.pi)
    for (e, lx, gap, seed) in BUSES:
        e.location = (lx, hy - gap, 0.02 * math.sin(t * 9 + seed))
        e.rotation_euler = (0.006 * math.sin(t * 7 + seed), 0.004 * math.sin(t * 5 + seed), math.pi)
    cd.dof.use_dof = False
    crane = 5.0 <= t < 7.5               # the crane flies through the string lights: hide them for this shot
    for o in STRING_LIGHTS:
        o.hide_render = crane
    if t < 2.5:                      # 1: low front tracking, Ruvo runs at us, buses right behind
        u = t / 2.5
        cam.location = (0.9 - 0.6 * u, hy + 4.6 - 0.8 * u, 0.55)
        cd.lens = 26; look_at(cam, (0, hy - 3.0, 1.35))
        hero.set_mouth("determined")
    elif t < 5.0:                    # 2: side tracking from the curb
        u = (t - 2.5) / 2.5
        cam.location = (7.2, hy + 1.5 - 2.0 * u, 1.2)
        cd.lens = 30; look_at(cam, (0, hy - 3.0 - 1.0 * u, 1.2))
    elif t < 7.5:                    # 3: crane up over the bus train
        u = smooth((t - 5.0) / 2.5)
        cam.location = (-3.4 - 1.4 * u, hy + 5.0 + 4.5 * u, 2.0 + 13.0 * u)
        cd.lens = 26 - 2 * u; look_at(cam, (0.0, hy - 2.0 - 8.0 * u, 1.0 - 1.0 * u))
    else:                            # 4: close front push-in, shallow focus, big grin
        u = smooth((t - 7.5) / 2.5)
        cam.location = (0.35, hy + 2.9 - 1.1 * u, 1.38)
        cd.lens = 38 + 12 * u; look_at(cam, (0, hy, 1.36))
        cd.dof.use_dof = True
        cd.dof.focus_distance = (cam.location - Vector((0, hy, 1.30))).length
        cd.dof.aperture_fstop = 2.2
        hero.set_mouth("open" if t > 8.6 else "determined")
        hero.set_brows("happy" if t > 8.6 else "determined")

for f in range(F0, F1):
    set_frame(f)
    sc.render.filepath = os.path.join(OUT, f"f{f:04d}.png")
    t0 = time.time(); bpy.ops.render.render(write_still=True)
    print("FRAME", f, round(time.time() - t0, 1), flush=True)
