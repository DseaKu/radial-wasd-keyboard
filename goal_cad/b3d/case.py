"""Case and bottom plate of the game pad (left half), build123d version.

Run:  .venv/bin/python case.py
Writes: ../case.stl, ../bottom.stl, case.step, bottom.step
The part positions come from geometry.py (same values as ../body.scad).
"""

import os
import sys
import time
import numpy as np

from build123d import (
    Align,
    Axis,
    Box,
    Cylinder,
    Face,
    Location,
    Plane,
    Polygon,
    Polyline,
    RectangleRounded,
    Rot,
    Solid,
    Vector,
    Wire,
    chamfer,
    export_step,
    export_stl,
    extrude,
    fillet,
    offset,
)

import geometry as g

BIG = 400.0
Z_MAX = 120.0

# ---------------------------------------------------------------- shell parameters
wall_t = 3.0  # wall and top skin thickness (= key plate thickness)
sw_gap = 1.0  # free space between the switch bodies and the inner wall face
col_overlap = 0.3  # nearly-level neighbour columns overlap this much
step_margin = 0.5  # higher column ends this far past its own tile edge
ledge_lift = 0.5  # front/back ledge above the tile edge (column frame)
corner_r = 5.0  # 2D corner radius of the outer outline
inner_corner_r = 8.0  # 2D fillet radius on inner concave corners
top_fillet_r = 2.0  # round top rim edge
bot_ch = 0.8  # bottom outer edge chamfer

# ---------------------------------------------------------------- bottom plate & bosses
bottom_t = 2.0
boss_d = 6.0
boss_h = 5.0
boss_hole = 1.8
screw_d = 2.3
head_d = 4.0  # M2 countersunk

# ---------------------------------------------------------------- stick pod & ramp
pod_m = 5.5  # pod top extends this far beyond the stick plate outline (pad frame)

PINKY_COLS = (0, 1)
MAIN_COLS = (2, 3, 4, 5)


def loc(M):
    """build123d Location of a 4x4 rigid frame matrix."""
    return Location(Plane(origin=tuple(M[:3, 3]), x_dir=tuple(M[:3, 0]), z_dir=tuple(M[:3, 2])))


def about(p, rot):
    """Location that turns by `rot` about point p."""
    p = Vector(*p)
    return Location(p) * rot * Location(-p)


def sw_extent(c, side):
    """world y of the switch bodies (below the plate) at the front (side=-1) or back (+1) of column c."""
    sb = -(g.sw_body + g.sw_pins + 1.5)
    r = 0 if side < 0 else g.LR
    ys = [g.ap(g.key_M(c, r), (sx * 7, side * 7, z))[1] for sx in (-1, 1) for z in (0, sb)]
    return min(ys) if side < 0 else max(ys)


def block_y(cols):
    front = min(sw_extent(c, -1) for c in cols) - sw_gap - wall_t
    back = max(sw_extent(c, 1) for c in cols) + sw_gap + wall_t
    if any(c >= g.mcu_col for c in cols):  # controller + battery against the back wall
        # Add 2.0 mm clearance margin beyond bat_back/mcu_back so filleted corner stays clear
        back = max(back, max(g.mcu_back, g.bat_back) + wall_t + 2.0)
    return front, back


X_LEFT = (
    min(
        g.ap(g.key_M(0, r), (sx * 7, sy * 7, z))[0]
        for r in range(g.nrows)
        for sx in (-1, 1)
        for sy in (-1, 1)
        for z in (0, -(g.sw_body + g.sw_pins + 1.5))
    )
    - sw_gap
    - wall_t
)

X_RIGHT = (
    max(
        g.bat_x + g.bore_d / 2 + g.bat_rail[0] + 1.5,
        max(
            g.ap(g.key_M(g.LC, r), (sx * 7, sy * 7, z))[0]
            for r in range(g.nrows)
            for sx in (-1, 1)
            for sy in (-1, 1)
            for z in (0, -(g.sw_body + g.sw_pins + 1.5))
        )
        + sw_gap,
    )
    + wall_t
)

