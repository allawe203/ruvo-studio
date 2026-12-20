"""
Ruvo character rig (placeholder name) - the ONE source of truth for the main character.

Every shot, sheet and thumbnail must draw the character through `draw_character()`
so proportions, colours and line weight never change between scenes.

Model: a small pseudo-3D skeleton (joints in 3D, character-local units where the
head radius is 50) projected to 2D with yaw / pitch / roll and optional perspective.
Shapes are smooth capsules and rounded paths only - nothing boxy.

Local axes: X = screen-right in front view, Y = down, Z = towards camera (forward).
"""
import math
from dataclasses import dataclass, field, replace
import skia

# ----------------------------------------------------------------------------
# Locked design constants (do not change per shot)
# ----------------------------------------------------------------------------
HEAD_R = 50.0
NECK = 6.0
TORSO = 88.0            # neck base -> pelvis
SHOULDER_W = 37.0       # half width
HIP_W = 22.0
UPPER_ARM = 45.0
FOREARM = 42.0
THIGH = 55.0
SHIN = 52.0
FOOT_FWD = 30.0
FOOT_BACK = 9.0
ANKLE_H = 10.0          # ankle above sole

W_UPPER_ARM = 25.0
W_FOREARM = 23.0
W_THIGH = 33.0
W_SHIN = 29.0
W_SHOE = 25.0
HAND_R = 13.5
LINE = 4.2              # outline width in local units (scaled with character)

INK = 0x1B1F33          # outline colour (deep navy, never pure black)

@dataclass
class Outfit:
    hoodie: int = 0xFF6B35      # hero orange
    hoodie_shade: int = 0xD9512A
    hoodie_dark: int = 0xB8421F # cuffs / hem / hood inner
    pants: int = 0x2B3556
    pants_shade: int = 0x1F2742
    shoe: int = 0xF6F7FB
    shoe_accent: int = 0xFF6B35
    sole: int = 0xC9CFDD
    skin: int = 0xFFFFFF        # head + hands are pure white
    skin_shade: int = 0xE3E7F1
    chest_mark: bool = True
    cap: int = -1             # cap colour (-1 = none)
    glasses: bool = False
    mustache: bool = False
    tie: int = -1             # tie colour (-1 = none), drawn on the chest

HERO = Outfit()

def outfit_from(hoodie, shade, dark, pants=0x2B3556, pants_shade=0x1F2742, accent=None, mark=False):
    return Outfit(hoodie=hoodie, hoodie_shade=shade, hoodie_dark=dark, pants=pants,
                  pants_shade=pants_shade, shoe_accent=accent if accent is not None else dark,
                  chest_mark=mark)

# Supporting-cast hoodie variants (style guide)
VARIANTS = {
    "mint":   outfit_from(0x3DDC97, 0x2FB57B, 0x23925F),
    "sky":    outfit_from(0x4CC9F0, 0x34A7CC, 0x2686A6),
    "lilac":  outfit_from(0x9B7BFF, 0x7E5FE0, 0x6447BD),
    "sun":    outfit_from(0xFFC93C, 0xE3AA22, 0xC28C14, pants=0x3A3F55, pants_shade=0x2B2F42),
    "berry":  outfit_from(0xE8475F, 0xC4344B, 0xA02539),
    "slate":  outfit_from(0x7A8AA6, 0x617190, 0x4C5A76, pants=0x2E2A3D, pants_shade=0x221F2E),
}

@dataclass
class Pose:
    # body
    lean: float = 0.0        # forward pitch of upper body (deg, + = forward)
    side_tilt: float = 0.0   # roll of upper body (deg)
    twist: float = 0.0       # torso yaw relative to hips (deg)
    # arms: swing + = forward, abd + = out to side, elbow + = bend forward
    l_sh: float = 0.0; l_abd: float = 3.0; l_el: float = 14.0
    r_sh: float = 0.0; r_abd: float = 3.0; r_el: float = 14.0
    # legs: hip + = forward, knee + = bend (shin goes back), ankle + = toes down
    l_hip: float = 0.0; l_abd_leg: float = 3.0; l_knee: float = 2.0; l_ank: float = 0.0
    r_hip: float = 0.0; r_abd_leg: float = 3.0; r_knee: float = 2.0; r_ank: float = 0.0
    # head relative to torso
    head_yaw: float = 0.0
    head_nod: float = 0.0    # + = look down
    head_roll: float = 0.0
    # face
    expr: str = "neutral"
    blink: float = 0.0       # 0 open .. 1 closed
    look_x: float = 0.0      # pupil offset (-1..1)
    look_y: float = 0.0
    # hands: "fist" | "open"
    l_hand: str = "fist"
    r_hand: str = "fist"
    squash: float = 1.0      # vertical squash/stretch of whole body (1 = none)
    mouth: float = 0.0       # 0 closed .. 1 wide open (lip-sync from the voice track)
    prop: str = ""           # "whistle" in mouth

def lerp(a, b, t):
    return a + (b - a) * t

def mix_pose(a: Pose, b: Pose, t: float) -> Pose:
    out = replace(a)
    for f in a.__dataclass_fields__:
        va, vb = getattr(a, f), getattr(b, f)
        if isinstance(va, (int, float)) and not isinstance(va, bool):
            setattr(out, f, lerp(va, vb, t))
        else:
            setattr(out, f, va if t < 0.5 else vb)
    return out

# ----------------------------------------------------------------------------
# small vector helpers
# ----------------------------------------------------------------------------
def rad(d):
    return d * math.pi / 180.0

def rot_x(v, a):   # pitch: +a moves +Y towards +Z
    x, y, z = v; c, s = math.cos(a), math.sin(a)
    return (x, y * c - z * s, y * s + z * c)

def rot_y(v, a):   # yaw: +a turns forward (+Z) towards +X
    x, y, z = v; c, s = math.cos(a), math.sin(a)
    return (x * c + z * s, y, -x * s + z * c)

def rot_z(v, a):   # roll
    x, y, z = v; c, s = math.cos(a), math.sin(a)
    return (x * c - y * s, x * s + y * c, z)

def add(a, b): return (a[0] + b[0], a[1] + b[1], a[2] + b[2])
def sub(a, b): return (a[0] - b[0], a[1] - b[1], a[2] - b[2])
def mul(a, k): return (a[0] * k, a[1] * k, a[2] * k)

def limb_dir(swing, abd, side):
    """unit direction for a limb hanging down, swung forward by `swing`, out by `abd`"""
    a, b = rad(swing), rad(abd)
    return (math.sin(b) * side, math.cos(b) * math.cos(a), math.cos(b) * math.sin(a))

