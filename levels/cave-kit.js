/* ======================= levels/cave-kit.js =======================
   The built pieces of Lantern Deep (Level 5), after Christopher's own cave sheet (art/reference/epic/K6_cave_kit.png):
   rock spikes and hanging spikes, crystals, giant and small glowcaps, the mine door, the cart, its rails on trestles,
   the Vault's round door, echo stones, the root curtain, Grandcap asleep, Digby's camp, lamps, bridges of light, the
   moonbeam.

   Two kinds of sink, one of each per area: lit pieces (rock, wood) and glowing pieces (glowcaps, crystals, the door's
   lines), which are drawn at their own brightness whatever the light, so they glow in the dark cave. The building blocks
   (beam, tube, rope, rock, leaf) come from FORESTKIT. */
const CAVEKIT = (() => {
  const { geo, TILE } = LAND, K = new Proxy({}, { get: (t, k) => FORESTKIT[k] });   // (forest-kit.js comes after this file on the page: look its pieces up when used)
  const C = {
    rock: 0xe8dcd4, rockL: 0xfff4e8, rockD: 0xbcb0b4, wood: 0xe0a468, woodD: 0xc48a56, iron: 0x8c8078, ironD: 0x6a605c, brass: 0xf0b43c, moss: 0x4fae8a, mossL: 0x74d0a0,
    cap: 0x2fb9b4, capL: 0x55d8cc, capD: 0x1f8f96, patch: 0xe8f6d8, gill: 0x9ffff0, gillD: 0x36d8c8, stem: 0xd8d4cc, crystal: [0xff5a86, 0x5aa8ff, 0xffd44a],
    ink: 0x14141c, puff: 0xe23e2a, puffS: 0xffd49a, lamp: 0xffc870, ghost: 0x7ff0e0, root: 0xb8987a, stone: 0xc8b49a, stoneD: 0xa49080
  };
  const RX = [TILE.cave, 4.5];   // his cave rock painting, on every stone here
  const rnd = (a, b) => LAND.h1(a * 1.37 + 3.1, b * 2.11 + 7.7);
  /* sinks: lit and glowing, one each per area */
  function sinks(area = 144) {
    const lit = K.sinks(area), glow = new Map();
    const g = (x, z) => { const k = Math.floor(x / area) + ',' + Math.floor(z / area); let s = glow.get(k); if (!s) glow.set(k, s = { P: [], C: [], T: [] }); return s; };
    const meshes = () => [...lit.meshes(), ...[...glow.values()].filter(s => s.P.length).map(s => new THREE.Mesh(geo(s.P, s.C), glowMat()))];
    return { at: lit.at, glow: g, meshes };
  }

  // glowing things: their own colour, a little brighter on top and at the edges of the shape, so the facets still read
  let GM = null; function glowMat() { if (GM) return GM; GM = new THREE.MeshBasicMaterial({ vertexColors: true, toneMapped: false }); GM.onBeforeCompile = sh => { sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vGW;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvGW = (modelMatrix * vec4(position, 1.)).xyz;');
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vGW;').replace('#include <color_fragment>', '#include <color_fragment>\n{ vec3 n = normalize(cross(dFdx(vGW), dFdy(vGW))); diffuseColor.rgb *= .62 + .42 * (n.y * .5 + .5) + .16 * dot(n, vec3(-.6, 0., .8)); }'); }; return GM; }

  const tuft = (s, x, y, z, r, hex = C.moss, n = 5) => { for (let j = 0; j < n; j++) { const a = j * 2.4 + x, q = .5 + .6 * rnd(j, x + z); K.leaf(s, [x + Math.cos(a) * r * .5, y + r * .3, z + Math.sin(a) * r * .5], a, .6, r * 1.5 * q, j % 2 ? hex : C.mossL, 1, .3); } };
  /* a rock spike: a stack of slabs, each a little smaller and turned, to a point; smaller spikes and boulders at its foot, moss on them */
  function stalagmite(s, x, z, y, r, h, hex = C.rock, plain = false) {
    const sd = rnd(x, z), N = Math.max(3, Math.min(6, Math.round(h / 2.4))), ax = (rnd(z, x) - .5) * .16 * h, az = (rnd(x + 3, z) - .5) * .16 * h, pts = [[x, y - .6, z]], rr = [r * 1.12];
    for (let k = 1; k <= N; k++) { const t = k / N, w = r * Math.pow(1 - t, .85) + .05, p = [x + ax * t * t, y + h * t, z + az * t * t]; if (k < N) { pts.push([p[0], p[1] - h / N * .22, p[2]], p); rr.push(w * 1.14 + .12, w * .9); } else { pts.push(p); rr.push(.04); } }
    K.tube(s, pts, rr, 7, [hex, K.mixHex(hex, C.rockD, .45), hex, C.rockL], { jit: .13, vary: .24, turn: sd * 6, tile: TILE.cave, S: 4.5 });
    if (plain) return;
    for (let j = 0; j < 4; j++) { const a = sd * 6 + j * 1.6, d = r * (.95 + .25 * rnd(j, x)), px = x + Math.cos(a) * d, pz = z + Math.sin(a) * d; if (j % 2) { const H = h * (.25 + .2 * rnd(j, z)), q = r * .34; K.tube(s, [[px, y - .4, pz], [px + (px - x) * .1, y + H * .55, pz + (pz - z) * .1], [px + (px - x) * .16, y + H, pz + (pz - z) * .16]], [q * 1.2, q * .8, .03], 6, [hex, C.rockL], { jit: .14, vary: .2, tile: TILE.cave, S: 4.5 }); }
      else K.rock(s, px, y + r * .1, pz, r * .5, r * .42, r * .5, hex, null, Math.round(x + j * 3), { fine: 0, moss: C.moss, mossAt: .72 }); }
    tuft(s, x + r * 1.1, y, z + r * .6, .5); if (r > 1.9) tuft(s, x - r * 1.0, y, z + r * .8, .6);
  }
  /* rock hanging from the dark overhead: a ledge with spikes under it. y: its tip's height */
  function hanging(s, x, z, y, r, h) { const N = 4, pts = [], rr = []; for (let k = 0; k <= N; k++) { const t = k / N; pts.push([x + Math.sin(t * 3 + x) * r * .16, y + h * (1 - t), z + Math.cos(t * 2 + z) * r * .16]); rr.push(k === N ? .05 : r * (k ? Math.pow(1 - t, .8) * .75 : 1.25)); } K.tube(s, pts.reverse(), rr.reverse(), 7, [C.rockL, C.rock, C.rockD, C.rockD], { jit: .13, vary: .2, tile: TILE.cave, S: 5 });
    for (let j = 0; j < 4; j++) { const a = j * 1.7 + x, d = r * .95, q = h * (.3 + .3 * rnd(j, z)); K.tube(s, [[x + Math.cos(a) * d, y + h - q, z + Math.sin(a) * d], [x + Math.cos(a) * d, y + h - q * .4, z + Math.sin(a) * d], [x + Math.cos(a) * d * .9, y + h + .4, z + Math.sin(a) * d * .9]], [.05, r * .22, r * .34], 6, [C.rock, C.rockD], { jit: .12 }); } }
  /* a crystal: a tall glowing hexagonal point, smaller ones leaning out of a nest of dark rocks (s: lit sink for the rocks) */
  function crystal(sg, x, z, y, h, r, hex, s) {
    if (h > 4) LAND.glow(x, y + h * .5, z, 9, hex, 1.5, 1);
    const pt = (bx, bz, tx, tz, y0, H, R, tw) => { const n = 6, dx = tx - bx, dz = tz - bz, ring = (t, q) => Array.from({ length: n }, (_, j) => { const a = j / n * 6.283 + tw, w = 1 + (j % 2 ? .1 : -.06); return [bx + dx * t + Math.cos(a) * R * q * w, y0 + H * t, bz + dz * t + Math.sin(a) * R * q * w]; }), A = ring(0, .82), B = ring(.7, 1), T = [tx, y0 + H, tz];
      for (let j = 0; j < n; j++) { const m = (j + 1) % n, k = [1.02, .84, .95, .78, 1.08, .9][j]; K.quad(sg, A[m], A[j], B[j], B[m], hex, k); K.tri(sg, B[m], B[j], T, K.mixHex(hex, 0xffffff, .32), k + .08); } };
    pt(x, z, x + .1 * r, z, y - .2, h, r, .3);
    for (let j = 0; j < 5; j++) { const a = j * 1.26 + x, H = h * (.32 + .28 * rnd(x, j)), bx = x + Math.cos(a) * r * .85, bz = z + Math.sin(a) * r * .85; pt(bx, bz, bx + Math.cos(a) * H * .42, bz + Math.sin(a) * H * .42, y - .2, H, r * (.3 + .14 * rnd(j, z)), a); }
    if (s) for (let j = 0; j < 6; j++) { const a = j * 1.05 + .4 + z, d = r * 1.55; K.rock(s, x + Math.cos(a) * d, y + .1, z + Math.sin(a) * d, r * .55, r * .42, r * .55, C.rockD, RX, Math.round(x + j), { fine: 0, moss: C.moss, mossAt: .75 }); }
  }
  /* a giant glowcap: a thick pale stem, a wide cap whose top is the floor at `top` (radius r), bright fans of gills under it */
  function glowcap(s, sg, x, z, base, top, r) {
    LAND.glow(x, top - 1.2, z, r * 3.6, C.capL, 1.4, .8); const n = 16, sd = rnd(x, z) * 6, sr = r * .24, yG = top - 1.0;
    K.tube(s, [[x, base - .6, z], [x + .1, base + (yG - base) * .35, z], [x, yG - .1, z]], [sr * 1.7, sr * 1.1, sr * 1.15], 9, [C.stem, 0xc4c0bc], { jit: .06, tile: -1 }); K.tube(s, [[x, yG - .95, z], [x, yG - .55, z]], [sr * 1.35, sr * 1.2], 9, 0xece8dc, { jit: .08 });
    const R = [[1.04, -1.02], [1.08, -.72], [.97, -.16], [.6, .01], [0, .03]], q = (i, j) => { const a = (j % n) / n * 6.28319 + sd, k = R[i][0] * (i < 3 ? 1 + .03 * Math.sin(j % n * 2.4 + sd) : 1); return [x + Math.cos(a) * r * k, top + R[i][1] + (i < 2 ? .06 * Math.sin(j % n * 1.7) : 0), z + Math.sin(a) * r * k]; };
    for (let j = 0; j < n; j++) { const v = .9 + .16 * rnd(j, sd); K.quad(sg, q(0, j + 1), q(0, j), q(1, j), q(1, j + 1), C.capD, v); K.quad(sg, q(1, j + 1), q(1, j), q(2, j), q(2, j + 1), j % 3 ? C.cap : 0x28a8a8, v); K.quad(sg, q(2, j + 1), q(2, j), q(3, j), q(3, j + 1), j % 2 ? C.cap : 0x38c4bc, v * .98); K.tri(sg, q(3, j + 1), q(3, j), q(4, j), j % 2 ? C.capL : 0x48ccc4, v);
      const a = (j + .5) / n * 6.28319 + sd, g = (b, d, y) => [x + Math.cos(b) * d, y, z + Math.sin(b) * d], a0 = j / n * 6.28319 + sd, a1 = (j + 1) / n * 6.28319 + sd, i0 = g(a0, sr, yG + .28), i1 = g(a1, sr, yG + .28), m = g(a, r * .98, yG + .2), im = g(a, sr, yG + .5); K.quad(sg, i0, q(0, j), m, im, C.gill, .98); K.quad(sg, im, m, q(0, j + 1), i1, C.gillD, .86); }
    for (let j = 0; j < 12; j++) { const a = j * 2.39996 + sd, d = r * (.24 + .72 * Math.sqrt((j + .5) / 12)), p = r * (.05 + .05 * rnd(j, sd)), cx = x + Math.cos(a) * d, cz = z + Math.sin(a) * d, hh = k => { const f = k / r; return top + (f > .97 ? -.16 - (f - .97) * 5 : f > .6 ? .01 - (f - .6) / .37 * .17 : .02) + .02; }; const e = Array.from({ length: 5 }, (_, i) => { const b = i / 5 * 6.283 + j, w = p * (.75 + .5 * rnd(i, j)), px = cx + Math.cos(b) * w, pz = cz + Math.sin(b) * w; return [px, hh(Math.hypot(px - x, pz - z)), pz]; }); for (let i = 0; i < 5; i++) K.tri(sg, [cx, hh(d) + .03, cz], e[(i + 1) % 5], e[i], C.patch, .92 + .08 * (i % 2)); }
    if (base > -1.5) return; for (let j = 0; j < 4; j++) { const a = j * 1.6 + sd; K.rock(s, x + Math.cos(a) * sr * 1.8, .05, z + Math.sin(a) * sr * 1.8, .7, .5, .7, C.rock, RX, j + 3, { fine: 0, moss: C.moss }); }
  }
  /* a small cluster of glowcaps on the floor: leaning stems, domed caps, bright under the rim, a mossy stone (s: lit sink) */
  function smallCaps(sg, x, z, y, n = 3, s) {
    LAND.glow(x, y + .8, z, 5.5, C.capL, 1.1, .5); const N = 7;
    for (let j = 0; j < n; j++) { const a = j * 2.3 + rnd(x, j) * 2, d = j ? .45 + j * .3 : .1, h = (j ? .45 : .95) + rnd(x + j, z) * (j ? .55 : .8), r = (j ? .24 : .42) + rnd(z + j, x) * .22, bx = x + Math.cos(a) * d, bz = z + Math.sin(a) * d, cx = bx + Math.cos(a) * h * .22, cz = bz + Math.sin(a) * h * .22, Y = y + h;
      K.tube(sg, [[bx, y - .1, bz], [bx + (cx - bx) * .3, y + h * .5, bz + (cz - bz) * .3], [cx, Y, cz]], [r * .26, r * .2, r * .2], 5, 0xb4d8d4, { jit: .05 });
      const q = (k, R, yy) => [cx + Math.cos(k / N * 6.283 + a) * R, Y + yy, cz + Math.sin(k / N * 6.283 + a) * R]; for (let k = 0; k < N; k++) { const v = .88 + .2 * rnd(k, j + x); K.tri(sg, [cx, Y - .02, cz], q(k, r * 1.02, -r * .2), q(k + 1, r * 1.02, -r * .2), k % 2 ? C.gill : C.gillD, 1); K.quad(sg, q(k + 1, r * 1.04, -r * .2), q(k, r * 1.04, -r * .2), q(k, r * .82, r * .28), q(k + 1, r * .82, r * .28), C.cap, v); K.tri(sg, q(k + 1, r * .82, r * .28), q(k, r * .82, r * .28), [cx, Y + r * .66, cz], k % 3 === 1 ? C.patch : C.capL, v); } }
    if (s) { const a = rnd(z, x) * 6; K.rock(s, x + Math.cos(a) * .7, y + .04, z + Math.sin(a) * .7, .42, .34, .4, C.rock, RX, Math.round(x), { fine: 0, moss: C.moss, mossAt: .6 }); tuft(s, x - Math.cos(a) * .6, y, z - Math.sin(a) * .6, .38, C.moss, 4); }
  }

  /* ---------------- the mine ---------------- */
  const stud = (s, p, o, r = .1) => { const u = K.unit(K.cross(o, Math.abs(o[1]) > .9 ? [1, 0, 0] : [0, 1, 0])), v = K.cross(o, u), e = j => { const a = j * 1.5708 + .78; return K.vadd(K.vadd(p, u, Math.cos(a) * r), v, Math.sin(a) * r); }, t = K.vadd(p, o, r * .8); for (let j = 0; j < 4; j++) K.tri(s, t, e(j), e(j + 1), C.brass, .85 + .1 * j); };
  // a stone foot for a post
  const foot = (s, x, y, z, w) => { const q = (a, k, h) => [x + (a === 0 || a === 3 ? -1 : 1) * w * k, y + h, z + (a < 2 ? -1 : 1) * w * k]; for (let a = 0; a < 4; a++) { const b = (a + 1) % 4; K.quad(s, q(b, 1, -.5), q(a, 1, -.5), q(a, .78, .55), q(b, .78, .55), C.stone, [.86, .92, 1, .8][a]); } K.quad(s, q(0, .78, .55), q(3, .78, .55), q(2, .78, .55), q(1, .78, .55), 0xd4c4ac, 1); };
  /* the cart's track along a sampled path [{x, z, y}]: rails, thick sleepers with bolts, two long beams, and trestles down to stone feet */
  function track(s, pts, ground) {
    const N = pts.length, P = (k, o, h) => { k = Math.max(0, Math.min(N - 1, k)); const a = pts[Math.max(0, k - 1)], b = pts[Math.min(N - 1, k + 1)], l = Math.hypot(b.x - a.x, b.z - a.z) || 1; return [pts[k].x - (b.z - a.z) / l * o, pts[k].y + h, pts[k].z + (b.x - a.x) / l * o]; };
    for (let k = 0; k < N; k++) { const q = rnd(k, N), t = (q - .5) * .1; K.beam(s, P(k, -1.35 - q * .1, -.98 + t * .3), P(k, 1.35 + rnd(N, k) * .1, -.98 - t * .3), .5, .2, k % 3 ? C.wood : C.woodD, { up: [0, 1, 0] }); }
    for (let k = 0; k + 1 < N; k += 2) { const m = Math.min(N - 1, k + 2); for (const o of [-.75, .75]) { K.beam(s, P(k, o, -.78), P(m, o, -.78), .16, .2, C.iron, { tile: -1, up: [0, 1, 0], end: C.iron }); } }
    for (let k = 0; k + 1 < N; k += 4) { const m = Math.min(N - 1, k + 4); for (const o of [-.95, .95]) K.beam(s, P(k, o, -1.24), P(m, o, -1.24), .26, .34, C.woodD, { up: [0, 1, 0] }); }
    let last = null; for (let k = 2; k < N - 1; k += 7) { const g = ground(pts[k].x, pts[k].z), H = pts[k].y - 1.4 - g; if (H < .5) { last = null; continue; } const sp = Math.min(1.3, .25 + H * .06), top = o => P(k, o * 1.05, -1.4), bot = o => { const p = P(k, o * (1.05 + sp), 0); p[1] = g; return p; };
      K.beam(s, P(k, -1.5, -1.48), P(k, 1.5, -1.48), .36, .34, C.wood); const leg = (o, h) => K.mixv(bot(o), top(o), h);
      for (const o of [-1, 1]) { K.beam(s, K.vadd(bot(o), [0, .3, 0]), top(o), .34, .34, C.woodD); const b = bot(o); foot(s, b[0], g, b[2], .42); }
      const nb = Math.max(1, Math.round(H / 5)); for (let j = 0; j < nb; j++) { const h0 = .08 + .86 * j / nb, h1 = .08 + .86 * (j + 1) / nb; K.beam(s, leg(-1, h0), leg(1, h1), .16, .2, C.wood); if (H > 2.5) K.beam(s, leg(1, h0), leg(-1, h1), .16, .2, C.wood); if (j) K.beam(s, leg(-1, h0), leg(1, h0), .22, .22, C.wood); }
      if (last && H > 3) { const o = k % 2 ? 1 : -1, A = K.mixv(last.bot(o), last.top(o), .55); K.beam(s, A, leg(o, .96), .14, .2, C.woodD); } last = { bot, top }; }
  }
  /* the mine cart (its own mesh, origin at the middle of its floor, facing +z): 2.6 wide, 3.6 long, sides low enough to see Pip over */
  function cart() {
    const s = { P: [], C: [], T: [] }, B = [[-1.12, -1.6], [1.12, -1.6], [1.12, 1.6], [-1.12, 1.6]], T = [[-1.42, -1.95], [1.42, -1.95], [1.42, 1.95], [-1.42, 1.95]], at = (j, h) => { const t = (h + .3) / 1.3; return [B[j][0] + (T[j][0] - B[j][0]) * t, h, B[j][1] + (T[j][1] - B[j][1]) * t]; };
    for (let j = 0; j < 6; j++) { const x = -1.12 + (j + .5) * 2.24 / 6; K.beam(s, [x, -.07, -1.66], [x, -.07, 1.66], .35, .14, C.wood, { up: [0, 1, 0] }); }
    K.beam(s, [0, -.3, -1.75], [0, -.3, 1.75], 1.9, .3, C.ironD, { tile: -1, end: C.ironD });
    for (let j = 0; j < 4; j++) { const m = (j + 1) % 4, o = K.unit(K.cross(K.vsub(at(m, 0), at(j, 0)), K.vsub(at(j, 1), at(j, 0)))).map(v => -v), out = K.dot(o, at(j, .5)) < 0 ? o.map(v => -v) : o;
      for (let k = 0; k < 3; k++) { const h = -.16 + k * .36; K.beam(s, at(j, h), at(m, h), .33, .13, k % 2 ? C.wood : 0xcc8c50, { up: out }); K.beam(s, at(j, h), at(m, h), .33, .1, C.woodD, { up: out }); }
      K.beam(s, K.vadd(at(j, .95), out, .02), K.vadd(at(m, .95), out, .02), .3, .24, 0xe8ac6c, { up: out }); K.beam(s, K.vadd(at(j, -.28), out, .05), K.vadd(at(m, -.28), out, .05), .2, .12, C.iron, { tile: -1, up: out, end: C.iron });
      const L = Math.hypot(...K.vsub(at(m, 0), at(j, 0))), d = K.unit(K.vsub(at(m, 0), at(j, 0))); for (const u of [.18, L - .18]) { const f = h => K.vadd(K.mixv(at(j, h), at(m, h), u / L), out, .1); K.beam(s, f(-.36), f(1.09), .3, .07, C.iron, { tile: -1, up: out, end: C.iron }); for (const h of [-.2, .95]) stud(s, K.vadd(f(h), out, .04), out, .09); } void d; }
    for (const x of [-1.12, 1.12]) for (const z of [-1.05, 1.05]) { const sx = Math.sign(x); K.tube(s, [[x - .13, -.42, z], [x + .13, -.42, z]], .44, 12, C.stoneD, { jit: .02, capA: 0xb4a494, capB: 0xb4a494, rings: true }); K.tube(s, [[x + sx * .1, -.42, z], [x + sx * .22, -.42, z]], .18, 8, C.iron, { jit: 0, capA: C.iron, capB: C.iron }); stud(s, [x + sx * .22, -.42, z], [sx, 0, 0], .13); }
    // a lamp on its nose
    K.beam(s, [0, .9, 1.95], [0, 1.0, 2.3], .1, .1, C.ironD, { tile: -1 }); const g = { P: [], C: [], T: [] }; K.rock(g, 0, .78, 2.32, .17, .22, .17, 0xffd890, null, 4, { fine: 0 }); K.tube(s, [[0, .98, 2.32], [0, 1.12, 2.32]], [.22, .06], 6, C.ironD, { jit: 0, capB: C.ironD });
    const m = new THREE.Mesh(geo(s.P, s.C, s.T), K.pieceMat()); m.add(new THREE.Mesh(geo(g.P, g.C), glowMat())); return m;
  }
  // a lamp: a hanging glass with a warm heart (it hangs from p by a short chain)
  function lamp(s, sg, p, r = 7, drop = .5) { K.tube(s, [p, [p[0], p[1] - drop, p[2]]], .04, 4, C.ironD, { jit: 0 }); const y = p[1] - drop; K.tube(s, [[p[0], y + .12, p[2]], [p[0], y - .08, p[2]]], [.07, .3], 6, C.ironD, { jit: 0, capB: C.ironD, capA: C.ironD }); K.rock(sg, p[0], y - .34, p[2], .21, .27, .21, 0xffdf9a, null, 3, { fine: 0 }); K.tube(s, [[p[0], y - .58, p[2]], [p[0], y - .68, p[2]]], [.22, .14], 6, C.ironD, { jit: 0, capB: C.ironD, capA: C.ironD }); LAND.glow(p[0], y - .3, p[2], r, C.lamp, 1.5, .8); }
  // a basket of embers on three legs
  function brazier(s, sg, x, y, z) { const q = (a, r, h) => [x + Math.cos(a) * r, y + h, z + Math.sin(a) * r]; for (let j = 0; j < 8; j++) { const a = j / 8 * 6.283; K.beam(s, q(a, .3, .55), q(a, .52, 1.3), .09, .06, C.iron, { tile: -1 }); } for (const [r, h] of [[.54, 1.28], [.42, .9]]) K.tube(s, [[x, y + h - .06, z], [x, y + h + .06, z]], r, 10, C.iron, { jit: 0 }); K.tube(s, [[x, y + .45, z], [x, y + .58, z]], [.2, .34], 8, C.ironD, { capA: C.ironD, capB: C.ironD }); for (let j = 0; j < 3; j++) K.beam(s, q(j * 2.09, .5, 0), q(j * 2.09, .12, .55), .1, .1, C.iron, { tile: -1 }); for (let j = 0; j < 7; j++) { const a = j * 2.4; K.rock(sg, x + Math.cos(a) * .22, y + .95 + .12 * (j % 3), z + Math.sin(a) * .22, .17, .15, .17, [0xff8a30, 0xffc050, 0xff6a24][j % 3], null, j, { fine: 0 }); }
    for (let j = 0; j < 5; j++) { const a = j * 1.26, h = 1.5 + .45 * rnd(j, x); K.tube(sg, [q(a, .16, 1.0), q(a, .2, 1.25), q(a + .5, .06, h)], [.13, .15, .02], 4, [0xffa040, 0xffd060], { jit: .1 }); } LAND.glow(x, y + 1.3, z, 10, 0xffa858, 1.9, 1); }
  /* the mine door at the west end: three timber frames going back into the dark, the front one broad, with braces, straps, bolts and
     stone feet, boulders heaped round it. x0: its back, x1: its front; z0, z1: the opening; y: the floor, h: the headroom */
  function mineDoor(s, sg, x0, x1, z0, z1, y, h) {
    const o = [1, 0, 0], zc = (z0 + z1) / 2;
    for (const [x, w] of [[x1 + .2, 1], [x1 - 2, .7], [x1 - 4, .7]]) { for (const [z, sd] of [[z0 - w / 2, -1], [z1 + w / 2, 1]]) { K.beam(s, [x, y + .3, z + sd * .35], [x, y + h, z], w, w * .9, C.wood, { up: o }); foot(s, x, y, z + sd * .38, w * .72); K.beam(s, [x + .1, y + h - 1.7, z], [x + .1, y + h - .1, z - sd * 1.6], w * .5, w * .5, C.woodD, { up: o }); if (w === 1) for (const hh of [1.6, 3.4]) stud(s, [x + .46, y + hh, z + sd * .2], o, .16); }
      K.beam(s, [x, y + h + .45, z0 - 1.6], [x, y + h + .45, z1 + 1.6], w * 1.05, w * 1.1, 0xeab074, { up: o }); if (w === 1) for (const sd of [-1, 1]) { const z = zc + sd * ((z1 - z0) / 2 + .2); K.beam(s, [x + .52, y + h - .12, z], [x + .52, y + h + 1.0, z], .5, .1, C.iron, { tile: -1, up: o, end: C.iron }); stud(s, [x + .58, y + h + .45, z], o, .16); stud(s, [x + .5, y + h + .45, z + sd * .9], o, .2); } }
    for (let j = 0; j < 7; j++) { const z = z0 - .3 + (z1 - z0 + .6) * j / 6; K.beam(s, [x0, y + h + .55, z], [x1, y + h + .55, z], .98, .12, C.woodD, { up: [0, 1, 0], k: .7, end: 0x6a4a30 }); }
    for (const sd of [-1, 1]) for (let j = 0; j < 4; j++) { const z = sd < 0 ? z0 - .75 : z1 + .75; K.beam(s, [x0, y + .8 + j * 1.3, z], [x1, y + .8 + j * 1.3, z], 1.2, .1, C.woodD, { up: [0, 0, 1], k: .55 }); }
    K.quad(s, [x0 - .1, y, z1], [x0 - .1, y, z0], [x0 - .1, y + h, z0], [x0 - .1, y + h, z1], 0x0a0c18, 1);
    for (const [x, dz, yy, r] of [[.3, -2.6, .4, 1.7], [-.6, -3.4, 2.4, 1.9], [-.8, -2.9, 4.6, 1.8], [-.9, -1.7, 6.0, 1.3], [-.8, 2, 6.1, 1.4], [-.6, 3.1, 4.9, 1.9], [-.4, 3.5, 2.6, 1.8], [.4, 2.8, .4, 1.6]]) { const z = dz < 0 ? z0 + dz + .3 : dz < 1 ? zc + dz : z1 + dz - .3; K.rock(s, x1 + x, y + yy, z, r, r * .92, r, [C.rock, C.rockL, C.rockD][Math.round(yy * 3) % 3], RX, Math.round(yy * 5 + z), { fine: 1, moss: C.moss, mossAt: .72 }); }
    lamp(s, sg, [x1 + .9, y + h + .1, zc], 9, .7); brazier(s, sg, x1 + 1.9, y, z1 + 1.9);
  }
  // a platform of boards with a log along its edges, and a lamp on a post at one corner
  function platform(s, sg, x0, z0, x1, z1, y, post) { K.boards(s, x0, z0, x1, z1, y + .06, C.wood, { w: .7, under: false }); for (const z of [z0, z1]) K.beam(s, [x0 - .2, y - .02, z], [x1 + .2, y - .02, z], .34, .24, C.woodD); if (post) { const [x, z, dx] = post; K.beam(s, [x, y - .2, z], [x, y + 3.5, z], .26, .26, C.woodD); K.beam(s, [x - dx * .3, y + 3.3, z], [x + dx * 1.2, y + 3.3, z], .2, .2, C.wood); K.beam(s, [x, y + 2.6, z], [x + dx * .8, y + 3.25, z], .14, .14, C.wood); foot(s, x, y, z, .34); lamp(s, sg, [x + dx * 1.05, y + 3.2, z], 9, .35); } }
  const crate = (s, x, y, z, w, a = .2) => { const d = [Math.cos(a), 0, Math.sin(a)], t = [-d[2], 0, d[0]], p = (u, v, h) => [x + d[0] * u + t[0] * v, y + h, z + d[2] * u + t[2] * v], h = w / 2; for (const [o, sg] of [[d, 1], [d, -1], [t, 1], [t, -1]]) { const q = o === d ? (u, v) => p(sg * h, u, v) : (u, v) => p(u, sg * h, v), up = o.map(v => v * sg); for (let j = 0; j < 3; j++) K.beam(s, q(-h, w * (j + .5) / 3), q(h, w * (j + .5) / 3), w / 3 - .03, .07, C.wood, { up }); for (const e of [-1, 1]) K.beam(s, q(e * (h - .08), 0), q(e * (h - .08), w), .18, .16, C.woodD, { up }); } for (let j = 0; j < 3; j++) K.beam(s, p(-h, w * (j / 3 - .333), w), p(h, w * (j / 3 - .333), w), w / 3 - .03, .08, C.wood, { up: [0, 1, 0] }); };
  const barrel = (s, x, y, z, r, h) => { K.tube(s, [[x, y, z], [x, y + h * .28, z], [x, y + h * .72, z], [x, y + h, z]], [r * .82, r, r, r * .82], 10, C.wood, { tile: TILE.plank, S: 2, jit: .02, vary: .3, capB: 0xc89058 }); for (const t of [.2, .78]) K.tube(s, [[x, y + h * t - .05, z], [x, y + h * t + .05, z]], r * 1.0, 10, C.iron, { jit: 0 }); };

  /* ---------------- the Vault ----------------
     The round door on the island's crag: a wheel of cut stone with four pointed bosses, brass studs and a brass star, thin
     channels of light and a crystal at its heart. x0..x1, z1: the crag's face; door: { y, r } */
  function vault(s, sg, x0, z0, x1, z1, y0, y1, door) {
    const cx = (x0 + x1) / 2, cy = door.y + door.r, R = door.r; LAND.glow(cx, cy, z1 + 2.5, 18, 0x7ff0e8, 1.4, .22); LAND.glow(cx, cy, z1 + 1.6, 4, 0x9ffff4, 1, .6);
    // the crag: slabs of rock heaped behind and beside
    for (const [x, y, z, r, k] of [[x0 + 1, y1 - 2, z1 - 3, 4.2, 1], [x0 + 6, y1 + .5, z1 - 4, 4.6, 0], [cx + 1, y1 + 2.2, z1 - 4.6, 5.4, 1], [x1 - 5, y1 + .2, z1 - 4, 4.4, 2], [x1 - .5, y1 - 3, z1 - 3, 4.2, 0], [x0 - .6, 7, z1 - 2.6, 4, 2], [x1 + .8, 8, z1 - 2.8, 4.2, 1], [x0, y0 + .6, z1 - .2, 2.8, 0], [x1, y0 + .6, z1 - .2, 2.9, 2], [x0 + 3, y1 - 1, z0 + 2, 4, 1], [x1 - 4, y1 - 1, z0 + 2, 4, 0]]) K.rock(s, x, y, z, r, r * 1.05, r, [C.rockL, C.rock, C.rockD][k], RX, Math.round(x * 3 + y), { moss: C.moss, mossAt: .72 });
    const P3 = (a, r, d) => [cx + Math.cos(a) * r, cy + Math.sin(a) * r, z1 + d], sect = (S, r0, r1, a0, a1, d0, d1, hex, k = 1, bev = .08) => { const n = Math.max(1, Math.round((a1 - a0) / .3)); for (let j = 0; j < n; j++) { const b0 = a0 + (a1 - a0) * j / n, b1 = a0 + (a1 - a0) * (j + 1) / n, e0 = j ? 0 : bev / r1, e1 = j < n - 1 ? 0 : bev / r1; K.quad(S, P3(b0 + e0, r0 + bev, d1), P3(b0 + e0, r1 - bev, d1), P3(b1 - e1, r1 - bev, d1), P3(b1 - e1, r0 + bev, d1), hex, k); K.quad(S, P3(b0, r1, d0), P3(b1, r1, d0), P3(b1 - e1, r1 - bev, d1), P3(b0 + e0, r1 - bev, d1), hex, k * (.95 + .2 * Math.sin(b0))); K.quad(S, P3(b1, r0, d0), P3(b0, r0, d0), P3(b0 + e0, r0 + bev, d1), P3(b1 - e1, r0 + bev, d1), hex, k * .72); if (!j) K.quad(S, P3(b0, r0, d0), P3(b0, r1, d0), P3(b0 + e0, r1 - bev, d1), P3(b0 + e0, r0 + bev, d1), hex, k * .8); if (j === n - 1) K.quad(S, P3(b1, r1, d0), P3(b1, r0, d0), P3(b1 - e1, r0 + bev, d1), P3(b1 - e1, r1 - bev, d1), hex, k * .86); } };
    // a wall of cut blocks for it to stand in, two buttresses, steps
    for (let r = 0; r < 11; r++) for (let c = 0; c < 9; c++) { const w = 1.6, x = cx - 7.4 + c * w + (r % 2 ? .5 : 0), y = y0 + r * 1.15, d = .22 + .14 * rnd(r, c); if (Math.hypot(x + w / 2 - cx, y + .57 - cy) < R - .7 || (r > 8 && (c < r - 8 || c > 15 - r))) continue; K.box(s, x + .04, y + .04, z1 - .4, x + w - .04, y + 1.11, z1 + d, [C.stone, C.stoneD, 0xb4a28e][Math.floor(rnd(c * 3, r) * 3)], null, false); }
    for (const sd of [-1, 1]) for (let j = 0; j < 4; j++) { const w = 1.25 - j * .14, x = cx + sd * (R + 1.5), y = y0 + j * 1.5; K.box(s, x - w, y, z1, x + w, y + 1.44, z1 + 1.35 - j * .22, j % 2 ? C.stoneD : C.stone, null, false); if (j === 3) { K.moss(s, x, z1 + .5, y + 1.46, .8, .7, C.moss); LAND.glow(x, y + 2.3, z1 + .8, 5, 0x9fe8ff, .9, .5); crystal(sg, x, z1 + .5, y + 1.4, 1.6, .34, 0x8fe8ff); } }
    for (let j = 0; j < 2; j++) for (let k = 0; k < 11; k++) { const a = Math.PI * k / 11, b = Math.PI * (k + 1) / 11, r = 6.6 - j * 1.4, y = y0 + .1 + j * .12, q = (t, rr, yy) => [cx + Math.cos(t) * rr, yy, z1 + .2 + Math.sin(t) * rr * .55]; K.tri(s, [cx, y, z1 + .2], q(b, r - .04, y), q(a, r - .04, y), j ? 0xd0bca0 : C.stone, .94 + .1 * (k % 2)); K.quad(s, q(b, r, y0 - .1), q(a, r, y0 - .1), q(a, r - .04, y), q(b, r - .04, y), C.stoneD, .9); }
    // the wheel
    for (let j = 0; j < 24; j++) K.tri(s, P3(0, 0, .42), P3(j / 24 * 6.2832, R, .42), P3((j + 1) / 24 * 6.2832, R, .42), 0x4c4858, 1);
    for (let j = 0; j < 20; j++) { const g = .012, a = j / 20 * 6.2832; sect(s, R - .95, R + .12, a + g, a + .31416 - g, .3, .95, [C.stone, 0xd8c4a8, C.stoneD][j * 7 % 3], .96 + .1 * rnd(j, 4)); stud(s, P3(a + .157, R - .42, .95), [0, 0, 1], .12); }
    sect(s, R - 1.08, R - .97, 0, 6.2832, .4, .8, C.brass, 1, .02);
    for (let q = 0; q < 4; q++) { const a = q * 1.5708; for (let j = 0; j < 3; j++) { const w = .39, b = a + .2 + j * w; sect(s, 1.42, 2.28, b, b + w - .03, .4, .7, [C.stoneD, C.stone, 0xb4a28e][(j + q) % 3], .92); } for (let j = 0; j < 4; j++) { const w = .325, b = a + .14 + j * w; sect(s, 2.5, R - 1.1, b, b + w - .025, .4, .72, [C.stone, 0xb4a28e, C.stoneD][(j + q) % 3], .95); }
      sect(sg, 2.32, 2.46, a + .17, a + 1.4, .4, .56, 0x7ffff0, 1, .02);
      // an arm of the cross, its channel of light, and the pointed boss at its end
      const d = [Math.cos(a), Math.sin(a), 0], t = [-d[1], d[0], 0], f = (u, v, z) => [cx + d[0] * u + t[0] * v, cy + d[1] * u + t[1] * v, z1 + z]; for (const v of [-.24, .24]) K.beam(s, f(1.1, v, .66), f(R - .8, v, .66), .3, .44, 0xccb89c, { tile: -1, up: [0, 0, 1], end: C.stoneD }); K.beam(sg, f(1.1, 0, .6), f(R - .8, 0, .6), .2, .3, 0x8ffff4, { tile: -1, up: [0, 0, 1], end: 0x8ffff4 });
      const e = [[-.72, -.72], [.72, -.72], [.72, .72], [-.72, .72]].map(([u, v]) => [f(R - .42 + u, v, .3), f(R - .42 + u * .92, v * .92, 1.12)]), tip = f(R - .42, 0, 1.6); for (let j = 0; j < 4; j++) { const m = (j + 1) % 4; K.quad(s, e[j][0], e[m][0], e[m][1], e[j][1], 0xdcc8ac, .84 + .06 * j); K.tri(s, e[j][1], e[m][1], tip, C.brass, [1.02, .84, .92, 1.1][(j + q) % 4]); }
      // the brass star's points, between the arms
      const g = a + .7854, sp = (r, w, z) => P3(g + w, r, z); K.tri(s, sp(1.15, -.34, .78), sp(2.05, 0, .74), sp(1.1, 0, 1.02), C.brass, 1.08); K.tri(s, sp(1.1, 0, 1.02), sp(2.05, 0, .74), sp(1.15, .34, .78), C.brass, .8); }
    sect(s, .78, 1.36, 0, 6.2832, .4, 1.02, 0xd4c0a4, 1, .1); sect(s, .7, .8, 0, 6.2832, .5, 1.1, C.brass, 1, .02); sect(sg, 1.37, 1.44, 0, 6.2832, .4, .8, 0x7ffff0, 1, .02);
    for (let j = 0; j < 6; j++) { const a = j * 1.0472, b = a + 1.0472; K.quad(sg, P3(a, .7, .9), P3(b, .7, .9), P3(b, .42, 1.34), P3(a, .42, 1.34), 0x5ff0e8, [1.1, 1, .8, .7, .8, 1][j]); K.tri(sg, P3(a, .42, 1.34), P3(b, .42, 1.34), P3(0, 0, 1.44), 0xd8fffa, 1 - .06 * j); }
    for (const [u, v, r] of [[-3.6, 3.7, 1], [-4.7, 1.2, .8], [3.9, -2.6, .8], [-3.4, -3.3, .9], [4.6, 2.4, .7]]) for (let j = 0; j < 7; j++) K.leaf(s, [cx + u + (rnd(j, u) - .5) * r * 1.4, cy + v - j * .16 * r, z1 + 1.0 + .1 * rnd(j, v)], -1.57 + (rnd(v, j) - .5), -1, .55 * r + .15, j % 2 ? C.moss : C.mossL, 1);
  }
  /* an echo stone: a standing stone, leaning a little, with rings of light cut round it */
  function echoStone(s, sg, x, z, y, h = 2.7, lit = true) { const a = rnd(x, z) * 6, lx = Math.cos(a) * .12, lz = Math.sin(a) * .12, at = t => [x + lx * t, y - .3 + (h + .3) * t, z + lz * t]; K.tube(s, [at(0), at(.4), at(.82), at(1)], [.92, .8, .66, .3], 6, [C.rockL, C.rock, C.rockL], { tile: TILE.cave, S: 3, jit: .1, vary: .2, capB: C.rockL, flat: .72 });
    for (let j = 0; j < 4; j++) K.rock(s, x + Math.cos(j * 1.6 + a) * .95, y + .02, z + Math.sin(j * 1.6 + a) * .85, .36, .28, .34, C.rockD, RX, j + 2, { fine: 0, moss: C.moss, mossAt: .6 });
    if (!lit) return; LAND.glow(x, y + 1.7, z, 6, 0x9ff6e6, 1, .7); for (const [t, w] of [[.5, .06], [.62, .11], [.74, .06]]) { const p = at(t), q = at(t + w / h * 1.6), r = .82 - t * .16; K.tube(sg, [p, q], [r, r * .98], 6, 0x9ff6e6, { jit: 0, flat: .74, seed: 1 }); } }
  // a tall plain standing stone for the hall's ring
  const menhir = (s, sg, x, z, y, h) => { echoStone(s, sg, x, z, y, h, false); tuft(s, x + .8, y, z + .5, .4); };
  /* a broken wall of cut stone across a way: blocks from z0 to z1 at x, `gap` left open (a passage Pip walks through), its top ragged */
  function brokenWall(s, x, z0, z1, gap, y, h) { for (let r = 0; r * 1.1 < h; r++) for (let z = z0; z < z1 - .2; z += 1.45) { const w = Math.min(1.45, z1 - z), q = rnd(z * 3, r), yy = y + r * 1.1, e = Math.min(Math.abs(z + w / 2 - gap[0]), Math.abs(z + w / 2 - gap[1])); if (z + w > gap[0] && z < gap[1] && r < 5) continue; if (r > 4 && q > .75) continue; if (r * 1.1 > h - 1.4 && q > .5) continue; const o = (q - .5) * .18 + (r % 2 ? .06 : 0); K.box(s, x - .55 + o, yy, z + .03, x + .55 + o, yy + 1.06, z + w - .03, [C.stone, C.stoneD, 0xb4a28e][Math.floor(q * 3)], null, true); void e; }
    for (let j = 0; j < 7; j++) { const g = j % 2 ? gap[0] - .5 - rnd(j, 1) : gap[1] + .5 + rnd(j, 2); K.rock(s, x + 1 + rnd(j, 3) * 1.6 * (j % 3 ? 1 : -2), y + .15, g, .5, .42, .5, C.stone, null, j, { fine: 0 }); } }
  /* a curtain of hanging roots across a doorway (Pip walks through it) */
  function roots(s, x0, x1, z, y0, y1) { for (let x = x0; x < x1; x += .34) { const b = y0 + .15 + rnd(x, z) * 1.5, o = (rnd(z, x) - .5) * .5, k = rnd(x, 5); K.tube(s, [[x, y1 + .3, z + o], [x + .12 * Math.sin(x * 7), y0 + (y1 - y0) * .62, z + o + .1], [x - .1 * Math.sin(x * 5), b + .7, z + o * .7], [x + .16 * (k - .5), b, z + o * .6]], [.1 + .06 * k, .08 + .04 * k, .06, .02], 4, [C.root, 0x9a7c60], { jit: .14 }); if (k > .6) K.leaf(s, [x + .1, b + 1.2, z + o + .15], k * 9, -.6, .4, C.mossL, 1); }
    for (let j = 0; j < 5; j++) { const x = x0 - .4 + (x1 - x0 + .8) * j / 4; K.rock(s, x, y1 + .9, z, 1.2, .95, 1.1, [C.rock, C.rockD][j % 2], RX, j + 5, { moss: C.moss, mossAt: .7 }); } }

  /* ---------------- Grandcap ----------------
     A Puffcap as big as a house, asleep: his own mesh, so he can breathe. Same red cap and cream spots, eyes shut, rosy cheeks,
     arms folded on his belly, feet out in front. Faces +z; r: how wide his cap is */
  function grandcap(r) {
    const s = { P: [], C: [], T: [] }, cream = C.puffS, y = r * .8, body = [[0, -.3, 0], [0, r * .22, 0], [0, r * .5, 0], [0, r * .98, 0]]; K.tube(s, body, [r * .5, r * .62, r * .56, r * .42], 14, [cream, 0xffe0b0, cream], { jit: .04, vary: .1 });
    for (const x of [-1, 1]) { K.rock(s, x * r * .3, r * .1, r * .62, r * .19, r * .17, r * .26, 0xeac89c, null, 4 + x, { fine: 1 }); K.tube(s, [[x * r * .52, r * .52, r * .12], [x * r * .6, r * .38, r * .4], [x * r * .3, r * .32, r * .62]], [r * .13, r * .15, r * .12], 7, cream, { jit: .06 }); K.rock(s, x * r * .2, r * .31, r * .66, r * .14, r * .13, r * .13, 0xb8603c, null, 7 + x, { fine: 1 });
      // shut eyes: a soft curve with lashes; and the blush
      const q = (u, v, d = 0) => { const a = x * .36 + u; return [Math.sin(a) * (r * .515 + d), r * .6 + v, Math.cos(a) * (r * .515 + d)]; }; const c = Array.from({ length: 7 }, (_, j) => q((j / 6 - .5) * .34, -.055 * r * Math.sin(Math.PI * j / 6), .05)); K.tube(s, c, .055 * r / 2, 4, 0x3a2018, { jit: 0 }); for (const j of [1, 3, 5]) K.tube(s, [c[j], [c[j][0] * 1.03, c[j][1] - .06 * r, c[j][2] * 1.03]], .012 * r, 3, 0x3a2018, { jit: 0 });
      for (let j = 0; j < 3; j++) K.beam(s, q(-.07 + j * .07 + x * .12, -.13 * r, .06), q(-.03 + j * .07 + x * .12, -.075 * r, .06), .035 * r, .02, 0xf07a50, { tile: -1, up: [Math.sin(x * .4), 0, Math.cos(x * .4)] }); }
    K.tube(s, [[-.05 * r, r * .47, r * .555], [0, r * .455, r * .57], [.05 * r, r * .47, r * .555]], .014 * r, 4, 0x3a2018, { jit: 0 });
    // the cap, nodding forward over his face
    const n = 18, tilt = -.2, cp = (a, k, h) => { const x = Math.cos(a) * r * k, z = Math.sin(a) * r * k, ct = Math.cos(tilt), st = Math.sin(tilt); return [x, y + h * r * ct - z * st * 1, z * ct + h * r * st]; }, R = [[1.0, -.02], [1.03, .1], [.88, .38], [.6, .62], [.27, .76], [0, .79]];
    for (let j = 0; j < n; j++) { const a = j / n * 6.28319, b = (j + 1) / n * 6.28319; for (let i = 0; i < 5; i++) { const [k0, h0] = R[i], [k1, h1] = R[i + 1], v = .88 + .2 * rnd(j, i), c = i === 4 ? 0xffe4b8 : [0xe03824, 0xec4a2a, 0xd42e20][(j + i * 2) % 3]; if (i < 4) K.quad(s, cp(b, k0, h0), cp(a, k0, h0), cp(a, k1, h1), cp(b, k1, h1), c, v); else K.tri(s, cp(b, k0, h0), cp(a, k0, h0), cp(a, 0, h1), c, v); } K.quad(s, cp(a, .4, .06), cp(a, 1, -.02), cp((a + b) / 2, .97, .06), cp((a + b) / 2, .4, .14), 0xfff0d4, .92); K.quad(s, cp((a + b) / 2, .4, .14), cp((a + b) / 2, .97, .06), cp(b, 1, -.02), cp(b, .4, .06), 0xe0c498, .8); }
    for (const [a, i, w] of [[1.57, .42, .2], [.35, .36, .17], [2.75, .4, .18], [4.0, .4, .19], [5.2, .38, .2], [1.0, .62, .1], [3.4, .64, .11]]) { const at = t => { let k = 0; while (k < 4 && t > (k + 1) / 5) k++; const f = t * 5 - k; return [R[k][0] + (R[k + 1][0] - R[k][0]) * f, R[k][1] + (R[k + 1][1] - R[k][1]) * f]; }, m = i, pt = (da, dt) => { const [k, h] = at(Math.max(.21, Math.min(.79, m + dt))); return cp(a + da / Math.max(.4, k), k * 1.012 + .008, h + .012); }; const e = Array.from({ length: 9 }, (_, j) => pt(Math.cos(j / 9 * 6.283) * w, Math.sin(j / 9 * 6.283) * w * .62)); for (let j = 0; j < 9; j++) K.tri(s, pt(0, 0), e[(j + 1) % 9], e[j], 0xffe4b8, .92 + .1 * (j % 2)); }
    const m = new THREE.Mesh(geo(s.P, s.C, s.T), K.pieceMat()), g = new THREE.Group(); g.add(m); const zz = []; for (let j = 0; j < 3; j++) { const q = { P: [], C: [], T: [] }; K.rock(q, 0, 0, 0, .3, .3, .3, 0xffe070, null, 3, { fine: 1 }); const b = new THREE.Mesh(geo(q.P, q.C), glowMat()); g.add(b); zz.push(b); }
    g.userData.anim = (o, t) => { const b = Math.sin(t * 1.15); m.scale.set(1 - .012 * b, 1 + .03 * b, 1 - .012 * b); m.rotation.z = .012 * Math.sin(t * .57); zz.forEach((p, j) => { const u = (t * .16 + j / 3) % 1; p.position.set(r * (.35 + .5 * u) + Math.sin(u * 9 + j) * .3, r * (1.3 + 1.1 * u), r * .3); p.scale.setScalar(Math.sin(Math.PI * u) * (.5 + .9 * u)); }); }; return g;
  }
  /* Digby's camp: his broken cart on its side with a wheel off, crates, a bedroll, a small lamp-lit tent. A little mole-sized helmet and
     pick wait by the bedroll: he's off digging somewhere */
  function digby(s, sg, x, z, y) {
    const q = (u, v, h) => [x + u, y + h, z + v]; // the cart, tipped over: a tub of boards lying on its side
    for (let j = 0; j < 4; j++) K.beam(s, q(-1.7, -.9 + .02 * j, .25 + j * .52), q(1.7, -.9 - .02 * j, .3 + j * .52), .5, .14, j % 2 ? C.wood : C.woodD, { up: [0, 0, 1] }); for (const u of [-1.7, 1.7]) for (let j = 0; j < 4; j++) K.beam(s, q(u, -.85, .22 + j * .5), q(u * .92, .75, .3 + j * .46), .48, .14, C.wood, { up: [1, 0, 0] }); for (let j = 0; j < 4; j++) K.beam(s, q(-1.75, -.8 + j * .42, .1), q(1.75, -.8 + j * .42, .1), .4, .14, C.woodD, { up: [0, 1, 0] });
    for (const u of [-1.35, 1.35]) K.beam(s, q(u, -1.0, .1), q(u, -1.02, 2.15), .28, .08, C.iron, { tile: -1, up: [0, 0, 1], end: C.iron }); for (const [u, h] of [[-1.1, 1.75], [1.1, .5], [-1.1, .5]]) { K.tube(s, [q(u, -1.05, h), q(u, -1.32, h)], .42, 12, C.stoneD, { jit: .02, capA: 0xb4a494, capB: 0xb4a494, rings: true }); stud(s, q(u, -1.32, h), [0, 0, -1], .13); }
    K.tube(s, [q(2.5, 1.3, .12), q(2.62, 1.3, .34)], .44, 12, C.stoneD, { jit: .02, capA: 0xb4a494, capB: 0xb4a494, rings: true }); for (let j = 0; j < 9; j++) K.rock(s, x - 1 + rnd(j, 1) * 2.6, y + .12, z + .4 + rnd(j, 2) * 1.5, .3, .26, .3, j % 3 ? C.rockD : C.rock, RX, j, { fine: 0 });
    crate(s, x - 3.6, y, z - .8, 1.1, .3); crate(s, x - 3.4, y + 1.1, z - .7, .75, .9); barrel(s, x - 2.5, y, z - 1.5, .5, 1.2);
    // bedroll, helmet with its candle, pick
    K.tube(s, [q(-3.7, 1.7, .22), q(-2.4, 1.9, .22)], .26, 8, 0x4aa89a, { jit: .06, capA: 0xd8f0e0, capB: 0xd8f0e0, rings: true }); K.beam(s, q(-3.6, 2.4, .05), q(-1.9, 2.7, .05), 1.0, .1, 0x3f9a8e, { tile: -1, up: [0, 1, 0], end: 0x3f9a8e }); K.rock(s, x - 1.7, y + .1, z + 2.9, .42, .36, .42, 0xe8b440, null, 3, { half: true }); K.tube(s, [q(-1.7, 2.9, .42), q(-1.7, 2.9, .66)], .07, 5, 0xfff0d8, {}); K.rock(sg, x - 1.7, y + .78, z + 2.9, .07, .13, .07, 0xffd070, null, 2, { fine: 0 }); LAND.glow(x - 1.7, y + .8, z + 2.9, 7, C.lamp, 1.7, .7);
    K.tube(s, [q(-.9, 2.3, .06), q(.2, 3.0, .1)], .06, 5, C.wood, {}); K.tube(s, [q(-.2, 3.45, .1), q(.16, 2.98, .16), q(.62, 2.62, .1)], [.03, .1, .03], 5, C.iron, {});
  }
  // a stone gate standing open: two pillars with crystals on them, a lintel, iron leaves folded back
  function gate(s, sg, x0, x1, z, y, h) { for (const [x, sd] of [[x0, 1], [x1, -1]]) { for (let j = 0; j < 5; j++) K.box(s, x - .62 + .03 * j, y + j * h / 5, z - .62 + .03 * j, x + .62 - .03 * j, y + (j + 1) * h / 5 - .05, z + .62 - .03 * j, [C.stone, C.stoneD, 0xb4a28e][j % 3], null, false); K.box(s, x - .8, y + h, z - .8, x + .8, y + h + .35, z + .8, 0xd4c0a4, null, true); crystal(sg, x, z, y + h + .3, 1.5, .3, sd > 0 ? C.crystal[1] : C.crystal[0]); LAND.glow(x, y + h + 1, z, 6, sd > 0 ? C.crystal[1] : C.crystal[0], 1, .6);
      for (let j = 0; j < 5; j++) K.beam(s, [x + sd * .3, y + .15, z + .9 + j * .72], [x + sd * .3, y + 3.5 - .12 * j * j * .5, z + .9 + j * .72], .12, .12, C.iron, { tile: -1 }); for (const v of [.5, 2.3]) K.beam(s, [x + sd * .3, y + v, z + .7], [x + sd * .3, y + v, z + 3.9], .16, .1, C.ironD, { tile: -1 }); } }
  /* bridges of light: slabs with room between them, drawn in pale lines of light (their own mesh) */
  function ghostBridge(list) {
    const s = { P: [], C: [], T: [] };
    for (const { a, b, h0, h1, w } of list) { const dx = b[0] - a[0], dz = b[1] - a[1], L = Math.hypot(dx, dz), n = Math.round(L / 2.1), nx = -dz / L, nz = dx / L, q = (t, o, h) => [a[0] + dx * t + nx * o, h0 + (h1 - h0) * t + h, a[1] + dz * t + nz * o];
      for (let j = 0; j < n; j++) { const t0 = (j + .04) / n, t1 = (j + .96) / n, W = w / 2 - .12 * rnd(j, w), e = [q(t0, -W, 0), q(t0, W, 0), q(t1, W - .1, 0), q(t1, -W + .08, 0)], c = q((t0 + t1) / 2, 0, 0), d = e.map(p => K.vadd(p, [0, -.45, 0])), i = e.map(p => K.mixv(c, p, .84)); for (let k = 0; k < 4; k++) { const m = (k + 1) % 4; K.quad(s, e[k], e[m], i[m], i[k], 0xc8fff8, 1); K.quad(s, e[m], e[k], d[k], d[m], C.ghost, .5); } K.quad(s, i[0], i[1], i[2], i[3], C.ghost, .42);
        for (let k = 0; k < 4; k++) { const g = k * 1.571 + .4, u = K.vadd(c, [Math.cos(g) * .5, .02, Math.sin(g) * .5]); K.tri(s, K.vadd(c, [Math.cos(g + .9) * .16, .02, Math.sin(g + .9) * .16]), u, K.vadd(c, [Math.cos(g - .9) * .16, .02, Math.sin(g - .9) * .16]), 0xe8fffc, 1); } } }
    const m = new THREE.Mesh(geo(s.P, s.C), new THREE.MeshBasicMaterial({ vertexColors: true, transparent: true, opacity: .62, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending })); m.renderOrder = 2; return m;
  }
  /* the moonbeam: a tall soft shaft from the roof hole onto (x, z), brighter towards its middle, dust turning in it */
  function beam(x, z, y0, y1, r) {
    const g = new THREE.CylinderGeometry(r * 1.35, r, y1 - y0, 20, 1, true); g.translate(x, (y0 + y1) / 2, z);
    const m = new THREE.Mesh(g, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending, uniforms: { uClock: LOOK.U.uClock, uM: { value: new THREE.Vector4(x, z, y0, y1) } },
      vertexShader: 'varying vec3 vW; void main() { vW = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
      fragmentShader: 'varying vec3 vW; uniform vec4 uM; uniform float uClock; void main() { vec2 n = normalize(vW.xz - uM.xy), v = normalize(cameraPosition.xz - vW.xz); float f = abs(dot(n, v)); float h = (vW.y - uM.z) / (uM.w - uM.z); float a = f * f * smoothstep(0., .06, h) * (1. - .75 * h); a *= .82 + .18 * sin(atan(n.x, n.y) * 9. + uClock * .25); gl_FragColor = vec4(vec3(.62, .76, 1.) * a * .2, 1.); }' }));
    m.renderOrder = 3; m.userData.cast = false; m.frustumCulled = false; return m;
  }
  /* an ink seep down a wall: black streaks (the hint that the blot is more than ink) */
  function ink(sg, x, z, y, w, h, face) {   // face: the way the wall faces, [nx, nz]
    const [nx, nz] = face, tx = -nz, tz = nx;
    for (let j = 0; j < 7; j++) { const o = (j / 6 - .5) * w, l = h * (.35 + rnd(x + j, z) * .65), k = .1 + .16 * rnd(j, x), p = (u, v) => [x + tx * (o + u) + nx * .5, y + h - v, z + tz * (o + u) + nz * .5], b = .14 * Math.sin(j * 3 + x); const m = l * (.08 + .1 * rnd(x, j)); K.tri(sg, p(-k, m), p(k * .1, 0), p(k, m), C.ink, 1); K.quad(sg, p(-k, m), p(k, m), p(k * .7 + b, l * .6), p(-k * .7 + b, l * .6), C.ink, 1); K.quad(sg, p(-k * .7 + b, l * .6), p(k * .7 + b, l * .6), p(k * .9 + b, l * .93), p(-k * .9 + b, l * .93), C.ink, 1.2); K.tri(sg, p(-k * .9 + b, l * .93), p(k * .9 + b, l * .93), p(b, l), 0x24243a, 1); }
  }
  return { C, sinks, stalagmite, hanging, crystal, glowcap, smallCaps, track, cart, lamp, brazier, mineDoor, platform, crate, barrel, vault, echoStone, menhir, brokenWall, roots, grandcap, digby, gate, ghostBridge, beam, ink, tuft };
})();
