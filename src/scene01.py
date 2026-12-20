"""
Test scene 01 - "What if you were 100x faster?"  (10 s, 1920x1080, 30 fps)

Shot list (camera grammar taken from the research playbook):
 S1 0.00-0.75  ECU face, push-in, blink -> determined         (cold open on the hero)
 S2 0.75-1.55  ground-level INSERT on the sneaker push-off, dust + cracks (prove the ability)
 S3 1.55-3.05  wide TRACKING shot, parallax street, crowd heads turn, afterimages
 S4 3.05-4.05  LOW ANGLE one-point perspective, hero charges at camera, dutch tilt
 S5 4.05-4.30  WHIP PAN transition (motion blur)
 S6 4.30-5.30  CLOSE-UP profile, speed blur, kinetic text "100x"
 S7 5.30-7.30  WIDE leap over a city bus with SPEED RAMP (slow-mo + push-in + front flip)
 S8 7.30-8.35  HIGH ANGLE landing, shock ring, cracks, camera shake, flash
 S9 8.35-10.0  MATCH CUT on the landing crouch -> hero shot, title card
"""
import math, random, sys, os
import skia
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from rig import (draw_character, Pose, View, HERO, VARIANTS, skeleton, Projector, mix_pose, lerp,
                 fill_paint, stroke_paint, col, INK)
from poses import run, smooth, ease_in, ease_out, CROUCH, LEAP, TUCK, LAND, HERO_STAND
from world import Street, Cam, to_screen, gy, W, H, rrect, ARCH, lin_grad, SKY
from props import draw_bus, draw_car, BUS_L
import fx

FPS = 30
DUR = 10.0
CUTS = [0.0, 0.75, 1.55, 3.05, 4.05, 4.30, 5.30, 7.30, 8.35, 10.0]
STREET = Street(seed=7)

HERO_D = 0.6          # hero lane depth (road) in side-view shots

def place(pose, view, joint, target):
    """shift view so that `joint` lands on screen `target`"""
    J = skeleton(pose); pr = Projector(J, view)
    x, y, _ = pr(J[joint])
    view.x += target[0] - x; view.y += target[1] - y
    return view

def joint_screen(pose, view, joint):
    J = skeleton(pose); pr = Projector(J, view)
    return pr(J[joint])

def shake(t, amp, seed=0, freq=27.0):
    return (amp * (math.sin(t * freq + seed) * 0.6 + math.sin(t * freq * 1.7 + seed * 3) * 0.4),
            amp * (math.cos(t * freq * 1.3 + seed) * 0.6 + math.sin(t * freq * 2.3 + seed * 5) * 0.4))

def afterimages(c, pose_fn, view_fn, t, n=3, dt=0.035, alpha=60):
    """speedster afterimages: earlier poses drawn translucent behind the hero"""
    for k in range(n, 0, -1):
        tt = t - k * dt
        c.saveLayerAlpha(None, int(alpha * (1 - k / (n + 1))))
        draw_character(c, pose_fn(tt), view_fn(tt), shadow=False)
        c.restore()

# =====================================================================
# S1  ECU face
# =====================================================================
def s1(c, t, T):
    u = t / T
    cam = Cam(x=500, zoom=0.9, y=-250)
    fx.blurred(c, lambda cc: STREET.draw_all(cc, cam, t, crowd=True), 16)
    # bokeh
    R = random.Random(4)
    for i in range(22):
        bx, by = R.uniform(0, W), R.uniform(0, H * 0.7)
        cc = [0xFFE07A, 0xFF8FB0, 0x8FE9FF][i % 3]
        c.drawCircle(bx + t * 20, by, R.uniform(30, 70), fill_paint(cc, 50))
    pose = Pose(expr="neutral", head_nod=2, look_x=0.4)
    if 0.12 < t < 0.22:
        pose.blink = math.sin((t - 0.12) / 0.10 * math.pi)
    if t >= 0.30:
        pose.expr = "determined"; pose.look_x = 1.0; pose.look_y = 0.1
    sc = lerp(8.4, 9.4, ease_out(u))
    v = View(scale=sc, yaw=28, pitch=4, roll=lerp(0, -3, u))
    place(pose, v, "head", (900 + lerp(0, -30, u), 600))
    draw_character(c, pose, v, shadow=False)
    # glint on the eye when he decides
    if 0.30 <= t <= 0.55:
        g = (t - 0.30) / 0.25
        a = int(255 * math.sin(g * math.pi))
        hx, hy, _ = joint_screen(pose, v, "head")
        gx, gy_ = hx + 235, hy - 10
        r = 60 * math.sin(g * math.pi)
        st = skia.Path(); st.moveTo(gx - r, gy_); st.lineTo(gx + r, gy_); st.moveTo(gx, gy_ - r); st.lineTo(gx, gy_ + r)
        c.drawPath(st, stroke_paint(0xFFFFFF, 6, a))
    if t > 0.45:
        fx.speed_lines(c, t, seed=2, n=10, alpha=int(110 * smooth((t - 0.45) / 0.3)), speed=3000, direction=-1)
    fx.vignette(c, 90)