# ----------------------------------------------------------------------------
# skeleton
# ----------------------------------------------------------------------------
def skeleton(p: Pose):
    J = {}
    # pelvis is the origin; leg lengths hang below
    pelvis = (0.0, 0.0, 0.0)
    J["pelvis"] = pelvis

    def upper(v):
        """apply torso lean / tilt / twist about pelvis"""
        v = rot_y(v, rad(p.twist))
        v = rot_z(v, rad(p.side_tilt))
        v = rot_x(v, -rad(p.lean))      # forward lean moves head toward +Z
        return v

    neck = upper((0.0, -TORSO, 0.0))
    J["neck"] = neck
    J["chest"] = upper((0.0, -TORSO * 0.62, 0.0))
    for side, key, sh, abd, el in ((-1, "l", p.l_sh, p.l_abd, p.l_el), (1, "r", p.r_sh, p.r_abd, p.r_el)):
        s = upper((SHOULDER_W * side, -TORSO + 19.0, 0.0))
        d1 = upper(limb_dir(sh, abd, side))
        e = add(s, mul(d1, UPPER_ARM))
        d2 = upper(limb_dir(sh + el, abd * 0.6, side))
        w = add(e, mul(d2, FOREARM))
        J[key + "_sh"], J[key + "_el"], J[key + "_wr"] = s, e, w
        J[key + "_hand"] = add(w, mul(d2, HAND_R * 0.95))
    # head
    hd = upper(rot_x((0.0, -(NECK + HEAD_R * 0.92), 0.0), -rad(p.head_nod) * 0.4))
    J["head"] = add(neck, hd)
    # hood (rests behind the neck)
    J["hood"] = upper((0.0, -TORSO + 2.0, -16.0))
    # hoodie surface features in 3D so they always turn with the torso
    def surf(phi, y, a, b_):
        return upper((a * math.sin(phi), y, b_ * math.cos(phi)))
    def half_w(y):
        u = min(1.0, max(0.0, -y / TORSO))
        return lerp(HIP_W + 18.0, SHOULDER_W + 2.0, u)
    BD = 27.0
    J["tf_pk"] = [surf(-0.62, 2.0, half_w(2.0), BD), surf(0.62, 2.0, half_w(2.0), BD),
                  surf(0.46, -27.0, half_w(-27.0), BD), surf(0.0, -30.0, half_w(-30.0), BD + 1.0),
                  surf(-0.46, -27.0, half_w(-27.0), BD)]
    J["tf_str"] = [(surf(sd * 0.22, -TORSO + 9.0, half_w(-TORSO + 9.0), BD), surf(sd * 0.26, -TORSO + 34.0, half_w(-TORSO + 34.0), BD))
                   for sd in (-1, 1)]
    J["tf_mark"] = surf(0.0, -TORSO + 47.0, half_w(-TORSO + 47.0), BD + 1.0)
    J["tb_fold"] = [surf(math.pi - 0.55, -TORSO + 24.0, half_w(-TORSO + 24.0), BD), surf(math.pi, -TORSO + 34.0, half_w(-TORSO + 34.0), BD),
                    surf(math.pi + 0.55, -TORSO + 24.0, half_w(-TORSO + 24.0), BD)]
    J["ax_front"] = upper((0.0, 0.0, 1.0))
    J["ax_lat"] = upper((1.0, 0.0, 0.0))
    # legs
    for side, key, hp, abd, kn, an in ((-1, "l", p.l_hip, p.l_abd_leg, p.l_knee, p.l_ank),
                                       (1, "r", p.r_hip, p.r_abd_leg, p.r_knee, p.r_ank)):
        h = (HIP_W * side, 4.0, 0.0)
        d1 = limb_dir(hp, abd, side)
        k = add(h, mul(d1, THIGH))
        d2 = limb_dir(hp - kn, abd * 0.5, side)
        a = add(k, mul(d2, SHIN))
        # foot: perpendicular to shin pointing forward, rotated by ankle
        fa = rad(hp - kn + 90.0 - an)    # angle in Y-Z plane measured from down
        fdir = (0.0, math.cos(fa), math.sin(fa))
        # sole points
        down = (0.0, math.cos(rad(hp - kn - an)), math.sin(rad(hp - kn - an)))
        sole_c = add(a, mul(down, ANKLE_H))
        J[key + "_hip"], J[key + "_knee"], J[key + "_ank"] = h, k, a
        J[key + "_toe"] = add(sole_c, mul(fdir, FOOT_FWD))
        J[key + "_heel"] = add(sole_c, mul(fdir, -FOOT_BACK))
        J[key + "_sole"] = sole_c
        J[key + "_fdir"] = fdir
        J[key + "_down"] = down
    # head rotation (for face features): body twist + head yaw, lean + nod
    J["_head_yaw"] = p.twist + p.head_yaw
    J["_head_nod"] = p.head_nod - p.lean * 0.0
    J["_head_roll"] = p.head_roll + p.side_tilt
    J["_lean"] = p.lean
    return J

def lowest_y(J):
    ys = []
    for k in ("l", "r"):
        an, f, d = J[k + "_ank"], J[k + "_fdir"], J[k + "_down"]
        for off_d, off_f, r in ((3.0, -4.0, 13.5), (3.5, 12.0, 15.0), (5.5, 25.0, 13.5)):
            ys.append(an[1] + d[1] * off_d + f[1] * off_f + r)
    return max(ys)

# ----------------------------------------------------------------------------
# view / projection
# ----------------------------------------------------------------------------
@dataclass
class View:
    x: float = 960.0          # screen position of the ground point under the pelvis
    y: float = 900.0
    scale: float = 1.0        # px per local unit
    yaw: float = 0.0          # facing (0 = camera, 90 = screen right, 180 = back)
    pitch: float = 0.0        # + = low camera (looking up), - = high camera
    roll: float = 0.0
    persp: float = 0.0        # 0 = orthographic; ~0.0015 = mild perspective
    ground_anchor: bool = True  # place lowest sole on (x, y)

class Projector:
    def __init__(self, J, v: View):
        self.v = v
        self.J = J
        self.pivot_y = -TORSO * 0.45  # rotate pitch around mid body
        base = lowest_y(J) if v.ground_anchor else 0.0
        self.base = base

    def world(self, pt):
        v = self.v
        x, y, z = pt
        y = y - self.base          # ground at 0
        p = rot_y((x, y, z), rad(v.yaw))
        p = (p[0], p[1] - self.pivot_y, p[2])
        p = rot_x(p, rad(v.pitch))
        p = (p[0], p[1] + self.pivot_y, p[2])
        p = rot_z(p, rad(v.roll))
        return p

    def k(self, z):
        return 1.0 / max(0.25, 1.0 - z * self.v.persp)

    def __call__(self, pt):
        x, y, z = self.world(pt)
        k = self.k(z)
        return (self.v.x + x * self.v.scale * k, self.v.y + y * self.v.scale * k, z)

    def size(self, s, pt):
        z = self.world(pt)[2]
        return s * self.v.scale * self.k(z)

    def dir(self, d):
        p = rot_y(d, rad(self.v.yaw))
        p = rot_x(p, rad(self.v.pitch))
        p = rot_z(p, rad(self.v.roll))
        return p

