# Pip the Cartographer: handoff for the next game coordinator

Written Dec 1, 2026 by the conversation that built the models and the first viewer, which has been the game's overall coordinator. Everything below was checked against the repo on that date. Where something may have moved since, it says so.

---

## 1. The job in one paragraph

**Pip the Cartographer** is a phone game (Christopher's Pixel 7a first, his laptop second). It plays like a PS1 JRPG, Final Fantasy VII and IX. You play **Pip**, a faceted low-poly fox cartographer with a teal scarf, a satchel and the Clover Blade.

The game is planned to be:
- **Ten hand-made "epic" levels**, joined into one world map.
- **A level builder** built into the game, so players can make and add their own levels. It is a "developer game": building levels is part of playing.

The **cartographer hook** runs through all ten levels:
- Each level has three brass **survey pins** on high points.
- Planting the spyglass on a pin inks that part of Pip's parchment map.
- Finding all three clears an ink blot on the map and reveals the level's big secret.

**The coordinator's job:** keep the other conversations in step, review and merge their work, keep the README and this file true, and be the one place where the whole game makes sense.

## 2. Who you're working for

**Christopher.** He directs and makes every picture, using his own image generation. Claude writes all the code. He is a handyman contractor (decks and fences), and he can't code.

**How he wants to work** (from his standing preferences):
- Plain words. Prove every step with **screenshots and simple numbers**, such as triangles, outline match and frame rate.
- Keep phone screens **uncluttered**: few, big buttons, with tools tucked into pickers and menus.
- **3D models:** helper agents run on **Opus 5.5 at high or extra-high effort**. Sculpt a highly detailed model (a million triangles or more), bake it onto a simple game model, and paint it **from images that already exist**. Don't invent textures where his art shows the surface.
- He sends pictures in chunks of about 10. Save every one to the repo with a descriptive name, and tell him which picture you'd use when two versions disagree.
- Ask before a big change of direction. When he has said what he wants, just do it.
- He likes seeing work happen in the conversation, with comparison images next to his art.

## 3. Conversations working right now

| Conversation | Job | Branch | Writes to |
|---|---|---|---|
| **This one, being handed over** | Built the models and the viewer; overall coordinator | `main` | `src/`, `models/`, `tools/`, `viewer/`, `docs/`, `art/reference/` |
| **Map builder / level-builder coordinator** | Built the grid level builder and the shared game runtime. Wrote the epic-level plan, the image prompts, both epic briefs and the sound plan. Now coordinates the epic level builder. | `level-builder` | `builder/`, `shared/`, `rooms/`, `audio/`, `reference/`, `docs/epic-*`, `docs/sound-plan.md` |
| **Epic level builder** | Builds the ten epic levels, starting with Conch Cove | `epic-levels` (made from `level-builder`, with `main` merged in) | `levels/<name>/`, each with a `PROGRESS.md` |
| **Epic model builder** | Builds every new model the levels need (15 groups in 5 batches) | `epic-models`, to be made from `epic-art` | its own `models/<group>/` folders, plus `docs/models-epic.md` |

- **The `epic-models` branch didn't exist on the remote yet** on Dec 1 (nothing pushed). Check for it.
- **Christopher has asked for more models than the epic brief lists**, and is running more level builds at once. Ask him, or the other conversations, for the current list before assuming the briefs are complete.

**The plan documents** live both in this project and in the repo:

| Project doc | Repo copy | What it is |
|---|---|---|
| `claude/pip-epic-levels.md` | `docs/epic-levels.md` on `level-builder` (the full 15,000-word plan) | The ten levels, the hook, build order, mechanics |
| `claude/pip-epic-level-builder-brief.md` | `docs/epic-level-builder-brief.md` on `level-builder` | How the level conversation works |
| `claude/pip-epic-models-brief.md` | `docs/epic-models-brief.md` on `epic-art` and `level-builder` | The 15 model groups, sizes, budgets, moving parts |
| `claude/pip-epic-image-prompts.md` | `docs/epic-image-prompts.md` on `epic-art` and `level-builder` | The 66 prompts (all made, in `art/reference/epic/`) |
| `claude/pip-sound-plan.md` | `docs/sound-plan.md` on `level-builder` | Pip's sound set and how to play it |
| `claude/clover-hill-asset-prompts.md` | `docs/image-prompts.md` on `main` | The original prompts for Pip, the creatures, items and props |

## 4. Big change you must push through: the camera is no longer fixed

**Christopher has said the camera is no longer fixed.** Almost every document and the shared code still assume a fixed-angle follow camera.

Where the fixed camera is still assumed:
- **The epic-levels plan.** Its "facts from the code" say the camera sits 7.5 up and 11 back, looking down about 31° with a 40° lens, and **always looks north**. Postcard views, which way terrace faces should point, fog distances (26 to 60 m), the vista and reverse camera zones, and the "seen through fog" landmarks were all designed around that.
- **Day 1 of Conch Cove.** It found that every terrace faced away from the camera. That finding only matters with a fixed north-looking camera.
- **`shared/play.js`.** It has the follow camera and the tree dither-fade, which decides what fades by drawing a line from the camera to Pip.
- **The model viewer's Clover Hill test room** (`src/app.js`, `CAM_OFF`). It uses the same fixed offset.
- **The README, both briefs and `tools/BRIEF*.md`.** They all describe a "fixed follow camera".

What to do:
1. **Find out exactly what Christopher means** before rebuilding anything. The options are:
   - a free orbit he controls with a drag or a second stick
   - a camera that turns to stay behind Pip
   - a free camera, but with fixed shots kept in chosen zones

   Camera zones such as the postcard, the arch reversal and the cart ride may still be wanted as moments.
2. **Put the change in one place:** `shared/play.js`. Make the epic level builder and the map builder use it, rather than each inventing their own.
3. **Keep the fade working.** The dither fade already takes the camera and Pip positions, so it still works with a moving camera, as long as it's checked every frame for the current camera.
4. **Fix the one rule the fade must keep:** never fade the foe being fought, even if it's bigger than Pip.
5. **Recheck what the fixed camera hid:**
   - **Backs of models.** Several models have painted-in backs copied from the front (listed in section 8). They will now be seen.
   - **Sky.** With a free camera the sky shows on flat ground, so the painted sky and backdrop layers matter more.
   - **Fog and draw distance.** These were sized for one view direction. A free camera can look the long way down a room.
   - **Phone controls.** One thumb walks; the camera needs a second control that doesn't crowd the screen.
6. **Update the plan, both briefs, the README and the room-format notes** once it's decided.

## 5. The repo: chriskizer91-ops/Pip-the-cartographer-

### Branches (Dec 1)

| Branch | What's on it | Latest |
|---|---|---|
| `main` | Every finished model, the model viewer, the bake pipelines, the item briefs, the reference art, the original image prompts | Props group (`71883d4`) |
| `level-builder` | Grid level builder, shared runtime, room files, sound set, Clover Hill museum reference, epic plan and briefs, all 66 epic pictures | Sound set (`a79fd11`). **It does not have `main`'s latest models merged in** (its README still shows the Nov 30 table) |
| `epic-art` | `main` plus the 66 epic pictures and the model brief | `62dcbb2` |
| `epic-levels` | `level-builder` with `main` merged in, plus `levels/conch-cove/` | Conch Cove Day 1 grey-box (`ab86204`) |
| `epic-models` | Not on the remote yet | |

**Merge rules everyone was given:**
- Each conversation stays on its own branch and folders.
- Nobody merges into `main` or `level-builder` without asking Christopher.
- The model folders (`src/`, `models/`) are read-only to the level conversations. `builder/`, `shared/` and `rooms/` are read-only to the model conversations.
- The repo is how the conversations share work. `PROGRESS.md` files and `docs/models-epic.md` are how they report.

### What's where on `main`

| Path | Contents |
|---|---|
| `viewer/index.html` | The built model viewer, one self-contained page of about 5.8 MB |
| `src/app.js`, `src/tex.json`, `src/shell.html`, `src/build.py` | The viewer's source: every model, material, animation and the Clover Hill test room; textures as inlined data; the page shell; the builder script |
| `models/<name>/` | One folder per creature or group: its `.js`, `.tex.json`, `*_cmp.png` (model next to art), `*_moves.png`, and `tools/` with the exact scripts that built it (`run_all.sh` reruns) |
| `tools/pip-bake/` | Pip's sculpt, paint and bake pipeline |
| `tools/BRIEF.md`, `tools/BRIEF_PROPS.md` | The two instruction sheets every model helper followed: creatures, and items and props (one-view sheets, glow masks, marks placed once) |
| `tools/integrate.py`, `tools/flora_scene.py` | How finished groups were added to the viewer. **These won't run as they are**: they read `app_pip_v5.js` and paths under `/home/claude/work/` from the old workspace. Everything they did is already in `src/app.js`. |
| `tools/shot*.py`, `cmp*.py` | Headless-Chrome screenshot and comparison scripts |
| `art/reference/` | `concept/` (Pip concept, profile, the tropical cove concept), `pip-sheets/` (turnarounds, heads, expressions, poses, gear, sword, swatches), `creatures/`, `npcs/`, `items/`, `effects/`, `world/` (skies, far mountains and near hills for 5 room types, 7 ground tiles, 2 environment kits) |
| `art/clover-hill-packs/` | The seven original painted Clover Hill packs (now only colour reference) |
| `docs/screens/` | Comparison and scene screenshots |
| `docs/image-prompts.md` | The original prompts and style block |

### Published pages

All of these are owned by Christopher's account and private until he shares them.

| Page | Link |
|---|---|
| Model viewer ("Clover Hill model test"; every model in tabs, plus the Clover Hill test room) | https://claude.ai/artifact/LvoMoDsppygDvbytFYjgEX |
| Level builder | https://claude.ai/artifact/QGMiDnHWTTi21BXckDvyLb |
| Conch Cove (republished in place each day) | https://claude.ai/artifact/KcaaJv2sUHffpmJaaYXKnY |
| Pip's Sound Legend | https://claude.ai/artifact/Vdk5PFwu5TehJ4YaqxVEyq |

Related repo: `chriskizer91-ops/Clover-hill-Historical-center-` is Christopher's earlier Clover Hill "museum" game. It is **read-only source material**. It has an older faceted Pip and a sculpted Pip with their scripts (`tools/pip/p4`), zone 3 and 4 land, water and bulk-scenery code, and the sound player. A copy is in `reference/clover-hill-museum/` on `level-builder`. He doesn't like its animation style or its zone 3 cel shading.

## 6. The look and the limits

- **Look:**
  - PS1 style: low resolution (360 rows by default), scaled up with sharp pixels.
  - Flat-shaded triangle facets with pixel-grain textures (nearest filtering, 64 px ground tiles).
  - Painted backdrop layers: sky, far mountains and near hills (green-screen PNGs).
  - Dither-fade for anything between the camera and Pip.
  - Bright, high-contrast colours, because the screen is small.
  - **Not** cartoon cel-shading.
- **Style block for new pictures:** every image prompt ends with the faceted style block in `docs/image-prompts.md`. Character sheets add the turnaround block.
- **Triangles:**
  - **1,000,000 per room is a hard ceiling, not a target.** Christopher says his phone runs 1.8 million smoothly for 30 minutes.
  - Aim for 200,000 to 600,000 drawn at once.
  - Keep draw calls low: merge and instance scenery (the epic plan targets under 80).
- **Model budgets that worked:**

  | Kind | Triangles |
  |---|---|
  | Pip | 4,874 including the sword |
  | Big NPCs and bosses | up to about 5,000 |
  | Creatures | 1,200 to 2,000 |
  | Props | 100 to 900 |
  | Windmill | 1,780 |

- **Conventions every model follows:**
  - 1 unit = 1 metre = 1 builder grid square. Pip is about 2.7 tall to his ear tips.
  - Feet at y = 0, facing +z.
  - `make<Thing>()` returns a Group with `userData = { tris, pieces, anim(root, t, moving, dt), play(name), setFlash(v) }`.
  - Groups export `<GROUP>_LIST`, and every top-level name has a group prefix.
  - One atlas per group, under about 450 KB.
  - Materials copy the `makePipBakeMat` pattern so the `uFade` dither keeps working.
  - Glow uses a mask in the atlas alpha raised by `uGlow`.
  - Moving parts are named pieces.
  - Surfaces Pip stands on report `userData.floor`.
- **Workspace limits:** about 7 GB of memory and 2 CPUs. Run at most **two** model helpers at once; a dense sculpt uses a lot of both. A web server left running in the background is stopped between turns, so start it inside the same command as each test. Helpers were sometimes refused permission to start a server and used `models/thornbug/tools/page.py`, which loads a page into headless Chrome straight from disk. Headless Chrome is `/usr/bin/google-chrome` with swiftshader (slow for heavy scenes). Get three.js with `npm pack three@0.170.0`; the pages load it from jsDelivr.

## 7. What's built (all on `main`, all in the viewer)

Every model below was sculpted at about 1 to 2.4 million triangles, fitted to Christopher's sheets, painted from the art, and baked. The match figure is the outline overlap with his art (IoU): 1.0 would be a perfect match.

**Characters**

| Model | Triangles | Match | Moves |
|---|---|---|---|
| Pip | 4,874 with sword | 82–92% | Idle, run, attack, roll, jump, hurt, victory; 8 expressions cut from his sheet, with blinking. Christopher said he's "perfect as is". |
| Thornbug | 1,394 | 77–87% | Tripod walk, lunge, hurt, hit flash |
| Puffcap | 1,280 | 94–98% | Waddle, lob a spore (with an `onLaunch` hook), hurt |
| Glimmerwing | 1,254 | 88–94% | Hover, flee flutter, eye-spot flash, hurt |
| Bramblehog | 1,425 | 92–95% | Trot, telegraph, curl, roll (the scene moves the root), uncurl, hurt |
| Mosslug | 1,900 | 86–96% | Crawl, guard and unguard (into its shell), hurt |
| Old Rootback (mini-boss) | 4,908 | 85–88% | Heavy walk, stomp (calls `onStomp` for screen shake), retreat and emerge, hurt |
| Bramble the badger (shopkeeper) | 4,950 | 88–93% | Idle, waddle, wave, talk, nod; glowing swinging lantern |

**Items** (Items tab)

| Model | Triangles | Moves |
|---|---|---|
| Clover Blade | 592 | In Pip's hand; glint |
| Star Compass | 574 | Lid opens and closes, needle turns |
| Ember Acorn | 436 | Glowing cracks; throw with a flame trail |
| Gale Feather | 614 with ribbons | Gust |
| Glowcap Lantern | 718 | Glow; reveal; optional ground ring |
| Thistle Shield | 713 | Block |

**Findables** (Findables tab)

| Model | Triangles | Moves |
|---|---|---|
| Treasure Chest | 440 | Lid opens with a light burst |
| Mossy Pedestal | 342 | Floats any item on `itemAnchor` |
| Sparkle Ring | 182 | Collect burst |
| Cracked Boulder | 466 | Breaks into 5 chunks, revealing `secretAnchor` |

**Environment**
- **Trees & rocks tab:** Oak 892, Birch 772, Pine 176, Mossy Boulder 215, Small Rock 99, Flower Bush 559. Each is one mesh, the canopy sways, and each has `canopy`, `trunkR` and `foot` for fade and collision.
- **Props tab:** Fence 204 (sections share end posts, 1.6 m apart), Signpost 180, Bounce Mushroom 512 (bounce), Torch 556 (flickering fire), Windmill 1,780 (sails turn, windows glow).

**Clover Hill test room** (in the viewer)

Pip is walk-and-tap with Attack and Roll, and every creature has simple behaviour:
- The Thornbug lunges.
- Two Puffcaps lob spores.
- The Glimmerwing flashes and flees.
- The Bramblehog charges and rolls.
- The Mosslug hides in its shell.
- Old Rootback stomps.
- Bramble waves.

The chest opens and the boulder breaks with a sword swing, and the boulder hides the Star Compass. The pedestal's Ember Acorn is taken by walking up. Pip bounces on the mushroom. There are 52 new trees and rocks, a windmill, a fence row, a signpost and torches.

It draws about 25,000 triangles. **It's too crowded to be a real room**; it was always a test bench. Its behaviours are throwaway stubs, not the game's AI.

**Art received:**
- 89 reference sheets for the original game.
- The 66 epic pictures (`art/reference/epic/` on `epic-art` and `level-builder`).
- The 7 Clover Hill packs.

## 8. Known weak spots, worth fixing when there's time

These matter more now that the camera can move, because hidden backs and sides will show.

- **Pip:** the forelock reads as a tuft with a dark underside (the art shows a flat light leaf); the cheek fluff is slightly blunt; the eye is small in pure profile; the expression-sheet eyes are about 20% bigger than the resting face's. Christopher is happy with him; don't change him without asking.
- **Thornbug:** faint pale streaks and a jagged dark band on the shell rim; a small yellow smear on the side of the head.
- **Bramblehog:** the back and side views are the weakest. Thorns read as light patches, and the side loses the big profile eye.
- **Old Rootback:** the head is too boxy with a smudged brow band; the shell top is flat; the right side is a mirror of the left and the back is filled in; the tree is thin from some angles.
- **Bramble:** the back orange pot is smeared (the sheet's views disagree on pot order); octagon spectacles; no change of expression.
- **Mosslug:** the flower crown is thinner than the art; it's 2.6 m long, not 3.2.
- **Items, findables and props** (mostly single-view sheets, so backs are copied from fronts):
  - Windmill sails are evenly spaced, not at the drawing's uneven angles; its back is plain stone.
  - Torch flames are too yellow.
  - Glow rings look pale on tan.
  - Fence and signpost caps can't be seen from the drawn angle.
- **Page size:** the viewer is 5.8 MB as one page. Fine for a viewer, but the game will want per-level loading (Christopher's Hyperdot Arcade pages must be under 100 MB each).
- **None of this has been tested on the Pixel 7a.** Every check so far is headless Chrome on a desktop with software graphics. Get Christopher to open the pages on his phone and report how they feel.

## 9. Things the other conversations raised that need a decision

1. **The camera change** (section 4). The biggest open item.
2. **Conch Cove's reshape** (Day 1 report). The terraces face away from the fixed camera, the canyon reads as a box, and the walk is 71 s (target 90 s). It was asked of Christopher before Day 2. With a free camera, part of this changes.
3. **`shared/play.js` backdrop bug:** the backdrop bands are drawn transparent and last, so in rooms bigger than about 70 m they paint over far land. Conch Cove works around it. Fix it in `play.js` itself.
4. **Squash isn't in `shared/play.js` yet** (landing on a foe from above, with a bounce). The sound plan expects it. The museum's version is in its `index.html`; search for `SFX.ev('stomp')`.
5. **Sound:** `shared/sound.js` isn't written yet.
   - The plan is to copy the museum's sound player (about 120 lines; search for `/* ---- the graph ---- */`) and drive it from `audio/sounds.json`.
   - 14 sounds are stand-ins awaiting Christopher's generated ones.
   - Creature sounds and the epic levels' ambient loops still need making. The prompts are in the sound plan.
6. **The `level-builder` branch is behind `main`'s models.** Its builder reads the model code out of `src/app.js` at build time, so merging `main` into it (or into `epic-levels`, which already did) gives it every real model.
7. **Two model upgrades are waiting on Christopher's yes:** windmill sails Pip can ride, and a walkable patch on Old Rootback's shell.
8. **A level is "finished" only when at least three of its pieces are in the grid level builder.** Keep that rule visible.

## 10. The road to a finished game (as planned on Dec 1)

1. **Settle the camera** and put it in `shared/play.js`.
2. **Conch Cove** through its two-week plan:
   - Day 2: sculpted land.
   - Day 3: the postcard check against `art/reference/concept/tropical_cove_concept.png`.
   - Day 7: phone test.
   - Day 11: real models.
   - Day 14: pieces handed back to the builder.
3. **The models:** epic batch 1 (`covefolk`, `coveworks`, `palms`, `survey`) arrives to replace the grey stand-ins. Then batches 2 to 5, plus `variants` (recolours).
4. **The other nine levels, in order:** Windmill Rise, Mirrormere, Lantern Deep, Bramblewick, Amberfall, Galecrest, Meridian Vault, Starwatch Peak, The Blank Quarter. Christopher checks before each one starts. Each gets `levels/<name>/` and a `PROGRESS.md`. They join through `shared/world.js`, three rooms wide (the world map is in the plan).
5. **Shared systems the levels need**, roughly in the plan's priority:
   - sculpted land
   - camera zones and vistas
   - switches that stay changed
   - survey pins and the living ink map
   - bulk scenery under 80 draw calls
   - Pip's shadow and the safe-ledge return
   - saved journey
   - sound
   - ambient effects
   - landmarks seen through fog
   - then: items that do things, moving floors, talking characters, doors and interiors, two-state rooms, mood lighting, water

   Each belongs in `shared/` so the builder gets it too.
6. **Combat AI:** Christopher asked for live combat with **utility AI** driving foes and NPCs. The creature models expose the moves (lunge, lob, flee, charge, guard, stomp, wave and talk), but no real AI exists yet. The Clover Hill behaviours are placeholders.
7. **The level builder grows** with every level's pieces, and finally is "handed over" to the player as the ending of The Blank Quarter.
8. **Phone tests** at every milestone, with frame rate and triangle numbers.

## 11. How this conversation worked (what to keep doing)

- **Before each model:** check that the picture exists and is the right one.
- **Briefing helpers:** give each helper a shared brief, its own folder, a named group prefix, and a clear list of moves and sizes.
- **Pacing:** run two helpers at a time.
- **Checking a helper's work:** look at its `*_cmp.png` yourself before showing Christopher, then put the model in the viewer and **test it live**: its tab, its moves, and its behaviour in a scene.
- **Order of work:** screenshot first, then publish the viewer to the same link, then commit to the repo with a plain-words README update.
- **Honesty:**
  - Hold back any model whose helper hasn't reported. This slipped once with the Mosslug and was undone at once.
  - Say plainly what still doesn't match the art.
  - Never claim a phone test that wasn't done.
