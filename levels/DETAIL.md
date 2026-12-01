# Level detail notes

**Kept by the epic level builder** (the conversation building Conch Cove, branch `epic-levels`). It is updated
as each detail piece is finished on Conch Cove Levels 0 and 1, so any level conversation can use the same
pieces when its grey-box is done. Project copy: `claude/pip-level-detail-notes.md`.

**Read this when your level's grey-box is finished and Christopher has played it.** If a piece you need
says "not built yet", ask Christopher to check with the epic level builder, or build your level's own
version in your level folder and say so in your `PROGRESS.md`.

## The order of work for every level

1. **Grey-box:** shape, routes, no dead ends. All in plain blocks. Christopher plays it on his phone.
2. **Land detail:** stacked block faces on the cliffs, grass lips, ground clutter.
3. **Water:** flowing rivers, foam where water meets land, waterfalls with spray and mist.
4. **Green things:** trees, palms, ferns, grass tufts, flowers. Drawn in bulk, swaying.
5. **Real models and textures:** the model builder's models (`docs/models-epic.md` on `epic-models`)
   replace the grey boxes, and Christopher's texture tiles replace the plain colours.
6. **The game:** switches, creatures, characters, pins and the ink map, secrets, sound.

Shape first: detail can't rescue a weak layout.

## The look (all detail must keep it)

- PS1 / Final Fantasy VII and IX: low resolution with sharp pixels, flat-shaded facets, pixel grain,
  64 px texture tiles with nearest filtering. **Not** cartoon cel-shading.
- Bright, high contrast, because the screen is small. Christopher's art in `art/reference/` is the colour
  source; the concept picture `art/reference/concept/tropical_cove_concept.png` is a style reference.

## Budgets

| What | Budget |
|---|---|
| Triangles drawn at once | 200,000 to 600,000; **1,000,000 is the hard ceiling** |
| Draw calls | Under 80 (merge still scenery per land chunk; one instanced batch per repeated plant or prop) |
| Grey-box land (for comparison) | Level 0: 55,000 drawn. Level 1 (5x): 70,000 to 85,000 drawn from Pip's camera |

## The pieces

Status: **done** (in the shared code; use it), **building** (on Conch Cove now), **planned** (not started).

| Piece | Status | Where | How a level uses it |
|---|---|---|---|
| Land grid, stepped canyon walls, ramps, paths, decks, lifts, no-dead-ends check, chunked drawing | **done** | `shared/land.js` | See the top of `shared/land.js` and `levels/conch-cove-1/level.js` |
| Cove pieces (arch, falls, stone and plank bridges, mill, wheel, flume, lift tower, conch post, survey pin), textured | **done** | `levels/cove-kit.js` | `const s = COVEKIT.sink(); COVEKIT.mill(s, M); ...; COVEKIT.piecesMesh(s)` |
| Land detail: texture tiles, stacked block courses, grass lips, grassy canyon ledges, haze | **done** | `shared/land.js` (`LOOK`, `TILE`), `levels/page.js` | Automatic for every level built with `LAND.room`. See "Land detail" below |
| Flowing water, foam edges, waterfall spray and mist | planned | | |
| Plants and clutter in bulk (palms, banana, ferns, hibiscus, tufts, coconuts, shells, driftwood, boulders, rocks), swaying | **done** | `shared/plants.js`; cove rules in `levels/cove-kit.js` | See "Plants" below |
| Creatures and characters: foes, Snapclaw, people who talk, a ferry Pip rides, moving floors | **done** | `shared/folk.js`, hooks in `shared/play.js` and `shared/land.js`; the cove's cast in `levels/cove-kit.js` | See "Creatures and folk" below |
| Real models swapped in for grey boxes | **building** (characters are in; the cove buildings and palms are next) | `levels/build.py` reads the model builder's groups | Add a group to `EPIC` in `levels/build.py` |

## Land detail (done Dec 1, 2026)

Every level built with `LAND.room` gets this with no work:

- **Texture tiles.** Christopher's 64 px tiles, packed into one 256 px sheet, so a land chunk is still one
  mesh and one draw.
  - Slots are in `LAND.TILE`: grass, sand (T1), block (T2 sandstone), wet (T3), cobble, plank, water, dirt,
    roof (T4), plaster (T5), cliff (T14 pale banded).
  - `levels/build.py` embeds the epic tiles (as `LANDTILES`); the rest come from `shared/room-art.json`.
  - The texture is laid in world space and repeats.
