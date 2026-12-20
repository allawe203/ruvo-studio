"""Episode assets in the channel style: bus front/top views, city map, kitchen, bridge,
depot, elephants, horse omnibus photo, cats, ticket + punch, TV news frame."""
import math, random
import skia
from rig import (col, fill_paint, stroke_paint, INK, draw_character, Pose, View, VARIANTS, HERO,
                 outfit_from, lerp, darker, skeleton, Projector)
from world import rrect, lin_grad, W, H, BG_INK, BUILD, WIN_ON, PALETTES
import fx

# ------------------------------------------------------------------ cast
def _o(h, s, d, **k):
    o = outfit_from(h, s, d, pants=k.get("pants", 0x3A3550), pants_shade=k.get("ps", 0x2B2740))
    for key in ("cap", "glasses", "mustache", "tie"):
        if key in k:
            setattr(o, key, k[key])
    return o
GRANDPA = _o(0x7A8AA6, 0x617190, 0x4C5A76, cap=0x3E7FD6, glasses=True, mustache=True)
CHIEF = _o(0xFFC93C, 0xE3AA22, 0xC28C14, cap=0x2B3556, pants=0x2B3556, ps=0x1F2742)
ANCHOR = _o(0x4CC9F0, 0x34A7CC, 0x2686A6, tie=0xE8475F, pants=0x2B3556, ps=0x1F2742)
DRIVER = _o(0x3DDC97, 0x2FB57B, 0x23925F, cap=0x3E7FD6)
KID = VARIANTS["mint"]

# ------------------------------------------------------------------ bus views
BUS_BLUE, BUS_BLUE_L, BUS_BLUE_D = 0x3E7FD6, 0x4C93EA, 0x2E66B5

