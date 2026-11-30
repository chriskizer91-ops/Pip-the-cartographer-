/* ======================= ROOTBACK: mini-boss. A ~1.5-million-triangle sculpt fitted to the two-view rootback sheet (3/4 front + side),
   painted from the art, baked onto this ~4,850-triangle game model and one atlas (nearest filtering). Paste after the Thornbug code in app.js.
   Needs: THREE, TEX (window.__TEX with rootback_atlas, rootback_mesh, rootback_rig), tex(key). Feet at y=0, faces +z,
   ~4.2 units to the shell top, ~8 to the tree top, ~7 long (shell). Pieces: body (shell, plastron, tail, boulders, mushrooms, sprigs),
   head (head + neck), tree (trunk, branches, leaf canopy, acorns), legFL / legFR / legBL / legBR (pillar + toenails).
   L/R = the creature's own left (+x) / right.
   Moves: idle, slow heavy walk (moving = true; diagonal pairs FL+BR / FR+BL), play('stomp') (rears its front up, slams down with a small
   body shake; at the slam it calls root.userData.onStomp(root) if set, so the scene can shake the screen), play('retreat') (head pulls
   into the shell and stays), play('emerge') (head comes back out), play('hurt') (head flinches, tree canopy sways); setFlash(0..1).
   root.userData.headIn: 0 = out, 1 = in.
   ======================= */