# ----------------------------------------------------------------------------
# paint helpers
# ----------------------------------------------------------------------------
def col(c, a=255):
    return skia.Color((c >> 16) & 255, (c >> 8) & 255, c & 255, a)

def fill_paint(c, a=255):
    return skia.Paint(Color=col(c, a), AntiAlias=True, Style=skia.Paint.kFill_Style)

def stroke_paint(c, w, a=255):
    return skia.Paint(Color=col(c, a), AntiAlias=True, Style=skia.Paint.kStroke_Style,
                      StrokeWidth=w, StrokeCap=skia.Paint.kRound_Cap, StrokeJoin=skia.Paint.kRound_Join)

def polyline(pts):
    path = skia.Path()
    path.moveTo(pts[0][0], pts[0][1])
    for q in pts[1:]:
        path.lineTo(q[0], q[1])
    return path

def smooth_limb(a, b, c):
    """path a -> b -> c with a soft rounded bend at b (no hard elbow corner)"""
    path = skia.Path()
    path.moveTo(a[0], a[1])
    t = 0.28
    b1 = (lerp(b[0], a[0], t), lerp(b[1], a[1], t))
    b2 = (lerp(b[0], c[0], t), lerp(b[1], c[1], t))
    path.lineTo(*b1)
    path.quadTo(b[0], b[1], *b2)
    path.lineTo(c[0], c[1])
    return path

def stroke_to_fill(path, w):
    p = stroke_paint(0, w)
    out = skia.Path()
    p.getFillPath(path, out)
    return out

def lighter(c, k=0.35):
    r, g, b = (c >> 16) & 255, (c >> 8) & 255, c & 255
    return (int(r + (255 - r) * k) << 16) | (int(g + (255 - g) * k) << 8) | int(b + (255 - b) * k)

_SOFT = [True]

def draw_shaded(canvas, shape, base, shade, light=(-1, -1), amount=0.0, line=0.0, soft=None):
    """v2 form shading (closer to 3D, still clean cartoon):
    shade colour underneath, the lit base shifted towards the light with a SOFT edge,
    a soft highlight on the lit side, a faint cool rim light on the shadow side and
    ambient occlusion at the bottom. All clipped to the shape."""
    if soft is None:
        soft = _SOFT[0]
    canvas.save()
    canvas.clipPath(shape, doAntiAlias=True)
    canvas.drawPath(shape, fill_paint(shade))
    if amount > 0:
        sig = max(0.6, amount * (0.55 if soft else 0.0))
        sh = skia.Path(shape)
        sh.offset(light[0] * amount, light[1] * amount)
        p = fill_paint(base)
        if soft:
            p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, sig))
        canvas.drawPath(sh, p)
        if soft:
            # broad soft highlight towards the light
            hl = skia.Path(shape); hl.offset(light[0] * amount * 2.2, light[1] * amount * 2.2)
            ph = fill_paint(lighter(base, 0.30), 120)
            ph.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, sig * 2.2))
            canvas.save(); canvas.clipPath(hl, doAntiAlias=True)
            inner = skia.Path(shape); inner.offset(-light[0] * amount * 0.6, -light[1] * amount * 0.6)
            canvas.drawPath(inner, ph)
            canvas.restore()
            # cool rim light on the shadow side
            rim = skia.Path(shape); rim.offset(-light[0] * amount * 0.9, -light[1] * amount * 0.9)
            pr = stroke_paint(0xBFD6FF, amount * 0.55, 70)
            pr.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, amount * 0.35 + 0.5))
            canvas.save(); canvas.clipPath(rim, skia.ClipOp.kDifference, True)
            canvas.drawPath(shape, pr)
            canvas.restore()
            # ambient occlusion: darker towards the bottom of the part
            b = shape.getBounds()
            ao = skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeLinear(
                [skia.Point(0, b.top() + b.height() * 0.55), skia.Point(0, b.bottom())],
                [col(0x101433, 0), col(0x101433, 46)]))
            canvas.drawRect(b, ao)
    canvas.restore()
    if line > 0:
        canvas.drawPath(shape, stroke_paint(INK, line))

def soft_fold(canvas, pts, color, w, alpha=120):
    """a soft fabric crease: tapered dark stroke with a light edge beside it"""
    if len(pts) < 3:
        return
    p = skia.Path(); p.moveTo(*pts[0]); p.quadTo(*pts[1], *pts[2])
    pa = stroke_paint(color, w, alpha); pa.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, w * 0.35))
    canvas.drawPath(p, pa)

# ----------------------------------------------------------------------------
# face
# ----------------------------------------------------------------------------
def rrect_(x0, y0, x1, y1, rr):
    p = skia.Path(); p.addRRect(skia.RRect.MakeRectXY(skia.Rect(x0, y0, x1, y1), rr, rr)); return p

def head_basis(J, proj):
    yaw = rad(J["_head_yaw"]); nod = rad(J["_head_nod"]); roll = rad(J["_head_roll"])
    lean = rad(J["_lean"])
    def f(d):
        d = rot_x(d, -nod)           # + nod = look down
        d = rot_z(d, roll)
        d = rot_y(d, yaw)
        d = rot_x(d, -lean * 0.25)
        return proj.dir(d)
    return f

def norm(v):
    l = math.sqrt(v[0] ** 2 + v[1] ** 2 + v[2] ** 2) or 1.0
    return (v[0] / l, v[1] / l, v[2] / l)

def surface_xf(canvas, cx, cy, r, d):
    """set canvas matrix so a 2D drawing in tangent space (units = head radius) maps
    onto the sphere point with direction d (foreshortened)."""
    px, py = cx + d[0] * r, cy + d[1] * r
    rl = math.hypot(d[0], d[1])
    ang = math.degrees(math.atan2(d[1], d[0])) if rl > 1e-4 else 0.0
    fz = max(0.05, d[2])
    canvas.translate(px, py)
    canvas.rotate(ang)
    canvas.scale(fz, 1.0)
    canvas.rotate(-ang)
    canvas.scale(r, r)

EXPR = {
    #          eye_h  eye_w  brow_ang brow_y  mouth
    "neutral":   (0.27, 0.150, 0.0,   -0.25, "line"),
    "happy":     (0.27, 0.150, -6.0,  -0.28, "smile"),
    "joy":       (0.27, 0.150, -8.0,  -0.30, "grin"),
    "determined":(0.24, 0.155, 16.0,  -0.21, "flat"),
    "surprised": (0.32, 0.170, -10.0, -0.34, "o"),
    "focused":   (0.21, 0.155, 13.0,  -0.20, "line"),
    "smirk":     (0.25, 0.150, 6.0,   -0.25, "smirk"),
    "worried":   (0.28, 0.150, -14.0, -0.29, "wobble"),
}