def draw_bus_front(c, x, y, s, driver=None, driver_pose=None, number="42", lights=1.0, kneel=0.0, brake=0.0):
    """bus seen from the front. (x, y) = bottom centre on the ground, s = px/unit."""
    w, h = 255 * s, 600 * s
    lw = 4.2 * s
    c.save()
    if kneel > 0:
        c.translate(x, y); c.scale(1, 1 - 0.06 * kneel); c.translate(-x, -y)
    x0, x1 = x - w / 2, x + w / 2
    top, bot = y - h, y - 40 * s
    for wx in (x0 + 30 * s, x1 - 30 * s):
        c.drawPath(rrect(wx - 26 * s, bot - 40 * s, wx + 26 * s, y, 14 * s), fill_paint(0x1E2140))
    body = rrect(x0, top, x1, bot, 40 * s)
    c.drawPath(body, stroke_paint(INK, lw * 2)); c.drawPath(body, fill_paint(BUS_BLUE))
    c.save(); c.clipPath(body, doAntiAlias=True)
    c.drawRect(skia.Rect(x0, top, x1, bot), skia.Paint(Shader=lin_grad(x0, 0, x1, 0, [(0, BUS_BLUE_L), (0.45, BUS_BLUE), (1, BUS_BLUE_D)])))
    rimp = stroke_paint(0xBFE0FF, 10 * s, 90); rimp.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 5 * s + 0.5))
    c.drawPath(body, rimp)
    c.drawRect(skia.Rect(x0, bot - 120 * s, x1, bot), skia.Paint(Shader=lin_grad(0, bot - 120 * s, 0, bot, [(0, 0x101433), (1, 0x101433)]), Alphaf=0.0))
    ao = skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeLinear([skia.Point(0, bot - 110 * s), skia.Point(0, bot)], [col(0x101433, 0), col(0x101433, 70)]))
    c.drawRect(skia.Rect(x0, bot - 110 * s, x1, bot), ao)
    c.drawRect(skia.Rect(x0, top + h * 0.70, x1, top + h * 0.78), fill_paint(0xF6F7FB))
    c.restore()
    # destination sign
    c.drawPath(rrect(x0 + 30 * s, top + 22 * s, x1 - 30 * s, top + 80 * s, 10 * s), fill_paint(0x1E2140))
    fx.kinetic_text(c, number, x, top + 51 * s, 44 * s, 10, fill=0xFFB84D, outline=0x1E2140, rot=0, shadow=False)
    # windshield with driver (v2: real cab with depth: dark interior, seat, dashboard, 3D wheel)
    wx0, wx1, wy0, wy1 = x0 + 18 * s, x1 - 18 * s, top + 100 * s, top + 360 * s
    win = rrect(wx0, wy0, wx1, wy1, 26 * s)
    c.save(); c.clipPath(win, doAntiAlias=True)
    c.drawRect(skia.Rect(wx0, wy0, wx1, wy1), skia.Paint(Shader=lin_grad(0, wy0, 0, wy1, [(0, 0x7FA3CF), (0.55, 0x4E6B96), (1, 0x2E3F63)])))
    # back wall + seat headrest behind the driver
    c.drawPath(rrect(x - 95 * s, wy0 + 40 * s, x + 15 * s, wy1, 22 * s), fill_paint(0x2B3556))
    c.drawPath(rrect(x - 85 * s, wy0 + 50 * s, x + 5 * s, wy0 + 120 * s, 18 * s), fill_paint(0x3A4670))
    if driver is not None:
        p = driver_pose or Pose(expr="neutral")
        p = Pose(**{**p.__dict__})
        # hands go to the wheel unless the pose already lifts an arm
        if p.r_sh < 30 and p.r_hand == "fist":
            p.r_sh, p.r_abd, p.r_el = 32, 22, 48
        if p.l_sh < 30 and p.l_hand == "fist":
            p.l_sh, p.l_abd, p.l_el = 32, 22, 48
        draw_character(c, p, View(x=x - 40 * s, y=top + 470 * s, scale=s * 1.05, yaw=8, pitch=4), outfit=driver, shadow=False)
    # steering wheel: thick ring seen at an angle, with column and hub
    cx_, cy_ = x - 40 * s, wy1 - 50 * s
    rw, rh = 56 * s, 17 * s
    c.drawPath(rrect(cx_ - 7 * s, cy_, cx_ + 7 * s, wy1, 5 * s), fill_paint(0x1B1F33))
    ring = skia.Path(); ring.addOval(skia.Rect(cx_ - rw, cy_ - rh, cx_ + rw, cy_ + rh))
    c.drawPath(ring, stroke_paint(INK, 15 * s))
    c.drawPath(ring, stroke_paint(0x3A3F66, 10 * s))
    hi = skia.Path(); hi.addArc(skia.Rect(cx_ - rw, cy_ - rh, cx_ + rw, cy_ + rh), 200, 110)
    hp_ = stroke_paint(0x9FA8D8, 3.5 * s, 200); c.drawPath(hi, hp_)
    for a in (200, 340, 90):
        ex, ey = cx_ + math.cos(math.radians(a)) * rw * 0.95, cy_ + math.sin(math.radians(a)) * rh * 0.95
        c.drawPath(_seg(cx_, cy_, ex, ey), stroke_paint(0x2A2D4F, 6 * s))
    c.drawOval(skia.Rect(cx_ - 15 * s, cy_ - 7 * s, cx_ + 15 * s, cy_ + 7 * s), fill_paint(0x2A2D4F))
    # dashboard across the bottom of the windshield, with soft glow of the gauges
    dash = rrect(wx0 - 10 * s, wy1 - 38 * s, wx1 + 10 * s, wy1 + 20 * s, 18 * s)
    c.drawPath(dash, skia.Paint(AntiAlias=True, Shader=lin_grad(0, wy1 - 38 * s, 0, wy1, [(0, 0x3A3F66), (1, 0x1B1F33)])))
    c.drawPath(_seg(wx0, wy1 - 37 * s, wx1, wy1 - 37 * s), stroke_paint(0x6C74A8, 2.5 * s))
    for gx in (x + 40 * s, x + 75 * s):
        gp = skia.Paint(Color=col(0x8FE9FF, 160), AntiAlias=True, MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 4 * s + 0.5))
        c.drawCircle(gx, wy1 - 18 * s, 9 * s, gp)
    # glass: sky reflection band + soft sheen
    g = skia.Path(); g.moveTo(x0 + 40 * s, wy1); g.lineTo(x0 + 120 * s, wy0); g.lineTo(x0 + 175 * s, wy0); g.lineTo(x0 + 95 * s, wy1)
    c.drawPath(g, fill_paint(0xFFFFFF, 60))
    c.drawRect(skia.Rect(wx0, wy0, wx1, wy0 + 60 * s), skia.Paint(Shader=lin_grad(0, wy0, 0, wy0 + 60 * s, [(0, 0xFFFFFF), (1, 0x7FA3CF)]), Alphaf=0.25))
    c.restore()
    c.drawPath(win, stroke_paint(INK, lw * 0.8))
    # wipers parked along the bottom edge + mirrors
    for sd in (-1, 1):
        c.drawPath(_seg(x + sd * 15 * s, wy1 + 6 * s, x + sd * 105 * s, wy1 - 2 * s), stroke_paint(INK, 5 * s))
        m = rrect(x + sd * (w / 2 + 6 * s) - 14 * s, top + 120 * s, x + sd * (w / 2 + 6 * s) + 14 * s, top + 200 * s, 10 * s)
        c.drawPath(m, fill_paint(0x2A2D4F))
    # headlights
    for sd in (-1, 1):
        hx = x + sd * (w / 2 - 45 * s)
        if lights > 0:
            gl = skia.Paint(Color=col(0xFFF1B8, int(90 * lights)), AntiAlias=True, MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 30 * s + 1))
            c.drawCircle(hx, top + h * 0.85, 60 * s, gl)
        c.drawCircle(hx, top + h * 0.85, 22 * s, fill_paint(0xFFF1B8 if lights > 0 else 0xC9CFDD))
        c.drawCircle(hx, top + h * 0.85, 22 * s, stroke_paint(INK, lw * 0.7))
    c.drawPath(rrect(x0 + 10 * s, bot - 30 * s, x1 - 10 * s, bot, 10 * s), fill_paint(0x2A2D4F))
    c.drawPath(body, stroke_paint(INK, lw))
    c.restore()

def draw_bus_top(c, x, y, ang, s, color=BUS_BLUE, number_dot=False, brake=0.0):
    """tiny bus seen from above, centred at x,y, heading ang (rad)."""
    c.save(); c.translate(x, y); c.rotate(math.degrees(ang))
    L, Wd = 120 * s, 26 * s
    c.drawPath(rrect(-L / 2 - 2 * s, -Wd / 2 - 2 * s, L / 2 + 2 * s, Wd / 2 + 2 * s, 9 * s), fill_paint(0xF6F7FB))
    c.drawPath(rrect(-L / 2, -Wd / 2, L / 2, Wd / 2, 8 * s), fill_paint(INK))
    c.drawPath(rrect(-L / 2 + 2 * s, -Wd / 2 + 2 * s, L / 2 - 2 * s, Wd / 2 - 2 * s, 7 * s), fill_paint(color))
    c.drawRect(skia.Rect(-L * 0.3, -Wd * 0.2, L * 0.25, Wd * 0.2), fill_paint(0xF6F7FB, 200))
    c.drawRect(skia.Rect(L / 2 - 14 * s, -Wd / 2 + 4 * s, L / 2 - 6 * s, Wd / 2 - 4 * s), fill_paint(0xBFE7FF))
    if brake > 0:
        for sd in (-1, 1):
            c.drawCircle(-L / 2 + 3 * s, sd * Wd * 0.32, 5 * s * (1 + brake), fill_paint(0xFF3B4E, int(255 * min(1, brake))))
    if number_dot:
        c.drawCircle(0, 0, 9 * s, fill_paint(0xFFB84D))
    c.restore()