# =====================================================================
# S2  ground-level insert: sneaker push-off
# =====================================================================
def ground_level_bg(c, t, shift=0.0):
    cam = Cam(x=1400 + shift, zoom=0.5, y=-560)
    fx.blurred(c, lambda cc: STREET.draw_all(cc, cam, t, crowd=True), 10)
    hz = 610
    # ground plane: sidewalk tiles converging to a vanishing point
    c.drawRect(skia.Rect(0, hz, W, H), fill_paint(0x8E90B8))
    sh = skia.Paint(Shader=lin_grad(0, hz, 0, H, [(0, 0x8E90B8), (1, 0xA6A8CF)]))
    c.drawRect(skia.Rect(0, hz, W, H), sh)
    vx = 960
    for i in range(-30, 31):
        x = vx + i * 260 - (shift * 0.8) % 260
        p = skia.Path(); p.moveTo(vx + (x - vx) * 0.05, hz); p.lineTo(x * 1.0 + (x - vx) * 2.5, H)
        c.drawPath(p, stroke_paint(0x7A7CA6, 3))
    for k in range(1, 9):
        y = hz + (H - hz) * (k / 8) ** 2.2
        c.drawPath(skia.Path().moveTo(0, y).lineTo(W, y) if False else _hline(y), stroke_paint(0x7A7CA6, 2 + k * 0.6))
    c.drawRect(skia.Rect(0, hz - 6, W, hz + 6), fill_paint(0x000000, 30))
    # pebbles / leaves for scale
    R = random.Random(8)
    for i in range(40):
        x = R.uniform(0, W); yy = hz + (H - hz) * R.random() ** 1.5
        s = 2 + (yy - hz) / 60
        c.drawCircle(x, yy, s * R.uniform(0.8, 1.6), fill_paint(0x6F7199))

def _hline(y):
    p = skia.Path(); p.moveTo(0, y); p.lineTo(W, y); return p

def s2(c, t, T):
    # story: stance phase (slow), push-off at 0.38 s, then he launches right
    PUSH = 0.38
    cs = (0, 0)
    if PUSH <= t <= PUSH + 0.25:
        cs = shake(t, 16 * (1 - (t - PUSH) / 0.25), 3)
    c.save(); c.translate(*cs)
    ground_level_bg(c, t)
    sc = 5.6
    gyl = 960
    if t < PUSH:
        ph = 0.58 + 0.17 * smooth(t / PUSH)
        pose, _ = run(ph)
        v = View(scale=sc, yaw=90)
        place(pose, v, "l_sole", (820, gyl - 12))
        J = skeleton(pose); pr = Projector(J, v)
    else:
        k = (t - PUSH)
        ph = 0.75 + k * 2.6
        pose, lift = run(ph)
        v = View(scale=sc, yaw=90)
        place(pose, v, "pelvis", (0, 0))
        base_x = 820 + 300 + k * 5200 + 2600 * k * k
        v0 = View(scale=sc, yaw=90)
        pose0, _ = run(0.75)
        place(pose0, v0, "l_sole", (820, gyl - 12))
        p0 = joint_screen(pose0, v0, "pelvis")
        v.x = p0[0] + (base_x - 1120) + 0; v.y = p0[1] - lift * sc * 0.6 - k * 380
        v.x += 0
    # crack decal under the push-off foot
    if t >= PUSH:
        a = min(1.0, (t - PUSH) / 0.05)
        R = random.Random(2)
        for i in range(9):
            ang = math.pi + R.uniform(-0.2, math.pi + 0.2)
            L = R.uniform(90, 260)
            p = skia.Path(); x0, y0 = 860, gyl
            p.moveTo(x0, y0)
            mx, my = x0 + math.cos(ang) * L * 0.5 + R.uniform(-20, 20), y0 + math.sin(ang) * L * 0.18
            p.lineTo(mx, my); p.lineTo(x0 + math.cos(ang) * L, y0 + math.sin(ang) * L * 0.3)
            c.drawPath(p, stroke_paint(0x4A4D78, 5, int(220 * a)))
    draw_character(c, pose, v, shadow=(t < PUSH))
    if t >= PUSH:
        age = t - PUSH
        fx.dust_burst(c, 860, gyl, age, seed=4, n=16, spread=520, size=80, life=0.45 + 0.2, dir_bias=(-220, -40))
        fx.debris(c, 860, gyl - 10, age, seed=5, n=14, spread=650, size=16, color=0x6F7199, g=2600)
        fx.speed_lines(c, t, seed=7, n=14, y0=150, y1=860, alpha=120, speed=6000, direction=-1)
    c.restore()
    fx.vignette(c, 80)

# =====================================================================
# S3  wide tracking shot along the street
# =====================================================================
V_RUN = 3600.0      # units / s
CAD = 3.1           # run cycles / s

