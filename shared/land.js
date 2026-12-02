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
      SKIP: new Uint8Array(n), TRAP: new Uint8Array(n), BACK: new Uint8Array(n), lifts: [], movers: [], links: [], start: null };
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
  /* a moving floor: something that carries Pip (Shellback's shell). The level moves it by setting x, z, y (the
     floor's top) and `moving`; Pip within r of its centre stands on it, is carried along with it, and while it is
     moving he stays on (he holds the rail). It is never a safe spot to come back to. */
  function mover(L, o) { const mv = { x: 0, z: 0, y: 0, r: 1, moving: false, ...o, px: null, pz: null, rider: false }; L.movers.push(mv); return mv; }
  const moverAt = (L, x, z) => { for (const mv of L.movers) if (Math.hypot(x - mv.x, z - mv.z) < mv.r) return mv; return null; };
  /* what Pip's feet are on, for footsteps (shared/sound.js): a moving floor or a deck is wood, water is wading,
     otherwise the square's kind: sand and beach are sand, the cobbled yard is stone, everything grassy is grass.
     A level can answer for itself with groundAt in its room object (a stone bridge drawn as a deck, say). */
  const STEP_OF = ['grass', 'grass', 'sand', 'grass', 'stone', 'sand', 'grass'];   // by KIND: rock, grass, sand, bank, yard, beach, ledge
  function groundAt(L, x, z) { if (moverAt(L, x, z)) return 'wood'; const i = I(L, clamp(Math.floor(x), 0, L.W - 1), clamp(Math.floor(z), 0, L.D - 1));
    return L.DECK[i] ? 'wood' : L.WET[i] ? 'wade' : STEP_OF[L.KD[i]] || 'grass'; }
  // squares a moving floor covers part of are not water for walking (so Pip can step on and off it)
  const moverCell = (L, x, z) => { for (const mv of L.movers) if (Math.hypot(clamp(mv.x, x, x + 1) - mv.x, clamp(mv.z, z, z + 1) - mv.z) < mv.r) return mv; return null; };
  // a way across that is not land (a ferry): the squares in rect a and rect b ([x0, z0, x1, z1]) reach each other, for the trap check
  function link(L, a, b) { L.links.push([a, b]); }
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
    for (const [ra, rb] of L.links) {
      const cells = r => { const out = []; each(L, (x, z, cx, cz, i) => { if (x >= r[0] && x < r[2] && z >= r[1] && z < r[3] && standable(i)) out.push(i); }); return out; };
      const A = cells(ra), B = cells(rb); for (const a of A) for (const b of B) { link(a, b); link(b, a); }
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
  /* the texture sheet: Christopher's 64 px tiles packed 4 x 4 into one 256 px picture, so all the land in a
     chunk is still one mesh and one draw. Each corner of the land carries (tile, u, v); u and v are in tiles
     and repeat. Slots: see TILE. Filled from the room art (grass, cobbles, planks, water, dirt) and the epic
     tiles (T1 sand, T2 sandstone blocks, T3 wet sand, T4 roof, T5 plaster, T14 pale banded cliff), which levels/build.py puts in LANDTILES. */
  const TILE = { grass: 0, sand: 1, block: 2, wet: 3, cobble: 4, plank: 5, water: 6, dirt: 7, roof: 8, plaster: 9, cliff: 10 };
  let ATLAS = null;
  function atlas() {
    if (ATLAS) return ATLAS;
    const cv = document.createElement('canvas'); cv.width = cv.height = 256; const cx = cv.getContext('2d');
    cx.fillStyle = '#ffffff'; cx.fillRect(0, 0, 256, 256);
    ATLAS = new THREE.CanvasTexture(cv); ATLAS.magFilter = ATLAS.minFilter = THREE.NearestFilter; ATLAS.generateMipmaps = false;
    const RA = (typeof window !== 'undefined' && window.__ROOMART) || { tiles: {} }, LT = typeof LANDTILES !== 'undefined' ? LANDTILES : {};
    const src = { grass: RA.tiles.g, sand: LT.T1, block: LT.T2, wet: LT.T3, cobble: RA.tiles.c, plank: RA.tiles.p, water: RA.tiles.w, dirt: RA.tiles.d, roof: LT.T4, plaster: LT.T5, cliff: LT.T14 };
    for (const [k, slot] of Object.entries(TILE)) if (src[k]) { const im = new Image(); im.onload = () => { cx.drawImage(im, (slot % 4) * 64, Math.floor(slot / 4) * 64, 64, 64); ATLAS.needsUpdate = true; }; im.src = src[k]; }
    return ATLAS;
  }
  // flat facets, pixel grain, the see-through tube to Pip (the same dither as the trees and walls), and the texture sheet
  const TIME = { value: 0 };                                    // the breeze clock, for anything that sways
  function mat({ transparent = false, opacity = 1, cut = true, grain = 2, amt = .14, tex = false, sway = false, side } = {}) {
    const m = new THREE.MeshLambertMaterial({ vertexColors: true, flatShading: true, transparent, opacity, side: side ?? (transparent ? THREE.DoubleSide : THREE.FrontSide) });
    m.onBeforeCompile = sh => {
      Object.assign(sh.uniforms, ROOM.CUT, { uGrain: { value: grain }, uAmt: { value: amt } }, tex ? { uAtlas: { value: atlas() } } : {}, sway ? { uTime: TIME } : {});
      sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vWP;' + (tex ? '\nattribute vec3 tinfo; varying vec3 vT;' : '') + (sway ? '\nattribute float sway; uniform float uTime;' : ''))
        .replace('#include <begin_vertex>', '#include <begin_vertex>' + (sway ? '\n{ float ph = position.x * .37 + position.z * .53; transformed.x += sway * (.09 * sin(uTime * 1.15 + ph) + .03 * sin(uTime * 2.3 + ph * 1.7 + 1.)); transformed.z += sway * .06 * sin(uTime * .93 + ph * .8 + 2.); transformed.y -= sway * .015 * (1. + sin(uTime * 1.15 + ph)); }' : '') + '\nvWP = (modelMatrix * vec4(transformed, 1.0)).xyz;' + (tex ? '\nvT = tinfo;' : ''));
      sh.fragmentShader = sh.fragmentShader.replace('#include <common>', `#include <common>
varying vec3 vWP; uniform vec3 uCamP, uPipP, uFoeP; uniform float uFoeOn, uCutR, uGrain, uAmt;
${tex ? 'varying vec3 vT; uniform sampler2D uAtlas;' : ''}
float h3(vec3 p){ return fract(sin(dot(p, vec3(12.9898,78.233,37.719))) * 43758.5453); }
float bay(vec2 p){ ivec2 q = ivec2(mod(p, 4.0)); int i = q.x + q.y * 4;
  float m[16] = float[16](0.,8.,2.,10.,12.,4.,14.,6.,3.,11.,1.,9.,15.,7.,13.,5.); return (m[i] + .5) / 16.; }
float tube(vec3 p, vec3 a, vec3 b){ vec3 ab = b - a; float t = clamp(dot(p - a, ab) / dot(ab, ab), 0., 1.); if (t > .97) return 0.; return smoothstep(uCutR, uCutR - .6, length(p - a - ab * t)); }`)
        .replace('#include <color_fragment>', `#include <color_fragment>
${tex ? `if (vT.x > -.5) { float t = floor(vT.x + .5); vec2 c = vec2(mod(t, 4.), floor(t / 4.)), f = fract(vT.yz);
  vec2 uv = vec2((c.x + clamp(f.x, .008, .992)) / 4., 1. - (c.y + 1. - clamp(f.y, .008, .992)) / 4.);
  diffuseColor.rgb *= pow(texture2D(uAtlas, uv).rgb, vec3(2.2)); }` : ''}
{ float n = h3(floor(vWP * uGrain + .001)); diffuseColor.rgb *= 1. + uAmt * (n - .5); }
${cut ? '{ float f = tube(vWP, uCamP, uPipP); if (uFoeOn > .5) f = max(f, tube(vWP, uCamP, uFoeP)); if (f > 0. && bay(gl_FragCoord.xy) > 1. - .72 * f) discard; }' : ''}`);
    };
    m.customProgramCacheKey = () => 'land' + (cut ? 'c' : '') + (transparent ? 't' : '') + (tex ? 'x' : '') + (sway ? 's' : '') + grain;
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
  /* textured quads and boxes for a level's pieces: the texture is laid in world space (S metres per tile),
     projected along the face's main direction. tex = [tile, S]; with no tex the face is plain colour (tile -1). */
  function quadT(P, C, T, a, b, c, d, hex, k = 1, tex) {
    quadTo(P, C, a, b, c, d, hex, k);
    if (!tex) { for (let j = 0; j < 6; j++) T.push(-1, 0, 0); return; }
    const [tile, S] = tex, e1 = [b[0] - a[0], b[1] - a[1], b[2] - a[2]], e2 = [c[0] - a[0], c[1] - a[1], c[2] - a[2]];
    const n = [Math.abs(e1[1] * e2[2] - e1[2] * e2[1]), Math.abs(e1[2] * e2[0] - e1[0] * e2[2]), Math.abs(e1[0] * e2[1] - e1[1] * e2[0])];
    const uv = p => n[1] >= n[0] && n[1] >= n[2] ? [p[0] / S, -p[2] / S] : n[0] >= n[2] ? [p[2] / S, p[1] / S] : [p[0] / S, p[1] / S];
    for (const v of [a, b, c, a, c, d]) T.push(tile, ...uv(v));
  }
  function boxT(P, C, T, x0, y0, z0, x1, y1, z1, hex, tex, bottom = true) {
    quadT(P, C, T, [x0, y1, z0], [x0, y1, z1], [x1, y1, z1], [x1, y1, z0], hex, 1.04, tex);
    if (bottom) quadT(P, C, T, [x0, y0, z1], [x0, y0, z0], [x1, y0, z0], [x1, y0, z1], hex, .8, tex);
    quadT(P, C, T, [x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1], hex, .96, tex);
    quadT(P, C, T, [x1, y0, z0], [x0, y0, z0], [x0, y1, z0], [x1, y1, z0], hex, .9, tex);
    quadT(P, C, T, [x1, y0, z1], [x1, y0, z0], [x1, y1, z0], [x1, y1, z1], hex, .92, tex);
    quadT(P, C, T, [x0, y0, z0], [x0, y0, z1], [x0, y1, z1], [x0, y1, z0], hex, .88, tex);
  }
  function geo(P, C, T) { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(C, 3)); if (T) g.setAttribute('tinfo', new THREE.Float32BufferAttribute(T, 3)); g.computeVertexNormals(); g.computeBoundingSphere(); return g; }

  /* how each kind of ground is drawn: [tile, tint, metres per tile] for its top and for its cliff faces.
     Grass-topped kinds get a grass lip over their edges. Canyon rock is Christopher's pale banded cliff (T14),
     with grass on every ledge (jungle on the ledges, like the concept picture). */
  const LOOK = [
    /* rock  */ { top: [TILE.grass, 0x86a86a, 4], side: [TILE.cliff, 0xf0e0dc, 7], lip: true },
    /* grass */ { top: [TILE.grass, 0xfff8e0, 6], side: [TILE.block, 0xffffff, 4], lip: true, courses: true },
    /* sand  */ { top: [TILE.sand, 0xffffff, 4], side: [TILE.block, 0xf4e6d0, 4], courses: true },
    /* bank  */ { top: [TILE.grass, 0xd8e0b8, 4], side: [TILE.dirt, 0xd0b090, 4], lip: true },
    /* yard  */ { top: [TILE.cobble, 0xffffff, 3], side: [TILE.block, 0xe4dcd0, 4], courses: true },
    /* beach */ { top: [TILE.sand, 0xfff6e8, 4], side: [TILE.sand, 0xe8d8b8, 4] },
    /* ledge */ { top: [TILE.grass, 0xd4e8b0, 6], side: [TILE.block, 0xf8ecdc, 4], lip: true, courses: true }
  ];
  const LIP_OUT = .28, LIP_DROP = .5;
  /* one chunk of land: tops merged into runs along each row; cliff faces in courses of textured blocks, some
     courses standing a little proud so the face looks stacked; grass lips hanging over the edges; water over
     a bed of wet sand (so nothing shows through), and white water where one reach spills into the next */
  function chunkGeo(L, X0, Z0, X1, Z1) {
    const { W, D, G, KD, WET } = L, P = [], C = [], T = [], wP = [], wC = [], wT = [], bedOf = i => WET[i] ? G[i] - BED : G[i];
    // a quad with its texture: corners a b c d (counter-clockwise from outside), uv for each corner in tiles
    const q = (P, C, T, a, b, c, d, hex, k, tile, ua, ub, uc, ud) => { quadTo(P, C, a, b, c, d, hex, k); for (const u of [ua, ub, uc, ua, uc, ud]) T.push(tile, u[0], u[1]); };
    const flat = (P, C, T, x0, z0, x1, z1, y, [tile, tint, S], k) => q(P, C, T, [x0, y, z0], [x0, y, z1], [x1, y, z1], [x1, y, z0], tint, k, tile, [x0 / S, -z0 / S], [x0 / S, -z1 / S], [x1 / S, -z1 / S], [x1 / S, -z0 / S]);
    for (let z = Z0; z < Z1; z++) for (let x = X0; x < X1;) {
      const i = z * W + x, h = G[i], k = KD[i], wet = WET[i];
      let x1 = x + 1; while (x1 < X1 && G[z * W + x1] === h && KD[z * W + x1] === k && WET[z * W + x1] === wet && x1 - x < 8) x1++;
      if (wet) { flat(wP, wC, wT, x, z, x1, z + 1, h, [TILE.water, h1(x, z) > .85 ? 0xe8fffc : 0xffffff, 4], .97 + h1(z, x) * .06);
        flat(P, C, T, x, z, x1, z + 1, h - BED, [TILE.wet, 0x9ab8b0, 4], .9 + h1(x, z) * .1); }
      else flat(P, C, T, x, z, x1, z + 1, h, LOOK[k].top, .94 + h1(x, z) * .12);
      x = x1;
    }
    const N = [[1, 0], [-1, 0], [0, 1], [0, -1]];
    for (let z = Z0; z < Z1; z++) for (let x = X0; x < X1; x++) {
      const i = z * W + x, h = bedOf(i), k = WET[i] ? KIND.rock : KD[i], look = LOOK[k], [tile, tint, S] = look.side;
      for (let d = 0; d < 4; d++) {
        const nx = x + N[d][0], nz = z + N[d][1], out = nx < 0 || nz < 0 || nx >= W || nz >= D, n = out ? Math.min(h, 0) - 2 : bedOf(nz * W + nx);
        if (n >= h - 1e-3) continue;
        const [ax, az, bx, bz] = d === 0 ? [x + 1, z + 1, x + 1, z] : d === 1 ? [x, z, x, z + 1] : d === 2 ? [x, z + 1, x + 1, z + 1] : [x + 1, z, x, z];
        const ox = N[d][0], oz = N[d][1], along = p => (d < 2 ? p[1] : p[0]) * (d === 0 || d === 3 ? -1 : 1);   // texture runs along the face
        if (WET[i] && !out && WET[nz * W + nx] && G[nz * W + nx] < G[i] - .5) { const lo = G[nz * W + nx], hi = G[i];
          q(wP, wC, wT, [ax, lo, az], [bx, lo, bz], [bx, hi, bz], [ax, hi, az], FOAM, .95 + h1(x, z) * .1, TILE.water, [along([ax, az]) / 2, lo / 2], [along([bx, bz]) / 2, lo / 2], [along([bx, bz]) / 2, hi / 2], [along([ax, az]) / 2, hi / 2]); }   // a cascade
        const course = k === KIND.rock ? 2 : 1, ua = along([ax, az]) / S, ub = along([bx, bz]) / S;
        for (let y = n; y < h - 1e-3;) {
          const yb = Math.min(h, (Math.floor(y / course + 1e-4) + 1) * course), band = Math.floor(y / course + 1e-4);
          // a course of blocks: some stand a little proud of the face (0, 8 or 16 cm), with their own top and ends
          const off = look.courses && !WET[i] && h - n >= .9 ? [0, 0, .08, .16][Math.floor(h1(x * 7 + z * 3 + d, band * 5) * 4)] : 0;
          const a0 = [ax + ox * off, y, az + oz * off], b0 = [bx + ox * off, y, bz + oz * off], b1 = [bx + ox * off, yb, bz + oz * off], a1 = [ax + ox * off, yb, az + oz * off], kk = .96 + h1(x * 3 + d, band) * .08;
          q(P, C, T, a0, b0, b1, a1, tint, kk, tile, [ua, y / S], [ub, y / S], [ub, yb / S], [ua, yb / S]);
          if (off > 0) {
            q(P, C, T, [ax, yb, az], a1, b1, [bx, yb, bz], tint, kk * 1.08, tile, [ua, 0], [ua, off / S], [ub, off / S], [ub, 0]);                           // its top
            q(P, C, T, [ax, y, az], a0, a1, [ax, yb, az], tint, kk * .85, tile, [0, y / S], [off / S, y / S], [off / S, yb / S], [0, yb / S]);                // its ends
            q(P, C, T, b0, [bx, y, bz], [bx, yb, bz], b1, tint, kk * .85, tile, [0, y / S], [off / S, y / S], [off / S, yb / S], [0, yb / S]);
          }
          y = yb;
        }
        // a grass lip over the top edge: a short overhang and a ragged fringe hanging down
        if (look.lip && !WET[i] && h - n >= .9) {
          const g = LOOK[k].top, o = LIP_OUT, y0 = h + .03, A = [ax + ox * o, y0, az + oz * o], B = [bx + ox * o, y0, bz + oz * o];
          q(P, C, T, [ax, y0, az], A, B, [bx, y0, bz], g[1], 1, g[0], [ax / 4, -az / 4], [A[0] / 4, -A[2] / 4], [B[0] / 4, -B[2] / 4], [bx / 4, -bz / 4]);
          q(P, C, T, [A[0], y0 - .16, A[2]], [B[0], y0 - .16, B[2]], B, A, g[1], .7, g[0], [0, 0], [1 / 4, 0], [1 / 4, .04], [0, .04]);
          for (let j = 0; j < 4; j++) {
            const t0 = j / 4, t1 = (j + 1) / 4, tm = (t0 + t1) / 2, dr = .16 + LIP_DROP * h1(x * 13 + j, z * 7 + d);
            const P0 = [A[0] + (B[0] - A[0]) * t0, y0 - .16, A[2] + (B[2] - A[2]) * t0], P1 = [A[0] + (B[0] - A[0]) * t1, y0 - .16, A[2] + (B[2] - A[2]) * t1], Pm = [A[0] + (B[0] - A[0]) * tm, y0 - .16 - dr, A[2] + (B[2] - A[2]) * tm];
            q(P, C, T, P0, Pm, P1, P1, g[1], .62, g[0], [0, 0], [.03, -.1], [.06, 0], [.06, 0]);
          }
        }
      }
    }
    return { land: P.length ? geo(P, C, T) : null, water: wP.length ? geo(wP, wC, wT) : null };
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
    const g = new THREE.Group(), grounds = [], landM = mat({ tex: true }), waterM = mat({ transparent: true, opacity: .86, cut: false, amt: .06, tex: true });
    let chunks = 0; const waters = [];
    const CK = o.chunk || CHUNK;   // a level may draw its land in bigger pieces: fewer draws in wide views, a little less skipped out of view
    for (let Z = 0; Z < L.D; Z += CK) for (let X = 0; X < L.W; X += CK) {
      const c = chunkGeo(L, X, Z, Math.min(L.W, X + CK), Math.min(L.D, Z + CK)); chunks++;
      if (c.land) { const m = new THREE.Mesh(c.land, landM); g.add(m); grounds.push(m); }
      if (c.water) waters.push(c.water);
    }
    // all the water is one mesh (flat and cheap to draw; a draw per land piece in a wide view was the bigger cost)
    if (waters.length) { const w = new THREE.BufferGeometry(), names = Object.keys(waters[0].attributes);
      for (const a of names) { const is = waters[0].attributes[a].itemSize, n = waters.reduce((k, q) => k + q.attributes[a].count, 0), arr = new Float32Array(n * is); let o2 = 0;
        for (const q of waters) { arr.set(q.attributes[a].array, o2); o2 += q.attributes[a].array.length; } w.setAttribute(a, new THREE.BufferAttribute(arr, is)); }
      w.computeBoundingSphere(); const m = new THREE.Mesh(w, waterM); g.add(m); grounds.push(m); }
    g.add(new THREE.Mesh(skirtGeo(L), mat({ cut: false, grain: .5, amt: .2 })));
    for (const lf of L.lifts) {
      const P = [], C = []; boxTo(P, C, lf.x0, -.5, lf.z0, lf.x1, 0, lf.z1, 0xa06a36);
      lf.mesh = new THREE.Mesh(geo(P, C), mat({ grain: 3 })); lf.mesh.position.y = lf.y; g.add(lf.mesh); grounds.push(lf.mesh);
    }
    for (const m of o.add || []) g.add(m);
    grounds.push(...(o.grounds || []));
    const st = o.start, pip = MODELS.makePip();
    pip.position.set(st.x, surf(L, st.x, st.z), st.z); pip.rotation.y = (180 - st.face) * Math.PI / 180; g.add(pip);
    for (const f of o.foes || []) g.add(f.m);
    // treasure and the level's things (shared/finds.js makes them): items { k, m, hidden }, chests { m, holds, hidden },
    // cracks { cells: [[x, z], ...], cx, cz, m } (its squares are solid until broken), signs { x, z, text | lines, when },
    // hits and zones (things a swing works, places Pip steps on), cull (moving props drawn only when in the picture)
    for (const it of o.items || []) if (it.m && !it.m.parent && !it.noAdd) g.add(it.m);
    for (const c of o.chests || []) g.add(c.m);
    for (const k of o.cracks || []) g.add(k.m);
    for (const m of o.cull || []) if (!m.parent) g.add(m);
    for (const n of o.npcs || []) g.add(n.m);
    const solids = [...(o.solids || []), ...(o.npcs || []).filter(n => n.r).map(n => [n.m.position.x, n.m.position.z, n.r])];
    const walls = Array.from({ length: L.D }, () => Array(L.W).fill('.'));
    for (const k of o.cracks || []) for (const [x, z] of k.cells) walls[z][x] = 'x';
    return { group: g, grounds, occluders: [], solids, foes: o.foes || [], npcs: o.npcs || [], pip, items: o.items || [], chests: (o.chests || []).map(c => ({ open: 0, opened: false, ...c })),
      traps: [], cracks: (o.cracks || []).map(k => ({ hits: 0, ...k })), exits: o.exits || [], hits: o.hits || [], zones: o.zones || [], cull: o.cull || [],
      bounces: [], signs: (o.signs || []).map(sg => ({ said: -99, ...sg })), spinners: [], flames: [], water: new THREE.Texture(),
      surfAt: (x, z) => { const s = surf(L, x, z), mv = moverAt(L, x, z); return mv ? Math.max(s, mv.y) : s; },
      isWater: (x, z) => isWater(L, Math.floor(x), Math.floor(z)),
      wetAt: (x, z) => !moverAt(L, x, z) && isWater(L, Math.floor(x), Math.floor(z)),
      wetCell: (x, z) => !moverCell(L, x, z) && isWater(L, x, z),
      onMover: (x, z) => !!moverAt(L, x, z), trapAt: (x, z) => trapAt(L, x, z), levelAt: () => 0,
      groundAt: (x, z) => (o.groundAt && o.groundAt(x, z)) || groundAt(L, x, z), sounds: o.sounds || [], bed: o.bed,
      id: o.id, name: o.name, journey: o.journey, walls, size: [L.W, L.D], type: o.type, start: st,
      tris: ROOM.countTris(g), chunks };
  }
  /* every frame: the lifts */
  function update(L, dt, Wd) {
    TIME.value += dt;
    if (!Wd) return;
    const p = Wd.pip.position;
    for (const mv of L.movers) {
      const dx = mv.px === null ? 0 : mv.x - mv.px, dz = mv.pz === null ? 0 : mv.z - mv.pz; mv.px = mv.x; mv.pz = mv.z;
      mv.rider = !Wd.air && !Wd.pop && Math.abs(Wd.py - mv.y) < .45 && Math.hypot(p.x - (mv.x - dx), p.z - (mv.z - dz)) < mv.r;
      if (!mv.rider) continue;
      p.x += dx; p.z += dz; Wd.camPos.x += dx; Wd.camPos.z += dz;
      if (mv.moving) { const ox = p.x - mv.x, oz = p.z - mv.z, d = Math.hypot(ox, oz), R = mv.r - .3; if (d > R) { p.x = mv.x + ox / d * R; p.z = mv.z + oz / d * R; } }   // he holds on while it moves
    }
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
  return { TIME, quadT, boxT, KIND, TILE, LOOK, TOP, SIDE, WATER, FOAM, BLOCK, CHUNK, clamp, h1, inPoly, segT, lineDist, lineX, wob, create, I, each, walls, ramps, paths, walk, deck, block, lift, mover, link,
    surf, isWater, trapAt, traps, trapPatches, mat, quadTo, boxTo, geo, room, update, register };
})();
