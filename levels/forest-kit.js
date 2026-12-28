/* ======================= levels/forest-kit.js =======================
   The grey-box pieces of Amberfall (Level 4): giant trunks and their crowns, the Great Amber Tree, ring
   platforms, rope bridges, shelf-fungus steps, bramble walls and dens, giant mushrooms, the hollow log, the
   beaver dam and lodge, the ranger's lookout, the burnt gate, leaf piles, light shafts, and Old Rootback.
   Blocks and prisms at the right size, in their colour family, until the model builder's models arrive.

   Pieces draw into sinks, one per 144 m area (FORESTKIT.sinks()), so only the areas in view are drawn.
   Textures are laid in world space, [tile, metres per tile], as in cove-kit.js. */
const FORESTKIT = (() => {
  const { quadT, boxT, geo, mat, TILE } = LAND;
  const PLANKX = [TILE.plank, 2], DIRTX = [TILE.dirt, 4];
  const C = {
    bark: 0x8c5a3a, barkD: 0x6a4028, gat: 0xa8503a, fungus: 0xe8883e, fungusT: 0xf6c27a, plank: 0xe0bc96, rope: 0x9a7448,
    amber: [0xf2a432, 0xe27a2a, 0xf7c84a, 0xd65e2a, 0xeeb040], gold: [0xffc93a, 0xffd860, 0xf6b030],
    bramble: 0x5e6e34, thorn: 0xd8c8a0, smash: 0x8a4a2e, den: 0x7a5a3c, cap: 0xd8503a, capT: 0xf08a5a, stem: 0xf0e2c4,
    moss: 0x7c9a48, shell: 0x8a9a5a, leg: 0x7a4a2c, skin: 0x9a9a7a, oak: 0x9cc040, ash: 0x3a3430, char: 0x2e2622,
    stone: 0xb8b0a4, sticks: 0x8a6a44, leaf: [0xf0a040, 0xe07030, 0xf6c050], tower: 0xc8a07a, roof: 0xa86a48, door: 0x3a2418, brass: 0xe0aa3a
  };
  /* ---------------- sinks: one per area (144 m: few draws in a wide view) ---------------- */
  function sinks(area = 144) {
    const m = new Map();
    const at = (x, z) => { const k = Math.floor(x / area) + ',' + Math.floor(z / area); let s = m.get(k); if (!s) m.set(k, s = { P: [], C: [], T: [] }); return s; };
    const meshes = () => [...m.values()].filter(s => s.P.length).map(s => new THREE.Mesh(geo(s.P, s.C, s.T), mat({ grain: 3, tex: true })));
    return { at, meshes, all: m };
  }
  const box = (s, x0, y0, z0, x1, y1, z1, hex, tex, bottom) => boxT(s.P, s.C, s.T, x0, y0, z0, x1, y1, z1, hex, tex, bottom);
  const quad = (s, a, b, c, d, hex, k = 1, tex) => quadT(s.P, s.C, s.T, a, b, c, d, hex, k, tex);
  const tri = (s, a, b, c, hex, k = 1) => quadT(s.P, s.C, s.T, a, b, c, c, hex, k);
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
      clump(s, x, y, z, sz * 1.12, hy * 1.12, sz * 1.12, cols, j + Math.round(seed), sz > 2 ? 26 : 12, sz > 2 ? 1 : 0);
    }
  }
  // a colossal trunk "as wide as a house": a flared root base, the trunk, a few roots, and an amber crown
  function trunk(s, t, floor, clear) {
    const top = t.top ?? floor + 44 + rnd(t.x, t.z) * 10, r = t.r, n = 10;
    const fl = t.flare ?? 1.45;                       // a trunk with stairs round it keeps its foot slim, so the first steps show
    const turn = rnd(t.x, 1); bark(s, t.x, t.z, r * fl, r * 1.02, floor - 1, floor + 4.5, n - 2, 0xc08a62, turn, false, .09);
    bark(s, t.x, t.z, r * 1.02, r * .86, floor + 4.5, top, n - 2, t.col || 0xcf9a70, turn, true, .07);
    if (!t.stairs) for (let j = 0; j < 6; j++) root(s, t.x, t.z, j / 6 * Math.PI * 2 + rnd(t.z, j) * .7, r * 1.15, r * (.55 + .5 * rnd(j, t.x)), floor, 0xb98058, .8 + r * .1);
    // boughs reaching up into the leaves
    if (!t.bare) for (let j = 0; j < 5; j++) { const a = j / 5 * Math.PI * 2 + turn, y = top - 9 + rnd(j, t.z) * 3, R = r * 1.7; obox(s, [t.x + Math.cos(a) * r * .7, t.z + Math.sin(a) * r * .7], [t.x + Math.cos(a) * R, t.z + Math.sin(a) * R], r * .3, y, y + 5, r * .32, 0xb98058, BARKX); }
    if (!t.bare) crown(s, t.x, t.z, r * 2.4, top - 6, top + 6, t.x + t.z, { clear });
    if (t.pale) box(s, t.x - r * .9 - .2, floor + 1, t.z - 1.5, t.x - r * .9 + .3, floor + 4.5, t.z + 1.5, 0xe8c8a4);   // the paler patch (secret 3)
  }
  // a ring platform round a trunk, on brackets
  function ringDeck(s, cx, cz, r0, r1, y) {
    annulus(s, cx, cz, r0 - .3, r1, 0, Math.PI * 2, y, .5, C.plank, PLANKX);
    for (let j = 0; j < 8; j++) { const a = j / 8 * Math.PI * 2; obox(s, [cx + Math.cos(a) * r0, cz + Math.sin(a) * r0], [cx + Math.cos(a) * (r1 - .3), cz + Math.sin(a) * (r1 - .3)], .5, y - .5, y - .5, 2.4, C.barkD); }
    for (let j = 0; j < 16; j++) { const a = j / 16 * Math.PI * 2, x = cx + Math.cos(a) * (r1 - .2), z = cz + Math.sin(a) * (r1 - .2); box(s, x - .12, y, z - .12, x + .12, y + 1.1, z + .12, C.rope); }
  }
  // a rope bridge from a to b ([x, z]); hAt(t) is its walking height (UPPER.line). Planks, two rope rails, posts at the ends
  function ropeBridge(s, a, b, hAt, w = 3.2) {
    const dx = b[0] - a[0], dz = b[1] - a[1], len = Math.hypot(dx, dz), n = Math.max(2, Math.round(len / 1.4)), nx = -dz / len, nz = dx / len;
    for (let j = 0; j < n; j++) {
      const t0 = j / n, t1 = (j + .8) / n, p0 = [a[0] + dx * t0, a[1] + dz * t0], p1 = [a[0] + dx * t1, a[1] + dz * t1];
      obox(s, p0, p1, w - .2, hAt(t0), hAt(t1), .25, C.plank, PLANKX);
    }
    for (const side of [-1, 1]) {
      const o = side * (w / 2 - .1);
      for (let j = 0; j < n; j++) { const t0 = j / n, t1 = (j + 1) / n;
        obox(s, [a[0] + dx * t0 + nx * o, a[1] + dz * t0 + nz * o], [a[0] + dx * t1 + nx * o, a[1] + dz * t1 + nz * o], .12, hAt(t0) + 1.05, hAt(t1) + 1.05, .12, C.rope); }
      for (const t of [0, 1]) { const x = a[0] + dx * t + nx * o, z = a[1] + dz * t + nz * o; box(s, x - .2, hAt(t) - .3, z - .2, x + .2, hAt(t) + 1.6, z + .2, C.barkD); }
    }
  }
  // shelf-fungus steps round a trunk: one shelf per step of the spiral. hAt(u), a0 and sweep in degrees, as UPPER.spiral
  function fungusSteps(s, cx, cz, r0, r1, a0, sweep, hAt, n) {
    for (let j = 0; j < n; j++) {
      const u0 = j / n, u1 = (j + 1) / n, b0 = (a0 + sweep * u0) * Math.PI / 180, b1 = (a0 + sweep * u1) * Math.PI / 180, y = hAt((u0 + u1) / 2);
      annulus(s, cx, cz, r0 - .2, r1 + .4, Math.min(b0, b1) - .02, Math.max(b0, b1) + .02, y, .7, j % 2 ? C.fungus : 0xf09a4a);
      annulus(s, cx, cz, r0 - .2, r1 - .3, Math.min(b0, b1), Math.max(b0, b1), y - .7, 1.2, 0xc87036);   // the shelf's thick root against the bark
    }
  }
  // the Great Amber Tree: a red-bark trunk to the crown deck, doors, the hollow's ramp inside (seen through the dither), a gold crown round the deck
  function greatTree(s, T, clear) {
    const { x, z, r, floor, crownY } = T;
    bark(s, x, z, r * 1.07, r * 1.01, floor - 1, floor + 5, 13, 0xd08868, .1, false, .045);
    bark(s, x, z, r * 1.01, r * .97, floor + 5, crownY - 1.2, 13, 0xe09a78, .1, false, .04);
    for (let j = 0; j < 8; j++) { const a = j / 8 * Math.PI * 2 + .2; root(s, x, z, a, r * 1.16, 3.2, floor, 0xc07a5c, 1.5); }
    for (const d of T.doors) { const a = d.a * Math.PI / 180, cx = x + Math.cos(a) * (r + .05), cz = z + Math.sin(a) * (r + .05), tx = -Math.sin(a), tz = Math.cos(a);
      quad(s, [cx - tx * 1.6, d.y, cz - tz * 1.6], [cx + tx * 1.6, d.y, cz + tz * 1.6], [cx + tx * 1.6, d.y + 3.6, cz + tz * 1.6], [cx - tx * 1.6, d.y + 3.6, cz - tz * 1.6], C.door, 1); }
    // the crown deck, and the gold crown round it, open in the middle so Pip stands under the sky
    annulus(s, x, z, 0.01, T.deckR, 0, Math.PI * 2, crownY, 1.2, 0xc89868, PLANKX);
    for (let j = 0; j < 20; j++) { const a = j / 20 * Math.PI * 2, xx = x + Math.cos(a) * (T.deckR - .3), zz = z + Math.sin(a) * (T.deckR - .3); box(s, xx - .15, crownY, zz - .15, xx + .15, crownY + 1.2, zz + .15, C.rope); }
    // the gold crown spreads below the deck's rim (the deck stands above the whole canopy), with tufts round the rim
    crown(s, x, z, T.deckR + 18, crownY - 16, crownY - 1.3, 77, { cols: C.gold, hole: T.deckR - 3, clear, dense: 2.6, size: .09 });
    crown(s, x, z, T.deckR + 5, crownY - 1, crownY + 2.6, 79, { cols: C.gold, hole: T.deckR + .5, clear, dense: 2, size: .07 });
  }
  // the hollow's ramp inside the trunk, and its doors: drawn plainly (the trunk dithers round Pip, so it shows when he's in there)
  const innerRamp = (s, cx, cz, r0, r1, a0, sweep, hAt, n) => { for (let j = 0; j < n; j++) { const u0 = j / n, u1 = (j + 1) / n, b0 = (a0 + sweep * u0) * Math.PI / 180, b1 = (a0 + sweep * u1) * Math.PI / 180;
    annulus(s, cx, cz, r0, r1, Math.min(b0, b1), Math.max(b0, b1), hAt((u0 + u1) / 2), .5, 0xc89868, PLANKX); } };
  // a branch out from a trunk: a sloping log to a flat end
  function branch(s, a, b, y, w = 3) { obox(s, a, b, w, y, y, 1.4, C.barkD); obox(s, b, [b[0] + (b[0] - a[0]) * .15, b[1] + (b[1] - a[1]) * .15], w * .6, y - .3, y + 1.5, 1, C.barkD); }

  /* ---------------- the forest floor ---------------- */
  function brambleWall(s, x0, z0, x1, z1, floor, smash) {
    const h = 4.6, col = smash ? C.smash : C.bramble;
    box(s, x0, floor, z0, x1, floor + h, z1, col);
    const n = Math.max(2, Math.round(Math.max(x1 - x0, z1 - z0) / 2.1));
    const wx = (x1 - x0) / 2, wz = (z1 - z0) / 2, alongX = x1 - x0 > z1 - z0, W0 = Math.min(wx, wz), cols = smash ? [0xb8663e, 0x9a5030, 0xd08a50] : [0x7f9a48, 0x66823c, 0x96ab54];
    for (let j = 0; j < n; j++) { const t = (j + .5) / n, x = x0 + (x1 - x0) * t, z = z0 + (z1 - z0) * t, k = rnd(x, z);
      clump(s, x, floor + h + .1, z, alongX ? 1.45 : W0 + .25, .75 + k * .5, alongX ? W0 + .25 : 1.45, cols, j + Math.round(x), 7, 0);
      for (const side of [-1, 1]) { const q = rnd(x * side, z + side); clump(s, alongX ? x + q - .5 : x + side * W0, floor + 1 + q * 2.4, alongX ? z + side * W0 : z + q - .5, alongX ? 1.25 : .45, 1, alongX ? .45 : 1.25, cols, j * 3 + side, 5, 0); }
      if (j % 2) tri(s, [x - .1, floor + 1.4 + k * 2, z + W0 + .3], [x + .1, floor + 1.5 + k * 2, z + W0 + .3], [x, floor + 1.45 + k * 2, z + W0 + .85], C.thorn); }
  }
  function den(s, x, z, floor, face) {
    prism(s, x, z, 3.4, 1.2, floor, floor + 3.2, 7, C.den, DIRTX, true);
    const a = face, cx = x + Math.cos(a) * 3, cz = z + Math.sin(a) * 3, tx = -Math.sin(a), tz = Math.cos(a);
    quad(s, [cx - tx * .9, floor + .05, cz - tz * .9], [cx + tx * .9, floor + .05, cz + tz * .9], [cx + tx * .7, floor + 1.4, cz + tz * .7], [cx - tx * .7, floor + 1.4, cz - tz * .7], C.door, 1);
  }
  function mushroom(s, x, z, floor, capY, r, col = C.cap) {
    prism(s, x, z, 1.4, 1.1, floor, capY - .8, 8, C.stem);
    prism(s, x, z, r * .55, r, capY - 1.1, capY - .7, 14, 0xf6dcc0, null, false); prism(s, x, z, r, r * .97, capY - .7, capY - .05, 14, col, null, false);
    prism(s, x, z, r * .97, r * .8, capY - .05, capY + .04, 14, col, null, true);
    for (let j = 0; j < 4; j++) { const a = rnd(x, j) * 6.28, rr = r * (.3 + rnd(j, z) * .4); box(s, x + Math.cos(a) * rr - .3, capY + .05, z + Math.sin(a) * rr - .3, x + Math.cos(a) * rr + .3, capY + .5, z + Math.sin(a) * rr + .3, 0xfff0d8); }
  }
  // the hollow log: a long box with a rounded top, dark mouths at both ends. L: { x0, x1, z0, z1, floor, top }
  function hollowLog(s, L) {
    const { x0, x1, z0, z1, floor, top } = L, zc = (z0 + z1) / 2;
    box(s, x0, floor - .2, z0, x1, top - 1, z1, C.bark);
    box(s, x0, top - 1, z0 + 1, x1, top, z1 - 1, C.bark);
    box(s, x0 + 6, top, z0 + 1.6, x0 + 22, top + .3, z1 - 1.6, C.moss);
    for (const x of [x0 - .05, x1 + .05]) { const sgn = x < x0 ? -1 : 1;
      quad(s, ...(sgn < 0 ? [[x, floor, zc - 2], [x, floor, zc + 2], [x, top - 2, zc + 2], [x, top - 2, zc - 2]] : [[x, floor, zc + 2], [x, floor, zc - 2], [x, top - 2, zc - 2], [x, top - 2, zc + 2]]), C.door, 1); }
    for (const x of [x0 + 30, x0 + 34]) prism(s, x, z1 + 1.2, .5, .3, floor, floor + 1.4, 6, C.stem);
  }
  function leafPile(s, x, z, floor, r) {
    for (let j = 0; j < 4; j++) { const rr = r * (1 - j * .22), dx = (rnd(x, j) - .5) * r * .3, dz = (rnd(j, z) - .5) * r * .3;
      prism(s, x + dx, z + dz, rr, rr * .7, floor + j * r * .14, floor + (j + 1) * r * .14, 8, C.leaf[j % 3], null, true, j); }
  }
  function chest(s, x, y, z) { box(s, x - .7, y, z - .5, x + .7, y + .9, z + .5, 0x9a6234); box(s, x - .75, y + .6, z - .55, x + .75, y + .75, z + .55, C.brass); }
  function stump(s, x, z, floor, r, h, col = C.char) { prism(s, x, z, r * 1.3, r, floor - .5, floor + 2, 8, col, null, false); prism(s, x, z, r, r * .8, floor + 2, floor + h, 8, col, null, true); }
  // the old ranger's lookout: four posts, a cabin on top with a roof, a ladder of cross braces
  function lookout(s, T) {
    const { x0, x1, z0, z1, floor, top } = T;
    for (const [x, z] of [[x0, z0], [x1 - .8, z0], [x0, z1 - .8], [x1 - .8, z1 - .8]]) box(s, x, floor, z, x + .8, top, z + .8, C.tower, PLANKX);
    for (let y = floor + 5; y < top - 2; y += 6) { box(s, x0, y, z0, x1, y + .4, z0 + .4, C.tower, PLANKX); box(s, x0, y, z1 - .4, x1, y + .4, z1, C.tower, PLANKX);
      box(s, x0, y + 3, z0, x0 + .4, y + 3.4, z1, C.tower, PLANKX); box(s, x1 - .4, y + 3, z0, x1, y + 3.4, z1, C.tower, PLANKX); }
    box(s, x0 - 1, top - .6, z0 - 1, x1 + 1, top, z1 + 1, C.plank, PLANKX);
    for (const [a, b] of [[[x0 - 1, z0 - 1], [x1 + 1, z0 - 1]], [[x0 - 1, z0 - 1], [x0 - 1, z1 + 1]], [[x1 + 1, z0 - 1], [x1 + 1, z1 + 1]]]) obox(s, a, b, .2, top + 1.1, top + 1.1, .15, C.rope);
    box(s, x0 + 1.5, top, z0 + 1.5, x1 - 1.5, top + 3.2, z0 + 4.5, C.tower, PLANKX);
    const cx = (x0 + x1) / 2, cz = (z0 + z1) / 2; prism(s, cx, cz, (x1 - x0) * .8, .3, top + 3.6, top + 7.5, 4, C.roof, null, true, Math.PI / 4);
    for (const [x, z] of [[x0 + 1.5, z0 + 1.5], [x1 - 1.9, z0 + 1.5], [x0 + 1.5, z1 - 1.9], [x1 - 1.9, z1 - 1.9]]) box(s, x, top, z, x + .4, top + 3.6, z + .4, C.tower);
  }
  function burntGate(s, x, z0, z1, floor) {
    for (const z of [z0, z1]) { box(s, x - 1, floor, z - 1, x + 1, floor + 7, z + 1, C.char); box(s, x - 1.4, floor + 6.6, z - 1.4, x + 1.4, floor + 7.4, z + 1.4, 0x4a3a30); }
    obox(s, [x, z0], [x, (z0 + z1) / 2 + 1], 1, floor + 7.3, floor + 5.5, .8, C.char);
    for (let j = 0; j < 6; j++) { const zz = z0 - 8 + j * 2.6; box(s, x - 1.5 + rnd(j, 1), floor, zz, x + .5 + rnd(j, 2), floor + 1.2 + rnd(j, 3) * 1.5, zz + 1.6, j % 2 ? C.char : 0x5a4a3a); }
  }
  // the beaver dam (a long bank of sticks) and lodge (a stick mound in the pond)
  function dam(s, x0, x1, z0, z1, y) {
    box(s, x0, y - 2, z0, x1, y, z1, C.sticks, DIRTX);
    for (let x = x0; x < x1 - 1; x += 1.3) { const k = rnd(x, z0); obox(s, [x, z0 - .4], [x + 2.4, z1 + .4], .3, y + .1 + k * .3, y + .1, .3, k > .5 ? 0x7a5a38 : 0x9a7a50); }
  }
  function lodge(s, x, z, y, r) { for (let j = 0; j < 3; j++) prism(s, x, z, r * (1 - j * .28), r * (1 - (j + 1) * .28), y + j * 1.4, y + (j + 1) * 1.4, 9, j % 2 ? C.sticks : 0x7a5a38, null, j === 2, j); }
  function stones(s, x0, z0, x1, z1, y) { for (let x = x0; x < x1; x += 1.5) box(s, x, y - 1, z0 + rnd(x, 1) * .4, x + 1.3, y, z1 - rnd(x, 2) * .4, C.stone); }
  function deck(s, x0, z0, x1, z1, y) { box(s, x0, y - .35, z0, x1, y, z1, C.plank, PLANKX); }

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

  /* ---------------- Old Rootback ----------------
     A grey-box tortoise as big as a hill: the origin is the middle of his flat shell top (where Pip stands), facing +z.
     Shell of mossy plates, four bark legs, a stone head, a tail, rocks and an oak on his back. */
  function rootback(R) {
    const s = { P: [], C: [], T: [] }, h = R.legs;
    prism(s, 0, 0, R.r + 1.2, R.r, -3.4, -1.4, 12, 0x6a7a48);                                     // the shell's skirt
    prism(s, 0, 0, R.r, R.r * .97, -1.4, -.02, 12, C.shell, null, false);
    annulus(s, 0, 0, .01, R.r, 0, Math.PI * 2, 0, .1, C.moss);                                    // the flat mossy top Pip walks on
    for (let j = 0; j < 12; j++) { const a = j / 12 * Math.PI * 2; box(s, Math.cos(a) * (R.r - .6) - .5, -1.3, Math.sin(a) * (R.r - .6) - .5, Math.cos(a) * (R.r - .6) + .5, .25, Math.sin(a) * (R.r - .6) + .5, 0x9aa868); }
    prism(s, 0, 0, R.r * .95, R.r * .9, -4.6, -3.4, 12, 0xb8a878, null, false);                   // the belly plate
    for (const [x, z] of [[-3.6, 3], [3.6, 3], [-3.6, -3], [3.6, -3]]) { prism(s, x, z, 1.5, 1.7, -h, -3.2, 8, C.leg); for (let k = 0; k < 4; k++) box(s, x - 1.3 + k * .65, -h, z + 1.1, x - .8 + k * .65, -h + .5, z + 1.9, 0xe8dcc0); }
    box(s, -1.8, -4.4, R.r - .2, 1.8, -1.2, R.r + 3.4, C.skin);                                      // head
    box(s, -1.5, -2.6, R.r + 3.4, 1.5, -1.5, R.r + 3.6, 0x5a5a48);
    for (const x of [-1.25, .85]) box(s, x, -2.4, R.r + 3.42, x + .4, -1.9, R.r + 3.5, 0xffa020);   // amber eyes
    obox(s, [0, -R.r], [0, -R.r - 3], 1, -3.2, -3.8, .9, C.skin);                                     // tail
    for (const [x, z, k] of [[-3.4, -2.2, 1.2], [3, 2.4, 1], [2.6, -3.4, .9]]) box(s, x - k, 0, z - k, x + k, k * 1.4, z + k, 0xb8b4ac);
    prism(s, .4, -.6, 1.3, .9, 0, 7, 7, C.leg);                                                    // the oak on his back
    for (let j = 0; j < 4; j++) { const a = j * 1.6 + .3; obox(s, [.4, -.6], [.4 + Math.cos(a) * 4, -.6 + Math.sin(a) * 4], .7, .6, .1, .6, C.leg); }
    crown(s, .4, -.6, 6.5, 6, 13, 31, { cols: [C.oak, 0x86b034, 0xb0d050], size: .22, dense: 2 });
    box(s, .2, .01, .6, 1.1, 1.3, .8, 0x4a2a18);                                                     // the tiny door in the oak (secret 1)
    return new THREE.Mesh(geo(s.P, s.C, s.T), mat({ grain: 3, tex: true }));
  }

  /* ---------------- the forest's foes (claude/pip-populate-brief.md, Level 4) ----------------
     Real models (src/app.js); brains in the shape shared/play.js runs (as FOLK.snapclaw's).
     FORESTKIT.hog(L, x, z, { r })    Bramblehog: wanders; when Pip comes close it bristles (telegraph), curls into
                                      a prickly ball and rolls at him, then uncurls and rests. Rolled up, a swing
                                      just clinks off it: hit it while it rests.
     FORESTKIT.puff(L, x, z, { r })   Puffcap: keeps about 3.6 m from Pip (where its spore lands), turns to him and
                                      lobs a spore; Pip is hurt if he's still standing where it comes down. */
  const V3 = () => new THREE.Vector3();
  let kinds = false;
  function foeKinds() { if (kinds) return; kinds = true;
    Object.assign(ROOM.FOES, { bramblehog: { name: 'Bramblehog', make: MODELS.makeBramblehog, scale: 1, reach: 1.2 }, puffcap: { name: 'Puffcap', make: MODELS.makePuffcap, scale: 1, reach: 1.2 } }); }
  // wander inside the patrol box, as play.js does for a Thornbug (returns whether it moved)
  function wander(f, dt, c, speed) {
    const m = f.m, [px, pz, pw, pd] = f.patrol; f.wait -= dt;
    const gx = f.goal.x - m.position.x, gz = f.goal.z - m.position.z, gl = Math.hypot(gx, gz);
    if (gl < .3) { if (f.wait <= 0) { f.goal.set(px + .6 + Math.random() * Math.max(0, pw - 1.2), 0, pz + .6 + Math.random() * Math.max(0, pd - 1.2)); f.wait = 1.5 + Math.random() * 2; } return false; }
    const v = new THREE.Vector3(gx / gl, 0, gz / gl); c.turnTo(m, v, Math.min(1, dt * 5)); m.position.addScaledVector(v, speed * dt); return true;
  }
  const ROLL = 7, ROLL_T = 1.1;
  function hogBrain(f, dt, c) {
    const m = f.m, u = m.userData, level = Math.abs(c.W.py - m.position.y) < 2; f.T += dt; f.cd = Math.max(0, f.cd - dt);
    if (f.st === 'tele') { c.turnTo(m, c.toPip, Math.min(1, dt * 6)); if (f.T > .7) { f.st = 'roll'; f.T = 0; f.dir = c.toPip.clone().setY(0).normalize(); u.play?.('roll'); } return false; }
    if (f.st === 'roll') {
      m.position.addScaledVector(f.dir, ROLL * dt);
      if (c.dp < 1.3 && level && !(c.W.dashT > 0) && c.pip.userData.act !== 'roll') { c.hurt(m.position); f.T = ROLL_T; }
      if (f.T >= ROLL_T) { f.st = 'rest'; f.T = 0; u.play?.('uncurl'); }
      return true;
    }
    if (f.st === 'rest') { if (f.T > 1.4) { f.st = 'walk'; f.T = 0; } return false; }
    if (c.near && c.dp < 7 && c.dp > 1.5 && level && f.cd <= 0 && f.m.visible) { f.st = 'tele'; f.T = 0; f.cd = 3.2; u.play?.('telegraph'); return false; }
    return wander(f, dt, c, 1.2);
  }
  function hog(L, x, z, o = {}) {
    foeKinds(); const f = FOLK.foe(L, 'bramblehog', x, z, { r: o.r ?? 4 });
    Object.assign(f, { st: 'walk', T: 0, cd: 0, brain: hogBrain, guardSay: "Ouch! It's all prickles when it's rolled up. Hit it while it rests." });
    f.guard = f => f.st === 'roll' || f.st === 'tele';
    f.reset = f => { f.st = 'walk'; f.T = 0; f.m.userData.play?.('uncurl'); };
    return f;
  }
  const SPORE = 3.6, SPORE_T = 1.05;   // the spore lands 3.6 m in front of the cap, about a second after it leaves
  function puffBrain(f, dt, c) {
    const m = f.m, u = m.userData, level = Math.abs(c.W.py - m.position.y) < 1.6; f.cd = Math.max(0, f.cd - dt);
    if (f.lob !== undefined) {
      f.lob += dt;
      if (!f.landed && f.lob > .36 + SPORE_T) { f.landed = true; const p = c.pip.position;
        if (Math.hypot(p.x - f.spot.x, p.z - f.spot.z) < 1.4 && Math.abs(c.W.py - f.spot.y) < 1.5 && !(c.W.dashT > 0) && c.pip.userData.act !== 'roll') c.hurt(f.spot); }
      if (f.lob > 1.6) f.lob = undefined;
      return false;
    }
    if (c.near && c.dp < 7 && level) {
      c.turnTo(m, c.toPip, Math.min(1, dt * 4));
      const fw = new THREE.Vector3(Math.sin(m.rotation.y), 0, Math.cos(m.rotation.y)), aim = fw.dot(c.toPip.clone().setY(0).normalize());
      if (c.dp > 2.6 && c.dp < 4.8 && aim > .94 && f.cd <= 0) { u.play?.('lob'); f.lob = 0; f.landed = false; f.cd = 2.6;
        f.spot = m.position.clone().addScaledVector(fw, SPORE); return false; }
      const away = c.dp < 2.6 ? -1 : c.dp > 4.8 ? 1 : 0;   // waddle to where its spore lands on him
      if (away) { m.position.addScaledVector(c.toPip.clone().setY(0).normalize(), away * .9 * dt); return true; }
      return false;
    }
    return wander(f, dt, c, .7);
  }
  function puff(L, x, z, o = {}) {
    foeKinds(); const f = FOLK.foe(L, 'puffcap', x, z, { r: o.r ?? 3 });
    Object.assign(f, { cd: 1 + Math.random(), lob: undefined, brain: puffBrain });
    f.reset = f => { f.lob = undefined; };
    return f;
  }
  // a smashable bramble wall (a crack: solid until three swings), drawn as its own mesh so it can go
  function crackWall(x0, z0, x1, z1, floor) {
    const s = { P: [], C: [], T: [] }; brambleWall(s, x0, z0, x1, z1, floor, true);
    const m = new THREE.Mesh(geo(s.P, s.C, s.T), mat({ grain: 3, tex: true })), cells = [];
    for (let z = Math.floor(z0); z < Math.ceil(z1); z++) for (let x = Math.floor(x0); x < Math.ceil(x1); x++) cells.push([x, z]);
    return { cells, cx: (x0 + x1) / 2, cz: (z0 + z1) / 2, m, r: Math.max(x1 - x0, z1 - z0) / 2 + 1.6 };
  }
  // the Glimmerwing nest on the crown deck: a ring of twigs and down
  function nest(s, x, y, z) { prism(s, x, z, 1.9, 1.5, y, y + .5, 9, C.sticks); prism(s, x, z, 1.4, 1.1, y + .1, y + .35, 9, 0xf0e6d0); }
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
  return { bark, root, clump, hog, puff, crackWall, nest, plantRules, C, sinks, box, quad, prism, annulus, obox, crown, trunk, ringDeck, ropeBridge, fungusSteps, greatTree, innerRamp, branch, brambleWall, den, mushroom,
    hollowLog, leafPile, chest, stump, lookout, burntGate, dam, lodge, stones, deck, shafts, fallSheet, rootback };
})();
