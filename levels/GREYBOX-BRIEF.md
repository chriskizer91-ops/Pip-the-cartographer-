# Brief: grey-box two levels, then detail them (Windmill Rise and Mirrormere)

**For:** a new Claude conversation in Christopher's "Game Rendering Tricks" project, the **second level
builder**. You build two levels of *Pip the Cartographer*: first in grey blocks, then with detail.
Christopher will be watching, so show each level as it grows. Project copy: `claude/pip-greybox-level-brief.md`.
Written Dec 1, 2026 by the epic level builder (the conversation that built Conch Cove).

## 1. Who you're working for

**Christopher.** He directs and makes every picture; Claude writes all the code. He can't code, so:
- Explain in plain words. Prove every step with **screenshots and simple numbers**.
- Keep phone screens **uncluttered**.
- Ask before a big change of direction. When he has said what he wants, just do it.
- Any helper agent that builds a 3D model: **Opus 5.5 at high or extra-high effort**. Sculpt a highly
  detailed model (a million triangles or more), bake it onto a simple game model, and paint it from his
  existing pictures. Mostly you won't need this: grey boxes stand in until the model builder's models
  arrive.

## 2. Your two levels

| Your level | Plan section (`docs/epic-levels.md`) | Size | Grid |
|---|---|---|---|
| **Level 2: Windmill Rise** | "Level 1. Windmill Rise" (home, meadow hill, morning) | **3 times** Conch Cove Level 0's area | about 168 × 220 m (36,960 m²) |
| **Level 3: Mirrormere** | "Level 3. Mirrormere" (still lake, raft, reflections) | **5 times** Level 0's area | about 248 × 252 m (62,500 m²) |

**Why those sizes.** Conch Cove (Level 0, the demo) is 96 × 128 m. Christopher wants the real levels much bigger,
"a few minutes of running" each: the first finished levels are two at 3 times and two at 5 times. Level 1,
Conch Cove Extended, is the first 5 times level.

**What to keep from the plan.** Read both level sections in full: postcard, layout, map sketch, landmarks,
set pieces, secrets, puzzles, what Pip maps, creatures, assets. The plan's map sketches were drawn for small
rooms. **Scale them up to your size and add room to explore** (side valleys, high ledges, loops, a second
way round), the way Conch Cove Extended added the highlands, the jungle shelf and the high plank bridge.

**The plan's numbering is old.** Use the level numbers above. The plan's "seven facts" assume a fixed
camera that always looks north; that is gone (see section 4).

## 3. Get set up

1. Clone `chriskizer91-ops/Pip-the-cartographer-`. Make your branch **`levels-2` from `epic-levels`**:
   ```
   git checkout -b levels-2 origin/epic-levels
   git push -u origin levels-2
   ```
2. **Your folders:** `levels/windmill-rise/` and `levels/mirrormere/`. Each has a `level.js`, an `index.html`
   (built), a `PROGRESS.md` and a `screens/` folder. If you need pieces only your levels use, put them in
   `levels/meadow-kit.js` or `levels/wetland-kit.js`; `levels/build.py` picks up every `*-kit.js` by itself.
3. **Don't edit:**
   - `src/`, `models/`: the model builder's.
   - `shared/`, `levels/cove-kit.js`, `levels/build.py`, `levels/page.js`, `levels/shell.html`,
     `levels/tests/`: the epic level builder's.
   - `builder/`: the coordinator's.
   If you need a change there, write it under **"Asks for the epic level builder"** in your `PROGRESS.md`,
   tell Christopher, and work round it in your level folder meanwhile.
4. **Stay in step.** Run `git merge origin/epic-levels` now and then (always before starting detail) to
   get the latest shared code and the detail pieces. Never push to `epic-levels`, `level-builder` or `main`.
5. **Read first:**
   - `levels/conch-cove-1/level.js`: **your template**. A whole 5x level is about 170 lines of plan on top
     of the shared land.
   - `shared/land.js`: the land system (the steps a level takes are at the top).
   - `levels/conch-cove/PROGRESS.md` and `levels/conch-cove-1/PROGRESS.md`: what was decided and why.
   - `levels/DETAIL.md`: the detail notes (section 6).
   - `docs/epic-levels.md`: your two level sections.
   - `docs/epic-models-brief.md`: which models are coming.
   - The pictures: `art/reference/epic/` and `docs/screens/epic-art-overview.png`.

## 4. What Pip can do (it's all in `shared/play.js`; design the land round it)

