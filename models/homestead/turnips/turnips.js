// Turnip patch (K3 farm kit, top row fourth): a 2 x 2 m bed with a stone border about 0.22 m high, dark soil a little below the
// border top, and six pink-and-cream turnips in two rows of three, each with five leaves. Centred on the origin, facing +z.
// Pieces: bed (border, soil, turnips; still) and leaves (drawn from both sides; they sway lightly in the wind, more at the tips).
// userData.size = [w, h, d] (metres), userData.turnips = [[x, y, z], ...] (each turnip's foot on the soil: front row, back row).
// userData.setWind(k): 0 = calm, 1 = as drawn, up to 2 = gusty. No one-shots, no floor. Frozen frames: userData.pose = { t, still }.
// opts: { mat, lmat } share materials between many patches.
function makeTurnipPatch(opts = {}) {
  homesteadInit();
  const R = homesteadRig('turnips');
  const mat = opts.mat || makeHomesteadMat({ lit: .3 });
  const lmat = opts.lmat || makeHomesteadMat({ lit: .3, sway: .025, swayFreq: 1.4, side: THREE.DoubleSide });
  const root = new THREE.Group(), bed = homesteadMesh('turnips.bed', mat), leaves = homesteadMesh('turnips.leaves', lmat);
  root.add(bed, leaves);
  const names = homesteadNames('turnips');
  root.userData = {
    parts: { bed, leaves }, mat, lmat, tris: homesteadTris(names), pieces: names.length, size: R.size, turnips: R.turnips, wind: 1,
    setWind(k) { root.userData.wind = Math.max(0, Math.min(2, +k || 0)); },
    anim: homesteadTurnipPatchAnim, play() {}
  };
  homesteadCommon(root, [mat, lmat]);
  homesteadTurnipPatchAnim(root, 0, false, 0);
  return root;
}
function homesteadTurnipPatchAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, tt = homesteadT(root, t), w = Q && Q.still ? 0 : u.wind;
  u.mat.userData.u.uTime.value = tt;
  u.lmat.userData.u.uTime.value = tt; u.lmat.userData.u.uSway.value = .025 * w;
}
