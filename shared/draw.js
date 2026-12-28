/* ======================= shared/draw.js =======================
   Draw it on the map, and it becomes real. A lake nobody ever drew is bare paper. At the map board on its shore the player
   draws a line with a finger; closing the map, the line inks itself across the paper, planks land along it (the player's own
   line, wobbles and all), and the first time, the ink spreads and the paper turns into water.

     DRAW.lake(L, id, { box: [x0, z0, x1, z1], y, wet: (cx, cz) => bool, board: [x, z, degrees], ink, chests: [[x, z, holds]], after })
        in a level's plan, once the land and water are shaped and LAND.walk has run. box: what the map shows (metres);
        y: the water's height; ink: metres of bridge the bottle holds; after(): called when the floor has changed.
     DRAW.fill(W)      play.js, as the level loads: the board, the paper, the chests, the bridges kept from last time
     DRAW.tick(dt, W)  play.js, every frame

   A bridge runs from land to land. One stroke over an islet is two bridges. Only the part over water uses ink, so a straight
   line is thrifty and a wobbly one is not. 'Rub out' takes the last stroke back and gives its ink back too.
   Kept in the journey: draw.<id> the strokes (decimetres from the box's corner), drawn.<id> once the paper has become water,
   draw.<id>.chest.<n> each chest. */
