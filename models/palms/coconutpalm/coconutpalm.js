// Coconut palm (K1 tropical plant kit, top row left): a 6 m palm - a seven-sided ringed trunk with a flared foot, nine saw-toothed
// fronds (six as drawn, two drooping and one rising at the back) and a cluster of three coconuts under the crown.
// Pieces: palm (trunk + fronds; every frond vertex carries a sway weight, 0 at the crown .. 1 at the tip; the trunk never moves) and
// nuts (the three coconuts, on a pivot at the crown, palmsRig('coconutpalm').crown, so the game can hide or drop them).
// Moves: the fronds sway in the wind (the material's opt.sway, phase taken from the palm's world position so a grove never sways in
// step); the coconut cluster rocks very slightly with them. No one-shots. Frozen frames: userData.pose = { t, still }.
// opts: { mat, nmat } share materials between many palms (call anim for one of them per frame), { sway } scales the sway.
// userData.trunkR (trunk radius at chest height, for collision), userData.foot = { r } (flared foot), userData.canopy = { y, r }.
function makeCoconutPalm(opts = {}) {
  palmsInit();
  const R = palmsRig('coconutpalm'), sw = PALMS_COCONUTPALM_SWAY * (opts.sway ?? 1);
  const mat = opts.mat || makePalmsMat({ lit: .3, sway: sw, swayFreq: .8, side: THREE.DoubleSide }), nmat = opts.nmat || makePalmsMat({ lit: .3 });
  const root = new THREE.Group(), palm = palmsMesh('coconutpalm.palm', mat), nuts = palmsPivot('coconutpalm.nuts', nmat, R.crown);
  root.add(palm, nuts);
  const names = palmsNames('coconutpalm');
  root.userData = {
    parts: { palm, nuts }, mat, nmat, sway: sw, tris: palmsTris(names), pieces: names.length,
    trunkR: R.trunkR, foot: { r: R.footR }, canopy: R.canopy, crown: R.crown,
    anim: palmsCoconutPalmAnim, play() {}
  };
  palmsCommon(root, [mat, nmat]);
  palmsCoconutPalmAnim(root, 0, false, 0);
  return root;
}
const PALMS_COCONUTPALM_SWAY = .17;          // metres of sway at a frond tip
function palmsCoconutPalmAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, still = !!(Q && Q.still), tt = palmsT(root, t), k = still ? 0 : 1;
  u.mat.userData.u.uTime.value = tt; u.mat.userData.u.uSway.value = u.sway * k;
  const ph = root.position.x * .37 + root.position.z * .53;
  u.parts.nuts.rotation.set(.025 * k * Math.sin(tt * .74 + ph + 2.), 0, -.03 * k * Math.sin(tt * .92 + ph));
}
