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
    [[124, 152], [180, 152], [192.5, 149.5]], [[60.5, 240], [60.5, 250]]];
  // the way Pip walks from the bluff to the top of the arch (also the walk-time test)
  const ROUTE = [[16, 276], [24.5, 252], [24.5, 240], [36.5, 240], [36.5, 228], [70.5, 214], [70.5, 206], [70.5, 194], [40.5, 176], [40.5, 170], [40.5, 158],
    [100, 152], [124, 152], [180, 152], [192.5, 149.5], 'lift', [198, 149.5], [205, 149.5], [205, 5.5], [108, 5.5], [108, 9]];
  const CONCHS = [[34, 262], [126, 149], [126, 8]];                      // bluff, bridge, arch
  const PINS = [[8, 268], [140, 134, 'roof'], [108, 9]];                 // bluff, mill roof, top of the arch
  const STEPS = [[172, 240], [176, 246], [179, 252]];                   // stepping blocks; the strand is 19 m beyond the last (a running double jump plus a dash is 15.5): the ferry's secret
  const START = { x: 16, z: 276, face: 0 };

  /* ---------------- shape the grid ---------------- */
  const band = (cx, cz) => { let b = 0; for (let k = 0; k < BANDS.length; k++) if (cz > BANDS[k] + wob(cx, k)) b = k + 1; return b; };
  each((x, z, cx, cz, i) => {
    if (!inPoly(cx, cz, COVE_FLOOR)) return;
    FLOOR[i] = 1;
    const b = band(cx, cz), east = cx > lineX(cz, RIVER);
    let h = b === 6 ? 3 : REACH[b] + 4, k = b === 6 ? KIND.beach : KIND.grass;
    if (east && b === 3) k = KIND.yard;                                            // the mill shelf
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
  LAND.paths(L, PATHS);
  LAND.ramps(L, RAMPS);

  /* ---------------- where Pip can stand ---------------- */
  LAND.walk(L);
  LAND.deck(L, ARCH.x0, ARCH.z0, ARCH.x1, ARCH.z1, ARCH.top);
  LAND.deck(L, BRIDGE.x0, BRIDGE.z0, BRIDGE.x1, BRIDGE.z1, BRIDGE.top);
  LAND.deck(L, PLANKS.x0, PLANKS.z0, PLANKS.x1, PLANKS.z1, PLANKS.top);
  LAND.block(L, (cx, cz) => cx > MILL.x0 && cx < MILL.x1 && cz > MILL.z0 && cz < MILL.z1);
  LAND.block(L, (cx, cz) => Math.abs(cx - WHEEL.x) < WHEEL.r && cz > MILL.z1 && cz < MILL.z1 + 2);
  const lift = LAND.lift(L, LIFT);
  // who lives here (before the trap check: the ferry is the one way to Hermit's Strand)
  const FOLKS = COVEKIT.folk(L, {
    odo: [147.5, 144, 140, 152],                               // at his mill, watching the way in from the bridge
    bramble: [112, 153.2, 112, 160],                           // resting on the stone bridge
    thornbugs: [[40, 75, 5], [60, 95, 5], [45, 108, 4],        // the highlands (where the sluice crank will be)
                [60, 182, 6], [85, 188, 5], [45, 215, 6], [90, 215, 5]],   // the terraces
    snapclaws: [[40.5, 174, 0], [80, 243, 0], [170, 226, 180], [208, 262, -90], [207, 280, -90]],   // on the terrace path, the beaches, the strand
    ferry: { a: [166.5, 235.3], b: [196.7, 262], via: [[186, 237.5], [195.5, 251]], landA: [166.5, 225], landB: [204, 262] }
  });
  LAND.traps(L, { start: START });

  /* ---------------- the grey boxes ---------------- */
  function pieces() {
    const S = COVEKIT.sink(), K = COVEKIT, walkAt = (x, z) => WALK[I(Math.floor(x), Math.floor(z))], gAt = (x, z) => G[I(clamp(Math.floor(x), 0, W - 1), clamp(Math.floor(z), 0, D - 1))];
    K.arch(S, ARCH); K.bridge(S, BRIDGE); K.mill(S, MILL);
    K.planks(S, { ...PLANKS, foot: REACH[1] - 1.6 });   // the high plank bridge
    K.flume(S, [[118, 25, 82], [150, 24, 110], [150, 23.2, 143], [WHEEL.x + .5, WHEEL.y + WHEEL.r + 1, 143]], gAt);
    K.liftTower(S, LIFT);
    for (const [x, z] of CONCHS) K.conch(S, x, walkAt(x, z), z);
    for (const [x, z, on] of PINS) K.pin(S, x, on === 'roof' ? MILL.ridge : walkAt(x, z), z);
    K.stone(S, 86, gAt(86, 31), 30, 88, gAt(86, 31) + 1.6, 31.5);   // the shell-mark rock by the pool
    return K.piecesMesh(S);
  }
  const TYPE = { name: 'Conch Cove Extended', fog: 0xbfcbe4, sky: 0x8fd0f0, tint: 0xffffff, base: 'g' };
  const built = {};
  function build(room) {
    const pm = pieces(), pl = COVEKIT.plants(L, ROUTE); built.plants = pl;
    return LAND.room(L, { solids: pl.solids, foes: FOLKS.foes, npcs: FOLKS.npcs, journey: 'cove', id: 'conch-cove-1', name: 'Conch Cove Extended', type: TYPE, start: room.start || START, exits: [{ side: 'w', at: 262, w: 6 }],
      add: [pm, ...pl.meshes, COVEKIT.falls(FALLS, ARCH, REACH[0]), COVEKIT.wheel({ ...WHEEL })], grounds: [pm] });
  }
  LAND.register('conch-cove-1', build);
  return {
    id: 'conch-cove-1', name: 'Conch Cove Extended', subtitle: 'Level 1 · folk',
    textures: ['thornbug', 'flora'],   // groups made by shared code (the foes, the instanced rocks); levels/build.py finds the rest
    room: () => ({ level: 'conch-cove-1', format: 'pip-room', version: 1, id: 'conch-cove-1', name: 'Conch Cove Extended', type: 'clover_meadow', size: [W, D], start: { ...START } }),
    update: (dt, Wd) => { LAND.update(L, dt, Wd); PLANTS.update(LAND.TIME.value); },
    get plants() { return built.plants; },
    VIEWS: { postcard: { pos: [30, 62, 316], look: [118, 32, 60], fov: 40, hazeNear: 150, hazeFar: 800 }, top: { pos: [108, 470, 140], look: [108, 0, 144], fov: 40, up: [0, 0, -1] } },
    L, W, D, G, WALK, WET, KD, KIND, FOLKS, TRAP: L.TRAP, BACK: L.BACK, ROUTE, START, CONCHS, PINS, ARCH, MILL, LIFT, BRIDGE, lift,
    surfCell: (x, z) => LAND.surf(L, x, z), isWater: (x, z) => LAND.isWater(L, x, z), trapAt: (x, z) => LAND.trapAt(L, x, z), trapPatches: () => LAND.trapPatches(L)
  };
})();
