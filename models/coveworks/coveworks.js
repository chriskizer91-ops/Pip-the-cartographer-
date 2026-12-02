/* ======================= COVEWORKS: Conch Cove works: the watermill and the cove structures
   Every model here was fitted to Christopher's reference art (the H1 watermill sheet and the K2 cove structures kit), sculpted dense (17,243,973 triangles for the group),
   painted from the art and baked onto these faceted game shapes and ONE shared atlas (nearest filtering).
   The atlas alpha is a glow mask (255 = none, 55 = full), raised by each material's uGlow.
   Built one model at a time (models/coveworks/<model>/), then packed together by tools/epic/pack.py.
   Needs: THREE, window.__TEX (keys coveworks_atlas, coveworks_mesh, coveworks_rig), tex(key). Everything faces +z, base at y = 0, 1 unit = 1 m.
   Pieces are named '<model>.<piece>'. Each make<Thing>() returns a THREE.Group with
   userData = { tris, pieces, parts, anim(root, t, moving, dt), play(name), setFlash(v), setFade(v), floor? }.
   userData.pose (set by the proof scripts) freezes a frame: { t, still, act, at, ... }.
   makeWatermill(): 11.7 x 12.6 m footprint, 8.3 m to the ridge (rooster 10.2 m); pieces body, wheel (userData.wheelSpeed, 0.6 rad/s), door (hinge), vane, water (separate sheets, setWater); floor = ridge balcony {y 8.20, w, d, x, z}; one-shots open, close
   makeConchPost(): 3.0 m tall bent timber post on five stones, the arm reaching 1.6 m along +x; parts post (still, grass sways) and conch (chain + shell on a pivot under the arm rope); no floor; one-shot blow
   makeArchBridge(): 8.2 m long (z) x 4.2 m wide, deck crown 2.48 m, arch 5.8 m wide x 2.0 m high; pieces body, grass (sways); floor = { profile [[z, y] x 11] along the span, w 1.99 (clear width), x }; no one-shots
   makeJetty(): 6.0 m long (z) wooden jetty, deck 2.59 m wide, top 1.72 m up; four rope-lashed posts on stones; one still piece (jetty); floor { y 1.72, w 2.59, d 5.67 } on the origin; no one-shots
   makeSluiceGate(): 3.0 m wide sluice (two stepped stone piers, lintel beam, iron posts); parts body (still, grass sways), gate (slides up 0.78 m in its posts: userData.setGate(0..1), 1 = fully up) and wheel (crank wheel on a pivot at the hub, 3 turns over the travel); no floor; one-shots open / close (about 2 s)
   makeFlume(opt): 4.0 m long (z, ends flush at -2 / +2 so sections tile) x 1.25 m wide, 1.65 m tall; pieces flume, water (setWater), spill (setSpill, +z end; opt.spill false hides it); channel { y 1.34, w 0.48, x -0.06 }; no one-shots
   makeBucketLift(): 5.8 m tall timber lift (post on a stone footing at +x, beam reaching 4.4 m along -x, pulley axle 4.63 m up), 2 x 2 m slatted cage under the pulley; parts base (still, grass sways), post (stretches), head (beam/brace/strap), pulley (pivot at the axle, turns with the lift), rope (stretches), cage (with ring + slings); userData.setLift(h) raises the cage h m off the ground (0 .. maxLift(), 0.40 m at the drawn top), userData.setTop(y) puts the pulley axle at y m (>= 4.24; the post and rope stretch, the travel grows with it); floor = the cage floor { y 0.35, w 2.0, d 2.0, x -2.09, z -0.11, part: cage }; no one-shots
   makeBlockStack(): 2.16 m wide (x), 1.82 m deep (z), 1.63 m tall; three still pieces a (left ground block), b (right ground block), c (top block), each about 1 m across (a 0.86 m tall, b 0.92, c 0.64), each its stone and grass cap; tuft tips sway; userData.blocks gives each block centre/yaw/width/top; no one-shots
   makeStepBlock(): 0.89 m wide (x), 1.00 m deep (z), 0.44 m tall faceted sandstone block; one still piece (block); floor { y 0.44, w 0.79, d 0.89 } on the origin; no one-shots
   makeGiantClam(): 2.5 m wide, 1.3 m tall shut; parts body (bottom shell, still), lid (top shell on a hinge pivot at the back: userData.setOpen(0..1), 1 = 55 deg up) and pearl (own piece, faint glow); no floor; one-shots open / close
======================= */
let COVEWORKS_ATLAS = null, COVEWORKS_P = null, COVEWORKS_RIG = null;
function coveworksInit() {
  if (COVEWORKS_P) return;
  COVEWORKS_ATLAS = tex('coveworks_atlas', 1); COVEWORKS_ATLAS.wrapS = COVEWORKS_ATLAS.wrapT = THREE.ClampToEdgeWrapping;
  COVEWORKS_RIG = JSON.parse(window.__TEX.coveworks_rig); COVEWORKS_P = coveworksReadMesh();
}
function coveworksRig(model) { coveworksInit(); return COVEWORKS_RIG.models[model]; }
function coveworksReadMesh() {
  const T = window.__TEX, s = atob(T.coveworks_mesh.slice(T.coveworks_mesh.indexOf(',') + 1)), a = new Uint8Array(s.length);
  for (let i = 0; i < s.length; i++) a[i] = s.charCodeAt(i);
  const dv = new DataView(a.buffer), n = dv.getUint32(4, true), Q = COVEWORKS_RIG.posq, out = {}; let o = 8;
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
const coveworksTris = names => { coveworksInit(); return names.reduce((s, n) => s + COVEWORKS_P[n].tris, 0); };
const coveworksNames = model => { coveworksInit(); return Object.keys(COVEWORKS_P).filter(n => n.startsWith(model + '.')); };
// Pip's baked look (art shading kept, uLit of the scene light, dithered fade) + hit flash + glow from the atlas alpha.
// opt.sway (metres): wind sway for pieces stored with a per-vertex sway weight (plants, cloth, ropes, like the trees);
// drive it with mat.userData.u.uTime.value = <group>T(root, t) in anim(); uSway scales it (0 = still).
function makeCoveworksMat(opt = {}) {
  coveworksInit();
  const m = new THREE.MeshLambertMaterial({ map: COVEWORKS_ATLAS, flatShading: true, side: opt.side ?? THREE.FrontSide });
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
  m.customProgramCacheKey = () => 'coveworksBake' + (opt.side === THREE.DoubleSide ? '2' : '') + (opt.sway !== undefined ? 's' : '');
  return m;
}
// additive light (flames, glints, water sheets): colour = atlas texel x per-vertex brightness x uAmt
function makeCoveworksFxMat(amt = 1) {
  coveworksInit();
  const m = new THREE.MeshBasicMaterial({ map: COVEWORKS_ATLAS, vertexColors: true, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide, fog: false });
  m.userData.u = { uFade: { value: 1 }, uAmt: { value: amt } };
  m.onBeforeCompile = sh => {
    Object.assign(sh.uniforms, m.userData.u);
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', '#include <common>\nuniform float uFade, uAmt;')
      .replace('#include <opaque_fragment>', 'outgoingLight *= uAmt * uFade; diffuseColor.a = 1.;\n#include <opaque_fragment>');
  };
  m.customProgramCacheKey = () => 'coveworksFx';
  return m;
}
// a mesh for one baked piece ('<model>.<piece>'); the geometry is shared, so clone it first if you will edit its vertices
function coveworksMesh(name, mat) { coveworksInit(); const p = COVEWORKS_P[name]; if (!p) throw new Error('coveworks: no piece ' + name); return new THREE.Mesh(p.geo, mat); }
// a pivot group at a rig point, holding one piece re-centred on that point (so rotating the group turns the piece about the pivot)
function coveworksPivot(name, mat, at) {
  const g = new THREE.Group(); g.position.set(at[0], at[1], at[2]); const m = coveworksMesh(name, mat); m.position.set(-at[0], -at[1], -at[2]); g.add(m); g.userData.mesh = m; return g;
}
function coveworksCommon(root, mats, fx = []) {
  Object.assign(root.userData, {
    setFade: v => { for (const m of mats.concat(fx)) m.userData.u.uFade.value = v; },
    setFlash: v => { for (const m of mats) m.userData.u.uFlash.value = Math.max(0, Math.min(1, v)); } });
}
// one-shots: play(name) calls coveworksStart(root, name); anim() calls coveworksAct(root, dt, { name: seconds, ... }) which returns
// { name, at } (seconds since the one-shot started) or null when idle. A frozen pose { act, at } overrides it for the proof frames.
function coveworksStart(root, name) { root.userData.act = name; root.userData.actT = 0; }
function coveworksAct(root, dt, len) {
  const u = root.userData, Q = u.pose;
  if (Q) return Q.act ? { name: Q.act, at: Q.at ?? 0 } : null;
  if (!u.act) return null;
  u.actT = (u.actT || 0) + (dt || 0);
  if (u.actT >= (len[u.act] ?? 1)) { u.act = null; u.actT = 0; return null; }
  return { name: u.act, at: u.actT };
}
// the clock a model should use: the frozen pose time if any, else the scene time
const coveworksT = (root, t) => { const Q = root.userData.pose; return Q && Q.t !== undefined ? Q.t : t; };

/* ---------------- Watermill ---------------- */
// Watermill (H1 sheet). makeWatermill() -> THREE.Group; base y = 0, faces +z (the porch and front door), the waterwheel on the +x side,
// centred on its footprint, 1 unit = 1 m (8.3 m to the ridge, 10.2 m to the rooster's comb).
// Pieces: body (house, roofs, chimney, porch, deck, railings, windows, ivy, balcony, flume frame), wheel (turns on its axle along x:
// userData.wheelSpeed rad/s, default 0.6, the front of the wheel goes down under the falling water), door (hinged on its right edge,
// play('open') / play('close'), it stays open or shut), vane (the rooster and arrow, wanders slowly about its spindle), water (
// sheets: the fall from the flume, the fall under the wheel, the foam; userData.setWater(false) hides it). The lit windows and the porch
// lantern glow (atlas alpha). userData.floor = the balcony on the ridge Pip can stand on: { y, w, d, x, z } (x, z = its centre).
// userData.pose (proof frames): { t, still, act, at, wheel (angle), door (0 shut .. 1 open), vane (angle), water (bool) }.
const coveworksWatermillActs = { open: .9, close: .9 };
const coveworksWatermillEase = s => { s = Math.min(1, Math.max(0, s)); return s * s * (3 - 2 * s); };
function makeWatermill() {
  coveworksInit();
  const R = coveworksRig('watermill'), root = new THREE.Group();
  const mat = makeCoveworksMat({ glow: .6, tint: [.45, .25, .02] }), vmat = makeCoveworksMat({ side: THREE.DoubleSide });
  // the water sheets keep the drawn blue and white foam: the baked material, both faces, a little glow (an additive light washed them out
  // to white on the sand-coloured ground); the level shows or hides them with userData.setWater(on)
  const wmat = makeCoveworksMat({ side: THREE.DoubleSide, glow: .35, tint: [.05, .12, .2], lit: .2 });
  root.add(coveworksMesh('watermill.body', mat));
  const wheel = coveworksPivot('watermill.wheel', mat, R.wheel); root.add(wheel);
  const door = coveworksPivot('watermill.door', mat, R.door); root.add(door);
  const vane = coveworksPivot('watermill.vane', vmat, R.vane); root.add(vane);
  const water = coveworksMesh('watermill.water', wmat); root.add(water);
  const names = coveworksNames('watermill');
  root.userData = {
    tris: coveworksTris(names), pieces: names.length, parts: { wheel, door, vane }, water, mat,
    wheelSpeed: .6, wheelAng: 0, door: 0, doorFrom: 0, doorTo: 0,
    floor: { y: R.floor.y, w: R.floor.w, d: R.floor.d, x: R.floor.x, z: R.floor.z },
    anim: coveworksWatermillAnim,
    play(name) {
      const u = root.userData; if (!coveworksWatermillActs[name]) return;
      u.doorFrom = u.door; u.doorTo = name === 'open' ? 1 : 0; coveworksStart(root, name);
    },
    setWater(on) { water.visible = !!on; }
  };
  coveworksCommon(root, [mat, vmat, wmat]);
  coveworksWatermillAnim(root, 0, false, 0);
  return root;
}
function coveworksWatermillAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, tt = coveworksT(root, t), still = !!(Q && Q.still), P = u.parts;
  // wheel: turns steadily (a frozen frame can set its angle)
  if (Q && Q.wheel !== undefined) u.wheelAng = Q.wheel; else if (Q) u.wheelAng = still ? 0 : tt * u.wheelSpeed; else u.wheelAng += (dt || 0) * u.wheelSpeed;
  P.wheel.rotation.x = u.wheelAng;
  // door: one-shots ease it open (outward, onto the porch) or shut; it keeps its last state
  const A = coveworksAct(root, dt, coveworksWatermillActs);
  if (A) {
    const s = coveworksWatermillEase(A.at / coveworksWatermillActs[A.name]);
    const from = Q ? (A.name === 'open' ? 0 : 1) : u.doorFrom, to = A.name === 'open' ? 1 : 0;
    u.door = from + (to - from) * s;
  } else if (Q && Q.door !== undefined) u.door = Q.door;
  else if (!Q) u.door = u.doorTo;
  P.door.rotation.y = u.door * 1.45;
  // the rooster wanders slowly with the wind
  P.vane.rotation.y = Q && Q.vane !== undefined ? Q.vane : (still ? 0 : .9 * Math.sin(tt * .11) + .3 * Math.sin(tt * .37 + 1.3));
  if (Q && Q.water !== undefined) u.water.visible = !!Q.water;
  // lamp-light flicker of the lit windows and lantern
  u.mat.userData.u.uGlow.value = still ? .6 : .56 + .05 * Math.sin(tt * 1.7) + .03 * Math.sin(tt * 5.3 + 2);
}

