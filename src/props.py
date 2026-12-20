"""Vehicles and street perspective scenery drawn in the channel style."""
import math, random
import skia
from rig import col, fill_paint, stroke_paint, INK, draw_character, Pose, View, VARIANTS, lerp
from world import rrect, BG_INK, lin_grad

BUS_L, BUS_H = 2300.0, 600.0

def draw_bus(c, x, y, s, t, look_at=None, seed=11):
    """city bus, side view. (x, y) = rear-bottom on the ground, s = px per unit.
    look_at: screen (x, y) that passengers look towards."""
    R = random.Random(seed)
    L, Hh = BUS_L * s, BUS_H * s
    lw = 4.2 * s
    x0, x1, top, bot = x, x + L, y - Hh, y - 70 * s
    body = rrect(x0, top, x1, bot, 70 * s)
    shp = fill_paint(0x10142A, 70); shp.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 18 * s + 0.5))
    c.drawOval(skia.Rect(x0 + 40 * s, y - 30 * s, x1 - 40 * s, y + 26 * s), shp)
    # wheels behind body
    for wx in (x0 + 420 * s, x1 - 470 * s):
        c.drawCircle(wx, bot, 118 * s, fill_paint(0x1E2140))
    c.drawPath(body, stroke_paint(INK, lw * 2))
    c.save(); c.clipPath(body, doAntiAlias=True)
    # v2: rounded-body shading (light from above, darker towards the skirt)
    c.drawRect(skia.Rect(x0, top, x1, bot), skia.Paint(Shader=lin_grad(0, top, 0, bot, [(0, 0x5AA2F2), (0.35, 0x4589DE), (0.7, 0x3A7AD0), (1, 0x2C62B0)])))
    c.drawRect(skia.Rect(x0, top + Hh * 0.62, x1, top + Hh * 0.72), skia.Paint(Shader=lin_grad(0, top + Hh * 0.62, 0, top + Hh * 0.72, [(0, 0xFFFFFF), (1, 0xD8DEEE)])))
    c.drawRect(skia.Rect(x0, top + Hh * 0.72, x1, bot), skia.Paint(Shader=lin_grad(0, top + Hh * 0.72, 0, bot, [(0, 0x3472C6), (1, 0x22508F)])))
    c.drawRect(skia.Rect(x0, top, x1, top + 40 * s), fill_paint(0x2E66B5))
    c.drawRect(skia.Rect(x0, top + 40 * s, x1, top + 52 * s), fill_paint(0x9CCBFF, 120))
    c.restore()
    # windows with passengers
    n = 7
    wx0 = x0 + 140 * s
    span = (L - 420 * s) / n
    for i in range(n):
        wx = wx0 + i * span
        win = rrect(wx, top + 90 * s, wx + span - 40 * s, top + 330 * s, 26 * s)
        c.drawPath(win, fill_paint(0xBFE7FF))
        c.save(); c.clipPath(win, doAntiAlias=True)
        g = skia.Path(); g.moveTo(wx + 30 * s, top + 330 * s); g.lineTo(wx + 120 * s, top + 90 * s); g.lineTo(wx + 170 * s, top + 90 * s); g.lineTo(wx + 80 * s, top + 330 * s)
        c.drawPath(g, fill_paint(0xFFFFFF, 110))
        if i % 3 != 2:
            px = wx + (span - 40 * s) * R.uniform(0.35, 0.65)
            py = top + 330 * s + 120 * s
            o = VARIANTS[list(VARIANTS.keys())[(i * 5 + seed) % len(VARIANTS)]]
            pose = Pose(expr="neutral")
            yaw = R.choice([30, -30, 60, -60])
            if look_at is not None:
                dx = look_at[0] - px; dy = look_at[1] - (py - 300 * s)
                pose.head_yaw = max(-70, min(70, dx / (3.0 * s) * 0.15)) - yaw * 0.6
                pose.head_nod = max(-35, min(10, dy / (10 * s)))
                pose.look_y = -1.0 if dy < 0 else 0.0
                pose.expr = "surprised" if abs(dx) < 900 * s else "neutral"
            draw_character(c, pose, View(x=px, y=py, scale=s * 0.92, yaw=yaw, ground_anchor=True), outfit=o, shadow=False)
        c.restore()
        c.drawPath(win, stroke_paint(INK, lw * 0.8))
    # door, lights, details
    dx = x1 - 260 * s
    c.drawPath(rrect(dx, top + 90 * s, dx + 170 * s, bot - 10 * s, 20 * s), fill_paint(0x2E66B5))
    c.drawPath(rrect(dx + 15 * s, top + 105 * s, dx + 155 * s, top + 420 * s, 14 * s), fill_paint(0xBFE7FF))
    c.drawPath(rrect(dx, top + 90 * s, dx + 170 * s, bot - 10 * s, 20 * s), stroke_paint(INK, lw * 0.8))
    c.drawPath(rrect(x1 - 70 * s, top + Hh * 0.55, x1 - 10 * s, top + Hh * 0.68, 14 * s), fill_paint(0xFFF1B8))
    c.drawPath(rrect(x0 + 10 * s, top + Hh * 0.55, x0 + 60 * s, top + Hh * 0.68, 14 * s), fill_paint(0xFF5D6E))
    # route display (number glyph only)
    c.drawPath(rrect(x1 - 520 * s, top + 8 * s, x1 - 300 * s, top + 34 * s, 10 * s), fill_paint(0xFFB84D))
    for wx in (x0 + 420 * s, x1 - 470 * s):
        c.drawCircle(wx, bot, 104 * s, fill_paint(0x2A2D4F))
        c.drawCircle(wx, bot, 104 * s, stroke_paint(INK, lw))
        c.drawCircle(wx, bot, 48 * s, fill_paint(0xC9CFDD))
        c.drawCircle(wx, bot, 18 * s, fill_paint(0x7A8AA6))
    c.drawPath(body, stroke_paint(INK, lw))
    return (x0, top, x1, y)