- **What each kind of ground looks like:** `LAND.LOOK[kind]` gives `{ top: [tile, tint, metres per tile],
  side: [...], lip, courses }`. For example, canyon rock is T14 cliff on its faces with grass on top, and
  terraces are T2 blocks under grass.
  - A level that needs a different look (snow, cave rock) can change `LAND.LOOK` before `LAND.room`, or
    ask for a new kind.
- **Stacked block courses.** On terrace faces (kinds with `courses`), one block course in two stands 8 or
  16 cm proud, with its own top and ends, so the faces look stacked rather than flat.
- **Grass lips.** Every grass-topped edge over a drop of 0.9 m or more gets a 28 cm overhang and a ragged
  fringe hanging down. This includes the canyon ledges, which turns stepped walls into "jungle on the
  ledges".
- **Water:** the water tile on the surface, wet sand (T3) under it, white water down every cascade.
- **Haze.** The game's fog is the far haze: pick a soft colour for `type.fog` (the cove uses lavender-blue
  `0xbfcbe4`), and far walls fade toward it like the concept picture. For the fixed `#postcard` view,
  set `hazeNear` / `hazeFar` in `LEVEL.VIEWS` (Level 1 uses 150 / 800 m).
- **Textured pieces.** `LAND.quadT` and `LAND.boxT` draw a level's own pieces with a tile:
  `LAND.boxT(P, C, T, x0, y0, z0, x1, y1, z1, tint, [LAND.TILE.plaster, 4])`. Make the mesh with
  `LAND.geo(P, C, T)` and `LAND.mat({ tex: true })`. The cove kit shows how (`sink`, `box`, `quad`).

**Cost.** Level 0 went from 55,000 to 82,000 to 98,000 triangles drawn. Level 1 from Pip's camera went from
70,000 to 85,000, to 118,000 to 137,000; its whole level from the wide view is 298,000. Draw calls are
unchanged (24 to 53). Budget: 200,000 to 600,000.

## Plants (done Dec 1, 2026)

`shared/plants.js` grows plants on any level's land by rules, draws them in bulk, and sways them.

- **Shapes** (`PLANTS.SHAPES`): made in code, faceted, in the colours of Christopher's K1 tropical plant
  kit picture. Real models from `src/` are drawn instanced: `boulder` (mossy boulder), `rock` (small rock),
  `bush` (flower bush).

  | Shape | Triangles |
  |---|---|
  | `palm` | about 360 |
  | `palmLean` | about 360 |
  | `palmYoung` | about 250 |
  | `banana` | about 140 |
  | `fern` | about 100 |
  | `hibiscus` | about 120 |
  | `tuft` | 6 |
  | `coconuts` | about 60 |
  | `shells` | about 30 |
  | `driftwood` | about 90 |

  The model builder's real palms replace the code palms when they arrive; the rules stay.
- **Rules:** a list of `{ shape, every, size: [min, max], solid, lean, p }`.
  - `every` is metres between tries.
  - `solid` is a trunk radius Pip bumps into.
  - `lean: 'water'` turns a leaning palm toward the nearest water.
  - `p` is the chance, given the facts about the square: `f.k` its kind, `f.water` / `f.path` / `f.cliff` /
    `f.edge` metres to water, the sandy path, the foot of a 2 m+ face, and a 2 m+ drop; `f.rim` is true on a
    canyon ledge.
  - Nothing grows on water, paths, decks, buildings, stepping blocks, or within 2.5 m of the level's ROUTE.
  - The cove's list is `PLANT_RULES` in `levels/cove-kit.js`.
- **Using it:**
  - in `build()`: `const pl = PLANTS.build(L, PLANTS.scatter(L, MY_RULES, { route: ROUTE }));`
  - pass `solids: pl.solids` and add `...pl.meshes` to `LAND.room`
  - in `update`: `PLANTS.update(LAND.TIME.value)` (after `LAND.update`)
- **Cost:** all plants in a 96 m area are merged into one mesh (one draw), so only areas in view are drawn.
  Real models are one instanced draw each.
  - Conch Cove (Level 0): about 37,000 plant triangles (27 palms, 5 leaning, 11 young, 30 banana,
    290 ferns, 20 hibiscus, 772 tufts, plus clutter); about 125,000 drawn from Pip's camera.
  - Conch Cove Extended (Level 1, 5 times): about 171,000 plant triangles (146 palms, 14 leaning, 56 young,
    108 banana, 1,217 ferns, 80 hibiscus, 5,283 tufts, 95 small rocks, 11 boulders, clutter); 210,000 to
    232,000 drawn from Pip's camera; 470,000 for the whole level from the wide view. 415 trunks and boulders
    Pip bumps into. The route walk is unchanged (172.7 s, no snags).

