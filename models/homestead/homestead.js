/* ======================= HOMESTEAD: Pip's homestead: the map cottage, farm props, the drawbridge and Aunt Vellum
   Every model here was fitted to Christopher's reference art (the H2 cottage sheet, the K3 farm kit and the C4 Aunt Vellum sheet), sculpted dense (14,269,062 triangles for the group),
   painted from the art and baked onto these faceted game shapes and ONE shared atlas (nearest filtering).
   The atlas alpha is a glow mask (255 = none, 55 = full), raised by each material's uGlow.
   Built one model at a time (models/homestead/<model>/), then packed together by tools/epic/pack.py.
   Needs: THREE, window.__TEX (keys homestead_atlas, homestead_mesh, homestead_rig), tex(key). Everything faces +z, base at y = 0, 1 unit = 1 m.
   Pieces are named '<model>.<piece>'. Each make<Thing>() returns a THREE.Group with
   userData = { tris, pieces, parts, anim(root, t, moving, dt), play(name), setFlash(v), setFade(v), floor? }.
   userData.pose (set by the proof scripts) freezes a frame: { t, still, act, at, ... }.
   makeMapCottage(): round house 7 m across (wall radius 3.5, centred on the origin), 11.6 x 9.2 m with the rack and laundry post, 7.4 m to the chimney top; pieces body, door (hinge, opens outward), glass (additive window pane), plants (double-sided, sway); one-shots open, close; no floor
   makeScarecrow(): 2.5 m scarecrow on a post, facing +z, pointing arm along +x; parts body (still, straw sways) and arm (pivot at the left shoulder; userData.setPoint(yaw) / pointAt(x, z) aim it); no floor; no one-shots
   makeStoneWell(): 2.0 m tall stone well (ring 1.36 m across, centred on the origin, windlass along x); parts body (still; leaves and the rope end sway), roller (drum + axle on a pivot on the axle), rope (scales from its top), bucket (moves down); userData.shaft = { r 0.36, y 0.62 } (hollow, dark down to -1.09); setBucket(0..1) lowers the bucket (1 = 0.95 m down); one-shot crank (lowers then raises it, about 3.6 s); no floor
   makeLaundryLine(): 4.1 m long, 2.8 m tall, line along x, facing +z; parts frame (still, grass sways) and shirt / red / white (each on a pivot at its pegs, swing + flutter); userData.setWind(0..2); no floor; no one-shots
   makeTurnipPatch(): 2.0 x 2.0 m bed, 0.83 m to the leaf tips, centred, facing +z; parts bed (still) and leaves (sway); userData.setWind(0..2), userData.turnips (feet); no floor; no one-shots
   makeHaystack(): 2.0 m tall, 2.8 m across the stack (3.0 m with the loose straw), centred on the origin; one still piece (stack); no floor; no one-shots
   makeWheelbarrow(): 1.5 m long, 0.52 m wide, 0.49 m tall, wheel at +z; pieces body (still) and wheel (pivot at the hub, turns about x: userData.setRoll(angle), userData.radius = 0.201 m); no floor; no one-shots
   makeDrawbridge(): 9.2 m wide, 3.7 m tall towers, 7.4 m deep with the deck down (deck 3.6 x 5.6 m); parts base (towers, banners, plants: still, sway), deck (hinge pivot: userData.setDeck(0..1), 0 = up 28 deg as drawn, 1 = down) and chain (28 instanced links); floor = the deck top when fully down; one-shots lower / raise (2.5 s)
   makeAuntVellum(): barn owl NPC, 3.0 m to the head top; parts body, head (+ glasses), shawl, wingL (holds the scroll), wingR, legL, legR, bag, scroll; no floor; walk = waddle; one-shots talk, nod, give
======================= */
let HOMESTEAD_ATLAS = null, HOMESTEAD_P = null, HOMESTEAD_RIG = null;
function homesteadInit() {
  if (HOMESTEAD_P) return;
  HOMESTEAD_ATLAS = tex('homestead_atlas', 1); HOMESTEAD_ATLAS.wrapS = HOMESTEAD_ATLAS.wrapT = THREE.ClampToEdgeWrapping;
  HOMESTEAD_RIG = JSON.parse(window.__TEX.homestead_rig); HOMESTEAD_P = homesteadReadMesh();
}
function homesteadRig(model) { homesteadInit(); return HOMESTEAD_RIG.models[model]; }
function homesteadReadMesh() {
  const T = window.__TEX, s = atob(T.homestead_mesh.slice(T.homestead_mesh.indexOf(',') + 1)), a = new Uint8Array(s.length);
  for (let i = 0; i < s.length; i++) a[i] = s.charCodeAt(i);
  const dv = new DataView(a.buffer), n = dv.getUint32(4, true), Q = HOMESTEAD_RIG.posq, out = {}; let o = 8;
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
const homesteadTris = names => { homesteadInit(); return names.reduce((s, n) => s + HOMESTEAD_P[n].tris, 0); };
const homesteadNames = model => { homesteadInit(); return Object.keys(HOMESTEAD_P).filter(n => n.startsWith(model + '.')); };
// Pip's baked look (art shading kept, uLit of the scene light, dithered fade) + hit flash + glow from the atlas alpha.
// opt.sway (metres): wind sway for pieces stored with a per-vertex sway weight (plants, cloth, ropes, like the trees);
// drive it with mat.userData.u.uTime.value = <group>T(root, t) in anim(); uSway scales it (0 = still).
function makeHomesteadMat(opt = {}) {
  homesteadInit();
  const m = new THREE.MeshLambertMaterial({ map: HOMESTEAD_ATLAS, flatShading: true, side: opt.side ?? THREE.FrontSide });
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
  m.customProgramCacheKey = () => 'homesteadBake' + (opt.side === THREE.DoubleSide ? '2' : '') + (opt.sway !== undefined ? 's' : '');
  return m;
}
// additive light (flames, glints, water sheets): colour = atlas texel x per-vertex brightness x uAmt
function makeHomesteadFxMat(amt = 1) {
  homesteadInit();
  const m = new THREE.MeshBasicMaterial({ map: HOMESTEAD_ATLAS, vertexColors: true, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide, fog: false });
  m.userData.u = { uFade: { value: 1 }, uAmt: { value: amt } };
  m.onBeforeCompile = sh => {
    Object.assign(sh.uniforms, m.userData.u);
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', '#include <common>\nuniform float uFade, uAmt;')
      .replace('#include <opaque_fragment>', 'outgoingLight *= uAmt * uFade; diffuseColor.a = 1.;\n#include <opaque_fragment>');
  };
  m.customProgramCacheKey = () => 'homesteadFx';
  return m;
}
// a mesh for one baked piece ('<model>.<piece>'); the geometry is shared, so clone it first if you will edit its vertices
function homesteadMesh(name, mat) { homesteadInit(); const p = HOMESTEAD_P[name]; if (!p) throw new Error('homestead: no piece ' + name); return new THREE.Mesh(p.geo, mat); }
// a pivot group at a rig point, holding one piece re-centred on that point (so rotating the group turns the piece about the pivot)
function homesteadPivot(name, mat, at) {
  const g = new THREE.Group(); g.position.set(at[0], at[1], at[2]); const m = homesteadMesh(name, mat); m.position.set(-at[0], -at[1], -at[2]); g.add(m); g.userData.mesh = m; return g;
}
function homesteadCommon(root, mats, fx = []) {
  Object.assign(root.userData, {
    setFade: v => { for (const m of mats.concat(fx)) m.userData.u.uFade.value = v; },
    setFlash: v => { for (const m of mats) m.userData.u.uFlash.value = Math.max(0, Math.min(1, v)); } });
}
// one-shots: play(name) calls homesteadStart(root, name); anim() calls homesteadAct(root, dt, { name: seconds, ... }) which returns
// { name, at } (seconds since the one-shot started) or null when idle. A frozen pose { act, at } overrides it for the proof frames.
function homesteadStart(root, name) { root.userData.act = name; root.userData.actT = 0; }
function homesteadAct(root, dt, len) {
  const u = root.userData, Q = u.pose;
  if (Q) return Q.act ? { name: Q.act, at: Q.at ?? 0 } : null;
  if (!u.act) return null;
  u.actT = (u.actT || 0) + (dt || 0);
  if (u.actT >= (len[u.act] ?? 1)) { u.act = null; u.actT = 0; return null; }
  return { name: u.act, at: u.actT };
}
// the clock a model should use: the frozen pose time if any, else the scene time
const homesteadT = (root, t) => { const Q = root.userData.pose; return Q && Q.t !== undefined ? Q.t : t; };

/* ---------------- Pip's map cottage ---------------- */
// Pip's map cottage (H2 sheet). makeMapCottage() -> THREE.Group; base y = 0, faces +z (the round teal door and the big map window),
// the round stone house centred on the origin (wall radius 3.5 m), 1 unit = 1 m; the scroll rack stands front-left, the laundry post
// on the +x side, the leaning chimney at the back right.
// Pieces: body (walls, thatch, chimney, arches, the room with the map table behind the window, lanterns, rack, post, rope, rocks),
// door (hinged on its left edge, opens outward: play('open') / play('close'), it stays open or shut), glass (the big window's pane:
// a faint warm additive glow, the map table shows through it), plants (ferns, hibiscus, ivy and
// the teal cloth: double-sided, they sway in the wind). The thatch tufts and the rope sway lightly too. The lantern glass and the lamp
// inside glow fully, the room seen through the big window glows warm (atlas alpha), with a gentle lamp flicker.
// userData.pose (proof frames): { t, still, act, at, door (0 shut .. 1 open) }.
const homesteadCottageActs = { open: .9, close: .9 };
const homesteadCottageEase = s => { s = Math.min(1, Math.max(0, s)); return s * s * (3 - 2 * s); };
function makeMapCottage() {
  homesteadInit();
  const R = homesteadRig('cottage'), root = new THREE.Group();
  const mat = makeHomesteadMat({ glow: .6, tint: [.45, .25, .02], sway: .08 });
  const dmat = makeHomesteadMat({ glow: .6, tint: [.45, .25, .02] });
  const pmat = makeHomesteadMat({ side: THREE.DoubleSide, sway: .1 });
  root.add(homesteadMesh('cottage.body', mat));
  root.add(homesteadMesh('cottage.plants', pmat));
  const gmat = makeHomesteadFxMat(1); const glass = homesteadMesh('cottage.glass', gmat); glass.renderOrder = 2; root.add(glass);
  const door = homesteadPivot('cottage.door', dmat, R.door); root.add(door);
  const names = homesteadNames('cottage');
  root.userData = {
    tris: homesteadTris(names), pieces: names.length, parts: { door }, mat, dmat, pmat, gmat,
    door: 0, doorFrom: 0, doorTo: 0,
    anim: homesteadCottageAnim,
    play(name) {
      const u = root.userData; if (!homesteadCottageActs[name]) return;
      u.doorFrom = u.door; u.doorTo = name === 'open' ? 1 : 0; homesteadStart(root, name);
    }
  };
  homesteadCommon(root, [mat, dmat, pmat], [gmat]);
  homesteadCottageAnim(root, 0, false, 0);
  return root;
}
function homesteadCottageAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, tt = homesteadT(root, t), still = !!(Q && Q.still), R = homesteadRig('cottage');
  // wind: ferns, flowers, ivy, cloth (plants) and the thatch tufts and rope (body) sway; a frozen still frame stops them
  const wt = still ? 0 : tt; u.mat.userData.u.uTime.value = wt; u.pmat.userData.u.uTime.value = wt;
  u.mat.userData.u.uSway.value = still ? 0 : .08; u.pmat.userData.u.uSway.value = still ? 0 : .1;
  // door: one-shots ease it open (outward) or shut; it keeps its last state
  const A = homesteadAct(root, dt, homesteadCottageActs);
  if (A) {
    const s = homesteadCottageEase(A.at / homesteadCottageActs[A.name]);
    const from = Q ? (A.name === 'open' ? 0 : 1) : u.doorFrom, to = A.name === 'open' ? 1 : 0;
    u.door = from + (to - from) * s;
  } else if (Q && Q.door !== undefined) u.door = Q.door;
  else if (!Q) u.door = u.doorTo;
  u.parts.door.rotation.y = u.door * R.doorOpen;
  // lamp-light flicker of the lanterns and the lit room
  const g = still ? .6 : .56 + .05 * Math.sin(tt * 1.7) + .03 * Math.sin(tt * 5.3 + 2);
  u.mat.userData.u.uGlow.value = g; u.dmat.userData.u.uGlow.value = g; u.gmat.userData.u.uAmt.value = g / .6;
}

