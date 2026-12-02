/* ======================= MERE: Mirrormere: the Sunken Belfry, the wetland kit, the Pondskater and Fennimore
   Every model here was fitted to Christopher's reference art (the H3 belfry sheet, the K4 wetland kit and the C5 and C6 sheets), sculpted dense (19,231,096 triangles for the group),
   painted from the art and baked onto these faceted game shapes and ONE shared atlas (nearest filtering).
   The atlas alpha is a glow mask (255 = none, 55 = full), raised by each material's uGlow.
   Built one model at a time (models/mere/<model>/), then packed together by tools/epic/pack.py.
   Needs: THREE, window.__TEX (keys mere_atlas, mere_mesh, mere_rig), tex(key). Everything faces +z, base at y = 0, 1 unit = 1 m.
   Pieces are named '<model>.<piece>'. Each make<Thing>() returns a THREE.Group with
   userData = { tris, pieces, parts, anim(root, t, moving, dt), play(name), setFlash(v), setFade(v), floor? }.
   userData.pose (set by the proof scripts) freezes a frame: { t, still, act, at, ... }.
   makeSunkenBelfry({ state: 'whole' | 'sunk' }): whole 12 m tall, base 4.6 x 3.5 m (pieces whole, bell on pivot rig.bell, wplant; one-shot ring; window glows); sunk: broken top, leaning 19 deg, lowest corner at y = 0, lake surface at y = rig.water = 1.58 m (pieces sunk, splant); no floor
   makeWillow(opts): 7.0 m tall willow, trunk foot at the origin; pieces tree (trunk, boughs, five crowns; fronds sway) and foot (2 bushes, 2 flowers, 2 rocks); no floor; no one-shots; opts { mat, fmat, sway }
   makeCattails(opts): 1.5 m tall cattail clump, foot centred at the origin; pieces reeds (10 leaves, 3 stems, 3 heads, 3 spikes, wind sway) and stones (5, still); the drawn pool is not included; no floor; no one-shots; opts { mat, sway }
   makeLilyPad(opts): 1 m round lily pad (6 cm thick, wedge notch to the front-left) with a pink water-lily (0.4 m tall); one still piece "pad", 40 triangles; floor { y: 0.06, r: 0.47 } (the flat pad top); no one-shots; opts { mat }
   makeMooringPost(): 1.5 m tall square post (0.57 m wide), foot centred at the origin, wide drawn face to +z; one still piece post (timber, two rope turns, trailing rope, knot, frayed tip; the rope runs off toward +x and a little -z, tip about 1.3 m out); no floor; no one-shots
   makeLogRaft(): five 0.56 m logs, 3.0 m long (along z, cut ends to +z) and 2.8 m across, bottoms at y = 0, centred on the origin; two cross-sticks with rope and four lashings; pieces raft (still) and pole (its own pivot at the foot: parts.pole, the level can lift it); floor = flat log tops { y 0.56, w 2.79, d 3.00 }; no one-shots
   makeBellBuoy(): 2.0 m from the float's bottom to the ring's top, y = 0 the waterline (0.15 m hangs below), float 1.45 m across; parts body (float, brackets, frame, ring) and bell (on a pivot at the ring's bottom bar), the whole buoy bobs; no floor; one-shot ring
   makeHeronStatue(): 2.5 m tall stone heron on a two-step plinth (lower step 0.99 x 0.75 m, 0.36 m high; upper step 0.73 x 0.67 m, 0.30 m high), base y = 0, centred on the lower step; pieces stone (one-sided) and leaves (leaves, stems, flowers; double-sided); static, no floor, no one-shots
   makeFrogStone(): 2.0 m tall to the eye tops, 2.71 m wide with the leaves, 1.81 m deep; pieces stone (frog and boulders) and plants (leaves and flower, two-sided, wind sway); no floor, no one-shots
   makeBoardwalk(opt): a 4.0 m long, 1.52 m wide plank deck (along z, ends flush at z = -2 / +2, so sections tile with origins 4 m apart), top 1.25 m above the stilt feet (y = 0), centred on x = 0; six stilts in three pairs with clamp blocks, bolts and stones; one still piece; floor = the flat deck top between the stilt caps { y 1.25, w 1.24, d 4.00 }; opt.sections = n builds n sections toward -z; no one-shots
   makePondskater(): 1.5 m across the feet, 1.85 m front to rear pads, 0.9 m tall; pieces body, eyel, eyer, thigh/shin/pad x 4 legs (fl fr rl rr, two-bone legs solved each frame, pads flat on y = 0 = the water); no floor; moving = skate glide; one-shots bump, hurt
   makeFennimore(): frog NPC, 2.7 m to the hat top; parts body (+ strap, buckle, buttons), head, hat, armL, armR, legL, legR, bag (creel), rod (on his back; in his right hand for cast and reel), line + bob (bobber and hook, hang from the rod tip); no floor; walk; one-shots cast, reel, talk
======================= */
let MERE_ATLAS = null, MERE_P = null, MERE_RIG = null;
function mereInit() {
  if (MERE_P) return;
  MERE_ATLAS = tex('mere_atlas', 1); MERE_ATLAS.wrapS = MERE_ATLAS.wrapT = THREE.ClampToEdgeWrapping;
  MERE_RIG = JSON.parse(window.__TEX.mere_rig); MERE_P = mereReadMesh();
}
function mereRig(model) { mereInit(); return MERE_RIG.models[model]; }
function mereReadMesh() {
  const T = window.__TEX, s = atob(T.mere_mesh.slice(T.mere_mesh.indexOf(',') + 1)), a = new Uint8Array(s.length);
  for (let i = 0; i < s.length; i++) a[i] = s.charCodeAt(i);
  const dv = new DataView(a.buffer), n = dv.getUint32(4, true), Q = MERE_RIG.posq, out = {}; let o = 8;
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
const mereTris = names => { mereInit(); return names.reduce((s, n) => s + MERE_P[n].tris, 0); };
const mereNames = model => { mereInit(); return Object.keys(MERE_P).filter(n => n.startsWith(model + '.')); };
// Pip's baked look (art shading kept, uLit of the scene light, dithered fade) + hit flash + glow from the atlas alpha.
// opt.sway (metres): wind sway for pieces stored with a per-vertex sway weight (plants, cloth, ropes, like the trees);
// drive it with mat.userData.u.uTime.value = <group>T(root, t) in anim(); uSway scales it (0 = still).
function makeMereMat(opt = {}) {
  mereInit();
  const m = new THREE.MeshLambertMaterial({ map: MERE_ATLAS, flatShading: true, side: opt.side ?? THREE.FrontSide });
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
  m.customProgramCacheKey = () => 'mereBake' + (opt.side === THREE.DoubleSide ? '2' : '') + (opt.sway !== undefined ? 's' : '');
  return m;
}
// additive light (flames, glints, water sheets): colour = atlas texel x per-vertex brightness x uAmt
function makeMereFxMat(amt = 1) {
  mereInit();
  const m = new THREE.MeshBasicMaterial({ map: MERE_ATLAS, vertexColors: true, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide, fog: false });
  m.userData.u = { uFade: { value: 1 }, uAmt: { value: amt } };
  m.onBeforeCompile = sh => {
    Object.assign(sh.uniforms, m.userData.u);
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', '#include <common>\nuniform float uFade, uAmt;')
      .replace('#include <opaque_fragment>', 'outgoingLight *= uAmt * uFade; diffuseColor.a = 1.;\n#include <opaque_fragment>');
  };
  m.customProgramCacheKey = () => 'mereFx';
  return m;
}
// a mesh for one baked piece ('<model>.<piece>'); the geometry is shared, so clone it first if you will edit its vertices
function mereMesh(name, mat) { mereInit(); const p = MERE_P[name]; if (!p) throw new Error('mere: no piece ' + name); return new THREE.Mesh(p.geo, mat); }
// a pivot group at a rig point, holding one piece re-centred on that point (so rotating the group turns the piece about the pivot)
function merePivot(name, mat, at) {
  const g = new THREE.Group(); g.position.set(at[0], at[1], at[2]); const m = mereMesh(name, mat); m.position.set(-at[0], -at[1], -at[2]); g.add(m); g.userData.mesh = m; return g;
}
function mereCommon(root, mats, fx = []) {
  Object.assign(root.userData, {
    setFade: v => { for (const m of mats.concat(fx)) m.userData.u.uFade.value = v; },
    setFlash: v => { for (const m of mats) m.userData.u.uFlash.value = Math.max(0, Math.min(1, v)); } });
}
// one-shots: play(name) calls mereStart(root, name); anim() calls mereAct(root, dt, { name: seconds, ... }) which returns
// { name, at } (seconds since the one-shot started) or null when idle. A frozen pose { act, at } overrides it for the proof frames.
function mereStart(root, name) { root.userData.act = name; root.userData.actT = 0; }
function mereAct(root, dt, len) {
  const u = root.userData, Q = u.pose;
  if (Q) return Q.act ? { name: Q.act, at: Q.at ?? 0 } : null;
  if (!u.act) return null;
  u.actT = (u.actT || 0) + (dt || 0);
  if (u.actT >= (len[u.act] ?? 1)) { u.act = null; u.actT = 0; return null; }
  return { name: u.act, at: u.actT };
}
// the clock a model should use: the frozen pose time if any, else the scene time
const mereT = (root, t) => { const Q = root.userData.pose; return Q && Q.t !== undefined ? Q.t : t; };

/* ---------------- The sunken belfry ---------------- */
// The Sunken Belfry (H3 sheet), two states from one make function: makeSunkenBelfry({ state: 'whole' | 'sunk' }) -> THREE.Group.
// Base y = 0, faces +z (the door and the round window), 1 unit = 1 m, the tower's base centred on the origin. Both states are the same
// tower (same plinth, shaft, ledge, door and window), so the whole one can be shown upside down as the lake's reflection.
//  whole: 12 m to the finial; pieces whole (still body), bell (bronze bell, clapper and hanger on a pivot at rig.bell: it stirs in the
//         wind and play('ring') swings it hard, dying away over 3 s), wplant (vines, hibiscus, grass: double-sided, sway).
//         The round window glows warm (atlas alpha). No floor.
//  sunk:  the belfry broken down to ragged stone courses, no roof and no bell, the tower turned and leaning over (rig.leanDeg) and
//         lifted so its lowest corner rests on y = 0 (the lake bed); four rocks stand round it. The lake is NOT part of the model:
//         put the water surface at y = rig.water of the model (userData.water). Pieces sunk, splant.
// userData.pose (proof frames): { t, still, act, at }.
const mereBelfryActs = { ring: 3.2 };
function makeSunkenBelfry(opt = {}) {
  mereInit();
  const state = opt.state === 'sunk' ? 'sunk' : 'whole', whole = state === 'whole';
  const R = mereRig('belfry'), root = new THREE.Group();
  const mat = makeMereMat({ glow: whole ? .75 : 0, tint: [.55, .32, .04] });
  const pmat = makeMereMat({ side: THREE.DoubleSide, sway: .06 });
  root.add(mereMesh('belfry.' + state, mat));
  root.add(mereMesh('belfry.' + (whole ? 'wplant' : 'splant'), pmat));
  const parts = {};
  if (whole) { parts.bell = merePivot('belfry.bell', mat, R.bell); root.add(parts.bell); }
  const mine = whole ? ['whole', 'bell', 'wplant'] : ['sunk', 'splant'];
  const names = mereNames('belfry').filter(n => mine.includes(n.split('.')[1]));
  root.userData = {
    tris: mereTris(names), pieces: names.length, parts, state, mat, pmat, water: whole ? 0 : R.water,
    anim: mereBelfryAnim,
    play(name) { if (name === 'ring' && root.userData.state === 'whole') mereStart(root, name); }
  };
  mereCommon(root, [mat, pmat]);
  mereBelfryAnim(root, 0, false, 0);
  return root;
}
function mereBelfryAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, tt = mereT(root, t), still = !!(Q && Q.still);
  u.pmat.userData.u.uTime.value = still ? 0 : tt; u.pmat.userData.u.uSway.value = still ? 0 : .06;
  if (u.state !== 'whole') return;
  u.mat.userData.u.uGlow.value = still ? .75 : .7 + .05 * Math.sin(tt * 1.3) + .02 * Math.sin(tt * 4.1 + 1);
  // the bell: stirs a little in the wind; 'ring' swings it side to side (about the axle, along z), dying away
  let a = still ? 0 : .03 * Math.sin(tt * 1.1) + .012 * Math.sin(tt * 2.7 + 1);
  const A = mereAct(root, dt, mereBelfryActs);
  if (A && A.name === 'ring') { const s = A.at, k = Math.min(1, s / .25); a += .42 * k * Math.exp(-s * .85) * Math.sin(s * 4.4); }
  u.parts.bell.rotation.z = a;
}

