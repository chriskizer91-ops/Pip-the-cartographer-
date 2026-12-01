/* ======================= COVEFOLK: Conch Cove folk: Odo the otter miller, Snapclaw the sandstone hermit crab, Shellback the ferry turtle
   Every model here was fitted to Christopher's reference art (the C1, C2 and C3 sheets), sculpted dense (6,542,256 triangles for the group),
   painted from the art and baked onto these faceted game shapes and ONE shared atlas (nearest filtering).
   The atlas alpha is a glow mask (255 = none, 55 = full), raised by each material's uGlow.
   Built one model at a time (models/covefolk/<model>/), then packed together by tools/epic/pack.py.
   Needs: THREE, window.__TEX (keys covefolk_atlas, covefolk_mesh, covefolk_rig), tex(key). Everything faces +z, base at y = 0, 1 unit = 1 m.
   Pieces are named '<model>.<piece>'. Each make<Thing>() returns a THREE.Group with
   userData = { tris, pieces, parts, anim(root, t, moving, dt), play(name), setFlash(v), setFade(v), floor? }.
   userData.pose (set by the proof scripts) freezes a frame: { t, still, act, at, ... }.
   makeOdo(): otter miller NPC, 2.7 m to the hat top; parts body, head, hat, armL (holds the sack rope), armR, legL, legR, tail, sack, flag (hidden except in its one-shot); no floor; one-shots wave, talk, nod, flag
   makeSnapclaw(): shell block 1.2 m wide, 1.34 m tall standing; pieces shell, gap, body, eyes, claws + pincer fingers, 8 legs; no floor; one-shots popout, pinch, hurt; walk = sideways scuttle; userData.setTucked(bool)
   makeShellback(): ferry turtle, 3.5 m nose to tail, deck top 1.29 m above the belly; parts body (shell, deck, rail, mast, crate, blanket, straps), head, ffll, fflr, rfll, rflr, lamp (swings, glass glows), pennant (flutters); floor { y 1.29, r 0.82, part body }; waterline 0.87; one-shots dive, surface
======================= */
let COVEFOLK_ATLAS = null, COVEFOLK_P = null, COVEFOLK_RIG = null;
function covefolkInit() {
  if (COVEFOLK_P) return;
  COVEFOLK_ATLAS = tex('covefolk_atlas', 1); COVEFOLK_ATLAS.wrapS = COVEFOLK_ATLAS.wrapT = THREE.ClampToEdgeWrapping;
  COVEFOLK_RIG = JSON.parse(window.__TEX.covefolk_rig); COVEFOLK_P = covefolkReadMesh();
}
function covefolkRig(model) { covefolkInit(); return COVEFOLK_RIG.models[model]; }
function covefolkReadMesh() {
  const T = window.__TEX, s = atob(T.covefolk_mesh.slice(T.covefolk_mesh.indexOf(',') + 1)), a = new Uint8Array(s.length);
  for (let i = 0; i < s.length; i++) a[i] = s.charCodeAt(i);
  const dv = new DataView(a.buffer), n = dv.getUint32(4, true), Q = COVEFOLK_RIG.posq, out = {}; let o = 8;
  for (let k = 0; k < n; k++) {
    const ln = dv.getUint16(o, true); o += 2; let name = ''; for (let i = 0; i < ln; i++) name += String.fromCharCode(a[o + i]); o += ln;
    const nv = dv.getUint32(o, true), nt = dv.getUint32(o + 4, true), fl = a[o + 8], fx = fl & 1, sw = fl & 2; o += 9;
    const pos = new Float32Array(nv * 3), uv = new Float32Array(nv * 2), idx = new Uint16Array(nt * 3);
    for (let i = 0; i < nv * 3; i++, o += 2) pos[i] = dv.getInt16(o, true) / Q;
    for (let i = 0; i < nv * 2; i++, o += 2) uv[i] = dv.getUint16(o, true) / 65535;
    for (let i = 0; i < nt * 3; i++, o += 2) idx[i] = dv.getUint16(o, true);
    const col = new Uint8Array(nv * 3).fill(255);
    if (fx) { for (let i = 0; i < nv; i++) col[i * 3] = col[i * 3 + 1] = col[i * 3 + 2] = a[o + i]; o += nv; }   // per-vertex brightness (additive light pieces)
    const g = new THREE.BufferGeometry();
    if (sw) { const w = new Float32Array(nv); for (let i = 0; i < nv; i++) w[i] = a[o + i] / 255; o += nv; g.setAttribute('sway', new THREE.BufferAttribute(w, 1)); }   // sway weight (tips 1, roots 0)
    g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
    g.setAttribute('color', new THREE.BufferAttribute(col, 3, true));   // also lets the viewer's "Show triangles" find these meshes
    g.setIndex(new THREE.BufferAttribute(idx, 1)); g.computeVertexNormals(); g.computeBoundingSphere();
    out[name] = { geo: g, tris: nt, pos, fx: !!fx };
  }
  return out;
}
const covefolkTris = names => { covefolkInit(); return names.reduce((s, n) => s + COVEFOLK_P[n].tris, 0); };
const covefolkNames = model => { covefolkInit(); return Object.keys(COVEFOLK_P).filter(n => n.startsWith(model + '.')); };
// Pip's baked look (art shading kept, uLit of the scene light, dithered fade) + hit flash + glow from the atlas alpha.
// opt.sway (metres): wind sway for pieces stored with a per-vertex sway weight (plants, cloth, ropes, like the trees);
// drive it with mat.userData.u.uTime.value = <group>T(root, t) in anim(); uSway scales it (0 = still).
function makeCovefolkMat(opt = {}) {
  covefolkInit();
  const m = new THREE.MeshLambertMaterial({ map: COVEFOLK_ATLAS, flatShading: true, side: opt.side ?? THREE.FrontSide });
  m.userData.u = { uFade: { value: 1 }, uLit: { value: opt.lit ?? .3 }, uFlash: { value: 0 }, uGlow: { value: opt.glow ?? 0 }, uTint: { value: new THREE.Color(...(opt.tint || [.5, .3, .05])) },
    uTime: { value: 0 }, uSway: { value: opt.sway ?? 0 }, uSwayF: { value: opt.swayFreq ?? 1 } };
  m.onBeforeCompile = sh => {
    Object.assign(sh.uniforms, m.userData.u);
    if (opt.sway !== undefined) sh.vertexShader = sh.vertexShader
      .replace('#include <common>', `#include <common>
attribute float sway; uniform float uTime, uSway, uSwayF;`)
      .replace('#include <begin_vertex>', `#include <begin_vertex>
{ vec4 wo = modelMatrix * vec4(0., 0., 0., 1.); float ph = wo.x * .37 + wo.z * .53 + position.y * .4, k = sway * uSway, tt = uTime * uSwayF;
  transformed.x += k * (sin(tt * 1.15 + ph) + .33 * sin(tt * 2.3 + ph * 1.7 + 1.));
  transformed.z += k * .64 * sin(tt * .93 + ph * .8 + 2.);
  transformed.y -= k * .15 * (1. + sin(tt * 1.15 + ph)); }`);
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', `#include <common>
uniform float uFade, uLit, uFlash, uGlow; uniform vec3 uTint;
float bay(vec2 p){ ivec2 q = ivec2(mod(p, 4.0)); int i = q.x + q.y * 4;
  float m[16] = float[16](0.,8.,2.,10.,12.,4.,14.,6.,3.,11.,1.,9.,15.,7.,13.,5.); return (m[i] + .5) / 16.; }`)
      .replace('#include <map_fragment>', `#include <map_fragment>
float gm = clamp((1. - sampledDiffuseColor.a) / .784, 0., 1.); diffuseColor.a = 1.;
if (uFade < .999 && bay(gl_FragCoord.xy) > uFade) discard;`)
      .replace('#include <opaque_fragment>', `outgoingLight = mix(diffuseColor.rgb, outgoingLight, uLit);
outgoingLight += (diffuseColor.rgb * 1.1 + uTint) * gm * uGlow;
outgoingLight = mix(outgoingLight, vec3(1., .38, .16), uFlash * .6);
#include <opaque_fragment>`);
  };
  m.customProgramCacheKey = () => 'covefolkBake' + (opt.side === THREE.DoubleSide ? '2' : '') + (opt.sway !== undefined ? 's' : '');
  return m;
}
// additive light (flames, glints, water sheets): colour = atlas texel x per-vertex brightness x uAmt
function makeCovefolkFxMat(amt = 1) {
  covefolkInit();
  const m = new THREE.MeshBasicMaterial({ map: COVEFOLK_ATLAS, vertexColors: true, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide, fog: false });
  m.userData.u = { uFade: { value: 1 }, uAmt: { value: amt } };
  m.onBeforeCompile = sh => {
    Object.assign(sh.uniforms, m.userData.u);
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', '#include <common>\nuniform float uFade, uAmt;')
      .replace('#include <opaque_fragment>', 'outgoingLight *= uAmt * uFade; diffuseColor.a = 1.;\n#include <opaque_fragment>');
  };
  m.customProgramCacheKey = () => 'covefolkFx';
  return m;
}
// a mesh for one baked piece ('<model>.<piece>'); the geometry is shared, so clone it first if you will edit its vertices
function covefolkMesh(name, mat) { covefolkInit(); const p = COVEFOLK_P[name]; if (!p) throw new Error('covefolk: no piece ' + name); return new THREE.Mesh(p.geo, mat); }
// a pivot group at a rig point, holding one piece re-centred on that point (so rotating the group turns the piece about the pivot)
function covefolkPivot(name, mat, at) {
  const g = new THREE.Group(); g.position.set(at[0], at[1], at[2]); const m = covefolkMesh(name, mat); m.position.set(-at[0], -at[1], -at[2]); g.add(m); g.userData.mesh = m; return g;
}
function covefolkCommon(root, mats, fx = []) {
  Object.assign(root.userData, {
    setFade: v => { for (const m of mats.concat(fx)) m.userData.u.uFade.value = v; },
    setFlash: v => { for (const m of mats) m.userData.u.uFlash.value = Math.max(0, Math.min(1, v)); } });
}
// one-shots: play(name) calls covefolkStart(root, name); anim() calls covefolkAct(root, dt, { name: seconds, ... }) which returns
// { name, at } (seconds since the one-shot started) or null when idle. A frozen pose { act, at } overrides it for the proof frames.
function covefolkStart(root, name) { root.userData.act = name; root.userData.actT = 0; }
function covefolkAct(root, dt, len) {
  const u = root.userData, Q = u.pose;
  if (Q) return Q.act ? { name: Q.act, at: Q.at ?? 0 } : null;
  if (!u.act) return null;
  u.actT = (u.actT || 0) + (dt || 0);
  if (u.actT >= (len[u.act] ?? 1)) { u.act = null; u.actT = 0; return null; }
  return { name: u.act, at: u.actT };
}
// the clock a model should use: the frozen pose time if any, else the scene time
const covefolkT = (root, t) => { const Q = root.userData.pose; return Q && Q.t !== undefined ? Q.t : t; };

