/* ======================= levels/windmill-rise/level.js =======================
   Windmill Rise, LEVEL 2 (the plan's "Level 1. Windmill Rise"): home, a meadow hill, morning.
   168 x 220 m = 36,960 m², three times Conch Cove (Level 0, 96 x 128 m). Grey-box, Dec 1 2026.

   Pip starts in his cottage garden at the front left. The meadow rises gently away from him to the north.
   In the middle, the round hill climbs in four terraces (12, 16, 20, 24 m) with the windmill on top. The
   path spirals once round it: a ramp up on the south face, round to the west, up, round to the north, up,
   round to the east, up into the windmill yard. The sail (a lift, for now) carries Pip to the cap balcony.
   The creek runs from a spring shelf in the north-west, past the cottage, to the duck pond.
   New room to explore (the plan's sketch was for a small room):
   - the spring shelf (18 m) in the north-west, with the creek's pond, up one ramp
   - the north-east ridge (20 m), joined to the hill's third terrace by a land saddle; a long ramp down the
     far side to the north meadow and the drawbridge (an upper loop)
   - the orchard rock (16 m): boulder steps up its south side, a high plank bridge across to the second terrace
   - the orchard, the well, the duck pond, the palms by the east road
   Roads out: west (to Mirrormere, over the west plank bridge), east (to Conch Cove), north over the gorge
   (the drawbridge, raised: needs the Conch Horn). The gorge is 18 to 22 m wide, wider than Pip's best jump
   (15.5 m), so the far bank is cut off on purpose until the bridge comes down. */