/* ---------------- Weeping willow ---------------- */
// Weeping willow (K4 wetland kit, top row left): a 7 m willow - a twisted, leaning seven-sided trunk with a lobed root foot and five
// boughs, five drooping crowns (each a low dome cap with a curtain of saw-tipped hanging frond strips, the front ones with a darker
// inner curtain) and, at its foot, two leafy bushes, two pink flowers (placed once, as drawn) and two rocks.
// Pieces: tree (trunk, boughs and crowns; every crown vertex carries a sway weight, 0 at the crown top .. 1 at the frond tips; the
// trunk and boughs never move) and foot (bushes, flowers, rocks; still).
// Moves: the hanging fronds sway in the wind (the material's opt.sway; phase from the tree's world position, so a row of willows never
// sways in step). No one-shots. Frozen frames: userData.pose = { t, still }.
// opts: { mat, fmat } share materials between many willows (call anim for one of them per frame), { sway } scales the sway.
// userData.trunkR (trunk radius at chest height, for collision), userData.foot = { r } (root foot), userData.canopy = { y0, y1, r }.
function makeWillow(opts = {}) {
  mereInit();
  const R = mereRig('willow'), sw = MERE_WILLOW_SWAY * (opts.sway ?? 1);
  const mat = opts.mat || makeMereMat({ lit: .3, sway: sw, swayFreq: .7, side: THREE.DoubleSide }), fmat = opts.fmat || makeMereMat({ lit: .3, side: THREE.DoubleSide });
  const root = new THREE.Group(), tree = mereMesh('willow.tree', mat), foot = mereMesh('willow.foot', fmat);
  root.add(tree, foot);
  const names = mereNames('willow');
  root.userData = {
    parts: { tree, foot }, mat, fmat, sway: sw, tris: mereTris(names), pieces: names.length,
    trunkR: R.trunkR, foot: { r: R.footR }, canopy: R.canopy,
    anim: mereWillowAnim, play() {}
  };
  mereCommon(root, [mat, fmat]);
  mereWillowAnim(root, 0, false, 0);
  return root;
}
const MERE_WILLOW_SWAY = .22;          // metres of sway at a frond tip
function mereWillowAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, still = !!(Q && Q.still), tt = mereT(root, t);
  u.mat.userData.u.uTime.value = tt; u.mat.userData.u.uSway.value = still ? 0 : u.sway;
}