/* ---------------- Odo the otter miller ---------------- */
// Odo the otter miller (NPC). Pieces: body (shirt, vest, apron, bow, button), head (ears), hat (straw hat + band), arml (holds the
// sack's rope at his shoulder), armr (free arm), legl / legr, tail, sack (flour sack + rope), flag (stick + red pennant, from the survey
// pin in the K0 kit sheet; hidden except during the 'flag' one-shot). Pivots come from covefolkRig('odo').pivots.
// Moves: idle (breathing, a slow sway, tail and hat drift), walk (moving = true: an otter waddle, the sack and hat bounce, the tail
// swishes), one-shots play('wave' | 'talk' | 'nod' | 'flag'). Frozen frames: userData.pose = { t, still, act, at, moving }.
const COVEFOLK_ODO_ACTS = { wave: 2.2, talk: 2.6, nod: 1.0, flag: 3.0 };
const covefolkOdoQ = new THREE.Quaternion(), covefolkOdoZ = new THREE.Vector3(0, 0, 1);
const covefolkOdoE = s => { s = Math.min(1, Math.max(0, s)); return s * s * (3 - 2 * s); };
// envelope: 0 -> 1 over `a` seconds, holds, 1 -> 0 over the last `b` seconds of `len`
const covefolkOdoEnv = (at, len, a, b) => covefolkOdoE(at / a) * covefolkOdoE((len - at) / b);
function makeOdo() {
  covefolkInit();
  const R = covefolkRig('odo'), PV = R.pivots, mat = makeCovefolkMat({ lit: .3 }), cloth = makeCovefolkMat({ lit: .3, side: THREE.DoubleSide });
  const root = new THREE.Group(), rig = new THREE.Group(); root.add(rig);
  const piv = (piece, key, parent, m = mat) => {
    const g = covefolkPivot('odo.' + piece, m, PV[key]);
    if (parent) { const p = PV[parent.userData.key]; g.position.set(PV[key][0] - p[0], PV[key][1] - p[1], PV[key][2] - p[2]); }
    g.userData.key = key; g.userData.rest = g.position.clone(); (parent || rig).add(g); return g;
  };
  const body = piv('body', 'body'), legL = piv('legl', 'legL'), legR = piv('legr', 'legR');
  const head = piv('head', 'head', body), hat = piv('hat', 'hat', head), armL = piv('arml', 'armL', body), armR = piv('armr', 'armR', body);
  const sack = piv('sack', 'sack', body), tail = piv('tail', 'tail', body);
  // the flag rides in the right fist: its pivot is a child of the arm, so it turns with it (anim keeps the stick upright)
  const flagAt = PV.flag, ar = PV.armR, flag = covefolkPivot('odo.flag', cloth, flagAt);
  flag.position.set(flagAt[0] - ar[0], flagAt[1] - ar[1], flagAt[2] - ar[2]); flag.userData.rest = flag.position.clone(); armR.add(flag); flag.visible = false;
  const parts = { body, head, hat, armL, armR, legL, legR, sack, tail, flag };
  const names = covefolkNames('odo');
  root.userData = {
    parts, rig, mat, tris: covefolkTris(names), trisFlag: covefolkTris(['odo.flag']), pieces: names.length,
    blend: 0, walkT: 0, swing: 0, swingV: 0, hatY: 0, hatV: 0,
    anim: covefolkOdoAnim, play(name) { if (COVEFOLK_ODO_ACTS[name]) covefolkStart(root, name); }
  };
  covefolkCommon(root, [mat, cloth]);
  covefolkOdoAnim(root, 0, false, 0);
  return root;
}
function covefolkOdoAnim(root, t, moving, dt) {
  const u = root.userData, P = u.parts, Q = u.pose, still = !!(Q && Q.still), tt = covefolkT(root, t);
  if (Q) moving = !!Q.moving;
  const k = Q ? (moving ? 1 : 0) : (u.blend = THREE.MathUtils.lerp(u.blend, moving ? 1 : 0, Math.min(1, (dt || 0) * 6))), id = 1 - k;
  if (Q) u.walkT = tt * 6.6; else u.walkT += (dt || 0) * 6.6 * k;          // about one step every 0.48 s
  const w = u.walkT, s = Math.sin(w), c = Math.cos(w), br = still ? 0 : Math.sin(tt * 1.8), sw = still ? 0 : 1;
  const A = covefolkAct(root, dt, COVEFOLK_ODO_ACTS), act = A ? A.name : null, at = A ? A.at : 0;
  // ---- channels (all 0 = the pose as sculpted)
  let bodyY = (Math.abs(c) * .05 * k + br * .006 * id) * sw, bodyRz = (s * .07 * k + Math.sin(tt * 1.1) * .015 * id) * sw, bodyRx = .04 * k * sw, bodyRy = 0;
  let hx = .025 * br * id, hy = Math.sin(tt * .6) * .08 * id * sw, hz = (-s * .05 * k + Math.sin(tt * .9) * .02 * id) * sw;
  let rR = [s * .38 * k * sw, 0, (-.05 * k + .02 * br) * sw], rL = [(-s * .1 * k + br * .02) * sw, 0, 0];
  let tailRy = (Math.sin(tt * 1.3) * .12 * id + Math.sin(w) * .28 * k) * sw, tailRx = (Math.sin(tt * 1.7) * .03 + c * .06 * k) * sw;
  let flagShow = 0, flagWag = 0, hatX = 0;
  if (act === 'wave') {
    const e = covefolkOdoEnv(at, COVEFOLK_ODO_ACTS.wave, .35, .4), wv = Math.sin((at - .35) * 9);
    rR = [rR[0] * (1 - e) - .35 * e, 0, rR[2] * (1 - e) + (-1.9 + .28 * wv) * e]; hz += .08 * e; bodyRz += .03 * e;
  } else if (act === 'talk') {
    const e = covefolkOdoEnv(at, COVEFOLK_ODO_ACTS.talk, .25, .35), tn = Math.sin(at * 7.3) * .5 + Math.sin(at * 4.1 + 1) * .5;
    hx += e * (.07 * tn + .04); hy += e * .1 * Math.sin(at * 1.7); hz += e * .04 * Math.sin(at * 2.9);
    rR = [rR[0] - e * (.9 + .15 * Math.sin(at * 5.1)), 0, rR[2] - e * (.25 + .08 * Math.sin(at * 3.3))]; bodyRy = e * .06 * Math.sin(at * 1.3);
  } else if (act === 'nod') {
    const e = covefolkOdoEnv(at, COVEFOLK_ODO_ACTS.nod, .1, .15); hx += e * .3 * Math.max(0, Math.sin(at * 2 * Math.PI * 2 - .4)); hatX = -e * .06 * Math.sin(at * 12.6 - 1.2);
  } else if (act === 'flag') {
    // the flag pops into his right fist, he lifts it high and waves it side to side (Pip has blown the first conch)
    const L = COVEFOLK_ODO_ACTS.flag, e = covefolkOdoEnv(at, L, .45, .5), wv = Math.sin((at - .4) * 8.5);
    flagShow = covefolkOdoEnv(at, L, .2, .25); flagWag = (wv * .3 + .35) * e;    // leans out past the hat brim
    rR = [rR[0] * (1 - e) - .35 * e, 0, rR[2] * (1 - e) + (-1.75 + .16 * wv) * e]; hz += .07 * e; hx -= .1 * e; bodyRz += .03 * e; bodyY += Math.abs(wv) * .02 * e;
    tailRy += wv * .2 * e;
  }
  // ---- the sack and hat ride along with a little lag (a damped spring driven by the body's bob and sway); frozen frames use the drive
  const drive = -bodyRz * 2 + Math.sin(tt * 1.5) * .01 * sw, hdrive = -Math.abs(c) * .05 * k;
  if (Q) { u.swing = drive * .6; u.hatY = hdrive * .5; }
  else { const d = Math.min(dt || 0, .05);
    u.swingV += ((drive - u.swing) * 30 - u.swingV * 3.5) * d; u.swing += u.swingV * d;
    u.hatV += ((hdrive - u.hatY) * 60 - u.hatV * 6) * d; u.hatY += u.hatV * d; }
  // ---- apply
  u.rig.position.y = bodyY; P.body.rotation.set(bodyRx, bodyRy, bodyRz);
  const bs = 1 + br * .01 * id; P.body.scale.set(1 + (bs - 1) * .5, bs, 1 + (bs - 1) * .5);
  P.head.rotation.set(hx, hy, hz);
  P.hat.position.y = P.hat.userData.rest.y + u.hatY * .6; P.hat.rotation.set(hatX + u.hatY * .8 + (still ? 0 : Math.sin(tt * 1.2) * .01), 0, -hz * .3 + u.swing * .15);
  P.armR.rotation.set(rR[0], rR[1], rR[2]); P.armL.rotation.set(rL[0], rL[1], rL[2]);
  P.legL.rotation.set(s * .45 * k * sw, 0, 0); P.legR.rotation.set(-s * .45 * k * sw, 0, 0);
  P.legL.position.y = P.legL.userData.rest.y + Math.max(0, s) * .05 * k * sw - bodyY; P.legR.position.y = P.legR.userData.rest.y + Math.max(0, -s) * .05 * k * sw - bodyY;
  const sr = P.sack.userData.rest; P.sack.position.set(sr.x, sr.y - Math.abs(Math.sin(w - .5)) * .04 * k * sw, sr.z);
  P.sack.rotation.set(Math.cos(2 * w - .6) * .06 * k * sw, 0, u.swing * .5);
  P.tail.rotation.set(tailRx, tailRy, 0);
  // the flag: hidden unless its one-shot runs; while shown the stick stays upright in the raised fist and wags
  P.flag.visible = flagShow > .01; P.flag.scale.setScalar(Math.max(.001, flagShow));
  P.flag.quaternion.copy(P.armR.quaternion).invert().multiply(covefolkOdoQ.setFromAxisAngle(covefolkOdoZ, flagWag));
}

