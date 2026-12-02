// Torn map corner (K0 cartographer's kit, top row right): a torn, slightly curled corner of a parchment map (river, green land, a
// dashed red route) with a raised red wax seal (a compass star stamped on it) and two red ribbon tails. About 0.6 m across, the map
// face toward +z, origin at its centre (a pickup: the scene adds the spin and bob).
// Pieces: map (paper front + plain parchment back + the wax seal; the seal glows faintly from the atlas glow mask) and ribbon (the
// two tails, drawn double sided). anim = the seal's glow breathes slowly. No one-shots, no floor. Frozen frames: userData.pose = { t, still }.
function makeMapCorner() {
  surveyInit();
  const R = surveyRig('mapcorner');
  const mat = makeSurveyMat({ lit: .3, glow: .45, tint: [.5, .06, .02] });
  const rmat = makeSurveyMat({ lit: .3, side: THREE.DoubleSide });
  const root = new THREE.Group(), map = surveyMesh('mapcorner.map', mat), ribbon = surveyMesh('mapcorner.ribbon', rmat);
  root.add(map, ribbon);
  const names = surveyNames('mapcorner');
  root.userData = {
    parts: { map, ribbon }, mat, rmat, tris: surveyTris(names), pieces: names.length, size: R.size[0], seal: R.seal,
    anim: surveyMapCornerAnim, play() {}
  };
  surveyCommon(root, [mat, rmat]);
  surveyMapCornerAnim(root, 0, false, 0);
  return root;
}
function surveyMapCornerAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, still = !!(Q && Q.still), tt = surveyT(root, t);
  // the wax seal glows faintly and breathes slowly (a frozen still frame holds the middle glow)
  u.mat.userData.u.uGlow.value = still ? .45 : .45 + .25 * Math.sin(tt * 2.2);
}
