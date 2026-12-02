/* ======================= PALMS: Conch Cove plants: palms, banana, fern, hibiscus, beach grass, coconuts, shells, driftwood
   Every model here was fitted to Christopher's reference art (the K1 tropical plant kit), sculpted dense (12,634,465 triangles for the group),
   painted from the art and baked onto these faceted game shapes and ONE shared atlas (nearest filtering).
   The atlas alpha is a glow mask (255 = none, 55 = full), raised by each material's uGlow.
   Built one model at a time (models/palms/<model>/), then packed together by tools/epic/pack.py.
   Needs: THREE, window.__TEX (keys palms_atlas, palms_mesh, palms_rig), tex(key). Everything faces +z, base at y = 0, 1 unit = 1 m.
   Pieces are named '<model>.<piece>'. Each make<Thing>() returns a THREE.Group with
   userData = { tris, pieces, parts, anim(root, t, moving, dt), play(name), setFlash(v), setFade(v), floor? }.
   userData.pose (set by the proof scripts) freezes a frame: { t, still, act, at, ... }.
   makeCoconutPalm(opts): 6.0 m tall palm, foot at the origin; pieces palm (trunk + fronds, fronds sway) and nuts (3 coconuts on a pivot at the crown); no floor; no one-shots; opts { mat, nmat, sway }
   makeLeaningPalm(opts): 6.0 m tall palm leaning about 4.8 m toward +x (crown at x 4.8), foot at the origin; pieces palm (trunk + fronds, fronds sway) and nuts (3 coconuts on a pivot at the crown); userData.line = { a, b, w, pts } along the trunk top (pts = the bend); no floor; no one-shots; opts { mat, nmat, sway }
   makeYoungPalm(opts): 2.5 m tall young palm, foot at the origin; one piece, palm (trunk + 5 fronds, fronds sway); no floor; no one-shots; opts { mat, sway }
   makeBananaPlant(opts): 2.5 m tall banana plant, clump foot at the origin; one piece, plant (stalk clump + 6 leaves, leaves sway); no floor; no one-shots; opts { mat, sway }
   makeFernClump(opts): 1.2 m tall fern clump, root at the origin; one piece, fern (9 fronds, gentle sway); no floor; no one-shots; opts { mat, sway }
   makeHibiscusBush(opts): 1.5 m round leafy bush, foot centre at the origin; one piece, hibiscus (leaves + 5 pink flowers + bud, gentle sway); no floor; no one-shots; opts { mat, sway }
   makeHibiscusFlower(opts): 0.6 m tall pink hibiscus flower facing the front (+z, tilted 40 deg up), footprint centred at the origin; one piece, flower (5 petals + stamen + 3 leaves, gentle sway); no floor; no one-shots; opts { mat, sway }
   makeBeachGrass(opts): 0.7 m tall beach grass tuft, foot centred at the origin; one piece, grass (13 blades, wind sway); no floor; no one-shots; opts { mat, sway }
   makeCoconutPile(opts): 0.8 m wide, 0.64 m tall pile of 3 coconuts centred on the origin; one still piece (pile); no floor; no one-shots; opts { mat }
   makeShellCluster(opts): 0.6 m wide, 0.25 m tall cluster of 4 shells centred on the origin; one still piece (cluster); no floor; no one-shots; opts { mat }
   makeDriftwood(opts): 2.4 m wide, 0.84 m tall, 1.3 m deep log centred on its footprint, hollow end at the front left; one still piece (log); no floor; no one-shots; opts { mat }
======================= */
let PALMS_ATLAS = null, PALMS_P = null, PALMS_RIG = null;
function palmsInit() {
  if (PALMS_P) return;
  PALMS_ATLAS = tex('palms_atlas', 1); PALMS_ATLAS.wrapS = PALMS_ATLAS.wrapT = THREE.ClampToEdgeWrapping;
  PALMS_RIG = JSON.parse(window.__TEX.palms_rig); PALMS_P = palmsReadMesh();
}
function palmsRig(model) { palmsInit(); return PALMS_RIG.models[model]; }
function palmsReadMesh() {
  const T = window.__TEX, s = atob(T.palms_mesh.slice(T.palms_mesh.indexOf(',') + 1)), a = new Uint8Array(s.length);
  for (let i = 0; i < s.length; i++) a[i] = s.charCodeAt(i);
  const dv = new DataView(a.buffer), n = dv.getUint32(4, true), Q = PALMS_RIG.posq, out = {}; let o = 8;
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
const palmsTris = names => { palmsInit(); return names.reduce((s, n) => s + PALMS_P[n].tris, 0); };
const palmsNames = model => { palmsInit(); return Object.keys(PALMS_P).filter(n => n.startsWith(model + '.')); };
// Pip's baked look (art shading kept, uLit of the scene light, dithered fade) + hit flash + glow from the atlas alpha.
// opt.sway (metres): wind sway for pieces stored with a per-vertex sway weight (plants, cloth, ropes, like the trees);
// drive it with mat.userData.u.uTime.value = <group>T(root, t) in anim(); uSway scales it (0 = still).
function makePalmsMat(opt = {}) {
  palmsInit();
  const m = new THREE.MeshLambertMaterial({ map: PALMS_ATLAS, flatShading: true, side: opt.side ?? THREE.FrontSide });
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
  m.customProgramCacheKey = () => 'palmsBake' + (opt.side === THREE.DoubleSide ? '2' : '') + (opt.sway !== undefined ? 's' : '');
  return m;
}
// additive light (flames, glints, water sheets): colour = atlas texel x per-vertex brightness x uAmt
function makePalmsFxMat(amt = 1) {
  palmsInit();
  const m = new THREE.MeshBasicMaterial({ map: PALMS_ATLAS, vertexColors: true, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide, fog: false });
  m.userData.u = { uFade: { value: 1 }, uAmt: { value: amt } };
  m.onBeforeCompile = sh => {
    Object.assign(sh.uniforms, m.userData.u);
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', '#include <common>\nuniform float uFade, uAmt;')
      .replace('#include <opaque_fragment>', 'outgoingLight *= uAmt * uFade; diffuseColor.a = 1.;\n#include <opaque_fragment>');
  };
  m.customProgramCacheKey = () => 'palmsFx';
  return m;
}
// a mesh for one baked piece ('<model>.<piece>'); the geometry is shared, so clone it first if you will edit its vertices
function palmsMesh(name, mat) { palmsInit(); const p = PALMS_P[name]; if (!p) throw new Error('palms: no piece ' + name); return new THREE.Mesh(p.geo, mat); }
// a pivot group at a rig point, holding one piece re-centred on that point (so rotating the group turns the piece about the pivot)
function palmsPivot(name, mat, at) {
  const g = new THREE.Group(); g.position.set(at[0], at[1], at[2]); const m = palmsMesh(name, mat); m.position.set(-at[0], -at[1], -at[2]); g.add(m); g.userData.mesh = m; return g;
}
function palmsCommon(root, mats, fx = []) {
  Object.assign(root.userData, {
    setFade: v => { for (const m of mats.concat(fx)) m.userData.u.uFade.value = v; },
    setFlash: v => { for (const m of mats) m.userData.u.uFlash.value = Math.max(0, Math.min(1, v)); } });
}
// one-shots: play(name) calls palmsStart(root, name); anim() calls palmsAct(root, dt, { name: seconds, ... }) which returns
// { name, at } (seconds since the one-shot started) or null when idle. A frozen pose { act, at } overrides it for the proof frames.
function palmsStart(root, name) { root.userData.act = name; root.userData.actT = 0; }
function palmsAct(root, dt, len) {
  const u = root.userData, Q = u.pose;
  if (Q) return Q.act ? { name: Q.act, at: Q.at ?? 0 } : null;
  if (!u.act) return null;
  u.actT = (u.actT || 0) + (dt || 0);
  if (u.actT >= (len[u.act] ?? 1)) { u.act = null; u.actT = 0; return null; }
  return { name: u.act, at: u.actT };
}
// the clock a model should use: the frozen pose time if any, else the scene time
const palmsT = (root, t) => { const Q = root.userData.pose; return Q && Q.t !== undefined ? Q.t : t; };

/* ---------------- Coconut palm ---------------- */
// Coconut palm (K1 tropical plant kit, top row left): a 6 m palm - a seven-sided ringed trunk with a flared foot, nine saw-toothed
// fronds (six as drawn, two drooping and one rising at the back) and a cluster of three coconuts under the crown.
// Pieces: palm (trunk + fronds; every frond vertex carries a sway weight, 0 at the crown .. 1 at the tip; the trunk never moves) and
// nuts (the three coconuts, on a pivot at the crown, palmsRig('coconutpalm').crown, so the game can hide or drop them).
// Moves: the fronds sway in the wind (the material's opt.sway, phase taken from the palm's world position so a grove never sways in
// step); the coconut cluster rocks very slightly with them. No one-shots. Frozen frames: userData.pose = { t, still }.
// opts: { mat, nmat } share materials between many palms (call anim for one of them per frame), { sway } scales the sway.
// userData.trunkR (trunk radius at chest height, for collision), userData.foot = { r } (flared foot), userData.canopy = { y, r }.
function makeCoconutPalm(opts = {}) {
  palmsInit();
  const R = palmsRig('coconutpalm'), sw = PALMS_COCONUTPALM_SWAY * (opts.sway ?? 1);
  const mat = opts.mat || makePalmsMat({ lit: .3, sway: sw, swayFreq: .8, side: THREE.DoubleSide }), nmat = opts.nmat || makePalmsMat({ lit: .3 });
  const root = new THREE.Group(), palm = palmsMesh('coconutpalm.palm', mat), nuts = palmsPivot('coconutpalm.nuts', nmat, R.crown);
  root.add(palm, nuts);
  const names = palmsNames('coconutpalm');
  root.userData = {
    parts: { palm, nuts }, mat, nmat, sway: sw, tris: palmsTris(names), pieces: names.length,
    trunkR: R.trunkR, foot: { r: R.footR }, canopy: R.canopy, crown: R.crown,
    anim: palmsCoconutPalmAnim, play() {}
  };
  palmsCommon(root, [mat, nmat]);
  palmsCoconutPalmAnim(root, 0, false, 0);
  return root;
}
const PALMS_COCONUTPALM_SWAY = .17;          // metres of sway at a frond tip
function palmsCoconutPalmAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, still = !!(Q && Q.still), tt = palmsT(root, t), k = still ? 0 : 1;
  u.mat.userData.u.uTime.value = tt; u.mat.userData.u.uSway.value = u.sway * k;
  const ph = root.position.x * .37 + root.position.z * .53;
  u.parts.nuts.rotation.set(.025 * k * Math.sin(tt * .74 + ph + 2.), 0, -.03 * k * Math.sin(tt * .92 + ph));
}

