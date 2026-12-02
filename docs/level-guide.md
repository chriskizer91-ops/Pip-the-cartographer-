# Pip the Cartographer: what goes in every level, and where every model goes

Hub document, Dec 1, 2026. For every level builder and the model builder. Read it with `docs/story.md` (the
story, approved by Christopher Dec 1) and `docs/populate-brief.md` (how to fill each level, with every
character's lines). Project copy: `claude/pip-level-guide.md`.

Three parts: **1** the checklist every level must meet, **2** the findables and tokens, the same in every
level, **3** where every model goes (the ones built and the ones still coming).

---

## 1. Every level's checklist

Level 0 (the Conch Cove demo) teaches the player how to play and is exempt. Every other level has all of this.

### The map and the story
1. **A postcard view** at the way in: stand there and see three places worth going, one of them far and high.
2. **Three survey pins** on high points (the Survey pin model in its cairn). Climbing to each is a small
   challenge of its own. Planting the spyglass lifts the camera and inks that part of the map. Every pin can
   be reached without this level's own key item; at most one may need an item from an earlier level.
3. **One thing the old map gets wrong**, put right in front of the player by the pins (`story.md` section 2).
4. **The X secret.** With all three pins the blot wipes away and an X marks the spot. Digging there (a blade
   swing) gives the level's **map fragment**.
5. **One key item** (section 2.3), and **one place that needs an item from somewhere else**, so there's a
   reason to come back.
6. **One machine or creature that changes the world**, with a clear before and after (the mill wheel, the
   belfry, Old Rootback standing up).
7. **One clue on the teacher's trail** (section 2.1, row 8), pointing north.
8. **A signpost at every exit** saying where it leads, in the story's words.
9. **The far peak with the glint** on the north horizon in every outdoor level.

### People and foes
10. **One to three friendly characters**, at most three lines each, written from `story.md`. Lines change
    once after the level's big moment.
11. **Two or three kinds of foe**, plus at most one new kind per level (two in a 10-times level), so each kind
    gets taught before it's mixed with others. Foes guard pins, chests and shortcuts, not the main path's first minute.

### Treasure
12. **Coin trails** that lead the eye along the route and up to high places, plus a few coins as a reward at
    every dead end.
13. **Chests and secrets**, by level size:

| Level size (times Level 0) | Coins | Chests (one hidden) | Secrets | Cracked walls or boulders |
|---|---|---|---|---|
| 3 times | 80 to 120 | 4 | 4 | 1 or 2 |
| 5 times | 120 to 180 | 6 | 6 | 2 or 3 |
| 10 times | 200 to 300 | 8 | 8 | 3 or 4 |

   Use all four kinds of secret: **hidden** (appears when Pip comes close), **broken open** (cracked wall,
   cracked boulder, smashable bramble), **up high** (a climb or a ride), **behind or under something** (a
   waterfall, a leaf pile, a well).

### Safety and feel
14. **Nobody gets stuck:** a clean trap map, the safe-ledge return, and a route walk with no STUCK (the numbers
    every PROGRESS.md already reports).
15. **Something alive in every view:** swaying plants, a creature on a routine, birds, drifting leaves.

### Handing back
16. **At least three of the level's pieces go into the grid level builder** (the rule for "finished").

---

## 2. Findables and tokens (the same in every level)

### 2.1 The list

| # | Thing | What it does | How many per level | Model |
|---|---|---|---|---|
| 1 | **Star coin** | money, spent at Bramble's shop | see the table above | Christopher's painted star coin (in the game) |
| 2 | **Coin bundle** in a chest | 5 coins (10 in big levels) | most chests | Treasure Chest (built) |
| 3 | **Heart** | refills one heart | from cut grass, coconuts, some chests | **needs a model** (section 3.3) |
| 4 | **Heart container** | +1 heart for the rest of the game (Pip starts with 3) | **one**, in the level's hardest optional chest | the same model, bigger and gold |
| 5 | **Survey pin** | inks a third of the map; all three make the X | **three** | Survey pin (built) |
| 6 | **Map fragment** | the X secret's reward; each carries one star of the Tortoise constellation (used at Starwatch Peak) | **one** | Torn map corner (built) |
| 7 | **Key item** | a new ability that opens new places | **one** | section 2.3 |
| 8 | **Teacher's trail** | one clue to where the teacher went: a cold campfire, the teacher's tripod, a rolled map tied with a teal ribbon, initials, a carved mark | **one** | Surveyor's tripod, Rolled map, Ink bottle and quill, Map board (built); Campfire and Cairn (section 3.3) |
| 9 | **Sparkle** | a glint that hints at something hidden nearby | a few | Sparkle Ring (built) |

### 2.2 What makes a sheet "complete"
A level's sheet gets a **gold seal** on the world map when Pip has: all three pins, the map fragment, every
chest and the teacher's clue. Coins don't count. In the finale, every sealed sheet sends a friend to help
against the Great Blot, so completing levels pays off at the end.

### 2.3 The key items: where each is found and what it opens

| Item | Found in | How | Opens |
|---|---|---|---|
| Surveyor's Spyglass | Windmill Rise | Aunt Vellum hands it over | every survey pin |
| Conch Horn | Conch Cove | the giant clam, after the three conch posts | the drawbridge to Bramblewick; wakes Old Rootback, then calls him to a stop |
| Thistle Shield | Mirrormere | top room of the whole belfry | the Cove's waterfall (the back door to Lantern Deep); blocks spit and ink |
| Gale Feather | Amberfall | the Glimmerwing nest at the Great Tree's crown | the updraft north; a double jump and glide, which reach high ledges left in earlier levels |
| Glowcap Lantern | Lantern Deep | (its plan) | shows things drawn only in light; darkness |
| Ember Acorn | Bramblewick | Bramble's shop | lanterns, braziers, brambles, icicles |
| Wind Lens | Galecrest | (its plan) | (its plan) |
| Star Compass | Meridian Vault | (its plan) | the constellation dials at Starwatch |
| Inkwell Quill | Starwatch Peak | on the telescope's eyepiece | signing the map in the finale |

**Rule:** a key item is never needed to finish its own level's main path. It's needed in the *next* places,
and it opens something optional in the earlier ones.

---

## 3. Where every model goes

**Status:** ✓ in the game now (on `main` and in the viewer) · ◐ built, on the `epic-models` branch, coming to
the viewer · ○ being built now · · not started. **Main place** is where the model was made for. **Also good in**
is permission to reuse it there; reuse comes before asking for something new.

### 3.1 Built before the epic levels (all ✓)

| Model | Main place | Also good in |
|---|---|---|
| Pip with the Clover Blade | everywhere | |
| Thornbug | Windmill Rise, Conch Cove, Mirrormere, Amberfall (dry ground) | every outdoor level; slate and frost colours later |
| Puffcap | Amberfall's mushroom glade | Lantern Deep; Grandcap (3 times size); a tame one in Bramblewick's cellar |
| Glimmerwing | Mirrormere reeds (the moth that leads to a chest), Amberfall's crown nest | Starwatch (snow colours); any level's "follow it" secret |
| Bramblehog | Amberfall maze and dens | Bramblewick's blocked west road |
| Mosslug | Mirrormere boardwalks | Lantern Deep's wet edges |
| Old Rootback | Amberfall (see 3.3: shell upgrade) | the finale |
| Bramble the badger | Windmill Rise, Conch Cove bridge (story: locked out) | his shop in Bramblewick; the finale |
| Clover Blade, Star Compass, Ember Acorn, Gale Feather, Glowcap Lantern, Thistle Shield | their home level (2.3) | |
| Treasure Chest | every level | |
| Mossy Pedestal | holds a key item where nobody hands it over (the shield, the feather) | |
| Sparkle Ring | hint glints (2.1, row 9) | |
| Cracked Boulder | every level's broken-open secrets | |
| Oak · Birch | Windmill Rise, Mirrormere | oak repainted amber: Amberfall, Bramblewick |
| Pine | Windmill Rise ridge, Mirrormere rim | Galecrest, Starwatch (snow caps) |
| Mossy Boulder · Small Rock | every level | |
| Flower Bush | Windmill Rise, Mirrormere | Cove edges, Bramblewick gardens |
| Fence · Signpost | Windmill Rise; signposts at every exit of every level | Bramblewick |
| Bounce Mushroom | Windmill Rise terrace 2 | Amberfall glade; Bramblewick awnings |
| Torch | Conch Cove mill yard | Lantern Deep, Meridian Vault |
| Windmill (now 22 m, with boards Pip rides and a cap balcony) | Windmill Rise | seen far off from the Cove and Mirrormere |

### 3.2 The epic models

**Batch 1: Conch Cove** (all ✓)

| Model | Main place | Also good in |
|---|---|---|
| Odo · Snapclaw · Shellback | Conch Cove | Odo and Shellback in the finale; Snapclaw on any sandy shore |
| Watermill · Sluice gate · Water flume · Bucket lift cage · Giant clam | Conch Cove | the bucket lift cage is the **pulley lift for Amberfall's ranger lookout**; flume sections for Amberfall's waterfall spring |
| Conch post | Conch Cove (three) | one at the Windmill Rise drawbridge, where the horn is blown |
| Stone arch footbridge | Conch Cove | Mirrormere's creek, Windmill Rise's west creek |
| Wooden jetty | Conch Cove | **Mirrormere** (Fennimore's jetty), Amberfall's beaver pond |
| Sandstone block stack · Stepping block | Conch Cove | the Cove side of Windmill Rise's east road |
| All 11 palms and beach plants | Conch Cove | the first palms on Windmill Rise's east road; driftwood on Mirrormere's shore; ferns in Amberfall and at Lantern Deep's mouth; a coconut pile on a Bramblewick market stall |
| Survey pin | **every level** (three each) | |
| Surveyor's tripod · Rolled map · Ink bottle and quill · Map board | the teacher's trail (2.1, row 8) in every level; Pip's cottage | the Guildhall, the observatory |
| Torn map corner | **every level's map fragment** | |
| Ink blot | the first hints that the blot is real: Amberfall's burnt clearing, then more often in later levels | the finale, everywhere |
| Spyglass · Conch Horn | held by Pip from Windmill Rise / Conch Cove on | |
| Wind Lens · Inkwell Quill | Galecrest / Starwatch Peak | |

**Batch 2: Windmill Rise and Mirrormere** (all ✓ since Dec 1 evening)

| Model | Status | Main place | Also good in |
|---|---|---|---|
| Pip's map cottage | ✓ | Windmill Rise (start) | the finale's "rubbed-out cottage", drawn as ink outline |
| Aunt Vellum | ✓ | Windmill Rise | the finale, at the map table |
| Scarecrow · Turnip patch · Haystack · Wheelbarrow · Laundry line | ✓ | Windmill Rise | Bramblewick's gardens; the laundry line and wheelbarrow in Odo's mill yard |
| Stone well | ✓ | Windmill Rise | Bramblewick green (its own well secret) |
| Drawbridge | ✓ | Windmill Rise, north road | |
| Sunken Belfry (both states) · Fennimore | ✓ | Mirrormere | Fennimore in Bramblewick (the trade chain) |
| Weeping willow · Cattails · Lily pad · Mooring post · Boardwalk | ✓ | Mirrormere | Windmill Rise's duck pond and creek; Amberfall's beaver pond |
| Log raft · Bell buoy | ✓ | Mirrormere | raft on Amberfall's beaver pond; buoy in the Cove lagoon |
| Heron statue · Frog standing stone · Pondskater | ✓ | Mirrormere | Pondskaters on any still water |

**Batch 3: Lantern Deep and Bramblewick** (·, not started)

| Model | Main place | Also good in |
|---|---|---|
| Giant glowcap · small glowcaps | Lantern Deep | **Amberfall's mushroom-ring glade** (giant caps); small ones on Amberfall's forest floor |
| Stalagmite · Stalactite · Crystals · Round vault door | Lantern Deep | the Cove's waterfall grotto |
| Mine cart · track · mine door with brazier | Lantern Deep | Bramblewick's east mine door |
| Guildhall Oak · Stump houses · Market stall · Covered bridge · Notice board · Rooster weathervane · Bonfire | Bramblewick | notice boards at Amberfall's ranger lookout |
| Lantern post and string | Bramblewick | Amberfall's lookout and rope bridges; the Cove jetty |
| Crates and barrels · Bench | Bramblewick | Odo's mill, Lantern Deep's mine, Fennimore's jetty |
| Villagers and the Guildmaster | Bramblewick | the squirrel post-runner can appear in any level carrying news |

**Batch 4: Amberfall and Galecrest** (·)

| Model | Main place | Also good in |
|---|---|---|
| Great Amber Tree · Giant trunk · Shelf-fungus step · Sagging rope bridge · Vine ladder · Bramble wall · Leaf pile · Hollow fallen log · Tiny root door | Amberfall | vine ladders in the Cove canyon and Lantern Deep; bramble walls on Bramblewick's west road; leaf piles in Bramblewick |
| Weathercock Mill · bridges · Weathervane · Pinnacles · Gustling · Kitewright | Galecrest | |
| Diamond kite · Flagpole · Prayer flags · Wind-bent pine · Small stone windmill | Galecrest | a kite flying over Windmill Rise's hilltop; the flagpole and pine on Starwatch |

**Batch 5: Meridian Vault, Starwatch Peak, the Blank Quarter** (·)

| Model | Main place | Also good in |
|---|---|---|
| Four surveyor statues (fox, tortoise, owl, otter) | Meridian Vault | `story.md`: the teacher's old survey party |
| Brazier · Pressure plate · Crank · Mirror · Sun and moons · Bronze door · the Gnomon | Meridian Vault | pressure plates and cranks for any level's puzzle; braziers in Lantern Deep |
| Observatory · Star tent · Telescope · Star-stone · Gondola · Snow pine · Stargazer · Driftling | Starwatch Peak | the telescope at Amberfall's ranger lookout |
| **Campfire with kettle · Cairn with flag** | Starwatch Peak | **the teacher's trail in every level** (cold campfire) and cairns on summits; needed now (3.3) |
| Inkwell Tower · Great Blot · Blotling | the Blank Quarter | a single Blotling glimpsed in a late level |

**Recolours** (`variants`, ·): Slate Thornbug (Galecrest), Frost Thornbug and Snow Glimmerwing (Starwatch), Grandcap (Lantern Deep).

### 3.3 What the model builder should do next (asks from the hub)

1. **Order:** do **Batch 4's `amberwood` before Batch 3**, because Amberfall is
   being built now and Bramblewick isn't.
2. **Pull forward from Batch 5:** the **Campfire with kettle** and the **Cairn with flag**. Every level uses
   them for the teacher's trail and on summits.
3. **New, small:** a **heart pickup** (a faceted red heart that spins and bobs, about 0.4 m, under 150
   triangles), with a bigger gold-rimmed version for the heart container. Needs a picture from Christopher,
   or a match to the hearts already drawn in the game's on-screen display.
4. **The teacher**, once Christopher has made the character sheet (prompt in `story.md`).
5. **One upgrade** waiting on Christopher's yes, needed now: **a walkable top on Old Rootback's shell**
   (Amberfall has a stand-in). The windmill sail boards are done.

## 4. Rules for using models in a level

- **The real model wherever one exists.** Grey boxes only for what isn't built yet, and swap them when it is.
- **Reuse before new.** The "also good in" lists are permission. A recolour goes in `variants`, not a new sculpt.
- **Hero pieces once per level** (the mill, the belfry, the Great Tree). Small pieces used by the dozen are
  merged and swayed by `shared/plants.js`.
- **Key items appear only in their home level**, and story characters only where `story.md` puts them.
- **Report the numbers:** every placed model counts toward the level's triangles (under 600,000 drawn at
  once, under 80 draw calls).
