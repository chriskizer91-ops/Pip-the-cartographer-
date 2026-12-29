# Pip the Cartographer

A phone game in the style of PlayStation 1 JRPGs like Final Fantasy VII and IX. You play Pip, a fox with a scarf, a satchel and the Clover Blade, exploring big nature rooms that connect in a branching map. It's also a developer game: building the levels yourself is meant to be part of playing it.

All the pictures are Christopher's, made in his own image-generation sessions. All the code is written by Claude.

## Where things stand (Dec 28, 2026): the once-over

**The game**: https://claude.ai/artifact/DbQ7bQ2EmfaKvSKHXnGExG (private to Christopher). Six levels, the title, the Atlas, the map table.
Build it with `python3 game/build.py` (into `game/dist/`); `--sheets` also redraws the Atlas maps.
**One file to keep or send:** `python3 game/onefile.py` after the build packs everything, fonts and three.js included, into
`game/dist/pip-the-cartographer.html` (21 MB, no internet needed).

Christopher asked for the game to look better ("a faceted like low poly aesthetic but elevating the visual detail") and for a
solid once-over of the gameplay. The rules everyone worked to, and what each shared file does, are in `docs/overhaul.md`.

| Part | What is new | Files |
|---|---|---|
| Look | Sun and real shadows, his full-size painted skies and mountains, faceted land with flowing paths and cut stone, living grass, clear water. Retro pixels are still there under Options, Picture. | `shared/look.js`, `land.js`, `grass.js`, `life.js`, `tools/look/` |
| Pip | The touch-ups he approved on Dec 6, new movement, a three-hit combo | `src/app.js`, `shared/pipmotion.js` |
| Fighting | Foes that think, items that do things, effects | `shared/combat.js`, `fx.js` |
| Screen | Buttons, talking, goals, Bramble's shop, coins that last | `shared/hud.js`, `goals.js`, `shop.js` |
| New faces | Callisto the hare (a race) and Europa the fox (scarf dyes). No witches, by his word. | `shared/cast.js`, `tools/cast/` |
| Sky dash | Jump, then keep tapping Dash: he flies level. Sky stones hold treasure only a glide reaches. | `shared/play.js`, `glide.js` |
| Drawing | Patches of bare paper in every level. On the map board's sheet the shape decides: a line over water or a gap is a plank bridge, a line up a cliff a ladder, a circle a bounce mushroom. Where each is: the `DRAW.patch` line in each level's `level.js`. | `shared/draw.js`, `climb.js` |
| Sky races | A sport for the dash glide: a windsock post on a high ledge, a trail of big rings, a clock, one to three stars. One course each in Windmill Rise, Conch Cove 1, Mirrormere, Amberfall and Lantern Deep. | `shared/skyrace.js` |
| Camera | Feels its way round walls and trees | `shared/view.js` |

**His decisions, Dec 28:** Old Rootback keeps his kind face. He chose "draw it on the map, and it becomes real" as the next idea; Windmill Rise's lake is the first place for it. Use the fantasy resources and the animal characters, never the witches. The new Attack stays as it is.

**Dec 29:** asked to choose between more things to draw and sky races, he chose both.
The dash glide (an old glitch) is a real move, on the Dash button. Pip may stay on ledges he can only reach by gliding, with treasure there.

**Not done:** nothing has been measured on a real Pixel 7a. The Ember Acorn and Star Compass work but nobody can find them yet (his plan puts
them in levels not built). Lantern Deep is still being built (no fight with Grandcap, no Digby).

**Climbing:** walk into a ladder to take hold, stick up and down, Jump lets go; he steps off by himself at both ends and walks on the way he was going while the thumb stays put (`shared/climb.js`).

**Tests:** `tools/tests/` (each file says how to run it) and `levels/tests/`.

## The models (Dec 1, 2026)

