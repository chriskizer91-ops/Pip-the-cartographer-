/* ======================= SURVEY: The cartographer's kit and the four new key items
   Every model here was fitted to Christopher's reference art (the K0 cartographer's kit and the I1 key items sheet), sculpted dense (11,217,269 triangles for the group),
   painted from the art and baked onto these faceted game shapes and ONE shared atlas (nearest filtering).
   The atlas alpha is a glow mask (255 = none, 55 = full), raised by each material's uGlow.
   Built one model at a time (models/survey/<model>/), then packed together by tools/epic/pack.py.
   Needs: THREE, window.__TEX (keys survey_atlas, survey_mesh, survey_rig), tex(key). Everything faces +z, base at y = 0, 1 unit = 1 m.
   Pieces are named '<model>.<piece>'. Each make<Thing>() returns a THREE.Group with
   userData = { tris, pieces, parts, anim(root, t, moving, dt), play(name), setFlash(v), setFade(v), floor? }.
   userData.pose (set by the proof scripts) freezes a frame: { t, still, act, at, ... }.
   makeSurveyPin(): 1.6 m brass pin in a stone cairn with grass, red pennant along +x; parts base (still, grass sways) and pennant (pivot on the pin axis, flutters); no floor; one-shot plant (brass glint)
   makeSurveyTripod(): 1.7 m tall wooden tripod (three legs, two braces, brass cap, clamps, collars and feet) with a 1.1 m spyglass; parts stand (still), yoke (brass post + pivot knob, turns with the yaw) and glass (spyglass + lens, yaw and pitch about the knob's axis); userData.setAim(yaw, pitch) in radians from the drawn pose (pitch + = objective up, limits -0.6..0.6); no floor; no one-shots
   makeMapCorner(): 0.6 m torn map corner, map face toward +z, origin at its centre (a pickup: the scene adds spin and bob); pieces map (paper + wax seal) and ribbon (two tails, double sided); the seal glows faintly and pulses slowly; no floor; no one-shots
   makeRolledMap(): 0.7 m parchment roll lying on the ground along x (spiral end at -x), teal ribbon band, knot and two tails on its +z side; one still piece (map); no floor; no one-shots
   makeInkBottle(): 0.5 m tall with the quill (bottle about 0.23 m), axis at x = z = 0, base at y = 0, quill leaning toward +x; still pieces bottle and quill (double-sided); no floor; no one-shots
   makeInkBlot(): about 1 m ink puddle lying flat on the ground (top 1.2 cm up, rounded rim band out to the ground), three small droplets to its right; origin mid-footprint, base y = 0, drawn front toward +z; one still piece ink; no floor; no one-shots
   makeMapBoard(): 2.0 m wide, 1.86 m tall map board facing +z (two posts on stone feet, plank board, pinned parchment map); one still piece (board); no floor; no one-shots
   makeSpyglass(): 0.80 m brass spyglass (1.07 m extended); origin = the grip in the middle of the teal wrap (hold it in Pip's paw like the Clover Blade), tube along y with the lens at +y and the eyepiece at -y, X stitches toward +z; pieces body (still), draw1 and draw2 (slide along -y); no floor; one-shots extend, retract
   makeConchHorn(): 1.12 m pink conch horn; origin = the lip end of the brass mouthpiece (put it at Pip's mouth), horn along +z (bell and spire away from Pip), rope loop hanging below (-y); pieces horn (still) and rope (swings on a pivot between its two brass rings); no floor; one-shot blow (0.7 s swell and shake)
   makeWindLens(): 0.35 m across the gold rim (0.60 m wing tip to wing tip, 0.45 m tall with the loop); origin = the centre of the lens (pickup / key item), glass facing +z, ring loop at +y; pieces body (rim, loop, wings - still) and curls (the glass, turns slowly about z; its curls glow); no floor; no one-shots
   makeInkwellQuill(): 0.40 m long (nib point to feather tip); origin = the grip in the middle of the teal collar band (hold it in Pip's paw like the Clover Blade), quill along +y (feather up, nib point at y = -0.106), drawn face and gem toward +z; pieces body (feather, collar, nib - still) and drop (pivot at its top, swells with the pulse); nib point and drop glow, pulsing slowly; no floor; no one-shots
======================= */
let SURVEY_ATLAS = null, SURVEY_P = null, SURVEY_RIG = null;
function surveyInit() {
  if (SURVEY_P) return;
  SURVEY_ATLAS = tex('survey_atlas', 1); SURVEY_ATLAS.wrapS = SURVEY_ATLAS.wrapT = THREE.ClampToEdgeWrapping;
  SURVEY_RIG = JSON.parse(window.__TEX.survey_rig); SURVEY_P = surveyReadMesh();
}
function surveyRig(model) { surveyInit(); return SURVEY_RIG.models[model]; }
function surveyReadMesh() {
  const T = window.__TEX, s = atob(T.survey_mesh.slice(T.survey_mesh.indexOf(',') + 1)), a = new Uint8Array(s.length);
  for (let i = 0; i < s.length; i++) a[i] = s.charCodeAt(i);
  const dv = new DataView(a.buffer), n = dv.getUint32(4, true), Q = SURVEY_RIG.posq, out = {}; let o = 8;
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
const surveyTris = names => { surveyInit(); return names.reduce((s, n) => s + SURVEY_P[n].tris, 0); };
const surveyNames = model => { surveyInit(); return Object.keys(SURVEY_P).filter(n => n.startsWith(model + '.')); };
// Pip's baked look (art shading kept, uLit of the scene light, dithered fade) + hit flash + glow from the atlas alpha.
// opt.sway (metres): wind sway for pieces stored with a per-vertex sway weight (plants, cloth, ropes, like the trees);
// drive it with mat.userData.u.uTime.value = <group>T(root, t) in anim(); uSway scales it (0 = still).
function makeSurveyMat(opt = {}) {
  surveyInit();
  const m = new THREE.MeshLambertMaterial({ map: SURVEY_ATLAS, flatShading: true, side: opt.side ?? THREE.FrontSide });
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
  m.customProgramCacheKey = () => 'surveyBake' + (opt.side === THREE.DoubleSide ? '2' : '') + (opt.sway !== undefined ? 's' : '');
  return m;
}
// additive light (flames, glints, water sheets): colour = atlas texel x per-vertex brightness x uAmt
function makeSurveyFxMat(amt = 1) {
  surveyInit();
  const m = new THREE.MeshBasicMaterial({ map: SURVEY_ATLAS, vertexColors: true, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide, fog: false });
  m.userData.u = { uFade: { value: 1 }, uAmt: { value: amt } };
  m.onBeforeCompile = sh => {
    Object.assign(sh.uniforms, m.userData.u);
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', '#include <common>\nuniform float uFade, uAmt;')
      .replace('#include <opaque_fragment>', 'outgoingLight *= uAmt * uFade; diffuseColor.a = 1.;\n#include <opaque_fragment>');
  };
  m.customProgramCacheKey = () => 'surveyFx';
  return m;
}
// a mesh for one baked piece ('<model>.<piece>'); the geometry is shared, so clone it first if you will edit its vertices
function surveyMesh(name, mat) { surveyInit(); const p = SURVEY_P[name]; if (!p) throw new Error('survey: no piece ' + name); return new THREE.Mesh(p.geo, mat); }
// a pivot group at a rig point, holding one piece re-centred on that point (so rotating the group turns the piece about the pivot)
function surveyPivot(name, mat, at) {
  const g = new THREE.Group(); g.position.set(at[0], at[1], at[2]); const m = surveyMesh(name, mat); m.position.set(-at[0], -at[1], -at[2]); g.add(m); g.userData.mesh = m; return g;
}
function surveyCommon(root, mats, fx = []) {
  Object.assign(root.userData, {
    setFade: v => { for (const m of mats.concat(fx)) m.userData.u.uFade.value = v; },
    setFlash: v => { for (const m of mats) m.userData.u.uFlash.value = Math.max(0, Math.min(1, v)); } });
}
// one-shots: play(name) calls surveyStart(root, name); anim() calls surveyAct(root, dt, { name: seconds, ... }) which returns
// { name, at } (seconds since the one-shot started) or null when idle. A frozen pose { act, at } overrides it for the proof frames.
function surveyStart(root, name) { root.userData.act = name; root.userData.actT = 0; }
function surveyAct(root, dt, len) {
  const u = root.userData, Q = u.pose;
  if (Q) return Q.act ? { name: Q.act, at: Q.at ?? 0 } : null;
  if (!u.act) return null;
  u.actT = (u.actT || 0) + (dt || 0);
  if (u.actT >= (len[u.act] ?? 1)) { u.act = null; u.actT = 0; return null; }
  return { name: u.act, at: u.actT };
}
// the clock a model should use: the frozen pose time if any, else the scene time
const surveyT = (root, t) => { const Q = root.userData.pose; return Q && Q.t !== undefined ? Q.t : t; };

/* ---------------- Survey pin ---------------- */
// Survey pin (K0 cartographer's kit, top-left): a brass survey pin (faceted knob, two collars, a flange) standing in a cairn of
// grey-pink stones with two grass tufts, a red swallow-tail pennant flying from the pin along +x. About 1.6 m tall.
// Pieces: base (pin + stones + grass, still; the grass tips sway in the wind) and pennant (on a pivot at the pin's axis,
// surveyRig('surveypin').pivot; it flutters: a slow swing about the pin plus a wind ripple that grows toward the tails).
// play('plant') = a short brass glint (a glow flash on the pin's brass, from the atlas glow mask) and a quick flick of the pennant.
// Frozen frames: userData.pose = { t, still, act, at }. No floor.
const SURVEY_SURVEYPIN_ACTS = { plant: 1.1 };
function makeSurveyPin() {
  surveyInit();
  const R = surveyRig('surveypin');
  const mat = makeSurveyMat({ lit: .3, sway: .025, swayFreq: 1.2, glow: 0, tint: [.55, .4, .1] });
  const fmat = makeSurveyMat({ lit: .3, sway: .07, swayFreq: 2.2 });
  const root = new THREE.Group(), base = surveyMesh('surveypin.base', mat), pennant = surveyPivot('surveypin.pennant', fmat, R.pivot);
  root.add(base, pennant);
  const names = surveyNames('surveypin');
  root.userData = {
    parts: { base, pennant }, mat, fmat, tris: surveyTris(names), pieces: names.length, size: R.height,
    anim: surveySurveyPinAnim, play(name) { if (SURVEY_SURVEYPIN_ACTS[name]) surveyStart(root, name); }
  };
  surveyCommon(root, [mat, fmat]);
  surveySurveyPinAnim(root, 0, false, 0);
  return root;
}
function surveySurveyPinAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, still = !!(Q && Q.still), tt = surveyT(root, t), sw = still ? 0 : 1;
  const A = surveyAct(root, dt, SURVEY_SURVEYPIN_ACTS);
  // pennant: swings about the pin (it streams out along +x and waves toward / away from the front)
  let ry = (Math.sin(tt * 2.1) * .22 + Math.sin(tt * 3.7 + 1.1) * .08) * sw, glow = 0;
  if (A && A.name === 'plant') {
    const a = A.at;
    glow = 1.6 * Math.exp(-Math.pow((a - .12) / .11, 2)) + .5 * Math.exp(-Math.pow((a - .45) / .12, 2));   // a bright glint, then a softer second gleam
    ry += .35 * Math.sin(a * 11) * Math.exp(-a * 3.2);                                                   // the pennant flicks as the pin is planted
  }
  u.parts.pennant.rotation.set(0, ry, 0);
  u.mat.userData.u.uGlow.value = glow;
  u.mat.userData.u.uTime.value = tt; u.mat.userData.u.uSway.value = .025 * sw;
  u.fmat.userData.u.uTime.value = tt; u.fmat.userData.u.uSway.value = .07 * sw;
}

