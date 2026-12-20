// =====================================================================
//  Ferris LEFT half, Charybdis-style
//  4x6 MX (or Kailh Choc v1, switch_type) in a curved key well (column + row curvature,
//  column stagger, tenting), full-size Hall effect thumbstick (PS4/PS5/Xbox
//  replacement module, ALPS RKJXV footprint) in the thumb position.
//  The stick sits on a printed carrier board (instead of a PCB); wires are
//  soldered straight to its pins under the carrier.
//
//  Parts (set `part`, F6, export):
//    "case"        key well + walls; switches clip straight into it.
//                  Prints upright (open bottom on the bed), needs tree
//                  supports under the key well. Or print it on its side
//                  with socket_support = true (break-out sheets in the openings).
//    "stick_plate" top plate with the stick opening + 4 posts, drops into a
//                  pocket in the case; prints top face down, posts up
//    "stick_carrier" printed "PCB" the stick's pins go through; screws to
//                  the posts from below; prints flat
//    "bottom"      bottom plate, screws into the case; prints flat
//    "assembly"    everything with dummy switches, caps, stick, MCU
//    "top_view"    2D layout check
//
//  Screws: carrier to the stick plate posts 4x M2 x 6 (pan head, from below)
//          stick plate to case 3x M2 x 6 countersunk
//          bottom plate to case 5x M2 x 6 countersunk
//
//  Coordinates: x = to the right (pinky -> index -> thumb), y = away from
//  you, z = up, z = 0 = table / underside of the case walls.
// =====================================================================

/* [Part] */
part = "assembly"; // [assembly, case, stick_plate, stick_carrier, knob, bottom, top_view]
show_dummies = true;
// look inside: cut the assembly horizontally, everything above this height is removed (60 = no cut)
cut_z = 60; // [0:0.5:60]
spin_z = is_undef($demo_spin) ? 0 : $demo_spin; // turn angle, set by cad/demo.scad only
spin_c = is_undef($demo_center) ? [0, 0, 0] : $demo_center; // turn center, set by cad/demo.scad only

/* [Key well] */
alpha = 15; // column curvature: tilt between rows (deg)
beta = 5; // row curvature: tilt between columns (deg)
tent = 15; // index side higher than the pinky side (deg)
centerrow = 1; // flattest row (0 = front, 2 = back)
ncols = 6; // 0 = outer pinky .. 5 = inner index
nrows = 4; // 0 = front (bottom row) .. 3 = number row
centercol = 3; // flattest column (middle finger)
// column stagger [x, y, z] per column, pinky .. inner index (dactyl/Charybdis defaults)
col_offset = [[0, -12, 5.64], [0, -12, 5.64], [0, 0, 0], [0, 2.82, -4.5], [0, 0, 0], [0, 0, 0]];
key_clear = 3.25; // free space under the switch pins for the soldered wires, above the floor (3.25 = same height as with hot-swap holders)

/* [Socket support — for printing the case on its side] */
// Thin sheets close the switch holes and the stick opening, so the slicer
// needs no long bridges there. Each sheet hangs on 4 small tabs: push it
// out from the top after printing.
socket_support = true;
ss_t = 0.6; // sheet thickness
ss_gap = 0.3; // gap between sheet and opening
ss_tab = 1.2; // tab width (one tab in the middle of each side)

/* [Keys] */
switch_type = "mx"; // [mx, choc]
plate_t = 3; // key well thickness
// per switch type (MX: Cherry MX and clones, 1u caps on 19 mm; Choc: Kailh Choc v1, Choc spacing)
MX = switch_type == "mx";
switch_hole = MX ? 14.0 : 13.8; // plate cutout
relief = 15.0; // pocket from below so the clips grab clip_t
clip_t = MX ? 1.5 : 1.2; // plate thickness the clips need
mount_w = MX ? 18 : 17.4; // keyhole tile
mount_h = MX ? 18 : 16.4;
key_pitch = MX ? [19, 19] : [18, 17]; // spacing at keycap height
cap_h = MX ? 13 : 6.5; // keycap top above the plate top (MX: OEM/Cherry-ish height)
cap_low = MX ? 2 : 2.5; // keycap skirt bottom above the plate, fully pressed
cap_size = MX ? [18, 18] : [17.5, 16.5];
sw_top = MX ? [15.6, 6.6] : [15, 3]; // housing above the plate (width, height)
sw_body = MX ? 5.0 : clip_t + 2.2; // housing below the plate top
sw_pins = MX ? 3.3 : 2.65; // pins below the housing

/* [Stick (thumb)] */
// stick centre relative to the front-right corner of the inner index key
thumb_off = [6, -25, -8];
// stick plate rotation [x, y, z] (deg): z turns the plate toward the
// front-right, x tilts it toward you, y tents it like the key well
thumb_rot = [40, -10, 25];
pad_margin = 3.5; // pad border around the stick unit
pad_t = 2; // stick plate thickness
pad_frame_t = 5; // case around the stick plate: pocket (pad_t) + ledge below
rim = 1.2; // case rim beside the stick plate
ledge = 1.5; // ledge the stick plate rests on
fit = 0.2;
pad_screw_inset = 4.5; // stick plate screws, from the plate corners
pad_screws = ["bl", "tl", "tr", "br"]; // which corners get a screw

/* [Walls] */
wall_t = 2.5;
wall_xy = 4; // walls step out this far from the key well edge ...
wall_z = -8; // ... and this far down, then go straight to the floor
web_t = plate_t;
// (wall_t, wall_xy, wall_z also set where the battery + controller sit: keep them)
shell_r = 2.5; // radius of the round top edge of the case; the walls are 2 x shell_r thick
shell_fn = 32; // segments of that round edge (around the corners)
bot_ch = 0.8; // chamfer on the bottom edge of the walls
rim_rise = 0; // rim crest above the height of the nearest plate edge
rim_sigma = 16; // the rim height is smoothed over this length along the rim (mm)
deck_t = 4; // top skin between the key well and the rim (vertical thickness)
deck_step = 0.4; // the top skin meets the key tiles and the stick plate this far under their top
deck_res = 1; // grid of the top skin (mm)
crest_in = 0.5; // the top skin runs into the round rim this far inside the crest
cap_box = [20, 20, 1.5]; // free space over each key: keycap 18 + 1 mm gap all around, from 1.5 above the plate (cap fully pressed - 1 mm)
fillet_in = 40; // inner corners of the outline (seen from above): fillet radius of the rim path
ray_n = 360; // rim path points (one per degree around the centre)
wall_clear = 0.5; // inner wall face: this much more room than the parts inside need

/* [Bottom plate + screw posts] */
bottom_t = 2;
boss_d = 6;
boss_h = 5;
boss_hole = 1.8; // 1.8 = M2 self-tapping, 3.2 = M2 heat-set insert
fn_screw = 16; // segments of the screw posts + holes in the case and the bottom plate
screw_d = 2.3;
head_d = 4.0; // M2 countersunk
// screw posts at these boundary entries (index into `boundary`)
boss_at = [1, 6, 11, 14, 30, 32, 35]; // boundary indices (none on the inner side: the battery runs along it)

/* [Controller — ESP32-C3 Super Mini] */
mcu_w = 18;
mcu_l = 22.52;
mcu_board_t = 1.2;
mcu_standoff = 2;
mcu_clear = 0.3;
mcu_col = 4; // sits behind this column, USB-C out the back wall
mcu_dx = -1.8; // shift to the right (mm); leaves room for the battery to its right
usb_w = 12.5;
usb_h = 7.5;
usb_dx = 2; // USB-C opening shifted to the right (stick side) relative to the controller

/* [Battery — 18650, fixed inside the case] */
// The cell lies in a cradle on the bottom plate, under the index columns.
// Change it with the bottom plate removed (the back wall is closed).
// Contacts: + at the front (flat plate), - at the back (spring plate).
battery = true;
bat_sled = true; // false = no rails + stops on the bottom plate (use your own battery holder)
bat_d = 18.6; // cell diameter (max incl. wrap)
bat_space = 70; // cell + compressed spring (18650: 65-67 + ~4)
bat_fit = 0.6; // diametral play in the tube
bat_x = 36.8; // cell axis x (world): under the inner index column, right of the controller
bat_rail = [1.2, 8]; // side rails on the bottom plate that guide the cell (thickness, height)
bat_plate = 1; // + contact plate at the front
bat_end_t = 2; // front and back stops

