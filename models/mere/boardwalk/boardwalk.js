// Boardwalk on stilts (K4 wetland kit, bottom row, right): one 4 m section of flat plank deck on six square stilts in three pairs
// (one each side, standing up through the deck's edge to a cap above it), each stilt with a bolted clamp block on its outer face at
// the deck's edge and pale stones stuck to its mossy foot.
// makeBoardwalk(opt) -> THREE.Group; base y = 0 (stilt feet), the deck runs along z from -2 to +2 m (ends flush, so sections tile end to
// end with their origins 4 m apart along z; the drawn near end is +z), centred on x = 0. 192 triangles per section, one 256 tile.
// opt.sections = n (default 1) builds n sections in a row toward -z (section k's origin at z = -4k); the floor then covers them all.
// Floor: the flat deck top, userData.floor = { y, w, d } (d and the centre z grow with sections: floor.z is the run's centre).
// Nothing moves; there are no one-shots.
function makeBoardwalk(opt = {}) {
  mereInit();
  const R = mereRig('boardwalk'), mat = makeMereMat({ lit: .3 });
  const root = new THREE.Group(), body = mereMesh('boardwalk.walk', mat), n = Math.max(1, opt.sections | 0 || 1), more = [];
  root.add(body);
  for (let k = 1; k < n; k++) { const b = mereMesh('boardwalk.walk', mat); b.position.z = -R.len * k; root.add(b); more.push(b); }
  const names = mereNames('boardwalk');
  root.userData = {
    parts: { body }, mat, more, tris: mereTris(names) * n, pieces: names.length, len: R.len, sections: n,
    floor: { y: R.floor.y, w: R.floor.w, d: R.floor.d * n, z: -R.len * (n - 1) / 2 }, ends: [-R.len / 2 - R.len * (n - 1), R.len / 2],
    stilts: R.stilts, anim: mereBoardwalkAnim, play() {}
  };
  mereCommon(root, [mat]);
  return root;
}
function mereBoardwalkAnim(root, t, moving, dt) {
  root.userData.mat.userData.u.uTime.value = mereT(root, t);
}