/* ---------------- Surveyor's tripod ---------------- */
// Surveyor's tripod (K0 cartographer's kit, top row middle): three square wooden legs with brass foot ferrules, brass collars and two
// braces to the back leg, a dark wooden hub under an octagonal brass cap with riveted brass leg clamps; on top a brass post with a
// round pivot knob carrying a brass-and-wood spyglass (eyepiece, draw tube, rings, bands, octagonal hood) with a blue faceted lens.
// Pieces: stand (still), yoke (turns about the head's vertical axis) and glass (turns with the yoke and tilts about the knob's axis,
// surveyRig('tripod').boss, through surveyRig('tripod').pivot). userData.setAim(yaw, pitch): radians from the drawn pose (yaw about
// the vertical, + = counter-clockwise seen from above; pitch + = objective up), pitch held within -0.6..0.6.
// Frozen frames: userData.pose = { t, still, aim: [yaw, pitch] }. No floor, no one-shots.
function makeSurveyTripod() {
  surveyInit();
  const R = surveyRig('tripod'), mat = makeSurveyMat({ lit: .3 });
  const root = new THREE.Group(), stand = surveyMesh('tripod.stand', mat);
  const head = new THREE.Group(), yoke = surveyMesh('tripod.yoke', mat), glass = surveyPivot('tripod.glass', mat, R.pivot);
  head.add(yoke, glass); root.add(stand, head);
  const names = surveyNames('tripod');
  const u = root.userData = {
    parts: { stand, head, yoke, glass }, mat, tris: surveyTris(names), pieces: names.length, pivot: R.pivot,
    boss: new THREE.Vector3(R.boss[0], R.boss[1], R.boss[2]).normalize(), yaw: 0, pitch: 0,
    setAim(yaw, pitch) { u.yaw = yaw; u.pitch = Math.max(-.6, Math.min(.6, pitch)); surveyTripodApply(root, u.yaw, u.pitch); },
    anim: surveyTripodAnim, play() {}
  };
  surveyCommon(root, [mat]);
  surveyTripodAnim(root, 0, false, 0);
  return root;
}
function surveyTripodApply(root, yaw, pitch) {
  const p = root.userData.parts;
  p.head.rotation.set(0, yaw, 0);                                   // the head's axis is the model's vertical through x = z = 0
  p.glass.quaternion.setFromAxisAngle(root.userData.boss, pitch);  // about the knob's axis, which turns with the head
}
function surveyTripodAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose;
  if (Q && Q.aim) surveyTripodApply(root, Q.aim[0], Math.max(-.6, Math.min(.6, Q.aim[1])));
  else surveyTripodApply(root, u.yaw, u.pitch);
}

