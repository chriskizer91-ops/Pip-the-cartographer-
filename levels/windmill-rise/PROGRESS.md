# Windmill Rise (Level 2): progress

Built by the **second level builder** (branch `levels-2`, from `epic-levels`). Brief: `claude/pip-greybox-level-brief.md`.
Playable page: `levels/windmill-rise/index.html`, built by `levels/build.py windmill-rise ...`. Published for
Christopher at https://claude.ai/artifact/K7GtPBwrjWXdPzWzgBJXWA and republished in place.

Plan section: `docs/epic-levels.md`, "Level 1. Windmill Rise" (old numbering; this is Level 2).

## Day 1. Grey-box (Dec 1, 2026)

**Size.** 168 × 220 m = 36,960 m², which is **3.0 times** Level 0 (96 × 128 m).

**The layout.**
- Pip starts in his walled cottage garden at the front left (the gate is on the east side).
- The meadow rises gently away from him: 2 m at the front, 10 m by the gorge at the back. Never steeper than
  a walk, so it climbs in half-metre steps.
- **The hill** in the middle: four terraces at 12, 16, 20 and 24 m, the windmill on top (tower to 36 m,
  roof to 47 m, sails 13.5 m long). The path spirals once round it: up the south face, round to the west,
  up, round to the north, up, round to the east, up into the windmill yard.
- **The sail ride** (stand-in): a lift on the worn patch where the sail tips sweep the yard. It carries Pip
  12 m to the cap balcony (5 s). The balcony chest is the first map fragment.
- **The creek** runs from a pond on the spring shelf, down a waterfall, past the cottage, to the duck pond.
  It steps down in half-metre cascades. Two plank bridges: the south one (cottage to hill) and the west one
  (on the road to Mirrormere). Pip can also jump it (5 m wide).
