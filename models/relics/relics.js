/* ======================= RELICS: Glowcap Lantern + Thistle Shield (items for Pip). Each is a faceted game shape fitted to its sheet,
   sculpted dense (1.0 million triangles for the pair), painted from the art and baked back onto these game shapes and ONE shared atlas
   (nearest filtering). The atlas alpha is a glow mask (the lantern's mushroom, stem, glass and moss); a swatch strip under the atlas holds
   the teal glow-circle colours read from the lantern sheet's third drawing. Paste after the other model code in app.js.
   Needs: THREE, TEX (window.__TEX with relics_atlas, relics_mesh, relics_rig), tex(key). Both face +z.
   makeGlowcapLantern(): origin at the top of the handle loop (hang it from a paw there); it hangs down to y = -0.70 (feet).
     anim = the mushroom and glass glow with a gentle pulse, a slight hanging sway. play('reveal') = the glow flares bright and settles
     (about 1.6 s). Optional ground ring: userData.showRing(true / false), userData.ring is the mesh (it sits at the feet, y = -0.70;
     set userData.ring.position.y to put it on the ground below a carried lantern; it does not sway with the lantern).
   makeThistleShield(): origin at the centre of the arm loop on the back, front (thistle) toward +z; 0.75 units across thorn tip to tip.
     play('block') = a quick shudder back along -z with a gold-white flash (about 0.4 s). No idle motion of its own.
   setFlash(0..1) = hit tint (same as the creatures). Pickup spin and bob are left to the scene. ======================= */
