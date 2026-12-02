// Frog standing stone (K4 wetland kit, bottom row, middle): a 2 m carved stone frog sitting up, big round eyes on top of a wide
// head with a carved smile, thick front legs and toed feet, mossy all over (moss painted from the art), two boulders at its feet
// and a dark one behind on the right, green leaves on both sides and one pink hibiscus flower at its left foot.
// Pieces: stone (frog and boulders, still) and plants (leaves and flower: two-sided cards with a gentle wind sway, 0 at the leaf
// bases .. 1 at the tips). No one-shots, no floor. Frozen frames: userData.pose = { t, still }.
// userData.r = footprint radius, userData.h = height.
const mereFrogStoneSway = .035;              // metres of sway at a leaf tip
function makeFrogStone() {
  mereInit();
  const R = mereRig('frogstone');
  const mat = makeMereMat({ lit: .3 }), pmat = makeMereMat({ lit: .3, sway: mereFrogStoneSway, swayFreq: 1.1, side: THREE.DoubleSide });
  const root = new THREE.Group(), stone = mereMesh('frogstone.stone', mat), plants = mereMesh('frogstone.plants', pmat);
  root.add(stone, plants);
  const names = mereNames('frogstone');
  root.userData = {
    parts: { stone, plants }, mat, pmat, tris: mereTris(names), pieces: names.length, r: R.r, h: R.h,
    anim: mereFrogStoneAnim, play() {}
  };
  mereCommon(root, [mat, pmat]);
  mereFrogStoneAnim(root, 0, false, 0);
  return root;
}
function mereFrogStoneAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, still = !!(Q && Q.still), tt = mereT(root, t);
  u.mat.userData.u.uTime.value = tt; u.pmat.userData.u.uTime.value = tt; u.pmat.userData.u.uSway.value = still ? 0 : mereFrogStoneSway;
}
