"""
Episode 01 - What If 4,000 Buses Followed You?   (1920x1080, 30 fps)
Shots are anchored to the voice-over timeline (sound first, picture follows).
"""
import math, random, sys, os, json
import skia
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from rig import draw_character, Pose, View, HERO, VARIANTS, mix_pose, lerp, fill_paint, stroke_paint, col, INK
from poses import run, run_front, smooth, ease_in, ease_out, LEAP, TUCK, LAND, HERO_STAND, WAVE, CROUCH
from world import Cam, to_screen, gy, W, H, rrect, lin_grad, PALETTES, apply_tint
from props import draw_bus, BUS_L
import fx
import assets as A
from ep_engine import *
from ep_engine import _MAP

META = json.load(open(os.path.join(VO, "meta.json")))
TOK = ["c1", "c2", "c3", ("gap", 0.4), "c4",
       "p1", "p2", "p3", "p4", ("gap", 0.5),
       "w1", "w2", "w3", "w4", "w5", ("gap", 0.4), "w6", "w7", ("gap", 1.2), "w8", ("gap", 0.3),
       "w9", ("gap", 0.4), "w10", "w11", ("gap", 0.3), "w12", "w13", "w14", "w15", ("gap", 0.5),
       "e1", "e2", "e3", ("gap", 0.4), "e4", "e5", "e6", ("gap", 0.6), "e7", "e8", ("gap", 0.4), "e9", ("gap", 0.8), "e10", ("gap", 0.4),
       "t1", ("gap", 0.4), "t2", "t3", "t4", "t5", ("gap", 0.6), "t6", "t7", ("gap", 0.5), "t8", "t9", ("gap", 1.6),
       "l1", "l2", ("gap", 3.2), "l3", "l3b", "l3c", "l4", ("gap", 0.8), "l5", "l6", ("gap", 0.6), "l7", "l8", "l9", ("gap", 1.6),
       "x1", ("gap", 2.0), "x2", "x3", "x4", ("gap", 1.6), "x5", ("gap", 0.6), "x6", ("gap", 1.2), "x7", "x8", "x8b", "x9", ("gap", 1.8), "x10", ("gap", 2.0),
       "z1", "z2", "z3", ("gap", 1.2), "z4", "z5", "z6", ("gap", 2.6)]
TL = Timeline(TOK, META)
LIPS = LipSync(TL)
S, E = TL.S, TL.E

# ---------------------------------------------------------------- shot helpers
def follow_line(hero_x, n, t, moving=True, kneel=0.0, look=None, bus42=None, brake=None, bounce=0):
    out = []
    for i in range(n):
        front = hero_x - GAP - i * PITCH
        b = dict(x=front - BUS_L, seed=11 + i, look=look, kneel=kneel(i) if callable(kneel) else kneel, bounce=bounce)
        if bus42 == i:
            b["number"] = "42"
        if brake is not None:
            b["brake"] = brake(i)
        out.append(b)
    return out

def hero_walk(x, t, expr="neutral", yaw=74, speed=1.0):
    p, _ = walk((t * 1.6 * speed) % 1.0, expr)
    return dict(x=x, pose=p, yaw=yaw)

def hero_run(x, t, expr="determined", yaw=74, after=0):
    p, lift = run((t * 3.0) % 1.0)
    p.expr = expr
    return dict(x=x, pose=p, yaw=yaw, lift=lift, after=after, lines=True)

def bg_street(tod, camx, zoom=0.7, y=-260):
    cam = Cam(x=camx, zoom=zoom, y=y)
    st = street(tod)
    def f(cc):
        st.draw_sky(cc, cam, 0); st.draw_far(cc, cam); st.draw_mid(cc, cam, 0); st.draw_shops(cc, cam, 0)
        st.draw_ground(cc, cam); st.draw_crowd(cc, cam, 0); st.draw_lamps(cc, cam, 0); apply_tint(cc, tod)
    return f

def bg_bridge(camx=0, tod="sunset", buses=True):
    def f(cc):
        A.draw_bridge_bg(cc, camx, 0.5, 0, tod=tod); A.draw_bridge_deck(cc, camx, 0.5, front=False)
        if buses:
            for i in range(5):
                draw_bus(cc, 700 - i * PITCH * 0.5 - BUS_L * 0.5, 760, 0.5, 0)
        A.draw_bridge_deck(cc, camx, 0.5, front=True)
    return f

def bg_kitchen(camx=0, zoom=0.6):
    return lambda cc: A.draw_kitchen(cc, camx, zoom, 0)

# a single route through the map: home -> bakery -> park -> bridge -> depot
R0 = [(street_x(-3), street_y(-3)), (street_x(1), street_y(-3)), (street_x(1), street_y(0)), (street_x(4), street_y(0)),
      (street_x(4), street_y(4)), (street_x(6), street_y(4)), (street_x(6), street_y(3) + 200)]
ROUTE_LEN = A.path_len(R0)
BRIDGE_X = street_x(2)

# =====================================================================
SHOTS = []
def shot(start):
    def deco(fn):
        SHOTS.append((start, fn)); return fn
    return deco

# ---------------- COLD OPEN ------------------------------------------
@shot(0.0)
def c_01(c, t, d, tg):           # extreme wide: bridge at sunset, the line of buses
    z = lerp(0.12, 0.135, t / d)
    hx = 2600 + t * 140
    camx = hx - 5200
    A.draw_bridge_bg(c, camx, z, tg); A.draw_bridge_deck(c, camx, z, front=False)
    for i in range(16):
        bx = W / 2 + (hx - GAP - i * PITCH - BUS_L - camx) * z
        draw_bus(c, bx - 120 * z, 760 - 90 * z, z * 0.92, tg, seed=60 + i)
        draw_bus(c, bx, 760, z, tg, seed=11 + i)
    p, _ = walk((t * 1.6) % 1, "determined")
    hxs = W / 2 + (hx - camx) * z
    draw_character(c, p, View(x=hxs, y=760, scale=z * 1.6, yaw=74))
    A.draw_bridge_deck(c, camx, z, front=True)
    A.draw_hero_dot(c, hxs, 760 - 330 * z * 1.6 - 40, 0.7, tg)
    counter(c, 4000, t - 0.4)
    fx.vignette(c, 90)

@shot(S("c1", 1.2))
def c_02(c, t, d, tg):           # ground-level insert: sneakers + bus bumper right behind
    cam = Cam(x=1400 + t * 400, zoom=1.0, y=-560)
    fx.blurred(c, lambda cc: A.draw_bridge_bg(cc, cam.x, 0.5, tg), 10)
    c.drawRect(skia.Rect(0, 840, W, H), fill_paint(0x7A7CA6))
    for k in range(-2, 12):
        x = (k * 260 - t * 400 * 1.2) % 2600 - 200
        c.drawPath(_l(x, 840, x - 260, H), stroke_paint(0x5E6090, 4))
    p, _ = walk((tg * 1.6) % 1, "determined")
    v = View(x=1100, y=900, scale=3.2, yaw=86)
    draw_character(c, p, v)
    A.draw_bus_front(c, 380, 930, 1.6, driver=A.DRIVER, lights=1.0)
    fx.vignette(c, 90)

@shot(S("c2"))
def c_03(c, t, d, tg):           # close-up profile walking, buses blurred behind
    closeup(c, t, tg, dict(bg=bg_bridge(t * 300), blur=12, chars=[dict(pose=walk((tg * 1.6) % 1, "determined")[0], scale=4.6, yaw=62, at=(1150, 420))]))

@shot(S("c3"))
def c_04(c, t, d, tg):           # low-angle one-point street, sunset, buses fill the street behind him
    p, _ = run_front((tg * 1.6) % 1); p.expr = "worried"
    persp_scene(c, t, tg, dict(tod="sunset", hero_z=lerp(1400, 900, t / d), hero_pose=p, nbus=30, lanes=[-420, 420, 0], bus_gap=1300, cz=4000 + t * 800, roll=-5, pitch=10, hc=120))