/* [Stick module — Hall effect, ALPS RKJXV / PS4-PS5 size] */
// Module frame: origin = stick axis, y+ = push-switch side, the 3-pin
// sensor rows sit at y- and x+. Footprint from the RKJXV / THB001P layout
// (same pins as the Hall replacement sticks). CHECK with calipers when the
// sticks arrive and adjust here.
mod_x = [-8.9, 8.9]; // body outline (RKJXV: 17.8 wide)
mod_y = [-9.5, 11.8]; // body outline incl. push switch (RKJXV: 21.3 deep)
mod_h = 11.2; // body height above the PCB
leg_pos = [[-6.325, -5], [-6.325, 5], [6.325, -5], [6.325, 5]]; // 4 metal legs
leg_hole = 2.0; // legs: 1.55 drill on a PCB, a bit more in print
pin_pos = concat(
  [for (x = [-2.5, 0, 2.5]) [x, -8.73]], // sensor 1
  [for (y = [-2.5, 0, 2.5]) [8.73, y]], // sensor 2
  [for (x = [-3.25, 3.25]) for (y = [5.75, 10.25]) [x, y]] // push switch
);
pin_hole = 1.4;
// open windows through the carrier around each pin group, so the (short)
// pins are free to solder from below: [indices into pin_pos]
pin_groups = [[0, 1, 2], [3, 4, 5], [6, 7], [8, 9]];
pin_window = 3.6; // window width
mod_clear = 0.5; // body top -> underside of the stick plate
stick_hole = 22; // opening in the stick plate for the stick + cap skirt
stick_chamfer = 1.5;
stick_tilt = 23; // max tilt (RKJXV)

/* [Knob (thumb cap)] */
// Shaft of the stick: MEASURE yours and set these (defaults = typical
// PS4/PS5-size stick: round shaft with one flat side)
shaft_d = 4.0; // shaft diameter
shaft_flat = 3.3; // across the flat (= shaft_d for a round shaft)
shaft_len = 5; // how deep the shaft goes into the knob
shaft_top = 6.5; // shaft tip above the stick plate's top face
knob_fit = 0.15; // extra room in the socket (press fit; raise if too tight)
knob_d = 18; // top diameter
knob_gap = 6; // underside of the top disc above the stick plate (tilt room)
knob_top = 3.5; // disc thickness at the rim
knob_dish = 1.2; // depth of the thumb dish
knob_grip = 24; // grip ribs around the rim (0 = none)
stem_d = 7.5;

/* [Stick carrier (printed PCB)] */
carrier_t = 2;
carrier_post_d = 5;
carrier_pilot = 1.8; // M2 self-tapping
carrier_screw = 2.4;
// posts beside the body (module frame), carrier screws into them from below
carrier_posts = [[-11.9, -4], [-11.9, 7], [11.9, -4], [11.9, 7]];
carrier_border = 1.2; // carrier around body / posts
// cage: a frame around the stick body; the stick rests on 4 small corner
// pads, everything else under it is open (pins / legs free for soldering)
cage_fit = 0.3; // gap around the stick body
cage_pad = 3; // corner pads reach this far under the body
cage_wall = 1.2; // corner walls that hold the body sideways ...
cage_wall_h = 2.5; // ... and their height above the pads
cage_arm = 2.5; // length of each corner wall arm
wire_clear = 3; // pins + solder + wires below the carrier
blind = 1.5;

/* [Hidden] */
$fa = 4;
$fs = 0.4;
eps = 0.01;
L = 400;

// ============================================================ matrices
function T(v) = [[1, 0, 0, v[0]], [0, 1, 0, v[1]], [0, 0, 1, v[2]], [0, 0, 0, 1]];
function Rx(a) = [[1, 0, 0, 0], [0, cos(a), -sin(a), 0], [0, sin(a), cos(a), 0], [0, 0, 0, 1]];
function Ry(a) = [[cos(a), 0, sin(a), 0], [0, 1, 0, 0], [-sin(a), 0, cos(a), 0], [0, 0, 0, 1]];
function Rz(a) = [[cos(a), -sin(a), 0, 0], [sin(a), cos(a), 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]];
function ap(M, p) = let (q = M * [p[0], p[1], len(p) > 2 ? p[2] : 0, 1]) [q[0], q[1], q[2]];

// ============================================================ key placement
R_row = (key_pitch[1] / 2) / sin(alpha / 2) + cap_h;
R_col = (key_pitch[0] / 2) / sin(beta / 2) + cap_h;
LC = ncols - 1; // inner index column
LR = nrows - 1; // back row
// key frame: origin = keyhole centre, plate top at z = 0
function key_M0(c, r) =
  Ry(-tent) * T(col_offset[c]) * T([0, 0, R_col]) * Ry(beta * (centercol - c)) * T([0, 0, -R_col]) * T([0, 0, R_row]) * Rx(alpha * (r - centerrow)) * T([0, 0, -R_row]);

// stick pad frame: origin = stick axis, pad top at z = 0
pad_anchor0 = ap(key_M0(LC, 0), [mount_w / 2, -mount_h / 2, 0]) + thumb_off;
PAD_M0 = T(pad_anchor0) * Rz(thumb_rot[2]) * Ry(thumb_rot[1]) * Rx(thumb_rot[0]);
// stick module turned in the pad (deg); 0 = push-switch side toward the pad's +y
stick_rot = 0;
SLP = Rz(stick_rot);

// lowest points -> lift everything so switches and the stick wiring clear the floor
// switch pins + solder joints (wires are soldered straight to the pins)
key_low = [for (sx = [-1, 1]) for (sy = [-1, 1]) [sx * 7, sy * 7, -(sw_body + sw_pins + 1.5)]];
z_mtop = -(pad_t + mod_clear); // module body top
z_ctop = z_mtop - mod_h; // carrier top (= the module's PCB plane)
z_cbot = z_ctop - carrier_t;
z_low = z_cbot - wire_clear;
carrier_x = [
  min(mod_x[0], min([for (p = carrier_posts) p.x]) - carrier_post_d / 2) - carrier_border,
  max(mod_x[1], max([for (p = carrier_posts) p.x]) + carrier_post_d / 2) + carrier_border,
];
carrier_y = [
  min(mod_y[0], min([for (p = carrier_posts) p.y]) - carrier_post_d / 2) - carrier_border,
  max(mod_y[1], max([for (p = carrier_posts) p.y]) + carrier_post_d / 2) + carrier_border,
];
unit_low = [for (x = carrier_x) for (y = carrier_y) [x, y, z_low]];
z_min0 = min(
  concat(
    [for (c = [0:LC]) for (r = [0:LR]) for (p = key_low) ap(key_M0(c, r), p).z],
    [for (p = unit_low) ap(PAD_M0 * SLP, p).z]
  )
);
z_lift = key_clear - z_min0;
function key_M(c, r) = T([0, 0, z_lift]) * key_M0(c, r);
PAD_M = T([0, 0, z_lift]) * PAD_M0;
S = PAD_M * SLP;
echo(str("lift: ", z_lift, " mm"));

// ============================================================ stick unit (unit coords, top = 0)
function rot2(p, a) = [p.x * cos(a) - p.y * sin(a), p.x * sin(a) + p.y * cos(a)];
unit_pts = concat(
  [for (x = carrier_x) for (y = carrier_y) [x, y]],
  [for (a = [0:45:315]) [cos(a), sin(a)] * (stick_hole / 2 + stick_chamfer)]
);
pad_pts = [for (p = unit_pts) rot2(p, stick_rot)];
pad_x = [min([for (p = pad_pts) p.x]) - pad_margin, max([for (p = pad_pts) p.x]) + pad_margin];
pad_y = [min([for (p = pad_pts) p.y]) - pad_margin, max([for (p = pad_pts) p.y]) + pad_margin];
echo(str("stick plate: ", pad_x[1] - pad_x[0], " x ", pad_y[1] - pad_y[0], " mm"));

// ============================================================ keyholes + posts
module keyhole() {
  difference() {
    translate([-mount_w / 2, -mount_h / 2, -plate_t]) cube([mount_w, mount_h, plate_t]);
    translate([0, 0, -plate_t / 2]) cube([switch_hole, switch_hole, plate_t + 2], center=true);
    translate([-relief / 2, -relief / 2, -plate_t - 1]) cube([relief, relief, plate_t - clip_t + 1]);
  }
}
// convex hull of a list of points
module hullp(pts) hull() polyhedron(pts, [[for (i = [0:len(pts) - 1]) i]]);
// a "post" = a thin square column (ps x ps) through the plate at p, in frame M. Neighbouring hulls
// share the post volume, so they overlap: hulls that only touch at a face, edge or point leave slits.
ps = 0.1;
function post_pts(M, p) =
  let (q = len(p) > 2 ? p : [p.x, p.y, 0]) [for (dx = [-1, 1]) for (dy = [-1, 1]) for (z = [0, -web_t]) ap(M, q + [dx * ps / 2, dy * ps / 2, z])];
