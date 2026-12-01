# Brief: building the 3D models for the ten epic levels

**For:** a new Claude conversation in Christopher's "Game Rendering Tricks" project. It builds every new 3D model the ten epic levels need, using the same pipeline that built Pip, the six creatures, Bramble, the items, the findables, the trees and the props.

**Who you're working for:** Christopher. He directs and makes the reference pictures; Claude writes all the code. He can't code, so:
- Explain everything in plain words.
- Prove every step with a picture (the model next to the art) and simple numbers (triangles, outline match).
- Keep any phone screen you build uncluttered.

## 1. The game and the levels

**Pip the Cartographer** is a phone game (Pixel 7a) in the style of PS1 JRPGs like Final Fantasy VII and IX. You play Pip, a faceted low-poly fox cartographer.

The look:
- low resolution (360 rows) scaled up with sharp pixels
- flat-shaded facets with pixel-grain textures
- a fixed follow camera
- a hard ceiling of 1,000,000 triangles per room

Another conversation, the **level builder** (on branch `level-builder`), is designing ten hand-made epic levels and building them in code. Their full plan is `docs/epic-levels.md` on that branch, summarised in this project as `claude/pip-epic-levels.md`. Your job is the **models** those levels need, built to the same standard as everything already in the game.

## 2. Christopher's standing rule for every model

> Sculpt a highly detailed model (a million triangles or more), bake it onto a simpler game model, and paint the model from images that already exist.

**No invented textures where the art shows the surface.** If you hand work to helper agents, run each helper on **Opus 5.5 at high or extra-high effort**, give each one its own group and folder, and run **at most two at once**: the workspace has about 7 GB of memory and 2 CPUs, and a dense sculpt uses a lot of both.

## 3. Get set up

1. Clone `chriskizer91-ops/Pip-the-cartographer-` and work on a new branch called `epic-models`, made from the branch **`epic-art`**. `epic-art` is `main` plus all 66 of Christopher's pictures (in `art/reference/epic/`), this brief, the prompt list and an overview sheet of every picture (`docs/screens/epic-art-overview.png`).
   - Don't merge into `main` without asking Christopher.
   - Don't touch the `level-builder` branch, or the `builder/`, `shared/` and `rooms/` folders: those belong to the level builder.
2. **Read these first.** They are your method, and they hold every lesson learned so far:
   - `README.md`: what exists, with triangle counts.
   - `tools/BRIEF.md`: the creature brief.
   - `tools/BRIEF_PROPS.md`: the item and prop brief. It covers sheets with only one three-quarter view, small marks placed once in 3D, and glow masks.
   - `tools/pip-bake/`: the Pip pipeline (`seg.py` → `views.py` → sculpt → `paint.py` → `lowbake.py`, run by `run_all.sh`).
   - Finished examples, each with its `tools/` scripts, `*_cmp.png` and `*_moves.png`:
     - creatures: `models/thornbug`, `puffcap`, `glimmerwing`, `bramblehog`, `mosslug`, `rootback`
     - NPC: `models/bramble`
     - items: `gear`, `charms`, `relics`
     - findables: `finds`
     - trees and rocks: `flora`
     - props: `builds`
3. **The old scripts use another workspace's paths.** They were written in a workspace rooted at `/home/claude/work/`, where:
   - `app.js` and `game/app.js` mean today's `src/app.js`
   - `tex.json` means `src/tex.json`
   - `models/BRIEF.md` means `tools/BRIEF.md`

   The simplest fix is to clone the repo **to `/home/claude/work`** so most paths just work.
   - `tools/integrate.py` won't run as it is: it expects an `app_pip_v5.js` that isn't in the repo, and everything it did is already inside `src/app.js`. Add new groups the same way by hand, or write a small `tools/integrate_epic.py` (section 7).
   - For local tests, get three.js with `npm pack three@0.170.0` and use its `build/three.module.js`.
4. **The pictures come from Christopher.** The image prompts are `docs/epic-image-prompts.md` (66 prompts, in 5 batches, codes like K2 or C3). They're in this project as `claude/pip-epic-image-prompts.md` too.
   - **All 66 are made** and in `art/reference/epic/` on `epic-art`, named with their code first (for example `K2_cove_structures_kit.png`, `C3_shellback.png`). The texture tiles (T1–T18) are already 64×64.
   - **Before starting a group, check its pictures are there and show what you expect.** If one is missing or wrong, tell him exactly which code and stop there. Never model a group from a description alone.