@shot(S("c3", 1.5))
def c_05(c, t, d, tg):           # the whole city from above: every street full of buses
    map_scene(c, t, tg, dict(cam=(street_x(3), street_y(1), lerp(0.2, 0.16, t / d), -8 + t * 2), flood=900, route=R0, hero_d=ROUTE_LEN * 0.55, nbus=140))
    badge(c, "IF YOU STOP...", t - 0.2, y=980, size=80, fill=0xFFFFFF)

@shot(S("c4"))
def c_06(c, t, d, tg):           # this morning: just one
    hx = 3000 + t * 330
    cam = Cam(x=hx - 420, zoom=0.62, y=-240)
    side_scene(c, t, tg, dict(tod="morning", cam=cam, hero=hero_walk(hx, tg), buses=follow_line(hx, 1, t), hero_sx=None))
    counter(c, 1, t - 0.6)
    chapter(c, "THIS MORNING", t - 0.1)

# ---------------- PROMISE ---------------------------------------------
@shot(S("p1"))
def p_01(c, t, d, tg):           # Grandpa in his bus seat, record badge
    A.draw_bus_front(c, 960, lerp(1500, 1600, t / d), lerp(2.6, 2.9, t / d), driver=A.GRANDPA, driver_pose=Pose(expr="happy", mouth=0))
    badge(c, "40 YEARS · NEVER LATE", t - 0.3, y=960, size=84)
    fx.vignette(c, 90)

@shot(S("p2"))
def p_02(c, t, d, tg):           # worried you, push-in
    closeup(c, t, tg, dict(bg=bg_street("sunset", 6000), chars=[dict(pose=Pose(expr="worried", look_x=-0.4), scale=lerp(7.0, 7.8, t / d), yaw=24, at=(960, 560))]))

@shot(S("p3"))
def p_03(c, t, d, tg):           # a bus driver shrugs at you through the windshield
    A.draw_bus_front(c, lerp(900, 1000, t / d), 1650, lerp(2.8, 3.0, t / d), driver=A.DRIVER, driver_pose=Pose(expr="worried", l_sh=40, r_sh=40, l_el=100, r_el=100, l_hand="open", r_hand="open"), number="7")
    fx.vignette(c, 90)

@shot(S("p3", 1.9))
def p_04(c, t, d, tg):           # the man with the whistle: low-angle silhouette
    c.drawRect(skia.Rect(0, 0, W, H), skia.Paint(Shader=lin_grad(0, 0, 0, H, PALETTES["sunset"]["sky"])))
    c.saveLayerAlpha(None, 255)
    v = View(x=980, y=1180, scale=3.2, yaw=10, pitch=14, persp=0.0008)
    draw_character(c, Pose(expr="determined", prop="whistle", r_sh=150, r_abd=40, r_el=20, r_hand="open"), v, outfit=A.CHIEF, shadow=False)
    c.drawRect(skia.Rect(0, 0, W, H), skia.Paint(Color=col(0x14123A, 225), BlendMode=skia.BlendMode.kSrcATop))
    c.restore()
    fx.vignette(c, 120)

@shot(S("p4"))
def p_05(c, t, d, tg):           # ECU: the ticket with one star
    c.drawRect(skia.Rect(0, 0, W, H), fill_paint(0xF4D9B8))
    A.draw_ticket(c, 960, 560, lerp(2.4, 2.7, t / d), stars=1, rot=-6 + t * 2, glow=0.5 + 0.5 * math.sin(tg * 4))
    fx.vignette(c, 110)

# ---------------- WORLD: KITCHEN ---------------------------------------
KZ = 0.55
def kitchen_chars(c, t, tg, camx, zoom, g_pose, y_pose, g_x=-380, y_x=380, g_yaw=30, y_yaw=-30):
    A.draw_kitchen(c, camx, zoom, tg)
    for x, o, p, yw, spk in [(g_x, A.GRANDPA, g_pose, g_yaw, "G"), (y_x, HERO, y_pose, y_yaw, "Y")]:
        p.mouth = LIPS.mouth(spk, tg)
        sx = W / 2 + (x - camx) * zoom
        draw_character(c, p, View(x=sx, y=H * 0.80, scale=zoom * 2.2, yaw=yw), outfit=o)
    A.draw_table(c, camx, zoom)

@shot(S("w1"))
def w_01(c, t, d, tg):           # wide kitchen, 7:00
    kitchen_chars(c, t, tg, lerp(-100, 0, t / d), lerp(0.42, 0.52, smooth(t / d)), Pose(expr="happy", r_sh=60, r_el=100), Pose(expr="neutral"))
    chapter(c, "7:00 AM", t - 0.1)

@shot(S("w2"))
def w_02(c, t, d, tg):           # insert: the framed photo of bus 42 (push-in)
    z = lerp(1.25, 1.45, t / d)
    A.draw_kitchen(c, 730, z, tg, cy_off=1580 * z - 520)

@shot(S("w3"))
def w_03(c, t, d, tg):           # Grandpa close-up: "Never late. Not once."
    closeup(c, t, tg, dict(bg=bg_kitchen(-380, 1.0), chars=[dict(pose=Pose(expr="happy", head_nod=-4), outfit=A.GRANDPA, scale=6.0, yaw=28, at=(900, 560), spk="G")]), LIPS)

@shot(S("w4"))
def w_04(c, t, d, tg):           # joke: you side-eye
    closeup(c, t, tg, dict(bg=bg_kitchen(380, 1.0), chars=[dict(pose=Pose(expr="smirk", look_x=-1.0), scale=5.6, yaw=-20, at=(1000, 560))]))

@shot(S("w4", 2.3))
def w_05(c, t, d, tg):           # sepia photo: the first city buses were pulled by horses
    c.drawRect(skia.Rect(0, 0, W, H), fill_paint(0x3B2A20))
    c.save(); c.translate(W / 2, H / 2); c.rotate(-3 + t); c.scale(lerp(1.0, 1.12, t / d), lerp(1.0, 1.12, t / d)); c.translate(-W / 2, -H / 2)
    c.drawPath(rrect(330, 160, 1590, 920, 10), fill_paint(0xF2E2C0)); c.drawPath(rrect(330, 160, 1590, 920, 10), stroke_paint(0xC9B48A, 26))
    c.drawRect(skia.Rect(360, 700, 1560, 890), fill_paint(0xE0C99C))
    A.draw_horse_omnibus(c, 1030, 790, 1.15)
    fx.kinetic_text(c, "1830s", 1430, 250, 60, 10, fill=0x5B3E2A, outline=0xF2E2C0, rot=4, shadow=False)
    c.restore()
    badge(c, "REAL FACT", t - 0.3, x=1680, y=110, size=56, fill=0xFFC93C)

@shot(S("w5"))
def w_06(c, t, d, tg):           # ECU: the punch closes, a star appears
    c.drawRect(skia.Rect(0, 0, W, H), fill_paint(0xC98E62))
    k = smooth((t - 0.6) / 0.25)
    A.draw_ticket(c, 900, 600, 2.1, stars=1, rot=-4, star_anim=k, glow=k * 0.8)
    A.draw_punch(c, 1150 - 120 * k, 560, 1.7, closed=k)
    fx.vignette(c, 100)

@shot(S("w6"))
def w_07(c, t, d, tg):           # "For luck." two-shot, you light up
    kitchen_chars(c, t, tg, 0, 0.62, Pose(expr="happy", r_sh=80, r_el=40, r_hand="open"), Pose(expr="joy" if t > 0.5 else "happy"), g_x=-300, y_x=280)

