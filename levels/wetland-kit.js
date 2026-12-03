/* ======================= levels/wetland-kit.js =======================
   The grey-box pieces of Mirrormere (Level 3), kept by the second level builder (branch levels-2): the Sunken
   Belfry (leaning, and whole for the bell's flip), the bell, weeping willows, reeds, lily pads, the Frog Choir
   stone, the heron statue, sounding buoys, rafts, plank decks (jetties, boardwalk, weir walk), the fish ladder.
   Plain blocks at the right size until the model builder's models arrive. Draws into plain arrays like
   MEADOWKIT (and uses its trees, markers, chests and pins). */
const WETKIT = (() => {
  const M = MEADOWKIT, { quadTo, boxTo } = M;          // textured through MEADOWKIT's colour-to-tile table
  const STONE = 0xb8b4a8, STONE_D = 0x8c887c, MOSS = 0x7f9a5a, WOOD = 0x8a5a2e, WOOD_L = 0xb07a44, LOG = 0x9a6a3a;
  const WILLOW = 0x7aa848, WILLOW_D = 0x5e8c3a, REED = 0xb8b070, REED_G = 0x7c9a48, PAD = 0x4f9a46, ROOF = 0x6a7a8c;
  const mesh = M.mesh;
  // planks on deck squares: one board per square at its top, darker every other row
  function planks(P, C, list) { for (const [x, z, top] of list) boxTo(P, C, x, top - .3, z, x + 1, top, z + 1, (x + z) % 2 ? WOOD_L : 0xa06c3a); }
  function posts(P, C, list, depth = 2.4) { for (const [x, z, top] of list) boxTo(P, C, x - .15, top - depth, z - .15, x + .15, top + .2, z + .15, WOOD); }
  // a weeping willow: thick trunk, a broad crown, and curtains of hanging leaves down to s * 1.2 m off the ground
  function willow(P, C, x, y, z, s = 1) {
    boxTo(P, C, x - .6 * s, y, z - .6 * s, x + .6 * s, y + 5 * s, z + .6 * s, 0x6a4a30);
    boxTo(P, C, x - 4.5 * s, y + 4.6 * s, z - 4.5 * s, x + 4.5 * s, y + 7.4 * s, z + 4.5 * s, WILLOW);
    boxTo(P, C, x - 2.6 * s, y + 7.4 * s, z - 2.6 * s, x + 2.6 * s, y + 8.6 * s, z + 2.6 * s, WILLOW_D);
    for (let k = 0; k < 12; k++) { const a = k / 12 * Math.PI * 2, r = 4.2 * s, px = x + Math.cos(a) * r, pz = z + Math.sin(a) * r, hang = (1.2 + (k % 3) * .7) * s;
      boxTo(P, C, px - .5 * s, y + hang, pz - .5 * s, px + .5 * s, y + 4.7 * s, pz + .5 * s, k % 2 ? WILLOW : WILLOW_D); }
  }
  // a clump of reeds: a few thin tall stalks with brown heads
  function reeds(P, C, x, y, z, n = 6, seed = 0) {
    for (let k = 0; k < n; k++) { const a = (k * 2.4 + seed) % 6.28, r = .3 + (k % 3) * .35, px = x + Math.cos(a) * r, pz = z + Math.sin(a) * r, h = 2 + ((k * 7 + seed * 3) % 5) * .3;
      boxTo(P, C, px - .06, y, pz - .06, px + .06, y + h, pz + .06, k % 2 ? REED_G : REED); boxTo(P, C, px - .1, y + h - .5, pz - .1, px + .1, y + h, pz + .1, 0x7a5232); }
  }
  function lilyPad(P, C, x, y, z, r = .8) { boxTo(P, C, x - r, y, z - r, x + r, y + .06, z + r, PAD); boxTo(P, C, x - r * .7, y + .06, z - r * .7, x + r * .7, y + .09, z + r * .7, 0x5fae50); }
  function frogStone(P, C, x, y, z) {
    boxTo(P, C, x - 1.6, y - .5, z - 1.6, x + 1.6, y + 2.2, z + 1.6, STONE_D); boxTo(P, C, x - 1.1, y + 2.2, z - 1.1, x + 1.1, y + 3.1, z + 1.1, STONE);
    for (const [dx, dz] of [[0, -3.5], [3.5, 0], [0, 3.5], [-3.5, 0]]) { lilyPad(P, C, x + dx, y, z + dz, 1.1); boxTo(P, C, x + dx - .3, y + .1, z + dz - .3, x + dx + .3, y + .6, z + dz + .3, 0x6ab04a); }
  }
  // the stone heron on its plinth, looking west (-x)
  function heron(P, C, x, y, z) {
    boxTo(P, C, x - 1, y, z - 1, x + 1, y + 1.2, z + 1, STONE_D);
    boxTo(P, C, x - .1, y + 1.2, z - .1, x + .1, y + 2.4, z + .1, STONE); boxTo(P, C, x - .6, y + 2.4, z - .35, x + .7, y + 3.2, z + .35, STONE);
    boxTo(P, C, x - .55, y + 3.2, z - .12, x - .3, y + 4.6, z + .12, STONE); boxTo(P, C, x - .75, y + 4.5, z - .18, x - .2, y + 4.9, z + .18, STONE); boxTo(P, C, x - 1.6, y + 4.6, z - .06, x - .75, y + 4.75, z + .06, 0xd8a040);
  }
  // a sounding buoy: a red float with a brass survey pin on top (the level's pins are buoys)
  function buoy(P, C, x, y, z) { boxTo(P, C, x - 1, y - .4, z - 1, x + 1, y, z + 1, 0xc8443a); boxTo(P, C, x - .7, y - .4, z - .7, x + .7, y + .15, z + .7, 0xf0e6d0); M.pin(P, C, x, y + .15, z); }
  // a raft: four logs and a pole. Its own mesh (it moves). Centred on 0, its deck at y 0.
  function raft() {
    const P = [], C = [];
    for (let k = 0; k < 4; k++) boxTo(P, C, -1.5 + k * .75, -.55, -1.5, -.8 + k * .75, 0, 1.5, k % 2 ? LOG : 0xa87a46);
    for (const z of [-1.1, 1.1]) boxTo(P, C, -1.55, 0, z - .1, 1.55, .12, z + .1, WOOD);
    boxTo(P, C, 1.1, -.4, 1.0, 1.2, 3.4, 1.1, WOOD);
    return mesh(P, C);
  }
  /* the Sunken Belfry. leaning(): the half-sunk tower as it stands, broken off, tilted (its own mesh, pivoting
     at its base). whole(): the tower straight and whole, as in the reflection (shown during the bell's flip).
     B: { x, z, y (the islet), w (width), h (whole height) } */
  function belfryLeaning(B) {
    const P = [], C = [], w = B.w / 2, hb = B.h * .62;
    boxTo(P, C, -w, -4, -w, w, hb, w, STONE);
    for (let y = 2; y < hb - 1; y += 4) boxTo(P, C, -w - .05, y, -w - .05, w + .05, y + .4, w + .05, STONE_D);
    boxTo(P, C, -.9, 0, -w - .1, .9, 3, -w, 0x3a3028);                                    // the door, facing north (the causeway)
    boxTo(P, C, -.8, hb - 5, -w - .1, .8, hb - 3, -w, 0x3a3028);
    for (const [x0, x1, h] of [[-w, -w + 1.6, 2.2], [-w + 3, w - 2, 1.2], [w - 1.2, w, 3]]) boxTo(P, C, x0, hb, -w, x1, hb + h, -w + 1, STONE_D);   // the broken top
    for (let k = 0; k < 6; k++) boxTo(P, C, -w - .1 + (k % 3) * 2, (k * 5) % 9, -w - .1, -w + 1.2 + (k % 3) * 2, (k * 5) % 9 + 1.6, -w + .2, MOSS);
    const m = mesh(P, C); m.position.set(B.x, B.y, B.z); m.rotation.set(-.3, 0, .08); return m;   // leaning north (sideways from the jetty)
  }
  function belfryWhole(B) {
    const P = [], C = [], w = B.w / 2, x = B.x, z = B.z, y = B.y, top = y + B.h;
    boxTo(P, C, x - w, y, z - w, x + w, top, z + w, 0xd4d0c4);
    for (let yy = y + 2; yy < top - 1; yy += 4) boxTo(P, C, x - w - .05, yy, z - w - .05, x + w + .05, yy + .4, z + w + .05, STONE);
    boxTo(P, C, x - .9, y, z - w - .1, x + .9, y + 3, z - w, 0x3a3028);
    boxTo(P, C, x - 1, top - 5, z - w - .1, x + 1, top - 2.5, z - w, 0xffd070);              // the lit window of the top room
    M.pyramid(P, C, x, z, w + .8, top, top + 6, ROOF);
    return mesh(P, C);
  }
  // the bell on a post (Pip strikes it): a frame and a brass bell
  function bell(P, C, x, y, z) {
    for (const dx of [-.8, .6]) boxTo(P, C, x + dx, y, z - .1, x + dx + .2, y + 3, z + .1, WOOD);
    boxTo(P, C, x - .9, y + 2.9, z - .15, x + .9, y + 3.2, z + .15, WOOD);
    boxTo(P, C, x - .5, y + 1.7, z - .5, x + .5, y + 2.8, z + .5, 0xe0aa3a); boxTo(P, C, x - .65, y + 1.6, z - .65, x + .65, y + 1.8, z + .65, 0xc8902a);
  }
  // the weir walk's rails and the sluice gates along the crest
  function weir(P, C, x0, x1, z0, z1, top) {
    for (const z of [z0, z1 - .15]) boxTo(P, C, x0, top + .8, z, x1, top + .95, z + .15, WOOD);
    for (let x = x0 + 6; x < x1 - 2; x += 12) { boxTo(P, C, x - .3, top - 2, z1 - .2, x + .3, top + 2.2, z1 + .4, STONE_D); boxTo(P, C, x + .3, top - 1, z1 - .05, x + 5.7, top + .2, z1 + .15, WOOD); }
  }
  // fish ladder pools: a shallow trough of water on each step, along the east side of the steps
  function ladderPools(P, C, steps) { for (const [x0, z0, x1, z1, top] of steps) { boxTo(P, C, x0, top, z0, x1, top + .5, z0 + .3, STONE); boxTo(P, C, x0 + .3, top + .05, z0 + .3, x1 - .3, top + .35, z1, 0x58c8d0); } }
  return { mesh, planks, posts, willow, reeds, lilyPad, frogStone, heron, buoy, raft, belfryLeaning, belfryWhole, bell, weir, ladderPools };
})();