def draw_car(c, x, y, s, color=0xE8475F, flip=False):
    """small parked car, side view, (x,y) rear-bottom"""
    L, Hh = 820 * s, 330 * s
    lw = 4.2 * s
    c.save()
    if flip:
        c.translate(x + L / 2, 0); c.scale(-1, 1); c.translate(-(x + L / 2), 0)
    bot = y - 50 * s
    body = rrect(x, y - 190 * s, x + L, bot, 60 * s)
    cab = skia.Path(); cab.moveTo(x + 150 * s, y - 180 * s); cab.cubicTo(x + 210 * s, y - Hh, x + 520 * s, y - Hh, x + 640 * s, y - 180 * s); cab.close()
    shape = skia.Op(body, cab, skia.PathOp.kUnion_PathOp)
    for wx in (x + 170 * s, x + L - 170 * s):
        c.drawCircle(wx, bot, 70 * s, fill_paint(0x1E2140))
    c.drawPath(shape, stroke_paint(INK, lw * 2))
    c.drawPath(shape, fill_paint(color))
    win = skia.Path(); win.moveTo(x + 215 * s, y - 190 * s); win.cubicTo(x + 250 * s, y - Hh + 40 * s, x + 500 * s, y - Hh + 40 * s, x + 575 * s, y - 190 * s); win.close()
    c.drawPath(win, fill_paint(0xBFE7FF))
    l = skia.Path(); l.moveTo(x + 400 * s, y - Hh + 30 * s); l.lineTo(x + 400 * s, y - 190 * s)
    c.drawPath(l, stroke_paint(color, 14 * s))
    c.drawPath(rrect(x + L - 50 * s, y - 170 * s, x + L - 10 * s, y - 130 * s, 10 * s), fill_paint(0xFFF1B8))
    for wx in (x + 170 * s, x + L - 170 * s):
        c.drawCircle(wx, bot, 62 * s, fill_paint(0x2A2D4F)); c.drawCircle(wx, bot, 62 * s, stroke_paint(INK, lw))
        c.drawCircle(wx, bot, 26 * s, fill_paint(0xC9CFDD))
    c.drawPath(shape, stroke_paint(INK, lw))
    c.restore()