## 4. Conventions every model follows

These are the same as the existing models, so the level builder can drop them straight in:
- **Scale:** 1 unit = 1 metre = one square of the level builder's grid. Pip is about 2.7 units tall to his ear tips. Sizes below are approximate, so match the art's proportions against Pip.
- **Placement:** feet or base at y = 0, facing +z, centred on the footprint unless the table says otherwise.
- **Code:** one `make<Thing>()` per model, returning a `THREE.Group`. Set `root.userData = { tris, pieces, anim, play, setFlash }`:
  - `anim(root, t, moving, dt)` runs idle motion: sway, flicker, turning wheels.
  - `play(name)` runs the one-shots listed in the tables.
  - `setFlash(v)` gives foes their hit flash.
- **Groups:** each group exports `const <GROUP>_LIST = [{ key, label, make, tris }, ...]`. Prefix every top-level name with the group name.
- **Materials:** copy and rename the `makePipBakeMat` pattern so the **uFade dither fade** keeps working. Use one shared atlas per group, nearest filtering, and `tex(key)` with `window.__TEX` for data.
- **Glow:** store a mask in the atlas alpha and raise it with a `uGlow` uniform, as Glimmerwing and Bramble's lantern do. Use it for lit windows, mushrooms, crystals, embers and ink lines.
- **Size on the page:** each group's `<group>.tex.json` stays under about 450 KB.
- **Moving parts are separate pieces with named pivots** in `userData.parts`, so the levels can drive them: wheels, lids, gates, sails, doors, dials.
- **Floors Pip can stand on** (raft deck, turtle deck, mushroom caps, bridge decks): keep that top surface flat. Report its height and size in `userData.floor = { y, w, d }` (or `{ y, r }` for round ones), so the level code can carry Pip on it.

### Triangle aims
The game's own models show what works:

| Kind | Examples |
|---|---|
| Small props | 100 to 900 triangles (fence 204, torch 556) |
| Creatures | 1,200 to 2,000 |
| Big characters and NPCs | up to 5,000 (Bramble 4,950, Rootback 4,908) |
| The windmill | 1,780 |

The **Aim** column below is what to shoot for. **Ceiling** is the most the level's budget allows, for the few giant hero pieces seen up close. Go lower whenever the side-by-side comparison with the art still holds.

## 5. Already built: reuse, don't rebuild

| Built | Where |
|---|---|
| Pip (with Clover Blade) | `src/app.js` |
| Thornbug, Puffcap, Glimmerwing, Bramblehog, Mosslug, Old Rootback | `models/<name>/` |
| Bramble the badger | `models/bramble/` |
| Clover Blade, Star Compass · Ember Acorn, Gale Feather · Glowcap Lantern, Thistle Shield | `models/gear`, `charms`, `relics` |
| Treasure Chest, Mossy Pedestal, Sparkle Ring, Cracked Boulder | `models/finds/` |
| Oak, Birch, Pine, Mossy Boulder, Small Rock, Flower Bush | `models/flora/` |
| Fence, Signpost, Bounce Mushroom, Torch, Windmill | `models/builds/` |

## 6. What to build, in order

There are 15 groups. Batch 1 is everything for **Conch Cove**, the first level to be built, so start there. **Image** is the picture code from `docs/epic-image-prompts.md`.

### Batch 1: Conch Cove (start here)

**Group `covefolk`: three characters** (creature brief)

| Model | Image | Size | Aim (ceiling) | Moves and parts |
|---|---|---|---|---|
| Odo the otter miller (NPC) | C1 | about Pip's height | 2,500 (5,000) | idle, walk, wave, talk, nod; flag-wave one-shot (he waves a little flag when Pip blows the first conch) |
| Snapclaw, sandstone hermit crab (foe) | C2 | 1.2 m block | 1,500 (2,000) | tucked pose must look exactly like a plain sandstone block (it hides among real blocks); pop out, scuttle sideways, pinch, hurt, hit flash |
| Shellback, ferry turtle (friendly) | C3 | 3.5 m long | 2,500 (4,000) | slow swim paddle, surface, dive; plank deck is a flat floor (`userData.floor`) Pip rides on |

**Group `coveworks`: the watermill and cove structures** (prop brief)