/* ---------------- Scarecrow ---------------- */
// Scarecrow (K3 farm kit, top row first): a wooden post with a rope at the waist and a straw skirt, a tattered cream shirt with teal
// hems, a burlap ball head with a stitched smile, a red neckerchief, a tilted straw hat with a teal band and a little feather, a straw
// tuft for its right hand and a leather glove pointing out along +x on its left arm. About 2.5 m tall, facing +z.
// Pieces: body (still; the straw skirt, the straw hand and the hat fringe sway in the wind) and arm (sleeve + cuff + glove, on a pivot
// at the left shoulder, homesteadRig('scarecrow').pivot).
// userData.setPoint(yaw): turns the pointing arm about the shoulder (radians about +y; 0 = as drawn, out along +x; negative swings the
// finger toward the front (+z), positive toward the back; kept within -1.4 .. 1.2). userData.pointAt(x, z): the same, aimed at a point
// in the scarecrow's own frame. The arm eases to its new aim (about half a second). No one-shots, no floor.
// Frozen frames: userData.pose = { t, still, point } (point = yaw, optional).
function makeScarecrow() {
  homesteadInit();
  const R = homesteadRig('scarecrow');
  const mat = makeHomesteadMat({ lit: .3, sway: .05, swayFreq: 1.3 }), amat = makeHomesteadMat({ lit: .3 });
  const root = new THREE.Group(), body = homesteadMesh('scarecrow.body', mat), arm = homesteadPivot('scarecrow.arm', amat, R.pivot);
  root.add(body, arm);
  const names = homesteadNames('scarecrow');
  const clamp = a => Math.max(-1.4, Math.min(1.2, a));
  root.userData = {
    parts: { body, arm }, mat, amat, tris: homesteadTris(names), pieces: names.length, size: R.height,
    aim: 0, aimNow: 0,
    setPoint(yaw) { root.userData.aim = clamp(+yaw || 0); },
    pointAt(x, z) { root.userData.aim = clamp(Math.atan2(-(z - R.pivot[2]), x - R.pivot[0])); },
    anim: homesteadScarecrowAnim, play() {}
  };
  homesteadCommon(root, [mat, amat]);
  homesteadScarecrowAnim(root, 0, false, 0);
  return root;
}
function homesteadScarecrowAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, still = !!(Q && Q.still), tt = homesteadT(root, t), sw = still ? 0 : 1;
  if (Q && Q.point !== undefined) u.aimNow = Q.point;
  else if (Q) u.aimNow = u.aim;
  else u.aimNow += (u.aim - u.aimNow) * Math.min(1, (dt || 0) * 6);
  // the arm: its aim, plus a slow creak in the wind (a little droop and swing about the shoulder)
  u.parts.arm.rotation.set(Math.sin(tt * .8) * .03 * sw, u.aimNow + Math.sin(tt * .55 + 1) * .03 * sw, Math.sin(tt * 1.1) * .025 * sw);
  u.mat.userData.u.uTime.value = tt; u.mat.userData.u.uSway.value = .05 * sw;
}

