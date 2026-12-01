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
  const W = 96, D = 128, RIM = 40;
  const KIND = { rock: 0, grass: 1, sand: 2, bank: 3, yard: 4, beach: 5, ledge: 6 };
  // grey-box colours: plain, but in the picture's families so the shapes read the same way
  const TOP = [0xb7a49a, 0x8fb257, 0xe6cd8c, 0x9ebd62, 0xb4aa98, 0xf0dca4, 0x9aae5a];
  const SIDE = [0xb09184, 0xcfa66a, 0xcfa66a, 0x9c7c54, 0x9a8f80, 0xd8c088, 0xcfa66a];
  const WATER = 0x37bcc4, WATER_HI = 0x8fe6e0, FOAM = 0xe4fbf8;

  const G = new Float32Array(W * D), KD = new Uint8Array(W * D), WET = new Uint8Array(W * D), WALK = new Float32Array(W * D);
  const I = (x, z) => z * W + x;
  const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
  function inPoly(x, z, P) { let c = false; for (let i = 0, j = P.length - 1; i < P.length; j = i++) { const [xi, zi] = P[i], [xj, zj] = P[j]; if ((zi > z) !== (zj > z) && x < (xj - xi) * (z - zi) / (zj - zi) + xi) c = !c; } return c; }
  function segT(x, z, a, b) { const dx = b[0] - a[0], dz = b[1] - a[1], t = clamp(((x - a[0]) * dx + (z - a[1]) * dz) / (dx * dx + dz * dz), 0, 1); return [t, Math.hypot(x - a[0] - dx * t, z - a[1] - dz * t)]; }
  function lineDist(x, z, L) { let best = 1e9; for (let i = 0; i < L.length - 1; i++) best = Math.min(best, segT(x, z, L[i], L[i + 1])[1]); return best; }
  function lineX(z, L) { for (let j = 1; j < L.length; j++) if (z < L[j][1]) { const a = L[j - 1], b = L[j], t = clamp((z - a[1]) / (b[1] - a[1]), 0, 1); return a[0] + (b[0] - a[0]) * t; } return L[L.length - 1][0]; }
  const h1 = (a, b) => { const s = Math.sin(a * 127.1 + b * 311.7) * 43758.5453; return s - Math.floor(s); };

  /* ---------------- the plan, in metres ----------------
     The land climbs AWAY from the camera, the way the concept picture does: the lagoon is lowest, at the
     front; the river climbs north in four short cascades to the waterfall pool; both banks step up beside
     it in terraces whose block faces turn toward you; the canyon walls start low at the front and step up
     in broken ledges to 40 m at the back, round the Great Arch. Lookout Bluff stays high at the front left. */
  const COVE_FLOOR = [[8, 12], [84, 12], [84, 64], [90, 80], [92, 90], [96, 90], [96, 128], [0, 128], [0, 98], [4, 80], [6, 40]];
  // the river, the reach levels between cascades, and the terrace bands beside it
  const RIVER = [[48, 22], [46, 36], [50, 48], [56, 60], [58, 72], [62, 84], [66, 94]];
  const BANDS = [26, 48, 72, 90];                       // cascade lines, north to south (they wobble a little on land)
  const REACH = [14, 10, 6, 2, 0];                      // water level north of the first line, between lines, south of the last
  const riverW = z => 4.2 + clamp((z - 30) / 60, 0, 1) * 1.2;
  const POOL = { x: 48, z: 18, rx: 13, rz: 7 };
  const LAGOON = [[50, 90], [66, 88], [80, 90], [90, 94], [92, 104], [88, 118], [74, 124], [52, 124], [44, 116], [44, 96]];
  const STRAND = [[88, 94], [96, 90], [96, 124], [86, 122], [90, 110]];
  const RACE = [[63, 41], [63, 45], [56, 46], [49, 46]];                 // the mill race back to the river
  const ARCH = { x0: 39, x1: 57, z0: 4, z1: 12, top: RIM, soffit: 34 };  // the Great Arch: a deck of rock over the falls
  const FALLS = { x0: 43, x1: 53, lip: 30 };                              // the notch behind the arch the water pours from
  const BRIDGE = { x0: 46, x1: 66, z0: 58, z1: 62, top: 10 };
  const MILL = { x0: 58, x1: 68, z0: 30, z1: 40, y: 13, eave: 20, ridge: 24 };
  const WHEEL = { x: 63, z: 41.2, r: 3.2, y: 12.2 };
  const LIFT = { x0: 81, x1: 84, z0: 29, z1: 32, low: 13, high: RIM, speed: 2.5 };
  const LANDING = [[84, 25], [96, 25], [96, 37], [84, 37]];              // a sheer stretch of the east wall where the lift arrives
  const BLUFF = { x1: 20, z0: 98, h: 16 };
  // the sandy path: [from, to, height at start, height at end]; a flat stretch has equal heights
  const RAMPS = [
    [[14.5, 105], [14.5, 95], 16, 12],    // down the bluff face
    [[14.5, 95], [24.5, 95], 12, 12],     // a landing
    [[24.5, 95], [24.5, 84], 12, 6],      // down to the lower west terrace
    [[26.5, 78], [26.5, 66], 6, 10],      // up to the bridge terrace
    [[70.5, 54], [70.5, 45], 10, 13],     // up to the mill shelf
    [[34.5, 54], [34.5, 44], 10, 14],     // up to the west bank by the pool (side trip)
    [[26, 37.5], [15, 37.5], 14, 18],     // up onto the side ledge (the sluice crank, Day 8)
    [[37.5, 96], [37.5, 85], 3, 6],       // the west beach up to the lower terrace
    [[74.5, 89], [74.5, 79], 2, 6]        // the east beach up to the lower terrace
  ];
  const PATHS = [[[8, 120], [14.5, 105]], [[37.5, 96], [37.5, 100]], [[24.5, 84], [26.5, 78]], [[26.5, 66], [26.5, 60], [46, 60]], [[66, 60], [70.5, 54]], [[70.5, 45], [78, 36], [82.5, 30.5]]];
  // the way Pip walks from the bluff to the top of the arch (also the walk-time test)
  const ROUTE = [[8, 120], [14.5, 105], [14.5, 95], [24.5, 95], [24.5, 84], [26.5, 78], [26.5, 66], [26.5, 60], [46, 60], [66, 60], [70.5, 54], [70.5, 45],
    [78, 36], [82.5, 30.5], 'lift', [88, 30.5], [91, 10], [91, 4.6], [48, 4.6], [48, 7]];
  const CONCHS = [[17, 112], [67, 56.5], [58, 8]];                       // bluff, bridge, arch
  const PINS = [[4, 110], [63, 35, 'roof'], [48, 8]];                    // bluff, mill roof, top of the arch
  const START = { x: 8, z: 120, face: 0 };

  /* ---------------- shape the grid ---------------- */
  const each = (fn) => { for (let z = 0; z < D; z++) for (let x = 0; x < W; x++) fn(x, z, x + .5, z + .5, I(x, z)); };
  const wob = (v, k) => Math.round(1.4 * Math.sin(v * .21 + k * 1.7) + .8 * Math.sin(v * .53 + k * 2.3));
  const band = (cx, cz) => { let b = 0; for (let k = 0; k < BANDS.length; k++) if (cz > BANDS[k] + wob(cx, k)) b = k + 1; return b; };
  const FLOOR = new Uint8Array(W * D);
  each((x, z, cx, cz, i) => {
    if (!inPoly(cx, cz, COVE_FLOOR)) return;
    FLOOR[i] = 1;
    const b = band(cx, cz), east = cx > lineX(cz, RIVER);
    let h = REACH[b] + (b === 4 ? 3 : 4), k = b === 4 ? KIND.beach : KIND.grass;
    if (east && b === 1) { h = MILL.y; k = KIND.yard; }                            // the mill shelf
    if (east && b === 0) h = 18;
    if (!east && b <= 1 && cx < 22) { h += 4; k = KIND.ledge; }                    // the upper west terraces
    if (east && b === 3 && cz > 84) { h = 2; k = KIND.beach; }                     // the east beach
    if (!east && b === 4 && cx < 27) { h = 6; k = KIND.grass; }                     // under the first stairs: part of the terrace, not a pit
    if (cx < BLUFF.x1 + wob(cz, 5) && cz > BLUFF.z0 + wob(cx, 6)) { h = BLUFF.h; k = KIND.grass; }
    if (cz > 124 && cx > 44) { h = 2; k = KIND.rock; }
    G[i] = h; KD[i] = k;
  });
  // the canyon walls: every square outside the floor rises in ledges with its distance from the floor,
  // starting a few metres above the floor beside it and topping out at the rim, which is lower at the front
  {
    const dist = new Int16Array(W * D).fill(-1), base = new Float32Array(W * D), q = [];
    each((x, z, cx, cz, i) => { if (FLOOR[i]) { dist[i] = 0; base[i] = G[i]; q.push(i); } });
    for (let h = 0; h < q.length; h++) {
      const i = q[h], x = i % W, z = (i - x) / W;
      for (let dz = -1; dz <= 1; dz++) for (let dx = -1; dx <= 1; dx++) { const nx = x + dx, nz = z + dz; if (nx < 0 || nz < 0 || nx >= W || nz >= D) continue; const n = I(nx, nz); if (dist[n] < 0) { dist[n] = dist[i] + 1; base[n] = base[i]; q.push(n); } }
    }
    const rimAt = z => z < 60 ? RIM : Math.max(20, RIM - Math.floor((z - 60) / 8) * 3);
    each((x, z, cx, cz, i) => {
      if (FLOOR[i]) return;
      const d = dist[i], step = Math.ceil(d / 2) * 8 + (h1(Math.floor(cx / 3), Math.floor(cz / 3)) > .6 ? 2 : 0);
      let h = Math.min(rimAt(cz), base[i] + step);
      if ((cz < 2 || cx > 94 || cx < 2) && h >= rimAt(cz)) h += 4 + Math.floor(h1(Math.floor(cx / 4), Math.floor(cz / 4)) * 3) * 2;   // the ridges behind the rim
      if (inPoly(cx, cz, LANDING)) h = RIM;
      if (cz < ARCH.z1 && ((cx > ARCH.x0 - 4 && cx < ARCH.x0) || (cx > ARCH.x1 && cx < ARCH.x1 + 4))) h = RIM;   // the arch's own pillars rise sheer
      G[i] = h; KD[i] = KIND.rock;
    });
  }
  // the strand
  each((x, z, cx, cz, i) => { if (inPoly(cx, cz, STRAND)) { G[i] = 1; KD[i] = KIND.beach; } });
  // water: the pool, the river in its reaches, the mill race, the lagoon; the notch and the hole under the arch
  each((x, z, cx, cz, i) => {
    let lvl = -1;
    if (FLOOR[i] && ((cx - POOL.x) / POOL.rx) ** 2 + ((cz - POOL.z) / POOL.rz) ** 2 < 1) lvl = REACH[0];
    if (FLOOR[i] && cz >= 20 && cz < 96 && lineDist(cx, cz, RIVER) < riverW(cz)) { let b = 0; for (let k = 0; k < BANDS.length; k++) if (cz > BANDS[k]) b = k + 1; lvl = REACH[b]; }
    if (FLOOR[i] && lineDist(cx, cz, RACE) < 1.8) lvl = REACH[1];
    if (inPoly(cx, cz, LAGOON) && !inPoly(cx, cz, STRAND)) lvl = 0;
    if (cx > ARCH.x0 && cx < ARCH.x1 && cz > ARCH.z0 && cz < ARCH.z1) lvl = REACH[0];   // the pool reaches in under the arch
    if (cx > FALLS.x0 && cx < FALLS.x1 && cz < ARCH.z0) { G[i] = FALLS.lip; KD[i] = KIND.rock; WET[i] = 1; return; }
    if (lvl >= 0) { G[i] = lvl; WET[i] = 1; }
  });
  // stepping blocks across the lagoon toward Hermit's Strand: the last one stops a jump short
  const STEPS = [[76, 94], [80, 99], [83, 104], [86, 110]];
  for (const [sx, sz] of STEPS) for (let z = sz - 1; z < sz + 1; z++) for (let x = sx - 1; x < sx + 1; x++) { const i = I(x, z); G[i] = 1.5; KD[i] = KIND.rock; WET[i] = 0; }
  // the sandy path: ramps change the height, flat stretches only change the ground
  for (const L of PATHS) each((x, z, cx, cz, i) => { if (!WET[i] && FLOOR[i] && lineDist(cx, cz, L) < 1.6) KD[i] = KIND.sand; });
  for (const [a, b, h0, h1v] of RAMPS) each((x, z, cx, cz, i) => { const [t, d] = segT(cx, cz, a, b); if (d < 1.6) { G[i] = h0 + (h1v - h0) * t; KD[i] = KIND.sand; WET[i] = 0; } });

  /* ---------------- where Pip can stand ---------------- */
  WALK.set(G);
  const BLOCK = 99;
  const inArch = (cx, cz) => cx > ARCH.x0 && cx < ARCH.x1 && cz > ARCH.z0 && cz < ARCH.z1;
  const inBridge = (cx, cz) => cx > BRIDGE.x0 && cx < BRIDGE.x1 && cz > BRIDGE.z0 && cz < BRIDGE.z1;
  each((x, z, cx, cz, i) => {
    if (inArch(cx, cz)) WALK[i] = ARCH.top;                       // the top of the arch is part of the rim path
    if (inBridge(cx, cz)) WALK[i] = BRIDGE.top;
    if (cx > MILL.x0 && cx < MILL.x1 && cz > MILL.z0 && cz < MILL.z1) WALK[i] = BLOCK;
    if (Math.abs(cx - WHEEL.x) < WHEEL.r && cz > MILL.z1 && cz < MILL.z1 + 2) WALK[i] = BLOCK;
  });
  const isDeck = (cx, cz) => inArch(cx, cz) || inBridge(cx, cz);
  const lift = { y: LIFT.low, state: 'down', t: 0 };
  const onLiftCell = (x, z) => x >= LIFT.x0 && x < LIFT.x1 && z >= LIFT.z0 && z < LIFT.z1;
  function surfCell(x, z) {
    x = clamp(Math.floor(x), 0, W - 1); z = clamp(Math.floor(z), 0, D - 1);
    return onLiftCell(x, z) ? lift.y : WALK[I(x, z)];
  }
  const isWater = (x, z) => x >= 0 && z >= 0 && x < W && z < D && WET[I(x, z)] === 1 && !isDeck(x + .5, z + .5) && !onLiftCell(x, z);

  /* ---------------- no dead ends ----------------
     Work out, square by square, whether Pip standing there could ever walk (or jump, or ride the lift) back
     to the start. Going down any drop is fine; going up he can manage what one jump gets him up (PLAY.CLIMB). A square that can't get
     back is a trap: the game pops Pip back to his last safe spot if he lands on one (shared/play.js). */
  const CLIMB = PLAY.CLIMB.one - .1;   // what one jump gets him up, with a little to spare
  const onStep = i => { const x = i % W, z = (i - x) / W; return STEPS.some(([sx, sz]) => x >= sx - 1 && x < sx + 1 && z >= sz - 1 && z < sz + 1); };
  const BACK = new Uint8Array(W * D), TRAP = new Uint8Array(W * D);
  const standable = i => WALK[i] < BLOCK && (!WET[i] || isDeck((i % W) + .5, Math.floor(i / W) + .5));
  function findTraps() {
    BACK.fill(0); TRAP.fill(0);
    const liftCells = [], landing = [];
    each((x, z, cx, cz, i) => { if (onLiftCell(x, z)) liftCells.push(i); if (x === LIFT.x1 && z >= LIFT.z0 && z < LIFT.z1) landing.push(i); });
    // search backwards from the start: square a joins if Pip could step from a onto a square already known to get back
    const s0 = I(Math.floor(START.x), Math.floor(START.z)), q = [s0]; BACK[s0] = 1;
    const N4 = [[1, 0], [-1, 0], [0, 1], [0, -1]];
    const join = (a, b) => { if (!BACK[a] && standable(a) && WALK[b] <= WALK[a] + CLIMB + 1e-3) { BACK[a] = 1; q.push(a); } };
    for (let h = 0; h < q.length; h++) {
      const b = q[h], x = b % W, z = (b - x) / W;
      for (const [dx, dz] of N4) { const nx = x + dx, nz = z + dz; if (nx >= 0 && nz >= 0 && nx < W && nz < D) join(I(nx, nz), b); }
      // the lift joins the shelf and the landing on the rim, both ways
      if (liftCells.includes(b)) for (const a of landing) if (!BACK[a]) { BACK[a] = 1; q.push(a); }
      if (landing.includes(b)) for (const a of liftCells) if (!BACK[a]) { BACK[a] = 1; q.push(a); }
    }
    for (let i = 0; i < W * D; i++) if (standable(i) && !BACK[i] && !onStep(i)) TRAP[i] = 1;   // the stepping blocks are a jumping puzzle, not a trap
  }
  findTraps();
  const trapAt = (x, z) => { x = Math.floor(x); z = Math.floor(z); return x >= 0 && z >= 0 && x < W && z < D && TRAP[I(x, z)] === 1; };
  // the traps grouped into patches, biggest first (for fixing the land, and for the proof picture)
  function trapPatches() {
    const seen = new Uint8Array(W * D), out = [];
    for (let i = 0; i < W * D; i++) if (TRAP[i] && !seen[i]) {
      const q = [i]; seen[i] = 1; let n = 0, sx = 0, sz = 0, lo = 1e9, hi = -1e9;
      for (let h = 0; h < q.length; h++) { const c = q[h], x = c % W, z = (c - x) / W; n++; sx += x; sz += z; lo = Math.min(lo, WALK[c]); hi = Math.max(hi, WALK[c]);
        for (const [dx, dz] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { const nx = x + dx, nz = z + dz; if (nx < 0 || nz < 0 || nx >= W || nz >= D) continue; const k = I(nx, nz); if (TRAP[k] && !seen[k]) { seen[k] = 1; q.push(k); } } }
      out.push({ squares: n, x: Math.round(sx / n), z: Math.round(sz / n), low: +lo.toFixed(1), high: +hi.toFixed(1) });
    }
    return out.sort((a, b) => b.squares - a.squares);
  }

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
        if (WET[i] && !out && WET[I(nx, nz)] && G[I(nx, nz)] < G[i] - .5) quadTo(wP, wC, [ax, G[I(nx, nz)], az], [bx, G[I(nx, nz)], bz], [bx, G[i], bz], [ax, G[i], az], FOAM, .95 + h1(x, z) * .1);   // a cascade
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
    for (const [w, y0] of [[3.2, 29], [1.8, 24], [.9, 19]]) { boxTo(P, C, ARCH.x0, y0, ARCH.z0, ARCH.x0 + w, ARCH.soffit, ARCH.z1, ROCK); boxTo(P, C, ARCH.x1 - w, y0, ARCH.z0, ARCH.x1, ARCH.soffit, ARCH.z1, ROCK); }
    // the bridge: piers on each bank, a slab, low parapets
    const bt = BRIDGE.top, bz0 = BRIDGE.z0, bz1 = BRIDGE.z1;
    boxTo(P, C, BRIDGE.x0, 3, bz0, BRIDGE.x0 + 3.5, bt - .6, bz1, STONE); boxTo(P, C, BRIDGE.x1 - 3.5, 3, bz0, BRIDGE.x1, bt - .6, bz1, STONE);
    boxTo(P, C, BRIDGE.x0 + 3, bt - 1.6, bz0, BRIDGE.x1 - 3, bt - .6, bz1, STONE); boxTo(P, C, BRIDGE.x0, bt - .6, bz0, BRIDGE.x1, bt, bz1, STONE);
    for (const z of [bz0 - .3, bz1]) boxTo(P, C, BRIDGE.x0 + .5, bt, z, BRIDGE.x1 - .5, bt + 1.1, z + .3, STONE);
    // the mill: plaster walls, a gable roof, a chimney, a door
    boxTo(P, C, MILL.x0, MILL.y, MILL.z0, MILL.x1, MILL.eave, MILL.z1, PLASTER);
    const rz = (MILL.z0 + MILL.z1) / 2, e = .7;
    quadTo(P, C, [MILL.x0 - e, MILL.eave - .4, MILL.z1 + e], [MILL.x1 + e, MILL.eave - .4, MILL.z1 + e], [MILL.x1 + e, MILL.ridge, rz], [MILL.x0 - e, MILL.ridge, rz], ROOF, 1);
    quadTo(P, C, [MILL.x1 + e, MILL.eave - .4, MILL.z0 - e], [MILL.x0 - e, MILL.eave - .4, MILL.z0 - e], [MILL.x0 - e, MILL.ridge, rz], [MILL.x1 + e, MILL.ridge, rz], ROOF, .82);
    // gable ends (triangles drawn as quads with two shared corners)
    quadTo(P, C, [MILL.x1, MILL.eave, MILL.z1], [MILL.x1, MILL.eave, MILL.z0], [MILL.x1, MILL.ridge - .3, rz], [MILL.x1, MILL.ridge - .3, rz], PLASTER, .92);
    quadTo(P, C, [MILL.x0, MILL.eave, MILL.z0], [MILL.x0, MILL.eave, MILL.z1], [MILL.x0, MILL.ridge - .3, rz], [MILL.x0, MILL.ridge - .3, rz], PLASTER, .88);
    boxTo(P, C, MILL.x1 - 3, MILL.eave + 1, MILL.z0 + 2, MILL.x1 - 1.4, MILL.ridge + 2.5, MILL.z0 + 3.6, STONE);
    boxTo(P, C, MILL.x0 + 1.5, MILL.y, MILL.z1, MILL.x0 + 3.3, MILL.y + 3.2, MILL.z1 + .15, WOOD);
    // the sluice gate high in the north wall and the wooden flume on posts, round the mill to the top of the wheel
    boxTo(P, C, 58.5, 24.5, 12, 61.5, 28.5, 13.2, WOOD);
    const FL = [[60, 26.6, 13], [71.5, 21, 28], [71.5, 18.6, 42.6], [WHEEL.x + .5, WHEEL.y + WHEEL.r + 1, 42.6]];
    for (let s = 0; s < FL.length - 1; s++) {
      const fa = FL[s], fb = FL[s + 1], n = Math.max(2, Math.round(Math.hypot(fb[0] - fa[0], fb[2] - fa[2]) / 3));
      for (let j = 0; j < n; j++) {
        const t0 = j / n, t1 = (j + 1) / n, p0 = fa.map((v, q) => v + (fb[q] - v) * t0), p1 = fa.map((v, q) => v + (fb[q] - v) * t1);
        const dx = p1[0] - p0[0], dz = p1[2] - p0[2], L = Math.hypot(dx, dz), sx = -dz / L * .7, sz = dx / L * .7;
        quadTo(P, C, [p0[0] - sx, p0[1], p0[2] - sz], [p0[0] + sx, p0[1], p0[2] + sz], [p1[0] + sx, p1[1], p1[2] + sz], [p1[0] - sx, p1[1], p1[2] - sz], WOOD, 1.05);
        quadTo(P, C, [p0[0] + sx, p0[1] - .5, p0[2] + sz], [p0[0] - sx, p0[1] - .5, p0[2] - sz], [p1[0] - sx, p1[1] - .5, p1[2] - sz], [p1[0] + sx, p1[1] - .5, p1[2] + sz], WOOD, .7);
        if (j % 2 === 1) { const gx = Math.floor(p1[0]), gz = Math.floor(p1[2]); boxTo(P, C, p1[0] - .2, G[I(clamp(gx, 0, W - 1), clamp(gz, 0, D - 1))] - .5, p1[2] - .2, p1[0] + .2, p1[1] - .5, p1[2] + .2, WOOD); }
      }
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
    boxTo(P, C, 33, G[I(33, 24)], 23.5, 35, G[I(33, 24)] + 1.6, 25, STONE);
    return geo(P, C);
  }
  function wheelMesh(mat) {
    const b = new MODELS.B(41), WOOD = 0x8a5a2e, WOODD = 0x6a3f1e;
    b.add(new THREE.TorusGeometry(WHEEL.r - .25, .25, 4, 16), WOOD, {});
    b.add(new THREE.CylinderGeometry(.45, .45, 1.4, 8), WOODD, { rot: [Math.PI / 2, 0, 0] });
    for (let j = 0; j < 8; j++) { const a = j / 8 * Math.PI * 2; b.add(new THREE.BoxGeometry(.25, WHEEL.r * 2 - .4, .25), WOODD, { rot: [0, 0, a] }); b.add(new THREE.BoxGeometry(.9, .2, 1.2), WOOD, { pos: [Math.cos(a) * WHEEL.r, Math.sin(a) * WHEEL.r, 0], rot: [0, 0, a] }); }
    const m = b.mesh(mat); m.position.set(WHEEL.x, WHEEL.y, WHEEL.z + .6); return m;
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
    quadTo(fP, fC, [FALLS.x0 + .3, REACH[0], ARCH.z0 + .15], [FALLS.x1 - .3, REACH[0], ARCH.z0 + .15], [FALLS.x1 - .3, FALLS.lip, ARCH.z0 + .15], [FALLS.x0 + .3, FALLS.lip, ARCH.z0 + .15], 0xd8f6f4, 1);
    for (let j = 0; j < 10; j++) { const a0 = j / 10 * Math.PI, a1 = (j + 1) / 10 * Math.PI, cx = (FALLS.x0 + FALLS.x1) / 2, R = 5.5, r = 3.4, y = REACH[0] + .06, cz = ARCH.z0 + .2;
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
      bounces: [], signs: [], spinners: [], flames: [], water: new THREE.Texture(), surfAt: surfCell, isWater, trapAt, levelAt: () => 0, id: 'conch-cove', name: 'Conch Cove',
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
  return { W, D, G, WALK, WET, KD, KIND, TRAP, BACK, trapAt, trapPatches, ROUTE, CONCHS, PINS, ARCH, MILL, LIFT, BRIDGE, lift, room, update, surfCell, isWater, get built() { return built; } };
})();
