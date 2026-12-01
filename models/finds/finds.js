/* ======================= FINDS: Treasure Chest, Mossy Pedestal, Sparkle Ring, Cracked Boulder (findable things for Pip's world).
   Fitted to the user's findables sheet (A, the clearer one), sculpted dense (2.0 million triangles for the group), painted from the art
   and baked back onto these faceted game shapes and ONE shared atlas (nearest filtering). The atlas alpha is a glow mask (the pedestal's
   disc, the boulder's crack window); a swatch strip under the atlas holds the light colours read from the art (chest burst, sparkle
   ring and stars, pedestal light, the boulder's hidden light), used by the additive effect meshes. Paste after the other model code in app.js.
   Needs: THREE, TEX (window.__TEX with finds_atlas, finds_mesh, finds_rig), tex(key). Everything faces +z, base at y = 0.
   makeTreasureChest(): 0.9 units wide. The lid is its own rigid part hinged at the back (userData.lidPivot).
     play('open') = the lid swings open over 0.6 s and a golden light burst pours out (rays + sparkle bits), then glows softly while open;
     play('close') = the lid shuts (0.45 s) and the light goes out.
   makePedestal(): 0.9 units tall. userData.itemAnchor (an Object3D above the glowing disc, where the drawing's acorn floats): parent a
     Star Compass or Ember Acorn there; anim() bobs and slowly spins whatever is on it, the disc and its light pulse.
   makeSparkleRing(): the glowing pickup ring, 1.0 units across, base at y = 0.01, with the drawn stars (they always face the camera).
     anim = slow turn + pulse + twinkle. play('collect') = bursts outward and fades (0.7 s), then stays hidden; play('reset') shows it again.
   makeCrackedBoulder(): 1.2 units tall, 5 chunks. anim = the crack's light pulses. play('break') = the chunks fly outward, fall, tumble and
     fade (1.3 s), leaving the hidden light; userData.secretAnchor marks where the hidden thing sits (parent an item there);
     play('reset') puts the boulder back together.
   setFlash(0..1) = hit tint (same as the creatures), setFade(0..1) = dithered fade. ======================= */
