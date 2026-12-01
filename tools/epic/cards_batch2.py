# Writes models/<group>/models.txt, .gitignore and one TASK.md per model for Batch 2 (Windmill Rise and Mirrormere).
import os
R = '/home/claude/work/'; A = 'art/reference/epic/'
GROUPS = {
 'homestead': [
  ('cottage', "Pip's map cottage", 'makeMapCottage', 'H2_pip_s_map_cottage.png', 'four views: top-left front (round teal door, big round map window), top-right side, bottom-left back (small round window), bottom-right three-quarter', '7 m round', '3,000 (ceiling 5,000)', 1024, 'prop',
   'the round teal door is its own piece on a hinge (play("open") / play("close")); the big front window glows warm (atlas alpha) and the map table drawn inside it must read through the window (model the table and map inside, painted from the window area of the art); the two lanterns glow; the laundry post with the teal cloth, the scroll rack, the chimney, the flowers and moss on the thatch are all drawn parts. Thatch tufts and flowers sway lightly.', 'models/coveworks/watermill (building from four views)'),
  ('scarecrow', 'Scarecrow', 'makeScarecrow', 'K3_farm_kit.png', 'top row, FIRST (straw hat, red scarf, one arm pointing)', '2.5 m', '300', 256, 'prop',
   'the pointing arm is its own piece on a pivot at the shoulder (userData.setPoint(yaw) aims it; the level points it at things); straw tufts sway.', 'models/coveworks/conchpost, models/survey/surveypin'),
  ('well', 'Stone well', 'makeStoneWell', 'K3_farm_kit.png', 'top row, SECOND (tiled roof, crank, bucket)', '2 m', '400', 256, 'prop',
   'the shaft is HOLLOW (an open ring of stones with a dark inside) so Pip can jump down it: report userData.shaft = { r (inside radius), y (rim top) }. The crank turns and the bucket is its own piece (play("crank") lowers and raises it).', 'models/coveworks/sluice (crank), models/coveworks/blockstack (stones)'),
  ('laundry', 'Laundry line', 'makeLaundryLine', 'K3_farm_kit.png', 'top row, THIRD (two posts, rope, three cloths)', '4 m', '200', 256, 'prop',
   'the three cloths sway in the wind (sw_ weights 0 at the pegs, 255 at the hems); posts and stones still.', 'models/palms/fern (sway), models/coveworks/jetty (posts, rope)'),
  ('turnips', 'Turnip patch', 'makeTurnipPatch', 'K3_farm_kit.png', 'top row, FOURTH (a bordered bed with six turnips)', '2 x 2 m', '150', 256, 'prop',
   'static; leaves sway lightly. Each turnip placed once where drawn.', 'models/palms/coconutpile, models/palms/fern'),
  ('haystack', 'Haystack', 'makeHaystack', 'K3_farm_kit.png', 'middle row, LEFT', '2 m', '200', 256, 'prop', 'static; rope band modelled.', 'models/coveworks/clam (ribbed round solid)'),
  ('wheelbarrow', 'Wheelbarrow', 'makeWheelbarrow', 'K3_farm_kit.png', 'middle row, RIGHT', '1.5 m', '250', 256, 'prop',
   'the wheel is its own piece on its axle (turns when the level moves it: userData.setRoll(angle)).', 'models/coveworks/sluice (wheel on a pivot)'),
  ('drawbridge', 'Drawbridge', 'makeDrawbridge', 'K3_farm_kit.png', 'bottom row: LEFT = raised, RIGHT = lowered (two drawings of the same bridge)', '4 m wide, 8 m long when down', '800', 512, 'prop',
   'two stone towers with orange banners; the deck hinges at its near end: userData.setDeck(0..1) (0 = up, 1 = down), play("lower") / play("raise") over about 2.5 s; the chains stretch from the tower rings to the deck tip at every angle. The lowered deck is a walkable floor (userData.floor when down). Fit the raised and lowered drawings with the same mesh. The card says 8 m long; follow the drawing\'s proportions and report the length you get.', 'models/coveworks/clam (one mesh, two drawings), models/coveworks/bucketlift (stretching ropes)'),
  ('vellum', 'Aunt Vellum, barn owl mapmaker (NPC)', 'makeAuntVellum', 'C4_aunt_vellum.png', 'five views left to right: front, front three-quarter, side (facing left), back three-quarter, back', "a little taller than Pip (about 3 m to the head top)", '2,500 (ceiling 5,000)', 512, 'creature',
   'idle, walk (moving = true, a waddle), one-shots talk, nod, give (she holds out a scroll or item with one wing and brings it back). Glasses, the teal patterned shawl, the satchel and strap, the rolled scrolls, the boots are drawn parts; wing feathers with purple tips. The scrolls in her satchel are their own piece (the "give" one-shot lifts one).', 'models/covefolk/odo (NPC on this kit), models/bramble'),
 ],
 'mere': [
  ('belfry', 'The Sunken Belfry, two states', 'makeSunkenBelfry', 'H3_the_sunken_belfry.png', 'top row = LEANING half-sunk version (front, side), bottom row = STRAIGHT whole version (front, side)', '5 m wide, 12 m tall when whole', '4,000 each (ceiling 6,000)', 1024, 'prop',
   'ONE make function with { state: "sunk" | "whole" } giving two meshes matched in size (the whole one is shown upside down as the lake\'s reflection, so its proportions must match the sunk one where they overlap). Bell is its own piece and swings (whole one); the round window glows on the whole one; the door is drawn on both. Water at the sunk one\'s foot is NOT part of the model (the level has the lake). Report both triangle counts and the sunk tower\'s lean angle and waterline height.', 'models/coveworks/watermill'),
  ('willow', 'Weeping willow', 'makeWillow', 'K4_wetland_kit.png', 'top row, LEFT', '7 m', '900', 256, 'prop', 'the hanging fronds sway (sw_ weights); flowers at the foot placed once.', 'models/palms/coconutpalm, models/flora (Oak)'),
  ('cattails', 'Cattail reeds', 'makeCattails', 'K4_wetland_kit.png', 'top row, MIDDLE', '1.5 m', '100', 128, 'prop', 'sway. The small water pool at the foot is NOT part of the model; the stones are.', 'models/palms/beachgrass'),
  ('lilypad', 'Lily pad with flower', 'makeLilyPad', 'K4_wetland_kit.png', 'top row, RIGHT', '1 m (the level scales up big ones)', '40', 128, 'prop',
   'flat floor (userData.floor = { y, r }); the flower is part of it. Keep it at 40 triangles: it is used many times.', 'models/palms/hibiscusflower'),
  ('mooring', 'Mooring post', 'makeMooringPost', 'K4_wetland_kit.png', 'middle row, LEFT (post with rope coil and trailing rope)', '1.5 m', '120', 128, 'prop', 'static.', 'models/coveworks/jetty (rope turns)'),
  ('raft', 'Log raft with pole', 'makeLogRaft', 'K4_wetland_kit.png', 'middle row, MIDDLE', '3 x 3 m', '300', 256, 'prop',
   'flat floor on the logs (userData.floor = { y, w, d }); the pole is its own piece (the level can lift it).', 'models/coveworks/jetty, models/palms/driftwood'),
  ('buoy', 'Bell buoy', 'makeBellBuoy', 'K4_wetland_kit.png', 'middle row, RIGHT', '2 m', '250', 256, 'prop',
   'bobs gently (whole model, in anim); the bell is its own piece on a pivot in its frame: play("ring") swings it hard and settles. y = 0 is where the waterline sits (report how much hangs below).', 'models/coveworks/conchpost (swinging piece)'),
  ('heron', 'Heron statue', 'makeHeronStatue', 'K4_wetland_kit.png', 'bottom row, LEFT', '2.5 m', '400', 256, 'prop', 'static stone; flowers at the plinth placed once.', 'models/survey/surveypin'),
  ('frogstone', 'Frog standing stone', 'makeFrogStone', 'K4_wetland_kit.png', 'bottom row, MIDDLE', '2 m', '300', 256, 'prop', 'static stone; moss painted from the art; flowers placed once.', 'models/survey/surveypin'),
  ('boardwalk', 'Boardwalk on stilts', 'makeBoardwalk', 'K4_wetland_kit.png', 'bottom row, RIGHT', '4 m section; sections tile end to end', '200', 256, 'prop',
   'flat plank floor (userData.floor); ends flush at z = -2 / +2 so sections tile seamlessly.', 'models/coveworks/flume (tiling), models/coveworks/jetty'),
  ('pondskater', 'Pondskater (foe)', 'makePondskater', 'C5_pondskater.png', 'four views: top-left front, top-right three-quarter, bottom-left side, bottom-right top-down', '1.5 m across the feet', '1,000 (ceiling 1,500)', 512, 'creature',
   'skate glide on water (moving = true: the legs push in pairs and the body glides; feet stay on y = 0, which the level puts on the water surface), one-shots bump (a lunge forward), hurt; setFlash for the hit flash. Legs are separate pieces with knees; the foot pads are flat discs.', 'models/covefolk/snapclaw (legs, foe), models/thornbug'),
  ('fennimore', 'Fennimore, frog fisherman (NPC)', 'makeFennimore', 'C6_fennimore.png', 'five views left to right: front, front three-quarter, side (facing left), back three-quarter, back', "Pip's height", '2,000 (ceiling 4,000)', 512, 'creature',
   'idle, walk (moving = true), one-shots cast (swings the rod off his back and casts), reel, talk. The fishing rod is its own piece (on his back at rest, in his hand for cast and reel), with the line, the red-and-white bobber and hook hanging from its tip; the yellow rain hat, the patched vest and the woven creel basket are drawn parts.', 'models/covefolk/odo (NPC on this kit)'),
 ],
}
for g, items in GROUPS.items():
    gd = R + 'models/' + g + '/'; os.makedirs(gd, exist_ok=True)
    open(gd + 'models.txt', 'w').write('\n'.join(m[0] for m in items) + '\n')
    open(gd + '.gitignore', 'w').write("*/out/*\n!*/out/game.npz\n!*/out/tile.png\nout/\n*/dbg/\n__pycache__/\n*/out/test/\n")
    for (key, label, make, art, where, size, aim, tile, kind, moves, ex) in items:
        md = gd + key + '/'; os.makedirs(md, exist_ok=True)
        brief = 'tools/BRIEF.md (creatures)' if kind == 'creature' else 'tools/BRIEF_PROPS.md (items and props)'
        open(md + 'TASK.md', 'w').write(f"""# Task card: {label}

- Group: `{g}` (helpers: `{g}Init`, `make{g[0].upper() + g[1:]}Mat`, `{g}Mesh`, `{g}Pivot`, ...)
- Folder: `models/{g}/{key}/` (work only here)
- Key: `{key}`   Make function: `{make}()`
- Method brief: `tools/epic/BRIEF_EPIC.md` (read its "Lessons from Batch 1"), then {brief}
- Picture: `{A}{art}` — {where}
- Size: {size}. Pip is about 2.7 units tall to his ear tips; 1 unit = 1 m. Follow the drawing's proportions; if they disagree with this size, say which you kept.
- Triangle aim: {aim}
- Atlas tile: {tile} x {tile}
- Moves and parts: {moves}
- Closest finished examples: {ex}
""")
    print(g, len(items))