def s3(c, t, T):
    u = t / T
    X0 = 1500
    hx = X0 + V_RUN * t
    lead = lerp(420, -260, smooth(u))        # hero overtakes the camera
    zoom = lerp(0.9, 0.8, u)
    cam = Cam(x=hx * 1.0 + lead, zoom=zoom, y=-240, roll=lerp(0, 1.5, u), shake=shake(t, 3, 1))
    # hero in its own depth: convert hero world x into a cam for depth HERO_D
    sx, sy = to_screen(cam, HERO_D, hx * HERO_D / 1.0 * (1 / HERO_D) * HERO_D, 0)
    STREET.draw_all(c, cam, 1.55 + t, hero_x=None, crowd=False)
    # crowd, heads tracking the hero
    hsx = W / 2 + (hx - cam.x) / HERO_D * 0 + (sx - 0)
    STREET.draw_crowd(c, cam, 1.55 + t, hero_x=sx, look=True)
    STREET.draw_lamps(c, cam, 1.55 + t)
    # parked car behind the hero lane (depth 0.7)
    for cx_ in (4200, 7900):
        px, py = to_screen(cam, 0.615, cx_, 0)
        draw_car(c, px, py, cam.zoom / 0.615, color=[0xE8475F, 0x3DDC97][cx_ % 2])

    def pose_at(tt):
        p, l = run(CAD * (1.55 + tt) % 1.0)
        return p
    def view_at(tt):
        hx_ = X0 + V_RUN * tt
        p, l = run(CAD * (1.55 + tt) % 1.0)
        x, y = to_screen(cam, HERO_D, hx_, -l)
        return View(x=x, y=y, scale=cam.zoom / HERO_D, yaw=74, roll=cam.roll)
    # wind-blown papers in his wake
    R = random.Random(21)
    for i in range(9):
        born = R.uniform(-0.2, T)
        age = t - born
        if age < 0 or age > 0.9:
            continue
        bx = X0 + V_RUN * born
        px, py = to_screen(cam, HERO_D, bx - 200 + age * 900 * R.uniform(0.3, 1.0), -200 - age * 600 * R.uniform(0.4, 1.0))
        c.save(); c.translate(px, py); c.rotate(age * 600 * R.uniform(-1, 1))
        c.drawPath(rrect(-18, -24, 18, 24, 3), fill_paint(0xF6F1E4, int(255 * (1 - age / 0.9))))
        c.restore()
    afterimages(c, pose_at, view_at, t, n=3, dt=0.03, alpha=70)
    v = view_at(t)
    draw_character(c, pose_at(t), v)
    fx.speed_lines(c, t, seed=11, n=14, y0=v.y - 330 * v.scale, y1=v.y - 20, x1=v.x - 60, alpha=150, length=(200, 700), speed=7000, direction=-1)
    STREET.draw_fg(c, cam, blur=20)

# =====================================================================
# S4  low angle, one-point perspective - hero charges the camera
# =====================================================================
F = 1150.0
HC = 110.0      # camera height (very low)
HZ = 740.0      # horizon y on screen
VPX = 960.0

def P3(x, y_up, z):
    z = max(1.0, z)
    return (VPX + F * x / z, HZ - F * (y_up - HC) / z, F / z)

def draw_facade_strip(c, side, z0, z1, t, cz):
    """shops on one side of the street, mapped onto a perspective plane"""
    X = 1050.0 * side
    Hh = 2200.0
    zn, zf = z0 - cz, z1 - cz
    if zf < 50:
        return
    zn = max(60.0, zn)
    u0 = (zn + cz) / ARCH; u1 = (zf + cz) / ARCH
    # texture rect -> screen quad
    src = [(u0, -Hh / ARCH), (u1, -Hh / ARCH), (u1, 0), (u0, 0)]
    a = P3(X, Hh, zn); b = P3(X, Hh, zf); cc = P3(X, 0, zf); d = P3(X, 0, zn)
    dst = [(a[0], a[1]), (b[0], b[1]), (cc[0], cc[1]), (d[0], d[1])]
    m = fx.quad_matrix(src, dst)
    c.save()
    clip = skia.Path(); clip.moveTo(*dst[0]); clip.lineTo(*dst[1]); clip.lineTo(*dst[2]); clip.lineTo(*dst[3]); clip.close()
    c.clipPath(clip, doAntiAlias=True)
    c.concat(m)
    for s in STREET.shops:
        if s["x"] + s["w"] < u0 or s["x"] > u1:
            continue
        # upper storeys
        c.drawRect(skia.Rect(s["x"], -Hh / ARCH, s["x"] + s["w"], -s["h"]), fill_paint(s["c"]))
        R = random.Random(s["seed"] * 7)
        for j in range(4):
            for i in range(3):
                wx = s["x"] + 40 + i * (s["w"] - 60) / 3
                wy = -s["h"] - 160 - j * 170
                if wy < -Hh / ARCH + 40:
                    continue
                c.drawPath(rrect(wx, wy, wx + (s["w"] - 60) / 3 - 40, wy + 110, 8),
                           fill_paint(0xFFD98A if R.random() < 0.5 else 0x2E3561))
        STREET.shop(c, s, t)
    c.restore()

