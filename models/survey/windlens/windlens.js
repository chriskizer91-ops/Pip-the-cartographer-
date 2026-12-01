// Wind Lens (I1 key items, row 3: front, edge and front three-quarter views): a key item / pickup - a round 16-sided gold rim around blue
// glass painted with pale wind curls, an octagonal gold ring loop on top and three crystal-cut cream-and-teal feathers on each side,
// swept a little back.
// Frame: origin = the centre of the lens (pickup: origin at its centre), the glass faces +z, the loop at +y, the wings along x.
// Pieces: body (rim, loop, wings - still) and curls (the glass disc, front and back): it turns slowly about z (rig.spin rad/s) so the
// wind curls drift round, and the curls glow (atlas alpha + uGlow on its own material, breathing gently). No one-shots, no floor.
// Frozen frames: userData.pose = { t, still } (the disc's turn follows t).
function makeWindLens() {
  surveyInit();
  const R = surveyRig('windlens'), mat = makeSurveyMat({ lit: .3 });
  const gmat = makeSurveyMat({ lit: .3, glow: .55, tint: [.2, .42, .42] });
  const root = new THREE.Group(), body = surveyMesh('windlens.body', mat), curls = surveyMesh('windlens.curls', gmat);
  root.add(body, curls);
  const names = surveyNames('windlens');
  root.userData = {
    parts: { body, curls }, mat, glowMat: gmat, tris: surveyTris(names), pieces: names.length, across: R.across,
    anim: surveyWindLensAnim, play() {}
  };
  surveyCommon(root, [mat, gmat]);
  surveyWindLensAnim(root, 0, false, 0);
  return root;
}
function surveyWindLensAnim(root, t, moving, dt) {
  const u = root.userData, R = surveyRig('windlens'), T = surveyT(root, t);
  u.parts.curls.rotation.z = -T * R.spin;                                   // the curls drift round, clockwise seen from the front
  u.glowMat.userData.u.uGlow.value = .5 + .12 * Math.sin(T * 2.1);           // the glow breathes a little
}
