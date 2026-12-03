# Brief: filling the levels (props, trees, items, coins, foes and characters)

Hub document, Dec 1, 2026. **For all three level sessions.** Project copy: `claude/pip-populate-brief.md`.
Read it with `claude/pip-story.md` (the story; Christopher approved A to D) and `claude/pip-level-guide.md`
(what every level needs, the findables, where every model goes). Where an older brief disagrees, this wins.

| Session | Branch | Levels |
|---|---|---|
| Epic level builder | `epic-levels` | Level 0 Conch Cove (tutorial), Level 1 Conch Cove Extended. **Also owns `shared/` and `levels/build.py`**, so it does part 1 first |
| Second level builder | `levels-2` | Level 2 Windmill Rise, Level 3 Mirrormere |
| Third level builder | `levels-3` | Level 4 Amberfall, Level 5 Lantern Deep |

---

## 1. First, the shared pieces (epic level builder, before anyone fills a level)

Merge `origin/main` into `epic-levels`. `main` now has every finished model: batch 1 (Conch Cove: 35 models)
and batch 2 (Homestead 9, Lake 12, and the windmill, now 22 m tall with boards Pip rides). Then add these to
`shared/` and `levels/build.py`, push, and tell Christopher so the other two can merge `epic-levels`.

### 1.1 Every model available, without editing a list
`levels/build.py` exports models by a hand-written list (`EXPORTS`), so each new model means three sessions
editing the same line. Change it to export **every `make…` function and every `…_LIST`** in the model section of
`src/app.js`, and stop with a clear message if a name a level uses is missing.

### 1.2 Only the textures a level uses
`src/tex.json` is now 8.5 MB, and every level page inlines all of it. The texture keys start with their group
(`coveworks_…`, `mere_…`, `homestead_…`). Let each level list the groups it uses, and inline only those. A level
should come to about 3 to 4 MB of textures, not 8.5.

### 1.3 Real models as plants
`shared/plants.js` grows its own shapes (`palm`, `pine`, …). Let a rule name a real model instead, such as
`shape: 'model:makeCoconutPalm'`, merged per 96 m area and per material, with the same sway. Then palms, ferns,
beach grass, cattails, lily pads and the Flora trees are the real thing wherever they're planted in bulk.

### 1.4 The journey: what the game remembers between levels
This is what makes the levels agree with each other. Add **`shared/journey.js`**:
- **Flags**, saved on the phone (`localStorage` inside try/catch; if it fails, the game still runs and just
  forgets on reload). A flag is a name, set once, never unset: `J.set('cove.millRunning')`, `J.has('item.horn')`.
  Counts too: `J.add('pins.rise')`, `J.get('pins.rise')`.
- **Automatic flags:** picking up a key item sets `item.<key>`; talking to a character sets `met.<id>`;
  planting a pin adds to `pins.<level>`; digging the X sets `fragment.<level>`; opening a chest sets
  `chest.<level>.<n>`; finding the teacher's clue sets `clue.<level>`.
- **Characters' lines depend on flags.** The npc entry grows three optional fields:

```js
{ id: 'odo', name: 'Odo', make: 'makeOdo', x, z, face,
  lines: ['…', '…', '…'],                      // the first time, nothing done yet
  when: [ { if: 'item.horn', lines: ['…'] },   // checked top to bottom; the first that is true wins,
          { if: 'cove.millRunning', lines: ['…'] } ],   // so put the most advanced first
  gives: 'spyglass',                           // optional: handed over after the last line of `lines`
  showIf: 'met.bramble', hideIf: 'rise.bridgeDown' }    // optional: where the character is at all
```

  `if` / `showIf` / `hideIf` take a flag name, `!name` for "not", `name>=3` for counts, or a list (all must be
  true). Visibility is checked when a level loads, so nobody vanishes mid-conversation.
