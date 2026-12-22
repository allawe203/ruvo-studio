"""Locations and props for Ruvo episodes (built from code, saved into assets/sets.blend by build_sets.py).
Same style as ruvo3d.py: soft materials + navy inverted-hull outline."""
import bpy, bmesh, math, random
from mathutils import Vector
from ruvo3d import (mat, add_outline, new_mesh_obj, bm_box, bm_cyl, bm_sphere, bm_capsule, bevel, subsurf, tube_curve,
                    link, hexcol, window_shader, FONT_PATH, Character, stand_pose, build_bus, OUTFITS, INK, lerp)

def _coll(name):
    c = bpy.data.collections.new(name); bpy.context.scene.collection.children.link(c); return c

def _p(coll, nm, bm, m, loc, rot=(0, 0, 0), bev=0.0, ol=0.0, sub=0, smooth=True):
    ob = new_mesh_obj(nm, bm, m, coll, smooth=smooth); ob.location = loc; ob.rotation_euler = rot
    if bev:
        bevel(ob, bev, 3)
    if sub:
        subsurf(ob, sub)
    if ol:
        add_outline(ob, ol)
    return ob

def _text(coll, nm, body, size, m, loc, rot=(math.radians(90), 0, 0), extrude=0.01, align="CENTER"):
    cu = bpy.data.curves.new(nm, "FONT"); cu.body = body; cu.align_x = align; cu.align_y = "CENTER"; cu.size = size; cu.extrude = extrude
    try:
        f = bpy.data.fonts.load(FONT_PATH, check_existing=True); cu.font = f
    except Exception:
        pass
    ob = bpy.data.objects.new(nm, cu); cu.materials.append(m); link(ob, coll); ob.location = loc; ob.rotation_euler = rot
    return ob