def street_persp(c, t, cz):
    # sky
    c.drawRect(skia.Rect(0, 0, W, H), skia.Paint(Shader=lin_grad(0, -300, 0, HZ + 80, SKY)))
    # distant skyline at the vanishing point
    R = random.Random(3)
    for i in range(18):
        bx = VPX + (i - 9) * 70 + R.uniform(-20, 20)
        bh = R.uniform(60, 240)
        c.drawRect(skia.Rect(bx - 40, HZ - bh, bx + 40, HZ + 4), fill_paint(0x5E5797))
    # road + sidewalks
    def quad(x0, x1, z0, z1, color):
        pts = [P3(x0, 0, z0), P3(x1, 0, z0), P3(x1, 0, z1), P3(x0, 0, z1)]
        p = skia.Path(); p.moveTo(pts[0][0], pts[0][1])
        for q in pts[1:]:
            p.lineTo(q[0], q[1])
        p.close(); c.drawPath(p, fill_paint(color))
    quad(-1050, 1050, 40, 60000, 0x464A73)
    quad(-1050, -760, 40, 60000, 0x8E90B8)
    quad(760, 1050, 40, 60000, 0x8E90B8)
    quad(-770, -740, 40, 60000, 0xB9BAD8)
    quad(740, 770, 40, 60000, 0xB9BAD8)
    # lane dashes moving towards camera
    for k in range(40):
        z = k * 700 - (cz % 700)
        if z - 0 < 60:
            continue
        quad(-14, 14, z, z + 320, 0xE9E3C8)
    # facades
    for side in (-1, 1):
        draw_facade_strip(c, side, -2000, 30000, t, cz)
    # string lights crossing the street
    for k in range(14):
        z = 900 + k * 1500 - cz
        if z < 150:
            continue
        pts = []
        for q in range(15):
            uu = q / 14
            x = lerp(-1050, 1050, uu); y = 1500 - 260 * math.sin(math.pi * uu)
            pts.append(P3(x, y, z))
        p = skia.Path(); p.moveTo(pts[0][0], pts[0][1])
        for q in pts[1:]:
            p.lineTo(q[0], q[1])
        c.drawPath(p, stroke_paint(0x2A2C55, max(1.0, 4 * pts[0][2])))
        for q, pp in enumerate(pts[1:-1]):
            bc = [0xFFE07A, 0xFF8FB0, 0x8FE9FF, 0xB6FF6A][q % 4]
            c.drawCircle(pp[0], pp[1] + 14 * pp[2], 40 * pp[2], fill_paint(bc, 70))
            c.drawCircle(pp[0], pp[1] + 14 * pp[2], 16 * pp[2], fill_paint(bc))
    # lamp posts
    for k in range(12):
        z = 600 + k * 1800 - cz
        if z < 120:
            continue
        for side in (-1, 1):
            x = 860 * side
            a = P3(x, 0, z); b = P3(x, 1200, z)
            c.drawPath(_seg(a, b), stroke_paint(0x2A2F4F, max(2, 26 * a[2])))
            hd = P3(x - 120 * side, 1230, z)
            c.drawCircle(hd[0], hd[1], 120 * a[2], fill_paint(0xFFD88A, 60))
            c.drawCircle(hd[0], hd[1], 40 * a[2], fill_paint(0xFFE7A8))
    # sidewalk crowd (small, looking at the hero)
    R = random.Random(17)
    for k in range(16):
        z = 1300 + k * 1100 - cz
        if z < 200:
            continue
        side = -1 if k % 2 else 1
        x = 900 * side
        g = P3(x, 0, z)
        o = VARIANTS[list(VARIANTS.keys())[k % 6]]
        draw_character(c, Pose(expr="surprised", head_yaw=-side * 40), View(x=g[0], y=g[1], scale=g[2], yaw=-side * 50), outfit=o, shadow_alpha=40)

def _seg(a, b):
    p = skia.Path(); p.moveTo(a[0], a[1]); p.lineTo(b[0], b[1]); return p