/* ---------------- Cattail reeds ---------------- */
// Cattail reeds (K4 wetland kit, top row, middle): a 1.5 m clump of ten flat-faceted green-yellow leaves fanning out from the foot,
// three cattails (thin stem, 5-sided orange-brown faceted head, pale spike on top) and five grey stones at the foot.
// The small blue pool drawn at the foot is not part of the model (set it in the scene if wanted). 100 triangles, one 128 tile.
// Pieces: reeds (leaves, stems, heads, spikes; every vertex carries a sway weight, 0 at the foot .. 1 at a leaf tip / the heads),
//         stones (still).
// Moves: wind sway (the material's opt.sway; phase from the clump's world position so a reed bed never sways in step).
// No one-shots. Frozen frames: userData.pose = { t, still }.
// opts: { mat } shares one material between many clumps (call anim for one of them per frame), { sway } scales the sway.
// userData.r = clump radius (for spacing), userData.h = height.
function makeCattails(opts = {}) {
  mereInit();
  const R = mereRig('cattails'), sw = mereCattailsSway * (opts.sway ?? 1);
  const mat = opts.mat || makeMereMat({ lit: .3, sway: sw, swayFreq: 1.2, side: THREE.DoubleSide });
  const root = new THREE.Group(), reeds = mereMesh('cattails.reeds', mat), stones = mereMesh('cattails.stones', mat);
  root.add(reeds, stones);
  const names = mereNames('cattails');
  root.userData = {
    parts: { reeds, stones }, mat, sway: sw, tris: mereTris(names), pieces: names.length,
    r: R.r, h: R.h,
    anim: mereCattailsAnim, play() {}
  };
  mereCommon(root, [mat]);
  mereCattailsAnim(root, 0, false, 0);
  return root;
}
const mereCattailsSway = .07;                // metres of sway at a leaf tip / cattail head
function mereCattailsAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, still = !!(Q && Q.still), tt = mereT(root, t);
  u.mat.userData.u.uTime.value = tt; u.mat.userData.u.uSway.value = still ? 0 : u.sway;
}

/* ---------------- Lily pad with flower ---------------- */
// Lily pad with flower (K4 wetland kit, top row, right): a 1 m round faceted pad, 6 cm thick, with a wedge notch opening to the
// front-left, and a pink water-lily standing a little behind and right of the pad's middle (six broad outer petals, five upright
// inner petals, a yellow stamen crown). Used many times: one still piece, 40 triangles, one 128 tile.
// Floor: the flat pad top (userData.floor = { y, r }, a circle round the pad centre; the flower stands in it).
// No moves, no one-shots (nothing to freeze: userData.pose is accepted and ignored).
// opts: { mat } shares one material between many pads.
// userData.r = pad radius (for spacing), userData.h = height to the tallest petal tip, userData.flower = [x, z] of the flower centre.
function makeLilyPad(opts = {}) {
  mereInit();
  const R = mereRig('lilypad');
  const mat = opts.mat || makeMereMat({ lit: .3, side: THREE.DoubleSide });   // the petals are single two-sided triangles
  const root = new THREE.Group(), pad = mereMesh('lilypad.pad', mat);
  root.add(pad);
  const names = mereNames('lilypad');
  root.userData = {
    parts: { pad }, mat, tris: mereTris(names), pieces: names.length,
    r: R.r, h: R.h, flower: R.flower,
    floor: { y: R.floor.y, r: R.floor.r },
    anim: mereLilyPadAnim, play() {}
  };
  mereCommon(root, [mat]);
  return root;
}
function mereLilyPadAnim(root, t, moving, dt) {}

/* ---------------- Mooring post ---------------- */
// Mooring post (K4 wetland kit, middle row, left): a square 1.5 m timber post with a mossy top and a mossy, pebbled foot, two turns
// of rope round its middle and the loose end hanging down its right side and lying along the ground to a knot and a frayed tip.
// 117 triangles, one 128 tile. One still piece: post (post, coil, trail, knot, fray). No moves, no one-shots, no floor.
// The rope's loose end trails off toward +x and a little back (-z); its tip lies about 1.3 m from the post's centre.
// Frozen frames: userData.pose = { t, still } (nothing moves). userData.r = footprint radius incl. the trailing rope, userData.h = height.
function makeMooringPost() {
  mereInit();
  const R = mereRig('mooring'), mat = makeMereMat({ lit: .3 });
  const root = new THREE.Group(), post = mereMesh('mooring.post', mat);
  root.add(post);
  const names = mereNames('mooring');
  root.userData = {
    parts: { post }, mat, tris: mereTris(names), pieces: names.length, r: R.r, h: R.h,
    anim: mereMooringAnim, play() {}
  };
  mereCommon(root, [mat]);
  mereMooringAnim(root, 0, false, 0);
  return root;
}
function mereMooringAnim(root, t, moving, dt) {
  const u = root.userData; u.mat.userData.u.uTime.value = mereT(root, t);
}

/* ---------------- Log raft with pole ---------------- */
// Log raft with pole (K4 wetland kit, middle row, middle): five 8-sided logs side by side with cut, ringed ends to the front (+z),
// two square cross-sticks near the ends, each with a rope lying along it and a rope lashing round the outer log at both ends, and a
// punting pole whose foot rests on the deck at the front right, leaning straight back over the raft.
// 260 triangles, one 256 tile. Pieces: raft (still) and pole (its own piece on a pivot at its foot: userData.parts.pole; the level
// can lift or turn it: set userData.poleLift (metres up) or move / turn parts.pole itself, or hide it).
// Floor: the flat log tops, userData.floor = { y, w, d }.
// The cross-sticks, ropes and lashings stand a little above the floor (up to about 0.2 m); there are no one-shots.
// Frozen frames: userData.pose = { t, still, lift } (lift = pole raised that many metres; nothing moves on its own).
function makeLogRaft() {
  mereInit();
  const R = mereRig('raft'), mat = makeMereMat({ lit: .3 });
  const root = new THREE.Group(), body = mereMesh('raft.raft', mat), pole = merePivot('raft.pole', mat, R.poleFoot);
  root.add(body, pole);
  const names = mereNames('raft');
  root.userData = {
    parts: { body, pole }, mat, tris: mereTris(names), pieces: names.length,
    floor: { y: R.floor.y, w: R.floor.w, d: R.floor.d }, poleFoot: R.poleFoot, poleTip: R.poleTip, poleHalf: R.poleHalf,
    anim: mereRaftAnim, play() {}
  };
  mereCommon(root, [mat]);
  mereRaftAnim(root, 0, false, 0);
  return root;
}
function mereRaftAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, lift = Q && Q.lift !== undefined ? Q.lift : u.poleLift;
  u.mat.userData.u.uTime.value = mereT(root, t);
  if (lift !== undefined) u.parts.pole.position.y = u.poleFoot[1] + lift;
}

