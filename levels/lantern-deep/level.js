/* ======================= levels/lantern-deep/level.js =======================
   Lantern Deep, LEVEL 5 (the plan's "Level 6. Lantern Deep"): Glowcap Hollow, a glowing cave. Dark, hushed, teal.
   248 x 252 m, five times Conch Cove (Level 0). Christopher, Dec 2 2026: "a super epic payoff", "not as big
   but more detailed", "more interesting" and "more challenging". He chose: 5 times as planned but stacked in
   floors; the Gale Feather expected (its glide is on the main path); a boss fight (Grandcap) and puzzles; the
   ink only a hint (seeping round the Vault door). Plan: claude/pip-lantern-deep-plan.md in the project.

   The floors, top to bottom:
   - The mine door (40 m), north-west: in from Bramblewick. The cart waits at its platform.
   - The high floors: the Echo Hall (24 m, north-east) and the north ledge beside it; the crystal gallery and the
     west ledge (20 m) across the chasm from it (the Gale Feather's glide).
   - The middle floors (12 m): the Puffcap grove with the Glowcap Lantern on its pedestal (east), where the cart
     ride ends; the south caverns (Digby's camp, the stalagmite wood, the root curtain, the unseen bridge).
   - The shore (2 m) round the glowing lake (0 m): Grandcap's beach in the south-west, the giant glowcaps
     across the water to the moonlit island and the Vault door; the waterfall grotto in the south (in from
     Conch Cove's waterfall).
   The main path: the cart ride (two forks) → the lantern → the lantern-only bridge up to the Echo Hall → the
   cracked wall → the north ledge → glide over the chasm → the crystal gallery → down to Grandcap's beach →
   Grandcap → the glowcaps → the island → the door.

   Caves have no roof: the camera looks down in. The darkness and the lantern's lit circle are shared code still
   to come ("Asks"); here a deep-blue fog, dimmed light and glowing pieces stand in for them. */
