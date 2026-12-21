"""Case and bottom plate of the game pad (left half), build123d version.

Sculpted organic shell with smooth rounded rim, a flat top deck made of one band per
key-column stagger group (key tiles continued flush out to the rim, clean steps only on the
column step lines), curved MX key well, flush thumb stick pod, and matching bottom plate.

Run:  cad/b3d/.venv/bin/python cad/b3d/case.py
Writes: cad/case.stl, cad/bottom.stl, cad/b3d/case.step, cad/b3d/bottom.step
The part positions come from geometry.py (unchanged).
"""

import math
import os
import time
import numpy as np

from build123d import (
    Align,
    Box,
    Compound,
    Cone,
    Cylinder,
    Edge,
    Face,
    Location,
    Plane,
    Polygon,
    Polyline,
    RectangleRounded,
    Shape,
    Shell,
    Solid,
    Vector,
    Wire,
    export_step,
    export_stl,
    extrude,
    offset,
)
from nanocct.BRepAlgoAPI import BRepAlgoAPI_Cut, BRepAlgoAPI_Fuse
from nanocct.BRepOffsetAPI import BRepOffsetAPI_ThruSections
from nanocct.NCollection import NCollection_List__TopoDS_Shape

import geometry as g

BIG = 400.0
EPS = 0.01

# ---------------------------------------------------------------- shell parameters
shell_r = 2.5       # radius of the round top edge of the case; wall thickness = 2 * shell_r
bot_ch = 0.8        # chamfer on the bottom outer edge of the walls
rim_rise = 0.2      # rim crest this far above the band next to it (clean transversal deck/rim cut)
pad_sink = 1.5      # stick plate sits this far below the deck round it (shallow pocket, no corner peaks)
pod_round = 6.0     # rounding (mm of z) of the roll where the deck behind the plate meets the pad sides
pod_slope = 1.0     # fall of the deck behind the stick plate (mm per mm)
xy_sigma = 3.5      # gentle XY outline smoothing length along CP2 (mm)
deck_t = 4.0        # deck band thickness (> shell_r so the underside exits into the inner rim wall)
step_w = 1.2        # half width of the deeper strip along each band step line (mm)
step_deep = 9.0     # extra depth of the bands on that strip (closes steps taller than deck_t)
band_in = 0.5       # bands overlap the key tiles / stick plate this far (coplanar tops)
pod_corner_d = 12.0 # stick-plate back corners: centre of the wide rounding disc this far inside
pod_corner_e = 3.5  # ... and the rim this much further out at the corner itself (mm)
fillet_in = 18.0    # concave corner closing disc radius (mm)
ray_n = 360         # rim path samples
wall_clear = 0.3    # inner wall face extra clearance
rim_loft_n = 120    # cross-section stations of the rim loft (fine enough for the band steps)
rim_overlap = 0.0   # the lower rim run reaches this far past a step line, inside the higher run

web_t = g.plate_t
post_in = 0.4
post_dn = 0.5
web_in = 0.4
ps = 0.1

# ---------------------------------------------------------------- bottom plate & bosses
bottom_t = 2.0
boss_d = 6.0
boss_h = 5.0
boss_hole = 1.8
screw_d = 2.3
head_d = 4.0        # M2 countersunk
boss_at = [1, 6, 11, 14, 30, 32, 35]


def loc(M):
    """build123d Location of a 4x4 rigid frame matrix."""
    return Location(Plane(origin=tuple(M[:3, 3]), x_dir=tuple(M[:3, 0]), z_dir=tuple(M[:3, 2])))


def _par_fuse(a, b):
    """Parallel OCCT BRepAlgoAPI_Fuse of two shapes."""
    op = BRepAlgoAPI_Fuse()
    op.SetRunParallel(True)
    la = NCollection_List__TopoDS_Shape()
    lb = NCollection_List__TopoDS_Shape()
    la.Append(a.wrapped)
    lb.Append(b.wrapped)
    op.SetArguments(la)
    op.SetTools(lb)
    op.Build()
    return Shape.cast(op.Shape())


def _par_cut(a, b):
    """Parallel OCCT BRepAlgoAPI_Cut of a minus b."""
    op = BRepAlgoAPI_Cut()
    op.SetRunParallel(True)
    la = NCollection_List__TopoDS_Shape()
    lb = NCollection_List__TopoDS_Shape()
    la.Append(a.wrapped)
    lb.Append(b.wrapped)
    op.SetArguments(la)
    op.SetTools(lb)
    op.Build()
    return Shape.cast(op.Shape())


# ================================================================ key / pad corner helpers
def kc(corner):
    hx = g.mount_w / 2.0 - ps / 2.0
    hy = g.mount_h / 2.0 - ps / 2.0
    if corner == "tl":
        return (-hx, hy)
    if corner == "tr":
        return (hx, hy)
    if corner == "bl":
        return (-hx, -hy)
    return (hx, -hy)


def pc(corner):
    o = ps / 2.0
    if corner == "tl":
        return (g.pad_x[0] + o, g.pad_y[1] - o)
    if corner == "tr":
        return (g.pad_x[1] - o, g.pad_y[1] - o)
    if corner == "bl":
        return (g.pad_x[0] + o, g.pad_y[0] + o)
    return (g.pad_x[1] - o, g.pad_y[0] + o)


def _sign(x):
    return 1.0 if x > 0 else (-1.0 if x < 0 else 0.0)


def _unit2(v):
    v = np.asarray(v, dtype=float)
    n = np.linalg.norm(v)
    return v / n if n > 1e-12 else np.array([0.0, 0.0])


def kreach(M, p, d):
    t = g.ap(M, (p[0], p[1], 0.0))
    q = g.ap(M, (p[0] + d[0] * g.wall_xy_old, p[1] + d[1] * g.wall_xy_old, g.wall_z_old)) - t
    return float(math.hypot(q[0], q[1]))


def vK(c, r, p, d, ins=post_in, dn=post_dn, reach=None):
    M = g.key_M(c, r)
    is_str = isinstance(p, str)
    q = kc(p) if is_str else p
    iy = ins if is_str else 0.0
    top = g.ap(M, (q[0], q[1], 0.0))
    px = q[0] - _sign(q[0]) * ins
    py = q[1] - _sign(q[1]) * iy
    pt_top = g.ap(M, (px, py, -dn))
    pt_bot = g.ap(M, (px, py, -dn - web_t))
    rch = kreach(M, q, d) if reach is None else float(reach)
    return (top, pt_top, pt_bot, rch, 0)


def vP(corner, reach=1.5):
    q = pc(corner)
    mx = (g.pad_x[0] + g.pad_x[1]) / 2.0
    my = (g.pad_y[0] + g.pad_y[1]) / 2.0
    top = g.ap(g.PAD_M, (q[0], q[1], 0.0))
    px = q[0] - _sign(q[0] - mx) * post_in
    py = q[1] - _sign(q[1] - my) * post_in
    pt_top = g.ap(g.PAD_M, (px, py, -post_dn))
    pt_bot = g.ap(g.PAD_M, (px, py, -post_dn - web_t))
    return (top, pt_top, pt_bot, float(reach), 1)


def col_edge(c, s):
    ks = ("br", "tr") if s > 0 else ("bl", "tl")
    return [(c, r, k) for r in range(g.nrows) for k in ks]


def cy(q):
    p = kc(q[2])
    return float(g.ap(g.key_M(q[0], q[1]), (p[0], p[1], 0.0))[1])


def row_at(c, x, yw):
    ds = [abs(float(g.ap(g.key_M(c, r), (x, 0.0, 0.0))[1]) - yw) for r in range(g.nrows)]
    return int(np.argmin(ds))


def vE(c, s, yw, ins=post_in, dn=post_dn, reach=None):
    x = s * kc("tr")[0]
    r = row_at(c, x, yw)
    M = g.key_M(c, r)
    A = float(g.ap(M, (x, 0.0, 0.0))[1])
    B = float(g.ap(M, (x, 1.0, 0.0))[1]) - A
    return vK(c, r, (x, (yw - A) / B), (s, 0), ins, dn, reach=reach)


