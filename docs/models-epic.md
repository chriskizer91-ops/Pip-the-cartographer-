# Epic models: hand-over for the level builder

Every model here is sculpted dense (a million triangles or more), painted from Christopher's pictures in `art/reference/epic/` and baked onto the small game model below. Built on branch `epic-models`.

## How to use a group

- Paste `models/<group>/<group>.js` into the game code (the viewer has it in `src/app.js` between `/* <<EPIC group>> */` markers) and merge `models/<group>/<group>.tex.json` into the texture data (`window.__TEX`).
- Call the make function; it returns a `THREE.Group`. Units are metres (1 unit = 1 grid square), base at y = 0, facing +z.
- Every model has `userData.anim(root, t, moving, dt)` (call it each frame), `play(name)` for the one-shots, `setFade(v)` (the camera dither fade) and `setFlash(v)` (hit flash).
- `userData.floor` is where Pip can stand: `{ y, w, d }` (a box top, centred unless x/z are given), `{ y, r }` (round), or `{ profile: [[z, y], ...], w }` (a curved deck). `part` names the moving part a floor rides on.
- `userData.parts` holds the named pivots the level can drive.

## Cove folk (`covefolk`)

3 models, 5,675 triangles in all, 405 KB of texture and mesh data. List: `COVEFOLK_LIST`. Comparison pictures: `docs/screens/covefolk_<key>_cmp.png`.

| Model | Make (key) | Triangles | One-shots |
|---|---|---|---|
| Odo the otter miller | `makeOdo()` (`odo`) | 2,428 | wave, talk, nod, flag |
| Snapclaw, sandstone hermit crab (foe) | `makeSnapclaw()` (`snapclaw`) | 1,150 | popout, pinch, hurt |
| Shellback the ferry turtle | `makeShellback()` (`shellback`) | 2,097 | dive, surface |

Details (size, parts, floor):

- **Odo the otter miller:** otter miller NPC, 2.7 m to the hat top; parts body, head, hat, armL (holds the sack rope), armR, legL, legR, tail, sack, flag (hidden except in its one-shot); no floor; one-shots wave, talk, nod, flag
- **Snapclaw, sandstone hermit crab (foe):** shell block 1.2 m wide, 1.34 m tall standing; pieces shell, gap, body, eyes, claws + pincer fingers, 8 legs; no floor; one-shots popout, pinch, hurt; walk = sideways scuttle; userData.setTucked(bool)
- **Shellback the ferry turtle:** ferry turtle, 3.5 m nose to tail, deck top 1.29 m above the belly; parts body (shell, deck, rail, mast, crate, blanket, straps), head, ffll, fflr, rfll, rflr, lamp (swings, glass glows), pennant (flutters); floor { y 1.29, r 0.82, part body }; waterline 0.91; one-shots dive, surface

## Cove works (`coveworks`)

10 models, 6,136 triangles in all, 442 KB of texture and mesh data. List: `COVEWORKS_LIST`. Comparison pictures: `docs/screens/coveworks_<key>_cmp.png`.

| Model | Make (key) | Triangles | One-shots |
|---|---|---|---|
| Watermill | `makeWatermill()` (`watermill`) | 2,496 | open, close |
| Conch post | `makeConchPost()` (`conchpost`) | 295 | blow |
| Stone arch footbridge | `makeArchBridge()` (`archbridge`) | 753 | none |
| Wooden jetty | `makeJetty()` (`jetty`) | 268 | none |
| Sluice gate | `makeSluiceGate()` (`sluice`) | 523 | open, close |
| Water flume section | `makeFlume()` (`flume`) | 364 | none |
| Bucket lift cage | `makeBucketLift()` (`bucketlift`) | 523 | none |
| Sandstone block stack (3, grass caps) | `makeBlockStack()` (`blockstack`) | 294 | none |
| Sandstone stepping block | `makeStepBlock()` (`stepblock`) | 54 | none |
| Giant clam | `makeGiantClam()` (`clam`) | 566 | open, close |

Details (size, parts, floor):

