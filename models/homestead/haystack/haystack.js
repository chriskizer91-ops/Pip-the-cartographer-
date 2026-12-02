// Haystack (K3 farm kit, middle row left): a round straw stack shingled in two layers of pointed straw bundles, tied round its neck
// with a rope band, a spiky straw crown above the rope and three loose straw clumps at its foot.
// makeHaystack() -> THREE.Group; base y = 0, faces +z, the stack's axis on x = z = 0, 1 unit = 1 m (2.0 m tall, about 2.8 m across).
// One still piece ('stack'). No floor (the top is a spiky crown), no one-shots. Frozen frames: userData.pose = { t, still }.
function makeHaystack() {
  homesteadInit();
  const R = homesteadRig('haystack');
  const mat = makeHomesteadMat({ lit: .3 });
  const root = new THREE.Group(), stack = homesteadMesh('haystack.stack', mat);
  root.add(stack);
  const names = homesteadNames('haystack');
  root.userData = {
    parts: { stack }, mat, tris: homesteadTris(names), pieces: names.length, size: R.height, radius: R.radius,
    anim: homesteadHaystackAnim, play() {}
  };
  homesteadCommon(root, [mat]);
  homesteadHaystackAnim(root, 0, false, 0);
  return root;
}
function homesteadHaystackAnim(root, t, moving, dt) {
  root.userData.mat.userData.u.uTime.value = homesteadT(root, t);
}
