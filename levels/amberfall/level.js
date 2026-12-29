/* ======================= levels/amberfall/level.js =======================
   Amberfall, LEVEL 4 (the plan's "Level 5. Amberfall"): a golden cathedral of giant trees. Heights.
   320 x 384 m, ten times Conch Cove (Level 0). Christopher, Dec 1 2026: "10 times larger", with "interesting
   other types of things as well as being populated". He picked all seven extras: canopy walkways, the ravine
   waterfall, the beaver dam pond, the ranger's lookout, the hollow-log tunnel, the mushroom-ring glade and the
   burnt clearing.

   The land climbs away from the start, south to north:
   - South wood (4 m): in from Mirrormere beside the beaver dam pond; the hollow-log tunnel; ramps up.
   - Middle wood (10 m): the bramble maze (Bramblehog dens, smashable walls, a giant trunk at its heart), the
     mushroom-ring glade to the west (its caps step up to a canopy ring), the burnt clearing and gate to the east.
   - The ravine across the whole level: floor 2 m, a creek, the waterfall down its north wall, the far ledge.
     The fallen giant log is the main way across.
   - North wood (22 m): the Great Amber Tree (fungus spiral to 40 m, the hollow trunk to 48 m, three rope
     bridges to the crown at 62 m), the ranger's lookout (a pulley lift to 56 m), the updraft exit north.
   - The canopy: ring platforms round giant trunks and rope bridges between them, a second layer from the
     south wood over the maze and the ravine to the Great Tree's bridges (levels/upper-kit.js).
   - Old Rootback walks a loop with three stops, 8 m up: under the far ledge, under the Great Tree's lowest
     branch, at a hidden hollow in a giant trunk. He kneels at each stop (a double jump gets on). Stand by a
     stop and he hurries over, like calling a lift. */
