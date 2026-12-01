# Conch Cove: progress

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

**Next.** Day 2: sculpted land in `shared/land.js`, so the cove's height grid becomes the shared format
(smooth slopes and real decks for the bridge and arch), plus a top-down height picture.