/* ---------------- Bell buoy ---------------- */
// Bell buoy (K4 wetland kit, middle row, right): a 12-sided float painted in red and cream stripes with moss round its foot, two
// brass brackets on its top holding a square bent frame up to a ring, and a brass bell hanging from the ring on its link.
// y = 0 is the waterline: about 0.15 m of the float hangs below it. 2.0 m from the float's bottom to the ring's top.
// Pieces: body (float, brackets, frame, ring) and bell (link + bell + clapper, on a pivot at the ring's bottom bar, mereRig('buoy').pivot).
// Moves: the whole buoy bobs gently and rocks a little (an inner group, so the game can still place the root); the bell sways a touch
// with the rocking. play('ring') swings the bell hard front-to-back (about x, clear of the frame posts) and lets it settle.
// Frozen frames: userData.pose = { t, still, act, at }. No floor.
const MERE_BUOY_ACTS = { ring: 3.2 };
function makeBellBuoy() {
  mereInit();
  const R = mereRig('buoy'), mat = makeMereMat({ lit: .3 });
  const root = new THREE.Group(), bob = new THREE.Group(), body = mereMesh('buoy.body', mat), bell = merePivot('buoy.bell', mat, R.pivot);
  bob.add(body, bell); root.add(bob);
  const names = mereNames('buoy');
  root.userData = {
    parts: { bob, body, bell }, mat, tris: mereTris(names), pieces: names.length, below: R.below, r: R.r,
    anim: mereBuoyAnim, play(name) { if (MERE_BUOY_ACTS[name]) mereStart(root, name); }
  };
  mereCommon(root, [mat]);
  mereBuoyAnim(root, 0, false, 0);
  return root;
}
function mereBuoyAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, still = !!(Q && Q.still), tt = mereT(root, t), sw = still ? 0 : 1;
  const A = mereAct(root, dt, MERE_BUOY_ACTS);
  // gentle bob (about 4 cm) and rock (about 2 degrees), on slow waves that never quite repeat
  const ry = .04 * Math.sin(tt * 1.3) + .015 * Math.sin(tt * 2.1 + 1.0);
  const rx = .035 * Math.sin(tt * 1.1 + .4), rz = .03 * Math.sin(tt * .9 + 2.0);
  u.parts.bob.position.y = ry * sw; u.parts.bob.rotation.set(rx * sw, 0, rz * sw);
  // the bell lags the rocking a little
  let bx = -.6 * rx * sw + .04 * Math.sin(tt * 2.4) * sw, bz = -.4 * rz * sw;
  if (A && A.name === 'ring') {
    // a hard swing to the front (up to ~55 degrees) that dies away over three seconds, with a small shiver across
    const a = A.at, k = Math.min(1, a / .08), e = Math.exp(-a * 1.3);
    bx += .95 * k * e * Math.sin(a * 5.2 + .2);
    bz += .06 * Math.sin(a * 11) * Math.exp(-a * 2.5);
  }
  u.parts.bell.rotation.set(bx, 0, bz);
  u.mat.userData.u.uTime.value = tt;
}

/* ---------------- Heron statue ---------------- */
// Heron statue (K4 wetland kit, bottom row, left): a carved stone heron standing on a two-step stone plinth, with leaf clumps and
// three pink flowers at the plinth's foot (placed once). 2.5 m from the plinth's bottom to the top of the head; the plinth's wide drawn
// face looks to +z and the heron faces along the camera's right in the drawing (beak toward +x / -z).
// 390 triangles, one 256 tile. Pieces: stone (plinth + heron, one-sided) and leaves (leaves, stems, flowers, double-sided).
// Static: nothing moves and there are no one-shots. No floor (the lower step's ledge is too narrow to stand on).
// Frozen frames: userData.pose = { t, still } (nothing changes).
function makeHeronStatue() {
  mereInit();
  const mat = makeMereMat({ lit: .3 }), leafMat = makeMereMat({ lit: .3, side: THREE.DoubleSide });
  const root = new THREE.Group(), stone = mereMesh('heron.stone', mat), leaves = mereMesh('heron.leaves', leafMat);
  root.add(stone, leaves);
  const names = mereNames('heron');
  root.userData = {
    parts: { stone, leaves }, mat, tris: mereTris(names), pieces: names.length,
    anim: mereHeronAnim, play() {}
  };
  mereCommon(root, [mat, leafMat]);
  mereHeronAnim(root, 0, false, 0);
  return root;
}
function mereHeronAnim(root, t, moving, dt) {
  root.userData.mat.userData.u.uTime.value = mereT(root, t);
}

/* ---------------- Frog standing stone ---------------- */
// Frog standing stone (K4 wetland kit, bottom row, middle): a 2 m carved stone frog sitting up, big round eyes on top of a wide
// head with a carved smile, thick front legs and toed feet, mossy all over (moss painted from the art), two boulders at its feet
// and a dark one behind on the right, green leaves on both sides and one pink hibiscus flower at its left foot.
// Pieces: stone (frog and boulders, still) and plants (leaves and flower: two-sided cards with a gentle wind sway, 0 at the leaf
// bases .. 1 at the tips). No one-shots, no floor. Frozen frames: userData.pose = { t, still }.
// userData.r = footprint radius, userData.h = height.
const mereFrogStoneSway = .035;              // metres of sway at a leaf tip
function makeFrogStone() {
  mereInit();
  const R = mereRig('frogstone');
  const mat = makeMereMat({ lit: .3 }), pmat = makeMereMat({ lit: .3, sway: mereFrogStoneSway, swayFreq: 1.1, side: THREE.DoubleSide });
  const root = new THREE.Group(), stone = mereMesh('frogstone.stone', mat), plants = mereMesh('frogstone.plants', pmat);
  root.add(stone, plants);
  const names = mereNames('frogstone');
  root.userData = {
    parts: { stone, plants }, mat, pmat, tris: mereTris(names), pieces: names.length, r: R.r, h: R.h,
    anim: mereFrogStoneAnim, play() {}
  };
  mereCommon(root, [mat, pmat]);
  mereFrogStoneAnim(root, 0, false, 0);
  return root;
}
function mereFrogStoneAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, still = !!(Q && Q.still), tt = mereT(root, t);
  u.mat.userData.u.uTime.value = tt; u.pmat.userData.u.uTime.value = tt; u.pmat.userData.u.uSway.value = still ? 0 : mereFrogStoneSway;
}

