// Ink blot (K0 cartographer's kit, bottom row third): a flat, glossy dark-violet ink puddle (five rounded lobes, its drawn violet and
// white highlights painted from the art) with a rounded dark rim, and three small droplets lying to its right. About 1 m across,
// lying on the ground (the top is 1.2 cm up), the drawing's front toward +z, origin in the middle of its footprint, base at y = 0.
// One still piece: ink (top + rim band + droplets). No glow, no floor, no one-shots. Frozen frames: userData.pose = { t, still }.
function makeInkBlot() {
  surveyInit();
  const R = surveyRig('inkblot');
  const mat = makeSurveyMat({ lit: .3 });
  const root = new THREE.Group(), ink = surveyMesh('inkblot.ink', mat);
  root.add(ink);
  const names = surveyNames('inkblot');
  root.userData = {
    parts: { ink }, mat, tris: surveyTris(names), pieces: names.length, size: R.size, drops: R.drops,
    anim() {}, play() {}
  };
  surveyCommon(root, [mat]);
  return root;
}
