/* ======================= levels/cove-kit.js =======================
   What Conch Cove's two levels share (Level 0 conch-cove, Level 1 conch-cove-1): the Great Arch and its vines, the
   waterfall, the plank bridge, what grows there and who lives there. The mill, the bridge, the lift, the conch posts and
   the rest are Christopher's own models (src/app.js), placed by each level.

     COVEKIT.rockArch(L, ARCH, { foot, vines })   the Great Arch: [rock, vines]
     COVEKIT.falls(FALLS, ARCH, y)                the fall under it, down to the pool at y
     COVEKIT.plants(L, route, clear, more)        everything green
     COVEKIT.folk(L, at)                          the cove's people and creatures
   Boxes (planks, stone) draw into a sink, s = COVEKIT.sink(); COVEKIT.piecesMesh(s) makes them one mesh. */
const COVEKIT = (() => {
  const { boxT, geo, mat, TILE, LOOK, KIND } = LAND;
  const WOODX = [TILE.plank, 2], STONE = 0xd8d2cc, WOOD = 0xe0c0a0;
  const sink = () => ({ P: [], C: [], T: [] });
  const box = (s, x0, y0, z0, x1, y1, z1, hex, tex, bottom) => boxT(s.P, s.C, s.T, x0, y0, z0, x1, y1, z1, hex, tex, bottom);
  /* the Great Arch: one mass of craggy, banded cliff over the falls, cut with the same rock, grass and light as the land
     (it wears L.landM, so it is one with the cliffs either side). A: { x0, x1, z0, z1, top (what Pip walks on), soffit (the
     crown of the opening) }; foot: how deep its legs go. Returns [the rock, its vines]: two draws. */
  function rockArch(L, A, { foot = A.soffit - 22, vines = 30 } = {}) {
    const h1 = LAND.h1, p = new LAND.Pile(9000), mode = 2 + TILE.cliff, col = new THREE.Color(LOOK[KIND.rock].side[1]), rgb = [col.r, col.g, col.b], sm = t => { t = Math.max(0, Math.min(1, t)); return t * t * (3 - 2 * t); };
    const cx = (A.x0 + A.x1) / 2, half = (A.x1 - A.x0) / 2, R = half * .755, H = R * 1.08, spring = A.soffit - H, ROW = 1.64;
    // the columns, left to right: the two legs, and between them the span over the opening
    const cols = []; { const nl = Math.max(2, Math.round((half - R) / 1.1)), ns = Math.round(R * 2 / 1.05); for (let i = 0; i < nl; i++) cols.push(-half + (half - R) * i / nl); for (let i = 0; i <= ns; i++) cols.push(-Math.cos(i / ns * Math.PI) * R * .35 + (-R + 2 * R * i / ns) * .65); for (let i = 1; i <= nl; i++) cols.push(R + (half - R) * i / nl); }
    const over = x => spring + H * Math.sqrt(Math.max(0, 1 - (x / R) ** 2)), inside = x => Math.abs(x) < R - 1e-4;
    // how far the rock stands out at (x, y): slow swells, then courses that jut and draw back; nothing at the two ends, where it meets the cliff
    const juts = (x, y, k) => { const e = sm((half - Math.abs(x)) / 1.6), q = Math.floor(x / 2.3 + 40 + h1(k, 4) * 1.5); return e * (.8 + .55 * h1(k * 1.7, 2) + .75 * h1(q, k * 1.3) + .35 * Math.sin(x * .55 + k)); };
    const at = (i, y, k, front) => { const x = cols[i], end = i === 0 || i === cols.length - 1, fl = y < spring ? 2.1 * ((spring - y) / (spring - foot)) ** 1.6 : 0, leg = inside(x) ? 0 : Math.sign(x) * fl * (half - Math.abs(x)) / (half - R), top = y > A.top - .3, j = end ? 0 : .32;
      return [cx + x - leg + (h1(i * 3.1, k) - .5) * 2 * j, y + (top || end ? 0 : (h1(i, k * 2.3) - .5) * .5), front ? A.z1 + (top ? .12 : juts(x, y, k)) : A.z0 - (top ? .1 : juts(x, y, k + 50) * .5)]; };
    const column = (i, front) => { const x = cols[i], lo = inside(x) ? over(x) : foot, out = [at(i, lo, inside(x) ? 900 + i : -9, front)]; for (let k = Math.ceil(foot / ROW); k * ROW < A.top - .5; k++) if (k * ROW > lo + .45) out.push(at(i, k * ROW, k, front)); out.push(at(i, A.top, 999, front)); return out; };
    const tri = (a, b, c, v) => p.tri(...a, ...b, ...c, ...rgb, v, v, v, mode, a[1] - foot, A.top - a[1], b[1] - foot, A.top - b[1], c[1] - foot, A.top - c[1]);
    const strip = (a, b, lit) => { let i = 0, k = 0; const v = () => lit * (.9 + .24 * h1(a[i][0] * 7 + a[i][1], b[k][1] * 3 + i)); while (i < a.length - 1 || k < b.length - 1) { if (k >= b.length - 1 || (i < a.length - 1 && a[i + 1][1] <= b[k + 1][1])) { tri(a[i], b[k], a[i + 1], v()); i++; } else { tri(a[i], b[k], b[k + 1], v()); k++; } } };
    // a lip of grass along a ledge: a soft overhang, then blades hanging (as the land's own edges have)
    const g = (a, b, c, ka, kb, kc) => p.tri(...a, ...b, ...c, 1, 1, 1, ka, kb, kc, 1, 0, 0, 0, 0, 0, 0);
    const lip = (a, b, dz, long, seed) => { const A2 = [a[0], a[1] - .06, a[2] + dz], B2 = [b[0], b[1] - .06, b[2] + dz]; if (dz > 0) { g(a, A2, B2, 1.02, 1.12, 1.12); g(a, B2, b, 1.02, 1.12, 1.02); } else { g(a, B2, A2, 1.02, 1.12, 1.12); g(a, b, B2, 1.02, 1.02, 1.12); }
      for (let t = 0; t < 5; t++) { const l = q => A2.map((v, i) => v + (B2[i] - v) * q), P0 = l(t / 5 - .03), P1 = l((t + 1) / 5 + .03), M = l((t + .5) / 5 + (h1(seed, t) - .5) * .1), k = .82 + .34 * h1(t * 3 + seed, 5); M[1] -= long * (.35 + h1(seed * 1.3 + t, 2)); M[2] -= dz * .2; if (dz > 0) g(P0, M, P1, k * 1.12, k * .86, k * 1.12); else g(P0, P1, M, k * 1.12, k * 1.12, k * .86); } };
    const n = cols.length, F = [], B = []; for (let i = 0; i < n; i++) { F.push(column(i, true)); B.push(column(i, false)); }
    for (let i = 0; i < n - 1; i++) { let fa = F[i], fb = F[i + 1], ba = B[i], bb = B[i + 1];
      // where a leg ends and the span begins, the span's side starts at the spring of the arch
      const cut = (c, y) => { let k = c.findIndex(v => v[1] > y); return k <= 0 ? c : c.slice(k - 1); }; if (inside(cols[i + 1]) && !inside(cols[i])) { fa = cut(fa, spring); ba = cut(ba, spring); } if (inside(cols[i]) && !inside(cols[i + 1])) { fb = cut(fb, spring); bb = cut(bb, spring); }
      strip(fa, fb, 1); strip(bb, ba, .94);
      // the top, in the grass Pip walks on, and its shaggy edges
      const a = F[i][F[i].length - 1], b = F[i + 1][F[i + 1].length - 1], c = B[i + 1][B[i + 1].length - 1], d = B[i][B[i].length - 1], N = 4, m = (u, v, q) => u.map((w, k) => w + (v[k] - w) * q);
      for (let q = 0; q < N; q++) { const a0 = m(a, d, q / N), b0 = m(b, c, q / N), a1 = m(a, d, (q + 1) / N), b1 = m(b, c, (q + 1) / N), k = .92 + .16 * h1(i, q); p.tri(...a0, ...b0, ...b1, 1, 1, 1, k, k, k, 0, 0, 0, 0, 0, 0, 0); p.tri(...a0, ...b1, ...a1, 1, 1, 1, k * 1.05, k * 1.05, k * 1.05, 0, 0, 0, 0, 0, 0, 0); }
      lip(a, b, .62, .8, i); lip(d, c, -.4, .5, i + 60);
      // grass on the ledges that jut farthest
      for (let k = 1; k < Math.min(F[i].length, F[i + 1].length) - 2; k++) { const u = F[i][k], v = F[i + 1][k], w = F[i][k + 1]; if (Math.abs(u[1] - v[1]) < 1 && u[2] - w[2] > .45 && h1(i, k * 7) > .35) lip([u[0], u[1] + .12, w[2] - .1], [v[0], v[1] + .12, Math.min(w[2], v[2]) - .1], u[2] - w[2] + .35, .5, i * 9 + k); } }
    // the underside: up one leg, over, and down the other, from the front to the back
    const edge = []; { const il = cols.findIndex(inside) - 1, ir = cols.length - 1 - il, leg = (i, up) => { const f = F[i], b = B[i], o = []; for (let k = 0; k < f.length && f[k][1] < spring + 1.2; k++) o.push([f[k], b[Math.min(k, b.length - 1)]]); return up ? o : o.reverse(); }; edge.push(...leg(il, true)); for (let i = il + 1; i < ir; i++) edge.push([F[i][0], B[i][0]]); edge.push(...leg(ir, false)); }
    const Z = 5, soft = (s, k) => { const [f, b] = edge[s], t = k / Z, v = f.map((w, q) => w + (b[q] - w) * t); if (k > 0 && k < Z) { v[0] += (h1(s, k * 3) - .5) * .8; v[1] += (h1(s * 2, k) - .5) * .9; } return v; };
    for (let s = 0; s < edge.length - 1; s++) for (let k = 0; k < Z; k++) { const a = soft(s, k + 1), b = soft(s + 1, k + 1), c = soft(s + 1, k), d = soft(s, k), v = .74 + .2 * h1(s, k); tri(a, b, c, v); tri(a, c, d, v * 1.06); }
    const rock = new THREE.Mesh(p.geo(), L.landM ||= LAND.groundMat(L)); rock.userData.cast = true; rock.name = 'arch';
    // vines: from the lip in front, and a few from the crown
    const spots = []; for (let j = 0; j < vines; j++) { const i = 1 + Math.floor(h1(j, 77) * (n - 3)), a = F[i][F[i].length - 1], crown = j % 4 === 3 && inside(cols[i]), q = crown ? F[i][0] : a; spots.push([q[0] + h1(j, 5) - .5, q[1] - .05, crown ? q[2] - .5 - h1(j, 8) * 3 : q[2] + .75 + h1(j, 6) * .4, crown ? 1.5 + 3 * h1(j, 3) : 2 + 6.5 * h1(j, 3) ** 1.6]); }
    return [rock, vineMesh(spots)];
  }
  /* hanging vines, one draw: [[x, y (where each hangs from), z, how long], ...]. Heart-shaped leaves in pairs down a cord */
  function vineMesh(spots) {
    const P = [], C = [], S = [], c = new THREE.Color(), h1 = LAND.h1, GREEN = [0x5f9a34, 0x7db53e, 0x4b842f, 0x93c04a];
    const t = (a, b, d, hex, k, s) => { c.set(hex).multiplyScalar(k); for (const v of [a, b, d]) { P.push(...v); C.push(c.r, c.g, c.b); S.push(s); } };
    spots.forEach(([x, y, z, len], j) => { const n = Math.max(3, Math.round(len / .34)), bend = q => [x + Math.sin(q * 5 + j) * .16 * q * 2, y - len * q, z + Math.sin(q * 4 + j * 2) * .1];
      for (let i = 0; i < n; i++) { const q0 = i / n, q1 = (i + 1) / n, a = bend(q0), b = bend(q1), sw = Math.min(1.4, q0 * len * .16), turn = h1(i, j) * 6.28, side = i % 2 ? 1 : -1, s = (.3 + .22 * h1(j, i)) * (1 - .45 * q0), dx = Math.cos(turn * .25 + (side > 0 ? 0 : 3.1)), dz = .35 + .5 * h1(i, j + 3), hex = GREEN[(i + j) % 4], k = .85 + .3 * h1(j * 3, i);
        t([a[0] - .03, a[1], a[2]], [a[0] + .03, a[1], a[2]], b, 0x5b6a2c, .8, sw);
        const m = [a[0] + dx * s * .8, a[1] + .02, a[2] + dz * s * .8], tip = [a[0] + dx * s * 1.5, a[1] - s * 1.1, a[2] + dz * s * .9], l = [a[0] + dx * s * .3, a[1] - s * .75, a[2] + dz * s * .7];
        t(a, l, tip, hex, k * .86, sw); t(a, tip, m, hex, k * 1.12, sw); } });
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(C, 3)); g.setAttribute('sway', new THREE.Float32BufferAttribute(S, 1)); g.computeBoundingSphere();
    const m = new THREE.Mesh(g, LAND.mat({ sway: true, side: THREE.DoubleSide, cut: false })); m.name = 'vines'; return m;
  }
  // the waterfall: a pale sheet from the lip down to the pool, and a half ring of foam where it lands (its own see-through mesh)
  function falls(F, A, poolY) {
    return LAND.fall(F.x0 + .3, A.z0 + .15, F.x1 - .3, A.z0 + .15, F.lip, poolY, { bulge: .9 });
  }
  // a plank bridge on two trestles, with rope rails. B: { x0, x1, z0, z1, top, foot }
  function planks(s, B) {
    box(s, B.x0, B.top - .4, B.z0, B.x1, B.top, B.z1, WOOD, WOODX);
    for (const x of [B.x0 + 7, B.x1 - 7]) box(s, x - .4, B.foot, B.z0 + .3, x + .4, B.top - .4, B.z1 - .3, WOOD, WOODX);
    for (const z of [B.z0 - .15, B.z1]) box(s, B.x0, B.top + .9, z, B.x1, B.top + 1.05, z + .15, 0x8a5a2e);
  }
  function stone(s, x0, y0, z0, x1, y1, z1) { box(s, x0, y0, z0, x1, y1, z1, STONE, [TILE.block, 2]); }
  const piecesMesh = s => new THREE.Mesh(geo(s.P, s.C, s.T), mat({ grain: 3, tex: true }));
  /* what grows in the cove, and where (shared/plants.js). Each rule: a shape, how far apart to try, and the chance
     given the facts about the square (f.k kind, f.water / f.path / f.cliff / f.edge metres to water, the sandy path,
     the foot of a cliff, a drop; f.rim = a canyon ledge). Big plants are solid, and none grow on paths or the route. */
  const K = KIND, soft = f => f.k !== K.yard;
  // the model builder's Palms group, planted by rule (shared/plants.js merges them per area); sizes are times the model's
  // own size (coconut palm 6 m, leaning palm 6 m, young palm 2.5 m, banana 2.5 m, fern 1.2 m, hibiscus 1.5 m)
  const PLANT_RULES = [
    { shape: 'model:makeCoconutPalm', every: 7, size: [1.15, 1.5], solid: .3, p: f => !soft(f) || f.rim ? 0 : f.k === K.beach ? .55 : f.water < 10 ? .55 : f.edge < 3 ? .3 : .1 },
    { shape: 'model:makeLeaningPalm', every: 8, size: [1, 1.3], solid: .3, lean: 'water', p: f => soft(f) && !f.rim && f.water < 5 ? .6 : 0 },
    { shape: 'model:makeYoungPalm', every: 8, size: [1, 1.5], solid: .3, p: f => !soft(f) ? 0 : f.rim ? .1 : f.water < 12 ? .2 : .07 },
    { shape: 'model:makeBananaPlant', every: 6, size: [.9, 1.3], solid: .3, p: f => !soft(f) ? 0 : f.rim ? .12 : f.cliff < 2.5 ? .45 : .02 },
    { shape: 'model:makeFernClump', every: 3.8, size: [.8, 1.3], p: f => !soft(f) ? 0 : f.cliff < 2 ? .55 : f.rim ? .2 : f.edge < 1.5 ? .3 : .05 },
    { shape: 'model:makeHibiscusBush', every: 5, size: [.8, 1.2], solid: .45, p: f => !soft(f) || f.rim ? 0 : f.path > 1.5 && f.path < 5 ? .4 : .04 },
    { shape: 'model:makeHibiscusFlower', every: 4, size: [.8, 1.3], p: f => !soft(f) || f.rim ? 0 : f.path > 1.2 && f.path < 4 ? .14 : .01 },
    { shape: 'tuft', every: 1.7, size: [.7, 1.4], p: f => !soft(f) ? .05 : f.k === K.beach ? .03 : f.rim ? .1 : .42 },
    { shape: 'model:makeBeachGrass', every: 3, size: [.8, 1.4], p: f => f.k === K.beach ? (f.water < 3 ? .05 : .3) : 0 },
    { shape: 'model:makeShellCluster', every: 4, size: [.8, 1.3], p: f => f.k === K.beach && f.water < 8 ? .2 : 0 },
    { shape: 'model:makeCoconutPile', every: 9, size: [.9, 1.2], p: f => soft(f) && !f.rim && f.water < 10 ? .15 : 0 },
    { shape: 'model:makeDriftwood', every: 12, size: [.8, 1.2], p: f => f.k === K.beach && f.water < 5 ? .4 : 0 },
    { shape: 'boulder', every: 10, size: [.7, 1.4], solid: .8, p: f => f.rim ? 0 : f.cliff < 2 ? .25 : f.k === K.beach ? .1 : .01 },
    { shape: 'rock', every: 5, size: [.7, 1.5], p: f => f.rim ? .03 : f.cliff < 3 ? .15 : .03 }
  ];
  // grow the cove's plants on a level's land, keeping clear of its route: returns { meshes, solids, tris, counts }
  const plants = (L, route, clear, more = []) => PLANTS.build(L, [...PLANTS.scatter(L, PLANT_RULES, { route, clear }), ...more.map(([shape, x, z, s = 1, rot = 0, solid]) => ({ shape: 'model:' + shape, x, y: LAND.surf(L, x, z), z, s, rot: rot * Math.PI / 180, solid }))]);   // clear: [[x, z, r]] spots to keep free; more: [[model, x, z, size, turn, solid]] planted by hand

  /* ---------------- the folk of the cove (shared/folk.js) ----------------
     Who lives here, as the level plan says: Thornbugs on the terraces, Snapclaw crabs that sit as sandstone blocks
     (one on a terrace path, more on the beaches), Odo the otter miller at his mill, Bramble the badger resting on
     the bridge, and Shellback the ferry turtle across the lagoon to Hermit's Strand.
     at: { odo: [x, z, lookX, lookZ], bramble: [...], thornbugs: [[x, z, r], ...], snapclaws: [[x, z, faceDeg], ...],
           ferry: { a, b, via, landA, landB } }. Call it after LAND.walk/deck/lift and before LAND.traps. */
  // the cast's lines (the toast shows the name, so lines never start with it); a level can pass its own entries in
  // at.cast to add flags (when, showIf, hideIf, gives: see shared/journey.js)
  const CAST = {
    odo: { id: 'odo', name: 'Odo', hello: 'wave',
      lines: ["Ahoy there, little mapmaker! Odo's the name. I grind the cove's flour.",
              "My wheel's been still since the sluice jammed. The crank is up on the west ledge, past the Thornbugs.",
              "Mind the sandstone blocks on the terraces. One of them has legs!"] },
    bramble: { id: 'bramble', name: 'Bramble', hello: 'wave', r: .9,
      lines: ["Oof, my paws. It's a long walk from Bramblewick.",
              "My shop's back home, past the bridge nobody can lower. Come and visit when it's down!"] },
    ferry: { id: 'shellback', name: 'Shellback',
      lines: ["Hop on my shell, little fox. Shellback will paddle you over to Hermit's Strand.", "Hold tight to the rail!"] }
  };
  function folk(L, at) {
    const foes = [], npcs = [], cast = { odo: { ...CAST.odo, ...(at.cast?.odo || {}) }, bramble: { ...CAST.bramble, ...(at.cast?.bramble || {}) }, ferry: { ...CAST.ferry, ...(at.cast?.ferry || {}) } };
    for (const [x, z, r] of at.thornbugs) foes.push(FOLK.foe(L, 'thornbug2', x, z, { r }));
    for (const [x, z, face = 0] of at.snapclaws) foes.push(FOLK.snapclaw(L, x, z, { face: face * Math.PI / 180 }));
    npcs.push(FOLK.npc(L, MODELS.makeOdo, at.odo[0], at.odo[1], { lookAt: at.odo.slice(2), ...cast.odo }));
    npcs.push(FOLK.npc(L, MODELS.makeBramble, at.bramble[0], at.bramble[1], { lookAt: at.bramble.slice(2), ...cast.bramble }));
    npcs.push(FOLK.ferry(L, { ...at.ferry, water: 0, ...cast.ferry }));
    return { foes, npcs: npcs.filter(Boolean) };
  }

  return { folk, CAST, plants, PLANT_RULES, sink, rockArch, vineMesh, falls, planks, stone, piecesMesh };
})();