def web_dn(h):
    if h <= 1.0:
        return min(g.plate_t - 0.5, (-h - 4.0) / 2.0) if h < -4.0 else 0.0
    return min(g.plate_t - 0.5, h - 1.0)


def back_step(c, reach=None):
    yc = cy((c, g.LR, "tr"))
    yn = cy((c + 1, g.LR, "tl"))
    if yn > yc + 0.01:
        res = [vE(c + 1, -1, yc, reach=reach)]
        res += [
            vK(q[0], q[1], q[2], (-1, 0), reach=reach)
            for q in col_edge(c + 1, -1)
            if yc + 0.01 < cy(q) < yn - 0.01
        ]
        return res
    if yc > yn + 0.01:
        res = [
            vK(q[0], q[1], q[2], (1, 0), reach=reach)
            for q in reversed(col_edge(c, 1))
            if yn + 0.01 < cy(q) < yc - 0.01
        ]
        res.append(vE(c, 1, yn, reach=reach))
        return res
    return []


def front_step(c, reach=None):
    a = cy((c + 1, 0, "bl"))
    b = cy((c, 0, "br"))
    if b < a - 0.01:
        res = [vE(c, 1, a, reach=reach)]
        res += [
            vK(q[0], q[1], q[2], (1, 0), reach=reach)
            for q in reversed(col_edge(c, 1))
            if b + 0.01 < cy(q) < a - 0.01
        ]
        return res
    if a < b - 0.01:
        res = [
            vK(q[0], q[1], q[2], (-1, 0), reach=reach)
            for q in col_edge(c + 1, -1)
            if a + 0.01 < cy(q) < b - 0.01
        ]
        res.append(vE(c + 1, -1, b, reach=reach))
        return res
    return []


def compute_bcorner():
    M = g.key_M(g.LC, g.LR)
    o = g.ap(M, (0, 0, 0))
    ex = g.ap(M, (1, 0, 0)) - o
    ey = g.ap(M, (0, 1, 0)) - o
    p_tr_prev = g.ap(g.key_M(g.LC, g.LR - 1), kc("tr"))
    p_tr_last = g.ap(M, kc("tr"))
    w = np.array([p_tr_prev[0], p_tr_last[1]]) - o[:2]
    det = ex[0] * ey[1] - ex[1] * ey[0]
    return ((w[0] * ey[1] - w[1] * ey[0]) / det, (ex[0] * w[1] - ex[1] * w[0]) / det)