/* ---------------- Conch post ---------------- */
// Conch post (K2 cove structures kit, top-left): a bent timber post on a footing of five stones with two grass tufts, three rope turns
// round its foot and two round the arm, and a pink spiny conch hanging from the arm on three chain links.
// Pieces: post (still; the grass tips sway in the wind), conch (the chain + shell, on a pivot at the chain's top under the arm rope,
// coveworksRig('conchpost').pivot). Moves: the conch swings gently on its chain (a slow pendulum, mostly front-to-back, a little
// along the arm, a slight turn); play('blow') kicks it away (as if Pip just blew it) and lets the swing die away.
// Frozen frames: userData.pose = { t, still, act, at }. No floor.
const COVEWORKS_CONCHPOST_ACTS = { blow: 3.6 };
function makeConchPost() {
  coveworksInit();
  const R = coveworksRig('conchpost'), mat = makeCoveworksMat({ lit: .3, sway: .03, swayFreq: 1.3 }), cmat = makeCoveworksMat({ lit: .3 });
  const root = new THREE.Group(), post = coveworksMesh('conchpost.post', mat), conch = coveworksPivot('conchpost.conch', cmat, R.pivot);
  root.add(post, conch);
  const names = coveworksNames('conchpost');
  root.userData = {
    parts: { post, conch }, mat, cmat, tris: coveworksTris(names), pieces: names.length, hang: R.pivot,
    anim: coveworksConchPostAnim, play(name) { if (COVEWORKS_CONCHPOST_ACTS[name]) coveworksStart(root, name); }
  };
  coveworksCommon(root, [mat, cmat]);
  coveworksConchPostAnim(root, 0, false, 0);
  return root;
}
function coveworksConchPostAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, still = !!(Q && Q.still), tt = coveworksT(root, t), sw = still ? 0 : 1;
  const A = coveworksAct(root, dt, COVEWORKS_CONCHPOST_ACTS), W = 3.0;            // pendulum about 1 m long: one swing every ~2 s
  // idle: a gentle swing, its size drifting slowly like a breeze
  const gust = .75 + .25 * Math.sin(tt * .37);
  let rx = Math.sin(tt * W) * .05 * gust * sw, rz = Math.sin(tt * W * .93 + 1.3) * .02 * sw, ry = Math.sin(tt * .8) * .06 * sw;
  if (A && A.name === 'blow') {
    // a jolt away from the front (toward -z), then a swing that dies away, with a little spin and a short shiver along the arm
    const a = A.at, e = Math.exp(-a * 1.05), k = Math.min(1, a / .06);
    rx += .45 * k * e * Math.cos(a * W - .25);                                  // + = the shell swings back (-z), away from the front
    rz += .05 * Math.sin(a * 9) * Math.exp(-a * 3);
    ry += .35 * Math.sin(a * 4.2) * Math.exp(-a * 1.4);
  }
  u.parts.conch.rotation.set(rx, ry, rz);
  u.mat.userData.u.uTime.value = tt; u.mat.userData.u.uSway.value = .03 * sw;
}

