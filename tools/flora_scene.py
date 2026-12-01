# ---- scene: plant the new props
rep("""      const mat = makeMat({ grain: 9 }); const m = mk(i, mat); m.position.set(x, 0, z); m.rotation.y = r() * 6.28; const s = .85 + r() * .35; m.scale.setScalar(s); g.add(m);
      if (isOcc) { occluders.push({ m, mat, x, z, cy: m.userData.canopy.y * s, cr: m.userData.canopy.r * s, fade: 1 }); solids.push([x, z, .45 * s]); } } };""",
"""      const mat = makeMat({ grain: 9 }); const m = mk(i, mat); m.position.set(x, 0, z); m.rotation.y = r() * 6.28; const s = .85 + r() * .35; m.scale.setScalar(s); g.add(m);
      if (m.userData.anim) flora.push(m);
      if (m.userData.foot) { const f = m.userData.foot, c = Math.cos(m.rotation.y), sn = Math.sin(m.rotation.y); solids.push([x + (c * f.x + sn * f.z) * s, z + (-sn * f.x + c * f.z) * s, f.r * .8 * s]); }
      if (isOcc) { occluders.push({ m, mat: m.userData.mat || mat, x, z, cy: m.userData.canopy.y * s, cr: m.userData.canopy.r * s, fade: 1 }); solids.push([x, z, (m.userData.trunkR ?? .45) * s]); } } };""")
rep("""  for (const [x, z, k] of fixed) { const mat = makeMat({ grain: 9 }); const m = k === 'oak' ? makeOak(77 + x) : makePine(55 + z, mat); if (k === 'oak') m.material = mat; m.position.set(x, 0, z); g.add(m); spots.push([x, z]); occluders.push({ m, mat, x, z, cy: m.userData.canopy.y, cr: m.userData.canopy.r, fade: 1 }); solids.push([x, z, .45]); }
  place((i, mat) => { const m = makeOak(100 + i); m.material = mat; return m; }, 9, 5, 24, true);
  place((i, mat) => makePine(200 + i, mat), 16, 6, 28, true);
  place((i, mat) => makeBush(300 + i, mat), 12, 3, 22, false);
  place((i, mat) => makeRock(400 + i, mat), 8, 3, 22, false);""",
"""  for (const [x, z, k] of fixed) { const m = k === 'oak' ? makeFloraOak() : makeFloraPine(); m.position.set(x, 0, z); m.scale.setScalar(.8); g.add(m); flora.push(m); spots.push([x, z]); occluders.push({ m, mat: m.userData.mat, x, z, cy: m.userData.canopy.y * .8, cr: m.userData.canopy.r * .8, fade: 1 }); solids.push([x, z, m.userData.trunkR * .8]); }
  place(() => makeFloraOak(), 7, 5, 24, true);
  place(() => makeFloraBirch(), 6, 5, 24, true);
  place(() => makeFloraPine(), 14, 6, 28, true);
  place(() => makeFloraFlowerBush(), 10, 3, 22, false);
  place(() => makeFloraMossyBoulder(), 4, 4, 22, false);
  place(() => makeFloraSmallRock(), 8, 3, 22, false);""")
rep("""  const g = new THREE.Group(), occluders = [], solids = [];""", """  const g = new THREE.Group(), occluders = [], solids = [], flora = [];""")
rep("world = { g, occluders, solids, pip, bug,", "world = { g, occluders, solids, pip, bug, flora,")
rep("""  pip.userData.anim(pip, t, moving, dt);""", """  pip.userData.anim(pip, t, moving, dt);
  for (const f of W.flora) f.userData.anim(f, t, false, dt);""")