def draw_face(canvas, J, proj, pose: Pose, outfit: Outfit):
    hb = head_basis(J, proj)
    cx, cy, _ = proj(J["head"])
    r = proj.size(HEAD_R, J["head"])
    eye_h, eye_w, brow_a, brow_y, mouth = EXPR.get(pose.expr, EXPR["neutral"])
    ink = fill_paint(INK)
    lw = LINE * proj.v.scale / r  # line width in head-radius units

    def vis(d):
        return d[2] > 0.08

    # eyes
    for side in (-1, 1):
        d = hb(norm((0.34 * side + pose.look_x * 0.06, 0.10 + pose.look_y * 0.05, 0.93)))
        if not vis(d):
            continue
        canvas.save(); surface_xf(canvas, cx, cy, r, d)
        h = eye_h * (1.0 - 0.92 * pose.blink)
        if pose.expr == "joy" or pose.blink > 0.95:
            # closed happy arcs
            pth = skia.Path(); pth.moveTo(-eye_w, 0.02); pth.quadTo(0, -0.14 if pose.expr == "joy" else 0.04, eye_w, 0.02)
            canvas.drawPath(pth, stroke_paint(INK, lw * 1.25))
        else:
            canvas.drawOval(skia.Rect(-eye_w * 0.5, -h * 0.5, eye_w * 0.5, h * 0.5), ink)
            # highlight
            canvas.drawCircle(-eye_w * 0.12, -h * 0.22, eye_w * 0.16, fill_paint(0xFFFFFF))
            if pose.expr in ("determined", "focused"):
                # upper lid cut for intensity
                cut = skia.Path(); cut.moveTo(-eye_w, -h * 0.75); cut.lineTo(eye_w, -h * 0.75)
                cut.lineTo(eye_w * 0.9, -h * 0.62 - side * h * 0.25); cut.lineTo(-eye_w * 0.9, -h * 0.62 + side * h * 0.25); cut.close()
                canvas.drawPath(cut, fill_paint(outfit.skin))
        canvas.restore()
    # brows
    for side in (-1, 1):
        d = hb(norm((0.34 * side, brow_y + 0.06, 0.90)))
        if not vis(d):
            continue
        canvas.save(); surface_xf(canvas, cx, cy, r, d)
        canvas.rotate(-brow_a * side)
        pth = skia.Path(); pth.moveTo(-0.09, 0.012); pth.quadTo(0, -0.03, 0.09, 0.012)
        canvas.drawPath(pth, stroke_paint(INK, lw * 1.05))
        canvas.restore()
    # mouth
    d = hb(norm((0.0, 0.44, 0.90)))
    if vis(d):
        canvas.save(); surface_xf(canvas, cx, cy, r, d)
        sp = stroke_paint(INK, lw * 1.1)
        pth = skia.Path()
        if pose.prop == "whistle":
            canvas.drawPath(rrect_(-0.05, -0.04, 0.16, 0.04, 0.03), fill_paint(0xC9CFDD))
            canvas.drawPath(rrect_(-0.05, -0.04, 0.16, 0.04, 0.03), stroke_paint(INK, lw * 0.8))
            canvas.drawCircle(0.16, 0.05, 0.06, fill_paint(0xC9CFDD)); canvas.drawCircle(0.16, 0.05, 0.06, stroke_paint(INK, lw * 0.8))
            mouth = "none"
        if pose.mouth > 0.06 and mouth != "none":
            h = 0.035 + 0.10 * min(1.0, pose.mouth)
            om = skia.Path(); om.addOval(skia.Rect(-0.075, -h * 0.4, 0.075, h * 0.6))
            canvas.drawPath(om, fill_paint(0x3A2238))
            canvas.save(); canvas.clipPath(om, doAntiAlias=True)
            canvas.drawOval(skia.Rect(-0.05, h * 0.1, 0.05, h * 0.8), fill_paint(0xFF7B8A)); canvas.restore()
            canvas.drawPath(om, stroke_paint(INK, lw * 0.9))
            mouth = "none"
        if mouth == "line":
            pth.moveTo(-0.07, 0); pth.quadTo(0, 0.025, 0.07, 0)
            canvas.drawPath(pth, sp)
        elif mouth == "smile":
            pth.moveTo(-0.11, -0.02); pth.quadTo(0, 0.09, 0.11, -0.02)
            canvas.drawPath(pth, sp)
        elif mouth == "smirk":
            pth.moveTo(-0.08, 0.0); pth.quadTo(0.02, 0.05, 0.11, -0.04)
            canvas.drawPath(pth, sp)
        elif mouth == "flat":
            pth.moveTo(-0.07, 0.01); pth.lineTo(0.07, 0.01)
            canvas.drawPath(pth, sp)
        elif mouth == "wobble":
            pth.moveTo(-0.08, 0.02); pth.quadTo(-0.04, -0.02, 0, 0.01); pth.quadTo(0.04, 0.04, 0.08, 0.0)
            canvas.drawPath(pth, sp)
        elif mouth == "grin":
            pth.moveTo(-0.13, -0.03); pth.quadTo(0, 0.17, 0.13, -0.03); pth.close()
            canvas.drawPath(pth, fill_paint(0x3A2238))
            tongue = skia.Path(); tongue.addOval(skia.Rect(-0.06, 0.04, 0.06, 0.11))
            canvas.save(); canvas.clipPath(pth, doAntiAlias=True)
            canvas.drawPath(tongue, fill_paint(0xFF7B8A)); canvas.restore()
            canvas.drawPath(pth, stroke_paint(INK, lw))
        elif mouth == "o":
            canvas.drawOval(skia.Rect(-0.05, -0.04, 0.05, 0.07), fill_paint(0x3A2238))
            canvas.drawOval(skia.Rect(-0.05, -0.04, 0.05, 0.07), stroke_paint(INK, lw * 0.8))
        canvas.restore()
    # soft cheeks (very subtle)
    for side in (-1, 1):
        d = hb(norm((0.52 * side, 0.30, 0.80)))
        if not vis(d):
            continue
        canvas.save(); surface_xf(canvas, cx, cy, r, d)
        canvas.drawOval(skia.Rect(-0.09, -0.045, 0.09, 0.045), fill_paint(0xFFB4A8, 70))
        canvas.restore()