/* ---------------- Leaning palm ---------------- */
// Leaning palm (K1 tropical plant kit, top row middle): a 6 m palm whose seven-sided ringed trunk rises from a flared foot and bends
// about 4.8 m out toward +x, nine saw-toothed fronds (seven as drawn, two more at the back) and three coconuts under the crown.
// Pieces: palm (trunk + fronds; every frond vertex carries a sway weight, 0 at the crown .. 1 at the tip; the trunk never moves) and
// nuts (the three coconuts, on a pivot at the crown, palmsRig('leaningpalm').crown, so the game can hide or drop them).
// The trunk keeps one flat face on top of its bend: userData.line = { a, b, w, pts } runs along the middle of that face, from just
// above the foot (a) to the last ring before the coconuts (b); w = the flat face's width; pts = the bend itself (8 points, a .. b),
// so Pip can follow the curve rather than the straight chord a -> b (which runs inside the trunk). Model frame, before any rotation.
// Moves: the fronds sway in the wind (the material's opt.sway, phase from the palm's world position so a grove never sways in step);
// the coconut cluster rocks very slightly with them. No one-shots. Frozen frames: userData.pose = { t, still }.
// opts: { mat, nmat } share materials between many palms (call anim for one of them per frame), { sway } scales the sway.
// userData.foot = { r } (flared foot), userData.canopy = { c, y, r }, userData.crown.
function makeLeaningPalm(opts = {}) {
  palmsInit();
  const R = palmsRig('leaningpalm'), sw = PALMS_LEANINGPALM_SWAY * (opts.sway ?? 1);
  const mat = opts.mat || makePalmsMat({ lit: .3, sway: sw, swayFreq: .8, side: THREE.DoubleSide }), nmat = opts.nmat || makePalmsMat({ lit: .3 });
  const root = new THREE.Group(), palm = palmsMesh('leaningpalm.palm', mat), nuts = palmsPivot('leaningpalm.nuts', nmat, R.crown);
  root.add(palm, nuts);
  const names = palmsNames('leaningpalm'), L = R.line;
  root.userData = {
    parts: { palm, nuts }, mat, nmat, sway: sw, tris: palmsTris(names), pieces: names.length,
    foot: { r: R.footR }, canopy: R.canopy, crown: R.crown,
    line: { a: L.a.slice(), b: L.b.slice(), w: L.w, pts: L.pts.map(p => p.slice()) },
    anim: palmsLeaningPalmAnim, play() {}
  };
  palmsCommon(root, [mat, nmat]);
  palmsLeaningPalmAnim(root, 0, false, 0);
  return root;
}
const PALMS_LEANINGPALM_SWAY = .17;          // metres of sway at a frond tip
function palmsLeaningPalmAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, still = !!(Q && Q.still), tt = palmsT(root, t), k = still ? 0 : 1;
  u.mat.userData.u.uTime.value = tt; u.mat.userData.u.uSway.value = u.sway * k;
  const ph = root.position.x * .37 + root.position.z * .53;
  u.parts.nuts.rotation.set(.025 * k * Math.sin(tt * .74 + ph + 2.), 0, -.03 * k * Math.sin(tt * .92 + ph));
}