# Separate front-right pinky wall and back-left main wall X positions so inner walls clear
# both sw(1, 0) (right edge -33.38) and sw(2, 3) (left edge -29.15) with room to spare.
_sw1_right_x = max(
    g.ap(g.key_M(1, 0), (sx * 7, sy * 7, z))[0]
    for sx in (-1, 1)
    for sy in (-1, 1)
    for z in (0, -(g.sw_body + g.sw_pins + 1.5))
)
_sw2_left_x = min(
    g.ap(g.key_M(2, r), (sx * 7, sy * 7, z))[0]
    for r in range(g.nrows)
    for sx in (-1, 1)
    for sy in (-1, 1)
    for z in (0, -(g.sw_body + g.sw_pins + 1.5))
)
X_SPLIT = max(
    g.ap(g.key_M(1, r), (g.mount_w / 2 + step_margin, sy * g.mount_h / 2, 0))[0]
    for r in range(g.nrows)
    for sy in (-1, 1)
)
X_PINKY_R = max(X_SPLIT, _sw1_right_x + 0.5 + wall_t)
X_MAIN_L = min(X_SPLIT, _sw2_left_x - 0.5 - wall_t)


def pad_pt(x, y, z=0.0):
    return g.ap(g.PAD_M, (x, y, z))


def pod_corners(m=pod_m):
    x0, x1 = g.pad_x[0] - m, g.pad_x[1] + m
    y0, y1 = g.pad_y[0] - m, g.pad_y[1] + m
    return [pad_pt(x0, y0), pad_pt(x1, y0), pad_pt(x1, y1), pad_pt(x0, y1)]  # bl br tr tl


def rect_face(x0, y0, x1, y1):
    return Polygon((x0, y0), (x1, y0), (x1, y1), (x0, y1), align=None)


def poly_face(pts2d):
    return Polygon(*[(p[0], p[1]) for p in pts2d], align=None)


def outline_2d():
    """Unified 2D outer footprint of the case, with filleted outer and inner corners."""
    py0, py1 = block_y(PINKY_COLS)
    my0, my1 = block_y(MAIN_COLS)
    pc = pod_corners()
    bl, br, tr, tl = pc
    xa0 = max(X_SPLIT + 2.0, tl[0] - 6.0)
    f1 = rect_face(X_LEFT, py0, X_PINKY_R, py1).face()
    f2 = rect_face(X_MAIN_L, my0, X_RIGHT, my1).face()
    pod_and_ramp = poly_face(
        [
            (bl[0], bl[1]),
            (br[0], br[1]),
            (tr[0], tr[1]),
            (X_RIGHT, tr[1] + 12.0),
            (xa0, my0 + 2.0),
            (tl[0], tl[1]),
        ]
    ).face()
    u = (f1 + f2 + pod_and_ramp).clean()
    faces = u.faces()
    assert len(faces) == 1, f"Expected 1 unified outline face, got {len(faces)}"
    f = faces[0]
    area_before = f.area
    ff = f.fillet_2d(corner_r, f.vertices())
    assert ff.is_valid and ff.area > area_before * 0.9, f"fillet_2d failed or lost area: {ff.area} vs {area_before}"
    return ff


# ---------------------------------------------------------------- column heights & clipping
def col_center_z(c):
    return float(g.ap(g.key_M(c, 1), (0, 0, 0))[2])


def col_clip_mode(c, side):
    """Determine how column c is clipped on side (-1 left, +1 right).
    Compare the facing tile edges at row 1 (accounting for tenting and stagger).
    If c's facing edge is higher than its neighbor's by > 1.0 mm, end c at step_margin past
    its own tile edge so it never overhangs the lower neighbor's keycaps.
    """
    n = c + side
    if n < 0 or n >= g.ncols:
        return "none"
    zc = float(g.ap(g.key_M(c, 1), (side * g.mount_w / 2, 0, 0))[2])
    zn = float(g.ap(g.key_M(n, 1), (-side * g.mount_w / 2, 0, 0))[2])
    if zc - zn > 1.0:
        return "own_edge"
    elif zn - zc > 1.0:
        return "extend_to_neighbor"
    return "bisector"