/* ---------------- Stone well ---------------- */
// Stone well (K3 farm kit, top row, second): a round ring of stones (open shaft, dark inside), two square posts on the rim with tie
// beams and knee braces, a two-slope tiled roof, a rope windlass between the posts (rope-wound drum, axle with a thick left stub), the
// rope down to a staved bucket with two iron hoops and an iron bail, two leafy bushes at the foot and a rope end hanging off the right.
// makeStoneWell() -> THREE.Group; base y = 0, faces +z, the shaft's axis on x = z = 0, windlass along x, 1 unit = 1 m (2 m tall).
// Pieces: body (still; the leaves and the hanging rope end sway), roller (on a pivot on its axle, homesteadRig('well').axle, turns
// about x), rope (on a pivot at its top, stretches down), bucket (moves straight down and up).
// userData.shaft = { r, y }: the open shaft's inside radius and rim top (Pip can jump down it; it is dark down to rig.shaft.bottom).
// userData.setBucket(0..1) lowers the bucket (1 = rig.drop metres down, the drum turning to match); play('crank') lowers it into the
// shaft and winds it back up over 3.6 s. Frozen frames: userData.pose = { t, still, act, at, bucket }. No floor.
const homesteadWellActs = { crank: 3.6 };
function makeStoneWell() {
  homesteadInit();
  const R = homesteadRig('well'), root = new THREE.Group();
  const mat = makeHomesteadMat({ lit: .3, sway: .03, swayFreq: 1.1 }), pmat = makeHomesteadMat({ lit: .3 });
  const body = homesteadMesh('well.body', mat), roller = homesteadPivot('well.roller', pmat, R.axle);
  const rope = homesteadPivot('well.rope', pmat, R.ropeTop), bucket = homesteadMesh('well.bucket', pmat);
  root.add(body, roller, rope, bucket);
  const names = homesteadNames('well');
  const u = root.userData = {
    tris: homesteadTris(names), pieces: names.length, parts: { body, roller, rope, bucket }, mat, pmat,
    shaft: { r: R.shaft.r, y: R.shaft.y }, bucket: 0,
    setBucket(v) { u.bucket = Math.max(0, Math.min(1, v)); u.act = null; homesteadWellApply(root, u.bucket); },
    anim: homesteadWellAnim,
    play(name) { if (homesteadWellActs[name]) homesteadStart(root, name); }
  };
  homesteadCommon(root, [mat, pmat]);
  homesteadWellAnim(root, 0, false, 0);
  return root;
}
function homesteadWellApply(root, b) {
  const u = root.userData, R = homesteadRig('well'), d = b * R.drop;
  u.parts.bucket.position.y = -d;
  u.parts.rope.scale.y = (R.ropeLen + d) / R.ropeLen;
  u.parts.roller.rotation.x = d / R.drumR;          // the drum's front turns down as the rope pays out
}
function homesteadWellAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, tt = homesteadT(root, t), still = !!(Q && Q.still);
  const A = homesteadAct(root, dt, homesteadWellActs);
  let b = u.bucket;
  if (A) {      // crank: down over 1.6 s, a short pause at the bottom, back up over 1.6 s
    const s = A.at < 1.6 ? A.at / 1.6 : A.at < 2 ? 1 : Math.max(0, 1 - (A.at - 2) / 1.6);
    b = s * s * (3 - 2 * s);
  } else if (Q && Q.bucket !== undefined) b = Q.bucket;
  homesteadWellApply(root, b);
  u.mat.userData.u.uTime.value = still ? 0 : tt; u.mat.userData.u.uSway.value = still ? 0 : .03;
}