# ------------------------------------------------------------------ BRIDGE (sunset, river, skyline)
def build_bridge(length=320.0):
    C = _coll("Bridge")
    deck_m = mat("bdeck", 0x4A4E78, 0.9); rail_m = mat("brail", 0xE8475F, 0.5); post_m = mat("bpost", 0xC9384F, 0.5)
    _p(C, "b_road", bm_box(12, length, 0.4), deck_m, (0, length / 2 - 60, -0.2))
    for k in range(int(length / 6)):
        _p(C, f"b_dash{k}", bm_box(0.18, 2.4, 0.02), mat("paint", 0xE9E3C8, 0.6), (0, -60 + k * 6, 0.01))
    for sd in (-1, 1):
        _p(C, f"b_walk{sd}", bm_box(2.4, length, 0.5), mat("bwalk", 0x9A9CC4, 0.85), (sd * 7.2, length / 2 - 60, -0.05), bev=0.04)
        _p(C, f"b_rail{sd}", bm_box(0.18, length, 0.14), rail_m, (sd * 8.4, length / 2 - 60, 1.15), bev=0.04, ol=0.02)
        _p(C, f"b_rail2{sd}", bm_box(0.12, length, 0.10), rail_m, (sd * 8.4, length / 2 - 60, 0.65), bev=0.03)
        for k in range(int(length / 3)):
            _p(C, f"b_post{sd}{k}", bm_box(0.12, 0.12, 1.0), post_m, (sd * 8.4, -60 + k * 3, 0.7), bev=0.02)
        _p(C, f"b_girder{sd}", bm_box(0.6, length, 1.6), mat("bgird", 0x343B6B, 0.8), (sd * 7.9, length / 2 - 60, -1.2), bev=0.05, ol=0.03)
    # two towers + cables (suspension look)
    for ty in (20.0, 140.0):
        for sd in (-1, 1):
            _p(C, f"b_tower{sd}{ty}", bm_box(1.1, 1.6, 26), post_m, (sd * 9.2, ty, 12), bev=0.15, ol=0.04)
        _p(C, f"b_cross{ty}", bm_box(19.5, 1.2, 1.2), post_m, (0, ty, 24.5), bev=0.12, ol=0.04)
    for sd in (-1, 1):
        pts = [(sd * 9.2, -60, 2), (sd * 9.2, 20, 25), (sd * 9.2, 80, 6), (sd * 9.2, 140, 25), (sd * 9.2, 220, 2)]
        tube_curve(f"b_cable{sd}", pts, 0.09, rail_m, C)
        for k in range(-56, 216, 6):
            u = k
            # approximate cable height
            if u < 20:
                z = lerp(2, 25, (u + 60) / 80) ** 1.0
            elif u < 140:
                z = 6 + 19 * ((u - 80) / 60) ** 2
            else:
                z = lerp(25, 2, (u - 140) / 80)
            if z > 2.4:
                _p(C, f"b_hang{sd}{k}", bm_cyl(0.025, z - 1.2, 6), rail_m, (sd * 9.2, u, 1.2 + (z - 1.2) / 2))
    # river + far skyline + hills
    _p(C, "b_water", bm_box(900, 900, 0.1), mat("water", 0x3E6FB5, 0.15, spec=0.8), (0, 100, -9))
    R = random.Random(4)
    cols = [0xC97B84, 0x8E7CC3, 0xF2B880, 0x7FB7BE, 0xB08BBB, 0xE8C9A8]
    for side in (-1, 1):
        for i in range(36):
            x = side * R.uniform(60, 220); y = R.uniform(-80, 320); w = R.uniform(8, 18); h = R.uniform(12, 55)
            _p(C, f"b_sky{side}{i}", bm_box(w, w, h), window_shader(f"bsky{side}{i}", cols[i % len(cols)]), (x, y, -9 + h / 2), bev=0.2)
    for i in range(10):
        _p(C, f"b_hill{i}", bm_sphere(1, 24, 12, (60, 50, 18)), mat("hill", 0x6E6AA6, 0.9), (R.uniform(-300, 300), 420 + R.uniform(0, 60), -10))
    for k in range(int(length / 18)):
        for sd in (-1, 1):
            _p(C, f"b_lamp{sd}{k}", bm_cyl(0.08, 4.0, 10), mat("lamppost", 0x2A3160, 0.5), (sd * 8.0, -54 + k * 18, 2.0), ol=0.015)
            _p(C, f"b_lampb{sd}{k}", bm_sphere(0.28, 14, 8), mat("lampbulb", 0xFFE7A0, 0.2, emit=4.0), (sd * 8.0, -54 + k * 18, 4.1))
    return C

