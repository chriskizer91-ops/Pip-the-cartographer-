/* ======================= shared/grass.js =======================
   Living grass round the camera: a few thousand little faceted tufts, some in flower, that stay put in the world while the
   patch of them moves with the camera. One draw. It grows only where the ground is painted grass (LAND's paint map),
   never on paths, stone, water, decks or the brink of a drop; it sways in the breeze and bends away from Pip's feet.

     GRASS.build(L, { flowers, density })   a mesh for LAND.room (made there); GRASS.frame(camPos, pip) each frame */
const GRASS = (() => {
  const BLADES = 5; let U = null;
  function tuft() {   // blades fan out from the root; each is two facets, bent; the last vertex colour channel is height
    const P = [], K = []; const h1 = LAND.h1;
    for (let b = 0; b < BLADES; b++) { const a = b / BLADES * 6.283 + h1(b, 3), r = .05 + .11 * h1(b, 7), len = .3 + .34 * h1(b, 11), lean = .1 + .22 * h1(b, 5), w = .035 + .02 * h1(b, 2), cx = Math.cos(a), cz = Math.sin(a), px = -cz * w, pz = cx * w, x = cx * r, z = cz * r, mx = x + cx * lean * .4, mz = z + cz * lean * .4, tx = x + cx * lean * 1.25, tz = z + cz * lean * 1.25;
      const v = (X, Y, Z, k) => { P.push(X, Y, Z); K.push(k, b / BLADES); };
      v(x - px, 0, z - pz, 0); v(x + px, 0, z + pz, 0); v(mx + px * .8, len * .55, mz + pz * .8, .55); v(x - px, 0, z - pz, 0); v(mx + px * .8, len * .55, mz + pz * .8, .55); v(mx - px * .8, len * .55, mz - pz * .8, .55); v(mx - px * .8, len * .55, mz - pz * .8, .55); v(mx + px * .8, len * .55, mz + pz * .8, .55); v(tx, len, tz, 1); }
    // the flower: five petals and a heart on a stem's end; shrunk away on tufts that aren't in flower (K.y >= 2)
    for (let p = 0; p < 5; p++) { const a = p / 5 * 6.283, b = a + .95, R = .105, y = .5; for (const [X, Y, Z] of [[0, y, 0], [Math.cos(b) * R, y + .035, Math.sin(b) * R], [Math.cos(a) * R, y + .035, Math.sin(a) * R]]) { P.push(X, Y, Z); K.push(1, X || Z ? 2 : 3); } }
    return [P, K];
  }
  function build(L, { density = 1, reach } = {}) {
    if (!L.paint || !L.paint.list.includes(LAND.TILE.grass)) return null;
    const phone = typeof matchMedia !== 'undefined' && matchMedia('(pointer: coarse)').matches, R = reach || (phone ? 24 : 32), n = Math.round((phone ? 5200 : 10500) * density), { W, D, G, WET, DECK, WALK, KD, FLOOR } = L;
    // a little map for the shader: ground height, and how well grass grows (0 none, .5 thin, 1 thick)
    const px = new Float32Array(W * D * 4), I = (x, z) => z * W + x, gch = L.paint.chan[LAND.TILE.grass];
    LAND.shaped(L);
    for (let z = 0; z < D; z++) for (let x = 0; x < W; x++) { const i = I(x, z), o = i * 4, c = L.CY; px[o] = c[o]; px[o + 1] = c[o + 1]; px[o + 2] = c[o + 2]; let grow = !WET[i] && !DECK[i] && WALK[i] === G[i] && L.paint.one[i] === gch ? 1 : 0;
      if (grow) { let near = 9; for (const [a, b] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { const X = x + a, Z = z + b; if (X < 0 || Z < 0 || X >= W || Z >= D) continue; const j = I(X, Z); if (L.paint.one[j] !== gch || WET[j]) near = 1; } if (near === 1) grow = .75; }
      px[o + 3] = grow ? grow * 100 + c[o + 3] - 0 : -1000; px[o + 3] = grow ? c[o + 3] + (grow === 1 ? 2000 : 1000) : -1000; }
    const map = new THREE.DataTexture(px, W, D, THREE.RGBAFormat, THREE.FloatType); map.magFilter = map.minFilter = THREE.NearestFilter; map.needsUpdate = true;
    const [P, K] = tuft(), g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('kk', new THREE.Float32BufferAttribute(K, 2)); g.setAttribute('normal', new THREE.Float32BufferAttribute(P.map((_, i) => i % 3 === 1 ? 1 : 0), 3));
    const A = new Float32Array(n * 4); for (let i = 0; i < n; i++) { A[i * 4] = LAND.h1(i, 1.7) * R * 2; A[i * 4 + 1] = LAND.h1(i * 1.3, 9.1) * R * 2; A[i * 4 + 2] = LAND.h1(i, 4.4); A[i * 4 + 3] = LAND.h1(i * 2.1, 6.6); }
    g.setAttribute('iA', new THREE.InstancedBufferAttribute(A, 4)); g.instanceCount = n;
    U = { uMap: { value: map }, uCentre: { value: new THREE.Vector2() }, uR: { value: R }, uSizeG: { value: new THREE.Vector2(W, D) }, uPip: { value: new THREE.Vector3() }, uNoise: { value: LAND.noise() }, uTime: LAND.TIME };
    const m = new THREE.MeshLambertMaterial({ side: THREE.DoubleSide });
    m.onBeforeCompile = sh => { Object.assign(sh.uniforms, U, LOOK.U);
      sh.vertexShader = sh.vertexShader.replace('#include <common>', `#include <common>
attribute vec2 kk; attribute vec4 iA; uniform sampler2D uMap, uNoise; uniform vec2 uCentre, uSizeG; uniform float uR, uTime; uniform vec3 uPip, uGrassA, uGrassB, uSunDir; varying vec3 vCol; varying float vH;`)
        .replace('#include <begin_vertex>', `vec2 c2 = uCentre - uR, at = c2 + mod(iA.xy - c2, uR * 2.); vec2 cell = floor(at), f = at - cell; vec4 mp = texelFetch(uMap, ivec2(clamp(cell, vec2(0.), uSizeG - 1.)), 0); bool inside = at.x > 0. && at.y > 0. && at.x < uSizeG.x && at.y < uSizeG.y;
vec4 ns = textureLod(uNoise, at * .0185, 0.), n2 = textureLod(uNoise, at * .045 + .3, 0.); float thick = mp.w > 1500. ? 1. : mp.w > 500. ? .55 : 0., h3 = mp.w - (mp.w > 1500. ? 2000. : 1000.);
float y0 = mix(mix(mp.x, mp.y, f.x), mix(mp.z, h3, f.x), f.y), edge = smoothstep(uR, uR * .72, length(at - uCentre));
float s = inside && thick > 0. && iA.z < thick * (.25 + .95 * smoothstep(.25, .75, n2.x)) ? (.62 + .75 * iA.w) * edge * (.72 + .5 * n2.y) : 0.;
float bloom = step(.93 - .12 * smoothstep(.5, .8, n2.z), fract(iA.w * 13.7)); if (kk.y > 1.5) s *= bloom;
float ca = cos(iA.z * 40.), sa = sin(iA.z * 40.); vec3 tp = position; if (kk.y > 1.5) tp.y += .12; tp.xz = mat2(ca, -sa, sa, ca) * tp.xz; vec3 transformed = tp * s;
float gust = sin(uTime * 1.3 + at.x * .22 + at.y * .17) * .5 + .5, k2 = kk.x * kk.x; transformed.xz += k2 * s * (vec2(.10, .05) * (gust * 1.6 - .3) + .03 * sin(uTime * 3.1 + iA.z * 20.));
vec2 aw = at - uPip.xz; float dp = length(aw), push = (1. - smoothstep(.25, .95, dp)) * step(abs(uPip.y - y0), 1.2); transformed.xz += aw / max(dp, .05) * push * k2 * .4; transformed.y *= 1. - .55 * push;
transformed += vec3(at.x, y0 - .03, at.y); vH = kk.x;
vec3 g = mix(uGrassB, uGrassA, smoothstep(.18, .8, ns.x * .75 + ns.y * .35)); vCol = g * mix(vec3(.62, .66, .6), vec3(1.42, 1.34, 1.12), kk.x) * (.86 + .28 * fract(kk.y * 7.3 + iA.z * 5.));
if (kk.y > 1.5) { float q = floor(fract(iA.z * 91.) * 4.); vCol = kk.y > 2.5 ? vec3(1., .72, .12) : q < 1. ? vec3(1., .93, .84) : q < 2. ? vec3(1., .78, .2) : q < 3. ? vec3(.98, .42, .52) : vec3(.52, .62, 1.); }`)
        .replace('#include <beginnormal_vertex>', 'vec3 objectNormal = vec3(0., 1., 0.);');
      sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vCol; varying float vH;').replace('#include <color_fragment>', 'diffuseColor.rgb *= vCol;').replace('#include <normal_fragment_begin>', '#include <normal_fragment_begin>\nnormal = normalize(vNormal);'); };
    m.customProgramCacheKey = () => 'grass1';
    const mesh = new THREE.Mesh(g, m); mesh.frustumCulled = false; mesh.name = 'grass'; mesh.userData.cast = false; mesh.receiveShadow = true; mesh.userData.noTap = true; return mesh;
  }
  const _d = new THREE.Vector3();
  function frame(camera, focus, pip) { if (!U) return; camera.getWorldDirection(_d); const l = Math.hypot(_d.x, _d.z) || 1, k = U.uR.value * .62; U.uCentre.value.set(focus.x + _d.x / l * k, focus.z + _d.z / l * k); U.uPip.value.copy(pip); }
  // no grass on these squares (bare paper lies there), or let it grow again: bare([square, ...], true | false)
  function bare(cells, on) { if (!U) return; const t = U.uMap.value, a = t.image.data; for (const i of cells) { const o = i * 4 + 3; if (on) { if (a[o] > 500) a[o] = -a[o]; } else if (a[o] < -1000.5) a[o] = -a[o]; } t.needsUpdate = true; }
  return { build, frame, bare, clear() { U = null; } };
})();
