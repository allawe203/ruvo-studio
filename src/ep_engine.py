"""Reusable shot engines for long episodes (same rig, same world, same style)."""
import math, random, json, os
import numpy as np
import skia, soundfile as sf
from rig import (draw_character, Pose, View, HERO, VARIANTS, skeleton, Projector, mix_pose, lerp,
                 fill_paint, stroke_paint, col, INK)
from poses import run, run_front, smooth, ease_in, ease_out, LEAP, TUCK, LAND, HERO_STAND, WAVE, CROUCH
from world import Street, Cam, to_screen, gy, W, H, rrect, ARCH, lin_grad, PALETTES, apply_tint
from props import draw_bus, BUS_L, BUS_H
import fx
import assets as A

HERE = os.path.dirname(os.path.abspath(__file__))
VO = os.path.join(HERE, "..", "work", "vo")
FPS = 30
HERO_D = 0.6
GAP = 950.0           # 5 m between buses / hero (1 m ~ 190 units)
PITCH = BUS_L + GAP   # bus spacing in a following line

# ------------------------------------------------------------------ timeline
class Timeline:
    def __init__(self, tokens, meta):
        self.start, self.end = {}, {}
        self.items = []
        t = 0.6
        for tok in tokens:
            if isinstance(tok, tuple):          # ("gap", seconds)
                t += tok[1]
                continue
            m = meta[tok]
            self.start[tok] = t
            self.end[tok] = t + m["dur"]
            self.items.append((tok, t, m))
            t += m["dur"] + m["pause"]
        self.total = t + 0.3

    def S(self, lid, off=0.0):
        return self.start[lid] + off

    def E(self, lid, off=0.0):
        return self.end[lid] + off

# ------------------------------------------------------------------ lip sync
class LipSync:
    def __init__(self, tl):
        self.env = {}
        self.tl = tl
        for lid, t0, m in tl.items:
            x, sr = sf.read(os.path.join(VO, f"{lid}.wav"))
            hop = sr // FPS
            n = len(x) // hop + 1
            e = np.array([np.sqrt(np.mean(x[i * hop:(i + 1) * hop] ** 2)) if i * hop < len(x) else 0 for i in range(n)])
            e = e / (e.max() + 1e-9)
            self.env[lid] = (t0, e, m["speaker"])

    def mouth(self, speaker, t):
        for lid, (t0, e, spk) in self.env.items():
            if spk == speaker and t0 <= t < t0 + len(e) / FPS:
                i = int((t - t0) * FPS)
                v = e[i] if i < len(e) else 0
                return float(min(1.0, max(0.0, (v - 0.12) * 1.6)))
        return 0.0

# ------------------------------------------------------------------ helpers
def walk(phase, expr="neutral"):
    p, _ = run(phase, 0.42, expr)
    p.l_el = p.r_el = 35; p.lean = 4; p.head_nod = 0
    return p, 0.0

def shake(t, amp, seed=0, freq=27.0):
    return (amp * (math.sin(t * freq + seed) * 0.6 + math.sin(t * freq * 1.7 + seed * 3) * 0.4),
            amp * (math.cos(t * freq * 1.3 + seed) * 0.6 + math.sin(t * freq * 2.3 + seed * 5) * 0.4))

def place(pose, view, joint, target):
    J = skeleton(pose); pr = Projector(J, view)
    x, y, _ = pr(J[joint])
    view.x += target[0] - x; view.y += target[1] - y
    return view

def sit_pose(expr="neutral"):
    return Pose(expr=expr, l_hip=88, r_hip=86, l_knee=88, r_knee=92, l_ank=0, r_ank=0, l_sh=20, r_sh=24, l_el=40, r_el=45, lean=6)

# ------------------------------------------------------------------ overlays
def counter(c, n, t_since, x=W - 60, y=70, label="BUSES"):
    """top-right counter badge: bus icon + number, pops when it changes"""
    pop = 1 + 0.25 * math.exp(-t_since * 10) * math.cos(t_since * 25) if 0 <= t_since < 0.6 else 1.0
    txt = f"{n:,}"
    c.save(); c.translate(x, y); c.scale(pop, pop)
    w = 120 + 36 * len(txt) + 40
    c.drawPath(rrect(-w, -45, 0, 45, 45), fill_paint(0x1B1F33, 210))
    c.drawPath(rrect(-w + 18, -24, -w + 88, 24, 10), fill_paint(A.BUS_BLUE)); c.drawPath(rrect(-w + 18, -24, -w + 88, 24, 10), stroke_paint(0xFFFFFF, 3))
    c.drawRect(skia.Rect(-w + 26, -16, -w + 80, -2), fill_paint(0xBFE7FF))
    fx.kinetic_text(c, txt, -w + 110, 2, 62, 10, fill=0xFFC93C, outline=0x1B1F33, rot=0, shadow=False, align="left")
    c.restore()

