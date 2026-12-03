# Pip the Cartographer: the story (levels 1 to 4)

Hub document, Dec 1, 2026. **Decisions A to D approved by Christopher on Dec 1.** Every sign, character line and
story moment in the levels is written from this. Where this disagrees with `docs/epic-levels.md`, this wins.
What goes in each level, the findables and where every model goes: `docs/level-guide.md`.

Project copy: `claude/pip-story.md`. Repo copy: `docs/story.md` on `main`.

---

## 1. The story in one paragraph

Pip is a young fox learning to be a cartographer. His teacher spent a lifetime drawing the **Great Atlas**:
ten sheets that together map the whole world. The teacher set out north to finish the last sheet, the edge
of the world nobody had drawn, and never came back. One morning the Atlas turns up at Aunt Vellum's windmill
on its own, every sheet blotted with spilled black ink except Pip's home hill, and the last sheet still
blank. Vellum gives Pip the teacher's old spyglass and sends him out to survey the world again, sheet by
sheet, to make the Atlas true, and to follow it to wherever his teacher went.

## 2. The one rule of the world

> **"A map is only true once you've stood on it."** (Aunt Vellum, already in Windmill Rise)

This is the game's motto. Every level shows it the same way:
- The blotted old sheet is **wrong** about something: a creek drawn straight, a hill where there's a
  sleeping tortoise, a lake with no way across.
- Pip climbs to three **survey pins** and looks out. The map inks itself in, and the wrong thing is corrected
  in front of the player: the creek wriggles into its real bends, the hill is crossed out.
- With all three pins the blot wipes away and an **X** marks that land's secret.

In levels 1 to 4 the blot is **just ink on paper**: a mystery, nothing more. Nobody knows yet why it spilled.
Later levels reveal it's spreading, and in the finale that it's alive (the Blotlings and the Great Blot).

**Decided (A), approved Dec 1: what the ink blot is.** The ink ran wild when the teacher tried to draw the edge
of the world, and soaked back across the Atlas. It only marks the *map*; the land itself is fine. That keeps
levels 1 to 4 bright and cosy and saves the scary part for the end.

## 3. Level numbers are build order, not journey order

The level numbers are just the order we build them in. The player walks the world map from home outward.

