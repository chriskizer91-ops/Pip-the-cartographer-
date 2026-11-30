/* ======================= BRAMBLE: friendly badger shopkeeper (NPC) ======================= */
/* A 2.1-million-triangle sculpt fitted to the bramble turnaround (refs/batch5, sheet A), painted from the art, baked onto this
   ~4,900-triangle game model and ONE atlas (nearest filtering). Rigid parts: body (torso, apron, pockets, book, pen, pouch, tail),
   head (with ears and spectacles), armL / armR, legL / legR, the backpack (pots, scrolls, jar, herbs, buckles), and the lantern
   hanging from it (its glass is a separate piece that glows). L/R = Bramble's own left (+x) / right.
   Needs: THREE, TEX / window.__TEX (keys bramble_atlas, bramble_mesh, bramble_rig), tex(key). Feet at y=0, faces +z, ~2.9 units
   to the top of the head, ~3.6 to the pot knob.
   Moves: idle (breathing, small sway, an occasional look-around), walk (anim moving=true: a waddle, the pack bounces), and
   root.userData.play(name): 'wave' (right paw raised in greeting), 'talk' (head nods + a small paw gesture, loops until
   play('idle') / play('stop')), 'nod'. setFlash(0..1) tints it for the hit flash. */
let BRAMBLE_ATLAS = null, BRAMBLE_PARTS = null, BRAMBLE_RIG = null;
function brambleInit() {
  if (BRAMBLE_PARTS) return;
  BRAMBLE_ATLAS = tex('bramble_atlas', 1); BRAMBLE_ATLAS.wrapS = BRAMBLE_ATLAS.wrapT = THREE.ClampToEdgeWrapping;
  BRAMBLE_RIG = JSON.parse(window.__TEX.bramble_rig); BRAMBLE_PARTS = brambleReadMesh();
}
function brambleReadMesh() {
  const T = window.__TEX, s = atob(T.bramble_mesh.slice(T.bramble_mesh.indexOf(',') + 1)), a = new Uint8Array(s.length); for (let i = 0; i < s.length; i++) a[i] = s.charCodeAt(i);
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
// Pip's baked look (art shading kept, 30% scene light, dithered fade) plus the hit-flash tint; glow = the lantern glass (unlit, a soft flicker)
function makeBrambleBakeMat(glow) {
  const m = new THREE.MeshLambertMaterial({ map: BRAMBLE_ATLAS, flatShading: true });
  m.userData.u = { uFade: { value: 1 }, uLit: { value: glow ? 0 : .3 }, uFlash: { value: 0 }, uGlow: { value: glow ? 1.25 : 1 } };
  m.onBeforeCompile = sh => {
    Object.assign(sh.uniforms, m.userData.u);
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', `#include <common>
uniform float uFade, uLit, uFlash, uGlow;
float bay(vec2 p){ ivec2 q = ivec2(mod(p, 4.0)); int i = q.x + q.y * 4;
  float m[16] = float[16](0.,8.,2.,10.,12.,4.,14.,6.,3.,11.,1.,9.,15.,7.,13.,5.); return (m[i] + .5) / 16.; }`)
      .replace('#include <map_fragment>', `#include <map_fragment>
if (uFade < .999 && bay(gl_FragCoord.xy) > uFade) discard;`)
      .replace('#include <opaque_fragment>', 'outgoingLight = mix(diffuseColor.rgb, outgoingLight, uLit) * uGlow;\noutgoingLight = mix(outgoingLight, vec3(1., .42, .3), uFlash * .6);\n#include <opaque_fragment>');
  };
  m.customProgramCacheKey = () => glow ? 'brambleGlow' : 'brambleBake';
  if (glow) m.fog = false;
  return m;
}
function makeBramble() {
  brambleInit();
  const root = new THREE.Group(), rig = new THREE.Group(); root.add(rig);
  const PV = BRAMBLE_RIG.pivots, PAR = BRAMBLE_RIG.parent, mat = makeBrambleBakeMat(false), glow = makeBrambleBakeMat(true), J = {};
  let tris = 0, pieces = 0;
  const make = name => {
    if (J[name]) return J[name];
    const par = PAR[name] ? make(PAR[name]) : rig, pp = PAR[name] ? PV[PAR[name]] : [0, 0, 0], p = PV[name];
    const g = new THREE.Group(); g.position.set(p[0] - pp[0], p[1] - pp[1], p[2] - pp[2]); g.userData.rest = g.position.clone(); par.add(g); J[name] = g;
    const part = BRAMBLE_PARTS[name]; if (part) { g.add(new THREE.Mesh(part.geo, name === 'lglass' ? glow : mat)); tris += part.tris; pieces++; }
    return g;
  };
  for (const n of Object.keys(PV)) make(n);
  root.userData = {
    J, parts: J, rig, mat, glow, tris, pieces, anim: animBramble, act: null, actT: 0, loop: 'idle', blend: 0, walkT: 0,
    lookT: 3, look: 0, lookTo: 0, swing: 0, swingV: 0,
    setFlash(v) { const f = Math.max(0, Math.min(1, v)); mat.userData.u.uFlash.value = f; glow.userData.u.uFlash.value = f; },
    play(name) {
      const u = root.userData;
      if (name === 'talk') u.loop = 'talk';
      else if (name === 'idle' || name === 'stop') { u.loop = 'idle'; if (u.act) u.act = null; }
      else if (BRAMBLE_ACTS[name]) { u.act = name; u.actT = 0; }
    }
  };
  return root;
}
// one-shot moves (keyframes over named channels; any channel left out is 0): wave = right paw up and waving, nod = two head nods
const BRAMBLE_ACTS = {
  wave: { dur: 2.2, keys: [[0, {}], [.35, { rz: -2.45, rx: -.5, hz: .08, bz: .04 }], [.6, { rz: -1.95, rx: -.5, hz: .11, bz: .05 }], [.85, { rz: -2.5, rx: -.5, hz: .07, bz: .04 }],
    [1.1, { rz: -1.95, rx: -.5, hz: .11, bz: .05 }], [1.35, { rz: -2.5, rx: -.5, hz: .07, bz: .04 }], [1.6, { rz: -2.0, rx: -.5, hz: .1, bz: .05 }], [1.85, { rz: -2.3, rx: -.45, hz: .06, bz: .03 }], [2.2, {}]] },
  nod: { dur: .95, keys: [[0, {}], [.18, { hx: .32 }], [.36, { hx: -.04 }], [.56, { hx: .26 }], [.75, { hx: -.02 }], [.95, {}]] }
};
const _brambleE = s => s * s * (3 - 2 * s);
/* anim(root, t, moving, dt): idle, waddle walk, the one-shots above, the talk loop. userData.bindPose = true freezes the sculpted pose. */
function animBramble(m, t, moving, dt) {
  const u = m.userData, J = u.J, cl = x => Math.min(1, Math.max(0, x));
  const k = u.blend = THREE.MathUtils.lerp(u.blend, moving ? 1 : 0, Math.min(1, dt * 6)), id = 1 - k;
  u.walkT += dt * 6.2 * k;                                  // a slow, heavy waddle: about one step every 0.5 s
  const w = u.walkT, s = Math.sin(w), c = Math.cos(w), br = Math.sin(t * 1.9);
  // occasional look-around while idle: every few seconds pick a new glance (left, right or ahead)
  u.lookT -= dt; if (u.lookT < 0) { u.lookT = 2.5 + Math.random() * 3.5; u.lookTo = [0, .5, -.5, 0, .3][Math.floor(Math.random() * 5)]; }
  u.look += (u.lookTo * id * (u.loop === 'talk' ? .3 : 1) - u.look) * Math.min(1, dt * 3);
  const ch = { rz: 0, rx: 0, hx: 0, hz: 0, bz: 0 };
  if (u.act) {
    const A = BRAMBLE_ACTS[u.act]; if (!u.freeze) u.actT += dt; const at = u.actT;
    if (at >= A.dur) u.act = null;
    else {
      let i = 0; while (i < A.keys.length - 2 && at > A.keys[i + 1][0]) i++;
      const [t0, p0] = A.keys[i], [t1, p1] = A.keys[i + 1], e = _brambleE(cl((at - t0) / (t1 - t0)));
      for (const q in ch) ch[q] = (p0[q] || 0) + ((p1[q] || 0) - (p0[q] || 0)) * e;
    }
  }
  // talk loop: small irregular nods and a left-paw gesture (palm forward, a little up-and-down)
  const tk = u.talk = THREE.MathUtils.lerp(u.talk || 0, u.loop === 'talk' ? 1 : 0, Math.min(1, dt * 5));
  const tn = Math.sin(t * 7.3) * .5 + Math.sin(t * 4.1 + 1) * .5;
  let bodyRx = .03 * k, bodyRz = s * .085 * k + Math.sin(t * 1.1) * .018 * id + ch.bz, bodyY = Math.abs(c) * .05 * k + br * .006 * id, bodyS = 1 + br * .012 * id;
  let headRx = .03 * br * id + ch.hx + tk * (.07 * tn + .03), headRy = u.look + tk * .1 * Math.sin(t * 1.3), headRz = -s * .05 * k + ch.hz + Math.sin(t * .9) * .02 * id;
  let armL = [-s * .35 * k + br * .03 * id - tk * (1.05 + .22 * Math.sin(t * 5.1)), 0, .06 * k + tk * (.3 + .1 * Math.sin(t * 3.3))];
  let armR = [s * .35 * k + br * .03 * id + ch.rx, 0, -.06 * k + ch.rz];
  let legL = [s * .42 * k, 0, 0], legR = [-s * .42 * k, 0, 0];
  // the pack rides the back with a little lag: it bounces on every step, the lantern swings on its peg
  let packY = -Math.abs(Math.sin(w - .5)) * .045 * k + br * .004 * id, packRx = Math.cos(2 * w - .6) * .05 * k, packRz = Math.sin(w - .4) * .03 * k;
  const drive = -bodyRz * 2.2 - packRz * 2 + Math.sin(t * 1.7) * .015;
  u.swingV += ((drive - u.swing) * 28 - u.swingV * 3.2) * dt; u.swing += u.swingV * dt;
  let lanRz = u.swing, lanRx = Math.sin(2 * w) * .12 * k + Math.sin(t * 1.3) * .02;
  if (u.bindPose) { bodyRx = bodyRz = bodyY = headRx = headRy = headRz = packY = packRx = packRz = lanRz = lanRx = 0; bodyS = 1; armL = [0, 0, 0]; armR = [0, 0, 0]; legL = [0, 0, 0]; legR = [0, 0, 0]; }
  J.body.position.set(0, J.body.userData.rest.y + bodyY, 0); J.body.rotation.set(bodyRx, 0, bodyRz); J.body.scale.set(1 + (bodyS - 1) * .5, bodyS, 1 + (bodyS - 1) * .5);
  J.head.rotation.set(headRx, headRy, headRz);
  J.armL.rotation.set(...armL); J.armR.rotation.set(...armR);
  J.legL.rotation.set(...legL); J.legR.rotation.set(...legR);
  // feet stay planted: the lifted leg is the one swinging forward
  J.legL.position.y = J.legL.userData.rest.y + Math.max(0, s) * .05 * k; J.legR.position.y = J.legR.userData.rest.y + Math.max(0, -s) * .05 * k;
  const pr = J.pack.userData.rest; J.pack.position.set(pr.x, pr.y + packY, pr.z); J.pack.rotation.set(packRx, 0, packRz);
  J.lantern.rotation.set(lanRx, 0, lanRz);
  u.glow.userData.u.uGlow.value = 1.22 + .05 * Math.sin(t * 9.1) * Math.sin(t * 3.7);
}