def chapter(c, text, age, x=70, y=90):
    if age < 0:
        return
    out = age - 2.2 if age > 2.2 else None
    fx.kinetic_text(c, text, x, y, 64, age, fill=0xFFFFFF, rot=-3, align="left", out_age=out)

def badge(c, text, age, x=W / 2, y=150, size=70, fill=0xFFC93C, dur=99):
    if age < 0 or age > dur:
        return
    fx.kinetic_text(c, text, x, y, size, age, fill=fill, rot=-4, out_age=(age - dur + 0.15) if age > dur - 0.15 else None)

# ------------------------------------------------------------------ SIDE STREET engine
_STREETS = {}
def street(tod, seed=7):
    k = (tod, seed)
    if k not in _STREETS:
        _STREETS[k] = Street(seed=seed, tod=tod, x1=60000)
    return _STREETS[k]

def side_scene(c, t, tg, cfg, lips=None):
    """cfg keys: tod, cam(x,zoom,y,roll,shake), hero dict, buses list, extras list, blur, crowd"""
    st = street(cfg.get("tod", "morning"), cfg.get("seed", 7))
    cam = cfg["cam"]
    def draw_bg(cc):
        st.draw_sky(cc, cam, tg); st.draw_far(cc, cam); st.draw_birds(cc, cam, tg); st.draw_mid(cc, cam, tg)
        st.draw_shops(cc, cam, tg); st.draw_ground(cc, cam)
        if cfg.get("crowd", True):
            st.draw_crowd(cc, cam, tg, hero_x=cfg.get("hero_sx"), look=True)
        st.draw_lamps(cc, cam, tg)
        apply_tint(cc, st.tod)
    if cfg.get("blur"):
        fx.blurred(c, draw_bg, cfg["blur"])
    else:
        draw_bg(c)
    s_d = cam.zoom / HERO_D
    # buses (behind the hero lane, drawn first)
    for b in cfg.get("buses", []):
        bx, by = to_screen(cam, HERO_D + 0.01, b["x"], 0)
        c.save()
        if b.get("kneel", 0) > 0:
            c.translate(bx, by); c.rotate(2.2 * b["kneel"]); c.translate(-bx, -by)
        if b.get("bounce", 0):
            c.translate(0, -abs(math.sin(tg * 30)) * 6 * b["bounce"] * s_d)
        draw_bus(c, bx, by, cam.zoom / (HERO_D + 0.01), tg, look_at=b.get("look"), seed=b.get("seed", 11))
        if b.get("number"):
            nx_, ny_ = to_screen(cam, HERO_D + 0.01, b["x"] + BUS_L - 300, -560)
            fx.kinetic_text(c, b["number"], nx_, ny_, 46 * s_d, 10, fill=0xFFB84D, outline=0x1E2140, rot=0, shadow=False)
        if b.get("brake", 0) > 0:
            rx, ry = to_screen(cam, HERO_D + 0.01, b["x"] + 20, -250)
            gl = skia.Paint(Color=col(0xFF3B4E, int(200 * b["brake"])), AntiAlias=True, MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 25))
            c.drawCircle(rx, ry, 60 * s_d, gl)
        if b.get("ad"):
            ax, ay = to_screen(cam, HERO_D + 0.01, b["x"] + b.get("ad_x", 300), -120)
            c.drawPath(rrect(ax, ay - 60 * s_d, ax + 900 * s_d, ay + 20 * s_d, 14 * s_d), fill_paint(0xE8475F))
            fx.kinetic_text(c, b["ad"], ax + 450 * s_d, ay - 20 * s_d, 56 * s_d, 10, fill=0xFFFFFF, outline=0xA02539, rot=0, shadow=False)
        c.restore()
    for e in cfg.get("elephants", []):
        ex, ey = to_screen(cam, HERO_D + 0.01, e["x"], 0)
        A.draw_elephant(c, ex, ey, cam.zoom / HERO_D * e.get("s", 1.0), tg, e.get("tiptoe", 1.0))
    # extra characters
    for e in sorted(cfg.get("extras", []), key=lambda e: -e.get("d", HERO_D)):
        d = e.get("d", HERO_D)
        ex, ey = to_screen(cam, d, e["x"], -e.get("lift", 0))
        p = e["pose"]
        if lips and e.get("spk"):
            p.mouth = lips.mouth(e["spk"], tg)
        draw_character(c, p, View(x=ex, y=ey, scale=cam.zoom / d * e.get("s", 1.0), yaw=e.get("yaw", 0), roll=cam.roll), outfit=e.get("outfit", HERO))
    h = cfg.get("hero")
    if h:
        hx, hy = to_screen(cam, HERO_D, h["x"], -h.get("lift", 0))
        p = h["pose"]
        if lips:
            p.mouth = lips.mouth("Y", tg)
        if h.get("after"):
            for k in range(3, 0, -1):
                ax_, ay_ = to_screen(cam, HERO_D, h["x"] - k * h["after"], -h.get("lift", 0))
                c.saveLayerAlpha(None, int(60 * (1 - k / 4)))
                draw_character(c, p, View(x=ax_, y=ay_, scale=s_d, yaw=h.get("yaw", 74)), shadow=False)
                c.restore()
        draw_character(c, p, View(x=hx, y=hy, scale=s_d * h.get("s", 1.0), yaw=h.get("yaw", 74), roll=cam.roll, pitch=h.get("pitch", 0)))
        if h.get("lines"):
            fx.speed_lines(c, tg, seed=5, n=10, y0=hy - 330 * s_d, y1=hy, x1=hx - 40, alpha=130, speed=6000, direction=-1)
    if cfg.get("fg", False):
        st.draw_fg(c, cam, blur=18)