def s4(c, t, T):
    u = t / T
    cz = 4000 + 1500 * t     # camera dolly
    roll = lerp(-3, -8, u)
    c.save()
    c.translate(W / 2, H / 2); c.rotate(roll); c.scale(1.06, 1.06); c.translate(-W / 2, -H / 2)
    street_persp(c, 3.05 + t, cz)
    # hero approaching: distance relative to camera
    zrel = lerp(2300, 260, u ** 1.25)
    pose, lift = run(CAD * (3.05 + t) % 1.0)
    pose.head_nod = -4
    g = P3(0, lift, zrel)
    v = View(x=g[0], y=g[1], scale=g[2], yaw=8, pitch=lerp(6, 14, u), persp=0.0007)
    # afterimages trail away from camera (further back = smaller)
    for k in (3, 2, 1):
        zz = zrel + k * 260
        gg = P3(0, 0, zz)
        c.saveLayerAlpha(None, int(70 * (1 - k / 4)))
        draw_character(c, pose, View(x=gg[0], y=gg[1], scale=gg[2], yaw=8, pitch=v.pitch, persp=0.0007), shadow=False)
        c.restore()
    draw_character(c, pose, v)
    fx.radial_lines(c, VPX, HZ - 200, t, n=36, r0=500, alpha=int(80 + 60 * u))
    c.restore()
    fx.vignette(c, 100)

# =====================================================================
# S6  close-up profile
# =====================================================================
def s6(c, t, T):
    u = t / T
    hx = 9000 + V_RUN * t
    cam = Cam(x=hx, zoom=0.8, y=-260)
    fx.blurred(c, lambda cc: STREET.draw_all(cc, cam, 4.3 + t, crowd=True), 70, 4)
    fx.speed_lines(c, t, seed=31, n=34, alpha=170, speed=9000, direction=-1, length=(400, 1200), width=(3, 12))
    pose, lift = run(CAD * (4.3 + t) % 1.0)
    pose.expr = "focused"
    v = View(scale=lerp(4.6, 4.9, u), yaw=64)
    cs = shake(t, 6, 7, 20)
    place(pose, v, "head", (1180 + cs[0], 330 + cs[1] - lift * 1.5))
    draw_character(c, pose, v, shadow=False)
    # wind ribbons over the head
    for k in range(4):
        y = 180 + k * 120 + 20 * math.sin(t * 9 + k)
        p = skia.Path(); p.moveTo(900 - k * 40, y); p.cubicTo(600, y - 30, 400, y + 30, 0, y)
        c.drawPath(p, stroke_paint(0xFFFFFF, 5, 120))
    # kinetic text
    fx.kinetic_text(c, "100x", 470, 690, 230, t - 0.12, fill=0xFFC93C, rot=-7)
    fx.kinetic_text(c, "SPEED", 470, 880, 120, t - 0.26, fill=0xFFFFFF, rot=-7)
    fx.vignette(c, 90)

# =====================================================================
# S7  bus leap with speed ramp
# =====================================================================
BUS_X = 22000.0
TO_S = 0.30          # takeoff (story time)
FLIGHT = 0.92        # flight duration (story time)
APEX = 760.0

def speed(tau):
    if tau < 0.40:
        return 1.0
    if tau < 0.62:
        return lerp(1.0, 0.16, smooth((tau - 0.40) / 0.22))
    if tau < 1.30:
        return 0.16
    if tau < 1.50:
        return lerp(0.16, 1.0, smooth((tau - 1.30) / 0.20))
    return 1.0

_ST = None
def story_time(tau):
    global _ST
    if _ST is None:
        n = 4000; dt = 2.2 / n
        acc = [0.0]
        for i in range(n):
            acc.append(acc[-1] + speed(i * dt) * dt)
        _ST = (dt, acc)
    dt, acc = _ST
    i = min(len(acc) - 1, int(tau / dt))
    return acc[i]

def leap_state(s):
    """hero state at story time s -> (x, height, pose, roll)"""
    x0 = BUS_X - 1500
    x = x0 + V_RUN * s
    if s < TO_S:
        pose, lift = run(CAD * (5.3 + s) % 1.0)
        return x, lift, pose, 0.0, True
    uu = (s - TO_S) / FLIGHT
    h = 4 * APEX * uu * (1 - uu)
    if uu < 0.18:
        pose = mix_pose(LEAP, TUCK, smooth(uu / 0.18))
    elif uu < 0.70:
        pose = TUCK
    else:
        pose = mix_pose(TUCK, LAND, smooth((uu - 0.70) / 0.25))
    pose.expr = "joy" if 0.3 < uu < 0.7 else pose.expr
    roll = 360 * smooth((uu - 0.12) / 0.66)
    return x, h, pose, roll, False

