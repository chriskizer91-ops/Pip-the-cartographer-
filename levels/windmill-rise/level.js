/* ======================= levels/windmill-rise/level.js =======================
   Windmill Rise, LEVEL 2 (the plan's "Level 1. Windmill Rise"): home, a meadow hill, morning.
   168 x 220 m = 36,960 m², three times Conch Cove (Level 0, 96 x 128 m). Grey-box, Dec 1 2026.

   Pip starts in his cottage garden at the front left. The meadow rises gently away from him to the north.
   In the middle, the round hill climbs in four terraces (12, 16, 20, 24 m) with the windmill on top. The
   path spirals once round it: a ramp up on the south face, round to the west, up, round to the north, up,
   round to the east, up into the windmill yard. The hoist (a lift, for now) carries Pip to the windmill's balcony; its sail boards ride on up to 20 m.
   The creek runs from a spring shelf in the north-west, past the cottage, to the duck pond.
   New room to explore (the plan's sketch was for a small room):
   - the spring shelf (18 m) in the north-west, with the creek's pond, up one ramp
   - the north-east ridge (20 m), joined to the hill's third terrace by a land saddle; a long ramp down the
     far side to the north meadow and the drawbridge (an upper loop)
   - the orchard rock (16 m): boulder steps up its south side, a high plank bridge across to the second terrace
   - the orchard, the well, the duck pond, the palms by the east road
   - the lookout, seven stepping blocks up to a prize, in the corner outside the garden gate; and two cracked boulders,
     one stopping the gap in the old sheep pen, one hiding a nook in the east wall past the well
   Roads out: west (to Mirrormere, over the west plank bridge), east (to Conch Cove), north over the gorge
   (the drawbridge, raised: needs the Conch Horn). The gorge is 18 to 22 m wide, wider than Pip's best jump
   (15.5 m), so the far bank is cut off on purpose until the bridge comes down. */