/* ---------------- Laundry line ---------------- */
// Laundry line (K3 farm kit, top row third): two square wooden posts with wider caps, leaning a little outward, standing in faceted
// stones with grass tufts; a sagging rope tied round each post under the cap (frayed ends poking out), six wooden pegs on it, and three
// cloths: a cream shirt with teal trim, a red cloth with two cream stripes and a plain white cloth. About 4 m end to end and 2.8 m tall,
// the line along x, facing +z.
// Pieces: frame (still; the grass tips sway a little) and one piece per cloth ('shirt', 'red', 'white'), each hung on a pivot at its
// pegs (homesteadRig('laundry').pivots): the cloths swing about the rope and flutter (sway 0 at the pegs, full at the hems).
// userData.setWind(k): wind strength (0 = calm, 1 = as drawn, up to 2 = gusty). No one-shots, no floor.
// Frozen frames: userData.pose = { t, still }.
function makeLaundryLine() {
  homesteadInit();
  const R = homesteadRig('laundry');
  const mat = makeHomesteadMat({ lit: .3, sway: .03, swayFreq: 1.2 });
  const cmat = makeHomesteadMat({ lit: .3, sway: .07, swayFreq: 1.5, side: THREE.DoubleSide });
  const root = new THREE.Group(), frame = homesteadMesh('laundry.frame', mat);
  const cloths = ['shirt', 'red', 'white'].map(n => homesteadPivot('laundry.' + n, cmat, R.pivots[n]));
  root.add(frame, ...cloths);
  const names = homesteadNames('laundry');
  root.userData = {
    parts: { frame, shirt: cloths[0], red: cloths[1], white: cloths[2] }, mat, cmat, cloths, tris: homesteadTris(names), pieces: names.length,
    size: R.length, wind: 1,
    setWind(k) { root.userData.wind = Math.max(0, Math.min(2, +k || 0)); },
    anim: homesteadLaundryAnim, play() {}
  };
  homesteadCommon(root, [mat, cmat]);
  homesteadLaundryAnim(root, 0, false, 0);
  return root;
}
function homesteadLaundryAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, tt = homesteadT(root, t), w = Q && Q.still ? 0 : u.wind;
  // each cloth swings about the rope (hem out to the back and front) with its own phase, and twists a touch
  u.cloths.forEach((c, i) => {
    const p = i * 2.1;
    c.rotation.x = w * (.10 * Math.sin(tt * 1.3 + p) + .04 * Math.sin(tt * 2.9 + p * 1.7)) - .04 * w;
    c.rotation.z = w * .025 * Math.sin(tt * .9 + p + 1);
  });
  u.mat.userData.u.uTime.value = tt; u.mat.userData.u.uSway.value = .03 * w;
  u.cmat.userData.u.uTime.value = tt; u.cmat.userData.u.uSway.value = .07 * w;
}

