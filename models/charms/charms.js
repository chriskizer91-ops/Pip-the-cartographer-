/* ======================= CHARMS: Ember Acorn + Gale Feather (magic items for Pip). Each is a faceted game shape fitted to its sheet (B),
   sculpted dense (1.16 million triangles for the pair), painted from the art and baked back onto these game shapes and ONE shared atlas
   (nearest filtering). The atlas alpha is a glow mask (the acorn's cracks, the feather's soft glow); a swatch strip under the atlas holds
   the fire-trail and wind-ribbon colours read from the art. Paste after the other model code in app.js.
   Needs: THREE, TEX (window.__TEX with charms_atlas, charms_mesh, charms_rig), tex(key). Both face +z.
   makeEmberAcorn(): origin at the centre of the acorn body, 0.5 units tall (stem tip +.31, point -.20). anim = cracks pulse and flicker;
     play('throw') = tumble forward + a short trail of flame flecks streaming behind it (along userData.trailDir, default -z = behind
     a throw toward +z; the flecks live in the acorn's own space, so when the game moves the acorn forward they are left behind).
   makeGaleFeather(): origin at the middle of the quill, 0.9 units tall. anim = soft glow shimmer + a little flutter; the wind ribbons
     (an optional part: userData.ribbons, hide it with userData.showRibbons(false)) orbit the feather; play('gust') flares them out and
     streams them along userData.gustDir (default +x, as in the gust drawing), with a glow flash.
   setFlash(0..1) = hit tint (same as the creatures). Pickup spin and bob are left to the scene. ======================= */
