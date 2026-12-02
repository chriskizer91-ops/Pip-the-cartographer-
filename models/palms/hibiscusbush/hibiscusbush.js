// Hibiscus bush (K1 tropical plant kit, middle row, third): a 1.5 m round, leafy dome of broad pointed green leaves with three open
// pink hibiscus flowers (five broad petals, a long yellow stamen with an orange-yellow anther tuft) and one pink bud on the front,
// and two more open flowers on the back. Planted by the dozen: one piece, 296 triangles, one 256 tile.
// Piece: hibiscus (leafy body + flowers; every vertex carries a sway weight, 0 at the ground .. 1 at the top, so the flowers ride with
// the leaves under them).
// Moves: gentle wind sway (the material's opt.sway, phase taken from the bush's world position so a hedge never sways in step).
// No one-shots. Frozen frames: userData.pose = { t, still }.
// opts: { mat } shares one material between many bushes (call anim for one of them per frame), { sway } scales the sway.
// userData.r = bush radius (for collision / spacing), userData.h = height, userData.foot = { r } (footprint circle).
function makeHibiscusBush(opts = {}) {
  palmsInit();
  const R = palmsRig('hibiscusbush'), sw = palmsHibiscusbushSway * (opts.sway ?? 1);
  const mat = opts.mat || makePalmsMat({ lit: .3, sway: sw, swayFreq: 1.0, side: THREE.DoubleSide });
  const root = new THREE.Group(), hibiscus = palmsMesh('hibiscusbush.hibiscus', mat);
  root.add(hibiscus);
  const names = palmsNames('hibiscusbush');
  root.userData = {
    parts: { hibiscus }, mat, sway: sw, tris: palmsTris(names), pieces: names.length,
    r: R.r, h: R.h, foot: { r: R.footR },
    anim: palmsHibiscusbushAnim, play() {}
  };
  palmsCommon(root, [mat]);
  palmsHibiscusbushAnim(root, 0, false, 0);
  return root;
}
const palmsHibiscusbushSway = .035;          // metres of sway at the top of the bush
function palmsHibiscusbushAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, still = !!(Q && Q.still), tt = palmsT(root, t);
  u.mat.userData.u.uTime.value = tt; u.mat.userData.u.uSway.value = still ? 0 : u.sway;
}