/* ---------------- Boardwalk on stilts ---------------- */
// Boardwalk on stilts (K4 wetland kit, bottom row, right): one 4 m section of flat plank deck on six square stilts in three pairs
// (one each side, standing up through the deck's edge to a cap above it), each stilt with a bolted clamp block on its outer face at
// the deck's edge and pale stones stuck to its mossy foot.
// makeBoardwalk(opt) -> THREE.Group; base y = 0 (stilt feet), the deck runs along z from -2 to +2 m (ends flush, so sections tile end to
// end with their origins 4 m apart along z; the drawn near end is +z), centred on x = 0. 192 triangles per section, one 256 tile.
// opt.sections = n (default 1) builds n sections in a row toward -z (section k's origin at z = -4k); the floor then covers them all.
// Floor: the flat deck top, userData.floor = { y, w, d } (d and the centre z grow with sections: floor.z is the run's centre).
// Nothing moves; there are no one-shots.
function makeBoardwalk(opt = {}) {
  mereInit();
  const R = mereRig('boardwalk'), mat = makeMereMat({ lit: .3 });
  const root = new THREE.Group(), body = mereMesh('boardwalk.walk', mat), n = Math.max(1, opt.sections | 0 || 1), more = [];
  root.add(body);
  for (let k = 1; k < n; k++) { const b = mereMesh('boardwalk.walk', mat); b.position.z = -R.len * k; root.add(b); more.push(b); }
  const names = mereNames('boardwalk');
  root.userData = {
    parts: { body }, mat, more, tris: mereTris(names) * n, pieces: names.length, len: R.len, sections: n,
    floor: { y: R.floor.y, w: R.floor.w, d: R.floor.d * n, z: -R.len * (n - 1) / 2 }, ends: [-R.len / 2 - R.len * (n - 1), R.len / 2],
    stilts: R.stilts, anim: mereBoardwalkAnim, play() {}
  };
  mereCommon(root, [mat]);
  return root;
}
function mereBoardwalkAnim(root, t, moving, dt) {
  root.userData.mat.userData.u.uTime.value = mereT(root, t);
}

/* ---------------- Pondskater, water strider (foe) ---------------- */
// Pondskater, a teal water strider (foe). makePondskater() -> THREE.Group; feet on y = 0 (the level puts that on the water surface),
// faces +z, the skater's own left = +x, 1 unit = 1 m. It is 1.5 m across the feet (left to right), 1.85 m from the front pads to the
// rear pads and 0.9 m tall. Pieces: body (shell, head, crest, cream belly), eyel / eyer, and per leg (fl, fr, rl, rr) thigh, shin and a
// flat foot pad. The legs are solved every frame (two bones, a real knee): the hip rides on the body, the pad stays flat on the water.
// moving = true: skate glide (the rear pair, then the front pair push back together; the body surges and glides between pushes).
// One-shots: play('bump') (a lunge forward that snaps the beak down, 0.8 s), play('hurt') (a jolt back with squinting eyes, 0.55 s);
// setFlash(v) for the hit flash. userData.pose (proof frames): { t, still, moving, act, at, flash }.
const merePondskaterActs = { bump: .8, hurt: .55 };
const merePondskaterLegs = ['fl', 'fr', 'rl', 'rr'];
const merePondskaterTmp = { h: new THREE.Vector3(), t: new THREE.Vector3(), k: new THREE.Vector3(), d: new THREE.Vector3(), b: new THREE.Vector3(),
  q: new THREE.Quaternion() };
function makePondskater() {
  mereInit();
  const R = mereRig('pondskater'), mat = makeMereMat({ lit: .3 }), root = new THREE.Group();
  const V = a => new THREE.Vector3(a[0], a[1], a[2]);
  const body = merePivot('pondskater.body', mat, R.body); root.add(body);
  const parts = { body }, legs = [];
  for (const s of ['l', 'r']) {      // eyes ride on the body (their pivot is the ball's centre)
    const e = merePivot('pondskater.eye' + s, mat, R.eye[s]); e.position.sub(body.position); body.add(e); parts['eye' + s] = e;
  }
  for (const n of merePondskaterLegs) {
    const L = R.legs[n], H = V(L.h), K = V(L.k), F = V(L.f), T = V(L.t);
    const thigh = merePivot('pondskater.thigh' + n, mat, L.h), shin = merePivot('pondskater.shin' + n, mat, L.k), pad = merePivot('pondskater.pad' + n, mat, L.f);
    root.add(thigh, shin, pad); parts['thigh' + n] = thigh; parts['shin' + n] = shin; parts['pad' + n] = pad;
    const a1 = K.clone().sub(H), a2 = T.clone().sub(K), dHT = T.clone().sub(H);
    // the knee bends toward this side of the hip-to-pad line (as sculpted)
    const bend = a1.clone().sub(dHT.clone().multiplyScalar(a1.dot(dHT) / dHT.lengthSq())).normalize();
    legs.push({ n, H, K, F, T, l1: a1.length(), l2: a2.length(), u1: a1.normalize(), u2: a2.normalize(), bend, thigh, shin, pad,
      hip: H.clone().sub(body.position), front: n[0] === 'f', sx: n[1] === 'l' ? 1 : -1 });
  }
  const names = mereNames('pondskater');
  root.userData = { tris: mereTris(names), pieces: names.length, parts, legs, mat, blend: 0, walkT: 0, rest: body.position.clone(), m4: new THREE.Matrix4(),
    anim: merePondskaterAnim, play: name => { if (merePondskaterActs[name]) mereStart(root, name); } };
  mereCommon(root, [mat]);
  merePondskaterAnim(root, 0, false, 0);
  return root;
}
function merePondskaterAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, tt = mereT(root, t), still = !!(Q && Q.still), P = u.parts, B = P.body, X = merePondskaterTmp;
  const A = mereAct(root, dt, merePondskaterActs), act = A ? A.name : null, at = A ? A.at : 0;
  const sm = x => { x = Math.min(1, Math.max(0, x)); return x * x * (3 - 2 * x); };
  if (Q && Q.flash !== undefined) u.mat.userData.u.uFlash.value = Q.flash;      // proof frames only: the hit flash
  // glide cycle (1.2 s): the rear pair pushes over its first 35 %, the front pair from 50 % to 85 %; each push slides both pads of the
  // pair 0.24 m back over the water, the recovery slides them forward again; the body surges forward a little on each push
  const PER = 1.2;
  if (Q) { u.blend = Q.moving ? 1 : 0; u.walkT = (Q.walk ?? tt) / PER; }
  else { u.blend += ((moving ? 1 : 0) - u.blend) * Math.min(1, (dt || 0) * 5); u.walkT += (dt || 0) / PER * u.blend; }
  const k = u.blend, ph = u.walkT - Math.floor(u.walkT), idle = still ? 0 : 1 - k;
  const stroke = (p0) => { const p = ((ph - p0) % 1 + 1) % 1; return p < .35 ? -.5 + sm(p / .35) : .5 - sm((p - .35) / .65); };   // pad offset -.5 .. .5 (fraction of the stroke)
  const push = p0 => { const p = ((ph - p0) % 1 + 1) % 1; return p < .35 ? Math.sin(Math.PI * p / .35) : 0; };
  const surge = (push(0) + push(.5)) * .045 * k;
  // body channels (metres, radians)
  let bz = surge + .02 * k, by = (still ? 0 : Math.sin(tt * 1.9) * .012 * idle) - (push(0) + push(.5)) * .02 * k, rx = .05 * k - (push(.5) - push(0)) * .03 * k, ry = 0, rz = 0;
  let eyeS = 1, slideF = 0, slideR = 0;
  if (act === 'bump') {           // crouch back a little, then lunge forward and stab the beak down, then settle
    const s = at / merePondskaterActs.bump;
    const wind = sm(s / .25) * (1 - sm((s - .25) / .12)), lunge = sm((s - .25) / .15) * (1 - sm((s - .6) / .4));
    bz += -.06 * wind + .26 * lunge; by += .03 * wind - .1 * lunge; rx += -.08 * wind + .32 * lunge;
    slideR = .14 * lunge; slideF = .06 * lunge;     // the pads slide along the water a little so the legs keep their reach
  } else if (act === 'hurt') {    // knocked back and up, tipped tail-down, eyes squint, then settles
    const s = at / merePondskaterActs.hurt, j = Math.sin(Math.PI * Math.min(1, s / .6)) * (1 - .4 * s);
    bz -= .1 * j; by += .06 * j; rx -= .22 * j; rz = Math.sin(s * Math.PI * 3) * .08 * (1 - s); eyeS = 1 - .35 * j; slideR = -.05 * j; slideF = -.08 * j;
  }
  if (!still) ry += Math.sin(tt * .7) * .05 * idle;
  B.position.set(u.rest.x, u.rest.y + by, u.rest.z + bz); B.rotation.set(rx, ry, rz); u.m4.makeRotationFromEuler(B.rotation);
  for (const s of ['l', 'r']) { const e = P['eye' + s]; e.scale.set(1, eyeS, 1); e.rotation.set(0, still ? 0 : Math.sin(tt * 1.1 + (s === 'l' ? 0 : 1.7)) * .25 * idle, 0); }
  for (const L of u.legs) {
    // the pad: rest spot + the glide stroke + one-shot slides, always flat on the water (y = 0)
    const off = (L.front ? stroke(.5) : stroke(0)) * .24 * k + (L.front ? slideF : slideR);
    const tw = still ? 0 : Math.sin(tt * 1.3 + (L.front ? 0 : 2) + L.sx) * .008 * idle;      // a faint idle shuffle
    X.t.set(L.T.x + tw, L.T.y, L.T.z + off);
    // the hip rides on the body
    X.h.copy(L.hip).applyMatrix4(u.m4).add(B.position);
    X.d.copy(X.t).sub(X.h); let d = X.d.length(); const reach = (L.l1 + L.l2) * .985;
    if (d > reach) { X.t.sub(X.h); X.t.y = 0; const hy = L.T.y - X.h.y; const flat = Math.sqrt(Math.max(1e-6, reach * reach - hy * hy)); X.t.setLength(flat); X.t.add(X.h); X.t.y = L.T.y; X.d.copy(X.t).sub(X.h); d = X.d.length(); }
    d = Math.max(d, Math.abs(L.l1 - L.l2) + 1e-3);
    const dir = X.d.clone().normalize(), a = (L.l1 * L.l1 - L.l2 * L.l2 + d * d) / (2 * d), hh = Math.sqrt(Math.max(0, L.l1 * L.l1 - a * a));
    X.b.copy(L.bend).sub(dir.clone().multiplyScalar(L.bend.dot(dir))).normalize();
    X.k.copy(X.h).addScaledVector(dir, a).addScaledVector(X.b, hh);
    L.thigh.position.copy(X.h); L.thigh.quaternion.setFromUnitVectors(L.u1, X.d.copy(X.k).sub(X.h).normalize());
    L.shin.position.copy(X.k); L.shin.quaternion.setFromUnitVectors(L.u2, X.d.copy(X.t).sub(X.k).normalize());
    L.pad.position.set(L.F.x + (X.t.x - L.T.x), 0, L.F.z + (X.t.z - L.T.z));
  }
}