let FINDS_ATLAS = null, FINDS_PARTS = null, FINDS_RIG = null;
const FINDS_FX = ['cburst', 'cspark', 'rring', 'rstar', 'rsq', 'bglow', 'bstar'];
function findsInit() {
  if (FINDS_PARTS) return;
  FINDS_ATLAS = tex('finds_atlas', 1); FINDS_ATLAS.wrapS = FINDS_ATLAS.wrapT = THREE.ClampToEdgeWrapping;
  FINDS_RIG = JSON.parse(TEX.finds_rig); FINDS_PARTS = findsReadMesh();
}
function findsReadMesh() {
  const s = atob(TEX.finds_mesh.slice(TEX.finds_mesh.indexOf(',') + 1)), a = new Uint8Array(s.length); for (let i = 0; i < s.length; i++) a[i] = s.charCodeAt(i);
  const dv = new DataView(a.buffer), n = dv.getUint32(4, true), out = {}; let o = 8;
  for (let k = 0; k < n; k++) {
    let name = ''; for (let i = 0; i < 8; i++) if (a[o + i]) name += String.fromCharCode(a[o + i]); o += 8;
    const nv = dv.getUint32(o, true), nt = dv.getUint32(o + 4, true); o += 8;
    const pos = new Float32Array(nv * 3), uv = new Float32Array(nv * 2), idx = new Uint16Array(nt * 3);
    for (let i = 0; i < nv * 3; i++, o += 2) pos[i] = dv.getInt16(o, true) / 8192;
    for (let i = 0; i < nv * 2; i++, o += 2) uv[i] = dv.getUint16(o, true) / 65535;
    for (let i = 0; i < nt * 3; i++, o += 2) idx[i] = dv.getUint16(o, true);
    const col = new Uint8Array(nv * 3).fill(255), bright = new Float32Array(nv).fill(1);
    if (FINDS_FX.includes(name)) { for (let i = 0; i < nv; i++) { col[i * 3] = col[i * 3 + 1] = col[i * 3 + 2] = a[o + i]; bright[i] = a[o + i] / 255; } o += nv; }   // effect brightness per vertex
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
    g.setAttribute('color', new THREE.BufferAttribute(col, 3, true));   // effect brightness; also lets "Show triangles" find these meshes
    g.setIndex(new THREE.BufferAttribute(idx, 1)); g.computeVertexNormals(); g.computeBoundingSphere();
    out[name] = { geo: g, tris: nt, pos, uv, idx, bright };
  }
  return out;
}
const findsTris = names => names.reduce((s, n) => s + FINDS_PARTS[n].tris, 0);
// Pip's baked look (art shading kept, uLit of the scene light, dithered fade) + hit flash + glow from the atlas alpha (255 = none, 55 = full).
// uGlow scales the glow, uTint is its colour.
function makeFindsMat(opt = {}) {
  const m = new THREE.MeshLambertMaterial({ map: FINDS_ATLAS, flatShading: true });
  m.userData.u = { uFade: { value: 1 }, uLit: { value: opt.lit ?? .3 }, uFlash: { value: 0 }, uGlow: { value: opt.glow ?? 0 }, uTint: { value: new THREE.Color(...(opt.tint || [.5, .3, .05])) } };
  m.onBeforeCompile = sh => {
    Object.assign(sh.uniforms, m.userData.u);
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
  m.customProgramCacheKey = () => 'findsBake';
  return m;
}
// additive light (rays, ring, stars, glows): colour = the swatch read from the art, times the per-vertex brightness, times uAmt
function makeFindsFxMat(amt = 1) {
  const m = new THREE.MeshBasicMaterial({ map: FINDS_ATLAS, vertexColors: true, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide, fog: false });
  m.userData.u = { uFade: { value: 1 }, uAmt: { value: amt } };
  m.onBeforeCompile = sh => {
    Object.assign(sh.uniforms, m.userData.u);
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', '#include <common>\nuniform float uFade, uAmt;')
      .replace('#include <opaque_fragment>', 'outgoingLight *= uAmt * uFade; diffuseColor.a = 1.;\n#include <opaque_fragment>');
  };
  m.customProgramCacheKey = () => 'findsFx';
  return m;
}
// camera-facing sprites (stars, sparkle squares) merged into one mesh: the vertices are rebuilt each frame from the last camera seen
const _findsQ = new THREE.Quaternion(), _findsQ2 = new THREE.Quaternion(), _findsV = new THREE.Vector3(), _findsX = new THREE.Vector3(), _findsY = new THREE.Vector3();
function makeFindsSprites(list, mat) {
  // list: [{ tmpl, p: Vector3, sx, sy, k }]  (k = brightness scale)
  let nv = 0, nt = 0; for (const s of list) { const T = FINDS_PARTS[s.tmpl]; nv += T.pos.length / 3; nt += T.tris; }
  const pos = new Float32Array(nv * 3), uv = new Float32Array(nv * 2), col = new Uint8Array(nv * 3), idx = new Uint16Array(nt * 3);
  let ov = 0, ot = 0;
  for (const s of list) { const T = FINDS_PARTS[s.tmpl], n = T.pos.length / 3; s.o = ov; s.n = n; s.T = T;
    uv.set(T.uv, ov * 2); for (let i = 0; i < n; i++) col[(ov + i) * 3] = col[(ov + i) * 3 + 1] = col[(ov + i) * 3 + 2] = Math.round(T.bright[i] * 255 * Math.min(1, s.k ?? 1));
    for (let i = 0; i < T.idx.length; i++) idx[ot + i] = T.idx[i] + ov; ov += n; ot += T.idx.length; }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
  g.setAttribute('color', new THREE.BufferAttribute(col, 3, true)); g.setIndex(new THREE.BufferAttribute(idx, 1)); g.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 3);
  const mesh = new THREE.Mesh(g, mat); mesh.frustumCulled = false; mesh.renderOrder = 4;
  mesh.userData = { list, camQ: new THREE.Quaternion(), tris: nt };
  mesh.onBeforeRender = (r, sc, cam) => { mesh.userData.camQ.copy(cam.quaternion); };
  return mesh;
}
function findsUpdateSprites(mesh, scaleFn) {
  const u = mesh.userData, pa = mesh.geometry.attributes.position.array;
  mesh.parent.getWorldQuaternion(_findsQ); _findsQ2.copy(_findsQ).invert().multiply(u.camQ);   // camera orientation in the sprites' frame
  _findsX.set(1, 0, 0).applyQuaternion(_findsQ2); _findsY.set(0, 1, 0).applyQuaternion(_findsQ2);
  u.list.forEach((s, j) => { const T = s.T.pos, k = scaleFn ? scaleFn(s, j) : 1;
    for (let i = 0; i < s.n; i++) { const x = T[i * 3] * s.sx * k, y = T[i * 3 + 1] * s.sy * k, o = (s.o + i) * 3;
      pa[o] = s.p.x + _findsX.x * x + _findsY.x * y; pa[o + 1] = s.p.y + _findsX.y * x + _findsY.y * y; pa[o + 2] = s.p.z + _findsX.z * x + _findsY.z * y; } });
  mesh.geometry.attributes.position.needsUpdate = true;
}
const findsEaseBack = x => 1 - Math.pow(1 - x, 2.6) + .07 * Math.sin(Math.PI * Math.max(0, Math.min(1, (x - .55) / .45)));   // eases out, a small swing past and back
/* ---------------- Treasure Chest ---------------- */
function makeTreasureChest() {
  findsInit();
  const R = FINDS_RIG, P = FINDS_PARTS, root = new THREE.Group(), mat = makeFindsMat();
  root.add(new THREE.Mesh(P.cbody.geo, mat));
  const lidPivot = new THREE.Group(); lidPivot.position.set(...R.hinge); root.add(lidPivot); lidPivot.add(new THREE.Mesh(P.clid.geo, mat));
  const burst = new THREE.Group(), rayMat = makeFindsFxMat(0), sparkMat = makeFindsFxMat(0); root.add(burst);
  const rays = new THREE.Mesh(P.cburst.geo, rayMat); rays.renderOrder = 3; burst.add(rays);
  const sparks = new THREE.Mesh(P.cspark.geo, sparkMat); sparks.renderOrder = 3; burst.add(sparks);
  burst.visible = false;
  root.userData = { lidPivot, burst, rays, sparks, mat, rayMat, sparkMat, ang: 0, light: 0, act: null, actT: 0, from: 0,
    tris: findsTris(['cbody', 'clid']), fxTris: findsTris(['cburst', 'cspark']), pieces: 2,   // fxTris: the light burst, drawn only while open
    anim: (m, t, moving, dt) => findsAnimChest(root, t, dt),
    play: name => { const u = root.userData; if (name === 'open' || name === 'close') { u.act = name; u.actT = 0; u.from = u.ang; u.fromL = u.light; } },
    setFade: v => { mat.userData.u.uFade.value = v; rayMat.userData.u.uFade.value = sparkMat.userData.u.uFade.value = v; },
    setFlash: v => { mat.userData.u.uFlash.value = Math.max(0, Math.min(1, v)); } };
  return root;
}
function findsChestState(act, a, from, fromL, OPEN) {
  if (act === 'open') {
    const x = Math.min(1, a / .6), ang = from + (OPEN - from) * findsEaseBack(x);
    // light: pours out as the lid clears the rim, peaks as it lands, settles to a soft glow
    const light = a < .15 ? fromL * (1 - a / .15) : a < .6 ? (a - .15) / .45 * 1.4 : .75 + .65 * Math.exp(-(a - .6) * 3.2);
    return [ang, light, a > 2.5];
  }
  const x = Math.min(1, a / .45); return [from * (1 - x * x), fromL * Math.max(0, 1 - a / .22), x >= 1];
}
function findsAnimChest(root, t, dt) {
  const u = root.userData, R = FINDS_RIG, P = u.pose, OPEN = R.openAng;   // u.pose = test hook { ang, light, t } or { act, at, t }
  if (P && P.act) [u.ang, u.light] = findsChestState(P.act, P.at, P.act === 'open' ? 0 : OPEN, P.act === 'open' ? 0 : .75, OPEN);
  else if (P) { u.ang = P.ang ?? 0; u.light = P.light ?? 0; }
  else if (u.act) { u.actT += dt; let done; [u.ang, u.light, done] = findsChestState(u.act, u.actT, u.from, u.fromL, OPEN); if (done) u.act = null; }
  else if (u.ang > .01) u.light = .75;
  const tt = P && P.t !== undefined ? P.t : t;
  u.lidPivot.rotation.x = -u.ang;
  const L = u.light; u.burst.visible = L > .01;
  if (u.burst.visible) {
    const sh = 1 + .1 * Math.sin(tt * 5.1) + .06 * Math.sin(tt * 11.7 + 1);
    u.rayMat.userData.u.uAmt.value = L * .32 * sh; u.sparkMat.userData.u.uAmt.value = Math.min(1.2, L) * (.7 + .3 * Math.sin(tt * 7));
    const grow = Math.min(1, .35 + .65 * Math.min(1, L)); u.rays.scale.set(grow, grow, grow);
    u.rays.position.set(0, R.burstSrc[1] * (1 - grow), R.burstSrc[2] * (1 - grow));
    u.burst.rotation.y = .05 * Math.sin(tt * .9);
    u.sparks.position.y = ((tt * .12) % .2) - .1;     // the sparkle bits drift up and around
  }
}
/* ---------------- Mossy Pedestal ---------------- */
function makePedestal() {
  findsInit();
  const R = FINDS_RIG, P = FINDS_PARTS, root = new THREE.Group(), mat = makeFindsMat({ glow: .9, tint: [.5, .36, .1] });
  root.add(new THREE.Mesh(P.pstone.geo, mat));
  const itemAnchor = new THREE.Object3D(); itemAnchor.name = 'itemAnchor'; itemAnchor.position.set(0, R.anchorY, 0); root.add(itemAnchor);
  root.userData = { mat, itemAnchor, spin: 0,
    tris: P.pstone.tris, pieces: 1,
    anim: (m, t, moving, dt) => findsAnimPedestal(root, t, dt),
    play: () => {},
    setFade: v => { mat.userData.u.uFade.value = v; },
    setFlash: v => { mat.userData.u.uFlash.value = Math.max(0, Math.min(1, v)); } };
  return root;
}
function findsAnimPedestal(root, t, dt) {
  const u = root.userData, P = u.pose, tt = P && P.t !== undefined ? P.t : t, R = FINDS_RIG;
  const s = Math.sin(tt * 2.1);
  u.itemAnchor.position.y = R.anchorY + .045 * s;
  if (!P) u.spin += dt * .8; u.itemAnchor.rotation.y = P ? (P.spin || 0) : u.spin;
  u.mat.userData.u.uGlow.value = .75 + .25 * s;
}
/* ---------------- Sparkle Ring ---------------- */
function makeSparkleRing() {
  findsInit();
  const R = FINDS_RIG, P = FINDS_PARTS, root = new THREE.Group(), spin = new THREE.Group(); spin.position.y = .01; root.add(spin);
  const rmat = makeFindsFxMat(1), ring = new THREE.Mesh(P.rring.geo, rmat); ring.renderOrder = 3; spin.add(ring);
  const smat = makeFindsFxMat(1), list = [];
  for (const [x, y, z, w, h] of R.stars) list.push({ tmpl: 'rstar', p: new THREE.Vector3(x, y, z), p0: new THREE.Vector3(x, y, z), sx: w, sy: h });
  for (const [x, y, z] of R.squares) list.push({ tmpl: 'rsq', p: new THREE.Vector3(x, y, z), p0: new THREE.Vector3(x, y, z), sx: .035, sy: .035, k: .9 });
  const stars = makeFindsSprites(list, smat); root.add(stars);
  root.userData = { spin, ring, stars, rmat, smat, act: null, actT: 0, collected: false,
    tris: P.rring.tris + stars.userData.tris, pieces: 2,
    anim: (m, t, moving, dt) => findsAnimRing(root, t, dt),
    play: name => { const u = root.userData; if (name === 'collect' && !u.collected) { u.act = 'collect'; u.actT = 0; } if (name === 'reset') { u.act = null; u.collected = false; root.visible = true; } },
    setFade: v => { rmat.userData.u.uFade.value = smat.userData.u.uFade.value = v; },
    setFlash: () => {} };
  return root;
}
function findsAnimRing(root, t, dt) {
  const u = root.userData, P = u.pose, tt = P && P.t !== undefined ? P.t : t;   // u.pose = test hook { t, act, at, still }
  let k = 0; const act = P && P.act ? P.act : u.act;
  if (act === 'collect') {
    let at; if (P && P.act) at = P.at; else { u.actT += dt; at = u.actT; if (at > .7) { u.act = null; u.collected = true; } }
    k = Math.min(1, at / .7);
  }
  if (u.collected && !(P && P.act)) { root.visible = false; return; }
  const still = P && P.still, pulse = still ? 0 : Math.sin(tt * 3.1);
  u.spin.rotation.y = still ? 0 : tt * .6;
  const out = 1 - Math.pow(1 - k, 3), fade = Math.pow(1 - k, 1.6);
  u.spin.scale.setScalar(1 + 1.3 * out);
  u.rmat.userData.u.uAmt.value = (.9 + .12 * pulse) * fade * (1 + .8 * Math.sin(Math.PI * Math.min(1, k * 2.5)));
  u.smat.userData.u.uAmt.value = (.95 + .05 * pulse) * fade;
  for (const s of u.stars.userData.list) s.p.set(s.p0.x * (1 + 1.6 * out), s.p0.y + .5 * out, s.p0.z * (1 + 1.6 * out));
  findsUpdateSprites(u.stars, (s, j) => still ? 1 : (.82 + .18 * Math.sin(tt * 4.3 + j * 1.9)) * (1 + .4 * out));
}
/* ---------------- Cracked Boulder ---------------- */
function makeCrackedBoulder() {
  findsInit();
  const R = FINDS_RIG, P = FINDS_PARTS, root = new THREE.Group(), mat = makeFindsMat({ glow: .8, tint: [.55, .3, .04] }), chunks = [];
  for (let i = 0; i < 5; i++) { const m = new THREE.Mesh(P['b' + i].geo, mat); m.position.set(...R.chunks[i]); m.userData.home = m.position.clone(); root.add(m); chunks.push(m); }
  const core = new THREE.Group(); core.position.set(...R.core); root.add(core);
  const gmat = makeFindsFxMat(.8), glow = new THREE.Mesh(P.bglow.geo, gmat); glow.renderOrder = 3; core.add(glow);
  const smat = makeFindsFxMat(1), star = makeFindsSprites([{ tmpl: 'bstar', p: new THREE.Vector3(...R.starPos), sx: .2, sy: .23 }], smat); core.add(star);
  const secretAnchor = new THREE.Object3D(); secretAnchor.name = 'secretAnchor'; core.add(secretAnchor);
  root.userData = { chunks, core, glow, star, mat, gmat, smat, secretAnchor, act: null, actT: 0, broken: false,
    tris: findsTris(['b0', 'b1', 'b2', 'b3', 'b4']) + P.bglow.tris + P.bstar.tris, pieces: 7,
    anim: (m, t, moving, dt) => findsAnimBoulder(root, t, dt),
    play: name => { const u = root.userData; if (name === 'break' && !u.broken) { u.act = 'break'; u.actT = 0; } if (name === 'reset') { u.act = null; u.broken = false; findsBoulderPose(root, 0); } },
    setFade: v => { mat.userData.u.uFade.value = v; gmat.userData.u.uFade.value = smat.userData.u.uFade.value = v; },
    setFlash: v => { mat.userData.u.uFlash.value = Math.max(0, Math.min(1, v)); } };
  return root;
}
// the break at time a (0 = whole): each chunk flies out from the hidden light, falls under gravity, bounces once, tumbles and fades
const _findsAx = new THREE.Vector3();
function findsBoulderPose(root, a) {
  const u = root.userData, c = u.core.position;
  u.chunks.forEach((m, i) => {
    const h = m.userData.home; m.visible = a < 1.3;
    if (a <= 0) { m.position.copy(h); m.rotation.set(0, 0, 0); return; }
    _findsV.set(h.x - c.x, 0, h.z - c.z); if (_findsV.lengthSq() < 1e-4) _findsV.set(Math.sin(i * 2.4), 0, Math.cos(i * 2.4)); _findsV.normalize();
    const sp = 1.5 + .25 * Math.sin(i * 3.7), vy = 1.3 + .5 * (h.y - c.y) + .2 * Math.cos(i * 1.3), g = 7;
    let y = h.y + vy * a - .5 * g * a * a; const yMin = .12;
    if (y < yMin) { y = yMin + Math.abs(y - yMin) * .15; }
    m.position.set(h.x + _findsV.x * sp * a, y, h.z + _findsV.z * sp * a);
    _findsAx.set(_findsV.z, .3 * Math.sin(i), -_findsV.x).normalize(); m.quaternion.setFromAxisAngle(_findsAx, a * (3.2 + i * .4));
  });
  u.mat.userData.u.uFade.value = a <= .45 ? 1 : Math.max(0, 1 - (a - .45) / .8);
}
function findsAnimBoulder(root, t, dt) {
  const u = root.userData, P = u.pose, tt = P && P.t !== undefined ? P.t : t;   // u.pose = test hook { t, act, at, still }
  let a = 0; const act = P && P.act ? P.act : u.act;
  if (act === 'break') { if (P && P.act) a = P.at; else { u.actT += dt; a = u.actT; if (a > 1.35) { u.act = null; u.broken = true; } } }
  else if (u.broken) a = 1.35;
  if (act === 'break' || u.broken || (P && P.act)) findsBoulderPose(root, a);
  const pulse = P && P.still ? 0 : Math.sin(tt * 2.4) * .5 + Math.sin(tt * 6.1 + 1) * .15, flare = a > 0 ? Math.min(1, a / .15) * (1 + Math.exp(-a * 2.5)) : 0;
  u.mat.userData.u.uGlow.value = .75 + .25 * pulse;
  u.gmat.userData.u.uAmt.value = .7 + .2 * pulse + .9 * flare; u.smat.userData.u.uAmt.value = 1;
  u.glow.scale.setScalar(1 + .8 * flare);
  findsUpdateSprites(u.star, () => (P && P.still ? 1 : .9 + .12 * Math.sin(tt * 4.4)) * (1 + .9 * flare));
}
const FINDS_LIST = [
  { key: 'treasureChest', label: 'Treasure Chest', make: makeTreasureChest, get tris() { findsInit(); return findsTris(['cbody', 'clid']); }, acts: ['open', 'close'] },
  { key: 'pedestal', label: 'Mossy Pedestal', make: makePedestal, get tris() { findsInit(); return FINDS_PARTS.pstone.tris; }, acts: [] },
  { key: 'sparkleRing', label: 'Sparkle Ring', make: makeSparkleRing, get tris() { findsInit(); return FINDS_PARTS.rring.tris + 4 * FINDS_PARTS.rstar.tris + 3 * FINDS_PARTS.rsq.tris; }, acts: ['collect', 'reset'] },
  { key: 'crackedBoulder', label: 'Cracked Boulder', make: makeCrackedBoulder, get tris() { findsInit(); return findsTris(['b0', 'b1', 'b2', 'b3', 'b4', 'bglow', 'bstar']); }, acts: ['break', 'reset'] }
];