| Move | Numbers |
|---|---|
| Walk / run | 3.6 / 8.2 m/s. Phone: joystick bottom left, lean = walk, push = run. Laptop: WASD, tap a direction twice and hold = run (Shift runs too) |
| Jump | 2.75 m high (Pip's own height). Running jump 6.7 m long |
| Double jump | 5.5 m high in all. Running double jump 11.5 m long |
| Climb | One jump gets onto **2.85 m** at most, two jumps onto **5.6 m**. So **a cliff that must stop Pip is 8 m or more** (6 m is the bare minimum). A 4 m face can be double-jumped |
| Dash | 18 m/s for 0.22 s (about 4 m), on the ground or once in the air (level). Button "Dash", or L |
| Dash attack | Attack twice quickly, or Attack during a dash. Hits everything it passes, as two hits |
| Roll, attack, chains | Roll out of a run keeps speed. Jump out of a roll. Attack while running is a lunge. After a hit, roll or run away at once |
| Safe return | Landing in water, on a trap square, or falling 30 m pops Pip back to his last safe spot (no heart lost). Water is a wall on foot but can be jumped over |
| Camera | Free: drag to turn and tilt, pinch or wheel to zoom from 5 to 90 m. There is no fixed view and no minimap |

Design for this: **gates are 8 m+ cliffs or water wider than 15.5 m** (a running double jump plus a dash).
Jump puzzles use gaps under 6 m (one jump) or under 11 m (double). Terraces of 4 m are fine: walkers take
the ramps, good jumpers take shortcuts.

## 5. Grey-box rules (proved on Conch Cove)

- **Land climbs away from the start** where it can, so the player looks up at faces and landmarks.
- **No dead ends.** Every square Pip can land on must lead back to the start, by walking, jumping
  1 m steps (the check uses one jump) or riding a lift. `LAND.traps` finds every square that can't; they show red on
  the trap map. Fix big patches with ramps or by raising pits to the terrace beside them; single squares
  can stay (Pip pops back from them). Places that must stay cut off on purpose (a secret reached by a ferry)
  are fine if the PROGRESS says so.
- **Ramps** climb at most 0.45 m per metre (`LAND.ramps`). Put ramp lines on half-metres (x.5) so they
  are 3 squares wide.
- **A route** (`ROUTE` in level.js) from the start to the level's far goal. `walk.py` walks it with the
  game's own code and must finish with no STUCK. Report its time.
- **Grey boxes** for every building, bridge, machine and landmark, at the right size, in their colour family.
  Use `LAND.boxTo` / `LAND.quadTo` merged into one mesh (see `COVEKIT`).
- **Mechanics** the plan needs that don't exist yet (the windmill sail ride, the raft, the bell's mirror
  flip, wading) can be simple stand-ins in your level's `update(dt, W)` for now. Lifts already exist (`LAND.lift`).
  If one should be shared, put it in "Asks".

## 6. Then detail

When a grey-box is played and Christopher is happy, **merge `origin/epic-levels`** and follow
`levels/DETAIL.md`. It lists every detail piece (block cliffs, clutter, water, plants, real models,
textures), whether it's done, and how a level uses it. The epic level builder is building those pieces on
Conch Cove right now and keeps that file up to date, so they should be ready by the time you need them.
Use the shared pieces; don't build your own copy of something that exists.

## 7. How to work, so Christopher can watch

**Tests** (one command each: builds your level, serves it, runs the test):
```
levels/tests/run.sh windmill-rise traps.py          # trap squares and the biggest patches
levels/tests/run.sh windmill-rise trapmap.py        # the trap map picture
levels/tests/run.sh windmill-rise walk.py           # walks ROUTE, prints the time
levels/tests/run.sh windmill-rise shots.py a:phone:at=X,Z b:laptop:top c:concept:postcard
levels/tests/run.sh windmill-rise zoomout.py index.html "X,Z" .25 zoom.png
```
- Pictures go to `/tmp/pip-level/shots`.
- Headless Chrome uses software graphics, so it's slow; give long timeouts.
- A web server left running is stopped between turns (`run.sh` starts its own).
- Get three.js with `npm pack three@0.170.0` (`run.sh` does it).

**At the end of every stage:**
1. **Show it.**
   - Build the page with the CDN three.js:
     `python3 levels/build.py windmill-rise https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.js levels/windmill-rise/index.html`
   - Publish it as a page Christopher opens on his phone. Publish once, then republish to the same page so the link stays.
   - Post phone screenshots (412 × 915) and laptop ones (1280 × 720), the trap map, and a zoomed-out view.
2. **Give numbers:** size and how many times Level 0 it is, route time, trap squares, triangles drawn,
   draw calls, frame rate.
3. **Save it.** Commit and push to `levels-2`, and write a few plain lines in the level's `PROGRESS.md`:
   what was done, the numbers, what's next, anything the plan got wrong, and any "Asks".
4. **Stop and ask** if the grey-box shows the plan needs to change.

**Order:** Windmill Rise grey-box → Christopher plays it → Mirrormere grey-box → he plays it → detail on
both, following `levels/DETAIL.md`. Joining the levels into one world (`shared/world.js`) comes later; leave
an exit on each edge the plan's world map says it joins.

Do the work yourself in the conversation so Christopher sees it. Use a helper agent only for a big
self-contained job, and show what it did.
