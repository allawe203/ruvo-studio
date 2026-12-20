"""
Channel background style: busy, detailed city street at blue hour.
Backgrounds are richer and lower in contrast than the characters, so the calm,
simple round-head characters always read first.
"""
import math, random
import skia
from rig import (col, fill_paint, stroke_paint, INK, draw_character, Pose, View,
                 VARIANTS, HERO, lerp)

W, H = 1920, 1080
ARCH = 1.85   # architecture scale vs characters (door ~ 1.3x character height)
H0 = 430.0     # horizon (zoom 1)
GY1 = 610.0    # ground line of depth-1 layer (shop fronts)

BG_INK = 0x2A2C55          # background outlines are softer than character ink
SKY = [(0.0, 0x262A63), (0.45, 0x5B4A97), (0.78, 0xC27BA8), (1.0, 0xFFB58F)]
BUILD = [0x4E5E8C, 0x5D4F86, 0x3F6E86, 0x6B5B95, 0x48557F, 0x5A6A9A, 0x55477A]
WIN_ON = [0xFFD98A, 0xFFE9B8, 0xFFC56E, 0xBDEBFF]
WIN_OFF = 0x2E3561
AWN = [(0x2FB5A8, 0xF2EBD9), (0xE8475F, 0xF6EEDF), (0xFFC93C, 0x3A3F70), (0x7E5FE0, 0xF2EBD9)]
NEON = [0x5CF2FF, 0xFF6FD8, 0xB6FF6A, 0xFFE45C]
SIDEWALK = 0x8E90B8
SIDEWALK_L = 0xA3A5CA
CURB = 0xB9BAD8
ROAD = 0x464A73
ROAD_L = 0x555A84

def gy(d):
    return H0 + (GY1 - H0) / d

class Cam:
    def __init__(self, x=0.0, zoom=1.0, y=0.0, roll=0.0, cx=W / 2, cy=H / 2, shake=(0, 0)):
        self.x, self.zoom, self.y, self.roll = x, zoom, y, roll
        self.cx, self.cy, self.shake = cx, cy, shake

def layer(canvas, cam, d):
    """push the transform for a parallax layer at depth d (world x, y up = negative)"""
    canvas.save()
    canvas.translate(cam.cx + cam.shake[0], cam.cy + cam.shake[1])
    canvas.rotate(cam.roll)
    canvas.scale(cam.zoom, cam.zoom)
    canvas.translate(-cam.cx, -cam.cy)
    canvas.translate(W / 2 - cam.x / d, gy(d) - cam.y / d)
    canvas.scale(1 / d, 1 / d)

def to_screen(cam, d, x, y):
    sx = W / 2 - cam.x / d + x / d
    sy = gy(d) - cam.y / d + y / d
    sx = cam.cx + (sx - cam.cx) * cam.zoom
    sy = cam.cy + (sy - cam.cy) * cam.zoom
    c, s = math.cos(math.radians(cam.roll)), math.sin(math.radians(cam.roll))
    dx, dy = sx - cam.cx, sy - cam.cy
    return cam.cx + dx * c - dy * s + cam.shake[0], cam.cy + dx * s + dy * c + cam.shake[1]

def rrect(x0, y0, x1, y1, r):
    p = skia.Path(); p.addRRect(skia.RRect.MakeRectXY(skia.Rect(min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)), r, r)); return p

def lin_grad(x0, y0, x1, y1, stops):
    return skia.GradientShader.MakeLinear([skia.Point(x0, y0), skia.Point(x1, y1)],
                                         [col(c) for _, c in stops], [p for p, _ in stops])

# ----------------------------------------------------------------------------
PALETTES = {
    "morning": {"sky": [(0.0, 0x6FBDEB), (0.6, 0xB7E0F4), (1.0, 0xFFE3C9)], "tint": (0xFFF3E0, 22)},
    "noon":    {"sky": [(0.0, 0x3F9DEA), (0.7, 0x95CEF5), (1.0, 0xD3EDFA)], "tint": (0xFFFFFF, 0)},
    "grey":    {"sky": [(0.0, 0x5E6884), (0.7, 0x8C95AD), (1.0, 0xAEB3C3)], "tint": (0x4A5068, 45)},
    "sunset":  {"sky": SKY, "tint": (0xFF9E6D, 18)},
    "night":   {"sky": [(0.0, 0x10123A), (0.6, 0x2A2C63), (1.0, 0x5B4A97)], "tint": (0x101040, 50)},
}

