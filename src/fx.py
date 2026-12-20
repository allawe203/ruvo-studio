"""Shared effects: blur, dust, speed lines, kinetic text, perspective helpers."""
import math, random
import skia
from rig import col, fill_paint, stroke_paint, INK, lerp

W, H = 1920, 1080

def surface():
    return skia.Surface(W, H)

def blurred(canvas, draw_fn, sx, sy=None):
    """render draw_fn(canvas) offscreen, composite blurred"""
    sy = sx if sy is None else sy
    s = surface(); cc = s.getCanvas(); cc.clear(skia.ColorTRANSPARENT)
    draw_fn(cc)
    img = s.makeImageSnapshot()
    p = skia.Paint(ImageFilter=skia.ImageFilters.Blur(sx, sy, skia.TileMode.kClamp))
    canvas.drawImage(img, 0, 0, skia.SamplingOptions(), p)

def vignette(canvas, strength=110):
    sh = skia.GradientShader.MakeRadial(skia.Point(W / 2, H / 2), W * 0.72,
                                        [skia.Color(0, 0, 0, 0), skia.Color(10, 8, 30, 0), skia.Color(10, 8, 30, strength)],
                                        [0.0, 0.6, 1.0])
    canvas.drawRect(skia.Rect(0, 0, W, H), skia.Paint(Shader=sh))

# ---------------------------------------------------------------- dust
def dust_burst(canvas, x, y, age, seed=1, n=14, spread=260, size=60, color=0xE9E6F7, dir_bias=(0, 0), flat=0.45, life=0.9):
    """cartoon dust puffs: expanding, rising a little, fading."""
    if age < 0 or age > life:
        return
    R = random.Random(seed)
    u = age / life
    e = 1 - (1 - u) ** 3
    a = int(255 * (1 - u) ** 1.3)
    for i in range(n):
        ang = R.uniform(math.pi * 1.0, math.pi * 2.0) if flat > 0 else R.uniform(0, 2 * math.pi)
        sp = R.uniform(0.4, 1.0) * spread
        px = x + math.cos(ang) * sp * e + dir_bias[0] * e
        py = y + math.sin(ang) * sp * e * flat + dir_bias[1] * e - 30 * e
        r = size * R.uniform(0.55, 1.1) * (0.5 + 0.8 * e)
        canvas.drawCircle(px, py, r, fill_paint(color, int(a * 0.9)))
        canvas.drawCircle(px - r * 0.25, py - r * 0.25, r * 0.55, fill_paint(0xFFFFFF, int(a * 0.5)))

def debris(canvas, x, y, age, seed=3, n=10, spread=420, size=12, color=0x8E90B8, g=1600, life=1.0):
    if age < 0 or age > life:
        return
    R = random.Random(seed)
    for i in range(n):
        vx = R.uniform(-1, 1) * spread
        vy = -R.uniform(0.5, 1.0) * spread * 1.4
        px = x + vx * age; py = y + vy * age + 0.5 * g * age * age
        r = size * R.uniform(0.6, 1.4)
        p = skia.Path()
        rot = R.uniform(0, 6.28) + age * 8
        for k in range(5):
            aa = rot + k * 2 * math.pi / 5
            rr = r * (0.7 + 0.3 * ((k * 7) % 3) / 2)
            (p.moveTo if k == 0 else p.lineTo)(px + math.cos(aa) * rr, py + math.sin(aa) * rr)
        p.close()
        canvas.drawPath(p, fill_paint(color, int(255 * (1 - age / life))))

def shock_ring(canvas, x, y, age, life=0.5, r1=700, flat=0.32, width=26, color=0xFFFFFF):
    if age < 0 or age > life:
        return
    u = age / life
    e = 1 - (1 - u) ** 2
    r = r1 * e
    a = int(230 * (1 - u))
    canvas.drawOval(skia.Rect(x - r, y - r * flat, x + r, y + r * flat), stroke_paint(color, width * (1 - u) + 2, a))

