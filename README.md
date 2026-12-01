# Pip the Cartographer

A phone game in the style of PlayStation 1 JRPGs like Final Fantasy VII and IX. You play Pip, a fox with a scarf, a satchel and the Clover Blade, exploring big nature rooms that connect in a branching map. It's also a developer game: building the levels yourself is meant to be part of playing it.

All the pictures are Christopher's, made in his own image-generation sessions. All the code is written by Claude.

## Where things stand (Nov 30, 2026)

The **model viewer** (`viewer/index.html`) is the first piece. It shows the game's look and lets you test it:

| Tab | What it is | Triangles |
|---|---|---|
| Pip | The main character. Sculpted at 2.16 million triangles to fit the turnarounds, painted from the reference art, and baked onto the game model. 8 expressions cut from the expression sheet, 7 moves (idle, run, attack, roll, jump, hurt, victory), holding the Clover Blade. Outline overlap with the turnaround is 0.82–0.92 across five angles. | 4,874 (incl. sword) |
| Clover Blade | Pip's sword | 400 |
| Thornbug | The first enemy, a spiked shell beetle with six walking legs | 680 |
| Oak / Pine | Trees | 676 / 84 |
| Clover Hill | A test room. Tap to walk, then use Attack or Roll. The camera angle is fixed and follows Pip, trees in the way dither out, and the Thornbug never fades. Three hits knock it out. | about 8,000 on screen |

How it gets its look:
- It renders at low resolution (360p by default) and scales up with sharp pixels.
- Facets are flat-shaded, with pixel grain.
- Backgrounds are painted sky, mountain and hill layers.
- Ground textures are shrunk to 64px.

## The plan so far

- **Phone:** Pixel 7a. Each room has a hard ceiling of 1 million triangles.
- **Characters:** rigid segmented parts, like FF7's field models. Pip can use up to 5,000 triangles. Mobs are 500–2,000.
- **Camera:** a fixed angle that follows the player. Anything between the camera and Pip, or the foe being fought, fades out. The foe you're fighting never fades.
- **Combat:** live, with utility AI driving foes and NPCs.
- **World:** 10–20 large nature rooms connected in a branching graph, saved as room files.
- **Level builder:** a mode inside the game. You draw ground and shapes on a grid, place trees, foes and findable items, then play the room as Pip. It uses the same room files, models and camera as the game.

## Folders

| Folder | What it holds |
|---|---|
| `builder/` | The level builder (branch `level-builder`): `index.html` is the built page; `editor.js` and `shell.html` are its source; `build.py` puts it together |
| `shared/` | Code the builder and the game share: `room.js` (the room file format and the loader that builds a 3D room from it), `play.js` (the follow camera, tree fade, walking and Thornbug patrols), `world.js` (the world file: rooms on a grid, joined by facing paths), `inkmap.js` (the room and world drawn as an inked parchment map), `pieces.js` (stand-in models for chests, coins, the findables, spike traps, fences, signposts, bounce mushrooms, torches and the windmill, until the model conversation makes the real ones), `room-format.md` (the room file spec), `room-art.json` (the world art shrunk to game size) |
| `rooms/` | Room files (`.room.json`) |
| `audio/` | Pip's sound set (branch `level-builder`): `sounds.json` says which sound plays when; `index.html` is the listening page. All 40 approved by Christopher on Dec 1, 2026. Plan: `docs/sound-plan.md` |
| `reference/clover-hill-museum/` | A read-only copy of Christopher's earlier Clover Hill museum game, with notes on what to borrow |
| `viewer/` | The built viewer: one self-contained page (three.js r170 from jsDelivr, textures inlined) |
| `src/` | The viewer's source: `app.js` (all the models, materials, animation and test room), `shell.html` (the page around it), `tex.json` (the textures as inlined images), `build.py` (puts the three together) |
| `tools/` | Chrome screenshot scripts Claude uses to check the work against the reference art; `tools/pip-bake/` is the Pip sculpt, paint and bake pipeline (`run_all.sh` reruns it) |
| `docs/` | `image-prompts.md` (every image prompt for the game) and `screens/` (comparison pictures) |
| `art/reference/` | The Pip concept art and the reference sheets: turnarounds, head turnarounds, expressions, pose sheets, gear, sword and swatches |
| `art/clover-hill-packs/` | The seven original Clover Hill sprite and texture packs |

## Building the viewer

```
cd src
python3 build.py https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.js ../viewer/index.html
```

For local testing, use a downloaded copy of `three.module.js` in place of the URL, and serve the folder with `python3 -m http.server 8765`.

## Building the level builder

```
python3 tools/room-art.py        # only when the world art in art/reference/world changes
cd builder
python3 build.py https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.js index.html
```

The builder doesn't keep its own copy of the models. `build.py` reads the model code straight out of `src/app.js` (from the top down to the RENDERER + BACKDROP section), so rebuilding picks up whatever Pip, the Thornbug and the trees look like now. Play saves the room file, reads it back through `shared/room.js` and drops Pip in. What you play is exactly what's in the file.

Tests: `builder/tests/run.sh test_dungeon.py test_world.py test_land.py` builds a test copy, plays it in headless Chrome and prints the numbers. The map side's full notes, open items and decisions are in `docs/level-builder-notes.md`.

## Notes for future Claude sessions

- **3D models follow Christopher's rule:** sculpt a highly detailed model (a million triangles or more), bake it onto a simpler game model, and paint it from images that already exist.
- **Prior art:** his other Clover Hill build (repo `Clover-hill-Historical-center-`) has an earlier faceted Pip, a sculpted and baked Pip, and the scripts that made them (`tools/pip/p4`).
- **Explaining the work:** use plain words, and prove every step with screenshots and simple numbers. Keep phone screens uncluttered.
- **Art style for new images:** see `docs/image-prompts.md`. Every prompt ends with the faceted style block.