/* ---------------- Fennimore, frog fisherman ---------------- */
// Fennimore, the frog fisherman (NPC). Pieces: body (torso + patched vest, cross-body strap, brass buckle and buttons), head, hat (yellow
// rain hat + band), arml / armr, legl / legr (three-toed feet), bag (woven creel basket + brass stud), rod (fishing rod with cord wraps and
// a brass butt cap: on his back at rest, in his right hand for cast and reel), line (one thin strand) and bob (red-and-white bobber + hook)
// hanging from the rod's top wrap. Pivots come from mereRig('fennimore').pivots.
// Moves: idle (breathing, slow head turn, the bobber swings a little), walk (moving = true: a frog waddle, the hat, basket and bobber
// bounce), one-shots play('cast' | 'reel' | 'talk'). Frozen frames: userData.pose = { t, still, act, at, moving }.
const MERE_FENNIMORE_ACTS = { cast: 3.6, reel: 3.4, talk: 2.6 };
const mereFennimoreE = s => { s = Math.min(1, Math.max(0, s)); return s * s * (3 - 2 * s); };
// envelope: 0 -> 1 over `a` seconds, holds, 1 -> 0 over the last `b` seconds of `len`
const mereFennimoreEnv = (at, len, a, b) => mereFennimoreE(at / a) * mereFennimoreE((len - at) / b);
const mereFennimoreLerp = (k, pts) => {      // piecewise-smooth keyframes [[time, value], ...]
  if (k <= pts[0][0]) return pts[0][1];
  for (let i = 1; i < pts.length; i++) if (k <= pts[i][0]) { const [t0, a] = pts[i - 1], [t1, b] = pts[i]; return a + (b - a) * mereFennimoreE((k - t0) / (t1 - t0)); }
  return pts[pts.length - 1][1];
};
const mereFennimoreTmp = { a: new THREE.Vector3(), b: new THREE.Vector3(), d: new THREE.Vector3(), h: new THREE.Vector3(), g: new THREE.Vector3(), q: new THREE.Quaternion(),
  dn: new THREE.Vector3(0, -1, 0), id: new THREE.Quaternion() };
