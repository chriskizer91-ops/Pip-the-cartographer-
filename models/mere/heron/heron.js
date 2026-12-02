// Heron statue (K4 wetland kit, bottom row, left): a carved stone heron standing on a two-step stone plinth, with leaf clumps and
// three pink flowers at the plinth's foot (placed once). 2.5 m from the plinth's bottom to the top of the head; the plinth's wide drawn
// face looks to +z and the heron faces along the camera's right in the drawing (beak toward +x / -z).
// 390 triangles, one 256 tile. Pieces: stone (plinth + heron, one-sided) and leaves (leaves, stems, flowers, double-sided).
// Static: nothing moves and there are no one-shots. No floor (the lower step's ledge is too narrow to stand on).
// Frozen frames: userData.pose = { t, still } (nothing changes).
function makeHeronStatue() {
  mereInit();
  const mat = makeMereMat({ lit: .3 }), leafMat = makeMereMat({ lit: .3, side: THREE.DoubleSide });
  const root = new THREE.Group(), stone = mereMesh('heron.stone', mat), leaves = mereMesh('heron.leaves', leafMat);
  root.add(stone, leaves);
  const names = mereNames('heron');
  root.userData = {
    parts: { stone, leaves }, mat, tris: mereTris(names), pieces: names.length,
    anim: mereHeronAnim, play() {}
  };
  mereCommon(root, [mat, leafMat]);
  mereHeronAnim(root, 0, false, 0);
  return root;
}
function mereHeronAnim(root, t, moving, dt) {
  root.userData.mat.userData.u.uTime.value = mereT(root, t);
}
