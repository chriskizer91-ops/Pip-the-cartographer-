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