- **The name shows from `name`.** Lines never start with "Odo:". (Conch Cove's lines do today; take it off.)
- **Signs** can have `when` too, the same way.
- **Gates read flags:** the drawbridge is lowered if `rise.bridgeDown`; Old Rootback is awake if
  `amber.rootbackAwake`; the mill turns if `cove.millRunning`.
- **Item names:** add `spyglass: 'Surveyor\'s Spyglass'` and `conch_horn: 'Conch Horn'` to the item list,
  with `makeSpyglass` and `makeConchHorn`.
- **A debug menu for tests only** (not on the phone screen): set any flags from the address, so a test page can
  screenshot every character in every state.

Until `journey.js` arrives, the other two sessions write their lines in this format anyway. Anything with
`when` just shows `lines`.

### 1.5 The flag names (the only spellings)

| Flag | Set when |
|---|---|
| `item.spyglass`, `item.conch_horn`, `item.thistle_shield`, `item.gale_feather` | the item is picked up or handed over |
| `rise.bridgeDown` | the Conch Horn is blown at the drawbridge |
| `cove.millRunning` | the sluice crank is turned and the wheel starts |
| `cove.clamOpen` | the three conch posts are blown low, middle, high |
| `mere.belfryRung` | the belfry bell is first struck |
| `amber.rootbackAwake` | the horn is blown standing on the sleeping hill |
| `amber.hogsChased` | the last Bramblehog is chased off Rootback's oak |
| `pins.<level>`, `fragment.<level>`, `clue.<level>`, `chest.<level>.<n>`, `met.<id>` | automatic (above) |

Level ids for these: `cove`, `rise`, `mere`, `amber`, `deep`. A session that needs a new flag adds it to this
table in its PROGRESS.md under "Asks", and the hub adds it here.

---

## 2. Rules every session follows

### 2.1 Placing things so they make sense
- **The real model wherever one exists.** Grey stand-ins only for what isn't built (Amberfall's Great Tree,
  for now). The guide's section 3 says where each model belongs and where else it fits.
- **Foes live where their animal would:** Thornbugs in dry grass and gardens, Snapclaws on sand among real
  sandstone blocks, Mosslugs on damp wood, Pondskaters on still water, Bramblehogs in brambles, Puffcaps among
  mushrooms. They guard pins, chests and shortcuts, never the first minute of the main path.
- **At most one new kind of foe per level** (two in a 10-times level), so each kind is learned before it's mixed.
- **Characters stand where their work is,** with the props of that work around them: Odo at his mill with a
  wheelbarrow and laundry line in the yard; Fennimore on his jetty with his rod; Aunt Vellum at the windmill.
- **Coins lead somewhere:** a trail shows the way up, a ring rewards a high place, three or four sit at every
  dead end. Never a coin line that leads nowhere.
- **Chests hold coin bundles** until the heart model exists; then one per level holds the heart container.
- **The teacher's clue** is one small physical thing (guide 2.1, row 8), off the main path, with one toast line.

### 2.2 Writing lines
- **At most three lines per state**, about 110 characters each, so a line fits the phone toast.
- **Pip never speaks.** Others talk to him.
- **A character says their name** the first time.
- **No button names.** "Step on the worn patch when a sail comes round", never "press A".
- **Places by their names,** in the right direction (2.3). A character only knows what they could know: news
  from another level comes as rumour ("They say…") until the flag says Pip has done it.
- **Event toasts** (things happening, not people talking) are short, present tense, often with "!":
  "The hill stands up!"
- **Time of day matches the level:** Windmill Rise is morning, Conch Cove midday, Mirrormere a misty morning,
  Amberfall golden afternoon.
- **The teacher has no name yet.** Write "your teacher" or "the old cartographer". When Christopher names them,
  one search-and-replace fixes every level.

### 2.3 Facts every line must agree with
- From **Windmill Rise**: Conch Cove is east, Mirrormere west, Bramblewick north over the drawbridge.
- From **Mirrormere**: Windmill Rise is east; Amberfall is north, up the fish ladder at Heron's Weir.
- From **Amberfall**: Mirrormere is south down the weir, Bramblewick east through the burnt bramble gate,
  Galecrest north up the updraft (needs the Gale Feather).
