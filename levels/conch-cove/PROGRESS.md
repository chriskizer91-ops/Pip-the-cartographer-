# Conch Cove (Level 0, the demo level): progress

Level 1, Conch Cove Extended (the same place at 5 times the area), is in `levels/conch-cove-1/`.

Since Dec 1 the level is built with the shared land system (`shared/land.js`) and the cove pieces
(`levels/cove-kit.js`). The page and build are shared too: `levels/build.py conch-cove ...`, `levels/page.js`,
`levels/shell.html`. The level's own file is `level.js` (it was `cove.js`).

Playable page: `levels/conch-cove/index.html` (built by `build.py`), published for Christopher at
https://claude.ai/artifact/KcaaJv2sUHffpmJaaYXKnY (same link every day; it's republished in place).

## Day 1. Grey-box (Dec 1, 2026)

**Done.** The whole cove in plain blocks on a 1 m height grid, 96 × 128 m: Lookout Bluff (16 m), terraces at
12 / 8 / 4 m, the west bank (1 m) and the east mill bank (2 m), the river from the waterfall pool to the lagoon,
the mill race, the side ledge (5 m), stepping blocks and Hermit's Strand, canyon walls with a 32 m rim and
ridges at 38 to 42 m, the Great Arch (a deck of rock over a 14 × 24 m opening) with the falls notch behind it,
the bridge, the mill (walls, roof, chimney, still wheel), the sluice and flume, a grey-box lift (stand on it at
the bottom and it climbs to the rim), three conch posts, three survey pins, the shell-mark rock.

**How it plugs in.** `cove.js` wraps `ROOM.build`: a room with `cove: true` is built by the level and returns
the same object `ROOM.build` returns, so `shared/play.js` plays it untouched. No file in `shared/`, `src/`
or `models/` was changed. The room format didn't change.

**Numbers.**
- Walk, bluff to the top of the arch, by the game's own walking code on a fixed 1/60 s clock:
  **71 s** (59 s walking, 12 s on the lift). The plan's target was 90 s.
- Triangles drawn: 50,000 to 56,000 (budget 200,000 to 600,000). Draw calls: 13 to 24.
- Frame rate on the test machine (software graphics, no GPU): 47 to 60 in play, 32 to 40 for the wide views.
  The real phone test is Day 7.
- Screens: `screens/day1-postcard-vs-concept.png`, `day1-phone-walk.png`, `day1-laptop.png`, `day1-top.png`.

