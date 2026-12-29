/* ======================= levels/mirrormere/level.js =======================
   Mirrormere, LEVEL 3 (the plan's "Level 3. Mirrormere"): a still lake, rafts, reflections. The calm one.
   248 x 252 m = 62,496 m², five times Conch Cove (Level 0, 96 x 128 m). Grey-box, Dec 1 2026.

   Pip arrives from the east (from Windmill Rise) and crosses a marsh on a boardwalk to the jetty. The mere
   fills the middle and west; its water is at 2 m, the shores at 3.5. North-west, Heron's Weir: the upper pool
   (18 m) spills over a 58 m crest in one white line. A plank walk runs along the crest.
   - The Frog Choir: four frogs on lily pads sing in order; hop the same way and a prize rises from the lily shallows.
   - Two nooks in the cliffs (the west shore, the east meadow), each behind a cracked boulder.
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
  const BELFRY = { x: 71, z: 133, y: SHORE, s: 2.8, hx: 6.6, hz: 5.3, room: 4.6, floor: 6.5, bell: 2, islet: { x0: 62, x1: 80, z0: 124, z1: 142 } };   // the real belfry at 2.8 times (34 m to the finial); hx/hz its walls, room the bell room's half-width, floor its height in the model   // Christopher: bigger (Dec 1)
  const SPIT = { x0: 6, x1: 30, z0: 98, z1: 110 };                              // Heron Point
  const LADDER = { x0: 6, x1: 24, z0: 20, z1: 44, n: 8 };                       // the fish ladder: 8 steps of 1.8 m, 3 m deep
  const LANDING = { x0: 6, x1: 26, z0: 4, z1: 20 };                             // top of the ladder (the way north)
  const POOL = { x0: 26, x1: 86, z0: 4, z1: 14 }, CREST = { x0: 26, x1: 86, z0: 14, z1: 17 };   // the upper pool and the weir crest
  const RIM = { x0: 86, x1: 206, z0: 4, z1: 24 };                               // the rim walk above the lake
  const CAUSEWAY = [[88, 96], [76, 124]];
  const BOARDWALK = [[234, 147], [214, 142], [200, 128], [186, 118], [175, 106]];
  const JETTY = { x0: 150, x1: 174, z0: 100, z1: 105 }, JETTY2 = { x0: 152, x1: 168, z0: 138, z1: 141 }, DECK_Y = 3.4, RAFT_Y = 3.2;
  const RAFTS = [{ a: [148.5, 102.5], b: [111.5, 84.5] }, { a: [72.5, 84.5], b: [31.5, 104.5] }, { a: [150.5, 139.5], b: [81.5, 133.5] }];
  const BUOYS = [[27, 57], [156, 111], [104, 208]];                              // sounding buoys = the survey pins, 2 x 2 floats
  const STONES = [[60, 146], [57, 150], [55, 154], [53, 158], [51, 162], [49, 166]];   // rise during the flip
  const DIG = [89.5, 88.5];                                                          // the X: on the great willow's isle, shown once the three buoys are mapped
  const FROG = { x: 46, z: 196 }, HERON = { x: 13, z: 101 }, BELL = { x: 71, z: 126.6, reach: 2.4 };   // BELL: strike the belfry at its door (its old bell still hangs inside)
  const LPOOLS = Array.from({ length: 8 }, (_, k) => [LADDER.x1 - 4, LADDER.z1 - (k + 1) * 3 + .3, LADDER.x1 - .2, LADDER.z1 - k * 3 - .1, SHORE + (k + 1) * (HIGH - SHORE) / LADDER.n]);   // the fish ladder's pools
  /* the Frog Choir: four frogs on lily pads round the singing stone. They sing in order (SONG); hop from pad to pad the way
     they sing and their thank-you rises on the small stone by the shore side. */
  const PADS = [[46, 191], [51, 196], [46, 201], [41, 196]], SONG = [3, 1, 0, 2], CHOIR = { x: 40.6, z: 190.4 };
  const PRIZE = { k: 'heart_container', flag: 'heart.mere', x: CHOIR.x, z: CHOIR.z, y: WATER + .05, rot: 215 };
  // two nooks in the cliffs, each behind a cracked boulder: x0, z0, x1, z1, then the boulder, then the chest
  const NOOKS = [[3, 150, 6, 153, 6.9, 151.5, 4.1, 151.5], [242, 101, 245, 104, 241.1, 102.5, 243.9, 102.5]];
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
  L.secretFloor = (x, z) => lineDist(x, z, CAUSEWAY) < 2.4; L.secretOpen = () => J.get('pins.mere') >= 3;   // the causeway shows once the mere is mapped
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
  for (const [x0, z0, x1, z1, bx, bz] of NOOKS) { const y = G[I(Math.floor(bx), Math.floor(bz))]; for (let z = z0; z < z1; z++) for (let x = x0; x < x1; x++) { const i = I(x, z); G[i] = y; KD[i] = KIND.rock; WET[i] = 0; } }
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
  const towerSq = (cx, cz) => Math.abs(cx - BELFRY.x) < BELFRY.hx && Math.abs(cz - BELFRY.z) < BELFRY.hz;
  const roomSq = (cx, cz) => Math.abs(cx - BELFRY.x) < BELFRY.room && Math.abs(cz - BELFRY.z) < BELFRY.room &&   // the bell room (and the row by the stair),
    !(Math.abs(cx - BELFRY.x) < BELFRY.bell && Math.abs(cz - BELFRY.z) < BELFRY.bell);                            // round the hanging bell
  LAND.block(L, towerSq);
  LAND.block(L, (cx, cz) => Math.abs(cx - FROG.x) < 1.6 && Math.abs(cz - FROG.z) < 1.6);
  LAND.block(L, (cx, cz) => Math.abs(cx - HERON.x) < 1.6 && Math.abs(cz - HERON.z) < 1.6);
  // the stair inside the belfry (a lift at its door, working only during the flip) and the top room
  const stairLow = G[I(70, 126)];
  const stair = LAND.lift(L, { x0: 70, x1: 72, z0: 126, z1: 128, low: stairLow, high: BELFRY.y + BELFRY.floor * BELFRY.s, speed: 6 });   // up to the bell room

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
  /* Christopher's ruins (shared/cast.js): a drowned watchtower leaning in the north of the mere, and one great oak over the
     south-east meadow. */
  CAST.place(L, { ruins: [{ k: 'tower', x: 126, z: 54, rot: 200, s: 1.1, sink: 5.6, tilt: 5, lean: 5 }, { k: 'oak', x: 192, z: 206, s: .5, rot: 40, clear: 8 }] });
  // half the south-east lake was never drawn: bare paper from its south shore out past an islet no jump reaches: a bridge
  DRAW.patch(L, 'mirrormere', { n: 'lake', box: [184, 150, 218, 189], y: WATER + .5, max: 8, land: [{ box: [197, 156, 203, 162], h: 4.5, k: KIND.grass, round: 3 }], on: (cx, cz) => ((cx - 201) / 15) ** 2 + ((cz - 167) / 16) ** 2 < 1 && WET[I(Math.floor(cx), Math.floor(cz))] === 1, board: [203.4, 183.6, 0],
    ink: 32, chests: [[200, 158.4, 'coins25']], ghost: [[[201, 183], [200.4, 160.5]]], after: traps });
  GLIDE.stones(L, 'mirrormere');                                    // the sky stones (shared/glide.js)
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
  const topSq = []; each((x, z, cx, cz, i) => { if (roomSq(cx, cz)) topSq.push(i); });
  function setFlip(on) {
    for (const i of stoneSq) { WALK[i] = on ? WATER + .6 : WATER; DECK[i] = on ? 1 : 0; }
    for (const i of topSq) WALK[i] = on ? stair.high : LAND.BLOCK;
    if (sunk) { sunk.visible = !on; whole.visible = on; stones.visible = on; if (on) whole.userData.play('ring'); }
    if (pop) { pop.chests[1].m.visible = on && !pop.chests[1].opened; const sh = pop.items[0]; if (!sh.got) sh.m.visible = on; }
    for (const m of flipOnly) m.visible = on;   // the isle's chest and the Thistle Shield exist only in the flip
  }
  let stones = null;
  const RAFT_SY = 2.15, RAFT_BASE = RAFT_Y - .557 * RAFT_SY;                                     // the real log raft, deepened so it sits in the water
  function update(dt, Wd) {
    if (!Wd) return;
    const p = Wd.pip.position;
    // the bell: an attack within reach rings it
    if (!flip && Wd.pip.userData.act === 'attack' && Math.hypot(p.x - BELL.x, p.z - BELL.z) < BELL.reach) { flip = 25; setFlip(true);
      MEADOWKIT.say(J.set('mere.belfryRung') ? 'Bong! The old bell rings out over the mere, and the belfry stands whole!' : 'Bong! The belfry stands whole again!'); }
    const t = LAND.TIME.value; for (const m of [sunk, whole]) m?.userData.anim(m, t, false, dt);
    if (flip) { flip = Math.max(0, flip - dt);
      if (!flip) { const up = Wd.py > stairLow + 2 && Math.abs(p.x - BELFRY.x) < BELFRY.hx + 1 && Math.abs(p.z - BELFRY.z) < BELFRY.hz + 1.5; setFlip(false);
        if (up) { p.set(74.5, 0, 126.5); Wd.py = surf(74.5, 126.5); p.y = Wd.py; Wd.air = false; Wd.vy = 0; } } }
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
      if (r.mesh) { const [cx, cz] = raftPos(r); r.mesh.position.set(cx, RAFT_BASE, cz); }
    }
  }

  /* ---------------- built from timber and stone (levels/meadow-kit.js) ---------------- */
  function pieces() {
    const P = [], C = [], MK = MEADOWKIT, gAt = (x, z) => G[I(clamp(Math.floor(x), 0, W - 1), clamp(Math.floor(z), 0, D - 1))];
    // the weir walk: boards the length of the crest on driven piles, and the old sluice piers along its brink
    MK.woodBridge(P, C, CREST, () => HIGH + .4, { rails: 'rope', every: 3.1, over: .02 });
    for (let x = CREST.x0 + 5; x < CREST.x1 - 3; x += 7) for (const z of [CREST.z0 - .1, CREST.z1 + .05]) { MK.timber(P, C, [x, HIGH - 1.7, z], [x, HIGH + .1, z], .34, .34, { round: true, k: .9 }); MK.knot(P, C, [x, HIGH - .15, z], .34, .16); }
    for (let x = CREST.x0 + 6; x < CREST.x1 - 2; x += 12) { for (let r = 0; r < 5; r++) MK.rock(P, C, x, HIGH - 2 + r * .82, CREST.z1 + .62, .72 - r * .04, .8, .66 - r * .03, { seed: x + r * 3, rot: (r % 2 ? .08 : -.07), cut: r === 4 ? .7 : .95 }); MK.moss(P, C, x, HIGH + 2.08, CREST.z1 + .6, .62, x, .8); }
    // the fish ladder's pools: a rim of stones round each (the water in them is one more mesh)
    for (const [x0, z0, x1, z1, y] of LPOOLS) for (const [a, b] of [[[x0, z0], [x1, z0]], [[x1, z0], [x1, z1]], [[x0, z1], [x0, z0]]]) { const len = Math.hypot(b[0] - a[0], b[1] - a[1]), n = Math.round(len / .8); for (let j = 0; j < n; j++) { const t = (j + .5) / n, x = a[0] + (b[0] - a[0]) * t, z = a[1] + (b[1] - a[1]) * t; MK.rock(P, C, x, y - .15, z, .43, .62 + .2 * h1(x * 3, z), .28, { rot: b[0] === a[0] ? 1.57 : 0, seed: x * 5 + z * 3 }); if (h1(z, x * 2) > .66) MK.moss(P, C, x, y + .52, z, .3, x + z, .4); } }
    // the sounding floats Pip stands on: boards on two red-painted barrels, moored under the pin (the bell buoy itself is the real model, beside it)
    for (const [x, z] of BUOYS) { const y = WATER + .5; for (let j = 0; j < 5; j++) MK.timber(P, C, [x - 1.12, y - .08, z - .9 + j * .45], [x + 1.12, y - .08, z - .9 + j * .45], .42, .16, { plank: true, k: 1.3 + .1 * (j % 2) });
      for (const s of [-1, 1]) { const px = x + s * .72; MK.timber(P, C, [px, y - .46, z - 1.15], [px, y - .46, z + 1.15], .72, .62, { round: true, hex: 0xe4583c, k: 1.25 }); for (const q of [-.7, 0, .7]) MK.timber(P, C, [px, y - .46, z + q - .07], [px, y - .46, z + q + .07], .77, .67, { round: true, hex: 0xffffff, k: 1.5, end: false }); } }
    // the Frog Choir's own small stone, where its thank-you rises, and the two nooks in the cliffs have nothing to draw
    MK.rock(P, C, CHOIR.x, WATER - 1.7, CHOIR.z, 1.15, 1.76, 1.05, { seed: 5, rot: .4, cut: .78, rough: .3, k: .92 }); for (const [dx, dz, r] of [[1.1, .5, .62], [-.95, .8, .5], [.3, -1.15, .56]]) { MK.lump(P, C, CHOIR.x + dx, WATER - .1, CHOIR.z + dz, r, r * .75, r * .85, [0xb3a894, 0xa09584, 0xc4b9a4], dx * 9 + dz); MK.moss(P, C, CHOIR.x + dx, WATER - .1 + r * .62, CHOIR.z + dz, r * .55, dz * 7, .25); }
    return MK.mesh(P, C);
  }
  function movers() {
    const out = [];
    for (const r of RAFTS) { r.mesh = MODELS.makeLogRaft(); r.mesh.scale.set(1.08, RAFT_SY, 1.08); const [cx, cz] = raftPos(r); r.mesh.position.set(cx, RAFT_BASE, cz); out.push(r.mesh); }
    // the real belfry: the sunk one (its water line on the mere) and the whole one (on the islet, its door to the stair), turned to face south
    sunk = MODELS.makeSunkenBelfry({ state: 'sunk' }); sunk.scale.setScalar(BELFRY.s); sunk.position.set(BELFRY.x, WATER - sunk.userData.water * BELFRY.s, BELFRY.z); sunk.rotation.y = Math.PI;
    whole = MODELS.makeSunkenBelfry({ state: 'whole' }); whole.scale.setScalar(BELFRY.s); whole.position.set(BELFRY.x, BELFRY.y, BELFRY.z); whole.rotation.y = Math.PI; whole.visible = false;
    out.push(sunk, whole);
    const S = [], SC = [], MK = MEADOWKIT; for (const [sx, sz] of STONES) { MK.rock(S, SC, sx, WATER - 1, sz, 1.08, 1.6, 1.06, { seed: sx + sz, rot: .1 * Math.sin(sx), flat: true, cut: .9 }); MK.moss(S, SC, sx + .6, WATER + .56, sz - .6, .4, sx, .4); } stones = MK.mesh(S, SC); stones.visible = false; out.push(stones);
    return out;
  }
  /* ---------------- plants (detail): grown by rules over the land, merged per area, swaying ----------------
     f.water is metres to open water. Weeping willows and cattails line the water; long grass and ferns near it;
     oaks and birches further back; flower bushes along the paths. The great willow stands on Willow Isle. */
  const soft = f => f.k === KIND.grass || f.k === KIND.ledge;
  const PLANT_RULES = [
    { shape: 'willow', every: 11, size: [.8, 1.2], solid: .7, p: f => soft(f) && f.water < 5 && f.path > 2 ? .45 : 0 },
    { shape: 'oak', every: 11, size: [.85, 1.3], solid: .45, p: f => soft(f) && f.water > 9 && f.path > 4 && f.h < 12 ? .3 : 0 },
    { shape: 'pine', every: 9, size: [.8, 1.3], solid: .35, p: f => soft(f) && f.h >= 17 && f.path > 3 ? .35 : 0 },   // pines on the rim
    { shape: 'birch', every: 14, size: [.8, 1.2], solid: .3, p: f => soft(f) && f.water > 5 && f.path > 3 ? .15 : 0 },
    { shape: 'cattails', every: 2, size: [.8, 1.2], p: f => (soft(f) || f.k === KIND.beach) && f.water < 2.5 ? .5 : 0 },   // the real cattails
    { shape: 'tallgrass', every: 1.4, size: [.8, 1.3], p: f => !soft(f) ? 0 : f.water < 7 ? .35 : .06 },
    { shape: 'tuft', every: 1.7, size: [.8, 1.4], p: f => soft(f) ? .4 : f.k === KIND.beach ? .1 : 0 },
    { shape: 'flowers', every: 2.6, size: [.8, 1.2], p: f => soft(f) && f.water > 6 ? .2 : 0 },
    { shape: 'fernclump', every: 3.4, size: [.7, 1.1], p: f => soft(f) && (f.water < 4 || f.cliff < 2) ? .25 : 0 },   // the real fern clumps
    { shape: 'driftwood', every: 12, size: [.8, 1.2], solid: .6, p: f => f.k === KIND.beach && f.water < 5 && f.path > 1.5 ? .6 : 0 },   // washed up on the shore
    { shape: 'bush', every: 8, size: [.8, 1.2], solid: .5, p: f => soft(f) && f.path > 1.5 && f.path < 4 ? .2 : 0 },
    { shape: 'boulder', every: 12, size: [.7, 1.3], solid: .8, p: f => f.rim ? 0 : f.cliff < 2 ? .22 : .01 },
    { shape: 'rock', every: 6, size: [.7, 1.4], p: f => f.rim ? .02 : f.cliff < 3 ? .12 : f.water < 2 ? .06 : .02 }
  ];
  const nook = sp => NOOKS.some(n => Math.hypot(sp.x - n[4], sp.z - n[5]) < 4);
  const docks = RAFTS.flatMap(r => [r.a, r.b]).concat([[BELL.x, BELL.z], [70.5, 126.5]]);
  const tweak = sp => nook(sp) || (sp.solid && sp.x > 8 && sp.x < 27 && sp.z < 22) ? null :   // (the way in from the north looks out over the whole mere)
     sp.solid && (isleE(sp.x, sp.z) < 1.1 || docks.some(([x, z]) => Math.hypot(sp.x - x, sp.z - z) < 5)) ? null : sp;   // keep the isle and the docks clear
  const GREAT = { shape: 'willow', x: 94, y: G[I(94, 78)], z: 78, rot: 1, s: 1.6, solid: .7 };       // the great willow
  const LILIES = []; for (let k = 0; k < 40; k++) { const x = 26 + h1(k, 3) * 52, z = 172 + h1(3, k) * 42; if (inPoly(x, z, SHALLOWS) && Math.hypot(x - FROG.x, z - FROG.z) > 5) LILIES.push({ shape: 'lilypad', x, y: WATER + .02, z, rot: h1(k, 7) * 6.28, s: (.6 + h1(k, k) * .6) / .467 }); }
  PADS.forEach(([x, z], k) => LILIES.push({ shape: 'lilypad', x, y: WATER + .03, z, rot: k * 1.57 + .8, s: 2.9 }));   // the choir's pads
  /* ---------------- who and what is here (populate) ----------------
     Coins along the boardwalk and jetty, over the raft lanes (picked up as you ride), on the isles, the buoys, the
     fish ladder steps, the weir walk and the rim. Chests: the weir landing; Willow Isle's (only during the flip,
     as the plan's "chest that is not there"); one hidden in the south-east reeds, where the Glimmerwing leads.
     The Thistle Shield waits in the belfry's top room. Thornbugs on dry ground, Mosslugs (stand-ins) on the
     north-east shore and in the reeds. Fennimore the frog fisher on the jetty. Lines are placeholders. */
  const line = (a, b, n, y) => Array.from({ length: n }, (_, k) => [a[0] + (b[0] - a[0]) * (k + .5) / n, a[1] + (b[1] - a[1]) * (k + .5) / n, y]);
  const around = (x, z, r, n, y) => Array.from({ length: n }, (_, k) => [x + Math.cos(k / n * 6.283) * r, z + Math.sin(k / n * 6.283) * r, y]);
  const steps = Array.from({ length: LADDER.n }, (_, k) => [LADDER.x0 + 9, LADDER.z1 - (k + 1) * 3 + 1.5, SHORE + (k + 1) * (HIGH - SHORE) / LADDER.n]);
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
    ...BOARDWALK.slice(1).map(([x, z]) => [x, z]), ...line([152, 102.5], [170, 102.5], 3),
    ...RAFTS.flatMap(r => line([r.a[0] + (r.b[0] - r.a[0]) * .1, r.a[1] + (r.b[1] - r.a[1]) * .1], [r.a[0] + (r.b[0] - r.a[0]) * .9, r.a[1] + (r.b[1] - r.a[1]) * .9], 4, RAFT_Y)),
    ...around(ISLE.x, ISLE.z, 8, 5), [64, 126], [78, 140], [64, 140], ...BUOYS.map(([x, z]) => [x, z, WATER + .5]),
    [22, 104], [26, 107], ...line([14, 56], [14, 96], 4), ...line([14, 120], [14, 160], 4), ...around(38, 186, 6, 6, WATER - .35),
    ...steps, ...line([30, 15.5], [82, 15.5], 4, HIGH + .4), ...line([100, 14], [190, 14], 6), ...line([214, 40], [234, 70], 4), ...line([150, 236], [100, 232], 5),
    ...around(204, 222, 3, 3)
  ];  COINS.push(...pathCoins(PATHS, 3.4, 4, COINS, 56));

  const SIGNS = [
    { x: 232, z: 153, text: 'East: Windmill Rise. Mirrormere: the boardwalk leads to the jetty. Mind the Mosslugs.' },
    { x: 17, z: 48, text: 'Heron\'s Weir. The fish ladder climbs north toward Amberfall.' },
    { x: 34, z: 210, text: 'The Frog Choir sings in order. Listen first, then hop.' }
  ];
  /* ---------------- Fennimore (populate brief, Level 3; shared/journey.js picks his lines by flag) ---------------- */
  const FENNIMORE = { id: 'fennimore', name: 'Fennimore', make: 'makeFennimore', x: 158, z: 100.7, face: Math.PI,
    lines: ["Ribbit! Fennimore's the name. You must be the little mapmaker.",
            "Stand still on a raft and it carries you across. Wait at the far dock and it paddles back.",
            "See the old belfry? They say one ring of its bell and the tower stands whole, like in the water."],
    when: [{ if: 'pins.mere>=3', lines: ["A causeway, all this time? Under my own jetty? Ribbit!"] },
           { if: 'item.thistle_shield', lines: ["A thistle shield! Waterfalls and spitting things will think twice now."] },
           { if: 'mere.belfryRung', lines: ["You rang it! My granny swore it was true, and nobody believed her.",
              "The top room only stays while the bell hums. Be quick on the stair!"] }] };
  const flipOnly = [];                                                                             // the bell room's pedestal and ink bottle
  const POP = {
    coins: COINS,
    items: [{ k: 'thistle_shield', x: BELFRY.x - 2.8, z: BELFRY.z + 2.4, y: stair.high + .92 }],   // on the Mossy Pedestal, in the corner clear of the hanging bell
    chests: [{ x: 18, z: 10, rot: 180 }, { x: ISLE.x + 5, z: ISLE.z + 3, away: true }, { x: 204, z: 222, hidden: true },
      { x: 167, z: 139.5, y: DECK_Y, rot: 90 }, { x: 10, z: 100, rot: 270 }, { x: 240, z: 30, rot: 200 }, { x: 190, z: 202.5, rot: 200 },
      { x: NOOKS[0][6], z: NOOKS[0][7], rot: 90 }, { x: NOOKS[1][6], z: NOOKS[1][7], rot: -90 }],   // the north jetty's end, behind the heron, the north-east rise, behind the great oak
    foes: [
      { k: 'thornbug', x: 196, z: 66, patrol: [190, 60, 14, 12] }, { k: 'thornbug', x: 220, z: 89, patrol: [214, 84, 12, 10] },
      { k: 'thornbug', x: 135, z: 232, patrol: [128, 228, 14, 8] }, { k: 'thornbug', x: 14, z: 67, patrol: [8, 60, 12, 14] },
      { k: 'thornbug', x: 148, z: 13, patrol: [140, 8, 16, 10] },
      { k: 'mosslug', x: 193, z: 123, patrol: [189, 119, 8, 8] }, { k: 'mosslug', x: 160, z: 139.5, patrol: [155, 138.5, 10, 2] },   // on the damp boards: the boardwalk, the north jetty
      { k: 'pondskater', x: 128, z: 112, patrol: [118, 106, 20, 12] }, { k: 'pondskater', x: 48, z: 112, patrol: [40, 104, 16, 16] },   // skating the open mere, by the raft lanes
      { k: 'pondskater', x: 100, z: 150, patrol: [92, 144, 16, 12] }
    ],
    signs: SIGNS,
    torches: [[171, 100.4, DECK_Y], [24.5, 12], [79.5, 125]],
    // the real wetland pieces: the jetties and boardwalk (sections laid along the decks), mooring posts, the heron and frog statues
    props: [
      ...[153, 159, 165, 171].map(x => ({ k: 'makeJetty', x, z: 102.5, y: DECK_Y - 1.716, rot: 90, s: [1.93, 1, 1.058], still: true })),
      ...[154.67, 160, 165.33].map(x => ({ k: 'makeJetty', x, z: 139.5, y: DECK_Y - 1.716, rot: 90, s: [1.16, 1, .94], still: true })),
      ...BOARDWALK.slice(1).flatMap((b, k) => { const a = BOARDWALK[k], len = Math.hypot(b[0] - a[0], b[1] - a[1]), n = Math.ceil(len / 4), rot = Math.atan2(b[0] - a[0], b[1] - a[1]) * 180 / Math.PI;
        return Array.from({ length: n }, (_, j) => { const t = (j + .5) / n; return { k: 'makeBoardwalk', x: a[0] + (b[0] - a[0]) * t, z: a[1] + (b[1] - a[1]) * t, y: DECK_Y - 1.249, rot, s: [2.1, 1, len / n / 4], still: true }; }); }),
      ...[[149.3, 99.4], [149.3, 105.6], [151, 137.4], [83.6, 131.2], [30.5, 102.2], [74.5, 82.4]].map(([x, z]) => ({ k: 'makeMooringPost', x, z, y: WATER - .3, rot: 0, still: true })),
      { k: 'makeHeronStatue', x: HERON.x, z: HERON.z, y: G[I(HERON.x, HERON.z)], rot: 90, s: 1.6, still: true },
      { k: 'makeFrogStone', x: FROG.x, z: FROG.z, y: WATER - .2, rot: 0, s: 1.4, still: true }
    ]
  };
  // the Glimmerwing in the south-east reeds: it flutters away when Pip comes near, always toward the hidden chest
  const MOTH = { home: [186, 204], lead: [202, 220], at: [186, 204], m: null };
  function moth(dt, Wd, t) {
    if (!MOTH.m || !Wd) return; const p = Wd.pip.position, d = Math.hypot(p.x - MOTH.at[0], p.z - MOTH.at[1]);
    const goal = d < 7 ? MOTH.lead : Math.hypot(p.x - MOTH.home[0], p.z - MOTH.home[1]) > 30 ? MOTH.home : null;
    if (goal) { const gx = goal[0] - MOTH.at[0], gz = goal[1] - MOTH.at[1], gl = Math.hypot(gx, gz); if (gl > .2) { const v = Math.min(gl, (d < 7 ? 4.5 : 1.5) * dt); MOTH.at[0] += gx / gl * v; MOTH.at[1] += gz / gl * v; MOTH.m.rotation.y = Math.atan2(gx, gz); } }
    if (d < 7 && !MOTH.seen) { MOTH.seen = true; MOTH.m.userData.alert(); } if (d > 12) MOTH.seen = false;     // the eye-spot flash when it is found
    MOTH.m.position.set(MOTH.at[0] + Math.sin(t * 1.7) * .4, surf(MOTH.at[0], MOTH.at[1]) + 1.6 + Math.sin(t * 2.3) * .35, MOTH.at[1] + Math.cos(t * 1.3) * .4);
    MOTH.m.userData.anim(MOTH.m, t, true, dt);
  }
  /* the frogs and their song. Each is a small faceted frog in its own colour that swells as it sings. While Pip is near and
     has not begun, they sing it through again and again; once he has a pad right they wait, and the next one gives a little
     hop if he is slow. A wrong pad starts the song over. */
  const FROGC = [0x7cc04a, 0xf0b03a, 0x5ab4d8, 0xf08a9c], CH = { frogs: [], step: 0, t: 0, note: -1, on: -1, idle: 0, up: 0, told: false };
  function choirFrogs() {
    const g = new THREE.Group(); CH.frogs.length = 0; CH.step = 0; CH.t = 0; CH.on = -1; CH.up = J.has('mere.choir') ? 1 : 0;
    PADS.forEach(([x, z], k) => { const b = new MODELS.B(70 + k), c = FROGC[k], body = (q, n) => n.y > .5 ? null : n.y < -.1 || n.z > .8 ? 0xf4ecc8 : null;
      b.add(new THREE.IcosahedronGeometry(.42, 1), c, { pos: [0, .34, 0], scl: [1.05, .8, 1], shade: body }); b.add(new THREE.IcosahedronGeometry(.3, 1), c, { pos: [0, .6, .2], scl: [1.2, .72, .95], shade: (q, n) => n.y < -.25 ? 0xf4ecc8 : null });
      for (const s of [-1, 1]) { b.add(new THREE.IcosahedronGeometry(.13, 0), c, { pos: [s * .2, .82, .22] }); b.add(new THREE.IcosahedronGeometry(.085, 0), 0xfff8e0, { pos: [s * .22, .84, .31] }); b.add(new THREE.OctahedronGeometry(.045, 0), 0x241a14, { pos: [s * .23, .84, .39] }); b.add(new THREE.IcosahedronGeometry(.2, 0), c, { pos: [s * .4, .17, -.04], scl: [.8, .9, 1.4] }); b.add(new THREE.BoxGeometry(.16, .06, .3), c, { pos: [s * .4, .05, .3], rot: [0, s * .4, 0] }); }
      const m = b.mesh(MODELS.makeMat({ grain: 22, amt: .1 })), ax = x - FROG.x, az = z - FROG.z, l = Math.hypot(ax, az); m.position.set(x + ax / l * .75, WATER + .1, z + az / l * .75); m.rotation.y = Math.atan2(-ax, -az) + Math.PI; m.userData.v = 0; g.add(m); CH.frogs.push(m); });
    return g;
  }
  function sing(k, loud = 1) { const m = CH.frogs[k]; m.userData.v = 1; FX.ring(PADS[k][0], WATER + .05, PADS[k][1], { r0: .8, r1: 1.2 + 1.5 * loud, life: .6, color: FROGC[k], alpha: .9, w: .3 }); if (typeof SOUND !== 'undefined') SOUND.ev('bounce', { rate: [1, 1.19, 1.5, .84][k], gain: .55 * loud }); }
  function choir(dt, Wd, t) {
    if (!Wd || !CH.frogs.length) return; const p = Wd.pip.position, d = Math.hypot(p.x - FROG.x, p.z - FROG.z), done = J.has('mere.choir');
    CH.frogs.forEach((m, k) => { const u = m.userData; u.v = Math.max(0, u.v - dt * 1.9); const e = Math.sin(u.v * Math.PI); m.visible = d < 45; m.scale.set(1 + .22 * e, 1 + .34 * e, 1 + .22 * e); m.position.y = WATER + .1 + .3 * e + .02 * Math.sin(t * 1.6 + k); });
    const pr = built.prize; if (pr) { pr.far(d > 80); CH.up = Math.min(1, CH.up + (done ? dt * .7 : 0)); const e = CH.up * CH.up * (3 - 2 * CH.up); pr.ped.position.y = WATER + .05 - 2.6 * (1 - e); }
    if (d > 13) { CH.t = 0; CH.note = -1; if (d > 20) CH.step = 0; return; }
    if (done) { CH.t += dt; if (CH.t > 1.1) { CH.t = 0; CH.note = (CH.note + 1) % 7; if (CH.note < 4) sing(SONG[CH.note], .35); } return; }
    const on = Wd.air ? -1 : PADS.findIndex(([x, z]) => Math.hypot(p.x - x, p.z - z) < 1.1);
    if (on >= 0 && on !== CH.on) { CH.idle = 0; CH.t = -1.6; CH.note = -1; sing(on);
      if (on === SONG[CH.step]) { CH.step++; if (CH.step === 4) { J.set('mere.choir'); pr.refresh(); CH.note = -1; CH.t = -1; FX.burst('star', FROG.x, WATER + 4, FROG.z, { n: 14, power: 1.4 }); FX.burst('splash', CHOIR.x, WATER, CHOIR.z, { n: 14 }); MEADOWKIT.say('The whole choir sings! Something rises out of the water.'); } }
      else { if (CH.step || CH.told) MEADOWKIT.say('Croak! Listen to the frogs, then hop the same way.'); CH.step = on === SONG[0] ? 1 : 0; } CH.told = true; }
    CH.on = on; if (CH.step === 4) return; CH.idle += dt; CH.t += dt;
    if (CH.step > 0) { if (CH.idle > 4) { CH.idle = 1.6; sing(SONG[CH.step], .6); } return; }
    const n = Math.floor(CH.t / .75) % 7; if (CH.t > 0 && n !== CH.note) { CH.note = n; if (n < 4) sing(SONG[n]); }
  }
  let pop = null;
  const built = {};
  const TYPE = { name: 'Mirrormere', fog: 0xcad8e2, sky: 0xa8d4ee, tint: 0xffffff, base: 'g' };
  function build(room) {
    const pm = pieces(), mv = movers(), pl = MEADOWKIT.plants(L, PLANT_RULES, ROUTE, { tweak: CAST.tweak(L, tweak), extra: [GREAT, ...LILIES] }); built.plants = pl;
    // the shared finds (shared/finds.js): the three sounding buoys with a brass pin on each, the X, the teacher's clue
    const FD = FINDS.start(L), top = stair.high;
    BUOYS.forEach(([x, z], n) => { FD.model('makeBellBuoy', x + 1.6, z - 1.2, { y: WATER - .1, rot: 30 * n, s: 1.2 }); FD.pin('mere', n + 1, x, z, { y: WATER + .5 }); });
    FD.dig('mere', ...DIG);
    const ped = FD.model('makePedestal', BELFRY.x - 2.8, BELFRY.z + 2.4, { y: top });                                   // the Mossy Pedestal
    const ink = FD.clue('mere', 'makeInkBottle', BELFRY.x + 3.4, BELFRY.z + 3, { y: top + 1.05, rot: 200, toast: 'Scratched in the sill: your teacher\'s mark, and an arrow pointing north.' });
    flipOnly.push(ped, ink);
    built.finds = FD;
    for (const n of NOOKS) FD.boulder(n[4], n[5], { s: 2.1, rot: 90 });
    const gift = built.prize = MEADOWKIT.prize(FD, L, { ...PRIZE, ready: () => J.has('mere.choir') }), frogs = choirFrogs();
    const folk = [FENNIMORE].map(n => FOLK.npc(L, n.make, n.x, n.z, { ...n, y: DECK_Y })).filter(Boolean);
    const NEW = CAST.finish(L, FD), FR = FD.room();
    const R = LAND.room(L, { chunk: 75, bed: 'amb_creek',   // sound: the lake and reeds; Heron's Weir pours over its crest
      sounds: [{ k: 'spot_waterfall', x: (CREST.x0 + CREST.x1) / 2, y: HIGH - 2, z: CREST.z1 + 1, ref: 6, max: 45 }],
      solids: pl.solids, journey: 'mere', id: 'mirrormere', name: 'Mirrormere', type: TYPE, start: room.start || START, npcs: [...folk, ...NEW.npcs],
      exits: [{ side: 'e', at: 144, w: 6 }, { side: 'n', at: 10, w: 6, face: 24, pitch: .2 }],
      items: FR.items, chests: FR.chests, cracks: FR.cracks, signs: FR.signs, hits: FR.hits, zones: FR.zones, cull: FR.cull,
      add: [pm, frogs, LAND.fall(CREST.x0 + .1, CREST.z1 + .28, CREST.x1 - .1, CREST.z1 + .28, HIGH - .02, WATER, { bulge: .5 }), MEADOWKIT.pools(LPOOLS.map(([a, b, c, d, y]) => [a, b, c, d, y + .34]), LPOOLS.map(([a, b, c, d, y], k) => [a + .5, c - .5, d + .1, y + .34, k ? LPOOLS[k - 1][4] + .3 : SHORE])), ...mv, ...pl.meshes, ...FR.add, ...NEW.add], grounds: [pm] });
    R.surfAt = surf; R.isWater = isWater; R.wetCell = isWater; R.wetAt = (x, z) => !raftAt(x, z) && LAND.isWater(L, Math.floor(x), Math.floor(z));                                                           // rafts are ground wherever they are
    pop = MEADOWKIT.populate(R, POP, surf);
    MOTH.m = MODELS.makeGlimmerwing(); MOTH.m.scale.setScalar(.6); R.group.add(MOTH.m);                // the real Glimmerwing (4 m wingspan at full size)
    const F = built.forest = MEADOWKIT.forest(L); R.group.add(F.mesh);
    setFlip(false);
    return R;
  }
  LAND.register('mirrormere', build);
  return {
    id: 'mirrormere', name: 'Mirrormere', subtitle: 'Level 3 · filled',
    room: () => ({ level: 'mirrormere', format: 'pip-room', version: 1, id: 'mirrormere', name: 'Mirrormere', type: 'clover_meadow', size: [W, D], start: { ...START } }),
    update: (dt, Wd) => { update(dt, Wd); const t = LAND.TIME.value; PLANTS.update(t); MEADOWKIT.sway(t, dt); MEADOWKIT.tick(pop, Wd, t, dt); FINDS.update(t, dt); moth(dt, Wd, t); choir(dt, Wd, t);
      if (built.forest && !built.forest.baked) MEADOWKIT.bake(built.forest); },
    get built() { return built; },
    get pop() { return pop; }, POP, MOTH,
    get choirStep() { return CH.step; }, get plants() { return built.plants; }, PADS, SONG, CHOIR, NOOKS,
    cast: ['ruin_tower', 'ruin_oak'],
    textures: ['finds', 'builds', 'flora', 'mere', 'mosslug', 'palms', 'relics'],   // groups the kits make here (chests, signs, trees, plants, foes, finds); levels/build.py finds the rest from the names above
    VIEWS: { postcard: { pos: [204, 24, 150], look: [70, 12, 74], fov: 46, hazeNear: 150, hazeFar: 800 }, belfry: { pos: [104, 16, 96], look: [71, 14, 133], fov: 50, hazeNear: 150, hazeFar: 800 }, bellroom: { pos: [66, 24.5, 116], look: [70, 22, 134], fov: 45, hazeNear: 150, hazeFar: 800 }, buoy: { pos: [149, 6.5, 119], look: [156.5, 2.6, 110.5], fov: 50, hazeNear: 150, hazeFar: 800 }, top: { pos: [124, 380, 126], look: [124, 0, 126], fov: 40, up: [0, 0, -1], hazeNear: 600, hazeFar: 1200 } },
    L, W, D, G, WALK, WET, KD, KIND, TRAP: L.TRAP, BACK: L.BACK, ROUTE, START, BUOYS, RAFTS, lift: ride, stair, ring: () => setFlip(true) || (flip = 25),
    surfCell: (x, z) => surf(x, z), isWater, trapAt: (x, z) => LAND.trapAt(L, x, z), trapPatches: () => LAND.trapPatches(L)
  };
})();
