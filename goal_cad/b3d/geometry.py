"""Fixed geometry of the game pad (left half): key frames, stick plate frame, battery, controller.

This is a port of the placement math in ../body.scad. The values must stay the same as there:
the switches, the stick unit, the battery and the controller do not move.
Units: mm, degrees. x = to the right (pinky -> index -> thumb), y = away from you, z = up,
z = 0 = table / underside of the case walls.
"""

from math import cos, radians, sin

import numpy as np

# ---------------------------------------------------------------- key well
alpha = 15.0  # column curvature: tilt between rows (deg)
beta = 5.0  # row curvature: tilt between columns (deg)
tent = 15.0  # index side higher than the pinky side (deg)
centerrow = 1
ncols, nrows = 6, 4
centercol = 3
# column stagger [x, y, z] per column, pinky .. inner index
col_offset = [(0, -12, 5.64), (0, -12, 5.64), (0, 0, 0), (0, 2.82, -4.5), (0, 0, 0), (0, 0, 0)]
key_clear = 3.25  # free space under the switch pins (soldered wires), above the floor

# ---------------------------------------------------------------- keys (MX)
plate_t = 3.0  # key well thickness
switch_hole = 14.0
relief = 15.0  # pocket from below so the clips grab clip_t
clip_t = 1.5
mount_w = mount_h = 18.0  # keyhole tile
key_pitch = (19.0, 19.0)
cap_h = 13.0  # keycap top above the plate top
cap_low = 2.0  # keycap skirt bottom above the plate, fully pressed
cap_size = (18.0, 18.0)
sw_top = (15.6, 6.6)  # housing above the plate (width, height)
sw_body = 5.0  # housing below the plate top
sw_pins = 3.3  # pins below the housing

# ---------------------------------------------------------------- stick (thumb)
thumb_off = (6.0, -25.0, -8.0)  # stick centre from the front-right corner of the inner index key
thumb_rot = (40.0, -10.0, 25.0)
pad_margin = 3.5
pad_t = 2.0  # stick plate thickness
pad_frame_t = 5.0  # case under the stick plate: pocket (pad_t) + ledge
rim = 1.2  # case rim beside the stick plate
ledge = 1.5
pad_screw_inset = 4.5
pad_screws = ["bl", "tl", "tr", "br"]
pad_cr = 5.0  # corner radius of the stick plate outline (as in body.scad)

# stick module + carrier (only what sets the frames and the free space)
mod_x = (-8.9, 8.9)
mod_y = (-9.5, 11.8)
mod_h = 11.2
mod_clear = 0.5
stick_hole = 22.0
stick_chamfer = 1.5
carrier_t = 2.0
carrier_post_d = 5.0
carrier_posts = [(-11.9, -4), (-11.9, 7), (11.9, -4), (11.9, 7)]
carrier_border = 1.2
wire_clear = 3.0

# ---------------------------------------------------------------- old wall values (they set the battery / controller positions)
wall_t_old = 2.5
wall_xy_old = 4.0
wall_z_old = -8.0

# ---------------------------------------------------------------- controller (ESP32-C3 Super Mini)
mcu_w, mcu_l = 18.0, 22.52
mcu_board_t = 1.2
mcu_standoff = 2.0
mcu_clear = 0.3
mcu_col = 4
mcu_dx = -1.8
usb_w, usb_h = 12.5, 7.5
usb_dx = 2.0

# ---------------------------------------------------------------- battery (18650)
bat_d = 18.6
bat_space = 70.0
bat_fit = 0.6
bat_x = 36.8
bat_rail = (1.2, 8.0)
bat_plate = 1.0
bat_end_t = 2.0

LC, LR = ncols - 1, nrows - 1


# ================================================================ matrices
def T(v):
    m = np.eye(4)
    m[:3, 3] = v
    return m


def Rx(a):
    c, s = cos(radians(a)), sin(radians(a))
    return np.array([[1, 0, 0, 0], [0, c, -s, 0], [0, s, c, 0], [0, 0, 0, 1.0]])


def Ry(a):
    c, s = cos(radians(a)), sin(radians(a))
    return np.array([[c, 0, s, 0], [0, 1, 0, 0], [-s, 0, c, 0], [0, 0, 0, 1.0]])


def Rz(a):
    c, s = cos(radians(a)), sin(radians(a))
    return np.array([[c, -s, 0, 0], [s, c, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1.0]])


def ap(M, p):
    q = M @ np.array([p[0], p[1], p[2] if len(p) > 2 else 0.0, 1.0])
    return q[:3]


# ================================================================ key placement
R_row = (key_pitch[1] / 2) / sin(radians(alpha / 2)) + cap_h  # row arc radius (plate top)
R_col = (key_pitch[0] / 2) / sin(radians(beta / 2)) + cap_h


