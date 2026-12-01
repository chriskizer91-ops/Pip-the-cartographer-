// Coconut pile (K1 tropical plant kit, bottom row second): three faceted coconuts about 0.4 m across, each with its three dark eyes
// on the top, two side by side on the ground and one resting on them behind; the pile is 0.8 m wide, centred on the origin.
// One still piece: pile. Nothing moves; userData.pose is accepted (frozen frames) but changes nothing.
// userData.size = [w, h, d] (metres), userData.nuts = [{ c: [x, y, z], r }] (back, front left, front right) for simple collision.
// opts: { mat } shares one material between many piles.
function makeCoconutPile(opts = {}) {
  palmsInit();
  const R = palmsRig('coconutpile'), mat = opts.mat || makePalmsMat({ lit: .3 });
  const root = new THREE.Group(), pile = palmsMesh('coconutpile.pile', mat);
  root.add(pile);
  const names = palmsNames('coconutpile');
  root.userData = {
    parts: { pile }, mat, tris: palmsTris(names), pieces: names.length, size: R.size, nuts: R.nuts,
    anim: palmsCoconutPileAnim, play() {}
  };
  palmsCommon(root, [mat]);
  return root;
}
function palmsCoconutPileAnim(root, t, moving, dt) { root.userData.mat.userData.u.uTime.value = palmsT(root, t); }