# ----------------------------------------------------------------------------
# body parts
# ----------------------------------------------------------------------------
def draw_head(canvas, J, proj, pose, outfit):
    cx, cy, _ = proj(J["head"])
    r = proj.size(HEAD_R, J["head"])
    lw = LINE * proj.v.scale
    shape = skia.Path(); shape.addCircle(cx, cy, r)
    canvas.save(); canvas.clipPath(shape, doAntiAlias=True)
    rg = skia.GradientShader.MakeRadial(skia.Point(cx - r * 0.32, cy - r * 0.36), r * 1.45,
                                        [col(0xFFFFFF), col(0xFFFFFF), col(0xE6E9F4), col(0xC9CFE3)], [0.0, 0.38, 0.78, 1.0])
    canvas.drawCircle(cx, cy, r, skia.Paint(AntiAlias=True, Shader=rg))
    rim = stroke_paint(0xCFE0FF, r * 0.10, 110); rim.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, r * 0.04 + 0.5))
    rp = skia.Path(); rp.addArc(skia.Rect(cx - r * 0.93, cy - r * 0.93, cx + r * 0.93, cy + r * 0.93), 10, 80)
    canvas.drawPath(rp, rim)
    canvas.restore()
    # tiny specular rim for a polished studio look
    hl = skia.Path(); hl.addArc(skia.Rect(cx - r * 0.78, cy - r * 0.78, cx + r * 0.78, cy + r * 0.78), 200, 50)
    canvas.drawPath(hl, stroke_paint(0xFFFFFF, r * 0.07, 200))
    draw_face(canvas, J, proj, pose, outfit)
    canvas.drawPath(shape, stroke_paint(INK, lw))
    draw_accessories(canvas, J, proj, pose, outfit, cx, cy, r)

def draw_accessories(canvas, J, proj, pose, outfit, cx, cy, r):
    hb = head_basis(J, proj)
    lw = LINE * proj.v.scale
    if outfit.glasses:
        for side in (-1, 1):
            d = hb(norm((0.34 * side, 0.10, 0.93)))
            if d[2] <= 0.1:
                continue
            canvas.save(); surface_xf(canvas, cx, cy, r, d)
            canvas.drawCircle(0, 0, 0.17, stroke_paint(INK, lw / r * 0.9))
            canvas.restore()
        a = hb(norm((-0.17, 0.08, 0.98))); b = hb(norm((0.17, 0.08, 0.98)))
        if a[2] > 0.1 and b[2] > 0.1:
            br = skia.Path(); br.moveTo(cx + a[0] * r, cy + a[1] * r); br.quadTo(cx + (a[0] + b[0]) * r / 2, cy + (a[1] + b[1]) * r / 2 - r * 0.04, cx + b[0] * r, cy + b[1] * r)
            canvas.drawPath(br, stroke_paint(INK, lw * 0.9))
    if outfit.mustache:
        d = hb(norm((0.0, 0.33, 0.94)))
        if d[2] > 0.1:
            canvas.save(); surface_xf(canvas, cx, cy, r, d)
            m = skia.Path(); m.moveTo(0, -0.03)
            m.cubicTo(0.08, -0.08, 0.2, -0.04, 0.24, 0.04); m.cubicTo(0.16, 0.02, 0.08, 0.04, 0, 0.02)
            m.cubicTo(-0.08, 0.04, -0.16, 0.02, -0.24, 0.04); m.cubicTo(-0.2, -0.04, -0.08, -0.08, 0, -0.03); m.close()
            canvas.drawPath(m, fill_paint(0xF2F2F6)); canvas.drawPath(m, stroke_paint(INK, lw / r * 0.8))
            canvas.restore()
    if outfit.cap >= 0:
        up = hb((0.0, -1.0, 0.0))
        fr = hb(norm((0.0, -0.35, 0.94)))
        # crown: head circle above a tilted line through the brim band
        band_c = (cx + up[0] * r * 0.38, cy + up[1] * r * 0.38)
        ang = math.atan2(up[1], up[0]) + math.pi / 2
        big = r * 3
        hp = skia.Path(); hp.addCircle(cx, cy, r * 1.03)
        q = skia.Path()
        ux_, uy_ = up[0], up[1]; ul = math.hypot(ux_, uy_) or 1; ux_, uy_ = ux_ / ul, uy_ / ul
        px_, py_ = -uy_, ux_
        q.moveTo(band_c[0] + px_ * big, band_c[1] + py_ * big); q.lineTo(band_c[0] - px_ * big, band_c[1] - py_ * big)
        q.lineTo(band_c[0] - px_ * big + ux_ * big, band_c[1] - py_ * big + uy_ * big); q.lineTo(band_c[0] + px_ * big + ux_ * big, band_c[1] + py_ * big + uy_ * big); q.close()
        crown = skia.Op(hp, q, skia.PathOp.kIntersect_PathOp)
        def brim():
            bx = cx + fr[0] * r * 1.05; by = cy + fr[1] * r * 1.05
            canvas.save(); canvas.translate(bx, by)
            canvas.rotate(math.degrees(math.atan2(py_, px_)))
            side = abs(fr[0])
            w = r * (0.95 - 0.35 * side); h = r * 0.16
            canvas.translate(fr[0] * r * 0.25 * (1 if px_ > 0 else -1) * 0, 0)
            bp = skia.Path(); bp.addOval(skia.Rect(-w * 0.5, -h * 0.5, w * 0.5, h * 0.5))
            canvas.drawPath(bp, fill_paint(darker(outfit.cap, 0.88))); canvas.drawPath(bp, stroke_paint(INK, lw * 0.9))
            canvas.restore()
        if fr[2] < 0:
            brim()
        draw_shaded(canvas, crown, outfit.cap, darker(outfit.cap), amount=r * 0.12, line=lw)
        canvas.drawCircle(cx + up[0] * r * 1.0, cy + up[1] * r * 1.0, r * 0.07, fill_paint(darker(outfit.cap)))
        if fr[2] >= 0:
            brim()

def darker(c, k=0.8):
    return (int(((c >> 16) & 255) * k) << 16) | (int(((c >> 8) & 255) * k) << 8) | int((c & 255) * k)

def draw_hood(canvas, J, proj, outfit, front):
    # hood bunched behind the neck - a soft rounded pillow shape
    hx, hy, _ = proj(J["hood"])
    nx, ny, _ = proj(J["neck"])
    s = proj.v.scale
    w = proj.size(HEAD_R * 1.02, J["hood"])
    h = proj.size(HEAD_R * 0.62, J["hood"])
    cx, cy = lerp(hx, nx, 0.5), lerp(hy, ny, 0.5) - h * 0.15
    ang = math.degrees(math.atan2(J["neck"][1] - J["pelvis"][1], 0.0001))
    shape = skia.Path(); shape.addRRect(skia.RRect.MakeRectXY(skia.Rect(cx - w * 0.5, cy - h * 0.5, cx + w * 0.5, cy + h * 0.5), w * 0.5, h * 0.5))
    draw_shaded(canvas, shape, outfit.hoodie, outfit.hoodie_shade, amount=h * 0.18, line=LINE * s)

