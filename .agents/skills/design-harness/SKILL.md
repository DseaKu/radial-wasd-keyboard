---
name: design-harness
description: >-
  Run an iterative Designer + Inspector subagent loop for build123d CAD work in
  this repository. Use when the user starts a request with "design-harness"
  (or "/design-harness"), or asks to design, redesign, refine, or match a CAD
  part (case, bottom plate, stick plate, stick carrier, knob) using a designer
  and inspector working together until verified.
---

# Design Harness (CAD Designer + Inspector Loop)

Iteratively design and verify `build123d` CAD parts in `cad/b3d/` using two
separate agents coordinated in a loop: a **Designer** that modifies and builds
the geometry, and a strict **Inspector** that renders, measures, and judges it.

This workflow is tool-agnostic: use your harness's subagent mechanism
(Antigravity `define_subagent` / `invoke_subagent`, Claude Code subagents /
`Task`, etc.) and pin whichever model the user asks for.

## Project Context

- **CAD source:** `cad/b3d/` (`geometry.py`, `case.py`, `parts.py`, `check.py`)
- **Python env:** `cad/b3d/.venv/bin/python`
- **Build & verify commands:**
  - `make cad` — builds all 5 STLs in `cad/`, `.step` files in `cad/b3d/`, and runs `check.py`
  - `cad/b3d/.venv/bin/python cad/b3d/case.py` — rebuilds `case.stl`, `bottom.stl` (+ `.step`)
  - `cad/b3d/.venv/bin/python cad/b3d/parts.py` — rebuilds `stick_plate.stl`, `stick_carrier.stl`, `knob.stl` (+ `.step`)
  - `make -C cad check` — runs automated B-rep clearance & validity checks only
- **Invariants:**
  - Do **not** move fixed component positions in `cad/b3d/geometry.py` unless the user explicitly asks to.
  - Do **not** modify any reference directory (e.g., `goal_cad/`).

## Roles

### 1. Designer Agent
- **Owns:** editing the relevant `cad/b3d/*.py` file(s) (`case.py`, `parts.py`, and `check.py` only when adding requested checks).
- **Must NOT:** edit any reference folder (e.g., `goal_cad/`) or change `cad/b3d/geometry.py` unasked.
- **Per round:**
  1. Read the current round's brief or the Inspector's numbered defects.
  2. Make minimal, clean `build123d` / OpenCascade B-rep edits.
  3. Rebuild the changed part(s) and run `cad/b3d/.venv/bin/python cad/b3d/check.py`.
  4. Render quick preview PNGs into `/tmp/` and inspect them visually before handing back.
  5. Report concisely: files changed, build time, STL sizes/volumes, exact `check.py` result, and any known remaining gaps or intentional trade-offs.

### 2. Inspector Agent
- **Owns:** strict visual and programmatic verification.
- **Must NOT:** edit `cad/b3d/case.py`, `cad/b3d/parts.py`, `cad/b3d/geometry.py`, or any reference folder.
- **Per round:**
  1. Render multi-angle PNGs into `/tmp/cmp_*.png` covering at least: top, front-right iso, back-left iso, bottom/underside, and close-ups of any modified area (side-by-side from matching cameras when comparing against a reference STL).
  2. Open and visually inspect **every** rendered PNG.
  3. Run `cad/b3d/.venv/bin/python cad/b3d/check.py` and verify exact output.
  4. Check programmatically where relevant (bounding boxes, volumes, hole diameters, wall thickness, single watertight solid).
  5. Return a structured verdict:
     - **`VERDICT: PASS`** or **`VERDICT: FAIL`**
     - **Checklist table** (`PASS`/`FAIL` per criterion with brief evidence)
     - **Concrete defects to fix** (numbered, highest priority first, with exact coordinates/views/dimensions)

## Default Inspection Checklist

Adapt to the part being worked on, keeping applicable items:

1. **Validity & topology:** valid B-rep, single watertight solid (no floating shards, slits, or z-fighting).
2. **Silhouette & proportions:** matches the user's goal (and reference STL if provided).
3. **Surface quality:** smooth continuous edges, rims, blends, fillets, and chamfers where intended.
4. **Enclosures & seams:** no unintended gaps, holes, or thin spots (e.g., thumb-pod walls, deck-to-rim seam, USB-C opening).
5. **Printability:** required break-out supports, chamfers, overhangs, and orientations are intact.
6. **Mechanical features:** hole diameters, countersinks, bosses, cradles, and pockets match dimensions and fit together.
7. **Clearances:** all `cad/b3d/check.py` checks pass.

## Loop Procedure (Coordinator)

1. **Clarify the goal & invariants:** Identify target part(s), acceptance criteria, optional reference STL, and whether the user requested a specific model for the agents.
2. **Create/prepare the Designer and Inspector agents** using the role instructions above. Keep both alive across rounds so they retain context.
3. **Round 1:**
   - Start with the **Designer** if changes are already known, or the **Inspector** first if auditing an existing part.
   - After the Designer finishes, send its summary to the **Inspector** for verification.
4. **Iterate:**
   - On **`VERDICT: FAIL`**: forward only the concrete numbered defects and relevant PNG paths back to the **Designer** for the next round, then re-run the **Inspector** to verify the fixes.
   - On **`VERDICT: PASS`**: exit the loop and proceed to step 5.
5. **Guardrails:**
   - Cap at **5 rounds** by default (or ask the user before continuing if progress stalls or a fix would require changing fixed invariants in `geometry.py`).
   - Do not declare victory on a Designer's self-report alone — always finish with an Inspector `VERDICT: PASS`.
6. **Final report:** Summarize round count, key changes made, final build time/sizes/volumes, `check.py` result, and paths to the final rendered PNGs.
