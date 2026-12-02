# Mirrormere (Level 3): progress

Built by the **second level builder** (branch `levels-2`, from `epic-levels`). Brief: `claude/pip-greybox-level-brief.md`.
Playable page: `levels/mirrormere/index.html`, built by `levels/build.py mirrormere ...`. Published for
Christopher at https://claude.ai/artifact/8nFWNAoyPQo2ysZdhqy4Qo and republished in place.

Plan section: `docs/epic-levels.md`, "Level 3. Mirrormere".

## Day 1. Grey-box (Dec 1, 2026)

Christopher played the Windmill Rise grey-box first and called it "a perfect gray box".

**Size.** 248 × 252 m = 62,496 m², which is **5.1 times** Level 0 (96 × 128 m).

**The layout.**
- Pip arrives from the east road and crosses a marsh on a plank boardwalk (two Mosslug stand-ins on it) to
  the jetty. Fennimore's stand-in is on the jetty.
- **The mere** fills the middle and west (water at 2 m, shores at 3.5 m). In it: **Willow Isle** (36 × 28 m,
  the great willow on a low mound), the **Sunken Belfry** on its islet (leaning, broken off), three
  **sounding buoys** (the survey pins, 2 × 2 m floats a jump or two off the shore or jetty).
- **Heron's Weir**, north-west: the upper pool at 18 m spills over a 60 m crest in one white line. A plank
  walk runs along the crest. The **fish ladder** beside it climbs 8 steps of 1.8 m (one jump each) from the
  west shore to the top, where the road north leaves (to Amberfall).
- **The lily shallows**, south-west: shallow water Pip wades through, lily pads, the **Frog Choir stone**
  with its four pads.
- **Heron Point**, west: a spit with the stone heron looking west.

