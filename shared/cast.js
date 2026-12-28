/* ======================= shared/cast.js =======================
   Newcomers and new things from Christopher's own libraries:

     CAST.makeCallisto()  CAST.makeEuropa()   the hare ranger and the fox weaver, the same shape as every other character:
                                              root.userData = { tris, anim(root, t, moving, dt), play(name), setFlash }
     CAST.BLADES                              the blades Pip can carry: [{ k, name, price, power, reach, speed, tint, make, line }]
     CAST.setBlade(pip, k)                    puts one in his paw
     CAST.scarf(pip, key)                     dyes his scarf (CAST.DYES; the choice is kept in the journey)
     CAST.place(L, …), CAST.finish(L, F)      puts the two of them, Callisto's race, Europa's dyes and the ruins in a level
     CAST.enter(W, cam)                       once a level has loaded: Pip wears the scarf he chose (cam: play.js's view settings)

   The models' data is in src/extra/<group>.json (made by tools/cast/), and a level page carries the groups its level.js
   names in  cast: ['hare', 'fox', 'ruins_rise']  (the blades are on every page). */
const CAST = (() => {
  const V3 = THREE.Vector3, { clamp, lerp } = THREE.MathUtils, sm = x => { x = clamp(x, 0, 1); return x * x * (3 - 2 * x); };
  const data = k => { const v = window.__TEX && window.__TEX[k]; if (v === undefined) throw new Error("This page has no '" + k + "'. Add its group (" + k.split('_')[0] + ") to cast: [...] in the level's level.js."); return v; };
  const has = k => !!(window.__TEX && window.__TEX[k] !== undefined);

  /* ---------- reading the packed models (tools/cast/bake.py: squeeze) ---------- */
  // a small unpacker for deflated data, run once as a model is first made
  const LB = [3, 4, 5, 6, 7, 8, 9, 10, 11, 13, 15, 17, 19, 23, 27, 31, 35, 43, 51, 59, 67, 83, 99, 115, 131, 163, 195, 227, 258], LX = [0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 2, 2, 2, 2, 3, 3, 3, 3, 4, 4, 4, 4, 5, 5, 5, 5, 0];
  const DB = [1, 2, 3, 4, 5, 7, 9, 13, 17, 25, 33, 49, 65, 97, 129, 193, 257, 385, 513, 769, 1025, 1537, 2049, 3073, 4097, 6145, 8193, 12289, 16385, 24577], DX = [0, 0, 0, 0, 1, 1, 2, 2, 3, 3, 4, 4, 5, 5, 6, 6, 7, 7, 8, 8, 9, 9, 10, 10, 11, 11, 12, 12, 13, 13];
  function huff(lens) { const n = new Uint16Array(16), sym = new Uint16Array(lens.length), off = new Uint16Array(17); for (const l of lens) if (l) n[l]++; for (let i = 1; i < 16; i++) off[i + 1] = off[i] + n[i]; lens.forEach((l, s) => { if (l) sym[off[l]++] = s; }); return { n, sym }; }
  function inflate(b64, size) {
    const s = atob(b64), a = new Uint8Array(s.length); for (let i = 0; i < s.length; i++) a[i] = s.charCodeAt(i);
    const out = new Uint8Array(size); let o = 0, p = 0, hold = 0, cnt = 0;
    const bits = n => { while (cnt < n) { hold |= a[p++] << cnt; cnt += 8; } const v = hold & ((1 << n) - 1); hold >>>= n; cnt -= n; return v; };
    const code = h => { let c = 0, first = 0, at = 0; for (let l = 1; l < 16; l++) { c |= bits(1); const k = h.n[l]; if (c - k < first) return h.sym[at + c - first]; at += k; first = first + k << 1; c <<= 1; } throw new Error('bad model data'); };
    for (let last = 0; !last;) {
      last = bits(1); const kind = bits(2);
      if (kind === 0) { hold = cnt = 0; const n = a[p] | a[p + 1] << 8; p += 4; out.set(a.subarray(p, p + n), o); o += n; p += n; continue; }
      let hl, hd;
      if (kind === 1) { hl = huff(Array.from({ length: 288 }, (_, i) => i < 144 ? 8 : i < 256 ? 9 : i < 280 ? 7 : 8)); hd = huff(new Array(30).fill(5)); }
      else { const nl = bits(5) + 257, nd = bits(5) + 1, nc = bits(4) + 4, cl = new Array(19).fill(0); [16, 17, 18, 0, 8, 7, 9, 6, 10, 5, 11, 4, 12, 3, 13, 2, 14, 1, 15].slice(0, nc).forEach(i => cl[i] = bits(3));
        const hc = huff(cl), ls = []; while (ls.length < nl + nd) { const c = code(hc); if (c < 16) ls.push(c); else { const v = c === 16 ? ls[ls.length - 1] : 0, r = c === 16 ? 3 + bits(2) : c === 17 ? 3 + bits(3) : 11 + bits(7); for (let i = 0; i < r; i++) ls.push(v); } }
        hl = huff(ls.slice(0, nl)); hd = huff(ls.slice(nl)); }
      for (;;) { const c = code(hl); if (c < 256) out[o++] = c; else if (c === 256) break; else { const n = LB[c - 257] + bits(LX[c - 257]), d = code(hd), back = DB[d] + bits(DX[d]); for (let i = 0; i < n; i++, o++) out[o] = out[o - back]; } }
    }
    return out;
  }
  // columns of whole numbers, each stored as differences: spec = [[rows, columns], …]
  function columns(b64, spec) {
    const raw = inflate(b64, spec.reduce((a, [r, c]) => a + r * c * 2, 0)); let o = 0;
    return spec.map(([r, c]) => { const v = new Uint16Array(r * c); for (let k = 0; k < c; k++) { let x = 0; for (let i = 0; i < r; i++) { x = x + raw[o + i] + (raw[o + r + i] << 8) & 65535; v[i * c + k] = x; } o += r * 2; } return v; });
  }
  function picture(k) {
    const t = new THREE.TextureLoader().load(data(k)); t.flipY = false; t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.ClampToEdgeWrapping;
    t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.anisotropy = 4; return t;
  }

  /* ---------- the painted look: mostly the paint itself, lightly lit, flat facets (the same recipe as Pip's own baked model) ---------- */
  function paintMat(map, o = {}) {
    const m = new THREE.MeshLambertMaterial({ map, flatShading: true });
    m.userData.u = { uFlash: { value: 0 }, uLit: { value: o.lit ?? .34 }, uGain: { value: o.gain ?? 1 }, uBlink: { value: 0 }, uEye: { value: new THREE.Vector4(...(o.eye || [0, -9, 1, 1])) }, uLid: { value: new THREE.Color(o.lid ?? 0) } };
    m.onBeforeCompile = sh => {
      Object.assign(sh.uniforms, m.userData.u);
      sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vRest;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvRest = position;');
      sh.fragmentShader = sh.fragmentShader
        .replace('#include <common>', '#include <common>\nvarying vec3 vRest; uniform float uFlash, uLit, uGain, uBlink; uniform vec4 uEye; uniform vec3 uLid;')
        // a blink: the lids come down over the painted eyes (an oval round each, found on the model's rest shape)
        .replace('#include <map_fragment>', `#include <map_fragment>
diffuseColor.rgb *= uGain;
if (uBlink > .01 && vRest.z > 0.) { vec2 e = (vec2(abs(vRest.x), vRest.y) - uEye.xy) / uEye.zw; float r = dot(e, e);
  if (r < 1. && e.y > 1. - 2. * uBlink) diffuseColor.rgb = mix(uLid, uLid * .35, smoothstep(.34, .2, abs(e.y - 1. + 2. * uBlink))); }`)
        .replace('#include <opaque_fragment>', 'outgoingLight = mix(diffuseColor.rgb, outgoingLight, uLit); outgoingLight = mix(outgoingLight, vec3(1., .42, .3), uFlash * .6);\n#include <opaque_fragment>');
    };
    m.customProgramCacheKey = () => 'castPaint'; return m;
  }

  /* ---------- a rigged figure ---------- */
  const KIT = {};   // the parts every copy of a figure shares
  function figure(g, o) {
    let K = KIT[g];
    if (!K) {
      const M = JSON.parse(data(g + '_meta')), [idx, pos, uv, ji, jw] = columns(data(g + '_mesh'), [[M.tris, 3], [M.verts, 3], [M.verts, 2], [M.verts, 4], [M.verts, 4]]);
      const P = new Float32Array(M.verts * 3); for (let i = 0; i < P.length; i++) P[i] = pos[i] * M.k + M.lo[i % 3];
      const geo = new THREE.BufferGeometry(); geo.setIndex(new THREE.BufferAttribute(idx, 1)); geo.setAttribute('position', new THREE.BufferAttribute(P, 3)); geo.setAttribute('uv', new THREE.BufferAttribute(uv, 2, true));
      geo.setAttribute('skinIndex', new THREE.BufferAttribute(ji, 4)); geo.setAttribute('skinWeight', new THREE.BufferAttribute(new Uint8Array(jw), 4, true)); geo.computeVertexNormals(); geo.computeBoundingSphere();
      K = KIT[g] = { M, geo, map: picture(g + '_atlas') };
    }
    const M = K.M, mat = paintMat(K.map, o), mesh = new THREE.SkinnedMesh(K.geo, mat), B = {}, bones = M.bones.map((n, i) => { const b = new THREE.Bone(), p = M.rest[i], q = M.parent[i] < 0 ? [0, 0, 0] : M.rest[M.parent[i]]; b.name = n; b.position.set(p[0] - q[0], p[1] - q[1], p[2] - q[2]); b.userData.rest = b.position.clone(); B[n] = b; return b; });
    bones.forEach((b, i) => (M.parent[i] < 0 ? mesh : bones[M.parent[i]]).add(b)); mesh.updateMatrixWorld(true); mesh.bind(new THREE.Skeleton(bones));
    mesh.frustumCulled = false; mesh.castShadow = true; mesh.receiveShadow = false; mesh.scale.setScalar(o.s);
    // a picture taken of her on her own (the talking box's portrait) right after a shadow pass would still use the pose from
    // the world, a long way off: pose her again for it (a picture has no haze, the world always does)
    mesh.onBeforeRender = (r, sc, c) => { if (!sc.fog) mesh.skeleton.update(); else u.cam = c; };
    const root = new THREE.Group(); root.add(mesh);
    const u = root.userData = { tris: M.tris, pieces: 1, mesh, mat, B, S: o.s, who: g, pose: {}, act: null, actT: 0, loop: 'idle', phase: Math.random(), sp: 0, blinkT: 2, lifeT: 3, life: null, spring: { y: 0, v: 0, f: 0, fv: 0 }, lookYaw: 0, lookPitch: 0, wantLook: null, last: null, yaw: null, turn: 0,
      anim: animate, play(name) { if (ACTS[name]) { u.act = name; u.actT = 0; } else if (LOOPS[name] || name === 'idle') u.loop = name; }, setFlash(v) { mat.userData.u.uFlash.value = clamp(v, 0, 1); } };
    for (const n of M.bones) u.pose[n] = [0, 0, 0];
    u.leg = {}; for (const s of ['L', 'R']) { const t = B['thigh_' + s].userData.rest, k = B['shin_' + s].userData.rest, f = B['foot_' + s].userData.rest; u.leg[s] = { hy: t.y, hz: t.z, a: Math.atan2(k.z, k.y), b: Math.atan2(f.z, f.y), l1: Math.hypot(k.y, k.z), l2: Math.hypot(f.y, f.z), fy: M.rest[M.bones.indexOf('foot_' + s)][1], fz: M.rest[M.bones.indexOf('foot_' + s)][2], th: 0 }; }
    u.hipY = B.hips.userData.rest.y; o.setup?.(u); return root;
  }

  /* ---------- how they move ----------
     Every bone rests with no turn of its own, so a pose is just small turns: x tips forward (+) or back, y turns to the
     figure's left (+), z leans to its right (+). The legs are worked out the other way round: each foot is told where on the
     ground to be, and the thigh and shin follow, so a planted foot stays planted at any speed. */
  const wrap = a => Math.atan2(Math.sin(a), Math.cos(a));
  function legTo(u, s, z, y, pitch, dropY, tip, shiftZ) {     // foot joint at (y, z) in the model's own size, sole pitched; the hips dropped, tipped and moved along
    const g = u.leg[s], ct = Math.cos(tip), st = Math.sin(tip), hy = u.hipY + dropY + g.hy * ct - g.hz * st, hz = u.B.hips.userData.rest.z + shiftZ + g.hy * st + g.hz * ct;
    let ty = y - hy, tz = z - hz; const c = Math.cos(-tip), q = Math.sin(-tip), y2 = ty * c - tz * q, z2 = ty * q + tz * c, d = clamp(Math.hypot(y2, z2), .08, (g.l1 + g.l2) * .9985), T = Math.atan2(z2, y2);
    const A = Math.acos(clamp((g.l1 * g.l1 + d * d - g.l2 * g.l2) / (2 * g.l1 * d), -1, 1)), C = Math.acos(clamp((g.l2 * g.l2 + d * d - g.l1 * g.l1) / (2 * g.l2 * d), -1, 1));
    const th = wrap(T - A - g.a), sh = wrap(T + C - g.b); u.pose['thigh_' + s][0] = th; u.pose['shin_' + s][0] = wrap(sh - th); u.pose['foot_' + s][0] = wrap(pitch - sh - tip); g.th = th;
  }
  const mixTo = (P, n, x, y, z, e) => { const p = P[n]; p[0] += (x - p[0]) * e; p[1] += (y - p[1]) * e; p[2] += (z - p[2]) * e; };
  // both arms in one go: side +1 is the left; out = away from the body
  const arm = (P, s, fwd, out, twist, elbow, inn, wrist, e) => { const d = s === 'L' ? 1 : -1; mixTo(P, 'upperArm_' + s, -fwd, d * twist, d * out, e); mixTo(P, 'lowerArm_' + s, -elbow, 0, -d * inn, e); mixTo(P, 'hand_' + s, wrist, 0, 0, e); };
  const curl = (P, s, k, e) => { const d = s === 'L' ? 1 : -1; mixTo(P, 'fingers_' + s, 0, 0, -d * k, e); mixTo(P, 'fingersTip_' + s, 0, 0, -d * k * 1.1, e); mixTo(P, 'thumb_' + s, 0, 0, -d * k * .3, e); };
  // moves that play once: (figure, pose, seconds in, how much 0..1). dur in seconds
  const ACTS = {
    wave: { dur: 1.9, f(u, P, t, e) { arm(P, 'R', .25, 1.5, 0, 0, -1.15 - .38 * Math.sin(t * 9.5), 0, e); curl(P, 'R', -.05, e); P.head[2] += .1 * e; P.spine[2] += .05 * e; u.hop += Math.abs(Math.sin(t * 5)) * .006 * e; } },
    talk: { dur: 2.6, f(u, P, t, e) { const a = Math.sin(t * 3.1), b = Math.sin(t * 2.3 + 1.2), k = .5 + .5 * Math.sin(t * 1.45);
      arm(P, 'R', .42 + .1 * a, .02, -.25, 1.25 + .3 * b * (1 - k), .25 - .3 * k, -.25 * a, e * (.45 + .55 * (1 - k))); arm(P, 'L', .4 + .1 * b, .02, -.25, 1.2 + .3 * a, .2 - .35 * k, -.25 * b, e * (.3 + .7 * k)); curl(P, 'R', .12, e); curl(P, 'L', .12, e);
      P.head[0] += (.05 * Math.sin(t * 6.2) + .02) * e; P.head[1] += .1 * Math.sin(t * 1.9) * e; P.head[2] += .07 * Math.sin(t * 2.7) * e; P.chest[1] += .06 * a * e; } },
    nod: { dur: .95, f(u, P, t, e) { P.head[0] += .3 * Math.max(0, Math.sin(t * 13)) * e; P.neck[0] += .1 * Math.max(0, Math.sin(t * 13)) * e; } },
    point: { dur: 2.2, f(u, P, t, e) { const y = clamp(u.pointYaw || 0, -.9, .9), s = y > 0 ? 'L' : 'R', d = s === 'L' ? 1 : -1; mixTo(P, 'upperArm_' + s, -1.5, y * .8, -d * .25, e); mixTo(P, 'lowerArm_' + s, -.08, 0, -d * .12, e); mixTo(P, 'hand_' + s, 0, 0, -d * .1, e); curl(P, s, -.02, e); P.chest[1] += y * .35 * e; P.head[1] += y * .6 * e; P.spine[0] += .06 * e; } },
    cheer: { dur: 1.7, f(u, P, t, e) { for (const s of ['L', 'R']) { arm(P, s, .2, 1.95 + .14 * Math.sin(t * 11), 0, .1, -.55, 0, e); curl(P, s, .1, e); } P.spine[0] -= .08 * e; P.head[0] -= .16 * e; u.hop += Math.abs(Math.sin(t * 7.2)) * .07 * e; } },
    snip: { dur: 1.5, f(u, P, t, e) { arm(P, 'R', .7, -.05, -.35, 1.35, .35, 0, e); arm(P, 'L', .6, -.05, -.35, 1.3, .5, 0, e); curl(P, 'R', .3 + .28 * Math.sin(t * 16), e); curl(P, 'L', .35, e); P.head[0] += .22 * e; P.chest[0] += .05 * e; } }
  };
  ACTS.happy = ACTS.cheer; ACTS.victory = ACTS.cheer; ACTS.hello = ACTS.wave; ACTS.hurt = { dur: .5, f(u, P, t, e) { P.spine[0] -= .25 * e; P.head[0] -= .2 * e; } };
  // ways of standing it keeps until told otherwise: play('sit'), play('idle')
  const LOOPS = {
    lean: { f(u, P, t, e) { P.hips[2] += .07 * e; P.spine[2] -= .1 * e; arm(P, 'L', -.3, u.hipOut, .1, .35, 2. + (.72 - u.hipOut), 0, e); curl(P, 'L', .5, e); u.shift += .012 * e; } },   // one paw on the hip
    sit: { f(u, P, t, e) { u.drop -= .375 * e; u.back -= .1 * e; u.sit = e; u.tip -= .14 * e; P.spine[0] += .14 * e; for (const s of ['L', 'R']) { arm(P, s, .62, .1, 0, .62, .32, -.2, e); curl(P, s, .3, e); } } },
    ready: { f(u, P, t, e) { u.drop -= .055 * e; u.tip += .34 * e; u.split = .13 * e; P.head[0] -= .3 * e; arm(P, 'L', .75, .05, 0, 1.35, .1, 0, e); arm(P, 'R', -.7, .1, 0, 1.2, 0, 0, e); curl(P, 'L', .8, e); curl(P, 'R', .8, e); u.hop += Math.abs(Math.sin(t * 5)) * .005 * e; } },
    run: { f() {} }, walk: { f() {} }
  };
  const spring = (o, k, v, want, dt, stiff, damp) => { o[v] += ((want - o[k]) * stiff - o[v] * damp) * dt; o[k] += o[v] * dt; };
  function animate(m, t, moving, dt) {
    const u = m.userData, P = u.pose, W = u.who, S = u.S; dt = Math.min(dt || 0, .05); for (const n in P) { const p = P[n]; p[0] = p[1] = p[2] = 0; }
    // how fast it is really going over the ground (measured), so the feet always match
    if (u.last && dt > 0) { const d = Math.hypot(m.position.x - u.last.x, m.position.z - u.last.z) / dt, yw = Math.abs(wrap(m.rotation.y - u.yaw)) / dt; u.sp += ((d > 25 ? 0 : d) - u.sp) * Math.min(1, dt * 14); u.turn += (Math.min(1, yw / 1.6) - u.turn) * Math.min(1, dt * 8); }
    u.last = u.last || new V3(); u.last.copy(m.position); u.yaw = m.rotation.y;
    const v = u.fake ?? u.sp, go = sm((v - .12) / .7), run = sm((v - 2.9) / 1.5), step = (1 - go) * sm((u.turn - .25) / .5);      // walking, running, stepping round on the spot
    const stride = lerp(lerp(1.35, 1.95, clamp(v / 3, 0, 1)), lerp(3.1, 4.5, clamp((v - 3.5) / 6, 0, 1)), run), hold = lerp(.6, .3, run), reach = stride * hold / 2 / S;   // metres a stride, the share of it a foot is planted, and how far fore and aft that is
    u.phase = (u.phase + dt * (go > .02 ? v / stride : step > .02 ? 1.5 : 0)) % 1;
    u.hop = 0; u.drop = 0; u.tip = 0; u.back = 0; u.shift = 0; u.split = 0; u.sit = 0;
    const br = Math.sin(t * 2.1 + S), slow = Math.sin(t * .55 + S * 3), still = 1 - go;
    // breathing and a slow shift of weight from foot to foot
    P.chest[0] += .016 * br * still; P.spine[0] += -.012 + .008 * br * still; u.shift += .014 * slow * still; P.hips[2] += .035 * slow * still; P.spine[2] -= .045 * slow * still; P.head[2] += .02 * slow * still;
    for (const s of ['L', 'R']) { P['shoulder_' + s][2] += (s === 'L' ? 1 : -1) * .02 * br * still; arm(P, s, .03, u.armOut, 0, .3, u.foreIn, 0, 1); curl(P, s, .32, 1); }
    // the stride: arms swing against the legs, the body leans into a run and twists with it
    const ph = u.phase * Math.PI * 2, sw = Math.cos(ph) * go;     // +1: the left foot is in front
    for (const [s, k] of [['L', -1], ['R', 1]]) { const d = s === 'L' ? 1 : -1; P['upperArm_' + s][0] -= k * sw * lerp(.42, .95, run) - .2 * run; P['lowerArm_' + s][0] -= lerp(.12, 1.25, run) * go + k * sw * .2; P['upperArm_' + s][2] += d * .1 * run; curl(P, s, .32 + .45 * run, go); }
    u.tip += .03 * go + .16 * run; P.spine[0] += .1 * run; P.chest[1] += sw * lerp(.1, .24, run); P.hips[1] -= sw * lerp(.07, .16, run); P.head[1] -= sw * .06 * run; P.head[0] -= .2 * run;
    const bob = lerp(-.010 * Math.cos(ph * 2), .052 * -Math.cos((u.phase * 2 - hold) * Math.PI * 2) - .012, run) * go; u.hop += bob; u.drop -= .009 + .016 * go + .02 * run;
    // looking about, and whoever it is told to look at
    let ly = 0, lp = 0; if (u.wantLook) { const w = u.wantLook, dx = w.x - m.position.x, dz = w.z - m.position.z; ly = clamp(wrap(Math.atan2(dx, dz) - m.rotation.y), -1, 1); lp = clamp(-Math.atan2(w.y - m.position.y - .92 * S, Math.max(1.2, Math.hypot(dx, dz))), -.35, .45); }
    else if (still > .5) ly = .5 * sm(Math.sin(t * .37 + S) * 1.6 - .5) - .5 * sm(-Math.sin(t * .37 + S) * 1.6 - .5);
    u.lookYaw += (ly - u.lookYaw) * Math.min(1, dt * 5); u.lookPitch += (lp - u.lookPitch) * Math.min(1, dt * 5); P.head[1] += u.lookYaw * .62; P.neck[1] += u.lookYaw * .3; P.head[0] += u.lookPitch * .7;
    // the way it stands, then a move played once over it
    for (const k in LOOPS) { const K = u['w_' + k] = lerp(u['w_' + k] || 0, u.loop === k ? 1 : 0, Math.min(1, dt * 6)); if (K > .004) LOOPS[k].f(u, P, t, K * (k === 'lean' || k === 'sit' ? still : 1)); }
    if (u.act) { const A = ACTS[u.act]; if (!u.freeze) u.actT += dt; if (u.actT >= A.dur) u.act = null; else A.f(u, P, u.actT, sm(u.actT / .22) * sm((A.dur - u.actT) / .3) * (1 - .6 * run)); }
    // springs for everything that hangs: they lag behind the bounce and the speed
    const q = u.spring; if (dt > 0) { const vy = (u.hop - (q.h || 0)) / dt; q.h = u.hop; spring(q, 'y', 'v', clamp(vy * .55, -.5, .5), dt, 130, 11); spring(q, 'f', 'fv', clamp(v / 8, 0, 1.1), dt, 40, 8); }
    u.hang(u, P, t, dt, go, run);
    // feet: planted for part of the stride and moving back exactly as fast as the ground, then lifted through
    const sitZ = u.sit * .2;
    for (const [s, off, d] of [['L', 0, 1], ['R', .5, -1]]) {
      const g = u.leg[s], p = (u.phase + off) % 1, lift = lerp(lerp(.045, .16, run) * go, .03, step); let z, y = 0, pit;
      if (p < hold) { const k = p / hold; z = lerp(reach, -reach, k) - reach * .16 * run; pit = lerp(-.24 * (1 - run * .7), 0, sm(k * 5)) + lerp(.35, .75, run) * sm((k - .62) / .38); }
      else { const k = (p - hold) / (1 - hold), e = k * k * (3 - 2 * k); z = lerp(-reach, reach, e) - reach * .16 * run; y = lift * Math.sin(Math.PI * Math.pow(k, lerp(.85, .7, run))); pit = lerp(lerp(.35, .75, run), -.24 * (1 - run * .7), sm(k * 1.15)) + run * .5 * Math.sin(Math.PI * k); }
      const w = Math.max(go, step); z *= go; pit *= go; y *= w > .001 ? 1 : 0;
      // the sole tips about its toe or its heel, never through the ground
      const pt = pit * go - u.sit * .12, toe = .1, heel = .055, up = pt > 0 ? Math.sin(pt) * toe : -Math.sin(pt) * heel;
      legTo(u, s, g.fz + z + sitZ + d * u.split, g.fy + y + up + u.sit * .0, pt, u.drop + u.hop, u.tip, u.back); P['thigh_' + s][2] += -d * .045 * go - d * u.shift * 1.6 + d * u.sit * .16; P['foot_' + s][2] += d * .045 * go + d * u.shift * 1.6 * 0 - (P.hips[2] * .6);
    }
    P.hips[0] += u.tip;
    for (const n in P) { const p = P[n]; u.B[n].rotation.set(p[0], p[1], p[2]); }
    const H = u.B.hips, r = H.userData.rest; H.position.set(r.x + u.shift, r.y + u.drop + u.hop, r.z + u.back);
    // the eyes
    u.blinkT -= dt; if (u.blinkT < 0) u.blinkT = Math.random() < .2 ? .28 : 2 + Math.random() * 3.2; u.mat.userData.u.uBlink.value = u.blinkT < .14 ? Math.sin(u.blinkT / .14 * Math.PI) : 0;
  }
  // a small thing done now and then: an ear flick, a tail swish. k 0..1 through it, or -1
  function now_and_then(u, dt, every, dur) { u.lifeT -= dt; if (u.lifeT < 0 && !u.life) { u.life = { t: 0, s: Math.random() < .5 ? 'L' : 'R' }; } if (!u.life) return -1; u.life.t += dt; if (u.life.t > dur) { u.life = null; u.lifeT = every * (.5 + Math.random()); return -1; } return u.life.t / dur; }

  /* ---------- Callisto, the hare ranger ---------- */
  function hangHare(u, P, t, dt, go, run) {
    const q = u.spring, k = now_and_then(u, dt, 2.6, .42), fl = k >= 0 ? Math.sin(k * Math.PI * 3) * (1 - k) : 0;
    for (const [s, d] of [['L', 1], ['R', -1]]) { const f = k >= 0 && u.life.s === s ? fl : 0, tw = .03 * Math.sin(t * 1.7 + d);
      P['ear_' + s][0] += -.95 * q.f * .7 - q.y * .5 + tw; P['ear_' + s][2] += d * (.14 + f * .3 - .26 * q.f); P['earMid_' + s][0] += -.35 * q.f - q.y * .7 - f * .2; P['earTip_' + s][0] += -.25 * q.f - q.y * .9; P['earTip_' + s][2] += d * (-.12 - f * .4);
      P['ribbon_' + s][0] += -.7 * q.f - q.y * .5 + .04 * Math.sin(t * 2.3 + d); P['ribbonTip_' + s][0] += -.4 * q.f + .06 * Math.sin(t * 2.3 + d + 1) + run * .2 * Math.sin(t * 17 + d); }
    P.tail1[0] += .1 * Math.sin(t * 2) + q.y * .4 + (k >= 0 ? fl * .3 : 0); P.lantern[0] += q.y * .5; P.charm[0] += -.3 * q.f - q.y * .6; P.pouch[0] += -q.y * .15; P.chain[0] += -q.y * .5; P.necklace[0] += -q.y * .2 + u.tip * -.3;
  }
  const HARE = { s: 2.82, lit: .4, gain: 1.28, eye: [.0335, .8985, .0135, .0115], lid: 0x9c7674, setup(u) { u.armOut = -.24; u.hipOut = .72; u.foreIn = .24; u.hang = hangHare; } };
  const makeCallisto = () => figure('hare', HARE);

  /* ---------- Europa, the fox weaver ---------- */
  function hangFox(u, P, t, dt, go, run) {
    const q = u.spring, k = now_and_then(u, dt, 3.4, .5), fl = k >= 0 ? Math.sin(k * Math.PI * 3) * (1 - k) : 0, sway = Math.sin(t * (1.5 + go * 3)) * (.13 + .05 * go);
    for (const [s, d] of [['L', 1], ['R', -1]]) { const f = k >= 0 && u.life.s === s ? fl : 0; P['ear_' + s][0] += -.4 * q.f - q.y * .3; P['ear_' + s][2] += d * -f * .35; P['ear_' + s][1] += d * f * .4; P['hair_' + s][0] += -.2 * q.f - q.y * .3; P['sleeve_' + s][2] += d * q.y * .12; }
    P.tail1[1] += sway; P.tail2[1] += .8 * sway + .05 * Math.sin(t * 1.1); P.tail3[1] += .9 * Math.sin(t * 1.5 - .7) * .13; P.tail4[1] += Math.sin(t * 1.5 - 1.2) * .16; P.tail1[0] += .3 * q.f + q.y * .3; P.tail2[0] += -q.y * .4 + .2 * q.f; P.tail4[0] += -q.y * .4;
    P.hairBack2[0] += -.2 * q.f - q.y * .4; P.pouch[0] -= q.y * .3; P.shears[0] += -q.y * .6 + go * .08 * Math.sin(u.phase * 12.57); P.bellBelt[2] += .06 * Math.sin(t * 2.6) + go * .14 * Math.sin(u.phase * 12.57); P.bellFront[0] -= q.y * .6;
    // the patchwork layers make room for the knees and swing out behind
    const L = u.leg.L.th, R = u.leg.R.th, sit = u.sit;
    for (const [n, w] of [['A', .35], ['B', .5], ['C', .62]]) { P['skirt' + n + 'Front_L'][0] += Math.min(0, L) * w - sit * .2; P['skirt' + n + 'Front_R'][0] += Math.min(0, R) * w - sit * .2; P['skirt' + n + 'Back'][0] += Math.max(0, L, R) * w * .8 + .1 * q.f - q.y * .1;
      P['skirt' + n + 'Side_L'][2] += w * (.1 * go + .15 * Math.abs(q.y)); P['skirt' + n + 'Side_R'][2] -= w * (.1 * go + .15 * Math.abs(q.y)); P['skirt' + n + 'Side_L'][0] += L * .2; P['skirt' + n + 'Side_R'][0] += R * .2; }
  }
  const FOX = { s: 2.98, lit: .36, gain: 1.05, eye: [.0275, .891, .0155, .0125], lid: 0xd2601f, setup(u) { u.armOut = -.17; u.hipOut = .5; u.foreIn = .16; u.hang = hangFox; } };
  const makeEuropa = () => figure('fox', FOX);

  /* ---------- blades ----------
     power: how many hits a hit counts as; reach: times the Clover Blade's; speed: how quick the swing is (1 = the Clover Blade's).
     Each make() is a drop-in for makeCloverBlade(): the middle of the grip at the origin, blade along +y, flat facing +z,
     with userData.tip and userData.hilt at the two ends of the blade for the sword's trail. */
  let BM = null, bladeMap = null;
  function makeBlade(k) {
    BM ||= JSON.parse(data('blades_meta')); const M = BM[k]; let geo = M.geo;
    if (!geo) { const [idx, pos, uv] = columns(data('blades_' + k), [[M.tris, 3], [M.verts, 3], [M.verts, 2]]), P = new Float32Array(M.verts * 3); for (let i = 0; i < P.length; i++) P[i] = pos[i] * M.k + M.lo[i % 3];
      geo = M.geo = new THREE.BufferGeometry(); geo.setIndex(new THREE.BufferAttribute(idx, 1)); geo.setAttribute('position', new THREE.BufferAttribute(P, 3)); geo.setAttribute('uv', new THREE.BufferAttribute(uv, 2, true)); geo.computeVertexNormals(); geo.computeBoundingBox(); geo.computeBoundingSphere(); }
    bladeMap ||= picture('blades_atlas'); const B = BLADES.find(b => b.k === k), mat = paintMat(bladeMap, { lit: .42, gain: B.gain }), root = new THREE.Group(), mesh = new THREE.Mesh(geo, mat); mesh.castShadow = true; root.add(mesh);
    root.userData = { tris: M.tris, pieces: 1, mat, blade: k, anim() {}, play() {}, setFlash(v) { mat.userData.u.uFlash.value = clamp(v, 0, 1); } }; return ends(root, B);
  }
  function ends(root, B) { for (const n of ['hilt', 'tip']) { const o = new THREE.Object3D(); o.position.set(...B[n]); root.add(o); root.userData[n] = o; } return root; }
  const BLADES = [
    { k: 'clover_blade', name: 'Clover Blade', price: 0, power: 1, reach: 1, speed: 1, tint: 0x9ed85a, hilt: [0, .2, 0], tip: [0, .7, 0], make: () => ends(MODELS.makeCloverBlade(), BLADES[0]), line: 'Your own trusty blade.' },
    { k: 'seaglass', name: 'Sea-Glass Knife', price: 60, power: 1, reach: .9, speed: 1.2, tint: 0x6fe3c0, gain: 1.1, hilt: [0, .2, 0], tip: [0, .65, 0], make: () => makeBlade('seaglass'), line: 'Short and very quick.' },
    { k: 'acorn', name: 'Acorn Knife', price: 90, power: 1.25, reach: .95, speed: 1.1, tint: 0xd8a0b0, gain: 1.25, hilt: [0, .24, 0], tip: [0, .74, 0], make: () => makeBlade('acorn'), line: 'An oak leaf with an edge.' },
    { k: 'compass', name: 'Compass Blade', price: 140, power: 1.5, reach: 1.1, speed: 1, tint: 0xf2d9a0, gain: 1.12, hilt: [0, .2, 0], tip: [0, .8, 0], make: () => makeBlade('compass'), line: 'Made for a mapmaker.' },
    { k: 'frost', name: 'Frost Scythe', price: 200, power: 1.5, reach: 1.3, speed: .92, tint: 0xa8d4ff, gain: 1.15, hilt: [0, .46, 0], tip: [.4, .7, 0], make: () => makeBlade('frost'), line: 'A wide, icy sweep.' },
    { k: 'claymore', name: 'Highland Claymore', price: 260, power: 2, reach: 1.4, speed: .85, tint: 0xe8ecef, gain: 1.5, hilt: [0, .24, 0], tip: [0, 1.2, 0], make: () => makeBlade('claymore'), line: 'Long, heavy and slow.' }
  ];
  // puts a blade in Pip's paw where the last one was
  function setBlade(pip, k) {
    const J2 = pip && pip.userData.J, B = BLADES.find(b => b.k === k) || BLADES[0]; if (!J2 || !J2.sword) return null; const old = J2.sword; if (old.userData.blade === B.k) return old;
    const n = B.make(); n.userData.blade = B.k; n.position.copy(old.position); n.quaternion.copy(old.quaternion); n.scale.copy(old.scale); n.visible = old.visible; old.parent.add(n); old.removeFromParent(); J2.sword = n; return n;
  }

  /* ---------- ruins and giants ----------
     The shapes come from Christopher's ruin kit; what they are made of is painted here, sharp at any distance: courses of
     warm sandstone blocks like the cliffs', moss creeping up from the ground and down from the tops, bark, leaves. Every
     piece of a level is one mesh, so all of a level's ruins are one draw. */
  const RUIN_PAINT = `
float rh(float n){ return fract(sin(n * 12.9898) * 43758.5453); } float rh2(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float rno(vec2 p){ vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(rh2(i), rh2(i + vec2(1., 0.)), f.x), mix(rh2(i + vec2(0., 1.)), rh2(i + 1.), f.x), f.y); }
vec3 rramp(vec3 a, vec3 b, vec3 c, float t){ return t < .5 ? mix(a, b, t * 2.) : mix(b, c, t * 2. - 1.); }
// a course of blocks: colour, with a lit top edge, a shaded foot and a chipped corner to each stone
vec3 blocks(vec2 p, vec2 s, float seed, vec3 a, vec3 b, vec3 c, float far){ float row = floor(p.y / s.y); float off = rh(row + seed) * s.x, wide = s.x * (.8 + .5 * rh(row * 3.1 + seed)); vec2 q = vec2((p.x + off) / wide, p.y / s.y), id = floor(q), f = fract(q); float h = rh2(id + seed), h2 = rh2(id * 1.7 + seed + 4.);
  vec3 col = rramp(a, b, c, h); vec2 d = min(f, 1. - f) * vec2(wide, s.y); float e = min(d.x, d.y), w = fwidth(p.y) + fwidth(p.x) * .5;
  vec2 g = (f - .5) * vec2(wide / s.y, 1.); float cut = h2 < .5 ? g.x + g.y : g.x - g.y; float k = .95 + .1 * step(0., cut - (h2 - .5) * .8);
  k *= 1. + .13 * smoothstep(.13, .1, (1. - f.y) * s.y) - .12 * smoothstep(.12, .09, f.y * s.y) - .05 * smoothstep(.09, .06, f.x * wide);
  k = mix(k, 1., far); return mix(col * k, col * .52, smoothstep(.028 + w * .6, .018, e) * (1. - far * .8)); }
vec3 ruinPaint(float tag, vec3 p, float along, vec3 n, float high, vec3 tint, vec3 leafA, vec3 leafB){
  float kind = floor(tag / 256. + .001), r = (tag - kind * 256.) / 255.; vec3 c; float side = 1. - smoothstep(.6, .75, abs(n.y)), far = smoothstep(.12, .5, fwidth(p.x) + fwidth(p.y) + fwidth(p.z)), moss = 0.;
  vec2 t = abs(n.y) > .7 ? p.xz : vec2(along, p.y);
  vec3 S1 = vec3(.56, .29, .12), S2 = vec3(.78, .47, .21), S3 = vec3(.90, .65, .36);
  if (kind < .5) { c = blocks(t, vec2(1.5, .74), 3., S1, S2, S3, far); moss = 1.; }
  else if (kind < 1.5) { c = blocks(t, vec2(1.1, .55), 9., vec3(.70, .46, .23), vec3(.88, .65, .38), vec3(.95, .77, .52), far); moss = .8; }
  else if (kind < 2.5) { c = blocks(t, vec2(1.3, .66), 5., S1 * .8, S2 * .78, S3 * .74, far); moss = .8; }
  else if (kind < 3.5) { c = rramp(vec3(.42, .27, .16), vec3(.66, .43, .23), vec3(.80, .60, .36), r); moss = .55; }
  else if (kind < 4.5) c = mix(vec3(.24, .12, .055), vec3(.42, .23, .10), r) * (.86 + .28 * step(.5, fract(t.x * 2.3)));
  else if (kind < 5.5) { float a = atan(p.z, p.x) * 9. + r * .6; c = rramp(vec3(.20, .08, .032), vec3(.36, .17, .07), vec3(.50, .29, .13), r * .6 + .4 * rno(vec2(a, p.y * .35))) * tint; c *= 1. - .3 * smoothstep(.42, .5, abs(fract(a * .8 + rno(vec2(p.y * .5, 3.)) * 1.2) - .5)) * (1. - far); moss = .5; }
  else if (kind < 6.5) c = mix(leafA, leafB, clamp(.5 + .42 * n.y + (r - .5) * .5, 0., 1.));
  else if (kind < 7.5) c = rramp(vec3(.05, .14, .03), vec3(.12, .30, .055), vec3(.30, .46, .09), r);
  else if (kind < 8.5) c = mix(vec3(.20, .36, .05), vec3(.46, .60, .12), r);
  else if (kind < 9.5) { c = blocks(p.xz, vec2(1.3, 1.1), 2., S1 * .9, S2 * .9, S3 * .9, far); moss = .9; }
  else if (kind < 10.5) c = mix(leafA, leafB, clamp(.45 + .5 * n.y + (r - .5) * .35, 0., 1.));
  else if (kind < 11.5) c = tint * (.75 + .35 * r); else if (kind < 12.5) c = vec3(.75, 1., .92); else c = mix(vec3(.52, .46, .50), vec3(.80, .74, .70), r * .6 + .4 * rno(t * vec2(3., .5)));
  if (moss > 0.) { // moss: thick on flat tops and near the ground, in ragged patches on the walls, made of little facets
    float m = rno(t * .55 + 7.) * .6 + rno(t * 1.9) * .4, low = exp(-max(high, 0.) * .32), want = clamp(n.y > .6 ? .95 : low * .75 + .16, 0., 1.) * moss;
    vec2 tri = floor(t * 3.2); float fold = step(fract(t.x * 3.2), fract(t.y * 3.2)), mh = rh2(tri + fold * 17.); float on = smoothstep(.02, 0., m + (mh - .5) * .16 * (1. - far) - want * .86);
    c = mix(c, rramp(vec3(.13, .23, .045), vec3(.24, .38, .07), vec3(.40, .52, .12), mix(mh, .5, far)) , on * .93); }
  return c; }`;
  function ruinMat(o) {
    const m = new THREE.MeshLambertMaterial({ flatShading: true, side: THREE.DoubleSide }), u = { uTint: { value: new THREE.Color(o.tint ?? 0xffffff) }, uLeafA: { value: new THREE.Color(o.leafA ?? 0x3f8a24) }, uLeafB: { value: new THREE.Color(o.leafB ?? 0xc4e048) }, uGlowK: { value: o.glow ?? 0 }, uTime: LAND.TIME };
    m.onBeforeCompile = sh => {
      Object.assign(sh.uniforms, ROOM.CUT, u);
      sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nattribute vec4 aRuin; attribute float aAlong; uniform float uTime; varying float vAlong; varying vec4 vRu; varying vec3 vRL, vWP;')
        .replace('#include <begin_vertex>', `#include <begin_vertex>
vAlong = aAlong; vRu = aRuin; vRL = aRuin.yzw; { float k = floor(aRuin.x / 256. + .001); if (k > 6.5 && k < 8.5) { float ph = position.x * .7 + position.z * .9 + position.y * 1.3; transformed.x += .035 * sin(uTime * 1.6 + ph); transformed.z += .03 * sin(uTime * 1.3 + ph * 1.2); } }
vWP = (modelMatrix * vec4(transformed, 1.)).xyz;`);
      sh.fragmentShader = sh.fragmentShader.replace('#include <common>', `#include <common>
varying float vAlong; varying vec4 vRu; varying vec3 vRL, vWP; uniform vec3 uTint, uLeafA, uLeafB; uniform float uGlowK, uTime; uniform vec3 uCamP, uPipP, uFoeP; uniform float uFoeOn, uCutR;
float bay(vec2 p){ ivec2 q = ivec2(mod(p, 4.0)); int i = q.x + q.y * 4; float m[16] = float[16](0.,8.,2.,10.,12.,4.,14.,6.,3.,11.,1.,9.,15.,7.,13.,5.); return (m[i] + .5) / 16.; }
float tube(vec3 p, vec3 a, vec3 b){ vec3 ab = b - a; float t = clamp(dot(p - a, ab) / dot(ab, ab), 0., 1.), r = mix(.75, uCutR, t); return max(p.y < b.y - .95 ? 0. : (1. - smoothstep(r * .68, r, length(p - a - ab * t))) * (1. - smoothstep(.93, .975, t)), 1. - smoothstep(1.4, 2.8, length(p - a))); }
${RUIN_PAINT}`).replace('#include <color_fragment>', `#include <color_fragment>
{ vec3 rn = normalize(cross(dFdx(vRL), dFdy(vRL))); if (!gl_FrontFacing) rn = -rn; float tag = floor(vRu.x + .5); diffuseColor.rgb = ruinPaint(tag, vRL, vAlong, rn, vRL.y, uTint, uLeafA, uLeafB);
  float f = tube(vWP, uCamP, uPipP); if (uFoeOn > .5) f = max(f, tube(vWP, uCamP, uFoeP)); if (f > 0. && bay(gl_FragCoord.xy) > 1. - f) discard; }`)
        .replace('#include <opaque_fragment>', '{ float k = floor(vRu.x / 256. + .001); if (k > 10.5 && k < 12.5) outgoingLight += diffuseColor.rgb * uGlowK * (.85 + .15 * sin(uTime * 1.4 + vRL.x)); else if (k > 9.5 && k < 10.5) outgoingLight += diffuseColor.rgb * uGlowK * .35; }\n#include <opaque_fragment>');
    };
    m.customProgramCacheKey = () => 'castRuin'; return m;
  }
  const RK = {};
  function ruinPiece(k) { if (RK[k]) return RK[k]; const M = JSON.parse(data('ruin_' + k + '_meta')), [idx, pos, tag] = columns(data('ruin_' + k + '_mesh'), [[M.tris, 3], [M.verts, 3], [M.tris, 1]]), P = new Float32Array(M.tris * 9);
    for (let i = 0; i < idx.length; i++) for (let c = 0; c < 3; c++) P[i * 3 + c] = pos[idx[i] * 3 + c] * M.k + M.lo[c]; 
    // how far along the wall each corner is, for laying the courses: round the tower, or straight along a flat face
    const along = new Float32Array(M.tris * 3), a = new V3(), b = new V3(), n = new V3(); for (let t = 0; t < M.tris; t++) { const q = t * 9; a.set(P[q + 3] - P[q], P[q + 4] - P[q + 1], P[q + 5] - P[q + 2]); b.set(P[q + 6] - P[q], P[q + 7] - P[q + 1], P[q + 8] - P[q + 2]); n.crossVectors(a, b).normalize();
      const cx = (P[q] + P[q + 3] + P[q + 6]) / 3, cz = (P[q + 2] + P[q + 5] + P[q + 8]) / 3, r = Math.hypot(cx, cz), round = k === 'tower' && r > 2.2 && r < 4.9 && Math.abs(n.y) < .3 && Math.abs(n.x * cx + n.z * cz) > .93 * r, l = Math.hypot(n.x, n.z) || 1, mid = Math.atan2(cz, cx);
      for (let j = 0; j < 3; j++) { const x = P[q + j * 3], z = P[q + j * 3 + 2]; along[t * 3 + j] = round ? (mid + Math.atan2(Math.sin(Math.atan2(z, x) - mid), Math.cos(Math.atan2(z, x) - mid))) * 4 : (x * n.z - z * n.x) / l; } }
    return RK[k] = { P, tag, along, tris: M.tris }; }
  /* list: [{ k: 'tower' | 'wall' | 'breach' | 'gate' | 'oak' | 'stump' | 'shrooms', x, z, y (the ground there if left out), rot (degrees), s (size), sink, tilt }].
     Call it after LAND.walk and before the trap check: walls become squares Pip can't enter, doorways stay open, and low
     rubble is stepped over. Anything shut in all round is made solid too, so nobody can end up inside. */
  function ruins(L, list, look = {}) {
    const { W, D, G, WALK } = L, set = L.ruins = { list, look, P: [], R: [], A: [], clear: [] }, m4 = new THREE.Matrix4(), v = new V3(), e = new THREE.Euler(), qn = new THREE.Quaternion(), at = (x, z) => Math.floor(z) * W + Math.floor(x);
    for (const o of list) {
      const s = o.s || 1, K = ruinPiece(o.k), y = (o.y ?? G[at(o.x, o.z)]) - (o.sink || 0); m4.compose(v.set(o.x, y, o.z), qn.setFromEuler(e.set((o.tilt || 0) * Math.PI / 180, (o.rot || 0) * Math.PI / 180, (o.lean || 0) * Math.PI / 180, 'YXZ')), new V3(s, s, s)); const M = m4.clone();
      const full = new Map(), low = new Map(), T = [new V3(), new V3(), new V3()], a = new V3(); let r = 0;
      for (let t = 0; t < K.tris; t++) {
        const kind = K.tag[t] >> 8; for (let j = 0; j < 3; j++) { const i = (t * 3 + j) * 3; T[j].set(K.P[i], K.P[i + 1], K.P[i + 2]); set.A.push(K.along[t * 3 + j] * s); set.R.push(K.tag[t], T[j].x * s, T[j].y * s - (o.sink || 0), T[j].z * s); T[j].applyMatrix4(M); set.P.push(T[j].x, T[j].y, T[j].z); }
        if (kind === 7 || kind === 8 || (kind === 6 && !o.solidLeaf) || kind === 12) continue;            // leaves and moss are no wall
        if (Math.min(T[0].y, T[1].y, T[2].y) > y + (o.sink || 0) + 3.4 && !L.WET[at(clamp(T[0].x, 0, W - 1), clamp(T[0].z, 0, D - 1))]) continue;
        const n = Math.max(1, Math.ceil(Math.max(T[0].distanceTo(T[1]), T[1].distanceTo(T[2]), T[2].distanceTo(T[0])) / .3));
        for (let i = 0; i <= n; i++) for (let j = 0; j <= n - i; j++) { const u = i / n, w = j / n; a.set(0, 0, 0).addScaledVector(T[0], 1 - u - w).addScaledVector(T[1], u).addScaledVector(T[2], w); if (a.x < 0 || a.z < 0 || a.x >= W || a.z >= D) continue;
          const c = at(a.x, a.z), h = a.y - G[c]; if (h > .55 && h < 3.1) { full.set(c, (full.get(c) || 0) + 1); r = Math.max(r, Math.hypot(a.x - o.x, a.z - o.z)); } else if (h > .06 && h <= .55) low.set(c, Math.max(low.get(c) || 0, h)); }
      }
      let x0 = W, z0 = D, x1 = 0, z1 = 0; const wall = new Set(); for (const [c, n] of full) if (n > 2 && WALK[c] < 200) { wall.add(c); const x = c % W, z = (c - x) / W; x0 = Math.min(x0, x); x1 = Math.max(x1, x); z0 = Math.min(z0, z); z1 = Math.max(z1, z); }
      // flood in from outside; whatever is not reached is shut in
      if (wall.size) { x0 -= 1; z0 -= 1; x1 += 1; z1 += 1; const seen = new Set([z0 * W + x0]), q = [[x0, z0]]; while (q.length) { const [x, z] = q.pop(); for (const [dx, dz] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { const nx = x + dx, nz = z + dz, c = nz * W + nx; if (nx < x0 || nz < z0 || nx > x1 || nz > z1 || seen.has(c) || wall.has(c)) continue; seen.add(c); q.push([nx, nz]); } }
        for (let z = z0; z <= z1; z++) for (let x = x0; x <= x1; x++) { const c = z * W + x; if (!seen.has(c) && x >= 0 && z >= 0 && x < W && z < D) wall.add(c); } }
      if (!o.open) for (const c of wall) WALK[c] = LAND.BLOCK;
      for (const [c, h] of low) if (!wall.has(c) && WALK[c] === G[c] && !L.WET[c]) WALK[c] = G[c] + h * .7;
      set.clear.push([o.x, o.z, (o.clear ?? r) + 1.5]); o.cells = wall.size;
    }
    return set;
  }
  function ruinMesh(L) {
    const s = L.ruins; if (!s) return null; const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(s.P, 3)); g.setAttribute('aRuin', new THREE.Float32BufferAttribute(s.R, 4)); g.setAttribute('aAlong', new THREE.Float32BufferAttribute(s.A, 1)); g.computeVertexNormals(); g.computeBoundingSphere();
    const m = new THREE.Mesh(g, ruinMat(s.look)); m.castShadow = m.receiveShadow = true; m.userData.tris = s.P.length / 9; s.P = s.R = s.A = []; return m;
  }

  /* ---------- placing it all in a level ----------
     const NEW = CAST.place(L, { ruins: [...], look: {...}, folk: [{ k: 'callisto' | 'europa', x, z, lookAt, race: [[x, z], …], … }] })
         before the level's trap check: the ruins' walls and the race's lane are known from here on
     CAST.clear(L)            [[x, z, r]] spots for PLANTS.scatter to keep free;  CAST.tweak(L, tweak) the same for MEADOWKIT.plants
     const C = CAST.finish(L, F)   in build(), F = FINDS.start(L): gives { npcs, add } for LAND.room */
  function place(L, o) { L.cast = { folk: o.folk || [], races: [] }; if (o.ruins) ruins(L, o.ruins, o.look); for (const f of L.cast.folk) if (f.race) L.cast.races.push(f.track = track(f.race)); return L.cast; }
  const clearOf = L => [...(L.ruins ? L.ruins.clear : []), ...(L.cast ? L.cast.folk.map(f => [f.x, f.z, 3]) : []), ...(L.cast ? L.cast.races.flatMap(r => r.pts.filter((_, i) => i % 5 === 0).map(p => [p[0], p[1], 2.6])) : [])];
  const tweakOf = (L, tweak) => { const c = clearOf(L); return sp => c.some(([x, z, r]) => Math.hypot(sp.x - x, sp.z - z) < r + (sp.solid ? 1.6 : 0)) ? null : tweak ? tweak(sp) : sp; };
  function finish(L, F) {
    const npcs = [], add = [], m = ruinMesh(L); if (m) add.push(m);
    for (const f of L.cast ? L.cast.folk : []) { const n = f.k === 'callisto' ? callisto(L, F, f, add) : europa(L, F, f); if (n) npcs.push(n); }
    return { npcs, add };
  }
  // someone to talk to who also has something to do: `label` shows on the context button once their lines are said
  function offering(L, F, make, f, o, label, act) {
    const n = FOLK.npc(L, make, f.x, f.z, { ...f, ...o, look: 9, talk: 3.2, r: .5 }); if (!n) return null;
    n.offer = { label, act };
    const h = F.hit(f.x, n.m.position.y, f.z, 3.2, api => { if (n.offer) act(api); }); h.label = label;
    // the offer sits a step nearer to Pip than they do, so it comes before "Talk" once they have spoken
    const p = n.m.position, q = { d: 0 }; Object.defineProperties(h, { off: { get: () => !n.offer || n.moving || !(n.told || n.said > 0 && !HUDON()) }, x: { get: () => p.x + (n.toX || 0) }, z: { get: () => p.z + (n.toZ || 0) }, y: { get: () => p.y } });
    n.tick = (n, dt, t, dn, W) => { const d = Math.hypot(W.pip.position.x - p.x, W.pip.position.z - p.z) || 1; n.toX = (W.pip.position.x - p.x) / d * .4; n.toZ = (W.pip.position.z - p.z) / d * .4;
      const u = n.m.userData; u.wantLook = d < 9 ? lookP.set(W.pip.position.x, W.py + 1.7, W.pip.position.z) : null; n.run?.(dt, t, d, W);
      n.idleT = (n.idleT ?? 4) - dt; if (n.idleT < 0) { n.idleT = 5 + Math.random() * 5; if (!u.act && !n.moving) n.life(u, d); } };
    return n;
  }
  const HUDON = () => typeof HUD !== 'undefined', lookP = new V3(), SND = (n, o) => { if (typeof SOUND !== 'undefined') SOUND.ev(n, o); }, JN = () => typeof J !== 'undefined' ? J : null;

  /* ---------- Callisto's race ----------
     A lap through pairs of little flags, starting and ending where she stands. She runs it for real: a touch faster than
     Pip's flat-out run, so a dash or two wins it; she eases off when she is ahead and digs in when he is.
     Pip must pass between every pair in turn. First win 25 coins, later wins 5. */
  function track(gates) {   // a smooth line through the gates, a point every half metre
    const c = new THREE.CatmullRomCurve3(gates.map(([x, z]) => new V3(x, 0, z)), false, 'centripetal'), n = Math.ceil(c.getLength() * 2), pts = c.getSpacedPoints(n).map(p => [p.x, p.z]), len = n / 2 * (c.getLength() / (n / 2)), at = gates.map(([x, z]) => { let b = 0, d = 1e9; pts.forEach((p, i) => { const e = Math.hypot(p[0] - x, p[1] - z); if (e < d) { d = e; b = i; } }); return b; });
    at[0] = 0; at[at.length - 1] = pts.length - 1; return { gates, pts, len, step: len / (pts.length - 1), at }; }
  const along = (T, s, o) => { const i = clamp(s / T.step, 0, T.pts.length - 1.001), k = Math.floor(i), f = i - k, a = T.pts[k], b = T.pts[k + 1]; o.x = a[0] + (b[0] - a[0]) * f; o.z = a[1] + (b[1] - a[1]) * f; const l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1; o.dx = (b[0] - a[0]) / l; o.dz = (b[1] - a[1]) / l; return o; };
  function flagGeo() {   // a post with a pennant, bright enough to follow from far off; the pennant is white and takes the gate's colour
    const P = [], C = [], c = new THREE.Color(), tri = (a, b, d, hex, k = 1) => { c.set(hex).multiplyScalar(k); for (const v of [a, b, d]) { P.push(...v); C.push(c.r, c.g, c.b); } };
    const r = .07, H = 2.9; for (let i = 0; i < 6; i++) { const a = i / 6 * Math.PI * 2, b = (i + 1) / 6 * Math.PI * 2, A = [Math.cos(a) * r, 0, Math.sin(a) * r], B = [Math.cos(b) * r, 0, Math.sin(b) * r]; tri([A[0], -.4, A[2]], [A[0] * .7, H, A[2] * .7], [B[0], -.4, B[2]], 0x8a5a2e, .8 + .3 * (i % 2)); tri([B[0], -.4, B[2]], [A[0] * .7, H, A[2] * .7], [B[0] * .7, H, B[2] * .7], 0x8a5a2e, .8 + .3 * (i % 2)); }
    for (const [x, y] of [[0, H + .1]]) for (let i = 0; i < 4; i++) { const a = i * Math.PI / 2, b = a + Math.PI / 2; tri([Math.cos(a) * .13, y, Math.sin(a) * .13], [0, y + .17, 0], [Math.cos(b) * .13, y, Math.sin(b) * .13], 0xf2c14a, .85 + .2 * (i % 2)); tri([Math.cos(b) * .13, y, Math.sin(b) * .13], [0, y - .17, 0], [Math.cos(a) * .13, y, Math.sin(a) * .13], 0xb8801c, .85 + .2 * (i % 2)); }
    const seg = [[0, .82], [.42, .62], [.8, .3], [1.12, .02]]; for (let i = 0; i < 3; i++) { const [x0, h0] = seg[i], [x1, h1] = seg[i + 1], z0 = Math.sin(i * 1.7) * .09, z1 = Math.sin((i + 1) * 1.7) * .09, m = H - .5, k = i % 2 ? .82 : 1; const a = [x0, m + h0 / 2, z0], b = [x0, m - h0 / 2, z0], d = [x1, m + h1 / 2, z1], e = [x1, m - h1 / 2, z1]; tri(a, b, d, 0xffffff, k); tri(b, e, d, 0xffffff, k * .92); }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(C, 3)); g.computeVertexNormals(); return g; }
  const WAITING = new THREE.Color(0xf6ead0), NEXT = new THREE.Color(0xf07820), DONE = new THREE.Color(0x35a394);
  function flags(L, T) {   // all the race's flags in one draw. The start's pair always stands; the rest come up out of the ground for a race
    const n = T.gates.length, fm = new THREE.MeshLambertMaterial({ vertexColors: true, flatShading: true, side: THREE.DoubleSide }), im = new THREE.InstancedMesh(flagGeo(), fm, n * 2);
    fm.onBeforeCompile = sh => { sh.vertexShader = sh.vertexShader.replace('#include <color_vertex>', 'vColor = color.r > .7 && color.b > .7 ? color * instanceColor : color;'); };   // only the pennant takes the gate's colour
    im.frustumCulled = false; im.castShadow = true;
    const o = {}, spots = T.gates.flatMap((g, k) => { along(T, T.at[k] * T.step, o); const w = k === 0 || k === n - 1 ? 3 : 2.7; return [-1, 1].map(s => { const x = g[0] - o.dz * w * s, z = g[1] + o.dx * w * s; return { x, z, y: LAND.surf(L, x, z) < 200 ? LAND.surf(L, x, z) : LAND.surf(L, g[0], g[1]), yaw: Math.atan2(o.dx, o.dz), up: 0, gate: k }; }); });
    const m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), e = new THREE.Euler(), v = new V3(), sc = new V3();
    im.userData.set = (t, dt, on, next) => { spots.forEach((s, i) => { const want = on || s.gate === 0 ? 1 : 0; s.up += (want - s.up) * Math.min(1, dt * (5 - s.gate * .25)); const k = s.up; q.setFromEuler(e.set(0, s.yaw + .5 + Math.sin(t * 2.1 + i) * .22 + Math.sin(t * 5.3 + i * 2) * .06, 0)); m4.compose(v.set(s.x, s.y - 3.6 * (1 - k), s.z), q, sc.setScalar(k < .02 ? 1e-4 : s.gate === next && on ? 1.12 + .06 * Math.sin(t * 6) : 1)); im.setMatrixAt(i, m4); im.setColorAt(i, !on ? NEXT : s.gate < next ? DONE : s.gate === next ? NEXT : WAITING); }); im.instanceMatrix.needsUpdate = true; if (im.instanceColor) im.instanceColor.needsUpdate = true; };
    im.userData.set(0, 0, false, 0); return im; }
  let bigEl = null, bigT = 0;
  function big(text, hold = .8) {   // 3, 2, 1, Go! across the middle of the view
    if (typeof document === 'undefined') return; if (!bigEl) { bigEl = document.createElement('div'); bigEl.style.cssText = "position:fixed;left:0;right:0;top:27%;text-align:center;pointer-events:none;z-index:5;font:400 120px/1 'IM Fell English SC',Georgia,serif;color:#fff4dc;-webkit-text-stroke:3px #2b1b0e;paint-order:stroke fill;text-shadow:0 6px 0 #2b1b0e88;opacity:0"; document.body.append(bigEl); }
    bigEl.textContent = text; bigEl.style.fontSize = Math.round(Math.min(168, innerWidth * .92 / (text.length * .52), innerWidth * .3 + 40)) + 'px'; bigEl.getAnimations?.().forEach(a => a.cancel()); bigEl.animate?.([{ opacity: 0, transform: 'scale(1.7)' }, { opacity: 1, transform: 'scale(1)', offset: .22 }, { opacity: 1, transform: 'scale(1)', offset: .7 }, { opacity: 0, transform: 'scale(.9)' }], { duration: hold * 1000, easing: 'ease-out' }); }
  const HERS = 8.5;   // metres a second: Pip's run is 8.2, but he can dash
  function callisto(L, F, f, add) {
    const T = f.track, home = { x: f.x, z: f.z }; let api = null, R = null; const o = {}, jn = JN();
    const n = offering(L, F, makeCallisto, f, { id: f.id || 'callisto', name: 'Callisto', hello: 'wave', lines: f.lines || CALLISTO.lines, when: f.when || CALLISTO.when }, 'Race', a => { api = a; begin(a.W); }); if (!n) return null;
    n.life = (u, d) => { u.play(u.loop === 'lean' || d < 4 ? 'idle' : Math.random() < .5 ? 'lean' : 'idle'); };
    const fl = flags(L, T); add.push(fl); n.race = () => R;
    const y = (W, x, z) => W.surfAt(clamp(x, 0, L.W - .01), clamp(z, 0, L.D - .01));
    const seat = W => (n.solid ||= (W.solids || []).find(q => q[0] === home.x && q[1] === home.z && q[2] === n.r) || [0, 0, 0]);
    function begin(W) {
      if (R) return; seat(W); n.solid[2] = 0; along(T, 0, o); const nx = -o.dz, nz = o.dx;
      // both to the line: he on her left, where the next flags are plain to see
      R = { t: -3.4, s: 0, v: 0, next: 1, mine: 0, count: 4, start: { x: o.x - nx * 1.25, z: o.z - nz * 1.25 }, hers: { x: o.x + nx * 1.25, z: o.z + nz * 1.25 }, yaw: Math.atan2(o.dx, o.dz), from: { x: n.m.position.x, z: n.m.position.z }, pf: { x: W.pip.position.x, z: W.pip.position.z } };
      n.still = true; n.offer = null; n.talk0 = n.talk; n.talk = -1; n.m.userData.play('idle'); W.target = null; if (HUDON()) HUD.goal?.(null); }
    const target = k => { const g = T.gates[Math.min(k, T.gates.length - 1)]; return { x: g[0], y: LAND.surf(L, g[0], g[1]) + 1.5, z: g[1] }; };
    function over(W, won) {
      const u = n.m.userData; R.done = won ? 'won' : 'lost'; R.end = 0; n.moving = false; const flag = f.flag || 'race.won', first = jn && !jn.has(flag); SND(won ? 'find' : 'sign');
      if (won) { if (jn) { jn.set(flag); jn.set('race.won'); jn.add('race.wins'); } const coins = first || !jn ? 25 : 5; W.coins += coins - 1; api.give('coin'); big('You win!', 1.8); MODELS.pipPlay(W.pip, 'victory'); api.say(first ? 'Ha! Nobody beats me. Here, 25 coins, fair and square!' : 'Beaten again! Here, ' + coins + ' coins. Same time tomorrow?', n.name); u.play('cheer'); }
      else { big('So close!', 1.6); api.say(R.gap > 12 ? 'All ears and no fox! Try a dash on the straights.' : 'By a whisker! Go on, one more try.', n.name); u.play('wave'); }
      if (HUDON()) HUD.goal?.(null);
    }
    n.run = (dt, t, d, W) => {
      const m = n.m, u = m.userData, p = W.pip.position; fl.userData.set(t, dt, !!R && !R.done, R ? R.next : 0); if (!R) return; R.t += dt;
      if (R.t < 0) {   // to the line, then 3, 2, 1
        const k = sm((R.t + 3.4) / .75); p.x = lerp(R.pf.x, R.start.x, k); p.z = lerp(R.pf.z, R.start.z, k); W.vel?.set(0, 0, 0); W.dashT = 0; W.pip.rotation.y += wrap(R.yaw - W.pip.rotation.y) * Math.min(1, dt * 7); W.lastMoving = k < 1; if (view) view.yaw += wrap(R.yaw + Math.PI - view.yaw) * Math.min(1, dt * 3.2);
        m.position.x = lerp(R.from.x, R.hers.x, k); m.position.z = lerp(R.from.z, R.hers.z, k); m.position.y = y(W, m.position.x, m.position.z); m.rotation.y += wrap((k < .9 ? Math.atan2(R.hers.x - R.from.x, R.hers.z - R.from.z) : R.yaw) - m.rotation.y) * Math.min(1, dt * 8); n.moving = k < 1; u.play(k < 1 ? 'idle' : 'ready');
        const c = Math.ceil(-R.t / .8); if (c < R.count && c <= 3 && c > 0) { R.count = c; big(String(c), .78); SND('sign'); } return; }
      if (!R.go) { R.go = true; big('Go!', .9); SND('swing'); u.play('idle'); if (HUDON()) HUD.goal?.('Follow the flags!', target(1)); }
      // Pip's progress: how far along the line he is, by the last flags he passed
      if (!R.done) {
        const g = T.gates[R.next], dg = Math.hypot(p.x - g[0], p.z - g[1]); R.mine = Math.max(T.at[R.next - 1] * T.step, T.at[R.next] * T.step - dg);
        if (dg < (R.next === T.gates.length - 1 ? 2.6 : 3.6)) { R.next++; if (R.next < T.gates.length) { SND('coin'); if (HUDON()) HUD.goal?.('Follow the flags!', target(R.next)); } }
        if (R.next >= T.gates.length) { over(W, true); }
        else if (R.t > 90 || W.leaving) { R.gap = 99; over(W, false); } }
      // her own run
      const ahead = R.s - R.mine, want = R.done === 'won' ? 4.5 : ahead > 26 ? 4.4 : ahead > 12 ? 6.4 : ahead > 5 ? 7.7 : ahead < -14 ? 9.9 : ahead < -5 ? 9.2 : HERS;
      R.v += clamp(want - R.v, -7 * dt, 11 * dt); if (R.s < T.len) { R.s = Math.min(T.len, R.s + R.v * dt); along(T, R.s, o); const e = sm(R.s / 9) * sm((T.len - R.s) / 5 + .2), side = 1.25 * (1 - e) + .5 * e; m.position.x = o.x - o.dz * side; m.position.z = o.z + o.dx * side; const gy = y(W, m.position.x, m.position.z); m.position.y += (gy - m.position.y) * Math.min(1, dt * 16);
        m.rotation.y += wrap(Math.atan2(o.dx, o.dz) - m.rotation.y) * Math.min(1, dt * 12); n.moving = true; u.wantLook = ahead > 12 ? u.wantLook : null; if (R.s >= T.len && !R.done) { R.gap = T.len - R.mine; over(W, false); } return; }
      // the end: she catches her breath, then walks back to her spot
      R.end = (R.end || 0) + dt; R.v = 0; const hx = home.x - m.position.x, hz = home.z - m.position.z, h = Math.hypot(hx, hz);
      if (R.end < 2.2 || !R.done) { n.moving = false; if (d > .5) m.rotation.y += wrap(Math.atan2(p.x - m.position.x, p.z - m.position.z) - m.rotation.y) * Math.min(1, dt * 4); return; }
      if (h > .15 && R.end < 14) { const sp = Math.min(1.9, h * 3) * dt; m.position.x += hx / h * sp; m.position.z += hz / h * sp; m.position.y = y(W, m.position.x, m.position.z); m.rotation.y += wrap(Math.atan2(hx, hz) - m.rotation.y) * Math.min(1, dt * 6); n.moving = true; return; }
      m.position.x = home.x; m.position.z = home.z; m.position.y = y(W, home.x, home.z); n.moving = false; n.still = false; n.talk = n.talk0; n.solid[2] = n.r; R = null; n.offer = { label: 'Race', act: a => { api = a; begin(a.W); } };
    };
    return n;
  }
  const CALLISTO = {
    lines: ["Oh, a mapmaker! I'm Callisto. I range these paths, and I've never lost a race on them.",
            'See the flags? Once round, between every pair. A dash helps on the straights. Ready when you are!'],
    when: [{ if: 'race.won', lines: ['There you are, fast paws! I want another go round those flags.'] }]
  };

  /* ---------- Europa's thread ----------
     She dyes Pip's scarf from her patchwork's colours. Only the scarf's part of Pip's painted picture is changed: it is
     found by its teal, and each painted shade moves to the same shade of the new colour. A dye once bought is Pip's. */
  const DYES = [{ k: 'teal', name: 'Teal', hex: 0x2fa08b, price: 0 }, { k: 'crimson', name: 'Crimson', hex: 0xd02c40, price: 8 }, { k: 'gold', name: 'Marigold', hex: 0xffc03a, price: 8 }, { k: 'river', name: 'River blue', hex: 0x2f7fc4, price: 8 }, { k: 'plum', name: 'Plum', hex: 0x8e4096, price: 8 }, { k: 'moss', name: 'Moss', hex: 0x86a83a, price: 8 }];
  const scarfNow = () => { const jn = JN(); return DYES[clamp(jn ? jn.get('scarf') : 0, 0, DYES.length - 1)]; };
  function keepScarf(k) { const jn = JN(); if (!jn) return; const i = DYES.findIndex(d => d.k === k); if (jn.put) jn.put('scarf', i); else jn.add('scarf', i - jn.get('scarf')); }
  function scarf(pip, k) {
    const dye = DYES.find(d => d.k === k) || DYES[0], seen = new Set(), sword = pip.userData.J && pip.userData.J.sword;
    pip.traverse(o => { if (!o.isMesh || !o.material) return; for (let q = o; q; q = q.parent) if (q === sword) return; const t = o.material.map; if (!t || seen.has(t)) return; seen.add(t);
      const S = t.userData.scarf ||= { src: t.image, k: 'teal' }; S.want = dye.k; const go = () => { if (S.want !== dye.k || S.k === dye.k) return; S.k = dye.k; retint(t, S, dye); };
      const im = S.src ||= t.image; if (im && (im.complete === undefined || im.complete) && im.width) go(); else { const wait = () => { S.src ||= t.image; if (S.src && S.src.complete && S.src.width) go(); else setTimeout(wait, 60); }; wait(); } });
  }
  function retint(t, S, dye) {
    const w = S.src.width, h = S.src.height; if (!S.px) { const c = S.c = document.createElement('canvas'); c.width = w; c.height = h; const g = S.g = c.getContext('2d', { willReadFrequently: true }); g.drawImage(S.src, 0, 0); S.px = g.getImageData(0, 0, w, h).data.slice(); S.id = g.getImageData(0, 0, w, h);
      // how much each point is scarf: its hue is teal and it has some colour in it
      const M = S.m = new Uint8Array(w * h); let sum = 0, n = 0; for (let i = 0; i < w * h; i++) { const r = S.px[i * 4], gg = S.px[i * 4 + 1], b = S.px[i * 4 + 2], hi = Math.max(r, gg, b), lo = Math.min(r, gg, b), sat = hi ? (hi - lo) / hi : 0; if (hi < 18 || r !== lo) continue; const hue = gg >= b ? 120 + 60 * (b - r) / (hi - r || 1) : 240 - 60 * (gg - r) / (hi - r || 1);
        const k = clamp(1 - (Math.abs(hue - 170) - 20) / 14, 0, 1) * clamp((sat - .16) / .16, 0, 1); M[i] = k * 255; if (k > .9) { sum += .3 * r + .59 * gg + .11 * b; n++; } } S.lum = n ? sum / n : 110; S.n = n; }
    const D = S.id.data, P = S.px, col = [dye.hex >> 16, dye.hex >> 8 & 255, dye.hex & 255];
    for (let i = 0; i < S.m.length; i++) { const k = S.m[i] / 255, j = i * 4; for (let q = 0; q < 3; q++) { let v = P[j + q]; if (k && dye.k !== 'teal') { const L = (.3 * P[j] + .59 * P[j + 1] + .11 * P[j + 2]) / S.lum, a = col[q] * L * .84, over = Math.max(0, L - 1.3) * 60; v += (Math.min(255, a + over) - v) * k; } D[j + q] = v; } }
    S.g.putImageData(S.id, 0, 0); t.image = S.c; t.needsUpdate = true;
  }
  let panel = null, PK = null;
  function dyePanel() {
    if (panel) return panel; const st = document.createElement('style'); st.textContent = `
#pipDye{position:fixed;inset:auto 0 0 0;z-index:15;display:none;justify-content:center;font-family:Fredoka,ui-rounded,system-ui,sans-serif;color:#2b1b0e;pointer-events:none}#pipDye.on{display:flex;animation:dyeIn .25s cubic-bezier(.2,1.2,.4,1)}@keyframes dyeIn{0%{transform:translateY(40%);opacity:0}}
#pipDye .sheet{pointer-events:auto;width:min(100%,470px);background:#f8ebcb;padding:18px 18px calc(18px + env(safe-area-inset-bottom,0px));clip-path:polygon(0 7px,9% 0,24% 5px,46% 1px,71% 6px,90% 1px,100% 8px,100% 100%,0 100%);box-shadow:inset 0 0 28px #b98a4a55}
#pipDye .row{display:flex;justify-content:space-between;align-items:center;gap:6px}#pipDye b{font:400 26px/1 'IM Fell English SC',Georgia,serif}#pipDye .have{display:flex;align-items:center;gap:6px;font-size:20px;font-weight:600}#pipDye .have i{width:18px;height:18px;background:radial-gradient(circle at 35% 30%,#ffe89a,#f2c14a 45%,#b57a1c);border-radius:50%}
#pipDye .dyes{display:grid;grid-template-columns:repeat(6,1fr);gap:6px;margin:12px 0 14px}#pipDye .dye{height:58px;border:0;padding:0;background:none;cursor:pointer;position:relative}#pipDye .dye i{position:absolute;inset:3px;background:linear-gradient(155deg,color-mix(in srgb,var(--c),#fff 24%) 0 34%,var(--c) 34% 68%,color-mix(in srgb,var(--c),#000 24%) 68%);clip-path:polygon(50% 0,93% 25%,93% 75%,50% 100%,7% 75%,7% 25%)}
#pipDye .dye.at::before{content:'';position:absolute;inset:-3px;background:#2b1b0e;clip-path:polygon(50% 0,93% 25%,93% 75%,50% 100%,7% 75%,7% 25%)}#pipDye .dye:focus-visible{outline:3px solid #2f9c8c}
#pipDye .go{flex:1;height:54px;border:0;cursor:pointer;font:600 20px/1 Fredoka,system-ui,sans-serif;color:#fff8ea;background:linear-gradient(170deg,#ef8630 50%,#d9621a 50%);clip-path:polygon(9px 0,calc(100% - 9px) 0,100% 50%,calc(100% - 9px) 100%,9px 100%,0 50%)}#pipDye .go.poor{background:#e3d2a8;color:#6b4a2b}#pipDye .no{height:54px;border:0;background:none;font:600 18px/1 Fredoka,system-ui,sans-serif;color:#6b4a2b;padding:0 14px;cursor:pointer}
@media (min-aspect-ratio:1/1){#pipDye{inset:auto max(5vw,env(safe-area-inset-right,0px)) 9vh auto}#pipDye .sheet{width:380px;padding-bottom:18px;clip-path:polygon(0 7px,9% 0,24% 5px,46% 1px,71% 6px,90% 1px,100% 8px,99% 96%,92% 100%,60% 98%,34% 100%,8% 98%,1% 100%)}}`;
    document.head.append(st); panel = document.createElement('div'); panel.id = 'pipDye'; panel.setAttribute('role', 'dialog'); panel.setAttribute('aria-label', "Dye Pip's scarf");
    panel.innerHTML = `<div class="sheet"><div class="row"><b></b><span class="have"><i></i><span></span></span></div><div class="dyes">${DYES.map((d, i) => `<button class="dye" data-i="${i}" aria-label="${d.name}" style="--c:#${d.hex.toString(16).padStart(6, '0')}"><i></i></button>`).join('')}</div><div class="row"><button class="no">Leave it</button><button class="go"></button></div></div>`; document.body.append(panel);
    const on = (el, f) => el.addEventListener('click', e => { e.stopPropagation(); f(); }); panel.querySelectorAll('.dye').forEach(b => on(b, () => PK && PK.pick(+b.dataset.i))); on(panel.querySelector('.no'), () => PK && PK.close(false)); on(panel.querySelector('.go'), () => PK && PK.close(true)); panel.addEventListener('pointerdown', e => e.stopPropagation());
    addEventListener('keydown', e => { if (!PK) return; const k = e.key; if (/^Arrow(Left|Right)$/.test(k)) PK.pick((PK.i + (k === 'ArrowRight' ? 1 : DYES.length - 1)) % DYES.length); else if (k === 'Enter' || k === 'e') PK.close(true); else if (k === 'Escape') PK.close(false); else return; e.preventDefault(); e.stopImmediatePropagation(); }, true); return panel; }
  function openDyes(n, a) {
    const W = a.W, jn = JN(), el = dyePanel(), was = scarfNow(); if (PK) return; if (HUDON()) HUD.hold?.('dye', true); W.target = null; W.vel?.set(0, 0, 0);
    const own = d => !d.price || (jn && jn.has('dye.' + d.k)), show = () => { const d = DYES[PK.i], have = own(d), can = have || W.coins >= d.price; el.querySelector('b').textContent = d.name; el.querySelector('.have span').textContent = W.coins; el.querySelectorAll('.dye').forEach((b, i) => b.classList.toggle('at', i === PK.i)); const g = el.querySelector('.go'); g.textContent = !can ? (d.price - W.coins) + ' more coins' : d.k === was.k ? 'Keep it' : have ? 'Tie it on' : 'Dye it · ' + d.price + ' coins'; g.classList.toggle('poor', !can); };
    PK = { i: DYES.indexOf(was), pick(i) { PK.i = i; scarf(W.pip, DYES[i].k); SND('sign', { gain: .5 }); n.m.userData.play('snip'); show(); },
      close(yes) { const d = DYES[PK.i], have = own(d); if (yes && !have && W.coins < d.price) { show(); return; }
        if (yes) { if (!have) { W.coins -= d.price + 1; if (jn) jn.set('dye.' + d.k); a.give('coin'); } keepScarf(d.k); scarf(W.pip, d.k); if (d.k !== was.k) { MODELS.pipPlay(W.pip, 'victory'); a.say(d.name + '! That suits you.', n.name); n.m.userData.play('nod'); } } else scarf(W.pip, was.k);
        PK = null; el.classList.remove('on'); if (HUDON()) HUD.hold?.('dye', false); } }; el.classList.add('on'); show(); }
  const EUROPA = {
    lines: ["Hello, little fox! I'm Europa. I mend, I weave, I dye.", 'That scarf has seen some weather. A few coins and I can dye it any colour in my skirt.'],
    when: [{ if: 'met.europa', lines: ['Back again? Let me see that scarf.'] }]
  };
  function europa(L, F, f) {
    const n = offering(L, F, makeEuropa, f, { id: f.id || 'europa', name: 'Europa', hello: 'wave', lines: f.lines || EUROPA.lines, when: f.when || EUROPA.when }, 'Dye scarf', a => openDyes(n, a)); if (!n) return null;
    n.life = (u, d) => { if (d > 4.5 && Math.random() < .55) u.play('snip'); else u.play(u.loop === 'lean' ? 'idle' : 'lean'); }; // while he chooses, Pip turns to face the view and it comes in close, so the scarf is plain to see
    let zoom = 1;
    n.run = (dt, t, d, W) => { const cam = n.m.userData.cam; if (cam && (PK || zoom > 1.001)) { zoom += ((PK ? 2.1 : 1) - zoom) * Math.min(1, dt * 5); if (!PK && zoom < 1.004) zoom = 1; cam.zoom = zoom; cam.updateProjectionMatrix(); }
      if (PK) { W.vel?.set(0, 0, 0); W.target = null; if (cam) W.pip.rotation.y += wrap(Math.atan2(cam.position.x - W.pip.position.x, cam.position.z - W.pip.position.z) + .25 - W.pip.rotation.y) * Math.min(1, dt * 6); } }; return n; }

  // once per level load (shared/play.js): Pip wears the scarf he chose
  let view = null;   // the player's own view (shared/play.js): the race turns it to face down the course
  function enter(W, cam) { view = cam || null; const k = scarfNow().k; if (k !== 'teal') scarf(W.pip, k); }

  const api = { place, clear: clearOf, tweak: tweakOf, finish, enter, scarf, DYES, scarfNow, ruins, ruinMesh, makeCallisto, makeEuropa, BLADES, setBlade, has, data, columns, inflate, picture, paintMat };
  if (typeof window !== 'undefined') window.CAST_TEST = { CAST: api, THREE };
  return api;
})();