| Model | Image | Size | Aim (ceiling) | Moves and parts |
|---|---|---|---|---|
| Watermill | H1 | 9 × 7 m, 8 m tall | 4,000 (8,000) | waterwheel a separate piece on its axle (turns, speed set by the level); windows glow; door; small weathervane balcony on the ridge is a floor Pip stands on |
| Conch post | K2 | 3 m tall | 300 | conch shell swings on its rope; `play('blow')` gives a little jolt |
| Stone arch footbridge | K2 | 8 m span | 1,500 | deck is a walkable floor; railings |
| Wooden jetty | K2 | 6 m | 300 | flat floor |
| Sluice gate with crank | K2 | 3 m | 600 | gate slides up and down; crank wheel turns |
| Water flume section | K2 | 4 m, tiles end to end | 400 | open top so water can run in it |
| Bucket lift cage | K2 | 2 × 2 m | 500 | cage floor is a floor; ropes stretch to a pulley height set by the level |
| Sandstone block stack (3 with grass cap) | K2 | 1 m blocks | 300 | |
| Sandstone stepping block | K2 | 1 m | 100 | flat top |
| Giant clam | K2 | 2.5 m | 600 | lid opens and closes (`play('open')`) |

**Group `palms`: tropical plants** (prop brief, magenta sheet)

These are planted by the dozen, so keep them lean and share one atlas.

| Model | Image | Aim | Notes |
|---|---|---|---|
| Coconut palm | K1 | 350 | fronds sway; coconuts a separate cluster |
| Leaning palm | K1 | 400 | trunk top is a walkable ramp (report its line) |
| Young palm | K1 | 200 | sway |
| Banana plant | K1 | 300 | sway |
| Fern clump | K1 | 120 | |
| Hibiscus bush | K1 | 300 | |
| Hibiscus flower | K1 | 60 | |
| Beach grass tuft | K1 | 40 | used in hundreds |
| Coconut pile (3) | K1 | 80 | |
| Seashell cluster | K1 | 80 | |
| Driftwood log | K1 | 120 | |

**Group `survey`: the cartographer's kit and the four new key items** (prop brief)

| Model | Image | Aim | Moves and parts |
|---|---|---|---|
| Survey pin in a stone cairn | K0 | 300 | red pennant flutters; `play('plant')` small brass glint |
| Surveyor's tripod with spyglass | K0 | 400 | spyglass tilts and turns on its head |
| Torn map corner (pickup) | K0 | 60 | the red wax seal glows faintly |
| Rolled map | K0 | 100 | |
| Ink bottle and quill | K0 | 150 | |
| Ink-blot puddle | K0 | 60 | flat; glossy |
| Map board on two posts | K0 | 250 | |
| Surveyor's Spyglass (held item) | I1 | 500 | grip at Pip's paw like the Clover Blade; telescope extends (`play('extend')`) |
| Conch Horn (held item) | I1 | 500 | held to the mouth; `play('blow')` |
| Wind Lens (item) | I1 | 500 | wind curls inside glow |
| Inkwell Quill (item) | I1 | 400 | nib glows |

### Batch 2: Windmill Rise and Mirrormere

**Group `homestead`: Pip's home** (prop brief, plus Aunt Vellum with the creature brief)

| Model | Image | Size | Aim (ceiling) | Moves and parts |
|---|---|---|---|---|
| Pip's map cottage | H2 | 7 m round | 3,000 (5,000) | door opens; window glows; the map table inside is visible through the window |
| Scarecrow | K3 | 2.5 m | 300 | the pointing arm is a separate piece the level can aim |
| Stone well | K3 | 2 m | 400 | hollow shaft Pip can jump down |
| Laundry line | K3 | 4 m | 200 | cloth sways |
| Turnip patch | K3 | 2 × 2 m | 150 | |
| Haystack | K3 | 2 m | 200 | |
| Wheelbarrow | K3 | 1.5 m | 250 | |
| Drawbridge | K3 | 4 m wide, 8 m long | 800 | deck hinges at one end, raised and lowered (`play('lower')`); chains |
| Aunt Vellum, barn owl mapmaker (NPC) | C4 | a little taller than Pip | 2,500 (5,000) | idle, walk, talk, nod, hand over an item |

**Upgrade to an existing model:** the **windmill** (`models/builds`). Level 1 lets Pip ride a sail up to the cap. Make each sail a separate piece with a flat board Pip can stand on, plus a small balcony around the cap. Ask Christopher first, then do it.

