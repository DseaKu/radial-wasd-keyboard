"""Automated B-rep verification checks for the build123d case and bottom plate.

Run:  .venv/bin/python check.py
Exits 0 only if every check passes.
"""

import sys
import numpy as np
from build123d import Align, Box, Cylinder, Location, Vector, offset

import case as cs
import geometry as g

TOL_VOL = 1e-3  # mm^3


def vol_of(shape):
    try:
        if shape is None:
            return 0.0
        solids = shape.solids() if hasattr(shape, "solids") else []
        if not solids:
            return 0.0
        return float(sum(s.volume for s in solids))
    except Exception:
        return 0.0


def run_checks():
    case, bottom, out2d, in2d, bosses = cs.build_all()
    results = []

    def check(name, ok, detail=""):
        results.append((name, ok, detail))
        tag = "PASS" if ok else "FAIL"
        print(f"[{tag}] {name}" + (f" -- {detail}" if detail else ""))

    # 1. Validity and single connected solid
    check("case.is_valid", case.is_valid)
    check("case single solid", len(case.solids()) == 1, f"solids={len(case.solids())}")
    check("bottom.is_valid", bottom.is_valid)
    check("bottom single solid", len(bottom.solids()) == 1, f"solids={len(bottom.solids())}")

    # 2. Keycap clearance (18 x 18 mm real MX keycap, z = cap_low .. cap_h in key_M(c, r))
    cap_hits = []
    for c in range(g.ncols):
        for r in range(g.nrows):
            cap = Box(g.cap_size[0], g.cap_size[1], g.cap_h - g.cap_low, align=(Align.CENTER, Align.CENTER, Align.MIN)).moved(
                Location((0, 0, g.cap_low))
            ).moved(cs.loc(g.key_M(c, r)))
            v = vol_of(case & cap)
            if v > TOL_VOL:
                cap_hits.append((c, r, round(v, 2)))
    check("keycap clearance (24 keys, 18x18)", len(cap_hits) == 0, f"hits={cap_hits}" if cap_hits else "0 hits")

    # 3. Switch body + pin clearance below -plate_t
    sw_hits = []
    sw_z0 = -(g.sw_body + g.sw_pins + 1.5)
    sw_h = (-g.plate_t) - sw_z0
    for c in range(g.ncols):
        for r in range(g.nrows):
            sb = Box(13.8, 13.8, sw_h, align=(Align.CENTER, Align.CENTER, Align.MIN)).moved(
                Location((0, 0, sw_z0))
            ).moved(cs.loc(g.key_M(c, r)))
            vc = vol_of(case & sb)
            vb = vol_of(bottom & sb)
            if vc > TOL_VOL or vb > TOL_VOL:
                sw_hits.append((c, r, round(vc, 2), round(vb, 2)))
    check("switch body+pin clearance (24 keys)", len(sw_hits) == 0, f"hits={sw_hits}" if sw_hits else "0 hits")

    # 4. Stick unit clearance: module body (mod_x x mod_y, z_ctop..z_mtop) + carrier & wires (carrier_x x carrier_y, z_low..z_ctop)
    mw = g.mod_x[1] - g.mod_x[0]
    mh = g.mod_y[1] - g.mod_y[0]
    mcx = (g.mod_x[0] + g.mod_x[1]) / 2
    mcy = (g.mod_y[0] + g.mod_y[1]) / 2
    mod_local = Box(mw, mh, g.z_mtop - g.z_ctop, align=(Align.CENTER, Align.CENTER, Align.MIN)).moved(
        Location((mcx, mcy, g.z_ctop))
    )
    cw = g.carrier_x[1] - g.carrier_x[0]
    ch = g.carrier_y[1] - g.carrier_y[0]
    ccx = (g.carrier_x[0] + g.carrier_x[1]) / 2
    ccy = (g.carrier_y[0] + g.carrier_y[1]) / 2
    car_local = Box(cw, ch, g.z_ctop - g.z_low, align=(Align.CENTER, Align.CENTER, Align.MIN)).moved(
        Location((ccx, ccy, g.z_low))
    )
    stick_box = (mod_local + car_local).moved(cs.loc(g.PAD_M))
    svc = vol_of(case & stick_box)
    svb = vol_of(bottom & stick_box)
    stick_detail = f"case={svc:.2f} mm3, bottom={svb:.2f} mm3"
    if svc > TOL_VOL:
        bb = (case & stick_box).bounding_box()
        stick_detail += f", hit_bb=({bb.min.X:.1f}..{bb.max.X:.1f}, {bb.min.Y:.1f}..{bb.max.Y:.1f}, {bb.min.Z:.1f}..{bb.max.Z:.1f})"
    check("stick unit clearance", svc <= TOL_VOL and svb <= TOL_VOL, stick_detail)

    # 5. Battery clearance (18650 cell, length bat_space - 4 as in body.scad)
    bat_len = g.bat_space - 4.0
    bat_cyl = Cylinder(g.bat_d / 2, bat_len, align=(Align.CENTER, Align.CENTER, Align.MIN)).moved(
        Location((g.bat_x, g.bat_in0 + g.bat_plate, g.bat_z), (-90, 0, 0))
    )
    bvc = vol_of(case & bat_cyl)
    bvb = vol_of(bottom & bat_cyl)
    check("battery 18650 clearance", bvc <= TOL_VOL and bvb <= TOL_VOL, f"case={bvc:.2f} mm3, bottom={bvb:.2f} mm3")

    # 6. MCU board + USB-C plug clearance
    mcu_box = Box(g.mcu_w, g.mcu_l, g.mcu_board_t, align=(Align.CENTER, Align.MIN, Align.MIN)).moved(
        Location((g.mcu_x, g.mcu_y0, g.mcu_standoff + 0.05))
    )
    usb_box = Box(9.0, 15.0, 3.2, align=(Align.CENTER, Align.MIN, Align.MIN)).moved(
        Location((g.mcu_x + g.usb_dx, g.mcu_back - 7.0, g.mcu_standoff + g.mcu_board_t))
    )
    mvc = vol_of(case & mcu_box)
    mvb = vol_of(bottom & mcu_box)
    uvc = vol_of(case & usb_box)
    uvb = vol_of(bottom & usb_box)
    check(
        "MCU board & USB-C clearance",
        max(mvc, mvb, uvc, uvb) <= TOL_VOL,
        f"mcu=(case={mvc:.2f}, bot={mvb:.2f}), usb=(case={uvc:.2f}, bot={uvb:.2f})",
    )

    # 7. Screw boss checks: inside out2d with margin & clear of internal components
    ow = out2d.outer_wire()
    boss_bad = []
    for i, (bx, by) in enumerate(bosses):
        p = Vector(bx, by, 0)
        d = ow.distance_to(p)
        inside = out2d.is_inside(p)
        # Check distance to outer wall is at least boss_d/2 (actually center is wall_t+in_off = 5.0 mm inside)
        if not inside or d < cs.boss_d / 2:
            boss_bad.append((i, round(bx, 1), round(by, 1), inside, round(d, 2)))
        bc = Cylinder(cs.boss_d / 2, cs.boss_h, align=(Align.CENTER, Align.CENTER, Align.MIN)).moved(
            Location((bx, by, 0))
        )
        for nm, obj in [("battery", bat_cyl), ("mcu", mcu_box), ("stick", stick_box)]:
            v = vol_of(bc & obj)
            if v > TOL_VOL:
                boss_bad.append((i, f"hits_{nm}", round(v, 2)))
    check("screw boss containment & clearance", len(boss_bad) == 0, f"issues={boss_bad}" if boss_bad else f"{len(bosses)} bosses ok")

    # Summary
    n_pass = sum(1 for _, ok, _ in results if ok)
    print(f"\nSummary: {n_pass}/{len(results)} checks passed")
    return 0 if n_pass == len(results) else 1


if __name__ == "__main__":
    sys.exit(run_checks())