def torso_path(J, proj, yawf):
    nx, ny, _ = proj(J["neck"])
    px, py, _ = proj(J["pelvis"])
    s = proj.v.scale
    # projected widths: lateral span shrinks with yaw, body depth shows instead
    lx = abs(proj.dir(J["ax_lat"])[0]); fx_ = abs(proj.dir(J["ax_front"])[0])
    hl = abs(proj.dir((1.0, 0.0, 0.0))[0]); hf = abs(proj.dir((0.0, 0.0, 1.0))[0])
    wt = math.hypot((SHOULDER_W + 3.0) * lx, 30.0 * fx_) + 3.0
    wb = math.hypot((HIP_W + 20.0) * hl, 29.0 * hf) + 3.0
    wt *= proj.size(1.0, J["neck"]); wb *= proj.size(1.0, J["pelvis"])
    ax, ay = px - nx, py - ny
    L = math.hypot(ax, ay) or 1.0
    ux, uy = ax / L, ay / L          # down the spine
    vx, vy = -uy, ux                 # across
    ext = 14.0 * s                   # hem below pelvis
    top = (nx - ux * 2 * s, ny - uy * 2 * s)
    bot = (px + ux * ext, py + uy * ext)
    def P(base, a, b):
        return (base[0] + vx * a + ux * b, base[1] + vy * a + uy * b)
    path = skia.Path()
    # soft, rounded hoodie: sloping shoulders, full chest, slight waist, fabric blousing over the hem
    path.moveTo(*P(top, 0, -1 * s))
    path.cubicTo(*P(top, wt * 0.45, -1.5 * s), *P(top, wt * 0.86, 3 * s), *P(top, wt * 0.98, 15 * s))      # neck -> shoulder slope
    path.cubicTo(*P(top, wt * 1.08, 26 * s), *P(top, wt * 1.06, L * 0.40), *P(top, wt * 1.0, L * 0.55))    # round chest
    path.cubicTo(*P(top, wt * 0.88, L * 0.74), *P(bot, wb * 1.22, -L * 0.30), *P(bot, wb * 1.14, -9 * s))  # waist -> blouse
    path.cubicTo(*P(bot, wb * 1.10, 0 * s), *P(bot, wb * 0.80, 4.5 * s), *P(bot, 0, 5 * s))            # soft rounded hem
    path.cubicTo(*P(bot, -wb * 0.80, 4.5 * s), *P(bot, -wb * 1.10, 0 * s), *P(bot, -wb * 1.14, -9 * s))
    path.cubicTo(*P(bot, -wb * 1.22, -L * 0.30), *P(top, -wt * 0.88, L * 0.74), *P(top, -wt * 1.0, L * 0.55))
    path.cubicTo(*P(top, -wt * 1.06, L * 0.40), *P(top, -wt * 1.08, 26 * s), *P(top, -wt * 0.98, 15 * s))
    path.cubicTo(*P(top, -wt * 0.86, 3 * s), *P(top, -wt * 0.45, -1.5 * s), *P(top, 0, -1 * s))
    path.close()
    return path, (ux, uy, vx, vy, top, bot, wt, wb, L)

def draw_torso(canvas, J, proj, pose, outfit, yawf):
    s = proj.v.scale
    shape, (ux, uy, vx, vy, top, bot, wt, wb, L) = torso_path(J, proj, yawf)
    draw_shaded(canvas, shape, outfit.hoodie, outfit.hoodie_shade, light=(-0.8, -1), amount=wt * 0.22)
    facing = math.cos(rad(yawf))     # 1 front, -1 back
    canvas.save(); canvas.clipPath(shape, doAntiAlias=True)
    def Pq(base, a, b):
        return (base[0] + vx * a + ux * b, base[1] + vy * a + uy * b)
    # ambient occlusion under the head / hood
    hx_, hy_, _ = proj(J["head"]); hr_ = proj.size(HEAD_R, J["head"])
    ao = fill_paint(0x101433, 60); ao.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, hr_ * 0.18 + 0.5))
    canvas.drawOval(skia.Rect(hx_ - hr_ * 0.75, hy_ + hr_ * 0.72, hx_ + hr_ * 0.75, hy_ + hr_ * 1.12), ao)
    # soft fabric folds: blousing above the hem and creases from the armpits
    fw = 2.6 * s
    for sd in (-1, 1):
        soft_fold(canvas, [Pq(bot, sd * wb * 0.95, -22 * s), Pq(bot, sd * wb * 0.55, -15 * s), Pq(bot, sd * wb * 0.15, -19 * s)], outfit.hoodie_dark, fw, 110)
        soft_fold(canvas, [Pq(top, sd * wt * 0.92, L * 0.30), Pq(top, sd * wt * 0.70, L * 0.40), Pq(top, sd * wt * 0.60, L * 0.56)], outfit.hoodie_dark, fw * 0.9, 80)
    canvas.restore()
    side_s = math.sin(rad(yawf))
    canvas.save(); canvas.clipPath(shape, doAntiAlias=True)
    # hem band
    def P(base, a, b):
        return (base[0] + vx * a + ux * b, base[1] + vy * a + uy * b)
    # ribbed hem band that follows the rounded bottom (a soft curve, not a straight box edge)
    hem = skia.Path()
    hem.moveTo(*P(bot, -wb * 1.4, -12 * s)); hem.quadTo(*P(bot, 0, -6 * s), *P(bot, wb * 1.4, -12 * s))
    hem.lineTo(*P(bot, wb * 1.4, 9 * s)); hem.lineTo(*P(bot, -wb * 1.4, 9 * s)); hem.close()
    hp_ = fill_paint(outfit.hoodie_dark)
    canvas.drawPath(hem, hp_)
    ln = skia.Path(); ln.moveTo(*P(bot, -wb * 1.4, -12 * s)); ln.quadTo(*P(bot, 0, -6 * s), *P(bot, wb * 1.4, -12 * s))
    canvas.drawPath(ln, stroke_paint(INK, LINE * s * 0.5, 200))
    fz = proj.dir(J["ax_front"])[2]       # >0: front of the hoodie faces camera
    P2 = lambda q: proj(q)[:2]
    if fz > 0.12:
        k = min(1.0, (fz - 0.12) / 0.25)
        pts = [P2(q) for q in J["tf_pk"]]
        pk = skia.Path(); pk.moveTo(*pts[0]); pk.lineTo(*pts[1]); pk.lineTo(*pts[2])
        pk.quadTo(*pts[3], *pts[4]); pk.close()
        canvas.saveLayerAlpha(None, int(255 * k))
        canvas.drawPath(pk, fill_paint(outfit.hoodie_shade))
        canvas.drawPath(pk, stroke_paint(INK, LINE * s * 0.55))
        for st3, en3 in J["tf_str"]:
            st, en = P2(st3), P2(en3)
            canvas.drawPath(polyline([st, en]), stroke_paint(INK, 6.2 * s))
            canvas.drawPath(polyline([st, en]), stroke_paint(0xF6F7FB, 3.2 * s))
        if outfit.chest_mark:
            m = P2(J["tf_mark"])
            lat = proj.dir(J["ax_lat"])
            ang = math.degrees(math.atan2(lat[1], lat[0]))
            canvas.save(); canvas.translate(*m); canvas.rotate(ang); canvas.scale(max(0.2, fz), 1.0)
            canvas.drawCircle(0, 0, 7.5 * s, fill_paint(0xFFFFFF))
            canvas.drawCircle(0, 0, 7.5 * s, stroke_paint(INK, 1.6 * s))
            canvas.drawCircle(0, 0, 2.8 * s, fill_paint(outfit.hoodie))
            canvas.restore()
        canvas.restore()
    if fz > 0.12 and outfit.tie >= 0:
        top_ = P2(J["tf_str"][0][0]); top2 = P2(J["tf_str"][1][0]); mk = P2(J["tf_mark"])
        tx, ty = (top_[0] + top2[0]) / 2, (top_[1] + top2[1]) / 2
        w_ = 7 * s * max(0.3, fz)
        tie = skia.Path(); tie.moveTo(tx - w_ * 0.6, ty); tie.lineTo(tx + w_ * 0.6, ty)
        tie.lineTo(mk[0] + w_, mk[1] + 8 * s); tie.lineTo(mk[0], mk[1] + 16 * s); tie.lineTo(mk[0] - w_, mk[1] + 8 * s); tie.close()
        canvas.drawPath(tie, fill_paint(outfit.tie)); canvas.drawPath(tie, stroke_paint(INK, LINE * s * 0.5))
    if fz < -0.3:
        pts = [P2(q) for q in J["tb_fold"]]
        bk = skia.Path(); bk.moveTo(*pts[0]); bk.quadTo(*pts[1], *pts[2])
        canvas.drawPath(bk, stroke_paint(outfit.hoodie_dark, 2.4 * s))
    canvas.restore()
    canvas.drawPath(shape, stroke_paint(INK, LINE * s))