def column_body(c, offset_down=0.0):
    """Solid under the plate surface of column c (true cylinder + flat ledges),
    clipped so higher columns do not overhang lower neighbors.
    When offset_down > 0, the surface is shifted down by offset_down (for hollowing).
    """
    Rr, Rc = g.R_row, g.R_col
    # Shift along local normal (radially outward from cylinder axis at (0,0,Rr))
    R_eff = Rr + offset_down
    under = Box(BIG, BIG, BIG, align=(Align.CENTER, Align.CENTER, Align.MAX)).moved(Location((0, 0, Rr)))
    under = under - Cylinder(R_eff, BIG, rotation=(0, 90, 0)).moved(Location((0, 0, Rr)))

    # Front / back flat ledges (column frame)
    for side, r in ((-1, 0), (1, g.LR)):
        e = g.ap(
            g.T([0, 0, Rr]) @ g.Rx(g.alpha * (r - g.centerrow)) @ g.T([0, 0, -Rr]),
            (0, side * g.mount_h / 2, 0),
        )
        cap = Box(BIG, BIG / 2, BIG, align=(Align.CENTER, Align.MIN if side > 0 else Align.MAX, Align.MIN))
        under = under - cap.moved(Location((0, 0, e[2] + ledge_lift - offset_down)))

    A = (0, 0, Rc)
    # Right side (+x, toward c+1)
    if c < g.LC:
        mode = col_clip_mode(c, +1)
        if mode == "own_edge":
            # Keep at least 1.0 mm clear of switch body (7.0 mm) on inner step wall
            x_lim = g.mount_w / 2 + step_margin - min(offset_down, 1.5)
            h = Box(BIG, BIG, BIG, align=(Align.MAX, Align.CENTER, Align.CENTER)).moved(Location((x_lim, 0, 0)))
            under = under & h
        elif mode == "bisector":
            h = Box(BIG, BIG, BIG, align=(Align.MAX, Align.CENTER, Align.CENTER)).moved(Location((col_overlap, 0, 0)))
            under = under & h.moved(about(A, Rot(0, -g.beta / 2, 0)))
        elif mode == "extend_to_neighbor":
            # Neighbor (c+1) is higher and stops at its own left edge; extend slightly past bisector
            # so there is no gap beneath the step wall
            h = Box(BIG, BIG, BIG, align=(Align.MAX, Align.CENTER, Align.CENTER)).moved(Location((6.0, 0, 0)))
            under = under & h.moved(about(A, Rot(0, -g.beta / 2, 0)))

    # Left side (-x, toward c-1)
    if c > 0:
        mode = col_clip_mode(c, -1)
        if mode == "own_edge":
            x_lim = -(g.mount_w / 2 + step_margin) + min(offset_down, 1.5)
            h = Box(BIG, BIG, BIG, align=(Align.MIN, Align.CENTER, Align.CENTER)).moved(Location((x_lim, 0, 0)))
            under = under & h
        elif mode == "bisector":
            h = Box(BIG, BIG, BIG, align=(Align.MIN, Align.CENTER, Align.CENTER)).moved(Location((-col_overlap, 0, 0)))
            under = under & h.moved(about(A, Rot(0, g.beta / 2, 0)))
        elif mode == "extend_to_neighbor":
            h = Box(BIG, BIG, BIG, align=(Align.MIN, Align.CENTER, Align.CENTER)).moved(Location((-6.0, 0, 0)))
            under = under & h.moved(about(A, Rot(0, g.beta / 2, 0)))

    body = under.moved(loc(g.col_M(c)))

    # Bound X and Y to its block so a column ledge never overhangs into the stick pod
    cols = PINKY_COLS if c in PINKY_COLS else MAIN_COLS
    y0, y1 = block_y(cols)
    slab_x0 = X_LEFT - 10.0 if c in PINKY_COLS else X_MAIN_L - 5.0
    slab_x1 = X_PINKY_R if c in PINKY_COLS else X_RIGHT
    slab_y0 = y0 - 20.0 if c in PINKY_COLS else y0
    slab_y1 = y1 + 20.0
    slab = Box(slab_x1 - slab_x0, slab_y1 - slab_y0, BIG / 2, align=(Align.MIN, Align.MIN, Align.MIN)).moved(
        Location((slab_x0, slab_y0, -10.0))
    )
    return body & slab


def pod_body(offset_down=0.0):
    """Solid under the stick plane (world-vertical clip around pod footprint)."""
    under = Box(BIG, BIG, BIG, align=(Align.CENTER, Align.CENTER, Align.MAX)).moved(
        loc(g.PAD_M) * Location((0, 0, -offset_down))
    )
    pc = pod_corners(pod_m + 6.0)
    pr = extrude(poly_face(pc).moved(Location((0, 0, -10.0))), BIG / 2)
    return pr & under


