/* ======================= levels/giant-kit.js =======================
   Old Rootback as big as a hill (Amberfall): made for riding. The top of his shell is flat, 11 m across and TOP metres
   up, so what Pip stands on is what you see. After Christopher's own sheets of him (art/reference/creatures/
   old_rootback.png): a mossy shell of plates with a tan rim, legs like tree trunks with cream toes, amber eyes under
   stone brows, and an oak whose roots run down over his shell with grey rocks between them. Here his brows are raised: a
   kind old face.

     const g = GIANTKIT.rootback(TOP, { x, z })    { x, z }: where the oak stands on his back
     g.userData.anim(g, t, walking, dt)            every frame: walking, breathing, blinking, sleeping
     g.userData.drop      how far his body is let down (kneeling, asleep): his legs fold to keep his feet on the ground
     g.userData.headWant  1 = head drawn in, eyes shut; 0 = awake
     g.userData.play('stomp')                      a great shake (he wakes) */
const GIANTKIT = (() => {
  const K = new Proxy({}, { get: (t, k) => FORESTKIT[k] }), { TILE } = LAND;
  const C = { moss: [0x7f9a3e, 0x90ac46, 0x6e8a38, 0x9ab650], tan: 0xcaa468, tanD: 0xa88450, groove: 0x4a4428, skin: 0xa89a74, skinD: 0x8a7e5c, crown: 0x7c8c48, jaw: 0xbca880, leg: 0xd8946a, toe: 0xecd09a, rock: 0xa89c92, belly: 0xc89c68, amber: 0xffb02a, amberD: 0xd8720e, oak: [0xb4cc3a, 0x9cbc34, 0xc6da4e, 0x84a82e] };
  const pile = () => ({ P: [], C: [], T: [] }), mesh = s => new THREE.Mesh(LAND.geo(s.P, s.C, s.T), K.pieceMat());
  const pol = (a, r, y) => [Math.sin(a) * r, y, Math.cos(a) * r];           // a = 0 is straight ahead of him (+z)
  /* one plate: a raised tile with sloping sides. pts run counter-clockwise seen from outside */
  function plate(s, pts, up, top, side, lift = .12, inset = .84, k = 1, tile = -1) {
    let c = [0, 0, 0]; for (const p of pts) c = K.vadd(c, p, 1 / pts.length); const inn = pts.map(p => K.vadd(K.mixv(c, p, inset), up, lift)), m = K.vadd(c, up, lift * 1.25), n = pts.length;
    for (let j = 0; j < n; j++) { const q = (j + 1) % n; const h = Array.isArray(top) ? top[(j * 7 + Math.round(c[0] * 3 + c[2] * 5 + 40)) % top.length] : top, uv = p => up[1] > .9 ? [p[0] / 3.4, p[2] / 3.4] : [Math.atan2(p[0], p[2]) * 1.7, p[1] / 3.4], hs = K.mixv(inn[j], inn[q], .5 + .3 * (K.rnd(j, c[0]) - .5));
      for (const [a, b, w] of [[inn[j], hs, 0], [hs, inn[q], 1]]) K.triUV(s, m, a, b, h, k * (tile < 0 ? 1 : 1.75) * (.86 + .26 * K.rnd(j * 2 + w, c[0] + c[2])), tile, uv(m), uv(a), uv(b)); K.quad(s, inn[j], pts[j], pts[q], inn[q], side, k * (.86 + .14 * K.rnd(c[2], j))); }
  }
  // a stone feather, or a claw: from base b to tip e, w across
  function shard(s, b, e, w, hex, side = [1, 0, 0]) { const d = K.vsub(e, b), u = K.unit(K.cross(d, side)), m = K.mixv(b, e, .38), r = [K.vadd(m, side, w), K.vadd(m, u, w * .7), K.vadd(m, side, -w), K.vadd(m, u, -w * .7)]; for (let j = 0; j < 4; j++) { const q = (j + 1) % 4; K.tri(s, b, r[q], r[j], hex, .86 + .07 * j); K.tri(s, e, r[j], r[q], hex, .95 + .07 * j); } }
  // rounded-box rings along z, skinned: [z, half width, bottom, top]; col(j, k) gives a face its colour
  function loft(s, R, n, col, jit = .04, pw = 2.6) {
    const pt = (k, j) => { const [z, w, y0, y1] = R[k], a = (j % n) / n * 6.28319 + .26, f = K.boxy(w, (y1 - y0) / 2, pw)(a) * (1 + (K.rnd((j % n) * 3, k + z) - .5) * 2 * jit); return [Math.cos(a) * f, (y0 + y1) / 2 + Math.sin(a) * f, z]; };
    for (let k = 0; k < R.length - 1; k++) for (let j = 0; j < n; j++) { const c = col(j / n, k, R[k][0]); K.quad(s, pt(k, j), pt(k, j + 1), pt(k + 1, j + 1), pt(k + 1, j), c, .9 + .18 * K.rnd(j * 5, k)); }
    for (const [k, f] of [[0, 1], [R.length - 1, 0]]) { const [z, , y0, y1] = R[k], m = [0, (y0 + y1) / 2, z + (f ? 0 : .06)]; for (let j = 0; j < n; j++) f ? K.tri(s, m, pt(k, j + 1), pt(k, j), col(j / n, k, z), .9) : K.tri(s, m, pt(k, j), pt(k, j + 1), col(j / n, k, z), .96 + .08 * (j % 2)); }
  }

  const MOSSY = [0xffd884, 0xf4d070, 0xffe498, 0xe8cc68];
  function body(TOP, OAK) {
    const s = pile(), T = TOP;
    // under the plates, dark; then the plates: a middle one, six round it, a sloping ring, and the thick tan rim
    for (let j = 0; j < 24; j++) { const a = j / 24 * 6.28319, b = (j + 1) / 24 * 6.28319; K.tri(s, [0, T - .1, 0], pol(a, 5.25, T - .16), pol(b, 5.25, T - .16), C.groove); K.quad(s, pol(a, 5.25, T - .16), pol(a, 6, T - 2.2), pol(b, 6, T - 2.2), pol(b, 5.25, T - .16), C.groove, .9); }
    const U = [0, 1, 0], six = Array.from({ length: 6 }, (_, j) => pol((j + .5) / 6 * 6.28319, 2.35, T - .1)); plate(s, six, U, MOSSY, C.tan, .1, .88, 1, TILE.grass);
    for (let j = 0; j < 6; j++) { const a0 = (j + .5) / 6 * 6.28319, a1 = (j + 1.5) / 6 * 6.28319, m = (a0 + a1) / 2, g = .018; plate(s, [pol(a0 + g * 2, 2.46, T - .1), pol(a0 + g, 5.2, T - .14), pol(m - .24, 5.36, T - .16), pol(m + .24, 5.36, T - .16), pol(a1 - g, 5.2, T - .14), pol(a1 - g * 2, 2.46, T - .1)], U, MOSSY, C.tan, .1, .88, 1, TILE.grass); }
    for (let j = 0; j < 12; j++) { const a0 = j / 12 * 6.28319 + .02, a1 = (j + 1) / 12 * 6.28319 - .02, m = (a0 + a1) / 2; plate(s, [pol(a0, 5.34, T - .22), pol(a0, 6.0, T - 1.5), pol(m, 6.12, T - 2.0), pol(a1, 6.0, T - 1.5), pol(a1, 5.34, T - .22)], K.unit([Math.sin(m), .45, Math.cos(m)]), MOSSY, C.tanD, .16, .8, .94, TILE.grass); }
    for (let j = 0; j < 16; j++) { const a0 = j / 16 * 6.28319 + .015, a1 = (j + 1) / 16 * 6.28319 - .015, m = (a0 + a1) / 2, o = K.unit([Math.sin(m), .1, Math.cos(m)]), dy = .16 * (j % 2);
      plate(s, [pol(a0, 5.95, T - 1.62), pol(a0, 6.5, T - 2.5), pol(m, 6.62, T - 2.9 - dy), pol(a1, 6.5, T - 2.5), pol(a1, 5.95, T - 1.62)], o, [C.tan, 0xbc9860, 0xd4b078], C.tanD, .18, .82); K.quad(s, pol(a0, 6.5, T - 2.5), pol(a0, 5.3, T - 3), pol(m, 5.3, T - 3), pol(m, 6.62, T - 2.9 - dy), C.tanD, .6); K.quad(s, pol(m, 6.62, T - 2.9 - dy), pol(m, 5.3, T - 3), pol(a1, 5.3, T - 3), pol(a1, 6.5, T - 2.5), C.tanD, .56);
      // moss spilling over the rim
      if (K.rnd(j, 2) > .3) K.moss(s, ...(([x, , z]) => [x, z])(pol(m, 5.95, 0)), T - 1.5, .5 + .3 * K.rnd(j, 5), .5, C.moss[j % 4]); }
    // his underside: skin, then plates of the belly
    for (let j = 0; j < 14; j++) { const a = j / 14 * 6.28319, b = (j + 1) / 14 * 6.28319, k = .8 + .12 * (j % 2); K.quad(s, pol(a, 5.4, T - 2.9), pol(a, 4.5, 2.2), pol(b, 4.5, 2.2), pol(b, 5.4, T - 2.9), C.belly, k); K.quad(s, pol(a, 4.5, 2.2), pol(a, 2.6, 1.7), pol(b, 2.6, 1.7), pol(b, 4.5, 2.2), 0xb08a5c, k * .8); K.tri(s, [0, 1.6, 0], pol(b, 2.6, 1.7), pol(a, 2.6, 1.7), 0x9c7a50, .7); }
    // the tail, with a ridge of green thorns
    K.tube(s, [[0, 3, -5], [0, 2.7, -6.4], [.2, 2.2, -7.7], [.5, 1.9, -8.9]], [1.1, .85, .5, .08], 8, [C.skinD, 0x7c8850, C.skinD], {}); for (const [z, y, h] of [[-6.1, 3.5, .7], [-6.9, 3.1, .65], [-7.6, 2.65, .5]]) shard(s, [.1, y - .3, z], [.15, y + h * .7, z - h], .24, C.crown);
    // grey rocks lodged on the slopes, and small growing things between
    for (const [a, r, y, k] of [[2.55, 5.5, -.5, 1.25], [-1.25, 5.85, -.95, 1.15], [1.45, 5.9, -1.1, 1.2], [-2.3, 5.6, -.55, 1.0], [.75, 6.0, -1.3, .8], [-.55, 6.0, -1.35, .75]]) { const p = pol(a, r, T + y); K.rock(s, p[0], p[1], p[2], k * 1.1, k, k * 1.05, C.rock, null, Math.round(a * 9 + 40), { moss: 0x90ac46, mossAt: .8, fine: 0 }); K.rock(s, p[0] + .5 * k, p[1] - .55 * k, p[2] - .7 * k, k * .6, k * .55, k * .6, C.rock, null, Math.round(a * 9 + 47), { fine: 0 }); }
    // the oak's roots, over the top and down the sides
    for (const [a, len, bend] of [[.35, 5.2, .5], [1.2, 5, -.3], [1.95, 4.2, .4], [2.75, 4, .3], [3.6, 4.4, -.3], [4.4, 5.4, .3], [5.2, 6.4, -.4], [5.85, 5.4, .3]]) {
      const pts = [], rr = [], N = 8; for (let k = 0; k <= N; k++) { const t = k / N, aa = a + bend * Math.sin(t * 2.6) * .5, d = .7 + len * t, x = OAK.x + Math.sin(aa) * d, z = OAK.z + Math.cos(aa) * d, q = Math.hypot(x, z); let y = T + .02 + .75 * Math.pow(1 - t, 4); if (q > 5.2) y -= Math.min(2.2, (q - 5.2) * 1.9); pts.push([x, y, z]); rr.push(.42 * (1 - t) + .1 + (q > 5.2 ? .04 : 0)); }
      K.tube(s, pts, rr, 6, 0xd08860, { tile: TILE.bark, S: 3, jit: .1 }); const e = pts[N - 2], f = pts[N - 1], w = a + (bend > 0 ? -.9 : .9); let ty = f[1] - .3; K.tube(s, [e, [e[0] + Math.sin(w) * .8, (e[1] + ty) / 2 + .1, e[2] + Math.cos(w) * .8], [e[0] + Math.sin(w) * 1.4, ty - .1, e[2] + Math.cos(w) * 1.4]], [.18, .13, .04], 5, 0xc87c56, { tile: TILE.bark, S: 3 }); }
    // the small forest on the far side of the oak: two young trees, bushes, toadstools, tufts
    for (const [x, z, h, r] of [[-3.9, -3.2, 3.1, 1.15], [-1.7, -4.9, 2.2, .85], [4.6, -1.3, 1.7, .7]]) { K.tube(s, [[x, T - .6, z], [x + .12, T + h * .45, z], [x - .1, T + h, z + .1]], [.2, .14, .09], 6, 0xd08860, { tile: TILE.bark, S: 2 }); K.clump(s, x, T + h + r * .4, z, r, r * .85, r, C.oak, Math.round(h * 10), 16, 1); K.clump(s, x + r * .7, T + h - .15, z + r * .3, r * .6, r * .5, r * .6, C.oak, Math.round(h * 7), 8, 0); }
    for (const [a, r, y, k] of [[-2.0, 5.3, .0, .6], [3.1, 5.35, 0, .55], [1.9, 5.5, -.2, .55], [-1.0, 5.6, -.35, .5], [1.05, 5.65, -.4, .45], [2.2, 4.9, .05, .45]]) { const p = pol(a, r, T + y); K.clump(s, p[0], p[1], p[2], k, k * .7, k, [0xa8c040, 0x90ac38, 0xc0d450], Math.round(a * 11 + 40), 12, 0); }
    for (const [a, r, h, w] of [[-1.55, 5.0, .55, .32], [-1.68, 5.25, .35, .22], [2.0, 5.05, .5, .28], [-2.65, 5.1, .42, .26]]) { const p = pol(a, r, T); K.mushroom(s, p[0], p[2], T - .15, T + h, w, 0xe0603a); }
    return mesh(s);
  }
  function oak() {
    const s = pile(), B = { tile: TILE.bark, S: 3, jit: .09 };
    K.tube(s, [[0, -.5, 0], [0, .35, 0], [-.1, 1.5, -.1], [.12, 2.9, -.45], [-.15, 4.3, -.5]], [1.55, 1.18, .86, .7, .56], 11, 0xd89068, B);
    K.tube(s, [[-.05, 3.9, -.5], [-1.1, 5.2, -.2], [-2.3, 6, .5]], [.5, .34, .16], 7, 0xd08860, B); K.tube(s, [[-.15, 4.1, -.5], [.4, 5.6, -.8], [.3, 7, -.5]], [.5, .36, .16], 7, 0xd08860, B);
    K.tube(s, [[.1, 2.8, -.4], [1.5, 3.7, -1.1], [3, 3.9, -2], [4.3, 4.6, -2.4]], [.55, .4, .28, .1], 7, 0xd08860, B); K.tube(s, [[2.6, 3.9, -1.8], [3.5, 3.4, -2.7]], [.24, .07], 5, 0xc87c56, B); K.tube(s, [[-.2, 4, -.5], [-.7, 5, -2], [-.6, 5.6, -3]], [.4, .28, .1], 6, 0xc87c56, B);
    let q = 3; for (const [x, y, z, r] of [[-.2, 7.5, -.5, 2.3], [-2.5, 6.5, .4, 1.8], [1.7, 7, -.3, 1.75], [-.9, 6.5, -2.5, 1.7], [.3, 6.6, 1.1, 1.6], [-1.9, 7.7, -1.3, 1.5], [1.2, 8.2, -1.2, 1.4], [4.4, 5, -2.4, 1.3], [3.3, 4.7, -3, .95], [3.5, 3.4, -2.9, .7], [2.6, 5.8, -1.6, 1.05]]) K.clump(s, x, y, z, r, r * .68, r, C.oak, q += 5, Math.round(16 + r * 9), 1);
    // the tiny door in its foot (secret 1): somebody lives here
    { const z = 1.12, at = (u, v, d = 0) => [u - .02, v, z + d]; for (let j = 0; j < 6; j++) { const a = Math.PI * j / 6, b = Math.PI * (j + 1) / 6; K.tri(s, at(0, .5, .12), at(Math.cos(a) * .36, .75 + Math.sin(a) * .36, .1), at(Math.cos(b) * .36, .75 + Math.sin(b) * .36, .1), 0x3f9a8a, 1); } K.quad(s, at(-.36, .02, .1), at(.36, .02, .1), at(.36, .75, .1), at(-.36, .75, .1), 0x3f9a8a, .92);
      K.tube(s, [at(-.42, 0, .08), at(-.42, .75, .08), at(-.28, 1.08, .08), at(0, 1.2, .08), at(.28, 1.08, .08), at(.42, .75, .08), at(.42, 0, .08)], .09, 5, 0xecc68c, {}); K.rock(s, .22, .55, z + .15, .05, .05, .05, 0xffd860, null, 1, { fine: 0 }); K.rock(s, .66, 1.05, z + .02, .1, .13, .1, 0xffe8a0, null, 2, { fine: 0 }); }
    return mesh(s);
  }
  function leg(front, sx) {
    const s = pile(), H = 3.4; K.tube(s, [[0, .9, 0], [0, -.4, 0], [sx * .06, -1.4, .05], [sx * .05, -2.5, .05], [0, -H + .35, .1], [0, -H, .1]], [1.5, 1.36, 1.2, 1.2, 1.42, 1.5], 12, C.leg, { tile: TILE.bark, S: 3.2, jit: .05, shape: j => j % 2 ? .95 : 1.05 });
    K.rock(s, sx * .25, -1.2, 1.0, .55, .7, .4, 0xe8a87a, [TILE.bark, 3], 4, { fine: 1 });                               // a boss of bark on the knee
    for (let j = 0; j < 14; j++) { const a = j / 14 * 6.283, b = (j + 1) / 14 * 6.283, r = 1.36, y = -H + 1.0, h = .3 + .35 * K.rnd(j, sx + 2); K.quad(s, pol(a, r * 1.1, y - h), pol(b, r * 1.1, y - h * .6), pol(b, r * .98, y + .22), pol(a, r * .98, y + .3 * K.rnd(j, 8) + .12), C.moss[j % 4], 1.05); }
    for (let j = 0; j < 4; j++) { const a = (j - 1.5) * .62, p = pol(a, 1.42, -H + .3); K.rock(s, p[0], p[1], p[2] + .1, .4, .46, .46, C.toe, null, j + 2, { fine: 1 }); }
    return mesh(s);
  }
  const EYE = { x: 1.0, y: 1.5, z: 3.62, top: 2.02, tilt: .28 };
  function head() {
    const s = pile(), smile = z => .02 + .1 * Math.max(0, 4.5 - z) * Math.max(0, 4.5 - z);
    K.tube(s, [[0, .3, -1.6], [0, .35, -.5], [0, .45, .5], [0, .55, 1.5]], [1.55, 1.42, 1.36, 1.3], 12, [C.skinD, C.skin, C.skinD], { jit: .05 });
    // the upper head: mossy green over the crown, stone below; the jaw under a line that turns up at the corners
    const up = [[1.0, 1.15, smile(2.5) - .1, 1.75], [1.7, 1.62, smile(2.4) - .1, 2.2], [2.5, 1.74, smile(2.6), 2.28], [3.2, 1.6, smile(3.2), 2.12], [3.85, 1.36, smile(3.85), 1.3], [4.45, 1.12, smile(4.45), 1.08], [4.78, .72, smile(4.7) + .12, .92]];
    loft(s, up, 14, (u, k, z) => u > .1 && u < .32 && z < 3.6 ? [C.crown, 0x8c9c50, 0x6c7e40][(k + Math.round(u * 14)) % 3] : (k + Math.round(u * 14)) % 4 === 0 ? 0xa89c7a : C.skin);
    loft(s, up.slice(1).map(([z, w]) => [z - .16, w * .97, smile(z) - .24, smile(z) + .2]), 14, () => 0x3a2c20, 0);
    loft(s, [[1.2, 1.1, -.75, smile(2.3) - .16], [1.9, 1.56, -.98, smile(2.4) - .06], [2.7, 1.68, -1.02, smile(2.7) + .02], [3.5, 1.5, -.95, smile(3.5) + .05], [4.2, 1.22, -.8, smile(4.2) + .06], [4.62, .8, -.6, smile(4.6) + .04]], 14, (u, k) => (k + Math.round(u * 14)) % 5 === 0 ? 0xb4a884 : C.jaw);
    for (const x of [-1, 1]) {
      K.tri(s, [x * .3, .82, 4.84], [x * .2, .72, 4.86], [x * .42, .7, 4.8], 0x3a2c20); K.tri(s, [x * .3, .82, 4.84], [x * .42, .7, 4.8], [x * .2, .72, 4.86], 0x3a2c20);
      // the eye: a dark rim, amber deep above and bright below, a wide soft pupil, a glint
      const d = K.unit([x * .42, EYE.tilt, 1]), t = K.unit([d[2], 0, -d[0]]), v = K.cross(d, t), E = (u, w, o) => [x * EYE.x + t[0] * u + v[0] * w + d[0] * o, EYE.y + t[1] * u + v[1] * w + d[1] * o, EYE.z + t[2] * u + v[2] * w + d[2] * o];
      const disc = (r, ry, o0, o1, cu, cv, col, n = 14) => { for (let j = 0; j < n; j++) { const a = j / n * 6.28319, b = (j + 1) / n * 6.28319; K.tri(s, E(cu, cv, o1), E(cu + Math.cos(a) * r, cv + Math.sin(a) * ry, o0), E(cu + Math.cos(b) * r, cv + Math.sin(b) * ry, o0), typeof col === 'function' ? col(Math.sin((a + b) / 2)) : col, 1); } };
      disc(.6, .58, -.45, -.02, 0, 0, 0x4a3a28); disc(.5, .48, .02, .1, 0, 0, q => q > .45 ? C.amberD : q > -.2 ? 0xf0921a : C.amber); disc(.2, .27, .1, .15, 0, 0, 0x2a160a, 10); disc(.09, .09, .16, .18, -.11, .13, 0xfffaf0, 6); disc(.045, .045, .16, .18, .1, -.13, 0xfff0d0, 5);
      // brows of stone, lifted in the middle; moss on them
      K.tube(s, [[x * .3, 2.36, 3.3], [x * .74, 2.42, 3.66], [x * 1.3, 2.24, 3.5], [x * 1.78, 1.78, 3.0]], [.17, .3, .3, .14], 6, [0xe0c89c, 0xd0b688, 0xdcc294], { jit: .1 }); K.moss(s, x * 1.2, 3.4, 2.48, .34, .2, 0x90ac46);
      // stone feathers on his cheeks, like an old man's whiskers
      for (const [y, z, l, a] of [[1.0, 2.7, 1.0, .5], [.72, 3.0, 1.05, .2], [.42, 2.75, 1.2, -.05], [.12, 2.95, 1.1, -.4], [-.2, 2.6, 1.15, -.6], [.6, 2.3, 1.1, .15], [.1, 2.25, 1.15, -.35]]) shard(s, [x * 1.5, y, z], [x * (1.98 + .1 * l), y + Math.sin(a) * l * .8 - .2, z - Math.cos(a) * l], .27, [0xe4d4ac, 0xd4c296, 0xc8b488][Math.round(z * 10) % 3], [0, .8, .6]);
    }
    // a beard of hanging moss
    for (let j = 0; j < 9; j++) { const a = (j - 4) / 4, z = 4.1 - Math.abs(a) * 1.6, x = a * 1.15, l = .55 + .5 * K.rnd(j, 3) + (1 - Math.abs(a)) * .35; shard(s, [x, -.62, z], [x * 1.02, -.9 - l, z - .1], .2, [0x90ac46, 0x7f9a3e, 0xa8c050][j % 3]); }
    for (const [x, z, h] of [[0, 1.6, .55], [.1, 2.2, .45], [-.05, 2.75, .32]]) shard(s, [x, 2.05, z], [x, 2.25 + h, z - h * .7], .3, C.crown);
    return mesh(s);
  }
  // both eyelids in one piece, hinged at the top of the eyes: scaled down to close them
  function lids() {
    const s = pile(); for (const x of [-1, 1]) { const d = K.unit([x * .42, 0, 1]), t = [d[2], 0, -d[0]], E = (u, h, o) => [x * EYE.x + t[0] * u + d[0] * o, h, t[2] * u + d[2] * o], n = 8;
      const edge = j => { const u = -.6 + 1.2 * j / n; return [u, -.42 - .62 * Math.sqrt(Math.max(0, 1 - (u / .6) ** 2)), .06 + .16 * Math.sqrt(Math.max(0, 1 - (u / .62) ** 2))]; };
      for (let j = 0; j < n; j++) { const [u0, h0, o0] = edge(j), [u1, h1, o1] = edge(j + 1), T = (u, o) => E(u, .1, o - .08); K.quad(s, E(u0, h0, o0), E(u1, h1, o1), T(u1, o1), T(u0, o0), 0xa89a74, .95 + .08 * (j % 2)); K.quad(s, E(u0, h0 - .07, o0), E(u1, h1 - .07, o1), E(u1, h1, o1 + .02), E(u0, h0, o0 + .02), 0x4a3a28, 1); } }
    return mesh(s);
  }
  const sm = x => x * x * (3 - 2 * x), clamp = LAND.clamp;
  function rootback(TOP, OAK) {
    const root = new THREE.Group(), J = {}, add = (n, m, x, y, z, par = root) => { const g = new THREE.Group(); g.position.set(x, y, z); g.add(m); par.add(g); J[n] = g; return g; };
    const B = add('body', body(TOP, OAK), 0, 0, 0); add('tree', oak(), OAK.x, TOP - .1, OAK.z, B); add('head', head(), 0, 3.55, 4.1, B); add('lids', lids(), 0, EYE.top, EYE.z - .1, J.head).rotation.x = -.26;
    for (const [n, x, z] of [['legFL', 3.7, 3.3], ['legFR', -3.7, 3.3], ['legBL', 3.7, -3.3], ['legBR', -3.7, -3.3]]) { add(n, leg(z > 0, Math.sign(x)), x, 3.4, z).userData.home = [x, z]; }
    root.userData = { J, drop: 0, headIn: 0, headWant: 0, walkT: 0, blend: 0, actT: 9, blinkT: 2, lid: .24, anim, play(n) { if (n === 'stomp') root.userData.actT = 0; } };
    return root;
  }
  function anim(m, t, moving, dt) {
    const u = m.userData, J = u.J, drop = u.drop; u.blend += ((moving ? 1 : 0) - u.blend) * Math.min(1, dt * 3); u.walkT += dt * 2.9 * u.blend; u.headIn += clamp(u.headWant - u.headIn, -dt / 1.6, dt / 1.6); u.actT += dt;
    const k = u.blend, w = u.walkT, hin = sm(u.headIn), idle = 1 - k, shake = u.actT < 1.8 ? Math.sin(Math.PI * Math.min(1, u.actT / 1.8)) : 0, breath = Math.sin(t * (hin > .5 ? 1.1 : 1.5));
    // the body: a slow heave from side to side as he walks, breathing when he stands; a great shake when he wakes. Small, so Pip's feet stay on the shell
    J.body.position.y = -.05 * k * (1 + Math.cos(w * 2)) + .018 * idle * breath; J.body.rotation.set(.007 * k * Math.sin(w * 2), .012 * k * Math.sin(w), .011 * k * Math.sin(w) + .03 * shake * Math.sin(t * 38)); J.body.scale.set(1, 1 + (hin > .5 ? .008 : .003) * breath * idle, 1);
    // the legs: opposite pairs swing and lift; let down, they fold and spread under the shell, feet still on the ground
    const sy = clamp((3.4 - drop) / 3.4, .34, 1); for (const [n, ph] of [['legFL', 0], ['legBR', 0], ['legFR', Math.PI], ['legBL', Math.PI]]) { const g = J[n], a = w + ph, [x, z] = g.userData.home, f = 1 - sy; g.position.set(x * (1 + f * .16), drop + 3.4 * sy + Math.max(0, Math.sin(a)) * .5 * k, z * (1 + f * .16)); g.rotation.set(-Math.cos(a) * .24 * k, 0, 0); g.scale.set(1 + f * .12, sy, 1 + f * .12); }
    // the head: a slow nod; low when he's let down; drawn in under the rim to sleep
    J.head.position.set(0, 3.55 + Math.max(0, drop - 2.6) * .55 + .05 * breath * idle - .05 * k * Math.sin(w * 2 + .6), 4.1 - 1.55 * hin); J.head.rotation.set(.05 * hin + .025 * Math.sin(t * .8) * idle - .06 * shake, (.1 * Math.sin(t * .43) * idle + .05 * k * Math.sin(w)) * (1 - hin), .06 * shake * Math.sin(t * 30));
    // the lids rest a little way down; now and then he blinks, slowly
    u.blinkT -= dt; if (u.blinkT < -.5) u.blinkT = 2.5 + 3 * Math.abs(Math.sin(t * 7)); const bl = u.blinkT < 0 ? Math.sin(Math.PI * Math.min(1, -u.blinkT / .5)) : 0; J.lids.scale.y = Math.max(.3, hin > .02 ? .3 + .7 * hin : 0, .3 + .7 * bl);
    J.tree.rotation.set(.012 * Math.sin(t * .8) - .01 * k * Math.sin(w * 2 - .6) + .05 * shake * Math.sin(t * 21), 0, .01 * Math.sin(t * .63 + 1) + .014 * k * Math.sin(w - .8) + .05 * shake * Math.sin(t * 17));
  }
  return { rootback };
})();