/* ---------------- Torn map corner ---------------- */
// Torn map corner (K0 cartographer's kit, top row right): a torn, slightly curled corner of a parchment map (river, green land, a
// dashed red route) with a raised red wax seal (a compass star stamped on it) and two red ribbon tails. About 0.6 m across, the map
// face toward +z, origin at its centre (a pickup: the scene adds the spin and bob).
// Pieces: map (paper front + plain parchment back + the wax seal; the seal glows faintly from the atlas glow mask) and ribbon (the
// two tails, drawn double sided). anim = the seal's glow breathes slowly. No one-shots, no floor. Frozen frames: userData.pose = { t, still }.
function makeMapCorner() {
  surveyInit();
  const R = surveyRig('mapcorner');
  const mat = makeSurveyMat({ lit: .3, glow: .45, tint: [.5, .06, .02] });
  const rmat = makeSurveyMat({ lit: .3, side: THREE.DoubleSide });
  const root = new THREE.Group(), map = surveyMesh('mapcorner.map', mat), ribbon = surveyMesh('mapcorner.ribbon', rmat);
  root.add(map, ribbon);
  const names = surveyNames('mapcorner');
  root.userData = {
    parts: { map, ribbon }, mat, rmat, tris: surveyTris(names), pieces: names.length, size: R.size[0], seal: R.seal,
    anim: surveyMapCornerAnim, play() {}
  };
  surveyCommon(root, [mat, rmat]);
  surveyMapCornerAnim(root, 0, false, 0);
  return root;
}
function surveyMapCornerAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, still = !!(Q && Q.still), tt = surveyT(root, t);
  // the wax seal glows faintly and breathes slowly (a frozen still frame holds the middle glow)
  u.mat.userData.u.uGlow.value = still ? .45 : .45 + .25 * Math.sin(tt * 2.2);
}