- **The drawbridge** went up while Bramble was out on his rounds. Only the bridge horn lowers it. The bridge
  horn is the **Conch Horn**, inside the giant clam in Conch Cove.
- **Bramble's shop** is in Bramblewick. He sells hearts there. Until the bridge is down, he has no shop.
- **The Atlas** came back blotted, every sheet but Windmill Rise. The survey pins are "brass pins". The spyglass is
  "your teacher's spyglass".
- **Old Rootback** sleeps as a hill until the horn wakes him. He doesn't talk; he grumbles and stomps.

---

## 3. Level by level

Every level also meets the guide's checklist (section 1) and its coin, chest and secret numbers (the table).
Lines below are ready to paste into the npc format above.

### Level 0, Conch Cove (tutorial): epic level builder
Waits on Christopher's answer to story decision E (Level 0 as a memory of the teacher's last lesson) and on the
teacher's name. Until then, leave its characters as they are. The hub writes its lines once both are settled.

### Level 1, Conch Cove Extended: epic level builder
**Swap every stand-in for the real model:** `makeWatermill` (wheel speed from `cove.millRunning`), `makeSluiceGate`,
`makeFlume`, `makeBucketLift`, `makeArchBridge`, three `makeConchPost`, `makeGiantClam`, `makeJetty`, `makeBlockStack`,
`makeStepBlock`, three `makeSurveyPin`. Plants from the Palms group (all 11) through the plant rules. The Flora boulders and
rocks; a `makeLaundryLine` and `makeWheelbarrow` in Odo's yard.

**Foes:** Thornbugs in the highlands (as now). **New: Snapclaws**, tucked among real block stacks, 4 to 6, each
next to at least one true block so the trick works.

**The chain:** turn the crank (`cove.millRunning`) → blow the three posts low, middle, high (`cove.clamOpen`) → the
clam opens on the Conch Horn (`item.conch_horn`). Toasts: "The wheel turns! Water runs down the mill race."
"The giant clam opens!"

**The teacher's clue:** a `makeRolledMap` in the mill loft (`clue.cove`). Toast: "A rolled map tied with teal
ribbon. Your teacher's hand, and an arrow pointing north."

**Signs:** west exit: "West: Windmill Rise, home." The mill: "Odo's Mill. Fresh flour, when the wheel turns."

**Odo** (`makeOdo`, at the mill):
```js
lines: ["Ahoy there, little mapmaker! Odo's the name. I grind the cove's flour.",
        "My wheel's been still since the sluice jammed. The crank is up on the west ledge, past the Thornbugs.",
        "Mind the sandstone blocks on the terraces. One of them has legs!"],
when: [{ if: 'item.conch_horn', lines: ["That clam hasn't opened since my granddad's day! You've a gift, Pip."] },
       { if: 'cove.millRunning', lines: ["She's turning! Thank you, Pip.",
          "Your teacher came through years back, measuring my wheel with a bit of string. Left a map in my loft.",
          "Those conches on the posts are old signal horns. Low, middle, high, my granddad always said."] }]
```

**Bramble** (`makeBramble`, resting on the arch bridge). He only comes here after Pip has met him at the drawbridge
in Windmill Rise:
```js
showIf: 'met.bramble', hideIf: 'rise.bridgeDown',
lines: ["Oof, my paws. Still no horn. They say the giant clam only opens for music.",
        "Odo knows the old conch tune. Ask him once his wheel's turning."],
when: [{ if: 'item.conch_horn', lines: ["You found it! That's the bridge horn. Blow it at the drawbridge and I can go home.",
          "My shop opens the moment I'm through. Hearts, half price for you!"] }]
```

**Shellback** (`makeShellback`, the lagoon ferry; Pip rides its `userData.floor`):
```js
lines: ["Hop on my shell, little fox. Shellback will paddle you over to Hermit's Strand.", "Hold tight to the rail!"]
```