/* ---------------- Stone arch footbridge ---------------- */
// Stone arch footbridge (K2 sheet, top row middle). makeArchBridge() -> THREE.Group; base y = 0, 1 unit = 1 m, centred on its
// footprint. The span runs along z (8 m end to end): the stepped stone landing is the +z end, the deck curves up to the crown (2.5 m)
// over a 5.8 m wide stone arch and down to the right end (-z) with its stone pillar and grassy ledge; the drawn arch face is +x.
// Pieces: body (arch ring of whole voussoir stones, spandrels, landing, end blocks, timber posts and rails), grass (tufts that sway
// in the wind). userData.floor = the walking surface along the span: { profile: [[z, y], ...] (landing top, then the deck curve),
// w (clear width between the railing posts), x (deck centre) }. No one-shots. userData.pose: { t, still } freezes the grass.
function makeArchBridge() {
  coveworksInit();
  const R = coveworksRig('archbridge'), root = new THREE.Group();
  const mat = makeCoveworksMat({}), gmat = makeCoveworksMat({ sway: .05, swayFreq: .8 });
  root.add(coveworksMesh('archbridge.body', mat));
  root.add(coveworksMesh('archbridge.grass', gmat));
  const names = coveworksNames('archbridge');
  root.userData = {
    tris: coveworksTris(names), pieces: names.length, parts: {}, gmat,
    floor: { profile: R.floor.profile.map(p => p.slice()), w: R.floor.w, x: R.floor.x },
    anim: coveworksArchBridgeAnim,
    play(name) { }
  };
  coveworksCommon(root, [mat, gmat]);
  coveworksArchBridgeAnim(root, 0, false, 0);
  return root;
}
function coveworksArchBridgeAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, still = !!(Q && Q.still);
  u.gmat.userData.u.uTime.value = coveworksT(root, t);
  u.gmat.userData.u.uSway.value = still ? 0 : .05;
}

