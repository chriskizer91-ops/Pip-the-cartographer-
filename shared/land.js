/* ======================= shared/land.js =======================
   Sculpted land for hand-made levels: the land system Conch Cove (Level 0) was built with, made shared so
   every level (and later the grid builder) uses the same thing.

   A level's land is a grid of 1 m squares. Each square has:
     G     the height of its ground as drawn (for water: the water's surface)
     KD    what it is made of (rock, grass, sand, bank, yard, beach, ledge), which picks its colours
     WET   1 if it is water
     FLOOR 1 if it is the level's open floor (not canyon wall); the walls are worked out from it
     WALK  the height Pip stands at (usually G; a bridge or an arch deck is higher; a building is a wall)
   The steps a level takes:
     const L = LAND.create(w, d)          an empty grid
     ...shape G, KD, WET, FLOOR...        the level's own plan (see levels/conch-cove/cove.js)
     LAND.walls(L, { rimAt })             canyon walls stepped in ledges up from the floor
     LAND.ramps(L, RAMPS); LAND.paths(L, PATHS)
     LAND.walk(L)                         WALK starts as G; then LAND.deck(...), LAND.block(...)
     LAND.lift(L, {...})                  a platform that carries Pip up a wall and back
     LAND.traps(L, { start })             works out where Pip could never walk back from (W.trapAt)
     LAND.room(L, {...})                  the 3D land in chunks, and the object play.js plays
   Big levels: the land is drawn in chunks of CHUNK x CHUNK squares, one mesh each, so the camera only draws
   the chunks it can see. A 216 x 288 m level is 5 x 6 chunks. */
