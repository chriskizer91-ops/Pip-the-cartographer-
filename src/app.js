import * as THREE from 'three';
{
const TEX = window.__TEX;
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

/* ---- faces: pixel art painted per expression, projected onto the front facets ---- */
const FACE3 = { x0: -1.25, y0: -.08, w: 2.5, h: 1.04, W: 150, H: 104 }; // x is the angle around the head (radians)
const EXPR = ['neutral', 'happy', 'determined', 'hurt', 'surprised', 'worried', 'smug', 'blink'];
function paintFace3(expr) {
  const cv = document.createElement('canvas'); cv.width = FACE3.W; cv.height = FACE3.H;
  const g = cv.getContext('2d');
  const px = x => Math.round((x - FACE3.x0) / FACE3.w * FACE3.W), py = y => Math.round((FACE3.y0 + FACE3.h - y) / FACE3.h * FACE3.H);
  const dot = (x, y, c, w = 1, h = 1) => { g.fillStyle = c; g.fillRect(Math.round(x), Math.round(y), w, h); };
  const ell = (cx, cy, rx, ry, c, keep) => { for (let y = -ry; y <= ry; y++) for (let x = -rx; x <= rx; x++) if ((x / rx) ** 2 + (y / ry) ** 2 <= 1 && (!keep || keep(cx + x, cy + y))) dot(cx + x, cy + y, c); };
  const curve = (cx, cy, hw, f, c, th = 2) => { for (let t = -1; t <= 1.0001; t += .04) dot(cx + t * hw, cy + f(t), c, th, th); };
  const INK = '#2a1009', rx = 10, ry = 12, eyeY = py(.54);
  const eye = (sx, kind) => {
    const cx = px(sx * .42), cy = eyeY;
    if (kind === 'closedUp') { curve(cx, cy + 2, rx - 1, t => -(1 - t * t) * 6, INK, 3); return; }
    if (kind === 'closedDown') { curve(cx, cy, rx - 1, t => (1 - t * t) * 4, INK, 2); dot(cx + sx * rx, cy - 1, INK, 2, 2); return; }
    if (kind === 'chevron') { for (let i = 0; i <= 8; i++) { dot(cx + sx * (8 - i), cy - 7 + i * .85, INK, 3, 2); dot(cx + sx * (8 - i), cy + 7 - i * .85, INK, 3, 2); } return; }
    const cut = { angry: y => y > cy - ry * .35 + 0, half: y => y > cy - ry * .05, squint: y => y > cy - ry * .25 }[kind] || null;
    const keep = cut ? (x, y) => cut(y) : null;
    ell(cx, cy, rx + 1, ry + 1, INK, keep);
    ell(cx, cy, rx - 1, ry - 1, '#fff8ec', keep);
    ell(cx - sx * 1, cy + 1, rx - 3, ry - 2, '#3a160b', keep);
    ell(cx - sx * 1, cy + 5, rx - 5, ry - 7, '#7d3b1d', keep);
    if (!cut || kind === 'squint') { dot(cx + sx * 3 - 2, cy - 8, '#ffffff', 4, 5); dot(cx - sx * 4 - 1, cy + 5, '#fff3e2', 2, 2); }
    else dot(cx + sx * 3 - 2, cy - 2, '#ffffff', 3, 3);
    if (cut) { const yl = { angry: cy - ry * .35, half: cy - ry * .05, squint: cy - ry * .25 }[kind]; for (let x = -rx - 1; x <= rx + 1; x++) dot(cx + x, yl - 1 + (kind === 'angry' ? -sx * x * .25 : 0), INK, 1, 3); }
    else { for (let x = -rx; x <= rx; x++) { const t = x / rx; dot(cx + x, cy - (ry + 1) * Math.sqrt(Math.max(0, 1 - t * t)) - 1, INK, 1, 2); } dot(cx + sx * (rx + 1), cy - ry + 2, INK, 2, 2); }
  };
  const brow = (sx, kind) => {
    const cx = px(sx * .42), cy = eyeY - ry - 7;
    if (kind === 'angry') curve(cx, cy + 3, 8, t => t * sx * 3.5, INK, 3);
    else if (kind === 'worried') curve(cx, cy + 1, 8, t => -t * sx * 3, '#5a2a18', 2);
    else if (kind === 'high') curve(cx, cy - 3, 8, t => -(1 - t * t) * 3, '#5a2a18', 2);
    else if (kind === 'flat') curve(cx, cy + 2, 8, t => 0, '#5a2a18', 2);
    else curve(cx, cy, 7, t => -(1 - t * t) * 3, '#5a2a18', 1);
  };
  const mx = px(0), my = py(.245);
  const mouth = kind => {
    if (kind === 'omega') { curve(mx - 4, my, 4, t => (1 - t * t) * 2.5, INK, 2); curve(mx + 4, my, 4, t => (1 - t * t) * 2.5, INK, 2); }
    else if (kind === 'smile') curve(mx, my, 9, t => (1 - t * t) * 3, INK, 2);
    else if (kind === 'open') { ell(mx, my + 3, 8, 6, INK, (x, y) => y >= my); ell(mx, my + 3, 6, 4, '#d9545e', (x, y) => y >= my + 1); ell(mx, my + 6, 4, 2, '#f29aa2'); }
    else if (kind === 'fang') { ell(mx, my + 2, 6, 5, INK, (x, y) => y >= my - 1); ell(mx, my + 2, 4, 3, '#d9545e', (x, y) => y >= my); dot(mx - 3, my, '#ffffff', 2, 2); }
    else if (kind === 'o') { ell(mx, my + 2, 4, 5, INK); ell(mx, my + 2, 2, 3, '#d9545e'); }
    else if (kind === 'wavy') { for (let x = -8; x <= 8; x++) dot(mx + x, my + 1 + Math.round(Math.sin(x * .9) * 1.6), INK, 1, 2); }
  };
  const F = {
    neutral: ['open', 'open', 'arc', 'none'], happy: ['closedUp', 'closedUp', 'high', 'open'], determined: ['angry', 'angry', 'angry', 'fang'],
    hurt: ['squint', 'chevron', 'worried', 'wavy'], surprised: ['open', 'open', 'high', 'o'], worried: ['open', 'open', 'worried', 'wavy'],
    smug: ['half', 'half', 'flat', 'none'], blink: ['closedDown', 'closedDown', 'arc', 'none']
  }[expr];
  for (const sx of [-1, 1]) {
    eye(sx, sx < 0 ? F[0] : F[1]); brow(sx, F[2]);
    const bx = px(sx * .78), by = py(.39);
    ell(bx, by, 8, 4, 'rgba(240,128,118,.5)');
    for (let i = -1; i <= 1; i++) for (let k = 0; k < 5; k++) dot(bx + i * 4 + k - 2, by + 2 - k, '#e0645c');
  }
  mouth(F[3]);
  const t = new THREE.CanvasTexture(cv); t.colorSpace = THREE.SRGBColorSpace; t.magFilter = t.minFilter = THREE.NearestFilter; t.generateMipmaps = false;
  return t;
}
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
let PIP_MAT = null, PIP_FACE_MAT = null;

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

function pipInit() {
  if (PIP_MAT) return;
  ATLAS = tex('atlas', 1); ATLAS.wrapS = ATLAS.wrapT = THREE.ClampToEdgeWrapping;
  FACES = {}; for (const e of EXPR) FACES[e] = paintFace3(e);
  PIP_MAT = makePipMat(false); PIP_FACE_MAT = makePipMat(true);
}

function makePip() {
  pipInit();
  const root = new THREE.Group(), rig = new THREE.Group(); root.add(rig);
  const J = {}; let tris = 0, pieces = 0;
  const grp = (name, parent, pos) => { const g = new THREE.Group(); g.position.set(...pos); parent.add(g); J[name] = g; g.userData.rest = g.position.clone(); return g; };
  const put = (g, b, mat = PIP_MAT) => { g.add(b.mesh(mat)); tris += b.tris; pieces++; };
  const dirQ = (x, y, z) => new Q().setFromUnitVectors(UP, new V3(x, y, z).normalize());

  /* ---------------- torso: longer, slightly pear-shaped ---------------- */
  const prof = [[0, -.1], [.31, -.08], [.42, .02], [.46, .15], [.44, .3], [.37, .44], [.27, .55], [0, .6]];
  const torsoR = y => { for (let i = 1; i < prof.length; i++) if (y <= prof[i][1]) { const [r0, y0] = prof[i - 1], [r1, y1] = prof[i]; return r0 + (r1 - r0) * (y - y0) / (y1 - y0); } return 0; };
  const surfZ = (x, y, side = 1) => side * (.84 * Math.sqrt(Math.max(.002, torsoR(y) ** 2 - x * x)) + .027);
  const body = grp('body', rig, [0, .8, 0]);
  { const b = new TB(1);
    b.add(new THREE.LatheGeometry(prof.map(([r, y]) => new THREE.Vector2(r, y)), 16), P.orange, { scl: [1, 1, .84], vary: .07, shade: (c, n) => (n.z > .35 && c.x < .12 && c.x > -.36 && c.y > -.06 && c.y < .4 + c.x * .3) ? P.cream : (n.y < -.6 ? P.orangeD : null) });
    // big cream belly, offset to his right like the concept
    // scarf: two thick faceted wraps + a long hanging tail on his left with fringe
    b.add(new THREE.TorusGeometry(.3, .145, 6, 16), P.teal, { pos: [0, .52, 0], rot: [Math.PI / 2, 0, 0], scl: [1.03, .92, 1], vary: .13 });
    b.add(new THREE.TorusGeometry(.25, .115, 6, 14), P.teal, { pos: [.01, .63, -.01], rot: [Math.PI / 2 - .14, 0, .25], scl: [1, .9, 1], vary: .13 });
    const tailPts = [[.15, .5, .39], [.17, .38, .41], [.18, .26, .41], [.185, .14, .405]];
    for (let i = 0; i < 3; i++) b.box(tailPts[i], tailPts[i + 1], .2 - i * .006, .07, P.teal, { vary: .12 });
    for (let i = 0; i < 5; i++) { const x = .105 + i * .04; b.box([x, .145, .405], [x + .006, .05, .405], .026, .045, P.tealD, { vary: 0 }); }
    // strap: right shoulder → across chest → left hip, and around the back
    const pts = [], back = [];
    for (let i = 0; i <= 8; i++) { const t = i / 8, x = -.27 + t * .52, y = .57 - t * .52; pts.push([x, y, surfZ(x, y)]); back.push([x, y, surfZ(x, y, -1)]); }
    for (let i = 0; i < 8; i++) { b.box(pts[i], pts[i + 1], .068, .026, P.leather, { vary: 0 }); b.box(back[i], back[i + 1], .068, .026, P.leather, { vary: 0 }); }
    const bk = pts[2];
    for (const [w, h, x, y] of [[.11, .022, 0, .044], [.11, .022, 0, -.044], [.022, .11, .044, 0], [.022, .11, -.044, 0]])  // square gold buckle frame
      b.add(new THREE.BoxGeometry(w, h, .03), P.gold, { pos: new V3(x, y, 0).applyAxisAngle(FWD, .78).add(new V3(bk[0], bk[1], bk[2] + .014)).toArray(), rot: [0, 0, .78] });
    b.add(new THREE.BoxGeometry(.018, .06, .03), P.goldD, { pos: [bk[0], bk[1], bk[2] + .03], rot: [0, 0, .78] });
    // satchel on the left hip, turned to the front-side; flap, tongue, rivet
    const sq = new Q().setFromEuler(new E(0, .4, 0)), so = new V3(.27, .0, .3);
    const at = (x, y, z) => new V3(x, y, z).applyQuaternion(sq).add(so).toArray();
    b.add(new THREE.BoxGeometry(.4, .32, .16, 2, 2, 1), P.leather, { pos: at(0, 0, 0), quat: sq, deform: v => { if (v.y < 0) v.x *= .94; } });
    b.add(new THREE.BoxGeometry(.41, .16, .175, 2, 1, 1), P.leatherL, { pos: at(0, .1, .005), quat: sq, deform: v => { if (v.y < 0 && v.z > 0) v.z += .01; } });
    b.add(new THREE.BoxGeometry(.13, .09, .02), P.leatherL, { pos: at(0, .01, .095), quat: sq });
    b.add(new THREE.OctahedronGeometry(.038), P.gold, { pos: at(0, .015, .112) });
    b.add(new THREE.BoxGeometry(.04, .1, .03), P.leather, { pos: at(-.13, .17, -.02), quat: sq });
    put(body, b); }

  /* ---------------- head: hexagonal front outline, V jaw, kite plan view ---------------- */
  const head = grp('head', rig, [0, 1.44, 0]); head.scale.setScalar(1.08);
  { const hb = new TB(3);
    hb.add(new THREE.SphereGeometry(1, 14, 10), P.orange, {
      pos: [0, .46, 0], scl: [.58, .54, .53], vary: .09,
      deform: v => {
        const ax = Math.abs(v.x);
        if (v.y > .2) v.y = .2 + (v.y - .2) * (.62 + .45 * Math.max(0, 1 - ax * 1.4));       // broad crown, low central peak
        v.x *= 1 + .16 * Math.exp(-(((v.y + .12) / .4) ** 2)) - .3 * Math.max(0, -v.y - .4); // widest at the cheeks, V jaw
        if (v.y < -.66) v.y = -.66 - (-v.y - .66) * .35;
        if (v.z > 0) { v.z *= 1 + .3 * Math.max(0, .15 - v.y) * Math.max(0, 1 - ax * 1.5); v.z *= 1 - .14 * ax; }
        else v.z *= 1.14;
      },
      shade: (c, n) => (c.y < .5 && n.z > -.25) ? P.cream : (n.y < -.55 ? P.orangeD : null)
    });
    const shell = hb.mesh(PIP_FACE_MAT); head.add(shell); tris += hb.tris; pieces++;
    const b = new TB(4);
    // snout: orange bridge from between the eyes to the nose, cream sides and underside (from the side-profile art)
    const T = [0, .41, .9], Bv = [0, .62, .5], Lu = [-.17, .5, .5], Ru = [.17, .5, .5], Ls = [-.22, .32, .47], Rs = [.22, .32, .47], Cn = [0, .27, .52], U = [0, .345, .8], Lm = [-.1, .44, .72], Rm = [.1, .44, .72];
    const mz = [[Bv, Lu, Lm, P.orange], [Bv, Lm, T, P.orange], [Bv, T, Rm, P.orange], [Bv, Rm, Ru, P.orange],
      [Lu, Ls, Lm, P.cream], [Lm, Ls, U, P.cream], [Lm, U, T, P.cream], [Ru, Rm, Rs, P.cream], [Rm, U, Rs, P.cream], [Rm, T, U, P.cream],
      [Ls, Cn, U, P.cream], [Cn, Rs, U, P.cream]];
    for (const [a, c, d, col] of mz) b.add(tri(a, c, d, [0, .42, .35]), col, { vary: .08, shade: (cc, n) => (col === P.orange && n.y < .2) ? P.orangeD : null });
    // nose: a dark downward triangle capping the tip
    const N1 = [-.08, .455, .87], N2 = [.08, .455, .87], N3 = [0, .36, .885], N4 = [0, .43, .94];
    for (const [a, c, d] of [[N1, N3, N4], [N3, N2, N4], [N1, N4, N2], [N1, N2, N3]]) b.add(tri(a, c, d, [0, .42, .87]), P.nose, { vary: 0, shade: (cc, n) => n.y > .5 ? 0x5a3326 : null });
    for (const sx of [-1, 1]) {
      // ears: wide-based flattened pyramids, dark tip + dark outer edge, cream cup with fur tufts
      const eq = new Q().setFromEuler(new E(-.05, 0, -sx * .14)).multiply(new Q().setFromAxisAngle(UP, Math.PI / 4));
      b.add(new THREE.ConeGeometry(.42, .98, 4, 5), P.orange, { pos: [sx * .32, 1.1, -.08], quat: eq, scl: [1, 1, .6],
        shade: (c, n, l) => (l.y > .14 || (l.y > -.05 && n.x * sx > .55) || (l.y > .02 && n.z < -.45)) ? P.brownD : null });
      b.add(new THREE.ConeGeometry(.28, .7, 4, 3), P.cream, { pos: [sx * .31, 1.04, .04], quat: eq, scl: [1, 1, .28] });
      for (const [dy, dx, sc, tl] of [[-.16, 0, 1, .35], [-.04, -sx * .04, .85, .6], [.06, sx * .02, .65, .2]])
        b.add(new THREE.ConeGeometry(.055 * sc, .26 * sc, 3), 0xfdf1de, { pos: [sx * .31 + dx, 1.04 + dy, .08], rot: [0, 0, -sx * tl], scl: [1, 1, .4], vary: 0 });
      // cheek fluff: two big flat points at the jaw line, two smaller behind (visible from the back)
      const spk = [[.62, .36, -.02, .19, .3, P.cream, -.4, .4], [.62, .52, -.06, .15, .24, P.orange, .05, .35], [.58, .4, -.3, .11, .24, P.orange, -.2, .55], [.52, .55, -.32, .08, .18, P.orangeD, .1, .6]];
      for (const [x, y, z, r, h, col, tilt, yaw] of spk) b.add(new THREE.ConeGeometry(r, h, 3), col, { pos: [sx * x, y, z], rot: [0, sx * yaw, -sx * (Math.PI / 2 - tilt)], scl: [1, 1, .45] });
    }
    // forelock: a bold flame of flat shards rising from the hairline, leaning left like the concept
    for (const [x, y, z, r, h, rz, rx, col] of [[-.06, .9, .34, .15, .5, .55, -.3, P.orangeL], [.1, .92, .3, .12, .38, -.5, -.3, P.orangeL], [.0, .98, .22, .1, .34, .1, -.45, P.orange], [-.2, .86, .32, .09, .28, 1.0, -.2, P.orange]])
      b.add(new THREE.ConeGeometry(r, h, 3), col, { pos: [x, y, z], rot: [rx, 0, rz], scl: [1, 1, .32], vary: .1 });
    put(head, b);
    // smile as thin geometry along each side of the snout (shown for the calm faces)
    const sm = new TB(5);
    for (const sx of [-1, 1]) {
      const A = new V3(sx * .1, .44, .72), Bq = new V3(sx * .22, .32, .47), C = new V3(0, .345, .8);
      const nrm = new V3().subVectors(Bq, A).cross(new V3().subVectors(C, A)).normalize(); if (nrm.x * sx < 0) nrm.negate();
      const proj = p => { const v = new V3(...p); return v.addScaledVector(nrm, -v.clone().sub(A).dot(nrm) + .009).toArray(); };
      const pts = [[sx * .008, .35, .79], [sx * .055, .335, .75], [sx * .1, .338, .69], [sx * .145, .36, .62]].map(proj);
      for (let i = 0; i < 3; i++) sm.box(pts[i], pts[i + 1], .017, .012, P.nose, { vary: 0 });
    }
    const smile = sm.mesh(PIP_MAT); head.add(smile); J.smile = smile; tris += sm.tris; }

  /* ---------------- arms: longer, hands reach the hips ---------------- */
  for (const sx of [-1, 1]) {
    const S = sx < 0 ? 'L' : 'R';
    const arm = grp('arm' + S, rig, [sx * .4, 1.3, 0]);
    { const b = new TB(10); b.beam([0, .03, 0], [sx * .04, -.27, 0], .14, .13, 10, P.orange);
      b.add(new THREE.SphereGeometry(.14, 8, 6), P.orange, { pos: [0, 0, 0] }); put(arm, b); }
    const elbow = grp('elbow' + S, arm, [sx * .04, -.26, 0]);
    { const b = new TB(11); b.beam([0, .02, 0], [sx * .01, -.2, .02], .13, .125, 10, P.orange);
      // blocky mitten with a thumb
      b.add(new THREE.SphereGeometry(1, 10, 8), P.mitt, { pos: [sx * .01, -.3, .03], scl: [.14, .16, .15], deform: v => { v.x = Math.sign(v.x) * Math.abs(v.x) ** .8; v.z = Math.sign(v.z) * Math.abs(v.z) ** .8; if (v.y < -.6) v.y = -.6 - (-v.y - .6) * .5; } });
      b.add(new THREE.SphereGeometry(1, 7, 5), P.mitt, { pos: [-sx * .04, -.24, .14], scl: [.055, .085, .055] });
      b.add(new THREE.CylinderGeometry(.115, .12, .05, 10), P.bootD, { pos: [sx * .01, -.17, .025] });
      put(elbow, b); }
    J['hand' + S] = grp('hand' + S, elbow, [sx * .01, -.3, .05]);
  }
  /* ---------------- legs + cuffed boots ---------------- */
  for (const sx of [-1, 1]) {
    const S = sx < 0 ? 'L' : 'R';
    const leg = grp('leg' + S, rig, [sx * .18, .8, 0]);
    { const b = new TB(20); b.beam([0, .04, 0], [0, -.28, 0], .14, .13, 10, P.orange); put(leg, b); }
    const knee = grp('knee' + S, leg, [0, -.27, 0]);
    { const b = new TB(21);
      b.beam([0, .01, 0], [0, -.14, 0], .13, .125, 10, P.orange);
      b.add(new THREE.CylinderGeometry(.18, .175, .2, 12, 2), P.boot, { pos: [0, -.22, 0], vary: .1, shade: (c, n) => n.y > .5 ? P.bootD : null });
      b.add(new THREE.TorusGeometry(.18, .022, 3, 12), P.bootD, { pos: [0, -.125, 0], rot: [Math.PI / 2, 0, 0] });
      for (const a of [-.8, .8]) b.add(new THREE.SphereGeometry(.036, 5, 4), P.gold, { pos: [Math.sin(a) * .185, -.22, Math.cos(a) * .185] });
      b.add(new THREE.CylinderGeometry(.17, .205, .21, 12, 2), P.boot, { pos: [0, -.43, .07], scl: [1, 1, 1.42], vary: .1,
        deform: v => { if (v.z > 0 && v.y > -.05) v.y -= .07 * v.z / .2; }, shade: (c, n) => n.y < -.5 ? P.bootD : null });
      b.add(new THREE.CylinderGeometry(.21, .21, .035, 12), P.bootD, { pos: [0, -.52, .07], scl: [1, 1, 1.42] });
      put(knee, b); }
  }
  /* ---------------- tail: as big as the torso, rising from the hip up past his left side ---------------- */
  const tail = grp('tail', rig, [.1, .8, -.34]);
  { const b = new TB(30);
    const tp = [[.07, 0], [.18, .12], [.32, .36], [.4, .6], [.37, .84], [.27, 1.04], [.12, 1.2], [0, 1.3]].map(([r, y]) => new THREE.Vector2(r, y));
    const tq = dirQ(.55, .78, -.3);
    const tipShade = l => l.y > .8 + .09 * Math.sin(Math.atan2(l.x, l.z) * 4) ? P.cream : null;
    b.add(new THREE.LatheGeometry(tp, 14), P.orange, { quat: tq, vary: .1, shade: (c, n, l) => tipShade(l) });
    // spiky cream points at the tip edge
    for (let i = 0; i < 7; i++) { const a = i / 7 * Math.PI * 2, r = .3; const lp = new V3(Math.sin(a) * .36, .92, Math.cos(a) * .36), ld = new V3(Math.sin(a) * .7, 1, Math.cos(a) * .7).normalize();
      b.add(new THREE.ConeGeometry(.08, .22, 3), P.cream, { pos: lp.applyQuaternion(tq).toArray(), quat: tq.clone().multiply(new Q().setFromUnitVectors(UP, ld)), scl: [1, 1, .5] }); }
    put(tail, b); }

  const sword = makeSword(); sword.rotation.set(1.0, 0, 0); sword.scale.setScalar(1.3); J.handL.add(sword); J.sword = sword;
  root.userData = { J, rig, tris: tris + sword.userData.tris, pieces: pieces + 1, anim: animPip, loop: 'idle', act: null, actT: 0, face: 'neutral', blinkT: 2 };
  return root;
}

/* ---- animation: procedural idle/run + keyframed one-shots from the pose sheets ---- */
const ACTS = {
  attack: { dur: .55, face: 'determined', keys: [[0, {}], [.16, { armL: [0, 0, -2.4], elbowL: [0, 0, -.6], handL: [2.9, 0, 0], body: [-.05, -.45, 0], head: [0, -.2, 0], armR: [-.3, 0, .4] }],
    [.3, { armL: [-1.2, 0, -.15], elbowL: [0, 0, 0], handL: [1.77, 0, 0], body: [.18, .35, 0], legL: [-.45, 0, 0], kneeL: [.3, 0, 0], legR: [.35, 0, 0], armR: [.5, 0, .5], tail: [.2, .4, 0] }],
    [.42, { armL: [-.5, 0, .35], handL: [1.2, 0, 0], body: [.12, .5, 0], legL: [-.45, 0, 0], legR: [.35, 0, 0], armR: [.4, 0, .4] }], [.55, {}]] },
  roll: { dur: .62, face: 'happy', roll: true, keys: [[0, {}], [.1, { legL: [-1.3, 0, 0], kneeL: [1.9, 0, 0], legR: [-1.3, 0, 0], kneeR: [1.9, 0, 0], armL: [-1.4, 0, 0], armR: [-1.4, 0, 0], head: [.5, 0, 0], body: [.5, 0, 0] }],
    [.52, { legL: [-1.3, 0, 0], kneeL: [1.9, 0, 0], legR: [-1.3, 0, 0], kneeR: [1.9, 0, 0], armL: [-1.4, 0, 0], armR: [-1.4, 0, 0], head: [.5, 0, 0], body: [.5, 0, 0] }], [.62, {}]] },
  jump: { dur: .75, face: 'happy', hop: .9, keys: [[0, {}], [.08, { legL: [-.3, 0, 0], kneeL: [.6, 0, 0], legR: [-.3, 0, 0], kneeR: [.6, 0, 0] }],
    [.35, { legL: [-.9, 0, 0], kneeL: [1.3, 0, 0], legR: [-.4, 0, 0], kneeR: [1.0, 0, 0], armR: [-2.7, 0, .4], armL: [-.9, 0, -.4], tail: [-.4, 0, 0] }], [.65, { legL: [-.2, 0, 0], kneeL: [.4, 0, 0] }], [.75, {}]] },
  hurt: { dur: .55, face: 'hurt', keys: [[0, {}], [.1, { body: [-.35, 0, .1], head: [-.3, 0, .25], armL: [-.7, 0, -.7], armR: [-.7, 0, .7], legL: [.3, 0, 0], tail: [-.5, 0, 0] }], [.3, { body: [-.25, 0, .05], head: [-.2, 0, .2], armL: [-.5, 0, -.5], armR: [-.5, 0, .5] }], [.55, {}]] },
  victory: { dur: 1.6, face: 'happy', bounce: true, keys: [[0, {}], [.25, { armL: [0, 0, -1.45], elbowL: [0, 0, -1.5], handL: [2.14, 0, 0], armR: [-.5, 0, .6], elbowR: [-1.6, 0, 0], body: [-.12, 0, 0], head: [-.15, 0, .1], tail: [-.3, 0, 0] }],
    [1.35, { armL: [0, 0, -1.45], elbowL: [0, 0, -1.5], handL: [2.14, 0, 0], armR: [-.5, 0, .6], elbowR: [-1.6, 0, 0], body: [-.12, 0, 0], head: [-.15, 0, -.1], tail: [-.3, .3, 0] }], [1.6, {}]] }
};
const JOINTS = ['body', 'head', 'armL', 'elbowL', 'handL', 'armR', 'elbowR', 'legL', 'kneeL', 'legR', 'kneeR', 'tail'];
function pipPlay(m, name) { const u = m.userData; if (ACTS[name]) { u.act = name; u.actT = 0; } else u.loop = name; }
const sm = x => x * x * (3 - 2 * x);
function animPip(m, t, moving, dt) {
  const u = m.userData, J = u.J;
  const k = u.blend = THREE.MathUtils.lerp(u.blend || 0, (moving || u.loop === 'run') ? 1 : 0, Math.min(1, dt * 8));
  const s = Math.sin(t * 11), br = Math.sin(t * 2.2), pose = {};
  // base loop: idle breathing blended with the run cycle
  pose.legL = [s * .8 * k, 0, 0]; pose.legR = [-s * .8 * k, 0, 0];
  pose.kneeL = [Math.max(0, -Math.cos(t * 11)) * 1.1 * k + .05, 0, 0]; pose.kneeR = [Math.max(0, Math.cos(t * 11)) * 1.1 * k + .05, 0, 0];
  pose.armL = [-.15 - s * .35 * k, 0, -.1]; pose.elbowL = [-.55, 0, 0]; pose.handL = [0, 0, 0];
  pose.armR = [s * .9 * k, 0, .1 + .03 * br * (1 - k)]; pose.elbowR = [-.25 - .5 * k, 0, 0];
  pose.body = [.14 * k, 0, 0]; pose.head = [-.06 * k + .03 * br * (1 - k), 0, .04 * Math.sin(t * 1.3) * (1 - k)];
  pose.tail = [.1 * k, Math.sin(t * (k > .5 ? 11 : 2.5)) * (k > .5 ? .25 : .18), 0];
  let lift = Math.abs(Math.cos(t * 11)) * .07 * k + br * .012 * (1 - k), rollA = 0, face = 'neutral';
  // one-shot actions override the loop
  if (u.act) {
    const A = ACTS[u.act]; if (!u.freeze) u.actT += dt; const at = u.actT;
    if (at >= A.dur) u.act = null;
    else {
      let i = 0; while (i < A.keys.length - 2 && at > A.keys[i + 1][0]) i++;
      const [t0, p0] = A.keys[i], [t1, p1] = A.keys[i + 1], w = sm(THREE.MathUtils.clamp((at - t0) / (t1 - t0), 0, 1));
      const env = Math.min(1, at / .06, (A.dur - at) / .08);
      for (const j of JOINTS) { const a = p0[j] || [0, 0, 0], b = p1[j] || [0, 0, 0], base = pose[j] || [0, 0, 0];
        const key = [0, 1, 2].map(c => a[c] + (b[c] - a[c]) * w);
        pose[j] = (p0[j] || p1[j]) ? key.map((v, c) => base[c] * (1 - env) + v * env) : base.map(v => v * (1 - env)); }
      if (A.roll) rollA = sm(THREE.MathUtils.clamp((at - .08) / .46, 0, 1)) * Math.PI * 2;
      if (A.hop) lift = Math.max(0, Math.sin(Math.PI * THREE.MathUtils.clamp((at - .08) / .6, 0, 1))) * A.hop;
      if (A.bounce) lift = Math.abs(Math.sin(at * 7)) * .12 * Math.min(1, (A.dur - at) * 4);
      face = A.face;
    }
  }
  for (const j of JOINTS) J[j].rotation.set(...pose[j]);
  // roll around the belly, not the feet
  const C = new V3(0, .9, 0);
  u.rig.rotation.x = rollA; u.rig.position.copy(C).sub(C.clone().applyAxisAngle(new V3(1, 0, 0), rollA)); u.rig.position.y += lift + (rollA ? Math.sin(rollA / 2) * .25 : 0);
  // blinking
  u.blinkT -= dt; if (u.blinkT < 0) u.blinkT = 2.5 + Math.random() * 2.5;
  if (face === 'neutral' && u.blinkT < .12) face = 'blink';
  if (u.forceFace) face = u.forceFace;
  J.smile.visible = face === 'neutral' || face === 'blink' || face === 'smug';
  PIP_FACE_MAT.userData.u.uFace.value = FACES[face];
}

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
  const t = loader.load(TEX[key]); t.magFilter = THREE.NearestFilter; t.minFilter = THREE.NearestFilter; t.generateMipmaps = false;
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
  pip: { label: 'Pip', make: makePip, target: 1.35, dist: 6.9, budget: 5000, note: 'Built from your head and body turnarounds. Every facet is textured with your swatches, the face swaps between 8 pixel-art expressions, and the moves come from your pose sheets.' },
  blade: { label: 'Clover Blade', make: () => { pipInit(); return makeSword(); }, target: .2, dist: 2.3, budget: 400, note: 'Leaf blade with a green edge, clover-heart guard, wrapped grip and emerald pommel.' },
  bug: { label: 'Thornbug', make: makeThornbug, target: .45, dist: 6.5, budget: 1000, note: 'One shell piece, a head and six legs that walk in a tripod gait.' },
  oak: { label: 'Oak', make: () => makeOak(4), target: 2, dist: 10.5, budget: 1000, note: 'Six jittered icosphere blobs make the canopy. Upward faces get lit leaf colours.' },
  pine: { label: 'Pine', make: () => makePine(9), target: 1.9, dist: 10, budget: 300, note: 'Four stacked cones. Cheap enough to plant hundreds of them.' },
  scene: { label: 'Clover Hill', note: 'Tap the ground to walk, then Attack or Roll. Three sword hits knock the Thornbug out. The camera angle is fixed and follows Pip, trees in the way dither out, and the Thornbug never fades.' }
};
let mode = 'pip', current = null, walking = false, wire = false;
const orbit = { yaw: .5, pitch: .22, dist: 6, target: new V3() };

