/* ======================= levels/forest-kit.js =======================
   The built pieces of Amberfall (Level 4): giant trunks and their crowns, the Great Amber Tree, ring
   platforms, rope bridges, shelf-fungus steps, bramble walls and dens, giant mushrooms, the hollow log, the
   beaver dam and lodge, the ranger's lookout, the burnt gate, leaf piles, light shafts.
   (Old Rootback has his own file: levels/giant-kit.js.) Everything is faceted; wood is made board by board and
   stick by stick from the building blocks below (beam, tube, rope, rock, leaf), which the cave uses too.

   Pieces draw into sinks, one per 144 m area (FORESTKIT.sinks()), so only the areas in view are drawn.
   Textures are laid in world space, [tile, metres per tile], as in cove-kit.js. */
const FORESTKIT = (() => {
  const { quadT, boxT, geo, mat, TILE } = LAND;
  const PLANKX = [TILE.plank, 2], DIRTX = [TILE.dirt, 4];
  const C = {
    bark: 0x8c5a3a, barkD: 0x6a4028, gat: 0xa8503a, fungus: 0xe8883e, fungusT: 0xf6c27a, plank: 0xf0d4b4, rope: 0xb09064,
    amber: [0xf2a432, 0xe27a2a, 0xf7c84a, 0xd65e2a, 0xeeb040], gold: [0xffc93a, 0xffd860, 0xf6b030],
    bramble: 0x5e6e34, thorn: 0xd8c8a0, smash: 0x8a4a2e, den: 0x7a5a3c, cap: 0xd8503a, capT: 0xf08a5a, stem: 0xf0e2c4,
    moss: 0x7c9a48, shell: 0x8a9a5a, leg: 0x7a4a2c, skin: 0x9a9a7a, oak: 0x9cc040, ash: 0x3a3430, char: 0x2e2622,
    stone: 0xb8b0a4, sticks: 0x8a6a44, leaf: [0xf0a040, 0xe07030, 0xf6c050], tower: 0xc8a07a, roof: 0xa86a48, door: 0x3a2418, brass: 0xe0aa3a, beam: 0xb8906c, post: 0xc89a70
  };
  /* ---------------- sinks: one per area (144 m: few draws in a wide view) ---------------- */
  function sinks(area = 144) {
    const m = new Map();
    const at = (x, z) => { const k = Math.floor(x / area) + ',' + Math.floor(z / area); let s = m.get(k); if (!s) m.set(k, s = { P: [], C: [], T: [] }); return s; };
    const meshes = () => [...m.values()].filter(s => s.P.length).map(s => new THREE.Mesh(geo(s.P, s.C, s.T), pieceMat()));
    return { at, meshes, all: m };
  }
  const box = (s, x0, y0, z0, x1, y1, z1, hex, tex, bottom) => boxT(s.P, s.C, s.T, x0, y0, z0, x1, y1, z1, hex, tex, bottom);
  const quad = (s, a, b, c, d, hex, k = 1, tex) => quadT(s.P, s.C, s.T, a, b, c, d, hex, k, tex);
  const _c = new THREE.Color();
  const tri = (s, a, b, c, hex, k = 1) => { _c.set(hex).multiplyScalar(k); s.P.push(a[0], a[1], a[2], b[0], b[1], b[2], c[0], c[1], c[2]); for (let j = 0; j < 3; j++) { s.C.push(_c.r, _c.g, _c.b); s.T.push(-1, 0, 0); } };
  /* one material for every built piece: LAND.mat, with his plank painting's fierce orange calmed to honey brown */
  let PM = null;
  function pieceMat() {
    if (PM) return PM; PM = mat({ grain: 3, tex: true }); const was = PM.onBeforeCompile;
    PM.onBeforeCompile = sh => { was(sh); sh.fragmentShader = sh.fragmentShader.replace('if (t > 14.5) {', 'if (t > 4.5 && t < 5.5) { vec3 d = tx / max(av, vec3(.02)); d = mix(vec3(dot(d, vec3(.45, .45, .1))), d, .3); av = vec3(.46, .265, .13); tx = av * mix(vec3(1.), d, .55); }\n  if (t > 7.5 && t < 8.5) { vec3 d = tx / max(av, vec3(.02)); d = mix(vec3(dot(d, vec3(.45, .45, .1))), d, .35); av = vec3(.5, .22, .1); tx = av * d; }\n  if (t > 13.5 && t < 14.5) { vec3 g = tx / max(av, vec3(.02)); av = vec3(.40, .365, .41); tx = av * mix(vec3(1.), g, .75); }\n  if (t > 14.5) {'); };
    PM.customProgramCacheKey = () => 'forestpiece'; return PM;
  }
  const P = (cx, cz, a, r, y) => [cx + Math.cos(a) * r, y, cz + Math.sin(a) * r];
  const rnd = (a, b) => LAND.h1(a * 1.37 + 3.1, b * 2.11 + 7.7);

  /* a prism of n sides round (cx, cz), radius r0 at y0 and r1 at y1, with a cap on top */
  function prism(s, cx, cz, r0, r1, y0, y1, n, hex, tex, cap = true, rot = 0) {
    for (let j = 0; j < n; j++) {
      const a0 = rot + j / n * Math.PI * 2, a1 = rot + (j + 1) / n * Math.PI * 2, k = .84 + .16 * Math.cos(a0 + .6);
      quad(s, P(cx, cz, a1, r0, y0), P(cx, cz, a0, r0, y0), P(cx, cz, a0, r1, y1), P(cx, cz, a1, r1, y1), hex, k, tex);
      if (cap) tri(s, [cx, y1, cz], P(cx, cz, a1, r1, y1), P(cx, cz, a0, r1, y1), hex, 1.04);
    }
  }
  /* part of a flat ring (an annulus) between angles a0 and a1 (radians), top at y, `th` thick, with its outer rim and underside */
  function annulus(s, cx, cz, r0, r1, a0, a1, y, th, hex, tex, inner = false) {
    const n = Math.max(1, Math.ceil(Math.abs(a1 - a0) / (Math.PI / 10)));
    for (let j = 0; j < n; j++) {
      const b0 = a0 + (a1 - a0) * j / n, b1 = a0 + (a1 - a0) * (j + 1) / n, lo = Math.min(b0, b1), hi = Math.max(b0, b1);
      quad(s, P(cx, cz, lo, r0, y), P(cx, cz, hi, r0, y), P(cx, cz, hi, r1, y), P(cx, cz, lo, r1, y), hex, 1.04, tex);                       // top
      quad(s, P(cx, cz, hi, r0, y - th), P(cx, cz, lo, r0, y - th), P(cx, cz, lo, r1, y - th), P(cx, cz, hi, r1, y - th), hex, .7, tex);    // underside
      quad(s, P(cx, cz, hi, r1, y - th), P(cx, cz, lo, r1, y - th), P(cx, cz, lo, r1, y), P(cx, cz, hi, r1, y), hex, .86, tex);             // outer rim
      if (inner) quad(s, P(cx, cz, lo, r0, y - th), P(cx, cz, hi, r0, y - th), P(cx, cz, hi, r0, y), P(cx, cz, lo, r0, y), hex, .8, tex);
    }
  }
  /* a box laid along a line from p0 to p1 ([x, z]), w wide, its top at y0 at p0 and y1 at p1, `th` thick */
  function obox(s, p0, p1, w, y0, y1, th, hex, tex) {
    const dx = p1[0] - p0[0], dz = p1[1] - p0[1], len = Math.hypot(dx, dz) || 1, nx = -dz / len * w / 2, nz = dx / len * w / 2;
    const a0 = [p0[0] - nx, p0[1] - nz], b0 = [p0[0] + nx, p0[1] + nz], a1 = [p1[0] - nx, p1[1] - nz], b1 = [p1[0] + nx, p1[1] + nz];
    const v = (q, y) => [q[0], y, q[1]];
    quad(s, v(a0, y0), v(b0, y0), v(b1, y1), v(a1, y1), hex, 1.04, tex);                                   // top
    quad(s, v(b0, y0 - th), v(a0, y0 - th), v(a1, y1 - th), v(b1, y1 - th), hex, .72, tex);               // bottom
    quad(s, v(b0, y0 - th), v(b1, y1 - th), v(b1, y1), v(b0, y0), hex, .9, tex);                           // side b
    quad(s, v(a1, y1 - th), v(a0, y0 - th), v(a0, y0), v(a1, y1), hex, .86, tex);                          // side a
    quad(s, v(b1, y1 - th), v(a1, y1 - th), v(a1, y1), v(b1, y1), hex, .92, tex);                          // end p1
    quad(s, v(a0, y0 - th), v(b0, y0 - th), v(b0, y0), v(a0, y0), hex, .88, tex);                         // end p0
  }


  /* ---------------- building blocks ---------------- */
  const vadd = (a, b, k = 1) => [a[0] + b[0] * k, a[1] + b[1] * k, a[2] + b[2] * k], vsub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
  const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
  const unit = a => { const l = Math.hypot(a[0], a[1], a[2]) || 1; return [a[0] / l, a[1] / l, a[2] / l]; }, mixv = (a, b, t) => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t];
  const _m = new THREE.Color(), mixHex = (a, b, t) => { _c.set(a); _m.set(b); return _c.lerp(_m, t).getHex(); };
  // a triangle or a four-cornered face with its own place on a picture (tile -1: plain colour)
  function triUV(s, a, b, c, hex, k, tile, ua, ub, uc) { _c.set(hex).multiplyScalar(k); s.P.push(...a, ...b, ...c); for (const u of [ua, ub, uc]) { s.C.push(_c.r, _c.g, _c.b); s.T.push(tile, u[0], u[1]); } }
  function quadUV(s, a, b, c, d, hex, k, tile, ua, ub, uc, ud) { triUV(s, a, b, c, hex, k, tile, ua, ub, uc); triUV(s, a, c, d, hex, k, tile, ua, uc, ud); }
  const U0 = [0, 0];
  /* one board or timber from p0 to p1, w wide and h thick, grain along it (each takes its own plank of his painting).
     o: { up (which way its flat face looks), tile (-1 = plain), end (the colour of the sawn ends), k (brightness) } */
  function beam(s, p0, p1, w, h, hex, o = {}) {
    const d = vsub(p1, p0), L = Math.hypot(...d) || 1, t = unit(d); let up = o.up || (Math.abs(t[1]) > .9 ? [0, 0, 1] : [0, 1, 0]); const sd = unit(cross(t, up)); up = cross(sd, t);
    const q = rnd(p0[0] * 3 + p1[2], p0[2] * 5 + p1[1]), row = Math.floor(q * 8), tile = o.tile ?? TILE.plank, v0 = (row + .12) / 8, v1 = (row + .88) / 8, u0 = q * 7, u1 = u0 + L / 2.4, K = (o.k || 1) * (.9 + .2 * rnd(q * 91, p0[0]));
    const c = (p, a, b) => [p[0] + sd[0] * a * w / 2 + up[0] * b * h / 2, p[1] + sd[1] * a * w / 2 + up[1] * b * h / 2, p[2] + sd[2] * a * w / 2 + up[2] * b * h / 2];
    const A = [c(p0, -1, 1), c(p0, 1, 1), c(p0, 1, -1), c(p0, -1, -1)], B = [c(p1, -1, 1), c(p1, 1, 1), c(p1, 1, -1), c(p1, -1, -1)];
    for (let j = 0; j < 4; j++) { const m = (j + 1) % 4; quadUV(s, A[j], A[m], B[m], B[j], hex, K * [1.06, .92, .74, .86][j], tile, [u0, v0], [u0, v1], [u1, v1], [u1, v0]); }
    const e = o.end || 0xd8b888; quadUV(s, B[0], B[1], B[2], B[3], e, K * .95, -1, U0, U0, U0, U0); quadUV(s, A[3], A[2], A[1], A[0], e, K * .88, -1, U0, U0, U0, U0);
  }
  /* a faceted tube along points in space: a root, a log, a leg, a stick, a rope. r is a number, a list (one per point) or a
     function of 0..1. o: { n (sides), tile, S (metres per tile), jit (knocked about), capA, capB (sawn-end colour), flat (k: squash across), vary, seed, shape (j, k) => radius factor } */
  function tube(s, pts, r, n, hex, o = {}) {
    const N = pts.length, R = k => typeof r === 'function' ? r(k / (N - 1)) : Array.isArray(r) ? r[k] : r, tile = o.tile ?? -1, S = o.S || 4, sd0 = o.seed ?? pts[0][0] * 1.3 + pts[0][2] * 2.1, jit = o.jit ?? .1, vary = o.vary ?? .16;
    let side = null, along = 0; const rings = [], us = [];
    for (let k = 0; k < N; k++) {
      const t = unit(vsub(pts[Math.min(N - 1, k + 1)], pts[Math.max(0, k - 1)]));
      if (!side) side = unit(cross(t, Math.abs(t[1]) > .85 ? [0, 0, 1] : [0, 1, 0])); side = unit(vadd(side, t, -dot(side, t))); const up = cross(t, side), rr = R(k);
      if (k) along += Math.hypot(...vsub(pts[k], pts[k - 1])); us.push(along / S);
      rings.push(Array.from({ length: n }, (_, j) => { const a = j / n * 6.28319 + (o.turn || 0), f = rr * (1 + (rnd(j * 3 + sd0, k * 5 + sd0) - .5) * 2 * jit) * (o.shape ? o.shape(j, k) : 1), ca = Math.cos(a) * f, sa = Math.sin(a) * f * (o.flat || 1); let y = pts[k][1] + side[1] * ca + up[1] * sa; if (o.top) y = Math.min(y, o.top(k)); return [pts[k][0] + side[0] * ca + up[0] * sa, y, pts[k][2] + side[2] * ca + up[2] * sa]; }));
    }
    const round = Math.max(1, Math.round(6.28 * R(0) / S));
    for (let k = 0; k < N - 1; k++) for (let j = 0; j < n; j++) { const m = (j + 1) % n, h = Array.isArray(hex) ? hex[k % hex.length] : hex, v = 1 - vary / 2 + vary * rnd(j + sd0, k * 3 + 1), q = [rings[k][j], rings[k][m], rings[k + 1][m], rings[k + 1][j]], a0 = j / n * round, a1 = (j + 1) / n * round;
      if (o.inside) quadUV(s, q[3], q[2], q[1], q[0], h, v, tile, [a0, us[k + 1]], [a1, us[k + 1]], [a1, us[k]], [a0, us[k]]); else quadUV(s, q[0], q[1], q[2], q[3], h, v, tile, [a0, us[k]], [a1, us[k]], [a1, us[k + 1]], [a0, us[k + 1]]); }
    const cap = (ring, c, col, flip) => { for (let j = 0; j < n; j++) { const a = ring[j], b = ring[(j + 1) % n]; if (o.rings) { const a1 = mixv(c, a, .86), b1 = mixv(c, b, .86), a2 = mixv(c, a, .5), b2 = mixv(c, b, .5); const f = (p, q, x, h, k) => flip ? tri(s, p, x, q, h, k) : tri(s, p, q, x, h, k);
        f(a, b, b1, Array.isArray(hex) ? hex[0] : hex, .8); f(a, b1, a1, Array.isArray(hex) ? hex[0] : hex, .8); f(a1, b1, b2, col, .92 + .1 * (j % 2)); f(a1, b2, a2, col, .92 + .1 * (j % 2)); f(a2, b2, c, col, 1.1); }
      else if (flip) tri(s, c, b, a, col, .95 + .1 * (j % 2)); else tri(s, c, a, b, col, .95 + .1 * (j % 2)); } };
    if (o.capA) cap(rings[0], pts[0], o.capA, true); if (o.capB) cap(rings[N - 1], pts[N - 1], o.capB, false);
    return rings;
  }
  const line3 = (a, b, n, bend = 0) => Array.from({ length: n + 1 }, (_, k) => { const p = mixv(a, b, k / n); p[1] += bend * Math.sin(Math.PI * k / n); return p; });
  // a hanging rope from a to b, sagging in the middle; light and dark turns, like twisted cord
  const rope = (s, a, b, sag, r = .07, seg = 6) => tube(s, line3(a, b, seg, -sag), r, 4, [0xc8a878, 0xa88858], { jit: .06, vary: .08 });
  /* a stone, a clod, a lump: a ball of facets knocked out of shape, wearing one of his paintings laid flat on it */
  function rock(s, x, y, z, rx, ry, rz, hex, tex, seed = 1, o = {}) {
    const v = ([a, b, c]) => { const m = .84 + .3 * rnd(Math.round(a * 9) + seed * 7, Math.round(b * 9) * 3 + Math.round(c * 9)); let py = b * ry * m; if (o.top !== undefined) py = Math.min(py, o.top); return [x + a * rx * m, y + py, z + c * rz * m]; };
    ICOS[o.fine ?? 1].forEach((t, i) => { const A = v(t[0]), B = v(t[1]), D = v(t[2]), n = unit(cross(vsub(B, A), vsub(D, A))), k = .78 + .26 * (n[1] * .5 + .5) + .12 * rnd(i, seed); if (o.half && Math.max(A[1], B[1], D[1]) < y - .3) return;
      const c = o.moss && n[1] > (o.mossAt ?? .55) ? o.moss : hex; if (!tex) { tri(s, A, B, D, c, k); return; }
      const [tile, S] = tex, uv = p => Math.abs(n[1]) > .6 ? [p[0] / S, -p[2] / S] : Math.abs(n[0]) > Math.abs(n[2]) ? [p[2] / S, p[1] / S] : [p[0] / S, p[1] / S]; triUV(s, A, B, D, c, k, c === hex ? tile : -1, uv(A), uv(B), uv(D)); });
  }
  /* one leaf lying about: at c, pointing along angle `yaw`, tipped by `tip`, L long. Folded along its middle, so it catches the light */
  function leaf(s, c, yaw, tip, L, hex, k = 1, w = .42) {
    const d = [Math.cos(yaw) * Math.cos(tip), Math.sin(tip), Math.sin(yaw) * Math.cos(tip)], e = [-Math.sin(yaw), 0, Math.cos(yaw)], a = vadd(c, d, -L / 2), b = vadd(c, d, L / 2), m = vadd(c, d, -.05 * L), l = vadd(vadd(m, e, L * w), [0, 1, 0], .09 * L), r = vadd(vadd(m, e, -L * w), [0, 1, 0], .09 * L);
    tri(s, a, l, b, hex, k * 1.05); tri(s, a, b, r, hex, k * .9);
  }
  /* a floor of boards over a rectangle, laid across its short side, each a little its own length and height; two bearers under it */
  function boards(s, x0, z0, x1, z1, y, hex = C.plank, o = {}) {
    const alongX = o.along ? o.along === 'x' : x1 - x0 >= z1 - z0, a0 = alongX ? x0 : z0, a1 = alongX ? x1 : z1, b0 = alongX ? z0 : x0, b1 = alongX ? z1 : x1, n = Math.max(2, Math.round((a1 - a0) / (o.w || .62))), w = (a1 - a0) / n;
    for (let j = 0; j < n; j++) { const a = a0 + (j + .5) * w, r = rnd(a, b0 + j), e0 = b0 - .02 - .22 * rnd(j, a), e1 = b1 + .02 + .22 * rnd(a, j + 3), yy = y - .07 + (r - .5) * .03, t = (r - .5) * .06; beam(s, alongX ? [a - t, yy, e0] : [e0, yy, a - t], alongX ? [a + t, yy, e1] : [e1, yy, a + t], w - .05, .14, hex, { up: [0, 1, 0], k: .92 + .16 * r }); }
    if (o.under !== false) for (const f of [.16, .84]) { const b = b0 + (b1 - b0) * f; beam(s, alongX ? [a0 + .1, y - .28, b] : [b, y - .28, a0 + .1], alongX ? [a1 - .1, y - .28, b] : [b, y - .28, a1 - .1], .26, .28, C.barkD); }
  }

  /* ---------------- trees ---------------- */
  const BARKX = [TILE.bark, 5.5];
  /* a trunk with bark: ridges and hollows running up it, knocked about a little at every ring so no two sides are alike.
     r0 at y0 to r1 at y1; the ridges stay close to that radius, so platforms and steps still meet it */
  function bark(s, cx, cz, r0, r1, y0, y1, ridges, hex, rot = 0, cap = false, deep = .07) {
    const n = ridges * 2, H = Math.max(1, Math.round((y1 - y0) / Math.max(3, r0 * .9))), pt = (j, k) => { j = (j + n) % n; const t = k / H, r = (r0 + (r1 - r0) * t) * (1 + (j % 2 ? -deep : deep * .55) + (rnd(j * 3 + rot, k + cx) - .5) * deep * .8), a = rot + (j + (rnd(j, k * 7 + cz) - .5) * .45) / n * Math.PI * 2; return [cx + Math.cos(a) * r, y0 + (y1 - y0) * t, cz + Math.sin(a) * r]; };
    for (let k = 0; k < H; k++) for (let j = 0; j < n; j++) { const a = pt(j + 1, k), b = pt(j, k), c = pt(j, k + 1), d = pt(j + 1, k + 1), v = (j % 2 ? .98 : .84) + .16 * rnd(j, k + rot);
      quad(s, a, b, c, d, hex, v, BARKX); }
    if (cap) for (let j = 0; j < n; j++) tri(s, [cx, y1 + .1, cz], pt(j + 1, H), pt(j, H), 0xc89a6a, .95 + .1 * (j % 2));
  }
  // a root: a buttress that leaves the trunk high and thin and runs out along the ground, sinking in
  function root(s, cx, cz, a, r, len, floor, hex, w = 1) {
    const N = 5, ring = k => { const t = k / N, d = r * .82 + len * t, aa = a + Math.sin(t * 3 + a * 5) * .14, h = (1 - t) * (1 - t) * r * .95 + .5 * (1 - t) - .25 * t, ww = (1.15 - .85 * t) * w, x = cx + Math.cos(aa) * d, z = cz + Math.sin(aa) * d, tx = -Math.sin(aa), tz = Math.cos(aa); return [[x - tx * ww, floor - .5, z - tz * ww], [x - tx * ww * .3, floor + h, z - tz * ww * .3], [x + tx * ww * .35, floor + h * .94, z + tz * ww * .35], [x + tx * ww, floor - .5, z + tz * ww]]; };
    for (let k = 0; k < N; k++) { const A = ring(k), B = ring(k + 1); quad(s, A[1], A[2], B[2], B[1], hex, 1.12, BARKX); quad(s, A[0], A[1], B[1], B[0], hex, .86, BARKX); quad(s, A[2], A[3], B[3], B[2], hex, .94, BARKX); }
  }
  /* a mass of leaves: a lumpy faceted ball in two or three neighbouring colours, bright on top and deep below, with loose
     leaves standing off it */
  const ICOS = [0, 1].map(dt => { const g = new THREE.IcosahedronGeometry(1, dt), p = g.toNonIndexed().attributes.position, o = []; for (let i = 0; i < p.count; i += 3) o.push([0, 1, 2].map(k => [p.getX(i + k), p.getY(i + k), p.getZ(i + k)])); return o; });
  function clump(s, x, y, z, rx, ry, rz, cols, seed, leaves = 26, fine = 1) {
    const v = ([a, b, c]) => { const m = .82 + .36 * rnd(Math.round(a * 50) + seed, Math.round(b * 50) + Math.round(c * 50) * 3); return [x + a * rx * m, y + b * ry * m, z + c * rz * m]; };
    ICOS[fine].forEach((t, i) => { const ny = (t[0][1] + t[1][1] + t[2][1]) / 3, h = rnd(i, seed); tri(s, v(t[0]), v(t[1]), v(t[2]), cols[(seed + (h > .72 ? 1 : 0)) % cols.length], .7 + .34 * (ny * .5 + .5) + .14 * h); });
    for (let j = 0; j < leaves; j++) { const yy = 1 - (j + .5) / leaves * 1.7, a = j * 2.39996 + seed, r = Math.sqrt(Math.max(0, 1 - yy * yy)), o = [Math.cos(a) * r, yy, Math.sin(a) * r], c = [x + o[0] * rx * .98, y + o[1] * ry * .98, z + o[2] * rz * .98], q = rnd(j, seed) * 6.28, t = [-Math.sin(a), 0, Math.cos(a)], u = [o[1] * t[2], o[2] * t[0] - o[0] * t[2], -o[1] * t[0]], L = .55 + .5 * rnd(seed, j), w = L * .42,
      d = [0, 1, 2].map(i => t[i] * Math.cos(q) + u[i] * Math.sin(q)), e = [0, 1, 2].map(i => u[i] * Math.cos(q) - t[i] * Math.sin(q)), P0 = [0, 1, 2].map(i => c[i] - d[i] * L), P1 = [0, 1, 2].map(i => c[i] + e[i] * w + o[i] * .3), P2 = [0, 1, 2].map(i => c[i] + d[i] * L + o[i] * .22), P3 = [0, 1, 2].map(i => c[i] - e[i] * w + o[i] * .3), col = cols[(j + seed) % cols.length], k = .86 + .3 * (yy * .5 + .5);
      tri(s, P0, P1, P2, col, k * 1.06); tri(s, P0, P2, P3, col, k * .9); }
  }
  /* a crown of amber leaf blocks round (cx, cz), radius R, between heights y0 and y1 (blocks stay inside that range).
     o: { cols, hole (keep the middle clear), size (block size, as a share of R), clear(x0, z0, x1, z1, y0, y1): true = leave this block out } */
  function crown(s, cx, cz, R, y0, y1, seed, o = {}) {
    const cols = o.cols || C.amber, n = Math.round(R * (o.dense || 1.8)), k0 = o.size || .15;
    for (let j = 0; j < n; j++) {
      const a = rnd(seed, j) * Math.PI * 2, r = o.hole ? o.hole + rnd(j, seed) * (R - o.hole) : Math.sqrt(rnd(j, seed)) * R * .85;
      const sz = R * (k0 + rnd(j + 7, seed) * k0 * .9), hy = sz * .55, y = Math.min(y1 - hy, y0 + hy + rnd(seed + 3, j) * Math.max(0, y1 - y0 - 2 * hy));
      const x = cx + Math.cos(a) * r, z = cz + Math.sin(a) * r;
      if (o.clear && o.clear(x - sz, z - sz, x + sz, z + sz, y - hy, y + hy)) continue;
      clump(s, x, y, z, sz * 1.12, hy * 1.12, sz * 1.12, cols, j + Math.round(seed), sz > 2 ? 19 : 9, sz > 2 ? 1 : 0);
    }
  }
  // a colossal trunk "as wide as a house": a flared root base, the trunk, a few roots, and an amber crown
  function trunk(s, t, floor, clear) {
    const top = t.top ?? floor + 44 + rnd(t.x, t.z) * 10, r = t.r, n = 10;
    const fl = t.flare ?? 1.45;                       // a trunk with stairs round it keeps its foot slim, so the first steps show
    const turn = rnd(t.x, 1); bark(s, t.x, t.z, r * fl, r * 1.02, floor - 1, floor + 5.1, n - 2, 0xc08a62, turn, false, .09);
    bark(s, t.x, t.z, r * 1.02, r * .86, floor + 4.2, top, n - 2, t.col || 0xcf9a70, turn, true, .07);
    if (!t.stairs) for (let j = 0; j < 6; j++) root(s, t.x, t.z, j / 6 * Math.PI * 2 + rnd(t.z, j) * .7, r * 1.15, r * (.55 + .5 * rnd(j, t.x)), floor, 0xb98058, .8 + r * .1);
    // boughs reaching up into the leaves
    if (!t.bare) for (let j = 0; j < 5; j++) { const a = j / 5 * Math.PI * 2 + turn, y = top - 9 + rnd(j, t.z) * 3, R = r * 1.7; const q = (d, h) => [t.x + Math.cos(a + h * .02) * d, h, t.z + Math.sin(a + h * .02) * d]; tube(s, [q(r * .6, y - 1.5), q(r * 1.1, y + .6), q(R * .95, y + 3.4), q(R * 1.1, y + 6)], [r * .26, r * .19, r * .13, r * .05], 7, 0xb98058, { tile: TILE.bark, S: 5 }); }
    // where the walkways keep the leaves away, a bushy head on the trunk itself, and a skirt of leaves under the ring
    if (t.head) { for (let j = 0; j < 8; j++) { const a = j * 2.39996 + turn, d = j ? 3.2 + 2.4 * rnd(j, t.x) : 0, sz = 2.7 + 1.1 * rnd(t.z, j); clump(s, t.x + Math.cos(a) * d, top + (j ? .4 + 1.6 * rnd(j, 3) : 3), t.z + Math.sin(a) * d, sz, sz * .68, sz, C.amber, j * 3 + 1, 30, 1); } crown(s, t.x, t.z, r * 2.5, t.head - 9, t.head - 2, t.x + 5, { clear, hole: r + 1.5, dense: 1.1 }); }
    if (!t.bare) crown(s, t.x, t.z, r * 2.4, top - 6, top + 6, t.x + t.z, { clear });
    if (t.pale) box(s, t.x - r * .9 - .2, floor + 1, t.z - 1.5, t.x - r * .9 + .3, floor + 4.5, t.z + 1.5, 0xe8c8a4);   // the paler patch (secret 3)
  }
  // boards laid like the spokes of a wheel, between angles a0 and a1 (radians), each its own plank; yAt(u) is their height along the way
  function spokes(s, cx, cz, r0, r1, a0, a1, n, yAt, hex = C.plank, th = .16) {
    for (let j = 0; j < n; j++) {
      const u0 = j / n, u1 = (j + 1) / n, y = yAt((u0 + u1) / 2) - .02 - .03 * rnd(j, cx), g = .035 / r1; let b0 = a0 + (a1 - a0) * u0, b1 = a0 + (a1 - a0) * u1; if (b0 > b1) [b0, b1] = [b1, b0]; b0 += g; b1 -= g;
      const o = r1 + (rnd(j, cz) - .3) * .3, row = Math.floor(rnd(j * 7, cx) * 8), v0 = (row + .12) / 8, v1 = (row + .88) / 8, U = rnd(j, 5), u = (r1 - r0) / 2.4, k = .9 + .2 * rnd(cz, j), T = [[U, v0], [U, v1], [U + u, v1], [U + u, v0]];
      const A = P(cx, cz, b0, r0, y), B = P(cx, cz, b1, r0, y), D = P(cx, cz, b1, o, y), E = P(cx, cz, b0, o, y), dn = p => [p[0], p[1] - th, p[2]];
      quadUV(s, A, B, D, E, hex, k * 1.06, TILE.plank, ...T); quadUV(s, dn(B), dn(A), dn(E), dn(D), hex, k * .7, TILE.plank, ...T);
      quadUV(s, dn(D), dn(E), E, D, 0xd8b888, k * .9, -1, U0, U0, U0, U0); quadUV(s, dn(E), dn(A), A, E, hex, k * .8, TILE.plank, ...T); quadUV(s, dn(B), dn(D), D, B, hex, k * .86, TILE.plank, ...T);
    }
  }
  /* a rope rail round part of a ring: posts and two sagging ropes. open: [[angle in degrees, half its width], ...] where people come and go */
  function railing(s, cx, cz, r, y, n, open = [], h = 1.15) {
    const shut = a => !open.some(([b, w]) => Math.abs(((a - b) % 360 + 540) % 360 - 180) < w), at = j => { const a = j / n * 360; return [a, P(cx, cz, a * Math.PI / 180, r, y)]; };
    for (let j = 0; j < n; j++) { const [a, p] = at(j), [b, q] = at(j + 1); if (!shut(a)) continue; const top = h + .12 + .1 * rnd(j, cx);
      tube(s, [vadd(p, [0, -.5, 0]), vadd(p, [0, top, 0])], [.14, .11], 6, C.post, { capB: 0xe0c090, jit: .08 }); tube(s, [vadd(p, [0, h - .2, 0]), vadd(p, [0, h + .02, 0])], .17, 6, C.rope, { jit: .05 });
      if (!shut(b) || !shut((a + b) / 2)) continue; for (const [f, sg] of [[.94, .16], [.5, .2]]) rope(s, vadd(p, [0, h * f, 0]), vadd(q, [0, h * f, 0]), sg, .055, 4); }
  }
  // a ring platform round a trunk: boards like spokes, braces to the bark underneath, a rope rail with gaps for the bridges
  function ringDeck(s, cx, cz, r0, r1, y, open = []) {
    spokes(s, cx, cz, r0 - .5, r1, 0, Math.PI * 2, Math.round(r1 * 6), () => y);
    for (let j = 0; j < 10; j++) { const a = (j + .5) / 10 * Math.PI * 2, d = [Math.cos(a), 0, Math.sin(a)], q = (r, h) => [cx + d[0] * r, y + h, cz + d[2] * r]; beam(s, q(r0 - .6, -.36), q(r1 - .25, -.36), .34, .36, C.beam); beam(s, q(r0 - .3, -3), q(r1 - .7, -.5), .3, .34, C.beam); }
    railing(s, cx, cz, r1 - .22, y, Math.round(r1 * 1.7), open);
  }
  // a rope bridge from a to b ([x, z]); hAt(t) is its walking height (UPPER.line). Boards on two carrying ropes, hand ropes, posts at the ends
  function ropeBridge(s, a, b, hAt, w = 3.2) {
    const dx = b[0] - a[0], dz = b[1] - a[1], len = Math.hypot(dx, dz), n = Math.max(2, Math.round(len / .74)), nx = -dz / len, nz = dx / len, at = (t, o, h) => [a[0] + dx * t + nx * o, hAt(t) + h, a[1] + dz * t + nz * o];
    for (let j = 0; j < n; j++) { const t = (j + .5) / n, r = rnd(j, a[0]), q = rnd(b[1], j), e = (r - .5) * .1 / len, y = -.07 + (q - .5) * .03; beam(s, at(t - e, -w / 2 - .12 * q, y), at(t + e, w / 2 + .12 * r, y), len / n * .86, .12, C.plank, { k: .9 + .2 * q }); }
    const m = Math.max(3, Math.round(len / 3.2));
    for (const side of [-1, 1]) { const o = side * (w / 2 + .04), pts = h => Array.from({ length: m + 1 }, (_, k) => at(k / m, o, h));
      tube(s, pts(-.2), .1, 4, [0xb89868, 0x98784c], { jit: .05 }); tube(s, Array.from({ length: m * 2 + 1 }, (_, k) => at(k / m / 2, o, 1.08 - (k % 2) * .07)), .075, 4, [0xc8a878, 0xa88858], { jit: .05 });
      for (let k = 1; k < m * 2; k++) { const t = k / m / 2; tube(s, [at(t, o, -.18), at(t, o, 1.05)], .035, 3, C.rope, { jit: 0 }); }
      for (const t of [0, 1]) { tube(s, [at(t, o, -.9), at(t, o, 1.55)], [.24, .19], 7, C.post, { capB: 0xe0c090, tile: TILE.bark, S: 2 }); tube(s, [at(t, o, .86), at(t, o, 1.24)], .27, 7, [0xc8a878, 0xa88858], { jit: .03 }); } }
  }
  /* shelf-fungus steps round a trunk: one shelf per step of the spiral. hAt(u), a0 and sweep in degrees, as UPPER.spiral.
     Each shelf: a cream lip, bands of orange, dark by the bark, pale gills and a thick foot underneath */
  function fungusSteps(s, cx, cz, r0, r1, a0, sweep, hAt, n) {
    for (let j = 0; j < n; j++) {
      const u0 = j / n, u1 = (j + 1) / n; let b0 = (a0 + sweep * u0) * Math.PI / 180, b1 = (a0 + sweep * u1) * Math.PI / 180; if (b0 > b1) [b0, b1] = [b1, b0];
      const y = hAt((u0 + u1) / 2), wob = (b1 - b0) * .1, M = 5, R = r1 + .35 + .35 * rnd(j, cx), hue = j % 3, cols = [[0xa8562a, 0xb8602c, 0x9c4c24][hue], [0xd87a34, 0xe08a3a, 0xc86a30][hue], [0xf0a850, 0xf4b45c, 0xe89a48][hue], 0xfbe6bc];
      const rr = [r0 - .5, r0 + (R - r0) * .42, r0 + (R - r0) * .74, r0 + (R - r0) * .93, R], ang = k => b0 - wob + (b1 - b0 + wob * 2) * k / M, bow = k => 1 - .5 * Math.pow(Math.abs(k / M - .5) * 2, 3);
      const pt = (i, k, h = 0) => { const f = i ? r0 + (rr[i] - r0) * (i > 1 ? bow(k) * .35 + .65 : 1) + (i > 2 ? (rnd(j * 5 + k, i) - .5) * .16 : 0) : rr[0]; return P(cx, cz, ang(k), f, y + h); };
      for (let k = 0; k < M; k++) { for (let i = 0; i < 4; i++) { const h0 = i ? 0 : .03, h1 = i === 3 ? -.14 : 0; quad(s, pt(i, k, h0), pt(i, k + 1, h0), pt(i + 1, k + 1, h1), pt(i + 1, k, h1), cols[i], .98 + .1 * rnd(k, i + j)); }
        quad(s, pt(4, k + 1, -.42), pt(4, k, -.42), pt(4, k, -.14), pt(4, k + 1, -.14), 0xf4d8a4, .92); quad(s, pt(0, k + 1, -1.9), pt(0, k, -1.9), pt(4, k, -.42), pt(4, k + 1, -.42), k % 2 ? 0xe8cfa0 : 0xd4b480, .74); }
    }
  }
  /* an open doorway in the bark: a frame of oak blocks in an arch, the dark inside, a door of boards standing open, a small
     lamp over it. a: the way it faces (radians); w: half its width; leaf: false for a plain hollow */
  function doorway(s, x, z, R, a, y, w = 1.55, h = 3.7, leaf = true) {
    const o = [Math.cos(a), 0, Math.sin(a)], t = [-Math.sin(a), 0, Math.cos(a)], at = (u, v, d) => [x + o[0] * (R + d) + t[0] * u, y + v, z + o[2] * (R + d) + t[2] * u], N = 9;
    const arch = (r, j) => { const spring = h - w; if (j <= 2) return [-(w + r), spring * j / 2]; if (j >= N) return [w + r, spring * (N + 2 - j) / 2]; const q = Math.PI * (1 - (j - 2) / (N - 2)); return [Math.cos(q) * (w + r), spring + Math.sin(q) * (w + r)]; };
    for (let j = 0; j < N + 2; j++) { const p = arch(0, j), q = arch(0, j + 1), P2 = arch(.42, j), Q = arch(.42, j + 1), k = .9 + .2 * rnd(j, a * 7), d = .62 + .12 * rnd(j, 3), c = leaf ? 0xb07a4a : 0xd89048;
      tri(s, at(0, h * .45, .3), at(p[0], p[1], .3), at(q[0], q[1], .3), 0x1c100a, 1);                         // the dark inside
      const A = at(...p, d), B = at(...q, d), D = at(...Q, d), E = at(...P2, d); quadUV(s, B, A, E, D, c, k, TILE.bark, [0, 0], [.3, 0], [.3, .2], [0, .2]);
      quad(s, at(...p, 0), A, B, at(...q, 0), c, .62 * k); quad(s, E, at(...P2, -.6), at(...Q, -.6), D, c, .8 * k); }
    tri(s, at(0, h * .45, .3), at(w, 0, .3), at(-w, 0, .3), 0x1c100a, 1);
    if (!leaf) return;
    { const hx = w + .1, ca = Math.cos(2.35), sa = Math.sin(2.35), L = (u, v, d = 0) => at(hx - u * ca - d * sa, v, .62 + u * sa - d * ca); const nb = 5, W2 = w * 2 - .3;
      for (let j = 0; j < nb; j++) { const u = (j + .5) / nb * W2, top = h - .25 - Math.pow(Math.abs(j - 2) / 2, 2) * .7; beam(s, L(u, .06), L(u, top), W2 / nb - .04, .14, 0xc08a58, { up: vsub(L(0, 0, 1), L(0, 0, 0)) }); }
      for (const v of [.75, 2.2]) beam(s, L(-.05, v, .1), L(W2 - .2, v, .1), .22, .06, 0x4a4650, { tile: -1, up: vsub(L(0, 0, 1), L(0, 0, 0)), end: 0x4a4650 }); }
    { const q = at(0, h + .95, .95); rope(s, at(0, h + 1.5, .2), q, 0, .05, 2); rock(s, q[0], q[1] - .3, q[2], .26, .34, .26, 0xffe2a0, null, 5, { fine: 0 }); LAND.glow(q[0], q[1] - .3, q[2], 4.5, 0xffc070, 1.2, .8); tube(s, [[q[0], q[1] - .02, q[2]], [q[0], q[1] + .16, q[2]]], [.3, .08], 6, 0x6a4a30, { jit: 0, capB: 0x6a4a30 }); }
  }
  // the Great Amber Tree: a red-bark trunk to the crown deck, doors, the hollow's ramp inside (seen through the dither), a gold crown round the deck
  function greatTree(s, T, clear) {
    const { x, z, r, floor, crownY } = T;
    bark(s, x, z, r * 1.07, r * 1.01, floor - 1, floor + 5.6, 13, 0xd08868, .1, false, .045);
    bark(s, x, z, r * 1.01, r * .97, floor + 4.7, crownY - 1.2, 13, 0xe09a78, .1, false, .04);
    for (let j = 0; j < 8; j++) { const a = j / 8 * Math.PI * 2 + .2; root(s, x, z, a, r * 1.16, 3.2, floor, 0xc07a5c, 1.5); }
    for (const d of T.doors) doorway(s, x, z, r + .55, d.a * Math.PI / 180, d.y);
    // the crown deck: long boards cut to a circle, beams under it, a rope rail; the gold crown round it, open in the middle so Pip stands under the sky
    const R = T.deckR, nb = Math.round(R * 2 / .95);
    for (let j = 0; j < nb; j++) { const d = -R + (j + .5) * R * 2 / nb, h = Math.sqrt(Math.max(0, R * R - d * d)) + (rnd(j, 8) - .4) * .5; for (const [u0, u1] of j % 2 ? [[-h, h * .2], [h * .2, h]] : [[-h, -h * .25], [-h * .25, h]]) beam(s, [x + d, crownY - .1 - .025 * rnd(j, u0), z + u0 + .03], [x + d, crownY - .1 - .025 * rnd(j, u1), z + u1 - .03], R * 2 / nb - .05, .2, 0xc09468, { up: [0, 1, 0] }); }
    annulus(s, x, z, r * .5, R - .5, 0, Math.PI * 2, crownY - .24, .1, C.barkD);
    for (let j = 0; j < 14; j++) { const a = j / 14 * Math.PI * 2, d = [Math.cos(a), 0, Math.sin(a)], q = (k, h) => [x + d[0] * k, crownY + h, z + d[2] * k]; beam(s, q(r - .8, -.6), q(R - .2, -.5), .6, .55, C.beam); beam(s, q(r - .5, -4.6), q(R - 1, -.8), .5, .55, C.beam); }
    railing(s, x, z, R - .4, crownY, 30, T.open || [], 1.25);
    // the gold crown spreads below the deck's rim (the deck stands above the whole canopy), with tufts round the rim
    crown(s, x, z, T.deckR + 18, crownY - 16, crownY - 1.3, 77, { cols: C.gold, hole: T.deckR - 3, clear, dense: 2.6, size: .09 });
    crown(s, x, z, T.deckR + 5, crownY - 1, crownY + 2.6, 79, { cols: C.gold, hole: T.deckR + .5, clear, dense: 2, size: .07 });
  }
  // the hollow's ramp inside the trunk: boards, turn by turn (the trunk dithers round Pip, so it shows when he's in there)
  const innerRamp = (s, cx, cz, r0, r1, a0, sweep, hAt, n) => spokes(s, cx, cz, r0, r1, a0 * Math.PI / 180, (a0 + sweep) * Math.PI / 180, n * 4, hAt);
  const boxy = (hw, hh, p) => a => 1 / Math.pow(Math.pow(Math.abs(Math.cos(a)) / hw, p) + Math.pow(Math.abs(Math.sin(a)) / hh, p), 1 / p);   // a rounded box, as a radius for every angle
  // a flat patch of moss on something (top at y), its edge ragged and hanging a little
  function moss(s, x, z, y, r, hang = .25, hex = C.moss) { const n = 9, e = Array.from({ length: n }, (_, j) => { const a = j / n * 6.283, q = r * (.7 + .5 * rnd(j + x, z)); return [x + Math.cos(a) * q, y - .02, z + Math.sin(a) * q]; }); for (let j = 0; j < n; j++) { const a = e[j], b = e[(j + 1) % n]; tri(s, [x, y + .07, z], b, a, j % 2 ? hex : 0x90ac52, .95 + .12 * rnd(j, x)); tri(s, a, b, [(a[0] + b[0]) / 2 + (a[0] - x) * .12, y - hang * (.5 + rnd(j, r)), (a[2] + b[2]) / 2 + (a[2] - z) * .12], 0x6c8a3c, .9); } }
  // a branch out from a trunk, flat enough on top to walk (top at y), forking at its end with a last few leaves
  function branch(s, a, b, y, w = 3) {
    const d = unit([b[0] - a[0], 0, b[1] - a[1]]), q = (t, o = 0, h = 0) => [a[0] + (b[0] - a[0]) * t - d[2] * o, y + h, a[1] + (b[1] - a[1]) * t + d[0] * o];
    const rg = tube(s, [q(-.12, 0, -2), q(.15, 0, -1.4), q(.5, 0, -1.25), q(.85, 0, -1.1), q(1, 0, -1.05)], [2.6, 1.95, 1.8, 1.65, 1.5], 12, 0xc07a5c, { tile: TILE.bark, S: 4, top: () => y - .01, jit: .05 }); void rg;
    tube(s, [q(.97, .3, -.95), q(1.12, 1, -.3), q(1.3, 1.9, 1.6), q(1.36, 2.4, 3)], [1, .7, .42, .15], 7, 0xc07a5c, { tile: TILE.bark, S: 4 }); tube(s, [q(.97, -.3, -1), q(1.15, -1.2, -.9), q(1.34, -2.6, .1)], [.95, .6, .16], 7, 0xb87054, { tile: TILE.bark, S: 4 });
    for (const [t, o, h, r] of [[1.36, 2.4, 3.2, 1.5], [1.3, 1.2, 2.2, 1.1], [1.36, -2.6, .5, 1.4]]) clump(s, ...q(t, o, h), r, r * .7, r, C.amber, Math.round(t * 10 + o * 7), 14, 1);
    for (const [t, o] of [[.3, .5], [.7, -.5]]) moss(s, q(t, o)[0], q(t, o)[2], y, .8, .3);
  }

  /* ---------------- the forest floor ---------------- */
  function brambleWall(s, x0, z0, x1, z1, floor, smash) {
    const h = 4.6, col = smash ? C.smash : C.bramble;
    box(s, x0 + .3, floor, z0 + .3, x1 - .3, floor + h - .1, z1 - .3, smash ? 0x6e3c28 : 0x465426, null, false);
    const n = Math.max(2, Math.round(Math.max(x1 - x0, z1 - z0) / 2.2));
    const wx = (x1 - x0) / 2, wz = (z1 - z0) / 2, alongX = x1 - x0 > z1 - z0, W0 = Math.min(wx, wz), cols = smash ? [0xb8663e, 0x9a5030, 0xd08a50] : [0x7f9a48, 0x66823c, 0x96ab54];
    for (let j = 0; j < n; j++) { const t = (j + .5) / n, x = x0 + (x1 - x0) * t, z = z0 + (z1 - z0) * t, k = rnd(x, z);
      clump(s, x, floor + h + .1, z, alongX ? 1.5 : W0 + .25, .75 + k * .5, alongX ? W0 + .25 : 1.5, cols, j + Math.round(x), 8, 0);
      for (const side of [-1, 1]) for (const up of [0, 1]) { const q = rnd(x * side + up * 7, z + side), o = q - .5 + up * 1.1; clump(s, alongX ? x + o : x + side * (W0 - .1), floor + .75 + up * 2.2 + q * .6, alongX ? z + side * (W0 - .1) : z + o, alongX ? 1.35 : .5, 1.3, alongX ? .5 : 1.35, cols, j * 3 + side + up, 7, 0); } }
    for (const e of [0, 1]) for (const up of [0, 1]) { const q = rnd(x0 + e, z0 + up); clump(s, alongX ? (e ? x1 - .2 : x0 + .2) : x0 + wx + (q - .5) * .6, floor + .9 + up * 2.2, alongX ? z0 + wz + (q - .5) * .6 : (e ? z1 - .2 : z0 + .2), alongX ? .55 : W0 + .1, 1.4, alongX ? W0 + .1 : .55, cols, e * 5 + up, 8, 0); }
    // the canes: thick thorny stems looping out of the hedge and back
    const L = Math.max(x1 - x0, z1 - z0), at = (u, o, y) => alongX ? [x0 + u, floor + y, (z0 + z1) / 2 + o] : [(x0 + x1) / 2 + o, floor + y, z0 + u], cane = smash ? 0x8a5434 : 0x6a5a34;
    for (const side of [-1, 1]) { const m = Math.max(1, Math.round(L / 4.5)); for (let j = 0; j < m; j++) { const u = (j + .3 + .4 * rnd(j, x0 + side)) * L / m, w = 1.3 + .8 * rnd(z0, j), q = rnd(j + x0, side + z0), pts = [at(u - w, side * (W0 - .1), .2 + q), at(u - w * .5, side * (W0 + .5), 1.7 + q), at(u + w * .2, side * (W0 + .62), 2.7 + q * .8), at(u + w, side * (W0 - .05), 2.2 + q)];
      tube(s, pts, [.16, .14, .12, .08], 4, cane, { jit: .08 }); for (let i = 0; i < 3; i++) { const p = mixv(pts[i], pts[i + 1], .5), o = at(0, side * 1, 0), z2 = at(0, 0, 0), out = vsub(o, z2), up = [0, (i % 2 ? -1 : 1) * .1, 0]; tri(s, vadd(p, up), vsub(p, up), vadd(vadd(p, out, .34), [0, .12, 0]), C.thorn, 1); tri(s, vsub(p, up), vadd(p, up), vadd(vadd(p, out, .34), [0, .12, 0]), C.thorn, .8); } } }
  }
  // the heart of the maze: a thicket too thick to enter, its top a sea of leaves
  function thicket(s, x0, z0, x1, z1, floor, skip) {
    const cols = [0x7f9a48, 0x66823c, 0x96ab54]; box(s, x0 + .2, floor, z0 + .2, x1 - .2, floor + 3, z1 - .2, C.bramble, null, false);
    for (let z = z0 + 1.3; z < z1; z += 2.7) for (let x = x0 + 1.3; x < x1; x += 2.7) if (!skip(x, z)) clump(s, x + (rnd(x, z) - .5), floor + 3 + rnd(z, x) * .6, z + (rnd(z, x) - .5), 1.8, 1.2, 1.8, cols, Math.round(x + z), 9, 0);
  }
  // a Bramblehog's den: a mound of earth and roots with a round dark door, sticks and a few bones of old berries about it
  function den(s, x, z, floor, face) {
    rock(s, x, floor - .2, z, 3.3, 3.5, 3.3, 0xd8a878, DIRTX, Math.round(x), { half: true, moss: 0x96ab54, mossAt: .7 });
    const o = [Math.cos(face), 0, Math.sin(face)], t = [-o[2], 0, o[0]], at = (u, v, d) => [x + o[0] * d + t[0] * u, floor + v, z + o[2] * d + t[2] * u], n = 9;
    for (let j = 0; j < n; j++) { const a = Math.PI * j / n, b = Math.PI * (j + 1) / n; tri(s, at(0, .1, 3.3), at(Math.cos(a) * 1.05, Math.sin(a) * 1.5, 3.25), at(Math.cos(b) * 1.05, Math.sin(b) * 1.5, 3.25), 0x22140c, 1); }
    tube(s, Array.from({ length: 8 }, (_, j) => { const a = Math.PI * j / 7; return at(Math.cos(a) * 1.25, Math.sin(a) * 1.75 - .1, 3.25 + .15 * Math.sin(a)); }), [.36, .3, .26, .24, .24, .26, .3, .38], 6, 0xb08058, { tile: TILE.bark, S: 3 });
    for (let j = 0; j < 9; j++) { const a = face + (j - 4) * .55, r = 3 + .5 * rnd(j, x), p = [x + Math.cos(a) * r, floor + .05, z + Math.sin(a) * r]; tube(s, [p, [x + Math.cos(a) * r * .55, floor + 1.7 + rnd(j, z), z + Math.sin(a) * r * .55]], [.12, .05], 4, [0x8a6a44, 0x6e5234], {}); }
  }
  /* a giant toadstool: a curved stem with a frill, gills under a wide cap, cream patches on it. Its cap is the floor at capY
     (near enough flat across the middle). r: the cap's radius; o.stem: how thick */
  function mushroom(s, x, z, floor, capY, r, col = C.cap, o = {}) {
    const big = r > 2, n = big ? 18 : 9, sr = o.stem || (big ? 1.05 : r * .3), H = capY - floor, sd = rnd(x, z) * 9, dome = big ? .1 : r * .55, edge = big ? 1.15 : r * .5, ys = [[1.1, -edge], [1.13, -edge * .72], [.99, -edge * .22], [.62, dome * .55], [.0, dome]];
    tube(s, [[x + .15, floor - .3, z], [x - .1, floor + H * .3, z + .1], [x + .05, capY - edge * .5, z]], [sr * 1.35, sr * .95, sr * .8], big ? 10 : 6, C.stem, { jit: .06, vary: .12 });
    const rim = (i, j) => { const a = j / n * 6.28319 + sd, k = ys[i][0] * (i < 3 ? 1 + .04 * Math.sin(j * 2.4 + sd) : 1); return [x + Math.cos(a) * r * k, capY + ys[i][1] + (i < 2 ? .08 * Math.sin(j * 1.9 + sd) * r * .4 : 0), z + Math.sin(a) * r * k]; };
    for (let j = 0; j < n; j++) { for (let i = 0; i < 4; i++) { const k = .92 + .12 * rnd(j, i + sd) + (i === 3 ? .06 : 0); if (i < 3) quad(s, rim(i, j + 1), rim(i, j), rim(i + 1, j), rim(i + 1, j + 1), col, i ? k : k * .8); else tri(s, rim(3, j + 1), rim(3, j), rim(4, j), col, k); }
      const a0 = j / n * 6.28319 + sd, a1 = (j + .5) / n * 6.28319 + sd, q = (a, d, y) => [x + Math.cos(a) * d, y, z + Math.sin(a) * d], iY = capY - edge * .55, m = q(a1, r * 1.0, capY - edge * .9), b = rim(0, j + 1), c = rim(0, j), i0 = q(a0, sr * .8, iY), i1 = q((j + 1) / n * 6.28319 + sd, sr * .8, iY), im = q(a1, sr * .8, iY + .2);
      if (big) { quad(s, i0, c, m, im, 0xfff0d2, .84); quad(s, im, m, b, i1, 0xe8cfa4, .74); } else quad(s, i1, i0, c, b, 0xf4e0bc, .8); }
    if (H > 2 && big) { const y = capY - edge - .7 - H * .06, m = 9; for (let j = 0; j < m; j++) { const a = j / m * 6.283, b = (j + 1) / m * 6.283, q = (a, d, h) => [x + Math.cos(a) * d, y + h, z + Math.sin(a) * d], w0 = j % 2 ? -.5 : -.3, w1 = j % 2 ? -.3 : -.5; quad(s, q(b, sr * 1.7, w1), q(a, sr * 1.7, w0), q(a, sr * .8, .15), q(b, sr * .8, .15), 0xfff4dc, 1); quad(s, q(a, sr * 1.7, w0), q(b, sr * 1.7, w1), q(b, sr * .8, .1), q(a, sr * .8, .1), 0xe8d4ac, .8); } }
    // the patches: raised, uneven, more towards the middle
    const np = big ? 13 : 5; for (let j = 0; j < np; j++) { const a = j * 2.39996 + sd, d = r * (big ? .2 + .85 * Math.sqrt((j + .5) / np) : .3 + .5 * j / np), pr = r * (.07 + .075 * rnd(j, sd)), hh = k => { const f = k / r; for (let i = 4; i > 0; i--) if (f <= ys[i - 1][0] && f >= ys[i][0]) { const t = (f - ys[i][0]) / (ys[i - 1][0] - ys[i][0]); return ys[i][1] + (ys[i - 1][1] - ys[i][1]) * t; } return ys[1][1]; };
      const c = [x + Math.cos(a) * d, capY + hh(d) + .07, z + Math.sin(a) * d], e = Array.from({ length: 6 }, (_, q) => { const b = q / 6 * 6.283 + j, R = pr * (.8 + .4 * rnd(q, j)), px = c[0] + Math.cos(b) * R, pz = c[2] + Math.sin(b) * R; return [px, capY + hh(Math.hypot(px - x, pz - z)) + .015, pz]; });
      for (let q = 0; q < 6; q++) tri(s, c, e[(q + 1) % 6], e[q], 0xfff2da, .95 + .1 * (q % 2)); }
  }
  // two or three bracket fungi on something upright: out from (x, y, z) towards angle a
  function brackets(s, x, y, z, a, r, k = 3) { for (let i = 0; i < k; i++) { const yy = y + i * r * .75, R = r * (1 - i * .2), n = 5, q = (b, d, h) => [x + Math.cos(b) * d, yy + h, z + Math.sin(b) * d]; for (let j = 0; j < n; j++) { const b0 = a - 1.5 + 3 * j / n, b1 = a - 1.5 + 3 * (j + 1) / n; tri(s, q(b0, 0, .06), q(b1, R * .65, .04), q(b0, R * .65, .04), 0xd87a34, 1); quad(s, q(b0, R * .65, .04), q(b1, R * .65, .04), q(b1, R, -.06), q(b0, R, -.06), 0xfbdca4, 1); tri(s, q(b0, 0, -.4), q(b0, R, -.06), q(b1, R, -.06), 0xe0c490, .72); } } }
  /* the hollow log: a great fallen trunk you can run through, and along the top of. L: { x0, x1, z0, z1, floor, top } */
  function hollowLog(s, L) {
    const { x0, x1, z0, z1, floor, top } = L, zc = (z0 + z1) / 2, yc = (floor + top) / 2, hh = (top - floor) / 2 + .02, n = 20, K = 15, RO = boxy(4.25, hh, 5), RI = boxy(2.12, 2.5, 3), yi = floor + 2.05;
    const X = k => x0 + (x1 - x0) * k / K, outer = (k, j, dx = 0) => { const a = (j % n) / n * 6.28319, g = Math.cos(a * 1) > 0 ? 1 : 1, r = RO(a) * g * (1 + (Math.abs(Math.sin(a)) > .75 ? .012 : .05) * (rnd(j % n, k) - .5) * 2 + ((j % n) % 2 && Math.abs(Math.sin(a)) < .75 ? .035 : 0)), e = k === 0 ? -1 : k === K ? 1 : 0; return [X(k) + dx + e * (rnd(j % n, 5 + k) * 1.3 - .3), yc + Math.sin(a) * r, zc + Math.cos(a) * r]; };
    const inner = (k, j) => { const a = (j % n) / n * 6.28319, r = RI(a) * (1 + .05 * (rnd(j % n + 40, k) - .5)), e = k === 0 ? -1 : k === K ? 1 : 0; return [X(k) + e * (rnd(j % n, 5 + k) * .9 - .3), yi + Math.sin(a) * r, zc + Math.cos(a) * r]; };
    for (let k = 0; k < K; k++) for (let j = 0; j < n; j++) { const up = Math.sin((j + .5) / n * 6.28319), v = .88 + .2 * rnd(j, k * 3), T = (a, b) => [a * .22, X(b) / 5]; if (up > -.85) quadUV(s, outer(k, j + 1), outer(k, j), outer(k + 1, j), outer(k + 1, j + 1), up > .7 ? 0xe8b890 : 0xd49a70, v, TILE.bark, T(j + 1, k), T(j, k), T(j, k + 1), T(j + 1, k + 1));
      const deep = .62 + .38 * Math.pow(Math.abs((k + .5) / K * 2 - 1), 3); quadUV(s, inner(k, j), inner(k, j + 1), inner(k + 1, j + 1), inner(k + 1, j), 0xc08a60, deep * (.85 + .2 * rnd(j, k)), TILE.bark, T(j, k), T(j + 1, k), T(j + 1, k + 1), T(j, k + 1)); }
    // the broken ends: pale splintered wood in rings, darker at the bark
    for (const k of [0, K]) for (let j = 0; j < n; j++) { const f = (a, b, c, d, h, v) => k ? quad(s, a, b, c, d, h, v) : quad(s, b, a, d, c, h, v), O0 = outer(k, j), O1 = outer(k, j + 1), I0 = inner(k, j), I1 = inner(k, j + 1), e = k ? 1 : -1, M = (a, b, t) => { const p = mixv(a, b, t); p[0] += e * .35 * rnd(j, t * 9); return p; }; const m0 = mixv(O0, I0, .16), m1 = mixv(O1, I1, .16), c0 = mixv(O0, I0, .62), c1 = mixv(O1, I1, .62); void M;
      f(O1, O0, m0, m1, 0x9a6440, .9); f(m1, m0, c0, c1, j % 2 ? 0xe8bc84 : 0xdcac72, 1); f(c1, c0, I0, I1, j % 2 ? 0xc89058 : 0xb8804c, .9); }
    // moss along its back, bracket fungi on its flanks, a few boughs broken short, roots at the far end
    for (const [u, w, r] of [[4, 1.2, 1.9], [9, -.8, 2.3], [14, 1, 1.6], [21, -1.5, 1.5], [27, .4, 2.1], [33, -1, 1.4], [46, 1.3, 1.9]]) moss(s, x0 + u, zc + w, top, r, .9);
    for (const [u, side, y, r] of [[8, 1, 1.4, 1], [30, 1, 2.2, 1.3], [33, 1, 1.2, .9], [18, -1, 2, 1.2], [44, -1, 1.5, 1]]) brackets(s, x0 + u, floor + y, zc + side * 4.1, side * Math.PI / 2, r);
    for (const [u, side, len] of [[12, 1, 2.6], [38, -1, 3], [24, -1, 1.8]]) tube(s, [[x0 + u, top - 1.8, zc + side * 3.6], [x0 + u + .5, top - .9, zc + side * (4.4 + len * .4)], [x0 + u + 1.3, top + .4, zc + side * (4.2 + len)]], [1, .75, .55], 8, 0xd49a70, { tile: TILE.bark, S: 4, capB: 0xe4b880, rings: true });
    for (let j = 0; j < 9; j++) { const a = -.35 + j / 8 * 3.84, r = 3, q = (d, k) => [x1 + d, yc + Math.sin(a) * (r + k), zc + Math.cos(a) * (r + k) * 1.25]; tube(s, [q(-1.2, .2), q(.6, .7), q(1.6, 1.8 + rnd(j, 3)), q(1.9 + rnd(j, 4), 3 + 1.4 * rnd(j, 5))], [.8, .62, .36, .1], 6, 0xc89068, { tile: TILE.bark, S: 4 }); }
    // little lamps of the wood: glowing caps deep inside, so the middle isn't black
    for (const [u, side] of [[15, 1], [27, -1], [39, 1]]) for (let j = 0; j < 3; j++) { const gx = x0 + u + j * .5, gz = zc + side * (1.75 - .12 * j), h = .35 + .3 * rnd(j, u); tube(s, [[gx, floor - .1, gz], [gx, floor + h, gz]], .05, 4, 0xfff0d0, {}); tube(s, [[gx, floor + h - .06, gz], [gx, floor + h + .1, gz]], [.2, .05], 6, 0xffd880, { capB: 0xfff0b8, capA: 0xffe8a0 }); if (j === 1) LAND.glow(gx, floor + .8, gz, 5, 0xffc060, 1, .6); }
  }
  // a heap of real leaves
  function leafPile(s, x, z, floor, r) {
    rock(s, x, floor - .1, z, r * .95, r * .4, r * .95, 0xffd8a8, [TILE.leaves, 3], Math.round(x), { half: true });
    const n = Math.round(60 + r * 46), cols = [0xf0a040, 0xe07030, 0xf6c050, 0xd2542a, 0xe8b858, 0xc84a2a];
    for (let j = 0; j < n; j++) { const a = j * 2.39996, d = Math.sqrt((j + .5) / n) * 1.25, h = Math.max(0, 1 - d * d) * r * .42, L = .5 + .4 * rnd(j, x); leaf(s, [x + Math.cos(a) * r * d, floor + .1 + h + .08 * rnd(z, j), z + Math.sin(a) * r * d], rnd(j, z) * 6.28, (rnd(j, 3) - .5) * 1.1, L, cols[j % 6], .92 + .2 * rnd(j, 8)); }
  }
  /* a burnt stump: a jagged crown of char, hollow and grey with ash, and new green shoots */
  function stump(s, x, z, floor, r, h) {
    const n = 14, col = C.char, R = k => [r * 1.35, r * 1.02, r * .92, r * .84][k], Y = (k, j) => [floor - .4, floor + 1.3, floor + h * .5, floor + h * (.72 + .36 * rnd(j % n, x))][k], pt = (k, j, f = 1) => { const a = (j % n) / n * 6.28319, rr = R(k) * f * (1 + ((j % 2) ? .05 : -.05) + .06 * (rnd(j % n, k + z) - .5)); return [x + Math.cos(a) * rr, Y(k, j), z + Math.sin(a) * rr]; };
    for (let j = 0; j < n; j++) { for (let k = 0; k < 3; k++) quadUV(s, pt(k, j + 1), pt(k, j), pt(k + 1, j), pt(k + 1, j + 1), k ? [0x564844, 0x4a3e3c][j % 2] : 0x64524a, .95 + .2 * rnd(j, k), TILE.bark, [(j + 1) * .3, k], [j * .3, k], [j * .3, k + 1], [(j + 1) * .3, k + 1]);
      const i0 = pt(3, j, .72), i1 = pt(3, j + 1, .72), b0 = pt(3, j, .66), b1 = pt(3, j + 1, .66); b0[1] = b1[1] = floor + h * .5; quad(s, pt(3, j + 1), pt(3, j), i0, i1, 0x8a7668, .9); quad(s, i1, i0, b0, b1, 0x3a302c, 1); tri(s, b1, b0, [x, floor + h * .48, z], 0x847a74, 1); }
    for (let j = 0; j < 5; j++) { const a = rnd(j, x) * 6.28; root(s, x, z, a, r * 1.1, r * .7, floor, 0x5e4e48, .7); }
    for (let j = 0; j < 7; j++) { const a = j * 2.4 + x, d = r * (1.5 + .3 * rnd(j, z)); for (let q = 0; q < 3; q++) leaf(s, [x + Math.cos(a) * d, floor + .18, z + Math.sin(a) * d], a + q * 2.1, .5, .55, q ? 0x9cc040 : 0xb8d860, 1); }
  }
  // a stump a beaver made: gnawed to a point, chips round it
  function gnawed(s, x, z, floor, r) { tube(s, [[x, floor - .3, z], [x, floor + .7, z], [x + .05, floor + 1.05, z]], [r * 1.25, r, r * .95], 9, 0xd49a70, { tile: TILE.bark, S: 3 }); tube(s, [[x + .05, floor + 1.05, z], [x + .08, floor + 1.5, z]], [r * .95, r * .18], 9, [0xf0cc94], { jit: .12, capB: 0xffe2b0 }); for (let j = 0; j < 9; j++) { const a = j * 2.4, d = r * (1.3 + rnd(j, x)); leaf(s, [x + Math.cos(a) * d, floor + .1, z + Math.sin(a) * d], a * 3, .2, .3, 0xf4d8a4, 1, .5); } }
  /* a young amber tree with a long bough: trunk foot at (x, y, z), h tall, the bough reaching to `to` */
  function amberTree(s, x, y, z, h, to, seed = 1, cols = C.amber) {
    const B = { tile: TILE.bark, S: 3, jit: .1 }, top = [x + .5, y + h, z - .3];
    tube(s, [[x, y - 1, z], [x + .2, y + h * .3, z], [x - .1, y + h * .65, z - .2], top], [.95, .62, .5, .3], 9, 0xcf9a70, B); for (let j = 0; j < 5; j++) root(s, x, z, j * 1.26 + seed, .75, 1.3, y, 0xb98058, .45);
    const m = [x + (to[0] - x) * .45, y + h * .62 + (to[1] - y - h * .5) * .55, z + (to[2] - z) * .45]; tube(s, [[x, y + h * .5, z], m, to], [.42, .3, .1], 7, 0xcf9a70, B); tube(s, [[x, y + h * .7, z], [x - (to[0] - x) * .4, y + h * .95, z + 1.2]], [.35, .1], 6, 0xcf9a70, B);
    [[...top, 2.3], [top[0] - 1.8, top[1] - .7, top[2] + 1, 1.7], [top[0] + 1.5, top[1] - .9, top[2] - 1.3, 1.7], [...to, 1.35], [m[0] + .3, m[1] + 1, m[2], 1.3], [to[0] - .9, to[1] + .5, to[2] + 1.3, 1.1], [x - (to[0] - x) * .4, y + h * .95, z + 1.2, 1.4]].forEach(([a, b, c, R], j) => clump(s, a, b, c, R, R * .68, R, cols, seed + j * 3, Math.round(14 + R * 11), 1));
  }
  // logs beside each other, sawn ends showing
  function logPile(s, x, z, y, len, a) { const d = [Math.cos(a), 0, Math.sin(a)], t = [-d[2], 0, d[0]]; for (const [u, v] of [[-.95, .42], [0, .42], [.95, .42], [-.48, 1.2], [.48, 1.2], [0, 1.95]]) { const e = .3 * rnd(u * 9, v), p = [x + t[0] * u, y + v, z + t[2] * u]; tube(s, [vadd(p, d, -len / 2 + e), vadd(p, d, len / 2 + e)], .46, 9, 0xd49a70, { tile: TILE.bark, S: 3, capA: 0xecc68c, capB: 0xecc68c, rings: true, jit: .05 }); } }
  // a round of log standing in the water, its rings on top (top at y)
  function logRound(s, x, z, y, r, depth = 2) { tube(s, [[x, y - depth, z], [x, y - .1, z], [x, y, z]], [r * 1.08, r, r * .94], 13, 0xd49a70, { tile: TILE.bark, S: 3, capB: 0xecc68c, rings: true, jit: .05 }); moss(s, x + r * .5, z - r * .55, y - .02, r * .45, .3); }
  /* the old ranger's lookout: four log legs leaning together, crossed braces, a floor of boards with a rail, and a shingle roof on
     posts (open all round: Pip surveys from under it) */
  function lookout(s, T) {
    const { x0, x1, z0, z1, floor, top } = T, cx = (x0 + x1) / 2, cz = (z0 + z1) / 2, H = top - floor, spl = 1.1, leg = (i, y) => { const sx = i % 2 ? 1 : -1, sz = i > 1 ? 1 : -1, k = spl * (1 - (y - floor) / H); return [cx + sx * ((x1 - x0) / 2 - .5 + k), y, cz + sz * ((z1 - z0) / 2 - .5 + k)]; };
    for (let i = 0; i < 4; i++) { tube(s, Array.from({ length: 6 }, (_, k) => leg(i, floor - .5 + (H + .1) * k / 5)), [.62, .56, .52, .5, .46, .44], 8, 0xd8a47a, { tile: TILE.bark, S: 3, jit: .05 }); rock(s, ...leg(i, floor), 1, .7, 1, 0xd8d0c8, [TILE.cobble, 3], i + 3); }
    const sides = [[0, 1], [1, 3], [3, 2], [2, 0]], bays = 5; for (const [a, b] of sides) for (let k = 0; k < bays; k++) { const y0 = floor + 1.5 + (H - 2.6) * k / bays, y1 = floor + 1.5 + (H - 2.6) * (k + 1) / bays; beam(s, leg(a, y0 + .4), leg(b, y1 - .4), .3, .26, C.beam); beam(s, leg(b, y0 + .4), leg(a, y1 - .4), .3, .22, C.beam); beam(s, leg(a, y1), leg(b, y1), .34, .34, C.plank); }
    boards(s, x0 - 1, z0 - 1, x1 + 1, z1 + 1, top, C.plank, { w: .7, under: false }); for (let k = 0; k < 6; k++) { const x = x0 - .6 + (x1 - x0 + 1.2) * k / 5; beam(s, [x, top - .4, z0 - .9], [x, top - .4, z1 + .9], .3, .42, C.beam); }
    // the rail: posts, a top board, a lower one, crossed slats; open at the south, where the lift comes up
    const rail = (a, b) => { const L = Math.hypot(b[0] - a[0], b[1] - a[1]), n = Math.round(L / 2), p = (t, h) => [a[0] + (b[0] - a[0]) * t, top + h, a[1] + (b[1] - a[1]) * t]; for (let k = 0; k <= n; k++) beam(s, p(k / n, -.3), p(k / n, 1.2), .2, .2, C.beam); beam(s, p(0, 1.24), p(1, 1.24), .32, .1, C.plank, { up: [0, 1, 0] }); beam(s, p(0, .62), p(1, .62), .08, .18, C.plank); beam(s, p(0, .22), p(1, .22), .08, .18, C.plank); };
    const a = x0 - .85, b = x1 + .85, c = z0 - .85, d = z1 + .85; rail([a, c], [b, c]); rail([a, c], [a, d]); rail([b, c], [b, d]); rail([a, d], [T.gap[0], d]); rail([T.gap[1], d], [b, d]);
    // the roof: posts, eaves, and four slopes of shingles
    const e = 3.7, ey = top + 3.7, ry = top + 6.9; for (const [sx, sz] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) beam(s, [cx + sx * 3.2, top, cz + sz * 3.2], [cx + sx * 3.2, ey + .3, cz + sz * 3.2], .34, .34, C.beam);
    for (const [p, q] of [[[-1, -1], [1, -1]], [[1, -1], [1, 1]], [[1, 1], [-1, 1]], [[-1, 1], [-1, -1]]]) { beam(s, [cx + p[0] * 3.25, ey + .15, cz + p[1] * 3.25], [cx + q[0] * 3.25, ey + .15, cz + q[1] * 3.25], .3, .34, C.beam);
      const rows = 7, out = unit([(p[0] + q[0]), 0, (p[1] + q[1])]), E = 4.7; for (let k = 0; k < rows; k++) { const t0 = k / rows, t1 = Math.min(1, (k + 1.35) / rows), w0 = E * (1 - t0), w1 = E * (1 - t1), n = Math.max(1, Math.round(w0 * 2 / .82)), P3 = (u, t, w, lift) => { const f = u * 2 - 1, m = [(p[0] + q[0]) / 2, (p[1] + q[1]) / 2], g = [(q[0] - p[0]) / 2, (q[1] - p[1]) / 2]; return [cx + m[0] * w + g[0] * f * w + out[0] * lift, ey - .35 + (ry - ey + .35) * t + lift, cz + m[1] * w + g[1] * f * w + out[2] * lift]; };
        for (let j = 0; j < n; j++) { const u0 = j / n + .008, u1 = (j + 1) / n - .008, lf = .13 + .05 * rnd(j, k + p[0]), dr = .03 * rnd(k, j), c0 = [0xb0705a, 0x9c5f4c, 0xc08464, 0x8a5646, 0x9a8a58][Math.floor(rnd(j * 3 + p[0], k * 7 + p[1]) * 4.2)], A = P3(u0, t0 - dr, w0, lf), B = P3(u1, t0 - dr, w0, lf), D = P3(u1, t1, w1, .02), F = P3(u0, t1, w1, .02); quad(s, B, A, F, D, c0, 1); quad(s, vadd(B, [0, -.09, 0]), vadd(A, [0, -.09, 0]), A, B, c0, .7); } }
      tri(s, [cx, ry - .1, cz], [cx + p[0] * E, ey - .4, cz + p[1] * E], [cx + q[0] * E, ey - .4, cz + q[1] * E], 0x6a4a34, .8); beam(s, [cx + p[0] * 4.75, ey - .3, cz + p[1] * 4.75], [cx, ry + .18, cz], .26, .2, 0xa06a48); }
    tube(s, [[cx, ry, cz], [cx, ry + 1.5, cz]], .08, 5, 0x8a6a48, {}); for (let k = 0; k < 3; k++) quad(s, ...[[0, 1.45], [0, .95], [.55, .9], [.55, 1.35]].map(([u, v]) => [cx + (k + u / .55) * .5, ry + v - k * .05, cz + .12 * Math.sin(k * 1.4 + (u ? 1.4 : 0))]), 0x3fae9a, 1);
  }
  /* the burnt gate: two charred posts bound in iron, a lintel that has slipped, one door hanging, and the wall of thorn stumps beside it */
  function burntGate(s, x, z0, z1, floor) {
    const ch = 0x7a665c; for (const z of [z0, z1]) { tube(s, [[x, floor - .5, z], [x + .05, floor + 3.6, z], [x, floor + 7, z + .1]], [1.15, .98, .9], 9, ch, { tile: TILE.bark, S: 4, capB: 0x8a7668, rings: true }); for (const y of [1.6, 5]) tube(s, [[x, floor + y, z], [x, floor + y + .4, z]], 1.08, 9, 0x4e4c58, { jit: .02, capB: 0x4e4c58, capA: 0x4e4c58 }); }
    tube(s, [[x, floor + 7.3, z0 - 1.6], [x, floor + 7.2, (z0 + z1) / 2 - 1], [x + .1, floor + 6.2, (z0 + z1) / 2 + 2.2]], [.62, .55, .4], 8, ch, { tile: TILE.bark, S: 4, capA: 0x94806e, capB: 0xb89870 }); tube(s, [[x, floor + 7.2, z1 + 1.3], [x, floor + 7.35, z1 - 1.4]], [.55, .4], 8, ch, { tile: TILE.bark, S: 4, capB: 0xb89870, capA: 0x94806e });
    // the door that is left: boards, a brace, burnt off along the top, leaning out of the way
    for (let j = 0; j < 5; j++) { const u = .5 + j * .72, h = 4.6 - 1.7 * rnd(j, 2), p = [x - 1.1 - u * .75, floor + .1, z0 + .2 + u * .28]; beam(s, p, vadd(p, [.12, h, 0]), .66, .16, [0x8a7466, 0x77645a][j % 2], { up: [.35, 0, 1], end: 0x3a302c }); } beam(s, [x - 1.3, floor + 1, z0 + .5], [x - 4.2, floor + 3, z0 + 1.6], .3, .16, 0x6a5a50, { up: [.35, 0, 1] });
    for (let j = 0; j < 7; j++) { const zz = z0 - 10 + j * 1.35, h = 1.6 + 2.4 * rnd(j, 5); tube(s, [[x + (rnd(j, 1) - .5), floor - .3, zz], [x + (rnd(j, 2) - .5) * 2, floor + h, zz + (rnd(j, 3) - .5)]], [.5, .06], 6, [0x6a5a52, 0x584a44][j % 2], { tile: TILE.bark, S: 3 }); }
    for (let j = 0; j < 3; j++) { const p = [x + .3, floor + 2 + j * 1.9, z1 - .9]; for (let q = 0; q < 6; q++) leaf(s, [p[0] - .6 + .3 * rnd(q, j), p[1] + q * .28, p[2] - .1 - .12 * (q % 2)], q * 1.7, .4, .5, q % 2 ? 0x9cc040 : 0x7ea83a, 1); }
  }
  /* the beaver dam: a bank of mud bristling with sticks and small logs on both sides, trodden flat on top (y) */
  function dam(s, x0, x1, z0, z1, y, notch) {
    const cols = [[0xb08a5c, 0x94703f], [0x9a7a50, 0x7c5e3a], [0xc4a070, 0xa8855a]], open = x => notch && x > notch[0] - .6 && x < notch[1] + .6;
    for (let x = x0; x < x1; x += .52) { if (open(x)) continue; const q = rnd(x, 1), side = Math.floor(x * 2) % 2 ? 1 : -1, zz = side > 0 ? z1 : z0, L = 2.2 + 1.8 * rnd(2, x), a = (q - .5) * 1.7, r = .1 + .12 * rnd(x, 3), w = side * (.7 + .5 * rnd(x, 4)); tube(s, [[x - Math.sin(a) * L * .5, y + .12 + .5 * rnd(x, 6) * (q > .7 ? 1 : .3), zz - side * .7], [x + Math.sin(a) * L * .5, y - 1.1 - .7 * q, zz + w + side * .5]], [r, r * .7], 5, cols[Math.floor(q * 3)], { capA: 0xecc68c, jit: .12 }); }
    for (let x = x0 + .4; x < x1; x += 1.15) { if (open(x)) continue; const q = rnd(x, 7), z = z0 + .6 + (z1 - z0 - 1.2) * rnd(8, x), a = q * 3.14; tube(s, [[x - Math.cos(a) * 1.2, y + .02, z - Math.sin(a) * .8], [x + Math.cos(a) * 1.2, y + .04 + .05 * q, z + Math.sin(a) * .8]], [.1, .06], 4, cols[Math.floor(q * 3)], { capA: 0xecc68c }); }
    for (let x = x0 + 2; x < x1; x += 7.3) if (!open(x) && !open(x + 3)) tube(s, [[x, y - .35, z0 - .15], [x + 3.4, y - .3, z0 - .1]], [.4, .34], 8, 0xc89068, { tile: TILE.bark, S: 3, capA: 0xecc68c, capB: 0xecc68c, rings: true });
  }
  // the lodge: a dome of sticks on mud, a dark way in at the waterline, a thread of a chimney at the top
  function lodge(s, x, z, y, r) {
    rock(s, x, y - .3, z, r * .92, r * .78, r * .92, 0x8a7058, DIRTX, 5, { half: true });
    const cols = [[0xb08a5c, 0x94703f], [0x9a7a50, 0x7c5e3a], [0xc4a070, 0xa8855a], [0x86704e, 0x6e5838]], n = 210;
    for (let j = 0; j < n; j++) { const a = j * 2.39996, t = Math.sqrt((j + .5) / n), p = (tt, b) => { const f = Math.sin(tt * 1.5) * r * 1.02; return [x + Math.cos(b) * f, y - .25 + Math.cos(tt * 1.5) * r * .82, z + Math.sin(b) * f]; }, w = (rnd(j, 3) - .5) * 1.7; if (t > .6 && Math.abs(((a - 2.6) % 6.283 + 9.42) % 6.283 - 3.1416) < .3) continue;
      const A = p(Math.max(.02, t - .2), a - w * .3), B = p(Math.min(1.08, t + .2), a + w * .35), o = unit(vsub(B, [x, y - 1, z])), rr = .11 + .13 * rnd(j, 5); tube(s, [vadd(A, unit(vsub(A, [x, y - 1, z])), .16), vadd(B, o, .22)], [rr, rr * .8], 5, cols[j % 4], { capB: 0xecc68c, jit: .1 }); }
    { const a = 2.6, d = [Math.cos(a), 0, Math.sin(a)], t = [-d[2], 0, d[0]], q = (u, v, k) => [x + d[0] * k + t[0] * u, y - .3 + v, z + d[2] * k + t[2] * u]; for (let j = 0; j < 7; j++) { const b = Math.PI * j / 7, c = Math.PI * (j + 1) / 7; tri(s, q(0, 0, r * 1.0), q(Math.cos(b) * .8, Math.sin(b) * 1.1, r * .99), q(Math.cos(c) * .8, Math.sin(c) * 1.1, r * .99), 0x20140c, 1); } tube(s, Array.from({ length: 6 }, (_, j) => { const b = Math.PI * j / 5; return q(Math.cos(b) * .95, Math.sin(b) * 1.3, r * 1.02); }), .15, 5, [0xb08a5c, 0x94703f], {}); }
  }
  // stones to cross a creek on: flat-topped, wet at the foot
  function stones(s, x0, z0, x1, z1, y) { for (let x = x0 + .7, k = 0; x < x1 - .3; x += 1.35, k++) for (let z = z0 + .8; z < z1 - .3; z += 1.75) rock(s, x + (rnd(x, z) - .5) * .2, y - .75, z + (rnd(z, x) - .5) * .3, .82, 1.1, 1.02, 0xe4dcd2, [TILE.cobble, 5], Math.round(x * 3 + z), { top: .75 }); }
  // a footbridge: boards across, a log along each side
  function deck(s, x0, z0, x1, z1, y, curb = true) { boards(s, x0, z0, x1, z1, y); if (!curb) return; const alongX = x1 - x0 >= z1 - z0; for (const f of [0, 1]) { const p = alongX ? [[x0 - .3, y + .1, f ? z1 : z0], [x1 + .3, y + .1, f ? z1 : z0]] : [[f ? x1 : x0, y + .1, z0 - .3], [f ? x1 : x0, y + .1, z1 + .3]]; tube(s, p, .2, 7, 0xc89068, { tile: TILE.bark, S: 3, capA: 0xecc68c, capB: 0xecc68c }); } }
  /* the giant log across the ravine: a trunk lying on a slope, flat enough on top to run up (its height is hAt), mossy, roots torn up at the low end */
  function fallenLog(s, a, b, hAt, hw = 3.4) {
    const N = 11, hh = 2.3, sh = boxy(hw, hh, 4), pts = Array.from({ length: N + 1 }, (_, k) => { const t = -.07 + 1.11 * k / N; return [a[0] + (b[0] - a[0]) * t + .25 * Math.sin(k * 1.3), hAt(0) + (hAt(1) - hAt(0)) * Math.min(t, .985) - Math.max(0, t - .985) * 14 - hh - .02, a[1] + (b[1] - a[1]) * t]; });
    tube(s, pts, 1, 18, 0xdca47a, { tile: TILE.bark, S: 5, jit: .025, shape: j => sh(j / 18 * 6.28319), capA: 0xe4b880, capB: 0xe4b880, rings: true });
    for (let k = 0; k < 9; k++) { const t = .06 + k * .11, y = hAt(t); moss(s, a[0] + (b[0] - a[0]) * t + (rnd(k, 3) - .5) * 4, a[1] + (b[1] - a[1]) * t, y + .02, 1 + rnd(k, 4) * .7, .4); }
    for (const [t, side] of [[.3, 1], [.52, -1], [.76, 1]]) { const p = [a[0], hAt(t) - 2, a[1] + (b[1] - a[1]) * t]; tube(s, [vadd(p, [side * 2.6, 0, 0]), vadd(p, [side * 4, .7, -.4]), vadd(p, [side * 5.4, 2.4, -.7])], [.95, .7, .45], 8, 0xd49a70, { tile: TILE.bark, S: 4, capB: 0xe4b880, rings: true }); if (t > .5) clump(s, p[0] + side * 5.6, p[1] + 2.8, p[2] - .7, 1.1, .8, 1.1, C.amber, 7, 12, 1); }
    for (let j = 0; j < 9; j++) { const g = j / 9 * 6.283 + .2, q = (d, r) => [a[0] + Math.cos(g) * r, hAt(0) - 2.6 + Math.max(-1.6, Math.sin(g) * r * (Math.sin(g) > 0 ? .55 : .8)), a[1] + d]; tube(s, [q(1.2, 1.8), q(3.4, 2.6), q(4.4, 4), q(4.8 + rnd(j, 2), 5.6 + rnd(j, 1))], [.95, .75, .42, .1], 6, 0xc89068, { tile: TILE.bark, S: 4 }); }
  }
  /* things adrift in the air round the camera: falling leaves in the woods, glimmering specks in the cave. One draw; they stay
     put in the world while the box of them follows the camera. kind: 'leaf' | 'speck' */
  function motes(kind, n = 90, R = 22) {
    const leafy = kind === 'leaf', g = new THREE.BufferGeometry(), A = new Float32Array(n * 3), B = new Float32Array(n * 2); for (let j = 0; j < n; j++) { A[j * 3] = rnd(j, 1) * R * 2; A[j * 3 + 1] = rnd(j, 2) * R; A[j * 3 + 2] = rnd(j, 3) * R * 2; B[j * 2] = rnd(j, 4); B[j * 2 + 1] = rnd(j, 5); }
    g.setAttribute('position', new THREE.BufferAttribute(A, 3)); g.setAttribute('q', new THREE.BufferAttribute(B, 2));
    const m = new THREE.Points(g, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: leafy ? THREE.NormalBlending : THREE.AdditiveBlending, uniforms: { uClock: LOOK.U.uClock, uH: { value: 800 }, uR: { value: R } },
      vertexShader: `attribute vec2 q; varying vec2 vQ; varying float vK; uniform float uClock, uH, uR; void main() { vec3 p = position; float t = uClock;
  ${leafy ? 'p.y -= t * (.7 + .5 * q.x); p.x += t * .5 + sin(t * (.8 + q.y) + q.x * 40.) * .7; p.z += cos(t * (.6 + q.x) + q.y * 40.) * .6;' : 'p.y += t * (.06 + .1 * q.x); p.x += sin(t * .3 + q.x * 40.) * .8; p.z += cos(t * .24 + q.y * 40.) * .8;'}
  vec3 b = vec3(uR * 2., uR, uR * 2.), c = cameraPosition - b * vec3(.5, ${leafy ? '.45' : '.5'}, .5); p = c + mod(p - c, b); vec4 v = viewMatrix * vec4(p, 1.); float d = -v.z; vQ = q; vec3 e = abs(p - cameraPosition) / (b * .5); float f = max(e.x, max(e.y, e.z));
  vK = smoothstep(1., .75, f) * smoothstep(1.5, 4., d) ${leafy ? '' : '* (.35 + .65 * pow(.5 + .5 * sin(t * (.8 + q.y * 1.4) + q.x * 60.), 2.))'}; gl_Position = projectionMatrix * v; gl_PointSize = clamp((${leafy ? '.34 + .2 * q.y' : '.09 + .14 * q.y * q.y'}) * uH * projectionMatrix[1][1] / max(d, .1), 0., 60.); }`,
      fragmentShader: leafy ? `varying vec2 vQ; varying float vK; uniform float uClock; void main() { vec2 p = gl_PointCoord * 2. - 1.; float a = uClock * (1. + 2. * vQ.x) * (vQ.y > .5 ? 1. : -1.) + vQ.x * 6.3; p = mat2(cos(a), -sin(a), sin(a), cos(a)) * p; p.y /= .35 + .65 * abs(sin(uClock * (1.1 + vQ.y) + vQ.x * 20.)); float w = (1. - abs(p.x)) * .62; if (abs(p.y) > w || abs(p.x) > .95 || vK < .05) discard;
  vec3 c = vQ.x < .35 ? vec3(.86, .27, .06) : vQ.x < .7 ? vec3(.95, .55, .1) : vec3(.96, .74, .2); gl_FragColor = vec4(c * (p.y > 0. ? 1. : .78), vK);
#include <colorspace_fragment>
}` : `varying vec2 vQ; varying float vK; void main() { float d = length(gl_PointCoord - .5) * 2.; float a = max(0., 1. - d); vec3 c = vQ.x < .6 ? vec3(.35, 1., .85) : vQ.x < .85 ? vec3(.6, .75, 1.) : vec3(1., .8, .45); gl_FragColor = vec4(c * (a * a * 1.1 + step(d, .35) * .8) * vK, 1.); }` }));
    m.onBeforeRender = r => { m.material.uniforms.uH.value = r.domElement.height / 2; }; m.frustumCulled = false; m.renderOrder = 5; m.userData.cast = false; m.name = 'motes'; return m;
  }

  /* fewer triangles for the same picture: a big still mesh is sorted into squares of `cell` metres, and each time it is drawn
     (into the picture, or into the shadows round Pip) only the run of squares that can be seen is sent. slim(mesh) or slim([meshes]) */
  const _fr = new THREE.Frustum(), _pm = new THREE.Matrix4();
  function slim(m, cell = 16) {
    if (Array.isArray(m)) { m.forEach(q => slim(q, cell)); return m; }
    const g = m.geometry, p = g.attributes.position; if (!p || g.index || m.isInstancedMesh || g.isInstancedBufferGeometry || p.count < 6000 || m.userData.slim) return m; m.userData.slim = true;
    const n = p.count / 3, A = p.array, cells = new Map(), of = new Int32Array(n);
    for (let i = 0; i < n; i++) { const o = i * 9, x = Math.floor((A[o] + A[o + 3] + A[o + 6]) / 3 / cell), z = Math.floor((A[o + 2] + A[o + 5] + A[o + 8]) / 3 / cell), k = (z + 50) * 1000 + x + 50; of[i] = k; let c = cells.get(k); if (!c) cells.set(k, c = { k, n: 0, at: 0, box: new THREE.Box3() }); c.n++; for (let j = 0; j < 9; j += 3) c.box.expandByPoint(_v3.set(A[o + j], A[o + j + 1], A[o + j + 2])); }
    const list = [...cells.values()].sort((a, b) => a.k - b.k); let at = 0; for (const c of list) { c.at = c.w = at; at += c.n; } const to = new Int32Array(n); for (let i = 0; i < n; i++) to[i] = cells.get(of[i]).w++;
    for (const k in g.attributes) { const a = g.attributes[k], w = a.itemSize * 3, src = a.array, out = new src.constructor(src.length); for (let i = 0; i < n; i++) { const s0 = i * w, d0 = to[i] * w; for (let j = 0; j < w; j++) out[d0 + j] = src[s0 + j]; } a.array = out; a.needsUpdate = true; }
    const cut = cam => { _fr.setFromProjectionMatrix(_pm.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse)); let a = -1, b = 0; for (const c of list) if (_fr.intersectsBox(c.box)) { if (a < 0) a = c.at; b = c.at + c.n; } g.setDrawRange(Math.max(0, a) * 3, a < 0 ? 0 : (b - a) * 3); }, all = () => g.setDrawRange(0, Infinity);
    m.onBeforeRender = (r, s, cam) => cut(cam); m.onAfterRender = all; m.onBeforeShadow = (r, o, cam, sc) => cut(sc); m.onAfterShadow = all; return m;
  }
  const _v3 = new THREE.Vector3();
  /* a whole level's still land, pieces and plants, slimmed; and the little grass put away where none grows near (keep: how much
     of it to have). Call with the room; returns a function for every frame */
  function slimRoom(L, R, keep = 1) {
    let lawn = null; R.group.traverse(o => { if (o.name === 'grass') lawn = o; else if (o.isMesh && !o.isSkinnedMesh && o.matrixAutoUpdate && o.position.lengthSq() === 0 && o.parent === R.group && !o.material.transparent) slim(o); });
    if (!lawn) return () => {}; const { W, D } = L, one = L.paint.one, ch = L.paint.chan[TILE.grass], S = 8, w = Math.ceil(W / S), near = new Uint8Array(w * Math.ceil(D / S)); for (let z = 0; z < D; z++) for (let x = 0; x < W; x++) if (one[z * W + x] === ch && L.FLOOR[z * W + x]) near[Math.floor(z / S) * w + Math.floor(x / S)] = 1;
    const full = lawn.geometry.instanceCount; return Wd => { const p = Wd.camPos; let on = false; for (let z = -5; z <= 5 && !on; z++) for (let x = -5; x <= 5; x++) { const a = Math.floor(p.x / S) + x, b = Math.floor(p.z / S) + z; if (a >= 0 && b >= 0 && a < w && b * S < D && near[b * w + a]) { on = true; break; } } lawn.visible = on; lawn.geometry.instanceCount = Math.round(full * keep); };
  }
  /* light shafts: tall slanted see-through sheets (their own mesh) */
  function shafts(list) {
    const P2 = [], U2 = [];
    for (const [x, z, y0, y1, w] of list) { const lean = 6; for (const [ax, az] of [[1, 0], [.5, .87], [-.5, .87]]) { const a = [x - w * ax, y0, z - w * az], b = [x + w * ax, y0, z + w * az], c = [x + w * ax + lean, y1, z + w * az - lean * .6], d = [x - w * ax + lean, y1, z - w * az - lean * .6];
      P2.push(...a, ...b, ...c, ...a, ...c, ...d); U2.push(0, 0, 1, 0, 1, 1, 0, 0, 1, 1, 0, 1); } }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P2, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(U2, 2));
    // soft at the sides and the foot, with dust drifting through; they add light, they don't hide anything
    const m = new THREE.Mesh(g, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending, uniforms: { uClock: LOOK.U.uClock, uC: { value: new THREE.Color(0xffd890) } },
      vertexShader: 'varying vec2 vU; varying vec3 vW; void main() { vU = uv; vW = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
      fragmentShader: 'varying vec2 vU; varying vec3 vW; uniform float uClock; uniform vec3 uC; void main() { float e = sin(vU.x * 3.14159); float a = e * e * smoothstep(0., .25, vU.y) * smoothstep(1., .6, vU.y); a *= .75 + .25 * sin(vU.x * 23. + uClock * .4); gl_FragColor = vec4(uC * a * .11, 1.); }' }));
    m.renderOrder = 3; m.frustumCulled = false; m.userData.cast = false; return m;
  }
  /* a waterfall sheet down a wall at z, from x0 to x1, top to bottom (its own see-through mesh) */
  function fallSheet(x0, x1, z, top, bottom) {
    return LAND.fall(x0, z, x1, z, top, bottom);
  }

  /* ---------------- the forest's foes (claude/pip-populate-brief.md, Level 4) ----------------
     Real models (src/app.js); how they fight is in shared/combat.js (COMBAT.KIND).
     FORESTKIT.hog(L, x, z, { r })    Bramblehog: bristles, curls into a prickly ball and rolls at Pip in a line, dizzy
                                      if it runs into a wall. Rolled up, a swing just clinks off it.
     FORESTKIT.puff(L, x, z, { r })   Puffcap: keeps its distance and lobs a spore; a ring shows where it will land. */
  const hog = (L, x, z, o = {}) => FOLK.foe(L, 'bramblehog', x, z, { r: o.r ?? 4 });
  const puff = (L, x, z, o = {}) => FOLK.foe(L, 'puffcap', x, z, { r: o.r ?? 3 });
  // a smashable bramble wall (a crack: solid until three swings), drawn as its own mesh so it can go
  function crackWall(x0, z0, x1, z1, floor) {
    const s = { P: [], C: [], T: [] }; brambleWall(s, x0, z0, x1, z1, floor, true);
    const m = new THREE.Mesh(geo(s.P, s.C, s.T), pieceMat()), cells = [];
    for (let z = Math.floor(z0); z < Math.ceil(z1); z++) for (let x = Math.floor(x0); x < Math.ceil(x1); x++) cells.push([x, z]);
    return { cells, cx: (x0 + x1) / 2, cz: (z0 + z1) / 2, m, r: Math.max(x1 - x0, z1 - z0) / 2 + 1.6 };
  }
  // the Glimmerwing nest on the crown deck: a ring of twigs and down
  function nest(s, x, y, z) {
    for (let j = 0; j < 44; j++) { const a = j * 2.39996, r = 1.55 + .35 * rnd(j, 1), h = .1 + .5 * rnd(j, 2), b = a + .75 + .5 * rnd(j, 3); tube(s, [[x + Math.cos(a) * r, y + h, z + Math.sin(a) * r], [x + Math.cos(b) * r, y + h + (rnd(j, 4) - .4) * .3, z + Math.sin(b) * r]], [.09, .05], 4, [0xb08a5c, 0x9a7a50, 0xc4a070][j % 3], { capA: 0xecc68c }); }
    for (let j = 0; j < 34; j++) { const a = j * 2.39996, d = Math.sqrt(j / 34) * 1.4; leaf(s, [x + Math.cos(a) * d, y + .14 + .18 * d * d * .5, z + Math.sin(a) * d], a * 3, .25, .6, [0xfff6e6, 0xf0e2cc, 0xffeef4][j % 3], 1, .3); }
  }
  /* the forest's plant rules (shared/plants.js): real models where they exist. k: { litter, ash } (the level's ground kinds) */
  function plantRules(k) {
    const K = LAND.KIND, soft = f => f.k === k.litter || f.k === K.bank || f.k === K.grass;
    return [
      { shape: 'model:makeFloraOak', tint: [1.75, .86, .4], every: 13, size: [1.3, 2], solid: .35, p: f => !soft(f) || f.rim || f.path < 4 ? 0 : .24 },
      { shape: 'model:makeFloraBirch', tint: [1.6, 1.02, .5], every: 15, size: [1.2, 1.8], solid: .3, p: f => !soft(f) || f.rim || f.path < 4 ? 0 : f.water < 8 ? .35 : .14 },
      { shape: 'model:makeFernClump', every: 4.2, size: [.9, 1.6], p: f => !soft(f) ? 0 : f.cliff < 2 ? .45 : f.edge < 1.5 ? .25 : .08 },
      { shape: 'tuft', every: 2.6, size: [.6, 1.1], p: f => f.k === k.ash ? 0 : !soft(f) ? .02 : .08 },
      { shape: 'model:makeCattails', every: 3, size: [.9, 1.3], p: f => soft(f) && f.water < 1.6 ? .5 : 0 },
      { shape: 'boulder', every: 11, size: [.8, 1.5], solid: .8, p: f => f.rim ? 0 : f.cliff < 2 ? .3 : f.k === k.ash ? .15 : .03 },
      { shape: 'rock', every: 5, size: [.7, 1.4], p: f => f.k === k.ash ? .25 : f.rim ? .05 : f.cliff < 3 ? .15 : .03 }
    ];
  }
  return { bark, root, clump, hog, puff, crackWall, nest, plantRules, C, sinks, pieceMat, box, quad, tri, prism, annulus, obox, crown, trunk, ringDeck, ropeBridge, fungusSteps, greatTree, innerRamp, branch, brambleWall, thicket, den, mushroom,
    hollowLog, leafPile, stump, gnawed, amberTree, logPile, logRound, lookout, burntGate, dam, lodge, stones, deck, fallenLog, doorway, shafts, fallSheet, motes, slim, slimRoom, brackets, moss,
    beam, tube, rope, rock, leaf, boards, spokes, railing, quadUV, triUV, boxy, line3, vadd, vsub, cross, dot, unit, mixv, mixHex, rnd };
})();