/* ---------------- Turnip patch ---------------- */
// Turnip patch (K3 farm kit, top row fourth): a 2 x 2 m bed with a stone border about 0.22 m high, dark soil a little below the
// border top, and six pink-and-cream turnips in two rows of three, each with five leaves. Centred on the origin, facing +z.
// Pieces: bed (border, soil, turnips; still) and leaves (drawn from both sides; they sway lightly in the wind, more at the tips).
// userData.size = [w, h, d] (metres), userData.turnips = [[x, y, z], ...] (each turnip's foot on the soil: front row, back row).
// userData.setWind(k): 0 = calm, 1 = as drawn, up to 2 = gusty. No one-shots, no floor. Frozen frames: userData.pose = { t, still }.
// opts: { mat, lmat } share materials between many patches.
function makeTurnipPatch(opts = {}) {
  homesteadInit();
  const R = homesteadRig('turnips');
  const mat = opts.mat || makeHomesteadMat({ lit: .3 });
  const lmat = opts.lmat || makeHomesteadMat({ lit: .3, sway: .025, swayFreq: 1.4, side: THREE.DoubleSide });
  const root = new THREE.Group(), bed = homesteadMesh('turnips.bed', mat), leaves = homesteadMesh('turnips.leaves', lmat);
  root.add(bed, leaves);
  const names = homesteadNames('turnips');
  root.userData = {
    parts: { bed, leaves }, mat, lmat, tris: homesteadTris(names), pieces: names.length, size: R.size, turnips: R.turnips, wind: 1,
    setWind(k) { root.userData.wind = Math.max(0, Math.min(2, +k || 0)); },
    anim: homesteadTurnipPatchAnim, play() {}
  };
  homesteadCommon(root, [mat, lmat]);
  homesteadTurnipPatchAnim(root, 0, false, 0);
  return root;
}
function homesteadTurnipPatchAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, tt = homesteadT(root, t), w = Q && Q.still ? 0 : u.wind;
  u.mat.userData.u.uTime.value = tt;
  u.lmat.userData.u.uTime.value = tt; u.lmat.userData.u.uSway.value = .025 * w;
}

/* ---------------- Haystack ---------------- */
// Haystack (K3 farm kit, middle row left): a round straw stack shingled in two layers of pointed straw bundles, tied round its neck
// with a rope band, a spiky straw crown above the rope and three loose straw clumps at its foot.
// makeHaystack() -> THREE.Group; base y = 0, faces +z, the stack's axis on x = z = 0, 1 unit = 1 m (2.0 m tall, about 2.8 m across).
// One still piece ('stack'). No floor (the top is a spiky crown), no one-shots. Frozen frames: userData.pose = { t, still }.
function makeHaystack() {
  homesteadInit();
  const R = homesteadRig('haystack');
  const mat = makeHomesteadMat({ lit: .3 });
  const root = new THREE.Group(), stack = homesteadMesh('haystack.stack', mat);
  root.add(stack);
  const names = homesteadNames('haystack');
  root.userData = {
    parts: { stack }, mat, tris: homesteadTris(names), pieces: names.length, size: R.height, radius: R.radius,
    anim: homesteadHaystackAnim, play() {}
  };
  homesteadCommon(root, [mat]);
  homesteadHaystackAnim(root, 0, false, 0);
  return root;
}
function homesteadHaystackAnim(root, t, moving, dt) {
  root.userData.mat.userData.u.uTime.value = homesteadT(root, t);
}

/* ---------------- Wheelbarrow ---------------- */
// Wheelbarrow (K3 farm kit, middle row right): a flared plank tray with a thick bolted top rim on two straight rails, a handle on
// the back end of each rail with an iron band, two raked legs with a low brace and a back strut each, and a spoked wheel (iron tyre
// on a wooden rim, six spokes, iron hub) on its axle between the rails' front ends.
// makeWheelbarrow() -> THREE.Group; base y = 0, wheel at the front (+z), handles at the back (-z), footprint centred, 1 unit = 1 m
// (1.5 m long). Pieces: body (still) and wheel (on a pivot at the hub, homesteadRig('wheelbarrow').hub, turning about the x axle).
// userData.setRoll(angle) sets the wheel's turn in radians (positive = rolling forward, +z); userData.radius is the tyre radius, so a
// level moving the barrow d metres forward calls setRoll(roll + d / radius). Frozen frames: userData.pose = { t, still, roll }.
// No floor, no one-shots.
function makeWheelbarrow() {
  homesteadInit();
  const R = homesteadRig('wheelbarrow');
  const mat = makeHomesteadMat({ lit: .3 });
  const root = new THREE.Group(), body = homesteadMesh('wheelbarrow.body', mat), wheel = homesteadPivot('wheelbarrow.wheel', mat, R.hub);
  root.add(body, wheel);
  const names = homesteadNames('wheelbarrow');
  const u = root.userData = {
    parts: { body, wheel }, mat, tris: homesteadTris(names), pieces: names.length, size: R.length, radius: R.radius, hub: R.hub, roll: 0,
    setRoll(a) { u.roll = a; wheel.rotation.x = a; },
    anim: homesteadWheelbarrowAnim, play() {}
  };
  homesteadCommon(root, [mat]);
  homesteadWheelbarrowAnim(root, 0, false, 0);
  return root;
}
function homesteadWheelbarrowAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose;
  u.parts.wheel.rotation.x = Q && Q.roll !== undefined ? Q.roll : u.roll;
  u.mat.userData.u.uTime.value = homesteadT(root, t);
}