// ---- scene mode content ----
let world = null;
function buildWorld() {
  const g = new THREE.Group(), occluders = [], solids = [];
  const gr = tex('grass', 14);
  const gg = new THREE.PlaneGeometry(64, 64, 16, 16); gg.rotateX(-Math.PI / 2);
  const pa = gg.attributes.position; for (let i = 0; i < pa.count; i++) { const x = pa.getX(i), z = pa.getZ(i); const h = hashv(x, 0, z, 3); if (Math.hypot(x, z) > 6) pa.setY(i, h[1] * .5 + Math.max(0, Math.hypot(x, z) - 22) * .25); }
  const ground = new THREE.Mesh(gg, makeMat({ map: gr })); ground.material.color.set(GROUND_TINT); g.add(ground);
  const r = rng(42);
  const spots = [];
  const place = (mk, n, minR, maxR, isOcc) => { for (let i = 0; i < n; i++) { let x, z, ok, tries = 0; do { const a = r() * Math.PI * 2, d = minR + r() * (maxR - minR); x = Math.cos(a) * d; z = Math.sin(a) * d; ok = spots.every(s => Math.hypot(s[0] - x, s[1] - z) > 2.6); } while (!ok && ++tries < 30); spots.push([x, z]);
      const mat = makeMat({ grain: 9 }); const m = mk(i, mat); m.position.set(x, 0, z); m.rotation.y = r() * 6.28; const s = .85 + r() * .35; m.scale.setScalar(s); g.add(m);
      if (isOcc) { occluders.push({ m, mat, x, z, cy: m.userData.canopy.y * s, cr: m.userData.canopy.r * s, fade: 1 }); solids.push([x, z, .45 * s]); } } };
  // hand-placed trees right in the camera's sightline, so the fade shows straight away
  const fixed = [[.4, 5, 'oak'], [-3.5, 6.5, 'pine'], [4.5, 7.5, 'pine']];
  for (const [x, z, k] of fixed) { const mat = makeMat({ grain: 9 }); const m = k === 'oak' ? makeOak(77 + x) : makePine(55 + z, mat); if (k === 'oak') m.material = mat; m.position.set(x, 0, z); g.add(m); spots.push([x, z]); occluders.push({ m, mat, x, z, cy: m.userData.canopy.y, cr: m.userData.canopy.r, fade: 1 }); solids.push([x, z, .45]); }
  place((i, mat) => { const m = makeOak(100 + i); m.material = mat; return m; }, 9, 5, 24, true);
  place((i, mat) => makePine(200 + i, mat), 16, 6, 28, true);
  place((i, mat) => makeBush(300 + i, mat), 12, 3, 22, false);
  place((i, mat) => makeRock(400 + i, mat), 8, 3, 22, false);
  const pip = makePip(); g.add(pip);
  const bug = makeThornbug(); bug.position.set(-4, 0, -3); bug.scale.setScalar(1.15); g.add(bug);
  world = { g, occluders, solids, pip, bug, target: null, bugGoal: new V3(-4, 0, -3), bugWait: 0, camPos: new V3(0, 0, 0) };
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
    current = info.make(); stage.add(bigGround); stage.add(disc); stage.add(current);
    orbit.dist = info.dist; orbit.target.set(0, info.target, 0);
  }
  camera.updateProjectionMatrix();
  document.getElementById('walkBtn').hidden = m !== 'bug';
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
  name.textContent = MODELS[mode].label;
  if (mode === 'scene') { lab.textContent = 'Drawn this frame, against the 1,000,000 room ceiling'; return; }
  const d = current.userData.tris ?? current.userData.tris;
  t.textContent = d.toLocaleString() + ' triangles';
  const b = MODELS[mode].budget; bar.style.width = Math.min(100, d / b * 100) + '%';
  lab.textContent = `Budget ${b.toLocaleString()} · ${current.userData.pieces} piece${current.userData.pieces > 1 ? 's' : ''}`;
}