**New room to explore** (the plan's sketch was for a small room):
- A shore **all the way round** the mere: the west shore, the south shore, the reed beds in the south-east.
- The **rim walk**, 18 m, along the north above the lake, from the weir east, and a 30 m ramp down to the
  north-east meadow. With the fish ladder this is an upper loop round the back.
- The north-east meadow with oaks; willows round the shore; reeds round the marsh.

**Stand-ins for the plan's mechanics** (all in `level.js`, simple, to be replaced):
- **Rafts** (the plan's fallback: fixed lanes): jetty to Willow Isle, Willow Isle to Heron Point, the south
  jetty to the belfry. Stand still on a raft and it sets off (4 m/s); stand at the far dock and it comes to
  fetch you. Pip rides it, and safe-spot pop-back still works.
- **Wading**: the lily shallows and the causeway (Willow Isle to the belfry door). Pip stands 0.35 m into the
  water; beaches slope down to it in half metres so he walks in and out. In the plan the causeway only shows
  once the three buoys are mapped; for now it is always there.
- **The bell** (on a post by the belfry door): Attack it and for 25 s the belfry stands whole, seven stepping
  stones rise from the belfry islet to the lily shallows, the chest shows on Willow Isle, and the stair (a lift
  at the door) climbs to the top room at 22.5 m. When time runs out, Pip is set down by the door. Tested:
  stones rise and sink, stair climbs to 22.5 m, Pip set down, stair does nothing without the bell.

**Exits.** East at z 144 (to Windmill Rise), north at x 10 (top of the fish ladder, to Amberfall).

**Numbers.**
- Route, east road → boardwalk → jetty → raft → Willow Isle → raft → Heron Point → west shore → wading the
  lily shallows to the Frog Choir stone, by the game's own walking code: **94.9 s** (72 s walking, 23 s on
  two rafts). No STUCK.
- Trap squares: **0**. Every square Pip can stand on leads back to the start (the isles through the raft
  lanes). Map: `screens/day1-traps-map.png`.
- Triangles drawn from Pip's camera on the phone: 81,000 to 101,000. Laptop: 110,000. Whole level from the
  wide views: 164,000 to 260,000.
- Draw calls: 24 to 52 in play. The whole-level top view is 103 (over the 80 budget): the land is 36 chunks
  of land and water. Rafts, the belfry and the flip pieces are their own meshes; they can merge later.
- Frame rate on the test machine (software graphics): 34 to 60.

**Pictures** in `screens/`: `day1-postcard.png`, `day1-top.png`, `day1-phone.png` (east road, jetty, Willow
Isle, weir walk), `day1-laptop.png` (wading by the Frog Choir stone), `day1-zoomout.png`, `day1-traps-map.png`.

**How it's built.**
- `level.js` is the plan on top of `shared/land.js`, plus the stand-ins above.
- `levels/wetland-kit.js` (new): the belfry (leaning and whole), the bell, willows, reeds, lily pads, the Frog
  Choir stone, the heron, buoys, rafts, plank decks, the weir walk, fish ladder pools. It uses `MEADOWKIT`'s
  trees, markers, chests and pins.
- The rafts make the level's own no-dead-ends check: a copy of `LAND.traps` that also joins the two ends of
  each raft lane.

**What the plan got wrong (or needs changing).**
- **The belfry's size.** The models brief has it 5 m wide and 12 m tall. Across a 250 m lake that is tiny,
  so the grey box is 7 m wide, 15 m leaning and 24 m whole. Question for Christopher: bigger still?
- **Reflections** (the PlayStation trick: upside-down copies under see-through water) are not in the grey-box.
  The water's bed hides anything under the surface, so this needs a change to the shared water (Asks).
- The plan's raft is poled with currents. The fixed lanes are its own fallback and feel fine for a grey-box.

**Asks for the epic level builder.**
1. **`LAND.traps` taking extra links** (raft lanes, ferries), so levels don't copy the check.
2. **Riding a moving part**: the same ask as Windmill Rise's sail. The rafts here are written in the level
   (a raft is ground wherever it is; it carries Pip). Shared code would serve both.
3. **Reflections**: a way to see upside-down copies under the water (a see-through bed, or no bed under
   chosen water).
4. **Wading**: water Pip can stand in. Here it is a deck 0.35 m under the surface; a shared flag would be cleaner.
5. The fixed views: since the haze was added, a top view higher than 400 m is past the camera's far clip
   (`levels/page.js` sets `c.far = 400`). Conch Cove Extended's top view is at 470 m.

**Next.**
1. Christopher plays it.
2. Then detail on both levels, following `levels/DETAIL.md` (merge `origin/epic-levels` first).

## Detail 1. Plants, textured pieces, a bigger belfry (Dec 1, 2026)

Christopher: yes to a bigger belfry, and "let's add details to both levels now".

**What changed.**
- **The belfry is bigger**: 10 m wide, 21 m leaning (it leans north, so it shows side-on from the jetty), 34 m
  whole. Its islet is 18 × 18 m. The causeway, bell, stair, raft dock and stepping stones moved with it. The
  top room is now 33 m up; the stair climbs faster (6 m/s).
- **Plants**, grown by rules with the shared `PLANTS` and the shapes in `levels/meadow-kit.js`: 14 weeping
  willows along the shore (the plan asked for 14), the great willow on Willow Isle (1.6 times size), 335
  cattail clumps at the water's edge, 1,314 long grass, 36 oaks and 8 birches further back, 572 flower clumps,
  3,259 grass tufts, 121 ferns, flower bushes on the paths. About 75,000 plant triangles; 65 trunks Pip bumps
  into. Willow Isle and the raft docks are kept clear of trunks. The grey willow and reed boxes are gone.
- **Textured pieces**: wood in the darkened dirt tile (see Windmill Rise), the belfry and stonework plain
  grey with grain (the tiles made it olive or pink).

**Numbers.**
- Route walk: **94.9 s**, unchanged, no STUCK. Trap squares: **0**. The bell retested with the bigger belfry:
  stones rise and sink, the stair climbs, Pip is set down by the door.
- Triangles drawn from Pip's camera on the phone: 109,000 to 118,000. Laptop: 140,000. Whole level: 210,000
  (postcard) to 320,000 (top view).
- Draw calls: 35 to 59 in play; 115 for the whole-level top view. Frame rate (test machine): 33 to 60.
- Pictures: `screens/detail1-postcard.png`, `detail1-phone.png` (east road, jetty, Willow Isle, belfry),
  `detail1-laptop.png`, `detail1-top.png`, `detail1-zoomout.png`, `detail1-traps-map.png`.

**Next.** Christopher plays it. Then: the model builder's batch 2 (belfry both states, raft, bell buoy,
willow), reflections (Ask 3), flowing water and mist when built, and the game (buoys and the depth-ring map,
the Frog Choir, the heron).

## Populate 1. Coins, chests, foes, signs, characters (Dec 1, 2026)

Same helper as Windmill Rise (`MEADOWKIT.populate` and `MEADOWKIT.tick`). What's placed (`POP` in `level.js`):
- **76 coins**: along the boardwalk and jetty; four over each raft lane, picked up as Pip rides past; Willow
  Isle, the belfry islet, one on each sounding buoy, Heron Point, the west shore, on the lily shallows (wade
  to them), one on each fish ladder step, along the weir walk, the rim walk, the north-east meadow, the south
  shore, and round the hidden chest.
- **3 chests**: the weir landing; Willow Isle's, which **exists only during the bell's flip** (the plan's
  "chest that is not there"); one **hidden** in the south-east reeds.
