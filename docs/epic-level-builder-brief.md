# Brief: building the epic levels (starting with Conch Cove)

**For:** a new Claude conversation in Christopher's "Game Rendering Tricks" project, the **epic level builder**. You build the ten hand-made epic levels for *Pip the Cartographer*, starting with **Conch Cove**. Christopher will be in this conversation watching you work, so show him the level as it grows.

**Who you're working for:** Christopher. He directs and makes the pictures; Claude writes all the code. He can't code, so:
- Explain everything in plain words.
- Prove every step with screenshots and simple numbers.
- Keep phone screens uncluttered.
- Ask him before a big change of direction.

**Who else is working:** two other Claude conversations, each with its own job and branch. The repo is how you share work.

| Conversation | Job | Branch |
|---|---|---|
| **Coordinator** (the conversation that wrote this brief) | Built the level builder; reviews what you push and keeps the three conversations in step | `level-builder` |
| **Model builder** | Builds every new 3D model the levels need, from Christopher's pictures | `epic-models`, made from `epic-art` |
| **You** | Build the levels | `epic-levels` (below) |

## 1. What "epic" means here

Rooms made with the grid level builder came out flat and dull. The answer is hand-made levels with:
- a composed postcard view
- a real climb, with cliffs 12 to 40 metres tall
- a landmark seen from far away that you can reach
- a machine or creature that changes the world
- layered density: big shapes, then props, then ground clutter
- secrets that reward looking

The cartographer hook runs through all ten. Three brass **survey pins** per level: plant the spyglass on one, the camera lifts into a wide view, and that part of Pip's parchment map inks itself in. With all three, the map's ink blot clears and an X marks the level's big secret.

**The bar for Conch Cove** is Christopher's picture `art/reference/concept/tropical_cove_concept.png`:
- sandy cliff path, palm trees and a hanging conch shell
- stepped grassy terraces with blocky sandstone faces
- a river winding to a turquoise lagoon, crossed by a stone arch bridge
- a watermill with a turning wheel and a smoking chimney
- a waterfall pouring through a rock arch in tall canyon walls

Hold every screenshot up against that picture.

## 2. Get set up

1. Clone `chriskizer91-ops/Pip-the-cartographer-`. Make your branch **`epic-levels` from `level-builder`**, then merge `main` into it, so you have both the level builder and every finished model:
   ```
   git checkout -b epic-levels origin/level-builder
   git merge origin/main          # the only clash should be README.md: keep both sides' sections
   ```
   - `main` has the real models: Pip v5, the six creatures, Bramble, the items, the findables, the trees and rocks, and the props.
   - `level-builder` has the builder, the shared runtime, the level plan, all 66 new pictures, and Pip's sound set in `audio/`.
   - Don't merge into `main` or `level-builder` yourself. Don't edit `src/` or `models/`: those belong to the model builder. Use them read-only.
2. **Read these first:**
   - `docs/epic-levels.md`: **the plan**.
     - "Seven facts from the code" near the top. Example: the camera never sees sky on flat ground.
     - **Level 2. Conch Cove**: postcard, layout, map sketch, secrets, puzzles, budget.
     - **Section 5**: the day-by-day two-week plan for Conch Cove.
     - It is in this project as `claude/pip-epic-levels.md` too (summary).
   - `shared/`, the game runtime the builder and the game share:
     - `room.js`: the room file and the 3D loader
     - `play.js`: camera, walking, jump, roll, attack, foes, pickups, hearts, spikes, cracked walls, chests, bounce mushrooms, signs, paths between rooms
     - `world.js`: rooms on a grid
     - `inkmap.js`: the parchment ink map
     - `pieces.js`: stand-in models
     - `room-format.md`: the file spec
   - `builder/`: the level builder, and its `build.py`. It reads the game's model code straight out of `src/app.js` at build time, so `src/` is never copied.
   - `art/reference/epic/` and `docs/screens/epic-art-overview.png`: all 66 of Christopher's new pictures. The texture tiles (T1–T18) are already 64×64. The codes are in `docs/epic-image-prompts.md`.
   - `docs/epic-models-brief.md`: which models are coming, their sizes, their moving parts, and the `userData.floor` decks Pip can stand on.
   - `reference/clover-hill-museum/`: Christopher's earlier Pip game, with notes in its `README.md` and screenshots in `docs/screens/museum-zone3.png` and `museum-zone4.png` (see section 4).
   - `docs/sound-plan.md` (also in this project as `claude/pip-sound-plan.md`): Pip's sounds and how to play them.
3. **The tools in this workspace:**
   - Get three.js for local tests with `npm pack three@0.170.0`. The game pages load it from jsDelivr.
   - Use headless Chrome (`/usr/bin/google-chrome`, swiftshader) for screenshots: phone size 412 × 915 with touch, laptop size 1280 × 720. Heavy scenes are slow there, so give screenshots a long timeout.
   - A web server left running in the background is stopped between turns. Start it inside the same command as each test.

## 3. The look and the limits

