# Conch Cove Extended (Level 1): progress

Playable page: `levels/conch-cove-1/index.html`, built by `levels/build.py conch-cove-1 ...`. It is published
for Christopher at https://claude.ai/artifact/WSdH7totArvfRHU98jP4SS and republished in place.

Level 0, Conch Cove (`levels/conch-cove/`), is the demo level. This is the same place, five times the area.

## Christopher's plan for levels (Dec 1, 2026)

- **Level 0** is Conch Cove, the demo. **Level 1** is Conch Cove Extended: the same location, stretched to
  5 times the area, so the pattern of what is built doesn't change.
- The first finished levels will be **two at 3 times and two at 5 times** Level 0's area. If those feel
  good once finished, maybe a level at 10 times or more later.
- **Other conversations** will grey-box the next two levels only after Level 1 is hashed out.

## Day 1. Grey-box (Dec 1, 2026)

**Size.** 216 × 288 m = 62,208 m², which is 5.06 times Level 0 (96 × 128 m).

**The layout** (the same plan as Level 0, bigger):
- The lagoon is at the front. The river climbs north in six cascades (water at 0, 6, 11, 16, 20, 24 and
  28 m) to the waterfall pool. The pool sits under a bigger Great Arch: 28 m wide, the opening 22 m tall.
- Terraces sit 4 m above each reach on both banks. Lookout Bluff is 20 m high, at the front left.
- The canyon walls are stepped in 8 m ledges, up to a 56 m rim at the back and lower toward the front.
- The stone bridge (24 m long) crosses to the mill shelf. A lift (56 m, 12 s) climbs the east wall
  to the rim. The rim path runs north, then west over the arch.
- **New:**
  - the high plank bridge near the pool (an upper loop)
  - the north-west highlands at 36 m, up one ramp, with 8 to 16 m faces all round (the sluice crank, Day 8)
  - the east jungle shelf (+6 m), up a ramp
  - ramps everywhere so every terrace connects
- **Hermit's Strand** is cut off by water all round. The stepping blocks stop 19 m short of it; a running
  double jump plus a dash is 15.5 m, so only the ferry (Day 9) gets there. If Pip does land there, he pops back.

**Numbers.**
- Route walk, bluff to the top of the arch, by the game's own walking code: **172.7 s** (2.9 minutes;
  160 s walking, 12 s on the lift). At a run it's about 80 s. Level 0's walk is 72 s.
- Trap squares: 631. Of these, 629 are Hermit's Strand, on purpose; the other 2 are single specks.
  Map: `screens/day1-traps-map.png`.
- Triangles drawn from Pip's camera on the phone: 70,000 to 85,000. Zoomed right out: 80,500.
  The whole level from the wide test view: 162,000. Draw calls: 24 to 53.
- Frame rate on the test machine (software graphics): 56 to 60 in play.
- The land is drawn in 48 m chunks (5 × 6 = 30), so the camera only draws what it can see.

**How it's built.**
- `shared/land.js` is the land system, now shared (Level 0 was moved onto it unchanged).
- `levels/cove-kit.js` has the grey-box pieces (arch, falls, bridge, mill, wheel, flume, lift tower,
  conch posts, pins).
- `level.js` is only the plan.

**Next.**
1. Christopher plays it.
2. Then the brief for the grey-box conversations (the next two levels).
3. Then detail: block cliffs, water, plants. They go into shared/kit code, so Levels 0 and 1 both get them.

## Folk: creatures and characters (Dec 1, 2026, evening)

Christopher asked for creatures and characters next. Pages: "Conch Cove Extended · Level 1 · folk" (same link).

**What's in.** All real baked models: the model builder's Odo, Snapclaw and Shellback, and Thornbug and Bramble from the game.
- **Odo** the otter miller turns to Pip and talks: who he is, that his wheel is stuck because the sluice
  jammed and the crank is up past the Thornbugs, and a warning that one sandstone block has legs.
- **Bramble** the badger rests on the bridge and talks about his shop in Bramblewick.
- **Snapclaw** sits as a plain sandstone block until Pip comes close, then pops out and scuttles side to
  side. A hit on its stone front clinks off ("get round behind it"); hit it from behind or the side, after a
  roll or a dash. Standing in front of it gets Pip pinched (one heart).
- **Thornbugs** wander and chase as before, now as the baked model. Foes no longer walk off ledges or into water.
- **Shellback** waits at a sand slipway on the east beach, swims round the stepping blocks and lands Pip on
  Hermit's Strand in **15.2 s**, with no falls. Hermit's Strand is no longer a trap: the ferry is the way
  there now, as planned. Wait by the other slipway and he comes back for Pip (15.8 s).
- **Who's where:** Odo at his mill. Bramble resting on the stone bridge. Seven Thornbugs: three on the
  highlands (where the sluice crank will be), four on the terraces. Five Snapclaws: one on the path just
  below the bridge-terrace ramp, one on each beach, two on Hermit's Strand.

**Numbers** (`tests/folk.py`, game clock):
- Snapclaw: still a block when Pip is 5.5 m away, out when he's 2.3 m away; front hit 0 damage and a clink;
  hit from behind counts; standing in front costs a heart.
- Route walk unchanged: 172.7 s. Trap squares: 2 single specks (the strand is fixed).
- From Pip's camera: 84,000 to 245,000 triangles, 38 to 54 draws. Zoomed right out over the bridge: 423,000
  triangles, 73 draws. Postcard: 472,000 triangles, 78 draws.
- A character is up to 17 moving pieces, each one draw. So characters are only drawn when they're in the
  picture, within 140 m and inside the fog, and only up to what the rest of the picture leaves under 78 draws.

