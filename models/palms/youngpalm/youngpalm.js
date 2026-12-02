// Young palm (K1 tropical plant kit, top row right): a 2.5 m palm - a short six-sided stepped trunk on a wide flared foot, capped by
// a bark knob, and five broad saw-toothed fronds (two drooping at the sides and two rising at the back as drawn, one more rising
// behind the crown). Planted by the dozen: one piece, 166 triangles, one 128 tile.
// Piece: palm (trunk + fronds; every frond vertex carries a sway weight, 0 at the crown .. 1 at the tip; the trunk never moves).
// Moves: the fronds sway in the wind (the material's opt.sway, phase taken from the palm's world position so a grove never sways in
// step). No one-shots. Frozen frames: userData.pose = { t, still }.
// opts: { mat } shares one material between many palms (call anim for one of them per frame), { sway } scales the sway.
// userData.trunkR (trunk radius at chest height, for collision), userData.foot = { r } (flared foot), userData.canopy = { y, r }.
function makeYoungPalm(opts = {}) {
  palmsInit();
  const R = palmsRig('youngpalm'), sw = PALMS_YOUNGPALM_SWAY * (opts.sway ?? 1);
  const mat = opts.mat || makePalmsMat({ lit: .3, sway: sw, swayFreq: 1.0, side: THREE.DoubleSide });
  const root = new THREE.Group(), palm = palmsMesh('youngpalm.palm', mat);
  root.add(palm);
  const names = palmsNames('youngpalm');
  root.userData = {
    parts: { palm }, mat, sway: sw, tris: palmsTris(names), pieces: names.length,
    trunkR: R.trunkR, foot: { r: R.footR }, canopy: R.canopy, crown: R.crown,
    anim: palmsYoungPalmAnim, play() {}
  };
  palmsCommon(root, [mat]);
  palmsYoungPalmAnim(root, 0, false, 0);
  return root;
}
const PALMS_YOUNGPALM_SWAY = .09;            // metres of sway at a frond tip
function palmsYoungPalmAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, still = !!(Q && Q.still), tt = palmsT(root, t);
  u.mat.userData.u.uTime.value = tt; u.mat.userData.u.uSway.value = still ? 0 : u.sway;
}