/* ---------------- Rolled map ---------------- */
// Rolled map (K0 cartographer's kit, bottom row first): a 0.7 m parchment roll lying on the ground along x, its spiral end at -x,
// map patches and red border lines painted from the drawing, tied with a teal ribbon (a band, a faceted knot on its +z side and two
// swallow-tail tails that hang down the front and lie on the ground). One still piece: 'rolledmap.map'. No floor, no one-shots.
function makeRolledMap() {
  surveyInit();
  const R = surveyRig('rolledmap');
  const mat = makeSurveyMat({ lit: .3 });
  const root = new THREE.Group(), map = surveyMesh('rolledmap.map', mat);
  root.add(map);
  const names = surveyNames('rolledmap');
  root.userData = { parts: { map }, mat, tris: surveyTris(names), pieces: names.length, size: R.length, anim() {}, play() {} };
  surveyCommon(root, [mat]);
  return root;
}

/* ---------------- Ink bottle and quill ---------------- */
// Ink bottle and quill (K0 cartographer's kit, bottom row second): a faceted dark-violet glass ink bottle (8-sided) with a brass
// neck ring and a dark opening, a cream-and-brown feather quill standing in it, leaning toward +x. About 0.5 m tall with the quill,
// base at y = 0, bottle axis at x = z = 0. Pieces (both still): 'inkbottle.bottle' and 'inkbottle.quill' (one sheet, drawn on both
// sides by its own material). No floor, no one-shots.
function makeInkBottle() {
  surveyInit();
  const R = surveyRig('inkbottle');
  const mat = makeSurveyMat({ lit: .3 });
  const qmat = makeSurveyMat({ lit: .3, side: THREE.DoubleSide });
  const root = new THREE.Group(), bottle = surveyMesh('inkbottle.bottle', mat), quill = surveyMesh('inkbottle.quill', qmat);
  root.add(bottle, quill);
  const names = surveyNames('inkbottle');
  root.userData = { parts: { bottle, quill }, mat, qmat, tris: surveyTris(names), pieces: names.length, size: R.height, anim() {}, play() {} };
  surveyCommon(root, [mat, qmat]);
  return root;
}

