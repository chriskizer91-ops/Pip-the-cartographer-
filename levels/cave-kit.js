/* ======================= levels/cave-kit.js =======================
   The grey-box pieces of Lantern Deep (Level 5): stalagmites, crystals, giant glowcaps, the mine-cart track on
   its trestles and the cart, the Vault rock with its round door, echo stones, the root curtain, Grandcap,
   Digby's broken cart, the lantern's pedestal, the moonbeam, and see-through "lantern only" bridges.
   Blocks and prisms at the right size, in their colour family, until the model builder's models arrive.

   Two kinds of sink, one of each per 144 m area: lit pieces (rock, wood) and glowing pieces (glowcaps,
   crystals, moss, the lantern), which are drawn at full brightness whatever the light, so they glow in the
   dark cave. Shapes come from FORESTKIT (prism, obox, box, annulus). */
const CAVEKIT = (() => {
  const { geo, mat, TILE } = LAND, K = new Proxy({}, { get: (t, k) => FORESTKIT[k] });   // (forest-kit.js comes after this file on the page: look its pieces up when used)
  const ROCKX = [TILE.cave, 5], PLANKX = [TILE.plank, 2];
  const C = {
    rock: 0xc4d0ff, rockL: 0xe4ecff, rockD: 0x98a6dc, wood: 0xc8a078, woodD: 0x9a7654, rail: 0xa8b0c4, iron: 0x4a4e5c,
    cap: 0x46e0c8, capT: 0x9ff6e6, gill: 0x2a9a90, stem: 0xc8e4ec, moss: 0x52e6b4, crystal: [0xff5a86, 0x5aa8ff, 0xffd44a],
    vault: 0xe0e8ff, door: 0xc8d4f4, ink: 0x14141c, puff: 0xb48ad8, puffS: 0xf0e0f4, mole: 0x6a5a5a, lantern: 0x9ffff0, gold: 0xe8b84a,
    beam: 0xd8e8ff, ghost: 0x7ff0e0, root: 0x9a8468, echo: 0xb8c4e4
  };
  const rnd = (a, b) => LAND.h1(a * 1.37 + 3.1, b * 2.11 + 7.7);
  /* sinks: lit and glowing, one each per area */
  function sinks(area = 144) {
    const lit = K.sinks(area), glow = new Map();
    const g = (x, z) => { const k = Math.floor(x / area) + ',' + Math.floor(z / area); let s = glow.get(k); if (!s) glow.set(k, s = { P: [], C: [], T: [] }); return s; };
    const meshes = () => [...lit.meshes(), ...[...glow.values()].filter(s => s.P.length).map(s => { return new THREE.Mesh(geo(s.P, s.C), glowMat()); })];
    return { at: lit.at, glow: g, meshes };
  }

  // glowing things: their own colour, a little brighter on top and at the edges of the shape, so the facets still read
  let GM = null; function glowMat() { if (GM) return GM; GM = new THREE.MeshBasicMaterial({ vertexColors: true, toneMapped: false }); GM.onBeforeCompile = sh => { sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vGW;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvGW = (modelMatrix * vec4(position, 1.)).xyz;');
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vGW;').replace('#include <color_fragment>', '#include <color_fragment>\n{ vec3 n = normalize(cross(dFdx(vGW), dFdy(vGW))); diffuseColor.rgb *= .62 + .42 * (n.y * .5 + .5) + .16 * dot(n, vec3(-.6, 0., .8)); }'); }; return GM; }
  /* a stalagmite: a tapering six-sided spike, r wide at the floor, h tall */
  function stalagmite(s, x, z, y, r, h, hex = C.rock) {
    K.prism(s, x, z, r, r * .55, y - .5, y + h * .45, 6, hex, ROCKX, false, rnd(x, z) * 3);
    K.prism(s, x, z, r * .55, .12, y + h * .45, y + h, 6, hex, ROCKX, true, rnd(x, z) * 3);
  }
  /* a crystal: a tall glowing hexagonal point (glow sink) */
  function crystal(sg, x, z, y, h, r, hex) {
    if (h > 4) LAND.glow(x, y + h * .5, z, 9, hex, 1.5, 1);
    // smaller points leaning out round the big one
    for (let j = 0; j < 4; j++) { const a = j * 1.7 + x, q = r * .42, H = h * (.3 + .2 * rnd(x, j)), bx = x + Math.cos(a) * r * .9, bz = z + Math.sin(a) * r * .9, tx = bx + Math.cos(a) * H * .5, tz = bz + Math.sin(a) * H * .5; for (let k = 0; k < 5; k++) { const a0 = k / 5 * 6.283, a1 = (k + 1) / 5 * 6.283, p = (c, y2, aa, R) => [c[0] + Math.cos(aa) * R, y2, c[1] + Math.sin(aa) * R], m0 = [bx, bz], m1 = [bx + (tx - bx) * .75, bz + (tz - bz) * .75]; K.quad(sg, p(m0, y, a1, q), p(m0, y, a0, q), p(m1, y + H * .75, a0, q * .9), p(m1, y + H * .75, a1, q * .9), hex, .95); K.quad(sg, p(m1, y + H * .75, a1, q * .9), p(m1, y + H * .75, a0, q * .9), [tx, y + H, tz], [tx, y + H, tz], hex, 1.05); } }
    K.prism(sg, x, z, r, r * .9, y, y + h * .78, 6, hex, null, false, .3);
    K.prism(sg, x, z, r * .9, .05, y + h * .78, y + h, 6, hex, null, true, .3);
  }
  /* a giant glowcap: a pale stem and a wide glowing cap whose top is the floor at `top` (stem in s, cap in sg) */
  function glowcap(s, sg, x, z, base, top, r, hex = C.cap) {
    LAND.glow(x, top - .5, z, r * 3.4, hex, 1.3, .9);
    K.prism(s, x, z, r * .3, r * .22, base - 1, top - .6, 8, C.stem);
    K.prism(sg, x, z, r, r * .92, top - .9, top - .25, 12, C.gill, null, false);        // the rim
    K.prism(sg, x, z, r * .92, r * .55, top - .25, top, 12, hex, null, false);           // the top (flat, walkable)
    K.annulus(sg, x, z, .01, r * .56, 0, Math.PI * 2, top + .02, .05, C.capT);
    K.annulus(sg, x, z, r * .3, r, 0, Math.PI * 2, top - .88, .02, C.gill);              // the glowing gills underneath
  }
  /* a small cluster of glowcaps on the floor (decoration) */
  function smallCaps(sg, x, z, y, n = 3) {
    LAND.glow(x, y + .8, z, 5.5, C.cap, 1.1, .55);
    for (let j = 0; j < n; j++) { const a = j * 2.3 + rnd(x, j) * 2, d = .6 + j * .5, cx = x + Math.cos(a) * d, cz = z + Math.sin(a) * d, h = .5 + rnd(cx, cz) * .9, r = .3 + rnd(cz, cx) * .35;
      K.prism(sg, cx, cz, .08, .07, y, y + h, 4, C.stem, null, false); K.prism(sg, cx, cz, r * .5, r, y + h - r * .35, y + h - r * .12, 8, C.gill, null, false); K.prism(sg, cx, cz, r, r * .62, y + h - r * .12, y + h + r * .3, 8, C.cap, null, false); K.prism(sg, cx, cz, r * .62, .04, y + h + r * .3, y + h + r * .52, 8, C.capT); }
  }
  /* glowing moss: flat patches a hair above the floor */
  function moss(sg, x0, z0, x1, z1, y) { K.quad(sg, [x0, y + .03, z0], [x0, y + .03, z1], [x1, y + .03, z1], [x1, y + .03, z0], C.moss, .8); }

  /* the mine-cart track along a sampled path [{x, z, y}], with sleepers, two rails and trestle legs down to the ground */
  function track(s, pts, ground, step = 2) {
    for (let j = 0; j + step < pts.length; j += step) {
      const a = pts[j], b = pts[j + step], dx = b.x - a.x, dz = b.z - a.z, l = Math.hypot(dx, dz) || 1, nx = -dz / l, nz = dx / l;
      K.obox(s, [a.x, a.z], [a.x + dx * .3, a.z + dz * .3], 2.6, a.y - .95, a.y - .95 + (b.y - a.y) * .3, .2, C.wood, PLANKX);   // a sleeper (the track runs a metre below the cart's floor)
      for (const o of [-.75, .75]) K.obox(s, [a.x + nx * o, a.z + nz * o], [b.x + nx * o, b.z + nz * o], .16, a.y - .78, b.y - .78, .14, C.rail);
      if (j % (step * 4) === 0) { const g = ground(a.x, a.z); if (a.y - g > 2.2) for (const o of [-1.1, 1.1]) K.box(s, a.x + nx * o - .2, g - .5, a.z + nz * o - .2, a.x + nx * o + .2, a.y - 1.1, a.z + nz * o + .2, C.woodD);
        if (a.y - g > 6) K.obox(s, [a.x - nx * 1.1, a.z - nz * 1.1], [a.x + nx * 1.1, a.z + nz * 1.1], .2, (a.y - 1 + g) / 2, (a.y - 1 + g) / 2, .2, C.woodD); }
    }
  }
  /* the mine cart (its own mesh, origin at the middle of its floor, facing +z): 2.6 wide, 3.6 long */
  function cart() {
    const s = { P: [], C: [], T: [] };
    K.box(s, -1.3, -.6, -1.8, 1.3, 0, 1.8, C.iron);                          // the floor
    for (const [x0, z0, x1, z1] of [[-1.3, -1.8, -1.1, 1.8], [1.1, -1.8, 1.3, 1.8], [-1.3, -1.8, 1.3, -1.6], [-1.3, 1.6, 1.3, 1.8]]) K.box(s, x0, 0, z0, x1, .9, z1, C.wood);   // low sides
    K.box(s, -1.35, .9, -1.85, 1.35, 1.0, 1.85, C.gold, null, false);
    for (const x of [-1.0, 1.0]) for (const z of [-1.2, 1.2]) K.prism(s, x * 1.05, z, .38, .38, -.75, -.35, 8, C.iron);
    const m = new THREE.Mesh(geo(s.P, s.C, s.T), mat({ grain: 3 })); return m;
  }
  /* the Vault rock: a squarish crag on the island with the great round door on its south face (z1) */
  function vault(s, sg, x0, z0, x1, z1, y0, y1, door) {
    LAND.glow((x0 + x1) / 2, door.y + door.r, z1 + 2, 17, C.door, 1.5, .8);
    K.box(s, x0, y0 - 1, z0, x1, y1, z1, C.vault, ROCKX);
    K.box(s, x0 + 2, y1, z0 + 1, x1 - 3, y1 + 4, z1 - 2, C.rockL, ROCKX);
    const cx = (x0 + x1) / 2, cy = door.y + door.r;
    for (let j = 0; j < 16; j++) { const a0 = j / 16 * Math.PI * 2, a1 = (j + 1) / 16 * Math.PI * 2, R = door.r, r = R - .7, z = z1 + .05;
      K.quad(sg, [cx + Math.cos(a0) * r, cy + Math.sin(a0) * r, z], [cx + Math.cos(a1) * r, cy + Math.sin(a1) * r, z], [cx + Math.cos(a1) * R, cy + Math.sin(a1) * R, z], [cx + Math.cos(a0) * R, cy + Math.sin(a0) * R, z], C.door, 1); }
    for (let j = 0; j < 8; j++) { const a = j / 8 * Math.PI * 2; K.quad(sg, [cx, cy, z1 + .04], [cx + Math.cos(a) * .3, cy + Math.sin(a) * .3, z1 + .04], [cx + Math.cos(a) * (door.r - .8), cy + Math.sin(a) * (door.r - .8), z1 + .04], [cx + Math.cos(a + .12) * (door.r - .8), cy + Math.sin(a + .12) * (door.r - .8), z1 + .04], C.door, .8); }
  }
  /* an echo stone (a survey pin here): a standing stone with a ring carved round it */
  function echoStone(s, sg, x, z, y) { LAND.glow(x, y + 1.7, z, 6, C.capT, 1, .7); K.prism(s, x, z, .9, .6, y - .3, y + 2.6, 6, C.echo, ROCKX); K.prism(sg, x, z, .95, .95, y + 1.6, y + 1.8, 6, C.capT, null, false); }
  /* a curtain of hanging roots across a doorway (Pip walks through it) */
  function roots(s, x0, x1, z, y0, y1) { for (let x = x0; x < x1; x += .45) { const b = y0 + rnd(x, z) * 1.2; K.box(s, x, b, z - .08 + rnd(z, x) * .2, x + .14, y1, z + .08 + rnd(z, x) * .2, C.root); } K.box(s, x0 - .5, y1, z - .6, x1 + .5, y1 + 1.4, z + .6, C.rockD); }
  /* Grandcap stand-in: a sleeping Puffcap four times the size, a dome with a stalk (a solid circle in the level) */
  function grandcap(s, sg, x, z, y, r) {
    LAND.glow(x, y + r, z, r * 3 + 3, C.puff, 1, .5);
    K.prism(s, x, z, r * .55, r * .5, y - .2, y + r * .6, 10, C.puffS);
    K.prism(sg, x, z, r, r * .95, y + r * .55, y + r * .85, 14, C.puff, null, false); K.prism(sg, x, z, r * .95, .2, y + r * .85, y + r * 1.45, 14, C.puff);
    for (const o of [-.35, .35]) K.box(s, x + o * r - .3, y + r * .35, z + r * .5, x + o * r + .3, y + r * .42, z + r * .58, 0x2a2030);   // shut eyes
  }
  /* Digby's broken cart, tipped on its side, and a mole-sized stand-in */
  function digby(s, x, z, y) {
    K.obox(s, [x - 1.8, z], [x + 1.8, z], 2.6, y + 1.3, y + 1.3, 1.3, C.wood); K.prism(s, x + 1.6, z + 1.8, .4, .4, y, y + .8, 8, C.iron);
    K.prism(s, x - 2.5, z + 2, .5, .45, y, y + 1.1, 8, C.mole); K.prism(s, x - 2.5, z + 2, .45, .1, y + 1.1, y + 1.5, 8, 0xe8a0a0);
  }
  /* the lantern on its pedestal in the grove */
  function pedestal(s, sg, x, z, y) { LAND.glow(x, y + 1.7, z, 15, 0xffd890, 2, 1.1); K.prism(s, x, z, 1.1, .8, y - .2, y + 1.2, 8, C.rockL, ROCKX); K.prism(sg, x, z, .32, .32, y + 1.2, y + 1.9, 6, C.lantern); K.prism(sg, x, z, .38, .05, y + 1.9, y + 2.2, 6, C.gold); }
  /* a stone slab bridge (seen only in lantern light, later): see-through teal, its own mesh */
  function ghostBridge(list) {
    const s = { P: [], C: [], T: [] };
    for (const { a, b, h0, h1, w } of list) { K.obox(s, a, b, w, h0, h1, .5, C.ghost); for (const side of [-1, 1]) { const dx = b[0] - a[0], dz = b[1] - a[1], l = Math.hypot(dx, dz), nx = -dz / l * (w / 2 - .15) * side, nz = dx / l * (w / 2 - .15) * side;
      K.obox(s, [a[0] + nx, a[1] + nz], [b[0] + nx, b[1] + nz], .2, h0 + 1.1, h1 + 1.1, .2, C.ghost); } }
    const m = new THREE.Mesh(geo(s.P, s.C), new THREE.MeshBasicMaterial({ vertexColors: true, transparent: true, opacity: .55, depthWrite: false })); m.renderOrder = 2; return m;
  }
  /* the moonbeam: a tall pale see-through column from the roof hole onto (x, z), plus a soft pool on the ground */
  function beam(x, z, y0, y1, r) {
    const s = { P: [], C: [] }, n = 12;
    for (let j = 0; j < n; j++) { const a0 = j / n * Math.PI * 2, a1 = (j + 1) / n * Math.PI * 2, R1 = r * 1.15;
      LAND.quadTo(s.P, s.C, [x + Math.cos(a0) * r, y0, z + Math.sin(a0) * r], [x + Math.cos(a1) * r, y0, z + Math.sin(a1) * r], [x + Math.cos(a1) * R1, y1, z + Math.sin(a1) * R1], [x + Math.cos(a0) * R1, y1, z + Math.sin(a0) * R1], C.beam, 1); }
    const m = new THREE.Mesh(geo(s.P, s.C), new THREE.MeshBasicMaterial({ vertexColors: true, transparent: true, opacity: .2, depthWrite: false, side: THREE.DoubleSide })); m.renderOrder = 3; return m;
  }
  /* an ink seep down a wall: black streaks (the hint that the blot is more than ink) */
  function ink(sg, x, z, y, w, h, face) {   // face: the way the wall faces, [nx, nz]
    const [nx, nz] = face, tx = -nz, tz = nx;
    for (let j = 0; j < 5; j++) { const o = (j / 4 - .5) * w, l = h * (.5 + rnd(x + j, z) * .5), px = x + tx * o + nx * .06, pz = z + tz * o + nz * .06;
      K.quad(sg, [px - tx * .25, y + h, pz - tz * .25], [px + tx * .25, y + h, pz + tz * .25], [px + tx * .12, y + h - l, pz + tz * .12], [px - tx * .12, y + h - l, pz - tz * .12], C.ink, 1); }
  }
  return { C, sinks, stalagmite, crystal, glowcap, smallCaps, moss, track, cart, vault, echoStone, roots, grandcap, digby, pedestal, ghostBridge, beam, ink };
})();