// corners of a key tile (key frame), post centres: the posts end flush with the tile edge
function kc(corner) =
  let (hx = mount_w / 2 - ps / 2, hy = mount_h / 2 - ps / 2) corner == "tl" ? [-hx, hy] : corner == "tr" ? [hx, hy] : corner == "bl" ? [-hx, -hy] : [hx, -hy];
function kp(c, r, corner) = post_pts(key_M(c, r), kc(corner));
// corners of the stick pad (pad frame), post centres
function pc(corner) =
  let (o = ps / 2) corner == "tl" ? [pad_x[0] + o, pad_y[1] - o]
  : corner == "tr" ? [pad_x[1] - o, pad_y[1] - o]
  : corner == "bl" ? [pad_x[0] + o, pad_y[0] + o] : [pad_x[1] - o, pad_y[0] + o];
function pp(corner) = post_pts(PAD_M, pc(corner));

module key_well() {
  for (c = [0:LC]) for (r = [0:LR]) multmatrix(key_M(c, r)) keyhole();
  // webs between neighbouring keys
  for (c = [0:LC]) for (r = [0:LR - 1]) hullp(concat(kp(c, r, "tl"), kp(c, r, "tr"), kp(c, r + 1, "bl"), kp(c, r + 1, "br")));
  for (c = [0:LC - 1]) col_web(c);
}

// ============================================================ stick pad (in the case)
pad_cr = 5; // corner radius of the stick plate outline (the pocket and the plate follow it)
module pad_rect(inset = 0) {
  rc = pad_cr - inset;
  translate([pad_x[0] + inset, pad_y[0] + inset])
    if (rc > 0.01) offset(r=rc) offset(delta=-rc) square([pad_x[1] - pad_x[0] - 2 * inset, pad_y[1] - pad_y[0] - 2 * inset]);
    else square([pad_x[1] - pad_x[0] - 2 * inset, pad_y[1] - pad_y[0] - 2 * inset]);
}
function pad_screw_pos(corner) =
  let (p = [pad_x[corner == "tl" || corner == "bl" ? 0 : 1], pad_y[corner == "bl" || corner == "br" ? 0 : 1]]) [p.x + (p.x < 0 ? 1 : -1) * pad_screw_inset, p.y + (p.y < 0 ? 1 : -1) * pad_screw_inset];
module pad_frame() {
  multmatrix(PAD_M) {
    translate([0, 0, -pad_frame_t]) linear_extrude(pad_frame_t) translate([pad_x[0], pad_y[0]]) square([pad_x[1] - pad_x[0], pad_y[1] - pad_y[0]]);
    for (c = pad_screws) let (p = pad_screw_pos(c)) translate([p.x, p.y, -pad_frame_t - 4]) cylinder(d=5.5, h=4 + eps, $fn=fn_screw);
  }
}
module pad_cuts() {
  multmatrix(PAD_M) {
    translate([0, 0, -pad_t]) linear_extrude(pad_t + 10) pad_rect(rim); // pocket, stick plate drops in flush
    // only as deep as the stick unit (+ margin): deeper, it cuts through the side wall near the floor
    translate([0, 0, z_low - 5]) linear_extrude(-(z_low - 5) + eps) difference() {
          // through, leaves a ledge + screw tabs
          pad_rect(rim + ledge);
          for (c = pad_screws) translate(pad_screw_pos(c)) circle(d=5.5, $fn=fn_screw);
        }
    for (c = pad_screws) let (p = pad_screw_pos(c)) translate([p.x, p.y, -pad_frame_t - 5]) cylinder(d=1.8, h=pad_frame_t + 5, $fn=fn_screw);
  }
}

// ============================================================ walls (dactyl style)
// ---- battery tube geometry (world)
back_out = ap(key_M(LC, LR), [kc("tr").x, kc("tr").y + wall_xy + wall_t, wall_z]).y; // outer face of the back wall
bore_d = bat_d + bat_fit;
bat_z = bore_d / 2 + 0.3; // the cell lies on the bottom plate
bat_back = back_out - wall_t - 0.3; // back stop, against the inner back wall
bat_in1 = bat_back - bat_end_t; // - spring plate
bat_in0 = bat_in1 - bat_space - bat_plate; // inner front end
bat_front = bat_in0 - bat_end_t;
echo(str("battery cradle: y ", bat_front, " .. ", bat_back, ", cell space ", bat_space, " mm"));

// boundary entries: ["K", col, row, corner, dx, dy] or ["P", corner, dx, dy]: a corner of a key
// tile / of the stick plate and the direction the wall faces there (in the key / pad frame).
// For "K" the corner can also be a point [x, y] in the key frame (the square battery corner).
function eM(e) = e[0] == "K" ? key_M(e[1], e[2]) : PAD_M;
function eP(e) = e[0] == "K" ? (is_string(e[3]) ? kc(e[3]) : e[3]) : pc(e[1]);
function eP3(e) = concat(eP(e), [0]);
function eD(e) = e[0] == "K" ? [e[4], e[5]] : [e[2], e[3]];
// wall profile in the key frame: bevel, inner foot, outer foot
function wl(e, i) =
  let (d = eD(e))
  i == 1 ? [d.x * wall_t, d.y * wall_t, -1]
  : i == 2 ? [d.x * wall_xy, d.y * wall_xy, wall_z]
  : [d.x * (wall_xy + wall_t), d.y * (wall_xy + wall_t), wall_z];
// square inner back corner (key frame of the back index key, in its plane): straight back wall,
// straight index side wall. The roof over it is a flat extension of that key tile.
bcorner =
  let (
    M = key_M(LC, LR), o = ap(M, [0, 0, 0]), ex = ap(M, [1, 0, 0]) - o, ey = ap(M, [0, 1, 0]) - o,
    w = [ap(key_M(LC, LR - 1), kc("tr")).x, ap(M, kc("tr")).y] - [o.x, o.y],
    det = ex.x * ey.y - ex.y * ey.x
  ) [(w.x * ey.y - w.y * ey.x) / det, (ex.x * w.y - ex.y * w.x) / det];
boundary = [
  // pinky side
  for (r = [0:LR]) each [["K", 0, r, "bl", -1, 0], ["K", 0, r, "tl", -1, 0]],
  // back
  for (c = [0:LC]) each [["K", c, LR, "tl", 0, 1], ["K", c, LR, "tr", 0, 1]],
  // inner back corner, square so the cell fits under it
  ["K", LC, LR, bcorner, 0, 1],
  ["K", LC, LR, bcorner, 1, 0],
  // inner index side
  for (r = [LR:-1:1]) each [["K", LC, r, "br", 1, 0], ["K", LC, r - 1, "tr", 1, 0]],
  // stick plate
  ["P", "tr", 1, 0],
  ["P", "br", 1, 0],
  ["P", "br", 0, -1],
  ["P", "bl", 0, -1],
  ["P", "bl", -1, 0],
  // front (straight from the stick plate to the middle finger: no notch beside the stick)
  ["K", LC - 1, 0, "bl", 0, -1],
  for (c = [LC - 2:-1:0]) each [["K", c, 0, "br", 0, -1], ["K", c, 0, "bl", 0, -1]],
]; // closes back to the first entry

// ---- shell: one rim path around the key well + stick plate, walls hang from it
// The rim path runs around the top edge (seen from above) at the reach the parts inside need:
// outer corners are round (an arc around the key corner), inner corners get a fillet. Its height
// follows the key edge next to it, smoothed along the path and never above the keys. A round tool
// (round top edge, vertical wall, small bottom chamfer) sweeps along the path, so every outer edge
// of the case has the same radius.
function rev(v) = [for (i = [len(v) - 1:-1:0]) v[i]];
function unit2(v) = [v.x, v.y] / norm([v.x, v.y]);
function cross2(a, b) = a.x * b.y - a.y * b.x;
function meet(n1, c1, n2, c2) = let (d = cross2(n1, n2)) [(c1 * n2.y - c2 * n1.y) / d, (n1.x * c2 - n2.x * c1) / d];
// offset x with x . n1 = r1 and x . n2 = r2 (mitre); nearly straight: the mean
function mitre(n1, r1, n2, r2) =
  let (det = n1.x * n2.y - n1.y * n2.x)
  abs(det) < 0.05 ? (n1 * r1 + n2 * r2) / 2 : [(r1 * n2.y - r2 * n1.y) / det, (n1.x * r2 - n2.x * r1) / det];