# ================================================================ rim path & deck math
def compute_shell_geometry():
    """Smooth, tight, flush outer rim CP2/ZS, key well WK2, stick pod PD2, bosses, usb_out."""
    bcorner = compute_bcorner()

    # boundary list (kept identical for boss_at indices)
    boundary = []
    for r in range(g.nrows):
        boundary.append(("K", 0, r, "bl", -1, 0))
        boundary.append(("K", 0, r, "tl", -1, 0))
    for c in range(g.ncols):
        boundary.append(("K", c, g.LR, "tl", 0, 1))
        boundary.append(("K", c, g.LR, "tr", 0, 1))
    boundary.append(("K", g.LC, g.LR, bcorner, 0, 1))
    boundary.append(("K", g.LC, g.LR, bcorner, 1, 0))
    for r in range(g.LR, 0, -1):
        boundary.append(("K", g.LC, r, "br", 1, 0))
        boundary.append(("K", g.LC, r - 1, "tr", 1, 0))
    boundary.extend([
        ("P", "tr", 1, 0),
        ("P", "br", 1, 0),
        ("P", "br", 0, -1),
        ("P", "bl", 0, -1),
        ("P", "bl", -1, 0),
        ("K", g.LC - 1, 0, "bl", 0, -1),
    ])
    for c in range(g.LC - 2, -1, -1):
        boundary.append(("K", c, 0, "br", 0, -1))
        boundary.append(("K", c, 0, "bl", 0, -1))

    # BC_top (back-right corner clears 18650 battery + cradle)
    p_bc = g.ap(g.key_M(g.LC, g.LR), (bcorner[0], bcorner[1], 0.0))
    z_bc = float(g.ap(g.key_M(g.LC, g.LR), (*kc("tr"), 0.0))[2])
    BC_top = np.array([p_bc[0], p_bc[1], z_bc])

    # Uniform clean reaches per side (eliminates per-tile wiggles on pinky/front/back,
    # hugs stick plate tightly while preserving 100% clearance for every component)
    reach_pinky = 3.2
    reach_front = 3.2
    reach_right = 4.2
    reach_back = [4.2, 4.2, 4.5, 5.2, 8.6, 8.6]
    reach_pd_right = 1.7   # tr->br clears tilted stick unit (+0.83) & pad_frame (+1.17)
    reach_pd_tight = 1.1   # br->bl and bl->tl have zero outward overhang

    # V_raw (clockwise)
    V_raw = []
    for r in range(g.nrows):
        V_raw.append(vK(0, r, "bl", (-1, 0), reach=reach_pinky))
        V_raw.append(vK(0, r, "tl", (-1, 0), reach=reach_pinky))
    for c in range(g.ncols):
        br = reach_back[c]
        V_raw.append(vK(c, g.LR, "tl", (0, 1), reach=br))
        V_raw.append(vK(c, g.LR, "tr", (0, 1), reach=br))
        if c < g.LC:
            V_raw.extend(back_step(c, reach=min(br, reach_back[c + 1])))
    V_raw.append((BC_top, BC_top, BC_top - np.array([0, 0, web_t]), reach_back[-1], 0))
    for r in range(g.LR, 0, -1):
        V_raw.append(vK(g.LC, r, "br", (1, 0), reach=reach_right))
        V_raw.append(vK(g.LC, r - 1, "tr", (1, 0), reach=reach_right))
    V_raw.append(vP("tr", reach=reach_pd_right))
    V_raw.append(vP("br", reach=reach_pd_right))
    V_raw.append(vP("bl", reach=reach_pd_tight))
    V_raw.append(vP("tl", reach=reach_pd_tight))
    V_raw.append(vK(g.LC - 1, 0, "bl", (0, -1), reach=reach_front))
    for c in range(g.LC - 2, -1, -1):
        V_raw.extend(front_step(c, reach=reach_front))
        V_raw.append(vK(c, 0, "br", (0, -1), reach=reach_front))
        V_raw.append(vK(c, 0, "bl", (0, -1), reach=reach_front))

    # WK_raw (key well outline)
    WK_raw = []
    for r in range(g.nrows):
        WK_raw.append(vK(0, r, "bl", (-1, 0)))
        WK_raw.append(vK(0, r, "tl", (-1, 0)))
    for c in range(g.ncols):
        WK_raw.append(vK(c, g.LR, "tl", (0, 1)))
        WK_raw.append(vK(c, g.LR, "tr", (0, 1)))
        if c < g.LC:
            WK_raw.extend(back_step(c))
    for r in range(g.LR, 0, -1):
        WK_raw.append(vK(g.LC, r, "br", (1, 0)))
        WK_raw.append(vK(g.LC, r - 1, "tr", (1, 0)))
    WK_raw.extend([
        vK(g.LC, 0, "br", (0, -1)),
        vK(g.LC, 0, "bl", (0, -1)),
        vK(g.LC - 1, 0, "br", (0, -1)),
        vK(g.LC - 1, 0, "bl", (0, -1)),
    ])
    for c in range(g.LC - 2, -1, -1):
        WK_raw.extend(front_step(c))
        WK_raw.append(vK(c, 0, "br", (0, -1)))
        WK_raw.append(vK(c, 0, "bl", (0, -1)))

    n_wk = len(WK_raw)
    WK = np.array([
        WK_raw[i][0]
        for i in range(n_wk)
        if np.linalg.norm(WK_raw[i][0] - WK_raw[(i + 1) % n_wk][0]) > 0.01
    ])
    PD = np.array([g.ap(g.PAD_M, (*pc(k), 0.0)) for k in ("tr", "br", "bl", "tl")])
    WK2 = WK[:, :2]
    PD2 = PD[:, :2]

    # Deduplicate V and assign exact per-segment offset radius SR
    n_vr = len(V_raw)
    V = []
    for i in range(n_vr):
        if np.linalg.norm(V_raw[i][0] - V_raw[(i + 1) % n_vr][0]) > 0.01:
            V.append((V_raw[i][0], V_raw[i][3], V_raw[i][4]))
    NV = len(V)
    V2 = np.array([v[0][:2] for v in V])
    SR = np.array([max(V[k][1], V[(k + 1) % NV][1]) + wall_clear + shell_r for k in range(NV)])

    # Tighten per-edge stick pod reaches & right edge coming off BC_top
    for k in range(NV):
        if V[k][2] == 1 and V[(k + 1) % NV][2] == 1:
            a = V[k][0]
            if np.linalg.norm(a - PD[0]) < 0.2:       # tr -> br
                SR[k] = reach_pd_right + wall_clear + shell_r
            elif np.linalg.norm(a - PD[1]) < 0.2:     # br -> bl
                SR[k] = reach_pd_tight + wall_clear + shell_r
            elif np.linalg.norm(a - PD[2]) < 0.2:     # bl -> tl
                SR[k] = reach_pd_tight + wall_clear + shell_r
        if np.linalg.norm(V[k][0] - BC_top) < 0.2:
            SR[k] = 6.0 + wall_clear + shell_r

    # Ray-sampled morphological closing for smooth organic outline
    CEN = V2.mean(axis=0)
    angles = np.radians(-360.0 * np.arange(ray_n) / ray_n)
    U = np.stack([np.cos(angles), np.sin(angles)], axis=1)

    # wider plan radius round the stick plate's two back corners (its local high points), so
    # the rim crest passes them as a broad hump instead of a tight ball
    PC = PD2.mean(axis=0)
    discs = []
    for corner, reach in ((PD2[3], reach_pd_tight), (PD2[0], reach_pd_right)):
        u = _unit2(PC - corner)
        discs.append((corner + u * pod_corner_d, pod_corner_d + reach + wall_clear + shell_r + pod_corner_e))

    def rfar_all(g_off):
        best = np.full(ray_n, -1e9, dtype=float)
        for c0, r0 in discs:
            w = CEN - c0
            bv = U @ w
            q = bv * bv - (float(np.dot(w, w)) - (r0 + g_off) ** 2)
            best = np.maximum(best, np.where(q >= 0.0, -bv + np.sqrt(np.maximum(q, 0.0)), -1e9))
        for k in range(NV):
            a = V2[k]
            b = V2[(k + 1) % NV]
            ab = b - a
            L = float(np.linalg.norm(ab))
            if L <= 1e-6:
                continue
            r = SR[k] + g_off
            d = ab / L
            n = np.array([-d[1], d[0]])
            wa = CEN - a
            wb = CEN - b
            for w in (wa, wb):
                bv = U @ w
                q = bv * bv - (float(np.dot(w, w)) - r * r)
                t = np.where(q >= 0.0, -bv + np.sqrt(np.maximum(q, 0.0)), -1e9)
                best = np.maximum(best, t)
            un = U @ n
            wn = float(np.dot(wa, n))
            valid_un = np.abs(un) >= 1e-9
            safe_un = np.where(valid_un, un, 1.0)
            for s in (-1.0, 1.0):
                t = (s * r - wn) / safe_un
                h = float(np.dot(wa, d)) + (U @ d) * t
                ok = valid_un & (h >= 0.0) & (h <= L)
                best = np.maximum(best, np.where(ok, t, -1e9))
        return best

    RA = rfar_all(0.0)
    RB = rfar_all(fillet_in)
    PB = CEN[None, :] + U * RB[:, None]

    t_erode = RB - fillet_in
    win_idx = (np.arange(ray_n)[:, None] + np.arange(-60, 61)[None, :]) % ray_n
    PB_win = PB[win_idx]
    for _ in range(12):
        pts = CEN[None, :] + U * t_erode[:, None]
        dmin = np.linalg.norm(pts[:, None, :] - PB_win, axis=2).min(axis=1)
        dt = fillet_in - dmin
        active = dt >= 0.01
        if not np.any(active):
            break
        t_erode = np.where(active, t_erode - dt, t_erode)

    CP2_raw = CEN[None, :] + U * np.maximum(RA, t_erode)[:, None]

    # Resample CP2 uniformly by arc length & apply gentle periodic Gaussian smoothing in XY
    diffs_raw = np.roll(CP2_raw, -1, axis=0) - CP2_raw
    sl_raw = np.linalg.norm(diffs_raw, axis=1)
    s_cum = np.concatenate([[0.0], np.cumsum(sl_raw)])
    LT_raw = float(s_cum[-1])
    s_unif = np.linspace(0.0, LT_raw, ray_n, endpoint=False)
    CP2_u = np.column_stack([
        np.interp(s_unif, s_cum, np.append(CP2_raw[:, 0], CP2_raw[0, 0])),
        np.interp(s_unif, s_cum, np.append(CP2_raw[:, 1], CP2_raw[0, 1])),
    ])

    ds = LT_raw / ray_n
    ks = np.arange(ray_n)
    cdiff = np.abs(ks[:, None] - ks[None, :])
    cdist = np.minimum(cdiff, ray_n - cdiff) * ds
    Wg_xy = np.exp(-(cdist * cdist) / (2.0 * xy_sigma * xy_sigma))
    Wg_xy /= Wg_xy.sum(axis=1, keepdims=True)
    CP2 = Wg_xy @ CP2_u
    NC = ray_n

    # Recompute exact arc length & outward normals on smoothed CP2
    diffs = np.roll(CP2, -1, axis=0) - CP2
    seg_lens = np.linalg.norm(diffs, axis=1)
    LT = float(seg_lens.sum())

    prev_p = np.roll(CP2, 1, axis=0)
    next_p = np.roll(CP2, -1, axis=0)
    tang = next_p - prev_p
    CNORM = np.stack([-tang[:, 1], tang[:, 0]], axis=1)
    CNORM /= np.linalg.norm(CNORM, axis=1, keepdims=True)

    # Boss positions (hugs inner wall cleanly at boss_at indices)
    def boss_near(i):
        e = boundary[i]
        d = (e[4], e[5]) if e[0] == "K" else (e[2], e[3])
        o = g.wall_xy_old - boss_d / 2.0 + 1.0
        if e[0] == "P":
            ep = pc(e[1])
            t = g.ap(g.PAD_M, (ep[0], ep[1], 0.0))
            w = g.ap(g.PAD_M, (ep[0] + d[0], ep[1] + d[1], 0.0)) - t
            w2 = _unit2(w[:2])
            q = t[:2] + w2 * o
        else:
            M = g.key_M(e[1], e[2])
            ep = kc(e[3]) if isinstance(e[3], str) else e[3]
            q = g.ap(M, (ep[0] + d[0] * o, ep[1] + d[1] * o, g.wall_z_old))[:2]
        return q

    def boss_pos(i):
        p = boss_near(i)
        best_d = 1e9
        best_c = None
        best_in = None
        for k in range(NC):
            a = CP2[k]
            b = CP2[(k + 1) % NC]
            ab = b - a
            l2 = float(np.dot(ab, ab))
            if l2 <= 1e-4:
                continue
            t = max(0.0, min(1.0, float(np.dot(p - a, ab)) / l2))
            c_pt = a + ab * t
            dist = float(np.linalg.norm(p - c_pt))
            if dist < best_d:
                best_d = dist
                best_c = c_pt
                best_in = _unit2([ab[1], -ab[0]])  # inward normal for CW CP2
        pos = best_c + best_in * (shell_r + boss_d / 2.0 - 1.0)
        return (float(pos[0]), float(pos[1]))

    all_boss = [boss_pos(i) for i in boss_at]

    # USB outer wall Y
    usb_cx = g.mcu_x + g.usb_dx
    usb_out = max(
        float(p[1]) for p in CP2 if abs(p[0] - usb_cx) < g.usb_w / 2.0 + 3.0 and p[1] > g.mcu_back
    ) + shell_r

    return {
        "CP2": CP2,
        "CNORM": CNORM,
        "LT": LT,
        "WK2": WK2,
        "PD2": PD2,
        "all_boss": all_boss,
        "usb_out": usb_out,
    }