/* ---------------- Young palm ---------------- */
// Young palm (K1 tropical plant kit, top row right): a 2.5 m palm - a short six-sided stepped trunk on a wide flared foot, capped by
// a bark knob, and five broad saw-toothed fronds (two drooping at the sides and two rising at the back as drawn, one more rising
// behind the crown). Planted by the dozen: one piece, 166 triangles, one 128 tile.
// Piece: palm (trunk + fronds; every frond vertex carries a sway weight, 0 at the crown .. 1 at the tip; the trunk never moves).
// Moves: the fronds sway in the wind (the material's opt.sway, phase taken from the palm's world position so a grove never sways in
// step). No one-shots. Frozen frames: userData.pose = { t, still }.
// opts: { mat } shares one material between many palms (call anim for one of them per frame), { sway } scales the sway.
// userData.trunkR (trunk radius at chest height, for collision), userData.foot = { r } (flared foot), userData.canopy = { y, r }.
function makeYoungPalm(opts = {}) {
  palmsInit();
  const R = palmsRig('youngpalm'), sw = PALMS_YOUNGPALM_SWAY * (opts.sway ?? 1);
  const mat = opts.mat || makePalmsMat({ lit: .3, sway: sw, swayFreq: 1.0, side: THREE.DoubleSide });
  const root = new THREE.Group(), palm = palmsMesh('youngpalm.palm', mat);
  root.add(palm);
  const names = palmsNames('youngpalm');
  root.userData = {
    parts: { palm }, mat, sway: sw, tris: palmsTris(names), pieces: names.length,
    trunkR: R.trunkR, foot: { r: R.footR }, canopy: R.canopy, crown: R.crown,
    anim: palmsYoungPalmAnim, play() {}
  };
  palmsCommon(root, [mat]);
  palmsYoungPalmAnim(root, 0, false, 0);
  return root;
}
const PALMS_YOUNGPALM_SWAY = .09;            // metres of sway at a frond tip
function palmsYoungPalmAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, still = !!(Q && Q.still), tt = palmsT(root, t);
  u.mat.userData.u.uTime.value = tt; u.mat.userData.u.uSway.value = still ? 0 : u.sway;
}