| Build no. | Level | Where it sits on the world map | When the player usually gets there |
|---|---|---|---|
| 0 | Conch Cove (demo) | the tutorial that teaches the player how to play | **before the journey** (see E) |
| 2 | **Windmill Rise** | bottom middle: **home, where the game starts** | first |
| 1 | **Conch Cove (Extended)** | bottom right, east of the Rise | second or third (player's choice) |
| 3 | **Mirrormere** | bottom left, west of the Rise | second or third (player's choice) |
| 4 | **Amberfall** | middle left, north of Mirrormere (up Heron's Weir) | after Mirrormere |
| 5 | Lantern Deep | middle right | later |
| n/a | Bramblewick (the town) | middle: north of the Rise, over the drawbridge | after the Conch Horn |

**Decided (B), approved Dec 1: where the game starts.** **Windmill Rise**, as the plan has it. It's home, it's
where Pip gets the Spyglass, and its signposts already point east to the Cove, west to Mirrormere and north
to the drawbridge. If the game started in the Cove instead, Pip would reach survey pins with no spyglass.

## 4. What opens what (levels 1 to 4)

| Found in | Item | Who gives it / where | What it opens |
|---|---|---|---|
| Windmill Rise | **Surveyor's Spyglass** | Aunt Vellum, at the windmill | every survey pin in the game |
| Conch Cove | **Conch Horn** | the giant clam in the pool (blow the three conch posts low, middle, high) | the drawbridge to Bramblewick; wakes Old Rootback in Amberfall and then calls him to a stop |
| Mirrormere | **Thistle Shield** | the top room of the Sunken Belfry, which only exists while the bell has the tower standing | walking through the Cove's waterfall (a back door toward Lantern Deep) |
| Amberfall | **Gale Feather** | the Glimmerwing nest at the Great Amber Tree's crown | the updraft north out of Amberfall (to Galecrest, later) |

A player can do the Cove and Mirrormere in either order. If they reach Amberfall before the Cove, they have no
horn yet: Old Rootback is still a sleeping hill, but the fallen giant log still crosses the ravine, so they
can climb the Great Tree and get the Gale Feather. Rootback's three secrets wait until they come back with the
horn. Nobody is ever stuck.

**Decided (C), approved Dec 1: Old Rootback.** He **starts asleep**, a mossy hill with an oak on it, until Pip blows
the Conch Horn standing on top of him. Then "the hill stands up" (the plan's best moment). After that he walks
his round, and the horn calls him like a lift. The Amberfall grey-box has him already walking; it needs the
sleeping state added.

## 5. The cast so far

Every character says **at most three lines**, short, warm and a little funny. Each one says their own name the
first time. Characters can mention controls only in their own words ("step on the worn patch when a sail
comes round"), never as button names.

| Who | What they are | Where | What they want | How they talk |
|---|---|---|---|---|
| **Pip** | young fox cartographer, teal scarf, satchel, Clover Blade | everywhere | to make the Atlas true and find his teacher | **doesn't speak** (classic JRPG hero; others talk to him) |
| **The teacher** | the master cartographer who drew the Great Atlas | missing, gone north | (unknown until the end) | only through notes left behind |
| **Aunt Vellum** | old barn owl mapmaker, keeps the windmill, Pip's aunt and the teacher's oldest friend | Windmill Rise | Pip safe, and the Atlas finished | brisk, kind, "Hoo!" |
| **Bramble** | badger merchant with a pack | on the road: Windmill Rise, then the Cove's bridge | to get home: he was out on his rounds when the drawbridge went up, and he's **locked out of his own town** | grumbly, cheerful, sells things |
| **Odo** | otter miller | Conch Cove, the watermill | his stuck wheel turning again | sailor talk, "Ahoy" |
| **Shellback** | sea turtle ferry with a plank deck | Conch Cove lagoon | to be useful; carries Pip to Hermit's Strand | slow, kind |
| **Fennimore** | frog fisher | Mirrormere jetty | someone to talk to; trades fish-shaped coins | "Ribbit!", gossip and legends |
| **Old Rootback** | giant tortoise with an oak on his shell | Amberfall | to sleep, then to get the Bramblehogs out of his oak | doesn't talk; grumbles and stomps |
| **Foes** | Thornbugs, Snapclaw, Mosslugs, Bramblehogs, Pondskaters | per level | they're animals defending their patch, not evil | n/a |

**Decided (D), approved Dec 1: the teacher.** A **separate, missing character**, as the line already in Windmill Rise
says ("Your teacher's Great Atlas came back blotted"). This gives Pip a reason to keep going and something to
find in every level (below). It needs a name and a character sheet (section 10). The plan had Aunt Vellum *be* the teacher; that is
no longer so.

## 6. Each level's story

### Windmill Rise (build Level 2): home, morning
- **Arrive:** Pip steps out of his map cottage's garden gate. The windmill turns on the hilltop.
- **Who's here:** Aunt Vellum at the mill; Bramble passing through, stuck outside town; Thornbugs in the turnips.
- **The story:** Vellum shows him the blotted Atlas and gives him **the teacher's Spyglass**. He surveys his own
  hill first.
- **What the map was wrong about:** the old sheet draws the creek dead straight. After the second pin the ink
  wriggles into its real bends.
- **The teacher's trail:** a note pinned inside the windmill cap: the teacher's last plan, "north, to finish
  the last sheet".
- **Leaving:** three roads, all signposted: west to Mirrormere, east to the Cove, north to the raised drawbridge.
- **Far away:** the peak with the glint on the north horizon (Starwatch Peak), visible from the windmill.

### Conch Cove Extended (build Level 1): warm, busy, a water machine
- **Arrive:** from the west, where the grass turns to sand.
- **Who's here:** Odo, whose wheel stopped when the sluice jammed; Shellback; Bramble resting on the bridge;
  Snapclaws pretending to be sandstone blocks.
- **The story:** fix the sluice, get the mill turning, blow the three conch posts in order, and the giant clam
  opens on the **Conch Horn**. Bramble lights up when he sees it: that's the horn that signals the drawbridge.
- **What the map was wrong about:** the dry mill race isn't on the sheet; with the water running, its blue ink
  draws itself in. The blot wipes off Hermit's Strand.
- **The teacher's trail:** Odo remembers the teacher passing through "years back, measuring my wheel with a
  bit of string".
- **Can't do yet:** the sparkle behind the waterfall. The falls knock Pip back until he has the Thistle Shield.

### Mirrormere (build Level 3): still, misty, the calm one
- **Arrive:** from the east, along a boardwalk through the reeds.
- **Who's here:** Fennimore on the jetty; Mosslugs on the planks; a Glimmerwing in the reeds.
- **The story:** the half-sunk belfry. Local legend (Fennimore) says one ring of its bell and the tower stands
  whole, like its reflection. It's true, for 25 seconds. The **Thistle Shield** waits in the top room that only
  exists in the reflection.
- **What the map was wrong about:** the pins here are sounding buoys. Join all three and the depth rings show a
  shallow causeway nobody knew about, and from then on Pip can see it and wade it.
- **The teacher's trail:** the teacher's initials scratched inside the belfry's top room, the room that only
  exists in the reflection. The teacher got there too.
- **Leaving:** north up the fish ladder beside Heron's Weir, toward Amberfall.

### Amberfall (build Level 4): giant golden forest, heights
- **Arrive:** from the south, up the weir from Mirrormere, beside the beaver dam.
- **Who's here:** Old Rootback asleep as a hill across the path; Bramblehogs in the maze (and in his oak);
  Glimmerwings nesting in the Great Amber Tree's crown.
- **The story:** with the Conch Horn, blow it on the mossy hill and the hill stands up. Rootback is cross:
  Bramblehogs are nesting in his oak. Chase them off his shell and he becomes a friend. At the crown, the
  **Gale Feather**.
- **What the map was wrong about:** the old sheet shows a hill across the path. After the ride the ink hill is
  crossed out and a dotted loop labelled "Rootback's Round" draws itself.
- **The teacher's trail:** the ranger's lookout tower has the teacher's old survey mark carved in its rail,
  pointing north.
- **First hint the blot is more than ink:** an ink-black puddle at the burnt clearing that wasn't on any map
  (the survey kit's ink blot model). Nothing happens yet. It's just wrong.
- **Leaving:** the updraft at the north edge (with the feather), and east through the burnt bramble gate toward
  Bramblewick.

## 7. Threads that run through all four

1. **The peak with the glint** on the north horizon in every outdoor level, at the right compass bearing,
   getting bigger. It's where the teacher was headed.
2. **The teacher's trail:** one small find per level (a note, a memory, initials, a carved mark), always
   pointing north. Optional to find, but together they tell the teacher's route.
3. **Bramble locked out of his own town:** he appears in the Rise and the Cove, asking for the horn. When Pip
   lowers the drawbridge, he's the first one across, and his shop opens in Bramblewick.
4. **Map fragments:** each level's best secret gives one. Each carries one star; later they form the Tortoise
   constellation at Starwatch Peak, and the Rise's fragment shows the Frog Choir's order for Mirrormere.

## 8. Changes needed in what's already built

| Level (branch) | Change |
|---|---|
| Windmill Rise (`levels-2`) | Aunt Vellum hands over the Spyglass (add it to her lines and as an item). Her first line stays. Bramble says "Morning", not "Evening" (the Rise is a morning level), and says he's locked out: "The bridge went up while I was out on my rounds. Somebody find that horn!" |
| Conch Cove Extended (`epic-levels`) | Bramble's lines: same "locked out" story. When Pip has the horn, Bramble's line changes: "That's the bridge horn! Blow it at the drawbridge and I can go home." Odo's third line could carry the teacher memory. |
| Mirrormere (`levels-2`) | Fine as built. Add the teacher's initials in the belfry's reflection room when the shield is placed. |
| Amberfall (`levels-3`) | Old Rootback starts asleep as a hill until the Conch Horn (decision C). His stops still work by standing still, *after* he's woken. Add the lookout's carved mark and the ink puddle at the burnt clearing as grey boxes. |

## 9. Decisions

Approved by Christopher on Dec 1: **A** the blot is ink that ran wild at the edge of the world (just ink until
late in the game) · **B** the journey starts at Windmill Rise · **C** Old Rootback sleeps until the Conch Horn
wakes him · **D** the teacher is a separate, missing character.

**Still open, E: how Level 0 fits.** Level 0 (the Conch Cove demo) teaches the player how to play, and the
journey starts at Windmill Rise. Proposed: **Level 0 is a memory.** It's Pip's last lesson with his teacher,
years ago, at the cove: walking, jumping, the blade, a chest, coins, and one survey pin planted with the
teacher's own spyglass. The teacher speaks the tutorial's few lines. It ends with the teacher tying the teal
scarf round Pip's neck and heading north. Then the game cuts to the present: Windmill Rise, the morning the
blotted Atlas arrives. That teaches the controls, introduces the teacher the player will spend the game
looking for, and explains why the cove feels familiar when Pip gets there for real in Level 1.

## 10. The teacher: what's needed

- **A name.** Christopher's choice. Ideas: Rennick, Ashby, Old Marlowe.
- **A character sheet**, in the same style as every other sheet. Proposed prompt (change anything):

```
The Cartographer, an elderly grey-muzzled fox mapmaker in a long weathered travelling coat with many pockets,
a teal scarf, a leather satchel stuffed with rolled maps, a brass spyglass case on the belt and a tall walking
staff topped with a small brass compass. Low-poly faceted 3D game model, flat-shaded triangular facets with
visible hard edges, each facet filled with a chunky pixel-art texture (visible square pixels, light colour
noise), PS1-era JRPG look, cute chibi proportions, bright saturated high-contrast colours, soft warm key light
from upper left, plain warm tan background #E3BF95, centred, no text, no watermark. Turnaround sheet: front,
three-quarter front, side, three-quarter back, back. Same scale, standing on one shared baseline, evenly
spaced, orthographic camera, neutral standing pose with arms slightly away from the body.
```

- **Where the teacher appears:** Level 0 (the memory), as notes and marks along the trail in every level, and
  at the very end.
- **A thread that's already drawn:** the four surveyor statues planned for Meridian Vault are a fox, a tortoise,
  an owl and an otter. They can be the teacher's old survey party: the teacher, young Old Rootback, Aunt
  Vellum and Odo's grandfather. Nothing in levels 1 to 4 has to change for this; it just gives the Vault its story.