def _front_key_top_z(x, ya):
    """Top z of the front ledge of columns 2-5 at world (x, ya)."""
    best = None
    for c in range(2, g.ncols):
        M = g.col_M(c)
        e = g.ap(g.T([0, 0, g.R_row]) @ g.Rx(-g.alpha * g.centerrow) @ g.T([0, 0, -g.R_row]), (0, -g.mount_h / 2, 0))
        o, ex, ey, ez = M[:3, 3], M[:3, 0], M[:3, 1], M[:3, 2]
        h = e[2] + ledge_lift
        A = np.array([ex, ey, [0, 0, -1]]).T
        _, _, z = np.linalg.solve(A, np.array([x, ya, 0]) - o - h * ez)
        if best is None or z < best:
            best = z
    return float(best)


def ramp_body(offset_down=0.0):
    """Ruled ramp from the front ledge of the key well (columns 2-5) up to the back edge of the pod."""
    y0, _ = block_y(MAIN_COLS)
    ya = y0 + 2.0  # inside key block
    tl, tr = pod_corners()[3], pod_corners()[2]
    xa0 = max(X_SPLIT + 2.0, tl[0] - 6.0)
    xa1 = X_RIGHT + 2.0
    dz = -1.0 - offset_down
    # Slightly extend the back of the ramp toward the pod center so it overlaps pod_body cleanly
    bl, br = pod_corners()[0], pod_corners()[1]
    dir_l = np.array(bl) - np.array(tl)
    dir_l = dir_l / np.linalg.norm(dir_l[:2])
    dir_r = np.array(br) - np.array(tr)
    dir_r = dir_r / np.linalg.norm(dir_r[:2])
    tl2 = np.array(tl) + 2.0 * dir_l
    tr2 = np.array(tr) + 2.0 * dir_r

    # Also ensure ramp back Z matches pod plane shifted down by offset_down
    z_bot = -10.0
    back = [
        (float(tl2[0]), float(tl2[1]), z_bot),
        (float(tr2[0]), float(tr2[1]), z_bot),
        (float(tr2[0]), float(tr2[1]), float(tr2[2] + dz)),
        (float(tl2[0]), float(tl2[1]), float(tl2[2] + dz)),
    ]
    front = [
        (xa0, ya, z_bot),
        (xa1, ya, z_bot),
        (xa1, ya, _front_key_top_z(xa1, ya) + dz),
        (xa0, ya, _front_key_top_z(xa0, ya) + dz),
    ]
    w1 = Wire(Polyline(*back, close=True).edges())
    w2 = Wire(Polyline(*front, close=True).edges())
    return Solid.loft([w1, w2], ruled=True)


def top_union(offset_down=0.0):
    """Union of all column surfaces, stick pod, and connecting ramp."""
    out = column_body(0, offset_down=offset_down)
    for c in range(1, g.ncols):
        out = out + column_body(c, offset_down=offset_down)
    out = out + pod_body(offset_down=offset_down)
    out = out + ramp_body(offset_down=offset_down)
    return out


# ---------------------------------------------------------------- stick pad helpers
def pad_rect_face(inset=0.0):
    w = (g.pad_x[1] - g.pad_x[0]) - 2 * inset
    h = (g.pad_y[1] - g.pad_y[0]) - 2 * inset
    cx = (g.pad_x[0] + g.pad_x[1]) / 2
    cy = (g.pad_y[0] + g.pad_y[1]) / 2
    rc = g.pad_cr - inset
    if rc > 0.01:
        f = RectangleRounded(w, h, rc).moved(Location((cx, cy)))
    else:
        f = rect_face(g.pad_x[0] + inset, g.pad_y[0] + inset, g.pad_x[1] - inset, g.pad_y[1] - inset)
    return f


def pad_frame_solid():
    w = g.pad_x[1] - g.pad_x[0]
    h = g.pad_y[1] - g.pad_y[0]
    cx = (g.pad_x[0] + g.pad_x[1]) / 2
    cy = (g.pad_y[0] + g.pad_y[1]) / 2
    s = Box(w, h, g.pad_frame_t, align=(Align.CENTER, Align.CENTER, Align.MAX)).moved(Location((cx, cy, 0)))
    for c in g.pad_screws:
        px, py = g.pad_screw_pos(c)
        s = s + Cylinder(5.5 / 2, 4.0 + 0.1, align=(Align.CENTER, Align.CENTER, Align.MAX)).moved(
            Location((px, py, -g.pad_frame_t + 0.1))
        )
    return s.moved(loc(g.PAD_M))