/* ---------------- Banana plant ---------------- */
// Banana plant (K1 tropical plant kit, middle row first): a 2.5 m banana plant - a six-sided clump of brown / orange stalk sheaths
// at the foot and six broad banana leaves on yellow stalks (two rising tall at the back, two arching out at the sides, two drooping
// in front), each folded along its yellow midrib with torn panels hanging either side. Planted by the dozen: one piece,
// 258 triangles, one 256 tile.
// Piece: plant (clump + leaves; every leaf vertex carries a sway weight, 0 at the clump .. 1 at the leaf tip; the clump never moves).
// Moves: the leaves sway in the wind (the material's opt.sway, phase taken from the plant's world position so a grove never sways
// in step). No one-shots. Frozen frames: userData.pose = { t, still }.
// opts: { mat } shares one material between many plants (call anim for one of them per frame), { sway } scales the sway.
// userData.clumpR (clump radius, for collision), userData.foot = { r } (clump foot), userData.canopy = { y, r }.
function makeBananaPlant(opts = {}) {
  palmsInit();
  const R = palmsRig('banana'), sw = PALMS_BANANA_SWAY * (opts.sway ?? 1);
  const mat = opts.mat || makePalmsMat({ lit: .3, sway: sw, swayFreq: .9, side: THREE.DoubleSide });
  const root = new THREE.Group(), plant = palmsMesh('banana.plant', mat);
  root.add(plant);
  const names = palmsNames('banana');
  root.userData = {
    parts: { plant }, mat, sway: sw, tris: palmsTris(names), pieces: names.length,
    clumpR: R.clumpR, foot: { r: R.footR }, canopy: R.canopy, crown: R.crown,
    anim: palmsBananaAnim, play() {}
  };
  palmsCommon(root, [mat]);
  palmsBananaAnim(root, 0, false, 0);
  return root;
}
const PALMS_BANANA_SWAY = .1;               // metres of sway at a leaf tip
function palmsBananaAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, still = !!(Q && Q.still), tt = palmsT(root, t);
  u.mat.userData.u.uTime.value = tt; u.mat.userData.u.uSway.value = still ? 0 : u.sway;
}

