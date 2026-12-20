"""Case and bottom plate of the game pad (left half), build123d version.

Ports the sculpted organic shell, blended B-spline top deck, curved key well,
thumb stick pod, break-out socket supports, and matching bottom plate from
goal_cad/body.scad using clean OpenCascade B-rep geometry.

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
from nanocct.BRep import BRep_Tool
from nanocct.BRepBuilderAPI import (
    BRepBuilderAPI_MakeEdge,
    BRepBuilderAPI_MakeFace,
    BRepBuilderAPI_MakeSolid,
    BRepBuilderAPI_MakeWire,
    BRepBuilderAPI_Sewing,
)
from nanocct.BRepLib import BRepLib
from nanocct.BRepOffsetAPI import BRepOffsetAPI_ThruSections
from nanocct.Geom import Geom_Plane
from nanocct.GeomAbs import GeomAbs_C2
from nanocct.GeomAPI import GeomAPI_PointsToBSplineSurface
from nanocct.GeomProjLib import GeomProjLib
from nanocct.gp import gp_Dir, gp_Pln, gp_Pnt
from nanocct.NCollection import NCollection_Array2__double
from nanocct.ShapeFix import ShapeFix_Face
from nanocct.TopAbs import TopAbs_REVERSED

import geometry as g

BIG = 400.0
EPS = 0.01

# ---------------------------------------------------------------- shell parameters (from body.scad)
shell_r = 2.5       # radius of the round top edge of the case; wall thickness = 2 * shell_r
bot_ch = 0.8        # chamfer on the bottom outer edge of the walls
rim_rise = 0.0      # rim crest height offset above nearest plate edge
rim_sigma = 16.0    # Gaussian smoothing length along the rim (mm)
deck_t = 4.0        # top skin vertical thickness (mm)
deck_step = 0.4     # top skin meets key tiles & stick plate this far under their top
deck_res = 3.0      # B-spline grid spacing for the top skin (mm)
crest_in = 0.5      # top skin runs into the round rim this far inside the crest
crest_drop = 0.2    # slight drop so deck intersects rim transversally (no grazing tangency)
cap_box = (20.0, 20.0, 1.5)  # free space over each key
fillet_in = 40.0    # concave corner closing disc radius (mm)
ray_n = 360         # rim path ray samples (1 per degree)
wall_clear = 0.5    # inner wall face extra clearance
rim_loft_n = 90     # number of cross-section stations for smooth B-rep rim loft

web_t = g.plate_t
post_in = 0.4
post_dn = 0.5
web_in = 0.4
ps = 0.1

# ---------------------------------------------------------------- break-out socket supports
socket_support = True
ss_t = 0.6          # switch socket support sheet thickness
ss_t_stick = 0.49   # stick opening support sheet (sits in [-pad_t - 0.49, -pad_t], clear of z_mtop=-2.5)
ss_gap = 0.3        # gap between sheet and opening
ss_tab = 1.2        # tab width (one tab in the middle of each side)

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


def vK(c, r, p, d, ins=post_in, dn=post_dn):
    M = g.key_M(c, r)
    is_str = isinstance(p, str)
    q = kc(p) if is_str else p
    iy = ins if is_str else 0.0
    top = g.ap(M, (q[0], q[1], 0.0))
    px = q[0] - _sign(q[0]) * ins
    py = q[1] - _sign(q[1]) * iy
    pt_top = g.ap(M, (px, py, -dn))
    pt_bot = g.ap(M, (px, py, -dn - web_t))
    return (top, pt_top, pt_bot, kreach(M, q, d), 0)


def vP(corner):
    q = pc(corner)
    mx = (g.pad_x[0] + g.pad_x[1]) / 2.0
    my = (g.pad_y[0] + g.pad_y[1]) / 2.0
    top = g.ap(g.PAD_M, (q[0], q[1], 0.0))
    px = q[0] - _sign(q[0] - mx) * post_in
    py = q[1] - _sign(q[1] - my) * post_in
    pt_top = g.ap(g.PAD_M, (px, py, -post_dn))
    pt_bot = g.ap(g.PAD_M, (px, py, -post_dn - web_t))
    return (top, pt_top, pt_bot, g.wall_xy_old, 1)


def col_edge(c, s):
    ks = ("br", "tr") if s > 0 else ("bl", "tl")
    return [(c, r, k) for r in range(g.nrows) for k in ks]


def cy(q):
    p = kc(q[2])
    return float(g.ap(g.key_M(q[0], q[1]), (p[0], p[1], 0.0))[1])


def row_at(c, x, yw):
    ds = [abs(float(g.ap(g.key_M(c, r), (x, 0.0, 0.0))[1]) - yw) for r in range(g.nrows)]
    return int(np.argmin(ds))


def vE(c, s, yw, ins=post_in, dn=post_dn):
    x = s * kc("tr")[0]
    r = row_at(c, x, yw)
    M = g.key_M(c, r)
    A = float(g.ap(M, (x, 0.0, 0.0))[1])
    B = float(g.ap(M, (x, 1.0, 0.0))[1]) - A
    return vK(c, r, (x, (yw - A) / B), (s, 0), ins, dn)


def web_dn(h):
    if h <= 1.0:
        return min(g.plate_t - 0.5, (-h - 4.0) / 2.0) if h < -4.0 else 0.0
    return min(g.plate_t - 0.5, h - 1.0)


def back_step(c):
    yc = cy((c, g.LR, "tr"))
    yn = cy((c + 1, g.LR, "tl"))
    if yn > yc + 0.01:
        res = [vE(c + 1, -1, yc)]
        res += [vK(q[0], q[1], q[2], (-1, 0)) for q in col_edge(c + 1, -1) if yc + 0.01 < cy(q) < yn - 0.01]
        return res
    if yc > yn + 0.01:
        res = [vK(q[0], q[1], q[2], (1, 0)) for q in reversed(col_edge(c, 1)) if yn + 0.01 < cy(q) < yc - 0.01]
        res.append(vE(c, 1, yn))
        return res
    return []


def front_step(c):
    a = cy((c + 1, 0, "bl"))
    b = cy((c, 0, "br"))
    if b < a - 0.01:
        res = [vE(c, 1, a)]
        res += [vK(q[0], q[1], q[2], (1, 0)) for q in reversed(col_edge(c, 1)) if b + 0.01 < cy(q) < a - 0.01]
        return res
    if a < b - 0.01:
        res = [vK(q[0], q[1], q[2], (-1, 0)) for q in col_edge(c + 1, -1) if a + 0.01 < cy(q) < b - 0.01]
        res.append(vE(c + 1, -1, b))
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
    """Port of body.scad CP2, ZS, WK2, PD2, KSEG, PSEG, CSEG, all_boss, usb_out."""
    bcorner = compute_bcorner()

    # boundary list (used for boss_at indices)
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

    # BC_top
    p_bc = g.ap(g.key_M(g.LC, g.LR), (bcorner[0], bcorner[1], 0.0))
    z_bc = float(g.ap(g.key_M(g.LC, g.LR), (*kc("tr"), 0.0))[2])
    BC_top = np.array([p_bc[0], p_bc[1], z_bc])
    bc_reach = max(
        vK(g.LC, g.LR, bcorner, (0, 1))[3],
        vK(g.LC, g.LR, bcorner, (1, 0))[3],
    )

    # V_raw (clockwise)
    V_raw = []
    for r in range(g.nrows):
        V_raw.append(vK(0, r, "bl", (-1, 0)))
        V_raw.append(vK(0, r, "tl", (-1, 0)))
    for c in range(g.ncols):
        V_raw.append(vK(c, g.LR, "tl", (0, 1)))
        V_raw.append(vK(c, g.LR, "tr", (0, 1)))
        if c < g.LC:
            V_raw.extend(back_step(c))
    V_raw.append((BC_top, BC_top, BC_top - np.array([0, 0, web_t]), bc_reach, 0))
    for r in range(g.LR, 0, -1):
        V_raw.append(vK(g.LC, r, "br", (1, 0)))
        V_raw.append(vK(g.LC, r - 1, "tr", (1, 0)))
    for k in ("tr", "br", "bl", "tl"):
        V_raw.append(vP(k))
    V_raw.append(vK(g.LC - 1, 0, "bl", (0, -1)))
    for c in range(g.LC - 2, -1, -1):
        V_raw.extend(front_step(c))
        V_raw.append(vK(c, 0, "br", (0, -1)))
        V_raw.append(vK(c, 0, "bl", (0, -1)))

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
    WK = np.array([WK_raw[i][0] for i in range(n_wk) if np.linalg.norm(WK_raw[i][0] - WK_raw[(i + 1) % n_wk][0]) > 0.01])
    PD = np.array([g.ap(g.PAD_M, (*pc(k), 0.0)) for k in ("tr", "br", "bl", "tl")])
    WK2 = WK[:, :2]
    PD2 = PD[:, :2]

    # Deduplicate V
    n_vr = len(V_raw)
    V = []
    for i in range(n_vr):
        if np.linalg.norm(V_raw[i][0] - V_raw[(i + 1) % n_vr][0]) > 0.01:
            prev = V_raw[(i + n_vr - 1) % n_vr]
            reach = max(V_raw[i][3], prev[3]) if np.linalg.norm(V_raw[i][0] - prev[0]) < 0.01 else V_raw[i][3]
            V.append((V_raw[i][0], reach, V_raw[i][4]))
    NV = len(V)
    V2 = np.array([v[0][:2] for v in V])
    SR = np.array([max(V[k][1], V[(k + 1) % NV][1]) + wall_clear + shell_r for k in range(NV)])

    # Ray-sampled morphological closing for CP2
    CEN = V2.mean(axis=0)
    angles = np.radians(-360.0 * np.arange(ray_n) / ray_n)
    U = np.stack([np.cos(angles), np.sin(angles)], axis=1)  # (ray_n, 2)

    def rfar_all(g_off):
        # Compute far hit of every ray u in U with every segment k grown by SR[k] + g_off
        best = np.full(ray_n, -1e9, dtype=float)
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
            # Circle hits at endpoints a and b
            for w in (wa, wb):
                bv = U @ w
                q = bv * bv - (float(np.dot(w, w)) - r * r)
                valid = q >= 0.0
                t = np.where(valid, -bv + np.sqrt(np.maximum(q, 0.0)), -1e9)
                best = np.maximum(best, t)
            # Line hits on both sides s = -1, +1
            un = U @ n
            wn = float(np.dot(wa, n))
            valid_un = np.abs(un) >= 1e-9
            safe_un = np.where(valid_un, un, 1.0)
            for s in (-1.0, 1.0):
                t = (s * r - wn) / safe_un
                # h = (wa + u * t) . d
                h = float(np.dot(wa, d)) + (U @ d) * t
                ok = valid_un & (h >= 0.0) & (h <= L)
                best = np.maximum(best, np.where(ok, t, -1e9))
        return best

    RA = rfar_all(0.0)
    RB = rfar_all(fillet_in)
    PB = CEN[None, :] + U * RB[:, None]  # (ray_n, 2)

    # Erode RB by fillet_in using +/- 60 ray window
    t_erode = RB - fillet_in
    idx_base = np.arange(ray_n)[:, None]
    offsets = np.arange(-60, 61)[None, :]
    win_idx = (idx_base + offsets) % ray_n  # (ray_n, 121)
    PB_win = PB[win_idx]  # (ray_n, 121, 2)
    for _ in range(12):
        pts = CEN[None, :] + U * t_erode[:, None]  # (ray_n, 2)
        dists = np.linalg.norm(pts[:, None, :] - PB_win, axis=2)  # (ray_n, 121)
        dmin = dists.min(axis=1)
        dt = fillet_in - dmin
        active = dt >= 0.01
        if not np.any(active):
            break
        t_erode = np.where(active, t_erode - dt, t_erode)

    CP2 = CEN[None, :] + U * np.maximum(RA, t_erode)[:, None]  # (ray_n, 2)
    NC = ray_n

    # Arc lengths around CP2
    diffs = np.roll(CP2, -1, axis=0) - CP2
    seg_lens = np.linalg.norm(diffs, axis=1)
    CS = np.concatenate([[0.0], np.cumsum(seg_lens[:-1])])
    LT = float(seg_lens.sum())

    # Outward normals at each CP2 point
    prev_p = np.roll(CP2, 1, axis=0)
    next_p = np.roll(CP2, -1, axis=0)
    tang = next_p - prev_p
    CNORM = np.stack([-tang[:, 1], tang[:, 0]], axis=1)
    CNORM /= np.linalg.norm(CNORM, axis=1, keepdims=True)

    # Segment lists for near_z
    def loop_segs(P, dz=0.0):
        P_shift = P.copy()
        P_shift[:, 2] += dz
        nxt = np.roll(P_shift, -1, axis=0)
        L = np.hypot(nxt[:, 0] - P_shift[:, 0], nxt[:, 1] - P_shift[:, 1])
        keep = L > 1e-4
        return P_shift[keep], nxt[keep]

    WK_A, WK_B = loop_segs(WK, 0.0)
    PD_A, PD_B = loop_segs(PD, 0.0)

    def near_z_batch(pts2d, seg_a, seg_b):
        """Vectorized port of body.scad near_z(p, S).
        pts2d: (M, 2), seg_a/seg_b: (K, 3) -> (z_soft (M,), d_min (M,))
        """
        dx = seg_b[:, 0] - seg_a[:, 0]
        dy = seg_b[:, 1] - seg_a[:, 1]
        L = np.hypot(dx, dy)
        ux = dx / L
        uy = dy / L
        az = seg_a[:, 2]
        dz_dL = (seg_b[:, 2] - az) / L

        # Broadcast (M, 1) against (1, K)
        px = seg_a[None, :, 0] - pts2d[:, 0:1]
        py = seg_a[None, :, 1] - pts2d[:, 1:2]
        t0 = px * ux[None, :] + py * uy[None, :]
        t1 = t0 + L[None, :]
        cross = ux[None, :] * py - uy[None, :] * px
        hh = np.maximum(1e-6, cross * cross)
        r0 = np.sqrt(hh + t0 * t0)
        r1 = np.sqrt(hh + t1 * t1)
        W = (t1 / r1 - t0 / r0) / hh
        T_val = 1.0 / r0 - 1.0 / r1
        WZ = az[None, :] * W + dz_dL[None, :] * (T_val - t0 * W)
        dist = np.where(t0 > 0.0, r0, np.where(t1 < 0.0, r1, np.sqrt(hh)))
        z_soft = WZ.sum(axis=1) / W.sum(axis=1)
        d_min = dist.min(axis=1)
        return z_soft, d_min

    # Raw rim height ZL
    zk, dk = near_z_batch(CP2, WK_A, WK_B)
    zp, dp = near_z_batch(CP2, PD_A, PD_B)
    wk_w = 1.0 / (dk * dk + 1e-6)
    wp_w = 1.0 / (dp * dp + 1e-6)
    ZL = (wk_w * zk + wp_w * zp) / (wk_w + wp_w)

    # Gaussian-smoothed rim height ZS
    CW = 0.5 * (seg_lens + np.roll(seg_lens, 1)) + 0.01
    cdiff = np.abs(CS[:, None] - CS[None, :])
    cdist = np.minimum(cdiff, LT - cdiff)
    W_gauss = np.where(cdist > 3.0 * rim_sigma, 0.0, CW[None, :] * np.exp(-(cdist * cdist) / (2.0 * rim_sigma * rim_sigma)))
    ZS = (W_gauss @ ZL) / W_gauss.sum(axis=1) + rim_rise

    # Deck boundary segments
    KSEG_A, KSEG_B = loop_segs(WK, -deck_step)
    PSEG_A, PSEG_B = loop_segs(PD, -deck_step)
    crl_idx = np.arange(0, NC, 2)
    crl_xy = CP2[crl_idx] - CNORM[crl_idx] * crest_in
    crl_z = ZS[crl_idx] - shell_r + math.sqrt(shell_r * shell_r - crest_in * crest_in) - crest_drop
    CRL = np.column_stack([crl_xy, crl_z])
    CSEG_A, CSEG_B = loop_segs(CRL, 0.0)

    # Boss positions (exact port of body.scad boss_pos)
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
        "ZS": ZS,
        "LT": LT,
        "WK2": WK2,
        "PD2": PD2,
        "KSEG": (KSEG_A, KSEG_B),
        "PSEG": (PSEG_A, PSEG_B),
        "CSEG": (CSEG_A, CSEG_B),
        "near_z_batch": near_z_batch,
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
    deck_out_pts = cp - cn * crest_in
    return _spline_face_2d(out_pts), _spline_face_2d(in_pts), _spline_face_2d(deck_out_pts)


# ================================================================ swept rim wall
def build_rim_wall(geom):
    """Single smooth B-rep solid swept along CP2 with shell_r top arc & bot_ch chamfer."""
    idx = np.linspace(0, ray_n, rim_loft_n, endpoint=False).astype(int)
    CP2 = geom["CP2"]
    CNORM = geom["CNORM"]
    ZS = geom["ZS"]

    wires = []
    for k in range(rim_loft_n + 1):
        j = int(idx[k % rim_loft_n])
        cx, cy_ = float(CP2[j, 0]), float(CP2[j, 1])
        nx, ny = float(CNORM[j, 0]), float(CNORM[j, 1])
        zc = float(ZS[j]) - shell_r

        def pt(px, pz):
            return Vector(cx + nx * px, cy_ + ny * px, pz)

        p0 = pt(-shell_r, 0.0)
        p1 = pt(shell_r - bot_ch, 0.0)
        p2 = pt(shell_r, bot_ch)
        p3 = pt(shell_r, zc)
        p4 = pt(0.0, zc + shell_r)
        p5 = pt(-shell_r, zc)
        edges = [
            Edge.make_line(p0, p1),
            Edge.make_line(p1, p2),
            Edge.make_line(p2, p3),
            Edge.make_three_point_arc(p3, p4, p5),
            Edge.make_line(p5, p0),
        ]
        wires.append(Wire(edges))

    mid = rim_loft_n // 2
    sewer = BRepBuilderAPI_Sewing(1e-3)
    for seg in (wires[: mid + 1], wires[mid:]):
        ts = BRepOffsetAPI_ThruSections(False, False)
        ts.CheckCompatibility(False)
        for w in seg:
            ts.AddWire(w.wrapped)
        ts.Build()
        for f in Shape.cast(ts.Shape()).faces():
            sewer.Add(f.wrapped)
    sewer.Perform()
    sewn_shell = Shape.cast(sewer.SewedShape())
    sol_raw = BRepBuilderAPI_MakeSolid(sewn_shell.wrapped).Solid()
    BRepLib.OrientClosedSolid_s(sol_raw)
    return Solid(sol_raw)


# ================================================================ smooth B-spline top deck
def _cap_limit_batch(pts2d):
    """Vectorized port of body.scad cap_limit(p) for all (M, 2) points."""
    M = pts2d.shape[0]
    p3 = np.zeros((M, 3), dtype=float)
    p3[:, :2] = pts2d
    best = np.full(M, 1e9, dtype=float)

    hx, hy, z_lo = cap_box[0] / 2.0, cap_box[1] / 2.0, cap_box[2]
    z_hi = 16.0

    for c in range(g.ncols):
        for r in range(g.nrows):
            KM = g.key_M(c, r)
            R = KM[:3, :3].T  # inverse rotation
            t = KM[:3, 3]
            q0 = (p3 - t[None, :]) @ R.T  # (M, 3)
            qa = R[:, 2]  # (3,)

            lo = np.full(M, -1e9, dtype=float)
            hi = np.full(M, 1e9, dtype=float)
            for axis_i, (a_lo, a_hi) in enumerate(((-hx, hx), (-hy, hy), (z_lo, z_hi))):
                b = qa[axis_i]
                a = q0[:, axis_i]
                if abs(b) < 1e-9:
                    ok = (a >= a_lo) & (a <= a_hi)
                    lo = np.where(ok, lo, 1.0)
                    hi = np.where(ok, hi, -1.0)
                else:
                    z1 = (a_lo - a) / b
                    z2 = (a_hi - a) / b
                    lo = np.maximum(lo, np.minimum(z1, z2))
                    hi = np.minimum(hi, np.maximum(z1, z2))
            hit = lo < hi
            best = np.minimum(best, np.where(hit, lo, 1e9))

    return best - 0.3


def build_deck(geom, deck_out_2d):
    """Smooth C2 B-spline top skin between the key well, stick pad, and rim.

    Uses GeomAPI_PointsToBSplineSurface(Z, x0, dx, y0, dy) where S(u, v) = (u, v, Z(u, v)),
    so the 2D deck mask wires lift directly to exact pcurves on the B-spline surface with
    zero NURBS-NURBS boolean intersections.
    """
    CP2 = geom["CP2"]
    x0 = float(CP2[:, 0].min()) - 4.0
    x1 = float(CP2[:, 0].max()) + 4.0
    y0 = float(CP2[:, 1].min()) - 4.0
    y1 = float(CP2[:, 1].max()) + 4.0

    nx = int(math.ceil((x1 - x0) / deck_res)) + 1
    ny = int(math.ceil((y1 - y0) / deck_res)) + 1
    dx = (x1 - x0) / (nx - 1)
    dy = (y1 - y0) / (ny - 1)
    xs = np.linspace(x0, x1, nx)
    ys = np.linspace(y0, y1, ny)
    XX, YY = np.meshgrid(xs, ys, indexing="ij")
    pts2d = np.column_stack([XX.ravel(), YY.ravel()])

    near_z_batch = geom["near_z_batch"]
    zk, dk = near_z_batch(pts2d, *geom["KSEG"])
    zp, dp = near_z_batch(pts2d, *geom["PSEG"])
    zc, dc = near_z_batch(pts2d, *geom["CSEG"])

    wk = 1.0 / (dk * dk + 1e-6)
    wp = 1.0 / (dp * dp + 1e-6)
    wc = 1.0 / (dc * dc + 1e-6)
    z_deck = (wk * zk + wp * zp + wc * zc) / (wk + wp + wc)
    z_cap = _cap_limit_batch(pts2d)
    Z = np.minimum(z_deck, z_cap).reshape(nx, ny)

    arr = NCollection_Array2__double(1, nx, 1, ny)
    for i in range(nx):
        for j in range(ny):
            arr.SetValue(i + 1, j + 1, float(Z[i, j]))
    surf = GeomAPI_PointsToBSplineSurface(arr, x0, dx, y0, dy, 3, 5, GeomAbs_C2, 0.05).Surface()

    # Build 2D mask: deck_out_2d - offset(WK2, -web_in) - offset(PD2, -web_in)
    wk_face = Polygon(*[(float(p[0]), float(p[1])) for p in geom["WK2"]], align=None).face()
    pd_face = Polygon(*[(float(p[0]), float(p[1])) for p in geom["PD2"]], align=None).face()
    wk_in = offset(wk_face, -web_in)
    if hasattr(wk_in, "faces"):
        wk_in = max(wk_in.faces(), key=lambda f: f.area)
    pd_in = offset(pd_face, -web_in)
    if hasattr(pd_in, "faces"):
        pd_in = max(pd_in.faces(), key=lambda f: f.area)

    mask_2d = (deck_out_2d - wk_in - pd_in).clean()
    mask_face = mask_2d.faces()[0] if hasattr(mask_2d, "faces") else mask_2d
    flip = mask_face.normal_at(mask_face.center()).Z < 0

    xy_pln = Geom_Plane(gp_Pln(gp_Pnt(0.0, 0.0, 0.0), gp_Dir(0.0, 0.0, 1.0)))

    def lift_wire(w2d, reverse_wire=False):
        mw = BRepBuilderAPI_MakeWire()
        for e in w2d.edges():
            c3d, f_p, l_p = BRep_Tool.Curve_s(e.wrapped)
            c2d = GeomProjLib.Curve2d_s(c3d, f_p, l_p, xy_pln)
            e3d = BRepBuilderAPI_MakeEdge(c2d, surf, f_p, l_p).Edge()
            if e.wrapped.Orientation() == TopAbs_REVERSED:
                e3d.Reverse()
            mw.Add(e3d)
        w3d = mw.Wire()
        if reverse_wire:
            w3d.Reverse()
        BRepLib.BuildCurves3d_s(w3d)
        return w3d

    ow3d = lift_wire(mask_face.outer_wire(), reverse_wire=flip)
    mf = BRepBuilderAPI_MakeFace(surf, ow3d, True)
    for iw in mask_face.inner_wires():
        mf.Add(lift_wire(iw, reverse_wire=flip))
    sff = ShapeFix_Face(mf.Face())
    sff.Perform()
    trimmed_face = Face(sff.Face())
    return extrude(trimmed_face, -deck_t, dir=(0, 0, 1))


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
        # Deduplicate nearly-identical adjacent points
        clean = [pts[0]]
        for p in pts[1:]:
            if np.linalg.norm(p[1] - clean[-1][1]) > 0.02:
                clean.append(p)
        return clean

    L = side(c, 1)
    R = side(c + 1, -1)
    tris = _ladder(L, R)

    faces = []
    # Top and bottom triangulated surfaces
    for a, b, d in tris:
        faces.append(_tri_face(a[1], d[1], b[1]))  # top
        faces.append(_tri_face(a[2], b[2], d[2]))  # bottom
    # Left boundary (along L)
    for i in range(len(L) - 1):
        faces.extend(_quad_tris(L[i][1], L[i + 1][1], L[i + 1][2], L[i][2]))
    # Right boundary (along R)
    for j in range(len(R) - 1):
        faces.extend(_quad_tris(R[j][1], R[j][2], R[j + 1][2], R[j + 1][1]))
    # Front and back caps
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
    """24 key tiles + 18 row webs + 5 column webs."""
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

    return parts[0].fuse(*parts[1:])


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


def build_pad_cuts():
    pocket = extrude(pad_rect_face(g.rim).moved(Location((0, 0, -g.pad_t))), g.pad_t + 10.0)
    z_thru = g.z_low - 5.0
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
            Location((px, py, 0.0))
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


def build_socket_supports():
    """Break-out support sheets in the 24 switch holes and the stick opening."""
    # Switch hole sheet (extends 0.2 mm into the hole walls along the 4 tabs so it fuses cleanly)
    sw_inner = g.switch_hole - 2.0 * ss_gap
    sw_span = g.switch_hole + 0.4
    sw_sheet_local = (
        Box(sw_inner, sw_inner, ss_t, align=(Align.CENTER, Align.CENTER, Align.MIN))
        + Box(sw_span, ss_tab, ss_t, align=(Align.CENTER, Align.CENTER, Align.MIN))
        + Box(ss_tab, sw_span, ss_t, align=(Align.CENTER, Align.CENTER, Align.MIN))
    ).moved(Location((0, 0, -g.clip_t)))

    parts = [sw_sheet_local.moved(loc(g.key_M(c, r))) for c in range(g.ncols) for r in range(g.nrows)]

    # Stick opening sheet (at ledge level, clear of z_mtop = -2.5)
    cx = (g.pad_x[0] + g.pad_x[1]) / 2.0
    cy_ = (g.pad_y[0] + g.pad_y[1]) / 2.0
    w_pad = g.pad_x[1] - g.pad_x[0]
    h_pad = g.pad_y[1] - g.pad_y[0]

    open_face = pad_rect_face(g.rim + g.ledge - 0.2).face()
    inner_face = pad_rect_face(g.rim + g.ledge + ss_gap).face()
    tab_h = Box(w_pad, ss_tab, ss_t_stick, align=(Align.CENTER, Align.CENTER, Align.MIN)).moved(Location((cx, cy_, 0)))
    tab_v = Box(ss_tab, h_pad, ss_t_stick, align=(Align.CENTER, Align.CENTER, Align.MIN)).moved(Location((cx, cy_, 0)))
    open_prism = extrude(open_face, ss_t_stick)
    stick_sheet = extrude(inner_face, ss_t_stick) + ((tab_h + tab_v) & open_prism)
    for c in g.pad_screws:
        px, py = g.pad_screw_pos(c)
        stick_sheet = stick_sheet - Cylinder(
            (5.5 + 2.0 * ss_gap) / 2.0, ss_t_stick + 1.0, align=(Align.CENTER, Align.CENTER, Align.MIN)
        ).moved(Location((px, py, -0.5)))
    stick_sheet = stick_sheet.moved(Location((0, 0, -g.pad_t - ss_t_stick))).moved(loc(g.PAD_M))
    parts.append(stick_sheet)

    out = parts[0]
    for p in parts[1:]:
        out = out + p
    return out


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
    w2 = RectangleRounded(g.usb_w + 2.0 * usb_ch, g.usb_h + 2.0 * usb_ch, 1.5 + usb_ch).face().outer_wire().moved(Location(p_ch2))
    ch_solid = Solid.loft([w1, w2], ruled=True)
    return main_cut + ch_solid


# ================================================================ full build
def build_all():
    t0 = time.time()
    geom = compute_shell_geometry()
    bosses_pts = geom["all_boss"]
    print(
        f"Rim math ready ({time.time() - t0:.2f}s): perimeter={geom['LT']:.0f} mm, "
        f"rim z=[{geom['ZS'].min():.1f}, {geom['ZS'].max():.1f}], usb_out={geom['usb_out']:.2f}"
    )

    out2d, in2d, deck_out_2d = build_floor_outlines(geom)
    in2d_cradle = offset(in2d, -0.3)
    if hasattr(in2d_cradle, "faces"):
        in2d_cradle = max(in2d_cradle.faces(), key=lambda f: f.area)
    boss_clip_2d = offset(out2d, -0.5)
    if hasattr(boss_clip_2d, "faces"):
        boss_clip_2d = max(boss_clip_2d.faces(), key=lambda f: f.area)

    rim = build_rim_wall(geom)
    print(f"Rim wall ({time.time() - t0:.2f}s): valid={rim.is_valid}, solids={len(rim.solids())}, vol={rim.volume:.0f}")

    deck = build_deck(geom, deck_out_2d)
    print(f"Top deck ({time.time() - t0:.2f}s): valid={deck.is_valid}, solids={len(deck.solids())}, vol={deck.volume:.0f}")

    kw = build_key_well()
    print(f"Key well ({time.time() - t0:.2f}s): valid={kw.is_valid}, solids={len(kw.solids())}, vol={kw.volume:.0f}")

    pf = build_pad_frame()

    boss_clip = extrude(boss_clip_2d, boss_h + 2.0).moved(Location((0, 0, -1.0)))
    boss_solids = None
    boss_holes = None
    for bx, by in bosses_pts:
        b = Cylinder(boss_d / 2.0, boss_h, align=(Align.CENTER, Align.CENTER, Align.MIN)).moved(Location((bx, by, 0.0)))
        h = Cylinder(boss_hole / 2.0, boss_h, align=(Align.CENTER, Align.CENTER, Align.MIN)).moved(Location((bx, by, -1.0)))
        boss_solids = b if boss_solids is None else boss_solids + b
        boss_holes = h if boss_holes is None else boss_holes + h

    body = (rim + deck + pf) + kw + (boss_solids & boss_clip)
    print(f"Merged body ({time.time() - t0:.2f}s): valid={body.is_valid}, solids={len(body.solids())}, vol={body.volume:.0f}")

    # Subtract holes/cut-outs & clip cleanly at z = 0
    floor_cut = Box(BIG, BIG, 100.0, align=(Align.CENTER, Align.CENTER, Align.MAX))
    case = body - boss_holes - build_usb_cut(geom["usb_out"]) - build_key_cuts() - build_pad_cuts() - floor_cut

    if socket_support:
        case = case + build_socket_supports()

    print(f"Final case ({time.time() - t0:.2f}s): valid={case.is_valid}, solids={len(case.solids())}, vol={case.volume:.0f}")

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

    # Countersunk screw holes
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