# ------------------------------------------------------------------ city map (top-down)
class CityMap:
    """stylised top-down city: grid streets, blocks with roofs, river + bridge, park, depot."""
    def __init__(self, seed=3):
        R = random.Random(seed)
        self.R = R
        self.block = 520; self.road = 140
        self.nx, self.ny = 14, 10
        self.roofs = {}
        for i in range(-self.nx, self.nx):
            for j in range(-self.ny, self.ny):
                self.roofs[(i, j)] = [(R.uniform(0.05, 0.6), R.uniform(0.05, 0.6), R.uniform(0.25, 0.45), R.uniform(0.25, 0.45),
                                       R.choice(BUILD), R.random()) for _ in range(4)]
        self.park = (1, -1)       # block index of the park
        self.depot = (6, 3)
        self.river_y = 2          # river replaces road row j = 2

    def street_pts(self):
        """centre lines of all streets as segments ((x0,y0),(x1,y1))"""
        P = self.block + self.road
        segs = []
        for i in range(-self.nx, self.nx + 1):
            x = i * P - self.road / 2
            segs.append(((x, -self.ny * P), (x, self.ny * P)))
        for j in range(-self.ny, self.ny + 1):
            if j == self.river_y:
                continue
            y = j * P - self.road / 2
            segs.append(((-self.nx * P, y), (self.nx * P, y)))
        return segs

    def draw(self, c, cx, cy, zoom, rot=0.0, t=0.0, tod="noon"):
        """camera centred on world (cx, cy)"""
        P = self.block + self.road
        c.save()
        c.translate(W / 2, H / 2); c.rotate(rot); c.scale(zoom, zoom); c.translate(-cx, -cy)
        c.drawRect(skia.Rect(-20000, -20000, 20000, 20000), fill_paint(0x5A5E86))   # asphalt
        # visible range
        span = max(W, H) / zoom
        i0, i1 = int((cx - span) // P) - 1, int((cx + span) // P) + 1
        j0, j1 = int((cy - span) // P) - 1, int((cy + span) // P) + 1
        for i in range(i0, i1 + 1):
            for j in range(j0, j1 + 1):
                x, y = i * P, j * P
                if j == self.river_y:
                    continue
                key = (i % self.nx - self.nx // 2, j % self.ny - self.ny // 2)
                if (i, j) == self.park:
                    c.drawPath(rrect(x, y, x + self.block, y + self.block, 30), fill_paint(0x58BF8F))
                    R = random.Random(i * 31 + j)
                    for q in range(18):
                        tx, ty = x + R.uniform(40, self.block - 40), y + R.uniform(40, self.block - 40)
                        if math.hypot(tx - x - self.block / 2, ty - y - self.block / 2) < 170:
                            continue
                        c.drawCircle(tx, ty, R.uniform(22, 38), fill_paint(0x3FA37A))
                    # ring road inside the park
                    c.drawCircle(x + self.block / 2, y + self.block / 2, 150, stroke_paint(0x8E90B8, 60))
                    c.drawCircle(x + self.block / 2, y + self.block / 2, 95, fill_paint(0x7DD37A))
                    continue
                if (i, j) == self.depot:
                    c.drawPath(rrect(x, y, x + self.block, y + self.block, 20), fill_paint(0x8E90B8))
                    for q in range(6):
                        ln = skia.Path(); ln.moveTo(x + 40, y + 70 + q * 75); ln.lineTo(x + self.block - 40, y + 70 + q * 75)
                        c.drawPath(ln, stroke_paint(0xE9E3C8, 5))
                    c.drawPath(rrect(x + 20, y + 10, x + self.block - 20, y + 50, 10), fill_paint(0xE8475F))
                    continue
                c.drawPath(rrect(x, y, x + self.block, y + self.block, 24), fill_paint(0x9A9CC4))      # sidewalk
                c.drawPath(rrect(x + 22, y + 22, x + self.block - 22, y + self.block - 22, 16), fill_paint(0x6B5B95))
                R = random.Random(i * 1009 + j * 7)
                for q in range(4):
                    bx, by = x + 30 + (q % 2) * (self.block - 60) / 2, y + 30 + (q // 2) * (self.block - 60) / 2
                    bw = (self.block - 60) / 2 - 10
                    cc = R.choice(BUILD)
                    c.drawPath(rrect(bx, by, bx + bw, by + bw, 10), fill_paint(darker(cc, 1.15) if cc < 0xEE0000 else cc))
                    c.drawPath(rrect(bx + 12, by + 12, bx + bw - 12, by + bw - 12, 8), fill_paint(cc))
                    if R.random() < 0.5:
                        c.drawPath(rrect(bx + bw * 0.2, by + bw * 0.2, bx + bw * 0.45, by + bw * 0.4, 5), fill_paint(0xC9CDE6))
                    if R.random() < 0.3:
                        c.drawCircle(bx + bw * 0.7, by + bw * 0.7, bw * 0.13, fill_paint(0x58BF8F))
        # lane dashes
        for (a, b) in self.street_pts():
            if not (min(a[0], b[0]) - 200 < cx + span and max(a[0], b[0]) + 200 > cx - span):
                continue
            ln = skia.Path(); ln.moveTo(*a); ln.lineTo(*b)
            p = stroke_paint(0xE9E3C8, 6, 140)
            p.setPathEffect(skia.DashPathEffect.Make([40, 50], 0))
            c.drawPath(ln, p)
        # river + bridge
        ry = self.river_y * P - self.road / 2
        c.drawRect(skia.Rect(-20000, ry - 160, 20000, ry + 160), fill_paint(0x3C7FB8))
        for q in range(-40, 40):
            wx = q * 260 + (t * 40) % 260
            wv = skia.Path(); wv.moveTo(wx, ry - 40 + (q % 3) * 40); wv.quadTo(wx + 40, ry - 55 + (q % 3) * 40, wx + 80, ry - 40 + (q % 3) * 40)
            c.drawPath(wv, stroke_paint(0x8FD3F7, 5, 160))
        bx = 2 * P - self.road / 2
        c.drawRect(skia.Rect(bx - 90, ry - 180, bx + 90, ry + 180), fill_paint(0x7A7CA6))
        c.drawRect(skia.Rect(bx - 90, ry - 180, bx - 70, ry + 180), fill_paint(0xB9BAD8))
        c.drawRect(skia.Rect(bx + 70, ry - 180, bx + 90, ry + 180), fill_paint(0xB9BAD8))
        c.restore()

    def to_screen(self, wx, wy, cx, cy, zoom, rot=0.0):
        dx, dy = (wx - cx) * zoom, (wy - cy) * zoom
        cr, sr = math.cos(math.radians(rot)), math.sin(math.radians(rot))
        return W / 2 + dx * cr - dy * sr, H / 2 + dx * sr + dy * cr

def path_point(pts, d):
    """point + heading at distance d along polyline pts"""
    acc = 0.0
    for a, b in zip(pts, pts[1:]):
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        if acc + L >= d:
            u = (d - acc) / L
            return (lerp(a[0], b[0], u), lerp(a[1], b[1], u), math.atan2(b[1] - a[1], b[0] - a[0]))
        acc += L
    a, b = pts[-2], pts[-1]
    return (b[0], b[1], math.atan2(b[1] - a[1], b[0] - a[0]))

def path_len(pts):
    return sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:]))

def draw_hero_dot(c, x, y, s, t):
    """the hero on the map: white head dot with an orange ring + pulse"""
    pr = (t * 1.6) % 1.0
    c.drawCircle(x, y, (30 + 60 * pr) * s, stroke_paint(0xFF6B35, 6 * s, int(200 * (1 - pr))))
    c.drawCircle(x, y, 22 * s, fill_paint(0xFF6B35)); c.drawCircle(x, y, 22 * s, stroke_paint(INK, 5 * s))
    c.drawCircle(x, y - 4 * s, 13 * s, fill_paint(0xFFFFFF)); c.drawCircle(x, y - 4 * s, 13 * s, stroke_paint(INK, 3 * s))

# ------------------------------------------------------------------ kitchen
def draw_kitchen(c, cam_x, zoom, t, cy_off=0.0):
    """side-view kitchen, morning. world: floor at y=0, x across ~[-1600, 1600]."""
    c.save()
    c.translate(W / 2, H * 0.80 + cy_off); c.scale(zoom, zoom); c.translate(-cam_x, 0)
    c.drawRect(skia.Rect(-3000, -2400, 3000, 0), fill_paint(0xF4D9B8))                   # wall
    for k in range(-30, 30):                                                              # wallpaper stripes
        c.drawRect(skia.Rect(k * 120, -2400, k * 120 + 40, -380), fill_paint(0xEFCFA8))
    c.drawRect(skia.Rect(-3000, -380, 3000, 0), fill_paint(0xE8B98C))                     # lower wall
    c.drawRect(skia.Rect(-3000, -392, 3000, -372), fill_paint(0xC98E62))
    c.drawRect(skia.Rect(-3000, 0, 3000, 1200), fill_paint(0xB97C55))                      # floor
    for k in range(-30, 30):
        c.drawRect(skia.Rect(k * 180, 0, k * 180 + 6, 1200), fill_paint(0xA56C47))
    # window with morning city
    wx0, wx1, wy0, wy1 = -1250, -450, -1500, -700
    win = rrect(wx0, wy0, wx1, wy1, 20)
    c.save(); c.clipPath(win, doAntiAlias=True)
    c.drawRect(skia.Rect(wx0, wy0, wx1, wy1), skia.Paint(Shader=lin_grad(0, wy0, 0, wy1, PALETTES["morning"]["sky"])))
    R = random.Random(2)
    for q in range(9):
        bx = wx0 + q * 95; bh = R.uniform(150, 450)
        c.drawRect(skia.Rect(bx, wy1 - bh, bx + 80, wy1), fill_paint(R.choice(BUILD)))
        for k in range(int(bh / 50)):
            c.drawRect(skia.Rect(bx + 15, wy1 - bh + 20 + k * 50, bx + 30, wy1 - bh + 35 + k * 50), fill_paint(0xFFE9B8))
    c.drawCircle(wx1 - 120, wy0 + 120, 50, fill_paint(0xFFF6D8))
    c.restore()
    c.drawPath(win, stroke_paint(0xFFFFFF, 26)); c.drawPath(win, stroke_paint(INK, 6))
    l = skia.Path(); l.moveTo((wx0 + wx1) / 2, wy0); l.lineTo((wx0 + wx1) / 2, wy1); l.moveTo(wx0, (wy0 + wy1) / 2); l.lineTo(wx1, (wy0 + wy1) / 2)
    c.drawPath(l, stroke_paint(0xFFFFFF, 18))
    c.drawPath(rrect(wx0 - 40, wy1, wx1 + 40, wy1 + 40, 8), fill_paint(0xFFFFFF))
    for q in range(3):                                                                    # plants on sill
        px = wx0 + 120 + q * 260
        c.drawPath(rrect(px - 40, wy1 - 70, px + 40, wy1, 10), fill_paint(0xC0704F))
        for z in range(5):
            c.drawCircle(px - 30 + z * 15, wy1 - 100 - (z % 2) * 30, 30, fill_paint(0x3FA37A if z % 2 else 0x58BF8F))
    # clock (7:00)
    cx_, cy_ = 150, -1600
    c.drawCircle(cx_, cy_, 120, fill_paint(0xFFFFFF)); c.drawCircle(cx_, cy_, 120, stroke_paint(INK, 10))
    for k in range(12):
        a = k * math.pi / 6
        c.drawCircle(cx_ + math.cos(a) * 95, cy_ + math.sin(a) * 95, 7, fill_paint(INK))
    hand = skia.Path(); hand.moveTo(cx_, cy_); hand.lineTo(cx_, cy_ - 85); hand.moveTo(cx_, cy_); hand.lineTo(cx_, cy_ + 60)
    c.drawPath(hand, stroke_paint(INK, 12))
    # framed bus photo "42"
    c.drawPath(rrect(480, -1750, 980, -1400, 14), fill_paint(0xC98E62))
    c.drawPath(rrect(505, -1725, 955, -1425, 8), fill_paint(0xBFE7FF))
    c.save(); c.clipPath(rrect(505, -1725, 955, -1425, 8), doAntiAlias=True)
    from props import draw_bus
    draw_bus(c, 520, -1440, 0.18, 0)
    c.restore()
    fx.kinetic_text(c, "42", 900, -1700, 40, 10, fill=0xFFB84D, rot=0, shadow=False)
    # shelves + jars + toy bus
    c.drawRect(skia.Rect(1150, -1250, 1650, -1225), fill_paint(0xA56C47))
    for q in range(4):
        c.drawPath(rrect(1170 + q * 115, -1360, 1250 + q * 115, -1250, 14), fill_paint([0xFFC93C, 0xE8475F, 0x4CC9F0, 0x3DDC97][q], 210))
    # counter + cabinets on the right
    c.drawPath(rrect(1100, -560, 2600, 0, 12), fill_paint(0x5D8FC9))
    for q in range(4):
        c.drawPath(rrect(1130 + q * 360, -520, 1440 + q * 360, -40, 10), fill_paint(0x6FA0D6))
        c.drawCircle(1410 + q * 360, -280, 12, fill_paint(0xFFE07A))
    c.drawRect(skia.Rect(1080, -600, 2620, -560), fill_paint(0xEDEFF7))
    # kettle with steam + toaster
    c.drawPath(rrect(1300, -760, 1460, -600, 50), fill_paint(0xE8475F)); c.drawPath(rrect(1300, -760, 1460, -600, 50), stroke_paint(INK, 6))
    for k in range(3):
        st = skia.Path(); ph = t * 2 + k
        st.moveTo(1460, -760 - k * 10); st.cubicTo(1500 + 20 * math.sin(ph), -840, 1440 - 20 * math.sin(ph), -920, 1490, -1000 - k * 30)
        c.drawPath(st, stroke_paint(0xFFFFFF, 10, 120))
    c.drawPath(rrect(1650, -720, 1880, -600, 26), fill_paint(0xC9CFDD)); c.drawPath(rrect(1650, -720, 1880, -600, 26), stroke_paint(INK, 6))
    # fridge with bus drawings
    c.drawPath(rrect(-2400, -1700, -1600, 0, 40), fill_paint(0xEDEFF7)); c.drawPath(rrect(-2400, -1700, -1600, 0, 40), stroke_paint(INK, 6))
    c.drawRect(skia.Rect(-2400, -1150, -1600, -1135), fill_paint(0xC9CFDD))
    for q in range(3):
        c.drawPath(rrect(-2300 + q * 230, -1550, -2120 + q * 230, -1400, 6), fill_paint(0xFFFFFF))
        c.drawPath(rrect(-2280 + q * 230, -1500, -2140 + q * 230, -1450, 10), fill_paint([0x4C93EA, 0xFFC93C, 0x3DDC97][q]))
    # hanging lamp
    c.drawPath(_seg(0, -2400, 0, -1950), stroke_paint(INK, 6))
    lamp = skia.Path(); lamp.moveTo(-140, -1800); lamp.quadTo(0, -2000, 140, -1800); lamp.close()
    c.drawPath(lamp, fill_paint(0xFF6B35)); c.drawPath(lamp, stroke_paint(INK, 6))
    gl = skia.Paint(Color=col(0xFFE9B8, 70), AntiAlias=True, MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 80))
    c.drawCircle(0, -1700, 220, gl)
    c.restore()

