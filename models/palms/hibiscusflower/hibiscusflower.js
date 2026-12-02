// Hibiscus flower (K1 tropical plant kit, middle row, fourth): one big 0.6 m pink hibiscus flower - five broad pink petals with a
// dark red heart, a curved yellow stamen with a knobbly head rising toward the viewer, and three green leaves behind (upper right,
// lower right, lower centre). The flower faces the front (+z), tilted 40 deg up, its lowest leaf tip on the ground.
// Planted by the dozen: one piece, 60 triangles, one 128 tile.
// Piece: flower (every vertex carries a sway weight: by height for the petals and stamen, 0 at the base .. ~0.4 at a leaf tip).
// Moves: gentle wind sway (the material's opt.sway, phase taken from the flower's world position so a bed never sways in step).
// No one-shots. Frozen frames: userData.pose = { t, still }.
// opts: { mat } shares one material between many flowers (call anim for one of them per frame), { sway } scales the sway.
// userData.r = footprint radius (for spacing), userData.h = height, userData.centre = the flower's centre (the stamen foot).
function makeHibiscusFlower(opts = {}) {
  palmsInit();
  const R = palmsRig('hibiscusflower'), sw = PALMS_HIBISCUSFLOWER_SWAY * (opts.sway ?? 1);
  const mat = opts.mat || makePalmsMat({ lit: .3, sway: sw, swayFreq: 1.1, side: THREE.DoubleSide });
  const root = new THREE.Group(), flower = palmsMesh('hibiscusflower.flower', mat);
  root.add(flower);
  const names = palmsNames('hibiscusflower');
  root.userData = {
    parts: { flower }, mat, sway: sw, tris: palmsTris(names), pieces: names.length,
    r: R.r, h: R.h, centre: R.centre,
    anim: palmsHibiscusFlowerAnim, play() {}
  };
  palmsCommon(root, [mat]);
  palmsHibiscusFlowerAnim(root, 0, false, 0);
  return root;
}
const PALMS_HIBISCUSFLOWER_SWAY = .025;     // metres of sway at the top of the flower
function palmsHibiscusFlowerAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, still = !!(Q && Q.still), tt = palmsT(root, t);
  u.mat.userData.u.uTime.value = tt; u.mat.userData.u.uSway.value = still ? 0 : u.sway;
}
