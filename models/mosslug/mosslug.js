/* ======================= MOSSLUG: slow tank ======================= */
/* A 1.64M-triangle sculpt fitted to the mosslug turnaround (refs/batch4), painted from the art (flowers placed once on the shell),
   baked onto this 1,900-triangle game model and one atlas (nearest filtering). Four rigid parts: shell, body, two eyestalks.
   The body's own material does the crawl ripple, the stretch and the head pulling in (a small vertex-shader bend, no extra parts).
   Needs: THREE, TEX / window.__TEX (keys mosslug_atlas, mosslug_mesh, mosslug_rig), tex(key). Foot at y=0, faces +z.
   Moves: idle, crawl (anim moving=true), play('guard') (holds until play('unguard')), play('unguard'), play('hurt'); setFlash(0..1). */
let MOSSLUG_ATLAS = null, MOSSLUG_PARTS = null, MOSSLUG_RIG = null;
// the body bend, shared by the shader and by JS (so the eyestalk roots ride on the head): ripple k, stretch s, guard g, time t
const MOSSLUG_BEND_GLSL = `
uniform float uT, uCrawl, uStretch, uGuard;
vec3 mosslugBend(vec3 p) {
  float foot = 1. - smoothstep(.0, .34, p.y);
  float ph = p.z * 7. - uT * 6.;
  p.y += uCrawl * foot * .05 * max(0., sin(ph));
  p.z += uCrawl * foot * .04 * cos(ph);
  p.z *= 1. + uStretch; p.y *= 1. - uStretch * .45;
  float h = smoothstep(.5, .95, p.z) * smoothstep(.45, 1., p.y);
  p.z -= uGuard * h * .5; p.y -= uGuard * h * .3; p.x *= 1. - uGuard * h * .18;
  return p;
}`;
function mosslugBend(p, u) {
  const sm = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
  const q = p.clone(), foot = 1 - sm(0, .34, q.y), ph = q.z * 7 - u.uT.value * 6;
  q.y += u.uCrawl.value * foot * .05 * Math.max(0, Math.sin(ph)); q.z += u.uCrawl.value * foot * .04 * Math.cos(ph);
  q.z *= 1 + u.uStretch.value; q.y *= 1 - u.uStretch.value * .45;
  const h = sm(.5, .95, q.z) * sm(.45, 1, q.y);
  q.z -= u.uGuard.value * h * .5; q.y -= u.uGuard.value * h * .3; q.x *= 1 - u.uGuard.value * h * .18;
  return q;
}
// same look as Pip's baked material (art shading kept, 30% scene light, dithered fade), plus the hit-flash tint and, for the body, the bend
function makeMosslugBakeMat(bend) {
  const m = new THREE.MeshLambertMaterial({ map: MOSSLUG_ATLAS, flatShading: true });
  m.userData.u = { uFade: { value: 1 }, uLit: { value: .3 }, uFlash: { value: 0 }, uT: { value: 0 }, uCrawl: { value: 0 }, uStretch: { value: 0 }, uGuard: { value: 0 } };
  m.onBeforeCompile = sh => {
    Object.assign(sh.uniforms, m.userData.u);
    if (bend) sh.vertexShader = sh.vertexShader
      .replace('#include <common>', '#include <common>\n' + MOSSLUG_BEND_GLSL)
      .replace('#include <begin_vertex>', 'vec3 transformed = mosslugBend(vec3(position));');
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', `#include <common>
uniform float uFade, uLit, uFlash;
float bay(vec2 p){ ivec2 q = ivec2(mod(p, 4.0)); int i = q.x + q.y * 4;
  float m[16] = float[16](0.,8.,2.,10.,12.,4.,14.,6.,3.,11.,1.,9.,15.,7.,13.,5.); return (m[i] + .5) / 16.; }`)
      .replace('#include <map_fragment>', `#include <map_fragment>
if (uFade < .999 && bay(gl_FragCoord.xy) > uFade) discard;`)
      .replace('#include <opaque_fragment>', 'outgoingLight = mix(diffuseColor.rgb, outgoingLight, uLit);\noutgoingLight = mix(outgoingLight, vec3(1., .42, .3), uFlash * .6);\n#include <opaque_fragment>');
  };
  m.customProgramCacheKey = () => bend ? 'mosslugBend' : 'mosslugBake';
  return m;
}
function readMosslugMesh() {
  const T = window.__TEX, s = atob(T.mosslug_mesh.slice(T.mosslug_mesh.indexOf(',') + 1)), a = new Uint8Array(s.length); for (let i = 0; i < s.length; i++) a[i] = s.charCodeAt(i);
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
    if (name === 'body') g.boundingSphere.radius += .3;                                               // the bend moves it a little
    out[name] = { geo: g, tris: nt };
  }
  return out;
}
function mosslugInit() {
  if (MOSSLUG_PARTS) return;
  MOSSLUG_ATLAS = tex('mosslug_atlas', 1); MOSSLUG_ATLAS.wrapS = MOSSLUG_ATLAS.wrapT = THREE.ClampToEdgeWrapping;
  MOSSLUG_RIG = JSON.parse(window.__TEX.mosslug_rig); MOSSLUG_PARTS = readMosslugMesh();
}
const MOSSLUG_ACTS = { hurt: { dur: .6 } };
function makeMosslug() {
  mosslugInit();
  const root = new THREE.Group(), rig = new THREE.Group(); root.add(rig);
  const PV = MOSSLUG_RIG.pivots, mat = makeMosslugBakeMat(false), bodyMat = makeMosslugBakeMat(true), parts = {}; let tris = 0, pieces = 0;
  const grp = (name, m) => {
    const g = new THREE.Group(), p = PV[name]; g.position.set(p[0], p[1], p[2]); rig.add(g); parts[name] = g; g.userData.rest = g.position.clone();
    const part = MOSSLUG_PARTS[name]; g.add(new THREE.Mesh(part.geo, m)); tris += part.tris; pieces++;
    return g;
  };
  grp('body', bodyMat); grp('shell', mat); grp('eyeR', mat); grp('eyeL', mat);
  root.userData = {
    parts, rig, mat, bodyMat, tris, pieces, anim: animMosslug, act: null, actT: 0, guardOn: false, guard: 0,
    setFlash(v) { mat.userData.u.uFlash.value = v; bodyMat.userData.u.uFlash.value = v; },
    play(name) {
      if (name === 'guard') this.guardOn = true;
      else if (name === 'unguard') this.guardOn = false;
      else if (MOSSLUG_ACTS[name]) { this.act = name; this.actT = 0; }
    }
  };
  return root;
}
/* anim(root, t, moving, dt): idle sway, slow crawl (foot ripple + stretch/contract + swaying eyestalks), guard / unguard, hurt */
function animMosslug(m, t, moving, dt) {
  const u = m.userData, P = u.parts, U = u.bodyMat.userData.u, sm = x => x * x * (3 - 2 * x), cl = x => Math.min(1, Math.max(0, x));
  const k = u.blend = THREE.MathUtils.lerp(u.blend || 0, moving ? 1 : 0, Math.min(1, dt * 4));
  // guard: eyestalks and head pull in over ~.45 s, the shell settles down on the body; unguard pushes them back out
  u.guard += (u.guardOn ? 1 : -1) * dt / .45; u.guard = cl(u.guard); const g = sm(u.guard), go = 1 - g;
  const w = t * 3.6, s = Math.sin(w);                                       // one stretch / contract every 1.75 s
  let stretch = (.085 * s * k + .012 * Math.sin(t * 1.7) * (1 - k)) * go, crawl = k * go;
  let shellY = -.13 * g + .025 * Math.max(0, -s) * k * go, shellRx = .05 * g, shellRz = 0, shellZ = 0;
  let sway = (.1 * k + .06 * (1 - k)) * go, stalkRx = -1.15 * g, stalkS = 1 - .72 * g, recoil = 0;
  if (u.act) {
    if (!u.freeze) u.actT += dt; const at = u.actT;
    if (u.act === 'hurt') {
      const h = Math.sin(Math.PI * cl(at / .6)), j = Math.sin(at * 38) * (1 - cl(at / .6));
      stretch -= .07 * h; shellRz += .06 * j; shellRx -= .05 * h; shellY -= .04 * h; recoil = .55 * h * go; shellZ -= .04 * h;
      u.setFlash(Math.max(0, 1 - at / .18));
    }
    if (at >= MOSSLUG_ACTS[u.act].dur) { u.act = null; u.setFlash(0); }
  }
  if (u.bindPose) { stretch = crawl = shellY = shellRx = shellRz = shellZ = sway = stalkRx = recoil = 0; stalkS = 1; U.uGuard.value = 0; }
  U.uT.value = t; U.uCrawl.value = crawl; U.uStretch.value = stretch; if (!u.bindPose) U.uGuard.value = g;
  // the shell rides the middle of the back: it moves with the stretch at its own pivot
  const sr = P.shell.userData.rest; P.shell.position.set(sr.x, sr.y * (1 - stretch * .45) + shellY, sr.z * (1 + stretch) + shellZ); P.shell.rotation.set(shellRx, 0, shellRz);
  for (const [name, side] of [['eyeL', 1], ['eyeR', -1]]) {
    const e = P[name], q = mosslugBend(e.userData.rest, U); e.position.copy(q);
    e.rotation.set(stalkRx - recoil + Math.sin(t * 1.9 + side) * sway * .6, 0, Math.sin(t * 1.3 + side * 1.7) * sway);
    e.scale.setScalar(stalkS);
  }
}
