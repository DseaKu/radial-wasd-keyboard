"""Thumbstick sub-parts (stick_plate, stick_carrier, knob), build123d version.

Run:  .venv/bin/python parts.py
Writes: ../stick_plate.stl, ../stick_carrier.stl, ../knob.stl
        stick_plate.step, stick_carrier.step, knob.step
"""

import os
import time
from math import cos, radians, sin

from build123d import (
    Align,
    Box,
    Circle,
    Cone,
    Cylinder,
    Location,
    Rectangle,
    RectangleRounded,
    Rot,
    Sphere,
    export_step,
    export_stl,
    extrude,
)

import geometry as g

# ---------------------------------------------------------------- parameters from body.scad
fit = 0.2
screw_d = 2.3
head_d = 4.0  # M2 countersunk

carrier_pilot = 1.8  # M2 self-tapping
carrier_screw = 2.4
cage_fit = 0.3
cage_pad = 3.0
cage_wall = 1.2
cage_wall_h = 2.5
cage_arm = 2.5

# Knob (thumb cap)
shaft_d = 4.0
shaft_flat = 3.3
shaft_len = 5.0
shaft_top = 6.5
knob_fit = 0.15
knob_d = 18.0
knob_gap = 6.0
knob_top = 3.5
knob_dish = 1.2
knob_grip = 24
stem_d = 7.5

EPS = 0.01


def _pad_rect_face(inset=0.0):
    w = (g.pad_x[1] - g.pad_x[0]) - 2.0 * inset
    h = (g.pad_y[1] - g.pad_y[0]) - 2.0 * inset
    cx = (g.pad_x[0] + g.pad_x[1]) / 2.0
    cy = (g.pad_y[0] + g.pad_y[1]) / 2.0
    rc = g.pad_cr - inset
    if rc > 0.01:
        f = RectangleRounded(w, h, rc)
    else:
        f = Rectangle(w, h)
    return f.moved(Location((cx, cy)))


def build_stick_plate():
    """Stick plate with 4 carrier posts, oriented top-face-down at z = 0 (posts up)."""
    plate = extrude(_pad_rect_face(g.rim + fit), g.pad_t).moved(Location((0, 0, -g.pad_t)))
    post_h = g.z_mtop - g.z_ctop + g.mod_clear + EPS
    for px, py in g.carrier_posts:
        post = Cylinder(
            g.carrier_post_d / 2.0,
            post_h,
            align=(Align.CENTER, Align.CENTER, Align.MIN),
        ).moved(Location((px, py, g.z_ctop)))
        plate = plate + post

    # Central stick opening + chamfer on top face
    stick_cut = Cylinder(
        g.stick_hole / 2.0,
        g.pad_t + 1.0,
        align=(Align.CENTER, Align.CENTER, Align.MIN),
    ).moved(Location((0, 0, -g.pad_t - EPS)))
    ch_cut = Cone(
        bottom_radius=g.stick_hole / 2.0,
        top_radius=g.stick_hole / 2.0 + g.stick_chamfer,
        height=g.stick_chamfer + EPS,
        align=(Align.CENTER, Align.CENTER, Align.MIN),
    ).moved(Location((0, 0, -g.stick_chamfer)))
    plate = plate - stick_cut - ch_cut

    # Carrier post pilot holes (stop 0.5 mm below plate top)
    pilot_h = g.z_mtop - g.z_ctop + 1.0
    for px, py in g.carrier_posts:
        pilot = Cylinder(
            carrier_pilot / 2.0,
            pilot_h,
            align=(Align.CENTER, Align.CENTER, Align.MIN),
        ).moved(Location((px, py, g.z_ctop - 1.0)))
        plate = plate - pilot

    # 4 countersunk mounting screws (pad_screws)
    cs_h = (head_d - screw_d) / 2.0
    for corner in g.pad_screws:
        px, py = g.pad_screw_pos(corner)
        sh = Cylinder(
            screw_d / 2.0,
            g.pad_t + 2.0,
            align=(Align.CENTER, Align.CENTER, Align.MIN),
        ).moved(Location((px, py, -g.pad_t - 1.0)))
        cs = Cone(
            bottom_radius=screw_d / 2.0,
            top_radius=head_d / 2.0,
            height=cs_h + EPS,
            align=(Align.CENTER, Align.CENTER, Align.MIN),
        ).moved(Location((px, py, -cs_h)))
        plate = plate - sh - cs

    # Print orientation: flip top-face-down onto z = 0, posts pointing +Z (matching body.scad)
    return plate.moved(Rot(180, 0, 0))


