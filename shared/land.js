/* ======================= shared/land.js =======================
   Sculpted land for hand-made levels: the land system Conch Cove (Level 0) was built with, made shared so
   every level (and later the grid builder) uses the same thing.

   A level's land is a grid of 1 m squares. Each square has:
     G     the height of its ground as drawn (for water: the water's surface)
     KD    what it is made of (rock, grass, sand, bank, yard, beach, ledge), which picks its colours
     WET   1 if it is water
     FLOOR 1 if it is the level's open floor (not canyon wall); the walls are worked out from it
     WALK  the height Pip stands at (usually G; a bridge or an arch deck is higher; a building is a wall)
   The steps a level takes:
     const L = LAND.create(w, d)          an empty grid
     ...shape G, KD, WET, FLOOR...        the level's own plan (see levels/conch-cove/cove.js)
     LAND.walls(L, { rimAt })             canyon walls stepped in ledges up from the floor
     LAND.ramps(L, RAMPS); LAND.paths(L, PATHS)
     LAND.walk(L)                         WALK starts as G; then LAND.deck(...), LAND.block(...)
     LAND.lift(L, {...})                  a platform that carries Pip up a wall and back
     LAND.traps(L, { start })             works out where Pip could never walk back from (W.trapAt)
     LAND.room(L, {...})                  the 3D land in chunks, and the object play.js plays
   Big levels: the land is drawn in chunks of CHUNK x CHUNK squares, one mesh each, so the camera only draws
   the chunks it can see. A 216 x 288 m level is 5 x 6 chunks. */
