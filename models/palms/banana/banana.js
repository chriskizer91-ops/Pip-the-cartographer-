// Banana plant (K1 tropical plant kit, middle row first): a 2.5 m banana plant - a six-sided clump of brown / orange stalk sheaths
// at the foot and six broad banana leaves on yellow stalks (two rising tall at the back, two arching out at the sides, two drooping
// in front), each folded along its yellow midrib with torn panels hanging either side. Planted by the dozen: one piece,
// 258 triangles, one 256 tile.
// Piece: plant (clump + leaves; every leaf vertex carries a sway weight, 0 at the clump .. 1 at the leaf tip; the clump never moves).
// Moves: the leaves sway in the wind (the material's opt.sway, phase taken from the plant's world position so a grove never sways
// in step). No one-shots. Frozen frames: userData.pose = { t, still }.
// opts: { mat } shares one material between many plants (call anim for one of them per frame), { sway } scales the sway.
// userData.clumpR (clump radius, for collision), userData.foot = { r } (clump foot), userData.canopy = { y, r }.
function makeBananaPlant(opts = {}) {
  palmsInit();
  const R = palmsRig('banana'), sw = PALMS_BANANA_SWAY * (opts.sway ?? 1);
  const mat = opts.mat || makePalmsMat({ lit: .3, sway: sw, swayFreq: .9, side: THREE.DoubleSide });
  const root = new THREE.Group(), plant = palmsMesh('banana.plant', mat);
  root.add(plant);
  const names = palmsNames('banana');
  root.userData = {
    parts: { plant }, mat, sway: sw, tris: palmsTris(names), pieces: names.length,
    clumpR: R.clumpR, foot: { r: R.footR }, canopy: R.canopy, crown: R.crown,
    anim: palmsBananaAnim, play() {}
  };
  palmsCommon(root, [mat]);
  palmsBananaAnim(root, 0, false, 0);
  return root;
}
const PALMS_BANANA_SWAY = .1;               // metres of sway at a leaf tip
function palmsBananaAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, still = !!(Q && Q.still), tt = palmsT(root, t);
  u.mat.userData.u.uTime.value = tt; u.mat.userData.u.uSway.value = still ? 0 : u.sway;
}