/* ---------------- Fern clump ---------------- */
// Fern clump (K1 tropical plant kit, middle row, second): a 1.2 m low clump of nine arching saw-toothed fronds - one tall frond
// rising at the back, two more rising back-left and back-right, two spreading to each side and three low ones drooping in front.
// Planted by the dozen: one piece, 120 triangles, one 128 tile.
// Piece: fern (every frond vertex carries a sway weight, 0 at the root .. 1 at the tip).
// Moves: gentle wind sway (the material's opt.sway, phase taken from the clump's world position so a bed never sways in step).
// No one-shots. Frozen frames: userData.pose = { t, still }.
// opts: { mat } shares one material between many clumps (call anim for one of them per frame), { sway } scales the sway.
// userData.r = clump radius (for collision / spacing), userData.h = height.
function makeFernClump(opts = {}) {
  palmsInit();
  const R = palmsRig('fern'), sw = palmsFernSway * (opts.sway ?? 1);
  const mat = opts.mat || makePalmsMat({ lit: .3, sway: sw, swayFreq: 1.2, side: THREE.DoubleSide });
  const root = new THREE.Group(), fern = palmsMesh('fern.fern', mat);
  root.add(fern);
  const names = palmsNames('fern');
  root.userData = {
    parts: { fern }, mat, sway: sw, tris: palmsTris(names), pieces: names.length,
    r: R.r, h: R.h, rootPt: R.root,
    anim: palmsFernAnim, play() {}
  };
  palmsCommon(root, [mat]);
  palmsFernAnim(root, 0, false, 0);
  return root;
}
const palmsFernSway = .05;                   // metres of sway at a frond tip
function palmsFernAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, still = !!(Q && Q.still), tt = palmsT(root, t);
  u.mat.userData.u.uTime.value = tt; u.mat.userData.u.uSway.value = still ? 0 : u.sway;
}

/* ---------------- Hibiscus bush ---------------- */
// Hibiscus bush (K1 tropical plant kit, middle row, third): a 1.5 m round, leafy dome of broad pointed green leaves with three open
// pink hibiscus flowers (five broad petals, a long yellow stamen with an orange-yellow anther tuft) and one pink bud on the front,
// and two more open flowers on the back. Planted by the dozen: one piece, 296 triangles, one 256 tile.
// Piece: hibiscus (leafy body + flowers; every vertex carries a sway weight, 0 at the ground .. 1 at the top, so the flowers ride with
// the leaves under them).
// Moves: gentle wind sway (the material's opt.sway, phase taken from the bush's world position so a hedge never sways in step).
// No one-shots. Frozen frames: userData.pose = { t, still }.
// opts: { mat } shares one material between many bushes (call anim for one of them per frame), { sway } scales the sway.
// userData.r = bush radius (for collision / spacing), userData.h = height, userData.foot = { r } (footprint circle).
function makeHibiscusBush(opts = {}) {
  palmsInit();
  const R = palmsRig('hibiscusbush'), sw = palmsHibiscusbushSway * (opts.sway ?? 1);
  const mat = opts.mat || makePalmsMat({ lit: .3, sway: sw, swayFreq: 1.0, side: THREE.DoubleSide });
  const root = new THREE.Group(), hibiscus = palmsMesh('hibiscusbush.hibiscus', mat);
  root.add(hibiscus);
  const names = palmsNames('hibiscusbush');
  root.userData = {
    parts: { hibiscus }, mat, sway: sw, tris: palmsTris(names), pieces: names.length,
    r: R.r, h: R.h, foot: { r: R.footR },
    anim: palmsHibiscusbushAnim, play() {}
  };
  palmsCommon(root, [mat]);
  palmsHibiscusbushAnim(root, 0, false, 0);
  return root;
}
const palmsHibiscusbushSway = .035;          // metres of sway at the top of the bush
function palmsHibiscusbushAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, still = !!(Q && Q.still), tt = palmsT(root, t);
  u.mat.userData.u.uTime.value = tt; u.mat.userData.u.uSway.value = still ? 0 : u.sway;
}