const LAND = (() => {
  const KIND = { rock: 0, grass: 1, sand: 2, bank: 3, yard: 4, beach: 5, ledge: 6 };
  const TOP = [0xb7a49a, 0x8fb257, 0xe6cd8c, 0x9ebd62, 0xb4aa98, 0xf0dca4, 0x9aae5a];
  const SIDE = [0xb09184, 0xcfa66a, 0xcfa66a, 0x9c7c54, 0x9a8f80, 0xd8c088, 0xcfa66a];
  const WATER = 0x37bcc4, WATER_HI = 0x8fe6e0, FOAM = 0xe4fbf8, BED_COL = 0x2c7f7c, BED = 1.6;
  const BLOCK = 99, CHUNK = 48;
  const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
  const h1 = (a, b) => { const s = Math.sin(a * 127.1 + b * 311.7) * 43758.5453; return s - Math.floor(s); };
  function inPoly(x, z, P) { let c = false; for (let i = 0, j = P.length - 1; i < P.length; j = i++) { const [xi, zi] = P[i], [xj, zj] = P[j]; if ((zi > z) !== (zj > z) && x < (xj - xi) * (z - zi) / (zj - zi) + xi) c = !c; } return c; }
  function segT(x, z, a, b) { const dx = b[0] - a[0], dz = b[1] - a[1], t = clamp(((x - a[0]) * dx + (z - a[1]) * dz) / (dx * dx + dz * dz), 0, 1); return [t, Math.hypot(x - a[0] - dx * t, z - a[1] - dz * t)]; }
  function lineDist(x, z, Ln) { let best = 1e9; for (let i = 0; i < Ln.length - 1; i++) best = Math.min(best, segT(x, z, Ln[i], Ln[i + 1])[1]); return best; }
  function lineX(z, Ln) { for (let j = 1; j < Ln.length; j++) if (z < Ln[j][1]) { const a = Ln[j - 1], b = Ln[j], t = clamp((z - a[1]) / (b[1] - a[1]), 0, 1); return a[0] + (b[0] - a[0]) * t; } return Ln[Ln.length - 1][0]; }
  const wob = (v, k) => Math.round(1.4 * Math.sin(v * .21 + k * 1.7) + .8 * Math.sin(v * .53 + k * 2.3));   // edges that wander in whole metres, like stacked blocks

  /* ---------------- the grid ---------------- */
  function create(W, D) {
    const n = W * D;
    return { W, D, G: new Float32Array(n), KD: new Uint8Array(n), WET: new Uint8Array(n), FLOOR: new Uint8Array(n), WALK: new Float32Array(n), DECK: new Uint8Array(n),
      SKIP: new Uint8Array(n), TRAP: new Uint8Array(n), BACK: new Uint8Array(n), lifts: [], start: null };
  }
  const I = (L, x, z) => z * L.W + x;
  function each(L, fn) { const { W, D } = L; for (let z = 0; z < D; z++) for (let x = 0; x < W; x++) fn(x, z, x + .5, z + .5, z * W + x); }

  /* canyon walls: every square outside the floor rises in ledges with its distance from the floor, starting
     `step` metres above the floor beside it, one ledge every `every` squares, up to rimAt(x, z).
     extra(cx, cz, h) may change the result (ridges, sheer faces). A ledge of 8 m stops Pip even with two jumps. */
  function walls(L, { rimAt, step = 8, every = 2, extra } = {}) {
    const { W, D, G, KD, FLOOR } = L, dist = new Int16Array(W * D).fill(-1), base = new Float32Array(W * D), q = [];
    each(L, (x, z, cx, cz, i) => { if (FLOOR[i]) { dist[i] = 0; base[i] = G[i]; q.push(i); } });
    for (let h = 0; h < q.length; h++) {
      const i = q[h], x = i % W, z = (i - x) / W;
      for (let dz = -1; dz <= 1; dz++) for (let dx = -1; dx <= 1; dx++) { const nx = x + dx, nz = z + dz; if (nx < 0 || nz < 0 || nx >= W || nz >= D) continue; const n = nz * W + nx; if (dist[n] < 0) { dist[n] = dist[i] + 1; base[n] = base[i]; q.push(n); } }
    }
    each(L, (x, z, cx, cz, i) => {
      if (FLOOR[i]) return;
      let h = Math.min(rimAt(cx, cz), base[i] + Math.ceil(dist[i] / every) * step + (h1(Math.floor(cx / 3), Math.floor(cz / 3)) > .6 ? 2 : 0));
      if (extra) h = extra(cx, cz, h);
      G[i] = h; KD[i] = KIND.rock;
    });
  }
  /* the sandy path: a ramp is [from, to, height at start, height at end, width]; a path only changes the ground */
  function ramps(L, list) { for (const [a, b, h0, h1v, w = 3.2] of list) each(L, (x, z, cx, cz, i) => { const [t, d] = segT(cx, cz, a, b); if (d < w / 2) { L.G[i] = h0 + (h1v - h0) * t; L.KD[i] = KIND.sand; L.WET[i] = 0; } }); }
  function paths(L, list, w = 3.2) { for (const Ln of list) each(L, (x, z, cx, cz, i) => { if (!L.WET[i] && L.FLOOR[i] && lineDist(cx, cz, Ln) < w / 2) L.KD[i] = KIND.sand; }); }

  /* ---------------- where Pip can stand ---------------- */
  function walk(L) { L.WALK.set(L.G); }
  // a deck: Pip stands on it at `top` (a bridge over water, the top of an arch); what is drawn under it stays
  function deck(L, x0, z0, x1, z1, top) { each(L, (x, z, cx, cz, i) => { if (cx > x0 && cx < x1 && cz > z0 && cz < z1) { L.WALK[i] = typeof top === 'function' ? top(cx, cz) : top; L.DECK[i] = 1; } }); }
  // a solid thing (a building, a wheel): Pip can't stand on it or walk through it
  function block(L, test) { each(L, (x, z, cx, cz, i) => { if (test(cx, cz)) L.WALK[i] = BLOCK; }); }
  // a lift: stand on it at the bottom and it climbs; step off at the top and it comes back down
  function lift(L, o) { const lf = { ...o, y: o.low, state: 'down', t: 0, mesh: null }; L.lifts.push(lf); return lf; }
  const onLift = (lf, x, z) => x >= lf.x0 && x < lf.x1 && z >= lf.z0 && z < lf.z1;
  function surf(L, x, z) {
    x = clamp(Math.floor(x), 0, L.W - 1); z = clamp(Math.floor(z), 0, L.D - 1);
    for (const lf of L.lifts) if (onLift(lf, x, z)) return lf.y;
    return L.WALK[z * L.W + x];
  }
  function isWater(L, x, z) {
    if (x < 0 || z < 0 || x >= L.W || z >= L.D) return false; const i = z * L.W + x;
    if (!L.WET[i] || L.DECK[i]) return false;
    for (const lf of L.lifts) if (onLift(lf, x, z)) return false;
    return true;
  }
  function trapAt(L, x, z) { x = Math.floor(x); z = Math.floor(z); return x >= 0 && z >= 0 && x < L.W && z < L.D && L.TRAP[z * L.W + x] === 1; }

  /* ---------------- no dead ends ----------------
     Square by square: could Pip standing here ever get back to the start? Going down any drop is fine; going
     up he manages what one jump gets him up (PLAY.CLIMB). A lift joins its bottom and the squares beside its
     top, both ways. Squares that can't get back are traps (the game pops Pip back if he lands on one).
     Squares marked in L.SKIP (stepping blocks, a jumping puzzle) are never traps. */
  function traps(L, { start, climb = PLAY.CLIMB.one - .1 } = {}) {
    const { W, D, WALK, WET, DECK, BACK, TRAP, SKIP } = L; BACK.fill(0); TRAP.fill(0);
    const standable = i => WALK[i] < BLOCK && (!WET[i] || DECK[i]);
    const links = new Map(), link = (a, b) => { (links.get(a) || links.set(a, []).get(a)).push(b); };
    for (const lf of L.lifts) {
      const bottom = [], top = [];
      each(L, (x, z, cx, cz, i) => { if (onLift(lf, x, z)) bottom.push(i);
        else if (x >= lf.x0 - 1 && x <= lf.x1 && z >= lf.z0 - 1 && z <= lf.z1 && Math.abs(WALK[i] - lf.high) < .6) top.push(i); });
      for (const a of bottom) for (const b of top) { link(a, b); link(b, a); }
    }
    const s0 = Math.floor(start.z) * W + Math.floor(start.x), q = [s0]; BACK[s0] = 1;
    const N4 = [[1, 0], [-1, 0], [0, 1], [0, -1]];
    for (let h = 0; h < q.length; h++) {
      const b = q[h], x = b % W, z = (b - x) / W;
      for (const [dx, dz] of N4) { const nx = x + dx, nz = z + dz; if (nx < 0 || nz < 0 || nx >= W || nz >= D) continue; const a = nz * W + nx;
        if (!BACK[a] && standable(a) && WALK[b] <= WALK[a] + climb + 1e-3) { BACK[a] = 1; q.push(a); } }
      for (const a of links.get(b) || []) if (!BACK[a]) { BACK[a] = 1; q.push(a); }
    }
    for (let i = 0; i < W * D; i++) if (standable(i) && !BACK[i] && !SKIP[i]) TRAP[i] = 1;
  }
  // the traps grouped into patches, biggest first (for fixing the land, and for the proof picture)
  function trapPatches(L) {
    const { W, D, TRAP, WALK } = L, seen = new Uint8Array(W * D), out = [];
    for (let i = 0; i < W * D; i++) if (TRAP[i] && !seen[i]) {
      const q = [i]; seen[i] = 1; let n = 0, sx = 0, sz = 0, lo = 1e9, hi = -1e9;
      for (let h = 0; h < q.length; h++) { const c = q[h], x = c % W, z = (c - x) / W; n++; sx += x; sz += z; lo = Math.min(lo, WALK[c]); hi = Math.max(hi, WALK[c]);
        for (const [dx, dz] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { const nx = x + dx, nz = z + dz; if (nx < 0 || nz < 0 || nx >= W || nz >= D) continue; const k = nz * W + nx; if (TRAP[k] && !seen[k]) { seen[k] = 1; q.push(k); } } }
      out.push({ squares: n, x: Math.round(sx / n), z: Math.round(sz / n), low: +lo.toFixed(1), high: +hi.toFixed(1) });
    }
    return out.sort((a, b) => b.squares - a.squares);
  }

  /* ---------------- drawing ---------------- */
  // flat facets, pixel grain, and the see-through tube to Pip (the same dither as the trees and walls)
  function mat({ transparent = false, opacity = 1, cut = true, grain = 2, amt = .14 } = {}) {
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
    m.customProgramCacheKey = () => 'land' + (cut ? 'c' : '') + (transparent ? 't' : '') + grain;
    return m;
  }
  // geometry helpers: flat colour triangles into plain arrays (for the land, and for a level's grey boxes)
  const col = new THREE.Color();
  function quadTo(P, C, a, b, c, d, hex, k = 1) { col.set(hex).multiplyScalar(k); for (const v of [a, b, c, a, c, d]) { P.push(v[0], v[1], v[2]); C.push(col.r, col.g, col.b); } }
  function boxTo(P, C, x0, y0, z0, x1, y1, z1, hex, faces = 'all') {
    quadTo(P, C, [x0, y1, z0], [x0, y1, z1], [x1, y1, z1], [x1, y1, z0], hex, 1.04);
    if (faces === 'all') quadTo(P, C, [x0, y0, z1], [x0, y0, z0], [x1, y0, z0], [x1, y0, z1], hex, .8);
    quadTo(P, C, [x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1], hex, .96);   // south
    quadTo(P, C, [x1, y0, z0], [x0, y0, z0], [x0, y1, z0], [x1, y1, z0], hex, .9);    // north
    quadTo(P, C, [x1, y0, z1], [x1, y0, z0], [x1, y1, z0], [x1, y1, z1], hex, .92);   // east
    quadTo(P, C, [x0, y0, z0], [x0, y0, z1], [x0, y1, z1], [x0, y1, z0], hex, .88);   // west
  }
  function geo(P, C) { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(C, 3)); g.computeVertexNormals(); g.computeBoundingSphere(); return g; }

  /* one chunk of land: tops merged into runs along each row, sides cut into 1 m (terraces) or 2 m (canyon)
     courses of blocks, water drawn over a bed (so nothing shows through), and white water where one reach
     of a river spills into the next */
  function chunkGeo(L, X0, Z0, X1, Z1) {
    const { W, D, G, KD, WET } = L, P = [], C = [], wP = [], wC = [], bedOf = i => WET[i] ? G[i] - BED : G[i];
    for (let z = Z0; z < Z1; z++) for (let x = X0; x < X1;) {
      const i = z * W + x, h = G[i], k = KD[i], wet = WET[i];
      let x1 = x + 1; while (x1 < X1 && G[z * W + x1] === h && KD[z * W + x1] === k && WET[z * W + x1] === wet && x1 - x < 8) x1++;
      if (wet) { quadTo(wP, wC, [x, h, z], [x, h, z + 1], [x1, h, z + 1], [x1, h, z], h1(x, z) > .8 ? WATER_HI : WATER, .97 + h1(z, x) * .06);
        quadTo(P, C, [x, h - BED, z], [x, h - BED, z + 1], [x1, h - BED, z + 1], [x1, h - BED, z], BED_COL, .9 + h1(x, z) * .1); }
      else quadTo(P, C, [x, h, z], [x, h, z + 1], [x1, h, z + 1], [x1, h, z], TOP[k], .94 + h1(x, z) * .12);
      x = x1;
    }
    const N = [[1, 0], [-1, 0], [0, 1], [0, -1]];
    for (let z = Z0; z < Z1; z++) for (let x = X0; x < X1; x++) {
      const i = z * W + x, h = bedOf(i), k = WET[i] ? KIND.rock : KD[i], course = k === KIND.rock ? 2 : 1;
      for (let d = 0; d < 4; d++) {
        const nx = x + N[d][0], nz = z + N[d][1], out = nx < 0 || nz < 0 || nx >= W || nz >= D, n = out ? Math.min(h, 0) - 2 : bedOf(nz * W + nx);
        if (n >= h - 1e-3) continue;
        const [ax, az, bx, bz] = d === 0 ? [x + 1, z + 1, x + 1, z] : d === 1 ? [x, z, x, z + 1] : d === 2 ? [x, z + 1, x + 1, z + 1] : [x + 1, z, x, z];
        if (WET[i] && !out && WET[nz * W + nx] && G[nz * W + nx] < G[i] - .5) quadTo(wP, wC, [ax, G[nz * W + nx], az], [bx, G[nz * W + nx], bz], [bx, G[i], bz], [ax, G[i], az], FOAM, .95 + h1(x, z) * .1);   // a cascade
        for (let y = n; y < h - 1e-3;) {
          const yb = Math.min(h, (Math.floor(y / course + 1e-4) + 1) * course), band = Math.floor(y / course + 1e-4);
          quadTo(P, C, [ax, y, az], [bx, y, bz], [bx, yb, bz], [ax, yb, az], SIDE[k], ((x + z + band) & 1 ? .93 : 1.02) * (.97 + h1(x * 3 + d, band) * .06));
          y = yb;
        }
      }
    }
    return { land: P.length ? geo(P, C) : null, water: wP.length ? geo(wP, wC) : null };
  }
  /* the land round the level: it carries on from the edge, then climbs into jungle ridges */
  function skirtGeo(L, margin = 110) {
    const { W, D, G } = L, S = 4, x0 = -margin, x1 = Math.ceil((W + margin) / S) * S, z0 = -margin, z1 = Math.ceil((D + margin) / S) * S, nx = (x1 - x0) / S, nz = (z1 - z0) / S;
    const g = new THREE.PlaneGeometry(x1 - x0, z1 - z0, nx, nz); g.rotateX(-Math.PI / 2); g.translate((x0 + x1) / 2, 0, (z0 + z1) / 2);
    const pa = g.attributes.position, cl = [];
    for (let j = 0; j < pa.count; j++) {
      const x = pa.getX(j), z = pa.getZ(j), ex = clamp(x, 0, W), ez = clamp(z, 0, D), out = Math.hypot(x - ex, z - ez);
      const edge = G[clamp(Math.floor(ez - (z > D / 2 ? .5 : -.5)), 0, D - 1) * W + clamp(Math.floor(ex - (x > W / 2 ? .5 : -.5)), 0, W - 1)];
      pa.setY(j, out < .5 ? (x <= 0 || x >= W || z <= 0 || z >= D ? edge : -12) : edge + Math.max(0, out - 3) * (z > D ? .12 : .32) + h1(Math.round(x / 8), Math.round(z / 8)) * 3);
      col.set(0x4f8a3e).multiplyScalar(.85 + h1(x, z) * .25); cl.push(col.r, col.g, col.b);
    }
    g.setAttribute('color', new THREE.Float32BufferAttribute(cl, 3)); g.computeVertexNormals();
    return g.toNonIndexed();
  }

  /* ---------------- the level, as play.js wants it ----------------
     Returns the same shape ROOM.build returns, so shared/play.js plays a hand-made level unchanged.
     o: { id, name, type: { name, fog, sky, tint }, start: { x, z, face }, exits, add: [meshes], grounds: [meshes] } */
  function room(L, o) {
    const g = new THREE.Group(), grounds = [], landM = mat(), waterM = mat({ transparent: true, opacity: .86, cut: false, amt: .06 });
    let chunks = 0;
    for (let Z = 0; Z < L.D; Z += CHUNK) for (let X = 0; X < L.W; X += CHUNK) {
      const c = chunkGeo(L, X, Z, Math.min(L.W, X + CHUNK), Math.min(L.D, Z + CHUNK)); chunks++;
      if (c.land) { const m = new THREE.Mesh(c.land, landM); g.add(m); grounds.push(m); }
      if (c.water) { const m = new THREE.Mesh(c.water, waterM); g.add(m); grounds.push(m); }
    }
    g.add(new THREE.Mesh(skirtGeo(L), mat({ cut: false, grain: .5, amt: .2 })));
    for (const lf of L.lifts) {
      const P = [], C = []; boxTo(P, C, lf.x0, -.5, lf.z0, lf.x1, 0, lf.z1, 0xa06a36);
      lf.mesh = new THREE.Mesh(geo(P, C), mat({ grain: 3 })); lf.mesh.position.y = lf.y; g.add(lf.mesh); grounds.push(lf.mesh);
    }
    for (const m of o.add || []) g.add(m);
    grounds.push(...(o.grounds || []));
    const st = o.start, pip = MODELS.makePip();
    pip.position.set(st.x, surf(L, st.x, st.z), st.z); pip.rotation.y = (180 - st.face) * Math.PI / 180; g.add(pip);
    return { group: g, grounds, occluders: [], solids: [], foes: [], pip, items: [], chests: [], traps: [], cracks: [], exits: o.exits || [],
      bounces: [], signs: [], spinners: [], flames: [], water: new THREE.Texture(),
      surfAt: (x, z) => surf(L, x, z), isWater: (x, z) => isWater(L, x, z), trapAt: (x, z) => trapAt(L, x, z), levelAt: () => 0,
      id: o.id, name: o.name, walls: Array.from({ length: L.D }, () => Array(L.W).fill('.')), size: [L.W, L.D], type: o.type, start: st,
      tris: ROOM.countTris(g), chunks };
  }
  /* every frame: the lifts */
  function update(L, dt, Wd) {
    if (!Wd) return;
    const p = Wd.pip.position;
    for (const lf of L.lifts) {
      const on = onLift(lf, Math.floor(p.x), Math.floor(p.z)) && Math.abs(Wd.py - lf.y) < .8; lf.t += dt;
      if (lf.state === 'down') { if (on) { if (lf.t > .5) lf.state = 'up'; } else lf.t = 0; }
      else if (lf.state === 'up') { lf.y = Math.min(lf.high, lf.y + lf.speed * dt); if (lf.y >= lf.high) { lf.state = 'top'; lf.t = 0; } }
      else if (lf.state === 'top') { if (on) lf.t = 0; else if (lf.t > 3) lf.state = 'lower'; }
      else if (lf.state === 'lower') { lf.y = Math.max(lf.low, lf.y - lf.speed * dt); if (lf.y <= lf.low) { lf.state = 'down'; lf.t = 0; } }
      if (lf.mesh) lf.mesh.position.y = lf.y;
    }
  }
  /* plug a level into the shared loader: a room file with `level: <id>` is built by that level's build() */
  const LEVELS = {};
  function register(id, build) {
    LEVELS[id] = build;
    if (!ROOM.build.__land) { const plain = ROOM.build; ROOM.build = (r, ART) => LEVELS[r.level] ? LEVELS[r.level](r, ART) : plain(r, ART); ROOM.build.__land = true; }
  }
  return { KIND, TOP, SIDE, WATER, FOAM, BLOCK, CHUNK, clamp, h1, inPoly, segT, lineDist, lineX, wob, create, I, each, walls, ramps, paths, walk, deck, block, lift,
    surf, isWater, trapAt, traps, trapPatches, mat, quadTo, boxTo, geo, room, update, register };
})();