- **The Thistle Shield** (the level's key item) floats in the belfry's top room, only during the flip.
  Ring the bell, ride the stair, walk in: "Found the Thistle Shield!"
- **The Glimmerwing** (stand-in moth) hovers in the south-east reeds and flutters away whenever Pip comes
  within 7 m, always toward the hidden chest (the plan's "follow the moth").
- **Foes**: 5 Thornbugs on dry ground (north-east meadow, south shore, west shore, the rim walk) and 2
  Mosslugs (stand-ins, slow, under mossy shells) on the north-east shore and in the reeds.
- **Fennimore** the frog fisher (stand-in, straw hat, rod) on the jetty, 3 lines about the rafts and the
  bell. Placeholder lines.
- **Signs**: at the east road, the foot of the fish ladder, the Frog Choir.

**Tested in the game:** Fennimore speaks; the weir chest gives 5 coins; before the bell the isle chest and
the shield are hidden, after it both show; the stair climbs to 32.5 m and walking in finds the Thistle
Shield; after 25 s both hide again and Pip is set down by the door; the moth flies off toward the hidden chest.
Route 94.9 s, unchanged; 0 trap squares. Phone: 79,000 to 130,000 triangles, 30 to 48 draws. Pictures:
`screens/populate1-phone.png` (Fennimore, a Mosslug, the reeds, the fish ladder), `populate1-laptop.png`.

**Not placed yet:** Pondskaters (no model or art in code yet), the Frog Choir's frogs, the heron's sluice
chest. **Asks**: the same as Windmill Rise (6 to 9).

## Real models (Dec 1, 2026)

Same swap as Windmill Rise (see its PROGRESS): the real treasure chests (the weir's, Willow Isle's during the
flip, the hidden one in the reeds), the painted star coin (76, in 3 instanced batches), the sparkle ring on
pick-up, the real Thistle Shield in the belfry's top room, the real **Mosslug** (as a foe; play.js's hit flash
goes through its own `setFlash`), the real **Glimmerwing** in the reeds (0.6 size, its eye-spots flash when
Pip finds it, then it flutters off toward the hidden chest), real signposts and torches (jetty, weir landing,
belfry islet), Flora oaks, birches and pines (pines on the rim walk), and the impostor forest on the hills.
Fennimore stays a stand-in (no model yet).

Retested: route **94.9 s**, 0 trap squares; Fennimore talks; the weir chest opens (real lid and light);
bell: isle chest and shield appear, stair to 32.5 m, shield found, both hide again after 25 s; the
Glimmerwing flees toward the hidden chest. Phone: 177,000 to 218,000 triangles, 48 to 65 draws. Pictures:
`screens/real-phone.png` (the Mosslug, a wide view with the forest), `real-glimmerwing.png`.

## Real models, batch 2 (Dec 2, 2026)

- **The belfry** is the real Sunken Belfry at 2.8 times: 34 m to the finial, as Christopher asked for. The sunk one leans with its
  water line on the mere; the whole one (window glowing) stands on the islet in the flip, door facing the stair.
- **The bell** is now the real bell buoy, just off the islet's north-east corner: hit it and it rings, the whole belfry's bell
  swings, and the flip starts. The stair goes to the bell room (23 m), where the Thistle Shield waits and the teacher's initials are
  scratched in the wall (story doc section 8; only there during the flip).
- Real log rafts (deepened so they sit in the water), jetties and boardwalk sections laid along the decks, six mooring posts, the
  heron statue, the frog stone, lily pads in the shallows, willows (the great willow 11 m) and cattails along the water.
- **Fennimore** is the real frog fisher on the jetty.
- Two **Pondskaters** skate the open mere by the raft lanes.

Numbers: route 94.9 s, traps 0, phone 49 to 85 draws and 180k to 235k triangles, whole-level top view 147 draws.

## Filled (populate brief part 3, Dec 2, 2026)

- **Fennimore** is the shared kind of character (`FOLK.npc`) on his jetty; his four states are the brief's lines.
- **The belfry bell**: swing at the sunken belfry's door and its old bell rings (`mere.belfryRung`, toast "Bong! The old
  bell rings out over the mere, and the belfry stands whole!"). The separate bell buoy is gone. The stair climbs to the bell
  room, now at the sill under the hanging bell (21.7 m); Pip walks round the bell.
- **The Thistle Shield** sits on the Mossy Pedestal in the room's corner; **the teacher's clue** is the ink bottle on the
  sill (`clue.mere`, the brief's toast). Both are there only while the tower stands whole.
- **The sounding buoys**: each is a real bell buoy beside its float, with a shared survey pin on the float (`pins.mere`).
  After all three, the X shows on the great willow's isle (Map Fragment).
- **Signs**: the first now starts "East: Windmill Rise."
- **Foes**: Mosslugs moved onto the boardwalk and the north jetty; 3 Pondskaters on open water; 5 Thornbugs on the dry rim.
- Real fern clumps along damp ground; driftwood on the beaches.
- **Coins 132** (was 76), **chests 6** (three new: the north jetty's end, behind the heron, the north-east rise; one hidden,
  one only in the flip), **characters 1**.
- Page 6.2 MB (textures 5.1 MB). Phone 38 to 69 draws, 205k to 272k triangles along the route.
- The rafts now tell the game they are dry (`wetAt`), which the merged `play.js` asks for; without it Pip couldn't step on.
- Proof: `continuity-mm.png`, chain test (Fennimore, ring, stair, shield, clue, 3 pins, X) all pass. Route 94.9 s, traps 0.

### Asks (part 3)
5. Lily pads: the brief says big ones are floors to hop on. They sit in the wading shallows for now (Pip wades past them).
