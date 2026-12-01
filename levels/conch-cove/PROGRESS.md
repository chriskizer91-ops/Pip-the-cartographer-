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

**Next.** Christopher's answer on the reshape, then Day 2 (sculpted land in `shared/land.js`, Pip walking
slopes, decks for the bridge and arch, a top-down height picture).