/* ---------------- Hibiscus flower ---------------- */
// Hibiscus flower (K1 tropical plant kit, middle row, fourth): one big 0.6 m pink hibiscus flower - five broad pink petals with a
// dark red heart, a curved yellow stamen with a knobbly head rising toward the viewer, and three green leaves behind (upper right,
// lower right, lower centre). The flower faces the front (+z), tilted 40 deg up, its lowest leaf tip on the ground.
// Planted by the dozen: one piece, 60 triangles, one 128 tile.
// Piece: flower (every vertex carries a sway weight: by height for the petals and stamen, 0 at the base .. ~0.4 at a leaf tip).
// Moves: gentle wind sway (the material's opt.sway, phase taken from the flower's world position so a bed never sways in step).
// No one-shots. Frozen frames: userData.pose = { t, still }.
// opts: { mat } shares one material between many flowers (call anim for one of them per frame), { sway } scales the sway.
// userData.r = footprint radius (for spacing), userData.h = height, userData.centre = the flower's centre (the stamen foot).
function makeHibiscusFlower(opts = {}) {
  palmsInit();
  const R = palmsRig('hibiscusflower'), sw = PALMS_HIBISCUSFLOWER_SWAY * (opts.sway ?? 1);
  const mat = opts.mat || makePalmsMat({ lit: .3, sway: sw, swayFreq: 1.1, side: THREE.DoubleSide });
  const root = new THREE.Group(), flower = palmsMesh('hibiscusflower.flower', mat);
  root.add(flower);
  const names = palmsNames('hibiscusflower');
  root.userData = {
    parts: { flower }, mat, sway: sw, tris: palmsTris(names), pieces: names.length,
    r: R.r, h: R.h, centre: R.centre,
    anim: palmsHibiscusFlowerAnim, play() {}
  };
  palmsCommon(root, [mat]);
  palmsHibiscusFlowerAnim(root, 0, false, 0);
  return root;
}
const PALMS_HIBISCUSFLOWER_SWAY = .025;     // metres of sway at the top of the flower
function palmsHibiscusFlowerAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, still = !!(Q && Q.still), tt = palmsT(root, t);
  u.mat.userData.u.uTime.value = tt; u.mat.userData.u.uSway.value = still ? 0 : u.sway;
}