# ================================================================ 2D smooth outlines
def _spline_face_2d(pts2d):
    """Build a planar 2D Face from a closed spline, guaranteed to have +Z normal."""
    vecs = [Vector(float(p[0]), float(p[1]), 0.0) for p in pts2d]
    f = Face(Wire([Edge.make_spline(vecs, periodic=True)]))
    if f.normal_at(f.center()).Z < 0:
        vecs.reverse()
        f = Face(Wire([Edge.make_spline(vecs, periodic=True)]))
    return f


def build_floor_outlines(geom):
    """Smooth periodic B-spline 2D faces matching the rim wall bottom edges."""
    idx = np.linspace(0, ray_n, rim_loft_n, endpoint=False).astype(int)
    cp = geom["CP2"][idx]
    cn = geom["CNORM"][idx]
    out_pts = cp + cn * (shell_r - bot_ch)
    in_pts = cp - cn * shell_r
    return _spline_face_2d(out_pts), _spline_face_2d(in_pts)


# ================================================================ swept rim wall
def _rim_wire(geom, t, z):
    """Rim cross-section at fractional ray position t (linear between rays)."""
    CP2, CNORM = geom["CP2"], geom["CNORM"]
    n = len(CP2)
    i0 = int(np.floor(t))
    f = t - i0
    c = (1.0 - f) * CP2[i0 % n] + f * CP2[(i0 + 1) % n]
    nv = (1.0 - f) * CNORM[i0 % n] + f * CNORM[(i0 + 1) % n]
    nv = nv / np.linalg.norm(nv)
    cx, cy_ = float(c[0]), float(c[1])
    nx, ny = float(nv[0]), float(nv[1])
    zc = float(z) - shell_r

    def pt(px, pz):
        return Vector(cx + nx * px, cy_ + ny * px, pz)

    p0, p1, p2 = pt(-shell_r, 0.0), pt(shell_r - bot_ch, 0.0), pt(shell_r, bot_ch)
    p3, p4, p5 = pt(shell_r, zc), pt(0.0, zc + shell_r), pt(-shell_r, zc)
    return Wire([
        Edge.make_line(p0, p1),
        Edge.make_line(p1, p2),
        Edge.make_line(p2, p3),
        Edge.make_three_point_arc(p3, p4, p5),
        Edge.make_line(p5, p0),
    ])