**What the plan got wrong (asked Christopher before Day 2):**
1. **The terraces face away from the camera.** The map has the land falling north and east from the bluff,
   so every sandstone face looks north or east, and the camera always looks north. From the bluff and
   from the postcard spot you see flat green and no faces at all. The concept picture is the other way
   round: the lagoon is lowest at the front, and the land rises away from the viewer toward the waterfall,
   so the faces turn toward you. This is fact 1 of the plan again ("a postcard needs land that rises to
   the north").
2. **The canyon reads as a box.** A sheer 32 m wall all round, close on both sides. In the picture, the tall
   walls are only at the back around the arch, the sides step down in broken ledges with jungle on them,
   and the arch is bigger in the frame.
3. **Walk time** is 71 s, not 90 s. Fine if the reshape adds a few switchbacks.

**Shared runtime note for the coordinator.** `play.js` makes the painted backdrop bands `transparent`, so they
draw in the last pass, and in a room bigger than about 70 m they paint over far land (the yellow clover trees
showed up in the middle of the cove). The level page sets them to opaque, drawn first and never in front.
Worth doing in `play.js` itself.

## Day 1b. Christopher's answers: reshape, joystick, movable camera (Dec 1, 2026)

**Christopher's decisions** (read these, coordinator, they change the plan):
- **The camera moves.** Not a fixed angle any more: the player turns it round Pip, tilts it and zooms.
  Camera zones (Day 3) become optional nice-to-haves, not the only way to see the postcard.
- **Controls:** a joystick bottom left on the phone (lean a little to walk, push to the edge to run);
  WASD or arrows on the laptop, tapping a direction twice and holding it runs. Not fancy, two speeds.
- **The concept picture is a style reference** (it's like an advert for the game), not a layout to match
  shot for shot. Somewhere in the game should look like it.
- **Yes to the reshape:** the land climbs away from the camera.

**Done.**
- `shared/play.js` (the only shared file touched, and only in Play; the builder's editing is unchanged):
  - **Camera:** drag (finger or mouse) to turn and tilt, pinch or mouse wheel or +/- to zoom (5 to 48 m),
    Q/E to turn. It starts at the old angle. Fog scales with zoom. The camera rides up over any land
    between it and Pip (checked at 11 points along the line, including just past the room's edge).
  - **Movement:** relative to the camera. Walk 3.6 m/s (the old speed), run 6.4 m/s. The run cycle plays
    1.55 times faster when running (Pip has one run cycle in `src/`; a real walk cycle is a model-builder job).
  - **Joystick** (`STICK` at the top of `play.js`): only on touch screens, inside the play view, so the
    builder's Play gets it too with no change to `editor.js`. A quick tap on the view still walks Pip there.
  - **Keys changed:** Shift now runs (it used to roll). Roll is K (and the Roll button), as before.
- `cove.js`: the cove reshaped.
  - The lagoon is lowest, at the front. The river climbs north in four cascades (water at 0, 2, 6, 10, 14 m)
    to the waterfall pool. The banks step up beside it, and their block faces turn toward the camera.
  - The walls are stepped in ledges from the floor and capped by a rim that is 40 m at the back and lower
    toward the front.
  - The arch is bigger (18 m wide, a 20 m opening) and its pillars rise sheer. The mill sits on a shelf
    with the wheel over its race. The lift goes from the shelf to a sheer landing on the east rim.

**Numbers.**
- Walk, bluff to the top of the arch: **72 s** (61 s walking, 11 s on the lift).
- Triangles drawn: 53,000 to 58,000. Draw calls: 12 to 24. Frame rate on the test machine
  (software graphics): 48 to 60 in play.
- Controls, measured with real input events:
  - stick leaned 3.3 m/s, stick pushed 6.4 m/s
  - D held 3.6 m/s, D tapped twice and held 6.4 m/s
  - a 100 px drag turns the camera 56°
  - stick-up after turning goes within 1° of "away from the camera"
  - the laptop shows no joystick
- Screens: `screens/day1b-*.png`.

**For the coordinator.**
- `builder/index.html` needs a rebuild to pick up the new controls. I didn't touch it, as it's your file.
  I built it locally: no errors, and its Play shows the joystick.
- The backdrop-band note above still stands.

## Day 1c. No getting stuck, and real movement (Dec 1, 2026)

**Christopher's ask:** he fell off the first stairs and got stuck. Everything should be walkable or lead
back: cliffs force a set path, falling in water puts you back on land, a pit you can't leave pops you
back onto the path. And get the walking mechanics right before building more map: jump while walking and
running, a faster run, moves that chain (run up to a creature and run away), maybe a double jump.

**Land (cove.js, me).**
- The level now works out, square by square, whether Pip could walk back to the start from there.
  Going down any drop is fine; going up he can manage 1 m (one jump). The lift counts both ways.
- Squares that can't get back are traps, given to the game as `W.trapAt`.
- The pocket under the first stairs is now level with the terrace beside it. Both beaches have a ramp up.
- Trap squares went from 2,124 to 14 (wall ledges and two sand specks at the river mouth).
  Proof: `screens/day1c-traps-map.png`.
- The stepping blocks are left out of the traps on purpose (a jumping puzzle).

**Movement (shared/play.js, a Fable 5.2 helper at high effort; I checked it on the cove).**
- Run 8.2 m/s with a 0.15 s ease in and out; walk 3.6.
- Real jump from standing, walking or running, keeping speed. Apex 1.35 m; running jump 5.6 m long.
  Double jump total 2.35 m; running double jump up to 10.25 m.
- Coyote time 0.1 s, jump buffer 0.12 s.
- **Climb:** one jump 1.45 m at most, two jumps 2.45 m at most. 4 m and 3 m faces are never climbable
  (300,000 random frames). Levels can read `PLAY.CLIMB`.
- **Chains:** roll out of a run keeps 8.2 m/s; jump out of a roll from 0.36 s; attack while running is a
  lunge; after the sword hits (0.3 s), roll, jump or walking away cancels the swing. No roll in the air.
- **Safe return:** landing in water, on a trap square, or falling 30 m blinks 0.4 s and puts Pip on
  `W.lastSafe`. No heart lost. A one-time message per kind, then just the blink.
  Water is still a wall on foot; it can be jumped over in the air.
- **Extras:** a round shadow under Pip; a flip on the second jump; jumping clear of spikes doesn't hurt.
- The level page's Roll / Jump / Attack buttons now fire on touch-down, not lift.

**Checked on the cove.**
- Route walk: 72.2 s, no snags.
- Joystick lean 3.4 m/s, push 8.2 m/s. D held 3.6, D double-tapped 8.2.
- Walking off either side of the first stairs, Pip can walk out:
  - north side: straight on, along the terrace
  - south side: round by the new beach ramp
- A running jump into the river: "Splash! Pip hops back onto dry land", hearts 3 to 3.
- The builder's Play loads with no errors (the helper tested Thornbugs, chests, cracked walls, signs and
  exits there).

**Open design questions** (not urgent, for Day 9 and the polish pass):
- A running double jump can cross the river where the far bank is lower. A river wider than 10.25 m is
  a sure wall; wider than 5.6 m stops a single jump.
- Hermit's Strand: with these jumps the stepping blocks probably reach it, and it is also walkable from
  the east beach right now. If it should stay the ferry's secret, widen the water round it on Day 9.

**For the coordinator.**
- `shared/play.js` changed a lot (movement, jump physics, safe return, shadow).
- `builder/index.html` needs a rebuild to pick all this up.
- The Roll / Jump / Attack buttons in `builder/editor.js` could also fire on `pointerdown`.

## Day 1d. Bigger jump, Dash, dash attack, far zoom (Dec 1, 2026)

**Christopher's asks:**
- A normal jump at least Pip's full height, and the double jump double that.
- A jump attack that gets above creatures.
- A Dash button faster than the run.
- Attack tapped twice = a dash attack.
- No minimap: zooming out far is the overview.

**Done (shared/play.js, me).**
- **Jump:** Pip is 2.75 m tall to the ear tips. Gravity is 34 m/s² (was 24) so the big jump stays snappy.
  - Single jump 2.75 m, 0.82 s in the air; double jump 5.5 m, 1.4 s.
  - Jump length: walking 2.9 m, running 6.7 m, running double 11.5 m.
  - One jump clears a Thornbug (1.57 m tall) by 1.2 m.
- **Climb:** one jump gets onto 2.5 m (code ceiling 2.85), two jumps onto 5 m (code ceiling 5.6).
  6 m and 8 m are never climbable. **4 m terrace faces can now be double-jumped**, so a cliff that must
  stop Pip needs to be 6 m or more.
- **Dash** (button on the phone, L on the laptop):
  - 18 m/s for 0.22 s (3.9 m), then he carries on at a run if the stick is held.
  - Once in the air, perfectly level. A 0.4 s wait between dashes. Spikes don't hurt during a dash.
- **Dash attack:** Attack twice within 0.32 s, or Attack during a dash. It bursts forward and hits
  everything it passes once, as two hits. A swing plus a dash attack defeats a Thornbug.
- **Zoom:** out to 90 m (was 48); fog keeps pace.
- **The level:**
  - The cove's trap check now uses `PLAY.CLIMB.one`: 6 trap squares left, the two sand specks.
  - The test page exposes `MODELS` and `ROOM` so tests can add creatures.

**Checked.** Route walk 72.2 s, no snags. The builder's Play loads with no errors; it has no Dash button,
but L works there.

**For the coordinator.**
- `builder/shell.html` could get a Dash button (game.dash()).
- The double-tap timing uses the game's own clock (`clockT`).

## Christopher's decisions on levels (Dec 1, 2026, 1 pm)

- **Conch Cove is Level 0, the demo level.** The levels after it are the real ones.
- **Level 1 and on must be much bigger:** at least 3 times Conch Cove's area, with the odd small level
  allowed at 2 times. He'd like to see 10 times tried. They should feel like genuine levels, a few minutes
  of running each.
- **He is happy with Pip's moves and the grey-box style.** No more moves are needed for now.
- **Order of work stays:** grey-box first, then land detail, water and plants, then real models and textures.
- **More levels at once:** he asked whether one or two extra conversations should grey-box levels in
  parallel. My answer: yes, once the shared land step is in (see Next).

**Next.** Day 2: the shared land step, `shared/land.js`.
- The cove's height grid, decks, "can Pip get back" check and mesher become the shared format.
- Land is built in chunks, and only the chunks near the camera are drawn, so a level can be 10 times
  this size.
- Then a brief for the grey-box conversations, then Conch Cove's detail.

## Folk: creatures and characters (Dec 1, 2026, evening)

Christopher asked for creatures and characters next. Pages: "Conch Cove · Level 0 · folk" (same link).

**What's in.** All real baked models: the model builder's Odo, Snapclaw and Shellback, and Thornbug and Bramble from the game.
- **Odo** the otter miller turns to Pip and talks: who he is, that his wheel is stuck because the sluice
  jammed and the crank is up past the Thornbugs, and a warning that one sandstone block has legs.
- **Bramble** the badger rests on the bridge and talks about his shop in Bramblewick.
- **Snapclaw** sits as a plain sandstone block until Pip comes close, then pops out and scuttles side to
  side. A hit on its stone front clinks off ("get round behind it"); hit it from behind or the side, after a
  roll or a dash. Standing in front of it gets Pip pinched (one heart).
- **Thornbugs** wander and chase as before, now as the baked model. Foes no longer walk off ledges or into water.
- **Shellback** waits at a sand slipway on the east beach. Stand on his shell and he swims Pip to Hermit's
  Strand in **8.8 s**, with no falls in the water. Wait by the other slipway and he comes back for Pip (9.4 s).
- **Who's where:** Odo at his mill, at the top of the ramp from the bridge. Bramble resting on the stone
  bridge. Four Thornbugs: two on the side ledge where the sluice crank will be, one on the bridge terrace, one
  on the west beach. Three Snapclaws: one on the 12 m landing of the path down from the bluff, one on the east
  beach, one on Hermit's Strand.

**Numbers** (`tests/folk.py`, game clock):
- Snapclaw: still a block when Pip is 5.5 m away, out when he's 2.3 m away; front hit 0 damage and a clink;
  hit from behind counts; standing in front costs a heart.
- Route walk unchanged: 72.7 s. Trap squares unchanged: 6 sand specks.
- From Pip's camera: 79,000 to 109,000 triangles, 36 to 50 draws. Zoomed right out: 59 draws. Postcard: 32 draws.
- A character is up to 17 moving pieces, each one draw. So characters are only drawn when they're in the
  picture, within 140 m and inside the fog, and only up to what the rest of the picture leaves under 78 draws.

**Pictures:** `screens/folk-odo-phone.png`, `folk-crab-phone.png`, `folk-ferry-phone.png`, `folk-bramble-laptop.png`, `folk-thornbug-laptop.png`.

**Next.** Water detail, or the model builder's cove buildings and palms in place of the grey boxes.

## The first lesson (Dec 28, 2026)

Rebuilt as the first thing a new player sees: every stand-in is now Christopher's own model, the Great Arch is craggy
rock with vines (`COVEKIT.rockArch`, Level 1 wears it too), it opens on a postcard after his concept picture, and a trail
of coins leads through twelve small lessons to the great conch on the arch. The plan is at the top of `level.js`.

**What changed underfoot:** the rim is 30 m (it was 40), the arch stands over it at 36 m and is reached by ramps; the
first ramps go 16 to 9.2 to 6 m; a brook with planks crosses the lower terrace; the stone bridge is curved; there is a
jetty; the rim path west of the arch is a second way out to Windmill Rise. The start is at 10.5, 114.
**Proof:** `node tools/tests/lesson/play.js <built game> [pictures] [phone|laptop]` plays it all.
