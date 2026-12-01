# Pip the Cartographer: ten epic hand-made levels

A brainstorm for Christopher. Written after reading the repo (branch `level-builder`): `README.md`, `docs/image-prompts.md`, `shared/room.js`, `play.js`, `world.js`, `inkmap.js`, `pieces.js`, `room-format.md`, the models in `src/app.js` (read only, not edited), all the reference art, and the new `tropical_cove_concept.png`.

Compass words used throughout: **north is the top of the map, which is "away from the camera"**. The camera always looks north.

---

## 1. What makes a Pip level "epic"

A Pip level is epic when you can stand at the way in, see three places you want to go, and one of them is far away and high up. Every level below is held to six pillars. **(1) A postcard:** one view, composed on purpose, that sells the place. **(2) A climb:** real up-and-down, cliffs of 12 to 40 metres, not half-metre steps. **(3) A landmark you can see from far away** and then actually reach. **(4) One machine or creature that moves the world** (a mill wheel, a giant tortoise, the wind) so the level has a before and an after. **(5) Layers of density:** big shapes, then medium props, then small ground clutter, like the cove picture. **(6) Secrets that reward looking**, never random poking. The cartographer hook that runs through all ten is **triangulation**: every level has three brass **survey pins** on high points. Pip plants his spyglass on a pin, the camera lifts into a wide view, and that part of the parchment map inks itself in. Sight all three and the pins join into a triangle on the map, the ink blot hiding that sheet's secret is wiped away, and an X appears. Around that sit map fragments (torn corners that show a puzzle's answer), compass puzzles, and moments where the old map is wrong and Pip corrects it. The story is one line: Pip's teacher left a Great Atlas of ten sheets, nine blotted with spilled ink and one completely blank. Pip finishes it.

### Seven facts from the code that shape every level

These are things I measured or read, and each one changes the design.

1. **The camera never sees the sky on flat ground.** It sits 7.5 up and 11 back, looking down about 31 degrees with a 40 degree lens. The top edge of the screen still points 11 degrees downhill and meets flat ground 29 metres past Pip (about 50 on a tall phone screen, where the camera backs off along the same angle). So a postcard needs one of two things: land that rises to the north, or a **camera zone** that drops lower and tilts up. Every level below uses both.
2. **The phone is held upright.** The play screenshots are tall (240 by 360 and up). Tall frames love tall things: waterfalls, towers, trunk climbs, stacked terraces. All ten postcards are composed for a tall screen first.
3. **Fog starts at 26 metres from the camera and is solid by 60** (44 and 102 on the tallest phone screens). A landmark at the far end of a 110 metre room is faint or invisible today. Landmarks need a "seen through fog" switch.
4. **The builder's land tops out at 4.5 metres** (nine half-metre steps). The cove picture needs 30 metre canyon walls. Hand-made levels need smooth sculpted land.
5. **The five magic items are collectable but do nothing yet.** `play.js` adds them to a list and plays the victory pose. The world arc below gives each one a job.
6. **Only the Thornbug exists as a foe in code.** Puffcap, Bramblehog, Glimmerwing, Mosslug, Old Rootback and Bramble the badger exist as reference art only.
7. **There is no sound, no saved journey, no talking characters and no shadow under Pip.** Saving exists only for the builder's world file. A blob shadow matters a lot once there is real jumping.

Good news from the same reading: `world.js` already lays rooms on a grid joined at the edges, and the world arc below fits that grid exactly with no change. The world map already fogs unvisited rooms. The dither fade that hides trees in front of Pip already takes the camera and Pip positions, and the same trick can drive the lantern and the finale's "colour floods in" effect.

---

## 2. The world arc

Ten sheets of the Great Atlas, laid out three wide. It fits `world.js` as it stands: each room touches its neighbours on the grid and has at most one path per edge.

```
                 [10 THE BLANK QUARTER]
                          |
 [7 GALECREST] --- [9 STARWATCH PEAK] --- [8 MERIDIAN VAULT]
       |                  |                      |
 [5 AMBERFALL] --- [4 BRAMBLEWICK] ------ [6 LANTERN DEEP]
       |                  |                      |
 [3 MIRRORMERE] -- [1 WINDMILL RISE] ---- [2 CONCH COVE]
```

| # | Level | Kind | Key item found here | What it opens |
|---|---|---|---|---|
| 1 | Windmill Rise | home, meadow hill, morning | Surveyor's Spyglass (lets Pip use survey pins) | everything |
| 2 | Conch Cove | tropical cove, water machine | Conch Horn | the drawbridge north of the Rise, and later wakes Old Rootback |
| 3 | Mirrormere | still lake, raft, reflections | Thistle Shield | walking through the Cove's waterfall (a back door into Lantern Deep) |
| 4 | Bramblewick | town, afternoon turning to dusk | Ember Acorn (bought from Bramble) | bramble gate west to Amberfall, mine door east to Lantern Deep |
| 5 | Amberfall | giant autumn forest, heights | Gale Feather | the updraft north to Galecrest |
| 6 | Lantern Deep | cave, dark | Glowcap Lantern | the Vault door, which only shows in lantern light |
| 7 | Galecrest | cliff spires above the clouds | Wind Lens | half of the observatory lock |
| 8 | The Meridian Vault | ruin interior, puzzle dungeon | Star Compass | the other half of the observatory lock |
| 9 | Starwatch Peak | snowy mountain, night | Inkwell Quill | the edge of the map |
| 10 | The Blank Quarter | finale, unpainted parchment | (the finished Atlas) | the builder: "your turn" |

**How it flows.** The Rise is safe and teaches walking, jumping and surveying. From there the player picks west or east first (Mirrormere or the Cove), Zelda style. The Cove's horn lowers the drawbridge to the town. Nothing stops a curious player climbing the weir from Mirrormere into Amberfall early, but the ravine there cannot be crossed until the horn wakes Old Rootback. The town is the hub, in the middle of the map, with paths on all four sides. From the town the journey splits again into a west arm (forest, then cliffs) and an east arm (cave, then ruin). Both arms climb onto opposite shoulders of Starwatch Peak, and the two halves of the mountain only join at the top. A gondola down to the town opens from the summit as a shortcut. The climax is level 10.

**How difficulty and wonder build.** Levels 1 to 3 have one idea each and no way to fall far. Level 4 is rest and story. Levels 5 and 6 each add a traversal skill (glide, light). Levels 7 and 8 are the hard ones: one is a physical test (wind and jumps), the other a thinking test (rotating rings). Level 9 is quiet awe with almost no fighting. Level 10 uses every item once and ends by handing the player the builder.

**Threads that tie it together.** From the top of the windmill in level 1 you can already see Starwatch Peak with a tiny glint on its summit, pinned to the north horizon. It stays at the right compass bearing in every outdoor level and gets bigger as you go. The waterfall in the Cove's first view cannot be passed until you come back with the shield. Old Rootback's "hill" is on the Amberfall map before you learn it is alive.

---

## 3. The ten levels

Image prompts are written out once, in full, in section 6. Each level lists the prompt codes it needs (T = texture tile, B = backdrop layer, K = prop kit, H = hero building sheet, C = creature or character sheet). Triangle numbers are budgets to design to, not measurements. "Drawn at once" is the worst single view.

---

### Level 1. Windmill Rise

*Clover Meadow with the Windmill Ridge art. A bright breezy morning at home.*

**Postcard.** Pip stands at his garden gate at the bottom of the screen. Ahead a round green hill climbs in four stone-walled terraces, the dirt path spiralling around it, and the stone windmill with its red cone roof turns on top against white clouds. Laundry flaps beside the cottage. Far behind the mill, small and blue, is a single sharp peak with a glint on it.