# ------------------------------------------------------------------ KITCHEN (7:00 morning, Grandpa's house)
def build_kitchen():
    C = _coll("Kitchen")
    wall = mat("kwall", 0xF6E7D2, 0.9); floor = mat("kfloor", 0xC98F5E, 0.7); wood = mat("kwood", 0x9B6A45, 0.6)
    _p(C, "k_floor", bm_box(9, 7, 0.1), floor, (0, 0, -0.05))
    _p(C, "k_back", bm_box(9, 0.2, 3.2), wall, (0, 3.5, 1.6))
    _p(C, "k_left", bm_box(0.2, 7, 3.2), wall, (-4.5, 0, 1.6))
    _p(C, "k_right", bm_box(0.2, 7, 3.2), wall, (4.5, 0, 1.6))
    _p(C, "k_ceil", bm_box(9, 7, 0.1), mat("kceil", 0xFFF7EA, 0.9), (0, 0, 3.2))
    _p(C, "k_tiles", bm_box(4.2, 0.05, 0.9), mat("ktile", 0x9ED3C8, 0.4), (2.2, 3.38, 1.35))
    # window with morning sky
    _p(C, "k_window", bm_box(1.8, 0.05, 1.3), mat("kwin", 0xBFE6FF, 0.2, emit=1.8), (-1.8, 3.38, 1.75))
    _p(C, "k_winframe", bm_box(1.95, 0.08, 0.08), wood, (-1.8, 3.35, 1.75), ol=0.01)
    _p(C, "k_winframe2", bm_box(0.08, 0.08, 1.4), wood, (-1.8, 3.35, 1.75), ol=0.01)
    # counter + cabinets + fridge
    _p(C, "k_counter", bm_box(4.2, 0.7, 0.9), mat("kcab", 0x5FA8A0, 0.6), (2.2, 3.05, 0.45), bev=0.04, ol=0.02)
    _p(C, "k_top", bm_box(4.3, 0.75, 0.06), mat("ktop", 0xF4F1EA, 0.4), (2.2, 3.03, 0.93), bev=0.02, ol=0.01)
    _p(C, "k_upper", bm_box(4.2, 0.4, 0.7), mat("kcab", 0x5FA8A0, 0.6), (2.2, 3.2, 2.3), bev=0.04, ol=0.02)
    _p(C, "k_fridge", bm_box(0.9, 0.8, 2.0), mat("kfridge", 0xF4F1EA, 0.4), (3.85, 2.95, 1.0), bev=0.08, ol=0.025)
    _p(C, "k_kettle", bm_sphere(1, 20, 10, (0.14, 0.14, 0.12)), mat("kettle", 0xE8475F, 0.3), (1.2, 3.0, 1.08), ol=0.008)
    _p(C, "k_plant", bm_sphere(1, 16, 8, (0.22, 0.22, 0.3)), mat("leaf", 0x3FA37A, 0.8), (3.0, 3.0, 1.25), ol=0.01)
    # table + chairs + mugs
    _p(C, "k_table", bm_cyl(0.75, 0.07, 40), wood, (0, 0.6, 0.76), bev=0.02, ol=0.02)
    _p(C, "k_tleg", bm_cyl(0.08, 0.72, 12), wood, (0, 0.6, 0.38))
    _p(C, "k_cloth", bm_cyl(0.6, 0.01, 40), mat("cloth", 0xFFC93C, 0.8), (0, 0.6, 0.80))
    for sd in (-1, 1):
        _p(C, f"k_chair{sd}", bm_box(0.5, 0.5, 0.06), wood, (sd * 1.05, 0.6, 0.48), bev=0.02, ol=0.015)
        _p(C, f"k_chairb{sd}", bm_box(0.06, 0.5, 0.6), wood, (sd * 1.32, 0.6, 0.8), bev=0.02, ol=0.015)
        for lx in (-0.2, 0.2):
            for ly in (-0.2, 0.2):
                _p(C, f"k_cleg{sd}{lx}{ly}", bm_cyl(0.025, 0.46, 8), wood, (sd * 1.05 + lx, 0.6 + ly, 0.23))
        _p(C, f"k_mug{sd}", bm_cyl(0.05, 0.1, 16), mat("mug", 0x4CC9F0 if sd > 0 else 0xFF6B35, 0.4), (sd * 0.35, 0.5, 0.86), ol=0.005)
    # wall clock (7:00) + framed photo of bus 42
    _p(C, "k_clock", bm_cyl(0.28, 0.05, 40), mat("clockface", 0xFFFFFF, 0.4), (1.0, 3.38, 2.45), (math.radians(90), 0, 0), ol=0.015)
    _p(C, "k_hand_h", bm_box(0.03, 0.02, 0.16), mat("ink", INK, 0.35), (1.0, 3.35, 2.52))
    _p(C, "k_hand_m", bm_box(0.02, 0.02, 0.22), mat("ink", INK, 0.35), (1.0, 3.345, 2.36))
    _p(C, "k_frame", bm_box(1.2, 0.06, 0.85), mat("frame", 0x7A5A44, 0.5), (-0.4, 3.37, 2.15), bev=0.03, ol=0.015)
    _p(C, "k_photo_bg", bm_box(1.04, 0.02, 0.7), mat("photosky", 0xFFE3C9, 0.8), (-0.4, 3.33, 2.15))
    return C