@shot(S("w7"))
def w_08(c, t, d, tg):           # outside: Grandpa's bus 42 drives off honking; you wave
    bx = 2600 + max(0, t - 1.0) ** 1.5 * 420
    cam = Cam(x=2900, zoom=0.5, y=-240)
    side_scene(c, t, tg, dict(tod="morning", cam=cam, buses=[dict(x=bx, number="42", seed=4)],
                              extras=[dict(x=2400, pose=mix_pose(WAVE, WAVE, 0), yaw=40, d=0.56)]))

@shot(S("w8"))
def w_09(c, t, d, tg):           # Grandpa at the wheel: "Every bus knows its way home."
    p = Pose(expr="happy")
    p.mouth = LIPS.mouth("G", tg)
    A.draw_bus_front(c, 960, lerp(1600, 1820, smooth(t / d)), lerp(2.7, 3.4, smooth(t / d)), driver=A.GRANDPA, driver_pose=p)
    fx.vignette(c, 100)

@shot(S("w9"))
def w_10(c, t, d, tg):           # a bus pulls up and stops right in front of you
    k = smooth(t / 1.6)
    bx = lerp(4200, 3150, k) - BUS_L
    cam = Cam(x=3400, zoom=0.55, y=-240, shake=shake(t, 3 * (1 - k)))
    side_scene(c, t, tg, dict(tod="morning", cam=cam, hero=dict(x=3500, pose=Pose(expr="surprised" if t > 1.2 else "neutral"), yaw=-60),
                              buses=[dict(x=bx, seed=7, look=(1400, 600))]))

@shot(S("w10"))
def w_11(c, t, d, tg):           # you walk... it follows (tracking)
    hx = 3600 + t * 330
    cam = Cam(x=hx - 420, zoom=0.6, y=-240)
    side_scene(c, t, tg, dict(tod="morning", cam=cam, hero=hero_walk(hx, tg, "worried"), buses=follow_line(hx, 1, t)))

@shot(S("w11"))
def w_12(c, t, d, tg):           # you stop... it stops: low-angle bumper next to you
    p = Pose(expr="worried", head_yaw=-40)
    A_ = 3600
    c.drawRect(skia.Rect(0, 0, W, H), skia.Paint(Shader=lin_grad(0, 0, 0, H, PALETTES["morning"]["sky"])))
    fx.blurred(c, bg_street("morning", 5200, 0.9, -500), 8)
    A.draw_bus_front(c, 560, 1120 + 10 * math.exp(-t * 6) * math.sin(t * 30), 2.0, driver=A.DRIVER, driver_pose=Pose(expr="neutral"))
    draw_character(c, p, View(x=1350, y=1060, scale=2.0, yaw=60, pitch=10))
    fx.vignette(c, 90)

@shot(S("w12"))
def w_13(c, t, d, tg):           # "Uh... hi?"
    closeup(c, t, tg, dict(bg=bg_street("morning", 3800, 0.9, -400), chars=[dict(pose=Pose(expr="worried", head_yaw=-30), scale=6.2, yaw=40, at=(1150, 560), spk="Y")]), LIPS)

@shot(S("w13"))
def w_14(c, t, d, tg):           # driver: "Sorry, kid. Just following."
    p = Pose(expr="happy", r_sh=60, r_el=110, r_hand="open")
    p.mouth = LIPS.mouth("D", tg)
    A.draw_bus_front(c, 960, 1650, 2.9, driver=A.DRIVER, driver_pose=p, number="7")
    fx.vignette(c, 90)

@shot(S("w14"))
def w_15(c, t, d, tg):           # the rule, drawn in the world: 5 m + your speed
    hx = 4200 + t * 330
    cam = Cam(x=hx - 600, zoom=0.5, y=-240)
    side_scene(c, t, tg, dict(tod="morning", cam=cam, hero=hero_walk(hx, tg), buses=follow_line(hx, 1, t)))
    a = to_screen(cam, HERO_D, hx - GAP, -150); b = to_screen(cam, HERO_D, hx - 40, -150)
    if t > 1.4:
        c.drawPath(_l(a[0], a[1], b[0], b[1]), stroke_paint(0xFFC93C, 8))
        for q in (a, b):
            c.drawPath(_l(q[0], q[1] - 30, q[0], q[1] + 30), stroke_paint(0xFFC93C, 8))
        fx.kinetic_text(c, "5 m", (a[0] + b[0]) / 2, a[1] - 70, 70, t - 1.4, fill=0xFFC93C)
    if t > 3.0:
        fx.kinetic_text(c, "YOUR SPEED", (a[0] + b[0]) / 2, a[1] + 90, 56, t - 3.0, fill=0xFFFFFF)

@shot(S("w15"))
def w_16(c, t, d, tg, tod="morning"):   # gag: you try the door, it closes in your face
    cam = Cam(x=3250, zoom=1.1, y=-250)
    side_scene(c, t, tg, dict(tod=tod, cam=cam, buses=[dict(x=3600 - BUS_L, seed=8)]))
    s_ = cam.zoom / (HERO_D + 0.01)
    bx, by = to_screen(cam, HERO_D + 0.01, 3600 - BUS_L, 0)
    k = smooth((t - 0.8) / 0.25)
    dx = bx + (BUS_L - 300) * s_
    dw = 190 * s_
    c.drawPath(rrect(dx, by - 540 * s_, dx + dw, by - 70 * s_, 18 * s_), fill_paint(0x1E2140))     # open doorway
    for sd in (0, 1):                                                                             # two leaves slide shut
        w2 = dw / 2 * k
        x0 = dx if sd == 0 else dx + dw - w2
        if w2 > 1:
            c.drawPath(rrect(x0, by - 540 * s_, x0 + w2, by - 70 * s_, 10 * s_), fill_paint(0x4C93EA))
            c.drawPath(rrect(x0, by - 540 * s_, x0 + w2, by - 70 * s_, 10 * s_), stroke_paint(INK, 4))
    p = Pose(expr="surprised" if k > 0.6 else "happy", r_sh=75 - 45 * k, r_abd=10, r_el=15)
    hx, hy = to_screen(cam, HERO_D, 3470, 0)
    draw_character(c, p, View(x=hx, y=hy, scale=s_ * 0.98, yaw=-70))
    if t > 1.1:
        fx.kinetic_text(c, "NOPE.", dx + dw / 2, 160, 110, t - 1.1, fill=0xFFFFFF)
    if tod != "morning":
        apply_tint(c, tod)

# ---------------- ESCALATION LADDER -----------------------------------
@shot(S("e1"))
def e_01(c, t, d, tg):           # bakery street, 7 buses
    hx = 9000 + t * 330
    cam = Cam(x=hx - 1700, zoom=0.3, y=-200, roll=1)
    side_scene(c, t, tg, dict(tod="morning", seed=8, cam=cam, hero=hero_walk(hx, tg, "worried"), buses=follow_line(hx, 7, t), hero_sx=to_screen(cam, HERO_D, hx, 0)[0]))
    counter(c, 7, t - 0.3)
    chapter(c, "8:30 AM", t - 0.1)

@shot(S("e2"))
def e_02(c, t, d, tg):           # queue at the bakery: everyone holding bread
    cam = Cam(x=9400, zoom=1.1, y=-300)
    ex = [dict(x=9000 + k * 260, pose=Pose(expr="happy", r_sh=55, r_el=105, r_hand="open"), outfit=list(VARIANTS.values())[k % 6], yaw=-50 + 15 * k, d=0.95) for k in range(5)]
    side_scene(c, t, tg, dict(tod="morning", seed=8, cam=cam, extras=ex, crowd=False))
    for k in range(5):
        x, y = to_screen(cam, 0.95, 9000 + k * 260 + 40, -170)
        c.drawOval(skia.Rect(x - 34, y - 20, x + 34, y + 20), fill_paint(0xD98A4E)); c.drawOval(skia.Rect(x - 34, y - 20, x + 34, y + 20), stroke_paint(INK, 4))
    badge(c, "+700% BREAD", t - 0.6, y=140, size=74)