/* ---------------- Snapclaw, sandstone hermit crab (foe) ---------------- */
// Snapclaw, sandstone hermit crab (foe). makeSnapclaw() -> THREE.Group; base y = 0, faces +z, the crab's own left = +x, 1 unit = 1 m.
// The block is 1.2 m wide and 1.34 m tall standing. Tucked (userData.setTucked(true), the default is out): legs, claws, eyes and the dark
// opening under the lip are pulled inside and the block rests flat on its bottom face on the ground, so only a plain sandstone block shows.
// moving = true: sideways scuttle (the game moves it along x; the legs step in two alternating sets of four).
// One-shots: play('popout') (tucked -> out, 0.9 s), play('pinch') (both claws up, two snaps, 0.75 s), play('hurt') (0.5 s); setFlash(v).
// userData.pose (proof frames): { t, still, moving, act, at, tucked, flash }.
const covefolkSnapclawActs = { popout: .9, pinch: .75, hurt: .5 };
const covefolkSnapclawGaitA = ['l0', 'r1', 'l2', 'r3'];     // legs that step together (the other four step half a cycle later)
function makeSnapclaw() {
  covefolkInit();
  const R = covefolkRig('snapclaw'), P = R.piv, mat = makeCovefolkMat(), root = new THREE.Group();
  const shell = new THREE.Group(); root.add(shell);
  shell.add(covefolkMesh('snapclaw.shell', mat));
  const gap = covefolkMesh('snapclaw.gap', mat); shell.add(gap);
  // the crab: a core group at a point inside the block, so scaling it pulls everything in
  const C = R.core, core = new THREE.Group(); core.position.set(C[0], C[1], C[2]); root.add(core);
  const crab = new THREE.Group(); crab.position.set(-C[0], -C[1], -C[2]); core.add(crab);
  const body = covefolkPivot('snapclaw.body', mat, P.body); crab.add(body);
  const parts = { shell, core, body }, legs = [];
  for (const s of ['l', 'r']) {
    const sx = s === 'l' ? 1 : -1;
    const eye = covefolkPivot('snapclaw.eye' + s, mat, P['eye' + s]); crab.add(eye); parts['eye' + s] = eye;
    const claw = covefolkPivot('snapclaw.claw' + s, mat, P['claw' + s]); crab.add(claw); parts['claw' + s] = claw;
    const pin = covefolkPivot('snapclaw.pinch' + s, mat, P['pinch' + s]); pin.position.sub(claw.position); claw.add(pin); parts['pinch' + s] = pin;
    for (let k = 0; k < 4; k++) {
      const lg = covefolkPivot('snapclaw.leg' + s + k, mat, P['leg' + s + k]); crab.add(lg); parts['leg' + s + k] = lg;
      legs.push({ g: lg, sx, ph: covefolkSnapclawGaitA.includes(s + k) ? 0 : Math.PI, k });
    }
  }
  const names = covefolkNames('snapclaw');
  root.userData = { tris: covefolkTris(names), pieces: names.length, parts, legs, mat, gap, crab, tucked: false, walkT: 0, blend: 0,
    anim: covefolkSnapclawAnim,
    play: name => { if (!covefolkSnapclawActs[name]) return; if (name === 'popout') root.userData.tucked = false; covefolkStart(root, name); },
    setTucked: v => { const u = root.userData; u.tucked = !!v; u.act = null; u.actT = 0; covefolkSnapclawAnim(root, 0, false, 0); } };
  covefolkCommon(root, [mat]);
  covefolkSnapclawAnim(root, 0, false, 0);
  return root;
}
function covefolkSnapclawAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, tt = covefolkT(root, t), still = !!(Q && Q.still), p = u.parts, R = covefolkRig('snapclaw');
  const a = covefolkAct(root, dt, covefolkSnapclawActs), at = a ? a.at : 0;
  const tucked = Q && Q.tucked !== undefined ? Q.tucked : u.tucked;
  const sm = x => { x = Math.min(1, Math.max(0, x)); return x * x * (3 - 2 * x); };
  // walk: gait phase only runs while walking
  const SPEED = Math.PI * 2 * 2.6;
  if (Q) { u.blend = Q.moving ? 1 : 0; u.walkT = (Q.walk ?? tt) * SPEED; }
  else { u.blend += ((moving ? 1 : 0) - u.blend) * Math.min(1, (dt || 0) * 8); u.walkT += (dt || 0) * SPEED * u.blend; }
  const k = tucked ? 0 : u.blend, w = u.walkT, idle = still ? 0 : 1 - k;
  if (Q && Q.flash !== undefined) u.mat.userData.u.uFlash.value = Q.flash;      // proof frames only: the hit flash
  // out: 0 = tucked in .. 1 = standing; during popout the block lifts first, then the legs and claws unfold, the eyes pop last
  let oS = 1, oC = 1, oE = 1, hop = 0;
  if (tucked) oS = oC = oE = 0;
  else if (a && a.name === 'popout') {
    const s = at / covefolkSnapclawActs.popout;
    oS = sm(s / .45); oC = sm((s - .15) / .55); oE = Math.min(1.15, sm((s - .55) / .3) * (1 + .15 * Math.sin(Math.PI * Math.min(1, Math.max(0, (s - .7) / .3)))));
    hop = Math.sin(Math.PI * Math.min(1, s / .5)) * .07;
  }
  const T = R.tuck;
  // one-shot channels
  let raise = 0, snap = 0, hk = 0;
  if (a && a.name === 'pinch') { const s = at / covefolkSnapclawActs.pinch; raise = Math.sin(Math.PI * Math.min(1, s)); snap = raise * Math.max(0, Math.sin(s * Math.PI * 2 * 2.5)) * 1.4; }
  if (a && a.name === 'hurt') { const s = at / covefolkSnapclawActs.hurt; hk = Math.sin(Math.PI * Math.min(1, s)) * (1 - .5 * s); }
  // block
  p.shell.rotation.set(T.rx * (1 - oS) - .14 * hk, 0, Math.sin(w) * .035 * k);
  p.shell.position.set(0, T.dy * (1 - oS) + hop + Math.abs(Math.sin(w)) * .025 * k + .07 * hk, 0);
  // crab inside it
  const show = oC > .001 || oE > .001;
  u.crab.visible = show; u.gap.visible = oS > .9 && oC > .35;
  const cs = .35 + .65 * oC;
  p.core.scale.set(cs, cs * (1 - .08 * hk), cs);
  p.core.position.set(R.core[0] + Math.sin(w * 2) * .02 * k, R.core[1] + T.dy * (1 - oS) + hop * .6 + Math.abs(Math.sin(w + .6)) * .02 * k, R.core[2]);
  p.body.scale.set(1, 1 + Math.sin(tt * 2.1) * .02 * idle, 1);
  for (const L of u.legs) {
    const ph = w + L.ph, lift = Math.max(0, Math.sin(ph)) * .38 * k, reach = Math.cos(ph) * .13 * k;
    const fold = (1 - oC) * 1.1;                       // folded up against the body when pulled in
    const tw = Math.sin(tt * 1.7 + L.k * 1.3 + (L.sx > 0 ? 0 : 2)) * .02 * idle;
    L.g.rotation.set(0, Math.sin(ph) * .08 * k * L.sx, L.sx * (lift + fold + .22 * hk + tw) + reach);
  }
  for (const s of ['l', 'r']) {
    const sx = s === 'l' ? 1 : -1, claw = p['claw' + s], pin = p['pinch' + s], eye = p['eye' + s];
    claw.rotation.set(-.7 * raise + .22 * hk + Math.sin(tt * 1.6 + (sx > 0 ? 0 : 1.1)) * .04 * idle + Math.sin(w * 2) * .05 * k + (1 - oC) * .5, -sx * .18 * raise, sx * .1 * hk);
    pin.rotation.set(-.55 * snap - .12 * hk, 0, 0);
    const es = Math.max(.001, oE * (1 - .45 * hk));
    eye.scale.set(es, es, es);
    eye.rotation.set(Math.sin(tt * 1.3 + sx) * .06 * idle + Math.sin(w * 2) * .06 * k, Math.sin(tt * .8 + (sx > 0 ? 0 : 2.4)) * .18 * idle, sx * .05 * Math.sin(tt * 1.1) * idle);
  }
}