**Group `mere`: the lake** (prop brief, magenta sheet for K4; creatures with the creature brief)

| Model | Image | Size | Aim (ceiling) | Moves and parts |
|---|---|---|---|---|
| The Sunken Belfry, two states | H3 | 5 m wide, 12 m tall | 4,000 each (6,000) | **leaning half-sunk** version and **straight whole** version, matched in size (the whole one is shown upside down as the lake's reflection); bell swings; window glows on the whole one |
| Weeping willow | K4 | 7 m | 900 | hanging fronds sway |
| Cattail reeds | K4 | 1.5 m | 100 | |
| Lily pad with flower | K4 | 1 m | 40 | flat floor (Pip hops on big ones) |
| Mooring post | K4 | 1.5 m | 120 | |
| Log raft with pole | K4 | 3 × 3 m | 300 | flat floor |
| Bell buoy | K4 | 2 m | 250 | bobs; bell rings (`play('ring')`) |
| Heron statue | K4 | 2.5 m | 400 | |
| Frog standing stone | K4 | 2 m | 300 | |
| Boardwalk on stilts | K4 | 4 m section | 200 | flat floor, tiles end to end |
| Pondskater (foe) | C5 | 1.5 m across | 1,000 (1,500) | skate glide on water, bump, hurt, hit flash |
| Fennimore, frog fisherman (NPC) | C6 | Pip's height | 2,000 (4,000) | idle, cast, reel, talk |

### Batch 3: Lantern Deep and Bramblewick

**Group `deep`: the cave** (prop brief)

| Model | Image | Size | Aim | Moves and parts |
|---|---|---|---|---|
| Giant glowing glowcap | K6 | cap 6 m wide | 600 | cap top is a flat floor; glows (`uGlow`) |
| Small glowcap cluster | K6 | 1 m | 150 | glows |
| Stalagmite | K6 | 3 m | 120 | |
| Stalactite | K6 | 3 m | 120 | |
| Violet crystal cluster | K6 | 1.5 m | 200 | glows; `play('light')` brightens (crystal puzzle) |
| Mine cart | K6 | 2 m | 500 | wheels turn; floor Pip stands in |
| Mine track on trestle | K6 | 4 m section | 300 | tiles end to end, curved and straight pieces |
| Mine door with brazier | K6 | 3 m | 500 | doors open; brazier lights (flame) |
| Round vault door | K6 | 4 m | 800 | rolls aside; glowing lines show only in lantern light (glow mask the level can switch) |

Grandcap is the existing Puffcap at about three times the size, so no new sculpt is needed. Give it a richer cap atlas only if the scaled-up one looks thin.

**Group `town`: Bramblewick buildings** (prop brief)

| Model | Image | Size | Aim (ceiling) | Moves and parts |
|---|---|---|---|---|
| The Guildhall Oak (outside only) | H4 | 14 m wide, 30 m tall | 10,000 (45,000) | big double door opens; round windows glow; bell in the crown loft swings; balcony is a floor. The inside is built by the level code. |
| Stump house | K5 | 6 m | 2,000 | three colour variants from one atlas; door; window glow; chimney top marked for smoke |
| Market stall | K5 | 3 m | 600 | awning cloth sways |
| Lantern post with lantern string | K5 | 4 m | 300 | lit and unlit (glow mask) |
| Covered timber bridge | K5 | 8 m section | 1,500 | deck is a floor |
| Notice board | K5 | 2 m | 200 | |
| Crates and barrels | K5 | 2 m | 300 | |
| Bench | K5 | 2 m | 120 | |
| Bonfire stack | K5 | 2 m | 250 | unlit and lit |
| Rooster weathervane | K5 | 1 m | 150 | spins on its post |

**Group `townsfolk`: villagers** (creature brief)

Each needs idle, walk, talk, wave and nod; 1,500 to 2,500 triangles each (ceiling 4,000).

| Model | Image | Notes |
|---|---|---|
| Hedgehog baker | C7 | carries a tray of buns |
| Young rabbit | C7 | used twice as twins; make a second scarf colour in the atlas |
| Digby the mole miner | C8 | helmet lamp glows; pickaxe swing |
| Toad innkeeper | C8 | sweeping with a broom |
| Squirrel post-runner | C8 | runs fast; hands over a letter |
| The Guildmaster (stag) | C14 | brass instruments on his antlers glint; unrolls the scroll |

### Batch 4: Amberfall and Galecrest

**Group `amberwood`: the giant forest** (prop brief, magenta sheet for K7)

| Model | Image | Size | Aim (ceiling) | Moves and parts |
|---|---|---|---|---|
| The Great Amber Tree | H8 | 30 m wide, 45 m tall | 15,000 (70,000) | crown glows gold; shelf-fungus steps and the platform halfway up are floors; build as parts (roots, trunk, steps, crown) so the level can place Pip's route |
| Giant trunk section with hollow | K7 | 5 m wide | 2,000 | walk-through hollow |
| Shelf-fungus step | K7 | 2 m | 150 | flat floor |
| Sagging rope bridge | K7 | 8 m section | 600 | deck is a floor; sways |
| Vine ladder | K7 | 6 m | 200 | climbable line (report its top and bottom) |
| Bramble wall | K7 | 4 m section | 400 | tiles end to end |
| Leaf pile | K7 | 2 m | 150 | `play('scatter')` |
| Hollow fallen log | K7 | 6 m | 400 | walk-through |
| Tiny door in a root | K7 | 1 m | 150 | opens |

**Upgrade to an existing model:** **Old Rootback** (`models/rootback`). Level 5 has Pip ride on his shell. Add `userData.floor` with a flat walkable patch on the shell top, and make sure the tree on his back doesn't block it. Ask Christopher first.

**Group `galecrest`: the cliff spires** (prop brief, creatures with the creature brief)

| Model | Image | Size | Aim (ceiling) | Moves and parts |
|---|---|---|---|---|
| The Weathercock Mill | H7 | 6 m wide, 16 m tall | 4,000 (14,000) | six sails turn; brass rooster turns with the wind; cap balcony is a floor |
| Rope-and-plank bridge | K8 | 8 m section | 600 | floor; sways in wind |
| Diamond kite on a line | K8 | 1.5 m | 100 | sways |
| Flagpole with pennant | K8 | 5 m | 150 | pennant streams |
| Giant brass weathervane on stone base | K8 | 6 m | 1,500 | turns when pushed (`play('push')`); the push-bar is a separate piece |
| Prayer flags | K8 | 5 m | 150 | flutter |
| Wind-bent pine | K8 | 6 m | 300 | |
| Small stone windmill | K8 | 6 m | 900 | sails turn |
| Grass-capped rock pinnacle | K8 | 4 m | 600 | top is a floor |
| Gustling (foe) | C9 | 1 m | 1,000 (1,500) | puff up, blow (Pip is pushed back), deflate dizzy, hurt, hit flash |
| Kitewright, goat kite-maker (NPC) | C10 | taller than Pip | 2,000 (4,000) | idle, walk, talk; scarf streams sideways |

The rock spires themselves are big land shapes, built by the level code from the T14 cliff texture, not as models.

### Batch 5: Meridian Vault, Starwatch Peak and the Blank Quarter

**Group `vault`: the ruin** (prop brief)

| Model | Image | Size | Aim (ceiling) | Moves and parts |
|---|---|---|---|---|
| Four surveyor statues (fox, tortoise, owl, otter) | K9 | 4 m each | 1,500 each | the tool each holds is a separate piece the level can turn |
| Stone brazier | K9 | 1.5 m | 300 | unlit and lit |
| Brass-inlaid floor ring segment | K9 | 6 m arc | 600 | a floor; segments make the three turning rings |
| Pressure plate | K9 | 1 m | 100 | `play('press')` sinks |
| Crank on a pedestal | K9 | 1.2 m | 300 | crank turns |
| Mirror on a brass stand | K9 | 2 m | 300 | mirror turns on its stand |
| Hanging brass sun and two moons | K9 | 6 m | 1,500 | slow orbit |
| Tall bronze door | K9 | 5 m | 800 | opens |
| The Gnomon (boss) | C11 | three times Pip's height | 5,000 | walk, slam, spin the blade, hurt, stagger, hit flash; eyes glow |

The round hall itself (the Rotunda) is level geometry built from the T15 and T16 textures, not a model.

**Group `starwatch`: the mountain** (prop brief, characters with the creature brief)

| Model | Image | Size | Aim (ceiling) | Moves and parts |
|---|---|---|---|---|
| The observatory (outside) | H5 | 10 m round | 5,000 (22,000) | dome turns; slit opens; telescope tilts; windows glow. The inside is built by the level code. |
| Star-painted hide tent | K10 | 3 m | 600 | glows from inside |
| Campfire with kettle | K10 | 1.5 m | 300 | fire flickers |
| Brass telescope on tripod | K10 | 2 m | 400 | tilts and turns (the dial puzzle) |
| Carved star-stone | K10 | 2 m | 300 | carved stars glow when solved |
| Gondola car | K10 | 3 m | 600 | floor; hangs from one cable point |
| Cairn with flag | K10 | 1.5 m | 200 | flag flutters |
| Snow-laden pine | K10 | 6 m | 200 | |
| Stargazer, snow hare astronomer (NPC) | C12 | Pip's height | 2,000 (4,000) | idle, walk, talk, look through telescope |
| Driftling (foe) | C15 | 1 m | 800 (1,200) | hide as a plain snow mound, pop up, throw snowball, hurt, hit flash |

**Group `blank`: the finale** (prop brief and creature brief)

| Model | Image | Size | Aim (ceiling) | Moves and parts |
|---|---|---|---|---|
| The Inkwell Tower | H6 | 10 m wide, 35 m tall | 6,000 (40,000) | two looks from one mesh: brown ink outline on parchment, and fully painted (the level blends between them); spiral stair is a floor |
| The Great Blot (final boss) | C13 | four times Pip's height | 5,000 | rise, reach, wipe, spit, stagger, golden core glows; stages get smaller |
| Blotling (foe) | C13 | half Pip's height | 500 | hop, splat, hurt |

**Group `variants`: recolours of existing creatures** (no new pictures)

| Variant | From | Change |
|---|---|---|
| Slate Thornbug | Thornbug | grey shell and spikes (Galecrest) |
| Frost Thornbug | Thornbug | white shell, icicle spikes (Starwatch) |
| Snow Glimmerwing | Glimmerwing | white wings, pale blue eye-spots |
| Grandcap | Puffcap | three times the size (see Lantern Deep) |

Recolour the atlas, and add small extra parts (icicles) as faceted solids painted to match.

**Not models (the level builder makes these from textures in code):** the canyon walls and the Great Arch, terraces, rock spires, the Rotunda hall, the weir, cave walls, long runs of mine track, and building interiors.

## 7. Adding finished groups to the game's viewer

The viewer's code is `src/app.js` (with `src/tex.json` and `src/shell.html`); `src/build.py` builds `viewer/index.html`. The existing groups show how:
- Each group's `.js` sits **before** the line `/* ======================= TREES + PROPS ======================= */`.
- Each group gets a tab, for example `group3: { label: 'Props', group: [].concat(BUILDS_LIST), ... }`.
- Each creature gets an entry like the `rootback` one.
- Each group's texture data is merged into `src/tex.json`, with no key clashes.

Add a tab per group (for example "Cove", "Town folk"), check the viewer, then rebuild:

```
cd src
python3 build.py https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.js ../viewer/index.html
```

Update the README's table with each new group and its triangle counts.

## 8. Handing models to the level builder

After each group, add a short section to `docs/models-epic.md` on your branch so the level conversation can swap its stand-ins for your models. Give, per model:
- the `make` function name and key
- the size in metres
- the triangle count
- the names of its moving parts and one-shots
- its `userData.floor`, if it has one

Tell Christopher when a batch is finished, so he can tell the level conversation.

## 9. Proof for every group (how Christopher checks the work)

- `<group>_cmp.png`: each model beside its picture at the same angle and scale.
- `<group>_moves.png`: frozen frames of every motion and one-shot.
- Per model: triangles and outline overlap with the art (IoU). Per group: the dense sculpt total and the page size added.
- An honest list of what still doesn't match the art.
- Put the comparison pictures in `docs/screens/` too, and send them in the conversation.

## 10. Order of work

1. Batch 1 (`covefolk`, `coveworks`, `palms`, `survey`). Its pictures are ready. Conch Cove is the first level the level builder builds, starting with grey stand-ins.
2. Batch 2, then 3, 4 and 5, in that order.
3. The two upgrades (windmill sails, Rootback's shell top) when Christopher says yes.
4. `variants` any time it fits; it needs no pictures.