// how far (seen from above) the inner wall face must stay from the top edge point p (key frame M,
// wall direction d): the old wall foot, wall_xy out and wall_z down in the key frame
function kreach(M, p, d) = let (t = ap(M, [p.x, p.y, 0]), q = ap(M, [p.x + d.x * wall_xy, p.y + d.y * wall_xy, wall_z]) - t) norm([q.x, q.y]);
// a point of the top edge: [top (world), post (8 world points), reach]
// (the post sits post_in inside the key tile: the band sheets overlap the tile, they do not just touch it)
function vK(c, r, p, d, ins = post_in, dn = post_dn) =
  let (M = key_M(c, r), q = is_string(p) ? kc(p) : p, iy = is_string(p) ? ins : 0)
  [ap(M, [q.x, q.y, 0]), post_pts(M, [q.x - sign(q.x) * ins, q.y - sign(q.y) * iy, -dn]), kreach(M, q, d)];
function vP(corner) =
  let (q = pc(corner), m = [(pad_x[0] + pad_x[1]) / 2, (pad_y[0] + pad_y[1]) / 2])
  [ap(PAD_M, [q.x, q.y, 0]), post_pts(PAD_M, [q.x - sign(q.x - m.x) * post_in, q.y - sign(q.y - m.y) * post_in, -post_dn]), wall_xy, 1];
post_in = 0.4;
post_dn = 0.5; // ... and this far under the key top: the band starts just under the key edge
web_in = 0.4;
// column edges: side 1 = right (br, tr per row), -1 = left; world y of a corner
function col_edge(c, s) = [for (r = [0:LR]) for (k = s > 0 ? ["br", "tr"] : ["bl", "tl"]) [c, r, k]];
function cy(q) = ap(key_M(q[0], q[1]), concat(kc(q[2]), [0])).y;
function vQ(q, d, ins = post_in, dn = post_dn) = vK(q[0], q[1], q[2], d, ins, dn);
// point on the edge of column c (side s) at world y = yw, in the frame of the nearest row
function row_at(c, x, yw) = let (ds = [for (r = [0:LR]) abs(ap(key_M(c, r), [x, 0, 0]).y - yw)], m = min(ds)) [for (r = [0:LR]) if (ds[r] == m) r][0];
function vE(c, s, yw, ins = post_in, dn = post_dn) =
  let (x = s * kc("tr").x, r = row_at(c, x, yw), M = key_M(c, r), A = ap(M, [x, 0, 0]).y, B = ap(M, [x, 1, 0]).y - A)
  vK(c, r, [x, (yw - A) / B], [s, 0], ins, dn);
// ---- webs between two columns: a strip of triangles over the part where both columns are side by
// side (no fins where one column is longer: that part of its side is the case edge)
function ladder(L, R, i = 0, j = 0) =
  i >= len(L) - 1 && j >= len(R) - 1 ? []
  : (j >= len(R) - 1 || (i < len(L) - 1 && L[i + 1][0].y <= R[j + 1][0].y)) ? concat([[L[i], L[i + 1], R[j]]], ladder(L, R, i + 1, j))
  : concat([[L[i], R[j], R[j + 1]]], ladder(L, R, i, j + 1));
// depth of a web edge under its key top; h = how much higher the key on the other side is.
// Lower side: up to plate_t - 0.5 under, so the web stays out of the keycap space of the lower key.
// Upper side of a tall step: a bit under too (the steep web leans toward the lower keycap).
function web_dn(h, g) = h <= 1 ? (h < -4 ? min(plate_t - 0.5, (-h - 4) / 2) : 0) : min(plate_t - 0.5, h - 1);
module col_web(c) {
  y0 = max(cy([c, 0, "br"]), cy([c + 1, 0, "bl"]));
  y1 = min(cy([c, LR, "tr"]), cy([c + 1, LR, "tl"]));
  // (the posts sit web_in inside the key tiles: the strip overlaps the tiles)
  // on the lower side of a step the web goes a bit under the key top, so it stays out of the
  // keycap space (cap_box) of the lower key
  function dn(cc, s, yw) = let (p = vE(cc, s, yw, 0, 0)[0], o = vE(cc + s, -s, yw, 0, 0)[0]) web_dn(o.z - p.z, abs(o.x - p.x));
  function side(cc, s) = concat(
    [vE(cc, s, y0, web_in, dn(cc, s, y0))],
    [for (q = col_edge(cc, s)) if (cy(q) > y0 + 0.01 && cy(q) < y1 - 0.01) vQ(q, [s, 0], web_in, dn(cc, s, cy(q)))],
    [vE(cc, s, y1, web_in, dn(cc, s, y1))]
  );
  for (t = ladder(side(c, 1), side(c + 1, -1))) hullp(concat(t[0][1], t[1][1], t[2][1]));
}
// where two columns end at different heights, the rim goes along the side of the longer one
function back_step(c) =
  let (yc = cy([c, LR, "tr"]), yn = cy([c + 1, LR, "tl"]))
  yn > yc + 0.01 ? concat([vE(c + 1, -1, yc)], [for (q = col_edge(c + 1, -1)) if (cy(q) > yc + 0.01 && cy(q) < yn - 0.01) vQ(q, [-1, 0])])
  : yc > yn + 0.01 ? concat([for (q = rev(col_edge(c, 1))) if (cy(q) < yc - 0.01 && cy(q) > yn + 0.01) vQ(q, [1, 0])], [vE(c, 1, yn)])
  : [];
function front_step(c) =
  let (a = cy([c + 1, 0, "bl"]), b = cy([c, 0, "br"]))
  b < a - 0.01 ? concat([vE(c, 1, a)], [for (q = rev(col_edge(c, 1))) if (cy(q) < a - 0.01 && cy(q) > b + 0.01) vQ(q, [1, 0])])
  : a < b - 0.01 ? concat([for (q = col_edge(c + 1, -1)) if (cy(q) > a + 0.01 && cy(q) < b - 0.01) vQ(q, [-1, 0])], [vE(c + 1, -1, b)])
  : [];