@shot(S("e3"))
def e_03(c, t, d, tg):           # one bus = two elephants (in the street)
    cam = Cam(x=12000, zoom=0.45, y=-220)
    side_scene(c, t, tg, dict(tod="morning", cam=cam, buses=[dict(x=11000, seed=9)], elephants=[dict(x=14200, tiptoe=0.0, s=0.75), dict(x=15000, tiptoe=0.0, s=0.75)]))
    x, y = to_screen(cam, HERO_D, 12150, -720)
    badge(c, "12 TONNES", t - 0.3, x=x, y=y, size=70)
    x2, y2 = to_screen(cam, HERO_D, 14600, -720)
    badge(c, "= 2 ELEPHANTS", t - 1.0, x=x2, y=y2, size=70, fill=0xFFFFFF)

@shot(S("e3", 3.3))
def e_04(c, t, d, tg):           # fourteen elephants tiptoeing behind a kid
    hx = 16000 + t * 300
    cam = Cam(x=hx - 1700, zoom=0.36, y=-200)
    els = [dict(x=hx - 800 - k * 520, tiptoe=1.0, s=0.62) for k in range(14)]
    side_scene(c, t, tg, dict(tod="morning", cam=cam, hero=hero_walk(hx, tg, "worried"), elephants=els))
    badge(c, "x14", t - 0.3, x=W - 220, y=150, size=90)

@shot(S("e4"))
def e_05(c, t, d, tg):           # the park from above: 58 buses in a ring
    cx = street_x(1) + A.CityMap().block / 2 + _MAP.road / 2
    cy = street_y(-1) + _MAP.block / 2 + _MAP.road / 2
    map_scene(c, t, tg, dict(cam=(cx, cy, lerp(0.55, 0.75, t / d), t * 6), circle=(cx, cy, 150, 58, 0.9)))
    counter(c, 58, t - 0.3)
    chapter(c, "10:00 AM", t - 0.1)

@shot(S("e5"))
def e_06(c, t, d, tg):           # ground level: buses whoosh round and round you (merry-go-round)
    c.drawRect(skia.Rect(0, 0, W, H), skia.Paint(Shader=lin_grad(0, 0, 0, H, PALETTES["noon"]["sky"])))
    for k in range(30):
        tx = (k * 173) % W
        c.drawCircle(tx, 620 - (k % 3) * 30, 90, fill_paint(0x3FA37A if k % 2 else 0x58BF8F))
    c.drawRect(skia.Rect(0, 650, W, H), fill_paint(0x7DD37A))
    c.drawOval(skia.Rect(-400, 700, W + 400, 1150), fill_paint(0x8E90B8))
    # buses passing behind (far side, small) and in front (near side, big + blurred)
    ph = tg * 0.9
    for k in range(6):
        a = ph * 2 + k * math.pi / 3
        x = W / 2 + math.cos(a) * 1300
        far = math.sin(a) < 0
        if far:
            draw_bus(c, x - 500, 760, 0.42, tg, look_at=(W / 2, 600))
    p = Pose(expr="joy", l_sh=-20, r_sh=-20, l_abd=70, r_abd=70, l_el=10, r_el=10, l_hand="open", r_hand="open")
    draw_character(c, p, View(x=W / 2, y=930, scale=1.7, yaw=10, pitch=6))
    for k in range(6):
        a = ph * 2 + k * math.pi / 3
        x = W / 2 + math.cos(a) * 1700
        if math.sin(a) >= 0:
            c.saveLayer(None, skia.Paint(ImageFilter=skia.ImageFilters.Blur(24, 2)))
            draw_bus(c, x - 900, 1250, 0.85, tg)
            c.restore()

@shot(S("e6"))
def e_07(c, t, d, tg):           # orbit: top-down ring spins (camera rotates)
    cx = street_x(1) + _MAP.block / 2 + _MAP.road / 2
    cy = street_y(-1) + _MAP.block / 2 + _MAP.road / 2
    map_scene(c, t, tg, dict(cam=(cx, cy, 1.1, -t * 40), circle=(cx, cy, 150, 58, 1.6)))
    badge(c, "BIGGEST MERRY-GO-ROUND EVER", t - 1.5, y=980, size=66, fill=0xFFFFFF)

@shot(S("e7"))
def e_08(c, t, d, tg):           # kid: "Cool!"
    closeup(c, t, tg, dict(bg=lambda cc: map_scene(cc, 0, tg, dict(cam=(0, 0, 0.6, 0))), blur=20,
                           chars=[dict(pose=Pose(expr="joy", r_sh=150, r_el=20, r_abd=30, r_hand="open"), outfit=A.KID, scale=5.0, yaw=-25, at=(900, 520), spk="K")]), LIPS)

@shot(S("e8"))
def e_09(c, t, d, tg):           # "And it gets crazier." you look at the camera
    closeup(c, t, tg, dict(bg=bg_street("noon", 20000), chars=[dict(pose=Pose(expr="smirk", head_yaw=-25), scale=lerp(6.0, 7.2, t / d), yaw=25, at=(960, 560))]))

@shot(S("e9"))
def e_10(c, t, d, tg):           # noon: 600 buses fill the map
    map_scene(c, t, tg, dict(cam=(street_x(2), street_y(-1), lerp(0.32, 0.26, t / d), 3), flood=int(lerp(150, 600, smooth(t / 2.0))), route=R0, hero_d=ROUTE_LEN * 0.3 + t * 300, nbus=60))
    counter(c, 600, t - 0.3)
    chapter(c, "12:00 PM", t - 0.1)

@shot(S("e9", 2.6))
def e_11(c, t, d, tg):           # one-point street at noon, three lanes of buses behind you
    p, _ = run_front((tg * 1.6) % 1); p.expr = "happy"
    persp_scene(c, t, tg, dict(tod="noon", hero_z=lerp(1300, 1050, t / d), hero_pose=p, nbus=36, lanes=[-430, 0, 430], bus_gap=1300, cz=6000 + t * 500, roll=3, pitch=8))

@shot(S("e10"))
def e_12(c, t, d, tg):           # subscribe, written on the side of the next bus
    hx = 25000 + t * 330
    cam = Cam(x=hx - 600, zoom=0.5, y=-220)
    bs = follow_line(hx, 3, t)
    bs[0]["ad"] = "SUBSCRIBE"; bs[0]["ad_x"] = BUS_L - 1080
    side_scene(c, t, tg, dict(tod="noon", cam=cam, hero=dict(x=hx, pose=walk((tg * 1.6) % 1, "smirk")[0], yaw=40), buses=bs))
    if t > 2.2:
        fx.kinetic_text(c, "IT WEIGHS LESS THAN A BUS", W / 2, 150, 66, t - 2.2, fill=0xFFC93C)

# ---------------- TWIST -------------------------------------------------
def news_inner(cc, tg):
    cc.drawRect(skia.Rect(0, 0, W, H), skia.Paint(Shader=lin_grad(0, 0, W, H, [(0, 0x2A3C7A), (1, 0x1A2250)])))
    map_scene(cc, 0, tg, dict(cam=(street_x(2), street_y(0), 0.14, 0), flood=1500))
    cc.drawRect(skia.Rect(0, 0, W, H), fill_paint(0x14163A, 90))
    cc.drawPath(rrect(140, 260, 900, 860, 30), fill_paint(0x1E2140, 230))
    p = Pose(expr="surprised", r_sh=30, r_el=80)
    p.mouth = LIPS.mouth("A", tg)
    draw_character(cc, p, View(x=520, y=1250, scale=2.6, yaw=12), outfit=A.ANCHOR, shadow=False)

@shot(S("t1"))
def t_01(c, t, d, tg):
    A.draw_tv_frame(c, tg, "BUSES. EVERYWHERE.", "4,000 BUSES FOLLOWING ONE KID   ·   ALL ROUTES CANCELLED   ·   ", lambda cc: news_inner(cc, tg))
    counter(c, 4000, t - 0.8)
    chapter(c, "3:00 PM", t - 0.2, y=230)