# ------------------------------------------------------------------ CITY (toy-city map, seen from above)
GRID = 34.0          # block pitch (m)
def build_city(n=7):
    """n x n blocks; roads on the grid lines x = i*GRID, y = j*GRID (i, j in 0..n)."""
    C = _coll("City")
    R = random.Random(9)
    roof = [0xE8475F, 0xFFC93C, 0x4CC9F0, 0xA78BFA, 0x3DDC97, 0xF2B880, 0xC97B84, 0x7FB7BE]
    walls = [0xE8C9A8, 0xC97B84, 0x8E7CC3, 0xF2B880, 0x7FB7BE, 0xE9D7B9]
    span = n * GRID
    _p(C, "c_ground", bm_box(span + 120, span + 120, 0.2), mat("cgrass", 0x86C98A, 0.9), (span / 2, span / 2, -0.15))
    for i in range(n + 1):
        _p(C, f"c_rx{i}", bm_box(11, span + 11, 0.05), mat("asphalt", 0x464A73, 0.9), (i * GRID, span / 2, 0.0))
        _p(C, f"c_ry{i}", bm_box(span + 11, 11, 0.05), mat("asphalt", 0x464A73, 0.9), (span / 2, i * GRID, 0.0))
    for i in range(n):
        for j in range(n):
            cx, cy = (i + 0.5) * GRID, (j + 0.5) * GRID
            if (i, j) in ((3, 3), (5, 1)):               # park blocks
                _p(C, f"c_park{i}{j}", bm_box(GRID - 13, GRID - 13, 0.3), mat("cpark", 0x5DBB72, 0.9), (cx, cy, 0.1), bev=0.3)
                for q in range(6):
                    _p(C, f"c_tree{i}{j}{q}", bm_sphere(2.2, 14, 8), mat("leaf", 0x3FA37A, 0.8), (cx + R.uniform(-8, 8), cy + R.uniform(-8, 8), 2.4), ol=0.05)
                continue
            _p(C, f"c_walk{i}{j}", bm_box(GRID - 11, GRID - 11, 0.25), mat("sidewalk", 0x9A9CC4, 0.85), (cx, cy, 0.1))
            for q in range(4):
                bx = cx + (-6.5 if q % 2 else 6.5); by = cy + (-6.5 if q < 2 else 6.5)
                h = R.uniform(6, 22); w = R.uniform(9, 11)
                wc = walls[R.randrange(len(walls))]
                _p(C, f"c_b{i}{j}{q}", bm_box(w, w, h), window_shader(f"cb{i}{j}{q}", wc), (bx, by, h / 2), bev=0.25, ol=0.08)
                _p(C, f"c_roof{i}{j}{q}", bm_box(w + 0.3, w + 0.3, 0.5), mat("roof" + str(q), roof[(i * 3 + j + q) % len(roof)], 0.7), (bx, by, h + 0.2), bev=0.1)
    # depot (top right) + bridge stub (river along x=-30)
    _p(C, "c_river", bm_box(26, span + 120, 0.1), mat("water", 0x3E6FB5, 0.15, spec=0.8), (-26, span / 2, -0.05))
    return C

def city_road_points(n=7, step=6.0):
    """lane points on every road of the city grid (for bus floods)"""
    out = []
    span = n * GRID
    for i in range(n + 1):
        y = 4.0
        while y < span - 4:
            out.append((i * GRID - 2.2, y, math.pi * 0.5 * 0 + 0.0)); out.append((i * GRID + 2.2, y, math.pi))
            y += step
    for j in range(n + 1):
        x = 4.0
        while x < span - 4:
            out.append((x, j * GRID - 2.2, -math.pi / 2)); out.append((x, j * GRID + 2.2, math.pi / 2))
            x += step
    return out

