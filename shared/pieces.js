/* ======================= shared/pieces.js =======================
   STAND-IN models for the dungeon pieces: chest, the five findables and the spike trap.
   The coin is the real one now, painted from Christopher's star coin (see coin() below).
   They are quick low-poly shapes in the colours of Christopher's item art (art/reference/items),
   built with the game's own mesh builder. The model conversation will replace them with sculpted,
   baked versions; the room file doesn't change when that happens, only these make() functions. */
const PIECES = (() => {
  const { B, makeMat } = MODELS;
  const C = { wood: 0x9a5a2a, woodD: 0x6e3a1a, gold: 0xe0aa22, goldD: 0xb8861a, ember: 0xe0502a, emberL: 0xffa040, cap: 0xa8642a,
    feather: 0x3fa9e8, featherL: 0xbfe8ff, copper: 0xb8661e, glow: 0x5ff0c0, thistle: 0xb04aa8, leaf: 0x4f9a3a, stone: 0x9a9a92, stoneD: 0x6f6f68, steel: 0xd8dcd6 };
  const glowMat = new THREE.MeshBasicMaterial({ vertexColors: true });
  function item(build, glow) {
    const g = new THREE.Group(), b = new B(3); build(b); const m = b.mesh(makeMat({ grain: 18, amt: .14 })); g.add(m);
    let tris = b.tris; if (glow) { const gb = new B(4); glow(gb); g.add(gb.mesh(glowMat)); tris += gb.tris; }
    g.userData = { tris, spin: true }; return g;
  }
  /* The coin: Christopher's painted star coin from the Clover Hill museum, as a real 3D coin about 1 m across
     (Dec 2 2026: "larger, brighter, more vibrant"). His painted face is on both sides, a band of his gold edge
     picture runs round the rim, and it is unlit, so it shines in shade as it does in the museum. One mesh with one
     material, so a level's coins are all one draw (shared/finds.js instances it). It floats at Pip's chest and
     play.js turns it. The picture: shared/coin-art.js, made by tools/coin-art.py (128 px face, colours lifted). */
  let coinGeo = null, coinMat = null;
  function coinKit() {
    if (coinGeo) return;
    const atlas = typeof COIN_ART !== 'undefined' ? COIN_ART : null,
      old = typeof window !== 'undefined' && window.__ROOMART && window.__ROOMART.items && window.__ROOMART.items.coin;   // the builder's 64 px face, if this page has no atlas
    const url = atlas || old, R = .5, TH = .12, N = 24, Y = .95, DOME = .025, P = [], U = [], Cc = [], idx = [];
    // where the face and the rim are in the picture: the atlas has the face on the left half and the rim on the right
    const fu = (c, sx) => atlas ? .25 + .245 * c * sx : .5 + .49 * c * sx, fv = sn => .5 + .49 * sn, ru = a => atlas ? .5 + .5 * a : .02, rv = t => atlas ? t : .5;
    const vtx = (x, y, z, u, v, k) => { P.push(x, y + Y, z); U.push(u, v); Cc.push(k, k, k); return P.length / 3 - 1; };
    for (const side of [1, -1]) {                                   // front (+z) and back (-z), each a shallow dome
      const c0 = vtx(0, 0, side * (TH / 2 + DOME), atlas ? .25 : .5, .5, 1), ring = [];
      for (let i = 0; i <= N; i++) { const a = i / N * Math.PI * 2, c = Math.cos(a), sn = Math.sin(a); ring.push(vtx(c * R, sn * R, side * TH / 2, fu(c, side), fv(sn), 1)); }
      for (let i = 0; i < N; i++) side > 0 ? idx.push(c0, ring[i], ring[i + 1]) : idx.push(c0, ring[i + 1], ring[i]);
    }
    for (let i = 0; i < N; i++) {                                    // the rim, a little darker at its top and bottom so it reads as round
      const a0 = i / N * Math.PI * 2, a1 = (i + 1) / N * Math.PI * 2, k = .82 + .18 * Math.abs(Math.cos((a0 + a1) / 2));
      const q = [[a0, 1], [a1, 1], [a1, -1], [a0, -1]].map(([a, z]) => vtx(Math.cos(a) * R, Math.sin(a) * R, z * TH / 2, ru(a / (Math.PI * 2)), rv(z > 0 ? 1 : 0), k));
      idx.push(q[0], q[3], q[1], q[1], q[3], q[2]);
    }
    coinGeo = new THREE.BufferGeometry(); coinGeo.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); coinGeo.setAttribute('uv', new THREE.Float32BufferAttribute(U, 2));
    coinGeo.setAttribute('color', new THREE.Float32BufferAttribute(Cc, 3)); coinGeo.setIndex(idx); coinGeo.computeBoundingSphere();
    if (url) { const t = new THREE.TextureLoader().load(url); t.magFilter = t.minFilter = THREE.NearestFilter; t.generateMipmaps = false; t.colorSpace = THREE.SRGBColorSpace; coinMat = new THREE.MeshBasicMaterial({ map: t, vertexColors: true }); }
    else coinMat = new THREE.MeshBasicMaterial({ color: 0xffc21a, vertexColors: true });
  }
  function coin() { coinKit(); const g = new THREE.Group(); g.add(new THREE.Mesh(coinGeo, coinMat)); g.userData = { tris: coinGeo.index.count / 3, spin: true, coin: true }; return g; }
  const MAKE = {
    coin: () => coin(),
    ember_acorn: () => item(b => { b.add(new THREE.IcosahedronGeometry(.22, 0), C.ember, { pos: [0, .38, 0], scl: [1, 1.25, 1], shade: (c, n) => n.y > .3 ? C.emberL : null });
      b.add(new THREE.SphereGeometry(.24, 7, 3, 0, Math.PI * 2, 0, Math.PI / 2), C.cap, { pos: [0, .52, 0], scl: [1, .6, 1] });
      b.beam([0, .64, 0], [.04, .74, 0], .03, .02, 4, C.woodD); }),
    gale_feather: () => item(b => { b.add(new THREE.OctahedronGeometry(.3), C.feather, { pos: [0, .5, 0], scl: [.32, 1.2, .06], rot: [0, 0, -.5], shade: (c, n) => c.y > .7 ? C.featherL : null });
      b.beam([.16, .18, 0], [-.12, .78, 0], .015, .01, 3, C.featherL); }),
    glowcap_lantern: () => item(b => { b.add(new THREE.BoxGeometry(.32, .06, .32), C.copper, { pos: [0, .22, 0] }); b.add(new THREE.BoxGeometry(.34, .06, .34), C.copper, { pos: [0, .66, 0] });
      for (const [x, z] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) b.beam([x * .14, .22, z * .14], [x * .14, .66, z * .14], .025, .025, 4, C.copper);
      b.add(new THREE.ConeGeometry(.2, .14, 6), C.copper, { pos: [0, .76, 0] }); b.add(new THREE.TorusGeometry(.09, .02, 3, 6), C.copper, { pos: [0, .9, 0] }); },
      g => g.add(new THREE.IcosahedronGeometry(.13, 0), C.glow, { pos: [0, .44, 0], scl: [1, 1.4, 1], vary: .1 })),
    thistle_shield: () => item(b => { b.add(new THREE.CylinderGeometry(.34, .34, .07, 8), C.wood, { rot: [Math.PI / 2, 0, Math.PI / 8], pos: [0, .5, 0], shade: (c, n) => Math.abs(n.z) > .9 ? null : C.woodD });
      b.add(new THREE.TorusGeometry(.34, .04, 3, 8), C.gold, { pos: [0, .5, 0], rot: [0, 0, Math.PI / 8] });
      b.add(new THREE.IcosahedronGeometry(.09, 0), C.thistle, { pos: [0, .58, .06] }); b.add(new THREE.ConeGeometry(.08, .16, 4), C.leaf, { pos: [0, .44, .06], rot: [Math.PI, 0, 0] }); }),
    star_compass: () => item(b => { b.add(new THREE.CylinderGeometry(.27, .27, .1, 8), C.gold, { rot: [Math.PI / 2, 0, Math.PI / 8], pos: [0, .48, 0], shade: (c, n) => Math.abs(n.z) > .9 ? null : C.goldD });
      b.add(new THREE.OctahedronGeometry(.2), 0xfff0a0, { pos: [0, .48, .06], scl: [.35, 1, .2], vary: 0 }); b.add(new THREE.OctahedronGeometry(.2), 0xfff0a0, { pos: [0, .48, .06], scl: [1, .35, .2], vary: 0 });
      b.add(new THREE.BoxGeometry(.08, .08, .08), C.goldD, { pos: [0, .78, 0] }); }),
    chest: () => {
      const g = new THREE.Group(), b = new B(5), lb = new B(6), mat = makeMat({ grain: 14, amt: .16 });
      b.add(new THREE.BoxGeometry(1, .52, .66), C.wood, { pos: [0, .26, 0], shade: (c, n) => n.y > .9 ? 0x2a160c : (Math.abs(c.y - .26) < .05 && Math.abs(n.y) < .5 ? C.woodD : null) });   // dark inside, seen when it opens
      for (const x of [-.36, .36]) b.add(new THREE.BoxGeometry(.08, .54, .68), C.gold, { pos: [x, .26, 0] });
      b.add(new THREE.BoxGeometry(.16, .18, .06), C.gold, { pos: [0, .42, .34] });
      // the lid hinges at the back edge
      lb.add(new THREE.CylinderGeometry(.33, .33, 1, 6, 1, false, 0, Math.PI), C.wood, { rot: [0, 0, Math.PI / 2], pos: [0, 0, .33], scl: [.7, 1, 1] });
      lb.add(new THREE.BoxGeometry(.98, .03, .64), C.woodD, { pos: [0, .015, .33] });   // the underside of the lid
      for (const x of [-.36, .36]) lb.add(new THREE.CylinderGeometry(.345, .345, .08, 6, 1, false, 0, Math.PI), C.gold, { rot: [0, 0, Math.PI / 2], pos: [x, 0, .33], scl: [.72, 1, 1] });
      const body = b.mesh(mat), lid = lb.mesh(mat), hinge = new THREE.Group(); hinge.position.set(0, .52, -.33); hinge.add(lid); g.add(body, hinge);
      const gl = new B(7); gl.add(new THREE.OctahedronGeometry(.18), 0xfff3a0, { pos: [0, .62, 0], scl: [1.6, .6, 1] }); const glow = gl.mesh(glowMat); glow.visible = false; g.add(glow);
      g.userData = { tris: b.tris + lb.tris + gl.tris, hinge, glow, mat }; return g;
    },
    spikes: () => {
      const g = new THREE.Group(), b = new B(8), sb = new B(9), mat = makeMat({ grain: 12, amt: .16 });
      b.add(new THREE.BoxGeometry(.96, .08, .96), C.stone, { pos: [0, .04, 0], shade: (c, n) => n.y > .5 ? null : C.stoneD });
      for (let i = 0; i < 3; i++) for (let j = 0; j < 3; j++) b.add(new THREE.CircleGeometry(.07, 5), 0x2a2622, { rot: [-Math.PI / 2, 0, 0], pos: [(i - 1) * .3, .085, (j - 1) * .3], vary: 0 });
      for (let i = 0; i < 3; i++) for (let j = 0; j < 3; j++) sb.add(new THREE.ConeGeometry(.07, .5, 4), C.steel, { pos: [(i - 1) * .3, .25, (j - 1) * .3], shade: (c, n) => n.x + n.z > .3 ? 0xf4f6f2 : null });
      const spikes = sb.mesh(mat); spikes.position.y = -.48; g.add(b.mesh(mat), spikes);
      g.userData = { tris: b.tris + sb.tris, spikes, mat }; return g;
    }
  };
  /* ---- scenery stand-ins: fence, signpost, bounce mushroom, torch, windmill (colours from the environment kit) ---- */
  const K = { post: 0x8a5a2e, postD: 0x6a3f1e, board: 0xc98a4a, cap: 0xd8402e, capL: 0xf06048, spot: 0xfff4e4, stem: 0xf0e0c0, stone: 0xb8b2a4, stoneD: 0x8f897c, roof: 0xc04030, roofD: 0x8a2a20, sail: 0xf0e4c8, flame: 0xffb030, flameL: 0xfff0a0 };
  function prop(build, mat, extra) { const g = new THREE.Group(), b = new B(31); build(b); const m = b.mesh(mat); g.add(m); let tris = b.tris; if (extra) tris += extra(g); g.userData.tris = tris; return g; }
  Object.assign(MAKE, {
    fence: mat => prop(b => { for (const x of [-1, 0, 1]) b.box([x, 0, 0], [x, .95, 0], .14, .14, K.post, { shade: (c, n) => n.y > .5 ? K.postD : null });
      for (const y of [.35, .72]) b.box([-1.05, y, 0], [1.05, y, 0], .1, .07, K.board, { shade: (c, n) => n.y < -.5 ? K.postD : null }); }, mat),
    sign: mat => prop(b => { b.box([0, 0, 0], [0, 1.25, 0], .12, .12, K.post);
      b.add(new THREE.BoxGeometry(.8, .34, .07), K.board, { pos: [.12, 1.05, 0], shade: (c, n) => Math.abs(n.z) < .5 ? K.postD : null }); b.add(tri3([.52, 1.22, 0], [.52, .88, 0], [.7, 1.05, 0]), K.board);
      b.add(new THREE.BoxGeometry(.5, .04, .01), K.postD, { pos: [.08, 1.08, .04] }); }, mat),
    mushroom: mat => { const g = prop(b => { b.beam([0, 0, 0], [0, .45, 0], .16, .13, 6, K.stem);
      b.add(new THREE.SphereGeometry(.55, 8, 3, 0, Math.PI * 2, 0, Math.PI / 2), K.cap, { pos: [0, .42, 0], scl: [1, .62, 1], shade: (c, n) => n.y > .8 ? K.capL : null });
      for (let i = 0; i < 6; i++) { const a = i * 1.05 + .3; b.add(new THREE.CircleGeometry(.08, 5), K.spot, { pos: [Math.cos(a) * .32, .67, Math.sin(a) * .32], rot: [-Math.PI / 2 + Math.cos(a) * .5, 0, -Math.sin(a) * .5], vary: 0 }); } }, mat);
      g.userData.squash = g.children[0]; return g; },
    torch: mat => prop(b => { b.beam([0, 0, 0], [0, 1.3, 0], .07, .06, 5, K.post); b.add(new THREE.CylinderGeometry(.16, .1, .18, 6), K.postD, { pos: [0, 1.36, 0] }); }, mat,
      g => { const f = new B(32); f.add(new THREE.ConeGeometry(.13, .34, 5), K.flame, { pos: [0, 1.6, 0] }); f.add(new THREE.ConeGeometry(.07, .2, 4), K.flameL, { pos: [0, 1.58, 0], vary: 0 }); const m = f.mesh(glowMat); g.add(m); g.userData.flame = m; return f.tris; }),
    windmill: mat => { const g = prop(b => {
        b.add(new THREE.CylinderGeometry(1.25, 1.65, 4.2, 8), K.stone, { pos: [0, 2.1, 0], rot: [0, Math.PI / 8, 0], shade: (c, n) => (Math.floor(c.y / .7) % 2) ? K.stoneD : null });
        b.add(new THREE.ConeGeometry(1.7, 1.8, 8), K.roof, { pos: [0, 5.1, 0], rot: [0, Math.PI / 8, 0], shade: (c, n) => n.x < -.3 ? K.roofD : null });
        b.add(new THREE.BoxGeometry(.7, 1.1, .1), K.postD, { pos: [0, .55, 1.6] }); b.add(new THREE.BoxGeometry(.45, .45, .1), 0x6fa8c8, { pos: [0, 2.9, 1.42] }); }, mat,
        h => { const bl = new B(33), hub = new THREE.Group(); hub.position.set(0, 3.9, 1.55);
          for (let i = 0; i < 4; i++) { const q = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 0, 1), i * Math.PI / 2);
            bl.add(new THREE.BoxGeometry(.12, 2.6, .08), K.postD, { pos: new THREE.Vector3(0, 1.35, 0).applyQuaternion(q).toArray(), quat: q });
            bl.add(new THREE.BoxGeometry(.55, 1.9, .04), K.sail, { pos: new THREE.Vector3(.33, 1.6, .03).applyQuaternion(q).toArray(), quat: q }); }
          bl.add(new THREE.OctahedronGeometry(.2), K.postD, {}); const m = bl.mesh(mat); hub.add(m); h.add(hub); h.userData.blades = hub; return bl.tris; });
      g.userData.canopy = { y: 3, r: 2.4 }; return g; }
  });
  function tri3(a, b, c) { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute([...a, ...b, ...c], 3)); return g; }
  // the two story items: the model builder's real models when the page has them (levels/build.py exports them),
  // a simple stand-in otherwise (the level builder's own page)
  const real = (name, stand) => () => { if (typeof MODELS !== 'undefined' && MODELS[name]) { const g = new THREE.Group(), m = MODELS[name](); g.add(m); g.userData = { tris: m.userData.tris || 0, spin: true, model: m }; return g; } return stand(); };
  Object.assign(MAKE, {
    spyglass: real('makeSpyglass', () => item(b => { b.add(new THREE.CylinderGeometry(.08, .12, .7, 6), C.gold, { rot: [0, 0, Math.PI / 2], pos: [0, .5, 0] }); })),
    map_fragment: real('makeMapCorner', () => item(b => { b.add(new THREE.BoxGeometry(.5, .4, .03), 0xf2e2b8, { pos: [0, .5, 0] }); })),
    conch_horn: real('makeConchHorn', () => item(b => { b.add(new THREE.ConeGeometry(.22, .6, 6), 0xf4b8c0, { rot: [0, 0, Math.PI / 2], pos: [0, .5, 0] }); }))
  });
  const ITEMS = { coin: 'Coin', ember_acorn: 'Ember Acorn', gale_feather: 'Gale Feather', glowcap_lantern: 'Glowcap Lantern', thistle_shield: 'Thistle Shield', star_compass: 'Star Compass', spyglass: 'Surveyor\'s Spyglass', conch_horn: 'Conch Horn', map_fragment: 'Map Fragment' };
  const TRIS = {}; const tris = k => (TRIS[k] ??= MAKE[k]().userData.tris);
  return { MAKE, ITEMS, tris, glowMat };
})();
