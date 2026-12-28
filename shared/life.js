/* ======================= shared/life.js =======================
   The small living things that make a place feel awake: butterflies over the grass, birds wheeling far off, petals and leaves
   on the breeze, chimney smoke, sparkles along the water's edge, mist over the mere, dust turning in the light by the mill,
   and glowing specks in the cave. Two draws in all, under 1,500 triangles, moved in the shader (LOOK.U.uClock), so they cost
   next to nothing. Nothing at all is made if the phone asks for reduced motion.
     LIFE.enter(W)        a level has loaded (shared/play.js)
     LIFE.frame(dt, W)    each frame: butterflies left far behind find a flower near Pip again; smoke only while there's a fire
     MOODS below says what each level has; CHIMNEY and DUST say where. */
const LIFE = (() => {
  const CALM = typeof matchMedia !== 'undefined' && matchMedia('(prefers-reduced-motion: reduce)').matches;
  const WINGS = [0xffd23e, 0xfff4e0, 0x6fb8f2, 0xff9a3c, 0xf2a0c8];
  const MOODS = {      // fly: butterflies, birds, leaf: [how many, their colours, size, fall speed, glow], spark, mist, speck: [how many, colours]
    rise:  { fly: 14, birds: 6, leaf: [18, [0xfff2f0, 0xf8c0d2, 0x9cc04a, 0xf6e07a], .13, .55, 0], spark: 170 },
    cove:  { fly: 9, birds: 7, leaf: [24, [0xf48ab0, 0xf8b2c8, 0xf2688e, 0xfff0ea], .16, .6, 0], spark: 260, wings: [0x46c8e0, 0xffd23e, 0xff7a4a] },
    mere:  { fly: 8, birds: 5, leaf: [12, [0xb8cc62, 0xdfe39a, 0xf6f2e2], .12, .4, 0], spark: 230, mist: 46, wings: [0x8ac0f0, 0xfff4e0, 0xb4a0f0] },
    amber: { fly: 5, birds: 5, leaf: [54, [0xf2922a, 0xe2661e, 0xf8c040, 0xc84a1c], .2, .85, .55], spark: 90, wings: [0xffb03a, 0xfff0c0] },
    deep:  { fly: 0, birds: 0, leaf: null, spark: 60, speck: [60, [0x7af0d8, 0x8ac8ff, 0xffd88a]] }
  };
  const CHIMNEY = { 'windmill-rise': [[24.4, 9.2, 189.5]], 'conch-cove-1': [[141.6, 29.1, 136.5]] };   // the top of each chimney, in metres
  const DUST = { 'windmill-rise': [[90, 24, 107, 11, 7]], 'conch-cove-1': [[131, 20, 138, 7, 5]] };       // x, floor, z, how wide, how high
  const seeded = s => () => { s = (s * 16807) % 2147483647; return s / 2147483647; };
  let solid = null, soft = null, flyN = 0, turn = 0, W0 = null;
  const col = new THREE.Color(), HAZE = 'float hz = smoothstep(uNear, uFar, length(wp - cameraPosition)); ';

  function inst(base, index, A, B, C) { const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(base, 3)); g.setIndex(index);
    for (const [n, a] of [['iA', A], ['iB', B], ['iC', C]]) g.setAttribute(n, new THREE.InstancedBufferAttribute(new Float32Array(a), 4)); g.instanceCount = A.length / 4; return g; }
  const uni = m => ({ uClock: LOOK.U.uClock, uSunDir: LOOK.U.uSunDir, uHaze: LOOK.U.uHaze, uNear: { value: m.near }, uFar: { value: m.far }, uFire: { value: 1 } });

  /* wings and leaves: one little shape of two halves on a fold. iA: home and a random number; iB: colour and kind
     (0 butterfly, 1 bird, 2 leaf); iC: size, fall speed, glow, when it appeared */
  const VS = `attribute vec4 iA, iB, iC; uniform float uClock, uNear, uFar; uniform vec3 uSunDir, uHaze; varying vec3 vC; varying float vHz;
mat3 turnY(float a) { float c = cos(a), s = sin(a); return mat3(c, 0., -s, 0., 1., 0., s, 0., c); }
vec3 flit(float t, float s) { return vec3(sin(t * 1.3 + s) * 2.3 + sin(t * 3.1 + s * 2.) * .6, sin(t * 2.1 + s * 3.) * .45, cos(t * 1.1 + s * 1.7) * 2.1 + sin(t * 2.7 + s) * .7); }
void main() { float s = iA.w * 43.7, k = iB.w, t = uClock; vec3 q = position, wp, n = vec3(0., 1., 0.); float size = iC.x, fold, yaw;
  if (k < .5) { float u = t * .42 + s; vec3 a = flit(u, s), b = flit(u + .06, s); yaw = atan(b.x - a.x, b.z - a.z); float rest = smoothstep(.55, .9, sin(t * .7 + s));
    fold = mix(.15 + 1.25 * abs(sin(t * 10.5 + s)), .75 + .1 * sin(t * 2.), rest); size *= smoothstep(0., .7, t - iC.w); wp = iA.xyz + a; wp.y += .22 * abs(sin(t * 10.5 + s)); size *= smoothstep(3., 6., length(wp - cameraPosition)); }
  else if (k < 1.5) { float r = 24. + 34. * iA.w, dir = iA.w > .5 ? 1. : -1., a = dir * t * (3.4 / r) + s; wp = iA.xyz + vec3(cos(a) * r, 3. * sin(t * .21 + s), sin(a) * r * .8); yaw = atan(-sin(a) * dir, cos(a) * dir * .8);
    float glide = smoothstep(-.2, .5, sin(t * .45 + s)); fold = mix(.55 * sin(t * 6. + s), .16, glide); q.z *= .62; q.x *= 1.25; }
  else { vec3 box = vec3(34., 15., 34.), seed = vec3(iA.w, fract(iA.w * 17.3), fract(iA.w * 91.7)), drift = vec3(.9 * t + .5 * sin(t * .8 + s), -iC.y * t, .35 * t + .6 * sin(t * .6 + s * 2.));
    vec3 e = mod(seed * box + drift - cameraPosition, box) - box * .5; wp = cameraPosition + e; vec3 f = 1. - smoothstep(vec3(.36), vec3(.5), abs(e) / box); size *= f.x * f.y * f.z * smoothstep(3., 5.5, length(e));
    yaw = t * (.6 + iA.w) + s; fold = .35 + .3 * sin(t * 1.7 + s); q.x *= .42; q.z *= .9; }
  float c = cos(fold), h = sin(fold); vec3 p = vec3(q.x * c, abs(q.x) * h, q.z); n = normalize(vec3(-sign(q.x) * h, c, 0.));
  if (k > 1.5) { float r = t * (1.1 + iA.w) + s, cr = cos(r), sr = sin(r); mat3 roll = mat3(1., 0., 0., 0., cr, sr, 0., -sr, cr); p = roll * p; n = roll * n; }
  mat3 R = turnY(yaw); p = R * p; n = R * n; wp += p * size; float l = abs(dot(n, uSunDir)), glint = k < .5 ? pow(l, 9.) * .9 : 0.;
  vC = iB.rgb * ((k > .5 && k < 1.5 ? .5 : .62) + .7 * l) * (1. - .28 * step(.7, abs(position.x)) * step(k, .5)) + glint * vec3(1., .95, .8) + iB.rgb * iC.z; ${HAZE} vHz = hz; gl_Position = projectionMatrix * viewMatrix * vec4(wp, 1.); }`;
  const FS = `uniform vec3 uHaze; varying vec3 vC; varying float vHz; void main() { gl_FragColor = vec4(mix(vC, uHaze, vHz * .85), 1.);
#include <colorspace_fragment>
}`;
  /* soft things: cards that face the camera. iA: home and a random number; iB: colour and kind (0 smoke, 1 mist, 2 sparkle,
     3 dust, 4 glowing speck); iC: size, and how far it wanders (across, up) */
  const VS2 = `attribute vec4 iA, iB, iC; uniform float uClock, uFire; uniform vec3 uSunDir; varying vec2 vP; varying vec4 vC; varying float vK;
void main() { float s = iA.w * 57.3, k = iB.w, t = uClock, a = 1.; vec3 wp = iA.xyz; vec2 sz = vec2(iC.x);
  if (k < .5) { float u = fract(t * .085 + iA.w); wp += vec3(u * u * 3.4 + .25 * sin(u * 9. + s), 6.2 * u, u * 1.1 + .2 * cos(u * 7. + s)); sz *= .45 + 2.1 * u; a = smoothstep(0., .07, u) * pow(1. - u, 1.25) * .82 * uFire; }
  else if (k < 1.5) { wp += vec3(3. * sin(t * .07 + s), .12 * sin(t * .3 + s), 2.4 * cos(t * .055 + s * 1.4)); sz = vec2(iC.x, iC.x * .2); a = .2 * (.55 + .45 * sin(t * .21 + s)) * smoothstep(6., 20., length(wp - cameraPosition)); }
  else if (k < 2.5) { float w = pow(max(0., sin(t * (.8 + iA.w) + s)), 14.); sz *= w * (.7 + .02 * min(40., length(wp - cameraPosition))); a = w; }
  else if (k < 3.5) { wp += vec3(sin(t * .19 + s) * iC.y, (fract(t * .02 + iA.w) - .0) * iC.z, cos(t * .16 + s * 1.9) * iC.y); a = .75 * sin(3.1416 * fract(t * .02 + iA.w)) * (.5 + .5 * sin(t * 1.3 + s)); }
  else { vec3 box = vec3(30., 13., 30.), seed = vec3(iA.w, fract(iA.w * 17.3), fract(iA.w * 91.7)), e = mod(seed * box + vec3(.25 * t + sin(t * .5 + s), .22 * t + .4 * sin(t * .9 + s), .7 * cos(t * .4 + s)) - cameraPosition, box) - box * .5;
    wp = cameraPosition + e; vec3 f = 1. - smoothstep(vec3(.34), vec3(.5), abs(e) / box); a = f.x * f.y * f.z * smoothstep(2.5, 5., length(e)) * (.45 + .55 * sin(t * 1.4 + s)); }
  vP = position.xy; vK = k; vC = vec4(iB.rgb, a); vec4 mv = viewMatrix * vec4(wp, 1.); mv.xy += position.xy * sz; if (a < .004) mv = vec4(0., 0., 9., 1.); gl_Position = projectionMatrix * mv; }`;
  const FS2 = `varying vec2 vP; varying vec4 vC; varying float vK; void main() { float d = length(vP), a, add = 0.; vec3 c = vC.rgb;
  if (vK < .5) { a = smoothstep(1., .72, d) * vC.a; c *= .8 + .26 * smoothstep(-.7, .7, vP.y - vP.x * .5); }
  else if (vK < 1.5) { a = max(0., 1. - d); a = a * a * (3. - 2. * a) * vC.a * 2.; }
  else if (vK < 2.5) { a = clamp(1.7 * (1. - sqrt(abs(vP.x)) - sqrt(abs(vP.y))), 0., 1.) + .5 * max(0., 1. - d * 4.); a *= vC.a; add = 1.; }
  else { a = max(0., 1. - d); a = (a * a * .9 + .9 * smoothstep(.34, .2, d)) * vC.a; add = 1.; }
  if (a < .004) discard; gl_FragColor = vec4(linearToOutputTexel(vec4(c, 1.)).rgb * a, a * (1. - add)); }`;

  // somewhere in the grass between r0 and r1 metres from (x, z), no more than a step or two up or down; false if ten tries miss
  const spot = { x: 0, y: 0, z: 0 };
  function grassy(W, x, z, y, r0, r1, rnd) { const [w, d] = W.size; for (let i = 0; i < 10; i++) { const a = rnd() * 6.283, r = r0 + (r1 - r0) * rnd(), px = x + Math.cos(a) * r, pz = z + Math.sin(a) * r; if (px < 2 || pz < 2 || px > w - 2 || pz > d - 2) continue;
      const h = W.surfAt(px, pz); if (h > 90 || Math.abs(h - y) > 7 || W.wetAt?.(px, pz) || (W.groundAt && W.groundAt(px, pz) !== 'grass')) continue; spot.x = px; spot.y = h; spot.z = pz; return true; } return false; }

  function enter(W) {
    for (const m of [solid, soft]) if (m) { m.geometry.dispose(); m.material.dispose(); m.removeFromParent(); } solid = soft = null; flyN = 0; W0 = W;
    if (CALM || !W || !W.size || typeof LOOK === 'undefined') return;
    const mood = MOODS[LOOK.moodId] || MOODS.rise, [w, d] = W.size, rnd = seeded(7 + w * 3 + d), p = W.pip.position, A = [], B = [], C = [], hex = (h, k) => { col.set(h); B.push(col.r, col.g, col.b, k); }, pick = l => l[Math.floor(rnd() * l.length)];
    for (let i = 0; i < mood.fly; i++) { if (!grassy(W, p.x, p.z, W.py, 5, 30, rnd)) { spot.x = p.x; spot.y = -60; spot.z = p.z; } A.push(spot.x, spot.y + 1.3 + rnd() * .9, spot.z, rnd()); hex(pick(mood.wings || WINGS), 0); C.push(.2 + .08 * rnd(), 0, 0, -9); flyN++; }
    const top = Math.max(24, ...[[.3, .3], [.5, .5], [.7, .3], [.5, .2]].map(([a, b]) => Math.min(60, W.surfAt(w * a, d * b))));
    for (let i = 0; i < mood.birds; i++) { A.push(w * (.35 + .3 * rnd()), top + 12 + 10 * rnd(), d * (.25 + .35 * rnd()), rnd()); hex(i % 3 ? 0xf6f2ea : 0x6a6470, 1); C.push(.85 + .4 * rnd(), 0, 0, -9); }
    if (mood.leaf) { const [n, cols, size, fall, glow] = mood.leaf; for (let i = 0; i < n; i++) { A.push(0, 0, 0, rnd()); hex(pick(cols), 2); C.push(size * (.75 + .6 * rnd()), fall * (.7 + .6 * rnd()), glow, -9); } }
    const U = uni(LOOK.mood);
    if (A.length) { solid = new THREE.Mesh(inst([0, 0, .55, 0, 0, -.45, .9, 0, .85, 1, 0, .1, .7, 0, -.7, -.9, 0, .85, -1, 0, .1, -.7, 0, -.7], [0, 2, 3, 0, 3, 1, 1, 3, 4, 0, 6, 5, 0, 1, 6, 1, 7, 6], A, B, C), new THREE.ShaderMaterial({ uniforms: U, vertexShader: VS, fragmentShader: FS, side: THREE.DoubleSide })); solid.name = 'life: wings and leaves'; }
    A.length = B.length = C.length = 0;
    for (const [x, y, z] of CHIMNEY[W.id] || []) for (let i = 0; i < 9; i++) { A.push(x, y, z, i / 9); hex(i % 2 ? 0xf4ece0 : 0xe4dad0, 0); C.push(.52, 0, 0, 0); }
    // the water's edge: dry ground on one side, or open water a little way out
    if (mood.spark || mood.mist) { let n = 0, m = 0; for (let i = 0; i < 6000 && (n < (mood.spark || 0) || m < (mood.mist || 0)); i++) { const x = 1 + Math.floor(rnd() * (w - 2)), z = 1 + Math.floor(rnd() * (d - 2)); if (!W.isWater(x, z)) continue; const edge = !W.isWater(x + 1, z) || !W.isWater(x - 1, z) || !W.isWater(x, z + 1) || !W.isWater(x, z - 1), y = W.surfAt(x, z); if (y > 90) continue;
        if (n < (mood.spark || 0) && (edge || rnd() < .12)) { A.push(x + rnd(), y + .1, z + rnd(), rnd()); hex(mood.speck ? 0x9adcff : 0xfff2cc, 2); C.push(.42 + .3 * rnd(), 0, 0, 0); n++; }
        if (m < (mood.mist || 0) && !edge && y < 10) { A.push(x, y + .75, z, rnd()); hex(0xf2f8fa, 1); C.push(9 + 7 * rnd(), 0, 0, 0); m++; } } }
    for (const [x, y, z, r, h] of DUST[W.id] || []) for (let i = 0; i < 34; i++) { A.push(x + (rnd() - .5) * 2 * r, y + .2, z + (rnd() - .5) * r, rnd()); hex(0xffe2a0, 3); C.push(.07 + .05 * rnd(), 1.4, h, 0); }
    if (mood.speck) for (let i = 0; i < mood.speck[0]; i++) { A.push(0, 0, 0, rnd()); hex(pick(mood.speck[1]), 4); C.push(.13 + .1 * rnd(), 0, 0, 0); }
    if (A.length) { soft = new THREE.Mesh(inst([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], [0, 1, 2, 0, 2, 3], A, B, C), new THREE.ShaderMaterial({ uniforms: U, vertexShader: VS2, fragmentShader: FS2, transparent: true, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor })); soft.name = 'life: smoke, mist and sparkles'; soft.renderOrder = 5; }
    for (const m of [solid, soft]) if (m) { m.frustumCulled = false; m.userData.noShadow = true; m.userData.cast = false; W.group.add(m); }
    turn = 0;
  }
  // one butterfly looked at each frame: too far behind, it's let go and another flutters up near Pip
  function frame(dt, W) {
    if (W !== W0 || !W) return; turn++;
    if (solid && flyN) { const i = turn % flyN, a = solid.geometry.attributes.iA, c = solid.geometry.attributes.iC, p = W.pip.position; if (Math.hypot(a.array[i * 4] - p.x, a.array[i * 4 + 2] - p.z) > 36 || Math.abs(a.array[i * 4 + 1] - W.py) > 14) if (grassy(W, p.x, p.z, W.py, 11, 30, Math.random)) { a.array[i * 4] = spot.x; a.array[i * 4 + 1] = spot.y + 1.2 + Math.random(); a.array[i * 4 + 2] = spot.z; c.array[i * 4 + 3] = LOOK.U.uClock.value; a.needsUpdate = c.needsUpdate = true; } }
    if (soft && turn % 40 === 0) { let on = 1; for (const s of W.sounds || []) if (s.k === 'spot_chimney' && s.on) on = s.on() ? 1 : 0; soft.material.uniforms.uFire.value = on; }
  }
  return { enter, frame, MOODS, CALM, get meshes() { return [solid, soft]; } };
})();
