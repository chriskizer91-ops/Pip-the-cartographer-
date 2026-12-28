# Amberfall (Level 4): progress

Playable page: `levels/amberfall/index.html`, built by
`python3 levels/build.py amberfall https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.js levels/amberfall/index.html`.
Published for Christopher at https://claude.ai/artifact/4uVkt92BiB2Cz8omabSroc (republished in place).

Built by the third level builder on branch `levels-3`, from `claude/pip-levels-4-5-brief.md` (project doc) and
`levels/GREYBOX-BRIEF.md`. The plan is "Level 5. Amberfall" in `docs/epic-levels.md`.

## Christopher's choices (Dec 1, 2026)

- 10 times Level 0, "with interesting other types of things as well as being populated".
- Of the extras offered he picked **all seven**: canopy walkways, a waterfall down the ravine wall, a beaver dam
  pond, an old ranger's lookout tower, a hollow-log tunnel, a mushroom-ring glade and a burnt clearing.

## Day 1. Grey-box (Dec 1, 2026)

**Size.** 320 × 384 m = 122,880 m², 10.0 times Level 0 (96 × 128 m).

**The layout** (climbing away from the start, south to north):
- **South wood, 4 m.** In from Mirrormere at the south edge beside the **beaver dam pond** (a stick dam you can
  walk along, a plank over its notch, the lodge on an island reached by two stepping logs). The **hollow-log
  tunnel** (52 m long; run through it, or up its root plate and along its back; a chest inside). Three ramps up.
- **Middle wood, 10 m.** The **bramble maze**: 12 × 8 cells of 10 m, carved from a fixed seed, with ten extra
  openings. Two Bramblehog dens in the dead ends farthest from the way through. Three smashable walls (dark red)
  and one double (two in a row), each with a chest behind. A giant trunk in a thicket at its heart. Ways in from
  south, north, west and east. The **mushroom-ring glade** to the west: twelve giant caps round a giant trunk,
  nine of them a staircase of jumps (2 m up, 2.2 m apart) up to that trunk's canopy ring. The **burnt clearing**
  to the east (ash ground, charred stumps), and the burnt bramble gate, the east exit.
- **The ravine**, right across the level: floor 2 m (8 m below the middle wood, 20 m below the north wood),
  a creek with two fords, its ends sloping up to the middle wood. The **waterfall**: a stream from a spring in the
  north wood pours 20 m down the north wall into a plunge pool. The **far ledge**, 8 m up the north wall, with
  brambles along the lip above it. The **fallen giant log** is the main way across (10 m up to 22 m).
- **North wood, 22 m.** The **Great Amber Tree** (28 m across): a shelf-fungus spiral round it from the floor to
  40 m, a door into the **hollow trunk**, a ramp round inside to 48 m, out a second door, then **three rope
  bridges**: to a ring round the next trunk (50 m), the long middle bridge to another (56 m, 71 m long, sagging,
  the biggest leaf pile below it), and up to the **crown deck at 62 m**, above the rest of the canopy. The
  **lowest branch** (30 m, a pin and a chest) is reached from Rootback's shell. The **ranger's lookout** in the
  north-west: a timber tower with a pulley lift to its cabin deck at 56 m. The updraft exit is at the north edge.
- **The canopy walkways**: rings round giant trunks and rope bridges between them, a whole second layer. Up a
  fungus spiral round a trunk in the south wood (to 26 m), then over the maze (28 m), to a trunk by the ravine
  (30 m), across the ravine high up to the Great Tree's first ring (50 m). A spur goes west over the maze to the
  glade's trunk (28 m, a pin).
- **Old Rootback** walks a 333 m loop at 3 m/s with three stops, shell 8 m up: in the creek under the **far
  ledge** (where he kneels to drink: the oak's tiny door), under the **lowest branch**, and at the **hidden
  hollow** in a giant trunk (a chest). At each stop he stands 4 s (step off), then kneels 7 s with his shell 5 m
  up (a double jump gets on), then walks on. He climbs out of the ravine and back by his own two wide ramps,
  which walkers can use too. Stand still by a stop for a second and he hurries there at 9 m/s, skipping the
  others: the horn's call, until the horn exists.
- Secrets and puzzles in place as grey boxes: the leaf pile under the middle bridge, the paler bark patch on one
  trunk, the root the acorn rolls to, the door in Rootback's oak, the smashable walls. Light shafts, leaf piles.

**Numbers.**
- Route walk, south edge to the crown, by the game's own walking code: **209.4 s** (3.5 minutes; about 95 s
  at a run). It goes through the tunnel, up the ramp, through the maze, over the fallen log, up the fungus spiral,
  through the hollow trunk and over all three bridges. No STUCK.
