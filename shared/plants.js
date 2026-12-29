/* ======================= shared/plants.js =======================
   Green things and ground clutter, drawn in bulk: plant shapes made in code (faceted, flat-shaded, in the
   colours of Christopher's kit pictures), scattered over a level's land by rules, merged into one mesh per
   area so a whole forest costs a handful of draws, and swaying in the breeze. Real models in src/ (the mossy
   boulder, small rock, flower bush) are drawn as instanced batches. When the model builder's real palms
   arrive, they replace the code shapes here; the scattering stays.

   PLANTS.SHAPES  name -> { geo, tris, solid }   the plant shapes (see the makers below)
   PLANTS.scatter(L, rules, opts)                 -> list of { shape, x, y, z, rot, s, lean } spots
   PLANTS.build(L, spots, opts)                   -> { meshes, solids, tris, counts }
   Each vertex carries `sway` (0 at the root, 1 at a leaf tip); LAND.mat({ sway: true }) moves it with LAND.TIME. */
const PLANTS = (() => {
  const { h1, clamp } = LAND, V = THREE.Vector3, col = new THREE.Color();

  /* ---------------- a little mesh builder: triangles with a colour and a sway amount per corner ---------------- */
  class G {
    constructor() { this.P = []; this.C = []; this.S = []; }
    tri(a, b, c, hex, k = 1, sa = 0, sb = sa, sc = sb) { col.set(hex).multiplyScalar(k); for (const [p, s] of [[a, sa], [b, sb], [c, sc]]) { this.P.push(p[0], p[1], p[2]); this.C.push(col.r, col.g, col.b); this.S.push(s); } }
    quad(a, b, c, d, hex, k, sa, sb, sc, sd) { this.tri(a, b, c, hex, k, sa, sb, sc); this.tri(a, c, d, hex, k, sa, sc, sd); }
    // a tapered six-sided tube along a list of points, radius r0 -> r1, rings coloured alternately (palm trunk bands)
    tube(pts, r0, r1, c0, c1, s0 = 0, s1 = 0, sides = 6) {
      const rings = pts.map((p, i) => { const t = i / (pts.length - 1), r = r0 + (r1 - r0) * t; return Array.from({ length: sides }, (_, j) => { const a = j / sides * Math.PI * 2 + i * .3; return [p[0] + Math.cos(a) * r, p[1], p[2] + Math.sin(a) * r]; }); });
      for (let i = 0; i < pts.length - 1; i++) for (let j = 0; j < sides; j++) { const j2 = (j + 1) % sides, t0 = i / (pts.length - 1), t1 = (i + 1) / (pts.length - 1);
        this.quad(rings[i][j], rings[i][j2], rings[i + 1][j2], rings[i + 1][j], i % 2 ? c1 : c0, .85 + .3 * h1(i, j), s0 + (s1 - s0) * t0, s0 + (s1 - s0) * t0, s0 + (s1 - s0) * t1, s0 + (s1 - s0) * t1); }
    }
    // a leaf: a spine from `base` out along `yaw`, rising then drooping, folded into a shallow V, tapered at both ends
    leaf(base, yaw, len, width, rise, droop, segs, cUp, cDown, s0 = .4, s1 = 1, pitch = 0) {
      const d = [Math.cos(yaw), 0, Math.sin(yaw)], sd = [-Math.sin(yaw), 0, Math.cos(yaw)], spine = [], L = [], R = [];
      for (let i = 0; i <= segs; i++) {
        const t = i / segs, r = len * t * Math.cos(pitch), y = base[1] + rise * t + len * t * Math.sin(pitch) - droop * t * t, w = width * Math.sin(Math.PI * Math.min(1, t * 1.15 + .02)) * (1 - .25 * t);
        const p = [base[0] + d[0] * r, y, base[2] + d[2] * r]; spine.push(p);
        L.push([p[0] + sd[0] * w, p[1] - w * .35, p[2] + sd[2] * w]); R.push([p[0] - sd[0] * w, p[1] - w * .35, p[2] - sd[2] * w]);
      }
      for (let i = 0; i < segs; i++) { const sa = s0 + (s1 - s0) * i / segs, sb = s0 + (s1 - s0) * (i + 1) / segs, k = .9 + .2 * h1(i, yaw);
        this.quad(spine[i], spine[i + 1], L[i + 1], L[i], cUp, k, sa, sb, sb, sa); this.quad(spine[i], R[i], R[i + 1], spine[i + 1], cDown, k, sa, sa, sb, sb); }
    }
    // a faceted lump (rock, coconut, bush body)
    lump(c, r, hex, k = 1, s = 0, detail = 0, squash = 1) {
      const g = new THREE.IcosahedronGeometry(r, detail).toNonIndexed(), p = g.attributes.position;
      for (let i = 0; i < p.count; i += 3) { const v = [0, 1, 2].map(j => [p.getX(i + j) + c[0], p.getY(i + j) * squash + c[1], p.getZ(i + j) + c[2]]); this.tri(v[0], v[1], v[2], hex, k * (.88 + .24 * h1(i, r)), s, s, s); }
    }
    geo() { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(this.P, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(this.C, 3)); g.setAttribute('sway', new THREE.Float32BufferAttribute(this.S, 1)); return g; }
  }

  /* ---------------- the shapes, in the kit's colours (art/reference/epic/K1_tropical_plant_kit.png) ---------------- */
  const FROND = 0xbcd448, FROND_D = 0x5f9a2c, TRUNK = 0xc08040, TRUNK_D = 0x8e5a2a, NUT = 0x9a5a26, LEAF = 0x4f9a3a, PINK = 0xf27aa4, STAMEN = 0xffc030;
  const SHAPES = {};
  function palm(h, lean, fronds, nuts, seed) {
    const g = new G(), pts = [], n = 7;
    for (let i = 0; i <= n; i++) { const t = i / n; pts.push([lean * h * t * t, h * t, 0]); }
    g.tube(pts, .42, .24, TRUNK, TRUNK_D, 0, .25);
    const top = pts[n];
    for (let j = 0; j < fronds; j++) { const yaw = j / fronds * Math.PI * 2 + h1(seed, j) * .4, len = h * .42 + h1(j, seed) * 1.2;
      g.leaf([top[0], top[1] + .1, top[2]], yaw, len, .85, .6, len * .55, 4, FROND, FROND_D, .5, 1); }
    for (let j = 0; j < nuts; j++) { const a = j / nuts * Math.PI * 2; g.lump([top[0] + Math.cos(a) * .32, top[1] - .35, top[2] + Math.sin(a) * .32], .24, NUT, 1, .4); }
    return g;
  }
  function make() {
    if (SHAPES.palm) return SHAPES;
    SHAPES.palm = { g: palm(8.5, .18, 8, 3, 1), solid: .45 };
    SHAPES.palmLean = { g: palm(7.5, .75, 8, 3, 2), solid: .45 };
    SHAPES.palmYoung = { g: palm(3.4, .08, 6, 0, 3), solid: .35 };
    { const g = new G(); g.tube([[0, 0, 0], [0, .9, 0]], .2, .14, 0x9a8a3a, 0x7a6a2a, 0, .1, 5);
      for (let j = 0; j < 5; j++) g.leaf([0, .8, 0], j / 5 * Math.PI * 2 + .3, 2.1, .62, 1.1, 1.3, 3, FROND, FROND_D, .3, 1, .5);
      SHAPES.banana = { g, solid: .3 }; }
    { const g = new G(); for (let j = 0; j < 6; j++) g.leaf([0, .05, 0], j / 6 * Math.PI * 2 + h1(j, 9) * .5, 1.25, .28, .7, .85, 2, 0xa8cc44, 0x6a9a30, .2, 1, .6);
      SHAPES.fern = { g }; }
    { const g = new G(); g.lump([0, .55, 0], .7, LEAF, 1, .15, 0, .85); g.lump([.45, .45, .2], .5, 0x5aa840, 1, .2, 0, .85); g.lump([-.4, .45, -.25], .5, 0x468a36, 1, .2, 0, .85);
      for (let j = 0; j < 5; j++) { const a = j / 5 * Math.PI * 2 + .4, r = .6, c = [Math.cos(a) * r, .7 + .2 * h1(j, 4), Math.sin(a) * r], o = [Math.cos(a), .4, Math.sin(a)];
        for (let p = 0; p < 5; p++) { const b = p / 5 * Math.PI * 2, b2 = (p + 1) / 5 * Math.PI * 2, s = .26;
          const u = [-o[2], 0, o[0]], w = [0, 1, 0], pt = q => [c[0] + o[0] * .08 + (u[0] * Math.cos(q) + w[0] * Math.sin(q)) * s, c[1] + (u[1] * Math.cos(q) + w[1] * Math.sin(q)) * s, c[2] + o[2] * .08 + (u[2] * Math.cos(q) + w[2] * Math.sin(q)) * s];
          g.tri([c[0] + o[0] * .02, c[1], c[2] + o[2] * .02], pt(b), pt(b2), PINK, .95 + .1 * p / 5, .3, .4, .4); }
        g.tri([c[0], c[1], c[2]], [c[0] + o[0] * .3, c[1] + .12, c[2] + o[2] * .3], [c[0] + o[0] * .25, c[1] + .18, c[2] + o[2] * .25], STAMEN, 1, .3, .4, .4); }
      SHAPES.hibiscus = { g, solid: .45 }; }
    { const g = new G(); for (let j = 0; j < 6; j++) { const a = j / 6 * Math.PI * 2 + h1(j, 5) * .6, r = .1, h = .34 + .26 * h1(j, 6), lean = .2;
        const b0 = [Math.cos(a) * r - Math.sin(a) * .06, 0, Math.sin(a) * r + Math.cos(a) * .06], b1 = [Math.cos(a) * r + Math.sin(a) * .06, 0, Math.sin(a) * r - Math.cos(a) * .06];
        g.tri(b0, b1, [Math.cos(a) * (r + lean), h, Math.sin(a) * (r + lean)], j % 2 ? 0xa4b84a : 0x84a03e, 1, 0, 0, 1); }
      SHAPES.tuft = { g }; }
    { const g = new G(); g.lump([0, .2, 0], .24, NUT, 1, 0); g.lump([.34, .2, .12], .24, NUT, .9, 0); g.lump([.15, .45, .05], .24, NUT, 1.05, 0); SHAPES.coconuts = { g }; }
    { const g = new G(); const fan = (cx, cz, r, a, hex) => { for (let j = 0; j < 4; j++) { const b0 = a - .9 + j * .45, b1 = b0 + .45; g.tri([cx, .03, cz], [cx + Math.cos(b0) * r, .06 + .03 * (j % 2), cz + Math.sin(b0) * r], [cx + Math.cos(b1) * r, .06, cz + Math.sin(b1) * r], hex, 1); } };
      fan(0, 0, .22, 0, 0xf4b8a8); fan(.3, .15, .14, 2, 0xf8d8c8); g.lump([-.25, .08, .1], .1, 0xf0dcc8, 1, 0, 0, .8); SHAPES.shells = { g }; }
    { const g = new G(); g.tube([[-1.2, .18, 0], [0, .22, .1], [1.3, .16, -.1]].map(p => p), .22, .16, 0xc8b090, 0xb09a7a, 0, 0, 5); g.tube([[.2, .22, .1], [.9, .4, .7]], .1, .06, 0xc8b090, 0xb09a7a, 0, 0, 4); SHAPES.driftwood = { g }; }
    // a loose coat of leaves for the round bushes, so they read as leaves and not as painted balls (drawn over the real bush model)
    { const g = new G(), n = 74; for (let j = 0; j < n; j++) { const y = 1 - (j + .5) / n * 1.25, a = j * 2.39996, r = Math.sqrt(Math.max(0, 1 - y * y)); if (h1(j, 31) < .12) continue; const o = [Math.cos(a) * r, y, Math.sin(a) * r], c = [o[0] * .94, o[1] * .94, o[2] * .94], t = [-Math.sin(a), 0, Math.cos(a)], u = [o[1] * t[2] - o[2] * t[1], o[2] * t[0] - o[0] * t[2], o[0] * t[1] - o[1] * t[0]], q = h1(j, 3) * 6.28, ca = Math.cos(q), sa = Math.sin(q), d = [0, 1, 2].map(i => t[i] * ca + u[i] * sa), e = [0, 1, 2].map(i => u[i] * ca - t[i] * sa), L = .3 + .14 * h1(j, 8), w = .13, k = .72 + .34 * (o[1] * .5 + .5) + .14 * h1(j, 9), hex = h1(j, 12) > .7 ? 0xa9c455 : h1(j, 13) > .5 ? 0x6f9c3e : 0x86b048;
        const p0 = c, p1 = [0, 1, 2].map(i => c[i] + d[i] * L * .5 + e[i] * w + o[i] * .13), p2 = [0, 1, 2].map(i => c[i] + d[i] * L + o[i] * .16), p3 = [0, 1, 2].map(i => c[i] + d[i] * L * .5 - e[i] * w + o[i] * .13), m = [0, 1, 2].map(i => c[i] + d[i] * L * .5 + o[i] * .06);
        g.tri(p0, p1, m, hex, k, .25, .4, .35); g.tri(p1, p2, m, hex, k * 1.08, .4, .5, .35); g.tri(p2, p3, m, hex, k * .92, .5, .4, .35); g.tri(p3, p0, m, hex, k * .84, .4, .25, .35); }
      SHAPES.leafcoat = { g }; }
    for (const k in SHAPES) { SHAPES[k].geo = SHAPES[k].g.geo(); SHAPES[k].tris = SHAPES[k].g.P.length / 9; delete SHAPES[k].g; }
    return SHAPES;
  }

  /* ---------------- where things grow ---------------- */
  // distance (in squares) from every square to the nearest square where test(i) is true
  function distTo(L, test) {
    const { W, D } = L, d = new Float32Array(W * D).fill(1e9), q = [];
    for (let i = 0; i < W * D; i++) if (test(i)) { d[i] = 0; q.push(i); }
    for (let h = 0; h < q.length; h++) { const i = q[h], x = i % W, z = (i - x) / W;
      for (const [dx, dz] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { const nx = x + dx, nz = z + dz; if (nx < 0 || nz < 0 || nx >= W || nz >= D) continue; const n = nz * W + nx; if (d[n] > d[i] + 1) { d[n] = d[i] + 1; q.push(n); } } }
    return d;
  }
  /* rules: [{ shape, every: metres between tries, p: chance (or p(f) from the square's facts), size: [min, max], lean: 'water' }]
     The facts about a square f: { k (kind), h (height), water (m to water), path (m to the sandy path), cliff (m to the foot of a face
     2 m+ higher), edge (m to a drop of 2 m+), rim: true on canyon rock tops }. Nothing grows on water, paths, decks, buildings,
     slopes, or within `keep` metres of the route. */
  function scatter(L, rules, { route = [], keep = 2.5, clear = [] } = {}) { if (L.clear) clear = [...clear, ...L.clear];   // L.clear: the same, asked for by the drawing patches (shared/draw.js); clear: [[x, z, r], ...] spots plants keep away from (placed things)
    const { W, D, G: GH, KD, WET, WALK, DECK } = L, K = LAND.KIND, I = (x, z) => z * W + x, BLOCK = LAND.BLOCK;
    const water = distTo(L, i => WET[i] && !DECK[i]), path = distTo(L, i => KD[i] === K.sand && !WET[i]);
    const cliff = distTo(L, i => { const x = i % W, z = (i - x) / W; for (const [dx, dz] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { const nx = x + dx, nz = z + dz; if (nx >= 0 && nz >= 0 && nx < W && nz < D && GH[I(nx, nz)] > GH[i] + 2 && !WET[I(nx, nz)]) return !WET[i]; } return false; });
    const edge = distTo(L, i => { const x = i % W, z = (i - x) / W; for (const [dx, dz] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { const nx = x + dx, nz = z + dz; if (nx >= 0 && nz >= 0 && nx < W && nz < D && GH[I(nx, nz)] < GH[i] - 2) return !WET[i]; } return false; });
    const nearRoute = (x, z) => { for (let j = 0; j < route.length - 1; j++) { const a = route[j], b = route[j + 1]; if (typeof a === 'string' || typeof b === 'string') continue; if (LAND.segT(x, z, a, b)[1] < keep) return true; } return false; };
    // room to stand: the squares round it are not a deck, a building, or higher ground (water or a drop beside it is fine: palms love a riverbank)
    const flat = (x, z, r) => { const h = GH[I(x, z)]; for (let dz = -r; dz <= r; dz++) for (let dx = -r; dx <= r; dx++) { const nx = x + dx, nz = z + dz; if (nx < 0 || nz < 0 || nx >= W || nz >= D) return false; const j = I(nx, nz); if (DECK[j] || WALK[j] >= BLOCK || (!WET[j] && GH[j] > h + .05)) return false; } return true; };
    const spots = [];
    rules.forEach((r, ri) => {
      for (let gz = 0; gz < D; gz += r.every) for (let gx = 0; gx < W; gx += r.every) {
        const x = gx + h1(gx * 1.3 + ri, gz) * r.every, z = gz + h1(gz * 1.7 + ri, gx + 5) * r.every, ix = Math.floor(x), iz = Math.floor(z);
        if (ix < 1 || iz < 1 || ix >= W - 1 || iz >= D - 1) continue;
        const i = I(ix, iz), k = KD[i];
        if (WET[i] || DECK[i] || WALK[i] >= BLOCK || (k === K.sand && !r.onSand) || L.SKIP[i]) continue;
        const f = { k, h: GH[i], water: water[i], path: path[i], cliff: cliff[i], edge: edge[i], rim: k === K.rock };
        const p = typeof r.p === 'function' ? r.p(f) : r.p;
        if (!(p > 0) || h1(x * 3.1 + ri * 7, z * 2.3) > p) continue;
        if (!flat(ix, iz, r.solid ? 1 : 0) || (r.solid && path[i] < 2) || nearRoute(x, z) || clear.some(([cx, cz, cr, big]) => (!big || r.solid) && Math.hypot(x - cx, z - cz) < cr + (r.solid ? 2 : 0))) continue;
        const s = r.size[0] + (r.size[1] - r.size[0]) * h1(x, z * 1.9 + ri);
        let rot = h1(z, x + ri) * Math.PI * 2;
        if (r.lean === 'water' && water[i] < 14) { let bx = 0, bz = 0, best = 1e9; for (let dz = -14; dz <= 14; dz += 2) for (let dx = -14; dx <= 14; dx += 2) { const nx = ix + dx, nz = iz + dz; if (nx < 0 || nz < 0 || nx >= W || nz >= D || !WET[I(nx, nz)]) continue; const dd = dx * dx + dz * dz; if (dd < best) { best = dd; bx = dx; bz = dz; } } if (best < 1e9) rot = -Math.atan2(bz, bx); }
        spots.push({ shape: r.shape, x, y: LAND.surf(L, x, z), z, rot, s, solid: r.solid, tint: r.tint });
      }
    });
    return spots;
  }

  /* ---------------- drawing them: merged per area (one draw each), real models instanced ---------------- */
  const AREA = 96, MODEL_AREA = 144;   // real models are merged over bigger areas: each area is a few draws (one per material)
  function build(L, spots, { area = AREA } = {}) {
    make(); useReal();
    const groups = new Map(), solids = [], counts = {}; let tris = 0;
    const m4 = new THREE.Matrix4(), q4 = new THREE.Quaternion(), e = new THREE.Euler(), v = new V(), sc = new V();
    // every round bush gets its coat of leaves, fitted to the bush's own size
    const COAT = { bush: REAL.bush && REAL.bush.geo, 'model:makeFloraFlowerBush': 1, 'model:makeHibiscusBush': 1 };
    spots = spots.concat(spots.filter(sp => COAT[sp.shape]).map(sp => { let g = COAT[sp.shape]; if (g === 1) g = modelPattern(sp.shape.slice(6)).parts[0].geo; g.boundingBox || g.computeBoundingBox(); const b = g.boundingBox, R = [(b.max.x - b.min.x) / 2, (b.max.y - b.min.y) / 2, (b.max.z - b.min.z) / 2];
      return { shape: 'leafcoat', x: sp.x, y: sp.y + (b.max.y - R[1] * .98) * sp.s, z: sp.z, rot: sp.rot, s: sp.s, sx: R[0] * .97, sy: R[1] * .97, sz: R[2] * .97 }; }));
    for (const sp of spots) {
      counts[sp.shape] = (counts[sp.shape] || 0) + 1;
      if (sp.solid) solids.push([sp.x, sp.z, sp.solid * sp.s]);
      if (sp.shape.startsWith('model:')) { const key = 'model:|' + (sp.tint || '') + '|' + Math.floor(sp.x / MODEL_AREA) + ',' + Math.floor(sp.z / MODEL_AREA); (groups.get(key) || groups.set(key, []).get(key)).push(sp); continue; }
      if (REAL[sp.shape]) { (groups.get('real:' + sp.shape) || groups.set('real:' + sp.shape, []).get('real:' + sp.shape)).push(sp); continue; }
      const key = Math.floor(sp.x / MODEL_AREA) + ',' + Math.floor(sp.z / MODEL_AREA); (groups.get(key) || groups.set(key, []).get(key)).push(sp);
    }
    const meshes = [], m = LAND.mat({ sway: true, side: THREE.DoubleSide, grain: 4, amt: .12 });
    for (const [key, list] of groups) {
      if (key.startsWith('model:')) { const r = mergeModels(list); if (list[0].tint) for (const q of r.meshes) q.material = tinted(q.material, list[0].tint); meshes.push(...r.meshes); tris += r.tris; continue; }
      if (key.startsWith('real:')) {
        const R = REAL[key.slice(5)], inst = new THREE.InstancedMesh(R.geo, R.mat, list.length);
        list.forEach((sp, j) => { inst.setMatrixAt(j, m4.compose(v.set(sp.x, sp.y, sp.z), q4.setFromEuler(e.set(0, sp.rot, 0)), sc.setScalar(sp.s))); });
        inst.computeBoundingSphere(); meshes.push(inst); tris += R.tris * list.length; continue;
      }
      let n = 0; for (const sp of list) n += SHAPES[sp.shape].geo.attributes.position.count;
      const P = new Float32Array(n * 3), C = new Float32Array(n * 3), S = new Float32Array(n); let o = 0;
      for (const sp of list) {
        const gsh = SHAPES[sp.shape].geo, p = gsh.attributes.position, c = gsh.attributes.color, s = gsh.attributes.sway, cr = Math.cos(sp.rot), sr = Math.sin(sp.rot), tint = .9 + .2 * h1(sp.x, sp.z);
        for (let j = 0; j < p.count; j++, o++) {
          const x = p.getX(j) * sp.s * (sp.sx || 1), y = p.getY(j) * sp.s * (sp.sy || 1), z = p.getZ(j) * sp.s * (sp.sz || 1);
          P[o * 3] = sp.x + x * cr - z * sr; P[o * 3 + 1] = sp.y + y; P[o * 3 + 2] = sp.z + x * sr + z * cr;
          C[o * 3] = c.getX(j) * tint; C[o * 3 + 1] = c.getY(j) * tint; C[o * 3 + 2] = c.getZ(j) * tint; S[o] = s.getX(j) * Math.min(1.5, sp.s);
        }
        tris += SHAPES[sp.shape].tris;
      }
      const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(P, 3)); g.setAttribute('color', new THREE.BufferAttribute(C, 3)); g.setAttribute('sway', new THREE.BufferAttribute(S, 1)); g.computeBoundingSphere();
      meshes.push(new THREE.Mesh(g, m));
    }
    return { meshes, solids, tris, counts };
  }
  /* ---------------- real models planted in bulk: shape 'model:makeCoconutPalm' ----------------
     Any model in src/ (the Palms group, the Flora trees, …). One is made as a pattern; every planting in a 96 m area
     is then merged into one mesh per material (so an area of palms is 2 draws: palms and coconuts), keeping the
     model's own baked material and its sway. Two things are added to that material, without touching src/:
       - each planting keeps its own sway timing (its shader timed the sway from the model's position; merged, it reads
         the planting's root from a per-corner attribute instead), and
       - the see-through tube between the camera and Pip, like the land, so a palm never hides him.
     PLANTS.update(t) runs the pattern's own anim each frame, which drives the sway. Moving parts (dropping coconuts)
     stay still once merged. */
  const MODEL = {}, CANON = {};
  function modelPattern(name) {
    if (MODEL[name]) return MODEL[name];
    if (typeof MODELS === 'undefined' || !MODELS[name]) throw new Error('plants: no model ' + name + ' (a rule asked for model:' + name + ')');
    const root = MODELS[name](); root.updateMatrixWorld(true);
    const parts = []; let tris = 0;
    root.traverseVisible(o => { if (!o.isMesh || Array.isArray(o.material)) return;
      const g = o.geometry.index ? o.geometry.toNonIndexed() : o.geometry.clone(); g.applyMatrix4(o.matrixWorld);
      const u = o.material.userData.u || {}, c = canon(o.material);
      parts.push({ geo: g, mat: c, sway: u.uSway ? u.uSway.value : 1, swayF: u.uSwayF ? u.uSwayF.value : 1 });
      tris += g.attributes.position.count / 3; });
    return (MODEL[name] = { root, parts, tris });
  }
  // one shared material for every model drawn the same way (same texture, same shader, same light): the Palms group's
  // palms, ferns, bananas, grass and flowers all become one. Each model's sway strength and speed are carried per corner.
  function canon(mat) {
    const u = mat.userData.u, uv = k => { const x = u && u[k] && u[k].value; return x && x.getHexString ? x.getHexString() : x; };
    const key = [mat.type, mat.customProgramCacheKey.call(mat), mat.map ? mat.map.uuid : '', mat.side, mat.transparent, uv('uLit'), uv('uTint'), uv('uGlow')].join('|');
    if (CANON[key]) return CANON[key];
    const c = new mat.constructor(); c.copy(mat);
    const cu = {}; if (u) for (const k in u) cu[k] = { value: u[k].value && u[k].value.clone ? u[k].value.clone() : u[k].value };
    if (cu.uSway) cu.uSway.value = 1; if (cu.uFade) cu.uFade.value = 1; c.userData = { u: cu };
    const ob = mat.onBeforeCompile;
    c.onBeforeCompile = (sh, r) => {
      ob.call(mat, sh, r); Object.assign(sh.uniforms, cu, ROOM.CUT);   // this material's own uniforms, not the pattern's
      sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nattribute vec3 aRoot; attribute float aSwayF; varying vec3 vCutP;')
        .replace(/modelMatrix \* vec4\(\s*0\.0*\s*,\s*0\.0*\s*,\s*0\.0*\s*,\s*1\.0*\s*\)/g, 'vec4(aRoot, 1.)')   // each planting sways in its own time
        .replace(/uTime \* uSwayF/g, 'uTime * aSwayF')
        .replace('#include <project_vertex>', '#include <project_vertex>\nvCutP = (modelMatrix * vec4(transformed, 1.)).xyz;');
      sh.fragmentShader = sh.fragmentShader.replace('#include <common>', `#include <common>
varying vec3 vCutP; uniform vec3 uCamP, uPipP, uFoeP; uniform float uFoeOn, uCutR;
float cutBay(vec2 p){ ivec2 q = ivec2(mod(p, 4.0)); int i = q.x + q.y * 4;
  float m[16] = float[16](0.,8.,2.,10.,12.,4.,14.,6.,3.,11.,1.,9.,15.,7.,13.,5.); return (m[i] + .5) / 16.; }
float cutTube(vec3 p, vec3 a, vec3 b){ vec3 ab = b - a; float t = clamp(dot(p - a, ab) / dot(ab, ab), 0., 1.), r = mix(.75, uCutR, t); return max(p.y < b.y - .95 ? 0. : (1. - smoothstep(r * .68, r, length(p - a - ab * t))) * (1. - smoothstep(.93, .975, t)), 1. - smoothstep(1.4, 2.8, length(p - a))); }`)
        .replace('#include <clipping_planes_fragment>', `#include <clipping_planes_fragment>
{ float f = cutTube(vCutP, uCamP, uPipP); if (uFoeOn > .5) f = max(f, cutTube(vCutP, uCamP, uFoeP)); if (f > 0. && cutBay(gl_FragCoord.xy) > 1. - f) discard; }`);
    };
    const ck = mat.customProgramCacheKey.call(mat); c.customProgramCacheKey = () => ck + '|planted';
    return (CANON[key] = c);
  }
  // the same model in another season's colours (Amberfall's oaks): its material again, multiplied by a colour
  const TINTED = new Map();
  function tinted(mat, t) { const k = mat.uuid + t; if (TINTED.has(k)) return TINTED.get(k); const c = new mat.constructor(); c.copy(mat); c.color.setRGB(...t); c.userData = mat.userData; c.onBeforeCompile = mat.onBeforeCompile; c.customProgramCacheKey = mat.customProgramCacheKey; TINTED.set(k, c); return c; }
  // all the model plantings of one area, one mesh per shared material
  function mergeModels(list) {
    const byMat = new Map(), meshes = []; let tris = 0;
    for (const sp of list) { const M = modelPattern(sp.shape.slice(6)); tris += M.tris; for (const part of M.parts) (byMat.get(part.mat) || byMat.set(part.mat, []).get(part.mat)).push([part, sp]); }
    const m4 = new THREE.Matrix4(), nm = new THREE.Matrix3(), q = new THREE.Quaternion(), e = new THREE.Euler(), v = new V(), sc = new V(), tv = new V();
    for (const [mat, items] of byMat) {
      const size = {}; let n = 0;
      for (const [part] of items) { n += part.geo.attributes.position.count; for (const a in part.geo.attributes) size[a] = part.geo.attributes[a].itemSize; }
      const arr = {}; for (const a in size) arr[a] = new Float32Array(n * size[a]);
      const root = new Float32Array(n * 3), swf = new Float32Array(n); let o = 0;
      for (const [part, sp] of items) {
        const g = part.geo, c = g.attributes.position.count;
        m4.compose(v.set(sp.x, sp.y, sp.z), q.setFromEuler(e.set(0, sp.rot, 0)), sc.setScalar(sp.s)); nm.getNormalMatrix(m4);
        for (const a in size) { const src = g.attributes[a], is = size[a], dst = arr[a]; if (!src) continue;
          for (let j = 0; j < c; j++) {
            if (a === 'position' || a === 'normal') { tv.fromBufferAttribute(src, j); if (a === 'position') tv.applyMatrix4(m4); else tv.applyMatrix3(nm).normalize(); dst.set([tv.x, tv.y, tv.z], (o + j) * 3); }
            else if (a === 'sway') dst[o + j] = src.getX(j) * part.sway * Math.min(1.5, sp.s);   // the model's sway strength, carried per corner
            else for (let k = 0; k < is; k++) dst[(o + j) * is + k] = src.array[j * is + k];
          } }
        for (let j = 0; j < c; j++) { root.set([sp.x, sp.y, sp.z], (o + j) * 3); swf[o + j] = part.swayF; }
        o += c;
      }
      const out = new THREE.BufferGeometry(); for (const a in size) out.setAttribute(a, new THREE.BufferAttribute(arr[a], size[a]));
      out.setAttribute('aRoot', new THREE.BufferAttribute(root, 3)); out.setAttribute('aSwayF', new THREE.BufferAttribute(swf, 1)); out.computeBoundingSphere();
      meshes.push(new THREE.Mesh(out, mat));
    }
    return { meshes, tris };
  }
  // the real models from src/, drawn instanced with their own baked materials (filled in on first use)
  const REAL = {};
  function useReal() {
    if (REAL.boulder || typeof MODELS === 'undefined' || !MODELS.makeFloraMossyBoulder) return;
    const mat = MODELS.makeFloraMat();
    for (const [k, mk] of [['boulder', MODELS.makeFloraMossyBoulder], ['rock', MODELS.makeFloraSmallRock], ['bush', MODELS.makeFloraFlowerBush]]) {
      const r = mk({ mat }), mesh = r.userData.mesh; REAL[k] = { geo: mesh.geometry, mat, tris: r.userData.tris };
    }
    REAL.mat = mat;
  }
  function update(t) { LAND.TIME.value = t; if (REAL.mat) REAL.mat.userData.u.uTime.value = t;
    for (const k in CANON) { const u = CANON[k].userData.u; if (u.uTime) u.uTime.value = t; } }
  return { SHAPES, make, scatter, build, useReal, update, distTo, mergeModels, modelPattern };
})();
