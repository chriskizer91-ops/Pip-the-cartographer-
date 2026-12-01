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