function makeFennimore() {
  mereInit();
  const R = mereRig('fennimore'), PV = R.pivots, mat = makeMereMat({ lit: .3 });
  const root = new THREE.Group(), rig = new THREE.Group(); root.add(rig);
  const piv = (piece, key, parent) => {
    const g = merePivot('fennimore.' + piece, mat, PV[key]);
    if (parent) { const p = PV[parent.userData.key]; g.position.set(PV[key][0] - p[0], PV[key][1] - p[1], PV[key][2] - p[2]); }
    g.userData.key = key; g.userData.rest = g.position.clone(); (parent || rig).add(g); return g;
  };
  const body = piv('body', 'body'), legL = piv('legl', 'legL'), legR = piv('legr', 'legR');
  const head = piv('head', 'head', body), hat = piv('hat', 'hat', head), armL = piv('arml', 'armL', body), armR = piv('armr', 'armR', body);
  const bag = piv('bag', 'bag', body), rod = piv('rod', 'rod', body), line = piv('line', 'line', body), bob = piv('bob', 'bob', body);
  const V3 = (a, b) => new THREE.Vector3(a[0] - b[0], a[1] - b[1], a[2] - b[2]), dir = (x, y, z) => new THREE.Vector3(x, y, z).normalize();
  const rodDir = V3(R.rodT, R.rodB).normalize(), held = d => new THREE.Quaternion().setFromUnitVectors(rodDir, d);
  const geo = {
    tip: V3(R.lineAt, PV.rod),                // where the line leaves the rod, in the rod's own frame
    lineLen: R.lineAt[1] - R.bobTop[1],       // the line's length as sculpted (rest)
    hand: V3(R.handR, PV.armR),               // right palm, in the right arm's frame (the rod's grip goes here)
    qUp: held(dir(-.15, .8, -.58)), qFwd: held(dir(-.05, .42, .9)), qReel: held(dir(-.05, .55, .83)),
    land: new THREE.Vector3(-.3, -.5, 3.4)    // where the cast bobber lands (body frame: about 5 cm above the ground, 3.4 m ahead)
  };
  const parts = { body, head, hat, armL, armR, legL, legR, bag, rod, line, bob };
  const names = mereNames('fennimore');
  root.userData = {
    parts, rig, mat, geo, tris: mereTris(names), pieces: names.length,
    blend: 0, walkT: 0, swing: 0, swingV: 0, hatY: 0, hatV: 0,
    anim: mereFennimoreAnim, play(name) { if (MERE_FENNIMORE_ACTS[name]) mereStart(root, name); }
  };
  mereCommon(root, [mat]);
  mereFennimoreAnim(root, 0, false, 0);
  return root;
}
function mereFennimoreAnim(root, t, moving, dt) {
  const u = root.userData, P = u.parts, G = u.geo, Q = u.pose, still = !!(Q && Q.still), tt = mereT(root, t), T = mereFennimoreTmp;
  if (Q) moving = !!Q.moving;
  const k = Q ? (moving ? 1 : 0) : (u.blend = THREE.MathUtils.lerp(u.blend, moving ? 1 : 0, Math.min(1, (dt || 0) * 6))), id = 1 - k;
  if (Q) u.walkT = tt * 6.4; else u.walkT += (dt || 0) * 6.4 * k;          // about one step every 0.49 s
  const w = u.walkT, s = Math.sin(w), c = Math.cos(w), br = still ? 0 : Math.sin(tt * 1.7), sw = still ? 0 : 1;
  const A = mereAct(root, dt, MERE_FENNIMORE_ACTS), act = A ? A.name : null, at = A ? A.at : 0;
  // ---- channels (all 0 = the pose as sculpted). The waddle: he rocks onto each wide foot in turn, with a small bob
  let bodyY = (Math.abs(c) * .045 * k + br * .006 * id) * sw, bodyRz = (s * .09 * k + Math.sin(tt * .9) * .012 * id) * sw, bodyRx = .03 * k * sw, bodyRy = s * .04 * k * sw;
  let hx = .02 * br * id, hy = Math.sin(tt * .5) * .1 * id * sw, hz = (-s * .06 * k + Math.sin(tt * .8) * .02 * id) * sw;
  let rR = [s * .3 * k * sw, 0, (-.04 * k + .015 * br) * sw], rL = [-s * .3 * k * sw, 0, (.04 * k - .015 * br) * sw];
  let grab = 0, qHeld = G.qFwd, bobMode = 'hang', pay = 0, land = null, flyS = 0;
  if (act === 'cast') {
    // he reaches back, swings the rod off his back into his right hand, winds up overhead, casts forward; the bobber flies out and
    // lands ahead, sits a moment, then he flicks it back and stows the rod again
    const L = MERE_FENNIMORE_ACTS.cast;
    grab = mereFennimoreEnv(at, L, .5, .45);
    rR = [mereFennimoreLerp(at, [[0, 0], [.5, -2.3], [.95, -2.55], [1.22, -1.0], [2.8, -1.05], [3.05, -2.0], [3.6, 0]]), 0,
          mereFennimoreLerp(at, [[0, 0], [.5, .35], [1.22, .15], [3.0, .2], [3.6, 0]])];
    const sUp = mereFennimoreLerp(at, [[0, 0], [.95, 0], [1.22, 1], [2.8, 1], [3.05, 0]]);
    qHeld = T.q.copy(G.qUp).slerp(G.qFwd, sUp);
    bodyRx += mereFennimoreLerp(at, [[0, 0], [.9, -.08], [1.25, .12], [2.6, .05], [3.6, 0]]); bodyRy += mereFennimoreLerp(at, [[0, 0], [.9, -.15], [1.3, .1], [3.6, 0]]);
    hx += mereFennimoreLerp(at, [[0, 0], [.9, -.1], [1.3, .12], [2.6, .1], [3.6, 0]]);
    if (at > 1.15 && at < 1.9) { bobMode = 'fly'; flyS = (at - 1.15) / .75; }
    else if (at >= 1.9 && at < 2.85) bobMode = 'land';
    else if (at >= 2.85 && at < 3.25) { bobMode = 'back'; flyS = (at - 2.85) / .4; }
  } else if (act === 'reel') {
    // the rod comes forward in his right hand, the line pays out down to the water, then his left hand cranks it back in
    const L = MERE_FENNIMORE_ACTS.reel;
    grab = mereFennimoreEnv(at, L, .5, .5); qHeld = G.qReel;
    rR = [-1.0 * grab, 0, .25 * grab];
    const crank = mereFennimoreEnv(at - .8, 2.0, .25, .25) * (at > .8 && at < 2.8 ? 1 : 0);
    rL = [rL[0] * (1 - crank) + (-1.05 + .28 * Math.sin(at * 10)) * crank, 0, rL[2] * (1 - crank) + (-.45 + .12 * Math.cos(at * 10)) * crank];
    pay = mereFennimoreLerp(at, [[0, 0], [.55, 0], [.95, 1], [1.05, 1], [2.7, 0]]);
    bodyRx += .06 * grab; hx += .12 * grab;
  } else if (act === 'talk') {
    const e = mereFennimoreEnv(at, MERE_FENNIMORE_ACTS.talk, .25, .35), tn = Math.sin(at * 7.3) * .5 + Math.sin(at * 4.1 + 1) * .5;
    hx += e * (.06 * tn + .03); hy += e * .12 * Math.sin(at * 1.7); hz += e * .05 * Math.sin(at * 2.9);
    rR = [rR[0] - e * (.85 + .15 * Math.sin(at * 5.1)), 0, rR[2] + e * (.3 + .1 * Math.sin(at * 3.3))]; bodyRy += e * .06 * Math.sin(at * 1.3);
  }
  // ---- the hat and basket ride along with a little lag (damped springs driven by the waddle); frozen frames use the drive
  const drive = -bodyRz * 2 + Math.sin(tt * 1.4) * .01 * sw, hdrive = -Math.abs(c) * .05 * k;
  if (Q) { u.swing = drive * .6; u.hatY = hdrive * .5; }
  else { const d = Math.min(dt || 0, .05);
    u.swingV += ((drive - u.swing) * 30 - u.swingV * 3.5) * d; u.swing += u.swingV * d;
    u.hatV += ((hdrive - u.hatY) * 60 - u.hatV * 6) * d; u.hatY += u.hatV * d; }
  // ---- apply
  u.rig.position.y = bodyY; P.body.rotation.set(bodyRx, bodyRy, bodyRz);
  const bs = 1 + br * .012 * id; P.body.scale.set(1 + (bs - 1) * .6, bs, 1 + (bs - 1) * .6);
  P.head.rotation.set(hx, hy, hz);
  P.hat.position.y = P.hat.userData.rest.y + u.hatY * .6; P.hat.rotation.set(u.hatY * .8 + (still ? 0 : Math.sin(tt * 1.2) * .01), 0, -hz * .3 + u.swing * .12);
  P.armR.rotation.set(rR[0], rR[1], rR[2]); P.armL.rotation.set(rL[0], rL[1], rL[2]);
  P.legL.rotation.set(s * .4 * k * sw, 0, 0); P.legR.rotation.set(-s * .4 * k * sw, 0, 0);
  P.legL.position.y = P.legL.userData.rest.y + Math.max(0, s) * .06 * k * sw - bodyY; P.legR.position.y = P.legR.userData.rest.y + Math.max(0, -s) * .06 * k * sw - bodyY;
  P.bag.rotation.set(Math.cos(2 * w - .6) * .06 * k * sw, 0, u.swing * .25);
  // the rod: from its place on his back (grab 0) into the right palm (grab 1), turned to the held direction
  P.armR.updateMatrix(); T.h.copy(G.hand).applyMatrix4(P.armR.matrix);
  P.rod.position.copy(P.rod.userData.rest).lerp(T.h, grab);
  P.rod.position.y += Math.sin(Math.PI * grab) * .55; P.rod.position.z -= Math.sin(Math.PI * grab) * .2;     // lifted up over the shoulder, not through him
  P.rod.quaternion.copy(T.id).slerp(qHeld, grab);
  if (grab < .001) P.rod.rotation.set(u.swing * .03, 0, Math.cos(2 * w) * .015 * k * sw);
  // the line leaves the rod's top wrap and runs straight to the bobber; the bobber hangs below it (or flies out and back during the cast)
  P.rod.updateMatrix(); T.a.copy(G.tip).applyMatrix4(P.rod.matrix);
  const sway = still ? 0 : 1, len = G.lineLen + pay * Math.max(0, T.a.y + .48 - G.lineLen);
  const hang = T.g.set(Math.sin(tt * 1.3 + 1) * .03 * sway + u.swing * .15, -len, Math.sin(tt * .9) * .02 * sway - bodyRx * .5).add(T.a);
  if (bobMode === 'fly') {
    const e = mereFennimoreE(flyS); T.b.copy(hang).lerp(G.land, e); T.b.y += Math.sin(Math.PI * Math.min(1, flyS)) * 1.3;
  } else if (bobMode === 'land') { T.b.copy(G.land); T.b.y += Math.sin(at * 7) * .025; }
  else if (bobMode === 'back') { const e = mereFennimoreE(flyS); T.b.copy(G.land).lerp(hang, e); T.b.y += Math.sin(Math.PI * flyS) * .6; }
  else T.b.copy(hang);
  P.line.position.copy(T.a); T.d.subVectors(T.b, T.a); const L = Math.max(T.d.length(), 1e-4);
  P.line.quaternion.setFromUnitVectors(T.dn, T.d.divideScalar(L)); P.line.scale.set(1, L / G.lineLen, 1);
  P.bob.position.copy(T.b); P.bob.rotation.set(0, 0, 0);
}