/* ---------------- Wooden jetty ---------------- */
// Wooden jetty (K2 cove structures kit, top-right): six thick planks laid across a 6 m deck (the fifth plank narrow, as drawn), four
// square posts lashed with two rope turns just under the deck, each post standing on a blue-grey footing stone.
// One still piece: jetty. The plank top is a flat floor Pip can walk on: userData.floor = { y, w, d } (centred on the origin,
// d along z = the jetty's length). The posts poke up through the corners (coveworksRig('jetty').posts / postTops / postHalf).
// Nothing moves; userData.pose is accepted (frozen frames) but changes nothing.
function makeJetty() {
  coveworksInit();
  const R = coveworksRig('jetty'), mat = makeCoveworksMat({ lit: .3 });
  const root = new THREE.Group(), body = coveworksMesh('jetty.jetty', mat);
  root.add(body);
  const names = coveworksNames('jetty');
  root.userData = {
    parts: { body }, mat, tris: coveworksTris(names), pieces: names.length,
    floor: { y: R.floor.y, w: R.floor.w, d: R.floor.d }, posts: R.posts, postTops: R.postTops, postHalf: R.postHalf,
    anim: coveworksJettyAnim, play() {}
  };
  coveworksCommon(root, [mat]);
  return root;
}
function coveworksJettyAnim(root, t, moving, dt) { root.userData.mat.userData.u.uTime.value = coveworksT(root, t); }