- **Watermill:** 11.7 x 12.6 m footprint, 8.3 m to the ridge (rooster 10.2 m); pieces body, wheel (userData.wheelSpeed, 0.6 rad/s), door (hinge), vane, water (separate sheets, setWater); floor = ridge balcony {y 8.20, w, d, x, z}; one-shots open, close
- **Conch post:** 3.0 m tall bent timber post on five stones, the arm reaching 1.6 m along +x; parts post (still, grass sways) and conch (chain + shell on a pivot under the arm rope); no floor; one-shot blow
- **Stone arch footbridge:** 8.2 m long (z) x 4.2 m wide, deck crown 2.48 m, arch 5.8 m wide x 2.0 m high; pieces body, grass (sways); floor = { profile [[z, y] x 11] along the span, w 1.99 (clear width), x }; no one-shots
- **Wooden jetty:** 6.0 m long (z) wooden jetty, deck 2.59 m wide, top 1.72 m up; four rope-lashed posts on stones; one still piece (jetty); floor { y 1.72, w 2.59, d 5.67 } on the origin; no one-shots
- **Sluice gate:** 3.0 m wide sluice (two stepped stone piers, lintel beam, iron posts); parts body (still, grass sways), gate (slides up 0.78 m in its posts: userData.setGate(0..1), 1 = fully up) and wheel (crank wheel on a pivot at the hub, 3 turns over the travel); no floor; one-shots open / close (about 2 s)
- **Water flume section:** 4.0 m long (z, ends flush at -2 / +2 so sections tile) x 1.25 m wide, 1.65 m tall; pieces flume, water (setWater), spill (setSpill, +z end; opt.spill false hides it); channel { y 1.34, w 0.48, x -0.06 }; no one-shots
- **Bucket lift cage:** 5.8 m tall timber lift (post on a stone footing at +x, beam reaching 4.4 m along -x, pulley axle 4.63 m up), 2 x 2 m slatted cage under the pulley; parts base (still, grass sways), post (stretches), head (beam/brace/strap), pulley (pivot at the axle, turns with the lift), rope (stretches), cage (with ring + slings); userData.setLift(h) raises the cage h m off the ground (0 .. maxLift(), 0.40 m at the drawn top), userData.setTop(y) puts the pulley axle at y m (>= 4.24; the post and rope stretch, the travel grows with it); floor = the cage floor { y 0.35, w 2.0, d 2.0, x -2.09, z -0.11, part: cage }; no one-shots
- **Sandstone block stack (3, grass caps):** 2.16 m wide (x), 1.82 m deep (z), 1.63 m tall; three still pieces a (left ground block), b (right ground block), c (top block), each about 1 m across (a 0.86 m tall, b 0.92, c 0.64), each its stone and grass cap; tuft tips sway; userData.blocks gives each block centre/yaw/width/top; no one-shots
- **Sandstone stepping block:** 0.89 m wide (x), 1.00 m deep (z), 0.44 m tall faceted sandstone block; one still piece (block); floor { y 0.44, w 0.79, d 0.89 } on the origin; no one-shots
- **Giant clam:** 2.5 m wide, 1.3 m tall shut; parts body (bottom shell, still), lid (top shell on a hinge pivot at the back: userData.setOpen(0..1), 1 = 55 deg up) and pearl (own piece, faint glow); no floor; one-shots open / close

## Palms (`palms`)

11 models, 1,901 triangles in all, 262 KB of texture and mesh data. List: `PALMS_LIST`. Comparison pictures: `docs/screens/palms_<key>_cmp.png`.

| Model | Make (key) | Triangles | One-shots |
|---|---|---|---|
| Coconut palm | `makeCoconutPalm()` (`coconutpalm`) | 324 | none |
| Leaning palm | `makeLeaningPalm()` (`leaningpalm`) | 366 | none |
| Young palm | `makeYoungPalm()` (`youngpalm`) | 166 | none |
| Banana plant | `makeBananaPlant()` (`banana`) | 258 | none |
| Fern clump | `makeFernClump()` (`fern`) | 120 | none |
| Hibiscus bush | `makeHibiscusBush()` (`hibiscusbush`) | 298 | none |
| Hibiscus flower | `makeHibiscusFlower()` (`hibiscusflower`) | 60 | none |
| Beach grass tuft | `makeBeachGrass()` (`beachgrass`) | 34 | none |
| Coconut pile | `makeCoconutPile()` (`coconutpile`) | 78 | none |
| Seashell cluster | `makeShellCluster()` (`shells`) | 80 | none |
| Driftwood log | `makeDriftwood()` (`driftwood`) | 117 | none |

Details (size, parts, floor):