**Layout.** Pip starts inside the yard of his map cottage (the wooden map table from the builder's menu is his real table, seen through the open door). The path crosses the creek on a plank bridge, then winds once around the hill, up one terrace at a time: a jump step, a bounce mushroom, a cracked wall in the old sheep pen, a Thornbug turnip patch. The windmill is on top. Three roads lead out: west along the creek, east where the grass thins into sand and the first two palm trees stand, and north to a raised drawbridge over a gorge.

```
~~~~~~~~~~~ gorge ~~~~~~~~~~~~
.............N................
....o........:.........o......
..o.....11111:1111.......o....
.......1122222222211..........
......112233333332211.....p.p.
W==b==112233*M33322111======E.
..~~..1122333333322211....p...
...~~..1122222s2222111........
....~b..111111111111....w.....
.o...~~.......o.....o.........
.[C]*.~~~.........*....o......
..P.....~~~...................
```
P start · C Pip's cottage · M windmill · `*` survey pins · digits = terrace number (each 4 m) · `~` creek · b plank bridge · s scarecrows · w well · p first palms · o oaks · N drawbridge (needs the Conch Horn) · W to Mirrormere · E to Conch Cove

**Landmarks.** The windmill (visible from every square of the room). The far peak with the glint. The raised drawbridge, its two posts standing against the gorge.

**Set pieces and scripted moments.**
- First step out of the gate: the camera, which starts as the existing "map comes to life" swoop from above, settles into the postcard view for two seconds before following Pip.
- At the top, Aunt Vellum (an old barn owl mapmaker who keeps the mill) hands over the Spyglass. Pip uses the first survey pin and the camera lifts and turns slowly through a full circle. This is the only full turn in the game and it shows all three roads out.
- The windmill sails are a ride. Step onto a sail at its lowest point and it carries Pip up to the cap balcony.

**Secrets.**
1. *The sail ride.* The balcony chest holds the first map fragment. Found by noticing the sail tip brushes the ground by a worn patch of dirt.
2. *The scarecrow riddle.* Three scarecrows each point an arm. A sign reads "Where all three point, dig with your blade." Their lines cross on one unmarked square. The hidden item appears when Pip walks there (this already works: `hidden: true`).
3. *The well.* Jump in. A short stone cellar with a cracked wall leads to a chest under the hill.
4. *Tall grass.* Swinging the blade through the long grass on terrace 2 shakes out coins and one sleeping Thornbug.

**Puzzles.** One, and gentle: the bounce mushroom on terrace 2 points the wrong way. Push its log (three sword taps turn it a quarter each) so the bounce lands on terrace 3.

**What Pip maps.** His first sheet. The three pins are the cottage garden wall, the orchard rock and the windmill yard. The old sheet shows the creek running straight. After the second pin, the ink line wriggles into its real bends. That is the first "the map was wrong" moment. The triangle reveals the cellar under the hill.

**Creatures and characters.** Thornbugs (existing model). Aunt Vellum the owl (new). Bramble the badger (existing art) passing through with his pack, selling a heart for coins and saying he lives in Bramblewick "past the bridge nobody can lower".

**New mechanics needed.** Sculpted land with terraces. Survey pins and the map inking itself. One camera zone (the postcard) and one scripted camera turn. A character you can talk to (a speech box). A ride-able turning part (the sail). A pinned far landmark on the horizon. Cut-able grass.

**Assets.**
- *Reused:* `tile_clover_grass_a/b`, `tile_dirt_path`, `tile_cobblestone_a`, `tile_plank_bridge`, pack `tex_stone_side` (terrace walls), pack `tex_water`; `sky_clover_hill`, `far_mountains_meadow_a`, `near_hills_windmill_ridge_a`; the windmill sheets (pack 03 and both environment kits); oak, pine, bush, rock, fence, signpost, bounce mushroom, torch; Thornbug; Bramble sheets; chest and coin.
- *New images:* K0 cartographer's kit, H2 Pip's map cottage, C4 Aunt Vellum, K3 farm kit, B12 pinned far landmarks.
- *Hero models:* windmill with separate sails 9,000 · map cottage 5,000 · drawbridge 1,500 · birch tree 500 (it is in the kit art but not built yet).
- *Triangle budget (about 180,000 in the room, about 150,000 drawn at once):* land and terrace walls 35,000 · windmill 9,000 · cottage 5,000 · trees 42,000 · grass tufts and flowers 30,000 · fences, scarecrows, well, bridge and small props 12,000 · gorge and land outside the room 30,000 · water 2,000 · creatures, characters and Pip 13,000 · treasure 2,000.

**Build difficulty: easy.** Riskiest part: riding the sail (Pip standing on a turning part).

---

### Level 2. Conch Cove

*Tropical cove, built from the new concept picture. Warm, glittering, alive. The level to build first.*

**Postcard.** The concept picture, turned upright. Pip on the sandy bluff at bottom left beside the hanging conch post, palms leaning in from both edges. Grassy terraces with blocky sandstone faces step down to the right. The river winds up the middle of the frame under the stone arch bridge. The watermill sits on the far bank. At the very top the waterfall pours through the great rock arch in the canyon wall, with jungle ridges and blue mountains above it. At first the mill wheel is still and the chimney is cold. When Pip solves the level the wheel turns and the chimney smokes, and the postcard stays that way for good.

**Layout.** Pip comes in from the west onto Lookout Bluff, 16 metres above the river. A sandy path zigzags down four terraces. At the bottom the river runs from the waterfall pool south into a turquoise lagoon. The stone arch bridge crosses to the mill bank. Behind the mill a water-powered lift climbs the east canyon wall to a rim path, which leads west across the top of the arch itself, right over the waterfall. The lagoon has stepping blocks leading toward a hidden beach.

```
##############################
#########/AAAA*AAA\,,,,,,#####
########/   FFF    \####,#####
#######r    FFF     r###L#####
######r   c (pool)S==[M*]#####
#####r       ~~      o  r#####
####r 1111   ~~~    .....r####
###r 22221   ~~~nBc....  qq r#
##r 3332211   ~~~~~~   q   h.#
W 44433221    ~~~~~~~~~T~~~ .#
*c4443322      ~~ lagoon ~~~##
P.4443322       ~~~~~~~~~~~###
##############################
```
P start on Lookout Bluff · c conch posts (three) · digits = terraces (4 is the 16 m bluff, 1 is 4 m) · `~` river and lagoon · A the Great Arch · F waterfall · B stone arch bridge · M watermill, o its wheel · S sluice gate, `==` wooden flume to the wheel · L lift · `,` rim path · `*` survey pins (bluff, mill roof, top of the arch) · q stepping blocks · h Hermit's Strand · T turtle ferry · r, # canyon rock · W to Windmill Rise · the way north is behind the waterfall

**Landmarks.** The waterfall in the arch (the first thing you see and the last thing you reach). The mill wheel. The three conch posts, each a tall silhouette with a pink shell.

**Set pieces and scripted moments.**
- *First conch.* Blow the post on the bluff. A deep note, and the camera cuts for two seconds to the mill, where Odo the otter miller steps out and waves a flag. The player now knows where to go.
- *The cove wakes up.* Open the sluice and clear the log jam. Water races down the flume in a white rush you can follow with the camera, the wheel groans and starts to turn, smoke puffs from the chimney, the lift buckets begin to rise.
- *Over the arch.* On top of the arch the camera swings round to look **south**, back over everything Pip walked: mill, bridge, terraces, the tiny conch post on the bluff. It is the only reverse view in the level, saved for this.
- *The ferry.* The conch at the bridge calls Shellback, a sea turtle with a plank deck on his shell, who swims Pip across the lagoon.

**Secrets.**
1. *Under the mill.* The sluice crank is a toggle. With the water off, the dry mill race is a tunnel under the wheel into the miller's cellar and a chest. Found because the race mouth is plainly visible from the bridge, with a coin glinting inside.
2. *Hermit's Strand.* The stepping blocks stop one jump short. Shellback covers the gap. On the beach the X from the finished triangle marks where to dig (a blade swing on the spot) for a map fragment.
3. *The leaning palm.* One palm leans across terrace 2 like a ramp, as in the picture. Walk up its trunk to a ledge with a chest. Rolling into any upright palm drops coconuts (coins, sometimes a heart).
4. *The sleeping block.* One sandstone block on terrace 3 is a Snapclaw crab. A cracked block behind it hides a shell grotto.
5. *Behind the waterfall.* A sparkle shows through the water. The falls knock Pip back until he holds the Thistle Shield over his head. Behind is a grotto, a chest and the back door to Lantern Deep.

**Puzzles.** A chain of three: find the crank (it is on the west bank, up a side ledge guarded by Thornbugs), clear the jam (three swings, the same rule as a cracked wall), ride the lift. Then a small one on the rim: the three conch posts must be blown in the order low, middle, high (bluff, bridge, arch). Their notes are carved as one, two and three shell marks on a rock by the pool. Doing so opens the giant clam in the pool, which holds the Conch Horn.

**What Pip maps.** Pins on the bluff, the mill's weathervane balcony (reached up a ladder inside the mill, a tiny one-room interior) and the arch. With the water running, the blue ink of the mill race draws itself onto the sheet. The triangle wipes the blot off Hermit's Strand.

**Creatures and characters.** Thornbugs on the terraces. Snapclaw (new): a hermit crab wearing a sandstone block, still until Pip is close, then scuttles sideways and pinches; hit it from behind. Shellback the ferry turtle (new, friendly). Odo the otter miller (new). Bramble the badger resting on the bridge.

**New mechanics needed.** Sculpted land and blocky cliff faces. A vista camera zone, a cut-away shot and a reversed camera zone. Flowing river water that pushes, a waterfall sheet with spray, a turning wheel. Switches that change the room and stay changed (sluice on or off). A lift and a ferry Pip can stand on. Conch posts. Survey pins on hand-made land. Palms drawn in bulk and swaying. Landmarks drawn through the fog. A dig spot. Sound for the horn (with a visible ring of sound too, in case the phone is muted).

**Assets.**
- *Reused:* `tile_clover_grass_a/b` (terrace tops), `tile_cobblestone_a/b` (bridge deck, mill yard), `tile_plank_bridge` (jetty, flume, lift), pack `tex_water` (already turquoise), pack `tex_stone_side` and `tex_stone_top` (mill walls, bridge), `sky_clover_hill_b`, `far_mountains_blue_a`; rock, bush, fence, signpost, torch; Thornbug; Bramble; chest, coin; the splash, dust and sparkle effect frames.
- *New images:* T1 beach sand, T2 sandstone block wall, T3 wet shore sand, T4 terracotta roof, T5 cream plaster wall, B1 jungle canyon near layer, B2 jungle ridge middle layer, K1 tropical plant kit, K2 cove structures kit, H1 watermill sheet, C1 Odo, C2 Snapclaw, C3 Shellback, K0 cartographer's kit.
- *Hero models:* watermill 8,000 (wheel a separate 1,200) · Great Arch and canyon wall 45,000 · stone arch bridge 1,500 · coconut palm 350 · leaning palm 400 · conch post 300 · bucket lift 800 · sluice and flume 1,200 · giant clam 600.
- *Triangle budget (about 295,000 in the room; about 260,000 drawn at the postcard, about 120,000 while walking):* ground 22,000 · terrace block faces 85,000 · canyon wall and arch 45,000 · water, falls and foam 4,000 · 60 palms 21,000 · ferns, hibiscus and grass tufts 36,000 · mill, bridge, lift, flume, jetty, posts 14,000 · stepping blocks and rocks 8,000 · jungle slopes outside the room 40,000 · creatures, characters and Pip 16,000 · treasure and effects 4,000.

**Build difficulty: medium.** Riskiest part: making the blocky sandstone terraces look as rich as the picture without spending the whole budget on them. Fallback: detailed blocks only within 40 metres of a path, plain textured faces beyond.

---

### Level 3. Mirrormere

*Mirror Creek wetlands. A windless misty morning. The calm one.*

**Postcard.** Pip on a plank jetty with a raft tied beside him. The lake is perfectly flat and reflects everything: willows, clouds, Pip. In the middle a stone bell tower leans half sunk, its top broken off. In the water below it, the tower's reflection stands straight and whole, with a lit window.

**Layout.** Pip arrives from the east onto a boardwalk through tall reeds where Mosslugs block the planks. The jetty opens onto the mere. By raft he reaches Willow Isle, the Sunken Belfry and three sounding buoys. In the south-west shallows is a field of lily pads around the Frog Choir stone. In the north-west the lake spills in over Heron's Weir, and a fish ladder beside it climbs north out of the room. Orange leaves drift down the weir from the forest above.

```
#####N########################
###=WEIR=##........oo.........
..~~~~~~~~~~~.......o..,,,....
.~~~~*~~~~~~~~~~~..,,,,,..m...
~~~~~~~~~(I)~~~~~~~,,.m.......
~~~H~~~~~~~~~~~~~*~~jj,,,,,,,E
~~~~~~~[T]~~~~~~~~~~R.....P...
.~~~~~~~~~~~~~~~~~~~..,,m.....
..~~llll~~~~~~~*~~~...,,......
...llFll~~~~~~~~~....rrrr.....
....lll....~~~~....rrrrrr.....
```
P start · `,` boardwalk · r reeds · m Mosslugs · j jetty · R raft · `~` the mere · I Willow Isle · T Sunken Belfry · `*` sounding buoys (the survey pins) · H heron statue · l lily pads · F Frog Choir stone · N fish ladder to Amberfall · E to Windmill Rise

**Landmarks.** The leaning belfry. The great willow on its island. The white line of the weir.

**Set pieces and scripted moments.**
- *The bell.* Strike the bell on the buoy beside the tower. A ring spreads across the water and for 25 seconds the world flips to match the reflection: the tower stands whole, stepping stones rise, a chest appears on Willow Isle. Then it ripples back.
- *The whole tower.* During a flip, Pip runs up the belfry's inside stair (a side-on camera zone, the tower cut open like a doll's house) to the top room that only exists in the reflection. The Thistle Shield is there. If time runs out he is set gently back on the raft.
- *The raft.* Pip poles it by tapping the water. Slow currents, shown as drifting leaf lines, carry it between islands.

**Secrets.**
1. *The chest that is not there.* The reflection of Willow Isle shows a chest under the tree. The isle does not. Ring the bell and it is real.
2. *The heron.* The stone heron faces left. Its reflection faces right. Hit it until they match and a sluice in the weir opens onto a chest.
3. *The causeway.* See mapping, below.
4. *Follow the moth.* A Glimmerwing in the reeds flees when seen, always toward a gap in the reeds with a hidden plank path.

**Puzzles.** The Frog Choir: four frogs sit on pads north, east, south and west of the stone and croak in a fixed order. Hop the pads in that order (pads sink slowly, so keep moving) and the stone opens. The order is also drawn on the map fragment from the Rise, so a player who found that is rewarded.

