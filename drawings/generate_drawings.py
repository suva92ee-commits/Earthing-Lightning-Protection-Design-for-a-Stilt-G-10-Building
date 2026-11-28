"""Generate the AutoCAD (DXF) drawing set + PNG previews for the Stilt + G+10 earthing / LPS design.

Usage:  python drawings/generate_drawings.py
Output: drawings/dxf/*.dxf  and  drawings/png/*.png

All dimensions come from src/lps_design/config.py so drawings and calculations always agree.
"""
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))

from ezdxf.enums import TextEntityAlignment as TA  # noqa: E402
from dxf_utils import Sheet, clip_segment_outside_rects, new_doc  # noqa: E402
from lps_design.config import BUILDING as B, EARTHING as E  # noqa: E402

K = 1000.0                       # m -> mm
L, W = B.length_m, B.width_m
HR = B.roof_level_m              # roof slab level  (+36.0)
HP = B.height_m                  # top of parapet   (+37.0)
SPHERE_R = 20.0                  # LPL I rolling-sphere radius (m)
RING_LEVELS = (9.0, 18.0, 27.0)  # intermediate horizontal bonding rings (m)

# 8 down conductors = 4 corners + 4 mid-points (natural: column reinforcement)
DCS = [(0, 0), (L / 2, 0), (L, 0), (L, W / 2), (L, W), (L / 2, W), (0, W), (0, W / 2)]
N_AIR_RODS = 20                  # 8 parapet + 4 LMR + 4 stair head room + 4 OHT (also used by run_design.py)


def P(x, y):
    return (x * K, y * K)


def outward(pt, d):
    """Point d metres outside the building outline, away from the nearest edge(s)."""
    x, y = pt
    dx = -d if x == 0 else (d if x == L else 0)
    dy = -d if y == 0 else (d if y == W else 0)
    return (x + dx, y + dy)


def pit_positions(n=None):
    """n pits evenly spaced on a rectangle pit_line_offset_m outside the building (counter-clockwise from SW)."""
    n = n or E.n_pits
    o = E.pit_line_offset_m
    x0, y0, x1, y1 = -o, -o, L + o, W + o
    w, h = x1 - x0, y1 - y0
    per = 2 * (w + h)
    pts = []
    for i in range(n):
        s = (i + 0.5) * per / n
        if s < w:
            pts.append((x0 + s, y0))
        elif s < w + h:
            pts.append((x1, y0 + s - w))
        elif s < 2 * w + h:
            pts.append((x1 - (s - w - h), y1))
        else:
            pts.append((x0, y1 - (s - 2 * w - h)))
    return pts, per / n