// the square battery corner: as high as the key corner beside it (not in the plane of the
// tilted key: that would be a peak)
function vpost(t) = [for (dx = [-1, 1]) for (dy = [-1, 1]) for (z = [0, -web_t]) t + [dx * ps / 2, dy * ps / 2, z]];
BC_top = let (p = ap(key_M(LC, LR), concat(bcorner, [0]))) [p.x, p.y, ap(key_M(LC, LR), concat(kc("tr"), [0])).z];
// top edge, clockwise seen from above (pinky side, back, inner side, stick plate, front)
V_raw = concat(
  [for (r = [0:LR]) each [vK(0, r, "bl", [-1, 0]), vK(0, r, "tl", [-1, 0])]],
  [for (c = [0:LC]) each concat([vK(c, LR, "tl", [0, 1]), vK(c, LR, "tr", [0, 1])], c < LC ? back_step(c) : [])],
  [[BC_top, vpost(BC_top), max(vK(LC, LR, bcorner, [0, 1])[2], vK(LC, LR, bcorner, [1, 0])[2])]],
  [for (r = [LR:-1:1]) each [vK(LC, r, "br", [1, 0]), vK(LC, r - 1, "tr", [1, 0])]],
  [vP("tr"), vP("br"), vP("bl"), vP("tl")],
  [vK(LC - 1, 0, "bl", [0, -1])],
  [for (c = [LC - 2:-1:0]) each concat(front_step(c), [vK(c, 0, "br", [0, -1]), vK(c, 0, "bl", [0, -1])])]
);
// outline of the key tiles + webs alone (no stick plate, no square battery corner) and of the stick plate
WK_raw = concat(
  [for (r = [0:LR]) each [vK(0, r, "bl", [-1, 0]), vK(0, r, "tl", [-1, 0])]],
  [for (c = [0:LC]) each concat([vK(c, LR, "tl", [0, 1]), vK(c, LR, "tr", [0, 1])], c < LC ? back_step(c) : [])],
  [for (r = [LR:-1:1]) each [vK(LC, r, "br", [1, 0]), vK(LC, r - 1, "tr", [1, 0])]],
  [vK(LC, 0, "br", [0, -1]), vK(LC, 0, "bl", [0, -1]), vK(LC - 1, 0, "br", [0, -1]), vK(LC - 1, 0, "bl", [0, -1])],
  [for (c = [LC - 2:-1:0]) each concat(front_step(c), [vK(c, 0, "br", [0, -1]), vK(c, 0, "bl", [0, -1])])]
);
WK = let (n = len(WK_raw)) [for (i = [0:n - 1]) if (norm(WK_raw[i][0] - WK_raw[(i + 1) % n][0]) > 0.01) WK_raw[i][0]];
PD = [for (k = ["tr", "br", "bl", "tl"]) ap(PAD_M, concat(pc(k), [0]))];
WK2 = [for (p = WK) [p.x, p.y]];
PD2 = [for (p = PD) [p.x, p.y]];
// one record per point (a corner can come twice: end of one side, start of the next)
V = let (n = len(V_raw)) [
  for (i = [0:n - 1]) if (norm(V_raw[i][0] - V_raw[(i + 1) % n][0]) > 0.01)
    let (p = V_raw[(i + n - 1) % n]) [V_raw[i][0], V_raw[i][1], norm(V_raw[i][0] - p[0]) < 0.01 ? max(V_raw[i][2], p[2]) : V_raw[i][2], V_raw[i][3] == 1 ? 1 : 0]
];
NV = len(V);
V2 = [for (v = V) [v[0].x, v[0].y]];
SR = [for (k = [0:NV - 1]) max(V[k][2], V[(k + 1) % NV][2]) + wall_clear + shell_r]; // rim centre reach per segment
// The rim path (seen from above) = the outline of the top edge grown by SR (round outer corners),
// then closed with a disc of radius fillet_in (round inner corners, column steps bridged).
// Sampled on rays from the centre, clockwise.
CEN = [for (i = [0:NV - 1]) 1 / NV] * V2;
function ufn(i) = [cos(-360 * i / ray_n), sin(-360 * i / ray_n)];
function circ_far(w, u, r) = let (b = w * u, q = b * b - (w * w - r * r)) q < 0 ? -1e9 : -b + sqrt(q);
// far hit of the ray CEN + t u with segment k grown by SR[k] + g
function cap_far(k, u, g) =
  let (
    a = V2[k], b = V2[(k + 1) % NV], r = SR[k] + g, L = norm(b - a), d = (b - a) / L, n = [-d.y, d.x], w = CEN - a, un = u * n,
    lin = abs(un) < 1e-9 ? [] : [for (s = [-1, 1]) let (t = (s * r - w * n) / un, h = (w + u * t) * d) if (h >= 0 && h <= L) t]
  ) max(concat([circ_far(w, u, r), circ_far(CEN - b, u, r)], lin));
function rfar(u, g) = max([for (k = [0:NV - 1]) if (norm(V2[(k + 1) % NV] - V2[k]) > 1e-6) cap_far(k, u, g)]);
RA = [for (i = [0:ray_n - 1]) rfar(ufn(i), 0)];
RB = [for (i = [0:ray_n - 1]) rfar(ufn(i), fillet_in)];
PB = [for (i = [0:ray_n - 1]) CEN + ufn(i) * RB[i]];
function dmin(p, i) = min([for (m = [i - 60:i + 60]) norm(p - PB[(m + ray_n) % ray_n])]);
function erode(i, t, n = 12) = n == 0 ? t : let (dt = fillet_in - dmin(CEN + ufn(i) * t, i)) dt < 0.01 ? t : erode(i, t - dt, n - 1);
CP2 = [for (i = [0:ray_n - 1]) CEN + ufn(i) * max(RA[i], erode(i, RB[i] - fillet_in))];
NC = ray_n;
// nearest top edge point of each path point: [distance, segment k, position along it]
function near_poly(p) =
  let (
    cs = [for (k = [0:NV - 1]) let (a = V2[k], ab = V2[(k + 1) % NV] - a, l2 = ab * ab, u = l2 < 1e-9 ? 0 : max(0, min(1, (p - a) * ab / l2))) [norm(p - a - ab * u), k, u]],
    m = min([for (c = cs) c[0]])
  ) [for (c = cs) if (c[0] == m) c][0];
CN = [for (p = CP2) near_poly(p)];
CS = [for (j = 0, s = 0; j < NC; s = s + norm(CP2[(j + 1) % NC] - CP2[j]), j = j + 1) s];
LT = CS[NC - 1] + norm(CP2[0] - CP2[NC - 1]);
function cdist(a, b) = let (d = abs(CS[a] - CS[b])) min(d, LT - d);
// ---- rim height: the height of the nearest plate edge, smoothed along the rim, + rim_rise
function vsum(v) = v * [for (x = v) 1];
ZL = [for (p = CP2) let (g = [near_z(p, nonzero(loop_segs(WK))), near_z(p, nonzero(loop_segs(PD)))], w = [for (x = g) 1 / (x[1] * x[1] + 1e-6)]) w * [for (x = g) x[0]] / vsum(w)];
CW = [for (j = [0:NC - 1]) (norm(CP2[(j + 1) % NC] - CP2[j]) + norm(CP2[j] - CP2[(j + NC - 1) % NC])) / 2 + 0.01];
ZS = [for (j = [0:NC - 1]) let (w = [for (i = [0:NC - 1]) let (d = cdist(i, j)) d > 3 * rim_sigma ? 0 : CW[i] * exp(-d * d / (2 * rim_sigma ^ 2))]) w * ZL / vsum(w) + rim_rise];
echo(str("rim path: ", NV, " edge points, ", NC, " path points, ", round(LT), " mm, rim z ", min(ZS), " .. ", max(ZS)));
// wall cross-section (x = out from the rim path, z = up): flat floor, small chamfer outside,
// vertical faces, round top (radius shell_r, centre at zc)
function prof(zc) = concat([[-shell_r, 0], [shell_r - bot_ch, 0], [shell_r, bot_ch]], [for (a = [0:15:180]) [shell_r * cos(a), zc + shell_r * sin(a)]]);
NPF = len(prof(0));
function cnorm(j) = let (a = CP2[(j + NC - 1) % NC], b = CP2[j], c = CP2[(j + 1) % NC]) unit2([-(c - a).y, (c - a).x]);
// rim path point j, profile point m (world)
function ring(j) = let (n = cnorm(j), c = CP2[j]) [for (q = prof(ZS[j] - shell_r)) [c.x + n.x * q.x, c.y + n.y * q.x, q.y]];
RINGS = [for (j = [0:NC - 1]) ring(j)];
CRL = [for (j = [0:2:NC - 1]) let (q = CP2[j] - cnorm(j) * crest_in) [q.x, q.y, ZS[j] - shell_r + sqrt(shell_r ^ 2 - crest_in ^ 2)]];
CSEG = nonzero(loop_segs(CRL));
// blend of the key well, stick plate and rim heights, weights 1 / distance^2: flat where it meets
// each of them, an even slope between
function deck_z(p) = let (g = [near_z(p, KSEG), near_z(p, PSEG), near_z(p, CSEG)], w = [for (x = g) 1 / (x[1] * x[1] + 1e-6)]) w * [for (x = g) x[0]] / vsum(w);

// ---- top skin (deck) between the key well and the rim. At each point: the height of the nearest
// plate edge (key tiles, stick plate) and of the nearest rim point, blended by the distances to
// them: a straight, direct slope from the plate edge to the rim, never below both (no groove).
// "Nearest" is soft (a weighted mean of nearby segments), so the surface has no creases.
// It never enters the space a keycap needs (cap_box).
function loop_segs(P, dz = 0) = [for (k = [0:len(P) - 1]) [P[k] + [0, 0, dz], P[(k + 1) % len(P)] + [0, 0, dz]]];
function nonzero(S) = [for (sg = S) if (norm([sg[1].x - sg[0].x, sg[1].y - sg[0].y]) > 1e-4) sg];
KSEG = nonzero(loop_segs(WK, -deck_step));
PSEG = nonzero(loop_segs(PD, -deck_step));
// [weight, weight * mean height, distance] of segment sg seen from p (weight: integral of
// (h^2 + t^2)^-1.5 along it)
function segw(p, sg) =
  let (
    a = sg[0], b = sg[1], dx = b.x - a.x, dy = b.y - a.y, L = sqrt(dx * dx + dy * dy), ux = dx / L, uy = dy / L,
    px = a.x - p.x, py = a.y - p.y, t0 = px * ux + py * uy, t1 = t0 + L, hh = max(1e-6, (ux * py - uy * px) ^ 2),
    r0 = sqrt(hh + t0 * t0), r1 = sqrt(hh + t1 * t1), W = (t1 / r1 - t0 / r0) / hh, T = 1 / r0 - 1 / r1
  ) [W, a.z * W + (b.z - a.z) / L * (T - t0 * W), t0 > 0 ? r0 : t1 < 0 ? r1 : sqrt(hh)];
