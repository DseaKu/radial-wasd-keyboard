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
//    "socket_holder" hot-swap holder for one MX switch + Kailh socket; print 24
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
part = "assembly"; // [assembly, case, stick_plate, stick_carrier, knob, bottom, socket_holder, top_view]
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
key_clear = 2; // free space under the switch pins + wiring, above the floor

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

/* [Hot-swap (MX)] */
// One printed holder per switch carries a Kailh MX hot-swap socket. Push the
// switch into the plate, push the holder onto its pins from below, glue the
// holder's two side walls to the underside of the plate. Wires are soldered
// to the socket pads once; switches then pull out from the top.
hotswap = true;
hs_size = 17.2; // holder outline (stays clear of the webs between columns)
hs_spacer = 1.6; // plate between switch and socket (like a PCB)
hs_slot = 2.0; // slot for the socket (socket ~1.85 high)
hs_floor = 1.0; // floor under the socket
hs_wall = 1.4; // side walls up to the plate underside (glue faces)
hs_fit = 0.15; // play in the socket slot
// socket geometry, top view, switch centre = origin (Kailh CPG151101S11 / standard MX footprint)
hs_pins = [[-3.81, 2.54], [2.54, 5.08]]; // switch pins = socket sleeves
hs_pads = [[-7.085, 2.54], [5.842, 5.08]]; // solder tabs
hs_pad = [2.6, 2.6];
hs_slot_x = [-9.5, 7.35]; // socket incl. tabs (open on the left: the long tab sticks out there)
hs_slot_back = 7.6; // the socket slides in from the front (-y) up to here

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
post_s = 0.1;

/* [Bottom plate + screw posts] */
bottom_t = 2;
boss_d = 6;
boss_h = 5;
boss_hole = 1.8; // 1.8 = M2 self-tapping, 3.2 = M2 heat-set insert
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
corner_top = 30; // height of the squared-off inner back corner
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
HS = hotswap && MX;
hs_h = hs_spacer + hs_slot + hs_floor; // holder below the switch housing
key_low = [for (sx = [-1, 1]) for (sy = [-1, 1]) [sx * 7, sy * 7, -(sw_body + (HS ? hs_h : sw_pins) + 1.5)]];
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
// corner posts of a key tile (key frame)
function kc(corner) =
  let (hx = mount_w / 2 - post_s / 2, hy = mount_h / 2 - post_s / 2) corner == "tl" ? [-hx, hy] : corner == "tr" ? [hx, hy] : corner == "bl" ? [-hx, -hy] : [hx, -hy];
module post() { translate([-post_s / 2, -post_s / 2, -web_t]) cube([post_s, post_s, web_t]); }
module kpost(c, r, corner) { multmatrix(key_M(c, r)) translate(kc(corner)) post(); }
// corner posts of the stick pad (pad frame)
function pc(corner) =
  corner == "tl" ? [pad_x[0], pad_y[1]]
  : corner == "tr" ? [pad_x[1], pad_y[1]]
  : corner == "bl" ? [pad_x[0], pad_y[0]] : [pad_x[1], pad_y[0]];
module ppost(corner) { multmatrix(PAD_M) translate(pc(corner)) post(); }

module key_well() {
  for (c = [0:LC]) for (r = [0:LR]) multmatrix(key_M(c, r)) keyhole();
  // webs between neighbouring keys
  for (c = [0:LC]) for (r = [0:LR - 1]) hull() { kpost(c, r, "tl"); kpost(c, r, "tr"); kpost(c, r + 1, "bl"); kpost(c, r + 1, "br"); }
  for (c = [0:LC - 1]) for (r = [0:LR]) hull() { kpost(c, r, "tr"); kpost(c, r, "br"); kpost(c + 1, r, "tl"); kpost(c + 1, r, "bl"); }
  for (c = [0:LC - 1]) for (r = [0:LR - 1]) hull() { kpost(c, r, "tr"); kpost(c + 1, r, "tl"); kpost(c, r + 1, "br"); kpost(c + 1, r + 1, "bl"); }
}

// ============================================================ stick pad (in the case)
module pad_rect(inset = 0) { translate([pad_x[0] + inset, pad_y[0] + inset]) square([pad_x[1] - pad_x[0] - 2 * inset, pad_y[1] - pad_y[0] - 2 * inset]); }
function pad_screw_pos(corner) =
  let (p = pc(corner)) [p.x + (p.x < 0 ? 1 : -1) * pad_screw_inset, p.y + (p.y < 0 ? 1 : -1) * pad_screw_inset];
