/* ======================= levels/meadow-kit.js =======================
   The grey-box pieces of Windmill Rise (Level 2), kept by the second level builder (branch levels-2):
   the windmill and its sails, Pip's map cottage, plank bridges, the drawbridge leaves, scarecrows, the well,
   the sheep pen, the bounce mushroom, trees, markers for characters and chests, a washing line, a sign.
   Plain blocks at the right size until the model builder's models arrive. Like COVEKIT, each draws into
   plain arrays with LAND.quadTo / LAND.boxTo so a level merges them into one mesh. */
const MEADOWKIT = (() => {
  const { geo, mat, TILE } = LAND;
  const STONE = 0xb3ab9c, STONE_D = 0x8f887b, WOOD = 0x8a5a2e, WOOD_L = 0xb07a44, PLASTER = 0xeee2c6, ROOF = 0xc2503a, THATCH = 0xc9a45a;
  const LEAF = 0x3f8a36, LEAF_L = 0x5ea83e, LEAF_D = 0x2f6e2c, BARK_W = 0xe8e2d4, RED = 0xd8443a, CLOTH = [0xf4f0e6, 0x7fb7e0, 0xe8b04a];
  /* detail: the grey-box colours become Christopher's tiles (wood: the tan dirt tile darkened, since the plank
     tile is orange-red and a tint can only darken; the lake's stonework stays plain grey). Each colour family maps to [tile, metres per tile,
     tint]; anything not listed stays plain colour. Used by this kit and wetland-kit.js. */
  const TEX = new Map([
    [WOOD, [TILE.dirt, 2, 0x7c7672]], [WOOD_L, [TILE.dirt, 2, 0xa49e98]], [0xa06c3a, [TILE.dirt, 2, 0x948e88]], [0x9a6a3a, [TILE.dirt, 2, 0x8a8480]], [0xa87a46, [TILE.dirt, 2, 0x9c9690]],
    [STONE, [TILE.cobble, 2.5, 0xf4f0e8]], [STONE_D, [TILE.cobble, 2.5, 0xc8c2b8]],
    [0xa9a295, [TILE.block, 2, 0xd8d2c8]], [0x8a8070, [TILE.block, 3, 0x9a9080]], [0xa8a090, [TILE.block, 2, 0xd0c8b8]],
    [PLASTER, [TILE.plaster, 4, 0xffffff]], [ROOF, [TILE.roof, 3, 0xffffff]], [0x6a7a8c, [TILE.roof, 3, 0x8898b8]], [THATCH, [TILE.sand, 2, 0xe8c070]]
  ]);
  const T = P => P.T || (P.T = []);
  function quadTo(P, C, a, b, c, d, hex, k = 1) { const t = TEX.get(hex); LAND.quadT(P, C, T(P), a, b, c, d, t ? t[2] : hex, k, t && [t[0], t[1]]); }
  function boxTo(P, C, x0, y0, z0, x1, y1, z1, hex) { const t = TEX.get(hex); LAND.boxT(P, C, T(P), x0, y0, z0, x1, y1, z1, t ? t[2] : hex, t && [t[0], t[1]]); }
  const mesh = (P, C, o = {}) => new THREE.Mesh(geo(P, C, P.T), mat({ grain: 3, tex: !!P.T, ...o }));
  // a pyramid roof: a square base at y0 (half-size s round cx, cz) up to an apex at y1
  function pyramid(P, C, cx, cz, s, y0, y1, hex) {
    const a = [cx - s, y0, cz - s], b = [cx + s, y0, cz - s], c = [cx + s, y0, cz + s], d = [cx - s, y0, cz + s], t = [cx, y1, cz];
    quadTo(P, C, d, c, t, t, hex, 1); quadTo(P, C, c, b, t, t, hex, .9); quadTo(P, C, b, a, t, t, hex, .8); quadTo(P, C, a, d, t, t, hex, .86);
  }
  /* the windmill's stone base and its gallery (the floor Pip stands on and the sail ride brings him to). The real
     windmill (the real model, 4 times its prop size) stands on the base, its body inside the gallery.
     M: { x, z, y (the yard), r (half-width of base and gallery), base (height of the base), deck (height of the gallery) } */
  function windmill(P, C, M) {
    const { x, z, y, r, base, deck } = M;
    boxTo(P, C, x - r, y, z - r, x + r, y + base, z + r, STONE_D);
    boxTo(P, C, x - r, y + deck - .4, z - r, x + r, y + deck, z + r, WOOD_L);
    for (const [x0, z0, x1, z1] of [[x - r, z - r, x + r, z - r + .2], [x - r, z + r - .2, x - 1.2, z + r], [x + 1.2, z + r - .2, x + r, z + r], [x - r, z - r, x - r + .2, z + r], [x + r - .2, z - r, x + r, z + r]])
      boxTo(P, C, x0, y + deck + .9, z0, x1, y + deck + 1.05, z1, WOOD);                     // rails, with a gap where the sail ride lands
    for (const sx of [-1, 1]) for (const sz of [-1, 1]) { boxTo(P, C, x + sx * (r - .6) - .2, y + base, z + sz * (r - .6) - .2, x + sx * (r - .6) + .2, y + deck - .4, z + sz * (r - .6) + .2, WOOD);   // posts
      for (const h of [0, 1]) boxTo(P, C, x + sx * (r - .6) - .2, y + deck + h * .9, z + sz * (r - .6) - .2, x + sx * (r - .6) + .2, y + deck + .9, z + sz * (r - .6) + .2, WOOD); }
    boxTo(P, C, x - 1.2, y, z + r, x + 1.2, y + 3.5, z + r + .15, WOOD);                    // the door into the base
  }
  /* the sails: their own mesh, turning about the hub. Four arms of length r; the tips sweep down to the yard. */
  function sails(hub, r = 13.5) {
    const P = [], C = [];
    boxTo(P, C, -.9, -.9, -.4, .9, .9, .6, WOOD);
    for (let k = 0; k < 4; k++) {
      const A = [], B = [];
      boxTo(A, B, -.18, 1, -.1, .18, r, .1, WOOD);                                          // the arm
      for (let j = 0; j < 5; j++) boxTo(A, B, .2, 2 + j * 2.25, -.05, 2.4, 3.9 + j * 2.25, .05, j % 2 ? CLOTH[0] : 0xe6ddc8);   // the sail cloth, in panels
      boxTo(A, B, -.2, r - .5, -.4, 2.6, r, .4, WOOD_L);                                     // the board at the tip Pip stands on
      const c = Math.cos(k * Math.PI / 2), s = Math.sin(k * Math.PI / 2);
      for (let i = 0; i < A.length; i += 3) { const px = A[i], py = A[i + 1]; P.push(px * c - py * s, px * s + py * c, A[i + 2]); }
      C.push(...B); T(P).push(...T(A));
    }
    const m = mesh(P, C); m.position.set(hub.x, hub.y, hub.z); return m;
  }
  /* Pip's map cottage (7 m round in the art; a 7 m box here), thatched pyramid roof, chimney, door, window */
  function cottage(P, C, x, y, z) {
    boxTo(P, C, x - 3.5, y, z - 3.5, x + 3.5, y + 3.6, z + 3.5, PLASTER);
    pyramid(P, C, x, z, 4.3, y + 3.4, y + 8, THATCH);
    boxTo(P, C, x + 1.4, y + 5, z - 2.2, x + 2.4, y + 8.6, z - 1.2, STONE);
    boxTo(P, C, x - .9, y, z + 3.5, x + .9, y + 2.6, z + 3.65, WOOD);
    boxTo(P, C, x + 1.4, y + 1.2, z + 3.5, x + 2.8, y + 2.4, z + 3.6, 0xffd88a);              // the window, lit
  }
  /* a plank bridge over the creek: deck from (x0, z0) to (x1, z1) at top(x, z), rails along the long sides */
  function plankBridge(P, C, B, topAt) {
    const along = B.x1 - B.x0 > B.z1 - B.z0, n = Math.ceil(along ? B.x1 - B.x0 : B.z1 - B.z0);
    for (let j = 0; j < n; j++) {
      const a = j, b = Math.min(j + 1, n), xa = along ? B.x0 + a : B.x0, xb = along ? B.x0 + b : B.x1, za = along ? B.z0 : B.z0 + a, zb = along ? B.z1 : B.z0 + b;
      const t = topAt((xa + xb) / 2, (za + zb) / 2); boxTo(P, C, xa, t - .35, za, xb, t, zb, j % 2 ? WOOD_L : 0xa06c3a);
    }
    for (const s of [0, 1]) {
      const [rx0, rz0, rx1, rz1] = along ? [B.x0, s ? B.z1 - .15 : B.z0, B.x1, s ? B.z1 : B.z0 + .15] : [s ? B.x1 - .15 : B.x0, B.z0, s ? B.x1 : B.x0 + .15, B.z1];
      const t = topAt((B.x0 + B.x1) / 2, (B.z0 + B.z1) / 2);
      boxTo(P, C, rx0, t + .8, rz0, rx1, t + .95, rz1, WOOD);
      for (const [px, pz] of along ? [[B.x0, rz0], [B.x1 - .15, rz0]] : [[rx0, B.z0], [rx0, B.z1 - .15]]) boxTo(P, C, px, topAt(px, pz) - .3, pz, px + .15, topAt(px, pz) + .95, pz + .15, WOOD);
    }
  }
  /* the high plank bridge between two land heights: a level deck on trestles (G gives the ground under the posts) */
  function highBridge(P, C, B, gAt) {
    boxTo(P, C, B.x0, B.top - .4, B.z0, B.x1, B.top, B.z1, WOOD_L);
    for (let x = B.x0 + 5; x < B.x1 - 3; x += 7) boxTo(P, C, x - .35, gAt(x, (B.z0 + B.z1) / 2) - .3, B.z0 + .3, x + .35, B.top - .4, B.z1 - .3, WOOD);
    for (const z of [B.z0 - .15, B.z1]) boxTo(P, C, B.x0, B.top + .9, z, B.x1, B.top + 1.05, z + .15, WOOD);
  }
  /* one leaf of the drawbridge, raised: stands upright on its hinge at (x0..x1, z) from y up h metres; posts either side */
  function drawLeaf(P, C, x0, x1, z, y, h, face) {
    boxTo(P, C, x0, y, z - .3, x1, y + h, z + .3, WOOD_L);
    for (let k = 1; k < 4; k++) boxTo(P, C, x0, y + k * h / 4 - .15, z - .4 * face, x1, y + k * h / 4 + .15, z - .32 * face, WOOD);
    for (const x of [x0 - .9, x1 + .1]) boxTo(P, C, x, y, z - .4, x + .8, y + h + 1.5, z + .4, STONE_D);
    boxTo(P, C, x0 - .9, y + h + 1.1, z - .4, x1 + .9, y + h + 1.7, z + .4, STONE_D);
  }
  // a scarecrow: post, cross arm turned to point at angle a (radians, 0 = east), a straw head and hat
  function scarecrow(P, C, x, y, z, a) {
    boxTo(P, C, x - .12, y, z - .12, x + .12, y + 2.6, z + .12, WOOD);
    const ca = Math.cos(a), sa = Math.sin(a);
    for (let k = -3; k <= 6; k++) { const d = k * .25; boxTo(P, C, x + ca * d - .1, y + 1.9, z + sa * d - .1, x + ca * d + .1, y + 2.1, z + sa * d + .1, k > 3 ? 0xe8c060 : 0x6a7fa8); }
    boxTo(P, C, x - .3, y + 2.4, z - .3, x + .3, y + 3, z + .3, 0xe8c060); boxTo(P, C, x - .5, y + 3, z - .5, x + .5, y + 3.1, z + .5, 0x6a4a2a); boxTo(P, C, x - .25, y + 3.1, z - .25, x + .25, y + 3.5, z + .25, 0x6a4a2a);
  }
  function well(P, C, x, y, z) {
    for (const [x0, z0, x1, z1] of [[-1, -1, 1, -.7], [-1, .7, 1, 1], [-1, -.7, -.7, .7], [.7, -.7, 1, .7]]) boxTo(P, C, x + x0, y, z + z0, x + x1, y + 1, z + z1, STONE);
    for (const sx of [-1, .8]) boxTo(P, C, x + sx, y + 1, z - .1, x + sx + .2, y + 2.6, z + .1, WOOD);
    pyramid(P, C, x, z, 1.3, y + 2.5, y + 3.4, ROOF);
  }
  // a low stone wall along a box (blocked squares are set by the level); cracked: drawn darker
  function wall(P, C, x0, y, z0, x1, z1, h = 1.3, cracked = false) { boxTo(P, C, x0, y - .2, z0, x1, y + h, z1, cracked ? 0x8a8070 : STONE); }
  function mushroom(P, C, x, y, z) { boxTo(P, C, x - .4, y, z - .4, x + .4, y + 1, z + .4, 0xf2ead8); boxTo(P, C, x - 1.2, y + 1, z - 1.2, x + 1.2, y + 1.6, z + 1.2, RED); boxTo(P, C, x - .7, y + 1.6, z - .7, x + .7, y + 1.9, z + .7, RED); }
  /* trees, grey-box: kind 'oak' | 'apple' | 'birch' | 'palm' */
  function tree(P, C, kind, x, y, z, s = 1) {
    if (kind === 'palm') { boxTo(P, C, x - .25, y, z - .25, x + .25, y + 6.5 * s, z + .25, 0xa98454); boxTo(P, C, x - 2.4 * s, y + 6.3 * s, z - .5, x + 2.4 * s, y + 6.7 * s, z + .5, LEAF_L); boxTo(P, C, x - .5, y + 6.3 * s, z - 2.4 * s, x + .5, y + 6.7 * s, z + 2.4 * s, LEAF_L); return; }
    if (kind === 'birch') { boxTo(P, C, x - .25, y, z - .25, x + .25, y + 4.6 * s, z + .25, BARK_W); boxTo(P, C, x - 1.4 * s, y + 3 * s, z - 1.4 * s, x + 1.4 * s, y + 6.2 * s, z + 1.4 * s, LEAF_L); return; }
    const r = kind === 'apple' ? 2 * s : 2.6 * s, t = kind === 'apple' ? 2 * s : 2.8 * s;
    boxTo(P, C, x - .4, y, z - .4, x + .4, y + t + .4, z + .4, 0x7a5232);
    boxTo(P, C, x - r, y + t, z - r, x + r, y + t + r * 1.6, z + r, kind === 'apple' ? 0x4f9a3a : LEAF);
    boxTo(P, C, x - r * .6, y + t + r * 1.6, z - r * .6, x + r * .6, y + t + r * 2.1, z + r * .6, kind === 'apple' ? 0x5aa83f : LEAF_D);
    if (kind === 'apple') for (const [dx, dz] of [[r, .4], [-.5, r], [-r, -.6], [.3, -r]]) boxTo(P, C, x + dx - .2, y + t + r * .8, z + dz - .2, x + dx + .2, y + t + r * .8 + .4, z + dz + .2, RED);
  }
  // a character stand-in: a body and a head, in their colours (Aunt Vellum the owl, Bramble the badger)
  function marker(P, C, x, y, z, body, head) { boxTo(P, C, x - .45, y, z - .35, x + .45, y + 1.3, z + .35, body); boxTo(P, C, x - .4, y + 1.3, z - .35, x + .4, y + 1.9, z + .35, head); }
  function chest(P, C, x, y, z) { boxTo(P, C, x - .5, y, z - .35, x + .5, y + .6, z + .35, WOOD_L); boxTo(P, C, x - .52, y + .6, z - .37, x + .52, y + .8, z + .37, 0xe0aa3a); }
  function sign(P, C, x, y, z) { boxTo(P, C, x - .1, y, z - .1, x + .1, y + 1.5, z + .1, WOOD); boxTo(P, C, x - .7, y + 1.1, z - .06, x + .7, y + 1.8, z + .06, WOOD_L); }
  // the washing line by the cottage: two posts, a line, three cloths
  function laundry(P, C, x, y, z0, z1) {
    for (const z of [z0, z1]) boxTo(P, C, x - .1, y, z - .1, x + .1, y + 2.4, z + .1, WOOD);
    boxTo(P, C, x - .03, y + 2.25, z0, x + .03, y + 2.3, z1, 0xe8e2d4);
    for (let k = 0; k < 3; k++) { const z = z0 + (k + .6) * (z1 - z0) / 3.4; boxTo(P, C, x - .04, y + 1.3, z, x + .04, y + 2.25, z + 1.1, CLOTH[k]); }
  }
  // a survey pin: a brass spike on a stone foot (the same size as Conch Cove's)
  function pin(P, C, x, y, z) { boxTo(P, C, x - .45, y, z - .45, x + .45, y + .25, z + .45, 0xa9a295); boxTo(P, C, x - .12, y + .25, z - .12, x + .12, y + 1.6, z + .12, 0xe0aa3a); }

  /* ---------------- plants for meadows and wetlands ----------------
     Added to the shared PLANTS.SHAPES (shared/plants.js grows, merges and sways them; it has the cove's palms).
     Built the same way: faceted triangles with a colour and a sway amount per corner (0 at the root, 1 at a tip).
     (The little builder below copies the one inside shared/plants.js, which isn't exported: see Asks.) */
  const col = new THREE.Color(), h1 = LAND.h1;
  class PG {
    constructor() { this.P = []; this.C = []; this.S = []; }
    tri(a, b, c, hex, k = 1, sa = 0, sb = sa, sc = sb) { col.set(hex).multiplyScalar(k); for (const [p, w] of [[a, sa], [b, sb], [c, sc]]) { this.P.push(p[0], p[1], p[2]); this.C.push(col.r, col.g, col.b); this.S.push(w); } }
    quad(a, b, c, d, hex, k, sa, sb, sc, sd) { this.tri(a, b, c, hex, k, sa, sb, sc); this.tri(a, c, d, hex, k, sa, sc, sd); }
    tube(pts, r0, r1, c0, c1, s0 = 0, s1 = 0, sides = 6) {
      const rings = pts.map((p, i) => { const t = i / (pts.length - 1), r = r0 + (r1 - r0) * t; return Array.from({ length: sides }, (_, j) => { const a = j / sides * Math.PI * 2 + i * .3; return [p[0] + Math.cos(a) * r, p[1], p[2] + Math.sin(a) * r]; }); });
      for (let i = 0; i < pts.length - 1; i++) for (let j = 0; j < sides; j++) { const j2 = (j + 1) % sides, t0 = i / (pts.length - 1), t1 = (i + 1) / (pts.length - 1);
        this.quad(rings[i][j], rings[i][j2], rings[i + 1][j2], rings[i + 1][j], i % 2 ? c1 : c0, .85 + .3 * h1(i, j), s0 + (s1 - s0) * t0, s0 + (s1 - s0) * t0, s0 + (s1 - s0) * t1, s0 + (s1 - s0) * t1); }
    }
    lump(c, r, hex, k = 1, w = 0, squash = 1) {
      const g0 = new THREE.IcosahedronGeometry(r, 0), g = g0.index ? g0.toNonIndexed() : g0, p = g.attributes.position;
      for (let i = 0; i < p.count; i += 3) { const v = [0, 1, 2].map(j => [p.getX(i + j) + c[0], p.getY(i + j) * squash + c[1], p.getZ(i + j) + c[2]]); this.tri(v[0], v[1], v[2], hex, k * (.88 + .24 * h1(i, r)), w, w, w); }
    }
    // a blade: a thin triangle from the ground, leaning out along angle a
    blade(x, z, a, h, lean, w, hex, k = 1) { const ca = Math.cos(a), sa = Math.sin(a); this.tri([x - sa * w, 0, z + ca * w], [x + sa * w, 0, z - ca * w], [x + ca * lean, h, z + sa * lean], hex, k, 0, 0, 1); }
    // a hanging strand (willow): out from `base` along angle a, then falling
    strand(base, a, len, drop, w, c0, c1) {
      const d = [Math.cos(a), Math.sin(a)], sd = [-d[1], d[0]], pts = [];
      for (let i = 0; i <= 4; i++) { const t = i / 4; pts.push([base[0] + d[0] * len * Math.sqrt(t), base[1] + .3 * t - drop * t * t, base[2] + d[1] * len * Math.sqrt(t)]); }
      for (let i = 0; i < 4; i++) { const a0 = pts[i], a1 = pts[i + 1], w0 = w * (1 - .15 * i), w1 = w * (1 - .15 * (i + 1)), s0 = .3 + .7 * i / 4, s1 = .3 + .7 * (i + 1) / 4;
        this.quad([a0[0] - sd[0] * w0, a0[1], a0[2] - sd[1] * w0], [a0[0] + sd[0] * w0, a0[1], a0[2] + sd[1] * w0], [a1[0] + sd[0] * w1, a1[1], a1[2] + sd[1] * w1], [a1[0] - sd[0] * w1, a1[1], a1[2] - sd[1] * w1], i % 2 ? c1 : c0, 1, s0, s0, s1, s1); }
    }
    geo() { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(this.P, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(this.C, 3)); g.setAttribute('sway', new THREE.Float32BufferAttribute(this.S, 1)); return g; }
  }
  function oakShape(scale, crown, fruit) {
    const g = new PG(), s = scale;
    g.tube([[0, 0, 0], [.05 * s, 1.6 * s, 0], [.12 * s, 3.2 * s, 0]], .42 * s, .26 * s, 0x7a5232, 0x664428, 0, .08);
    for (const [x, y, z, r, c] of [[0, 4.5, 0, 2.2, crown[0]], [1.4, 3.9, .5, 1.6, crown[1]], [-1.3, 4, -.6, 1.7, crown[2]], [.3, 3.8, -1.4, 1.5, crown[1]], [-.4, 5.7, .4, 1.4, crown[0]], [-.6, 3.7, 1.3, 1.4, crown[2]]])
      g.lump([x * s, y * s, z * s], r * s, c, 1, .14, .9);
    if (fruit) for (let j = 0; j < 9; j++) { const a = j * 2.4, r = 1.9 * s, y = (3.6 + (j % 3) * .7) * s; g.lump([Math.cos(a) * r, y, Math.sin(a) * r], .17 * s, fruit, 1, .15); }
    return g;
  }
  function shapes() {
    PLANTS.make(); const S = PLANTS.SHAPES;
    if (S.apple) return S;
    const add = (k, g, solid) => { S[k] = { geo: g.geo(), tris: g.P.length / 9, solid }; };
    // an apple tree: a leaning trunk that forks, masses of real leaves, apples hanging among them
    { const g = new PG(), B0 = 0x8a5f3c, B1 = 0x75502f, tops = [[.1, 3.3, .1, 1.25], [1.05, 2.75, .35, .95], [-.95, 2.85, -.25, 1.0], [.2, 2.7, -1.0, .9], [-.25, 2.75, 1.0, .88], [.55, 3.9, -.3, .78]];
      g.tube([[0, -.1, 0], [.06, .5, .02], [.0, 1.1, .05], [.12, 1.75, .02]], .27, .17, B0, B1, 0, .08, 7);
      for (const [x, y, z] of tops.slice(0, 5)) g.tube([[.1, 1.55, .03], [x * .55, (1.55 + y) / 2, z * .55], [x * .9, y - .2, z * .9]], .12, .05, B0, B1, .06, .22, 5);
      tops.forEach(([x, y, z, r], q) => { const ico = new THREE.IcosahedronGeometry(1, 1).toNonIndexed().attributes.position;
        for (let i = 0; i < ico.count; i += 3) { const v = [0, 1, 2].map(j => { const a = ico.getX(i + j), b = ico.getY(i + j), c = ico.getZ(i + j), m = r * (.78 + .34 * h1(Math.round(a * 40) + q * 7, Math.round(b * 40) + Math.round(c * 40) * 3)); return [x + a * m, y + b * m * .84, z + c * m]; }), up = (ico.getY(i) + ico.getY(i + 1) + ico.getY(i + 2)) / 3; g.tri(v[0], v[1], v[2], [0x6d9a3c, 0x5f8c38, 0x7ba846][(i / 3 + q) % 3], .62 + .4 * (up * .5 + .5), .3, .3, .3); }
        const n = Math.round(30 * r); for (let j = 0; j < n; j++) { const yy = 1 - (j + .5) / n * 1.8, a = j * 2.39996 + q, R = Math.sqrt(Math.max(0, 1 - yy * yy)), o = [Math.cos(a) * R, yy, Math.sin(a) * R], c = [x + o[0] * r * .97, y + o[1] * r * .82, z + o[2] * r * .97], w = h1(j, q) * 6.28, t = [-Math.sin(a), 0, Math.cos(a)], u = [o[1] * t[2], o[2] * t[0] - o[0] * t[2], -o[1] * t[0]], d = [0, 1, 2].map(i => t[i] * Math.cos(w) + u[i] * Math.sin(w)), e = [0, 1, 2].map(i => u[i] * Math.cos(w) - t[i] * Math.sin(w)), L = .2 + .1 * h1(q, j), P = (k, m, h) => [0, 1, 2].map(i => c[i] + d[i] * k + e[i] * m + o[i] * h), hex = [0x8fba4e, 0x7ba846, 0xa3c85c][j % 3], k = .8 + .32 * (yy * .5 + .5);
          g.tri(P(-L, 0, 0), P(0, L * .5, .1), P(L, 0, .1), hex, k * 1.05, .3, .45, .5); g.tri(P(-L, 0, 0), P(L, 0, .1), P(0, -L * .5, .1), hex, k * .88, .3, .5, .45); }
        for (let j = 0; j < 3; j++) { const a = h1(j, q * 3) * 6.28, dy = -.35 - .3 * h1(q, j); g.lump([x + Math.cos(a) * r * .86, y + dy * r, z + Math.sin(a) * r * .86], .13, 0xd6402e, 1.05, .35); } });
      add('apple', g, .35); }
    { const g = new PG(); g.tube([[0, 0, 0], [.2, 2.4, 0], [.35, 4.6, 0]], .75, .45, 0x6a4a30, 0x5a3c26, 0, .05);
      g.lump([.3, 5.6, 0], 3.1, 0x7aa848, 1, .12, .5); g.lump([1.2, 6.4, .6], 1.8, 0x86b450, 1, .15, .6);
      for (let j = 0; j < 16; j++) { const a = j / 16 * Math.PI * 2 + h1(j, 2) * .3, r = 2.2 + h1(j, 3) * .6;
        g.strand([.3 + Math.cos(a) * r, 5.4 + h1(j, 4) * .6, Math.sin(a) * r], a, 1.6, 4.2 + h1(j, 5) * 1.2, .42, j % 2 ? 0x86b450 : 0x6a9a40, j % 3 ? 0x7aa848 : 0x5e8c3a); }
      add('willow', g, .7); }
    { const g = new PG(), C = [0xf8d040, 0xf4f0e8, 0xf08ab0, 0x7aa0e8, 0xf8d040];
      for (let j = 0; j < 5; j++) { const a = j / 5 * Math.PI * 2 + h1(j, 7), r = .1 + .12 * h1(j, 8), x = Math.cos(a) * r, z = Math.sin(a) * r, h = .35 + .25 * h1(j, 9);
        g.blade(x, z, a, h, .06, .035, 0x6aa038); const t = [x + Math.cos(a) * .06, h, z + Math.sin(a) * .06];
        for (let p = 0; p < 5; p++) { const b = p / 5 * Math.PI * 2 + j, q = (r2, o, y) => [t[0] + Math.cos(b + o) * r2, t[1] + y, t[2] + Math.sin(b + o) * r2]; g.tri(q(.02, 0, .01), q(.12, .55, .05), q(.13, -.1, .05), C[j], .95 + .1 * (p % 2), 1, 1, 1); }
        g.tri([t[0] - .03, t[1] + .04, t[2] - .02], [t[0], t[1] + .045, t[2] + .035], [t[0] + .03, t[1] + .04, t[2] - .02], C[j] === 0xf8d040 ? 0xb8702a : 0xf6c238, 1, 1, 1, 1); }
      add('flowers', g); }
    { const g = new PG(); for (let j = 0; j < 9; j++) { const a = j / 9 * Math.PI * 2 + h1(j, 11) * .5, r = .15 * h1(j, 12); g.blade(Math.cos(a) * r, Math.sin(a) * r, a, .9 + .5 * h1(j, 13), .35, .06, [0x9cc040, 0x7aa030, 0xc0c060][j % 3]); }
      add('tallgrass', g); }
    { const g = new PG(); g.lump([0, .16, 0], .22, 0xeee0f0, 1, 0, .85); g.lump([0, .3, 0], .13, 0xa04a90, 1, 0);
      for (let j = 0; j < 4; j++) g.blade(0, 0, j / 4 * Math.PI * 2 + .4, .7, .3, .09, 0x5aa040);
      add('turnip', g); }
    { const g = new PG(); for (let j = 0; j < 8; j++) { const a = j / 8 * Math.PI * 2 + h1(j, 14), r = .25 * h1(j, 15); g.blade(Math.cos(a) * r, Math.sin(a) * r, a, 1.6 + .7 * h1(j, 16), .25, .05, j % 2 ? 0x8aa848 : 0x6a8a38); }
      for (let j = 0; j < 3; j++) { const a = j * 2.1, x = Math.cos(a) * .2, z = Math.sin(a) * .2, h = 1.9 + .3 * j;
        g.tube([[x, h - .55, z], [x, h - .05, z]], .07, .07, 0x6a4428, 0x7a5030, .8, .9, 4); g.tri([x - .02, 0, z], [x + .02, 0, z], [x, h - .5, z], 0x7a9a40, 1, 0, 0, .8); }
      add('reeds', g); }
    return S;
  }
  // grow plants on a level by rules; tweak(spot) may change or drop a spot; extra spots are added as they are
  function plants(L, rules, route, { tweak, extra = [] } = {}) {
    shapes();
    let spots = PLANTS.scatter(L, rules, { route });
    if (tweak) spots = spots.map(tweak).filter(Boolean);
    spots = spots.concat(extra);
    const trees = floraTrees(spots.filter(sp => FLORA[sp.shape])), reals = realInstances(spots.filter(sp => REALS[sp.shape])), pl = PLANTS.build(L, spots.filter(sp => !FLORA[sp.shape] && !REALS[sp.shape]));
    for (const sp of spots) if (FLORA[sp.shape] || REALS[sp.shape]) pl.counts[sp.shape] = (pl.counts[sp.shape] || 0) + 1;
    return { ...pl, meshes: pl.meshes.concat(trees.meshes, reals.meshes), solids: pl.solids.concat(trees.solids, reals.solids), tris: pl.tris + trees.tris + reals.tris };
  }
  /* real models used by the dozen, drawn as instanced batches: one batch per mesh of the model, every copy's matrix
     is its spot times that mesh's place in the model. The template model is kept (not drawn) and its own anim runs
     every frame, which drives the shared materials' sway. */
  const REALS = { willow: ['Willow', 1], cattails: ['Cattails', 1], lilypad: ['LilyPad', 1], turnips: ['TurnipPatch', 1], haystack: ['Haystack', 1], driftwood: ['Driftwood', 1], fernclump: ['FernClump', 1] };
  const templates = [];
  function realInstances(spots) {
    const meshes = [], solids = [], m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), e = new THREE.Euler(), v = new V3(), sc = new V3(), mm = new THREE.Matrix4(); let tris = 0;
    for (const kind of Object.keys(REALS)) {
      const list = spots.filter(sp => sp.shape === kind); if (!list.length) continue;
      const [mk0, k] = REALS[kind], tpl = mk(mk0)(); tpl.updateMatrixWorld(true); templates.push(tpl);
      tpl.traverse(c => { if (!c.isMesh) return; const inst = new THREE.InstancedMesh(c.geometry, c.material, list.length);
        list.forEach((sp, j) => inst.setMatrixAt(j, mm.multiplyMatrices(m4.compose(v.set(sp.x, sp.y, sp.z), q.setFromEuler(e.set(0, sp.rot, 0)), sc.setScalar(sp.s * k)), c.matrixWorld)));
        inst.computeBoundingSphere(); meshes.push(inst); });
      for (const sp of list) if (sp.solid) solids.push([sp.x, sp.z, sp.solid * sp.s]);
      tris += (tpl.userData.tris || 0) * list.length;
    }
    return { meshes, solids, tris };
  }
  // the breeze for the Flora trees and the real plant batches (impostors have none: they are far away)
  function sway(t, dt = 1 / 60) { for (const m of floraMats) m.userData.u.uTime.value = t; for (const tp of templates) tp.userData.anim?.(tp, t, false, dt); }

  /* ---------------- populating a level: coins, items, chests, foes, signs, mushrooms, torches, fences, characters ----------------
     Everything goes into the room object LAND.room returned (R.items, R.chests, R.foes, R.signs, R.bounces), so
     shared/play.js runs it exactly as it runs a builder room: coins and finds picked up by walking over them,
     chests opened with a swing, hidden ones appearing when Pip comes close, foes patrolling and chasing.
     The REAL models from src/app.js (exported by levels/build.py) are used wherever one exists: the treasure
     chest (its lid and light burst play when play.js opens it), the findables, the Mosslug and Glimmerwing,
     Bramble, the signpost, fence, bounce mushroom and torch; the coin is Christopher's painted star coin
     (shared/pieces.js). Only characters with no model yet (Aunt Vellum, Fennimore) are block stand-ins.
     spec: { coins: [[x, z, y?]], items: [{ k, x, z, y? }], chests: [{ x, z, y?, rot, holds, hidden, away }],
             foes: [{ k, x, z, patrol }], signs: [{ x, z, rot, text }], bounces: [{ x, z, s }], torches: [[x, z, y?]],
             fences: [[x0, z0, x1, z1]], npcs: [{ name, look, x, z, face, lines }] } */
  const V3 = THREE.Vector3, M = () => MODELS;
  // a model by its name without the prefix ('Willow' for the willow): levels/build.py gives a page only the texture groups of the
  // models its level.js names (plus its textures: [...] list), so the kit, shared by two levels, does not pull in both levels' textures
  const mk = n => { const f = MODELS['make' + n]; if (!f) throw new Error('No model ' + n + ' in this page'); return f; };
  function standIn(look) {
    const P = [], C = [], b = (x0, y0, z0, x1, y1, z1, hex) => boxTo(P, C, x0, y0, z0, x1, y1, z1, hex);
    if (look === 'owl') {        // Aunt Vellum, the barn owl mapmaker (stand-in until the model conversation builds her)
      b(-.55, 0, -.45, .55, 1.4, .45, 0x9a6a44); b(-.4, .2, .45, .4, 1.1, .5, 0xf0e0c0); b(-.62, .3, -.3, -.55, 1.2, .3, 0x7a5232); b(.55, .3, -.3, .62, 1.2, .3, 0x7a5232);
      b(-.6, 1.4, -.5, .6, 2.3, .5, 0xb08858); b(-.48, 1.5, .5, .48, 2.2, .54, 0xf4ecdc);
      for (const s of [-1, 1]) { b(s * .22 - .11, 1.78, .54, s * .22 + .11, 2, .58, 0xf0c030); b(s * .22 - .05, 1.83, .58, s * .22 + .05, 1.95, .6, 0x1a1a1a); b(s * .22 - .15, 1.74, .58, s * .22 + .15, 1.77, .62, 0xd0a040); b(s * .42 - .08, 2.3, -.1, s * .42 + .08, 2.6, .1, 0x8a5a34); }
      b(-.06, 1.6, .54, .06, 1.74, .66, 0xe89030); b(-.45, -.05, .1, -.15, .05, .55, 0xe0a040); b(.15, -.05, .1, .45, .05, .55, 0xe0a040);
    } else if (look === 'frog') {     // Fennimore the frog fisher, straw hat and rod (stand-in: no model yet)
      b(-.6, 0, -.5, .6, .95, .5, 0x5aa040); b(-.42, .1, .5, .42, .75, .54, 0xd8e8a0);
      for (const s of [-1, 1]) { b(s * .3 - .16, .9, .1, s * .3 + .16, 1.25, .42, 0xf4f4e8); b(s * .3 - .06, 1.02, .42, s * .3 + .06, 1.14, .46, 0x101010); b(s * .55 - .15, -.05, .2, s * .55 + .15, .08, .7, 0x4a8a34); }
      b(-.7, 1.22, -.4, .7, 1.3, .6, 0xe8c870); b(-.35, 1.3, -.15, .35, 1.55, .35, 0xe0bc60); b(-.36, 1.3, -.16, .36, 1.38, .36, 0xc04030);
      b(.62, .4, .3, .7, 2.8, .38, 0x8a6a40);
    }
    const m = new THREE.Mesh(geo(P, C, P.T), mat({ grain: 6, tex: !!P.T })), o = new THREE.Group(); o.add(m);
    o.userData.anim = (obj, t) => { m.position.y = Math.sin(t * 1.3) * .02; };
    return o;
  }
  const FINDS = { thistle_shield: 'ThistleShield', star_compass: 'StarCompass', ember_acorn: 'EmberAcorn', gale_feather: 'GaleFeather', glowcap_lantern: 'GlowcapLantern',
    spyglass: 'Spyglass', map_fragment: 'MapCorner' };

  // static props (signposts, fences) all share one material kind: merge them into a single mesh, one draw
  function mergeStatic(objs) {
    const byMat = new Map();
    for (const o of objs) { o.updateMatrixWorld(true); o.traverse(c => { if (!c.isMesh) return; const k = c.material.customProgramCacheKey?.() + (c.material.map?.uuid || '');
      (byMat.get(k) || byMat.set(k, { mat: c.material, geos: [] }).get(k)).geos.push(c.geometry.index ? c.geometry.toNonIndexed().applyMatrix4(c.matrixWorld) : c.geometry.clone().applyMatrix4(c.matrixWorld)); }); }
    const out = [];
    for (const { mat: mt, geos } of byMat.values()) {
      const names = Object.keys(geos[0].attributes).filter(n => geos.every(g => g.attributes[n] && g.attributes[n].itemSize === geos[0].attributes[n].itemSize)), g = new THREE.BufferGeometry();
      for (const n of names) { const size = geos[0].attributes[n].itemSize, arr = new Float32Array(geos.reduce((a, g) => a + g.attributes[n].count * size, 0)); let o = 0; for (const gg of geos) { const src = gg.attributes[n]; for (let i = 0; i < src.count; i++) for (let j = 0; j < size; j++) arr[o++] = src.array[i * size + j]; } g.setAttribute(n, new THREE.BufferAttribute(arr, size)); }
      g.computeBoundingSphere(); out.push(new THREE.Mesh(g, mt));
    }
    return out;
  }
  let toastT = 0;
  function say(text) { if (typeof HUD !== 'undefined') { HUD.say(text); return; } const el = typeof document !== 'undefined' && document.getElementById('toast'); if (!el) return; el.textContent = text; el.classList.add('on'); clearTimeout(toastT); toastT = setTimeout(() => el.classList.remove('on'), 5200); }
  function populate(R, spec, surf) {
    const g = R.group, out = { npcs: [], items: [], chests: [], mushrooms: [], anims: [], sparks: [], allItems: [] };
    const y = o => o.y ?? surf(o.x, o.z);
    const item = (k, x, z, yy) => {
      const real = FINDS[k], m = real ? mk(real)() : PIECES.MAKE[k](), lift = real ? .9 : 0;   // finds float at chest height
      m.position.set(x, yy + lift, z); m.userData.y0 = yy + lift; g.add(m); const it = { k, m, hidden: false, got: false }; R.items.push(it); out.allItems.push(it);
      if (m.userData.anim) out.anims.push(m); return it; };
    /* coins: Christopher's painted star coin is 3 meshes (front, back, rim). Each placed coin is an empty stand-in
       object that play.js moves, spins, picks up and hides exactly as before; the coins are drawn as 3 instanced
       batches that copy those stand-ins every frame, so 60 coins cost 3 draws instead of 180. */
    if ((spec.coins || []).length) {
      const tpl = PIECES.MAKE.coin(); tpl.updateMatrixWorld(true); const parts = [];
      tpl.traverse(c => { if (c.isMesh) parts.push({ m: c, local: c.matrixWorld.clone() }); });
      const n = spec.coins.length, batches = parts.map(pt => { const im = new THREE.InstancedMesh(pt.m.geometry, pt.m.material, n); im.frustumCulled = false; g.add(im); return { im, local: pt.local }; });
      out.coins = { batches, list: [] };
      for (const c of spec.coins) { const yy = c[2] ?? surf(c[0], c[1]), m = new THREE.Group(); m.position.set(c[0], yy, c[1]); m.userData.y0 = yy; g.add(m);
        const it = { k: 'coin', m, hidden: false, got: false }; R.items.push(it); out.allItems.push(it); out.coins.list.push(m); }
    }
    for (const it of spec.items || []) out.items.push(item(it.k, it.x, it.z, y(it)));
    for (const c of spec.chests || []) {
      const m = mk('TreasureChest')(); m.position.set(c.x, y(c), c.z); m.rotation.y = (c.rot || 0) * Math.PI / 180; m.visible = !c.hidden && !c.away; g.add(m);
      Object.assign(m.userData, { hinge: new THREE.Object3D(), glow: new THREE.Object3D() });       // what play.js turns on its own chest; the real lid plays instead
      const ch = { m, holds: c.holds || 'coins', hidden: !!c.hidden, open: 0, opened: false }; R.chests.push(ch); out.chests.push(ch);
    }
    for (const f of spec.foes || []) {
      const k = f.k === 'thornbug' ? 'thornbug2' : f.k, F = ROOM.FOES[k], m = F.make();               // the painted Thornbug, as in every other level
      m.position.set(f.x, surf(f.x, f.z), f.z); m.scale.setScalar(F.scale); g.add(m);
      R.foes.push({ k, m, mat: null, home: new V3(f.x, 0, f.z), patrol: f.patrol, goal: new V3(f.x, 0, f.z), wait: 0, vel: null, hits: 0 });
    }
    const statics = [];
    for (const s of spec.signs || []) { R.signs.push({ x: s.x, z: s.z, text: s.text, said: -99 }); const m = mk('Signpost')(); m.position.set(s.x, surf(s.x, s.z), s.z); m.rotation.y = (s.rot || 0) * Math.PI / 180; statics.push(m); R.solids.push([s.x, s.z, .3]); }
    for (const [x0, z0, x1, z1] of spec.fences || []) {
      const len = Math.hypot(x1 - x0, z1 - z0), n = Math.max(1, Math.round(len / 1.6)), span = len / n, rot = -Math.atan2(z1 - z0, x1 - x0);
      for (let k = 0; k < n; k++) { const t = (k + .5) / n, x = x0 + (x1 - x0) * t, z = z0 + (z1 - z0) * t, m = mk('Fence')({ span }); m.position.set(x, surf(x, z), z); m.rotation.y = rot; statics.push(m); }
    }
    for (const bo of spec.bounces || []) { const m = mk('BounceMushroom')(), yy = surf(bo.x, bo.z); m.position.set(bo.x, yy, bo.z); m.scale.setScalar(bo.s || 1); g.add(m);
      const e = { m, x: bo.x, z: bo.z, y: yy + (bo.top ?? 0), t: 0 }; R.bounces.push(e); out.mushrooms.push(e); out.anims.push(m); }
    for (const [x, z, yy] of spec.torches || []) { const m = mk('Torch')(); m.position.set(x, yy ?? surf(x, z), z); g.add(m); out.anims.push(m); R.solids.push([x, z, .25]); }
    for (const n of spec.npcs || []) {
      const m = n.look === 'badger' ? mk('Bramble')() : n.look === 'owl' ? mk('AuntVellum')() : n.look === 'frog' ? mk('Fennimore')() : standIn(n.look); m.position.set(n.x, y(n), n.z); m.rotation.y = (n.face || 0) * Math.PI / 180; g.add(m); R.solids.push([n.x, n.z, .7]);
      const np = { ...n, m, i: 0, said: -99, rot0: m.rotation.y, near: false };
      if (n.gives) { const it = item(n.gives.k, n.x + Math.sin(m.rotation.y) * 1.6, n.z + Math.cos(m.rotation.y) * 1.6, y(n)); it.m.visible = false; np.givesItem = it; }   // handed over after a line
      out.npcs.push(np);
    }
    // the real props: placed models (k = the maker's name). Still ones are merged into one draw per material.
    for (const pr of spec.props || []) {
      const m = M()[pr.k](pr.opts); m.position.set(pr.x, pr.y ?? surf(pr.x, pr.z), pr.z); m.rotation.y = (pr.rot || 0) * Math.PI / 180;
      if (pr.s) Array.isArray(pr.s) ? m.scale.set(...pr.s) : m.scale.setScalar(pr.s);
      if (pr.setup) pr.setup(m);
      if (pr.solid) R.solids.push([pr.x, pr.z, pr.solid]);
      if (pr.still) { m.userData.anim?.(m, 0, false, 0); statics.push(m); } else { g.add(m); if (m.userData.anim) out.anims.push(m); }
      if (pr.name) out[pr.name] = m;
    }
    for (const m of mergeStatic(statics.splice(0))) g.add(m);
    out.notes = (spec.notes || []).map(n => ({ ...n, said: false }));
    for (let k = 0; k < 3; k++) { const r = mk('SparkleRing')(); r.visible = false; r.userData.y0 = 0; g.add(r); out.sparks.push(r); }   // the pick-up sparkle
    return out;
  }
  // every frame: the real models' own animation, chests opening, mushrooms bouncing, sparkles on pick-up, and the characters
  const _m = new THREE.Matrix4(), _z = new THREE.Matrix4().makeScale(0, 0, 0);
  function tick(P, W, t, dt = 1 / 60) {
    if (!W || !P) return;
    const p = W.pip.position;
    // far away (in the haze anyway): skip drawing animated models, but leave their own visible flag to play.js
    const far = (o, d) => { const show = Math.hypot(o.position.x - p.x, o.position.z - p.z) < d; if (o.userData._shown !== show) { o.userData._shown = show; o.traverse(c => { if (c.isMesh && c !== o) c.visible = show; }); } };
    for (const f of W.foes) far(f.m, 55);
    for (const n of P.npcs) far(n.m, 70); for (const m of P.anims) if (!m.userData.always) far(m, 70);
    if (P.coins) { const { batches, list } = P.coins;
      list.forEach((m, i) => { m.updateMatrix(); for (const b of batches) b.im.setMatrixAt(i, m.visible ? _m.multiplyMatrices(m.matrix, b.local) : _z); });
      for (const b of batches) b.im.instanceMatrix.needsUpdate = true; }
    for (const m of P.anims) m.userData.anim(m, t, false, dt);
    for (const c of P.chests) { const u = c.m.userData; if (c.opened && !c.played) { c.played = true; u.play('open'); } u.anim(c.m, t, false, dt); }
    for (const e of P.mushrooms) { if (e.t > (e.lastT ?? 0) + .05) e.m.userData.play('bounce'); e.lastT = e.t; }
    for (const it of P.allItems) if (it.got && !it.sparked) { it.sparked = true; const r = P.sparks[P.sparkI = ((P.sparkI ?? -1) + 1) % P.sparks.length];
      r.position.copy(it.m.position).setY(it.m.userData.y0 - (it.k === 'coin' ? 0 : .9) + .05); r.visible = true; r.userData.play('reset'); r.userData.play('collect'); }
    for (const r of P.sparks) if (r.visible) r.userData.anim(r, t, false, dt);
    for (const n of P.npcs) {
      const dx = p.x - n.m.position.x, dz = p.z - n.m.position.z, d = Math.hypot(dx, dz), want = d < 7 ? Math.atan2(dx, dz) : n.rot0, u = n.m.userData;
      n.m.rotation.y += Math.atan2(Math.sin(want - n.m.rotation.y), Math.cos(want - n.m.rotation.y)) * .08;
      if (d < 7 && !n.near) { n.near = true; u.play?.('wave'); }
      if (d > 9 && n.near) { n.near = false; u.play?.('idle'); }
      if (d < 2.8 && t - n.said > 6) { const k = n.i % n.lines.length; say(n.name + ': ' + n.lines[k]); n.i++; n.said = t; u.play?.('talk'); n.talkT = t;
        if (n.givesItem && n.gives.after === k && !n.givesItem.m.visible && !n.givesItem.got) { n.givesItem.m.visible = true; u.play?.('give'); n.talkT = t + 1.5; } }
      if (n.talkT !== undefined && t - n.talkT > 4) { n.talkT = undefined; u.play?.('idle'); }
      if (d > 5) n.said = Math.min(n.said, t - 6);
      u.anim(n.m, t, false, dt);
    }
    for (const nt of P.notes) { const d = Math.hypot(p.x - nt.x, p.z - nt.z), level = nt.y === undefined || Math.abs(W.py - nt.y) < 2.5, ok = !nt.when || nt.when();
      if (d < (nt.r || 2.2) && level && ok && !nt.said) { nt.said = true; say(nt.text); } else if (d > (nt.r || 2.2) + 3) nt.said = false; }
  }

  /* ---------------- the Flora trees, instanced (one draw per kind for the whole level) ----------------
     The real oak, birch and pine from the environment kit (src/app.js). In the rules they are shapes like any
     other; plants() takes their spots out of the shared PLANTS build and draws each kind as one instanced batch.
     FLORA_SCALE takes the kit trees (built at Pip's scale, an oak 4.5 m) up to these levels' grander size. */
  const FLORA = { oak: 'FloraOak', birch: 'FloraBirch', pine: 'FloraPine' }, FLORA_SCALE = { oak: 1.6, birch: 1.5, pine: 1.8 };
  const floraMats = [];
  function floraTrees(spots) {
    const meshes = [], solids = [], m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), e = new THREE.Euler(), v = new V3(), sc = new V3(); let tris = 0;
    for (const kind of Object.keys(FLORA)) {
      const list = spots.filter(sp => sp.shape === kind); if (!list.length) continue;
      const r = mk(FLORA[kind])(), inst = new THREE.InstancedMesh(r.userData.mesh.geometry, r.userData.mat, list.length);
      list.forEach((sp, j) => { const s = sp.s * FLORA_SCALE[kind]; inst.setMatrixAt(j, m4.compose(v.set(sp.x, sp.y, sp.z), q.setFromEuler(e.set(0, sp.rot, 0)), sc.setScalar(s))); if (sp.solid) solids.push([sp.x, sp.z, sp.solid * sp.s]); });
      inst.computeBoundingSphere(); meshes.push(inst); floraMats.push(r.userData.mat); tris += r.userData.tris * list.length;
    }
    return { meshes, solids, tris };
  }

  /* ---------------- big distant forests: impostors (the Clover Hill museum's zone 4 method) ----------------
     The hills round a level (LAND's skirt) get thousands of trees, drawn as pictures of the real Flora oak, birch
     and pine: each kind is photographed from 8 sides into one texture (once, when the page has loaded the tree
     texture), and every far tree is a flat card that turns to face the camera and shows the photo taken from
     the side the camera is on. The whole forest is one instanced draw of 2 triangles per tree.
     See reference/clover-hill-museum/README.md (zone 4, impostors4). */
  const IMP = { kinds: ['oak', 'birch', 'pine'], TW: 128, TH: 160 };
  // the skirt's height, the same formula shared/land.js uses (skirtGeo), sampled on its 4 m grid and blended
  const skirtY = (L, x, z) => LAND.skirtH(L, x, z);
  // kinds: three trees [maker name, size]; the third is the one that grows farthest out. tint: colours the whole forest
  function forest(L, { margin = 146, every = 5, inner = 4, keep = [], kinds = [['makeFloraOak', 1.6], ['makeFloraBirch', 1.5], ['makeFloraPine', 1.8]], tint = [1, 1, 1] } = {}) {
    const { W, D } = L, A = [], B = [];
    for (let z = -margin; z < D + margin; z += every) for (let x = -margin; x < W + margin; x += every) {
      const px = x + h1(x, z) * every, pz = z + h1(z * 1.3, x) * every, ex = LAND.clamp(px, 0, W), ez = LAND.clamp(pz, 0, D), out = Math.hypot(px - ex, pz - ez);
      if (out < inner || keep.some(([kx, kz, r]) => Math.hypot(px - kx, pz - kz) < r)) continue;
      const thick = .5 + .5 * Math.sin(px * .045 + 1.3) * Math.sin(pz * .052 + .4) + .3 * (h1(Math.round(px / 24), Math.round(pz / 24)) - .5);
      if (h1(px * 2.1, pz * 1.7) > LAND.clamp(thick + .25, .15, .92)) continue;
      const kind = out > 45 && h1(pz, px * 3) > .35 ? 2 : h1(px * 5, pz) > .8 ? 1 : 0, sc = (.8 + .45 * h1(pz * 2, px)) * kinds[kind][1];
      A.push(px, skirtY(L, px, pz) - .25, pz, sc); B.push(h1(px, pz * 2) * 6.283, kind, .82 + .3 * h1(pz, px), 0);
    }
    const n = A.length / 4, g = new THREE.InstancedBufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, -1, 1, 0, 1, 1, 0], 3)); g.setIndex([0, 1, 2, 1, 3, 2]);
    g.setAttribute('iA', new THREE.InstancedBufferAttribute(new Float32Array(A), 4)); g.setAttribute('iB', new THREE.InstancedBufferAttribute(new Float32Array(B), 4)); g.instanceCount = n;
    const dim = kinds.map(() => new THREE.Vector4(1, 1, 1, 0));
    const m = new THREE.ShaderMaterial({ fog: true, transparent: false,
      uniforms: THREE.UniformsUtils.merge([THREE.UniformsLib.fog, { tA: { value: null }, uDim: { value: dim }, uTintF: { value: new THREE.Vector3(...tint) } }]),
      vertexShader: `attribute vec4 iA; attribute vec4 iB; uniform vec4 uDim[3]; varying vec2 vU; varying float vT;
#include <fog_pars_vertex>
void main() { vec4 dm = uDim[int(iB.y + .5)]; vec2 tc = cameraPosition.xz - iA.xz; float ph = atan(tc.x, tc.y), fr = mod(floor((ph - iB.x) / .7853982 + .5), 8.);
  vec3 p = iA.xyz + vec3(cos(ph), 0., -sin(ph)) * (position.x * dm.x * iA.w) + vec3(0., (dm.z + position.y * dm.y) * iA.w, 0.);
  vU = vec2((fr + position.x * .5 + .5) / 8., (floor(iB.y + .5) + position.y * .5 + .5) / 3.); vT = iB.z;
  vec4 mvPosition = viewMatrix * vec4(p, 1.); gl_Position = projectionMatrix * mvPosition;
#include <fog_vertex>
}`,
      fragmentShader: `uniform sampler2D tA; uniform vec3 uTintF; varying vec2 vU; varying float vT;
#include <fog_pars_fragment>
void main() { vec4 a = texture2D(tA, vU); if (a.a < .5) discard; gl_FragColor = vec4(pow(a.rgb, vec3(2.2)) * vT * uTintF, 1.);
#include <fog_fragment>
#include <colorspace_fragment>
}` });
    const mesh = new THREE.Mesh(g, m); mesh.frustumCulled = false; mesh.visible = false;
    mesh.userData.cast = false; return { mesh, n, mat: m, dim, kinds, baked: false };
  }
  // photograph each Flora tree from 8 sides into one picture, with the game's own lights, once its texture has loaded
  function bake(F) {
    if (F.baked) return true;
    const trees = F.trees ||= F.kinds.map(([k]) => MODELS[k]());
    for (const t of trees) { let ok = true; t.traverse(o => { const im = o.isMesh && o.material.map && o.material.map.image; if (o.isMesh && o.material.map && (!im || im.complete === false || !(im.width > 0))) ok = false; }); if (!ok) return false; }
    const { TW, TH } = IMP, Wd = TW * 8, Hd = TH * 3, r = new THREE.WebGLRenderer({ alpha: true, antialias: false, preserveDrawingBuffer: true });
    r.setPixelRatio(1); r.setSize(Wd, Hd, false); r.outputColorSpace = THREE.SRGBColorSpace; r.setClearColor(0x000000, 0); r.autoClear = false; r.clear();
    const sc = new THREE.Scene(), cam = new THREE.OrthographicCamera(-1, 1, 1, -1, .1, 200);
    sc.add(LOOK.hemi.clone()); const sun = new THREE.DirectionalLight(LOOK.sun.color, LOOK.sun.intensity); sun.position.copy(LOOK.U.uSunDir.value); sc.add(sun);
    trees.forEach((tr, t) => {
      const bb = new THREE.Box3().setFromObject(tr), hw = Math.max(bb.max.x - bb.min.x, bb.max.z - bb.min.z) * .52, hh = (bb.max.y - bb.min.y) * .52, cy = (bb.max.y + bb.min.y) / 2;
      F.dim[t].set(hw, hh, cy, 0); cam.left = -hw; cam.right = hw; cam.top = hh; cam.bottom = -hh; cam.updateProjectionMatrix(); sc.add(tr);
      for (let k = 0; k < 8; k++) { const an = k * Math.PI / 4; cam.position.set(Math.sin(an) * 60, cy, Math.cos(an) * 60); cam.lookAt(0, cy, 0);
        r.setViewport(k * TW, t * TH, TW, TH); r.setScissor(k * TW, t * TH, TW, TH); r.setScissorTest(true); r.render(sc, cam); }
      sc.remove(tr);
    });
    const cv = document.createElement('canvas'); cv.width = Wd; cv.height = Hd; cv.getContext('2d').drawImage(r.domElement, 0, 0);
    r.dispose(); r.forceContextLoss();
    const T = new THREE.CanvasTexture(cv); T.magFilter = THREE.LinearFilter; T.minFilter = THREE.LinearFilter; T.generateMipmaps = false;
    F.mat.uniforms.tA.value = T; F.mesh.visible = true; F.baked = true; F.atlas = cv;
    return true;
  }
  return { forest, bake, skirtY, populate, tick, say, standIn, mergeStatic, plants, sway, shapes, TEX, quadTo, boxTo, pin, mesh, windmill, sails, cottage, plankBridge, highBridge, drawLeaf, scarecrow, well, wall, mushroom, tree, marker, chest, sign, laundry, pyramid };
})();