const LAND = (() => {
  const KIND = { rock: 0, grass: 1, sand: 2, bank: 3, yard: 4, beach: 5, ledge: 6 };
  const TOP = [0xb7a49a, 0x8fb257, 0xe6cd8c, 0x9ebd62, 0xb4aa98, 0xf0dca4, 0x9aae5a];
  const SIDE = [0xb09184, 0xcfa66a, 0xcfa66a, 0x9c7c54, 0x9a8f80, 0xd8c088, 0xcfa66a];
  const WATER = 0x37bcc4, WATER_HI = 0x8fe6e0, FOAM = 0xe4fbf8, BED_COL = 0x2c7f7c, BED = 1.6;
  const BLOCK = 99, CHUNK = 48;
  const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
  const h1 = (a, b) => { const s = Math.sin(a * 127.1 + b * 311.7) * 43758.5453; return s - Math.floor(s); };
  function inPoly(x, z, P) { let c = false; for (let i = 0, j = P.length - 1; i < P.length; j = i++) { const [xi, zi] = P[i], [xj, zj] = P[j]; if ((zi > z) !== (zj > z) && x < (xj - xi) * (z - zi) / (zj - zi) + xi) c = !c; } return c; }
  function segT(x, z, a, b) { const dx = b[0] - a[0], dz = b[1] - a[1], t = clamp(((x - a[0]) * dx + (z - a[1]) * dz) / (dx * dx + dz * dz), 0, 1); return [t, Math.hypot(x - a[0] - dx * t, z - a[1] - dz * t)]; }
  function lineDist(x, z, Ln) { let best = 1e9; for (let i = 0; i < Ln.length - 1; i++) best = Math.min(best, segT(x, z, Ln[i], Ln[i + 1])[1]); return best; }
  function lineX(z, Ln) { for (let j = 1; j < Ln.length; j++) if (z < Ln[j][1]) { const a = Ln[j - 1], b = Ln[j], t = clamp((z - a[1]) / (b[1] - a[1]), 0, 1); return a[0] + (b[0] - a[0]) * t; } return Ln[Ln.length - 1][0]; }
  const wob = (v, k) => Math.round(1.4 * Math.sin(v * .21 + k * 1.7) + .8 * Math.sin(v * .53 + k * 2.3));   // edges that wander in whole metres, like stacked blocks

  /* ---------------- the grid ---------------- */
  function create(W, D) {
    const n = W * D;
    return { W, D, G: new Float32Array(n), KD: new Uint8Array(n), WET: new Uint8Array(n), FLOOR: new Uint8Array(n), WALK: new Float32Array(n), DECK: new Uint8Array(n),
      SKIP: new Uint8Array(n), TRAP: new Uint8Array(n), BACK: new Uint8Array(n), lifts: [], movers: [], links: [], start: null };
  }
  const I = (L, x, z) => z * L.W + x;
  function each(L, fn) { const { W, D } = L; for (let z = 0; z < D; z++) for (let x = 0; x < W; x++) fn(x, z, x + .5, z + .5, z * W + x); }

  /* canyon walls: every square outside the floor rises in ledges with its distance from the floor, starting
     `step` metres above the floor beside it, one ledge every `every` squares, up to rimAt(x, z).
     extra(cx, cz, h) may change the result (ridges, sheer faces). A ledge of 8 m stops Pip even with two jumps. */
  function walls(L, { rimAt, step = 8, every = 2, extra } = {}) {
    const { W, D, G, KD, FLOOR } = L, dist = new Int16Array(W * D).fill(-1), base = new Float32Array(W * D), q = [];
    each(L, (x, z, cx, cz, i) => { if (FLOOR[i]) { dist[i] = 0; base[i] = G[i]; q.push(i); } });
    for (let h = 0; h < q.length; h++) {
      const i = q[h], x = i % W, z = (i - x) / W;
      for (let dz = -1; dz <= 1; dz++) for (let dx = -1; dx <= 1; dx++) { const nx = x + dx, nz = z + dz; if (nx < 0 || nz < 0 || nx >= W || nz >= D) continue; const n = nz * W + nx; if (dist[n] < 0) { dist[n] = dist[i] + 1; base[n] = base[i]; q.push(n); } }
    }
    each(L, (x, z, cx, cz, i) => {
      if (FLOOR[i]) return;
      let h = Math.min(rimAt(cx, cz), base[i] + Math.ceil(dist[i] / every) * step + (h1(Math.floor(cx / 3), Math.floor(cz / 3)) > .6 ? 2 : 0));
      if (extra) h = extra(cx, cz, h);
      G[i] = h; KD[i] = KIND.rock;
    });
  }
  /* the sandy path: a ramp is [from, to, height at start, height at end, width]; a path only changes the ground */
  function ramps(L, list) { for (const [a, b, h0, h1v, w = 3.2] of list) each(L, (x, z, cx, cz, i) => { const [t, d] = segT(cx, cz, a, b); if (d < w / 2) { L.G[i] = h0 + (h1v - h0) * t; L.KD[i] = KIND.sand; L.WET[i] = 0; } }); }
  function paths(L, list, w = 3.2) { for (const Ln of list) each(L, (x, z, cx, cz, i) => { if (!L.WET[i] && L.FLOOR[i] && lineDist(cx, cz, Ln) < w / 2) L.KD[i] = KIND.sand; }); }

  /* ---------------- where Pip can stand ---------------- */
  function walk(L) { L.WALK.set(L.G); }
  // a deck: Pip stands on it at `top` (a bridge over water, the top of an arch); what is drawn under it stays
  function deck(L, x0, z0, x1, z1, top) { each(L, (x, z, cx, cz, i) => { if (cx > x0 && cx < x1 && cz > z0 && cz < z1) { L.WALK[i] = typeof top === 'function' ? top(cx, cz) : top; L.DECK[i] = 1; } }); }
  // a solid thing (a building, a wheel): Pip can't stand on it or walk through it
  function block(L, test) { each(L, (x, z, cx, cz, i) => { if (test(cx, cz)) L.WALK[i] = BLOCK; }); }
  // a lift: stand on it at the bottom and it climbs; step off at the top and it comes back down
  /* a moving floor: something that carries Pip (Shellback's shell). The level moves it by setting x, z, y (the
     floor's top) and `moving`; Pip within r of its centre stands on it, is carried along with it, and while it is
     moving he stays on (he holds the rail). It is never a safe spot to come back to. */
  function mover(L, o) { const mv = { x: 0, z: 0, y: 0, r: 1, moving: false, ...o, px: null, pz: null, rider: false }; L.movers.push(mv); return mv; }
  const moverAt = (L, x, z) => { for (const mv of L.movers) if (Math.hypot(x - mv.x, z - mv.z) < mv.r) return mv; return null; };
  /* what Pip's feet are on, for footsteps (shared/sound.js): a moving floor or a deck is wood, water is wading,
     otherwise the square's kind: sand and beach are sand, the cobbled yard is stone, everything grassy is grass.
     A level can answer for itself with groundAt in its room object (a stone bridge drawn as a deck, say). */
  const STEP_OF = ['grass', 'grass', 'sand', 'grass', 'stone', 'sand', 'grass'];   // by KIND: rock, grass, sand, bank, yard, beach, ledge
  function groundAt(L, x, z) { if (moverAt(L, x, z)) return 'wood'; const i = I(L, clamp(Math.floor(x), 0, L.W - 1), clamp(Math.floor(z), 0, L.D - 1));
    return L.DECK[i] ? 'wood' : L.WET[i] ? 'wade' : STEP_OF[L.KD[i]] || 'grass'; }
  // squares a moving floor covers part of are not water for walking (so Pip can step on and off it)
  const moverCell = (L, x, z) => { for (const mv of L.movers) if (Math.hypot(clamp(mv.x, x, x + 1) - mv.x, clamp(mv.z, z, z + 1) - mv.z) < mv.r) return mv; return null; };
  // a way across that is not land (a ferry): the squares in rect a and rect b ([x0, z0, x1, z1]) reach each other, for the trap check
  function link(L, a, b) { L.links.push([a, b]); }
  function lift(L, o) { const lf = { ...o, y: o.low, state: 'down', t: 0, mesh: null }; L.lifts.push(lf); return lf; }
  const onLift = (lf, x, z) => x >= lf.x0 && x < lf.x1 && z >= lf.z0 && z < lf.z1;
  /* the height Pip stands at. Asked for a whole square (whole numbers) it answers with that square's own height, which
     is what decides what he can climb. Asked for a point it follows the drawn slope, so his feet stay on the ground. */
  function surf(L, px, pz) {
    const x = clamp(Math.floor(px), 0, L.W - 1), z = clamp(Math.floor(pz), 0, L.D - 1), i = z * L.W + x;
    for (const lf of L.lifts) if (onLift(lf, x, z)) return lf.y;
    if ((px === x && pz === z) || L.DECK[i] || L.WET[i] || L.WALK[i] !== L.G[i] || !shaped(L)) return L.WALK[i];
    const c = L.CY, u = clamp(px - x, 0, 1), v = clamp(pz - z, 0, 1), k = i * 4;
    return (c[k] * (1 - u) + c[k + 1] * u) * (1 - v) + (c[k + 2] * (1 - u) + c[k + 3] * u) * v;
  }
  // the land as drawn at a point: no bridge, no house, and past the edge the hills there (for the camera, shared/view.js)
  function landAt(L, px, pz) {
    if (px < 0 || pz < 0 || px >= L.W || pz >= L.D) return skirtH(L, px, pz);
    const x = Math.floor(px), z = Math.floor(pz), i = z * L.W + x; if (L.WET[i] || !shaped(L)) return L.G[i];
    const c = L.CY, u = px - x, v = pz - z, k = i * 4; return (c[k] * (1 - u) + c[k + 1] * u) * (1 - v) + (c[k + 2] * (1 - u) + c[k + 3] * u) * v;
  }
  function isWater(L, x, z) {
    if (x < 0 || z < 0 || x >= L.W || z >= L.D) return false; const i = z * L.W + x;
    if (!L.WET[i] || L.DECK[i]) return false;
    for (const lf of L.lifts) if (onLift(lf, x, z)) return false;
    return true;
  }
  function trapAt(L, x, z) { x = Math.floor(x); z = Math.floor(z); return x >= 0 && z >= 0 && x < L.W && z < L.D && L.TRAP[z * L.W + x] === 1; }

  /* ---------------- no dead ends ----------------
     Square by square: could Pip standing here ever get back to the start? Going down any drop is fine; going
     up he manages what one jump gets him up (PLAY.CLIMB). A lift joins its bottom and the squares beside its
     top, both ways. Squares that can't get back are traps (the game pops Pip back if he lands on one).
     Squares marked in L.SKIP (stepping blocks, a jumping puzzle) are never traps. */
  function traps(L, { start, climb = PLAY.CLIMB.one - .1 } = {}) {
    L.ready = true;   // the plan is finished: from here on Pip's feet follow the drawn slopes
    const { W, D, WALK, WET, DECK, BACK, TRAP, SKIP } = L; BACK.fill(0); TRAP.fill(0);
    const standable = i => WALK[i] < BLOCK && (!WET[i] || DECK[i]);
    const links = new Map(), link = (a, b) => { (links.get(a) || links.set(a, []).get(a)).push(b); };
    for (const lf of L.lifts) {
      const bottom = [], top = [];
      each(L, (x, z, cx, cz, i) => { if (onLift(lf, x, z)) bottom.push(i);
        else if (x >= lf.x0 - 1 && x <= lf.x1 && z >= lf.z0 - 1 && z <= lf.z1 && Math.abs(WALK[i] - lf.high) < .6) top.push(i); });
      for (const a of bottom) for (const b of top) { link(a, b); link(b, a); }
    }
    for (const [ra, rb] of L.links) {
      const cells = r => { const out = []; each(L, (x, z, cx, cz, i) => { if (x >= r[0] && x < r[2] && z >= r[1] && z < r[3] && standable(i)) out.push(i); }); return out; };
      const A = cells(ra), B = cells(rb); for (const a of A) for (const b of B) { link(a, b); link(b, a); }
    }
    const s0 = Math.floor(start.z) * W + Math.floor(start.x), q = [s0]; BACK[s0] = 1;
    const N4 = [[1, 0], [-1, 0], [0, 1], [0, -1]];
    for (let h = 0; h < q.length; h++) {
      const b = q[h], x = b % W, z = (b - x) / W;
      for (const [dx, dz] of N4) { const nx = x + dx, nz = z + dz; if (nx < 0 || nz < 0 || nx >= W || nz >= D) continue; const a = nz * W + nx;
        if (!BACK[a] && standable(a) && WALK[b] <= WALK[a] + climb + 1e-3) { BACK[a] = 1; q.push(a); } }
      for (const a of links.get(b) || []) if (!BACK[a]) { BACK[a] = 1; q.push(a); }
    }
    for (let i = 0; i < W * D; i++) if (standable(i) && !BACK[i] && !SKIP[i]) TRAP[i] = 1;
  }
  // the traps grouped into patches, biggest first (for fixing the land, and for the proof picture)
  function trapPatches(L) {
    const { W, D, TRAP, WALK } = L, seen = new Uint8Array(W * D), out = [];
    for (let i = 0; i < W * D; i++) if (TRAP[i] && !seen[i]) {
      const q = [i]; seen[i] = 1; let n = 0, sx = 0, sz = 0, lo = 1e9, hi = -1e9;
      for (let h = 0; h < q.length; h++) { const c = q[h], x = c % W, z = (c - x) / W; n++; sx += x; sz += z; lo = Math.min(lo, WALK[c]); hi = Math.max(hi, WALK[c]);
        for (const [dx, dz] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { const nx = x + dx, nz = z + dz; if (nx < 0 || nz < 0 || nx >= W || nz >= D) continue; const k = nz * W + nx; if (TRAP[k] && !seen[k]) { seen[k] = 1; q.push(k); } } }
      out.push({ squares: n, x: Math.round(sx / n), z: Math.round(sz / n), low: +lo.toFixed(1), high: +hi.toFixed(1) });
    }
    return out.sort((a, b) => b.squares - a.squares);
  }

  /* ---------------- drawing ----------------
     The plan is squares of whole and half metres. What is drawn is faceted ground: every corner of every square is
     nudged a little (JX, JZ), neighbouring squares that are only a step apart share their corners (so half-metre steps
     become slopes), and squares further apart get a rock face between them. */
  const STEP = .62, NUDGE = .2;
  const shaped = L => L.CY ? true : (L.ready ? (shape(L), true) : false);
  function shape(L) {
    const { W, D, G, WET, KD, DECK, WALK } = L, n = W * D;
    // the ground, eased: a few passes of averaging with neighbours a step away, never more than 20 cm from the plan
    let H = Float32Array.from(G); const near = (a, b) => WET[a] === WET[b] && Math.abs(G[a] - G[b]) <= STEP;
    for (let pass = 0; pass < 3; pass++) { const N = Float32Array.from(H);
      for (let z = 0; z < D; z++) for (let x = 0; x < W; x++) { const i = z * W + x; if (WET[i] || DECK[i] || WALK[i] !== G[i]) continue; let s = H[i] * 2, k = 2;
        if (x > 0 && near(i, i - 1)) { s += H[i - 1]; k++; } if (x < W - 1 && near(i, i + 1)) { s += H[i + 1]; k++; } if (z > 0 && near(i, i - W)) { s += H[i - W]; k++; } if (z < D - 1 && near(i, i + W)) { s += H[i + W]; k++; }
        N[i] = clamp(s / k, G[i] - .2, G[i] + .2); }
      H = N; }
    const CY = L.CY = new Float32Array(n * 4), JX = L.JX = new Float32Array((W + 1) * (D + 1)), JZ = L.JZ = new Float32Array((W + 1) * (D + 1)), OC = L.OC = new Uint8Array((W + 1) * (D + 1));
    const BUMP = [.17, .13, .07, .12, .03, .07, .12];
    for (let z = 0; z <= D; z++) for (let x = 0; x <= W; x++) { const j = z * (W + 1) + x;
      if (x > 0 && x < W && z > 0 && z < D) { JX[j] = (h1(x * 1.7, z * 2.9) - .5) * 2 * NUDGE; JZ[j] = (h1(x * 3.1 + 7, z * 1.3) - .5) * 2 * NUDGE; }
      // the four squares round this corner: which belong together, and their shared height
      const c = [z > 0 && x > 0 ? j2(x - 1, z - 1) : -1, z > 0 && x < W ? j2(x, z - 1) : -1, z < D && x > 0 ? j2(x - 1, z) : -1, z < D && x < W ? j2(x, z) : -1], g = [0, 1, 2, 3];
      const join = (a, b) => { if (c[a] < 0 || c[b] < 0 || !near(c[a], c[b])) return; const ga = g[a], gb = g[b]; if (ga !== gb) for (let q = 0; q < 4; q++) if (g[q] === gb) g[q] = ga; };
      join(0, 1); join(2, 3); join(0, 2); join(1, 3);
      let hi = -1e9, lo = 1e9; for (const i of c) if (i >= 0 && WALK[i] < BLOCK + 1) { hi = Math.max(hi, H[i]); lo = Math.min(lo, H[i]); }
      for (let a = 0; a < 4; a++) { const i = c[a]; if (i < 0) continue; let s = 0, k = 0, bm = 0; for (let b = 0; b < 4; b++) if (g[b] === g[a] && c[b] >= 0) { s += H[c[b]]; bm += (BUMP[KD[c[b]]] ?? .06) * (L.FLOOR[c[b]] ? 1 : 1.8); k++; }
        let y = s / k; if (!WET[i]) y += (h1(x * 5.3, z * 4.1) - .5) * 2 * bm / k; else y = G[i];
        CY[i * 4 + (3 - a)] = y; }                                   // corner a's square sees this corner as its opposite one: 0 -> 3, 1 -> 2, 2 -> 1, 3 -> 0
      // how shut in the corner is by higher ground: the shade at the foot of a face
      let up = 0; for (const i of c) if (i >= 0 && H[i] > lo + 1) up++; OC[j] = up * 60; }
    function j2(x, z) { return z * W + x; }
    return L;
  }

  const TILE = { grass: 0, sand: 1, block: 2, wet: 3, cobble: 4, plank: 5, water: 6, dirt: 7, roof: 8, plaster: 9, cliff: 10, leaves: 11, bank: 12, soil: 13, cave: 14, bark: 15 };
  /* Christopher's ground and wall paintings as one stack of 256 px layers, smoothly shrunk with distance */
  let TILES = null; const AVG = Array.from({ length: 16 }, () => new THREE.Vector3(.5, .5, .5));
  function tiles() {
    if (TILES) return TILES;
    const N = 256, A = LOOK.ART.tiles, data = new Uint8Array(N * N * 4 * 16).fill(190);
    TILES = new THREE.DataArrayTexture(data, N, N, 16); TILES.format = THREE.RGBAFormat; TILES.colorSpace = THREE.SRGBColorSpace; TILES.wrapS = TILES.wrapT = THREE.RepeatWrapping;
    TILES.magFilter = THREE.LinearFilter; TILES.minFilter = THREE.LinearMipmapLinearFilter; TILES.generateMipmaps = true; TILES.anisotropy = 4; TILES.needsUpdate = true;
    const cv = document.createElement('canvas'); cv.width = cv.height = N; const cx = cv.getContext('2d', { willReadFrequently: true }); let left = A.length;
    A.forEach((t, k) => { AVG[k].set(...t.avg); const im = new Image(); im.onload = () => { cx.drawImage(im, 0, 0, N, N); const src = cx.getImageData(0, 0, N, N).data;
      for (let y = 0; y < N; y++) data.set(src.subarray(y * N * 4, (y + 1) * N * 4), (k * N + (N - 1 - y)) * N * 4); if (--left === 0) TILES.needsUpdate = true; }; im.src = t.src; });
    return TILES;
  }
  /* soft cloudy noise in four channels, for patches of colour, wandering path edges and cloud shadows */
  let NOISE = null;
  function noise() {
    if (NOISE) return NOISE; const N = 128, d = new Uint8Array(N * N * 4), w = v => ((v % N) + N) % N;
    for (let c = 0; c < 4; c++) { const f = new Float32Array(N * N);
      for (let o = 0; o < 4; o++) { const P = 4 << o, S = N / P, amp = 1 / (1 << o), r = (i, j) => h1((i % P) * 7.7 + c * 31 + o * 13, (j % P) * 5.1 + c * 17);
        for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) { const gx = x / S, gy = y / S, i = Math.floor(gx), j = Math.floor(gy), u = gx - i, v = gy - j, su = u * u * (3 - 2 * u), sv = v * v * (3 - 2 * v);
          f[y * N + x] += amp * ((r(i, j) * (1 - su) + r(i + 1, j) * su) * (1 - sv) + (r(i, j + 1) * (1 - su) + r(i + 1, j + 1) * su) * sv); } }
      for (let k = 0; k < N * N; k++) d[k * 4 + c] = clamp((f[k] / 1.875 - .5) * 1.7 + .5, 0, 1) * 255; }
    NOISE = new THREE.DataTexture(d, N, N, THREE.RGBAFormat); NOISE.wrapS = NOISE.wrapT = THREE.RepeatWrapping; NOISE.magFilter = THREE.LinearFilter; NOISE.minFilter = THREE.LinearMipmapLinearFilter; NOISE.generateMipmaps = true; NOISE.needsUpdate = true;
    return NOISE;
  }
  const TIME = { value: 0 };                                    // the breeze clock, for anything that sways
  const CUTGLSL = `uniform vec3 uCamP, uPipP, uFoeP; uniform float uFoeOn, uCutR;
float bay(vec2 p){ ivec2 q = ivec2(mod(p, 4.0)); int i = q.x + q.y * 4;
  float m[16] = float[16](0.,8.,2.,10.,12.,4.,14.,6.,3.,11.,1.,9.,15.,7.,13.,5.); return (m[i] + .5) / 16.; }
float tube(vec3 p, vec3 a, vec3 b){ vec3 ab = b - a; float t = clamp(dot(p - a, ab) / dot(ab, ab), 0., 1.), r = mix(.5, uCutR * .85, t); return (1. - smoothstep(r * .68, r, length(p - a - ab * t))) * (1. - smoothstep(.8, .88, t)); }`;
  const CUTDO = '{ float f = vWP.y < uPipP.y - .2 || distance(vWP, uPipP) < 1.7 ? 0. : tube(vWP, uCamP, uPipP); if (uFoeOn > .5 && vWP.y > uFoeP.y - .35) f = max(f, tube(vWP, uCamP, uFoeP)); if (f > 0. && bay(gl_FragCoord.xy) > 1. - f) discard; }';
  // cut stone: rows of blocks w wide and h tall, every row shifted; gives back (tint -1..1, seam 0..1, lit top edge 0..1)
  const BLOCKS = `float hb(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
vec3 blocks(vec2 p, float w, float h){ float r = floor(p.y / h); float x = p.x / w + hb(vec2(r, 3.)) * 7.; float c = floor(x); vec2 f = vec2(fract(x) * w, fract(p.y / h) * h); vec2 e = min(f, vec2(w, h) - f); float d = min(e.x, e.y), aa = fwidth(p.x) + fwidth(p.y);
  float seam = (1. - smoothstep(.015, .05 + aa, d)) * clamp(1.6 - aa * 6., 0., 1.); float top = smoothstep(h * .22, h * .02, h - f.y) * (1. - seam); return vec3(hb(vec2(c, r)) * 2. - 1., seam, top); }`;
  /* the material of a level's built pieces and plants: flat facets, a painting as detail (tex), swaying in the breeze (sway),
     and the see-through tube to Pip (cut) */
  function mat({ transparent = false, opacity = 1, cut = true, grain = 2, amt = .14, tex = false, sway = false, side } = {}) {
    const m = new THREE.MeshLambertMaterial({ vertexColors: true, flatShading: true, transparent, opacity, side: side ?? (transparent ? THREE.DoubleSide : THREE.FrontSide) });
    m.onBeforeCompile = sh => {
      Object.assign(sh.uniforms, ROOM.CUT, { uAmt: { value: amt } }, tex ? { uTiles: { value: tiles() }, uAvg: { value: AVG } } : {}, sway ? { uTime: TIME, uSunDir: LOOK.U.uSunDir, uSunC: LOOK.U.uSunC } : {});
      sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vWP;' + (tex ? '\nattribute vec3 tinfo; varying vec3 vT;' : '') + (sway ? '\nattribute float sway; uniform float uTime; varying float vSw;' : ''))
        .replace('#include <begin_vertex>', '#include <begin_vertex>' + (sway ? '\nvSw = sway; { float ph = position.x * .37 + position.z * .53; transformed.x += sway * (.09 * sin(uTime * 1.15 + ph) + .03 * sin(uTime * 2.3 + ph * 1.7 + 1.)); transformed.z += sway * .06 * sin(uTime * .93 + ph * .8 + 2.); transformed.y -= sway * .015 * (1. + sin(uTime * 1.15 + ph)); }' : '') + '\nvWP = (modelMatrix * vec4(transformed, 1.0)).xyz;' + (tex ? '\nvT = tinfo;' : ''));
      sh.fragmentShader = sh.fragmentShader.replace('#include <common>', `#include <common>
varying vec3 vWP; uniform float uAmt; ${CUTGLSL}
${tex ? 'varying vec3 vT; uniform mediump sampler2DArray uTiles; uniform vec3 uAvg[16];' : ''}${sway ? 'varying float vSw; uniform vec3 uSunDir, uSunC;' : ''}`)
        .replace('#include <color_fragment>', `#include <color_fragment>
${tex ? `if (vT.x > -.5) { float t = floor(vT.x + .5); vec3 av = uAvg[int(t)], tx = texture(uTiles, vec3(vT.yz, t)).rgb; if (t > 13.5 && t < 14.5) { vec3 d = tx / max(av, vec3(.02)); av = vec3(.14, .21, .28); tx = av * mix(vec3(dot(d, vec3(.2, .5, .3))), d, .45); }
  if (t > 14.5) { vec3 d = tx / max(av, vec3(.02)); d = mix(vec3(dot(d, vec3(.5, .4, .1))), d, .35); tx = vec3(.43, .235, .12) * mix(vec3(1.), d, .55); av = vec3(.43, .235, .12); } diffuseColor.rgb *= mix(av, tx, .85); }` : ''}
${cut ? CUTDO : ''}`)
        // leaves let some of the sun through: a glow on the side away from it
        .replace('#include <opaque_fragment>', (sway ? 'outgoingLight += diffuseColor.rgb * uSunC * (.22 * clamp(vSw, 0., 1.) * pow(max(0., dot(normalize(vWP - cameraPosition), uSunDir)) , 2.));\n' : '') + '#include <opaque_fragment>');
    };
    m.customProgramCacheKey = () => 'piece' + (cut ? 'c' : '') + (transparent ? 't' : '') + (tex ? 'x' : '') + (sway ? 's' : '');
    return m;
  }
  /* the ground: which paint goes where is a small map of the level (one dot a metre, blurred), read in the shader, so paths
     and yards have flowing edges. Faces are cut stone or banded cliff. */
  function groundMat(L) {
    const { W, D, KD, WET, DECK } = L, n = W * D, count = {};
    for (let i = 0; i < n; i++) if (!WET[i]) { const t = LOOK_OF(KD[i]).top[0]; count[t] = (count[t] || 0) + 1; }
    const grassy = t => +t === TILE.grass, list = Object.keys(count).sort((a, b) => (grassy(b) - grassy(a)) || count[b] - count[a]).slice(0, 5).map(Number);
    const chan = {}; for (const t in count) { const k = list.indexOf(+t); chan[t] = k < 0 ? 0 : k; }
    const tint = list.map(() => [0, 0, 0, 0]), size = list.map(() => 5), c = new THREE.Color();
    for (let i = 0; i < n; i++) if (!WET[i]) { const k = LOOK_OF(KD[i]).top, ch = chan[k[0]]; c.set(k[1]); const q = tint[ch]; q[0] += c.r; q[1] += c.g; q[2] += c.b; q[3]++; size[ch] = k[2]; }
    const T = tint.map(q => q[3] ? [q[0] / q[3], q[1] / q[3], q[2] / q[3]] : [1, 1, 1]);
    // the paint map: under water it takes the nearest shore's paint, so a bank's edge doesn't change colour
    const one = new Int8Array(n); for (let i = 0; i < n; i++) one[i] = WET[i] ? -1 : chan[LOOK_OF(KD[i]).top[0]];
    for (let pass = 0; pass < 3; pass++) for (let z = 0; z < D; z++) for (let x = 0; x < W; x++) { const i = z * W + x; if (one[i] >= 0) continue; for (const [dx, dz] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { const a = x + dx, b = z + dz; if (a >= 0 && b >= 0 && a < W && b < D && one[b * W + a] >= 0) { one[i] = one[b * W + a]; break; } } }
    const px = new Uint8Array(n * 4), K = [[0, 0, 4], [1, 0, 2], [-1, 0, 2], [0, 1, 2], [0, -1, 2], [1, 1, 1], [-1, 1, 1], [1, -1, 1], [-1, -1, 1]];
    for (let z = 0; z < D; z++) for (let x = 0; x < W; x++) { const w = [0, 0, 0, 0, 0]; let s = 0; for (const [dx, dz, k] of K) { const o = one[clamp(z + dz, 0, D - 1) * W + clamp(x + dx, 0, W - 1)]; w[o < 0 ? 0 : o] += k; s += k; } for (let q = 0; q < 4; q++) px[(z * W + x) * 4 + q] = w[q + 1] / s * 255; }
    const splat = new THREE.DataTexture(px, W, D, THREE.RGBAFormat); splat.magFilter = splat.minFilter = THREE.LinearFilter; splat.needsUpdate = true;
    L.paint = { chan, T, one, list, splat };
    const m = new THREE.MeshLambertMaterial({ vertexColors: true, flatShading: true });
    const lit = GLOWS.length > 0, u = { ...(lit ? { uGlowMap: { value: glowMap(L) } } : {}), uTiles: { value: tiles() }, uAvg: { value: AVG }, uSplat: { value: splat }, uNoise: { value: noise() }, uSize: { value: new THREE.Vector2(W, D) },
      uCh: { value: Array.from({ length: 5 }, (_, k) => new THREE.Vector4(list[k] ?? 0, size[k] ?? 5, list[k] === TILE.grass ? 1 : 0, 0)) }, uTint: { value: Array.from({ length: 5 }, (_, k) => new THREE.Vector3(...(T[k] || [1, 1, 1]))) } };
    m.userData.u = u;
    m.onBeforeCompile = sh => {
      Object.assign(sh.uniforms, ROOM.CUT, u, LOOK.U);
      sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vWP; attribute vec3 tinfo; varying vec3 vT;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvWP = (modelMatrix * vec4(transformed, 1.0)).xyz; vT = tinfo;');
      sh.fragmentShader = sh.fragmentShader.replace('#include <common>', `#include <common>
varying vec3 vWP; varying vec3 vT; ${CUTGLSL}
uniform mediump sampler2DArray uTiles; uniform vec3 uAvg[16]; uniform sampler2D uSplat, uNoise; uniform vec2 uSize; uniform vec4 uCh[5]; uniform vec3 uTint[5], uGrassA, uGrassB; uniform float uClock, uCaveK; ${lit ? 'uniform sampler2D uGlowMap;' : ''}
${BLOCKS}
vec3 paint(int c, vec3 t, vec4 n) { vec4 k = uCh[c]; vec3 a = uAvg[int(k.x)], d = t / max(a, vec3(.02)); if (k.z > .5) d = mix(vec3(dot(d, vec3(.25, .6, .15))), d, .35);
  if (k.z > .5) { vec3 g = mix(uGrassB, uGrassA, smoothstep(.18, .8, n.x * .75 + n.y * .35)); return g * uTint[c] * mix(vec3(1.), d, .42); }   // grass: sunny and deep patches, his clover painting as detail
  if (k.x > 10.5 && k.x < 11.5) { a = vec3(.62, .30, .07); d = mix(vec3(dot(d, vec3(.45, .4, .15))), d, .4); return a * uTint[c] * mix(vec3(1.), d, .6) * (.85 + .35 * n.y); }
  return a * uTint[c] * mix(vec3(1.), d, k.x < 1.5 ? .42 : .8) * (.88 + .26 * n.y); }`)
        .replace('#include <color_fragment>', `#include <color_fragment>
{ float mode = floor(vT.x + .001);                                            // 0 the top of the ground, 1 a grass fringe, 2 + tile: a face
  if (mode < 1.5) {
    vec4 n = texture2D(uNoise, vWP.xz * .0185), n2 = texture2D(uNoise, vWP.xz * .11);
    if (mode < .5) {
      vec2 wp = (n2.xy - .5) * 1.15; vec4 s = texture2D(uSplat, (vWP.xz + wp) / uSize); float w0 = 1. - s.x - s.y - s.z - s.w;
      int b = 0; float bw = w0, sw = -1.; int sc = 0;
      if (s.x > bw) { sw = bw; sc = b; bw = s.x; b = 1; } else if (s.x > sw) { sw = s.x; sc = 1; }
      if (s.y > bw) { sw = bw; sc = b; bw = s.y; b = 2; } else if (s.y > sw) { sw = s.y; sc = 2; }
      if (s.z > bw) { sw = bw; sc = b; bw = s.z; b = 3; } else if (s.z > sw) { sw = s.z; sc = 3; }
      if (s.w > bw) { sw = bw; sc = b; bw = s.w; b = 4; } else if (s.w > sw) { sw = s.w; sc = 4; }
      vec2 q = vWP.xz; vec3 cb = paint(b, texture(uTiles, vec3(q / uCh[b].y, uCh[b].x)).rgb, n), cs = paint(sc, texture(uTiles, vec3(q / uCh[sc].y, uCh[sc].x)).rgb, n);
      float e = bw - sw, fw = fwidth(e) + .012; vec3 c = mix(mix(cb, cs, .5), cb, smoothstep(0., fw, e));
      // the edge itself: grass hangs dark over the lower path, the path is pale and trodden
      float rim = 1. - smoothstep(.02, .24, e); bool gb = uCh[b].z > .5, gs = uCh[sc].z > .5; if (gb != gs) c *= gb ? 1. - .3 * rim : 1. - .22 * (1. - smoothstep(.0, .12, e));
      diffuseColor.rgb *= 2. * c;
    } else diffuseColor.rgb *= 2. * paint(0, texture(uTiles, vec3(vWP.xz / 5., uCh[0].x)).rgb, n);
  } else {
    float t = mode - 2.; vec3 nn = normalize(cross(dFdx(vWP), dFdy(vWP))); float al = abs(nn.x) > abs(nn.z) ? vWP.z : vWP.x; vec2 p = vec2(al, vWP.y);
    vec3 a = uAvg[int(t)], d = texture(uTiles, vec3(p / (t > 9.5 && t < 10.5 ? 6.5 : 4.), t)).rgb / max(a, vec3(.02)); vec4 n = texture2D(uNoise, p * .06);
    bool rock = (t > 9.5 && t < 10.5) || t > 13.5;                             // banded cliff or cave rock: big slabs; sandstone: cut blocks; earth: none
    vec3 bl = t > 6.5 && t < 7.5 ? vec3(0.) : rock ? blocks(p + n.xy * 1.2, 2.7, 1.9) : blocks(p, 1.5, .82); float st = rock ? .5 : .8;
    bool sandst = t > 1.5 && t < 2.5; if (sandst) { a = mix(a, vec3(.71, .41, .17), .7); d = mix(vec3(dot(d, vec3(.3, .5, .2))), d, .3); }
    if (t > 13.5 && t < 14.5) { a = vec3(.075, .12, .165); d = mix(vec3(dot(d, vec3(.2, .5, .3))), d, .45); }   // cave rock: his painting, hushed to slate and teal
    vec3 c = a * mix(vec3(1.), d, rock ? .7 : sandst ? .16 : .34) * (1. + .17 * bl.x * st) * (1. - .46 * bl.y * st) * (1. + .2 * bl.z * st);
    c *= mix(vec3(1.), vec3(1.06, .97, .86), .5 + .5 * sin(bl.x * 9.)) * (.86 + .3 * n.x);
    float foot = clamp(vT.y / 1.7, 0., 1.), head = clamp(vT.z / .9, 0., 1.); c *= mix(.62, 1., foot);           // darker at the foot
    c = mix(c, uGrassB * .8, (1. - head) * .35 * (1. - uCaveK) * step(.3, n.y));                                // green stain under the grass
    diffuseColor.rgb *= 2. * c; }
  float cl = texture2D(uNoise, vWP.xz * .0042 + uClock * vec2(.0016, .0007)).z; diffuseColor.rgb *= mix(1., .8, smoothstep(.55, .72, cl) * (1. - uCaveK));   // cloud shadows drift over
  diffuseColor.rgb *= mix(vec3(1.), vec3(1.75, 1.95, 2.5), uCaveK);
  ${lit ? 'vec3 gm = texture2D(uGlowMap, vWP.xz / uSize).rgb; totalEmissiveRadiance += diffuseColor.rgb * gm * gm * 2.2 * (mode > 1.5 ? .7 : 1.);' : ''}
}
${CUTDO}`);
    };
    { const ob = m.onBeforeCompile; m.onBeforeCompile = sh => { ob(sh); sh.fragmentShader = sh.fragmentShader.replace('#include <normal_fragment_begin>', '#include <normal_fragment_begin>\nif (vT.x > .5 && vT.x < 1.5) normal = normalize(mix(normal, (viewMatrix * vec4(0., 1., 0., 0.)).xyz, .6));'); }; }
    m.customProgramCacheKey = () => 'ground2' + (lit ? 'g' : ''); return m;
  }
  /* glowing things: LAND.glow(x, y, z, r, colour, strength) while a level builds its pieces. The ground and the rock round
     each one are lit by it (worked into a small map of the level, so a hundred lights cost nothing), and each has a soft halo. */
  let GLOWS = [];
  function glow(x, y, z, r, hex, k = 1, halo = 1) { GLOWS.push({ x, y, z, r, hex, k, halo }); }
  function glowMap(L) {
    const { W, D } = L, f = new Float32Array(W * D * 3), px = new Uint8Array(W * D * 4), c = new THREE.Color();
    for (const g of GLOWS) { c.set(g.hex); const R = g.r * 1.6; for (let z = Math.max(0, Math.floor(g.z - R)); z < Math.min(D, g.z + R); z++) for (let x = Math.max(0, Math.floor(g.x - R)); x < Math.min(W, g.x + R); x++) { const d = Math.hypot(x + .5 - g.x, z + .5 - g.z) / R; if (d >= 1) continue; const v = (1 - d) * (1 - d) * g.k, o = (z * W + x) * 3; f[o] += c.r * v; f[o + 1] += c.g * v; f[o + 2] += c.b * v; } }
    for (let i = 0; i < W * D; i++) for (let q = 0; q < 3; q++) px[i * 4 + q] = Math.min(255, Math.sqrt(Math.min(1, f[i * 3 + q] / 2)) * 255);
    const t = new THREE.DataTexture(px, W, D, THREE.RGBAFormat); t.magFilter = t.minFilter = THREE.LinearFilter; t.needsUpdate = true; return t;
  }
  function halos() {
    const list = GLOWS.filter(g => g.halo > 0); if (!list.length) return null; const g = new THREE.BufferGeometry(), P = [], C = [], S = [], c = new THREE.Color();
    for (const q of list) { c.set(q.hex); P.push(q.x, q.y, q.z); C.push(c.r, c.g, c.b); S.push(q.r * .62 * q.halo); }
    g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('col', new THREE.Float32BufferAttribute(C, 3)); g.setAttribute('sz', new THREE.Float32BufferAttribute(S, 1));
    const m = new THREE.Points(g, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { uClock: LOOK.U.uClock, uH: { value: 900 } },
      vertexShader: 'attribute vec3 col; attribute float sz; varying vec3 vC; uniform float uClock, uH; void main() { vec4 p = modelViewMatrix * vec4(position, 1.); float d = -p.z; vC = col * smoothstep(1.5, 5., d) * smoothstep(130., 60., d) * (.86 + .14 * sin(uClock * 1.7 + position.x)); gl_Position = projectionMatrix * p; gl_PointSize = clamp(sz * uH * projectionMatrix[1][1] / max(d, .1), 0., 700.); }',
      fragmentShader: 'varying vec3 vC; void main() { float d = length(gl_PointCoord - .5) * 2.; float a = max(0., 1. - d); gl_FragColor = vec4(vC * (a * a * .62), 1.); }' }));
    m.onBeforeRender = r => { m.material.uniforms.uH.value = r.domElement.height / 2; }; m.frustumCulled = false; m.renderOrder = 4; m.name = 'halos'; return m;
  }
  const LOOK_OF = k => LAND_LOOK[k] || LAND_LOOK[1];
  /* water: deep teal away from the shore, clear and pale by it, white lace where it touches land, slow facets that catch the
     sun, and white streaks where it falls. Corners carry (shore: metres to land up to 4, fall: 1 on a cascade, along) */
  function waterMat() {
    const m = new THREE.MeshLambertMaterial({ vertexColors: true, flatShading: true, transparent: true, side: THREE.DoubleSide, depthWrite: true });
    m.onBeforeCompile = sh => {
      Object.assign(sh.uniforms, { uNoise: { value: noise() }, uSecret: SECRET }, LOOK.U);
      sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vWP; attribute vec3 tinfo; varying vec3 vT; uniform float uClock;')
        .replace('#include <begin_vertex>', '#include <begin_vertex>\nvT = tinfo; if (vT.y < .5) { float w = clamp(vT.x * .6, 0., 1.); transformed.y += w * (.05 * sin(position.x * .9 + uClock * 1.3) + .045 * sin(position.z * 1.1 - uClock * 1.05 + position.x * .4)) - .05; }\nvWP = (modelMatrix * vec4(transformed, 1.0)).xyz;');
      sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vWP; varying vec3 vT; uniform sampler2D uNoise; uniform float uClock, uCaveK, uSecret; uniform vec3 uSunDir, uSunC, uHaze;')
        .replace('#include <color_fragment>', `#include <color_fragment>
vec3 vdir = normalize(cameraPosition - vWP), wn = normalize(cross(dFdx(vWP), dFdy(vWP))); if (wn.y < 0.) wn = -wn; float foam = 0., glint = 0.;
{ vec4 n = texture2D(uNoise, vWP.xz * .07 + uClock * vec2(.012, .008)), n2 = texture2D(uNoise, vWP.xz * .19 - uClock * vec2(.02, .011));
  if (vT.y < .5) { float s = vT.x; vec3 deep = mix(vec3(.004, .165, .235), vec3(.004, .03, .09), uCaveK), mid = mix(vec3(.012, .37, .40), vec3(.01, .14, .26), uCaveK), shal = mix(vec3(.16, .66, .58), vec3(.05, .3, .42), uCaveK);
    vec3 c = mix(shal, mid, smoothstep(.1, 1.6, s + n.x * .7)); c = mix(c, deep, smoothstep(1.8, 4., s + n.y * 1.2));
    float wz = vT.z < 0. ? -vT.z * uSecret : vT.z, wd = smoothstep(.12, .7, wz + (n.y - .5) * .5 * step(.02, wz)); c = mix(c, mix(vec3(.30, .66, .52), vec3(.46, .74, .55), smoothstep(.4, .65, n2.y)), wd * .82 * (1. - .6 * uCaveK));   // shallows: sand showing through
    c *= .93 + .16 * step(.52, n2.x); float fr = pow(1. - max(0., dot(vdir, normalize(wn + vec3(0., 1.2, 0.)))), 3.); c = mix(c, mix(vec3(.10, .46, .56), uHaze, .45), fr * .55 * (1. - .7 * uCaveK));
    foam = smoothstep(.16, .1, s - .16 * n2.y - .05 * sin(uClock * 1.4 + n.x * 9.)) + .8 * smoothstep(.035, .0, abs(s - .62 - .3 * n.y - .12 * sin(uClock * .8 + n.x * 7.))) * smoothstep(.42, .6, n2.z);
    vec3 hv = normalize(vdir + uSunDir); vec2 gp = floor(vWP.xz * 3.2); vec2 gf = fract(vWP.xz * 3.2) - .5; float cut = smoothstep(.40, .32, abs(gf.x) + abs(gf.y)) * step(.45, fract(sin(dot(gp, vec2(41.3, 17.7))) * 9173.3)), tw = fract(sin(dot(gp, vec2(12.9, 78.2))) * 43758.5 + uClock * .55); glint = smoothstep(.93, .995, dot(normalize(wn + (n2.xyz - .5) * .34 * vec3(1., 0., 1.)), hv)) * smoothstep(.5, .9, tw) * cut * (1. - uCaveK);   // each glint is one small cut facet, never a whole white tile
    diffuseColor.rgb = c; diffuseColor.a = mix(.72, .95, smoothstep(.0, 2.2, s)); }
  else { float a = vT.x, st = texture2D(uNoise, vec2(a * .31, vWP.y * .035 + uClock * .32)).x, st2 = texture2D(uNoise, vec2(a * .83, vWP.y * .07 + uClock * .62)).y, st3 = texture2D(uNoise, vec2(a * .12, vWP.y * .02 + uClock * .2)).z; float k = smoothstep(.2, .85, st * .5 + st2 * .35 + st3 * .25); diffuseColor.rgb = mix(vec3(.22, .66, .70), vec3(.90, .985, 1.), k); diffuseColor.a = mix(.84, .97, k) * smoothstep(0., .12, vT.z) ; }
  diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.93, .99, .97), clamp(foam, 0., 1.)); diffuseColor.a = max(diffuseColor.a, clamp(foam, 0., 1.) * .95); }`)
        .replace('#include <opaque_fragment>', 'outgoingLight = mix(diffuseColor.rgb * mix(1.04, .8, uCaveK), outgoingLight, .42) + uSunC * glint * 1.5;\n#include <opaque_fragment>');
    };
    m.customProgramCacheKey = () => 'water2'; return m;
  }
  // geometry helpers: flat colour triangles into plain arrays (for the land, and for a level's grey boxes)
  const col = new THREE.Color();
  function quadTo(P, C, a, b, c, d, hex, k = 1) { col.set(hex).multiplyScalar(k); for (const v of [a, b, c, a, c, d]) { P.push(v[0], v[1], v[2]); C.push(col.r, col.g, col.b); } }
  function boxTo(P, C, x0, y0, z0, x1, y1, z1, hex, faces = 'all') {
    quadTo(P, C, [x0, y1, z0], [x0, y1, z1], [x1, y1, z1], [x1, y1, z0], hex, 1.04);
    if (faces === 'all') quadTo(P, C, [x0, y0, z1], [x0, y0, z0], [x1, y0, z0], [x1, y0, z1], hex, .8);
    quadTo(P, C, [x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1], hex, .96);   // south
    quadTo(P, C, [x1, y0, z0], [x0, y0, z0], [x0, y1, z0], [x1, y1, z0], hex, .9);    // north
    quadTo(P, C, [x1, y0, z1], [x1, y0, z0], [x1, y1, z0], [x1, y1, z1], hex, .92);   // east
    quadTo(P, C, [x0, y0, z0], [x0, y0, z1], [x0, y1, z1], [x0, y1, z0], hex, .88);   // west
  }
  /* textured quads and boxes for a level's pieces: the texture is laid in world space (S metres per tile),
     projected along the face's main direction. tex = [tile, S]; with no tex the face is plain colour (tile -1). */
  function quadT(P, C, T, a, b, c, d, hex, k = 1, tex) {
    quadTo(P, C, a, b, c, d, hex, k);
    if (!tex) { for (let j = 0; j < 6; j++) T.push(-1, 0, 0); return; }
    const [tile, S] = tex, e1 = [b[0] - a[0], b[1] - a[1], b[2] - a[2]], e2 = [c[0] - a[0], c[1] - a[1], c[2] - a[2]];
    const n = [Math.abs(e1[1] * e2[2] - e1[2] * e2[1]), Math.abs(e1[2] * e2[0] - e1[0] * e2[2]), Math.abs(e1[0] * e2[1] - e1[1] * e2[0])];
    const uv = p => n[1] >= n[0] && n[1] >= n[2] ? [p[0] / S, -p[2] / S] : n[0] >= n[2] ? [p[2] / S, p[1] / S] : [p[0] / S, p[1] / S];
    for (const v of [a, b, c, a, c, d]) T.push(tile, ...uv(v));
  }
  function boxT(P, C, T, x0, y0, z0, x1, y1, z1, hex, tex, bottom = true) {
    quadT(P, C, T, [x0, y1, z0], [x0, y1, z1], [x1, y1, z1], [x1, y1, z0], hex, 1.04, tex);
    if (bottom) quadT(P, C, T, [x0, y0, z1], [x0, y0, z0], [x1, y0, z0], [x1, y0, z1], hex, .8, tex);
    quadT(P, C, T, [x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1], hex, .96, tex);
    quadT(P, C, T, [x1, y0, z0], [x0, y0, z0], [x0, y1, z0], [x1, y1, z0], hex, .9, tex);
    quadT(P, C, T, [x1, y0, z1], [x1, y0, z0], [x1, y1, z0], [x1, y1, z1], hex, .92, tex);
    quadT(P, C, T, [x0, y0, z0], [x0, y0, z1], [x0, y1, z1], [x0, y1, z0], hex, .88, tex);
  }
  function geo(P, C, T) { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(C, 3)); if (T) g.setAttribute('tinfo', new THREE.Float32BufferAttribute(T, 3)); g.computeVertexNormals(); g.computeBoundingSphere(); return g; }

  /* how each kind of ground is drawn: [tile, tint, metres per tile] for its top and for its cliff faces.
     Grass-topped kinds get a grass lip over their edges. Canyon rock is Christopher's pale banded cliff (T14),
     with grass on every ledge (jungle on the ledges, like the concept picture). */
  const LAND_LOOK = [
    /* rock  */ { top: [TILE.grass, 0x86a86a, 4], side: [TILE.cliff, 0xf0e0dc, 7], lip: true },
    /* grass */ { top: [TILE.grass, 0xfff8e0, 6], side: [TILE.block, 0xffffff, 4], lip: true, courses: true },
    /* sand  */ { top: [TILE.sand, 0xfff4e2, 2.6], side: [TILE.block, 0xf4e6d0, 4], courses: true },
    /* bank  */ { top: [TILE.grass, 0xd8e0b8, 4], side: [TILE.dirt, 0xd0b090, 4], lip: true },
    /* yard  */ { top: [TILE.cobble, 0xffffff, 3], side: [TILE.block, 0xe4dcd0, 4], courses: true },
    /* beach */ { top: [TILE.sand, 0xfff0da, 2.6], side: [TILE.sand, 0xe8d8b8, 4] },
    /* ledge */ { top: [TILE.grass, 0xd4e8b0, 6], side: [TILE.block, 0xf8ecdc, 4], lip: true, courses: true }
  ];
  /* a growing pile of triangles, kept small: colours in bytes, normals in bytes */
  class Pile {
    constructor(n = 3000) { this.n = 0; this.P = new Float32Array(n * 9); this.T = new Float32Array(n * 9); this.C = new Uint8Array(n * 9); this.N = new Int8Array(n * 9); }
    grow() { for (const k of ['P', 'T', 'C', 'N']) { const o = this[k], q = new o.constructor(o.length * 2); q.set(o); this[k] = q; } }
    // one facet: corners counter-clockwise from outside, one colour (with a brightness for each corner), and (mode, y, z) for the shader
    tri(ax, ay, az, bx, by, bz, cx, cy, cz, r, g, b, ka, kb, kc, mode, ty0, tz0, ty1, tz1, ty2, tz2) {
      const o = this.n * 9; if (o + 9 > this.P.length) this.grow(); const { P, T, C, N } = this;
      P[o] = ax; P[o + 1] = ay; P[o + 2] = az; P[o + 3] = bx; P[o + 4] = by; P[o + 5] = bz; P[o + 6] = cx; P[o + 7] = cy; P[o + 8] = cz;
      const ux = bx - ax, uy = by - ay, uz = bz - az, vx = cx - ax, vy = cy - ay, vz = cz - az; let nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx; const l = 127 / (Math.hypot(nx, ny, nz) || 1); nx *= l; ny *= l; nz *= l;
      T[o] = mode; T[o + 1] = ty0; T[o + 2] = tz0; T[o + 3] = mode; T[o + 4] = ty1; T[o + 5] = tz1; T[o + 6] = mode; T[o + 7] = ty2; T[o + 8] = tz2;
      for (let k = 0; k < 3; k++) { const f = (k === 0 ? ka : k === 1 ? kb : kc) * 128, q = o + k * 3; C[q] = Math.min(255, r * f); C[q + 1] = Math.min(255, g * f); C[q + 2] = Math.min(255, b * f); N[q] = nx; N[q + 1] = ny; N[q + 2] = nz; }
      this.n++;
    }
    geo() { const k = this.n * 9, g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(this.P.slice(0, k), 3)); g.setAttribute('normal', new THREE.BufferAttribute(this.N.slice(0, k), 3, true)); g.setAttribute('color', new THREE.BufferAttribute(this.C.slice(0, k), 3, true)); g.setAttribute('tinfo', new THREE.BufferAttribute(this.T.slice(0, k), 3)); g.computeBoundingSphere(); return g; }
  }
  // (colours are stored at half strength so a facet can also be brighter than its paint; the materials double them)
  const COURSE = 1.64, ROUGH = .2, LIP_OUT = .26;
  const NB = [[1, 0], [-1, 0], [0, 1], [0, -1]];
  // each side's two corners, left to right as seen from outside: which of the square's own corners (0 nw, 1 ne, 2 sw, 3 se), and the neighbour's
  const EDGE = [[3, 1, 2, 0], [0, 2, 1, 3], [2, 3, 0, 1], [1, 0, 3, 2]];
  /* one chunk: two facets for each square's top; a craggy rock face wherever the ground drops; a shaggy grass fringe over
     the top of grassy faces; water over a bed of wet sand, and falls where one reach drops into the next */
  function chunkGeo(L, X0, Z0, X1, Z1) {
    shaped(L); const { W, D, G, KD, WET, CY, JX, JZ, OC } = L, land = new Pile(), wat = new Pile(400), W1 = W + 1, chan = L.paint.chan, CT = L.paint.T, c = new THREE.Color();
    const X = j => (j % W1) + JX[j], Z = j => Math.floor(j / W1) + JZ[j];
    const rel = KD.constructor && LAND_LOOK.map(k => { c.set(k.top[1]); const t = CT[chan[k.top[0]] ?? 0] || [1, 1, 1]; return k.top[0] === TILE.grass ? [c.r / t[0], c.g / t[1], c.b / t[2]] : [1, 1, 1]; });
    const sideC = LAND_LOOK.map(k => { c.set(k.side[1]); return [c.r, c.g, c.b]; });
    const pa = [], pb = [], tc = new Map();
    // the tint at a corner: the average of the squares round it, so one kind of ground melts into the next
    const tintAt = j => { let t = tc.get(j); if (t) return t; const x = j % W1, z = (j - x) / W1; t = [0, 0, 0]; let k = 0; for (const [a, b] of [[x - 1, z - 1], [x, z - 1], [x - 1, z], [x, z]]) if (a >= 0 && b >= 0 && a < W && b < D && !WET[b * W + a]) { const r = rel[KD[b * W + a]] || rel[1]; t[0] += r[0]; t[1] += r[1]; t[2] += r[2]; k++; } k = k || 1; t[0] /= k; t[1] /= k; t[2] /= k; tc.set(j, t); return t; };
    const mean = (a, b, c) => [(a[0] + b[0] + c[0]) / 3, (a[1] + b[1] + c[1]) / 3, (a[2] + b[2] + c[2]) / 3];
    // the points up a corner of a face, from its foot to its top: every COURSE metres, each pushed about a little. Every face that
    // shares the corner must use the very same points, whatever its own foot and top, or the sky shows through the crack: so each
    // square's own height at this corner is a point too, never pushed, and no pushed point comes near one
    const HS = [], heights = j => { HS.length = 0; const x = j % W1, z = (j - x) / W1; for (let q = 0; q < 4; q++) { const a = x - 1 + (q & 1), b = z - 1 + (q >> 1); if (a < 0 || b < 0 || a >= W || b >= D) continue; const n = b * W + a; HS.push(WET[n] ? G[n] - BED : CY[n * 4 + 3 - q]); } HS.sort((p, q) => p - q); };
    function column(out, j, lo, hi) {
      out.length = 0; const x = X(j), z = Z(j); heights(j); let q = 0; while (q < HS.length && HS[q] <= lo + .004) q++; out.push(x, lo, z);
      for (let k = Math.floor(lo / COURSE); ; k++) { const y = (k + .5 + (h1(j, k * 3.3) - .5) * .16) * COURSE; while (q < HS.length && HS[q] < y && HS[q] < hi - .004) out.push(x, HS[q++], z); if (y > hi - .36) break; if (y < lo + .36) continue; let near = false; for (const h of HS) if (Math.abs(h - y) < .36) near = true; if (near) continue; out.push(x + (h1(j * 1.1, k + 9) - .5) * 2 * ROUGH, y, z + (h1(j * 1.7, k + 21) - .5) * 2 * ROUGH); }
      while (q < HS.length && HS[q] < hi - .004) out.push(x, HS[q++], z); out.push(x, hi, z); }
    function face(ja, jb, a0, a1, b0, b1, look, sc, base) {
      if (a1 - a0 < .02 && b1 - b0 < .02) return; column(pa, ja, a0, Math.max(a0, a1)); column(pb, jb, b0, Math.max(b0, b1));
      const mode = 2 + look.side[0]; let i = 0, k = 0; const na = pa.length / 3, nb = pb.length / 3;
      const put = (p, i0, q, i1, r, i2) => { const ax = p[i0 * 3], ay = p[i0 * 3 + 1], az = p[i0 * 3 + 2], bx = q[i1 * 3], by = q[i1 * 3 + 1], bz = q[i1 * 3 + 2], cx = r[i2 * 3], cy = r[i2 * 3 + 1], cz = r[i2 * 3 + 2], v = .92 + .2 * h1(ax * 7 + cy, az * 3 + by);
        const f = y => y - base, t = (p2, y) => (p2 === pa ? a1 : b1) - y; land.tri(ax, ay, az, bx, by, bz, cx, cy, cz, sc[0], sc[1], sc[2], v, v, v, mode, f(ay), t(p, ay), f(by), t(q, by), f(cy), t(r, cy)); };
      while (i < na - 1 || k < nb - 1) { if (k >= nb - 1 || (i < na - 1 && pa[(i + 1) * 3 + 1] <= pb[(k + 1) * 3 + 1])) { put(pa, i, pb, k, pa, i + 1); i++; } else { put(pa, i, pb, k, pb, k + 1); k++; } }
    }
    // here and there a cut block stands proud of the face: its front, lit top, underside and two ends
    function slab(xa, za, xb, zb, y0, y1, nx, nz, out, look, sc, base, top) {
      const mode = 2 + look.side[0], ex = xb - xa, ez = zb - za, A = [xa, za], B = [xb, zb], o = .06, P0 = [xa + nx * out + ex * .03, za + nz * out + ez * .03], P1 = [xb + nx * out - ex * .03, zb + nz * out - ez * .03];
      const q = (a, ya, b, yb, c, yc, d, yd, k) => { const f = y => y - base, g = y => top - y; land.tri(a[0], ya, a[1], b[0], yb, b[1], c[0], yc, c[1], sc[0], sc[1], sc[2], k, k, k, mode, f(ya), g(ya), f(yb), g(yb), f(yc), g(yc)); land.tri(a[0], ya, a[1], c[0], yc, c[1], d[0], yd, d[1], sc[0], sc[1], sc[2], k, k, k, mode, f(ya), g(ya), f(yc), g(yc), f(yd), g(yd)); };
      q(P0, y0 + o, P1, y0 + o, P1, y1 - o, P0, y1 - o, 1.04); q(P0, y1 - o, P1, y1 - o, B, y1, A, y1, 1.22); q(A, y0, B, y0, P1, y0 + o, P0, y0 + o, .8); q(A, y0, P0, y0 + o, P0, y1 - o, A, y1, .96); q(P1, y0 + o, B, y0, B, y1, P1, y1 - o, .96);
    }
    for (let z = Z0; z < Z1; z++) for (let x = X0; x < X1; x++) {
      const i = z * W + x, k4 = i * 4, j0 = z * W1 + x, J = [j0, j0 + 1, j0 + W1, j0 + W1 + 1], wet = WET[i], look = LAND_LOOK[KD[i]] || LAND_LOOK[1];
      const bed = G[i] - BED;
      if (wet) {
        // the surface, with the distance to land at each corner, and the bed below
        const s = J.map(j => shore(L, j)), wd = J.map(j => wade(L, j)), y = G[i], x0 = X(J[0]), z0 = Z(J[0]), x1 = X(J[1]), z1 = Z(J[1]), x2 = X(J[2]), z2 = Z(J[2]), x3 = X(J[3]), z3 = Z(J[3]);
        wat.tri(x0, y, z0, x2, y, z2, x3, y, z3, 1, 1, 1, 1, 1, 1, s[0], 0, 0, 0, 0, 0, 0); { const o = (wat.n - 1) * 9; wat.T[o] = s[0]; wat.T[o + 3] = s[2]; wat.T[o + 6] = s[3]; wat.T[o + 2] = wd[0]; wat.T[o + 5] = wd[2]; wat.T[o + 8] = wd[3]; }
        wat.tri(x0, y, z0, x3, y, z3, x1, y, z1, 1, 1, 1, 1, 1, 1, s[0], 0, 0, 0, 0, 0, 0); { const o = (wat.n - 1) * 9; wat.T[o] = s[0]; wat.T[o + 3] = s[3]; wat.T[o + 6] = s[1]; wat.T[o + 2] = wd[0]; wat.T[o + 5] = wd[3]; wat.T[o + 8] = wd[1]; }
        const v = .55; land.tri(x0, bed, z0, x2, bed, z2, x3, bed, z3, .5, .62, .6, v, v, v, 2 + TILE.wet, 2, 2, 2, 2, 2, 2); land.tri(x0, bed, z0, x3, bed, z3, x1, bed, z1, .5, .62, .6, v, v, v, 2 + TILE.wet, 2, 2, 2, 2, 2, 2);
      } else {
        const tj = J.map(j => tintAt(j)), ao = j => 1 - OC[j] / 180 * .42, a = ao(J[0]), b = ao(J[1]), cc = ao(J[2]), d = ao(J[3]);
        const ax = X(J[0]), az = Z(J[0]), bx = X(J[1]), bz = Z(J[1]), cx = X(J[2]), cz = Z(J[2]), dx = X(J[3]), dz = Z(J[3]), ya = CY[k4], yb = CY[k4 + 1], yc = CY[k4 + 2], yd = CY[k4 + 3], v = .9 + .2 * h1(x * 1.9, z * 2.3), w = .9 + .2 * h1(x * 2.7 + 3, z * 1.1);
        // the crease runs one way or the other, so the facets don't line up in rows
        let r; if (Math.abs(ya - yd) < Math.abs(yb - yc) + (h1(x, z * 3.7) - .5) * .08) { r = mean(tj[0], tj[2], tj[3]); land.tri(ax, ya, az, cx, yc, cz, dx, yd, dz, r[0], r[1], r[2], a * v, cc * v, d * v, 0, 0, 0, 0, 0, 0, 0); r = mean(tj[0], tj[3], tj[1]); land.tri(ax, ya, az, dx, yd, dz, bx, yb, bz, r[0], r[1], r[2], a * w, d * w, b * w, 0, 0, 0, 0, 0, 0, 0); }
        else { r = mean(tj[0], tj[2], tj[1]); land.tri(ax, ya, az, cx, yc, cz, bx, yb, bz, r[0], r[1], r[2], a * v, cc * v, b * v, 0, 0, 0, 0, 0, 0, 0); r = mean(tj[1], tj[2], tj[3]); land.tri(bx, yb, bz, cx, yc, cz, dx, yd, dz, r[0], r[1], r[2], b * w, cc * w, d * w, 0, 0, 0, 0, 0, 0, 0); }
      }
      for (let d = 0; d < 4; d++) {
        const nx = x + NB[d][0], nz = z + NB[d][1], out = nx < 0 || nz < 0 || nx >= W || nz >= D, n = nz * W + nx, [ca, cb, na, nb] = EDGE[d], ja = J[ca], jb = J[cb];
        // this side's own height at its two corners, and the ground beyond
        const ta = wet ? bed : CY[k4 + ca], tb = wet ? bed : CY[k4 + cb]; let la, lb;
        if (out) { la = ta - 5; lb = tb - 5; } else if (WET[n]) la = lb = G[n] - BED; else { la = CY[n * 4 + na]; lb = CY[n * 4 + nb]; }
        if (wet && !out && WET[n] && G[n] < G[i] - .3) { const lo = G[n] - .1, hi = G[i] - .04, xa = X(ja) + NB[d][0] * .12, za = Z(ja) + NB[d][1] * .12, xb = X(jb) + NB[d][0] * .12, zb = Z(jb) + NB[d][1] * .12, al = d < 2 ? 1 : 0, ua = al ? za : xa, ub = al ? zb : xb;   // a fall
          wat.tri(xa, lo, za, xb, lo, zb, xb, hi, zb, 1, 1, 1, 1, 1, 1, 0, 1, 1, 1, 1, 1, 1); let o = (wat.n - 1) * 9; wat.T[o] = ua; wat.T[o + 3] = ub; wat.T[o + 6] = ub; wat.tri(xa, lo, za, xb, hi, zb, xa, hi, za, 1, 1, 1, 1, 1, 1, 0, 1, 1, 1, 1, 1, 1); o = (wat.n - 1) * 9; wat.T[o] = ua; wat.T[o + 3] = ub; wat.T[o + 6] = ua; }
        if (ta <= la + .015 && tb <= lb + .015) continue;
        const drop = Math.max(ta - la, tb - lb), kind = wet ? LAND_LOOK[KIND.rock] : look, sc = sideC[wet ? KIND.rock : KD[i]] || sideC[1];
        face(ja, jb, Math.min(la, ta), ta, Math.min(lb, tb), tb, kind, sc, out ? -99 : WET[n] ? G[n] - .3 : Math.min(la, lb));
        if (look.courses && !wet && drop > .9) { const xa = X(ja), za = Z(ja), xb = X(jb), zb = Z(jb), lo = Math.max(la, lb), hi = Math.min(ta, tb) - (look.lip ? .3 : .05), H = .82;
          for (let y = Math.ceil(lo / H) * H; y + H <= hi; y += H) { const q = h1(ja * 3.3 + y * 7, jb + d); if (q > .24) continue; const u0 = .02 + .2 * h1(ja, y), u1 = .98 - .2 * h1(y, jb), tall = q < .06 && y + H * 2 <= hi ? 2 : 1;
            slab(xa + (xb - xa) * u0, za + (zb - za) * u0, xa + (xb - xa) * u1, za + (zb - za) * u1, y, y + H * tall, NB[d][0], NB[d][1], .2 + .2 * h1(jb, y * 3), kind, sc, WET[n] && !out ? G[n] - .3 : Math.min(la, lb), Math.max(ta, tb)); } }
        if (!look.lip || wet || drop < .8) continue;
        // the grass fringe: a soft overhang, then blades of different lengths hanging down
        const r = rel[KD[i]] || rel[1], own = q => { let ox = NB[d][0], oz = NB[d][1]; const e = d < 2 ? (q === 0 || q === 1 ? 3 : 2) : (q === 0 || q === 2 ? 1 : 0), ex = x + NB[e][0], ez = z + NB[e][1];   // at a corner that drops both ways the fringe goes round it
          if (!(ex < 0 || ez < 0 || ex >= W || ez >= D) && !WET[ez * W + ex] && CY[(ez * W + ex) * 4 + [1, 0, 3, 2, 2, 3, 0, 1][(e < 2 ? 0 : 4) + q]] < CY[k4 + q] - .8) { ox += NB[e][0]; oz += NB[e][1]; } return [ox * LIP_OUT, oz * LIP_OUT]; };
        const oa = own(ca), ob = own(cb), xa = X(ja), za = Z(ja), xb = X(jb), zb = Z(jb), ya = ta + .02, yb = tb + .02, xA = xa + oa[0], zA = za + oa[1], xB = xb + ob[0], zB = zb + ob[1], yA = ya - .06, yB = yb - .06;
        land.tri(xa, ya, za, xA, yA, zA, xB, yB, zB, r[0], r[1], r[2], 1.02, 1.12, 1.12, 1, 0, 0, 0, 0, 0, 0); land.tri(xa, ya, za, xB, yB, zB, xb, yb, zb, r[0], r[1], r[2], 1.02, 1.12, 1.02, 1, 0, 0, 0, 0, 0, 0);
        for (let t = 0; t < 5; t++) { const t0 = t / 5 - .03, t1 = (t + 1) / 5 + .03, tm = (t0 + t1) / 2 + (h1(ja, t) - .5) * .1, long = .16 + .46 * h1(ja * 1.3 + t, jb * .7), P0x = xA + (xB - xA) * t0, P0z = zA + (zB - zA) * t0, P1x = xA + (xB - xA) * t1, P1z = zA + (zB - zA) * t1, y0 = yA + (yB - yA) * t0, y1 = yA + (yB - yA) * t1, k = .82 + .34 * h1(t * 3 + ja, 5);
          land.tri(P0x, y0, P0z, xA + (xB - xA) * tm - NB[d][0] * .05, (y0 + y1) / 2 - long, zA + (zB - zA) * tm - NB[d][1] * .05, P1x, y1, P1z, r[0], r[1], r[2], k * 1.12, k * .86, k * 1.12, 1, 0, 0, 0, 0, 0, 0); }
      }
    }
    return { land: land.n ? land.geo() : null, water: wat.n ? wat.geo() : null };
  }
  /* a waterfall: a gently bulging sheet of falling water from [xa, za] to [xb, zb] (left to right, seen from in front), with
     white water boiling at its foot. For a level's own falls. */
  function fall(xa, za, xb, zb, top, bottom, { bulge = .5 } = {}) {
    const p = new Pile(400), len = Math.hypot(xb - xa, zb - za), nx = -(zb - za) / len * -1, nz = -(xb - xa) / len * -1, N = Math.max(3, Math.round(len / 1.1)), M = Math.max(4, Math.round((top - bottom) / 2.2));
    const at = (i, j) => { const u = i / N, v = j / M, b = bulge * Math.sin(Math.min(1, (1 - v) * 1.25) * 1.57) + (h1(i * 3 + 1, j * 5) - .5) * .22, w = .035 * Math.sin(v * 9 + i) * len / N; return [xa + (xb - xa) * u - nz * 0 + nx * b + (xb - xa) / len * w, bottom + (top - bottom) * v, za + (zb - za) * u + nz * b + (zb - za) / len * w]; };
    const quad = (a, b, c, d, ua, ub, ea, eb) => { p.tri(...a, ...b, ...c, 1, 1, 1, 1, 1, 1, 0, 1, ea, 1, eb, 1, eb); let o = (p.n - 1) * 9; p.T[o] = ua; p.T[o + 3] = ub; p.T[o + 6] = ub; p.tri(...a, ...c, ...d, 1, 1, 1, 1, 1, 1, 0, 1, ea, 1, eb, 1, ea); o = (p.n - 1) * 9; p.T[o] = ua; p.T[o + 3] = ub; p.T[o + 6] = ua; };
    for (let i = 0; i < N; i++) for (let j = 0; j < M; j++) quad(at(i, j), at(i + 1, j), at(i + 1, j + 1), at(i, j + 1), i * len / N, (i + 1) * len / N, i === 0 ? 0 : 1, i === N - 1 ? 0 : 1);
    // the boil: shards of white water in a half ring
    const cx = (xa + xb) / 2, cz = (za + zb) / 2; for (let k = 0; k < N * 9; k++) { const a = h1(k, 2) * Math.PI, R = len * (.18 + .42 * h1(k, 5)), ux = (xb - xa) / len, uz = (zb - za) / len, X = cx + ux * Math.cos(a) * R * 1.1 + nx * (bulge * .6 + Math.sin(a) * R * .55), Z = cz + uz * Math.cos(a) * R * 1.1 + nz * (bulge * .6 + Math.sin(a) * R * .55), s = .22 + .5 * h1(k, 8) * (1 - R / len), y = bottom + .02;
      for (let q = 0; q < 3; q++) { const b0 = q * 2.094 + k, b1 = b0 + 2.094; p.tri(X, y + s * 1.1, Z, X + Math.cos(b1) * s, y, Z + Math.sin(b1) * s, X + Math.cos(b0) * s, y, Z + Math.sin(b0) * s, 1, 1, 1, 1, 1, 1, 0, 1, 1, 1, 1, 1, 1); const o = (p.n - 1) * 9; p.T[o] = p.T[o + 3] = p.T[o + 6] = k * 1.7; } }
    const m = new THREE.Mesh(p.geo(), waterMat()); m.renderOrder = 2; m.userData.cast = false; m.name = 'fall'; return m;
  }
  // how far a corner is from land, up to 4 m (for the water's colour and foam); worked out once for the level
  // how much of the water round a corner is shallow enough to wade (a floor just under the surface): it is drawn pale, so the way through shows
  function wade(L, j) { const { W, D, WET, DECK, WALK, G } = L, x = j % (W + 1), z = (j - x) / (W + 1); let n = 0; for (const [a, b] of [[x - 1, z - 1], [x, z - 1], [x - 1, z], [x, z]]) if (a >= 0 && b >= 0 && a < W && b < D) { const i = b * W + a; if (WET[i] && DECK[i] && WALK[i] < G[i] + .05 && WALK[i] > G[i] - .8) n += L.secretFloor && L.secretFloor(a + .5, b + .5) ? -1 : 1; } return n / 4; }
  // (L.secretFloor(x, z): shallows that stay dark until L.secretOpen() is true, and then fade up: Mirrormere's causeway)
  const SECRET = { value: 0 };
  function shore(L, j) {
    if (!L.SH) { const { W, D, WET } = L, W1 = W + 1, d = L.SH = new Float32Array(W1 * (D + 1)).fill(4), q = [];
      for (let z = 0; z <= D; z++) for (let x = 0; x <= W; x++) { let dry = false; for (const [a, b] of [[x - 1, z - 1], [x, z - 1], [x - 1, z], [x, z]]) if (a >= 0 && b >= 0 && a < W && b < D && !WET[b * W + a]) dry = true; if (dry) { d[z * W1 + x] = 0; q.push(z * W1 + x); } }
      for (let h = 0; h < q.length; h++) { const i = q[h], x = i % W1, z = (i - x) / W1, v = d[i] + 1; if (v >= 4) continue; for (const [a, b] of [[x + 1, z], [x - 1, z], [x, z + 1], [x, z - 1]]) if (a >= 0 && b >= 0 && a <= W && b <= D && d[b * W1 + a] > v) { d[b * W1 + a] = v; q.push(b * W1 + a); } } }
    return L.SH[j];
  }
  /* the land round the level: it carries on from the edge, then rolls up into wooded hills. skirtH is its height anywhere
     outside (the kits plant their far trees on it). */
  function edgeH(L, x, z) { const { W, D, G } = L; return G[clamp(Math.floor(z - (z > D / 2 ? .5 : -.5)), 0, D - 1) * W + clamp(Math.floor(x - (x > W / 2 ? .5 : -.5)), 0, W - 1)]; }
  function skirtH(L, x, z) {   // (L.hills: how much higher than the rim they roll, 26 m unless the level says)
    const { W, D } = L, ex = clamp(x, 0, W), ez = clamp(z, 0, D), out = Math.hypot(x - ex, z - ez), roll = Math.sin(x * .031 + 1.7) * Math.sin(z * .027 + .6) * 9 + Math.sin(x * .071 + z * .05) * 3.5;
    const e = L.rimMean ??= (() => { let s = 0, k = 0; for (let i = 0; i < W; i += 3) { s += edgeH(L, i, 0) + edgeH(L, i, D); k += 2; } for (let i = 0; i < D; i += 3) { s += edgeH(L, 0, i) + edgeH(L, W, i); k += 2; } return s / k; })();
    const t0 = clamp((out - 1) / 58, 0, 1), t = t0 * t0 * (3 - 2 * t0), far = clamp((out - 20) / 90, 0, 1); return edgeH(L, ex, ez) * (1 - t) + e * t + (roll * t + far * far * (z > D ? 4 : L.hills ?? 26)) + (h1(Math.round(x / 7), Math.round(z / 7)) - .5) * 2.4 * t;
  }
  function skirtGeo(L, margin = 150) {
    const { W, D } = L, P = new Pile(6000), c = new THREE.Color();
    // rings: every metre along the level's edge at the edge itself, then coarser squares outward
    const S = 6, xs = [], zs = []; for (let x = -margin; x < 0; x += S) xs.push(x); for (let x = 0; x <= W; x += 3) xs.push(x); if (xs[xs.length - 1] !== W) xs.push(W); for (let x = W + S; x <= W + margin; x += S) xs.push(x);
    for (let z = -margin; z < 0; z += S) zs.push(z); for (let z = 0; z <= D; z += 3) zs.push(z); if (zs[zs.length - 1] !== D) zs.push(D); for (let z = D + S; z <= D + margin; z += S) zs.push(z);
    const at = (x, z) => { const rim = x >= 0 && x <= W && z >= 0 && z <= D, j = rim || Math.hypot(clamp(x, 0, W) - x, clamp(z, 0, D) - z) < 1 ? 0 : 1; return [x + (h1(x, z) - .5) * 3 * j, skirtH(L, x, z) - (rim ? .06 : 0), z + (h1(z, x + 3) - .5) * 3 * j]; };
    const pts = zs.map(z => xs.map(x => at(x, z)));
    for (let b = 0; b < zs.length - 1; b++) for (let a = 0; a < xs.length - 1; a++) { if (xs[a] >= 0 && xs[a + 1] <= W && zs[b] >= 0 && zs[b + 1] <= D) continue;
      const p = pts[b][a], q = pts[b][a + 1], r = pts[b + 1][a], s = pts[b + 1][a + 1], v = .84 + .22 * h1(a * 3, b), w = .84 + .22 * h1(a, b * 3);
      // steep ground is bare rock, the rest is grass
      const put = (A, B, C, k) => { const ux = B[0] - A[0], uy = B[1] - A[1], uz = B[2] - A[2], vx = C[0] - A[0], vy = C[1] - A[1], vz = C[2] - A[2], ny = uz * vx - ux * vz, l = Math.hypot(uy * vz - uz * vy, ny, ux * vy - uy * vx) || 1, rock = ny / l < .62, m = rock ? 2 + LAND_LOOK[KIND.rock].side[0] : 1, q = rock ? k * .5 : k; P.tri(...A, ...B, ...C, 1, 1, 1, q * (rock ? 1.7 : 1), q * (rock ? 1.7 : 1), q * (rock ? 1.7 : 1), m, 3, 3, 3, 3, 3, 3); };
      if (h1(a, b) > .5) { put(p, r, s, v); put(p, s, q, w); } else { put(p, r, q, v); put(q, r, s, w); } }
    // a curtain of rock down from the hills' own edge, facing in: where the level's edge drops sheer there is no gap to see the sky through
    const hang = (A, B) => { const a = [A[0], A[1] - 14, A[2]], b = [B[0], B[1] - 14, B[2]], m = 2 + LAND_LOOK[KIND.rock].side[0]; P.tri(...A, ...B, ...b, 1, 1, 1, .8, .8, .7, m, 9, 0, 9, 0, 0, 9); P.tri(...A, ...b, ...a, 1, 1, 1, .8, .7, .7, m, 9, 0, 0, 9, 0, 9); };
    const ix = xs.map((x, i) => i).filter(i => xs[i] >= 0 && xs[i] <= W), iz = zs.map((z, i) => i).filter(i => zs[i] >= 0 && zs[i] <= D), z0 = iz[0], z1 = iz[iz.length - 1], x0 = ix[0], x1 = ix[ix.length - 1];
    for (let k = 0; k < ix.length - 1; k++) { hang(pts[z0][ix[k + 1]], pts[z0][ix[k]]); hang(pts[z1][ix[k]], pts[z1][ix[k + 1]]); }
    for (let k = 0; k < iz.length - 1; k++) { hang(pts[iz[k]][x0], pts[iz[k + 1]][x0]); hang(pts[iz[k + 1]][x1], pts[iz[k]][x1]); }
    return P.geo();
  }

  /* ---------------- the level, as play.js wants it ----------------
     Returns the same shape ROOM.build returns, so shared/play.js plays a hand-made level unchanged.
     o: { id, name, type: { name, fog, sky, tint }, start: { x, z, face }, exits, add: [meshes], grounds: [meshes] } */
  function room(L, o) {
    L.ready = true; shaped(L);
    const g = new THREE.Group(), grounds = [], landM = L.landM ||= groundMat(L), waterM = waterMat();
    let chunks = 0; const waters = [];
    const CK = o.chunk || CHUNK;   // a level may draw its land in bigger pieces: fewer draws in wide views, a little less skipped out of view
    for (let Z = 0; Z < L.D; Z += CK) for (let X = 0; X < L.W; X += CK) {
      const c = chunkGeo(L, X, Z, Math.min(L.W, X + CK), Math.min(L.D, Z + CK)); chunks++;
      if (c.land) { const m = new THREE.Mesh(c.land, landM); m.userData.cast = true; g.add(m); grounds.push(m); }
      if (c.water) waters.push(c.water);
    }
    // all the water is one mesh (flat and cheap to draw; a draw per land piece in a wide view was the bigger cost)
    if (waters.length) { const w = new THREE.BufferGeometry(), names = Object.keys(waters[0].attributes);
      for (const a of names) { const A0 = waters[0].attributes[a], is = A0.itemSize, n = waters.reduce((k, q) => k + q.attributes[a].count, 0), arr = new A0.array.constructor(n * is); let o2 = 0;
        for (const q of waters) { arr.set(q.attributes[a].array, o2); o2 += q.attributes[a].array.length; } w.setAttribute(a, new THREE.BufferAttribute(arr, is, A0.normalized)); }
      w.computeBoundingSphere(); const m = new THREE.Mesh(w, waterM); m.renderOrder = 1; m.userData.cast = false; m.receiveShadow = true; m.name = 'water'; g.add(m); grounds.push(m); }
    if (o.skirt !== false) { const m = new THREE.Mesh(skirtGeo(L), landM); m.userData.cast = false; m.name = 'hills'; g.add(m); }
    { const h = halos(); if (h) g.add(h); GLOWS = []; }
    const lawn = o.grass === false ? null : GRASS.build(L, o.grass || {}); if (lawn) g.add(lawn);
    for (const lf of L.lifts) {
      const P = [], C = []; boxTo(P, C, lf.x0, -.5, lf.z0, lf.x1, 0, lf.z1, 0xa06a36);
      lf.mesh = new THREE.Mesh(geo(P, C), mat({ grain: 3 })); lf.mesh.position.y = lf.y; g.add(lf.mesh); grounds.push(lf.mesh);
    }
    // the woods on the hills round the level (levels/meadow-kit.js): `forest: { kinds, tint, keep }`
    if (o.forest && typeof MEADOWKIT !== 'undefined') { L.woods = MEADOWKIT.forest(L, o.forest); g.add(L.woods.mesh); }
    for (const m of o.add || []) g.add(m);
    grounds.push(...(o.grounds || []));
    const st = o.start, pip = MODELS.makePip();
    pip.position.set(st.x, surf(L, st.x, st.z), st.z); pip.rotation.y = (180 - st.face) * Math.PI / 180; g.add(pip);
    for (const f of o.foes || []) g.add(f.m);
    // treasure and the level's things (shared/finds.js makes them): items { k, m, hidden }, chests { m, holds, hidden },
    // cracks { cells: [[x, z], ...], cx, cz, m } (its squares are solid until broken), signs { x, z, text | lines, when },
    // hits and zones (things a swing works, places Pip steps on), cull (moving props drawn only when in the picture)
    for (const it of o.items || []) if (it.m && !it.m.parent && !it.noAdd) g.add(it.m);
    for (const c of o.chests || []) g.add(c.m);
    for (const k of o.cracks || []) g.add(k.m);
    for (const m of o.cull || []) if (!m.parent) g.add(m);
    for (const n of o.npcs || []) g.add(n.m);
    const solids = [...(o.solids || []), ...(o.npcs || []).filter(n => n.r).map(n => [n.m.position.x, n.m.position.z, n.r])];
    const walls = Array.from({ length: L.D }, () => Array(L.W).fill('.'));
    for (const k of o.cracks || []) for (const [x, z] of k.cells) walls[z][x] = 'x';
    return { group: g, grounds, occluders: [], solids, foes: o.foes || [], npcs: o.npcs || [], pip, items: o.items || [], chests: (o.chests || []).map(c => ({ open: 0, opened: false, ...c })),
      traps: [], cracks: (o.cracks || []).map(k => ({ hits: 0, ...k })), exits: o.exits || [], hits: o.hits || [], zones: o.zones || [], cull: o.cull || [],
      bounces: [], signs: (o.signs || []).map(sg => ({ said: -99, ...sg })), spinners: [], flames: [], water: new THREE.Texture(),
      landAt: (x, z) => landAt(L, x, z),
      surfAt: (x, z) => { const s = surf(L, x, z), mv = moverAt(L, x, z); return mv ? Math.max(s, mv.y) : s; },
      isWater: (x, z) => isWater(L, Math.floor(x), Math.floor(z)),
      wetAt: (x, z) => !moverAt(L, x, z) && isWater(L, Math.floor(x), Math.floor(z)),
      wetCell: (x, z) => !moverCell(L, x, z) && isWater(L, x, z),
      onMover: (x, z) => !!moverAt(L, x, z), trapAt: (x, z) => trapAt(L, x, z), levelAt: () => 0,
      groundAt: (x, z) => (o.groundAt && o.groundAt(x, z)) || groundAt(L, x, z), sounds: o.sounds || [], bed: o.bed,
      id: o.id, name: o.name, journey: o.journey, walls, size: [L.W, L.D], type: o.type, start: st,
      tris: ROOM.countTris(g), chunks };
  }
  /* every frame: the lifts */
  function update(L, dt, Wd) {
    TIME.value += dt;
    if (L.woods && !L.woods.baked) MEADOWKIT.bake(L.woods);
    if (L.secretOpen) SECRET.value = clamp(SECRET.value + (L.secretOpen() ? dt / 3 : -dt), 0, 1);
    if (!Wd) return;
    const p = Wd.pip.position;
    for (const mv of L.movers) {
      const dx = mv.px === null ? 0 : mv.x - mv.px, dz = mv.pz === null ? 0 : mv.z - mv.pz; mv.px = mv.x; mv.pz = mv.z;
      mv.rider = !Wd.air && !Wd.pop && Math.abs(Wd.py - mv.y) < .45 && Math.hypot(p.x - (mv.x - dx), p.z - (mv.z - dz)) < mv.r;
      if (!mv.rider) continue;
      p.x += dx; p.z += dz; Wd.camPos.x += dx; Wd.camPos.z += dz;
      if (mv.moving) { const ox = p.x - mv.x, oz = p.z - mv.z, d = Math.hypot(ox, oz), R = mv.r - .3; if (d > R) { p.x = mv.x + ox / d * R; p.z = mv.z + oz / d * R; } }   // he holds on while it moves
    }
    for (const lf of L.lifts) {
      const on = onLift(lf, Math.floor(p.x), Math.floor(p.z)) && Math.abs(Wd.py - lf.y) < .8; lf.t += dt;
      if (lf.state === 'down') { if (on) { if (lf.t > .5) lf.state = 'up'; } else lf.t = 0; }
      else if (lf.state === 'up') { lf.y = Math.min(lf.high, lf.y + lf.speed * dt); if (lf.y >= lf.high) { lf.state = 'top'; lf.t = 0; } }
      else if (lf.state === 'top') { if (on) lf.t = 0; else if (lf.t > 3) lf.state = 'lower'; }
      else if (lf.state === 'lower') { lf.y = Math.max(lf.low, lf.y - lf.speed * dt); if (lf.y <= lf.low) { lf.state = 'down'; lf.t = 0; } }
      if (lf.mesh) lf.mesh.position.y = lf.y;
    }
  }
  /* plug a level into the shared loader: a room file with `level: <id>` is built by that level's build() */
  const LEVELS = {};
  function register(id, build) {
    LEVELS[id] = build;
    if (!ROOM.build.__land) { const plain = ROOM.build; ROOM.build = (r, ART) => LEVELS[r.level] ? LEVELS[r.level](r, ART) : plain(r, ART); ROOM.build.__land = true; }
  }
  return { TIME, quadT, boxT, KIND, TILE, LOOK: LAND_LOOK, TOP, SIDE, WATER, FOAM, BLOCK, CHUNK, clamp, h1, inPoly, segT, lineDist, lineX, wob, create, I, each, walls, ramps, paths, walk, deck, block, lift, mover, link,
    surf, isWater, trapAt, traps, trapPatches, mat, quadTo, boxTo, geo, room, update, register, fall, glow, skirtH, shaped, noise, tiles, AVG, waterMat, groundMat, Pile, CUTGLSL };
})();
