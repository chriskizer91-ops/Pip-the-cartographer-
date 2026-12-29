/* ======================= shared/skyrace.js =======================
   Sky races: a sport for the sky dash (jump, then keep tapping Dash, and Pip flies level). One course in each of five levels.
   A post with a windsock stands on a high ledge he can walk to. Near it the one button says Race: the view turns down the
   course, 3, 2, 1 (a tap skips it), and off he goes through a trail of big rings to the last one, by a place to land.

     SKYRACE.fill(W, host)   shared/play.js, as a level loads: the post, the rings (unseen until they are wanted).
                             host: { cam, eye: where the camera is, hand(): is a finger turning the view or is the camera set to Free?, give }
     SKYRACE.tick(dt, W)     shared/play.js, every frame
     SKYRACE.on / .hold      a race is on / the count before it, when Pip stands still
     SKYRACE.page(still)     shared/hud.js, every frame: whether a parchment covers the view
     SKYRACE.card(id)        levels/game.js: the stars won in a level, for its Atlas card ('' if never flown)

   How it is played, and why:
   - Pip can sink but not climb, so every course goes gently downhill, less than half a metre for each second of flight, for a
     thumb that taps slowly. Tapping steadily he flies quite level, and who dashes late starts low; so the rings still ahead
     float to the height he flies at (lift(): up as far as he can get, down 3 m where the ground leaves room). It is the way he steers and how quickly he taps that make his time.
   - A ring missed costs 3 seconds, and the next one lights up at once. He need not turn back (he may be too low for it by then),
     but if he does, and flies through it, the 3 seconds come off again. The way round is always quicker than any short cut.
   - Touching the ground is no end: he has a second to jump on again. Standing longer, water, leaving the course or fainting
     ends the race with nothing lost. Water, or ground far below the post, brings him back to the post, where Race is offered again;
     anywhere else, and after a finish, Race is offered where he lands, and takes him back up.
   - The view turns itself to the next ring, unless a finger is on it or the camera is set to Free (Options). After a pause, or
     when the phone is turned, time runs slowly for a moment, so that both thumbs can find their places.
   - One star for getting there, two and three for the times in `marks` (measured with a robot whose thumbs are late and a little
     off: tools/tests/play/skyraces.js). 25 coins the first time, 10 for each star after the first, 5 for beating his own best.

   Kept in the journey: sky.<level id>.best (seconds) and sky.<level id>.stars. Nothing in the game needs a race. */
