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

## Populate 1. Coins, chests, foes, signs, characters (Dec 1, 2026)

Christopher: "it's time to place items and coins and creatures and NPCs". No shared population code had been
pushed yet, so `MEADOWKIT.populate` (in `levels/meadow-kit.js`) puts everything into the room object
`LAND.room` returns, and `shared/play.js` runs it unchanged: coins and finds picked up by walking over them,
chests opened with a swing, hidden ones appearing when Pip comes close, Thornbugs patrolling and chasing,
signs read aloud, bounce mushrooms. Characters are new: `MEADOWKIT.tick` turns them to face Pip and shows
their next line in the message box when he walks up.

**What's placed** (all in `POP` in `level.js`):
- **59 coins**: the garden path and south bridge, a few on each terrace of the spiral, six on the cap
  balcony, the orchard rock and one on each boulder step, the high plank bridge, the spring shelf, the
  ridge, the saddle, the north meadow, the west bridge and the well.
- **4 chests** (5 coins each for now): the cap balcony (the plan's first map fragment), the spring shelf,
  the far end of the ridge, and one **hidden** on the first terrace where the three scarecrows' arms cross
  (the scarecrow riddle; the scarecrows now really point at it, and the sign reads the riddle).
- **7 Thornbugs**: the turnip patch, asleep in the long grass, two in the orchard, the north meadow by the
  drawbridge, the spring shelf, by the well.
- **Characters**: Aunt Vellum (owl, stand-in) at the windmill door, 3 lines; Bramble (badger, stand-in,
  pack and lantern) on the east road, 2 lines. The lines are placeholders built on the plan's hook
  (the Great Atlas, the survey pins, the bridge nobody can lower) until the story is written.
- **Signs**: the scarecrow riddle, and signposts at the west bridge, the east road and the drawbridge.
- The **bounce mushroom** on the second terrace now bounces.

**Tested in the game:** both characters speak, the balcony chest gives 5 coins, the hidden chest appears
at the dig square, the mushroom bounces, the signposts read. Route 87.3 s, unchanged; traps unchanged.
Phone: 143,000 to 189,000 triangles, 38 to 43 draws. Pictures: `screens/populate1-phone.png` (Vellum,
Bramble, a Thornbug in the turnips, the spiral), `screens/populate1-laptop.png`.

**What the plan has that isn't an item yet:** the Surveyor's Spyglass (the level's key item) and map
fragments. Chests hold coins until they exist.

**Asks for the epic level builder** (added).
6. **Export the other creature and character makers** from `src/app.js` in `levels/build.py`
   (`makeMosslug`, `makeGlimmerwing`, `makeBramble`, `makePuffcap`, `makeBramblehog`, `makeRootback` and
   their materials), so levels use the real models instead of stand-ins. Bramble here is a stand-in.
7. **Foes don't hurt Pip yet** (`shared/play.js` only hurts him on spikes). Shared combat AI, when it comes,
   will make the placed Thornbugs real.
8. **Talking characters**: `MEADOWKIT.tick` is a small stand-in (face Pip, show a line). A shared speech box
   would serve every level.
9. Every coin is its own mesh (one draw each when on screen). Fine at 59, but an instanced coin batch would
   be better for bigger levels.

## Real models (Dec 1, 2026)

Christopher: merge `origin/level-builder` (the real coin, his painted star coin, and the approved sounds), export
the real models in `levels/build.py`, and swap every stand-in for them; keep the owl as a stand-in; use the
Clover Hill museum's zone 4 method for big distant forests.

**Done.**
- Merged `origin/level-builder`: `shared/pieces.js` (the painted star coin), `shared/room-art.json`, `audio/`
  (plus its docs and tools files). Not wired up yet: sound.
- `levels/build.py` now exports the real models and their materials (at Christopher's request; it is
  normally the epic level builder's file): Bramble, the treasure chest, sparkle ring, Mosslug, Glimmerwing,
  Puffcap, Bramblehog, Rootback, Thistle Shield, Star Compass, Ember Acorn, Gale Feather, Glowcap Lantern,
  signpost, fence, bounce mushroom, torch, windmill, Flora oak, birch and pine.
- **Swapped in** (all in `MEADOWKIT.populate` / `tick`):
  - **Chests**: the real treasure chest. play.js still decides when it opens; its own lid swing and light
    burst play then (`userData.play('open')`).
  - **Coins**: the painted star coin, drawn as 3 instanced batches (front, back, rim) that copy the empty
    stand-ins play.js moves, so 61 coins cost 3 draws, not 183.
  - **Sparkle ring** plays where a coin or find is picked up.
  - **Finds**: the real Thistle Shield (and the others, ready).
  - **Bramble**: the real badger; waves when Pip comes near, talks while his line shows.
  - **Signposts, fences, bounce mushroom, torches**: the real props. Signposts and fences are merged into one
    mesh; the mushroom squashes when Pip bounces.
  - **The windmill**: the real windmill at 4 times its prop size (22 m), on the stone base, its body inside
    the gallery Pip stands on (now 16 m square, at 36 m). Its sails turn on their own. The old block tower,
    cap, roof and sails are gone.
  - **Trees**: the Flora oak, birch and pine (instanced, one draw per kind, swaying) instead of my code oak and
    birch. Pines now grow on the spring shelf and the ridge. Kit trees are built at Pip's scale (oak 4.5 m), so
    they are drawn 1.5 to 1.8 times bigger here. Apple trees and willows have no Flora model and stay as code
    shapes.
  - **Stand-ins left**: Aunt Vellum (owl, as asked) and Fennimore (no model yet).
- **Big distant forests** (`MEADOWKIT.forest` / `bake`, the museum's zone 4 impostors): 4,157 trees (Mirrormere 5,114)
  on the hills round the level. Each Flora tree is photographed from 8 sides into one picture once the tree
  texture has loaded; every far tree is a card that turns to the camera and shows the photo from the side the
  camera is on. One draw, 2 triangles a tree. A clearing is kept where the postcard view stands.
- **Draw calls**: far animated models (foes over 55 m, characters and props over 70 m) skip drawing; play.js's
  own visible flag is left alone. Whole level from the postcard: 72 draws (was 309 before coins and distance).

**Numbers.** Route **87.7 s** (gallery and lift moved one row), no STUCK; traps unchanged. Phone: 150,000 to
290,000 triangles, 34 to 68 draws. Pictures (game next to the viewer): `screens/real-cmp-bramble.png`,
`real-cmp-chest.png` (opening, 4 frames), `real-cmp-coin.png` (next to his star coin picture: the coin is
not in the viewer), `real-cmp-trees.png`, and `real-postcard.png`.

## Real models, batch 2 (Dec 2, 2026)

Merged `origin/main` (the model builder's Homestead, Lake, survey kit and windmill upgrade) and exported their makers in
`levels/build.py` (asked for by Christopher). What changed in the level:

- **The windmill** is the real 22 m model at its own size, on the top terrace. Its balcony ring (5.6 to 8.3 m out, 7.6 m up) is
  the floor of the old gallery; the inside is solid. The hoist (still a stand-in lift by the door) goes up to the balcony.
- **The sail ride works**: the four sail boards are floors. Jump onto one from the balcony and it carries Pip up and round to
  20 m above the yard (tested: 32 m to 43.5 m, he stays on). Three coins hang over the top of the turn.
- **Homestead**: the real map cottage (door opens when Pip comes up to it), laundry line, three scarecrows that really point at the
  dig spot, stone well, four haystacks, wheelbarrow, turnip beds (the real patch model, instanced).
- **Drawbridge**: two real drawbridge decks (1.5 times, 8.4 m each), raised on the piers; the piers are now 76 to 92. The conch post
  stands where the horn will be blown.
- **Survey**: the three brass pins are the real survey pins; each plays its "plant" when Pip reaches it. A rolled map and a note
  from the teacher on the balcony ("North, to finish the last sheet").
- **Story lines (story doc section 8)**: Aunt Vellum is the real model and hands over the Surveyor's Spyglass after her second line
  (first line unchanged). Bramble says "Morning" and "The bridge went up while I was out on my rounds. Somebody find that horn!".
- Real willows and cattails by the creek and the duck pond.

Numbers: route 85.9 s (was 87.7), traps unchanged (the far bank on purpose, 1,648 + 6), phone 22 to 88 draws and 150k to 260k
triangles, whole-level top view 118 draws.

## Filled (populate brief part 3, Dec 2, 2026)

Merged `epic-levels` (part 1: every model exported, texture groups per level, journey flags, shared finds and folk).

- **Characters** are the shared kind now (`FOLK.npc`): their lines come from the brief, word for word, and change with the
  journey's flags. Aunt Vellum (by the windmill) has five states and hands over the spyglass after her first three lines.
  Bramble stands at the raised drawbridge, locked out; he is gone once the bridge is down.
- **The three brass pins** are the shared survey pins: without the spyglass a toast says it would fit; with it each one
  counts (`pins.rise`). After the third, **the X** shows where the scarecrows point; a swing digs up the Map Fragment.
- **The teacher's clue**: the rolled map on the windmill balcony (`clue.rise`), with the brief's toast.
- **The drawbridge** is raised unless `rise.bridgeDown`. Swing at the conch post beside it: without the Conch Horn its old
  conch only wheezes; with it, both decks swing down, the gorge has a floor and the far bank is open (tested: Pip walks
  across). The far bank was lowered to 9.1 m so both decks meet level. Bramblewick's gate is shut for now (fence + sign).
- **Palms**: the first two (Coconut Palm, Young Palm) by the east road. Real lily pads on the duck pond.
- **Coins 104** (was 62: path coins, and a ring over the bridge), **chests 4** (one hidden, moved behind the garden wall's
  corner now that the X is at the scarecrows' spot), **Thornbugs 7**, **characters 2**.
- Page 6.4 MB (textures 5.3 MB of 8.3). Phone 28 to 72 draws, 190k to 275k triangles along the route.
- Proof: `continuity-wr.png` (every conversation in every state), chain test (spyglass, 3 pins, X, clue, horn, bridge down,
  crossing) all pass. Route 85.9 s; traps only the far bank (closed until the bridge is down) as before.

### Asks (part 3)
10. Texture groups: the finder in `levels/build.py` follows every call, so the windmill brings in covefolk, coveworks, palms
    and gear, and the item models bring most groups. Both pages carry about 5.2 MB of textures, not 3 to 4.
11. The drawbridge's raised angle is only 28 degrees, so from far off it can read as down. A steeper `up` would help.