- **Coconut palm:** 6.0 m tall palm, foot at the origin; pieces palm (trunk + fronds, fronds sway) and nuts (3 coconuts on a pivot at the crown); no floor; no one-shots; opts { mat, nmat, sway }
- **Leaning palm:** 6.0 m tall palm leaning about 4.8 m toward +x (crown at x 4.8), foot at the origin; pieces palm (trunk + fronds, fronds sway) and nuts (3 coconuts on a pivot at the crown); userData.line = { a, b, w, pts } along the trunk top (pts = the bend); no floor; no one-shots; opts { mat, nmat, sway }
- **Young palm:** 2.5 m tall young palm, foot at the origin; one piece, palm (trunk + 5 fronds, fronds sway); no floor; no one-shots; opts { mat, sway }
- **Banana plant:** 2.5 m tall banana plant, clump foot at the origin; one piece, plant (stalk clump + 6 leaves, leaves sway); no floor; no one-shots; opts { mat, sway }
- **Fern clump:** 1.2 m tall fern clump, root at the origin; one piece, fern (9 fronds, gentle sway); no floor; no one-shots; opts { mat, sway }
- **Hibiscus bush:** 1.5 m round leafy bush, foot centre at the origin; one piece, hibiscus (leaves + 5 pink flowers + bud, gentle sway); no floor; no one-shots; opts { mat, sway }
- **Hibiscus flower:** 0.6 m tall pink hibiscus flower facing the front (+z, tilted 40 deg up), footprint centred at the origin; one piece, flower (5 petals + stamen + 3 leaves, gentle sway); no floor; no one-shots; opts { mat, sway }
- **Beach grass tuft:** 0.7 m tall beach grass tuft, foot centred at the origin; one piece, grass (13 blades, wind sway); no floor; no one-shots; opts { mat, sway }
- **Coconut pile:** 0.8 m wide, 0.64 m tall pile of 3 coconuts centred on the origin; one still piece (pile); no floor; no one-shots; opts { mat }
- **Seashell cluster:** 0.6 m wide, 0.25 m tall cluster of 4 shells centred on the origin; one still piece (cluster); no floor; no one-shots; opts { mat }
- **Driftwood log:** 2.4 m wide, 0.84 m tall, 1.3 m deep log centred on its footprint, hollow end at the front left; one still piece (log); no floor; no one-shots; opts { mat }

## Survey kit (`survey`)

11 models, 2,992 triangles in all, 326 KB of texture and mesh data. List: `SURVEY_LIST`. Comparison pictures: `docs/screens/survey_<key>_cmp.png`.

| Model | Make (key) | Triangles | One-shots |
|---|---|---|---|
| Survey pin | `makeSurveyPin()` (`surveypin`) | 343 | plant |
| Surveyor's tripod | `makeSurveyTripod()` (`tripod`) | 395 | none |
| Torn map corner | `makeMapCorner()` (`mapcorner`) | 60 | none |
| Rolled map | `makeRolledMap()` (`rolledmap`) | 96 | none |
| Ink bottle and quill | `makeInkBottle()` (`inkbottle`) | 152 | none |
| Ink blot | `makeInkBlot()` (`inkblot`) | 58 | none |
| Map board | `makeMapBoard()` (`mapboard`) | 246 | none |
| Surveyor's spyglass | `makeSpyglass()` (`spyglass`) | 496 | extend, retract |
| Conch horn | `makeConchHorn()` (`conchhorn`) | 498 | blow |
| Wind Lens | `makeWindLens()` (`windlens`) | 350 | none |
| Inkwell Quill | `makeInkwellQuill()` (`quill`) | 298 | none |

Details (size, parts, floor):

