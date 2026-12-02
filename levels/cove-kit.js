/* ======================= levels/cove-kit.js =======================
   The pieces of Conch Cove, shared by Level 0 (conch-cove) and Level 1 (conch-cove-1): the Great Arch, the
   waterfall, the stone bridge, the watermill and its wheel, the sluice and flume, the lift tower, conch posts
   and survey pins. Blocks at the right size, textured with Christopher's tiles (stone, plaster, roof tiles,
   planks), until the model builder's real models arrive (docs/models-epic.md on epic-models).

   Every piece draws into a sink, s = COVEKIT.sink(), so a level merges all its pieces into one mesh:
   COVEKIT.piecesMesh(s). The texture is laid in world space: [tile, metres per tile]. */
const COVEKIT = (() => {
  const { quadT, boxT, geo, mat, TILE, LOOK, KIND } = LAND;
  const ROCKX = [TILE.block, 8], STONEX = [TILE.block, 3], PLASTERX = [TILE.plaster, 4], ROOFX = [TILE.roof, 3], WOODX = [TILE.plank, 2];
  const ROCK = LOOK[KIND.rock].side[1], STONE = 0xd8d2cc, WOOD = 0xe0c0a0, PLASTER = 0xffffff, ROOF = 0xffffff, BRASS = 0xe0aa3a, SHELL = 0xf2a4a4, PLAIN = 0xa9a295;
  const sink = () => ({ P: [], C: [], T: [] });
  const box = (s, x0, y0, z0, x1, y1, z1, hex, tex, bottom) => boxT(s.P, s.C, s.T, x0, y0, z0, x1, y1, z1, hex, tex, bottom);
  const quad = (s, a, b, c, d, hex, k, tex) => quadT(s.P, s.C, s.T, a, b, c, d, hex, k, tex);
  // the Great Arch: a deck of rock over the opening, with stepped corners so the opening reads round
  function arch(s, A) {
    box(s, A.x0, A.soffit, A.z0, A.x1, A.top, A.z1, ROCK, ROCKX);
    const w = (A.x1 - A.x0) / 18;
    for (const [k, dy] of [[3.2, 5], [1.8, 10], [.9, 15]]) { box(s, A.x0, A.soffit - dy, A.z0, A.x0 + k * w, A.soffit, A.z1, ROCK, ROCKX); box(s, A.x1 - k * w, A.soffit - dy, A.z0, A.x1, A.soffit, A.z1, ROCK, ROCKX); }
  }
  // the waterfall: a pale sheet from the lip down to the pool, and a half ring of foam where it lands (its own see-through mesh)
  function falls(F, A, poolY) {
    const P = [], C = [], z = A.z0 + .15, cx = (F.x0 + F.x1) / 2, R = (F.x1 - F.x0) * .55, r = R * .62;
    LAND.quadTo(P, C, [F.x0 + .3, poolY, z], [F.x1 - .3, poolY, z], [F.x1 - .3, F.lip, z], [F.x0 + .3, F.lip, z], 0xd8f6f4, 1);
    for (let j = 0; j < 10; j++) { const a0 = j / 10 * Math.PI, a1 = (j + 1) / 10 * Math.PI, y = poolY + .06;
      LAND.quadTo(P, C, [cx + Math.cos(a0) * r, y, z + Math.sin(a0) * r], [cx + Math.cos(a0) * R, y, z + Math.sin(a0) * R], [cx + Math.cos(a1) * R, y, z + Math.sin(a1) * R], [cx + Math.cos(a1) * r, y, z + Math.sin(a1) * r], 0xf4ffff, 1); }
    return new THREE.Mesh(geo(P, C), mat({ transparent: true, opacity: .8, cut: false, amt: .3, grain: 3 }));
  }
  // the stone bridge: piers on each bank, a slab, low parapets. B: { x0, x1, z0, z1, top, foot }
  function bridge(s, B) {
    const bt = B.top, foot = B.foot ?? bt - 7;
    box(s, B.x0, foot, B.z0, B.x0 + 3.5, bt - .6, B.z1, STONE, STONEX); box(s, B.x1 - 3.5, foot, B.z0, B.x1, bt - .6, B.z1, STONE, STONEX);
    box(s, B.x0 + 3, bt - 1.6, B.z0, B.x1 - 3, bt - .6, B.z1, STONE, STONEX); box(s, B.x0, bt - .6, B.z0, B.x1, bt, B.z1, STONE, [TILE.cobble, 2]);
    for (const z of [B.z0 - .3, B.z1]) box(s, B.x0 + .5, bt, z, B.x1 - .5, bt + 1.1, z + .3, STONE, STONEX);
  }
  // a plank bridge on two trestles, with rope rails. B: { x0, x1, z0, z1, top, foot }
  function planks(s, B) {
    box(s, B.x0, B.top - .4, B.z0, B.x1, B.top, B.z1, WOOD, WOODX);
    for (const x of [B.x0 + 7, B.x1 - 7]) box(s, x - .4, B.foot, B.z0 + .3, x + .4, B.top - .4, B.z1 - .3, WOOD, WOODX);
    for (const z of [B.z0 - .15, B.z1]) box(s, B.x0, B.top + .9, z, B.x1, B.top + 1.05, z + .15, 0x8a5a2e);
  }
  // the watermill: plaster walls, a tiled gable roof, a stone chimney, a plank door. M: { x0, x1, z0, z1, y, eave, ridge }
  function mill(s, M) {
    box(s, M.x0, M.y, M.z0, M.x1, M.eave, M.z1, PLASTER, PLASTERX, false);
    const rz = (M.z0 + M.z1) / 2, e = .7;
    quad(s, [M.x0 - e, M.eave - .4, M.z1 + e], [M.x1 + e, M.eave - .4, M.z1 + e], [M.x1 + e, M.ridge, rz], [M.x0 - e, M.ridge, rz], ROOF, 1, ROOFX);
    quad(s, [M.x1 + e, M.eave - .4, M.z0 - e], [M.x0 - e, M.eave - .4, M.z0 - e], [M.x0 - e, M.ridge, rz], [M.x1 + e, M.ridge, rz], ROOF, .82, ROOFX);
    quad(s, [M.x1, M.eave, M.z1], [M.x1, M.eave, M.z0], [M.x1, M.ridge - .3, rz], [M.x1, M.ridge - .3, rz], PLASTER, .92, PLASTERX);   // gable ends
    quad(s, [M.x0, M.eave, M.z0], [M.x0, M.eave, M.z1], [M.x0, M.ridge - .3, rz], [M.x0, M.ridge - .3, rz], PLASTER, .88, PLASTERX);
    box(s, M.x1 - 3, M.eave + 1, M.z0 + 2, M.x1 - 1.4, M.ridge + 2.5, M.z0 + 3.6, STONE, [TILE.block, 2]);
    box(s, M.x0 + 1.5, M.y, M.z1, M.x0 + 3.3, M.y + 3.2, M.z1 + .15, WOOD, WOODX);
  }
  // the sluice gate in a wall and a wooden flume on posts along a list of [x, y, z] points. groundAt(x, z) gives where posts stand.
  function flume(s, FL, groundAt) {
    const g = FL[0]; box(s, g[0] - 1.5, g[1] - 2, g[2] - 1, g[0] + 1.5, g[1] + 2, g[2] + .2, WOOD, WOODX);
    for (let k = 0; k < FL.length - 1; k++) {
      const fa = FL[k], fb = FL[k + 1], n = Math.max(2, Math.round(Math.hypot(fb[0] - fa[0], fb[2] - fa[2]) / 3));
      for (let j = 0; j < n; j++) {
        const t0 = j / n, t1 = (j + 1) / n, p0 = fa.map((v, q) => v + (fb[q] - v) * t0), p1 = fa.map((v, q) => v + (fb[q] - v) * t1);
        const dx = p1[0] - p0[0], dz = p1[2] - p0[2], L = Math.hypot(dx, dz), sx = -dz / L * .7, sz = dx / L * .7;
        quad(s, [p0[0] - sx, p0[1], p0[2] - sz], [p0[0] + sx, p0[1], p0[2] + sz], [p1[0] + sx, p1[1], p1[2] + sz], [p1[0] - sx, p1[1], p1[2] - sz], WOOD, 1.05, WOODX);
        quad(s, [p0[0] + sx, p0[1] - .5, p0[2] + sz], [p0[0] - sx, p0[1] - .5, p0[2] - sz], [p1[0] - sx, p1[1] - .5, p1[2] - sz], [p1[0] + sx, p1[1] - .5, p1[2] + sz], WOOD, .7, WOODX);
        if (j % 2 === 1) box(s, p1[0] - .2, groundAt(p1[0], p1[2]) - .5, p1[2] - .2, p1[0] + .2, p1[1] - .5, p1[2] + .2, WOOD, WOODX, false);
      }
    }
  }
  // the lift tower: two tall posts and a beam over the platform
  function liftTower(s, lf) {
    for (const x of [lf.x0 - .3, lf.x1 + .05]) box(s, x, lf.low, lf.z0 - .3, x + .3, lf.high + 3, lf.z0, WOOD, WOODX, false);
    box(s, lf.x0 - .3, lf.high + 2.6, lf.z0 - .3, lf.x1 + .35, lf.high + 3.2, lf.z0, WOOD, WOODX);
  }
  // a conch post: a tall post, an arm, a pink shell hanging
  function conch(s, x, y, z) {
    box(s, x - .2, y, z - .2, x + .2, y + 4.2, z + .2, WOOD, WOODX, false); box(s, x - .2, y + 3.8, z - .2, x + 1.5, y + 4.2, z + .2, WOOD, WOODX);
    box(s, x + 1.0, y + 2.4, z - .3, x + 1.6, y + 3.3, z + .3, SHELL);
  }
  // a survey pin: a brass spike on a stone foot
  function pin(s, x, y, z) { box(s, x - .45, y, z - .45, x + .45, y + .25, z + .45, PLAIN); box(s, x - .12, y + .25, z - .12, x + .12, y + 1.6, z + .12, BRASS); }
  function stone(s, x0, y0, z0, x1, y1, z1) { box(s, x0, y0, z0, x1, y1, z1, STONE, [TILE.block, 2]); }
  // the mill wheel, its own mesh so it can turn (Day 8). Wh: { x, y, z, r }
  function wheel(Wh) {
    const b = new MODELS.B(41), W1 = 0x8a5a2e, W2 = 0x6a3f1e;
    b.add(new THREE.TorusGeometry(Wh.r - .25, .25, 4, 16), W1, {});
    b.add(new THREE.CylinderGeometry(.45, .45, 1.4, 8), W2, { rot: [Math.PI / 2, 0, 0] });
    for (let j = 0; j < 8; j++) { const a = j / 8 * Math.PI * 2; b.add(new THREE.BoxGeometry(.25, Wh.r * 2 - .4, .25), W2, { rot: [0, 0, a] }); b.add(new THREE.BoxGeometry(.9, .2, 1.2), W1, { pos: [Math.cos(a) * Wh.r, Math.sin(a) * Wh.r, 0], rot: [0, 0, a] }); }
    const m = b.mesh(MODELS.makeMat({ grain: 9 })); m.position.set(Wh.x, Wh.y, Wh.z + .6); return m;
  }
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
  const plants = (L, route, clear) => PLANTS.build(L, PLANTS.scatter(L, PLANT_RULES, { route, clear }));   // clear: [[x, z, r]] spots to keep free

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

  return { folk, CAST, plants, PLANT_RULES, sink, arch, falls, bridge, planks, mill, flume, liftTower, conch, pin, stone, wheel, piecesMesh };
})();
