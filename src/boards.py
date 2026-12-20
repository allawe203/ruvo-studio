"""Character sheet + channel style board (PNG and PDF), drawn with the same rig."""
import math, os, sys
import skia
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from rig import (draw_character, Pose, View, HERO, VARIANTS, INK, fill_paint, stroke_paint, col, skeleton,
                 Projector, HEAD_R)
from poses import run, LEAP, TUCK, LAND, HERO_STAND, WAVE, THUMBS, CROUCH
from world import Street, Cam, W as SW, H as SH, rrect, BG_INK, SKY, BUILD, WIN_ON, NEON, AWN
from props import draw_bus
import fx
from scene01 import logo

OUT = os.path.join(HERE, "..", "out")
PAPER = 0xF3F2F8

def label(c, text, x, y, size=34, color=INK, weight="bold", align="left"):
    font = skia.Font(fx.typeface(weight), size)
    w = font.measureText(text)
    xx = x - w / 2 if align == "center" else x
    c.drawString(text, xx, y, font, fill_paint(color))
    return w

def panel(c, x, y, w, h, title=None):
    c.drawPath(rrect(x, y, x + w, y + h, 28), fill_paint(0xFFFFFF))
    c.drawPath(rrect(x, y, x + w, y + h, 28), stroke_paint(0xD9D8E6, 3))
    if title:
        label(c, title, x + 32, y + 56, 34, INK, "black")

def head_only(c, pose, x, y, r, outfit=HERO):
    """draw the character so the head (radius r px) is centred at x,y; clip below shoulders"""
    sc = r / HEAD_R
    v = View(scale=sc, yaw=pose.head_yaw * 0 + 18)
    J = skeleton(pose); pr = Projector(J, v)
    hx, hy, _ = pr(J["head"])
    v.x += x - hx; v.y += y - hy
    c.save()
    c.clipPath(rrect(x - r * 1.6, y - r * 1.4, x + r * 1.6, y + r * 1.75, 30), doAntiAlias=True)
    draw_character(c, pose, v, outfit=outfit, shadow=False)
    c.restore()

