/* ======================= shared/pieces.js =======================
   STAND-IN models for the dungeon pieces: chest, coin, the five findables and the spike trap.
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
  const MAKE = {
    coin: () => item(b => { b.add(new THREE.CylinderGeometry(.26, .26, .06, 8), C.gold, { rot: [Math.PI / 2, 0, Math.PI / 8], pos: [0, .45, 0], shade: (c, n) => Math.abs(n.z) > .9 ? null : C.goldD });
      b.add(new THREE.OctahedronGeometry(.09), C.goldD, { pos: [0, .45, .04], scl: [1, 1, .3], vary: 0 }); }),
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
  const ITEMS = { coin: 'Coin', ember_acorn: 'Ember Acorn', gale_feather: 'Gale Feather', glowcap_lantern: 'Glowcap Lantern', thistle_shield: 'Thistle Shield', star_compass: 'Star Compass' };
  const TRIS = {}; const tris = k => (TRIS[k] ??= MAKE[k]().userData.tris);
  return { MAKE, ITEMS, tris, glowMat };
})();