# ------------------------------------------------------------------ PARK (merry-go-round ring)
def build_park(ring_r=26.0):
    C = _coll("Park")
    _p(C, "p_grass", bm_cyl(80, 0.2, 64), mat("pgrass", 0x7CC77F, 0.9), (0, 0, -0.1))
    ring = bm_cyl(ring_r + 6, 0.06, 96)
    _p(C, "p_ring", ring, mat("asphalt", 0x464A73, 0.9), (0, 0, 0.0))
    _p(C, "p_inner", bm_cyl(ring_r - 6, 0.12, 96), mat("pgrass2", 0x8FD490, 0.9), (0, 0, 0.02))
    for nm in ("p_grass", "p_inner"):          # no green colour bleeding onto the white heads
        ob = bpy.data.objects.get(nm)
        if ob is not None:
            ob.visible_diffuse = False; ob.visible_glossy = False
    _p(C, "p_fount", bm_cyl(3.0, 0.6, 40), mat("stone", 0xC9CDE6, 0.6), (0, 0, 0.3), bev=0.1, ol=0.04)
    _p(C, "p_water", bm_cyl(2.6, 0.05, 40), mat("water", 0x3E6FB5, 0.15, spec=0.8), (0, 0, 0.62))
    R = random.Random(5)
    for q in range(22):
        a = R.uniform(0, 2 * math.pi); rr = R.uniform(ring_r + 9, 60)
        x, y = rr * math.cos(a), rr * math.sin(a)
        _p(C, f"p_trunk{q}", bm_cyl(0.18, 2.6, 10), mat("trunk", 0x7A5A44, 0.8), (x, y, 1.3), ol=0.02)
        _p(C, f"p_crown{q}", bm_sphere(R.uniform(1.6, 2.4), 18, 10), mat("leaf", 0x3FA37A, 0.8), (x, y, 3.6), ol=0.05)
    for q in range(8):
        a = q / 8 * 2 * math.pi
        x, y = (ring_r + 7.5) * math.cos(a), (ring_r + 7.5) * math.sin(a)
        _p(C, f"p_bench{q}", bm_box(1.8, 0.5, 0.1), mat("kwood", 0x9B6A45, 0.6), (x, y, 0.5), (0, 0, a + math.pi / 2), bev=0.02, ol=0.015)
        ta = a + math.pi / 2
        for lg in (-0.75, 0.75):          # legs: the bench stands on the grass instead of floating
            _p(C, f"p_bleg{q}{lg}", bm_box(0.1, 0.42, 0.45), mat("lamppost", 0x2A3160, 0.5), (x + lg * math.cos(ta), y + lg * math.sin(ta), 0.225), (0, 0, ta), ol=0.01)
    for k in range(48):
        a = k / 48 * 2 * math.pi
        _p(C, f"p_dash{k}", bm_box(0.18, 1.8, 0.02), mat("paint", 0xE9E3C8, 0.6), (ring_r * math.cos(a), ring_r * math.sin(a), 0.04), (0, 0, a))
    return C

