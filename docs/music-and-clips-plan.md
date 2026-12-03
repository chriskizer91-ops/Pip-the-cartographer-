# Pip the Cartographer: music clips, story clips and the advert (the plan)

Hub document, Dec 2, 2026. **A plan only: nothing here is being built yet.** Christopher is making music in Suno
(short clips for each level, to play between levels) and exploring video (an advert for the game). This says
where those fit, what form to make them in, and the steps to build when he says go.
Project copy: `claude/pip-music-and-clips-plan.md`. Read it with `claude/pip-story.md`.

---

## 1. What we're planning for

| Thing | In the game? | What it is |
|---|---|---|
| **Level clips** (Suno) | yes | a short piece of music for each level, played in the moment between levels |
| **Story clips** | yes | short scenes at the story's big moments: some made in the game itself, a few as video |
| **The advert** | no | Christopher's own video about the game. The game can help him film it (section 6) |

## 2. Where the clips play: the journey screen

Today each level is its own page, so there is no "between levels" yet. The game needs one **game shell** that
loads one level at a time, keeps the save, and handles going from one level to the next.

**Proposed look for the moment between levels:** Pip's parchment Atlas fills the screen. An ink line draws his
route from the sheet he's leaving to the sheet he's going to, while that level's music clip plays. The new sheet's
name writes itself in. Then the camera swoops down into the level, as it already does on arrival.
- A level clip is 6 to 15 seconds. A tap skips it, after the first time it has been heard.
- The first time Pip reaches a level, its clip plays in full. After that a short version, or the tap skips.
- Later, the Atlas menu can replay any clip already heard (a small "music box": a reward, not a menu to manage).

## 3. Music from Suno

### 3.1 Three kinds of track

| Kind | Length | Plays | Name it |
|---|---|---|---|
| **Level clip** (what Christopher is making now) | 6–15 s | on the journey screen, arriving at that level | `clip_<level>.mp3` |
| **Level theme** (optional, later) | 1.5–3 min, loops | quietly in that level, in place of "Unhurried Exploration" | `theme_<level>.mp3` |
| **Story cue** | 3–8 s | over a story moment (the hill stands up) | `cue_<moment>.mp3` |

Level names for files: `cove`, `rise`, `mere`, `amber`, `deep`, `town`, `gale`, `vault`, `star`, `blank`.

### 3.2 How to send them
- Send each one in the chat as soon as it's done, any format Suno gives (mp3 or wav), and say which level or
  moment it's for. Several at once is fine.
- We do the rest:
  - save it to `audio/music/` with its name
  - trim the silence at each end and add a short fade
  - match its loudness to the game's music (about -20 LUFS, like "Unhurried Exploration"), so no clip jumps out
  - convert it to a 128 kbps mp3 (a 12-second clip is about 200 KB)
  - for a theme, find the bar where it loops cleanly
  - add it to `audio/sounds.json` marked "not approved" until Christopher has heard it in the game
- **Ear test:** each clip gets played on the journey screen in a test page with the arrival swoop, so
  Christopher hears it in place before it's approved.

### 3.3 Keeping the levels sounding like one game
A few words to keep in every Suno prompt help the clips sit together. Proposed, for Christopher to change:
"PS1-era JRPG, warm storybook, small ensemble, gentle, Final Fantasy IX feel", then one line per level:

| Level | Mood line |
|---|---|
| Windmill Rise | home, morning, a hopeful tune on accordion or flute, a windmill's turning rhythm |
| Conch Cove | sunny cove, steel drum or marimba, waves, a conch-shell horn motif |
| Mirrormere | misty still lake, harp and soft bells, slow and reflective |
| Amberfall | golden autumn forest, woodwinds and plucked strings, a slow giant's walk in the bass |
| Lantern Deep | glowing cave, music box and soft synth, echoing, a little mysterious |
| Bramblewick | town square, fiddle and drum, cheerful and busy |
| The Blank Quarter | sparse piano on paper-quiet, the home tune coming back at the end |

