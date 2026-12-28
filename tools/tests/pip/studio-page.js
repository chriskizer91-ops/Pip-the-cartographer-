/* The page side of the studio: a floor, the sun, Pip, and pictures laid out as rows of frames (a contact sheet). */
{
  const cv = document.getElementById('cv'), R = new THREE.WebGLRenderer({ canvas: cv, antialias: true, preserveDrawingBuffer: true });
  R.outputColorSpace = THREE.SRGBColorSpace; R.shadowMap.enabled = true; R.shadowMap.type = THREE.PCFSoftShadowMap; R.autoClear = false;
  const scene = new THREE.Scene(); scene.background = new THREE.Color(0xa9c98a);
  const hemi = new THREE.HemisphereLight(0xcfe3ff, 0xb98f62, 1.7), sun = new THREE.DirectionalLight(0xffdfae, 3.1); sun.position.set(6, 9, 3); sun.castShadow = true;
  sun.shadow.mapSize.set(2048, 2048); sun.shadow.normalBias = .03; sun.shadow.bias = -.0004; Object.assign(sun.shadow.camera, { left: -9, right: 9, top: 9, bottom: -9, near: 1, far: 40 });
  scene.add(hemi, sun, sun.target);
  const g = new THREE.PlaneGeometry(80, 80, 40, 40).toNonIndexed(), c = new Float32Array(g.attributes.position.count * 3);
  for (let i = 0; i < c.length; i += 9) { const p = g.attributes.position, q = (Math.floor(p.getX(i / 3) / 2 + 100.01) + Math.floor(p.getY(i / 3) / 2 + 100.01)) % 2; for (let j = 0; j < 9; j += 3) c.set(q ? [.42, .56, .22] : [.38, .52, .2], i + j); }
  g.setAttribute('color', new THREE.BufferAttribute(c, 3)); const floor = new THREE.Mesh(g, new THREE.MeshLambertMaterial({ vertexColors: true })); floor.rotation.x = -Math.PI / 2; floor.receiveShadow = true; scene.add(floor);
  const shadows = o => o.traverse(m => { if (m.isMesh) m.castShadow = m.receiveShadow = true; });
  const S = window.STUDIO = { THREE, MODELS, PIPMOTION, R, scene, sun, hemi, floor, shadows, pip: null,
    newPip() { if (S.pip) scene.remove(S.pip); S.pip = MODELS.makePip(); shadows(S.pip); scene.add(S.pip); S.t = 0; return S.pip; },
    // one frame of the game's clock; `o` sets what the game would tell Pip (speed, air, vy ...)
    step(dt = 1 / 60, moving = false) { S.t += dt; const u = S.pip.userData; if (moving && u.speed) { const a = S.pip.rotation.y; S.pip.position.x += Math.sin(a) * u.speed * dt; S.pip.position.z += Math.cos(a) * u.speed * dt; } u.anim(S.pip, S.t, moving, dt); },
    cams: { game: [0, 34, 13.3, 40], close: [30, 14, 4.9, 40], side: [90, 6, 4.9, 40], front: [0, 6, 4.9, 40], back: [180, 24, 5.2, 40], q: [-35, 14, 4.9, 40] },
    // draws the scene into one tile; a camera is [yaw degrees round Pip, pitch, distance, fov]
    tile(col, row, cam, w, h, at) { const [yaw, pit, dist, fov] = typeof cam === 'string' ? S.cams[cam] : cam, C = new THREE.PerspectiveCamera(fov, w / h, .1, 200), p = at || S.pip.position, y = yaw * Math.PI / 180, q = pit * Math.PI / 180, ty = p.y + (at ? 0 : 1.25);
      C.position.set(p.x + Math.sin(y) * Math.cos(q) * dist, ty + Math.sin(q) * dist, p.z + Math.cos(y) * Math.cos(q) * dist); C.lookAt(p.x, ty, p.z);
      sun.position.set(p.x + 6, 9, p.z + 3); sun.target.position.set(p.x, 0, p.z); sun.target.updateMatrixWorld();
      const H = cv.height; R.setScissorTest(true); R.setViewport(col * w, H - (row + 1) * h, w, h); R.setScissor(col * w, H - (row + 1) * h, w, h); R.clear(); R.render(scene, C); },
    size(w, h) { R.setPixelRatio(1); R.setSize(w, h); R.setScissorTest(false); R.setClearColor(0); R.clear(); } };
}