/* ---------------- Drawbridge ---------------- */
// Drawbridge (K3 farm kit, bottom row: raised on the left, lowered on the right): two square stone towers with wider caps and a raised
// top block, a low stone step in front of each, a wooden plate with an iron ring near each tower's inner edge, a wooden rod with an
// orange swallowtail banner near each outer edge, a leafy bush with a pink flower at the left foot and grass tufts; a plank deck
// between them, its underside a framed panel with two diagonal braces and iron caps on the tip, hinged at the towers' front.
// Pieces: base (still; the banner tails and leaves sway a little), deck (on a pivot at its hinge, homesteadRig('drawbridge').hinge,
// stored lowered) and link (ONE flat open chain link; an InstancedMesh puts rig.nlinks copies on each chain, every other one turned,
// along the straight line from the deck's tip corner to the tower's ring; links that would pass the ring are hidden, as if the chain
// were wound into the tower).
// userData.setDeck(k): 0 = up (the raised drawing's angle, rig.up radians), 1 = down (flat on the ground). play('lower') / play('raise')
// swing it over 2.5 s (lower ends with a small bump as it lands). userData.floor = { y, w, d, x, z } while the deck is fully down
// (null otherwise). Frozen frames: userData.pose = { t, still, act, at, deck }.
const HOMESTEAD_DRAWBRIDGE_ACTS = { lower: 2.5, raise: 2.5 };
function makeDrawbridge() {
  homesteadInit();
  const R = homesteadRig('drawbridge');
  const mat = makeHomesteadMat({ lit: .3, sway: .04, swayFreq: 1.1 }), dmat = makeHomesteadMat({ lit: .3 }), cmat = makeHomesteadMat({ lit: .3, side: THREE.DoubleSide });
  const root = new THREE.Group(), base = homesteadMesh('drawbridge.base', mat), deck = homesteadPivot('drawbridge.deck', dmat, R.hinge);
  const lm = homesteadMesh('drawbridge.link', cmat), chain = new THREE.InstancedMesh(lm.geometry, cmat, 2 * R.nlinks);
  chain.frustumCulled = false; chain.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
  root.add(base, deck, chain);
  const names = homesteadNames('drawbridge');
  const u = root.userData = {
    parts: { base, deck, chain }, mat, dmat, cmat, pieces: names.length, deck: 1, hinge: R.hinge, upAng: R.up, floor: null,
    tris: homesteadTris(['drawbridge.base', 'drawbridge.deck']) + homesteadTris(['drawbridge.link']) * 2 * R.nlinks,
    setDeck(k) { u.deck = Math.max(0, Math.min(1, k)); u.target = null; u.act = null; homesteadDrawbridgeApply(root, u.deck); },
    anim: homesteadDrawbridgeAnim,
    play(name) { if (!HOMESTEAD_DRAWBRIDGE_ACTS[name]) return; u.from = u.deck; u.target = name === 'lower' ? 1 : 0; homesteadStart(root, name); }
  };
  homesteadCommon(root, [mat, dmat, cmat]);
  homesteadDrawbridgeAnim(root, 0, false, 0);
  return root;
}
const homesteadDrawbridgeM = new THREE.Matrix4(), homesteadDrawbridgeV = [0, 1, 2, 3, 4, 5].map(() => new THREE.Vector3());
function homesteadDrawbridgeApply(root, k) {
  const u = root.userData, R = homesteadRig('drawbridge'), a = R.up * (1 - k), h = R.hinge, c = Math.cos(a), s = Math.sin(a);
  u.parts.deck.rotation.x = -a;                                                 // + angle lifts the tip about the hinge
  u.floor = k > .999 ? { y: R.floor.y, w: R.floor.w, d: R.floor.d, x: R.floor.x, z: R.floor.z } : null;
  const L = R.link, pitch = R.pitch, M = homesteadDrawbridgeM, [A, B, d, e1, e2, f1] = homesteadDrawbridgeV, f2 = new THREE.Vector3(), cen = new THREE.Vector3();
  let i = 0;
  for (const [ring, tip] of [[R.ringL, R.tipL], [R.ringR, R.tipR]]) {
    const ty = tip[1] - h[1], tz = tip[2] - h[2];
    B.set(tip[0], h[1] + ty * c + tz * s, h[2] - ty * s + tz * c); A.set(ring[0], ring[1], ring[2]);
    d.subVectors(A, B); const dist = d.length(); d.multiplyScalar(1 / dist);
    e1.crossVectors(d, new THREE.Vector3(0, 1, 0)).normalize(); e2.crossVectors(e1, d);
    for (let j = 0; j < R.nlinks; j++, i++) {
      const at = L.ll / 2 + j * pitch;
      if (at - L.ll / 2 > dist) { M.makeScale(0, 0, 0); u.parts.chain.setMatrixAt(i, M); continue; }   // wound into the tower
      const tw = j % 2 ? L.TW : 0, ct = Math.cos(tw), st = Math.sin(tw);
      f1.copy(e2).multiplyScalar(ct).addScaledVector(e1, st); f2.copy(e2).multiplyScalar(-st).addScaledVector(e1, ct);
      M.makeBasis(f1, d, f2); cen.copy(B).addScaledVector(d, at); M.setPosition(cen); u.parts.chain.setMatrixAt(i, M);
    }
  }
  u.parts.chain.instanceMatrix.needsUpdate = true;
}
function homesteadDrawbridgeAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, tt = homesteadT(root, t), sw = Q && Q.still ? 0 : 1;
  const A = homesteadAct(root, dt, HOMESTEAD_DRAWBRIDGE_ACTS);
  let k = u.deck;
  if (A) {
    const x = Math.min(1, A.at / HOMESTEAD_DRAWBRIDGE_ACTS[A.name]);
    if (A.name === 'lower') {                         // eases off the stops, falls a little faster at the end, then a small bump as it lands
      const from = Q ? (Q.deck ?? 0) : (u.from ?? 0), e = Math.min(1, x / .85), f = e < .5 ? 2 * e * e : 1 - Math.pow(-2 * e + 2, 2) / 2;
      k = from + (1 - from) * Math.pow(f, 1.15) - (x > .85 ? .035 * Math.sin((x - .85) / .15 * Math.PI) : 0);
    } else {                                          // chains haul it up steadily, easing in and out
      const from = Q ? (Q.deck ?? 1) : (u.from ?? 1), f = x < .5 ? 2 * x * x : 1 - Math.pow(-2 * x + 2, 2) / 2;
      k = from * (1 - f);
    }
  } else if (Q && Q.deck !== undefined) k = Q.deck;
  else if (u.target !== null && u.target !== undefined) { k = u.target; u.target = null; }   // a one-shot just ended: settle on its end
  if (!Q) u.deck = Math.max(0, Math.min(1, k));
  homesteadDrawbridgeApply(root, Math.max(0, Math.min(1, k)));
  u.mat.userData.u.uTime.value = tt; u.mat.userData.u.uSway.value = .04 * sw;
}