def capsule(c0, r0, c1, r1):
    """tapered capsule (two circles joined by their outer tangents)"""
    x0, y0 = c0[0], c0[1]; x1, y1 = c1[0], c1[1]
    dx, dy = x1 - x0, y1 - y0
    d = math.hypot(dx, dy)
    path = skia.Path()
    if d < abs(r0 - r1) + 0.01:
        path.addCircle(x0, y0, max(r0, r1)) if r0 >= r1 else path.addCircle(x1, y1, r1)
        return path
    th = math.atan2(dy, dx)
    al = math.acos(max(-1.0, min(1.0, (r0 - r1) / d)))
    p = lambda cx, cy, r, a: (cx + r * math.cos(a), cy + r * math.sin(a))
    a0, a1 = p(x0, y0, r0, th + al), p(x0, y0, r0, th - al)
    b0, b1 = p(x1, y1, r1, th + al), p(x1, y1, r1, th - al)
    poly = skia.Path(); poly.moveTo(*a0); poly.lineTo(*b0); poly.lineTo(*b1); poly.lineTo(*a1); poly.close()
    c_a = skia.Path(); c_a.addCircle(x0, y0, r0)
    c_b = skia.Path(); c_b.addCircle(x1, y1, r1)
    out = skia.Op(poly, c_a, skia.PathOp.kUnion_PathOp)
    out = skia.Op(out, c_b, skia.PathOp.kUnion_PathOp)
    return out

def chain(pts, radii):
    out = None
    for i in range(len(pts) - 1):
        c = capsule(pts[i], radii[i], pts[i + 1], radii[i + 1])
        out = c if out is None else skia.Op(out, c, skia.PathOp.kUnion_PathOp)
    return out

def draw_part(canvas, shape, base, shade, s, amount, light=(-0.8, -1)):
    canvas.drawPath(shape, stroke_paint(INK, LINE * s * 2))
    draw_shaded(canvas, shape, base, shade, light=light, amount=amount)

def shoe_shape(J, proj, key):
    an = J[key + "_ank"]; f = J[key + "_fdir"]; d = J[key + "_down"]
    pts3 = [add(add(an, mul(d, 3.0)), mul(f, -4.0)),
            add(add(an, mul(d, 3.5)), mul(f, 12.0)),
            add(add(an, mul(d, 5.5)), mul(f, 25.0))]
    rads = [14.0, 14.5, 13.0]
    lat = (4.6, 0.0, 0.0)
    out = None; rr = None
    for sd in (-1, 1):
        p3 = [pts3[0], add(pts3[1], mul(lat, sd)), add(pts3[2], mul(lat, sd * 0.8))]
        pts = [proj(q) for q in p3]
        rr = [proj.size(r, q) for r, q in zip(rads, p3)]
        c = chain(pts, rr)
        out = c if out is None else skia.Op(out, c, skia.PathOp.kUnion_PathOp)
    return out, rr

def lerp3(a, b, t):
    return (lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t))

def end_band(canvas, limb, a, b, frac, color, s):
    """darken the end of a limb beyond the point at `frac` along a->b (cuff)"""
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy) or 1.0
    ux, uy = dx / L, dy / L
    vx, vy = -uy, ux
    cx, cy = a[0] + dx * frac, a[1] + dy * frac
    big = 400.0 * s
    q = skia.Path()
    q.moveTo(cx + vx * big, cy + vy * big); q.lineTo(cx - vx * big, cy - vy * big)
    q.lineTo(cx - vx * big + ux * big, cy - vy * big + uy * big); q.lineTo(cx + vx * big + ux * big, cy + vy * big + uy * big); q.close()
    canvas.save(); canvas.clipPath(limb, doAntiAlias=True)
    canvas.drawPath(q, fill_paint(color))
    ln = skia.Path(); ln.moveTo(cx + vx * big, cy + vy * big); ln.lineTo(cx - vx * big, cy - vy * big)
    canvas.drawPath(ln, stroke_paint(INK, LINE * s * 0.6))
    canvas.restore()

def draw_leg(canvas, J, proj, outfit, key):
    s = proj.v.scale
    # v2: the trouser ends a little above the ankle so the sneaker shows from every angle
    cuff = lerp3(J[key + "_knee"], J[key + "_ank"], 0.70)
    pts3 = [J[key + "_hip"], J[key + "_knee"], cuff]
    pts = [proj(q) for q in pts3]
    rr = [proj.size(r, q) for r, q in zip((19.0, 15.0, 15.2), pts3)]
    leg = chain(pts, rr)
    # v2: the sneaker is always drawn first and the trouser leg over it, so the cuff sits on the
    # shoe from every angle. (v1 swapped the order with foot direction, which made the leg
    # flash white for a frame in front-view runs.)
    draw_shoe(canvas, J, proj, outfit, key, s)
    draw_part(canvas, leg, outfit.pants, outfit.pants_shade, s, rr[1] * 0.35)
    end_band(canvas, skia.Op(leg, capsule(pts[1], rr[1], pts[2], rr[2]), skia.PathOp.kIntersect_PathOp), pts[1], pts[2], 0.90, darker(outfit.pants, 0.84), s)
    # knee crease when bent
    if proj.dir(sub(J[key + "_knee"], J[key + "_hip"]))[2] > -2:
        kx, ky = pts[1][0], pts[1][1]
        canvas.save(); canvas.clipPath(leg, doAntiAlias=True)
        soft_fold(canvas, [(kx - rr[1] * 0.6, ky - rr[1] * 0.2), (kx, ky + rr[1] * 0.15), (kx + rr[1] * 0.6, ky - rr[1] * 0.2)], outfit.pants_shade, 2.2 * s, 90)
        canvas.restore()