const LEVEL = (() => {
  const { KIND, clamp, inPoly, lineDist, wob, h1 } = LAND;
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
  const GORGE = { z0: 8, z1: 28 }, BANK = { x0: 56, x1: 112, h: 14 };       // the far bank, cut off until the drawbridge
  const PIERS = { x0: 79, x1: 89, s: 25.5, n: 9.5 };                         // drawbridge piers: the gap between is 16 m
  const CREEK = [[26, 72], [28, 92], [32, 112], [40, 132], [52, 150], [66, 166], [84, 180], [100, 192], [112, 198]];
  const STREAM = [[24, 52], [25, 64], [26, 74]];                             // from the shelf pond to the shelf edge
  const SPRING = { x: 24, z: 46, rx: 9, rz: 7, y: 17 }, POND = { x: 118, z: 199, rx: 14, rz: 8, y: .5 };
  const YARD = { x0: 8, x1: 38, z0: 180, z1: 212, gate: [194, 199] };        // Pip's garden, walled, the gate on the east
  const COTTAGE = { x: 22, z: 190 };
  const MILL = { x: 90, z: 96, y: 24, r: 8, base: 6, deck: 12 };          // the windmill's stone base and gallery, on the top terrace
  const LIFT = { x0: 89, x1: 91, z0: 104, z1: 106, low: 24, high: 36, speed: 2.4 };   // the sail ride, a lift for now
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
    [[90.5, 156], [122, 148], [168, 145.5]], [[84, 28], [84, 34], [96, 38.5]], [[40, 196.5], [30, 170], [20, 140], [15, 112], [14, 103]],
    ring(S1, 95, 175, 6), ring(S2, 185, 265, 6), ring(S3, 275, 355, 6)];
  // the way Pip walks from his garden to the windmill balcony (also the walk-time test)
  const ROUTE = [[31, 203], [36, 197], [40, 196.5], [60, 186], [71, 178], [71, 161], [90.5, 156], [90.5, 134],
    ...ring(S1, 100, 170), [49, 101], [49, 96.5], [63, 96.5], ...ring(S2, 190, 260), [90.5, 67.5], [90.5, 79],
    ...ring(S3, 280, 350), [111.5, 96.5], [100.5, 96.5], [100, 104], [96, 106.5], [90, 105], 'lift', [90, 102.5]];
  const PINS = [[8.5, 180.5], [150, 108], [99, 90]];                         // garden wall, orchard rock, windmill yard
  const START = { x: 31, z: 203, face: 30 };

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
    if (lvl >= 0) { G[i] = lvl; WET[i] = 1; KD[i] = KIND.grass; }
  });
  LAND.paths(L, PATHS);
  LAND.ramps(L, RAMPS);

  /* ---------------- where Pip can stand ---------------- */
  LAND.walk(L);
  const deckTop = (cx, cz) => MEADOW(cx, cz) + .2;
  LAND.deck(L, SBRIDGE.x0, SBRIDGE.z0, SBRIDGE.x1, SBRIDGE.z1, deckTop);
  LAND.deck(L, WBRIDGE.x0, WBRIDGE.z0, WBRIDGE.x1, WBRIDGE.z1, deckTop);
  LAND.deck(L, HIGH.x0, HIGH.z0, HIGH.x1, HIGH.z1, HIGH.top);
  const dx = cx => Math.abs(cx - MILL.x), dz = cz => Math.abs(cz - MILL.z);
  LAND.deck(L, MILL.x - MILL.r, MILL.z - MILL.r, MILL.x + MILL.r, MILL.z + MILL.r, MILL.y + MILL.deck);   // the gallery (from the yard, the stone base is a wall)
  LAND.block(L, (cx, cz) => dx(cx) < 6 && dz(cz) < 6);                                      // the windmill's body
  LAND.block(L, (cx, cz) => Math.abs(cx - COTTAGE.x) < 3.5 && Math.abs(cz - COTTAGE.z) < 3.5);
  LAND.block(L, (cx, cz) => Math.abs(cx - WELL.x) < 1 && Math.abs(cz - WELL.z) < 1);
  const penWall = (cx, cz) => inR(cx, cz, { x0: PEN.x0 - .1, x1: PEN.x1 + .1, z0: PEN.z0 - .1, z1: PEN.z1 + .1 }) && !inR(cx, cz, { x0: PEN.x0 + 1, x1: PEN.x1 - 1, z0: PEN.z0 + 1, z1: PEN.z1 - 1 });
  const penGap = (cx, cz) => cz > PEN.z1 - 1 && cx > PEN.x0 + 3 && cx < PEN.x0 + 5;          // the cracked bit of wall (a gap for now)
  LAND.block(L, (cx, cz) => penWall(cx, cz) && !penGap(cx, cz));
  const lift = LAND.lift(L, LIFT);
  LAND.traps(L, { start: START });

  /* ---------------- the grey boxes ---------------- */
  function pieces() {
    const P = [], C = [], K = MEADOWKIT, walkAt = (x, z) => WALK[I(Math.floor(x), Math.floor(z))], gAt = (x, z) => G[I(clamp(Math.floor(x), 0, W - 1), clamp(Math.floor(z), 0, D - 1))];
    K.windmill(P, C, MILL);
    K.cottage(P, C, COTTAGE.x, gAt(COTTAGE.x, COTTAGE.z), COTTAGE.z);
    K.laundry(P, C, 12, gAt(12, 200), 197, 207);
    K.plankBridge(P, C, SBRIDGE, deckTop); K.plankBridge(P, C, WBRIDGE, deckTop);
    K.highBridge(P, C, HIGH, gAt);
    // the drawbridge: two leaves standing up on their piers, 8 m each, meeting over the middle of the gorge when lowered
    K.drawLeaf(P, C, 81, 87, PIERS.s, MEADOW(84, 30), 8, 1); K.drawLeaf(P, C, 81, 87, PIERS.n, BANK.h, 8, -1);
    for (const [x, z, a] of SCARECROWS) K.scarecrow(P, C, x, gAt(x, z), z, a);
    K.well(P, C, WELL.x, gAt(WELL.x, WELL.z), WELL.z);
    for (let x = PEN.x0; x < PEN.x1; x++) for (let z = PEN.z0; z < PEN.z1; z++) { const cx = x + .5, cz = z + .5; if (penWall(cx, cz)) K.wall(P, C, x, gAt(cx, cz), z, x + 1, z + 1, 1.3, penGap(cx, cz)); }
    for (const [x, z] of PINS) K.pin(P, C, x, walkAt(x, z), z);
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
    { shape: 'turnip', every: 1.4, size: [.8, 1.2], p: f => f.k === KIND.yard && f.h === 12 ? .55 : 0 },
    { shape: 'fern', every: 3, size: [.7, 1.2], p: f => !soft(f) ? 0 : f.water < 3 ? .3 : f.cliff < 1.5 ? .15 : 0 },
    { shape: 'boulder', every: 12, size: [.7, 1.3], solid: .8, p: f => f.rim ? 0 : f.cliff < 2 ? .2 : .01 },
    { shape: 'rock', every: 6, size: [.7, 1.4], p: f => f.rim ? .02 : f.cliff < 3 ? .12 : .02 }
  ];
  const inYard = sp => sp.x > YARD.x0 - 1 && sp.x < YARD.x1 + 1 && sp.z > YARD.z0 - 1 && sp.z < YARD.z1 + 1;
  const tweak = sp => {
    if (inYard(sp) && sp.solid) return null;                                                         // keep the garden open
    const orchard = sp.x > 122 && sp.z > 84 && sp.z < 142;
    if (sp.shape === 'apple' && !orchard) return null;                                               // apples only in the orchard
    if (sp.shape === 'oak' && orchard) return null;
    return sp;
  };
  const PALMS = [[156, 139, 'palm'], [161, 153, 'palmYoung']].map(([x, z, shape]) => ({ shape, x, y: G[I(x, z)], z, rot: x, s: 1, solid: .45 }));   // the first two palms, by the east road
  /* ---------------- who and what is here (populate) ----------------
     Coins lead up the spiral and reward every high place; chests on the balcony, the spring shelf and the ridge's
     far end, and one hidden where the scarecrows point. Thornbugs (the home level's only foe, gentle) in the turnip
     patch, the long grass, the orchard, the north meadow, the shelf and by the well. Aunt Vellum keeps the mill;
     Bramble passes through on the east road. Lines are placeholders until the story is written. */
  const line = (a, b, n) => Array.from({ length: n }, (_, k) => [a[0] + (b[0] - a[0]) * (k + .5) / n, a[1] + (b[1] - a[1]) * (k + .5) / n]);
  const around = (x, z, r, n, y) => Array.from({ length: n }, (_, k) => [x + Math.cos(k / n * 6.283) * r, z + Math.sin(k / n * 6.283) * r, y]);
  const COINS = [
    ...line([40, 196.5], [60, 186], 4), ...line([71, 176], [71, 164], 3),                  // garden path, south bridge
    ...ring(S1, 110, 160, 16), ...ring(S2, 200, 250, 16), ...ring(S3, 290, 340, 16),      // the spiral, a few on each terrace
    ...around(MILL.x, MILL.z, 7.2, 8, MILL.y + MILL.deck),                                  // the gallery
    ...around(147, 110, 4, 6), ...BOULDERS.map(([x, z, h]) => [x + 1.5, z + 1.5, h]),      // orchard rock and its boulder steps
    ...line([HIGH.x0 + 2, (HIGH.z0 + HIGH.z1) / 2], [HIGH.x1 - 2, (HIGH.z0 + HIGH.z1) / 2], 4).map(([x, z]) => [x, z, HIGH.top]),   // the high plank bridge
    ...around(SPRING.x, SPRING.z + 1, 11, 6), ...line([132, 48], [156, 48], 5), ...line([104, 76.5], [124, 76.5], 3),   // spring shelf, ridge, saddle
    ...line([76, 40], [92, 40], 3), [25, 103], [35, 103], [121, 168], [127, 168]           // north meadow, west bridge, the well
  ];
  const SIGNS = [
    { x: 106, z: 130, text: 'Where all three point, dig with your blade.' },
    { x: 44, z: 107, text: 'West: Mirrormere, over the creek. Up the hill: the windmill.' },
    { x: 150, z: 141, text: 'East: Conch Cove, where the grass turns to sand.' },
    { x: 78, z: 33, text: 'The drawbridge to Bramblewick. Raised until someone sounds the Conch Horn.' }
  ];
  const POP = {
    coins: COINS,
    chests: [{ x: 82.6, z: 96, y: MILL.y + MILL.deck, rot: 90 }, { x: 14, z: 38 }, { x: 155, z: 44, rot: 180 }, { x: DIG.x, z: DIG.z, hidden: true }],
    foes: [
      { k: 'thornbug', x: 128, z: 96, patrol: [125, 91, 6, 10] },           // the turnip patch
      { k: 'thornbug', x: 90, z: 123, patrol: [86, 121, 8, 4] },            // asleep in the long grass
      { k: 'thornbug', x: 129, z: 129, patrol: [124, 124, 10, 10] },        // the orchard
      { k: 'thornbug', x: 145, z: 137, patrol: [140, 134, 10, 6] },
      { k: 'thornbug', x: 78, z: 36, patrol: [70, 32, 16, 8] },             // the north meadow, by the drawbridge
      { k: 'thornbug', x: 16, z: 61, patrol: [10, 56, 12, 10] },            // the spring shelf
      { k: 'thornbug', x: 136, z: 181, patrol: [130, 176, 12, 10] }         // by the well
    ],
    signs: SIGNS,
    bounces: [{ x: 90, z: 122, s: 1.8 }],
    torches: [[86.6, 105.3], [24.4, 194.4], [42.5, 101], [140, 143]],
    fences: [[41, 193.3, 58, 184.6], [43, 199.6, 61, 190.2]],
    npcs: [
      { name: 'Aunt Vellum', look: 'owl', x: 95, z: 105, face: 180, lines: [
        'Hoo! There you are, Pip. Your teacher\'s Great Atlas came back blotted with ink, every sheet but this one.',
        'A map is only true once you\'ve stood on it. Find the three brass pins and look out from each.',
        'Step on the worn patch when a sail comes round. It will lift you to the balcony.' ] },
      { name: 'Bramble', look: 'badger', x: 140, z: 149, face: 270, lines: [
        'Evening, young fox! Bramble\'s the name, and this pack is my shop.',
        'I\'d sell you a heart, but my stall\'s in Bramblewick, past the bridge nobody can lower.' ] }
    ]
  };
  let pop = null;
  const built = {};
  const TYPE = { name: 'Windmill Rise', fog: 0xbfe2ee, sky: 0x9fd8f5, tint: 0xffffff, base: 'g' };
  function build(room) {
    const pm = pieces(), pl = MEADOWKIT.plants(L, PLANT_RULES, ROUTE, { tweak, extra: PALMS }); built.plants = pl;
    const F = built.forest = MEADOWKIT.forest(L, { keep: [[34, 236, 40]] });     // a clearing where the postcard view stands
    const wm = built.windmill = MODELS.makeWindmill(); wm.scale.setScalar(4); wm.position.set(MILL.x, MILL.y + MILL.base, MILL.z);   // the real windmill, 4 times its prop size (22 m)
    const R = LAND.room(L, { solids: pl.solids, id: 'windmill-rise', name: 'Windmill Rise', type: TYPE, start: room.start || START,
      exits: [{ side: 'w', at: 100, w: 6 }, { side: 'e', at: 142, w: 6 }, { side: 'n', at: 81, w: 6 }],
      add: [pm, wm, F.mesh, ...pl.meshes], grounds: [pm] });
    pop = MEADOWKIT.populate(R, POP, (x, z) => LAND.surf(L, x, z));
    return R;
  }
  LAND.register('windmill-rise', build);
  return {
    id: 'windmill-rise', name: 'Windmill Rise', subtitle: 'Level 2 · detail',
    room: () => ({ level: 'windmill-rise', format: 'pip-room', version: 1, id: 'windmill-rise', name: 'Windmill Rise', type: 'clover_meadow', size: [W, D], start: { ...START } }),
    update: (dt, Wd) => { LAND.update(L, dt, Wd); const t = LAND.TIME.value; PLANTS.update(t); MEADOWKIT.sway(t); MEADOWKIT.tick(pop, Wd, t, dt);
      if (built.windmill) built.windmill.userData.anim(built.windmill, t, false, dt); if (built.forest && !built.forest.baked) MEADOWKIT.bake(built.forest); },
    get built() { return built; },
    get pop() { return pop; }, POP,
    get plants() { return built.plants; },
    VIEWS: { postcard: { pos: [34, 30, 236], look: [92, 26, 92], fov: 42, hazeNear: 150, hazeFar: 800 }, top: { pos: [84, 400, 110], look: [84, 0, 110], fov: 40, up: [0, 0, -1], hazeNear: 600, hazeFar: 1200 } },
    L, W, D, G, WALK, WET, KD, KIND, TRAP: L.TRAP, BACK: L.BACK, ROUTE, START, PINS, MILL, LIFT, lift,
    surfCell: (x, z) => LAND.surf(L, x, z), isWater: (x, z) => LAND.isWater(L, x, z), trapAt: (x, z) => LAND.trapAt(L, x, z), trapPatches: () => LAND.trapPatches(L)
  };
})();