/* ---------------- Sluice gate ---------------- */
// Sluice gate with crank (K2 cove structures kit, middle row left): a gate of four thick planks with two bolted iron bands, sliding in
// two iron posts between two stepped stone piers; a timber lintel beam with iron straps and two timber blocks on top, the dark nut block
// under the beam with the gate's lifting stem, grass on the pier stones, and an iron crank wheel with a wooden grip on the right pier.
// Pieces: body (still; the grass tips sway in the wind), gate (slides straight up in its posts, behind the beam; its stem rises up
// through the nut and the hole in the beam's top) and wheel (on a pivot at the hub, coveworksRig('sluice').hub, turning about
// coveworksRig('sluice').axle). userData.setGate(0..1) sets the gate (0 = shut, 1 = fully up, rig.rise metres); the wheel turns
// rig.turns times over the full travel. play('open') / play('close') wind it up / down over 2 s (eased) and leave it there.
// Frozen frames: userData.pose = { t, still, act, at, gate }. No floor.
const COVEWORKS_SLUICE_ACTS = { open: 2.0, close: 2.0 };
function makeSluiceGate() {
  coveworksInit();
  const R = coveworksRig('sluice'), mat = makeCoveworksMat({ lit: .3, sway: .025, swayFreq: 1.2 }), gmat = makeCoveworksMat({ lit: .3 });
  const root = new THREE.Group(), body = coveworksMesh('sluice.body', mat), gate = coveworksMesh('sluice.gate', gmat);
  const wheel = coveworksPivot('sluice.wheel', gmat, R.hub);
  root.add(body, gate, wheel);
  const names = coveworksNames('sluice');
  const u = root.userData = {
    parts: { body, gate, wheel }, mat, gmat, tris: coveworksTris(names), pieces: names.length, gate: 0, rise: R.rise, hub: R.hub,
    axle: new THREE.Vector3(R.axle[0], R.axle[1], R.axle[2]).normalize(), turns: R.turns,
    setGate(v) { u.gate = Math.max(0, Math.min(1, v)); u.target = null; u.act = null; coveworksSluiceApply(root, u.gate); },
    anim: coveworksSluiceAnim,
    play(name) { if (!COVEWORKS_SLUICE_ACTS[name]) return; u.from = u.gate; u.target = name === 'open' ? 1 : 0; coveworksStart(root, name); }
  };
  coveworksCommon(root, [mat, gmat]);
  coveworksSluiceAnim(root, 0, false, 0);
  return root;
}
function coveworksSluiceApply(root, g) {
  const u = root.userData;
  u.parts.gate.position.y = u.rise * g;
  u.parts.wheel.quaternion.setFromAxisAngle(u.axle, -g * u.turns * Math.PI * 2);   // winding up turns the grip over the top, toward the gate
}
function coveworksSluiceAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, tt = coveworksT(root, t), sw = Q && Q.still ? 0 : 1;
  const A = coveworksAct(root, dt, COVEWORKS_SLUICE_ACTS);
  let g = u.gate;
  if (A) {
    const to = A.name === 'open' ? 1 : 0, from = Q ? (Q.gate ?? 1 - to) : (u.from ?? 1 - to);
    const k = Math.min(1, A.at / COVEWORKS_SLUICE_ACTS[A.name]), e = k * k * (3 - 2 * k);
    g = from + (to - from) * e;
  } else if (Q && Q.gate !== undefined) g = Q.gate;
  else if (u.target !== null && u.target !== undefined) { g = u.target; u.target = null; }     // a one-shot just ended: settle on its end
  if (!Q) u.gate = g;
  coveworksSluiceApply(root, g);
  u.mat.userData.u.uTime.value = tt; u.mat.userData.u.uSway.value = .025 * sw;
}

/* ---------------- Water flume section ---------------- */
// Water flume section (K2 cove structures kit, middle row, middle): a 4 m timber trough (two thick side walls on a floor board, open on
// top) wrapped by four iron U-straps, standing on three splayed trestles (two legs and an X of braces each) on stone footings.
// makeFlume(opt) -> THREE.Group; base y = 0, the trough runs along z from -2 to +2 m (ends flush, so sections tile end to end with
// their origins 4 m apart along z; the drawn spill is at the +z end), centred on x = 0.
// Pieces: flume (still), water (the drawn water surface; userData.setWater(false) hides it when the level runs its own water),
// spill (the drawn fall off the +z end and its foam; userData.setSpill(false) hides it - show it only on the last section of a run;
// opt.spill === false starts it hidden). userData.channel = { y (inside floor height), w (inside width), x (its centre), top, water }.
// opt.sections = n (default 1) builds n sections in a row toward -z (section k's origin at z = -4k), the spill only on the first (+z end).
// Nothing moves; userData.pose (frozen frames) may carry { water, spill } (booleans).
function makeFlume(opt = {}) {
  coveworksInit();
  const R = coveworksRig('flume'), mat = makeCoveworksMat({ lit: .3 }), wmat = makeCoveworksMat({ side: THREE.DoubleSide, lit: .2 });
  const root = new THREE.Group(), body = coveworksMesh('flume.flume', mat), water = coveworksMesh('flume.water', wmat), spill = coveworksMesh('flume.spill', wmat);
  root.add(body, water, spill);
  spill.visible = opt.spill !== false;
  const more = [];
  for (let k = 1; k < (opt.sections || 1); k++) {
    const b = coveworksMesh('flume.flume', mat), w = coveworksMesh('flume.water', wmat); b.position.z = w.position.z = -R.len * k; root.add(b, w); more.push(w);
  }
  const names = coveworksNames('flume');
  root.userData = {
    parts: { body, water, spill }, mat, wmat, tris: coveworksTris(names) + (coveworksTris(['flume.flume']) + coveworksTris(['flume.water'])) * more.length, pieces: names.length, more,
    channel: Object.assign({}, R.channel), len: R.len, ends: [-R.len / 2, R.len / 2], trestles: R.trestles,
    anim: coveworksFlumeAnim, play() {},
    setWater(on) { water.visible = !!on; more.forEach(w => { w.visible = !!on; }); }, setSpill(on) { spill.visible = !!on; }
  };
  coveworksCommon(root, [mat, wmat]);
  return root;
}
function coveworksFlumeAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose;
  if (Q && Q.water !== undefined) u.setWater(Q.water);
  if (Q && Q.spill !== undefined) u.parts.spill.visible = !!Q.spill;
  u.mat.userData.u.uTime.value = coveworksT(root, t);
}

