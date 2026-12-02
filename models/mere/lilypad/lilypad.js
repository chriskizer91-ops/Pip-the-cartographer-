// Lily pad with flower (K4 wetland kit, top row, right): a 1 m round faceted pad, 6 cm thick, with a wedge notch opening to the
// front-left, and a pink water-lily standing a little behind and right of the pad's middle (six broad outer petals, five upright
// inner petals, a yellow stamen crown). Used many times: one still piece, 40 triangles, one 128 tile.
// Floor: the flat pad top (userData.floor = { y, r }, a circle round the pad centre; the flower stands in it).
// No moves, no one-shots (nothing to freeze: userData.pose is accepted and ignored).
// opts: { mat } shares one material between many pads.
// userData.r = pad radius (for spacing), userData.h = height to the tallest petal tip, userData.flower = [x, z] of the flower centre.
function makeLilyPad(opts = {}) {
  mereInit();
  const R = mereRig('lilypad');
  const mat = opts.mat || makeMereMat({ lit: .3, side: THREE.DoubleSide });   // the petals are single two-sided triangles
  const root = new THREE.Group(), pad = mereMesh('lilypad.pad', mat);
  root.add(pad);
  const names = mereNames('lilypad');
  root.userData = {
    parts: { pad }, mat, tris: mereTris(names), pieces: names.length,
    r: R.r, h: R.h, flower: R.flower,
    floor: { y: R.floor.y, r: R.floor.r },
    anim: mereLilyPadAnim, play() {}
  };
  mereCommon(root, [mat]);
  return root;
}
function mereLilyPadAnim(root, t, moving, dt) {}
