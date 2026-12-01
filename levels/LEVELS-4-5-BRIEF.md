# Brief: build Levels 4 and 5 (Amberfall at 10x, Lantern Deep at 5x): grey-box, then detail and populate

**For:** a new Claude conversation in Christopher's "Game Rendering Tricks" project, the **third level
builder**. You build two levels of *Pip the Cartographer*: first in grey blocks, then with detail and plants.
Christopher will be watching, so show each level as it grows. Project copy: `claude/pip-levels-4-5-brief.md`.
Written Dec 1, 2026 by the epic level builder (the conversation that built Conch Cove).

**This brief works exactly like `levels/GREYBOX-BRIEF.md`** (the second level builder's, for Windmill Rise
and Mirrormere). Read that file too: sections 1, 3, 4, 5 and 7 (who Christopher is, setup, what Pip can do,
grey-box rules, how to work) apply to you word for word. This one lists only what is different.

## 1. Your two levels

| Your level | Plan section (`docs/epic-levels.md`) | Size | Grid |
|---|---|---|---|
| **Level 4: Amberfall** | "Level 5. Amberfall" (giant autumn forest, heights) | **10 times** Conch Cove Level 0's area | about 320 × 384 m (122,880 m²) |
| **Level 5: Lantern Deep** | "Level 6. Lantern Deep" (glowing cave, dark, lantern) | **5 times** Level 0's area | about 248 × 252 m (62,500 m²) |

Use these level numbers, not the plan's. Christopher's words: Level 4 "10 times larger" with "interesting
other types of things as well as being populated"; Level 5 "only 5 times and something super interesting".

### Level 4: Amberfall at 10 times
The biggest level yet, about 3.5 times the running of Conch Cove Extended. The plan's room is a sketch for a
small space: **scale it up and fill the extra room with places worth reaching**, not empty floor.
- **Keep from the plan:**
  - the Great Amber Tree (a spiral of shelf-fungus steps up its trunk, a hollow trunk section, three rope
    bridges to a crown above the canopy)
  - colossal trunks as wide as houses
  - the ravine, and the bramble-wall maze with Bramblehog dens
  - Old Rootback, the walking hill: a grey-box stand-in that walks a slow loop with three stops and carries
    Pip on its shell, as a moving floor in your level's `update(dt, W)`
  - light shafts, leaf piles, the secrets and puzzles
- **"Interesting other types of things"** for the extra space. Ideas to offer Christopher, pick with him:
  - a canopy level of branch walkways and rope bridges between giant trunks, a whole second layer above
    the forest floor
  - a hollow-log tunnel
  - a mushroom-ring glade
  - a beaver dam pond fed from Mirrormere's weir
  - a burnt clearing by the bramble gate
  - an old ranger's lookout tower to survey from
  - a waterfall down the ravine wall
- **Populated:** this is a forest, so plants are the level. See section 3.

### Level 5: Lantern Deep at 5 times
**The "super interesting" one.** A glowing underground world:
- the dark cavern with a teal lake glowing from below
- giant glowcap mushrooms as stepping stones
- a moonbeam falling on the island with the Vault door
- a mine-cart ride on a track that swoops out over the lake
- the crystal gallery, the Echo Chamber, Grandcap

The plan's rule matters: **nothing is ever fully black**. The dark is deep blue, and paths have a faint rim
of glowing moss.
- **The land:** caves are built with no roof (the camera looks down in). Use `shared/land.js` with cave-rock
  walls: set your own `LAND.LOOK` for rock using `LAND.TILE` slots, and ask for T11 cave rock, T12 wet cave
  floor and T13 glowing lake water to be added to the texture sheet (see "Asks").
- **Darkness and the lantern's lit circle** don't exist yet. For the grey-box, set a dark fog and a deep-blue
  room type so it reads as a cave, and put "a shared darkness and lantern light" in your Asks. The epic
  level builder will add it to the shared code, because Christopher's later levels need it too.
- **The cart ride:** a grey-box stand-in is enough: a platform that follows a path, carrying Pip, like
  `LAND.lift` but along a line.

## 2. Set up

The same as `GREYBOX-BRIEF.md` section 3, except:
- **Your branch is `levels-3`**, made from `epic-levels`:
  `git checkout -b levels-3 origin/epic-levels && git push -u origin levels-3`
- **Your folders are `levels/amberfall/` and `levels/lantern-deep/`.** Your kits, if you need them:
  `levels/forest-kit.js`, `levels/cave-kit.js`. `levels/build.py` picks up every `*-kit.js` by itself.
- The second level builder is on `levels-2` (Windmill Rise, Mirrormere). Don't touch its folders.

## 3. Detail and plants

When a grey-box is played and Christopher is happy, run `git merge origin/epic-levels` and follow
`levels/DETAIL.md`. Most of the detail comes free with the shared land:
- texture tiles
- stacked block courses
- grass lips
- haze

**Plants are shared too** (`shared/plants.js`). A level gives a list of rules: what grows, how far apart,
and the chance given the square's facts (near water, at a cliff's foot, by a path, on a ledge). The
scatterer places them, keeps them off paths and the route, merges them into one mesh per 96 m area, and
makes them sway. Conch Cove's list is `PLANT_RULES` in `levels/cove-kit.js`; copy its shape.
- **Amberfall** needs forest shapes, made from Christopher's K7 giant-forest kit picture:
  - amber oaks (the real oak model in `src/` can be repainted amber)
  - giant ferns, shelf fungus, leaf piles, fallen logs
  - bramble clumps, mushrooms
- **Lantern Deep** needs cave shapes, made from the K6 cave kit:
  - small glowcap clusters
  - stalagmites, crystals
  - hanging roots, cave moss

Add new shapes in your kit file (the same `G` builder style as `shared/plants.js`), or put them under
"Asks" to become shared.

**Watch the numbers at 10 times.** Plants are the biggest cost.
- Conch Cove Extended (5 times): grass, ferns, palms, rocks and so on add about 150,000 to 250,000
  triangles across the whole level, merged per 96 m area so only areas in view are drawn.
- At 10 times, keep the triangles drawn at once under 600,000 and the draw calls under 80. Measure from
  Pip's camera and zoomed right out on the phone size.
- If a forest blows the budget, say so in your Asks. The epic level builder will add distance fading
  (plants thin out with distance) to the shared code. Don't build your own.

## 4. What "finished" means for each level

1. **Grey-box:** the shape, a route walk-test with no STUCK, a trap map with no big red patches, and grey
   boxes for every landmark. Christopher plays it on his phone.
2. **Detail and populate:** the shared land detail, your plant rules, and your kit pieces textured
   (`LAND.boxT` / `LAND.quadT`). Christopher plays it again.
3. **Then the game:** creatures, switches, pins, secrets. These come later, with the shared systems.

Show each stage as a published page, the same link republished, with phone and laptop screenshots, the trap
map, a zoomed-out view, and the numbers (size, route time, trap squares, triangles, draw calls, frame
rate). Commit and push to `levels-3`, and write `PROGRESS.md` in each level's folder.

**Order:** Amberfall grey-box → Christopher plays it → Lantern Deep grey-box → he plays it → detail and
plants on both.