/* ---------------- Ink blot ---------------- */
// Ink blot (K0 cartographer's kit, bottom row third): a flat, glossy dark-violet ink puddle (five rounded lobes, its drawn violet and
// white highlights painted from the art) with a rounded dark rim, and three small droplets lying to its right. About 1 m across,
// lying on the ground (the top is 1.2 cm up), the drawing's front toward +z, origin in the middle of its footprint, base at y = 0.
// One still piece: ink (top + rim band + droplets). No glow, no floor, no one-shots. Frozen frames: userData.pose = { t, still }.
function makeInkBlot() {
  surveyInit();
  const R = surveyRig('inkblot');
  const mat = makeSurveyMat({ lit: .3 });
  const root = new THREE.Group(), ink = surveyMesh('inkblot.ink', mat);
  root.add(ink);
  const names = surveyNames('inkblot');
  root.userData = {
    parts: { ink }, mat, tris: surveyTris(names), pieces: names.length, size: R.size, drops: R.drops,
    anim() {}, play() {}
  };
  surveyCommon(root, [mat]);
  return root;
}

/* ---------------- Map board ---------------- */
// Map board on two posts (K0 cartographer's kit, bottom-right): a board of five thick planks between two square posts with brass
// pyramid caps (the two top planks run on past the left post, a short cleat sits in front of the right post), two teal rope turns
// lashed round each post at the board's foot, a faceted stone foot under each post, and a parchment map pinned to the board's front
// with four brass studs (one more stud on the left post, one on the right cleat). About 2 m wide, 1.86 m tall, facing +z.
// One still piece: board. Nothing moves; userData.pose is accepted (frozen frames) but changes nothing. No floor.
// surveyRig('mapboard'): posts (x of the two post centres), postHalf, boardY / boardZ (the plank board's extent), mapZ (the map's face).
function makeMapBoard() {
  surveyInit();
  const R = surveyRig('mapboard'), mat = makeSurveyMat({ lit: .3 });
  const root = new THREE.Group(), body = surveyMesh('mapboard.board', mat);
  root.add(body);
  const names = surveyNames('mapboard');
  root.userData = {
    parts: { body }, mat, tris: surveyTris(names), pieces: names.length, size: R.width,
    anim: surveyMapBoardAnim, play() {}
  };
  surveyCommon(root, [mat]);
  return root;
}
function surveyMapBoardAnim(root, t, moving, dt) { root.userData.mat.userData.u.uTime.value = surveyT(root, t); }