const SKYRACE = (() => {
  const V3 = THREE.Vector3, clamp = (v, a, b) => v < a ? a : v > b ? b : v, sm = x => { x = clamp(x, 0, 1); return x * x * (3 - 2 * x); }, wrap = a => Math.atan2(Math.sin(a), Math.cos(a));
  /* post [x, z] · from [x, z] where he stands to start · land [x, z] good ground by the last ring · marks [two stars, three stars]
     in seconds · rings [x, z, how high his feet fly there]. Every leg is clear of walls, trees and moving things (checked in the test) */
  const COURSES = {
    // out over the creek, home and the lake, then straight at the windmill, close by its yard, round the back, and in over the spring shelf
    'windmill-rise': { post: [75.3, 95.2], from: [76.4, 98], land: [40, 43], marks: [26, 21.3], col: 0,
      rings: [[56, 118.5, 26.8], [43, 141, 26.5], [46, 164, 26.2], [70, 181, 25.9], [98, 187, 25.6], [117, 170, 25.4], [108, 144, 25.2], [102, 121, 25], [109.6, 101.5, 25], [105.8, 77, 24.8], [83, 65, 24.3], [61, 57, 23.8], [46, 45, 23.4]] },
    // from the highlands to the falls under the Great Arch, down over the river and the mill, and out across the lagoon
    'conch-cove-1': { post: [70.6, 81.5], from: [72.4, 84], land: [27, 258], marks: [35, 28.5], col: 0,
      rings: [[92.8, 67.8, 38.9], [101.5, 55, 38.7], [108, 29.5, 38.2], [130, 28, 37.7], [148.5, 51, 37.1], [147, 83, 36.4], [133, 114, 35.8], [120, 150, 35], [134, 182, 34.3], [146, 212, 33.5], [158, 244, 32.6], [132, 262, 31.7], [100, 262, 30.8], [70, 258, 29.8], [38, 258, 28.6]] },
    // past the leaning tower, Willow Isle and the sunken belfry, along the weir's white water, and down on the isle
    'mirrormere': { post: [172.4, 19], from: [174, 21.6], land: [101, 85], marks: [31, 25.5], col: 0,
      rings: [[151, 33, 20.9], [128, 36, 20.6], [106, 57, 20.2], [106, 86, 19.8], [92, 112, 19.4], [86, 138, 19], [66, 154, 18.6], [46, 140, 18.2], [40, 112, 17.8], [36, 82, 17.4], [42, 52, 17], [64, 34, 16.6], [90, 46, 16.2], [100, 72, 15.6]] },
    // out of the mushroom glade, over the falls, down the ravine under the rope bridge, and round a giant to the burnt clearing
    'amberfall': { post: [74.9, 238.7], from: [77.5, 243.6], land: [286, 266], marks: [27, 22.3], col: 1,
      rings: [[83, 211, 30.4], [92, 176, 29.6], [122, 165, 28.8], [154, 163, 28], [188, 162, 27.2], [220, 164, 26.4], [250, 166, 25.7], [280, 172, 25], [305, 197, 24.2], [304, 227, 23.2], [293, 258, 21.5]] },
    // from the crystal gallery over the dark lake, behind the Vault, under the Echo Hall, and back past the giant glowcaps to the Vault's own door
    'lantern-deep': { post: [52.3, 81.4], from: [54.4, 84], land: [126, 80], marks: [24.5, 20.5], col: 0,
      rings: [[74, 68, 22.8], [90, 50, 22.5], [111, 45, 22.2], [133, 45, 21.9], [155, 47.4, 21.5], [177, 58, 21.1], [201, 70, 20.7], [208, 93, 20.2], [197, 117, 19.7], [174, 123, 19.2], [150, 119, 18.6], [131, 107, 17.8], [126, 83, 16.4]] }
  };
  const R0 = 3.9, SLACK = .7, UPTO = 7, DOWN = 3, LASTK = 1.25, PEN = 3, BREATH = 1, COUNT = 2.7, COL = [[0xffa531, 0xfff3d2, 0xff7a2a], [0x35d0c4, 0xf4fffb, 0x1f9fb0]];   // the rings' size (the last is bigger), how far off still counts, seconds for a miss; the highest a ring floats over the post's ledge, and how far below its own place it comes
  const val = k => typeof J !== 'undefined' ? J.val(k) : undefined, SND = (n, o) => { if (typeof SOUND !== 'undefined') SOUND.ev(n, o); };
  const note = k => { if (typeof SOUND === 'undefined' || !SOUND.api) return; const s = [0, 2, 4, 5, 7, 9, 11], r = .6 * Math.pow(2, (s[k % 7] + 12 * Math.floor(k / 7)) / 12); SOUND.api.play('coin', { rate: r, gain: .9 }); };   // the coin's ring, one step up the scale each time
  let C = null, R = null, again = null, was = false;       // the level's course, the race that is on, where Race is offered after one, whether a parchment covered the view

  /* ---------------- the course: rings, and the post ---------------- */
  function plan(W, id, s) {
    const n = s.rings.length, y0 = W.surfAt(s.from[0], s.from[1]), at = s.rings.map(([x, z, y], k) => ({ x, y: y + 1.3, low: y + 1.3, z, nx: 0, nz: 1, r: k === n - 1 ? R0 * LASTK : R0 }));
    at.forEach((q, k) => { const a = k ? at[k - 1] : { x: s.from[0], z: s.from[1] }, b = at[k + 1], u = Math.hypot(q.x - a.x, q.z - a.z); let nx = (q.x - a.x) / u, nz = (q.z - a.z) / u; if (b) { const v = Math.hypot(b.x - q.x, b.z - q.z); nx += (b.x - q.x) / v; nz += (b.z - q.z) / v; } const l = Math.hypot(nx, nz); q.nx = nx / l; q.nz = nz / l; });   // each faces halfway between the way in and the way on
    for (const q of at) { let g = -1e9; for (let z = -5; z <= 5; z += 2.5) for (let x = -5; x <= 5; x += 2.5) g = Math.max(g, W.surfAt(q.x + x, q.z + z)); q.min = Math.min(q.low, Math.max(q.low - DOWN, g + q.r + 1.2)); }   // how far down it may come: clear of the ground all round
    return { ...s, id, W, n, at, y0, yaw: Math.atan2(at[0].x - s.from[0], at[0].z - s.from[1]) };
  }
  function ringGeo(col) {   // a hoop of cut facets in two colours, with four gems on it, so that it is seen to turn
    const P = [], N = [], c = new THREE.Color(), N1 = 24, M = 5, T = .36, l = new V3(.35, .75, .55).normalize(), A = new V3(), B = new V3(), D = new V3(), n = new V3();
    const pt = (i, j) => { const a = i / N1 * 6.28319, b = (j + .5) / M * 6.28319, r = R0 + Math.cos(b) * T; return [Math.cos(a) * r, Math.sin(a) * r, Math.sin(b) * T * 1.25]; };
    const tri = (a, b, d, hex) => { A.fromArray(a); B.fromArray(b).sub(A); D.fromArray(d).sub(A); n.crossVectors(B, D).normalize(); c.set(hex).multiplyScalar(.92 + .34 * n.dot(l)); P.push(...a, ...b, ...d); for (let i = 0; i < 3; i++) N.push(c.r, c.g, c.b); };
    for (let i = 0; i < N1; i++) for (let j = 0; j < M; j++) { const h = col[Math.floor(i / 3) % 2]; tri(pt(i, j), pt(i + 1, j), pt(i + 1, j + 1), h); tri(pt(i, j), pt(i + 1, j + 1), pt(i, j + 1), h); }
    for (let k = 0; k < 4; k++) { const a = k * 1.5708 + .1309 * 1.5 + .19635, u = [Math.cos(a), Math.sin(a)], v = [-u[1], u[0]], O = (r, t, z) => [u[0] * r + v[0] * t, u[1] * r + v[1] * t, z], e = [O(R0 + 1.05, 0, 0), O(R0 - .5, 0, 0)], m = [O(R0 + .1, .62, 0), O(R0 + .1, 0, .62), O(R0 + .1, -.62, 0), O(R0 + .1, 0, -.62)]; for (let i = 0; i < 4; i++) { tri(e[0], m[(i + 1) % 4], m[i], col[2]); tri(e[1], m[i], m[(i + 1) % 4], col[2]); } }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(N, 3)); return g;
  }
  // the next ring is one solid mesh; all the others are one see-through draw, each with how plain it is and how red (a missed one)
  function rings() {
    const geo = ringGeo(COL[C.col]), g2 = geo.clone(), see = new THREE.InstancedBufferAttribute(new Float32Array(C.n * 2), 2); g2.setAttribute('iA', see);
    const m2 = new THREE.MeshBasicMaterial({ vertexColors: true, transparent: true, depthWrite: false }); m2.customProgramCacheKey = () => 'skyring';
    m2.onBeforeCompile = sh => { sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nattribute vec2 iA; varying vec2 vA;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvA = iA;');
      sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec2 vA;').replace('#include <opaque_fragment>', 'outgoingLight = mix(outgoingLight, vec3(1., .3, .22) * (.55 + .6 * outgoingLight.g), vA.y); diffuseColor.a = vA.x;\n#include <opaque_fragment>'); };
    const rest = new THREE.InstancedMesh(g2, m2, C.n), next = new THREE.Mesh(geo, new THREE.MeshBasicMaterial({ vertexColors: true, fog: false })); rest.frustumCulled = false; rest.renderOrder = 6; rest.instanceMatrix.setUsage(THREE.DynamicDrawUsage); see.setUsage(THREE.DynamicDrawUsage);
    next.visible = rest.visible = false; for (const m of [rest, next]) { m.userData.noView = m.userData.noShadow = true; C.W.group.add(m); }
    C.rest = rest; C.next = next; C.see = see; C.a = new Float32Array(C.n); C.pop = new Float32Array(C.n); C.spin = 0;
  }
  /* the post: a pole on a cairn, a striped windsock on a brass swivel, a small hoop to say what it is for, and a string of flags */
  function post() {
    const g = new THREE.Group(), b = new MODELS.B(31), [x, z] = C.post, wood = 0x9a6334, lam = o => new THREE.MeshLambertMaterial({ vertexColors: true, flatShading: true, ...o }), rock = (n, lc) => n.y > .5 ? 0x9fb35a : lc && lc.y > .1 ? 0xc8bda6 : 0xa79a86;
    for (const [dx, dz, r, h] of [[0, 0, .62, .3], [.55, .3, .4, .2], [-.5, .36, .44, .18], [.12, -.58, .42, .2], [-.42, -.36, .34, .14]]) b.add(new THREE.IcosahedronGeometry(r, 0), 0xb4a892, { pos: [dx, h * .5, dz], scl: [1, .72, 1], rot: [dx * 3, dz * 5, .3], shade: (c, n, lc) => rock(n, lc), vary: .12 });
    b.beam([0, 0, 0], [0, 4.9, 0], .13, .09, 6, wood, { vary: .14 }); for (const y of [1.15, 2.95, 4.55]) b.add(new THREE.CylinderGeometry(.17, .17, .16, 6), 0xf2c14a, { pos: [0, y, 0], vary: .1 }); b.add(new THREE.OctahedronGeometry(.2), 0xf2c14a, { pos: [0, 5.08, 0], vary: .16 });
    b.add(new THREE.TorusGeometry(.62, .1, 4, 12), COL[C.col][0], { pos: [0, 2.05, .02], vary: .22 });                     // the little hoop
    const f = [0xf07820, 0xfff1cf, 0x2f9c8c, 0xd8402e, 0xf2c14a]; for (const s of [-1, 1]) for (let i = 0; i < 5; i++) { const t = (i + .5) / 5, px = s * t * 1.75, py = 4.4 - t * 3.2 - Math.sin(t * 3.14) * .28; b.add(new THREE.ConeGeometry(.2, .46, 3), f[(i + (s > 0 ? 2 : 0)) % 5], { pos: [px, py - .22, 0], rot: [Math.PI, 0, 0], scl: [1, 1, .3], vary: .1 }); }
    for (const s of [-1, 1]) { b.beam([0, 4.4, 0], [s * 1.8, 1.15, 0], .02, .02, 3, 0x5d4024); b.beam([s * 1.8, -.2, 0], [s * 1.8, 1.25, 0], .06, .05, 5, wood); }
    const mast = b.mesh(lam()), sock = [0, 1].map(k => { const q = new MODELS.B(40 + k); for (let i = 0; i < 3; i++) { const j = k * 3 + i, r0 = .46 - j * .052, r1 = r0 - .052; q.add(new THREE.CylinderGeometry(r1, r0, .5, 8, 1, true), j % 2 ? 0xfff1cf : 0xf07820, { pos: [i * .5 + .25, 0, 0], rot: [0, 0, -Math.PI / 2], vary: .1 }); } return q.mesh(lam({ side: THREE.DoubleSide })); });
    sock[0].position.set(.14, 4.62, 0); sock[1].position.x = 1.5; const turn = new THREE.Group(); turn.add(sock[0]); sock[0].add(sock[1]); g.add(mast, turn);
    g.position.set(x, C.W.surfAt(x, z), z); { const fx = Math.sin(C.yaw), fz = Math.cos(C.yaw), s = Math.sign((x - C.from[0]) * fz - (z - C.from[1]) * fx) || 1; mast.rotation.y = C.yaw + s * .85; C.wind = C.yaw - Math.PI / 2 + s * .75; }   // (the wind blows down the course and a little outward, so nothing hangs in his way)
    g.traverse(o => { o.userData.noView = true; }); C.W.group.add(g); LOOK.dress(g); (C.W.cull ||= []).push(g); C.W.solids.push([x, z, .16]);
    C.mast = { g, turn, sock };
  }
  function sway(t) { const { turn, sock } = C.mast, k = FX.calm ? 0 : 1; turn.rotation.y = C.wind + k * (Math.sin(t * .5) * .3 + Math.sin(t * 1.3) * .1); sock[0].rotation.z = -.2 + k * Math.sin(t * 2.3) * .09; sock[1].rotation.z = -.16 + k * Math.sin(t * 2.3 - 1) * .15; sock[1].rotation.y = k * Math.sin(t * 1.9) * .16; }

  function fill(W, host) {
    if (R) stop(); C = R = again = null; const s = COURSES[W.id]; if (!s || typeof MODELS === 'undefined' || typeof document === 'undefined') return;
    if (W.layers) { const y = W.py; W.py = 1e3; W.layers(W); C = plan(W, W.id, s); W.py = C.y0; C.py = W.surfAt(...s.post); W.py = y; W.layers(W); } else C = plan(W, W.id, s);   // (the post may stand on a walkway: the top floor there)
    C.host = host; C.t = 0; rings(); post(); if (C.py !== undefined) C.mast.g.position.y = C.py; const y = C.mast.g.position.y;
    // Race, by the post (as far as the spot he is brought back to), and for a while where a race has ended. Worked by the button
    // alone: a swing of the sword starts nothing, and (quiet) is not drawn toward them either
    const [px, pz] = s.post; (W.hits ||= []).push({ x: px, y: y + .01, z: pz, r: Math.max(3.4, Math.hypot(px - s.from[0], pz - s.from[1]) + 1), dy: 1e-9, label: 'Race', quiet: true, sky: 'post', get off() { return !!R || hers(W); }, hit: () => begin(W) },
      { get x() { return again ? again.x : 0; }, get y() { return W.py + .01; }, get z() { return again ? again.z : 0; }, r: 7, dy: 1e-9, label: 'Race', quiet: true, sky: 'again', get off() { return !!R || !again || again.y === null || hers(W); }, hit: () => begin(W) });
  }
  // Callisto's own race is on: then this one waits
  const hers = W => { for (const n of W.npcs || []) if (n.race && n.race()) return true; return false; };

  // the rings still ahead float up or down to the height he flies at, gently (not while he stands, or is on his way up); without a race they go back
  function lift(dt, W) {
    const fly = W.air && (W.dashT > 0 || W.vy <= 0); if (R && !R.end && (R.t < 0 || !fly)) return;
    for (let k = 0; k < C.n; k++) { const q = C.at[k]; if (R && k < R.next && k !== R.miss) continue; const to = R && !R.end ? clamp(W.py + .8, q.min, Math.max(q.low, C.y0 + UPTO)) : q.low; q.y += clamp((to - q.y) * 2.5, -5, 5) * dt; }
  }

  /* ---------------- how the rings look ---------------- */
  const m4 = new THREE.Matrix4(), q4 = new THREE.Quaternion(), qz = new THREE.Quaternion(), UP = new V3(0, 1, 0), FWD = new V3(0, 0, 1), v1 = new V3(), sc = new V3();
  function draw(dt, W) {
    const p = W.pip.position, near = !R && Math.hypot(p.x - C.post[0], p.z - C.post[1]) < 13 && Math.abs(W.py - C.y0) < 4 && !hers(W); if (!R && !near && !C.rest.visible) return; let any = false; C.spin += FX.calm ? 0 : dt * .55;
    for (let k = 0; k < C.n; k++) { const q = C.at[k]; let want = 0;
      if (R && !R.end) want = k === R.next ? 1 : k === R.miss ? .5 : k === R.next + 1 ? .5 : k > R.next ? .1 : 0; else if (near) want = k === 0 ? .8 : k === 1 ? .32 : .06;
      const solid = R && !R.end && k === R.next && C.a[k] > .9; C.a[k] += (want - C.a[k]) * Math.min(1, dt * (want > C.a[k] ? 7 : 5)); let a = C.a[k], s = q.r / R0;
      if (C.pop[k] > 0) { C.pop[k] = Math.max(0, C.pop[k] - dt / .4); const e = 1 - C.pop[k]; a = .95 * C.pop[k]; if (!FX.calm) s *= 1 + .35 * sm(e); }
      q4.setFromAxisAngle(UP, Math.atan2(q.nx, q.nz)).multiply(qz.setFromAxisAngle(FWD, C.spin + k * .4)); if (solid && !FX.calm) s *= 1 + .03 * Math.sin(C.t * 5);
      m4.compose(v1.set(q.x, q.y, q.z), q4, sc.setScalar(s)); if (R && k === R.next) { C.next.matrixAutoUpdate = false; C.next.matrix.copy(m4); C.next.matrixWorldNeedsUpdate = true; if (solid) a = 0; C.next.visible = solid; }
      C.rest.setMatrixAt(k, m4); if (a > 0) a *= clamp((C.host.eye.distanceTo(v1) - 8) / 9, 0, 1); C.see.array[k * 2] = a; C.see.array[k * 2 + 1] = R && k === R.miss ? 1 : 0; if (C.a[k] > .01 || C.pop[k] > 0) any = true; }
    if (!R || R.end) C.next.visible = false; C.rest.visible = any; if (any) { C.rest.instanceMatrix.needsUpdate = true; C.see.needsUpdate = true; }
  }

  /* ---------------- on the screen ---------------- */
  const STAR = 'M12 1.6l3.1 6.7 7.3.9-5.4 5 1.4 7.2L12 17.8l-6.4 3.6L7 14.2l-5.4-5 7.3-.9z', star = (on, big) => `<svg viewBox="-1 -1 26 26" width="${big}" height="${big}" aria-hidden="true" class="${on ? 'on' : ''}"><path d="${STAR}" fill="${on ? '#f2b632' : '#d9c495'}" stroke="#2b1b0e" stroke-width="1.8" stroke-linejoin="round"/>${on ? '<path d="M12 1.6l3.1 6.7L12 12.6 8.9 8.3zM1.6 9.2l7.3-.9L12 12.6 7 14.2zM5.6 21.4L7 14.2l5-1.6v5.2z" fill="#ffe08a"/>' : ''}</svg>`;
  const stars = (n, big = 18) => [1, 2, 3].map(k => star(k <= n, big)).join('');
  const secs = t => (Math.round(t * 10) / 10).toFixed(1);
  let ui = null;
  function screen() {
    if (ui) return ui; const root = document.getElementById('pipHud') || document.body, css = document.createElement('style'), el = (id, html, cls = '') => { const d = document.createElement('div'); d.id = id; d.className = cls; d.innerHTML = html; root.append(d); return d; };
    css.textContent = `#pipHud.racing #pipGoal,#pipHud.racing #promptBtn{opacity:0!important;visibility:hidden}
#skyClock{position:absolute;left:50%;top:calc(8px + var(--st));width:118px;margin-left:-59px;height:62px;text-align:center;opacity:0;transition:opacity .3s;font-variant-numeric:tabular-nums}#skyClock.on{opacity:1}
#skyClock b{display:block;font-size:30px;line-height:35px;font-weight:600;padding-top:3px}#skyClock span{display:flex;align-items:center;justify-content:center;gap:5px;font-size:17px;line-height:20px;font-weight:600;color:#6b4a2b}
#skyClock span::before{content:'';width:9px;height:9px;border-radius:50%;border:3.5px solid #e9741f}#skyClock i{position:absolute;left:0;right:0;top:calc(100% + 1px);font-style:normal;font-size:25px;font-weight:600;color:#ff6a4d;-webkit-text-stroke:5px #2b1b0e;paint-order:stroke fill;opacity:0;transition:opacity .25s}#skyClock i.on{opacity:1}
#skyClock svg{position:absolute;top:8px;width:20px;height:26px;opacity:0;transition:opacity .15s}#skyClock svg.on{opacity:1}#skyClock .l{left:-25px}#skyClock .r{right:-25px}
#skyBig{position:absolute;left:0;right:0;top:25%;text-align:center;pointer-events:none;font:400 120px/1 'IM Fell English SC',Georgia,serif;color:#fff4dc;-webkit-text-stroke:3px #2b1b0e;paint-order:stroke fill;text-shadow:0 6px 0 #2b1b0e88;opacity:0}#skyTip{position:absolute;left:50%;top:calc(86px + var(--st));transform:translateX(-50%);width:max-content;max-width:86vw;padding:9px 20px 10px;font-size:19px;font-weight:600;text-align:center;opacity:0;transition:opacity .25s}#skyTip.on{opacity:1}
#skyEnd{position:absolute;left:50%;top:calc(14vh + var(--st));width:210px;margin-left:-105px;padding:16px 14px 15px;text-align:center;opacity:0;transform:translateY(-10px);transition:opacity .3s,transform .3s;pointer-events:none;font-variant-numeric:tabular-nums}#skyEnd.on{opacity:1;transform:none}
#skyEnd .st{display:flex;justify-content:center;gap:4px}#skyEnd .st svg:nth-child(2){margin-top:-7px}#skyEnd b{display:block;font-size:42px;line-height:48px;font-weight:600}#skyEnd p{margin:0;font-size:18px;line-height:25px;font-weight:500;color:#4a3018}#skyEnd p.nb{color:#b04a10;font-weight:600}
@media (orientation:landscape){#skyTip{top:auto;bottom:17%}}
@media (max-height:520px){#skyClock{left:31%}#skyBig{top:12%}#skyEnd{top:calc(8px + var(--st))}}`; document.head.append(css);
    const T = typeof HUD !== 'undefined' ? HUD.torn : () => 'none', arrow = f => `<svg class="${f < 0 ? 'l' : 'r'}" viewBox="0 0 20 26" aria-hidden="true"><path d="${f < 0 ? 'M17 2v22L2 13z' : 'M3 2v22l15-11z'}" fill="#e9741f" stroke="#2b1b0e" stroke-width="2.6" stroke-linejoin="round"/></svg>`;
    const clock = el('skyClock', `${arrow(-1)}${arrow(1)}<b>0.0</b><span></span><i>+3</i>`, 'parch'), end = el('skyEnd', '', 'parch'), tip = el('skyTip', '', 'parch'); clock.style.setProperty('--torn', T(51, 9, 5)); end.style.setProperty('--torn', T(53, 14, 12, 4)); tip.style.setProperty('--torn', T(55, 12, 3)); end.setAttribute('role', 'status');
    // a tap skips the count: anywhere but on the stick and the map. (The same tap still does what the button under it does, so Jump is a flying start)
    addEventListener('pointerdown', e => { if (R && R.t < 0 && R.t > -COUNT + .35 && !e.target.closest?.('.pip-stick,#gMap,.gLayer')) go(); }, true);
    addEventListener('keydown', e => { if (R && R.t < 0 && R.t > -COUNT + .35 && !e.repeat && /^( |Enter|e|j|k|l)$/i.test(e.key)) go(); }, true);
    document.addEventListener('visibilitychange', () => { if (!document.hidden) breath(); }); let wide = innerWidth > innerHeight; addEventListener('resize', () => { const w = innerWidth > innerHeight; if (w !== wide) { wide = w; breath(); } });
    return ui = { root, clock, b: clock.querySelector('b'), n: clock.querySelector('span'), pen: clock.querySelector('i'), l: clock.querySelector('.l'), r: clock.querySelector('.r'), end, tip, big: el('skyBig', ''), shown: '', side: 0, penT: 0, endT: 0 };
  }
  function big(text, hold) { const e = ui.big; e.textContent = text; e.style.fontSize = Math.round(Math.min(150, innerWidth * .3 + 30, innerHeight * .34)) + 'px'; e.getAnimations?.().forEach(a => a.cancel());
    e.animate?.(FX.calm ? [{ opacity: 1 }, { opacity: 1, offset: .8 }, { opacity: 0 }] : [{ opacity: 0, transform: 'scale(1.7)' }, { opacity: 1, transform: 'scale(1)', offset: .22 }, { opacity: 1, transform: 'scale(1)', offset: .7 }, { opacity: 0, transform: 'scale(.9)' }], { duration: hold * 1000, easing: 'ease-out' }); }
  const count = () => { ui.n.textContent = R.got + '/' + C.n; };
  function late(text, on) { ui.pen.textContent = text; ui.pen.style.color = on ? '#ff6a4d' : '#8fe0a0'; ui.pen.classList.add('on'); ui.penT = 1.1; }
  // which way the next ring is, when it is not in the picture: an arrow beside the clock
  function side(v) { if (v === ui.side) return; ui.side = v; ui.l.classList.toggle('on', v < 0); ui.r.classList.toggle('on', v > 0); }
  // time runs slowly for a moment after a pause, so both thumbs can find their places again
  const breath = () => { if (R && R.t >= 0 && !R.end) FX.slow(.22, 1.1); };
  function page(still) { if (was && !still) breath(); was = still; }

  /* ---------------- the race ---------------- */
  // back to the post with the usual blink (nothing is said). up: walkways over the ground are judged by the ledge's own height
  function home(W, pop) { const o = pop || (W.pop = { t: 0, why: 'race', moved: false }); o.to = { x: C.from[0], y: C.y0, z: C.from[1] }; o.__up = true; C.back = o; W.target = W.knock = null; W.lastSafe = { x: C.from[0], y: C.y0, z: C.from[1] }; W.safeLog.length = 0; }
  function begin(W) {
    if (R || !C || C.W !== W || hers(W)) return; screen(); const p = W.pip.position; again = null; hideEnd();
    R = { t: -COUNT, next: 0, got: 0, miss: -1, pen: 0, ground: 0, end: false, digit: 4, x: p.x, z: p.z, px: p.x, py: W.py, pz: p.z, skip: 0, tip: null };
    if (Math.hypot(p.x - C.from[0], p.z - C.from[1]) > 7 || Math.abs(W.py - C.y0) > 1.5) home(W);
    ui.root.classList.add('racing'); ui.b.textContent = ui.shown = '0.0'; count(); ui.clock.classList.add('on'); side(0);
    for (const q of C.at) q.y = q.low; ui.tip.textContent = 'Jump, then keep tapping Dash!'; tell(!val('sky.any')); W.target = null;
  }
  // how it is done: during the count and until his first dash in the air, before his first finish anywhere; later only if he stands there and does not jump
  const tell = on => { if (R.tip !== on) { R.tip = on; ui.tip.classList.toggle('on', on); ui.root.classList.toggle('tell', on); } };
  function go() { R.t = 0; R.skip = .3; big('Go!', .8); SND('swing'); const W = C.W; W.lastSafe = { x: C.from[0], y: C.y0, z: C.from[1] }; W.safeLog.length = 0; }
  function stop() { if (ui) { ui.root.classList.remove('racing', 'tell'); ui.clock.classList.remove('on'); ui.tip.classList.remove('on'); ui.pen.classList.remove('on'); side(0); ui.big.getAnimations?.().forEach(a => a.cancel()); } C.W.openView = true; R = null; }   // (openView: the view tilts back to its usual height as he walks: shared/play.js)
  const hideEnd = () => { if (ui) { ui.end.classList.remove('on'); ui.endT = 0; } };
  // over without a finish: nothing lost, and Race is offered again where he stands (at the post, if he was brought back)
  function over(W, where) { C.last = null; if (R.t > 0) SND('sign', { gain: .7 }); stop(); if (where) again = { x: 0, y: null, z: 0, t: 25 }; }
  function finish(W) {
    const t = Math.round((R.t + R.pen) * 10) / 10, k = 'sky.' + C.id, best = val(k + '.best'), had = val(k + '.stars') || 0, n = t <= C.marks[1] ? 3 : t <= C.marks[0] ? 2 : 1, first = !had, nb = !first && best !== undefined && t < best - .04;
    let coins = first ? 25 : nb ? 5 : 0; coins += 10 * Math.max(0, n - Math.max(1, had));
    if (typeof J !== 'undefined') { if (first || nb) J.put(k + '.best', t); if (n > had) J.put(k + '.stars', n); if (!val('sky.any')) J.put('sky.any', 1); }
    C.last = { t, stars: n, coins, missed: Math.round(R.pen / PEN) }; if (coins) { W.coins += coins - 1; C.host.give('coin'); } if (typeof J !== 'undefined') J.flush();
    SND('find', { k: 'coins25' }); FX.burst('star', W.pip.position.x, W.py + 1.3, W.pip.position.z, { n: 26, power: 2 }); const bt = first || nb ? t : best, aim = n >= 3 || had >= 3 ? null : C.marks[Math.max(n, had) === 1 ? 0 : 1];
    ui.end.innerHTML = `<div class="st">${stars(n, 50)}</div><b>${secs(t)}</b>${nb ? '<p class="nb">New best!</p>' : first ? '' : `<p>Best ${secs(bt)}</p>`}${aim ? `<p>To beat ${secs(aim)}</p>` : ''}`; ui.end.classList.add('on'); ui.endT = 4.6;
    stop(); const [x, z] = C.land; again = { x: 0, y: null, z: 0, t: 25 }; W.lastSafe = { x, y: W.surfAt(x, z), z }; W.safeLog.length = 0; W.exitCool = Math.max(W.exitCool || 0, 3); W.grace = Math.max(W.grace || 0, 6); C.cheer = n > had || nb ? 3 : 0;   // (grace: no foe starts on him while he reads how it went. A splash after the last ring sets him down by it, not back at the post)
  }
  function through(W, k) {
    const q = C.at[k]; C.pop[k] = 1; FX.burst('star', W.pip.position.x, W.py + 1.3, W.pip.position.z, { n: 12, power: 1.3 }); FX.burst('spark', q.x, q.y, q.z, { n: 6, power: .8 }); note(R.got); R.got++;
    if (k === R.miss) { R.miss = -1; R.pen -= PEN; late('−3', false); } else { R.next = k + 1; R.miss = -1; } count(); if (R.next >= C.n) finish(W);
  }
  function tick(dt, W) {
    if (!C || C.W !== W) return; C.t += dt; const p = W.pip.position, cam = C.host.cam;
    { const d = Math.hypot(p.x - C.post[0], p.z - C.post[1]); C.mast.g.userData.must = d < 45 && !(R && R.got); if (d < 100) sway(C.t); }     // (from close by it is always drawn, however full the picture is: shared/play.js)
    // brought back to the post: he looks down the course
    if (C.back) { if (W.pop !== C.back) C.back = null; else if (W.pop.moved) { C.back = null; W.pip.rotation.y = C.yaw; cam.yaw = C.yaw + Math.PI; if (R) { R.x = C.from[0]; R.z = C.from[1]; } } }
    if (ui) { if (ui.penT > 0 && (ui.penT -= dt) <= 0) ui.pen.classList.remove('on'); if (ui.endT > 0 && (ui.endT -= dt) <= 0) hideEnd(); }
    if (again && !W.pop) { if (again.y === null) { if (!W.air) { again.x = p.x; again.z = p.z; again.y = W.py; } } else if ((again.t -= dt) <= 0 || Math.hypot(p.x - again.x, p.z - again.z) > 16) again = null; }
    if (C.cheer > 0) { C.cheer -= dt; if (!W.air && !W.pop && !W.pip.userData.act && W.gait !== undefined && Math.hypot(W.vel.x, W.vel.z) < .4) { C.cheer = 0; MODELS.pipPlay(W.pip, 'victory'); } }
    if (R) R.t < 0 ? ready(dt, W, p, cam) : fly(dt, W, p, cam); if (C.rest && (R || C.rest.visible)) lift(dt, W);
    if (C.rest) draw(dt, W);
  }
  function ready(dt, W, p, cam) {
    W.grace = Math.max(W.grace || 0, .6);                                                        // (no foe begins on him while he waits)
    if (W.leaving || W.respawn !== undefined || hers(W)) { over(W, false); return; } if (W.pop) return;
    R.t += dt; const k = sm((R.t + COUNT) / .45); p.x = R.x + (C.from[0] - R.x) * k; p.z = R.z + (C.from[1] - R.z) * k; W.vel.set(0, 0, 0); W.dashT = 0; W.target = null; W.knock = null;
    W.pip.rotation.y += wrap(C.yaw - W.pip.rotation.y) * Math.min(1, dt * 8); cam.yaw += wrap(C.yaw + Math.PI - cam.yaw) * Math.min(1, dt * 4); cam.pitch += ((innerWidth > innerHeight ? .24 : .27) - cam.pitch) * Math.min(1, dt * 3);
    const c = Math.ceil(-R.t / .72); if (c < R.digit && c <= 3 && c > 0) { R.digit = c; big(String(c), .7); SND('sign'); } if (R.t >= 0) go();
  }
  function fly(dt, W, p, cam) {
    if (R.skip > 0) { R.skip -= dt; W.target = null; }
    if (W.pop) { home(W, W.pop); over(W, false); return; }                                    // water, or a long fall: back at the post
    if (W.leaving || W.respawn !== undefined || hers(W) || (typeof HUD !== 'undefined' && HUD.busy())) { over(W, false); return; }
    R.t += dt; W.grace = Math.max(W.grace || 0, .6); const x = p.x, y = W.py, z = p.z;
    // through a ring? the way he came since the last picture is held against each ring's own plane, so no speed slips through
    for (let k = R.miss >= 0 ? R.miss : R.next; R && k < Math.min(C.n, R.next + 3); k = k < R.next ? R.next : k + 1) { const q = C.at[k], a = (R.px - q.x) * q.nx + (R.pz - q.z) * q.nz, b = (x - q.x) * q.nx + (z - q.z) * q.nz; if (a * b > 0 || a === b) continue;
      const t = a / (a - b), hx = R.px + (x - R.px) * t - q.x, hz = R.pz + (z - R.pz) * t - q.z, dy = R.py + (y - R.py) * t + 1.3 - q.y, off = Math.hypot(hx * q.nz - hz * q.nx, dy);
      if (off <= q.r + SLACK) { if (k > R.next) { R.pen += PEN * (k - R.next); late('+' + PEN * (k - R.next), true); } through(W, k); break; }
      // flown past it: 3 seconds, and on to the next. Past the last one, near enough, is a finish too
      if (k === R.next && a < 0 && off < 30) { if (k === C.n - 1) { if (off < 15) { R.pen += PEN; R.next++; late('+3', true); finish(W); } } else { R.pen += PEN; R.miss = k; R.next++; late('+3', true); SND('clink', { gain: .5 }); } break; } }
    if (!R) return; R.px = x; R.py = y; R.pz = z;
    // on the ground: free to stand at the post for a while; anywhere else, a second to jump on again
    const start = R.got === 0 && Math.hypot(x - C.from[0], z - C.from[1]) < 13 && Math.abs(y - C.y0) < 3; R.ground = W.air ? 0 : R.ground + dt;
    tell(!R.got && (W.air ? !!R.tip && !(W.skyN > 0) : !!R.tip || (start && R.t > 2.5)));
    if (start ? R.t > 15 && !W.air : R.ground > BREATH) { if (C.y0 - y > 6) { home(W); over(W, false); } else over(W, !start); return; }
    const q = C.at[R.next], o = R.next ? C.at[R.next - 1] : null, ox = o ? o.x : C.from[0], oz = o ? o.z : C.from[1], ex = q.x - ox, ez = q.z - oz, s = clamp(((x - ox) * ex + (z - oz) * ez) / (ex * ex + ez * ez), 0, 1);
    if (Math.hypot(x - ox - ex * s, z - oz - ez * s) > 42 || R.t > 120) { over(W, true); return; }
    // the clock, ten times a second; the view, gently round to the next ring and, close to it, the one after (quicker on
    // an upright phone, whose picture is narrow: the next ring is out of it for half a second at most)
    const now = Math.floor((R.t + R.pen) * 10); if (now !== R.now) { R.now = now; ui.b.textContent = (now / 10).toFixed(1); }
    const n = C.at[R.next + 1], d = Math.hypot(q.x - x, q.z - z), tall = innerWidth < innerHeight, f = n ? tall ? .75 * sm((28 - d) / 28) : sm((24 - d) / 24) : 0, tx = q.x + (n ? (n.x - q.x) * f : 0) - x, tz = q.z + (n ? (n.z - q.z) * f : 0) - z, to = Math.atan2(-tx, -tz);
    if (d > 2.5 || n) { const e = wrap(to - cam.yaw); if (!C.host.hand()) cam.yaw += (tall ? clamp(e * 6, -3.6, 3.6) : clamp(e * 4, -3, 3)) * dt; const w = wrap(Math.atan2(-(q.x - x), -(q.z - z)) - cam.yaw); side(Math.abs(w) > (tall ? .3 : .62) && d > 6 ? (w > 0 ? -1 : 1) : 0); }
  }
  const card = id => { const n = val('sky.' + id + '.stars'); return n ? stars(n, 19) : ''; };
  if (typeof window !== 'undefined') window.SKY_TEST = { COURSES, get C() { return C; }, get R() { return R; }, get again() { return again; }, get ui() { return ui; }, begin, go, R0, SLACK };
  return { fill, tick, page, card, get on() { return !!R; }, get hold() { return !!R && R.t < 0; } };
})();