module pad_frame() {
  multmatrix(PAD_M) {
    translate([0, 0, -pad_frame_t]) linear_extrude(pad_frame_t) pad_rect();
    for (c = pad_screws) let (p = pad_screw_pos(c)) translate([p.x, p.y, -pad_frame_t - 4]) cylinder(d=5.5, h=4 + eps);
  }
}
module pad_cuts() {
  multmatrix(PAD_M) {
    translate([0, 0, -pad_t]) linear_extrude(pad_t + 10) pad_rect(rim); // pocket, stick plate drops in flush
    // only as deep as the stick unit (+ margin): deeper, it cuts through the side wall near the floor
    translate([0, 0, z_low - 5]) linear_extrude(-(z_low - 5) + eps) difference() {
          // through, leaves a ledge + screw tabs
          pad_rect(rim + ledge);
          for (c = pad_screws) translate(pad_screw_pos(c)) circle(d=5.5);
        }
    for (c = pad_screws) let (p = pad_screw_pos(c)) translate([p.x, p.y, -pad_frame_t - 5]) cylinder(d=1.8, h=pad_frame_t + 5);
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

corner_pt = [ap(key_M(LC, LR - 1), [kc("tr").x + wall_xy, kc("tr").y, wall_z]).x, back_out - wall_t, corner_top];

// boundary entries: ["K", col, row, corner, dx, dy] or ["P", corner, dx, dy] (directions in the key/pad frame)
// ["W", [x, y, z], [dx, dy]]: a straight vertical wall at a world point (inner top edge)
function eM(e) = e[0] == "K" ? key_M(e[1], e[2]) : e[0] == "W" ? T([0, 0, 0]) : PAD_M;
function eP(e) = e[0] == "K" ? kc(e[3]) : e[0] == "W" ? e[1] : pc(e[1]);
function eP3(e) = e[0] == "W" ? e[1] : concat(eP(e), [0]);
function eD(e) = e[0] == "K" ? [e[4], e[5]] : e[0] == "W" ? e[2] : [e[2], e[3]];
function wl(e, i) =
  let (d = eD(e), wt = wall_t) e[0] == "W" ? (i == 1 ? [d.x * wt, d.y * wt, 0] : i == 2 ? [0, 0, -0.02] : [d.x * wt, d.y * wt, -0.02])
  : i == 1 ? [d.x * wall_t, d.y * wall_t, -1]
  : i == 2 ? [d.x * wall_xy, d.y * wall_xy, wall_z]
  : [d.x * (wall_xy + wall_t), d.y * (wall_xy + wall_t), wall_z];
module wall_seg(a, b) {
  hull()for (e = [a, b])
    multmatrix(eM(e)) translate(eP(e)) {
        post();
        for (i = [1:3]) translate(wl(e, i)) post();
      }
  hull()for (e = [a, b])
    for (i = [2, 3]) {
      multmatrix(eM(e)) translate(eP(e)) translate(wl(e, i)) post();
      let (q = ap(eM(e), eP3(e) + wl(e, i))) translate([q.x, q.y, 0]) cube([post_s, post_s, eps]);
    }
}
boundary = [
  // pinky side
  for (r = [0:LR]) each [["K", 0, r, "bl", -1, 0], ["K", 0, r, "tl", -1, 0]],
  // back
  for (c = [0:LC]) each [["K", c, LR, "tl", 0, 1], ["K", c, LR, "tr", 0, 1]],
  // inner back corner, squared off so the cell fits (straight back wall, straight side wall)
  ["W", corner_pt, [0, 1]],
  ["W", corner_pt, [1, 0]],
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
  ["K", 0, 0, "bl", -1, 0],
];
module walls() { for (i = [0:len(boundary) - 1]) wall_seg(boundary[i], boundary[ (i + 1) % len(boundary)]); }

// top surface between the key well and the stick plate
module thumb_connectors() {
  // thin triangles, so nothing reaches under the keys
  hull() { kpost(LC, 0, "bl"); kpost(LC, 0, "br"); ppost("tl"); }
  hull() { kpost(LC, 0, "br"); ppost("tl"); ppost("tr"); }
  hull() { kpost(LC, 0, "br"); kpost(LC, 0, "tr"); ppost("tr"); }
  hull() { kpost(LC - 1, 0, "br"); kpost(LC, 0, "bl"); ppost("tl"); }
  hull() { kpost(LC - 1, 0, "bl"); kpost(LC - 1, 0, "br"); ppost("tl"); }
  hull() { kpost(LC - 1, 0, "bl"); ppost("tl"); ppost("bl"); } // closes the corner in front of the middle finger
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
          for (c = pad_screws) translate(pad_screw_pos(c)) circle(d=5.5 + 2 * ss_gap);
        }
}

// ---- floor outline: outer / inner wall points at the floor
function wall_floor(e, i) = let (q = ap(eM(e), eP3(e) + wl(e, i))) [q.x, q.y];
module floor_outer2d() { polygon([for (e = boundary) wall_floor(e, 3)]); }
module floor_inner2d() { polygon([for (e = boundary) wall_floor(e, 2)]); }

// ---- screw posts in the wall corners
function boss_pos(i) =
  let (e = boundary[i], d = eD(e), q = ap(eM(e), concat(eP(e), [0]) + [d.x * (wall_xy - boss_d / 2 + 1), d.y * (wall_xy - boss_d / 2 + 1), wall_z])) [q.x, q.y];
// extra posts in the battery bay: behind the tube end block, and in the front corner
all_boss = [for (i = boss_at) boss_pos(i)];
module bosses() {
  for (p = all_boss) translate(p) cylinder(d=boss_d, h=boss_h);
}
module boss_holes() {
  for (p = all_boss) translate(concat(p, [-1])) cylinder(d=boss_hole, h=boss_h);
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
module usb_cut() {
  translate([mcu_x + usb_dx, mcu_back - 1, usb_z]) rotate([-90, 0, 0])
      linear_extrude(wall_t + wall_xy + 10) offset(r=1.5) offset(delta=-1.5) square([usb_w, usb_h], center=true);
}

// ---- battery bay
// top surface over the squared-off corner
module corner_roof() {
  hull() { kpost(LC, LR, "tr"); kpost(LC, LR, "br"); translate(corner_pt) post(); }
}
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
        cylinder(d=screw_d, h=bottom_t + 2);
        cylinder(d1=head_d + 2, d2=screw_d - 0.2, h=(head_d + 2 - screw_d) / 2 + 0.1); // countersink from below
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
      thumb_connectors();
      walls();
      intersection() { linear_extrude(L) offset(delta=-0.5) floor_outer2d(); bosses(); } // grow into the wall, never through it
      corner_roof();
    }
    boss_holes();
    usb_cut();
    key_cuts();
    pad_cuts();
    translate([-L, -L, -L]) cube([2 * L, 2 * L, L]); // nothing below the table
  }
}