# ------------------------------------------------------------------ DEPOT (last stop, the big lot)
def build_depot():
    C = _coll("Depot")
    _p(C, "d_lot", bm_box(260, 200, 0.2), mat("asphalt", 0x464A73, 0.9), (0, 60, -0.1))
    for r in range(14):
        _p(C, f"d_line{r}", bm_box(0.15, 160, 0.02), mat("paint", 0xE9E3C8, 0.6), (-90 + r * 14, 70, 0.01))
    _p(C, "d_hall", bm_box(110, 30, 16), window_shader("dhall", 0xE8C9A8), (0, 170, 8), bev=0.4, ol=0.1)
    _p(C, "d_roof", bm_box(112, 32, 1.2), mat("droof", 0xE8475F, 0.6), (0, 170, 16.4), bev=0.2, ol=0.06)
    _p(C, "d_sign", bm_box(30, 0.5, 4), mat("sign", 0x1E2140, 0.4), (0, 154.6, 12.5), bev=0.1, ol=0.05)
    _text(C, "d_signtxt", "BUS DEPOT", 2.6, mat("signnum", 0xFFB84D, 0.4, emit=4.0), (0, 154.2, 12.5))
    _p(C, "d_clock", bm_cyl(3.0, 0.4, 48), mat("clockface", 0xFFFFFF, 0.4, emit=0.6), (34, 154.6, 11), (math.radians(90), 0, 0), ol=0.08)
    hm = mat("ink", INK, 0.35)
    hh = _p(C, "d_hand_h", bm_box(0.25, 0.1, 1.5), hm, (34, 154.2, 11.6)); hh["clock"] = "h"
    mm = _p(C, "d_hand_m", bm_box(0.18, 0.1, 2.3), hm, (34, 154.1, 11.9)); mm["clock"] = "m"
    # last-stop shelter
    _p(C, "d_stop", bm_box(6, 2, 0.2), mat("droof", 0xE8475F, 0.6), (14, 20, 2.8), bev=0.05, ol=0.03)
    for sx in (-2.8, 2.8):
        _p(C, f"d_stopp{sx}", bm_cyl(0.08, 2.8, 10), mat("lamppost", 0x2A3160, 0.5), (14 + sx, 20.6, 1.4))
    _p(C, "d_stopsign", bm_cyl(0.6, 0.08, 32), mat("stopsign", 0xFFC93C, 0.5), (18, 19, 3.2), (math.radians(90), 0, 0), ol=0.02)
    _text(C, "d_stoptxt", "LAST STOP", 0.22, mat("ink", INK, 0.35), (18, 18.95, 3.2))
    _p(C, "d_stoppost", bm_cyl(0.06, 3.2, 8), mat("lamppost", 0x2A3160, 0.5), (18, 19.05, 1.6))
    for k in range(10):
        for sd in (-1, 1):
            _p(C, f"d_lamp{sd}{k}", bm_cyl(0.1, 7.0, 10), mat("lamppost", 0x2A3160, 0.5), (sd * 120, -20 + k * 18, 3.5), ol=0.02)
            _p(C, f"d_lampb{sd}{k}", bm_sphere(0.4, 14, 8), mat("lampbulb", 0xFFE7A0, 0.2, emit=4.0), (sd * 120, -20 + k * 18, 7.1))
    # town skyline + fence behind the last stop (so a camera looking back never sees an empty void)
    R = random.Random(11)
    cols = [0xC97B84, 0x8E7CC3, 0xF2B880, 0x7FB7BE, 0xB08BBB, 0xE8C9A8]
    # the entry road (x 4, width 24) comes in through a gap in the fence and the town
    _p(C, "d_road", bm_box(300, 160, 0.2), mat("asphalt", 0x464A73, 0.9), (4, -118, -0.1))
    for sd, (x0, x1) in enumerate(((-130, -8), (16, 130))):
        _p(C, f"d_fence{sd}", bm_box(x1 - x0, 0.3, 1.4), mat("dfence", 0x2A3160, 0.6), ((x0 + x1) / 2, -39, 0.7), bev=0.05, ol=0.03)
    for i in range(30):
        x = -140 + i * 9.5 + R.uniform(-2, 2); w = R.uniform(7, 12); h = R.uniform(10, 34)
        if abs(x - 4) < 12 + w / 2:
            continue
        _p(C, f"d_town{i}", bm_box(w, w, h), window_shader(f"dtown{i}", cols[i % len(cols)]), (x, -50 - R.uniform(0, 14), h / 2), bev=0.25, ol=0.08)
    for i in range(14):
        x = R.uniform(-120, 120)
        if abs(x - 4) < 14:
            continue
        _p(C, f"d_ttrunk{i}", bm_cyl(0.2, 2.6, 10), mat("trunk", 0x7A5A44, 0.8), (x, -42.5, 1.3), ol=0.02)
        _p(C, f"d_tcrown{i}", bm_sphere(R.uniform(1.6, 2.3), 18, 10), mat("leaf", 0x3FA37A, 0.8), (x, -42.5, 3.6), ol=0.05)
    return C