/* ---------------- Bucket lift cage ---------------- */
// Bucket lift cage (K2 cove structures kit, middle row right): a square timber post on a two-block stone footing with grass, a beam
// reaching out along -x with a brace and an iron cap, an iron strap holding a big wooden pulley (two flanges round a groove), the
// braided rope down from the groove to an iron ring, and four sling ropes from the ring to the corners of a slatted timber cage
// (bottom tray, four corner posts, top rails, a slat in each side, iron corner plates, bolts).
// Pieces: base (still; the grass tips sway), post (its lower length stretches with setTop), head (beam, brace, cap, strap: moves
// up / down with setTop), pulley (on a pivot at its axle, coveworksRig('bucketlift').axle; turns as the cage moves), rope (stretched
// between the ring and the groove), cage (with ring and slings; rides up and down with setLift).
// userData.setLift(h): raises the cage h metres off the ground (0 = resting on the ground; clamped to 0 .. userData.maxLift(), which
// keeps the ring under the groove). userData.setTop(y): puts the pulley's axle at height y (metres above the base; the drawn height
// is rig.axle[1], at least rig.minTop) - the post stretches, the head and pulley move with it, the rope stretches, and the lift's
// travel grows by the same amount. The cage floor is a floor: userData.floor = { y, w, d, x, z, part: 'cage' } (x, z = its centre;
// it rides on parts.cage). No one-shots. Frozen frames: userData.pose = { t, still, lift, top }.
function makeBucketLift() {
  coveworksInit();
  const R = coveworksRig('bucketlift'), mat = makeCoveworksMat({ lit: .3, sway: .03, swayFreq: 1.2 }), cmat = makeCoveworksMat({ lit: .3 });
  const root = new THREE.Group(), base = coveworksMesh('bucketlift.base', mat);
  const post = coveworksMesh('bucketlift.post', cmat); post.geometry = post.geometry.clone();
  const rope = coveworksMesh('bucketlift.rope', cmat); rope.geometry = rope.geometry.clone();
  const head = new THREE.Group(); head.add(coveworksMesh('bucketlift.head', cmat));
  const pulley = coveworksPivot('bucketlift.pulley', cmat, R.axle); head.add(pulley);
  const cage = new THREE.Group(); cage.add(coveworksMesh('bucketlift.cage', cmat));
  root.add(base, post, head, rope, cage);
  const names = coveworksNames('bucketlift');
  const u = root.userData = {
    parts: { base, post, head, pulley, rope, cage }, mat, cmat, tris: coveworksTris(names), pieces: names.length,
    lift: 0, top: R.axle[1], axle: R.axle, groove: R.groove,
    postY: Float32Array.from(post.geometry.attributes.position.array), ropeY: Float32Array.from(rope.geometry.attributes.position.array),
    floor: { y: R.floor.y, w: R.floor.w, d: R.floor.d, x: R.floor.x, z: R.floor.z, part: 'cage' },
    maxLift() { return Math.max(0, R.maxLift + (u.top - R.axle[1])); },
    setLift(h) { u.lift = Math.max(0, Math.min(u.maxLift(), h)); coveworksBucketLiftApply(root, u.lift, u.top); },
    setTop(y) { u.top = Math.max(R.minTop, y); u.lift = Math.min(u.lift, u.maxLift()); coveworksBucketLiftApply(root, u.lift, u.top); },
    anim: coveworksBucketLiftAnim, play() {}
  };
  coveworksCommon(root, [mat, cmat]);
  coveworksBucketLiftAnim(root, 0, false, 0);
  return root;
}
function coveworksBucketLiftApply(root, lift, top) {
  const u = root.userData, R = coveworksRig('bucketlift'), dy = top - R.axle[1];
  u.parts.head.position.y = dy;
  u.parts.cage.position.y = lift;
  u.parts.pulley.rotation.z = -lift / u.groove;                 // the rope's free side rises with the cage: the sheave rolls with it
  // post: the part above postCut (where the brace meets it) moves with the head; below it, the post stretches from its foot
  const pp = u.parts.post.geometry.attributes.position, P0 = u.postY, y0 = R.postFoot, yc = R.postCut;
  for (let i = 0; i < pp.count; i++) {
    const y = P0[i * 3 + 1]; pp.array[i * 3 + 1] = y >= yc - 1e-3 ? y + dy : y + dy * Math.max(0, (y - y0) / (yc - y0));
  }
  pp.needsUpdate = true; u.parts.post.geometry.computeBoundingSphere();
  // rope: its bottom ring rides with the cage, everything from the groove up (the bend over the sheave) with the head
  const rp = u.parts.rope.geometry.attributes.position, Q0 = u.ropeY, mid = (R.ropeBot + R.ropeTop) / 2;
  for (let i = 0; i < rp.count; i++) { const y = Q0[i * 3 + 1]; rp.array[i * 3 + 1] = y < mid ? y + lift : y + dy; }
  rp.needsUpdate = true; u.parts.rope.geometry.computeBoundingSphere();
}
function coveworksBucketLiftAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, tt = coveworksT(root, t), sw = Q && Q.still ? 0 : 1;
  if (Q && (Q.lift !== undefined || Q.top !== undefined)) {
    const top = Q.top ?? u.top, lim = Math.max(0, coveworksRig('bucketlift').maxLift + (top - u.axle[1]));
    coveworksBucketLiftApply(root, Math.max(0, Math.min(lim, Q.lift ?? u.lift)), top);
  } else coveworksBucketLiftApply(root, u.lift, u.top);
  u.mat.userData.u.uTime.value = tt; u.mat.userData.u.uSway.value = .03 * sw;
}

