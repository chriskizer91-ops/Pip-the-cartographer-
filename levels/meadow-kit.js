/* ======================= levels/meadow-kit.js =======================
   What Windmill Rise, Mirrormere and Conch Cove are built with: plank bridges, dry-stone walls, the garden's rose arch,
   the rock arch, prize pedestals (all under "timber and stone"), the meadow's plants, the far woods, and populate().
   The plain blocks at the top are the old stand-ins, kept for the kits that still borrow them. Like COVEKIT, each draws into
   plain arrays with LAND.quadTo / LAND.boxTo so a level merges them into one mesh. */
const MEADOWKIT = (() => {
  const { geo, mat, TILE, h1 } = LAND;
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

  /* ---------------- timber and stone: the bridges, walls, gates and stairs of the hand-made levels ----------------
     Real planks and cut stones, each with its edges taken off and none quite the same, drawn into the same plain arrays
     as everything above, so a level's worth of them is still one draw. Where Pip stands is the level's business (LAND.deck
     and LAND.block): these only draw, with their tops at the heights they are given.
       timber(P, C, a, b, w, h, o)          one beam from point a to point b, w across and h high; o: { k, hex, round, end, roll }
       rope(P, C, a, b, sag, r)             a hanging rope
       rock(P, C, x, y, z, hx, hy, hz, o)   one cut stone standing on y; o: { rot, seed, hex, k, top }
       moss(P, C, x, y, z, r, seed)         a cushion of moss with a few hanging blades
       woodBridge(P, C, B, topAt, o)        B: { x0, z0, x1, z1 }; o: { rails: 'timber' | 'rope', gAt (trestles down to the ground), every, lineAt, ends }
       stoneWall(P, C, a, b, topAt, footAt, o)   a dry-stone wall from [x, z] to [x, z]; o: { thick, moss, seed }
       gateway(P, C, x, z, along, wide, y, o)    a timber arch with a climbing rose, and its gate standing open */
  const rn = (a, b = 0) => h1(a * 1.31 + 3.7, b * 2.17 + 1.9), W_TILE = TILE.bark, S_TILE = TILE.plaster;
  const TIMBER = [0xffe6c4, 0xf4d2a4, 0xffdcb0, 0xe6c49a], ENDS = 0xe2b071, ROPE = 0x2f9488, MOSSY = [0x86a63c, 0x6f9236, 0x9cb84a], STONES = [0xc3b7a2, 0xa99e8e, 0xd2c6ae, 0x9b9285, 0xbaa98e];
  const cc = new THREE.Color();
  // one flat face (3 or 4 corners, turned to face away from `from`), with the paint laid by hand: uv for each corner
  function face(P, C, v, hex, k, from, tile = -1, uv) {
    const u1 = [v[1][0] - v[0][0], v[1][1] - v[0][1], v[1][2] - v[0][2]], u2 = [v[2][0] - v[0][0], v[2][1] - v[0][1], v[2][2] - v[0][2]], n = [u1[1] * u2[2] - u1[2] * u2[1], u1[2] * u2[0] - u1[0] * u2[2], u1[0] * u2[1] - u1[1] * u2[0]];
    const m = v.length, out = from ? n[0] * (v[0][0] + v[2][0] - 2 * from[0]) + n[1] * (v[0][1] + v[2][1] - 2 * from[1]) + n[2] * (v[0][2] + v[2][2] - 2 * from[2]) >= 0 : true, tt = T(P);
    cc.set(hex).multiplyScalar(k);
    for (const j of m === 3 ? (out ? [0, 1, 2] : [0, 2, 1]) : (out ? [0, 1, 2, 0, 2, 3] : [0, 2, 1, 0, 3, 2])) { P.push(v[j][0], v[j][1], v[j][2]); C.push(cc.r, cc.g, cc.b); if (uv) tt.push(tile, uv[j][0], uv[j][1]); else if (tile >= 0) { const ax = Math.abs(n[0]), ay = Math.abs(n[1]), az = Math.abs(n[2]); tt.push(tile, (ax > ay && ax > az ? v[j][2] : v[j][0]) / 1.8, (ay >= ax && ay >= az ? v[j][2] : v[j][1]) / 1.8); } else tt.push(-1, 0, 0); }
  }
  let seedN = 0;
  function timber(P, C, a, b, w, h, o = {}) {
    const n = ++seedN, k = (o.k ?? 1) * (.9 + .22 * rn(n, 1)), hex = o.hex ?? TIMBER[n % 4], c = Math.min(w, h) * (o.round ? .29 : .16);
    const d = [b[0] - a[0], b[1] - a[1], b[2] - a[2]], L = Math.hypot(...d) || 1; for (let i = 0; i < 3; i++) d[i] /= L;
    let r = Math.abs(d[1]) > .96 ? [Math.cos(o.roll || 0), 0, Math.sin(o.roll || 0)] : [-d[2], 0, d[0]]; const rl = Math.hypot(...r); r = r.map(q => q / rl);
    let u = [r[1] * d[2] - r[2] * d[1], r[2] * d[0] - r[0] * d[2], r[0] * d[1] - r[1] * d[0]]; if (u[1] < 0) u = u.map(q => -q);
    const x = w / 2, y = h / 2, sec = o.plank ? [[-x, -y], [-x, y - c], [-x + c, y], [x - c, y], [x, y - c], [x, -y]] : [[-x + c, -y], [-x, -y + c], [-x, y - c], [-x + c, y], [x - c, y], [x, y - c], [x, -y + c], [x - c, -y]];
    const at = (p, [s, t], g) => [0, 1, 2].map(i => p[i] + r[i] * s * g + u[i] * t * g), mid = [0, 1, 2].map(i => (a[i] + b[i]) / 2), g1 = o.taper ?? 1, N = sec.length, off = rn(n, 7) * 3; let run = 0;
    for (let j = 0; j < N; j++) { const s0 = sec[j], s1 = sec[(j + 1) % N], e = Math.hypot(s1[0] - s0[0], s1[1] - s0[1]), up = (s0[1] + s1[1]) / 2 / y, kk = k * (.86 + .2 * Math.max(0, up)) * (e < c * 2 ? 1.12 : 1);
      if (!(o.plank && j === N - 1 && o.noBottom)) face(P, C, [at(a, s0, 1), at(b, s0, g1), at(b, s1, g1), at(a, s1, 1)], hex, kk, mid, W_TILE, [[off + run / 1.1, off], [off + run / 1.1, off + L / 2.6], [off + (run + e) / 1.1, off + L / 2.6], [off + (run + e) / 1.1, off]]); run += e; }
    if (o.end !== false) for (const [p, g] of [[a, 1], [b, g1]]) { const v = sec.map(s => at(p, s, g)); for (let j = 1; j < N - 1; j++) face(P, C, [v[0], v[j], v[j + 1]], ENDS, .86 * k, mid); }
  }
  function rope(P, C, a, b, sag = .25, r = .045, hex = ROPE, segs = 6) {
    const p = Array.from({ length: segs + 1 }, (_, i) => { const t = i / segs; return [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t - sag * 4 * t * (1 - t), a[2] + (b[2] - a[2]) * t]; }), dx = b[0] - a[0], dz = b[2] - a[2], L = Math.hypot(dx, dz) || 1, s = [-dz / L * r, dx / L * r];
    for (let i = 0; i < segs; i++) { const q = (c, k) => [[c[0] + s[0], c[1], c[2] + s[1]], [c[0], c[1] + r, c[2]], [c[0] - s[0], c[1], c[2] - s[1]], [c[0], c[1] - r, c[2]]][k], m = p[i].map((v, j) => (v + p[i + 1][j]) / 2); for (let k = 0; k < 4; k++) face(P, C, [q(p[i], k), q(p[i + 1], k), q(p[i + 1], (k + 1) % 4), q(p[i], (k + 1) % 4)], hex, (k === 0 || k === 1 ? 1.12 : .74) * (i % 2 ? 1 : .88), m); }
  }
  // a turn of rope round a post at p, w wide
  const knot = (P, C, p, w, h = .16, hex = ROPE) => { const x = w / 2 + .03, m = p; const v = (sx, sz, y) => [p[0] + sx * x, p[1] + y, p[2] + sz * x]; for (const [a, b] of [[[-1, 1], [1, 1]], [[1, 1], [1, -1]], [[1, -1], [-1, -1]], [[-1, -1], [-1, 1]]]) for (const k of [0, 1]) face(P, C, [v(...a, h * (k - 1) / 1.02), v(...b, h * (k - 1) / 1.02), v(...b, h * k / 1.06), v(...a, h * k / 1.06)], hex, k ? 1.1 : .86, m); face(P, C, [v(-1, -1, h), v(1, -1, h), v(1, 1, h), v(-1, 1, h)], hex, 1.2, m); };
  function rock(P, C, x, y, z, hx, hy, hz, o = {}) {
    const n = o.seed ?? ++seedN, hex = o.hex ?? STONES[Math.floor(rn(n, 3) * 5)], k = (o.k ?? 1) * (.9 + .2 * rn(n, 4)), ca = Math.cos(o.rot || 0), sa = Math.sin(o.rot || 0), j = o.rough ?? .12, cut = o.cut ?? .8;
    const pt = (sx, sz, g, yy, q) => { const a = sx * hx * g * (1 - j * rn(n + q, 5)), b = sz * hz * g * (1 - j * rn(n + q, 6)); return [x + a * ca - b * sa, y + yy, z + a * sa + b * ca]; }, Q = [[-1, 1], [1, 1], [1, -1], [-1, -1]], c = [x, y + hy / 2, z];
    const lo = Q.map(([a, b], i) => pt(a, b, .97, 0, i)), md = Q.map(([a, b], i) => pt(a, b, 1, hy * (.72 + .12 * rn(n + i, 8)), i + 4)), hi = Q.map(([a, b], i) => pt(a, b, cut, hy * (1 - (o.flat ? 0 : .06) * rn(n + i, 9)), i + 8));
    for (let i = 0; i < 4; i++) { const q = (i + 1) % 4; face(P, C, [lo[i], lo[q], md[q], md[i]], hex, k * (i % 2 ? .9 : 1), c, S_TILE); face(P, C, [md[i], md[q], hi[q], hi[i]], hex, k * 1.14, c, S_TILE); }
    face(P, C, hi, o.top ?? hex, k * 1.12, c, S_TILE);
  }
  const ICO = (() => { const g = new THREE.IcosahedronGeometry(1, 0), p = (g.index ? g.toNonIndexed() : g).attributes.position, o = []; for (let i = 0; i < p.count; i += 3) o.push([0, 1, 2].map(k => [p.getX(i + k), p.getY(i + k), p.getZ(i + k)])); return o; })();
  function lump(P, C, x, y, z, rx, ry, rz, cols, seed) { const v = ([a, b, c]) => { const m = .8 + .35 * rn(a * 40 + seed, b * 40 + c * 90); return [x + a * rx * m, y + b * ry * m, z + c * rz * m]; }; ICO.forEach((t, i) => { const ny = (t[0][1] + t[1][1] + t[2][1]) / 3; if (ny < -.6) return; face(P, C, t.map(v), cols[Math.floor(rn(i, seed) * cols.length)], .74 + .34 * (ny * .5 + .5) + .1 * rn(seed, i), [x, y, z]); }); }
  function moss(P, C, x, y, z, r, seed, drop = .5) { lump(P, C, x, y, z, r, r * .3, r * .8, MOSSY, seed);
    for (let j = 0; j < 6; j++) { const a = j * 1.05 + seed, dx = Math.cos(a), dz = Math.sin(a), px = x + dx * r * .85, pz = z + dz * r * .72, w = .07 + .05 * rn(j, seed), l = drop * (.4 + .7 * rn(seed, j)); face(P, C, [[px - dz * w, y + .03, pz + dx * w], [px + dz * w, y + .03, pz - dx * w], [px + dx * .07, y - l, pz + dz * .07]], MOSSY[j % 3], .92, [x, y, z]); } }
// a flower of five petals, turned to face dir; and leaves standing off a mass, so it reads as a bush and not a rock
  function bloom(P, C, x, y, z, r, hex, seed, dir = [0, 1, 0]) { const l = Math.hypot(...dir), n = dir.map(v => v / l), a0 = Math.abs(n[1]) > .8 ? [1, 0, 0] : [0, 1, 0], u = [n[1] * a0[2] - n[2] * a0[1], n[2] * a0[0] - n[0] * a0[2], n[0] * a0[1] - n[1] * a0[0]], v = [n[1] * u[2] - n[2] * u[1], n[2] * u[0] - n[0] * u[2], n[0] * u[1] - n[1] * u[0]], pt = (a, q, h) => [x, y, z].map((c, i) => c + (u[i] * Math.cos(a) + v[i] * Math.sin(a)) * q + n[i] * h), back = [x, y, z].map((c, i) => c - n[i]);
    for (let p = 0; p < 5; p++) { const a = p * 1.2566 + seed; face(P, C, [pt(0, 0, .02), pt(a + .6, r * .72, r * .34), pt(a, r, r * .16), pt(a - .6, r * .72, r * .34)], hex, p % 2 ? 1.08 : .92, back); face(P, C, [pt(a, r * .22, r * .3), pt(a + 1.2566, r * .22, r * .3), pt(0, 0, r * .5)], 0xf6c84a, 1.05, back); } }
  function leafy(P, C, x, y, z, r, cols, seed, n = 12) { lump(P, C, x, y, z, r, r * .75, r, cols, seed);
    for (let j = 0; j < n; j++) { const yy = 1 - (j + .5) / n * 1.7, a = j * 2.4 + seed, q = Math.sqrt(1 - yy * yy), o = [Math.cos(a) * q, yy, Math.sin(a) * q], c = [x + o[0] * r * .95, y + o[1] * r * .72, z + o[2] * r * .95], L = r * (.42 + .3 * rn(j, seed)), t = [-Math.sin(a), .25, Math.cos(a)], e = [o[0] * .9, o[1] * .5 - .35, o[2] * .9]; face(P, C, [[c[0] - e[0] * L * .3, c[1] - e[1] * L * .3, c[2] - e[2] * L * .3], [c[0] + t[0] * L * .42, c[1] + t[1] * L * .42, c[2] + t[2] * L * .42], [c[0] + e[0] * L, c[1] + e[1] * L, c[2] + e[2] * L], [c[0] - t[0] * L * .42, c[1] - t[1] * L * .42, c[2] - t[2] * L * .42]], cols[(j + 1) % cols.length], .95 + .22 * rn(seed, j), [x, y, z]); } }

  function woodBridge(P, C, B, topAt, o = {}) {
    const along = B.x1 - B.x0 > B.z1 - B.z0, len = along ? B.x1 - B.x0 : B.z1 - B.z0, wide = along ? B.z1 - B.z0 : B.x1 - B.x0, cx = (B.x0 + B.x1) / 2, cz = (B.z0 + B.z1) / 2;
    const xz = (l, s) => along ? [B.x0 + l, cz + s] : [cx + s, B.z0 + l], top = l => { const [x, z] = xz(LAND.clamp(l, .05, len - .05), 0); return topAt(x, z); }, line = o.lineAt || top, at = (l, s, dy) => { const [x, z] = xz(l, s); return [x, line(l) + dy, z]; };
    const over = o.over ?? .16, th = .17, seed = Math.round(B.x0 * 3 + B.z0);
    // the boards
    for (let l = o.board ? 0 : .02; l < len - .12;) { const w = Math.min(len - l, o.board || .4 + .2 * rn(l * 7, seed)), m = l + w / 2, y = top(m) - th / 2 - .03 * rn(m, seed + 2), a = xz(m, -wide / 2 - over - .1 * rn(m, 3)), b = xz(m + (rn(m, 9) - .5) * .08, wide / 2 + over + .1 * rn(m, 4));
      timber(P, C, [a[0], y - .012, a[1]], [b[0], y + .012, b[1]], w - .045, th, { plank: true, k: 1.32 + .22 * rn(m, 6) });
      if (w > .3) for (const s of [-1, 1]) { const q = xz(m, s * (wide / 2 - .34)); face(P, C, [[q[0] - .035, y + th / 2 + .016, q[1] - .035], [q[0] + .035, y + th / 2 + .016, q[1] - .035], [q[0] + .035, y + th / 2 + .016, q[1] + .035], [q[0] - .035, y + th / 2 + .016, q[1] + .035]], 0x5a4632, 1, [q[0], y - 1, q[1]]); }
      l += w; }
    // the long beams under them
    const N = Math.max(1, Math.round(len / 4)); for (const s of [-1, 1]) for (let i = 0; i < N; i++) timber(P, C, at(len * i / N - .1, s * (wide / 2 - .3), -th - .19), at(len * (i + 1) / N + .1, s * (wide / 2 - .3), -th - .19), .3, .36, { k: .82 });
    // the rails
    const rp = o.rails === 'rope', H = o.high ?? 1.12, M = Math.max(2, Math.round(len / (o.every || 2.6))), pw = .26, sides = o.sides || [-1, 1];
    for (const s of sides) { const e = s * (wide / 2 + .06); let last = null;
      for (let i = 0; i <= M; i++) { const l = LAND.clamp(len * i / M, .16, len - .16), endp = i === 0 || i === M, hh = H + (endp ? .22 : 0), p0 = at(l, e, -.62), p1 = at(l, e, hh);
        timber(P, C, p0, p1, endp ? pw + .08 : pw, endp ? pw + .08 : pw, { k: 1.08 }); timber(P, C, at(l, e, hh), at(l, e, hh + .1), (endp ? pw + .08 : pw) + .13, (endp ? pw + .08 : pw) + .13, { k: 1.25, taper: .62 });
        if (rp) knot(P, C, at(l, e, H - .2), endp ? pw + .08 : pw);
        const j = [at(l, e, H - .14), at(l, e, H * .5)]; if (last) { if (rp) { rope(P, C, last[0], j[0], .2); rope(P, C, last[1], j[1], .16, .035); } else { timber(P, C, last[0], j[0], .13, .2, { k: 1.16, end: false }); timber(P, C, last[1], j[1], .1, .15, { k: 1.02, end: false }); } } last = j; } }
    // trestles: splayed legs, a cap beam, crossed braces and a stone under each foot
    if (o.gAt) { const E = o.trestle || 6.5, K = Math.max(1, Math.round(len / E)); for (let i = 1; i < K; i++) { const l = len * i / K, y1 = line(l) - th - .38, foot = s => { const [x, z] = xz(l, s * (wide / 2 + .15)); return [x, o.gAt(x, z) - .2, z]; }, f = [foot(-1), foot(1)], t = [-1, 1].map(s => { const [x, z] = xz(l, s * (wide / 2 - .35)); return [x, y1 - .2, z]; });
        if (y1 - Math.max(f[0][1], f[1][1]) < 1.2) continue; timber(P, C, at(l, -wide / 2 - .3, -th - .52), at(l, wide / 2 + .3, -th - .52), .42, .36, { k: .95 });
        const on = (a, b, q) => a.map((v, j) => v + (b[j] - v) * q); for (const k of [0, 1]) { timber(P, C, f[k], t[k], .4, .4, { k: .92, round: true }); rock(P, C, f[k][0], f[k][1] - .3, f[k][2], .55, .85, .55, { rot: rn(l, k) * 2 }); knot(P, C, on(f[k], t[k], .82), .42, .2); }
        const tall = y1 - Math.max(f[0][1], f[1][1]), n = tall > 6 ? 2 : 1; for (let q = 0; q < n; q++) { const a = .16 + q * .4, b = a + (n > 1 ? .34 : .62); for (const [g, h] of [[0, 1], [1, 0]]) timber(P, C, on(f[g], t[g], a), on(f[h], t[h], b), .15, .2, { k: .84 + .1 * g }); } } }
  }
  function stoneWall(P, C, a, b, topAt, footAt, o = {}) {
    const len = Math.hypot(b[0] - a[0], b[1] - a[1]), dx = (b[0] - a[0]) / len, dz = (b[1] - a[1]) / len, rot = Math.atan2(dz, dx), th = (o.thick ?? .9) / 2, seed = o.seed ?? Math.round(a[0] * 7 + a[1] * 3), CH = .4; let row = 0;
    for (let l = 0; l < len - .05;) { let w = Math.min(len - l, .62 + .5 * rn(l * 3, seed)); if (len - l - w < .3) w = len - l; const m = l + w / 2, x = a[0] + dx * m, z = a[1] + dz * m, hi = topAt(x, z);   // the cap stones, flat enough to walk along
      rock(P, C, x, hi - .27, z, w / 2 - .015, .27, th + .07, { rot, seed: seed + m * 9, k: 1.1, cut: .9, rough: .06, flat: true });
      if (rn(m, seed + 1) < (o.moss ?? .42)) moss(P, C, x + (rn(m, 2) - .5) * .3, hi - .01, z + (rn(m, 3) - .5) * .4, .3 + .26 * rn(m, 4), seed + m, .55);
      if (o.flowers && rn(m, seed + 5) < o.flowers) { const sd = rn(m, 12) > .5 ? 1 : -1, bx = x + sd * dz * (th + .1), bz = z - sd * dx * (th + .1); leafy(P, C, bx, hi - .3, bz, .17, [0x5f9438, 0x86b848], m, 6); bloom(P, C, bx + sd * dz * .16, hi - .22, bz - sd * dx * .16, .14, [0xf28ab0, 0xfff2e0, 0xf6c84a][Math.floor(rn(m, 8) * 3)], m, [sd * dz, .5, -sd * dx]); }; l += w; }
    const maxH = Math.max(...[0, .25, .5, .75, 1].map(t => { const x = a[0] + dx * len * t, z = a[1] + dz * len * t; return topAt(x, z) - .27 - footAt(x, z) + .3; }));
    for (let r = 0; r * CH < maxH; r++) for (let l = -.35 * (r % 2); l < len - .05;) { const w = .5 + .55 * rn(l * 5 + r, seed + 11), l0 = Math.max(0, l), l1 = Math.min(len, l + w); l += w; if (l1 - l0 < .12) continue; const m = (l0 + l1) / 2, x = a[0] + dx * m, z = a[1] + dz * m, lo = footAt(x, z) - .3 + r * CH, hi = topAt(x, z) - .25; if (lo > hi - .08) continue;
        rock(P, C, x, lo, z, (l1 - l0) / 2 - .02, Math.min(CH - .02, hi - lo), th - .02 + .07 * (rn(m, r) - .4), { rot, seed: seed + m * 5 + r * 31, k: .84 + .12 * Math.min(1, r * CH / 1.2), cut: .94, rough: .07 }); }
  }
  // a way in: two stone piers, tall posts, a crooked beam with a climbing rose, and the gate folded back against the wall inside
  function gateway(P, C, x, z, wide, y, o = {}) {
    const H = 3.75, s = [-1, 1]; for (const k of s) { const zz = z + k * (wide / 2 + .1); for (let r = 0; r < 4; r++) rock(P, C, x, y - .3 + r * .46, zz, .62 - r * .02, .45, .62 - r * .02, { rot: .1 * (r % 2 ? 1 : -1), seed: r * 7 + k + 40, k: .96 + .05 * r, cut: r === 3 ? .8 : .94 }); moss(P, C, x + .12, y + 1.52, zz, .5, k + 5);
      timber(P, C, [x, y + 1.3, zz], [x + .02, y + H, zz - k * .06], .34, .34, { k: 1.05 }); timber(P, C, [x, y + H - 1.05, zz], [x, y + H - .05, zz - k * .95], .2, .22, { k: 1 }); knot(P, C, [x, y + H - .42, zz], .36, .18); }
    timber(P, C, [x, y + H + .12, z - wide / 2 - .8], [x, y + H + .2, z], .36, .36, { k: 1.12 }); timber(P, C, [x, y + H + .2, z - .1], [x, y + H + .1, z + wide / 2 + .8], .36, .36, { k: 1.16 });
    const VINE = [0x4f8a34, 0x6a9e3c, 0x86b848], ROSE = [0xf28ab0, 0xf8b0c6, 0xe8608e];
    for (let j = 0; j < 15; j++) { if (j === 9 || j === 12) continue; const zz = z - wide / 2 - .5 + (wide + .9) * j / 14, r = .3 + .2 * rn(j, 71), xx = x + (rn(j, 72) - .5) * .3, yy = y + H + .34 + .12 * rn(j, 73); leafy(P, C, xx, yy, zz, r, VINE, j * 13);
      for (const sd of [-1, 1]) if (rn(j, sd + 5) > .3) bloom(P, C, xx + sd * r * .95, yy + (rn(j, sd) - .5) * r, zz + (rn(j, sd + 9) - .5) * r, .19, ROSE[(j + sd + 3) % 3], j, [sd, .35, .2]); }
    for (let j = 0; j < 6; j++) { const yy = y + 1.6 + j * .4; leafy(P, C, x + .1 * (j % 2 ? 1 : -1), yy, z - wide / 2 - .12, .27, VINE, j * 7 + 90, 9); if (j % 2) bloom(P, C, x - .32, yy, z - wide / 2, .17, ROSE[j % 3], j, [-1, .2, .3]); else bloom(P, C, x + .32, yy, z - wide / 2, .17, ROSE[j % 3], j, [1, .2, .3]); }
    for (const k of s) { const x1 = x - .72, z0 = z + k * (wide / 2 + .3), z1 = z0 + k * 1.9; for (let j = 0; j < 5; j++) { const zz = z0 + (z1 - z0) * (j + .3) / 4.6, h = .98 + .16 * Math.sin((j + .3) / 4.6 * Math.PI); timber(P, C, [x1, y + .08, zz], [x1, y + h, zz], .1, .3, { k: 1.3, roll: 0 }); } for (const h of [.3, .8]) timber(P, C, [x1 - .08, y + h, z0], [x1 - .08, y + h, z1], .09, .16, { k: 1.05 }); }
  }

  /* a great arch of living rock over an opening, instead of a slab on steps: banded cliff faces broken into facets, grass on
     top hanging over both brinks, and vines. A: { x0, x1, z0, z1, top, soffit }; reach: how far down its feet come */
  function rockArch(P, C, A, reach = 15) {
    const nx = 20, w = A.x1 - A.x0, low = t => { const u = Math.min(t, 1 - t) * w, f = LAND.clamp(1 - u / 5.6, 0, 1); return A.soffit - reach * f * f; }, tint = [0xf4e6e0, 0xe8d6ce, 0xfff0e6], GR = [0x9ab446, 0x88a63e, 0xa8c04e, 0x7f9c3a], K = 5, mid = [(A.x0 + A.x1) / 2, 0, (A.z0 + A.z1) / 2];
    for (const s of [-1, 1]) { const zf = s < 0 ? A.z0 : A.z1, pt = (i, k) => { const t = i / nx, y0 = low(t), y1 = A.top - .1, y = y0 + (y1 - y0) * k / K + (k > 0 && k < K ? (rn(i, k * 3 + s) - .5) * .9 : 0), out = k === K ? .1 : .15 + 1.1 * rn(i + 40 * s, k); return [A.x0 + w * t + (i > 0 && i < nx && k < K ? (rn(i, k + 7) - .5) * .7 : 0), y, zf + s * out]; };
      for (let i = 0; i < nx; i++) for (let k = 0; k < K; k++) { const v = [pt(i, k), pt(i + 1, k), pt(i + 1, k + 1), pt(i, k + 1)], uv = v.map(q => [q[0] / 6.5, q[1] / 6.5]), hx = tint[Math.floor(rn(i, k) * 3)], kk = .84 + .3 * rn(k + 3, i + s) - (k === 0 ? .1 : 0), from = [mid[0], v[0][1], mid[2]]; face(P, C, [v[0], v[1], v[2]], hx, kk, from, TILE.cliff, [uv[0], uv[1], uv[2]]); face(P, C, [v[0], v[2], v[3]], hx, kk * 1.08, from, TILE.cliff, [uv[0], uv[2], uv[3]]); }
      for (let i = 0; i < nx * 5; i++) { const x = A.x0 + w * (i + .5) / (nx * 5), y = A.top + .03, z = zf + s * .1, l = .35 + .75 * rn(i, s + 3), ww = .3; face(P, C, [[x - ww, y, z], [x + ww, y, z], [x + (rn(i, 4) - .5) * .3, y - l, z + s * (.28 + .1 * rn(i, 5))]], GR[i % 4], .9 + .2 * rn(i, 6), [x, y - .2, mid[2]]); }
      for (let i = 1; i < nx; i++) { if (rn(i, 50 + s) > .5) continue; const p0 = pt(i, 0), n = 2 + Math.floor(rn(i, 51) * 5); for (let j = 0; j < n; j++) { const y = p0[1] + 1.1 - j * .75, r = .3 - .02 * j, x = p0[0] + .16 * Math.sin(j * 1.7 + i), z = p0[2] + s * .12; for (const d of [-1, 1]) face(P, C, [[x, y + .2, z], [x + d * r, y - .12, z + s * .1], [x + d * r * .5, y - .62, z + s * .05]], [0x4f8a34, 0x6a9e3c, 0x86b848][(i + j) % 3], .9 + .1 * d, [x, y, mid[2]]); } } }
    const nz = 7, un = (i, j) => { const t = i / nx, z0 = A.z0 - .15 - .3 * rn(i, 3), z1 = A.z1 + .15 + .3 * rn(i, 4), q = j / nz; return [A.x0 + w * t, low(t) + (j > 0 && j < nz ? .2 + 1.1 * rn(i, j + 20) : 0), z0 + (z1 - z0) * q]; };
    for (let i = 0; i < nx; i++) for (let j = 0; j < nz; j++) { const v = [un(i, j), un(i + 1, j), un(i + 1, j + 1), un(i, j + 1)]; face(P, C, v, 0xf4e6e0, .74 + .16 * rn(i, j), [v[0][0], A.top, v[0][2]], TILE.cliff, v.map(q => [q[2] / 6.5, (q[1] + q[0] * .6) / 6.5])); }
    const gx = Math.round(w / 1.4), gz = Math.round((A.z1 - A.z0) / 1.4), gp = (i, j) => [A.x0 + w * i / gx + (i > 0 && i < gx ? (rn(i, j + 60) - .5) * .5 : 0), A.top + (i > 0 && i < gx && j > 0 && j < gz ? .07 * rn(i, j + 61) : .02), A.z0 - .1 + (A.z1 - A.z0 + .2) * j / gz + (j > 0 && j < gz ? (rn(j, i + 62) - .5) * .5 : 0)];
    for (let i = 0; i < gx; i++) for (let j = 0; j < gz; j++) { const v = [gp(i, j), gp(i, j + 1), gp(i + 1, j + 1), gp(i + 1, j)], c = [v[0][0], 0, v[0][2]]; face(P, C, [v[0], v[1], v[2]], GR[Math.floor(rn(i, j) * 4)], .92 + .14 * rn(j, i), c); face(P, C, [v[0], v[2], v[3]], GR[Math.floor(rn(j, i) * 4)], .92 + .14 * rn(i, j + 9), c); }
    for (let i = 0; i < 90; i++) { const x = A.x0 + .6 + rn(i, 80) * (w - 1.2), z = A.z0 + .5 + rn(i, 81) * (A.z1 - A.z0 - 1), a = rn(i, 82) * 6.28; for (let j = 0; j < 4; j++) { const b = a + j * 1.6, h = .3 + .4 * rn(i, j + 83); face(P, C, [[x - Math.sin(b) * .05, A.top, z + Math.cos(b) * .05], [x + Math.sin(b) * .05, A.top, z - Math.cos(b) * .05], [x + Math.cos(b) * h * .5, A.top + h, z + Math.sin(b) * h * .5]], GR[(i + j) % 4], 1.12, null); face(P, C, [[x + Math.sin(b) * .05, A.top, z - Math.cos(b) * .05], [x - Math.sin(b) * .05, A.top, z + Math.cos(b) * .05], [x + Math.cos(b) * h * .5, A.top + h, z + Math.sin(b) * h * .5]], GR[(i + j) % 4], .9, null); } }
  }
  // a boulder with an old shell-mark cut in the face that looks along dir (radians, 0 = +z)
  function shellRock(P, C, x, y, z, r, dir) {
    lump(P, C, x, y + r * .62, z, r * 1.1, r * .95, r * .85, [0xc9bba8, 0xb7a895, 0xd6c9b4], 17); rock(P, C, x - r * 1.05, y - .2, z + .3, r * .45, r * .5, r * .4, { seed: 4, rot: .5 }); rock(P, C, x + r * 1.0, y - .2, z + .45, r * .36, r * .36, r * .36, { seed: 9, rot: 1.1 }); moss(P, C, x - .1, y + r * 1.42, z - .1, r * .62, 3, .6);
    const f = [Math.sin(dir), 0, Math.cos(dir)], u = [f[2], 0, -f[0]], o = [x + f[0] * r * .93, y + r * .34, z + f[2] * r * .93], at = (a, q, h) => [o[0] + u[0] * Math.sin(a) * q + f[0] * (h - .08 * q), o[1] + Math.cos(a) * q, o[2] + u[2] * Math.sin(a) * q + f[2] * (h - .08 * q)], R = r * .86;
    for (let k = 0; k < 7; k++) { const a0 = -1.15 + k * 2.3 / 7, a1 = a0 + 2.3 / 7, am = (a0 + a1) / 2; for (const [p, q, kk] of [[a0, am, 1.1], [am, a1, .86]]) face(P, C, [at(0, 0, .06), at(p, R * (p === am ? 1 : .9), p === am ? .16 : .02), at(q, R * (q === am ? 1 : .9), q === am ? .16 : .02)], 0xf6b9a8, kk, [x, y, z]); } lump(P, C, ...at(0, .02, .08), .12, .1, .12, [0xf6d2b4], 5);
  }
  // still pools and the falls between them, all in the level's own water paint, one draw. pools: [x0, z0, x1, z1, y]; drops: [x0, x1, z, top, bottom]
  function pools(list, drops) {
    const p = new LAND.Pile(200), one = [1, 1, 1, 1, 1, 1], q4 = (a, b, c, d, m, s) => { for (const v of [[a, b, c], [a, c, d]]) { p.tri(...v[0], ...v[1], ...v[2], ...one, s(v[0]), m, .9, m, .9, m, .9); const o = (p.n - 1) * 9; for (let i = 0; i < 3; i++) p.T[o + i * 3] = s(v[i]); } };
    for (const [x0, z0, x1, z1, y] of list) { const mx = (x0 + x1) / 2, mz = (z0 + z1) / 2, c = [mx, y, mz], e = .5, S = v => v === c ? 1.1 : .12; for (const [a, b] of [[[x0, y, z0], [x0, y, z1]], [[x0, y, z1], [x1, y, z1]], [[x1, y, z1], [x1, y, z0]], [[x1, y, z0], [x0, y, z0]]]) { p.tri(...a, ...b, ...c, ...one, 0, 0, 0, 0, 0, 0, 0); const o = (p.n - 1) * 9; p.T[o] = p.T[o + 3] = .1; p.T[o + 6] = 1.4; } }
    for (const [x0, x1, z, top, bot] of drops) { const n = 3; for (let i = 0; i < n; i++) { const a = x0 + (x1 - x0) * i / n, b = x0 + (x1 - x0) * (i + 1) / n; q4([a, bot, z + .2], [b, bot, z + .2], [b, top, z], [a, top, z], 1, v => v[0]); } }
    const m = new THREE.Mesh(p.geo(), LAND.waterMat()); m.renderOrder = 2; m.userData.cast = false; m.name = 'pools'; return m;
  }

  /* a prize worth climbing for: a mossy pedestal with something glowing on it and a shaft of light over it, seen from far off.
     Stepping up to it takes it, once for good (flag, kept in the journey).
       prize(FD, L, { k, flag, x, z, y, line, ready })   k: 'heart_container' or a key item; ready(): false = not yet
     Returns { ped, refresh, solid }. */
  function heartPrize() {
    const b = new MODELS.B(23), geoOf = (sc, d) => { const sh = new THREE.Shape([[0, .74], [.36, 1], [.72, .97], [1, .62], [.9, .12], [0, -.88], [-.9, .12], [-1, .62], [-.72, .97], [-.36, 1]].map(([x, y]) => new THREE.Vector2(x * sc, y * sc))); return new THREE.ExtrudeGeometry(sh, { depth: d, bevelEnabled: true, bevelSegments: 1, steps: 1, bevelSize: sc * .13, bevelThickness: sc * .2 }); };
    b.add(geoOf(.4, .02), 0xf2b632, { pos: [0, .5, -.01], shade: (c, n) => n.y > .4 ? 0xffe08a : n.y < -.4 ? 0xb87a1a : null }); b.add(geoOf(.31, .16), 0xe0362c, { pos: [0, .5, -.08], shade: (c, n) => n.y > .35 ? 0xff8a72 : n.y < -.45 ? 0x9c1f22 : null });
    const g = new THREE.Group(), m = b.mesh(MODELS.makeMat({ grain: 26, amt: .08 })); g.add(m); return g;
  }
  function prize(FD, L, o) {
    const y = o.y ?? LAND.surf(L, o.x, o.z), ped = FD.model('makePedestal', o.x, o.z, { y, rot: o.rot || 0, s: o.s || 1, always: true }), thing = o.k === 'heart_container' ? heartPrize() : mk(FINDS[o.k])(); ped.userData.itemAnchor.add(thing);
    const beam = new THREE.Mesh(new THREE.CylinderGeometry(.32, .75, 16, 10, 1, true).translate(0, 8.4, 0), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending, uniforms: { uT: LAND.TIME },
      vertexShader: 'varying float vH; varying float vA; void main() { vH = position.y / 16.4; vec3 n = normalize(normalMatrix * vec3(normal.x, 0., normal.z)); vec4 p = modelViewMatrix * vec4(position, 1.); vA = abs(dot(n, normalize(-p.xyz))); gl_Position = projectionMatrix * p; }',
      fragmentShader: 'varying float vH; varying float vA; uniform float uT; void main() { float a = pow(max(0., 1. - vH), 1.6) * smoothstep(0., .06, vH) * vA * vA * (.34 + .06 * sin(uT * 1.6)); gl_FragColor = vec4(vec3(1., .8, .36) * a, 1.); }' })); beam.userData.noShadow = true; beam.name = 'prize light'; ped.add(beam);
    const out = { ped, thing, beam, solid: [o.x, o.z, .55 * (o.s || 1)], refresh() { const got = J.has(o.flag), on = !o.ready || o.ready(); ped.visible = got || on; thing.visible = beam.visible = !got && on; } };
    out.far = v => { ped.children.forEach(c => { if (c !== beam) c.visible = !v; }); beam.visible = !J.has(o.flag) && (!o.ready || o.ready()); };   // from far off only its light is drawn
    out.refresh(); FD.zone(o.x, y, o.z, 1.9 * (o.s || 1), ({ give }) => { if (J.has(o.flag) || (o.ready && !o.ready())) return; J.set(o.flag); out.refresh(); FX.burst('star', o.x, y + 1.8, o.z, { n: 12, power: 1.2 }); FX.ring(o.x, y + .06, o.z, { r0: .4, r1: 3, life: .7, color: 0xffd870, alpha: .8, w: .3 }); if (o.line) say(o.line); give(o.k); });
    return out;
  }
  // the hoist's platform: boards in a frame, and four ropes up to the beam over it (their length follows it as it climbs)
  function hoist(lf, beamY) {
    const P = [], C = [], w = lf.x1 - lf.x0, d = lf.z1 - lf.z0; for (let j = 0; j < 5; j++) timber(P, C, [0 - .06, -.09, d * (j + .5) / 5], [w + .06, -.09, d * (j + .5) / 5], d / 5 - .04, .17, { plank: true, k: 1.35 + .1 * (j % 2) });
    for (const s of [0, 1]) { timber(P, C, [s * w, -.28, -.15], [s * w, -.28, d + .15], .22, .24, { k: .95 }); for (const t of [0, 1]) { timber(P, C, [s * w, -.5, t * d], [s * w, .34, t * d], .2, .2, { k: 1.1 }); knot(P, C, [s * w, .14, t * d], .2, .14); } }
    const m = lf.mesh; m.geometry.dispose(); m.geometry = geo(P, C, P.T); m.geometry.translate(lf.x0, 0, lf.z0); m.material = mat({ tex: true });
    const R = [], Q = [], cx = (lf.x0 + lf.x1) / 2, cz = (lf.z0 + lf.z1) / 2; for (const a of [lf.x0, lf.x1]) for (const b of [lf.z0, lf.z1]) rope(R, Q, [a, 0, b], [cx, 1, cz], 0, .035, ROPE, 1);
    const ropes = new THREE.Mesh(geo(R, Q, R.T), mat({ tex: true })); ropes.userData.cast = false; m.add(ropes); return { set(near = true) { ropes.visible = near; ropes.position.y = .2; ropes.scale.y = Math.max(.5, beamY - lf.y - .2); } };
  }

  /* ---------------- plants for meadows and wetlands ----------------
     Added to the shared PLANTS.SHAPES (shared/plants.js grows, merges and sways them; it has the cove's palms).
     Built the same way: faceted triangles with a colour and a sway amount per corner (0 at the root, 1 at a tip).
     (The little builder below copies the one inside shared/plants.js, which isn't exported: see Asks.) */
  const col = new THREE.Color();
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
  return { forest, bake, skirtY, populate, tick, say, standIn, mergeStatic, plants, sway, shapes, TEX, quadTo, boxTo, pin, mesh, windmill, sails, cottage, timber, rope, knot, rock, lump, moss, bloom, leafy, woodBridge, stoneWall, gateway, face, prize, hoist, rockArch, shellRock, pools, drawLeaf, scarecrow, well, mushroom, tree, marker, chest, sign, laundry, pyramid };
})();