def s7(c, t, T):
    s = story_time(t)
    x, h, pose, roll, ground = leap_state(s)
    slow = 1.0 - (speed(t) - 0.16) / 0.84     # 0 normal .. 1 slow-mo
    zoom = lerp(0.42, 0.70, smooth((t - 0.40) / 0.55)) if t < 1.35 else lerp(0.70, 0.44, smooth((t - 1.35) / 0.35))
    # vertical follow: keep the body centre around y=470 (ground at rest)
    target = 560 - 240 * smooth(h / 400)
    camy = HERO_D * (gy(HERO_D) - (h + 170) / HERO_D - (H / 2) - (target - H / 2) / zoom)
    cam = Cam(x=x + 120, zoom=zoom, y=max(camy, -260) if h < 1 else camy, roll=lerp(0, 4, slow))
    STREET.draw_all(c, cam, 5.3 + s, crowd=False)
    hx_screen = to_screen(cam, HERO_D, x, -h - 160)
    STREET.draw_crowd(c, cam, 5.3 + s, hero_x=hx_screen[0], look=True)
    STREET.draw_lamps(c, cam, 5.3 + s)
    bx, by = to_screen(cam, HERO_D + 0.01, BUS_X, 0)
    draw_bus(c, bx, by, cam.zoom / (HERO_D + 0.01), 5.3 + s, look_at=hx_screen)
    # hero shadow on the road (only when not over the bus)
    gx, gyy = to_screen(cam, HERO_D, x, 0)
    if not (BUS_X - 50 < x < BUS_X + BUS_L + 50):
        r = 70 * cam.zoom / HERO_D * max(0.35, 1 - h / 1600)
        c.drawOval(skia.Rect(gx - r, gyy - r * 0.16, gx + r, gyy + r * 0.16), fill_paint(0x10142A, 60))
    px, py = to_screen(cam, HERO_D, x, -h)
    if ground:
        v = View(x=px, y=py, scale=cam.zoom / HERO_D, yaw=74, roll=cam.roll)
        draw_character(c, pose, v)
        fx.speed_lines(c, t, seed=41, n=10, y0=py - 300 * v.scale, y1=py, x1=px - 50, alpha=140, speed=7000, direction=-1)
    else:
        # flight: rotate about the body centre (pelvis), lifted to body height
        v = View(x=px, y=py - 170 * cam.zoom / HERO_D, scale=cam.zoom / HERO_D, yaw=82, roll=roll + cam.roll, ground_anchor=False)
        # motion trail arcs
        for k in range(1, 6):
            s2_ = s - k * 0.025 * (0.3 + speed(t))
            if s2_ < TO_S:
                break
            x2, h2, _, _, _ = leap_state(s2_)
            qx, qy = to_screen(cam, HERO_D, x2, -h2 - 170)
            c.drawCircle(qx, qy, 46 * cam.zoom / HERO_D * (1 - k / 7), fill_paint(0xFFFFFF, int(70 * (1 - k / 6))))
        draw_character(c, pose, v, shadow=False)
    if s >= TO_S and s < TO_S + 0.4:
        ax, ay = to_screen(cam, HERO_D, BUS_X - 1500 + V_RUN * TO_S, 0)
        fx.dust_burst(c, ax, ay, s - TO_S, seed=9, n=12, spread=300 * cam.zoom / HERO_D, size=50 * cam.zoom / HERO_D, life=0.4)
    # slow-mo frame: letterbox bars + desaturate overlay
    if slow > 0.01:
        bar = int(70 * slow)
        c.drawRect(skia.Rect(0, 0, W, bar), fill_paint(0x0B0C1E))
        c.drawRect(skia.Rect(0, H - bar, W, H), fill_paint(0x0B0C1E))
        c.drawRect(skia.Rect(0, 0, W, H), fill_paint(0x1A1840, int(40 * slow)))
    fx.vignette(c, int(90 + 60 * slow))

# =====================================================================
# S8  high angle landing
# =====================================================================
def topdown_ground(c, t, cx, cy, sc):
    """road seen from above at an angle: drawn flat, mapped with a homography"""
    src = [(-3000, -2600), (3000, -2600), (3000, 2600), (-3000, 2600)]
    # high camera: far edge (top) narrower
    dst = [(cx - 1900 * sc, cy - 1150 * sc), (cx + 1900 * sc, cy - 1150 * sc),
           (cx + 3300 * sc, cy + 1250 * sc), (cx - 3300 * sc, cy + 1250 * sc)]
    m = fx.quad_matrix(src, dst)
    c.save(); c.concat(m)
    c.drawRect(skia.Rect(-3000, -2600, 3000, 2600), fill_paint(0x464A73))
    R = random.Random(5)
    for i in range(260):   # asphalt speckle
        x, y = R.uniform(-3000, 3000), R.uniform(-2600, 2600)
        c.drawCircle(x, y, R.uniform(4, 12), fill_paint([0x3D4168, 0x555A84][i % 2]))
    # crosswalk stripes
    for k in range(-6, 7):
        c.drawPath(rrect(k * 380 - 120, -1500, k * 380 + 120, -620, 16), fill_paint(0xE9E3C8, 230))
    # lane line + arrow
    c.drawPath(rrect(-40, -80, 40, 2600, 20), fill_paint(0xE9E3C8, 200))
    ar = skia.Path(); ar.moveTo(900, 1200); ar.lineTo(1100, 800); ar.lineTo(1300, 1200); ar.lineTo(1180, 1200); ar.lineTo(1180, 1700); ar.lineTo(1020, 1700); ar.lineTo(1020, 1200); ar.close()
    c.drawPath(ar, fill_paint(0xE9E3C8, 200))
    # manhole
    c.drawCircle(-1100, 700, 260, fill_paint(0x3A3D60)); c.drawCircle(-1100, 700, 260, stroke_paint(0x2A2C55, 16))
    for k in range(-4, 5):
        c.drawPath(_seg((-1300, 700 + k * 45), (-900, 700 + k * 45)), stroke_paint(0x2E3150, 10))
    # leaves
    for i in range(30):
        x, y = R.uniform(-2800, 2800), R.uniform(-2400, 2400)
        c.save(); c.translate(x, y); c.rotate(R.uniform(0, 360))
        c.drawOval(skia.Rect(-40, -18, 40, 18), fill_paint([0xE8A23B, 0xC9673A, 0x7DBF6A][i % 3]))
        c.restore()
    # curb + sidewalk at bottom
    c.drawRect(skia.Rect(-3000, 2050, 3000, 2140), fill_paint(0xB9BAD8))
    c.drawRect(skia.Rect(-3000, 2140, 3000, 2600), fill_paint(0x8E90B8))
    c.restore()
    return m

