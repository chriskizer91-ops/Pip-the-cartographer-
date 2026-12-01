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
| Ground clutter (stones, shells, small rocks along edges) | planned | | |
| Flowing water, foam edges, waterfall spray and mist | planned | | |
| Green things in bulk (palms, ferns, tufts, flowers), swaying | planned | | |
| Real models swapped in for grey boxes | planned | | |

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

## Change log

- **Dec 1, 2026 (later):** land detail done: texture tiles, block courses, grass lips, grassy ledges, haze, textured cove pieces.
- **Dec 1, 2026:** notes started. Land system shared (`shared/land.js`); Conch Cove Levels 0 and 1 grey-boxed.