/* ---------------- Surveyor's spyglass ---------------- */
// Surveyor's spyglass (I1 key items, row 1: three-quarter, side and end views): a 0.80 m brass spyglass held by Pip - a twelve-sided
// brass objective rim with a blue faceted lens, a tapered brass barrel, two brass bands round a teal wrap with two X stitches (on its
// +z side), a tapered brass draw tube and an eyepiece cap whose end carries a gold eight-point star on teal.
// Frame (like the Clover Blade): origin = the grip (centre of the tube in the middle of the teal wrap, where the paw closes), tube along
// y, objective (lens) toward +y (y = +0.410), eyepiece toward -y (y = -0.391 closed), the X stitches face +z. Hold it like the blade:
//   const glass = makeSpyglass(); pip.userData.J.handL.add(glass);   (rotate the group to aim the objective; the hand closes at 0,0,0)
// Pieces: body (still), draw1 (inner draw tube, hidden inside the body when closed) and draw2 (tapered draw tube + eyepiece + star).
// play('extend') pulls the eyepiece out (draw2 first, then draw1) to 1.07 m long; play('retract') pushes it back. No floor.
// Frozen frames: userData.pose = { t, still, act: 'extend' | 'retract', at } or { ext: 0..1 } (0 = closed, 1 = fully out).
const surveySpyglassActs = { extend: .7, retract: .55 };
function makeSpyglass() {
  surveyInit();
  const R = surveyRig('spyglass'), mat = makeSurveyMat({ lit: .3 });
  const root = new THREE.Group(), body = surveyMesh('spyglass.body', mat);
  const draw1 = surveyMesh('spyglass.draw1', mat), draw2 = surveyMesh('spyglass.draw2', mat);
  root.add(body, draw1, draw2);
  const names = surveyNames('spyglass');
  const u = root.userData = {
    parts: { body, draw1, draw2 }, mat, tris: surveyTris(names), pieces: names.length, length: R.length, ext: 0, open: 0,
    anim: surveySpyglassAnim,
    play(name) {
      if (name === 'extend' && u.open < 1) { u.from = u.ext; u.open = 1; surveyStart(root, name); }
      else if (name === 'retract' && u.open > 0) { u.from = u.ext; u.open = 0; surveyStart(root, name); }
    }
  };
  surveyCommon(root, [mat]);
  surveySpyglassAnim(root, 0, false, 0);
  return root;
}
const surveySpyglassEase = x => { x = Math.max(0, Math.min(1, x)); return x * x * (3 - 2 * x); };
function surveySpyglassAnim(root, t, moving, dt) {
  const u = root.userData, R = surveyRig('spyglass'), Q = u.pose, A = surveyAct(root, dt, surveySpyglassActs);
  let e = u.open;
  if (Q && Q.ext !== undefined) e = Q.ext;
  else if (A) {
    const s = A.at / surveySpyglassActs[A.name], from = Q ? (A.name === 'extend' ? 0 : 1) : (u.from ?? (A.name === 'extend' ? 0 : 1));
    const to = A.name === 'extend' ? 1 : 0, k = surveySpyglassEase(s);
    e = from + (to - from) * k;
  }
  u.ext = e;
  // the eyepiece tube comes out of the inner tube first (first half), then pulls the inner tube out of the body (second half)
  const a = surveySpyglassEase(e * 2), b = surveySpyglassEase(e * 2 - 1);
  u.parts.draw1.position.y = -R.ext1 * b;
  u.parts.draw2.position.y = -R.ext1 * b - R.ext2 * a;
}

/* ---------------- Conch horn ---------------- */
// Conch horn (I1 key items, row 2: three-quarter, side and end views; the lower-right picture shows Pip blowing it): a 1.12 m pink
// conch shell with red-and-cream stripes, two spiked shoulders, a stepped spire on top and an open, wavy bell; a brass mouthpiece
// (lip ring, tube, collar) at the narrow end and a teal rope loop hanging from two brass rings underneath.
// Frame: origin = the lip end of the brass mouthpiece (where Pip's mouth goes), horn along +z (bell and spire away from Pip when he
// faces +z), y up, the rope loop hangs at -y. Held to the mouth:
//   const horn = makeConchHorn(); pip.userData.J.head.add(horn); horn.position.set(0, mouthY, mouthZ);   (bell pointing ahead)
// Pieces: horn (still) and rope (on a pivot between its two rings; it swings gently, and hard when blown). No floor.
// play('blow'): 0.7 s - the horn swells out from the mouthpiece (bell end biggest), shakes, the rope swings; the scene adds the sound.
// Frozen frames: userData.pose = { t, still, act: 'blow', at }.
const surveyConchhornActs = { blow: .7 };
function makeConchHorn() {
  surveyInit();
  const R = surveyRig('conchhorn'), mat = makeSurveyMat({ lit: .3 });
  const root = new THREE.Group(), body = new THREE.Group(), horn = surveyMesh('conchhorn.horn', mat);
  const rope = surveyPivot('conchhorn.rope', mat, R.ropePivot);
  body.add(horn, rope); root.add(body);
  const names = surveyNames('conchhorn');
  const u = root.userData = {
    parts: { body, horn, rope }, mat, tris: surveyTris(names), pieces: names.length, length: R.length,
    ropeAxis: new THREE.Vector3(...R.ropeAxis), anim: surveyConchhornAnim,
    play(name) { if (name === 'blow') surveyStart(root, name); }
  };
  surveyCommon(root, [mat]);
  surveyConchhornAnim(root, 0, false, 0);
  return root;
}
function surveyConchhornAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, A = surveyAct(root, dt, surveyConchhornActs), b = u.parts.body;
  const tt = surveyT(root, t), still = Q && Q.still;
  let swell = 0, shake = 0, s = 0;
  if (A && A.name === 'blow') {
    s = Math.min(1, A.at / surveyConchhornActs.blow);
    swell = Math.sin(Math.PI * Math.min(1, s / .55)) * (s < .55 ? 1 : 0) + (s >= .55 ? Math.sin(Math.PI * (s - .55) / .45) * .25 : 0);   // big swell, small rebound
    shake = Math.sin(Math.PI * s) * (1 - s * .4);
  }
  // swell grows the horn out from the mouthpiece (z most: the bell pushes forward); shake = quick wobble about the mouthpiece
  const k = .14 * swell;
  b.scale.set(1 + k * .8, 1 + k * .8, 1 + k);
  const w = shake * .07, f = A ? A.at * 46 : 0;
  b.rotation.set(w * Math.sin(f), w * .8 * Math.sin(f * 1.3 + 1.1), w * .6 * Math.sin(f * .9 + 2));
  // rope: gentle idle swing about the line through its two rings, flung out by the blow
  const ang = (still ? 0 : .12 * Math.sin(tt * 1.7)) + (A ? .55 * Math.sin(Math.PI * s) * Math.sin(A.at * 18) : 0);
  u.parts.rope.quaternion.setFromAxisAngle(u.ropeAxis, ang);
}