def pad_cuts_solid():
    # Top pocket (stick plate drops in flush)
    pocket = extrude(pad_rect_face(g.rim).moved(Location((0, 0, -g.pad_t))), g.pad_t + 10.0)
    # Stick unit through-opening through pad_frame_t only (the pod interior below is already hollow)
    z_thru = -(g.pad_frame_t + 1.0)
    thru = extrude(pad_rect_face(g.rim + g.ledge).moved(Location((0, 0, z_thru))), -z_thru + 0.5)
    for c in g.pad_screws:
        px, py = g.pad_screw_pos(c)
        thru = thru - Cylinder(5.5 / 2, -z_thru + 1.0, align=(Align.CENTER, Align.CENTER, Align.MIN)).moved(
            Location((px, py, z_thru - 0.1))
        )
    # 4 pilot holes
    cuts = pocket + thru
    for c in g.pad_screws:
        px, py = g.pad_screw_pos(c)
        cuts = cuts + Cylinder(1.8 / 2, g.pad_frame_t + 6.0, align=(Align.CENTER, Align.CENTER, Align.MAX)).moved(
            Location((px, py, 0.5))
        )
    return cuts.moved(loc(g.PAD_M))


def key_cuts_solid():
    cuts = None
    for c in range(g.ncols):
        for r in range(g.nrows):
            h_thru = Box(g.switch_hole, g.switch_hole, g.plate_t + 10.0, align=(Align.CENTER, Align.CENTER, Align.CENTER))
            h_rel = Box(g.relief, g.relief, g.plate_t - g.clip_t + 5.0, align=(Align.CENTER, Align.CENTER, Align.MAX)).moved(
                Location((0, 0, -g.clip_t))
            )
            kc = (h_thru + h_rel).moved(loc(g.key_M(c, r)))
            cuts = kc if cuts is None else cuts + kc
    return cuts


def usb_cut_solid(outer_y_back):
    """USB-C opening with 1.0 mm outer chamfer."""
    cx = g.mcu_x + g.usb_dx
    cz = g.usb_z
    y0 = g.mcu_back - 2.0
    y1 = outer_y_back + 4.0
    usb_ch = 1.0
    # Local XZ orientation mapped to XY sketch plane: local Z -> world +Y
    p1 = Plane(origin=(cx, y0, cz), x_dir=(1, 0, 0), z_dir=(0, 1, 0))
    main_cut = extrude(RectangleRounded(g.usb_w, g.usb_h, 1.5), y1 - y0).moved(Location(p1))
    # Chamfer: from outer_y_back - usb_ch (normal size) to outer_y_back + 0.05 (expanded)
    p_ch1 = Plane(origin=(cx, outer_y_back - usb_ch, cz), x_dir=(1, 0, 0), z_dir=(0, 1, 0))
    p_ch2 = Plane(origin=(cx, outer_y_back + 0.05, cz), x_dir=(1, 0, 0), z_dir=(0, 1, 0))
    w1 = RectangleRounded(g.usb_w, g.usb_h, 1.5).face().outer_wire().moved(Location(p_ch1))
    w2 = RectangleRounded(g.usb_w + 2 * usb_ch, g.usb_h + 2 * usb_ch, 1.5 + usb_ch).face().outer_wire().moved(Location(p_ch2))
    ch_solid = Solid.loft([w1, w2], ruled=True)
    return main_cut + ch_solid


# ---------------------------------------------------------------- screw bosses
def boss_positions():
    """Place 7 screw bosses near the inner wall face, avoiding battery, MCU, switches, and stick."""
    out2d = outline_2d()
    in2d = offset(out2d, -wall_t)
    if hasattr(in2d, "faces"):
        in2d = max(in2d.faces(), key=lambda x: x.area)
    py0, py1 = block_y(PINKY_COLS)
    my0, my1 = block_y(MAIN_COLS)
    pc = pod_corners()
    bl, br, tr, tl = pc

    # Compute exact inner coordinates along vertical outer walls:
    # Inner face is at wall_t inside outline; boss center is (boss_d/2 - 1.0) inside inner face
    # so each boss overlaps the straight inner wall by ~1.0 mm
    in_off = boss_d / 2 - 1.0
    candidates = [
        # Pinky front-left straight wall (clear of filleted corner)
        (X_LEFT + wall_t + in_off, py0 + wall_t + corner_r + 2.0),
        # Pinky mid-left wall
        (X_LEFT + wall_t + in_off, (py0 + py1) / 2),
        # Pinky back-left straight wall (clear of filleted corner)
        (X_LEFT + wall_t + in_off, py1 - wall_t - corner_r - 2.0),
        # Main back-left (left of MCU, MCU starts at x=4.47)
        (X_SPLIT + wall_t + in_off + 4.0, my1 - wall_t - in_off),
        # Main front-left (under col 2 front, away from stick)
        (X_SPLIT + wall_t + in_off + 3.0, my0 + wall_t + in_off),
        # Pod front-right corner (inside wall)
        (br[0] - 10.0, br[1] + 7.5),
        # Pod front-left corner (inside wall)
        (bl[0] + 7.5, bl[1] + 10.0),
    ]
    # Validate each boss center lies inside the inner face (project closer if needed)
    # Using closest point on inner boundary? Better: check distance to outer boundary via Location containment.
    # For now also test with clearance against battery, MCU, switch bodies, stick unit.
    return candidates