@shot(S("t2"))
def t_02(c, t, d, tg):           # ECU: the whistle
    c.drawRect(skia.Rect(0, 0, W, H), fill_paint(0x5E6884))
    p = Pose(expr="determined", prop="whistle")
    v = View(scale=12.0, yaw=60)
    place(p, v, "head", (700, 520))
    draw_character(c, p, v, outfit=A.CHIEF, shadow=False)
    if t > 0.3:
        for k in range(5):
            a = -0.6 + k * 0.3
            c.drawPath(_l(1350 + math.cos(a) * 80, 640 + math.sin(a) * 80, 1350 + math.cos(a) * 200, 640 + math.sin(a) * 200), stroke_paint(0xFFFFFF, 10))
    fx.vignette(c, 110)

@shot(S("t3"))
def t_03(c, t, d, tg):           # chief reveal: low angle, buses behind you
    p, _ = run_front(0.0); p.expr = "surprised"
    persp_scene(c, t, tg, dict(tod="grey", hero_z=2600, hero_pose=Pose(expr="worried"), nbus=24, lanes=[-430, 0, 430], cz=9000, roll=-3, pitch=10,
                               extras=[dict(x=-80, z=700, pose=Pose(expr="determined", prop="whistle", r_sh=150, r_abd=40, r_el=10, r_hand="open"), outfit=A.CHIEF, yaw=-160)]))
    badge(c, "CHIEF BRAM · CITY TRAFFIC", t - 0.6, y=980, size=60, fill=0xFFFFFF)

@shot(S("t4"))
def t_04(c, t, d, tg):           # "Stand. Still."
    p = Pose(expr="determined", prop="whistle" if t < 0.35 else "", r_sh=140, r_abd=40, r_el=10, r_hand="open")
    p.mouth = LIPS.mouth("C", tg) if t >= 0.35 else 0
    closeup(c, t, tg, dict(bg=bg_street("grey", 30000, 0.8, -350), chars=[dict(pose=p, outfit=A.CHIEF, scale=5.0, yaw=-25, pitch=10, at=(980, 480))]))

@shot(S("t5"))
def t_05(c, t, d, tg):           # you stop: the buses brake one after another (side view)
    hx = 30000
    cam = Cam(x=hx - 2000, zoom=0.34, y=-200, shake=shake(t, 4))
    bs = follow_line(hx, 6, t, brake=lambda i: 1.0 if t > 0.2 + i * 0.15 else 0.0)
    for i, b in enumerate(bs):
        b["x"] -= max(0, 80 - 80 * (t - i * 0.15)) * 0
        b["bounce"] = 0
    side_scene(c, t, tg, dict(tod="grey", cam=cam, hero=dict(x=hx, pose=Pose(expr="worried"), yaw=-60), buses=bs))

@shot(S("t6"))
def t_06a(c, t, d, tg):          # brake lights cascade backwards along the line (camera pans back)
    hx = 30000
    cam = Cam(x=hx - 1500 - t * 2600, zoom=0.3, y=-200)
    bs = follow_line(hx, 14, t, brake=lambda i: 1.0 if t > i * 0.22 else 0.0)
    side_scene(c, t, tg, dict(tod="grey", cam=cam, hero=dict(x=hx, pose=Pose(expr="worried"), yaw=-60), buses=bs))

@shot(S("t6", 3.4))
def t_06(c, t, d, tg):           # phantom jam: a red wave travels backwards across the city
    map_scene(c, t, tg, dict(cam=(street_x(2), street_y(0), lerp(0.3, 0.17, t / d), -4), flood=2200, route=R0, hero_d=ROUTE_LEN * 0.42, nbus=120,
                             wave=smooth(t / d), wave_c=A.path_point(R0, ROUTE_LEN * 0.42)[:2]))

@shot(S("t7"))
def t_07(c, t, d, tg):           # the whole city frozen
    map_scene(c, t, tg, dict(cam=(street_x(2), street_y(0), lerp(0.15, 0.13, t / d), -4 + t * 0.8), flood=3600, wave=1.0, wave_c=(0, 0)))
    badge(c, "PHANTOM TRAFFIC JAM", t - 0.4, y=140, size=80, fill=0xFF5D6E)
    counter(c, 4000, 5.0, y=980)

@shot(S("t8"))
def t_08(c, t, d, tg):           # frozen city: drivers waiting (bus fronts in a row)
    c.drawRect(skia.Rect(0, 0, W, H), skia.Paint(Shader=lin_grad(0, 0, 0, H, PALETTES["grey"]["sky"])))
    fx.blurred(c, bg_street("grey", 32000, 0.5, -200), 6)
    zz = lerp(1.0, 1.1, t / d)
    c.save(); c.translate(W / 2, H / 2); c.scale(zz, zz); c.translate(-W / 2, -H / 2)
    for k, x in enumerate([280, 760, 1240, 1720]):
        A.draw_bus_front(c, x, 1150, 1.25, driver=list(VARIANTS.values())[k], driver_pose=Pose(expr=["worried", "neutral", "worried", "surprised"][k]), number=str([12, 3, 77, 9][k]))
    c.restore()
    apply_tint(c, "grey")

@shot(S("t9"))
def t_09(c, t, d, tg):           # bus 42, stuck in the middle of it all; Grandpa looks at his watch
    c.drawRect(skia.Rect(0, 0, W, H), skia.Paint(Shader=lin_grad(0, 0, 0, H, PALETTES["grey"]["sky"])))
    fx.blurred(c, bg_street("grey", 36000, 0.5, -200), 6)
    zz = lerp(1.0, 1.35, smooth(t / d))
    c.save(); c.translate(W / 2, H * 0.62); c.scale(zz, zz); c.translate(-W / 2, -H * 0.62)
    for k, x in enumerate([180, 520, 1400, 1740]):
        A.draw_bus_front(c, x, 1010, 0.95, driver=list(VARIANTS.values())[k], driver_pose=Pose(expr="worried"), number=str([5, 18, 63, 27][k]), brake=1.0)
    gp = Pose(expr="worried", r_sh=60, r_el=120, r_hand="fist", head_nod=10 if t > 1.0 else 0)
    A.draw_bus_front(c, 960, 1180, 1.4, driver=A.GRANDPA, driver_pose=gp, number="42", brake=1.0)
    c.restore()
    apply_tint(c, "grey")
    fx.vignette(c, 120)

# ---------------- LOW POINT (bridge) -------------------------------------
def bridge_shot(c, t, tg, camx, zoom, hero, grandpa=None, nbus=8, bus_x0=None, deck=760, extra_text=None, tod="sunset"):
    A.draw_bridge_bg(c, camx, zoom, tg, deck_y=deck, tod=tod)
    A.draw_bridge_deck(c, camx, zoom, deck_y=deck, front=False)
    X = lambda wx: W / 2 + (wx - camx) * zoom
    bx0 = bus_x0 if bus_x0 is not None else hero["x"] - GAP
    for i in range(nbus):
        draw_bus(c, X(bx0 - i * PITCH - BUS_L), deck, zoom, tg, seed=30 + i, look_at=(X(hero["x"]), deck - 300 * zoom))
    for ch in ([grandpa] if grandpa else []) + [hero]:
        p = ch["pose"]
        if ch.get("spk"):
            p.mouth = LIPS.mouth(ch["spk"], tg)
        draw_character(c, p, View(x=X(ch["x"]), y=deck - ch.get("lift", 0) * zoom, scale=zoom * ch.get("s", 1.0), yaw=ch.get("yaw", 74)), outfit=ch.get("outfit", HERO))
    A.draw_bridge_deck(c, camx, zoom, deck_y=deck, front=True)
    apply_tint(c, tod)