def draw_table(c, cam_x, zoom, cy_off=0.0, x=0):
    """table in front of the characters (drawn after them)"""
    c.save(); c.translate(W / 2, H * 0.80 + cy_off); c.scale(zoom, zoom); c.translate(-cam_x, 0)
    c.drawPath(rrect(x - 700, -330, x + 700, -280, 14), fill_paint(0xC98E62)); c.drawPath(rrect(x - 700, -330, x + 700, -280, 14), stroke_paint(INK, 6))
    c.drawPath(rrect(x - 640, -280, x - 600, 0, 8), fill_paint(0xA56C47)); c.drawPath(rrect(x + 600, -280, x + 640, 0, 8), fill_paint(0xA56C47))
    # mug + plate + toast
    c.drawPath(rrect(x - 420, -420, x - 330, -330, 14), fill_paint(0xFFFFFF)); c.drawPath(rrect(x - 420, -420, x - 330, -330, 14), stroke_paint(INK, 5))
    c.drawOval(skia.Rect(x + 150, -350, x + 380, -320), fill_paint(0xFFFFFF)); c.drawOval(skia.Rect(x + 150, -350, x + 380, -320), stroke_paint(INK, 5))
    c.drawPath(rrect(x + 200, -400, x + 320, -340, 20), fill_paint(0xE8A23B))
    c.restore()