## Creatures and folk (done Dec 1, 2026)

`shared/folk.js` makes the creatures and characters; `shared/play.js` plays them. Models are the real baked ones:
Thornbug and Bramble from `src/`, and the model builder's Cove folk (Odo, Snapclaw, Shellback), which
`levels/build.py` reads straight from the `epic-models` branch (it never copies or edits `models/`). To use
another finished group, add it to `EPIC` in `levels/build.py` with its make functions.

- **`FOLK.foe(L, 'thornbug2', x, z, { r })`:** wanders a box r metres each way, chases Pip when he's close.
  Three sword hits (a dash attack counts as two) and it poofs, then comes back 4 s later.
- **`FOLK.snapclaw(L, x, z, { face })`:** sits as a plain sandstone block. When Pip comes within 3.6 m on its
  level it pops out, keeps its stone front turned toward him (slowly), scuttles side to side and pinches
  (one heart) if he stands in front. Hits from in front clink off ("get round behind it", said once); hits
  from behind or the side count. A roll or a dash gets round it. It goes home and tucks in when Pip leaves.
- **Any foe can have its own brain:** give the foe object `brain(f, dt, ctx)` (return true while it walks),
  `guard(f, d)` (true = this hit is shrugged off) and `reset(f)` (on respawn). `ctx` has `pip, W, toPip, dp,
  near, hurt, say, turnTo`. Foes never step off a ledge (more than 0.6 m) or into water.
- **`FOLK.npc(L, make, x, z, { lookAt, lines, hello })`:** stands facing `lookAt`, turns to Pip within 6 m,
  says the next of its `lines` when he's within 2.8 m (every 6 s at most), playing `hello` the first time
  and `talk` after. Pip bumps into it.
- **`FOLK.ferry(L, { a, b, via, landA, landB, lines })`:** Shellback, drawn 1.35 times the model's size.
  - He waits at dock `a`. When Pip has stood on his shell for 0.8 s, he swims the path to `b` (3.4 m/s,
    easing in and out); while moving, Pip holds on and can't walk off.
  - If Pip waits by the other dock (within 4 m of its `land` point for 1.2 s), he swims over to fetch him.
  - Give each dock a sand slipway down to 0.6 m (a `LAND.ramps` entry) so Pip steps on and off; the shell
    top floats at about 0.75 m.
  - Create the ferry **before** `LAND.traps`: it joins the two docks for the no-dead-ends check, so land only
    the ferry reaches (Hermit's Strand on Level 1) is not a trap.
- **Moving floors** (`LAND.mover(L, { r })`, used by the ferry): the level sets `x, z, y` (the top) and
  `moving` each frame; Pip within `r` stands on it and is carried. Over water it counts as dry only where it
  really is. A rider is never saved as a safe spot to come back to. Rootback in Amberfall and the mine cart
  in Lantern Deep can use the same thing.
- **Using it:** call `COVEKIT.folk(L, { odo, bramble, thornbugs, snapclaws, ferry })` (or the FOLK functions
  yourself) after `LAND.walk`/`deck`/`lift` and before `LAND.traps`, then pass `foes` and `npcs` to `LAND.room`.
- **Draw cost:** a character is 8 to 17 moving pieces (Thornbug 14, Snapclaw 17, Odo 10, Bramble 9,
  Shellback 8), each one draw. So characters are only drawn when they're in the picture, within 140 m and
  inside the fog, nearest first, and only up to what the rest of the picture leaves under 78 draws (32 at
  most). Characters that aren't drawn still move and think, but aren't animated.
  - Level 0: 15 to 29 draws and about 1,500 to 3,000 triangles from Pip's camera; the whole view stays
    50 to 64 draws.
  - Level 1: 54 draws in play, 73 zoomed right out, 78 at the postcard.
- **Tests:** `levels/tests/folk.py` proves the crab, the talking and the ferry; `folkshots.py` takes the
  pictures; `viewcost.py` measures a view with and without the characters.

## Change log
- **Dec 1, 2026 (night):** creatures and folk done: shared/folk.js, Snapclaw, talking characters, Shellback's ferry, moving floors, the model builder's Cove folk read into the build.

- **Dec 1, 2026 (evening):** plants done: shared/plants.js, the cove's planting rules.
- **Dec 1, 2026 (later):** land detail done: texture tiles, block courses, grass lips, grassy ledges, haze, textured cove pieces.
- **Dec 1, 2026:** notes started. Land system shared (`shared/land.js`); Conch Cove Levels 0 and 1 grey-boxed.
