/* ======================= levels/upper-kit.js =======================
   UPPER: walkable layers above the land, that Pip can also walk UNDER. Written for Amberfall (Level 4) and
   Lantern Deep (Level 5) by the third level builder. Asked for as shared code in levels/amberfall/PROGRESS.md.

   The land (shared/land.js) has one height per square, so a rope bridge or a canopy walkway over the
   forest floor would be a solid wall from the floor up to the bridge. Here a square may also carry any
   number of upper layers (a bridge, a ring round a trunk, a fungus step, the top of a hollow log).
   Which one Pip is on depends on his own height: the highest layer no more than 0.6 m above his
   feet, else the land. So he walks under a bridge on the floor, and along it on top; rising through a
   layer from below lands him on it (like a one-way platform).

   A level:
     const U = UPPER.create(L)
     UPPER.paint(U, x0, z0, x1, z1, (cx, cz) => height or null)    add layers (helpers: ring, line, spiral)
     U.movers.push({ at(x, z, y) })                                  a moving floor (Old Rootback)
     UPPER.traps(U, { start })                                       no dead ends, layer by layer
     room.surfAt = (x, z) => UPPER.surf(U, x, z) ... (see UPPER.plug)
     every frame: UPPER.update(U, world)                             his height, the rails, and the safe return */