/* ---------------- Aunt Vellum, barn owl mapmaker ---------------- */
// Aunt Vellum, the barn owl mapmaker (NPC). Pieces: body (round owl body, tail feathers, satchel strap), head (beak, gold glasses),
// shawl (teal cape + fringe + gold brooch; double-sided cloth), wingl (her left wing: the scroll is tucked under it), wingr, legl / legr
// (feathered legs + boots + gold studs), bag (satchel + stud), scroll (rolled sheet + red cord: the 'give' one-shot lifts it out and holds
// it out). Pivots come from homesteadRig('vellum').pivots.
// Moves: idle (breathing, slow head turn, the shawl and bag drift), walk (moving = true: a side-to-side owl waddle, wings flare a little,
// the shawl and bag swing), one-shots play('talk' | 'nod' | 'give'). Frozen frames: userData.pose = { t, still, act, at, moving }.
const HOMESTEAD_VELLUM_ACTS = { talk: 2.6, nod: 1.0, give: 3.2 };
const homesteadVellumE = s => { s = Math.min(1, Math.max(0, s)); return s * s * (3 - 2 * s); };
// envelope: 0 -> 1 over `a` seconds, holds, 1 -> 0 over the last `b` seconds of `len`
const homesteadVellumEnv = (at, len, a, b) => homesteadVellumE(at / a) * homesteadVellumE((len - at) / b);
function makeAuntVellum() {
  homesteadInit();
  const R = homesteadRig('vellum'), PV = R.pivots, mat = makeHomesteadMat({ lit: .3 }), cloth = makeHomesteadMat({ lit: .3, side: THREE.DoubleSide });
  const root = new THREE.Group(), rig = new THREE.Group(); root.add(rig);
  const piv = (piece, key, parent, m = mat) => {
    const g = homesteadPivot('vellum.' + piece, m, PV[key]);
    if (parent) { const p = PV[parent.userData.key]; g.position.set(PV[key][0] - p[0], PV[key][1] - p[1], PV[key][2] - p[2]); }
    g.userData.key = key; g.userData.rest = g.position.clone(); (parent || rig).add(g); return g;
  };
  const body = piv('body', 'body'), legL = piv('legl', 'legL'), legR = piv('legr', 'legR');
  const head = piv('head', 'head', body), shawl = piv('shawl', 'shawl', body, cloth);
  const wingL = piv('wingl', 'wingL', body), wingR = piv('wingr', 'wingR', body);
  const bag = piv('bag', 'bag', body), scroll = piv('scroll', 'scroll', body);
  const parts = { body, head, shawl, wingL, wingR, legL, legR, bag, scroll };
  const names = homesteadNames('vellum');
  root.userData = {
    parts, rig, mat, tris: homesteadTris(names), pieces: names.length,
    blend: 0, walkT: 0, swing: 0, swingV: 0,
    anim: homesteadVellumAnim, play(name) { if (HOMESTEAD_VELLUM_ACTS[name]) homesteadStart(root, name); }
  };
  homesteadCommon(root, [mat, cloth]);
  homesteadVellumAnim(root, 0, false, 0);
  return root;
}
function homesteadVellumAnim(root, t, moving, dt) {
  const u = root.userData, P = u.parts, Q = u.pose, still = !!(Q && Q.still), tt = homesteadT(root, t);
  if (Q) moving = !!Q.moving;
  const k = Q ? (moving ? 1 : 0) : (u.blend = THREE.MathUtils.lerp(u.blend, moving ? 1 : 0, Math.min(1, (dt || 0) * 6))), id = 1 - k;
  if (Q) u.walkT = tt * 6.0; else u.walkT += (dt || 0) * 6.0 * k;          // about one short step every 0.52 s
  const w = u.walkT, s = Math.sin(w), c = Math.cos(w), br = still ? 0 : Math.sin(tt * 1.6), sw = still ? 0 : 1;
  const A = homesteadAct(root, dt, HOMESTEAD_VELLUM_ACTS), act = A ? A.name : null, at = A ? A.at : 0;
  // ---- channels (all 0 = the pose as sculpted). The waddle: she rocks onto each foot in turn (body roll), with a small bob
  let bodyY = (Math.abs(c) * .04 * k + br * .005 * id) * sw, bodyRz = (s * .11 * k + Math.sin(tt * .9) * .012 * id) * sw, bodyRx = .03 * k * sw, bodyRy = s * .05 * k * sw;
  let hx = .02 * br * id, hy = Math.sin(tt * .5) * .12 * id * sw, hz = (-s * .08 * k + Math.sin(tt * .8) * .02 * id) * sw;
  let wL = [(-s * .05 * k + br * .01) * sw, 0, (Math.abs(s) * .08 * k + br * .01) * sw], wR = [(s * .05 * k + br * .01) * sw, 0, (-Math.abs(s) * .08 * k - br * .01) * sw];
  let scP = [0, 0, 0], scR = [0, 0, 0];
  if (act === 'talk') {
    const e = homesteadVellumEnv(at, HOMESTEAD_VELLUM_ACTS.talk, .25, .35), tn = Math.sin(at * 7.3) * .5 + Math.sin(at * 4.1 + 1) * .5;
    hx += e * (.06 * tn + .03); hy += e * .12 * Math.sin(at * 1.7); hz += e * .05 * Math.sin(at * 2.9);
    wR = [wR[0] - e * (.35 + .12 * Math.sin(at * 5.1)), 0, wR[2] - e * (.35 + .1 * Math.sin(at * 3.3))]; bodyRy += e * .06 * Math.sin(at * 1.3);
  } else if (act === 'nod') {
    const e = homesteadVellumEnv(at, HOMESTEAD_VELLUM_ACTS.nod, .1, .15); hx += e * .26 * Math.max(0, Math.sin(at * 2 * Math.PI * 2 - .4));
  } else if (act === 'give') {
    // her left wing swings forward and lifts the scroll out of the satchel, holds it out (to Pip), then tucks it back
    const L = HOMESTEAD_VELLUM_ACTS.give, e = homesteadVellumEnv(at, L, .7, .8), lift = homesteadVellumE((at - .1) / .5) * homesteadVellumE((L - at - .1) / .6);
    wL = [wL[0] * (1 - e) - .95 * e, 0, wL[2] * (1 - e) + .18 * e];
    scP = [.04 * e, .34 * lift + .04 * e, .36 * e]; scR = [.32 * e, 0, -.1 * e];
    hx += .12 * e; hy -= .1 * e; bodyRx += .05 * e;
  }
  // ---- the shawl and satchel ride along with a little lag (a damped spring driven by the body's roll); frozen frames use the drive
  const drive = -bodyRz * 2 + Math.sin(tt * 1.4) * .01 * sw;
  if (Q) u.swing = drive * .6;
  else { const d = Math.min(dt || 0, .05); u.swingV += ((drive - u.swing) * 30 - u.swingV * 3.5) * d; u.swing += u.swingV * d; }
  // ---- apply
  u.rig.position.y = bodyY; P.body.rotation.set(bodyRx, bodyRy, bodyRz);
  const bs = 1 + br * .01 * id; P.body.scale.set(1 + (bs - 1) * .5, bs, 1 + (bs - 1) * .5);
  P.head.rotation.set(hx, hy, hz);
  P.shawl.rotation.set(-Math.abs(c) * .03 * k * sw, 0, u.swing * .06);
  P.wingL.rotation.set(wL[0], wL[1], wL[2]); P.wingR.rotation.set(wR[0], wR[1], wR[2]);
  P.legL.rotation.set(s * .3 * k * sw, 0, 0); P.legR.rotation.set(-s * .3 * k * sw, 0, 0);
  P.legL.position.y = P.legL.userData.rest.y + Math.max(0, s) * .05 * k * sw - bodyY; P.legR.position.y = P.legR.userData.rest.y + Math.max(0, -s) * .05 * k * sw - bodyY;
  P.bag.rotation.set(Math.cos(2 * w - .6) * .05 * k * sw, 0, u.swing * .2);
  const sr = P.scroll.userData.rest; P.scroll.position.set(sr.x + scP[0], sr.y + scP[1], sr.z + scP[2]);
  P.scroll.rotation.set(scR[0] + wL[0] * .15 * (1 - (act === 'give' ? 1 : 0)), scR[1], scR[2] + u.swing * .1);
}

