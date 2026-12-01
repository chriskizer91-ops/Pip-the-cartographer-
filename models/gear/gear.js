/* ======================= GEAR: Clover Blade (Pip's sword) + Star Compass (findable item) ======================= */
/* Both sculpted dense (sword 1.74 M triangles, compass 1.69 M), painted straight from the user's sheets (refs/batch1/blade_a_clover_guard.png,
   refs/batch4/star_compass_a.png), then baked onto these small game meshes with ONE shared atlas (nearest filtering).
   The atlas alpha is a glow mask (the blade's green edge, the compass needle); uGlow lights those texels.
   Needs: THREE, window.__TEX (keys gear_atlas, gear_mesh, gear_rig), tex(key).
   makeCloverBlade(): origin = centre of the grip, blade along +y, flat facing +z, 0.925 long - a drop-in for makeSword():
     const sword = makeCloverBlade(); sword.rotation.set(1.0, 0, 0); sword.scale.setScalar(1.3); J.handL.add(sword);
     The green edge glows with a soft pulse on its own (no anim call needed); play('glint') = a quick bright flash along the edge (e.g. on a hit).
   makeStarCompass({ open = true }): origin = centre of the case, standing upright, face toward +z, ~0.6 across.
     Three rigid parts: case, lid (hinged at the top), needle. play('open') / play('close') swing the lid; while open the
     needle glows and slowly turns (with a little settle wobble). The scene adds the pickup spin and bob. */
