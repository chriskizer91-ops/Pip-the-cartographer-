# Writes models/<group>/models.txt, .gitignore and one TASK.md per model for Batch 1 (Conch Cove).
import os
R = '/home/claude/work/'
A = 'art/reference/epic/'
GROUPS = {
 'covefolk': ('creature', [
  ('odo', 'Odo the otter miller (NPC)', 'makeOdo', 'C1_odo_the_miller.png', 'the whole sheet: five views left to right = front, front three-quarter, side (facing left), back three-quarter, back',
   'about Pip\'s height (2.6-2.8 m to the hat top; match the sheet\'s proportions)', '2,500 (ceiling 5,000)', 512,
   'idle, walk (moving = true), one-shots wave, talk, nod, flag. "flag": he waves a little flag when Pip blows the first conch. The art shows no flag, so make it a small separate piece (stick + cloth), hidden except during the flag one-shot, painted from the red pennant on the survey pin in K0_cartographer_s_kit.png (top-left object); say so in the report. The flour sack on his back, the hat and the tail are separate pieces so they can bounce.',
   'models/bramble (NPC, same pipeline), models/mosslug for a tail'),
  ('snapclaw', 'Snapclaw, sandstone hermit crab (foe)', 'makeSnapclaw', 'C2_snapclaw.png', 'top row = five views left to right (front, front three-quarter, side facing left, back three-quarter, back); bottom centre = the TUCKED pose (only the block shows)',
   'the shell block is about 1.2 m wide; legs out it stands about 1.1 m tall', '1,500 (ceiling 2,000)', 512,
   'tucked (a pose: legs, claws and eyes pulled inside so it looks EXACTLY like a plain sandstone block; it hides among real 1 m sandstone blocks, so compare it with the stepping block in K2_cove_structures_kit.png bottom row, second from left, and match its colours), one-shots popout, pinch, hurt; walk = scuttle SIDEWAYS (moving = true, along x); setFlash for the hit flash. userData.setTucked(bool) for instant switching. Shell, body, each claw, each leg, eyes are separate pieces.',
   'models/thornbug (legs, gait, hit flash), models/bramblehog (curl into a shape)'),
  ('shellback', 'Shellback, ferry turtle (friendly)', 'makeShellback', 'C3_shellback.png', 'four views: top-left front, top-right three-quarter, bottom-left side (facing left), bottom-right top-down (plan view)',
   'about 3.5 m long nose to tail; shell top deck a little over Pip\'s height off its belly', '2,500 (ceiling 4,000)', 512,
   'idle in water, swim (moving = true: a slow flipper paddle), one-shots surface and dive (it sinks until only the deck is just under the waterline, then comes back). The round plank deck on its shell is a FLAT floor Pip rides on: userData.floor = { y, r, part: "body" }. The lantern glass glows (atlas alpha + uGlow) and the lantern swings a little; the pennant flutters; crate, rolled blanket, rope rail, straps and buckles are painted from the art (buckles placed once). Flippers and head are separate pieces. The model\'s y = 0 is its belly bottom; also give userData.waterline (the height the level puts the water surface at while it swims, about mid-shell).',
   'models/mosslug and models/rootback (big shelled creature, things on its back), models/glimmerwing (glow)'),
 ]),
 'coveworks': ('prop', [
  ('watermill', 'Watermill', 'makeWatermill', 'H1_watermill.png', 'four views: top-left front, top-right side with the wheel, bottom-left back, bottom-right three-quarter',
   '9 x 7 m footprint, 8 m tall to the ridge (the weathervane sits above)', '4,000 (ceiling 8,000)', 1024,
   'the waterwheel is its own piece on its axle (turns; userData.wheelSpeed in radians per second, set by the level, default 0.6); lit windows glow; the front door is its own piece on a hinge pivot (play("open") / play("close")); the little weathervane balcony on the ridge is a floor Pip stands on (userData.floor). The falling water drawn on the sheet is an optional separate light piece "water" (fx), so the level can show or hide it. The rooster weathervane can turn slowly.',
   'models/builds (the windmill: sails on a pivot, glowing windows)'),
  ('conchpost', 'Conch post', 'makeConchPost', 'K2_cove_structures_kit.png', 'top row, LEFT object (a bent wooden post on a stone base, a pink conch hanging from a chain on the arm)',
   '3 m tall', '300', 256, 'the conch shell swings gently on its chain (its own piece on a pivot at the arm); play("blow") gives it a little jolt and swing.',
   'models/builds (fit.py, one three-quarter drawing)'),
  ('archbridge', 'Stone arch footbridge', 'makeArchBridge', 'K2_cove_structures_kit.png', 'top row, MIDDLE object',
   '8 m span', '1,500', 512, 'the deck is walkable: report its top as userData.floor = { profile: [[z, y], ...] (along the span, 8-12 points), w } since it arches; railings are part of it.',
   'models/builds'),
  ('jetty', 'Wooden jetty', 'makeJetty', 'K2_cove_structures_kit.png', 'top row, RIGHT object', '6 m long', '300', 256,
   'flat plank floor: userData.floor = { y, w, d }.', 'models/builds'),
  ('sluice', 'Sluice gate with crank', 'makeSluiceGate', 'K2_cove_structures_kit.png', 'middle row, LEFT object', '3 m wide', '600', 256,
   'the gate is its own piece and slides up and down (userData.setGate(0..1), 1 = fully up); the crank wheel is its own piece and turns as the gate moves. play("open") / play("close") run it over about 2 s.', 'models/builds'),
  ('flume', 'Water flume section', 'makeFlume', 'K2_cove_structures_kit.png', 'middle row, MIDDLE object (a raised wooden trough on trestles)',
   '4 m long; sections tile end to end along z', '400', 256,
   'open top so the level can run water in it: report userData.channel = { y (inside floor height), w (inside width) }. The trough must tile seamlessly end to end (ends flush at z = -2 and +2). The drawn water spilling out of the end is an optional separate fx piece "spill" the level can show at the last section.', 'models/builds'),
  ('bucketlift', 'Bucket lift cage', 'makeBucketLift', 'K2_cove_structures_kit.png', 'middle row, RIGHT object (a gallows frame with a pulley and a hanging slatted cage)',
   'cage about 2 x 2 m', '500', 256,
   'pieces: frame (post, beam, pulley), cage, ropes. The cage floor is a floor (userData.floor = { y, w, d, part: "cage" }). userData.setLift(h) raises the cage by h metres; userData.setTop(y) moves the pulley height for the level (the frame stretches its post, the ropes stretch to fit). Report both in the doc line.', 'models/builds'),
  ('blockstack', 'Sandstone block stack (3, grass caps)', 'makeBlockStack', 'K2_cove_structures_kit.png', 'bottom row, FIRST object (left)',
   '1 m blocks (two below, one on top)', '300', 256, 'static. Each block is its own piece so the level can reuse the arrangement.', 'models/builds'),
  ('stepblock', 'Sandstone stepping block', 'makeStepBlock', 'K2_cove_structures_kit.png', 'bottom row, SECOND object',
   '1 m', '100', 128, 'flat top floor (userData.floor). Snapclaw hides among these, so its colours are the reference for the hiding crab: keep them faithful to the drawing.', 'models/builds'),
  ('clam', 'Giant clam', 'makeGiantClam', 'K2_cove_structures_kit.png', 'bottom row, THIRD (closed) and FOURTH (open, with a pearl) objects: two drawings of the same clam',
   '2.5 m wide', '600', 256,
   'the lid (top shell) is its own piece on a hinge pivot at the back; play("open") and play("close"); userData.setOpen(0..1). The pearl is its own piece, faintly glowing. Fit the closed drawing and the open one with the same mesh.', 'models/builds, models/finds (the chest lid)'),
 ]),
 'palms': ('prop', [
  ('coconutpalm', 'Coconut palm', 'makeCoconutPalm', 'K1_tropical_plant_kit.png', 'top row, LEFT', 'about 6 m tall', '350', 256,
   'fronds sway (sw_ weights, opt.sway); the coconuts are a separate cluster piece.', 'models/flora (palm-like fronds, canopy sway)'),
  ('leaningpalm', 'Leaning palm', 'makeLeaningPalm', 'K1_tropical_plant_kit.png', 'top row, MIDDLE', 'about 6 m tall, leaning about 5 m out', '400', 256,
   'fronds sway; the trunk top is a walkable ramp: userData.line = { a: [x,y,z] base end, b: [x,y,z] crown end, w: walkable width } along the trunk top. Coconuts a separate piece.', 'models/flora'),
  ('youngpalm', 'Young palm', 'makeYoungPalm', 'K1_tropical_plant_kit.png', 'top row, RIGHT', 'about 2.5 m', '200', 128, 'fronds sway.', 'models/flora'),
  ('banana', 'Banana plant', 'makeBananaPlant', 'K1_tropical_plant_kit.png', 'middle row, FIRST', 'about 2.5 m', '300', 256, 'leaves sway.', 'models/flora'),
  ('fern', 'Fern clump', 'makeFernClump', 'K1_tropical_plant_kit.png', 'middle row, SECOND', 'about 1.2 m', '120', 128, 'gentle sway.', 'models/flora'),
  ('hibiscusbush', 'Hibiscus bush', 'makeHibiscusBush', 'K1_tropical_plant_kit.png', 'middle row, THIRD', 'about 1.5 m', '300', 256, 'gentle sway; flowers placed once in 3D with colours from the art.', 'models/flora (flower bush)'),
  ('hibiscusflower', 'Hibiscus flower', 'makeHibiscusFlower', 'K1_tropical_plant_kit.png', 'middle row, FOURTH (one big flower with leaves)', 'about 0.6 m', '60', 128, 'gentle sway.', 'models/flora'),
  ('beachgrass', 'Beach grass tuft', 'makeBeachGrass', 'K1_tropical_plant_kit.png', 'bottom row, FIRST', 'about 0.7 m', '40', 128, 'sway. Used in hundreds: 40 triangles is a hard aim.', 'models/flora'),
  ('coconutpile', 'Coconut pile (3)', 'makeCoconutPile', 'K1_tropical_plant_kit.png', 'bottom row, SECOND', 'about 0.8 m', '80', 128, 'static.', 'models/finds, models/flora'),
  ('shells', 'Seashell cluster', 'makeShellCluster', 'K1_tropical_plant_kit.png', 'bottom row, THIRD', 'about 0.6 m', '80', 128, 'static.', 'models/flora'),
  ('driftwood', 'Driftwood log', 'makeDriftwood', 'K1_tropical_plant_kit.png', 'bottom row, FOURTH', 'about 2.5 m long', '120', 128, 'static.', 'models/flora (rocks, logs)'),
 ]),
 'survey': ('prop', [
  ('surveypin', 'Survey pin in a stone cairn', 'makeSurveyPin', 'K0_cartographer_s_kit.png', 'top row, LEFT', 'about 1.6 m', '300', 256,
   'the red pennant flutters (sway); play("plant") = a small brass glint on the pin (a flash of glow or a tiny fx sparkle).', 'models/builds, models/gear (brass glint)'),
  ('tripod', 'Surveyor\'s tripod with spyglass', 'makeSurveyTripod', 'K0_cartographer_s_kit.png', 'top row, MIDDLE', 'about 1.7 m', '400', 256,
   'the spyglass is its own piece on a head pivot: userData.setAim(yaw, pitch).', 'models/builds'),
  ('mapcorner', 'Torn map corner (pickup)', 'makeMapCorner', 'K0_cartographer_s_kit.png', 'top row, RIGHT (with the red wax seal)', 'about 0.6 m across', '60', 128,
   'the red wax seal glows faintly (atlas alpha). Origin at its centre (a pickup; the scene adds spin and bob).', 'models/finds (sparkle ring), models/charms'),
  ('rolledmap', 'Rolled map', 'makeRolledMap', 'K0_cartographer_s_kit.png', 'bottom row, FIRST', 'about 0.7 m long', '100', 128, 'static.', 'models/relics'),
  ('inkbottle', 'Ink bottle and quill', 'makeInkBottle', 'K0_cartographer_s_kit.png', 'bottom row, SECOND', 'about 0.5 m tall with the quill', '150', 128, 'static.', 'models/relics'),
  ('inkblot', 'Ink-blot puddle', 'makeInkBlot', 'K0_cartographer_s_kit.png', 'bottom row, THIRD', 'about 1 m across, flat', '60', 128,
   'flat on the ground (a few mm thick), glossy: keep the drawn highlights. Its outline must match the drawing seen from its angle.', 'models/builds'),
  ('mapboard', 'Map board on two posts', 'makeMapBoard', 'K0_cartographer_s_kit.png', 'bottom row, FOURTH (right)', 'about 2 m wide', '250', 256, 'static.', 'models/builds (signpost)'),
  ('spyglass', 'Surveyor\'s Spyglass (held item)', 'makeSpyglass', 'I1_key_items.png', 'row 1, three views (left = three-quarter, middle = side, right = end with the star); the top-right picture shows Pip holding it to his eye',
   'match Pip\'s paw in the right-hand picture (about 0.5 m long closed)', '500', 256,
   'grip at Pip\'s paw like the Clover Blade (origin at the grip, see makePip and models/gear in src/app.js); the telescope extends: the draw tubes are separate pieces, play("extend") / play("retract").', 'models/gear (held item, grip)'),
  ('conchhorn', 'Conch Horn (held item)', 'makeConchHorn', 'I1_key_items.png', 'row 2, three views; the lower-right picture shows Pip blowing it',
   'match Pip in the lower-right picture', '500', 256, 'held to the mouth (origin at the brass mouthpiece); play("blow") = a quick swell and shake (the scene adds sound).', 'models/gear, models/charms'),
  ('windlens', 'Wind Lens (item)', 'makeWindLens', 'I1_key_items.png', 'row 3, three views (front, edge, front three-quarter)', 'about 0.35 m across the lens', '500', 256,
   'the wind curls inside the lens glow (atlas alpha + uGlow) and drift slowly (a separate inner disc that turns).', 'models/charms (Gale Feather), models/glimmerwing (glow)'),
  ('quill', 'Inkwell Quill (item)', 'makeInkwellQuill', 'I1_key_items.png', 'row 4, three views', 'about 0.4 m long', '400', 128, 'the nib glows (atlas alpha), with a slow pulse.', 'models/gear'),
 ]),
}
for g, (kind, items) in GROUPS.items():
    gd = R + 'models/' + g + '/'; os.makedirs(gd, exist_ok=True)
    open(gd + 'models.txt', 'w').write('\n'.join(m[0] for m in items) + '\n')
    open(gd + '.gitignore', 'w').write('# per-model work files stay local; the packer\'s inputs are kept\n*/out/*\n!*/out/game.npz\n!*/out/tile.png\nout/\n')
    for (key, label, make, art, where, size, aim, tile, moves, ex) in items:
        md = gd + key + '/'; os.makedirs(md, exist_ok=True)
        brief = 'tools/BRIEF.md (creatures)' if kind == 'creature' else 'tools/BRIEF_PROPS.md (items and props)'
        open(md + 'TASK.md', 'w').write(f"""# Task card: {label}

- Group: `{g}` (helpers: `{g}Init`, `make{g[0].upper() + g[1:]}Mat`, `{g}Mesh`, `{g}Pivot`, ...)
- Folder: `models/{g}/{key}/` (work only here)
- Key: `{key}`   Make function: `{make}()`
- Method brief: `tools/epic/BRIEF_EPIC.md`, then {brief}
- Picture: `{A}{art}` — {where}
- Size: {size}. Pip is about 2.7 units tall to his ear tips; 1 unit = 1 m.
- Triangle aim: {aim}
- Atlas tile: {tile} x {tile}
- Moves and parts: {moves}
- Closest finished examples: {ex}
""")
    print(g, len(items))