### Level 2, Windmill Rise: second level builder
**Merge `epic-levels` first** (part 1). **Real models:** `makeMapCottage` at the start (Pip's home); `makeAuntVellum`;
`makeScarecrow` (their pointing arms aim at the dig spot, as now); `makeStoneWell`; `makeTurnipPatch`, `makeHaystack`,
`makeWheelbarrow`, `makeLaundryLine` round the cottage; `makeDrawbridge` on the north road (raised unless `rise.bridgeDown`),
with a `makeConchPost` beside it where the horn is blown; three `makeSurveyPin`; the Flora trees; the first two palms
on the east road (Palms group); `makeWillow`, `makeCattails` and `makeLilyPad` at the creek and duck pond.
- **The windmill is now 22 m tall** (four times bigger, boards Pip rides like a Ferris wheel, a balcony round the
  cap). Re-fit the hilltop and the sail ride to it, and replace your sail stand-in with its real boards.

**Foes:** Thornbugs only; it's home, and gentle.

**The teacher's clue:** a `makeRolledMap` pinned inside the windmill cap (`clue.rise`). Toast: "Your teacher's last
plan, in teal ink: north, to finish the last sheet."

**Signs:** keep the four you have.

**Aunt Vellum** (`makeAuntVellum`, by the windmill; she hands over the spyglass):
```js
lines: ["Hoo! There you are, Pip. Your teacher's Great Atlas came back blotted with ink, every sheet but this one.",
        "Your teacher left this spyglass with me. Plant it on the three brass pins and look out from each.",
        "A map is only true once you've stood on it. Off you go!"],
gives: 'spyglass',
when: [{ if: 'rise.bridgeDown', lines: ["Bramblewick's open again! Your teacher always took the north road out of town."] },
       { if: 'item.conch_horn', lines: ["Hoo! The bridge horn! Bramble's been fretting for days. Off to the drawbridge."] },
       { if: 'pins.rise>=3', lines: ["The whole hill, inked true! Your teacher would be proud.",
          "East is the cove and west is the mere. North is the bridge, if anyone finds that horn."] },
       { if: 'item.spyglass', lines: ["Step on the worn patch when a sail comes round. It lifts you to the balcony.",
          "The old sheet draws our creek straight as a ruler. It never was."] }]
```

**Bramble** (`makeBramble`, **move him to the raised drawbridge**, where he's locked out):
```js
hideIf: 'rise.bridgeDown',
lines: ["Morning, young fox! Bramble's the name, and this pack is my shop.",
        "The bridge went up while I was out on my rounds. Locked out of my own town!",
        "Only the bridge horn lowers it, and that's lost in the cove somewhere. I'll go and look myself!"],
when: [{ if: 'item.conch_horn', lines: ["That's the bridge horn! Blow it right here and down she comes."] }]
```
Blowing the horn at the conch post sets `rise.bridgeDown`. Toast: "The drawbridge comes down! The road to
Bramblewick is open." (Bramblewick itself comes later; the far side can be a closed gate for now.)

### Level 3, Mirrormere: second level builder
**Real models:** `makeSunkenBelfry` (both states; the whole one shows for 25 s after the bell); `makeWillow`, `makeCattails`,
`makeLilyPad` (big ones are floors to hop on); `makeMooringPost`; `makeLogRaft` for your raft ride; `makeBoardwalk`; `makeJetty`
for Fennimore's jetty; `makeBellBuoy` for your sounding buoys, with a `makeSurveyPin` standing on each; `makeHeronStatue` at
Heron's Weir; `makeFrogStone` as **the Frog Choir**; `makeDriftwood` and `makeFernClump` on the shore.

**Foes:** Mosslugs on the boardwalks (as now). **New: Pondskaters** (`makePondskater`) on open water near the raft
routes, 3 to 5. A few Thornbugs on the dry rim. The Glimmerwing is not a foe; it leads to the hidden chest.

**The Thistle Shield** sits on a `makePedestal` (the Mossy Pedestal) in the belfry's top room. **The teacher's clue:** a
`makeInkBottle` on that room's sill (`clue.mere`). Toast: "Scratched in the sill: your teacher's mark, and an
arrow pointing north."

**Signs:** add "East: Windmill Rise." to your first sign. Keep the weir and Frog Choir signs.

**Fennimore** (`makeFennimore`, on the jetty):
```js
lines: ["Ribbit! Fennimore's the name. You must be the little mapmaker.",
        "Stand still on a raft and it carries you across. Wait at the far dock and it paddles back.",
        "See the old belfry? They say one ring of its bell and the tower stands whole, like in the water."],
when: [{ if: 'pins.mere>=3', lines: ["A causeway, all this time? Under my own jetty? Ribbit!"] },
       { if: 'item.thistle_shield', lines: ["A thistle shield! Waterfalls and spitting things will think twice now."] },
       { if: 'mere.belfryRung', lines: ["You rang it! My granny swore it was true, and nobody believed her.",
          "The top room only stays while the bell hums. Be quick on the stair!"] }]
```

### Level 4, Amberfall: third level builder
**Merge `epic-levels` first** (part 1). **The forest models aren't built yet** (`amberwood` is next for the model
builder). Until then keep your grey Great Tree, trunks, fungus steps, rope bridges, bramble walls, leaf piles and
hollow logs. **Real models now:** `makeRootback` (see below); Bramblehogs; Puffcaps; the Glimmerwing; the Flora oaks,
birches and boulders; `makeFernClump` and `makeDriftwood` on the floor; `makeBounceMushroom` in the glade; at the
beaver pond `makeJetty`, `makeMooringPost`, `makeLogRaft`, `makeCattails`, `makeLilyPad`, `makeWillow`; **`makeBucketLift`
as the ranger lookout's pulley lift**; three `makeSurveyPin`; `makeInkBlot` at the burnt clearing.

**Foes:** Thornbugs on the forest floor; **new: Bramblehogs** in the maze and dens; **new: Puffcaps** in the
mushroom glade (two new kinds are allowed in a 10-times level).

**Old Rootback.** He starts **asleep**, a mossy hill across the path, until `amber.rootbackAwake`. Then Bramblehogs
are on his shell; chase them all off (`amber.hogsChased`) and he walks his round, coming to a stop when Pip stands
still near one (as you built it). Toasts:
- standing on him asleep, without the horn: "This hill is snoring. Something loud might wake it."
- the horn blown on him: "The hill stands up! Old Rootback is awake, and grumpy."
- straight after: "Bramblehogs are nesting in his oak. Chase them off!"
- `amber.hogsChased`: "Old Rootback rumbles happily. Stand still by a stop and he'll come for you."

**The Gale Feather** in the Glimmerwing nest at the crown (floating item, no pedestal). **The teacher's clue:**
the lookout's rail (`clue.amber`). Toast: "Carved in the rail: your teacher's survey mark, an arrow pointing
north." **The ink puddle:** "An ink puddle, on no map at all. Pip doesn't like the look of it."

**Signs:** south: "Heron's Weir. Down to Mirrormere." East: "The bramble gate. Bramblewick lies beyond." North, at
the updraft: "Galecrest, up on the wind. Only a feather could ride it." The lookout: "Ranger's lookout. Survey
from the top."

**No talking character yet.** Rootback grumbles; the toasts carry the story. If Christopher wants a ranger (a
beaver at the dam?), it needs a picture and a model first: put it in "Asks".

### Level 5, Lantern Deep: third level builder
The hub writes its story section before you reach its populate stage. Until then, grey-box only.

---

## 4. Proof for Christopher (each level, each time)

- Screenshots, phone and laptop, of each character and each placed group; a zoomed-out view.
- **The continuity sheet:** one picture per character per state (the debug menu sets the flags), with the line
  under it, so Christopher can read every conversation in order without playing.
- Numbers: coins, chests (and what's in them), secrets, foes by kind, characters, triangles drawn at once (under
  600,000), draw calls (under 80), page size, frame rate.
- `PROGRESS.md`: what's done, what's still a stand-in, and "Asks" (new flags, new models, anything shared).

---

## 5. Sound (added Dec 2)

The sound player is built: **`shared/sound.js`**, on the branch **`sound`** (from `epic-levels`). It plays the 40
sounds Christopher approved (`audio/sounds.json`) in every level, with no work from a level beyond two lines of
data. Hear it: the published page "Pip sound test: Conch Cove Extended".

**Order:** the epic level builder merges `origin/sound` into `epic-levels` (it changes `shared/play.js`, `land.js`,
`room.js`, `levels/build.py`, `page.js`, `shell.html` and Conch Cove Extended's `level.js`), pushes, and says so.
Then the other two merge `epic-levels` as before. Nothing else in `shared/` changes behaviour: `levels/tests/moves.py`
gives the same 16 numbers before and after.

**What every level gets for free:** footsteps by the ground (grass, sand, stone, wood, wading), jump, landing from a
real fall, roll, sword swing (3 takes), hit, clink, poof, hurt, coins (chained), finds, key-item fanfare (the music
ducks), chests, cracked walls, spikes, a foe spotting Pip, signs and characters talking, splash, bounce mushroom,
and **squash**: coming down on a foe's back bounces Pip off and beats it (a Snapclaw's shell clinks instead). The
nearest two live Thornbugs chitter. The music loops quietly; the **♪ button** under the hearts goes 1 to 6 and Off.
The first touch anywhere starts the sound (phones need a tap).

**What each level adds,** in its `LAND.room(L, { … })` options:
- `bed: 'amb_…'`: the background bed. Windmill Rise `amb_hilltop`, Mirrormere `amb_creek`, Amberfall `amb_meadow`
  (until a forest bed is made), Conch Cove `amb_seaside`. Leave it out and the journey id picks the same ones.
- `sounds: [{ k, x, y, z, ref, max, gain, on }]`: placed sounds, quieter with distance and panned with the camera.
  `ref` = full volume inside this many metres, `max` = silent beyond, `on()` = playing now (a flag, say).
  The ones there are: `spot_waterfall`, `spot_windmill`, `spot_torch`, `spot_chimney`, `spot_foghorn`.
  - Windmill Rise: `spot_windmill` at the windmill (ref 5, max 40); `spot_chimney` at Pip's cottage (ref 2.5, max 16);
    a small `spot_waterfall` (gain .4) where the creek drops, if it does.
  - Mirrormere: `spot_waterfall` at Heron's Weir (ref 4, max 30).
  - Amberfall: `spot_waterfall` at the ravine waterfall (ref 6, max 50); `spot_torch` at any lanterns or torches.
  - Conch Cove Extended: done (the Great Arch falls; the mill wheel and chimney once `cove.millRunning`).
- `groundAt: (x, z) => 'stone' | null`: only where the automatic answer is wrong. Decks count as wood, so a stone
  bridge or stone stairs built as a deck say `'stone'` here (Conch Cove's stone bridge does).

**Test:** `levels/tests/run.sh <level> sound.py`. It prints every file decoded, the bed and music running, the
ground under the level, steps on a walk, and the sounds for a jump, swing, roll, coin, chest, a Thornbug fight and a
squash, then the first placed sound's loudness and left-right as the camera turns. Show Christopher the numbers.

**Sounds that don't exist yet** (they need Christopher's sound generator; prompts are in `claude/pip-sound-plan.md`):
the conch notes for the Cove's three posts, the belfry bell and bell buoys, the drawbridge, Old Rootback waking and
stomping, the creatures' own sounds, and the beds for Amberfall's forest and Lantern Deep's cave. Until then a level
uses the nearest sound that exists, or none. Put any you need in "Asks".

