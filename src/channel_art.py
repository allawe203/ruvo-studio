"""Channel art drawn with the same rig as the episodes (so the character is identical).
profile 800x800 (reads as a small circle) and banner 2560x1440 (key content in the
centre 1546x423 safe area)."""
import os, sys, math
import skia
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from rig import draw_character, Pose, View, HERO, VARIANTS, fill_paint, stroke_paint, col, INK, lighter
from poses import HERO_STAND, WAVE, run_front
from world import rrect, lin_grad
from props import draw_bus
import assets as A
import fx

OUT = os.path.join(HERE, "..", "out")

def surface(w, h):
    return skia.Surface(w, h)

def rays(c, cx, cy, r, n, color, alpha):
    for k in range(n):
        a0 = k * 2 * math.pi / n; a1 = a0 + math.pi / n
        p = skia.Path(); p.moveTo(cx, cy)
        p.lineTo(cx + math.cos(a0) * r, cy + math.sin(a0) * r); p.lineTo(cx + math.cos(a1) * r, cy + math.sin(a1) * r); p.close()
        c.drawPath(p, fill_paint(color, alpha))

def profile(path):
    S = 800
    s = surface(S, S); c = s.getCanvas()
    c.drawRect(skia.Rect(0, 0, S, S), skia.Paint(Shader=skia.GradientShader.MakeRadial(skia.Point(S * 0.5, S * 0.45), S * 0.75,
               [col(0xFFB36B), col(0xFF6B35), col(0x262A63)], [0.0, 0.55, 1.0])))
    rays(c, S / 2, S * 0.46, S, 18, 0xFFFFFF, 22)
    # the character, chest up, big round head filling the circle
    p = Pose(expr="smirk", head_yaw=-8, head_roll=4, r_sh=150, r_abd=50, r_el=35, r_hand="open", l_sh=10, l_el=40)
    v = View(scale=3.05, yaw=14, pitch=4)
    from ep_engine import place
    place(p, v, "head", (S * 0.50, S * 0.40))
    draw_character(c, p, v, outfit=HERO, shadow=False)
    # soft vignette towards the circle edge
    c.drawRect(skia.Rect(0, 0, S, S), skia.Paint(Shader=skia.GradientShader.MakeRadial(skia.Point(S / 2, S / 2), S * 0.5,
               [col(0x000000, 0), col(0x000000, 0), col(0x0B0D2A, 90)], [0.0, 0.78, 1.0])))
    s.makeImageSnapshot().save(path)

def banner(path):
    Wb, Hb = 2560, 1440
    s = surface(Wb, Hb); c = s.getCanvas()
    c.drawRect(skia.Rect(0, 0, Wb, Hb), skia.Paint(Shader=lin_grad(0, 0, 0, Hb, [(0, 0x2A2C63), (0.45, 0x6B4FA0), (0.62, 0xFF8E6B), (1, 0xFFC28A)])))
    # city skyline silhouettes with haze (full width, outside the safe area too)
    import random
    R = random.Random(5)
    for layer, (base, colr, a) in enumerate([(820, 0x4A3F86, 255), (900, 0x5E4E9A, 255)]):
        x = -40
        while x < Wb:
            w = R.uniform(90, 200); h = R.uniform(120, 360) * (1.2 - layer * 0.3)
            c.drawRect(skia.Rect(x, base - h, x + w, Hb), fill_paint(colr, a))
            for j in range(int(h / 40)):
                for i in range(int(w / 34)):
                    if R.random() < 0.3:
                        c.drawRect(skia.Rect(x + 10 + i * 34, base - h + 14 + j * 40, x + 22 + i * 34, base - h + 30 + j * 40), fill_paint(0xFFD98A, 170))
            x += w + R.uniform(4, 20)
        c.drawRect(skia.Rect(0, 0, Wb, Hb), skia.Paint(Shader=lin_grad(0, 500, 0, 1000, [(0, 0xFFB08A), (1, 0xFFB08A)]), Alphaf=0.22))
    # road
    c.drawRect(skia.Rect(0, 905, Wb, Hb), skia.Paint(Shader=lin_grad(0, 905, 0, 1100, [(0, 0x464A73), (1, 0x2B2E52)])))
    for k in range(14):
        c.drawPath(rrect(k * 200 - 60, 985, k * 200 + 60, 995, 5), fill_paint(0xE9E3C8, 160))
    # safe area: 1546x423 centred -> x 507..2053, y 508..931
    sx0, sy0, sx1, sy1 = 507, 508, 2053, 931
    # a line of buses following the hero, running to the right
    sbus = 0.34
    for i in range(5):
        draw_bus(c, 1000 - 790 - i * 1000, 905, sbus, 0, seed=11 + i)
    p, lift = run_front(0.82)
    from rig import View as V
    pr, l2 = __import__("poses").run(0.25)
    pr.expr = "joy"
    draw_character(c, pr, V(x=1150, y=920 - l2 * 1.0, scale=1.0, yaw=74))
    # wordmark + line, inside the safe area
    c.save(); c.translate(1380, 700)
    c.drawCircle(0, 0, 70, fill_paint(0xFFFFFF)); c.drawCircle(0, 0, 70, stroke_paint(INK, 7))
    c.drawCircle(-20, -6, 8, fill_paint(INK)); c.drawCircle(20, -6, 8, fill_paint(INK))
    orb = skia.Path(); orb.addOval(skia.Rect(-120, -32, 120, 32))
    c.save(); c.rotate(-18); c.drawPath(orb, stroke_paint(0xFF6B35, 12)); c.restore()
    c.restore()
    fx.kinetic_text(c, "RUVO", 1490, 670, 160, 10, fill=0xFFFFFF, rot=-3, align="left")
    fx.kinetic_text(c, "WHAT IF STORIES", 1500, 790, 62, 10, fill=0xFFC93C, rot=-3, align="left")
    s.makeImageSnapshot().save(path)

if __name__ == "__main__":
    profile(os.path.join(OUT, "channel_profile_800.png"))
    banner(os.path.join(OUT, "channel_banner_2560x1440.png"))
    print("ok")