let RELICS_ATLAS = null, RELICS_PARTS = null, RELICS_RIG = null;
function relicsInit() {
  if (RELICS_PARTS) return;
  RELICS_ATLAS = tex('relics_atlas', 1); RELICS_ATLAS.wrapS = RELICS_ATLAS.wrapT = THREE.ClampToEdgeWrapping;
  RELICS_RIG = JSON.parse(TEX.relics_rig); RELICS_PARTS = relicsReadMesh();
}
function relicsReadMesh() {
  const s = atob(TEX.relics_mesh.slice(TEX.relics_mesh.indexOf(',') + 1)), a = new Uint8Array(s.length); for (let i = 0; i < s.length; i++) a[i] = s.charCodeAt(i);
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
    const col = new Uint8Array(nv * 3).fill(255);
    if (name === 'lring') { for (let i = 0; i < nv; i++) col[i * 3] = col[i * 3 + 1] = col[i * 3 + 2] = a[o + i]; o += nv; }   // ring brightness per vertex
    g.setAttribute('color', new THREE.BufferAttribute(col, 3, true));   // also lets "Show triangles" find these meshes
    g.setIndex(new THREE.BufferAttribute(idx, 1)); g.computeVertexNormals(); g.computeBoundingSphere();
    out[name] = { geo: g, tris: nt };
  }
  return out;
}
const relicsTris = key => { const T = JSON.parse(TEX.relics_rig).tris; return key === 'lantern' ? T.lbody + T.lleaf + T.lglow + T.lglass : T.sbody; };
// Pip's baked look (art shading kept, uLit of the scene light, dithered fade) + hit flash + glow from the atlas alpha (255 = none, 55 = full).
// uGlow scales the glow, uTint is its colour; uSpark adds a gold-white flash (the shield's block). opt.double = both sides,
// opt.clear = see-through (the lantern glass, opacity = opt.clear; its far panels, seen from inside, opt.backOp times as solid), opt.lit = scene light share.
function makeRelicsMat(opt = {}) {
  const m = new THREE.MeshLambertMaterial({ map: RELICS_ATLAS, flatShading: true, side: opt.double ? THREE.DoubleSide : THREE.FrontSide,
    transparent: !!opt.clear, opacity: opt.clear ? opt.clear : 1, depthWrite: !opt.clear });
  m.userData.u = { uFade: { value: 1 }, uLit: { value: opt.lit ?? .3 }, uFlash: { value: 0 }, uGlow: { value: opt.glow ?? 0 }, uSpark: { value: 0 }, uBackOp: { value: opt.backOp ?? 1 },
    uTint: { value: new THREE.Color(...(opt.tint || [.05, .45, .38])) } };
  m.onBeforeCompile = sh => {
    Object.assign(sh.uniforms, m.userData.u);
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', `#include <common>
uniform float uFade, uLit, uFlash, uGlow, uSpark, uBackOp; uniform vec3 uTint;
float bay(vec2 p){ ivec2 q = ivec2(mod(p, 4.0)); int i = q.x + q.y * 4;
  float m[16] = float[16](0.,8.,2.,10.,12.,4.,14.,6.,3.,11.,1.,9.,15.,7.,13.,5.); return (m[i] + .5) / 16.; }`)
      .replace('#include <map_fragment>', `#include <map_fragment>
float gm = clamp((1. - sampledDiffuseColor.a) / .784, 0., 1.); diffuseColor.a = gl_FrontFacing ? opacity : opacity * uBackOp;
if (uFade < .999 && bay(gl_FragCoord.xy) > uFade) discard;`)
      .replace('#include <opaque_fragment>', `outgoingLight = mix(diffuseColor.rgb, outgoingLight, uLit);
outgoingLight += (diffuseColor.rgb * 1.1 + uTint) * gm * uGlow;
outgoingLight += vec3(1., .86, .5) * uSpark * .22;
outgoingLight = mix(outgoingLight, vec3(1., .38, .16), uFlash * .6);
#include <opaque_fragment>`);
  };
  m.customProgramCacheKey = () => 'relicsBake' + (opt.double ? 'D' : '') + (opt.clear ? 'C' : '');
  return m;
}
// the ground ring: additive, colour = the glow circle's colours from the art (swatches), brightness fades to 0 at the rim
function makeRelicsRingMat() {
  const m = new THREE.MeshBasicMaterial({ map: RELICS_ATLAS, vertexColors: true, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, fog: false });
  m.userData.u = { uFade: { value: 1 }, uRing: { value: .6 } };
  m.onBeforeCompile = sh => {
    Object.assign(sh.uniforms, m.userData.u);
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', '#include <common>\nuniform float uFade, uRing;')
      .replace('#include <opaque_fragment>', 'outgoingLight *= uRing * uFade; diffuseColor.a = 1.;\n#include <opaque_fragment>');
  };
  m.customProgramCacheKey = () => 'relicsRing';
  return m;
}
/* ---------------- Glowcap Lantern ---------------- */
function makeGlowcapLantern() {
  relicsInit();
  const root = new THREE.Group(), body = new THREE.Group(); root.add(body);
  const P = RELICS_PARTS, mat = makeRelicsMat(), leafMat = makeRelicsMat({ double: true }),
    glowMat = makeRelicsMat({ glow: 1, lit: .15 }), glassMat = makeRelicsMat({ double: true, clear: .34, backOp: 2.4, glow: .45, lit: .25 }), ringMat = makeRelicsRingMat();
  body.add(new THREE.Mesh(P.lbody.geo, mat)); body.add(new THREE.Mesh(P.lleaf.geo, leafMat)); body.add(new THREE.Mesh(P.lglow.geo, glowMat));
  const glass = new THREE.Mesh(P.lglass.geo, glassMat); glass.renderOrder = 2; body.add(glass);
  const ring = new THREE.Mesh(P.lring.geo, ringMat); ring.renderOrder = 3; ring.visible = false; root.add(ring);
  const mats = [mat, leafMat, glowMat, glassMat];
  root.userData = { body, ring, mats, glowMat, glassMat, ringMat, act: null, actT: 0,
    tris: relicsTris('lantern'), ringTris: P.lring.tris, pieces: 4,      // ringTris: the optional ground ring, drawn only while shown
    anim: (m, t, moving, dt) => relicsAnimLantern(root, t, dt),
    play: name => { if (name === 'reveal') { const u = root.userData; u.act = 'reveal'; u.actT = 0; } },
    showRing: on => { ring.visible = !!on; },
    setFade: v => { for (const x of [...mats, ringMat]) x.userData.u.uFade.value = v; },
    setFlash: v => { for (const x of mats) x.userData.u.uFlash.value = Math.max(0, Math.min(1, v)); } };
  return root;
}
function relicsAnimLantern(root, t, dt) {
  const u = root.userData, P = u.pose;                    // u.pose = test hook { t, act, at, still }
  const tt = P && P.t !== undefined ? P.t : t, still = P && P.still;
  // reveal: quick rise, short hold, slow settle
  let k = 0; const act = P && P.act ? P.act : u.act;
  if (act === 'reveal') {
    let at; if (P && P.act) at = P.at; else { u.actT += dt; at = u.actT; if (at > 1.6) u.act = null; }
    k = Math.min(1, at / .15) * (at < .45 ? 1 : Math.max(0, 1 - (at - .45) / 1.15) ** 1.5);
  }
  const pulse = still ? 0 : Math.sin(tt * 2.2) * .5 + Math.sin(tt * 5.3 + 1.3) * .12;
  u.glowMat.userData.u.uGlow.value = .85 + .22 * pulse + 1.5 * k;
  u.glassMat.userData.u.uGlow.value = .45 + .12 * pulse + 3.2 * k;           // the glass fills with teal light
  u.glassMat.userData.u.uTint.value.setRGB(.05 - .05 * k, .45 + .3 * k, .38 + .2 * k);
  if (!u.glassMat.userData.keep) u.glassMat.opacity = .34 + .4 * k;
  u.ringMat.userData.u.uRing.value = .55 + .08 * pulse + .75 * k;
  const s = 1 + .3 * k; u.ring.scale.set(s, 1, s);
  // a slight hanging sway about the handle top
  u.body.rotation.set(still ? 0 : Math.sin(tt * 1.1 + .4) * .025, 0, still ? 0 : Math.sin(tt * 1.3) * .035);
}
/* ---------------- Thistle Shield ---------------- */
function makeThistleShield() {
  relicsInit();
  const root = new THREE.Group(), body = new THREE.Group(); root.add(body);
  const mat = makeRelicsMat(); body.add(new THREE.Mesh(RELICS_PARTS.sbody.geo, mat));
  root.userData = { body, mat, act: null, actT: 0,
    tris: relicsTris('shield'), pieces: 1,
    anim: (m, t, moving, dt) => relicsAnimShield(root, t, dt),
    play: name => { if (name === 'block') { const u = root.userData; u.act = 'block'; u.actT = 0; } },
    setFade: v => { mat.userData.u.uFade.value = v; },
    setFlash: v => { mat.userData.u.uFlash.value = Math.max(0, Math.min(1, v)); } };
  return root;
}
function relicsAnimShield(root, t, dt) {
  const u = root.userData, P = u.pose;                    // u.pose = test hook { act, at }
  let at = -1; const act = P && P.act ? P.act : u.act;
  if (act === 'block') { if (P && P.act) at = P.at; else { u.actT += dt; at = u.actT; if (at > .42) u.act = null; } }
  if (at < 0) { u.body.position.set(0, 0, 0); u.body.rotation.set(0, 0, 0); u.mat.userData.u.uSpark.value = 0; return; }
  // knocked back fast, then shudders out: a decaying shake about x and y, flash peaking on impact
  const push = at < .05 ? at / .05 : Math.exp(-(at - .05) * 9), shake = Math.exp(-at * 7) * Math.sin(at * 70);
  u.body.position.set(shake * .008, 0, -.05 * push);
  u.body.rotation.set(-.12 * push + .05 * shake, .06 * Math.exp(-at * 7) * Math.sin(at * 55 + 1), .03 * shake);
  u.mat.userData.u.uSpark.value = Math.max(0, at < .04 ? at / .04 : Math.exp(-(at - .04) * 14));
}
const RELICS_LIST = [
  { key: 'glowcapLantern', label: 'Glowcap Lantern', make: makeGlowcapLantern, get tris() { return relicsTris('lantern'); }, acts: ['reveal'] },
  { key: 'thistleShield', label: 'Thistle Shield', make: makeThistleShield, get tris() { return relicsTris('shield'); }, acts: ['block'] }
];
