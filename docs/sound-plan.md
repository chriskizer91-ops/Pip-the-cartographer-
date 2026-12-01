# Pip's sound plan

The sounds came with the Clover Hill museum (`reference/clover-hill-museum/assets/sfx/`, 81 files). Pip's own set is in **`audio/`**: 52 files for 40 game moments. The list of which sound plays when is **`audio/sounds.json`**. To hear them all, open **`audio/index.html`**, which is also published as the artifact "Pip's Sound Legend".

**Approved (Dec 1, 2026):** Christopher listened to all 40 and confirmed every one as good, including the 14 made here in code. They are the game's sounds now; nothing below is waiting to be replaced. What's still to make is the *new* sounds in the last section (creatures, the conch notes, and the other levels' places).

## What was picked, and why

The museum has four sets of sounds, one per zone, each in a different style. **Zone 2, the PS1 creek, is Pip's era**: it is recorded at 22 kHz, a little soft and crunchy like a PS1 game. So Pip uses that set as it is wherever it has a sound. Where it has none (sand, wading, bounce mushroom, sea, wind), the sound is borrowed from another zone and turned down to 22 kHz with its top softened, so it sits with the rest.

| status | count | meaning |
|---|---|---|
| keep | 16 | the PS1 creek sound as it is |
| matched | 10 | borrowed from zones 1, 3 or 4, then turned to 22 kHz |
| made-here | 14 | made in code (`tools/sound-standins.py`) because the museum has nothing like it. Approved as they are. |

The loudness of every new sound was checked against the creek set: effects average between -24 and -34 dB, and footsteps between -33 and -37 dB, the same as the creek set's own.

## Sword and squash: both are in

The museum's Pip had no sword. He beat thornbugs by jumping on them. Our Pip does both:

- **Slash:** a swing sound on every attack, cycling 3 takes so a combo never repeats. A *hit* sound if the blade connects with a foe, a *clink* if it hits rock, a plain wall, a curled bramblehog or a rootback shell, and a *poof* when the foe is beaten.
- **Squash:** landing on top of a foe from above while falling. The foe takes a hit (small foes are beaten), Pip bounces up (the museum uses an upward speed of 8.5) and the *squash* sound plays. **The shared play code (`shared/play.js`) doesn't do squashing yet.** The level-builder conversation adds it. The museum's version, which detects landing on a foe and bounces Pip off, is in `reference/clover-hill-museum/index.html`; search for `SFX.ev('stomp')`.

## How the game should play them (borrow from the museum)

The museum's sound player is the part to copy: search its `index.html` for `/* ---- the graph ---- */`. It is about 120 lines and does all of this:

- one sound mixer started by the first tap (phones need a tap before sound), paused when the screen locks or the tab is hidden
- separate volume groups: music, places, effects, steps
- each footstep picks one of 3 takes, never the same one twice in a row, and wobbles the pitch by ±4%
- footsteps follow the ground under Pip: in our rooms that is grass `g c m`, stone `b` and wall tops, sand `d p` and beach, wood on bridges and docks, wade in shallow water
- landing makes a sound only from a real fall (falling speed over 5.5), louder the harder Pip lands
- coins grabbed quickly one after another cut the last ring short, so they chain and don't pile up
- placed sounds (waterfall, torch, windmill, chimney, foghorn, thornbug chitter) get quieter with distance and pan left or right with the camera
- the background sound crossfades when Pip walks to another room
- the music volume button cycles 1–6 and off

Put it in a new file, `shared/sound.js`, read `audio/sounds.json`, and call it from `shared/play.js` at each moment named in the json's `when` lines.

## Prompts for new sounds (and optional upgrades)

Items 1–11 and 13–15 below are **optional upgrades** of sounds that are already approved; only make them if Christopher wants a richer version later. Item 12 (the creatures' own sounds), items 16–17 (conch) and the places list are **still needed**. Use these in the same sound generator that made the museum sounds. Make each as a short single sound with no music and no voice. Then turn it to 22 kHz to match: `ffmpeg -i in.mp3 -af "lowpass=f=8500,aresample=22050" -ac 2 -ar 22050 -b:a 80k out.mp3`. Save an upgrade over the old file's name in `audio/sfx/`; add a new sound as a new entry in `sounds.json` with `approved: false` until Christopher hears it.

**Sword**
1. `pip_sword_swing_1..3`: "Quick light sword swing whoosh, a small blade cutting the air fast, retro PS1 action game sound effect, 0.25 seconds, dry, no impact". Make 3 takes.
2. `pip_sword_hit`: "Small sword slash hitting a soft creature, short thwack with a crunchy cut, cartoon PS1 adventure game hit sound, 0.3 seconds, no voice".
3. `pip_sword_clink`: "Small sword blade clinking off hard stone, bright metallic ping with a tiny scrape, PS1 game sound effect, 0.4 seconds".
4. `foe_poof`: "Small forest creature defeated, soft pop then a puff of dust, cute retro game enemy-vanish sound, 0.5 seconds".

**Moving**
5. `pip_roll`: "Small fox doing a quick forward roll on dirt, soft whoosh and a scuff of earth, PS1 game sound effect, 0.4 seconds".

**Treasure**
6. `find_small`: "Picking up a small treasure in a retro adventure game, three rising bell notes, warm and short, 0.8 seconds".
7. `heart_get`: "Retro game heart refill pickup, two warm rising notes, gentle chime, 0.6 seconds".
8. `chest_open`: "Old wooden treasure chest creaking open, then a soft sparkle chime, PS1 adventure game, 1.3 seconds".
9. `wall_break`: "Cracked stone wall breaking apart, sharp crack, low rumble and small stones tumbling, retro game secret-found sound, 1 second".
10. `spikes_up`: "Metal spike trap springing up from the floor, quick sharp shink, PS1 dungeon game, 0.3 seconds".

**Creatures**
11. `foe_alert`: "Small bug creature noticing the player, short rising chirp, retro game enemy alert, 0.3 seconds".
12. New ones for the creatures on `main`: thornbug lunge ("quick hiss and scuttle"), puffcap spore lob ("soft mushroom puff and a pop"), glimmerwing flash ("wings snapping open with a shimmering sparkle"), bramblehog curl and rolling ball ("leaves rustle, then a rolling thorny bundle"), rootback stomp ("huge heavy foot slam, ground thud, wood creak", for the screen shake), mosslug guard ("wet squish and a soft slurp"). Add each to `sounds.json` under group `Creatures`.

**Map**
13. `map_unfold`: "Old paper map being unfolded on a wooden table, crisp parchment rustle, 0.7 seconds".
14. `map_scribble`: "Pencil sketching quick strokes on rough paper, steady, can loop, 1.2 seconds".
15. `map_pin`: "Small wooden survey pin pushed into a map on a table, a light wooden tock, 0.25 seconds".

**Conch Cove's puzzle (Day 9)**
16. `conch_1..3`: "Blowing a large conch shell horn, one long warm note, slightly breathy, 1.5 seconds". Make three takes at a low, middle and high pitch: the three-note order the conch posts play. Or make one, and the game plays it at three speeds (0.8, 1.0 and 1.26) for the three notes.
17. `conch_wrong`: "Conch shell horn note that falls flat and fades", for a wrong order.

**Places still missing for the epic levels** (make them as 20–30 second loops that fade in and out smoothly): cave drips and wind for Lantern Deep, town murmur and a well for Bramblewick, deep forest with creaks for Amberfall, gusts and flapping cloth for Galecrest, low machine hum for Meridian Vault, night crickets and a soft wind for Starwatch Peak, near-silence with faint pencil sounds for the Blank Quarter. Gulls and waves on rocks would add to the sea bed for Conch Cove.

## Your marks

On the listening page, mark a sound **Change** (with a note), tap **Copy my notes**, and paste them into the chat. Changes go in this file and in `sounds.json`.

## Not done yet (for whoever builds it)

- `shared/sound.js` (the player) isn't written, and nothing in `shared/play.js` calls sounds yet.
- Squash (landing on a foe) isn't in `shared/play.js` yet.
- The camera is no longer fixed (see `docs/level-builder-notes.md`). Placed sounds should pan from the camera's current direction each frame, not a fixed one.