def _apply_top_fillet(outer, radius=top_fillet_r):
    """Fillet outer top rim edges shared by a vertical outer wall face and a top-facing face."""
    # Identify vertical faces and top-facing faces
    def is_vertical(f):
        try:
            n = f.normal_at(f.center())
            return abs(n.Z) < 0.05
        except Exception:
            return False

    def is_top(f):
        try:
            n = f.normal_at(f.center())
            return n.Z > 0.1
        except Exception:
            return False

    # Build edge -> adjacent faces map using topology
    rim_edges = []
    for e in outer.edges():
        # Filter out bottom edges at z=0
        c = e.center()
        if c.Z < 2.0:
            continue
        adj = outer.faces().filter_by(lambda f, e=e: any(fe.is_same(e) for fe in f.edges()))
        if len(adj) == 2:
            f0, f1 = adj[0], adj[1]
            if (is_vertical(f0) and is_top(f1)) or (is_vertical(f1) and is_top(f0)):
                rim_edges.append(e)

    if not rim_edges:
        print("Warning: no top rim edges found for fillet")
        return outer

    import re

    active = list(rim_edges)
    for r_try in (radius, 1.5):
        cand = list(active)
        for _ in range(12):
            try:
                res = fillet(cand, radius=r_try)
                if res.is_valid:
                    skipped = len(rim_edges) - len(cand)
                    print(f"Top fillet succeeded: r={r_try} mm on {len(cand)}/{len(rim_edges)} edges ({skipped} skipped)")
                    return res
                break
            except Exception as exc:
                msg = str(exc)
                # Parse failing edge midpoint coordinates (indices refer to outer.edges(), not cand)
                pts = [
                    Vector(float(x), float(y), float(z))
                    for x, y, z in re.findall(r"at \(([-\d.eE+]+),\s*([-\d.eE+]+),\s*([-\d.eE+]+)\)", msg)
                ]
                if not pts:
                    print(f"Top fillet r={r_try} failed: {msg}")
                    break
                new_cand = [e for e in cand if all((e.center() - p).length > 0.1 for p in pts)]
                if len(new_cand) == len(cand) or not new_cand:
                    print(f"Top fillet r={r_try} could not match failing point(s): {pts}")
                    break
                print(f"  dropping {len(cand) - len(new_cand)} failing rim edge(s) at r={r_try}")
                cand = new_cand
    print("Top fillet failed completely; leaving sharp rim")
    return outer


def _apply_bottom_chamfer(solid, ch=bot_ch):
    """Chamfer bottom outer edges at z = 0."""
    bot_edges = [e for e in solid.edges() if abs(e.center().Z) < 0.05]
    if not bot_edges:
        return solid
    try:
        res = chamfer(bot_edges, length=ch)
        if res.is_valid:
            print(f"Bottom chamfer succeeded: {ch} mm on {len(bot_edges)} edges")
            return res
    except Exception as exc:
        print(f"Bottom chamfer failed: {exc}")
    return solid