let GEAR_ATLAS = null, GEAR_PARTS = null, GEAR_RIG = null;
const GEAR_LID_OPEN = 2.51;            // lid angle when open (radians, 0 = shut), fitted to the open drawing
function gearRig() { if (!GEAR_RIG) GEAR_RIG = JSON.parse(window.__TEX.gear_rig); return GEAR_RIG; }
function gearInit() {
  if (GEAR_PARTS) return;
  GEAR_ATLAS = tex('gear_atlas', 1); GEAR_ATLAS.wrapS = GEAR_ATLAS.wrapT = THREE.ClampToEdgeWrapping;
  gearRig(); GEAR_PARTS = gearReadMesh();
}
function gearReadMesh() {
  const T = window.__TEX, s = atob(T.gear_mesh.slice(T.gear_mesh.indexOf(',') + 1)), a = new Uint8Array(s.length); for (let i = 0; i < s.length; i++) a[i] = s.charCodeAt(i);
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
// Pip's baked look (art shading kept, 30% scene light, dithered fade) + hit-flash tint + glow from the atlas alpha mask.
function makeGearBakeMat(key) {
  const m = new THREE.MeshLambertMaterial({ map: GEAR_ATLAS, flatShading: true });
  m.userData.u = { uFade: { value: 1 }, uLit: { value: .3 }, uFlash: { value: 0 }, uGlow: { value: 0 } };
  m.onBeforeCompile = sh => {
    Object.assign(sh.uniforms, m.userData.u);
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', `#include <common>
uniform float uFade, uLit, uFlash, uGlow;
float bay(vec2 p){ ivec2 q = ivec2(mod(p, 4.0)); int i = q.x + q.y * 4;
  float m[16] = float[16](0.,8.,2.,10.,12.,4.,14.,6.,3.,11.,1.,9.,15.,7.,13.,5.); return (m[i] + .5) / 16.; }`)
      .replace('#include <map_fragment>', `#include <map_fragment>
float gm = clamp((1. - diffuseColor.a) / .784, 0., 1.); diffuseColor.a = 1.;
if (uFade < .999 && bay(gl_FragCoord.xy) > uFade) discard;`)
      .replace('#include <opaque_fragment>', `outgoingLight = mix(diffuseColor.rgb, outgoingLight, uLit);
outgoingLight += (diffuseColor.rgb * .9 + vec3(.12, .1, .02)) * gm * uGlow;
outgoingLight = mix(outgoingLight, vec3(1., .42, .3), uFlash * .6);
#include <opaque_fragment>`);
  };
  m.customProgramCacheKey = () => 'gearBake';
  return m;
}
function makeCloverBlade() {
  gearInit();
  const root = new THREE.Group(), mat = makeGearBakeMat(), part = GEAR_PARTS.sword, mesh = new THREE.Mesh(part.geo, mat);
  root.add(mesh);
  // the edge glow runs by itself (so the sword glows in Pip's hand without any extra call): a soft pulse, plus the glint after play('glint')
  let glintAt = -1e9;
  mesh.onBeforeRender = () => { const t = performance.now() / 1000, g = Math.max(0, 1 - (t - glintAt) * 2.6);
    mat.userData.u.uGlow.value = .42 + .1 * Math.sin(t * 2.3) + g * 1.2; };
  mat.userData.u.uGlow.value = .42;
  root.userData = {
    tris: part.tris, pieces: 1, mat,
    anim() {},                                   // nothing to move: the glow pulse is driven in onBeforeRender
    play(name) { if (name === 'glint') glintAt = performance.now() / 1000; },
    setFlash(v) { mat.userData.u.uFlash.value = Math.max(0, Math.min(1, v)); }
  };
  return root;
}
function makeStarCompass({ open = true } = {}) {
  gearInit();
  const root = new THREE.Group(), mat = makeGearBakeMat(), PV = gearRig().pivots, J = {};
  let tris = 0;
  for (const n of ['case', 'lid', 'needle']) {
    const g = new THREE.Group(), p = PV[n]; g.position.set(p[0], p[1], p[2]); root.add(g); J[n] = g;
    g.add(new THREE.Mesh(GEAR_PARTS[n].geo, mat)); tris += GEAR_PARTS[n].tris;
  }
  root.userData = {
    J, parts: J, mat, tris, pieces: 3, open: open ? 1 : 0, want: open ? 1 : 0, lidV: 0, spin: 0, spinV: 0, needle: 0,
    anim: animStarCompass,
    play(name) { const u = root.userData; if (name === 'open') { u.want = 1; u.spinV += 2.2; } else if (name === 'close') u.want = 0; },
    setFlash(v) { mat.userData.u.uFlash.value = Math.max(0, Math.min(1, v)); }
  };
  animStarCompass(root, 0, false, 0);
  return root;
}
/* anim(root, t, moving, dt): the lid swings toward its target on a damped spring (a small bounce at the end of the swing), the needle
   glows and drifts round while open, and settles with a little wobble. userData.freeze = true holds the current pose (test hook);
   userData.lidOverride / needleOverride set them directly. */
function animStarCompass(m, t, moving, dt) {
  const u = m.userData, J = u.J; dt = Math.min(dt || 0, .05);
  if (!u.freeze) {
    u.lidV += ((u.want - u.open) * 95 - u.lidV * 13) * dt; u.open += u.lidV * dt;
    if (u.want === 0 && u.open < 0) { u.open = 0; u.lidV = Math.abs(u.lidV) * .25; }       // the lid knocks shut
    u.open = Math.min(1.06, u.open);
    const o = THREE.MathUtils.clamp(u.open, 0, 1);
    // needle: a slow steady turn while open, plus a sprung wobble that every open kicks off
    u.spinV += (-u.spin * 30 - u.spinV * 3.5) * dt; u.spin += u.spinV * dt;
    u.needle += dt * .45 * o;
  }
  const o = THREE.MathUtils.clamp(u.open, 0, 1);
  J.lid.rotation.x = -(u.lidOverride ?? Math.max(0, u.open) * GEAR_LID_OPEN);
  J.needle.rotation.z = u.needleOverride ?? (u.needle + u.spin * .35);
  const tw = Math.sin(t * 3.1) * .5 + Math.sin(t * 7.7 + 1) * .25;
  u.mat.userData.u.uGlow.value = u.glowOverride ?? (o * o * (.6 + .12 * tw));
}
const GEAR_LIST = [
  { key: 'cloverBlade', label: 'Clover Blade', make: makeCloverBlade, get tris() { return gearRig().sword; } },
  { key: 'starCompass', label: 'Star Compass', make: makeStarCompass, get tris() { return gearRig().compass; } }
];