def build_rim_wall(geom):
    """Rim tube with a clean vertical step at every band step, like the deck.

    One loft per stagger group run along the outline, each with its own crest. The higher run
    is cut flat at the step x-line (in the plane of the deck step wall); the lower run reaches
    rim_overlap past the line, buried inside the higher one, so the fuse is robust.
    """
    ZS, gid = geom["ZS"], geom["rim_gid"]
    n = len(ZS)
    xb, xf, _, _ = _band_lines()
    P = geom["CP2"] - geom["CNORM"] * 0.6
    ch = [i for i in range(n) if gid[i] != gid[(i + 1) % n]]  # run ends
    every = max(1, n // rim_loft_n)
    parts = []
    for a in range(len(ch)):
        s0, e0 = (ch[a - 1] + 1) % n, ch[a]  # run s0..e0 (inclusive, cyclic)
        L = (e0 - s0) % n + 1
        run = [(s0 + k) % n for k in range(L)]
        m = max(2, int(round((L - 1) / every)) + 1)
        h = (L - 1) / (m - 1)  # equal station spacing in rays (no loft ringing)
        zr = np.array([float(ZS[j]) for j in run])
        # stations: the run plus 2 more past each end, own crest extrapolated linearly
        stations = []
        for k in range(-2, m + 2):
            u = k * h
            if u < 0.0:
                z = zr[0] + u * (zr[1] - zr[0])
            elif u > L - 1:
                z = zr[-1] + (u - (L - 1)) * (zr[-1] - zr[-2])
            else:
                z = float(np.interp(u, np.arange(L), zr))
            stations.append((s0 + u, z))
        ts = BRepOffsetAPI_ThruSections(True, False)
        ts.CheckCompatibility(False)
        for j, z in stations:
            ts.AddWire(_rim_wire(geom, j, z).wrapped)
        ts.Build()
        seg = Solid(ts.Shape()) if not isinstance(Shape.cast(ts.Shape()), Solid) else Shape.cast(ts.Shape())
        if seg.volume < 0:
            seg = -seg
        # trim each end at its step line
        for e_own, e_nb in ((s0, (s0 - 1) % n), (e0, (e0 + 1) % n)):
            y_side = 0.5 * (P[e_own, 1] + P[e_nb, 1])
            lines = xb if y_side >= 0.0 else xf
            xs = float(lines[min(gid[e_own], gid[e_nb])])
            sgn = 1.0 if P[e_own, 0] > xs else -1.0  # own side of the line
            hi = ZS[e_own] > ZS[e_nb]
            xc = xs if hi else xs - sgn * rim_overlap
            # remove the far side of the line, only on this end's half (back y>0 / front y<0)
            away = Box(400.0, 200.0, 400.0, align=(Align.MAX if sgn > 0 else Align.MIN, Align.MIN if y_side >= 0.0 else Align.MAX, Align.CENTER))
            seg = seg - away.moved(Location((xc, 0.0, 0.0)))
        parts.append(seg)
    rim = parts[0]
    for p in parts[1:]:
        rim = _par_fuse(rim, p)
    return rim


# ================================================================ per-column deck bands
def _wire3(pts):
    return Wire(Polyline(*[Vector(*map(float, p)) for p in pts], close=True).edges())


def _tile_planes(c, r, front=True):
    """Top plane of tile (c, r) plus 'cap' planes: beyond an outer edge the band runs on
    horizontally from that edge (flush with the edge, no climbing ramp)."""
    M = g.key_M(c, r)
    ex = M[:3, 0]
    up = lambda n: n / np.linalg.norm(n) * (1.0 if n[2] > 0 else -1.0)
    h = g.mount_h / 2.0
    pl = [M]
    # back cap of the column for every row: the back edge is the column's highest line, so
    # this only stops lower rows' planes overtaking the capped last row far behind the keys
    MB = g.key_M(c, g.LR)
    pl.append((g.ap(MB, (0, h, 0)), up(np.cross(MB[:3, 0], (0, 1, 0)))))
    if r == 0 and front:
        pl.append((g.ap(M, (0, -h, 0)), up(np.cross(ex, (0, 1, 0)))))
    if c >= g.LC - 1:  # right side: also cap col LC-1, its steeper plane would overtake past col LC
        ML = g.key_M(g.LC, r)
        pl.append((g.ap(ML, (h, 0, 0)), up(np.cross(ML[:3, 1], (1, 0, 0)))))
    if c >= g.LC - 1 and r == g.LR:  # back-right corner: flat at the corner tile's top
        MC = g.key_M(g.LC, g.LR)
        zc = max(g.ap(MC, (sx * h, sy * h, 0))[2] for sx in (-1, 1) for sy in (-1, 1))
        pl.append((np.array([0.0, 0.0, zc]), np.array([0.0, 0.0, 1.0])))
    return pl


def _pz(p, x, y):
    o, n = (p[:3, 3], p[:3, 2]) if isinstance(p, np.ndarray) and p.shape == (4, 4) else p
    return o[2] - (n[0] * (x - o[0]) + n[1] * (y - o[1])) / n[2]


def _group_z(cols, x, y, front=True):
    """Band height: max over the group tiles of min(tile plane, cap planes)."""
    return np.max(
        [np.min([_pz(p, x, y) for p in _tile_planes(c, r, front)], axis=0) for c in cols for r in range(g.nrows)],
        axis=0,
    )


def _pod_h(x, y):
    """Deck height round the stick plate: the plate plane raised by pad_sink (+ the roll margin)
    on the pad sides, falling back towards the keys at pod_slope behind the plate's back edge,
    joined by a smooth roll (quadratic smooth-min, pod_round). One smooth surface, no corner peak:
    the plate sits pad_sink deep in its own pocket."""
    tl = g.ap(g.PAD_M, (*pc("tl"), 0.0))
    tr = g.ap(g.PAD_M, (*pc("tr"), 0.0))
    e = (tr - tl)[:2] / np.linalg.norm((tr - tl)[:2])
    h = np.array([-e[1], e[0]]) * (1.0 if e[0] > 0 else -1.0)  # behind the back edge (towards keys)
    gp = -(np.dot(g.PAD_M[:2, 2], h)) / g.PAD_M[2, 2]  # pad-plane rise per mm behind the edge
    db = (np.asarray(x) - tr[0]) * h[0] + (np.asarray(y) - tr[1]) * h[1]
    a = _pz(g.PAD_M, x, y) + pad_sink + pod_round / 4.0
    b = a - (gp + pod_slope) * db
    k = pod_round
    return np.minimum(a, b) - np.maximum(k - np.abs(a - b), 0.0) ** 2 / (4.0 * k)


_POD_TALL = []


def _pod_tall():
    """Solid below the _pod_h surface (down to z=-30), over the stick-pod area, as one smooth
    loft of x-sections. Built once and cached."""
    if _POD_TALL:
        return _POD_TALL[0]
    xb, xf, pod_y0, _ = _band_lines()
    x0, x1 = xf[2] - 3.0, 90.0
    y0, y1 = -92.0, pod_y0 + 15.0
    ys = np.linspace(y0, y1, 31)
    ts = BRepOffsetAPI_ThruSections(True, False)
    ts.CheckCompatibility(False)
    for x in np.linspace(x0, x1, 17):
        top = [Vector(float(x), float(y), float(_pod_h(x, y))) for y in ys]
        b0, b1 = Vector(float(x), float(y1), -30.0), Vector(float(x), float(y0), -30.0)
        w = Wire([Edge.make_spline(top), Edge.make_line(top[-1], b0), Edge.make_line(b0, b1), Edge.make_line(b1, top[0])])
        ts.AddWire(w.wrapped)
    ts.Build()
    sol = Shape.cast(ts.Shape())
    if not isinstance(sol, Solid):
        sol = Solid(ts.Shape())
    _POD_TALL.append(sol)
    return sol


def _group_slab(cols, front=True, t=deck_t, pod=False):
    """Material between the band height (see _group_z) and deck_t below it.
    pod: also the stick-pod surface (_pod_h), so the band meets the pod without a step."""

    def tall(p, dz):
        if isinstance(p, np.ndarray) and p.shape == (4, 4):
            L = loc(p)
        else:
            L = Location(Plane(origin=tuple(map(float, p[0])), z_dir=tuple(map(float, p[1]))))
        return Box(BIG, BIG, 60.0, align=(Align.CENTER, Align.CENTER, Align.MAX)).moved(L * Location((0, 0, dz)))

    def body(dz):
        parts = []
        for c in cols:
            for r in range(g.nrows):
                ps = [tall(p, dz) for p in _tile_planes(c, r, front)]
                b = ps[0]
                for q in ps[1:]:
                    b = b & q
                parts.append(b)
        if pod:
            parts.append(pod_tall.moved(Location((0, 0, dz))))
        return parts[0].fuse(*parts[1:])

    pod_tall = _pod_tall() if pod else None
    return _par_cut(body(0.0), body(-t))


def _band_lines():
    """Step x of the group boundaries (back, front) and the y of the pod transition sections."""
    tip = lambda c, r, k: g.ap(g.key_M(c, r), (*kc(k), 0.0))
    xb = [float(tip(c, g.LR, "tr")[0]) for c in (1, 2, 3)]
    xf = [float(tip(1, 0, "br")[0]), float(tip(2, 0, "br")[0]), float(tip(g.LC - 1, 0, "bl")[0])]
    y0 = float(tip(g.LC, 0, "br")[1]) + band_in
    return xb, xf, y0, y0 - 3.5


def build_deck(geom):
    """Top deck: one band per stagger group (tile planes continued to the rim), a ruled band
    from the front of cols 4-5 to the stick plate, and the stick-plate plane around the pod.
    Clean steps only on the column step lines (continued straight out to the rim)."""
    outline = _spline_face_2d(geom["CP2"])
    wk_face = Polygon(*[(float(p[0]), float(p[1])) for p in geom["WK2"]], align=None).face()
    pd_face = Polygon(*[(float(p[0]), float(p[1])) for p in geom["PD2"]], align=None).face()
    wk_in = offset(wk_face, -band_in)
    pd_in = offset(pd_face, -(g.rim + g.ledge))  # the plate pocket cut (pad-local) does the rest
    if hasattr(wk_in, "faces"):
        wk_in = max(wk_in.faces(), key=lambda f: f.area)
    if hasattr(pd_in, "faces"):
        pd_in = max(pd_in.faces(), key=lambda f: f.area)

    xb, xf, pod_y0, _ = _band_lines()
    tl = g.ap(g.PAD_M, (*pc("tl"), 0.0))
    tr = g.ap(g.PAD_M, (*pc("tr"), 0.0))
    k = (tr[1] - tl[1]) / (tr[0] - tl[0])
    yl = lambda x: tl[1] + k * (x - tl[0])
    x9 = xf[2]
    X = 300.0
    xe = tl[0] + (pod_y0 - tl[1]) / k
    pt = _pod_tall()
    pad_slab = lambda t: _par_cut(pt, pt.moved(Location((0, 0, -t))))
    specs = [
        ([(-X, -X), (xf[0], -X), (xf[0], 0), (xb[0], 0), (xb[0], X), (-X, X)], lambda t: _group_slab((0, 1), True, t)),
        ([(xf[0], -X), (xf[1], -X), (xf[1], 0), (xb[1], 0), (xb[1], X), (xb[0], X), (xb[0], 0), (xf[0], 0)], lambda t: _group_slab((2,), True, t)),
        ([(xf[1], -X), (x9, -X), (x9, 0), (xb[2], 0), (xb[2], X), (xb[1], X), (xb[1], 0), (xf[1], 0)], lambda t: _group_slab((3,), True, t)),
        ([(x9, pod_y0), (X, pod_y0), (X, X), (xb[2], X), (xb[2], 0), (x9, 0)], lambda t: _group_slab((4, 5), False, t, pod=True)),
        ([(x9, pod_y0), (x9, yl(x9)), (xe, pod_y0)], lambda t: _group_slab((4, 5), False, t, pod=True)),
        ([(x9, yl(x9)), (x9, -X), (X, -X), (X, pod_y0), (xe, pod_y0)], pad_slab),
    ]
    # thin strips along the step lines: there both bands reach deeper (deck_t + step_deep), so a
    # step taller than deck_t leaves no see-through slot between them
    w = step_w
    strips = [Polygon((x - w, 0), (x + w, 0), (x + w, X), (x - w, X), align=None).face() for x in xb]
    strips += [Polygon((x - w, -X), (x + w, -X), (x + w, 0), (x - w, 0), align=None).face() for x in xf]
    strip = strips[0].fuse(*strips[1:])
    bands = []
    for poly, slab in specs:
        reg = (outline & Polygon(*poly, align=None).face()) - wk_in - pd_in
        for r, t in ((reg - strip, deck_t), (reg & strip, deck_t + step_deep)):
            fs = [f for f in r.faces() if f.area > 0.5]
            if not fs:
                continue
            sl = slab(t)
            for f in fs:
                bands.append(sl & extrude(f, 200.0).moved(Location((0, 0, -50.0))))
    deck = bands[0].fuse(*bands[1:]).clean()
    deck = max(deck.solids(), key=lambda x: x.volume)  # drop stray slivers far below the deck
    # the deep step strips meet the tiles: keep them out of the switch body + pin space
    sw_z0 = -(g.sw_body + g.sw_pins + 2.0)
    clear = [
        Box(g.relief + 0.6, g.relief + 0.6, -g.clip_t - sw_z0, align=(Align.CENTER, Align.CENTER, Align.MIN))
        .moved(loc(g.key_M(c, r)) * Location((0, 0, sw_z0)))
        for c in range(g.ncols)
        for r in (0, g.LR)
    ]
    # cut only near the step lines (where the deep strips are), so the boxes never notch the deck
    # edge at the rim elsewhere
    w2 = 1.5
    near = [Polygon((x - w2, 0), (x + w2, 0), (x + w2, X), (x - w2, X), align=None).face() for x in xb]
    near += [Polygon((x - w2, -X), (x + w2, -X), (x + w2, 0), (x - w2, 0), align=None).face() for x in xf]
    near = extrude(near[0].fuse(*near[1:]), 300.0).moved(Location((0, 0, -150.0)))
    deck = _par_cut(deck, Compound(children=clear) & near)
    return deck


def deck_crest_z(deck, geom):
    """Band height at the rim crest (vertical ray cast on the deck mesh, extrapolated to the crest)."""
    vs, ts = deck.tessellate(0.05, 0.2)
    V = np.array([[v.X, v.Y, v.Z] for v in vs])
    T = np.array(ts)
    A, B, C3 = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]

    def zmax(P):
        out = np.full(len(P), np.nan)
        for i, p in enumerate(P):
            d = (B[:, 1] - C3[:, 1]) * (A[:, 0] - C3[:, 0]) + (C3[:, 0] - B[:, 0]) * (A[:, 1] - C3[:, 1])
            l1 = ((B[:, 1] - C3[:, 1]) * (p[0] - C3[:, 0]) + (C3[:, 0] - B[:, 0]) * (p[1] - C3[:, 1])) / (d + 1e-30)
            l2 = ((C3[:, 1] - A[:, 1]) * (p[0] - C3[:, 0]) + (A[:, 0] - C3[:, 0]) * (p[1] - C3[:, 1])) / (d + 1e-30)
            l3 = 1.0 - l1 - l2
            hit = (np.abs(d) > 1e-9) & (l1 >= -1e-6) & (l2 >= -1e-6) & (l3 >= -1e-6)
            if np.any(hit):
                out[i] = np.max(l1[hit] * A[hit, 2] + l2[hit] * B[hit, 2] + l3[hit] * C3[hit, 2])
        return out

    CP2, CN = geom["CP2"], geom["CNORM"]
    z1 = zmax(CP2 - CN * 0.6)
    z2 = zmax(CP2 - CN * 1.6)
    # extrapolate the band slope to the crest, but never across a band step
    z3 = zmax(CP2 - CN * 2.6)
    # extrapolate only where the band is one plane there (no kink/ridge in between)
    plane = ~np.isnan(z3) & (np.abs((z1 - z2) - (z2 - z3)) < 0.1)
    z = np.where(np.isnan(z2) | (np.abs(z1 - z2) > 1.2) | ~plane, z1, z1 + 0.6 * (z1 - z2))
    ok = ~np.isnan(z)
    idx = np.arange(len(z))
    z = np.interp(idx, idx[ok], z[ok], period=len(z))
    # stagger group of each crest point (same x step lines as the deck sectors)
    xb, xf, _, _ = _band_lines()
    P = CP2 - CN * 0.6
    gid = np.where(P[:, 1] >= 0.0, np.searchsorted(xb, P[:, 0]), np.searchsorted(xf, P[:, 0]))
    # stick pod: exact pod surface on the pad sides
    tl = g.ap(g.PAD_M, (*pc("tl"), 0.0))
    tr = g.ap(g.PAD_M, (*pc("tr"), 0.0))
    yl = tl[1] + (tr[1] - tl[1]) / (tr[0] - tl[0]) * (CP2[:, 0] - tl[0])
    pad_side = (CP2[:, 0] > xf[2]) & (CP2[:, 1] < _band_lines()[2]) & (CP2[:, 1] < yl)
    z = np.where(pad_side, _pod_h(CP2[:, 0], CP2[:, 1]), z)
    # the crest follows its own band right up to the step line (the rim steps like the deck)
    geom["rim_gid"] = gid
    return z + rim_rise