/* ---------------- Wind Lens ---------------- */
// Wind Lens (I1 key items, row 3: front, edge and front three-quarter views): a key item / pickup - a round 16-sided gold rim around blue
// glass painted with pale wind curls, an octagonal gold ring loop on top and three crystal-cut cream-and-teal feathers on each side,
// swept a little back.
// Frame: origin = the centre of the lens (pickup: origin at its centre), the glass faces +z, the loop at +y, the wings along x.
// Pieces: body (rim, loop, wings - still) and curls (the glass disc, front and back): it turns slowly about z (rig.spin rad/s) so the
// wind curls drift round, and the curls glow (atlas alpha + uGlow on its own material, breathing gently). No one-shots, no floor.
// Frozen frames: userData.pose = { t, still } (the disc's turn follows t).
function makeWindLens() {
  surveyInit();
  const R = surveyRig('windlens'), mat = makeSurveyMat({ lit: .3 });
  const gmat = makeSurveyMat({ lit: .3, glow: .55, tint: [.2, .42, .42] });
  const root = new THREE.Group(), body = surveyMesh('windlens.body', mat), curls = surveyMesh('windlens.curls', gmat);
  root.add(body, curls);
  const names = surveyNames('windlens');
  root.userData = {
    parts: { body, curls }, mat, glowMat: gmat, tris: surveyTris(names), pieces: names.length, across: R.across,
    anim: surveyWindLensAnim, play() {}
  };
  surveyCommon(root, [mat, gmat]);
  surveyWindLensAnim(root, 0, false, 0);
  return root;
}
function surveyWindLensAnim(root, t, moving, dt) {
  const u = root.userData, R = surveyRig('windlens'), T = surveyT(root, t);
  u.parts.curls.rotation.z = -T * R.spin;                                   // the curls drift round, clockwise seen from the front
  u.glowMat.userData.u.uGlow.value = .5 + .12 * Math.sin(T * 2.1);           // the glow breathes a little
}

/* ---------------- Inkwell Quill ---------------- */
// Inkwell Quill (I1 key items, row 4: front, edge and back views): a cream-and-white crystal-cut feather (one faceted solid, curving
// to +x at the top), a gold-teal-gold collar with a small teal gem on its front, a gold pen nib whose point glows, and a small drop of
// golden light hanging just under the nib.
// Frame (like the Clover Blade): origin = the grip (centre of the teal band on the collar, where Pip's paw closes), quill along +y
// (feather tip y = +0.294), nib point toward -y (y = -0.106), the drop below it, the feather's drawn face (and the gem) toward +z.
//   const quill = makeInkwellQuill(); pip.userData.J.handL.add(quill);   (the paw closes at 0,0,0)
// Pieces: body (feather, collar, nib - still) and drop (on a pivot at its top: it swells a little with the pulse; hide it with
// root.userData.parts.drop.visible = false if it should not show). The nib's point and the drop glow (atlas alpha + uGlow), pulsing
// slowly (rig.pulse rad/s, about one breath every 3 s). No one-shots, no floor.
// Frozen frames: userData.pose = { t, still } (the pulse follows t).
function makeInkwellQuill() {
  surveyInit();
  const R = surveyRig('quill'), mat = makeSurveyMat({ lit: .3, glow: .45, tint: [.45, .3, .03] });
  const root = new THREE.Group(), body = surveyMesh('quill.body', mat), drop = surveyPivot('quill.drop', mat, R.drop);
  root.add(body, drop);
  const names = surveyNames('quill');
  root.userData = {
    parts: { body, drop }, mat, tris: surveyTris(names), pieces: names.length, length: R.length,
    anim: surveyQuillAnim, play() {}
  };
  surveyCommon(root, [mat]);
  surveyQuillAnim(root, 0, false, 0);
  return root;
}
function surveyQuillAnim(root, t, moving, dt) {
  const u = root.userData, R = surveyRig('quill'), T = surveyT(root, t), p = .5 + .5 * Math.sin(T * R.pulse);
  u.mat.userData.u.uGlow.value = .05 + .75 * p;                     // the nib's point and the drop breathe slowly
  u.parts.drop.scale.setScalar(.9 + .18 * p);                       // the drop swells a little with the glow (hangs from its top)
}