One idea that ties it all together: the **home tune** from Windmill Rise comes back, changed, in later clips,
and fully in the finale.

## 4. Story clips: in the game, or as video

There are two ways to make a story moment. Most should be made **in the game**; a few might be **video**.

| | In the game (a scripted scene) | Video |
|---|---|---|
| How | the game's own models and camera: the camera moves on a set path, characters play their moves, lines show, a story cue plays | a finished film Christopher makes in his video tools, played full screen |
| Looks | exactly like the game; Pip is the real Pip | anything he can make: storybook painting, big effects |
| Size | almost nothing | about 2–5 MB for 10–30 seconds |
| Best for | moments inside a level | the opening and the ending, where the game's look doesn't have to hold |

**Video clips, when made:** MP4 (H.264, with AAC sound), 720 × 1280 upright to fill the phone, or 1280 × 720 with
bars; 10 to 30 seconds; under 5 MB each; the music in the video itself. Each plays once (the game remembers it), a
tap shows a Skip button, and the Atlas menu can replay it.

### 4.1 The story's big moments (from `story.md`)

| # | Moment | Level | Proposed form | Needs |
|---|---|---|---|---|
| 1 | The last lesson: the teacher ties the teal scarf on Pip and walks north | Level 0, its end | video or in-game | story decision E, the teacher's model |
| 2 | The blotted Atlas arrives at Windmill Rise | the game's start | **video** (storybook) | the teacher's name |
| 3 | The drawbridge comes down; Bramble heads home | Windmill Rise | in-game | drawbridge sound |
| 4 | The clam opens on the Conch Horn | Conch Cove | in-game | conch sounds |
| 5 | The belfry stands whole for 25 seconds | Mirrormere | in-game | bell sound |
| 6 | The hill stands up: Old Rootback wakes | Amberfall | in-game | Rootback sound |
| 7 | Through the waterfall into Lantern Deep | Conch Cove to Lantern Deep | in-game | Lantern Deep's story |
| 8 | The first Blotling | a later level | in-game | Blotling model |
| 9 | The finale: the teacher found, the Atlas signed, the level builder handed over | the Blank Quarter | **video**, then in-game | most of the game |

Moments 3 to 6 are in levels being built right now, so they come first. Each is a few seconds of camera and cue,
not a cutscene to sit through.

## 5. How it gets built, in order (when Christopher says go)

1. **The game shell.** One game that loads a level at a time:
   - a title
   - the save (the journey flags already kept on the phone)
   - the world map's roads between levels
   - published as several files, not one huge page, so music and video load only when needed (a published game
     can carry many files, each up to 32 MB)

   It's needed anyway: one page with every level would be far too big.
2. **The journey screen**, with the level clips (section 2).
3. **A scene player:** a small shared file (`shared/scene.js`) that runs a scripted moment from a short list (camera
   positions over time, who plays which move, which line shows, which cue plays). First example: Old Rootback
   standing up.
4. **A video player:** full screen, Skip, plays once, replayable.
5. **The music box** in the Atlas menu.

The hub plans each step and briefs whichever session builds it. Steps 1 and 2 touch everything, so they wait until
the first five levels are filled and playable.

## 6. The advert (not in the game)

The advert is Christopher's own film. What the game can give him, if he wants it, is a **film page**:
- each level with every button, counter and message hidden (the levels already have a still mode for screenshots)
- the camera flying slowly along a path through the level, or circling Pip, at 16:9 or upright
- Pip walking a set route on his own

He screen-records it on the laptop and cuts it with his Suno music. It's quick to make once he asks.

## 7. What's needed from Christopher (no rush)

- The Suno level clips as they're done, each named for its level.
- A yes or a change on the journey screen's look (section 2).
- Which story moments should be video and which in-game (section 4.1 has a proposal).
- Story decision E and the teacher's name and character sheet: moments 1, 2 and 9 depend on them.