- The canopy way (`ROUTE_CANOPY`), south edge to the middle bridge through the treetops: **133.4 s**, no STUCK.
- Trap squares: **0**. The lodge and its stepping logs are cut off on purpose (you jump there) and skipped.
  Map: `screens/day1-traps-map.png`. Upper-layer squares checked: 5,083.
- Rootback: a ride from the ledge stop to the hidden hollow takes 52.5 s, Pip stays on the shell all the way
  (up the ramp out of the ravine, turning with him) and steps off into the hollow. Called to the ledge stop from
  across the level: 20 s.
- Triangles drawn from Pip's camera: phone 80,000 to 115,000; laptop up to 148,000. Zoomed right out on the
  phone: 120,000 to 145,000. Draw calls 27 to 49 in play. (Budget: 600,000 and 80.) The whole level from the top
  view: 432,000.
- Frame rate on the test machine (software graphics): phone 56 to 60 in play, laptop 37 to 56.
- 56 land chunks (48 m); the pieces are merged into one mesh per 96 m area.

**How it's built.**
- `levels/upper-kit.js` (**UPPER**, new): walkable layers above the land that Pip can also walk under. The land
  has one height per square, so a bridge over the forest floor would be a wall from the floor up. Here a square
  may also carry any number of upper layers; Pip stands on the highest one no more than 0.6 m above his feet, else
  the land. Rising through a layer from below lands him on it. It has its own no-dead-ends check, layer by layer,
  plugs `surfAt`, `isWater` and `trapAt` into the room, and fixes the safe return (see Asks). It also takes moving
  floors (Rootback). Lantern Deep will use it too (the cart track over the lake).
- `levels/forest-kit.js` (**FORESTKIT**, new): the grey-box pieces (trunks and crowns, the Great Amber Tree, ring
  decks, rope bridges, fungus steps, brambles, dens, mushrooms, the hollow log, dam, lodge, lookout, burnt gate,
  leaf piles, light shafts, the waterfall sheet, and Old Rootback).
- `levels/amberfall/level.js` is the plan. Two ground looks are added for this level only: forest floor (the grass
  tile tinted amber) and ash.
- Leaves stay clear of the walkways (nothing from 1 m below a walkway to 12 m above it), so the bridges run
  through tunnels in the canopy and the camera above Pip isn't buried in leaves.

**What the plan got wrong, or what changed.**
- The plan has Rootback asleep across the ravine as the path, waking when the horn blows. The grey-box has him
  already walking his round (the wake-up comes with the creature systems), so a fallen giant log is the crossing.
- His shell is 8 m up, so a stop needs a way on: he kneels to 5 m (a double jump). The horn can replace this.
- "The lowest branch only from Rootback": a good jumper steering off bridge 1 might reach it. That seems fine.
- Not yet: the side-on camera zone for the trunk climb, swaying rope bridges, vine ladders, the Gale Feather and
  the updraft (the north exit is there).

**Asks for the epic level builder.**
1. **Upper layers in the shared land** (`levels/upper-kit.js`): walkways Pip can walk under, for bridges, canopy,
   cart tracks, balconies. Fold it into `shared/land.js` if it suits; it works with `shared/play.js` unchanged.
2. **Rails, and judging layers by the step Pip stands on** (Day 1b) belong with the upper layers if they're shared.
   The rail relies on play.js asking about whole squares only for "what's in the way"; a flag would be cleaner.