/* ---------------- Beach grass tuft ---------------- */
// Beach grass tuft (K1 tropical plant kit, bottom row, first): a 0.7 m tuft of thirteen flat-faceted yellow-green blades fanning out
// from a small foot - tall blades rising at the back, the outer ones bending out and drooping to each side, short ones in front.
// Planted by the hundred: one piece, 34 triangles, one 128 tile.
// Piece: grass (every blade vertex carries a sway weight, 0 at the foot .. 1 at the tip).
// Moves: wind sway (the material's opt.sway, phase taken from the tuft's world position so a dune of grass never sways in step).
// No one-shots. Frozen frames: userData.pose = { t, still }.
// opts: { mat } shares one material between many tufts (call anim for one of them per frame), { sway } scales the sway.
// userData.r = tuft radius (for spacing), userData.h = height.
function makeBeachGrass(opts = {}) {
  palmsInit();
  const R = palmsRig('beachgrass'), sw = palmsBeachgrassSway * (opts.sway ?? 1);
  const mat = opts.mat || makePalmsMat({ lit: .3, sway: sw, swayFreq: 1.5, side: THREE.DoubleSide });
  const root = new THREE.Group(), grass = palmsMesh('beachgrass.grass', mat);
  root.add(grass);
  const names = palmsNames('beachgrass');
  root.userData = {
    parts: { grass }, mat, sway: sw, tris: palmsTris(names), pieces: names.length,
    r: R.r, h: R.h,
    anim: palmsBeachgrassAnim, play() {}
  };
  palmsCommon(root, [mat]);
  palmsBeachgrassAnim(root, 0, false, 0);
  return root;
}
const palmsBeachgrassSway = .05;             // metres of sway at a blade tip
function palmsBeachgrassAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, still = !!(Q && Q.still), tt = palmsT(root, t);
  u.mat.userData.u.uTime.value = tt; u.mat.userData.u.uSway.value = still ? 0 : u.sway;
}

/* ---------------- Coconut pile ---------------- */
// Coconut pile (K1 tropical plant kit, bottom row second): three faceted coconuts about 0.4 m across, each with its three dark eyes
// on the top, two side by side on the ground and one resting on them behind; the pile is 0.8 m wide, centred on the origin.
// One still piece: pile. Nothing moves; userData.pose is accepted (frozen frames) but changes nothing.
// userData.size = [w, h, d] (metres), userData.nuts = [{ c: [x, y, z], r }] (back, front left, front right) for simple collision.
// opts: { mat } shares one material between many piles.
function makeCoconutPile(opts = {}) {
  palmsInit();
  const R = palmsRig('coconutpile'), mat = opts.mat || makePalmsMat({ lit: .3 });
  const root = new THREE.Group(), pile = palmsMesh('coconutpile.pile', mat);
  root.add(pile);
  const names = palmsNames('coconutpile');
  root.userData = {
    parts: { pile }, mat, tris: palmsTris(names), pieces: names.length, size: R.size, nuts: R.nuts,
    anim: palmsCoconutPileAnim, play() {}
  };
  palmsCommon(root, [mat]);
  return root;
}
function palmsCoconutPileAnim(root, t, moving, dt) { root.userData.mat.userData.u.uTime.value = palmsT(root, t); }

/* ---------------- Seashell cluster ---------------- */
// Seashell cluster (K1 tropical plant kit, bottom row third): a big pink-and-cream scallop standing up at the back, an orange-striped
// spiral conch lying on its side at the front left, a small pink scallop at the right and a small cream scallop at the front; the
// cluster is about 0.6 m wide, centred on the origin. One still piece: cluster. The two small scallops are open cups, so the
// material is double-sided. Nothing moves; userData.pose is accepted (frozen frames) but changes nothing.
// userData.size = [w, h, d] (metres), userData.shells = [{ c: [x, y, z], r }] (big, conch, pink, cream) for simple collision.
// opts: { mat } shares one material between many clusters.
function makeShellCluster(opts = {}) {
  palmsInit();
  const R = palmsRig('shells'), mat = opts.mat || makePalmsMat({ lit: .3, side: THREE.DoubleSide });
  const root = new THREE.Group(), cluster = palmsMesh('shells.cluster', mat);
  root.add(cluster);
  const names = palmsNames('shells');
  root.userData = {
    parts: { cluster }, mat, tris: palmsTris(names), pieces: names.length, size: R.size, shells: R.shells,
    anim: palmsShellClusterAnim, play() {}
  };
  palmsCommon(root, [mat]);
  return root;
}
function palmsShellClusterAnim(root, t, moving, dt) { root.userData.mat.userData.u.uTime.value = palmsT(root, t); }

