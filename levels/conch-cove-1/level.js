/* ======================= levels/conch-cove-1/level.js =======================
   Conch Cove Extended, LEVEL 1. The same cove as Level 0, stretched to 216 x 288 m: five times the area.
   Christopher, Dec 1 2026: "level one needs to be Conch Cove extended... stretched out... 5x".

   The same plan, bigger: the lagoon lowest at the front, the river climbing north in six cascades to the
   waterfall pool under the Great Arch, terraces stepping up beside it, canyon walls in ledges to a 56 m rim.
   New room to explore:
   - the high plank bridge near the pool (an upper loop)
   - the north-west highlands, 8 to 16 m above the terraces round them, up one ramp (the sluice crank
     goes here on Day 8)
   - a jungle shelf on the east side
   - a bigger lagoon, with stepping blocks that stop one double jump short of Hermit's Strand (the ferry's
     secret)

   Heights: lagoon 0; river reaches 6, 11, 16, 20, 24, 28; terraces 4 m above their reach; Lookout Bluff
   20 m; the rim 56 m at the back. Cliffs that must stop Pip are 8 m or more (a double jump reaches 5.6). */
const LEVEL = (() => {
  const { KIND, clamp, inPoly, lineDist, lineX, wob, h1 } = LAND;
  const W = 216, D = 288, RIM = 56;
  const L = LAND.create(W, D), { G, KD, WET, FLOOR, WALK } = L;
  const I = (x, z) => z * W + x, each = fn => LAND.each(L, fn);

  /* ---------------- the plan, in metres ---------------- */
  const COVE_FLOOR = [[30, 14], [186, 14], [192, 60], [194, 120], [194, 180], [200, 226], [216, 236], [216, 288], [0, 288], [0, 236], [8, 200], [12, 150], [16, 100], [22, 50]];
  const RIVER = [[108, 30], [102, 52], [110, 72], [122, 92], [118, 112], [106, 132], [112, 152], [126, 172], [134, 192], [142, 212], [150, 240]];
  const BANDS = [44, 84, 124, 164, 200, 232];          // cascade lines, north to south
  const REACH = [28, 24, 20, 16, 11, 6, 0];            // the water level in each band; the last is the lagoon
  const riverW = z => 5 + clamp((z - 40) / 180, 0, 1) * 2;
  const POOL = { x: 108, z: 26, rx: 16, rz: 10 };
  const LAGOON = [[104, 234], [140, 228], [176, 228], [194, 232], [216, 236], [216, 251], [199, 251], [199, 286], [170, 284], [130, 284], [100, 278], [92, 262], [96, 244]];
  const STRAND = [[199, 251], [216, 251], [216, 288], [199, 288]];
  const HIGHLANDS = [[24, 56], [72, 56], [74, 118], [28, 122]];
  const RACE = [[140, 142], [140, 146], [124, 147], [110, 147]];
  const ARCH = { x0: 94, x1: 122, z0: 4, z1: 16, top: RIM, soffit: 50 };
  const FALLS = { x0: 99, x1: 117, lip: 46 };
  const BRIDGE = { x0: 100, x1: 124, z0: 150, z1: 154, top: 20 };           // the stone bridge
  const PLANKS = { x0: 94, x1: 120, z0: 62, z1: 66, top: 28 };              // the high plank bridge
  const MILL = { x0: 134, x1: 146, z0: 128, z1: 140, y: 20, eave: 28, ridge: 33 };
  const WHEEL = { x: 140, z: 141.2, r: 3.2, y: 18.2 };
  const LIFT = { x0: 191, x1: 194, z0: 148, z1: 151, low: 20, high: RIM, speed: 3 };
  const LANDING = [[194, 142], [216, 142], [216, 158], [194, 158]];
  const BLUFF = { x1: 44, z0: 236, h: 20 };
  const RAMPS = [
    [[24.5, 252], [24.5, 240], 20, 15],     // down the bluff face
    [[24.5, 240], [36.5, 240], 15, 15],     // a landing
    [[36.5, 240], [36.5, 228], 15, 10],     // down to the lower west terrace
    [[60.5, 240], [60.5, 224], 3, 10],      // the west beach up to it
    [[70.5, 206], [70.5, 194], 10, 15],     // up a terrace
    [[40.5, 170], [40.5, 158], 15, 20],     // up to the bridge terrace
    [[80.5, 130], [80.5, 118], 20, 24],     // west: up toward the pool
    [[80.5, 90], [80.5, 78], 24, 28],
    [[84.5, 50], [84.5, 38], 28, 32],       // the pool's west bank
    [[52.5, 48], [52.5, 66], 28, 36],       // the one way up onto the highlands
    [[128.5, 130], [128.5, 118], 20, 24],   // east: from the mill shelf up
    [[160.5, 90], [160.5, 78], 24, 28],
    [[164, 100], [178, 100], 24, 30],       // onto the jungle shelf
    [[160.5, 176], [160.5, 162], 15, 20],   // east: down from the mill shelf toward the lagoon
    [[176.5, 212], [176.5, 198], 10, 15],
    [[186.5, 230], [186.5, 216], 4, 10],    // the east beach
    [[166.5, 224], [166.5, 232], 4, .6],    // Shellback's slipways: down to the water on the east beach,
    [[204.5, 262], [199.3, 262], 1, .6]     //   and on Hermit's Strand
  ];
  const PATHS = [[[16, 276], [24.5, 252]], [[36.5, 228], [70.5, 214], [70.5, 206]], [[70.5, 194], [40.5, 176], [40.5, 170]], [[40.5, 158], [100, 152]],
    [[124, 152], [180, 152], [192.5, 149.5]], [[60.5, 240], [60.5, 250]], [[0, 265], [14, 266], [30, 260], [40, 264.5]], [[30, 260], [24.5, 252]]];
  // the way Pip walks from the bluff to the top of the arch (also the walk-time test)
  const ROUTE = [[16, 276], [24.5, 252], [24.5, 240], [36.5, 240], [36.5, 228], [70.5, 214], [70.5, 206], [70.5, 194], [40.5, 176], [40.5, 170], [40.5, 158],
    [100, 152], [124, 152], [180, 152], [192.5, 149.5], 'lift', [198, 149.5], [205, 149.5], [205, 5.5], [108, 5.5], [108, 9]];
  const CONCHS = [[64, 246], [130, 150.5], [126, 8]];                   // the three conch posts, low, middle, high: west beach (3 m), by the bridge (20 m), top of the arch (56 m)
  const PINS = [[34, 66], [190, 60], [110, 9]];                          // survey pins on the high places: the highlands (36 m), the jungle shelf (34 m), the top of the arch (56 m)
  const SLUICE = { x: 58, z: 100, flume: [61, 65, 69] };                 // the sluice gate and its crank on the highlands, a flume running east to the edge
  const CLAM = { x: 210, z: 274 };                                       // the giant clam on Hermit's Strand (the Conch Horn inside)
  const DIG = [12, 266];                                                 // where the X shows once all three pins are planted: up on Lookout Bluff
  const MILLM = { x: 140, z: 134, rot: -90 };                            // the real watermill: wheel to the south over the race, front door west toward the bridge
  const BALCONY = { x0: 138, x1: 141, z0: 132, z1: 135, y: 28.2 };        // the mill loft: the balcony on its ridge (the teacher's rolled map)
  const GANGWAY = { x0: 138, x1: 141, z0: 125, z1: 132, from: 24, at: 124.5, rise: .525 };   // plank steps from the terrace north of the mill up to the loft
  const ARCHB = { x: 112, z: 152.03, s: 2.9 };                           // the real stone arch footbridge, 2.9 times its own size, spanning the river
  const JETTY = { x: 98, z: 246, floor: 3 };                             // a fishing jetty off the west beach
  const LIFTM = { x: 192.66, z: 146.36, s: 1.5 };                        // the bucket lift cage on the east cliff (its post north of the cage)
  // little alcoves cut into the cliffs, each with a chest behind a cracked boulder: [x0, z0, x1, z1, floor, boulder x, z, chest x, z]
  const ALCOVES = [[21, 69, 26, 72, 36, 24.8, 70.5, 22.2, 70.5],      // the highlands' west wall
                   [59, 121, 62, 124, 20, 60.5, 124.6, 60.5, 122],    // the bridge terrace's north wall
                   [49, 247, 52, 250, 3, 52.6, 248.5, 50.3, 248.5]]; // the west beach, under the bluff
  const STEPS = [[172, 240], [176, 246], [179, 252]];                   // stepping blocks; the strand is 19 m beyond the last (a running double jump plus a dash is 15.5): the ferry's secret
  const START = { x: 37, z: 263, face: 72, pitch: .2 };                   // at the brink of Lookout Bluff: the lagoon, the river's falls and the old gateway below

  /* ---------------- shape the grid ---------------- */
  const band = (cx, cz) => { let b = 0; for (let k = 0; k < BANDS.length; k++) if (cz > BANDS[k] + wob(cx, k)) b = k + 1; return b; };
  each((x, z, cx, cz, i) => {
    if (!inPoly(cx, cz, COVE_FLOOR)) return;
    FLOOR[i] = 1;
    const b = band(cx, cz), east = cx > lineX(cz, RIVER);
    let h = b === 6 ? 3 : REACH[b] + 4, k = b === 6 ? KIND.beach : KIND.grass;
    if (east && b === 3) k = cx < 157 + wob(cz, 4) ? KIND.yard : KIND.grass;                                            // the mill shelf
    if (east && (b === 1 || b === 2) && cx > 168) { h += 6; k = KIND.ledge; }     // the jungle shelf
    if (east && b === 5 && cz > 222) { h = 4; k = KIND.beach; }                    // the east beach
    if (!east && inPoly(cx, cz, HIGHLANDS)) { h = 36; k = KIND.ledge; }            // the north-west highlands
    if (!east && b === 6 && cx < 52) { h = 10; k = KIND.grass; }                     // under the first stairs: part of the terrace, not a pit
    if (cx < BLUFF.x1 + wob(cz, 5) && cz > BLUFF.z0 + wob(cx, 6)) { h = BLUFF.h; k = KIND.grass; }
    if (cz > 284 && cx > 92) { h = 2; k = KIND.rock; }
    G[i] = h; KD[i] = k;
  });
  const rimAt = (cx, cz) => cz < 140 ? RIM : Math.max(28, RIM - Math.floor((cz - 140) / 14) * 3);
  LAND.walls(L, { rimAt, extra: (cx, cz, h) => {
    if ((cz < 2 || cx > 214 || cx < 2) && h >= rimAt(cx, cz)) h += 4 + Math.floor(h1(Math.floor(cx / 4), Math.floor(cz / 4)) * 3) * 2;
    if (inPoly(cx, cz, LANDING)) h = RIM;
    if (cz < ARCH.z1 && ((cx > ARCH.x0 - 5 && cx < ARCH.x0) || (cx > ARCH.x1 && cx < ARCH.x1 + 5))) h = RIM;
    return h; } });
  each((x, z, cx, cz, i) => { if (inPoly(cx, cz, STRAND)) { G[i] = 1; KD[i] = KIND.beach; } });
  each((x, z, cx, cz, i) => {
    let lvl = -1;
    if (FLOOR[i] && ((cx - POOL.x) / POOL.rx) ** 2 + ((cz - POOL.z) / POOL.rz) ** 2 < 1) lvl = REACH[0];
    if (FLOOR[i] && cz >= 30 && cz < 244 && lineDist(cx, cz, RIVER) < riverW(cz)) { let b = 0; for (let k = 0; k < BANDS.length; k++) if (cz > BANDS[k]) b = k + 1; lvl = REACH[b]; }
    if (FLOOR[i] && lineDist(cx, cz, RACE) < 1.8) lvl = REACH[3];
    if (inPoly(cx, cz, LAGOON) && !inPoly(cx, cz, STRAND)) lvl = 0;
    if (cz > 278 && cx > 184 && cx < 199) lvl = 0;                                 // water all round Hermit's Strand: only the ferry (or a fall) gets there
    if (cx > ARCH.x0 && cx < ARCH.x1 && cz > ARCH.z0 && cz < ARCH.z1) lvl = REACH[0];
    if (cx > FALLS.x0 && cx < FALLS.x1 && cz < ARCH.z0) { G[i] = FALLS.lip; KD[i] = KIND.rock; WET[i] = 1; return; }
    if (lvl >= 0) { G[i] = lvl; WET[i] = 1; }
  });
  for (const [sx, sz] of STEPS) for (let z = sz - 1; z < sz + 1; z++) for (let x = sx - 1; x < sx + 1; x++) { const i = I(x, z); G[i] = 1.5; KD[i] = KIND.rock; WET[i] = 0; L.SKIP[i] = 1; }
  for (const [x0, z0, x1, z1, fl] of ALCOVES) for (let z = z0; z < z1; z++) for (let x = x0; x < x1; x++) { const i = I(x, z); G[i] = fl; KD[i] = KIND.rock; WET[i] = 0; }
  LAND.paths(L, PATHS);
  LAND.ramps(L, RAMPS);

  /* ---------------- where Pip can stand ---------------- */
  LAND.walk(L);
  LAND.deck(L, ARCH.x0, ARCH.z0, ARCH.x1, ARCH.z1, ARCH.top);
  // the stone arch footbridge: Pip walks its real curved deck (its profile, from the model, 2.9 times size), ends at the banks' 20 m
  const archFloor = MODELS.makeArchBridge().userData.floor, prof = archFloor.profile.slice().sort((a, b) => a[0] - b[0]);
  const profAt = u => { if (u <= prof[0][0]) return prof[0][1]; for (let k = 1; k < prof.length; k++) if (u <= prof[k][0]) { const [a, ya] = prof[k - 1], [b, yb] = prof[k]; return ya + (yb - ya) * (u - a) / (b - a); } return prof[prof.length - 1][1]; };
  ARCHB.base = BRIDGE.top - Math.max(prof[0][1], prof[prof.length - 1][1]) * ARCHB.s;
  const archZ = ARCHB.z + (-archFloor.x) * ARCHB.s, archHalf = archFloor.w / 2 * ARCHB.s;
  LAND.deck(L, ARCHB.x + prof[0][0] * ARCHB.s - .5, archZ - archHalf, ARCHB.x + prof[prof.length - 1][0] * ARCHB.s + .5, archZ + archHalf, cx => Math.max(BRIDGE.top, ARCHB.base + profAt((cx - ARCHB.x) / ARCHB.s) * ARCHB.s));
  LAND.deck(L, JETTY.x - 3, JETTY.z - 1, JETTY.x + 3, JETTY.z + 1, JETTY.floor);
  LAND.deck(L, PLANKS.x0, PLANKS.z0, PLANKS.x1, PLANKS.z1, PLANKS.top);
  LAND.block(L, (cx, cz) => cx > MILL.x0 && cx < MILL.x1 && cz > MILL.z0 && cz < MILL.z1);
  LAND.block(L, (cx, cz) => Math.abs(cx - WHEEL.x) < WHEEL.r && cz > MILL.z1 && cz < MILL.z1 + 2);
  LAND.deck(L, BALCONY.x0, BALCONY.z0, BALCONY.x1, BALCONY.z1, BALCONY.y);
  LAND.deck(L, GANGWAY.x0, GANGWAY.z0, GANGWAY.x1, GANGWAY.z1, (cx, cz) => GANGWAY.from + (cz - GANGWAY.at) * GANGWAY.rise);
  const lift = LAND.lift(L, LIFT);
  // what they say, by the journey's flags (claude/pip-populate-brief.md, Level 1)
  const COVE1_CAST = {
    odo: { lines: ["Ahoy there, little mapmaker! Odo's the name. I grind the cove's flour.",
                   "My wheel's been still since the sluice jammed. The crank is up on the west ledge, past the Thornbugs.",
                   "Mind the sandstone blocks on the terraces. One of them has legs!"],
           when: [{ if: 'item.conch_horn', lines: ["That clam hasn't opened since my granddad's day! You've a gift, Pip."] },
                  { if: 'cove.millRunning', lines: ["She's turning! Thank you, Pip.",
                     "Your teacher came through years back, measuring my wheel with a bit of string. Left a map in my loft.",
                     "Those conches on the posts are old signal horns. Low, middle, high, my granddad always said."] }] },
    bramble: { showIf: 'met.bramble', hideIf: 'rise.bridgeDown',
               lines: ["Oof, my paws. Still no horn. They say the giant clam only opens for music.",
                       "Odo knows the old conch tune. Ask him once his wheel's turning."],
               when: [{ if: 'item.conch_horn', lines: ["You found it! That's the bridge horn. Blow it at the drawbridge and I can go home.",
                        "My shop opens the moment I'm through. Hearts, half price for you!"] }] },
    ferry: { lines: ["Hop on my shell, little fox. Shellback will paddle you over to Hermit's Strand.", "Hold tight to the rail!"] }
  };
  // who lives here (before the trap check: the ferry is the one way to Hermit's Strand)
  const FOLKS = COVEKIT.folk(L, {
    odo: [131, 142.5, 124, 152],                               // in his yard by the porch, watching the way in from the bridge
    bramble: [106, 151.2, 106, 160],                           // resting on the arch bridge (only once Pip has met him at the drawbridge)
    thornbugs: [[40, 75, 5], [60, 95, 5], [45, 108, 4],        // the highlands: the sluice crank and a survey pin
                [60, 182, 6], [85, 188, 5], [45, 215, 6], [90, 215, 5],   // the terraces
                [186, 66, 4]],                                 // the jungle shelf's pin
    snapclaws: [[80, 243, 0], [58, 252, 90], [170, 226, 180], [190, 225, 180], [208, 262, -90], [207, 280, -90]],   // among block stacks: the west beach, the east beach, Hermit's Strand
    cast: COVE1_CAST,
    ferry: { a: [166.5, 235.3], b: [196.7, 262], via: [[186, 237.5], [195.5, 251]], landA: [166.5, 225], landB: [204, 262] }
  });
  /* Christopher's other folk and ruins (shared/cast.js): an overgrown gateway over the path at the foot of the third ramp,
     and a broken wall along the highlands' brink, seen from all over the west bank. Europa the fox comes to Odo's yard once
     Pip has met her at home. */
  CAST.place(L, {
    ruins: [{ k: 'gate', x: 70.5, z: 209.8, s: 1.15 }, { k: 'wall', x: 34, z: 115.5 }],
    folk: [{ k: 'europa', id: 'europa.cove', x: 153, z: 127.5, lookAt: [146, 122], showIf: 'met.europa',
      lines: ["There's my little fox! Odo lent me his washing line. Look how the dyes dry in this sun!", 'Fancy another colour?'], when: [{ if: 'met.europa.cove', lines: ['Fancy another colour?'] }] }]
  });
  // a crag north of the road to the bridge, bare paper pinned on its face and spread at its foot: a ladder
  DRAW.patch(L, 'conch-cove-1', { n: 'crag', box: [74, 132, 102, 157], max: 29, land: [{ box: [83, 136, 93, 144], h: 28.5, k: KIND.ledge, round: 2.4 }], on: (cx, cz) => cz > 143 && ((cx - 88) / 6) ** 2 + ((cz - 146) / 3.8) ** 2 < 1, board: [95.6, 147.4, 20],
    chests: [[88, 139, 'coins25']], help: 'Draw a line up the cliff.', ghost: [[[88, 149], [88, 141]]], after: () => LAND.traps(L, { start: START }) });
  GLIDE.stones(L, 'conch-cove-1');                                    // the sky stones (shared/glide.js)
  LAND.traps(L, { start: START });

  const TYPE = { name: 'Conch Cove Extended', fog: 0xbfcbe4, sky: 0x8fd0f0, tint: 0xffffff, base: 'g' };
  /* ---------------- built from rock and timber (levels/meadow-kit.js): the high plank bridge, the loft's steps, the shell-mark rock ---------------- */
  function pieces() {
    const P = [], C = [], K = MEADOWKIT, gAt = (x, z) => { const i = I(clamp(Math.floor(x), 0, W - 1), clamp(Math.floor(z), 0, D - 1)); return G[i] - (WET[i] ? 1.6 : 0); };
    K.woodBridge(P, C, PLANKS, () => PLANKS.top + .09, { rails: 'rope', gAt, every: 3.2, trestle: 8 });   // the high plank bridge
    const stepAt = (x, z) => GANGWAY.from + (Math.floor(z) + .5 - GANGWAY.at) * GANGWAY.rise;
    K.woodBridge(P, C, GANGWAY, stepAt, { rails: 'rope', board: .5, every: 2.3, over: .05, lineAt: l => GANGWAY.from + (GANGWAY.z0 + l - GANGWAY.at) * GANGWAY.rise });   // the loft gangway, a step a metre
    K.shellRock(P, C, 87, gAt(86, 31), 30.8, 1.15, .25);   // the shell-mark rock by the pool
    return K.mesh(P, C);
  }

  /* ---------------- filling it (claude/pip-populate-brief.md, Level 1; shared/finds.js) ---------------- */
  // the coins: trails that lead the eye up and along, rings on the high places, a few at every dead end
  const COINS = [
    ...FINDS.trail([[16, 272], [24.5, 252], [24.5, 240], [36.5, 240], [36.5, 228]], 2.6),   // down from the bluff
    ...FINDS.trail([[52.5, 49], [52.5, 65]], 2.2), ...FINDS.ring(PINS[0][0], PINS[0][1], 2.6, 8),          // up onto the highlands, round its pin
    ...FINDS.trail([[165, 100], [177, 100]], 2.4), ...FINDS.ring(PINS[1][0], PINS[1][1], 2.6, 8),          // onto the jungle shelf, round its pin
    ...FINDS.trail([[106, 152.5], [118, 152.5]], 2),                                                         // over the arch bridge
    ...FINDS.trail([[139.5, 125.5], [139.5, 131.5]], 1.5),                                                   // up the loft gangway
    ...FINDS.ring(205, 150, 3, 10),                                                                          // at the top of the lift
    ...FINDS.trail([[200, 5.5], [112, 5.5]], 4), ...FINDS.ring(PINS[2][0], PINS[2][1], 2.4, 8),            // along the rim to the arch, round its pin
    ...FINDS.ring(99.5, 246, 1.2, 6),                                                                        // the end of the jetty
    ...FINDS.ring(212, 286, 1.2, 4), ...FINDS.ring(56, 254.5, 1.2, 4), ...FINDS.ring(70, 60, 1.2, 4), ...FINDS.ring(207, 46, 1.2, 4)   // dead ends
  ];
  // block stacks, real ones, so a tucked Snapclaw is one block among many (each crab has a true block beside it)
  const STACKS = [[83, 241, 20], [77.5, 245.5, -15], [61, 249.5, 60], [55, 255, 0], [173, 224.5, 10], [167, 225.5, -30], [193, 223.5, 0],
                  [196.5, 226.5, 90], [198.5, 223.5, 20], [205, 259, 0], [211, 265, 40], [204.5, 281, -20], [209.5, 277, 0], [60, 240, 0], [150, 225.5, 10]];
  const built = {};
  function build(room) {
    // plants keep clear of everything placed, so it can be seen
    const CLEAR = [...PINS.map(([x, z]) => [x, z, 4]), [SLUICE.x + 6, SLUICE.z, 9], ...CONCHS.map(([x, z]) => [x + 1, z, 3]), [CLAM.x, CLAM.z, 4], [DIG[0], DIG[1], 3],
      ...ALCOVES.map(a => [a[5], a[6], 4]), [212, 145.5, 3], [200.5, 224.5, 3], [211, 284.5, 3], [151, 131, 4], [130.8, 137.5, 3], [130.5, 131, 2.5], [4.5, 259.5, 2.5],
      ...STACKS.map(([x, z]) => [x, z, 2]), ...CAST.clear(L), [39, 262, 6], [6, 265, 5], [JETTY.x - 4, JETTY.z, 3], [MILLM.x, MILLM.z + 9, 5]];
    const pm = pieces(), pl = COVEKIT.plants(L, ROUTE, CLEAR); built.plants = pl;
    const F = FINDS.start(L), running = () => J.has('cove.millRunning');
    built.coins = F.coins(COINS);
    // the mill, its sign, Odo's yard
    const mill = F.model('makeWatermill', MILLM.x, MILLM.z, { y: MILL.y, rot: MILLM.rot, always: true });
    const millOn = on => { mill.userData.wheelSpeed = on ? .6 : 0; mill.userData.setWater?.(on); };
    millOn(running());
    F.sign(130.5, 131, -90, "Odo's Mill. Fresh flour, when the wheel turns.");
    F.model('makeLaundryLine', 151, 131, { rot: 0 }); F.prop('makeWheelbarrow', 130.8, 137.5, { rot: 20 });
    // the loft: the teacher's clue
    F.clue('cove', 'makeRolledMap', 139.4, 133.6, { y: BALCONY.y, rot: 30, toast: 'A rolled map tied with teal ribbon. Your teacher\'s hand, and an arrow pointing north.' });
    // the sluice gate and crank on the highlands, and its flume running to the edge
    const gate = F.model('makeSluiceGate', SLUICE.x, SLUICE.z, { rot: 90 }), flumes = SLUICE.flume.map(x => F.model('makeFlume', x, SLUICE.z, { rot: 90 }));
    const water = on => flumes.forEach((f, i) => { f.userData.setWater?.(on); f.userData.setSpill?.(on && i === flumes.length - 1); });
    if (running()) gate.userData.setGate?.(1); water(running());
    F.hit(SLUICE.x + .26, gate.position.y, SLUICE.z - .8, 1.9, ({ say }) => {
      if (running()) { say('The sluice is open. Water runs down to the mill.'); return; }
      gate.userData.play?.('open'); J.set('cove.millRunning'); water(true); millOn(true); say('The wheel turns! Water runs down the mill race.'); }, 'Turn', 'turn');
    // the three conch posts: low, middle, high opens the giant clam
    const posts = CONCHS.map(([x, z]) => F.model('makeConchPost', x, z, { rot: 0 }));
    const NOTES = ['Hooo! A low note.', 'Hooo! A middle note.', 'Hooo! A high note.'];
    const clam = F.model('makeGiantClam', CLAM.x, CLAM.z, { rot: -90, s: 1.4 }), horn = PIECES.MAKE.conch_horn();
    horn.position.set(CLAM.x - .4, LAND.surf(L, CLAM.x, CLAM.z) + .7, CLAM.z); horn.userData.y0 = horn.position.y;
    const hornItem = { k: 'conch_horn', m: horn, hidden: false, got: J.has('item.conch_horn') }; horn.visible = J.has('cove.clamOpen') && !hornItem.got;
    if (J.has('cove.clamOpen')) clam.userData.setOpen?.(1);
    let tune = [];
    posts.forEach((p, i) => F.hit(p.position.x + 1.15, p.position.y, p.position.z, 1.8, ({ say, W: world }) => {
      p.userData.play?.('blow');
      if (J.has('cove.clamOpen')) { say(NOTES[i]); return; }
      if (i === tune.length) { tune.push(i); say(NOTES[i]); } else { tune = i === 0 ? [0] : []; world.conchAt = tune.length; say(i === 0 ? NOTES[0] : 'The note fades away. That isn\'t the old tune.'); return; }
      world.conchAt = tune.length;                            // (which post is next, for the goal pointer)
      if (tune.length === 3) { J.set('cove.clamOpen'); clam.userData.play?.('open'); horn.visible = !hornItem.got; setTimeout(() => say('The giant clam opens!'), 1600); } }, 'Blow', 'horn'));
    // the stone arch footbridge (Bramble rests on it), the bucket lift, the jetty, the stepping blocks, the block stacks
    F.prop('makeArchBridge', ARCHB.x, ARCHB.z, { y: ARCHB.base, rot: 90, s: ARCHB.s });
    const cage = F.model('makeBucketLift', LIFTM.x, LIFTM.z, { y: LIFT.low, rot: 90, s: LIFTM.s, always: true });
    cage.userData.setTop?.((LIFT.high - LIFT.low + 4.5) / LIFTM.s); built.cage = cage;
    F.prop('makeCoconutPalm', 42.4, 266.2, { rot: 200, s: 1.15 }); F.prop('makeHibiscusBush', 36.4, 257.2, { rot: 40 }); F.prop('makeHibiscusFlower', 38, 256.4, { rot: 10, s: 1.2 }); F.prop('makeHibiscusBush', 43, 260.6, { rot: 130, s: .9 }); F.prop('makeFernClump', 41.4, 267.6, { s: 1.1 });   // framing the first view from the bluff
    F.prop('makeCoconutPile', 163, 148.6, { rot: 20 }); F.prop('makeWheelbarrow', 161.4, 156, { rot: -60 }); F.prop('makeBlockStack', 171, 156.8, { rot: 15 }); F.prop('makeHibiscusBush', 173.2, 158, {}); F.prop('makeHibiscusBush', 166, 147.4, { s: .9 });   // along the road to the lift
    F.prop('makeJetty', JETTY.x, JETTY.z, { y: JETTY.floor - 1.716, rot: 90 });
    for (const [sx, sz] of STEPS) F.prop('makeStepBlock', sx, sz, { y: 1.5 - .44 * 2.2, s: 2.2 });
    for (const [x, z, rot] of STACKS) F.prop('makeBlockStack', x, z, { rot });
    // the survey pins, the X, the signs
    PINS.forEach(([x, z], n) => F.pin('cove', n + 1, x, z));
    F.dig('cove', DIG[0], DIG[1]);
    F.sign(4.5, 259.5, 90, 'West: Windmill Rise, home.');
    // the chests (six, one hidden) and their secrets
    for (const [, , , , , bx, bz, cx, cz] of ALCOVES) { F.boulder(bx, bz, { s: 2.1, rot: 90 }); F.chest(cx, cz, { rot: 90 }); }   // broken open: behind cracked boulders
    F.chest(212, 145.5, { rot: 0 });                       // up high: at the top of the lift
    F.chest(200.5, 224.5, { rot: -90 });                   // behind: the wall of block stacks at the east beach's end
    F.chest(211, 284.5, { rot: 180, hidden: true });       // hidden: at the far end of Hermit's Strand, it shows when Pip comes close
    F.chest(47.5, 119, { rot: 0 });                        // behind the ruined wall, at the very brink
    F.model('makeSparkleRing', 26.5, 70.5, { y: 36.02 }); F.model('makeSparkleRing', 54.5, 248.5, { y: 3.02 });   // glints that hint
    built.F = F;
    J.on('cove.millRunning', () => millOn(true));
    const NEW = CAST.finish(L, F), R = F.room(), stackSolids = STACKS.map(([x, z]) => [x, z, 1.05]);
    const rm = LAND.room(L, { chunk: 60, solids: [...pl.solids, ...stackSolids, [42.4, 266.2, .4], [171, 156.8, 1.05], [161.4, 156, .8]], foes: FOLKS.foes, npcs: [...FOLKS.npcs, ...NEW.npcs], journey: 'cove', id: 'conch-cove-1', name: 'Conch Cove Extended', type: TYPE, start: room.start || START, exits: [{ side: 'w', at: 262, w: 6 }],
      items: [...R.items, hornItem], chests: R.chests, cracks: R.cracks, signs: R.signs, hits: R.hits, zones: R.zones, cull: R.cull,
      forest: { keep: [[-13, 265, 19]], kinds: [['makeCoconutPalm', 1.5], ['makeYoungPalm', 1.6], ['makeLeaningPalm', 1.5]] },
      add: [pm, ...COVEKIT.rockArch(L, ARCH, { foot: REACH[0] - 1.6, vines: 44 }), ...pl.meshes, ...R.add, ...NEW.add, horn, COVEKIT.falls(FALLS, ARCH, REACH[0])], grounds: [pm],
      // sound (shared/sound.js): the sea all round; the Great Arch's waterfall; the wheel splashing and the chimney once the mill runs
      bed: 'amb_seaside',
      sounds: [{ k: 'spot_waterfall', x: (FALLS.x0 + FALLS.x1) / 2, y: 34, z: ARCH.z1 + 4, ref: 7, max: 60 },
               { k: 'spot_waterfall', x: WHEEL.x, y: WHEEL.y, z: WHEEL.z + 1, ref: 2.5, max: 20, gain: .55, on: () => J.has('cove.millRunning') },
               { k: 'spot_chimney', x: MILLM.x, y: MILL.ridge, z: MILLM.z, ref: 2.5, max: 18, on: () => J.has('cove.millRunning') }],
      // the stone bridge is a deck to walk on, but it's stone underfoot
      groundAt: (x, z) => x > BRIDGE.x0 && x < BRIDGE.x1 && z > BRIDGE.z0 && z < BRIDGE.z1 ? 'stone' : null });
    if (lift.mesh) lift.mesh.visible = false;   // the real cage is the lift now; the grey plate stays only as the floor Pip stands on
    return rm;
  }
  LAND.register('conch-cove-1', build);
  return {
    id: 'conch-cove-1', name: 'Conch Cove Extended', subtitle: 'Level 1 · filled',
    cast: ['fox', 'ruin_gate', 'ruin_wall'],
    textures: ['thornbug', 'flora', 'finds', 'builds'],   // groups made by shared code (the foes, the instanced rocks, chests, signposts); levels/build.py finds the rest
    room: () => ({ level: 'conch-cove-1', format: 'pip-room', version: 1, id: 'conch-cove-1', name: 'Conch Cove Extended', type: 'clover_meadow', size: [W, D], start: { ...START } }),
    update: (dt, Wd) => { LAND.update(L, dt, Wd); PLANTS.update(LAND.TIME.value); FINDS.update(LAND.TIME.value, dt);
      if (built.cage) built.cage.userData.setLift?.(Math.max(0, (lift.y - LIFT.low) / LIFTM.s - .35)); },
    get plants() { return built.plants; }, get built() { return built; },
    VIEWS: { postcard: { pos: [30, 62, 316], look: [118, 32, 60], fov: 40, hazeNear: 150, hazeFar: 800 }, top: { pos: [108, 470, 140], look: [108, 0, 144], fov: 40, up: [0, 0, -1] } },
    L, W, D, G, WALK, WET, KD, KIND, FOLKS, COINS, ALCOVES, STACKS, CLAM, SLUICE, DIG, BALCONY, LIFTM, TRAP: L.TRAP, BACK: L.BACK, ROUTE, START, CONCHS, PINS, ARCH, MILL, LIFT, BRIDGE, lift,
    surfCell: (x, z) => LAND.surf(L, x, z), isWater: (x, z) => LAND.isWater(L, x, z), trapAt: (x, z) => LAND.trapAt(L, x, z), trapPatches: () => LAND.trapPatches(L)
  };
})();
