// Weeping willow (K4 wetland kit, top row left): a 7 m willow - a twisted, leaning seven-sided trunk with a lobed root foot and five
// boughs, five drooping crowns (each a low dome cap with a curtain of saw-tipped hanging frond strips, the front ones with a darker
// inner curtain) and, at its foot, two leafy bushes, two pink flowers (placed once, as drawn) and two rocks.
// Pieces: tree (trunk, boughs and crowns; every crown vertex carries a sway weight, 0 at the crown top .. 1 at the frond tips; the
// trunk and boughs never move) and foot (bushes, flowers, rocks; still).
// Moves: the hanging fronds sway in the wind (the material's opt.sway; phase from the tree's world position, so a row of willows never
// sways in step). No one-shots. Frozen frames: userData.pose = { t, still }.
// opts: { mat, fmat } share materials between many willows (call anim for one of them per frame), { sway } scales the sway.
// userData.trunkR (trunk radius at chest height, for collision), userData.foot = { r } (root foot), userData.canopy = { y0, y1, r }.
function makeWillow(opts = {}) {
  mereInit();
  const R = mereRig('willow'), sw = MERE_WILLOW_SWAY * (opts.sway ?? 1);
  const mat = opts.mat || makeMereMat({ lit: .3, sway: sw, swayFreq: .7, side: THREE.DoubleSide }), fmat = opts.fmat || makeMereMat({ lit: .3, side: THREE.DoubleSide });
  const root = new THREE.Group(), tree = mereMesh('willow.tree', mat), foot = mereMesh('willow.foot', fmat);
  root.add(tree, foot);
  const names = mereNames('willow');
  root.userData = {
    parts: { tree, foot }, mat, fmat, sway: sw, tris: mereTris(names), pieces: names.length,
    trunkR: R.trunkR, foot: { r: R.footR }, canopy: R.canopy,
    anim: mereWillowAnim, play() {}
  };
  mereCommon(root, [mat, fmat]);
  mereWillowAnim(root, 0, false, 0);
  return root;
}
const MERE_WILLOW_SWAY = .22;          // metres of sway at a frond tip
function mereWillowAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, still = !!(Q && Q.still), tt = mereT(root, t);
  u.mat.userData.u.uTime.value = tt; u.mat.userData.u.uSway.value = still ? 0 : u.sway;
}