# ================================================================ key well (tiles + webs)
def _tri_face(p0, p1, p2):
    v0, v1, v2 = Vector(*p0), Vector(*p1), Vector(*p2)
    return Face(Wire([Edge.make_line(v0, v1), Edge.make_line(v1, v2), Edge.make_line(v2, v0)]))


def _quad_tris(p0, p1, p2, p3):
    return [_tri_face(p0, p1, p2), _tri_face(p0, p2, p3)]


def _ladder(L, R):
    tris = []
    i, j = 0, 0
    while i < len(L) - 1 or j < len(R) - 1:
        if j >= len(R) - 1 or (i < len(L) - 1 and L[i + 1][0][1] <= R[j + 1][0][1]):
            tris.append((L[i], L[i + 1], R[j]))
            i += 1
        else:
            tris.append((L[i], R[j], R[j + 1]))
            j += 1
    return tris


def _col_web_solid(c):
    """Single watertight B-rep solid for the column web between columns c and c+1."""
    y0 = max(cy((c, 0, "br")), cy((c + 1, 0, "bl")))
    y1 = min(cy((c, g.LR, "tr")), cy((c + 1, g.LR, "tl")))

    def dn(cc, s, yw):
        p = vE(cc, s, yw, 0.0, 0.0)[0]
        o = vE(cc + s, -s, yw, 0.0, 0.0)[0]
        return web_dn(float(o[2] - p[2]))

    def side(cc, s):
        pts = [vE(cc, s, y0, web_in, dn(cc, s, y0))]
        for q in col_edge(cc, s):
            yq = cy(q)
            if y0 + 0.01 < yq < y1 - 0.01:
                pts.append(vK(q[0], q[1], q[2], (s, 0), web_in, dn(cc, s, yq)))
        pts.append(vE(cc, s, y1, web_in, dn(cc, s, y1)))
        clean = [pts[0]]
        for p in pts[1:]:
            if np.linalg.norm(p[1] - clean[-1][1]) > 0.02:
                clean.append(p)
        return clean

    L = side(c, 1)
    R = side(c + 1, -1)
    tris = _ladder(L, R)

    faces = []
    for a, b, d in tris:
        faces.append(_tri_face(a[1], d[1], b[1]))
        faces.append(_tri_face(a[2], b[2], d[2]))
    for i in range(len(L) - 1):
        faces.extend(_quad_tris(L[i][1], L[i + 1][1], L[i + 1][2], L[i][2]))
    for j in range(len(R) - 1):
        faces.extend(_quad_tris(R[j][1], R[j][2], R[j + 1][2], R[j + 1][1]))
    faces.extend(_quad_tris(L[0][1], L[0][2], R[0][2], R[0][1]))
    faces.extend(_quad_tris(L[-1][1], R[-1][1], R[-1][2], L[-1][2]))

    sh = Shell(faces)
    sol = Solid(sh)
    if sol.volume < 0:
        sol = -sol
    return sol


def _row_web_solid(c, r):
    """Clean 6-face ruled loft connecting tile (c, r) to tile (c, r+1), overlapping both by web_in."""
    hx = g.mount_w / 2.0 - 0.05
    hy = g.mount_h / 2.0
    M0 = g.key_M(c, r)
    M1 = g.key_M(c, r + 1)

    def sec_wire(M, y_local):
        pts = [
            Vector(*g.ap(M, (-hx, y_local, 0.0))),
            Vector(*g.ap(M, (hx, y_local, 0.0))),
            Vector(*g.ap(M, (hx, y_local, -web_t))),
            Vector(*g.ap(M, (-hx, y_local, -web_t))),
        ]
        return Wire(Polyline(*pts, close=True).edges())

    return Solid.loft([sec_wire(M0, hy - web_in), sec_wire(M1, -hy + web_in)], ruled=True)


