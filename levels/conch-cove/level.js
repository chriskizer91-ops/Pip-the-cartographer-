/* ======================= levels/conch-cove/level.js =======================
   Conch Cove, LEVEL 0: the first lesson, and the first thing a new player sees. 96 x 128 m, about four minutes.
   Level 1 (levels/conch-cove-1) is the same place, five times the area.

   It opens on a postcard (Christopher's concept picture, art/reference/concept/tropical_cove_concept.png): Pip on Lookout
   Bluff by the first conch, palms either side, the path winding down to the bridge, the mill, and the falls under the
   Great Arch. A trail of coins leads the whole way, and each place on it asks for one thing Pip can do (LESSONS below):
     the bluff          walk, look round, run
     the second ramp    roll down it
     the brook          jump over it (or cross on the planks, ten steps to the right)
     the sandstone step a double jump up beside the ramp, to a chest
     the terrace        one gentle Thornbug: the three-hit combo
     the bridge         a word with Bramble
     the mill ramp      dash up it; Odo at the top
     the lift           up the cliff to the rim, and along it to the arch
     the arch           blow the conch: the view rises over the whole cove
   and from the arch the rim path runs down west, home to Windmill Rise. Nothing is ever shut: Pip can walk past any of it.

   Units: 1 grid square = 1 metre. x runs west to east, z runs north to south. Heights: lagoon 0, the river
   climbing north in reaches of 2 / 6 / 10 / 14 m to the waterfall pool, terraces 4 m above each reach,
   Lookout Bluff 16 m, the rim 30 m at the back and lower toward the front, and the Great Arch standing over it at 36 m. */