def draw_shoe(canvas, J, proj, outfit, key, s):
    shoe, srr = shoe_shape(J, proj, key)
    canvas.drawPath(shoe, stroke_paint(INK, LINE * s * 2))
    canvas.save(); canvas.clipPath(shoe, doAntiAlias=True)
    canvas.drawPath(shoe, fill_paint(outfit.sole))
    up = skia.Path(shoe); up.offset(0, -srr[1] * 0.40)
    canvas.drawPath(up, fill_paint(outfit.shoe))
    h3, t3 = J[key + "_heel"], J[key + "_toe"]
    upv = sub(J[key + "_ank"], J[key + "_sole"])
    a = proj(add(lerp3(h3, t3, 0.05), mul(upv, 0.75))); b = proj(add(lerp3(h3, t3, 0.6), mul(upv, 0.55)))
    if math.hypot(a[0] - b[0], a[1] - b[1]) > srr[1] * 0.9:
        canvas.drawPath(polyline([a, b]), stroke_paint(outfit.shoe_accent, srr[1] * 0.36))
    canvas.restore()

def draw_arm(canvas, J, proj, outfit, key, hand):
    s = proj.v.scale
    pts3 = [J[key + "_sh"], J[key + "_el"], J[key + "_wr"]]
    pts = [proj(q) for q in pts3]
    rr = [proj.size(r, q) for r, q in zip((13.5, 12.0, 12.2), pts3)]
    arm = chain(pts, rr)
    draw_part(canvas, arm, outfit.hoodie, outfit.hoodie_shade, s, rr[0] * 0.45)
    bend = math.hypot(pts[0][0] - pts[2][0], pts[0][1] - pts[2][1]) < (math.hypot(pts[0][0] - pts[1][0], pts[0][1] - pts[1][1]) + math.hypot(pts[1][0] - pts[2][0], pts[1][1] - pts[2][1])) * 0.92
    if bend:
        canvas.save(); canvas.clipPath(arm, doAntiAlias=True)
        e = pts[1]; a_ = pts[0]; c_ = pts[2]
        m1 = (lerp(e[0], a_[0], 0.25), lerp(e[1], a_[1], 0.25)); m2 = (lerp(e[0], c_[0], 0.25), lerp(e[1], c_[1], 0.25))
        soft_fold(canvas, [m1, (e[0], e[1]), m2], outfit.hoodie_dark, 2.4 * s, 120)
        canvas.restore()
    end_band(canvas, skia.Op(arm, capsule(pts[1], rr[1], pts[2], rr[2]), skia.PathOp.kIntersect_PathOp), pts[1], pts[2], 0.72, outfit.hoodie_dark, s)
    hd = proj(J[key + "_hand"]); wr = pts[2]
    hr = proj.size(HAND_R, J[key + "_hand"])
    hp = skia.Path(); hp.addCircle(hd[0], hd[1], hr)
    if hand == "open":
        dx, dy = hd[0] - wr[0], hd[1] - wr[1]
        L = math.hypot(dx, dy) or 1
        nx, ny = -dy / L, dx / L
        side = 1 if key == "r" else -1
        th = skia.Path(); th.addCircle(hd[0] + side * nx * hr * 0.85 - dx / L * hr * 0.15,
                                       hd[1] + side * ny * hr * 0.85 - dy / L * hr * 0.15, hr * 0.42)
        hp = skia.Op(hp, th, skia.PathOp.kUnion_PathOp)
    draw_part(canvas, hp, outfit.skin, outfit.skin_shade, s, hr * 0.28)

# ----------------------------------------------------------------------------
# public entry point
# ----------------------------------------------------------------------------
def draw_character(canvas, pose: Pose, view: View, outfit: Outfit = HERO, shadow=True, shadow_alpha=60):
    J = skeleton(pose)
    _SOFT[0] = view.scale > 0.33      # tiny background people use the cheap shading
    if pose.squash != 1.0:
        sq = pose.squash
        def sqf(v):
            if isinstance(v, tuple) and len(v) == 3 and not isinstance(v[0], tuple):
                return (v[0] / math.sqrt(sq), v[1] * sq, v[2] / math.sqrt(sq))
            if isinstance(v, (list, tuple)):
                return type(v)(sqf(q) for q in v)
            return v
        J = {k: (v if k.startswith("ax_") or k.endswith("_fdir") or k.endswith("_down") else sqf(v)) for k, v in J.items()}
    proj = Projector(J, view)
    yawf = view.yaw + pose.twist * 0.5

    if shadow:
        gx, gy = view.x, view.y
        r = 70 * view.scale
        sp = fill_paint(0x10142A, shadow_alpha); sp.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, r * 0.08 + 0.5))
        canvas.drawOval(skia.Rect(gx - r, gy - r * 0.16, gx + r, gy + r * 0.16), sp)
        sp2 = fill_paint(0x10142A, int(shadow_alpha * 1.3)); sp2.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, r * 0.04 + 0.5))
        canvas.drawOval(skia.Rect(gx - r * 0.55, gy - r * 0.07, gx + r * 0.55, gy + r * 0.07), sp2)

    # depth for ordering arms / legs
    def z(name):
        return proj.world(J[name])[2]
    legs = sorted(["l", "r"], key=lambda k: z(k + "_knee") + z(k + "_ank"))
    arms = sorted(["l", "r"], key=lambda k: z(k + "_sh") + 0.3 * z(k + "_wr"))
    tz = z("chest")
    facing = math.cos(rad(yawf))
    back_arms = [k for k in arms if z(k + "_sh") < tz - 6]
    front_arms = [k for k in arms if k not in back_arms]

    for k in back_arms:
        draw_arm(canvas, J, proj, outfit, k, getattr(pose, k + "_hand"))
    if facing > -0.2:
        draw_hood(canvas, J, proj, outfit, True)
    for k in legs:
        draw_leg(canvas, J, proj, outfit, k)
    draw_torso(canvas, J, proj, pose, outfit, yawf)
    if facing <= -0.2:
        draw_head(canvas, J, proj, pose, outfit)
        draw_hood(canvas, J, proj, outfit, False)
    for k in front_arms:
        draw_arm(canvas, J, proj, outfit, k, getattr(pose, k + "_hand"))
    if facing > -0.2:
        draw_head(canvas, J, proj, pose, outfit)
    return J, proj