// [soft-nearest height, distance]
function near_z(p, S) = let (w = [for (sg = S) segw(p, sg)]) [vsum([for (x = w) x[1]]) / vsum([for (x = w) x[0]]), min([for (x = w) x[2]])];
// keycap space of each key: a box along the key normal, |x|, |y| <= cap_box / 2, cap_box.z <= z <= 16
// (key frame). For a vertical line at p: the height where it enters a box; the skin stays 0.3 under it.
CAPI = [for (c = [0:LC]) for (r = [0:LR]) let (M = key_M(c, r), R = [for (a = [0:2]) [for (b = [0:2]) M[b][a]]], t = [M[0][3], M[1][3], M[2][3]]) [R, -(R * t)]];
function lin_iv(a, b, lo, hi) = abs(b) < 1e-9 ? (a >= lo && a <= hi ? [-1e9, 1e9] : [1, -1]) : let (z1 = (lo - a) / b, z2 = (hi - a) / b) [min(z1, z2), max(z1, z2)];
function cap_enter(p, K) =
  let (
    q0 = K[0] * [p.x, p.y, 0] + K[1], qa = [K[0][0][2], K[0][1][2], K[0][2][2]],
    i1 = lin_iv(q0.x, qa.x, -cap_box[0] / 2, cap_box[0] / 2), i2 = lin_iv(q0.y, qa.y, -cap_box[1] / 2, cap_box[1] / 2), i3 = lin_iv(q0.z, qa.z, cap_box[2], 16),
    lo = max(i1[0], i2[0], i3[0]), hi = min(i1[1], i2[1], i3[1])
  ) lo < hi ? lo : 1e9;
function cap_limit(p) = min([for (K = CAPI) cap_enter(p, K)]) - 0.3;
// the grid: heights only where the skin is (between the well and the rim, + a margin)
function seg_d(p, a, b) = let (ab = b - a, t = max(0, min(1, (p - a) * ab / (ab * ab)))) norm(p - a - ab * t);
function in_poly(p, P) = let (n = len(P)) len([for (i = [0:n - 1]) let (a = P[i], b = P[(i + 1) % n]) if ((a.y > p.y) != (b.y > p.y) && p.x < a.x + (p.y - a.y) * (b.x - a.x) / (b.y - a.y)) 1]) % 2 == 1;
RP = [for (q = CP2) norm(q - CEN)];
function in_rim(p, g) = let (a = atan2(p.y - CEN.y, p.x - CEN.x), i = ((round(-a * ray_n / 360) % ray_n) + ray_n) % ray_n) norm(p - CEN) < RP[i] + g;
function poly_d(p, P) = min([for (k = [0:len(P) - 1]) seg_d(p, P[k], P[(k + 1) % len(P)])]);
function deep_in_well(p) = (in_poly(p, WK2) && poly_d(p, WK2) > 2.5) || (in_poly(p, PD2) && poly_d(p, PD2) > 2.5);
DX0 = min([for (q = CP2) q.x]) - 4;
DY0 = min([for (q = CP2) q.y]) - 4;
DNX = ceil((max([for (q = CP2) q.x]) + 4 - DX0) / deck_res) + 1;
DNY = ceil((max([for (q = CP2) q.y]) + 4 - DY0) / deck_res) + 1;
DZ0 = (min(ZS) + max(ZS)) / 2;
DGRID = [for (i = [0:DNX - 1]) [for (j = [0:DNY - 1]) let (p = [DX0 + i * deck_res, DY0 + j * deck_res]) in_rim(p, 3) && !deep_in_well(p) ? min(deck_z(p), cap_limit(p)) : DZ0]];
// a height field slab: top = Z, bottom = Z - t. Each cell is split along the diagonal that runs
// closer to the contour lines (from the mean slope of the cell: no zigzag between cells)
function flat_diag(Z, i, j) = let (gx = Z[i + 1][j] + Z[i + 1][j + 1] - Z[i][j] - Z[i][j + 1], gy = Z[i][j + 1] + Z[i + 1][j + 1] - Z[i][j] - Z[i + 1][j]) gx * gy <= 0;
module hfield(x0, y0, d, Z, t) {
  nx = len(Z);
  ny = len(Z[0]);
  N = nx * ny;
  function id(i, j) = i * ny + j;
  polyhedron(
    concat([for (i = [0:nx - 1]) for (j = [0:ny - 1]) [x0 + i * d, y0 + j * d, Z[i][j]]], [for (i = [0:nx - 1]) for (j = [0:ny - 1]) [x0 + i * d, y0 + j * d, Z[i][j] - t]]),
    concat(
      [for (i = [0:nx - 2]) for (j = [0:ny - 2]) each flat_diag(Z, i, j) ?
        [[id(i, j), id(i, j + 1), id(i + 1, j + 1)], [id(i, j), id(i + 1, j + 1), id(i + 1, j)]]
      : [[id(i, j), id(i, j + 1), id(i + 1, j)], [id(i, j + 1), id(i + 1, j + 1), id(i + 1, j)]]],
      [for (i = [0:nx - 2]) for (j = [0:ny - 2]) each flat_diag(Z, i, j) ?
        [[N + id(i, j), N + id(i + 1, j + 1), N + id(i, j + 1)], [N + id(i, j), N + id(i + 1, j), N + id(i + 1, j + 1)]]
      : [[N + id(i, j), N + id(i + 1, j), N + id(i, j + 1)], [N + id(i, j + 1), N + id(i + 1, j), N + id(i + 1, j + 1)]]],
      [for (j = [0:ny - 2]) [id(0, j), N + id(0, j), N + id(0, j + 1), id(0, j + 1)]],
      [for (j = [0:ny - 2]) [id(nx - 1, j), id(nx - 1, j + 1), N + id(nx - 1, j + 1), N + id(nx - 1, j)]],
      [for (i = [0:nx - 2]) [id(i, 0), id(i + 1, 0), N + id(i + 1, 0), N + id(i, 0)]],
      [for (i = [0:nx - 2]) [id(i, ny - 1), N + id(i, ny - 1), N + id(i + 1, ny - 1), id(i + 1, ny - 1)]]
    ),
    convexity=10
  );
}
module deck() {
  intersection() {
    hfield(DX0, DY0, deck_res, DGRID, deck_t);
    translate([0, 0, -1]) linear_extrude(L) difference() {
          offset(delta=-crest_in + 0.3) polygon(CP2);
          offset(delta=-web_in) polygon(WK2);
          offset(delta=-web_in) polygon(PD2);
        }
  }
}
module shell() {
  // the wall: one swept solid
  polyhedron(
    [for (r = RINGS) each r],
    [for (j = [0:NC - 1]) for (m = [0:NPF - 1]) let (j1 = (j + 1) % NC, m1 = (m + 1) % NPF) [j1 * NPF + m, j1 * NPF + m1, j * NPF + m1, j * NPF + m]],
    convexity=10
  );
  deck();
}

module key_cuts() {
  for (c = [0:LC])
    for (r = [0:LR])
      multmatrix(key_M(c, r)) {
        translate([0, 0, -plate_t / 2]) cube([switch_hole, switch_hole, plate_t + 2], center=true);
        translate([-relief / 2, -relief / 2, -plate_t - 1]) cube([relief, relief, plate_t - clip_t + 1]);
      }
}

// ---- break-out support sheets (socket_support)
// 2D: the opening (children) shrunk by ss_gap, plus a tab cross through `c`
module ss_sheet2d(c = [0, 0]) {
  offset(delta=-ss_gap) children();
  intersection() {
    children();
    translate(c)for (a = [0, 90]) rotate(a) square([2 * L, ss_tab], center=true);
  }
}
module socket_supports() {
  // switch holes: at the bottom of the clip zone (the clips grab here, top face stays clean)
  for (c = [0:LC])
    for (r = [0:LR])
      multmatrix(key_M(c, r))
        translate([0, 0, -clip_t]) linear_extrude(ss_t) ss_sheet2d() square(switch_hole, center=true);
  // stick opening: on the ledge level, under the stick plate pocket
  multmatrix(PAD_M) translate([0, 0, -pad_t - ss_t]) linear_extrude(ss_t) difference() {
          ss_sheet2d([(pad_x[0] + pad_x[1]) / 2, (pad_y[0] + pad_y[1]) / 2]) pad_rect(rim + ledge);
          for (c = pad_screws) translate(pad_screw_pos(c)) circle(d=5.5 + 2 * ss_gap, $fn=fn_screw);
        }
}