const LEVEL = (() => {
  const { KIND, clamp, lineDist, h1 } = LAND;
  const W = 248, D = 252;
  const L = LAND.create(W, D), { G, KD, WET, FLOOR, WALK, SKIP } = L, U = UPPER.create(L);
  const I = (x, z) => z * W + x, each = fn => LAND.each(L, fn), BLOCK = LAND.BLOCK, deg = Math.PI / 180;
  // how the cave is drawn: blue-grey banded rock, dark dry floor, wet shore, trodden paths and their rims of glowing moss
  const look = o => { LAND.LOOK.push(o); return LAND.LOOK.length - 1; };
  const ROCK = look({ top: [LAND.TILE.cliff, 0x6c779c, 6], side: [LAND.TILE.cliff, 0x77819f, 7] });
  const FLOORK = look({ top: [LAND.TILE.dirt, 0x8d93b4, 4], side: [LAND.TILE.cliff, 0x8089aa, 7], courses: true });
  const WETK = look({ top: [LAND.TILE.wet, 0x8fb2c4, 4], side: [LAND.TILE.cliff, 0x7d8eac, 7] });
  const PATHK = look({ top: [LAND.TILE.dirt, 0xa8a4b4, 3], side: [LAND.TILE.cliff, 0x8089aa, 7] });
  const MOSSK = look({ top: [LAND.TILE.water, 0xc8fff0, 3], side: [LAND.TILE.cliff, 0x8089aa, 7] });
  const ISLEK = look({ top: [LAND.TILE.block, 0xb8c8ff, 4], side: [LAND.TILE.cliff, 0xa8b4d8, 7], courses: true });

  /* ---------------- the plan, in metres ---------------- */
  const LAKE = 0, SHORE = 2, MID = 12, WEST = 20, HIGH = 24, MINE = 40, ISLE = 3, POCKET = 14, PILLAR = 14, RIM = 56;
  const LK = { x: 126, z: 96, rx: 66, rz: 46 }, lakeE = (x, z) => ((x - LK.x) / LK.rx) ** 2 + ((z - LK.z) / LK.rz) ** 2;
  const ISL = { x: 126, z: 76, r: 13 }, VAULT = { x0: 116, x1: 136, z0: 56, z1: 64, top: 18, door: { y: ISLE, r: 4.2 } };
  const HALL = { x: 212, z: 38, r: 20 }, BEACH = { x: 40, z: 150, r: 20 }, PIL = { x: 40, z: 198, r: 5 };
  const GROVE = { x0: 172, x1: 243, z0: 96, z1: 176 }, LANTERN = { x: 220, z: 140 };
  const CHASM = { x0: 114, x1: 138 };                                   // the glide: the north ledge ends at x 138, the west ledge at x 114
  const EXITS = [{ side: 'w', at: 20, w: 6 }, { side: 's', at: 165, w: 6 }];   // the mine door (Bramblewick), the waterfall (Conch Cove)
  const START = { x: 6, z: 20, face: 90 };
  const RAMPS = [                            // 8 m wide
    [[28, 96], [28, 142], WEST, SHORE, 8],       // the crystal gallery down to Grandcap's beach (behind the gallery's gate)
    [[100.5, 146], [100.5, 174], SHORE, MID, 8], // the south shore up to the south caverns
    [[190.5, 247], [190.5, 219], SHORE, MID, 8]  // the waterfall grotto up to the south caverns
  ];
  // the giant glowcaps from Grandcap's beach to the island: [x, z, radius, top]. Gaps of 2 to 5 m, ups of up to 3 m (a double jump)
  const CAPS = [[74, 115, 4, 3.5], [84.5, 107.5, 4, 5.5], [94, 98.5, 4.2, 4], [103, 91, 4.2, 7], [110.5, 85, 3.4, 5]];
  const GRANDCAP = { x: 60, z: 125, r: 4 };
  // the crystal gallery: three crystals, and three coloured mushrooms at its entrance (the order to light them)
  const CRYSTALS = [[44, 46, 0], [48, 62, 1], [44, 78, 2]], HINTS = [[58, 30, 1], [62, 30, 2], [66, 30, 0]];
  const PINS = [[HALL.x, HIGH, HALL.z], [36, WEST, 58], [84, MID, 200]];   // the echo stones
  const CHESTS = [[132, 240, POCKET], [40, 198, PILLAR], [100, 243, MID], [176, 236, SHORE], [GRANDCAP.x - 5, GRANDCAP.z + 3, SHORE], [236, 170, MID]];
  // stalagmites [x, z, r, h]: walls of them, woods of them; solid
  const SPIKES = [[70, 182, 2.4, 9], [66, 205, 2, 7], [118, 186, 3, 12], [126, 200, 2.2, 8], [112, 214, 2.6, 10], [140, 188, 2, 7], [160, 205, 3, 11], [176, 190, 2.4, 9],
    [196, 196, 2.2, 8], [150, 160, 2, 6], [76, 150, 1.8, 6], [176, 150, 2.2, 7], [20, 140, 2, 8], [30, 162, 2.4, 9], [200, 168, 2, 6], [236, 104, 2.4, 10], [238, 128, 2, 8],
    [184, 112, 1.6, 5], [86, 40, 2.2, 9], [100, 36, 1.8, 6], [64, 44, 2, 7], [160, 40, 2, 8], [176, 46, 2.4, 9], [152, 54, 1.6, 6], [12, 112, 2, 6], [228, 230, 2, 8]];

  /* ---------------- shape the grid ---------------- */
  const inCirc = (o, cx, cz, r = o.r) => Math.hypot(cx - o.x, cz - o.z) < r;
  function region(cx, cz) {
    if (cx < 5 && cz > 17 && cz < 23) return [MINE, FLOORK];                                  // the mine door's tunnel
    if (cz > 248 && cx > 162 && cx < 168) return [SHORE, WETK];                                // the waterfall's way out
    if (cx < 5 || cx > 243 || cz < 4 || cz > 248) return null;
    if (cx < 46 && cz < 34) return [MINE, FLOORK];                                             // the mine door's ledge
    if (inCirc(ISL, cx, cz)) return [ISLE, ISLEK];
    if ((cx > CHASM.x0 && cx < CHASM.x1 && cz < 56) || lakeE(cx, cz) < 1 || (cx > 172 && cz > 56 && cz < 96)) return [LAKE, 'wet'];
    if (cz < 28 && cx > 46 && cx < CHASM.x0) return [WEST, FLOORK];                            // the west ledge
    if (cz < 28 && cx > CHASM.x1 && cx < 200) return [HIGH, FLOORK];                           // the north ledge
    if (inCirc(HALL, cx, cz)) return [HIGH, FLOORK];                                           // the Echo Hall
    if (cx < 56 && cz < 96) return [WEST, FLOORK];                                             // the crystal gallery
    if (cz < 64) return [LAKE, 'wet'];                                                         // the lake reaches north to the foot of the high floors
    if (cx > 24 && cx < 32 && cz >= 96 && cz < 142) return [WEST, FLOORK];                     // the gallery's ramp down (heights from RAMPS)
    if (cx >= 32 && cx < 40 && cz > 100 && cz < 132) return null;                              //   with rock on its open side
    if (cx < 24 && cz > 96 && cz < 132) return null;
    if (inCirc(BEACH, cx, cz)) return [SHORE, WETK];                                           // Grandcap's beach
    if (cx > GROVE.x0 && cx < GROVE.x1 && cz >= GROVE.z0 && cz < GROVE.z1) return [MID, FLOORK];   // the Puffcap grove
    if (inCirc(PIL, cx, cz)) return [PILLAR, FLOORK];                                          // the pillar across the unseen bridge
    if (cx > 26 && cx < 60 && cz >= 168 && cz < 222) return [SHORE, WETK];                     // the pit below it
    if (cx >= 60 && cx < 206 && cz >= 168 && cz < 226) return [MID, FLOORK];                   // the south caverns
    if (cx > 98 && cx < 104 && cz >= 226 && cz < 236) return [MID, FLOORK];                    // through the root curtain
    if (cx > 86 && cx < 114 && cz >= 234 && cz < 247) return [MID, FLOORK];                    //   to the root chamber
    if (cx > 120 && cx < 138 && cz > 232 && cz < 246) return [POCKET, FLOORK];                 // the second fork's walled siding
    if (cx > 150 && cx < 187 && cz > 230 && cz <= 248) return [SHORE, WETK];                   // the waterfall grotto
    if (cx >= 187 && cx < 194 && cz > 217 && cz < 248) return [MID, FLOORK];                   // its ramp up (heights from RAMPS)
    if (cz < 168) return [SHORE, WETK];                                                        // the shore round the lake
    return null;
  }
  each((x, z, cx, cz, i) => { const r = region(cx, cz); if (!r) return; FLOOR[i] = 1; G[i] = r[0]; if (r[1] === 'wet') { WET[i] = 1; KD[i] = WETK; } else KD[i] = r[1]; });
  LAND.ramps(L, RAMPS);
  // paths, and their rims of glowing moss ("nothing is ever fully black": the way on always glows a little)
  const PATHS = [[[0, 20], [30, 22]], [[201, 136], [LANTERN.x, LANTERN.z]], [[216, 98], [LANTERN.x, LANTERN.z - 6]], [[216, 56], [HALL.x, HALL.z], [196, 22], [140, 16]],
    [[112, 16], [56, 22], [36, 40], [28, 92], [28, 142], [50, 134], [66, 119]], [[100.5, 146], [100.5, 176], [84, 196]], [[100.5, 160], [70, 150], [56, 134]],
    [[190.5, 219], [190.5, 247], [165, 240], [165, 252]], [[101, 222], [101, 238]], [[120, 176], [150, 182], [190, 178], [201, 150], [201, 136]]];
  each((x, z, cx, cz, i) => { if (!FLOOR[i] || WET[i]) return; const d = Math.min(...PATHS.map(p => lineDist(cx, cz, p))); if (d < 1.6) KD[i] = PATHK; else if (d < 2.6) KD[i] = MOSSK; });
  for (const [a, b] of RAMPS) each((x, z, cx, cz, i) => { const [, d] = LAND.segT(cx, cz, a, b); if (d < 4 && FLOOR[i]) KD[i] = d < 1.6 ? PATHK : d > 3 ? MOSSK : FLOORK; });

  /* ---------------- the upper layers ---------------- */
  const BRIDGE_L = { a: [216, 98], b: [216, 55], h0: MID, h1: HIGH, w: 4 };                   // the lantern-only bridge, the grove up to the Echo Hall
  const BRIDGE_U = { a: [61.5, 198], b: [43.5, 198], h0: MID, h1: PILLAR, w: 3.2 };          // the unseen bridge (secret 2)
  for (const b of [BRIDGE_L, BRIDGE_U]) b.hAt = UPPER.line(U, b.a, b.b, b.h0, b.h1, b.w);

  /* ---------------- rock: everything that isn't floor ----------------
     Next to a floor it is a lip 1.2 m above the highest floor within 2 m; farther in it rises 3 m a square, at most
     16 m above the floor it stands beside (the cave's outer walls, and the masses between the south chambers). */
  { const N = W * D, near = new Float32Array(N).fill(-1e9), dist = new Int16Array(N).fill(-1), base = new Float32Array(N), q = [];
    each((x, z, cx, cz, i) => { if (!FLOOR[i]) return; dist[i] = 0; base[i] = G[i]; q.push(i);
      for (let dz = -2; dz <= 2; dz++) for (let dx = -2; dx <= 2; dx++) { const nx = x + dx, nz = z + dz; if (nx >= 0 && nz >= 0 && nx < W && nz < D) near[nz * W + nx] = Math.max(near[nz * W + nx], G[i]); } });
    for (let h = 0; h < q.length; h++) { const i = q[h], x = i % W, z = (i - x) / W;
      for (let dz = -1; dz <= 1; dz++) for (let dx = -1; dx <= 1; dx++) { const nx = x + dx, nz = z + dz; if (nx < 0 || nz < 0 || nx >= W || nz >= D) continue; const n = nz * W + nx; if (dist[n] < 0) { dist[n] = dist[i] + 1; base[n] = base[i]; q.push(n); } } }
    each((x, z, cx, cz, i) => { if (FLOOR[i]) return; const d = dist[i];
      G[i] = d <= 2 ? near[i] + 1.2 : Math.min(RIM, base[i] + 16, base[i] + 1.2 + (d - 2) * 3) + (h1(Math.floor(cx / 3), Math.floor(cz / 3)) > .6 ? 1.5 : 0); KD[i] = ROCK;
      const a = U.ups.get(i); if (a) G[i] = Math.min(G[i], a[0] - .6); });                 // (under a bridge the rock keeps below it)
  }
  // the Vault rock on the island
  each((x, z, cx, cz, i) => { if (cx > VAULT.x0 && cx < VAULT.x1 && cz > VAULT.z0 && cz < VAULT.z1) { FLOOR[i] = 0; WET[i] = 0; G[i] = VAULT.top; KD[i] = ROCK; } });

  /* ---------------- where Pip can stand ---------------- */
  LAND.walk(L);
  each((x, z, cx, cz, i) => { if (!FLOOR[i]) WALK[i] = BLOCK; });
  const blkR = (cx, cz, r) => { for (let z = Math.floor(cz - r); z <= cz + r; z++) for (let x = Math.floor(cx - r); x <= cx + r; x++) if (x >= 0 && z >= 0 && x < W && z < D && Math.hypot(x + .5 - cx, z + .5 - cz) < r) WALK[I(x, z)] = BLOCK; };
  // the giant glowcaps: flat cap tops over the water
  for (const [x, z, r, top] of CAPS) each((xx, zz, cx, cz, i) => { if (Math.hypot(cx - x, cz - z) < r) { WALK[i] = top; L.DECK[i] = 1; } });
  for (const [x, z, r] of SPIKES) blkR(x, z, r);
  for (const [x, z] of CRYSTALS) blkR(x, z, 1.4);
  blkR(GRANDCAP.x, GRANDCAP.z, GRANDCAP.r);
  blkR(LANTERN.x, LANTERN.z, 1.2);
  for (const [x, , z] of PINS) blkR(x, z, .9);

  /* ---------------- the cart ride ----------------
     A track from the mine door's platform down the west wall, east along the south (over the root chamber) and
     out low over the lake to the grove. Two forks: lean left (stand on the cart's left side) at the first and it
     runs to Digby's camp; lean right at the second and it runs to a walled siding with a chest. */
  const MAIN_C = [[32, 22, MINE + .2], [16, 40, 39.5], [14, 100, 35], [16, 160, 30], [28, 222, 26], [70, 238, 22], [112, 238, 18], [148, 218, 17], [150, 176, 10],
    [140, 134, 4.5], [165, 118, 5], [190, 128, 10], [201, 136, MID + .2]];
  const SIDE_C = [[[16, 160, 30], [34, 176, 24], [56, 186, 17], [76, 188, MID + .2]], [[112, 238, 18], [122, 243, 16.5], [131, 240, POCKET + .2]]];
  const FORKS = [3, 6];                                                  // the main track's control points where each siding leaves
  function sample(ctrl, pre) {
    const out = [], cs = [], cr = (a, b, c, d, t) => .5 * (2 * b + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (-a + 3 * b - 3 * c + d) * t * t * t);
    for (let k = 0; k < ctrl.length - 1; k++) {
      const p0 = k === 0 ? (pre || ctrl[0]) : ctrl[k - 1], p1 = ctrl[k], p2 = ctrl[k + 1], p3 = ctrl[Math.min(ctrl.length - 1, k + 2)], n = Math.max(2, Math.ceil(Math.hypot(p2[0] - p1[0], p2[1] - p1[1])));
      cs.push(out.length);
      for (let j = 0; j < n; j++) { const t = j / n; out.push({ x: cr(p0[0], p1[0], p2[0], p3[0], t), z: cr(p0[1], p1[1], p2[1], p3[1], t), y: cr(p0[2], p1[2], p2[2], p3[2], t) }); }
    }
    const e = ctrl[ctrl.length - 1]; out.push({ x: e[0], z: e[1], y: e[2] }); cs.push(out.length - 1);
    let s = 0; out.forEach((p, j) => { if (j) s += Math.hypot(p.x - out[j - 1].x, p.z - out[j - 1].z, p.y - out[j - 1].y); p.s = s; });
    return { pts: out, len: s, at: cs.map(j => out[j].s) };
  }
  const MAIN = sample(MAIN_C), SIDES = SIDE_C.map((c, k) => sample(c, MAIN_C[FORKS[k] - 1]));
  const TRACKS = [MAIN, ...SIDES];
  // the track runs through a notch where it passes rock: rock within 3 m of it keeps 3 m below it
  for (const tr of TRACKS) for (const p of tr.pts) for (let z = Math.floor(p.z - 3); z <= p.z + 3; z++) for (let x = Math.floor(p.x - 3); x <= p.x + 3; x++) {
    if (x < 0 || z < 0 || x >= W || z >= D) continue; const i = I(x, z); if (!FLOOR[i] && G[i] > p.y - 3) G[i] = Math.max(p.y - 3, 0); }
  function posOn(tr, s) {
    const P = tr.pts; s = clamp(s, 0, tr.len); let lo = 0, hi = P.length - 1;
    while (hi - lo > 1) { const m = (lo + hi) >> 1; if (P[m].s <= s) lo = m; else hi = m; }
    const a = P[lo], b = P[hi], t = b.s > a.s ? (s - a.s) / (b.s - a.s) : 0;
    return { x: a.x + (b.x - a.x) * t, z: a.z + (b.z - a.z) * t, y: a.y + (b.y - a.y) * t, yaw: Math.atan2(b.x - a.x, b.z - a.z) };
  }
  const FORK_S = FORKS.map(k => MAIN.at[k]);
  const ENDS = { mine: { tr: 0, s: 0 }, station: { tr: 0, s: MAIN.len }, digby: { tr: 1, s: SIDES[0].len }, siding: { tr: 2, s: SIDES[1].len } };
  const CART = { tr: 0, s: 0, dir: 0, v: 0, park: 'mine', t: 0, call: 0, rider: false, side: 0, back: false, mesh: null, ...posOn(MAIN, 0), log: [] };
  const inCart = (x, z, m = 0) => { const dx = x - CART.x, dz = z - CART.z, along = dx * Math.sin(CART.yaw) + dz * Math.cos(CART.yaw), side = dx * Math.cos(CART.yaw) - dz * Math.sin(CART.yaw);
    return Math.abs(side) < 1.3 + m && Math.abs(along) < 1.8 + m ? { along, side } : null; };
  // (a metre round it counts too, for the squares play.js checks for walls: so rock the track passes close to never pushes Pip out of the cart)
  U.movers.push({ at(x, z, y) { return inCart(x, z, CART.rider || Number.isInteger(x) ? 1 : 0) ? { h: CART.y } : null; } });
  const V_CART = 20;
  function go(dir) { CART.dir = dir; CART.park = null; CART.t = 0; }
  function cart(dt, Wd) {
    const p = Wd.pip.position, on = inCart(p.x, p.z), rider = !!on && !Wd.pop && (!Wd.air || Wd.vy <= 0) && Math.abs(Wd.py - CART.y) < .8;
    CART.rider = rider; if (on) CART.side = on.side;
    const before = { x: CART.x, z: CART.z, yaw: CART.yaw };
    if (CART.park) {
      CART.t += dt;
      const still = !Wd.air && Math.hypot(Wd.vel.x, Wd.vel.z) < .3;
      if (rider && CART.t > .8 && !Wd.air) {                              // someone on board: off it goes
        if (CART.park === 'mine') go(1); else if (CART.park === 'station') go(-1); else { CART.back = true; go(-1); }
        CART.log.push(['go', CART.park === null ? '' : '', +CART.s.toFixed(1)]);
      } else if (!rider) {
        // called: Pip standing still by the other end's platform for a second
        const want = ['mine', 'station'].find(e => e !== CART.park && (() => { const q = posOn(MAIN, ENDS[e].s); return Math.hypot(p.x - q.x, p.z - q.z) < 8 && Math.abs(Wd.py - q.y) < 2; })());
        CART.call = want && still ? CART.call + dt : 0;
        if (CART.call > 1) { CART.call = 0; if (CART.park === 'digby' || CART.park === 'siding') { CART.back = true; go(-1); } else go(want === 'station' ? 1 : -1); }
        else if ((CART.park === 'digby' || (CART.park === 'siding' && Math.hypot(p.x - CART.x, p.z - CART.z) > 15)) && CART.t > 3) { CART.back = true; go(-1); }   // an empty cart at a siding's end goes back on its way (the walled one waits while Pip is in there)
      } else CART.t = Math.min(CART.t, .8);
    } else {
      const tr = TRACKS[CART.tr], endS = CART.dir > 0 ? tr.len : 0, left = CART.tr && CART.back ? CART.s + MAIN.len - FORK_S[CART.tr - 1] : Math.abs(endS - CART.s);
      const want = Math.min(V_CART, 1.2 + Math.sqrt(2 * 4 * Math.max(0, left - .3)));
      CART.v += clamp(want - CART.v, -8 * dt, 5 * dt);
      const s0 = CART.s, s1 = s0 + CART.dir * CART.v * dt;
      if (CART.tr === 0 && CART.dir > 0) {                                // the forks, going down: lean to take a siding
        const k = FORK_S.findIndex(f => s0 < f && s1 >= f);
        if (k >= 0 && rider && (k === 0 ? CART.side > .45 : CART.side < -.45)) { CART.tr = k + 1; CART.s = s1 - FORK_S[k]; CART.log.push(['fork', k + 1]); }
        else CART.s = s1;
      } else CART.s = s1;
      if (CART.tr && CART.back && CART.s <= 0) { CART.s = FORK_S[CART.tr - 1] - CART.s; CART.tr = 0; CART.dir = 1; CART.back = false; }   // back up the siding onto the main track, and on down
      const T2 = TRACKS[CART.tr];
      if (CART.dir > 0 && CART.s >= T2.len) { CART.s = T2.len; CART.park = CART.tr === 0 ? 'station' : CART.tr === 1 ? 'digby' : 'siding'; CART.v = 0; CART.t = 0; CART.log.push(['park', CART.park]); }
      if (CART.dir < 0 && CART.s <= 0 && CART.tr === 0) { CART.s = 0; CART.park = 'mine'; CART.v = 0; CART.t = 0; CART.log.push(['park', 'mine']); }
    }
    Object.assign(CART, posOn(TRACKS[CART.tr], CART.s));
    const moved = CART.x !== before.x || CART.z !== before.z;
    // carry Pip: move him with the cart and turn him with it; he holds on (stays inside it) while it moves
    if (rider && moved) {
      const dy = Math.atan2(Math.sin(CART.yaw - before.yaw), Math.cos(CART.yaw - before.yaw)), ox = p.x - before.x, oz = p.z - before.z, c = Math.cos(-dy), s = Math.sin(-dy);
      p.x = CART.x + ox * c - oz * s; p.z = CART.z + ox * s + oz * c; Wd.pip.rotation.y += dy; Wd.target = null; Wd.camPos.x += CART.x - before.x; Wd.camPos.z += CART.z - before.z;
      const l = inCart(p.x, p.z) || { along: 0, side: 0 }, a = clamp(l.along, -1.3, 1.3), sd = clamp(l.side, -.95, .95), sy = Math.sin(CART.yaw), cy = Math.cos(CART.yaw);
      p.x = CART.x + a * sy + sd * cy; p.z = CART.z + a * cy - sd * sy;
      if (!Wd.air) Wd.py = CART.y;
    }
    if (CART.mesh) { CART.mesh.position.set(CART.x, CART.y, CART.z); CART.mesh.rotation.y = CART.yaw; const P2 = posOn(TRACKS[CART.tr], CART.s + 1.5); CART.mesh.rotation.x = -Math.atan2(P2.y - CART.y, 1.5) * (CART.tr === 0 && CART.s > TRACKS[0].len - 1.6 ? 0 : 1); }
  }
  // the trap check: the cart joins the mine door's platform, the station and the walled siding (none of them is cut off)
  const rect = (x, z, r = 2) => [Math.floor(x - r), Math.floor(z - r), Math.ceil(x + r), Math.ceil(z + r)];
  { const m = posOn(MAIN, 0), st = posOn(MAIN, MAIN.len), sd = posOn(SIDES[1], SIDES[1].len);
    LAND.link(L, rect(m.x, m.z), rect(st.x, st.z)); LAND.link(L, rect(sd.x, sd.z), rect(st.x, st.z)); }
  // and the glowcaps: each a jump from the one before (the beach to the first, the last to the island)
  { const hops = [[64, 118], ...CAPS.map(c => [c[0], c[1]]), [116, 82]];
    for (let k = 0; k + 1 < hops.length; k++) LAND.link(L, rect(hops[k][0], hops[k][1], 1), rect(hops[k + 1][0], hops[k + 1][1], 1)); }

  /* ---------------- no dead ends ---------------- */
  for (const i of [...Array(W * D).keys()].filter(i => SKIP[i])) U.skip.add(i);
  // three giant mushrooms on the south shore, glowing over the lake (shared/cast.js)
  CAST.place(L, { ruins: [{ k: 'shrooms', x: 120, z: 156, y: SHORE, s: .52, rot: 20 }], look: { leafA: 0x3a2a8a, leafB: 0x3fc0c8, tint: 0xffc27a, glow: .8 } });
  const TRAPS = UPPER.traps(U, { start: START });

  /* ---------------- the routes ----------------
     ROUTE: walking, with 'cart' (ride to where it stops), 'run' [x, z] (a running jump: double jump and, with the
     Gale Feather, glide) and 'hop' [x, z] (the same, for the glowcaps). The walk test (levels/lantern-deep
     route.py) plays them with the game's own moves. */
  const ROUTE = [[START.x, START.z], [31, 22], 'cart', [205, 140], [LANTERN.x - 3, LANTERN.z], [216, 104], [216, 96], [216, 56], [HALL.x - 4, HALL.z + 4], [200, 24], [170, 16], [152, 16],
    ['run', [104, 16]], [80, 18], [56, 24], [36, 40], [30, 70], [28, 94], [28, 142], [46, 136], [52, 119], [64, 118],
    ['hop', [74, 115]], ['hop', [84.5, 107.5]], ['hop', [94, 98.5]], ['hop', [103, 91]], ['hop', [110.5, 85]], ['hop', [117, 80]], [126, 70]];
  // the way back from the island to the mine door, for the test: swim back is out, so the glowcaps, the beach, the south shore, up to the south caverns, the grove, the cart up
  const ROUTE_BACK = [[126, 70], [117, 80], ['hop', [110.5, 85]], ['hop', [103, 91]], ['hop', [94, 98.5]], ['hop', [84.5, 107.5]], ['hop', [74, 115]], ['hop', [64, 118]], [52, 119], [52, 140], [70, 145], [100.5, 144], [100.5, 176],
    [120, 178], [150, 182], [190, 178], [201, 150], [201, 136], 'cart', [32, 22], [6, 20]];
  // the south caverns, the grotto and the secrets, for the test
  const ROUTE_SOUTH = [[201, 140], [201, 150], [190, 178], [150, 182], [101, 200], [101, 222], [101, 238], [101, 230], [101, 210], [62, 198], [45, 198], [62, 198], [120, 200], [190.5, 215], [190.5, 246], [165, 240], [165, 250]];

  /* ---------------- the grey boxes ---------------- */
  const gAt = (x, z) => G[I(clamp(Math.floor(x), 0, W - 1), clamp(Math.floor(z), 0, D - 1))];
  function pieces() {
    const K = CAVEKIT, F = FORESTKIT, S = K.sinks(), at = S.at, gl = S.glow;
    for (const [x, z, r, h] of SPIKES) K.stalagmite(at(x, z), x, z, gAt(x, z), r, h);
    // a few more, out of the way, on the rock and by the walls
    for (let k = 0; k < 70; k++) { const x = 8 + h1(k, 3) * 232, z = 8 + h1(3, k) * 236, i = I(Math.floor(x), Math.floor(z)); if (FLOOR[i] || G[i] > RIM - 2) continue; K.stalagmite(at(x, z), x, z, G[i], 1 + h1(k, k) * 1.6, 4 + h1(k, 9) * 8, CAVEKIT.C.rockD); }
    // the glowing lake's island: the Vault rock and its door, ink seeping round the frame; the moonbeam
    K.vault(at(126, 60), gl(126, 60), VAULT.x0, VAULT.z0, VAULT.x1, VAULT.z1, ISLE, VAULT.top, VAULT.door);
    for (const [x, w] of [[119, 3], [133, 3.4], [126, 5]]) K.ink(gl(x, 64), x, VAULT.z1 + .02, x === 126 ? ISLE + 9 : ISLE, w, x === 126 ? 3 : 9, [0, 1]);
    // the giant glowcaps, and Grandcap asleep on his chest by the first one
    for (const [x, z, r, top] of CAPS) K.glowcap(at(x, z), gl(x, z), x, z, LAKE - 2, top, r);
    K.grandcap(at(GRANDCAP.x, GRANDCAP.z), gl(GRANDCAP.x, GRANDCAP.z), GRANDCAP.x, GRANDCAP.z, SHORE, GRANDCAP.r);
    // the crystal gallery and its gate; the coloured mushrooms at its entrance
    const CC = K.C.crystal;
    for (const [x, z, c] of CRYSTALS) { K.crystal(gl(x, z), x, z, WEST, 6, 1.3, CC[c]); K.crystal(gl(x, z), x + 1.5, z + .8, WEST, 3, .6, CC[c]); }
    for (const [x, z, c] of HINTS) { F.prism(at(x, z), x, z, .25, .2, WEST, WEST + 1, 6, K.C.stem); F.prism(gl(x, z), x, z, .9, .1, WEST + .9, WEST + 1.6, 8, CC[c]); }
    F.box(at(28, 96), 23, WEST, 95.4, 24, WEST + 5, 96.4, K.C.iron); F.box(at(28, 96), 32, WEST, 95.4, 33, WEST + 5, 96.4, K.C.iron); F.box(at(28, 96), 23, WEST + 5, 95.4, 33, WEST + 5.6, 96.4, K.C.iron);   // the gate (open in the grey-box)
    // the Echo Hall: a ring of standing stones; the cracked wall onto the north ledge (open in the grey-box)
    for (let k = 0; k < 10; k++) { const a = k * 36 + 18, x = HALL.x + Math.cos(a * deg) * (HALL.r - 2.5), z = HALL.z + Math.sin(a * deg) * (HALL.r - 2.5); if (a > 140 && a < 260) continue; F.prism(at(x, z), x, z, 1, .7, HIGH, HIGH + 5, 6, K.C.echo); }
    F.box(at(196, 20), 195.6, HIGH, 12, 196.4, HIGH + 6, 15, K.C.rockL); F.box(at(196, 20), 195.6, HIGH, 25, 196.4, HIGH + 6, 28, K.C.rockL); F.box(at(196, 20), 195.6, HIGH + 6, 12, 196.4, HIGH + 7, 28, K.C.rockL);
    // the echo stones (survey pins)
    for (const [x, y, z] of PINS) K.echoStone(at(x, z), gl(x, z), x, z, y);
    // the Puffcap grove and the lantern on its pedestal (the one bright thing)
    K.pedestal(at(LANTERN.x, LANTERN.z), gl(LANTERN.x, LANTERN.z), LANTERN.x, LANTERN.z, MID);
    for (let k = 0; k < 9; k++) { const a = k * 40, x = LANTERN.x + Math.cos(a * deg) * 9, z = LANTERN.z + Math.sin(a * deg) * 9; K.grandcap(at(x, z), gl(x, z), x, z, MID, .9); }
    for (let k = 0; k < 40; k++) { const x = GROVE.x0 + 6 + h1(k, 5) * 60, z = GROVE.z0 + 6 + h1(5, k) * 70, i = I(Math.floor(x), Math.floor(z)); if (WALK[i] !== MID) continue; K.smallCaps(gl(x, z), x, z, MID, 3); }
    // the south caverns: Digby's camp, the root curtain, the unseen bridge's pillar
    K.digby(at(84, 192), 84, 192, MID);
    K.roots(at(101, 227), 98.2, 104, 227, MID, MID + 4.2);
    F.prism(at(PIL.x, PIL.z), PIL.x, PIL.z, PIL.r + .6, PIL.r, SHORE - .5, PILLAR, 8, K.C.rock, [LAND.TILE.cliff, 6], false);
    // glowcap clusters and moss along the shore and the caverns (decoration)
    for (let k = 0; k < 90; k++) { const x = 8 + h1(k, 11) * 232, z = 8 + h1(11, k) * 236, i = I(Math.floor(x), Math.floor(z)); if (!FLOOR[i] || WET[i] || WALK[i] >= BLOCK || KD[i] === PATHK) continue; K.smallCaps(gl(x, z), x, z, WALK[i], 2 + (k % 3)); }
    // the chests
    for (const [x, z, y] of CHESTS) F.chest(at(x, z), x, y, z);
    // the cart's track (the cart is its own mesh)
    for (const tr of TRACKS) K.track(at(tr.pts[0].x, tr.pts[0].z), tr.pts, gAt);
    F.box(at(32, 22), 28, MINE - .3, 18, 36, MINE + .05, 26, K.C.wood); F.box(at(201, 136), 197, MID - .3, 132, 205, MID + .05, 140, K.C.wood);   // the two platforms
    F.box(at(4, 20), 0, MINE, 16, 5, MINE + 6, 17, K.C.woodD); F.box(at(4, 20), 0, MINE, 23, 5, MINE + 6, 24, K.C.woodD); F.box(at(4, 20), 0, MINE + 6, 16, 5, MINE + 7, 24, K.C.woodD);   // the mine door's frame
    return S.meshes();
  }

  /* ---------------- the room ---------------- */
  const TYPE = { name: 'Lantern Deep', fog: 0x16224c, sky: 0x0c1534, tint: 0xa8b4e0, base: 'g' };
  const built = {};
  function build(room) {
    const pm = pieces();
    CART.mesh = CAVEKIT.cart();
    const ghost = CAVEKIT.ghostBridge([BRIDGE_L, BRIDGE_U]);
    const moon = CAVEKIT.beam(ISL.x, ISL.z + 2, ISLE, 90, 4.5);
    const falls = FORESTKIT.fallSheet(161.5, 168.5, 248.6, 15, SHORE);
    const R = LAND.room(L, { bed: 'amb_creek', journey: 'deep',   // sound: water in the dark until a cave bed is made; the grotto waterfall from Conch Cove
      sounds: [{ k: 'spot_waterfall', x: 165, y: 9, z: 247, ref: 6, max: 45 }],
      id: 'lantern-deep', name: 'Lantern Deep', type: TYPE, start: room.start || START, exits: EXITS, chunk: 96,
      solids: [], add: [...pm, CART.mesh, ghost, moon, falls, CAST.ruinMesh(L)], grounds: [...pm, CART.mesh, ghost] });
    // the land's skirt beyond the edges (green hills elsewhere) becomes more cave wall: dark rock, up to the rim
    R.group.children.forEach(m => { const g = m.geometry, pa = g && g.attributes.position; if (!pa || !g.attributes.color || m === CART.mesh) return; g.computeBoundingBox(); const bb = g.boundingBox;
      if (bb.min.x > -50 || bb.max.x < W + 50) return;
      const cl = g.attributes.color, c = new THREE.Color();
      for (let j = 0; j < pa.count; j++) { const x = pa.getX(j), z = pa.getZ(j), out = Math.hypot(x - clamp(x, 0, W), z - clamp(z, 0, D)); if (out > 2) pa.setY(j, Math.max(pa.getY(j), RIM + 2 + h1(Math.round(x / 6), Math.round(z / 6)) * 8 - Math.max(0, out - 40) * .3));
        c.set(0x3c4668).multiplyScalar(.8 + h1(x, z) * .3); cl.setXYZ(j, c.r, c.g, c.b); }
      pa.needsUpdate = true; cl.needsUpdate = true; g.computeVertexNormals(); g.computeBoundingSphere(); });
    built.R = R;
    return UPPER.plug(U, R);
  }
  LAND.register('lantern-deep', build);

  /* the dark (a stand-in until the shared darkness and lantern light): dim, blue light; no daylight sky bands */
  let darkened = false;
  function darken(Wd) {
    let sc = Wd.pip; while (sc.parent) sc = sc.parent;
    sc.traverse(o => {
      if (o.isHemisphereLight) { o.intensity = 1.25; o.color.set(0x9cb0f0); o.groundColor.set(0x2c3458); }
      else if (o.isDirectionalLight) { o.intensity = .9; o.color.set(0xa8c0ff); }
      else if (o.isMesh && o.material && o.material.side === THREE.BackSide && o.material.fog === false) o.visible = false;
    });
    darkened = true;
  }
  /* the Gale Feather's glide (a stand-in until the shared one): after the double jump, falling, Pip floats down slowly */
  const GLIDE = 2.6, hasFeather = () => typeof J === 'undefined' || J.has('item.gale_feather');
  function update(dt, Wd) {
    UPPER.update(U, Wd);
    LAND.update(L, dt, Wd);
    if (!Wd) return;
    if (!darkened) darken(Wd);
    cart(dt, Wd);
    if (Wd.air && !Wd.pop && Wd.airJumps === 0 && !(Wd.dashT > 0) && Wd.vy < -GLIDE && hasFeather()) Wd.vy = -GLIDE;
  }
  return {
    id: 'lantern-deep', name: 'Lantern Deep', subtitle: 'Level 5 · grey-box',
    cast: ['ruin_shrooms'],
    textures: [],
    room: () => ({ level: 'lantern-deep', format: 'pip-room', version: 1, id: 'lantern-deep', name: 'Lantern Deep', type: 'clover_meadow', size: [W, D], start: { ...START } }),
    update,
    get built() { return built; },
    VIEWS: { postcard: { pos: [206, 34, 158], look: [124, 6, 84], fov: 55, hazeNear: 120, hazeFar: 420 },
      top: { pos: [124, 290, 126], look: [124, 0, 125], fov: 70, up: [0, 0, -1], hazeNear: 600, hazeFar: 1400 } },
    L, U, W, D, G, WALK: TRAPS.show, WET, KD, KIND, TRAP: L.TRAP, BACK: L.BACK, ROUTE, ROUTE_BACK, ROUTE_SOUTH, START, PINS, CAPS, CART, MAIN, SIDES, FORK_S, posOn, upNodes: TRAPS.upNodes,
    surfCell: (x, z) => UPPER.surf(U, x, z), isWater: (x, z) => UPPER.isWater(U, x, z), trapAt: (x, z) => UPPER.trapAt(U, x, z), trapPatches: () => LAND.trapPatches(L)
  };
})();
