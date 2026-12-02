// Driftwood log (K1 tropical plant kit, bottom row fourth): a pale, weathered log about 2.4 m across (2.5 m along its slant), lying on
// the ground with its hollow end at the front left, running back to the right; a long branch runs back to the right with its tip propped
// up, a thinner branch rises up to the right and a short broken stub sits on top. Moss patches on the lower front, as drawn.
// One still piece: log. Nothing moves; userData.pose is accepted (frozen frames) but changes nothing.
// userData.size = [w, h, d] (metres); userData.limbs = { main, upper, rise, stub: { pts: [[x, y, z]...], r: [...] } } (centre lines and
// radii, for simple collision). opts: { mat } shares one material between many logs.
function makeDriftwood(opts = {}) {
  palmsInit();
  const R = palmsRig('driftwood'), mat = opts.mat || makePalmsMat({ lit: .3 });
  const root = new THREE.Group(), log = palmsMesh('driftwood.log', mat);
  root.add(log);
  const names = palmsNames('driftwood');
  root.userData = {
    parts: { log }, mat, tris: palmsTris(names), pieces: names.length, size: R.size, limbs: R.limbs,
    anim: palmsDriftwoodAnim, play() {}
  };
  palmsCommon(root, [mat]);
  return root;
}
function palmsDriftwoodAnim(root, t, moving, dt) { root.userData.mat.userData.u.uTime.value = palmsT(root, t); }