// ============================================================ dummies
// ---- hot-swap socket holder (key frame: z = 0 = plate top, switch housing ends at -sw_body)
module socket_holder() {
  z0 = -sw_body - hs_h; // holder bottom
  difference() {
    union() {
      translate([-hs_size / 2, -hs_size / 2, z0]) cube([hs_size, hs_size, hs_h]);
      // glue walls left + right, up to the plate underside (clips sit front/back, they stay free)
      for (s = [-1, 1]) translate([s > 0 ? hs_size / 2 - hs_wall : -hs_size / 2, -hs_size / 2 + 1, -sw_body - eps]) cube([hs_wall, hs_size - 2, sw_body - plate_t + eps - 0.05]);
    }
    // switch: centre post, PCB pegs, pins
    translate([0, 0, z0 - 1]) cylinder(d=4.3, h=hs_h + 2);
    for (s = [-1, 1]) translate([s * 5.08, 0, z0 + hs_floor]) cylinder(d=1.9, h=hs_h);
    for (p = hs_pins) translate([p.x, p.y, z0 + hs_floor]) cylinder(d=2.3, h=hs_h);
    // socket slot, open to the front
    translate([hs_slot_x[0] - hs_fit, -hs_size, z0 + hs_floor]) cube([hs_slot_x[1] - hs_slot_x[0] + 2 * hs_fit, hs_slot_back + hs_size + hs_fit, hs_slot]);
    // windows under the solder tabs (wires go out below)
    for (p = hs_pads) translate([p.x - hs_pad[0] / 2, p.y - hs_pad[1] / 2, z0 - 1]) cube([hs_pad[0], hs_pad[1], hs_floor + 2]);
    // inside the switch footprint the clips + housing need room
    translate([-7.2, -7.2, -sw_body]) cube([14.4, 14.4, sw_body]);
  }
}
module holders() { if (HS) for (c = [0:LC]) for (r = [0:LR]) multmatrix(key_M(c, r)) socket_holder(); }

module dummies() {
  for (c = [0:LC])
    for (r = [0:LR])
      multmatrix(key_M(c, r)) {
        color("#555") translate([0, 0, -sw_body]) linear_extrude(sw_body) square(switch_hole - 0.1, center=true);
        color("#555") linear_extrude(sw_top[1]) square(sw_top[0], center=true);
        color("#444") translate([0, 0, -sw_body - sw_pins]) cylinder(d=1, h=sw_pins);
        if (HS) color("#b33") socket_holder();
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
    else if (part == "socket_holder")
      translate([0, 0, sw_body + hs_h]) socket_holder();
    // floor on the bed; print 24 (+ spares)
    else if (part == "top_view") {
      color("#ccc") floor_outer2d();
      color("#999") floor_inner2d();
      color("#0a0")for (p = all_boss) translate(p) circle(d=boss_d);
      color("#2a2") translate([mcu_x - mcu_w / 2, mcu_y0]) square([mcu_w, mcu_l]);
      color("#f55") projection()for (c = [0:LC]) for (r = [0:LR]) multmatrix(key_M(c, r)) translate([0, 0, -1]) linear_extrude(1) square(15, center=true);
      color("#55f") projection() multmatrix(PAD_M) translate([0, 0, -1]) linear_extrude(1) pad_rect();
    }
