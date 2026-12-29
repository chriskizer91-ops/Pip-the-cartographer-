# The opening film of *Pip the Cartographer*: brief for everyone who makes shots

2:30, 24 pictures a second, 1920 x 804 in a 16:9 frame, cut to Christopher's song *Harp and Grime*. It plays before the game
starts. It must feel like the opening cinematic of a very big game: real drama, real scale, real light. Drawn slowly in
Blender's Cycles from the game's own models. Shot list with exact times: `cutlist.py` (run it).

## The story in five lines
1. A pen draws the Great Atlas, ten sheets that are the whole world. The ink runs wild and swallows every land but one little hill.
2. That hill is home. Aunt Vellum gives Pip, a young fox, his missing teacher's spyglass and the blotted Atlas.
3. *A map is only true once you've stood on it.* So he goes and stands on it: the cove, the mere, the amber wood, the deep.
4. In the dark the ink on the map moves. He stands in the map itself: bare paper, a black tide, nowhere left to run.
5. He plants the brass pin. Colour floods out and the whole world stands up out of the page. One sheet is still blank. North.

## Rules that may not be broken
- **Never redesign a character.** Use the game's models as they are. Pip never speaks. His eyes are never covered; he is never quite still.
- The teacher is never shown, named or suggested as a figure. Only his things: spyglass, quill, a teal ribbon, an arrow north.
- The ink marks **the map**. Never show it destroying the real land. It has no face and no eyes (that is the finale's secret). No villains; foes are animals defending their patch.
- Animals only: no people, no witches. Nothing copied from other games.
- **Nothing solid snaps, hops or twitches on a beat.** Movement swells for .25 s and *arrives* on the hit. Light, sparks, splashes and cuts may be sudden.
- No more than 3 flashes in a second, never a white-out of the whole picture.
- No game things: no coins, no HUD, no prize beams, no invisible-wall look. No text in your shots (titles are added later).
- Facets stay hard (flat shaded). It is a storybook made of folded paper and light, not smooth plastic.

## What makes it look like a film and not like a game
- **One idea a shot.** One slow, sure camera move with weight (a crane, a dolly, a drone), and something that changes inside it. An even speed is dull; ease with `curve`, or `glide` when the move is cut into and out of.
- **Three depths in every picture:** something dark and soft close to the lens (grass, leaves, a rock, a branch), the subject, and far things in haze.
- Subject on a third, or dead centre when it is monumental. Look for silhouettes: subject dark on light or light on dark. Must read in half a second on a phone.
- **Light from behind or the side.** The sun is a character: rim light on Pip's ears and scarf, long shadows, translucent leaves. Choose the sun direction for the shot (`S.sky('dawn', sun=(x,y,z))`: the direction TOWARD the sun). Add a soft fill `S.area(...)` or a warm lamp only when a face goes black.
- Scale: put Pip small against big things, low cameras for giants, long lenses (fov 15-30) for compression, wide (fov 60-75) close to moving things.
- Shallow focus on faces (fstop .8-2 with fov 20-40; the world is 1 unit = 1 m and Pip is 2.7 m tall, so use even smaller numbers if needed), deep on landscapes.
- Speed: low camera, things rushing past close to the lens, motion blur is on.
- Different shot sizes and sides from cut to cut. Look at your neighbours in the list.
- Air: drifting leaves, motes, birds, mist. Always a little, never confetti.
- Real contact: feet on the ground (`L.y(x,z)`), no sliding (path speed must match the walk: run is about 8.2 m/s, walk about 2.6 m/s at clip speed 1; check a strip of pictures), nothing cut through by anything, camera never inside a wall or a tree.

## The kit (`filmkit.py`, `level.py`, `actors.py`, `sets.py`: read them first, they are short)
Python: `/tmp/claude-0/s/749283666401/scratchpad/venv/bin/python`. Work in `/home/user/Pip-the-cartographer-/film/opening`.
All coordinates are the game's: metres, x east, y up, z south (north is -z), models face +z, `TRS(p, yaw, pitch, roll, s)`.
```python
from filmkit import *; from actors import Actor, blinks; from sets import *
def b1(S):
    L = S.level('windmill-rise', drop=['pip', 'npc:vellum'])      # drop = leave out by who; keep=lambda m: ... ; forest=1. grass=1.
    S.peaks(); S.clouds(az=(-90, 90)); birds(S)
    P = Actor(S, 'pip', [(-9, 'run', 0, 1), (1.2, 'jump', 0, 1)], lambda t: TRS((x(t), L.y(x(t), z(t)), z(t)), yaw), faces=blinks(3))
    L.lawn((x, y, z), 9, 40000)                                    # thick grass near the lens
    drift(S, 'leaves', 80, ((..), (..)))                           # leaves, petals, motes, paper; burst=... for explosions
    S.cam(lambda t: dict(eye=.., at=.., fov=.., focus=.., fstop=.., roll=..))
SHOT = {'b1': (b1, 'dawn')}
if __name__ == '__main__': run(SHOT)                               # python home.py b1 --still 0.3,1.7,3.2
```
- `S.T` seconds of the shot, `S.start` film time of its first picture: a hit at film time H is at `H - S.start` here. Shot time t runs 0..S.T.
- Skies: `dawn day cove mist amber cave night`; any value can be changed: `S.sky('amber', sun=(..), hazed=200)` (hazed = how far you see).
- Models and clip names: `/tmp/claude-0/s/749283666401/scratchpad/rep_14461.md` section 7-8 (all dumped at 30 fps for every clip). Levels, landmarks, good camera places: `rep_12399.md` section 5. Story and canon: `rep_20784.md`. Pictures of every level: `readers/levels/contact_sheet.jpg`.
- Close-ups of Pip: the game model with its painted faces (`faces=[(t,'determined'),…]`: neutral happy determined hurt surprised worried smug blink). 3/4 views flatter him, pure profile does not.
- Things in his hand: read where a part is with `P.M('body/armR/elbowR', t)` and hang another Actor on it (`path=lambda t: P.M(..) @ offset`). Pip's `plant` clip already holds the spyglass, `read` the map. In Pip, `armL`/sword is on his -x side.
- `extra=lambda part, t: matrix` adds your own turn to a part (a head that looks somewhere, a hand that rises).
- Level parts are Blender objects in `L.objs` (name has who); hide or move one with `S.move(obj, f)`. `L.y(x, z, top=)` = ground height.
- Emission does not light the room unless you add `S.lamp(...)`: put a lamp by every flame, window or glowing thing that matters.
- Extra material: `S.plain`, `S.vcol`, `S.paint`, or `S.mat(key, lambda N: shader)`.
- Improve a kit file only if you must, and only by adding (others are using it at the same time). Tell the hub in your report.

## Drawing on a shared computer (four processors for everybody)
- `Stage()` waits for one of two seats, so build and draw in one go and end. Never leave a process running, never start your own long render, never render `--frames` except a short strip to check a movement (`--frames --from a --to b --every 4 --w 480 --spp 2`).
- Explore at `--w 480 --spp 2` with many times in one call (`--still 0,.8,1.6,2.4,3.3`): a picture then costs one or two seconds after the scene is built. Check composition and movement this way.
- Judge the finish at `--w 1280 --spp 5` (the film's real quality), one or two times a shot. Look at it with Read, at full size, and be hard on it: would this stand in a trailer for a very big game?
- Aim for less than 12 s a picture at 1280 with 5 spp and 4 processors: drop meshes nobody sees, keep lamps few, avoid glass and volumes, no more than ~8 million triangles.
- Pictures land in `/tmp/claude-0/s/749283666401/scratchpad/film/stills/<shot>_<time>.jpg`. Finals are drawn by the hub.
- `sheet.py out.jpg columns w h files…` (in the scratchpad) makes contact sheets. If a call would take longer than about 100 s, run it in the background and wait for it in steps.
- Write only your own file(s) in this folder, scratch files in `/tmp/claude-0/s/749283666401/scratchpad/work/<your label>/`. No git commands.

## Hand in
Your file with every shot working; a finished-quality still at three moments of each shot; a report: per shot one line of what it shows, what lands on which hit, the measured seconds per picture, the `step` you recommend (2 only when nothing moves fast), grade wishes for `cutlist.LOOK` (exposure, sat, warm, glowk, tint), and what you are not happy with.