/* ---------------- Driftwood log ---------------- */
// Driftwood log (K1 tropical plant kit, bottom row fourth): a pale, weathered log about 2.4 m across (2.5 m along its slant), lying on
// the ground with its hollow end at the front left, running back to the right; a long branch runs back to the right with its tip propped
// up, a thinner branch rises up to the right and a short broken stub sits on top. Moss patches on the lower front, as drawn.
// One still piece: log. Nothing moves; userData.pose is accepted (frozen frames) but changes nothing.
// userData.size = [w, h, d] (metres); userData.limbs = { main, upper, rise, stub: { pts: [[x, y, z]...], r: [...] } } (centre lines and
// radii, for simple collision). opts: { mat } shares one material between many logs.
function makeDriftwood(opts = {}) {
  palmsInit();
  const R = palmsRig('driftwood'), mat = opts.mat || makePalmsMat({ lit: .3 });
  const root = new THREE.Group(), log = palmsMesh('driftwood.log', mat);
  root.add(log);
  const names = palmsNames('driftwood');
  root.userData = {
    parts: { log }, mat, tris: palmsTris(names), pieces: names.length, size: R.size, limbs: R.limbs,
    anim: palmsDriftwoodAnim, play() {}
  };
  palmsCommon(root, [mat]);
  return root;
}
function palmsDriftwoodAnim(root, t, moving, dt) { root.userData.mat.userData.u.uTime.value = palmsT(root, t); }

const PALMS_LIST = [
  { key: "coconutpalm", label: "Coconut palm", make: makeCoconutPalm, get tris() { return palmsTris(palmsNames("coconutpalm")); }, acts: [], budget: 350,
    note: "A 6 m coconut palm: ringed trunk, nine saw-toothed fronds that sway in the wind, and three coconuts under the crown." },
  { key: "leaningpalm", label: "Leaning palm", make: makeLeaningPalm, get tris() { return palmsTris(palmsNames("leaningpalm")); }, acts: [], budget: 400,
    note: "A 6 m palm whose ringed trunk bends about 5 m out; Pip can walk up the flat top of the trunk. Nine saw-toothed fronds sway in the wind; three coconuts hang under the crown." },
  { key: "youngpalm", label: "Young palm", make: makeYoungPalm, get tris() { return palmsTris(palmsNames("youngpalm")); }, acts: [], budget: 200,
    note: "A 2.5 m young palm: a short stepped trunk on a wide foot and five broad saw-toothed fronds that sway in the wind." },
  { key: "banana", label: "Banana plant", make: makeBananaPlant, get tris() { return palmsTris(palmsNames("banana")); }, acts: [], budget: 300,
    note: "A 2.5 m banana plant: a clump of stalks with six broad leaves (yellow midribs, torn panels) that sway in the wind." },
  { key: "fern", label: "Fern clump", make: makeFernClump, get tris() { return palmsTris(palmsNames("fern")); }, acts: [], budget: 120,
    note: "A 1.2 m clump of nine arching saw-toothed fern fronds that sway gently in the wind." },
  { key: "hibiscusbush", label: "Hibiscus bush", make: makeHibiscusBush, get tris() { return palmsTris(palmsNames("hibiscusbush")); }, acts: [], budget: 300,
    note: "A 1.5 m round leafy hibiscus bush with big pink flowers and a bud, swaying gently in the wind." },
  { key: "hibiscusflower", label: "Hibiscus flower", make: makeHibiscusFlower, get tris() { return palmsTris(palmsNames("hibiscusflower")); }, acts: [], budget: 60,
    note: "A 0.6 m pink hibiscus flower: five big petals, a yellow stamen and three leaves, swaying gently in the wind." },
  { key: "beachgrass", label: "Beach grass tuft", make: makeBeachGrass, get tris() { return palmsTris(palmsNames("beachgrass")); }, acts: [], budget: 40,
    note: "A 0.7 m tuft of thirteen faceted yellow-green grass blades that sway in the wind." },
  { key: "coconutpile", label: "Coconut pile", make: makeCoconutPile, get tris() { return palmsTris(palmsNames("coconutpile")); }, acts: [], budget: 80,
    note: "A little pile of three faceted coconuts, each with its three dark eyes: two on the ground and one resting on top behind them." },
  { key: "shells", label: "Seashell cluster", make: makeShellCluster, get tris() { return palmsTris(palmsNames("shells")); }, acts: [], budget: 80,
    note: "A little cluster of seashells: a big pink-striped scallop standing at the back, an orange spiral conch, a small pink scallop and a small cream one." },
  { key: "driftwood", label: "Driftwood log", make: makeDriftwood, get tris() { return palmsTris(palmsNames("driftwood")); }, acts: [], budget: 120,
    note: "A pale, weathered driftwood log lying on the sand: hollow at its front end, with two long branches, a short stub and patches of moss." }
];