const LEVEL = (() => {
  const { KIND, clamp, inPoly, segT, lineDist, lineX, wob, h1 } = LAND;
  const W = 96, D = 128, RIM = 30;
  const L = LAND.create(W, D), { G, KD, WET, FLOOR, WALK } = L;
  const I = (x, z) => z * W + x, each = fn => LAND.each(L, fn);

  /* ---------------- the plan, in metres ----------------
     The land climbs away from the start, like the concept picture: the lagoon is lowest, at the front; the
     river climbs north in four short cascades to the waterfall pool; both banks step up beside it in terraces;
     the canyon walls start low at the front and step up in broken ledges to 40 m at the back, round the
     Great Arch. Lookout Bluff stays high at the front left. */
  const COVE_FLOOR = [[8, 12], [84, 12], [84, 64], [90, 80], [92, 90], [96, 90], [96, 128], [0, 128], [0, 98], [4, 80], [6, 40]];
  const RIVER = [[48, 22], [46, 36], [50, 48], [56, 60], [58, 72], [62, 84], [66, 94]];
  const BANDS = [26, 48, 72, 90];                       // cascade lines, north to south (they wobble a little on land)
  const REACH = [14, 10, 6, 2, 0];                      // water level north of the first line, between lines, south of the last
  const riverW = z => 4.2 + clamp((z - 30) / 60, 0, 1) * 1.2;
  const POOL = { x: 48, z: 18, rx: 13, rz: 7 };
  const LAGOON = [[50, 90], [66, 88], [80, 90], [90, 94], [92, 104], [88, 118], [74, 124], [52, 124], [44, 116], [44, 96]];
  const STRAND = [[88, 94], [96, 90], [96, 124], [86, 122], [90, 110]];
  const RACE = [[63, 41], [63, 45], [56, 46], [49, 46]];                 // the mill race back to the river
  const BROOK = [[3, 81], [12, 80.4], [22, 81.2], [30, 80.6], [42, 82], [58, 80.6]], BROOK_Y = 5.4;   // a brook across the lower terrace, from a spring in the west wall to the river: the first jump
  const ARCH = { x0: 39, x1: 57, z0: 4, z1: 12, top: 36, soffit: 30.4 };  // the Great Arch: a mass of rock over the falls, standing proud of the rim
  const FALLS = { x0: 43, x1: 53, lip: 25 };                              // the notch behind the arch the water pours from
  const BRIDGE = { x0: 46, x1: 66, z0: 58, z1: 62, top: 10 }, ARCHB = { x: 56, z: 59.6, s: 2.5 };   // the stone bridge: where it spans, and his model, 2.5 times its size
  const MILL = { x0: 58, x1: 68, z0: 30, z1: 40, y: 13, eave: 20, ridge: 24 };
  const WHEEL = { x: 63, z: 41.2, r: 3.2, y: 12.2 }, MILLM = { x: 63, z: 36.2, rot: -90 };          // his watermill: the wheel south over the race, the porch west
  const LIFT = { x0: 81, x1: 84, z0: 29, z1: 32, low: 13, high: RIM, speed: 3 }, LIFTM = { x: 82.66, z: 27.36, s: 1.5 };
  const LANDING = [[84, 25], [96, 25], [96, 37], [84, 37]];              // a sheer stretch of the east wall where the lift arrives
  const BLUFF = { x1: 17, z0: 98, h: 16 };
  const RAMPS = [
    [[14.5, 106.5], [14.5, 94.8], 16, 9.2],  // down the bluff face
    [[14.5, 95], [24.5, 95], 9.2, 9.2],   // a landing
    [[24.5, 95], [24.5, 86], 9.2, 6],     // down to the lower west terrace
    [[26.5, 78], [26.5, 66], 6, 10],      // up to the bridge terrace
    [[70.5, 54], [70.5, 45], 10, 13],     // up to the mill shelf
    [[34.5, 54], [34.5, 44], 10, 14],     // up to the west bank by the pool (side trip)
    [[26, 37.5], [15, 37.5], 14, 18],     // up onto the side ledge (the sluice crank, Day 8)
    [[37.5, 96], [37.5, 85], 3, 6],       // the west beach up to the lower terrace
    [[74.5, 89], [74.5, 79], 2, 6],       // the east beach up to the lower terrace
    [[68.5, 5.6], [57.6, 5.6], RIM, ARCH.top, 4.4],   // from the rim up onto the arch
    [[38.4, 6.5], [20, 6.5], ARCH.top, 26, 4.4], [[20, 6.5], [6, 6.5], 26, 26, 4.4],   // and down the other side, toward home
    [[70.5, 87], [70.5, 91.6], 2, .6],    // Shellback's slipways: down to the water on the east beach,
    [[90.5, 116], [86.4, 116], 1, .6]     //   and on Hermit's Strand
  ];
  const PLANK = { x: 32.4, z: 80.8, floor: 6 }, JETTY = { x: 45.4, z: 107, floor: 3 };   // planks over the brook; a fishing jetty on the lagoon
  const PATHS = [[[9.6, 116], [14.5, 106.5]], [[37.5, 96], [37.5, 100]], [[24.5, 84], [26.5, 78]], [[25, 84.6], [32.4, 84.6], [32.4, 77.2], [26.5, 77.2]], [[26.5, 66], [26.5, 60], [46, 60]], [[66, 60], [70.5, 54]], [[70.5, 45], [78, 36], [82.5, 30.5]]];
  // the way Pip walks from the bluff to the top of the arch without a single jump (also the walk-time test)
  const ROUTE = [[10.5, 114], [14.5, 105], [14.5, 95], [24.5, 95], [24.5, 84.6], [32.4, 84.6], [32.4, 77.2], [26.5, 77.2], [26.5, 66], [26.5, 60], [46, 60], [66, 60], [70.5, 54], [70.5, 45],
    [78, 36], [82.5, 30.5], 'lift', [88, 30.5], [91, 10], [91, 5.6], [68, 5.6], [57, 5.6], [48, 6.5]];
  const CONCHS = [[10.6, 107.6], [63.2, 55.2], [47.2, 9.4]];              // bluff, bridge, the crown of the arch
  const PINS = [[4.4, 110.4], [55, 9]];                                  // brass survey pins: the bluff, the arch (the spyglass is still at home: nothing to plant here yet)
  const STEPS = [[76, 94], [80, 99], [83, 104], [86, 110]];             // stepping blocks toward Hermit's Strand
  const START = { x: 10.5, z: 114, face: 27, pitch: .24 };
  const HOME = { z: 6.5 };                                               // where the rim path leaves, for Windmill Rise

  /* ---------------- shape the grid ---------------- */
  const band = (cx, cz) => { let b = 0; for (let k = 0; k < BANDS.length; k++) if (cz > BANDS[k] + wob(cx, k)) b = k + 1; return b; };
  each((x, z, cx, cz, i) => {
    if (!inPoly(cx, cz, COVE_FLOOR)) return;
    FLOOR[i] = 1;
    const b = band(cx, cz), east = cx > lineX(cz, RIVER);
    let h = REACH[b] + (b === 4 ? 3 : 4), k = b === 4 ? KIND.beach : KIND.grass;
    if (east && b === 1) { h = MILL.y; k = KIND.yard; }                            // the mill shelf
    if (east && b === 0) h = 18;
    if (!east && b <= 1 && cx < 22) { h += 4; k = KIND.ledge; }                    // the upper west terraces
    if (east && b === 3 && cz > 84) { h = 2; k = KIND.beach; }                     // the east beach
    if (!east && b === 4 && cx < 27) { h = 6; k = KIND.grass; }                     // under the first stairs: part of the terrace, not a pit
    if (cx < BLUFF.x1 + wob(cz, 5) && cz > BLUFF.z0 + wob(cx, 6)) { h = BLUFF.h; k = KIND.grass; }
    if (cz > 124 && cx > 44) { h = 2; k = KIND.rock; }
    G[i] = h; KD[i] = k;
  });
  // the canyon walls, in ledges; lower toward the front; ridges behind the rim; sheer where the lift lands and round the arch
  // (the west side is low, so the wooded hills beyond it show; the rim path runs along the back)
  const rimAt = (cx, cz) => cx < 39 && cz > 9 ? (cz < 26 ? 28 : cz < 60 ? 26 : 20) : cx < 39 ? Math.min(29, Math.max(25, 22 + Math.round(cx / 3.6))) : cz < 42 ? RIM : Math.max(14, 28 - Math.floor((cz - 42) / 7) * 4);
  LAND.walls(L, { rimAt, extra: (cx, cz, h) => {
    if ((cz < 2 || cx > 94 || cx < 2) && h >= rimAt(cx, cz)) h += 4 + Math.floor(h1(Math.floor(cx / 4), Math.floor(cz / 4)) * 3) * 2;
    if (cz < ARCH.z0 && cx > ARCH.x0 - 1 && cx < ARCH.x1 + 1) h = Math.max(h, ARCH.top + (cz < 2 ? 3 : 0));    // (and the notch behind it)
    if (cx < 9 && cz > 3 && cz < 9) h = 26;                                                          // the way out, west along the rim
    if (cx > 84 && cz < 25) h = Math.max(h, cx < 94 ? RIM : h);
    if (inPoly(cx, cz, LANDING)) h = RIM;
    if (cz < ARCH.z1 && ((cx > ARCH.x0 - 4 && cx < ARCH.x0) || (cx > ARCH.x1 && cx < ARCH.x1 + 4))) h = ARCH.top;   // the arch's own shoulders rise sheer
    return h; } });
  each((x, z, cx, cz, i) => { if (inPoly(cx, cz, STRAND)) { G[i] = 1; KD[i] = KIND.beach; } });
  // water: the pool, the river in its reaches, the mill race, the lagoon; the notch and the hole under the arch
  each((x, z, cx, cz, i) => {
    let lvl = -1;
    if (FLOOR[i] && ((cx - POOL.x) / POOL.rx) ** 2 + ((cz - POOL.z) / POOL.rz) ** 2 < 1) lvl = REACH[0];
    if (FLOOR[i] && cz >= 20 && cz < 96 && lineDist(cx, cz, RIVER) < riverW(cz)) { let b = 0; for (let k = 0; k < BANDS.length; k++) if (cz > BANDS[k]) b = k + 1; lvl = REACH[b]; }
    if (FLOOR[i] && lineDist(cx, cz, RACE) < 1.8) lvl = REACH[1];
    if (FLOOR[i] && lvl < 0 && G[i] === 6 && lineDist(cx, cz, BROOK) < 1.6) lvl = BROOK_Y;
    if (inPoly(cx, cz, LAGOON) && !inPoly(cx, cz, STRAND)) lvl = 0;
    if (cx > ARCH.x0 && cx < ARCH.x1 && cz > ARCH.z0 && cz < ARCH.z1) lvl = REACH[0];
    if (cx > FALLS.x0 && cx < FALLS.x1 && cz < ARCH.z0) { G[i] = FALLS.lip; KD[i] = KIND.rock; WET[i] = 1; return; }
    if (lvl >= 0) { G[i] = lvl; WET[i] = 1; }
  });
  for (const [sx, sz] of STEPS) for (let z = sz - 1; z < sz + 1; z++) for (let x = sx - 1; x < sx + 1; x++) { const i = I(x, z); G[i] = 1.5; KD[i] = KIND.rock; WET[i] = 0; L.SKIP[i] = 1; }
  LAND.paths(L, PATHS); L.hills = 7;                                              // low hills behind the rim: his painted mountains stand over them
  LAND.ramps(L, RAMPS);

  /* ---------------- where Pip can stand ---------------- */
  LAND.walk(L);
  LAND.deck(L, ARCH.x0, ARCH.z0, ARCH.x1, ARCH.z1, ARCH.top);        // the top of the arch is part of the rim path
  // the stone bridge: Pip walks its real curved deck (from the model), its ends at the banks' 10 m
  const archFloor = MODELS.makeArchBridge().userData.floor, prof = archFloor.profile.slice().sort((a, b) => a[0] - b[0]);
  const profAt = u => { if (u <= prof[0][0]) return prof[0][1]; for (let k = 1; k < prof.length; k++) if (u <= prof[k][0]) { const [a, ya] = prof[k - 1], [b, yb] = prof[k]; return ya + (yb - ya) * (u - a) / (b - a); } return prof[prof.length - 1][1]; };
  ARCHB.base = BRIDGE.top - Math.max(prof[0][1], prof[prof.length - 1][1]) * ARCHB.s;
  { const z = ARCHB.z - archFloor.x * ARCHB.s, h = archFloor.w / 2 * ARCHB.s; LAND.deck(L, ARCHB.x + prof[0][0] * ARCHB.s - .5, z - h, ARCHB.x + prof[prof.length - 1][0] * ARCHB.s + .5, z + h, cx => Math.max(BRIDGE.top, ARCHB.base + profAt((cx - ARCHB.x) / ARCHB.s) * ARCHB.s)); }
  LAND.deck(L, PLANK.x - 1.3, PLANK.z - 2.3, PLANK.x + 1.3, PLANK.z + 2.3, PLANK.floor);
  LAND.deck(L, JETTY.x - 3, JETTY.z - 1, JETTY.x + 3, JETTY.z + 1, JETTY.floor);
  LAND.block(L, (cx, cz) => cx > MILL.x0 && cx < MILL.x1 && cz > MILL.z0 && cz < MILL.z1);
  LAND.block(L, (cx, cz) => Math.abs(cx - WHEEL.x) < WHEEL.r && cz > MILL.z1 && cz < MILL.z1 + 2);
  const lift = LAND.lift(L, LIFT);
  /* what they say here. This is the first lesson, before the journey: so they are met again, properly, in the levels they
     belong to (ids of their own, `odo.lesson`), and the mill turns. */
  const CAST0 = {
    odo: { id: 'odo.lesson', lines: ["Ahoy there, little mapmaker! Odo's the name. I grind the cove's flour.",
             "See the lift by the cliff? Step on, and up she goes!", "There's a conch on top of the arch. Give it a good blow for me!"],
           when: [{ if: 'lesson.conch', lines: ["Ha! They heard that in the next cove. Well blown, Pip!"] }, { if: 'met.odo.lesson', lines: ["The lift is by the cliff. Step on, and up she goes!"] }] },
    bramble: { id: 'bramble.lesson', shop: true, lines: ["Oof, my paws. It's a long walk from Bramblewick.", "Odo's mill is just up the hill. He knows the way to the top."] },
    ferry: { id: 'shellback.lesson' }
  };
  // who lives here (before the trap check: the ferry joins the strand to the beach)
  const FOLKS = COVEKIT.folk(L, {
    odo: [68.4, 46, 70.5, 52],                                 // by his mill, watching the ramp up from the bridge
    bramble: [56, 61.2, 56, 68],                               // resting on the stone bridge
    thornbugs: [[37, 64.6, 2.6],                               // the first one Pip ever meets: gentle (see update)
                [10, 37, 3.5], [15, 42, 2.4]],                 // the side ledge, by its chest
    snapclaws: [[14, 66, 90], [81, 86.5, 180], [92, 112, -90]],              // the far end of the bridge terrace among the blocks, the east beach, Hermit's Strand
    cast: CAST0,
    ferry: { a: [70.5, 94.3], b: [83.8, 116], via: [[76.5, 104.5]], landA: [70.5, 89], landB: [90, 116] }
  });
  // beside the rim road home: a bay looking out over the cove, bare paper, and a crag too high to jump. Nothing of it shows until the
  // great conch has been blown, so the lesson stays the lesson
  DRAW.patch(L, 'conch-cove', { n: 'bay', glow: .52, box: [2, 3, 21, 19], max: 35.6, land: [{ box: [8, 9, 19, 14], h: 26, k: KIND.ledge }, { box: [2, 9, 8, 15], h: 35, k: KIND.ledge }, { box: [0, 0, 8, 2], h: 35, k: KIND.rock, rim: true }, { box: [0, 9, 2, 26], h: 41, k: KIND.rock, rim: true }], on: (cx, cz) => cz > 9 && ((cx - 12.6) / 4.7) ** 2 + ((cz - 11.4) / 2.9) ** 2 < 1, board: [18, 9.6, 180],
    chests: [[4.8, 12, 'coins25']], help: 'Draw a circle on the paper.', ghost: [DRAW.loop(12.4, 11.5, 1.6)], wake: () => J.has('lesson.conch'), after: () => LAND.traps(L, { start: START }) });
  GLIDE.stones(L, 'conch-cove');                                    // the sky stones (shared/glide.js)
  LAND.traps(L, { start: START });

  /* ---------------- the coins: one trail the whole way, and a few for the curious ---------------- */
  const arc = (x0, z0, x1, z1, n, y, up) => Array.from({ length: n }, (_, k) => { const t = k / (n - 1); return [x0 + (x1 - x0) * t, z0 + (z1 - z0) * t, y + 1 + Math.sin(t * Math.PI) * up]; });
  const COINS = [
    ...FINDS.trail([[11, 113], [14.5, 105], [14.5, 97]], 2.6),                       // off the bluff
    ...FINDS.trail([[24.5, 93], [24.5, 86]], 1.75),                                  // the roll
    ...arc(24.9, 83.6, 26, 78.6, 4, 6, 1.5),                                         // over the brook
    [30.6, 74.2, 7], [30.6, 73, 9], [30.6, 71.9, 11],                                // up the sandstone step
    ...FINDS.trail([[31, 60], [44, 60]], 2.6),                                       // along the terrace
    ...arc(49, 60, 63, 60, 5, 10, 1.9),                                              // over the bridge
    ...FINDS.trail([[70.5, 54.5], [70.5, 45.5]], 1.5),                               // the dash
    ...FINDS.trail([[74, 41], [80, 33.4]], 2.4),                                     // to the lift
    ...FINDS.trail([[89, 24], [91, 10]], 3.4), ...FINDS.trail([[86, 5.6], [58, 5.6]], 3.5),   // along the rim
    ...FINDS.trail([[36, 6.5], [10, 6.5]], 4.4),                                     // the way home
    ...FINDS.ring(47.6, 107, .9, 4), ...FINDS.ring(92, 100, 1.2, 4), ...FINDS.ring(14, 20, 1.3, 4), ...FINDS.ring(9.4, 66, 1, 4)   // the jetty, the strand, the side ledge, behind the Snapclaw
  ];
  // chests: the one the lesson leads to, and three more to look for
  const CHESTS = [{ x: 30.6, z: 69.6, rot: 0 }, { x: 11, z: 16.4, rot: 40 }, { x: 93, z: 34.6, rot: -90 }, { x: 92.4, z: 119.6, rot: 200, hidden: true }];
  const STACKS = [[41.4, 69.6, 15], [12.4, 69.4, -20], [11, 62.6, 40], [83.6, 88.2, 30], [78.6, 85, 0], [92.6, 108.6, 10], [40, 99, 60], [21.5, 121.5, 20]];

  /* ---------------- the lessons ----------------
     One small line at a time, where the thing is wanted, with the button it means gently swelling. It goes as soon as Pip
     has done it (even if he did it before it was asked), is remembered (lesson.<k> in the journey), and never holds him up.
     here: is this the place? · done: has he done it? (W, the level's world; s, what has been seen of him so far) */
  const near = (W, x, z, r, y) => Math.hypot(W.pip.position.x - x, W.pip.position.z - z) < r && (y === undefined || Math.abs(W.py - y) < 3), box = (W, x0, z0, x1, z1) => { const p = W.pip.position; return p.x > x0 && p.x < x1 && p.z > z0 && p.z < z1; };
  const LESSONS = [
    { k: 'roll', touch: 'Roll down the hill', key: 'K', say: 'Roll down the hill', el: '#rollBtn', here: W => box(W, 21, 86, 27, 98), done: (W, s) => s.act === 'roll' },
    { k: 'jump', touch: 'Jump over the brook', key: 'Space', say: 'Jump over the brook', el: '#jumpBtn', here: W => box(W, 18, 82, 30, 88), done: (W, s) => s.air && W.vy > 0 },
    { k: 'double', touch: 'Up here! Jump, then jump again', key: 'Space', say: 'Up here! Jump, then jump again', el: '#jumpBtn', here: W => box(W, 25, 72, 36, 79.4) && W.py < 9, done: (W, s) => s.air && W.airJumps < 1 },
    { k: 'chest', touch: 'A chest! Walk up and open it', key: 'E', say: 'A chest! Walk up and open it', here: W => near(W, CHESTS[0].x, CHESTS[0].z, 6, 10), done: W => W.chests.some(c => c.opened) },
    { k: 'fight', touch: 'Attack three times in a row', key: 'J', say: 'Three cuts in a row', el: '#atkBtn', here: W => W.foes[0] && W.foes[0].m.visible && near(W, W.foes[0].m.position.x, W.foes[0].m.position.z, 9, 10), done: (W, s) => s.act === 'attack3' || W.foes.some(f => f.poof !== undefined) },
    { k: 'talk', touch: 'Walk up to Bramble and talk', key: 'E', say: 'Walk up to Bramble and talk', here: W => near(W, 56, 61.2, 8), done: () => J.has('met.bramble.lesson') || J.has('met.odo.lesson') },
    { k: 'dash', touch: 'Dash up the hill', key: 'L', say: 'Dash up the hill', el: '#dashBtn', here: W => box(W, 65, 47, 74, 61), done: W => W.dashT > 0 },
    { k: 'lift', touch: 'Step onto the lift', say: 'Step onto the lift', here: W => near(W, 82.5, 30.5, 9, 13) && lift.y < 14, done: W => lift.y > 16 && near(W, 82.5, 30.5, 3) },
    { k: 'conch', touch: 'Blow the great conch', key: 'E', say: 'Blow the great conch', here: W => near(W, CONCHS[2][0] + 1.4, CONCHS[2][1], 9, ARCH.top), done: () => J.has('lesson.conch') },
    { k: 'walk', touch: 'Lean the stick to walk', key: 'W A S D', say: 'Walk', el: '.pip-stick', here: () => true, done: (W, s) => s.walked > 2.5 },
    { k: 'look', touch: 'Slide a finger to look round', say: 'Hold the mouse and drag to look round', here: W => W.pip.position.z > 99, done: (W, s) => s.turned > .5 },
    { k: 'run', touch: 'Push the stick to its edge to run', key: 'Shift', say: 'Hold it down to run', el: '.pip-stick', here: W => W.pip.position.z > 45, done: (W, s) => s.ran > 1 }
  ];
  const TEACH = (() => {
    const s = { walked: 0, ran: 0, turned: 0, air: false, act: null }; let el = null, cur = null, wait = 0, tick = 0, yaw = null, pitch = 0, from = null;
    const CSS = `#lesson{position:absolute;left:50%;bottom:calc(312px + var(--sb));transform:translate(-50%,8px);display:flex;align-items:center;gap:11px;max-width:min(88vw,480px);width:max-content;padding:9px 20px 10px;font-size:19px;font-weight:600;line-height:1.2;opacity:0;transition:opacity .22s,transform .22s}
#lesson.on{opacity:1;transform:translate(-50%,0)}body:not(.touch) #lesson{bottom:136px}#lesson[hidden]{display:none}
#lesson svg{width:24px;height:24px;flex:none}#lesson svg path{stroke-dasharray:30;stroke-dashoffset:30}#lesson.ok svg path{transition:stroke-dashoffset .3s;stroke-dashoffset:0}
#lesson kbd{font-size:17px;white-space:nowrap}body.touch #lesson kbd{display:none}
body #gCard{top:15vh}body:not(.touch) #gCard{top:7vh}#pad,.pip-stick{transition:opacity .5s}body.card #pad,body.card .pip-stick{opacity:0}
#pipHud.quiet #lesson,#pipHud.ringing #lesson{opacity:0!important}#pipKeys{display:none!important}
@keyframes teach{50%{transform:scale(1.16);filter:drop-shadow(0 0 9px #ffe27a) brightness(1.12)}}.teach{animation:teach .95s ease-in-out infinite}
#cove{position:fixed;left:0;right:0;bottom:12vh;text-align:center;pointer-events:none;z-index:6;opacity:0;transition:opacity .6s;font:400 clamp(24px,7.2vw,56px)/1.1 'IM Fell English SC',Georgia,serif;color:#fff4e2;text-shadow:0 3px 0 #3b2716,0 6px 16px #000a}#cove.on{opacity:1}
@media (max-height:520px){#lesson{bottom:calc(14px + var(--sb))}}`;
    function make() { const hud = document.getElementById('pipHud'); if (!hud || typeof J === 'undefined') return false; const st = document.createElement('style'); st.textContent = CSS; document.head.append(st);
      el = document.createElement('div'); el.id = 'lesson'; el.className = 'parch'; el.setAttribute('role', 'status'); el.style.setProperty('--torn', HUD.torn(23, 12, 3)); hud.append(el); return true; }
    const big = (text, on) => { let c = document.getElementById('cove'); if (!c) { c = document.createElement('div'); c.id = 'cove'; document.body.append(c); void c.offsetWidth; } if (text) c.textContent = text; c.classList.toggle('on', on); };
    const pulse = on => { if (!cur || !cur.el) return; for (const e of document.querySelectorAll(cur.el)) e.classList.toggle('teach', on); };
    function show(l) { if (cur) pulse(false); cur = l; if (!l) { el.classList.remove('on'); return; } const touch = document.body.classList.contains('touch');
      el.className = 'parch'; el.innerHTML = '<svg viewBox="0 0 24 24" hidden><path d="M4 13l5 6L20 5" fill="none" stroke="#2f9c8c" stroke-width="4.5" stroke-linecap="round" stroke-linejoin="round"/></svg>' + (l.key && !touch ? `<kbd>${l.key}</kbd>` : '') + `<span>${touch ? l.touch : l.say}</span>`; el.firstChild.style.display = 'none'; void el.offsetWidth; el.classList.add('on'); pulse(true); }
    function update(dt, W) {
      if (!el && !make()) return; const p = W.pip.position, u = W.pip.userData, cam = window.LEVEL_TEST && window.LEVEL_TEST.game.cam;
      if (W !== from) { from = W; yaw = null; s.px = p.x; s.pz = p.z; wait = 1.2; }
      if (HUD.busy() || W.opening && W.opening.k > .3) { el.classList.remove('on'); if (cur && !tick) { pulse(false); cur = null; } s.px = p.x; s.pz = p.z; yaw = null; return; }
      // what he has been seen doing
      const d = Math.hypot(p.x - s.px, p.z - s.pz); s.px = p.x; s.pz = p.z; if (d < 1) s.walked += d; if (W.running) s.ran += dt; s.air = W.air; s.act = u.act;
      if (cam) { if (yaw !== null && W.swing !== undefined && Math.abs(W.swing) < .02) s.turned += Math.abs(cam.yaw - yaw) + Math.abs(cam.pitch - pitch); yaw = cam.yaw; pitch = cam.pitch; }
      let next = null; for (const l of LESSONS) { const f = 'lesson.' + l.k; if (J.has(f)) continue; if (l.k !== 'conch' && l.done(W, s)) { J.set(f); if (cur === l) { tick = .9; pulse(false); el.firstChild.style.display = ''; void el.offsetWidth; el.classList.add('ok'); if (typeof SOUND !== 'undefined') SOUND.ev('clink', { gain: .5 }); } continue; } if (!next && l.here(W)) next = l; }
      if (tick > 0) { if ((tick -= dt) <= 0) { tick = 0; show(null); wait = .7; } return; }
      // someone who already carries the spyglass has had his lessons; and a line of the game's own, or its button, comes first
      if (J.has('item.spyglass')) next = null;
      const t = document.getElementById('toast'), b = document.getElementById('promptBtn'), hush = (t && t.classList.contains('on')) || (cur && cur.key === 'E' && b && b.classList.contains('on')) || W.pop;
      if ((wait -= dt) > 0) return; if (next !== cur) { show(next); if (next) wait = .4; } if (cur) el.classList.toggle('on', !hush);
    }
    return { update, big, get now() { return cur && cur.k; }, seen: s };
  })();

  /* ---------------- two shots of its own ----------------
     The opening: the postcard, held for a breath while the name is up, then down behind Pip. Any move cuts it short.
     The great conch: the view draws back from Pip on the arch until the whole cove lies below. A tap ends it. */
  const V3 = THREE.Vector3, smooth = x => { x = clamp(x, 0, 1); return x * x * (3 - 2 * x); };
  const rad = START.face * Math.PI / 180, AHEAD = [Math.sin(rad), -Math.cos(rad)], RIGHT = [Math.cos(rad), Math.sin(rad)];
  const from = (f, r, up) => new V3(START.x + AHEAD[0] * f + RIGHT[0] * r, BLUFF.h + up, START.z + AHEAD[1] * f + RIGHT[1] * r);
  const CARD = { tall: [from(-14, 1.6, 6), from(60, 2.6, -2.5)], wide: [from(-12.6, 3, 5.6), from(60, 3, .6)] };
  function opening(dt, W) {
    if (!W.opening) { if (!W.ownIntro || W.opening === null) return; W.opening = { pos: new V3(), look: new V3(), k: 1, t: 0 }; }
    const o = W.opening, held = J.has('lesson.walk') ? 1.2 : 3.6; o.t += dt; if (W.lastMoving || W.air || W.pip.userData.act) o.t = Math.max(o.t, held);
    const [p, l] = CARD[innerHeight > innerWidth ? 'tall' : 'wide'], drift = Math.min(o.t, held); o.pos.copy(p).add(new V3(RIGHT[0], .12, RIGHT[1]).multiplyScalar((held - drift) * .16)); o.look.copy(l);
    o.k = 1 - smooth((o.t - held) / 1.5); W.shotCam = o; document.body.classList.toggle('card', o.k > .5); if (o.k <= 0) { W.shotCam = null; W.opening = null; W.ownIntro = false; }
  }
  let show = null; const SHOW_T = 7.4, SHOW_OUT = 1;
  function blow(W, post) {
    post.userData.play?.('blow'); if (show) return; show = { t: 0, pos: new V3(), look: new V3(), k: 0, fog: 400, W, post }; HUD.hold('conch', true); for (const e of [document.body, document.getElementById('pipHud')]) e && e.classList.add('quiet');
    if (typeof SOUND !== 'undefined') { SOUND.ev('spot_foghorn', { rate: 1.35, gain: .9 }); setTimeout(() => SOUND.ev('room_done', { gain: .8 }), 900); }
  }
  const skip = () => { if (show && show.t > .8) show.t = Math.max(show.t, SHOW_T - SHOW_OUT); };
  if (typeof document !== 'undefined') { document.addEventListener('pointerdown', skip, true); document.addEventListener('keydown', e => { if (show && !e.repeat) skip(); }, true); }
  function finale(dt, W) {
    if (!show) return; const S = show; S.t += dt; const q = smooth((S.t - .2) / 5.6), P = [[52.4, 39.4, 19.5, 48.6, 37.4, 9], [44, 47, 44, 48, 30, 10], [31, 49, 117, 50, 21, 40]], a = q < .4 ? 0 : 1, t = a ? (q - .4) / .6 : q / .4, m = i => P[a][i] + (P[a + 1][i] - P[a][i]) * t;
    S.pos.set(m(0), m(1), m(2)); S.look.set(m(3), m(4), m(5)); S.k = smooth(S.t / .8) * (1 - smooth((S.t - (SHOW_T - SHOW_OUT)) / SHOW_OUT)); W.shotCam = S;
    if (Math.random() < dt * 9) FX.burst(Math.random() < .5 ? 'leaf' : 'star', CONCHS[2][0] + 1.5 + (Math.random() - .5) * 8, ARCH.top + 2 + Math.random() * 2, CONCHS[2][1] + (Math.random() - .5) * 4, { n: 3, power: 1.4 });
    if (!S.said && S.t > 2) { S.said = true; TEACH.big('The whole cove hears you!', true); } if (S.t > SHOW_T - SHOW_OUT) TEACH.big('', false);
    if (S.t >= SHOW_T || S.W !== W) { show = null; if (W.shotCam === S) W.shotCam = null; HUD.hold('conch', false); for (const e of [document.body, document.getElementById('pipHud')]) e && e.classList.remove('quiet'); if (!J.has('lesson.conch')) { J.set('lesson.conch'); GOALS.again(); } }
  }

  // the mill's chimney: five soft puffs, rising and leaning with the breeze
  function smoke(t, W) { const p = W.pip.position; if (Math.hypot(p.x - 64, p.z - 38) > 100) return; for (let k = 0; k < 5; k++) { const q = (t * .13 + k / 5) % 1, s = (.35 + 1.05 * q) * Math.min(1, (1 - q) * 3) * Math.min(1, q * 8 + .3); FX.blob('puff', 64.5 + q * q * 3 + Math.sin(k * 2 + t) * .15, 22.3 + q * 5.4, 38.4 - q * .8, s, s * .85, s, 0xfff3df, .62, k * 1.3 + t * .2, k); } }

  /* ---------------- what to do next (shared/goals.js asks) ---------------- */
  const spot = (W, x, z, y) => ({ x, z, y: y ?? W.surfAt(x, z) });
  function goal(W, onward) {
    if (J.has('lesson.conch')) return onward(W, 'Take the road home to Windmill Rise', 'windmill-rise');
    if (W.pip.position.z > 99 && !J.has('lesson.run') && !J.has('item.spyglass')) return null;   // one thing at a time: first his feet
    const p = W.pip.position, top = W.py > 27; if (top) return { text: 'Blow the great conch on the arch', target: spot(W, CONCHS[2][0] + 1.4, CONCHS[2][1], ARCH.top) };
    if (!J.has('met.bramble.lesson') && !J.has('met.odo.lesson') && !(p.x > 62 && p.z < 64)) return p.z > 82 && p.x < 30 ? { text: 'Follow the coins down to the bridge', target: spot(W, 56, 60) } : { text: 'Say hello to Bramble on the bridge', target: spot(W, 56, 61.2) };
    if (!J.has('met.odo.lesson') && !near(W, 82, 31, 8)) return { text: 'Say hello to Odo at his mill', target: spot(W, 68.4, 46) };
    return { text: 'Ride the lift up the cliff', target: spot(W, 82.5, 30.5, LIFT.low) };
  }

  /* ---------------- plants set by hand: the palms that frame the opening, and flowers by the path ---------------- */
  const at = (f, r) => [START.x + AHEAD[0] * f + RIGHT[0] * r, START.z + AHEAD[1] * f + RIGHT[1] * r];   // f metres ahead of where Pip stands, r to his right
  const PALMS = [['makeLeaningPalm', ...at(.6, -6.8), 1.45, 60, .35], ['makeCoconutPalm', ...at(-5.6, -5.2), 1.5, 20, .4], ['makeCoconutPalm', ...at(-4.4, 8.6), 1.3, 150, .4],
    ['makeHibiscusBush', ...at(2.7, -4.6), 1.15, 40, .45], ['makeHibiscusBush', ...at(5.8, 3.4), 1, 200, .45], ['makeFernClump', ...at(4, -3.6), 1.2, 10], ['makeFernClump', ...at(0, -4.4), 1.3, 90], ['makeBananaPlant', ...at(-2.4, -6.7), 1.2, 30, .3],
    ['makeHibiscusFlower', ...at(3.4, 3), 1.3, 20], ['makeHibiscusFlower', ...at(-1, -2.8), 1.2, 70], ['makeFernClump', ...at(5, 5), 1.2, 300], ['makeBananaPlant', ...at(-6.4, 6.6), 1.05, 200, .3], ['makeHibiscusBush', ...at(-3.8, 4.9), 1.1, 90, .45], ['makeHibiscusFlower', ...at(-3, 2.9), 1.35, 200], ['makeHibiscusFlower', ...at(-4.6, 2.2), 1.1, 120], ['makeShellCluster', ...at(-4.4, -.6), 1.1, 200], ['makeFernClump', ...at(-7.2, 5), 1.3, 0], ['makeFernClump', ...at(-6.6, 3.5), 1.1, 40], ['makeHibiscusFlower', ...at(-5.8, 4.2), 1.5, 330], ['makeHibiscusFlower', ...at(-6.9, 2.7), 1.2, 30],
    ['makeShellCluster', ...at(3.2, .3), 1.2, 0], ['makeShellCluster', ...at(8, -.8), 1, 120], ['makeShellCluster', ...at(-1.6, 1.4), 1.1, 60],
    ['makeHibiscusBush', 40.4, 9.8, 1.1, 0, .45], ['makeFernClump', 53, 10.6, 1.3, 40], ['makeHibiscusFlower', 44.4, 10.7, 1.4, 10], ['makeFernClump', 42.4, 5, 1.2, 200]];
  const CLEAR = [[START.x, START.z, 10], [START.x + 2, START.z - 7, 5], [12, 104, 3], ...CONCHS.map(([x, z]) => [x + 1, z, 3]), ...PINS.map(([x, z]) => [x, z, 2.5]), ...CHESTS.map(c => [c.x, c.z, 3]), ...STACKS.map(([x, z]) => [x, z, 2]), [37, 64.6, 4], [30.6, 74, 3], [JETTY.x - 4, JETTY.z, 3],
    [68.4, 46, 2.5], [61.5, 23, 4], [5, 81, 3], [30.6, 72, 3]];

  const TYPE = { name: 'Conch Cove', fog: 0xbfcbe4, sky: 0x8fd0f0, tint: 0xffffff, base: 'g' };
  const built = {};
  function build(room) {
    const pl = COVEKIT.plants(L, ROUTE, CLEAR, PALMS); built.plants = pl;
    const F = FINDS.start(L); built.F = F; F.coins(COINS);
    // the mill, turning; its sluice in the race; the flume from the pool; Odo's yard
    const mill = F.model('makeWatermill', MILLM.x, MILLM.z, { y: MILL.y, rot: MILLM.rot, always: true }); mill.userData.wheelSpeed = .6; mill.userData.setWater?.(true);
    F.model('makeSluiceGate', 56.6, 46, { y: REACH[1] - .5, rot: 90, s: 1.5 }).userData.setGate?.(1);
    [[61.6, 20.4], [61.6, 24.4]].forEach(([x, z], i) => { const f = F.model('makeFlume', x, z, { y: 18 }); f.userData.setWater?.(true); f.userData.setSpill?.(i === 1); });
    F.model('makeLaundryLine', 74.6, 48.6, { rot: 70 }); F.prop('makeWheelbarrow', 70.4, 40.2, { rot: 130 });
    // the bridge, the planks over the brook, the lift, the jetty, the stepping blocks, the block stacks, the mossy rock by the pool
    F.prop('makeArchBridge', ARCHB.x, ARCHB.z, { y: ARCHB.base, rot: 90, s: ARCHB.s });
    F.prop('makeJetty', PLANK.x, PLANK.z, { y: PLANK.floor - 1.716 }); F.prop('makeJetty', JETTY.x, JETTY.z, { y: JETTY.floor - 1.716, rot: 90 });
    const cage = built.cage = F.model('makeBucketLift', LIFTM.x, LIFTM.z, { y: LIFT.low, rot: 90, s: LIFTM.s, always: true }); cage.userData.setTop?.((LIFT.high - LIFT.low + 4.5) / LIFTM.s);
    for (const [x, z] of STEPS) F.prop('makeStepBlock', x, z, { y: 1.5 - .44 * 2.2, s: 2.2 });
    for (const [x, z, rot] of STACKS) F.prop('makeBlockStack', x, z, { rot });
    F.prop('makeFloraMossyBoulder', 34, 24.2, { s: 1.5 });
    // the conches: the first two sing a note; the great one, on the arch, is what the lesson leads to
    const posts = CONCHS.map(([x, z], i) => F.model('makeConchPost', x, z, { rot: 0, s: [1.3, 1.2, 1.7][i], ...(i === 2 ? { y: ARCH.top } : {}) }));
    posts.forEach((p, i) => F.hit(p.position.x + [1.5, 1.4, 1.95][i], p.position.y, p.position.z, i === 2 ? 2.4 : 1.6, ({ say, W }) => { if (i === 2) { blow(W, p); return; } p.userData.play?.('blow'); if (typeof SOUND !== 'undefined') SOUND.ev('spot_foghorn', { rate: i ? 1.75 : 1.5, gain: .6 }); say(i ? 'Hooo! A middle note.' : 'Hooo! A low note.'); }, 'Blow', 'horn'));
    // brass survey pins: here to be seen. The spyglass that fits them is at home, in Windmill Rise
    PINS.forEach(([x, z], i) => { const m = F.model('makeSurveyPin', x, z, { s: 1.15, ...(i ? { y: ARCH.top } : {}) }); F.zone(x, m.position.y, z, 1.7, ({ say }) => { if (!J.has('item.spyglass')) say("A brass survey pin. Your teacher's spyglass would fit it."); }); });
    F.sign(3, 101.6, 90, 'West: Windmill Rise, home.'); F.sign(15, 4.9, 90, 'West: Windmill Rise, home.');
    for (const c of CHESTS) F.chest(c.x, c.z, { rot: c.rot, holds: 'coins', hidden: c.hidden });
    F.model('makeSparkleRing', 93.6, 116.6, { y: 1.02 });   // a glint that hints
    // under the two high ramps, ground to see when the view cuts through them
    const S = COVEKIT.sink(); COVEKIT.stone(S, 12.9, 5.4, 85, 26.2, 5.98, 106);
    const R = F.room(), rm = LAND.room(L, { bed: 'amb_seaside',   // sound: the sea; the Great Arch's waterfall, the mill, the brook
      sounds: [{ k: 'spot_waterfall', x: (FALLS.x0 + FALLS.x1) / 2, y: FALLS.lip - 6, z: ARCH.z1 + 3, ref: 6, max: 50 },
               { k: 'spot_waterfall', x: WHEEL.x, y: WHEEL.y, z: WHEEL.z + 1, ref: 2.5, max: 20, gain: .55 }, { k: 'spot_chimney', x: MILLM.x, y: MILL.ridge, z: MILLM.z, ref: 2.5, max: 18 }],
      solids: [...pl.solids, ...STACKS.map(([x, z]) => [x, z, 1.05]), ...CONCHS.map(([x, z], i) => [x, z, [.6, .55, .8][i]])], foes: FOLKS.foes, npcs: FOLKS.npcs, id: 'conch-cove', name: 'Conch Cove', type: TYPE, start: room.start || START,
      exits: [{ side: 'w', at: HOME.z - 2.6, w: 5.2 }, { side: 'w', at: 103, w: 6 }],
      items: R.items, chests: R.chests, cracks: R.cracks, signs: R.signs, hits: R.hits, zones: R.zones, cull: R.cull,
      forest: { kinds: [['makeCoconutPalm', 1.5], ['makeYoungPalm', 1.6], ['makeLeaningPalm', 1.5]].map(([k, s]) => [k, s * .8]) },
      groundAt: (x, z) => (x > 47 && x < 66 && z > 57 && z < 63) || z < ARCH.z1 ? (z < ARCH.z1 ? 'grass' : 'stone') : null,
      add: [...COVEKIT.rockArch(L, ARCH, { foot: REACH[0] - 1.6 }), COVEKIT.piecesMesh(S), ...pl.meshes, ...R.add, COVEKIT.falls(FALLS, ARCH, REACH[0]), LAND.fall(4.2, 79.5, 4.2, 82.4, 14, BROOK_Y, { bulge: .5 })], grounds: [] });
    if (lift.mesh) lift.mesh.visible = false;   // the real cage is the lift; the plate is only the floor Pip stands on
    rm.ownIntro = true; rm.mood = 'lesson'; return rm;
  }
  LAND.register('conch-cove', build);
  return {
    id: 'conch-cove', name: 'Conch Cove', subtitle: 'Level 0 · the first lesson',
    textures: ['thornbug', 'flora', 'finds', 'builds'],   // groups made by shared code (the foes, the instanced rocks, chests, signposts); levels/build.py finds the rest
    room: () => ({ level: 'conch-cove', format: 'pip-room', version: 1, id: 'conch-cove', name: 'Conch Cove', type: 'clover_meadow', size: [W, D], start: { ...START } }),
    goal, TEACH, LESSONS, CARD,
    update: (dt, Wd) => { LAND.update(L, dt, Wd); PLANTS.update(LAND.TIME.value); FINDS.update(LAND.TIME.value, dt);
      if (built.cage) built.cage.userData.setLift?.(Math.max(0, (lift.y - LIFT.low) / LIFTM.s - .35));
      // the first Thornbug is a slow, shy one: long pauses between its lunges
      const f = Wd.foes[0]; if (f && f.D && !f.D.gentle) f.D = Object.assign({}, f.D, { gentle: true, cd: [2.6, 3.6], chase: 2.2, see: 6 });
      smoke(LAND.TIME.value, Wd); opening(dt, Wd); finale(dt, Wd); TEACH.update(dt, Wd); },
    get plants() { return built.plants; }, get built() { return built; },
    VIEWS: { postcard: { pos: [10, 30, 140], look: [52, 20, 14], fov: 40 }, top: { pos: [48, 230, 66], look: [48, 0, 64], fov: 40, up: [0, 0, -1] } },
    // for the tests
    L, W, D, G, WALK, WET, KD, KIND, FOLKS, COINS, CHESTS, TRAP: L.TRAP, BACK: L.BACK, ROUTE, START, CONCHS, PINS, ARCH, MILL, LIFT, BRIDGE, lift,
    surfCell: (x, z) => LAND.surf(L, x, z), isWater: (x, z) => LAND.isWater(L, x, z), trapAt: (x, z) => LAND.trapAt(L, x, z), trapPatches: () => LAND.trapPatches(L)
  };
})();
