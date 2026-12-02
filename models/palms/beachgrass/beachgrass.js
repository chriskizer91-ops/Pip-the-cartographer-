// Beach grass tuft (K1 tropical plant kit, bottom row, first): a 0.7 m tuft of thirteen flat-faceted yellow-green blades fanning out
// from a small foot - tall blades rising at the back, the outer ones bending out and drooping to each side, short ones in front.
// Planted by the hundred: one piece, 34 triangles, one 128 tile.
// Piece: grass (every blade vertex carries a sway weight, 0 at the foot .. 1 at the tip).
// Moves: wind sway (the material's opt.sway, phase taken from the tuft's world position so a dune of grass never sways in step).
// No one-shots. Frozen frames: userData.pose = { t, still }.
// opts: { mat } shares one material between many tufts (call anim for one of them per frame), { sway } scales the sway.
// userData.r = tuft radius (for spacing), userData.h = height.
function makeBeachGrass(opts = {}) {
  palmsInit();
  const R = palmsRig('beachgrass'), sw = palmsBeachgrassSway * (opts.sway ?? 1);
  const mat = opts.mat || makePalmsMat({ lit: .3, sway: sw, swayFreq: 1.5, side: THREE.DoubleSide });
  const root = new THREE.Group(), grass = palmsMesh('beachgrass.grass', mat);
  root.add(grass);
  const names = palmsNames('beachgrass');
  root.userData = {
    parts: { grass }, mat, sway: sw, tris: palmsTris(names), pieces: names.length,
    r: R.r, h: R.h,
    anim: palmsBeachgrassAnim, play() {}
  };
  palmsCommon(root, [mat]);
  palmsBeachgrassAnim(root, 0, false, 0);
  return root;
}
const palmsBeachgrassSway = .05;             // metres of sway at a blade tip
function palmsBeachgrassAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, still = !!(Q && Q.still), tt = palmsT(root, t);
  u.mat.userData.u.uTime.value = tt; u.mat.userData.u.uSway.value = still ? 0 : u.sway;
}
