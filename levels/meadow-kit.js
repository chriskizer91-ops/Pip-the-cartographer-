/* ======================= levels/meadow-kit.js =======================
   The grey-box pieces of Windmill Rise (Level 2), kept by the second level builder (branch levels-2):
   the windmill and its sails, Pip's map cottage, plank bridges, the drawbridge leaves, scarecrows, the well,
   the sheep pen, the bounce mushroom, trees, markers for characters and chests, a washing line, a sign.
   Plain blocks at the right size until the model builder's models arrive. Like COVEKIT, each draws into
   plain arrays with LAND.quadTo / LAND.boxTo so a level merges them into one mesh. */
const MEADOWKIT = (() => {
  const { quadTo, boxTo, geo, mat } = LAND;
  const STONE = 0xb3ab9c, STONE_D = 0x8f887b, WOOD = 0x8a5a2e, WOOD_L = 0xb07a44, PLASTER = 0xeee2c6, ROOF = 0xc2503a, THATCH = 0xc9a45a;
  const LEAF = 0x3f8a36, LEAF_L = 0x5ea83e, LEAF_D = 0x2f6e2c, BARK_W = 0xe8e2d4, RED = 0xd8443a, CLOTH = [0xf4f0e6, 0x7fb7e0, 0xe8b04a];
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
      C.push(...B);
    }
    const m = new THREE.Mesh(geo(P, C), mat({ grain: 3 })); m.position.set(hub.x, hub.y, hub.z); return m;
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
  const mesh = (P, C) => new THREE.Mesh(geo(P, C), mat({ grain: 3 }));
  return { pin, mesh, windmill, sails, cottage, plankBridge, highBridge, drawLeaf, scarecrow, well, wall, mushroom, tree, marker, chest, sign, laundry, pyramid };
})();
