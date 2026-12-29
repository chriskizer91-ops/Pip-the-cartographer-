# The once-over (Dec 28, 2026): shared rules for everyone working on it

Christopher asked for: Pip the Cartographer to look better, "a faceted like low poly aesthetic but elevating the
visual detail", and the whole thing, gameplay included, given "a solid once-over". He also said: use the fantasy
resources, use all of the anthropomorphic characters, **do not use the witches** (no Io, no Kore, no human witch forms).

**The picture to aim at** is his own concept: `art/reference/concept/tropical_cove_concept.png`. Warm low sun, real cast
shadows, chunky stone, shaggy grass edges, sparkling water, big clouds, hazy layered hills. Crisp facets, not chunky pixels.

His standing rules: plain words, uncluttered phone screen (Pixel 7a, 412 x 915, one thumb each side), real-time combat,
FF9 is a reference for feel only, his models and art are kept (never redesign a character), world lore is his to decide.
New spoken lines are kept short, friendly and about what is on screen, and are listed in the report as "for Chris to check".

## Work branches (git worktrees under /home/user/wt/, made from `claude/zen-hopper-3ck426`)

| Branch | Does | Owns (edits only these) |
|---|---|---|
| hub (main checkout) | light, sky, shadows, land, water, camera | `shared/look.js`, `shared/land.js`, `shared/plants.js`, `levels/*-kit.js` land parts, `shared/play.js`: create/load/resize/camera/render parts |
| `wip/combat` | foes that fight, combos, items that do things, effects | `shared/combat.js`, `shared/fx.js` (new), `shared/folk.js` foes, `shared/play.js`: begin/attack/hurt/foe loop/sword-hit parts, the foe brains in the kits |
| `wip/hud` | the screen, talking, goals, coins that last, Bramble's shop | `shared/hud.js`, `shared/shop.js` (new), `levels/shell.html`, `levels/page.js`, `levels/game.js`, `shared/journey.js`, `shared/play.js`: folk/sign talking, `give`, treasure |
| `wip/cast` | Callisto the hare, Europa the fox, blades, ruins | `shared/cast.js`, `src/extra/` (new), `tools/cast/` (new), placing them in `levels/*/level.js` |
| `wip/pip` | Pip's touched-up model and all his movement | the Pip part of `src/app.js`, `src/tex.json` (Pip keys only), `shared/pipmotion.js` (new) |

Everyone may add their new file to `SHARED` in `levels/build.py` (and to the builder's list if the builder needs it), one
line each. In `shared/play.js` make small edits in your own part only; put the real code in your own file. Commit often on
your own branch, plain-words messages, never push, never touch another branch or the main checkout.

## How the pieces talk to each other

All files are joined into one script in the order of `SHARED`; a global from a later file is fine to use inside functions.
Guard optional globals: `typeof HUD !== 'undefined' && HUD.x(...)`.

- `W` = `game.world` (see `shared/play.js`). `S` = the session (hearts, coins).
- **FX** (`shared/fx.js`, combat): `FX.start(W, scene)` on load, `FX.update(dt, camera)`, `FX.burst(kind, x, y, z, opts)` with
  kinds `spark dust poof leaf splash coin heart ember star ink`, `FX.ring(x, y, z, opts)`, `FX.slash(...)` the sword's trail,
  `FX.shake(amount)`, `FX.stop(seconds)` (hit-stop), `FX.slow(k, seconds)`, `FX.timeScale(dt)` returns the dt the game
  should use, `FX.shakeVec` a Vector3 the camera adds. One instanced draw per texture/kind, at most 6 draws in all.
- **COMBAT** (`shared/combat.js`): foe brains, the combo, items. `game.use()` uses the equipped item; `COMBAT.items()` gives
  `[{ k, name, ready }]` for what Pip owns; `COMBAT.equip(k)`; `COMBAT.blade()` gives `{ k, name, power, reach, tint }`,
  `COMBAT.setBlade(k)`. What Pip owns and has equipped is kept in the journey (`J`).
- **HUD** (`shared/hud.js`): `HUD.say(text, who)`, `HUD.talk({ name, id, lines, done })` the talking box, `HUD.prompt(null | { label, act })`
  the one context button (Talk, Read, Open, Shop), `HUD.goal(text, target?)` with `target = { x, y, z }` for the pointer,
  `HUD.boss(null | { name, k })`, `HUD.busy()` true while a box is open (Pip stands still, foes wait).
- **Pip's moves** (`wip/pip` makes them, combat plays them): `MODELS.pipPlay(pip, name)` with
  `attack` (0.38 s, hits at 0.14), `attack2` (0.38, hits at 0.14, back-hand), `attack3` (0.55, hits at 0.24, spinning finish),
  `dashatk` (0.45), `airatk` (0.5, sword down), `throw` (0.4, lets go at 0.18), `block` (loops while `pip.userData.blocking`),
  `glide` (loops while `pip.userData.gliding`), `plant` (1.2, spyglass on the pin), `read` (1.0), `land` (0.22), and the old
  `roll jump hurt victory`. A missing name must fall back to `attack` or do nothing, never crash.
  `pip.userData.J.sword.userData.tip` and `.hilt` are Object3Ds at the blade's ends (for the trail).
- **VIEW** (`shared/view.js`): where the camera may stand. `VIEW.build` makes a coarse block picture of everything built in a
  level behind the loading sheet, so new pieces need nothing special: buildings, bridges and giant trunks turn the camera,
  anything with leaves or sway melts away in dots (`ROOM.seeThrough`, given to every still model in a level on its own).
- **Drawing** (`shared/draw.js`): `DRAW.patch(L, id, {...})` in a level's plan, before the trap check, is one patch of bare paper with its board,
  ink, crag and chest; `DRAW_TEST` is its door for tests. What is drawn goes into `W.ladders` (climbed by `shared/climb.js`, `W.climb` while
  he holds on) and `W.bounces` (`v`: how fast that mushroom throws him). `L.clear` keeps plants off a spot.
- **Loading**: `levels/shell.html` shows a parchment (`BOOT`) until the land is built, its pictures are in and everything has
  been drawn once (`LOOK.warm`). While a parchment covers the view (`HUD.still()`) the world stands still and is not drawn.
- **Playtests**: `tools/tests/play/*.js` (feet, camera, walk, tumble, fightview, hands, hearts, roads, options, speed): each
  says at its top how to run it and prints one line per check.
- **Tests**: `tools/shots/kit.js` opens a built page, steps frames by hand and takes pictures. Build with
  `python3 game/build.py ./three.module.js <your out folder>` and copy `levels/three.module.js` into that folder.

## Limits

Phone first. Under 100 draws in a normal view, under 1,000,000 triangles, no per-frame garbage in loops over many things.
Each level page stays under 15 MB. No page may show an error in the console. The old saves (`pip.journey.v1`,
`pip.game.v1`) must still load.