const SURVEY_LIST = [
  { key: "surveypin", label: "Survey pin", make: makeSurveyPin, get tris() { return surveyTris(surveyNames("surveypin")); }, acts: ["plant"], budget: 300,
    note: "A brass survey pin in a little cairn of stones; the red pennant flutters, and plant makes the brass glint." },
  { key: "tripod", label: "Surveyor's tripod", make: makeSurveyTripod, get tris() { return surveyTris(surveyNames("tripod")); }, acts: [], budget: 400,
    note: "Wooden tripod with brass fittings; the brass-and-wood spyglass with its blue lens turns and tilts on the head (setAim)." },
  { key: "mapcorner", label: "Torn map corner", make: makeMapCorner, get tris() { return surveyTris(surveyNames("mapcorner")); }, acts: [], budget: 60,
    note: "A torn, slightly curled corner of a parchment map (river, land and a dashed route) with a red wax seal that glows faintly; a pickup." },
  { key: "rolledmap", label: "Rolled map", make: makeRolledMap, get tris() { return surveyTris(surveyNames("rolledmap")); }, acts: [], budget: 100,
    note: "A rolled parchment map with its spiral end, tied with a teal ribbon, knot and two swallow-tail tails." },
  { key: "inkbottle", label: "Ink bottle and quill", make: makeInkBottle, get tris() { return surveyTris(surveyNames("inkbottle")); }, acts: [], budget: 150,
    note: "A faceted dark-violet glass ink bottle with a brass neck ring and a cream feather quill standing in it." },
  { key: "inkblot", label: "Ink blot", make: makeInkBlot, get tris() { return surveyTris(surveyNames("inkblot")); }, acts: [], budget: 60,
    note: "A flat, glossy dark-violet ink puddle with a rounded rim and three loose droplets, lying on the ground." },
  { key: "mapboard", label: "Map board", make: makeMapBoard, get tris() { return surveyTris(surveyNames("mapboard")); }, acts: [], budget: 250,
    note: "A plank board on two brass-capped posts lashed with teal rope, standing on stone feet, with a parchment map pinned to it." },
  { key: "spyglass", label: "Surveyor's spyglass", make: makeSpyglass, get tris() { return surveyTris(surveyNames("spyglass")); }, acts: ["extend", "retract"], budget: 500,
    note: "Pip's brass spyglass with a blue lens, teal stitched wrap and a star on the eyepiece; the draw tubes slide out and back." },
  { key: "conchhorn", label: "Conch horn", make: makeConchHorn, get tris() { return surveyTris(surveyNames("conchhorn")); }, acts: ["blow"], budget: 500,
    note: "Pip's pink striped conch horn with a brass mouthpiece and a teal rope loop; blowing it makes the shell swell and shake." },
  { key: "windlens", label: "Wind Lens", make: makeWindLens, get tris() { return surveyTris(surveyNames("windlens")); }, acts: [], budget: 500,
    note: "A round gold-rimmed lens with a ring loop on top and crystal-feathered wings; the wind curls in the glass glow and drift slowly round." },
  { key: "quill", label: "Inkwell Quill", make: makeInkwellQuill, get tris() { return surveyTris(surveyNames("quill")); }, acts: [], budget: 400,
    note: "A cream crystal-cut feather quill with a gold-and-teal collar; the gold nib's point and the little drop under it glow with a slow pulse." }
];