let CHARMS_ATLAS = null, CHARMS_PARTS = null, CHARMS_RIG = null;
function charmsInit() {
  if (CHARMS_PARTS) return;
  CHARMS_ATLAS = tex('charms_atlas', 1); CHARMS_ATLAS.wrapS = CHARMS_ATLAS.wrapT = THREE.ClampToEdgeWrapping;
  CHARMS_RIG = JSON.parse(TEX.charms_rig); CHARMS_PARTS = charmsReadMesh();
}
function charmsReadMesh() {
  const s = atob(TEX.charms_mesh.slice(TEX.charms_mesh.indexOf(',') + 1)), a = new Uint8Array(s.length); for (let i = 0; i < s.length; i++) a[i] = s.charCodeAt(i);
  const dv = new DataView(a.buffer), n = dv.getUint32(4, true), out = {}; let o = 8;
  for (let k = 0; k < n; k++) {
    let name = ''; for (let i = 0; i < 8; i++) if (a[o + i]) name += String.fromCharCode(a[o + i]); o += 8;
    const nv = dv.getUint32(o, true), nt = dv.getUint32(o + 4, true); o += 8;
    const pos = new Float32Array(nv * 3), uv = new Float32Array(nv * 2), idx = new Uint16Array(nt * 3);
    for (let i = 0; i < nv * 3; i++, o += 2) pos[i] = dv.getInt16(o, true) / 8192;
    for (let i = 0; i < nv * 2; i++, o += 2) uv[i] = dv.getUint16(o, true) / 65535;
    for (let i = 0; i < nt * 3; i++, o += 2) idx[i] = dv.getUint16(o, true);
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
    g.setAttribute('color', new THREE.BufferAttribute(new Uint8Array(nv * 3).fill(255), 3, true));   // lets "Show triangles" find these meshes
    g.setIndex(new THREE.BufferAttribute(idx, 1)); g.computeVertexNormals(); g.computeBoundingSphere();
    out[name] = { geo: g, tris: nt };
  }
  return out;
}
const charmsTris = key => { const T = JSON.parse(TEX.charms_rig).tris; return key === 'acorn' ? T.acorn : T.feather + T.rib0 + T.rib1 + T.rib2 + T.shards; };
// Pip's baked look (art shading kept, uLit of the scene light, dithered fade) + hit flash + glow from the atlas alpha
// (255 = no glow, 55 = full). uGlow scales the glow, uTint is the glow's colour (warm ember / cool wind); opt.double = both sides, opt.clear = see-through (wind ribbons), opt.lit = scene light share.
function makeCharmsMat(opt = {}) {
  const m = new THREE.MeshLambertMaterial({ map: CHARMS_ATLAS, flatShading: true, side: opt.double ? THREE.DoubleSide : THREE.FrontSide,
    transparent: !!opt.clear, opacity: opt.clear ? opt.clear : 1, depthWrite: !opt.clear });
  m.userData.u = { uFade: { value: 1 }, uLit: { value: opt.lit ?? .3 }, uFlash: { value: 0 }, uGlow: { value: opt.glow ?? 0 }, uTint: { value: new THREE.Color(...(opt.tint || [.5, .32, .06])) } };
  m.onBeforeCompile = sh => {
    Object.assign(sh.uniforms, m.userData.u);
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', `#include <common>
uniform float uFade, uLit, uFlash, uGlow; uniform vec3 uTint;
float bay(vec2 p){ ivec2 q = ivec2(mod(p, 4.0)); int i = q.x + q.y * 4;
  float m[16] = float[16](0.,8.,2.,10.,12.,4.,14.,6.,3.,11.,1.,9.,15.,7.,13.,5.); return (m[i] + .5) / 16.; }`)
      .replace('#include <map_fragment>', `#include <map_fragment>
float gm = clamp((1. - sampledDiffuseColor.a) / .784, 0., 1.); diffuseColor.a = opacity;
if (uFade < .999 && bay(gl_FragCoord.xy) > uFade) discard;`)
      .replace('#include <opaque_fragment>', `outgoingLight = mix(diffuseColor.rgb, outgoingLight, uLit);
outgoingLight += (diffuseColor.rgb * 1.2 + uTint) * gm * uGlow;
outgoingLight = mix(outgoingLight, vec3(1., .38, .16), uFlash * .6);
#include <opaque_fragment>`);
  };
  m.customProgramCacheKey = () => 'charmsBake' + (opt.double ? 'D' : '') + (opt.clear ? 'C' : '');
  return m;
}
const _charmsV = new THREE.Vector3(), _charmsQ = new THREE.Quaternion(), _charmsE = new THREE.Euler();
/* ---------------- Ember Acorn ---------------- */
const CHARMS_FLECKS = 36;
function makeEmberAcorn() {
  charmsInit();
  const root = new THREE.Group(), body = new THREE.Group(); body.rotation.order = 'ZXY'; root.add(body);
  const mat = makeCharmsMat({ glow: .7 }), P = CHARMS_PARTS.acorn; body.add(new THREE.Mesh(P.geo, mat));
  // flame flecks: one merged mesh of small faceted diamonds, positions rewritten each frame; colour = trail swatch by age (hot -> cool)
  const N = CHARMS_FLECKS, pos = new Float32Array(N * 24 * 3), uv = new Float32Array(N * 24 * 2), nrm = new Float32Array(N * 24 * 3).fill(.577);
  const fg = new THREE.BufferGeometry(); fg.setAttribute('position', new THREE.BufferAttribute(pos, 3)); fg.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
  fg.setAttribute('normal', new THREE.BufferAttribute(nrm, 3)); fg.setAttribute('color', new THREE.BufferAttribute(new Uint8Array(N * 24 * 3).fill(255), 3, true));
  fg.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 4);
  const fmat = makeCharmsMat({ glow: .3, lit: .1 }), trail = new THREE.Mesh(fg, fmat); trail.frustumCulled = false; root.add(trail);
  const flecks = []; for (let i = 0; i < N; i++) flecks.push({ on: false, p: new THREE.Vector3(), v: new THREE.Vector3(), age: 0, life: 1, s: 0, q: new THREE.Quaternion() });
  root.userData = { body, mat, fmat, trail, flecks, emit: 0, act: null, actT: 0, spin: 0, trailDir: new THREE.Vector3(0, 0, -1), trailSpeed: 2.4,
    tris: P.tris, fxTris: N * 8, pieces: 2,       // fxTris: the flame-fleck trail, drawn only while it is alight
    anim: (m, t, moving, dt) => charmsAnimAcorn(root, t, dt),
    play: name => { if (name === 'throw') { const u = root.userData; u.act = 'throw'; u.actT = 0; u.emit = 0; } },
    setFlash: v => { mat.userData.u.uFlash.value = Math.max(0, Math.min(1, v)); } };
  return root;
}
const _charmsX = new THREE.Vector3(1, 0, 0), _charmsD = new THREE.Vector3(), _charmsR = new THREE.Quaternion();
function charmsAlign(q, dir, roll) { _charmsD.copy(dir).normalize(); q.setFromUnitVectors(_charmsX, _charmsD); q.multiply(_charmsR.setFromAxisAngle(_charmsX, roll)); }
const CHARMS_OCTA = [[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]];
const CHARMS_OCTA_FACES = [[0, 2, 4], [2, 1, 4], [1, 3, 4], [3, 0, 4], [2, 0, 5], [1, 2, 5], [3, 1, 5], [0, 3, 5]];
function charmsAnimAcorn(root, t, dt) {
  const u = root.userData, P = u.pose, R = CHARMS_RIG;     // u.pose = test hook { t, act, at, still, tumble:[rx,ry,rz] }
  const tt = P && P.t !== undefined ? P.t : t;
  // cracks: a slow pulse with a quick flicker on top
  u.mat.userData.u.uGlow.value = P && P.still ? .55 : .55 + .28 * Math.sin(tt * 2.6) + .1 * Math.sin(tt * 9.3 + 1.7) * Math.sin(tt * 3.1);
  // throw: tip forward (cap leading, as in the throw drawing) and spin fast about its own axis while the flame trail streams out
  let k = 0, at = 0; const act = P && P.act ? P.act : u.act;
  if (act === 'throw') {
    if (P && P.act) at = P.at; else { u.actT += dt; at = u.actT; if (at > 1.15) u.act = null; }
    k = Math.min(1, at / .12) * Math.min(1, Math.max(0, (1.15 - at) / .25));
  }
  if (P && P.tumble) u.body.rotation.set(P.tumble[0], P.tumble[1], P.tumble[2]);
  else {
    if (!P) u.spin += dt * (1.2 + 13 * k);
    u.body.rotation.set(.6 * k, P ? (P.spin || 0) : u.spin * (k > 0 ? 1 : 0) % (Math.PI * 2), 0);
    if (k === 0 && !P) { u.spin = 0; u.body.rotation.y = 0; }
  }
  // flecks: spawn while throwing, drift along trailDir, rise a little, shrink and cool from yellow-white to deep orange
  const F = u.flecks;
  if (P && P.act === 'throw') {            // frozen frame for the proof pictures: lay out a trail as it would be at time at
    const rng = i => { const x = Math.sin(i * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };
    for (let i = 0; i < F.length; i++) {
      const f = F[i], born = i * .024, age = at - born; f.life = .38 + .22 * rng(i);
      f.on = age > 0 && age < f.life; if (!f.on) continue; f.age = age;
      const sp = 1 - Math.exp(-2.2 * age);    // the same drag as the live trail
      f.p.set((rng(i + 7) - .5) * .13, (rng(i + 3) - .5) * .13 + age * age * .2 + sp * .12, (rng(i + 5) - .5) * .13).addScaledVector(u.trailDir, sp / 2.2 * u.trailSpeed * (.75 + .5 * rng(i + 9)));
      f.s = .026 + .03 * rng(i + 11); charmsAlign(f.q, u.trailDir, rng(i) * 6);
    }
  } else {
    if (k > .2) { u.emit += dt * 45; while (u.emit >= 1) { u.emit -= 1; const f = F.find(x => !x.on); if (!f) break;
      f.on = true; f.age = 0; f.life = .38 + Math.random() * .25; f.s = .026 + Math.random() * .03;
      f.p.set((Math.random() - .5) * .14, (Math.random() - .5) * .14, (Math.random() - .5) * .14);
      f.v.copy(u.trailDir).multiplyScalar(u.trailSpeed * (.75 + .5 * Math.random())).add(_charmsV.set((Math.random() - .5) * .5, .25 + Math.random() * .3, (Math.random() - .5) * .5));
      charmsAlign(f.q, f.v, Math.random() * 6); } }
    for (const f of F) if (f.on) { f.age += dt; if (f.age >= f.life) { f.on = false; continue; } f.p.addScaledVector(f.v, dt); f.v.multiplyScalar(Math.max(0, 1 - 2.2 * dt)); f.v.y += .4 * dt; }
  }
  const pos = u.trail.geometry.attributes.position.array, uv = u.trail.geometry.attributes.uv.array, TU = R.trailUV;
  for (let i = 0; i < F.length; i++) {
    const f = F[i], a = f.on ? f.age / f.life : 1, s = f.on ? f.s * Math.pow(1 - a, .6) : 0, c = TU[Math.min(TU.length - 1, Math.floor(a * TU.length))];
    for (let j = 0; j < 8; j++) for (let e = 0; e < 3; e++) {
      const o = (i * 24 + j * 3 + e), q = CHARMS_OCTA[CHARMS_OCTA_FACES[j][e]];
      _charmsV.set(q[0] * s * 2.2, q[1] * s, q[2] * s * .7).applyQuaternion(f.q).add(f.p);     // stretched along the trail
      pos[o * 3] = _charmsV.x; pos[o * 3 + 1] = _charmsV.y; pos[o * 3 + 2] = _charmsV.z; uv[o * 2] = c[0]; uv[o * 2 + 1] = c[1];
    }
  }
  u.trail.geometry.attributes.position.needsUpdate = true; u.trail.geometry.attributes.uv.needsUpdate = true; u.trail.visible = F.some(f => f.on);
}
/* ---------------- Gale Feather ---------------- */
function makeGaleFeather() {
  charmsInit();
  const root = new THREE.Group(), body = new THREE.Group(), ribbons = new THREE.Group(); root.add(body); root.add(ribbons);
  const COOL = [.16, .3, .45], mat = makeCharmsMat({ double: true, glow: .3, tint: COOL }), rmat = makeCharmsMat({ double: true, clear: .8, glow: .4, lit: .2, tint: COOL });
  body.add(new THREE.Mesh(CHARMS_PARTS.feather.geo, mat));
  const ribs = [];
  for (const n of ['rib0', 'rib1', 'rib2', 'shards']) { const g = new THREE.Group(), me = new THREE.Mesh(CHARMS_PARTS[n].geo, rmat); me.renderOrder = 2; g.add(me); ribbons.add(g); ribs.push(g); }
  root.userData = { body, ribbons, ribs, mat, rmat, act: null, actT: 0, orbit: 0, gustDir: new THREE.Vector3(1, 0, 0),
    tris: charmsTris('feather'), pieces: 5,
    anim: (m, t, moving, dt) => charmsAnimFeather(root, t, dt),
    play: name => { if (name === 'gust') { const u = root.userData; u.act = 'gust'; u.actT = 0; } },
    showRibbons: on => { ribbons.visible = on; },
    setFlash: v => { mat.userData.u.uFlash.value = rmat.userData.u.uFlash.value = Math.max(0, Math.min(1, v)); } };
  return root;
}
function charmsAnimFeather(root, t, dt) {
  const u = root.userData, P = u.pose;                     // u.pose = test hook { t, act, at, still }
  const tt = P && P.t !== undefined ? P.t : t, still = P && P.still;
  let k = 0; const act = P && P.act ? P.act : u.act;
  if (act === 'gust') {
    let at; if (P && P.act) at = P.at; else { u.actT += dt; at = u.actT; if (at > 1.0) u.act = null; }
    k = Math.min(1, at / .1) * Math.min(1, Math.max(0, (1.0 - at) / .45));
  }
  // feather: soft shimmer and a little flutter (it leans into the gust)
  u.mat.userData.u.uGlow.value = still ? .3 : .28 + .07 * Math.sin(tt * 2.1) + .5 * k;
  u.body.rotation.set(still ? 0 : Math.sin(tt * 1.7) * .04, still ? 0 : Math.sin(tt * 1.1) * .06, still ? 0 : Math.sin(tt * 2.3) * .035 - .1 * k);
  // ribbons: orbit the feather, each at its own pace and bob; the gust spins them up, flares them out and streams them along gustDir
  if (!P) u.orbit += dt * (1.1 + 5 * k);
  const orb = P ? (P.orbit || 0) : u.orbit;
  u.ribbons.rotation.y = still ? 0 : orb;
  u.ribs.forEach((g, i) => {
    const lag = Math.max(0, k - i * .08), fl = still ? 0 : lag;
    g.rotation.y = still ? 0 : Math.sin(tt * (.7 + i * .23) + i) * .25 + orb * (i % 2 ? .35 : -.2);
    g.position.set(0, still ? 0 : Math.sin(tt * (1.3 + i * .4) + i * 2) * .025, 0);
    g.scale.set(1 + .55 * fl, 1 + .2 * fl, 1 + .55 * fl); g.rotation.z = (i % 2 ? .35 : -.3) * fl;
  });
  // stream: offset in the feather's own frame along gustDir (undo the orbit so the stream keeps its direction)
  _charmsV.copy(u.gustDir).multiplyScalar(.12 * k).applyAxisAngle(THREE.Object3D.DEFAULT_UP, -u.ribbons.rotation.y);
  u.ribs.forEach((g, i) => g.position.addScaledVector(_charmsV, 1 + i * .25));
  u.rmat.userData.u.uGlow.value = .4 + .6 * k; u.rmat.opacity = .8 + .15 * k;
}
const CHARMS_LIST = [
  { key: 'emberAcorn', label: 'Ember Acorn', make: makeEmberAcorn, get tris() { return charmsTris('acorn'); }, acts: ['throw'] },
  { key: 'galeFeather', label: 'Gale Feather', make: makeGaleFeather, get tris() { return charmsTris('feather'); }, acts: ['gust'] }
];
