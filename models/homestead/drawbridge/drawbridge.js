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
