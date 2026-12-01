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
  return m;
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