/* ---------------- Sandstone block stack (3, grass caps) ---------------- */
// Sandstone block stack (K2 cove structures kit, bottom row, first): three faceted sandstone blocks about 1 m across, each with a grass
// cap (flat top, a skirt, a ring of hanging faceted tufts and a few upward tufts on the rim). Two blocks stand on the ground (a left,
// b right) and the third (c) rests on both. Each block is its own still piece (root.userData.parts.a / .b / .c) so a level can reuse
// or rearrange them; userData.blocks gives each one's centre, yaw, width and top height. The tuft tips sway in the wind.
// userData.pose is accepted (frozen frames: t sets the wind clock; still = no sway).
function makeBlockStack() {
  coveworksInit();
  const R = coveworksRig('blockstack'), mat = makeCoveworksMat({ lit: .3, sway: .025, swayFreq: 1.2 });
  const root = new THREE.Group(), parts = {};
  for (const k of ['a', 'b', 'c']) { parts[k] = coveworksMesh('blockstack.' + k, mat); root.add(parts[k]); }
  const names = coveworksNames('blockstack');
  root.userData = {
    parts, mat, tris: coveworksTris(names), pieces: names.length, size: R.size, blocks: R.blocks,
    anim: coveworksBlockStackAnim, play() {}
  };
  coveworksCommon(root, [mat]);
  return root;
}
function coveworksBlockStackAnim(root, t, moving, dt) {
  const u = root.userData, p = u.pose, m = u.mat.userData.u;
  m.uTime.value = coveworksT(root, p && p.t !== undefined ? p.t : t); m.uSway.value = p && p.still ? 0 : .025;
}

/* ---------------- Sandstone stepping block ---------------- */
// Sandstone stepping block (K2 cove structures kit, bottom row, second): a squat faceted sandstone block about 1 m across and 0.44 m
// tall. Its four sides lean out from the bottom edge to a mid ridge and back in to the top edge, every vertical corner is cut, and
// each side breaks into the drawn triangle facets. One still piece: block. The top is flat: a floor Pip can stand on,
// userData.floor = { y, w, d } centred on the origin. Snapclaw (the hiding crab) is painted to look like this block when tucked in.
// Nothing moves; userData.pose is accepted (frozen frames) but changes nothing.
function makeStepBlock() {
  coveworksInit();
  const R = coveworksRig('stepblock'), mat = makeCoveworksMat({ lit: .3 });
  const root = new THREE.Group(), body = coveworksMesh('stepblock.block', mat);
  root.add(body);
  const names = coveworksNames('stepblock');
  root.userData = {
    parts: { body }, mat, tris: coveworksTris(names), pieces: names.length,
    floor: { y: R.floor.y, w: R.floor.w, d: R.floor.d }, size: R.size,
    anim: coveworksStepBlockAnim, play() {}
  };
  coveworksCommon(root, [mat]);
  return root;
}
function coveworksStepBlockAnim(root, t, moving, dt) { root.userData.mat.userData.u.uTime.value = coveworksT(root, t); }

