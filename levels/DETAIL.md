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
| Grey-box cove pieces (arch, falls, bridge, mill, wheel, flume, lift tower, conch post, survey pin) | **done** | `levels/cove-kit.js` | `COVEKIT.*` into one merged mesh |
| Block faces on cliffs (stacked, slightly uneven blocks; grass lips) | **building** | `shared/land.js` | (filled in when done) |
| Ground clutter (stones, shells, small rocks along edges) | planned | | |
| Flowing water, foam edges, waterfall spray and mist | planned | | |
| Green things in bulk (palms, ferns, tufts, flowers), swaying | planned | | |
| Real models swapped in for grey boxes | planned | | |
| Texture tiles on land (T1 sand, T2 sandstone, T3 wet sand, grass) | planned | | |

## Change log

- **Dec 1, 2026:** notes started. Land system shared (`shared/land.js`); Conch Cove Levels 0 and 1 grey-boxed.