3. **The safe return, layer by layer**: play.js picks the spot to pop back to with `surfAt(x, z)`, which can't
   tell a spot on a bridge from the floor under it. UPPER re-picks the spot each time (in the level's `update`).
   Cleaner: play.js passes the spot's own height, e.g. `surfAt(x, z, y)`.
4. **Moving floors, shared**: Rootback here and the rafts on Mirrormere both carry Pip along a path with stops.
   One shared helper (path, stops, kneel, call, carry, turn) would serve the cart ride in Lantern Deep too.
5. **The `top` view's far plane**: page.js fixes it at 400 m, too short to see a 320 × 384 level from above, so
   this level's top view uses a wide 84° lens from 300 m. A `far` in the view would fix it.
6. **Textures**: T9 giant bark wall for the trunks (not yet on the texture sheet). The forest's border walls show
   the pale banded cliff; a tree-trunk colonnade (B5) would suit Amberfall's edges better.
7. **Ground looks for a level**: Amberfall adds its forest floor and ash by pushing onto `LAND.LOOK` (fine with one
   level per page). A proper way to add a ground kind would be tidier.

## Day 1b. Stairs and walkways you don't fall off (Dec 1, 2026)

**Christopher played it:** "extremely easy to fall off of the stairs up the trees", the ground-to-stairs and
stairs-to-platform steps seemed impossible, and he fell through the stairs. A new test that runs the route the
way a player does (stick pushed fully, 30 frames a second) fell off the south-wood spiral 13 m up. Three causes:
1. **Too steep, and Pip's height lags.** Pip's height eases onto each step a moment late. On C1's spiral (0.44 m
   up per metre) at a run his feet were 0.7 m under the next step, past the 0.6 m reach, so it looked too high and
   he dropped through. **Fix:** on his feet, layers are judged from the step he is standing on, not his lagging
   feet (`UPPER` keeps `stand`). C1's spiral now goes round **twice** (0.21 m per metre, like the Great Tree's).
2. **No edges.** **Fix: rails.** While Pip is on a walkway, its side is a rail 1.2 m high wherever stepping off
   would drop him more than a metre. Walking can't cross it; a jump can (so he can still jump off on purpose).
   Ground walking and walking under bridges are unaffected.
3. **The stairs' foot was hidden** inside the trunk's root flare. **Fix:** stair trees (C1 and the Great Tree)
   have a slim foot and short roots, so the first steps show at the ground.
Also: the ground ramps are 6 m wide (were 3.2), and the fallen log over the ravine 6.5 m (was 5).

**Numbers after the fix.**
- Running at full speed (30 fps), steering 35° off course and swinging side to side every second (24 fps and
  20 fps): main route and canopy route both finish, **no falls**. Straight run: main 118.5 s, canopy 96 s.
- Walking (walk.py): main route 209.4 s, no STUCK; canopy route 146.8 s (the longer spiral), no STUCK.
- Pushing sideways off the middle bridge for 2 s: the rail holds. Jumping off it: he lands on the floor below.
  Jumping from the floor onto a spiral step, hopping mushroom caps 3 → 4 → 5, Rootback's ride: all work.
- Trap squares: 0. Pictures: `screens/day1b-*.png`.

## Day 2. Filled (Dec 2, 2026)

From `claude/pip-populate-brief.md` (part 3, Level 4), `claude/pip-story.md` and `claude/pip-level-guide.md`, after
merging `origin/epic-levels` (part 1: every model, journey flags, plants as real models, `shared/finds.js`).
Lantern Deep stays grey-box until the hub writes its story section.

**After the merge.** Two fixes so the layers still worked with the new shared code:
- shared/play.js now asks `wetAt` (water at a point), `wetCell` (a square) and `onMover`. UPPER answers them
  layer by layer, otherwise the fallen log over the creek was a wall.
- The forest ramps are 8 m wide.

**Old Rootback, by the story.** He is the real model (`makeRootback`), 1.6 times its size: 11 m across, his shell
top 6.4 m up. So his three stops' secrets (the far ledge, the lowest branch, the hidden hollow) are now 6.4 m up,
still out of a double jump's reach (5.6 m).
- **Asleep** (no flags): a mossy hill across the path to the Great Tree, sunk so his shell is 2.6 m up (one jump).
  Standing on him without the horn: "This hill is snoring. Something loud might wake it."