const MERE_LIST = [
  { key: "belfry", label: "The sunken belfry", make: makeSunkenBelfry, get tris() { return mereTris(mereNames("belfry")); }, acts: ["ring"], budget: 6000,
    note: "Your H3 belfry in two states: makeSunkenBelfry({state:'whole'}) with its swinging bell and glowing round window, and {state:'sunk'}, the broken tower leaning in the lake." },
  { key: "willow", label: "Weeping willow", make: makeWillow, get tris() { return mereTris(mereNames("willow")); }, acts: [], budget: 900,
    note: "A 7 m weeping willow: twisted trunk, five drooping crowns of hanging fronds that sway in the wind, and bushes, pink flowers and rocks at its foot." },
  { key: "cattails", label: "Cattail reeds", make: makeCattails, get tris() { return mereTris(mereNames("cattails")); }, acts: [], budget: 100,
    note: "A 1.5 m clump of cattails: ten faceted leaves, three orange-brown heads with pale spikes, five stones at the foot; sways in the wind." },
  { key: "lilypad", label: "Lily pad with flower", make: makeLilyPad, get tris() { return mereTris(mereNames("lilypad")); }, acts: [], budget: 40,
    note: "A 1 m faceted lily pad with a notch and a pink water-lily; Pip can stand on its flat top." },
  { key: "mooring", label: "Mooring post", make: makeMooringPost, get tris() { return mereTris(mereNames("mooring")); }, acts: [], budget: 120,
    note: "A 1.5 m square mooring post with a mossy top and pebbled foot, two rope turns round its middle and the loose end trailing along the ground to a knot and a frayed tip." },
  { key: "raft", label: "Log raft with pole", make: makeLogRaft, get tris() { return mereTris(mereNames("raft")); }, acts: [], budget: 300,
    note: "Five lashed logs with cut, ringed ends, two rope-bound cross-sticks and a punting pole leaning back over the deck." },
  { key: "buoy", label: "Bell buoy", make: makeBellBuoy, get tris() { return mereTris(mereNames("buoy")); }, acts: ["ring"], budget: 250,
    note: "A red and cream striped float with a mossy foot, a brass frame and ring on top and a brass bell; it bobs on the water, and ring swings the bell hard." },
  { key: "heron", label: "Heron statue", make: makeHeronStatue, get tris() { return mereTris(mereNames("heron")); }, acts: [], budget: 400,
    note: "A carved stone heron on a two-step stone plinth, with leaves and three pink flowers at its foot." },
  { key: "frogstone", label: "Frog standing stone", make: makeFrogStone, get tris() { return mereTris(mereNames("frogstone")); }, acts: [], budget: 300,
    note: "A mossy carved stone frog with big round eyes and a carved smile, boulders at its feet, leaves and a pink hibiscus; the leaves sway a little." },
  { key: "boardwalk", label: "Boardwalk on stilts", make: makeBoardwalk, get tris() { return mereTris(mereNames("boardwalk")); }, acts: [], budget: 200,
    note: "A 4 m plank boardwalk section on six square stilts with bolted clamp blocks and mossy, stone-studded feet; sections tile end to end." },
  { key: "pondskater", label: "Pondskater, water strider (foe)", make: makePondskater, get tris() { return mereTris(mereNames("pondskater")); }, acts: ["bump", "hurt"], walk: true, budget: 1500,
    note: "A teal water strider that skates on the pond on four flat foot pads; it glides, lunges to bump Pip and flinches when hit." },
  { key: "fennimore", label: "Fennimore, frog fisherman", make: makeFennimore, get tris() { return mereTris(mereNames("fennimore")); }, acts: ["cast", "reel", "talk"], walk: true, budget: 4000,
    note: "Fennimore the frog fisherman: yellow rain hat, patched vest, creel basket, and a rod on his back that he swings off to cast and reel." }
];