def apply_tint(c, tod):
    col_, a = PALETTES[tod]["tint"]
    if a > 0:
        c.drawRect(skia.Rect(0, 0, W, H), fill_paint(col_, a))

class Street:
    def __init__(self, seed=7, x0=-6000, x1=26000, tod="sunset"):
        self.tod = tod
        R = random.Random(seed)
        self.R = R
        self.stars = [(R.uniform(0, W), R.uniform(0, 380), R.uniform(0.8, 2.2), R.random()) for _ in range(90)]
        self.clouds = [(R.uniform(-400, W + 400), R.uniform(120, 360), R.uniform(140, 320)) for _ in range(7)]
        # far skyline (depth 5)
        self.far = []
        x = x0 / 5 - 600
        while x < x1 / 5 + 800:
            w = R.uniform(90, 220); h = R.uniform(160, 520)
            self.far.append((x, w, h, R.random() < 0.25, R.randrange(3)))
            x += w * R.uniform(0.75, 1.05)
        # mid buildings (depth 2.2)
        self.mid = []
        x = x0 / 2.2 / ARCH - 500
        while x < x1 / 2.2 / ARCH + 800:
            w = R.uniform(240, 460); h = R.uniform(380, 900)
            self.mid.append(dict(x=x, w=w, h=h, c=R.choice(BUILD), win=R.random(), seed=R.random(),
                                 roof=R.randrange(4), tank=R.random() < 0.3, ant=R.random() < 0.35))
            x += w + R.uniform(-10, 40)
        # street level shops (depth 1)
        self.shops = []
        x = x0 / ARCH - 400
        while x < x1 / ARCH + 800:
            w = R.uniform(420, 720); h = R.uniform(560, 800)
            self.shops.append(dict(x=x, w=w, h=h, c=R.choice(BUILD), awn=R.choice(AWN), neon=R.choice(NEON),
                                   seed=R.random(), kind=R.randrange(5), props=R.randrange(6)))
            x += w + R.uniform(8, 30)
        # crowd on the sidewalk (depth 1, standing in front of shops)
        self.crowd = []
        x = x0
        names = list(VARIANTS.keys())
        while x < x1:
            x += R.uniform(260, 620)
            self.crowd.append(dict(x=x, o=VARIANTS[R.choice(names)], yaw=R.choice([20, 35, -20, -35, 60, -60, 10]),
                                   pose=R.randrange(4), ph=R.random(), sc=R.uniform(0.9, 1.05)))
        # foreground props (depth 0.55)
        self.fg = []
        x = x0
        while x < x1:
            x += R.uniform(1800, 2600)
            self.fg.append((x, R.randrange(3)))
        self.lamps = list(range(int(x0), int(x1), 900))
        self.bus = None
        self.birds = [(R.uniform(-2000, 8000), R.uniform(-1300, -900), R.random()) for _ in range(14)]

    # ------------------------------------------------------------------ sky
    def draw_sky(self, c, cam, t):
        c.save()
        c.translate(cam.cx + cam.shake[0], cam.cy + cam.shake[1]); c.rotate(cam.roll); c.translate(-cam.cx, -cam.cy)
        p = skia.Paint(Shader=lin_grad(0, -200, 0, H0 + 160, PALETTES[self.tod]["sky"]))
        c.drawRect(skia.Rect(-600, -600, W + 600, H + 600), p)
        if self.tod not in ("sunset", "night"):
            sx = 1450 - cam.x * 0.01
            if self.tod != "grey":
                c.drawCircle(sx, 170, 140, fill_paint(0xFFF6D8, 60)); c.drawCircle(sx, 170, 70, fill_paint(0xFFF6D8))
            for (x, y, w_) in self.clouds:
                xx = (x - cam.x * 0.03 + t * 8) % (W + 800) - 400
                for k in range(4):
                    c.drawOval(skia.Rect(xx + k * w_ * 0.22 - w_ * 0.3, y - w_ * 0.12 + (k % 2) * 6, xx + k * w_ * 0.22 + w_ * 0.3, y + w_ * 0.1),
                               fill_paint(0xFFFFFF if self.tod != "grey" else 0xC5C9D6, 200))
            c.restore()
            return
        for (x, y, r, ph) in self.stars:
            a = int(120 + 100 * math.sin(t * 2 + ph * 9))
            c.drawCircle(x, y * 0.8 - 80, r, fill_paint(0xFFFFFF, a))
        # moon
        mx, my = 1500 - cam.x * 0.01, 150
        c.drawCircle(mx, my, 110, fill_paint(0xFFE9C4, 30))
        c.drawCircle(mx, my, 62, fill_paint(0xFFF1D6))
        c.drawCircle(mx - 18, my - 10, 11, fill_paint(0xF2DDBA))
        c.drawCircle(mx + 20, my + 16, 8, fill_paint(0xF2DDBA))
        for (x, y, w) in self.clouds:
            xx = (x - cam.x * 0.03 + t * 8) % (W + 800) - 400
            for k in range(4):
                c.drawOval(skia.Rect(xx + k * w * 0.22 - w * 0.3, y - w * 0.1 + (k % 2) * 6, xx + k * w * 0.22 + w * 0.3, y + w * 0.08), fill_paint(0xF7C7C9, 60))
        c.restore()

    # ------------------------------------------------------------------ far
    def haze(self, c, alpha, top_frac=0.0):
        """v2 atmospheric depth: fade a layer towards the horizon colour of the sky"""
        hc = PALETTES.get(self.tod, PALETTES["sunset"])["sky"][-1][1]
        c.drawRect(skia.Rect(-400, -400, W + 400, H + 400), skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeLinear(
            [skia.Point(0, H * top_frac), skia.Point(0, H * 0.75)], [col(hc, int(alpha * 0.6)), col(hc, alpha)])))

    def draw_far(self, c, cam):
        c.saveLayer(None, skia.Paint(ImageFilter=skia.ImageFilters.Blur(2.2, 2.2)))
        self._draw_far(c, cam)
        self.haze(c, 95)
        c.restore()

    def _draw_far(self, c, cam):
        d = 5.0
        layer(c, cam, d)
        for (x, w, h, spire, k) in self.far:
            X = x * d
            c.drawRect(skia.Rect(X, -h * d * 0.42 - 80 * d, X + w * d, 40 * d), fill_paint(0x5E5797))
        for (x, w, h, spire, k) in self.far:
            X = x * d; top = -h * d * 0.42 - 80 * d
            if spire:
                c.drawRect(skia.Rect(X + w * d * 0.45, top - 160 * d * 0.4, X + w * d * 0.55, top), fill_paint(0x5E5797))
                c.drawCircle(X + w * d * 0.5, top - 160 * d * 0.4, 5 * d, fill_paint(0xFF6F8E))
            for j in range(int(h * 0.42 / 30)):
                for i in range(int(w / 26)):
                    if (i * 7 + j * 13 + int(x)) % 5 == 0:
                        c.drawRect(skia.Rect(X + (10 + i * 26) * d, top + (16 + j * 30) * d, X + (18 + i * 26) * d, top + (26 + j * 30) * d), fill_paint(0xFFD98A, 150))
        c.restore()

    # ------------------------------------------------------------------ mid
    def draw_mid(self, c, cam, t):
        d = 2.2
        layer(c, cam, d)
        c.scale(ARCH, ARCH)
        left = (cam.x - (W / cam.zoom) * d * 0.6) / ARCH - 1200
        right = (cam.x + (W / cam.zoom) * d * 0.6) / ARCH + 1200
        for b in self.mid:
            X = b["x"] * d; w = b["w"] * d; h = b["h"] * d
            if X + w < left or X > right:
                continue
            top = -h
            body = rrect(X, top, X + w, 60, 10)
            c.drawPath(body, fill_paint(b["c"]))
            # side shading strip
            c.drawRect(skia.Rect(X + w * 0.86, top + 6, X + w, 60), fill_paint(0x000000, 28))
            # cornice
            c.drawRect(skia.Rect(X - 10, top, X + w + 10, top + 26), fill_paint(0x343B6B, 200))
            R = random.Random(b["seed"])
            cols = max(2, int(w / 120)); rows = max(3, int(h / 150))
            ww = w / cols
            for j in range(rows):
                for i in range(cols):
                    wx = X + i * ww + ww * 0.22; wy = top + 70 + j * 150
                    if wy > -160:
                        continue
                    on = R.random() < 0.55
                    cc = R.choice(WIN_ON) if on else WIN_OFF
                    flick = 1.0
                    win = rrect(wx, wy, wx + ww * 0.56, wy + 92, 8)
                    c.drawPath(win, fill_paint(cc))
                    if on and R.random() < 0.4:   # curtain / plant silhouettes
                        c.drawRect(skia.Rect(wx, wy, wx + ww * 0.18, wy + 92), fill_paint(0xE58F6B, 160))
                    if on and R.random() < 0.25:
                        c.drawCircle(wx + ww * 0.36, wy + 74, 16, fill_paint(0x3D7A62, 220))
                    c.drawRect(skia.Rect(wx - 6, wy + 92, wx + ww * 0.56 + 6, wy + 104), fill_paint(0x343B6B))
                    if R.random() < 0.18:   # AC unit
                        c.drawPath(rrect(wx + ww * 0.1, wy + 104, wx + ww * 0.42, wy + 150, 5), fill_paint(0xC9CDE6))
                        c.drawCircle(wx + ww * 0.26, wy + 127, 12, fill_paint(0x8D93BE))
                    if R.random() < 0.12:   # balcony rail
                        rail = skia.Path(); rail.moveTo(wx - 14, wy + 70); rail.lineTo(wx + ww * 0.56 + 14, wy + 70)
                        c.drawPath(rail, stroke_paint(0x2A3160, 6))
                        for q in range(6):
                            px = wx - 10 + q * (ww * 0.56 + 20) / 5
                            l = skia.Path(); l.moveTo(px, wy + 70); l.lineTo(px, wy + 104)
                            c.drawPath(l, stroke_paint(0x2A3160, 4))
            if b["tank"]:
                tx = X + w * 0.25
                c.drawPath(rrect(tx, top - 130, tx + 110, top - 30, 20), fill_paint(0x6E5A7E))
                for q in (0, 1):
                    l = skia.Path(); l.moveTo(tx + 15 + q * 80, top - 30); l.lineTo(tx + 10 + q * 90, top)
                    c.drawPath(l, stroke_paint(0x3B3466, 8))
            if b["ant"]:
                ax = X + w * 0.7
                l = skia.Path(); l.moveTo(ax, top); l.lineTo(ax, top - 220)
                c.drawPath(l, stroke_paint(0x343B6B, 7))
                blink = 255 if (t * 1.3 + b["seed"]) % 1.0 < 0.5 else 60
                c.drawCircle(ax, top - 224, 9, fill_paint(0xFF5D7A, blink))
            # billboard on some
            if b["roof"] == 0 and w > 600:
                bx = X + w * 0.15
                c.drawPath(rrect(bx, top - 260, bx + w * 0.6, top - 60, 10), fill_paint(0x2C2F5E))
                c.drawPath(rrect(bx + 14, top - 246, bx + w * 0.6 - 14, top - 74, 6), fill_paint(0x3B8FC9))
                c.drawCircle(bx + w * 0.16, top - 160, 50, fill_paint(0xFFFFFF))
                c.drawPath(rrect(bx + w * 0.27, top - 200, bx + w * 0.52, top - 176, 10), fill_paint(0xFFFFFF, 220))
                c.drawPath(rrect(bx + w * 0.27, top - 156, bx + w * 0.46, top - 136, 10), fill_paint(0xFFFFFF, 150))
        c.restore()
        self.haze(c, 42, 0.2)       # v2: haze to push the mid buildings back

    # ------------------------------------------------------------------ shops
    def draw_shops(self, c, cam, t):
        d = 1.0
        layer(c, cam, d)
        c.scale(ARCH, ARCH)
        left = (cam.x - W / cam.zoom * 0.7) / ARCH - 900
        right = (cam.x + W / cam.zoom * 0.7) / ARCH + 900
        for s in self.shops:
            X, w, h = s["x"], s["w"], s["h"]
            if X + w < left or X > right:
                continue
            self.shop(c, s, t)
        # string lights across the street (catenary between shop tops)
        for s in self.shops:
            X, w = s["x"], s["w"]
            if X + w < left or X > right:
                continue
            x0, x1 = X + 40, X + w + 40
            pts = []
            for q in range(13):
                u = q / 12
                pts.append((lerp(x0, x1, u), -560 + 90 * math.sin(math.pi * u)))
            wire = skia.Path(); wire.moveTo(*pts[0])
            for p in pts[1:]:
                wire.lineTo(*p)
            c.drawPath(wire, stroke_paint(0x2A2C55, 3))
            for q, p in enumerate(pts[1:-1]):
                bc = [0xFFE07A, 0xFF8FB0, 0x8FE9FF, 0xB6FF6A][q % 4]
                on = 0.6 + 0.4 * math.sin(t * 5 + q + X)
                c.drawCircle(p[0], p[1] + 12, 18, fill_paint(bc, int(70 * on)))
                c.drawCircle(p[0], p[1] + 12, 8, fill_paint(bc))
        c.restore()

    def shop(self, c, s, t, X=None):
        """one shop front in shop space (ground at y=0, x from X to X+w)"""
        X = s["x"] if X is None else X
        w, h = s["w"], s["h"]
        R = random.Random(s["seed"])
        c.drawPath(rrect(X, -h, X + w, 10, 6), fill_paint(s["c"]))
        c.drawRect(skia.Rect(X, -h, X + w, -h + 22), fill_paint(0x343B6B, 210))
        # upper floor windows
        for i in range(2):
            wx = X + 40 + i * (w - 80) / 2
            ww = (w - 80) / 2 - 30
            win = rrect(wx, -h + 60, wx + ww, -h + 200, 10)
            on = R.random() < 0.6
            c.drawPath(win, fill_paint(R.choice(WIN_ON) if on else WIN_OFF))
            l = skia.Path(); l.moveTo(wx + ww / 2, -h + 60); l.lineTo(wx + ww / 2, -h + 200)
            c.drawPath(l, stroke_paint(0x343B6B, 6))
            c.drawRect(skia.Rect(wx - 8, -h + 200, wx + ww + 8, -h + 214), fill_paint(0x343B6B))
            if R.random() < 0.5:   # flower box
                c.drawPath(rrect(wx + 6, -h + 214, wx + ww - 6, -h + 240, 6), fill_paint(0x8B5E4E))
                for q in range(5):
                    c.drawCircle(wx + 20 + q * (ww - 40) / 4, -h + 210, 13, fill_paint([0xFF7BA6, 0xFFE07A, 0x7DE3A8][q % 3]))
        # shop window (lit)
        sw0, sw1 = X + 30, X + w - 30
        top = -310
        c.drawPath(rrect(sw0, top, sw1, -20, 8), fill_paint(0xFFE3A3))
        glow = skia.Paint(Shader=lin_grad(0, top, 0, -20, [(0, 0xFFF1C9), (1, 0xFFC97A)]))
        c.drawPath(rrect(sw0 + 10, top + 10, sw1 - 10, -30, 6), glow)
        # display goods silhouettes
        k = s["kind"]
        for q in range(int((sw1 - sw0) / 90)):
            gx = sw0 + 40 + q * 90
            if k == 0:     # bakery: round breads
                c.drawOval(skia.Rect(gx - 30, -90, gx + 30, -55), fill_paint(0xD98A4E))
                c.drawRect(skia.Rect(gx - 40, -55, gx + 40, -45), fill_paint(0x8B5E4E))
            elif k == 1:   # books
                for z in range(4):
                    c.drawRect(skia.Rect(gx - 30 + z * 15, -150 + (z % 2) * 12, gx - 18 + z * 15, -40), fill_paint([0x3E6FB0, 0xE8475F, 0x2FB5A8, 0xFFC93C][z]))
            elif k == 2:   # plants
                c.drawPath(rrect(gx - 22, -80, gx + 22, -30, 6), fill_paint(0xC0704F))
                c.drawCircle(gx, -105, 34, fill_paint(0x3FA37A)); c.drawCircle(gx - 18, -125, 20, fill_paint(0x58BF8F))
            elif k == 3:   # sneakers shop
                c.drawPath(rrect(gx - 34, -140, gx + 30, -112, 14), fill_paint(0xFFFFFF))
                c.drawRect(skia.Rect(gx - 40, -110, gx + 40, -100), fill_paint(0x8B5E4E))
                c.drawPath(rrect(gx - 34, -70, gx + 30, -42, 14), fill_paint([0x4CC9F0, 0x9B7BFF, 0x3DDC97][q % 3]))
            else:          # cafe cups
                c.drawPath(rrect(gx - 20, -80, gx + 20, -40, 8), fill_paint(0xFFFFFF))
                st = skia.Path(); st.moveTo(gx - 6, -90); st.quadTo(gx + 8, -110, gx - 4, -130)
                c.drawPath(st, stroke_paint(0xFFFFFF, 4, 140))
        # door
        dx = X + w * 0.5 + (R.random() - 0.5) * w * 0.3
        c.drawPath(rrect(dx - 55, -250, dx + 55, 0, 8), fill_paint(0x6A4A5E))
        c.drawPath(rrect(dx - 40, -230, dx + 40, -110, 6), fill_paint(0xFFE9B8, 220))
        c.drawCircle(dx + 36, -120, 6, fill_paint(0xFFD15C))
        c.drawRect(skia.Rect(sw0 - 10, -24, sw1 + 10, 0), fill_paint(0x343B6B))
        # awning (striped, scalloped)
        a1, a2 = s["awn"]
        aw = skia.Path(); aw.moveTo(X + 10, -380); aw.lineTo(X + w - 10, -380); aw.lineTo(X + w + 20, -300); aw.lineTo(X - 20, -300); aw.close()
        c.drawPath(aw, fill_paint(a1))
        c.save(); c.clipPath(aw, doAntiAlias=True)
        n = int(w / 60)
        for q in range(n + 2):
            sx = X - 20 + q * (w + 40) / n
            if q % 2 == 0:
                st = skia.Path(); st.moveTo(sx + 15, -380); st.lineTo(sx + 15 + (w + 40) / n * 0.5, -380)
                st.lineTo(sx + (w + 40) / n * 0.5, -300); st.lineTo(sx, -300); st.close()
                c.drawPath(st, fill_paint(a2))
        c.restore()
        for q in range(n + 1):
            sx = X - 20 + (q + 0.5) * (w + 40) / n
            c.drawCircle(sx, -300, (w + 40) / n * 0.5, fill_paint(a1 if q % 2 else a2))
        c.drawRect(skia.Rect(X - 20, -306, X + w + 20, -298), fill_paint(0x000000, 40))
        # neon sign (abstract glyph + bar) with glow
        nc = s["neon"]
        ny = -h + 270
        gl = skia.Paint(Color=col(nc, 90), AntiAlias=True, MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 18))
        sign = rrect(X + w * 0.25, ny, X + w * 0.75, ny + 60, 30)
        c.drawPath(sign, gl)
        c.drawPath(sign, stroke_paint(nc, 7))
        c.drawCircle(X + w * 0.25 + 30, ny + 30, 14, stroke_paint(nc, 5))
        l = skia.Path(); l.moveTo(X + w * 0.25 + 60, ny + 30); l.lineTo(X + w * 0.75 - 30, ny + 30)
        c.drawPath(l, stroke_paint(nc, 6))
        # sidewalk props in front of shop
        pr = s["props"]
        px = X + w * 0.15
        if pr == 0:   # bench
            c.drawPath(rrect(px, -70, px + 160, -52, 6), fill_paint(0x8B5E4E))
            c.drawPath(rrect(px, -120, px + 160, -100, 6), fill_paint(0x8B5E4E))
            for q in (10, 140):
                c.drawRect(skia.Rect(px + q, -52, px + q + 10, 0), fill_paint(0x2A2F4F))
        elif pr == 1:  # crates of apples
            for q in range(2):
                c.drawPath(rrect(px + q * 90, -80, px + q * 90 + 80, 0, 4), fill_paint(0xB07A4F))
                for z in range(3):
                    c.drawCircle(px + q * 90 + 16 + z * 24, -86, 13, fill_paint([0xE8475F, 0x7DD37A][q]))
        elif pr == 2:  # sandwich board
            bd = skia.Path(); bd.moveTo(px, 0); bd.lineTo(px + 35, -150); bd.lineTo(px + 70, 0); bd.close()
            c.drawPath(bd, fill_paint(0x2F3352))
            c.drawPath(rrect(px + 18, -110, px + 52, -40, 4), fill_paint(0xF2EBD9))
        elif pr == 3:  # big plant pot
            c.drawPath(rrect(px, -90, px + 80, 0, 10), fill_paint(0xC0704F))
            for q in range(5):
                c.drawCircle(px + 10 + q * 15, -120 - (q % 2) * 30, 34, fill_paint(0x3FA37A if q % 2 else 0x58BF8F))
        elif pr == 4:  # bike
            for q in (0, 120):
                c.drawCircle(px + q, -45, 42, stroke_paint(0x2A2F4F, 8))
            fr = skia.Path(); fr.moveTo(px, -45); fr.lineTo(px + 50, -100); fr.lineTo(px + 120, -45); fr.moveTo(px + 50, -100); fr.lineTo(px + 100, -100); fr.lineTo(px + 120, -45)
            c.drawPath(fr, stroke_paint(0xE8475F, 8))
        else:          # trash bin
            c.drawPath(rrect(px, -110, px + 70, 0, 12), fill_paint(0x3F8F7A))
            c.drawPath(rrect(px - 6, -122, px + 76, -104, 8), fill_paint(0x2F6F5E))

    # ------------------------------------------------------------------ ground
    def draw_ground(self, c, cam):
        """sidewalk from depth 1 to 0.66, curb, road below (perspective tile lines)"""
        c.save()
        c.translate(cam.cx + cam.shake[0], cam.cy + cam.shake[1]); c.rotate(cam.roll)
        c.scale(cam.zoom, cam.zoom); c.translate(-cam.cx, -cam.cy)
        y1 = gy(1.0) - cam.y; y2 = gy(0.66) - cam.y / 0.66; y3 = gy(0.62) - cam.y / 0.62
        c.drawRect(skia.Rect(-3000, y1, W + 3000, y2), fill_paint(SIDEWALK))
        c.drawRect(skia.Rect(-3000, y1, W + 3000, y1 + 10), fill_paint(0x000000, 35))
        # tile lines: constant world x, drawn from depth 1 to depth 0.66
        step = 160
        start = int((cam.x - 4000) // step) * step
        for X in range(start, int(cam.x + 4000), step):
            a = W / 2 + (X - cam.x) / 1.0; b = W / 2 + (X - cam.x) / 0.66
            l = skia.Path(); l.moveTo(a, y1); l.lineTo(b, y2)
            c.drawPath(l, stroke_paint(0x7A7CA6, 3))
        for dd in (0.9, 0.79, 0.71):
            yy = gy(dd) - cam.y / dd
            l = skia.Path(); l.moveTo(-3000, yy); l.lineTo(W + 3000, yy)
            c.drawPath(l, stroke_paint(0x7A7CA6, 3))
        c.drawRect(skia.Rect(-3000, y2, W + 3000, y3), fill_paint(CURB))
        c.drawRect(skia.Rect(-3000, y3, W + 3000, H + 3000), fill_paint(ROAD))
        c.drawRect(skia.Rect(-3000, y3, W + 3000, y3 + 14), fill_paint(0x000000, 50))
        # lane dashes at depth 0.45
        yd = gy(0.45) - cam.y / 0.45
        dstep = 700
        start = int((cam.x - 6000) // dstep) * dstep
        for X in range(start, int(cam.x + 6000), dstep):
            a = W / 2 + (X - cam.x) / 0.45
            c.drawPath(rrect(a, yd, a + 300 / 0.45, yd + 16, 8), fill_paint(0xE9E3C8, 200))
        c.restore()

    # ------------------------------------------------------------------ lamps
    def draw_lamps(self, c, cam, t):
        d = 0.96
        layer(c, cam, d)
        left = cam.x - W / cam.zoom * d * 0.8 - 400; right = cam.x + W / cam.zoom * d * 0.8 + 400
        for X in self.lamps:
            if X < left or X > right:
                continue
            gl = skia.Paint(Color=col(0xFFD88A, 70), AntiAlias=True, MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 60))
            c.drawCircle(X + 90, -820, 120, gl)
            c.drawPath(rrect(X - 12, -800, X + 12, 0, 8), fill_paint(0x2A2F4F))
            c.drawPath(rrect(X - 26, -40, X + 26, 0, 8), fill_paint(0x2A2F4F))
            arm = skia.Path(); arm.moveTo(X, -790); arm.quadTo(X + 10, -860, X + 90, -850)
            c.drawPath(arm, stroke_paint(0x2A2F4F, 14))
            c.drawPath(rrect(X + 50, -860, X + 130, -830, 14), fill_paint(0x2A2F4F))
            c.drawOval(skia.Rect(X + 60, -836, X + 120, -818), fill_paint(0xFFE7A8))
            # hanging flower basket + banner
            c.drawCircle(X, -560, 34, fill_paint(0x3FA37A))
            for q in range(5):
                c.drawCircle(X - 26 + q * 13, -585 + (q % 2) * 10, 10, fill_paint([0xFF7BA6, 0xFFE07A, 0xFFFFFF][q % 3]))
            c.drawPath(rrect(X + 12, -760, X + 90, -620, 6), fill_paint([0x2FB5A8, 0xE8475F, 0x7E5FE0][(X // 900) % 3]))
            c.drawCircle(X + 51, -690, 18, fill_paint(0xFFFFFF, 200))
        c.restore()

    # ------------------------------------------------------------------ crowd
    def draw_crowd(self, c, cam, t, hero_x=None, look=True):
        d = 1.0
        left = cam.x - W / cam.zoom * 0.7 - 300; right = cam.x + W / cam.zoom * 0.7 + 300
        for i, p in enumerate(self.crowd):
            X = p["x"]
            if X < left or X > right:
                continue
            sx, sy = to_screen(cam, d, X, 30)
            k = cam.zoom / d
            pose = Pose(expr="neutral")
            if p["pose"] == 1:
                pose = Pose(expr="happy", r_sh=60, r_el=110, r_abd=10)  # holding phone/cup
            elif p["pose"] == 2:
                pose = Pose(expr="neutral", l_abd=20, r_abd=20, l_el=70, r_el=70, l_sh=10, r_sh=10)
            elif p["pose"] == 3:
                pose = Pose(expr="happy", l_sh=-10, r_sh=8)
            yaw = p["yaw"]
            if look and hero_x is not None:
                # heads follow the hero (screen x) as he passes, eyes widen when close
                dx = (hero_x - sx) / max(0.1, cam.zoom)
                tgt = max(-75, min(75, dx * 0.08))
                pose.head_yaw = tgt - yaw * 0.5
                if abs(dx) < 500:
                    pose.expr = "surprised"
            pose.blink = 1.0 if ((t * 0.7 + p["ph"]) % 1.0) < 0.04 else 0.0
            draw_character(c, pose, View(x=sx, y=sy, scale=p['sc'] * k, yaw=yaw, roll=cam.roll), outfit=p["o"], shadow_alpha=45)

    # ------------------------------------------------------------------ fg
    def draw_fg(self, c, cam, blur=0.0):
        d = 0.42
        layer(c, cam, d)
        left = cam.x - W / cam.zoom * d * 0.8 - 400; right = cam.x + W / cam.zoom * d * 0.8 + 400
        p_dark = fill_paint(0x1D2045, 150)
        if blur > 0:
            p_dark.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur))
        for (X, k) in self.fg:
            if X < left or X > right:
                continue
            if k == 0:   # hydrant
                c.drawPath(rrect(X, -150, X + 90, 60, 20), p_dark)
                c.drawCircle(X + 45, -150, 48, p_dark)
            elif k == 1: # sign pole
                c.drawPath(rrect(X, -1200, X + 30, 60, 10), p_dark)
                c.drawCircle(X + 15, -1200, 90, p_dark)
            else:        # shrub
                for q in range(5):
                    c.drawCircle(X + q * 70, -40 - (q % 2) * 40, 90, p_dark)
        c.restore()

    def draw_birds(self, c, cam, t):
        layer(c, cam, 1.6)
        for (x, y, ph) in self.birds:
            xx = x + t * 120
            f = math.sin(t * 12 + ph * 10) * 18
            b = skia.Path(); b.moveTo(xx - 26, y - f); b.quadTo(xx - 10, y - 10, xx, y); b.quadTo(xx + 10, y - 10, xx + 26, y - f)
            c.drawPath(b, stroke_paint(0x2A2C55, 6))
        c.restore()

    def draw_all(self, c, cam, t, hero_x=None, crowd=True, fg=True, fg_blur=0.0):
        self.draw_sky(c, cam, t)
        self.draw_far(c, cam)
        self.draw_birds(c, cam, t)
        self.draw_mid(c, cam, t)
        self.draw_shops(c, cam, t)
        self.draw_ground(c, cam)
        if crowd:
            self.draw_crowd(c, cam, t, hero_x)
        self.draw_lamps(c, cam, t)