def build_key_well():
    """24 key tiles + 18 row webs + 5 column webs (with clean MX switch cut-outs)."""
    parts = []
    for c in range(g.ncols):
        for r in range(g.nrows):
            tile = Box(g.mount_w, g.mount_h, g.plate_t, align=(Align.CENTER, Align.CENTER, Align.MAX))
            parts.append(tile.moved(loc(g.key_M(c, r))))
    for c in range(g.ncols):
        for r in range(g.nrows - 1):
            parts.append(_row_web_solid(c, r))
    for c in range(g.ncols - 1):
        parts.append(_col_web_solid(c))

    kw = parts[0].fuse(*parts[1:])
    return _par_cut(kw, build_key_cuts())


# ================================================================ stick pad helpers
def pad_rect_face(inset=0.0):
    w = (g.pad_x[1] - g.pad_x[0]) - 2.0 * inset
    h = (g.pad_y[1] - g.pad_y[0]) - 2.0 * inset
    cx = (g.pad_x[0] + g.pad_x[1]) / 2.0
    cy_ = (g.pad_y[0] + g.pad_y[1]) / 2.0
    rc = g.pad_cr - inset
    if rc > 0.01:
        return RectangleRounded(w, h, rc).moved(Location((cx, cy_)))
    return Polygon(
        (g.pad_x[0] + inset, g.pad_y[0] + inset),
        (g.pad_x[1] - inset, g.pad_y[0] + inset),
        (g.pad_x[1] - inset, g.pad_y[1] - inset),
        (g.pad_x[0] + inset, g.pad_y[1] - inset),
        align=None,
    )


def build_pad_frame():
    w = g.pad_x[1] - g.pad_x[0]
    h = g.pad_y[1] - g.pad_y[0]
    cx = (g.pad_x[0] + g.pad_x[1]) / 2.0
    cy_ = (g.pad_y[0] + g.pad_y[1]) / 2.0
    s = Box(w, h, g.pad_frame_t, align=(Align.CENTER, Align.CENTER, Align.MAX)).moved(Location((cx, cy_, 0.0)))
    for c in g.pad_screws:
        px, py = g.pad_screw_pos(c)
        s = s + Cylinder(5.5 / 2.0, 4.0 + EPS, align=(Align.CENTER, Align.CENTER, Align.MAX)).moved(
            Location((px, py, -g.pad_frame_t + EPS))
        )
    return s.moved(loc(g.PAD_M))


def build_pad_cuts(pocket_up=2.0):
    """Stick plate pocket, central through-opening, and 4 M2 mounting holes.

    Bounded upward by pocket_up so it cleanly clears the tilted pocket without slicing
    into the tight outer rim wall.
    """
    pocket = extrude(pad_rect_face(g.rim).moved(Location((0, 0, -g.pad_t))), g.pad_t + pocket_up)
    z_thru = g.z_low - 2.0
    thru = extrude(pad_rect_face(g.rim + g.ledge).moved(Location((0, 0, z_thru))), -z_thru + EPS)
    for c in g.pad_screws:
        px, py = g.pad_screw_pos(c)
        thru = thru - Cylinder(5.5 / 2.0, -z_thru + 2.0, align=(Align.CENTER, Align.CENTER, Align.MIN)).moved(
            Location((px, py, z_thru - 0.5))
        )
    cuts = pocket + thru
    for c in g.pad_screws:
        px, py = g.pad_screw_pos(c)
        cuts = cuts + Cylinder(1.8 / 2.0, g.pad_frame_t + 5.0, align=(Align.CENTER, Align.CENTER, Align.MAX)).moved(
            Location((px, py, 0.5))
        )
    return cuts.moved(loc(g.PAD_M))


def build_key_cuts():
    cuts = None
    for c in range(g.ncols):
        for r in range(g.nrows):
            h_thru = Box(g.switch_hole, g.switch_hole, g.plate_t + 4.0, align=(Align.CENTER, Align.CENTER, Align.CENTER))
            h_rel = Box(g.relief, g.relief, g.plate_t - g.clip_t + 2.0, align=(Align.CENTER, Align.CENTER, Align.MAX)).moved(
                Location((0, 0, -g.clip_t))
            )
            kc_sol = (h_thru + h_rel).moved(loc(g.key_M(c, r)))
            cuts = kc_sol if cuts is None else cuts + kc_sol
    return cuts


def build_outer_sw_cuts():
    """Disjoint relief+through-hole cuts for perimeter keys that tilt inward over deck underside."""
    sw_z0 = -(g.sw_body + g.sw_pins + 2.0)
    solids = []
    for c in range(g.ncols):
        for r in range(g.nrows):
            if r == g.LR or c == g.LC or (c == 0 and r == 0):
                b_rel = Box(g.relief, g.relief, -g.clip_t - sw_z0, align=(Align.CENTER, Align.CENTER, Align.MIN)).moved(
                    Location((0, 0, sw_z0))
                )
                b_thru = Box(g.switch_hole, g.switch_hole, g.plate_t + 3.0, align=(Align.CENTER, Align.CENTER, Align.CENTER))
                solids.append((b_rel + b_thru).moved(loc(g.key_M(c, r))))
    return Compound(children=solids)


def build_usb_cut(usb_out):
    """USB-C opening with 1.0 mm outer chamfer (exact body.scad dimensions)."""
    cx = g.mcu_x + g.usb_dx
    cz = g.usb_z
    y0 = g.mcu_back - 1.0
    usb_ch = 1.0
    p1 = Plane(origin=(cx, y0, cz), x_dir=(1, 0, 0), z_dir=(0, 1, 0))
    main_cut = extrude(RectangleRounded(g.usb_w, g.usb_h, 1.5), (usb_out - g.mcu_back) + 3.0).moved(Location(p1))

    p_ch1 = Plane(origin=(cx, usb_out - usb_ch, cz), x_dir=(1, 0, 0), z_dir=(0, 1, 0))
    p_ch2 = Plane(origin=(cx, usb_out + 1.0, cz), x_dir=(1, 0, 0), z_dir=(0, 1, 0))
    w1 = RectangleRounded(g.usb_w, g.usb_h, 1.5).face().outer_wire().moved(Location(p_ch1))
    w2 = (
        RectangleRounded(g.usb_w + 2.0 * usb_ch, g.usb_h + 2.0 * usb_ch, 1.5 + usb_ch)
        .face()
        .outer_wire()
        .moved(Location(p_ch2))
    )
    ch_solid = Solid.loft([w1, w2], ruled=True)
    return main_cut + ch_solid