@shot(S("l1"))
def l_01(c, t, d, tg):           # bridge wide: you sit, frozen buses behind
    bridge_shot(c, t, tg, lerp(-4200, -3900, t / d), 0.17, dict(x=0, pose=sit_pose("worried"), yaw=60, lift=110, s=1.4), nbus=12)
    chapter(c, "5:00 PM", t - 0.1)
    badge(c, "1 HOUR LEFT", t - 1.5, y=980, size=72, fill=0xFFFFFF)

@shot(S("l2"))
def l_02(c, t, d, tg):           # LONG silent shot: close-up, slow push-in
    closeup(c, t, tg, dict(bg=bg_bridge(-600), blur=10, chars=[dict(pose=Pose(expr="worried", head_nod=10, look_y=0.6, blink=1.0 if 3.0 < t < 3.15 else 0), scale=lerp(6.4, 7.4, t / d), yaw=35, at=(1000, 560))], vig=130))

@shot(S("l3"))
def l_03(c, t, d, tg):           # Grandpa walks along the line to you, sits down
    gx = lerp(-2600, -420, smooth(t / (d * 0.8)))
    gp = walk((tg * 1.4) % 1, "neutral")[0] if t < d * 0.8 else sit_pose("happy")
    bridge_shot(c, t, tg, -900, 0.42, dict(x=0, pose=sit_pose("worried"), yaw=-50, lift=110),
                grandpa=dict(x=gx, pose=gp, outfit=A.GRANDPA, yaw=74 if t < d * 0.8 else 40, lift=0 if t < d * 0.8 else 110), nbus=6, bus_x0=-1800)

@shot(S("l3b"))
def l_04(c, t, d, tg):           # two-shot on the bridge; Grandpa explains the stars
    closeup(c, t, tg, dict(bg=bg_bridge(-300, buses=False), blur=8, chars=[
        dict(pose=sit_pose("happy"), outfit=A.GRANDPA, scale=3.0, yaw=40, at=(640, 470), spk="G"),
        dict(pose=mix_pose(sit_pose("surprised"), Pose(r_sh=60, r_el=70), 0.0), scale=3.0, yaw=-40, at=(1300, 470))]), LIPS)
    if t > 1.8:
        A.draw_ticket(c, 1180, 820, 0.75, stars=1, rot=8, glow=0.6)

@shot(S("l3c"))
def l_05(c, t, d, tg):           # map: every bus pointed at the star (you)
    map_scene(c, t, tg, dict(cam=(BRIDGE_X, street_y(2) - 70, lerp(0.4, 0.3, t / d), 0), flood=900, wave=1.0))
    sx, sy = W / 2, H / 2
    A._star(c, sx, sy, 60 + 10 * math.sin(tg * 6), glow=1.0)
    badge(c, "YOU = LAST STOP", t - 0.5, y=980, size=72, fill=0xFFFFFF)

@shot(S("l4"))
def l_06(c, t, d, tg):           # Grandpa close: "Every bus knows its way home."
    closeup(c, t, tg, dict(bg=bg_bridge(-1000), blur=12, chars=[dict(pose=Pose(expr="happy", head_nod=4), outfit=A.GRANDPA, scale=lerp(6.0, 6.6, t / d), yaw=30, at=(940, 560), spk="G")], vig=110), LIPS)

@shot(S("l5"))
def l_07(c, t, d, tg):           # realisation: ECU, eyes widen, route flashes to the depot
    if t < 1.6:
        closeup(c, t, tg, dict(bg=bg_bridge(-300), blur=12, chars=[dict(pose=Pose(expr="surprised" if t > 0.7 else "worried", look_x=0.6), scale=9.5, yaw=30, at=(980, 600))]))
    else:
        map_scene(c, t, tg, dict(cam=(street_x(4), street_y(2), 0.17, 0), route=R0, hero_d=ROUTE_LEN * 0.52, nbus=0, route_line=True, flood=700, wave=1.0))
        badge(c, "LEAD THEM OUT", t - 1.8, y=980, size=72, fill=0xFFFFFF)

@shot(S("l6"))
def l_08(c, t, d, tg):           # you stand up: low angle hero, "Follow me."
    k = smooth(t / 0.6)
    p = mix_pose(sit_pose("determined"), HERO_STAND, k); p.expr = "determined"
    p.mouth = LIPS.mouth("Y", tg)
    c.drawRect(skia.Rect(0, 0, W, H), skia.Paint(Shader=lin_grad(0, 0, 0, H, PALETTES["sunset"]["sky"])))
    A.draw_bridge_deck(c, 0, 0.8, deck_y=1000, front=False)
    v = View(x=960, y=1040 - (1 - k) * 120, scale=2.6, yaw=20, pitch=14, persp=0.0008)
    draw_character(c, p, v)
    fx.vignette(c, 100)

@shot(S("l7"))
def l_09(c, t, d, tg):           # the math, on the map: 8 km, 60 min, 5 km/h
    map_scene(c, t, tg, dict(cam=(street_x(4), street_y(1), 0.15, 0), route=R0, hero_d=ROUTE_LEN * 0.52, nbus=0, route_line=True, flood=600, wave=1.0))
    badge(c, "8 KM", t - 0.3, x=600, y=200, size=90)
    badge(c, "60 MIN", t - 1.4, x=1320, y=200, size=90)
    badge(c, "WALKING: 5 KM/H", t - 3.0, y=980, size=70, fill=0xFFFFFF)

@shot(S("l8"))
def l_10(c, t, d, tg):           # callback gag: bus door closes on you again
    w_16(c, t + 0.2, d, tg, tod="sunset")
    if t > 1.0:
        fx.kinetic_text(c, "STILL NOPE.", W / 2, 950, 70, t - 1.0, fill=0xFFC93C)

@shot(S("l9"))
def l_11(c, t, d, tg):           # ground insert: sneaker push-off, dust
    import scene01
    scene01.STREET.tod = "sunset"
    scene01.s2(c, 0.18 + t * 0.6, 0.8)

# ---------------- CLIMAX ------------------------------------------------
@shot(S("l9", 1.2))
def x_01(c, t, d, tg):           # over the bridge, running, buses rolling
    hx = 8000 + t * 2200
    camx = hx - 3600
    hr = hero_run(hx, tg)
    bridge_shot(c, t, tg, camx, 0.16, dict(x=hx, pose=hr["pose"], yaw=74, lift=hr["lift"], s=1.5), nbus=12)
    counter(c, 4000, 5)

@shot(S("x1", 1.3))
def x_02(c, t, d, tg):           # one-point: through the market, sunset, speed lines
    p, lift = run_front((tg * 2.6) % 1); p.expr = "determined"
    persp_scene(c, t, tg, dict(tod="sunset", hero_z=lerp(1300, 900, t / d), hero_pose=p, lift=lift, nbus=33, lanes=[-430, 0, 430], cz=12000 + t * 2600, roll=-4, pitch=9, radial=90))

@shot(S("x1", 2.6))
def x_03(c, t, d, tg):           # tracking past the bakery: buses + afterimages
    hx = 9500 + t * 2600
    cam = Cam(x=hx - 300, zoom=0.5, y=-220, roll=1.5)
    side_scene(c, t, tg, dict(tod="sunset", seed=8, cam=cam, hero=hero_run(hx, tg, after=90), buses=follow_line(hx, 4, t), hero_sx=to_screen(cam, HERO_D, hx, 0)[0], fg=True))

@shot(S("x1", 4.2))
def x_04(c, t, d, tg):           # every road you leave is empty
    cam = Cam(x=40000 + t * 60, zoom=0.5, y=-220)
    side_scene(c, t, tg, dict(tod="sunset", cam=cam, crowd=True))
    R = random.Random(4)
    for k in range(12):
        x = (R.uniform(0, W) + t * 600 * R.uniform(0.5, 1.5)) % W
        y = 820 + R.uniform(-60, 120) - abs(math.sin(t * 6 + k)) * 40
        c.save(); c.translate(x, y); c.rotate(t * 300 * R.uniform(-1, 1))
        c.drawOval(skia.Rect(-26, -12, 26, 12), fill_paint([0xE8A23B, 0xC9673A, 0x7DBF6A][k % 3])); c.restore()
    badge(c, "EMPTY ROADS", t - 0.4, y=150, size=70, fill=0xFFFFFF)