def col_M0(c):
    """Column frame: the rows of column c turn about the x axis through (0, 0, R_row) here."""
    return Ry(-tent) @ T(col_offset[c]) @ T([0, 0, R_col]) @ Ry(beta * (centercol - c)) @ T([0, 0, -R_col])


def key_M0(c, r):
    return col_M0(c) @ T([0, 0, R_row]) @ Rx(alpha * (r - centerrow)) @ T([0, 0, -R_row])


pad_anchor0 = ap(key_M0(LC, 0), [mount_w / 2, -mount_h / 2, 0]) + np.array(thumb_off)
PAD_M0 = T(pad_anchor0) @ Rz(thumb_rot[2]) @ Ry(thumb_rot[1]) @ Rx(thumb_rot[0])

key_low = [(sx * 7, sy * 7, -(sw_body + sw_pins + 1.5)) for sx in (-1, 1) for sy in (-1, 1)]
z_mtop = -(pad_t + mod_clear)  # stick module body top (pad frame)
z_ctop = z_mtop - mod_h  # carrier top
z_cbot = z_ctop - carrier_t
z_low = z_cbot - wire_clear  # lowest point of the stick unit (pad frame)
carrier_x = (
    min(mod_x[0], min(p[0] for p in carrier_posts) - carrier_post_d / 2) - carrier_border,
    max(mod_x[1], max(p[0] for p in carrier_posts) + carrier_post_d / 2) + carrier_border,
)
carrier_y = (
    min(mod_y[0], min(p[1] for p in carrier_posts) - carrier_post_d / 2) - carrier_border,
    max(mod_y[1], max(p[1] for p in carrier_posts) + carrier_post_d / 2) + carrier_border,
)
unit_low = [(x, y, z_low) for x in carrier_x for y in carrier_y]
z_min0 = min(
    [ap(key_M0(c, r), p)[2] for c in range(ncols) for r in range(nrows) for p in key_low]
    + [ap(PAD_M0, p)[2] for p in unit_low]
)
z_lift = key_clear - z_min0


def col_M(c):
    return T([0, 0, z_lift]) @ col_M0(c)


def key_M(c, r):
    return T([0, 0, z_lift]) @ key_M0(c, r)


PAD_M = T([0, 0, z_lift]) @ PAD_M0

# ---------------------------------------------------------------- stick plate outline (pad frame)
unit_pts = [(x, y) for x in carrier_x for y in carrier_y] + [
    (cos(radians(a)) * (stick_hole / 2 + stick_chamfer), sin(radians(a)) * (stick_hole / 2 + stick_chamfer))
    for a in range(0, 360, 45)
]
pad_x = (min(p[0] for p in unit_pts) - pad_margin, max(p[0] for p in unit_pts) + pad_margin)
pad_y = (min(p[1] for p in unit_pts) - pad_margin, max(p[1] for p in unit_pts) + pad_margin)


def pad_screw_pos(corner):
    x = pad_x[0] if corner in ("tl", "bl") else pad_x[1]
    y = pad_y[0] if corner in ("bl", "br") else pad_y[1]
    return (x + (1 if x < 0 else -1) * pad_screw_inset, y + (1 if y < 0 else -1) * pad_screw_inset)


# ---------------------------------------------------------------- battery + controller (world)
kc_tr = (mount_w / 2 - 0.05, mount_h / 2 - 0.05)  # body.scad: post centre of the tile corner
back_out = ap(key_M(LC, LR), [kc_tr[0], kc_tr[1] + wall_xy_old + wall_t_old, wall_z_old])[1]
bore_d = bat_d + bat_fit
bat_z = bore_d / 2 + 0.3
bat_back = back_out - wall_t_old - 0.3
bat_in1 = bat_back - bat_end_t
bat_in0 = bat_in1 - bat_space - bat_plate
bat_front = bat_in0 - bat_end_t

mcu_back = (
    min(
        ap(key_M(mcu_col, LR), [0, mount_h / 2 + wall_xy_old, wall_z_old])[1],
        ap(key_M(min(mcu_col + 1, LC), LR), [0, mount_h / 2 + wall_xy_old, wall_z_old])[1],
    )
    - 0.4
)
mcu_x = ap(key_M(mcu_col, LR), [0, 0, 0])[0] + mcu_dx
mcu_y0 = mcu_back - mcu_l
usb_z = mcu_standoff + mcu_board_t + 1.6


def fingerprint():
    """Same values as loop/fp.scad, to compare with OpenSCAD."""
    return [
        [key_M(c, r) for c in range(ncols) for r in range(nrows)],
        PAD_M,
        [pad_screw_pos(c) for c in pad_screws],
        [bat_x, bat_front, bat_back, bat_z, bat_d],
        [mcu_x, mcu_y0, mcu_back],
        z_lift,
        [mcu_x + usb_dx, usb_z],
    ]