# ------------------------------------------------------------------ PERSPECTIVE street engine (one point)
F = 1150.0; HC = 160.0; HZ = 640.0; VPX = 960.0
def P3(x, y_up, z, hz=HZ, hc=HC):
    z = max(1.0, z)
    return (VPX + F * x / z, hz - F * (y_up - hc) / z, F / z)

def persp_scene(c, t, tg, cfg, lips=None):
    """hero toward camera; buses (front view) behind him; tod palette"""
    from scene01 import draw_facade_strip, STREET as S1
    tod = cfg.get("tod", "noon")
    hz = cfg.get("hz", HZ); hc = cfg.get("hc", HC)
    cz = cfg.get("cz", 4000.0)
    roll = cfg.get("roll", 0.0)
    c.save(); c.translate(W / 2, H / 2); c.rotate(roll); c.scale(1.08, 1.08); c.translate(-W / 2, -H / 2)
    c.drawRect(skia.Rect(-200, -200, W + 200, H + 200), skia.Paint(Shader=lin_grad(0, -300, 0, hz + 80, PALETTES[tod]["sky"])))
    import scene01
    old = (scene01.HZ, scene01.HC); scene01.HZ, scene01.HC = hz, hc
    S1.tod = tod
    def quad(x0, x1, z0, z1, color):
        pts = [P3(x0, 0, z0, hz, hc), P3(x1, 0, z0, hz, hc), P3(x1, 0, z1, hz, hc), P3(x0, 0, z1, hz, hc)]
        p = skia.Path(); p.moveTo(pts[0][0], pts[0][1])
        for q in pts[1:]:
            p.lineTo(q[0], q[1])
        p.close(); c.drawPath(p, fill_paint(color))
    R = random.Random(3)
    for i in range(18):
        bx = VPX + (i - 9) * 70
        bh = R.uniform(60, 240)
        c.drawRect(skia.Rect(bx - 40, hz - bh, bx + 40, hz + 4), fill_paint(0x6E7AA6 if tod != "sunset" else 0x5E5797))
    quad(-1050, 1050, 40, 60000, 0x464A73)
    quad(-1050, -760, 40, 60000, 0x8E90B8); quad(760, 1050, 40, 60000, 0x8E90B8)
    for k in range(40):
        z = k * 700 - (cz % 700)
        if z > 60:
            quad(-14, 14, z, z + 320, 0xE9E3C8)
    for side in (-1, 1):
        draw_facade_strip(c, side, -2000, 30000, tg, cz)
    # v2: distance fog at the vanishing point so the street reads deep
    hcol = PALETTES[tod]["sky"][-1][1]
    c.drawCircle(VPX, hz - 60, 700, skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeRadial(
        skia.Point(VPX, hz - 60), 700, [col(hcol, 170), col(hcol, 60), col(hcol, 0)], [0.0, 0.35, 1.0])))
    for k in range(14):
        z = 900 + k * 1500 - cz % 1500
        if z < 150:
            continue
        pts = [P3(lerp(-1050, 1050, q / 14), 1500 - 260 * math.sin(math.pi * q / 14), z, hz, hc) for q in range(15)]
        p = skia.Path(); p.moveTo(pts[0][0], pts[0][1])
        for q in pts[1:]:
            p.lineTo(q[0], q[1])
        c.drawPath(p, stroke_paint(0x2A2C55, max(1.0, 4 * pts[0][2])))
        for q, pp in enumerate(pts[1:-1]):
            c.drawCircle(pp[0], pp[1] + 14 * pp[2], 16 * pp[2], fill_paint([0xFFE07A, 0xFF8FB0, 0x8FE9FF, 0xB6FF6A][q % 4]))
    scene01.HZ, scene01.HC = old
    # buses: far to near (they are behind the hero, i.e. further from camera)
    hz_rel = cfg["hero_z"]
    nb = cfg.get("nbus", 0)
    items = []
    for i in range(nb):
        lane = cfg.get("lanes", [0])[i % len(cfg.get("lanes", [0]))]
        z = hz_rel + 900 + (i // len(cfg.get("lanes", [0]))) * (cfg.get("bus_gap", 1100))
        items.append((z, "bus", lane, i))
    items.append((hz_rel, "hero", 0, 0))
    for e in cfg.get("extras", []):
        items.append((e["z"], "extra", e, 0))
    for z, kind, lane, i in sorted(items, key=lambda q: -q[0]):
        if z < 80 or z > 40000:
            continue
        g = P3(lane if kind == "bus" else (0 if kind == "hero" else lane["x"]), 0, z, hz, hc)
        if kind == "bus":
            A.draw_bus_front(c, g[0], g[1], g[2], driver=A.DRIVER if i % 3 else VARIANTS["sky"], number=str(cfg.get("numbers", [7, 12, 3, 55, 21, 8])[i % 6]),
                             lights=1.0, kneel=cfg.get("kneel", 0))
        elif kind == "hero":
            p = cfg["hero_pose"]
            draw_character(c, p, View(x=g[0], y=g[1] - cfg.get("lift", 0) * g[2], scale=g[2], yaw=cfg.get("yaw", 8), pitch=cfg.get("pitch", 8), persp=0.0006))
        else:
            e = lane
            draw_character(c, e["pose"], View(x=g[0], y=g[1], scale=g[2], yaw=e.get("yaw", 0), pitch=cfg.get("pitch", 8)), outfit=e.get("outfit", HERO))
    if cfg.get("radial"):
        fx.radial_lines(c, VPX, hz - 200, tg, n=30, r0=500, alpha=cfg["radial"])
    c.restore()
    apply_tint(c, tod)

# ------------------------------------------------------------------ MAP engine
_MAP = A.CityMap()
P_BLK = _MAP.block + _MAP.road
def street_y(j):
    return j * P_BLK - _MAP.road / 2
def street_x(i):
    return i * P_BLK - _MAP.road / 2

def map_scene(c, t, tg, cfg):
    """city from above. cfg: cam (cx, cy, zoom, rot), route (pts), hero_d (distance along route),
    nbus following along route, flood (n extra buses spread on nearby streets), wave (0..1 red stop),
    circle (park merry-go-round), labels"""
    cx, cy, zoom, rot = cfg["cam"]
    _MAP.draw(c, cx, cy, zoom, rot, tg)
    route = cfg.get("route")
    s = zoom
    def S(wx, wy):
        return _MAP.to_screen(wx, wy, cx, cy, zoom, rot)
    wave = cfg.get("wave", None)
    m = max(1.0, 0.42 / zoom)              # buses drawn bigger when the camera is far, so they read
    sp = 150.0 * m                          # spacing along a lane
    wc = cfg.get("wave_c", (cx, cy))
    # dim the city a little so the buses pop
    if cfg.get("flood", 0) or cfg.get("nbus", 0):
        c.drawRect(skia.Rect(0, 0, W, H), fill_paint(0x14163A, 105))
    nf = cfg.get("flood", 0)
    if nf:
        # pack buses bumper-to-bumper on every street inside a radius that grows with the count
        r = math.sqrt(nf / 16.5 * 435600 / math.pi)
        fc = cfg.get("flood_c", wc)
        lanes = [0.0] if m > 1.5 else [-32.0, 32.0]
        for (a, b) in _MAP.street_pts():
            L = math.hypot(b[0] - a[0], b[1] - a[1])
            ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
            ang = math.atan2(uy, ux)
            for li, lo in enumerate(lanes):
                dirn = 1 if li == 0 else -1
                stopped = wave is not None and wave > 0.98
                off = 0 if stopped else (tg * 120 * dirn) % sp
                n = int(L / sp)
                for k in range(n):
                    d = k * sp + off
                    x = a[0] + ux * d - uy * lo; y = a[1] + uy * d + ux * lo
                    if math.hypot(x - fc[0], y - fc[1]) > r:
                        continue
                    sx, sy = S(x, y)
                    if not (-120 < sx < W + 120 and -120 < sy < H + 120):
                        continue
                    br = 0.0
                    if wave is not None:
                        br = 1.0 if math.hypot(x - wc[0], y - wc[1]) < wave * 9000 else 0.0
                    A.draw_bus_top(c, sx, sy, math.radians(rot) + ang + (0 if dirn > 0 else math.pi), s * m, brake=br)
    if cfg.get("route_line") and route:
        pth = skia.Path()
        for k, (x, y) in enumerate(route):
            sx, sy = S(x, y)
            (pth.moveTo if k == 0 else pth.lineTo)(sx, sy)
        p = stroke_paint(0xFF6B35, 18 * s * 3, 220); p.setPathEffect(skia.DashPathEffect.Make([60 * s * 3, 40 * s * 3], -tg * 200 * s))
        c.drawPath(pth, p)
    if route:
        hd = cfg.get("hero_d", 0)
        for i in range(cfg.get("nbus", 0)):
            d = hd - 200 * m - i * sp
            if d < 0:
                break
            x, y, ang = A.path_point(route, d)
            sx, sy = S(x, y)
            if -80 < sx < W + 80 and -80 < sy < H + 80:
                br = 0.0
                if wave is not None:
                    br = 1.0 if (hd - d) < wave * 9000 else 0.0
                A.draw_bus_top(c, sx, sy, math.radians(rot) + ang, s * m, number_dot=(cfg.get("bus42") == i), brake=br)
        x, y, ang = A.path_point(route, hd)
        sx, sy = S(x, y)
        A.draw_hero_dot(c, sx, sy, max(1.0, s * 3.5 * m), tg)
    if cfg.get("circle"):
        ccx, ccy, rr, n, sp = cfg["circle"]
        for k in range(n):
            a = tg * sp + k * 2 * math.pi / n
            sx, sy = S(ccx + math.cos(a) * rr, ccy + math.sin(a) * rr)
            A.draw_bus_top(c, sx, sy, math.radians(rot) + a + math.pi / 2, s * 1.0)
        sx, sy = S(ccx, ccy)
        A.draw_hero_dot(c, sx, sy, max(0.8, s * 3.5), tg)
    for (text, wx, wy, age0) in cfg.get("labels", []):
        sx, sy = S(wx, wy)
        fx.kinetic_text(c, text, sx, sy, 56, t - age0, fill=0xFFFFFF, rot=-3)

# ------------------------------------------------------------------ CLOSE-UP engine
def closeup(c, t, tg, cfg, lips=None):
    """big character over a blurred background; cfg: bg (fn(cc)), char list [{pose, outfit, head_at, scale, yaw, spk}]"""
    if cfg.get("bg"):
        fx.blurred(c, cfg["bg"], cfg.get("blur", 14))
    for ch in cfg["chars"]:
        p = ch["pose"]
        if lips and ch.get("spk"):
            p.mouth = lips.mouth(ch["spk"], tg)
        v = View(scale=ch["scale"], yaw=ch.get("yaw", 20), pitch=ch.get("pitch", 0), roll=ch.get("roll", 0))
        place(p, v, ch.get("joint", "head"), ch["at"])
        draw_character(c, p, v, outfit=ch.get("outfit", HERO), shadow=False)
    fx.vignette(c, cfg.get("vig", 80))