- **The look** is the game's own: a fixed-angle follow camera, low resolution (at least 360 rows, at least 240 columns on a tall phone screen) scaled up with sharp pixels, flat-shaded facets with pixel grain, painted backdrop layers, and dither-fade for anything between the camera and Pip. It is PS1 / Final Fantasy VII and IX, **not** a cartoon cel-shaded look.
- **Phone first:** the Pixel 7a, by touch, and the laptop by mouse.
- **Triangles:** 1,000,000 per room is a hard ceiling. Aim for 200,000 to 600,000 drawn at once, and keep draw calls low by merging and batching scenery. Show the live triangle count in Play, as the builder already does.
- **Camera zones** (a different fixed angle in chosen areas, FF7 style) are fine where they pay off, especially the postcard view.
- **Use the real models already on `main`** in place of the stand-ins in `shared/pieces.js`:
  - `makeTreasureChest`, `makeCrackedBoulder`, `makePedestal`, `makeSparkleRing`
  - `makeFence`, `makeSignpost`, `makeBounceMushroom`, `makeTorch`, `makeWindmill`
  - `makeFloraOak` / `Birch` / `Pine` / `MossyBoulder` / `SmallRock` / `FlowerBush`
  - the creatures and items

  `builder/build.py` lists which model functions it exports, so add the new ones there. Its two markers (`const V3 = THREE.Vector3` and `RENDERER + BACKDROP`) still match `main`'s `src/app.js`.
- **New models** (watermill, palms, conch post, Odo, Snapclaw, Shellback and so on) come from the model builder. Until they land, use simple faceted stand-ins at the right size. When a group is done, it's listed in `docs/models-epic.md` on the `epic-models` branch, so swap it in then.

## 4. What to borrow from the Clover Hill museum

Christopher doesn't like its animation style, and its zone 3 cartoon shading isn't Pip's look. But the way its zones 3 and 4 are **built** is exactly what Conch Cove needs. Re-create the ideas in Pip's PS1 look; don't copy its shaders as they are. Its code is r128 three.js, one big `index.html`, so search for the section names in its `README.md`.

- **Land shapes (zone 3):** flat-topped grassy shelves on sheer rock walls, sand spits and stepping stones. That's Conch Cove's terraces.
- **Water (zone 3):** white foam rings drawn from a map of how far each spot of water is from land, sliding wave lines, a winding creek into a sea. That's the river and the lagoon.
- **Ground life (zone 3):** flowers that spring up in Pip's footsteps, grass that parts as he runs, puffy smoke, wind lines. Use them sparingly; they make it feel alive.
- **Sculpted land (zone 4, `land4()`):** a height grid with the path and streams carved in through distance maps. Everything Pip stands on reads the same grid the picture is made from. That's "Day 2. Sculpted land".
- **Bulk scenery (zone 4):** instanced plants, rocks and trees with simpler versions at a distance and picture-impostors far away, and batches switched off when out of view (`CULL`, `seesBox`). Its 1.5 million triangles is too many for a Pip room, so use the method with a smaller budget. That's "Day 6. Green things".
- **Safe return (zone 4, `SAFE`):** step into deep water and Pip is put back on the last dry spot he stood on.
- **Sound (all zones):** Pip's sound set is ready in `audio/`. `audio/sounds.json` says which sound plays at which moment, and `docs/sound-plan.md` says how to play them. That plan copies the museum's sound player into a new `shared/sound.js` and adds **squashing** (landing on a foe) next to the sword. Fit sound in with the plan: start the player and the sea bed on Day 5 (water), the conch notes on Day 9, and the sword, squash and creature sounds on Day 12 (life). Conch Cove's sea bed is `amb/amb_seaside.mp3` and its lighthouse is `amb/spot_foghorn.mp3`. If `audio/` isn't on your branch yet, run `git merge origin/level-builder`; it only adds new files.

## 5. How to work, so Christopher can watch

Follow the two-week plan in `docs/epic-levels.md`, section 5, one stage at a time. At the end of **every stage**:

1. **Show it.**
   - Publish or update the level as a playable page Christopher can open on his phone. Publish it once, then republish to the same page so the link stays the same.
   - Post screenshots at phone and laptop size: the postcard view beside the concept picture at the same size, plus whatever the stage proves.
   - Give simple numbers: triangles drawn, draw calls, and frame rate if measurable.
2. **Save it.** Commit and push to `epic-levels`.
   - Put the level's code in `levels/conch-cove/`. Any change to the room format goes in `shared/room-format.md`.
   - Write a few plain lines in `levels/conch-cove/PROGRESS.md`: what was done, the numbers, what's next, and anything the plan got wrong. The coordinator reads this file to keep everyone in step.
3. **Stop and ask** if the stage shows the plan needs to change. **Day 3** (the grey-box postcard beside the concept picture) is the big check: if it doesn't already feel like the picture, fix the shapes before adding any detail.

Do the work yourself in this conversation, so Christopher sees it happen. Use a helper agent only for a big self-contained job that would flood the conversation, such as a long batch of screenshot tests. Run helpers on Opus 5.5 at high effort, and show what they did.

**Give back to the builder** (Day 14, and for every level after): a level isn't finished until at least three of its pieces are new tools or pieces in the grid level builder. For Conch Cove, those are the terrace tool, palm, conch post, sandstone block, river brush, waterfall, camera marker and survey pin.

## 6. After Conch Cove

The order in the plan: Windmill Rise, Mirrormere, Lantern Deep, Bramblewick, Amberfall, Galecrest, Meridian Vault, Starwatch Peak, The Blank Quarter. Check with Christopher before starting each one. Each level gets its own `levels/<name>/` folder and `PROGRESS.md`. They all join into one world through `shared/world.js`, three rooms wide, as the plan's world map shows.