def _seg(x0, y0, x1, y1):
    p = skia.Path(); p.moveTo(x0, y0); p.lineTo(x1, y1); return p

# ------------------------------------------------------------------ bridge
def draw_bridge_bg(c, cam_x, zoom, t, deck_y=760.0, tod="sunset", cy=None):
    """sunset river with skyline; returns transform helper for deck coordinates."""
    c.drawRect(skia.Rect(0, 0, W, H), skia.Paint(Shader=lin_grad(0, -100, 0, deck_y + 50, PALETTES[tod]["sky"])))
    # sun
    sx = 1350 - cam_x * 0.02
    c.drawCircle(sx, deck_y - 260, 160, fill_paint(0xFFD08A, 60)); c.drawCircle(sx, deck_y - 260, 95, fill_paint(0xFFE3A8))
    # far skyline (parallax 0.1)
    R = random.Random(9)
    off = -cam_x * 0.08
    for q in range(40):
        bx = ((q * 120 + off) % 4200) - 600
        bh = R.uniform(80, 330)
        c.drawRect(skia.Rect(bx, deck_y - 120 - bh, bx + 100, deck_y - 100), fill_paint(0x6E5A9C))
        for k in range(int(bh / 40)):
            if (q + k) % 3 == 0:
                c.drawRect(skia.Rect(bx + 20, deck_y - 120 - bh + 15 + k * 40, bx + 34, deck_y - 120 - bh + 29 + k * 40), fill_paint(0xFFD98A, 200))
    # water
    c.drawRect(skia.Rect(0, deck_y - 100, W, H), skia.Paint(Shader=lin_grad(0, deck_y - 100, 0, H, [(0, 0xB86F9C), (0.5, 0x5B4A97), (1, 0x2E2F6B)])))
    for q in range(60):
        wx = (q * 97 - cam_x * 0.3 + t * 30) % (W + 200) - 100
        wy = deck_y - 80 + (q % 9) * 40
        a = 120 + 80 * math.sin(t * 3 + q)
        c.drawPath(_seg(wx, wy, wx + 30 + (q % 4) * 15, wy), stroke_paint(0xFFE3A8 if abs(wx - sx) < 260 else 0x8FD3F7, 4, int(a)))