# ================================================================ full build
def build_all():
    t0 = time.time()
    geom = compute_shell_geometry()
    bosses_pts = geom["all_boss"]
    print(
        f"Rim math ready ({time.time() - t0:.2f}s): perimeter={geom['LT']:.0f} mm, usb_out={geom['usb_out']:.2f}"
    )

    out2d, in2d = build_floor_outlines(geom)
    in2d_cradle = offset(in2d, -0.3)
    if hasattr(in2d_cradle, "faces"):
        in2d_cradle = max(in2d_cradle.faces(), key=lambda f: f.area)
    boss_clip_2d = offset(out2d, -0.5)
    if hasattr(boss_clip_2d, "faces"):
        boss_clip_2d = max(boss_clip_2d.faces(), key=lambda f: f.area)

    # Pre-cut each component on its own simple B-rep before merging!
    deck = build_deck(geom)
    print(f"Top deck ({time.time() - t0:.2f}s): valid={deck.is_valid}, solids={len(deck.solids())}, vol={deck.volume:.0f}")
    geom["ZS"] = deck_crest_z(deck, geom)
    print(f"Rim crest ({time.time() - t0:.2f}s): z=[{geom['ZS'].min():.1f}, {geom['ZS'].max():.1f}]")
    rim = build_rim_wall(geom)
    rim_cut = _par_cut(rim, build_usb_cut(geom["usb_out"]))
    print(f"Rim wall + USB ({time.time() - t0:.2f}s): valid={rim_cut.is_valid}, solids={len(rim_cut.solids())}, vol={rim_cut.volume:.0f}")

    pad_cuts = build_pad_cuts(pocket_up=pad_sink + pod_round / 4.0 + 6.0)
    deck = _par_cut(deck, pad_cuts)
    pf_cut = _par_cut(build_pad_frame(), pad_cuts)
    print(f"Stick pod ({time.time() - t0:.2f}s): valid={pf_cut.is_valid}, solids={len(pf_cut.solids())}, vol={pf_cut.volume:.0f}")

    kw_cut = build_key_well()
    print(f"Key well ({time.time() - t0:.2f}s): valid={kw_cut.is_valid}, solids={len(kw_cut.solids())}, vol={kw_cut.volume:.0f}")

    boss_clip = extrude(boss_clip_2d, boss_h + 2.0).moved(Location((0, 0, -1.0)))
    boss_solids = None
    boss_holes = None
    for bx, by in bosses_pts:
        b = Cylinder(boss_d / 2.0, boss_h, align=(Align.CENTER, Align.CENTER, Align.MIN)).moved(Location((bx, by, 0.0)))
        h = Cylinder(boss_hole / 2.0, boss_h, align=(Align.CENTER, Align.CENTER, Align.MIN)).moved(Location((bx, by, -1.0)))
        boss_solids = b if boss_solids is None else boss_solids + b
        boss_holes = h if boss_holes is None else boss_holes + h
    bosses_cut = _par_cut(boss_solids & boss_clip, boss_holes)

    # Fuse the small flat parts first (deck bands, key well, stick pod), then the rim, then bosses
    top = _par_fuse(_par_fuse(deck, kw_cut), pf_cut)
    case = _par_fuse(rim_cut, top)
    # guard: a failed OCCT fuse can silently drop the deck (still 'valid', but ~30k mm3 short)
    v_parts = rim_cut.volume + top.volume
    if len(case.solids()) != 1 or case.volume < 0.95 * v_parts - 3000.0:
        raise RuntimeError(
            f"FAIL: rim+deck fuse lost material (solids={len(case.solids())}, "
            f"vol={case.volume:.0f}, parts={v_parts:.0f})"
        )
    case = _par_fuse(case, bosses_cut)
    case = _par_cut(case, build_outer_sw_cuts())

    # Only trim at z = 0 if anything protrudes below the table plane
    if case.bounding_box().min.Z < -1e-3:
        floor_cut = Box(BIG, BIG, 100.0, align=(Align.CENTER, Align.CENTER, Align.MAX))
        case = _par_cut(case, floor_cut)

    print(f"Final case ({time.time() - t0:.2f}s): valid={case.is_valid}, solids={len(case.solids())}, vol={case.volume:.0f}")
    if not case.is_valid or len(case.solids()) != 1 or case.volume < 100000.0:
        raise RuntimeError(f"FAIL: final case invalid or too small (vol={case.volume:.0f})")

    # ---------------------------------------------------------------- bottom plate
    bot_plate = extrude(out2d, bottom_t).moved(Location((0, 0, -bottom_t)))

    # MCU cradle (exact body.scad dimensions)
    x0 = g.mcu_x - g.mcu_w / 2.0 - g.mcu_clear
    x1 = g.mcu_x + g.mcu_w / 2.0 + g.mcu_clear
    y0 = g.mcu_y0 - g.mcu_clear
    hh = g.mcu_standoff + g.mcu_board_t + 0.6
    mcu_wall = Box(x1 - x0 + 2.4, g.mcu_back - y0 + 1.2, hh, align=(Align.MIN, Align.MIN, Align.MIN)).moved(
        Location((x0 - 1.2, y0 - 1.2, 0.0))
    ) - Box(x1 - x0, g.mcu_l + 5.0, hh + 2.0, align=(Align.MIN, Align.MIN, Align.MIN)).moved(
        Location((x0, y0, -1.0))
    )
    mcu_stand = (
        Box(2.0, g.mcu_back - y0, g.mcu_standoff, align=(Align.MIN, Align.MIN, Align.MIN)).moved(Location((x0, y0, 0.0)))
        + Box(2.0, g.mcu_back - y0, g.mcu_standoff, align=(Align.MIN, Align.MIN, Align.MIN)).moved(
            Location((x1 - 2.0, y0, 0.0))
        )
        + Box(x1 - x0, 2.0, g.mcu_standoff, align=(Align.MIN, Align.MIN, Align.MIN)).moved(Location((x0, y0, 0.0)))
    )
    cradle_clip = extrude(in2d_cradle, 50.0)
    mcu_cradle = (mcu_wall + mcu_stand) & cradle_clip

    # Battery cradle (exact body.scad dimensions)
    r = g.bore_d / 2.0
    rail_w, rail_h = g.bat_rail
    bat_rails = (
        Box(rail_w, g.bat_back - g.bat_front, rail_h, align=(Align.MIN, Align.MIN, Align.MIN)).moved(
            Location((g.bat_x - r - rail_w, g.bat_front, 0.0))
        )
        + Box(rail_w, g.bat_back - g.bat_front, rail_h, align=(Align.MIN, Align.MIN, Align.MIN)).moved(
            Location((g.bat_x + r, g.bat_front, 0.0))
        )
        + Box(g.bore_d + 2.0 * rail_w, g.bat_end_t + 0.8, g.bat_z + 6.0, align=(Align.MIN, Align.MIN, Align.MIN)).moved(
            Location((g.bat_x - r - rail_w, g.bat_front, 0.0))
        )
        + Box(g.bore_d + 2.0 * rail_w, g.bat_end_t + 0.8, g.bat_z + 6.0, align=(Align.MIN, Align.MIN, Align.MIN)).moved(
            Location((g.bat_x - r - rail_w, g.bat_in1 - 0.8, 0.0))
        )
    )
    bat_pockets = (
        Box(12.5, 0.8 + EPS, 12.5, align=(Align.MIN, Align.MIN, Align.MIN)).moved(
            Location((g.bat_x - 6.25, g.bat_in0 - 0.8, g.bat_z - 6.25))
        )
        + Box(6.0, g.bat_end_t + 2.0, 1.2, align=(Align.MIN, Align.MIN, Align.MIN)).moved(
            Location((g.bat_x - 3.0, g.bat_front - 1.0, g.bat_z - 5.0))
        )
        + Box(12.5, 0.8 + EPS, 12.5, align=(Align.MIN, Align.MIN, Align.MIN)).moved(
            Location((g.bat_x - 6.25, g.bat_in1 - EPS, g.bat_z - 6.25))
        )
        + Box(6.0, g.bat_end_t + 2.0, 1.2, align=(Align.MIN, Align.MIN, Align.MIN)).moved(
            Location((g.bat_x - 3.0, g.bat_in1 - 1.0, g.bat_z - 5.0))
        )
    )
    bat_cradle = (bat_rails - bat_pockets) & cradle_clip

    bottom = bot_plate + mcu_cradle + bat_cradle

    # Countersunk M2 screw holes (4.00 mm at z=0, 2.30 mm through-hole)
    for bx, by in bosses_pts:
        sh = Cylinder(screw_d / 2.0, bottom_t + 2.0, align=(Align.CENTER, Align.CENTER, Align.MIN)).moved(
            Location((bx, by, -bottom_t - 1.0))
        )
        cs_h = (head_d + 2.0 - screw_d) / 2.0 + 0.1
        cs = Cone(
            bottom_radius=(head_d + 2.0) / 2.0,
            top_radius=(screw_d - 0.2) / 2.0,
            height=cs_h,
            align=(Align.CENTER, Align.CENTER, Align.MIN),
        ).moved(Location((bx, by, -bottom_t - 1.0)))
        bottom = bottom - sh - cs

    bottom = bottom.clean()
    print(
        f"Final bottom ({time.time() - t0:.2f}s): valid={bottom.is_valid}, "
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
