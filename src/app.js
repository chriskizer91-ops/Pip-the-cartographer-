import * as THREE from 'three';
{
const TEX = window.__TEX;
window.__ITEM_MOVES = {"cloverblade": ["glint"], "starcompass": ["open", "close"], "emberacorn": ["throw"], "galefeather": ["gust"], "glowcaplantern": ["reveal"], "thistleshield": ["block"], "chest": ["open", "close"], "treasurechest": ["open", "close"], "sparklering": ["collect"], "crackedboulder": ["break"], "boulder": ["break"], "windmill": [], "torch": []};
document.getElementById('ref').src = TEX.ref;
const V3 = THREE.Vector3, Q = THREE.Quaternion, E = THREE.Euler;
const UP = new V3(0, 1, 0), FWD = new V3(0, 0, 1);

/* ---------- seeded random ---------- */
function rng(seed) { let a = seed >>> 0; return () => { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
function hashv(x, y, z, s) { const r = rng((Math.round(x * 997) * 73856093) ^ (Math.round(y * 991) * 19349663) ^ (Math.round(z * 983) * 83492791) ^ s); return [r() - .5, r() - .5, r() - .5]; }

/* ---------- material: flat facets + pixel grain + dithered fade ---------- */
function makeMat({ grain = 20, amt = .18, map = null } = {}) {
  const m = new THREE.MeshLambertMaterial({ vertexColors: !map, map, flatShading: true });
  m.userData.u = { uFade: { value: 1 }, uGrain: { value: grain }, uAmt: { value: map ? 0 : amt } };
  m.onBeforeCompile = sh => {
    Object.assign(sh.uniforms, m.userData.u);
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vGP;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvGP = position;');
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', `#include <common>
varying vec3 vGP; uniform float uFade, uGrain, uAmt;
float h3(vec3 p){ return fract(sin(dot(p, vec3(12.9898,78.233,37.719))) * 43758.5453); }
float bay(vec2 p){ ivec2 q = ivec2(mod(p, 4.0)); int i = q.x + q.y * 4;
  float m[16] = float[16](0.,8.,2.,10.,12.,4.,14.,6.,3.,11.,1.,9.,15.,7.,13.,5.); return (m[i] + .5) / 16.; }`)
      .replace('#include <color_fragment>', `#include <color_fragment>
{ float n = h3(floor(vGP * uGrain + .001)); diffuseColor.rgb *= 1. + uAmt * (n - .5); }
if (uFade < .999 && bay(gl_FragCoord.xy) > uFade) discard;`);
  };
  m.customProgramCacheKey = () => 'clover' + (map ? 'm' : 'v');
  return m;
}

/* ---------- mesh builder: everything merges into one faceted mesh per part ---------- */
class B {
  constructor(seed = 1) { this.p = []; this.c = []; this.r = rng(seed); }
  add(geo, color, o = {}) {
    let g = geo;
    const pos = g.attributes.position, v = new V3();
    if (o.deform || o.jitter) for (let i = 0; i < pos.count; i++) {
      v.fromBufferAttribute(pos, i);
      if (o.jitter) { const h = hashv(v.x, v.y, v.z, o.seed || 7); v.x += h[0] * o.jitter; v.y += h[1] * o.jitter; v.z += h[2] * o.jitter; }
      if (o.deform) o.deform(v);
      pos.setXYZ(i, v.x, v.y, v.z);
    }
    if (g.index) g = g.toNonIndexed();
    const pre = g.attributes.position.array.slice(); const lc = new V3();
    const q = o.quat || new Q().setFromEuler(new E(...(o.rot || [0, 0, 0])));
    g.applyMatrix4(new THREE.Matrix4().compose(new V3(...(o.pos || [0, 0, 0])), q, new V3(...(o.scl || [1, 1, 1]))));
    const a = g.attributes.position.array, base = new THREE.Color(color);
    const A = new V3(), Bv = new V3(), Cv = new V3(), cen = new V3(), n = new V3(), t1 = new V3(), t2 = new V3();
    const vary = o.vary ?? .06;
    for (let i = 0; i < a.length; i += 9) {
      A.fromArray(a, i); Bv.fromArray(a, i + 3); Cv.fromArray(a, i + 6);
      if (t1.subVectors(Bv, A).cross(t2.subVectors(Cv, A)).lengthSq() < 1e-12) continue; // drop degenerate
      cen.copy(A).add(Bv).add(Cv).divideScalar(3); n.copy(t1).normalize();
      lc.set((pre[i] + pre[i + 3] + pre[i + 6]) / 3, (pre[i + 1] + pre[i + 4] + pre[i + 7]) / 3, (pre[i + 2] + pre[i + 5] + pre[i + 8]) / 3);
      if (o.shadeLocal) cen.copy(lc);
      let col = base.clone();
      if (o.shade) { const s = o.shade(cen, n, lc); if (s !== undefined && s !== null) col = new THREE.Color(s); }
      const k = 1 + (this.r() - .5) * vary; col.multiplyScalar(k);
      for (let j = 0; j < 9; j++) this.p.push(a[i + j]);
      for (let j = 0; j < 3; j++) this.c.push(col.r, col.g, col.b);
    }
    return this;
  }
  beam(a, b, r1, r2, seg, color, o = {}) {
    const A = new V3(...a), Bv = new V3(...b), d = Bv.clone().sub(A), L = d.length();
    const q = new Q().setFromUnitVectors(UP, d.normalize());
    const mid = A.clone().add(Bv).multiplyScalar(.5);
    return this.add(new THREE.CylinderGeometry(r2, r1, L, seg, 1, o.open), color, { ...o, pos: mid.toArray(), quat: q });
  }
  box(a, b, w, d, color, o = {}) {
    const A = new V3(...a), Bv = new V3(...b), dir = Bv.clone().sub(A), L = dir.length();
    const q = new Q().setFromUnitVectors(UP, dir.normalize());
    return this.add(new THREE.BoxGeometry(w, L, d), color, { ...o, pos: A.clone().add(Bv).multiplyScalar(.5).toArray(), quat: q });
  }
  get tris() { return this.p.length / 9; }
  geometry() { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(this.p, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(this.c, 3)); g.computeVertexNormals(); g.computeBoundingSphere(); return g; }
  mesh(mat) { return new THREE.Mesh(this.geometry(), mat); }
}

function tri(a, b, c, inside) {
  const A = new V3(...a), B2 = new V3(...b), C = new V3(...c), n = new V3().subVectors(B2, A).cross(new V3().subVectors(C, A));
  const out = A.clone().add(B2).add(C).divideScalar(3).sub(new V3(...inside));
  const pts = n.dot(out) >= 0 ? [A, B2, C] : [A, C, B2];
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pts.flatMap(p => p.toArray()), 3)); return g;
}
function dome() { const g = new THREE.SphereGeometry(1, 8, 2); g.rotateX(Math.PI / 2); return g; }
/* place a flat decal (eye, blush) on the faceted surface by raycasting it */
const ray = new THREE.Raycaster();
function onSurface(mesh, x, y, from = 3) {
  ray.set(new V3(x, y, from), new V3(0, 0, -1));
  const hit = ray.intersectObject(mesh)[0];
  if (!hit) return null;
  return { p: hit.point, n: hit.face.normal.clone(), q: new Q().setFromUnitVectors(FWD, hit.face.normal.clone()) };
}
function decal(b, s, geo, color, lift, o = {}) {
  const p = s.p.clone().addScaledVector(s.n, lift);
  const q = s.q.clone(); if (o.spin) q.multiply(new Q().setFromAxisAngle(FWD, o.spin));
  b.add(geo, color, { pos: p.toArray(), quat: q, scl: o.scl, vary: 0 });
}

/* ---------- palettes (sampled from the reference fox and the Clover Hill sprites) ---------- */
const P = {
  orange: 0xe9741f, orangeD: 0xc95a18, cream: 0xf4dcb4, brownD: 0x5a2b1c, mitt: 0x6e3520,
  boot: 0x7c3f22, bootD: 0x5a2c18, leather: 0x8c4b2a, leatherL: 0xa35c33, teal: 0x2fa08b, tealD: 0x217867,
  gold: 0xe0aa22, eye: 0x4a2216, white: 0xfffaf0, blush: 0xec8a80, nose: 0x3a1c14,
  shell: 0x3f8a2e, shellL: 0x5fae3a, shellD: 0x2b5e22, spike: 0xf27a1c, spikeL: 0xffa53a, belly: 0x7d6b2c,
  leg: 0x9a6034, legD: 0x6b3d20, bugEye: 0xf8c820, bugHead: 0x2f5726,
  bark: 0x8a4d26, barkD: 0x6a3818, leafL: 0xa6cf3c, leaf: 0x63a63a, leafD: 0x3e7a2c, acorn: 0xc7782a,
  pine: 0x3f8e3c, pineL: 0x5fae48, pineD: 0x276b2e, rock: 0x9a9a92, rockD: 0x77776f, moss: 0x86b23a
};

const MAT = { char: makeMat({ grain: 22, amt: .2 }), bug: makeMat({ grain: 14, amt: .2 }), world: makeMat({ grain: 9, amt: .18 }) };

/* ======================= PIP v3: built from the head + body turnarounds ======================= */
P.orangeL = 0xf6943c; P.silver = 0xdfe2dc; P.bladeEdge = 0x9ed85a; P.emerald = 0x27b85a; P.goldD = 0xb8861a;
const TILES = new Map([[P.orange, [0, 1]], [P.orangeD, [1, 1]], [P.cream, [2, 1]], [P.brownD, [3, 1]], [P.leather, [4, 1]], [P.leatherL, [4, 1.22]],
  [P.teal, [6, 1]], [P.tealD, [7, 1]], [P.gold, [8, 1]], [P.goldD, [8, .75]], [P.boot, [9, 1]], [P.bootD, [9, .7]], [P.mitt, [10, 1]], [P.orangeL, [0, 1.16]]]);
let ATLAS = null;

/* ---- faces: the eight expressions are cut from the expression sheet and laid over the baked face from the front ---- */
const FACE3 = { x0: 0, y0: 0, w: 1, h: 1 };
const EXPR = ['neutral', 'happy', 'determined', 'hurt', 'surprised', 'worried', 'smug', 'blink'];
let FACES = null;

function makePipMat(faceOn) {
  const m = new THREE.MeshLambertMaterial({ vertexColors: true, flatShading: true });
  m.userData.u = { uFade: { value: 1 }, uAtlas: { value: ATLAS }, uFace: { value: FACES.neutral }, uFaceOn: { value: faceOn ? 1 : 0 }, uRect: { value: new THREE.Vector4(FACE3.x0, FACE3.y0, FACE3.w, FACE3.h) }, uTS: { value: 1.7 } };
  m.onBeforeCompile = sh => {
    Object.assign(sh.uniforms, m.userData.u);
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', '#include <common>\nattribute float aTile; varying float vTile; varying vec3 vGP; varying vec3 vON;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvGP = position; vON = normal; vTile = aTile;');
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', `#include <common>
varying float vTile; varying vec3 vGP; varying vec3 vON; uniform sampler2D uAtlas, uFace; uniform float uFaceOn, uTS, uFade; uniform vec4 uRect;
float bay(vec2 p){ ivec2 q = ivec2(mod(p, 4.0)); int i = q.x + q.y * 4;
  float m[16] = float[16](0.,8.,2.,10.,12.,4.,14.,6.,3.,11.,1.,9.,15.,7.,13.,5.); return (m[i] + .5) / 16.; }`)
      .replace('#include <color_fragment>', `#include <color_fragment>
if (vTile > -.5) {
  vec3 an = abs(vON); vec2 p = (an.x > an.y && an.x > an.z) ? vGP.zy : ((an.y > an.z) ? vGP.xz : vGP.xy);
  p = abs(mod(p * uTS, 2.) - 1.) * (62. / 64.) + 1. / 64.;
  float t = floor(vTile + .5); vec2 cell = vec2(mod(t, 4.), 2. - floor(t / 4.));
  diffuseColor.rgb *= texture2D(uAtlas, (cell + p) / vec2(4., 3.)).rgb * 1.08;
}
if (uFaceOn > .5 && dot(normalize(vON.xz + 1e-4), normalize(vGP.xz + 1e-4)) > .35) { vec2 fu = (vec2(atan(vGP.x, vGP.z), vGP.y) - uRect.xy) / uRect.zw;
  if (fu.x > 0. && fu.x < 1. && fu.y > 0. && fu.y < 1.) { vec4 f = texture2D(uFace, fu); diffuseColor.rgb = mix(diffuseColor.rgb, f.rgb, f.a); } }
if (uFade < .999 && bay(gl_FragCoord.xy) > uFade) discard;`);
  };
  m.customProgramCacheKey = () => 'pipAtlas';
  return m;
}
let PIP_MAT = null;

/* tile-aware builder: colours that have a swatch become textured facets */
class TB extends B {
  constructor(seed) { super(seed); this.tl = []; }
  add(geo, color, o = {}) {
    const n0 = this.p.length, s0 = o.shade;
    const picks = [];
    super.add(geo, color, { ...o, shade: (c, n, l) => { const s = s0 ? s0(c, n, l) : null; const hx = (s === undefined || s === null) ? color : s; picks.push(hx); return hx; } });
    // super.add pushed one colour per kept triangle in order; re-tint the textured ones
    let k = 0;
    for (let i = n0 / 9; i < this.p.length / 9; i++, k++) {
      const hx = picks[k], tl = TILES.get(hx);
      if (tl) { const c = i * 9, f = this.c[c] / Math.max(1e-6, new THREE.Color(hx).r) || 1; for (let j = 0; j < 9; j += 3) { this.c[c + j] = this.c[c + j + 1] = this.c[c + j + 2] = tl[1] * Math.min(1.25, Math.max(.75, f)); } }
      this.tl.push(tl ? tl[0] : -1, tl ? tl[0] : -1, tl ? tl[0] : -1);
    }
    return this;
  }
  geometry() { const g = super.geometry(); g.setAttribute('aTile', new THREE.Float32BufferAttribute(this.tl, 1)); return g; }
}

/* ---- the Clover Blade ---- */
function bladeGeo(len, wid, thick, base) {
  const v = [[0, base + len, 0], [0, base, 0], [-wid, base + len * .42, 0], [wid, base + len * .42, 0], [0, base + len * .45, thick], [0, base + len * .45, -thick]];
  const f = [[0, 2, 4], [0, 4, 3], [0, 3, 5], [0, 5, 2], [1, 4, 2], [1, 3, 4], [1, 5, 3], [1, 2, 5]];
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(f.flat().flatMap(i => v[i]), 3)); return g;
}
function makeSword() {
  const b = new TB(77);
  b.add(new THREE.CylinderGeometry(.036, .036, .24, 6, 6), P.leather, { shadeLocal: true, shade: c => (Math.floor((c.y + .12) / .04) % 2) ? P.bootD : null });
  b.add(new THREE.TorusGeometry(.05, .02, 4, 8), P.gold, { pos: [0, -.165, 0] });
  b.add(new THREE.OctahedronGeometry(1), P.emerald, { pos: [0, -.165, 0], scl: [.042, .042, .03], vary: 0 });
  b.add(new THREE.BoxGeometry(.11, .045, .07), P.gold, { pos: [0, .14, 0] });
  for (const sx of [-1, 1]) {          // clover-heart guard: two lobes and a curl per side
    b.add(new THREE.SphereGeometry(1, 6, 4), P.gold, { pos: [sx * .1, .175, 0], scl: [.055, .05, .035] });
    b.add(new THREE.SphereGeometry(1, 6, 4), P.gold, { pos: [sx * .125, .125, 0], scl: [.05, .045, .035] });
    b.add(new THREE.TorusGeometry(.028, .012, 3, 6, Math.PI * 1.3), P.goldD, { pos: [sx * .17, .15, 0], rot: [0, 0, sx > 0 ? -.6 : 2.4] });
  }
  b.add(bladeGeo(.5, .1, .024, .16), P.silver, { vary: .08, shade: (c, n) => n.x * .6 + n.y * .3 > .1 ? 0xf2f4ef : null });
  b.add(bladeGeo(.54, .118, .009, .15), P.bladeEdge, { vary: 0 });
  const m = b.mesh(PIP_MAT); m.userData = { tris: b.tris, pieces: 1 }; return m;
}

/* ---- how every baked model sits in the light ----
   The atlas colour is the art's own shading. sitIn() lets the scene's light through on top of it: the sun and the sky on each
   facet, the shadows that fall on it, and a soft warm rim on the edges that face away from the camera (as if the sun stood
   behind). uLit says how much light a model takes (0 = none, for glowing parts); SIT turns all of them up or down at once.
   bakeSit(material) adds it to any material made on the makePipBakeMat pattern (one with a uLit line). */
const SIT = { uSit: { value: 1.75 }, uRim: { value: 1.25 }, uRimCol: { value: new THREE.Color(1, .74, .42) } };
function bakeSit(m) {
  const was = m.onBeforeCompile, key = m.customProgramCacheKey();
  m.onBeforeCompile = (sh, r) => {
    was.call(m, sh, r); Object.assign(sh.uniforms, SIT);
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', `#include <common>
uniform float uSit, uRim; uniform vec3 uRimCol;
vec3 sitIn(vec3 paint, vec3 lit, float k, vec3 n, vec3 v, vec3 sunV){
  vec3 c = mix(paint, lit, min(1., k * uSit)); float e = 1. - clamp(dot(n, v), 0., 1.);
  float away = smoothstep(-.1, .75, dot(n, normalize(sunV * .45 + vec3(0., .55, -.8))));
  return c + (paint * .75 + .06) * uRimCol * (e * e * (.35 + .65 * e) * away * uRim * step(.01, k)); }`)
      .replace('mix(diffuseColor.rgb, outgoingLight, uLit)', `sitIn(diffuseColor.rgb, outgoingLight, uLit, normal, normalize(vViewPosition),
#if NUM_DIR_LIGHTS > 0
directionalLights[0].direction
#else
vec3(0., 1., 0.)
#endif
)`);
  };
  m.customProgramCacheKey = () => key + 'S';
  return m;
}
/* ---- clean paint at any size ----
   Smaller copies of an atlas (mipmaps), made so that the black between the painted pieces never bleeds into their edges:
   only painted pixels are averaged, and the empty ones next to a piece take its colour. Used by tex() for every atlas. */
function atlasMips(img, levels = 5) {
  const W0 = img.width, H0 = img.height, c = document.createElement('canvas'); c.width = W0; c.height = H0;
  const cx = c.getContext('2d', { willReadFrequently: true }); cx.drawImage(img, 0, 0);
  let src = cx.getImageData(0, 0, W0, H0).data, W = W0, H = H0, full = new Uint8Array(W * H); const out = [img];
  for (let i = 0, j = 0; i < full.length; i++, j += 4) full[i] = src[j] > 20 || src[j + 1] > 20 || src[j + 2] > 20 ? 1 : 0;
  for (let l = 1; l < levels && W > 8 && H > 8; l++) {
    const w = W >> 1, h = H >> 1, d = new ImageData(w, h), o = d.data, f = new Uint8Array(w * h);
    for (let y = 0; y < h; y++) { const y0 = Math.floor(y * H / h), y1 = Math.min(H - 1, y0 + 1);
      for (let x = 0; x < w; x++) { const x0 = Math.floor(x * W / w), x1 = Math.min(W - 1, x0 + 1), q = [y0 * W + x0, y0 * W + x1, y1 * W + x0, y1 * W + x1];
        let r = 0, g = 0, b = 0, a = 0, n = 0; for (let k = 0; k < 4; k++) { const p = q[k]; if (!full[p]) continue; const z = p * 4; r += src[z]; g += src[z + 1]; b += src[z + 2]; a += src[z + 3]; n++; }
        const z = (y * w + x) * 4; if (n) { o[z] = r / n; o[z + 1] = g / n; o[z + 2] = b / n; o[z + 3] = a / n; f[y * w + x] = 1; } else o[z + 3] = 255; } }
    const grown = f.slice();                                       // an empty pixel beside a painted one takes its colour
    for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { const i = y * w + x; if (f[i]) continue;
      const n = x > 0 && f[i - 1] ? i - 1 : x < w - 1 && f[i + 1] ? i + 1 : y > 0 && f[i - w] ? i - w : y < h - 1 && f[i + w] ? i + w : -1; if (n < 0) continue;
      o[i * 4] = o[n * 4]; o[i * 4 + 1] = o[n * 4 + 1]; o[i * 4 + 2] = o[n * 4 + 2]; o[i * 4 + 3] = o[n * 4 + 3]; grown[i] = 1; }
    out.push(d); src = o; W = w; H = h; full = grown;
  }
  return out;
}

/* ---- Pip's body: a 2.3M-triangle sculpt fitted to the turnarounds, painted from the art, baked onto this game mesh + one atlas ----
   His ears, hair tuft, scarf end and satchel are part of the head and body pieces, so they follow his movement by bending in the
   vertex shader: aSoft says how much each corner moves (head: left ear, right ear, tuft; body: scarf end, satchel). */
let PIP_PARTS = null, PIP_RIG = null;
const PIP_SOFT = `attribute vec3 aSoft; uniform vec4 uSoftA; uniform vec4 uSoftB; varying float vTuft;
vec3 bendAt(vec3 p, vec3 o, float ax, float az){ p -= o; float s = sin(ax), c = cos(ax); p.yz = mat2(c, s, -s, c) * p.yz; s = sin(az); c = cos(az); p.xy = mat2(c, s, -s, c) * p.xy; return p + o; }`;
const PIP_BEND = { head: `{ transformed = bendAt(transformed, vec3(-.4, .6, -.08), uSoftA.x * aSoft.x, uSoftA.y * aSoft.x);
  transformed = bendAt(transformed, vec3(.4, .6, -.08), uSoftA.z * aSoft.y, uSoftA.w * aSoft.y);
  transformed = bendAt(transformed, vec3(.05, .7, .05), uSoftB.x * aSoft.z, uSoftB.y * aSoft.z); vTuft = aSoft.z; }`,
  body: `{ transformed.x += uSoftA.x * aSoft.x + uSoftB.x * aSoft.y; transformed.z += uSoftA.y * aSoft.x + uSoftB.y * aSoft.y; transformed.y += uSoftB.z * aSoft.y; vTuft = 0.; }` };
// part: 'head' (with the face laid over it), 'body', or none for the stiff pieces
function makePipBakeMat(part) {
  const m = new THREE.MeshLambertMaterial({ map: PIP_ATLAS, flatShading: true }), faceOn = part === 'head', bend = PIP_BEND[part];
  const r = PIP_RIG.face;
  m.userData.u = { uFade: { value: 1 }, uFace: { value: FACES.neutral }, uFaceOn: { value: faceOn ? 1 : 0 }, uRect: { value: new THREE.Vector4(r[0], r[1], r[2], r[3]) }, uLit: { value: .3 },
    uSoftA: { value: new THREE.Vector4() }, uSoftB: { value: new THREE.Vector4() } };
  m.onBeforeCompile = sh => {
    Object.assign(sh.uniforms, m.userData.u);
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vGP; varying vec3 vON;' + (bend ? PIP_SOFT : ''))
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvGP = position; vON = normal;' + (bend || ''));
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', `#include <common>
varying vec3 vGP; varying vec3 vON; ${bend ? 'varying float vTuft;' : 'const float vTuft = 0.;'} uniform sampler2D uFace; uniform float uFaceOn, uFade, uLit; uniform vec4 uRect;
float bay(vec2 p){ ivec2 q = ivec2(mod(p, 4.0)); int i = q.x + q.y * 4;
  float m[16] = float[16](0.,8.,2.,10.,12.,4.,14.,6.,3.,11.,1.,9.,15.,7.,13.,5.); return (m[i] + .5) / 16.; }`)
      .replace('#include <map_fragment>', `#include <map_fragment>
if (uFaceOn > .5 && vTuft < .001) { vec2 fu = (vGP.xy - uRect.xy) / uRect.zw;
  if (fu.x > 0. && fu.x < 1. && fu.y > 0. && fu.y < 1.) { vec4 f = texture2D(uFace, fu); diffuseColor.rgb = mix(diffuseColor.rgb, f.rgb, f.a * smoothstep(.08, .3, normalize(vON).z)); } }
if (uFade < .999 && bay(gl_FragCoord.xy) > uFade) discard;`)
      .replace('#include <opaque_fragment>', 'outgoingLight = mix(diffuseColor.rgb, outgoingLight, uLit);\n#include <opaque_fragment>');
  };
  m.customProgramCacheKey = () => 'pipBake' + (bend ? part : '');
  return bakeSit(m);
}
// the same bend for his shadow, so a folded ear casts a folded shadow
function makePipDepthMat(part, u) {
  const m = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking });
  m.onBeforeCompile = sh => { Object.assign(sh.uniforms, { uSoftA: u.uSoftA, uSoftB: u.uSoftB });
    sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\n' + PIP_SOFT).replace('#include <begin_vertex>', '#include <begin_vertex>\n' + PIP_BEND[part]); };
  m.customProgramCacheKey = () => 'pipDepth' + part;
  return m;
}
function readPipMesh() {
  const s = atob(TEX.pipmesh.slice(TEX.pipmesh.indexOf(',') + 1)), a = new Uint8Array(s.length); for (let i = 0; i < s.length; i++) a[i] = s.charCodeAt(i);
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
    if (PIP_BEND[name]) g.setAttribute('aSoft', new THREE.BufferAttribute(pipSoft(name, pos, idx), 3));
    out[name] = { geo: g, tris: nt };
  }
  return out;
}
/* how far each corner bends (see PIP_SOFT). The tuft's shards are the pieces of the head that touch nothing else and sit up top. */
function pipSoft(name, pos, idx) {
  const n = pos.length / 3, out = new Float32Array(n * 3), st = (a, b, x) => { x = Math.min(1, Math.max(0, (x - a) / (b - a))); return x * x * (3 - 2 * x); };
  if (name === 'body') { for (let i = 0; i < n; i++) { const x = pos[i * 3], y = pos[i * 3 + 1], z = pos[i * 3 + 2];
    out[i * 3] = st(.72, .4, y) * st(.02, .1, x) * st(.16, .26, z) * st(.3, .37, y);                                        // the scarf's hanging end
    out[i * 3 + 1] = st(.44, .3, y) * st(.03, .12, x) * st(.1, .2, z); }                                                    // the satchel, on its strap
    return out; }
  const at = new Map(), up = new Int32Array(n), find = i => { while (up[i] !== i) i = up[i] = up[up[i]]; return i; };
  for (let i = 0; i < n; i++) { const k = Math.round(pos[i * 3] * 2000) + ',' + Math.round(pos[i * 3 + 1] * 2000) + ',' + Math.round(pos[i * 3 + 2] * 2000); if (!at.has(k)) at.set(k, i); up[i] = at.get(k); }
  for (let i = 0; i < idx.length; i += 3) { const a = find(idx[i]); up[find(idx[i + 1])] = a; up[find(idx[i + 2])] = a; }
  const size = new Map(), low = new Map(); for (let i = 0; i < n; i++) { const r = find(i); size.set(r, (size.get(r) || 0) + 1); low.set(r, Math.min(low.get(r) ?? 9, pos[i * 3 + 1])); }
  for (let i = 0; i < n; i++) { const x = pos[i * 3], y = pos[i * 3 + 1], z = pos[i * 3 + 2], r = find(i);
    if (size.get(r) < 200) { if (low.get(r) > .55) out[i * 3 + 2] = .15 + .85 * st(.0, .4, Math.hypot(x - .05, y - .7, z - .05)); continue; }
    out[i * 3 + (x < 0 ? 0 : 1)] = st(.58, .98, y) * st(.1, .24, Math.abs(x)); }
  return out;
}
function pipInit() {
  if (PIP_MAT) return;
  ATLAS = tex('atlas', 1); ATLAS.wrapS = ATLAS.wrapT = THREE.ClampToEdgeWrapping;
  PIP_ATLAS = tex('pipatlas', 1); PIP_ATLAS.wrapS = PIP_ATLAS.wrapT = THREE.ClampToEdgeWrapping;
  FACES = {}; for (const e of EXPR) { const t = FACES[e] = tex('pipface_' + e, 1); t.wrapS = t.wrapT = THREE.ClampToEdgeWrapping; }
  PIP_RIG = JSON.parse(TEX.piprig); PIP_PARTS = readPipMesh();
  PIP_MAT = makePipMat(false); PIP_STIFF_MAT = makePipBakeMat();
}
let PIP_ATLAS = null, PIP_STIFF_MAT = null;

/* Pip: rigid pieces on joints. The body turns at the hips and carries the head, the tail and both arms; the legs hang from the rig.
   shared/pipmotion.js moves him (idle, walk, run, every move and expression). */
function makePip() {
  pipInit();
  const root = new THREE.Group(), rig = new THREE.Group(); root.add(rig);
  const J = {}, PV = PIP_RIG.pivots, mats = { head: makePipBakeMat('head'), body: makePipBakeMat('body') }; let tris = 0, pieces = 0;   // his own two, so two Pips can pull different faces
  // every joint sits at its measured pivot; its baked mesh is stored relative to that pivot
  const grp = (name, parent, par) => {
    const g = new THREE.Group(), p = PV[name], q = par ? PV[par] : [0, 0, 0]; g.position.set(p[0] - q[0], p[1] - q[1], p[2] - q[2]); parent.add(g); J[name] = g; g.userData.rest = g.position.clone();
    const part = PIP_PARTS[name]; if (part) { const me = new THREE.Mesh(part.geo, mats[name] || PIP_STIFF_MAT); if (mats[name]) me.customDepthMaterial = makePipDepthMat(name, mats[name].userData.u); g.add(me); tris += part.tris; pieces++; }
    return g;
  };
  grp('body', rig); grp('head', J.body, 'body'); grp('tail', J.body, 'body');
  for (const S of ['L', 'R']) { grp('arm' + S, J.body, 'body'); grp('elbow' + S, J['arm' + S], 'arm' + S); grp('hand' + S, J['elbow' + S], 'elbow' + S); grp('leg' + S, rig); grp('knee' + S, J['leg' + S], 'leg' + S); }
  // the sword: a holder in his paw (its turn and size stay the same whatever blade is in it), with markers at the grip end and the point
  const sword = J.sword = new THREE.Group(); sword.rotation.set(1.0, 0, 0); sword.scale.setScalar(1.3); J.handL.add(sword);
  sword.userData = { hilt: new THREE.Object3D(), tip: new THREE.Object3D(), blade: null, play(n) { this.blade?.userData.play?.(n); }, setFlash(v) { this.blade?.userData.setFlash?.(v); } }; sword.add(sword.userData.hilt, sword.userData.tip);
  root.userData = { J, rig, mats, bodyTris: tris, tris, pieces: pieces + 1, anim: animPip, loop: 'idle', act: null, actT: 0, face: 'neutral', blinkT: 2 };
  pipSetBlade(root, null);
  return root;
}
/* another blade in Pip's paw (null = his own Clover Blade). The mesh has its grip at the origin and its blade along +y, like
   makeCloverBlade(); it gets the same place, turn and size. The markers for the sword's trail move to the new blade's ends. */
function pipSetBlade(pip, mesh) {
  const u = pip.userData, h = u.J.sword, o = h.userData; mesh ||= makeCloverBlade(); if (o.blade === mesh) return mesh;
  const sh = o.blade && { cast: false, recv: false }; if (sh) { o.blade.traverse(c => { if (c.isMesh) { sh.cast ||= c.castShadow; sh.recv ||= c.receiveShadow; } }); h.remove(o.blade); }
  o.blade = mesh; h.add(mesh); mesh.updateWorldMatrix(true, true); if (sh) mesh.traverse(c => { if (c.isMesh) { c.castShadow = sh.cast; c.receiveShadow = sh.recv; } });
  const box = new THREE.Box3(), b1 = new THREE.Box3(), inv = h.matrixWorld.clone().invert(), M4 = new THREE.Matrix4();
  mesh.traverse(c => { if (c.isMesh && c.geometry.attributes.position) { c.geometry.computeBoundingBox(); box.union(b1.copy(c.geometry.boundingBox).applyMatrix4(M4.multiplyMatrices(inv, c.matrixWorld))); } });
  o.tip.position.set(0, box.max.y, 0); o.hilt.position.set(0, Math.min(.16, box.max.y * .3), 0);
  u.tris = u.bodyTris + (mesh.userData.tris || 0); return mesh;
}
/* something in his free paw (an item, or null to put it away). The mesh has its grip at the origin. */
function pipHold(pip, mesh) { const u = pip.userData; if (u.held && u.held !== mesh) u.J.handR.remove(u.held); u.held = mesh || null; if (mesh) u.J.handR.add(mesh); return mesh; }
/* the expression he pulls for a few seconds when nothing stronger is going on: MODELS.pipMood(pip, 'happy', 2) */
function pipMood(pip, face, seconds = 1.5) { if (FACES[face]) { pip.userData.mood = face; pip.userData.moodT = seconds; } }
function pipPlay(m, name) { PIPMOTION.play(m, name); }
function animPip(m, t, moving, dt) { PIPMOTION.anim(m, t, moving, dt); m.userData.mats.head.userData.u.uFace.value = FACES[m.userData.face] || FACES.neutral; }
const sm = x => x * x * (3 - 2 * x);

/* ======================= THORNBUG ======================= */
function makeThornbug() {
  const root = new THREE.Group(), parts = { legs: [] }; let tris = 0, pieces = 0;
  const bodyG = new THREE.Group(); root.add(bodyG); parts.body = bodyG;
  const b = new B(11);
  const SX = .95, SY = .72, SZ = 1.15, CY = .42;
  b.add(new THREE.SphereGeometry(1, 8, 4, 0, Math.PI * 2, 0, Math.PI / 2), P.shell, {
    pos: [0, CY, 0], scl: [SX, SY, SZ], vary: .14, shade: (c, n) => n.y > .85 ? P.shellL : (n.y < .35 ? P.shellD : null)
  });
  b.add(new THREE.CylinderGeometry(1, 1.02, .1, 8), P.shellD, { pos: [0, CY + .03, 0], scl: [SX + .04, 1, SZ + .04], rot: [0, Math.PI / 8, 0] });
  // centre seam over the dome
  const seam = []; for (let i = 0; i <= 6; i++) { const a = -Math.PI / 2 + i * Math.PI / 6; seam.push([0, CY + SY * Math.cos(a) + .015, SZ * Math.sin(a) * 1.0]); }
  for (let i = 0; i < 6; i++) b.box(seam[i], seam[i + 1], .035, .03, P.shellD, { vary: 0 });
  b.add(new THREE.SphereGeometry(1, 7, 4), P.belly, { pos: [0, .36, 0], scl: [.78, .26, .98] });
  // spikes on the dome, aligned to its normals
  const spot = [[0, 0]]; for (let i = 0; i < 6; i++) spot.push([.62, i * Math.PI / 3 + .3]); for (let i = 0; i < 8; i++) spot.push([1.12, i * Math.PI / 4]);
  for (const [th, ph] of spot) {
    const u = new V3(Math.sin(th) * Math.cos(ph), Math.cos(th), Math.sin(th) * Math.sin(ph));
    const p = new V3(u.x * SX, CY + u.y * SY, u.z * SZ);
    const n = new V3(u.x / SX, u.y / SY, u.z / SZ).normalize();
    const sz = th === 0 ? 1.25 : 1;
    b.add(new THREE.ConeGeometry(.075 * sz, .22 * sz, 4), P.spike, { pos: p.addScaledVector(n, .07 * sz).toArray(), quat: new Q().setFromUnitVectors(UP, n), shade: (c, nn) => nn.y > .3 ? P.spikeL : null });
  }
  bodyG.add(b.mesh(MAT.bug)); tris += b.tris; pieces++;
  // head + face
  const headG = new THREE.Group(); headG.position.set(0, .28, .98); bodyG.add(headG); parts.head = headG;
  const hb = new B(5), hs = new B(6);
  hs.add(new THREE.SphereGeometry(1, 6, 4), P.bugHead, { scl: [.38, .24, .3] });
  const tmp = new THREE.Mesh(hs.geometry());
  hb.p.push(...hs.p); hb.c.push(...hs.c);
  for (const sx of [-1, 1]) {
    const e = onSurface(tmp, sx * .15, .03);
    if (e) {
      decal(hb, e, new THREE.CircleGeometry(.075, 7), P.bugEye, .008, { scl: [1.2, .85, 1] });
      decal(hb, { ...e, p: e.p.clone().add(new V3(-sx * .015, -.008, 0)) }, new THREE.CircleGeometry(.032, 6), P.nose, .016);
      decal(hb, { ...e, p: e.p.clone().add(new V3(0, .055, 0)) }, new THREE.BoxGeometry(.17, .035, .01), P.nose, .022, { spin: sx * .38 });
    }
    hb.beam([sx * .08, -.12, .24], [sx * .02, -.22, .38], .035, .012, 4, P.leg);
  }
  headG.add(hb.mesh(MAT.bug)); tris += hb.tris; pieces++;
  // six legs (tripod gait)
  for (const sx of [-1, 1]) for (const [i, z] of [[0, .55], [1, 0], [2, -.55]].map(([i, z]) => [i, z])) {
    const g = new THREE.Group(); g.position.set(sx * .62, .34, z); bodyG.add(g);
    const lb = new B(20 + i);
    const knee = [sx * .42, .1, z * .25], foot = [sx * .56, -.34, z * .35];
    lb.beam([0, 0, 0], knee, .085, .075, 5, P.leg);
    lb.beam(knee, foot, .075, .05, 5, P.legD);
    g.add(lb.mesh(MAT.bug)); tris += lb.tris; pieces++;
    g.userData.phase = ((i + (sx > 0 ? 1 : 0)) % 2) * Math.PI; g.userData.sx = sx;
    parts.legs.push(g);
  }
  root.userData = { parts, tris, pieces, anim: animBug };
  return root;
}
function animBug(m, t, moving, dt) {
  const p = m.userData.parts; m.userData.blend = THREE.MathUtils.lerp(m.userData.blend || 0, moving ? 1 : 0, Math.min(1, dt * 6));
  const k = m.userData.blend;
  for (const g of p.legs) { const s = Math.sin(t * 9 + g.userData.phase); g.rotation.y = s * .35 * k; g.rotation.z = g.userData.sx * Math.max(0, Math.cos(t * 9 + g.userData.phase)) * .3 * k; }
  p.body.position.y = Math.abs(Math.sin(t * 9)) * .04 * k + Math.sin(t * 1.8) * .015;
  p.body.rotation.z = Math.sin(t * 9) * .03 * k;
  p.head.rotation.x = Math.sin(t * (k > .5 ? 9 : 3)) * .06;
}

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
  return bakeSit(m);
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
  return bakeSit(m);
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
  return bakeSit(m);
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
  return bakeSit(m);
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
  return bakeSit(m);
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
  return bakeSit(m);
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
  return bakeSit(m);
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
  return bakeSit(m);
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

/* ======================= CHARMS: Ember Acorn + Gale Feather (magic items for Pip). Each is a faceted game shape fitted to its sheet (B),
   sculpted dense (1.16 million triangles for the pair), painted from the art and baked back onto these game shapes and ONE shared atlas
   (nearest filtering). The atlas alpha is a glow mask (the acorn's cracks, the feather's soft glow); a swatch strip under the atlas holds
   the fire-trail and wind-ribbon colours read from the art. Paste after the other model code in app.js.
   Needs: THREE, TEX (window.__TEX with charms_atlas, charms_mesh, charms_rig), tex(key). Both face +z.
   makeEmberAcorn(): origin at the centre of the acorn body, 0.5 units tall (stem tip +.31, point -.20). anim = cracks pulse and flicker;
     play('throw') = tumble forward + a short trail of flame flecks streaming behind it (along userData.trailDir, default -z = behind
     a throw toward +z; the flecks live in the acorn's own space, so when the game moves the acorn forward they are left behind).
   makeGaleFeather(): origin at the middle of the quill, 0.9 units tall. anim = soft glow shimmer + a little flutter; the wind ribbons
     (an optional part: userData.ribbons, hide it with userData.showRibbons(false)) orbit the feather; play('gust') flares them out and
     streams them along userData.gustDir (default +x, as in the gust drawing), with a glow flash.
   setFlash(0..1) = hit tint (same as the creatures). Pickup spin and bob are left to the scene. ======================= */
let CHARMS_ATLAS = null, CHARMS_PARTS = null, CHARMS_RIG = null;
function charmsInit() {
  if (CHARMS_PARTS) return;
  CHARMS_ATLAS = tex('charms_atlas', 1); CHARMS_ATLAS.wrapS = CHARMS_ATLAS.wrapT = THREE.ClampToEdgeWrapping;
  CHARMS_RIG = JSON.parse(TEX.charms_rig); CHARMS_PARTS = charmsReadMesh();
}
function charmsReadMesh() {
  const s = atob(TEX.charms_mesh.slice(TEX.charms_mesh.indexOf(',') + 1)), a = new Uint8Array(s.length); for (let i = 0; i < s.length; i++) a[i] = s.charCodeAt(i);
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
const charmsTris = key => { const T = JSON.parse(TEX.charms_rig).tris; return key === 'acorn' ? T.acorn : T.feather + T.rib0 + T.rib1 + T.rib2 + T.shards; };
// Pip's baked look (art shading kept, uLit of the scene light, dithered fade) + hit flash + glow from the atlas alpha
// (255 = no glow, 55 = full). uGlow scales the glow, uTint is the glow's colour (warm ember / cool wind); opt.double = both sides, opt.clear = see-through (wind ribbons), opt.lit = scene light share.
function makeCharmsMat(opt = {}) {
  const m = new THREE.MeshLambertMaterial({ map: CHARMS_ATLAS, flatShading: true, side: opt.double ? THREE.DoubleSide : THREE.FrontSide,
    transparent: !!opt.clear, opacity: opt.clear ? opt.clear : 1, depthWrite: !opt.clear });
  m.userData.u = { uFade: { value: 1 }, uLit: { value: opt.lit ?? .3 }, uFlash: { value: 0 }, uGlow: { value: opt.glow ?? 0 }, uTint: { value: new THREE.Color(...(opt.tint || [.5, .32, .06])) } };
  m.onBeforeCompile = sh => {
    Object.assign(sh.uniforms, m.userData.u);
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', `#include <common>
uniform float uFade, uLit, uFlash, uGlow; uniform vec3 uTint;
float bay(vec2 p){ ivec2 q = ivec2(mod(p, 4.0)); int i = q.x + q.y * 4;
  float m[16] = float[16](0.,8.,2.,10.,12.,4.,14.,6.,3.,11.,1.,9.,15.,7.,13.,5.); return (m[i] + .5) / 16.; }`)
      .replace('#include <map_fragment>', `#include <map_fragment>
float gm = clamp((1. - sampledDiffuseColor.a) / .784, 0., 1.); diffuseColor.a = opacity;
if (uFade < .999 && bay(gl_FragCoord.xy) > uFade) discard;`)
      .replace('#include <opaque_fragment>', `outgoingLight = mix(diffuseColor.rgb, outgoingLight, uLit);
outgoingLight += (diffuseColor.rgb * 1.2 + uTint) * gm * uGlow;
outgoingLight = mix(outgoingLight, vec3(1., .38, .16), uFlash * .6);
#include <opaque_fragment>`);
  };
  m.customProgramCacheKey = () => 'charmsBake' + (opt.double ? 'D' : '') + (opt.clear ? 'C' : '');
  return bakeSit(m);
}
const _charmsV = new THREE.Vector3(), _charmsQ = new THREE.Quaternion(), _charmsE = new THREE.Euler();
/* ---------------- Ember Acorn ---------------- */
const CHARMS_FLECKS = 36;
function makeEmberAcorn() {
  charmsInit();
  const root = new THREE.Group(), body = new THREE.Group(); body.rotation.order = 'ZXY'; root.add(body);
  const mat = makeCharmsMat({ glow: .7 }), P = CHARMS_PARTS.acorn; body.add(new THREE.Mesh(P.geo, mat));
  // flame flecks: one merged mesh of small faceted diamonds, positions rewritten each frame; colour = trail swatch by age (hot -> cool)
  const N = CHARMS_FLECKS, pos = new Float32Array(N * 24 * 3), uv = new Float32Array(N * 24 * 2), nrm = new Float32Array(N * 24 * 3).fill(.577);
  const fg = new THREE.BufferGeometry(); fg.setAttribute('position', new THREE.BufferAttribute(pos, 3)); fg.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
  fg.setAttribute('normal', new THREE.BufferAttribute(nrm, 3)); fg.setAttribute('color', new THREE.BufferAttribute(new Uint8Array(N * 24 * 3).fill(255), 3, true));
  fg.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 4);
  const fmat = makeCharmsMat({ glow: .3, lit: .1 }), trail = new THREE.Mesh(fg, fmat); trail.frustumCulled = false; root.add(trail);
  const flecks = []; for (let i = 0; i < N; i++) flecks.push({ on: false, p: new THREE.Vector3(), v: new THREE.Vector3(), age: 0, life: 1, s: 0, q: new THREE.Quaternion() });
  root.userData = { body, mat, fmat, trail, flecks, emit: 0, act: null, actT: 0, spin: 0, trailDir: new THREE.Vector3(0, 0, -1), trailSpeed: 2.4,
    tris: P.tris, fxTris: N * 8, pieces: 2,       // fxTris: the flame-fleck trail, drawn only while it is alight
    anim: (m, t, moving, dt) => charmsAnimAcorn(root, t, dt),
    play: name => { if (name === 'throw') { const u = root.userData; u.act = 'throw'; u.actT = 0; u.emit = 0; } },
    setFlash: v => { mat.userData.u.uFlash.value = Math.max(0, Math.min(1, v)); } };
  return root;
}
const _charmsX = new THREE.Vector3(1, 0, 0), _charmsD = new THREE.Vector3(), _charmsR = new THREE.Quaternion();
function charmsAlign(q, dir, roll) { _charmsD.copy(dir).normalize(); q.setFromUnitVectors(_charmsX, _charmsD); q.multiply(_charmsR.setFromAxisAngle(_charmsX, roll)); }
const CHARMS_OCTA = [[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]];
const CHARMS_OCTA_FACES = [[0, 2, 4], [2, 1, 4], [1, 3, 4], [3, 0, 4], [2, 0, 5], [1, 2, 5], [3, 1, 5], [0, 3, 5]];
function charmsAnimAcorn(root, t, dt) {
  const u = root.userData, P = u.pose, R = CHARMS_RIG;     // u.pose = test hook { t, act, at, still, tumble:[rx,ry,rz] }
  const tt = P && P.t !== undefined ? P.t : t;
  // cracks: a slow pulse with a quick flicker on top
  u.mat.userData.u.uGlow.value = P && P.still ? .55 : .55 + .28 * Math.sin(tt * 2.6) + .1 * Math.sin(tt * 9.3 + 1.7) * Math.sin(tt * 3.1);
  // throw: tip forward (cap leading, as in the throw drawing) and spin fast about its own axis while the flame trail streams out
  let k = 0, at = 0; const act = P && P.act ? P.act : u.act;
  if (act === 'throw') {
    if (P && P.act) at = P.at; else { u.actT += dt; at = u.actT; if (at > 1.15) u.act = null; }
    k = Math.min(1, at / .12) * Math.min(1, Math.max(0, (1.15 - at) / .25));
  }
  if (P && P.tumble) u.body.rotation.set(P.tumble[0], P.tumble[1], P.tumble[2]);
  else {
    if (!P) u.spin += dt * (1.2 + 13 * k);
    u.body.rotation.set(.6 * k, P ? (P.spin || 0) : u.spin * (k > 0 ? 1 : 0) % (Math.PI * 2), 0);
    if (k === 0 && !P) { u.spin = 0; u.body.rotation.y = 0; }
  }
  // flecks: spawn while throwing, drift along trailDir, rise a little, shrink and cool from yellow-white to deep orange
  const F = u.flecks;
  if (P && P.act === 'throw') {            // frozen frame for the proof pictures: lay out a trail as it would be at time at
    const rng = i => { const x = Math.sin(i * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };
    for (let i = 0; i < F.length; i++) {
      const f = F[i], born = i * .024, age = at - born; f.life = .38 + .22 * rng(i);
      f.on = age > 0 && age < f.life; if (!f.on) continue; f.age = age;
      const sp = 1 - Math.exp(-2.2 * age);    // the same drag as the live trail
      f.p.set((rng(i + 7) - .5) * .13, (rng(i + 3) - .5) * .13 + age * age * .2 + sp * .12, (rng(i + 5) - .5) * .13).addScaledVector(u.trailDir, sp / 2.2 * u.trailSpeed * (.75 + .5 * rng(i + 9)));
      f.s = .026 + .03 * rng(i + 11); charmsAlign(f.q, u.trailDir, rng(i) * 6);
    }
  } else {
    if (k > .2) { u.emit += dt * 45; while (u.emit >= 1) { u.emit -= 1; const f = F.find(x => !x.on); if (!f) break;
      f.on = true; f.age = 0; f.life = .38 + Math.random() * .25; f.s = .026 + Math.random() * .03;
      f.p.set((Math.random() - .5) * .14, (Math.random() - .5) * .14, (Math.random() - .5) * .14);
      f.v.copy(u.trailDir).multiplyScalar(u.trailSpeed * (.75 + .5 * Math.random())).add(_charmsV.set((Math.random() - .5) * .5, .25 + Math.random() * .3, (Math.random() - .5) * .5));
      charmsAlign(f.q, f.v, Math.random() * 6); } }
    for (const f of F) if (f.on) { f.age += dt; if (f.age >= f.life) { f.on = false; continue; } f.p.addScaledVector(f.v, dt); f.v.multiplyScalar(Math.max(0, 1 - 2.2 * dt)); f.v.y += .4 * dt; }
  }
  const pos = u.trail.geometry.attributes.position.array, uv = u.trail.geometry.attributes.uv.array, TU = R.trailUV;
  for (let i = 0; i < F.length; i++) {
    const f = F[i], a = f.on ? f.age / f.life : 1, s = f.on ? f.s * Math.pow(1 - a, .6) : 0, c = TU[Math.min(TU.length - 1, Math.floor(a * TU.length))];
    for (let j = 0; j < 8; j++) for (let e = 0; e < 3; e++) {
      const o = (i * 24 + j * 3 + e), q = CHARMS_OCTA[CHARMS_OCTA_FACES[j][e]];
      _charmsV.set(q[0] * s * 2.2, q[1] * s, q[2] * s * .7).applyQuaternion(f.q).add(f.p);     // stretched along the trail
      pos[o * 3] = _charmsV.x; pos[o * 3 + 1] = _charmsV.y; pos[o * 3 + 2] = _charmsV.z; uv[o * 2] = c[0]; uv[o * 2 + 1] = c[1];
    }
  }
  u.trail.geometry.attributes.position.needsUpdate = true; u.trail.geometry.attributes.uv.needsUpdate = true; u.trail.visible = F.some(f => f.on);
}
/* ---------------- Gale Feather ---------------- */
function makeGaleFeather() {
  charmsInit();
  const root = new THREE.Group(), body = new THREE.Group(), ribbons = new THREE.Group(); root.add(body); root.add(ribbons);
  const COOL = [.16, .3, .45], mat = makeCharmsMat({ double: true, glow: .3, tint: COOL }), rmat = makeCharmsMat({ double: true, clear: .8, glow: .4, lit: .2, tint: COOL });
  body.add(new THREE.Mesh(CHARMS_PARTS.feather.geo, mat));
  const ribs = [];
  for (const n of ['rib0', 'rib1', 'rib2', 'shards']) { const g = new THREE.Group(), me = new THREE.Mesh(CHARMS_PARTS[n].geo, rmat); me.renderOrder = 2; g.add(me); ribbons.add(g); ribs.push(g); }
  root.userData = { body, ribbons, ribs, mat, rmat, act: null, actT: 0, orbit: 0, gustDir: new THREE.Vector3(1, 0, 0),
    tris: charmsTris('feather'), pieces: 5,
    anim: (m, t, moving, dt) => charmsAnimFeather(root, t, dt),
    play: name => { if (name === 'gust') { const u = root.userData; u.act = 'gust'; u.actT = 0; } },
    showRibbons: on => { ribbons.visible = on; },
    setFlash: v => { mat.userData.u.uFlash.value = rmat.userData.u.uFlash.value = Math.max(0, Math.min(1, v)); } };
  return root;
}
function charmsAnimFeather(root, t, dt) {
  const u = root.userData, P = u.pose;                     // u.pose = test hook { t, act, at, still }
  const tt = P && P.t !== undefined ? P.t : t, still = P && P.still;
  let k = 0; const act = P && P.act ? P.act : u.act;
  if (act === 'gust') {
    let at; if (P && P.act) at = P.at; else { u.actT += dt; at = u.actT; if (at > 1.0) u.act = null; }
    k = Math.min(1, at / .1) * Math.min(1, Math.max(0, (1.0 - at) / .45));
  }
  // feather: soft shimmer and a little flutter (it leans into the gust)
  u.mat.userData.u.uGlow.value = still ? .3 : .28 + .07 * Math.sin(tt * 2.1) + .5 * k;
  u.body.rotation.set(still ? 0 : Math.sin(tt * 1.7) * .04, still ? 0 : Math.sin(tt * 1.1) * .06, still ? 0 : Math.sin(tt * 2.3) * .035 - .1 * k);
  // ribbons: orbit the feather, each at its own pace and bob; the gust spins them up, flares them out and streams them along gustDir
  if (!P) u.orbit += dt * (1.1 + 5 * k);
  const orb = P ? (P.orbit || 0) : u.orbit;
  u.ribbons.rotation.y = still ? 0 : orb;
  u.ribs.forEach((g, i) => {
    const lag = Math.max(0, k - i * .08), fl = still ? 0 : lag;
    g.rotation.y = still ? 0 : Math.sin(tt * (.7 + i * .23) + i) * .25 + orb * (i % 2 ? .35 : -.2);
    g.position.set(0, still ? 0 : Math.sin(tt * (1.3 + i * .4) + i * 2) * .025, 0);
    g.scale.set(1 + .55 * fl, 1 + .2 * fl, 1 + .55 * fl); g.rotation.z = (i % 2 ? .35 : -.3) * fl;
  });
  // stream: offset in the feather's own frame along gustDir (undo the orbit so the stream keeps its direction)
  _charmsV.copy(u.gustDir).multiplyScalar(.12 * k).applyAxisAngle(THREE.Object3D.DEFAULT_UP, -u.ribbons.rotation.y);
  u.ribs.forEach((g, i) => g.position.addScaledVector(_charmsV, 1 + i * .25));
  u.rmat.userData.u.uGlow.value = .4 + .6 * k; u.rmat.opacity = .8 + .15 * k;
}
const CHARMS_LIST = [
  { key: 'emberAcorn', label: 'Ember Acorn', make: makeEmberAcorn, get tris() { return charmsTris('acorn'); }, acts: ['throw'] },
  { key: 'galeFeather', label: 'Gale Feather', make: makeGaleFeather, get tris() { return charmsTris('feather'); }, acts: ['gust'] }
];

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
  return bakeSit(m);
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

/* ======================= FINDS: Treasure Chest, Mossy Pedestal, Sparkle Ring, Cracked Boulder (findable things for Pip's world).
   Fitted to the user's findables sheet (A, the clearer one), sculpted dense (2.0 million triangles for the group), painted from the art
   and baked back onto these faceted game shapes and ONE shared atlas (nearest filtering). The atlas alpha is a glow mask (the pedestal's
   disc, the boulder's crack window); a swatch strip under the atlas holds the light colours read from the art (chest burst, sparkle
   ring and stars, pedestal light, the boulder's hidden light), used by the additive effect meshes. Paste after the other model code in app.js.
   Needs: THREE, TEX (window.__TEX with finds_atlas, finds_mesh, finds_rig), tex(key). Everything faces +z, base at y = 0.
   makeTreasureChest(): 0.9 units wide. The lid is its own rigid part hinged at the back (userData.lidPivot).
     play('open') = the lid swings open over 0.6 s and a golden light burst pours out (rays + sparkle bits), then glows softly while open;
     play('close') = the lid shuts (0.45 s) and the light goes out.
   makePedestal(): 0.9 units tall. userData.itemAnchor (an Object3D above the glowing disc, where the drawing's acorn floats): parent a
     Star Compass or Ember Acorn there; anim() bobs and slowly spins whatever is on it, the disc and its light pulse.
   makeSparkleRing(): the glowing pickup ring, 1.0 units across, base at y = 0.01, with the drawn stars (they always face the camera).
     anim = slow turn + pulse + twinkle. play('collect') = bursts outward and fades (0.7 s), then stays hidden; play('reset') shows it again.
   makeCrackedBoulder(): 1.2 units tall, 5 chunks. anim = the crack's light pulses. play('break') = the chunks fly outward, fall, tumble and
     fade (1.3 s), leaving the hidden light; userData.secretAnchor marks where the hidden thing sits (parent an item there);
     play('reset') puts the boulder back together.
   setFlash(0..1) = hit tint (same as the creatures), setFade(0..1) = dithered fade. ======================= */
let FINDS_ATLAS = null, FINDS_PARTS = null, FINDS_RIG = null;
const FINDS_FX = ['cburst', 'cspark', 'rring', 'rstar', 'rsq', 'bglow', 'bstar'];
function findsInit() {
  if (FINDS_PARTS) return;
  FINDS_ATLAS = tex('finds_atlas', 1); FINDS_ATLAS.wrapS = FINDS_ATLAS.wrapT = THREE.ClampToEdgeWrapping;
  FINDS_RIG = JSON.parse(TEX.finds_rig); FINDS_PARTS = findsReadMesh();
}
function findsReadMesh() {
  const s = atob(TEX.finds_mesh.slice(TEX.finds_mesh.indexOf(',') + 1)), a = new Uint8Array(s.length); for (let i = 0; i < s.length; i++) a[i] = s.charCodeAt(i);
  const dv = new DataView(a.buffer), n = dv.getUint32(4, true), out = {}; let o = 8;
  for (let k = 0; k < n; k++) {
    let name = ''; for (let i = 0; i < 8; i++) if (a[o + i]) name += String.fromCharCode(a[o + i]); o += 8;
    const nv = dv.getUint32(o, true), nt = dv.getUint32(o + 4, true); o += 8;
    const pos = new Float32Array(nv * 3), uv = new Float32Array(nv * 2), idx = new Uint16Array(nt * 3);
    for (let i = 0; i < nv * 3; i++, o += 2) pos[i] = dv.getInt16(o, true) / 8192;
    for (let i = 0; i < nv * 2; i++, o += 2) uv[i] = dv.getUint16(o, true) / 65535;
    for (let i = 0; i < nt * 3; i++, o += 2) idx[i] = dv.getUint16(o, true);
    const col = new Uint8Array(nv * 3).fill(255), bright = new Float32Array(nv).fill(1);
    if (FINDS_FX.includes(name)) { for (let i = 0; i < nv; i++) { col[i * 3] = col[i * 3 + 1] = col[i * 3 + 2] = a[o + i]; bright[i] = a[o + i] / 255; } o += nv; }   // effect brightness per vertex
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
    g.setAttribute('color', new THREE.BufferAttribute(col, 3, true));   // effect brightness; also lets "Show triangles" find these meshes
    g.setIndex(new THREE.BufferAttribute(idx, 1)); g.computeVertexNormals(); g.computeBoundingSphere();
    out[name] = { geo: g, tris: nt, pos, uv, idx, bright };
  }
  return out;
}
const findsTris = names => names.reduce((s, n) => s + FINDS_PARTS[n].tris, 0);
// Pip's baked look (art shading kept, uLit of the scene light, dithered fade) + hit flash + glow from the atlas alpha (255 = none, 55 = full).
// uGlow scales the glow, uTint is its colour.
function makeFindsMat(opt = {}) {
  const m = new THREE.MeshLambertMaterial({ map: FINDS_ATLAS, flatShading: true });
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
  m.customProgramCacheKey = () => 'findsBake';
  return bakeSit(m);
}
// additive light (rays, ring, stars, glows): colour = the swatch read from the art, times the per-vertex brightness, times uAmt
function makeFindsFxMat(amt = 1) {
  const m = new THREE.MeshBasicMaterial({ map: FINDS_ATLAS, vertexColors: true, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide, fog: false });
  m.userData.u = { uFade: { value: 1 }, uAmt: { value: amt } };
  m.onBeforeCompile = sh => {
    Object.assign(sh.uniforms, m.userData.u);
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', '#include <common>\nuniform float uFade, uAmt;')
      .replace('#include <opaque_fragment>', 'outgoingLight *= uAmt * uFade; diffuseColor.a = 1.;\n#include <opaque_fragment>');
  };
  m.customProgramCacheKey = () => 'findsFx';
  return m;
}
// camera-facing sprites (stars, sparkle squares) merged into one mesh: the vertices are rebuilt each frame from the last camera seen
const _findsQ = new THREE.Quaternion(), _findsQ2 = new THREE.Quaternion(), _findsV = new THREE.Vector3(), _findsX = new THREE.Vector3(), _findsY = new THREE.Vector3();
function makeFindsSprites(list, mat) {
  // list: [{ tmpl, p: Vector3, sx, sy, k }]  (k = brightness scale)
  let nv = 0, nt = 0; for (const s of list) { const T = FINDS_PARTS[s.tmpl]; nv += T.pos.length / 3; nt += T.tris; }
  const pos = new Float32Array(nv * 3), uv = new Float32Array(nv * 2), col = new Uint8Array(nv * 3), idx = new Uint16Array(nt * 3);
  let ov = 0, ot = 0;
  for (const s of list) { const T = FINDS_PARTS[s.tmpl], n = T.pos.length / 3; s.o = ov; s.n = n; s.T = T;
    uv.set(T.uv, ov * 2); for (let i = 0; i < n; i++) col[(ov + i) * 3] = col[(ov + i) * 3 + 1] = col[(ov + i) * 3 + 2] = Math.round(T.bright[i] * 255 * Math.min(1, s.k ?? 1));
    for (let i = 0; i < T.idx.length; i++) idx[ot + i] = T.idx[i] + ov; ov += n; ot += T.idx.length; }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
  g.setAttribute('color', new THREE.BufferAttribute(col, 3, true)); g.setIndex(new THREE.BufferAttribute(idx, 1)); g.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 3);
  const mesh = new THREE.Mesh(g, mat); mesh.frustumCulled = false; mesh.renderOrder = 4;
  mesh.userData = { list, camQ: new THREE.Quaternion(), tris: nt };
  mesh.onBeforeRender = (r, sc, cam) => { mesh.userData.camQ.copy(cam.quaternion); };
  return mesh;
}
function findsUpdateSprites(mesh, scaleFn) {
  const u = mesh.userData, pa = mesh.geometry.attributes.position.array;
  mesh.parent.getWorldQuaternion(_findsQ); _findsQ2.copy(_findsQ).invert().multiply(u.camQ);   // camera orientation in the sprites' frame
  _findsX.set(1, 0, 0).applyQuaternion(_findsQ2); _findsY.set(0, 1, 0).applyQuaternion(_findsQ2);
  u.list.forEach((s, j) => { const T = s.T.pos, k = scaleFn ? scaleFn(s, j) : 1;
    for (let i = 0; i < s.n; i++) { const x = T[i * 3] * s.sx * k, y = T[i * 3 + 1] * s.sy * k, o = (s.o + i) * 3;
      pa[o] = s.p.x + _findsX.x * x + _findsY.x * y; pa[o + 1] = s.p.y + _findsX.y * x + _findsY.y * y; pa[o + 2] = s.p.z + _findsX.z * x + _findsY.z * y; } });
  mesh.geometry.attributes.position.needsUpdate = true;
}
const findsEaseBack = x => 1 - Math.pow(1 - x, 2.6) + .07 * Math.sin(Math.PI * Math.max(0, Math.min(1, (x - .55) / .45)));   // eases out, a small swing past and back
/* ---------------- Treasure Chest ---------------- */
function makeTreasureChest() {
  findsInit();
  const R = FINDS_RIG, P = FINDS_PARTS, root = new THREE.Group(), mat = makeFindsMat();
  root.add(new THREE.Mesh(P.cbody.geo, mat));
  const lidPivot = new THREE.Group(); lidPivot.position.set(...R.hinge); root.add(lidPivot); lidPivot.add(new THREE.Mesh(P.clid.geo, mat));
  const burst = new THREE.Group(), rayMat = makeFindsFxMat(0), sparkMat = makeFindsFxMat(0); root.add(burst);
  const rays = new THREE.Mesh(P.cburst.geo, rayMat); rays.renderOrder = 3; burst.add(rays);
  const sparks = new THREE.Mesh(P.cspark.geo, sparkMat); sparks.renderOrder = 3; burst.add(sparks);
  burst.visible = false;
  root.userData = { lidPivot, burst, rays, sparks, mat, rayMat, sparkMat, ang: 0, light: 0, act: null, actT: 0, from: 0,
    tris: findsTris(['cbody', 'clid']), fxTris: findsTris(['cburst', 'cspark']), pieces: 2,   // fxTris: the light burst, drawn only while open
    anim: (m, t, moving, dt) => findsAnimChest(root, t, dt),
    play: name => { const u = root.userData; if (name === 'open' || name === 'close') { u.act = name; u.actT = 0; u.from = u.ang; u.fromL = u.light; } },
    setFade: v => { mat.userData.u.uFade.value = v; rayMat.userData.u.uFade.value = sparkMat.userData.u.uFade.value = v; },
    setFlash: v => { mat.userData.u.uFlash.value = Math.max(0, Math.min(1, v)); } };
  return root;
}
function findsChestState(act, a, from, fromL, OPEN) {
  if (act === 'open') {
    const x = Math.min(1, a / .6), ang = from + (OPEN - from) * findsEaseBack(x);
    // light: pours out as the lid clears the rim, peaks as it lands, settles to a soft glow
    const light = a < .15 ? fromL * (1 - a / .15) : a < .6 ? (a - .15) / .45 * 1.4 : .75 + .65 * Math.exp(-(a - .6) * 3.2);
    return [ang, light, a > 2.5];
  }
  const x = Math.min(1, a / .45); return [from * (1 - x * x), fromL * Math.max(0, 1 - a / .22), x >= 1];
}
function findsAnimChest(root, t, dt) {
  const u = root.userData, R = FINDS_RIG, P = u.pose, OPEN = R.openAng;   // u.pose = test hook { ang, light, t } or { act, at, t }
  if (P && P.act) [u.ang, u.light] = findsChestState(P.act, P.at, P.act === 'open' ? 0 : OPEN, P.act === 'open' ? 0 : .75, OPEN);
  else if (P) { u.ang = P.ang ?? 0; u.light = P.light ?? 0; }
  else if (u.act) { u.actT += dt; let done; [u.ang, u.light, done] = findsChestState(u.act, u.actT, u.from, u.fromL, OPEN); if (done) u.act = null; }
  else if (u.ang > .01) u.light = .75;
  const tt = P && P.t !== undefined ? P.t : t;
  u.lidPivot.rotation.x = -u.ang;
  const L = u.light; u.burst.visible = L > .01;
  if (u.burst.visible) {
    const sh = 1 + .1 * Math.sin(tt * 5.1) + .06 * Math.sin(tt * 11.7 + 1);
    u.rayMat.userData.u.uAmt.value = L * .32 * sh; u.sparkMat.userData.u.uAmt.value = Math.min(1.2, L) * (.7 + .3 * Math.sin(tt * 7));
    const grow = Math.min(1, .35 + .65 * Math.min(1, L)); u.rays.scale.set(grow, grow, grow);
    u.rays.position.set(0, R.burstSrc[1] * (1 - grow), R.burstSrc[2] * (1 - grow));
    u.burst.rotation.y = .05 * Math.sin(tt * .9);
    u.sparks.position.y = ((tt * .12) % .2) - .1;     // the sparkle bits drift up and around
  }
}
/* ---------------- Mossy Pedestal ---------------- */
function makePedestal() {
  findsInit();
  const R = FINDS_RIG, P = FINDS_PARTS, root = new THREE.Group(), mat = makeFindsMat({ glow: .9, tint: [.5, .36, .1] });
  root.add(new THREE.Mesh(P.pstone.geo, mat));
  const itemAnchor = new THREE.Object3D(); itemAnchor.name = 'itemAnchor'; itemAnchor.position.set(0, R.anchorY, 0); root.add(itemAnchor);
  root.userData = { mat, itemAnchor, spin: 0,
    tris: P.pstone.tris, pieces: 1,
    anim: (m, t, moving, dt) => findsAnimPedestal(root, t, dt),
    play: () => {},
    setFade: v => { mat.userData.u.uFade.value = v; },
    setFlash: v => { mat.userData.u.uFlash.value = Math.max(0, Math.min(1, v)); } };
  return root;
}
function findsAnimPedestal(root, t, dt) {
  const u = root.userData, P = u.pose, tt = P && P.t !== undefined ? P.t : t, R = FINDS_RIG;
  const s = Math.sin(tt * 2.1);
  u.itemAnchor.position.y = R.anchorY + .045 * s;
  if (!P) u.spin += dt * .8; u.itemAnchor.rotation.y = P ? (P.spin || 0) : u.spin;
  u.mat.userData.u.uGlow.value = .75 + .25 * s;
}
/* ---------------- Sparkle Ring ---------------- */
function makeSparkleRing() {
  findsInit();
  const R = FINDS_RIG, P = FINDS_PARTS, root = new THREE.Group(), spin = new THREE.Group(); spin.position.y = .01; root.add(spin);
  const rmat = makeFindsFxMat(1), ring = new THREE.Mesh(P.rring.geo, rmat); ring.renderOrder = 3; spin.add(ring);
  const smat = makeFindsFxMat(1), list = [];
  for (const [x, y, z, w, h] of R.stars) list.push({ tmpl: 'rstar', p: new THREE.Vector3(x, y, z), p0: new THREE.Vector3(x, y, z), sx: w, sy: h });
  for (const [x, y, z] of R.squares) list.push({ tmpl: 'rsq', p: new THREE.Vector3(x, y, z), p0: new THREE.Vector3(x, y, z), sx: .035, sy: .035, k: .9 });
  const stars = makeFindsSprites(list, smat); root.add(stars);
  root.userData = { spin, ring, stars, rmat, smat, act: null, actT: 0, collected: false,
    tris: P.rring.tris + stars.userData.tris, pieces: 2,
    anim: (m, t, moving, dt) => findsAnimRing(root, t, dt),
    play: name => { const u = root.userData; if (name === 'collect' && !u.collected) { u.act = 'collect'; u.actT = 0; } if (name === 'reset') { u.act = null; u.collected = false; root.visible = true; } },
    setFade: v => { rmat.userData.u.uFade.value = smat.userData.u.uFade.value = v; },
    setFlash: () => {} };
  return root;
}
function findsAnimRing(root, t, dt) {
  const u = root.userData, P = u.pose, tt = P && P.t !== undefined ? P.t : t;   // u.pose = test hook { t, act, at, still }
  let k = 0; const act = P && P.act ? P.act : u.act;
  if (act === 'collect') {
    let at; if (P && P.act) at = P.at; else { u.actT += dt; at = u.actT; if (at > .7) { u.act = null; u.collected = true; } }
    k = Math.min(1, at / .7);
  }
  if (u.collected && !(P && P.act)) { root.visible = false; return; }
  const still = P && P.still, pulse = still ? 0 : Math.sin(tt * 3.1);
  u.spin.rotation.y = still ? 0 : tt * .6;
  const out = 1 - Math.pow(1 - k, 3), fade = Math.pow(1 - k, 1.6);
  u.spin.scale.setScalar(1 + 1.3 * out);
  u.rmat.userData.u.uAmt.value = (.9 + .12 * pulse) * fade * (1 + .8 * Math.sin(Math.PI * Math.min(1, k * 2.5)));
  u.smat.userData.u.uAmt.value = (.95 + .05 * pulse) * fade;
  for (const s of u.stars.userData.list) s.p.set(s.p0.x * (1 + 1.6 * out), s.p0.y + .5 * out, s.p0.z * (1 + 1.6 * out));
  findsUpdateSprites(u.stars, (s, j) => still ? 1 : (.82 + .18 * Math.sin(tt * 4.3 + j * 1.9)) * (1 + .4 * out));
}
/* ---------------- Cracked Boulder ---------------- */
function makeCrackedBoulder() {
  findsInit();
  const R = FINDS_RIG, P = FINDS_PARTS, root = new THREE.Group(), mat = makeFindsMat({ glow: .8, tint: [.55, .3, .04] }), chunks = [];
  for (let i = 0; i < 5; i++) { const m = new THREE.Mesh(P['b' + i].geo, mat); m.position.set(...R.chunks[i]); m.userData.home = m.position.clone(); root.add(m); chunks.push(m); }
  const core = new THREE.Group(); core.position.set(...R.core); root.add(core);
  const gmat = makeFindsFxMat(.8), glow = new THREE.Mesh(P.bglow.geo, gmat); glow.renderOrder = 3; core.add(glow);
  const smat = makeFindsFxMat(1), star = makeFindsSprites([{ tmpl: 'bstar', p: new THREE.Vector3(...R.starPos), sx: .2, sy: .23 }], smat); core.add(star);
  const secretAnchor = new THREE.Object3D(); secretAnchor.name = 'secretAnchor'; core.add(secretAnchor);
  root.userData = { chunks, core, glow, star, mat, gmat, smat, secretAnchor, act: null, actT: 0, broken: false,
    tris: findsTris(['b0', 'b1', 'b2', 'b3', 'b4']) + P.bglow.tris + P.bstar.tris, pieces: 7,
    anim: (m, t, moving, dt) => findsAnimBoulder(root, t, dt),
    play: name => { const u = root.userData; if (name === 'break' && !u.broken) { u.act = 'break'; u.actT = 0; } if (name === 'reset') { u.act = null; u.broken = false; findsBoulderPose(root, 0); } },
    setFade: v => { mat.userData.u.uFade.value = v; gmat.userData.u.uFade.value = smat.userData.u.uFade.value = v; },
    setFlash: v => { mat.userData.u.uFlash.value = Math.max(0, Math.min(1, v)); } };
  return root;
}
// the break at time a (0 = whole): each chunk flies out from the hidden light, falls under gravity, bounces once, tumbles and fades
const _findsAx = new THREE.Vector3();
function findsBoulderPose(root, a) {
  const u = root.userData, c = u.core.position;
  u.chunks.forEach((m, i) => {
    const h = m.userData.home; m.visible = a < 1.3;
    if (a <= 0) { m.position.copy(h); m.rotation.set(0, 0, 0); return; }
    _findsV.set(h.x - c.x, 0, h.z - c.z); if (_findsV.lengthSq() < 1e-4) _findsV.set(Math.sin(i * 2.4), 0, Math.cos(i * 2.4)); _findsV.normalize();
    const sp = 1.5 + .25 * Math.sin(i * 3.7), vy = 1.3 + .5 * (h.y - c.y) + .2 * Math.cos(i * 1.3), g = 7;
    let y = h.y + vy * a - .5 * g * a * a; const yMin = .12;
    if (y < yMin) { y = yMin + Math.abs(y - yMin) * .15; }
    m.position.set(h.x + _findsV.x * sp * a, y, h.z + _findsV.z * sp * a);
    _findsAx.set(_findsV.z, .3 * Math.sin(i), -_findsV.x).normalize(); m.quaternion.setFromAxisAngle(_findsAx, a * (3.2 + i * .4));
  });
  u.mat.userData.u.uFade.value = a <= .45 ? 1 : Math.max(0, 1 - (a - .45) / .8);
}
function findsAnimBoulder(root, t, dt) {
  const u = root.userData, P = u.pose, tt = P && P.t !== undefined ? P.t : t;   // u.pose = test hook { t, act, at, still }
  let a = 0; const act = P && P.act ? P.act : u.act;
  if (act === 'break') { if (P && P.act) a = P.at; else { u.actT += dt; a = u.actT; if (a > 1.35) { u.act = null; u.broken = true; } } }
  else if (u.broken) a = 1.35;
  if (act === 'break' || u.broken || (P && P.act)) findsBoulderPose(root, a);
  const pulse = P && P.still ? 0 : Math.sin(tt * 2.4) * .5 + Math.sin(tt * 6.1 + 1) * .15, flare = a > 0 ? Math.min(1, a / .15) * (1 + Math.exp(-a * 2.5)) : 0;
  u.mat.userData.u.uGlow.value = .75 + .25 * pulse;
  u.gmat.userData.u.uAmt.value = .7 + .2 * pulse + .9 * flare; u.smat.userData.u.uAmt.value = 1;
  u.glow.scale.setScalar(1 + .8 * flare);
  findsUpdateSprites(u.star, () => (P && P.still ? 1 : .9 + .12 * Math.sin(tt * 4.4)) * (1 + .9 * flare));
}
const FINDS_LIST = [
  { key: 'treasureChest', label: 'Treasure Chest', make: makeTreasureChest, get tris() { findsInit(); return findsTris(['cbody', 'clid']); }, acts: ['open', 'close'] },
  { key: 'pedestal', label: 'Mossy Pedestal', make: makePedestal, get tris() { findsInit(); return FINDS_PARTS.pstone.tris; }, acts: [] },
  { key: 'sparkleRing', label: 'Sparkle Ring', make: makeSparkleRing, get tris() { findsInit(); return FINDS_PARTS.rring.tris + 4 * FINDS_PARTS.rstar.tris + 3 * FINDS_PARTS.rsq.tris; }, acts: ['collect', 'reset'] },
  { key: 'crackedBoulder', label: 'Cracked Boulder', make: makeCrackedBoulder, get tris() { findsInit(); return findsTris(['b0', 'b1', 'b2', 'b3', 'b4', 'bglow', 'bstar']); }, acts: ['break', 'reset'] }
];

/* ======================= FLORA: Oak, Birch, Pine, Mossy Boulder, Small Rock, Flower Bush (world props for Clover Hill) =======================
   Each fitted to its one three-quarter drawing on refs/batch6/environment_kit_b.png, sculpted dense (1.61 million triangles for the six),
   painted straight from the drawing, then baked onto these small game meshes and ONE shared atlas (nearest filtering).
   Every prop is ONE mesh (trunk and canopy together) sharing one cached geometry, so they instance cheaply. Feet / base at y = 0, front +z.
   Needs: THREE, window.__TEX (keys flora_atlas, flora_mesh, flora_rig), tex(key). Paste after the other model code in app.js.
   makeFloraOak(), makeFloraBirch(), makeFloraPine()  (trees, 4.5 / 4.5 / 5 units tall)
   makeFloraMossyBoulder(), makeFloraSmallRock()       (1.6 / 0.7 units tall, no motion)
   makeFloraFlowerBush()                                 (1.2 units tall)
   They replace the old hand-made makeOak / makePine (named with the flora prefix so both can live in app.js until the old ones go).
   root.userData:
     tris, pieces (1), mat (the prop's material: uFade for the camera dither fade), setFade(v), setFlash(v),
     anim(root, t, moving, dt): very gentle sway of the canopy / bush (a sway weight per vertex: trunk and rocks never move),
       per-prop phase from its world position, so a forest does not sway in step. Calling it once per frame for any one prop that
       uses a shared material is enough (see opts.mat).
     play(name): no one-shots for these.
     canopy = { y, r }: canopy centre height and radius (trees + bush), for the camera-fade test (scale both by the prop's scale).
     trunkR: trunk radius at the ground (trees), for collision.  foot = { x, z, r }: footprint circle (rocks + bush), for collision.
   opts: { mat } shares one material between many props (one shader uniform set; they then fade together), { sway } scales the sway.
   ======================= */
let FLORA_ATLAS = null, FLORA_PARTS = null, FLORA_RIG = null;
function floraRig() { if (!FLORA_RIG) FLORA_RIG = JSON.parse(window.__TEX.flora_rig); return FLORA_RIG; }
function floraInit() {
  if (FLORA_PARTS) return;
  FLORA_ATLAS = tex('flora_atlas', 1); FLORA_ATLAS.wrapS = FLORA_ATLAS.wrapT = THREE.ClampToEdgeWrapping;
  floraRig(); FLORA_PARTS = floraReadMesh();
}
function floraReadMesh() {
  const T = window.__TEX, s = atob(T.flora_mesh.slice(T.flora_mesh.indexOf(',') + 1)), a = new Uint8Array(s.length); for (let i = 0; i < s.length; i++) a[i] = s.charCodeAt(i);
  const dv = new DataView(a.buffer), n = dv.getUint32(4, true), out = {}; let o = 8;
  for (let k = 0; k < n; k++) {
    let name = ''; for (let i = 0; i < 8; i++) if (a[o + i]) name += String.fromCharCode(a[o + i]); o += 8;
    const nv = dv.getUint32(o, true), nt = dv.getUint32(o + 4, true); o += 8;
    const pos = new Float32Array(nv * 3), uv = new Float32Array(nv * 2), idx = new Uint16Array(nt * 3), sw = new Float32Array(nv);
    for (let i = 0; i < nv * 3; i++, o += 2) pos[i] = dv.getInt16(o, true) / 4096;
    for (let i = 0; i < nv * 2; i++, o += 2) uv[i] = dv.getUint16(o, true) / 65535;
    for (let i = 0; i < nt * 3; i++, o += 2) idx[i] = dv.getUint16(o, true);
    for (let i = 0; i < nv; i++, o++) sw[i] = a[o] / 255;
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
    g.setAttribute('sway', new THREE.BufferAttribute(sw, 1));
    g.setAttribute('color', new THREE.BufferAttribute(new Uint8Array(nv * 3).fill(255), 3, true));   // lets "Show triangles" find these meshes
    g.setIndex(new THREE.BufferAttribute(idx, 1)); g.computeVertexNormals(); g.computeBoundingSphere();
    out[name] = { geo: g, tris: nt };
  }
  return out;
}
// Pip's baked look (art shading kept, 30% scene light, dithered fade) + hit-flash tint + the canopy sway (vertex shader, weight per vertex).
function makeFloraMat() {
  floraInit();
  const m = new THREE.MeshLambertMaterial({ map: FLORA_ATLAS, flatShading: true });
  m.userData.u = { uFade: { value: 1 }, uLit: { value: .3 }, uFlash: { value: 0 }, uTime: { value: 0 }, uSway: { value: 1 } };
  m.onBeforeCompile = sh => {
    Object.assign(sh.uniforms, m.userData.u);
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', `#include <common>
attribute float sway; uniform float uTime, uSway;`)
      .replace('#include <begin_vertex>', `#include <begin_vertex>
{ vec4 wo = vec4(0., 0., 0., 1.);
#ifdef USE_INSTANCING
  wo = instanceMatrix * wo;
#endif
  wo = modelMatrix * wo; float ph = wo.x * .37 + wo.z * .53, k = sway * uSway;
  transformed.x += k * (.055 * sin(uTime * 1.15 + ph) + .018 * sin(uTime * 2.3 + ph * 1.7 + 1.));
  transformed.z += k * .035 * sin(uTime * .93 + ph * .8 + 2.);
  transformed.y -= k * .008 * (1. + sin(uTime * 1.15 + ph)); }`);
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', `#include <common>
uniform float uFade, uLit, uFlash;
float bay(vec2 p){ ivec2 q = ivec2(mod(p, 4.0)); int i = q.x + q.y * 4;
  float m[16] = float[16](0.,8.,2.,10.,12.,4.,14.,6.,3.,11.,1.,9.,15.,7.,13.,5.); return (m[i] + .5) / 16.; }`)
      .replace('#include <map_fragment>', `#include <map_fragment>
if (uFade < .999 && bay(gl_FragCoord.xy) > uFade) discard;`)
      .replace('#include <opaque_fragment>', `outgoingLight = mix(diffuseColor.rgb, outgoingLight, uLit);
outgoingLight = mix(outgoingLight, vec3(1., .42, .3), uFlash * .6);
#include <opaque_fragment>`);
  };
  m.customProgramCacheKey = () => 'floraBake';
  return bakeSit(m);
}
// sway size per prop (units at the canopy top): trees ~6 cm, the bush ~2.5 cm, rocks none
const FLORA_SWAY = { oak: 1, birch: 1.15, pine: .8, bush: .45, boulder: 0, rock: 0 };
function floraMake(key, opts = {}) {
  floraInit();
  const P = FLORA_PARTS[key], F = floraRig().objs[key], mat = opts.mat || makeFloraMat(), own = !opts.mat;
  const root = new THREE.Group(), mesh = new THREE.Mesh(P.geo, mat); root.add(mesh);
  const sw = FLORA_SWAY[key] * (opts.sway ?? 1); if (own) mat.userData.u.uSway.value = sw;
  root.userData = { tris: P.tris, pieces: 1, mesh, mat, height: F.height,
    anim: (r, t) => { const p = root.userData.pose; mat.userData.u.uTime.value = p && p.t !== undefined ? p.t : t; },
    play: () => {},
    setFade: v => { mat.userData.u.uFade.value = v; },
    setFlash: v => { mat.userData.u.uFlash.value = Math.max(0, Math.min(1, v)); } };
  if (F.canopy) root.userData.canopy = { y: F.canopy.y, r: F.canopy.r };
  if (F.trunkR) root.userData.trunkR = F.trunkR;
  if (F.foot) root.userData.foot = { x: F.foot.x, z: F.foot.z, r: F.foot.r };
  if (!sw) root.userData.anim = () => {};
  return root;
}
function makeFloraOak(opts) { return floraMake('oak', opts); }
function makeFloraBirch(opts) { return floraMake('birch', opts); }
function makeFloraPine(opts) { return floraMake('pine', opts); }
function makeFloraMossyBoulder(opts) { return floraMake('boulder', opts); }
function makeFloraSmallRock(opts) { return floraMake('rock', opts); }
function makeFloraFlowerBush(opts) { return floraMake('bush', opts); }
const floraTris = key => floraRig().tris[key];
const FLORA_LIST = [
  { key: 'oak', label: 'Oak', make: makeFloraOak, get tris() { return floraTris('oak'); } },
  { key: 'birch', label: 'Birch', make: makeFloraBirch, get tris() { return floraTris('birch'); } },
  { key: 'pine', label: 'Pine', make: makeFloraPine, get tris() { return floraTris('pine'); } },
  { key: 'boulder', label: 'Mossy Boulder', make: makeFloraMossyBoulder, get tris() { return floraTris('boulder'); } },
  { key: 'rock', label: 'Small Rock', make: makeFloraSmallRock, get tris() { return floraTris('rock'); } },
  { key: 'bush', label: 'Flower Bush', make: makeFloraFlowerBush, get tris() { return floraTris('bush'); } }
];
// When the old hand-made trees are removed from app.js, these two lines make the new ones drop in by their old names:
//   const makeOak = () => makeFloraOak(), makePine = () => makeFloraPine();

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
  return bakeSit(m);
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

/* <<EPIC covefolk>> */
/* ======================= COVEFOLK: Conch Cove folk: Odo the otter miller, Snapclaw the sandstone hermit crab, Shellback the ferry turtle
   Every model here was fitted to Christopher's reference art (the C1, C2 and C3 sheets), sculpted dense (6,540,750 triangles for the group),
   painted from the art and baked onto these faceted game shapes and ONE shared atlas (nearest filtering).
   The atlas alpha is a glow mask (255 = none, 55 = full), raised by each material's uGlow.
   Built one model at a time (models/covefolk/<model>/), then packed together by tools/epic/pack.py.
   Needs: THREE, window.__TEX (keys covefolk_atlas, covefolk_mesh, covefolk_rig), tex(key). Everything faces +z, base at y = 0, 1 unit = 1 m.
   Pieces are named '<model>.<piece>'. Each make<Thing>() returns a THREE.Group with
   userData = { tris, pieces, parts, anim(root, t, moving, dt), play(name), setFlash(v), setFade(v), floor? }.
   userData.pose (set by the proof scripts) freezes a frame: { t, still, act, at, ... }.
   makeOdo(): otter miller NPC, 2.7 m to the hat top; parts body, head, hat, armL (holds the sack rope), armR, legL, legR, tail, sack, flag (hidden except in its one-shot); no floor; one-shots wave, talk, nod, flag
   makeSnapclaw(): shell block 1.2 m wide, 1.34 m tall standing; pieces shell, gap, body, eyes, claws + pincer fingers, 8 legs; no floor; one-shots popout, pinch, hurt; walk = sideways scuttle; userData.setTucked(bool)
   makeShellback(): ferry turtle, 3.5 m nose to tail, deck top 1.29 m above the belly; parts body (shell, deck, rail, mast, crate, blanket, straps), head, ffll, fflr, rfll, rflr, lamp (swings, glass glows), pennant (flutters); floor { y 1.29, r 0.82, part body }; waterline 0.91; one-shots dive, surface
======================= */
let COVEFOLK_ATLAS = null, COVEFOLK_P = null, COVEFOLK_RIG = null;
function covefolkInit() {
  if (COVEFOLK_P) return;
  COVEFOLK_ATLAS = tex('covefolk_atlas', 1); COVEFOLK_ATLAS.wrapS = COVEFOLK_ATLAS.wrapT = THREE.ClampToEdgeWrapping;
  COVEFOLK_RIG = JSON.parse(window.__TEX.covefolk_rig); COVEFOLK_P = covefolkReadMesh();
}
function covefolkRig(model) { covefolkInit(); return COVEFOLK_RIG.models[model]; }
function covefolkReadMesh() {
  const T = window.__TEX, s = atob(T.covefolk_mesh.slice(T.covefolk_mesh.indexOf(',') + 1)), a = new Uint8Array(s.length);
  for (let i = 0; i < s.length; i++) a[i] = s.charCodeAt(i);
  const dv = new DataView(a.buffer), n = dv.getUint32(4, true), Q = COVEFOLK_RIG.posq, out = {}; let o = 8;
  for (let k = 0; k < n; k++) {
    const ln = dv.getUint16(o, true); o += 2; let name = ''; for (let i = 0; i < ln; i++) name += String.fromCharCode(a[o + i]); o += ln;
    const nv = dv.getUint32(o, true), nt = dv.getUint32(o + 4, true), fl = a[o + 8], fx = fl & 1, sw = fl & 2; o += 9;
    const pos = new Float32Array(nv * 3), uv = new Float32Array(nv * 2), idx = new Uint16Array(nt * 3);
    for (let i = 0; i < nv * 3; i++, o += 2) pos[i] = dv.getInt16(o, true) / Q;
    for (let i = 0; i < nv * 2; i++, o += 2) uv[i] = dv.getUint16(o, true) / 65535;
    for (let i = 0; i < nt * 3; i++, o += 2) idx[i] = dv.getUint16(o, true);
    const col = new Uint8Array(nv * 3).fill(255);
    if (fx) { for (let i = 0; i < nv; i++) col[i * 3] = col[i * 3 + 1] = col[i * 3 + 2] = a[o + i]; o += nv; }   // per-vertex brightness (additive light pieces)
    const g = new THREE.BufferGeometry();
    if (sw) { const w = new Float32Array(nv); for (let i = 0; i < nv; i++) w[i] = a[o + i] / 255; o += nv; g.setAttribute('sway', new THREE.BufferAttribute(w, 1)); }   // sway weight (tips 1, roots 0)
    g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
    g.setAttribute('color', new THREE.BufferAttribute(col, 3, true));   // also lets the viewer's "Show triangles" find these meshes
    g.setIndex(new THREE.BufferAttribute(idx, 1)); g.computeVertexNormals(); g.computeBoundingSphere();
    out[name] = { geo: g, tris: nt, pos, fx: !!fx };
  }
  return out;
}
const covefolkTris = names => { covefolkInit(); return names.reduce((s, n) => s + COVEFOLK_P[n].tris, 0); };
const covefolkNames = model => { covefolkInit(); return Object.keys(COVEFOLK_P).filter(n => n.startsWith(model + '.')); };
// Pip's baked look (art shading kept, uLit of the scene light, dithered fade) + hit flash + glow from the atlas alpha.
// opt.sway (metres): wind sway for pieces stored with a per-vertex sway weight (plants, cloth, ropes, like the trees);
// drive it with mat.userData.u.uTime.value = <group>T(root, t) in anim(); uSway scales it (0 = still).
function makeCovefolkMat(opt = {}) {
  covefolkInit();
  const m = new THREE.MeshLambertMaterial({ map: COVEFOLK_ATLAS, flatShading: true, side: opt.side ?? THREE.FrontSide });
  m.userData.u = { uFade: { value: 1 }, uLit: { value: opt.lit ?? .3 }, uFlash: { value: 0 }, uGlow: { value: opt.glow ?? 0 }, uTint: { value: new THREE.Color(...(opt.tint || [.5, .3, .05])) },
    uTime: { value: 0 }, uSway: { value: opt.sway ?? 0 }, uSwayF: { value: opt.swayFreq ?? 1 } };
  m.onBeforeCompile = sh => {
    Object.assign(sh.uniforms, m.userData.u);
    if (opt.sway !== undefined) sh.vertexShader = sh.vertexShader
      .replace('#include <common>', `#include <common>
attribute float sway; uniform float uTime, uSway, uSwayF;`)
      .replace('#include <begin_vertex>', `#include <begin_vertex>
{ vec4 wo = modelMatrix * vec4(0., 0., 0., 1.); float ph = wo.x * .37 + wo.z * .53 + position.y * .4, k = sway * uSway, tt = uTime * uSwayF;
  transformed.x += k * (sin(tt * 1.15 + ph) + .33 * sin(tt * 2.3 + ph * 1.7 + 1.));
  transformed.z += k * .64 * sin(tt * .93 + ph * .8 + 2.);
  transformed.y -= k * .15 * (1. + sin(tt * 1.15 + ph)); }`);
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
  m.customProgramCacheKey = () => 'covefolkBake' + (opt.side === THREE.DoubleSide ? '2' : '') + (opt.sway !== undefined ? 's' : '');
  return bakeSit(m);
}
// additive light (flames, glints, water sheets): colour = atlas texel x per-vertex brightness x uAmt
function makeCovefolkFxMat(amt = 1) {
  covefolkInit();
  const m = new THREE.MeshBasicMaterial({ map: COVEFOLK_ATLAS, vertexColors: true, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide, fog: false });
  m.userData.u = { uFade: { value: 1 }, uAmt: { value: amt } };
  m.onBeforeCompile = sh => {
    Object.assign(sh.uniforms, m.userData.u);
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', '#include <common>\nuniform float uFade, uAmt;')
      .replace('#include <opaque_fragment>', 'outgoingLight *= uAmt * uFade; diffuseColor.a = 1.;\n#include <opaque_fragment>');
  };
  m.customProgramCacheKey = () => 'covefolkFx';
  return m;
}
// a mesh for one baked piece ('<model>.<piece>'); the geometry is shared, so clone it first if you will edit its vertices
function covefolkMesh(name, mat) { covefolkInit(); const p = COVEFOLK_P[name]; if (!p) throw new Error('covefolk: no piece ' + name); return new THREE.Mesh(p.geo, mat); }
// a pivot group at a rig point, holding one piece re-centred on that point (so rotating the group turns the piece about the pivot)
function covefolkPivot(name, mat, at) {
  const g = new THREE.Group(); g.position.set(at[0], at[1], at[2]); const m = covefolkMesh(name, mat); m.position.set(-at[0], -at[1], -at[2]); g.add(m); g.userData.mesh = m; return g;
}
function covefolkCommon(root, mats, fx = []) {
  Object.assign(root.userData, {
    setFade: v => { for (const m of mats.concat(fx)) m.userData.u.uFade.value = v; },
    setFlash: v => { for (const m of mats) m.userData.u.uFlash.value = Math.max(0, Math.min(1, v)); } });
}
// one-shots: play(name) calls covefolkStart(root, name); anim() calls covefolkAct(root, dt, { name: seconds, ... }) which returns
// { name, at } (seconds since the one-shot started) or null when idle. A frozen pose { act, at } overrides it for the proof frames.
function covefolkStart(root, name) { root.userData.act = name; root.userData.actT = 0; }
function covefolkAct(root, dt, len) {
  const u = root.userData, Q = u.pose;
  if (Q) return Q.act ? { name: Q.act, at: Q.at ?? 0 } : null;
  if (!u.act) return null;
  u.actT = (u.actT || 0) + (dt || 0);
  if (u.actT >= (len[u.act] ?? 1)) { u.act = null; u.actT = 0; return null; }
  return { name: u.act, at: u.actT };
}
// the clock a model should use: the frozen pose time if any, else the scene time
const covefolkT = (root, t) => { const Q = root.userData.pose; return Q && Q.t !== undefined ? Q.t : t; };

/* ---------------- Odo the otter miller ---------------- */
// Odo the otter miller (NPC). Pieces: body (shirt, vest, apron, bow, button), head (ears), hat (straw hat + band), arml (holds the
// sack's rope at his shoulder), armr (free arm), legl / legr, tail, sack (flour sack + rope), flag (stick + red pennant, from the survey
// pin in the K0 kit sheet; hidden except during the 'flag' one-shot). Pivots come from covefolkRig('odo').pivots.
// Moves: idle (breathing, a slow sway, tail and hat drift), walk (moving = true: an otter waddle, the sack and hat bounce, the tail
// swishes), one-shots play('wave' | 'talk' | 'nod' | 'flag'). Frozen frames: userData.pose = { t, still, act, at, moving }.
const COVEFOLK_ODO_ACTS = { wave: 2.2, talk: 2.6, nod: 1.0, flag: 3.0 };
const covefolkOdoQ = new THREE.Quaternion(), covefolkOdoZ = new THREE.Vector3(0, 0, 1);
const covefolkOdoE = s => { s = Math.min(1, Math.max(0, s)); return s * s * (3 - 2 * s); };
// envelope: 0 -> 1 over `a` seconds, holds, 1 -> 0 over the last `b` seconds of `len`
const covefolkOdoEnv = (at, len, a, b) => covefolkOdoE(at / a) * covefolkOdoE((len - at) / b);
function makeOdo() {
  covefolkInit();
  const R = covefolkRig('odo'), PV = R.pivots, mat = makeCovefolkMat({ lit: .3 }), cloth = makeCovefolkMat({ lit: .3, side: THREE.DoubleSide });
  const root = new THREE.Group(), rig = new THREE.Group(); root.add(rig);
  const piv = (piece, key, parent, m = mat) => {
    const g = covefolkPivot('odo.' + piece, m, PV[key]);
    if (parent) { const p = PV[parent.userData.key]; g.position.set(PV[key][0] - p[0], PV[key][1] - p[1], PV[key][2] - p[2]); }
    g.userData.key = key; g.userData.rest = g.position.clone(); (parent || rig).add(g); return g;
  };
  const body = piv('body', 'body'), legL = piv('legl', 'legL'), legR = piv('legr', 'legR');
  const head = piv('head', 'head', body), hat = piv('hat', 'hat', head), armL = piv('arml', 'armL', body), armR = piv('armr', 'armR', body);
  const sack = piv('sack', 'sack', body), tail = piv('tail', 'tail', body);
  // the flag rides in the right fist: its pivot is a child of the arm, so it turns with it (anim keeps the stick upright)
  const flagAt = PV.flag, ar = PV.armR, flag = covefolkPivot('odo.flag', cloth, flagAt);
  flag.position.set(flagAt[0] - ar[0], flagAt[1] - ar[1], flagAt[2] - ar[2]); flag.userData.rest = flag.position.clone(); armR.add(flag); flag.visible = false;
  const parts = { body, head, hat, armL, armR, legL, legR, sack, tail, flag };
  const names = covefolkNames('odo');
  root.userData = {
    parts, rig, mat, tris: covefolkTris(names), trisFlag: covefolkTris(['odo.flag']), pieces: names.length,
    blend: 0, walkT: 0, swing: 0, swingV: 0, hatY: 0, hatV: 0,
    anim: covefolkOdoAnim, play(name) { if (COVEFOLK_ODO_ACTS[name]) covefolkStart(root, name); }
  };
  covefolkCommon(root, [mat, cloth]);
  covefolkOdoAnim(root, 0, false, 0);
  return root;
}
function covefolkOdoAnim(root, t, moving, dt) {
  const u = root.userData, P = u.parts, Q = u.pose, still = !!(Q && Q.still), tt = covefolkT(root, t);
  if (Q) moving = !!Q.moving;
  const k = Q ? (moving ? 1 : 0) : (u.blend = THREE.MathUtils.lerp(u.blend, moving ? 1 : 0, Math.min(1, (dt || 0) * 6))), id = 1 - k;
  if (Q) u.walkT = tt * 6.6; else u.walkT += (dt || 0) * 6.6 * k;          // about one step every 0.48 s
  const w = u.walkT, s = Math.sin(w), c = Math.cos(w), br = still ? 0 : Math.sin(tt * 1.8), sw = still ? 0 : 1;
  const A = covefolkAct(root, dt, COVEFOLK_ODO_ACTS), act = A ? A.name : null, at = A ? A.at : 0;
  // ---- channels (all 0 = the pose as sculpted)
  let bodyY = (Math.abs(c) * .05 * k + br * .006 * id) * sw, bodyRz = (s * .07 * k + Math.sin(tt * 1.1) * .015 * id) * sw, bodyRx = .04 * k * sw, bodyRy = 0;
  let hx = .025 * br * id, hy = Math.sin(tt * .6) * .08 * id * sw, hz = (-s * .05 * k + Math.sin(tt * .9) * .02 * id) * sw;
  let rR = [s * .38 * k * sw, 0, (-.05 * k + .02 * br) * sw], rL = [(-s * .1 * k + br * .02) * sw, 0, 0];
  let tailRy = (Math.sin(tt * 1.3) * .12 * id + Math.sin(w) * .28 * k) * sw, tailRx = (Math.sin(tt * 1.7) * .03 + c * .06 * k) * sw;
  let flagShow = 0, flagWag = 0, hatX = 0;
  if (act === 'wave') {
    const e = covefolkOdoEnv(at, COVEFOLK_ODO_ACTS.wave, .35, .4), wv = Math.sin((at - .35) * 9);
    rR = [rR[0] * (1 - e) - .35 * e, 0, rR[2] * (1 - e) + (-1.9 + .28 * wv) * e]; hz += .08 * e; bodyRz += .03 * e;
  } else if (act === 'talk') {
    const e = covefolkOdoEnv(at, COVEFOLK_ODO_ACTS.talk, .25, .35), tn = Math.sin(at * 7.3) * .5 + Math.sin(at * 4.1 + 1) * .5;
    hx += e * (.07 * tn + .04); hy += e * .1 * Math.sin(at * 1.7); hz += e * .04 * Math.sin(at * 2.9);
    rR = [rR[0] - e * (.9 + .15 * Math.sin(at * 5.1)), 0, rR[2] - e * (.25 + .08 * Math.sin(at * 3.3))]; bodyRy = e * .06 * Math.sin(at * 1.3);
  } else if (act === 'nod') {
    const e = covefolkOdoEnv(at, COVEFOLK_ODO_ACTS.nod, .1, .15); hx += e * .3 * Math.max(0, Math.sin(at * 2 * Math.PI * 2 - .4)); hatX = -e * .06 * Math.sin(at * 12.6 - 1.2);
  } else if (act === 'flag') {
    // the flag pops into his right fist, he lifts it high and waves it side to side (Pip has blown the first conch)
    const L = COVEFOLK_ODO_ACTS.flag, e = covefolkOdoEnv(at, L, .45, .5), wv = Math.sin((at - .4) * 8.5);
    flagShow = covefolkOdoEnv(at, L, .2, .25); flagWag = (wv * .3 + .35) * e;    // leans out past the hat brim
    rR = [rR[0] * (1 - e) - .35 * e, 0, rR[2] * (1 - e) + (-1.75 + .16 * wv) * e]; hz += .07 * e; hx -= .1 * e; bodyRz += .03 * e; bodyY += Math.abs(wv) * .02 * e;
    tailRy += wv * .2 * e;
  }
  // ---- the sack and hat ride along with a little lag (a damped spring driven by the body's bob and sway); frozen frames use the drive
  const drive = -bodyRz * 2 + Math.sin(tt * 1.5) * .01 * sw, hdrive = -Math.abs(c) * .05 * k;
  if (Q) { u.swing = drive * .6; u.hatY = hdrive * .5; }
  else { const d = Math.min(dt || 0, .05);
    u.swingV += ((drive - u.swing) * 30 - u.swingV * 3.5) * d; u.swing += u.swingV * d;
    u.hatV += ((hdrive - u.hatY) * 60 - u.hatV * 6) * d; u.hatY += u.hatV * d; }
  // ---- apply
  u.rig.position.y = bodyY; P.body.rotation.set(bodyRx, bodyRy, bodyRz);
  const bs = 1 + br * .01 * id; P.body.scale.set(1 + (bs - 1) * .5, bs, 1 + (bs - 1) * .5);
  P.head.rotation.set(hx, hy, hz);
  P.hat.position.y = P.hat.userData.rest.y + u.hatY * .6; P.hat.rotation.set(hatX + u.hatY * .8 + (still ? 0 : Math.sin(tt * 1.2) * .01), 0, -hz * .3 + u.swing * .15);
  P.armR.rotation.set(rR[0], rR[1], rR[2]); P.armL.rotation.set(rL[0], rL[1], rL[2]);
  P.legL.rotation.set(s * .45 * k * sw, 0, 0); P.legR.rotation.set(-s * .45 * k * sw, 0, 0);
  P.legL.position.y = P.legL.userData.rest.y + Math.max(0, s) * .05 * k * sw - bodyY; P.legR.position.y = P.legR.userData.rest.y + Math.max(0, -s) * .05 * k * sw - bodyY;
  const sr = P.sack.userData.rest; P.sack.position.set(sr.x, sr.y - Math.abs(Math.sin(w - .5)) * .04 * k * sw, sr.z);
  P.sack.rotation.set(Math.cos(2 * w - .6) * .06 * k * sw, 0, u.swing * .5);
  P.tail.rotation.set(tailRx, tailRy, 0);
  // the flag: hidden unless its one-shot runs; while shown the stick stays upright in the raised fist and wags
  P.flag.visible = flagShow > .01; P.flag.scale.setScalar(Math.max(.001, flagShow));
  P.flag.quaternion.copy(P.armR.quaternion).invert().multiply(covefolkOdoQ.setFromAxisAngle(covefolkOdoZ, flagWag));
}

/* ---------------- Snapclaw, sandstone hermit crab (foe) ---------------- */
// Snapclaw, sandstone hermit crab (foe). makeSnapclaw() -> THREE.Group; base y = 0, faces +z, the crab's own left = +x, 1 unit = 1 m.
// The block is 1.2 m wide and 1.34 m tall standing. Tucked (userData.setTucked(true), the default is out): legs, claws, eyes and the dark
// opening under the lip are pulled inside and the block rests flat on its bottom face on the ground, so only a plain sandstone block shows.
// moving = true: sideways scuttle (the game moves it along x; the legs step in two alternating sets of four).
// One-shots: play('popout') (tucked -> out, 0.9 s), play('pinch') (both claws up, two snaps, 0.75 s), play('hurt') (0.5 s); setFlash(v).
// userData.pose (proof frames): { t, still, moving, act, at, tucked, flash }.
const covefolkSnapclawActs = { popout: .9, pinch: .75, hurt: .5 };
const covefolkSnapclawGaitA = ['l0', 'r1', 'l2', 'r3'];     // legs that step together (the other four step half a cycle later)
function makeSnapclaw() {
  covefolkInit();
  const R = covefolkRig('snapclaw'), P = R.piv, mat = makeCovefolkMat(), root = new THREE.Group();
  const shell = new THREE.Group(); root.add(shell);
  shell.add(covefolkMesh('snapclaw.shell', mat));
  const gap = covefolkMesh('snapclaw.gap', mat); shell.add(gap);
  // the crab: a core group at a point inside the block, so scaling it pulls everything in
  const C = R.core, core = new THREE.Group(); core.position.set(C[0], C[1], C[2]); root.add(core);
  const crab = new THREE.Group(); crab.position.set(-C[0], -C[1], -C[2]); core.add(crab);
  const body = covefolkPivot('snapclaw.body', mat, P.body); crab.add(body);
  const parts = { shell, core, body }, legs = [];
  for (const s of ['l', 'r']) {
    const sx = s === 'l' ? 1 : -1;
    const eye = covefolkPivot('snapclaw.eye' + s, mat, P['eye' + s]); crab.add(eye); parts['eye' + s] = eye;
    const claw = covefolkPivot('snapclaw.claw' + s, mat, P['claw' + s]); crab.add(claw); parts['claw' + s] = claw;
    const pin = covefolkPivot('snapclaw.pinch' + s, mat, P['pinch' + s]); pin.position.sub(claw.position); claw.add(pin); parts['pinch' + s] = pin;
    for (let k = 0; k < 4; k++) {
      const lg = covefolkPivot('snapclaw.leg' + s + k, mat, P['leg' + s + k]); crab.add(lg); parts['leg' + s + k] = lg;
      legs.push({ g: lg, sx, ph: covefolkSnapclawGaitA.includes(s + k) ? 0 : Math.PI, k });
    }
  }
  const names = covefolkNames('snapclaw');
  root.userData = { tris: covefolkTris(names), pieces: names.length, parts, legs, mat, gap, crab, tucked: false, walkT: 0, blend: 0,
    anim: covefolkSnapclawAnim,
    play: name => { if (!covefolkSnapclawActs[name]) return; if (name === 'popout') root.userData.tucked = false; covefolkStart(root, name); },
    setTucked: v => { const u = root.userData; u.tucked = !!v; u.act = null; u.actT = 0; covefolkSnapclawAnim(root, 0, false, 0); } };
  covefolkCommon(root, [mat]);
  covefolkSnapclawAnim(root, 0, false, 0);
  return root;
}
function covefolkSnapclawAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, tt = covefolkT(root, t), still = !!(Q && Q.still), p = u.parts, R = covefolkRig('snapclaw');
  const a = covefolkAct(root, dt, covefolkSnapclawActs), at = a ? a.at : 0;
  const tucked = Q && Q.tucked !== undefined ? Q.tucked : u.tucked;
  const sm = x => { x = Math.min(1, Math.max(0, x)); return x * x * (3 - 2 * x); };
  // walk: gait phase only runs while walking
  const SPEED = Math.PI * 2 * 2.6;
  if (Q) { u.blend = Q.moving ? 1 : 0; u.walkT = (Q.walk ?? tt) * SPEED; }
  else { u.blend += ((moving ? 1 : 0) - u.blend) * Math.min(1, (dt || 0) * 8); u.walkT += (dt || 0) * SPEED * u.blend; }
  const k = tucked ? 0 : u.blend, w = u.walkT, idle = still ? 0 : 1 - k;
  if (Q && Q.flash !== undefined) u.mat.userData.u.uFlash.value = Q.flash;      // proof frames only: the hit flash
  // out: 0 = tucked in .. 1 = standing; during popout the block lifts first, then the legs and claws unfold, the eyes pop last
  let oS = 1, oC = 1, oE = 1, hop = 0;
  if (tucked) oS = oC = oE = 0;
  else if (a && a.name === 'popout') {
    const s = at / covefolkSnapclawActs.popout;
    oS = sm(s / .45); oC = sm((s - .15) / .55); oE = Math.min(1.15, sm((s - .55) / .3) * (1 + .15 * Math.sin(Math.PI * Math.min(1, Math.max(0, (s - .7) / .3)))));
    hop = Math.sin(Math.PI * Math.min(1, s / .5)) * .07;
  }
  const T = R.tuck;
  // one-shot channels
  let raise = 0, snap = 0, hk = 0;
  if (a && a.name === 'pinch') { const s = at / covefolkSnapclawActs.pinch; raise = Math.sin(Math.PI * Math.min(1, s)); snap = raise * Math.max(0, Math.sin(s * Math.PI * 2 * 2.5)) * 1.4; }
  if (a && a.name === 'hurt') { const s = at / covefolkSnapclawActs.hurt; hk = Math.sin(Math.PI * Math.min(1, s)) * (1 - .5 * s); }
  // block
  p.shell.rotation.set(T.rx * (1 - oS) - .14 * hk, 0, Math.sin(w) * .035 * k);
  p.shell.position.set(0, T.dy * (1 - oS) + hop + Math.abs(Math.sin(w)) * .025 * k + .07 * hk, 0);
  // crab inside it
  const show = oC > .001 || oE > .001;
  u.crab.visible = show; u.gap.visible = oS > .9 && oC > .35;
  const cs = .35 + .65 * oC;
  p.core.scale.set(cs, cs * (1 - .08 * hk), cs);
  p.core.position.set(R.core[0] + Math.sin(w * 2) * .02 * k, R.core[1] + T.dy * (1 - oS) + hop * .6 + Math.abs(Math.sin(w + .6)) * .02 * k, R.core[2]);
  p.body.scale.set(1, 1 + Math.sin(tt * 2.1) * .02 * idle, 1);
  for (const L of u.legs) {
    const ph = w + L.ph, lift = Math.max(0, Math.sin(ph)) * .38 * k, reach = Math.cos(ph) * .13 * k;
    const fold = (1 - oC) * 1.1;                       // folded up against the body when pulled in
    const tw = Math.sin(tt * 1.7 + L.k * 1.3 + (L.sx > 0 ? 0 : 2)) * .02 * idle;
    L.g.rotation.set(0, Math.sin(ph) * .08 * k * L.sx, L.sx * (lift + fold + .22 * hk + tw) + reach);
  }
  for (const s of ['l', 'r']) {
    const sx = s === 'l' ? 1 : -1, claw = p['claw' + s], pin = p['pinch' + s], eye = p['eye' + s];
    claw.rotation.set(-.7 * raise + .22 * hk + Math.sin(tt * 1.6 + (sx > 0 ? 0 : 1.1)) * .04 * idle + Math.sin(w * 2) * .05 * k + (1 - oC) * .5, -sx * .18 * raise, sx * .1 * hk);
    pin.rotation.set(-.55 * snap - .12 * hk, 0, 0);
    const es = Math.max(.001, oE * (1 - .45 * hk));
    eye.scale.set(es, es, es);
    eye.rotation.set(Math.sin(tt * 1.3 + sx) * .06 * idle + Math.sin(w * 2) * .06 * k, Math.sin(tt * .8 + (sx > 0 ? 0 : 2.4)) * .18 * idle, sx * .05 * Math.sin(tt * 1.1) * idle);
  }
}

/* ---------------- Shellback the ferry turtle ---------------- */
// Shellback, the ferry turtle (friendly). Pieces: body (shell, cream body, tail, the plank deck, posts, rope rail, mast + arm, crate,
// blanket roll, straps and buckles), head, ffll / fflr (front flippers), rfll / rflr (rear flippers), lamp (lantern, swings from the
// arm end; its glass glows), pennant (flutters: wind sway). Pivots, floor and waterline come from covefolkRig('shellback').
// The round deck is a flat floor Pip rides on: userData.floor = { y, r, part: 'body' } (it rides on parts.body, which carries the
// bob, the swim roll and the dive). userData.waterline = where the level puts the water surface while it swims (about mid-shell).
// Moves: idle in water (slow bob, sculling flippers, the head looks about), swim (moving = true: a slow sea-turtle flipper stroke),
// one-shots play('dive') (sinks until the deck is just under the waterline, holds, comes back) and play('surface') (rises from that
// depth with a little bounce and a happy head lift). Frozen frames: userData.pose = { t, still, act, at, moving }.
const COVEFOLK_SHELLBACK_ACTS = { dive: 4.6, surface: 2.8 };
const covefolkShellbackE = s => { s = Math.min(1, Math.max(0, s)); return s * s * (3 - 2 * s); };
function makeShellback() {
  covefolkInit();
  const R = covefolkRig('shellback'), PV = R.pivots;
  const mat = makeCovefolkMat({ lit: .3, glow: .95, tint: [.55, .32, .06] }), flagMat = makeCovefolkMat({ lit: .3, side: THREE.DoubleSide, sway: .045, swayFreq: 2.2 });
  const root = new THREE.Group();
  const piv = (piece, key, parent, m = mat) => {
    const g = covefolkPivot('shellback.' + piece, m, PV[key]);
    if (parent) { const p = PV[parent.userData.key]; g.position.set(PV[key][0] - p[0], PV[key][1] - p[1], PV[key][2] - p[2]); }
    g.userData.key = key; g.userData.rest = g.position.clone(); (parent || root).add(g); return g;
  };
  const body = piv('body', 'body'), head = piv('head', 'head', body);
  const ffl = piv('ffll', 'ffll', body), ffr = piv('fflr', 'fflr', body), rfl = piv('rfll', 'rfll', body), rfr = piv('rflr', 'rflr', body);
  const lamp = piv('lamp', 'lamp', body), pennant = piv('pennant', 'pennant', body, flagMat);
  const parts = { body, head, ffl, ffr, rfl, rfr, lamp, pennant };
  const names = covefolkNames('shellback');
  root.userData = {
    parts, mat, flagMat, tris: covefolkTris(names), pieces: names.length,
    floor: { y: R.floor.y, r: R.floor.r, part: 'body' }, waterline: R.waterline, sink: R.deckTop - R.waterline + .06,
    blend: 0, swimT: 0, sw: 0, swV: 0, sx: 0, sxV: 0,
    anim: covefolkShellbackAnim, play(name) { if (COVEFOLK_SHELLBACK_ACTS[name]) covefolkStart(root, name); }
  };
  covefolkCommon(root, [mat, flagMat]);
  covefolkShellbackAnim(root, 0, false, 0);
  return root;
}
function covefolkShellbackAnim(root, t, moving, dt) {
  const u = root.userData, P = u.parts, Q = u.pose, still = !!(Q && Q.still), tt = covefolkT(root, t), sw = still ? 0 : 1;
  if (Q) moving = !!Q.moving;
  const k = Q ? (moving ? 1 : 0) : (u.blend = THREE.MathUtils.lerp(u.blend, moving ? 1 : 0, Math.min(1, (dt || 0) * 2.5))), id = 1 - k;
  if (Q) u.swimT = tt * 2.6; else u.swimT += (dt || 0) * 2.6 * k;          // one stroke every ~2.4 s
  const w = u.swimT, s = Math.sin(w), c = Math.cos(w);
  const A = covefolkAct(root, dt, COVEFOLK_SHELLBACK_ACTS), act = A ? A.name : null, at = A ? A.at : 0;
  // ---- channels (0 = the pose as sculpted)
  const bob = Math.sin(tt * 1.3) * .035 * id + Math.sin(w * 2 - .6) * .03 * k;
  let y = bob * sw, rx = (Math.sin(tt * .9) * .012 * id - s * .025 * k) * sw, rz = (Math.sin(tt * .7 + 1) * .02 * id + Math.sin(w + .4) * .012 * k) * sw, ry = 0;
  // head: looks about slowly when idle, reaches forward when swimming
  let hy = Math.sin(tt * .45) * .22 * id * sw, hx = (Math.sin(tt * .8 + 2) * .04 * id + (.06 + s * .03) * k) * sw, hz = Math.sin(tt * .6) * .03 * id * sw, hfw = .06 * k;
  // flippers: front = a slow downstroke sweeping back, then a feathered recovery; rear = small paddles (opposite phase)
  const fFlap = (Math.sin(tt * 1.1) * .08 * id + (s * .42) * k) * sw, fSweep = (Math.sin(tt * 1.1 - 1.2) * .1 * id + (c * .45) * k) * sw, fTwist = (c * .3 * k) * sw;
  const rFlap = (Math.sin(tt * 1.1 + 2) * .06 * id + (Math.sin(w + Math.PI) * .2) * k) * sw, rSweep = (Math.sin(tt * 1.1 + 1) * .08 * id + (Math.cos(w + Math.PI) * .25) * k) * sw;
  let tuck = 0;
  if (act === 'dive') {
    // sink until only the deck is just under the waterline, hold, come back
    const L = COVEFOLK_SHELLBACK_ACTS.dive, e = covefolkShellbackE(at / 1.4) * covefolkShellbackE((L - at) / 1.6);
    y = y * (1 - e) - u.sink * e + Math.sin(at * 3) * .015 * e; hx += .22 * e; tuck = e; rx += .05 * e * Math.sin(at * 1.5);
  } else if (act === 'surface') {
    // comes up from that depth, overshoots a little, settles with a bob; the head lifts and shakes the water off
    const L = COVEFOLK_SHELLBACK_ACTS.surface, r = covefolkShellbackE(at / 1.1), over = Math.sin(Math.min(1, Math.max(0, (at - .7) / 1.6)) * Math.PI * 2) * Math.exp(-at * .9) * .09;
    y = y * r - u.sink * (1 - r) + over; const lift = covefolkShellbackE(at / .9) * covefolkShellbackE((L - at) / .8);
    hx -= .3 * lift; hz += Math.sin(at * 14) * .06 * lift * covefolkShellbackE((at - .9) / .3); tuck = 1 - r; rx -= .05 * lift;
  }
  // ---- the lantern swings like a pendulum driven by the body's roll and pitch; frozen frames use the drive itself
  const dx = -rx * 2.2 + Math.sin(tt * 1.7) * .03 * sw, dz = -rz * 2.2 + Math.sin(tt * 1.3 + .5) * .03 * sw;
  if (Q) { u.sx = dx; u.sw = dz; }
  else { const d = Math.min(dt || 0, .05);
    u.sxV += ((dx - u.sx) * 14 - u.sxV * 1.6) * d; u.sx += u.sxV * d; u.swV += ((dz - u.sw) * 14 - u.swV * 1.6) * d; u.sw += u.swV * d; }
  // ---- apply
  const B = P.body, br = B.userData.rest; B.position.set(br.x, br.y + y, br.z); B.rotation.set(rx, ry, rz);
  const hr = P.head.userData.rest; P.head.position.set(hr.x, hr.y - tuck * .05, hr.z + hfw - tuck * .1); P.head.rotation.set(hx, hy, hz);
  const fl = (g, sd, flap, sweep, twist) => g.rotation.set(twist * sd * .5 - tuck * .1, sd * (sweep - tuck * .5), sd * (flap + tuck * .25), 'YZX');
  fl(P.ffl, 1, fFlap, fSweep, fTwist); fl(P.ffr, -1, fFlap, fSweep, fTwist); fl(P.rfl, 1, rFlap, rSweep, 0); fl(P.rfr, -1, rFlap, rSweep, 0);
  P.lamp.rotation.set(u.sx, 0, u.sw);
  P.pennant.rotation.set(0, Math.sin(tt * 2.3) * .08 * sw + .12 * k * sw, 0);
  u.flagMat.userData.u.uTime.value = tt; u.flagMat.userData.u.uSway.value = .045 * (1 + k) * sw;
  u.mat.userData.u.uGlow.value = .95 + Math.sin(tt * 7.3) * .04 * sw + Math.sin(tt * 11.1) * .03 * sw;
}

const COVEFOLK_LIST = [
  { key: "odo", label: "Odo the otter miller", make: makeOdo, get tris() { return covefolkTris(covefolkNames("odo")); }, acts: ["wave", "talk", "nod", "flag"], walk: true, budget: 5000,
    note: "Odo the otter miller, flour sack on his back; the flag one-shot is for when Pip blows the first conch." },
  { key: "snapclaw", label: "Snapclaw, sandstone hermit crab (foe)", make: makeSnapclaw, get tris() { return covefolkTris(covefolkNames("snapclaw")); }, acts: ["popout", "pinch", "hurt"], walk: true, budget: 2000,
    note: "A hermit crab under a sandstone block: tucked in it looks like a plain cove stepping block; it pops out, scuttles sideways and pinches." },
  { key: "shellback", label: "Shellback the ferry turtle", make: makeShellback, get tris() { return covefolkTris(covefolkNames("shellback")); }, acts: ["dive", "surface"], budget: 4000,
    note: "Shellback the ferry turtle: Pip rides the round plank deck; swim = slow flipper strokes, dive sinks the deck just under the water and comes back." }
];
/* <</EPIC covefolk>> */
/* <<EPIC coveworks>> */
/* ======================= COVEWORKS: Conch Cove works: the watermill and the cove structures
   Every model here was fitted to Christopher's reference art (the H1 watermill sheet and the K2 cove structures kit), sculpted dense (17,243,973 triangles for the group),
   painted from the art and baked onto these faceted game shapes and ONE shared atlas (nearest filtering).
   The atlas alpha is a glow mask (255 = none, 55 = full), raised by each material's uGlow.
   Built one model at a time (models/coveworks/<model>/), then packed together by tools/epic/pack.py.
   Needs: THREE, window.__TEX (keys coveworks_atlas, coveworks_mesh, coveworks_rig), tex(key). Everything faces +z, base at y = 0, 1 unit = 1 m.
   Pieces are named '<model>.<piece>'. Each make<Thing>() returns a THREE.Group with
   userData = { tris, pieces, parts, anim(root, t, moving, dt), play(name), setFlash(v), setFade(v), floor? }.
   userData.pose (set by the proof scripts) freezes a frame: { t, still, act, at, ... }.
   makeWatermill(): 11.7 x 12.6 m footprint, 8.3 m to the ridge (rooster 10.2 m); pieces body, wheel (userData.wheelSpeed, 0.6 rad/s), door (hinge), vane, water (separate sheets, setWater); floor = ridge balcony {y 8.20, w, d, x, z}; one-shots open, close
   makeConchPost(): 3.0 m tall bent timber post on five stones, the arm reaching 1.6 m along +x; parts post (still, grass sways) and conch (chain + shell on a pivot under the arm rope); no floor; one-shot blow
   makeArchBridge(): 8.2 m long (z) x 4.2 m wide, deck crown 2.48 m, arch 5.8 m wide x 2.0 m high; pieces body, grass (sways); floor = { profile [[z, y] x 11] along the span, w 1.99 (clear width), x }; no one-shots
   makeJetty(): 6.0 m long (z) wooden jetty, deck 2.59 m wide, top 1.72 m up; four rope-lashed posts on stones; one still piece (jetty); floor { y 1.72, w 2.59, d 5.67 } on the origin; no one-shots
   makeSluiceGate(): 3.0 m wide sluice (two stepped stone piers, lintel beam, iron posts); parts body (still, grass sways), gate (slides up 0.78 m in its posts: userData.setGate(0..1), 1 = fully up) and wheel (crank wheel on a pivot at the hub, 3 turns over the travel); no floor; one-shots open / close (about 2 s)
   makeFlume(opt): 4.0 m long (z, ends flush at -2 / +2 so sections tile) x 1.25 m wide, 1.65 m tall; pieces flume, water (setWater), spill (setSpill, +z end; opt.spill false hides it); channel { y 1.34, w 0.48, x -0.06 }; no one-shots
   makeBucketLift(): 5.8 m tall timber lift (post on a stone footing at +x, beam reaching 4.4 m along -x, pulley axle 4.63 m up), 2 x 2 m slatted cage under the pulley; parts base (still, grass sways), post (stretches), head (beam/brace/strap), pulley (pivot at the axle, turns with the lift), rope (stretches), cage (with ring + slings); userData.setLift(h) raises the cage h m off the ground (0 .. maxLift(), 0.40 m at the drawn top), userData.setTop(y) puts the pulley axle at y m (>= 4.24; the post and rope stretch, the travel grows with it); floor = the cage floor { y 0.35, w 2.0, d 2.0, x -2.09, z -0.11, part: cage }; no one-shots
   makeBlockStack(): 2.16 m wide (x), 1.82 m deep (z), 1.63 m tall; three still pieces a (left ground block), b (right ground block), c (top block), each about 1 m across (a 0.86 m tall, b 0.92, c 0.64), each its stone and grass cap; tuft tips sway; userData.blocks gives each block centre/yaw/width/top; no one-shots
   makeStepBlock(): 0.89 m wide (x), 1.00 m deep (z), 0.44 m tall faceted sandstone block; one still piece (block); floor { y 0.44, w 0.79, d 0.89 } on the origin; no one-shots
   makeGiantClam(): 2.5 m wide, 1.3 m tall shut; parts body (bottom shell, still), lid (top shell on a hinge pivot at the back: userData.setOpen(0..1), 1 = 55 deg up) and pearl (own piece, faint glow); no floor; one-shots open / close
======================= */
let COVEWORKS_ATLAS = null, COVEWORKS_P = null, COVEWORKS_RIG = null;
function coveworksInit() {
  if (COVEWORKS_P) return;
  COVEWORKS_ATLAS = tex('coveworks_atlas', 1); COVEWORKS_ATLAS.wrapS = COVEWORKS_ATLAS.wrapT = THREE.ClampToEdgeWrapping;
  COVEWORKS_RIG = JSON.parse(window.__TEX.coveworks_rig); COVEWORKS_P = coveworksReadMesh();
}
function coveworksRig(model) { coveworksInit(); return COVEWORKS_RIG.models[model]; }
function coveworksReadMesh() {
  const T = window.__TEX, s = atob(T.coveworks_mesh.slice(T.coveworks_mesh.indexOf(',') + 1)), a = new Uint8Array(s.length);
  for (let i = 0; i < s.length; i++) a[i] = s.charCodeAt(i);
  const dv = new DataView(a.buffer), n = dv.getUint32(4, true), Q = COVEWORKS_RIG.posq, out = {}; let o = 8;
  for (let k = 0; k < n; k++) {
    const ln = dv.getUint16(o, true); o += 2; let name = ''; for (let i = 0; i < ln; i++) name += String.fromCharCode(a[o + i]); o += ln;
    const nv = dv.getUint32(o, true), nt = dv.getUint32(o + 4, true), fl = a[o + 8], fx = fl & 1, sw = fl & 2; o += 9;
    const pos = new Float32Array(nv * 3), uv = new Float32Array(nv * 2), idx = new Uint16Array(nt * 3);
    for (let i = 0; i < nv * 3; i++, o += 2) pos[i] = dv.getInt16(o, true) / Q;
    for (let i = 0; i < nv * 2; i++, o += 2) uv[i] = dv.getUint16(o, true) / 65535;
    for (let i = 0; i < nt * 3; i++, o += 2) idx[i] = dv.getUint16(o, true);
    const col = new Uint8Array(nv * 3).fill(255);
    if (fx) { for (let i = 0; i < nv; i++) col[i * 3] = col[i * 3 + 1] = col[i * 3 + 2] = a[o + i]; o += nv; }   // per-vertex brightness (additive light pieces)
    const g = new THREE.BufferGeometry();
    if (sw) { const w = new Float32Array(nv); for (let i = 0; i < nv; i++) w[i] = a[o + i] / 255; o += nv; g.setAttribute('sway', new THREE.BufferAttribute(w, 1)); }   // sway weight (tips 1, roots 0)
    g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
    g.setAttribute('color', new THREE.BufferAttribute(col, 3, true));   // also lets the viewer's "Show triangles" find these meshes
    g.setIndex(new THREE.BufferAttribute(idx, 1)); g.computeVertexNormals(); g.computeBoundingSphere();
    out[name] = { geo: g, tris: nt, pos, fx: !!fx };
  }
  return out;
}
const coveworksTris = names => { coveworksInit(); return names.reduce((s, n) => s + COVEWORKS_P[n].tris, 0); };
const coveworksNames = model => { coveworksInit(); return Object.keys(COVEWORKS_P).filter(n => n.startsWith(model + '.')); };
// Pip's baked look (art shading kept, uLit of the scene light, dithered fade) + hit flash + glow from the atlas alpha.
// opt.sway (metres): wind sway for pieces stored with a per-vertex sway weight (plants, cloth, ropes, like the trees);
// drive it with mat.userData.u.uTime.value = <group>T(root, t) in anim(); uSway scales it (0 = still).
function makeCoveworksMat(opt = {}) {
  coveworksInit();
  const m = new THREE.MeshLambertMaterial({ map: COVEWORKS_ATLAS, flatShading: true, side: opt.side ?? THREE.FrontSide });
  m.userData.u = { uFade: { value: 1 }, uLit: { value: opt.lit ?? .3 }, uFlash: { value: 0 }, uGlow: { value: opt.glow ?? 0 }, uTint: { value: new THREE.Color(...(opt.tint || [.5, .3, .05])) },
    uTime: { value: 0 }, uSway: { value: opt.sway ?? 0 }, uSwayF: { value: opt.swayFreq ?? 1 } };
  m.onBeforeCompile = sh => {
    Object.assign(sh.uniforms, m.userData.u);
    if (opt.sway !== undefined) sh.vertexShader = sh.vertexShader
      .replace('#include <common>', `#include <common>
attribute float sway; uniform float uTime, uSway, uSwayF;`)
      .replace('#include <begin_vertex>', `#include <begin_vertex>
{ vec4 wo = modelMatrix * vec4(0., 0., 0., 1.); float ph = wo.x * .37 + wo.z * .53 + position.y * .4, k = sway * uSway, tt = uTime * uSwayF;
  transformed.x += k * (sin(tt * 1.15 + ph) + .33 * sin(tt * 2.3 + ph * 1.7 + 1.));
  transformed.z += k * .64 * sin(tt * .93 + ph * .8 + 2.);
  transformed.y -= k * .15 * (1. + sin(tt * 1.15 + ph)); }`);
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
  m.customProgramCacheKey = () => 'coveworksBake' + (opt.side === THREE.DoubleSide ? '2' : '') + (opt.sway !== undefined ? 's' : '');
  return bakeSit(m);
}
// additive light (flames, glints, water sheets): colour = atlas texel x per-vertex brightness x uAmt
function makeCoveworksFxMat(amt = 1) {
  coveworksInit();
  const m = new THREE.MeshBasicMaterial({ map: COVEWORKS_ATLAS, vertexColors: true, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide, fog: false });
  m.userData.u = { uFade: { value: 1 }, uAmt: { value: amt } };
  m.onBeforeCompile = sh => {
    Object.assign(sh.uniforms, m.userData.u);
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', '#include <common>\nuniform float uFade, uAmt;')
      .replace('#include <opaque_fragment>', 'outgoingLight *= uAmt * uFade; diffuseColor.a = 1.;\n#include <opaque_fragment>');
  };
  m.customProgramCacheKey = () => 'coveworksFx';
  return m;
}
// a mesh for one baked piece ('<model>.<piece>'); the geometry is shared, so clone it first if you will edit its vertices
function coveworksMesh(name, mat) { coveworksInit(); const p = COVEWORKS_P[name]; if (!p) throw new Error('coveworks: no piece ' + name); return new THREE.Mesh(p.geo, mat); }
// a pivot group at a rig point, holding one piece re-centred on that point (so rotating the group turns the piece about the pivot)
function coveworksPivot(name, mat, at) {
  const g = new THREE.Group(); g.position.set(at[0], at[1], at[2]); const m = coveworksMesh(name, mat); m.position.set(-at[0], -at[1], -at[2]); g.add(m); g.userData.mesh = m; return g;
}
function coveworksCommon(root, mats, fx = []) {
  Object.assign(root.userData, {
    setFade: v => { for (const m of mats.concat(fx)) m.userData.u.uFade.value = v; },
    setFlash: v => { for (const m of mats) m.userData.u.uFlash.value = Math.max(0, Math.min(1, v)); } });
}
// one-shots: play(name) calls coveworksStart(root, name); anim() calls coveworksAct(root, dt, { name: seconds, ... }) which returns
// { name, at } (seconds since the one-shot started) or null when idle. A frozen pose { act, at } overrides it for the proof frames.
function coveworksStart(root, name) { root.userData.act = name; root.userData.actT = 0; }
function coveworksAct(root, dt, len) {
  const u = root.userData, Q = u.pose;
  if (Q) return Q.act ? { name: Q.act, at: Q.at ?? 0 } : null;
  if (!u.act) return null;
  u.actT = (u.actT || 0) + (dt || 0);
  if (u.actT >= (len[u.act] ?? 1)) { u.act = null; u.actT = 0; return null; }
  return { name: u.act, at: u.actT };
}
// the clock a model should use: the frozen pose time if any, else the scene time
const coveworksT = (root, t) => { const Q = root.userData.pose; return Q && Q.t !== undefined ? Q.t : t; };

/* ---------------- Watermill ---------------- */
// Watermill (H1 sheet). makeWatermill() -> THREE.Group; base y = 0, faces +z (the porch and front door), the waterwheel on the +x side,
// centred on its footprint, 1 unit = 1 m (8.3 m to the ridge, 10.2 m to the rooster's comb).
// Pieces: body (house, roofs, chimney, porch, deck, railings, windows, ivy, balcony, flume frame), wheel (turns on its axle along x:
// userData.wheelSpeed rad/s, default 0.6, the front of the wheel goes down under the falling water), door (hinged on its right edge,
// play('open') / play('close'), it stays open or shut), vane (the rooster and arrow, wanders slowly about its spindle), water (
// sheets: the fall from the flume, the fall under the wheel, the foam; userData.setWater(false) hides it). The lit windows and the porch
// lantern glow (atlas alpha). userData.floor = the balcony on the ridge Pip can stand on: { y, w, d, x, z } (x, z = its centre).
// userData.pose (proof frames): { t, still, act, at, wheel (angle), door (0 shut .. 1 open), vane (angle), water (bool) }.
const coveworksWatermillActs = { open: .9, close: .9 };
const coveworksWatermillEase = s => { s = Math.min(1, Math.max(0, s)); return s * s * (3 - 2 * s); };
function makeWatermill() {
  coveworksInit();
  const R = coveworksRig('watermill'), root = new THREE.Group();
  const mat = makeCoveworksMat({ glow: .6, tint: [.45, .25, .02] }), vmat = makeCoveworksMat({ side: THREE.DoubleSide });
  // the water sheets keep the drawn blue and white foam: the baked material, both faces, a little glow (an additive light washed them out
  // to white on the sand-coloured ground); the level shows or hides them with userData.setWater(on)
  const wmat = makeCoveworksMat({ side: THREE.DoubleSide, glow: .35, tint: [.05, .12, .2], lit: .2 });
  root.add(coveworksMesh('watermill.body', mat));
  const wheel = coveworksPivot('watermill.wheel', mat, R.wheel); root.add(wheel);
  const door = coveworksPivot('watermill.door', mat, R.door); root.add(door);
  const vane = coveworksPivot('watermill.vane', vmat, R.vane); root.add(vane);
  const water = coveworksMesh('watermill.water', wmat); root.add(water);
  const names = coveworksNames('watermill');
  root.userData = {
    tris: coveworksTris(names), pieces: names.length, parts: { wheel, door, vane }, water, mat,
    wheelSpeed: .6, wheelAng: 0, door: 0, doorFrom: 0, doorTo: 0,
    floor: { y: R.floor.y, w: R.floor.w, d: R.floor.d, x: R.floor.x, z: R.floor.z },
    anim: coveworksWatermillAnim,
    play(name) {
      const u = root.userData; if (!coveworksWatermillActs[name]) return;
      u.doorFrom = u.door; u.doorTo = name === 'open' ? 1 : 0; coveworksStart(root, name);
    },
    setWater(on) { water.visible = !!on; }
  };
  coveworksCommon(root, [mat, vmat, wmat]);
  coveworksWatermillAnim(root, 0, false, 0);
  return root;
}
function coveworksWatermillAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, tt = coveworksT(root, t), still = !!(Q && Q.still), P = u.parts;
  // wheel: turns steadily (a frozen frame can set its angle)
  if (Q && Q.wheel !== undefined) u.wheelAng = Q.wheel; else if (Q) u.wheelAng = still ? 0 : tt * u.wheelSpeed; else u.wheelAng += (dt || 0) * u.wheelSpeed;
  P.wheel.rotation.x = u.wheelAng;
  // door: one-shots ease it open (outward, onto the porch) or shut; it keeps its last state
  const A = coveworksAct(root, dt, coveworksWatermillActs);
  if (A) {
    const s = coveworksWatermillEase(A.at / coveworksWatermillActs[A.name]);
    const from = Q ? (A.name === 'open' ? 0 : 1) : u.doorFrom, to = A.name === 'open' ? 1 : 0;
    u.door = from + (to - from) * s;
  } else if (Q && Q.door !== undefined) u.door = Q.door;
  else if (!Q) u.door = u.doorTo;
  P.door.rotation.y = u.door * 1.45;
  // the rooster wanders slowly with the wind
  P.vane.rotation.y = Q && Q.vane !== undefined ? Q.vane : (still ? 0 : .9 * Math.sin(tt * .11) + .3 * Math.sin(tt * .37 + 1.3));
  if (Q && Q.water !== undefined) u.water.visible = !!Q.water;
  // lamp-light flicker of the lit windows and lantern
  u.mat.userData.u.uGlow.value = still ? .6 : .56 + .05 * Math.sin(tt * 1.7) + .03 * Math.sin(tt * 5.3 + 2);
}

/* ---------------- Conch post ---------------- */
// Conch post (K2 cove structures kit, top-left): a bent timber post on a footing of five stones with two grass tufts, three rope turns
// round its foot and two round the arm, and a pink spiny conch hanging from the arm on three chain links.
// Pieces: post (still; the grass tips sway in the wind), conch (the chain + shell, on a pivot at the chain's top under the arm rope,
// coveworksRig('conchpost').pivot). Moves: the conch swings gently on its chain (a slow pendulum, mostly front-to-back, a little
// along the arm, a slight turn); play('blow') kicks it away (as if Pip just blew it) and lets the swing die away.
// Frozen frames: userData.pose = { t, still, act, at }. No floor.
const COVEWORKS_CONCHPOST_ACTS = { blow: 3.6 };
function makeConchPost() {
  coveworksInit();
  const R = coveworksRig('conchpost'), mat = makeCoveworksMat({ lit: .3, sway: .03, swayFreq: 1.3 }), cmat = makeCoveworksMat({ lit: .3 });
  const root = new THREE.Group(), post = coveworksMesh('conchpost.post', mat), conch = coveworksPivot('conchpost.conch', cmat, R.pivot);
  root.add(post, conch);
  const names = coveworksNames('conchpost');
  root.userData = {
    parts: { post, conch }, mat, cmat, tris: coveworksTris(names), pieces: names.length, hang: R.pivot,
    anim: coveworksConchPostAnim, play(name) { if (COVEWORKS_CONCHPOST_ACTS[name]) coveworksStart(root, name); }
  };
  coveworksCommon(root, [mat, cmat]);
  coveworksConchPostAnim(root, 0, false, 0);
  return root;
}
function coveworksConchPostAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, still = !!(Q && Q.still), tt = coveworksT(root, t), sw = still ? 0 : 1;
  const A = coveworksAct(root, dt, COVEWORKS_CONCHPOST_ACTS), W = 3.0;            // pendulum about 1 m long: one swing every ~2 s
  // idle: a gentle swing, its size drifting slowly like a breeze
  const gust = .75 + .25 * Math.sin(tt * .37);
  let rx = Math.sin(tt * W) * .05 * gust * sw, rz = Math.sin(tt * W * .93 + 1.3) * .02 * sw, ry = Math.sin(tt * .8) * .06 * sw;
  if (A && A.name === 'blow') {
    // a jolt away from the front (toward -z), then a swing that dies away, with a little spin and a short shiver along the arm
    const a = A.at, e = Math.exp(-a * 1.05), k = Math.min(1, a / .06);
    rx += .45 * k * e * Math.cos(a * W - .25);                                  // + = the shell swings back (-z), away from the front
    rz += .05 * Math.sin(a * 9) * Math.exp(-a * 3);
    ry += .35 * Math.sin(a * 4.2) * Math.exp(-a * 1.4);
  }
  u.parts.conch.rotation.set(rx, ry, rz);
  u.mat.userData.u.uTime.value = tt; u.mat.userData.u.uSway.value = .03 * sw;
}

/* ---------------- Stone arch footbridge ---------------- */
// Stone arch footbridge (K2 sheet, top row middle). makeArchBridge() -> THREE.Group; base y = 0, 1 unit = 1 m, centred on its
// footprint. The span runs along z (8 m end to end): the stepped stone landing is the +z end, the deck curves up to the crown (2.5 m)
// over a 5.8 m wide stone arch and down to the right end (-z) with its stone pillar and grassy ledge; the drawn arch face is +x.
// Pieces: body (arch ring of whole voussoir stones, spandrels, landing, end blocks, timber posts and rails), grass (tufts that sway
// in the wind). userData.floor = the walking surface along the span: { profile: [[z, y], ...] (landing top, then the deck curve),
// w (clear width between the railing posts), x (deck centre) }. No one-shots. userData.pose: { t, still } freezes the grass.
function makeArchBridge() {
  coveworksInit();
  const R = coveworksRig('archbridge'), root = new THREE.Group();
  const mat = makeCoveworksMat({}), gmat = makeCoveworksMat({ sway: .05, swayFreq: .8 });
  root.add(coveworksMesh('archbridge.body', mat));
  root.add(coveworksMesh('archbridge.grass', gmat));
  const names = coveworksNames('archbridge');
  root.userData = {
    tris: coveworksTris(names), pieces: names.length, parts: {}, gmat,
    floor: { profile: R.floor.profile.map(p => p.slice()), w: R.floor.w, x: R.floor.x },
    anim: coveworksArchBridgeAnim,
    play(name) { }
  };
  coveworksCommon(root, [mat, gmat]);
  coveworksArchBridgeAnim(root, 0, false, 0);
  return root;
}
function coveworksArchBridgeAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, still = !!(Q && Q.still);
  u.gmat.userData.u.uTime.value = coveworksT(root, t);
  u.gmat.userData.u.uSway.value = still ? 0 : .05;
}

/* ---------------- Wooden jetty ---------------- */
// Wooden jetty (K2 cove structures kit, top-right): six thick planks laid across a 6 m deck (the fifth plank narrow, as drawn), four
// square posts lashed with two rope turns just under the deck, each post standing on a blue-grey footing stone.
// One still piece: jetty. The plank top is a flat floor Pip can walk on: userData.floor = { y, w, d } (centred on the origin,
// d along z = the jetty's length). The posts poke up through the corners (coveworksRig('jetty').posts / postTops / postHalf).
// Nothing moves; userData.pose is accepted (frozen frames) but changes nothing.
function makeJetty() {
  coveworksInit();
  const R = coveworksRig('jetty'), mat = makeCoveworksMat({ lit: .3 });
  const root = new THREE.Group(), body = coveworksMesh('jetty.jetty', mat);
  root.add(body);
  const names = coveworksNames('jetty');
  root.userData = {
    parts: { body }, mat, tris: coveworksTris(names), pieces: names.length,
    floor: { y: R.floor.y, w: R.floor.w, d: R.floor.d }, posts: R.posts, postTops: R.postTops, postHalf: R.postHalf,
    anim: coveworksJettyAnim, play() {}
  };
  coveworksCommon(root, [mat]);
  return root;
}
function coveworksJettyAnim(root, t, moving, dt) { root.userData.mat.userData.u.uTime.value = coveworksT(root, t); }

/* ---------------- Sluice gate ---------------- */
// Sluice gate with crank (K2 cove structures kit, middle row left): a gate of four thick planks with two bolted iron bands, sliding in
// two iron posts between two stepped stone piers; a timber lintel beam with iron straps and two timber blocks on top, the dark nut block
// under the beam with the gate's lifting stem, grass on the pier stones, and an iron crank wheel with a wooden grip on the right pier.
// Pieces: body (still; the grass tips sway in the wind), gate (slides straight up in its posts, behind the beam; its stem rises up
// through the nut and the hole in the beam's top) and wheel (on a pivot at the hub, coveworksRig('sluice').hub, turning about
// coveworksRig('sluice').axle). userData.setGate(0..1) sets the gate (0 = shut, 1 = fully up, rig.rise metres); the wheel turns
// rig.turns times over the full travel. play('open') / play('close') wind it up / down over 2 s (eased) and leave it there.
// Frozen frames: userData.pose = { t, still, act, at, gate }. No floor.
const COVEWORKS_SLUICE_ACTS = { open: 2.0, close: 2.0 };
function makeSluiceGate() {
  coveworksInit();
  const R = coveworksRig('sluice'), mat = makeCoveworksMat({ lit: .3, sway: .025, swayFreq: 1.2 }), gmat = makeCoveworksMat({ lit: .3 });
  const root = new THREE.Group(), body = coveworksMesh('sluice.body', mat), gate = coveworksMesh('sluice.gate', gmat);
  const wheel = coveworksPivot('sluice.wheel', gmat, R.hub);
  root.add(body, gate, wheel);
  const names = coveworksNames('sluice');
  const u = root.userData = {
    parts: { body, gate, wheel }, mat, gmat, tris: coveworksTris(names), pieces: names.length, gate: 0, rise: R.rise, hub: R.hub,
    axle: new THREE.Vector3(R.axle[0], R.axle[1], R.axle[2]).normalize(), turns: R.turns,
    setGate(v) { u.gate = Math.max(0, Math.min(1, v)); u.target = null; u.act = null; coveworksSluiceApply(root, u.gate); },
    anim: coveworksSluiceAnim,
    play(name) { if (!COVEWORKS_SLUICE_ACTS[name]) return; u.from = u.gate; u.target = name === 'open' ? 1 : 0; coveworksStart(root, name); }
  };
  coveworksCommon(root, [mat, gmat]);
  coveworksSluiceAnim(root, 0, false, 0);
  return root;
}
function coveworksSluiceApply(root, g) {
  const u = root.userData;
  u.parts.gate.position.y = u.rise * g;
  u.parts.wheel.quaternion.setFromAxisAngle(u.axle, -g * u.turns * Math.PI * 2);   // winding up turns the grip over the top, toward the gate
}
function coveworksSluiceAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, tt = coveworksT(root, t), sw = Q && Q.still ? 0 : 1;
  const A = coveworksAct(root, dt, COVEWORKS_SLUICE_ACTS);
  let g = u.gate;
  if (A) {
    const to = A.name === 'open' ? 1 : 0, from = Q ? (Q.gate ?? 1 - to) : (u.from ?? 1 - to);
    const k = Math.min(1, A.at / COVEWORKS_SLUICE_ACTS[A.name]), e = k * k * (3 - 2 * k);
    g = from + (to - from) * e;
  } else if (Q && Q.gate !== undefined) g = Q.gate;
  else if (u.target !== null && u.target !== undefined) { g = u.target; u.target = null; }     // a one-shot just ended: settle on its end
  if (!Q) u.gate = g;
  coveworksSluiceApply(root, g);
  u.mat.userData.u.uTime.value = tt; u.mat.userData.u.uSway.value = .025 * sw;
}

/* ---------------- Water flume section ---------------- */
// Water flume section (K2 cove structures kit, middle row, middle): a 4 m timber trough (two thick side walls on a floor board, open on
// top) wrapped by four iron U-straps, standing on three splayed trestles (two legs and an X of braces each) on stone footings.
// makeFlume(opt) -> THREE.Group; base y = 0, the trough runs along z from -2 to +2 m (ends flush, so sections tile end to end with
// their origins 4 m apart along z; the drawn spill is at the +z end), centred on x = 0.
// Pieces: flume (still), water (the drawn water surface; userData.setWater(false) hides it when the level runs its own water),
// spill (the drawn fall off the +z end and its foam; userData.setSpill(false) hides it - show it only on the last section of a run;
// opt.spill === false starts it hidden). userData.channel = { y (inside floor height), w (inside width), x (its centre), top, water }.
// opt.sections = n (default 1) builds n sections in a row toward -z (section k's origin at z = -4k), the spill only on the first (+z end).
// Nothing moves; userData.pose (frozen frames) may carry { water, spill } (booleans).
function makeFlume(opt = {}) {
  coveworksInit();
  const R = coveworksRig('flume'), mat = makeCoveworksMat({ lit: .3 }), wmat = makeCoveworksMat({ side: THREE.DoubleSide, lit: .2 });
  const root = new THREE.Group(), body = coveworksMesh('flume.flume', mat), water = coveworksMesh('flume.water', wmat), spill = coveworksMesh('flume.spill', wmat);
  root.add(body, water, spill);
  spill.visible = opt.spill !== false;
  const more = [];
  for (let k = 1; k < (opt.sections || 1); k++) {
    const b = coveworksMesh('flume.flume', mat), w = coveworksMesh('flume.water', wmat); b.position.z = w.position.z = -R.len * k; root.add(b, w); more.push(w);
  }
  const names = coveworksNames('flume');
  root.userData = {
    parts: { body, water, spill }, mat, wmat, tris: coveworksTris(names) + (coveworksTris(['flume.flume']) + coveworksTris(['flume.water'])) * more.length, pieces: names.length, more,
    channel: Object.assign({}, R.channel), len: R.len, ends: [-R.len / 2, R.len / 2], trestles: R.trestles,
    anim: coveworksFlumeAnim, play() {},
    setWater(on) { water.visible = !!on; more.forEach(w => { w.visible = !!on; }); }, setSpill(on) { spill.visible = !!on; }
  };
  coveworksCommon(root, [mat, wmat]);
  return root;
}
function coveworksFlumeAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose;
  if (Q && Q.water !== undefined) u.setWater(Q.water);
  if (Q && Q.spill !== undefined) u.parts.spill.visible = !!Q.spill;
  u.mat.userData.u.uTime.value = coveworksT(root, t);
}

/* ---------------- Bucket lift cage ---------------- */
// Bucket lift cage (K2 cove structures kit, middle row right): a square timber post on a two-block stone footing with grass, a beam
// reaching out along -x with a brace and an iron cap, an iron strap holding a big wooden pulley (two flanges round a groove), the
// braided rope down from the groove to an iron ring, and four sling ropes from the ring to the corners of a slatted timber cage
// (bottom tray, four corner posts, top rails, a slat in each side, iron corner plates, bolts).
// Pieces: base (still; the grass tips sway), post (its lower length stretches with setTop), head (beam, brace, cap, strap: moves
// up / down with setTop), pulley (on a pivot at its axle, coveworksRig('bucketlift').axle; turns as the cage moves), rope (stretched
// between the ring and the groove), cage (with ring and slings; rides up and down with setLift).
// userData.setLift(h): raises the cage h metres off the ground (0 = resting on the ground; clamped to 0 .. userData.maxLift(), which
// keeps the ring under the groove). userData.setTop(y): puts the pulley's axle at height y (metres above the base; the drawn height
// is rig.axle[1], at least rig.minTop) - the post stretches, the head and pulley move with it, the rope stretches, and the lift's
// travel grows by the same amount. The cage floor is a floor: userData.floor = { y, w, d, x, z, part: 'cage' } (x, z = its centre;
// it rides on parts.cage). No one-shots. Frozen frames: userData.pose = { t, still, lift, top }.
function makeBucketLift() {
  coveworksInit();
  const R = coveworksRig('bucketlift'), mat = makeCoveworksMat({ lit: .3, sway: .03, swayFreq: 1.2 }), cmat = makeCoveworksMat({ lit: .3 });
  const root = new THREE.Group(), base = coveworksMesh('bucketlift.base', mat);
  const post = coveworksMesh('bucketlift.post', cmat); post.geometry = post.geometry.clone();
  const rope = coveworksMesh('bucketlift.rope', cmat); rope.geometry = rope.geometry.clone();
  const head = new THREE.Group(); head.add(coveworksMesh('bucketlift.head', cmat));
  const pulley = coveworksPivot('bucketlift.pulley', cmat, R.axle); head.add(pulley);
  const cage = new THREE.Group(); cage.add(coveworksMesh('bucketlift.cage', cmat));
  root.add(base, post, head, rope, cage);
  const names = coveworksNames('bucketlift');
  const u = root.userData = {
    parts: { base, post, head, pulley, rope, cage }, mat, cmat, tris: coveworksTris(names), pieces: names.length,
    lift: 0, top: R.axle[1], axle: R.axle, groove: R.groove,
    postY: Float32Array.from(post.geometry.attributes.position.array), ropeY: Float32Array.from(rope.geometry.attributes.position.array),
    floor: { y: R.floor.y, w: R.floor.w, d: R.floor.d, x: R.floor.x, z: R.floor.z, part: 'cage' },
    maxLift() { return Math.max(0, R.maxLift + (u.top - R.axle[1])); },
    setLift(h) { u.lift = Math.max(0, Math.min(u.maxLift(), h)); coveworksBucketLiftApply(root, u.lift, u.top); },
    setTop(y) { u.top = Math.max(R.minTop, y); u.lift = Math.min(u.lift, u.maxLift()); coveworksBucketLiftApply(root, u.lift, u.top); },
    anim: coveworksBucketLiftAnim, play() {}
  };
  coveworksCommon(root, [mat, cmat]);
  coveworksBucketLiftAnim(root, 0, false, 0);
  return root;
}
function coveworksBucketLiftApply(root, lift, top) {
  const u = root.userData, R = coveworksRig('bucketlift'), dy = top - R.axle[1];
  u.parts.head.position.y = dy;
  u.parts.cage.position.y = lift;
  u.parts.pulley.rotation.z = -lift / u.groove;                 // the rope's free side rises with the cage: the sheave rolls with it
  // post: the part above postCut (where the brace meets it) moves with the head; below it, the post stretches from its foot
  const pp = u.parts.post.geometry.attributes.position, P0 = u.postY, y0 = R.postFoot, yc = R.postCut;
  for (let i = 0; i < pp.count; i++) {
    const y = P0[i * 3 + 1]; pp.array[i * 3 + 1] = y >= yc - 1e-3 ? y + dy : y + dy * Math.max(0, (y - y0) / (yc - y0));
  }
  pp.needsUpdate = true; u.parts.post.geometry.computeBoundingSphere();
  // rope: its bottom ring rides with the cage, everything from the groove up (the bend over the sheave) with the head
  const rp = u.parts.rope.geometry.attributes.position, Q0 = u.ropeY, mid = (R.ropeBot + R.ropeTop) / 2;
  for (let i = 0; i < rp.count; i++) { const y = Q0[i * 3 + 1]; rp.array[i * 3 + 1] = y < mid ? y + lift : y + dy; }
  rp.needsUpdate = true; u.parts.rope.geometry.computeBoundingSphere();
}
function coveworksBucketLiftAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, tt = coveworksT(root, t), sw = Q && Q.still ? 0 : 1;
  if (Q && (Q.lift !== undefined || Q.top !== undefined)) {
    const top = Q.top ?? u.top, lim = Math.max(0, coveworksRig('bucketlift').maxLift + (top - u.axle[1]));
    coveworksBucketLiftApply(root, Math.max(0, Math.min(lim, Q.lift ?? u.lift)), top);
  } else coveworksBucketLiftApply(root, u.lift, u.top);
  u.mat.userData.u.uTime.value = tt; u.mat.userData.u.uSway.value = .03 * sw;
}

/* ---------------- Sandstone block stack (3, grass caps) ---------------- */
// Sandstone block stack (K2 cove structures kit, bottom row, first): three faceted sandstone blocks about 1 m across, each with a grass
// cap (flat top, a skirt, a ring of hanging faceted tufts and a few upward tufts on the rim). Two blocks stand on the ground (a left,
// b right) and the third (c) rests on both. Each block is its own still piece (root.userData.parts.a / .b / .c) so a level can reuse
// or rearrange them; userData.blocks gives each one's centre, yaw, width and top height. The tuft tips sway in the wind.
// userData.pose is accepted (frozen frames: t sets the wind clock; still = no sway).
function makeBlockStack() {
  coveworksInit();
  const R = coveworksRig('blockstack'), mat = makeCoveworksMat({ lit: .3, sway: .025, swayFreq: 1.2 });
  const root = new THREE.Group(), parts = {};
  for (const k of ['a', 'b', 'c']) { parts[k] = coveworksMesh('blockstack.' + k, mat); root.add(parts[k]); }
  const names = coveworksNames('blockstack');
  root.userData = {
    parts, mat, tris: coveworksTris(names), pieces: names.length, size: R.size, blocks: R.blocks,
    anim: coveworksBlockStackAnim, play() {}
  };
  coveworksCommon(root, [mat]);
  return root;
}
function coveworksBlockStackAnim(root, t, moving, dt) {
  const u = root.userData, p = u.pose, m = u.mat.userData.u;
  m.uTime.value = coveworksT(root, p && p.t !== undefined ? p.t : t); m.uSway.value = p && p.still ? 0 : .025;
}

/* ---------------- Sandstone stepping block ---------------- */
// Sandstone stepping block (K2 cove structures kit, bottom row, second): a squat faceted sandstone block about 1 m across and 0.44 m
// tall. Its four sides lean out from the bottom edge to a mid ridge and back in to the top edge, every vertical corner is cut, and
// each side breaks into the drawn triangle facets. One still piece: block. The top is flat: a floor Pip can stand on,
// userData.floor = { y, w, d } centred on the origin. Snapclaw (the hiding crab) is painted to look like this block when tucked in.
// Nothing moves; userData.pose is accepted (frozen frames) but changes nothing.
function makeStepBlock() {
  coveworksInit();
  const R = coveworksRig('stepblock'), mat = makeCoveworksMat({ lit: .3 });
  const root = new THREE.Group(), body = coveworksMesh('stepblock.block', mat);
  root.add(body);
  const names = coveworksNames('stepblock');
  root.userData = {
    parts: { body }, mat, tris: coveworksTris(names), pieces: names.length,
    floor: { y: R.floor.y, w: R.floor.w, d: R.floor.d }, size: R.size,
    anim: coveworksStepBlockAnim, play() {}
  };
  coveworksCommon(root, [mat]);
  return root;
}
function coveworksStepBlockAnim(root, t, moving, dt) { root.userData.mat.userData.u.uTime.value = coveworksT(root, t); }

/* ---------------- Giant clam ---------------- */
// Giant clam (K2 cove structures kit, bottom row, third and fourth drawings: shut, and open with its pearl): two thick pink shells with
// radiating ribs (real facets: a ridge at every rim corner, a groove between) and a scalloped cream rim band (18 corners: 9 crests,
// 9 valleys, the back valley at the hinge); a big faintly glowing pearl rests in the bottom shell's bowl.
// Pieces: body (the bottom shell, still), lid (the top shell, on a pivot at the hinge at the back, coveworksRig('clam').hinge; stored in
// its shut pose, a slight gap at the front as drawn) and pearl (its own piece, glowing a little brighter as the lid opens).
// userData.setOpen(0..1) sets the lid (0 = shut, 1 = open as drawn, rig.open radians up from level); play('open') swings it up over
// 1.4 s with a small settle, play('close') drops it shut over 0.8 s with a little bump; both leave it there.
// Frozen frames: userData.pose = { t, still, act, at, open }. No floor.
const COVEWORKS_CLAM_ACTS = { open: 1.4, close: 0.8 };
function makeGiantClam() {
  coveworksInit();
  const R = coveworksRig('clam'), mat = makeCoveworksMat({ lit: .3 }), pmat = makeCoveworksMat({ lit: .3, glow: .3, tint: [.3, .28, .36] });
  const root = new THREE.Group(), body = coveworksMesh('clam.body', mat), lid = coveworksPivot('clam.lid', mat, R.hinge), pearl = coveworksMesh('clam.pearl', pmat);
  root.add(body, lid, pearl);
  const names = coveworksNames('clam');
  const u = root.userData = {
    parts: { body, lid, pearl }, mat, pmat, tris: coveworksTris(names), pieces: names.length, open: 0, hinge: R.hinge, closedAng: R.closed, openAng: R.open,
    setOpen(v) { u.open = Math.max(0, Math.min(1, v)); u.target = null; u.act = null; coveworksClamApply(root, u.open, 0); },
    anim: coveworksClamAnim,
    play(name) { if (!COVEWORKS_CLAM_ACTS[name]) return; u.from = u.open; u.target = name === 'open' ? 1 : 0; coveworksStart(root, name); }
  };
  coveworksCommon(root, [mat, pmat]);
  coveworksClamAnim(root, 0, false, 0);
  return root;
}
function coveworksClamApply(root, k, tt) {
  const u = root.userData, ang = u.closedAng + (u.openAng - u.closedAng) * k;
  u.parts.lid.rotation.x = -(ang - u.closedAng);                                   // + angle lifts the front about the hinge at the back
  u.pmat.userData.u.uGlow.value = .25 + .35 * Math.max(0, Math.min(1, k)) + .06 * Math.sin(tt * 1.7);   // a faint, slow shimmer
}
function coveworksClamAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, tt = coveworksT(root, t), sw = Q && Q.still ? 0 : 1;
  const A = coveworksAct(root, dt, COVEWORKS_CLAM_ACTS);
  let k = u.open;
  if (A) {
    const L = COVEWORKS_CLAM_ACTS[A.name], x = Math.min(1, A.at / L);
    if (A.name === 'open') {                                // swing up, overshoot a touch, settle
      const from = Q ? (Q.open ?? 0) : (u.from ?? 0), e = 1 - Math.pow(1 - Math.min(1, x / .75), 3);
      const settle = x > .75 ? .04 * Math.sin((x - .75) / .25 * Math.PI) : 0;
      k = from + (1 - from) * e + settle;
    } else {                                                // drop shut (falls faster at the end), then a small bump as the shells meet
      const from = Q ? (Q.open ?? 1) : (u.from ?? 1), e = Math.min(1, x / .7), f = e * e;
      const bump = x > .7 ? .035 * Math.sin((x - .7) / .3 * Math.PI) : 0;
      k = from * (1 - f) + bump;
    }
  } else if (Q && Q.open !== undefined) k = Q.open;
  else if (u.target !== null && u.target !== undefined) { k = u.target; u.target = null; }   // a one-shot just ended: settle on its end
  if (!Q) u.open = Math.max(0, Math.min(1, k));
  coveworksClamApply(root, k, tt * sw);
}

const COVEWORKS_LIST = [
  { key: "watermill", label: "Watermill", make: makeWatermill, get tris() { return coveworksTris(coveworksNames("watermill")); }, acts: ["open", "close"], budget: 8000,
    note: "The mill from your H1 sheet: the wheel turns under its falling water, the windows and porch lantern glow, the front door opens, and Pip can stand on the little balcony on the ridge." },
  { key: "conchpost", label: "Conch post", make: makeConchPost, get tris() { return coveworksTris(coveworksNames("conchpost")); }, acts: ["blow"], budget: 300,
    note: "Bent timber post on a stone footing; the pink conch swings on its chain, and blow kicks it into a bigger swing." },
  { key: "archbridge", label: "Stone arch footbridge", make: makeArchBridge, get tris() { return coveworksTris(coveworksNames("archbridge")); }, acts: [], budget: 1500,
    note: "The stone footbridge from your K2 kit sheet: Pip can walk over its curved deck between the timber railings; the grass tufts sway." },
  { key: "jetty", label: "Wooden jetty", make: makeJetty, get tris() { return coveworksTris(coveworksNames("jetty")); }, acts: [], budget: 300,
    note: "Six thick planks on four rope-lashed posts standing on blue-grey stones; Pip can walk on the flat plank deck." },
  { key: "sluice", label: "Sluice gate", make: makeSluiceGate, get tris() { return coveworksTris(coveworksNames("sluice")); }, acts: ["open", "close"], budget: 600,
    note: "Plank gate with iron bands between two stone piers; open winds the crank wheel and slides the gate up, close lowers it." },
  { key: "flume", label: "Water flume section", make: makeFlume, get tris() { return coveworksTris(coveworksNames("flume")); }, acts: [], budget: 400,
    note: "A 4 m timber trough on three trestles with iron straps; sections tile end to end, the water and the spill off the end are separate pieces." },
  { key: "bucketlift", label: "Bucket lift cage", make: makeBucketLift, get tris() { return coveworksTris(coveworksNames("bucketlift")); }, acts: [], budget: 500,
    note: "Timber gallows post on a stone footing with a big pulley; a slatted cage hangs from the rope (setLift raises it, setTop sets the pulley height for the level)." },
  { key: "blockstack", label: "Sandstone block stack (3, grass caps)", make: makeBlockStack, get tris() { return coveworksTris(coveworksNames("blockstack")); }, acts: [], budget: 300,
    note: "Three grass-capped sandstone blocks, two on the ground and one resting on top; each block is its own piece and the grass tufts sway." },
  { key: "stepblock", label: "Sandstone stepping block", make: makeStepBlock, get tris() { return coveworksTris(coveworksNames("stepblock")); }, acts: [], budget: 100,
    note: "A squat faceted sandstone block about 1 m across; Pip can stand on its flat top. Snapclaw hides among these." },
  { key: "clam", label: "Giant clam", make: makeGiantClam, get tris() { return coveworksTris(coveworksNames("clam")); }, acts: ["open", "close"], budget: 600,
    note: "Ribbed pink giant clam with a scalloped cream rim; open swings the lid up on its back hinge to show the faintly glowing pearl, close drops it shut." }
];
/* <</EPIC coveworks>> */
/* <<EPIC palms>> */
/* ======================= PALMS: Conch Cove plants: palms, banana, fern, hibiscus, beach grass, coconuts, shells, driftwood
   Every model here was fitted to Christopher's reference art (the K1 tropical plant kit), sculpted dense (12,634,465 triangles for the group),
   painted from the art and baked onto these faceted game shapes and ONE shared atlas (nearest filtering).
   The atlas alpha is a glow mask (255 = none, 55 = full), raised by each material's uGlow.
   Built one model at a time (models/palms/<model>/), then packed together by tools/epic/pack.py.
   Needs: THREE, window.__TEX (keys palms_atlas, palms_mesh, palms_rig), tex(key). Everything faces +z, base at y = 0, 1 unit = 1 m.
   Pieces are named '<model>.<piece>'. Each make<Thing>() returns a THREE.Group with
   userData = { tris, pieces, parts, anim(root, t, moving, dt), play(name), setFlash(v), setFade(v), floor? }.
   userData.pose (set by the proof scripts) freezes a frame: { t, still, act, at, ... }.
   makeCoconutPalm(opts): 6.0 m tall palm, foot at the origin; pieces palm (trunk + fronds, fronds sway) and nuts (3 coconuts on a pivot at the crown); no floor; no one-shots; opts { mat, nmat, sway }
   makeLeaningPalm(opts): 6.0 m tall palm leaning about 4.8 m toward +x (crown at x 4.8), foot at the origin; pieces palm (trunk + fronds, fronds sway) and nuts (3 coconuts on a pivot at the crown); userData.line = { a, b, w, pts } along the trunk top (pts = the bend); no floor; no one-shots; opts { mat, nmat, sway }
   makeYoungPalm(opts): 2.5 m tall young palm, foot at the origin; one piece, palm (trunk + 5 fronds, fronds sway); no floor; no one-shots; opts { mat, sway }
   makeBananaPlant(opts): 2.5 m tall banana plant, clump foot at the origin; one piece, plant (stalk clump + 6 leaves, leaves sway); no floor; no one-shots; opts { mat, sway }
   makeFernClump(opts): 1.2 m tall fern clump, root at the origin; one piece, fern (9 fronds, gentle sway); no floor; no one-shots; opts { mat, sway }
   makeHibiscusBush(opts): 1.5 m round leafy bush, foot centre at the origin; one piece, hibiscus (leaves + 5 pink flowers + bud, gentle sway); no floor; no one-shots; opts { mat, sway }
   makeHibiscusFlower(opts): 0.6 m tall pink hibiscus flower facing the front (+z, tilted 40 deg up), footprint centred at the origin; one piece, flower (5 petals + stamen + 3 leaves, gentle sway); no floor; no one-shots; opts { mat, sway }
   makeBeachGrass(opts): 0.7 m tall beach grass tuft, foot centred at the origin; one piece, grass (13 blades, wind sway); no floor; no one-shots; opts { mat, sway }
   makeCoconutPile(opts): 0.8 m wide, 0.64 m tall pile of 3 coconuts centred on the origin; one still piece (pile); no floor; no one-shots; opts { mat }
   makeShellCluster(opts): 0.6 m wide, 0.25 m tall cluster of 4 shells centred on the origin; one still piece (cluster); no floor; no one-shots; opts { mat }
   makeDriftwood(opts): 2.4 m wide, 0.84 m tall, 1.3 m deep log centred on its footprint, hollow end at the front left; one still piece (log); no floor; no one-shots; opts { mat }
======================= */
let PALMS_ATLAS = null, PALMS_P = null, PALMS_RIG = null;
function palmsInit() {
  if (PALMS_P) return;
  PALMS_ATLAS = tex('palms_atlas', 1); PALMS_ATLAS.wrapS = PALMS_ATLAS.wrapT = THREE.ClampToEdgeWrapping;
  PALMS_RIG = JSON.parse(window.__TEX.palms_rig); PALMS_P = palmsReadMesh();
}
function palmsRig(model) { palmsInit(); return PALMS_RIG.models[model]; }
function palmsReadMesh() {
  const T = window.__TEX, s = atob(T.palms_mesh.slice(T.palms_mesh.indexOf(',') + 1)), a = new Uint8Array(s.length);
  for (let i = 0; i < s.length; i++) a[i] = s.charCodeAt(i);
  const dv = new DataView(a.buffer), n = dv.getUint32(4, true), Q = PALMS_RIG.posq, out = {}; let o = 8;
  for (let k = 0; k < n; k++) {
    const ln = dv.getUint16(o, true); o += 2; let name = ''; for (let i = 0; i < ln; i++) name += String.fromCharCode(a[o + i]); o += ln;
    const nv = dv.getUint32(o, true), nt = dv.getUint32(o + 4, true), fl = a[o + 8], fx = fl & 1, sw = fl & 2; o += 9;
    const pos = new Float32Array(nv * 3), uv = new Float32Array(nv * 2), idx = new Uint16Array(nt * 3);
    for (let i = 0; i < nv * 3; i++, o += 2) pos[i] = dv.getInt16(o, true) / Q;
    for (let i = 0; i < nv * 2; i++, o += 2) uv[i] = dv.getUint16(o, true) / 65535;
    for (let i = 0; i < nt * 3; i++, o += 2) idx[i] = dv.getUint16(o, true);
    const col = new Uint8Array(nv * 3).fill(255);
    if (fx) { for (let i = 0; i < nv; i++) col[i * 3] = col[i * 3 + 1] = col[i * 3 + 2] = a[o + i]; o += nv; }   // per-vertex brightness (additive light pieces)
    const g = new THREE.BufferGeometry();
    if (sw) { const w = new Float32Array(nv); for (let i = 0; i < nv; i++) w[i] = a[o + i] / 255; o += nv; g.setAttribute('sway', new THREE.BufferAttribute(w, 1)); }   // sway weight (tips 1, roots 0)
    g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
    g.setAttribute('color', new THREE.BufferAttribute(col, 3, true));   // also lets the viewer's "Show triangles" find these meshes
    g.setIndex(new THREE.BufferAttribute(idx, 1)); g.computeVertexNormals(); g.computeBoundingSphere();
    out[name] = { geo: g, tris: nt, pos, fx: !!fx };
  }
  return out;
}
const palmsTris = names => { palmsInit(); return names.reduce((s, n) => s + PALMS_P[n].tris, 0); };
const palmsNames = model => { palmsInit(); return Object.keys(PALMS_P).filter(n => n.startsWith(model + '.')); };
// Pip's baked look (art shading kept, uLit of the scene light, dithered fade) + hit flash + glow from the atlas alpha.
// opt.sway (metres): wind sway for pieces stored with a per-vertex sway weight (plants, cloth, ropes, like the trees);
// drive it with mat.userData.u.uTime.value = <group>T(root, t) in anim(); uSway scales it (0 = still).
function makePalmsMat(opt = {}) {
  palmsInit();
  const m = new THREE.MeshLambertMaterial({ map: PALMS_ATLAS, flatShading: true, side: opt.side ?? THREE.FrontSide });
  m.userData.u = { uFade: { value: 1 }, uLit: { value: opt.lit ?? .3 }, uFlash: { value: 0 }, uGlow: { value: opt.glow ?? 0 }, uTint: { value: new THREE.Color(...(opt.tint || [.5, .3, .05])) },
    uTime: { value: 0 }, uSway: { value: opt.sway ?? 0 }, uSwayF: { value: opt.swayFreq ?? 1 } };
  m.onBeforeCompile = sh => {
    Object.assign(sh.uniforms, m.userData.u);
    if (opt.sway !== undefined) sh.vertexShader = sh.vertexShader
      .replace('#include <common>', `#include <common>
attribute float sway; uniform float uTime, uSway, uSwayF;`)
      .replace('#include <begin_vertex>', `#include <begin_vertex>
{ vec4 wo = modelMatrix * vec4(0., 0., 0., 1.); float ph = wo.x * .37 + wo.z * .53 + position.y * .4, k = sway * uSway, tt = uTime * uSwayF;
  transformed.x += k * (sin(tt * 1.15 + ph) + .33 * sin(tt * 2.3 + ph * 1.7 + 1.));
  transformed.z += k * .64 * sin(tt * .93 + ph * .8 + 2.);
  transformed.y -= k * .15 * (1. + sin(tt * 1.15 + ph)); }`);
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
  m.customProgramCacheKey = () => 'palmsBake' + (opt.side === THREE.DoubleSide ? '2' : '') + (opt.sway !== undefined ? 's' : '');
  return bakeSit(m);
}
// additive light (flames, glints, water sheets): colour = atlas texel x per-vertex brightness x uAmt
function makePalmsFxMat(amt = 1) {
  palmsInit();
  const m = new THREE.MeshBasicMaterial({ map: PALMS_ATLAS, vertexColors: true, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide, fog: false });
  m.userData.u = { uFade: { value: 1 }, uAmt: { value: amt } };
  m.onBeforeCompile = sh => {
    Object.assign(sh.uniforms, m.userData.u);
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', '#include <common>\nuniform float uFade, uAmt;')
      .replace('#include <opaque_fragment>', 'outgoingLight *= uAmt * uFade; diffuseColor.a = 1.;\n#include <opaque_fragment>');
  };
  m.customProgramCacheKey = () => 'palmsFx';
  return m;
}
// a mesh for one baked piece ('<model>.<piece>'); the geometry is shared, so clone it first if you will edit its vertices
function palmsMesh(name, mat) { palmsInit(); const p = PALMS_P[name]; if (!p) throw new Error('palms: no piece ' + name); return new THREE.Mesh(p.geo, mat); }
// a pivot group at a rig point, holding one piece re-centred on that point (so rotating the group turns the piece about the pivot)
function palmsPivot(name, mat, at) {
  const g = new THREE.Group(); g.position.set(at[0], at[1], at[2]); const m = palmsMesh(name, mat); m.position.set(-at[0], -at[1], -at[2]); g.add(m); g.userData.mesh = m; return g;
}
function palmsCommon(root, mats, fx = []) {
  Object.assign(root.userData, {
    setFade: v => { for (const m of mats.concat(fx)) m.userData.u.uFade.value = v; },
    setFlash: v => { for (const m of mats) m.userData.u.uFlash.value = Math.max(0, Math.min(1, v)); } });
}
// one-shots: play(name) calls palmsStart(root, name); anim() calls palmsAct(root, dt, { name: seconds, ... }) which returns
// { name, at } (seconds since the one-shot started) or null when idle. A frozen pose { act, at } overrides it for the proof frames.
function palmsStart(root, name) { root.userData.act = name; root.userData.actT = 0; }
function palmsAct(root, dt, len) {
  const u = root.userData, Q = u.pose;
  if (Q) return Q.act ? { name: Q.act, at: Q.at ?? 0 } : null;
  if (!u.act) return null;
  u.actT = (u.actT || 0) + (dt || 0);
  if (u.actT >= (len[u.act] ?? 1)) { u.act = null; u.actT = 0; return null; }
  return { name: u.act, at: u.actT };
}
// the clock a model should use: the frozen pose time if any, else the scene time
const palmsT = (root, t) => { const Q = root.userData.pose; return Q && Q.t !== undefined ? Q.t : t; };

/* ---------------- Coconut palm ---------------- */
// Coconut palm (K1 tropical plant kit, top row left): a 6 m palm - a seven-sided ringed trunk with a flared foot, nine saw-toothed
// fronds (six as drawn, two drooping and one rising at the back) and a cluster of three coconuts under the crown.
// Pieces: palm (trunk + fronds; every frond vertex carries a sway weight, 0 at the crown .. 1 at the tip; the trunk never moves) and
// nuts (the three coconuts, on a pivot at the crown, palmsRig('coconutpalm').crown, so the game can hide or drop them).
// Moves: the fronds sway in the wind (the material's opt.sway, phase taken from the palm's world position so a grove never sways in
// step); the coconut cluster rocks very slightly with them. No one-shots. Frozen frames: userData.pose = { t, still }.
// opts: { mat, nmat } share materials between many palms (call anim for one of them per frame), { sway } scales the sway.
// userData.trunkR (trunk radius at chest height, for collision), userData.foot = { r } (flared foot), userData.canopy = { y, r }.
function makeCoconutPalm(opts = {}) {
  palmsInit();
  const R = palmsRig('coconutpalm'), sw = PALMS_COCONUTPALM_SWAY * (opts.sway ?? 1);
  const mat = opts.mat || makePalmsMat({ lit: .3, sway: sw, swayFreq: .8, side: THREE.DoubleSide }), nmat = opts.nmat || makePalmsMat({ lit: .3 });
  const root = new THREE.Group(), palm = palmsMesh('coconutpalm.palm', mat), nuts = palmsPivot('coconutpalm.nuts', nmat, R.crown);
  root.add(palm, nuts);
  const names = palmsNames('coconutpalm');
  root.userData = {
    parts: { palm, nuts }, mat, nmat, sway: sw, tris: palmsTris(names), pieces: names.length,
    trunkR: R.trunkR, foot: { r: R.footR }, canopy: R.canopy, crown: R.crown,
    anim: palmsCoconutPalmAnim, play() {}
  };
  palmsCommon(root, [mat, nmat]);
  palmsCoconutPalmAnim(root, 0, false, 0);
  return root;
}
const PALMS_COCONUTPALM_SWAY = .17;          // metres of sway at a frond tip
function palmsCoconutPalmAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, still = !!(Q && Q.still), tt = palmsT(root, t), k = still ? 0 : 1;
  u.mat.userData.u.uTime.value = tt; u.mat.userData.u.uSway.value = u.sway * k;
  const ph = root.position.x * .37 + root.position.z * .53;
  u.parts.nuts.rotation.set(.025 * k * Math.sin(tt * .74 + ph + 2.), 0, -.03 * k * Math.sin(tt * .92 + ph));
}

/* ---------------- Leaning palm ---------------- */
// Leaning palm (K1 tropical plant kit, top row middle): a 6 m palm whose seven-sided ringed trunk rises from a flared foot and bends
// about 4.8 m out toward +x, nine saw-toothed fronds (seven as drawn, two more at the back) and three coconuts under the crown.
// Pieces: palm (trunk + fronds; every frond vertex carries a sway weight, 0 at the crown .. 1 at the tip; the trunk never moves) and
// nuts (the three coconuts, on a pivot at the crown, palmsRig('leaningpalm').crown, so the game can hide or drop them).
// The trunk keeps one flat face on top of its bend: userData.line = { a, b, w, pts } runs along the middle of that face, from just
// above the foot (a) to the last ring before the coconuts (b); w = the flat face's width; pts = the bend itself (8 points, a .. b),
// so Pip can follow the curve rather than the straight chord a -> b (which runs inside the trunk). Model frame, before any rotation.
// Moves: the fronds sway in the wind (the material's opt.sway, phase from the palm's world position so a grove never sways in step);
// the coconut cluster rocks very slightly with them. No one-shots. Frozen frames: userData.pose = { t, still }.
// opts: { mat, nmat } share materials between many palms (call anim for one of them per frame), { sway } scales the sway.
// userData.foot = { r } (flared foot), userData.canopy = { c, y, r }, userData.crown.
function makeLeaningPalm(opts = {}) {
  palmsInit();
  const R = palmsRig('leaningpalm'), sw = PALMS_LEANINGPALM_SWAY * (opts.sway ?? 1);
  const mat = opts.mat || makePalmsMat({ lit: .3, sway: sw, swayFreq: .8, side: THREE.DoubleSide }), nmat = opts.nmat || makePalmsMat({ lit: .3 });
  const root = new THREE.Group(), palm = palmsMesh('leaningpalm.palm', mat), nuts = palmsPivot('leaningpalm.nuts', nmat, R.crown);
  root.add(palm, nuts);
  const names = palmsNames('leaningpalm'), L = R.line;
  root.userData = {
    parts: { palm, nuts }, mat, nmat, sway: sw, tris: palmsTris(names), pieces: names.length,
    foot: { r: R.footR }, canopy: R.canopy, crown: R.crown,
    line: { a: L.a.slice(), b: L.b.slice(), w: L.w, pts: L.pts.map(p => p.slice()) },
    anim: palmsLeaningPalmAnim, play() {}
  };
  palmsCommon(root, [mat, nmat]);
  palmsLeaningPalmAnim(root, 0, false, 0);
  return root;
}
const PALMS_LEANINGPALM_SWAY = .17;          // metres of sway at a frond tip
function palmsLeaningPalmAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, still = !!(Q && Q.still), tt = palmsT(root, t), k = still ? 0 : 1;
  u.mat.userData.u.uTime.value = tt; u.mat.userData.u.uSway.value = u.sway * k;
  const ph = root.position.x * .37 + root.position.z * .53;
  u.parts.nuts.rotation.set(.025 * k * Math.sin(tt * .74 + ph + 2.), 0, -.03 * k * Math.sin(tt * .92 + ph));
}

/* ---------------- Young palm ---------------- */
// Young palm (K1 tropical plant kit, top row right): a 2.5 m palm - a short six-sided stepped trunk on a wide flared foot, capped by
// a bark knob, and five broad saw-toothed fronds (two drooping at the sides and two rising at the back as drawn, one more rising
// behind the crown). Planted by the dozen: one piece, 166 triangles, one 128 tile.
// Piece: palm (trunk + fronds; every frond vertex carries a sway weight, 0 at the crown .. 1 at the tip; the trunk never moves).
// Moves: the fronds sway in the wind (the material's opt.sway, phase taken from the palm's world position so a grove never sways in
// step). No one-shots. Frozen frames: userData.pose = { t, still }.
// opts: { mat } shares one material between many palms (call anim for one of them per frame), { sway } scales the sway.
// userData.trunkR (trunk radius at chest height, for collision), userData.foot = { r } (flared foot), userData.canopy = { y, r }.
function makeYoungPalm(opts = {}) {
  palmsInit();
  const R = palmsRig('youngpalm'), sw = PALMS_YOUNGPALM_SWAY * (opts.sway ?? 1);
  const mat = opts.mat || makePalmsMat({ lit: .3, sway: sw, swayFreq: 1.0, side: THREE.DoubleSide });
  const root = new THREE.Group(), palm = palmsMesh('youngpalm.palm', mat);
  root.add(palm);
  const names = palmsNames('youngpalm');
  root.userData = {
    parts: { palm }, mat, sway: sw, tris: palmsTris(names), pieces: names.length,
    trunkR: R.trunkR, foot: { r: R.footR }, canopy: R.canopy, crown: R.crown,
    anim: palmsYoungPalmAnim, play() {}
  };
  palmsCommon(root, [mat]);
  palmsYoungPalmAnim(root, 0, false, 0);
  return root;
}
const PALMS_YOUNGPALM_SWAY = .09;            // metres of sway at a frond tip
function palmsYoungPalmAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, still = !!(Q && Q.still), tt = palmsT(root, t);
  u.mat.userData.u.uTime.value = tt; u.mat.userData.u.uSway.value = still ? 0 : u.sway;
}

/* ---------------- Banana plant ---------------- */
// Banana plant (K1 tropical plant kit, middle row first): a 2.5 m banana plant - a six-sided clump of brown / orange stalk sheaths
// at the foot and six broad banana leaves on yellow stalks (two rising tall at the back, two arching out at the sides, two drooping
// in front), each folded along its yellow midrib with torn panels hanging either side. Planted by the dozen: one piece,
// 258 triangles, one 256 tile.
// Piece: plant (clump + leaves; every leaf vertex carries a sway weight, 0 at the clump .. 1 at the leaf tip; the clump never moves).
// Moves: the leaves sway in the wind (the material's opt.sway, phase taken from the plant's world position so a grove never sways
// in step). No one-shots. Frozen frames: userData.pose = { t, still }.
// opts: { mat } shares one material between many plants (call anim for one of them per frame), { sway } scales the sway.
// userData.clumpR (clump radius, for collision), userData.foot = { r } (clump foot), userData.canopy = { y, r }.
function makeBananaPlant(opts = {}) {
  palmsInit();
  const R = palmsRig('banana'), sw = PALMS_BANANA_SWAY * (opts.sway ?? 1);
  const mat = opts.mat || makePalmsMat({ lit: .3, sway: sw, swayFreq: .9, side: THREE.DoubleSide });
  const root = new THREE.Group(), plant = palmsMesh('banana.plant', mat);
  root.add(plant);
  const names = palmsNames('banana');
  root.userData = {
    parts: { plant }, mat, sway: sw, tris: palmsTris(names), pieces: names.length,
    clumpR: R.clumpR, foot: { r: R.footR }, canopy: R.canopy, crown: R.crown,
    anim: palmsBananaAnim, play() {}
  };
  palmsCommon(root, [mat]);
  palmsBananaAnim(root, 0, false, 0);
  return root;
}
const PALMS_BANANA_SWAY = .1;               // metres of sway at a leaf tip
function palmsBananaAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, still = !!(Q && Q.still), tt = palmsT(root, t);
  u.mat.userData.u.uTime.value = tt; u.mat.userData.u.uSway.value = still ? 0 : u.sway;
}

/* ---------------- Fern clump ---------------- */
// Fern clump (K1 tropical plant kit, middle row, second): a 1.2 m low clump of nine arching saw-toothed fronds - one tall frond
// rising at the back, two more rising back-left and back-right, two spreading to each side and three low ones drooping in front.
// Planted by the dozen: one piece, 120 triangles, one 128 tile.
// Piece: fern (every frond vertex carries a sway weight, 0 at the root .. 1 at the tip).
// Moves: gentle wind sway (the material's opt.sway, phase taken from the clump's world position so a bed never sways in step).
// No one-shots. Frozen frames: userData.pose = { t, still }.
// opts: { mat } shares one material between many clumps (call anim for one of them per frame), { sway } scales the sway.
// userData.r = clump radius (for collision / spacing), userData.h = height.
function makeFernClump(opts = {}) {
  palmsInit();
  const R = palmsRig('fern'), sw = palmsFernSway * (opts.sway ?? 1);
  const mat = opts.mat || makePalmsMat({ lit: .3, sway: sw, swayFreq: 1.2, side: THREE.DoubleSide });
  const root = new THREE.Group(), fern = palmsMesh('fern.fern', mat);
  root.add(fern);
  const names = palmsNames('fern');
  root.userData = {
    parts: { fern }, mat, sway: sw, tris: palmsTris(names), pieces: names.length,
    r: R.r, h: R.h, rootPt: R.root,
    anim: palmsFernAnim, play() {}
  };
  palmsCommon(root, [mat]);
  palmsFernAnim(root, 0, false, 0);
  return root;
}
const palmsFernSway = .05;                   // metres of sway at a frond tip
function palmsFernAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, still = !!(Q && Q.still), tt = palmsT(root, t);
  u.mat.userData.u.uTime.value = tt; u.mat.userData.u.uSway.value = still ? 0 : u.sway;
}

/* ---------------- Hibiscus bush ---------------- */
// Hibiscus bush (K1 tropical plant kit, middle row, third): a 1.5 m round, leafy dome of broad pointed green leaves with three open
// pink hibiscus flowers (five broad petals, a long yellow stamen with an orange-yellow anther tuft) and one pink bud on the front,
// and two more open flowers on the back. Planted by the dozen: one piece, 296 triangles, one 256 tile.
// Piece: hibiscus (leafy body + flowers; every vertex carries a sway weight, 0 at the ground .. 1 at the top, so the flowers ride with
// the leaves under them).
// Moves: gentle wind sway (the material's opt.sway, phase taken from the bush's world position so a hedge never sways in step).
// No one-shots. Frozen frames: userData.pose = { t, still }.
// opts: { mat } shares one material between many bushes (call anim for one of them per frame), { sway } scales the sway.
// userData.r = bush radius (for collision / spacing), userData.h = height, userData.foot = { r } (footprint circle).
function makeHibiscusBush(opts = {}) {
  palmsInit();
  const R = palmsRig('hibiscusbush'), sw = palmsHibiscusbushSway * (opts.sway ?? 1);
  const mat = opts.mat || makePalmsMat({ lit: .3, sway: sw, swayFreq: 1.0, side: THREE.DoubleSide });
  const root = new THREE.Group(), hibiscus = palmsMesh('hibiscusbush.hibiscus', mat);
  root.add(hibiscus);
  const names = palmsNames('hibiscusbush');
  root.userData = {
    parts: { hibiscus }, mat, sway: sw, tris: palmsTris(names), pieces: names.length,
    r: R.r, h: R.h, foot: { r: R.footR },
    anim: palmsHibiscusbushAnim, play() {}
  };
  palmsCommon(root, [mat]);
  palmsHibiscusbushAnim(root, 0, false, 0);
  return root;
}
const palmsHibiscusbushSway = .035;          // metres of sway at the top of the bush
function palmsHibiscusbushAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, still = !!(Q && Q.still), tt = palmsT(root, t);
  u.mat.userData.u.uTime.value = tt; u.mat.userData.u.uSway.value = still ? 0 : u.sway;
}

/* ---------------- Hibiscus flower ---------------- */
// Hibiscus flower (K1 tropical plant kit, middle row, fourth): one big 0.6 m pink hibiscus flower - five broad pink petals with a
// dark red heart, a curved yellow stamen with a knobbly head rising toward the viewer, and three green leaves behind (upper right,
// lower right, lower centre). The flower faces the front (+z), tilted 40 deg up, its lowest leaf tip on the ground.
// Planted by the dozen: one piece, 60 triangles, one 128 tile.
// Piece: flower (every vertex carries a sway weight: by height for the petals and stamen, 0 at the base .. ~0.4 at a leaf tip).
// Moves: gentle wind sway (the material's opt.sway, phase taken from the flower's world position so a bed never sways in step).
// No one-shots. Frozen frames: userData.pose = { t, still }.
// opts: { mat } shares one material between many flowers (call anim for one of them per frame), { sway } scales the sway.
// userData.r = footprint radius (for spacing), userData.h = height, userData.centre = the flower's centre (the stamen foot).
function makeHibiscusFlower(opts = {}) {
  palmsInit();
  const R = palmsRig('hibiscusflower'), sw = PALMS_HIBISCUSFLOWER_SWAY * (opts.sway ?? 1);
  const mat = opts.mat || makePalmsMat({ lit: .3, sway: sw, swayFreq: 1.1, side: THREE.DoubleSide });
  const root = new THREE.Group(), flower = palmsMesh('hibiscusflower.flower', mat);
  root.add(flower);
  const names = palmsNames('hibiscusflower');
  root.userData = {
    parts: { flower }, mat, sway: sw, tris: palmsTris(names), pieces: names.length,
    r: R.r, h: R.h, centre: R.centre,
    anim: palmsHibiscusFlowerAnim, play() {}
  };
  palmsCommon(root, [mat]);
  palmsHibiscusFlowerAnim(root, 0, false, 0);
  return root;
}
const PALMS_HIBISCUSFLOWER_SWAY = .025;     // metres of sway at the top of the flower
function palmsHibiscusFlowerAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, still = !!(Q && Q.still), tt = palmsT(root, t);
  u.mat.userData.u.uTime.value = tt; u.mat.userData.u.uSway.value = still ? 0 : u.sway;
}

/* ---------------- Beach grass tuft ---------------- */
// Beach grass tuft (K1 tropical plant kit, bottom row, first): a 0.7 m tuft of thirteen flat-faceted yellow-green blades fanning out
// from a small foot - tall blades rising at the back, the outer ones bending out and drooping to each side, short ones in front.
// Planted by the hundred: one piece, 34 triangles, one 128 tile.
// Piece: grass (every blade vertex carries a sway weight, 0 at the foot .. 1 at the tip).
// Moves: wind sway (the material's opt.sway, phase taken from the tuft's world position so a dune of grass never sways in step).
// No one-shots. Frozen frames: userData.pose = { t, still }.
// opts: { mat } shares one material between many tufts (call anim for one of them per frame), { sway } scales the sway.
// userData.r = tuft radius (for spacing), userData.h = height.
function makeBeachGrass(opts = {}) {
  palmsInit();
  const R = palmsRig('beachgrass'), sw = palmsBeachgrassSway * (opts.sway ?? 1);
  const mat = opts.mat || makePalmsMat({ lit: .3, sway: sw, swayFreq: 1.5, side: THREE.DoubleSide });
  const root = new THREE.Group(), grass = palmsMesh('beachgrass.grass', mat);
  root.add(grass);
  const names = palmsNames('beachgrass');
  root.userData = {
    parts: { grass }, mat, sway: sw, tris: palmsTris(names), pieces: names.length,
    r: R.r, h: R.h,
    anim: palmsBeachgrassAnim, play() {}
  };
  palmsCommon(root, [mat]);
  palmsBeachgrassAnim(root, 0, false, 0);
  return root;
}
const palmsBeachgrassSway = .05;             // metres of sway at a blade tip
function palmsBeachgrassAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, still = !!(Q && Q.still), tt = palmsT(root, t);
  u.mat.userData.u.uTime.value = tt; u.mat.userData.u.uSway.value = still ? 0 : u.sway;
}

/* ---------------- Coconut pile ---------------- */
// Coconut pile (K1 tropical plant kit, bottom row second): three faceted coconuts about 0.4 m across, each with its three dark eyes
// on the top, two side by side on the ground and one resting on them behind; the pile is 0.8 m wide, centred on the origin.
// One still piece: pile. Nothing moves; userData.pose is accepted (frozen frames) but changes nothing.
// userData.size = [w, h, d] (metres), userData.nuts = [{ c: [x, y, z], r }] (back, front left, front right) for simple collision.
// opts: { mat } shares one material between many piles.
function makeCoconutPile(opts = {}) {
  palmsInit();
  const R = palmsRig('coconutpile'), mat = opts.mat || makePalmsMat({ lit: .3 });
  const root = new THREE.Group(), pile = palmsMesh('coconutpile.pile', mat);
  root.add(pile);
  const names = palmsNames('coconutpile');
  root.userData = {
    parts: { pile }, mat, tris: palmsTris(names), pieces: names.length, size: R.size, nuts: R.nuts,
    anim: palmsCoconutPileAnim, play() {}
  };
  palmsCommon(root, [mat]);
  return root;
}
function palmsCoconutPileAnim(root, t, moving, dt) { root.userData.mat.userData.u.uTime.value = palmsT(root, t); }

/* ---------------- Seashell cluster ---------------- */
// Seashell cluster (K1 tropical plant kit, bottom row third): a big pink-and-cream scallop standing up at the back, an orange-striped
// spiral conch lying on its side at the front left, a small pink scallop at the right and a small cream scallop at the front; the
// cluster is about 0.6 m wide, centred on the origin. One still piece: cluster. The two small scallops are open cups, so the
// material is double-sided. Nothing moves; userData.pose is accepted (frozen frames) but changes nothing.
// userData.size = [w, h, d] (metres), userData.shells = [{ c: [x, y, z], r }] (big, conch, pink, cream) for simple collision.
// opts: { mat } shares one material between many clusters.
function makeShellCluster(opts = {}) {
  palmsInit();
  const R = palmsRig('shells'), mat = opts.mat || makePalmsMat({ lit: .3, side: THREE.DoubleSide });
  const root = new THREE.Group(), cluster = palmsMesh('shells.cluster', mat);
  root.add(cluster);
  const names = palmsNames('shells');
  root.userData = {
    parts: { cluster }, mat, tris: palmsTris(names), pieces: names.length, size: R.size, shells: R.shells,
    anim: palmsShellClusterAnim, play() {}
  };
  palmsCommon(root, [mat]);
  return root;
}
function palmsShellClusterAnim(root, t, moving, dt) { root.userData.mat.userData.u.uTime.value = palmsT(root, t); }

/* ---------------- Driftwood log ---------------- */
// Driftwood log (K1 tropical plant kit, bottom row fourth): a pale, weathered log about 2.4 m across (2.5 m along its slant), lying on
// the ground with its hollow end at the front left, running back to the right; a long branch runs back to the right with its tip propped
// up, a thinner branch rises up to the right and a short broken stub sits on top. Moss patches on the lower front, as drawn.
// One still piece: log. Nothing moves; userData.pose is accepted (frozen frames) but changes nothing.
// userData.size = [w, h, d] (metres); userData.limbs = { main, upper, rise, stub: { pts: [[x, y, z]...], r: [...] } } (centre lines and
// radii, for simple collision). opts: { mat } shares one material between many logs.
function makeDriftwood(opts = {}) {
  palmsInit();
  const R = palmsRig('driftwood'), mat = opts.mat || makePalmsMat({ lit: .3 });
  const root = new THREE.Group(), log = palmsMesh('driftwood.log', mat);
  root.add(log);
  const names = palmsNames('driftwood');
  root.userData = {
    parts: { log }, mat, tris: palmsTris(names), pieces: names.length, size: R.size, limbs: R.limbs,
    anim: palmsDriftwoodAnim, play() {}
  };
  palmsCommon(root, [mat]);
  return root;
}
function palmsDriftwoodAnim(root, t, moving, dt) { root.userData.mat.userData.u.uTime.value = palmsT(root, t); }

const PALMS_LIST = [
  { key: "coconutpalm", label: "Coconut palm", make: makeCoconutPalm, get tris() { return palmsTris(palmsNames("coconutpalm")); }, acts: [], budget: 350,
    note: "A 6 m coconut palm: ringed trunk, nine saw-toothed fronds that sway in the wind, and three coconuts under the crown." },
  { key: "leaningpalm", label: "Leaning palm", make: makeLeaningPalm, get tris() { return palmsTris(palmsNames("leaningpalm")); }, acts: [], budget: 400,
    note: "A 6 m palm whose ringed trunk bends about 5 m out; Pip can walk up the flat top of the trunk. Nine saw-toothed fronds sway in the wind; three coconuts hang under the crown." },
  { key: "youngpalm", label: "Young palm", make: makeYoungPalm, get tris() { return palmsTris(palmsNames("youngpalm")); }, acts: [], budget: 200,
    note: "A 2.5 m young palm: a short stepped trunk on a wide foot and five broad saw-toothed fronds that sway in the wind." },
  { key: "banana", label: "Banana plant", make: makeBananaPlant, get tris() { return palmsTris(palmsNames("banana")); }, acts: [], budget: 300,
    note: "A 2.5 m banana plant: a clump of stalks with six broad leaves (yellow midribs, torn panels) that sway in the wind." },
  { key: "fern", label: "Fern clump", make: makeFernClump, get tris() { return palmsTris(palmsNames("fern")); }, acts: [], budget: 120,
    note: "A 1.2 m clump of nine arching saw-toothed fern fronds that sway gently in the wind." },
  { key: "hibiscusbush", label: "Hibiscus bush", make: makeHibiscusBush, get tris() { return palmsTris(palmsNames("hibiscusbush")); }, acts: [], budget: 300,
    note: "A 1.5 m round leafy hibiscus bush with big pink flowers and a bud, swaying gently in the wind." },
  { key: "hibiscusflower", label: "Hibiscus flower", make: makeHibiscusFlower, get tris() { return palmsTris(palmsNames("hibiscusflower")); }, acts: [], budget: 60,
    note: "A 0.6 m pink hibiscus flower: five big petals, a yellow stamen and three leaves, swaying gently in the wind." },
  { key: "beachgrass", label: "Beach grass tuft", make: makeBeachGrass, get tris() { return palmsTris(palmsNames("beachgrass")); }, acts: [], budget: 40,
    note: "A 0.7 m tuft of thirteen faceted yellow-green grass blades that sway in the wind." },
  { key: "coconutpile", label: "Coconut pile", make: makeCoconutPile, get tris() { return palmsTris(palmsNames("coconutpile")); }, acts: [], budget: 80,
    note: "A little pile of three faceted coconuts, each with its three dark eyes: two on the ground and one resting on top behind them." },
  { key: "shells", label: "Seashell cluster", make: makeShellCluster, get tris() { return palmsTris(palmsNames("shells")); }, acts: [], budget: 80,
    note: "A little cluster of seashells: a big pink-striped scallop standing at the back, an orange spiral conch, a small pink scallop and a small cream one." },
  { key: "driftwood", label: "Driftwood log", make: makeDriftwood, get tris() { return palmsTris(palmsNames("driftwood")); }, acts: [], budget: 120,
    note: "A pale, weathered driftwood log lying on the sand: hollow at its front end, with two long branches, a short stub and patches of moss." }
];
/* <</EPIC palms>> */
/* <<EPIC survey>> */
/* ======================= SURVEY: The cartographer's kit and the four new key items
   Every model here was fitted to Christopher's reference art (the K0 cartographer's kit and the I1 key items sheet), sculpted dense (11,217,269 triangles for the group),
   painted from the art and baked onto these faceted game shapes and ONE shared atlas (nearest filtering).
   The atlas alpha is a glow mask (255 = none, 55 = full), raised by each material's uGlow.
   Built one model at a time (models/survey/<model>/), then packed together by tools/epic/pack.py.
   Needs: THREE, window.__TEX (keys survey_atlas, survey_mesh, survey_rig), tex(key). Everything faces +z, base at y = 0, 1 unit = 1 m.
   Pieces are named '<model>.<piece>'. Each make<Thing>() returns a THREE.Group with
   userData = { tris, pieces, parts, anim(root, t, moving, dt), play(name), setFlash(v), setFade(v), floor? }.
   userData.pose (set by the proof scripts) freezes a frame: { t, still, act, at, ... }.
   makeSurveyPin(): 1.6 m brass pin in a stone cairn with grass, red pennant along +x; parts base (still, grass sways) and pennant (pivot on the pin axis, flutters); no floor; one-shot plant (brass glint)
   makeSurveyTripod(): 1.7 m tall wooden tripod (three legs, two braces, brass cap, clamps, collars and feet) with a 1.1 m spyglass; parts stand (still), yoke (brass post + pivot knob, turns with the yaw) and glass (spyglass + lens, yaw and pitch about the knob's axis); userData.setAim(yaw, pitch) in radians from the drawn pose (pitch + = objective up, limits -0.6..0.6); no floor; no one-shots
   makeMapCorner(): 0.6 m torn map corner, map face toward +z, origin at its centre (a pickup: the scene adds spin and bob); pieces map (paper + wax seal) and ribbon (two tails, double sided); the seal glows faintly and pulses slowly; no floor; no one-shots
   makeRolledMap(): 0.7 m parchment roll lying on the ground along x (spiral end at -x), teal ribbon band, knot and two tails on its +z side; one still piece (map); no floor; no one-shots
   makeInkBottle(): 0.5 m tall with the quill (bottle about 0.23 m), axis at x = z = 0, base at y = 0, quill leaning toward +x; still pieces bottle and quill (double-sided); no floor; no one-shots
   makeInkBlot(): about 1 m ink puddle lying flat on the ground (top 1.2 cm up, rounded rim band out to the ground), three small droplets to its right; origin mid-footprint, base y = 0, drawn front toward +z; one still piece ink; no floor; no one-shots
   makeMapBoard(): 2.0 m wide, 1.86 m tall map board facing +z (two posts on stone feet, plank board, pinned parchment map); one still piece (board); no floor; no one-shots
   makeSpyglass(): 0.80 m brass spyglass (1.07 m extended); origin = the grip in the middle of the teal wrap (hold it in Pip's paw like the Clover Blade), tube along y with the lens at +y and the eyepiece at -y, X stitches toward +z; pieces body (still), draw1 and draw2 (slide along -y); no floor; one-shots extend, retract
   makeConchHorn(): 1.12 m pink conch horn; origin = the lip end of the brass mouthpiece (put it at Pip's mouth), horn along +z (bell and spire away from Pip), rope loop hanging below (-y); pieces horn (still) and rope (swings on a pivot between its two brass rings); no floor; one-shot blow (0.7 s swell and shake)
   makeWindLens(): 0.35 m across the gold rim (0.60 m wing tip to wing tip, 0.45 m tall with the loop); origin = the centre of the lens (pickup / key item), glass facing +z, ring loop at +y; pieces body (rim, loop, wings - still) and curls (the glass, turns slowly about z; its curls glow); no floor; no one-shots
   makeInkwellQuill(): 0.40 m long (nib point to feather tip); origin = the grip in the middle of the teal collar band (hold it in Pip's paw like the Clover Blade), quill along +y (feather up, nib point at y = -0.106), drawn face and gem toward +z; pieces body (feather, collar, nib - still) and drop (pivot at its top, swells with the pulse); nib point and drop glow, pulsing slowly; no floor; no one-shots
======================= */
let SURVEY_ATLAS = null, SURVEY_P = null, SURVEY_RIG = null;
function surveyInit() {
  if (SURVEY_P) return;
  SURVEY_ATLAS = tex('survey_atlas', 1); SURVEY_ATLAS.wrapS = SURVEY_ATLAS.wrapT = THREE.ClampToEdgeWrapping;
  SURVEY_RIG = JSON.parse(window.__TEX.survey_rig); SURVEY_P = surveyReadMesh();
}
function surveyRig(model) { surveyInit(); return SURVEY_RIG.models[model]; }
function surveyReadMesh() {
  const T = window.__TEX, s = atob(T.survey_mesh.slice(T.survey_mesh.indexOf(',') + 1)), a = new Uint8Array(s.length);
  for (let i = 0; i < s.length; i++) a[i] = s.charCodeAt(i);
  const dv = new DataView(a.buffer), n = dv.getUint32(4, true), Q = SURVEY_RIG.posq, out = {}; let o = 8;
  for (let k = 0; k < n; k++) {
    const ln = dv.getUint16(o, true); o += 2; let name = ''; for (let i = 0; i < ln; i++) name += String.fromCharCode(a[o + i]); o += ln;
    const nv = dv.getUint32(o, true), nt = dv.getUint32(o + 4, true), fl = a[o + 8], fx = fl & 1, sw = fl & 2; o += 9;
    const pos = new Float32Array(nv * 3), uv = new Float32Array(nv * 2), idx = new Uint16Array(nt * 3);
    for (let i = 0; i < nv * 3; i++, o += 2) pos[i] = dv.getInt16(o, true) / Q;
    for (let i = 0; i < nv * 2; i++, o += 2) uv[i] = dv.getUint16(o, true) / 65535;
    for (let i = 0; i < nt * 3; i++, o += 2) idx[i] = dv.getUint16(o, true);
    const col = new Uint8Array(nv * 3).fill(255);
    if (fx) { for (let i = 0; i < nv; i++) col[i * 3] = col[i * 3 + 1] = col[i * 3 + 2] = a[o + i]; o += nv; }   // per-vertex brightness (additive light pieces)
    const g = new THREE.BufferGeometry();
    if (sw) { const w = new Float32Array(nv); for (let i = 0; i < nv; i++) w[i] = a[o + i] / 255; o += nv; g.setAttribute('sway', new THREE.BufferAttribute(w, 1)); }   // sway weight (tips 1, roots 0)
    g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
    g.setAttribute('color', new THREE.BufferAttribute(col, 3, true));   // also lets the viewer's "Show triangles" find these meshes
    g.setIndex(new THREE.BufferAttribute(idx, 1)); g.computeVertexNormals(); g.computeBoundingSphere();
    out[name] = { geo: g, tris: nt, pos, fx: !!fx };
  }
  return out;
}
const surveyTris = names => { surveyInit(); return names.reduce((s, n) => s + SURVEY_P[n].tris, 0); };
const surveyNames = model => { surveyInit(); return Object.keys(SURVEY_P).filter(n => n.startsWith(model + '.')); };
// Pip's baked look (art shading kept, uLit of the scene light, dithered fade) + hit flash + glow from the atlas alpha.
// opt.sway (metres): wind sway for pieces stored with a per-vertex sway weight (plants, cloth, ropes, like the trees);
// drive it with mat.userData.u.uTime.value = <group>T(root, t) in anim(); uSway scales it (0 = still).
function makeSurveyMat(opt = {}) {
  surveyInit();
  const m = new THREE.MeshLambertMaterial({ map: SURVEY_ATLAS, flatShading: true, side: opt.side ?? THREE.FrontSide });
  m.userData.u = { uFade: { value: 1 }, uLit: { value: opt.lit ?? .3 }, uFlash: { value: 0 }, uGlow: { value: opt.glow ?? 0 }, uTint: { value: new THREE.Color(...(opt.tint || [.5, .3, .05])) },
    uTime: { value: 0 }, uSway: { value: opt.sway ?? 0 }, uSwayF: { value: opt.swayFreq ?? 1 } };
  m.onBeforeCompile = sh => {
    Object.assign(sh.uniforms, m.userData.u);
    if (opt.sway !== undefined) sh.vertexShader = sh.vertexShader
      .replace('#include <common>', `#include <common>
attribute float sway; uniform float uTime, uSway, uSwayF;`)
      .replace('#include <begin_vertex>', `#include <begin_vertex>
{ vec4 wo = modelMatrix * vec4(0., 0., 0., 1.); float ph = wo.x * .37 + wo.z * .53 + position.y * .4, k = sway * uSway, tt = uTime * uSwayF;
  transformed.x += k * (sin(tt * 1.15 + ph) + .33 * sin(tt * 2.3 + ph * 1.7 + 1.));
  transformed.z += k * .64 * sin(tt * .93 + ph * .8 + 2.);
  transformed.y -= k * .15 * (1. + sin(tt * 1.15 + ph)); }`);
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
  m.customProgramCacheKey = () => 'surveyBake' + (opt.side === THREE.DoubleSide ? '2' : '') + (opt.sway !== undefined ? 's' : '');
  return bakeSit(m);
}
// additive light (flames, glints, water sheets): colour = atlas texel x per-vertex brightness x uAmt
function makeSurveyFxMat(amt = 1) {
  surveyInit();
  const m = new THREE.MeshBasicMaterial({ map: SURVEY_ATLAS, vertexColors: true, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide, fog: false });
  m.userData.u = { uFade: { value: 1 }, uAmt: { value: amt } };
  m.onBeforeCompile = sh => {
    Object.assign(sh.uniforms, m.userData.u);
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', '#include <common>\nuniform float uFade, uAmt;')
      .replace('#include <opaque_fragment>', 'outgoingLight *= uAmt * uFade; diffuseColor.a = 1.;\n#include <opaque_fragment>');
  };
  m.customProgramCacheKey = () => 'surveyFx';
  return m;
}
// a mesh for one baked piece ('<model>.<piece>'); the geometry is shared, so clone it first if you will edit its vertices
function surveyMesh(name, mat) { surveyInit(); const p = SURVEY_P[name]; if (!p) throw new Error('survey: no piece ' + name); return new THREE.Mesh(p.geo, mat); }
// a pivot group at a rig point, holding one piece re-centred on that point (so rotating the group turns the piece about the pivot)
function surveyPivot(name, mat, at) {
  const g = new THREE.Group(); g.position.set(at[0], at[1], at[2]); const m = surveyMesh(name, mat); m.position.set(-at[0], -at[1], -at[2]); g.add(m); g.userData.mesh = m; return g;
}
function surveyCommon(root, mats, fx = []) {
  Object.assign(root.userData, {
    setFade: v => { for (const m of mats.concat(fx)) m.userData.u.uFade.value = v; },
    setFlash: v => { for (const m of mats) m.userData.u.uFlash.value = Math.max(0, Math.min(1, v)); } });
}
// one-shots: play(name) calls surveyStart(root, name); anim() calls surveyAct(root, dt, { name: seconds, ... }) which returns
// { name, at } (seconds since the one-shot started) or null when idle. A frozen pose { act, at } overrides it for the proof frames.
function surveyStart(root, name) { root.userData.act = name; root.userData.actT = 0; }
function surveyAct(root, dt, len) {
  const u = root.userData, Q = u.pose;
  if (Q) return Q.act ? { name: Q.act, at: Q.at ?? 0 } : null;
  if (!u.act) return null;
  u.actT = (u.actT || 0) + (dt || 0);
  if (u.actT >= (len[u.act] ?? 1)) { u.act = null; u.actT = 0; return null; }
  return { name: u.act, at: u.actT };
}
// the clock a model should use: the frozen pose time if any, else the scene time
const surveyT = (root, t) => { const Q = root.userData.pose; return Q && Q.t !== undefined ? Q.t : t; };

/* ---------------- Survey pin ---------------- */
// Survey pin (K0 cartographer's kit, top-left): a brass survey pin (faceted knob, two collars, a flange) standing in a cairn of
// grey-pink stones with two grass tufts, a red swallow-tail pennant flying from the pin along +x. About 1.6 m tall.
// Pieces: base (pin + stones + grass, still; the grass tips sway in the wind) and pennant (on a pivot at the pin's axis,
// surveyRig('surveypin').pivot; it flutters: a slow swing about the pin plus a wind ripple that grows toward the tails).
// play('plant') = a short brass glint (a glow flash on the pin's brass, from the atlas glow mask) and a quick flick of the pennant.
// Frozen frames: userData.pose = { t, still, act, at }. No floor.
const SURVEY_SURVEYPIN_ACTS = { plant: 1.1 };
function makeSurveyPin() {
  surveyInit();
  const R = surveyRig('surveypin');
  const mat = makeSurveyMat({ lit: .3, sway: .025, swayFreq: 1.2, glow: 0, tint: [.55, .4, .1] });
  const fmat = makeSurveyMat({ lit: .3, sway: .07, swayFreq: 2.2 });
  const root = new THREE.Group(), base = surveyMesh('surveypin.base', mat), pennant = surveyPivot('surveypin.pennant', fmat, R.pivot);
  root.add(base, pennant);
  const names = surveyNames('surveypin');
  root.userData = {
    parts: { base, pennant }, mat, fmat, tris: surveyTris(names), pieces: names.length, size: R.height,
    anim: surveySurveyPinAnim, play(name) { if (SURVEY_SURVEYPIN_ACTS[name]) surveyStart(root, name); }
  };
  surveyCommon(root, [mat, fmat]);
  surveySurveyPinAnim(root, 0, false, 0);
  return root;
}
function surveySurveyPinAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, still = !!(Q && Q.still), tt = surveyT(root, t), sw = still ? 0 : 1;
  const A = surveyAct(root, dt, SURVEY_SURVEYPIN_ACTS);
  // pennant: swings about the pin (it streams out along +x and waves toward / away from the front)
  let ry = (Math.sin(tt * 2.1) * .22 + Math.sin(tt * 3.7 + 1.1) * .08) * sw, glow = 0;
  if (A && A.name === 'plant') {
    const a = A.at;
    glow = 1.6 * Math.exp(-Math.pow((a - .12) / .11, 2)) + .5 * Math.exp(-Math.pow((a - .45) / .12, 2));   // a bright glint, then a softer second gleam
    ry += .35 * Math.sin(a * 11) * Math.exp(-a * 3.2);                                                   // the pennant flicks as the pin is planted
  }
  u.parts.pennant.rotation.set(0, ry, 0);
  u.mat.userData.u.uGlow.value = glow;
  u.mat.userData.u.uTime.value = tt; u.mat.userData.u.uSway.value = .025 * sw;
  u.fmat.userData.u.uTime.value = tt; u.fmat.userData.u.uSway.value = .07 * sw;
}

/* ---------------- Surveyor's tripod ---------------- */
// Surveyor's tripod (K0 cartographer's kit, top row middle): three square wooden legs with brass foot ferrules, brass collars and two
// braces to the back leg, a dark wooden hub under an octagonal brass cap with riveted brass leg clamps; on top a brass post with a
// round pivot knob carrying a brass-and-wood spyglass (eyepiece, draw tube, rings, bands, octagonal hood) with a blue faceted lens.
// Pieces: stand (still), yoke (turns about the head's vertical axis) and glass (turns with the yoke and tilts about the knob's axis,
// surveyRig('tripod').boss, through surveyRig('tripod').pivot). userData.setAim(yaw, pitch): radians from the drawn pose (yaw about
// the vertical, + = counter-clockwise seen from above; pitch + = objective up), pitch held within -0.6..0.6.
// Frozen frames: userData.pose = { t, still, aim: [yaw, pitch] }. No floor, no one-shots.
function makeSurveyTripod() {
  surveyInit();
  const R = surveyRig('tripod'), mat = makeSurveyMat({ lit: .3 });
  const root = new THREE.Group(), stand = surveyMesh('tripod.stand', mat);
  const head = new THREE.Group(), yoke = surveyMesh('tripod.yoke', mat), glass = surveyPivot('tripod.glass', mat, R.pivot);
  head.add(yoke, glass); root.add(stand, head);
  const names = surveyNames('tripod');
  const u = root.userData = {
    parts: { stand, head, yoke, glass }, mat, tris: surveyTris(names), pieces: names.length, pivot: R.pivot,
    boss: new THREE.Vector3(R.boss[0], R.boss[1], R.boss[2]).normalize(), yaw: 0, pitch: 0,
    setAim(yaw, pitch) { u.yaw = yaw; u.pitch = Math.max(-.6, Math.min(.6, pitch)); surveyTripodApply(root, u.yaw, u.pitch); },
    anim: surveyTripodAnim, play() {}
  };
  surveyCommon(root, [mat]);
  surveyTripodAnim(root, 0, false, 0);
  return root;
}
function surveyTripodApply(root, yaw, pitch) {
  const p = root.userData.parts;
  p.head.rotation.set(0, yaw, 0);                                   // the head's axis is the model's vertical through x = z = 0
  p.glass.quaternion.setFromAxisAngle(root.userData.boss, pitch);  // about the knob's axis, which turns with the head
}
function surveyTripodAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose;
  if (Q && Q.aim) surveyTripodApply(root, Q.aim[0], Math.max(-.6, Math.min(.6, Q.aim[1])));
  else surveyTripodApply(root, u.yaw, u.pitch);
}

/* ---------------- Torn map corner ---------------- */
// Torn map corner (K0 cartographer's kit, top row right): a torn, slightly curled corner of a parchment map (river, green land, a
// dashed red route) with a raised red wax seal (a compass star stamped on it) and two red ribbon tails. About 0.6 m across, the map
// face toward +z, origin at its centre (a pickup: the scene adds the spin and bob).
// Pieces: map (paper front + plain parchment back + the wax seal; the seal glows faintly from the atlas glow mask) and ribbon (the
// two tails, drawn double sided). anim = the seal's glow breathes slowly. No one-shots, no floor. Frozen frames: userData.pose = { t, still }.
function makeMapCorner() {
  surveyInit();
  const R = surveyRig('mapcorner');
  const mat = makeSurveyMat({ lit: .3, glow: .45, tint: [.5, .06, .02] });
  const rmat = makeSurveyMat({ lit: .3, side: THREE.DoubleSide });
  const root = new THREE.Group(), map = surveyMesh('mapcorner.map', mat), ribbon = surveyMesh('mapcorner.ribbon', rmat);
  root.add(map, ribbon);
  const names = surveyNames('mapcorner');
  root.userData = {
    parts: { map, ribbon }, mat, rmat, tris: surveyTris(names), pieces: names.length, size: R.size[0], seal: R.seal,
    anim: surveyMapCornerAnim, play() {}
  };
  surveyCommon(root, [mat, rmat]);
  surveyMapCornerAnim(root, 0, false, 0);
  return root;
}
function surveyMapCornerAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, still = !!(Q && Q.still), tt = surveyT(root, t);
  // the wax seal glows faintly and breathes slowly (a frozen still frame holds the middle glow)
  u.mat.userData.u.uGlow.value = still ? .45 : .45 + .25 * Math.sin(tt * 2.2);
}

/* ---------------- Rolled map ---------------- */
// Rolled map (K0 cartographer's kit, bottom row first): a 0.7 m parchment roll lying on the ground along x, its spiral end at -x,
// map patches and red border lines painted from the drawing, tied with a teal ribbon (a band, a faceted knot on its +z side and two
// swallow-tail tails that hang down the front and lie on the ground). One still piece: 'rolledmap.map'. No floor, no one-shots.
function makeRolledMap() {
  surveyInit();
  const R = surveyRig('rolledmap');
  const mat = makeSurveyMat({ lit: .3 });
  const root = new THREE.Group(), map = surveyMesh('rolledmap.map', mat);
  root.add(map);
  const names = surveyNames('rolledmap');
  root.userData = { parts: { map }, mat, tris: surveyTris(names), pieces: names.length, size: R.length, anim() {}, play() {} };
  surveyCommon(root, [mat]);
  return root;
}

/* ---------------- Ink bottle and quill ---------------- */
// Ink bottle and quill (K0 cartographer's kit, bottom row second): a faceted dark-violet glass ink bottle (8-sided) with a brass
// neck ring and a dark opening, a cream-and-brown feather quill standing in it, leaning toward +x. About 0.5 m tall with the quill,
// base at y = 0, bottle axis at x = z = 0. Pieces (both still): 'inkbottle.bottle' and 'inkbottle.quill' (one sheet, drawn on both
// sides by its own material). No floor, no one-shots.
function makeInkBottle() {
  surveyInit();
  const R = surveyRig('inkbottle');
  const mat = makeSurveyMat({ lit: .3 });
  const qmat = makeSurveyMat({ lit: .3, side: THREE.DoubleSide });
  const root = new THREE.Group(), bottle = surveyMesh('inkbottle.bottle', mat), quill = surveyMesh('inkbottle.quill', qmat);
  root.add(bottle, quill);
  const names = surveyNames('inkbottle');
  root.userData = { parts: { bottle, quill }, mat, qmat, tris: surveyTris(names), pieces: names.length, size: R.height, anim() {}, play() {} };
  surveyCommon(root, [mat, qmat]);
  return root;
}

/* ---------------- Ink blot ---------------- */
// Ink blot (K0 cartographer's kit, bottom row third): a flat, glossy dark-violet ink puddle (five rounded lobes, its drawn violet and
// white highlights painted from the art) with a rounded dark rim, and three small droplets lying to its right. About 1 m across,
// lying on the ground (the top is 1.2 cm up), the drawing's front toward +z, origin in the middle of its footprint, base at y = 0.
// One still piece: ink (top + rim band + droplets). No glow, no floor, no one-shots. Frozen frames: userData.pose = { t, still }.
function makeInkBlot() {
  surveyInit();
  const R = surveyRig('inkblot');
  const mat = makeSurveyMat({ lit: .3 });
  const root = new THREE.Group(), ink = surveyMesh('inkblot.ink', mat);
  root.add(ink);
  const names = surveyNames('inkblot');
  root.userData = {
    parts: { ink }, mat, tris: surveyTris(names), pieces: names.length, size: R.size, drops: R.drops,
    anim() {}, play() {}
  };
  surveyCommon(root, [mat]);
  return root;
}

/* ---------------- Map board ---------------- */
// Map board on two posts (K0 cartographer's kit, bottom-right): a board of five thick planks between two square posts with brass
// pyramid caps (the two top planks run on past the left post, a short cleat sits in front of the right post), two teal rope turns
// lashed round each post at the board's foot, a faceted stone foot under each post, and a parchment map pinned to the board's front
// with four brass studs (one more stud on the left post, one on the right cleat). About 2 m wide, 1.86 m tall, facing +z.
// One still piece: board. Nothing moves; userData.pose is accepted (frozen frames) but changes nothing. No floor.
// surveyRig('mapboard'): posts (x of the two post centres), postHalf, boardY / boardZ (the plank board's extent), mapZ (the map's face).
function makeMapBoard() {
  surveyInit();
  const R = surveyRig('mapboard'), mat = makeSurveyMat({ lit: .3 });
  const root = new THREE.Group(), body = surveyMesh('mapboard.board', mat);
  root.add(body);
  const names = surveyNames('mapboard');
  root.userData = {
    parts: { body }, mat, tris: surveyTris(names), pieces: names.length, size: R.width,
    anim: surveyMapBoardAnim, play() {}
  };
  surveyCommon(root, [mat]);
  return root;
}
function surveyMapBoardAnim(root, t, moving, dt) { root.userData.mat.userData.u.uTime.value = surveyT(root, t); }

/* ---------------- Surveyor's spyglass ---------------- */
// Surveyor's spyglass (I1 key items, row 1: three-quarter, side and end views): a 0.80 m brass spyglass held by Pip - a twelve-sided
// brass objective rim with a blue faceted lens, a tapered brass barrel, two brass bands round a teal wrap with two X stitches (on its
// +z side), a tapered brass draw tube and an eyepiece cap whose end carries a gold eight-point star on teal.
// Frame (like the Clover Blade): origin = the grip (centre of the tube in the middle of the teal wrap, where the paw closes), tube along
// y, objective (lens) toward +y (y = +0.410), eyepiece toward -y (y = -0.391 closed), the X stitches face +z. Hold it like the blade:
//   const glass = makeSpyglass(); pip.userData.J.handL.add(glass);   (rotate the group to aim the objective; the hand closes at 0,0,0)
// Pieces: body (still), draw1 (inner draw tube, hidden inside the body when closed) and draw2 (tapered draw tube + eyepiece + star).
// play('extend') pulls the eyepiece out (draw2 first, then draw1) to 1.07 m long; play('retract') pushes it back. No floor.
// Frozen frames: userData.pose = { t, still, act: 'extend' | 'retract', at } or { ext: 0..1 } (0 = closed, 1 = fully out).
const surveySpyglassActs = { extend: .7, retract: .55 };
function makeSpyglass() {
  surveyInit();
  const R = surveyRig('spyglass'), mat = makeSurveyMat({ lit: .3 });
  const root = new THREE.Group(), body = surveyMesh('spyglass.body', mat);
  const draw1 = surveyMesh('spyglass.draw1', mat), draw2 = surveyMesh('spyglass.draw2', mat);
  root.add(body, draw1, draw2);
  const names = surveyNames('spyglass');
  const u = root.userData = {
    parts: { body, draw1, draw2 }, mat, tris: surveyTris(names), pieces: names.length, length: R.length, ext: 0, open: 0,
    anim: surveySpyglassAnim,
    play(name) {
      if (name === 'extend' && u.open < 1) { u.from = u.ext; u.open = 1; surveyStart(root, name); }
      else if (name === 'retract' && u.open > 0) { u.from = u.ext; u.open = 0; surveyStart(root, name); }
    }
  };
  surveyCommon(root, [mat]);
  surveySpyglassAnim(root, 0, false, 0);
  return root;
}
const surveySpyglassEase = x => { x = Math.max(0, Math.min(1, x)); return x * x * (3 - 2 * x); };
function surveySpyglassAnim(root, t, moving, dt) {
  const u = root.userData, R = surveyRig('spyglass'), Q = u.pose, A = surveyAct(root, dt, surveySpyglassActs);
  let e = u.open;
  if (Q && Q.ext !== undefined) e = Q.ext;
  else if (A) {
    const s = A.at / surveySpyglassActs[A.name], from = Q ? (A.name === 'extend' ? 0 : 1) : (u.from ?? (A.name === 'extend' ? 0 : 1));
    const to = A.name === 'extend' ? 1 : 0, k = surveySpyglassEase(s);
    e = from + (to - from) * k;
  }
  u.ext = e;
  // the eyepiece tube comes out of the inner tube first (first half), then pulls the inner tube out of the body (second half)
  const a = surveySpyglassEase(e * 2), b = surveySpyglassEase(e * 2 - 1);
  u.parts.draw1.position.y = -R.ext1 * b;
  u.parts.draw2.position.y = -R.ext1 * b - R.ext2 * a;
}

/* ---------------- Conch horn ---------------- */
// Conch horn (I1 key items, row 2: three-quarter, side and end views; the lower-right picture shows Pip blowing it): a 1.12 m pink
// conch shell with red-and-cream stripes, two spiked shoulders, a stepped spire on top and an open, wavy bell; a brass mouthpiece
// (lip ring, tube, collar) at the narrow end and a teal rope loop hanging from two brass rings underneath.
// Frame: origin = the lip end of the brass mouthpiece (where Pip's mouth goes), horn along +z (bell and spire away from Pip when he
// faces +z), y up, the rope loop hangs at -y. Held to the mouth:
//   const horn = makeConchHorn(); pip.userData.J.head.add(horn); horn.position.set(0, mouthY, mouthZ);   (bell pointing ahead)
// Pieces: horn (still) and rope (on a pivot between its two rings; it swings gently, and hard when blown). No floor.
// play('blow'): 0.7 s - the horn swells out from the mouthpiece (bell end biggest), shakes, the rope swings; the scene adds the sound.
// Frozen frames: userData.pose = { t, still, act: 'blow', at }.
const surveyConchhornActs = { blow: .7 };
function makeConchHorn() {
  surveyInit();
  const R = surveyRig('conchhorn'), mat = makeSurveyMat({ lit: .3 });
  const root = new THREE.Group(), body = new THREE.Group(), horn = surveyMesh('conchhorn.horn', mat);
  const rope = surveyPivot('conchhorn.rope', mat, R.ropePivot);
  body.add(horn, rope); root.add(body);
  const names = surveyNames('conchhorn');
  const u = root.userData = {
    parts: { body, horn, rope }, mat, tris: surveyTris(names), pieces: names.length, length: R.length,
    ropeAxis: new THREE.Vector3(...R.ropeAxis), anim: surveyConchhornAnim,
    play(name) { if (name === 'blow') surveyStart(root, name); }
  };
  surveyCommon(root, [mat]);
  surveyConchhornAnim(root, 0, false, 0);
  return root;
}
function surveyConchhornAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, A = surveyAct(root, dt, surveyConchhornActs), b = u.parts.body;
  const tt = surveyT(root, t), still = Q && Q.still;
  let swell = 0, shake = 0, s = 0;
  if (A && A.name === 'blow') {
    s = Math.min(1, A.at / surveyConchhornActs.blow);
    swell = Math.sin(Math.PI * Math.min(1, s / .55)) * (s < .55 ? 1 : 0) + (s >= .55 ? Math.sin(Math.PI * (s - .55) / .45) * .25 : 0);   // big swell, small rebound
    shake = Math.sin(Math.PI * s) * (1 - s * .4);
  }
  // swell grows the horn out from the mouthpiece (z most: the bell pushes forward); shake = quick wobble about the mouthpiece
  const k = .14 * swell;
  b.scale.set(1 + k * .8, 1 + k * .8, 1 + k);
  const w = shake * .07, f = A ? A.at * 46 : 0;
  b.rotation.set(w * Math.sin(f), w * .8 * Math.sin(f * 1.3 + 1.1), w * .6 * Math.sin(f * .9 + 2));
  // rope: gentle idle swing about the line through its two rings, flung out by the blow
  const ang = (still ? 0 : .12 * Math.sin(tt * 1.7)) + (A ? .55 * Math.sin(Math.PI * s) * Math.sin(A.at * 18) : 0);
  u.parts.rope.quaternion.setFromAxisAngle(u.ropeAxis, ang);
}

/* ---------------- Wind Lens ---------------- */
// Wind Lens (I1 key items, row 3: front, edge and front three-quarter views): a key item / pickup - a round 16-sided gold rim around blue
// glass painted with pale wind curls, an octagonal gold ring loop on top and three crystal-cut cream-and-teal feathers on each side,
// swept a little back.
// Frame: origin = the centre of the lens (pickup: origin at its centre), the glass faces +z, the loop at +y, the wings along x.
// Pieces: body (rim, loop, wings - still) and curls (the glass disc, front and back): it turns slowly about z (rig.spin rad/s) so the
// wind curls drift round, and the curls glow (atlas alpha + uGlow on its own material, breathing gently). No one-shots, no floor.
// Frozen frames: userData.pose = { t, still } (the disc's turn follows t).
function makeWindLens() {
  surveyInit();
  const R = surveyRig('windlens'), mat = makeSurveyMat({ lit: .3 });
  const gmat = makeSurveyMat({ lit: .3, glow: .55, tint: [.2, .42, .42] });
  const root = new THREE.Group(), body = surveyMesh('windlens.body', mat), curls = surveyMesh('windlens.curls', gmat);
  root.add(body, curls);
  const names = surveyNames('windlens');
  root.userData = {
    parts: { body, curls }, mat, glowMat: gmat, tris: surveyTris(names), pieces: names.length, across: R.across,
    anim: surveyWindLensAnim, play() {}
  };
  surveyCommon(root, [mat, gmat]);
  surveyWindLensAnim(root, 0, false, 0);
  return root;
}
function surveyWindLensAnim(root, t, moving, dt) {
  const u = root.userData, R = surveyRig('windlens'), T = surveyT(root, t);
  u.parts.curls.rotation.z = -T * R.spin;                                   // the curls drift round, clockwise seen from the front
  u.glowMat.userData.u.uGlow.value = .5 + .12 * Math.sin(T * 2.1);           // the glow breathes a little
}

/* ---------------- Inkwell Quill ---------------- */
// Inkwell Quill (I1 key items, row 4: front, edge and back views): a cream-and-white crystal-cut feather (one faceted solid, curving
// to +x at the top), a gold-teal-gold collar with a small teal gem on its front, a gold pen nib whose point glows, and a small drop of
// golden light hanging just under the nib.
// Frame (like the Clover Blade): origin = the grip (centre of the teal band on the collar, where Pip's paw closes), quill along +y
// (feather tip y = +0.294), nib point toward -y (y = -0.106), the drop below it, the feather's drawn face (and the gem) toward +z.
//   const quill = makeInkwellQuill(); pip.userData.J.handL.add(quill);   (the paw closes at 0,0,0)
// Pieces: body (feather, collar, nib - still) and drop (on a pivot at its top: it swells a little with the pulse; hide it with
// root.userData.parts.drop.visible = false if it should not show). The nib's point and the drop glow (atlas alpha + uGlow), pulsing
// slowly (rig.pulse rad/s, about one breath every 3 s). No one-shots, no floor.
// Frozen frames: userData.pose = { t, still } (the pulse follows t).
function makeInkwellQuill() {
  surveyInit();
  const R = surveyRig('quill'), mat = makeSurveyMat({ lit: .3, glow: .45, tint: [.45, .3, .03] });
  const root = new THREE.Group(), body = surveyMesh('quill.body', mat), drop = surveyPivot('quill.drop', mat, R.drop);
  root.add(body, drop);
  const names = surveyNames('quill');
  root.userData = {
    parts: { body, drop }, mat, tris: surveyTris(names), pieces: names.length, length: R.length,
    anim: surveyQuillAnim, play() {}
  };
  surveyCommon(root, [mat]);
  surveyQuillAnim(root, 0, false, 0);
  return root;
}
function surveyQuillAnim(root, t, moving, dt) {
  const u = root.userData, R = surveyRig('quill'), T = surveyT(root, t), p = .5 + .5 * Math.sin(T * R.pulse);
  u.mat.userData.u.uGlow.value = .05 + .75 * p;                     // the nib's point and the drop breathe slowly
  u.parts.drop.scale.setScalar(.9 + .18 * p);                       // the drop swells a little with the glow (hangs from its top)
}

const SURVEY_LIST = [
  { key: "surveypin", label: "Survey pin", make: makeSurveyPin, get tris() { return surveyTris(surveyNames("surveypin")); }, acts: ["plant"], budget: 300,
    note: "A brass survey pin in a little cairn of stones; the red pennant flutters, and plant makes the brass glint." },
  { key: "tripod", label: "Surveyor's tripod", make: makeSurveyTripod, get tris() { return surveyTris(surveyNames("tripod")); }, acts: [], budget: 400,
    note: "Wooden tripod with brass fittings; the brass-and-wood spyglass with its blue lens turns and tilts on the head (setAim)." },
  { key: "mapcorner", label: "Torn map corner", make: makeMapCorner, get tris() { return surveyTris(surveyNames("mapcorner")); }, acts: [], budget: 60,
    note: "A torn, slightly curled corner of a parchment map (river, land and a dashed route) with a red wax seal that glows faintly; a pickup." },
  { key: "rolledmap", label: "Rolled map", make: makeRolledMap, get tris() { return surveyTris(surveyNames("rolledmap")); }, acts: [], budget: 100,
    note: "A rolled parchment map with its spiral end, tied with a teal ribbon, knot and two swallow-tail tails." },
  { key: "inkbottle", label: "Ink bottle and quill", make: makeInkBottle, get tris() { return surveyTris(surveyNames("inkbottle")); }, acts: [], budget: 150,
    note: "A faceted dark-violet glass ink bottle with a brass neck ring and a cream feather quill standing in it." },
  { key: "inkblot", label: "Ink blot", make: makeInkBlot, get tris() { return surveyTris(surveyNames("inkblot")); }, acts: [], budget: 60,
    note: "A flat, glossy dark-violet ink puddle with a rounded rim and three loose droplets, lying on the ground." },
  { key: "mapboard", label: "Map board", make: makeMapBoard, get tris() { return surveyTris(surveyNames("mapboard")); }, acts: [], budget: 250,
    note: "A plank board on two brass-capped posts lashed with teal rope, standing on stone feet, with a parchment map pinned to it." },
  { key: "spyglass", label: "Surveyor's spyglass", make: makeSpyglass, get tris() { return surveyTris(surveyNames("spyglass")); }, acts: ["extend", "retract"], budget: 500,
    note: "Pip's brass spyglass with a blue lens, teal stitched wrap and a star on the eyepiece; the draw tubes slide out and back." },
  { key: "conchhorn", label: "Conch horn", make: makeConchHorn, get tris() { return surveyTris(surveyNames("conchhorn")); }, acts: ["blow"], budget: 500,
    note: "Pip's pink striped conch horn with a brass mouthpiece and a teal rope loop; blowing it makes the shell swell and shake." },
  { key: "windlens", label: "Wind Lens", make: makeWindLens, get tris() { return surveyTris(surveyNames("windlens")); }, acts: [], budget: 500,
    note: "A round gold-rimmed lens with a ring loop on top and crystal-feathered wings; the wind curls in the glass glow and drift slowly round." },
  { key: "quill", label: "Inkwell Quill", make: makeInkwellQuill, get tris() { return surveyTris(surveyNames("quill")); }, acts: [], budget: 400,
    note: "A cream crystal-cut feather quill with a gold-and-teal collar; the gold nib's point and the little drop under it glow with a slow pulse." }
];
/* <</EPIC survey>> */
/* <<EPIC homestead>> */
/* ======================= HOMESTEAD: Pip's homestead: the map cottage, farm props, the drawbridge and Aunt Vellum
   Every model here was fitted to Christopher's reference art (the H2 cottage sheet, the K3 farm kit and the C4 Aunt Vellum sheet), sculpted dense (14,269,062 triangles for the group),
   painted from the art and baked onto these faceted game shapes and ONE shared atlas (nearest filtering).
   The atlas alpha is a glow mask (255 = none, 55 = full), raised by each material's uGlow.
   Built one model at a time (models/homestead/<model>/), then packed together by tools/epic/pack.py.
   Needs: THREE, window.__TEX (keys homestead_atlas, homestead_mesh, homestead_rig), tex(key). Everything faces +z, base at y = 0, 1 unit = 1 m.
   Pieces are named '<model>.<piece>'. Each make<Thing>() returns a THREE.Group with
   userData = { tris, pieces, parts, anim(root, t, moving, dt), play(name), setFlash(v), setFade(v), floor? }.
   userData.pose (set by the proof scripts) freezes a frame: { t, still, act, at, ... }.
   makeMapCottage(): round house 7 m across (wall radius 3.5, centred on the origin), 11.6 x 9.2 m with the rack and laundry post, 7.4 m to the chimney top; pieces body, door (hinge, opens outward), glass (additive window pane), plants (double-sided, sway); one-shots open, close; no floor
   makeScarecrow(): 2.5 m scarecrow on a post, facing +z, pointing arm along +x; parts body (still, straw sways) and arm (pivot at the left shoulder; userData.setPoint(yaw) / pointAt(x, z) aim it); no floor; no one-shots
   makeStoneWell(): 2.0 m tall stone well (ring 1.36 m across, centred on the origin, windlass along x); parts body (still; leaves and the rope end sway), roller (drum + axle on a pivot on the axle), rope (scales from its top), bucket (moves down); userData.shaft = { r 0.36, y 0.62 } (hollow, dark down to -1.09); setBucket(0..1) lowers the bucket (1 = 0.95 m down); one-shot crank (lowers then raises it, about 3.6 s); no floor
   makeLaundryLine(): 4.1 m long, 2.8 m tall, line along x, facing +z; parts frame (still, grass sways) and shirt / red / white (each on a pivot at its pegs, swing + flutter); userData.setWind(0..2); no floor; no one-shots
   makeTurnipPatch(): 2.0 x 2.0 m bed, 0.83 m to the leaf tips, centred, facing +z; parts bed (still) and leaves (sway); userData.setWind(0..2), userData.turnips (feet); no floor; no one-shots
   makeHaystack(): 2.0 m tall, 2.8 m across the stack (3.0 m with the loose straw), centred on the origin; one still piece (stack); no floor; no one-shots
   makeWheelbarrow(): 1.5 m long, 0.52 m wide, 0.49 m tall, wheel at +z; pieces body (still) and wheel (pivot at the hub, turns about x: userData.setRoll(angle), userData.radius = 0.201 m); no floor; no one-shots
   makeDrawbridge(): 9.2 m wide, 3.7 m tall towers, 7.4 m deep with the deck down (deck 3.6 x 5.6 m); parts base (towers, banners, plants: still, sway), deck (hinge pivot: userData.setDeck(0..1), 0 = up 28 deg as drawn, 1 = down) and chain (28 instanced links); floor = the deck top when fully down; one-shots lower / raise (2.5 s)
   makeAuntVellum(): barn owl NPC, 3.0 m to the head top; parts body, head (+ glasses), shawl, wingL (holds the scroll), wingR, legL, legR, bag, scroll; no floor; walk = waddle; one-shots talk, nod, give
======================= */
let HOMESTEAD_ATLAS = null, HOMESTEAD_P = null, HOMESTEAD_RIG = null;
function homesteadInit() {
  if (HOMESTEAD_P) return;
  HOMESTEAD_ATLAS = tex('homestead_atlas', 1); HOMESTEAD_ATLAS.wrapS = HOMESTEAD_ATLAS.wrapT = THREE.ClampToEdgeWrapping;
  HOMESTEAD_RIG = JSON.parse(window.__TEX.homestead_rig); HOMESTEAD_P = homesteadReadMesh();
}
function homesteadRig(model) { homesteadInit(); return HOMESTEAD_RIG.models[model]; }
function homesteadReadMesh() {
  const T = window.__TEX, s = atob(T.homestead_mesh.slice(T.homestead_mesh.indexOf(',') + 1)), a = new Uint8Array(s.length);
  for (let i = 0; i < s.length; i++) a[i] = s.charCodeAt(i);
  const dv = new DataView(a.buffer), n = dv.getUint32(4, true), Q = HOMESTEAD_RIG.posq, out = {}; let o = 8;
  for (let k = 0; k < n; k++) {
    const ln = dv.getUint16(o, true); o += 2; let name = ''; for (let i = 0; i < ln; i++) name += String.fromCharCode(a[o + i]); o += ln;
    const nv = dv.getUint32(o, true), nt = dv.getUint32(o + 4, true), fl = a[o + 8], fx = fl & 1, sw = fl & 2; o += 9;
    const pos = new Float32Array(nv * 3), uv = new Float32Array(nv * 2), idx = new Uint16Array(nt * 3);
    for (let i = 0; i < nv * 3; i++, o += 2) pos[i] = dv.getInt16(o, true) / Q;
    for (let i = 0; i < nv * 2; i++, o += 2) uv[i] = dv.getUint16(o, true) / 65535;
    for (let i = 0; i < nt * 3; i++, o += 2) idx[i] = dv.getUint16(o, true);
    const col = new Uint8Array(nv * 3).fill(255);
    if (fx) { for (let i = 0; i < nv; i++) col[i * 3] = col[i * 3 + 1] = col[i * 3 + 2] = a[o + i]; o += nv; }   // per-vertex brightness (additive light pieces)
    const g = new THREE.BufferGeometry();
    if (sw) { const w = new Float32Array(nv); for (let i = 0; i < nv; i++) w[i] = a[o + i] / 255; o += nv; g.setAttribute('sway', new THREE.BufferAttribute(w, 1)); }   // sway weight (tips 1, roots 0)
    g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
    g.setAttribute('color', new THREE.BufferAttribute(col, 3, true));   // also lets the viewer's "Show triangles" find these meshes
    g.setIndex(new THREE.BufferAttribute(idx, 1)); g.computeVertexNormals(); g.computeBoundingSphere();
    out[name] = { geo: g, tris: nt, pos, fx: !!fx };
  }
  return out;
}
const homesteadTris = names => { homesteadInit(); return names.reduce((s, n) => s + HOMESTEAD_P[n].tris, 0); };
const homesteadNames = model => { homesteadInit(); return Object.keys(HOMESTEAD_P).filter(n => n.startsWith(model + '.')); };
// Pip's baked look (art shading kept, uLit of the scene light, dithered fade) + hit flash + glow from the atlas alpha.
// opt.sway (metres): wind sway for pieces stored with a per-vertex sway weight (plants, cloth, ropes, like the trees);
// drive it with mat.userData.u.uTime.value = <group>T(root, t) in anim(); uSway scales it (0 = still).
function makeHomesteadMat(opt = {}) {
  homesteadInit();
  const m = new THREE.MeshLambertMaterial({ map: HOMESTEAD_ATLAS, flatShading: true, side: opt.side ?? THREE.FrontSide });
  m.userData.u = { uFade: { value: 1 }, uLit: { value: opt.lit ?? .3 }, uFlash: { value: 0 }, uGlow: { value: opt.glow ?? 0 }, uTint: { value: new THREE.Color(...(opt.tint || [.5, .3, .05])) },
    uTime: { value: 0 }, uSway: { value: opt.sway ?? 0 }, uSwayF: { value: opt.swayFreq ?? 1 } };
  m.onBeforeCompile = sh => {
    Object.assign(sh.uniforms, m.userData.u);
    if (opt.sway !== undefined) sh.vertexShader = sh.vertexShader
      .replace('#include <common>', `#include <common>
attribute float sway; uniform float uTime, uSway, uSwayF;`)
      .replace('#include <begin_vertex>', `#include <begin_vertex>
{ vec4 wo = modelMatrix * vec4(0., 0., 0., 1.); float ph = wo.x * .37 + wo.z * .53 + position.y * .4, k = sway * uSway, tt = uTime * uSwayF;
  transformed.x += k * (sin(tt * 1.15 + ph) + .33 * sin(tt * 2.3 + ph * 1.7 + 1.));
  transformed.z += k * .64 * sin(tt * .93 + ph * .8 + 2.);
  transformed.y -= k * .15 * (1. + sin(tt * 1.15 + ph)); }`);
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
  m.customProgramCacheKey = () => 'homesteadBake' + (opt.side === THREE.DoubleSide ? '2' : '') + (opt.sway !== undefined ? 's' : '');
  return bakeSit(m);
}
// additive light (flames, glints, water sheets): colour = atlas texel x per-vertex brightness x uAmt
function makeHomesteadFxMat(amt = 1) {
  homesteadInit();
  const m = new THREE.MeshBasicMaterial({ map: HOMESTEAD_ATLAS, vertexColors: true, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide, fog: false });
  m.userData.u = { uFade: { value: 1 }, uAmt: { value: amt } };
  m.onBeforeCompile = sh => {
    Object.assign(sh.uniforms, m.userData.u);
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', '#include <common>\nuniform float uFade, uAmt;')
      .replace('#include <opaque_fragment>', 'outgoingLight *= uAmt * uFade; diffuseColor.a = 1.;\n#include <opaque_fragment>');
  };
  m.customProgramCacheKey = () => 'homesteadFx';
  return m;
}
// a mesh for one baked piece ('<model>.<piece>'); the geometry is shared, so clone it first if you will edit its vertices
function homesteadMesh(name, mat) { homesteadInit(); const p = HOMESTEAD_P[name]; if (!p) throw new Error('homestead: no piece ' + name); return new THREE.Mesh(p.geo, mat); }
// a pivot group at a rig point, holding one piece re-centred on that point (so rotating the group turns the piece about the pivot)
function homesteadPivot(name, mat, at) {
  const g = new THREE.Group(); g.position.set(at[0], at[1], at[2]); const m = homesteadMesh(name, mat); m.position.set(-at[0], -at[1], -at[2]); g.add(m); g.userData.mesh = m; return g;
}
function homesteadCommon(root, mats, fx = []) {
  Object.assign(root.userData, {
    setFade: v => { for (const m of mats.concat(fx)) m.userData.u.uFade.value = v; },
    setFlash: v => { for (const m of mats) m.userData.u.uFlash.value = Math.max(0, Math.min(1, v)); } });
}
// one-shots: play(name) calls homesteadStart(root, name); anim() calls homesteadAct(root, dt, { name: seconds, ... }) which returns
// { name, at } (seconds since the one-shot started) or null when idle. A frozen pose { act, at } overrides it for the proof frames.
function homesteadStart(root, name) { root.userData.act = name; root.userData.actT = 0; }
function homesteadAct(root, dt, len) {
  const u = root.userData, Q = u.pose;
  if (Q) return Q.act ? { name: Q.act, at: Q.at ?? 0 } : null;
  if (!u.act) return null;
  u.actT = (u.actT || 0) + (dt || 0);
  if (u.actT >= (len[u.act] ?? 1)) { u.act = null; u.actT = 0; return null; }
  return { name: u.act, at: u.actT };
}
// the clock a model should use: the frozen pose time if any, else the scene time
const homesteadT = (root, t) => { const Q = root.userData.pose; return Q && Q.t !== undefined ? Q.t : t; };

/* ---------------- Pip's map cottage ---------------- */
// Pip's map cottage (H2 sheet). makeMapCottage() -> THREE.Group; base y = 0, faces +z (the round teal door and the big map window),
// the round stone house centred on the origin (wall radius 3.5 m), 1 unit = 1 m; the scroll rack stands front-left, the laundry post
// on the +x side, the leaning chimney at the back right.
// Pieces: body (walls, thatch, chimney, arches, the room with the map table behind the window, lanterns, rack, post, rope, rocks),
// door (hinged on its left edge, opens outward: play('open') / play('close'), it stays open or shut), glass (the big window's pane:
// a faint warm additive glow, the map table shows through it), plants (ferns, hibiscus, ivy and
// the teal cloth: double-sided, they sway in the wind). The thatch tufts and the rope sway lightly too. The lantern glass and the lamp
// inside glow fully, the room seen through the big window glows warm (atlas alpha), with a gentle lamp flicker.
// userData.pose (proof frames): { t, still, act, at, door (0 shut .. 1 open) }.
const homesteadCottageActs = { open: .9, close: .9 };
const homesteadCottageEase = s => { s = Math.min(1, Math.max(0, s)); return s * s * (3 - 2 * s); };
function makeMapCottage() {
  homesteadInit();
  const R = homesteadRig('cottage'), root = new THREE.Group();
  const mat = makeHomesteadMat({ glow: .6, tint: [.45, .25, .02], sway: .08 });
  const dmat = makeHomesteadMat({ glow: .6, tint: [.45, .25, .02] });
  const pmat = makeHomesteadMat({ side: THREE.DoubleSide, sway: .1 });
  root.add(homesteadMesh('cottage.body', mat));
  root.add(homesteadMesh('cottage.plants', pmat));
  const gmat = makeHomesteadFxMat(1); const glass = homesteadMesh('cottage.glass', gmat); glass.renderOrder = 2; root.add(glass);
  const door = homesteadPivot('cottage.door', dmat, R.door); root.add(door);
  const names = homesteadNames('cottage');
  root.userData = {
    tris: homesteadTris(names), pieces: names.length, parts: { door }, mat, dmat, pmat, gmat,
    door: 0, doorFrom: 0, doorTo: 0,
    anim: homesteadCottageAnim,
    play(name) {
      const u = root.userData; if (!homesteadCottageActs[name]) return;
      u.doorFrom = u.door; u.doorTo = name === 'open' ? 1 : 0; homesteadStart(root, name);
    }
  };
  homesteadCommon(root, [mat, dmat, pmat], [gmat]);
  homesteadCottageAnim(root, 0, false, 0);
  return root;
}
function homesteadCottageAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, tt = homesteadT(root, t), still = !!(Q && Q.still), R = homesteadRig('cottage');
  // wind: ferns, flowers, ivy, cloth (plants) and the thatch tufts and rope (body) sway; a frozen still frame stops them
  const wt = still ? 0 : tt; u.mat.userData.u.uTime.value = wt; u.pmat.userData.u.uTime.value = wt;
  u.mat.userData.u.uSway.value = still ? 0 : .08; u.pmat.userData.u.uSway.value = still ? 0 : .1;
  // door: one-shots ease it open (outward) or shut; it keeps its last state
  const A = homesteadAct(root, dt, homesteadCottageActs);
  if (A) {
    const s = homesteadCottageEase(A.at / homesteadCottageActs[A.name]);
    const from = Q ? (A.name === 'open' ? 0 : 1) : u.doorFrom, to = A.name === 'open' ? 1 : 0;
    u.door = from + (to - from) * s;
  } else if (Q && Q.door !== undefined) u.door = Q.door;
  else if (!Q) u.door = u.doorTo;
  u.parts.door.rotation.y = u.door * R.doorOpen;
  // lamp-light flicker of the lanterns and the lit room
  const g = still ? .6 : .56 + .05 * Math.sin(tt * 1.7) + .03 * Math.sin(tt * 5.3 + 2);
  u.mat.userData.u.uGlow.value = g; u.dmat.userData.u.uGlow.value = g; u.gmat.userData.u.uAmt.value = g / .6;
}

/* ---------------- Scarecrow ---------------- */
// Scarecrow (K3 farm kit, top row first): a wooden post with a rope at the waist and a straw skirt, a tattered cream shirt with teal
// hems, a burlap ball head with a stitched smile, a red neckerchief, a tilted straw hat with a teal band and a little feather, a straw
// tuft for its right hand and a leather glove pointing out along +x on its left arm. About 2.5 m tall, facing +z.
// Pieces: body (still; the straw skirt, the straw hand and the hat fringe sway in the wind) and arm (sleeve + cuff + glove, on a pivot
// at the left shoulder, homesteadRig('scarecrow').pivot).
// userData.setPoint(yaw): turns the pointing arm about the shoulder (radians about +y; 0 = as drawn, out along +x; negative swings the
// finger toward the front (+z), positive toward the back; kept within -1.4 .. 1.2). userData.pointAt(x, z): the same, aimed at a point
// in the scarecrow's own frame. The arm eases to its new aim (about half a second). No one-shots, no floor.
// Frozen frames: userData.pose = { t, still, point } (point = yaw, optional).
function makeScarecrow() {
  homesteadInit();
  const R = homesteadRig('scarecrow');
  const mat = makeHomesteadMat({ lit: .3, sway: .05, swayFreq: 1.3 }), amat = makeHomesteadMat({ lit: .3 });
  const root = new THREE.Group(), body = homesteadMesh('scarecrow.body', mat), arm = homesteadPivot('scarecrow.arm', amat, R.pivot);
  root.add(body, arm);
  const names = homesteadNames('scarecrow');
  const clamp = a => Math.max(-1.4, Math.min(1.2, a));
  root.userData = {
    parts: { body, arm }, mat, amat, tris: homesteadTris(names), pieces: names.length, size: R.height,
    aim: 0, aimNow: 0,
    setPoint(yaw) { root.userData.aim = clamp(+yaw || 0); },
    pointAt(x, z) { root.userData.aim = clamp(Math.atan2(-(z - R.pivot[2]), x - R.pivot[0])); },
    anim: homesteadScarecrowAnim, play() {}
  };
  homesteadCommon(root, [mat, amat]);
  homesteadScarecrowAnim(root, 0, false, 0);
  return root;
}
function homesteadScarecrowAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, still = !!(Q && Q.still), tt = homesteadT(root, t), sw = still ? 0 : 1;
  if (Q && Q.point !== undefined) u.aimNow = Q.point;
  else if (Q) u.aimNow = u.aim;
  else u.aimNow += (u.aim - u.aimNow) * Math.min(1, (dt || 0) * 6);
  // the arm: its aim, plus a slow creak in the wind (a little droop and swing about the shoulder)
  u.parts.arm.rotation.set(Math.sin(tt * .8) * .03 * sw, u.aimNow + Math.sin(tt * .55 + 1) * .03 * sw, Math.sin(tt * 1.1) * .025 * sw);
  u.mat.userData.u.uTime.value = tt; u.mat.userData.u.uSway.value = .05 * sw;
}

/* ---------------- Stone well ---------------- */
// Stone well (K3 farm kit, top row, second): a round ring of stones (open shaft, dark inside), two square posts on the rim with tie
// beams and knee braces, a two-slope tiled roof, a rope windlass between the posts (rope-wound drum, axle with a thick left stub), the
// rope down to a staved bucket with two iron hoops and an iron bail, two leafy bushes at the foot and a rope end hanging off the right.
// makeStoneWell() -> THREE.Group; base y = 0, faces +z, the shaft's axis on x = z = 0, windlass along x, 1 unit = 1 m (2 m tall).
// Pieces: body (still; the leaves and the hanging rope end sway), roller (on a pivot on its axle, homesteadRig('well').axle, turns
// about x), rope (on a pivot at its top, stretches down), bucket (moves straight down and up).
// userData.shaft = { r, y }: the open shaft's inside radius and rim top (Pip can jump down it; it is dark down to rig.shaft.bottom).
// userData.setBucket(0..1) lowers the bucket (1 = rig.drop metres down, the drum turning to match); play('crank') lowers it into the
// shaft and winds it back up over 3.6 s. Frozen frames: userData.pose = { t, still, act, at, bucket }. No floor.
const homesteadWellActs = { crank: 3.6 };
function makeStoneWell() {
  homesteadInit();
  const R = homesteadRig('well'), root = new THREE.Group();
  const mat = makeHomesteadMat({ lit: .3, sway: .03, swayFreq: 1.1 }), pmat = makeHomesteadMat({ lit: .3 });
  const body = homesteadMesh('well.body', mat), roller = homesteadPivot('well.roller', pmat, R.axle);
  const rope = homesteadPivot('well.rope', pmat, R.ropeTop), bucket = homesteadMesh('well.bucket', pmat);
  root.add(body, roller, rope, bucket);
  const names = homesteadNames('well');
  const u = root.userData = {
    tris: homesteadTris(names), pieces: names.length, parts: { body, roller, rope, bucket }, mat, pmat,
    shaft: { r: R.shaft.r, y: R.shaft.y }, bucket: 0,
    setBucket(v) { u.bucket = Math.max(0, Math.min(1, v)); u.act = null; homesteadWellApply(root, u.bucket); },
    anim: homesteadWellAnim,
    play(name) { if (homesteadWellActs[name]) homesteadStart(root, name); }
  };
  homesteadCommon(root, [mat, pmat]);
  homesteadWellAnim(root, 0, false, 0);
  return root;
}
function homesteadWellApply(root, b) {
  const u = root.userData, R = homesteadRig('well'), d = b * R.drop;
  u.parts.bucket.position.y = -d;
  u.parts.rope.scale.y = (R.ropeLen + d) / R.ropeLen;
  u.parts.roller.rotation.x = d / R.drumR;          // the drum's front turns down as the rope pays out
}
function homesteadWellAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, tt = homesteadT(root, t), still = !!(Q && Q.still);
  const A = homesteadAct(root, dt, homesteadWellActs);
  let b = u.bucket;
  if (A) {      // crank: down over 1.6 s, a short pause at the bottom, back up over 1.6 s
    const s = A.at < 1.6 ? A.at / 1.6 : A.at < 2 ? 1 : Math.max(0, 1 - (A.at - 2) / 1.6);
    b = s * s * (3 - 2 * s);
  } else if (Q && Q.bucket !== undefined) b = Q.bucket;
  homesteadWellApply(root, b);
  u.mat.userData.u.uTime.value = still ? 0 : tt; u.mat.userData.u.uSway.value = still ? 0 : .03;
}

/* ---------------- Laundry line ---------------- */
// Laundry line (K3 farm kit, top row third): two square wooden posts with wider caps, leaning a little outward, standing in faceted
// stones with grass tufts; a sagging rope tied round each post under the cap (frayed ends poking out), six wooden pegs on it, and three
// cloths: a cream shirt with teal trim, a red cloth with two cream stripes and a plain white cloth. About 4 m end to end and 2.8 m tall,
// the line along x, facing +z.
// Pieces: frame (still; the grass tips sway a little) and one piece per cloth ('shirt', 'red', 'white'), each hung on a pivot at its
// pegs (homesteadRig('laundry').pivots): the cloths swing about the rope and flutter (sway 0 at the pegs, full at the hems).
// userData.setWind(k): wind strength (0 = calm, 1 = as drawn, up to 2 = gusty). No one-shots, no floor.
// Frozen frames: userData.pose = { t, still }.
function makeLaundryLine() {
  homesteadInit();
  const R = homesteadRig('laundry');
  const mat = makeHomesteadMat({ lit: .3, sway: .03, swayFreq: 1.2 });
  const cmat = makeHomesteadMat({ lit: .3, sway: .07, swayFreq: 1.5, side: THREE.DoubleSide });
  const root = new THREE.Group(), frame = homesteadMesh('laundry.frame', mat);
  const cloths = ['shirt', 'red', 'white'].map(n => homesteadPivot('laundry.' + n, cmat, R.pivots[n]));
  root.add(frame, ...cloths);
  const names = homesteadNames('laundry');
  root.userData = {
    parts: { frame, shirt: cloths[0], red: cloths[1], white: cloths[2] }, mat, cmat, cloths, tris: homesteadTris(names), pieces: names.length,
    size: R.length, wind: 1,
    setWind(k) { root.userData.wind = Math.max(0, Math.min(2, +k || 0)); },
    anim: homesteadLaundryAnim, play() {}
  };
  homesteadCommon(root, [mat, cmat]);
  homesteadLaundryAnim(root, 0, false, 0);
  return root;
}
function homesteadLaundryAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, tt = homesteadT(root, t), w = Q && Q.still ? 0 : u.wind;
  // each cloth swings about the rope (hem out to the back and front) with its own phase, and twists a touch
  u.cloths.forEach((c, i) => {
    const p = i * 2.1;
    c.rotation.x = w * (.10 * Math.sin(tt * 1.3 + p) + .04 * Math.sin(tt * 2.9 + p * 1.7)) - .04 * w;
    c.rotation.z = w * .025 * Math.sin(tt * .9 + p + 1);
  });
  u.mat.userData.u.uTime.value = tt; u.mat.userData.u.uSway.value = .03 * w;
  u.cmat.userData.u.uTime.value = tt; u.cmat.userData.u.uSway.value = .07 * w;
}

/* ---------------- Turnip patch ---------------- */
// Turnip patch (K3 farm kit, top row fourth): a 2 x 2 m bed with a stone border about 0.22 m high, dark soil a little below the
// border top, and six pink-and-cream turnips in two rows of three, each with five leaves. Centred on the origin, facing +z.
// Pieces: bed (border, soil, turnips; still) and leaves (drawn from both sides; they sway lightly in the wind, more at the tips).
// userData.size = [w, h, d] (metres), userData.turnips = [[x, y, z], ...] (each turnip's foot on the soil: front row, back row).
// userData.setWind(k): 0 = calm, 1 = as drawn, up to 2 = gusty. No one-shots, no floor. Frozen frames: userData.pose = { t, still }.
// opts: { mat, lmat } share materials between many patches.
function makeTurnipPatch(opts = {}) {
  homesteadInit();
  const R = homesteadRig('turnips');
  const mat = opts.mat || makeHomesteadMat({ lit: .3 });
  const lmat = opts.lmat || makeHomesteadMat({ lit: .3, sway: .025, swayFreq: 1.4, side: THREE.DoubleSide });
  const root = new THREE.Group(), bed = homesteadMesh('turnips.bed', mat), leaves = homesteadMesh('turnips.leaves', lmat);
  root.add(bed, leaves);
  const names = homesteadNames('turnips');
  root.userData = {
    parts: { bed, leaves }, mat, lmat, tris: homesteadTris(names), pieces: names.length, size: R.size, turnips: R.turnips, wind: 1,
    setWind(k) { root.userData.wind = Math.max(0, Math.min(2, +k || 0)); },
    anim: homesteadTurnipPatchAnim, play() {}
  };
  homesteadCommon(root, [mat, lmat]);
  homesteadTurnipPatchAnim(root, 0, false, 0);
  return root;
}
function homesteadTurnipPatchAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, tt = homesteadT(root, t), w = Q && Q.still ? 0 : u.wind;
  u.mat.userData.u.uTime.value = tt;
  u.lmat.userData.u.uTime.value = tt; u.lmat.userData.u.uSway.value = .025 * w;
}

/* ---------------- Haystack ---------------- */
// Haystack (K3 farm kit, middle row left): a round straw stack shingled in two layers of pointed straw bundles, tied round its neck
// with a rope band, a spiky straw crown above the rope and three loose straw clumps at its foot.
// makeHaystack() -> THREE.Group; base y = 0, faces +z, the stack's axis on x = z = 0, 1 unit = 1 m (2.0 m tall, about 2.8 m across).
// One still piece ('stack'). No floor (the top is a spiky crown), no one-shots. Frozen frames: userData.pose = { t, still }.
function makeHaystack() {
  homesteadInit();
  const R = homesteadRig('haystack');
  const mat = makeHomesteadMat({ lit: .3 });
  const root = new THREE.Group(), stack = homesteadMesh('haystack.stack', mat);
  root.add(stack);
  const names = homesteadNames('haystack');
  root.userData = {
    parts: { stack }, mat, tris: homesteadTris(names), pieces: names.length, size: R.height, radius: R.radius,
    anim: homesteadHaystackAnim, play() {}
  };
  homesteadCommon(root, [mat]);
  homesteadHaystackAnim(root, 0, false, 0);
  return root;
}
function homesteadHaystackAnim(root, t, moving, dt) {
  root.userData.mat.userData.u.uTime.value = homesteadT(root, t);
}

/* ---------------- Wheelbarrow ---------------- */
// Wheelbarrow (K3 farm kit, middle row right): a flared plank tray with a thick bolted top rim on two straight rails, a handle on
// the back end of each rail with an iron band, two raked legs with a low brace and a back strut each, and a spoked wheel (iron tyre
// on a wooden rim, six spokes, iron hub) on its axle between the rails' front ends.
// makeWheelbarrow() -> THREE.Group; base y = 0, wheel at the front (+z), handles at the back (-z), footprint centred, 1 unit = 1 m
// (1.5 m long). Pieces: body (still) and wheel (on a pivot at the hub, homesteadRig('wheelbarrow').hub, turning about the x axle).
// userData.setRoll(angle) sets the wheel's turn in radians (positive = rolling forward, +z); userData.radius is the tyre radius, so a
// level moving the barrow d metres forward calls setRoll(roll + d / radius). Frozen frames: userData.pose = { t, still, roll }.
// No floor, no one-shots.
function makeWheelbarrow() {
  homesteadInit();
  const R = homesteadRig('wheelbarrow');
  const mat = makeHomesteadMat({ lit: .3 });
  const root = new THREE.Group(), body = homesteadMesh('wheelbarrow.body', mat), wheel = homesteadPivot('wheelbarrow.wheel', mat, R.hub);
  root.add(body, wheel);
  const names = homesteadNames('wheelbarrow');
  const u = root.userData = {
    parts: { body, wheel }, mat, tris: homesteadTris(names), pieces: names.length, size: R.length, radius: R.radius, hub: R.hub, roll: 0,
    setRoll(a) { u.roll = a; wheel.rotation.x = a; },
    anim: homesteadWheelbarrowAnim, play() {}
  };
  homesteadCommon(root, [mat]);
  homesteadWheelbarrowAnim(root, 0, false, 0);
  return root;
}
function homesteadWheelbarrowAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose;
  u.parts.wheel.rotation.x = Q && Q.roll !== undefined ? Q.roll : u.roll;
  u.mat.userData.u.uTime.value = homesteadT(root, t);
}

/* ---------------- Drawbridge ---------------- */
// Drawbridge (K3 farm kit, bottom row: raised on the left, lowered on the right): two square stone towers with wider caps and a raised
// top block, a low stone step in front of each, a wooden plate with an iron ring near each tower's inner edge, a wooden rod with an
// orange swallowtail banner near each outer edge, a leafy bush with a pink flower at the left foot and grass tufts; a plank deck
// between them, its underside a framed panel with two diagonal braces and iron caps on the tip, hinged at the towers' front.
// Pieces: base (still; the banner tails and leaves sway a little), deck (on a pivot at its hinge, homesteadRig('drawbridge').hinge,
// stored lowered) and link (ONE flat open chain link; an InstancedMesh puts rig.nlinks copies on each chain, every other one turned,
// along the straight line from the deck's tip corner to the tower's ring; links that would pass the ring are hidden, as if the chain
// were wound into the tower).
// userData.setDeck(k): 0 = up (the raised drawing's angle, rig.up radians), 1 = down (flat on the ground). play('lower') / play('raise')
// swing it over 2.5 s (lower ends with a small bump as it lands). userData.floor = { y, w, d, x, z } while the deck is fully down
// (null otherwise). Frozen frames: userData.pose = { t, still, act, at, deck }.
const HOMESTEAD_DRAWBRIDGE_ACTS = { lower: 2.5, raise: 2.5 };
function makeDrawbridge() {
  homesteadInit();
  const R = homesteadRig('drawbridge');
  const mat = makeHomesteadMat({ lit: .3, sway: .04, swayFreq: 1.1 }), dmat = makeHomesteadMat({ lit: .3 }), cmat = makeHomesteadMat({ lit: .3, side: THREE.DoubleSide });
  const root = new THREE.Group(), base = homesteadMesh('drawbridge.base', mat), deck = homesteadPivot('drawbridge.deck', dmat, R.hinge);
  const lm = homesteadMesh('drawbridge.link', cmat), chain = new THREE.InstancedMesh(lm.geometry, cmat, 2 * R.nlinks);
  chain.frustumCulled = false; chain.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
  root.add(base, deck, chain);
  const names = homesteadNames('drawbridge');
  const u = root.userData = {
    parts: { base, deck, chain }, mat, dmat, cmat, pieces: names.length, deck: 1, hinge: R.hinge, upAng: R.up, floor: null,
    tris: homesteadTris(['drawbridge.base', 'drawbridge.deck']) + homesteadTris(['drawbridge.link']) * 2 * R.nlinks,
    setDeck(k) { u.deck = Math.max(0, Math.min(1, k)); u.target = null; u.act = null; homesteadDrawbridgeApply(root, u.deck); },
    anim: homesteadDrawbridgeAnim,
    play(name) { if (!HOMESTEAD_DRAWBRIDGE_ACTS[name]) return; u.from = u.deck; u.target = name === 'lower' ? 1 : 0; homesteadStart(root, name); }
  };
  homesteadCommon(root, [mat, dmat, cmat]);
  homesteadDrawbridgeAnim(root, 0, false, 0);
  return root;
}
const homesteadDrawbridgeM = new THREE.Matrix4(), homesteadDrawbridgeV = [0, 1, 2, 3, 4, 5].map(() => new THREE.Vector3());
function homesteadDrawbridgeApply(root, k) {
  const u = root.userData, R = homesteadRig('drawbridge'), a = R.up * (1 - k), h = R.hinge, c = Math.cos(a), s = Math.sin(a);
  u.parts.deck.rotation.x = -a;                                                 // + angle lifts the tip about the hinge
  u.floor = k > .999 ? { y: R.floor.y, w: R.floor.w, d: R.floor.d, x: R.floor.x, z: R.floor.z } : null;
  const L = R.link, pitch = R.pitch, M = homesteadDrawbridgeM, [A, B, d, e1, e2, f1] = homesteadDrawbridgeV, f2 = new THREE.Vector3(), cen = new THREE.Vector3();
  let i = 0;
  for (const [ring, tip] of [[R.ringL, R.tipL], [R.ringR, R.tipR]]) {
    const ty = tip[1] - h[1], tz = tip[2] - h[2];
    B.set(tip[0], h[1] + ty * c + tz * s, h[2] - ty * s + tz * c); A.set(ring[0], ring[1], ring[2]);
    d.subVectors(A, B); const dist = d.length(); d.multiplyScalar(1 / dist);
    e1.crossVectors(d, new THREE.Vector3(0, 1, 0)).normalize(); e2.crossVectors(e1, d);
    for (let j = 0; j < R.nlinks; j++, i++) {
      const at = L.ll / 2 + j * pitch;
      if (at - L.ll / 2 > dist) { M.makeScale(0, 0, 0); u.parts.chain.setMatrixAt(i, M); continue; }   // wound into the tower
      const tw = j % 2 ? L.TW : 0, ct = Math.cos(tw), st = Math.sin(tw);
      f1.copy(e2).multiplyScalar(ct).addScaledVector(e1, st); f2.copy(e2).multiplyScalar(-st).addScaledVector(e1, ct);
      M.makeBasis(f1, d, f2); cen.copy(B).addScaledVector(d, at); M.setPosition(cen); u.parts.chain.setMatrixAt(i, M);
    }
  }
  u.parts.chain.instanceMatrix.needsUpdate = true;
}
function homesteadDrawbridgeAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, tt = homesteadT(root, t), sw = Q && Q.still ? 0 : 1;
  const A = homesteadAct(root, dt, HOMESTEAD_DRAWBRIDGE_ACTS);
  let k = u.deck;
  if (A) {
    const x = Math.min(1, A.at / HOMESTEAD_DRAWBRIDGE_ACTS[A.name]);
    if (A.name === 'lower') {                         // eases off the stops, falls a little faster at the end, then a small bump as it lands
      const from = Q ? (Q.deck ?? 0) : (u.from ?? 0), e = Math.min(1, x / .85), f = e < .5 ? 2 * e * e : 1 - Math.pow(-2 * e + 2, 2) / 2;
      k = from + (1 - from) * Math.pow(f, 1.15) - (x > .85 ? .035 * Math.sin((x - .85) / .15 * Math.PI) : 0);
    } else {                                          // chains haul it up steadily, easing in and out
      const from = Q ? (Q.deck ?? 1) : (u.from ?? 1), f = x < .5 ? 2 * x * x : 1 - Math.pow(-2 * x + 2, 2) / 2;
      k = from * (1 - f);
    }
  } else if (Q && Q.deck !== undefined) k = Q.deck;
  else if (u.target !== null && u.target !== undefined) { k = u.target; u.target = null; }   // a one-shot just ended: settle on its end
  if (!Q) u.deck = Math.max(0, Math.min(1, k));
  homesteadDrawbridgeApply(root, Math.max(0, Math.min(1, k)));
  u.mat.userData.u.uTime.value = tt; u.mat.userData.u.uSway.value = .04 * sw;
}

/* ---------------- Aunt Vellum, barn owl mapmaker ---------------- */
// Aunt Vellum, the barn owl mapmaker (NPC). Pieces: body (round owl body, tail feathers, satchel strap), head (beak, gold glasses),
// shawl (teal cape + fringe + gold brooch; double-sided cloth), wingl (her left wing: the scroll is tucked under it), wingr, legl / legr
// (feathered legs + boots + gold studs), bag (satchel + stud), scroll (rolled sheet + red cord: the 'give' one-shot lifts it out and holds
// it out). Pivots come from homesteadRig('vellum').pivots.
// Moves: idle (breathing, slow head turn, the shawl and bag drift), walk (moving = true: a side-to-side owl waddle, wings flare a little,
// the shawl and bag swing), one-shots play('talk' | 'nod' | 'give'). Frozen frames: userData.pose = { t, still, act, at, moving }.
const HOMESTEAD_VELLUM_ACTS = { talk: 2.6, nod: 1.0, give: 3.2 };
const homesteadVellumE = s => { s = Math.min(1, Math.max(0, s)); return s * s * (3 - 2 * s); };
// envelope: 0 -> 1 over `a` seconds, holds, 1 -> 0 over the last `b` seconds of `len`
const homesteadVellumEnv = (at, len, a, b) => homesteadVellumE(at / a) * homesteadVellumE((len - at) / b);
function makeAuntVellum() {
  homesteadInit();
  const R = homesteadRig('vellum'), PV = R.pivots, mat = makeHomesteadMat({ lit: .3 }), cloth = makeHomesteadMat({ lit: .3, side: THREE.DoubleSide });
  const root = new THREE.Group(), rig = new THREE.Group(); root.add(rig);
  const piv = (piece, key, parent, m = mat) => {
    const g = homesteadPivot('vellum.' + piece, m, PV[key]);
    if (parent) { const p = PV[parent.userData.key]; g.position.set(PV[key][0] - p[0], PV[key][1] - p[1], PV[key][2] - p[2]); }
    g.userData.key = key; g.userData.rest = g.position.clone(); (parent || rig).add(g); return g;
  };
  const body = piv('body', 'body'), legL = piv('legl', 'legL'), legR = piv('legr', 'legR');
  const head = piv('head', 'head', body), shawl = piv('shawl', 'shawl', body, cloth);
  const wingL = piv('wingl', 'wingL', body), wingR = piv('wingr', 'wingR', body);
  const bag = piv('bag', 'bag', body), scroll = piv('scroll', 'scroll', body);
  const parts = { body, head, shawl, wingL, wingR, legL, legR, bag, scroll };
  const names = homesteadNames('vellum');
  root.userData = {
    parts, rig, mat, tris: homesteadTris(names), pieces: names.length,
    blend: 0, walkT: 0, swing: 0, swingV: 0,
    anim: homesteadVellumAnim, play(name) { if (HOMESTEAD_VELLUM_ACTS[name]) homesteadStart(root, name); }
  };
  homesteadCommon(root, [mat, cloth]);
  homesteadVellumAnim(root, 0, false, 0);
  return root;
}
function homesteadVellumAnim(root, t, moving, dt) {
  const u = root.userData, P = u.parts, Q = u.pose, still = !!(Q && Q.still), tt = homesteadT(root, t);
  if (Q) moving = !!Q.moving;
  const k = Q ? (moving ? 1 : 0) : (u.blend = THREE.MathUtils.lerp(u.blend, moving ? 1 : 0, Math.min(1, (dt || 0) * 6))), id = 1 - k;
  if (Q) u.walkT = tt * 6.0; else u.walkT += (dt || 0) * 6.0 * k;          // about one short step every 0.52 s
  const w = u.walkT, s = Math.sin(w), c = Math.cos(w), br = still ? 0 : Math.sin(tt * 1.6), sw = still ? 0 : 1;
  const A = homesteadAct(root, dt, HOMESTEAD_VELLUM_ACTS), act = A ? A.name : null, at = A ? A.at : 0;
  // ---- channels (all 0 = the pose as sculpted). The waddle: she rocks onto each foot in turn (body roll), with a small bob
  let bodyY = (Math.abs(c) * .04 * k + br * .005 * id) * sw, bodyRz = (s * .11 * k + Math.sin(tt * .9) * .012 * id) * sw, bodyRx = .03 * k * sw, bodyRy = s * .05 * k * sw;
  let hx = .02 * br * id, hy = Math.sin(tt * .5) * .12 * id * sw, hz = (-s * .08 * k + Math.sin(tt * .8) * .02 * id) * sw;
  let wL = [(-s * .05 * k + br * .01) * sw, 0, (Math.abs(s) * .08 * k + br * .01) * sw], wR = [(s * .05 * k + br * .01) * sw, 0, (-Math.abs(s) * .08 * k - br * .01) * sw];
  let scP = [0, 0, 0], scR = [0, 0, 0];
  if (act === 'talk') {
    const e = homesteadVellumEnv(at, HOMESTEAD_VELLUM_ACTS.talk, .25, .35), tn = Math.sin(at * 7.3) * .5 + Math.sin(at * 4.1 + 1) * .5;
    hx += e * (.06 * tn + .03); hy += e * .12 * Math.sin(at * 1.7); hz += e * .05 * Math.sin(at * 2.9);
    wR = [wR[0] - e * (.35 + .12 * Math.sin(at * 5.1)), 0, wR[2] - e * (.35 + .1 * Math.sin(at * 3.3))]; bodyRy += e * .06 * Math.sin(at * 1.3);
  } else if (act === 'nod') {
    const e = homesteadVellumEnv(at, HOMESTEAD_VELLUM_ACTS.nod, .1, .15); hx += e * .26 * Math.max(0, Math.sin(at * 2 * Math.PI * 2 - .4));
  } else if (act === 'give') {
    // her left wing swings forward and lifts the scroll out of the satchel, holds it out (to Pip), then tucks it back
    const L = HOMESTEAD_VELLUM_ACTS.give, e = homesteadVellumEnv(at, L, .7, .8), lift = homesteadVellumE((at - .1) / .5) * homesteadVellumE((L - at - .1) / .6);
    wL = [wL[0] * (1 - e) - .95 * e, 0, wL[2] * (1 - e) + .18 * e];
    scP = [.04 * e, .34 * lift + .04 * e, .36 * e]; scR = [.32 * e, 0, -.1 * e];
    hx += .12 * e; hy -= .1 * e; bodyRx += .05 * e;
  }
  // ---- the shawl and satchel ride along with a little lag (a damped spring driven by the body's roll); frozen frames use the drive
  const drive = -bodyRz * 2 + Math.sin(tt * 1.4) * .01 * sw;
  if (Q) u.swing = drive * .6;
  else { const d = Math.min(dt || 0, .05); u.swingV += ((drive - u.swing) * 30 - u.swingV * 3.5) * d; u.swing += u.swingV * d; }
  // ---- apply
  u.rig.position.y = bodyY; P.body.rotation.set(bodyRx, bodyRy, bodyRz);
  const bs = 1 + br * .01 * id; P.body.scale.set(1 + (bs - 1) * .5, bs, 1 + (bs - 1) * .5);
  P.head.rotation.set(hx, hy, hz);
  P.shawl.rotation.set(-Math.abs(c) * .03 * k * sw, 0, u.swing * .06);
  P.wingL.rotation.set(wL[0], wL[1], wL[2]); P.wingR.rotation.set(wR[0], wR[1], wR[2]);
  P.legL.rotation.set(s * .3 * k * sw, 0, 0); P.legR.rotation.set(-s * .3 * k * sw, 0, 0);
  P.legL.position.y = P.legL.userData.rest.y + Math.max(0, s) * .05 * k * sw - bodyY; P.legR.position.y = P.legR.userData.rest.y + Math.max(0, -s) * .05 * k * sw - bodyY;
  P.bag.rotation.set(Math.cos(2 * w - .6) * .05 * k * sw, 0, u.swing * .2);
  const sr = P.scroll.userData.rest; P.scroll.position.set(sr.x + scP[0], sr.y + scP[1], sr.z + scP[2]);
  P.scroll.rotation.set(scR[0] + wL[0] * .15 * (1 - (act === 'give' ? 1 : 0)), scR[1], scR[2] + u.swing * .1);
}

const HOMESTEAD_LIST = [
  { key: "cottage", label: "Pip's map cottage", make: makeMapCottage, get tris() { return homesteadTris(homesteadNames("cottage")); }, acts: ["open", "close"], budget: 5000,
    note: "Pip's round stone cottage from your H2 sheet: the teal door opens, the big map window glows with the map table inside, the two lanterns glow, and the ferns, flowers, cloth and thatch tufts sway in the wind." },
  { key: "scarecrow", label: "Scarecrow", make: makeScarecrow, get tris() { return homesteadTris(homesteadNames("scarecrow")); }, acts: [], budget: 300,
    note: "A straw-hatted scarecrow with a red neckerchief; its gloved arm points (setPoint / pointAt) and its straw sways in the wind." },
  { key: "well", label: "Stone well", make: makeStoneWell, get tris() { return homesteadTris(homesteadNames("well")); }, acts: ["crank"], sunk: true, budget: 400,
    note: "Round stone well with a tiled roof and a rope windlass; the shaft is open and dark so Pip can jump down it, and crank lowers the bucket into it and winds it back up." },
  { key: "laundry", label: "Laundry line", make: makeLaundryLine, get tris() { return homesteadTris(homesteadNames("laundry")); }, acts: [], budget: 200,
    note: "Two posts in stones with a sagging rope; a shirt, a red cloth and a white cloth pegged on it swing and flutter in the wind." },
  { key: "turnips", label: "Turnip patch", make: makeTurnipPatch, get tris() { return homesteadTris(homesteadNames("turnips")); }, acts: [], budget: 150,
    note: "A square stone-bordered bed of dark soil with six pink-and-cream turnips in two rows; their leaves sway lightly in the wind." },
  { key: "haystack", label: "Haystack", make: makeHaystack, get tris() { return homesteadTris(homesteadNames("haystack")); }, acts: [], budget: 200,
    note: "A round straw stack in two shingled layers, tied round the neck with a rope band, a spiky straw crown and loose straw at its foot." },
  { key: "wheelbarrow", label: "Wheelbarrow", make: makeWheelbarrow, get tris() { return homesteadTris(homesteadNames("wheelbarrow")); }, acts: [], budget: 250,
    note: "A wooden wheelbarrow: flared plank tray on two rails with banded handles, two legs and a spoked iron-tyred wheel that turns on its axle." },
  { key: "drawbridge", label: "Drawbridge", make: makeDrawbridge, get tris() { return homesteadTris(homesteadNames("drawbridge")); }, acts: ["lower", "raise"], budget: 800,
    note: "Two stone towers with orange banners and a plank drawbridge on iron chains; lower swings the deck down flat to walk on, raise hauls it back up." },
  { key: "vellum", label: "Aunt Vellum, barn owl mapmaker", make: makeAuntVellum, get tris() { return homesteadTris(homesteadNames("vellum")); }, acts: ["talk", "nod", "give"], walk: true, budget: 5000,
    note: "Aunt Vellum the barn owl mapmaker: glasses, teal shawl, satchel and a rolled scroll she hands over in the give one-shot." }
];
/* <</EPIC homestead>> */
/* <<EPIC mere>> */
/* ======================= MERE: Mirrormere: the Sunken Belfry, the wetland kit, the Pondskater and Fennimore
   Every model here was fitted to Christopher's reference art (the H3 belfry sheet, the K4 wetland kit and the C5 and C6 sheets), sculpted dense (19,231,096 triangles for the group),
   painted from the art and baked onto these faceted game shapes and ONE shared atlas (nearest filtering).
   The atlas alpha is a glow mask (255 = none, 55 = full), raised by each material's uGlow.
   Built one model at a time (models/mere/<model>/), then packed together by tools/epic/pack.py.
   Needs: THREE, window.__TEX (keys mere_atlas, mere_mesh, mere_rig), tex(key). Everything faces +z, base at y = 0, 1 unit = 1 m.
   Pieces are named '<model>.<piece>'. Each make<Thing>() returns a THREE.Group with
   userData = { tris, pieces, parts, anim(root, t, moving, dt), play(name), setFlash(v), setFade(v), floor? }.
   userData.pose (set by the proof scripts) freezes a frame: { t, still, act, at, ... }.
   makeSunkenBelfry({ state: 'whole' | 'sunk' }): whole 12 m tall, base 4.6 x 3.5 m (pieces whole, bell on pivot rig.bell, wplant; one-shot ring; window glows); sunk: broken top, leaning 19 deg, lowest corner at y = 0, lake surface at y = rig.water = 1.58 m (pieces sunk, splant); no floor
   makeWillow(opts): 7.0 m tall willow, trunk foot at the origin; pieces tree (trunk, boughs, five crowns; fronds sway) and foot (2 bushes, 2 flowers, 2 rocks); no floor; no one-shots; opts { mat, fmat, sway }
   makeCattails(opts): 1.5 m tall cattail clump, foot centred at the origin; pieces reeds (10 leaves, 3 stems, 3 heads, 3 spikes, wind sway) and stones (5, still); the drawn pool is not included; no floor; no one-shots; opts { mat, sway }
   makeLilyPad(opts): 1 m round lily pad (6 cm thick, wedge notch to the front-left) with a pink water-lily (0.4 m tall); one still piece "pad", 40 triangles; floor { y: 0.06, r: 0.47 } (the flat pad top); no one-shots; opts { mat }
   makeMooringPost(): 1.5 m tall square post (0.57 m wide), foot centred at the origin, wide drawn face to +z; one still piece post (timber, two rope turns, trailing rope, knot, frayed tip; the rope runs off toward +x and a little -z, tip about 1.3 m out); no floor; no one-shots
   makeLogRaft(): five 0.56 m logs, 3.0 m long (along z, cut ends to +z) and 2.8 m across, bottoms at y = 0, centred on the origin; two cross-sticks with rope and four lashings; pieces raft (still) and pole (its own pivot at the foot: parts.pole, the level can lift it); floor = flat log tops { y 0.56, w 2.79, d 3.00 }; no one-shots
   makeBellBuoy(): 2.0 m from the float's bottom to the ring's top, y = 0 the waterline (0.15 m hangs below), float 1.45 m across; parts body (float, brackets, frame, ring) and bell (on a pivot at the ring's bottom bar), the whole buoy bobs; no floor; one-shot ring
   makeHeronStatue(): 2.5 m tall stone heron on a two-step plinth (lower step 0.99 x 0.75 m, 0.36 m high; upper step 0.73 x 0.67 m, 0.30 m high), base y = 0, centred on the lower step; pieces stone (one-sided) and leaves (leaves, stems, flowers; double-sided); static, no floor, no one-shots
   makeFrogStone(): 2.0 m tall to the eye tops, 2.71 m wide with the leaves, 1.81 m deep; pieces stone (frog and boulders) and plants (leaves and flower, two-sided, wind sway); no floor, no one-shots
   makeBoardwalk(opt): a 4.0 m long, 1.52 m wide plank deck (along z, ends flush at z = -2 / +2, so sections tile with origins 4 m apart), top 1.25 m above the stilt feet (y = 0), centred on x = 0; six stilts in three pairs with clamp blocks, bolts and stones; one still piece; floor = the flat deck top between the stilt caps { y 1.25, w 1.24, d 4.00 }; opt.sections = n builds n sections toward -z; no one-shots
   makePondskater(): 1.5 m across the feet, 1.85 m front to rear pads, 0.9 m tall; pieces body, eyel, eyer, thigh/shin/pad x 4 legs (fl fr rl rr, two-bone legs solved each frame, pads flat on y = 0 = the water); no floor; moving = skate glide; one-shots bump, hurt
   makeFennimore(): frog NPC, 2.7 m to the hat top; parts body (+ strap, buckle, buttons), head, hat, armL, armR, legL, legR, bag (creel), rod (on his back; in his right hand for cast and reel), line + bob (bobber and hook, hang from the rod tip); no floor; walk; one-shots cast, reel, talk
======================= */
let MERE_ATLAS = null, MERE_P = null, MERE_RIG = null;
function mereInit() {
  if (MERE_P) return;
  MERE_ATLAS = tex('mere_atlas', 1); MERE_ATLAS.wrapS = MERE_ATLAS.wrapT = THREE.ClampToEdgeWrapping;
  MERE_RIG = JSON.parse(window.__TEX.mere_rig); MERE_P = mereReadMesh();
}
function mereRig(model) { mereInit(); return MERE_RIG.models[model]; }
function mereReadMesh() {
  const T = window.__TEX, s = atob(T.mere_mesh.slice(T.mere_mesh.indexOf(',') + 1)), a = new Uint8Array(s.length);
  for (let i = 0; i < s.length; i++) a[i] = s.charCodeAt(i);
  const dv = new DataView(a.buffer), n = dv.getUint32(4, true), Q = MERE_RIG.posq, out = {}; let o = 8;
  for (let k = 0; k < n; k++) {
    const ln = dv.getUint16(o, true); o += 2; let name = ''; for (let i = 0; i < ln; i++) name += String.fromCharCode(a[o + i]); o += ln;
    const nv = dv.getUint32(o, true), nt = dv.getUint32(o + 4, true), fl = a[o + 8], fx = fl & 1, sw = fl & 2; o += 9;
    const pos = new Float32Array(nv * 3), uv = new Float32Array(nv * 2), idx = new Uint16Array(nt * 3);
    for (let i = 0; i < nv * 3; i++, o += 2) pos[i] = dv.getInt16(o, true) / Q;
    for (let i = 0; i < nv * 2; i++, o += 2) uv[i] = dv.getUint16(o, true) / 65535;
    for (let i = 0; i < nt * 3; i++, o += 2) idx[i] = dv.getUint16(o, true);
    const col = new Uint8Array(nv * 3).fill(255);
    if (fx) { for (let i = 0; i < nv; i++) col[i * 3] = col[i * 3 + 1] = col[i * 3 + 2] = a[o + i]; o += nv; }   // per-vertex brightness (additive light pieces)
    const g = new THREE.BufferGeometry();
    if (sw) { const w = new Float32Array(nv); for (let i = 0; i < nv; i++) w[i] = a[o + i] / 255; o += nv; g.setAttribute('sway', new THREE.BufferAttribute(w, 1)); }   // sway weight (tips 1, roots 0)
    g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
    g.setAttribute('color', new THREE.BufferAttribute(col, 3, true));   // also lets the viewer's "Show triangles" find these meshes
    g.setIndex(new THREE.BufferAttribute(idx, 1)); g.computeVertexNormals(); g.computeBoundingSphere();
    out[name] = { geo: g, tris: nt, pos, fx: !!fx };
  }
  return out;
}
const mereTris = names => { mereInit(); return names.reduce((s, n) => s + MERE_P[n].tris, 0); };
const mereNames = model => { mereInit(); return Object.keys(MERE_P).filter(n => n.startsWith(model + '.')); };
// Pip's baked look (art shading kept, uLit of the scene light, dithered fade) + hit flash + glow from the atlas alpha.
// opt.sway (metres): wind sway for pieces stored with a per-vertex sway weight (plants, cloth, ropes, like the trees);
// drive it with mat.userData.u.uTime.value = <group>T(root, t) in anim(); uSway scales it (0 = still).
function makeMereMat(opt = {}) {
  mereInit();
  const m = new THREE.MeshLambertMaterial({ map: MERE_ATLAS, flatShading: true, side: opt.side ?? THREE.FrontSide });
  m.userData.u = { uFade: { value: 1 }, uLit: { value: opt.lit ?? .3 }, uFlash: { value: 0 }, uGlow: { value: opt.glow ?? 0 }, uTint: { value: new THREE.Color(...(opt.tint || [.5, .3, .05])) },
    uTime: { value: 0 }, uSway: { value: opt.sway ?? 0 }, uSwayF: { value: opt.swayFreq ?? 1 } };
  m.onBeforeCompile = sh => {
    Object.assign(sh.uniforms, m.userData.u);
    if (opt.sway !== undefined) sh.vertexShader = sh.vertexShader
      .replace('#include <common>', `#include <common>
attribute float sway; uniform float uTime, uSway, uSwayF;`)
      .replace('#include <begin_vertex>', `#include <begin_vertex>
{ vec4 wo = modelMatrix * vec4(0., 0., 0., 1.); float ph = wo.x * .37 + wo.z * .53 + position.y * .4, k = sway * uSway, tt = uTime * uSwayF;
  transformed.x += k * (sin(tt * 1.15 + ph) + .33 * sin(tt * 2.3 + ph * 1.7 + 1.));
  transformed.z += k * .64 * sin(tt * .93 + ph * .8 + 2.);
  transformed.y -= k * .15 * (1. + sin(tt * 1.15 + ph)); }`);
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
  m.customProgramCacheKey = () => 'mereBake' + (opt.side === THREE.DoubleSide ? '2' : '') + (opt.sway !== undefined ? 's' : '');
  return bakeSit(m);
}
// additive light (flames, glints, water sheets): colour = atlas texel x per-vertex brightness x uAmt
function makeMereFxMat(amt = 1) {
  mereInit();
  const m = new THREE.MeshBasicMaterial({ map: MERE_ATLAS, vertexColors: true, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide, fog: false });
  m.userData.u = { uFade: { value: 1 }, uAmt: { value: amt } };
  m.onBeforeCompile = sh => {
    Object.assign(sh.uniforms, m.userData.u);
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', '#include <common>\nuniform float uFade, uAmt;')
      .replace('#include <opaque_fragment>', 'outgoingLight *= uAmt * uFade; diffuseColor.a = 1.;\n#include <opaque_fragment>');
  };
  m.customProgramCacheKey = () => 'mereFx';
  return m;
}
// a mesh for one baked piece ('<model>.<piece>'); the geometry is shared, so clone it first if you will edit its vertices
function mereMesh(name, mat) { mereInit(); const p = MERE_P[name]; if (!p) throw new Error('mere: no piece ' + name); return new THREE.Mesh(p.geo, mat); }
// a pivot group at a rig point, holding one piece re-centred on that point (so rotating the group turns the piece about the pivot)
function merePivot(name, mat, at) {
  const g = new THREE.Group(); g.position.set(at[0], at[1], at[2]); const m = mereMesh(name, mat); m.position.set(-at[0], -at[1], -at[2]); g.add(m); g.userData.mesh = m; return g;
}
function mereCommon(root, mats, fx = []) {
  Object.assign(root.userData, {
    setFade: v => { for (const m of mats.concat(fx)) m.userData.u.uFade.value = v; },
    setFlash: v => { for (const m of mats) m.userData.u.uFlash.value = Math.max(0, Math.min(1, v)); } });
}
// one-shots: play(name) calls mereStart(root, name); anim() calls mereAct(root, dt, { name: seconds, ... }) which returns
// { name, at } (seconds since the one-shot started) or null when idle. A frozen pose { act, at } overrides it for the proof frames.
function mereStart(root, name) { root.userData.act = name; root.userData.actT = 0; }
function mereAct(root, dt, len) {
  const u = root.userData, Q = u.pose;
  if (Q) return Q.act ? { name: Q.act, at: Q.at ?? 0 } : null;
  if (!u.act) return null;
  u.actT = (u.actT || 0) + (dt || 0);
  if (u.actT >= (len[u.act] ?? 1)) { u.act = null; u.actT = 0; return null; }
  return { name: u.act, at: u.actT };
}
// the clock a model should use: the frozen pose time if any, else the scene time
const mereT = (root, t) => { const Q = root.userData.pose; return Q && Q.t !== undefined ? Q.t : t; };

/* ---------------- The sunken belfry ---------------- */
// The Sunken Belfry (H3 sheet), two states from one make function: makeSunkenBelfry({ state: 'whole' | 'sunk' }) -> THREE.Group.
// Base y = 0, faces +z (the door and the round window), 1 unit = 1 m, the tower's base centred on the origin. Both states are the same
// tower (same plinth, shaft, ledge, door and window), so the whole one can be shown upside down as the lake's reflection.
//  whole: 12 m to the finial; pieces whole (still body), bell (bronze bell, clapper and hanger on a pivot at rig.bell: it stirs in the
//         wind and play('ring') swings it hard, dying away over 3 s), wplant (vines, hibiscus, grass: double-sided, sway).
//         The round window glows warm (atlas alpha). No floor.
//  sunk:  the belfry broken down to ragged stone courses, no roof and no bell, the tower turned and leaning over (rig.leanDeg) and
//         lifted so its lowest corner rests on y = 0 (the lake bed); four rocks stand round it. The lake is NOT part of the model:
//         put the water surface at y = rig.water of the model (userData.water). Pieces sunk, splant.
// userData.pose (proof frames): { t, still, act, at }.
const mereBelfryActs = { ring: 3.2 };
function makeSunkenBelfry(opt = {}) {
  mereInit();
  const state = opt.state === 'sunk' ? 'sunk' : 'whole', whole = state === 'whole';
  const R = mereRig('belfry'), root = new THREE.Group();
  const mat = makeMereMat({ glow: whole ? .75 : 0, tint: [.55, .32, .04] });
  const pmat = makeMereMat({ side: THREE.DoubleSide, sway: .06 });
  root.add(mereMesh('belfry.' + state, mat));
  root.add(mereMesh('belfry.' + (whole ? 'wplant' : 'splant'), pmat));
  const parts = {};
  if (whole) { parts.bell = merePivot('belfry.bell', mat, R.bell); root.add(parts.bell); }
  const mine = whole ? ['whole', 'bell', 'wplant'] : ['sunk', 'splant'];
  const names = mereNames('belfry').filter(n => mine.includes(n.split('.')[1]));
  root.userData = {
    tris: mereTris(names), pieces: names.length, parts, state, mat, pmat, water: whole ? 0 : R.water,
    anim: mereBelfryAnim,
    play(name) { if (name === 'ring' && root.userData.state === 'whole') mereStart(root, name); }
  };
  mereCommon(root, [mat, pmat]);
  mereBelfryAnim(root, 0, false, 0);
  return root;
}
function mereBelfryAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, tt = mereT(root, t), still = !!(Q && Q.still);
  u.pmat.userData.u.uTime.value = still ? 0 : tt; u.pmat.userData.u.uSway.value = still ? 0 : .06;
  if (u.state !== 'whole') return;
  u.mat.userData.u.uGlow.value = still ? .75 : .7 + .05 * Math.sin(tt * 1.3) + .02 * Math.sin(tt * 4.1 + 1);
  // the bell: stirs a little in the wind; 'ring' swings it side to side (about the axle, along z), dying away
  let a = still ? 0 : .03 * Math.sin(tt * 1.1) + .012 * Math.sin(tt * 2.7 + 1);
  const A = mereAct(root, dt, mereBelfryActs);
  if (A && A.name === 'ring') { const s = A.at, k = Math.min(1, s / .25); a += .42 * k * Math.exp(-s * .85) * Math.sin(s * 4.4); }
  u.parts.bell.rotation.z = a;
}

/* ---------------- Weeping willow ---------------- */
// Weeping willow (K4 wetland kit, top row left): a 7 m willow - a twisted, leaning seven-sided trunk with a lobed root foot and five
// boughs, five drooping crowns (each a low dome cap with a curtain of saw-tipped hanging frond strips, the front ones with a darker
// inner curtain) and, at its foot, two leafy bushes, two pink flowers (placed once, as drawn) and two rocks.
// Pieces: tree (trunk, boughs and crowns; every crown vertex carries a sway weight, 0 at the crown top .. 1 at the frond tips; the
// trunk and boughs never move) and foot (bushes, flowers, rocks; still).
// Moves: the hanging fronds sway in the wind (the material's opt.sway; phase from the tree's world position, so a row of willows never
// sways in step). No one-shots. Frozen frames: userData.pose = { t, still }.
// opts: { mat, fmat } share materials between many willows (call anim for one of them per frame), { sway } scales the sway.
// userData.trunkR (trunk radius at chest height, for collision), userData.foot = { r } (root foot), userData.canopy = { y0, y1, r }.
function makeWillow(opts = {}) {
  mereInit();
  const R = mereRig('willow'), sw = MERE_WILLOW_SWAY * (opts.sway ?? 1);
  const mat = opts.mat || makeMereMat({ lit: .3, sway: sw, swayFreq: .7, side: THREE.DoubleSide }), fmat = opts.fmat || makeMereMat({ lit: .3, side: THREE.DoubleSide });
  const root = new THREE.Group(), tree = mereMesh('willow.tree', mat), foot = mereMesh('willow.foot', fmat);
  root.add(tree, foot);
  const names = mereNames('willow');
  root.userData = {
    parts: { tree, foot }, mat, fmat, sway: sw, tris: mereTris(names), pieces: names.length,
    trunkR: R.trunkR, foot: { r: R.footR }, canopy: R.canopy,
    anim: mereWillowAnim, play() {}
  };
  mereCommon(root, [mat, fmat]);
  mereWillowAnim(root, 0, false, 0);
  return root;
}
const MERE_WILLOW_SWAY = .22;          // metres of sway at a frond tip
function mereWillowAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, still = !!(Q && Q.still), tt = mereT(root, t);
  u.mat.userData.u.uTime.value = tt; u.mat.userData.u.uSway.value = still ? 0 : u.sway;
}

/* ---------------- Cattail reeds ---------------- */
// Cattail reeds (K4 wetland kit, top row, middle): a 1.5 m clump of ten flat-faceted green-yellow leaves fanning out from the foot,
// three cattails (thin stem, 5-sided orange-brown faceted head, pale spike on top) and five grey stones at the foot.
// The small blue pool drawn at the foot is not part of the model (set it in the scene if wanted). 100 triangles, one 128 tile.
// Pieces: reeds (leaves, stems, heads, spikes; every vertex carries a sway weight, 0 at the foot .. 1 at a leaf tip / the heads),
//         stones (still).
// Moves: wind sway (the material's opt.sway; phase from the clump's world position so a reed bed never sways in step).
// No one-shots. Frozen frames: userData.pose = { t, still }.
// opts: { mat } shares one material between many clumps (call anim for one of them per frame), { sway } scales the sway.
// userData.r = clump radius (for spacing), userData.h = height.
function makeCattails(opts = {}) {
  mereInit();
  const R = mereRig('cattails'), sw = mereCattailsSway * (opts.sway ?? 1);
  const mat = opts.mat || makeMereMat({ lit: .3, sway: sw, swayFreq: 1.2, side: THREE.DoubleSide });
  const root = new THREE.Group(), reeds = mereMesh('cattails.reeds', mat), stones = mereMesh('cattails.stones', mat);
  root.add(reeds, stones);
  const names = mereNames('cattails');
  root.userData = {
    parts: { reeds, stones }, mat, sway: sw, tris: mereTris(names), pieces: names.length,
    r: R.r, h: R.h,
    anim: mereCattailsAnim, play() {}
  };
  mereCommon(root, [mat]);
  mereCattailsAnim(root, 0, false, 0);
  return root;
}
const mereCattailsSway = .07;                // metres of sway at a leaf tip / cattail head
function mereCattailsAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, still = !!(Q && Q.still), tt = mereT(root, t);
  u.mat.userData.u.uTime.value = tt; u.mat.userData.u.uSway.value = still ? 0 : u.sway;
}

/* ---------------- Lily pad with flower ---------------- */
// Lily pad with flower (K4 wetland kit, top row, right): a 1 m round faceted pad, 6 cm thick, with a wedge notch opening to the
// front-left, and a pink water-lily standing a little behind and right of the pad's middle (six broad outer petals, five upright
// inner petals, a yellow stamen crown). Used many times: one still piece, 40 triangles, one 128 tile.
// Floor: the flat pad top (userData.floor = { y, r }, a circle round the pad centre; the flower stands in it).
// No moves, no one-shots (nothing to freeze: userData.pose is accepted and ignored).
// opts: { mat } shares one material between many pads.
// userData.r = pad radius (for spacing), userData.h = height to the tallest petal tip, userData.flower = [x, z] of the flower centre.
function makeLilyPad(opts = {}) {
  mereInit();
  const R = mereRig('lilypad');
  const mat = opts.mat || makeMereMat({ lit: .3, side: THREE.DoubleSide });   // the petals are single two-sided triangles
  const root = new THREE.Group(), pad = mereMesh('lilypad.pad', mat);
  root.add(pad);
  const names = mereNames('lilypad');
  root.userData = {
    parts: { pad }, mat, tris: mereTris(names), pieces: names.length,
    r: R.r, h: R.h, flower: R.flower,
    floor: { y: R.floor.y, r: R.floor.r },
    anim: mereLilyPadAnim, play() {}
  };
  mereCommon(root, [mat]);
  return root;
}
function mereLilyPadAnim(root, t, moving, dt) {}

/* ---------------- Mooring post ---------------- */
// Mooring post (K4 wetland kit, middle row, left): a square 1.5 m timber post with a mossy top and a mossy, pebbled foot, two turns
// of rope round its middle and the loose end hanging down its right side and lying along the ground to a knot and a frayed tip.
// 117 triangles, one 128 tile. One still piece: post (post, coil, trail, knot, fray). No moves, no one-shots, no floor.
// The rope's loose end trails off toward +x and a little back (-z); its tip lies about 1.3 m from the post's centre.
// Frozen frames: userData.pose = { t, still } (nothing moves). userData.r = footprint radius incl. the trailing rope, userData.h = height.
function makeMooringPost() {
  mereInit();
  const R = mereRig('mooring'), mat = makeMereMat({ lit: .3 });
  const root = new THREE.Group(), post = mereMesh('mooring.post', mat);
  root.add(post);
  const names = mereNames('mooring');
  root.userData = {
    parts: { post }, mat, tris: mereTris(names), pieces: names.length, r: R.r, h: R.h,
    anim: mereMooringAnim, play() {}
  };
  mereCommon(root, [mat]);
  mereMooringAnim(root, 0, false, 0);
  return root;
}
function mereMooringAnim(root, t, moving, dt) {
  const u = root.userData; u.mat.userData.u.uTime.value = mereT(root, t);
}

/* ---------------- Log raft with pole ---------------- */
// Log raft with pole (K4 wetland kit, middle row, middle): five 8-sided logs side by side with cut, ringed ends to the front (+z),
// two square cross-sticks near the ends, each with a rope lying along it and a rope lashing round the outer log at both ends, and a
// punting pole whose foot rests on the deck at the front right, leaning straight back over the raft.
// 260 triangles, one 256 tile. Pieces: raft (still) and pole (its own piece on a pivot at its foot: userData.parts.pole; the level
// can lift or turn it: set userData.poleLift (metres up) or move / turn parts.pole itself, or hide it).
// Floor: the flat log tops, userData.floor = { y, w, d }.
// The cross-sticks, ropes and lashings stand a little above the floor (up to about 0.2 m); there are no one-shots.
// Frozen frames: userData.pose = { t, still, lift } (lift = pole raised that many metres; nothing moves on its own).
function makeLogRaft() {
  mereInit();
  const R = mereRig('raft'), mat = makeMereMat({ lit: .3 });
  const root = new THREE.Group(), body = mereMesh('raft.raft', mat), pole = merePivot('raft.pole', mat, R.poleFoot);
  root.add(body, pole);
  const names = mereNames('raft');
  root.userData = {
    parts: { body, pole }, mat, tris: mereTris(names), pieces: names.length,
    floor: { y: R.floor.y, w: R.floor.w, d: R.floor.d }, poleFoot: R.poleFoot, poleTip: R.poleTip, poleHalf: R.poleHalf,
    anim: mereRaftAnim, play() {}
  };
  mereCommon(root, [mat]);
  mereRaftAnim(root, 0, false, 0);
  return root;
}
function mereRaftAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, lift = Q && Q.lift !== undefined ? Q.lift : u.poleLift;
  u.mat.userData.u.uTime.value = mereT(root, t);
  if (lift !== undefined) u.parts.pole.position.y = u.poleFoot[1] + lift;
}

/* ---------------- Bell buoy ---------------- */
// Bell buoy (K4 wetland kit, middle row, right): a 12-sided float painted in red and cream stripes with moss round its foot, two
// brass brackets on its top holding a square bent frame up to a ring, and a brass bell hanging from the ring on its link.
// y = 0 is the waterline: about 0.15 m of the float hangs below it. 2.0 m from the float's bottom to the ring's top.
// Pieces: body (float, brackets, frame, ring) and bell (link + bell + clapper, on a pivot at the ring's bottom bar, mereRig('buoy').pivot).
// Moves: the whole buoy bobs gently and rocks a little (an inner group, so the game can still place the root); the bell sways a touch
// with the rocking. play('ring') swings the bell hard front-to-back (about x, clear of the frame posts) and lets it settle.
// Frozen frames: userData.pose = { t, still, act, at }. No floor.
const MERE_BUOY_ACTS = { ring: 3.2 };
function makeBellBuoy() {
  mereInit();
  const R = mereRig('buoy'), mat = makeMereMat({ lit: .3 });
  const root = new THREE.Group(), bob = new THREE.Group(), body = mereMesh('buoy.body', mat), bell = merePivot('buoy.bell', mat, R.pivot);
  bob.add(body, bell); root.add(bob);
  const names = mereNames('buoy');
  root.userData = {
    parts: { bob, body, bell }, mat, tris: mereTris(names), pieces: names.length, below: R.below, r: R.r,
    anim: mereBuoyAnim, play(name) { if (MERE_BUOY_ACTS[name]) mereStart(root, name); }
  };
  mereCommon(root, [mat]);
  mereBuoyAnim(root, 0, false, 0);
  return root;
}
function mereBuoyAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, still = !!(Q && Q.still), tt = mereT(root, t), sw = still ? 0 : 1;
  const A = mereAct(root, dt, MERE_BUOY_ACTS);
  // gentle bob (about 4 cm) and rock (about 2 degrees), on slow waves that never quite repeat
  const ry = .04 * Math.sin(tt * 1.3) + .015 * Math.sin(tt * 2.1 + 1.0);
  const rx = .035 * Math.sin(tt * 1.1 + .4), rz = .03 * Math.sin(tt * .9 + 2.0);
  u.parts.bob.position.y = ry * sw; u.parts.bob.rotation.set(rx * sw, 0, rz * sw);
  // the bell lags the rocking a little
  let bx = -.6 * rx * sw + .04 * Math.sin(tt * 2.4) * sw, bz = -.4 * rz * sw;
  if (A && A.name === 'ring') {
    // a hard swing to the front (up to ~55 degrees) that dies away over three seconds, with a small shiver across
    const a = A.at, k = Math.min(1, a / .08), e = Math.exp(-a * 1.3);
    bx += .95 * k * e * Math.sin(a * 5.2 + .2);
    bz += .06 * Math.sin(a * 11) * Math.exp(-a * 2.5);
  }
  u.parts.bell.rotation.set(bx, 0, bz);
  u.mat.userData.u.uTime.value = tt;
}

/* ---------------- Heron statue ---------------- */
// Heron statue (K4 wetland kit, bottom row, left): a carved stone heron standing on a two-step stone plinth, with leaf clumps and
// three pink flowers at the plinth's foot (placed once). 2.5 m from the plinth's bottom to the top of the head; the plinth's wide drawn
// face looks to +z and the heron faces along the camera's right in the drawing (beak toward +x / -z).
// 390 triangles, one 256 tile. Pieces: stone (plinth + heron, one-sided) and leaves (leaves, stems, flowers, double-sided).
// Static: nothing moves and there are no one-shots. No floor (the lower step's ledge is too narrow to stand on).
// Frozen frames: userData.pose = { t, still } (nothing changes).
function makeHeronStatue() {
  mereInit();
  const mat = makeMereMat({ lit: .3 }), leafMat = makeMereMat({ lit: .3, side: THREE.DoubleSide });
  const root = new THREE.Group(), stone = mereMesh('heron.stone', mat), leaves = mereMesh('heron.leaves', leafMat);
  root.add(stone, leaves);
  const names = mereNames('heron');
  root.userData = {
    parts: { stone, leaves }, mat, tris: mereTris(names), pieces: names.length,
    anim: mereHeronAnim, play() {}
  };
  mereCommon(root, [mat, leafMat]);
  mereHeronAnim(root, 0, false, 0);
  return root;
}
function mereHeronAnim(root, t, moving, dt) {
  root.userData.mat.userData.u.uTime.value = mereT(root, t);
}

/* ---------------- Frog standing stone ---------------- */
// Frog standing stone (K4 wetland kit, bottom row, middle): a 2 m carved stone frog sitting up, big round eyes on top of a wide
// head with a carved smile, thick front legs and toed feet, mossy all over (moss painted from the art), two boulders at its feet
// and a dark one behind on the right, green leaves on both sides and one pink hibiscus flower at its left foot.
// Pieces: stone (frog and boulders, still) and plants (leaves and flower: two-sided cards with a gentle wind sway, 0 at the leaf
// bases .. 1 at the tips). No one-shots, no floor. Frozen frames: userData.pose = { t, still }.
// userData.r = footprint radius, userData.h = height.
const mereFrogStoneSway = .035;              // metres of sway at a leaf tip
function makeFrogStone() {
  mereInit();
  const R = mereRig('frogstone');
  const mat = makeMereMat({ lit: .3 }), pmat = makeMereMat({ lit: .3, sway: mereFrogStoneSway, swayFreq: 1.1, side: THREE.DoubleSide });
  const root = new THREE.Group(), stone = mereMesh('frogstone.stone', mat), plants = mereMesh('frogstone.plants', pmat);
  root.add(stone, plants);
  const names = mereNames('frogstone');
  root.userData = {
    parts: { stone, plants }, mat, pmat, tris: mereTris(names), pieces: names.length, r: R.r, h: R.h,
    anim: mereFrogStoneAnim, play() {}
  };
  mereCommon(root, [mat, pmat]);
  mereFrogStoneAnim(root, 0, false, 0);
  return root;
}
function mereFrogStoneAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, still = !!(Q && Q.still), tt = mereT(root, t);
  u.mat.userData.u.uTime.value = tt; u.pmat.userData.u.uTime.value = tt; u.pmat.userData.u.uSway.value = still ? 0 : mereFrogStoneSway;
}

/* ---------------- Boardwalk on stilts ---------------- */
// Boardwalk on stilts (K4 wetland kit, bottom row, right): one 4 m section of flat plank deck on six square stilts in three pairs
// (one each side, standing up through the deck's edge to a cap above it), each stilt with a bolted clamp block on its outer face at
// the deck's edge and pale stones stuck to its mossy foot.
// makeBoardwalk(opt) -> THREE.Group; base y = 0 (stilt feet), the deck runs along z from -2 to +2 m (ends flush, so sections tile end to
// end with their origins 4 m apart along z; the drawn near end is +z), centred on x = 0. 192 triangles per section, one 256 tile.
// opt.sections = n (default 1) builds n sections in a row toward -z (section k's origin at z = -4k); the floor then covers them all.
// Floor: the flat deck top, userData.floor = { y, w, d } (d and the centre z grow with sections: floor.z is the run's centre).
// Nothing moves; there are no one-shots.
function makeBoardwalk(opt = {}) {
  mereInit();
  const R = mereRig('boardwalk'), mat = makeMereMat({ lit: .3 });
  const root = new THREE.Group(), body = mereMesh('boardwalk.walk', mat), n = Math.max(1, opt.sections | 0 || 1), more = [];
  root.add(body);
  for (let k = 1; k < n; k++) { const b = mereMesh('boardwalk.walk', mat); b.position.z = -R.len * k; root.add(b); more.push(b); }
  const names = mereNames('boardwalk');
  root.userData = {
    parts: { body }, mat, more, tris: mereTris(names) * n, pieces: names.length, len: R.len, sections: n,
    floor: { y: R.floor.y, w: R.floor.w, d: R.floor.d * n, z: -R.len * (n - 1) / 2 }, ends: [-R.len / 2 - R.len * (n - 1), R.len / 2],
    stilts: R.stilts, anim: mereBoardwalkAnim, play() {}
  };
  mereCommon(root, [mat]);
  return root;
}
function mereBoardwalkAnim(root, t, moving, dt) {
  root.userData.mat.userData.u.uTime.value = mereT(root, t);
}

/* ---------------- Pondskater, water strider (foe) ---------------- */
// Pondskater, a teal water strider (foe). makePondskater() -> THREE.Group; feet on y = 0 (the level puts that on the water surface),
// faces +z, the skater's own left = +x, 1 unit = 1 m. It is 1.5 m across the feet (left to right), 1.85 m from the front pads to the
// rear pads and 0.9 m tall. Pieces: body (shell, head, crest, cream belly), eyel / eyer, and per leg (fl, fr, rl, rr) thigh, shin and a
// flat foot pad. The legs are solved every frame (two bones, a real knee): the hip rides on the body, the pad stays flat on the water.
// moving = true: skate glide (the rear pair, then the front pair push back together; the body surges and glides between pushes).
// One-shots: play('bump') (a lunge forward that snaps the beak down, 0.8 s), play('hurt') (a jolt back with squinting eyes, 0.55 s);
// setFlash(v) for the hit flash. userData.pose (proof frames): { t, still, moving, act, at, flash }.
const merePondskaterActs = { bump: .8, hurt: .55 };
const merePondskaterLegs = ['fl', 'fr', 'rl', 'rr'];
const merePondskaterTmp = { h: new THREE.Vector3(), t: new THREE.Vector3(), k: new THREE.Vector3(), d: new THREE.Vector3(), b: new THREE.Vector3(),
  q: new THREE.Quaternion() };
function makePondskater() {
  mereInit();
  const R = mereRig('pondskater'), mat = makeMereMat({ lit: .3 }), root = new THREE.Group();
  const V = a => new THREE.Vector3(a[0], a[1], a[2]);
  const body = merePivot('pondskater.body', mat, R.body); root.add(body);
  const parts = { body }, legs = [];
  for (const s of ['l', 'r']) {      // eyes ride on the body (their pivot is the ball's centre)
    const e = merePivot('pondskater.eye' + s, mat, R.eye[s]); e.position.sub(body.position); body.add(e); parts['eye' + s] = e;
  }
  for (const n of merePondskaterLegs) {
    const L = R.legs[n], H = V(L.h), K = V(L.k), F = V(L.f), T = V(L.t);
    const thigh = merePivot('pondskater.thigh' + n, mat, L.h), shin = merePivot('pondskater.shin' + n, mat, L.k), pad = merePivot('pondskater.pad' + n, mat, L.f);
    root.add(thigh, shin, pad); parts['thigh' + n] = thigh; parts['shin' + n] = shin; parts['pad' + n] = pad;
    const a1 = K.clone().sub(H), a2 = T.clone().sub(K), dHT = T.clone().sub(H);
    // the knee bends toward this side of the hip-to-pad line (as sculpted)
    const bend = a1.clone().sub(dHT.clone().multiplyScalar(a1.dot(dHT) / dHT.lengthSq())).normalize();
    legs.push({ n, H, K, F, T, l1: a1.length(), l2: a2.length(), u1: a1.normalize(), u2: a2.normalize(), bend, thigh, shin, pad,
      hip: H.clone().sub(body.position), front: n[0] === 'f', sx: n[1] === 'l' ? 1 : -1 });
  }
  const names = mereNames('pondskater');
  root.userData = { tris: mereTris(names), pieces: names.length, parts, legs, mat, blend: 0, walkT: 0, rest: body.position.clone(), m4: new THREE.Matrix4(),
    anim: merePondskaterAnim, play: name => { if (merePondskaterActs[name]) mereStart(root, name); } };
  mereCommon(root, [mat]);
  merePondskaterAnim(root, 0, false, 0);
  return root;
}
function merePondskaterAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, tt = mereT(root, t), still = !!(Q && Q.still), P = u.parts, B = P.body, X = merePondskaterTmp;
  const A = mereAct(root, dt, merePondskaterActs), act = A ? A.name : null, at = A ? A.at : 0;
  const sm = x => { x = Math.min(1, Math.max(0, x)); return x * x * (3 - 2 * x); };
  if (Q && Q.flash !== undefined) u.mat.userData.u.uFlash.value = Q.flash;      // proof frames only: the hit flash
  // glide cycle (1.2 s): the rear pair pushes over its first 35 %, the front pair from 50 % to 85 %; each push slides both pads of the
  // pair 0.24 m back over the water, the recovery slides them forward again; the body surges forward a little on each push
  const PER = 1.2;
  if (Q) { u.blend = Q.moving ? 1 : 0; u.walkT = (Q.walk ?? tt) / PER; }
  else { u.blend += ((moving ? 1 : 0) - u.blend) * Math.min(1, (dt || 0) * 5); u.walkT += (dt || 0) / PER * u.blend; }
  const k = u.blend, ph = u.walkT - Math.floor(u.walkT), idle = still ? 0 : 1 - k;
  const stroke = (p0) => { const p = ((ph - p0) % 1 + 1) % 1; return p < .35 ? -.5 + sm(p / .35) : .5 - sm((p - .35) / .65); };   // pad offset -.5 .. .5 (fraction of the stroke)
  const push = p0 => { const p = ((ph - p0) % 1 + 1) % 1; return p < .35 ? Math.sin(Math.PI * p / .35) : 0; };
  const surge = (push(0) + push(.5)) * .045 * k;
  // body channels (metres, radians)
  let bz = surge + .02 * k, by = (still ? 0 : Math.sin(tt * 1.9) * .012 * idle) - (push(0) + push(.5)) * .02 * k, rx = .05 * k - (push(.5) - push(0)) * .03 * k, ry = 0, rz = 0;
  let eyeS = 1, slideF = 0, slideR = 0;
  if (act === 'bump') {           // crouch back a little, then lunge forward and stab the beak down, then settle
    const s = at / merePondskaterActs.bump;
    const wind = sm(s / .25) * (1 - sm((s - .25) / .12)), lunge = sm((s - .25) / .15) * (1 - sm((s - .6) / .4));
    bz += -.06 * wind + .26 * lunge; by += .03 * wind - .1 * lunge; rx += -.08 * wind + .32 * lunge;
    slideR = .14 * lunge; slideF = .06 * lunge;     // the pads slide along the water a little so the legs keep their reach
  } else if (act === 'hurt') {    // knocked back and up, tipped tail-down, eyes squint, then settles
    const s = at / merePondskaterActs.hurt, j = Math.sin(Math.PI * Math.min(1, s / .6)) * (1 - .4 * s);
    bz -= .1 * j; by += .06 * j; rx -= .22 * j; rz = Math.sin(s * Math.PI * 3) * .08 * (1 - s); eyeS = 1 - .35 * j; slideR = -.05 * j; slideF = -.08 * j;
  }
  if (!still) ry += Math.sin(tt * .7) * .05 * idle;
  B.position.set(u.rest.x, u.rest.y + by, u.rest.z + bz); B.rotation.set(rx, ry, rz); u.m4.makeRotationFromEuler(B.rotation);
  for (const s of ['l', 'r']) { const e = P['eye' + s]; e.scale.set(1, eyeS, 1); e.rotation.set(0, still ? 0 : Math.sin(tt * 1.1 + (s === 'l' ? 0 : 1.7)) * .25 * idle, 0); }
  for (const L of u.legs) {
    // the pad: rest spot + the glide stroke + one-shot slides, always flat on the water (y = 0)
    const off = (L.front ? stroke(.5) : stroke(0)) * .24 * k + (L.front ? slideF : slideR);
    const tw = still ? 0 : Math.sin(tt * 1.3 + (L.front ? 0 : 2) + L.sx) * .008 * idle;      // a faint idle shuffle
    X.t.set(L.T.x + tw, L.T.y, L.T.z + off);
    // the hip rides on the body
    X.h.copy(L.hip).applyMatrix4(u.m4).add(B.position);
    X.d.copy(X.t).sub(X.h); let d = X.d.length(); const reach = (L.l1 + L.l2) * .985;
    if (d > reach) { X.t.sub(X.h); X.t.y = 0; const hy = L.T.y - X.h.y; const flat = Math.sqrt(Math.max(1e-6, reach * reach - hy * hy)); X.t.setLength(flat); X.t.add(X.h); X.t.y = L.T.y; X.d.copy(X.t).sub(X.h); d = X.d.length(); }
    d = Math.max(d, Math.abs(L.l1 - L.l2) + 1e-3);
    const dir = X.d.clone().normalize(), a = (L.l1 * L.l1 - L.l2 * L.l2 + d * d) / (2 * d), hh = Math.sqrt(Math.max(0, L.l1 * L.l1 - a * a));
    X.b.copy(L.bend).sub(dir.clone().multiplyScalar(L.bend.dot(dir))).normalize();
    X.k.copy(X.h).addScaledVector(dir, a).addScaledVector(X.b, hh);
    L.thigh.position.copy(X.h); L.thigh.quaternion.setFromUnitVectors(L.u1, X.d.copy(X.k).sub(X.h).normalize());
    L.shin.position.copy(X.k); L.shin.quaternion.setFromUnitVectors(L.u2, X.d.copy(X.t).sub(X.k).normalize());
    L.pad.position.set(L.F.x + (X.t.x - L.T.x), 0, L.F.z + (X.t.z - L.T.z));
  }
}

/* ---------------- Fennimore, frog fisherman ---------------- */
// Fennimore, the frog fisherman (NPC). Pieces: body (torso + patched vest, cross-body strap, brass buckle and buttons), head, hat (yellow
// rain hat + band), arml / armr, legl / legr (three-toed feet), bag (woven creel basket + brass stud), rod (fishing rod with cord wraps and
// a brass butt cap: on his back at rest, in his right hand for cast and reel), line (one thin strand) and bob (red-and-white bobber + hook)
// hanging from the rod's top wrap. Pivots come from mereRig('fennimore').pivots.
// Moves: idle (breathing, slow head turn, the bobber swings a little), walk (moving = true: a frog waddle, the hat, basket and bobber
// bounce), one-shots play('cast' | 'reel' | 'talk'). Frozen frames: userData.pose = { t, still, act, at, moving }.
const MERE_FENNIMORE_ACTS = { cast: 3.6, reel: 3.4, talk: 2.6 };
const mereFennimoreE = s => { s = Math.min(1, Math.max(0, s)); return s * s * (3 - 2 * s); };
// envelope: 0 -> 1 over `a` seconds, holds, 1 -> 0 over the last `b` seconds of `len`
const mereFennimoreEnv = (at, len, a, b) => mereFennimoreE(at / a) * mereFennimoreE((len - at) / b);
const mereFennimoreLerp = (k, pts) => {      // piecewise-smooth keyframes [[time, value], ...]
  if (k <= pts[0][0]) return pts[0][1];
  for (let i = 1; i < pts.length; i++) if (k <= pts[i][0]) { const [t0, a] = pts[i - 1], [t1, b] = pts[i]; return a + (b - a) * mereFennimoreE((k - t0) / (t1 - t0)); }
  return pts[pts.length - 1][1];
};
const mereFennimoreTmp = { a: new THREE.Vector3(), b: new THREE.Vector3(), d: new THREE.Vector3(), h: new THREE.Vector3(), g: new THREE.Vector3(), q: new THREE.Quaternion(),
  dn: new THREE.Vector3(0, -1, 0), id: new THREE.Quaternion() };
function makeFennimore() {
  mereInit();
  const R = mereRig('fennimore'), PV = R.pivots, mat = makeMereMat({ lit: .3 });
  const root = new THREE.Group(), rig = new THREE.Group(); root.add(rig);
  const piv = (piece, key, parent) => {
    const g = merePivot('fennimore.' + piece, mat, PV[key]);
    if (parent) { const p = PV[parent.userData.key]; g.position.set(PV[key][0] - p[0], PV[key][1] - p[1], PV[key][2] - p[2]); }
    g.userData.key = key; g.userData.rest = g.position.clone(); (parent || rig).add(g); return g;
  };
  const body = piv('body', 'body'), legL = piv('legl', 'legL'), legR = piv('legr', 'legR');
  const head = piv('head', 'head', body), hat = piv('hat', 'hat', head), armL = piv('arml', 'armL', body), armR = piv('armr', 'armR', body);
  const bag = piv('bag', 'bag', body), rod = piv('rod', 'rod', body), line = piv('line', 'line', body), bob = piv('bob', 'bob', body);
  const V3 = (a, b) => new THREE.Vector3(a[0] - b[0], a[1] - b[1], a[2] - b[2]), dir = (x, y, z) => new THREE.Vector3(x, y, z).normalize();
  const rodDir = V3(R.rodT, R.rodB).normalize(), held = d => new THREE.Quaternion().setFromUnitVectors(rodDir, d);
  const geo = {
    tip: V3(R.lineAt, PV.rod),                // where the line leaves the rod, in the rod's own frame
    lineLen: R.lineAt[1] - R.bobTop[1],       // the line's length as sculpted (rest)
    hand: V3(R.handR, PV.armR),               // right palm, in the right arm's frame (the rod's grip goes here)
    qUp: held(dir(-.15, .8, -.58)), qFwd: held(dir(-.05, .42, .9)), qReel: held(dir(-.05, .55, .83)),
    land: new THREE.Vector3(-.3, -.5, 3.4)    // where the cast bobber lands (body frame: about 5 cm above the ground, 3.4 m ahead)
  };
  const parts = { body, head, hat, armL, armR, legL, legR, bag, rod, line, bob };
  const names = mereNames('fennimore');
  root.userData = {
    parts, rig, mat, geo, tris: mereTris(names), pieces: names.length,
    blend: 0, walkT: 0, swing: 0, swingV: 0, hatY: 0, hatV: 0,
    anim: mereFennimoreAnim, play(name) { if (MERE_FENNIMORE_ACTS[name]) mereStart(root, name); }
  };
  mereCommon(root, [mat]);
  mereFennimoreAnim(root, 0, false, 0);
  return root;
}
function mereFennimoreAnim(root, t, moving, dt) {
  const u = root.userData, P = u.parts, G = u.geo, Q = u.pose, still = !!(Q && Q.still), tt = mereT(root, t), T = mereFennimoreTmp;
  if (Q) moving = !!Q.moving;
  const k = Q ? (moving ? 1 : 0) : (u.blend = THREE.MathUtils.lerp(u.blend, moving ? 1 : 0, Math.min(1, (dt || 0) * 6))), id = 1 - k;
  if (Q) u.walkT = tt * 6.4; else u.walkT += (dt || 0) * 6.4 * k;          // about one step every 0.49 s
  const w = u.walkT, s = Math.sin(w), c = Math.cos(w), br = still ? 0 : Math.sin(tt * 1.7), sw = still ? 0 : 1;
  const A = mereAct(root, dt, MERE_FENNIMORE_ACTS), act = A ? A.name : null, at = A ? A.at : 0;
  // ---- channels (all 0 = the pose as sculpted). The waddle: he rocks onto each wide foot in turn, with a small bob
  let bodyY = (Math.abs(c) * .045 * k + br * .006 * id) * sw, bodyRz = (s * .09 * k + Math.sin(tt * .9) * .012 * id) * sw, bodyRx = .03 * k * sw, bodyRy = s * .04 * k * sw;
  let hx = .02 * br * id, hy = Math.sin(tt * .5) * .1 * id * sw, hz = (-s * .06 * k + Math.sin(tt * .8) * .02 * id) * sw;
  let rR = [s * .3 * k * sw, 0, (-.04 * k + .015 * br) * sw], rL = [-s * .3 * k * sw, 0, (.04 * k - .015 * br) * sw];
  let grab = 0, qHeld = G.qFwd, bobMode = 'hang', pay = 0, land = null, flyS = 0;
  if (act === 'cast') {
    // he reaches back, swings the rod off his back into his right hand, winds up overhead, casts forward; the bobber flies out and
    // lands ahead, sits a moment, then he flicks it back and stows the rod again
    const L = MERE_FENNIMORE_ACTS.cast;
    grab = mereFennimoreEnv(at, L, .5, .45);
    rR = [mereFennimoreLerp(at, [[0, 0], [.5, -2.3], [.95, -2.55], [1.22, -1.0], [2.8, -1.05], [3.05, -2.0], [3.6, 0]]), 0,
          mereFennimoreLerp(at, [[0, 0], [.5, .35], [1.22, .15], [3.0, .2], [3.6, 0]])];
    const sUp = mereFennimoreLerp(at, [[0, 0], [.95, 0], [1.22, 1], [2.8, 1], [3.05, 0]]);
    qHeld = T.q.copy(G.qUp).slerp(G.qFwd, sUp);
    bodyRx += mereFennimoreLerp(at, [[0, 0], [.9, -.08], [1.25, .12], [2.6, .05], [3.6, 0]]); bodyRy += mereFennimoreLerp(at, [[0, 0], [.9, -.15], [1.3, .1], [3.6, 0]]);
    hx += mereFennimoreLerp(at, [[0, 0], [.9, -.1], [1.3, .12], [2.6, .1], [3.6, 0]]);
    if (at > 1.15 && at < 1.9) { bobMode = 'fly'; flyS = (at - 1.15) / .75; }
    else if (at >= 1.9 && at < 2.85) bobMode = 'land';
    else if (at >= 2.85 && at < 3.25) { bobMode = 'back'; flyS = (at - 2.85) / .4; }
  } else if (act === 'reel') {
    // the rod comes forward in his right hand, the line pays out down to the water, then his left hand cranks it back in
    const L = MERE_FENNIMORE_ACTS.reel;
    grab = mereFennimoreEnv(at, L, .5, .5); qHeld = G.qReel;
    rR = [-1.0 * grab, 0, .25 * grab];
    const crank = mereFennimoreEnv(at - .8, 2.0, .25, .25) * (at > .8 && at < 2.8 ? 1 : 0);
    rL = [rL[0] * (1 - crank) + (-1.05 + .28 * Math.sin(at * 10)) * crank, 0, rL[2] * (1 - crank) + (-.45 + .12 * Math.cos(at * 10)) * crank];
    pay = mereFennimoreLerp(at, [[0, 0], [.55, 0], [.95, 1], [1.05, 1], [2.7, 0]]);
    bodyRx += .06 * grab; hx += .12 * grab;
  } else if (act === 'talk') {
    const e = mereFennimoreEnv(at, MERE_FENNIMORE_ACTS.talk, .25, .35), tn = Math.sin(at * 7.3) * .5 + Math.sin(at * 4.1 + 1) * .5;
    hx += e * (.06 * tn + .03); hy += e * .12 * Math.sin(at * 1.7); hz += e * .05 * Math.sin(at * 2.9);
    rR = [rR[0] - e * (.85 + .15 * Math.sin(at * 5.1)), 0, rR[2] + e * (.3 + .1 * Math.sin(at * 3.3))]; bodyRy += e * .06 * Math.sin(at * 1.3);
  }
  // ---- the hat and basket ride along with a little lag (damped springs driven by the waddle); frozen frames use the drive
  const drive = -bodyRz * 2 + Math.sin(tt * 1.4) * .01 * sw, hdrive = -Math.abs(c) * .05 * k;
  if (Q) { u.swing = drive * .6; u.hatY = hdrive * .5; }
  else { const d = Math.min(dt || 0, .05);
    u.swingV += ((drive - u.swing) * 30 - u.swingV * 3.5) * d; u.swing += u.swingV * d;
    u.hatV += ((hdrive - u.hatY) * 60 - u.hatV * 6) * d; u.hatY += u.hatV * d; }
  // ---- apply
  u.rig.position.y = bodyY; P.body.rotation.set(bodyRx, bodyRy, bodyRz);
  const bs = 1 + br * .012 * id; P.body.scale.set(1 + (bs - 1) * .6, bs, 1 + (bs - 1) * .6);
  P.head.rotation.set(hx, hy, hz);
  P.hat.position.y = P.hat.userData.rest.y + u.hatY * .6; P.hat.rotation.set(u.hatY * .8 + (still ? 0 : Math.sin(tt * 1.2) * .01), 0, -hz * .3 + u.swing * .12);
  P.armR.rotation.set(rR[0], rR[1], rR[2]); P.armL.rotation.set(rL[0], rL[1], rL[2]);
  P.legL.rotation.set(s * .4 * k * sw, 0, 0); P.legR.rotation.set(-s * .4 * k * sw, 0, 0);
  P.legL.position.y = P.legL.userData.rest.y + Math.max(0, s) * .06 * k * sw - bodyY; P.legR.position.y = P.legR.userData.rest.y + Math.max(0, -s) * .06 * k * sw - bodyY;
  P.bag.rotation.set(Math.cos(2 * w - .6) * .06 * k * sw, 0, u.swing * .25);
  // the rod: from its place on his back (grab 0) into the right palm (grab 1), turned to the held direction
  P.armR.updateMatrix(); T.h.copy(G.hand).applyMatrix4(P.armR.matrix);
  P.rod.position.copy(P.rod.userData.rest).lerp(T.h, grab);
  P.rod.position.y += Math.sin(Math.PI * grab) * .55; P.rod.position.z -= Math.sin(Math.PI * grab) * .2;     // lifted up over the shoulder, not through him
  P.rod.quaternion.copy(T.id).slerp(qHeld, grab);
  if (grab < .001) P.rod.rotation.set(u.swing * .03, 0, Math.cos(2 * w) * .015 * k * sw);
  // the line leaves the rod's top wrap and runs straight to the bobber; the bobber hangs below it (or flies out and back during the cast)
  P.rod.updateMatrix(); T.a.copy(G.tip).applyMatrix4(P.rod.matrix);
  const sway = still ? 0 : 1, len = G.lineLen + pay * Math.max(0, T.a.y + .48 - G.lineLen);
  const hang = T.g.set(Math.sin(tt * 1.3 + 1) * .03 * sway + u.swing * .15, -len, Math.sin(tt * .9) * .02 * sway - bodyRx * .5).add(T.a);
  if (bobMode === 'fly') {
    const e = mereFennimoreE(flyS); T.b.copy(hang).lerp(G.land, e); T.b.y += Math.sin(Math.PI * Math.min(1, flyS)) * 1.3;
  } else if (bobMode === 'land') { T.b.copy(G.land); T.b.y += Math.sin(at * 7) * .025; }
  else if (bobMode === 'back') { const e = mereFennimoreE(flyS); T.b.copy(G.land).lerp(hang, e); T.b.y += Math.sin(Math.PI * flyS) * .6; }
  else T.b.copy(hang);
  P.line.position.copy(T.a); T.d.subVectors(T.b, T.a); const L = Math.max(T.d.length(), 1e-4);
  P.line.quaternion.setFromUnitVectors(T.dn, T.d.divideScalar(L)); P.line.scale.set(1, L / G.lineLen, 1);
  P.bob.position.copy(T.b); P.bob.rotation.set(0, 0, 0);
}

const MERE_LIST = [
  { key: "belfry", label: "The sunken belfry", make: makeSunkenBelfry, get tris() { return mereTris(mereNames("belfry")); }, acts: ["ring"], budget: 6000,
    note: "Your H3 belfry in two states: makeSunkenBelfry({state:'whole'}) with its swinging bell and glowing round window, and {state:'sunk'}, the broken tower leaning in the lake." },
  { key: "willow", label: "Weeping willow", make: makeWillow, get tris() { return mereTris(mereNames("willow")); }, acts: [], budget: 900,
    note: "A 7 m weeping willow: twisted trunk, five drooping crowns of hanging fronds that sway in the wind, and bushes, pink flowers and rocks at its foot." },
  { key: "cattails", label: "Cattail reeds", make: makeCattails, get tris() { return mereTris(mereNames("cattails")); }, acts: [], budget: 100,
    note: "A 1.5 m clump of cattails: ten faceted leaves, three orange-brown heads with pale spikes, five stones at the foot; sways in the wind." },
  { key: "lilypad", label: "Lily pad with flower", make: makeLilyPad, get tris() { return mereTris(mereNames("lilypad")); }, acts: [], budget: 40,
    note: "A 1 m faceted lily pad with a notch and a pink water-lily; Pip can stand on its flat top." },
  { key: "mooring", label: "Mooring post", make: makeMooringPost, get tris() { return mereTris(mereNames("mooring")); }, acts: [], budget: 120,
    note: "A 1.5 m square mooring post with a mossy top and pebbled foot, two rope turns round its middle and the loose end trailing along the ground to a knot and a frayed tip." },
  { key: "raft", label: "Log raft with pole", make: makeLogRaft, get tris() { return mereTris(mereNames("raft")); }, acts: [], budget: 300,
    note: "Five lashed logs with cut, ringed ends, two rope-bound cross-sticks and a punting pole leaning back over the deck." },
  { key: "buoy", label: "Bell buoy", make: makeBellBuoy, get tris() { return mereTris(mereNames("buoy")); }, acts: ["ring"], budget: 250,
    note: "A red and cream striped float with a mossy foot, a brass frame and ring on top and a brass bell; it bobs on the water, and ring swings the bell hard." },
  { key: "heron", label: "Heron statue", make: makeHeronStatue, get tris() { return mereTris(mereNames("heron")); }, acts: [], budget: 400,
    note: "A carved stone heron on a two-step stone plinth, with leaves and three pink flowers at its foot." },
  { key: "frogstone", label: "Frog standing stone", make: makeFrogStone, get tris() { return mereTris(mereNames("frogstone")); }, acts: [], budget: 300,
    note: "A mossy carved stone frog with big round eyes and a carved smile, boulders at its feet, leaves and a pink hibiscus; the leaves sway a little." },
  { key: "boardwalk", label: "Boardwalk on stilts", make: makeBoardwalk, get tris() { return mereTris(mereNames("boardwalk")); }, acts: [], budget: 200,
    note: "A 4 m plank boardwalk section on six square stilts with bolted clamp blocks and mossy, stone-studded feet; sections tile end to end." },
  { key: "pondskater", label: "Pondskater, water strider (foe)", make: makePondskater, get tris() { return mereTris(mereNames("pondskater")); }, acts: ["bump", "hurt"], walk: true, budget: 1500,
    note: "A teal water strider that skates on the pond on four flat foot pads; it glides, lunges to bump Pip and flinches when hit." },
  { key: "fennimore", label: "Fennimore, frog fisherman", make: makeFennimore, get tris() { return mereTris(mereNames("fennimore")); }, acts: ["cast", "reel", "talk"], walk: true, budget: 4000,
    note: "Fennimore the frog fisherman: yellow rain hat, patched vest, creel basket, and a rod on his back that he swings off to cast and reel." }
];
/* <</EPIC mere>> */
/* ======================= TREES + PROPS ======================= */
function makeOak(seed = 4) {
  const b = new B(seed), r = rng(seed);
  b.beam([0, 0, 0], [0, 1.7, 0], .3, .19, 6, P.bark, { shade: (c, n) => n.y < -.5 ? P.barkD : null });
  for (let i = 0; i < 4; i++) { const a = i * Math.PI / 2 + .4; b.beam([0, .35, 0], [Math.cos(a) * .55, -.02, Math.sin(a) * .55], .17, .05, 4, P.bark); }
  b.beam([0, 1.3, 0], [.62, 2.05, .18], .13, .07, 5, P.bark);
  b.beam([0, 1.4, 0], [-.55, 2.1, .05], .12, .06, 5, P.bark);
  b.beam([0, 1.5, 0], [-.05, 2.2, -.55], .12, .06, 5, P.barkD);
  const blobs = [[0, 2.7, 0, 1.15], [.85, 2.35, .2, .8], [-.85, 2.4, .1, .85], [.1, 2.45, .8, .8], [-.1, 2.55, -.75, .8], [.05, 3.3, .05, .72]];
  for (const [x, y, z, s] of blobs) b.add(new THREE.IcosahedronGeometry(s, 1), P.leaf, { pos: [x, y, z], jitter: .14 * s, seed: Math.floor(r() * 1e6), vary: .14, shade: (c, n) => n.y > .55 ? P.leafL : (n.y < -.25 ? P.leafD : null) });
  for (let i = 0; i < 6; i++) { const a = r() * Math.PI * 2, y = 2.2 + r() * .8, R = 1.1 + r() * .2; b.add(new THREE.OctahedronGeometry(.07), P.acorn, { pos: [Math.cos(a) * R, y, Math.sin(a) * R], vary: 0 }); }
  const m = b.mesh(MAT.world); m.userData = { tris: b.tris, pieces: 1, canopy: { y: 2.7, r: 1.7 } }; return m;
}
function makePine(seed = 9, mat = MAT.world) {
  const b = new B(seed), r = rng(seed);
  b.beam([0, 0, 0], [0, 1.2, 0], .2, .13, 5, P.bark);
  const tiers = [[1.35, 1.35, 1.25], [1.08, 1.15, 1.95], [.82, 1.0, 2.6], [.52, .9, 3.2]];
  tiers.forEach(([rad, h, y], i) => b.add(new THREE.ConeGeometry(rad, h, 8), P.pine, { pos: [0, y, 0], rot: [0, r() * 1, 0], jitter: .08, seed: seed * 10 + i, vary: .12, shade: (c, n) => n.y < -.5 ? P.pineD : (n.y > .62 ? P.pineL : null) }));
  const m = b.mesh(mat); m.userData = { tris: b.tris, pieces: 1, canopy: { y: 2.2, r: 1.4 } }; return m;
}
function makeBush(seed, mat) {
  const b = new B(seed);
  b.add(new THREE.IcosahedronGeometry(.65, 0), P.leaf, { pos: [0, .45, 0], scl: [1.2, .8, 1], jitter: .1, seed, vary: .15, shade: (c, n) => n.y > .5 ? P.leafL : null });
  b.add(new THREE.IcosahedronGeometry(.45, 0), P.leaf, { pos: [.55, .35, .1], jitter: .08, seed: seed + 1, vary: .15, shade: (c, n) => n.y > .5 ? P.leafL : null });
  for (let i = 0; i < 4; i++) b.add(new THREE.OctahedronGeometry(.06), 0xf28a96, { pos: [Math.cos(i * 1.7) * .55, .55 + (i % 2) * .15, Math.sin(i * 1.7) * .45 + .2], vary: 0 });
  return b.mesh(mat);
}
function makeRock(seed, mat) {
  const b = new B(seed);
  b.add(new THREE.IcosahedronGeometry(.6, 0), P.rock, { pos: [0, .3, 0], scl: [1.3, .8, 1], jitter: .18, seed, vary: .1, shade: (c, n) => n.y > .7 ? P.moss : (n.y < 0 ? P.rockD : null) });
  return b.mesh(mat);
}

/* ======================= RENDERER + BACKDROP ======================= */
const wrap = document.getElementById('view');
const canvas = document.getElementById('cv');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: false, powerPreference: 'high-performance' });
renderer.setPixelRatio(1);
renderer.outputColorSpace = THREE.SRGBColorSpace;
const scene = new THREE.Scene();
const FOG = new THREE.Color(0x6f8f3c), GROUND_TINT = 0xc6cf9c;
scene.background = new THREE.Color(0x7fc4ef);
const camera = new THREE.PerspectiveCamera(36, 1, .1, 200);
scene.add(new THREE.HemisphereLight(0xfff3dc, 0xc89c70, 2.0));
const sun = new THREE.DirectionalLight(0xfff0d2, 2.4); sun.position.set(3, 6, 4); scene.add(sun);

const loader = new THREE.TextureLoader();
function tex(key, rep = 1, alpha = false) {
  // clean paint with crisp facets; window.__RETRO = true before the page's script brings the big sharp pixels back
  const retro = window.__RETRO === true, atlas = /atlas$/.test(key), t = loader.load(TEX[key], retro || !atlas ? undefined : x => { x.mipmaps = atlasMips(x.image); });
  t.magFilter = retro ? THREE.NearestFilter : THREE.LinearFilter; t.minFilter = retro ? THREE.NearestFilter : THREE.LinearMipmapLinearFilter; t.generateMipmaps = !retro && !atlas; t.anisotropy = retro ? 1 : 4;
  t.colorSpace = THREE.SRGBColorSpace; t.wrapS = THREE.RepeatWrapping; t.wrapT = alpha ? THREE.ClampToEdgeWrapping : THREE.RepeatWrapping; t.repeat.set(rep, rep); return t;
}
const backdrop = new THREE.Group(); scene.add(backdrop);
function band(key, radius, h, y, rep, alpha) {
  const t = tex(key, 1, alpha); t.repeat.set(rep, 1);
  const m = new THREE.Mesh(new THREE.CylinderGeometry(radius, radius, h, 24, 1, true), new THREE.MeshBasicMaterial({ map: t, side: THREE.BackSide, fog: false, depthWrite: false, transparent: alpha, alphaTest: alpha ? .5 : 0 }));
  m.position.y = y; m.renderOrder = -10 + radius / 100; backdrop.add(m); return m;
}
band('sky', 90, 90, 30, 2, false).renderOrder = -12;
band('mtn', 80, 18, 6, 3, true).renderOrder = -11;
band('hills', 70, 12, 3.2, 4, true).renderOrder = -10;

/* ======================= MODES ======================= */
const stage = new THREE.Group(); scene.add(stage);
const groundTex = tex('grass', 3);
const disc = new THREE.Mesh(new THREE.CylinderGeometry(3.2, 3.4, .4, 10), [makeMat({ map: tex('dirt', 2) }), makeMat({ map: groundTex }), makeMat({ map: groundTex })]);
disc.geometry.groups.forEach((g, i) => g.materialIndex = i);
disc.position.y = -.2;
const bigGround = new THREE.Mesh(new THREE.CircleGeometry(75, 24).rotateX(-Math.PI / 2), makeMat({ map: tex('grass', 40) }));
bigGround.material.color.set(GROUND_TINT); bigGround.position.y = -.42;
disc.material.forEach(m => m.color.set(GROUND_TINT));

const MODELS = {
  pip: { label: 'Pip', make: makePip, target: 1.35, dist: 6.9, budget: 5000, note: 'Sculpted to the outlines of your turnarounds (2.2 million triangles), painted straight from your art, then baked onto this game model and one texture. The resting face is the turnaround\'s own; the other expressions come from your expression sheet.' },
  thornbug: { label: 'Thornbug', make: makeThornbug2, target: 0.85, dist: 7.2, budget: 1800, walk: true, acts: ["lunge", "hurt"], note: 'Sculpted to your Thornbug turnaround (2.1 million triangles), painted from the art, baked onto this game model. Walk uses a tripod gait.' },
  puffcap: { label: 'Puffcap', make: makePuffcap, target: 0.8, dist: 5.6, budget: 1500, walk: true, acts: ["lob", "hurt"], note: 'Sculpted to your Puffcap turnaround (1.76 million triangles), painted from the art, baked onto this game model. Lob throws a spore.' },
  glimmerwing: { label: 'Glimmerwing', make: makeGlimmerwing, target: 0.95, dist: 7.8, budget: 1800, walk: true, acts: ["flash", "hurt"], note: 'Sculpted to your Glimmerwing sheet (1.84 million triangles), painted from the art, baked onto this game model. Walk switches to the fast flee flutter; Flash lights the wing eye-spots.' },
  bramblehog: { label: 'Bramblehog', make: makeBramblehog, target: 0.75, dist: 7.2, budget: 1800, walk: true, acts: ["telegraph", "curl", "roll", "uncurl", "hurt"], note: 'Sculpted to your Bramblehog turnaround (2.4 million triangles), painted from the art, baked onto this game model (standing body plus the rolling ball). Walk is its trot.' },
  rootback: { label: 'Old Rootback', make: makeRootback, target: 3.6, dist: 24, budget: 5000, walk: true, acts: ["stomp", "retreat", "emerge", "hurt"], note: 'Mini-boss. Sculpted to your two-view Old Rootback sheet (2 million triangles), painted from the art, baked onto this game model. Walk is its heavy plod; Stomp shakes the ground.' },
  bramble: { label: 'Bramble', make: makeBramble, target: 1.75, dist: 12.5, budget: 5000, walk: true, acts: ["wave", "talk", "stop", "nod"], note: 'Shopkeeper NPC. Sculpted to your Bramble turnaround (2.24 million triangles), painted from the art, baked onto this game model. Walk is his waddle; the lantern glows and swings.' },
  mosslug: { label: 'Mosslug', make: makeMosslug, target: 1.1, dist: 8.5, budget: 2200, walk: true, acts: ["guard", "unguard", "hurt"], note: 'Sculpted to your Mosslug turnaround (1.64 million triangles), painted from the art, baked onto this game model. Walk is its slow crawl; Guard pulls it into its shell.' },
  group0: { label: 'Items', group: [].concat(GEAR_LIST, CHARMS_LIST, RELICS_LIST), target: .4, dist: 3, budget: 1000, note: '' },
  group1: { label: 'Findables', group: [].concat(FINDS_LIST), target: .4, dist: 3, budget: 1000, note: '' },
  group2: { label: 'Trees & rocks', group: [].concat(FLORA_LIST), target: .4, dist: 3, budget: 1000, note: '' },
  group3: { label: 'Props', group: [].concat(BUILDS_LIST), target: .4, dist: 3, budget: 1000, note: '' },
  epic_covefolk: { label: "Cove folk", group: [].concat(COVEFOLK_LIST), target: .4, dist: 3, budget: 1000, note: '' },
  epic_coveworks: { label: "Cove works", group: [].concat(COVEWORKS_LIST), target: .4, dist: 3, budget: 1000, note: '' },
  epic_palms: { label: "Palms", group: [].concat(PALMS_LIST), target: .4, dist: 3, budget: 1000, note: '' },
  epic_survey: { label: "Survey kit", group: [].concat(SURVEY_LIST), target: .4, dist: 3, budget: 1000, note: '' },
  epic_homestead: { label: "Homestead", group: [].concat(HOMESTEAD_LIST), target: .4, dist: 3, budget: 1000, note: '' },
  epic_mere: { label: "Lake", group: [].concat(MERE_LIST), target: .4, dist: 3, budget: 1000, note: '' },
  scene: { label: 'Clover Hill', note: 'Tap the ground to walk, then Attack or Roll. Three sword hits knock the Thornbug out. The camera angle is fixed and follows Pip, trees in the way dither out, and the Thornbug never fades.' }
};
let mode = 'pip', current = null, walking = false, wire = false;
const orbit = { yaw: .5, pitch: .22, dist: 6, target: new V3() };

// ---- scene mode content ----
let world = null;
function buildWorld() {
  const g = new THREE.Group(), occluders = [], solids = [], flora = [];
  const gr = tex('grass', 14);
  const gg = new THREE.PlaneGeometry(64, 64, 16, 16); gg.rotateX(-Math.PI / 2);
  const pa = gg.attributes.position; for (let i = 0; i < pa.count; i++) { const x = pa.getX(i), z = pa.getZ(i); const h = hashv(x, 0, z, 3); if (Math.hypot(x, z) > 6) pa.setY(i, h[1] * .5 + Math.max(0, Math.hypot(x, z) - 22) * .25); }
  const ground = new THREE.Mesh(gg, makeMat({ map: gr })); ground.material.color.set(GROUND_TINT); g.add(ground);
  const r = rng(42);
  const spots = [];
  const place = (mk, n, minR, maxR, isOcc) => { for (let i = 0; i < n; i++) { let x, z, ok, tries = 0; do { const a = r() * Math.PI * 2, d = minR + r() * (maxR - minR); x = Math.cos(a) * d; z = Math.sin(a) * d; ok = spots.every(s => Math.hypot(s[0] - x, s[1] - z) > 2.6); } while (!ok && ++tries < 30); spots.push([x, z]);
      const mat = makeMat({ grain: 9 }); const m = mk(i, mat); m.position.set(x, 0, z); m.rotation.y = r() * 6.28; const s = .85 + r() * .35; m.scale.setScalar(s); g.add(m);
      if (m.userData.anim) flora.push(m);
      if (m.userData.foot) { const f = m.userData.foot, c = Math.cos(m.rotation.y), sn = Math.sin(m.rotation.y); solids.push([x + (c * f.x + sn * f.z) * s, z + (-sn * f.x + c * f.z) * s, f.r * .8 * s]); }
      if (isOcc) { occluders.push({ m, mat: m.userData.mat || mat, x, z, cy: m.userData.canopy.y * s, cr: m.userData.canopy.r * s, fade: 1 }); solids.push([x, z, (m.userData.trunkR ?? .45) * s]); } } };
  // hand-placed trees right in the camera's sightline, so the fade shows straight away
  const fixed = [[.4, 5, 'oak'], [-3.5, 6.5, 'pine'], [4.5, 7.5, 'pine']];
  for (const [x, z, k] of fixed) { const m = k === 'oak' ? makeFloraOak() : makeFloraPine(); m.position.set(x, 0, z); m.scale.setScalar(.8); g.add(m); flora.push(m); spots.push([x, z]); occluders.push({ m, mat: m.userData.mat, x, z, cy: m.userData.canopy.y * .8, cr: m.userData.canopy.r * .8, fade: 1 }); solids.push([x, z, m.userData.trunkR * .8]); }
  place(() => makeFloraOak(), 7, 5, 24, true);
  place(() => makeFloraBirch(), 6, 5, 24, true);
  place(() => makeFloraPine(), 14, 6, 28, true);
  place(() => makeFloraFlowerBush(), 10, 3, 22, false);
  place(() => makeFloraMossyBoulder(), 4, 4, 22, false);
  place(() => makeFloraSmallRock(), 8, 3, 22, false);
  const pip = makePip(); g.add(pip);
  const bug = makeThornbug2(); bug.position.set(-4, 0, -3); g.add(bug);
  const puffs = [[5, 6], [-7, 4]].map(([x, z]) => { const p = makePuffcap(); p.position.set(x, 0, z); p.rotation.y = Math.random() * 6; g.add(p); return p; });
  const glim = makeGlimmerwing(); glim.position.set(7, 0, -5); g.add(glim);
  const hog = makeBramblehog(); hog.position.set(5, 0, -4); g.add(hog);
  const slug = makeMosslug(); slug.position.set(-8, 0, 9); g.add(slug);
  const rb = makeRootback(); rb.position.set(10, 0, -10); g.add(rb);
  const npc = makeBramble(); npc.position.set(-3.2, 0, -1.2); npc.rotation.y = .5; g.add(npc); solids.push([-3.2, -1.2, .85]);
  const finds = [];
  { const ch = makeTreasureChest(); ch.position.set(3, 0, -7); ch.rotation.y = .4; g.add(ch); finds.push({ o: ch, kind: 'chest', done: false }); solids.push([3, -7, .5]); }
  { const pd = makePedestal(); pd.position.set(-6, 0, -9); g.add(pd); const ac = makeEmberAcorn(); pd.userData.itemAnchor.add(ac); finds.push({ o: pd, kind: 'pedestal', item: ac, done: false }); solids.push([-6, -9, .5]); }
  { const bd = makeCrackedBoulder(); bd.position.set(9, 0, 4); g.add(bd); const sc = makeStarCompass({ open: false }); sc.visible = false; sc.position.y = .45; bd.add(sc); finds.push({ o: bd, kind: 'boulder', item: sc, done: false }); solids.push([9, 4, .7]); }
  { const rg = makeSparkleRing(); rg.position.set(-1, 0, 8); g.add(rg); finds.push({ o: rg, kind: 'ring', done: false }); }
  const builds = [];
  { const wm = makeWindmill(); wm.position.set(-15, 0, -15); wm.rotation.y = .7; g.add(wm); builds.push(wm); solids.push([-15, -15, 9]); }
  for (let i = 0; i < 6; i++) { const fc = makeFence(); fc.position.set(-11 + i * 1.6, 0, -9.5); g.add(fc); builds.push(fc); }
  { const sp = makeSignpost(); sp.position.set(1.5, 0, 2.5); sp.rotation.y = -.5; g.add(sp); builds.push(sp); solids.push([1.5, 2.5, .25]); }
  for (const [x, z] of [[-4.6, -2.4], [4, -8.4]]) { const tc = makeTorch(); tc.position.set(x, 0, z); g.add(tc); builds.push(tc); solids.push([x, z, .25]); }
  const shroom = makeBounceMushroom(); shroom.position.set(5.5, 0, 1.5); g.add(shroom); builds.push(shroom);
  world = { g, occluders, solids, pip, bug, builds, shroom, shroomCD: 0, finds, flora, npc, npcNear: false, rb, rbHome: new V3(10, 0, -10), rbGoal: new V3(10, 0, -10), rbT: 0, rbCD: 2, shake: 0, slug, slugGuard: false, hog, hogHome: new V3(5, 0, -4), hogAI: 'wander', hogT: 0, hogCD: 0, hogGoal: new V3(5, 0, -4), glim, glimHome: new V3(7, 0, -5), glimFlee: 0, puffs, target: null, bugGoal: new V3(-4, 0, -3), bugWait: 0, camPos: new V3(0, 0, 0) };
}

function setMode(m) {
  mode = m;
  stage.clear(); if (world) scene.remove(world.g);
  document.querySelectorAll('#tabs button').forEach(b => b.setAttribute('aria-pressed', b.dataset.m === m));
  const info = MODELS[m];
  if (m === 'scene') {
    if (!world) buildWorld();
    scene.add(world.g); scene.fog = new THREE.Fog(FOG, 26, 60);
    camera.fov = 40;
  } else {
    scene.fog = new THREE.Fog(FOG, 18, 70); camera.fov = 36;
    if (info.group) { info.pick = info.pick || 0; const it = info.group[info.pick]; const obj = it.make();
      current = new THREE.Group(); current.add(obj); current.userData = { tris: obj.userData.tris, pieces: obj.userData.pieces, play: n => obj.userData.play && obj.userData.play(n),
        anim: (r, t, mv, dt) => obj.userData.anim && obj.userData.anim(obj, t, mv, dt) };
      { const b0 = new THREE.Box3().setFromObject(obj), c0 = b0.getCenter(new V3()); obj.position.set(-c0.x, it.sunk ? .06 : .06 - b0.min.y, -c0.z); }
      const bb = new THREE.Box3().setFromObject(current), sz = bb.getSize(new V3()), c = bb.getCenter(new V3()), h = Math.max(sz.x, sz.y, sz.z);
      info.target = c.y; info.dist = Math.max(1.6, h * 2.6); info.budget = it.budget || (h > 3 ? 1000 : 900);
      info.note = it.note || (it.label + ': sculpted from your sheet, painted from the art and baked onto this game model.');
      const mk = it.key.toLowerCase().replace(/[^a-z]/g, ''); const mv = it.acts || window.__ITEM_MOVES[mk] || [];
      info.acts = mv.length ? mv : null; }
    else current = info.make(); stage.add(bigGround); stage.add(disc); stage.add(current);
    orbit.dist = info.dist; orbit.target.set(0, info.target, 0);
    // big models (the 22 m windmill, the watermill): keep the fog and the zoom-out limit beyond the camera, so they aren't fogged green
    orbit.max = Math.max(22, info.dist * 1.6); scene.fog = new THREE.Fog(FOG, Math.max(18, info.dist * 1.2), Math.max(70, info.dist * 4));
  }
  camera.updateProjectionMatrix();
  document.getElementById('walkBtn').hidden = !(MODELS[m] && (MODELS[m].walk || (MODELS[m].group && MODELS[m].group[MODELS[m].pick || 0].walk)));
  { let pk = document.getElementById('pickRow'); if (!pk) { pk = document.createElement('div'); pk.className = 'row'; pk.id = 'pickRow'; document.getElementById('tabs').after(pk);
      pk.onclick = e => { const b = e.target.closest('button'); if (!b) return; MODELS[mode].pick = +b.dataset.i; setMode(mode); }; }
    pk.hidden = !(MODELS[m] && MODELS[m].group);
    pk.innerHTML = MODELS[m] && MODELS[m].group ? MODELS[m].group.map((it, i) => `<button data-i="${i}" aria-pressed="${i === MODELS[m].pick}">${it.label}</button>`).join('') : ''; }
  const ar = document.getElementById('actRow'); ar.hidden = !(MODELS[m] && MODELS[m].acts);
  ar.innerHTML = (MODELS[m] && MODELS[m].acts || []).map(a => `<button data-act="${a}">${a[0].toUpperCase() + a.slice(1)}</button>`).join('');
  document.getElementById('animRow').hidden = m !== 'pip';
  document.getElementById('pad').hidden = m !== 'scene';
  document.getElementById('ref').hidden = m !== 'pip';
  document.getElementById('note').textContent = info.note;
  applyWire(); updateStats();
}
const WIRE_MAT = new THREE.LineBasicMaterial({ color: 0xffffff, transparent: true, opacity: .6, fog: false });
function applyWire() {
  const set = o => { const ms = []; o.traverse(c => { if (c.isMesh && c.geometry.attributes.color && c !== marker) ms.push(c); });
    for (const c of ms) { const ex = c.children.find(k => k.isLineSegments); if (ex) ex.removeFromParent(); if (wire) c.add(new THREE.LineSegments(new THREE.WireframeGeometry(c.geometry), WIRE_MAT)); } };
  if (mode === 'scene' && world) set(world.g); else if (current) set(current);
}
function updateStats() {
  const t = document.getElementById('tri'), bar = document.getElementById('bar'), lab = document.getElementById('budgetLab'), name = document.getElementById('name');
  name.textContent = MODELS[mode].group ? MODELS[mode].group[MODELS[mode].pick || 0].label : MODELS[mode].label;
  if (mode === 'scene') { lab.textContent = 'Drawn this frame, against the 1,000,000 room ceiling'; return; }
  let d = current.userData.tris; if (d === undefined) { d = 0; current.traverse(o => { if (o.isMesh && o.geometry) d += (o.geometry.index ? o.geometry.index.count : o.geometry.attributes.position.count) / 3; }); d = Math.round(d); }
  t.textContent = d.toLocaleString() + ' triangles';
  const b = MODELS[mode].budget; bar.style.width = Math.min(100, d / b * 100) + '%';
  lab.textContent = `Budget ${b.toLocaleString()} · ${current.userData.pieces || 1} piece${(current.userData.pieces || 1) > 1 ? 's' : ''}`;
}

/* ======================= INPUT ======================= */
const pts = new Map(); let downAt = null, pinch0 = 0, dist0 = 0;
canvas.addEventListener('pointerdown', e => { canvas.setPointerCapture(e.pointerId); pts.set(e.pointerId, [e.clientX, e.clientY]); downAt = [e.clientX, e.clientY, performance.now()]; if (pts.size === 2) { const [a, b] = [...pts.values()]; pinch0 = Math.hypot(a[0] - b[0], a[1] - b[1]); dist0 = orbit.dist; } });
canvas.addEventListener('pointermove', e => {
  if (!pts.has(e.pointerId)) return; const prev = pts.get(e.pointerId); pts.set(e.pointerId, [e.clientX, e.clientY]);
  if (mode === 'scene') return;
  if (pts.size === 2) { const [a, b] = [...pts.values()]; const d = Math.hypot(a[0] - b[0], a[1] - b[1]); orbit.dist = THREE.MathUtils.clamp(dist0 * pinch0 / Math.max(1, d), 2.5, orbit.max || 22); return; }
  orbit.yaw -= (e.clientX - prev[0]) * .01; orbit.pitch = THREE.MathUtils.clamp(orbit.pitch + (e.clientY - prev[1]) * .006, -.15, 1.3);
});
const endPtr = e => {
  pts.delete(e.pointerId);
  if (mode === 'scene' && downAt && Math.hypot(e.clientX - downAt[0], e.clientY - downAt[1]) < 12) {
    const r = canvas.getBoundingClientRect(); const ndc = new THREE.Vector2((e.clientX - r.left) / r.width * 2 - 1, -(e.clientY - r.top) / r.height * 2 + 1);
    ray.setFromCamera(ndc, camera); const hit = ray.intersectObject(world.g.children[0])[0]; if (hit) { world.target = hit.point.clone().setY(0); spawnMarker(world.target); }
  }
  downAt = null;
};
canvas.addEventListener('pointerup', endPtr); canvas.addEventListener('pointercancel', endPtr);
canvas.addEventListener('wheel', e => { if (mode !== 'scene') { e.preventDefault(); orbit.dist = THREE.MathUtils.clamp(orbit.dist * (1 + e.deltaY * .001), 2.5, orbit.max || 22); } }, { passive: false });

let marker = null;
function spawnMarker(p) {
  if (!marker) { const b = new B(1); b.add(new THREE.RingGeometry(.25, .4, 6), 0xffe27a, { rot: [-Math.PI / 2, 0, 0], vary: 0 }); marker = b.mesh(new THREE.MeshBasicMaterial({ vertexColors: true, side: THREE.DoubleSide })); }
  marker.position.copy(p).setY(.06); marker.userData.t = 0; world.g.add(marker);
}

const RES = [240, 360, 0]; let resI = 1;
document.getElementById('resBtn').onclick = e => { resI = (resI + 1) % RES.length; e.currentTarget.textContent = RES[resI] ? RES[resI] + 'p' : 'Full res'; resize(); };
document.getElementById('walkBtn').onclick = e => { walking = !walking; e.currentTarget.setAttribute('aria-pressed', walking); };
document.getElementById('wireBtn').onclick = e => { wire = !wire; e.currentTarget.setAttribute('aria-pressed', wire); applyWire(); };
document.getElementById('tabs').innerHTML = Object.entries(MODELS).map(([k, v]) => `<button data-m="${k}" aria-pressed="false">${v.label}</button>`).join('');
document.getElementById('tabs').onclick = e => { const b = e.target.closest('button'); if (b) setMode(b.dataset.m); };

const ANIMS = [['idle', 'Idle'], ['run', 'Run'], ['attack', 'Attack'], ['roll', 'Roll'], ['jump', 'Jump'], ['hurt', 'Hurt'], ['victory', 'Victory']];
let faceI = -1;
document.getElementById('animRow').innerHTML = ANIMS.map(([k, l]) => `<button data-a="${k}">${l}</button>`).join('') + '<button id="faceBtn">Face: auto</button>';
document.getElementById('animRow').onclick = e => {
  const b = e.target.closest('button'); if (!b || !current) return;
  if (b.id === 'faceBtn') { faceI = faceI + 1 >= EXPR.length ? -1 : faceI + 1; current.userData.forceFace = faceI < 0 ? null : EXPR[faceI]; b.textContent = 'Face: ' + (faceI < 0 ? 'auto' : EXPR[faceI]); return; }
  pipPlay(current, b.dataset.a); if (b.dataset.a === 'idle' || b.dataset.a === 'run') document.querySelectorAll('#animRow [data-a]').forEach(x => x.setAttribute('aria-pressed', x === b));
};
document.getElementById('atkBtn').onclick = () => { if (!world || world.pip.userData.act) return; world.target = null; pipPlay(world.pip, 'attack'); world.hitAt = .26; };
document.getElementById('rollBtn').onclick = () => { if (!world || world.pip.userData.act) return; pipPlay(world.pip, 'roll'); };
function resize() {
  const w = wrap.clientWidth, h = wrap.clientHeight, rh = RES[resI];
  const H = rh ? rh : Math.round(h * Math.min(2, window.devicePixelRatio || 1)); const W = Math.round(H * w / h);
  renderer.setSize(W, H, false); camera.aspect = w / h; camera.updateProjectionMatrix();
}
new ResizeObserver(resize).observe(wrap);

/* ======================= LOOP ======================= */
const clock = new THREE.Clock(); const tmpV = new V3(), segA = new V3(), segB = new V3();
function segDist(p, a, b) { const ab = tmpV.subVectors(b, a); const t = THREE.MathUtils.clamp(new V3().subVectors(p, a).dot(ab) / ab.lengthSq(), 0, 1); return p.distanceTo(a.clone().addScaledVector(ab, t)); }
let fpsAcc = 0, fpsN = 0;
function tick() {
  const dt = Math.min(.05, clock.getDelta()), t = clock.elapsedTime;
  if (mode === 'scene') runScene(dt, t);
  else {
    current.rotation.y = 0; current.userData.anim?.(current, t, walking, dt);
    camera.position.set(orbit.target.x + Math.sin(orbit.yaw) * Math.cos(orbit.pitch) * orbit.dist, orbit.target.y + Math.sin(orbit.pitch) * orbit.dist, orbit.target.z + Math.cos(orbit.yaw) * Math.cos(orbit.pitch) * orbit.dist);
    camera.lookAt(orbit.target);
  }
  backdrop.position.set(camera.position.x, 0, camera.position.z);
  renderer.render(scene, camera);
  fpsAcc += dt; fpsN++;
  if (mode === 'scene' && fpsAcc > .5) { document.getElementById('tri').textContent = renderer.info.render.triangles.toLocaleString() + ' triangles · ' + renderer.info.render.calls + ' draw calls'; document.getElementById('bar').style.width = Math.max(.6, renderer.info.render.triangles / 1e6 * 100) + '%'; fpsAcc = 0; fpsN = 0; }
  requestAnimationFrame(tick);
}
const CAM_OFF = new V3(0, 7.5, 11);
function runScene(dt, t) {
  const W = world, pip = W.pip, bug = W.bug;
  // Pip: walk to the tapped point, slide around trunks
  let moving = false;
  const act = pip.userData.act;
  if (act === 'roll') { const f = new V3(Math.sin(pip.rotation.y), 0, Math.cos(pip.rotation.y)); pip.position.addScaledVector(f, 5.5 * dt); W.target = null; }
  if (act && act !== 'roll') W.target = null;
  if (W.target) {
    const d = tmpV.subVectors(W.target, pip.position).setY(0); const L = d.length();
    if (L > .15) { d.normalize(); pip.position.addScaledVector(d, Math.min(L, 3.6 * dt)); const want = Math.atan2(d.x, d.z); pip.rotation.y += Math.atan2(Math.sin(want - pip.rotation.y), Math.cos(want - pip.rotation.y)) * Math.min(1, dt * 14); moving = true; }
    else W.target = null;
  }
  for (const [x, z, r] of W.solids) { const dx = pip.position.x - x, dz = pip.position.z - z, dd = Math.hypot(dx, dz), R = r + .35; if (dd < R && dd > 0) { pip.position.x = x + dx / dd * R; pip.position.z = z + dz / dd * R; } }
  pip.position.x = THREE.MathUtils.clamp(pip.position.x, -24, 24); pip.position.z = THREE.MathUtils.clamp(pip.position.z, -24, 24);
  pip.userData.anim(pip, t, moving, dt);
  for (const f of W.flora) f.userData.anim(f, t, false, dt);
  // Thornbug: wander, turn to face Pip when close (placeholder for utility AI)
  const toPip = new V3().subVectors(pip.position, bug.position).setY(0), dp = toPip.length();
  let bm = false, face = null;
  if (!bug.visible || W.bugVel) { /* stunned */ } else if (dp < 6) { face = toPip; if (dp > 2.4) { bug.position.addScaledVector(toPip.clone().normalize(), 1.4 * dt); bm = true; } else if (!bug.userData.act && (W.lungeCD = (W.lungeCD || 0) - dt) < 0) { bug.userData.play('lunge'); W.lungeCD = 1.6; } }
  else { W.bugWait -= dt; const g = new V3().subVectors(W.bugGoal, bug.position).setY(0); if (g.length() < .3) { if (W.bugWait <= 0) { const r = Math.random() * Math.PI * 2; W.bugGoal.set(-4 + Math.cos(r) * 6, 0, -3 + Math.sin(r) * 6); W.bugWait = 1.5 + Math.random() * 2; } } else { bug.position.addScaledVector(g.normalize(), 1.1 * dt); face = g; bm = true; } }
  if (face) { const want = Math.atan2(face.x, face.z); bug.rotation.y += Math.atan2(Math.sin(want - bug.rotation.y), Math.cos(want - bug.rotation.y)) * Math.min(1, dt * 5); }
  // sword hits: knockback, flash, three hits and it poofs
  if (W.hitAt !== undefined) { W.hitAt -= dt; if (W.hitAt <= 0) { W.hitAt = undefined;
    const d = new V3().subVectors(bug.position, pip.position).setY(0), f = new V3(Math.sin(pip.rotation.y), 0, Math.cos(pip.rotation.y));
    { const dh = new V3().subVectors(W.hog.position, pip.position).setY(0); if (dh.length() < 2.9 && dh.clone().normalize().dot(f) > .2) { W.hog.userData.play('hurt'); W.hogFlash = .18; } }
        { const ds = new V3().subVectors(W.slug.position, pip.position).setY(0); if (ds.length() < 3.4 && ds.clone().normalize().dot(f) > .2) W.slug.userData.play('hurt'); }
    { const dr = new V3().subVectors(W.rb.position, pip.position).setY(0); if (dr.length() < 5.2 && dr.clone().normalize().dot(f) > .2) { W.rb.userData.play('hurt'); W.rbFlash = .18; } }
        for (const fd of W.finds) { const dv = new V3().subVectors(fd.o.position, pip.position).setY(0); if (fd.done || dv.length() > 2.6 || dv.clone().normalize().dot(f) < .2) continue;
      if (fd.kind === 'chest') { fd.o.userData.play('open'); fd.done = true; } if (fd.kind === 'boulder') { fd.o.userData.play('break'); fd.item.visible = true; fd.item.userData.play('open'); fd.done = true; W.solids = W.solids.filter(q => q[0] !== 9 || q[1] !== 4); } }
    if (bug.visible && d.length() < 2.9 && d.clone().normalize().dot(f) > .2) { W.bugVel = d.normalize().multiplyScalar(7); W.flash = .18; bug.userData.play('hurt'); W.hits = (W.hits || 0) + 1;
      if (W.hits >= 3) { W.hits = 0; W.poof = .35; } } } }
  if (W.bugVel) { bug.position.addScaledVector(W.bugVel, dt); W.bugVel.multiplyScalar(Math.max(0, 1 - dt * 6)); if (W.bugVel.length() < .05) W.bugVel = null; }
  W.hogFlash = Math.max(0, (W.hogFlash || 0) - dt); W.hog.userData.setFlash(W.hogFlash > 0 ? 1 : 0); W.rbFlash = Math.max(0, (W.rbFlash || 0) - dt); W.rb.userData.setFlash(W.rbFlash > 0 ? 1 : 0); W.flash = Math.max(0, (W.flash || 0) - dt); bug.userData.setFlash(W.flash > 0 ? 1 : 0); MAT.bug.emissive.setRGB(W.flash > 0 ? .9 : 0, W.flash > 0 ? .25 : 0, W.flash > 0 ? .1 : 0);
  if (W.poof !== undefined) { W.poof -= dt; bug.scale.setScalar(Math.max(.01, W.poof / .35)); if (W.poof <= 0) { W.poof = undefined; bug.visible = false; W.respawn = 4; pipPlay(pip, 'victory'); } }
  if (W.respawn !== undefined) { W.respawn -= dt; if (W.respawn <= 0) { W.respawn = undefined; const r = Math.random() * 6.28; bug.position.set(pip.position.x + Math.cos(r) * 9, 0, pip.position.z + Math.sin(r) * 9); bug.scale.setScalar(1); bug.visible = true; W.bugGoal.copy(bug.position); } }
  for (const p of W.puffs) { const d = new V3().subVectors(pip.position, p.position).setY(0);
    p.rotation.y += Math.atan2(Math.sin(Math.atan2(d.x, d.z) - p.rotation.y), Math.cos(Math.atan2(d.x, d.z) - p.rotation.y)) * Math.min(1, dt * 3);
    if (d.length() < 8 && !p.userData.act && (p.userData.cd = (p.userData.cd || 2 + Math.random() * 2) - dt) < 0) { p.userData.play('lob'); p.userData.cd = 3 + Math.random() * 2; }
    p.userData.anim(p, t, false, dt); }
  { const gw = W.glim, d = new V3().subVectors(gw.position, pip.position).setY(0), dist = d.length(); let mv = false;
    if (W.glimFlee > 0) { W.glimFlee -= dt; if (dist > .01) { gw.position.addScaledVector(d.normalize(), 3.2 * dt); gw.rotation.y = Math.atan2(d.x, d.z); } mv = true; }
    else if (dist < 4.5) { gw.userData.play('flash'); W.glimFlee = 2.6; }
    else { const h = new V3().subVectors(W.glimHome, gw.position).setY(0); if (h.length() > .3) { gw.position.addScaledVector(h.normalize(), .9 * dt); } gw.rotation.y += Math.atan2(Math.sin(Math.atan2(-d.x, -d.z) - gw.rotation.y), Math.cos(Math.atan2(-d.x, -d.z) - gw.rotation.y)) * Math.min(1, dt * 2); }
    gw.position.x = THREE.MathUtils.clamp(gw.position.x, -22, 22); gw.position.z = THREE.MathUtils.clamp(gw.position.z, -22, 22);
    gw.userData.anim(gw, t, mv, dt); }
  { const sl = W.slug, d = new V3().subVectors(pip.position, sl.position).setY(0), dist = d.length(); let mv = false;
    if (dist < 3.2 && !W.slugGuard) { sl.userData.play('guard'); W.slugGuard = true; }
    else if (dist > 5.5 && W.slugGuard) { sl.userData.play('unguard'); W.slugGuard = false; }
    if (!W.slugGuard && dist < 14 && dist > 3.4) { sl.position.addScaledVector(d.normalize(), .45 * dt); mv = true;
      sl.rotation.y += Math.atan2(Math.sin(Math.atan2(d.x, d.z) - sl.rotation.y), Math.cos(Math.atan2(d.x, d.z) - sl.rotation.y)) * Math.min(1, dt * 1.5); }
    sl.userData.anim(sl, t, mv, dt); }
  for (const f of W.finds) { const ud = f.o.userData; ud.anim && ud.anim(f.o, t, false, dt); if (f.item && f.item.userData.anim) f.item.userData.anim(f.item, t, false, dt);
    const dd = new V3().subVectors(f.o.position, pip.position).setY(0).length();
    if (!f.done && f.kind === 'ring' && dd < 1.1) { ud.play('collect'); f.done = true; }
    if (!f.done && f.kind === 'pedestal' && dd < 1.6 && f.item) { f.item.visible = false; f.done = true; pipPlay(pip, 'victory'); } }
  for (const bo of W.builds) bo.userData.anim && bo.userData.anim(bo, t, false, dt);
  W.shroomCD = Math.max(0, W.shroomCD - dt);
  if (W.shroomCD <= 0 && new V3().subVectors(W.shroom.position, pip.position).setY(0).length() < .8) { W.shroom.userData.play('bounce'); if (!pip.userData.act) pipPlay(pip, 'jump'); W.shroomCD = 1.1; }
  bug.userData.anim(bug, t, bm, dt);
      { // Bramble (shopkeeper NPC): faces Pip when near, waves once as Pip arrives, then talks while Pip stays close
        const n = W.npc, nu = n.userData, to = new V3().subVectors(pip.position, n.position).setY(0), dn = to.length(), near = dn < 4.2;
        if (near && !W.npcNear) { nu.play('wave'); W.npcTalkIn = 2.3; }
        if (!near && W.npcNear) nu.play('stop');
        W.npcNear = near;
        if (W.npcTalkIn !== undefined) { W.npcTalkIn -= dt; if (W.npcTalkIn <= 0) { W.npcTalkIn = undefined; if (W.npcNear) nu.play('talk'); } }
        const want = near ? Math.atan2(to.x, to.z) : .5; n.rotation.y += Math.atan2(Math.sin(want - n.rotation.y), Math.cos(want - n.rotation.y)) * Math.min(1, dt * 3);
        nu.anim(n, t, false, dt);
      }
      { // Rootback (mini-boss): plod about its spot; when Pip is near, turn, close in slowly, stomp every few seconds
        const R = W.rb, ru = R.userData; if (!ru.onStomp) ru.onStomp = () => { W.shake = .45; };
        const to = new V3().subVectors(pip.position, R.position).setY(0), dr = to.length(); let rm = false, rf = null;
        W.rbT -= dt; W.rbCD = Math.max(0, W.rbCD - dt);
        if (!ru.act) {
          if (dr < 10) { rf = to; if (dr > 6.5) { R.position.addScaledVector(to.clone().normalize(), .9 * dt); rm = true; } else if (W.rbCD <= 0) { ru.play('stomp'); W.rbCD = 3.2; } }
          else { const gg = new V3().subVectors(W.rbGoal, R.position).setY(0); if (gg.length() < .4) { if (W.rbT <= 0) { const r = Math.random() * 6.28; W.rbGoal.set(W.rbHome.x + Math.cos(r) * 4, 0, W.rbHome.z + Math.sin(r) * 4); W.rbT = 2 + Math.random() * 2; } } else { R.position.addScaledVector(gg.normalize(), .9 * dt); rf = gg; rm = true; } }
        }
        if (rf) { const want = Math.atan2(rf.x, rf.z); R.rotation.y += Math.atan2(Math.sin(want - R.rotation.y), Math.cos(want - R.rotation.y)) * Math.min(1, dt * 1.5); }
        ru.anim(R, t, rm, dt);
        const dp2 = new V3().subVectors(pip.position, R.position).setY(0), L2 = dp2.length(); if (L2 < 3.6 && L2 > 0) pip.position.copy(R.position).addScaledVector(dp2.multiplyScalar(1 / L2), 3.6);
      }
      { // Bramblehog (charger): wander; when Pip is near, telegraph, curl, roll at where Pip stood, uncurl, rest
        const h = W.hog, hu = h.userData, to = new V3().subVectors(pip.position, h.position).setY(0), dh = to.length(); let hm = false, hf = null;
        W.hogT -= dt; W.hogCD = Math.max(0, W.hogCD - dt);
        if (W.hogAI === 'wander') {
          if (dh < 7 && W.hogCD <= 0) { W.hogAI = 'tele'; W.hogT = .7; hu.play('telegraph'); }
          else { const gg = new V3().subVectors(W.hogGoal, h.position).setY(0); if (gg.length() < .3) { if (W.hogT <= 0) { const r = Math.random() * 6.28; W.hogGoal.set(W.hogHome.x + Math.cos(r) * 4, 0, W.hogHome.z + Math.sin(r) * 4); W.hogT = 1 + Math.random() * 2; } } else { h.position.addScaledVector(gg.normalize(), 1.3 * dt); hf = gg; hm = true; } }
        } else if (W.hogAI === 'tele') { hf = to; if (W.hogT <= 0) { W.hogAI = 'curl'; W.hogT = .35; W.hogDir = to.clone().normalize(); hu.play('roll'); } }
        else if (W.hogAI === 'curl') { if (W.hogT <= 0) { W.hogAI = 'roll'; W.hogT = Math.min(1.6, (dh + 2) / hu.rollSpeed); } }
        else if (W.hogAI === 'roll') { h.position.addScaledVector(W.hogDir, hu.rollSpeed * dt); for (const [x, z, r] of W.solids) if (Math.hypot(h.position.x - x, h.position.z - z) < r + .7) W.hogT = 0;
          if (W.hogT <= 0) { W.hogAI = 'uncurl'; W.hogT = .45; hu.play('uncurl'); } }
        else if (W.hogAI === 'uncurl') { if (W.hogT <= 0) { W.hogAI = 'wander'; W.hogCD = 2.2; W.hogT = 1; W.hogGoal.copy(h.position); } }
        h.position.x = THREE.MathUtils.clamp(h.position.x, -23, 23); h.position.z = THREE.MathUtils.clamp(h.position.z, -23, 23);
        if (hf) { const want = Math.atan2(hf.x, hf.z); h.rotation.y += Math.atan2(Math.sin(want - h.rotation.y), Math.cos(want - h.rotation.y)) * Math.min(1, dt * 6); }
        hu.anim(h, t, hm, dt);
      }
  // fixed-angle follow camera
  W.camPos.lerp(pip.position, Math.min(1, dt * 4));
  camera.position.copy(W.camPos).add(CAM_OFF); camera.lookAt(W.camPos.x, W.camPos.y + 1, W.camPos.z);
  if (W.shake > 0) { W.shake = Math.max(0, W.shake - dt); const a = W.shake * .5; camera.position.x += (Math.random() - .5) * a; camera.position.y += (Math.random() - .5) * a; }
  // occluder fade: test sightlines to Pip and (when engaged) the Thornbug
  segB.copy(pip.position).setY(1.1); segA.copy(camera.position);
  const engaged = dp < 7, bugP = bug.position.clone().setY(.6);
  for (const o of W.occluders) {
    const c = new V3(o.x, o.cy, o.z);
    let hide = segDist(c, segA, segB) < o.cr || segDist(new V3(o.x, 1, o.z), segA, segB) < .7;
    if (!hide && engaged) hide = segDist(c, segA, bugP) < o.cr || segDist(new V3(o.x, 1, o.z), segA, bugP) < .7;
    o.fade = THREE.MathUtils.lerp(o.fade, hide ? .28 : 1, Math.min(1, dt * 8));
    o.mat.userData.u.uFade.value = o.fade;
  }
  if (marker && marker.parent) { marker.userData.t += dt; marker.scale.setScalar(1 + marker.userData.t * 1.5); if (marker.userData.t > .5) marker.removeFromParent(); }
}

{ const r = document.createElement('div'); r.className = 'row'; r.id = 'actRow'; r.hidden = true;
  document.getElementById('animRow').after(r);
  r.onclick = e => { const b = e.target.closest('button'); if (!b || !current || !current.userData.play) return; current.userData.play(b.dataset.act); }; }
setMode('pip'); resize(); tick();
}