# ------------------------------------------------------------------ NEWSROOM
def build_news():
    C = _coll("News")
    _p(C, "n_floor", bm_box(14, 10, 0.1), mat("nfloor", 0x1E2140, 0.5), (0, 0, -0.05))
    _p(C, "n_back", bm_box(14, 0.2, 5), mat("nback", 0x2A3160, 0.6), (0, 3.0, 2.5))
    _p(C, "n_screen", bm_box(6.4, 0.08, 3.4), mat("nscreen", 0x3E7FD6, 0.3, emit=1.2), (0, 2.85, 2.4), bev=0.05, ol=0.03)
    _text(C, "n_brk", "BREAKING NEWS", 0.62, mat("white", 0xFFFFFF, 0.3, emit=2.0), (0, 2.78, 3.4))
    _text(C, "n_brk2", "BUSES. EVERYWHERE.", 0.42, mat("signnum", 0xFFB84D, 0.4, emit=4.0), (0, 2.78, 2.6))
    _p(C, "n_desk", bm_box(3.6, 1.0, 1.0), mat("ndesk", 0xE8475F, 0.5), (0, 0.3, 0.5), bev=0.08, ol=0.03)
    _p(C, "n_desktop", bm_box(3.8, 1.2, 0.08), mat("ktop", 0xF4F1EA, 0.4), (0, 0.3, 1.02), bev=0.03, ol=0.01)
    _p(C, "n_ticker", bm_box(14, 0.06, 0.5), mat("ticker", 0xFFC93C, 0.5, emit=0.8), (0, 2.82, 0.55))
    _text(C, "n_tick", "4,000 BUSES FOLLOW ONE KID  ·  CITY TRAFFIC CHIEF ON THE WAY  ·  ", 0.26, mat("ink", INK, 0.35), (-6.8, 2.75, 0.55), align="LEFT")
    return C

# ------------------------------------------------------------------ PROPS
def build_props():
    C = _coll("Props")
    # ticket with a star (stars as separate objects: star1, star2)
    t = _p(C, "pr_ticket", bm_box(0.9, 0.42, 0.01), mat("ticket", 0xFFF1C9, 0.7), (0, 0, 0), bev=0.02, ol=0.006)
    _text(C, "pr_ticket_t", "BUS 42  ·  ADMIT ONE", 0.06, mat("ink", INK, 0.35), (0.0, 0.1, 0.012), rot=(0, 0, 0), extrude=0.0)
    for nm, x in (("pr_star1", -0.2), ("pr_star2", 0.2)):
        st = star_mesh(0.07, 0.03, 0.012)
        o = new_mesh_obj(nm, st, mat("starhole", 0x1E2140, 0.5), C, smooth=False); o.location = (x, -0.06, 0.004)
    # puncher
    _p(C, "pr_punch", bm_box(0.18, 0.5, 0.12), mat("punch", 0x8E95B5, 0.3, spec=0.8), (1.5, 0, 0.1), bev=0.04, ol=0.008)
    # whistle
    w = _p(C, "pr_whistle", bm_cyl(0.06, 0.12, 24), mat("whistle", 0xC9CFDD, 0.15, spec=0.9), (3, 0, 0), (0, math.radians(90), 0), ol=0.006)
    _p(C, "pr_whistle_m", bm_box(0.12, 0.05, 0.035), mat("whistle", 0xC9CFDD, 0.15, spec=0.9), (3.11, 0, 0.03), ol=0.004)
    # elephant (soft, friendly)
    build_elephant(C, (6, 0, 0))
    # cat (tease)
    build_cat(C, (10, 0, 0))
    return C

