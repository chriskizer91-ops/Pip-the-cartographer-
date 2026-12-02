// Cattail reeds (K4 wetland kit, top row, middle): a 1.5 m clump of ten flat-faceted green-yellow leaves fanning out from the foot,
// three cattails (thin stem, 5-sided orange-brown faceted head, pale spike on top) and five grey stones at the foot.
// The small blue pool drawn at the foot is not part of the model (set it in the scene if wanted). 100 triangles, one 128 tile.
// Pieces: reeds (leaves, stems, heads, spikes; every vertex carries a sway weight, 0 at the foot .. 1 at a leaf tip / the heads),
//         stones (still).
// Moves: wind sway (the material's opt.sway; phase from the clump's world position so a reed bed never sways in step).
// No one-shots. Frozen frames: userData.pose = { t, still }.
// opts: { mat } shares one material between many clumps (call anim for one of them per frame), { sway } scales the sway.
// userData.r = clump radius (for spacing), userData.h = height.
function makeCattails(opts = {}) {
  mereInit();
  const R = mereRig('cattails'), sw = mereCattailsSway * (opts.sway ?? 1);
  const mat = opts.mat || makeMereMat({ lit: .3, sway: sw, swayFreq: 1.2, side: THREE.DoubleSide });
  const root = new THREE.Group(), reeds = mereMesh('cattails.reeds', mat), stones = mereMesh('cattails.stones', mat);
  root.add(reeds, stones);
  const names = mereNames('cattails');
  root.userData = {
    parts: { reeds, stones }, mat, sway: sw, tris: mereTris(names), pieces: names.length,
    r: R.r, h: R.h,
    anim: mereCattailsAnim, play() {}
  };
  mereCommon(root, [mat]);
  mereCattailsAnim(root, 0, false, 0);
  return root;
}
const mereCattailsSway = .07;                // metres of sway at a leaf tip / cattail head
function mereCattailsAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, still = !!(Q && Q.still), tt = mereT(root, t);
  u.mat.userData.u.uTime.value = tt; u.mat.userData.u.uSway.value = still ? 0 : u.sway;
}