@shot(S("x1", 5.6))
def x_05(c, t, d, tg):           # top-down: the whole line moving out of the city
    map_scene(c, t, tg, dict(cam=(*A.path_point(R0, ROUTE_LEN * (0.6 + t * 0.03))[:2], 0.22, -10), route=R0, hero_d=ROUTE_LEN * (0.6 + t * 0.03), nbus=400))

@shot(S("x2"))
def x_06(c, t, d, tg):           # "Stop!" chief blocks the road, arms out
    p = Pose(expr="determined", l_sh=10, r_sh=10, l_abd=85, r_abd=85, l_el=5, r_el=5, l_hand="open", r_hand="open")
    p.mouth = LIPS.mouth("C", tg)
    c.drawRect(skia.Rect(0, 0, W, H), skia.Paint(Shader=lin_grad(0, 0, 0, H, PALETTES["sunset"]["sky"])))
    fx.blurred(c, bg_street("sunset", 42000, 0.6, -300), 8)
    draw_character(c, p, View(x=960, y=1150, scale=2.9, yaw=0, pitch=14, persp=0.0008), outfit=A.CHIEF)
    fx.vignette(c, 100)

@shot(S("x3"))
def x_07(c, t, d, tg):           # top-down: you run circles around him, buses circle too
    cx, cy = street_x(5), street_y(4)
    _MAP.draw(c, cx, cy, 0.9, 0, tg)
    for k in range(16):
        a = tg * 2.4 - k * 0.38
        sx, sy = W / 2 + math.cos(a) * 330, H / 2 + math.sin(a) * 330
        A.draw_bus_top(c, sx, sy, a + math.pi / 2, 0.9)
    a = tg * 2.4 + 0.38
    A.draw_hero_dot(c, W / 2 + math.cos(a) * 330, H / 2 + math.sin(a) * 330, 2.2, tg)
    c.drawCircle(W / 2, H / 2, 40, fill_paint(0xFFC93C)); c.drawCircle(W / 2, H / 2, 40, stroke_paint(INK, 6))
    c.drawCircle(W / 2, H / 2 - 5, 25, fill_paint(0xFFFFFF)); c.drawCircle(W / 2, H / 2 - 5, 25, stroke_paint(INK, 4))

@shot(S("x4"))
def x_08(c, t, d, tg):           # dizzy chief: spinning head, stars
    p = Pose(expr="worried", head_roll=12 * math.sin(tg * 8), head_yaw=30 * math.sin(tg * 5))
    closeup(c, t, tg, dict(bg=bg_street("sunset", 42000, 0.6, -300), chars=[dict(pose=p, outfit=A.CHIEF, scale=5.6, yaw=10, at=(960, 600))]))
    for k in range(5):
        a = tg * 4 + k * 2 * math.pi / 5
        A._star(c, 960 + math.cos(a) * 260, 300 + math.sin(a) * 60, 30, glow=0.5)

@shot(S("x5"))
def x_09(c, t, d, tg):           # the depot: you sprint in, buses roll in behind
    camx = lerp(-2500, -600, smooth(t / d))
    A.draw_depot_bg(c, camx, 0.42, tg)
    X = lambda wx: W / 2 + (wx - camx) * 0.42
    hx = lerp(-3800, 0, smooth(t / (d * 0.8)))
    for i in range(6):
        draw_bus(c, X(hx - GAP - i * PITCH - BUS_L), 860, 0.42, tg, seed=40 + i)
    p = hero_run(hx, tg)["pose"] if t < d * 0.8 else Pose(expr="joy", l_sh=150, r_sh=150, l_abd=30, r_abd=30, l_el=20, r_el=20, l_hand="open", r_hand="open")
    draw_character(c, p, View(x=X(hx), y=830, scale=0.42 * 1.25, yaw=74 if t < d * 0.8 else 20))
    chapter(c, "5:59 PM", t - 0.1)

@shot(S("x6"))
def x_10(c, t, d, tg):           # through the empty streets: bus 42 racing (tracking), Grandpa determined
    bx = 50000 + t * 3000
    cam = Cam(x=bx + BUS_L / 2, zoom=0.5, y=-220, roll=-1.5)
    side_scene(c, t, tg, dict(tod="sunset", cam=cam, buses=[dict(x=bx, number="42", seed=4)], crowd=True, fg=True))
    fx.speed_lines(c, tg, seed=8, n=18, alpha=140, speed=7000, direction=-1)

@shot(S("x6", 2.0))
def x_11(c, t, d, tg):           # the clock: 5:59:57... 58... 59...
    c.drawRect(skia.Rect(0, 0, W, H), fill_paint(0x1E2140))
    sec = min(59, 57 + int(t / max(0.4, d / 3.2)))
    fx.kinetic_text(c, f"5:59:{sec:02d}", W / 2, H / 2, 240, 0.3 + (t % (d / 3.2)), fill=0xFFC93C, rot=-3)

@shot(S("x7"))
def x_12(c, t, d, tg):           # 6:00. Bus 42 pulls in to the last stop (front view, low)
    A.draw_depot_bg(c, 300, 0.5, tg)
    k = smooth(t / 1.6)
    p = Pose(expr="determined" if t < 1.4 else "joy")
    A.draw_bus_front(c, 960, lerp(1400, 1180, k), lerp(1.2, 1.7, k), driver=A.GRANDPA, driver_pose=p)
    if t > 1.4:
        fx.kinetic_text(c, "6:00:00", 1560, 560, 130, t - 1.4, fill=0xFFFFFF)

@shot(S("x8"))
def x_13(c, t, d, tg):           # record stamp
    A.draw_depot_bg(c, -200, 0.42, tg)
    X = lambda wx: W / 2 + (wx + 200) * 0.42
    draw_bus(c, X(-1300), 860, 0.42, tg, seed=4)
    draw_character(c, Pose(expr="joy", r_sh=150, r_abd=30, r_el=20, r_hand="open"), View(x=X(1200), y=850, scale=0.42 * 1.3, yaw=-30), outfit=A.GRANDPA)
    draw_character(c, Pose(expr="joy", l_sh=150, l_abd=30, l_el=20, l_hand="open"), View(x=X(1650), y=850, scale=0.42 * 1.3, yaw=-40))
    badge(c, "40 YEARS · NEVER LATE", t - 0.2, y=980, size=96)

@shot(S("x8b"))
def x_14(c, t, d, tg):           # Grandpa close, smiling at you
    closeup(c, t, tg, dict(bg=lambda cc: A.draw_depot_bg(cc, 0, 0.6, tg), blur=12, chars=[dict(pose=Pose(expr="happy", head_yaw=-15), outfit=A.GRANDPA, scale=6.2, yaw=30, at=(900, 560))]))
    if t > 2.2:
        c.saveLayerAlpha(None, int(200 * smooth((t - 2.2) / 0.3)))
        c.drawPath(rrect(1240, 120, 1820, 460, 16), fill_paint(0xF2E2C0)); c.drawPath(rrect(1240, 120, 1820, 460, 16), stroke_paint(0xC9B48A, 14))
        A.draw_horse_omnibus(c, 1530, 400, 0.5)
        c.restore()