def s8(c, t, T):
    LANDT = 0.22
    cs = (0, 0)
    if t > LANDT:
        cs = shake(t, 26 * max(0.0, 1 - (t - LANDT) / 0.45), 11, 33)
    c.save(); c.translate(*cs)
    zoom = lerp(1.0, 1.06, t / T)
    c.translate(W / 2, H / 2); c.scale(zoom, zoom); c.translate(-W / 2, -H / 2)
    m = topdown_ground(c, t, 960, 560, 0.42)
    gx, gyy = 960, 640
    sc = 1.55
    if t < LANDT:
        k = t / LANDT
        pose = mix_pose(mix_pose(TUCK, LAND, 0.6), LAND, k)
        hgt = (1 - k) ** 1.6 * 900
        v = View(x=gx, y=gyy - hgt * sc * 0.55, scale=sc * (1 + 0.25 * (1 - k)), yaw=60, pitch=-38)
        # shadow grows as he falls
        r = 70 * sc * (0.5 + 0.5 * k)
        c.drawOval(skia.Rect(gx - r, gyy - r * 0.45, gx + r, gyy + r * 0.45), fill_paint(0x10142A, int(40 + 60 * k)))
        draw_character(c, pose, v, shadow=False)
    else:
        age = t - LANDT
        # cracks spread from the impact
        R = random.Random(13)
        cr = min(1.0, age / 0.08)
        for i in range(12):
            ang = R.uniform(0, 2 * math.pi)
            L = R.uniform(180, 420) * cr
            p = skia.Path(); p.moveTo(gx, gyy)
            for q in range(1, 4):
                rr = L * q / 3
                p.lineTo(gx + math.cos(ang + R.uniform(-0.15, 0.15)) * rr, gyy + math.sin(ang + R.uniform(-0.15, 0.15)) * rr * 0.5)
            c.drawPath(p, stroke_paint(0x24264A, 7))
        c.drawOval(skia.Rect(gx - 120, gyy - 50, gx + 120, gyy + 50), fill_paint(0x2E3158, 160))
        fx.shock_ring(c, gx, gyy, age, life=0.45, r1=900, flat=0.48, width=34)
        fx.shock_ring(c, gx, gyy, age - 0.06, life=0.5, r1=700, flat=0.48, width=18, color=0xFFE9A8)
        sq = 1.0 - 0.12 * math.exp(-age * 18) * math.cos(age * 40)
        pose = LAND
        pose = Pose(**{**LAND.__dict__, "squash": sq})
        v = View(x=gx, y=gyy, scale=sc, yaw=60, pitch=-38)
        draw_character(c, pose, v)
        fx.dust_burst(c, gx, gyy, age, seed=21, n=20, spread=640, size=62, life=0.8, flat=0.5)
        fx.debris(c, gx, gyy, age, seed=22, n=18, spread=700, size=18, color=0x3A3D60, g=2400, life=0.8)
    c.restore()
    if LANDT <= t < LANDT + 0.06:
        fx.flash(c, 0.85 * (1 - (t - LANDT) / 0.06))
    fx.vignette(c, 110)