const LEVEL = (() => {
  const { KIND, clamp, inPoly, lineDist, wob, h1 } = LAND, loop = DRAW.loop;
  const W = 168, D = 220;
  const L = LAND.create(W, D), { G, KD, WET, FLOOR, WALK } = L;
  const I = (x, z) => z * W + x, each = fn => LAND.each(L, fn), q = v => Math.round(v * 2) / 2;

  /* ---------------- the plan, in metres ---------------- */
  // the meadow: 2 m at the front, rising to 10 m by the gorge, with a gentle swell (never steeper than a walk)
  const base = (cx, cz) => 2 + 8 * clamp((190 - cz) / 130, 0, 1) + .9 * Math.sin(cx * .045 + 1) * Math.sin(cz * .05);
  const MEADOW = (cx, cz) => q(base(cx, cz));
  const HILL = { x: 90, z: 96, rx: 44, rz: 42 }, TIERS = [1, .74, .55, .34], TIER_H = [12, 16, 20, 24];
  const SHELF = [[6, 18], [46, 20], [48, 50], [44, 72], [6, 74]];            // the spring shelf, 18 m
  const RIDGE = { x0: 120, z0: 36, z1: 86, h: 20 };                          // the north-east ridge, to the east wall
  const SADDLE = { x0: 100, x1: 130, z0: 74.5, z1: 78.5, h: 20 };            // land bridge: third terrace to the ridge
  const ROCK = { x0: 138, x1: 156, z0: 100, z1: 120, h: 16 };                // the orchard rock (a survey pin on top)
  const BOULDERS = [[140, 128, 8.5], [144, 125, 11], [148, 122, 13.5]];      // 3 x 3 m steps up the rock's south side
  const GORGE = { z0: 8, z1: 28 }, BANK = { x0: 56, x1: 112, h: 9.1 };      // the far bank, cut off until the drawbridge (level with the south pier, so the lowered decks meet)
  const PIERS = { x0: 76, x1: 92, s: 25.5, n: 9.5 };                         // drawbridge piers: the gap between is 16 m (two 8.4 m decks)
  const CREEK = [[26, 72], [28, 92], [32, 112], [40, 132], [52, 150], [66, 166], [84, 180], [100, 192], [112, 198]];
  const STREAM = [[24, 52], [25, 64], [26, 74]];                             // from the shelf pond to the shelf edge
  const SPRING = { x: 24, z: 46, rx: 9, rz: 7, y: 17 }, POND = { x: 118, z: 199, rx: 14, rz: 8, y: .5 };
  // the lake nobody drew (shared/draw.js): bare paper past the duck pond, up to the south-east walls, until a bridge is drawn over it.
  // Its two islets are farther from the shore than Pip's best jump (15.5 m)
  const LAKE = [[101, 215], [102.5, 203], [108, 193], [116, 186.5], [128, 184.5], [141, 185], [149, 190], [155, 193.5], [163, 194], [163, 215]], ISLES = [[131, 206.3, 4.4, 2], [150, 208.6, 3.1, 2]];
  const YARD = { x0: 8, x1: 38, z0: 180, z1: 212, gate: [194, 199] };        // Pip's garden, walled, the gate on the east
  const COTTAGE = { x: 22, z: 190 };
  const MILL = { x: 90, z: 96, y: 24, rIn: 5.6, rOut: 8.3, deck: 7.61 };     // the real windmill (22 m); its balcony ring is the floor at deck
  const LIFT = { x0: 89, x1: 91, z0: 104, z1: 106, low: 24, high: 24 + 7.61, speed: 2.4 };   // the hoist up to the balcony (a stand-in lift)
  const SBRIDGE = { x0: 69, x1: 73, z0: 162, z1: 178 }, WBRIDGE = { x0: 23, x1: 37, z0: 101, z1: 105 };
  const HIGH = { x0: 116, x1: 139, z0: 108, z1: 111.5, top: 16 };            // orchard rock to the second terrace
  const PEN = { x0: 54, x1: 63, z0: 70, z1: 78 };                            // the old sheep pen, first terrace north-west
  const WELL = { x: 124, z: 172 };
  const DIG = { x: 116.5, z: 128.5 };                                         // where the three scarecrows' arms cross (not marked)
  const SCARECROWS = [[104, 134], [122, 118], [106, 125]].map(([x, z]) => [x, z, Math.atan2(DIG.z - z, DIG.x - x)]);

  // the hill's terraces, as tiers 0 (meadow) to 4 (the windmill yard); edges wander in whole metres
  const ell = (cx, cz) => Math.hypot((cx - HILL.x) / HILL.rx, (cz - HILL.z) / HILL.rz);
  function tierAt(cx, cz) { const e = ell(cx, cz), a = Math.atan2(cz - HILL.z, cx - HILL.x) * 24; let t = 0; for (let k = 0; k < 4; k++) if (e < TIERS[k] + wob(a, k + 3) * .02) t = k + 1; return t; }
  // points round a terrace at the middle of its ring, from angle a0 to a1 (degrees: 90 = south, 180 = west, 270 = north)
  const ring = (s, a0, a1, step = 10) => { const o = []; for (let a = a0; a1 > a0 ? a <= a1 : a >= a1; a += a1 > a0 ? step : -step) o.push([+(HILL.x + Math.cos(a * Math.PI / 180) * s * HILL.rx).toFixed(1), +(HILL.z + Math.sin(a * Math.PI / 180) * s * HILL.rz).toFixed(1)]); return o; };
  const S1 = (1 + .74) / 2, S2 = (.74 + .55) / 2, S3 = (.55 + .34) / 2;

  const RAMPS = [
    [[90.5, 156], [90.5, 134], MEADOW(90.5, 156), 12],          // the spiral, 1: meadow up the south face to the first terrace
    [[49, 96.5], [63, 96.5], 12, 16],                             // 2: west, first to second terrace
    [[90.5, 67.5], [90.5, 79], 16, 20],                           // 3: north, second to third
    [[111.5, 96.5], [100.5, 96.5], 20, 24],                       // 4: east, third terrace into the windmill yard
    [[58, 44.5], [40, 44.5], MEADOW(58, 44.5), 18],              // up onto the spring shelf
    [[96, 38.5], [126, 38.5], MEADOW(96, 38.5), 20]              // the long ramp up the ridge's north end
  ];
  const PATHS = [[[36, 197], [40, 196.5], [60, 186], [71, 178]], [[71, 162], [90.5, 156]], [[0, 103], [23, 103]], [[37, 103], [44, 103]],
    [[21.5, 209], [26, 202.5], [36, 197]], [[22, 195.5], [25.5, 203]], [[90.5, 156], [122, 148], [168, 145.5]], [[84, 28], [84, 34], [96, 38.5]], [[40, 196.5], [30, 170], [20, 140], [15, 112], [14, 103]],
    ring(S1, 95, 175, 6), ring(S2, 185, 265, 6), ring(S3, 275, 355, 6)];
  // the way Pip walks from his garden to the windmill balcony (also the walk-time test)
  const ROUTE = [[31, 203], [36, 197], [40, 196.5], [60, 186], [71, 178], [71, 161], [90.5, 156], [90.5, 134],
    ...ring(S1, 100, 170), [49, 101], [49, 96.5], [63, 96.5], ...ring(S2, 190, 260), [90.5, 67.5], [90.5, 79],
    ...ring(S3, 280, 350), [111.5, 96.5], [100.5, 96.5], [100, 104], [96, 106.5], [90, 105], 'lift', [90, 102.5]];
  const PINS = [[8.5, 180.5], [150, 108], [99, 90]];                         // garden wall, orchard rock, windmill yard
  /* the lookout: six stepping blocks winding up round a tall one, a jump apart each (one jump clears them, two make it easy),
     in the corner of the meadow outside the garden gate. Its light is one of the first things Pip sees. [x0, z0, wide, height] */
  const LOOKOUT = [[52, 205, 3, 4.7], [52, 199, 3, 6.9], [58, 197, 3, 9.1], [64, 199, 3, 11.3], [65, 205, 3, 13.5], [60, 210, 3, 15.7], [58, 204, 4, 17.5]];
  const PRIZE = { k: 'heart_container', flag: 'heart.rise', x: 60, z: 206, rot: 180 };   // on the tallest one
  const NOOK = [162, 184, 165, 187, 161.2, 185.5];                         // a nook in the east wall past the well: x0, z0, x1, z1, then its cracked boulder
  const START = { x: 23, z: 205, face: 29, pitch: .17 };                     // in the garden, the cottage beside him and the windmill over the wall

  /* ---------------- shape the grid ---------------- */
  const inR = (cx, cz, r) => cx > r.x0 && cx < r.x1 && cz > r.z0 && cz < r.z1;
  each((x, z, cx, cz, i) => {
    const open = (cx > 6 && cx < 162 && cz > GORGE.z0 && cz < 214) || (cz < GORGE.z0 && cx > BANK.x0 && cx < BANK.x1) ||
      (cx < 6 && cz > 100 && cz < 106) || (cx > 162 && cz > 142 && cz < 148);
    if (!open) return;
    FLOOR[i] = 1;
    let h = MEADOW(cx, cz), k = KIND.grass;
    const t = tierAt(cx, cz);
    if (t) { h = TIER_H[t - 1]; k = t === 4 ? KIND.yard : KIND.grass;
      const e = ell(cx, cz), a = Math.atan2(cz - HILL.z, cx - HILL.x) * 180 / Math.PI;
      if (t === 2 && a > 55 && a < 125) k = KIND.ledge;                   // the long grass on the second terrace's south side
      if (t === 1 && Math.abs(a) < 28 && e > .8) k = KIND.yard; }          // the turnip patch, first terrace east
    if (inPoly(cx, cz, SHELF)) { h = 18; k = KIND.ledge; }
    if (cx > (cz > 70 ? 128 : RIDGE.x0) + wob(cz, 7) && cz > RIDGE.z0 && cz < RIDGE.z1 + wob(cx, 8)) { h = RIDGE.h; k = KIND.ledge; }
    if (inR(cx, cz, SADDLE)) { h = SADDLE.h; k = KIND.ledge; }
    if (inR(cx, cz, ROCK)) { h = ROCK.h; k = KIND.rock; }
    for (const [bx, bz, bh] of BOULDERS) if (cx > bx && cx < bx + 3 && cz > bz && cz < bz + 3) { h = bh; k = KIND.rock; }
    for (const [bx, bz, w, bh] of LOOKOUT) if (cx > bx && cx < bx + w && cz > bz && cz < bz + w) { h = bh; k = KIND.ledge; }
    if (cz < GORGE.z0) { h = BANK.h; k = KIND.grass; }
    else if (cz < GORGE.z1 + wob(cx, 3)) {
      if (cx > PIERS.x0 && cx < PIERS.x1 && cz > PIERS.s) { h = MEADOW(84, 30); k = KIND.rock; }
      else if (cx > PIERS.x0 && cx < PIERS.x1 && cz < PIERS.n) { h = BANK.h; k = KIND.rock; }
      else { h = 0; WET[i] = 1; }
    }
    if (cx > YARD.x0 && cx < YARD.x1 && cz > YARD.z0 && cz < YARD.z1 && (x === YARD.x0 || x === YARD.x1 - 1 || z === YARD.z0 || z === YARD.z1 - 1) &&
      !(x === YARD.x1 - 1 && cz > YARD.gate[0] && cz < YARD.gate[1])) { h += 1.2; k = KIND.rock; }    // the garden wall
    G[i] = h; KD[i] = k;
  });
  LAND.walls(L, { rimAt: (cx, cz) => 22 + 12 * clamp((200 - cz) / 170, 0, 1), extra: (cx, cz, h) => cz < GORGE.z0 ? Math.max(h, 34) : h });
  // water: the gorge was set above; the creek (stepping down in half metres), the stream and pond on the shelf, the duck pond
  each((x, z, cx, cz, i) => {
    if (!FLOOR[i] || cz < GORGE.z1 + 3) return;
    let lvl = -1;
    if (lineDist(cx, cz, CREEK) < 2.5) lvl = inPoly(cx, cz, SHELF) ? SPRING.y : Math.max(POND.y, q(base(cx, cz) - 1.5));
    if (inPoly(cx, cz, SHELF) && lineDist(cx, cz, STREAM) < 1.6) lvl = SPRING.y;
    if (((cx - SPRING.x) / SPRING.rx) ** 2 + ((cz - SPRING.z) / SPRING.rz) ** 2 < 1) lvl = SPRING.y;
    if (((cx - POND.x) / POND.rx) ** 2 + ((cz - POND.z) / POND.rz) ** 2 < 1) lvl = POND.y;
    if (inPoly(cx, cz, LAKE)) { lvl = POND.y; for (const [ix, iz, r, h] of ISLES) if (Math.hypot(cx - ix, cz - iz) < r + wob(Math.atan2(cz - iz, cx - ix) * 6, 5) * .3) { lvl = -1; G[i] = h; KD[i] = KIND.grass; } }
    if (lvl >= 0) { G[i] = lvl; WET[i] = 1; KD[i] = KIND.grass; }
  });
  { const [x0, z0, x1, z1] = NOOK; for (let z = z0; z < z1; z++) for (let x = x0; x < x1; x++) { const i = I(x, z); G[i] = MEADOW(161, 185.5); KD[i] = KIND.rock; WET[i] = 0; } }
  LAND.paths(L, PATHS);
  LAND.ramps(L, RAMPS);

  /* ---------------- where Pip can stand ---------------- */
  LAND.walk(L);
  // the garden wall: the plan's raised squares are what Pip can hop up on and walk along; the ground under them stays the garden's, and the stones are drawn in pieces()
  const onWall = (x, z) => x >= YARD.x0 && x < YARD.x1 && z >= YARD.z0 && z < YARD.z1 && (x === YARD.x0 || x === YARD.x1 - 1 || z === YARD.z0 || z === YARD.z1 - 1) && !(x === YARD.x1 - 1 && z + .5 > YARD.gate[0] && z + .5 < YARD.gate[1]);
  each((x, z, cx, cz, i) => { if (!onWall(x, z)) return; G[i] = +(G[i] - 1.2).toFixed(2); KD[i] = KIND.grass; L.DECK[i] = 1; });
  const deckTop = (cx, cz) => MEADOW(cx, cz) + .2;
  LAND.deck(L, SBRIDGE.x0, SBRIDGE.z0, SBRIDGE.x1, SBRIDGE.z1, deckTop);
  LAND.deck(L, WBRIDGE.x0, WBRIDGE.z0, WBRIDGE.x1, WBRIDGE.z1, deckTop);
  LAND.deck(L, HIGH.x0, HIGH.z0, HIGH.x1, HIGH.z1, HIGH.top);
  each((x, z, cx, cz, i) => { const d = Math.hypot(cx - MILL.x, cz - MILL.z); if (d > MILL.rIn && d < MILL.rOut) { WALK[i] = MILL.y + MILL.deck; L.DECK[i] = 1; } });   // the balcony ring (from the yard, a wall)
  LAND.block(L, (cx, cz) => Math.hypot(cx - MILL.x, cz - MILL.z) <= MILL.rIn);                 // the windmill's body
  LAND.block(L, (cx, cz) => cx > COTTAGE.x - 5.6 && cx < COTTAGE.x + 5.1 && cz > COTTAGE.z - 4 && cz < COTTAGE.z + 4.4);   // the map cottage's walls
  LAND.block(L, (cx, cz) => Math.abs(cx - WELL.x) < 1 && Math.abs(cz - WELL.z) < 1);
  LAND.block(L, (cx, cz) => cz < 2.5 && cx > 76 && cx < 86);                                  // the Bramblewick gate, shut for now (Bramblewick comes later)
  const penWall = (cx, cz) => inR(cx, cz, { x0: PEN.x0 - .1, x1: PEN.x1 + .1, z0: PEN.z0 - .1, z1: PEN.z1 + .1 }) && !inR(cx, cz, { x0: PEN.x0 + 1, x1: PEN.x1 - 1, z0: PEN.z0 + 1, z1: PEN.z1 - 1 });
  const penGap = (cx, cz) => cz > PEN.z1 - 1 && cx > PEN.x0 + 3 && cx < PEN.x0 + 5;          // the cracked bit of wall (a gap for now)
  LAND.block(L, (cx, cz) => penWall(cx, cz) && !penGap(cx, cz));
  const lift = LAND.lift(L, LIFT);
  /* ---------------- Christopher's other folk and ruins (shared/cast.js) ----------------
     The broken watchtower stands on the north-east ridge, over everything; an old breached wall lies in the east meadow.
     Callisto the hare's race runs once round that meadow from the end of the south bridge; Europa the fox is by the
     laundry in Pip's own garden. */
  CAST.place(L, {
    ruins: [{ k: 'tower', x: 147, z: 66, rot: 150, s: 1.15 }, { k: 'breach', x: 104.5, z: 170.5, rot: 14, s: .8 }],
    folk: [
      { k: 'callisto', x: 78.5, z: 166.5, lookAt: [71, 161], race: [[84, 169], [99, 164.5], [116, 160.5], [134, 159], [149, 158], [156.5, 164.5], [149, 171], [137, 168.5], [127, 165.5], [118.5, 173.5], [106, 179.5], [91, 174.5]] },
      { k: 'europa', x: 16.5, z: 205.5, lookAt: [31, 203] }
    ]
  });
  DRAW.lake(L, 'windmill-rise', { box: [106, 178, 160, 216], y: POND.y, wet: (cx, cz) => inPoly(cx, cz, LAKE), board: [124, 181.6, 180], ink: 42, hint: 'Bare paper! Nobody ever drew this lake. Try the map board by the well.',
    chests: [[131, 208, 'coins25'], [150, 209.2, 'coins25']], after: () => LAND.traps(L, { start: START }) });
  // a crag west of the way from the south bridge, with bare paper at its foot: a ladder up it, or a mushroom beside it
  DRAW.patch(L, 'windmill-rise', { n: 'crag', box: [54, 140, 82, 168], max: 12.6, land: [{ box: [62, 148, 71, 154], h: 12, k: KIND.ledge, round: 2.4 }], on: (cx, cz) => cz > 153 && ((cx - 66.5) / 6) ** 2 + ((cz - 156.4) / 4) ** 2 < 1, board: [74.4, 157.4, 20],
    chests: [[66.5, 150.2, 'coins25']], help: 'Draw a line up the cliff, or a circle by it.', ghost: [[[66.4, 159.4], [66.6, 151]], loop(66.4, 157.4, 2)], after: () => LAND.traps(L, { start: START }) });
  GLIDE.stones(L, 'windmill-rise');                                    // the sky stones (shared/glide.js)
  LAND.traps(L, { start: START });

  /* ---------------- built from timber and stone (levels/meadow-kit.js) ---------------- */
  function pieces() {
    const P = [], C = [], K = MEADOWKIT, BEAM = LIFT.high + 4.4, walkAt = (x, z) => WALK[I(Math.floor(x), Math.floor(z))], gAt = (x, z) => G[I(clamp(Math.floor(x), 0, W - 1), clamp(Math.floor(z), 0, D - 1))];
    K.woodBridge(P, C, SBRIDGE, deckTop); K.woodBridge(P, C, WBRIDGE, deckTop);
    K.woodBridge(P, C, HIGH, () => HIGH.top + .09, { rails: 'rope', gAt, every: 3.3, trestle: 7 });
    // Pip's garden wall, mossy and low, with a rose arch over the gate
    const x0 = YARD.x0 + .5, x1 = YARD.x1 - .5, z0 = YARD.z0 + .5, z1 = YARD.z1 - .5, top = (x, z) => walkAt(clamp(x, YARD.x0, YARD.x1 - .01), clamp(z, YARD.z0, YARD.z1 - .01)), W1 = { flowers: .16 };
    K.stoneWall(P, C, [YARD.x0, z0], [YARD.x1, z0], top, gAt, W1); K.stoneWall(P, C, [YARD.x0, z1], [YARD.x1, z1], top, gAt, W1); K.stoneWall(P, C, [x0, z0 + .5], [x0, z1 - .5], top, gAt, W1);
    K.stoneWall(P, C, [x1, z0 + .5], [x1, YARD.gate[0]], top, gAt, W1); K.stoneWall(P, C, [x1, YARD.gate[1]], [x1, z1 - .5], top, gAt, W1);
    K.gateway(P, C, x1, (YARD.gate[0] + YARD.gate[1]) / 2, YARD.gate[1] - YARD.gate[0] - 1.1, gAt(x1, 196.5));
    // the old sheep pen: a drystone wall gone mossy, its gap stopped by a cracked boulder
    const penTop = (x, z) => gAt(x, z) + 1.3, PW = { moss: .6 }, gx = PEN.x0 + 3;
    K.stoneWall(P, C, [PEN.x0, PEN.z0 + .5], [PEN.x1, PEN.z0 + .5], penTop, gAt, PW); K.stoneWall(P, C, [PEN.x0 + .5, PEN.z0 + 1], [PEN.x0 + .5, PEN.z1 - 1], penTop, gAt, PW); K.stoneWall(P, C, [PEN.x1 - .5, PEN.z0 + 1], [PEN.x1 - .5, PEN.z1 - 1], penTop, gAt, PW);
    K.stoneWall(P, C, [PEN.x0, PEN.z1 - .5], [gx, PEN.z1 - .5], penTop, gAt, PW); K.stoneWall(P, C, [gx + 2, PEN.z1 - .5], [PEN.x1, PEN.z1 - .5], penTop, gAt, PW);
    // the hoist's beam, out from under the balcony's edge
    { const bx = (LIFT.x0 + LIFT.x1) / 2, bz = (LIFT.z0 + LIFT.z1) / 2, y = BEAM; for (const s of [-1, 1]) { K.timber(P, C, [bx + s * 1.5, MILL.y - .3, bz + .3], [bx + s * 1.5, y, bz + .3], .34, .34, { k: 1 }); K.timber(P, C, [bx + s * 1.5, y - 1.3, bz + .3], [bx + s * .5, y - .1, bz + .3], .2, .22, {}); K.rock(P, C, bx + s * 1.5, MILL.y - .2, bz + .3, .5, .6, .5, { seed: 60 + s }); }
      K.timber(P, C, [bx - 2, y + .1, bz + .3], [bx + 2, y + .1, bz + .3], .4, .4, { k: 1.1 }); K.timber(P, C, [bx, y - .5, bz - .12], [bx, y - .5, bz + .42], .5, .5, { round: true, k: .9 }); K.knot(P, C, [bx, y, bz + .3], .4, .3); }
    return K.mesh(P, C);
  }
  /* ---------------- plants (detail): grown by rules over the land, merged per area, swaying ----------------
     f is what the square is: f.k its kind, f.h height, f.path / f.water / f.cliff metres to a path, water, or the
     foot of a face. Meadow and shelf/ridge tops get oaks and birches; terraces get flowers and grass; the second
     terrace its long grass; the turnip patch turnips; flower bushes line the paths; ferns by the creek. */
  const soft = f => f.k === KIND.grass || f.k === KIND.ledge, low = f => f.h < 11, high = f => f.h >= 17 && f.k === KIND.ledge;
  const PLANT_RULES = [
    { shape: 'oak', every: 10, size: [.85, 1.35], solid: .45, p: f => soft(f) && f.path > 4 && (low(f) || high(f)) ? .35 : 0 },
    { shape: 'apple', every: 7, size: [.85, 1.2], solid: .35, p: f => soft(f) && low(f) && f.path > 3 ? .55 : 0 },   // kept only in the orchard (tweak)
    { shape: 'pine', every: 9, size: [.8, 1.3], solid: .35, p: f => high(f) && f.path > 3 ? .3 : 0 },   // pines on the shelf and the ridge
    { shape: 'birch', every: 14, size: [.85, 1.25], solid: .3, p: f => soft(f) && f.path > 3 && (low(f) || high(f)) ? .15 : 0 },
    { shape: 'bush', every: 6, size: [.8, 1.2], solid: .5, p: f => !soft(f) ? 0 : f.path > 1.5 && f.path < 4 ? .3 : f.cliff < 2 ? .12 : 0 },
    { shape: 'flowers', every: 2.2, size: [.8, 1.3], p: f => !soft(f) ? 0 : f.h >= 12 && f.h < 21 ? .35 : .25 },
    { shape: 'tuft', every: 1.7, size: [.8, 1.4], p: f => soft(f) ? .4 : f.k === KIND.yard ? .06 : 0 },
    { shape: 'tallgrass', every: 1.2, size: [.8, 1.3], p: f => f.k === KIND.ledge && f.h === 16 ? .75 : soft(f) && f.water < 4 ? .3 : 0 },
    { shape: 'turnips', every: 2.6, size: [.9, 1.1], p: f => f.k === KIND.yard && f.h === 12 ? .8 : 0 },             // the real turnip beds
    { shape: 'willow', every: 16, size: [.8, 1.1], solid: .5, p: f => soft(f) && f.water < 5 && f.path > 3 && low(f) ? .35 : 0 },   // by the creek and the duck pond
    { shape: 'cattails', every: 1.8, size: [.8, 1.2], p: f => soft(f) && f.water < 1.8 ? .4 : 0 },
    { shape: 'fern', every: 3, size: [.7, 1.2], p: f => !soft(f) ? 0 : f.water < 3 ? .3 : f.cliff < 1.5 ? .15 : 0 },
    { shape: 'boulder', every: 12, size: [.7, 1.3], solid: .8, p: f => f.rim ? 0 : f.cliff < 2 ? .2 : .01 },
    { shape: 'rock', every: 6, size: [.7, 1.4], p: f => f.rim ? .02 : f.cliff < 3 ? .12 : .02 }
  ];
  const inYard = sp => sp.x > YARD.x0 - 1 && sp.x < YARD.x1 + 1 && sp.z > YARD.z0 - 1 && sp.z < YARD.z1 + 1;
  const tweak = sp => {
    if ((sp.shape === 'willow' || sp.shape === 'cattails') && sp.z < 34) return null;                // not on the gorge's lip
    if (sp.x > 42 && sp.x < 73 && sp.z > 193 && (sp.solid || (sp.x > 57.5 && sp.x < 62.5 && sp.z > 203.5 && sp.z < 208.5))) return null;   // the lookout stays bare
    if (Math.hypot(sp.x - NOOK[4], sp.z - NOOK[5]) < 4 || Math.hypot(sp.x - 124, sp.z - 181) < 4.5 || (sp.solid && ISLES.some(([x, z, r]) => Math.hypot(sp.x - x, sp.z - z) < r + 1))) return null;
    if (inYard(sp) && sp.solid) return null;                                                         // keep the garden open
    const orchard = sp.x > 122 && sp.z > 84 && sp.z < 142;
    if (sp.shape === 'apple' && !orchard) return null;                                               // apples only in the orchard
    if (sp.shape === 'oak' && orchard) return null;
    return sp;
  };
  const LILIES = []; for (let k = 0; k < 60 && LILIES.length < 16; k++) { const a = k * 2.4, r = .25 + (k * .618 % 1) * .7, x = POND.x + Math.cos(a) * POND.rx * r, z = POND.z + Math.sin(a) * POND.rz * r;
    if (LAND.isWater(L, Math.floor(x), Math.floor(z))) LILIES.push({ shape: 'lilypad', x, y: POND.y + .02, z, rot: a, s: 1.4 + (k * .37 % 1) * 1.2 }); }   // the duck pond's lily pads
  const PALMS = [[156, 139, 'model:makeCoconutPalm'], [161, 153, 'model:makeYoungPalm']].map(([x, z, shape]) => ({ shape, x, y: G[I(x, z)], z, rot: x, s: 1, solid: .45 }));   // the first two palms (the real Palms group), by the east road
  // the garden's own plants: an apple tree, and flowers under the wall and by the door; and a few round the well and out toward the nook
  const GARDEN = [['apple', 32.6, 209.6, 1.05, .35], ['bush', 12, 184, 1], ['bush', 28.6, 188.6, .9], ['bush', 34.6, 191.6, .9], ['bush', 34.4, 201.6, 1.05], ['bush', 10.8, 209, 1.1], ['bush', 120.8, 175, 1], ['bush', 127.8, 170.4, .85], ['bush', 143, 179.4, 1.1], ...[[121.4, 170.4], [122.6, 169.6], [126, 174.4], [127.2, 173.4], [120.4, 172.6], [139.6, 187], [142.4, 187.2], [140.2, 190], [143, 189.6]].map(([x, z], k) => ['flowers', x, z, 1.3 + (k % 3) * .25]), ...[[27, 186], [27.8, 190.5], [16, 195.6], [15.2, 196.4], [26, 195.6], [35, 193], [35.2, 200.2], [33.4, 202.4], [30, 209.6], [27.5, 210], [12, 207.4], [10, 196], [10.2, 192], [33, 183], [36, 188]].map(([x, z], k) => ['flowers', x, z, 1.2 + (k % 3) * .2])]
    .map(([shape, x, z, s, solid]) => ({ shape, x, y: G[I(Math.floor(x), Math.floor(z))], z, rot: x * 1.7 + z, s, solid }));
  /* ---------------- who and what is here (populate) ----------------
     Coins lead up the spiral and reward every high place; chests on the balcony, the spring shelf and the ridge's
     far end, and one hidden behind the garden wall. Where the scarecrows point, the X shows once all three brass pins
     are planted (the Map Fragment). Thornbugs (the home level's only foe, gentle) in the turnip patch, the long grass,
     the orchard, the north meadow, the shelf and by the well. Aunt Vellum keeps the windmill and hands over the
     spyglass; Bramble is locked out at the raised drawbridge. Their lines: claude/pip-populate-brief.md, Level 2. */
  const line = (a, b, n) => Array.from({ length: n }, (_, k) => [a[0] + (b[0] - a[0]) * (k + .5) / n, a[1] + (b[1] - a[1]) * (k + .5) / n]);
  const around = (x, z, r, n, y) => Array.from({ length: n }, (_, k) => [x + Math.cos(k / n * 6.283) * r, z + Math.sin(k / n * 6.283) * r, y]);
  // more coins along the walking paths (the guide's coin count): one every few metres, never on top of a coin already
  // placed, in water or in a dead end
  function pathCoins(paths, every, gap, have, n) {
    const out = [], near = (x, z) => have.concat(out).some(c => Math.hypot(c[0] - x, c[1] - z) < gap);
    for (const p of paths) for (let i = 0; i < p.length - 1; i++) { const [ax, az] = p[i], [bx, bz] = p[i + 1], d = Math.hypot(bx - ax, bz - az);
      for (let t = every / 2; t < d; t += every) { const x = ax + (bx - ax) * t / d, z = az + (bz - az) * t / d;
        if (x < 1 || z < 1 || x > W - 1 || z > D - 1 || LAND.isWater(L, Math.floor(x), Math.floor(z)) || LAND.trapAt(L, x, z) || near(x, z)) continue; out.push([x, z]); } }
    return out.filter((_, k) => k % Math.max(1, Math.round(out.length / n)) === 0).slice(0, n);
  }
  const COINS = [
    ...line([40, 196.5], [60, 186], 4), ...line([71, 176], [71, 164], 3),                  // garden path, south bridge
    ...ring(S1, 110, 160, 16), ...ring(S2, 200, 250, 16), ...ring(S3, 290, 340, 16),      // the spiral, a few on each terrace
    ...around(MILL.x, MILL.z, 7, 8, MILL.y + MILL.deck),                                    // the balcony
    [88, 107.6, MILL.y + 21], [90, 107.6, MILL.y + 21.3], [92, 107.6, MILL.y + 21],           // over the top of the sail ride
    ...around(147, 110, 4, 6), ...BOULDERS.map(([x, z, h]) => [x + 1.5, z + 1.5, h]),      // orchard rock and its boulder steps
    ...line([HIGH.x0 + 2, (HIGH.z0 + HIGH.z1) / 2], [HIGH.x1 - 2, (HIGH.z0 + HIGH.z1) / 2], 4).map(([x, z]) => [x, z, HIGH.top]),   // the high plank bridge
    ...around(SPRING.x, SPRING.z + 1, 11, 6), ...line([132, 48], [156, 48], 5), ...line([104, 76.5], [124, 76.5], 3),   // spring shelf, ridge, saddle
    ...line([76, 40], [92, 40], 3), [25, 103], [35, 103], [121, 168], [127, 168]           // north meadow, west bridge, the well
  ];  COINS.push(...pathCoins(PATHS, 3.2, 4, COINS, 34));
  COINS.push(...around(58.5, 74, 2, 8), ...LOOKOUT.slice(0, 6).map(([x, z, w, h]) => [x + w / 2, z + w / 2, h]));   // in the pen, up the lookout
  COINS.push(...around(84, 4, 3, 6));                                                      // over the drawbridge: a ring for crossing

  const SIGNS = [
    { x: 106, z: 130, text: 'Where all three point, dig with your blade.' },
    { x: 44, z: 107, text: 'West: Mirrormere, over the creek. Up the hill: the windmill.' },
    { x: 150, z: 141, text: 'East: Conch Cove, where the grass turns to sand.' },
    { x: 78, z: 33, text: 'The drawbridge to Bramblewick. Raised until someone sounds the Conch Horn.' },
    { x: 87.5, z: 4.5, text: 'Bramblewick. The gate stays shut till Bramble\'s home to open it.' }
  ];
  const HIDDEN = { x: 6.5, z: 172.5 };                                     // the hidden chest, tucked behind the garden wall's far corner
  const BRIDGE = { x: 84.5, y: 9.1, z0: 9, z1: 26, x0: 82, x1: 87 };       // the lowered decks' floor
  const POST = { x: 73, z: 31 };                                           // the conch post where the Conch Horn is blown
  /* ---------------- the folk (populate brief, Level 2; shared/journey.js picks their lines by flag) ---------------- */
  const VELLUM = { id: 'vellum', name: 'Aunt Vellum', make: 'makeAuntVellum', x: 95, z: 105, face: Math.PI,
    lines: ["Hoo! There you are, Pip. Your teacher's Great Atlas came back blotted with ink, every sheet but this one.",
            "Your teacher left this spyglass with me. Plant it on the three brass pins and look out from each.",
            "A map is only true once you've stood on it. Off you go!"],
    gives: 'spyglass',
    when: [{ if: 'rise.bridgeDown', lines: ["Bramblewick's open again! Your teacher always took the north road out of town."] },
           { if: 'item.conch_horn', lines: ["Hoo! The bridge horn! Bramble's been fretting for days. Off to the drawbridge."] },
           { if: 'pins.rise>=3', lines: ["The whole hill, inked true! Your teacher would be proud.",
              "East is the cove and west is the mere. North is the bridge, if anyone finds that horn."] },
           { if: 'item.spyglass', lines: ["Step on the worn patch when a sail comes round. It lifts you to the balcony.",
              "The old sheet draws our creek straight as a ruler. It never was."] }] };
  const BRAMBLE = { id: 'bramble', name: 'Bramble', make: 'makeBramble', x: 79.5, z: 32.5, face: Math.PI,   // at the raised drawbridge, locked out
    lines: ["Morning, young fox! Bramble's the name, and this pack is my shop.",
            "The bridge went up while I was out on my rounds. Locked out of my own town!",
            "Only the bridge horn lowers it, and that's lost in the cove somewhere. I'll go and look myself!"],
    when: [{ if: 'rise.bridgeDown', lines: ["You did it! I'll catch my breath before the walk home.", "The pack's still open, if you've coins to spare."] },
           { if: 'item.conch_horn', lines: ["That's the bridge horn! Blow it right here and down she comes."] }] };
  const POP = {
    coins: COINS,
    chests: [{ x: 82.6, z: 96, y: MILL.y + MILL.deck, rot: 90 }, { x: 14, z: 38 }, { x: 155, z: 44, rot: 180 }, { x: HIDDEN.x, z: HIDDEN.z, rot: 90, hidden: true },
      { x: 141.5, z: 71.5, rot: -45 }, { x: 163.8, z: 185.5, rot: -90 }],
    foes: [
      { k: 'thornbug', x: 128, z: 96, patrol: [125, 91, 6, 10] },           // the turnip patch
      { k: 'thornbug', x: 90, z: 123, patrol: [86, 121, 8, 4] },            // asleep in the long grass
      { k: 'thornbug', x: 129, z: 129, patrol: [124, 124, 10, 10] },        // the orchard
      { k: 'thornbug', x: 145, z: 137, patrol: [140, 134, 10, 6] },
      { k: 'thornbug', x: 78, z: 36, patrol: [70, 32, 16, 8] },             // the north meadow, by the drawbridge
      { k: 'thornbug', x: 16, z: 61, patrol: [10, 56, 12, 10] },            // the spring shelf
      { k: 'thornbug', x: 139, z: 177, patrol: [134, 173, 12, 8] }         // by the well
    ],
    signs: SIGNS,
    bounces: [{ x: 90, z: 122, s: 1.8 }],
    torches: [[86.6, 105.3], [24.4, 194.4], [42.5, 101], [140, 143]],
    fences: [[41, 193.3, 58, 184.6], [43, 199.6, 61, 190.2], [77, 2.2, 81, 2.2], [81, 2.2, 85, 2.2]],      // the last two: the shut Bramblewick gate
    // the real props (Homestead group, survey kit, Cove reuse): k = the maker. still = merged into one draw.
    props: [
      { k: 'makeMapCottage', x: COTTAGE.x, z: COTTAGE.z, y: G[I(COTTAGE.x, COTTAGE.z)], name: 'cottage' },
      { k: 'makeLaundryLine', x: 12, z: 202, rot: 90 },
      ...SCARECROWS.map(([x, z]) => ({ k: 'makeScarecrow', x, z, rot: 0, setup: m => { m.updateMatrixWorld(true); m.userData.pointAt(DIG.x, DIG.z); } })),
      { k: 'makeStoneWell', x: WELL.x, z: WELL.z, y: G[I(WELL.x, WELL.z)], still: true },
      { k: 'makeHaystack', x: 101, z: 89, rot: 20, solid: 1.4, still: true }, { k: 'makeHaystack', x: 79, z: 104, rot: 70, solid: 1.4, still: true },
      { k: 'makeHaystack', x: 60, z: 41, rot: 10, solid: 1.4, still: true }, { k: 'makeHaystack', x: 64.5, z: 45, rot: 50, s: .85, solid: 1.2, still: true },
      { k: 'makeWheelbarrow', x: 30, z: 184, rot: 35, still: true },
      { k: 'makeHaystack', x: 146.6, z: 181.6, rot: 40, s: .9, solid: 1.25, still: true }, { k: 'makeWheelbarrow', x: 129.4, z: 174.6, rot: -30, still: true },
    ],
  };
  let pop = null;
  const built = {};
  /* ---------------- the sail ride: the windmill's four boards are floors ----------------
     Each board stays level as its sail turns (the model counter-rotates it). Every frame its top is found in the
     world; Pip standing on one goes with it (up with the ground under him, sideways carried along). */
  const BOARDS = [], _v = new THREE.Vector3(); let curW = null;
  function boardTops() { const wm = built.windmill; if (!wm) return; wm.updateMatrixWorld(true);
    wm.userData.boards.forEach((b, k) => { const p = b.part.localToWorld(_v.set(b.x, b.y, b.z)), o = BOARDS[k] || (BOARDS[k] = {}); o.px = o.x; o.pz = o.z; o.x = p.x; o.z = p.z; o.top = p.y; o.hw = b.w / 2; o.hd = b.d / 2; }); }
  function boardAt(x, z) { if (!curW) return null; let best = null; for (const b of BOARDS) if (Math.abs(x - b.x) < b.hw && Math.abs(z - b.z) < b.hd && curW.py >= b.top - .62 && (!best || b.top > best.top)) best = b; return best; }   // the highest one under him
  let riding = null;
  const ride = { get state() { return riding && riding.top > MILL.y + 19.5 ? 'top' : 'down'; }, get height() { return riding ? riding.top - MILL.y : 0; }, get boards() { return BOARDS; } };
  function rideTick(Wd) {
    curW = Wd; boardTops(); const p = Wd.pip.position, b = boardAt(p.x, p.z);
    // on a board: standing (not jumping up) and no more than a step below or a little above its top
    riding = b && !(Wd.air && Wd.vy > .5) && Wd.py > b.top - .9 && Wd.py < b.top + .35 ? b : null;
    if (riding) { if (riding.px !== undefined) { p.x += riding.x - riding.px; p.z += riding.z - riding.pz; }
      Wd.py = p.y = riding.top; Wd.vy = 0; Wd.air = false; Wd.airJumps = 1; }                 // the board lifts him with it
    const c = pop && pop.cottage; if (c) { const d = Math.hypot(p.x - COTTAGE.x, p.z - COTTAGE.z - 5.5); if (d < 4.5 && !c.userData._open) { c.userData._open = true; c.userData.play('open'); } else if (d > 7 && c.userData._open) { c.userData._open = false; c.userData.play('close'); } }
  }
  const TYPE = { name: 'Windmill Rise', fog: 0xbfe2ee, sky: 0x9fd8f5, tint: 0xffffff, base: 'g' };
  function build(room) {
    const pm = pieces(), pl = MEADOWKIT.plants(L, PLANT_RULES, ROUTE, { tweak: CAST.tweak(L, tweak), extra: [...PALMS, ...GARDEN] }); built.plants = pl;
    built.lilies = MEADOWKIT.plants(L, [], ROUTE, { extra: LILIES }).meshes;                        // on their own: there are none on bare paper, they come with the water (shared/draw.js)
    const F = built.forest = MEADOWKIT.forest(L, { keep: [[34, 236, 40], [180, 145, 17], [-12, 103, 17]] });     // a clearing where the postcard view stands
    const wm = built.windmill = MODELS.makeWindmill(); wm.position.set(MILL.x, MILL.y, MILL.z);   // the real windmill (22 m, its own balcony and rideable boards)
    // the shared finds (shared/finds.js): the three brass pins, the X, the teacher's clue, the drawbridge and its horn
    const FD = FINDS.start(L);
    PINS.forEach(([x, z], n) => FD.pin('rise', n + 1, x, z, { y: WALK[I(Math.floor(x), Math.floor(z))] }));
    FD.dig('rise', DIG.x, DIG.z);
    FD.clue('rise', 'makeRolledMap', MILL.x, MILL.z - 7, { y: MILL.y + MILL.deck, rot: 0, toast: 'Your teacher\'s last plan, in teal ink: north, to finish the last sheet.' });
    const down = () => J.has('rise.bridgeDown');
    const decks = [FD.model('makeDrawbridge', BRIDGE.x, PIERS.s - 2.85, { y: BRIDGE.y, rot: 180, s: 1.5, always: true }), FD.model('makeDrawbridge', BRIDGE.x, PIERS.n + 2.85, { y: BRIDGE.y, rot: 0, s: 1.5, always: true })];
    const lay = () => { LAND.deck(L, BRIDGE.x0, BRIDGE.z0, BRIDGE.x1, BRIDGE.z1, BRIDGE.y); LAND.traps(L, { start: START }); };   // the decks are a floor across the gorge; the far bank is no trap now
    if (down()) { for (const d of decks) d.userData.setDeck(1); lay(); } else for (const d of decks) { d.userData.setDeck(0); d.userData.noView = true; }   // (noView: the camera does not mind them, as they will come down)
    const post = FD.model('makeConchPost', POST.x, POST.z, { rot: 0 });
    FD.hit(POST.x + 1.15, post.position.y, POST.z, 1.9, ({ say }) => {
      post.userData.play?.('blow');
      if (down()) { say('Hooo! The horn echoes over the open bridge.'); return; }
      if (!J.has('item.conch_horn')) { say("The post's old conch only wheezes. The bridge horn would sound here."); return; }
      J.set('rise.bridgeDown'); for (const d of decks) d.userData.play('lower'); setTimeout(lay, 2500);
      say('The drawbridge comes down! The road to Bramblewick is open.'); }, 'Blow', 'horn');
    built.finds = FD; built.decks = decks;
    FD.boulder(PEN.x0 + 4, PEN.z1 - .4, { s: 1.7, rot: 20 }); FD.boulder(NOOK[4], NOOK[5], { s: 2.1, rot: 90 }); FD.model('makeSparkleRing', 158.8, NOOK[5]);       // cracked: three swings, or something hotter
    const top = MEADOWKIT.prize(FD, L, PRIZE); built.prize = top;
    const folk = [VELLUM, BRAMBLE].map(n => FOLK.npc(L, n.make, n.x, n.z, n)).filter(Boolean);
    const NEW = CAST.finish(L, FD), FR = FD.room();
    const R = LAND.room(L, { chunk: 75, bed: 'amb_hilltop',   // sound: the hilltop wind; the windmill's sails creak; the cottage chimney crackles
      sounds: [{ k: 'spot_windmill', x: MILL.x, y: MILL.y + 12, z: MILL.z, ref: 7, max: 50 }, { k: 'spot_chimney', x: COTTAGE.x, y: 6, z: COTTAGE.z, ref: 2.5, max: 16 }],
      groundAt: (x, z) => onWall(Math.floor(x), Math.floor(z)) ? 'stone' : null,
      solids: [...pl.solids, top.solid], journey: 'rise', id: 'windmill-rise', name: 'Windmill Rise', type: TYPE, start: room.start || START,
      exits: [{ side: 'w', at: 100, w: 6 }, { side: 'e', at: 142, w: 6, face: -113, pitch: .2 }, { side: 'n', at: 81, w: 6 }], npcs: [...folk, ...NEW.npcs],
      items: FR.items, chests: FR.chests, cracks: FR.cracks, signs: FR.signs, hits: FR.hits, zones: FR.zones, cull: FR.cull,
      add: [pm, wm, F.mesh, ...pl.meshes, ...built.lilies, ...FR.add, ...NEW.add], grounds: [pm] });
    built.hoist = MEADOWKIT.hoist(lift, LIFT.high + 4.4); built.hoist.set();
    pop = MEADOWKIT.populate(R, POP, (x, z) => LAND.surf(L, x, z));
    R.surfAt = (x, z) => { const b = boardAt(x, z); return b ? b.top : LAND.surf(L, x, z); };      // the boards are ground wherever they are
    return R;
  }
  LAND.register('windmill-rise', build);
  return {
    id: 'windmill-rise', name: 'Windmill Rise', subtitle: 'Level 2 · filled',
    room: () => ({ level: 'windmill-rise', format: 'pip-room', version: 1, id: 'windmill-rise', name: 'Windmill Rise', type: 'clover_meadow', size: [W, D], start: { ...START } }),
    update: (dt, Wd) => { LAND.update(L, dt, Wd); if (Wd) { const q = Wd.pip.position; built.hoist?.set(Math.hypot(q.x - LIFT.x0, q.z - LIFT.z0) < 70); built.prize?.far(Math.hypot(q.x - PRIZE.x, q.z - PRIZE.z) > 80); } const t = LAND.TIME.value; PLANTS.update(t); MEADOWKIT.sway(t, dt); MEADOWKIT.tick(pop, Wd, t, dt); FINDS.update(t, dt);
      if (built.windmill) built.windmill.userData.anim(built.windmill, t, false, dt); if (Wd) rideTick(Wd); for (const m of built.lilies || []) m.visible = !DRAW.blank('windmill-rise'); if (built.forest && !built.forest.baked) MEADOWKIT.bake(built.forest); },
    ride,
    get built() { return built; },
    get pop() { return pop; }, POP,
    get plants() { return built.plants; },
    cast: ['hare', 'fox', 'ruin_tower', 'ruin_breach'],
    textures: ['finds', 'builds', 'flora', 'mere', 'homestead', 'survey'],   // groups the kits make here (chests, signs, trees, plants, foes, finds); levels/build.py finds the rest from the names above
    VIEWS: { postcard: { pos: [34, 30, 236], look: [92, 26, 92], fov: 42, hazeNear: 150, hazeFar: 800 }, windmill: { pos: [118, 34, 134], look: [90, 33, 100], fov: 50, hazeNear: 150, hazeFar: 800 },  scarecrows: { pos: [128, 24, 150], look: [110, 10, 126], fov: 50, hazeNear: 150, hazeFar: 800 }, bridge: { pos: [104, 22, 42], look: [84, 9, 16], fov: 50, hazeNear: 150, hazeFar: 800 }, top: { pos: [84, 400, 110], look: [84, 0, 110], fov: 40, up: [0, 0, -1], hazeNear: 600, hazeFar: 1200 } },
    L, W, D, G, WALK, WET, KD, KIND, TRAP: L.TRAP, BACK: L.BACK, ROUTE, START, PINS, MILL, LIFT, lift,
    surfCell: (x, z) => LAND.surf(L, x, z), isWater: (x, z) => LAND.isWater(L, x, z), trapAt: (x, z) => LAND.trapAt(L, x, z), trapPatches: () => LAND.trapPatches(L)
  };
})();
