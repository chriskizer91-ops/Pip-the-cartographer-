# Level builder and map: notes from the map-builder conversation

Written Dec 1, 2026 by the conversation that built the grid level builder, the shared game runtime and Pip's ink map, and that wrote the epic-level plan, the image prompts, both epic briefs and the sound plan. Everything here was checked against the repo on that date. This conversation works on branch **`level-builder`** only.

For the whole game (the models, the viewer, every conversation and branch), read `docs/COORDINATOR_HANDOFF.md` on `main` first (also in the project as `claude/pip-coordinator-handoff.md`). This file covers only the map and level-builder side.

## 1. What's built

**The level builder** (`builder/`, published at https://claude.ai/artifact/QGMiDnHWTTi21BXckDvyLb) is a mode of the game for making rooms on a phone or a laptop. It is a **free sandbox**: every tool is open from the start (Christopher's choice).

- **Pip's map table:** the room is drawn as an inked parchment map on a desk, not a plain grid (`shared/inkmap.js`).
- **Ground:** paint 8 ground types: grass, dirt, clover, stone, path, leaves, moss and water. Brushes are 1, 3 and 5 squares, or a filled box.
- **Land:** hills raise or lower in half-metre steps, up to 9 steps, with cliffs drawn between levels. Walls come as full (3 squares), low (1 square) and cracked (breaks after three sword swings, for secret rooms). Walls and cliffs go see-through near Pip.
- **Place**, in groups:
  - Nature: oak, pine, bush, rock, mushroom
  - Things: fence, sign with your own words, torch, windmill
  - Creatures: thornbug, with a patrol box you can resize
  - Treasure: coins, chests (choose what each holds), the five findables, and anything can be hidden until Pip is close
  - Traps: spikes
  - Paths: Pip's start and exits
- **Move, undo, turn, resize, delete** sit in one bar when something is picked.
- **World map:** up to 20 rooms on a grid. Tap a gap between two rooms to join or unjoin them, drag rooms around, set the start room, and tear rooms out. The room types are clover meadow, mirror creek, amber woods, glowcap hollow and windmill ridge, each with its own sky, mountains, hills and palette.
- **Play** drops Pip in with the game's own camera and a live triangle count against the 1,000,000 ceiling. Walking out through an exit takes Pip into the next room. His map button shows the rooms he's mapped so far, with the rest in fog.
- **Save:**
  - Rooms and worlds save as JSON (`shared/room-format.md`), and autosave in the browser.
  - The published artifact viewer blocks downloads, so there **Copy room file** is the way out. Save works when the page is opened from the repo.

**The shared runtime** (`shared/`, used by the builder and the epic levels):

| File | What it is |
|---|---|
| `room.js` | Reads and writes a room, and builds it in 3D |
| `play.js` | Pip moving, jumping, rolling and attacking; foes on patrol and chasing; pickups, hidden things, spikes, hearts, cracked walls, chests, bounce mushrooms, signs, and travel between rooms |
| `world.js` | Rooms on a grid, joined by facing exits |
| `inkmap.js` | The parchment map drawing |
| `pieces.js` | The coin, plus stand-in models for things the model conversation hadn't made when the builder was built (chest, findables, spikes and props). **The coin is the real one** (Dec 1): Christopher's painted star coin from the Clover Hill museum on both faces of a 16-sided gold disc 0.76 m across, 64 triangles, glowing. Picture: `docs/screens/coin-before-after.png` |
| `room-art.json` | The world art shrunk to game size, made by `tools/room-art.py` |

**Sound** (`audio/`, listen at https://claude.ai/artifact/Vdk5PFwu5TehJ4YaqxVEyq):
- 40 game moments using 52 files.
- **Christopher approved all 40 on Dec 1, 2026.**
- The plan is `docs/sound-plan.md`.

## 2. Numbers that were proved (headless Chrome, software graphics, not yet on the phone)

The tests are in `builder/tests/`; how to run them is in section 5.

| Test | Result |
|---|---|
| Dungeon (`test_dungeon.py`) | 185 wall squares, 1 cracked. Pip stops 0.35 m from a wall face. Spikes take a heart. The hidden Star Compass shows only up close. The cracked wall breaks on the 3rd swing and Pip walks through. The chest opens. **13,898 triangles drawn.** |
| World (`test_world.py`) | 5 rooms and 4 joins. Tapping a gap toggles its path. Pip walks out east and arrives in Mirror Creek from the west. The fog map reads "Mapped 2 of 5 rooms". A dead end says so. |
| Land (`test_land.py`) | A plateau at 2 steps and a mesa at 4. Pip stops at the water's edge and crosses the bridge. A jump climbs 2 steps; the bounce mushroom reaches 4. The sign speaks. **12,823 triangles drawn.** |

All three passed again on Dec 1 with no page errors. A room made in the builder draws 12,000 to 30,000 triangles, so the 1,000,000 ceiling is nowhere near.

## 3. Christopher's decisions (newest first)

- **Dec 1:**
  - All 40 sounds approved as they are.
  - **The camera moves.** The player turns it round Pip, tilts it and zooms (5 to 48 m). Camera zones are optional extras.
  - **Controls:** on the phone, a joystick bottom left (lean to walk, push to run). On the laptop, WASD or arrows, with a double tap and hold to run. Shift runs and K rolls.
  - The tropical cove picture is a **style reference**, not a layout to copy shot for shot.

  These were decided in the epic-levels conversation and are on branch `epic-levels` (see `levels/conch-cove/PROGRESS.md`, "Day 1b").
- **Dec 1:** a fourth conversation, the epic level builder, builds the levels while Christopher watches. This conversation coordinates the map side and reads the pushes.
- **Nov 30:** levels built with the grid tool felt simple, so ten hand-made epic levels came next (`docs/epic-levels.md`). Each one gives at least three new pieces back to the builder.
- **Nov 30:** "make it epic". Christopher chose Pip's map table, a world map of rooms, bigger richer land, and a free sandbox.
- **Nov 30:** dungeon tools: walls, cracked walls, hidden things, chests and traps.

## 4. Open items on the map side

1. **Rebuild the builder for the new camera.**
   - The new camera and joystick live in `shared/play.js` on `epic-levels`; `level-builder` still has the old fixed camera.
   - To bring them over, merge `epic-levels` (or just its `shared/play.js`) into `level-builder`, rebuild `builder/index.html`, run the three tests, then republish the builder page.
   - The epic-levels conversation built it locally with no errors.
   - **Waiting on Christopher's OK to merge.**
   - After the merge, check that the tests still pass. They walk Pip by setting a target point, which the new movement keeps, and they reset the camera through `world.camPos`; if the new camera renames that, update the tests.
2. **Backdrop bug in `shared/play.js`.**
   - The sky and hill bands are drawn transparent and last, so in rooms wider than about 70 m they paint over far land.
   - The Conch Cove page works around it; fix it in `play.js` itself.
3. **Squash** (landing on a foe from above, with a bounce) isn't in `play.js` yet. The sounds are ready.
4. **`shared/sound.js`** isn't written yet. The sound plan says how to copy the museum's player.
5. **Real models in the builder and the levels.** (Christopher, Dec 1: the levels 2 and 3 page showed blocky stand-ins and a tiny coin. The coin is fixed in `shared/pieces.js`; the level branches get it by merging `level-builder`.)
   - `level-builder` doesn't have `main`'s latest models merged in, and `shared/pieces.js` still uses stand-ins.
   - `epic-levels` has `main` merged, so the real chest, fence, signpost, mushroom, torch and windmill (and the new flora) can replace the stand-ins once that merge comes back.
   - Add each model function to `builder/build.py`'s export list.
6. **Wording that still says "fixed camera".**
   - The README's "Where things stand" and "The plan so far" sections. They're shared with `main`; update them when the camera is merged.
   - `docs/epic-levels.md`. Its "seven facts from the code" assume the camera always looks north.
7. **Phone test:** nothing on the map side has been tried on the Pixel 7a yet.

## 5. How to build and test

```
python3 tools/room-art.py                     # only when art/reference/world changes
cd builder
python3 build.py https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.js index.html
builder/tests/run.sh test_dungeon.py test_world.py test_land.py
```

`run.sh` does all of this:
- builds a test copy in `/tmp/pip-test` (change it with `PIPTEST=`)
- downloads three.js 0.170 once
- checks that the code parses
- serves the page and runs each test
- writes screenshots to `/tmp/pip-test/shots`

Each test drives the real page through `window.__builder`, the test hook in `editor.js`.

`build.py` reads the model code straight out of `src/app.js` between the markers `const V3 = THREE.Vector3` and `/* ======================= RENDERER + BACKDROP`, so `src/` is never copied or edited. Its order is: models, then `pieces.js`, `room.js`, `world.js`, `play.js`, `inkmap.js`, then `editor.js`.

## 6. Documents this conversation wrote

| Repo (branch `level-builder`) | Project copy | What it is |
|---|---|---|
| `shared/room-format.md` | none | The room and world file formats |
| `docs/epic-levels.md` | `claude/pip-epic-levels.md` | The ten epic levels and the two-week Conch Cove plan |
| `docs/epic-image-prompts.md` | `claude/pip-epic-image-prompts.md` | The 66 image prompts (all made; pictures in `art/reference/epic/`). Generated by `tools/epic-image-prompts-gen.py` |
| `docs/epic-models-brief.md` | `claude/pip-epic-models-brief.md` | The 15 model groups for the model builder |
| `docs/epic-level-builder-brief.md` | `claude/pip-epic-level-builder-brief.md` | How the epic level builder works |
| `docs/sound-plan.md` | `claude/pip-sound-plan.md` | Pip's sounds, all approved |
| `reference/clover-hill-museum/README.md` | none | What to borrow from the museum's zones 3 and 4 |
| `docs/level-builder-notes.md` | `claude/pip-level-builder-notes.md` | This file |

## 7. Rules this side keeps

- Stay on `level-builder`, in `builder/`, `shared/`, `rooms/`, `audio/`, `reference/` and these docs.
- Never edit `src/` or `models/`.
- Never merge into `main` or `level-builder` from another branch without Christopher's OK.
- Prove every step with screenshots and simple numbers, in plain words, and keep phone screens uncluttered.
