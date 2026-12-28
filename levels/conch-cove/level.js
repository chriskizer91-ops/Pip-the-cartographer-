/* ======================= levels/conch-cove/level.js =======================
   Conch Cove, LEVEL 0: the demo level. The whole cove in grey blocks on a 1 m grid, 96 x 128 m.
   Built with the shared land system (shared/land.js) and the cove pieces (levels/cove-kit.js).
   Level 1 (levels/conch-cove-1) is the same place, five times the area.

   Units: 1 grid square = 1 metre. x runs west to east, z runs north to south. Heights: lagoon 0, the river
   climbing north in reaches of 2 / 6 / 10 / 14 m to the waterfall pool, terraces 4 m above each reach,
   Lookout Bluff 16 m, the canyon rim 40 m at the back. */
const LEVEL = (() => {
  const { KIND, clamp, inPoly, segT, lineDist, lineX, wob, h1 } = LAND;
  const W = 96, D = 128, RIM = 40;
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
  const ARCH = { x0: 39, x1: 57, z0: 4, z1: 12, top: RIM, soffit: 34 };  // the Great Arch: a deck of rock over the falls
  const FALLS = { x0: 43, x1: 53, lip: 30 };                              // the notch behind the arch the water pours from
  const BRIDGE = { x0: 46, x1: 66, z0: 58, z1: 62, top: 10 };
  const MILL = { x0: 58, x1: 68, z0: 30, z1: 40, y: 13, eave: 20, ridge: 24 };
  const WHEEL = { x: 63, z: 41.2, r: 3.2, y: 12.2 };
  const LIFT = { x0: 81, x1: 84, z0: 29, z1: 32, low: 13, high: RIM, speed: 2.5 };
  const LANDING = [[84, 25], [96, 25], [96, 37], [84, 37]];              // a sheer stretch of the east wall where the lift arrives
  const BLUFF = { x1: 20, z0: 98, h: 16 };
  const RAMPS = [
    [[14.5, 105], [14.5, 95], 16, 12],    // down the bluff face
    [[14.5, 95], [24.5, 95], 12, 12],     // a landing
    [[24.5, 95], [24.5, 84], 12, 6],      // down to the lower west terrace
    [[26.5, 78], [26.5, 66], 6, 10],      // up to the bridge terrace
    [[70.5, 54], [70.5, 45], 10, 13],     // up to the mill shelf
    [[34.5, 54], [34.5, 44], 10, 14],     // up to the west bank by the pool (side trip)
    [[26, 37.5], [15, 37.5], 14, 18],     // up onto the side ledge (the sluice crank, Day 8)
    [[37.5, 96], [37.5, 85], 3, 6],       // the west beach up to the lower terrace
    [[74.5, 89], [74.5, 79], 2, 6],       // the east beach up to the lower terrace
    [[70.5, 87], [70.5, 91.6], 2, .6],    // Shellback's slipways: down to the water on the east beach,
    [[90.5, 116], [86.4, 116], 1, .6]     //   and on Hermit's Strand
  ];
  const PATHS = [[[8, 120], [14.5, 105]], [[37.5, 96], [37.5, 100]], [[24.5, 84], [26.5, 78]], [[26.5, 66], [26.5, 60], [46, 60]], [[66, 60], [70.5, 54]], [[70.5, 45], [78, 36], [82.5, 30.5]]];
  // the way Pip walks from the bluff to the top of the arch (also the walk-time test)
  const ROUTE = [[8, 120], [14.5, 105], [14.5, 95], [24.5, 95], [24.5, 84], [26.5, 78], [26.5, 66], [26.5, 60], [46, 60], [66, 60], [70.5, 54], [70.5, 45],
    [78, 36], [82.5, 30.5], 'lift', [88, 30.5], [91, 10], [91, 4.6], [48, 4.6], [48, 7]];
  const CONCHS = [[17, 112], [67, 56.5], [58, 8]];                       // bluff, bridge, arch
  const PINS = [[4, 110], [63, 35, 'roof'], [48, 8]];                    // bluff, mill roof, top of the arch
  const STEPS = [[76, 94], [80, 99], [83, 104], [86, 110]];             // stepping blocks toward Hermit's Strand
  const START = { x: 8, z: 120, face: 0 };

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
  const rimAt = (cx, cz) => cz < 60 ? RIM : Math.max(20, RIM - Math.floor((cz - 60) / 8) * 3);
  LAND.walls(L, { rimAt, extra: (cx, cz, h) => {
    if ((cz < 2 || cx > 94 || cx < 2) && h >= rimAt(cx, cz)) h += 4 + Math.floor(h1(Math.floor(cx / 4), Math.floor(cz / 4)) * 3) * 2;
    if (inPoly(cx, cz, LANDING)) h = RIM;
    if (cz < ARCH.z1 && ((cx > ARCH.x0 - 4 && cx < ARCH.x0) || (cx > ARCH.x1 && cx < ARCH.x1 + 4))) h = RIM;   // the arch's own pillars rise sheer
    return h; } });
  each((x, z, cx, cz, i) => { if (inPoly(cx, cz, STRAND)) { G[i] = 1; KD[i] = KIND.beach; } });
  // water: the pool, the river in its reaches, the mill race, the lagoon; the notch and the hole under the arch
  each((x, z, cx, cz, i) => {
    let lvl = -1;
    if (FLOOR[i] && ((cx - POOL.x) / POOL.rx) ** 2 + ((cz - POOL.z) / POOL.rz) ** 2 < 1) lvl = REACH[0];
    if (FLOOR[i] && cz >= 20 && cz < 96 && lineDist(cx, cz, RIVER) < riverW(cz)) { let b = 0; for (let k = 0; k < BANDS.length; k++) if (cz > BANDS[k]) b = k + 1; lvl = REACH[b]; }
    if (FLOOR[i] && lineDist(cx, cz, RACE) < 1.8) lvl = REACH[1];
    if (inPoly(cx, cz, LAGOON) && !inPoly(cx, cz, STRAND)) lvl = 0;
    if (cx > ARCH.x0 && cx < ARCH.x1 && cz > ARCH.z0 && cz < ARCH.z1) lvl = REACH[0];
    if (cx > FALLS.x0 && cx < FALLS.x1 && cz < ARCH.z0) { G[i] = FALLS.lip; KD[i] = KIND.rock; WET[i] = 1; return; }
    if (lvl >= 0) { G[i] = lvl; WET[i] = 1; }
  });
  for (const [sx, sz] of STEPS) for (let z = sz - 1; z < sz + 1; z++) for (let x = sx - 1; x < sx + 1; x++) { const i = I(x, z); G[i] = 1.5; KD[i] = KIND.rock; WET[i] = 0; L.SKIP[i] = 1; }
  LAND.paths(L, PATHS);
  LAND.ramps(L, RAMPS);

  /* ---------------- where Pip can stand ---------------- */
  LAND.walk(L);
  LAND.deck(L, ARCH.x0, ARCH.z0, ARCH.x1, ARCH.z1, ARCH.top);        // the top of the arch is part of the rim path
  LAND.deck(L, BRIDGE.x0, BRIDGE.z0, BRIDGE.x1, BRIDGE.z1, BRIDGE.top);
  LAND.block(L, (cx, cz) => cx > MILL.x0 && cx < MILL.x1 && cz > MILL.z0 && cz < MILL.z1);
  LAND.block(L, (cx, cz) => Math.abs(cx - WHEEL.x) < WHEEL.r && cz > MILL.z1 && cz < MILL.z1 + 2);
  const lift = LAND.lift(L, LIFT);
  // who lives here (before the trap check: the ferry joins the strand to the beach)
  const FOLKS = COVEKIT.folk(L, {
    odo: [68, 44, 70.5, 52],                                   // at his mill, watching the ramp up from the bridge
    bramble: [56, 61.2, 56, 68],                               // resting on the stone bridge
    thornbugs: [[10, 37, 3.5], [15, 42, 2.4], [36, 66, 4.5], [31, 91, 3]],   // the side ledge (by the crank), the bridge terrace, the west beach
    snapclaws: [[20, 93.8, 0], [81, 86.5, 180], [92, 112, -90]],             // on the terrace path, the east beach, Hermit's Strand
    ferry: { a: [70.5, 94.3], b: [83.8, 116], via: [[76.5, 104.5]], landA: [70.5, 89], landB: [90, 116] }
  });
  GLIDE.stones(L, 'conch-cove');                                    // the sky stones (shared/glide.js)
  LAND.traps(L, { start: START });

  /* ---------------- the grey boxes ---------------- */
  function pieces() {
    const S = COVEKIT.sink(), K = COVEKIT, walkAt = (x, z) => WALK[I(Math.floor(x), Math.floor(z))];
    K.arch(S, ARCH); K.bridge(S, BRIDGE); K.mill(S, MILL);
    K.flume(S, [[60, 26.6, 13], [71.5, 21, 28], [71.5, 18.6, 42.6], [WHEEL.x + .5, WHEEL.y + WHEEL.r + 1, 42.6]], (x, z) => G[I(clamp(Math.floor(x), 0, W - 1), clamp(Math.floor(z), 0, D - 1))]);
    K.liftTower(S, LIFT);
    for (const [x, z] of CONCHS) K.conch(S, x, walkAt(x, z), z);
    for (const [x, z, on] of PINS) K.pin(S, x, on === 'roof' ? MILL.ridge : walkAt(x, z), z);
    K.stone(S, 33, G[I(33, 24)], 23.5, 35, G[I(33, 24)] + 1.6, 25);   // the shell-mark rock by the pool
    return K.piecesMesh(S);
  }
  const TYPE = { name: 'Conch Cove', fog: 0xbfcbe4, sky: 0x8fd0f0, tint: 0xffffff, base: 'g' };
  const built = {};
  function build(room) {
    const pm = pieces(), pl = COVEKIT.plants(L, ROUTE); built.plants = pl;
    return LAND.room(L, { bed: 'amb_seaside',   // sound: the sea; the Great Arch's waterfall
      sounds: [{ k: 'spot_waterfall', x: (FALLS.x0 + FALLS.x1) / 2, y: FALLS.lip - 6, z: ARCH.z1 + 3, ref: 6, max: 50 }],
      solids: pl.solids, foes: FOLKS.foes, npcs: FOLKS.npcs, id: 'conch-cove', name: 'Conch Cove', type: TYPE, start: room.start || START, exits: [{ side: 'w', at: 103, w: 6 }],
      forest: { kinds: [['makeCoconutPalm', 1.5], ['makeYoungPalm', 1.6], ['makeLeaningPalm', 1.5]] },
      add: [pm, ...pl.meshes, COVEKIT.falls(FALLS, ARCH, REACH[0]), COVEKIT.wheel({ ...WHEEL })], grounds: [pm] });
  }
  LAND.register('conch-cove', build);
  return {
    id: 'conch-cove', name: 'Conch Cove', subtitle: 'Level 0 · folk',
    textures: ['thornbug', 'flora'],   // groups made by shared code (the foes, the instanced rocks); levels/build.py finds the rest
    room: () => ({ level: 'conch-cove', format: 'pip-room', version: 1, id: 'conch-cove', name: 'Conch Cove', type: 'clover_meadow', size: [W, D], start: { ...START } }),
    update: (dt, Wd) => { LAND.update(L, dt, Wd); PLANTS.update(LAND.TIME.value); },
    get plants() { return built.plants; },
    VIEWS: { postcard: { pos: [10, 30, 140], look: [52, 20, 14], fov: 40 }, top: { pos: [48, 230, 66], look: [48, 0, 64], fov: 40, up: [0, 0, -1] } },
    // for the tests
    L, W, D, G, WALK, WET, KD, KIND, FOLKS, TRAP: L.TRAP, BACK: L.BACK, ROUTE, START, CONCHS, PINS, ARCH, MILL, LIFT, BRIDGE, lift,
    surfCell: (x, z) => LAND.surf(L, x, z), isWater: (x, z) => LAND.isWater(L, x, z), trapAt: (x, z) => LAND.trapAt(L, x, z), trapPatches: () => LAND.trapPatches(L)
  };
})();
