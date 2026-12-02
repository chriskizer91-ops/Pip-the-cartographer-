/* ======================= BUILDS: Fence, Signpost, Bounce Mushroom, Torch, Windmill (built things for Pip's world).
   Fitted to the user's environment kit sheet (B; one three-quarter drawing each, the camera worked out from each object's own edges),
   sculpted dense (2.3 million triangles for the group), painted from the art and baked back onto these faceted game shapes and ONE
   shared atlas (nearest filtering). The atlas alpha is a glow mask (the torch's fire bed, the windmill's lit window glass); a swatch
   strip under the atlas holds the flame colours read from the drawn fire, used by the torch's additive flame tongues.
   Paste after the other model code in app.js. Needs: THREE, TEX (window.__TEX with builds_atlas, builds_mesh, builds_rig), tex(key).
   Everything faces +z, base at y = 0.
   makeFence({ span = 1.6, open = false }): 1.18 tall; posts centred on the section's ends (x = -span/2 and +span/2), so sections placed
     every `span` along x share their end posts (identical, so the overlap never shows). open: true leaves out the +x post, for chains
     where the next section brings its own post (then finish the row with one closed section). userData.setSpan(s) re-spaces the posts
     and stretches the rails. About 2.0 wide over the post caps at the default span.
   makeSignpost(): 1.65 tall, the arrow points to +x. Static.
   makeBounceMushroom(): 1.06 tall. The cap is its own part on a pivot at the stem top (userData.capPivot).
     play('bounce') = the cap squashes down and springs back with a wobble (0.5 s); userData.bouncing is true while it plays.
   makeTorch(): 2.0 tall to the flame tips. anim = the flames flicker and sway (additive), the fire bed's glow flickers with them.
   makeWindmill(): 22.0 tall to the finial (4x the first build, baked into the mesh; 1 mm position steps); the sail tips reach 22.0 too.
     The hub and sails turn slowly in anim() (userData.sails; userData.sailSpeed, radians per second, default 0.35; 0 stops it; pose.sail
     sets the turn). Each sail is its own piece on its own pivot inside the hub (userData.parts.sail0..3). Each sail carries a level
     board on a pin 6.08 out along its arm (userData.parts.board0..3, child of that sail's pivot): 2.30 wide x 1.80 deep x 0.12 thick,
     a 0.50 rail along each side, counter-rotated every frame so it stays level at every sail angle, wholly in front of the sails, hub
     and shaft (it never touches them, the balcony or another board over a full turn). userData.boards = [{ part, y 0.06, w 2.30,
     d 1.80, x 0, z 2.10 }] in the board pivot's own level frame; the board top runs from 8.1 up (sail down) to 20.3 (sail up).
     The balcony rings the tower on the timber band: userData.floor = { y 7.51, r 8.40, rIn 5.54 } (ring), rail top 8.87. The hub
     stands 9.52 in front of the tower axis on a wooden windshaft. The lit windows glow softly.
   setFlash(0..1) = hit tint (same as the creatures), setFade(0..1) = dithered fade. ======================= */