def build_stick_carrier():
    """Printed stick carrier cage, oriented flat with underside at z = 0."""
    ix = (g.mod_x[0] - cage_fit, g.mod_x[1] + cage_fit)
    iy = (g.mod_y[0] - cage_fit, g.mod_y[1] + cage_fit)

    outer_w = g.carrier_x[1] - g.carrier_x[0]
    outer_h = g.carrier_y[1] - g.carrier_y[0]
    outer_cx = (g.carrier_x[0] + g.carrier_x[1]) / 2.0
    outer_cy = (g.carrier_y[0] + g.carrier_y[1]) / 2.0
    inner_w = ix[1] - ix[0]
    inner_h = iy[1] - iy[0]
    inner_cx = (ix[0] + ix[1]) / 2.0
    inner_cy = (iy[0] + iy[1]) / 2.0

    outer_box = Box(outer_w, outer_h, g.carrier_t, align=(Align.CENTER, Align.CENTER, Align.MIN)).moved(
        Location((outer_cx, outer_cy, g.z_cbot))
    )
    inner_cut = Box(inner_w, inner_h, g.carrier_t + 2.0, align=(Align.CENTER, Align.CENTER, Align.MIN)).moved(
        Location((inner_cx, inner_cy, g.z_cbot - 1.0))
    )
    carrier = outer_box - inner_cut

    # 4 corner pads the stick rests on
    pad_sz = cage_pad + cage_fit
    for sx in (0, 1):
        for sy in (0, 1):
            cx = ix[0] if sx == 0 else ix[1] - pad_sz
            cy = iy[0] if sy == 0 else iy[1] - pad_sz
            carrier = carrier + Box(pad_sz, pad_sz, g.carrier_t, align=(Align.MIN, Align.MIN, Align.MIN)).moved(
                Location((cx, cy, g.z_cbot))
            )

    # 4 corner L-shaped walls that keep the module from sliding
    for sx in (0, 1):
        for sy in (0, 1):
            wx = ix[0] - cage_wall if sx == 0 else ix[1]
            wy = iy[0] - cage_wall if sy == 0 else iy[1]
            ax = ix[0] - cage_wall if sx == 0 else ix[1] - cage_arm
            ay = iy[0] - cage_wall if sy == 0 else iy[1] - cage_arm
            carrier = carrier + Box(
                cage_arm + cage_wall, cage_wall, cage_wall_h, align=(Align.MIN, Align.MIN, Align.MIN)
            ).moved(Location((ax, wy, g.z_ctop - EPS)))
            carrier = carrier + Box(
                cage_wall, cage_arm + cage_wall, cage_wall_h, align=(Align.MIN, Align.MIN, Align.MIN)
            ).moved(Location((wx, ay, g.z_ctop - EPS)))

    # 4 screw clearance holes
    for px, py in g.carrier_posts:
        sh = Cylinder(
            carrier_screw / 2.0,
            g.carrier_t + 2.0,
            align=(Align.CENTER, Align.CENTER, Align.MIN),
        ).moved(Location((px, py, g.z_cbot - 1.0)))
        carrier = carrier - sh

    # Translate underside to z = 0 (matching body.scad)
    return carrier.moved(Location((0, 0, -g.z_cbot)))


def build_knob():
    """Thumbstick cap with D-shaft socket, dish, and grip ribs; bottom sits at z = 0."""
    zb = knob_gap - shaft_top
    cone_h = (knob_d - stem_d) / 2.0 * 0.75
    zt = zb + knob_top
    zs = min(-shaft_len, zb - cone_h)

    knob = Cylinder(
        stem_d / 2.0,
        zb - cone_h - zs + EPS,
        align=(Align.CENTER, Align.CENTER, Align.MIN),
    ).moved(Location((0, 0, zs)))
    knob = knob + Cone(
        bottom_radius=stem_d / 2.0,
        top_radius=knob_d / 2.0,
        height=cone_h,
        align=(Align.CENTER, Align.CENTER, Align.MIN),
    ).moved(Location((0, 0, zb - cone_h)))
    knob = knob + Cylinder(
        knob_d / 2.0,
        knob_top,
        align=(Align.CENTER, Align.CENTER, Align.MIN),
    ).moved(Location((0, 0, zb)))

    if knob_grip > 0:
        r_rib = knob_d / 2.0 - 0.2
        for i in range(knob_grip):
            a = i * (360.0 / knob_grip)
            rx = r_rib * cos(radians(a))
            ry = r_rib * sin(radians(a))
            rib = Cylinder(
                0.6,
                knob_top - 1.0,
                align=(Align.CENTER, Align.CENTER, Align.MIN),
            ).moved(Location((rx, ry, zb + 0.6)))
            knob = knob + rib

    # Spherical thumb dish
    r_dish = ((knob_d / 2.0 - 1.0) ** 2 + knob_dish ** 2) / (2.0 * knob_dish)
    dish = Sphere(r_dish).moved(Location((0, 0, zt + r_dish - knob_dish)))
    knob = knob - dish

    # D-shaped shaft socket (enters from below)
    sock_r = shaft_d / 2.0 + knob_fit
    sock_2d = Circle(sock_r) & Rectangle(
        shaft_flat + 2.0 * knob_fit,
        shaft_d + 2.0 * knob_fit,
        align=(Align.MIN, Align.CENTER),
    ).moved(Location((-sock_r, 0)))
    sock = extrude(sock_2d, -zs + 0.3).moved(Location((0, 0, zs - EPS)))
    lead_in = Cone(
        bottom_radius=(shaft_d + 1.0) / 2.0,
        top_radius=shaft_d / 2.0,
        height=0.5,
        align=(Align.CENTER, Align.CENTER, Align.MIN),
    ).moved(Location((0, 0, zs - EPS)))
    knob = knob - sock - lead_in

    # Translate bottom of knob to z = 0 (matching body.scad)
    return knob.moved(Location((0, 0, -zs)))


def build_and_export():
    here = os.path.dirname(os.path.abspath(__file__))
    parent = os.path.dirname(here)

    for name, builder in (
        ("stick_plate", build_stick_plate),
        ("stick_carrier", build_stick_carrier),
        ("knob", build_knob),
    ):
        t0 = time.time()
        solid = builder()
        solids = solid.solids()
        assert solid.is_valid and len(solids) == 1, f"{name}: valid={solid.is_valid}, solids={len(solids)}"
        stl_path = os.path.join(parent, f"{name}.stl")
        step_path = os.path.join(here, f"{name}.step")
        export_stl(solid, stl_path, tolerance=0.02, angular_tolerance=0.1)
        export_step(solid, step_path)
        print(
            f"{name}: valid={solid.is_valid}, solids={len(solids)}, vol={solid.volume:.1f} mm3, "
            f"{os.path.getsize(stl_path) // 1024} KB, {time.time() - t0:.2f} s"
        )


if __name__ == "__main__":
    build_and_export()