def draw_bridge_deck(c, cam_x, zoom, deck_y=760.0, front=True):
    """deck, railings, suspension towers. world x scaled by zoom around screen centre"""
    def X(wx):
        return W / 2 + (wx - cam_x) * zoom
    s = zoom
    if not front:
        # towers + cables behind the traffic
        for tx in range(-8000, 30000, 4200):
            sx = X(tx)
            if -400 < sx < W + 400:
                c.drawPath(rrect(sx - 40 * s, deck_y - 1500 * s, sx + 40 * s, deck_y, 14 * s), fill_paint(0xC94F4F))
                c.drawPath(rrect(sx - 40 * s, deck_y - 1500 * s, sx + 40 * s, deck_y, 14 * s), stroke_paint(INK, 4 * s))
                c.drawRect(skia.Rect(sx - 70 * s, deck_y - 1200 * s, sx + 70 * s, deck_y - 1150 * s), fill_paint(0xA63E3E))
            # cables
            a = X(tx); b = X(tx + 4200)
            cab = skia.Path(); cab.moveTo(a, deck_y - 1480 * s); cab.quadTo((a + b) / 2, deck_y - 380 * s, b, deck_y - 1480 * s)
            c.drawPath(cab, stroke_paint(0xC94F4F, 9 * s))
            for k in range(1, 14):
                hx = a + (b - a) * k / 14
                u = k / 14
                hy = deck_y - 1480 * s + (1 - (2 * u - 1) ** 2) * (1100 * s) * 0.5 * 2 * 0.5 * 2 * 0.5
                c.drawPath(_seg(hx, (1 - u) ** 2 * (deck_y - 1480 * s) + 2 * u * (1 - u) * (deck_y - 380 * s) + u ** 2 * (deck_y - 1480 * s), hx, deck_y - 60 * s),
                           stroke_paint(0xC94F4F, 3 * s, 200))
        return
    # deck slab + front railing
    c.drawRect(skia.Rect(0, deck_y, W, deck_y + 60 * s), fill_paint(0x7A7CA6))
    c.drawRect(skia.Rect(0, deck_y + 60 * s, W, deck_y + 120 * s), fill_paint(0x4E5E8C))
    c.drawRect(skia.Rect(0, deck_y + 120 * s, W, deck_y + 135 * s), fill_paint(0x2A2C55))
    c.drawPath(_seg(0, deck_y - 150 * s, W, deck_y - 150 * s), stroke_paint(0xB9BAD8, 12 * s))
    step = 160
    k0 = int((cam_x - W / zoom) // step) - 2
    for k in range(k0, k0 + int(2 * W / zoom / step) + 6):
        sx = X(k * step)
        c.drawPath(_seg(sx, deck_y - 150 * s, sx, deck_y), stroke_paint(0xB9BAD8, 8 * s))

# ------------------------------------------------------------------ depot
def draw_depot_bg(c, cam_x, zoom, t, ground_y=820.0, banner=True):
    c.drawRect(skia.Rect(0, 0, W, H), skia.Paint(Shader=lin_grad(0, -100, 0, ground_y, PALETTES["sunset"]["sky"])))
    def X(wx):
        return W / 2 + (wx - cam_x) * zoom
    s = zoom
    # garage building with big doors
    gx0, gx1 = X(-3000), X(5000)
    top = ground_y - 1500 * s
    c.drawRect(skia.Rect(gx0, top, gx1, ground_y), fill_paint(0x6B5B95))
    c.drawRect(skia.Rect(gx0, top, gx1, top + 80 * s), fill_paint(0x4C3F75))
    for q in range(10):
        dx = X(-2800 + q * 780)
        door = rrect(dx, ground_y - 900 * s, dx + 640 * s, ground_y, 20 * s)
        c.drawPath(door, fill_paint(0xFFD98A))
        for k in range(6):
            c.drawRect(skia.Rect(dx, ground_y - 900 * s + k * 150 * s, dx + 640 * s, ground_y - 900 * s + k * 150 * s + 10 * s), fill_paint(0xE3B86A))
        fx.kinetic_text(c, str(q + 1), dx + 320 * s, ground_y - 1000 * s, 90 * s, 10, fill=0xFFFFFF, rot=0, shadow=False)
    # roof lights
    for q in range(16):
        lx = X(-2900 + q * 500)
        c.drawCircle(lx, top - 20 * s, 18 * s, fill_paint(0xFFE07A))
    if banner:
        bx0, bx1 = X(-700), X(1700)
        c.drawPath(rrect(bx0, top + 120 * s, bx1, top + 330 * s, 20 * s), fill_paint(0xE8475F))
        c.drawPath(rrect(bx0, top + 120 * s, bx1, top + 330 * s, 20 * s), stroke_paint(INK, 6 * s))
        fx.kinetic_text(c, "THANK YOU, GRANDPA BO!", (bx0 + bx1) / 2, top + 225 * s, 120 * s, 10, fill=0xFFFFFF, rot=0, shadow=False)
    # lot ground
    c.drawRect(skia.Rect(0, ground_y, W, H), fill_paint(0x8E90B8))
    for q in range(-10, 30):
        lx = X(q * 700)
        c.drawPath(_seg(lx, ground_y + 10, lx - 200 * s, H), stroke_paint(0xE9E3C8, 6 * s, 180))
    # platform (last stop)
    px0, px1 = X(-600), X(900)
    c.drawPath(rrect(px0, ground_y - 40 * s, px1, ground_y + 30 * s, 10 * s), fill_paint(0xB9BAD8))
    c.drawPath(rrect(px0, ground_y - 40 * s, px1, ground_y + 30 * s, 10 * s), stroke_paint(INK, 4 * s))
    # bus stop sign
    sx = X(800)
    c.drawPath(rrect(sx - 8 * s, ground_y - 700 * s, sx + 8 * s, ground_y, 4 * s), fill_paint(0x2A2F4F))
    c.drawCircle(sx, ground_y - 720 * s, 70 * s, fill_paint(0xE8475F)); c.drawCircle(sx, ground_y - 720 * s, 70 * s, stroke_paint(INK, 5 * s))
    fx.kinetic_text(c, "42", sx, ground_y - 720 * s, 60 * s, 10, fill=0xFFFFFF, rot=0, shadow=False)

# ------------------------------------------------------------------ elephant / horse / cat
def draw_elephant(c, x, y, s, t=0.0, tiptoe=0.0, flip=False):
    """cute round elephant, side view, feet on y"""
    c.save(); c.translate(x, y); c.scale(-s if flip else s, s)
    lw = 5
    lift = 30 * tiptoe
    body = rrect(-180, -330 - lift, 160, -110 - lift, 110)
    legs = []
    for k, lx in enumerate((-140, -60, 50, 120)):
        ph = math.sin(t * 10 + k * 1.6) * 14 * tiptoe
        legs.append(rrect(lx - 30, -160 - lift, lx + 30, -ph * 0.3 - (lift * 0.2), 26))
    head = skia.Path(); head.addCircle(190, -300 - lift, 95)
    trunk = skia.Path(); trunk.moveTo(250, -280 - lift); trunk.cubicTo(330, -220 - lift, 300, -120 - lift, 340, -90 - lift + 20 * math.sin(t * 4))
    ear = skia.Path(); ear.addOval(skia.Rect(70, -400 - lift, 200, -230 - lift))
    shape = body
    for lg in legs:
        shape = skia.Op(shape, lg, skia.PathOp.kUnion_PathOp)
    shape = skia.Op(shape, head, skia.PathOp.kUnion_PathOp)
    c.drawPath(shape, stroke_paint(INK, lw * 2)); c.drawPath(shape, fill_paint(0xA9AECB))
    c.drawPath(trunk, stroke_paint(INK, 56)); c.drawPath(trunk, stroke_paint(0xA9AECB, 46))
    c.drawPath(ear, fill_paint(0x9399BA)); c.drawPath(ear, stroke_paint(INK, lw))
    c.drawCircle(225, -320 - lift, 12, fill_paint(INK)); c.drawCircle(221, -325 - lift, 4, fill_paint(0xFFFFFF))
    c.drawOval(skia.Rect(200, -295 - lift, 230, -280 - lift), fill_paint(0xFFB4A8, 120))
    c.restore()

def draw_horse_omnibus(c, x, y, s):
    """sepia silhouette 'old photo': horse pulling an omnibus"""
    c.save(); c.translate(x, y); c.scale(s, s)
    ink = fill_paint(0x5B3E2A)
    c.drawPath(rrect(-60, -300, 420, -90, 30), ink)            # carriage
    c.drawPath(rrect(-80, -330, 440, -300, 10), ink)
    for k in range(4):
        c.drawPath(rrect(-20 + k * 105, -270, 50 + k * 105, -190, 10), fill_paint(0xE8D3AE))
    for wx in (40, 330):
        c.drawCircle(wx, -80, 70, stroke_paint(0x5B3E2A, 14)); c.drawCircle(wx, -80, 12, ink)
    # horse
    c.drawPath(rrect(-420, -260, -160, -150, 55), ink)
    for lx in (-400, -350, -220, -180):
        c.drawPath(rrect(lx - 12, -170, lx + 12, -10, 10), ink)
    nk = skia.Path(); nk.moveTo(-390, -230); nk.lineTo(-460, -350); nk.lineTo(-420, -370); nk.lineTo(-350, -250); nk.close()
    c.drawPath(nk, ink)
    c.drawPath(rrect(-520, -390, -420, -330, 25), ink)
    c.drawPath(_seg(-160, -200, -60, -200), stroke_paint(0x5B3E2A, 10))
    c.restore()

def draw_cat(c, x, y, s, color=0x7A8AA6, look=0.0, t=0.0):
    c.save(); c.translate(x, y); c.scale(s, s)
    body = rrect(-60, -90, 60, 0, 45)
    head = skia.Path(); head.addCircle(0 + look * 10, -120, 45)
    e1 = skia.Path(); e1.moveTo(-38, -145); e1.lineTo(-30, -190); e1.lineTo(-8, -158); e1.close()
    e2 = skia.Path(); e2.moveTo(38, -145); e2.lineTo(30, -190); e2.lineTo(8, -158); e2.close()
    sh = skia.Op(skia.Op(skia.Op(body, head, skia.PathOp.kUnion_PathOp), e1, skia.PathOp.kUnion_PathOp), e2, skia.PathOp.kUnion_PathOp)
    tail = skia.Path(); tail.moveTo(55, -20); tail.cubicTo(120, -30, 110, -110 + 20 * math.sin(t * 5), 90, -140)
    c.drawPath(tail, stroke_paint(INK, 24)); c.drawPath(tail, stroke_paint(color, 15))
    c.drawPath(sh, stroke_paint(INK, 10)); c.drawPath(sh, fill_paint(color))
    for sd in (-1, 1):
        c.drawOval(skia.Rect(sd * 16 - 6 + look * 10, -132, sd * 16 + 6 + look * 10, -112), fill_paint(INK))
    c.restore()

# ------------------------------------------------------------------ ticket + punch
def draw_ticket(c, x, y, s, stars=1, rot=-6, glow=0.0, star_anim=1.0):
    c.save(); c.translate(x, y); c.rotate(rot); c.scale(s, s)
    t = rrect(-260, -130, 260, 130, 18)
    c.drawPath(t, stroke_paint(INK, 12)); c.drawPath(t, fill_paint(0xFFF3D6))
    c.drawPath(rrect(-260, -130, 260, -60, 18), fill_paint(0x3E7FD6))
    fx.kinetic_text(c, "CITY BUS", -40, -95, 44, 10, fill=0xFFFFFF, outline=0x2E66B5, rot=0, shadow=False)
    fx.kinetic_text(c, "ONE RIDE · ROUTE 42", -70, 10, 30, 10, fill=0x2B3556, outline=0xFFF3D6, rot=0, shadow=False)
    p = stroke_paint(0x2B3556, 3); p.setPathEffect(skia.DashPathEffect.Make([10, 8], 0))
    c.drawPath(_seg(130, -60, 130, 130), p)
    for k in range(stars):
        sc = star_anim if k == stars - 1 else 1.0
        _star(c, 175 + 0 * k, 40 - k * 75 if stars > 1 else 50, 34 * sc, glow)
    c.restore()

def _star(c, x, y, r, glow=0.0):
    p = skia.Path()
    for k in range(10):
        a = -math.pi / 2 + k * math.pi / 5
        rr = r if k % 2 == 0 else r * 0.45
        (p.moveTo if k == 0 else p.lineTo)(x + math.cos(a) * rr, y + math.sin(a) * rr)
    p.close()
    if glow > 0:
        gl = skia.Paint(Color=col(0xFFE07A, int(160 * glow)), AntiAlias=True, MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 30))
        c.drawCircle(x, y, r * 2.2, gl)
    c.drawPath(p, fill_paint(0x2A2C55)); c.drawPath(p, stroke_paint(0x8E7A4E, 3))