const UPPER = (() => {
  const { clamp, BLOCK } = LAND;
  const REACH = .6;   // a layer counts as underfoot up to this far above Pip's feet (he steps up 0.55, and his height eases onto a step)
  function create(L) { return { L, ups: new Map(), movers: [], world: null, skip: new Set(), first: null, trapU: null, trapG: null, stand: null, onUp: false }; }
  // one more layer at square i (layers within 0.4 m of each other merge, keeping the higher)
  function add(U, i, h) {
    let a = U.ups.get(i); if (!a) U.ups.set(i, a = []);
    for (let k = 0; k < a.length; k++) if (Math.abs(a[k] - h) < .4) { a[k] = Math.max(a[k], h); return; }
    a.push(h); a.sort((p, q) => p - q);
  }
  function paint(U, x0, z0, x1, z1, fn) {
    const { W, D } = U.L;
    for (let z = Math.max(0, Math.floor(z0)); z < Math.min(D, Math.ceil(z1)); z++) for (let x = Math.max(0, Math.floor(x0)); x < Math.min(W, Math.ceil(x1)); x++) {
      const h = fn(x + .5, z + .5); if (Array.isArray(h)) for (const v of h) add(U, z * W + x, v); else if (h !== null && h !== undefined) add(U, z * W + x, h);
    }
  }
  /* shapes: a ring round a point, a straight walkway (with a sag), a spiral of steps */
  const ang = (cx, cz, x, z) => Math.atan2(z - cz, x - cx);
  // skip(angle in degrees) may leave part of the ring out (where a spiral arrives under it)
  function ring(U, cx, cz, r0, r1, h, skip) { paint(U, cx - r1, cz - r1, cx + r1, cz + r1, (x, z) => { const d = Math.hypot(x - cx, z - cz); return d >= r0 && d < r1 && !(skip && skip(ang(cx, cz, x, z) * 180 / Math.PI)) ? h : null; }); }
  // a walkway from a to b, w wide, height h0 to h1, sagging `sag` in the middle (a rope bridge). hAt(t) is returned for drawing
  function line(U, a, b, h0, h1, w = 3.2, sag = 0) {
    const hAt = t => h0 + (h1 - h0) * t - sag * Math.sin(Math.PI * t);
    paint(U, Math.min(a[0], b[0]) - w, Math.min(a[1], b[1]) - w, Math.max(a[0], b[0]) + w, Math.max(a[1], b[1]) + w, (x, z) => {
      const [t, d] = LAND.segT(x, z, a, b); return d < w / 2 ? hAt(t) : null; });
    return hAt;
  }
  /* a spiral of steps round (cx, cz) between radii r0 and r1: from angle a0 (degrees; 0 = east, 90 = south) turning
     `sweep` degrees (+ = east to south to west; more than 360 goes round again, a turn above), rising from h0 to h1 (smoothly, like a ramp, or in steps of `step` metres). Returns hAt(u), u in 0..1 */
  function spiral(U, cx, cz, r0, r1, a0, sweep, h0, h1, step = 0) {
    const hAt = u => step ? h0 + Math.round((h1 - h0) * clamp(u, 0, 1) / step) * step : h0 + (h1 - h0) * clamp(u, 0, 1);
    paint(U, cx - r1, cz - r1, cx + r1, cz + r1, (x, z) => {
      const d = Math.hypot(x - cx, z - cz); if (d < r0 || d >= r1) return null;
      let a = ang(cx, cz, x, z) * 180 / Math.PI - a0; a = sweep > 0 ? ((a % 360) + 360) % 360 : ((-a % 360) + 360) % 360;
      const out = []; for (let aa = a; aa <= Math.abs(sweep); aa += 360) out.push(hAt(aa / Math.abs(sweep)));   // more than one turn: one layer per turn
      return out.length ? out : null;
    });
    return hAt;
  }

  /* ---------------- where Pip stands ---------------- */
  /* the height layers are judged by: Pip's feet; but on his feet, the layer he stands on (his height eases onto each
     step a moment late, so at a run up a climb his feet lag behind the step he is on, and the next step looked too high) */
  const yOf = U => { const Wd = U.world; if (!Wd) return -1e9; if (Wd.pop && !Wd.pop.moved && Wd.pop.__up) return Wd.pop.to.y;
    return !Wd.air && U.stand !== null && Math.abs(U.stand - Wd.py) < 1 ? Math.max(Wd.py, U.stand) : Wd.py; };
  // the layer at (x, z) for someone whose feet are at y: { h, kind: 'land' | 'up' | 'mover', i, node }
  function layerAt(U, x, z, y = yOf(U)) {
    const L = U.L, i = clamp(Math.floor(z), 0, L.D - 1) * L.W + clamp(Math.floor(x), 0, L.W - 1);
    let best = null, kind = 'land', node = i;
    const a = U.ups.get(i);
    if (a) for (let k = a.length - 1; k >= 0; k--) if (a[k] <= y + REACH) { best = a[k]; kind = 'up'; node = U.first ? U.first.get(i) + k : -1; break; }
    for (const m of U.movers) { const r = m.at(x, z, y); if (!r) continue; if (r.wall) return { h: r.h, kind: 'mover', i, node: -1 };
      if (r.h <= y + REACH && (best === null || r.h > best)) { best = r.h; kind = 'mover'; node = -1; } }
    if (best !== null) return { h: best, kind, i, node };
    return { h: LAND.surf(L, x, z), kind: 'land', i, node: i };
  }
  /* rails: while Pip is up on a walkway, the side of it is a rail 1.2 m high wherever stepping off would drop him more
     than a metre. Walking can't cross it; a jump can (that's how he jumps off on purpose, onto a leaf pile, say).
     play.js asks about whole squares (whole-number x, z) only when checking what is in his way, never for the ground
     under him, so the rail is only ever a wall, never something he lands on. */
  function rail(U, x, z, l) {
    const Wd = U.world; if (!Wd || !U.onUp || Wd.pop) return null;
    const p = Wd.pip.position; if (x === Math.floor(p.x) && z === Math.floor(p.z)) return null;
    const y = yOf(U); if (l.h >= y - 1) return null;
    let top = -1e9; const L = U.L;
    for (let dz = -1; dz <= 1; dz++) for (let dx = -1; dx <= 1; dx++) { const nx = x + dx, nz = z + dz; if (nx < 0 || nz < 0 || nx >= L.W || nz >= L.D) continue;
      const a = U.ups.get(nz * L.W + nx); if (a) for (const h of a) if (h >= y - 1.5 && h <= y + REACH) top = Math.max(top, h); }
    return top > -1e9 && Wd.py < top + 1.2 ? top + 1.2 : null;
  }
  function surf(U, x, z) { const l = layerAt(U, x, z); if (Number.isInteger(x) && Number.isInteger(z)) { const r = rail(U, x, z, l); if (r !== null) return r; } return l.h; }
  function isWater(U, x, z) { if (x < 0 || z < 0 || x >= U.L.W || z >= U.L.D) return false; const l = layerAt(U, x + .5, z + .5); return l.kind === 'land' && LAND.isWater(U.L, x, z); }
  function trapAt(U, x, z) {
    if (!U.trapG) return false; const l = layerAt(U, x, z);
    if (l.kind === 'mover') return false; if (l.kind === 'up') return !!U.trapU[l.node - U.L.W * U.L.D];
    return !!U.trapG[l.i];
  }
  // the room play.js plays asks these
  // water at an exact point (for landing and the safe spot), and on a moving floor of ours (never a safe spot to come back to)
  function wetAt(U, x, z) { const l = layerAt(U, x, z); return l.kind === 'land' && LAND.isWater(U.L, Math.floor(x), Math.floor(z)); }
  const onMover = (U, x, z) => U.movers.some(m => m.at(x, z, yOf(U)));
  // the room play.js plays asks these (wetAt, wetCell and onMover are what shared/play.js asks since the populate brief's part 1)
  function plug(U, R) {
    const mv = R.onMover;
    Object.assign(R, { layered: (x0, z0, x1, z1) => { for (let z = Math.floor(z0); z <= z1; z++) for (let x = Math.floor(x0); x <= x1; x++) if (U.ups.has(z * U.L.W + x)) return true; return false; },   // is there a walkway over (or in) this box?
      surfAt: (x, z) => surf(U, x, z), isWater: (x, z) => isWater(U, x, z), wetCell: (x, z) => isWater(U, x, z), wetAt: (x, z) => wetAt(U, x, z),
      onMover: (x, z) => onMover(U, x, z) || !!(mv && mv(x, z)), trapAt: (x, z) => trapAt(U, x, z),
      layers: Wd => { U.world = Wd; U.stand = null; U.onUp = false; } });   // he is about to be put down at a height of his own (play.js placeAt)
    return R;
  }

  /* every frame: remember the world (for Pip's height), and fix the safe return. play.js picks the spot to pop back
     to before it knows about layers, so a spot on a bridge looked wrong to it; here the same choice is made again,
     layer by layer, before Pip is moved. */
  function update(U, Wd) {
    U.world = Wd; if (!Wd) return;
    if (!Wd.air && !Wd.pop) { const l = layerAt(U, Wd.pip.position.x, Wd.pip.position.z); U.stand = l.h; U.onUp = l.kind === 'up'; } else if (!Wd.air) U.stand = null;
    if (!Wd.pop || Wd.pop.__up || Wd.pop.moved) return;
    const good = s => { if (!s) return false; const l = layerAt(U, s.x, s.z, s.y); return l.kind !== 'mover' && Math.abs(l.h - s.y) < .1 && !isWater0(U, l, s) && !trapNode(U, l); };
    const st = { x: Wd.start.x, z: Wd.start.z, y: LAND.surf(U.L, Wd.start.x, Wd.start.z) };
    const to = [Wd.lastSafe, ...Wd.safeLog.slice().reverse()].find(good) || st;
    Wd.pop.to = { x: to.x, y: to.y, z: to.z }; Wd.pop.__up = true;
  }
  const isWater0 = (U, l, s) => l.kind === 'land' && LAND.isWater(U.L, Math.floor(s.x), Math.floor(s.z));
  const trapNode = (U, l) => !U.trapG ? false : l.kind === 'up' ? !!U.trapU[l.node - U.L.W * U.L.D] : !!U.trapG[l.i];

  /* ---------------- no dead ends, layer by layer ----------------
     The same question as LAND.traps (could Pip standing here ever get back to the start?), asked of every layer
     of every square. From a layer Pip can walk or fall to whatever layer he lands on next door, and jump up to any
     layer one jump above. A fall of more than `fall` metres pops him back, so it is no way home. Lifts join their
     bottom and their top. Writes L.TRAP and L.BACK (any layer) for the trap map, U.trapG / U.trapU for the game,
     and returns the display height of each square (its top layer) for the map. */
  function traps(U, { start, climb = PLAY.CLIMB.one - .1, fall = 30 } = {}) {
    const L = U.L, { W, D, WALK, WET, DECK, SKIP } = L, N = W * D, upSq = [], upH = [];
    U.first = new Map();
    for (const [i, a] of U.ups) { U.first.set(i, N + upSq.length); for (const h of a) { upSq.push(i); upH.push(h); } }
    const M = N + upSq.length, H = k => k < N ? WALK[k] : upH[k - N], SQ = k => k < N ? k : upSq[k - N];
    const standG = i => WALK[i] < BLOCK && (!WET[i] || DECK[i]);
    const settle = (t, y) => { const f = U.first.get(t); if (f !== undefined) { const a = U.ups.get(t); for (let k = a.length - 1; k >= 0; k--) if (a[k] <= y + REACH) return f + k; } return t; };
    const rev = new Array(M); const edge = (a, b) => { (rev[b] || (rev[b] = [])).push(a); };
    const N4 = [[1, 0], [-1, 0], [0, 1], [0, -1]];
    for (let a = 0; a < M; a++) {
      if (a < N && !standG(a)) continue;
      const s = SQ(a), y = H(a), x = s % W, z = (s - x) / W;
      for (const [dx, dz] of N4) {
        const nx = x + dx, nz = z + dz; if (nx < 0 || nz < 0 || nx >= W || nz >= D) continue; const t = nz * W + nx;
        const k = settle(t, y);
        if (k === t) { if (standG(t) && WALK[t] <= y + climb && WALK[t] >= y - fall) edge(a, t); }
        else if (H(k) >= y - fall) edge(a, k);
        const f = U.first.get(t);
        if (f !== undefined) { const ar = U.ups.get(t); for (let j = 0; j < ar.length; j++) if (ar[j] > y + REACH && ar[j] <= y + climb) edge(a, f + j); }
      }
    }
    for (const lf of L.lifts) {
      const bottom = [], top = [];
      for (let z = lf.z0 - 1; z <= lf.z1; z++) for (let x = lf.x0 - 1; x <= lf.x1; x++) {
        if (x < 0 || z < 0 || x >= W || z >= D) continue; const i = z * W + x;
        if (x >= lf.x0 && x < lf.x1 && z >= lf.z0 && z < lf.z1) { bottom.push(i); continue; }
        if (Math.abs(WALK[i] - lf.high) < .6) top.push(i);
        const f = U.first.get(i); if (f !== undefined) U.ups.get(i).forEach((h, j) => { if (Math.abs(h - lf.high) < .6) top.push(f + j); });
      }
      for (const a of bottom) for (const b of top) { edge(a, b); edge(b, a); }
    }
    // a way across that is not land or a lift (a ride on rails, a run of stepping stones to jump): LAND.link's two rects reach each other, layers included
    for (const [ra, rb] of L.links) {
      const cells = r => { const out = []; for (let z = r[1]; z < r[3]; z++) for (let x = r[0]; x < r[2]; x++) { if (x < 0 || z < 0 || x >= W || z >= D) continue; const i = z * W + x;
        if (standG(i)) out.push(i); const f = U.first.get(i); if (f !== undefined) U.ups.get(i).forEach((h, j) => out.push(f + j)); } return out; };
      const A = cells(ra), B = cells(rb); for (const a of A) for (const b of B) { edge(a, b); edge(b, a); }
    }
    const BK = new Uint8Array(M), s0 = Math.floor(start.z) * W + Math.floor(start.x), q = [s0]; BK[s0] = 1;
    for (let h = 0; h < q.length; h++) { const b = q[h]; for (const a of rev[b] || []) if (!BK[a]) { BK[a] = 1; q.push(a); } }
    U.trapG = new Uint8Array(N); U.trapU = new Uint8Array(upSq.length); L.TRAP.fill(0); L.BACK.fill(0);
    const show = new Float32Array(N);
    for (let i = 0; i < N; i++) { show[i] = WALK[i] < BLOCK ? WALK[i] : 0; if (standG(i)) { if (BK[i]) L.BACK[i] = 1; else if (!SKIP[i]) U.trapG[i] = L.TRAP[i] = 1; } }
    for (let j = 0; j < upSq.length; j++) { const i = upSq[j]; show[i] = Math.max(show[i], upH[j]); if (BK[N + j]) L.BACK[i] = 1; else if (!U.skip.has(i)) { U.trapU[j] = 1; L.TRAP[i] = 1; } }
    return { show, upNodes: upSq.length };
  }
  return { create, add, paint, ring, line, spiral, layerAt, surf, isWater, wetAt, trapAt, plug, update, traps };
})();