- **The gorge** across the back is 18 to 22 m wide (Pip's best is 15.5 m). The drawbridge stands raised on
  its two piers. The far bank and the north road are cut off on purpose until the Conch Horn lowers it.
- On the terraces: scarecrows and their sign (first terrace, south-east), the turnip patch (first terrace,
  east), the old sheep pen with its cracked wall (first terrace, north-west), long grass and the bounce
  mushroom (second terrace, south).

**New room to explore** (the plan's sketch was for a small room):
- **Spring shelf**, north-west, 18 m, faces 8 m and more, up one ramp. The creek's pond and a chest.
- **North-east ridge**, 20 m. A land saddle joins it to the third terrace; a 30 m ramp runs down its north
  end to the north meadow and the drawbridge. An upper loop round the back of the hill.
- **Orchard rock**, 16 m, east. Three boulder steps (one jump each) up its south side, and a high plank
  bridge across to the second terrace.
- The orchard, the well, the duck pond, palms by the east road. Trees are solid (you walk round them).

**Exits.** West at z 100 (to Mirrormere), east at z 142 (to Conch Cove), north at x 81 (over the
drawbridge, to Bramblewick).

**Numbers.**
- Route walk, garden to the windmill balcony, by the game's own walking code: **87.3 s** (298 m; 5 s of it
  on the sail lift). At a run about 40 s. No STUCK.
- Trap squares: 1,648. Of these, 1,642 are the far bank beyond the gorge (and the cliff behind it), on
  purpose. The other 6 are one speck by the ridge. Map: `screens/day1-traps-map.png`.
- Triangles drawn from Pip's camera on the phone: 47,000 to 70,000. Laptop: 95,000. The whole level from
  the wide test views: 121,000 to 129,000. Draw calls: 23 to 62.
- Frame rate on the test machine (software graphics): 48 to 60 in play.

**Pictures** in `screens/`: `day1-postcard.png`, `day1-top.png`, `day1-phone.png` (garden, first terrace,
windmill yard), `day1-laptop.png`, `day1-zoomout.png`, `day1-traps-map.png`.

**How it's built.**
- `level.js` is the plan on top of `shared/land.js`, like Conch Cove Extended.
- `levels/meadow-kit.js` (new) has the grey boxes: windmill and turning sails, cottage, plank bridges,
  high bridge, drawbridge leaves, scarecrows, well, pen walls, mushroom, trees, character markers, chests,
  washing line, sign. Survey pins come from `COVEKIT.pin`.

**What the plan got wrong (or needs changing).**
- **The drawbridge.** The models brief has it 8 m long, but a gap Pip can't jump must be over 15.5 m. So
  it is **two 8 m leaves**, one on each pier, meeting in the middle (16 m gap). Ask the model builder for
  two leaves (or one 17 m bridge).
- The plan's "seven facts" assume a fixed camera looking north. Gone now; the hill is designed to be seen
  from any side.
- The plan says the windmill is "visible from every square". With today's fog it fades beyond about
  60 m of the camera on the phone. Needs the "seen through fog" switch for landmarks (Asks).

**Asks for the epic level builder.**
1. **Riding a moving part** (the windmill sail now; Mirrormere's raft next). A shared way for Pip to
   stand on a part that moves and turns, so the sail ride can be real. Meanwhile it's a `LAND.lift`.
2. **Landmarks through fog**: a flag on a mesh so the fog doesn't fade it (windmill here, the belfry at
   Mirrormere).

**Christopher played it:** "Yes, this is a perfect gray box." On to Mirrormere.

**Day 1b (same day).** Merged `origin/epic-levels` (the land detail: texture tiles, block courses, grass
lips, haze). Windmill Rise picked them up with no change to its plan. Two fixes: the cove kit now draws into a
"sink", so this level draws its pins and merges its pieces with `MEADOWKIT` instead; the top view gets its own
haze distance. Retested: route still 87.3 s, traps unchanged. With the textures, triangles from Pip's camera
are about 113,000 on the phone; the whole level from the postcard view 223,000. Picture:
`screens/day1b-postcard-textured.png`.

**Next.**
1. Mirrormere grey-box (done the same day, see `levels/mirrormere/PROGRESS.md`).
3. Then detail, following `levels/DETAIL.md` (merge `origin/epic-levels` first).

## Detail 1. Plants and textured pieces (Dec 1, 2026)

Christopher: "let's add details to both levels now". Merged `origin/epic-levels` first (shared/plants.js).

**What changed.**
- **Plants**, grown by rules with the shared `PLANTS` (merged per 96 m area, swaying). New shapes in
  `levels/meadow-kit.js` (added to `PLANTS.SHAPES`, shared with Mirrormere): oak, apple, birch, weeping
  willow, wildflowers, long grass, turnip, cattail reeds. Uses the shared tuft, fern, flower bush, boulder,
  rock and palm too. The grey tree boxes are gone.
  - Oaks and birches on the meadow, the spring shelf and the ridge (not the terraces); apple trees only in
    the orchard; flower bushes along the paths; flowers and grass on the terraces; the long grass on the second
    terrace; turnips in the turnip patch; ferns and long grass by the creek; boulders and rocks at the foot of
    faces; the first two palms by the east road.
  - Counts: 41 oaks, 10 apple trees, 10 birches, 21 flower bushes, 1,412 flower clumps, 3,328 grass tufts,
    506 long grass, 83 turnips, 102 ferns, 7 boulders, 2 palms. About 89,000 plant triangles in all; 91
    trunks and boulders Pip bumps into.
- **Textured pieces.** The kit's colour families now map to Christopher's tiles (`MEADOWKIT.TEX`): the
  windmill and walls in grey cobble, plaster on the cottage and cap house, terracotta roof tiles, straw on
  the cottage roof. Wood uses the tan dirt tile darkened: the plank tile is orange-red and a tint can only
  darken, so it never looked like wood.

**Numbers.**
- Route walk: **87.3 s**, unchanged, no snags. Trap squares unchanged (the far bank, on purpose).
- Triangles drawn from Pip's camera on the phone: 95,000 to 179,000. Laptop: 250,000. The whole level from
  the postcard: 308,000. Budget 200,000 to 600,000, ceiling 1,000,000.
- Draw calls: 27 to 57. Frame rate on the test machine (software graphics): 36 to 60.
- Pictures: `screens/detail1-postcard.png`, `detail1-phone.png` (garden, first terrace, orchard, windmill
  yard), `detail1-laptop.png`, `detail1-zoomout.png`.

**Asks for the epic level builder** (added).
3. Export the little plant builder in `shared/plants.js` (`G`), so kits can add shapes without a copy
   (meadow-kit.js has one for now).
4. `shared/plants.js` calls `toNonIndexed()` on an icosahedron, which three.js 0.170 already makes
   non-indexed: hundreds of console warnings per page.
5. The plank tile (`TILE.plank`) is strong orange-red (average 191, 82, 30); a browner plank tile would let
   every level use it for wood.

**Next.** Christopher plays it. Then: real models when the model builder's batch 2 arrives (windmill with
ridable sails, map cottage, drawbridge), flowing water when it's built, and the game (pins, the sail ride,
Aunt Vellum).