**What Pip maps.** The pins here are **sounding buoys** on the water. At each one Pip drops a weighted line and the sheet draws depth rings, like a real sea chart. Join all three and the rings show a pale shallow line from Willow Isle to the belfry door. From then on the causeway is visible in the world as lighter water, and Pip can wade it. Mapping the lake changes what you can see in it.

**Creatures and characters.** Mosslug (existing art): a slow tank that fills a boardwalk; hit its soft front or lure it off the planks. Pondskater (new): skates on the water and bumps the raft. Glimmerwing (existing art). Fennimore the frog fisher (new) on the jetty, who explains the raft and buys fish-shaped coins. Thornbugs on dry ground.

**New mechanics needed.** The old PlayStation reflection trick: upside-down copies of the landmark models under see-through water (no second render of the scene). Two versions of the room that swap on a timer. A raft with currents. Shallow water Pip can wade and deep water he cannot. Sinking lily pads. Mist as drifting see-through sheets. A side-on camera zone inside the tower.

**Assets.**
- *Reused:* `tile_mossy_creekbank`, `tile_plank_bridge_b`, `tile_clover_grass_b`, pack `tex_water`, pack `tex_stone_side`; `sky_clover_hill_c`, `far_mountains_meadow_b`, `near_hills_mirror_creek` and `_b`; pack 04 `reeds` and `lilypad` pictures as paint sources; oak, bush, rock, signpost; Mosslug and Glimmerwing sheets; Thornbug.
- *New images:* T6 still mere water, T7 pebbly shallows, K4 wetland kit, H3 Sunken Belfry, C5 Pondskater, C6 Fennimore, B3 mist wisps.
- *Hero models:* Sunken Belfry 12,000 (plus its mirrored copy) · weeping willow 2,400 · raft 500 · bell buoy 400 · heron statue 700 · weir and fish ladder 25,000 · Mosslug 1,500 · Glimmerwing 700.
- *Triangle budget (about 230,000):* ground and lake bed 22,000 · reed beds 24,000 · 14 willows 34,000 · other trees 18,000 · belfry 12,000 · mirrored copies 21,000 · boardwalks, jetty, raft, buoys, statue 14,000 · lily pads 4,500 · weir rockwork 25,000 · water and mist 2,000 · land outside 30,000 · creatures and Pip 17,000 · treasure and effects 5,000.

**Build difficulty: medium.** Riskiest part: the raft feeling good under a thumb. Fallback: the raft rides fixed lanes between docks, like a ferry, and Pip only chooses the lane.

---

### Level 4. Bramblewick

*Amber Woods. A town in the autumn forest, late afternoon turning to dusk. The hub.*

**Postcard.** Pip steps off a covered timber bridge onto a cobbled green. Strings of unlit paper lanterns criss-cross overhead. Straight ahead, filling the top two thirds of the tall screen, is the Guildhall Oak: a colossal dead tree turned into a hall, round windows glowing up its trunk, a bell loft in its broken crown. Stump houses with shingle hats smoke around the green, and orange leaves fall the whole time.

**Layout.** In from the south over the covered bridge. The green is the middle: bonfire stack, market stalls, well, notice board. Stump houses ring it. Bramble's shop is on the west side, the inn on the east, the Guildhall Oak at the north. Roads leave west (blocked by a wall of brambles), east (a barred mine door with a cold brazier) and north (the Guild's gate, opened after the festival).

```
..............N...............
....o.....[gate]......o.......
.o.....h......h....h.....o....
....h....._________......h....
W=====...|  (G)*  |...........
....h....|_________|...=====E.
..........l..l..l.......h.[m].
.....h..l..(fire)..l..........
..[B]*.....l..l..l.....w..h...
.........stalls......[I]*.....
...h........|.............o...
~~~~~~~~~~[===]~~~~~~~~~~~~~~~
..............S...............
```
G Guildhall Oak · h stump houses · B Bramble's shop · I inn · l festival lanterns · w well · m mine door · `[===]` covered bridge over the leaf ravine `~` · `*` survey pins (shop roof, inn roof, bell loft) · W to Amberfall · E to Lantern Deep · N to Starwatch Peak · S to Windmill Rise

**Landmarks.** The Guildhall Oak. The bonfire stack. The covered bridge with its lantern at each end.

**Set pieces and scripted moments.**
- *The Lantern Festival.* Pip buys the Ember Acorn from Bramble and lights the eight lanterns by throwing it. With each one the sky slides a step from amber toward purple dusk (both skies already exist). On the eighth the bonfire catches, the villagers gather, fireworks go up behind the Oak, and the Guildmaster unlocks the north gate.
- *The floor map.* The Guildhall's ground floor is one huge painted map of the world. Rooms Pip has triangulated are in colour. The north edge is bare boards. This is the world map screen, made into a place.
- *Closing time.* Characters keep simple routines: the baker carries trays to her stall, the rabbit twins chase each other, the toad sweeps the inn step. After the festival they stand in new spots and say new things.

**Secrets.**
1. *The well.* Down it is a root tunnel that comes up behind Bramble's counter, beside a chest he "forgot".
2. *The weathervane.* A rhyme on the notice board: "When the cock looks to the setting sun, the acorn falls." Climb the inn roof by the crate stack and the awning (awnings bounce like mushrooms), turn the weathervane to face west, and a chest drops from the Oak's branches.
3. *The toad's cellar.* A cracked stump wall behind the inn hides his mushroom cellar and a tame Puffcap.
4. *Hide and seek.* The rabbit twins and three friends hide around town. Each one found is marked on the sheet. Find all five for a map fragment.

**Puzzles.** Four of the lanterns are easy throws. Two hang high (get on a roof). One is behind the stalls (the throw must bounce off a shop sign). One is inside the Guildhall bell loft (reach the third survey pin first). A three-step trade: fish from Fennimore for the baker's pie, pie for the mole's spare lamp oil, oil to Bramble for a discount.

**What Pip maps.** The Guild's entrance exam is to triangulate the town from three roofs. Passing makes Pip a Journeyman and adds a new ink layer to every sheet: dotted footpaths between places he has walked.

**Creatures and characters.** No foes in town. Bramble the badger (existing art) at home behind his counter. New: the Guildmaster (an elderly stag in a waistcoat), a hedgehog baker, rabbit twins, a mole miner called Digby by the mine door, a toad innkeeper, a squirrel post-runner. About fourteen villagers on screen at most.

**New mechanics needed.** Characters with speech boxes, simple daily routines and story flags. A shop screen. Doors into small interiors shown with the near wall cut away. Throwing the Ember Acorn in an arc. The sky and light blending from afternoon to dusk. Glowing lantern strings. Falling leaves. Fireworks.

**Assets.**
- *Reused:* `tile_autumn_leaves`, `tile_cobblestone_a/b`, `tile_dirt_path_b`, `tile_plank_bridge` (floors and bridge); `sky_amber_woods_a` blending to `sky_glowcap_dusk_a`; `far_mountains_amber_woods`, `near_hills_amber_woods_a/b`; oak (repainted amber in code), bush, fence, signpost, torch, bounce mushroom (as awnings); Bramble sheets; Puffcap sheet; chest, coin; fire-burst effect frames.
- *New images:* T8 wooden shingles, T9 giant bark wall, T10 bookshelf wall, K5 village kit, H4 Guildhall Oak, C7 villagers sheet A, C8 villagers sheet B, C14 the Guildmaster.
- *Hero models:* Guildhall Oak outside 45,000 and inside 60,000 · stump house 6,000 (three variants) · covered bridge 8,000 · market stall 1,200 · lantern post and string 400 · villager 1,500 to 2,000 each · Bramble 2,000.
- *Triangle budget (about 410,000 in the room; about 330,000 drawn outdoors, since interiors are only drawn when Pip is inside):* ground, ravine, steps 40,000 · Guildhall Oak outside 45,000 · ten stump houses 60,000 · covered bridge 8,000 · stalls, well, crates, benches 25,000 · lantern strings 8,000 · amber trees 34,000 · bushes and leaf piles 20,000 · interiors 60,000 · villagers 25,000 · Pip 5,000 · forest ring outside 60,000 · fences and signs 10,000 · fireworks and treasure 10,000.

**Build difficulty: hard.** Riskiest part: scope. Talking, shopping, routines and interiors are four new systems at once. Build the town last of the first five and keep every villager to three lines.

---

### Level 5. Amberfall

*Amber Woods, the deep part. A golden cathedral of giant trees. Heights.*

**Postcard.** A side-on view. Pip is small on a rope bridge between two trunks as wide as houses. Shelf fungus steps spiral up the nearer trunk out of the top of the screen. Shafts of light slant through. Far below, a mossy hill with an oak on it is slowly walking.

**Layout.** In from the east through the burnt bramble gate (or from the south, up the weir from Mirrormere). The forest floor is a maze of bramble walls and Bramblehog dens. A ravine cuts the room in half, and across the path lies a round mossy hill with an oak on top. North of the ravine stands the Great Amber Tree. Its spiral of fungus steps, a hollow trunk section and three rope bridges lead to the crown, above the whole canopy.

```
..............N (updraft).....
.....T.....((((*))))....T.....
........T..(( GAT ))..........
..T........((  ^  ))....T.....
.......===== bridge ===T......
..T..*......T.......b.........
vvvvvvvvvvvv ravine vvRvvvvvvv
....T....xxxx......b.....T....
.T......xx..xx...T.....xxx...E
....*...x.hh.x.......xxx......
..T.....xxxxxx...T............
.........T.....S..............
```
GAT the Great Amber Tree, pin on its crown · T colossal trunks · x bramble walls · hh Bramblehog den · R Old Rootback asleep across the ravine `v` · b his stopping places · `=` rope bridges · `*` survey pins · N the updraft to Galecrest · E to Bramblewick · S to Mirrormere

**Landmarks.** The Great Amber Tree, its crown glowing gold above everything. Old Rootback's oak, which moves. The rope bridges, seen from below as dark lines against the light.

**Set pieces and scripted moments.**
- *The hill stands up.* The path runs straight over the mossy hill. Blow the Conch Horn on top of it. The ground shakes, the camera pulls back, and the hill rises on four bark legs: it is Old Rootback, the giant tortoise from the reference art, and Pip is on his shell.
- *The grumpy ride.* He is cross because three Bramblehogs nest in his oak. He stomps (jump the ground rings) while Pip chases them off his shell. Nobody is hurt, and he becomes a friend.
- *Rootback's Round.* From then on he walks a slow loop with three stops. His shell is 8 metres up, the only way onto the ravine's far ledge, the lowest branch of the Great Tree and a hidden hollow. The horn calls him to the nearest stop, like calling a lift.
- *The leap.* At the crown, with the Gale Feather from the Glimmerwing nest, Pip jumps into a column of rising leaves and is carried north out of the room.

**Secrets.**
1. *The door in the oak.* Rootback's own tree has a tiny door, reachable only at the stop where he kneels to drink. A chest is inside.
2. *The leaf pile.* Jump off the middle rope bridge into the biggest leaf pile below. It bursts and uncovers a trapdoor.
3. *Hollow bark.* One giant trunk has a paler patch. Three swings and it breaks into a squirrel's hoard.
4. *The falling acorn.* An acorn drops and rolls every 20 seconds, always to the same root. Follow it.

**Puzzles.** Bramblehogs charge in a straight line and smash bramble walls. Stand in front of a wall, wait for the squint and the foot-stamp, roll aside. Three walls need this, and one needs a charge aimed through two walls in a row.