def draw_punch(c, x, y, s, closed=0.0):
    """ticket punch pliers held by a white mitt"""
    c.save(); c.translate(x, y); c.scale(s, s)
    a = 18 * (1 - closed)
    for sd in (-1, 1):
        c.save(); c.rotate(sd * a)
        arm = rrect(-30, -20, 380, 20, 18); arm.offset(0, sd * 26)
        c.drawPath(arm, stroke_paint(INK, 10)); c.drawPath(arm, fill_paint(0xC9CFDD))
        c.restore()
    c.drawCircle(0, 0, 34, fill_paint(0x8E93B0)); c.drawCircle(0, 0, 34, stroke_paint(INK, 8))
    c.drawCircle(300, 0, 70, fill_paint(0xFFFFFF)); c.drawCircle(300, 0, 70, stroke_paint(INK, 9))
    c.restore()

# ------------------------------------------------------------------ TV news
def draw_tv_frame(c, t, headline, sub, inner_fn):
    """broadcast frame: inner picture + lower third + ticker"""
    c.drawRect(skia.Rect(0, 0, W, H), fill_paint(0x14163A))
    inner = rrect(60, 60, W - 60, H - 60, 30)
    c.save(); c.clipPath(inner, doAntiAlias=True)
    inner_fn(c)
    # lower third
    c.drawRect(skia.Rect(60, H - 300, W - 60, H - 170), fill_paint(0xE8475F))
    c.drawRect(skia.Rect(60, H - 170, W - 60, H - 60), fill_paint(0x1E2140))
    fx.kinetic_text(c, headline, 120, H - 236, 70, 10, fill=0xFFFFFF, outline=0xA02539, rot=0, shadow=False, align="left")
    off = (t * 300) % 1800
    for k in range(3):
        fx.kinetic_text(c, sub, 120 - off + k * 1800, H - 115, 44, 10, fill=0xFFE07A, outline=0x1E2140, rot=0, shadow=False, align="left")
    c.drawPath(rrect(W - 330, 100, W - 100, 170, 14), fill_paint(0xE8475F))
    fx.kinetic_text(c, "LIVE", W - 215, 135, 44, 10, fill=0xFFFFFF, outline=0xA02539, rot=0, shadow=False)
    c.restore()
    c.drawPath(inner, stroke_paint(0x2A2C55, 16))
