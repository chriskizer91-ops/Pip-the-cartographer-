# Task card: Windmill upgrade (rideable sails + cap balcony), approved by Christopher

Level 1 ("Windmill Rise") lets Pip ride a windmill sail up to the cap. Upgrade the EXISTING windmill in the `builds` group
(Fence, Signpost, Bounce Mushroom, Torch, Windmill), built by `models/builds/tools/` from `art/reference/world/environment_kit_b.png`.

## What to change (windmill only)
1. **Each sail its own piece.** `sculpt.py` already builds the four sails separately (`w_sail0..3`) and merges them into `msail`.
   Keep them as four pieces (`msail0..3`), each re-centred on the hub and placed in its own pivot group inside the turning hub
   group, so `userData.sails` still turns everything together (keep `sailSpeed`, `sailAng`, `pose.sail` working exactly as now).
2. **A flat board on each sail Pip can stand on.** The drawn sails are lattice frames. Add a flat plank board across the inner
   part of each sail's lattice (no wider than the drawn frame, a few cm thick), painted from the drawn sail timber, so its top is a
   floor. Report it as `userData.boards = [{ part: <that sail's pivot group>, y, w, d }]`, each in that sail's own frame (the
   level converts it to world space every frame as the sails turn). Say in your report how big a board is next to Pip (2.7 m tall).
3. **A small balcony around the cap**, just under the roof cone where the timber band is: a ring deck (about 0.8 m deep) with a
   low railing of posts and a rail, painted from the windmill's own drawn timber (the band and the door frame). It's a floor:
   `userData.floor = { y, r, rIn }` (ring between rIn and r). The art doesn't show it, so keep it plain and in the same style,
   and say so.
4. Keep the triangle count reasonable: the windmill was 1,780; aim under 2,600 with the boards and balcony.

## Rules
- Christopher's rule still applies: dense sculpt, paint from the existing art (the windmill's drawing), bake. Run the group's
  whole pipeline (`tools/run_all.sh`), because the five builds share one atlas.
- **The other four builds (fence, signpost, mushroom, torch) must come out the same**: same triangle counts and the same look.
  Show it with the regenerated `builds_cmp.png` and say if anything moved.
- Paths: the old scripts use another workspace's paths (`W + 'refs/batch6/environment_kit_b.png'` and similar). The sheets are in
  `art/reference/world/` here; `app.js`/`game/app.js` = `src/app.js` (a link). Fix paths in the scripts' config only.
- Work only in `models/builds/`. Do not edit `src/`; the lead pastes the new `builds.js` into `src/app.js`. Never run git.
- Proof: regenerate `builds_cmp.png` and `builds_moves.png`, and add `windmill_ride.png`: the windmill with the game's Pip
  (see `models/survey/spyglass/out/piptest.js` for loading the real Pip on the test stage) standing on a sail board at three
  sail angles (bottom, side, top), plus Pip on the balcony.

## Report back (plain words)
Triangles (windmill and the other four), dense count, board size and floor numbers, page KB of `builds.tex.json`, image paths,
and an honest list of what doesn't match the art.
