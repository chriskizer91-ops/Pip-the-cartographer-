// Sandstone stepping block (K2 cove structures kit, bottom row, second): a squat faceted sandstone block about 1 m across and 0.44 m
// tall. Its four sides lean out from the bottom edge to a mid ridge and back in to the top edge, every vertical corner is cut, and
// each side breaks into the drawn triangle facets. One still piece: block. The top is flat: a floor Pip can stand on,
// userData.floor = { y, w, d } centred on the origin. Snapclaw (the hiding crab) is painted to look like this block when tucked in.
// Nothing moves; userData.pose is accepted (frozen frames) but changes nothing.
function makeStepBlock() {
  coveworksInit();
  const R = coveworksRig('stepblock'), mat = makeCoveworksMat({ lit: .3 });
  const root = new THREE.Group(), body = coveworksMesh('stepblock.block', mat);
  root.add(body);
  const names = coveworksNames('stepblock');
  root.userData = {
    parts: { body }, mat, tris: coveworksTris(names), pieces: names.length,
    floor: { y: R.floor.y, w: R.floor.w, d: R.floor.d }, size: R.size,
    anim: coveworksStepBlockAnim, play() {}
  };
  coveworksCommon(root, [mat]);
  return root;
}
function coveworksStepBlockAnim(root, t, moving, dt) { root.userData.mat.userData.u.uTime.value = coveworksT(root, t); }
