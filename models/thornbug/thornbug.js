/* ======================= THORNBUG v2: a 2.1-million-triangle sculpt fitted to the thornbug turnaround, painted from the art,
   baked onto this ~1,400-triangle game model and one atlas (nearest filtering). Paste after makeThornbug() in app.js.
   Needs: THREE, TEX (window.__TEX with thornbug_atlas, thornbug_mesh, thornbug_rig), tex(key). Feet at y=0, faces +z.
   Pieces: body (shell, belly, 15 spikes), head (with mandibles), and per leg a hip (knob + upper leg) and a shin.
   L/R in names = the bug's own left (+x) / right. Moves: idle, walk (tripod gait), play('lunge'), play('hurt'); setFlash(0..1). ======================= */
let THORNBUG_ATLAS = null, THORNBUG_PARTS = null, THORNBUG_RIG = null;
function thornbugInit() {
  if (THORNBUG_PARTS) return;
  THORNBUG_ATLAS = tex('thornbug_atlas', 1); THORNBUG_ATLAS.wrapS = THORNBUG_ATLAS.wrapT = THREE.ClampToEdgeWrapping;
  THORNBUG_RIG = JSON.parse(TEX.thornbug_rig); THORNBUG_PARTS = thornbugReadMesh();
}
function thornbugReadMesh() {
  const s = atob(TEX.thornbug_mesh.slice(TEX.thornbug_mesh.indexOf(',') + 1)), a = new Uint8Array(s.length); for (let i = 0; i < s.length; i++) a[i] = s.charCodeAt(i);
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
// same look as Pip's baked material (art shading kept, 30% scene light, dithered fade), plus a hit-flash tint; one per bug so flashes stay separate
function makeThornbugMat() {
  const m = new THREE.MeshLambertMaterial({ map: THORNBUG_ATLAS, flatShading: true });
  m.userData.u = { uFade: { value: 1 }, uLit: { value: .3 }, uFlash: { value: 0 } };
  m.onBeforeCompile = sh => {
    Object.assign(sh.uniforms, m.userData.u);
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', `#include <common>
uniform float uFade, uLit, uFlash;
float bay(vec2 p){ ivec2 q = ivec2(mod(p, 4.0)); int i = q.x + q.y * 4;
  float m[16] = float[16](0.,8.,2.,10.,12.,4.,14.,6.,3.,11.,1.,9.,15.,7.,13.,5.); return (m[i] + .5) / 16.; }`)
      .replace('#include <map_fragment>', `#include <map_fragment>
if (uFade < .999 && bay(gl_FragCoord.xy) > uFade) discard;`)
      .replace('#include <opaque_fragment>', 'outgoingLight = mix(diffuseColor.rgb, outgoingLight, uLit);\noutgoingLight = mix(outgoingLight, vec3(1., .38, .16), uFlash * .6);\n#include <opaque_fragment>');
  };
  m.customProgramCacheKey = () => 'thornbugBake';
  return m;
}
const THORNBUG_TRIPOD = { hipL0: 0, hipR1: 0, hipL2: 0, hipR0: Math.PI, hipL1: Math.PI, hipR2: Math.PI };
function makeThornbug2() {
  thornbugInit();
  const root = new THREE.Group(), rig = new THREE.Group(); root.add(rig);
  const mat = makeThornbugMat(), PV = THORNBUG_RIG.pivots, PAR = THORNBUG_RIG.parent, J = {};
  let tris = 0, pieces = 0;
  // every joint sits at its measured pivot; its baked mesh is stored relative to that pivot
  const make = name => {
    if (J[name]) return J[name];
    const par = PAR[name] ? make(PAR[name]) : rig, pp = PAR[name] ? PV[PAR[name]] : [0, 0, 0], p = PV[name];
    const g = new THREE.Group(); g.position.set(p[0] - pp[0], p[1] - pp[1], p[2] - pp[2]); g.userData.rest = g.position.clone(); par.add(g); J[name] = g;
    const part = THORNBUG_PARTS[name]; if (part) { g.add(new THREE.Mesh(part.geo, mat)); tris += part.tris; pieces++; }
    return g;
  };
  for (const n of Object.keys(PV)) make(n);
  const legs = [];
  for (const n of Object.keys(THORNBUG_TRIPOD)) {
    const h = PV[n], k = PV['shin' + n.slice(3)], out = new THREE.Vector3(k[0] - h[0], 0, k[2] - h[2]).normalize();
    legs.push({ hip: J[n], shin: J['shin' + n.slice(3)], phase: THORNBUG_TRIPOD[n], sx: Math.sign(h[0]), lift: new THREE.Vector3().crossVectors(out, new THREE.Vector3(0, 1, 0)).normalize(), seed: legs.length * 1.7 });
  }
  root.userData = { J, parts: J, rig, legs, mat, tris, pieces, anim: animThornbug2, act: null, actT: 0, walkT: 0, blend: 0,
    play: name => { const u = root.userData; if (THORNBUG_ACTS[name]) { u.act = name; u.actT = 0; } },
    setFlash: v => { mat.userData.u.uFlash.value = Math.max(0, Math.min(1, v)); } };
  return root;
}
// one-shot moves: keyframes over channels (rig slide z/y, body pitch bx, head pitch hx, all-legs lift ll, front-legs bend fl, shake sh)
const THORNBUG_ACTS = {
  lunge: { dur: .62, keys: [[0, {}], [.16, { z: -.14, y: .04, bx: -.14, hx: -.2, fl: -.15 }], [.3, { z: .78, y: .02, bx: .2, hx: .38, fl: .35, ll: .1 }], [.4, { z: .72, bx: .17, hx: .3, fl: .3 }], [.62, {}]] },
  hurt: { dur: .46, keys: [[0, {}], [.07, { z: -.3, y: .1, bx: -.3, hx: -.28, ll: .3, sh: 1 }], [.22, { z: -.2, y: .03, bx: -.15, hx: -.12, ll: .12, sh: .5 }], [.46, {}]] }
};
const _tbQ = new THREE.Quaternion(), _tbQ2 = new THREE.Quaternion(), _tbUp = new THREE.Vector3(0, 1, 0);
function animThornbug2(m, t, moving, dt) {
  const u = m.userData, J = u.J, P = u.pose;          // u.pose = test hook { walk, blend, act, at }
  u.blend = THREE.MathUtils.lerp(u.blend, moving ? 1 : 0, Math.min(1, dt * 6));
  u.walkT += dt * Math.PI * 2 * 2.2 * u.blend;         // gait phase only runs while walking, so feet don't skate as it stops
  const k = P ? P.blend : u.blend, w = P ? P.walk : u.walkT, idle = (1 - k) * (P && P.rest ? 0 : 1);   // pose.rest = the sculpted pose
  // one-shot move channels
  const ch = { z: 0, y: 0, bx: 0, hx: 0, ll: 0, fl: 0, sh: 0 };
  const actName = P && P.act ? P.act : u.act;
  if (actName) {
    const A = THORNBUG_ACTS[actName]; u.actT += dt; const at = P && P.act ? P.at : u.actT;
    if (!(P && P.act) && at >= A.dur) u.act = null;
    else {
      let i = 0; while (i < A.keys.length - 2 && at > A.keys[i + 1][0]) i++;
      const [t0, p0] = A.keys[i], [t1, p1] = A.keys[i + 1], s = THREE.MathUtils.clamp((at - t0) / (t1 - t0), 0, 1), e = s * s * (3 - 2 * s);
      for (const c in ch) ch[c] = (p0[c] || 0) + ((p1[c] || 0) - (p0[c] || 0)) * e;
    }
  }
  const gait = k * (1 - Math.min(1, Math.abs(ch.z) * 1.5));      // a lunge or recoil overrides the walk
  for (const L of u.legs) {
    const ph = w + L.phase, swing = -L.sx * Math.sin(ph) * .32 * gait;
    const lift = Math.max(0, Math.cos(ph)) * .42 * gait + Math.sin(t * 1.9 + L.seed) * .02 * idle + ch.ll + (L.hip.userData.rest.z > .2 ? ch.fl : 0);
    _tbQ.setFromAxisAngle(_tbUp, swing); _tbQ2.setFromAxisAngle(L.lift, lift); L.hip.quaternion.copy(_tbQ).multiply(_tbQ2);
    L.shin.quaternion.setFromAxisAngle(L.lift, -lift * .7);        // keep the shin near vertical as the leg lifts
  }
  const br = Math.sin(t * 2.1);
  J.body.position.y = J.body.userData.rest.y + Math.abs(Math.sin(w)) * .03 * gait + br * .012 * idle;
  J.body.rotation.set(ch.bx + Math.sin(w * 2) * .015 * gait, 0, Math.sin(w) * .03 * gait + Math.sin(t * 55) * .07 * ch.sh);
  J.head.rotation.set(ch.hx + Math.sin(t * (k > .5 ? 4.4 : 2.3)) * .05 * (k + idle), Math.sin(t * .8) * .1 * idle * (1 - ch.sh), 0);
  u.rig.position.set(0, ch.y, ch.z);
}
