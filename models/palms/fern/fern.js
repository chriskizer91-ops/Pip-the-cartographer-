// Fern clump (K1 tropical plant kit, middle row, second): a 1.2 m low clump of nine arching saw-toothed fronds - one tall frond
// rising at the back, two more rising back-left and back-right, two spreading to each side and three low ones drooping in front.
// Planted by the dozen: one piece, 120 triangles, one 128 tile.
// Piece: fern (every frond vertex carries a sway weight, 0 at the root .. 1 at the tip).
// Moves: gentle wind sway (the material's opt.sway, phase taken from the clump's world position so a bed never sways in step).
// No one-shots. Frozen frames: userData.pose = { t, still }.
// opts: { mat } shares one material between many clumps (call anim for one of them per frame), { sway } scales the sway.
// userData.r = clump radius (for collision / spacing), userData.h = height.
function makeFernClump(opts = {}) {
  palmsInit();
  const R = palmsRig('fern'), sw = palmsFernSway * (opts.sway ?? 1);
  const mat = opts.mat || makePalmsMat({ lit: .3, sway: sw, swayFreq: 1.2, side: THREE.DoubleSide });
  const root = new THREE.Group(), fern = palmsMesh('fern.fern', mat);
  root.add(fern);
  const names = palmsNames('fern');
  root.userData = {
    parts: { fern }, mat, sway: sw, tris: palmsTris(names), pieces: names.length,
    r: R.r, h: R.h, rootPt: R.root,
    anim: palmsFernAnim, play() {}
  };
  palmsCommon(root, [mat]);
  palmsFernAnim(root, 0, false, 0);
  return root;
}
const palmsFernSway = .05;                   // metres of sway at a frond tip
function palmsFernAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, still = !!(Q && Q.still), tt = palmsT(root, t);
  u.mat.userData.u.uTime.value = tt; u.mat.userData.u.uSway.value = still ? 0 : u.sway;
}