def build_all():
    t0 = time.time()
    out2d = outline_2d()
    in2d = offset(out2d, -wall_t)
    if hasattr(in2d, "faces"):
        in2d = max(in2d.faces(), key=lambda x: x.area)
    in2d_cradle = offset(in2d, -0.3)
    if hasattr(in2d_cradle, "faces"):
        in2d_cradle = max(in2d_cradle.faces(), key=lambda x: x.area)
    boss_clip_2d = offset(out2d, -0.5)
    if hasattr(boss_clip_2d, "faces"):
        boss_clip_2d = max(boss_clip_2d.faces(), key=lambda x: x.area)

    print(
        f"Outline ready ({time.time() - t0:.1f}s): valid={out2d.is_valid}, area={out2d.area:.0f}, "
        f"x=[{X_LEFT:.2f}, {X_RIGHT:.2f}], x_split={X_SPLIT:.2f}"
    )

    # Extrude 2D outline and intersect with top surfaces
    outer_prism = extrude(out2d, Z_MAX)
    outer = outer_prism & top_union(offset_down=0.0)
    print(f"Outer solid ({time.time() - t0:.1f}s): valid={outer.is_valid}, solids={len(outer.solids())}, vol={outer.volume:.0f}")

    # Fillet top outer rim + chamfer bottom outer rim
    outer = _apply_top_fillet(outer, top_fillet_r)
    outer = _apply_bottom_chamfer(outer, bot_ch)

    # Hollow with explicit inner core
    inner_prism = extrude(in2d, Z_MAX).moved(Location((0, 0, -1.0)))
    inner_core = inner_prism & top_union(offset_down=wall_t)
    shell = outer - inner_core
    print(f"Shell ({time.time() - t0:.1f}s): valid={shell.is_valid}, solids={len(shell.solids())}, vol={shell.volume:.0f}")

    # Add stick pad frame (clipped to outer_prism so nothing pokes out) + bosses (clipped to boss_clip_2d)
    pad_fr = pad_frame_solid() & outer_prism
    shell = shell + pad_fr

    bosses_pts = boss_positions()
    boss_clip = extrude(boss_clip_2d, boss_h + 2.0).moved(Location((0, 0, -1.0)))
    boss_solids = None
    boss_holes = None
    for bx, by in bosses_pts:
        b = Cylinder(boss_d / 2, boss_h, align=(Align.CENTER, Align.CENTER, Align.MIN)).moved(Location((bx, by, 0)))
        h = Cylinder(boss_hole / 2, boss_h, align=(Align.CENTER, Align.CENTER, Align.MIN)).moved(Location((bx, by, -1.0)))
        boss_solids = b if boss_solids is None else boss_solids + b
        boss_holes = h if boss_holes is None else boss_holes + h
    shell = shell + (boss_solids & boss_clip)

    # Subtract holes/cut-outs
    _, my1 = block_y(MAIN_COLS)
    shell = shell - boss_holes
    shell = shell - usb_cut_solid(my1)
    shell = shell - key_cuts_solid()
    shell = shell - pad_cuts_solid()

    # Clip cleanly at z = 0
    floor_cut = Box(BIG, BIG, 100.0, align=(Align.CENTER, Align.CENTER, Align.MAX))
    case = shell - floor_cut
    print(f"Final case ({time.time() - t0:.1f}s): valid={case.is_valid}, solids={len(case.solids())}, vol={case.volume:.0f}")

    # ---------------------------------------------------------------- bottom plate
    bot_outer_2d = offset(out2d, -bot_ch)
    if hasattr(bot_outer_2d, "faces"):
        bot_outer_2d = max(bot_outer_2d.faces(), key=lambda x: x.area)
    bot_plate = extrude(bot_outer_2d, bottom_t).moved(Location((0, 0, -bottom_t)))

    # MCU cradle (exact body.scad dimensions)
    x0 = g.mcu_x - g.mcu_w / 2 - g.mcu_clear
    x1 = g.mcu_x + g.mcu_w / 2 + g.mcu_clear
    y0 = g.mcu_y0 - g.mcu_clear
    hh = g.mcu_standoff + g.mcu_board_t + 0.6
    mcu_wall = Box(x1 - x0 + 2.4, g.mcu_back - y0 + 1.2, hh, align=(Align.MIN, Align.MIN, Align.MIN)).moved(
        Location((x0 - 1.2, y0 - 1.2, 0))
    ) - Box(x1 - x0, g.mcu_l + 5.0, hh + 2.0, align=(Align.MIN, Align.MIN, Align.MIN)).moved(
        Location((x0, y0, -1.0))
    )
    mcu_stand = (
        Box(2.0, g.mcu_back - y0, g.mcu_standoff, align=(Align.MIN, Align.MIN, Align.MIN)).moved(Location((x0, y0, 0)))
        + Box(2.0, g.mcu_back - y0, g.mcu_standoff, align=(Align.MIN, Align.MIN, Align.MIN)).moved(
            Location((x1 - 2.0, y0, 0))
        )
        + Box(x1 - x0, 2.0, g.mcu_standoff, align=(Align.MIN, Align.MIN, Align.MIN)).moved(Location((x0, y0, 0)))
    )
    cradle_clip = extrude(in2d_cradle, 50.0)
    mcu_cradle = (mcu_wall + mcu_stand) & cradle_clip

    # Battery cradle (exact body.scad dimensions)
    r = g.bore_d / 2
    # Remove unused alias
    rail_w, rail_h = g.bat_rail
    bat_rails = (
        Box(rail_w, g.bat_back - g.bat_front, rail_h, align=(Align.MIN, Align.MIN, Align.MIN)).moved(
            Location((g.bat_x - r - rail_w, g.bat_front, 0))
        )
        + Box(rail_w, g.bat_back - g.bat_front, rail_h, align=(Align.MIN, Align.MIN, Align.MIN)).moved(
            Location((g.bat_x + r, g.bat_front, 0))
        )
        + Box(g.bore_d + 2 * rail_w, g.bat_end_t + 0.8, g.bat_z + 6.0, align=(Align.MIN, Align.MIN, Align.MIN)).moved(
            Location((g.bat_x - r - rail_w, g.bat_front, 0))
        )
        + Box(g.bore_d + 2 * rail_w, g.bat_end_t + 0.8, g.bat_z + 6.0, align=(Align.MIN, Align.MIN, Align.MIN)).moved(
            Location((g.bat_x - r - rail_w, g.bat_in1 - 0.8, 0))
        )
    )
    bat_pockets = (
        Box(12.5, 0.8 + 0.01, 12.5, align=(Align.MIN, Align.MIN, Align.MIN)).moved(
            Location((g.bat_x - 6.25, g.bat_in0 - 0.8, g.bat_z - 6.25))
        )
        + Box(6.0, g.bat_end_t + 2.0, 1.2, align=(Align.MIN, Align.MIN, Align.MIN)).moved(
            Location((g.bat_x - 3.0, g.bat_front - 1.0, g.bat_z - 5.0))
        )
        + Box(12.5, 0.8 + 0.01, 12.5, align=(Align.MIN, Align.MIN, Align.MIN)).moved(
            Location((g.bat_x - 6.25, g.bat_in1 - 0.01, g.bat_z - 6.25))
        )
        + Box(6.0, g.bat_end_t + 2.0, 1.2, align=(Align.MIN, Align.MIN, Align.MIN)).moved(
            Location((g.bat_x - 3.0, g.bat_in1 - 1.0, g.bat_z - 5.0))
        )
    )
    bat_cradle = (bat_rails - bat_pockets) & cradle_clip

    bottom = bot_plate + mcu_cradle + bat_cradle

    # Countersunk screw holes
    from build123d import Cone

    for bx, by in bosses_pts:
        sh = Cylinder(screw_d / 2, bottom_t + 2.0, align=(Align.CENTER, Align.CENTER, Align.MIN)).moved(
            Location((bx, by, -bottom_t - 1.0))
        )
        cs_h = (head_d + 2.0 - screw_d) / 2.0 + 0.1
        cs = Cone(
            bottom_radius=(head_d + 2.0) / 2.0,
            top_radius=(screw_d - 0.2) / 2.0,
            height=cs_h,
            align=(Align.CENTER, Align.CENTER, Align.MIN),
        ).moved(Location((bx, by, -bottom_t - 0.05)))
        bottom = bottom - sh - cs

    print(
        f"Final bottom ({time.time() - t0:.1f}s): valid={bottom.is_valid}, "
        f"solids={len(bottom.solids())}, vol={bottom.volume:.0f}"
    )
    return case, bottom, out2d, in2d, bosses_pts


if __name__ == "__main__":
    case, bottom, _, _, _ = build_all()
    here = os.path.dirname(os.path.abspath(__file__))
    parent = os.path.dirname(here)
    case_stl = os.path.join(parent, "case.stl")
    bottom_stl = os.path.join(parent, "bottom.stl")
    case_step = os.path.join(here, "case.step")
    bottom_step = os.path.join(here, "bottom.step")

    export_stl(case, case_stl, tolerance=0.05, angular_tolerance=0.1)
    # Translate bottom plate so its underside sits at z = 0 (matching body.scad)
    bottom_print = bottom.moved(Location((0, 0, bottom_t)))
    export_stl(bottom_print, bottom_stl, tolerance=0.05, angular_tolerance=0.1)
    export_step(case, case_step)
    export_step(bottom_print, bottom_step)
    print(f"Exported: {case_stl} ({os.path.getsize(case_stl) // 1024} KB)")
    print(f"Exported: {bottom_stl} ({os.path.getsize(bottom_stl) // 1024} KB)")
    print(f"Exported: {case_step}, {bottom_step}")
