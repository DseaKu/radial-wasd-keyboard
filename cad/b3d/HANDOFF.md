# Temporary Handoff for Claude (`/design-harness`)

*Saved cleanly on pause — delete this file once the task is complete.*

## Goal (User's Request)
Simplify and clean up `cad/b3d/case.py` (starting from commit `4d5bc9e` — the smooth swept rounded-rim NURBS design, **NOT** boxy/faceted polygons):
1. **Faster build** (was ~45 s; now **~18 s**, can be trimmed further if needed).
2. **Flush rim ("mach den Rand bündig, so dass du nicht diese komischen Hügel brauchst"):**
   - Remove the peaked ridge at the stick-plate `tr` corner.
   - Remove the deep rippled sunken gutter around the stick plate.
   - Remove the wavy bumps / creases along the key-well outer rim.
3. **Remove all break-out socket support sheets** ("key placeholders"): all 24 switch holes and the stick opening are cleanly open.
4. **Invariants:** Keep `cad/b3d/geometry.py` and `goal_cad/` untouched; keep all 10 checks in `cad/b3d/check.py` passing; keep exact `4.00 mm` bottom countersinks (`2.30 mm` through-hole); keep `case.stl` and `bottom.stl` valid single watertight solids.

## Current State on Disk (Verified)
- **Modified files:** `cad/b3d/case.py` (uncommitted Round 1 smooth flush-rim redesign), plus freshly built:
  - `cad/case.stl` (**4.4 MB**, down from 8.3 MB; `valid=True`, `solids=1`, `vol=108,685 mm³`)
  - `cad/bottom.stl` (**598 KB**; `valid=True`, `solids=1`, `vol=34,635 mm³`)
  - `cad/b3d/case.step` and `cad/b3d/bottom.step`
- **Build & check timing:**
  - `Rim math`: `0.02 s` (`perimeter=524 mm`, `rim z=[16.4, 50.9]`, `usb_out=64.55`)
  - `Rim wall + USB`: `0.36 s`
  - `Top deck`: `0.52 s`
  - `Stick pod` (pre-cut): `0.62 s`
  - `Key well` (pre-cut): `1.33 s`
  - `Final case`: **`17.67 s`** (down from ~43.3 s by cutting switch holes, stick pocket, and USB locally before merging)
  - `Final bottom`: **`18.97 s`**
  - `cad/b3d/.venv/bin/python cad/b3d/check.py`: **10/10 PASS** (`0.00 mm³` interference across 24 keycaps, 24 switches, stick unit, 18650 battery, MCU/USB-C, 7 screw bosses).
- **Subagents:** All previous agents stopped cleanly.

## Visual Inspection Notes (Look at `/tmp/clean_*.png`)
Renders from the previous Designer pass exist at:
- `/tmp/clean_top.png`
- `/tmp/clean_iso_fr.png`
- `/tmp/clean_iso_bl.png`
- `/tmp/clean_stick_peak.png`
- `/tmp/clean_stick_gutter.png`
- `/tmp/clean_key_edge.png`
- `/tmp/clean_bottom.png`

**Already much better:**
- Smooth rounded rim aesthetic preserved (no ugly boxy/faceted polygons).
- Rippled sunken stick gutter is gone (`clean_stick_gutter.png`).
- Wavy bumps/creases along key-well outer rim are gone (`clean_key_edge.png`).
- All break-out socket support sheets are removed.

**What to inspect & polish next (start with Inspector on the fresh `cad/case.stl`):**
1. Re-render `/tmp/clean_*.png` from the latest `cad/case.stl` + `cad/bottom.stl` (the files at `/tmp/clean_*.png` are 3 minutes older than the final `19:54` `case.py` edit).
2. Check **`clean_stick_peak.png` / `clean_iso_fr.png`**: the rounded rim tubes on the left and right sides of the stick pod rise slightly as two small vertical "ears/rolls" at the stick-pod back corners (`tl`/`tr`), and the top-back edge of `pad_frame` still shows a small step against the deck. Smooth/blend that rim crest cleanly so it flows flush into the key-well deck without protruding tube rolls.
3. Investigate the STL export warning: `Warning: 1 face has been skipped due to null triangulation` (check if a degenerate sliver face exists in `case` and clean it up).
4. Verify all 7 bottom-plate countersinks still measure exact `4.00 mm` at `z=0` / `2.30 mm` through-hole, and check `make cad` end-to-end.
5. Delete this `cad/b3d/HANDOFF.md` file when done.

## Quick Resume Command for Claude
You can tell Claude:
> `/design-harness read cad/b3d/HANDOFF.md and continue from the Inspector step`