@shot(S("x9"))
def x_15(c, t, d, tg):           # 4,000 buses kneel: a wave of bows across the lot
    A.draw_depot_bg(c, 600, 0.3, tg, banner=True)
    X = lambda wx: W / 2 + (wx - 600) * 0.3
    for row in range(3):
        y = 900 + row * 70
        for k in range(7):
            kneel = smooth((t - 0.8 - k * 0.12 - row * 0.2) / 0.4)
            bx = X(-5000 + k * 2600 + row * 600)
            c.save(); c.translate(bx, y + 14 * kneel); c.rotate(5.0 * kneel); c.translate(-bx, -y)
            draw_bus(c, bx, y, 0.3 * (1 + row * 0.12), tg, seed=60 + k + row * 7)
            c.restore()
    draw_character(c, Pose(expr="joy"), View(x=X(1200), y=850, scale=0.4, yaw=-30), outfit=A.GRANDPA)
    badge(c, "REAL: BUSES CAN KNEEL", t - 1.0, y=150, size=66, fill=0xFFFFFF)

@shot(S("x9", 5.6))
def x_16(c, t, d, tg):           # low angle on a kneeling bus front + Grandpa
    A.draw_depot_bg(c, 0, 0.6, tg)
    k = smooth(t / 0.8)
    zz = lerp(1.0, 1.12, t / d)
    c.save(); c.translate(W / 2, H * 0.6); c.scale(zz, zz); c.translate(-W / 2, -H * 0.6)
    A.draw_bus_front(c, 700, 1150 + 40 * k, 1.5, driver=A.DRIVER, driver_pose=Pose(expr="happy"), kneel=k, number="12")
    draw_character(c, Pose(expr="joy", l_sh=-10, r_sh=-10, head_nod=4 * math.sin(t * 2)), View(x=1560, y=1060, scale=1.9, yaw=-30, pitch=10), outfit=A.GRANDPA)
    c.restore()

@shot(S("x10"))
def x_17(c, t, d, tg):           # beep beep beeeep: headlights flash in rows
    c.drawRect(skia.Rect(0, 0, W, H), fill_paint(0x1E2140))
    beeps = [0.0, 0.5, 1.0]
    on = any(b <= t < b + (0.25 if k < 2 else 0.9) for k, b in enumerate(beeps))
    for row in range(4):
        for k in range(8):
            x = 120 + k * 240 + (row % 2) * 120
            y = 340 + row * 180
            A.draw_bus_front(c, x, y + 60, 0.28 + row * 0.04, lights=1.0 if on else 0.0)
    if on:
        fx.flash(c, 0.08)

# ---------------- ENDING ------------------------------------------------
@shot(S("z1"))
def z_01(c, t, d, tg):           # you hand back the ticket; punch makes a second star
    c.drawRect(skia.Rect(0, 0, W, H), fill_paint(0xC98E62))
    k = smooth((t - 1.6) / 0.25)
    A.draw_ticket(c, 900, 600, 2.1, stars=2 if k > 0.05 else 1, rot=4, star_anim=max(0.05, k), glow=k)
    A.draw_punch(c, 1150 - 120 * k, 560, 1.7, closed=k)
    fx.vignette(c, 100)

@shot(S("z2"))
def z_02(c, t, d, tg):
    closeup(c, t, tg, dict(bg=lambda cc: A.draw_depot_bg(cc, 0, 0.6, tg), blur=12, chars=[dict(pose=Pose(expr="happy"), outfit=A.GRANDPA, scale=6.0, yaw=24, at=(920, 560), spk="G")]), LIPS)

@shot(S("z3"))
def z_03(c, t, d, tg):           # the buses go quiet at home; lights off one by one
    A.draw_depot_bg(c, 600, 0.3, tg)
    X = lambda wx: W / 2 + (wx - 600) * 0.3
    for row in range(3):
        y = 900 + row * 70
        for k in range(7):
            draw_bus(c, X(-5000 + k * 2600 + row * 600), y, 0.3 * (1 + row * 0.12), tg, seed=60 + k + row * 7)
    c.drawRect(skia.Rect(0, 0, W, H), fill_paint(0x101040, int(120 * smooth(t / d))))
    for q, (x, o) in enumerate([(1100, A.GRANDPA), (1300, HERO)]):
        draw_character(c, walk((tg * 1.4 + q * 0.3) % 1, "happy")[0], View(x=X(x + t * 300), y=850, scale=0.42, yaw=74), outfit=o)

@shot(S("z4"))
def z_04(c, t, d, tg):           # next morning: one bus. This time the door opens.
    cam = Cam(x=3400, zoom=0.55, y=-240)
    k = smooth(t / 1.2)
    side_scene(c, t, tg, dict(tod="morning", cam=cam, hero=dict(x=3500, pose=Pose(expr="happy"), yaw=-60), buses=[dict(x=lerp(4300, 3150, k) - BUS_L, seed=7)]))
    chapter(c, "NEXT MORNING", t - 0.1)

@shot(S("z5"))
def z_05(c, t, d, tg):           # question to the viewer, you look at camera
    closeup(c, t, tg, dict(bg=bg_street("morning", 3600, 0.8, -400), chars=[dict(pose=Pose(expr="smirk", head_yaw=-10), scale=6.0, yaw=15, at=(1250, 560))]))
    fx.kinetic_text(c, "WHAT WOULD", 520, 380, 110, t - 0.6, fill=0xFFFFFF, rot=-5)
    fx.kinetic_text(c, "YOU PICK?", 520, 540, 130, t - 0.9, fill=0xFFC93C, rot=-5)

@shot(S("z6"))
def z_06(c, t, d, tg):           # tease: cats appear behind you
    cam = Cam(x=6000, zoom=0.7, y=-260)
    side_scene(c, t, tg, dict(tod="morning", cam=cam, hero=dict(x=6000, pose=Pose(expr="surprised", head_yaw=-60), yaw=60)))
    for k in range(7):
        if t > 0.8 + k * 0.25:
            x, y = to_screen(cam, HERO_D, 5650 - k * 170, 0)
            A.draw_cat(c, x, y, 0.7, color=[0x7A8AA6, 0xFFC93C, 0x3A3F55, 0xE8A23B][k % 4], look=1.0, t=tg)
    fx.kinetic_text(c, "NEXT TIME", W / 2, 150, 80, t - 0.4, fill=0xFFFFFF)

@shot(E("z6", 0.6))
def end_card(c, t, d, tg):
    c.drawRect(skia.Rect(0, 0, W, H), fill_paint(0x262A63))
    from scene01 import logo
    logo(c, W / 2 + 140, H / 2, 2.6 * smooth(t / 0.4))

def _l(x0, y0, x1, y1):
    p = skia.Path(); p.moveTo(x0, y0); p.lineTo(x1, y1); return p

SHOTS.sort(key=lambda s: s[0])
STARTS = [s for s, _ in SHOTS]
DUR = TL.total

def render_frame(tg):
    import bisect
    i = max(0, bisect.bisect_right(STARTS, tg) - 1)
    t0 = STARTS[i]; t1 = STARTS[i + 1] if i + 1 < len(STARTS) else DUR
    surf = fx.surface(); c = surf.getCanvas(); c.clear(skia.Color(20, 18, 50))
    SHOTS[i][1](c, tg - t0, t1 - t0, tg)
    return surf

if __name__ == "__main__":
    import subprocess
    mode = sys.argv[1]
    if mode == "info":
        print("duration", DUR, "shots", len(SHOTS))
        for k, (s, f) in enumerate(SHOTS):
            e = SHOTS[k + 1][0] if k + 1 < len(SHOTS) else DUR
            print(f"{s:7.2f} {e - s:5.2f} {f.__name__}")
        sys.exit()
    if mode == "stills":
        for tt in [float(x) for x in sys.argv[2].split(",")]:
            render_frame(tt).makeImageSnapshot().save(f"/tmp/ep_{tt:06.2f}.png")
        sys.exit()
    # chunk render: python ep01.py chunk OUT f0 f1
    out, f0, f1 = sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    for f in range(f0, f1):
        img = render_frame(f / FPS).makeImageSnapshot()
        p.stdin.write(img.toarray(colorType=skia.kRGBA_8888_ColorType).tobytes())
    p.stdin.close(); p.wait()
    print("done", out)
