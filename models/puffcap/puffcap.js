/* ======================= PUFFCAP: ranged spore lobber ======================= */
/* A 1.76M-triangle sculpt fitted to the puffcap turnaround (sheet a), painted from the art, baked onto this
   1,280-triangle game mesh and one atlas. Six rigid parts: cap, body, two arms, two feet.
   Needs: THREE, TEX / window.__TEX (keys puffcapatlas, puffcapmesh, puffcaprig), tex(key). */
let PUFFCAP_ATLAS = null, PUFFCAP_PARTS = null, PUFFCAP_RIG = null, PUFFCAP_SPORE_MAT = null, PUFFCAP_PUFF_GEO = null, PUFFCAP_SPORE_GEO = null;
function makePuffcapBakeMat() {
  const m = new THREE.MeshLambertMaterial({ map: PUFFCAP_ATLAS, flatShading: true });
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
      .replace('#include <opaque_fragment>', 'outgoingLight = mix(diffuseColor.rgb, outgoingLight, uLit);\noutgoingLight = mix(outgoingLight, vec3(1., .42, .3), uFlash * .6);\n#include <opaque_fragment>');
  };
  m.customProgramCacheKey = () => 'puffcapBake';
  return m;
}
function readPuffcapMesh() {
  const T = window.__TEX, s = atob(T.puffcapmesh.slice(T.puffcapmesh.indexOf(',') + 1)), a = new Uint8Array(s.length); for (let i = 0; i < s.length; i++) a[i] = s.charCodeAt(i);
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
function puffcapInit() {
  if (PUFFCAP_PARTS) return;
  PUFFCAP_ATLAS = tex('puffcapatlas', 1); PUFFCAP_ATLAS.wrapS = PUFFCAP_ATLAS.wrapT = THREE.ClampToEdgeWrapping;
  PUFFCAP_RIG = JSON.parse(window.__TEX.puffcaprig); PUFFCAP_PARTS = readPuffcapMesh();
  // the spore: a small faceted yellow ball like the ones floating over the cap in the art (its own mesh, not baked)
  PUFFCAP_SPORE_GEO = new THREE.IcosahedronGeometry(.09, 0);
  PUFFCAP_PUFF_GEO = new THREE.IcosahedronGeometry(.07, 0);
  PUFFCAP_SPORE_MAT = new THREE.MeshLambertMaterial({ color: 0xf6c830, emissive: 0x5a3a00, flatShading: true });
}
const PUFFCAP_ACTS = { lob: { dur: .95, launch: .36 }, hurt: { dur: .5 } };
function makePuffcap() {
  puffcapInit();
  const root = new THREE.Group(), rig = new THREE.Group(); root.add(rig);
  const PV = PUFFCAP_RIG.pivots, mat = makePuffcapBakeMat(), parts = {}; let tris = 0, pieces = 0;
  const grp = (name, parent, par) => {
    const g = new THREE.Group(), p = PV[name], q = par ? PV[par] : [0, 0, 0]; g.position.set(p[0] - q[0], p[1] - q[1], p[2] - q[2]); parent.add(g); parts[name] = g; g.userData.rest = g.position.clone();
    const part = PUFFCAP_PARTS[name]; g.add(new THREE.Mesh(part.geo, mat)); tris += part.tris; pieces++;
    return g;
  };
  grp('body', rig); grp('cap', parts.body, 'body'); grp('armL', parts.body, 'body'); grp('armR', parts.body, 'body');
  grp('footL', rig); grp('footR', rig);
  // spore projectile + a ring of puff bits at the cap top (hidden until a lob)
  const spore = new THREE.Mesh(PUFFCAP_SPORE_GEO, PUFFCAP_SPORE_MAT); spore.visible = false; root.add(spore);
  const puffs = []; for (let i = 0; i < 6; i++) { const p = new THREE.Mesh(PUFFCAP_PUFF_GEO, PUFFCAP_SPORE_MAT); p.visible = false; root.add(p); puffs.push(p); }
  parts.spore = spore; parts.puffs = puffs;
  root.userData = {
    parts, rig, mat, tris, pieces, anim: animPuffcap, act: null, actT: 0, flash: 0, onLaunch: null,
    setFlash(v) { mat.userData.u.uFlash.value = v; },
    play(name) { if (PUFFCAP_ACTS[name]) { this.act = name; this.actT = 0; this.launched = false; } }
  };
  return root;
}
/* anim(root, t, moving, dt): idle bob, waddle walk, plus the one-shots root.userData.play('lob' | 'hurt') */
function animPuffcap(m, t, moving, dt) {
  const u = m.userData, P = u.parts, sm = x => x * x * (3 - 2 * x), cl = x => Math.min(1, Math.max(0, x));
  const k = u.blend = THREE.MathUtils.lerp(u.blend || 0, moving ? 1 : 0, Math.min(1, dt * 7));
  const w = t * 9, s = Math.sin(w), br = Math.sin(t * 2.4);
  // base loop: idle breathing + a side-to-side waddle when walking (body rolls over the stepping foot)
  let sy = 1 + .025 * br * (1 - k) - .03 * Math.abs(s) * k, sxz = 1 / Math.sqrt(sy), roll = s * .13 * k, pitch = .06 * k, yaw = s * .08 * k, lift = Math.abs(Math.cos(w)) * .05 * k;
  let capS = 1, capRx = -.03 * br * (1 - k) - .05 * k, capRz = -s * .07 * k, capY = 0;
  let armL = -.05 + s * .5 * k, armR = -.05 - s * .5 * k, armLz = .08 + .04 * br * (1 - k), armRz = -.08 - .04 * br * (1 - k);
  const fL = Math.max(0, s), fR = Math.max(0, -s);
  P.footL.position.set(P.footL.userData.rest.x, P.footL.userData.rest.y + fL * .1 * k, P.footL.userData.rest.z + Math.cos(w) * .09 * k); P.footL.rotation.x = -Math.cos(w) * .35 * k;
  P.footR.position.set(P.footR.userData.rest.x, P.footR.userData.rest.y + fR * .1 * k, P.footR.userData.rest.z - Math.cos(w) * .09 * k); P.footR.rotation.x = Math.cos(w) * .35 * k;
  let sporeOn = false;
  if (u.act) {
    if (!u.freeze) u.actT += dt; const at = u.actT;
    if (u.act === 'lob') {
      // squash down (0-.26), spring up and puff the cap (.26-.4, spore leaves at .36), settle (.4-.95)
      const down = sm(cl(at / .26)) * (1 - sm(cl((at - .26) / .12))), up = sm(cl((at - .26) / .1)) * (1 - sm(cl((at - .45) / .5)));
      sy *= 1 - .18 * down + .12 * up; sxz = 1 / Math.sqrt(sy);
      capS = 1 - .05 * down + .2 * up * (1 - sm(cl((at - .4) / .3)) * .6); capY = -.04 * down + .06 * up;
      capRx += .1 * down - .14 * up; pitch += .1 * down - .12 * up;
      armL = -.4 * down - 1.1 * up; armR = armL; armLz = .5 * down + .3; armRz = -armLz;
      if (!u.launched && at >= PUFFCAP_ACTS.lob.launch) { u.launched = true; u.sporeT = 0; if (u.onLaunch) u.onLaunch(m); }
    } else if (u.act === 'hurt') {
      const h = Math.sin(Math.PI * cl(at / .5)), j = Math.sin(at * 40) * (1 - cl(at / .5));
      pitch -= .22 * h; sy *= 1 - .12 * h; sxz = 1 / Math.sqrt(sy); capRx -= .12 * h + .08 * j; capRz += .12 * j; armL = armR = -1.0 * h; armLz = .6 * h; armRz = -.6 * h;
      u.setFlash(Math.max(0, 1 - at / .18));
    }
    if (at >= PUFFCAP_ACTS[u.act].dur) { u.act = null; u.setFlash(0); }
  }
  if (u.bindPose) { sy = sxz = 1; roll = pitch = yaw = lift = 0; capS = 1; capRx = capRz = capY = 0; armL = armR = armLz = armRz = 0; }
  P.body.scale.set(sxz, sy, sxz); P.body.rotation.set(pitch, yaw, roll); P.body.position.set(0, P.body.userData.rest.y + lift, 0);
  P.cap.scale.setScalar(capS); P.cap.rotation.set(capRx, 0, capRz); P.cap.position.y = P.cap.userData.rest.y + capY;
  P.armL.rotation.set(armL, 0, armLz); P.armR.rotation.set(armR, 0, armRz);
  // spore flight (root-local: forward +z and up, then falls) and the puff bits that burst from the cap
  if (u.sporeT !== undefined) {
    u.sporeT += u.freeze ? 0 : dt; const st = u.sporeT, sp = P.spore;
    sp.visible = st < 1.1; sp.position.set(0, 1.55 + 4.2 * st - 4.9 * st * st, .1 + 3.4 * st); sp.rotation.set(st * 9, st * 6, 0);
    for (let i = 0; i < P.puffs.length; i++) {
      const a = i / P.puffs.length * Math.PI * 2, r = .2 + st * 1.1, p = P.puffs[i];
      p.visible = st < .5; p.position.set(Math.cos(a) * r, 1.5 + st * .9 + Math.sin(a * 3) * .05, Math.sin(a) * r * .8 + .05); p.scale.setScalar(Math.max(.01, 1.3 - st * 2.4));
    }
    if (st > 1.2) u.sporeT = undefined;
  } else if (P.spore.visible || P.puffs[0].visible) { P.spore.visible = false; for (const p of P.puffs) p.visible = false; }
}