**Pictures:** `screens/folk-odo-phone.png`, `folk-crab-phone.png`, `folk-ferry-phone.png`, `folk-bramble-laptop.png`, `folk-thornbug-laptop.png`.

**Next.** Water detail, or the model builder's cove buildings and palms in place of the grey boxes.

## Filled (Dec 2, 2026; claude/pip-populate-brief.md part 3)

Page: "Conch Cove Extended · Level 1 · filled" (same link). Page size 6.1 MB (5.0 MB of it textures, only the groups this level uses).

**Real models in place of the grey boxes:**
- Watermill, turned so its wheel is over the race and its door faces the bridge. The wheel is still and dry until the crank; then it turns and water falls on it.
- Stone arch footbridge at 2.9 times its size over the river; Pip walks its real curved deck.
- Bucket lift cage on the east cliff, riding with the lift.
- Sluice gate and three flume sections on the highlands.
- Three conch posts, the giant clam on Hermit's Strand, and a jetty off the west beach.
- Stepping blocks, and 15 block stacks.
- Three survey pins, signposts, and the laundry line and wheelbarrow in Odo's yard.
- All 11 Palms models, through the plant rules (which now keep clear of placed things); the Flora boulders and rocks.

**Still grey:** the Great Arch, the high plank bridge, the plank gangway up to the mill loft, the shell-mark rock, the waterfall.

**The chain:**
1. Turn the crank on the highlands (a swing). Sets `cove.millRunning`; toast "The wheel turns! Water runs down the mill race."
2. Blow the posts low (west beach), middle (by the bridge), high (top of the arch). A wrong note starts the tune again. Sets `cove.clamOpen`; toast "The giant clam opens!"
3. Pick up the Conch Horn inside the clam. Sets `item.conch_horn`.

Odo's lines move on at each step.

**Findables:**

| What | Number | Where |
|---|---|---|
| Star coins | 129 | Trails down the bluff, up the highland and shelf ramps, over the bridge, up the gangway and along the rim; rings at the pins, the lift top and the jetty end; four at each of four dead ends |
| Chests | 6, 10 coins each | 60 coins in all |
| Secrets | 6 | Broken open (three chests behind cracked boulders: the highland ledge, the bridge terrace wall, the west beach); up high (the lift top); behind (a wall of block stacks at the east beach's end); hidden (Hermit's Strand's far end, shows when Pip comes close) |
| Cracked boulders | 3 | |
| Survey pins | 3 | The highlands (36 m), the jungle shelf (34 m), the top of the arch (56 m) |
| The X | 1 | On Lookout Bluff, once all three pins are planted; digging it gives the Map Fragment (`fragment.cove`) |
| Teacher's clue | 1 | The rolled map in the mill loft (the balcony on the ridge, up a plank gangway from the terrace north of the mill); `clue.cove` |
| Signs | 2 | "West: Windmill Rise, home." at the west exit; "Odo's Mill. Fresh flour, when the wheel turns." |
| Sparkle rings | 2 | By two boulders |

**Foes:**
- 8 Thornbugs: the highlands (guarding the crank and a pin), the terraces, the jungle shelf's pin.
- 6 Snapclaws: on the beaches and Hermit's Strand, each 2.7 to 4.2 m from a real block stack.

**Characters** (lines from the brief):
- Odo, in his yard by the porch: three states.
- Bramble, on the arch bridge: only after `met.bramble`; gone once `rise.bridgeDown`.
- Shellback, the ferry.

Every character in every state is in `screens/fill-continuity-sheet.png`.

**Numbers** (`tests/fill.py`, game clock):
- Each boulder:
  - Pip can't reach the chest before breaking it (he gets no nearer than 4.5 to 5.4 m).
  - Three swings break it, and the chest opens: 10 coins.
- The chain:
  - The crank turns the wheel at 0.6.
  - A post out of order doesn't count; low, middle, high opens the clam.
  - The horn shows and is picked up.
  - Odo's first line changes at each step.
- The loft: the gangway walks up to 28.2 m, and the clue is found.
- Hermit's Strand: the hidden chest shows when Pip comes close.
- With the spyglass (set from the address), the pins count 1, 2, 3; the X shows; the dig gives the fragment.
- Route walk unchanged: 172.7 s. Trap squares: 2 single specks.
- Triangles drawn: 87,000 to 514,000 in play, 538,000 at the postcard (budget 600,000). Draws: 30 to 78 (under 80).
  - Getting there took two changes: the water is now one mesh, and this level draws its land in 60 m pieces.
- Frame rate on the test machine (software graphics): 20 to 54.

**Pictures:**
- `screens/fill-places-phone.png` (sluice, post, clam, pin, boulder, chest, block stacks, coins, gangway, yard)
- `screens/fill-places-laptop.png` (mill wheel, bridge, lift, jetty, strand, Bramble)
- `screens/fill-continuity-sheet.png`
- `screens/fill-postcard.png`, `screens/fill-zoomed-out-laptop.png`, `screens/fill-zoomed-out-phone.png`

**Not done yet (from the guide's checklist):**
- The heart pickup and the heart container (no model yet). Chests hold coins.
- The far peak with the glint on the north horizon.
- One thing the old map gets wrong.
- Birds or other life on a routine.
- Pieces handed back to the grid level builder.
- Level 0 still waits on story decision E and the teacher's name.

**Asks:**
- New flags, for the hub's table:
  - `pin.<level>.<n>`: which pin is planted, set by `shared/finds.js` beside `pins.<level>`.
  - `item.map_fragment`: set when the fragment is given, beside `fragment.<level>`.
- Textures: the signpost alone brings in the 667 KB `builds` group. A lighter sign would take this page from 6.1 to 5.4 MB.