const HOMESTEAD_LIST = [
  { key: "cottage", label: "Pip's map cottage", make: makeMapCottage, get tris() { return homesteadTris(homesteadNames("cottage")); }, acts: ["open", "close"], budget: 5000,
    note: "Pip's round stone cottage from your H2 sheet: the teal door opens, the big map window glows with the map table inside, the two lanterns glow, and the ferns, flowers, cloth and thatch tufts sway in the wind." },
  { key: "scarecrow", label: "Scarecrow", make: makeScarecrow, get tris() { return homesteadTris(homesteadNames("scarecrow")); }, acts: [], budget: 300,
    note: "A straw-hatted scarecrow with a red neckerchief; its gloved arm points (setPoint / pointAt) and its straw sways in the wind." },
  { key: "well", label: "Stone well", make: makeStoneWell, get tris() { return homesteadTris(homesteadNames("well")); }, acts: ["crank"], sunk: true, budget: 400,
    note: "Round stone well with a tiled roof and a rope windlass; the shaft is open and dark so Pip can jump down it, and crank lowers the bucket into it and winds it back up." },
  { key: "laundry", label: "Laundry line", make: makeLaundryLine, get tris() { return homesteadTris(homesteadNames("laundry")); }, acts: [], budget: 200,
    note: "Two posts in stones with a sagging rope; a shirt, a red cloth and a white cloth pegged on it swing and flutter in the wind." },
  { key: "turnips", label: "Turnip patch", make: makeTurnipPatch, get tris() { return homesteadTris(homesteadNames("turnips")); }, acts: [], budget: 150,
    note: "A square stone-bordered bed of dark soil with six pink-and-cream turnips in two rows; their leaves sway lightly in the wind." },
  { key: "haystack", label: "Haystack", make: makeHaystack, get tris() { return homesteadTris(homesteadNames("haystack")); }, acts: [], budget: 200,
    note: "A round straw stack in two shingled layers, tied round the neck with a rope band, a spiky straw crown and loose straw at its foot." },
  { key: "wheelbarrow", label: "Wheelbarrow", make: makeWheelbarrow, get tris() { return homesteadTris(homesteadNames("wheelbarrow")); }, acts: [], budget: 250,
    note: "A wooden wheelbarrow: flared plank tray on two rails with banded handles, two legs and a spoked iron-tyred wheel that turns on its axle." },
  { key: "drawbridge", label: "Drawbridge", make: makeDrawbridge, get tris() { return homesteadTris(homesteadNames("drawbridge")); }, acts: ["lower", "raise"], budget: 800,
    note: "Two stone towers with orange banners and a plank drawbridge on iron chains; lower swings the deck down flat to walk on, raise hauls it back up." },
  { key: "vellum", label: "Aunt Vellum, barn owl mapmaker", make: makeAuntVellum, get tris() { return homesteadTris(homesteadNames("vellum")); }, acts: ["talk", "nod", "give"], walk: true, budget: 5000,
    note: "Aunt Vellum the barn owl mapmaker: glasses, teal shawl, satchel and a rolled scroll she hands over in the give one-shot." }
];