const DRAW = (() => {
  const V3 = THREE.Vector3, clamp = (v, a, b) => Math.max(a, Math.min(b, v)), smooth = t => { t = clamp(t, 0, 1); return t * t * (3 - 2 * t); };
  const lakes = {}, WIDE = 1.55, PAPER = '#efe1bd', INK = '#4a3018', TEAL = '#1f7a72', PX = 20;
  let K = null;                                              // the lake of the level that is open: { L, s, W, strokes, ... }
  const rnd = s => () => (s = s * 16807 % 2147483647) / 2147483647;
  const val = k => typeof J !== 'undefined' ? J.val(k) : undefined, has = k => typeof J !== 'undefined' && J.has(k);

  function lake(L, id, s) { lakes[id] = { L, id, ink: 40, chests: [], ...s }; }

  /* ---------------- from a finger's line to bridges ---------------- */
  const cell = (x, z) => { const { L } = K, i = Math.floor(z) * L.W + Math.floor(x); return x < 0 || z < 0 || x >= L.W || z >= L.D ? -1 : i; };
  const wetAt = (x, z) => { const i = cell(x, z); return i >= 0 && K.wet[i] === 1; };
  const landAt = (x, z) => { const i = cell(x, z), { L } = K; return i >= 0 && !L.WET[i] && L.WALK[i] < K.y + 6; };      // ground to stand on, not the cliff round the level
  const dist = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1]), long = p => { let d = 0; for (let i = 1; i < p.length; i++) d += dist(p[i - 1], p[i]); return d; };
  function every(p, step) { const out = [p[0].slice()]; let left = step; for (let i = 1; i < p.length; i++) { let a = p[i - 1]; const b = p[i]; let d = dist(a, b); while (d >= left && d > 0) { const t = left / d; a = [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t]; out.push(a); d -= left; left = step; } left -= d; }
    const e = p[p.length - 1]; if (dist(out[out.length - 1], e) > .05 || out.length < 2) out.push(e.slice()); else out[out.length - 1] = e.slice(); return out; }
  function shore(p, r = 4.5) { let best = null, bd = r; for (let a = 0; a < 40; a++) for (let d = .5; d <= bd; d += .5) { const q = [p[0] + Math.cos(a / 40 * 6.2832) * d, p[1] + Math.sin(a / 40 * 6.2832) * d]; if (landAt(...q)) { if (d < bd || !best) { bd = d; best = q; } break; } } return best; }
  // one stroke: { bridges: [[x, z]...], why } ; why says what stopped it when there is none
  function plan(raw) {
    if (raw.length < 2) return { bridges: [], why: 'short' }; let p = raw.map(q => q.slice());
    if (wetAt(...p[0])) { const s = shore(p[0]); if (s) p.unshift(s); } const e = p[p.length - 1]; if (wetAt(...e)) { const s = shore(e); if (s) p.push(s); }
    p = every(p, .5); const out = []; let from = null, run = [], open = false;
    for (const q of p) { if (wetAt(...q)) { run.push(q); continue; } const land = landAt(...q); if (run.length) { if (from && land) out.push([from, ...run, q]); else open = true; run = []; } from = land ? q : null; }
    if (run.length) open = true;
    const bridges = out.map(b => { let s = every(b, 1); for (let k = 0; k < 4; k++) s = s.map((q, i) => i === 0 || i === s.length - 1 ? q : [(s[i - 1][0] + q[0] * 2 + s[i + 1][0]) / 4, (s[i - 1][1] + q[1] * 2 + s[i + 1][1]) / 4]); return s; }).filter(b => long(b) > 2.2);
    return { bridges, why: bridges.length ? '' : open ? 'bank' : 'short' };
  }
  const inkOf = strokes => strokes.reduce((n, s) => n + s.reduce((m, b) => m + long(b), 0), 0);
  const pack = strokes => { const [x0, z0] = K.box; return strokes.map(s => s.map(b => b.map(q => Math.round((q[0] - x0) * 10) + ',' + Math.round((q[1] - z0) * 10)).join(' ')).join('|')).join('/'); };
  const unpack = t => { const [x0, z0] = K.box; if (typeof t !== 'string' || !t) return []; try { return t.split('/').map(s => s.split('|').map(b => b.split(' ').map(q => { const [a, c] = q.split(',').map(Number); if (!isFinite(a + c)) throw 0; return [x0 + a / 10, z0 + c / 10]; })).filter(b => b.length > 1)).filter(s => s.length); } catch (e) { return []; } };

  /* ---------------- the floor ---------------- */
  // the bridge as Pip walks it: every water square within reach of the line is a deck, at the line's height there
  // (a bank or islet it brushes past is raised to the planks too, or he would wade in them; that ground is put back first)
  function floor() {
    const { L } = K; for (let i = 0; i < K.wet.length; i++) if (K.wet[i]) { L.WALK[i] = L.G[i]; L.DECK[i] = 0; } for (const [i, y] of K.raised) L.WALK[i] = y; K.raised.clear();
    const all = K.strokes.flat(); for (const b of all) K.tops.set(b, heights(b));
    for (const b of all) { const y = K.tops.get(b); for (let j = 0; j < b.length; j++) { const [px, pz] = b[j]; for (let z = Math.floor(pz - 2); z <= pz + 2; z++) for (let x = Math.floor(px - 2); x <= px + 2; x++) { const i = cell(x + .5, z + .5); if (i < 0 || !(K.wet[i] || landAt(x + .5, z + .5))) continue;
      let d = 1e9, h = 0; for (let k = Math.max(0, j - 2); k < Math.min(b.length - 1, j + 2); k++) { const [ax, az] = b[k], [bx, bz] = b[k + 1], l2 = (bx - ax) ** 2 + (bz - az) ** 2 || 1, t = clamp(((x + .5 - ax) * (bx - ax) + (z + .5 - az) * (bz - az)) / l2, 0, 1), q = Math.hypot(x + .5 - ax - (bx - ax) * t, z + .5 - az - (bz - az) * t); if (q < d) { d = q; h = y[k] + (y[k + 1] - y[k]) * t; } }
      if (d >= WIDE) continue; if (K.wet[i]) { L.WALK[i] = L.DECK[i] ? Math.max(L.WALK[i], h) : h; L.DECK[i] = 1; } else if (h > L.WALK[i] + .15) { if (!K.raised.has(i)) K.raised.set(i, L.WALK[i]); L.WALK[i] = h; } } } }
    K.after?.();
  }
  // from one bank's height to the other's, with a little rise in the middle
  // (told by where a point is, not how far along: lanes of a scribble side by side are level. An end saved a hand's breadth into the water still means its bank)
  function heights(b) { const { L } = K, bank = q => landAt(...q) ? q : shore(q, 1.6) || q, a = b[0], e = b[b.length - 1], y0 = LAND.surf(L, ...bank(a)) + .1, y1 = LAND.surf(L, ...bank(e)) + .1;
    return b.map(q => { const d0 = dist(q, a), d1 = dist(q, e), t = d0 / (d0 + d1 || 1); return y0 + (y1 - y0) * t + .5 * smooth(Math.min(d0, d1) / 7); }); }

  /* ---------------- the planks ---------------- */
  function build(b) {
    const M = MEADOWKIT, P = [], C = [], pieces = [], y = K.tops.get(b) || heights(b), all = long(b), at = s => { let d = 0; for (let i = 1; i < b.length; i++) { const e = dist(b[i - 1], b[i]); if (d + e >= s || i === b.length - 1) { const t = clamp((s - d) / (e || 1), 0, 1), dx = (b[i][0] - b[i - 1][0]) / (e || 1), dz = (b[i][1] - b[i - 1][1]) / (e || 1); return { x: b[i - 1][0] + (b[i][0] - b[i - 1][0]) * t, z: b[i - 1][1] + (b[i][1] - b[i - 1][1]) * t, y: y[i - 1] + (y[i] - y[i - 1]) * t, nx: -dz, nz: dx }; } d += e; } };
    const side = (p, w, dy) => [p.x + p.nx * w, p.y + dy, p.z + p.nz * w], add = (s, f) => { const n = P.length; f(); pieces.push({ a: n, b: P.length, s: s / all }); }, r = rnd(Math.round(b[0][0] * 71 + b[0][1] * 13 + all * 7) + 5), H = 1.02, E = WIDE + .2;
    const n = Math.max(3, Math.round(all / .5)), step = all / n;
    for (let i = 0; i < n; i++) { const p = at((i + .5) * step), k = (r() - .5) * .1; add(i * step, () => M.timber(P, C, side(p, -WIDE - .28 - r() * .12, -.09 + k * .3), side(p, WIDE + .28 + r() * .12, -.09 - k * .3), step * (.9 + r() * .06), .17, { plank: true, k: 1.28 + .26 * r() })); }
    const m = Math.max(1, Math.round(all / 2)); for (let i = 0; i < m; i++) { const p = at(all * i / m), q = at(all * (i + 1) / m); add(all * i / m, () => { for (const s of [-1, 1]) M.timber(P, C, side(p, s * (WIDE - .3), -.34), side(q, s * (WIDE - .3), -.34), .26, .3, { k: .84 }); }); }
    const posts = Math.max(2, Math.round(all / 2.7)); let last = null;
    for (let i = 0; i <= posts; i++) { const s = clamp(all * i / posts, .2, all - .2), p = at(s), end = i === 0 || i === posts, w = end ? .3 : .22, deep = wetAt(p.x, p.z);
      add(s, () => { for (const e of [-E, E]) { M.timber(P, C, side(p, e, deep && i % 2 === 0 ? K.y - p.y - .5 : -.55), side(p, e, H + (end ? .2 : 0)), w, w, { k: 1.06 }); M.timber(P, C, side(p, e, H + (end ? .2 : 0)), side(p, e, H + (end ? .32 : .1)), w + .12, w + .12, { k: 1.24, taper: .6 }); M.knot(P, C, side(p, e, H - .2), w); }
        if (last) for (const e of [-E, E]) { M.rope(P, C, side(last, e, H - .16), side(p, e, H - .16), .18); M.rope(P, C, side(last, e, H * .5), side(p, e, H * .5), .14, .035); } }); last = p; }
    const mesh = M.mesh(P, C); mesh.name = 'drawn'; mesh.userData.noView = true; const pos = mesh.geometry.attributes.position; mesh.geometry.computeBoundingSphere(); mesh.geometry.boundingSphere.radius += 4;
    return { mesh, pos, base: pos.array.slice(), pieces, len: all, line: b, at };
  }
  // how far a bridge has come: g seconds since its first plank fell. Each piece drops from above and settles with a small bounce
  const FALL = .34, PACE = 15;   // seconds a plank falls; metres of bridge a second
  function grow(B, g) {
    const a = B.pos.array; let landed = 0, all = true;
    for (const p of B.pieces) { const t = (g - p.s * B.len / PACE) / FALL; if (t >= 1.5) { if (!p.done) { p.done = true; for (let i = p.a; i < p.b; i++) a[i] = B.base[i]; } landed++; continue; } all = false; p.done = false;
      if (t <= 0) { for (let i = p.a; i < p.b; i += 3) { a[i] = B.base[p.a]; a[i + 1] = K.y - 6; a[i + 2] = B.base[p.a + 2]; } continue; }
      const h = t < 1 ? (1 - t * t) * 3.2 : -Math.sin((t - 1) * 2 * Math.PI) * .09; for (let i = p.a; i < p.b; i += 3) { a[i] = B.base[i]; a[i + 1] = B.base[i + 1] + h; a[i + 2] = B.base[i + 2]; } }
    B.pos.needsUpdate = true; return { all, landed };
  }
  function clear() { for (const B of K.built) { K.W.group.remove(B.mesh); B.mesh.geometry.dispose(); } K.built = []; }
  function raise(fresh = []) { clear(); for (const b of K.strokes.flat()) { const B = build(b); B.up = !fresh.includes(b); if (!B.up) { for (const p of B.pieces) p.done = false; grow(B, -1); } K.built.push(B); K.W.group.add(B.mesh); LOOK.dress(B.mesh); } }

  /* ---------------- the bare paper in the world ---------------- */
  function doodles(g, k, r, B) {   // what is printed on paper nobody has finished: fibres, a faint grid, a few inked waves
    const w = B[2] - B[0], h = B[3] - B[1]; g.fillStyle = PAPER; g.fillRect(0, 0, w * k, h * k);
    for (let i = 0; i < w * h * .8; i++) { g.fillStyle = r() < .5 ? '#d9c391' : '#fbf2d8'; g.globalAlpha = .25 + r() * .35; const s = (.05 + r() * .25) * k; g.fillRect(r() * w * k, r() * h * k, s, Math.max(1, .05 * k)); } g.globalAlpha = 1;
    g.strokeStyle = '#b99a62'; g.lineWidth = Math.max(1, .05 * k); g.globalAlpha = .4; g.setLineDash([.5 * k, .5 * k]); for (let x = 4; x < w; x += 6) { g.beginPath(); g.moveTo(x * k, 0); g.lineTo(x * k, h * k); g.stroke(); } for (let z = 4; z < h; z += 6) { g.beginPath(); g.moveTo(0, z * k); g.lineTo(w * k, z * k); g.stroke(); } g.setLineDash([]); g.globalAlpha = 1;
    g.strokeStyle = INK; g.lineCap = 'round'; g.lineWidth = Math.max(1.2, .11 * k); for (let i = 0; i < w * h / 46; i++) { const x = r() * w, z = r() * h, n = 2 + Math.floor(r() * 2); g.globalAlpha = .35 + r() * .3; g.beginPath(); for (let j = 0; j < n; j++) { g.moveTo((x + j * .9) * k, z * k); g.quadraticCurveTo((x + j * .9 + .45) * k, (z - .5) * k, (x + j * .9 + .9) * k, z * k); } g.stroke(); } g.globalAlpha = 1;
  }
  function paper() {
    const [x0, z0, x1, z1] = K.area, w = x1 - x0, h = z1 - z0, cv = document.createElement('canvas'); cv.width = w * PX; cv.height = h * PX; const g = cv.getContext('2d'); doodles(g, PX, rnd(4242), K.area);
    // an inked shore, a little unsteady
    g.strokeStyle = INK; g.lineWidth = .2 * PX; g.lineCap = 'round'; const r = rnd(77), wob = () => (r() - .5) * .16; g.beginPath(); for (let z = z0; z < z1; z++) for (let x = x0; x < x1; x++) { if (!K.wet[z * K.L.W + x]) continue; for (const [dx, dz, ax, az, bx, bz] of [[-1, 0, 0, 0, 0, 1], [1, 0, 1, 0, 1, 1], [0, -1, 0, 0, 1, 0], [0, 1, 0, 1, 1, 1]]) if (!K.wet[(z + dz) * K.L.W + x + dx]) { const ix = -dx * .22, iz = -dz * .22; g.moveTo((x - x0 + ax + ix + wob()) * PX, (z - z0 + az + iz + wob()) * PX); g.lineTo((x - x0 + bx + ix + wob()) * PX, (z - z0 + bz + iz + wob()) * PX); } } g.stroke();
    const P = [], U = [], I = []; for (let z = z0; z < z1; z++) for (let x = x0; x < x1; x++) if (K.wet[z * K.L.W + x]) { const n = P.length / 3, y = K.y + .13; for (const [a, b] of [[0, 0], [1, 0], [0, 1], [1, 1]]) { P.push(x + a, y, z + b); U.push((x + a - x0) / w, 1 - (z + b - z0) / h); } I.push(n, n + 2, n + 1, n + 1, n + 2, n + 3); }
    const geo = new THREE.BufferGeometry(); geo.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); geo.setAttribute('uv', new THREE.Float32BufferAttribute(U, 2)); geo.setIndex(I); geo.computeVertexNormals();
    const tex = new THREE.CanvasTexture(cv); tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = 4;
    const mesh = new THREE.Mesh(geo, new THREE.MeshLambertMaterial({ map: tex, alphaTest: .5 })); mesh.name = 'paper'; mesh.userData.cast = false; mesh.userData.noView = true; K.W.group.add(mesh); LOOK.dress(mesh);
    K.paper = { mesh, cv, g, tex };
  }
  // a tall orange pennant on the board while the lake is paper, to be seen from the hill
  function pennant() {
    const M = MEADOWKIT, P = [], C = [], [bx, bz, rot] = K.board, a = rot * Math.PI / 180, x = bx + Math.cos(a) * 1.25, z = bz - Math.sin(a) * 1.25, y = K.W.surfAt(x, z); M.timber(P, C, [x, y - .3, z], [x, y + 5.6, z], .17, .17, { k: 1.1 }); M.timber(P, C, [x, y + 5.6, z], [x, y + 5.85, z], .3, .3, { k: 1.3, taper: .3 });
    const pole = M.mesh(P, C), n = 7, V = [], I = []; for (let i = 0; i <= n; i++) for (const s of [-1, 1]) V.push(i / n * 2.6, s * .62 * (1 - i / n), 0); for (let i = 0; i < n; i++) I.push(i * 2, i * 2 + 1, i * 2 + 2, i * 2 + 1, i * 2 + 3, i * 2 + 2); const geo = new THREE.BufferGeometry(); geo.setAttribute('position', new THREE.Float32BufferAttribute(V, 3)); geo.setIndex(I); geo.computeVertexNormals();
    const cloth = new THREE.Mesh(geo, new THREE.MeshLambertMaterial({ color: 0xf08a2c, side: THREE.DoubleSide, flatShading: true })); cloth.position.set(x, y + 4.95, z); const g = new THREE.Group(); g.add(pole, cloth); g.userData.noView = true; K.W.group.add(g); LOOK.dress(g); K.flag = { g, cloth, n, t: 0 };
  }
  function wave(dt) { const f = K.flag; if (!f) return; f.t += dt; const a = f.cloth.geometry.attributes.position; for (let i = 0; i <= f.n; i++) for (let s = 0; s < 2; s++) a.array[(i * 2 + s) * 3 + 2] = Math.sin(f.t * 4.2 - i * .95) * .055 * i; a.needsUpdate = true; f.cloth.rotation.y = -.35 + Math.sin(f.t * .6) * .25; }
  function unpaper() { if (K.flag) { K.W.group.remove(K.flag.g); K.flag.g.traverse(o => o.geometry && o.geometry.dispose()); K.flag = null; } const p = K.paper; if (!p) return; K.paper = null; K.W.group.remove(p.mesh); p.mesh.geometry.dispose(); p.mesh.material.dispose(); p.tex.dispose(); p.cv.width = p.cv.height = 1; }

  /* ---------------- in the level ---------------- */
  function fill(W) {
    K = null; const s = lakes[W.id]; if (!s || typeof MODELS === 'undefined' || typeof document === 'undefined') return; const { L } = s, wet = new Uint8Array(L.W * L.D);
    const area = [L.W, L.D, 0, 0]; for (let z = 0; z < L.D; z++) for (let x = 0; x < L.W; x++) { const i = z * L.W + x; if (L.WET[i] && s.wet(x + .5, z + .5)) { wet[i] = 1; area[0] = Math.min(area[0], x); area[1] = Math.min(area[1], z); area[2] = Math.max(area[2], x + 1); area[3] = Math.max(area[3], z + 1); } }
    K = { ...s, W, wet, area, strokes: [], built: [], paper: null, show: null, near: 0, raised: new Map(), tops: new Map() }; K.strokes = unpack(val('draw.' + W.id)); while (K.strokes.length && inkOf(K.strokes) > K.ink + 1) K.strokes.pop();
    const [bx, bz, rot] = s.board, m = MODELS.makeMapBoard(); m.position.set(bx, W.surfAt(bx, bz), bz); m.rotation.y = rot * Math.PI / 180; W.group.add(m); LOOK.dress(m); K.boardM = m;
    for (const a of [-.7, 0, .7]) W.solids.push([bx + Math.cos(m.rotation.y) * a, bz - Math.sin(m.rotation.y) * a, .3]);
    (W.hits ||= []).push({ x: bx + Math.sin(m.rotation.y) * .9, y: m.position.y, z: bz + Math.cos(m.rotation.y) * .9, r: 2.3, label: 'Draw', hit: () => openMap() });
    s.chests.forEach(([x, z, holds], n) => { const flag = 'draw.' + W.id + '.chest.' + n, got = has(flag), c = MODELS.makeTreasureChest(); c.position.set(x, W.surfAt(x, z), z); c.rotation.y = Math.atan2(bx - x, bz - z); W.group.add(c); LOOK.dress(c); if (got) c.userData.play?.('open'); W.chests.push({ m: c, holds, hidden: false, opened: got, open: got ? 1 : 0, flag }); });
    if (!has('drawn.' + W.id) && !K.strokes.length) { paper(); pennant(); } else if (K.strokes.length && typeof J !== 'undefined') J.set('drawn.' + W.id); W.blankAt = (x, z) => !!K && K.W === W && !!K.paper && wetAt(x, z);
    if (K.strokes.length) { floor(); raise(); }
  }
  function tick(dt, W) {
    if (!K || K.W !== W) return; if (K.show) { showing(dt); return; } wave(dt); const p = W.pip.position; let d = Math.hypot(p.x - K.board[0], p.z - K.board[1]); if (K.paper && d >= 13) for (let a = 0; a < 6.2; a += .785) if (wetAt(p.x + Math.sin(a) * 2.6, p.z + Math.cos(a) * 2.6)) d = 0;
    if (!K.paper || has('told.draw') || W.fighting || (typeof HUD !== 'undefined' && HUD.busy())) { K.near = 0; return; } K.near = d < 13 ? K.near + dt : 0;
    if (K.near > .6 && typeof J !== 'undefined') { J.set('told.draw'); if (typeof HUD !== 'undefined') HUD.say('Bare paper! Nobody ever drew this lake. Try the map board by the well.'); }
  }

  /* ---------------- the map comes true ---------------- */
  function start() {
    const old = new Set(K.was.split(/[/|]/)), lines = K.strokes.flat().filter(b => !old.has(pack([[b]]))), first = !!K.paper; floor(); raise(lines); if (!lines.length) return; if (first && typeof J !== 'undefined') J.set('drawn.' + K.W.id);   // (kept at once: a page closed during the show opens on the finished lake)
    let n = 0; for (const B of K.built) { if (B.up) continue; B.t0 = n; n += Math.min(1.1, B.len / PACE * .6); }
    const pts = lines.flat(), mx = pts.reduce((a, q) => a + q[0], 0) / pts.length, mz = pts.reduce((a, q) => a + q[1], 0) / pts.length, y = K.y, tall = typeof innerHeight !== 'undefined' && innerHeight > innerWidth;
    K.show = { t: 0, first, lines, ink: first ? 1.5 : .35, wash: 0, k: 0, tick: 0, cam: { pos: new V3(mx + 3, y + (tall ? 38 : 28), mz + (tall ? 21 : 20)), look: new V3(mx, y, mz - (tall ? 1.5 : 0)), k: 0, fog: 260 } }; HUD.hold('drawing', true); quiet(true); HUD.hush?.(); SND_('map_draw');
  }
  const SND_ = (k, o) => { if (typeof SOUND !== 'undefined') try { SOUND.ev(k, o); } catch (e) { /* silence is fine */ } };
  const quiet = on => { for (const e of [document.body, document.getElementById('pipHud')]) e && e.classList.toggle('quiet', on); };
  // a tap skips to the end of it
  if (typeof document !== 'undefined') { const skip = () => { const S = K && K.show; if (S && S.t > .7) S.skip = true; }; document.addEventListener('pointerdown', skip, true); document.addEventListener('keydown', e => { if (!e.repeat) skip(); }, true); }
  function blob(g, r, seed) { const [x0, z0] = K.area; g.beginPath(); for (const b of K.show.lines) for (let i = 0; i < b.length; i += 3) { const [px, pz] = b[i], q = rnd(Math.round(px * 31 + pz * 17) + seed), a0 = q() * 6.28; for (let j = 0; j <= 18; j++) { const a = a0 + j / 18 * 6.2832, k = r * (.84 + .2 * Math.sin(j * 6.2832 / 18 * 3 + a0) + .06 * Math.sin(a * 7)), x = (px + Math.cos(a) * k - x0) * PX, z = (pz + Math.sin(a) * k - z0) * PX; if (j) g.lineTo(x, z); else g.moveTo(x, z); } } g.fill('nonzero'); }
  function showing(dt) {
    const S = K.show, calm = typeof FX !== 'undefined' && FX.calm; S.t += dt; const planksAt = S.ink, end = S.end ||= Math.max(...K.built.filter(B => !B.up).map(B => B.t0 + B.len / PACE + FALL * 1.6)), washAt = planksAt + end * .72, WASH = 2.2, done = S.first ? washAt + WASH + .5 : planksAt + end + .5;
    if (S.skip && S.t < done) { S.t = done; for (const B of K.built) { B.up = true; for (const p of B.pieces) p.done = false; grow(B, 1e6); } if (K.paper) { unpaper(); if (typeof J !== 'undefined') J.set('drawn.' + K.W.id); } }
    // the camera goes up to see it, and comes back
    S.k = clamp(S.t < done ? S.t / .8 : 1 - (S.t - done) / .8, 0, 1); S.cam.k = calm ? 0 : smooth(S.k); K.W.shotCam = S.cam.k > 0 ? S.cam : null;
    if (S.first && K.paper) { const p = K.paper, g = p.g, [x0, z0] = K.area; let dirty = false;
      if (S.t < planksAt + .1) { const u = clamp((S.t - .35) / (planksAt - .35), 0, 1); g.strokeStyle = TEAL; g.lineWidth = .55 * PX; g.lineCap = g.lineJoin = 'round'; g.beginPath(); for (const b of S.lines) { const n = Math.floor((b.length - 1) * u); for (let i = 0; i <= n; i++) { const X = (b[i][0] - x0) * PX, Z = (b[i][1] - z0) * PX; if (i) g.lineTo(X, Z); else g.moveTo(X, Z); } } if (u > 0) g.stroke(); dirty = true; }
      if (S.t > washAt) { const u = clamp((S.t - washAt) / WASH, 0, 1), r = .6 + u * u * 46; g.globalCompositeOperation = 'source-atop'; g.fillStyle = TEAL; blob(g, r + 1 + u * 1.5, 9); g.globalCompositeOperation = 'destination-out'; g.fillStyle = '#000'; blob(g, r, 9); g.globalCompositeOperation = 'source-over'; dirty = true; if (!S.washed) { S.washed = true; SND_('splash'); } if (u >= 1) { unpaper(); if (typeof J !== 'undefined') J.set('drawn.' + K.W.id); } }
      if (dirty && K && K.paper) K.paper.tex.needsUpdate = true; }
    S.tick -= dt; for (const B of K.built) { if (B.up) continue; const g = S.t - planksAt - B.t0, r = grow(B, g); if (r.all) { B.up = true; continue; }
      if (g > FALL * .8 && g < B.len / PACE + FALL && S.tick <= 0) { S.tick = .09; const q = B.at(clamp((g - FALL) * PACE, 0, B.len)); SND_('clink', { rate: .7 + Math.random() * .25, gain: .5 }); if (typeof FX !== 'undefined') FX.burst(S.first ? 'ink' : 'dust', q.x, q.y + .1, q.z, { n: 4, power: .9 }); } }
    if (S.t >= done && !S.told) { S.told = true; SND_('map_pin'); if (S.first) HUD.say("It's real! Go and see what's out there."); }
    if (S.t >= done && S.k <= 0) finish();
  }
  function finish() { const S = K.show; if (!S) return; for (const B of K.built) { for (const p of B.pieces) p.done = false; grow(B, 1e6); } if (K.paper) { unpaper(); if (typeof J !== 'undefined') J.set('drawn.' + K.W.id); } if (K.W.shotCam === S.cam) K.W.shotCam = null; K.show = null; HUD.hold('drawing', false); quiet(false); }

  /* ---------------- the map board: the sheet the player draws on ---------------- */
  let UI = null;
  const css = `
#drawMap{position:fixed;inset:0;z-index:19;display:none;flex-direction:column;align-items:center;justify-content:center;gap:12px;padding:calc(12px + env(safe-area-inset-top)) 12px calc(14px + env(safe-area-inset-bottom));box-sizing:border-box;touch-action:none;user-select:none;-webkit-user-select:none;background:radial-gradient(120% 90% at 50% 40%,#f6ebcd 55%,#e2cc98 100%);color:#3b2716;font-family:Fredoka,ui-rounded,system-ui,sans-serif}
#drawMap.on{display:flex}#drawMap h2{margin:0;font:400 32px/1 'IM Fell English SC',Georgia,serif}#drawMap p{margin:0;min-height:44px;display:flex;align-items:center;justify-content:center;font-size:18px;line-height:1.2;text-align:center;color:#6b4a26;max-width:360px}#drawMap p.no{color:#a5331f;font-weight:600}
#drawMap canvas{display:block;touch-action:none;border-radius:4px;box-shadow:0 0 0 3px #7a5a33,0 5px 16px #3b271655;cursor:crosshair}
#drawMap .ink{display:flex;align-items:center;gap:10px;width:min(100%,384px)}#drawMap .ink span{font-size:17px;font-weight:600}#drawMap .ink div{flex:1;height:16px;border-radius:9px;background:#cdb581;box-shadow:inset 0 1px 3px #3b271677;overflow:hidden}#drawMap .ink i{display:block;height:100%;border-radius:9px;background:linear-gradient(#2f9c8c,#176058);transition:width .12s}
#drawMap .row{display:flex;gap:12px;width:min(100%,384px)}#drawMap .row button{flex:1}
#drawMap button{border:0;font-family:inherit}#drawMap button:disabled{opacity:.45}
@media (max-height:520px){#drawMap{flex-direction:row;gap:18px}#drawMap .side{width:210px}#drawMap .row{flex-direction:column}}
#drawMap .side{display:contents}@media (max-height:520px){#drawMap .side{display:flex;flex-direction:column;gap:9px;align-items:stretch}#drawMap h2{font-size:27px}#drawMap p{font-size:16px;min-height:40px}}`;
  const HELP = 'Draw a bridge from land to land.', MORE = 'Draw another bridge, or rub one out.';
  const SAY = { bank: 'A bridge needs land at both ends.', short: HELP }, dryly = () => K.strokes.length ? 'Not enough ink left. Rub out a bridge first.' : 'The ink ran out! Try a straighter line.';
  function mount() {
    const st = document.createElement('style'); st.textContent = css; document.head.appendChild(st);
    const el = document.createElement('div'); el.id = 'drawMap'; el.setAttribute('role', 'dialog'); el.setAttribute('aria-label', 'Draw a bridge'); el.innerHTML = '<canvas></canvas><div class="side"><p></p><div class="ink"><span>Ink</span><div><i></i></div></div><div class="row"><button class="gBtn ghost" data-a="rub">Rub out</button><button class="gBtn pri" data-a="done">Done</button></div></div>'; document.body.appendChild(el);
    UI = { el, cv: el.querySelector('canvas'), p: el.querySelector('p'), bar: el.querySelector('i'), rub: el.querySelector('[data-a=rub]'), done: el.querySelector('[data-a=done]'), on: false, line: null, k: 1, base: null };
    const at = e => { const r = UI.cv.getBoundingClientRect(); return [K.box[0] + (e.clientX - r.left) / UI.k, K.box[1] + (e.clientY - r.top) / UI.k]; };
    UI.cv.addEventListener('pointerdown', e => { e.preventDefault(); if (UI.line) return; try { UI.cv.setPointerCapture(e.pointerId); } catch (x) { /* already lifted */ } UI.id = e.pointerId; UI.line = [at(e)]; UI.bad = null; UI.wet = 0; UI.dry = false; tell(HELP); SND_('map_draw', { gain: .5 }); paint(); });
    UI.cv.addEventListener('pointermove', e => { if (!UI.line || e.pointerId !== UI.id || UI.dry) return; const evs = e.getCoalescedEvents ? e.getCoalescedEvents() : []; for (const v of evs.length ? evs : [e]) { const r = at(v), q = [clamp(r[0], K.box[0] + .1, K.box[2] - .1), clamp(r[1], K.box[1] + .1, K.box[3] - .1)], l = UI.line[UI.line.length - 1], d = dist(q, l); if (d < .25) continue; if (wetAt(...q) || wetAt(...l)) { if (inkOf(K.strokes) + UI.wet + d > K.ink) { UI.dry = true; tell(dryly(), true); break; } UI.wet += d; } UI.line.push(q); } paint(); });
    const up = e => { if (!UI.line || e.pointerId !== UI.id) return; const line = UI.line, dry = UI.dry; UI.line = null; UI.wet = 0; if (e.type === 'pointercancel') { paint(); return; } const r = plan(line); let b = r.bridges;
      const poor = dry || b.length > 0 && inkOf(K.strokes) + inkOf([b]) > K.ink + .5; if (inkOf(K.strokes) + inkOf([b]) > K.ink + .5) b = [];
      if (b.length) { K.strokes.push(b); tell('Done makes it real.'); SND_('map_pin', { gain: .7 }); } else { const no = poor || r.why === 'bank'; if (no) UI.bad = line; tell(poor ? dryly() : SAY[r.why] || SAY.bank, no); if (no) SND_('squash', { gain: .5 }); } paint(); };   // (a line that failed stays in red until the next touch)
    UI.cv.addEventListener('pointerup', up); UI.cv.addEventListener('pointercancel', up);
    // (a button works as the finger lifts from it, or by the keyboard)
    const tap = (b, f) => { b.addEventListener('pointerdown', () => { UI.press = b; }); b.addEventListener('pointerup', e => { e.preventDefault(); const mine = UI.press === b; UI.press = null; if (mine && !b.disabled && b.contains(document.elementFromPoint(e.clientX, e.clientY))) f(); }); b.addEventListener('click', e => { if (e.detail === 0) f(); }); };
    UI.takeBack = () => { UI.bad = null; if (K.strokes.pop()) { SND_('map_draw', { rate: 1.3 }); tell(HELP); paint(); } }; tap(UI.rub, UI.takeBack); tap(UI.done, () => shut());
    document.addEventListener('keydown', e => { if (!UI.on) return; e.stopPropagation(); if (e.repeat || e.timeStamp <= UI.t0) return; if (e.key === 'Escape' || e.key === 'Enter') { e.preventDefault(); shut(); } else if (e.key === 'Backspace' || (e.key === 'z' && (e.ctrlKey || e.metaKey))) { e.preventDefault(); UI.takeBack(); } }, true);
    addEventListener('resize', () => { if (UI.on) { fit(); paint(); } });
  }
  function tell(t, no) { UI.p.textContent = t; UI.p.classList.toggle('no', !!no); }
  function fit() { const w = K.box[2] - K.box[0], h = K.box[3] - K.box[1], low = innerHeight <= 520, W_ = low ? innerWidth - 270 : Math.min(innerWidth - 24, 760), H_ = low ? innerHeight - 30 : innerHeight - 250, k = Math.min(W_ / w, H_ / h), d = Math.min(3, devicePixelRatio || 1);
    UI.k = k; UI.d = d; UI.cv.width = Math.round(w * k * d); UI.cv.height = Math.round(h * k * d); UI.cv.style.width = w * k + 'px'; UI.cv.style.height = h * k + 'px'; UI.base = null; }
  // the sheet under the ink: the land in soft washes with an inked shore, the bare paper, a red cross on each islet with a chest
  function sheet() {
    const [x0, z0, x1, z1] = K.box, k = UI.k * UI.d, { L } = K, c = document.createElement('canvas'); c.width = UI.cv.width; c.height = UI.cv.height; const g = c.getContext('2d'); doodles(g, k, rnd(4242), K.box); 
    // the land: its squares softened and cut at half, so the coast is a pen's line and not a staircase
    const w = x1 - x0, h = z1 - z0, W_ = c.width, H_ = c.height, soft = f => { const q = document.createElement('canvas'); q.width = w + 2; q.height = h + 2; const o = q.getContext('2d'), d = o.createImageData(w + 2, h + 2); for (let j = 0; j < h + 2; j++) for (let i = 0; i < w + 2; i++) { let n = 0; for (let b = -1; b <= 1; b++) for (let a = -1; a <= 1; a++) n += f(clamp(x0 + i - 1 + a, 0, L.W - 1), clamp(z0 + j - 1 + b, 0, L.D - 1)) ? (a || b ? 1 : 2) : 0; d.data[(j * (w + 2) + i) * 4 + 3] = n * 25.5; } o.putImageData(d, 0, 0);
      const t = document.createElement('canvas'); t.width = W_; t.height = H_; const u = t.getContext('2d', { willReadFrequently: true }); u.imageSmoothingEnabled = true; u.imageSmoothingQuality = 'high'; u.drawImage(q, -k, -k, (w + 2) * k, (h + 2) * k); return u.getImageData(0, 0, W_, H_).data; };
    const land = soft((x, z) => !L.WET[z * L.W + x]), high = soft((x, z) => !L.WET[z * L.W + x] && L.G[z * L.W + x] > K.y + 6), creek = soft((x, z) => L.WET[z * L.W + x] && (!K.paper || !K.wet[z * L.W + x])), px = g.getImageData(0, 0, W_, H_), D = px.data, edge = Math.max(1, Math.round(.13 * k));
    const LAND_ = [[170, 190, 106], [180, 198, 116], [163, 183, 99]], CLIFF = [185, 143, 104], WATER = [156, 198, 190], PEN = [74, 48, 24];
    for (let j = 0; j < H_; j++) for (let i = 0; i < W_; i++) { const n = (j * W_ + i) * 4, on = land[n + 3] > 127; let col = null; if (on) { const T = LAND_[(Math.floor(i / k / 1.7 + Math.sin(j / k * .9) * .6) * 7 + Math.floor(j / k / 1.7) * 13) % 3]; col = high[n + 3] > 127 ? CLIFF : T; } else if (creek[n + 3] > 127) col = WATER;
      if (i >= edge && j >= edge && i < W_ - edge && j < H_ - edge && (land[n + 3 - edge * 4] > 127) !== (land[n + 3 + edge * 4] > 127) || j >= edge && j < H_ - edge && (land[n + 3 - edge * W_ * 4] > 127) !== (land[n + 3 + edge * W_ * 4] > 127)) col = PEN; if (col) { D[n] = col[0]; D[n + 1] = col[1]; D[n + 2] = col[2]; } }
    g.putImageData(px, 0, 0);
    K.chests.forEach(([x, z], n) => { const got = has('draw.' + K.W.id + '.chest.' + n), X = (x - x0) * k, Z = (z - z0) * k, s = 1.15 * k; g.strokeStyle = got ? '#8a7a58' : '#b3261a'; g.lineWidth = .55 * k; g.beginPath(); g.moveTo(X - s, Z - s); g.lineTo(X + s, Z + s); g.moveTo(X + s, Z - s * .9); g.lineTo(X - s, Z + s); g.stroke(); });
    const p = K.W.pip.position; if (p.x > x0 && p.x < x1 && p.z > z0 && p.z < z1) { const X = (p.x - x0) * k, Z = (p.z - z0) * k; g.fillStyle = '#fff6df'; g.beginPath(); g.arc(X, Z, 1.25 * k, 0, 7); g.fill(); g.fillStyle = '#e0702a'; g.beginPath(); g.moveTo(X - .95 * k, Z - .95 * k); g.lineTo(X - .35 * k, Z - .5 * k); g.lineTo(X + .35 * k, Z - .5 * k); g.lineTo(X + .95 * k, Z - .95 * k); g.lineTo(X + .75 * k, Z + .2 * k); g.lineTo(X, Z + .95 * k); g.lineTo(X - .75 * k, Z + .2 * k); g.closePath(); g.fill(); }
    return c;
  }
  function paint() {
    if (!UI.on) return; const g = UI.cv.getContext('2d'), k = UI.k * UI.d, [x0, z0] = K.box, X = q => [(q[0] - x0) * k, (q[1] - z0) * k]; UI.base ||= sheet(); g.drawImage(UI.base, 0, 0); g.lineCap = g.lineJoin = 'round';
    for (const b of K.strokes.flat()) { const go = (w, c) => { g.strokeStyle = c; g.lineWidth = w * k; g.beginPath(); b.forEach((q, i) => i ? g.lineTo(...X(q)) : g.moveTo(...X(q))); g.stroke(); }; go(3.3, INK); go(2.7, '#d99b52'); g.strokeStyle = INK; g.lineWidth = .16 * k; g.beginPath(); for (let i = 1; i < b.length; i++) { const [ax, az] = b[i - 1], [bx, bz] = b[i], d = dist(b[i - 1], b[i]) || 1, nx = -(bz - az) / d * 1.35, nz = (bx - ax) / d * 1.35; g.moveTo(...X([bx + nx, bz + nz])); g.lineTo(...X([bx - nx, bz - nz])); } g.stroke(); }
    if (UI.bad) { g.strokeStyle = '#b3261a'; g.lineWidth = Math.max(4 * UI.d, .6 * k); g.setLineDash([1.6 * k, 1.3 * k]); g.beginPath(); UI.bad.forEach((q, i) => i ? g.lineTo(...X(q)) : g.moveTo(...X(q))); g.stroke(); g.setLineDash([]); }
    if (UI.line) { g.strokeStyle = TEAL; g.lineWidth = Math.max(5 * UI.d, .8 * k); g.beginPath(); UI.line.forEach((q, i) => i ? g.lineTo(...X(q)) : g.moveTo(...X(q))); g.stroke(); const e = X(UI.line[UI.line.length - 1]); g.fillStyle = TEAL; g.beginPath(); g.arc(...e, Math.max(5 * UI.d, .7 * k), 0, 7); g.fill(); }
    const left = clamp(1 - (inkOf(K.strokes) + (UI.wet || 0)) / K.ink, 0, 1); UI.bar.style.width = (left * 100).toFixed(1) + '%'; UI.rub.disabled = !K.strokes.length;
  }
  function openMap() {
    if (!K || K.show || (UI && UI.on) || HUD.busy() || K.W.air) return false; if (!UI) mount(); K.was = pack(K.strokes); UI.on = true; UI.t0 = performance.now(); UI.press = UI.bad = null; UI.line = null; UI.wet = 0; UI.el.classList.add('on'); HUD.hold('draw', true); SND_('map_open'); fit(); tell(!K.strokes.length ? HELP : K.ink - inkOf(K.strokes) > 12 && K.chests.some((c, n) => !has('draw.' + K.W.id + '.chest.' + n)) ? MORE : 'Rub out to try another way.'); paint(); return true;
  }
  function shut() {
    if (!UI || !UI.on) return; UI.on = false; UI.line = null; UI.base = null; UI.el.classList.remove('on'); HUD.hold('draw', false); const now = pack(K.strokes); if (now === K.was) return; if (typeof J !== 'undefined') { J.put('draw.' + K.W.id, now); J.flush(); }
    if (K.strokes.length) start(); else { floor(); clear(); }
  }
  if (typeof window !== 'undefined') window.DRAW_TEST = { get K() { return K; }, floor, pack: s => pack(s), unpack: t => unpack(t), heights: b => heights(b), tops: b => K.tops.get(b), get ui() { return UI; }, plan, open: openMap, shut, ink: () => K && inkOf(K.strokes) };
  return { lake, fill, tick, blank: id => !!K && K.W.id === id && !!K.paper };
})();
