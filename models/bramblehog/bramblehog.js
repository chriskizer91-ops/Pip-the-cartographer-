/* ======================= BRAMBLEHOG: a 2.4-million-triangle sculpt fitted to the bramblehog turnaround (sheet A), painted from the art,
   baked onto this ~1,500-triangle game model and one atlas (nearest filtering). Paste after the Thornbug code in app.js.
   Needs: THREE, TEX (window.__TEX with bramblehog_atlas, bramblehog_mesh, bramblehog_rig), tex(key). Feet at y=0, faces +z, ~1.5 units tall.
   Pieces: body (vine coat with face and belly, snout, thorns, leaves), fistL / fistR, footL / footR (leg + foot block), and the
   separate curled ball (its own thorns and leaves). L/R = the creature's own left (+x) / right.
   Moves: idle, trot (moving = true), play('telegraph') (crouch, shiver, paw the ground), play('curl') (tucks into the ball over 0.35 s),
   play('roll') (curls if needed, then the ball spins forward at userData.rollSpeed units/s; the scene moves the root),
   play('uncurl') (back to standing over 0.35 s), play('hurt'); setFlash(0..1). userData.state: 'stand' | 'curl' | 'ball' | 'uncurl'.
   ======================= */
let BRAMBLEHOG_ATLAS = null, BRAMBLEHOG_PARTS = null, BRAMBLEHOG_RIG = null;
function bramblehogInit() {
  if (BRAMBLEHOG_PARTS) return;
  BRAMBLEHOG_ATLAS = tex('bramblehog_atlas', 1); BRAMBLEHOG_ATLAS.wrapS = BRAMBLEHOG_ATLAS.wrapT = THREE.ClampToEdgeWrapping;
  BRAMBLEHOG_RIG = JSON.parse(TEX.bramblehog_rig); BRAMBLEHOG_PARTS = bramblehogReadMesh();
}
function bramblehogReadMesh() {
  const s = atob(TEX.bramblehog_mesh.slice(TEX.bramblehog_mesh.indexOf(',') + 1)), a = new Uint8Array(s.length); for (let i = 0; i < s.length; i++) a[i] = s.charCodeAt(i);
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
// Pip's baked look (art shading kept, 30% scene light, dithered fade) plus a hit-flash tint. Two per creature: the standing body and
// the ball fade separately (dither) while it curls and uncurls.
function makeBramblehogMat() {
  const m = new THREE.MeshLambertMaterial({ map: BRAMBLEHOG_ATLAS, flatShading: true });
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
  m.customProgramCacheKey = () => 'bramblehogBake';
  return m;
}
function makeBramblehog() {
  bramblehogInit();
  const root = new THREE.Group(), rig = new THREE.Group(); root.add(rig);
  const matB = makeBramblehogMat(), matL = makeBramblehogMat(), PV = BRAMBLEHOG_RIG.pivots, J = {};
  // fists hang off the body; the feet stand on the ground (children of the rig, not of the bobbing body)
  const PAR = { fistL: 'body', fistR: 'body' };
  let tris = 0, pieces = 0;
  const make = name => {
    if (J[name]) return J[name];
    const par = PAR[name] ? make(PAR[name]) : rig, pp = PAR[name] ? PV[PAR[name]] : [0, 0, 0], p = PV[name];
    const g = new THREE.Group(); g.position.set(p[0] - pp[0], p[1] - pp[1], p[2] - pp[2]); g.userData.rest = g.position.clone(); par.add(g); J[name] = g;
    const part = BRAMBLEHOG_PARTS[name]; if (part) { g.add(new THREE.Mesh(part.geo, name === 'ball' ? matL : matB)); tris += part.tris; pieces++; }
    return g;
  };
  for (const n of Object.keys(PV)) make(n);
  J.ball.visible = false; matL.userData.u.uFade.value = 0;
  root.userData = { J, parts: J, rig, matB, matL, tris, pieces, anim: animBramblehog, state: 'stand', c: 0, rolling: false, rollSpeed: 7,
    act: null, actT: 0, walkT: 0, blend: 0, spin: 0,
    play: name => { const u = root.userData;
      if (name === 'curl' || name === 'roll') { if (u.state === 'stand' || u.state === 'uncurl') u.state = 'curl'; if (name === 'roll') u.rolling = true; }
      else if (name === 'uncurl') { if (u.state !== 'stand') u.state = 'uncurl'; u.rolling = false; }
      else if (BRAMBLEHOG_ACTS[name]) { u.act = name; u.actT = 0; } },
    setFlash: v => { const f = Math.max(0, Math.min(1, v)); matB.userData.u.uFlash.value = f; matL.userData.u.uFlash.value = f; } };
  return root;
}
// one-shot moves: keyframes over channels (body slide z / drop y, body pitch bx, roll bz, shake sh, fists up fu, paw pw, body squash sy, ball squash sq)
const BRAMBLEHOG_ACTS = {
  telegraph: { dur: .7, keys: [[0, {}], [.12, { y: -.1, bx: .3, fu: .6, sy: .1 }], [.25, { y: -.11, bx: .34, fu: .65, pw: 1, sh: .6, sy: .12 }], [.42, { y: -.11, bx: .34, fu: .65, pw: -1, sh: .8, sy: .12 }], [.58, { y: -.12, bx: .36, fu: .7, pw: 1, sh: 1, sy: .14 }], [.7, {}]] },
  hurt: { dur: .46, keys: [[0, {}], [.07, { z: -.22, y: .06, bx: -.32, fu: .9, sh: 1, sq: 1 }], [.22, { z: -.14, y: .02, bx: -.14, fu: .4, sh: .5, sq: .4 }], [.46, {}]] }
};
const _bhE = s => s * s * (3 - 2 * s);
function animBramblehog(m, t, moving, dt) {
  const u = m.userData, J = u.J, P = u.pose;          // u.pose = test hook { walk, blend, c, spin, act, at, rest }
  // curl state machine: c runs 0 -> 1 over 0.35 s (curl) and back (uncurl)
  if (u.state === 'curl') { u.c = Math.min(1, u.c + dt / .35); if (u.c >= 1) u.state = 'ball'; }
  else if (u.state === 'uncurl') { u.c = Math.max(0, u.c - dt / .35); if (u.c <= 0) u.state = 'stand'; }
  const c = P && P.c !== undefined ? P.c : u.c, e = _bhE(c);
  if (u.state === 'ball' && u.rolling) u.spin += dt * u.rollSpeed / BRAMBLEHOG_RIG.ballR;
  u.blend = THREE.MathUtils.lerp(u.blend, moving && c < .01 ? 1 : 0, Math.min(1, dt * 7));
  u.walkT += dt * Math.PI * 2 * 2.6 * u.blend;
  const k = P ? (P.blend || 0) : u.blend, w = P ? (P.walk || 0) : u.walkT, idle = (1 - k) * (1 - e) * (P && P.rest ? 0 : 1);
  const ch = { z: 0, y: 0, bx: 0, bz: 0, sh: 0, fu: 0, pw: 0, sy: 0, sq: 0 };
  const actName = P && P.act ? P.act : u.act;
  if (actName) {
    const A = BRAMBLEHOG_ACTS[actName]; u.actT += dt; const at = P && P.act ? P.at : u.actT;
    if (!(P && P.act) && at >= A.dur) u.act = null;
    else {
      let i = 0; while (i < A.keys.length - 2 && at > A.keys[i + 1][0]) i++;
      const [t0, p0] = A.keys[i], [t1, p1] = A.keys[i + 1], s = _bhE(THREE.MathUtils.clamp((at - t0) / (t1 - t0), 0, 1));
      for (const q in ch) ch[q] = (p0[q] || 0) + ((p1[q] || 0) - (p0[q] || 0)) * s;
    }
  }
  const shake = Math.sin(t * 60) * .05 * ch.sh;
  // ---- standing body: trot bob and waddle, breathing; while curling it pitches forward, squashes and drops into the ball
  const s1 = Math.sin(w), bob = Math.abs(Math.cos(w)) * .045 * k;
  J.body.position.set(0, J.body.userData.rest.y + bob + Math.sin(t * 2.2) * .008 * idle + ch.y - .14 * e, ch.z);
  J.body.rotation.set(.07 * k + ch.bx + .95 * e, 0, s1 * .06 * k + shake + ch.bz);
  const sc = 1 - .2 * e; J.body.scale.set(sc * (1 + Math.sin(t * 2.2) * .006 * idle + ch.sy * .5), sc * (1 - .08 * e - ch.sy), sc * (1 + ch.sy * .5));
  // fists pump with the trot, rise in a hurt or telegraph, and pull in to the belly as it curls
  for (const [n, sx] of [['fistL', 1], ['fistR', -1]]) {
    const f = J[n], r = f.userData.rest;
    f.position.set(r.x * (1 - .45 * e), r.y - .06 * e, r.z - .12 * e);
    f.rotation.set(-sx * s1 * .55 * k - ch.fu * .6 + Math.sin(t * 2.2 + sx) * .04 * idle - .8 * e, 0, sx * ch.fu * .25);
    f.scale.setScalar(1 - .55 * e);
  }
  // feet: alternate steps (swing about the hip, lift on the forward swing); paw the ground in a telegraph; tuck up as it curls
  for (const [n, sx, ph] of [['footL', 1, 0], ['footR', -1, Math.PI]]) {
    const f = J[n], r = f.userData.rest, a = w + ph;
    const paw = sx > 0 ? Math.max(0, ch.pw) : Math.max(0, -ch.pw);
    f.position.set(r.x * (1 - .35 * e), r.y + Math.max(0, Math.sin(a)) * .07 * k + paw * .05 + .18 * e, r.z + ch.z * .3 - .05 * e);
    f.rotation.set(Math.cos(a) * .55 * k - paw * .35 + .9 * e, 0, 0);
    f.scale.setScalar(1 - .6 * e);
  }
  // ---- the ball: fades in while the body fades out (dithered), spins forward when rolling
  const fadeB = 1 - THREE.MathUtils.clamp((c - .55) / .4, 0, 1), fadeL = THREE.MathUtils.clamp((c - .4) / .4, 0, 1);
  u.matB.userData.u.uFade.value = fadeB; u.matL.userData.u.uFade.value = fadeL;
  for (const n of ['body', 'fistL', 'fistR', 'footL', 'footR']) J[n].visible = fadeB > .01;
  J.ball.visible = fadeL > .01;
  const bs = .82 + .18 * _bhE(THREE.MathUtils.clamp((c - .4) / .6, 0, 1)), sq = ch.sq * .12;
  J.ball.scale.set(bs * (1 + sq), bs * (1 - sq), bs * (1 + sq));
  J.ball.position.y = J.ball.userData.rest.y - sq * BRAMBLEHOG_RIG.ballR;
  J.ball.rotation.set((P && P.spin !== undefined ? P.spin : u.spin) + (1 - e) * -.9, 0, shake * 2);
  u.rig.position.set(0, 0, 0);
}
