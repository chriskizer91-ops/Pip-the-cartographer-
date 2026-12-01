/* ======================= levels/mirrormere/level.js =======================
   Mirrormere, LEVEL 3 (the plan's "Level 3. Mirrormere"): a still lake, rafts, reflections. The calm one.
   248 x 252 m = 62,496 m², five times Conch Cove (Level 0, 96 x 128 m). Grey-box, Dec 1 2026.

   Pip arrives from the east (from Windmill Rise) and crosses a marsh on a boardwalk to the jetty. The mere
   fills the middle and west; its water is at 2 m, the shores at 3.5. North-west, Heron's Weir: the upper pool
   (18 m) spills over a 58 m crest in one white line. A plank walk runs along the crest.
   - Rafts (stand-in for the poled raft: they run fixed lanes, the plan's fallback): jetty to Willow Isle,
     Willow Isle to Heron Point, the south jetty to the belfry. Step on and it sets off; stand at the far
     dock and it comes to fetch you.
   - Wading (stand-in): the lily shallows and the causeway from Willow Isle to the belfry door are shallow
     water Pip walks through. (In the plan the causeway only shows once the three buoys are mapped.)
   - The bell (stand-in): strike it (Attack) and for 25 s the belfry stands whole, stepping stones rise from the
     belfry to the lily shallows, the chest shows on Willow Isle, and the stair (a lift at the door) climbs to the
     top room. When time runs out Pip is set down by the door.
   New room to explore (the plan's sketch was for a small room): a shore all the way round the mere (west
   shore, south shore, the reed beds); the fish ladder up beside the weir (jumps) to the weir walk and the rim;
   the rim walk east above the lake and a long ramp down to the north-east meadow (an upper loop);
   Heron Point; three sounding buoys a jump or two off the shore. */