- **With the Conch Horn**, standing on him blows it: "Hooo! Pip blows the Conch Horn." Then `amber.rootbackAwake`:
  "The hill stands up! Old Rootback is awake, and grumpy." He stomps; three Bramblehogs appear on his shell:
  "Bramblehogs are nesting in his oak. Chase them off!" He stays kneeling (3.4 m: a double jump gets back on).
- **Chased off** (`amber.hogsChased`): "Old Rootback rumbles happily. Stand still by a stop and he'll come for
  you." He walks from his bed to his round, and the round works as before (ride, stops, calling).
- **The X** is dug where he slept, once the three pins are planted.

**Placed** (real models wherever they exist):
- **The lookout:** the bucket lift cage is its pulley lift. The teacher's clue is the surveyor's tripod at its rail
  (`clue.amber`).
- **The beaver pond:** jetty, mooring post, a moored log raft, then seven big lily pads a hop apart out to the lodge
  (a chest). A willow on each shore.
- **Signposts:** four, worded as the brief says (weir, bramble gate, updraft, lookout).
- **The burnt clearing:** the ink puddle (`makeInkBlot`, 3.2 times size), with its toast.
- **The glade:** four bounce mushrooms.
- **The crown:** the Gale Feather in a grey nest, with three Glimmerwings circling.
- **Survey pins:** three: the far ledge (Rootback's stop), the lookout's top, the crown deck.
- **Plants (real models, `FORESTKIT.plantRules`):** 97 oaks, 60 birches, 520 fern clumps, 59 cattail clumps by
  the water, plus grass tufts, boulders and rocks. Nothing grows up through a low walkway. Nothing green on the ash.
- **Still grey** (the `amberwood` models aren't built): the Great Tree, the trunks and crowns, fungus steps, rope
  bridges, bramble walls and dens, leaf piles, the hollow log, the lodge and dam, the lookout tower, the nest.

**Treasure and secrets.**
- 243 coins: trails along the way and up every climb, rings on the high places, a few at the dead ends.
- 8 chests, one hidden. Each holds a 10-coin bundle until the heart model exists:
  - inside the hollow log
  - on the beaver lodge
  - three behind the maze's smashable walls
  - in the hidden hollow
  - on the lowest branch
  - hidden in the big leaf pile under the middle bridge
- 5 smashable bramble walls: three singles and the double, as cracks that need three swings each.
- Sparkle rings by the leaf pile and two smashable walls.
- Secrets of all four kinds:
  - hidden: the leaf-pile chest
  - broken open: the bramble walls
  - up high: the branch, the hollow, the ledge, the lookout, the crown
  - behind or under: the log's chest, the lodge

**Foes** (two new kinds, as a 10-times level may have):
- 9 Thornbugs on the dry floor, the ash and by the lookout.
- 7 Bramblehogs: four in the maze by the dens and dead ends, three on Rootback's shell.
  - New brain (`FORESTKIT.hog`): it bristles, curls up and rolls at Pip (a heart), then uncurls and rests.
  - Rolled up, a swing clinks off it ("Hit it while it rests").
- 4 Puffcaps round the glade (new brain, `FORESTKIT.puff`): it keeps about 3.6 m off, turns and lobs a spore that
  lands where Pip stood.
- None patrols under a walkway (checked as the level loads; see Asks).

**Numbers.**
- Route walk 212.2 s, no STUCK. It goes round the sleeping hill.
- Running with sloppy steering (35°, 24 fps): main route 153.4 s and canopy route 126.8 s, both with no falls.
- Trap squares 0.
- Fill test (`fill.py` with the spyglass, horn and Rootback on his round), everything works:
  - the clue, the ink puddle, all three pins, the X and the map fragment, the Gale Feather
  - a bramble wall breaks on the third swing, a chest gives 10 coins
  - walking under the middle bridge picks up none of its coins; walking along it does
- Story test (`story.py`): asleep → horn → grumpy with three hogs → chased → his round, every toast as written.
- Foes: a Puffcap's spore and a Bramblehog's roll each take a heart.
- Triangles drawn at once:
  - play views: 140,000 to 580,000; the most is the laptop view from the burnt clearing looking across the whole level
  - zoomed right out on the phone: 237,000 to 500,000
- Draw calls in play views: 34 to 79. The top-down overview (a test view only) is 686,000 and 128.
- Page 7.2 MB, of which textures 6.1 MB. That's over the brief's 3 to 4 MB, because this level has four creatures
  with their own textures (Rootback, Bramblehog, Glimmerwing, Puffcap: 1.6 MB together).
- Frame rate on the test machine (software graphics): 20 to 52.
- Pictures:
  - `screens/fill-*.png`
  - the continuity sheet: `screens/fill-continuity-sheet.png` (Rootback in each state with his toasts, the four
    signs, every story line)

**Two pages.**
- The published page starts a fresh journey.
- A playtest copy (https://claude.ai/artifact/3eNevTJGJqvo8whNwDta7q) starts with the Conch Horn and the
  spyglass, so Rootback, the pins and the X can be played on the phone without the earlier levels (each page keeps
  its own save).

**Asks (Day 2).**
1. **Picking things up and swinging at chests ignore height** (shared/play.js): a coin on a bridge is picked up by
   walking under it, and a chest on a branch opens from a swing on the floor below.
   - Amberfall works round it: things more than 2.6 m above or below Pip are set aside each frame, and the high
     chests sit where nobody can stand beneath.
   - A height check in play.js would fix both, for every level with walkways.
2. **Foes read the ground by Pip's layer**: `surfAt(x, z)` has no height, so a foe under a walkway would climb onto
   it while Pip is up there. Amberfall keeps every patrol out from under walkways. `surfAt(x, z, y)` would fix it
   (the same as Ask 3 of Day 1).
3. **The texture tracer** in levels/build.py:
   - it misses the Puffcap's mesh data (`puffcapmesh`), so the level lists it
   - it follows `makeGaleFeather` into five groups the feather never reads (covefolk, relics, coveworks, palms,
     flora), so the level makes the feather by a name the tracer doesn't see, and lists `charms`
4. **Models:**
   - `amberwood` (the Great Tree, trunks, fungus steps, rope bridges, bramble walls, leaf piles, the hollow log)
   - Old Rootback's walkable shell top (the guide's 3.3 item 5): Pip stands at 6.4 m, but the dome drops toward
     its rim, so near the edge he floats a little
   - the heart model, for the heart container in one chest
5. **The Bramblehog charge breaking bramble walls** (the plan's puzzle): for now Pip's blade breaks them.
6. **A ranger?** The brief says no talking character yet. If Christopher wants one (a beaver at the dam), it needs
   a picture and a model first.
7. No new journey flags: `amber.rootbackAwake` and `amber.hogsChased` are the ones in the brief's table.

**Next.**
1. Christopher plays the filled level (the playtest copy has the horn and spyglass).
2. Lantern Deep (Level 5) stays grey-box until its story section is written.

## The boxes become real things (Dec 28, 2026)

- **Old Rootback** has his own file, `levels/giant-kit.js`: made for riding, after his own art. The top of his shell is flat, 11 m
  across and 6.4 m up, exactly the floor Pip stands on. His legs walk and fold up when he kneels or sleeps, he blinks, and he sleeps
  with his head drawn in and his eyes shut. The oak, its tiny door and the rocks are where they were. The oak is still the only solid thing.
- **`levels/forest-kit.js`** builds everything else from a few blocks: `beam` (a board, its grain along it), `tube` (logs, roots, sticks,
  ropes), `rock`, `leaf`, `boards`, `spokes`, `railing`. The cave kit uses them too.
- **The way in** (south edge): the walls round it are low and step back, so the pond, the lodge and the great trees are the first view.
  They are still walls: `nearIn` marks them `BLOCK`. No walking square changed.
- **Cost.** `FORESTKIT.slimRoom(L, R, keep)` sorts big still meshes into 16 m squares and sends only the run that the camera (or the
  shadow round Pip) can see; the small grass is put away where none grows near. `tools/shots/cost.js` now also prints what was really drawn.
- **Tests:** `node levels/amberfall/tests/ride.js <built game>` jumps onto him asleep, wakes him, calls him, rides him to the next stop
  and walks the canopy way.
