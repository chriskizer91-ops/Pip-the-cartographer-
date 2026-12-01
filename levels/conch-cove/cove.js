/* ======================= levels/conch-cove/cove.js =======================
   Conch Cove, Day 1: the grey-box. The whole cove shaped in plain blocks on a 1 metre height grid:
   Lookout Bluff and four terraces, the river trench, the pool and the lagoon, the canyon walls with
   the Great Arch, boxes for the mill, the bridge, the lift, the flume, the conch posts and the pins.

   It plugs into the shared runtime without changing it: ROOM.build is wrapped so a room with
   `cove: true` is built here, and the result has the same shape ROOM.build returns, so play.js
   (camera, walking, jumping, rolling) plays it unchanged. Day 2 moves the height grid into a shared
   land format (shared/land.js) so the builder and every hand-made level can use it.

   Units: 1 grid square = 1 metre. x runs west to east (0..96), z runs north to south (0..128).
   The camera always looks north. Heights: river and lagoon 0, banks 1 (west) and 2 (east),
   terraces 4 / 8 / 12, Lookout Bluff 16, canyon rim 32, back ridges 38 and up. */
const COVE = (() => {
  const W = 96, D = 128, RIM = 32, RIDGE = 38;
  const KIND = { rock: 0, grass: 1, sand: 2, bank: 3, yard: 4, beach: 5, ledge: 6 };
  // grey-box colours: plain, but in the picture's families so the shapes read the same way
  const TOP = [0xb7a49a, 0x8fb257, 0xe6cd8c, 0x9ebd62, 0xb4aa98, 0xf0dca4, 0x9aae5a];
  const SIDE = [0xb09184, 0xcfa66a, 0xcfa66a, 0x9c7c54, 0x9a8f80, 0xd8c088, 0xcfa66a];
  const WATER = 0x37bcc4, WATER_HI = 0x8fe6e0;

  const G = new Float32Array(W * D), KD = new Uint8Array(W * D), WET = new Uint8Array(W * D), WALK = new Float32Array(W * D);
  const I = (x, z) => z * W + x;
  const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
  function inPoly(x, z, P) { let c = false; for (let i = 0, j = P.length - 1; i < P.length; j = i++) { const [xi, zi] = P[i], [xj, zj] = P[j]; if ((zi > z) !== (zj > z) && x < (xj - xi) * (z - zi) / (zj - zi) + xi) c = !c; } return c; }
  function segT(x, z, a, b) { const dx = b[0] - a[0], dz = b[1] - a[1], t = clamp(((x - a[0]) * dx + (z - a[1]) * dz) / (dx * dx + dz * dz), 0, 1); return [t, Math.hypot(x - a[0] - dx * t, z - a[1] - dz * t)]; }
  function lineDist(x, z, L) { let best = 1e9; for (let i = 0; i < L.length - 1; i++) best = Math.min(best, segT(x, z, L[i], L[i + 1])[1]); return best; }
  const h1 = (a, b) => { const s = Math.sin(a * 127.1 + b * 311.7) * 43758.5453; return s - Math.floor(s); };

  /* ---------------- the plan, in metres ---------------- */
  // the floor of the cove, inside the canyon walls
  const COVE_FLOOR = [[14, 12], [82, 12], [82, 86], [92, 90], [96, 90], [96, 128], [0, 128], [0, 92], [6, 62], [10, 30]];
  // four terraces stepping down north and east from Lookout Bluff; edges wobble in whole metres, like stacked blocks
  const TER = [{ xE: 46, zN: 58 }, { xE: 38, zN: 72 }, { xE: 28, zN: 86 }, { xE: 18, zN: 100 }];
  const wobX = (z, k) => Math.round(1.6 * Math.sin(z * .19 + k * 1.7) + .9 * Math.sin(z * .47 + k * 2.3));
  const wobZ = (x, k) => Math.round(1.6 * Math.sin(x * .17 + k * 2.9) + .9 * Math.sin(x * .41 + k));
  function terrace(x, z) { let n = 0; for (let k = 0; k < 4; k++) { const t = TER[k]; if (x < t.xE + wobX(z, k) && z > t.zN + wobZ(x, k)) n = k + 1; else break; } return n; }
  // the river: from the waterfall pool south past the mill to the lagoon
  const RIVER = [[46, 20], [49, 30], [54, 38], [56, 50], [57, 62], [59, 74], [63, 86]];
  const riverW = z => 4 + clamp((z - 30) / 56, 0, 1) * 1.2;
  const POOL = { x: 46, z: 17, rx: 12.5, rz: 6.5 };
  const LAGOON = [[50, 84], [66, 80], [80, 84], [90, 92], [92, 104], [88, 118], [74, 124], [52, 124], [45, 116], [45, 92]];
  const STRAND = [[88, 92], [96, 90], [96, 124], [86, 122], [90, 110]];
  const RACE = [[69, 40], [69, 46], [62, 49], [56, 50]];                 // the mill race back to the river
  const LEDGE = [[9, 35], [20, 35], [21, 47], [9, 47]];                   // the side ledge on the west bank (the sluice crank, Day 8)
  const ARCH = { x0: 40, x1: 54, z0: 6, z1: 12, top: RIM, soffit: 24 };  // the Great Arch: a deck of rock over the falls
  const FALLS = { x0: 43, x1: 51, lip: 22 };                              // the notch behind the arch the water pours from
  const BRIDGE = { x0: 51, x1: 64, z0: 62, z1: 66 };
  const MILL = { x0: 64, x1: 74, z0: 28, z1: 38, eave: 9, ridge: 13 };
  const WHEEL = { x: 69, z: 39.2, r: 3.2 };
  const LIFT = { x0: 79, x1: 82, z0: 22, z1: 25, low: 2, high: RIM, speed: 2.5 };
  // the sandy path: [from, to, height at start, height at end]; a flat stretch has equal heights
  const RAMPS = [
    [[9.5, 106], [9.5, 93], 16, 12],      // bluff down to terrace 3
    [[22, 92.5], [34, 92.5], 12, 8],      // terrace 3 down to terrace 2
    [[33.5, 85], [33.5, 66], 8, 4],       // terrace 2 down to terrace 1
    [[40, 64.5], [52, 64.5], 4, 1],       // terrace 1 down to the river bank
    [[30.5, 45.5], [19, 45.5], 1, 5]      // the river bank up onto the side ledge
  ];
  const PATHS = [[[5, 123], [9.5, 106]], [[9.5, 93], [9.5, 92.5], [22, 92.5]], [[34, 92.5], [33.5, 85]], [[33.5, 66], [33.5, 64.5], [40, 64.5]],
    [[64, 64], [74, 52], [78, 30], [80.5, 25]]];
  // the way Pip walks from the bluff to the top of the arch (also the walk-time test)
  const ROUTE = [[6, 122], [9.5, 106], [9.5, 93], [9.5, 92.5], [22, 92.5], [34, 92.5], [33.5, 85], [33.5, 66], [33.5, 64.5], [40, 64.5], [52, 64.5],
    [64, 64.5], [74, 52], [78, 30], [80.5, 23.5], 'lift', [84, 23.5], [87, 10], [47, 9]];
  const CONCHS = [[10.5, 115], [65.5, 61], [56, 9]];                     // bluff, bridge, arch
  const PINS = [[3.5, 108], [69, 33, 'roof'], [47, 9]];                  // bluff, mill roof, top of the arch
  const START = { x: 6, z: 122, face: 0 };

  /* ---------------- shape the grid ---------------- */
  for (let z = 0; z < D; z++) for (let x = 0; x < W; x++) {
    const cx = x + .5, cz = z + .5, i = I(x, z);
    let h = RIM, k = KIND.rock, wet = 0;
    if (cz < 2 || cx > 94 || (cx < 2 && cz < 92)) h = RIDGE + Math.floor(h1(Math.floor(cx / 4), Math.floor(cz / 4)) * 3) * 2;   // the ridges behind the rim
    else if (inPoly(cx, cz, COVE_FLOOR)) {
      const t = terrace(cx, cz);
      if (t) { h = t * 4; k = KIND.grass; }
      else { const rx = RIVER.reduce((a, p, j) => j && cz >= RIVER[j - 1][1] && cz < p[1] ? RIVER[j - 1][0] + (p[0] - RIVER[j - 1][0]) * (cz - RIVER[j - 1][1]) / (p[1] - RIVER[j - 1][1]) : a, cz < 20 ? 46 : 63);
        h = cx > rx ? 2 : 1; k = KIND.bank; }
      if (cz > 123 && cx > 44) { h = 3; k = KIND.rock; }
    }
    G[i] = h; KD[i] = k; WET[i] = wet;
  }
  const each = (fn) => { for (let z = 0; z < D; z++) for (let x = 0; x < W; x++) fn(x, z, x + .5, z + .5, I(x, z)); };
  // the mill yard, the side ledge, the strand
  each((x, z, cx, cz, i) => {
    if (cx > 59 && cx < 82 && cz > 22 && cz < 54 && G[i] === 2) KD[i] = KIND.yard;
    if (inPoly(cx, cz, LEDGE)) { G[i] = 5; KD[i] = KIND.ledge; }
    if (inPoly(cx, cz, STRAND)) { G[i] = 1; KD[i] = KIND.beach; }
  });
  // water: the pool, the river, the mill race, the lagoon; the notch and the hole under the arch
  each((x, z, cx, cz, i) => {
    const inCove = inPoly(cx, cz, COVE_FLOOR);
    let w = false;
    if (inCove && ((cx - POOL.x) / POOL.rx) ** 2 + ((cz - POOL.z) / POOL.rz) ** 2 < 1) w = true;
    if (inCove && cz >= 18 && cz < 88 && lineDist(cx, cz, RIVER) < riverW(cz)) w = true;
    if (inCove && lineDist(cx, cz, RACE) < 1.8) w = true;
    if (inPoly(cx, cz, LAGOON) && !inPoly(cx, cz, STRAND)) w = true;
    if (cx > ARCH.x0 && cx < ARCH.x1 && cz > ARCH.z0 && cz < ARCH.z1) w = true;                 // the pool reaches in under the arch
    if (cx > FALLS.x0 && cx < FALLS.x1 && cz < ARCH.z0) { G[i] = FALLS.lip; KD[i] = KIND.rock; WET[i] = 1; return; }
    if (w) { G[i] = 0; WET[i] = 1; }
  });
  // stepping blocks across the lagoon toward Hermit's Strand: the last one stops a jump short
  const STEPS = [[79, 88], [82, 93], [84.5, 98.5], [86, 104]];
  for (const [sx, sz] of STEPS) for (let z = sz - 1; z < sz + 1; z++) for (let x = sx - 1; x < sx + 1; x++) { const i = I(x, z); G[i] = 1.5; KD[i] = KIND.rock; WET[i] = 0; }
  // the sandy path: ramps change the height, flat stretches only change the ground
  for (const L of PATHS) each((x, z, cx, cz, i) => { if (!WET[i] && G[i] < RIM && lineDist(cx, cz, L) < 1.6) KD[i] = KIND.sand; });
  for (const [a, b, h0, h1v] of RAMPS) each((x, z, cx, cz, i) => { const [t, d] = segT(cx, cz, a, b); if (d < 1.6) { G[i] = h0 + (h1v - h0) * t; KD[i] = KIND.sand; WET[i] = 0; } });

  /* ---------------- where Pip can stand ---------------- */
  WALK.set(G);
  const BLOCK = 99;
  each((x, z, cx, cz, i) => {
    if (cx > ARCH.x0 && cx < ARCH.x1 && cz > ARCH.z0 && cz < ARCH.z1) WALK[i] = ARCH.top;          // the top of the arch is part of the rim path
    if (cx > BRIDGE.x0 && cx < BRIDGE.x1 && cz > BRIDGE.z0 && cz < BRIDGE.z1) {                  // the bridge humps up over the river
      WALK[i] = cx < 55.5 ? 1 + (cx - 51) * .45 : cx < 61 ? 3 : 3 - (cx - 61) * .33;
    }
    if (cx > MILL.x0 && cx < MILL.x1 && cz > MILL.z0 && cz < MILL.z1) WALK[i] = BLOCK;
    if (Math.abs(cx - WHEEL.x) < WHEEL.r && cz > MILL.z1 && cz < MILL.z1 + 2) WALK[i] = BLOCK;
  });
  const isDeck = (cx, cz) => (cx > ARCH.x0 && cx < ARCH.x1 && cz > ARCH.z0 && cz < ARCH.z1) || (cx > BRIDGE.x0 && cx < BRIDGE.x1 && cz > BRIDGE.z0 && cz < BRIDGE.z1);
  const lift = { y: LIFT.low, state: 'down', t: 0 };
  const onLiftCell = (x, z) => x >= LIFT.x0 && x < LIFT.x1 && z >= LIFT.z0 && z < LIFT.z1;
  function surfCell(x, z) {
    x = clamp(Math.floor(x), 0, W - 1); z = clamp(Math.floor(z), 0, D - 1);
    return onLiftCell(x, z) ? lift.y : WALK[I(x, z)];
  }
  const isWater = (x, z) => x >= 0 && z >= 0 && x < W && z < D && WET[I(x, z)] === 1 && !isDeck(x + .5, z + .5) && !onLiftCell(x, z);

  /* ---------------- the material: flat facets, pixel grain, and the see-through tube to Pip ---------------- */
  function landMat({ transparent = false, opacity = 1, cut = true, grain = 2, amt = .14 } = {}) {
    const m = new THREE.MeshLambertMaterial({ vertexColors: true, flatShading: true, transparent, opacity, side: transparent ? THREE.DoubleSide : THREE.FrontSide });
    m.onBeforeCompile = sh => {
      Object.assign(sh.uniforms, ROOM.CUT, { uGrain: { value: grain }, uAmt: { value: amt } });
      sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vWP;')
        .replace('#include <begin_vertex>', '#include <begin_vertex>\nvWP = (modelMatrix * vec4(transformed, 1.0)).xyz;');
      sh.fragmentShader = sh.fragmentShader.replace('#include <common>', `#include <common>
varying vec3 vWP; uniform vec3 uCamP, uPipP, uFoeP; uniform float uFoeOn, uCutR, uGrain, uAmt;
float h3(vec3 p){ return fract(sin(dot(p, vec3(12.9898,78.233,37.719))) * 43758.5453); }
float bay(vec2 p){ ivec2 q = ivec2(mod(p, 4.0)); int i = q.x + q.y * 4;
  float m[16] = float[16](0.,8.,2.,10.,12.,4.,14.,6.,3.,11.,1.,9.,15.,7.,13.,5.); return (m[i] + .5) / 16.; }
float tube(vec3 p, vec3 a, vec3 b){ vec3 ab = b - a; float t = clamp(dot(p - a, ab) / dot(ab, ab), 0., 1.); if (t > .97) return 0.; return smoothstep(uCutR, uCutR - .6, length(p - a - ab * t)); }`)
        .replace('#include <color_fragment>', `#include <color_fragment>
{ float n = h3(floor(vWP * uGrain + .001)); diffuseColor.rgb *= 1. + uAmt * (n - .5); }
${cut ? '{ float f = tube(vWP, uCamP, uPipP); if (uFoeOn > .5) f = max(f, tube(vWP, uCamP, uFoeP)); if (f > 0. && bay(gl_FragCoord.xy) > 1. - .72 * f) discard; }' : ''}`);
    };
    m.customProgramCacheKey = () => 'cove' + (cut ? 'c' : '') + (transparent ? 't' : '') + grain;
    return m;
  }
  /* geometry helpers: flat colour triangles into plain arrays */
  const col = new THREE.Color();
  function quadTo(P, C, a, b, c, d, hex, k = 1) {
    col.set(hex).multiplyScalar(k);
    for (const v of [a, b, c, a, c, d]) { P.push(v[0], v[1], v[2]); C.push(col.r, col.g, col.b); }
  }
  function boxTo(P, C, x0, y0, z0, x1, y1, z1, hex, faces = 'all') {
    const top = [[x0, y1, z0], [x0, y1, z1], [x1, y1, z1], [x1, y1, z0]];
    quadTo(P, C, ...top, hex, 1.04);
    if (faces === 'all') quadTo(P, C, [x0, y0, z1], [x0, y0, z0], [x1, y0, z0], [x1, y0, z1], hex, .8);
    quadTo(P, C, [x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1], hex, .96);   // south
    quadTo(P, C, [x1, y0, z0], [x0, y0, z0], [x0, y1, z0], [x1, y1, z0], hex, .9);    // north
    quadTo(P, C, [x1, y0, z1], [x1, y0, z0], [x1, y1, z0], [x1, y1, z1], hex, .92);   // east
    quadTo(P, C, [x0, y0, z0], [x0, y0, z1], [x0, y1, z1], [x0, y1, z0], hex, .88);   // west
  }
  function geo(P, C) { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(C, 3)); g.computeVertexNormals(); g.computeBoundingSphere(); return g; }

  /* the land: tops merged into runs along each row, sides cut into 1 m (terraces) or 2 m (canyon) courses of blocks */
  const BED = 1.6, bedOf = i => WET[i] ? G[i] - BED : G[i];   // water has a bed under it, so nothing shows through
  function landGeo() {
    const P = [], C = [], wP = [], wC = [];
    for (let z = 0; z < D; z++) for (let x = 0; x < W;) {
      const i = I(x, z), h = G[i], k = KD[i], wet = WET[i];
      let x1 = x + 1; while (x1 < W && G[I(x1, z)] === h && KD[I(x1, z)] === k && WET[I(x1, z)] === wet && x1 - x < 8) x1++;
      if (wet) { quadTo(wP, wC, [x, h, z], [x, h, z + 1], [x1, h, z + 1], [x1, h, z], h1(x, z) > .8 ? WATER_HI : WATER, .97 + h1(z, x) * .06);
        quadTo(P, C, [x, h - BED, z], [x, h - BED, z + 1], [x1, h - BED, z + 1], [x1, h - BED, z], 0x2c7f7c, .9 + h1(x, z) * .1); }
      else quadTo(P, C, [x, h, z], [x, h, z + 1], [x1, h, z + 1], [x1, h, z], TOP[k], .94 + h1(x, z) * .12);
      x = x1;
    }
    const N = [[1, 0], [-1, 0], [0, 1], [0, -1]];
    for (let z = 0; z < D; z++) for (let x = 0; x < W; x++) {
      const i = I(x, z), h = bedOf(i), k = WET[i] ? KIND.rock : KD[i], course = k === KIND.rock ? 2 : 1;
      for (let d = 0; d < 4; d++) {
        const nx = x + N[d][0], nz = z + N[d][1], out = nx < 0 || nz < 0 || nx >= W || nz >= D;
        const n = out ? Math.min(h, 0) - 2 : bedOf(I(nx, nz));
        if (n >= h - 1e-3) continue;
        // the face, from the neighbour's height up to this one's, in courses
        const [ax, az, bx, bz] = d === 0 ? [x + 1, z + 1, x + 1, z] : d === 1 ? [x, z, x, z + 1] : d === 2 ? [x, z + 1, x + 1, z + 1] : [x + 1, z, x, z];
        for (let y = n; y < h - 1e-3;) {
          const yb = Math.min(h, (Math.floor(y / course + 1e-4) + 1) * course), band = Math.floor(y / course + 1e-4);
          const tint = ((x + z + band) & 1 ? .93 : 1.02) * (.97 + h1(x * 3 + d, band) * .06);
          quadTo(P, C, [ax, y, az], [bx, y, bz], [bx, yb, bz], [ax, yb, az], SIDE[k], tint);
          y = yb;
        }
      }
    }
    return { land: geo(P, C), water: geo(wP, wC) };
  }

  /* the land around the room: it carries on from the edge, then climbs into jungle ridges */
  function skirtGeo() {
    const S = 4, x0 = -96, x1 = W + 96, z0 = -96, z1 = D + 96, nx = (x1 - x0) / S, nz = (z1 - z0) / S;
    const g = new THREE.PlaneGeometry(x1 - x0, z1 - z0, nx, nz); g.rotateX(-Math.PI / 2); g.translate((x0 + x1) / 2, 0, (z0 + z1) / 2);
    const pa = g.attributes.position, cl = [];
    for (let j = 0; j < pa.count; j++) {
      const x = pa.getX(j), z = pa.getZ(j), ex = clamp(x, 0, W), ez = clamp(z, 0, D), out = Math.hypot(x - ex, z - ez);
      const edge = G[I(clamp(Math.floor(ex - (x > W / 2 ? .5 : -.5)), 0, W - 1), clamp(Math.floor(ez - (z > D / 2 ? .5 : -.5)), 0, D - 1))];
      const y = out < .5 ? (x <= 0 || x >= W || z <= 0 || z >= D ? edge : -12) : edge + Math.max(0, out - 3) * (z > D ? .12 : .32) + h1(Math.round(x / 8), Math.round(z / 8)) * 3;
      pa.setY(j, y);
      col.set(0x4f8a3e).multiplyScalar(.85 + h1(x, z) * .25); cl.push(col.r, col.g, col.b);
    }
    g.setAttribute('color', new THREE.Float32BufferAttribute(cl, 3)); g.computeVertexNormals();
    return g.toNonIndexed();
  }

  /* the grey boxes: arch deck, falls, bridge, mill, wheel, flume and sluice, lift, conch posts, survey pins */
  function piecesGeo() {
    const P = [], C = [];
    const ROCK = TOP[KIND.rock], STONE = 0xa9a295, WOOD = 0x8a5a2e, PLASTER = 0xeee2c6, ROOF = 0xc2603a;
    // the Great Arch: the deck, then stepped corners so the opening reads round
    boxTo(P, C, ARCH.x0, ARCH.soffit, ARCH.z0, ARCH.x1, ARCH.top, ARCH.z1, ROCK);
    for (const [w, y0] of [[3, 19], [1.6, 14], [.8, 9]]) { boxTo(P, C, ARCH.x0, y0, ARCH.z0, ARCH.x0 + w, ARCH.soffit, ARCH.z1, ROCK); boxTo(P, C, ARCH.x1 - w, y0, ARCH.z0, ARCH.x1, ARCH.soffit, ARCH.z1, ROCK); }
    // the bridge: piers on each bank, a slab, low parapets
    boxTo(P, C, 51, -1, 62, 54, 2.4, 66, STONE); boxTo(P, C, 61, -1, 62, 64, 2.4, 66, STONE);
    boxTo(P, C, 53.5, 1.6, 62, 61.5, 2.2, 66, STONE); boxTo(P, C, 54, 2.2, 62, 61, 3, 66, STONE);
    for (const z of [61.7, 66]) boxTo(P, C, 52, 2.4, z, 63, 3.6, z + .3, STONE);
    // the mill: plaster walls, a gable roof, a chimney, a door
    boxTo(P, C, MILL.x0, 2, MILL.z0, MILL.x1, MILL.eave, MILL.z1, PLASTER);
    const rz = (MILL.z0 + MILL.z1) / 2, e = .7;
    quadTo(P, C, [MILL.x0 - e, MILL.eave - .4, MILL.z1 + e], [MILL.x1 + e, MILL.eave - .4, MILL.z1 + e], [MILL.x1 + e, MILL.ridge, rz], [MILL.x0 - e, MILL.ridge, rz], ROOF, 1);
    quadTo(P, C, [MILL.x1 + e, MILL.eave - .4, MILL.z0 - e], [MILL.x0 - e, MILL.eave - .4, MILL.z0 - e], [MILL.x0 - e, MILL.ridge, rz], [MILL.x1 + e, MILL.ridge, rz], ROOF, .82);
    // gable ends (triangles drawn as quads with two shared corners)
    quadTo(P, C, [MILL.x1, MILL.eave, MILL.z1], [MILL.x1, MILL.eave, MILL.z0], [MILL.x1, MILL.ridge - .3, rz], [MILL.x1, MILL.ridge - .3, rz], PLASTER, .92);
    quadTo(P, C, [MILL.x0, MILL.eave, MILL.z0], [MILL.x0, MILL.eave, MILL.z1], [MILL.x0, MILL.ridge - .3, rz], [MILL.x0, MILL.ridge - .3, rz], PLASTER, .88);
    boxTo(P, C, 71, 10, 30, 72.6, 15.5, 31.6, STONE);
    boxTo(P, C, 66.5, 2, MILL.z1, 68.3, 5.2, MILL.z1 + .15, WOOD);
    // the sluice gate in the north wall and the wooden flume on posts, down to the top of the wheel
    boxTo(P, C, 58.5, 8.5, 12, 61.5, 12.5, 13.2, WOOD);
    const fa = [60, 10.6, 13], fb = [WHEEL.x, 9.1, MILL.z1 + 1.2], n = 9;
    for (let j = 0; j < n; j++) {
      const t0 = j / n, t1 = (j + 1) / n, p0 = fa.map((v, q) => v + (fb[q] - v) * t0), p1 = fa.map((v, q) => v + (fb[q] - v) * t1);
      const dx = p1[0] - p0[0], dz = p1[2] - p0[2], L = Math.hypot(dx, dz), sx = -dz / L * .7, sz = dx / L * .7;
      quadTo(P, C, [p0[0] - sx, p0[1], p0[2] - sz], [p0[0] + sx, p0[1], p0[2] + sz], [p1[0] + sx, p1[1], p1[2] + sz], [p1[0] - sx, p1[1], p1[2] - sz], WOOD, 1.05);
      quadTo(P, C, [p0[0] + sx, p0[1] - .5, p0[2] + sz], [p0[0] - sx, p0[1] - .5, p0[2] - sz], [p1[0] - sx, p1[1] - .5, p1[2] - sz], [p1[0] + sx, p1[1] - .5, p1[2] + sz], WOOD, .7);
      if (j % 2 === 1) { const gx = Math.floor(p1[0]), gz = Math.floor(p1[2]); boxTo(P, C, p1[0] - .2, G[I(clamp(gx, 0, W - 1), clamp(gz, 0, D - 1))] - .5, p1[2] - .2, p1[0] + .2, p1[1] - .5, p1[2] + .2, WOOD); }
    }
    // the lift tower against the east wall
    for (const x of [LIFT.x0 - .3, LIFT.x1 + .05]) boxTo(P, C, x, LIFT.low, LIFT.z0 - .3, x + .3, LIFT.high + 3, LIFT.z0, WOOD);
    boxTo(P, C, LIFT.x0 - .3, LIFT.high + 2.6, LIFT.z0 - .3, LIFT.x1 + .35, LIFT.high + 3.2, LIFT.z0, WOOD);
    // conch posts: a tall post, an arm, a pink shell hanging
    for (const [x, z] of CONCHS) {
      const y = WALK[I(Math.floor(x), Math.floor(z))];
      boxTo(P, C, x - .2, y, z - .2, x + .2, y + 4.2, z + .2, WOOD); boxTo(P, C, x - .2, y + 3.8, z - .2, x + 1.5, y + 4.2, z + .2, WOOD);
      boxTo(P, C, x + 1.0, y + 2.4, z - .3, x + 1.6, y + 3.3, z + .3, 0xf2a4a4);
    }
    // survey pins: a brass spike on a stone foot
    for (const [x, z, on] of PINS) {
      const y = on === 'roof' ? MILL.ridge : WALK[I(Math.floor(x), Math.floor(z))];
      boxTo(P, C, x - .45, y, z - .45, x + .45, y + .25, z + .45, STONE); boxTo(P, C, x - .12, y + .25, z - .12, x + .12, y + 1.6, z + .12, 0xe0aa3a);
    }
    // the shell-mark rock by the pool
    boxTo(P, C, 32.5, 1, 23.5, 34.5, 2.6, 25, STONE);
    return geo(P, C);
  }
  function wheelMesh(mat) {
    const b = new MODELS.B(41), WOOD = 0x8a5a2e, WOODD = 0x6a3f1e;
    b.add(new THREE.TorusGeometry(WHEEL.r - .25, .25, 4, 16), WOOD, {});
    b.add(new THREE.CylinderGeometry(.45, .45, 1.4, 8), WOODD, { rot: [Math.PI / 2, 0, 0] });
    for (let j = 0; j < 8; j++) { const a = j / 8 * Math.PI * 2; b.add(new THREE.BoxGeometry(.25, WHEEL.r * 2 - .4, .25), WOODD, { rot: [0, 0, a] }); b.add(new THREE.BoxGeometry(.9, .2, 1.2), WOOD, { pos: [Math.cos(a) * WHEEL.r, Math.sin(a) * WHEEL.r, 0], rot: [0, 0, a] }); }
    const m = b.mesh(mat); m.position.set(WHEEL.x, 2 + WHEEL.r + .1, WHEEL.z + .6); return m;
  }

  /* ---------------- build: returns what ROOM.build returns, so play.js plays it unchanged ---------------- */
  const TYPE = { name: 'Conch Cove', fog: 0xa6d2d0, sky: 0x8fd0f0, tint: 0xffffff, base: 'g' };
  let built = null;
  function build(room, ART) {
    const g = new THREE.Group(), lg = landGeo();
    const land = new THREE.Mesh(lg.land, landMat()), water = new THREE.Mesh(lg.water, landMat({ transparent: true, opacity: .86, cut: false, amt: .06 }));
    const skirt = new THREE.Mesh(skirtGeo(), landMat({ cut: false, grain: .5, amt: .2 }));
    const pieces = new THREE.Mesh(piecesGeo(), landMat({ grain: 3 }));
    // the waterfall: a pale sheet from the lip to the pool, and a ring of foam where it lands
    const fP = [], fC = [];
    quadTo(fP, fC, [FALLS.x0 + .3, 0, ARCH.z0 + .15], [FALLS.x1 - .3, 0, ARCH.z0 + .15], [FALLS.x1 - .3, FALLS.lip, ARCH.z0 + .15], [FALLS.x0 + .3, FALLS.lip, ARCH.z0 + .15], 0xd8f6f4, 1);
    for (let j = 0; j < 10; j++) { const a0 = j / 10 * Math.PI, a1 = (j + 1) / 10 * Math.PI, cx = (FALLS.x0 + FALLS.x1) / 2, R = 5, r = 3.2, y = .06, cz = ARCH.z0 + .2;
      quadTo(fP, fC, [cx + Math.cos(a0) * r, y, cz + Math.sin(a0) * r], [cx + Math.cos(a0) * R, y, cz + Math.sin(a0) * R], [cx + Math.cos(a1) * R, y, cz + Math.sin(a1) * R], [cx + Math.cos(a1) * r, y, cz + Math.sin(a1) * r], 0xf4ffff, 1); }
    const falls = new THREE.Mesh(geo(fP, fC), landMat({ transparent: true, opacity: .8, cut: false, amt: .3, grain: 3 }));
    const lP = [], lC = []; boxTo(lP, lC, LIFT.x0, -.5, LIFT.z0, LIFT.x1, 0, LIFT.z1, 0xa06a36);
    const liftM = new THREE.Mesh(geo(lP, lC), landMat({ grain: 3 })); liftM.position.y = lift.y;
    const wheel = wheelMesh(MODELS.makeMat({ grain: 9 }));
    g.add(land, water, skirt, pieces, falls, liftM, wheel);
    const pip = MODELS.makePip(); const st = room.start || START;
    pip.position.set(st.x, surfCell(st.x, st.z), st.z); pip.rotation.y = (180 - st.face) * Math.PI / 180; g.add(pip);
    built = { liftM, wheel, land, water };
    return { group: g, grounds: [land, water, pieces, liftM], occluders: [], solids: [], foes: [], pip, items: [], chests: [], traps: [], cracks: [], exits: [{ side: 'w', at: 103, w: 6 }],
      bounces: [], signs: [], spinners: [], flames: [], water: new THREE.Texture(), surfAt: surfCell, isWater, levelAt: () => 0, id: 'conch-cove', name: 'Conch Cove',
      walls: Array.from({ length: D }, () => Array(W).fill('.')), size: [W, D], type: TYPE, start: st, tris: ROOM.countTris(g) };
  }
  /* the lift: step on at the bottom and it climbs the canyon wall; step off at the top and it comes back down */
  function update(dt, Wd) {
    if (!Wd || !built) return;
    const p = Wd.pip.position, on = onLiftCell(Math.floor(p.x), Math.floor(p.z)) && Math.abs(Wd.py - lift.y) < .8;
    lift.t += dt;
    if (lift.state === 'down') { if (on) { if (lift.t > .5) lift.state = 'up'; } else lift.t = 0; }
    else if (lift.state === 'up') { lift.y = Math.min(LIFT.high, lift.y + LIFT.speed * dt); if (lift.y >= LIFT.high) { lift.state = 'top'; lift.t = 0; } }
    else if (lift.state === 'top') { if (on) lift.t = 0; else if (lift.t > 3) lift.state = 'lower'; }
    else if (lift.state === 'lower') { lift.y = Math.max(LIFT.low, lift.y - LIFT.speed * dt); if (lift.y <= LIFT.low) { lift.state = 'down'; lift.t = 0; } }
    built.liftM.position.y = lift.y;
  }
  const room = () => ({ cove: true, format: 'pip-room', version: 1, id: 'conch-cove', name: 'Conch Cove', type: 'clover_meadow', size: [W, D], start: { ...START } });
  // plug into the shared loader: a room marked `cove` is built here, every other room as before
  const plain = ROOM.build; ROOM.build = (r, ART) => r.cove ? build(r, ART) : plain(r, ART);
  return { W, D, G, WALK, WET, KD, KIND, ROUTE, CONCHS, PINS, ARCH, MILL, LIFT, BRIDGE, lift, room, update, surfCell, isWater, get built() { return built; } };
})();