# ---------------------------------------------------------------- speed lines
def speed_lines(canvas, t, seed=5, n=26, y0=0, y1=H, length=(300, 900), speed=5200, alpha=150, direction=-1, width=(3, 9), color=0xFFFFFF, x0=0, x1=W):
    R = random.Random(seed)
    for i in range(n):
        y = R.uniform(y0, y1)
        L = R.uniform(*length)
        off = R.uniform(0, W + L)
        x = ((off + t * speed) % (W + 2 * L)) - L
        if direction < 0:
            x = W - x
        w = R.uniform(*width)
        if x + L < x0 or x > x1:
            continue
        a = int(alpha * R.uniform(0.4, 1.0))
        p = skia.Path(); p.moveTo(x, y); p.lineTo(x + L * direction * -1, y)
        canvas.drawPath(p, stroke_paint(color, w, a))

def radial_lines(canvas, cx, cy, t, n=40, r0=420, r1=1400, alpha=90, seed=9):
    R = random.Random(seed)
    for i in range(n):
        a = R.uniform(0, 2 * math.pi)
        ph = (R.random() + t * 2.5) % 1.0
        ra = lerp(r0, r1, ph); rb = ra + R.uniform(80, 260)
        p = skia.Path()
        p.moveTo(cx + math.cos(a) * ra, cy + math.sin(a) * ra)
        p.lineTo(cx + math.cos(a) * rb, cy + math.sin(a) * rb)
        canvas.drawPath(p, stroke_paint(0xFFFFFF, R.uniform(3, 8), int(alpha * (1 - ph))))

# ---------------------------------------------------------------- text
_TF = {}
def typeface(weight="black"):
    if weight not in _TF:
        st = {"black": skia.FontStyle(900, 5, skia.FontStyle.kUpright_Slant), "bold": skia.FontStyle.Bold(), "semibold": skia.FontStyle(600, 5, skia.FontStyle.kUpright_Slant)}[weight]
        _TF[weight] = skia.Typeface("Inter Display", st)
    return _TF[weight]

def text_path(text, size, weight="black"):
    font = skia.Font(typeface(weight), size)
    blob = skia.TextBlob(text, font)
    # path of glyphs
    path = skia.Path()
    glyphs = font.textToGlyphs(text)
    pos = font.getXPos(glyphs)
    for g, x in zip(glyphs, pos):
        gp = font.getPath(g)
        if gp is not None:
            gp.offset(x, 0)
            path.addPath(gp)
    width = font.measureText(text)
    return path, width

def kinetic_text(canvas, text, x, y, size, age, fill=0xFFFFFF, outline=INK, shadow=True, rot=-4, weight="black",
                 pop=0.22, align="center", out_age=None, accent=None):
    """pop-in with overshoot, slight rotation, thick ink outline and drop shadow."""
    if age < 0:
        return
    u = min(1.0, age / pop)
    s = 1 + 0.35 * math.sin(u * math.pi) * (1 - u) if u < 1 else 1.0
    s = (0.2 + 0.8 * (1 - (1 - u) ** 3)) * s
    a = 255
    if out_age is not None and out_age > 0:
        v = min(1.0, out_age / 0.15)
        s *= 1 + 0.15 * v; a = int(255 * (1 - v))
        if a <= 0:
            return
    path, w = text_path(text, size, weight)
    ox = -w / 2 if align == "center" else 0
    canvas.save()
    canvas.translate(x, y); canvas.rotate(rot); canvas.scale(s, s); canvas.translate(ox, size * 0.36)
    if shadow:
        sp = skia.Path(path); sp.offset(size * 0.06, size * 0.08)
        canvas.drawPath(sp, stroke_paint(outline, size * 0.16, int(a * 0.55)))
        canvas.drawPath(sp, fill_paint(outline, int(a * 0.55)))
    canvas.drawPath(path, stroke_paint(outline, size * 0.16, a))
    canvas.drawPath(path, fill_paint(fill, a))
    canvas.restore()
    return w

# ---------------------------------------------------------------- perspective
def quad_matrix(src, dst):
    """homography mapping 4 src points to 4 dst points"""
    m = skia.Matrix()
    m.setPolyToPoly([skia.Point(*p) for p in src], [skia.Point(*p) for p in dst])
    return m

def flash(canvas, a, color=0xFFFFFF):
    if a > 0:
        canvas.drawRect(skia.Rect(0, 0, W, H), fill_paint(color, int(255 * min(1, a))))