const LEVEL = (() => {
  const { KIND, clamp, inPoly, lineDist, wob, h1 } = LAND;
  const W = 320, D = 384;
  const L = LAND.create(W, D), { G, KD, WET, FLOOR, WALK, SKIP } = L, U = UPPER.create(L);
  const I = (x, z) => z * W + x, each = fn => LAND.each(L, fn), BLOCK = LAND.BLOCK;
  const deg = Math.PI / 180, ang = (o, a, r) => [o.x + Math.cos(a * deg) * r, o.z + Math.sin(a * deg) * r];
  // the forest floor: Christopher's grass tile tinted amber (fallen leaves); ash for the burnt clearing
  const LITTER = LAND.LOOK.length; LAND.LOOK.push({ top: [LAND.TILE.leaves, 0xffe2b8, 3.4], side: [LAND.TILE.block, 0xf2dcc4, 4], lip: true });   // his autumn leaves
  const ASH = LAND.LOOK.length; LAND.LOOK.push({ top: [LAND.TILE.dirt, 0x847468, 4], side: [LAND.TILE.dirt, 0x6e6058, 4] });

  /* ---------------- the plan, in metres ---------------- */
  const SOUTH = 4, MID = 10, NORTH = 22, RAV = 2, CREEK = 1;
  const SHELL = 6.4;                                                   // Old Rootback's shell top above the ground: his three stops' secrets sit this high
  const ravC = x => 166 + 6 * Math.sin(x * .02);                       // the ravine's middle line
  const nEdge = x => ravC(x) - 14 + wob(x, 7), sEdge = x => ravC(x) + 14 + wob(x, 8), sWood = x => 290 + wob(x, 3);
  const ravFloor = x => x < 60 ? RAV + (60 - x) / 50 * 8 : x > 270 ? RAV + (x - 270) / 50 * 8 : RAV;   // the ravine's ends slope up to the middle wood
  const zone = (cx, cz) => cz < nEdge(cx) ? 'n' : cz < sEdge(cx) ? 'r' : cz < sWood(cx) ? 'm' : 's';
  const inFloor = (cx, cz) => (cx > 7 + wob(cz, 1) && cx < W - 7 - wob(cz, 2) && cz > 7 + wob(cx, 4) && cz < D - 7 - wob(cx, 5))
    || (cz > D - 10 && Math.abs(cx - 62) < 4) || (cx > W - 10 && Math.abs(cz - 265) < 5) || (cz < 10 && Math.abs(cx - 150) < 5);
  const START = { x: 62, z: 378, face: 0 };
  const EXITS = [{ side: 's', at: 62, w: 6 }, { side: 'e', at: 265, w: 8 }, { side: 'n', at: 150, w: 8 }];   // Mirrormere, Bramblewick, the updraft to Galecrest

  // water
  const POND = [[16, 314], [60, 310], [96, 318], [100, 340], [92, 362], [16, 362], [12, 340]], POND_Y = 2.5;
  const DAM = { x0: 14, x1: 92, z0: 361, z1: 366, y: 3.6 }, NOTCH = { x0: 48, x1: 52 };
  const LODGE = { x: 40, z: 336, r: 6, y: 5.5 }, LOGS = [[42, 318], [41, 324]];
  const BROOK_M = [[24, 256], [28, 275], [32, 293]], BROOK_S = [[32, 293], [36, 313]];
  const SPRING = { x: 95, z: 100, r: 6 }, STREAM_X = 95, FALLS_X = 95;
  const POOL = { x: 95, r: 7 };                                           // the plunge pool, at the foot of the falls

  // the Great Amber Tree and the trunks of the climb
  const GAT = { x: 150, z: 70, r: 14, floor: NORTH, crownY: 62, deckR: 18 };
  const TR = { x: 162, z: 114, r: 7, ring: 50, top: 58 }, TW = { x: 75, z: 95, r: 7, ring: 56, top: 62 };
  const TH = { x: 250, z: 100, r: 7, hollow: NORTH + SHELL };            // the hidden hollow (Rootback's third stop)
  // the canopy trunks: rings at these heights
  const C1 = { x: 190, z: 335, r: 7, ring: 26 }, C2 = { x: 178, z: 242, r: 7, ring: 28 }, C3 = { x: 215, z: 192, r: 7, ring: 30 }, C5 = { x: 68, z: 245, r: 7, ring: 28 };
  // giant trunks for the forest (r 6), and burnt stumps in the clearing
  const TRUNKS = [[285, 345], [240, 330], [290, 60], [215, 28], [100, 30], [290, 196], [30, 205], [110, 130], [255, 50], [30, 125], [130, 365]].map(([x, z]) => ({ x, z, r: 6 }));
  TRUNKS[7].pale = true;                                                  // secret 3: the paler patch on one trunk
  const STUMPS = [[280, 250, 4, 9], [302, 282, 3, 6], [272, 280, 3.5, 12]];
  const TOWER = { x0: 30, x1: 40, z0: 35, z1: 45, floor: NORTH, top: 56 };
  const LIFT = { x0: 33, x1: 37, z0: 45, z1: 48, low: NORTH, high: TOWER.top, speed: 4 };
  const LOG = { x0: 108, x1: 160, z0: 318, z1: 326, floor: SOUTH, top: 10 };
  const LEDGE = { x0: 230, x1: 252, y: RAV + SHELL }, HEDGE = { x0: 226, x1: 256 };
  const SLEEP = { x: 140, z: 118, yaw: 90 };                              // where Old Rootback sleeps as a hill, across the path to the Great Tree
  // the beaver pond's way to the lodge: a jetty, a moored log raft, big lily pads to hop
  const JETTY = { x0: 92.5, x1: 98.6, z0: 328.7, z1: 331.3 }, RAFT = { x: 89.5, z: 330 }, PADS = [[83, 330.8], [77.5, 331.6], [72, 332.4], [66.5, 333.2], [61, 334], [55.5, 334.8], [50, 335.4]];
  const GLADE = { x: C5.x, z: C5.z, R: 16.5, cap: 3.2 };
  const CAPS = Array.from({ length: 12 }, (_, k) => ({ a: k * 30, y: k <= 8 ? MID + 2 + 2 * k : MID + [3, 5, 3][k - 9] }));
  const BURNT = { x0: 262, z0: 238, z1: 290 };

  // the bramble maze: 12 x 8 cells of 10 m, walls 2 m thick; the four cells round C2 are its thicket
  const MZ = { x: 118, z: 202, n: 12, m: 8, s: 10 };
  const RAMPS = [                            // 6 to 8 m wide: easy to stay on with a thumbstick
    [[60.5, 304], [60.5, 286], 4, 10, 8],      // south wood up to the middle wood: west, by the glade
    [[150.5, 308], [150.5, 288], 4, 10, 8],    // the main ramp, to the maze
    [[250.5, 308], [250.5, 288], 4, 10, 8],    // east
    [[150.5, 342], [150.5, 327.2], 4, 10, 6],  // the root plate onto the hollow log's back
    [[262, 151], [304, 130], 2, 22, 12],    // Rootback's ramp up the ravine's north wall (walkable too)
    [[182, 128], [220, 152], 22, 2, 12]     // and his ramp down
  ];
  const PATHS = [[[62, 378], [100, 372], [110, 340], [105, 322]], [[163, 322], [166, 312], [150.5, 308]], [[133, 199], [130, 187]], [[130, 150], [130, 145], [SLEEP.x, SLEEP.z], [150, 87]],
    [[238, 267], [314, 265]], [[118, 247], [86, 247]], [[60.5, 286], [60.5, 268]], [[146, 6], [146, 52]]];

  /* ---------------- shape the grid ---------------- */
  each((x, z, cx, cz, i) => {
    if (!inFloor(cx, cz)) return;
    FLOOR[i] = 1;
    const zn = zone(cx, cz);
    let h = zn === 'n' ? NORTH : zn === 'r' ? ravFloor(cx) : zn === 'm' ? MID : SOUTH, k = zn === 'r' ? KIND.bank : LITTER;
    if (zn === 'm' && cx > BURNT.x0 && cz > BURNT.z0) k = ASH;
    if (zn === 'r' && cx > LEDGE.x0 && cx < LEDGE.x1 && cz < nEdge(cx) + 6) { h = LEDGE.y; k = KIND.ledge; }   // the far ledge: 6.4 m up the north wall (a double jump reaches 5.6)
    if (zn === 's' && inPoly(cx, cz, POND)) k = KIND.bank;
    G[i] = h; KD[i] = k;
  });
  const rimAt = (cx, cz) => (cz < 150 ? NORTH : cz < 290 ? MID : SOUTH) + 26;
  /* the way in: the walls round it are low and step back, so the first thing Pip sees is the pond and the wood beyond it. They
     are still walls: nobody climbs them (they are blocked below) */
  const nearIn = (cx, cz) => Math.hypot((cx - START.x) * .8, (cz - 384) * 1.1);
  LAND.walls(L, { rimAt, extra: (cx, cz, h) => { const d = nearIn(cx, cz); return d < 52 && cz > 330 ? Math.min(h, SOUTH + 3 + Math.floor(Math.max(0, d - 11 + wob(cx, 9)) / 6) * 2.5) : h; } });
  // water: the creek, the plunge pool, the stream and spring above the falls, the brook, the pond, the outflow
  each((x, z, cx, cz, i) => {
    if (!FLOOR[i]) return; const zn = zone(cx, cz); let lvl = -1;
    if (zn === 'r' && cx > 36 && cx < 266 && Math.abs(cz - ravC(cx)) < 2 && G[i] < 3) lvl = CREEK;
    if (zn === 'r' && Math.hypot(cx - POOL.x, cz - (nEdge(POOL.x) + 6)) < POOL.r) lvl = CREEK;
    if (zn === 'n' && ((Math.abs(cx - STREAM_X) < 2.5 && cz > SPRING.z) || Math.hypot(cx - SPRING.x, cz - SPRING.z) < SPRING.r)) lvl = NORTH - 1;
    if (zn === 'm' && lineDist(cx, cz, BROOK_M) < 1.8) lvl = MID - .6;
    if (zn === 's' && lineDist(cx, cz, BROOK_S) < 1.8) lvl = SOUTH - .6;
    if (zn === 's' && inPoly(cx, cz, POND)) lvl = POND_Y;
    if (cz > DAM.z0 && cz < DAM.z1 && cx > DAM.x0 && cx < DAM.x1) { G[i] = DAM.y; KD[i] = KIND.bank; lvl = cx > NOTCH.x0 && cx < NOTCH.x1 ? 1.6 : -1; }
    if (cz >= DAM.z1 && Math.abs(cx - 50) < 2.5) lvl = 1.2;
    if (lvl >= 0) { G[i] = lvl; WET[i] = 1; }
  });
  // the beaver lodge and the stepping logs to it: cut off on purpose (Pip jumps there; the check skips them)
  each((x, z, cx, cz, i) => {
    if (Math.hypot(cx - LODGE.x, cz - LODGE.z) < LODGE.r) { G[i] = LODGE.y; KD[i] = KIND.bank; WET[i] = 0; SKIP[i] = 1; }
    for (const [lx, lz] of LOGS) if (Math.abs(cx - lx) < 1.5 && Math.abs(cz - lz) < 1.5) { G[i] = 3.2; KD[i] = KIND.bank; WET[i] = 0; SKIP[i] = 1; }
  });
  LAND.paths(L, PATHS);
  LAND.ramps(L, RAMPS);

  /* ---------------- the bramble maze ----------------
     A maze carved from a fixed seed (the same every time), then ten extra openings so there's more than one way.
     VW[c][r]: the wall on the west side of cell (c, r); HW[c][r]: the wall on its north side. */
  const rng = (s => () => { s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; })(20261201);
  const VW = Array.from({ length: MZ.n + 1 }, () => Array(MZ.m).fill(1)), HW = Array.from({ length: MZ.n }, () => Array(MZ.m + 1).fill(1));
  const thicket = (c, r) => (c === 5 || c === 6) && (r === 3 || r === 4);
  const between = (c, r, dc, dr) => dc === 1 ? [VW, c + 1, r] : dc === -1 ? [VW, c, r] : dr === 1 ? [HW, c, r + 1] : [HW, c, r];
  const wallOf = (c, r, dc, dr) => { const [A, a, b] = between(c, r, dc, dr); return A[a][b]; }, setWall = (c, r, dc, dr, v) => { const [A, a, b] = between(c, r, dc, dr); A[a][b] = v; };
  const inMaze = (c, r) => c >= 0 && r >= 0 && c < MZ.n && r < MZ.m && !thicket(c, r);
  const DIRS = [[1, 0], [-1, 0], [0, 1], [0, -1]];
  { const seen = new Set(['3,7']), st = [[3, 7]];
    while (st.length) { const [c, r] = st[st.length - 1], nb = DIRS.filter(([dc, dr]) => inMaze(c + dc, r + dr) && !seen.has((c + dc) + ',' + (r + dr)));
      if (!nb.length) { st.pop(); continue; } const [dc, dr] = nb[Math.floor(rng() * nb.length)]; setWall(c, r, dc, dr, 0); seen.add((c + dc) + ',' + (r + dr)); st.push([c + dc, r + dr]); }
    for (let k = 0, made = 0; k < 200 && made < 10; k++) { const c = Math.floor(rng() * MZ.n), r = Math.floor(rng() * MZ.m), [dc, dr] = DIRS[Math.floor(rng() * 4)];
      if (inMaze(c, r) && inMaze(c + dc, r + dr) && wallOf(c, r, dc, dr)) { setWall(c, r, dc, dr, 0); made++; } }
    HW[3][MZ.m] = 0; HW[1][0] = 0; VW[0][4] = 0; VW[MZ.n][6] = 0;           // ways in: south (the ramp), north (to the log bridge), west (the glade), east (the clearing)
  }
  const cellC = (c, r) => [MZ.x + c * MZ.s + 5, MZ.z + r * MZ.s + 5];
  const open = (c, r, dc, dr) => inMaze(c + dc, r + dr) && !wallOf(c, r, dc, dr);
  function mazeBfs(from) { const dist = new Map([[from.join(), 0]]), prev = new Map(), q = [from];
    for (let h = 0; h < q.length; h++) { const [c, r] = q[h]; for (const [dc, dr] of DIRS) if (open(c, r, dc, dr)) { const k = (c + dc) + ',' + (r + dr); if (!dist.has(k)) { dist.set(k, dist.get(c + ',' + r) + 1); prev.set(k, [c, r]); q.push([c + dc, r + dr]); } } }
    return { dist, prev }; }
  const MPATH = (() => { const { prev } = mazeBfs([3, 7]), p = [[1, 0]]; while (p[0].join() !== '3,7') p.unshift(prev.get(p[0].join())); return p; })();
  const onPath = new Set(MPATH.map(p => p.join()));
  // Bramblehog dens in the two dead ends farthest from the way through; three walls a charge can smash, and one double
  const DENS = [], SMASH = [];
  { const fromPath = new Map(); const q = MPATH.map(p => (fromPath.set(p.join(), 0), p));
    for (let h = 0; h < q.length; h++) { const [c, r] = q[h]; for (const [dc, dr] of DIRS) if (open(c, r, dc, dr)) { const k = (c + dc) + ',' + (r + dr); if (!fromPath.has(k)) { fromPath.set(k, fromPath.get(c + ',' + r) + 1); q.push([c + dc, r + dr]); } } }
    const ends = []; for (let c = 0; c < MZ.n; c++) for (let r = 0; r < MZ.m; r++) if (inMaze(c, r) && !onPath.has(c + ',' + r) && DIRS.filter(([dc, dr]) => open(c, r, dc, dr)).length === 1) ends.push([c, r, fromPath.get(c + ',' + r) || 0]);
    ends.sort((a, b) => b[2] - a[2]);
    for (const [c, r] of ends.slice(0, 2)) { const [dc, dr] = DIRS.find(d => open(c, r, ...d)); DENS.push({ c, r, back: [-dc, -dr] }); }
    // smashable: a wall between a dead end (not a den) and the way through, so a charge opens a shortcut to its treasure
    // (first choice: next to the way through; else next to any other cell)
    const pockets = ends.slice(2), used = new Set();
    for (const near of [true, false]) for (const [c, r] of pockets) { if (SMASH.length >= 3 || used.has(c + ',' + r)) continue;
      for (const [dc, dr] of DIRS) if (inMaze(c + dc, r + dr) && wallOf(c, r, dc, dr) && (!near || onPath.has((c + dc) + ',' + (r + dr)))) { SMASH.push({ c, r, dc, dr }); used.add(c + ',' + r); break; } }
    // the double: from the way through, two walls in a row into a dead end (its chest sits behind both)
    for (const [c, r] of [...pockets.filter(([c, r]) => !used.has(c + ',' + r)), ...DENS.map(d => [d.c, d.r])]) { if (SMASH.some(s => s.two)) break;
      for (const [dc, dr] of DIRS) { const c1 = c + dc, r1 = r + dr, c2 = c + 2 * dc, r2 = r + 2 * dr;
        if (inMaze(c1, r1) && inMaze(c2, r2) && wallOf(c, r, dc, dr) && wallOf(c1, r1, dc, dr)) { SMASH.push({ c, r, dc, dr, two: true }, { c: c1, r: r1, dc, dr, two: true }); used.add(c + ',' + r); break; } } }
  }
  const isSmash = (A, a, b) => SMASH.some(s => { const [B, x, y] = between(s.c, s.r, s.dc, s.dr); return B === A && x === a && y === b; });
  const WALLS = [];                                                      // [x0, z0, x1, z1, smash]
  for (let c = 0; c <= MZ.n; c++) for (let r = 0; r < MZ.m; r++) if (VW[c][r]) { const X = MZ.x + c * MZ.s, Z = MZ.z + r * MZ.s; WALLS.push([X - 1, Z - 1, X + 1, Z + MZ.s + 1, isSmash(VW, c, r)]); }
  for (let c = 0; c < MZ.n; c++) for (let r = 0; r <= MZ.m; r++) if (HW[c][r]) { const X = MZ.x + c * MZ.s, Z = MZ.z + r * MZ.s; WALLS.push([X - 1, Z - 1, X + MZ.s + 1, Z + 1, isSmash(HW, c, r)]); }
  const THICKET = [MZ.x + 5 * MZ.s - 1, MZ.z + 3 * MZ.s - 1, MZ.x + 7 * MZ.s + 1, MZ.z + 5 * MZ.s + 1];

  /* ---------------- where Pip can stand ---------------- */
  LAND.walk(L);
  LAND.deck(L, NOTCH.x0 - 1, DAM.z0 - 1, NOTCH.x1 + 1, DAM.z1 + 1, DAM.y + .2);                       // a plank over the dam's notch
  LAND.deck(L, 30, 299, 39, 303, SOUTH + .2);                                                          // a footbridge over the brook
  LAND.deck(L, STREAM_X - 3.5, 139, STREAM_X + 3.5, 142, NORTH + .3);                                  // and over the stream
  for (const x of [176, 226]) LAND.deck(L, x, ravC(x) - 3, x + 4, ravC(x) + 3, RAV - .1);             // ford stones over the creek
  LAND.deck(L, JETTY.x0, JETTY.z0, JETTY.x1, JETTY.z1, SOUTH);                                          // the beaver pond's jetty
  LAND.deck(L, RAFT.x - 1.4, RAFT.z - 1.5, RAFT.x + 1.4, RAFT.z + 1.5, POND_Y + .46);                     // the log raft moored at its end
  for (const [x, z] of PADS) LAND.deck(L, x - 1.2, z - 1.2, x + 1.2, z + 1.2, POND_Y + .17);              // big lily pads, a hop apart, out to the lodge
  each((x, z, cx, cz, i) => { if ((Math.abs(cx - RAFT.x) < 1.4 && Math.abs(cz - RAFT.z) < 1.5) || PADS.some(([px, pz]) => Math.abs(cx - px) < 1.2 && Math.abs(cz - pz) < 1.2)) SKIP[i] = 1; });   // cut off on purpose, like the lodge
  each((x, z, cx, cz, i) => { if (!FLOOR[i] && nearIn(cx, cz) < 62 && cz > 325) WALK[i] = BLOCK; });                 // the low walls round the way in
  const blk = (x0, z0, x1, z1) => { for (let z = Math.max(0, Math.floor(z0)); z < Math.min(D, Math.ceil(z1)); z++) for (let x = Math.max(0, Math.floor(x0)); x < Math.min(W, Math.ceil(x1)); x++) WALK[I(x, z)] = BLOCK; };
  const blkR = (cx, cz, r) => { for (let z = Math.floor(cz - r); z <= cz + r; z++) for (let x = Math.floor(cx - r); x <= cx + r; x++) if (x >= 0 && z >= 0 && x < W && z < D && Math.hypot(x + .5 - cx, z + .5 - cz) < r) WALK[I(x, z)] = BLOCK; };
  for (const t of [GAT, TR, TW, TH, C1, C2, C3, C5, ...TRUNKS]) blkR(t.x, t.z, t.r);
  // a great root under the lowest branch, so nobody stands below the chest up there (a swing from below would reach it)
  each((x, z, cx, cz, i) => { const d = Math.hypot(cx - GAT.x, cz - GAT.z), a = Math.atan2(cz - GAT.z, cx - GAT.x) / deg; if (d < GAT.r + 5.5 && Math.abs(a - 50) < 13) WALK[i] = BLOCK; });
  for (const [x, z, r] of STUMPS) blkR(x, z, r);
  for (const [x0, z0, x1, z1, sm] of WALLS) if (!sm) blk(x0, z0, x1, z1);                           // (the smashable ones are cracks: solid until broken)
  blk(...THICKET);
  for (const d of DENS) { const [x, z] = cellC(d.c, d.r); blkR(x + d.back[0] * 2, z + d.back[1] * 2, 3); }
  blk(LOG.x0, LOG.z0, LOG.x1, LOG.z0 + 2); blk(LOG.x0, LOG.z1 - 2, LOG.x1, LOG.z1);                  // the hollow log's sides
  each((x, z, cx, cz, i) => { if (zone(cx, cz) === 'n' && cx > HEDGE.x0 && cx < HEDGE.x1 && cz >= nEdge(cx) - 4) WALK[i] = BLOCK; });   // brambles along the lip above the far ledge
  for (const k of CAPS.keys()) { const [x, z] = ang(GLADE, CAPS[k].a, GLADE.R); blkR(x, z, 1.3); }    // mushroom stems
  blk(316, 259, 318, 261); blk(316, 269, 318, 271);                                                    // the burnt gate's posts
  each((x, z, cx, cz, i) => { if (cx > TOWER.x0 && cx < TOWER.x1 && cz > TOWER.z0 && cz < TOWER.z1) WALK[i] = TOWER.top; });   // the lookout: stand on top
  const lift = LAND.lift(L, LIFT);

  /* ---------------- the upper layers ---------------- */
  const sq = (o, a, r, h, half = 8, r0 = 9.5, r1 = 14.5) => UPPER.paint(U, o.x - r1, o.z - r1, o.x + r1, o.z + r1, (x, z) => {
    const d = Math.hypot(x - o.x, z - o.z), b = Math.atan2(z - o.z, x - o.x) / deg, da = Math.abs(((b - a) % 360 + 540) % 360 - 180); return d >= r0 && d < r1 && da < half ? h : null; });
  // the Great Amber Tree: the fungus spiral (south, round by west and north to east), the hollow, the doors, the lowest branch, the crown
  const gatSpiral = UPPER.spiral(U, GAT.x, GAT.z, GAT.r, GAT.r + 3.5, 90, 300, NORTH, 40);
  const gatInner = UPPER.spiral(U, GAT.x, GAT.z, 6, 10, 30, -315, 40, 48);
  sq(GAT, 30, 0, 40, 8, 5.5); sq(GAT, 75, 0, 48, 8, 5.5);            // the doors, and a landing just inside each
  const BRANCH = { a: ang(GAT, 50, GAT.r - .5), b: ang(GAT, 50, 28.5), y: NORTH + SHELL };
  UPPER.line(U, BRANCH.a, BRANCH.b, BRANCH.y, BRANCH.y, 3);
  UPPER.ring(U, GAT.x, GAT.z, 0, GAT.deckR, GAT.crownY);
  // rings round trunks
  for (const t of [TR, TW, C2, C3, C5]) UPPER.ring(U, t.x, t.z, t.r, t.r + 3.5, t.ring);
  // C1's spiral goes round twice (gentle enough to run up), and its ring stops where the spiral's top turn comes up under it
  UPPER.ring(U, C1.x, C1.z, C1.r, C1.r + 3.5, C1.ring, a => a > -19 && a < 60);
  const c1Spiral = UPPER.spiral(U, C1.x, C1.z, C1.r, C1.r + 3.5, 90, 690, SOUTH, C1.ring);
  // rope bridges: each from one ring (or door) to the next
  const toward = (o, p, r) => { const dx = p.x - o.x, dz = p.z - o.z, l = Math.hypot(dx, dz); return [o.x + dx / l * r, o.z + dz / l * r]; };
  const BRIDGES = [
    { name: 'bridge 1', a: ang(GAT, 75, 13), b: toward(TR, GAT, 9), h0: 48, h1: TR.ring, sag: .4 },
    { name: 'bridge 2 (the middle bridge)', a: toward(TR, TW, 9), b: toward(TW, TR, 9), h0: TR.ring, h1: TW.ring, sag: 1.6 },
    { name: 'bridge 3', a: toward(TW, GAT, 9), b: toward(GAT, TW, 16.5), h0: TW.ring, h1: GAT.crownY, sag: .8 },
    { name: 'canopy C1-C2', a: toward(C1, C2, 9), b: toward(C2, C1, 9), h0: C1.ring, h1: C2.ring, sag: 2 },
    { name: 'canopy C2-C3', a: toward(C2, C3, 9), b: toward(C3, C2, 9), h0: C2.ring, h1: C3.ring, sag: 1.2 },
    { name: 'canopy C3-TR (over the ravine)', a: toward(C3, TR, 9), b: toward(TR, C3, 9), h0: C3.ring, h1: TR.ring, sag: 0 },
    { name: 'canopy C2-C5 (to the glade)', a: toward(C2, C5, 9), b: toward(C5, C2, 9), h0: C2.ring, h1: C5.ring, sag: 2 }
  ];
  for (const b of BRIDGES) b.hAt = UPPER.line(U, b.a, b.b, b.h0, b.h1, 3.2, b.sag);
  // the fallen giant log over the ravine, sloping from the middle wood up to the north wood
  const LOGB = { a: [130, sEdge(130) + 3], b: [130, nEdge(130) - 3], h0: MID, h1: NORTH };
  LOGB.hAt = UPPER.line(U, LOGB.a, LOGB.b, LOGB.h0, LOGB.h1, 6.5);
  // the hollow log's back; the hidden hollow in TH (and the lip of fungus in front of it); the mushroom caps
  UPPER.paint(U, LOG.x0, LOG.z0, LOG.x1, LOG.z1, () => LOG.top);
  UPPER.paint(U, TH.x - TH.r - 2, TH.z - 2, TH.x - TH.r + 3, TH.z + 2, () => TH.hollow);
  for (const c of CAPS) { const [x, z] = ang(GLADE, c.a, GLADE.R); UPPER.paint(U, x - 4, z - 4, x + 4, z + 4, (px, pz) => Math.hypot(px - x, pz - z) < GLADE.cap ? c.y : null); }

  /* ---------------- Old Rootback: a moving floor ----------------
     Built for riding (levels/giant-kit.js): 11 m across, his shell top 6.4 m up and flat, an oak on his back.
     He starts ASLEEP as a mossy hill across the path to the Great Tree, sunk so his shell is 2.6 m up (one jump).
     Standing on him with the Conch Horn blows it (amber.rootbackAwake): the hill stands up, and three Bramblehogs are
     on his shell. He stays put, kneeling, until they're chased off (amber.hogsChased); then he walks over to his round.
     His round: this loop (x, z, the ground under him) at 3 m/s, stopping at three places. At a stop he stands 4 s with
     his shell 6.4 m up (step off), then kneels 7 s with it 3.4 m up (a double jump gets on), then walks on. Stand still
     near a stop for a second and he hurries there (9 m/s), skipping the others. */
  const RB = { r: 5.5, s: 0, path: [
    [241, 157.5, RAV, 'ledge'], [256, 157, RAV], [262, 151, RAV], [304, 130, NORTH], [292, 116, NORTH], [262, 118, NORTH], [236, 114, NORTH],
    [236.5, 100, NORTH, 'hollow'], [...ang(GAT, 50, 33), NORTH, 'branch'], [188, 110, NORTH], [182, 128, NORTH], [220, 152, RAV], [230, 157, RAV]],
    join: [[SLEEP.x, SLEEP.z], [150, 140], [182, 128]], joinAt: 10 };            // from his bed to his round (which he joins at the top of his ramp down)
  const polyLen = pts => { let s = 0; const seg = pts.map((p, k) => { const q = pts[(k + 1) % pts.length], l = Math.hypot(q[0] - p[0], q[1] - p[1]); const o = { s, l }; s += l; return o; }); return { seg, len: s }; };
  Object.assign(RB, polyLen(RB.path));
  RB.stops = RB.path.map((p, k) => p[3] ? { name: p[3], s: RB.seg[k].s, x: p[0], z: p[1] } : null).filter(Boolean);
  const rbAt = s => {
    s = ((s % RB.len) + RB.len) % RB.len; let k = 0; while (k < RB.seg.length - 1 && s >= RB.seg[k + 1].s) k++;
    const p = RB.path[k], q = RB.path[(k + 1) % RB.path.length], t = (s - RB.seg[k].s) / RB.seg[k].l;
    return { x: p[0] + (q[0] - p[0]) * t, z: p[1] + (q[1] - p[1]) * t, g: p[2] + (q[2] - p[2]) * t, yaw: Math.atan2(q[0] - p[0], q[1] - p[1]) };
  };
  // where he is in the story (from the journey's flags, as the level loads): asleep, grumpy (awake, hogs on his back), or on his round
  const rbState = () => typeof J === 'undefined' ? 'round' : !J.has('amber.rootbackAwake') ? 'asleep' : !J.has('amber.hogsChased') ? 'grumpy' : 'round';
  Object.assign(RB, { state: rbState(), mode: 'stand', t: 0, kneel: 0, call: -1, at: 0, still: 0, mesh: null, carried: false, sink: 0, js: 0, moving: false });
  if (RB.state === 'round') Object.assign(RB, (({ x, z, g, yaw }) => ({ x, z, g, yaw }))(rbAt(0)));
  else Object.assign(RB, { x: SLEEP.x, z: SLEEP.z, g: NORTH, yaw: SLEEP.yaw * deg, sink: RB.state === 'asleep' ? 3.8 : 3, mode: 'bed' });
  RB.y = RB.g + SHELL - RB.sink - 3 * RB.kneel;
  // his oak, on his back behind his right shoulder (where giant-kit.js plants it): solid on the shell
  const OAK = { x: 1.6, z: -2.9, r: 1.7 };
  const oakAt = () => { const c = Math.cos(RB.yaw), s = Math.sin(RB.yaw); return [RB.x + OAK.x * c + OAK.z * s, RB.z - OAK.x * s + OAK.z * c]; };
  U.movers.push({ at(x, z, y) {
    const d = Math.hypot(x - RB.x, z - RB.z); if (d > RB.r) return null; const sq = Number.isInteger(x) && Number.isInteger(z);   // (play.js asks for walls square by square; Pip's own spot is never lifted by one: he is pushed aside in rootback())
    const [ox, oz] = oakAt(); if (sq && Math.hypot(x - ox, z - oz) < OAK.r && y < RB.y + 5) return { h: RB.y + 6, wall: true };   // the oak's trunk
    if (y < RB.y - .5) return sq ? { h: RB.y, wall: true } : null;                          // his body, under the shell
    return { h: RB.y };
  } });
  const say0 = () => {}; let sayFn = say0;                                       // the toast, once a zone has handed it over
  function rootback(dt, Wd) {
    const p = Wd.pip.position, onRB = !Wd.air && !Wd.pop && Math.hypot(p.x - RB.x, p.z - RB.z) < RB.r && Math.abs(Wd.py - RB.y) < .8;
    const before = { x: RB.x, z: RB.z, yaw: RB.yaw }; RB.moving = false;
    if (RB.mode === 'bed') {                                                     // asleep or grumpy: in his bed
      const want = RB.state === 'asleep' ? 3.8 : 3; RB.sink += Math.max(-dt * 1.4, Math.min(dt * 1.4, want - RB.sink));   // he stands up slowly
      if (RB.state === 'round') { RB.mode = 'join'; RB.js = 0; }
    } else if (RB.mode === 'join') {                                             // walking from his bed to his round
      RB.sink = Math.max(0, RB.sink - dt * 1.5); const J2 = polyLen(RB.join.slice()), jl = J2.len - J2.seg[J2.seg.length - 1].l;
      RB.js += 3 * dt; let k = 0; while (k < RB.join.length - 2 && RB.js >= J2.seg[k + 1].s) k++;
      const a = RB.join[k], b = RB.join[k + 1], t = Math.min(1, (RB.js - J2.seg[k].s) / J2.seg[k].l);
      RB.x = a[0] + (b[0] - a[0]) * t; RB.z = a[1] + (b[1] - a[1]) * t; RB.g = NORTH; RB.moving = true;
      RB.yaw += Math.atan2(Math.sin(Math.atan2(b[0] - a[0], b[1] - a[1]) - RB.yaw), Math.cos(Math.atan2(b[0] - a[0], b[1] - a[1]) - RB.yaw)) * Math.min(1, dt * 2);
      if (RB.js >= jl) { RB.mode = 'walk'; RB.s = RB.seg[RB.joinAt].s; }
    } else {
      // calling: Pip standing still on the ground by a stop he isn't at
      const sp = Math.hypot(Wd.vel.x, Wd.vel.z), near = RB.stops.findIndex(st => Math.hypot(p.x - st.x, p.z - st.z) < 10);
      RB.still = !onRB && !Wd.air && sp < .3 && near >= 0 ? RB.still + dt : 0;
      if (RB.still > 1 && RB.call < 0 && !(RB.mode !== 'walk' && RB.at === near)) { RB.call = near; if (RB.mode === 'stand' || RB.mode === 'kneel') { RB.mode = 'rise'; RB.t = 0; } }
      if (RB.mode === 'walk') {
        const v = RB.call >= 0 ? 9 : 3, s0 = RB.s, s1 = s0 + v * dt;
        let hit = -1; RB.stops.forEach((st, k) => { if (hit >= 0 || (RB.call >= 0 && RB.call !== k)) return; for (const off of [0, RB.len]) if (st.s + off > s0 + 1e-6 && st.s + off <= s1) hit = k; });
        if (hit >= 0) { RB.s = RB.stops[hit].s; RB.mode = 'stand'; RB.t = 0; RB.at = hit; RB.call = -1; } else RB.s = s1 % RB.len;
        RB.moving = true;
      } else {
        RB.t += dt;
        if (RB.mode === 'stand' && RB.t > 4) { RB.mode = 'kneel'; RB.t = 0; }
        else if (RB.mode === 'kneel') { RB.kneel = Math.min(1, RB.t / 1.5); if (RB.t > 7) { RB.mode = 'rise'; RB.t = 0; } }
        else if (RB.mode === 'rise') { RB.kneel = Math.max(0, RB.kneel - dt / 1.5); if (RB.kneel <= 0) RB.mode = 'walk'; }
      }
      const a = rbAt(RB.s); RB.x = a.x; RB.z = a.z; RB.g = a.g;
      if (RB.mode === 'walk') RB.yaw += Math.atan2(Math.sin(a.yaw - RB.yaw), Math.cos(a.yaw - RB.yaw)) * Math.min(1, dt * 2);   // he turns as he walks
    }
    RB.y = RB.g + SHELL - RB.sink - 3 * RB.kneel;
    const dy = RB.yaw - before.yaw, moved = dy !== 0 || RB.x !== before.x || RB.z !== before.z;
    // carry Pip: move him with the shell, and turn him with it (a tap-to-walk is cancelled only while the shell moves)
    if (onRB && moved) { const ox = p.x - before.x, oz = p.z - before.z, c = Math.cos(-dy), s = Math.sin(-dy);
      p.x = RB.x + ox * c - oz * s; p.z = RB.z + ox * s + oz * c; Wd.pip.rotation.y += dy; Wd.target = null; }
    RB.carried = onRB;
    if (!Wd.pop && Wd.py < RB.y + 5) { const [ox, oz] = oakAt(), under = Wd.py < RB.y - .5, cx = under ? RB.x : ox, cz = under ? RB.z : oz, R = (under ? RB.r : OAK.r) + .35, dx = p.x - cx, dz = p.z - cz, dd = Math.hypot(dx, dz);
      if (dd < R && dd > 0) { p.x = cx + dx / dd * R; p.z = cz + dz / dd * R; } }   // his body and his oak are round and solid
    if (RB.mesh) { const m = RB.mesh; m.position.set(RB.x, RB.y - SHELL, RB.z); m.rotation.y = RB.yaw; m.userData.drop = RB.sink + 3 * RB.kneel; m.userData.headWant = RB.state === 'asleep' ? 1 : 0;
      m.userData.anim?.(m, LAND.TIME.value, RB.moving, dt); }
  }

  /* ---------------- no dead ends ---------------- */
  for (const i of [...Array(W * D).keys()].filter(i => SKIP[i])) U.skip.add(i);
  /* Christopher's other folk and giants (shared/cast.js): a great hollow stump in the south wood, close to the way in, and
     Callisto the hare, whose race runs once round it. */
  CAST.place(L, {
    ruins: [{ k: 'stump', x: 149, z: 360.5, y: SOUTH, s: .72, rot: -100 }], look: { tint: 0xffe2c0, leafA: 0xa85a14, leafB: 0xf0b030 },
    folk: [{ k: 'callisto', flag: 'race.won.amber', x: 110.5, z: 357, lookAt: [104, 358], race: [[114, 352], [126, 346], [141, 346], [156, 346.5], [167, 353], [169, 365], [161, 372], [147, 373.2], [133, 373.5], [121, 370], [115, 361]] }]
  });
  // a crag between the hollow log and the middle wood, and bare paper before it: a mushroom, and in this forest it throws him high
  DRAW.patch(L, 'amberfall', { n: 'crag', box: [116, 290, 146, 318], max: 16.6, throw: 13.6, wash: [214, 172, 104], view: [27, 9], land: [{ box: [126, 297, 136, 306], h: 16, k: LITTER, round: 2.4 }], on: (cx, cz) => cz > 305 && ((cx - 131) / 6.4) ** 2 + ((cz - 309.6) / 4.6) ** 2 < 1, board: [139.8, 310.4, 60],
    chests: [[131, 300.4, 'coins25']], help: 'Draw a circle on the paper.', ghost: [DRAW.loop(131, 310.6, 2)], after: () => UPPER.traps(U, { start: START }) });
  GLIDE.stones(L, 'amberfall');                                    // the sky stones (shared/glide.js)
  const TRAPS = UPPER.traps(U, { start: START });

  /* ---------------- the route: the south edge to the crown of the Great Amber Tree ---------------- */
  const arc = (o, r, a0, a1, step = 12) => { const n = Math.max(1, Math.ceil(Math.abs(a1 - a0) / step)), out = []; for (let j = 1; j <= n; j++) out.push(ang(o, a0 + (a1 - a0) * j / n, r)); return out; };
  const angTo = (o, p) => Math.atan2(p.z - o.z, p.x - o.x) / deg;
  const arcS = (o, r, a0, a1) => arc(o, r, a0, a0 + (((a1 - a0) % 360 + 540) % 360 - 180));   // the short way round
  const ROUTE = [[START.x, START.z], [100, 372], [110, 340], [105, 322], [163, 322], [166, 312], [150.5, 308], [150.5, 288],
    ...MPATH.map(([c, r]) => cellC(c, r)), [133, 199], [130, 187], [130, 152], [130, 145], [127, 125], [133, 104],   // round the sleeping hill
    ang(GAT, 90, 15.75), ...arc(GAT, 15.75, 90, 386), ang(GAT, 28, 12), ang(GAT, 28, 8), ...arc(GAT, 8, 28, -282), ang(GAT, 76, 12), BRIDGES[0].a, BRIDGES[0].b,
    ...arc(TR, 8.75, angTo(TR, GAT), angTo(TR, TW) - (angTo(TR, TW) > angTo(TR, GAT) ? 360 : 0)), BRIDGES[1].a, BRIDGES[1].b,
    ...arc(TW, 8.75, angTo(TW, TR), angTo(TW, GAT)), BRIDGES[2].a, BRIDGES[2].b, [GAT.x, GAT.z]];
  // the canopy way, for testing: from the south wood up C1's spiral and over the trees to the Great Tree's middle bridge
  const ROUTE_CANOPY = [[START.x, START.z], [100, 372], [125, 350], ang(C1, 90, 8.75), ...arc(C1, 8.75, 90, 780), ...arc(C1, 8.75, 60, angTo(C1, C2) + 360), BRIDGES[3].a, BRIDGES[3].b,
    ...arcS(C2, 8.75, angTo(C2, C1), angTo(C2, C3)), BRIDGES[4].a, BRIDGES[4].b, ...arcS(C3, 8.75, angTo(C3, C2), angTo(C3, TR)), BRIDGES[5].a, BRIDGES[5].b,
    ...arcS(TR, 8.75, angTo(TR, C3), angTo(TR, TW)), BRIDGES[1].a];
  // the three survey pins, on high places: the far ledge in the ravine (Rootback's first stop), the lookout's top, the crown deck
  const PINS = [[241, LEDGE.y, nEdge(241) + 2.2], [35, TOWER.top, 40], [150, GAT.crownY, 58]];

  /* ---------------- the grey boxes ---------------- */
  const gAt = (x, z) => G[I(clamp(Math.floor(x), 0, W - 1), clamp(Math.floor(z), 0, D - 1))];
  // leaves stay clear of the walkways: no leaf block from 1 m below a layer to 12 m above it, within 3 m round it
  function clear(x0, z0, x1, z1, y0, y1) {
    for (let z = Math.max(0, Math.floor(z0 - 3)); z < Math.min(D, Math.ceil(z1 + 3)); z++) for (let x = Math.max(0, Math.floor(x0 - 3)); x < Math.min(W, Math.ceil(x1 + 3)); x++) {
      const a = U.ups.get(I(x, z)); if (a) for (const h of a) if (y1 > h - 1 && y0 < h + 12) return true; }
    return false;
  }
  // the canopy tops out below the Great Tree's crown deck
  const topOf = (t, floor) => t.top ?? Math.min(floor + 44 + LAND.h1(t.x, t.z) * 10, GAT.crownY - 4);
  function pieces() {
    const K = FORESTKIT, S = K.sinks(96), at = S.at;
    K.greatTree(at(GAT.x, GAT.z), { ...GAT, doors: [{ a: 30, y: 40 }, { a: 75, y: 48 }], open: [[angTo(GAT, TW), 8]] }, clear);
    K.fungusSteps(at(GAT.x, GAT.z), GAT.x, GAT.z, GAT.r, GAT.r + 3.5, 90, 300, gatSpiral, 35);
    K.innerRamp(at(GAT.x, GAT.z), GAT.x, GAT.z, 6, 10, 30, -315, gatInner, 18);
    K.branch(at(GAT.x, GAT.z), BRANCH.a, BRANCH.b, BRANCH.y);
    // where the rope rails leave room: every bridge that comes to this ring, and the stair's last turn round C1
    const gaps = t => [...BRIDGES.flatMap(b => [b.a, b.b]).filter(p => Math.abs(Math.hypot(p[0] - t.x, p[1] - t.z) - 9) < 1).map(p => [Math.atan2(p[1] - t.z, p[0] - t.x) / deg, 13]), ...(t === C1 ? [[20, 46]] : [])];
    for (const t of [TR, TW, C1, C2, C3, C5]) { K.trunk(at(t.x, t.z), { ...t, top: t.top ?? t.ring + 22, head: t.top ? t.ring : 0, ...(t === C1 ? { flare: 1.06, stairs: true } : {}) }, gAt(t.x + t.r + 1, t.z), clear); K.ringDeck(at(t.x, t.z), t.x, t.z, t.r, t.r + 3.5, t.ring, gaps(t)); }
    K.fungusSteps(at(C1.x, C1.z), C1.x, C1.z, C1.r, C1.r + 3.5, 90, 690, c1Spiral, 84);
    K.trunk(at(TH.x, TH.z), { ...TH, top: topOf(TH, NORTH) }, NORTH, clear);
    K.fungusSteps(at(TH.x, TH.z), TH.x, TH.z, TH.r, TH.r + 2, 159, 42, () => TH.hollow, 3);                              // the lip in front of the hidden hollow
    K.doorway(at(TH.x, TH.z), TH.x, TH.z, TH.r - .1, Math.PI, TH.hollow, 1.9, 3.4, false);
    for (const t of TRUNKS) { const f = gAt(t.x + t.r + 1, t.z); K.trunk(at(t.x, t.z), { ...t, top: topOf(t, f) }, f, clear); }
    for (const [x, z, r, h] of STUMPS) K.stump(at(x, z), x, z, MID, r, h);
    for (const b of BRIDGES) K.ropeBridge(at(...b.a), b.a, b.b, b.hAt);
    K.fallenLog(at(...LOGB.a), LOGB.a, LOGB.b, LOGB.hAt);                                                                // the fallen giant over the ravine
    // the maze
    for (const [x0, z0, x1, z1, sm] of WALLS) if (!sm) K.brambleWall(at(x0, z0), x0, z0, x1, z1, MID, false);   // (the smashable ones are their own meshes: cracks)
    K.thicket(at(THICKET[0], THICKET[1]), THICKET[0], THICKET[1], THICKET[2], THICKET[3], MID, (x, z) => Math.hypot(x - C2.x, z - C2.z) < C2.r - .5);
    for (const d of DENS) { const [x, z] = cellC(d.c, d.r); K.den(at(x, z), x + d.back[0] * 2, z + d.back[1] * 2, MID, Math.atan2(-d.back[1], -d.back[0])); }
    each((x, z, cx, cz, i) => { if (zone(cx, cz) === 'n' && cx > HEDGE.x0 && cx < HEDGE.x1 && Math.floor(cz) === Math.floor(nEdge(cx) - 4) && x % 2 === 0) K.brambleWall(at(cx, cz), x, z, x + 2, z + 4, NORTH, false); });
    // the glade
    CAPS.forEach((c, k) => { const [x, z] = ang(GLADE, c.a, GLADE.R); K.mushroom(at(x, z), x, z, MID, c.y, GLADE.cap, k % 3 === 2 ? 0xe0a040 : K.C.cap); });
    for (let k = 0; k < 14; k++) { const a = k / 14 * 360 + 13, [x, z] = ang(GLADE, a, GLADE.R + 6 + (k % 3) * 2); K.mushroom(at(x, z), x, z, MID, MID + 1.6 + (k % 4) * .5, 1.1, 0xe86a4a); }
    // the south wood: pond, dam, lodge, logs, brook bridge, the hollow log
    K.dam(at(DAM.x0, DAM.z0), DAM.x0, DAM.x1, DAM.z0, DAM.z1, DAM.y, [NOTCH.x0, NOTCH.x1]);
    K.deck(at(NOTCH.x0, DAM.z0), NOTCH.x0 - 1, DAM.z0 - 1, NOTCH.x1 + 1, DAM.z1 + 1, DAM.y + .2, false);
    K.lodge(at(LODGE.x, LODGE.z), LODGE.x + 2.5, LODGE.z + 2.5, LODGE.y - 1, LODGE.r - 1.5);   // (the lodge mound sits back, so the chest has room in front)
    for (const [x, z] of LOGS) K.logRound(at(x, z), x, z, 3.22, 1.62);
    K.deck(at(30, 299), 30, 299, 39, 303, SOUTH + .2); K.deck(at(STREAM_X, 139), STREAM_X - 3.5, 139, STREAM_X + 3.5, 142, NORTH + .3);
    for (const x of [176, 226]) K.stones(at(x, ravC(x)), x, ravC(x) - 3, x + 4, ravC(x) + 3, RAV - .1);
    K.hollowLog(at(LOG.x0, LOG.z0), LOG);
    // rock behind the land's very edge by the three ways out, where the hills outside don't quite meet it
    { const rk = [LAND.TILE.cliff, 7], e = (x, z) => G[I(clamp(Math.floor(x), 0, W - 1), clamp(Math.floor(z), 0, D - 1))];
      const hi = (u, f) => { const a = Math.floor(u / 3) * 3, t = (u - a) / 3; return Math.max(f(u), f(u - .5), f(a) * (1 - t) + f(a + 3) * t) + .1; };   // the hills' own edge: a point every 3 m
      const panel = (u0, u1, f, y0, put) => { for (let u = u0; u < u1; u++) put(u, y0, hi(u, f), hi(u + 1, f)); };
      panel(4, 130, x => e(x, D - 1), 2, (x, y, a, b) => K.quad(at(x, D - 1), [x + 1, y, D + .03], [x, y, D + .03], [x, a, D + .03], [x + 1, b, D + .03], 0xf0e0dc, .8, rk));
      panel(134, 166, x => e(x, 0), NORTH - 2, (x, y, a, b) => K.quad(at(x, 0), [x, y, -.03], [x + 1, y, -.03], [x + 1, b, -.03], [x, a, -.03], 0xf0e0dc, .8, rk));
      panel(248, 282, z => e(W - 1, z), MID - 2, (z, y, a, b) => K.quad(at(W - 1, z), [W + .03, y, z], [W + .03, y, z + 1], [W + .03, b, z + 1], [W + .03, a, z], 0xf0e0dc, .8, rk)); }
    // the way in from Heron's Weir: two amber trees leaning over the path, beavers' work along the bank
    K.amberTree(at(54, 380), 53.6, SOUTH + 3, 380.6, 9.5, [58.2, SOUTH + 8.4, 373.5], 2); K.amberTree(at(72, 381), 71.4, SOUTH + 3, 381.4, 8, [67.2, SOUTH + 7.8, 374.6], 6, [0xe27a2a, 0xd65e2a, 0xf2a432]);
    for (const [x, z, r] of [[55.2, 367.8, .55], [57.6, 369, .4], [79.5, 366.8, .6], [98.5, 356, .5]]) K.gnawed(at(x, z), x, z, gAt(x, z), r); K.logPile(at(84.5, 368), 84.5, 368.4, SOUTH, 3.4, .25);
    for (const [x, z, r] of [[55.5, 378.6, 1.3], [68.6, 379.4, 1.1]]) K.leafPile(at(x, z), x, z, SOUTH + 3, r);
    // the lookout and its lift
    K.lookout(at(TOWER.x0, TOWER.z0), { ...TOWER, gap: [LIFT.x0 - .3, LIFT.x1 + .3] });
    // the burnt clearing's gate, leaf piles (the biggest under the middle bridge: secret 2), the falling acorn's root (secret 4)
    K.burntGate(at(316, 265), 317, 260, 270, MID);
    const mid = [(BRIDGES[1].a[0] + BRIDGES[1].b[0]) / 2, (BRIDGES[1].a[1] + BRIDGES[1].b[1]) / 2];
    K.leafPile(at(...mid), mid[0], mid[1], NORTH, 5.5);
    for (const [x, z] of [[74, 369.5], [205, 300], [230, 372], [60, 214], [250, 228], [100, 160 - 50], [200, 60], [280, 100], [40, 85], [120, 30], [180, 160 - 4]]) K.leafPile(at(x, z), x, z, gAt(x, z), 2.2 + LAND.h1(x, z) * 1.5);
    K.tube(at(204, 58), [[205, NORTH - .3, 53], [204.6, NORTH + .35, 56], [205.3, NORTH + .4, 59], [204.8, NORTH - .4, 63]], [.5, .75, .7, .3], 8, 0xc89068, { tile: LAND.TILE.bark, S: 4 });                                                     // the root the acorn rolls to
    for (const da of [-7.5, 0, 7.5]) { const q = (r, y) => { const [x, z] = ang(GAT, 50 + da * (1 + (r - 14) * .02), r); return [x, NORTH + y, z]; }; K.tube(at(GAT.x, GAT.z), [q(13, 5.2 - Math.abs(da) * .1), q(15, 3), q(17.4, 1.5), q(19.6, .4), q(21.5, -.8)], [2, 1.7, 1.35, 1, .5], 9, 0xc07a5c, { tile: LAND.TILE.bark, S: 4 }); }   // the great root under the branch
    K.nest(at(GAT.x, GAT.z), GAT.x, GAT.crownY, GAT.z);   // the Glimmerwing nest on the crown deck
    return S.meshes();
  }
  const FEATHER = ['make', 'Gale', 'Feather'].join('');
  const TYPE = { name: 'Amberfall', fog: 0xe9cfa4, sky: 0xf4dcae, tint: 0xffffff, base: 'g' };

  /* ---------------- filling it (claude/pip-populate-brief.md, Level 4; shared/finds.js, shared/folk.js) ---------------- */
  // foes never patrol under a walkway (the game reads a foe's ground without knowing its layer): this checks a patrol box
  const freeBox = (x, z, r) => { for (let zz = Math.floor(z - r - 1); zz <= z + r + 1; zz++) for (let xx = Math.floor(x - r - 1); xx <= x + r + 1; xx++) if (U.ups.has(I(clamp(xx, 0, W - 1), clamp(zz, 0, D - 1)))) return false; return true; };
  const THORNBUGS = [[205, 365, 5], [250, 352, 5], [300, 240, 4], [265, 250, 4], [268, 284, 4], [47, 62, 5], [72, 25, 5], [232, 62, 5], [275, 82, 5], [82, 205, 5]];   // dry forest floor, the ash (18 m or more from where the sky race sets him down), by the lookout
  const PUFFS = [60, 150, 240, 330].map(a => [...ang(GLADE, a, 25), 2]);                                // among the small mushrooms round the glade
  // Bramblehogs: one at each den, and two more in the maze's quieter dead ends (none under the canopy bridges)
  const HOGS = (() => { const out = DENS.map(d => { const [x, z] = cellC(d.c, d.r); return [x - d.back[0] * 2.4, z - d.back[1] * 2.4, 3.6]; });   // in front of its den (the den mound is solid)
    for (let c = 0; c < MZ.n && out.length < 4; c++) for (let r = 0; r < MZ.m && out.length < 4; r++) { const [x, z] = cellC(c, r);
      if (inMaze(c, r) && !onPath.has(c + ',' + r) && !DENS.some(d => d.c === c && d.r === r) && !SMASH.some(q => q.c === c && q.r === r) && DIRS.filter(([dc, dr]) => open(c, r, dc, dr)).length === 1 && freeBox(x, z, 3.6)) out.push([x, z, 3.6]); }
    return out; })();
  // where the smashable walls are (WALLS entries marked smash), and what waits behind them
  const SMASHW = WALLS.filter(w => w[4]);
  const SINGLES = SMASH.filter(q => !q.two), DOUBLE = SMASH.find(q => q.two);
  const pocket = [...SINGLES.slice(0, 2), ...(DOUBLE ? [DOUBLE] : [])].map(q => cellC(q.c, q.r));   // a chest behind two single walls and behind the double; the third single hides coins
  const MID2 = [(BRIDGES[1].a[0] + BRIDGES[1].b[0]) / 2, (BRIDGES[1].a[1] + BRIDGES[1].b[1]) / 2];
  const LEAFCHEST = (() => { const dx = BRIDGES[1].b[0] - BRIDGES[1].a[0], dz = BRIDGES[1].b[1] - BRIDGES[1].a[1], l = Math.hypot(dx, dz); return [MID2[0] + dz / l * 3.5, MID2[1] - dx / l * 3.5]; })();   // in the big leaf pile, off to the side of the bridge above
  const LIFTM = { x: 34.84, z: 49.64, s: 1.5 };                                // the bucket lift cage (its post south of the cage, away from the tower)
  const SIGNS = [[68, 372, 0, "Heron's Weir. Down to Mirrormere."], [309, 259, -90, 'The bramble gate. Bramblewick lies beyond.'],
    [156, 12, 180, 'Galecrest, up on the wind. Only a feather could ride it.'], [41, 51, 0, "Ranger's lookout. Survey from the top."]];
  const BOUNCES = [45, 135, 225, 315].map(a => ang(GLADE, a, 12.2));
  const INK = { x: 288, z: 262 };
  // the coins: trails that lead along the way and up, rings on the high places, a few at every dead end
  const onB = (b, n) => Array.from({ length: n }, (_, k) => { const t = (k + .5) / n; return [b.a[0] + (b.b[0] - b.a[0]) * t, b.a[1] + (b.b[1] - b.a[1]) * t, b.hAt(t)]; });
  const onArc = (o, r, a0, a1, n, hf) => Array.from({ length: n }, (_, k) => { const a = a0 + (a1 - a0) * (k + .5) / n, [x, z] = ang(o, a, r); return [x, z, hf(a)]; });
  const at3 = (pts, y) => pts.map(([x, z]) => [x, z, y]);
  const COINS = [
    ...FINDS.trail([[62, 373], [100, 369], [110, 342], [105, 326]], 3.2),                                   // from the weir, along the pond, to the hollow log
    ...at3(FINDS.trail([[111, 322], [157, 322]], 6), SOUTH), ...at3(FINDS.trail([[112, 320.5], [146, 320.5]], 6.8), LOG.top),   // through the log, and along its back
    ...FINDS.trail([[150.5, 306], [150.5, 291]], 2.6),                                                       // up the ramp to the maze
    ...MPATH.map(([c, r]) => cellC(c, r)),                                                                   // through the maze
    ...onB(LOGB, 10),                                                                                         // over the fallen log
    ...FINDS.trail([[130, 145], [127, 125], [133, 104], [150, 88]], 4),                                       // to the Great Tree
    ...onArc(GAT, 15.75, 96, 384, 11, a => gatSpiral((a - 90) / 300)),                                       // up its fungus spiral
    ...onArc(GAT, 8, 24, -276, 7, a => gatInner((30 - a) / 315)),                                            // round the hollow inside
    ...onB(BRIDGES[0], 5), ...onB(BRIDGES[1], 12), ...onB(BRIDGES[2], 8),                                     // the three bridges
    ...onArc(GAT, 14.5, 0, 360, 10, () => GAT.crownY),                                                       // round the crown deck
    ...onArc(C1, 8.75, 100, 770, 23, a => c1Spiral((a - 90) / 690)),                                         // up the south wood's stair tree
    ...onB(BRIDGES[3], 10), ...onB(BRIDGES[4], 6), ...onB(BRIDGES[5], 12), ...onB(BRIDGES[6], 12),           // the canopy bridges
    ...CAPS.slice(0, 9).map(c => [...ang(GLADE, c.a, GLADE.R), c.y]),                                        // a coin on each cap of the stair
    ...onArc({ x: 35, z: 40 }, 3, 0, 360, 8, () => TOWER.top),                                               // the lookout's top
    ...at3(FINDS.trail([[234, nEdge(234) + 2.5], [249, nEdge(249) + 2.5]], 5), LEDGE.y),                      // Rootback's stops: the far ledge,
    ...[21, 24, 27].map(r => [...ang(GAT, 50, r), BRANCH.y]),                                                 //   the lowest branch,
    ...[98.8, 100, 101.2].map(z => [242.2, z, TH.hollow]),                                                    //   the hidden hollow
    ...at3(FINDS.ring(LODGE.x, LODGE.z + 2, 2.4, 4), LODGE.y), ...FINDS.ring(306, 265, 1.4, 4),               // dead ends: the lodge, the bramble gate
    ...(SINGLES[2] ? at3(FINDS.ring(...cellC(SINGLES[2].c, SINGLES[2].r), 1.6, 4), MID) : [])                  // behind the third smashable wall
  ];
  const built = {};
  function build(room) {
    const pm = pieces(), F = FINDS.start(L);
    // plants: the forest's own rules, kept off the route and the paths, round placed things, and from under the low walkways
    const CLEAR = [...PINS.map(([x, , z]) => [x, z, 3]), [157.5, 366.5, 6], [SLEEP.x, SLEEP.z, 8], [GLADE.x, GLADE.z, 21], [INK.x, INK.z, 4], ...SIGNS.map(([x, z]) => [x, z, 2.5]), [LIFTM.x, LIFTM.z, 5],
      [(JETTY.x0 + JETTY.x1) / 2, 330, 5], ...HOGS.map(([x, z]) => [x, z, 3]), [LEAFCHEST[0], LEAFCHEST[1], 6], [136, 120, 9], ...CAST.clear(L)];
    for (let q = 0; q < RB.len; q += 6) { const a = rbAt(q); CLEAR.push([a.x, a.z, 6]); } for (const [x, z] of RB.join) CLEAR.push([x, z, 6]);   // no tree in the way of Old Rootback's round
    const skip0 = SKIP.slice();
    for (const [i, a] of U.ups) if (a[0] < G[i] + 9) SKIP[i] = 1;                                     // nothing grows up through a low walkway
    const pl = PLANTS.build(L, PLANTS.scatter(L, FORESTKIT.plantRules({ litter: LITTER, ash: ASH }), { route: [...ROUTE, 'x', ...PATHS.flatMap(p => ['x', ...p])], clear: CLEAR }));
    SKIP.set(skip0); built.plants = pl;
    built.coins = F.coins(COINS);
    // Old Rootback; his bed's zone (snoring, or the horn); the X where he slept
    RB.mesh = GIANTKIT.rootback(SHELL, OAK); RB.mesh.userData.headIn = RB.state === 'asleep' ? 1 : 0;
    const shellHogs = [[-2.1, 1.4], [1.4, 2.2], [-1.4, -2]].map(([lx, lz]) => {
      const c = Math.cos(RB.yaw), s = Math.sin(RB.yaw), x = SLEEP.x + lx * c + lz * s, z = SLEEP.z - lx * s + lz * c, f = FORESTKIT.hog(L, x, z, { r: 1.5 });
      f.shell = true; f.m.visible = RB.state === 'grumpy'; return f; });
    built.shellHogs = shellHogs;
    const wake = say => {
      if (J.has('amber.rootbackAwake')) return; J.set('amber.rootbackAwake'); RB.state = 'grumpy'; RB.mesh.userData.headWant = 0; RB.mesh.userData.play?.('stomp'); FX.shake(.45); FX.burst('leaf', SLEEP.x, NORTH + 9, SLEEP.z, { n: 26, power: 2 }); FX.burst('dust', SLEEP.x, NORTH + .4, SLEEP.z, { n: 18, power: 2.4 });
      say('The hill stands up! Old Rootback is awake, and grumpy.');
      setTimeout(() => { for (const f of shellHogs) { f.m.visible = true; f.m.position.x = f.home.x; f.m.position.z = f.home.z; } say('Bramblehogs are nesting in his oak. Chase them off!'); }, 2800);
    };
    F.zone(SLEEP.x, null, SLEEP.z, 14, ({ say }) => { sayFn = say; });                                 // (keeps the toast handy for the chase)
    F.zone(SLEEP.x, NORTH + SHELL - 3.8, SLEEP.z, 4.6, ({ say }) => {
      sayFn = say; if (RB.state !== 'asleep') return;
      if (!J.has('item.conch_horn')) { say('This hill is snoring. Something loud might wake it.'); return; }
      say('Hooo! Pip blows the Conch Horn.'); setTimeout(() => wake(say), 1400); });
    F.dig('amber', SLEEP.x + 1, SLEEP.z);
    // the lookout: the bucket lift cage, the teacher's mark on the rail, its sign
    const cage = F.model('makeBucketLift', LIFTM.x, LIFTM.z, { y: LIFT.low, rot: -90, s: LIFTM.s });
    cage.userData.setTop?.((LIFT.high - LIFT.low + 4.5) / LIFTM.s); built.cage = cage;
    F.clue('amber', 'makeSurveyTripod', 31.6, 36.6, { y: TOWER.top, rot: 0, toast: 'Carved in the rail: your teacher\'s survey mark, an arrow pointing north.' });
    for (const [x, z, rot, t] of SIGNS) F.sign(x, z, rot, t);
    // the three survey pins and the Gale Feather in the Glimmerwing nest at the crown
    PINS.forEach(([x, y, z], n) => F.pin('amber', n + 1, x, z, { y }));
    // (made by a name build.py's texture tracer doesn't follow: it would pull in five groups the feather never reads; its own, charms, is listed below)
    const feather = F.model(FEATHER, GAT.x, GAT.z, { y: GAT.crownY + .9, always: true }); feather.userData.y0 = feather.position.y;
    const featherItem = { k: 'gale_feather', m: feather, hidden: false, got: J.has('item.gale_feather'), noAdd: true }; feather.visible = !featherItem.got;
    built.glim = [0, 1, 2].map(k => F.model('makeGlimmerwing', GAT.x + 10, GAT.z, { y: GAT.crownY + 3, always: true }));
    // the beaver pond: the jetty, its mooring post, the log raft, big lily pads out to the lodge, a willow on each shore
    F.prop('makeJetty', (JETTY.x0 + JETTY.x1) / 2, (JETTY.z0 + JETTY.z1) / 2, { y: SOUTH - 1.716, rot: 90 });
    F.prop('makeMooringPost', 92.6, 328.2, { y: POND_Y - .7 }); F.prop('makeLogRaft', RAFT.x, RAFT.z, { y: POND_Y - .1, rot: 90 });
    for (const [x, z] of PADS) F.prop('makeLilyPad', x, z, { y: POND_Y, s: 3, rot: x * 37 });
    for (const [x, z] of [[72, 304], [24, 374]]) F.prop('makeWillow', x, z, { rot: x * 5 });
    // the glade's bounce mushrooms; the ink puddle in the burnt clearing
    const bouncers = BOUNCES.map(([x, z]) => { const m = F.model('makeBounceMushroom', x, z, { s: 1.4 }); m.userData.squash = m.userData.capPivot; return { m, x, z, y: MID, t: 0 }; });
    F.model('makeInkBlot', INK.x, INK.z, { s: 3.2, rot: 20 });
    let inkSaid = false; F.zone(INK.x, MID, INK.z, 3, ({ say }) => { if (!inkSaid) { inkSaid = true; say("An ink puddle, on no map at all. Pip doesn't like the look of it."); } });
    // the chests (eight, one hidden) and the secrets
    F.chest(134, 320.9, { y: SOUTH, rot: 0 });                                    // behind: inside the hollow log
    F.chest(LODGE.x - 1.5, LODGE.z + 2.5, { y: LODGE.y, rot: 180 });              // up a hop: on the beaver lodge, over the lily pads
    for (const [x, z] of pocket) F.chest(x, z, { y: MID, rot: 0 });               // broken open: behind the maze's smashable walls (three)
    F.chest(245, 100, { y: TH.hollow, rot: 90 });                                 // up high: the hidden hollow (Rootback's stop)
    F.chest(...ang(GAT, 50, 16.5), { y: BRANCH.y, rot: -40 });                    // up high: on the lowest branch (Rootback's stop)
    F.chest(LEAFCHEST[0], LEAFCHEST[1], { y: NORTH, rot: 30, hidden: true });     // hidden: in the big leaf pile under the middle bridge
    const cracks = SMASHW.map(([x0, z0, x1, z1]) => FORESTKIT.crackWall(x0, z0, x1, z1, MID));
    F.model('makeSparkleRing', LEAFCHEST[0], LEAFCHEST[1] + 2, { y: NORTH + .02 });
    for (const [x0, z0, x1, z1] of SMASHW.slice(0, 2)) F.model('makeSparkleRing', (x0 + x1) / 2 + 1.6, (z0 + z1) / 2 + 1.6, { y: MID + .02 });
    // the foes
    const foes = [...THORNBUGS.filter(([x, z, r]) => freeBox(x, z, r)).map(([x, z, r]) => FOLK.foe(L, 'thornbug2', x, z, { r })),
      FOLK.foe(L, 'glimmerwing', 297, 260, { r: 4 }),                              // the burnt clearing's lookout: it flares its wings and the three Thornbugs come
      ...HOGS.map(([x, z, r]) => FORESTKIT.hog(L, x, z, { r })), ...PUFFS.filter(([x, z, r]) => freeBox(x, z, r)).map(([x, z, r]) => FORESTKIT.puff(L, x, z, { r })), ...shellHogs];
    built.motes = FORESTKIT.motes('leaf', 110);
    built.foes = foes; built.F = F; built.featherItem = featherItem;
    const sh = FORESTKIT.shafts([[120, 250, MID, 70, 1.6], [60, 330, SOUTH, 62, 2], [205, 120, NORTH, 80, 1.8], [100, 70, NORTH, 76, 1.5], [270, 300, SOUTH, 60, 1.6], [180, 290, MID, 66, 1.2], [40, 160, NORTH, 70, 1.4], [260, 200, MID, 64, 1.5]]);
    const falls = FORESTKIT.fallSheet(FALLS_X - 2.4, FALLS_X + 2.4, Math.floor(nEdge(FALLS_X)) + .05, NORTH - 1, CREEK);
    F.chest(157.5, 366.5, { y: SOUTH, rot: 130 });                                  // round the back of the great stump
    const NEW = CAST.finish(L, F), RR = F.room();
    const R = LAND.room(L, { bed: 'amb_meadow',   // sound: the meadow bed until a forest one is made; the waterfall down the ravine's north wall
      sounds: [{ k: 'spot_waterfall', x: FALLS_X, y: (NORTH + CREEK) / 2, z: nEdge(FALLS_X), ref: 7, max: 60 }],
      id: 'amberfall', name: 'Amberfall', type: TYPE, start: room.start || START, exits: EXITS, journey: 'amber', foes, npcs: NEW.npcs, chunk: 96,
      solids: [...pl.solids, [72, 304, .9], [24, 374, .9]], items: [...RR.items, featherItem], chests: RR.chests, cracks: [...RR.cracks, ...cracks], signs: RR.signs, hits: RR.hits, zones: RR.zones, cull: RR.cull,
      forest: { kinds: [['makeFloraOak', 2.1], ['makeFloraBirch', 2], ['makeFloraOak', 2.5]], tint: [1.5, .82, .42] },
      add: [...pm, ...pl.meshes, ...RR.add, ...NEW.add, RB.mesh, sh, falls, built.motes], grounds: [...pm, RB.mesh] });
    R.bounces.push(...bouncers);
    if (lift.mesh) lift.mesh.visible = false;                                    // the real cage is the lift; the grey plate stays only as the floor Pip stands on
    built.R = R; built.lawn = FORESTKIT.slimRoom(L, R, .3);
    return UPPER.plug(U, R);
  }
  LAND.register('amberfall', build);

  /* every frame: the layers, the lift, Rootback, the hogs on his back, the Glimmerwings, and what Pip can pick up.
     (Picking up goes by distance on the ground only, so a coin on a bridge would come to Pip walking under it: things
     more than 2.6 m above or below him are set aside for the frame, and spun and bobbed here instead.) */
  function update(dt, Wd) {
    UPPER.update(U, Wd);
    LAND.update(L, dt, Wd);
    if (!Wd) return;
    for (const it of Wd.items) if (it.__far) { it.got = false; it.__far = false; }
    built.lawn?.(Wd); PLANTS.update(LAND.TIME.value); FINDS.update(LAND.TIME.value, dt);
    rootback(dt, Wd);
    if (built.cage) built.cage.userData.setLift?.(Math.max(0, (lift.y - LIFT.low) / LIFTM.s - .35));
    // the Bramblehogs on Rootback's shell: once chased off they stay gone; the last one sends him on his round
    const hogs = built.shellHogs || [];
    if (RB.state === 'grumpy' && hogs.length) {
      for (const f of hogs) if (!f.m.visible && f.respawn !== undefined) { f.respawn = undefined; f.chased = true; }
      if (hogs.every(f => f.chased)) { J.set('amber.hogsChased'); RB.state = 'round'; sayFn("Old Rootback rumbles happily. Stand still by a stop and he'll come for you."); }
    } else for (const f of hogs) if (RB.state !== 'grumpy' && f.m.visible && !f.chased) { f.m.visible = false; f.respawn = undefined; }
    // the Glimmerwings circle the crown
    (built.glim || []).forEach((m, k) => { const t = LAND.TIME.value * .25 + k * 2.1, r = 11 + 2 * Math.sin(t * 1.7 + k); m.position.set(GAT.x + Math.cos(t) * r, GAT.crownY + 3 + Math.sin(t * 2.3 + k) * 1.2, GAT.z + Math.sin(t) * r); m.rotation.y = -t; });
    const py = Wd.py;
    for (const it of Wd.items) if (!it.got && Math.abs(it.m.userData.y0 - py) > 2.6) { it.got = true; it.__far = true; it.m.rotation.y += dt * 2.2; }
  }
  return {
    id: 'amberfall', name: 'Amberfall', subtitle: 'Level 4 · filled', journey: 'amber',
    cast: ['hare', 'ruin_stump'],
    textures: ['thornbug', 'flora', 'finds', 'builds', 'charms', 'makeBramblehog', 'makePuffcap', 'puffcapmesh'],   // groups made by shared code (Thornbugs, the instanced rocks, chests and boulders, signposts), the Gale Feather's, and the Puffcap's mesh data (the tracer misses it); levels/build.py finds the rest
    room: () => ({ level: 'amberfall', format: 'pip-room', version: 1, id: 'amberfall', name: 'Amberfall', type: 'clover_meadow', size: [W, D], start: { ...START } }),
    update,
    get plants() { return built.plants; }, get built() { return built; },
    VIEWS: { postcard: { pos: [52, 46, 150], look: [120, 54, 92], fov: 55, hazeNear: 160, hazeFar: 700 },
      top: { pos: [160, 300, 196], look: [160, 0, 192], fov: 84, up: [0, 0, -1], hazeNear: 600, hazeFar: 1400 } },
    L, U, W, D, G, WALK: TRAPS.show, WET, KD, KIND, TRAP: L.TRAP, BACK: L.BACK, ROUTE, ROUTE_CANOPY, START, PINS, RB, SLEEP, MPATH, DENS, SMASH, BRIDGES, COINS, HOGS, THORNBUGS, PUFFS, lift, upNodes: TRAPS.upNodes,
    surfCell: (x, z) => UPPER.surf(U, x, z), isWater: (x, z) => UPPER.isWater(U, x, z), trapAt: (x, z) => UPPER.trapAt(U, x, z), trapPatches: () => LAND.trapPatches(L)
  };
})();
