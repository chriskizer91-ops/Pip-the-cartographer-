/* ======================= shared/fx.js =======================
   The little bright things that make a move feel good: faceted shards, puffs, hearts, ground rings, the sword's trail,
   hit-stop, slow motion and a small camera shake. Everything is pooled and drawn in batches: five draws at most, none
   when nothing is happening, and nothing is thrown away while playing.

     FX.start(W, scene)                     when a level loads
     FX.update(dt, camera)                  once a frame, after the game's own step and before the picture (dt = real time)
     FX.timeScale(dt)                       the time the game should use this frame (hit-stop and slow motion live here)
     FX.shakeVec                            the camera adds this to its place

     FX.burst(kind, x, y, z, { n, dir, power, size, color, spread })
         spark dust poof leaf splash coin heart ember star ink spore wind flash       dir: { x, z } leans the burst that way
     FX.ring(x, y, z, { r0, r1, life, color, alpha, w, fill })   a ring on the ground that opens (or closes) and fades
     FX.slash(tip, hilt, tint)              call every frame of a swing with the blade's two ends: the trail follows them
     FX.cut()                               a new swing: the old trail is let go
     FX.shake(amount)                       .1 a nudge, .3 a big hit; nothing at all if the phone asks for reduced motion
     FX.stop(seconds)                       the world holds its breath on a hit (2 to 5 frames)
     FX.slow(k, seconds)                    the world runs at k speed, and eases back

   Drawn for this one frame only (call again next frame to keep it):
     FX.mark(x, y, z, r, w, color, alpha)              a ring on the ground (w = r fills it): where a blow will land
     FX.blob(pool, x, y, z, sx, sy, sz, color, glow, ry, rx, face)    one shard, puff or heart; face = turned to the camera
     FX.pips(x, y, z, n, max, size)                         a foe's health, as a row of little diamonds */