// ---- floor outline: outer (at the bottom of the chamfer) / inner wall face
module floor_outer2d() offset(r=shell_r - bot_ch) polygon(CP2);
module floor_inner2d() offset(r=-shell_r) polygon(CP2);

// ---- screw posts in the wall corners
// near the boundary entry, against the inner face of the wall (they reach 1 mm into it)
function boss_near(i) =
  let (e = boundary[i], d = eD(e), o = wall_xy - boss_d / 2 + 1)
  let (
    q = e[0] == "P" ?
      let (t = ap(PAD_M, eP3(e)), w = ap(PAD_M, eP3(e) + [d.x, d.y, 0]) - t) t + [w.x, w.y, 0] / norm([w.x, w.y]) * o
    : ap(eM(e), concat(eP(e), [0]) + [d.x * o, d.y * o, wall_z])
  ) [q.x, q.y];
// closest point to p on the rim path (segment k), as [distance, point, inward normal]
function on_seg(p, k) =
  let (a = CP2[k], ab = CP2[(k + 1) % NC] - a, t = max(0, min(1, (p - a) * ab / (ab * ab))), c = a + ab * t)
  [norm(p - c), c, unit2([ab.y, -ab.x])];
function boss_pos(i) =
  let (
    p = boss_near(i), cs = [for (k = [0:NC - 1]) if (norm(CP2[(k + 1) % NC] - CP2[k]) > 0.01) on_seg(p, k)],
    m = min([for (c = cs) c[0]]), c = [for (c = cs) if (c[0] == m) c][0]
  ) c[1] + c[2] * (shell_r + boss_d / 2 - 1);
// extra posts in the battery bay: behind the tube end block, and in the front corner
all_boss = [for (i = boss_at) boss_pos(i)];
module bosses() {
  for (p = all_boss) translate(p) cylinder(d=boss_d, h=boss_h, $fn=fn_screw);
}
module boss_holes() {
  for (p = all_boss) translate(concat(p, [-1])) cylinder(d=boss_hole, h=boss_h, $fn=fn_screw);
}

// ---- controller: on the bottom plate against the back wall, USB-C out the back
mcu_back = min(ap(key_M(mcu_col, LR), [0, mount_h / 2 + wall_xy, wall_z]).y, ap(key_M(min(mcu_col + 1, LC), LR), [0, mount_h / 2 + wall_xy, wall_z]).y) - 0.4; // inner wall face
mcu_x = ap(key_M(mcu_col, LR), [0, 0, 0]).x + mcu_dx;
mcu_y0 = mcu_back - mcu_l;
usb_z = mcu_standoff + mcu_board_t + 1.6;
module mcu_cradle() {
  x0 = mcu_x - mcu_w / 2 - mcu_clear;
  x1 = mcu_x + mcu_w / 2 + mcu_clear;
  y0 = mcu_y0 - mcu_clear;
  hh = mcu_standoff + mcu_board_t + 0.6;
  difference() {
    translate([x0 - 1.2, y0 - 1.2, 0]) cube([x1 - x0 + 2.4, mcu_back - y0 + 1.2, hh]);
    translate([x0, y0, -1]) cube([x1 - x0, mcu_l + 5, hh + 2]);
  }
  translate([x0, y0, 0]) cube([2, mcu_back - y0, mcu_standoff]);
  translate([x1 - 2, y0, 0]) cube([2, mcu_back - y0, mcu_standoff]);
  translate([x0, y0, 0]) cube([x1 - x0, 2, mcu_standoff]);
}
usb_ch = 1; // chamfer around the USB opening, outside
// outer face of the back wall at the USB opening
usb_out = max([for (p = CP2) if (abs(p.x - mcu_x - usb_dx) < usb_w / 2 + 3 && p.y > mcu_back) p.y]) + shell_r;
module usb_cut() {
  module rr(g, h) linear_extrude(h) offset(r=1.5 + g) offset(delta=-1.5) square([usb_w, usb_h], center=true);
  translate([mcu_x + usb_dx, 0, usb_z]) rotate([-90, 0, 0]) {
      translate([0, 0, mcu_back - 1]) rr(0, usb_out - mcu_back + 3);
      hull() {
        translate([0, 0, usb_out - usb_ch]) rr(0, 0.01);
        translate([0, 0, usb_out]) rr(usb_ch, 1);
      }
    }
}

// ---- battery bay
// rails + front and back stops on the bottom plate
module bat_cradle() {
  r = bore_d / 2;
  difference() {
    union() {
      for (s = [-1, 1]) translate([bat_x + s * (r + bat_rail[0] / 2) - bat_rail[0] / 2, bat_front, 0]) cube([bat_rail[0], bat_back - bat_front, bat_rail[1]]);
      translate([bat_x - r - bat_rail[0], bat_front, 0]) cube([bore_d + 2 * bat_rail[0], bat_end_t + 0.8, bat_z + 6]); // front stop
      translate([bat_x - r - bat_rail[0], bat_in1 - 0.8, 0]) cube([bore_d + 2 * bat_rail[0], bat_end_t + 0.8, bat_z + 6]); // back stop
    }
    // contact plate pockets (+ front, - spring back) + slots for their solder tabs
    translate([bat_x - 6.25, bat_in0 - 0.8, bat_z - 6.25]) cube([12.5, 0.8 + eps, 12.5]);
    translate([bat_x - 3, bat_front - 1, bat_z - 5]) cube([6, bat_end_t + 2, 1.2]);
    translate([bat_x - 6.25, bat_in1 - eps, bat_z - 6.25]) cube([12.5, 0.8 + eps, 12.5]);
    translate([bat_x - 3, bat_in1 - 1, bat_z - 5]) cube([6, bat_end_t + 2, 1.2]);
  }
}

// ---- bottom plate (under the walls)
module bottom_plate() {
  difference() {
    union() {
      translate([0, 0, -bottom_t]) linear_extrude(bottom_t) floor_outer2d();
      intersection() {
        // MCU cradle on the plate, inside the walls
        linear_extrude(L) offset(delta=-0.3) floor_inner2d();
        mcu_cradle();
      }
      if (battery && bat_sled) intersection() { linear_extrude(L) offset(delta=-0.3) floor_inner2d(); bat_cradle(); }
    }
    for (p = all_boss)
      translate(concat(p, [-bottom_t - 1])) {
        cylinder(d=screw_d, h=bottom_t + 2, $fn=fn_screw);
        cylinder(d1=head_d + 2, d2=screw_d - 0.2, h=(head_d + 2 - screw_d) / 2 + 0.1, $fn=fn_screw); // countersink from below
      }
  }
}