def star_mesh(r_out, r_in, depth):
    bm = bmesh.new(); vs = []
    for k in range(10):
        a = math.pi / 2 + k * math.pi / 5; rr = r_out if k % 2 == 0 else r_in
        vs.append(bm.verts.new((rr * math.cos(a), rr * math.sin(a), 0)))
    f = bm.faces.new(vs)
    ext = bmesh.ops.extrude_face_region(bm, geom=[f])
    bmesh.ops.translate(bm, vec=(0, 0, depth), verts=[e for e in ext["geom"] if isinstance(e, bmesh.types.BMVert)])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm

def build_elephant(C, at):
    g = mat("eleph", 0xA9AFC9, 0.7); gd = mat("elephd", 0x8E95B5, 0.7)
    root = bpy.data.objects.new("pr_elephant", None); link(root, C); root.location = at
    def part(nm, bm, m, loc, rot=(0, 0, 0), ol=0.04):
        o = new_mesh_obj(nm, bm, m, C); o.parent = root; o.location = loc; o.rotation_euler = rot; subsurf(o, 1); add_outline(o, ol); return o
    part("el_body", bm_sphere(1, 24, 12, (1.3, 2.0, 1.25)), g, (0, 0, 2.1))
    part("el_head", bm_sphere(1, 24, 12, (0.95, 0.9, 0.9)), g, (0, -1.9, 2.7))
    for sd in (-1, 1):
        part(f"el_ear{sd}", bm_sphere(1, 20, 10, (0.12, 0.8, 0.9)), gd, (sd * 0.95, -1.6, 2.9), (0, 0, sd * 0.5))
        part(f"el_eye{sd}", bm_sphere(0.09, 10, 6), mat("ink", INK, 0.35), (sd * 0.38, -2.75, 3.0), ol=0.0)
        for fy in (-1.1, 1.1):
            part(f"el_leg{sd}{fy}", bm_capsule(0.38, 0.36, 1.3), g, (sd * 0.7, fy, 1.4))
    tr = tube_curve("el_trunk", [(0, -2.6, 2.5), (0, -3.1, 1.9), (0, -3.15, 1.2), (0, -3.4, 0.9)], 0.2, g, C, root)
    part("el_tail", bm_capsule(0.06, 0.04, 0.6), gd, (0, 2.0, 2.4), (0.4, 0, 0), ol=0.0)
    return root

def build_cat(C, at):
    o = mat("catfur", 0xF2A65A, 0.8); w = mat("white", 0xFFFFFF, 0.3)
    root = bpy.data.objects.new("pr_cat", None); link(root, C); root.location = at
    def part(nm, bm, m, loc, rot=(0, 0, 0), ol=0.01):
        ob = new_mesh_obj(nm, bm, m, C); ob.parent = root; ob.location = loc; ob.rotation_euler = rot; subsurf(ob, 1); add_outline(ob, ol); return ob
    part("cat_body", bm_sphere(1, 20, 10, (0.16, 0.28, 0.16)), o, (0, 0.05, 0.2))
    part("cat_head", bm_sphere(0.15, 20, 10), o, (0, -0.25, 0.36))
    for sd in (-1, 1):
        cone = bmesh.new(); bmesh.ops.create_cone(cone, cap_ends=True, segments=8, radius1=0.05, radius2=0.0, depth=0.09)
        part(f"cat_ear{sd}", cone, o, (sd * 0.08, -0.25, 0.52), (0, sd * 0.3, 0))
        part(f"cat_eye{sd}", bm_sphere(0.022, 10, 6), mat("ink", INK, 0.35), (sd * 0.05, -0.39, 0.38), ol=0.0)
    tube_curve("cat_tail", [(0, 0.3, 0.22), (0, 0.42, 0.4), (0.05, 0.38, 0.58)], 0.03, o, C, root)
    return root