const FX = (() => {
  const V3 = THREE.Vector3, Q = THREE.Quaternion;
  const CALM = typeof matchMedia !== 'undefined' && matchMedia('(prefers-reduced-motion: reduce)').matches;
  const rnd = (a = 1, b = 0) => b + Math.random() * (a - b);
  const col = new THREE.Color(), m4 = new THREE.Matrix4(), q = new Q(), q2 = new Q(), eul = new THREE.Euler(), p3 = new V3(), s3 = new V3(), d3 = new V3(), UP = new V3(0, 1, 0), Z = new V3(0, 0, 1), qz = new Q();
  let group = null, W = null, t = 0;

  /* ---------- the batches ---------- */
  // painted, flat-lit facets; `glow` (0..1, each piece its own) says how much of its colour shines by itself
  function facetMat() {
    const m = new THREE.MeshLambertMaterial({ flatShading: true });
    m.onBeforeCompile = sh => {
      sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nattribute float aGlow; varying float vGlow;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvGlow = aGlow;');
      sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nvarying float vGlow;')
        .replace('#include <opaque_fragment>', 'outgoingLight = mix(outgoingLight, diffuseColor.rgb * (.72 + .5 * max(0., dot(normal, normalize(vec3(.35, .8, .5))))), vGlow);\n#include <opaque_fragment>');
    };
    m.customProgramCacheKey = () => 'fxFacet'; return m;
  }
  function pool(geo, max, now) {   // max: pieces that live a while; now: pieces drawn for one frame
    const n = max + now, mesh = new THREE.InstancedMesh(geo, facetMat(), n), glow = new THREE.InstancedBufferAttribute(new Float32Array(n), 1);
    glow.setUsage(THREE.DynamicDrawUsage); mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage); geo.setAttribute('aGlow', glow);
    mesh.instanceColor = new THREE.InstancedBufferAttribute(new Float32Array(n * 3), 3); mesh.instanceColor.setUsage(THREE.DynamicDrawUsage);
    mesh.frustumCulled = false; mesh.visible = false; mesh.count = 0;
    const live = []; for (let i = 0; i < max; i++) live.push({ on: false, x: 0, y: 0, z: 0, vx: 0, vy: 0, vz: 0, age: 0, life: 1, s: 1, sx: 1, sy: 1, sz: 1, g: 0, drag: 0, rx: 0, ry: 0, wx: 0, wy: 0, r: 1, gr: 1, b: 1, glow: 0, floor: -1e9, streak: false, grow: 0, sway: 0, face: false });
    const once = []; for (let i = 0; i < now; i++) once.push({ x: 0, y: 0, z: 0, sx: 1, sy: 1, sz: 1, r: 1, g: 1, b: 1, glow: 0, ry: 0, rx: 0, face: false });
    return { mesh, glow, live, once, nOnce: 0, next: 0, busy: 0 };
  }
  // geometry with its seed bumps, so a puff looks cut from paper rather than turned on a lathe
  function puffGeo() { const g = new THREE.IcosahedronGeometry(1, 1).toNonIndexed(), p = g.attributes.position;
    for (let i = 0; i < p.count; i++) { d3.fromBufferAttribute(p, i); const h = Math.sin(d3.x * 12.9 + d3.y * 78.2 + d3.z * 37.7) * 43758.5; d3.multiplyScalar(.86 + .28 * (h - Math.floor(h))); p.setXYZ(i, d3.x, d3.y, d3.z); }
    g.deleteAttribute('uv'); g.computeVertexNormals(); return g; }
  function heartGeo() {   // a cut-gem heart: a flat face, a bevel, a rim; the outline runs up the right side and down the left
    const o = [[0, -.95], [.62, -.3], [.92, .22], [.8, .66], [.44, .82], [.12, .66], [0, .42], [-.12, .66], [-.44, .82], [-.8, .66], [-.92, .22], [-.62, -.3]], v = [], n = o.length, D = .34, e = .14;
    const tri = (...pts) => { for (const c of pts) v.push(c[0], c[1], c[2]); }, inn = (c, z) => [c[0] * .62, c[1] * .62 + .04, z], out = (c, z) => [c[0], c[1], z];
    for (let i = 0; i < n; i++) { const a = o[i], b = o[(i + 1) % n];
      tri([0, .08, D], inn(a, D), inn(b, D)); tri(inn(a, D), out(a, e), out(b, e)); tri(inn(a, D), out(b, e), inn(b, D));
      tri(out(a, e), out(a, -e), out(b, -e)); tri(out(a, e), out(b, -e), out(b, e));
      tri([0, .08, -D], inn(b, -D), inn(a, -D)); tri(inn(a, -D), out(b, -e), out(a, -e)); tri(inn(a, -D), inn(b, -D), out(b, -e)); }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(v, 3)); g.computeVertexNormals(); return g;
  }
  /* ground rings: one flat ring whose radius, width and strength are each piece's own */
  const RINGS = 20, MARKS = 14, SEG = 26;
  function ringPool() {
    const P = [], I = []; for (let i = 0; i <= SEG; i++) { const a = i / SEG * Math.PI * 2; P.push(Math.cos(a), 0, Math.sin(a), Math.cos(a), 1, Math.sin(a)); if (i < SEG) { const k = i * 2; I.push(k, k + 1, k + 3, k, k + 3, k + 2); } }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setIndex(I);
    const n = RINGS + MARKS, shape = new THREE.InstancedBufferAttribute(new Float32Array(n * 3), 3); shape.setUsage(THREE.DynamicDrawUsage); g.setAttribute('aRing', shape);
    const mat = new THREE.MeshBasicMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -4 });
    mat.onBeforeCompile = sh => {
      sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nattribute vec3 aRing; varying float vA;').replace('#include <begin_vertex>', 'vec3 transformed = vec3(position.x, 0., position.z) * max(0., aRing.x - aRing.y * position.y); vA = aRing.z;');
      sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nvarying float vA;').replace('#include <opaque_fragment>', 'diffuseColor.a *= vA;\n#include <opaque_fragment>');
    };
    mat.customProgramCacheKey = () => 'fxRing';
    const mesh = new THREE.InstancedMesh(g, mat, n); mesh.instanceColor = new THREE.InstancedBufferAttribute(new Float32Array(n * 3), 3); mesh.instanceColor.setUsage(THREE.DynamicDrawUsage); mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
    mesh.frustumCulled = false; mesh.visible = false; mesh.renderOrder = 3;
    const live = []; for (let i = 0; i < RINGS; i++) live.push({ on: false, x: 0, y: 0, z: 0, r0: 0, r1: 1, w: .1, a: 1, age: 0, life: 1, r: 1, g: 1, b: 1, fill: false });
    const once = []; for (let i = 0; i < MARKS; i++) once.push({ x: 0, y: 0, z: 0, rad: 1, w: .1, a: 1, r: 1, g: 1, b: 1 });
    return { mesh, shape, live, once, nOnce: 0, next: 0 };
  }
  /* the sword's trail: the places the blade's two ends have just been, joined into a ribbon that thins and fades */
  const KEEP = 22, SUB = 4, TLIFE = .19, VERTS = (KEEP * SUB + 1) * 2;
  function trailMesh() {
    const g = new THREE.BufferGeometry(), I = []; g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(VERTS * 3), 3)); g.setAttribute('color', new THREE.BufferAttribute(new Float32Array(VERTS * 4), 4));
    for (const a of ['position', 'color']) g.attributes[a].setUsage(THREE.DynamicDrawUsage);
    for (let i = 0; i < KEEP * SUB; i++) { const k = i * 2; I.push(k, k + 1, k + 3, k, k + 3, k + 2); } g.setIndex(I);
    const m = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ vertexColors: true, transparent: true, depthWrite: false, side: THREE.DoubleSide })); m.frustumCulled = false; m.visible = false; m.renderOrder = 4; return m;
  }
  const samples = []; for (let i = 0; i < KEEP; i++) samples.push({ a: new V3(), b: new V3(), age: 0 });
  let nS = 0, tint = new THREE.Color(0xeafff2), trail = null, rings = null, P = null;

  function make() {
    group = new THREE.Group(); group.name = 'fx';
    P = { shard: pool(new THREE.OctahedronGeometry(1).toNonIndexed(), 200, 110), puff: pool(puffGeo(), 110, 12), heart: pool(heartGeo(), 14, 10) };
    rings = ringPool(); trail = trailMesh();
    group.add(P.shard.mesh, P.puff.mesh, P.heart.mesh, rings.mesh, trail);
  }
  function start(world, scene) {
    W = world; if (!group) make(); if (group.parent !== scene) scene.add(group);
    for (const k in P) { for (const o of P[k].live) o.on = false; P[k].nOnce = 0; } for (const o of rings.live) o.on = false; rings.nOnce = 0; nS = 0; stopT = 0; slowT = 0; amt = 0; shakeVec.set(0, 0, 0);
  }

  /* ---------- pieces ---------- */
  function piece(p, x, y, z, vx, vy, vz, life, s, hex, glow, g, drag) {
    const o = p.live[p.next]; p.next = (p.next + 1) % p.live.length;
    o.on = true; o.x = x; o.y = y; o.z = z; o.vx = vx; o.vy = vy; o.vz = vz; o.age = 0; o.life = life; o.s = s; o.sx = o.sy = o.sz = 1; o.g = g; o.drag = drag; o.glow = glow; o.streak = false; o.grow = 0; o.sway = 0; o.face = false; o.floor = -1e9;
    o.rx = rnd(6.3); o.ry = rnd(6.3); o.wx = rnd(9, -9); o.wy = rnd(9, -9); col.setHex(hex); const v = rnd(1.12, .88); o.r = col.r * v; o.gr = col.g * v; o.b = col.b * v; return o;
  }
  const pick = a => a[Math.floor(Math.random() * a.length)];
  const TONES = { spark: [0xfff6d0, 0xffe08a, 0xffc24a], dust: [0xd9c39a, 0xc9b088, 0xe6d6b4], leaf: [0x8fc04a, 0x6fa23a, 0xe0a53a], splash: [0xc8f4f4, 0x8fe0e4, 0xffffff], coin: [0xffe27a, 0xffc93a, 0xfff3c0],
    ember: [0xffd25a, 0xff8a2a, 0xe8501e], star: [0xfff8dc, 0xffe9a0, 0xbff4e4], ink: [0x243246, 0x1b2538, 0x35506a], spore: [0xf6c830, 0xe0a020, 0xfae27a], heart: [0xff5a6a, 0xff7a80, 0xe83e58], poof: [0xf4ead2, 0xe2d4b4, 0xcfe0dc] };
  function burst(kind, x, y, z, o = {}) {
    if (!group) return; const tones = TONES[kind] || TONES.spark, pw = o.power ?? 1, sz = o.size ?? 1, dx = o.dir ? o.dir.x : 0, dz = o.dir ? o.dir.z : 0, c = () => o.color ?? pick(tones); let n;
    switch (kind) {
      case 'spark':   // a hit: bright streaks thrown out, most of them the way the blow went
        n = o.n ?? 9; for (let i = 0; i < n; i++) { const a = rnd(6.283), sp = rnd(9, 4) * pw, up = rnd(5, -1) * pw, e = piece(P.shard, x, y, z, Math.cos(a) * sp + dx * 5 * pw, up, Math.sin(a) * sp + dz * 5 * pw, rnd(.3, .16), rnd(.13, .07) * sz, i % 3 ? c() : 0xffffff, 1, 10, 5); e.streak = true; e.sx = e.sz = .42; e.sy = 3; }
        break;
      case 'flash':   // the bright cross where a blow lands, turned to the camera
        for (let i = 0; i < 4; i++) { const e = piece(P.shard, x, y, z, 0, 0, 0, .13, sz, i < 2 ? 0xffffff : 0xfff0b0, 1, 0, 0), a = i < 2 ? i * 1.571 + .5 : i * 1.571 + 1.28; e.face = true; e.rx = a; e.sx = i < 2 ? .13 : .1; e.sy = i < 2 ? 1.05 : .55; e.sz = .1; }
        break;
      case 'dust':
        n = o.n ?? 4; for (let i = 0; i < n; i++) { const a = i / n * 6.283 + rnd(.9), sp = rnd(2.6, 1.1) * pw, off = .1 + .12 * pw, e = piece(P.puff, x + Math.cos(a) * off, y + .08, z + Math.sin(a) * off, Math.cos(a) * sp + dx * pw, rnd(1, .3) * Math.min(1.6, pw), Math.sin(a) * sp + dz * pw, rnd(.5, .3), rnd(.2, .1) * sz, c(), .25, .6, 4); e.grow = .5; }
        break;
      case 'poof':
        n = o.n ?? 10; for (let i = 0; i < n; i++) { const a = i / n * 6.283 + rnd(.4), sp = rnd(4, 2) * pw, e = piece(P.puff, x, y, z, Math.cos(a) * sp, rnd(2.6, .4) * pw, Math.sin(a) * sp, rnd(.55, .32), rnd(.4, .2) * sz, c(), .35, .5, 5); e.grow = .4; }
        break;
      case 'ink':     // a beaten foe goes back to being ink: a soft dark burst, drops that fall, and a few flecks of paper
        n = o.n ?? 12; for (let i = 0; i < n; i++) { const a = i / n * 6.283 + rnd(.5), sp = rnd(4.6, 1.6) * pw, e = piece(P.puff, x, y + rnd(.3, -.2), z, Math.cos(a) * sp, rnd(3.4, .3) * pw, Math.sin(a) * sp, rnd(.62, .36), rnd(.44, .2) * sz, c(), .3, 1.5, 5); e.grow = .45; }
        for (let i = 0; i < n; i++) { const a = rnd(6.283), sp = rnd(5, 2) * pw, e = piece(P.shard, x, y, z, Math.cos(a) * sp, rnd(7, 3) * pw, Math.sin(a) * sp, rnd(.85, .5), rnd(.12, .06) * sz, i % 4 ? pick(TONES.ink) : 0xf2e4c0, .3, 20, .6); e.sy = 1.5; }
        break;
      case 'leaf':
        n = o.n ?? 6; for (let i = 0; i < n; i++) { const a = rnd(6.283), sp = rnd(2.6, .8) * pw, e = piece(P.shard, x, y, z, Math.cos(a) * sp + dx * 2 * pw, rnd(3, 1) * pw, Math.sin(a) * sp + dz * 2 * pw, rnd(1.1, .6), rnd(.13, .08) * sz, c(), .2, 5, 2.5); e.sx = .7; e.sy = .16; e.sz = 1.3; e.sway = rnd(3, 1.5); }
        break;
      case 'splash':
        n = o.n ?? 12; for (let i = 0; i < n; i++) { const a = rnd(6.283), sp = rnd(2.6, .6) * pw, e = piece(P.shard, x + Math.cos(a) * .2, y, z + Math.sin(a) * .2, Math.cos(a) * sp, rnd(7.5, 3) * pw, Math.sin(a) * sp, rnd(.7, .4), rnd(.13, .06) * sz, c(), .55, 19, .4); e.sy = 1.7; e.streak = true; }
        break;
      case 'coin':
        n = o.n ?? 6; for (let i = 0; i < n; i++) { const a = i / n * 6.283 + rnd(.5), sp = rnd(2.4, 1.4) * pw, e = piece(P.shard, x, y, z, Math.cos(a) * sp, rnd(3.6, 1.6) * pw, Math.sin(a) * sp, rnd(.45, .28), rnd(.09, .05) * sz, c(), 1, 5, 3); e.sy = 1.9; }
        break;
      case 'wind':    // thin pale streaks running with the gust
        n = o.n ?? 8; for (let i = 0; i < n; i++) { const a = rnd(1.1, -1.1), s = rnd(19, 9) * pw, c0 = Math.cos(a * .55), s0 = Math.sin(a * .55), e = piece(P.shard, x + dz * a, y + rnd(1.1, -.6), z - dx * a, (dx * c0 + dz * s0) * s, rnd(1.5, -.3) * pw, (dz * c0 - dx * s0) * s, rnd(.5, .25), rnd(.1, .05) * sz, i % 3 ? 0xf4feff : 0xa8e4f8, 1, 0, 2.2); e.streak = true; e.sx = e.sz = .5; e.sy = 6; }
        break;
      case 'star':
        n = o.n ?? 8; for (let i = 0; i < n; i++) { const a = rnd(6.283), sp = rnd(3.2, .8) * pw, e = piece(P.shard, x, y, z, Math.cos(a) * sp + dx * 3, rnd(4, .8) * pw, Math.sin(a) * sp + dz * 3, rnd(.9, .45), rnd(.11, .05) * sz, c(), 1, 1.5, 2.6); e.sx = e.sz = .55; e.sy = 1.9; }
        break;
      case 'ember':
        n = o.n ?? 14; for (let i = 0; i < n; i++) { const a = rnd(6.283), sp = rnd(7, 2) * pw, e = piece(P.shard, x, y, z, Math.cos(a) * sp, rnd(7, 1) * pw, Math.sin(a) * sp, rnd(.7, .3), rnd(.2, .08) * sz, c(), 1, 7, 3); e.sy = 1.6; }
        for (let i = 0; i < n * .6; i++) { const a = rnd(6.283), sp = rnd(3.4, 1) * pw, e = piece(P.puff, x, y, z, Math.cos(a) * sp, rnd(3, .6) * pw, Math.sin(a) * sp, rnd(.6, .32), rnd(.46, .24) * sz, i % 2 ? 0xffb23e : 0xf4e2c4, .75, -.6, 5); e.grow = .4; }
        break;
      case 'spore':
        n = o.n ?? 12; for (let i = 0; i < n; i++) { const a = i / n * 6.283 + rnd(.4), sp = rnd(4.4, 2) * pw, e = piece(P.puff, x, y + .1, z, Math.cos(a) * sp, rnd(2, .3) * pw, Math.sin(a) * sp, rnd(.75, .42), rnd(.32, .16) * sz, c(), .4, .4, 5); e.grow = .3; }
        break;
      case 'heart':
        n = o.n ?? 3; for (let i = 0; i < n; i++) { const a = i / n * 6.283 + rnd(.8), e = piece(P.heart, x + Math.cos(a) * .3, y, z + Math.sin(a) * .3, Math.cos(a) * .8, rnd(2.4, 1.6) * pw, Math.sin(a) * .8, rnd(1, .75), rnd(.2, .15) * sz, c(), .6, 0, 2); e.rx = 0; e.wx = 0; e.wy = 3; e.sway = 1; }
        for (let i = 0; i < n * 2; i++) { const a = rnd(6.283), e = piece(P.shard, x, y, z, Math.cos(a) * 1.8, rnd(3, 1), Math.sin(a) * 1.8, rnd(.6, .35), rnd(.07, .04) * sz, 0xffc0c4, 1, 3, 3); e.sy = 1.8; }
        break;
    }
  }
  function ring(x, y, z, o = {}) {
    if (!group) return; const e = rings.live[rings.next]; rings.next = (rings.next + 1) % RINGS;
    e.on = true; e.x = x; e.y = y + .07; e.z = z; e.r0 = o.r0 ?? .3; e.r1 = o.r1 ?? 2; e.life = o.life ?? .4; e.age = 0; e.a = o.alpha ?? .85; e.w = o.w ?? .22; e.fill = !!o.fill; col.setHex(o.color ?? 0xfff3d0); e.r = col.r; e.g = col.g; e.b = col.b;
  }
  function mark(x, y, z, r, w, hex, alpha = 1) {
    if (!group || rings.nOnce >= MARKS) return; const e = rings.once[rings.nOnce++]; e.x = x; e.y = y + .08; e.z = z; e.rad = r; e.w = w; e.a = alpha; col.setHex(hex); e.r = col.r; e.g = col.g; e.b = col.b;
  }
  function blob(k, x, y, z, sx, sy, sz, hex, glow = 0, ry = 0, rx = 0, face = false) {
    const p = P && P[k]; if (!p || p.nOnce >= p.once.length) return; const e = p.once[p.nOnce++]; e.x = x; e.y = y; e.z = z; e.sx = sx; e.sy = sy; e.sz = sz; e.glow = glow; e.ry = ry; e.rx = rx; e.face = face; col.setHex(hex); e.r = col.r; e.g = col.g; e.b = col.b;
  }
  const right = new V3(1, 0, 0), toCam = new V3(0, 0, 1);
  function pips(x, y, z, n, max, s = 1) {
    const gap = (max > 4 ? .3 : .36) * s;
    for (let i = 0; i < max; i++) { const k = (i - (max - 1) / 2) * gap, on = n > i + .01, px = x + right.x * k, py = y + right.y * k, pz = z + right.z * k;
      blob('shard', px, py, pz, .17 * s, .21 * s, .03, 0x2a1c14, 1, 0, 0, true);
      if (on) blob('shard', px + toCam.x * .06, py + toCam.y * .06, pz + toCam.z * .06, .115 * s, .15 * s, .05, n < i + 1 ? 0xffb03a : 0xff5a48, 1, 0, 0, true); }
  }
  function slash(tip, hilt, hex) {
    if (hex !== undefined) tint.setHex(hex);
    if (nS === KEEP) { const o = samples.shift(); samples.push(o); nS--; }
    const s = samples[nS++]; s.a.copy(tip); s.b.copy(hilt); s.age = 0;
  }

  const cut = () => { nS = 0; };   // a new swing starts a new trail

  /* ---------- time and the camera's nudge ---------- */
  let stopT = 0, slowT = 0, slowK = 1, amt = 0; const shakeVec = new V3();
  const stop = s => { stopT = Math.max(stopT, Math.min(.09, s)); };
  function slow(k, s) { slowK = k; slowT = Math.max(slowT, s); }
  function shake(a) { if (!CALM) amt = Math.min(.42, Math.max(amt, a)); }
  function timeScale(dt) {
    if (stopT > 0) { stopT -= dt; return 0; }
    if (slowT > 0) { slowT -= dt; return dt * (slowT < .16 ? slowK + (1 - slowK) * (1 - Math.max(0, slowT) / .16) : slowK); }
    return dt;
  }

  /* ---------- every frame ---------- */
  function drawPool(p, dt, camQ) {
    const { mesh, glow, live, once } = p, M = mesh.instanceMatrix.array, C = mesh.instanceColor.array, G = glow.array; let n = 0;
    for (const o of live) {
      if (!o.on) continue; o.age += dt; if (o.age >= o.life) { o.on = false; continue; }
      const f = Math.max(0, 1 - o.drag * dt); o.vx *= f; o.vz *= f; o.vy = o.vy * (o.drag > 3 ? f : 1) - o.g * dt; if (o.sway && o.vy < -1.1) o.vy = -1.1;
      o.x += (o.vx + (o.sway ? Math.sin(o.age * 6 + o.ry) * o.sway * .4 : 0)) * dt; o.y += o.vy * dt; o.z += o.vz * dt; if (!o.face) { o.rx += o.wx * dt; o.ry += o.wy * dt; }
      const k = o.age / o.life, s = o.s * (o.grow ? (.6 + o.grow * 1.6 * Math.min(1, k * 3)) * Math.sqrt(Math.max(0, 1 - k)) : k < .5 ? 1 : 1 - (k - .5) * 2);
      if (o.face) q.copy(camQ).multiply(qz.setFromAxisAngle(Z, o.rx)); else if (o.streak) { d3.set(o.vx, o.vy, o.vz); if (d3.lengthSq() > .01) q.setFromUnitVectors(UP, d3.normalize()); else q.identity(); } else { eul.set(o.rx, o.ry, 0); q.setFromEuler(eul); }
      m4.compose(p3.set(o.x, o.y, o.z), q, s3.set(o.sx * s, o.sy * s, o.sz * s)); m4.toArray(M, n * 16); C[n * 3] = o.r; C[n * 3 + 1] = o.gr; C[n * 3 + 2] = o.b; G[n] = o.glow; n++;
    }
    for (let i = 0; i < p.nOnce; i++) { const o = once[i];
      if (o.face) q.copy(camQ); else { eul.set(o.rx, o.ry, 0, 'YXZ'); q.setFromEuler(eul); }
      m4.compose(p3.set(o.x, o.y, o.z), q, s3.set(o.sx, o.sy, o.sz)); m4.toArray(M, n * 16); C[n * 3] = o.r; C[n * 3 + 1] = o.g; C[n * 3 + 2] = o.b; G[n] = o.glow; n++; }
    p.nOnce = 0; p.busy = n; mesh.count = n; mesh.visible = n > 0;
    if (n) { up(mesh.instanceMatrix, n * 16); up(mesh.instanceColor, n * 3); up(glow, n); }
  }
  const up = (a, n) => { a.clearUpdateRanges(); a.addUpdateRange(0, n); a.needsUpdate = true; };
  function drawRings(dt) {
    const { mesh, shape, live, once } = rings, M = mesh.instanceMatrix.array, C = mesh.instanceColor.array, S = shape.array; let n = 0;
    const put = (x, y, z, rad, w, a, o) => { m4.makeTranslation(x, y, z); m4.toArray(M, n * 16); C[n * 3] = o.r; C[n * 3 + 1] = o.g; C[n * 3 + 2] = o.b; S[n * 3] = rad; S[n * 3 + 1] = Math.min(rad, w); S[n * 3 + 2] = a; n++; };
    for (const o of live) { if (!o.on) continue; o.age += dt; const k = o.age / o.life; if (k >= 1) { o.on = false; continue; }
      const e = 1 - (1 - k) * (1 - k), r = o.r0 + (o.r1 - o.r0) * e; put(o.x, o.y, o.z, r, o.fill ? r : o.w * (1 - k * .6), o.a * (1 - k * k), o); }
    for (let i = 0; i < rings.nOnce; i++) { const o = once[i]; put(o.x, o.y, o.z, o.rad, o.w, o.a, o); }
    rings.nOnce = 0; mesh.count = n; mesh.visible = n > 0; if (n) { up(mesh.instanceMatrix, n * 16); up(mesh.instanceColor, n * 3); up(shape, n * 3); }
  }
  const cr = (a, b, c, d, u) => .5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (3 * b - a - 3 * c + d) * u * u * u);   // a smooth curve through four places
  function drawTrail(dt) {
    for (let i = 0; i < nS; i++) samples[i].age += dt;
    while (nS && samples[0].age > TLIFE) { const o = samples.shift(); samples.push(o); nS--; }
    trail.visible = nS > 1; if (nS < 2) return;
    const A = trail.geometry.attributes.position.array, C = trail.geometry.attributes.color.array; let v = 0; const S = i => samples[Math.max(0, Math.min(nS - 1, i))];
    const last = (nS - 1) * SUB;
    for (let j = 0; j <= last; j++) { const i = Math.min(nS - 2, Math.floor(j / SUB)), u = j / SUB - i, s0 = S(i - 1), s1 = S(i), s2 = S(i + 1), s3_ = S(i + 2), age = s1.age + (s2.age - s1.age) * u, k = Math.max(0, 1 - age / TLIFE);
      const ax = cr(s0.a.x, s1.a.x, s2.a.x, s3_.a.x, u), ay = cr(s0.a.y, s1.a.y, s2.a.y, s3_.a.y, u), az = cr(s0.a.z, s1.a.z, s2.a.z, s3_.a.z, u), bx = cr(s0.b.x, s1.b.x, s2.b.x, s3_.b.x, u), by = cr(s0.b.y, s1.b.y, s2.b.y, s3_.b.y, u), bz = cr(s0.b.z, s1.b.z, s2.b.z, s3_.b.z, u);
      const th = .25 + .75 * k;   // it thins toward its tail, held at the outer edge
      A[v * 3] = ax; A[v * 3 + 1] = ay; A[v * 3 + 2] = az; A[v * 3 + 3] = ax + (bx - ax) * th; A[v * 3 + 4] = ay + (by - ay) * th; A[v * 3 + 5] = az + (bz - az) * th;
      const e = k * k * (3 - 2 * k), w0 = .85 * e; for (let c = 0; c < 2; c++) { const o = (v + c) * 4, w = c ? .1 : w0; C[o] = tint.r + (1 - tint.r) * w; C[o + 1] = tint.g + (1 - tint.g) * w; C[o + 2] = tint.b + (1 - tint.b) * w; C[o + 3] = c ? .3 * e : Math.min(1, 1.15 * e); } v += 2; }
    trail.geometry.setDrawRange(0, last * 6); trail.geometry.attributes.position.needsUpdate = trail.geometry.attributes.color.needsUpdate = true;
  }
  function update(dt, camera) {
    if (!group) return; t += dt;
    if (camera) { right.set(1, 0, 0).applyQuaternion(camera.quaternion); toCam.set(0, 0, 1).applyQuaternion(camera.quaternion); q2.copy(camera.quaternion); }
    const g = stopT > 0 ? dt * .25 : slowT > 0 ? dt * .6 : dt;   // the bits hang in the air while the world holds
    for (const k in P) drawPool(P[k], g, q2); drawRings(g); drawTrail(g);
    amt = Math.max(0, amt - dt * (amt * 7 + .25)); if (amt > .002) { const a = amt; shakeVec.set(Math.sin(t * 71) * a + Math.sin(t * 113 + 1) * a * .4, Math.sin(t * 89 + 2) * a * .8, Math.cos(t * 67 + 4) * a * .5); } else shakeVec.set(0, 0, 0);
  }
  return { start, update, burst, ring, mark, blob, pips, slash, cut, shake, stop, slow, timeScale, shakeVec, calm: CALM, get group() { return group; }, get stopped() { return stopT > 0; }, get slowed() { return slowT > 0; },
    stats: () => ({ shard: P ? P.shard.busy : 0, puff: P ? P.puff.busy : 0, heart: P ? P.heart.busy : 0, draws: group ? group.children.filter(c => c.visible).length : 0 }) };
})();