**What Pip maps.** The old sheet shows a hill across the path. After the ride, the ink hill is crossed out and a dotted loop labelled "Rootback's Round" is drawn, with his three stops. Pins are on the ravine lip, a mid-height branch and the crown. The triangle reveals the hidden hollow.

**Creatures and characters.** Bramblehog (existing art, including the rolled-up ball pose). Glimmerwing (existing art) nesting in the crown. Thornbugs. Old Rootback (existing art, both sheets).

**New mechanics needed.** A giant walking creature Pip can stand on, following a set path with stops. A side-on camera zone for the trunk climb. Rope bridges that sag and sway. Vine ladders. Foes that break scenery. Light shafts. The Gale Feather: a second jump in the air and a slow glide, lifted by updrafts.

**Assets.**
- *Reused:* `tile_autumn_leaves`, `tile_dirt_path`, `tile_plank_bridge`; `sky_amber_woods_b`, `far_mountains_amber_woods_b`, `near_hills_amber_woods_a`; oak repainted amber, bush, rock; `old_rootback` and `old_rootback_b`; Bramblehog and Glimmerwing sheets; Thornbug; Gale Feather sheets; wind-swirl effect frames.
- *New images:* T9 giant bark wall (shared with the town), K7 giant-forest kit, B5 tree-trunk colonnade layer.
- *Hero models:* Great Amber Tree 70,000 · giant trunk 5,000 · Old Rootback 8,000 in rigid parts (shell and oak 5,000, legs, head and tail 3,000) · rope bridge 1,200 · Bramblehog 900.
- *Triangle budget (about 430,000; about 300,000 drawn at once):* ground and ravine 45,000 · Great Amber Tree 70,000 · nine giant trunks 45,000 · canopy overhead 40,000 · amber oaks 47,000 · bramble walls 30,000 · bridges, vines, fungus 19,000 · Old Rootback 8,000 · leaf piles and ferns 40,000 · forest outside 60,000 · creatures and Pip 17,000 · effects and treasure 8,000.

**Build difficulty: hard.** Riskiest part: Pip standing on a creature that walks. Plan: his shell top is treated as one flat moving floor, and Pip is carried by it.

---

### Level 6. Lantern Deep

*Glowcap Hollow, underground. Dark, hushed, teal light. Wonder more than fear.*

**Postcard.** Pip on a rock ledge, holding the Glowcap Lantern up. Below him a huge cavern opens: a still lake glowing teal from underneath, a trail of giant mushrooms crossing it like stepping stones, each cap as wide as a room, and at the far side a single shaft of moonlight falling from a hole in the roof onto a rock island with a great round door. Moths drift like sparks.

**Layout.** Two ways in. From the town's mine door on the west, a mine-cart track runs down into the dark. From the Cove on the south, a wet grotto behind the waterfall. Both reach the mushroom grove on the east side, where the lantern sits on a pedestal in plain view, lit, the one bright thing. With it Pip crosses the lake on the giant glowcaps to the moonlit island and the Vault door.

```
##############N###############
###########[VAULT]############
####......##(isle)##....######
###..c*....~~~~~~~~~.....#####
W==\\....~~~G~~G~~~~~..E.....#
###.\\..~~~~~G~~~G~~~.....####
####.\\==~~G~~~~~~~~~..ppp.###
###...\\...~~~~~~~~...pp*pp.##
##..k..\\=====.........ppp..##
###.....#######....g.....#####
#####..*####(grotto)##########
##############S###############
```
`==` and `\\` the mine-cart track · G giant glowcaps over the lake `~` · isle with the moonbeam and the Vault door · E Echo Chamber · p Puffcap grove (the lantern is at its centre) · `*` echo stones (the survey pins) · k crystal gallery · g Grandcap · c Digby's broken cart · W to Bramblewick · S to Conch Cove · N to the Meridian Vault

**Landmarks.** The moonbeam, visible from almost anywhere as a pale bar in the black. The glow of the lake. The lantern's own teal dot, seen from the cart ride before you can reach it.

**Set pieces and scripted moments.**
- *The cart ride.* Twenty seconds on rails, the camera switching between fixed angles as the cart swoops out over the lake. At two forks Pip leans left or right.
- *Waking the path.* A lantern pulse (tap the lantern button) wakes sleeping glowcaps for ten seconds. They light up one after another across the lake and become bouncy.
- *The door that is not there.* On the island the wall is bare rock until the lantern comes close. Then lines of glowing ink spread out and draw the door.

**Secrets.**
1. *The second fork.* Leaning right at the second fork ends at a walled-off siding with a chest.
2. *The unseen bridge.* A ledge chest across a gap, no way over. Lantern light shows a stone bridge that was there all along.
3. *Follow the moth.* A Glimmerwing flees into what looks like solid wall. It is a curtain of hanging roots.
4. *Grandcap.* One "giant glowcap" on the shore has eyes. It is a sleeping Puffcap four times normal size, sitting on a chest. Fight it, or light the brazier beside it with the Ember Acorn and it shuffles off to get warm.
5. *The grotto chest,* on the Cove side, for players who came the wet way.

**Puzzles.** The Echo Chamber: blow the Conch Horn. Rings of light run along the walls and meet at one spot, a cracked wall. The crystal gallery: three crystals each glow one colour when lit by the lantern, and must be lit in the order shown by three coloured mushrooms at the entrance.

**What Pip maps.** This sheet starts solid black. As Pip walks with the lantern, the lit ground is painted onto the map behind him, so the map is a record of where he has been. The pins here are **echo stones**: blow the horn at one and a ring sweeps out across the map, drawing the cave walls it touches, like sonar. Three echoes complete the outline and show one chamber no path leads to.

**Creatures and characters.** Puffcap (existing art): lobs spore clouds that slow Pip; block with the shield or roll through. Glimmerwing (existing art): flees and calls others, and works as a guide. Mosslug. Grandcap (the Puffcap art, scaled up, no new picture needed). Digby the mole, stuck with a broken cart, who fixes the track switch if Pip brings his wheel.

**New mechanics needed.** Real darkness, with a lit circle around Pip that grows with the lantern. Things that only exist inside the lantern's circle. Glowing materials. A cart on rails with fixed camera cuts. Caves built with no roof (the camera looks down in, with dark hanging rock in front that fades like the trees do). The map painting itself where Pip walks. The echo ring.

**Assets.**
- *Reused:* `tile_mushroom_soil_a/b`; `sky_glowcap_dusk_b` (seen only through the roof hole and at the mine mouth), `far_mountains_glowcap_hollow`, `near_hills_glowcap_hollow`; bounce mushroom, torch, rock; Puffcap, Glimmerwing, Mosslug sheets; `glowcap_lantern` sheet; the teal lantern-pulse effect frames; chest, coin.
- *New images:* T11 cave rock wall, T12 wet cave floor, T13 glowing lake water, K6 cave kit, B4 cavern wall layer.
- *Hero models:* giant glowcap 1,500 · Vault door island 15,000 · mine cart 600 · track and trestles 25,000 for 300 m · Puffcap 800 · Grandcap 2,500 · waterfall grotto 15,000.
- *Triangle budget (about 350,000 in the room, but only about 120,000 drawn at once, because the dark hides everything past 40 m):* cave floor on several levels 50,000 · cave walls 110,000 · 24 giant glowcaps 36,000 · small glowcap clusters 24,000 · stalagmites and stalactites 30,000 · crystals 8,000 · track and cart 25,600 · lake and falls 3,000 · island and door 15,000 · grotto 15,000 · creatures, Digby and Pip 26,000 · effects and treasure 8,000.

**Build difficulty: medium to hard.** Riskiest part: dark that still reads on a phone screen outdoors. Rule: nothing is ever fully black. The dark is deep blue, and paths have a faint rim of glowing moss.

---

### Level 7. Galecrest

*Windmill Ridge, far above it. Bright, loud wind, clouds below your feet. The physical test.*

**Postcard.** Pip mid-way across a rope bridge strung between two grass-capped rock spires. Below the bridge is nothing but a slow white sea of cloud. Up the screen, spire after spire steps higher, each with a small windmill, kites and flags all streaming the same way, and on the tallest stands the Weathercock Mill with six sails.

**Layout.** The updraft from Amberfall sets Pip down on the lowest spire. Seven spires climb in a zigzag. The second holds the Kitewrights' camp. The fourth holds the Wind Shrine, a giant weathervane Pip can turn. The seventh holds the Weathercock Mill and the Wind Lens. From its top a long glide east leaves the room toward Starwatch Peak, which now fills a quarter of the horizon.

