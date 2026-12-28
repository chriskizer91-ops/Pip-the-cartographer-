/* ======================= shared/look.js =======================
   The light, the sky and the sharpness of the picture (Dec 2026, the once-over).

   Christopher's ask: "a faceted like low poly aesthetic but elevating the visual detail". The picture to aim at is his
   own concept, art/reference/concept/tropical_cove_concept.png: a warm sun from the side, real cast shadows with a cool
   tint, and hills that fade into haze.

     LOOK.start({ renderer, scene, camera, canvas, wrap })   once, from PLAY.create
     LOOK.enter(W)                                           a level has loaded: its mood (sky, sun, haze), and every
                                                             model in it is dressed for the light (LOOK.dress)
     LOOK.frame(dt, focus, reach)                            every frame: the shadows follow Pip, the sky follows the camera
     LOOK.size()                                             the drawing size for the window
     LOOK.setQuality('auto' | 'high' | 'light' | 'retro')    Options; kept on the phone. auto = as sharp as the phone can
                                                             keep smooth (it watches the frame rate and adjusts).
                                                             retro = the old chunky pixels.
   Moods are chosen by the level's journey id, or its room type; see MOODS. The painted skies and far mountains are
   Christopher's own, full size (tools/look/make_art.py). */
const LOOK = (() => {
  const V3 = THREE.Vector3, ART = (typeof window !== 'undefined' && window.__LOOKART) || { tiles: [], moods: {} };
  /* sun: where it stands (x east, y up, z south); warm / cool: its colour and the colour of the shade; haze: what far
     things fade into, from near to far metres; grass: the sunny and the deep green; lit: how strongly light falls on painted models */
  const MOODS = {
    rise:  { art: 'rise',  sun: [-.62, .74, .42], sunC: 0xffe6b8, sunI: 3.35, sky: 0xc4dcff, bounce: 0xcdb27a, hemiI: 2.05, haze: 0xb4d6ea, near: 60, far: 420, hazeMax: .9, grass: [0xa9b94c, 0x6d8f3e], glow: 0xfff2cf },
    cove:  { art: 'cove',  sun: [-.66, .70, .36], sunC: 0xffe0a6, sunI: 3.45, sky: 0xbfdcff, bounce: 0xe0bd84, hemiI: 2.05, haze: 0xa9d3e4, near: 60, far: 430, hazeMax: .9, grass: [0xb0bd49, 0x648c41], glow: 0xfff0c4 },
    mere:  { art: 'mere',  sun: [-.55, .60, .55], sunC: 0xffeccb, sunI: 2.9, sky: 0xc9e2f2, bounce: 0xb9bd93, hemiI: 2.3, haze: 0xc3e0e6, near: 34, far: 300, hazeMax: .92, grass: [0x9db25c, 0x5a8557], glow: 0xf6fbff },
    amber: { art: 'amber', sun: [-.72, .58, .42], sunC: 0xffd29a, sunI: 3.5, sky: 0xd6d2ea, bounce: 0xd2a468, hemiI: 2.2, haze: 0xf6cf9c, near: 46, far: 340, hazeMax: .9, grass: [0xc9b04c, 0x8f9440], glow: 0xffdca0 },
    deep:  { art: 'dusk',  sun: [-.40, .86, .30], sunC: 0xa9c4ff, sunI: 3.0, sky: 0x9db4ff, bounce: 0x5a6cb0, hemiI: 3.6, haze: 0x26386f, near: 22, far: 170, hazeMax: .96, grass: [0x5f9a8a, 0x35607a], glow: 0x9fc4ff, cave: true },
    // the first lesson's own light: the cove's, with his clouds standing lower, over the arch, and the far cliffs bluer (sky: times round, how high the picture reaches, how far it is turned, where it starts to fade)
    lesson: { art: 'cove', sun: [-.66, .70, .36], sunC: 0xffe0a6, sunI: 3.45, sky: 0xbfdcff, bounce: 0xe0bd84, hemiI: 2.05, haze: 0xacd0ea, near: 58, far: 360, hazeMax: .9, grass: [0xb0bd49, 0x648c41], glow: 0xfff0c4, dome: [3, .37, .11, .955], range: .07 }
  };
  const TYPE_MOOD = { clover_meadow: 'rise', mirror_creek: 'mere', amber_woods: 'amber', glowcap_hollow: 'deep', windmill_ridge: 'rise' };
  const KEY = 'pip.look.v1';
  let R = null, scene = null, camera = null, canvas = null, wrap = null, sun = null, hemi = null, dome = null, mood = MOODS.rise, moodId = 'rise';
  let quality = 'auto', scale = 1.5, frameT = 0, frameN = 0, slow = 0, fast = 0, beat = 0;
  try { quality = localStorage.getItem(KEY) || 'auto'; } catch (e) { /* the default */ }
  const askQ = typeof location !== 'undefined' && (location.search.match(/[?&]look=(\w+)/) || [])[1]; if (askQ) quality = askQ;
  // shared by every shader that needs the light: the ground, the water, the grass
  const U = { uSunDir: { value: new V3(-.6, .7, .4).normalize() }, uSunC: { value: new THREE.Color(1, 1, 1) }, uHaze: { value: new THREE.Color() }, uGrassA: { value: new THREE.Color() }, uGrassB: { value: new THREE.Color() }, uGlowC: { value: new THREE.Color() }, uClock: { value: 0 }, uCaveK: { value: 0 } };
  const COARSE = typeof matchMedia !== 'undefined' ? matchMedia('(pointer: coarse)') : null, coarse = () => !!COARSE && COARSE.matches;   // (kept, not asked anew every picture)

  /* ---------- three.js's own haze and shadow, retuned once for everything ----------
     Haze: eases in and never quite covers a thing, so far hills stay readable shapes. Shadow: four samples blended (crisp
     but not jagged, and cheap on a phone), melting away at the edge of the area it covers. */
  THREE.ShaderChunk.fog_fragment = `#ifdef USE_FOG
  { float hz = clamp((vFogDepth - fogNear) / (fogFar - fogNear), 0., 1.); hz = 1. - (1. - hz) * (1. - hz); gl_FragColor.rgb = mix(gl_FragColor.rgb, fogColor, hz * .93); }
#endif`;
  { const c = THREE.ShaderChunk.shadowmap_pars_fragment, a = c.indexOf('#if defined( SHADOWMAP_TYPE_PCF )'), b = c.indexOf('#elif', a);
    if (a > 0 && b > a) THREE.ShaderChunk.shadowmap_pars_fragment = c.slice(0, a) + `#if defined( SHADOWMAP_TYPE_PCF )
			vec2 st = shadowCoord.xy * shadowMapSize - .5, sf = fract(st), px = 1. / shadowMapSize, sb = (floor(st) + .5) * px;
			float s00 = texture2DCompare(shadowMap, sb, shadowCoord.z), s10 = texture2DCompare(shadowMap, sb + vec2(px.x, 0.), shadowCoord.z), s01 = texture2DCompare(shadowMap, sb + vec2(0., px.y), shadowCoord.z), s11 = texture2DCompare(shadowMap, sb + px, shadowCoord.z);
			shadow = mix(mix(s00, s10, sf.x), mix(s01, s11, sf.x), sf.y);
			vec2 se = abs(shadowCoord.xy - .5) * 2.; shadow = mix(shadow, 1., smoothstep(.82, .98, max(se.x, se.y)));
		` + c.slice(b); }

  /* three.js works out every part's place afresh for every picture, though nearly all of a level never moves. Here a part whose
     position, turn, size and parent are what they were is left alone (its children too, unless something above it moved). */
  { const same = THREE.Object3D.prototype; same.updateMatrix = function () { const p = this.position, q = this.quaternion, s = this.scale, c = this._was || (this._was = [NaN, 0, 0, 0, 0, 0, 0, 0, 0, 0, null]);
      if (c[0] === p.x && c[1] === p.y && c[2] === p.z && c[3] === q._x && c[4] === q._y && c[5] === q._z && c[6] === q._w && c[7] === s.x && c[8] === s.y && c[9] === s.z && c[10] === this.parent) return;
      c[0] = p.x; c[1] = p.y; c[2] = p.z; c[3] = q._x; c[4] = q._y; c[5] = q._z; c[6] = q._w; c[7] = s.x; c[8] = s.y; c[9] = s.z; c[10] = this.parent; this.matrix.compose(p, q, s); this.matrixWorldNeedsUpdate = true; }; }

  // three.js grumbles in the console when a shape that is loose triangles already is asked to be; several makers ask to be sure
  { const g = THREE.BufferGeometry.prototype, was = g.toNonIndexed; g.toNonIndexed = function () { return this.index === null ? this : was.call(this); }; }

  function start(o) {
    ({ renderer: R, scene, camera, canvas, wrap } = o);
    R.toneMapping = THREE.NeutralToneMapping; R.toneMappingExposure = 1.06;
    R.shadowMap.enabled = true; R.shadowMap.type = THREE.PCFShadowMap; R.shadowMap.autoUpdate = false;
    hemi = new THREE.HemisphereLight(0xffffff, 0xffffff, 2); scene.add(hemi);
    sun = new THREE.DirectionalLight(0xffffff, 3); sun.castShadow = true; sun.shadow.bias = -.0011; sun.shadow.normalBias = .09; scene.add(sun, sun.target);
    dome = makeDome(); scene.add(dome);
    applyQuality(); setMood('rise');
  }

  /* ---------- the sky: his painted sky wrapped round, his mountains on the horizon, a glow round the sun ---------- */
  const texLoad = url => { const t = new THREE.TextureLoader().load(url); t.colorSpace = THREE.SRGBColorSpace; t.wrapS = THREE.RepeatWrapping; t.wrapT = THREE.ClampToEdgeWrapping; t.anisotropy = 4; t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; return t; };
  const BLANK = (() => { const t = new THREE.DataTexture(new Uint8Array([0, 0, 0, 0]), 1, 1); t.needsUpdate = true; return t; })();
  function makeDome() {
    const m = new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, depthTest: false, fog: false, uniforms: { tSky: { value: BLANK }, tMtn: { value: BLANK }, uTop: { value: new THREE.Color(0x4aa8f0) }, uLow: { value: new THREE.Color(0xe8f4e4) }, uMA: { value: 9 }, uHas: { value: 0 }, uDome: { value: new THREE.Vector4(2, .72, 0, .86) }, uRange: { value: .13 }, ...U },
      vertexShader: 'varying vec3 vD; void main() { vD = position; vec4 p = projectionMatrix * vec4(mat3(viewMatrix) * position, 1.); gl_Position = p.xyww; }',
      fragmentShader: `varying vec3 vD; uniform sampler2D tSky, tMtn; uniform vec3 uTop, uLow, uHaze, uSunDir, uGlowC; uniform float uMA, uHas, uClock, uCaveK, uRange; uniform vec4 uDome;
void main() { vec3 d = normalize(vD); float az = atan(d.x, -d.z) / 6.2831853 + .5, el = asin(clamp(d.y, -1., 1.));
  float v = clamp((el + .02) / uDome.y, 0., 1.);                                     // the picture covers from the horizon to about 40 degrees up, so his clouds are in view
  float az2 = (az + uDome.z) * uDome.x + uClock * .0004; vec2 dx = dFdx(vec2(az2, v)), dy = dFdy(vec2(az2, v)); if (abs(dx.x) > .5) dx.x = 0.; if (abs(dy.x) > .5) dy.x = 0.;
  vec3 c = mix(mix(uLow, uTop, sqrt(v)), textureGrad(tSky, vec2(az2, v), dx, dy).rgb, uHas * (1. - smoothstep(uDome.w, 1., v))); c = mix(c, uTop, smoothstep(uDome.w, 1., v));
  c = mix(c, uHaze, (1. - smoothstep(-.02, .2, el)) * .75);
  float s = max(0., dot(d, uSunDir)); c += uGlowC * (pow(s, 90.) * .55 + pow(s, 9.) * .16) * (1. - uCaveK);
  // the far mountains: three times round, their picture as tall as its own shape says
  float mh = 6.2831853 / 3. / uMA * .92, mv = (el + .035) / mh; vec2 mu = vec2(az * 3. + uRange, mv);
  vec2 mdx = dFdx(mu), mdy = dFdy(mu); if (abs(mdx.x) > .5) mdx.x = 0.; if (abs(mdy.x) > .5) mdy.x = 0.;
  if (mv < 1.) { vec4 m = textureGrad(tMtn, vec2(mu.x, clamp(mv, .004, .996)), mdx, mdy); m.a *= uHas; c = mix(c, mix(m.rgb, uHaze, .34 + .4 * (1. - smoothstep(.0, .6, mv))), m.a); }
  if (el < -.03) c = mix(c, uHaze, smoothstep(-.03, -.08, el));
  gl_FragColor = vec4(c, 1.);
#include <colorspace_fragment>
}` });
    const b = new THREE.Mesh(new THREE.SphereGeometry(1, 48, 32), m); b.frustumCulled = false; b.renderOrder = -100; b.name = 'sky'; return b;
  }
  const loaded = {};
  function setMood(id) {
    moodId = MOODS[id] ? id : 'rise'; mood = MOODS[moodId];
    U.uSunDir.value.set(...mood.sun).normalize(); U.uSunC.value.set(mood.sunC); U.uHaze.value.set(mood.haze); U.uGrassA.value.set(mood.grass[0]); U.uGrassB.value.set(mood.grass[1]); U.uGlowC.value.set(mood.glow); U.uCaveK.value = mood.cave ? 1 : 0;
    sun.color.set(mood.sunC); sun.intensity = mood.sunI; hemi.color.set(mood.sky); hemi.groundColor.set(mood.bounce); hemi.intensity = mood.hemiI;
    const a = ART.moods && ART.moods[mood.art], u = dome.material.uniforms; u.uDome.value.set(...(mood.dome || [2, .72, 0, .86])); u.uRange.value = mood.range ?? .13;
    if (a && !mood.cave) { const T = loaded[mood.art] ||= { sky: texLoad(a.sky), mtn: texLoad(a.mtn.src) }; u.tSky.value = T.sky; u.tMtn.value = T.mtn; u.uMA.value = a.mtn.aspect; u.uTop.value.setRGB(...a.top.map(v => v / 255), THREE.SRGBColorSpace); u.uLow.value.setRGB(...a.low.map(v => v / 255), THREE.SRGBColorSpace); u.uHas.value = 1; }
    else { u.uHas.value = 0; u.uTop.value.set(mood.cave ? 0x0c1230 : 0x4aa8f0); u.uLow.value.set(mood.haze); }
  }
  function enter(W) {
    const j = W.journey, id = MOODS[j] ? j : TYPE_MOOD[W.moodType] || 'rise'; setMood(W.mood || id);
    scene.background = null; scene.fog = new THREE.Fog(mood.haze, mood.near, mood.far); dress(W.group); beat = 0;
  }

  /* ---------- dressing models for the light ----------
     How much of the sun and the shade falls on Christopher's painted models is set in src/app.js (SIT). Here, everything casts a shadow except see-through things, glows and the land itself. */
  const seen = new WeakSet();
  function dress(root) {
    root.traverse(o => { if (!o.isMesh || o.userData.noShadow) return; const ms = Array.isArray(o.material) ? o.material : [o.material];
      let solid = true;
      for (const m of ms) { if (m.transparent || m.isShaderMaterial || m.isMeshBasicMaterial || m.blending === THREE.AdditiveBlending || m.depthWrite === false) solid = false;
        if (seen.has(m)) continue; seen.add(m); }
      if (o.userData.cast !== undefined) o.castShadow = o.userData.cast; else if (solid) o.castShadow = true;
      if (solid) o.receiveShadow = true; });
  }

  /* ---------- how sharp ----------
     The picture is drawn at `scale` times the page's own pixels. auto starts high and steps down (never below 1) if the
     phone can't keep about 45 pictures a second, and up again if it has room. */
  const maxScale = () => Math.min(typeof devicePixelRatio === 'number' ? devicePixelRatio : 1, quality === 'light' ? 1.15 : quality === 'high' ? 2.4 : coarse() ? 1.9 : 2);
  function applyQuality() {
    const q = quality, sh = q === 'light' ? 1024 : 2048; scale = maxScale(); slow = fast = 0;
    if (sun && sun.shadow.mapSize.x !== sh) { sun.shadow.mapSize.set(sh, sh); sun.shadow.map?.dispose(); sun.shadow.map = null; }
    if (canvas) canvas.style.imageRendering = q === 'retro' ? 'pixelated' : 'auto';
  }
  function setQuality(q) { quality = ['auto', 'high', 'light', 'retro'].includes(q) ? q : 'auto'; try { localStorage.setItem(KEY, quality); } catch (e) { /* kept for this visit */ } applyQuality(); onSize?.(); }
  let onSize = null;
  function size(w, h) { if (quality === 'retro') { const k = Math.max(360 / h, 240 / w); return [Math.round(w * k), Math.round(h * k)]; } return [Math.round(w * scale), Math.round(h * scale)]; }
  function watch(dt) {
    if (quality !== 'auto' || dt <= 0) return; frameT += dt; frameN++; if (frameT < 1.5) return; const fps = frameN / frameT; frameT = 0; frameN = 0;
    if (fps < 44) { slow++; fast = 0; } else if (fps > 56) { fast++; slow = 0; } else slow = fast = 0;
    if (slow >= 2 && scale > 1) { scale = Math.max(1, scale - .2); slow = 0; onSize?.(); } else if (fast >= 6 && scale < maxScale()) { scale = Math.min(maxScale(), scale + .1); fast = 0; onSize?.(); }
  }

  /* every frame: the shadow's square is centred a little ahead of Pip, moved in whole shadow pixels so edges don't crawl */
  const _c = new V3(), _r = new V3(), _u = new V3(), _d = new V3(), _q = new THREE.Matrix4();
  function frame(dt, focus, reach = 34) {
    U.uClock.value += dt; watch(dt);
    const s = sun.shadow, cam = s.camera, half = Math.min(80, reach), d = U.uSunDir.value;
    if (Math.abs(cam.right - half) > .5) { cam.left = cam.bottom = -half; cam.right = cam.top = half; cam.near = 1; cam.far = 260; cam.updateProjectionMatrix(); }
    const px = cam.right * 2 / s.mapSize.x;
    camera.getWorldDirection(_d); _d.y = 0; _d.normalize(); _c.copy(focus).addScaledVector(_d, cam.right * .5);
    _q.lookAt(d, _r.set(0, 0, 0), THREE.Object3D.DEFAULT_UP); _r.setFromMatrixColumn(_q, 0); _u.setFromMatrixColumn(_q, 1);
    const a = _c.dot(_r), b = _c.dot(_u); _c.addScaledVector(_r, Math.round(a / px) * px - a).addScaledVector(_u, Math.round(b / px) * px - b);
    sun.target.position.copy(_c); sun.position.copy(_c).addScaledVector(d, 130); sun.target.updateMatrixWorld();
    // phones redraw the shadows every other picture: nothing moves far in 16 ms
    if (quality !== 'light' && !coarse() || beat++ % 2 === 0) R.shadowMap.needsUpdate = true;
  }
  /* ---------- the warm-up, behind the loading sheet ----------
     The first time a thing is seen, the phone has to build its shaders and send its shape and paint to the graphics chip:
     that is the hitch when the first foe or the first spark appears. So everything in the level, hidden things and effects
     too, is drawn once in a few dots in the corner. extra: models that are not in the scene yet (items, blades). */
  async function warm(extra = []) {
    const was = [], put = new THREE.Group(); for (const m of extra) if (!m.parent) put.add(m); scene.add(put);
    scene.traverse(o => { if (o === scene || o.isLight) return; was.push([o, o.visible, o.frustumCulled]); o.visible = true; o.frustumCulled = false; });
    const back = () => { for (const [o, v, c] of was) { o.visible = v; o.frustumCulled = c; } for (const m of put.children.slice()) put.remove(m); put.removeFromParent(); };
    try {
      // the shaders are built side by side where the browser can, for a few seconds at most
      if (R.compileAsync && R.extensions.has('KHR_parallel_shader_compile')) await Promise.race([R.compileAsync(scene, camera).catch(() => {}), new Promise(r => setTimeout(r, 6000))]);
      const s = new THREE.Vector4(); R.getViewport(s); R.setViewport(0, 0, 4, 4); const once = R.shadowMap.needsUpdate; R.shadowMap.needsUpdate = true;
      const ob = scene.onBeforeRender, oa = scene.onAfterRender; scene.onBeforeRender = scene.onAfterRender = () => {};   // (play.js hides far folk as a picture is drawn: not in this one)
      try { R.render(scene, camera); } finally { scene.onBeforeRender = ob; scene.onAfterRender = oa; }
      R.shadowMap.needsUpdate = once; R.setViewport(s);
    } finally { back(); }
  }
  // after the graphics chip was lost and came back: the shadows' picture is made anew
  function fresh() { if (sun) { sun.shadow.map?.dispose(); sun.shadow.map = null; } R.shadowMap.enabled = true; R.shadowMap.autoUpdate = false; R.shadowMap.needsUpdate = true; }
  if (typeof window !== "undefined") window.LOOK_TEST = { get sun() { return sun; }, Frustum: THREE.Frustum, Raycaster: THREE.Raycaster };
  return { start, enter, warm, fresh, dress, frame, size, setMood, setQuality, MOODS, U, ART,
    get quality() { return quality; }, get scale() { return scale; }, get mood() { return mood; }, get moodId() { return moodId; }, get sun() { return sun; }, get hemi() { return hemi; }, get dome() { return dome; }, set onSize(f) { onSize = f; } };
})();