const LEVEL = (() => {
  const { KIND, clamp, inPoly, lineDist, h1 } = LAND;
  const W = 248, D = 252, WATER = 2, SHORE = 3.5, HIGH = 18;
  const L = LAND.create(W, D), { G, KD, WET, FLOOR, WALK, DECK, SKIP } = L;
  const I = (x, z) => z * W + x, each = fn => LAND.each(L, fn), q = v => Math.round(v * 2) / 2;

  /* ---------------- the plan, in metres ---------------- */
  // the shore: 3.5 m, rising to 8.5 m in the north-east meadow (never steeper than a walk)
  const base = (cx, cz) => SHORE + 5 * clamp((110 - cz) / 80, 0, 1) * clamp((cx - 150) / 50, 0, 1);
  const MERE = [[24, 17], [86, 17], [96, 26], [150, 34], [170, 64], [166, 100], [162, 132], [158, 164], [150, 196], [124, 214], [84, 220], [60, 214], [24, 206], [22, 140], [22, 46]];
  const SHALLOWS = [[22, 166], [64, 170], [84, 204], [76, 222], [24, 212]];    // the lily shallows (wade)
  const MARSH = [[172, 110], [204, 108], [228, 124], [230, 170], [204, 182], [176, 172], [170, 140]];
  const ISLE = { x: 92, z: 84, rx: 18, rz: 14 };                               // Willow Isle
  const BELFRY = { x: 70, z: 132, y: SHORE, w: 7, h: 24, islet: { x0: 64, x1: 76, z0: 126, z1: 138 } };
  const SPIT = { x0: 6, x1: 30, z0: 98, z1: 110 };                              // Heron Point
  const LADDER = { x0: 6, x1: 24, z0: 20, z1: 44, n: 8 };                       // the fish ladder: 8 steps of 1.8 m, 3 m deep
  const LANDING = { x0: 6, x1: 26, z0: 4, z1: 20 };                             // top of the ladder (the way north)
  const POOL = { x0: 26, x1: 86, z0: 4, z1: 14 }, CREST = { x0: 26, x1: 86, z0: 14, z1: 17 };   // the upper pool and the weir crest
  const RIM = { x0: 86, x1: 206, z0: 4, z1: 24 };                               // the rim walk above the lake
  const CAUSEWAY = [[88, 96], [74, 125]];
  const BOARDWALK = [[234, 147], [214, 142], [200, 128], [186, 118], [175, 106]];
  const JETTY = { x0: 150, x1: 174, z0: 100, z1: 105 }, JETTY2 = { x0: 152, x1: 168, z0: 138, z1: 141 }, DECK_Y = 3.4, RAFT_Y = 3.2;
  const RAFTS = [{ a: [148.5, 102.5], b: [111.5, 84.5] }, { a: [72.5, 84.5], b: [31.5, 104.5] }, { a: [150.5, 139.5], b: [77.5, 132.5] }];
  const BUOYS = [[27, 57], [156, 111], [104, 208]];                              // sounding buoys = the survey pins, 2 x 2 floats
  const STONES = [[61, 142], [58, 146], [56, 150], [54, 154], [52, 158], [50, 162], [48, 166]];   // rise during the flip
  const FROG = { x: 46, z: 196 }, HERON = { x: 13, z: 101 }, BELL = { x: 75, z: 127 };
  const START = { x: 236, z: 147, face: 270 };
  const RAMPS = [[[200.5, 24], [200.5, 54], HIGH, q(base(200.5, 54))]];       // rim walk down to the north-east meadow
  const PATHS = [[[236, 150], [236, 200], [220, 232], [160, 236], [110, 232], [88, 226]], [[14, 46], [14, 200]], [[20, 106], [14, 112]],
    [[96, 14], [200.5, 14], [200.5, 24]], [[200.5, 54], [210, 90], [226, 130], [236, 147]]];
  // the way Pip goes from the east road to the Frog Choir stone: boardwalk, jetty, raft, Willow Isle, raft,
  // Heron Point, down the west shore, wading the lily shallows (also the walk-time test)
  const ROUTE = [[236, 147], ...BOARDWALK.slice(1), [165, 102.5], [149, 102.5], 'lift', [108, 84.5], [92, 84.5], [74, 84.5], [72.5, 84.5], 'lift',
    [27, 104.5], [20, 108], [14, 116], [14, 160], [16, 186], [30, 192], [40, 192]];

  /* ---------------- shape the grid ---------------- */
  const inR = (cx, cz, r) => cx > r.x0 && cx < r.x1 && cz > r.z0 && cz < r.z1;
  const ring = P => [...P, P[0]], isleE = (cx, cz) => Math.hypot((cx - ISLE.x) / ISLE.rx, (cz - ISLE.z) / ISLE.rz);
  const WADE = new Uint8Array(W * D);
  each((x, z, cx, cz, i) => {
    const open = (cx > 6 && cx < 242 && cz > 4 && cz < 246) || (cz < 4 && cx > 10 && cx < 16) || (cx > 242 && cz > 144 && cz < 150);
    if (!open) return;
    FLOOR[i] = 1;
    let h = q(base(cx, cz)), k = KIND.grass, wet = 0, wade = 0;
    if (inPoly(cx, cz, MERE)) { h = WATER; wet = 1; }
    if (inPoly(cx, cz, SHALLOWS)) { h = WATER; wet = 1; wade = 1; }
    if (inPoly(cx, cz, MARSH)) { h = WATER + .5; wet = 1; }
    const e = isleE(cx, cz);
    if (e < 1) { h = e < .25 ? 4.5 : e < .5 ? 4 : SHORE; k = KIND.ledge; wet = 0; wade = 0; }
    if (inR(cx, cz, BELFRY.islet)) { h = SHORE; k = KIND.yard; wet = 0; }
    if (inR(cx, cz, SPIT)) { h = SHORE; k = KIND.grass; wet = 0; }
    if (inR(cx, cz, LADDER)) { const s = Math.floor((LADDER.z1 - cz) / 3) + 1; h = +(SHORE + s * (HIGH - SHORE) / LADDER.n).toFixed(2); k = KIND.rock; wet = 0; }
    if (inR(cx, cz, LANDING) || cz < 4) { h = HIGH; k = KIND.ledge; wet = 0; }
    if (inR(cx, cz, POOL) || inR(cx, cz, CREST)) { h = HIGH; wet = 1; }
    if (inR(cx, cz, RIM)) { h = HIGH; k = KIND.ledge; wet = 0; }
    if (!wet && lineDist(cx, cz, CAUSEWAY) < 1.6 && e >= 1 && !inR(cx, cz, BELFRY.islet)) {}
    if (lineDist(cx, cz, CAUSEWAY) < 1.6 && e >= 1 && !inR(cx, cz, BELFRY.islet)) { h = WATER; wet = 1; wade = 1; }
    G[i] = h; KD[i] = k; WET[i] = wet; WADE[i] = wade;
  });
  // beaches: land near wading water slopes down to it in half metres, so Pip can walk in and out
  each((x, z, cx, cz, i) => {
    if (!FLOOR[i] || WET[i] || G[i] > 6) return;
    const d = Math.min(inPoly(cx, cz, SHALLOWS) ? 99 : lineDist(cx, cz, ring(SHALLOWS)), lineDist(cx, cz, CAUSEWAY) - 1.6);
    if (d < 10) { G[i] = Math.min(G[i], q(2 + Math.max(0, d) * .15)); KD[i] = G[i] < 3 ? KIND.beach : KD[i]; }
  });
  LAND.walls(L, { rimAt: (cx, cz) => 24 + 10 * clamp((200 - cz) / 180, 0, 1), extra: (cx, cz, h) => cz < 4 ? Math.max(h, 30) : h });
  LAND.paths(L, PATHS);
  LAND.ramps(L, RAMPS);

  /* ---------------- where Pip can stand ---------------- */
  LAND.walk(L);
  const setDeck = (i, top) => { WALK[i] = top; DECK[i] = 1; };
  each((x, z, cx, cz, i) => {
    if (WADE[i]) setDeck(i, WATER - .35);                                                       // wading: Pip stands in the water
    if (inR(cx, cz, JETTY) || inR(cx, cz, JETTY2)) setDeck(i, DECK_Y);
    if (lineDist(cx, cz, BOARDWALK) < 1.3) setDeck(i, DECK_Y);
    if (inR(cx, cz, CREST)) setDeck(i, HIGH + .4);                                              // the weir walk
  });
  for (const [bx, bz] of BUOYS) for (let z = bz - 1; z < bz + 1; z++) for (let x = bx - 1; x < bx + 1; x++) { const i = I(x, z); setDeck(i, WATER + .5); SKIP[i] = 1; }
  for (const [sx, sz] of STONES) for (let z = sz - 1; z < sz + 1; z++) for (let x = sx - 1; x < sx + 1; x++) SKIP[I(x, z)] = 1;
  const towerSq = (cx, cz) => Math.abs(cx - BELFRY.x) < 3.5 && Math.abs(cz - BELFRY.z) < 3.5;
  LAND.block(L, towerSq);
  LAND.block(L, (cx, cz) => Math.abs(cx - FROG.x) < 1.6 && Math.abs(cz - FROG.z) < 1.6);
  LAND.block(L, (cx, cz) => Math.abs(cx - HERON.x) < 1 && Math.abs(cz - HERON.z) < 1);
  LAND.block(L, (cx, cz) => Math.abs(cx - BELL.x) < 1 && Math.abs(cz - BELL.z) < 1);
  // trees and reeds (trees are solid; reeds are not)
  const TREES = [], REEDS = [], lines = [ROUTE.filter(p => p !== 'lift'), ...PATHS, BOARDWALK];
  const WILLOWS = [[30, 150], [16, 74], [124, 30], [174, 56], [178, 92], [156, 186], [100, 228], [60, 226], [16, 130], [140, 228], [176, 200], [30, 226]];
  for (const [x, z] of WILLOWS) { const i = I(x, z); if (FLOOR[i] && !WET[i] && !lines.some(ln => lineDist(x + .5, z + .5, ln) < 4)) { TREES.push(['willow', x + .5, z + .5, .8 + h1(x, z) * .3]); WALK[i] = LAND.BLOCK; } }
  for (let gz = 28; gz < 244; gz += 8) for (let gx = 10; gx < 240; gx += 8) {
    const x = Math.floor(gx + h1(gx, gz) * 6), z = Math.floor(gz + h1(gz, gx) * 6), i = I(x, z), cx = x + .5, cz = z + .5;
    if (!FLOOR[i] || WET[i] || DECK[i] || WALK[i] >= LAND.BLOCK || KD[i] === KIND.sand || KD[i] === KIND.rock || G[i] > 12 || isleE(cx, cz) < 1.2 || inR(cx, cz, SPIT)) continue;
    if (lines.some(ln => lineDist(cx, cz, ln) < 4.5)) continue;
    const marshy = cx > 160 && cz > 180 || lineDist(cx, cz, ring(MARSH)) < 6;
    if (marshy) { if (h1(gx * 5, gz) > .25) REEDS.push([cx, cz, Math.floor(h1(gz, gx * 3) * 9)]); continue; }
    if (h1(gx * 3, gz * 7) < .55) continue;
    TREES.push([h1(gz, gx * 5) > .75 ? 'birch' : 'oak', cx, cz, .85 + h1(x, z) * .35]); WALK[i] = LAND.BLOCK;
  }
  // the stair inside the belfry (a lift at its door, working only during the flip) and the top room
  const stairLow = G[I(69, 127)];
  const stair = LAND.lift(L, { x0: 69, x1: 71, z0: 127, z1: 129, low: stairLow, high: stairLow + BELFRY.h - 4, speed: 4 });

  /* ---------------- no dead ends, with the rafts ----------------
     The same check as LAND.traps, plus the raft lanes: the squares beside each end of a lane join the squares
     beside the other end, both ways. (Asked for in PROGRESS.md: LAND.traps taking extra links.) */
  const raftSq = (cx, cz) => { const o = []; for (let z = Math.floor(cz - 1.5) - 1; z <= Math.floor(cz + 1.5); z++) for (let x = Math.floor(cx - 1.5) - 1; x <= Math.floor(cx + 1.5); x++) o.push([x, z]); return o; };
  function traps() {
    const { BACK, TRAP } = L, climb = PLAY.CLIMB.one - .1; BACK.fill(0); TRAP.fill(0);
    const standable = i => WALK[i] < LAND.BLOCK && (!WET[i] || DECK[i]);
    const links = new Map(), link = (a, b) => { (links.get(a) || links.set(a, []).get(a)).push(b); };
    for (const lf of L.lifts) { const bottom = [], top = [];
      each((x, z, cx, cz, i) => { if (x >= lf.x0 && x < lf.x1 && z >= lf.z0 && z < lf.z1) bottom.push(i); else if (x >= lf.x0 - 1 && x <= lf.x1 && z >= lf.z0 - 1 && z <= lf.z1 && Math.abs(WALK[i] - lf.high) < .6) top.push(i); });
      for (const a of bottom) for (const b of top) { link(a, b); link(b, a); } }
    for (const r of RAFTS) {
      const side = p => raftSq(...p).map(([x, z]) => I(x, z)).filter(i => standable(i) && Math.abs(WALK[i] - RAFT_Y) < 1);
      const A = side(r.a), B = side(r.b); for (const a of A) for (const b of B) { link(a, b); link(b, a); }
    }
    const s0 = I(Math.floor(START.x), Math.floor(START.z)), qu = [s0]; BACK[s0] = 1;
    for (let hh = 0; hh < qu.length; hh++) {
      const b = qu[hh], x = b % W, z = (b - x) / W;
      for (const [dx, dz] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { const nx = x + dx, nz = z + dz; if (nx < 0 || nz < 0 || nx >= W || nz >= D) continue; const a = nz * W + nx;
        if (!BACK[a] && standable(a) && WALK[b] <= WALK[a] + climb + 1e-3) { BACK[a] = 1; qu.push(a); } }
      for (const a of links.get(b) || []) if (!BACK[a]) { BACK[a] = 1; qu.push(a); }
    }
    for (let i = 0; i < W * D; i++) if (standable(i) && !BACK[i] && !SKIP[i]) TRAP[i] = 1;
  }
  traps();

  /* ---------------- the moving parts: rafts and the bell's flip ---------------- */
  for (const r of RAFTS) { r.len = Math.hypot(r.b[0] - r.a[0], r.b[1] - r.a[1]); r.s = 0; r.at = 'a'; r.t = 0; r.carried = false; r.ready = true; r.mesh = null; }
  const raftPos = r => [r.a[0] + (r.b[0] - r.a[0]) * r.s / r.len, r.a[1] + (r.b[1] - r.a[1]) * r.s / r.len];
  // a raft is ground over its true footprint (3 x 3 m, a little margin); isWater is asked about whole squares,
  // so a square counts as raft if the raft covers any of it
  function raftAt(x, z) { for (const r of RAFTS) { const [cx, cz] = raftPos(r); if (Math.abs(x - cx) < 1.6 && Math.abs(z - cz) < 1.6) return r; } return null; }
  function raftOnSq(x, z) { for (const r of RAFTS) { const [cx, cz] = raftPos(r); if (x + 1 > cx - 1.5 && x < cx + 1.5 && z + 1 > cz - 1.5 && z < cz + 1.5) return r; } return null; }
  const surf = (x, z) => raftAt(x, z) ? RAFT_Y : LAND.surf(L, x, z);
  const isWater = (x, z) => raftOnSq(x, z) ? false : LAND.isWater(L, x, z);
  // for the walk test: 'top' once the raft Pip rode has reached the far dock
  const ride = { get state() { return RAFTS.some(r => r.carried && r.at !== 'go') ? 'top' : 'down'; } };
  let flip = 0, sunk = null, whole = null, isleChest = null;
  const stoneSq = []; for (const [sx, sz] of STONES) for (let z = sz - 1; z < sz + 1; z++) for (let x = sx - 1; x < sx + 1; x++) stoneSq.push(I(x, z));
  const topSq = []; each((x, z, cx, cz, i) => { if (towerSq(cx, cz)) topSq.push(i); });
  function setFlip(on) {
    for (const i of stoneSq) { WALK[i] = on ? WATER + .6 : WATER; DECK[i] = on ? 1 : 0; }
    for (const i of topSq) WALK[i] = on ? stair.high : LAND.BLOCK;
    if (sunk) { sunk.visible = !on; whole.visible = on; isleChest.visible = on; stones.visible = on; }
  }
  let stones = null;
  function update(dt, Wd) {
    if (!Wd) return;
    const p = Wd.pip.position;
    // the bell: an attack within reach rings it
    if (!flip && Wd.pip.userData.act === 'attack' && Math.hypot(p.x - BELL.x - .5, p.z - BELL.z - .5) < 2.6) { flip = 25; setFlip(true); }
    if (flip) { flip = Math.max(0, flip - dt);
      if (!flip) { const up = Wd.py > stairLow + 2 && Math.abs(p.x - BELFRY.x) < 4.5 && Math.abs(p.z - BELFRY.z) < 4.5; setFlip(false);
        if (up) { p.set(72.5, 0, 127.5); Wd.py = surf(72.5, 127.5); p.y = Wd.py; Wd.air = false; Wd.vy = 0; } } }
    if (!flip) stair.t = 0;                                                                    // the stair only works during the flip
    LAND.update(L, dt, Wd);
    if (!flip && (stair.state === 'up' || stair.state === 'top')) stair.state = 'lower';
    // rafts: step on and it sets off for the other end; stand at the far end and it comes to fetch you
    for (const r of RAFTS) {
      const on = raftAt(p.x, p.z) === r && Math.abs(Wd.py - RAFT_Y) < .8 && !Wd.air;
      if (Wd.pop) r.carried = false;
      if (!on && r.at !== 'go') { r.carried = false; r.ready = true; }
      if (r.at !== 'go') {
        // it sets off once Pip stands still on it (not while he walks across it, and not straight after a ride)
        const far = r.at === 'a' ? r.b : r.a, waiting = !on && !Wd.air && Math.hypot(p.x - far[0], p.z - far[1]) < 4.5;
        const still = on && r.ready && Math.hypot(Wd.vel.x, Wd.vel.z) < .3;
        r.t = still || waiting ? r.t + dt : 0;
        if ((still && r.t > .6) || (waiting && r.t > 1)) { r.to = r.at === 'a' ? 'b' : 'a'; r.at = 'go'; r.carried = on; r.t = 0; }
      } else {
        const [x0, z0] = raftPos(r); r.s = clamp(r.s + (r.to === 'b' ? 1 : -1) * 4 * dt, 0, r.len); const [x1, z1] = raftPos(r);
        if (r.carried && !Wd.pop) { p.x += x1 - x0; p.z += z1 - z0; Wd.target = null; }
        if (r.s === 0 || r.s === r.len) { r.at = r.to; r.ready = !r.carried; }
      }
      if (r.mesh) { const [cx, cz] = raftPos(r); r.mesh.position.set(cx, RAFT_Y, cz); }
    }
  }

  /* ---------------- the grey boxes ---------------- */
  function pieces() {
    const P = [], C = [], K = WETKIT, MK = MEADOWKIT, walkAt = (x, z) => WALK[I(Math.floor(x), Math.floor(z))], gAt = (x, z) => G[I(clamp(Math.floor(x), 0, W - 1), clamp(Math.floor(z), 0, D - 1))];
    const decks = [], dposts = [];
    each((x, z, cx, cz, i) => { if (DECK[i] && !WADE[i] && !SKIP[i]) { decks.push([x, z, WALK[i]]); if ((x + z * 3) % 5 === 0 && WET[i]) dposts.push([cx, cz, WALK[i]]); } });
    K.planks(P, C, decks); K.posts(P, C, dposts, 2.4);
    K.weir(P, C, CREST.x0, CREST.x1, CREST.z0, CREST.z1, HIGH + .4);
    const steps = []; for (let s = 1; s <= LADDER.n; s++) steps.push([LADDER.x1 - 4, LADDER.z1 - s * 3, LADDER.x1, LADDER.z1 - s * 3 + 3, SHORE + s * (HIGH - SHORE) / LADDER.n]);
    K.ladderPools(P, C, steps);
    K.willow(P, C, ISLE.x, gAt(ISLE.x, ISLE.z), ISLE.z, 1.5);                                      // the great willow
    for (const [kind, x, z, s] of TREES) kind === 'willow' ? K.willow(P, C, x, gAt(x, z), z, s) : MK.tree(P, C, kind, x, gAt(x, z), z, s);
    for (const [x, z, seed] of REEDS) K.reeds(P, C, x, gAt(x, z), z, 7, seed);
    for (let k = 0; k < 40; k++) { const x = 26 + h1(k, 3) * 52, z = 172 + h1(3, k) * 42; if (inPoly(x, z, SHALLOWS) && Math.hypot(x - FROG.x, z - FROG.z) > 5) K.lilyPad(P, C, x, WATER + .02, z, .6 + h1(k, k) * .6); }
    K.frogStone(P, C, FROG.x, WATER, FROG.z);
    K.heron(P, C, HERON.x, gAt(HERON.x, HERON.z), HERON.z);
    for (const [x, z] of BUOYS) K.buoy(P, C, x, WATER + .5, z);
    K.bell(P, C, BELL.x + .5, gAt(BELL.x, BELL.z), BELL.z + .5);
    MK.marker(P, C, 158, DECK_Y, 100.8, 0x6aa84a, 0xe8d8a0);                                       // Fennimore the frog fisher, on the jetty
    for (const [x, z] of [[205, 132], [190, 120]]) { MK.marker(P, C, x, DECK_Y, z, 0x7f9a5a, 0x9ab86a); }   // Mosslugs on the boardwalk
    MK.chest(P, C, 18, HIGH, 10);                                                                    // the weir's chest (the heron's sluice, later)
    return K.mesh(P, C);
  }
  function movers() {
    const out = [];
    for (const r of RAFTS) { r.mesh = WETKIT.raft(); const [cx, cz] = raftPos(r); r.mesh.position.set(cx, RAFT_Y, cz); out.push(r.mesh); }
    sunk = WETKIT.belfryLeaning(BELFRY); whole = WETKIT.belfryWhole(BELFRY); whole.visible = false; out.push(sunk, whole);
    const P = [], C = []; MEADOWKIT.chest(P, C, ISLE.x + 5, G[I(ISLE.x + 5, ISLE.z + 3)], ISLE.z + 3); isleChest = WETKIT.mesh(P, C); isleChest.visible = false; out.push(isleChest);
    const S = [], SC = []; for (const [sx, sz] of STONES) LAND.boxTo(S, SC, sx - 1, WATER - 1, sz - 1, sx + 1, WATER + .6, sz + 1, 0xa8a090); stones = WETKIT.mesh(S, SC); stones.visible = false; out.push(stones);
    return out;
  }
  const TYPE = { name: 'Mirrormere', fog: 0xcad8e2, sky: 0xa8d4ee, tint: 0xffffff, base: 'g' };
  function build(room) {
    const pm = pieces(), mv = movers();
    const R = LAND.room(L, { id: 'mirrormere', name: 'Mirrormere', type: TYPE, start: room.start || START,
      exits: [{ side: 'e', at: 144, w: 6 }, { side: 'n', at: 10, w: 6 }], add: [pm, ...mv], grounds: [pm] });
    R.surfAt = surf; R.isWater = isWater;                                                           // rafts are ground wherever they are
    return R;
  }
  LAND.register('mirrormere', build);
  return {
    id: 'mirrormere', name: 'Mirrormere', subtitle: 'Level 3 · grey-box',
    room: () => ({ level: 'mirrormere', format: 'pip-room', version: 1, id: 'mirrormere', name: 'Mirrormere', type: 'clover_meadow', size: [W, D], start: { ...START } }),
    update,
    VIEWS: { postcard: { pos: [204, 24, 150], look: [70, 12, 74], fov: 46, hazeNear: 150, hazeFar: 800 }, top: { pos: [124, 380, 126], look: [124, 0, 126], fov: 40, up: [0, 0, -1], hazeNear: 600, hazeFar: 1200 } },
    L, W, D, G, WALK, WET, KD, KIND, TRAP: L.TRAP, BACK: L.BACK, ROUTE, START, BUOYS, RAFTS, lift: ride, stair, ring: () => setFlip(true) || (flip = 25),
    surfCell: (x, z) => surf(x, z), isWater, trapAt: (x, z) => LAND.trapAt(L, x, z), trapPatches: () => LAND.trapPatches(L)
  };
})();