```
 ' ' ' ' ' ' ' ' ' ' ' ' ' ' '
 ' ' ' ' (7 MILL *)------->  E
 ' ' ' ' ' ' | ' ' ' ' ' ' ' '
 ' (5)=====(6) ' ' ' ' ' ' ' '
 ' ' | ' ' ' ' ' ' (x) ' ' ' '
 ' ' | ' (4 SHRINE *) ' ' ' ' '
 ' (3)====/ ' ' \ ' ' ' ' ' ' '
 ' ' ' ' ' ' ' ' (2 camp) ' ' '
 ' ' ' ' ' ' ' ' / ' ' ' ' ' ' '
 ' ' ' (1 *)====/ ' ' ' ' ' ' '
 ' ' ' ' S ' ' ' ' ' ' ' ' ' ' '
```
`'` cloud sea · (1) to (7) spires in climbing order · `=` rope bridges · `|` `/` `\` kite lines and wind bridges · `*` survey pins · x the hidden lower spire · S arrive from Amberfall · E glide to Starwatch Peak

**Landmarks.** The Weathercock Mill. The weathervane at the shrine, as tall as a house. Starwatch Peak to the east.

**Set pieces and scripted moments.**
- *Turning the wind.* Pip pushes the shrine's weathervane to one of four compass points. The whole level answers: every flag, kite and blade of grass swings round, different windmills start turning, plank bridges driven by those mills slide out or pull back, and updrafts move.
- *Kite lines.* Grab a kite's line and ride it across a gap.
- *The gust.* On the knife ridge between spires 5 and 6, gusts come every six seconds, shown first as white streaks. Raise the Thistle Shield to brace, or be pushed off. Falling is never death: Pip drops into the cloud and is set back on the last solid ledge with a puff.
- *The long glide.* The exit is a glide of nearly a minute with the camera pulled far back.

**Secrets.**
1. *The spire under the clouds.* See mapping, below.
2. *The lost kite.* A red kite is snagged on a lone pinnacle. Glide to it with the wind set south and bring it to the kite-maker's kid for a map fragment.
3. *The nest.* With the wind set west, an updraft appears beside spire 3 and lifts Pip to a huge empty nest holding a chest.
4. *The lone mill.* With the wind set north, a bridge slides out to a small windmill with a locked door, which opens to a sword swing on its bell.

**Puzzles.** The wind compass is the puzzle. Reaching spire 5 needs east wind, the ridge is only safe in a south wind, and the mill's door bridge needs west. Carved arrows at each bridge show which wind drives it.

**What Pip maps.** Pins on spires 1, 4 and 7. Each survey also draws the wind as arrows on the sheet for the current setting, which doubles as the hint system. The triangle makes the clouds part for good over one patch, uncovering a low spire with a ruined shrine and the fragment that explains the Vault's rings.

**Creatures and characters.** Gustling (new): a round puffed-up bird that blows Pip backward; brace with the shield and hit it when it runs out of breath. Thornbugs repainted slate grey. Glimmerwings riding the updrafts. The Kitewrights (new): mountain goats in scarves who make kites and give directions.

**New mechanics needed.** Wind as a force with a direction, gusts, and everything loose leaning with it. One switch with four settings that drives many objects. Gliding and updrafts. Kite-line rides. A cloud floor and "put back on the last safe ledge". A shadow under Pip (essential here for judging jumps). The shield as a brace.

**Assets.**
- *Reused:* the windmill sheets, `tile_clover_grass_a`, pack `tex_cliff` (spire faces), `tile_cobblestone_b`, `tile_plank_bridge`; `sky_windmill_ridge`, `far_mountains_windmill_ridge_a/b`, `near_hills_windmill_ridge_b`; pine, rock, fence, signpost; Thornbug; Glimmerwing; `thistle_shield` sheets; wind-swirl effect frames.
- *New images:* T14 pale banded cliff rock, B6 cloud sea layer, K8 ridge kit, C9 Gustling, C10 Kitewright goat, B12 pinned far landmarks.
- *Hero models:* rock spire 22,000 each (seven, three shapes turned and scaled) · Weathercock Mill 14,000 · small windmill 3,000 · Wind Shrine weathervane 2,500 · rope bridge 1,200 · kite 150 · Gustling 700.
- *Triangle budget (about 305,000; about 220,000 drawn at once):* seven spires 154,000 · Weathercock Mill 14,000 · six small windmills 18,000 · bridges, kites, flags, shrine 20,000 · wind-bent pines 18,000 · grass tufts 30,000 · cloud sea 1,000 · far spires 20,000 · creatures, Kitewrights and Pip 26,000 · effects and treasure 6,000.

**Build difficulty: hard.** Riskiest part: judging jumps and glides from a fixed camera. Helps: the shadow, wide landing spots, and the camera rising a little whenever Pip is in the air.

---

### Level 8. The Meridian Vault

*An ancient ruin, indoors. Stone, brass and slow dust in shafts of light. The thinking test.*

**Postcard.** Pip walks out of a dark doorway into a round hall 40 metres across. The floor is one enormous compass rose inlaid in brass, made of three rings that can turn. Four tall doorways stand at north, east, south and west, each guarded by a stone animal holding a surveying tool. Overhead hangs a brass model of the sun and moons, and light falls through the dome in bars.

**Layout.** In from the south (the lantern door in Lantern Deep) through the Antechamber, where the floor is missing and the lantern shows the real path. Then the Rotunda. West is the Hall of Winds, east the Hall of Tides, north the Star Chamber. Under the Rotunda are the gearworks. An upper gallery circles the Rotunda and leads out west onto the mountainside. The building is itself a map: seen from above, its halls sit where the levels sit on the world map, and each hall borrows that level's idea (the Hall of Tides has a small waterwheel and sand on its floor).

```
##############################
###########[ STAR  ]##########
###########[CHAMBER]##########
##############||##############
####[HALL ]##/--\##[HALL ]####
W===[ OF  ]=( *O )=[ OF  ]####
####[WINDS]##\--/##[TIDES]####
##############||##############
#########[ANTECHAMBER]########
##############||##############
##############S###############
```
O the Rotunda with its three rings · `*` survey pins (one on each ring, so they move) · the gearworks lie under the Rotunda · W upper gallery door to Starwatch Peak · S from Lantern Deep

**Landmarks.** Indoors, the landmarks are the four doorway statues (fox, tortoise, owl, otter) and the hanging brass sun, visible from every hall through its doorway.

**Set pieces and scripted moments.**
- *First turn.* Pull the first crank and the middle ring grinds a quarter turn with Pip standing on it. Dust falls from the dome.
- *The light on the model.* In the Star Chamber a beam of light, steered by two mirrors, lands on a small stone model of the mountains and picks out one peak. The Star Compass rises from the floor.
- *The Gnomon.* Taking the compass wakes the Vault's keeper, a stone sundial that walks. Its long shadow sweeps the Rotunda floor like a clock hand and Pip must not stand in it. Light the four braziers with the Ember Acorn, one each time the shadow passes, and with no shadow left it sits down and goes back to sleep.

**Secrets.**
1. *The painted door.* A door painted on a wall, obviously fake. In lantern light it has a real handle.
2. *The wrong answer.* The back of a map fragment shows a ring setting that is not the solution. Set it, and a bridge lines up to a treasury.
3. *The liar.* An inscription says "Three point true. The liar guards the gold." One statue's tool points the wrong compass way. The cracked wall is behind that one.
4. *The spare weight.* A fourth pressure plate in the gearworks, off the route. Park a Mosslug on it.

**Puzzles.** The rings: each ring carries bridge pieces, and the three cranks are in the three wings, so each wing must be finished to earn a turn. The Hall of Tides: raise the water once to float a walkway. The Hall of Winds: fans blow Pip across gaps (glide with the feather, or use the slower path of moving blocks). The gearworks: Mosslugs follow lantern light, slowly, and are heavy enough to hold down plates. A reset lever by the south door puts every ring and plate back, so the level can never be stuck.

**What Pip maps.** The Vault's sheet is found, not surveyed: four torn quarters, one per wing and one in the gearworks. Pip fits them together on the map table by turning and sliding the pieces, and the joined sheet shows the ring solution. The three pins sit on the rings themselves, so the triangle on the map changes shape as the rings turn. When the triangle on the sheet matches the one carved over the north door, a fifth door opens in the floor.

**Creatures and characters.** Mosslugs (as tools as much as foes). Thornbugs. Puffcaps in the damp Hall of Tides. The Gnomon (new). No one to talk to: the stillness is the mood.

**New mechanics needed.** Camera zones in every hall, with a high steep view in the Rotunda so the compass rose reads. Big turning floors Pip can stand on. Pressure plates and weights. A light beam bounced by mirrors. The lantern showing hidden things. The piece-fitting screen on the map table. A simple pattern boss. Indoor lighting from braziers with no sun.

**Assets.**
- *Reused:* pack `tex_stone_side` and `tex_stone_top`, `tile_cobblestone_a/b`; every dungeon piece the builder already has (walls, low walls, cracked walls, spikes, chests, torches); Mosslug and Puffcap sheets; Thornbug; `star_compass_a/b`; the pedestal from `findables_a`.
- *New images:* T15 brass-inlaid floor, T16 carved glyph wall, K9 vault kit, C11 the Gnomon.
- *Hero models:* Rotunda (rings, columns, dome ribs) 90,000 · four surveyor statues 5,000 each · hanging brass sun 8,000 · the Gnomon 6,000 · great door 2,000.
- *Triangle budget (about 350,000 in the room; about 150,000 drawn at once, since only the Rotunda and one hall are ever in view):* Rotunda 90,000 · four wings 140,000 · gearworks 30,000 · statues 20,000 · brass sun 8,000 · doors, braziers, mirrors, plates 20,000 · Gnomon 6,000 · creatures and Pip 17,000 · gallery and cliff door 15,000 · dust, light shafts, treasure 6,000.

**Build difficulty: hard.** Riskiest part: the rings. Turning floors with bridges on them are where puzzles break. The reset lever and an automatic test that tries every ring setting are part of the job.

---

### Level 9. Starwatch Peak

*A snowy mountain at night. Silent, blue, enormous sky, small warm lights. Quiet awe.*

**Postcard.** Pip climbs a snowy zigzag, a line of his own footprints behind him. Up the screen: a ledge of tents around a campfire, then the brass dome of an observatory with a bright slit, then a sky packed with stars and a green ribbon of aurora. Down in the bottom corner, tiny and warm, are the lantern lights of Bramblewick.

**Layout.** Two ways in that do not meet at first: the west ledge (from the Galecrest glide) and the east ledge (from the Vault's gallery). Each climbs its own side past a star-stone to the Stargazers' Camp on the middle ledge. The west side crosses a frozen tarn. From the camp one path zigzags to the observatory. Beyond it is the Last Cairn and a stair going down into white. A gondola at the camp drops south to the town once Pip starts it from up here.

```
..............N...............
...........(cairn)............
.........../^^^^^\............
........../ [OBS*] \..........
........./  zigzag  \.........
......../.....c......\........
W=ledge/..*..camp..t..\ledge=E
....../....tents.......\......
...../...iiii...........\.....
..../...iiTARNi....g.....\....
.../.....iiii......|......\...
...........*.......|..........
..............S (gondola).....
```
OBS the observatory · c campfire · t big telescope · i ice of the frozen tarn · g gondola station and its cable · `*` star-stones (the survey pins; the third is under the dome) · cairn the Last Cairn · W from Galecrest · E from the Vault · S gondola to Bramblewick · N to the Blank Quarter

**Landmarks.** The lit dome. The campfire. The aurora. Looking back: the lights of the town, the pale spires of Galecrest, the faint glow of the Cove.

**Set pieces and scripted moments.**
- *Looking up.* At each star-stone the camera tilts all the way up until the screen is nothing but sky. Pip turns the Star Compass dial and lines appear between stars, joining a constellation: the Fox on the west stone, the Windmill on the east, the Conch under the dome.
- *The dome opens.* With all three drawn, the dome splits with a crack of ice and the great telescope swings north.
- *What the telescope sees.* A round view down the lens. Mountains, then foothills, then the paint thins, then bare cream paper with half-finished ink lines, and a black stain creeping across it. Aunt Vellum's handwriting in the margin: "I never finished it." The Inkwell Quill is on the eyepiece.
- *The snow bridge.* On the west climb a shelf of snow breaks off behind Pip and falls across a gap, making the bridge he needs on the way back.

**Secrets.**
1. *The other footprints.* Small tracks in the snow that are not Pip's lead to a den behind a drift, and a white Glimmerwing guarding a chest.
2. *The icicle curtain.* On the tarn, a slide ends at a wall of icicles. The Ember Acorn melts them.
3. *The fourth constellation.* The map fragments from earlier levels each carry one star. Together they make the Tortoise. Draw it at any star-stone and a frozen chest thaws at the camp.
4. *The snowball.* Push a snowball off the top of the zigzag. It grows as it rolls and smashes an ice wall far below.

**Puzzles.** The frozen tarn: Pip slides in a straight line until he hits a rock, so crossing it is a matter of choosing north, east, south or west in the right order. The constellations: each is a matter of turning the dial until the pattern on the compass face sits over the stars. The solutions are drawn on the Stargazers' tents, in plain sight, for anyone who looks.

**What Pip maps.** Two things. The sky: this level's sheet has a star chart on its back, filled in constellation by constellation. And his own trail: his footprints stay in the snow and are drawn on the sheet as a dotted line, so the map shows exactly where he has and has not been. The triangle reveals the den.

**Creatures and characters.** Very few foes: Thornbugs repainted white with icicle spikes, white Glimmerwings, and Driftlings (new): snow mounds with eyes that pop up and throw a snowball. The Stargazers (new): snow hares in thick coats who study the sky and each know one line of the Atlas's story.

**New mechanics needed.** A night light setup (blue all round, warm glows at fires and windows). Footprints that stay. Ice sliding. A camera zone that looks straight up, and drawing lines on the sky. An aurora. Snowfall. A gondola. A round "through the telescope" view. Repainted versions of existing creatures.

**Assets.**
- *Reused:* pack `tex_cliff`, `tile_cobblestone_b`, `tile_plank_bridge`; `far_mountains_blue_b` darkened; pine and rock with snow caps added in code (upward-facing facets painted white); torch; Thornbug and Glimmerwing; `star_compass_a/b`; sparkle effect frames.
- *New images:* T17 snow, T18 ice, B7 night sky with stars, B8 aurora ribbon, B9 far snowy peaks at night, B10 near snowy slopes, H5 observatory, K10 mountain camp kit, C12 Stargazer hare, C15 Driftling.
- *Hero models:* observatory outside 22,000 and inside 30,000 · gondola car, cable towers 8,000 · tent 1,500 · star-stone 800 · Driftling 600.
- *Triangle budget (about 290,000; about 200,000 drawn at once):* mountain land 90,000 · outcrops, snow shelves, ice 40,000 · observatory 52,000 · camp 15,000 · snowy pines 14,000 · gondola 8,000 · tarn 6,000 · far ranges 30,000 · footprints and snowfall 3,000 · creatures, Stargazers and Pip 24,000 · star-stones, cairns, treasure 8,000.

**Build difficulty: medium to hard.** Riskiest part: night that reads on a phone, and turning a dial precisely with a thumb. The dial snaps to eight positions.

---

### Level 10. The Blank Quarter

*The finale. The part of the world nobody finished drawing. Eerie and white, then flooded with colour.*

**Postcard.** Pip on the last painted cliff, grass and flowers under his boots. One step ahead, the world is cream parchment. Hills, trees and a distant tower shaped like an inkwell are there, but only as brown ink outlines, with a faint pencil grid across the ground. On the horizon a black blot is spreading up the paper sky.

**Layout.** Down a painted stair onto the paper. Five survey pins are spread across the room, and each belongs to one earlier land. Plant the spyglass and colour floods outward from the pin in a wobbling ring: the ground takes on that land's texture, its trees pop up, its sketched bridges turn solid. The order is free. Each coloured patch opens the way to the next pins, and all five together draw the bridge to the Inkwell Tower in the north.

```
..............................
..........[INKWELL]...........
...........(arena)............
......5...../...\.....4.......
...(glow)../.....\..(amber)...
........../.......\...........
....3.....\.......1...........
..(creek)..\...../.(meadow)...
............\.2./.............
.............(cove)...........
######## painted cliff #######
##############S###############
```
1 to 5 the survey pins and the land each one paints (meadow, cove, creek, amber woods, glowcap hollow) · INKWELL the tower · arena the round sheet where the Great Blot waits · S from Starwatch Peak

**Landmarks.** The Inkwell Tower, 40 metres of ink outline with a quill standing in it like a flagpole. The blot in the sky. Behind Pip, always, the painted cliff he came from.

**Set pieces and scripted moments.**
- *First colour.* The first pin. Green rushes out across the paper, clover unrolls, three oaks pop up with a sound like a cork, and a Thornbug that was only an outline blinks and walks off.
- *Draw it yourself.* A river with no bridge, only two dotted suggestions. The map table opens with a small empty patch and the builder's own brushes. Pip (the player) paints planks across, closes the map, and the bridge is there. This is the level builder, used as a move in the game.
- *Blotlings.* Ink puddles with eyes slide in and un-colour what they touch. Bridges under them go back to outline. Sword hits scatter them.
- *The Great Blot.* On the round arena it rubs out wedges of the floor. Each item gets one use: the Ember Acorn dries its ink into something Pip can hit, the Gale Feather blows its drips away, the Lantern shows its bright core when it turns the arena dark, the Shield bounces its ink spit back, the Star Compass points to the core among decoys. The Conch Horn calls help: for every sheet Pip fully triangulated, a friend arrives. Old Rootback stomps the ink flat. Shellback, the Kitewrights, the Stargazers each do one thing.
- *Signing the map.* Pip signs the corner with the Quill. The camera rises straight up (the arrival swoop, played backward) until the land becomes the ink map, then all ten sheets side by side in full colour. A blank eleventh sheet slides onto the table. "Your turn."

**Secrets.**
1. *Notes in the margin.* Five pencil notes from Aunt Vellum's own teacher, written on the ground at the paper's edges. Read all five.
2. *The rubbed-out place.* A smudged patch where something was erased. A sixth, hidden pin redraws it: a small cottage, the first cartographer's.
3. *The dog-ear.* One corner of the paper is folded up. Walk behind the fold for a chest.
4. *The ring stain.* A brown ring left by a teacup marks an optional fight against three Blotlings at once.

**Puzzles.** Order matters a little. The creek pin's patch contains the water that fills a dry sketch-river, which lets the cove patch's raft move. The amber patch needs fire to clear its brambles. Each patch asks for the item from its own land, as a reprise.

**What Pip maps.** Everything. Here surveying does not record the world, it makes it. The final beat hands the pen to the player.

**Creatures and characters.** Blotlings and the Great Blot (new). Every earlier creature, first as an outline, then alive. Friends from every sheet. Aunt Vellum at the very end, at the map table.

**New mechanics needed.** The "paper to paint" effect: undrawn things shown as flat cream with ink outlines, and colour spreading in a ring from each pin. Sketched things that are not solid until painted. The map table opening during play with a small patch to paint. Foes that undo progress. A boss in stages. Helpers who arrive by flag. The ending sequence.

**Assets.**
- *Reused:* everything. All seven ground tiles, both environment kits, every sky and layer, every creature. The parchment itself is already made in code by `inkmap.js`, and the ink-map drawing of a room can be laid on the ground as its "undrawn" look.
- *New images:* C13 the Great Blot and Blotlings, H6 Inkwell Tower, B11 paper sky with the blot, K11 margin doodles.
- *Hero models:* Inkwell Tower 40,000 · the Great Blot 6,000 · Blotling 500.
- *Triangle budget (about 470,000 in the room; about 90,000 drawn at the start when most of it is outline, about 380,000 at the end):* ground 33,000 · five painted patches at about 55,000 each 275,000 · Inkwell Tower 40,000 · arena, Great Blot and Blotlings 18,000 · visiting friends 16,000 · bridges and sketch props 20,000 · paper land outside 10,000 · painted cliff 40,000 · Pip, effects and treasure 18,000.

**Build difficulty: hard.** Riskiest part: the boss using six items is six small systems that all have to work. Build it last, when every item has already been proven in its own level.

---

## 4. What the ten levels demand: new engine features and builder tools

Ranked by how many levels need each one and how much it adds. "Builder" says whether it also becomes a tool or piece in the grid level builder, so the hand-made levels feed it.

| Rank | Feature | What it is, in one line | Levels | Builder? |
|---|---|---|---|---|
| 1 | **Sculpted land** | Ground stored as a fine grid of real heights (not 0 to 9 steps), with smooth slopes, tall cliffs, and "decks" so a bridge can pass over a path. `surfAt` in `play.js` reads it instead of digits. | all 10 | Yes: a hill brush, a cliff brush, a terrace tool |
| 2 | **Camera zones and vista shots** | Mark an area; inside it the camera eases to its own height, tilt and direction. Plus a "look over there" cut that pans to a landmark and back. | all 10 | Yes: drop a camera marker, drag its view |
| 3 | **Switches and results** | A small list per room: *when* (Pip enters here, hits this, blows a conch, plants a pin) *then* (open, move, turn, show, say, swap camera, set a flag). Flags are saved. This one system runs the sluice, the bell, the weathervane, the lanterns and the rings. | all 10 | Yes: tap a lever, tap what it controls |
| 4 | **Survey pins and the living map** | Pins, the spyglass view, the ink map filling in by area, the triangle and its reveal, map fragments, ink that redraws when the world changes. `inkmap.js` learns to draw sculpted land as contour lines. | all 10 | Yes: place pins; choose what the triangle reveals |
| 5 | **Bulk scenery drawing** | Still scenery merged into a few big meshes per map chunk, repeated props (palms, reeds, tufts) drawn as one batch each, chunks beyond the fog skipped. Target: under 80 draw calls. | all 10 | Yes, automatic |
| 6 | **Shadow under Pip and safe-ledge return** | A soft round shadow on the ground below Pip and foes; falling off puts Pip back on the last solid spot. | all 10 (vital in 5, 7) | Yes, automatic |
| 7 | **Saved journey** | Hearts, items, flags, pins and opened chests kept between sessions. | all 10 | Yes |
| 8 | **Sound** | Short synthesised sounds (horn, bell, water, wind, footsteps). Always paired with something visible. | all 10 | Partly |
| 9 | **Ambient effects** | Small drifting sprites from the existing effect sheets: spray, leaves, snow, dust, fireflies, smoke. | all 10 | Yes: one "air" picker per room |
| 10 | **Landmarks seen through fog, and pinned far landmarks** | A tick-box that lets a big model show beyond 60 m in a hazy tint, and single cut-out pictures pinned to one compass bearing on the horizon. | 1, 2, 3, 4, 5, 7, 9, 10 | Yes: tick "landmark" |
| 11 | **Items that do things** | Acorn throw, Feather double jump and glide, Lantern light and reveal, Shield block and brace, Compass needle, Conch Horn call. | 2 to 10 | Yes |
| 12 | **Things Pip can stand on that move** | Lifts, ferries, rafts, carts, a gondola, turning rings, windmill sails, Old Rootback: all "a floor that follows a path and carries Pip". | 1, 2, 3, 5, 6, 7, 8, 9, 10 | Yes: platform on a drawn path |
| 13 | **Characters who talk** | Speech box, story flags, simple routines, a shop screen. | 1, 2, 3, 4, 6, 7, 9, 10 | Yes: place a character, type their lines |
| 14 | **The creature roster** | Build Puffcap, Bramblehog, Glimmerwing, Mosslug and Old Rootback from the existing art, each with its role, plus repainted versions (grey, white). | 3 to 10 | Yes |
| 15 | **Doors and interiors** | A door that is not on the room's edge, leading to a small inside space shown with the near wall cut away. | 1, 2, 3, 4, 5, 8, 9 | Yes |
| 16 | **Two-state rooms** | Sets of objects that swap on a flag: water on or off, mirror world, four winds, lanterns lit, drawn or undrawn. Built on feature 3. | 2, 3, 4, 7, 8, 10 | Yes: "layers" you can show and hide |
| 17 | **Mood lighting** | A light setup per room (day, dusk, night, indoors), blending between two, glowing materials, real darkness with a lit circle. | 4, 5, 6, 8, 9, 10 | Yes: a time-of-day slider |
| 18 | **A water kit** | Flowing water that pushes, waterfalls with spray, wading depth, a water level that can change, wheels turned by flow. | 1, 2, 3, 6, 8 | Yes: a river brush with flow arrows |
| 19 | **Climbing and riding lines** | Ladders, vines, kite lines, leaning trunks. | 2, 5, 6, 7, 9 | Yes |
| 20 | **Bosses with stages** | Old Rootback's stomp, Grandcap, the Gnomon, the Great Blot. | 5, 6, 8, 10 | Later |
| 21 | **The reveal effect** | "Only show this within a circle" for the lantern and "paper to paint" for the finale. Same shader trick as the existing tree fade. | 6, 8, 10 | Yes (hidden-until-lit pieces) |
| 22 | **Wind** | A direction and gusts that push Pip and lean everything loose. | 7 (lightly in 1, 5) | Yes: a wind arrow per room |
| 23 | **Mirror copies** | Upside-down landmark models under clear water. | 3 (6's lake) | Maybe |
| 24 | **Sky drawing** | The look-up camera and constellation lines. | 9 | No |
| 25 | **The map table inside play** | Painting a small patch with the builder's brushes mid-level. | 10 | It *is* the builder |

**How hand-made levels sit beside the builder.** A hand-made level is still a room file, so the world map, exits and saving all keep working. It gains new optional parts (`land`, `zones`, `switches`, `pins`, `doors`) and a companion code file for its one-off shapes. Suggested homes, none of them in `src/`: a new `levels/` folder for the ten levels, and new shared files beside the existing ones (`shared/land.js`, `zones.js`, `switches.js`, `survey.js`). Every prop made for a level (palm, conch post, sandstone block, waterfall, lift) is added to the builder's Place menu the day it works. The rule for each level: **it is not finished until at least three of its pieces are in the builder.**

---

## 5. Recommended build order

**Build Conch Cove first.** It is the picture Christopher chose as the bar, so success is easy to judge: put the game screenshot beside the picture. It reuses existing grass, cobblestone, planks, water, stone, sky, blue mountains, rocks, bushes, Thornbugs and Bramble, and can be built in grey blocks before a single new image arrives. And it forces the top six features in the table (sculpted land, camera zones, switches, survey pins, bulk scenery, moving floors) plus water, which is most of what the other nine levels stand on.

**Order after that:** 2 Conch Cove → 1 Windmill Rise (cheap now, nearly all existing art) → 3 Mirrormere (water again, adds the raft and two-state rooms) → 6 Lantern Deep (darkness and the lantern; a big change of look for little new art) → 4 Bramblewick (characters, shop, interiors) → 5 Amberfall → 7 Galecrest → 8 Meridian Vault → 9 Starwatch Peak → 10 The Blank Quarter.

### The first two weeks: Conch Cove

Each day ends with a screenshot and two numbers (triangles drawn, draw calls), in line with how Christopher likes work proven.

**Week 1: the place.**
- **Day 1. Grey-box.** Shape the whole cove in plain blocks: bluff, four terraces, river trench, lagoon, canyon wall with a hole for the arch, boxes for the mill and bridge. Walk it with today's camera. Proof: three screenshots and the walk time from bluff to arch (target 90 seconds without stopping). *Christopher: start generating the P1 images (K0, T1, T2, T3, K1, K2, H1, B1, B2 first; then T4, T5, C1, C2, C3).*
- **Day 2. Sculpted land.** The new land format and Pip walking on it: slopes, cliffs that block, the bridge passing over the river. Proof: Pip walks every path; a top-down height picture.
- **Day 3. The postcard camera.** Camera zones. The vista on the bluff, the cut to the mill, the reverse view on the arch. Proof: the grey-box postcard beside the concept picture at the same size.
- **Day 4. Blocky cliffs.** The terrace-face generator: stacked blocks, slightly uneven, grass lips on top, merged per chunk. Proof: one terrace close up, triangles per metre of cliff.
- **Day 5. Water.** Lagoon, flowing river, the waterfall sheet with spray and mist, the arch showing through the fog from the bluff. Proof: a short clip and the postcard again.
- **Day 6. Green things.** Palms, ferns, hibiscus and tufts drawn in bulk and swaying (code stand-ins until the kit art arrives). Proof: triangles and draw calls before and after batching.
- **Day 7. Phone day.** Play on the Pixel 7a. Measure frame rate at the postcard. Fix what is slow. Proof: a phone screenshot with the counters showing.

**Week 2: the game.**
- **Day 8. Switches.** The sluice crank, the log jam, water on and off, the wheel turning, smoke, the lift. Proof: before and after postcards.
- **Day 9. Conch and ferry.** Conch posts with their sound and ring, the three-note order, the clam, Shellback's crossing. Proof: clip of the ferry.
- **Day 10. The map.** Survey pins, the spyglass view, the ink sheet drawing the cove as contours, the triangle and the X on Hermit's Strand. Proof: the sheet at zero, one, two and three pins.
- **Day 11. Real models and textures in.** Swap grey boxes for the watermill, bridge and arch from the model conversation, and the new tiles. Proof: the postcard beside the concept picture again.
- **Day 12. Life.** Snapclaws, Thornbugs, Odo and Bramble with speech boxes, the five secrets, coins. Proof: a full playthrough clip.
- **Day 13. Second phone day and saving.** The cove remembers its state. Proof: close the game, reopen, wheel still turning.
- **Day 14. Give back to the builder.** Add to the builder: the terrace tool, palm, conch post, sandstone block, river brush, waterfall, camera marker and survey pin. Proof: a new room made in the builder in ten minutes using only those, with its own screenshot. Then write up what was learned and adjust this plan.

If Day 3's postcard does not already feel like the picture in grey boxes, stop and fix the shape before adding anything. Detail will not rescue a weak composition.

---

## 6. Shopping list: new image packs

Grouped by type. Inside each group, in priority order. **P1** is needed for Conch Cove, **P2** for Windmill Rise and Mirrormere, **P3** for Lantern Deep and Bramblewick, **P4** for Amberfall and Galecrest, **P5** for the Vault, Starwatch Peak and the Blank Quarter.

The blocks, as in `docs/image-prompts.md`:

> **[style block]** Low-poly faceted 3D game model, flat-shaded triangular facets with visible hard edges, each facet filled with a chunky pixel-art texture (visible square pixels, light colour noise), PS1-era JRPG look, cute chibi proportions, bright saturated high-contrast colours, soft warm key light from upper left, plain warm tan background #E3BF95, centred, no text, no watermark.

> **[turnaround block]** Turnaround sheet: front, three-quarter front, side, three-quarter back, back. Same scale, standing on one shared baseline, evenly spaced, orthographic camera, neutral standing pose with arms slightly away from the body.

> **[kit block]** The style block, with its background changed to: flat chroma-green #00FF00 background. For kits marked *magenta* use a flat magenta #FF00FF background instead, because the props are mostly green leaves.

> **[tile]** Seamless tileable pixel-art ground texture at 64×64 pixel scale, top-down, flat, no lighting or shadows, bright saturated colours, 16-colour palette, chunky pixels:

> **[wall tile]** Seamless tileable pixel-art wall texture at 64×64 pixel scale, seen straight on, flat, no lighting or shadows, bright saturated colours, 16-colour palette, chunky pixels:

> **[strip]** Horizontal seamless panoramic strip, 4:1, tiles left to right, painterly with soft edges, bright storybook palette, no characters, no text:

Generate each two to four times and keep the best, as before. Attach the Pip concept image and the tropical cove picture as references where the tool allows.

### 6.1 Texture packs

**Tropical pack (P1)**
- **T1 beach sand.** [tile] warm golden beach sand with soft wind ripples, a few tiny pink and white shells and pale pebbles.
- **T2 sandstone block wall.** [wall tile] big stacked sandstone blocks in warm honey, ochre and peach, each block a slightly different shade, thin darker gaps between the blocks, a few blocks chipped or cracked.
- **T3 wet shore sand.** [tile] darker wet beach sand at the waterline with thin white foam lace and tiny pebbles.
- **T4 terracotta roof.** [wall tile] rows of overlapping curved terracotta roof tiles in orange-red, a few darker and a few sun-faded.
- **T5 cream plaster wall.** [wall tile] cream lime-plaster cottage wall, slightly uneven, with a few patches where warm sandstone bricks show through.

**Wetland pack (P2)**
- **T6 still mere water.** [tile] deep teal-green still lake water, glassy, very faint long ripples, a few tiny floating duckweed dots.
- **T7 pebbly shallows.** [tile] pale turquoise shallow water over sand-coloured pebbles, thin light ripple lines.

**Cave pack (P3)**
- **T11 cave rock wall.** [wall tile] dark blue-grey cave rock in angular facets, with thin veins of glowing teal moss.
- **T12 wet cave floor.** [tile] dark slate cave floor, damp, with small puddles and scattered tiny glowing teal spores.
- **T13 glowing lake water.** [tile] luminous teal-cyan water lit from below, soft bright swirls, dark blue ripple edges.

**Town pack (P3)**
- **T8 wooden shingles.** [wall tile] overlapping rounded wooden roof shingles in russet and chestnut browns, a few mossy.
- **T9 giant bark wall.** [wall tile] deep furrowed tree bark in warm red-browns with vertical ridges, patches of orange lichen and green moss.
- **T10 bookshelf wall.** [wall tile] wooden bookshelves packed with book spines in faded reds, greens and blues, rolled maps and a few small brass instruments, no lettering.

**Heights pack (P4)**
- **T14 pale banded cliff.** [wall tile] pale grey-cream cliff rock in slanted layers with thin rust-coloured bands and small tufts of grass in the cracks.

**Ruin pack (P5)**
- **T15 brass-inlaid floor.** [tile] large pale stone paving slabs inlaid with thin brass lines and small compass-star motifs, worn smooth.
- **T16 carved glyph wall.** [wall tile] sand-grey carved stone wall with rows of shallow carved map symbols: tiny mountains, waves, arrows, compass points and stars, no letters.

**Snow pack (P5)**
- **T17 snow.** [tile] soft white snow in gentle drifts with pale blue shadows and tiny sparkles.
- **T18 ice.** [tile] pale blue lake ice, glassy, with white crack lines and small trapped bubbles.

### 6.2 Backdrop layers

- **B1 jungle canyon, near layer (P1).** [strip] near layer for the biome tropical cove, on a flat magenta #FF00FF background: stepped sandstone canyon cliffs topped with thick jungle, palm trees along the rims, hanging vines, one or two thin waterfalls.
- **B2 jungle ridges, middle layer (P1).** [strip] middle-distance layer for the biome tropical cove, on a flat magenta #FF00FF background: layered jungle-covered hills and flat-topped mesas fading from deep green to blue-green with distance, morning haze between the ridges.
- **B12 pinned far landmarks (P2).** Sheet of four separate distant landmarks, each hazy and blue with distance, on a flat chroma-green background, painterly with soft edges, bright storybook palette, no text: a single sharp snowy peak with a tiny brass dome and a star-like glint on its summit; a cluster of thin rock spires with tiny windmills on top; one giant orange-crowned tree rising above a forest line; a tower shaped like an inkwell with a quill in it, drawn only in brown ink outline.
- **B3 mist wisps (P2).** [strip] long thin horizontal wisps of white morning mist, soft and patchy, on a flat black background.
- **B4 cavern wall, near layer (P3).** [strip] near layer for the biome underground glowcap cavern, on a flat chroma-green background: the inside wall of a vast dark cave, jagged blue-black rock columns and arches, stalactites hanging along the top edge, small clusters of glowing teal mushrooms and a few violet crystals.
- **B5 tree-trunk colonnade, near layer (P4).** [strip] near layer for the biome giant autumn forest, on a flat magenta #FF00FF background: a row of colossal tree trunks at eye level standing like pillars with wide gaps between, warm red-brown bark, shelf fungus, orange leaves just entering along the top edge, golden haze low down.
- **B6 cloud sea (P4).** [strip] the top of a sea of clouds seen from above: a bank of puffy white and pale-gold cloud filling the bottom third with soft billows rising from it, on a flat chroma-green background.
- **B7 night sky (P5).** [strip] sky layer for the biome snowy mountain at night: deep indigo fading to dark teal at the horizon, densely scattered stars of different sizes, a faint band of Milky Way, no moon, no clouds.
- **B8 aurora ribbon (P5).** [strip] a wavy ribbon of aurora in green and teal with a violet upper fringe and soft vertical streaks, on a flat black background.
- **B9 far snowy peaks at night (P5).** [strip] far mountain silhouettes for the biome snowy mountain at night, on a flat chroma-green background: sharp snow-covered peaks in deep blue and pale blue-white, moonlit on their left faces.
- **B10 near snowy slopes (P5).** [strip] near rolling slopes for the biome snowy mountain at night, on a flat chroma-green background: deep snow, small snow-laden pine trees, dark rock outcrops, blue night shadows.
- **B11 the blot (P5).** A single huge spreading black ink blot with glossy highlights, splatter drops around it and creeping tendrils, on a flat chroma-green background, painterly, no text.

### 6.3 Prop kits and hero building sheets

- **K0 cartographer's kit (P1, used in every level).** Environment prop sheet, each prop separated: a brass survey pin set in a small stone cairn with a red pennant; a wooden surveyor's tripod with a brass spyglass on top; a torn corner of parchment map with a red wax seal; a rolled map tied with teal ribbon; a round ink bottle with a quill; a glossy black ink-blot puddle; a wooden map board on two posts with a parchment pinned to it. [kit block] [orthographic three-quarter view]
- **K1 tropical plant kit (P1, magenta).** Environment prop sheet, each prop separated: a tall coconut palm with a segmented trunk and coconuts; a palm leaning far to one side; a short young palm; a banana plant with broad leaves; a fern clump; a hibiscus bush with pink flowers; one large pink hibiscus flower; a tuft of beach grass; a pile of three coconuts; a cluster of pink and white seashells; a driftwood log. [kit block] [orthographic three-quarter view]
- **K2 cove structures kit (P1).** Environment prop sheet, each prop separated: a wooden post with a crossbeam and a pink conch shell hanging from it on teal rope; a stone arch footbridge with wooden railings; a short wooden jetty; a wooden sluice gate with an iron crank wheel; a section of raised wooden water flume on trestles; a wooden bucket-lift cage hanging from ropes and a pulley; a stack of three sandstone blocks with a grass cap; a single sandstone stepping block; a giant pale-pink clam shell shown closed and open. [kit block] [orthographic three-quarter view]
- **H1 watermill (P1).** Stone watermill cottage for a tropical cove: cream plaster walls with sandstone corner blocks, a terracotta tiled roof on two levels, a stone chimney, a wooden porch with a small tiled awning, window boxes of pink flowers, a small weathervane balcony on the roof ridge, and a large wooden waterwheel with iron bands on one side under a wooden water chute. Four views: front, waterwheel side, back, and three-quarter from above. [style block]
- **H2 Pip's map cottage (P2).** A small round stone cottage with a mossy thatched roof, a round teal door, a crooked chimney, a big window showing a wooden map table inside, a rack of rolled maps by the door and a laundry line with a teal scarf on it. Four views: front, side, back, and three-quarter from above. [style block]
- **K3 farm kit (P2).** Environment prop sheet, each prop separated: a scarecrow with one arm pointing; a round stone well with a bucket; a laundry line between two posts; a turnip patch; a haystack; a wooden wheelbarrow; a wooden drawbridge with chains, shown raised and lowered. [kit block] [orthographic three-quarter view]
- **K4 wetland kit (P2, magenta).** Environment prop sheet, each prop separated: a weeping willow tree; a clump of cattail reeds; a lily pad with a pink flower; a mossy mooring post with a rope; a square log raft with a pole; a floating bell buoy; a stone heron statue; a frog-shaped standing stone; a section of plank boardwalk on stilts. [kit block] [orthographic three-quarter view]
- **H3 the Sunken Belfry (P2).** A leaning, half-sunken stone bell tower with a broken top, mossy at the waterline, an arched door and one round window. Beside it, the same tower standing straight and whole with a pointed slate roof, a bronze bell and a lit window. Front and side views of each. [style block]
- **K6 cave kit (P3).** Environment prop sheet, each prop separated: a giant glowing teal mushroom with a wide flat cap; a cluster of small glowing mushrooms; a stalagmite; a stalactite; a cluster of violet crystals; a wooden mine cart; a curved section of mine track on a timber trestle; a heavy timber mine door with an unlit iron brazier; a round stone vault door drawn with glowing teal lines. [kit block] [orthographic three-quarter view]
- **K5 village kit (P3).** Environment prop sheet, each prop separated: a house built into a giant tree stump with a shingle roof, a round door and a smoking chimney; a timber market stall with a striped awning; a post with a string of paper lanterns, shown unlit and lit; a section of covered timber bridge; a notice board; a stack of crates and barrels; a wooden bench; a bonfire stack; a rooster weathervane. [kit block] [orthographic three-quarter view]
- **H4 the Guildhall Oak (P3).** A colossal hollow dead oak turned into a guild hall: round glowing windows climbing its trunk, a big arched double door between two roots, a balcony halfway up, a bell loft in its broken crown, banners with a compass-star emblem. Front, side, and three-quarter from above. [style block]
- **K7 giant-forest kit (P4, magenta).** Environment prop sheet, each prop separated: a section of colossal tree trunk with a doorway-sized hollow; a shelf-fungus step; a sagging rope bridge section; a vine ladder; a wall of thorny brambles; a big pile of orange leaves; a hollow fallen log; a tiny wooden door set in a tree root. [kit block] [orthographic three-quarter view]
- **K8 ridge kit (P4).** Environment prop sheet, each prop separated: a rope-and-plank bridge section; a diamond kite on a line tied to a stake; a flagpole with a long streaming pennant; a giant brass weathervane on a stone base with a push-bar; a string of small prayer flags; a wind-bent pine; a small stone windmill with cloth sails; a grass-capped rock pinnacle. [kit block] [orthographic three-quarter view]
- **K9 vault kit (P5).** Environment prop sheet, each prop separated: four stone statues of animal surveyors (a fox with a spyglass, a tortoise with a measuring chain, an owl with a compass, an otter with a plumb line); a stone brazier; a curved segment of a brass-inlaid floor ring; a stone pressure plate; an iron crank on a pedestal; a mirror on a brass stand; a hanging brass model of a sun and two moons; a tall bronze door. [kit block] [orthographic three-quarter view]
- **H5 the observatory (P5).** A round stone mountain observatory with a brass dome split by an open slit, a large brass telescope pointing out, snow on its ledges, warm lit windows and a small wooden door. Front, side, and three-quarter from above. [style block]
- **K10 mountain camp kit (P5).** Environment prop sheet, each prop separated: a round hide tent with a star painted on it, glowing from inside; a campfire with a hanging kettle; a brass telescope on a tripod; a standing stone carved with a star pattern; a wooden gondola car hanging from a cable; a stone cairn with a flag; a snow-laden pine. [kit block] [orthographic three-quarter view]
- **H6 the Inkwell Tower (P5).** A tall tower shaped like a giant glass inkwell on a stone base, with a huge feather quill standing in its neck like a flagpole and a spiral stair around the outside. Shown twice: as a brown ink line drawing on cream parchment, and fully painted. Front and three-quarter views. [style block]
- **K11 margin doodles (P5).** A sheet of small brown ink sketches on cream parchment, each separate, hand-drawn map style: a tiny mountain, a tree, a wave, a compass rose, a sea serpent, an empty scroll banner, a dotted path, an X mark, a teacup ring stain, a pencil smudge. Flat, no shading, no text.

### 6.4 Creature and character sheets

- **C1 Odo the miller (P1).** Odo, a cheerful river otter miller with sleek brown fur and a cream chest, a flour-dusted white apron, a straw hat, rolled sleeves and a small sack of flour over one shoulder. [style block] [turnaround block]
- **C2 Snapclaw (P1).** Snapclaw, a hermit crab enemy that wears a cube of honey-coloured sandstone as its shell: orange-red jointed legs, two chunky claws, eyes on short stalks peeking from under the block. Add a second pose fully tucked in, looking like a plain stone block. [style block] [turnaround block]
- **C3 Shellback (P1).** Shellback, a friendly sea turtle ferry with a broad teal-green shell, a small plank deck and rope rail strapped on top, cream belly, wide flippers and sleepy kind eyes. Bigger than Pip. [style block] [front, three-quarter, side, top-down]
- **C4 Aunt Vellum (P2).** Aunt Vellum, an elderly barn owl mapmaker with a heart-shaped white face, half-moon spectacles, a faded teal shawl, ink-stained wingtips and a rolled map under one wing. [style block] [turnaround block]
- **C5 Pondskater (P2).** Pondskater, a water-strider enemy with a slim teal body, four very long thin legs ending in round pads, big round yellow eyes and a small pointed snout. [style block] [front, three-quarter, side, top-down]
- **C6 Fennimore (P2).** Fennimore, a plump green frog fisherman with a yellow rain hat, a patched brown waistcoat, a fishing rod and a small creel basket. [style block] [turnaround block]
- **C7 villagers, sheet A (P3).** Two characters on one sheet, each shown front, side and back: a round hedgehog baker with a white cap, a flour-dusted pink apron and a tray of buns; and a young rabbit in a red scarf and patched overalls (used twice, as twins). [style block]
- **C8 villagers, sheet B (P3).** Three characters on one sheet, each shown front, side and back: Digby, a stout mole miner with a brass helmet lamp, tiny round glasses and a pickaxe; a wide toad innkeeper with a green waistcoat and a broom; a slim squirrel post-runner with a blue cap and a letter bag. [style block]
- **C14 the Guildmaster (P3).** The Guildmaster, an elderly stag with small antlers hung with tiny brass instruments, a dark green waistcoat, a gold compass-star badge and a long map scroll in his hands. [style block] [turnaround block]
- **C9 Gustling (P4).** Gustling, a round puffed-up sky-blue bird enemy with tiny wings, a white belly, an orange beak and cheeks puffed out mid-blow. Add a second pose deflated and dizzy. [style block] [turnaround block]
- **C10 Kitewright (P4).** A Kitewright, a sturdy mountain goat kite-maker with curled horns, a long striped scarf streaming sideways, a patched wool jacket and a diamond kite strapped to the back. [style block] [turnaround block]
- **C11 the Gnomon (P5).** The Gnomon, a walking stone sundial guardian: a round dial face for a body with brass hour marks, a tall triangular blade rising from its back, stubby stone legs and arms, and two glowing amber eyes. About three times Pip's height. [style block] [three-quarter front and side]
- **C12 Stargazer (P5).** A Stargazer, a white snow hare astronomer in a thick midnight-blue coat with star embroidery, a fur hood with holes for the ears and a small brass telescope. [style block] [turnaround block]
- **C15 Driftling (P5).** Driftling, a small snow-mound creature with two coal-dot eyes, stubby arms holding a snowball and a tuft of frozen grass on top. Add a second pose flattened into a plain snow mound. [style block] [turnaround block]
- **C13 the Great Blot and Blotlings (P5).** The Great Blot, a huge glossy black ink-puddle boss rising into a rounded body with dripping arms, two white paper-cut eyes and one bright golden core glowing in its chest; and beside it a Blotling, a small ink puddle with two white eyes. Each shown front and side. [style block]