// ---- stick plate (drops into the pocket) + carrier (screws to its posts)
module stick_plate() {
  multmatrix(PAD_M) difference() {
      union() {
        translate([0, 0, -pad_t]) linear_extrude(pad_t) pad_rect(rim + fit);
        multmatrix(SLP)for (p = carrier_posts) translate([p.x, p.y, z_ctop]) cylinder(d=carrier_post_d, h=z_mtop - z_ctop + mod_clear + eps);
      }
      multmatrix(SLP) {
        translate([0, 0, -pad_t - eps]) cylinder(d=stick_hole, h=pad_t + 1);
        translate([0, 0, -stick_chamfer]) cylinder(d1=stick_hole, d2=stick_hole + 2 * stick_chamfer, h=stick_chamfer + eps);
        for (p = carrier_posts) translate([p.x, p.y, z_ctop - 1]) cylinder(d=carrier_pilot, h=z_mtop - z_ctop + 1); // stops 0.5 under the plate
      }
      for (c = pad_screws)
        let (p = pad_screw_pos(c)) translate([p.x, p.y, 0]) {
          translate([0, 0, -pad_t - 1]) cylinder(d=screw_d, h=pad_t + 2);
          translate([0, 0, -(head_d - screw_d) / 2]) cylinder(d1=screw_d, d2=head_d, h=(head_d - screw_d) / 2 + eps);
        }
    }
}
// (part name kept as "stick_carrier"; it is now a cage)
module stick_carrier() {
  ix = [mod_x[0] - cage_fit, mod_x[1] + cage_fit];
  iy = [mod_y[0] - cage_fit, mod_y[1] + cage_fit];
  multmatrix(S) difference() {
      union() {
        // frame around the body, reaching out to the screw bosses
        translate([0, 0, z_cbot]) linear_extrude(carrier_t) difference() {
              translate([carrier_x[0], carrier_y[0]]) square([carrier_x[1] - carrier_x[0], carrier_y[1] - carrier_y[0]]);
              translate([ix[0], iy[0]]) square([ix[1] - ix[0], iy[1] - iy[0]]);
            }
        // corner pads the stick sits on
        for (sx = [0, 1])
          for (sy = [0, 1])
            let (cx = sx == 0 ? ix[0] : ix[1] - cage_pad - cage_fit, cy = sy == 0 ? iy[0] : iy[1] - cage_pad - cage_fit)
            translate([cx, cy, z_cbot]) cube([cage_pad + cage_fit, cage_pad + cage_fit, carrier_t]);
        // corner walls (L shapes) that keep it from sliding
        for (sx = [0, 1])
          for (sy = [0, 1])
            let (
              wx = sx == 0 ? ix[0] - cage_wall : ix[1],
              wy = sy == 0 ? iy[0] - cage_wall : iy[1],
              ax = sx == 0 ? ix[0] - cage_wall : ix[1] - cage_arm,
              ay = sy == 0 ? iy[0] - cage_wall : iy[1] - cage_arm
            ) {
              translate([ax, wy, z_ctop - eps]) cube([cage_arm + cage_wall, cage_wall, cage_wall_h]);
              translate([wx, ay, z_ctop - eps]) cube([cage_wall, cage_arm + cage_wall, cage_wall_h]);
            }
      }
      for (p = carrier_posts) translate([p.x, p.y, z_cbot - 1]) cylinder(d=carrier_screw, h=carrier_t + 2);
    }
}
// thumb cap, in the stick frame with z = 0 at the shaft tip
module knob() {
  zb = knob_gap - shaft_top; // underside of the disc
  cone_h = (knob_d - stem_d) / 2 * 0.75; // ~53 deg underside -> prints without supports
  zt = zb + knob_top; // rim height
  zs = min(-shaft_len, zb - cone_h); // bottom of the knob
  difference() {
    union() {
      translate([0, 0, zs]) cylinder(d=stem_d, h=zb - cone_h - zs + 0.01, $fn=48);
      translate([0, 0, zb - cone_h]) cylinder(d1=stem_d, d2=knob_d, h=cone_h, $fn=96);
      translate([0, 0, zb]) cylinder(d=knob_d, h=knob_top, $fn=96);
      if (knob_grip > 0)
        for (a = [0:360 / knob_grip:359])
          rotate(a) translate([knob_d / 2 - 0.2, 0, zb + 0.6])
              cylinder(d=1.2, h=knob_top - 1.0, $fn=12);
    }
    // thumb dish (spherical)
    let (r = (pow(knob_d / 2 - 1, 2) + knob_dish * knob_dish) / (2 * knob_dish))
    translate([0, 0, zt + r - knob_dish]) sphere(r=r, $fn=128);
    // shaft socket (D shape)
    translate([0, 0, zs - 0.01]) linear_extrude(-zs + 0.3) intersection() {
          // shaft enters from below
          circle(d=shaft_d + knob_fit * 2, $fn=48);
          translate([-(shaft_d / 2 + knob_fit), -(shaft_d / 2 + knob_fit)]) square([shaft_flat + 2 * knob_fit, shaft_d + 2 * knob_fit]);
        }
    translate([0, 0, zs - 0.01]) cylinder(d1=shaft_d + 1, d2=shaft_d, h=0.5, $fn=48); // lead-in
  }
}
PADinv = Rx(-thumb_rot[0]) * Ry(-thumb_rot[1]) * Rz(-thumb_rot[2]) * T(-ap(PAD_M, [0, 0, 0]));

module case_body() {
  if (socket_support) socket_supports();
  difference() {
    union() {
      key_well();
      pad_frame();
      shell();
      intersection() { linear_extrude(L) offset(delta=-0.5) floor_outer2d(); bosses(); } // grow into the wall, never through it
    }
    boss_holes();
    usb_cut();
    key_cuts();
    pad_cuts();
    translate([-L, -L, -L]) cube([2 * L, 2 * L, L]); // nothing below the table
  }
}

// ============================================================ dummies
module dummies() {
  for (c = [0:LC])
    for (r = [0:LR])
      multmatrix(key_M(c, r)) {
        color("#555") translate([0, 0, -sw_body]) linear_extrude(sw_body) square(switch_hole - 0.1, center=true);
        color("#555") linear_extrude(sw_top[1]) square(sw_top[0], center=true);
        color("#444") translate([0, 0, -sw_body - sw_pins]) cylinder(d=1, h=sw_pins);
        // one keycap: tapered from the skirt (just above the switch housing) to the top
        let (z0 = MX ? sw_top[1] - 0.6 : 3.5)
        color("#e8e6e1") translate([0, 0, z0]) linear_extrude(cap_h - z0, scale=MX ? 0.75 : 0.9) offset(r=1.5) offset(delta=-1.5) square(cap_size, center=true);
      }
  multmatrix(S) {
    color("#222") translate([mod_x[0], mod_y[0], z_ctop]) cube([mod_x[1] - mod_x[0], mod_y[1] - mod_y[0], mod_h]);
    color("#333") {
      translate([0, 0, z_mtop]) cylinder(d=14, h=3);
      translate([0, 0, z_mtop]) cylinder(d=shaft_d, h=pad_t + mod_clear + shaft_top);
      translate([0, 0, shaft_top]) knob();
    }
    color("#ccc")for (p = pin_pos) translate([p.x, p.y, z_cbot - 2.5]) cylinder(d=0.8, h=2.5 + carrier_t);
  }
}

// ============================================================ output
// horizontal section for the assembly view (cut_z)
module cut() {
  if (cut_z >= 60)
    children();
  else
    for (i = [0:$children - 1])
      intersection() {
        // one by one, so the colours stay
        children(i);
        translate([-L, -L, -L]) cube([2 * L, 2 * L, L + cut_z]);
      }
}

translate(spin_c) rotate([0, 0, spin_z]) translate(-spin_c) if (part == "assembly")
      cut() {
        color("#7f8fa6") case_body();
        color("#e1b12c") stick_plate();
        color("#2d6a4f") stick_carrier();
        color("#636e72") bottom_plate();
        if (show_dummies) dummies();
        if (show_dummies) color("seagreen") translate([mcu_x - mcu_w / 2, mcu_y0, mcu_standoff]) cube([mcu_w, mcu_l, mcu_board_t]);
        if (show_dummies) color("silver") translate([mcu_x - 4.5, mcu_back - 7, mcu_standoff + mcu_board_t]) cube([9, 7.5, 3.2]);
        if (show_dummies && battery) color("royalblue") translate([bat_x, bat_in0 + bat_plate, bat_z]) rotate([-90, 0, 0]) cylinder(d=bat_d, h=bat_space - 4);
      }
    else if (part == "case")
      case_body();
    else if (part == "stick_plate")
      rotate([180, 0, 0]) multmatrix(PADinv) stick_plate();
    else if (part == "knob")
      translate([0, 0, -min(-shaft_len, knob_gap - shaft_top - (knob_d - stem_d) / 2 * 0.75)]) knob();
    else if (part == "stick_carrier")
      translate([0, 0, -z_cbot]) multmatrix(PADinv) stick_carrier();
    else if (part == "bottom")
      translate([0, 0, bottom_t]) bottom_plate();
    else if (part == "top_view") {
      color("#ccc") floor_outer2d();
      color("#999") floor_inner2d();
      color("#0a0")for (p = all_boss) translate(p) circle(d=boss_d);
      color("#2a2") translate([mcu_x - mcu_w / 2, mcu_y0]) square([mcu_w, mcu_l]);
      color("#f55") projection()for (c = [0:LC]) for (r = [0:LR]) multmatrix(key_M(c, r)) translate([0, 0, -1]) linear_extrude(1) square(15, center=true);
      color("#55f") projection() multmatrix(PAD_M) translate([0, 0, -1]) linear_extrude(1) pad_rect();
    }
