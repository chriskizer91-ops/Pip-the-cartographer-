/* ======================= GLIMMERWING: a 1.8-million-triangle sculpt fitted to the glimmerwing sheet (B), painted from the art,
   baked onto this ~1,250-triangle game model and one atlas (nearest filtering). Paste after the Thornbug code in app.js.
   Needs: THREE, TEX (window.__TEX with glimmerwing_atlas, glimmerwing_mesh, glimmerwing_rig), tex(key). Root origin at ground level, faces +z.
   Pieces: body (fur, collar ruff, fur shards, feet), antL / antR (stalk + leaflet fan), and four rigid wings wUL wUR (upper) wLL wLR (lower).
   L/R = the creature's own left (+x) / right. Wings are stored spread (as in the sheet's bottom view); the rig also holds the fitted folded pose.
   Moves: idle = hover (feet ~.3 above the ground, body bob + wing beats), moving = flee (fast hard flutter, leaning forward),
   play('flash') = wings snap open and the eye-spots glow, play('hurt'); setFlash(0..1) = hit tint. ======================= */
let GLIMMERWING_ATLAS = null, GLIMMERWING_PARTS = null, GLIMMERWING_RIG = null;
function glimmerwingInit() {
  if (GLIMMERWING_PARTS) return;
  GLIMMERWING_ATLAS = tex('glimmerwing_atlas', 1); GLIMMERWING_ATLAS.wrapS = GLIMMERWING_ATLAS.wrapT = THREE.ClampToEdgeWrapping;
  GLIMMERWING_RIG = JSON.parse(TEX.glimmerwing_rig); GLIMMERWING_PARTS = glimmerwingReadMesh();
}
function glimmerwingReadMesh() {
  const s = atob(TEX.glimmerwing_mesh.slice(TEX.glimmerwing_mesh.indexOf(',') + 1)), a = new Uint8Array(s.length); for (let i = 0; i < s.length; i++) a[i] = s.charCodeAt(i);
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
// Pip's baked look (art shading kept, 30% scene light, dithered fade) + hit-flash tint + eye-spot glow.
// The atlas alpha holds the eye-spot mask (255 = none, 55 = full core); uGlow lights those texels up.
function makeGlimmerwingMat() {
  const m = new THREE.MeshLambertMaterial({ map: GLIMMERWING_ATLAS, flatShading: true });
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
outgoingLight += (diffuseColor.rgb * 1.3 + vec3(.55, .45, .1)) * gm * uGlow;
outgoingLight = mix(outgoingLight, vec3(1., .38, .16), uFlash * .6);
#include <opaque_fragment>`);
  };
  m.customProgramCacheKey = () => 'glimmerwingBake';
  return m;
}
function makeGlimmerwing() {
  glimmerwingInit();
  const root = new THREE.Group(), rig = new THREE.Group(); root.add(rig);
  const mat = makeGlimmerwingMat(), RG = GLIMMERWING_RIG, PV = RG.pivots, PAR = RG.parent, J = {};
  let tris = 0, pieces = 0;
  const make = name => {
    if (J[name]) return J[name];
    const par = PAR[name] ? make(PAR[name]) : rig, pp = PAR[name] ? PV[PAR[name]] : [0, 0, 0], p = PV[name];
    const g = new THREE.Group(); g.position.set(p[0] - pp[0], p[1] - pp[1], p[2] - pp[2]); g.userData.rest = g.position.clone(); par.add(g); J[name] = g;
    const part = GLIMMERWING_PARTS[name]; if (part) { g.add(new THREE.Mesh(part.geo, mat)); tris += part.tris; pieces++; }
    return g;
  };
  for (const n of Object.keys(PV)) make(n);
  // each wing: spread transform (identity at its hinge) and the fitted folded transform, both relative to the body pivot
  const bp = new THREE.Vector3(...PV.body), wings = [];
  for (const n of ['wUL', 'wUR', 'wLL', 'wLR']) {
    const F = RG.fold[n];
    wings.push({ g: J[n], up: n[1] === 'U', sx: n[2] === 'L' ? 1 : -1, sp: J[n].position.clone(),
      fp: new THREE.Vector3(...F.p).sub(bp), fq: new THREE.Quaternion(F.q[0], F.q[1], F.q[2], F.q[3]), fs: F.s });
  }
  root.userData = { J, parts: J, rig, wings, mat, tris, pieces, anim: animGlimmerwing, act: null, actT: 0, flapT: 0, blend: 0, open: .9,
    play: name => { const u = root.userData; if (GLIMMERWING_ACTS[name]) { u.act = name; u.actT = 0; } },
    alert: () => root.userData.play('flash'),
    setFlash: v => { mat.userData.u.uFlash.value = Math.max(0, Math.min(1, v)); } };
  return root;
}
// one-shot moves: keyframes over channels (open = wing spread 0..1 override weight ow, glow, rig slide z/y, body pitch bx, shake sh, flap freeze fz)
const GLIMMERWING_ACTS = {
  flash: { dur: .95, keys: [[0, {}], [.08, { ow: 1, open: 1, fz: 1, glow: 1, y: .08, bx: -.12 }], [.5, { ow: 1, open: 1, fz: .8, glow: .85, y: .06, bx: -.08 }], [.95, {}]] },
  hurt: { dur: .5, keys: [[0, {}], [.07, { ow: 1, open: .25, z: -.32, y: -.1, bx: -.35, sh: 1, fz: 1 }], [.25, { ow: .6, open: .4, z: -.22, y: -.05, bx: -.18, sh: .4, fz: .5 }], [.5, {}]] }
};
const _gwQ = new THREE.Quaternion(), _gwQ2 = new THREE.Quaternion(), _gwI = new THREE.Quaternion(), _gwZ = new THREE.Vector3(0, 0, 1), _gwY = new THREE.Vector3(0, 1, 0);
function animGlimmerwing(m, t, moving, dt) {
  const u = m.userData, J = u.J, P = u.pose;          // u.pose = test hook { t, blend, act, at, rest (folded on the ground), spread (wings as drawn) }
  u.blend = THREE.MathUtils.lerp(u.blend, moving ? 1 : 0, Math.min(1, dt * 5));
  const k = P ? (P.blend || 0) : u.blend;              // 0 = hover, 1 = flee
  const hz = 3.2 + 4.2 * k; u.flapT += dt * Math.PI * 2 * hz;
  const ph = P && P.t !== undefined ? P.t * Math.PI * 2 * hz : u.flapT, tt = P && P.t !== undefined ? P.t : t;
  const ch = { ow: 0, open: 0, glow: 0, z: 0, y: 0, bx: 0, sh: 0, fz: 0 };
  const actName = P && P.act ? P.act : u.act;
  if (actName) {
    const A = GLIMMERWING_ACTS[actName]; u.actT += dt; const at = P && P.act ? P.at : u.actT;
    if (!(P && P.act) && at >= A.dur) u.act = null;
    else {
      let i = 0; while (i < A.keys.length - 2 && at > A.keys[i + 1][0]) i++;
      const [t0, p0] = A.keys[i], [t1, p1] = A.keys[i + 1], s = THREE.MathUtils.clamp((at - t0) / (t1 - t0), 0, 1), e = s * s * (3 - 2 * s);
      for (const c in ch) ch[c] = (p0[c] || 0) + ((p1[c] || 0) - (p0[c] || 0)) * e;
    }
  }
  const still = P && (P.rest || P.spread);
  // wings: open amount (folded 0 .. spread 1), beat angle about each hinge's forward axis
  const open0 = still ? (P.spread ? 1 : 0) : .82 + .1 * k, open = THREE.MathUtils.lerp(open0, ch.open, ch.ow);
  const amp = still ? 0 : (.55 + .3 * k) * (1 - ch.fz), beat = Math.sin(ph);
  for (const W of u.wings) {
    const a = (W.up ? beat : Math.sin(ph - .55) * 1.15) * amp + (still ? 0 : .08 + ch.fz * .12);
    W.g.position.lerpVectors(W.fp, W.sp, open);
    W.g.quaternion.slerpQuaternions(W.fq, _gwI, open); _gwQ.setFromAxisAngle(_gwZ, a * W.sx * open);
    _gwQ2.setFromAxisAngle(_gwY, -W.sx * (W.up ? .12 : .2) * beat * amp * open);   // a little sweep with each beat
    W.g.quaternion.multiply(_gwQ2).multiply(_gwQ); W.g.scale.setScalar(THREE.MathUtils.lerp(W.fs, 1, open));
  }
  // body: hover height and bob (up on the down-stroke), lean forward when fleeing, shake when hurt
  const hover = still ? 0 : .3, bob = still ? 0 : -Math.cos(ph) * (.035 + .015 * k) + Math.sin(tt * 1.3) * .02;
  u.rig.position.set(0, hover + bob + ch.y, ch.z + Math.sin(tt * .9) * .03 * (still ? 0 : 1 - k));
  J.body.rotation.set((still ? 0 : .28 * k + Math.sin(tt * 1.7) * .03) + ch.bx, Math.sin(tt * 55) * .08 * ch.sh, Math.sin(tt * .7) * .04 * (still ? 0 : 1) + Math.sin(tt * 61) * .06 * ch.sh);
  // antennae: sway in the hover, swept back in the flee, perked forward in the flash
  for (const [n, s] of [['antL', 1], ['antR', -1]]) {
    const g = J[n]; if (!g) continue;
    g.rotation.set(still ? 0 : -.35 * k + Math.sin(tt * 2.3 + s) * .06 + Math.cos(ph) * .03 + ch.glow * .2, 0, still ? 0 : s * (Math.sin(tt * 1.9 + s * .7) * .05 - .1 * k));
  }
  u.mat.userData.u.uGlow.value = still && !(P && P.act) ? 0 : ch.glow;
}