let BUILDS_ATLAS = null, BUILDS_PARTS = null, BUILDS_RIG = null;
const BUILDS_FX = ['tflame'];
function buildsInit() {
  if (BUILDS_PARTS) return;
  BUILDS_ATLAS = tex('builds_atlas', 1); BUILDS_ATLAS.wrapS = BUILDS_ATLAS.wrapT = THREE.ClampToEdgeWrapping;
  BUILDS_RIG = JSON.parse(TEX.builds_rig); BUILDS_PARTS = buildsReadMesh();
}
function buildsReadMesh() {
  const s = atob(TEX.builds_mesh.slice(TEX.builds_mesh.indexOf(',') + 1)), a = new Uint8Array(s.length); for (let i = 0; i < s.length; i++) a[i] = s.charCodeAt(i);
  const dv = new DataView(a.buffer), n = dv.getUint32(4, true), out = {}, Q = BUILDS_RIG.posq; let o = 8;
  for (let k = 0; k < n; k++) {
    let name = ''; for (let i = 0; i < 8; i++) if (a[o + i]) name += String.fromCharCode(a[o + i]); o += 8;
    const nv = dv.getUint32(o, true), nt = dv.getUint32(o + 4, true), Qg = (BUILDS_RIG.posqG && BUILDS_RIG.posqG[name]) || Q; o += 8;
    const pos = new Float32Array(nv * 3), uv = new Float32Array(nv * 2), idx = new Uint16Array(nt * 3);
    for (let i = 0; i < nv * 3; i++, o += 2) pos[i] = dv.getInt16(o, true) / Qg;   // windmill pieces: 1 mm steps (it is 22 m tall)
    for (let i = 0; i < nv * 2; i++, o += 2) uv[i] = dv.getUint16(o, true) / 65535;
    for (let i = 0; i < nt * 3; i++, o += 2) idx[i] = dv.getUint16(o, true);
    const col = new Uint8Array(nv * 3).fill(255);
    if (BUILDS_FX.includes(name)) { for (let i = 0; i < nv; i++) col[i * 3] = col[i * 3 + 1] = col[i * 3 + 2] = a[o + i]; o += nv; }   // flame brightness per vertex
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
    g.setAttribute('color', new THREE.BufferAttribute(col, 3, true));   // flame brightness; also lets "Show triangles" find these meshes
    g.setIndex(new THREE.BufferAttribute(idx, 1)); g.computeVertexNormals(); g.computeBoundingSphere();
    out[name] = { geo: g, tris: nt, pos };
  }
  return out;
}
const buildsTris = names => names.reduce((s, n) => s + BUILDS_PARTS[n].tris, 0);
// Pip's baked look (art shading kept, uLit of the scene light, dithered fade) + hit flash + glow from the atlas alpha (255 = none, 55 = full).
function makeBuildsMat(opt = {}) {
  const m = new THREE.MeshLambertMaterial({ map: BUILDS_ATLAS, flatShading: true });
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
  m.customProgramCacheKey = () => 'buildsBake';
  return m;
}
// additive light (the torch's flames): colour = the swatch read from the drawn fire, times the per-vertex brightness, times uAmt
function makeBuildsFxMat(amt = 1) {
  const m = new THREE.MeshBasicMaterial({ map: BUILDS_ATLAS, vertexColors: true, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide, fog: false });
  m.userData.u = { uFade: { value: 1 }, uAmt: { value: amt } };
  m.onBeforeCompile = sh => {
    Object.assign(sh.uniforms, m.userData.u);
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', '#include <common>\nuniform float uFade, uAmt;')
      .replace('#include <opaque_fragment>', 'outgoingLight *= uAmt * uFade; diffuseColor.a = 1.;\n#include <opaque_fragment>');
  };
  m.customProgramCacheKey = () => 'buildsFx';
  return m;
}
function buildsCommon(root, mats, fx = []) {
  Object.assign(root.userData, {
    setFade: v => { for (const m of mats.concat(fx)) m.userData.u.uFade.value = v; },
    setFlash: v => { for (const m of mats) m.userData.u.uFlash.value = Math.max(0, Math.min(1, v)); } });
}
/* ---------------- Fence ---------------- */
function makeFence(opt = {}) {
  buildsInit();
  const R = BUILDS_RIG, P = BUILDS_PARTS, root = new THREE.Group(), mat = makeBuildsMat();
  const postL = new THREE.Mesh(P.fpostL.geo, mat), postR = new THREE.Mesh(P.fpostR.geo, mat), rails = new THREE.Mesh(P.frails.geo, mat);
  root.add(postL, rails); if (!opt.open) root.add(postR);
  const setSpan = s => { postL.position.x = -s / 2; postR.position.x = s / 2; rails.scale.x = s / R.fence.drawnSpan; root.userData.span = s; };
  root.userData = { postL, postR, rails, mat, tris: P.fpostL.tris + P.frails.tris + (opt.open ? 0 : P.fpostR.tris), pieces: opt.open ? 2 : 3,
    setSpan, anim: () => {}, play: () => {} };
  buildsCommon(root, [mat]); setSpan(opt.span ?? R.fence.span);
  return root;
}
/* ---------------- Signpost ---------------- */
function makeSignpost() {
  buildsInit();
  const P = BUILDS_PARTS, root = new THREE.Group(), mat = makeBuildsMat();
  root.add(new THREE.Mesh(P.sign.geo, mat));
  root.userData = { mat, tris: P.sign.tris, pieces: 1, anim: () => {}, play: () => {} };
  buildsCommon(root, [mat]); return root;
}
/* ---------------- Bounce Mushroom ---------------- */
// cap squash at time a (s) after the bounce: a quick squash (80 ms), then a damped spring back with a wobble, done by 0.5 s
function buildsBounce(a) {
  if (a < 0 || a >= .5) return 1;
  if (a < .08) { const x = a / .08; return 1 - .36 * Math.sin(x * Math.PI / 2); }
  const t = a - .08; return 1 - .36 * Math.exp(-7.5 * t) * Math.cos(2 * Math.PI * 3.1 * t) * Math.max(0, 1 - Math.max(0, (a - .42) / .08));
}
function makeBounceMushroom() {
  buildsInit();
  const R = BUILDS_RIG, P = BUILDS_PARTS, root = new THREE.Group(), mat = makeBuildsMat();
  root.add(new THREE.Mesh(P.mstem.geo, mat));
  const capPivot = new THREE.Group(); capPivot.position.y = R.capY; root.add(capPivot); capPivot.add(new THREE.Mesh(P.mcap.geo, mat));
  root.userData = { capPivot, mat, actT: -1, bouncing: false, tris: P.mstem.tris + P.mcap.tris, pieces: 2,
    anim: (m, t, moving, dt) => {
      const u = root.userData, Q = u.pose; let a;
      if (Q && Q.act === 'bounce') a = Q.at; else if (u.actT >= 0) { u.actT += dt; a = u.actT; if (a >= .5) { u.actT = -1; u.bouncing = false; } } else a = -1;
      const sy = buildsBounce(a), sx = 1 / Math.sqrt(sy); capPivot.scale.set(sx, sy, sx);
    },
    play: name => { if (name === 'bounce') { root.userData.actT = 0; root.userData.bouncing = true; } } };
  buildsCommon(root, [mat]); return root;
}
/* ---------------- Torch ---------------- */
function makeTorch() {
  buildsInit();
  const R = BUILDS_RIG, P = BUILDS_PARTS, root = new THREE.Group(), mat = makeBuildsMat({ glow: 1, tint: [.6, .3, .02] });
  root.add(new THREE.Mesh(P.torch.geo, mat));
  const fmat = makeBuildsFxMat(1), g = P.tflame.geo.clone(); g.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, 1.7, 0), .8);
  const flame = new THREE.Mesh(g, fmat); flame.renderOrder = 3; root.add(flame);
  root.userData = { mat, fmat, flame, base: P.tflame.pos.slice(), tris: P.torch.tris + P.tflame.tris, pieces: 2,
    anim: (m, t, moving, dt) => buildsAnimTorch(root, t), play: () => {} };
  buildsCommon(root, [mat], [fmat]); buildsAnimTorch(root, 0); return root;
}
function buildsAnimTorch(root, t) {
  const u = root.userData, Q = u.pose, tt = Q && Q.t !== undefined ? Q.t : t, still = Q && Q.still, F = BUILDS_RIG.flames;
  const pa = u.flame.geometry.attributes.position.array, B = u.base;
  F.forEach((f, i) => {   // each tongue: the base ring stays, the waist and tip stretch and sway on their own rhythm
    const ph = i * 1.7, h = still ? 1 : 1 + .13 * Math.sin(tt * 9.1 + ph) + .07 * Math.sin(tt * 17.3 + ph * 2.3),
      sx = still ? 0 : .045 * Math.sin(tt * 5.3 + ph) + .02 * Math.sin(tt * 13.1 + ph), sz = still ? 0 : .035 * Math.cos(tt * 4.7 + ph * 1.3);
    for (let k = 4; k < 9; k++) { const o = (f.o + k) * 3, w = k === 8 ? 1 : .5;
      pa[o] = f.base[0] + (B[o] - f.base[0]) * (k === 8 ? 1 : 1) + sx * w; pa[o + 1] = f.base[1] + (B[o + 1] - f.base[1]) * h; pa[o + 2] = B[o + 2] + sz * w; }
  });
  u.flame.geometry.attributes.position.needsUpdate = true;
  const fl = still ? 1 : .88 + .08 * Math.sin(tt * 11.3) + .05 * Math.sin(tt * 23.7 + 1);
  u.fmat.userData.u.uAmt.value = .8 * fl; u.mat.userData.u.uGlow.value = .7 + .5 * (fl - .8);
}
/* ---------------- Windmill ---------------- */
// 4x its first size (22 m to the finial), baked into the mesh. Pieces: mill (tower, roof, door, windows, ivy, rocks, the balcony),
// mhub (hub + windshaft), msail0..3 (each sail, in its own frame: arm along +y from the hub axis, sail plane x-y, front +z) and
// mboard0..3 (the level boards). Hierarchy: root > sails (hub group, turns) > sail pivot k (its angle on the hub) > board pivot k (the
// pin on the sail's front face, out along the arm). anim() counter-rotates every board pivot so its world turn about the hub axis is
// 0: the boards stay level like Ferris-wheel seats at every sail angle, and sit wholly in front of the sails, hub and shaft.
// userData.boards[k] = { part: board pivot k, y, w, d, x, z }: the board top, a box in that board pivot's own always-level frame.
// userData.floor = { y, r, rIn }: the balcony deck, a ring between rIn (the tower wall) and r (inside the rail).
function makeWindmill() {
  buildsInit();
  const R = BUILDS_RIG, M = R.mill, P = BUILDS_PARTS, root = new THREE.Group(), mat = makeBuildsMat({ glow: .55, tint: [.45, .25, .02] });
  root.add(new THREE.Mesh(P.mill.geo, mat));
  const sails = new THREE.Group(); sails.position.set(...R.hub); root.add(sails); sails.add(new THREE.Mesh(P.mhub.geo, mat));
  const parts = { sails }, B = M.board, boards = [], sailPivots = [], boardPivots = [];
  for (let k = 0; k < 4; k++) {
    const piv = new THREE.Group(); piv.rotation.z = -M.gameAng[k]; sails.add(piv); piv.add(new THREE.Mesh(P['msail' + k].geo, mat));
    const bp = new THREE.Group(); bp.position.set(...M.pin); piv.add(bp); bp.add(new THREE.Mesh(P['mboard' + k].geo, mat));
    parts['sail' + k] = piv; parts['board' + k] = bp; sailPivots.push(piv); boardPivots.push(bp);
    boards.push({ part: bp, y: B.y, w: B.w, d: B.d, x: B.x, z: B.z });
  }
  const level = () => { for (let k = 0; k < 4; k++) boardPivots[k].rotation.z = -(sails.rotation.z + sailPivots[k].rotation.z); };
  root.userData = { sails, parts, boards, floor: { y: M.floor.y, r: M.floor.r, rIn: M.floor.rIn }, mat, sailSpeed: .35, sailAng: 0,
    tris: buildsTris(['mill', 'mhub', 'msail0', 'msail1', 'msail2', 'msail3', 'mboard0', 'mboard1', 'mboard2', 'mboard3']), pieces: 10,
    anim: (m, t, moving, dt) => {
      const u = root.userData, Q = u.pose, tt = Q && Q.t !== undefined ? Q.t : t;
      if (Q && Q.sail !== undefined) u.sailAng = Q.sail; else u.sailAng += (dt || 0) * u.sailSpeed;
      sails.rotation.z = u.sailAng; level();   // turns anticlockwise as seen from the front (the right-hand sails rise); boards stay level
      u.mat.userData.u.uGlow.value = Q && Q.still ? .55 : .5 + .06 * Math.sin(tt * 1.3) + .03 * Math.sin(tt * 4.1 + 2);   // a soft, slow lamp flicker
    },
    play: () => {} };
  level(); buildsCommon(root, [mat]); return root;
}
const BUILDS_LIST = [
  { key: 'fence', label: 'Fence', make: makeFence, get tris() { buildsInit(); return buildsTris(['fpostL', 'fpostR', 'frails']); }, acts: [],
    note: 'Fitted to your fence drawing, sculpted dense, painted from the art and baked onto this game model. Posts sit on the section ends, so sections placed every 1.6 units share their posts.' },
  { key: 'signpost', label: 'Signpost', make: makeSignpost, get tris() { buildsInit(); return BUILDS_PARTS.sign.tris; }, acts: [],
    note: 'Fitted to your signpost drawing, painted from the art and baked onto this game model. The board\'s back is its front mirrored.' },
  { key: 'bounceMushroom', label: 'Bounce Mushroom', make: makeBounceMushroom, get tris() { buildsInit(); return buildsTris(['mstem', 'mcap']); }, acts: ['bounce'],
    note: 'Fitted to your stemmed mushroom (sheet B), painted from the art; each cream spot is its own raised patch, placed once. Bounce squashes the cap and springs it back.' },
  { key: 'torch', label: 'Torch', make: makeTorch, get tris() { buildsInit(); return buildsTris(['torch', 'tflame']); }, acts: [],
    note: 'Fitted to your torch drawing, painted from the art. The flames are their own glowing tongues in the drawn fire colours, flickering.' },
  { key: 'windmill', label: 'Windmill', make: makeWindmill, get tris() { buildsInit(); return buildsTris(['mill', 'mhub', 'msail0', 'msail1', 'msail2', 'msail3', 'mboard0', 'mboard1', 'mboard2', 'mboard3']); }, acts: [],
    note: 'Fitted to your windmill drawing, sculpted dense, painted from the art and baked onto this game model. The sails turn slowly; the lit windows glow. 22 m tall. Each sail carries a level board Pip can ride (it stays flat like a Ferris-wheel seat), and a balcony rings the tower on the timber band (not in the drawing: plain timber painted from the drawn band and sails).' }
];
