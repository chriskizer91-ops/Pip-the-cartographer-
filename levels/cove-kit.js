/* ======================= levels/cove-kit.js =======================
   The grey-box pieces of Conch Cove, shared by Level 0 (conch-cove) and Level 1 (conch-cove-1):
   the Great Arch, the waterfall, the stone bridge, the watermill and its wheel, the sluice and flume,
   the lift tower, conch posts and survey pins. Plain blocks at the right size, until the model builder's
   real models arrive (docs/models-epic.md on epic-models). Each one draws into plain arrays with
   LAND.quadTo / LAND.boxTo, so a level merges all its pieces into one mesh. */
const COVEKIT = (() => {
  const { quadTo, boxTo, geo, mat, TOP, KIND } = LAND;
  const ROCK = TOP[KIND.rock], STONE = 0xa9a295, WOOD = 0x8a5a2e, WOODD = 0x6a3f1e, PLASTER = 0xeee2c6, ROOF = 0xc2603a, BRASS = 0xe0aa3a, SHELL = 0xf2a4a4;
  // the Great Arch: a deck of rock over the opening, with stepped corners so the opening reads round
  function arch(P, C, A) {
    boxTo(P, C, A.x0, A.soffit, A.z0, A.x1, A.top, A.z1, ROCK);
    const s = (A.x1 - A.x0) / 18;
    for (const [w, dy] of [[3.2, 5], [1.8, 10], [.9, 15]]) { boxTo(P, C, A.x0, A.soffit - dy, A.z0, A.x0 + w * s, A.soffit, A.z1, ROCK); boxTo(P, C, A.x1 - w * s, A.soffit - dy, A.z0, A.x1, A.soffit, A.z1, ROCK); }
  }
  // the waterfall: a pale sheet from the lip down to the pool, and a half ring of foam where it lands
  function falls(F, A, poolY) {
    const P = [], C = [], z = A.z0 + .15, cx = (F.x0 + F.x1) / 2, R = (F.x1 - F.x0) * .55, r = R * .62;
    quadTo(P, C, [F.x0 + .3, poolY, z], [F.x1 - .3, poolY, z], [F.x1 - .3, F.lip, z], [F.x0 + .3, F.lip, z], 0xd8f6f4, 1);
    for (let j = 0; j < 10; j++) { const a0 = j / 10 * Math.PI, a1 = (j + 1) / 10 * Math.PI, y = poolY + .06;
      quadTo(P, C, [cx + Math.cos(a0) * r, y, z + Math.sin(a0) * r], [cx + Math.cos(a0) * R, y, z + Math.sin(a0) * R], [cx + Math.cos(a1) * R, y, z + Math.sin(a1) * R], [cx + Math.cos(a1) * r, y, z + Math.sin(a1) * r], 0xf4ffff, 1); }
    return new THREE.Mesh(geo(P, C), mat({ transparent: true, opacity: .8, cut: false, amt: .3, grain: 3 }));
  }
  // the stone bridge: piers on each bank, a slab, low parapets. B: { x0, x1, z0, z1, top, foot }
  function bridge(P, C, B) {
    const bt = B.top, foot = B.foot ?? bt - 7;
    boxTo(P, C, B.x0, foot, B.z0, B.x0 + 3.5, bt - .6, B.z1, STONE); boxTo(P, C, B.x1 - 3.5, foot, B.z0, B.x1, bt - .6, B.z1, STONE);
    boxTo(P, C, B.x0 + 3, bt - 1.6, B.z0, B.x1 - 3, bt - .6, B.z1, STONE); boxTo(P, C, B.x0, bt - .6, B.z0, B.x1, bt, B.z1, STONE);
    for (const z of [B.z0 - .3, B.z1]) boxTo(P, C, B.x0 + .5, bt, z, B.x1 - .5, bt + 1.1, z + .3, STONE);
  }
  // the watermill: plaster walls, a gable roof, a chimney, a door. M: { x0, x1, z0, z1, y, eave, ridge }
  function mill(P, C, M) {
    boxTo(P, C, M.x0, M.y, M.z0, M.x1, M.eave, M.z1, PLASTER);
    const rz = (M.z0 + M.z1) / 2, e = .7;
    quadTo(P, C, [M.x0 - e, M.eave - .4, M.z1 + e], [M.x1 + e, M.eave - .4, M.z1 + e], [M.x1 + e, M.ridge, rz], [M.x0 - e, M.ridge, rz], ROOF, 1);
    quadTo(P, C, [M.x1 + e, M.eave - .4, M.z0 - e], [M.x0 - e, M.eave - .4, M.z0 - e], [M.x0 - e, M.ridge, rz], [M.x1 + e, M.ridge, rz], ROOF, .82);
    quadTo(P, C, [M.x1, M.eave, M.z1], [M.x1, M.eave, M.z0], [M.x1, M.ridge - .3, rz], [M.x1, M.ridge - .3, rz], PLASTER, .92);   // gable ends
    quadTo(P, C, [M.x0, M.eave, M.z0], [M.x0, M.eave, M.z1], [M.x0, M.ridge - .3, rz], [M.x0, M.ridge - .3, rz], PLASTER, .88);
    boxTo(P, C, M.x1 - 3, M.eave + 1, M.z0 + 2, M.x1 - 1.4, M.ridge + 2.5, M.z0 + 3.6, STONE);
    boxTo(P, C, M.x0 + 1.5, M.y, M.z1, M.x0 + 3.3, M.y + 3.2, M.z1 + .15, WOOD);
  }
  // the sluice gate in a wall and a wooden flume on posts along a list of [x, y, z] points. groundAt(x, z) gives where posts stand.
  function flume(P, C, FL, groundAt) {
    const g = FL[0]; boxTo(P, C, g[0] - 1.5, g[1] - 2, g[2] - 1, g[0] + 1.5, g[1] + 2, g[2] + .2, WOOD);
    for (let s = 0; s < FL.length - 1; s++) {
      const fa = FL[s], fb = FL[s + 1], n = Math.max(2, Math.round(Math.hypot(fb[0] - fa[0], fb[2] - fa[2]) / 3));
      for (let j = 0; j < n; j++) {
        const t0 = j / n, t1 = (j + 1) / n, p0 = fa.map((v, q) => v + (fb[q] - v) * t0), p1 = fa.map((v, q) => v + (fb[q] - v) * t1);
        const dx = p1[0] - p0[0], dz = p1[2] - p0[2], L = Math.hypot(dx, dz), sx = -dz / L * .7, sz = dx / L * .7;
        quadTo(P, C, [p0[0] - sx, p0[1], p0[2] - sz], [p0[0] + sx, p0[1], p0[2] + sz], [p1[0] + sx, p1[1], p1[2] + sz], [p1[0] - sx, p1[1], p1[2] - sz], WOOD, 1.05);
        quadTo(P, C, [p0[0] + sx, p0[1] - .5, p0[2] + sz], [p0[0] - sx, p0[1] - .5, p0[2] - sz], [p1[0] - sx, p1[1] - .5, p1[2] - sz], [p1[0] + sx, p1[1] - .5, p1[2] + sz], WOOD, .7);
        if (j % 2 === 1) boxTo(P, C, p1[0] - .2, groundAt(p1[0], p1[2]) - .5, p1[2] - .2, p1[0] + .2, p1[1] - .5, p1[2] + .2, WOOD);
      }
    }
  }
  // the lift tower: two tall posts and a beam over the platform
  function liftTower(P, C, lf) {
    for (const x of [lf.x0 - .3, lf.x1 + .05]) boxTo(P, C, x, lf.low, lf.z0 - .3, x + .3, lf.high + 3, lf.z0, WOOD);
    boxTo(P, C, lf.x0 - .3, lf.high + 2.6, lf.z0 - .3, lf.x1 + .35, lf.high + 3.2, lf.z0, WOOD);
  }
  // a conch post: a tall post, an arm, a pink shell hanging
  function conch(P, C, x, y, z) {
    boxTo(P, C, x - .2, y, z - .2, x + .2, y + 4.2, z + .2, WOOD); boxTo(P, C, x - .2, y + 3.8, z - .2, x + 1.5, y + 4.2, z + .2, WOOD);
    boxTo(P, C, x + 1.0, y + 2.4, z - .3, x + 1.6, y + 3.3, z + .3, SHELL);
  }
  // a survey pin: a brass spike on a stone foot
  function pin(P, C, x, y, z) { boxTo(P, C, x - .45, y, z - .45, x + .45, y + .25, z + .45, STONE); boxTo(P, C, x - .12, y + .25, z - .12, x + .12, y + 1.6, z + .12, BRASS); }
  function stone(P, C, x0, y0, z0, x1, y1, z1) { boxTo(P, C, x0, y0, z0, x1, y1, z1, STONE); }
  // the mill wheel, its own mesh so it can turn (Day 8). Wh: { x, y, z, r }
  function wheel(Wh) {
    const b = new MODELS.B(41);
    b.add(new THREE.TorusGeometry(Wh.r - .25, .25, 4, 16), WOOD, {});
    b.add(new THREE.CylinderGeometry(.45, .45, 1.4, 8), WOODD, { rot: [Math.PI / 2, 0, 0] });
    for (let j = 0; j < 8; j++) { const a = j / 8 * Math.PI * 2; b.add(new THREE.BoxGeometry(.25, Wh.r * 2 - .4, .25), WOODD, { rot: [0, 0, a] }); b.add(new THREE.BoxGeometry(.9, .2, 1.2), WOOD, { pos: [Math.cos(a) * Wh.r, Math.sin(a) * Wh.r, 0], rot: [0, 0, a] }); }
    const m = b.mesh(MODELS.makeMat({ grain: 9 })); m.position.set(Wh.x, Wh.y, Wh.z + .6); return m;
  }
  const piecesMesh = (P, C) => new THREE.Mesh(geo(P, C), mat({ grain: 3 }));
  return { arch, falls, bridge, mill, flume, liftTower, conch, pin, stone, wheel, piecesMesh };
})();