/* ---------------- Shellback the ferry turtle ---------------- */
// Shellback, the ferry turtle (friendly). Pieces: body (shell, cream body, tail, the plank deck, posts, rope rail, mast + arm, crate,
// blanket roll, straps and buckles), head, ffll / fflr (front flippers), rfll / rflr (rear flippers), lamp (lantern, swings from the
// arm end; its glass glows), pennant (flutters: wind sway). Pivots, floor and waterline come from covefolkRig('shellback').
// The round deck is a flat floor Pip rides on: userData.floor = { y, r, part: 'body' } (it rides on parts.body, which carries the
// bob, the swim roll and the dive). userData.waterline = where the level puts the water surface while it swims (about mid-shell).
// Moves: idle in water (slow bob, sculling flippers, the head looks about), swim (moving = true: a slow sea-turtle flipper stroke),
// one-shots play('dive') (sinks until the deck is just under the waterline, holds, comes back) and play('surface') (rises from that
// depth with a little bounce and a happy head lift). Frozen frames: userData.pose = { t, still, act, at, moving }.
const COVEFOLK_SHELLBACK_ACTS = { dive: 4.6, surface: 2.8 };
const covefolkShellbackE = s => { s = Math.min(1, Math.max(0, s)); return s * s * (3 - 2 * s); };
function makeShellback() {
  covefolkInit();
  const R = covefolkRig('shellback'), PV = R.pivots;
  const mat = makeCovefolkMat({ lit: .3, glow: .95, tint: [.55, .32, .06] }), flagMat = makeCovefolkMat({ lit: .3, side: THREE.DoubleSide, sway: .045, swayFreq: 2.2 });
  const root = new THREE.Group();
  const piv = (piece, key, parent, m = mat) => {
    const g = covefolkPivot('shellback.' + piece, m, PV[key]);
    if (parent) { const p = PV[parent.userData.key]; g.position.set(PV[key][0] - p[0], PV[key][1] - p[1], PV[key][2] - p[2]); }
    g.userData.key = key; g.userData.rest = g.position.clone(); (parent || root).add(g); return g;
  };
  const body = piv('body', 'body'), head = piv('head', 'head', body);
  const ffl = piv('ffll', 'ffll', body), ffr = piv('fflr', 'fflr', body), rfl = piv('rfll', 'rfll', body), rfr = piv('rflr', 'rflr', body);
  const lamp = piv('lamp', 'lamp', body), pennant = piv('pennant', 'pennant', body, flagMat);
  const parts = { body, head, ffl, ffr, rfl, rfr, lamp, pennant };
  const names = covefolkNames('shellback');
  root.userData = {
    parts, mat, flagMat, tris: covefolkTris(names), pieces: names.length,
    floor: { y: R.floor.y, r: R.floor.r, part: 'body' }, waterline: R.waterline, sink: R.deckTop - R.waterline + .06,
    blend: 0, swimT: 0, sw: 0, swV: 0, sx: 0, sxV: 0,
    anim: covefolkShellbackAnim, play(name) { if (COVEFOLK_SHELLBACK_ACTS[name]) covefolkStart(root, name); }
  };
  covefolkCommon(root, [mat, flagMat]);
  covefolkShellbackAnim(root, 0, false, 0);
  return root;
}
function covefolkShellbackAnim(root, t, moving, dt) {
  const u = root.userData, P = u.parts, Q = u.pose, still = !!(Q && Q.still), tt = covefolkT(root, t), sw = still ? 0 : 1;
  if (Q) moving = !!Q.moving;
  const k = Q ? (moving ? 1 : 0) : (u.blend = THREE.MathUtils.lerp(u.blend, moving ? 1 : 0, Math.min(1, (dt || 0) * 2.5))), id = 1 - k;
  if (Q) u.swimT = tt * 2.6; else u.swimT += (dt || 0) * 2.6 * k;          // one stroke every ~2.4 s
  const w = u.swimT, s = Math.sin(w), c = Math.cos(w);
  const A = covefolkAct(root, dt, COVEFOLK_SHELLBACK_ACTS), act = A ? A.name : null, at = A ? A.at : 0;
  // ---- channels (0 = the pose as sculpted)
  const bob = Math.sin(tt * 1.3) * .035 * id + Math.sin(w * 2 - .6) * .03 * k;
  let y = bob * sw, rx = (Math.sin(tt * .9) * .012 * id - s * .025 * k) * sw, rz = (Math.sin(tt * .7 + 1) * .02 * id + Math.sin(w + .4) * .012 * k) * sw, ry = 0;
  // head: looks about slowly when idle, reaches forward when swimming
  let hy = Math.sin(tt * .45) * .22 * id * sw, hx = (Math.sin(tt * .8 + 2) * .04 * id + (.06 + s * .03) * k) * sw, hz = Math.sin(tt * .6) * .03 * id * sw, hfw = .06 * k;
  // flippers: front = a slow downstroke sweeping back, then a feathered recovery; rear = small paddles (opposite phase)
  const fFlap = (Math.sin(tt * 1.1) * .08 * id + (s * .42) * k) * sw, fSweep = (Math.sin(tt * 1.1 - 1.2) * .1 * id + (c * .45) * k) * sw, fTwist = (c * .3 * k) * sw;
  const rFlap = (Math.sin(tt * 1.1 + 2) * .06 * id + (Math.sin(w + Math.PI) * .2) * k) * sw, rSweep = (Math.sin(tt * 1.1 + 1) * .08 * id + (Math.cos(w + Math.PI) * .25) * k) * sw;
  let tuck = 0;
  if (act === 'dive') {
    // sink until only the deck is just under the waterline, hold, come back
    const L = COVEFOLK_SHELLBACK_ACTS.dive, e = covefolkShellbackE(at / 1.4) * covefolkShellbackE((L - at) / 1.6);
    y = y * (1 - e) - u.sink * e + Math.sin(at * 3) * .015 * e; hx += .22 * e; tuck = e; rx += .05 * e * Math.sin(at * 1.5);
  } else if (act === 'surface') {
    // comes up from that depth, overshoots a little, settles with a bob; the head lifts and shakes the water off
    const L = COVEFOLK_SHELLBACK_ACTS.surface, r = covefolkShellbackE(at / 1.1), over = Math.sin(Math.min(1, Math.max(0, (at - .7) / 1.6)) * Math.PI * 2) * Math.exp(-at * .9) * .09;
    y = y * r - u.sink * (1 - r) + over; const lift = covefolkShellbackE(at / .9) * covefolkShellbackE((L - at) / .8);
    hx -= .3 * lift; hz += Math.sin(at * 14) * .06 * lift * covefolkShellbackE((at - .9) / .3); tuck = 1 - r; rx -= .05 * lift;
  }
  // ---- the lantern swings like a pendulum driven by the body's roll and pitch; frozen frames use the drive itself
  const dx = -rx * 2.2 + Math.sin(tt * 1.7) * .03 * sw, dz = -rz * 2.2 + Math.sin(tt * 1.3 + .5) * .03 * sw;
  if (Q) { u.sx = dx; u.sw = dz; }
  else { const d = Math.min(dt || 0, .05);
    u.sxV += ((dx - u.sx) * 14 - u.sxV * 1.6) * d; u.sx += u.sxV * d; u.swV += ((dz - u.sw) * 14 - u.swV * 1.6) * d; u.sw += u.swV * d; }
  // ---- apply
  const B = P.body, br = B.userData.rest; B.position.set(br.x, br.y + y, br.z); B.rotation.set(rx, ry, rz);
  const hr = P.head.userData.rest; P.head.position.set(hr.x, hr.y - tuck * .05, hr.z + hfw - tuck * .1); P.head.rotation.set(hx, hy, hz);
  const fl = (g, sd, flap, sweep, twist) => g.rotation.set(twist * sd * .5 - tuck * .1, sd * (sweep - tuck * .5), sd * (flap + tuck * .25), 'YZX');
  fl(P.ffl, 1, fFlap, fSweep, fTwist); fl(P.ffr, -1, fFlap, fSweep, fTwist); fl(P.rfl, 1, rFlap, rSweep, 0); fl(P.rfr, -1, rFlap, rSweep, 0);
  P.lamp.rotation.set(u.sx, 0, u.sw);
  P.pennant.rotation.set(0, Math.sin(tt * 2.3) * .08 * sw + .12 * k * sw, 0);
  u.flagMat.userData.u.uTime.value = tt; u.flagMat.userData.u.uSway.value = .045 * (1 + k) * sw;
  u.mat.userData.u.uGlow.value = .95 + Math.sin(tt * 7.3) * .04 * sw + Math.sin(tt * 11.1) * .03 * sw;
}

const COVEFOLK_LIST = [
  { key: "odo", label: "Odo the otter miller", make: makeOdo, get tris() { return covefolkTris(covefolkNames("odo")); }, acts: ["wave", "talk", "nod", "flag"], walk: true, budget: 5000,
    note: "Odo the otter miller, flour sack on his back; the flag one-shot is for when Pip blows the first conch." },
  { key: "snapclaw", label: "Snapclaw, sandstone hermit crab (foe)", make: makeSnapclaw, get tris() { return covefolkTris(covefolkNames("snapclaw")); }, acts: ["popout", "pinch", "hurt"], walk: true, budget: 2000,
    note: "A hermit crab under a sandstone block: tucked in it looks like a plain cove stepping block; it pops out, scuttles sideways and pinches." },
  { key: "shellback", label: "Shellback the ferry turtle", make: makeShellback, get tris() { return covefolkTris(covefolkNames("shellback")); }, acts: ["dive", "surface"], walk: true, budget: 4000,
    note: "Shellback the ferry turtle: Pip rides the round plank deck; swim = slow flipper strokes, dive sinks the deck just under the water and comes back." }
];
