# Epic model brief: ONE model, built by ONE helper

You build exactly one model for the phone game "Pip the Cartographer". Your task card is
`/home/claude/work/models/<group>/<model>/TASK.md` (what to build, which picture, size, triangle aim, moves, the make name).
Other helpers build the other models of the same group, one model each; the lead packs them together afterwards.

## Christopher's rule (non-negotiable)
"Sculpt a highly detailed model (a million triangles or more), bake it onto a simpler game model, and paint the model from
images that already exist." No invented textures where the art shows the surface. Christopher can't code: your final report
is plain words and simple numbers.
Small props: the dense sculpt can be a few hundred thousand triangles when the object is tiny (the task card says); everything
else is at least 1,000,000.

## Read first (read-only)
- `tools/BRIEF.md` (creatures and characters) or `tools/BRIEF_PROPS.md` (items, props, plants): the method and every lesson
  learned so far. Your task card says which. Both use OLD paths; the real ones in this workspace are:
  `/home/claude/work/app.js` and `game/app.js` = `src/app.js` (a link), `tex.json` = `src/tex.json`, `models/BRIEF.md` =
  `tools/BRIEF.md`, the Pip pipeline `tools/*.py` = `tools/pip-bake/*.py`, `vendor/three.module.js` exists (three r170).
- The finished example your task card names (its `tools/` scripts, `*_cmp.png`, `*_moves.png`, `.js`). Copy its scripts into
  your folder and adapt them; don't start from nothing. In short: single three-quarter drawings (kit sheets) ->
  `models/builds/tools` (fit.py works out each drawing's camera) and `models/flora/tools` (plants, fronds, leaves);
  turnarounds -> `models/bramble/tools` (NPC), `models/mosslug/tools`, `models/rootback/tools`; held items -> `models/gear/tools`
  (and how `makePip` in src/app.js holds the Clover Blade); glow masks -> `models/glimmerwing`, `models/builds` (torch, windows).
- `tools/epic/core.js.tmpl`: the group helpers your code calls (material, meshes, pivots, one-shots).

## Isolation
- Work ONLY inside `/home/claude/work/models/<group>/<model>/`. Never edit src/, tools/, another model's folder, or the group's
  own files (`models/<group>/<group>.js`, `.tex.json`, `models.txt`). Don't run git. Don't publish anything.
- One other helper runs at the same time. The machine has about 7 GB of memory and 2 CPUs: keep the dense sculpt about 1-2.5M
  triangles, free big arrays when done, never run two heavy Python jobs at once, and delete dense intermediate files over
  200 MB when you finish (keep the scripts so `run_all.sh` can rebuild them).

## What you hand over (the packer reads exactly these)
1. `out/game.npz`: `names` (array of piece names, short, lowercase, e.g. 'body', 'wheel', 'lid'), and per piece `pos_<name>`
   (N,3 float32, metres, the model's own frame: base at y = 0, facing +z, centred on its footprint unless the card says
   otherwise), `uv_<name>` (N,2 float32 in 0..1 of YOUR tile, v pointing up, image row 0 = v 1), `idx_<name>` (M,3 int).
   Optional `fx_<name>` (N, uint8) = per-vertex brightness for additive light pieces (flames, water sheets, glints).
   Optional `sw_<name>` (N, uint8, 0 = still, 255 = full) = wind-sway weight for plants, cloth and ropes: the material made with
   `make<Group>Mat({ sway: metres })` moves those vertices (set `mat.userData.u.uTime.value = <group>T(root, t)` in anim()).
   Under 65,536 vertices per piece. Pieces that move are separate pieces, stored in place (not re-centred): the code puts them
   on a pivot with `<group>Pivot('<key>.<piece>', mat, [x, y, z])`.
2. `out/tile.png`: your painted atlas tile, RGBA, square, the size on your card. Alpha is the glow mask: 255 = no glow,
   55 = full glow (only where something truly glows: lit windows, lantern glass, embers, crystals, wax seal...). Dilate the
   painted islands a few texels so nearest filtering never shows seams.
3. `meta.json`: `{ "key": "<card key>", "label": "...", "make": "<card make name>", "acts": ["one-shot names"],
   "note": "one plain sentence for the viewer", "walk": true (characters with a walk cycle only), "sunk": true (only if parts reach below y = 0, like a well shaft), "dense": <dense triangle count>, "doc": "<make>(): size, parts, floor, one-shots",
   "rig": { pivots, floor, lengths... whatever numbers your code reads with <group>Rig('<key>') } }`.
4. `<model>.js`: your `make<Thing>()` function(s). Use the helpers (replace `<group>` with the group name, `<Group>` with it
   capitalised): `<group>Init()`, `make<Group>Mat({ glow, tint, lit, side })`, `make<Group>FxMat(amt)`,
   `<group>Mesh('<key>.<piece>', mat)`, `<group>Pivot(name, mat, [x,y,z])`, `<group>Rig('<key>')`, `<group>Tris(names)`,
   `<group>Names('<key>')`, `<group>Common(root, mats, fxMats)` (adds setFade and setFlash), `<group>Start(root, name)` +
   `<group>Act(root, dt, { name: seconds })` for one-shots, `<group>T(root, t)` for the clock.
   Set `root.userData = { tris, pieces, parts: { named pivot groups }, anim(root, t, moving, dt), play(name), ... }` then call
   `<group>Common`. Characters: `moving = true` means the walk cycle. Honour `root.userData.pose` (frozen frames: `{ t, still,
   act, at, moving }`) the way the existing models do, so the proof pictures can freeze any moment.
   Floors Pip can stand on: keep the top flat and set `userData.floor = { y, w, d }` or `{ y, r }` in the model's frame (add
   `part: '<pivot name>'` if the floor rides on a moving part). Lines Pip climbs or walks up: `userData.line = { a: [x,y,z], b: [x,y,z] }`.
   Any other top-level name you add must start with `<group><Model>` (e.g. `covefolkOdoWalk`) so files never clash.