/* ---------------- Giant clam ---------------- */
// Giant clam (K2 cove structures kit, bottom row, third and fourth drawings: shut, and open with its pearl): two thick pink shells with
// radiating ribs (real facets: a ridge at every rim corner, a groove between) and a scalloped cream rim band (18 corners: 9 crests,
// 9 valleys, the back valley at the hinge); a big faintly glowing pearl rests in the bottom shell's bowl.
// Pieces: body (the bottom shell, still), lid (the top shell, on a pivot at the hinge at the back, coveworksRig('clam').hinge; stored in
// its shut pose, a slight gap at the front as drawn) and pearl (its own piece, glowing a little brighter as the lid opens).
// userData.setOpen(0..1) sets the lid (0 = shut, 1 = open as drawn, rig.open radians up from level); play('open') swings it up over
// 1.4 s with a small settle, play('close') drops it shut over 0.8 s with a little bump; both leave it there.
// Frozen frames: userData.pose = { t, still, act, at, open }. No floor.
const COVEWORKS_CLAM_ACTS = { open: 1.4, close: 0.8 };
function makeGiantClam() {
  coveworksInit();
  const R = coveworksRig('clam'), mat = makeCoveworksMat({ lit: .3 }), pmat = makeCoveworksMat({ lit: .3, glow: .3, tint: [.3, .28, .36] });
  const root = new THREE.Group(), body = coveworksMesh('clam.body', mat), lid = coveworksPivot('clam.lid', mat, R.hinge), pearl = coveworksMesh('clam.pearl', pmat);
  root.add(body, lid, pearl);
  const names = coveworksNames('clam');
  const u = root.userData = {
    parts: { body, lid, pearl }, mat, pmat, tris: coveworksTris(names), pieces: names.length, open: 0, hinge: R.hinge, closedAng: R.closed, openAng: R.open,
    setOpen(v) { u.open = Math.max(0, Math.min(1, v)); u.target = null; u.act = null; coveworksClamApply(root, u.open, 0); },
    anim: coveworksClamAnim,
    play(name) { if (!COVEWORKS_CLAM_ACTS[name]) return; u.from = u.open; u.target = name === 'open' ? 1 : 0; coveworksStart(root, name); }
  };
  coveworksCommon(root, [mat, pmat]);
  coveworksClamAnim(root, 0, false, 0);
  return root;
}
function coveworksClamApply(root, k, tt) {
  const u = root.userData, ang = u.closedAng + (u.openAng - u.closedAng) * k;
  u.parts.lid.rotation.x = -(ang - u.closedAng);                                   // + angle lifts the front about the hinge at the back
  u.pmat.userData.u.uGlow.value = .25 + .35 * Math.max(0, Math.min(1, k)) + .06 * Math.sin(tt * 1.7);   // a faint, slow shimmer
}
function coveworksClamAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, tt = coveworksT(root, t), sw = Q && Q.still ? 0 : 1;
  const A = coveworksAct(root, dt, COVEWORKS_CLAM_ACTS);
  let k = u.open;
  if (A) {
    const L = COVEWORKS_CLAM_ACTS[A.name], x = Math.min(1, A.at / L);
    if (A.name === 'open') {                                // swing up, overshoot a touch, settle
      const from = Q ? (Q.open ?? 0) : (u.from ?? 0), e = 1 - Math.pow(1 - Math.min(1, x / .75), 3);
      const settle = x > .75 ? .04 * Math.sin((x - .75) / .25 * Math.PI) : 0;
      k = from + (1 - from) * e + settle;
    } else {                                                // drop shut (falls faster at the end), then a small bump as the shells meet
      const from = Q ? (Q.open ?? 1) : (u.from ?? 1), e = Math.min(1, x / .7), f = e * e;
      const bump = x > .7 ? .035 * Math.sin((x - .7) / .3 * Math.PI) : 0;
      k = from * (1 - f) + bump;
    }
  } else if (Q && Q.open !== undefined) k = Q.open;
  else if (u.target !== null && u.target !== undefined) { k = u.target; u.target = null; }   // a one-shot just ended: settle on its end
  if (!Q) u.open = Math.max(0, Math.min(1, k));
  coveworksClamApply(root, k, tt * sw);
}

const COVEWORKS_LIST = [
  { key: "watermill", label: "Watermill", make: makeWatermill, get tris() { return coveworksTris(coveworksNames("watermill")); }, acts: ["open", "close"], budget: 8000,
    note: "The mill from your H1 sheet: the wheel turns under its falling water, the windows and porch lantern glow, the front door opens, and Pip can stand on the little balcony on the ridge." },
  { key: "conchpost", label: "Conch post", make: makeConchPost, get tris() { return coveworksTris(coveworksNames("conchpost")); }, acts: ["blow"], budget: 300,
    note: "Bent timber post on a stone footing; the pink conch swings on its chain, and blow kicks it into a bigger swing." },
  { key: "archbridge", label: "Stone arch footbridge", make: makeArchBridge, get tris() { return coveworksTris(coveworksNames("archbridge")); }, acts: [], budget: 1500,
    note: "The stone footbridge from your K2 kit sheet: Pip can walk over its curved deck between the timber railings; the grass tufts sway." },
  { key: "jetty", label: "Wooden jetty", make: makeJetty, get tris() { return coveworksTris(coveworksNames("jetty")); }, acts: [], budget: 300,
    note: "Six thick planks on four rope-lashed posts standing on blue-grey stones; Pip can walk on the flat plank deck." },
  { key: "sluice", label: "Sluice gate", make: makeSluiceGate, get tris() { return coveworksTris(coveworksNames("sluice")); }, acts: ["open", "close"], budget: 600,
    note: "Plank gate with iron bands between two stone piers; open winds the crank wheel and slides the gate up, close lowers it." },
  { key: "flume", label: "Water flume section", make: makeFlume, get tris() { return coveworksTris(coveworksNames("flume")); }, acts: [], budget: 400,
    note: "A 4 m timber trough on three trestles with iron straps; sections tile end to end, the water and the spill off the end are separate pieces." },
  { key: "bucketlift", label: "Bucket lift cage", make: makeBucketLift, get tris() { return coveworksTris(coveworksNames("bucketlift")); }, acts: [], budget: 500,
    note: "Timber gallows post on a stone footing with a big pulley; a slatted cage hangs from the rope (setLift raises it, setTop sets the pulley height for the level)." },
  { key: "blockstack", label: "Sandstone block stack (3, grass caps)", make: makeBlockStack, get tris() { return coveworksTris(coveworksNames("blockstack")); }, acts: [], budget: 300,
    note: "Three grass-capped sandstone blocks, two on the ground and one resting on top; each block is its own piece and the grass tufts sway." },
  { key: "stepblock", label: "Sandstone stepping block", make: makeStepBlock, get tris() { return coveworksTris(coveworksNames("stepblock")); }, acts: [], budget: 100,
    note: "A squat faceted sandstone block about 1 m across; Pip can stand on its flat top. Snapclaw hides among these." },
  { key: "clam", label: "Giant clam", make: makeGiantClam, get tris() { return coveworksTris(coveworksNames("clam")); }, acts: ["open", "close"], budget: 600,
    note: "Ribbed pink giant clam with a scalloped cream rim; open swings the lid up on its back hinge to show the faintly glowing pearl, close drops it shut." }
];