- **Survey pin:** 1.6 m brass pin in a stone cairn with grass, red pennant along +x; parts base (still, grass sways) and pennant (pivot on the pin axis, flutters); no floor; one-shot plant (brass glint)
- **Surveyor's tripod:** 1.7 m tall wooden tripod (three legs, two braces, brass cap, clamps, collars and feet) with a 1.1 m spyglass; parts stand (still), yoke (brass post + pivot knob, turns with the yaw) and glass (spyglass + lens, yaw and pitch about the knob's axis); userData.setAim(yaw, pitch) in radians from the drawn pose (pitch + = objective up, limits -0.6..0.6); no floor; no one-shots
- **Torn map corner:** 0.6 m torn map corner, map face toward +z, origin at its centre (a pickup: the scene adds spin and bob); pieces map (paper + wax seal) and ribbon (two tails, double sided); the seal glows faintly and pulses slowly; no floor; no one-shots
- **Rolled map:** 0.7 m parchment roll lying on the ground along x (spiral end at -x), teal ribbon band, knot and two tails on its +z side; one still piece (map); no floor; no one-shots
- **Ink bottle and quill:** 0.5 m tall with the quill (bottle about 0.23 m), axis at x = z = 0, base at y = 0, quill leaning toward +x; still pieces bottle and quill (double-sided); no floor; no one-shots
- **Ink blot:** about 1 m ink puddle lying flat on the ground (top 1.2 cm up, rounded rim band out to the ground), three small droplets to its right; origin mid-footprint, base y = 0, drawn front toward +z; one still piece ink; no floor; no one-shots
- **Map board:** 2.0 m wide, 1.86 m tall map board facing +z (two posts on stone feet, plank board, pinned parchment map); one still piece (board); no floor; no one-shots
- **Surveyor's spyglass:** 0.80 m brass spyglass (1.07 m extended); origin = the grip in the middle of the teal wrap (hold it in Pip's paw like the Clover Blade), tube along y with the lens at +y and the eyepiece at -y, X stitches toward +z; pieces body (still), draw1 and draw2 (slide along -y); no floor; one-shots extend, retract
- **Conch horn:** 1.12 m pink conch horn; origin = the lip end of the brass mouthpiece (put it at Pip's mouth), horn along +z (bell and spire away from Pip), rope loop hanging below (-y); pieces horn (still) and rope (swings on a pivot between its two brass rings); no floor; one-shot blow (0.7 s swell and shake)
- **Wind Lens:** 0.35 m across the gold rim (0.60 m wing tip to wing tip, 0.45 m tall with the loop); origin = the centre of the lens (pickup / key item), glass facing +z, ring loop at +y; pieces body (rim, loop, wings - still) and curls (the glass, turns slowly about z; its curls glow); no floor; no one-shots
- **Inkwell Quill:** 0.40 m long (nib point to feather tip); origin = the grip in the middle of the teal collar band (hold it in Pip's paw like the Clover Blade), quill along +y (feather up, nib point at y = -0.106), drawn face and gem toward +z; pieces body (feather, collar, nib - still) and drop (pivot at its top, swells with the pulse); nib point and drop glow, pulsing slowly; no floor; no one-shots

## Homestead (`homestead`)

9 models, 7,535 triangles in all, 447 KB of texture and mesh data. List: `HOMESTEAD_LIST`. Comparison pictures: `docs/screens/homestead_<key>_cmp.png`.

| Model | Make (key) | Triangles | One-shots |
|---|---|---|---|
| Pip's map cottage | `makeMapCottage()` (`cottage`) | 2,885 | open, close |
| Scarecrow | `makeScarecrow()` (`scarecrow`) | 325 | none |
| Stone well | `makeStoneWell()` (`well`) | 431 | crank |
| Laundry line | `makeLaundryLine()` (`laundry`) | 212 | none |
| Turnip patch | `makeTurnipPatch()` (`turnips`) | 146 | none |
| Haystack | `makeHaystack()` (`haystack`) | 199 | none |
| Wheelbarrow | `makeWheelbarrow()` (`wheelbarrow`) | 234 | none |
| Drawbridge | `makeDrawbridge()` (`drawbridge`) | 727 | lower, raise |
| Aunt Vellum, barn owl mapmaker | `makeAuntVellum()` (`vellum`) | 2,376 | talk, nod, give |

Details (size, parts, floor):

- **Pip's map cottage:** round house 7 m across (wall radius 3.5, centred on the origin), 11.6 x 9.2 m with the rack and laundry post, 7.4 m to the chimney top; pieces body, door (hinge, opens outward), glass (additive window pane), plants (double-sided, sway); one-shots open, close; no floor
- **Scarecrow:** 2.5 m scarecrow on a post, facing +z, pointing arm along +x; parts body (still, straw sways) and arm (pivot at the left shoulder; userData.setPoint(yaw) / pointAt(x, z) aim it); no floor; no one-shots
- **Stone well:** 2.0 m tall stone well (ring 1.36 m across, centred on the origin, windlass along x); parts body (still; leaves and the rope end sway), roller (drum + axle on a pivot on the axle), rope (scales from its top), bucket (moves down); userData.shaft = { r 0.36, y 0.62 } (hollow, dark down to -1.09); setBucket(0..1) lowers the bucket (1 = 0.95 m down); one-shot crank (lowers then raises it, about 3.6 s); no floor
- **Laundry line:** 4.1 m long, 2.8 m tall, line along x, facing +z; parts frame (still, grass sways) and shirt / red / white (each on a pivot at its pegs, swing + flutter); userData.setWind(0..2); no floor; no one-shots
- **Turnip patch:** 2.0 x 2.0 m bed, 0.83 m to the leaf tips, centred, facing +z; parts bed (still) and leaves (sway); userData.setWind(0..2), userData.turnips (feet); no floor; no one-shots
- **Haystack:** 2.0 m tall, 2.8 m across the stack (3.0 m with the loose straw), centred on the origin; one still piece (stack); no floor; no one-shots
- **Wheelbarrow:** 1.5 m long, 0.52 m wide, 0.49 m tall, wheel at +z; pieces body (still) and wheel (pivot at the hub, turns about x: userData.setRoll(angle), userData.radius = 0.201 m); no floor; no one-shots
- **Drawbridge:** 9.2 m wide, 3.7 m tall towers, 7.4 m deep with the deck down (deck 3.6 x 5.6 m); parts base (towers, banners, plants: still, sway), deck (hinge pivot: userData.setDeck(0..1), 0 = up 28 deg as drawn, 1 = down) and chain (28 instanced links); floor = the deck top when fully down; one-shots lower / raise (2.5 s)
- **Aunt Vellum, barn owl mapmaker:** barn owl NPC, 3.0 m to the head top; parts body, head (+ glasses), shawl, wingL (holds the scroll), wingR, legL, legR, bag, scroll; no floor; walk = waddle; one-shots talk, nod, give

## Lake (`mere`)

12 models, 9,278 triangles in all, 532 KB of texture and mesh data. List: `MERE_LIST`. Comparison pictures: `docs/screens/mere_<key>_cmp.png`.

| Model | Make (key) | Triangles | One-shots |
|---|---|---|---|
| The sunken belfry | `makeSunkenBelfry()` (`belfry`) | 3,946 | ring |
| Weeping willow | `makeWillow()` (`willow`) | 845 | none |
| Cattail reeds | `makeCattails()` (`cattails`) | 100 | none |
| Lily pad with flower | `makeLilyPad()` (`lilypad`) | 40 | none |
| Mooring post | `makeMooringPost()` (`mooring`) | 117 | none |
| Log raft with pole | `makeLogRaft()` (`raft`) | 260 | none |
| Bell buoy | `makeBellBuoy()` (`buoy`) | 259 | ring |
| Heron statue | `makeHeronStatue()` (`heron`) | 390 | none |
| Frog standing stone | `makeFrogStone()` (`frogstone`) | 289 | none |
| Boardwalk on stilts | `makeBoardwalk()` (`boardwalk`) | 192 | none |
| Pondskater, water strider (foe) | `makePondskater()` (`pondskater`) | 881 | bump, hurt |
| Fennimore, frog fisherman | `makeFennimore()` (`fennimore`) | 1,959 | cast, reel, talk |

Details (size, parts, floor):

- **The sunken belfry:** whole 12 m tall, base 4.6 x 3.5 m (pieces whole, bell on pivot rig.bell, wplant; one-shot ring; window glows); sunk: broken top, leaning 19 deg, lowest corner at y = 0, lake surface at y = rig.water = 1.58 m (pieces sunk, splant); no floor
- **Weeping willow:** 7.0 m tall willow, trunk foot at the origin; pieces tree (trunk, boughs, five crowns; fronds sway) and foot (2 bushes, 2 flowers, 2 rocks); no floor; no one-shots; opts { mat, fmat, sway }
- **Cattail reeds:** 1.5 m tall cattail clump, foot centred at the origin; pieces reeds (10 leaves, 3 stems, 3 heads, 3 spikes, wind sway) and stones (5, still); the drawn pool is not included; no floor; no one-shots; opts { mat, sway }
- **Lily pad with flower:** 1 m round lily pad (6 cm thick, wedge notch to the front-left) with a pink water-lily (0.4 m tall); one still piece "pad", 40 triangles; floor { y: 0.06, r: 0.47 } (the flat pad top); no one-shots; opts { mat }
- **Mooring post:** 1.5 m tall square post (0.57 m wide), foot centred at the origin, wide drawn face to +z; one still piece post (timber, two rope turns, trailing rope, knot, frayed tip; the rope runs off toward +x and a little -z, tip about 1.3 m out); no floor; no one-shots
- **Log raft with pole:** five 0.56 m logs, 3.0 m long (along z, cut ends to +z) and 2.8 m across, bottoms at y = 0, centred on the origin; two cross-sticks with rope and four lashings; pieces raft (still) and pole (its own pivot at the foot: parts.pole, the level can lift it); floor = flat log tops { y 0.56, w 2.79, d 3.00 }; no one-shots
- **Bell buoy:** 2.0 m from the float's bottom to the ring's top, y = 0 the waterline (0.15 m hangs below), float 1.45 m across; parts body (float, brackets, frame, ring) and bell (on a pivot at the ring's bottom bar), the whole buoy bobs; no floor; one-shot ring
- **Heron statue:** 2.5 m tall stone heron on a two-step plinth (lower step 0.99 x 0.75 m, 0.36 m high; upper step 0.73 x 0.67 m, 0.30 m high), base y = 0, centred on the lower step; pieces stone (one-sided) and leaves (leaves, stems, flowers; double-sided); static, no floor, no one-shots
- **Frog standing stone:** 2.0 m tall to the eye tops, 2.71 m wide with the leaves, 1.81 m deep; pieces stone (frog and boulders) and plants (leaves and flower, two-sided, wind sway); no floor, no one-shots
- **Boardwalk on stilts:** a 4.0 m long, 1.52 m wide plank deck (along z, ends flush at z = -2 / +2, so sections tile with origins 4 m apart), top 1.25 m above the stilt feet (y = 0), centred on x = 0; six stilts in three pairs with clamp blocks, bolts and stones; one still piece; floor = the flat deck top between the stilt caps { y 1.25, w 1.24, d 4.00 }; opt.sections = n builds n sections toward -z; no one-shots
- **Pondskater, water strider (foe):** 1.5 m across the feet, 1.85 m front to rear pads, 0.9 m tall; pieces body, eyel, eyer, thigh/shin/pad x 4 legs (fl fr rl rr, two-bone legs solved each frame, pads flat on y = 0 = the water); no floor; moving = skate glide; one-shots bump, hurt
- **Fennimore, frog fisherman:** frog NPC, 2.7 m to the hat top; parts body (+ strap, buckle, buttons), head, hat, armL, armR, legL, legR, bag (creel), rod (on his back; in his right hand for cast and reel), line + bob (bobber and hook, hang from the rod tip); no floor; walk; one-shots cast, reel, talk

## Windmill upgrade (`builds`)

`makeWindmill()` (Clover Hill props group) is now 4x larger with rideable, always-level boards for Windmill Rise: 2,588 triangles.
- 22 m to the finial; hub at (0, 14.12, 9.52). `userData.sails` still turns everything (`sailSpeed`, `sailAng`); each sail is its own
  pivot `userData.parts.sail0..3`.
- Boards are Ferris-wheel seats: `userData.parts.board0..3`, each on a pin on its sail, counter-rotated every frame so the top stays
  level at every angle. `userData.boards[k] = { part, y: 0.06, w: 2.30, d: 1.80, x: 0, z: 2.10 }` in the board's own (level) frame.
  Board tops travel from 8.1 m (sail down) to 20.3 m (sail up); boards clear every other part by at least 0.18 m over a full turn.
- Balcony on the timber band: `userData.floor = { y: 7.51, r: 8.40, rIn: 5.54 }`, rail top 8.87.
- Proof: `docs/screens/windmill_ride.png`. In the Clover Hill test room its collision radius is now 9 m.

## Notes for placing
- Well: its shaft is 0.72 m across and reaches 1.08 m below ground (cut a hole in the ground); scale the well about 1.5x if Pip must drop down it.
- Drawbridge: "up" (0) is the drawn 28-degree raised angle; raise `homesteadRig('drawbridge').up` if it must block the way.
- Sunken Belfry: `makeSunkenBelfry({ state: 'sunk' })` / `({ state: 'whole' })`; put the lake surface at the sunk model's `userData.water` (1.58 m).
- Bell buoy: y = 0 is its waterline. Pondskater: feet on y = 0 = the water surface.
