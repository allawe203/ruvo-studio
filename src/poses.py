"""Reusable poses and motion cycles for the Ruvo rig."""
import math
from rig import Pose, mix_pose, lerp

def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)

def ease_out(t):
    t = max(0.0, min(1.0, t)); return 1 - (1 - t) ** 3

def ease_in(t):
    t = max(0.0, min(1.0, t)); return t ** 3

def periodic_spline(keys, phase):
    """Catmull-Rom over evenly spaced periodic keyframes (list of tuples)."""
    n = len(keys)
    x = (phase % 1.0) * n
    i = int(x); t = x - i
    p0, p1, p2, p3 = keys[(i - 1) % n], keys[i % n], keys[(i + 1) % n], keys[(i + 2) % n]
    out = []
    for a, b, c, d in zip(p0, p1, p2, p3):
        out.append(0.5 * ((2 * b) + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (-a + 3 * b - 3 * c + d) * t ** 3))
    return out

# sprint keyframes for ONE leg: (hip, knee, ankle) at phase 0, 1/8, ... 7/8
SPRINT_LEG = [(34, 12, 4), (12, 34, -4), (-26, 14, 30), (-40, 48, 34),
              (-28, 104, 14), (22, 128, -2), (62, 92, -10), (56, 40, -6)]

def run(phase, intensity=1.0, expr="determined"):
    """sprint cycle. phase in [0,1). returns (Pose, lift) where lift is extra
    airborne height (local units) above ground contact."""
    out = Pose(expr=expr)
    r = periodic_spline(SPRINT_LEG, phase)
    l = periodic_spline(SPRINT_LEG, phase + 0.5)
    k = intensity
    out.r_hip, out.r_knee, out.r_ank = r[0] * k, r[1] * k, r[2] * k
    out.l_hip, out.l_knee, out.l_ank = l[0] * k, l[1] * k, l[2] * k
    out.r_sh = -1.15 * (l[0] - 10) * k + 8      # arm opposes the same-side leg
    out.l_sh = -1.15 * (r[0] - 10) * k + 8
    a = 2 * math.pi * phase
    out.r_el = 92 - 22 * math.sin(a); out.l_el = 92 + 22 * math.sin(a)
    out.l_abd = out.r_abd = 7
    out.l_abd_leg = out.r_abd_leg = 1.0
    out.lean = 15 * k + 3 * math.cos(4 * math.pi * (phase - 0.125))
    out.twist = -8 * math.sin(a) * k
    out.head_nod = -12 * k - 3 * math.cos(4 * math.pi * (phase - 0.125))
    c = math.cos(4 * math.pi * (phase - 0.375))
    lift = 13 * k * max(0.0, c) ** 2 if abs(((phase - 0.375 + 0.25) % 0.5) - 0.25) < 0.125 else 0.0
    return out, lift

STAND = Pose(expr="neutral")
HERO_STAND = Pose(expr="smirk", l_abd=14, r_abd=14, l_el=40, r_el=40, l_sh=-8, r_sh=-8,
                  l_abd_leg=9, r_abd_leg=9, head_nod=-4)
WAVE = Pose(expr="happy", r_sh=150, r_abd=55, r_el=40, r_hand="open", l_abd=4, l_el=16, head_roll=6)
THUMBS = Pose(expr="joy", r_sh=70, r_abd=18, r_el=95, l_abd=4, l_el=16)
CROUCH = Pose(expr="determined", lean=40, l_hip=70, l_knee=105, l_ank=-10, r_hip=20, r_knee=95, r_ank=25,
              l_sh=-40, r_sh=40, l_el=60, r_el=70, head_nod=-25)
LEAP = Pose(expr="joy", lean=18, l_hip=85, l_knee=95, r_hip=-30, r_knee=60, r_ank=30,
            l_sh=-40, r_sh=135, l_el=30, r_el=20, l_abd=25, r_abd=15, l_hand="open", r_hand="open", head_nod=-15)
TUCK = Pose(expr="surprised", lean=25, l_hip=100, l_knee=120, r_hip=80, r_knee=125, r_ank=10, l_ank=10,
            l_sh=40, r_sh=60, l_el=60, r_el=70, l_abd=35, r_abd=35, l_hand="open", r_hand="open", head_nod=-10)
LAND = Pose(expr="determined", lean=38, l_hip=95, l_knee=125, l_ank=-15, r_hip=-10, r_knee=105, r_ank=40,
            r_abd_leg=12, l_abd_leg=10,
            l_sh=-30, l_abd=45, l_el=25, r_sh=35, r_abd=25, r_el=90, l_hand="open", head_nod=-20)


def run_front(phase, intensity=1.0, expr="determined"):
    """v2 sprint seen from the front: a real run, not a shuffle.
    The knee drives up towards the camera (big, foreshortened), the back foot kicks up
    behind, arms pump with bent elbows across the body, the body bobs and rolls."""
    out = Pose(expr=expr)
    k = intensity
    keys = [(30, 18, 6), (6, 40, 0), (-24, 70, 30), (-20, 118, 20), (28, 120, 0), (78, 96, -8), (70, 60, -6), (48, 26, 0)]
    r = periodic_spline(keys, phase); l = periodic_spline(keys, phase + 0.5)
    out.r_hip, out.r_knee, out.r_ank = r[0] * k, r[1] * k, r[2] * k
    out.l_hip, out.l_knee, out.l_ank = l[0] * k, l[1] * k, l[2] * k
    out.l_abd_leg = out.r_abd_leg = 3.0
    a = 2 * math.pi * phase
    sw = math.sin(a)
    out.r_sh = 10 - 62 * sw * k; out.l_sh = 10 + 62 * sw * k      # arms pump opposite the legs
    out.r_el = 95 + 18 * sw; out.l_el = 95 - 18 * sw
    out.l_abd = out.r_abd = 16
    out.r_hand = out.l_hand = "fist"
    out.lean = 10 * k
    out.twist = -12 * sw * k
    out.side_tilt = 4 * sw * k
    out.head_nod = -6 - 2 * math.cos(2 * a)
    out.head_roll = -3 * sw
    c = math.cos(4 * math.pi * (phase - 0.375))
    lift = 18 * k * max(0.0, c) ** 2 if abs(((phase - 0.375 + 0.25) % 0.5) - 0.25) < 0.125 else 0.0
    return out, lift
