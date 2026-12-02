// Mooring post (K4 wetland kit, middle row, left): a square 1.5 m timber post with a mossy top and a mossy, pebbled foot, two turns
// of rope round its middle and the loose end hanging down its right side and lying along the ground to a knot and a frayed tip.
// 117 triangles, one 128 tile. One still piece: post (post, coil, trail, knot, fray). No moves, no one-shots, no floor.
// The rope's loose end trails off toward +x and a little back (-z); its tip lies about 1.3 m from the post's centre.
// Frozen frames: userData.pose = { t, still } (nothing moves). userData.r = footprint radius incl. the trailing rope, userData.h = height.
function makeMooringPost() {
  mereInit();
  const R = mereRig('mooring'), mat = makeMereMat({ lit: .3 });
  const root = new THREE.Group(), post = mereMesh('mooring.post', mat);
  root.add(post);
  const names = mereNames('mooring');
  root.userData = {
    parts: { post }, mat, tris: mereTris(names), pieces: names.length, r: R.r, h: R.h,
    anim: mereMooringAnim, play() {}
  };
  mereCommon(root, [mat]);
  mereMooringAnim(root, 0, false, 0);
  return root;
}
function mereMooringAnim(root, t, moving, dt) {
  const u = root.userData; u.mat.userData.u.uTime.value = mereT(root, t);
}
