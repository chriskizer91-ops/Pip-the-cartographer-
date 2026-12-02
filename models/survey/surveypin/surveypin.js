// Survey pin (K0 cartographer's kit, top-left): a brass survey pin (faceted knob, two collars, a flange) standing in a cairn of
// grey-pink stones with two grass tufts, a red swallow-tail pennant flying from the pin along +x. About 1.6 m tall.
// Pieces: base (pin + stones + grass, still; the grass tips sway in the wind) and pennant (on a pivot at the pin's axis,
// surveyRig('surveypin').pivot; it flutters: a slow swing about the pin plus a wind ripple that grows toward the tails).
// play('plant') = a short brass glint (a glow flash on the pin's brass, from the atlas glow mask) and a quick flick of the pennant.
// Frozen frames: userData.pose = { t, still, act, at }. No floor.
const SURVEY_SURVEYPIN_ACTS = { plant: 1.1 };
function makeSurveyPin() {
  surveyInit();
  const R = surveyRig('surveypin');
  const mat = makeSurveyMat({ lit: .3, sway: .025, swayFreq: 1.2, glow: 0, tint: [.55, .4, .1] });
  const fmat = makeSurveyMat({ lit: .3, sway: .07, swayFreq: 2.2 });
  const root = new THREE.Group(), base = surveyMesh('surveypin.base', mat), pennant = surveyPivot('surveypin.pennant', fmat, R.pivot);
  root.add(base, pennant);
  const names = surveyNames('surveypin');
  root.userData = {
    parts: { base, pennant }, mat, fmat, tris: surveyTris(names), pieces: names.length, size: R.height,
    anim: surveySurveyPinAnim, play(name) { if (SURVEY_SURVEYPIN_ACTS[name]) surveyStart(root, name); }
  };
  surveyCommon(root, [mat, fmat]);
  surveySurveyPinAnim(root, 0, false, 0);
  return root;
}
function surveySurveyPinAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, still = !!(Q && Q.still), tt = surveyT(root, t), sw = still ? 0 : 1;
  const A = surveyAct(root, dt, SURVEY_SURVEYPIN_ACTS);
  // pennant: swings about the pin (it streams out along +x and waves toward / away from the front)
  let ry = (Math.sin(tt * 2.1) * .22 + Math.sin(tt * 3.7 + 1.1) * .08) * sw, glow = 0;
  if (A && A.name === 'plant') {
    const a = A.at;
    glow = 1.6 * Math.exp(-Math.pow((a - .12) / .11, 2)) + .5 * Math.exp(-Math.pow((a - .45) / .12, 2));   // a bright glint, then a softer second gleam
    ry += .35 * Math.sin(a * 11) * Math.exp(-a * 3.2);                                                   // the pennant flicks as the pin is planted
  }
  u.parts.pennant.rotation.set(0, ry, 0);
  u.mat.userData.u.uGlow.value = glow;
  u.mat.userData.u.uTime.value = tt; u.mat.userData.u.uSway.value = .025 * sw;
  u.fmat.userData.u.uTime.value = tt; u.fmat.userData.u.uSway.value = .07 * sw;
}