def character_sheet(path_png):
    Wd, Hd = 3600, 2400
    surf = skia.Surface(Wd, Hd); c = surf.getCanvas(); c.clear(col(PAPER))
    label(c, "RUVO", 80, 140, 120, INK, "black")
    label(c, "main character  ·  model sheet v2", 470, 135, 40, 0x6A6C8A, "semibold")
    logo(c, 3200, 105, 1.3)
    # turnaround
    panel(c, 60, 200, 2200, 1050, "TURNAROUND  (same rig, every shot)")
    yaws = [0, 35, 90, 145, 180]
    names = ["FRONT", "3/4", "SIDE", "3/4 BACK", "BACK"]
    gy = 1150
    for i, (yaw, n) in enumerate(zip(yaws, names)):
        x = 300 + i * 420
        draw_character(c, Pose(expr="neutral"), View(x=x, y=gy, scale=2.45, yaw=yaw))
        label(c, n, x, 1215, 30, 0x6A6C8A, "bold", "center")
    # proportion guides
    J = skeleton(Pose()); pr = Projector(J, View(x=300, y=gy, scale=2.45))
    top = pr(J["head"])[1] - HEAD_R * 2.45
    hd = 2 * HEAD_R * 2.45
    for k in range(5):
        y = top + k * hd
        if y > gy + 5:
            break
        l = skia.Path(); l.moveTo(110, y); l.lineTo(2220, y)
        c.drawPath(l, stroke_paint(0x9C9EC0, 2, 150))
        label(c, f"{k}", 80, y + 12, 26, 0x9C9EC0)
    l = skia.Path(); l.moveTo(110, gy); l.lineTo(2220, gy); c.drawPath(l, stroke_paint(0x9C9EC0, 2, 150))
    label(c, f"height = {(gy - top) / hd:.1f} heads", 1880, 300, 30, 0x6A6C8A, "semibold")
    # spec panel
    panel(c, 2300, 200, 1240, 1050, "LOCKED DESIGN RULES")
    rules = [
        "Head: perfect circle, pure white #FFFFFF,",
        "  soft 3D form shading, no hair, no ears.",
        "Face: 2 oval eyes + tiny highlight, short brows,",
        "  one-line mouth. Small blush. Nothing else.",
        "Hands: white round mitts (thumb only if open).",
        "Hoodie: hero orange #FF6B35, darker cuffs + hem,",
        "  kangaroo pocket, white drawstrings, chest dot.",
        "Trousers: navy joggers #2B3556 with cuffs.",
        "Sneakers: white #F6F7FB, grey sole, orange stripe.",
        "Outline: deep navy #1B1F33, 4.2 units (never black).",
        "Shapes: capsules + rounded paths only. No corners.",
        "Never redraw: every scene imports src/rig.py,",
        "  so the model cannot drift between shots.",
    ]
    for i, r_ in enumerate(rules):
        label(c, r_, 2340, 330 + i * 64, 34, INK if not r_.startswith("  ") else 0x45476A, "semibold")
    # expressions
    panel(c, 60, 1290, 1720, 1050, "EXPRESSIONS  (calm, minimal)")
    exprs = ["neutral", "happy", "joy", "determined", "focused", "surprised", "smirk", "worried"]
    for i, e in enumerate(exprs):
        x = 260 + (i % 4) * 410; y = 1560 + (i // 4) * 450
        p = Pose(expr=e)
        if e == "joy":
            p.head_roll = 6
        head_only(c, p, x, y, 120)
        label(c, e.upper(), x, y + 262, 28, 0x6A6C8A, "bold", "center")
    # poses
    panel(c, 1820, 1290, 1720, 1050, "KEY POSES")
    rp, _ = run(0.35)
    poses = [(rp, 70, "SPRINT"), (LEAP, 80, "LEAP"), (TUCK, 80, "FLIP TUCK"), (LAND, 55, "HERO LANDING"),
             (HERO_STAND, 28, "HERO STAND"), (WAVE, 12, "WAVE")]
    for i, (p, yaw, n) in enumerate(poses):
        x = 2090 + (i % 3) * 560; y = 1760 + (i // 3) * 500
        draw_character(c, p, View(x=x, y=y, scale=1.25, yaw=yaw))
        label(c, n, x, y + 60, 28, 0x6A6C8A, "bold", "center")
    surf.makeImageSnapshot().save(path_png)

def style_board(path_png, path_pdf):
    Wd, Hd = 3600, 2400
    def draw(c):
        c.clear(col(PAPER))
        label(c, "CHANNEL STYLE GUIDE", 80, 140, 110, INK, "black")
        label(c, "channel name RUVO  ·  What If cartoon stories", 1420, 135, 40, 0x6A6C8A, "semibold")
        # 1 palette
        panel(c, 60, 200, 1700, 640, "PALETTE")
        groups = [("Character", [0xFFFFFF, 0xFF6B35, 0xD9512A, 0xB8421F, 0x2B3556, 0xF6F7FB, 0x1B1F33]),
                  ("Background", [0x262A63, 0x5B4A97, 0xC27BA8, 0xFFB58F, 0x4E5E8C, 0x3F6E86, 0x464A73, 0x8E90B8]),
                  ("Lights / accents", [0xFFD98A, 0xFFE9B8, 0x5CF2FF, 0xFF6FD8, 0xB6FF6A, 0xFFE45C, 0xFFC93C])]
        for gi, (gname, cols) in enumerate(groups):
            y = 300 + gi * 175
            label(c, gname, 100, y + 60, 32, 0x45476A, "bold")
            for i, cc in enumerate(cols):
                x = 440 + i * 160
                c.drawPath(rrect(x, y, x + 130, y + 110, 20), fill_paint(cc))
                c.drawPath(rrect(x, y, x + 130, y + 110, 20), stroke_paint(0xD9D8E6, 3))
                label(c, f"#{cc:06X}", x + 65, y + 145, 22, 0x6A6C8A, "semibold", "center")
        # 2 cast hoodie variants
        panel(c, 1800, 200, 1740, 640, "SUPPORTING CAST  (same body, new hoodie)")
        names = list(VARIANTS.keys())
        draw_character(c, Pose(expr="smirk"), View(x=1990, y=780, scale=1.45, yaw=20))
        label(c, "hero", 1990, 820, 24, 0x6A6C8A, "bold", "center")
        for i, n in enumerate(names):
            x = 2210 + i * 220
            draw_character(c, Pose(expr=["happy", "neutral", "surprised", "joy", "neutral", "focused"][i]),
                           View(x=x, y=780, scale=1.2, yaw=[-20, 25, -30, 15, -15, 30][i]), outfit=VARIANTS[n])
            label(c, n, x, 820, 24, 0x6A6C8A, "bold", "center")
        # 3 background sample
        panel(c, 60, 880, 2200, 980, "BACKGROUNDS: BUSY WORLD, CALM CHARACTERS")
        st = Street(seed=7)
        s = skia.Surface(SW, SH); cc = s.getCanvas()
        cam = Cam(x=6000, zoom=0.5, y=40)
        st.draw_all(cc, cam, 1.0)
        from world import to_screen
        bx, by = to_screen(cam, 0.61, 5900, 0)
        draw_bus(cc, bx, by, cam.zoom / 0.61, 1.0)
        hx, hy = to_screen(cam, 0.6, 5400, 0)
        p, _ = run(0.3)
        draw_character(cc, p, View(x=hx, y=hy, scale=cam.zoom / 0.6, yaw=74))
        img = s.makeImageSnapshot()
        c.save(); c.clipPath(rrect(100, 960, 100 + 2120, 960 + 1192 * 0.7, 20), doAntiAlias=True)
        c.drawImageRect(img, skia.Rect(100, 960, 100 + 2120, 960 + 2120 * 9 / 16), skia.SamplingOptions(skia.FilterMode.kLinear))
        c.restore()
        notes = ["Blue-hour city: lit shop windows, awnings, neon,",
                 "string lights, plants, crowd, signs, birds.",
                 "Backgrounds use softer navy outlines and lower",
                 "contrast; only characters get full ink lines.",
                 "Parallax layers: sky / skyline / buildings /",
                 "shops / crowd / hero lane / foreground blur."]
        y0 = 960 + 2120 * 9 / 16 * 0.7
        # 4 line + shading
        panel(c, 2300, 880, 1240, 980, "LINE  ·  SHADING  ·  TEXT")
        specs = ["Outline: navy #1B1F33, 4.2 units, round joins.",
                 "Cel shading: ONE darker tone, light from",
                 "  top-left, offset copy clipped to the shape.",
                 "Head shade #E3E7F1 + small white rim highlight.",
                 "No gradients on characters. Glow only on lights.",
                 "",
                 "On-screen text: Inter Display Black,",
                 "  ink outline 16% of size, drop shadow,",
                 "  -5 deg tilt, pop-in with overshoot.",
                 "Numbers in yellow #FFC93C, words in white."]
        for i, r_ in enumerate(specs):
            label(c, r_, 2340, 1000 + i * 58, 32, INK if not r_.startswith("  ") else 0x45476A, "semibold")
        fx.kinetic_text(c, "WHAT IF", 2900, 1660, 120, 1.0, fill=0xFFFFFF, rot=-5)
        fx.kinetic_text(c, "100x FASTER?", 2900, 1790, 84, 1.0, fill=0xFFC93C, rot=-5)
        # 5 logo + camera rules
        panel(c, 60, 1900, 1240, 440, "LOGO PROPOSAL")
        c.drawPath(rrect(110, 1990, 1250, 2300, 24), fill_paint(0x262A63))
        logo(c, 720, 2145, 2.3)
        panel(c, 1340, 1900, 2200, 440, "CAMERA RULES FROM THE RESEARCH")
        cam_rules = ["New shot every 2-4 s (1-2 s in action), 8-12 cuts in the first 30 s.",
                     "First image = the ability or the danger. Insert / ECU to prove it.",
                     "Wide for scale, low angle for power, high angle for weakness / impact.",
                     "Tracking for speed, push-in on decisions, whip pan + match cuts to link shots.",
                     "Speed ramp at the peak: slow-mo + silence, then snap back with a hit."]
        for i, r_ in enumerate(cam_rules):
            label(c, r_, 1380, 2030 + i * 58, 32, INK, "semibold")
    surf = skia.Surface(Wd, Hd); draw(surf.getCanvas()); surf.makeImageSnapshot().save(path_png)
    stream = skia.FILEWStream(path_pdf)
    with skia.PDF.MakeDocument(stream) as doc:
        with doc.page(Wd, Hd) as pc:
            draw(pc)
    stream.flush()

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    character_sheet(os.path.join(OUT, "nuri_character_sheet.png"))
    style_board(os.path.join(OUT, "style_board.png"), os.path.join(OUT, "style_guide.pdf"))
    print("ok")