5. Proof (Christopher checks these): `<model>_cmp.png` (your game model at each drawn view's angle and scale, beside the art crop,
   with the triangle count and outline overlap printed on it), `<model>_moves.png` (frozen frames of each motion and one-shot,
   labelled), and `report.json`: `{ tris, dense, iou: { view: value }, tex_kb, parts, floor, acts, mismatches: ["..."] }`.
6. `tools/` with your scripts and `run_all.sh` that rebuilds everything from the art.

## Testing on the game's look
- `python3 tools/epic/pack.py <group> --only <model>` packs just your model into `models/<group>/<model>/out/test/`
  (`<group>.js`, `<group>.tex.json`, the atlas) and prints triangles and page size. It also warns about name clashes.
- `python3 tools/epic/shoot.py job.json` renders it in headless Chrome with the game's lights and material (job format at the top
  of shoot.py): `/models/<group>/<model>/out/test/<group>.js` and `.tex.json` are the URLs. `"mask": true` also saves a
  green-screen copy for outline scores; `"rows": 360` renders at game resolution. Small fov (4°) with a long distance is close to
  the flat drawings' projection; or fit the camera per drawing like `models/builds/tools/fit.py`.

## Quality bar
- Outline overlap (IoU) with each drawn view: aim for 0.85 or better (Pip got 0.82-0.92). Report what you got, honestly.
- Triangles at or under the card's Aim; never over its Ceiling. Go lower when the side-by-side still holds.
- Colours, marks and patterns come from the art. Small marks (spots, rivets, studs, flowers, buckles) placed once in 3D.
- Don't add parts the art doesn't show. When views disagree, follow the clearest one and say so.
- Stop polishing once it clearly matches; don't loop for small gains. If something can't be done, say so plainly.

## Report back (short, plain words)
Triangles, dense sculpt count, IoU per view, page KB (from pack --only), the proof image paths, the parts and floor, and an
honest list of what still doesn't match the art.

## Small props (aim under 1,000 triangles): keep the job lean
- Start from `models/coveworks/conchpost/tools/` (a finished single-drawing kit prop on this kit): copy its scripts and change
  only what your object needs. Expect about 30-40 minutes, not hours.
- One camera fit, one sculpt, one paint, one bake, one proof round. Fix only clear faults (wrong colours, missing drawn parts,
  floating bits); don't chase the last few points of outline overlap.

## Lessons from Batch 1 (the lead's reviews)
- **Paint only from the art.** Never draw a pattern yourself (stripes, plaid, planks) where the art shows the surface: project the
  drawing. When a source is dirty (shadow smears, neighbouring colours, background), reject the bad source pixels and fill the holes
  from the nearest accepted pixel on the same surface. That fixes mottling without inventing anything.
- **Keep colours clean.** No background or neighbouring-part colours on faces seen side-on (sleeves, shell sides, wall edges).
  Each part takes colours only from its own pixels in the drawing, kept a couple of pixels away from the outline.
- **Model every drawn piece** (ropes, straps, buckles, lanterns, railings, chains) as clean faceted solids. Nothing floats; every
  stone is whole; match drawn thicknesses (limbs, posts, legs were too thin at first more than once).
- **Open things are open.** Wheels have real spokes with gaps, not a painted disc; hollow shafts are hollow.
- **Kit sheets are one view.** Mirror or turn the drawn faces for the hidden back and say so. On these kits the sheet's camera is
  usually 12-17 degrees down; reuse a finished neighbour's camera when your object has no ground mark.
- **Finished models on this kit to copy from:** `models/covefolk/{odo,snapclaw,shellback}` (characters, a turtle),
  `models/coveworks/*` (buildings, structures, moving parts, tiling sections), `models/palms/*` (plants with sway, magenta key),
  `models/survey/*` (green-screen key, glow masks, held items with `out/piptest.js` for the real Pip).
- **Proportions beat the card's numbers** when they disagree; report what you kept.
- `xatlas` packing can crash now and then; retry it once in `run_all.sh`.