/* ======================= INPUT ======================= */
const pts = new Map(); let downAt = null, pinch0 = 0, dist0 = 0;
canvas.addEventListener('pointerdown', e => { canvas.setPointerCapture(e.pointerId); pts.set(e.pointerId, [e.clientX, e.clientY]); downAt = [e.clientX, e.clientY, performance.now()]; if (pts.size === 2) { const [a, b] = [...pts.values()]; pinch0 = Math.hypot(a[0] - b[0], a[1] - b[1]); dist0 = orbit.dist; } });
canvas.addEventListener('pointermove', e => {
  if (!pts.has(e.pointerId)) return; const prev = pts.get(e.pointerId); pts.set(e.pointerId, [e.clientX, e.clientY]);
  if (mode === 'scene') return;
  if (pts.size === 2) { const [a, b] = [...pts.values()]; const d = Math.hypot(a[0] - b[0], a[1] - b[1]); orbit.dist = THREE.MathUtils.clamp(dist0 * pinch0 / Math.max(1, d), 2.5, 22); return; }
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
canvas.addEventListener('wheel', e => { if (mode !== 'scene') { e.preventDefault(); orbit.dist = THREE.MathUtils.clamp(orbit.dist * (1 + e.deltaY * .001), 2.5, 22); } }, { passive: false });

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
  // Thornbug: wander, turn to face Pip when close (placeholder for utility AI)
  const toPip = new V3().subVectors(pip.position, bug.position).setY(0), dp = toPip.length();
  let bm = false, face = null;
  if (!bug.visible || W.bugVel) { /* stunned */ } else if (dp < 6) { face = toPip; if (dp > 2.4) { bug.position.addScaledVector(toPip.clone().normalize(), 1.4 * dt); bm = true; } }
  else { W.bugWait -= dt; const g = new V3().subVectors(W.bugGoal, bug.position).setY(0); if (g.length() < .3) { if (W.bugWait <= 0) { const r = Math.random() * Math.PI * 2; W.bugGoal.set(-4 + Math.cos(r) * 6, 0, -3 + Math.sin(r) * 6); W.bugWait = 1.5 + Math.random() * 2; } } else { bug.position.addScaledVector(g.normalize(), 1.1 * dt); face = g; bm = true; } }
  if (face) { const want = Math.atan2(face.x, face.z); bug.rotation.y += Math.atan2(Math.sin(want - bug.rotation.y), Math.cos(want - bug.rotation.y)) * Math.min(1, dt * 5); }
  // sword hits: knockback, flash, three hits and it poofs
  if (W.hitAt !== undefined) { W.hitAt -= dt; if (W.hitAt <= 0) { W.hitAt = undefined;
    const d = new V3().subVectors(bug.position, pip.position).setY(0), f = new V3(Math.sin(pip.rotation.y), 0, Math.cos(pip.rotation.y));
    if (bug.visible && d.length() < 2.9 && d.clone().normalize().dot(f) > .2) { W.bugVel = d.normalize().multiplyScalar(7); W.flash = .18; W.hits = (W.hits || 0) + 1;
      if (W.hits >= 3) { W.hits = 0; W.poof = .35; } } } }
  if (W.bugVel) { bug.position.addScaledVector(W.bugVel, dt); W.bugVel.multiplyScalar(Math.max(0, 1 - dt * 6)); if (W.bugVel.length() < .05) W.bugVel = null; }
  W.flash = Math.max(0, (W.flash || 0) - dt); MAT.bug.emissive.setRGB(W.flash > 0 ? .9 : 0, W.flash > 0 ? .25 : 0, W.flash > 0 ? .1 : 0);
  if (W.poof !== undefined) { W.poof -= dt; bug.scale.setScalar(Math.max(.01, 1.15 * W.poof / .35)); if (W.poof <= 0) { W.poof = undefined; bug.visible = false; W.respawn = 4; pipPlay(pip, 'victory'); } }
  if (W.respawn !== undefined) { W.respawn -= dt; if (W.respawn <= 0) { W.respawn = undefined; const r = Math.random() * 6.28; bug.position.set(pip.position.x + Math.cos(r) * 9, 0, pip.position.z + Math.sin(r) * 9); bug.scale.setScalar(1.15); bug.visible = true; W.bugGoal.copy(bug.position); } }
  bug.userData.anim(bug, t, bm, dt);
  // fixed-angle follow camera
  W.camPos.lerp(pip.position, Math.min(1, dt * 4));
  camera.position.copy(W.camPos).add(CAM_OFF); camera.lookAt(W.camPos.x, W.camPos.y + 1, W.camPos.z);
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

setMode('pip'); resize(); tick();
}
