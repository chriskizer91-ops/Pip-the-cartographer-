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
    { const g = new G(); for (let j = 0; j < 6; j++) { const a = j / 6 * Math.PI * 2 + h1(j, 5) * .6, r = .12, h = .55 + .35 * h1(j, 6), lean = .25;
        const b0 = [Math.cos(a) * r - Math.sin(a) * .06, 0, Math.sin(a) * r + Math.cos(a) * .06], b1 = [Math.cos(a) * r + Math.sin(a) * .06, 0, Math.sin(a) * r - Math.cos(a) * .06];
        g.tri(b0, b1, [Math.cos(a) * (r + lean), h, Math.sin(a) * (r + lean)], j % 2 ? 0xa8c83c : 0x86b030, 1, 0, 0, 1); }
      SHAPES.tuft = { g }; }
    { const g = new G(); g.lump([0, .2, 0], .24, NUT, 1, 0); g.lump([.34, .2, .12], .24, NUT, .9, 0); g.lump([.15, .45, .05], .24, NUT, 1.05, 0); SHAPES.coconuts = { g }; }
    { const g = new G(); const fan = (cx, cz, r, a, hex) => { for (let j = 0; j < 4; j++) { const b0 = a - .9 + j * .45, b1 = b0 + .45; g.tri([cx, .03, cz], [cx + Math.cos(b0) * r, .06 + .03 * (j % 2), cz + Math.sin(b0) * r], [cx + Math.cos(b1) * r, .06, cz + Math.sin(b1) * r], hex, 1); } };
      fan(0, 0, .22, 0, 0xf4b8a8); fan(.3, .15, .14, 2, 0xf8d8c8); g.lump([-.25, .08, .1], .1, 0xf0dcc8, 1, 0, 0, .8); SHAPES.shells = { g }; }
    { const g = new G(); g.tube([[-1.2, .18, 0], [0, .22, .1], [1.3, .16, -.1]].map(p => p), .22, .16, 0xc8b090, 0xb09a7a, 0, 0, 5); g.tube([[.2, .22, .1], [.9, .4, .7]], .1, .06, 0xc8b090, 0xb09a7a, 0, 0, 4); SHAPES.driftwood = { g }; }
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
  function scatter(L, rules, { route = [], keep = 2.5 } = {}) {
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
        if (!flat(ix, iz, r.solid ? 1 : 0) || (r.solid && path[i] < 2) || nearRoute(x, z)) continue;
        const s = r.size[0] + (r.size[1] - r.size[0]) * h1(x, z * 1.9 + ri);
        let rot = h1(z, x + ri) * Math.PI * 2;
        if (r.lean === 'water' && water[i] < 14) { let bx = 0, bz = 0, best = 1e9; for (let dz = -14; dz <= 14; dz += 2) for (let dx = -14; dx <= 14; dx += 2) { const nx = ix + dx, nz = iz + dz; if (nx < 0 || nz < 0 || nx >= W || nz >= D || !WET[I(nx, nz)]) continue; const dd = dx * dx + dz * dz; if (dd < best) { best = dd; bx = dx; bz = dz; } } if (best < 1e9) rot = -Math.atan2(bz, bx); }
        spots.push({ shape: r.shape, x, y: GH[i], z, rot, s, solid: r.solid });
      }
    });
    return spots;
  }

  /* ---------------- drawing them: merged per area (one draw each), real models instanced ---------------- */
  const AREA = 96;
  function build(L, spots, { area = AREA } = {}) {
    make(); useReal();
    const groups = new Map(), solids = [], counts = {}; let tris = 0;
    const m4 = new THREE.Matrix4(), q4 = new THREE.Quaternion(), e = new THREE.Euler(), v = new V(), sc = new V();
    for (const sp of spots) {
      counts[sp.shape] = (counts[sp.shape] || 0) + 1;
      if (sp.solid) solids.push([sp.x, sp.z, sp.solid * sp.s]);
      if (REAL[sp.shape]) { (groups.get('real:' + sp.shape) || groups.set('real:' + sp.shape, []).get('real:' + sp.shape)).push(sp); continue; }
      const key = Math.floor(sp.x / area) + ',' + Math.floor(sp.z / area); (groups.get(key) || groups.set(key, []).get(key)).push(sp);
    }
    const meshes = [], m = LAND.mat({ sway: true, side: THREE.DoubleSide, grain: 4, amt: .12 });
    for (const [key, list] of groups) {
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
          const x = p.getX(j) * sp.s, y = p.getY(j) * sp.s, z = p.getZ(j) * sp.s;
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
  function update(t) { LAND.TIME.value = t; if (REAL.mat) REAL.mat.userData.u.uTime.value = t; }
  return { SHAPES, make, scatter, build, useReal, update, distTo };
})();