let ROOTBACK_ATLAS = null, ROOTBACK_PARTS = null, ROOTBACK_RIG = null;
function rootbackInit() {
  if (ROOTBACK_PARTS) return;
  ROOTBACK_ATLAS = tex('rootback_atlas', 1); ROOTBACK_ATLAS.wrapS = ROOTBACK_ATLAS.wrapT = THREE.ClampToEdgeWrapping;
  ROOTBACK_RIG = JSON.parse(TEX.rootback_rig); ROOTBACK_PARTS = rootbackReadMesh();
}
function rootbackReadMesh() {
  const s = atob(TEX.rootback_mesh.slice(TEX.rootback_mesh.indexOf(',') + 1)), a = new Uint8Array(s.length); for (let i = 0; i < s.length; i++) a[i] = s.charCodeAt(i);
  const dv = new DataView(a.buffer), n = dv.getUint32(4, true), out = {}; let o = 8;
  for (let k = 0; k < n; k++) {
    let name = ''; for (let i = 0; i < 8; i++) if (a[o + i]) name += String.fromCharCode(a[o + i]); o += 8;
    const nv = dv.getUint32(o, true), nt = dv.getUint32(o + 4, true); o += 8;
    const pos = new Float32Array(nv * 3), uv = new Float32Array(nv * 2), idx = new Uint16Array(nt * 3);
    for (let i = 0; i < nv * 3; i++, o += 2) pos[i] = dv.getInt16(o, true) / 4096;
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
// Pip's baked look (art shading kept, 30% scene light, dithered fade) plus a hit-flash tint
function makeRootbackMat() {
  const m = new THREE.MeshLambertMaterial({ map: ROOTBACK_ATLAS, flatShading: true });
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
  m.customProgramCacheKey = () => 'rootbackBake';
  return m;
}
function makeRootback() {
  rootbackInit();
  const root = new THREE.Group(), rig = new THREE.Group(); root.add(rig);
  const mat = makeRootbackMat(), PV = ROOTBACK_RIG.pivots, J = {};
  const PAR = { head: 'body', tree: 'body' };          // legs stand on the ground (children of the rig, not of the bobbing body)
  let tris = 0, pieces = 0;
  const make = name => {
    if (J[name]) return J[name];
    const par = PAR[name] ? make(PAR[name]) : rig, pp = PAR[name] ? PV[PAR[name]] : [0, 0, 0], p = PV[name];
    const g = new THREE.Group(); g.position.set(p[0] - pp[0], p[1] - pp[1], p[2] - pp[2]); g.userData.rest = g.position.clone(); par.add(g); J[name] = g;
    const part = ROOTBACK_PARTS[name]; if (part) { g.add(new THREE.Mesh(part.geo, mat)); tris += part.tris; pieces++; }
    return g;
  };
  for (const n of Object.keys(PV)) make(n);
  root.userData = { J, parts: J, rig, mat, tris, pieces, anim: animRootback, act: null, actT: 0, walkT: 0, blend: 0, headIn: 0, headWant: 0, onStomp: null,
    play: name => { const u = root.userData;
      if (name === 'retreat') u.headWant = 1; else if (name === 'emerge') u.headWant = 0;
      else if (ROOTBACK_ACTS[name]) { u.act = name; u.actT = 0; u.slammed = false; } },
    setFlash: v => { mat.userData.u.uFlash.value = Math.max(0, Math.min(1, v)); } };
  return root;
}
// one-shot moves: keyframes over channels (rear = front lifted (rad), fl = front feet lifted, sh = body shake, sq = slam squash,
// hz = head pulled back, hp = head pitch, ts = tree sway (rad), tw = tree sway sideways)
const ROOTBACK_ACTS = {
  stomp: { dur: 1.25, slam: .7, keys: [[0, {}], [.42, { rear: .15, fl: 1, hp: -.12, ts: -.04 }], [.6, { rear: .17, fl: 1.05, hp: -.15, ts: -.05 }], [.7, { rear: -.012, fl: 0, sq: 1, sh: 1, ts: .07, hp: .08 }],
    [.82, { sq: .3, sh: .6, ts: -.05, tw: .03 }], [.98, { sh: .2, ts: .025, tw: -.015 }], [1.25, {}]] },
  hurt: { dur: .95, keys: [[0, {}], [.08, { hz: -.45, hp: -.3, sh: .7, ts: .09, tw: .05 }], [.25, { hz: -.3, hp: -.18, sh: .3, ts: -.07, tw: -.04 }], [.45, { hz: -.1, ts: .045, tw: .02 }], [.68, { ts: -.02 }], [.95, {}]] }
};
const _rbE = s => s * s * (3 - 2 * s);
function animRootback(m, t, moving, dt) {
  const u = m.userData, J = u.J, P = u.pose;        // u.pose = test hook { walk, blend, act, at, headIn, rest }
  u.blend = THREE.MathUtils.lerp(u.blend, moving ? 1 : 0, Math.min(1, dt * 3));
  u.walkT += dt * Math.PI * 2 * .55 * u.blend;      // a slow plod: one full cycle (two heavy steps) every 1.8 s
  u.headIn += THREE.MathUtils.clamp(u.headWant - u.headIn, -dt / .45, dt / .45);
  const k = P ? (P.blend || 0) : u.blend, w = P ? (P.walk || 0) : u.walkT, idle = (1 - k) * (P && P.rest ? 0 : 1);
  const hin = _rbE(P && P.headIn !== undefined ? P.headIn : u.headIn);
  const ch = { rear: 0, fl: 0, sh: 0, sq: 0, hz: 0, hp: 0, ts: 0, tw: 0 };
  const actName = P && P.act ? P.act : u.act;
  if (actName) {
    const A = ROOTBACK_ACTS[actName]; u.actT += dt; const at = P && P.act ? P.at : u.actT;
    if (A.slam && !u.slammed && at >= A.slam && !(P && P.act)) { u.slammed = true; if (u.onStomp) u.onStomp(m); }
    if (!(P && P.act) && at >= A.dur) u.act = null;
    else {
      let i = 0; while (i < A.keys.length - 2 && at > A.keys[i + 1][0]) i++;
      const [t0, p0] = A.keys[i], [t1, p1] = A.keys[i + 1], s = _rbE(THREE.MathUtils.clamp((at - t0) / (t1 - t0), 0, 1));
      for (const q in ch) ch[q] = (p0[q] || 0) + ((p1[q] || 0) - (p0[q] || 0)) * s;
    }
  }
  const shake = Math.sin(t * 55) * .035 * ch.sh, shake2 = Math.cos(t * 47) * .025 * ch.sh;
  // ---- body: a heavy two-beat bob and roll from the diagonal pairs; breathing; rearing pivots about the hind feet (2.2 units back)
  const step = Math.cos(w * 2), roll = Math.sin(w) * .022 * k;
  const PVb = ROOTBACK_RIG.pivots.body, back = 2.2;
  J.body.position.set(shake2, PVb[1] - (step * .5 + .5) * .06 * k + Math.sin(t * 1.3) * .012 * idle + back * Math.sin(ch.rear) - ch.sq * .07, back * (1 - Math.cos(ch.rear)) * 0);
  J.body.rotation.set(-ch.rear + Math.sin(w * 2) * .008 * k, Math.sin(w) * .02 * k, roll + shake);
  J.body.scale.set(1 + ch.sq * .025, 1 - ch.sq * .04 + Math.sin(t * 1.3) * .004 * idle, 1 + ch.sq * .025);
  // ---- legs: diagonal pairs swing about the hip and lift; in a stomp the front pair rises with the shell and slams down
  const front = 2 * back * Math.sin(ch.rear);
  for (const [n, ph, isF] of [['legFL', 0, true], ['legBR', 0, false], ['legFR', Math.PI, true], ['legBL', Math.PI, false]]) {
    const f = J[n], r = f.userData.rest, a = w + ph;
    const lift = Math.max(0, Math.sin(a)) * .3 * k + (isF ? front * .75 + ch.fl * .1 : 0);
    f.position.set(r.x, r.y + lift, r.z + (isF ? Math.sin(ch.rear) * .3 : 0));
    f.rotation.set(-Math.cos(a) * .2 * k - (isF ? ch.rear * .8 : 0), 0, 0);
  }
  // ---- head: idle nod, walk sway, flinch; retreat slides it back into the shell (and a little down)
  const H = J.head, hr = H.userData.rest;
  H.position.set(hr.x, hr.y - .25 * hin + Math.sin(t * 1.3 + .6) * .02 * idle, hr.z - 1.75 * hin + ch.hz + Math.cos(w * 2) * .04 * k);
  H.rotation.set(ch.hp + Math.sin(t * .9) * .03 * idle + .06 * hin, Math.sin(w) * .06 * k + Math.sin(t * .5) * .05 * idle * (1 - hin), shake * 1.5);
  H.scale.setScalar(1 - .08 * hin);
  // ---- tree: gentle idle sway, a lag behind the walk, swings in a hurt or after a slam (rotates about the trunk's foot)
  J.tree.rotation.set(ch.ts + Math.sin(t * .8) * .012 * idle - Math.sin(w * 2 - .6) * .012 * k, 0, ch.tw + Math.sin(t * .63 + 1) * .01 * idle + Math.sin(w - .8) * .02 * k);
  u.rig.position.set(0, 0, 0);
}