def pit_labels(n):
    """E1..E8 = electrical pits (south-west half, next to the LT room); L1..L8 = lightning pits."""
    half = n // 2
    e_idx = list(range(n - half // 2, n)) + list(range(0, half - half // 2))
    labels = [None] * n
    for k, i in enumerate(e_idx, 1):
        labels[i] = f"E{k}"
    k = 1
    for i in range(n):
        if labels[i] is None:
            labels[i] = f"L{k}"
            k += 1
    return labels


# ============================================================================
# DWG-01  Typical floor plan
# ============================================================================
def dwg_floor_plan():
    doc = new_doc(); s = Sheet(doc, th=250)
    t = 0.115
    s.rect(P(-t, -t), P(L + t, W + t), "A-WALL"); s.rect(P(t, t), P(L - t, W - t), "A-WALL")
    left_rooms = [("LIVING / DINING", 0, 0, 8, 6.5), ("KITCHEN", 0, 6.5, 3.5, 10.5), ("TOILET", 3.5, 6.5, 5.5, 10.5),
                  ("STUDY", 5.5, 6.5, 8, 10.5), ("BED 1", 0, 10.5, 4.5, 15), ("BED 2", 4.5, 10.5, 8, 15)]
    for name, x0, y0, x1, y1 in left_rooms:
        for (a, b) in ((x0, x1), (L - x1, L - x0)):          # right flat is a mirror of the left flat
            s.rect(P(a, y0), P(b, y1), "A-ROOM")
            s.text(name, P((a + b) / 2, (y0 + y1) / 2), h=200, layer="A-ANNO")
    # core: stair + lift + lobby + duct
    s.rect(P(8, 0), P(12, W), "A-WALL")
    s.rect(P(8, 0), P(12, 6), "A-ROOM")
    for i in range(1, 13):
        s.line(P(8.1, i * 0.45), P(11.9, i * 0.45), "A-ROOM")
    s.text("STAIR", P(10, 3), 200, "A-ANNO")
    s.rect(P(10, 10), P(12, 12.2), "A-ROOM"); s.line(P(10, 10), P(12, 12.2), "A-ROOM"); s.line(P(12, 10), P(10, 12.2), "A-ROOM")
    s.text("LIFT", P(11, 11.1), 170, "A-ANNO")
    s.text("LOBBY", P(10, 8.2), 170, "A-ANNO")
    s.rect(P(8.2, 12.6), P(9.8, 14.8), "A-ROOM"); s.text("DUCT", P(9, 13.7), 170, "A-ANNO")
    # columns
    cs = 0.45
    for gx in B.grid_x_m:
        for gy in B.grid_y_m:
            pts = [P(gx - cs / 2, gy - cs / 2), P(gx + cs / 2, gy - cs / 2), P(gx + cs / 2, gy + cs / 2), P(gx - cs / 2, gy + cs / 2)]
            s.rect(pts[0], pts[2], "A-COLS")
            hh = s.msp.add_hatch(color=0, dxfattribs={"layer": "A-COLS"}); hh.set_solid_fill()
            hh.paths.add_polyline_path(pts, is_closed=True)
    # down-conductor columns
    for i, d in enumerate(DCS, 1):
        s.circle(P(*d), 0.75 * K, "E-LPS-DOWN")
        s.line(P(*d), P(*outward(d, 1.5)), "E-LPS-DOWN")
        s.tag(P(*outward(d, 2.3)), f"DC{i}")
    # grids
    for gx, lab in zip(B.grid_x_m, "ABCDE"):
        s.line(P(gx, -4.2), P(gx, W + 4.2), "A-GRID")
        s.grid_bubble(P(gx, -5.4), lab); s.grid_bubble(P(gx, W + 5.4), lab)
    for gy, lab in zip(B.grid_y_m, "123"):
        s.line(P(-4.2, gy), P(L + 4.2, gy), "A-GRID")
        s.grid_bubble(P(-5.4, gy), lab); s.grid_bubble(P(L + 5.4, gy), lab)
    for a, b in zip(B.grid_x_m[:-1], B.grid_x_m[1:]):
        s.dim_h(a * K, b * K, -7.6 * K, f"{int((b - a) * K)}", ext_from=-6.9 * K)
    s.dim_h(0, L * K, -9.6 * K, f"{int(L * K)}", ext_from=-6.9 * K)
    for a, b in zip(B.grid_y_m[:-1], B.grid_y_m[1:]):
        s.dim_v(a * K, b * K, (L + 7.6) * K, f"{int((b - a) * K)}", ext_from=(L + 6.9) * K)
    s.dim_v(0, W * K, (L + 9.6) * K, f"{int(W * K)}", ext_from=(L + 6.9) * K)
    # legend
    lx, ly = -3.5 * K, (W + 8.6) * K
    s.circle((lx, ly), 0.75 * K, "E-LPS-DOWN"); s.dot((lx, ly), 0.2 * K, "A-COLS")
    s.text("RC column whose reinforcement is the natural DOWN CONDUCTOR (DC1-DC8) - see DWG-02 / DWG-03",
           (lx + 1.2 * K, ly), 230, align=TA.MIDDLE_LEFT)
    s.frame((-8 * K, -11.5 * K, (L + 12) * K, (W + 11.5) * K),
            "Typical floor plan (1st - 10th floor) - down-conductor columns", "DWG-01", "1:100 (A1)",
            notes=["Floor layout is schematic; only the column grid and DC positions are design-relevant.",
                   "DC columns: min. 2 nos 16 mm dia bars continuous over full height (welded / lapped, tested <= 0.2 ohm).",
                   "Stilt floor: see DWG-04 for LT room / MEBB position."])
    return doc


# ============================================================================
# DWG-02  Roof plan - air termination (LPL I)
# ============================================================================
def dwg_roof_plan():
    doc = new_doc(); s = Sheet(doc, th=250)
    t = 0.115
    s.rect(P(-t, -t), P(L + t, W + t), "A-WALL"); s.rect(P(t, t), P(L - t, W - t), "A-WALL")
    blocks = {"LMR": (9.5, 9.5, 14.5, 14.5), "SH": (8.0, 1.0, 12.0, 6.0)}      # raised blocks (+3.0 m)
    tanks = {"OHT-1": (15, 1.5, 18, 4.5), "OHT-2": (15, 6.5, 18, 9.5)}
    inset = 0.25
    segs = [((inset, inset), (L - inset, inset)), ((L - inset, inset), (L - inset, W - inset)),
            ((L - inset, W - inset), (inset, W - inset)), ((inset, W - inset), (inset, inset))]
    segs += [((x, inset), (x, W - inset)) for x in (5, 10, 15)]
    segs += [((inset, y), (L - inset, y)) for y in (5, 10)]
    for a, b in segs:                      # mesh runs around the raised blocks
        for c, d in clip_segment_outside_rects(a, b, list(blocks.values())):
            s.line(P(*c), P(*d), "E-LPS-AIR")
    rods = list(DCS)
    for name, (x0, y0, x1, y1) in blocks.items():
        s.rect(P(x0, y0), P(x1, y1), "A-WALL")
        s.rect(P(x0 + .2, y0 + .2), P(x1 - .2, y1 - .2), "E-LPS-AIR")
        s.text(f"{name} (+3.0)", P((x0 + x1) / 2, (y0 + y1) / 2), 230, "A-ANNO")
        rods += [(x0 + .2, y0 + .2), (x1 - .2, y0 + .2), (x1 - .2, y1 - .2), (x0 + .2, y1 - .2)]
    for name, (x0, y0, x1, y1) in tanks.items():
        s.rect(P(x0, y0), P(x1, y1), "A-WALL")
        s.line(P(x0, y0), P(x1, y1), "A-ROOM"); s.line(P(x0, y1), P(x1, y0), "A-ROOM")
        s.text(name, P((x0 + x1) / 2, y1 + 0.55), 200, "A-ANNO")
        rods += [(x0, y0), (x1, y1)]
        s.line(P(x0, y0), P(x0 - .3, y0), "E-BOND")
    assert len(rods) == N_AIR_RODS
    for r in rods:
        s.circle(P(*r), 130, "E-LPS-AIR"); s.dot(P(*r), 110, "E-LPS-AIR")
    for i, d in enumerate(DCS, 1):
        s.line(P(*d), P(*outward(d, 1.5)), "E-LPS-DOWN")
        s.tag(P(*outward(d, 2.3)), f"DC{i}")
    for a, b in zip((0, 5, 10, 15), (5, 10, 15, 20)):
        s.dim_h(a * K, b * K, -4.6 * K, "5000", ext_from=-3.2 * K)
    s.dim_h(0, L * K, -6.4 * K, f"{int(L * K)}", ext_from=-3.2 * K)
    for a, b in zip((0, 5, 10), (5, 10, 15)):
        s.dim_v(a * K, b * K, (L + 4.6) * K, "5000", ext_from=(L + 3.2) * K)
    s.dim_v(0, W * K, (L + 6.4) * K, f"{int(W * K)}", ext_from=(L + 3.2) * K)
    s.leader(P(2.5, 5), P(-3.0, 7.5), "MESH CONDUCTOR", align=TA.MIDDLE_RIGHT)
    s.leader(P(18, 8.0), P(L + 8.0, 11.0), "METAL TANK / RAILING BONDED", align=TA.MIDDLE_LEFT)
    s.leader(P(14.3, 14.3), P(L + 8.0, 13.6), "AIR TERMINAL ROD 16 dia x 1 m", align=TA.MIDDLE_LEFT)
    lx, ly = -3.0 * K, (W + 8.0) * K
    s.line((lx, ly), (lx + 1.6 * K, ly), "E-LPS-AIR")
    s.text("25x3 GI tape air-termination mesh / perimeter ring", (lx + 2.0 * K, ly), 220, align=TA.MIDDLE_LEFT)
    s.dot((lx + .8 * K, ly - 1.2 * K), 110, "E-LPS-AIR")
    s.text(f"Air terminal rod 16 mm dia x 1.0 m ({N_AIR_RODS} nos)", (lx + 2.0 * K, ly - 1.2 * K), 220, align=TA.MIDDLE_LEFT)
    s.tag((lx + .8 * K, ly - 2.7 * K), "DC")
    s.text("Down conductor (natural - column rebar), 8 nos", (lx + 2.0 * K, ly - 2.7 * K), 220, align=TA.MIDDLE_LEFT)
    s.frame((-8 * K, -9 * K, (L + 13) * K, (W + 10) * K), "Roof plan - air termination layout (LPL I)", "DWG-02", "1:100 (A1)",
            notes=["Mesh size 5 m x 5 m (IEC 62305-3, LPL I). Mesh runs around raised blocks and bonds to each block's ring.",
                   "Rods on all parapet corners / mid-points, lift machine room, stair head room and OHT. All roof metalwork bonded.",
                   "Down conductors: 8 nos, max. spacing 10 m (LPL I)."])
    return doc


# ============================================================================
# DWG-03  Front elevation - down conductors, rings, rolling sphere
# ============================================================================
def dwg_elevation():
    doc = new_doc(); s = Sheet(doc, th=500)
    s.line(P(-26, 0), P(40, 0), "A-WALL")
    s.hatch_poly([P(-26, -4.6), P(40, -4.6), P(40, 0), P(-26, 0)], "ANSI31", scale=400)
    s.rect(P(0, B.stilt_height_m), P(L, HR), "A-WALL")
    s.rect(P(0, HR), P(L, HP), "A-WALL")
    for gx in B.grid_x_m:
        s.rect(P(gx - .225, 0), P(gx + .225, B.stilt_height_m), "A-COLS")
    z = B.stilt_height_m
    while z < HR - 1e-6:
        z += B.typical_floor_height_m
        s.line(P(0, z), P(L, z), "A-ROOM")
    # roof-level structures (front view)
    s.rect(P(9.5, HR), P(14.5, HR + 3), "A-WALL"); s.text("LMR", P(13.2, HR + 1.5), 300, "A-ANNO")
    s.rect(P(8, HR), P(12, HR + 3), "A-WALL"); s.text("SH", P(9.7, HR + 1.5), 300, "A-ANNO")
    s.rect(P(15, HR), P(18, HR + 2.5), "A-WALL"); s.text("OHT", P(16.5, HR + 1.25), 300, "A-ANNO")
    # air termination
    s.line(P(0, HP), P(L, HP), "E-LPS-AIR", lineweight=80)
    for x, y0 in [(0, HP), (10, HP), (L, HP), (8.2, HR + 3), (14.3, HR + 3), (15, HR + 2.5), (18, HR + 2.5)]:
        s.line(P(x, y0), P(x, y0 + 1), "E-LPS-AIR"); s.dot(P(x, y0 + 1), 130, "E-LPS-AIR")
    # down conductors (3 visible on the front face), test links, bonding rings
    for x in (0, L / 2, L):
        s.line(P(x, HP), P(x, -E.ring_depth_m), "E-LPS-DOWN", lineweight=80)
        s.rect(P(x - .25, 1.35), P(x + .25, 1.65), "E-LPS-DOWN")
    s.text("TEST LINK +1.5", P(L / 2 + 0.6, 1.5), 300, "E-LPS-DOWN", TA.MIDDLE_LEFT)
    for lv in RING_LEVELS:
        s.line(P(0, lv), P(L, lv), "E-LPS-HID")
        s.text(f"BONDING RING +{lv:.0f}", P(L / 4, lv + 0.7), 300, "E-LPS-DOWN")
    s.text("ROOF RING / MESH +37", P(L / 4, HP + 1.7), 300, "E-LPS-AIR")
    for i, x in ((1, 0), (2, L / 2), (3, L)):
        s.text(f"DC{i}", P(x + (-1.3 if x == 0 else 1.3), 6), 400, "E-LPS-DOWN")
    # earth ring + pits
    s.line(P(-1, -E.ring_depth_m), P(L + 1, -E.ring_depth_m), "E-EARTH", lineweight=80)
    s.text("RING EARTH 50x8 GI @ -0.8", P(L / 2, -1.6), 300, "E-EARTH")
    pits, _ = pit_positions()
    for (px, py) in [p for p in pits if abs(p[1] + E.pit_line_offset_m) < 1e-6]:
        s.rect(P(px - .15, -0.3), P(px + .15, 0), "E-EARTH")
        s.line(P(px - .025, -.3), P(px - .025, -3.3), "E-EARTH"); s.line(P(px + .025, -.3), P(px + .025, -3.3), "E-EARTH")
        s.line(P(px - .025, -3.3), P(px, -3.45), "E-EARTH"); s.line(P(px + .025, -3.3), P(px, -3.45), "E-EARTH")
    s.text("EARTH PIT (typ.) 50 dia x 3 m GI - DWG-04/05", P(L + 3.0, -2.3), 300, "E-EARTH", TA.MIDDLE_LEFT)
    # rolling sphere R = 20 m: over the roof, and against the walls (ground contact -> wall contact at +20 m)
    tip = HP + 1
    ang = math.degrees(math.asin((L / 2) / SPHERE_R))
    s.arc(P(L / 2, tip + math.sqrt(SPHERE_R ** 2 - (L / 2) ** 2)), SPHERE_R * K, 270 - ang, 270 + ang, "E-LPS-SPHERE")
    s.arc(P(-SPHERE_R, SPHERE_R), SPHERE_R * K, 270, 360, "E-LPS-SPHERE")
    s.arc(P(L + SPHERE_R, SPHERE_R), SPHERE_R * K, 180, 270, "E-LPS-SPHERE")
    s.text("ROLLING SPHERE R = 20 m", P(-12.5, 6), 350, "E-LPS-SPHERE")
    s.text("ROLLING SPHERE R = 20 m", P(L + 12.5, 6), 350, "E-LPS-SPHERE")
    s.text("sphere rests on rods / mesh: roof protected", P(L / 2, HP + 3.6), 300, "E-LPS-SPHERE")
    # side-flash zone (walls above +20 m)
    s.line(P(L + 2.2, SPHERE_R), P(L + 2.2, HP), "E-BOND", lineweight=80)
    s.line(P(L + 1.8, SPHERE_R), P(L + 2.6, SPHERE_R), "E-BOND"); s.line(P(L + 1.8, HP), P(L + 2.6, HP), "E-BOND")
    s.text("SIDE-FLASH ZONE (above +20.0 m)", P(L + 3.6, (SPHERE_R + HP) / 2), 300, "E-BOND", rot=90)
    # level markers
    for lv, lab in [(0, "+0.000 GL"), (3, "+3.000"), (HR, "+36.000"), (HP, "+37.000"), (HP + 3, "+39.000")]:
        s.line(P(-3.0, lv), P(-1.0, lv), "E-DIM"); s.text(lab, P(-3.3, lv + 0.7), 300, "E-DIM", TA.MIDDLE_RIGHT)
    for gx, lab in zip(B.grid_x_m, "ABCDE"):
        s.grid_bubble(P(gx, -6.4), lab)
    s.dim_h(0, L * K, -8.4 * K, f"{int(L * K)}", ext_from=-7.5 * K)
    s.dim_v(0, HP * K, (L + 10) * K, f"{int(HP * K)} (GL to parapet)", ext_from=(L + 9.3) * K)
    s.frame((-26 * K, -10 * K, (L + 20) * K, (HP + 7) * K), "Front elevation - lightning protection & earthing", "DWG-03", "1:200 (A1)",
            notes=["Down conductors = column reinforcement (natural); test link at +1.5 m on each DC.",
                   "Horizontal bonding rings at +9, +18, +27 m and roof; facade metalwork bonded to nearest ring.",
                   "Sphere R = 20 m touches the wall at +20 m: walls above that level are exposed -> rings + natural facade bonding."])
    return doc


# ============================================================================
# DWG-04  Foundation / stilt-level earthing plan
# ============================================================================
def dwg_earthing_plan():
    doc = new_doc(); s = Sheet(doc, th=250)
    o, ro = E.pit_line_offset_m, E.ring_offset_m
    ring = (-ro, -ro, L + ro, W + ro)
    s.rect(P(0, 0), P(L, W), "A-WALL")
    s.rect(P(-E.raft_extension_m, -E.raft_extension_m), P(L + E.raft_extension_m, W + E.raft_extension_m), "E-EARTH-HID")
    for gx in B.grid_x_m:
        for gy in B.grid_y_m:
            s.rect(P(gx - .225, gy - .225), P(gx + .225, gy + .225), "A-COLS")
    s.rect(P(ring[0], ring[1]), P(ring[2], ring[3]), "E-EARTH", lineweight=90)
    s.rect(P(-o, -o), P(L + o, W + o), "A-GRID")
    # LT room + MEBB
    s.rect(P(1, 1), P(6.5, 5.5), "A-ROOM"); s.text("LT / METER ROOM", P(3.75, 4.6), 200, "A-ANNO")
    s.rect(P(1.5, 2.2), P(3.3, 2.7), "E-EARTH", lineweight=90); s.text("MEBB", P(2.4, 2.45), 160, "E-EARTH")
    s.line(P(1.5, 2.45), P(ring[0], 2.45), "E-EARTH", lineweight=70)
    s.text("50x8 GI", P(-0.55, 3.5), 150, "E-EARTH", rot=90)
    # down conductors -> ring
    for i, d in enumerate(DCS, 1):
        nx = ring[0] if d[0] == 0 else (ring[2] if d[0] == L else d[0])
        ny = ring[1] if d[1] == 0 else (ring[3] if d[1] == W else d[1])
        s.line(P(*d), P(nx, ny), "E-LPS-DOWN", lineweight=70)
        s.circle(P(*d), 0.55 * K, "E-LPS-DOWN")
        ix = 2.0 if d[0] == 0 else (-2.0 if d[0] == L else 0)
        iy = 2.0 if d[1] == 0 else (-2.0 if d[1] == W else 0)
        if d[0] in (0, L) and d[1] in (0, W):
            ix, iy = (1.7 if d[0] == 0 else -1.7), (1.7 if d[1] == 0 else -1.7)
        s.tag(P(d[0] + ix, d[1] + iy), f"DC{i}")
    # earth pits
    n = E.n_pits
    pits, spacing = pit_positions(n)
    for (px, py), lab in zip(pits, pit_labels(n)):
        nx = min(max(px, ring[0]), ring[2]); ny = min(max(py, ring[1]), ring[3])
        s.line(P(px, py), P(nx, ny), "E-EARTH", lineweight=50)
        s.circle(P(px, py), 0.32 * K, "E-EARTH")
        s.line(P(px - .32, py), P(px + .32, py), "E-EARTH"); s.line(P(px, py - .32), P(px, py + .32), "E-EARTH")
        ox = -1.2 if px < 0 else (1.2 if px > L else 0)
        oy = -1.0 if py < 0 else (1.0 if py > W else 0)
        s.text(lab, P(px + ox, py + oy) if (ox or oy) else P(px, py + 1), 230, "E-EARTH")
    # dimensions
    s.dim_h(ring[0] * K, ring[2] * K, -9.0 * K, f"{int((L + 2 * ro) * K)} (RING)", ext_from=-7.0 * K)
    s.dim_v(ring[1] * K, ring[3] * K, (L + 7.0) * K, f"{int((W + 2 * ro) * K)} (RING)", ext_from=(L + 6.0) * K)
    s.dim_h(pits[0][0] * K, pits[1][0] * K, -6.4 * K, f"{int(spacing * K)} (>= 6000)", ext_from=-3.9 * K)
    # leaders + schedule on the right
    rx = L + 9.0
    s.leader(P(L + ro, 10), P(rx, 10.5), "RING EARTH ELECTRODE 50x8 GI @ -0.8 m", align=TA.MIDDLE_LEFT)
    s.leader(P(L + o, 7.5), P(rx, 7.0), "PIT LINE (3.5 m from building)", align=TA.MIDDLE_LEFT)
    s.leader(P(L + 0.5, 3.5), P(rx, 3.5), "RAFT REBAR (bonded to ring at DC1-DC8)", align=TA.MIDDLE_LEFT)
    rows = ["EARTH PIT SCHEDULE (GI pipe 50 dia x 3 m)", "", "E1, E2   Transformer neutral", "E3, E4   DG set neutral + body",
            "E5, E6   LT panel / PE bus", "E7       UPS / IT clean earth", "E8       Lift, fire pumps, misc.",
            "L1-L8    Lightning (LPS) group", "", "All pits + ring + raft bonded at MEBB", "(integrated earthing system)",
            "Pit spacing >= 2 x pipe length = 6 m", "Backfill: bentonite / GEM, watering pipe", "Test chamber 300x300 each pit"]
    s.mtext_lines(rows, P(rx, W + 4.0), 220)
    s.frame((-9 * K, -11 * K, (L + 24) * K, (W + 6) * K), "Stilt-level / foundation earthing plan", "DWG-04", "1:100 (A1)",
            notes=["Integrated earthing: ring electrode, raft reinforcement and 16 earth pits bonded to the MEBB.",
                   "Target: combined <= 1 ohm (electrical), <= 10 ohm (lightning). Verify by fall-of-potential test.",
                   "Pit locations are indicative - adjust to site boundary / utilities; keep >= 6 m between pits."])
    return doc


# ============================================================================
# DWG-05  Details: earth pit, test link, column rebar
# ============================================================================
def dwg_details():
    doc = new_doc(); s = Sheet(doc, th=55)
    h = 55
    # ---------- Detail A: earth pit section (1:20) ----------
    ox = 0
    s.line((ox - 900, 0), (ox + 900, 0), "A-WALL", lineweight=60)
    s.hatch_poly([(ox - 900, -3700), (ox + 900, -3700), (ox + 900, 0), (ox - 900, 0)], "ANSI31", scale=25)
    s.rect((ox - 150, -3500), (ox + 150, -450), "A-ROOM")
    s.hatch_poly([(ox - 150, -3500), (ox + 150, -3500), (ox + 150, -450), (ox - 150, -450)], "DOTS", scale=15)
    s.rect((ox - 225, -450), (ox + 225, 0), "A-WALL")
    s.rect((ox - 150, -450), (ox + 150, -50), "A-WALL")
    s.rect((ox - 200, -50), (ox + 200, 0), "A-WALL", lineweight=60)
    s.line((ox - 25, -300), (ox - 25, -3300), "E-EARTH", lineweight=80); s.line((ox + 25, -300), (ox + 25, -3300), "E-EARTH", lineweight=80)
    s.line((ox - 25, -3300), (ox, -3350), "E-EARTH"); s.line((ox + 25, -3300), (ox, -3350), "E-EARTH")
    for yy in range(-1300, -3300, 150):
        s.circle((ox - 25, yy), 8, "E-EARTH"); s.circle((ox + 25, yy), 8, "E-EARTH")
    s.poly([(ox - 70, -230), (ox - 25, -300), (ox + 25, -300), (ox + 70, -230)], "E-EARTH")
    s.line((ox + 50, -230), (ox + 50, -60), "E-EARTH"); s.line((ox + 70, -230), (ox + 70, -60), "E-EARTH")
    s.rect((ox + 25, -380), (ox + 900, -355), "E-EARTH", lineweight=60)
    s.leader((ox + 150, -50), (ox + 1000, 330), "RCC / CI COVER 400x400, FLUSH WITH GL", align=TA.MIDDLE_LEFT)
    s.leader((ox + 70, -150), (ox + 1000, 160), "20 dia GI WATERING PIPE + FUNNEL WITH MESH", align=TA.MIDDLE_LEFT)
    s.leader((ox + 450, -368), (ox + 1000, -300), "25x6 GI STRIP TO RING EARTH (WELDED, BITUMEN COATED)", align=TA.MIDDLE_LEFT)
    s.leader((ox + 225, -250), (ox + 1000, -520), "CHAMBER 300x300 CLEAR, 75 WALL", align=TA.MIDDLE_LEFT)
    s.leader((ox + 25, -1800), (ox + 1000, -1500), "GI PIPE 50 dia x 3000 LONG, LOWER 2 m PERFORATED", align=TA.MIDDLE_LEFT)
    s.leader((ox + 120, -2600), (ox + 1000, -2400), "BACKFILL: BENTONITE / GEM (OR CHARCOAL + SALT)", align=TA.MIDDLE_LEFT)
    s.leader((ox - 600, -2900), (ox - 880, -3150), "NATIVE SOIL", align=TA.MIDDLE_LEFT)
    s.dim_v(-300, -3300, ox - 950, "3000", ext_from=ox - 260)
    s.dim_h(ox - 150, ox + 150, -3850, "300 dia BORE", ext_from=-3500)
    s.text("DETAIL A - EARTH PIT (SECTION)  1:20", (ox + 1000, -4300), 85, "E-TEXT")

    # ---------- Detail A1: pit plan (drawn at 1:10) ----------
    px, py, m = 5600, -1200, 2
    s.rect((px - 225 * m, py - 225 * m), (px + 225 * m, py + 225 * m), "A-WALL")
    s.rect((px - 150 * m, py - 150 * m), (px + 150 * m, py + 150 * m), "A-WALL")
    s.rect((px - 200 * m, py - 200 * m), (px + 200 * m, py + 200 * m), "A-ROOM")
    s.circle((px, py), 25 * m, "E-EARTH"); s.circle((px, py), 70 * m, "E-EARTH"); s.circle((px + 60 * m, py + 60 * m), 10 * m, "E-EARTH")
    s.line((px + 25 * m, py - 5 * m), (px + 700 * m, py - 5 * m), "E-EARTH"); s.line((px + 25 * m, py + 20 * m), (px + 700 * m, py + 20 * m), "E-EARTH")
    s.text("25x6 GI STRIP TO RING", (px + 450 * m, py + 90 * m), h, "E-EARTH")
    s.text("DETAIL A1 - PIT PLAN  1:10", (px + 500, py - 680), 85, "E-TEXT")

    # ---------- Detail C: DC column section (drawn at 1:10) ----------
    cx, cy = 5600, 1900
    s.rect((cx - 225 * m, cy - 225 * m), (cx + 225 * m, cy + 225 * m), "A-COLS")
    s.rect((cx - 190 * m, cy - 190 * m), (cx + 190 * m, cy + 190 * m), "A-ROOM")
    bars = [(-165, -165), (0, -165), (165, -165), (165, 0), (165, 165), (0, 165), (-165, 165), (-165, 0)]
    for k, (bx_, by_) in enumerate(bars):
        hot = k in (0, 6)
        c = (cx + bx_ * m, cy + by_ * m)
        s.circle(c, 8 * m, "E-LPS-DOWN" if hot else "A-COLS")
        if hot:
            s.dot(c, 8 * m, "E-LPS-DOWN")
    s.leader((cx - 165 * m, cy - 165 * m), (cx - 1500, cy - 650), "2 nos 16 dia BARS = DOWN CONDUCTOR", align=TA.MIDDLE_LEFT)
    s.leader((cx + 190 * m, cy + 190 * m), (cx + 700, cy + 700), "TIES 8 dia @ 150 c/c", align=TA.MIDDLE_LEFT)
    s.text("CONTINUITY: WELDED / LAPPED >= 200 mm; TEST <= 0.2 ohm", (cx, cy - 820), 50, "E-TEXT")
    s.dim_h(cx - 225 * m, cx + 225 * m, cy + 560, "450", ext_from=cy + 460)
    s.text("DETAIL C - DC COLUMN SECTION  1:10", (cx, cy + 880), 85, "E-TEXT")

    # ---------- Detail B: test link ----------
    bx = 9800
    s.rect((bx - 300, -400), (bx + 300, 2600), "A-COLS")
    s.hatch_poly([(bx - 300, -400), (bx + 300, -400), (bx + 300, 2600), (bx - 300, 2600)], "ANSI31", scale=30)
    s.line((bx - 90, 2600), (bx - 90, 1700), "E-LPS-DOWN", lineweight=80); s.line((bx - 90, 1300), (bx - 90, -400), "E-LPS-DOWN", lineweight=80)
    s.rect((bx - 250, 1250), (bx + 70, 1750), "E-LPS-DOWN")
    s.rect((bx - 150, 1300), (bx - 20, 1700), "E-LPS-DOWN", lineweight=60)
    s.circle((bx - 85, 1380), 18, "E-LPS-DOWN"); s.circle((bx - 85, 1620), 18, "E-LPS-DOWN")
    s.leader((bx + 70, 1500), (bx + 450, 1900), "TEST LINK BOX 150x150, MARKED 'LIGHTNING TEST LINK'", align=TA.MIDDLE_LEFT)
    s.leader((bx - 20, 1380), (bx + 450, 1330), "2 nos M8 SS BOLTS", align=TA.MIDDLE_LEFT)
    s.leader((bx - 90, 2200), (bx + 450, 2400), "25x3 GI TAPE (TO ROOF RING)", align=TA.MIDDLE_LEFT)
    s.leader((bx - 90, 200), (bx + 450, 500), "25x3 GI TAPE TO RING EARTH", align=TA.MIDDLE_LEFT)
    s.line((bx - 700, 0), (bx + 700, 0), "A-WALL", lineweight=60)
    s.text("GL", (bx - 800, 0), h, "E-TEXT"); s.text("+1500", (bx - 820, 1500), h, "E-DIM")
    s.text("DETAIL B - TEST LINK AT +1.5 m  1:20", (bx + 900, -800), 85, "E-TEXT")

    s.frame((-1400, -4900, 13300, 3500), "Details - earth pit, test link, DC column", "DWG-05", "AS NOTED",
            notes=["All joints: welded + bitumen / zinc-rich coating, or bolted with SS hardware and anti-corrosion paste.",
                   "Backfill: use bentonite / GEM; do not use coal or ash. Keep the watering pipe accessible.",
                   "Pipe diameter and length chosen for the soil data in results/design_summary.md."], margin=900)
    return doc


# ============================================================================
# DWG-06  Earthing & bonding schematic
# ============================================================================
def dwg_schematic():
    doc = new_doc(); s = Sheet(doc, th=130)
    cx, cy = 6000, 4500

    def box(x, y, w, h, lines, layer="E-TEXT", size=135):
        s.rect((x - w / 2, y - h / 2), (x + w / 2, y + h / 2), layer)
        n = len(lines)
        for i, t in enumerate(lines):
            s.text(t, (x, y + (n - 1) * 105 - i * 210), size if i == 0 else size - 20, layer)

    s.rect((cx - 1900, cy - 800), (cx + 1900, cy + 800), "E-EARTH", lineweight=90)
    s.text("MAIN EARTH BUS BAR (MEBB)", (cx, cy + 150), 160, "E-EARTH")
    s.text("GI 50x8  |  common equipotential point", (cx, cy - 150), 125, "E-EARTH")
    left = [("TRANSFORMER NEUTRAL", "pits E1, E2 | 50x8 GI"), ("DG SET NEUTRAL + BODY", "pits E3, E4 | 50x8 GI"),
            ("LT PANEL PE BAR", "pits E5, E6 | 50x8 GI"), ("UPS / IT CLEAN EARTH", "pit E7 | 25x6 GI / Cu"),
            ("LIFT MACHINE + RAILS", "pit E8 | 25x6 GI"), ("FIRE PUMP / PRESSURISATION", "25x6 GI")]
    right = [("ROOF AIR-TERMINATION MESH", "25x3 GI, LPL I"), ("DOWN CONDUCTORS DC1-DC8", "column rebar, 2 x 16 dia"),
             ("RING EARTH ELECTRODE", "50x8 GI @ -0.8 m"), ("RAFT FOUNDATION REBAR", "bonded at DC1-DC8"),
             ("LIGHTNING PITS L1-L8", "via ring / strips"), ("METAL TANK, RAILINGS, DUCTS", "25x3 GI equipotential")]
    for i, (a, b) in enumerate(left):
        y = cy + 2500 - i * 1000
        box(cx - 4700, y, 3200, 640, [a, b], size=130)
        s.line((cx - 4700 + 1600, y), (cx - 1900, cy + (2.5 - i) * 260), "E-EARTH")
    for i, (a, b) in enumerate(right):
        y = cy + 2500 - i * 1000
        box(cx + 4700, y, 3200, 640, [a, b], "E-LPS-DOWN", size=130)
        s.line((cx + 4700 - 1600, y), (cx + 1900, cy + (2.5 - i) * 260), "E-LPS-DOWN")
    box(cx, cy - 2300, 3600, 700, ["SURGE PROTECTION (SPD)", "T1+2 @ LT panel | T2 @ floor DBs | T3 sensitive"], "E-BOND", size=130)
    s.line((cx, cy - 1950), (cx, cy - 800), "E-BOND")
    s.text("SPD earth leads: shortest path, <= 0.5 m, 16 mm2 Cu", (cx + 150, cy - 1380), 110, "E-BOND", TA.MIDDLE_LEFT)
    box(cx, cy + 2500, 3600, 700, ["EQUIPOTENTIAL BONDING", "water / gas pipes, AC ducts, cable trays"], "E-BOND", size=130)
    s.line((cx, cy + 2150), (cx, cy + 800), "E-BOND")
    s.text("ELECTRICAL (functional + protective) EARTH", (cx - 4700, cy + 3400), 150, "E-EARTH")
    s.text("LIGHTNING PROTECTION / STRUCTURAL EARTH", (cx + 4700, cy + 3400), 150, "E-LPS-DOWN")
    s.text("Single integrated earthing system: all earths bonded at the MEBB (IS 3043 / IEC 62305-3 / IEC 60364-5-54).",
           (cx, cy - 3500), 125, "E-TEXT")
    s.frame((cx - 7000, cy - 3900, cx + 7000, cy + 3800), "Earthing & bonding schematic", "DWG-06", "NTS",
            notes=["A single integrated system is recommended for a building: it avoids potential differences between earths.",
                   "Each earth conductor has a bolted test link at the MEBB so it can be measured individually."],
            margin=600)
    return doc


DRAWINGS = [
    ("DWG-01_typical_floor_plan", dwg_floor_plan),
    ("DWG-02_roof_plan_air_termination", dwg_roof_plan),
    ("DWG-03_elevation_down_conductors", dwg_elevation),
    ("DWG-04_foundation_earthing_plan", dwg_earthing_plan),
    ("DWG-05_details", dwg_details),
    ("DWG-06_earthing_bonding_schematic", dwg_schematic),
]


def render_png(doc, path, width_in=16, dpi=120):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from ezdxf import bbox
    from ezdxf.addons.drawing import Frontend, RenderContext
    from ezdxf.addons.drawing.config import BackgroundPolicy, ColorPolicy, Configuration
    from ezdxf.addons.drawing.matplotlib import MatplotlibBackend

    ext = bbox.extents(doc.modelspace())
    w = ext.extmax.x - ext.extmin.x
    h = ext.extmax.y - ext.extmin.y
    fig = plt.figure(figsize=(width_in, width_in * h / w))
    ax = fig.add_axes([0, 0, 1, 1])
    cfg = Configuration(background_policy=BackgroundPolicy.CUSTOM, custom_bg_color="#FFFFFF",
                        color_policy=ColorPolicy.COLOR, lineweight_scaling=3.0, min_lineweight=0.6)
    Frontend(RenderContext(doc), MatplotlibBackend(ax), config=cfg).draw_layout(doc.modelspace(), finalize=True)
    fig.set_size_inches(width_in, width_in * h / w)   # finalize=True shrinks the figure; restore a readable size
    fig.savefig(path, dpi=dpi, facecolor="white")
    plt.close(fig)


def main(png=True):
    (HERE / "dxf").mkdir(exist_ok=True)
    (HERE / "png").mkdir(exist_ok=True)
    for name, fn in DRAWINGS:
        doc = fn()
        doc.saveas(HERE / "dxf" / f"{name}.dxf")
        if png:
            render_png(doc, HERE / "png" / f"{name}.png")
        print("written", name)


if __name__ == "__main__":
    main()