The **model viewer** (`viewer/index.html`) is the first piece. It shows the game's look and lets you test it. As of Dec 1 it holds every finished model: the Clover Hill set, epic batch 1 for Conch Cove (35 models in four tabs) and batch 2 for Windmill Rise and Mirrormere (Homestead 9, Lake 12, and the 22 m windmill with boards Pip rides). 86 models in all. Every tab and every one-shot was clicked through in headless Chrome with no script errors; pictures of each epic tab are in `docs/screens/viewer_epic_<group>.png`. It is published at the same link as before.

| Tab | What it is | Triangles |
|---|---|---|
| Pip | The main character. Sculpted at 2.16 million triangles to fit the turnarounds, painted from the reference art, and baked onto the game model. 8 expressions cut from the expression sheet, 7 moves (idle, run, attack, roll, jump, hurt, victory), holding the Clover Blade. Outline overlap with the turnaround is 0.82–0.92 across five angles. | 4,874 (incl. sword) |
| Thornbug | Melee enemy. Sculpted at 2.1M triangles from its turnaround, painted from the art and baked. Walk (tripod gait), lunge, hurt, hit flash. | 1,394 |
| Puffcap | Ranged spore lobber. Sculpted at 1.76M triangles, painted and baked. Waddle, lob a spore, hurt. | 1,280 |
| Glimmerwing | Alerter. Sculpted at 1.84M triangles, painted and baked. Hover, flee, eye-spot flash, hurt; in Clover Hill it flashes and flees when Pip gets close. | 1,254 |
| Bramblehog | Charger. Sculpted at 2.4M triangles, painted and baked (standing body plus a rolling ball). Trot, telegraph, curl, roll, uncurl, hurt; in Clover Hill it charges Pip. | 1,425 |
| Mosslug | Slow tank. Sculpted at 1.64M triangles, painted and baked; 38 flowers placed once from the art. Crawl, guard (hides in its shell), unguard, hurt; in Clover Hill it crawls toward Pip and hides when he's close. | 1,900 |
| Old Rootback | Mini-boss, about 3× Pip's height. Sculpted at 2M triangles from the two-view sheet, painted and baked; tree, boulders, mushrooms and acorns are real parts. Heavy walk, stomp (screen shake), retreat, emerge, hurt. | 4,908 |
| Bramble | Shopkeeper NPC. Sculpted at 2.24M triangles, painted and baked; pots, scrolls, jar, herbs and a glowing, swinging lantern are real parts. Idle, waddle, wave, talk, nod; in Clover Hill he turns to Pip and waves. | 4,950 |
| Items tab | Clover Blade (592, now in Pip's hand, glint), Star Compass (574, lid opens, needle turns), Ember Acorn (436, glowing cracks, throw with flame trail), Gale Feather (614 with ribbons, gust), Glowcap Lantern (718, glow, reveal), Thistle Shield (713, block). Each sculpted at over 1M triangles per pair, painted from the sheets and baked. | 436–718 each |
| Findables tab | Treasure Chest (440, lid opens with a light burst), Mossy Pedestal (342, floats an item), Sparkle Ring (182, collect burst), Cracked Boulder (466, breaks into 5 chunks to reveal a secret). In Clover Hill: swing to open the chest or break the boulder (hides the Star Compass); walk to the pedestal to take the Ember Acorn. | 182–466 each |
| Trees & rocks tab | Oak (892), Birch (772), Pine (176), Mossy Boulder (215), Small Rock (99), Flower Bush (559). Sculpted from the environment kit, painted and baked, one mesh each with a gentle canopy sway. They replace the old hand-made trees in Clover Hill (52 planted). | 99–892 each |
| Props tab | Fence (204, sections share end posts), Signpost (180), Bounce Mushroom (512, bounce), Torch (556, flickering fire), Windmill (2,588, 22 m tall since the Windmill Rise upgrade: turning sails, glowing windows, four always-level boards Pip can ride and a balcony on the timber band). In Clover Hill: a windmill, a fence row, a signpost, two torches and a mushroom Pip bounces on. | 180–1,780 each |
| Cove folk tab (epic, Conch Cove) | Odo the otter miller (2,428: idle, walk, wave, talk, nod, waves a flag), Snapclaw the sandstone hermit crab (1,150: tucks into a plain sandstone block, pops out, scuttles sideways, pinches), Shellback the ferry turtle (2,097: swims, dives and surfaces; Pip rides its round deck). Each sculpted at 1.9–2.4M triangles from the C1–C3 sheets, painted from the art and baked. | 1,150–2,428 each |
| Cove works tab (epic) | Watermill (2,496: turning wheel, door, glowing windows, ridge balcony floor), conch post (295), stone arch footbridge (753), jetty (268), sluice gate (523), flume section (364, tiles end to end), bucket lift (523), sandstone block stack (294), stepping block (54), giant clam (566, lid opens). 17,243,973 dense triangles in all, from H1 and K2. | 54–2,496 each |
| Palms tab (epic) | Coconut palm (324), leaning palm (366, walkable trunk), young palm (166), banana (258), fern (120), hibiscus bush (298), hibiscus flower (60), beach grass (34), coconut pile (78), seashells (80), driftwood (117). All sway in the wind; from K1. | 34–366 each |
| Survey kit tab (epic) | Survey pin (343), tripod with turning spyglass (395), torn map corner (60, glowing seal), rolled map (96), ink bottle (152), ink blot (58), map board (246), and the key items Surveyor's Spyglass (496, extends), Conch Horn (498, blow), Wind Lens (350, glowing curls), Inkwell Quill (298, glowing nib). From K0 and I1. | 58–498 each |
| Homestead tab (epic, Windmill Rise) | Pip's map cottage (2,885: door opens, map table seen through the glowing window), scarecrow (325, arm aims), stone well (431, hollow shaft, crank), laundry line (212), turnip patch (146), haystack (199), wheelbarrow (234), drawbridge (727, deck lowers, chains follow), Aunt Vellum the owl (2,376: idle, walk, talk, nod, hands over a scroll). From H2, K3 and C4. | 146–2,885 each |
| Lake tab (epic, Mirrormere) | The Sunken Belfry in two states (whole 2,466 with a swinging bell, sunk 1,480), willow (845), cattails (100), lily pad (40, floor), mooring post (117), log raft (260, floor), bell buoy (259, bobs and rings), heron statue (390), frog stone (289), boardwalk (192, tiles), Pondskater (881: glides, bumps), Fennimore the frog (1,959: casts and reels). From H3, K4, C5 and C6. | 40–2,466 each |
| Clover Hill | A test room with every creature, item, findable and prop in it (about 25,000 triangles on screen, 2.5% of the room ceiling). Tap to walk, then use Attack or Roll. The camera angle is fixed and follows Pip, trees in the way dither out, and the Thornbug never fades. Three hits knock it out. | about 8,000 on screen |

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
| `models/` | Epic-level groups (`covefolk`, `coveworks`, `palms`, `survey`, `homestead`, `mere`) have one folder per model (its task card, scripts and proof pictures) and are packed by `tools/epic/pack.py` (see `tools/epic/BRIEF_EPIC.md` and `docs/models-epic.md`). One folder per creature: its code, texture data, comparison pictures and the scripts that built it. `tools/integrate.py` adds every finished creature and item group to the viewer (`tools/flora_scene.py` plants the new trees in Clover Hill); `tools/BRIEF.md` is the brief each model helper follows. |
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

- **New coordinator? Start with `docs/COORDINATOR_HANDOFF.md`.** It covers every conversation, branch, page, plan, open decision (including the camera no longer being fixed) and the road to a finished game.

- **3D models follow Christopher's rule:** sculpt a highly detailed model (a million triangles or more), bake it onto a simpler game model, and paint it from images that already exist.
- **Prior art:** his other Clover Hill build (repo `Clover-hill-Historical-center-`) has an earlier faceted Pip, a sculpted and baked Pip, and the scripts that made them (`tools/pip/p4`).
- **Explaining the work:** use plain words, and prove every step with screenshots and simple numbers. Keep phone screens uncluttered.
- **Art style for new images:** see `docs/image-prompts.md`. Every prompt ends with the faceted style block.
