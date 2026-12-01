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
  /* the windmill on the hilltop. M: { x, z, y } (y = the yard). A stone plinth 14 x 14 m to y+6, the tower 9 x 9 to
     y+12, a wooden balcony 14 x 14 at y+12 with rails, the cap house, and a red pyramid roof to y+23. */
  function windmill(P, C, M) {
    const { x, z, y } = M;
    boxTo(P, C, x - 7, y, z - 7, x + 7, y + 6, z + 7, STONE_D);
    boxTo(P, C, x - 4.5, y + 6, z - 4.5, x + 4.5, y + 11.6, z + 4.5, STONE);
    boxTo(P, C, x - 7, y + 11.6, z - 7, x + 7, y + 12, z + 7, WOOD_L);
    for (const [x0, z0, x1, z1] of [[x - 7, z - 7, x + 7, z - 6.8], [x - 7, z + 6.8, x - .8, z + 7], [x + .8, z + 6.8, x + 7, z + 7], [x - 7, z - 7, x - 6.8, z + 7], [x + 6.8, z - 7, x + 7, z + 7]])
      boxTo(P, C, x0, y + 12.9, z0, x1, y + 13.1, z1, WOOD);                                // rails, with a gap where the sail lands
    boxTo(P, C, x - 4, y + 12, z - 4, x + 4, y + 17, z + 4, PLASTER);
    pyramid(P, C, x, z, 4.8, y + 17, y + 23, ROOF);
    boxTo(P, C, x - 1.2, y, z + 7, x + 1.2, y + 3.5, z + 7.15, WOOD);                    // the door
    boxTo(P, C, x - .5, y + 13, z + 4, x + .5, y + 15, z + 4.15, WOOD);                    // the cap door onto the balcony
    boxTo(P, C, x - .7, y + 14.6, z + 4, x + .7, y + 16, z + 7.1, WOOD);                   // the axle out to the sails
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
    if (S.oak) return S;
    const add = (k, g, solid) => { S[k] = { geo: g.geo(), tris: g.P.length / 9, solid }; };
    add('oak', oakShape(1, [0x4f8f36, 0x5fa040, 0x3f7a2e]), .45);
    add('apple', oakShape(.72, [0x5a9a3a, 0x6aac44, 0x4a8a34], 0xd8443a), .35);
    { const g = new PG(); const pts = []; for (let i = 0; i <= 5; i++) pts.push([.06 * i, i * 1.05, 0]);
      g.tube(pts, .22, .12, 0xeae6da, 0x55524a, 0, .15, 5);
      for (const [x, y, z, r, c] of [[.3, 5.2, 0, 1.25, 0x8cc050], [.9, 4.3, .4, .95, 0x9ad060], [-.4, 4.5, -.4, .95, 0x7ab448], [.2, 6.1, .1, .8, 0x9ad060]]) g.lump([x, y, z], r, c, 1, .2, .95);
      add('birch', g, .3); }
    { const g = new PG(); g.tube([[0, 0, 0], [.2, 2.4, 0], [.35, 4.6, 0]], .75, .45, 0x6a4a30, 0x5a3c26, 0, .05);
      g.lump([.3, 5.6, 0], 3.1, 0x7aa848, 1, .12, .5); g.lump([1.2, 6.4, .6], 1.8, 0x86b450, 1, .15, .6);
      for (let j = 0; j < 16; j++) { const a = j / 16 * Math.PI * 2 + h1(j, 2) * .3, r = 2.2 + h1(j, 3) * .6;
        g.strand([.3 + Math.cos(a) * r, 5.4 + h1(j, 4) * .6, Math.sin(a) * r], a, 1.6, 4.2 + h1(j, 5) * 1.2, .42, j % 2 ? 0x86b450 : 0x6a9a40, j % 3 ? 0x7aa848 : 0x5e8c3a); }
      add('willow', g, .7); }
    { const g = new PG(), C = [0xf8d040, 0xf4f0e8, 0xf08ab0, 0x7aa0e8, 0xf8d040];
      for (let j = 0; j < 5; j++) { const a = j / 5 * Math.PI * 2 + h1(j, 7), r = .1 + .12 * h1(j, 8), x = Math.cos(a) * r, z = Math.sin(a) * r, h = .35 + .25 * h1(j, 9);
        g.blade(x, z, a, h, .06, .035, 0x6aa038); const t = [x + Math.cos(a) * .06, h, z + Math.sin(a) * .06];
        for (let p = 0; p < 3; p++) { const b = p / 3 * Math.PI * 2; g.tri(t, [t[0] + Math.cos(b) * .1, t[1] + .02, t[2] + Math.sin(b) * .1], [t[0] + Math.cos(b + 2.1) * .1, t[1] + .02, t[2] + Math.sin(b + 2.1) * .1], C[j], 1, 1, 1, 1); } }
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
    return PLANTS.build(L, spots.concat(extra));
  }

  /* ---------------- populating a level: coins, items, chests, foes, signs, bounce mushrooms, characters ----------------
     Everything goes into the room object LAND.room returned (R.items, R.chests, R.foes, R.signs, R.bounces), so
     shared/play.js runs it exactly as it runs a builder room: coins and finds picked up by walking over them,
     chests opened with a swing, hidden ones appearing when Pip comes close, Thornbugs patrolling and chasing.
     spec: { coins: [[x, z, y?]], items: [{ k, x, z, y?, hidden }], chests: [{ x, z, y?, rot, holds, hidden }],
             foes: [{ k, x, z, patrol: [left, top, width, depth] }], signs: [{ x, z, text }], bounces: [{ x, z }],
             npcs: [{ name, look, x, z, face, lines: [...] }] }
     Characters and creatures without a model the level page can reach yet are drawn as stand-ins (see Asks). */
  const V3 = THREE.Vector3;
  function standIn(look) {
    const P = [], C = [], b = (x0, y0, z0, x1, y1, z1, hex) => boxTo(P, C, x0, y0, z0, x1, y1, z1, hex), parts = {};
    if (look === 'owl') {        // Aunt Vellum, the barn owl mapmaker
      b(-.55, 0, -.45, .55, 1.4, .45, 0x9a6a44); b(-.4, .2, .45, .4, 1.1, .5, 0xf0e0c0); b(-.62, .3, -.3, -.55, 1.2, .3, 0x7a5232); b(.55, .3, -.3, .62, 1.2, .3, 0x7a5232);
      b(-.6, 1.4, -.5, .6, 2.3, .5, 0xb08858); b(-.48, 1.5, .5, .48, 2.2, .54, 0xf4ecdc);
      for (const s of [-1, 1]) { b(s * .22 - .11, 1.78, .54, s * .22 + .11, 2, .58, 0xf0c030); b(s * .22 - .05, 1.83, .58, s * .22 + .05, 1.95, .6, 0x1a1a1a); b(s * .22 - .15, 1.74, .58, s * .22 + .15, 1.77, .62, 0xd0a040); b(s * .42 - .08, 2.3, -.1, s * .42 + .08, 2.6, .1, 0x8a5a34); }
      b(-.06, 1.6, .54, .06, 1.74, .66, 0xe89030); b(-.45, -.05, .1, -.15, .05, .55, 0xe0a040); b(.15, -.05, .1, .45, .05, .55, 0xe0a040);
    } else if (look === 'badger') {   // Bramble the badger, with his pack and lantern
      b(-.6, 0, -.55, .6, 1.3, .55, 0x6a6a70); b(-.45, .15, .55, .45, 1, .6, 0x8a8a90);
      b(-.5, 1.25, -.4, .5, 2, .45, 0x2a2a2e); b(-.12, 1.3, -.42, .12, 2.02, .62, 0xf2f2f2); b(-.18, 1.3, .45, .18, 1.55, .75, 0xe8e8e8); b(-.06, 1.42, .75, .06, 1.52, .8, 0x1a1a1a);
      for (const s of [-1, 1]) { b(s * .28 - .07, 1.62, .45, s * .28 + .07, 1.72, .5, 0x101010); b(s * .38 - .1, 2, -.05, s * .38 + .1, 2.15, .1, 0x2a2a2e); }
      b(-.55, .5, -1.15, .55, 1.7, -.55, 0x8a5a2e); b(-.6, 1.5, -1.2, .6, 1.62, -.5, 0x6a3f1e);
      b(.68, .6, .1, .74, 1.3, .16, 0x3a3028); b(.6, .35, .02, .82, .62, .24, 0xffd060);
    } else if (look === 'frog') {     // Fennimore the frog fisher, straw hat and rod
      b(-.6, 0, -.5, .6, .95, .5, 0x5aa040); b(-.42, .1, .5, .42, .75, .54, 0xd8e8a0);
      for (const s of [-1, 1]) { b(s * .3 - .16, .9, .1, s * .3 + .16, 1.25, .42, 0xf4f4e8); b(s * .3 - .06, 1.02, .42, s * .3 + .06, 1.14, .46, 0x101010); b(s * .55 - .15, -.05, .2, s * .55 + .15, .08, .7, 0x4a8a34); }
      b(-.7, 1.22, -.4, .7, 1.3, .6, 0xe8c870); b(-.35, 1.3, -.15, .35, 1.55, .35, 0xe0bc60); b(-.36, 1.3, -.16, .36, 1.38, .36, 0xc04030);
      b(.62, .4, .3, .7, 2.8, .38, 0x8a6a40);
    } else if (look === 'mosslug') {  // a Mosslug: a slow green slug under a mossy shell
      b(-.5, 0, -1, .5, .55, 1.05, 0x8aa868); b(-.4, .05, 1.05, .4, .6, 1.3, 0xb0c888);
      for (const s of [-1, 1]) { b(s * .2 - .04, .6, 1.15, s * .2 + .04, 1.05, 1.23, 0x8aa868); b(s * .2 - .08, 1, 1.12, s * .2 + .08, 1.14, 1.26, 0x2a2a1a); }
      b(-.48, .5, -.8, .48, 1.25, .35, 0x8a6a40); b(-.4, 1.2, -.7, .4, 1.45, .25, 0x6a9a3a); b(-.2, 1.42, -.4, .25, 1.6, 0, 0x7aaa44);
    }
    const m = new THREE.Mesh(geo(P, C, P.T), mat({ grain: 6, tex: !!P.T })), o = new THREE.Group(); o.add(m);
    o.userData.anim = (obj, t, moving) => { m.position.y = moving ? Math.abs(Math.sin(t * 5)) * .06 : Math.sin(t * 1.3) * .02; m.scale.z = 1 + (moving ? Math.sin(t * 5) * .05 : 0); };
    o.userData.body = m;
    return o;
  }
  // a Glimmerwing stand-in: a moth with two pairs of eye-spotted wings that flap
  function moth() {
    const o = new THREE.Group(), body = new THREE.Mesh(...(() => { const P = [], C = []; boxTo(P, C, -.07, -.06, -.3, .07, .06, .3, 0x3a3040); boxTo(P, C, -.05, .02, .3, .05, .1, .38, 0x4a4050); return [geo(P, C, P.T), mat({ grain: 6, tex: !!P.T })]; })());
    o.add(body); o.userData.wings = [];
    for (const s of [-1, 1]) { const P = [], C = []; boxTo(P, C, 0, -.01, -.1, s * .7, .01, .35, 0xe0b860); boxTo(P, C, 0, -.01, -.35, s * .5, .01, -.1, 0xc89a48); boxTo(P, C, s * .32 - .1, .01, .08, s * .32 + .1, .03, .26, 0x5a8ad8); boxTo(P, C, s * .32 - .04, .03, .13, s * .32 + .04, .04, .21, 0x101010);
      const w = new THREE.Mesh(geo(P, C, P.T), mat({ grain: 6, tex: !!P.T, side: THREE.DoubleSide })); w.userData.s = s; o.add(w); o.userData.wings.push(w); }
    return o;
  }
  for (const [k, name, scale] of [['mosslug', 'Mosslug', 1.1]]) ROOM.FOES[k] ||= { name, make: () => standIn(k), scale, reach: 1.2 };
  let toastT = 0;
  function say(text) { const el = typeof document !== 'undefined' && document.getElementById('toast'); if (!el) return; el.textContent = text; el.classList.add('on'); clearTimeout(toastT); toastT = setTimeout(() => el.classList.remove('on'), 5200); }
  function populate(R, spec, surf) {
    const g = R.group, out = { npcs: [], items: [], chests: [] };
    const y = (o) => o.y ?? surf(o.x, o.z);
    const item = (k, x, z, yy, hidden) => { const m = PIECES.MAKE[k](); m.position.set(x, yy, z); m.userData.y0 = yy; m.visible = !hidden; g.add(m); const it = { k, m, hidden: !!hidden, got: false }; R.items.push(it); return it; };
    for (const c of spec.coins || []) item('coin', c[0], c[1], c[2] ?? surf(c[0], c[1]), false);
    for (const it of spec.items || []) out.items.push(item(it.k, it.x, it.z, y(it), it.hidden));
    for (const c of spec.chests || []) { const m = PIECES.MAKE.chest(); m.position.set(c.x, y(c), c.z); m.rotation.y = (c.rot || 0) * Math.PI / 180; m.visible = !c.hidden && !c.away; g.add(m);
      const ch = { m, holds: c.holds || 'coins', hidden: !!c.hidden, open: 0, opened: false }; R.chests.push(ch); out.chests.push(ch); }
    for (const f of spec.foes || []) {
      const F = ROOM.FOES[f.k], m = F.make(); let fm;
      if (f.k === 'thornbug') { fm = MODELS.makeMat({ grain: 14, amt: .2 }); m.traverse(o => { if (o.isMesh) o.material = fm; }); }
      else { fm = mat({ grain: 6 }); m.userData.body.material = fm; }
      m.position.set(f.x, surf(f.x, f.z), f.z); m.scale.setScalar(F.scale); g.add(m);
      R.foes.push({ k: f.k, m, mat: fm, home: new V3(f.x, 0, f.z), patrol: f.patrol, goal: new V3(f.x, 0, f.z), wait: 0, vel: null, hits: 0 });
    }
    for (const s of spec.signs || []) R.signs.push({ x: s.x, z: s.z, text: s.text, said: -99 });
    for (const bo of spec.bounces || []) R.bounces.push({ m: new THREE.Object3D(), x: bo.x, z: bo.z, y: surf(bo.x, bo.z), t: 0 });
    for (const n of spec.npcs || []) { const m = standIn(n.look); m.position.set(n.x, y(n), n.z); m.rotation.y = (n.face || 0) * Math.PI / 180; g.add(m); R.solids.push([n.x, n.z, .6]);
      out.npcs.push({ ...n, m, i: 0, said: -99, rot0: m.rotation.y }); }
    return out;
  }
  // every frame: characters turn to face Pip when he is near and say their next line when he walks up
  function tick(P, W, t) {
    if (!W || !P) return;
    const p = W.pip.position;
    for (const n of P.npcs) {
      const dx = p.x - n.m.position.x, dz = p.z - n.m.position.z, d = Math.hypot(dx, dz), want = d < 7 ? Math.atan2(dx, dz) : n.rot0;
      n.m.rotation.y += Math.atan2(Math.sin(want - n.m.rotation.y), Math.cos(want - n.m.rotation.y)) * .08;
      n.m.userData.anim(n.m, t, false);
      if (d < 2.6 && t - n.said > 6) { say(n.name + ': ' + n.lines[n.i % n.lines.length]); n.i++; n.said = t; }
      if (d > 5) n.said = Math.min(n.said, t - 6);
    }
  }
  return { populate, tick, say, moth, standIn, plants, shapes, TEX, quadTo, boxTo, pin, mesh, windmill, sails, cottage, plankBridge, highBridge, drawLeaf, scarecrow, well, wall, mushroom, tree, marker, chest, sign, laundry, pyramid };
})();
