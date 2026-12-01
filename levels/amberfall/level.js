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
  const LITTER = LAND.LOOK.length; LAND.LOOK.push({ top: [LAND.TILE.grass, 0xf6b070, 6], side: [LAND.TILE.dirt, 0xd8a47c, 4], lip: true });
  const ASH = LAND.LOOK.length; LAND.LOOK.push({ top: [LAND.TILE.dirt, 0x847468, 4], side: [LAND.TILE.dirt, 0x6e6058, 4] });

  /* ---------------- the plan, in metres ---------------- */
  const SOUTH = 4, MID = 10, NORTH = 22, RAV = 2, CREEK = 1;
  const ravC = x => 166 + 6 * Math.sin(x * .02);                       // the ravine's middle line
  const nEdge = x => ravC(x) - 14 + wob(x, 7), sEdge = x => ravC(x) + 14 + wob(x, 8), sWood = x => 290 + wob(x, 3);
  const ravFloor = x => x < 60 ? RAV + (60 - x) / 50 * 8 : x > 270 ? RAV + (x - 270) / 50 * 8 : RAV;   // the ravine's ends slope up to the middle wood
  const zone = (cx, cz) => cz < nEdge(cx) ? 'n' : cz < sEdge(cx) ? 'r' : cz < sWood(cx) ? 'm' : 's';
  const inFloor = (cx, cz) => (cx > 7 + wob(cz, 1) && cx < W - 7 - wob(cz, 2) && cz > 7 + wob(cx, 4) && cz < D - 7 - wob(cx, 5))
    || (cz > D - 10 && Math.abs(cx - 62) < 4) || (cx > W - 10 && Math.abs(cz - 265) < 5) || (cz < 10 && Math.abs(cx - 150) < 5);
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
  const TH = { x: 250, z: 100, r: 7, hollow: 30 };                        // the hidden hollow (Rootback's third stop)
  // the canopy trunks: rings at these heights
  const C1 = { x: 190, z: 335, r: 7, ring: 26 }, C2 = { x: 178, z: 242, r: 7, ring: 28 }, C3 = { x: 215, z: 192, r: 7, ring: 30 }, C5 = { x: 68, z: 245, r: 7, ring: 28 };
  // giant trunks for the forest (r 6), and burnt stumps in the clearing
  const TRUNKS = [[285, 345], [240, 330], [290, 60], [215, 28], [100, 30], [290, 196], [30, 205], [110, 130], [255, 50], [30, 125], [130, 365]].map(([x, z]) => ({ x, z, r: 6 }));
  TRUNKS[7].pale = true;                                                  // secret 3: the paler patch on one trunk
  const STUMPS = [[280, 250, 4, 9], [302, 282, 3, 6], [272, 280, 3.5, 12]];
  const TOWER = { x0: 30, x1: 40, z0: 35, z1: 45, floor: NORTH, top: 56 };
  const LIFT = { x0: 33, x1: 37, z0: 45, z1: 48, low: NORTH, high: TOWER.top, speed: 4 };
  const LOG = { x0: 108, x1: 160, z0: 318, z1: 326, floor: SOUTH, top: 10 };
  const LEDGE = { x0: 230, x1: 252, y: 10 }, HEDGE = { x0: 226, x1: 256 };
  const GLADE = { x: C5.x, z: C5.z, R: 16.5, cap: 3.2 };
  const CAPS = Array.from({ length: 12 }, (_, k) => ({ a: k * 30, y: k <= 8 ? MID + 2 + 2 * k : MID + [3, 5, 3][k - 9] }));
  const BURNT = { x0: 262, z0: 238, z1: 290 };

  // the bramble maze: 12 x 8 cells of 10 m, walls 2 m thick; the four cells round C2 are its thicket
  const MZ = { x: 118, z: 202, n: 12, m: 8, s: 10 };
  const RAMPS = [                            // 6 m wide: easy to stay on with a thumbstick
    [[60.5, 304], [60.5, 286], 4, 10, 6],      // south wood up to the middle wood: west, by the glade
    [[150.5, 308], [150.5, 288], 4, 10, 6],    // the main ramp, to the maze
    [[250.5, 308], [250.5, 288], 4, 10, 6],    // east
    [[150.5, 342], [150.5, 327.2], 4, 10, 6],  // the root plate onto the hollow log's back
    [[262, 151], [304, 130], 2, 22, 12],    // Rootback's ramp up the ravine's north wall (walkable too)
    [[182, 128], [220, 152], 22, 2, 12]     // and his ramp down
  ];
  const PATHS = [[[62, 378], [100, 372], [110, 340], [105, 322]], [[163, 322], [166, 312], [150.5, 308]], [[133, 199], [130, 187]], [[130, 150], [130, 145], [150, 87]],
    [[238, 267], [314, 265]], [[118, 247], [86, 247]], [[60.5, 286], [60.5, 268]], [[146, 6], [146, 52]]];
  const START = { x: 62, z: 378, face: 0 };

  /* ---------------- shape the grid ---------------- */
  each((x, z, cx, cz, i) => {
    if (!inFloor(cx, cz)) return;
    FLOOR[i] = 1;
    const zn = zone(cx, cz);
    let h = zn === 'n' ? NORTH : zn === 'r' ? ravFloor(cx) : zn === 'm' ? MID : SOUTH, k = zn === 'r' ? KIND.bank : LITTER;
    if (zn === 'm' && cx > BURNT.x0 && cz > BURNT.z0) k = ASH;
    if (zn === 'r' && cx > LEDGE.x0 && cx < LEDGE.x1 && cz < nEdge(cx) + 6) { h = LEDGE.y; k = KIND.ledge; }   // the far ledge: 8 m up the north wall
    if (zn === 's' && inPoly(cx, cz, POND)) k = KIND.bank;
    G[i] = h; KD[i] = k;
  });
  const rimAt = (cx, cz) => (cz < 150 ? NORTH : cz < 290 ? MID : SOUTH) + 26;
  LAND.walls(L, { rimAt });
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
  const blk = (x0, z0, x1, z1) => { for (let z = Math.max(0, Math.floor(z0)); z < Math.min(D, Math.ceil(z1)); z++) for (let x = Math.max(0, Math.floor(x0)); x < Math.min(W, Math.ceil(x1)); x++) WALK[I(x, z)] = BLOCK; };
  const blkR = (cx, cz, r) => { for (let z = Math.floor(cz - r); z <= cz + r; z++) for (let x = Math.floor(cx - r); x <= cx + r; x++) if (x >= 0 && z >= 0 && x < W && z < D && Math.hypot(x + .5 - cx, z + .5 - cz) < r) WALK[I(x, z)] = BLOCK; };
  for (const t of [GAT, TR, TW, TH, C1, C2, C3, C5, ...TRUNKS]) blkR(t.x, t.z, t.r);
  for (const [x, z, r] of STUMPS) blkR(x, z, r);
  for (const [x0, z0, x1, z1] of WALLS) blk(x0, z0, x1, z1);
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
  const BRANCH = { a: ang(GAT, 50, GAT.r - .5), b: ang(GAT, 50, 28.5), y: NORTH + 8 };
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
     He walks this loop (x, z, the ground under him) at 3 m/s, stopping at three places. At a stop he stands 4 s with
     his shell 8 m up (step off), then kneels 7 s with it 5 m up (a double jump gets on), then rises and walks on.
     Stand still near a stop for a second and he hurries there (9 m/s), skipping the others. */
  const RB = { r: 5.5, legs: 8, path: [
    [241, 157.5, RAV, 'ledge'], [256, 157, RAV], [262, 151, RAV], [304, 130, NORTH], [292, 116, NORTH], [262, 118, NORTH], [236, 114, NORTH],
    [236.5, 100, NORTH, 'hollow'], [...ang(GAT, 50, 33), NORTH, 'branch'], [188, 110, NORTH], [182, 128, NORTH], [220, 152, RAV], [230, 157, RAV]] };
  { let s = 0; RB.seg = RB.path.map((p, k) => { const q = RB.path[(k + 1) % RB.path.length], l = Math.hypot(q[0] - p[0], q[1] - p[1]); const o = { s, l }; s += l; return o; }); RB.len = s; }
  RB.stops = RB.path.map((p, k) => p[3] ? { name: p[3], s: RB.seg[k].s, x: p[0], z: p[1] } : null).filter(Boolean);
  Object.assign(RB, { s: 0, mode: 'stand', t: 0, kneel: 0, call: -1, at: 0, still: 0, mesh: null, carried: false });
  function rbAt(s) {
    s = ((s % RB.len) + RB.len) % RB.len; let k = 0; while (k < RB.seg.length - 1 && s >= RB.seg[k + 1].s) k++;
    const p = RB.path[k], q = RB.path[(k + 1) % RB.path.length], t = (s - RB.seg[k].s) / RB.seg[k].l;
    return { x: p[0] + (q[0] - p[0]) * t, z: p[1] + (q[1] - p[1]) * t, g: p[2] + (q[2] - p[2]) * t, yaw: Math.atan2(q[0] - p[0], q[1] - p[1]) };
  }
  Object.assign(RB, (({ x, z, g, yaw }) => ({ x, z, y: g + 8, yaw }))(rbAt(0)));
  U.movers.push({ at(x, z, y) {
    const d = Math.hypot(x - RB.x, z - RB.z); if (d > RB.r) return null;
    if (d < 1.4 && y < RB.y + 5) return { h: RB.y + 6, wall: true };           // the oak's trunk on his back
    if (y < RB.y - .5) return { h: RB.y, wall: true };                          // his body, under the shell
    return { h: RB.y };
  } });
  function rootback(dt, Wd) {
    const p = Wd.pip.position, onRB = !Wd.air && !Wd.pop && Math.hypot(p.x - RB.x, p.z - RB.z) < RB.r && Math.abs(Wd.py - RB.y) < .8;
    // calling: Pip standing still on the ground by a stop he isn't at
    const sp = Math.hypot(Wd.vel.x, Wd.vel.z), near = RB.stops.findIndex(st => Math.hypot(p.x - st.x, p.z - st.z) < 10);
    RB.still = !onRB && !Wd.air && sp < .3 && near >= 0 ? RB.still + dt : 0;
    if (RB.still > 1 && RB.call < 0 && !(RB.mode !== 'walk' && RB.at === near)) { RB.call = near; if (RB.mode === 'stand' || RB.mode === 'kneel') { RB.mode = 'rise'; RB.t = 0; } }
    const before = { x: RB.x, z: RB.z, yaw: RB.yaw };
    if (RB.mode === 'walk') {
      const v = RB.call >= 0 ? 9 : 3, s0 = RB.s, s1 = s0 + v * dt;
      let hit = -1; RB.stops.forEach((st, k) => { if (hit >= 0 || (RB.call >= 0 && RB.call !== k)) return; for (const off of [0, RB.len]) if (st.s + off > s0 + 1e-6 && st.s + off <= s1) hit = k; });
      if (hit >= 0) { RB.s = RB.stops[hit].s; RB.mode = 'stand'; RB.t = 0; RB.at = hit; RB.call = -1; } else RB.s = s1 % RB.len;
    } else {
      RB.t += dt;
      if (RB.mode === 'stand' && RB.t > 4) { RB.mode = 'kneel'; RB.t = 0; }
      else if (RB.mode === 'kneel') { RB.kneel = Math.min(1, RB.t / 1.5); if (RB.t > 7) { RB.mode = 'rise'; RB.t = 0; } }
      else if (RB.mode === 'rise') { RB.kneel = Math.max(0, RB.kneel - dt / 1.5); if (RB.kneel <= 0) RB.mode = 'walk'; }
    }
    const a = rbAt(RB.s); RB.x = a.x; RB.z = a.z; RB.y = a.g + 8 - 3 * RB.kneel;
    if (RB.mode === 'walk') RB.yaw += Math.atan2(Math.sin(a.yaw - RB.yaw), Math.cos(a.yaw - RB.yaw)) * Math.min(1, dt * 2);   // he turns as he walks
    const dy = RB.yaw - before.yaw, moved = dy !== 0 || RB.x !== before.x || RB.z !== before.z;
    // carry Pip: move him with the shell, and turn him with it (a tap-to-walk is cancelled only while the shell moves)
    if (onRB && moved) { const ox = p.x - before.x, oz = p.z - before.z, c = Math.cos(-dy), s = Math.sin(-dy);
      p.x = RB.x + ox * c - oz * s; p.z = RB.z + ox * s + oz * c; Wd.pip.rotation.y += dy; Wd.target = null; }
    RB.carried = onRB;
    if (RB.mesh) { RB.mesh.position.set(RB.x, RB.y, RB.z); RB.mesh.rotation.y = RB.yaw; }
  }

  /* ---------------- no dead ends ---------------- */
  for (const i of [...Array(W * D).keys()].filter(i => SKIP[i])) U.skip.add(i);
  const TRAPS = UPPER.traps(U, { start: START });

  /* ---------------- the route: the south edge to the crown of the Great Amber Tree ---------------- */
  const arc = (o, r, a0, a1, step = 12) => { const n = Math.max(1, Math.ceil(Math.abs(a1 - a0) / step)), out = []; for (let j = 1; j <= n; j++) out.push(ang(o, a0 + (a1 - a0) * j / n, r)); return out; };
  const angTo = (o, p) => Math.atan2(p.z - o.z, p.x - o.x) / deg;
  const arcS = (o, r, a0, a1) => arc(o, r, a0, a0 + (((a1 - a0) % 360 + 540) % 360 - 180));   // the short way round
  const ROUTE = [[START.x, START.z], [100, 372], [110, 340], [105, 322], [163, 322], [166, 312], [150.5, 308], [150.5, 288],
    ...MPATH.map(([c, r]) => cellC(c, r)), [133, 199], [130, 187], [130, 152], [130, 145],
    ang(GAT, 90, 15.75), ...arc(GAT, 15.75, 90, 386), ang(GAT, 28, 12), ang(GAT, 28, 8), ...arc(GAT, 8, 28, -282), ang(GAT, 76, 12), BRIDGES[0].a, BRIDGES[0].b,
    ...arc(TR, 8.75, angTo(TR, GAT), angTo(TR, TW) - (angTo(TR, TW) > angTo(TR, GAT) ? 360 : 0)), BRIDGES[1].a, BRIDGES[1].b,
    ...arc(TW, 8.75, angTo(TW, TR), angTo(TW, GAT)), BRIDGES[2].a, BRIDGES[2].b, [GAT.x, GAT.z]];
  // the canopy way, for testing: from the south wood up C1's spiral and over the trees to the Great Tree's middle bridge
  const ROUTE_CANOPY = [[START.x, START.z], [100, 372], [125, 350], ang(C1, 90, 8.75), ...arc(C1, 8.75, 90, 780), ...arc(C1, 8.75, 60, angTo(C1, C2) + 360), BRIDGES[3].a, BRIDGES[3].b,
    ...arcS(C2, 8.75, angTo(C2, C1), angTo(C2, C3)), BRIDGES[4].a, BRIDGES[4].b, ...arcS(C3, 8.75, angTo(C3, C2), angTo(C3, TR)), BRIDGES[5].a, BRIDGES[5].b,
    ...arcS(TR, 8.75, angTo(TR, C3), angTo(TR, TW)), BRIDGES[1].a];
  const CONCHS = [], PINS = [[GAT.x, GAT.crownY, GAT.z], [...BRANCH.b.slice(0, 1), BRANCH.y, BRANCH.b[1]], [241, LEDGE.y, nEdge(241) + 2], [35, TOWER.top, 40], [...ang(C5, -90, 8.75).slice(0, 1), C5.ring, ang(C5, -90, 8.75)[1]], [134, LOG.top, 322]];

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
    const K = FORESTKIT, S = K.sinks(), at = S.at;
    K.greatTree(at(GAT.x, GAT.z), { ...GAT, doors: [{ a: 30, y: 40 }, { a: 75, y: 48 }] }, clear);
    K.fungusSteps(at(GAT.x, GAT.z), GAT.x, GAT.z, GAT.r, GAT.r + 3.5, 90, 300, gatSpiral, 35);
    K.innerRamp(at(GAT.x, GAT.z), GAT.x, GAT.z, 6, 10, 30, -315, gatInner, 18);
    K.branch(at(GAT.x, GAT.z), BRANCH.a, BRANCH.b, BRANCH.y);
    for (const t of [TR, TW, C1, C2, C3, C5]) { K.trunk(at(t.x, t.z), { ...t, top: t.top ?? t.ring + 22, ...(t === C1 ? { flare: 1.06, stairs: true } : {}) }, gAt(t.x + t.r + 1, t.z), clear); K.ringDeck(at(t.x, t.z), t.x, t.z, t.r, t.r + 3.5, t.ring); }
    K.fungusSteps(at(C1.x, C1.z), C1.x, C1.z, C1.r, C1.r + 3.5, 90, 690, c1Spiral, 84);
    K.trunk(at(TH.x, TH.z), { ...TH, top: topOf(TH, NORTH) }, NORTH, clear);
    K.annulus(at(TH.x, TH.z), TH.x, TH.z, TH.r - 2, TH.r + 2, Math.PI - .35, Math.PI + .35, TH.hollow, 1.2, K.C.fungus);     // the lip in front of the hidden hollow
    K.quad(at(TH.x, TH.z), [TH.x - TH.r - .1, TH.hollow, TH.z + 2], [TH.x - TH.r - .1, TH.hollow, TH.z - 2], [TH.x - TH.r - .1, TH.hollow + 3, TH.z - 2], [TH.x - TH.r - .1, TH.hollow + 3, TH.z + 2], K.C.door);
    for (const t of TRUNKS) { const f = gAt(t.x + t.r + 1, t.z); K.trunk(at(t.x, t.z), { ...t, top: topOf(t, f) }, f, clear); }
    for (const [x, z, r, h] of STUMPS) K.stump(at(x, z), x, z, MID, r, h);
    for (const b of BRIDGES) K.ropeBridge(at(...b.a), b.a, b.b, b.hAt);
    // the fallen log over the ravine: a trunk lying on a slope, roots at the south end
    const sl = (LOGB.h1 - LOGB.h0) / Math.abs(LOGB.b[1] - LOGB.a[1]);
    K.obox(at(...LOGB.a), [LOGB.a[0], LOGB.a[1] + 3], [LOGB.b[0], LOGB.b[1] - 3], 6.9, LOGB.h0 - 3 * sl - .1, LOGB.h1 + 3 * sl - .1, 4, K.C.bark);
    K.obox(at(...LOGB.a), LOGB.a, LOGB.b, 2.4, LOGB.h0 + .05, LOGB.h1 + .05, .2, K.C.moss);
    K.prism(at(...LOGB.a), LOGB.a[0], LOGB.a[1] + 4, 5, 3.5, MID - 1, MID + 3, 8, K.C.barkD);
    // the maze
    for (const [x0, z0, x1, z1, sm] of WALLS) K.brambleWall(at(x0, z0), x0, z0, x1, z1, MID, sm);
    K.box(at(THICKET[0], THICKET[1]), ...[THICKET[0], MID, THICKET[1], THICKET[2], MID + 3.4, THICKET[3]], K.C.bramble);
    for (const d of DENS) { const [x, z] = cellC(d.c, d.r); K.den(at(x, z), x + d.back[0] * 2, z + d.back[1] * 2, MID, Math.atan2(-d.back[1], -d.back[0])); K.chest(at(x, z), x - d.back[0] * 1.5, MID, z - d.back[1] * 1.5); }
    for (const s of SMASH) if (!s.two || SMASH.find(t => t.two) === s) { const [x, z] = cellC(s.c, s.r); K.chest(at(x, z), x, MID, z); }
    each((x, z, cx, cz, i) => { if (zone(cx, cz) === 'n' && cx > HEDGE.x0 && cx < HEDGE.x1 && Math.floor(cz) === Math.floor(nEdge(cx) - 4) && x % 2 === 0) K.brambleWall(at(cx, cz), x, z, x + 2, z + 4, NORTH, false); });
    // the glade
    CAPS.forEach((c, k) => { const [x, z] = ang(GLADE, c.a, GLADE.R); K.mushroom(at(x, z), x, z, MID, c.y, GLADE.cap, k % 3 === 2 ? 0xe0a040 : K.C.cap); });
    for (let k = 0; k < 14; k++) { const a = k / 14 * 360 + 13, [x, z] = ang(GLADE, a, GLADE.R + 6 + (k % 3) * 2); K.mushroom(at(x, z), x, z, MID, MID + 1.6 + (k % 4) * .5, 1.1, 0xe86a4a); }
    // the south wood: pond, dam, lodge, logs, brook bridge, the hollow log
    K.dam(at(DAM.x0, DAM.z0), DAM.x0, DAM.x1, DAM.z0 + .5, DAM.z1 - .5, DAM.y);
    K.deck(at(NOTCH.x0, DAM.z0), NOTCH.x0 - 1, DAM.z0 - 1, NOTCH.x1 + 1, DAM.z1 + 1, DAM.y + .2);
    K.lodge(at(LODGE.x, LODGE.z), LODGE.x, LODGE.z, LODGE.y - 1, LODGE.r + .5);
    for (const [x, z] of LOGS) K.obox(at(x, z), [x - 1.5, z], [x + 1.5, z], 3, 3.2, 3.2, 1.2, K.C.bark);
    K.deck(at(30, 299), 30, 299, 39, 303, SOUTH + .2); K.deck(at(STREAM_X, 139), STREAM_X - 3.5, 139, STREAM_X + 3.5, 142, NORTH + .3);
    for (const x of [176, 226]) K.stones(at(x, ravC(x)), x, ravC(x) - 3, x + 4, ravC(x) + 3, RAV - .1);
    K.hollowLog(at(LOG.x0, LOG.z0), LOG);
    K.chest(at(134, 322), 134, SOUTH, 322);
    // the lookout and its lift
    K.lookout(at(TOWER.x0, TOWER.z0), TOWER); COVEKIT.liftTower(at(LIFT.x0, LIFT.z0), lift);
    // the burnt clearing's gate, leaf piles (the biggest under the middle bridge: secret 2), the falling acorn's root (secret 4)
    K.burntGate(at(316, 265), 317, 260, 270, MID);
    const mid = [(BRIDGES[1].a[0] + BRIDGES[1].b[0]) / 2, (BRIDGES[1].a[1] + BRIDGES[1].b[1]) / 2];
    K.leafPile(at(...mid), mid[0], mid[1], NORTH, 5.5);
    for (const [x, z] of [[78, 352], [205, 300], [230, 372], [60, 214], [250, 228], [100, 160 - 50], [200, 60], [280, 100], [40, 85], [120, 30], [180, 160 - 4]]) K.leafPile(at(x, z), x, z, gAt(x, z), 2.2 + LAND.h1(x, z) * 1.5);
    K.box(at(204, 58), 203, NORTH, 54, 207, NORTH + .8, 62, 0x6a4028);                                                     // the root the acorn rolls to
    for (const [x, y, z] of PINS) K.pin(at(x, z), x, y, z);
    K.chest(at(244.5, 100), 244.5, TH.hollow, 100); K.chest(at(...BRANCH.b), BRANCH.b[0] - 1, BRANCH.y, BRANCH.b[1] - 1); K.chest(at(LODGE.x, LODGE.z), LODGE.x, LODGE.y + 2.8, LODGE.z);
    return S.meshes();
  }
  const TYPE = { name: 'Amberfall', fog: 0xe9cfa4, sky: 0xf4dcae, tint: 0xffffff, base: 'g' };
  const built = {};
  function build(room) {
    const pm = pieces();
    RB.mesh = FORESTKIT.rootback(RB); RB.mesh.position.set(RB.x, RB.y, RB.z); RB.mesh.rotation.y = RB.yaw;
    const sh = FORESTKIT.shafts([[120, 250, MID, 70, 1.6], [60, 330, SOUTH, 62, 2], [205, 120, NORTH, 80, 1.8], [100, 70, NORTH, 76, 1.5], [270, 300, SOUTH, 60, 1.6], [180, 290, MID, 66, 1.2], [40, 160, NORTH, 70, 1.4], [260, 200, MID, 64, 1.5]]);
    const fallsZ = Math.floor(nEdge(FALLS_X)) + .05;
    const falls = FORESTKIT.fallSheet(FALLS_X - 2.4, FALLS_X + 2.4, fallsZ, NORTH - 1, CREEK);
    const R = LAND.room(L, { id: 'amberfall', name: 'Amberfall', type: TYPE, start: room.start || START, exits: EXITS, add: [...pm, RB.mesh, sh, falls], grounds: [...pm, RB.mesh] });
    built.R = R;
    return UPPER.plug(U, R);
  }
  LAND.register('amberfall', build);
  function update(dt, Wd) {
    UPPER.update(U, Wd);
    LAND.update(L, dt, Wd);
    if (Wd) rootback(dt, Wd);
  }
  return {
    id: 'amberfall', name: 'Amberfall', subtitle: 'Level 4 · grey-box',
    room: () => ({ level: 'amberfall', format: 'pip-room', version: 1, id: 'amberfall', name: 'Amberfall', type: 'clover_meadow', size: [W, D], start: { ...START } }),
    update,
    VIEWS: { postcard: { pos: [52, 46, 150], look: [120, 54, 92], fov: 55, hazeNear: 160, hazeFar: 700 },
      top: { pos: [160, 300, 196], look: [160, 0, 192], fov: 84, up: [0, 0, -1], hazeNear: 600, hazeFar: 1400 } },
    L, U, W, D, G, WALK: TRAPS.show, WET, KD, KIND, TRAP: L.TRAP, BACK: L.BACK, ROUTE, ROUTE_CANOPY, START, CONCHS, PINS, RB, MPATH, DENS, SMASH, BRIDGES, lift, upNodes: TRAPS.upNodes,
    surfCell: (x, z) => UPPER.surf(U, x, z), isWater: (x, z) => UPPER.isWater(U, x, z), trapAt: (x, z) => UPPER.trapAt(U, x, z), trapPatches: () => LAND.trapPatches(L)
  };
})();