# =====================================================================
# S9  hero shot + title
# =====================================================================
def s9(c, t, T):
    u = t / T
    cam = Cam(x=BUS_X + BUS_L + 2600, zoom=0.75, y=-260)
    def bg(cc):
        STREET.draw_all(cc, cam, 8.35 + t, crowd=True)
        bx, by = to_screen(cam, HERO_D + 0.01, BUS_X + 400, 0)
        draw_bus(cc, bx, by, cam.zoom / (HERO_D + 0.01), 8.35 + t)
    fx.blurred(c, bg, 9)
    c.drawRect(skia.Rect(0, 0, W, H), fill_paint(0x14123A, 40))
    # ground in front
    c.drawRect(skia.Rect(0, 985, W, H), skia.Paint(Shader=lin_grad(0, 985, 0, H, [(0, 0x464A73), (1, 0x3A3D63)])))
    k = smooth(t / 0.55)
    pose = mix_pose(LAND, HERO_STAND, k)
    pose.expr = "determined" if t < 0.5 else "smirk"
    if 0.95 < t < 1.05:
        pose.blink = math.sin((t - 0.95) / 0.1 * math.pi)
    pose.head_yaw = lerp(10, -18, smooth((t - 0.4) / 0.4))
    pose.look_x = lerp(0.2, -0.5, smooth((t - 0.4) / 0.4))
    sc = lerp(2.25, 2.4, u)
    v = View(x=1330, y=1010, scale=sc, yaw=lerp(55, 28, k), pitch=6)
    draw_character(c, pose, v)
    # settling dust
    fx.dust_burst(c, 1330, 1010, t + 0.35, seed=61, n=16, spread=760, size=80, life=1.25, flat=0.25)
    # title
    fx.kinetic_text(c, "WHAT IF", 560, 330, 210, t - 0.55, fill=0xFFFFFF, rot=-5)
    fx.kinetic_text(c, "YOU WERE", 560, 520, 104, t - 0.75, fill=0xFFFFFF, rot=-5)
    fx.kinetic_text(c, "100x FASTER?", 560, 650, 138, t - 0.88, fill=0xFFC93C, rot=-5)
    # channel bug
    if t > 1.15:
        a = smooth((t - 1.15) / 0.25)
        logo(c, 1560, 110, 1.3 * a)
    fx.vignette(c, 90)

def logo(c, x, y, s):
    """placeholder wordmark bug: round white head + orbit dot + RUVO (placeholder)"""
    if s <= 0.01:
        return
    c.save(); c.translate(x, y); c.scale(s, s)
    c.drawCircle(-170, 0, 44, fill_paint(0xFFFFFF)); c.drawCircle(-170, 0, 44, stroke_paint(INK, 7))
    c.drawCircle(-182, -4, 6, fill_paint(INK)); c.drawCircle(-160, -4, 6, fill_paint(INK))
    orb = skia.Path(); orb.addOval(skia.Rect(-66, -18, 66, 18))
    c.save(); c.translate(-170, 6); c.rotate(-18); c.drawPath(orb, stroke_paint(0xFF6B35, 6)); c.restore()
    fx.kinetic_text(c, "RUVO", -100, 0, 58, 10, fill=0xFFFFFF, rot=0, shadow=False, align="left")
    c.restore()

# =====================================================================
def whip(c, t, T, frame_a, frame_b):
    """whip pan: A slides out left, B slides in from right, heavy horizontal blur"""
    u = smooth(t / T)
    blur = 120 * math.sin(u * math.pi) + 10
    pa = skia.Paint(ImageFilter=skia.ImageFilters.Blur(blur, 2, skia.TileMode.kClamp))
    off = -u * W * 1.0
    c.drawImage(frame_a, off, 0, skia.SamplingOptions(), pa)
    c.drawImage(frame_b, off + W, 0, skia.SamplingOptions(), pa)
    fx.speed_lines(c, t, seed=71, n=40, alpha=int(140 * math.sin(u * math.pi)), speed=12000, length=(500, 1500))

SHOTS = [s1, s2, s3, s4, None, s6, s7, s8, s9]

def render_frame(t):
    surf = fx.surface(); c = surf.getCanvas(); c.clear(skia.Color(20, 18, 50))
    i = max(k for k in range(len(CUTS) - 1) if CUTS[k] <= t)
    t0, t1 = CUTS[i], CUTS[i + 1]
    if SHOTS[i] is None:
        sa = fx.surface(); s4(sa.getCanvas(), CUTS[4] - CUTS[3] - 1e-3, CUTS[4] - CUTS[3])
        sb = fx.surface(); s6(sb.getCanvas(), 0.0, CUTS[6] - CUTS[5])
        whip(c, t - t0, t1 - t0, sa.makeImageSnapshot(), sb.makeImageSnapshot())
    else:
        SHOTS[i](c, t - t0, t1 - t0)
    return surf

if __name__ == "__main__":
    import subprocess
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "out", "scene01_silent.mp4")
    only = sys.argv[2] if len(sys.argv) > 2 else None
    n = int(DUR * FPS)
    if only == "stills":
        for tt in [float(x) for x in sys.argv[3].split(",")]:
            render_frame(tt).makeImageSnapshot().save(f"/tmp/still_{tt:05.2f}.png")
        sys.exit(0)
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-pix_fmt", "yuv420p", out],
                         stdin=subprocess.PIPE)
    for f in range(n):
        t = f / FPS
        img = render_frame(t).makeImageSnapshot()
        arr = img.toarray(colorType=skia.kRGBA_8888_ColorType)
        p.stdin.write(arr.tobytes())
        if f % 30 == 0:
            print("frame", f, flush=True)
    p.stdin.close(); p.wait()
    print("wrote", out)
