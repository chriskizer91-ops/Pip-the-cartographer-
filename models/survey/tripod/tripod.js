// Surveyor's tripod (K0 cartographer's kit, top row middle): three square wooden legs with brass foot ferrules, brass collars and two
// braces to the back leg, a dark wooden hub under an octagonal brass cap with riveted brass leg clamps; on top a brass post with a
// round pivot knob carrying a brass-and-wood spyglass (eyepiece, draw tube, rings, bands, octagonal hood) with a blue faceted lens.
// Pieces: stand (still), yoke (turns about the head's vertical axis) and glass (turns with the yoke and tilts about the knob's axis,
// surveyRig('tripod').boss, through surveyRig('tripod').pivot). userData.setAim(yaw, pitch): radians from the drawn pose (yaw about
// the vertical, + = counter-clockwise seen from above; pitch + = objective up), pitch held within -0.6..0.6.
// Frozen frames: userData.pose = { t, still, aim: [yaw, pitch] }. No floor, no one-shots.
function makeSurveyTripod() {
  surveyInit();
  const R = surveyRig('tripod'), mat = makeSurveyMat({ lit: .3 });
  const root = new THREE.Group(), stand = surveyMesh('tripod.stand', mat);
  const head = new THREE.Group(), yoke = surveyMesh('tripod.yoke', mat), glass = surveyPivot('tripod.glass', mat, R.pivot);
  head.add(yoke, glass); root.add(stand, head);
  const names = surveyNames('tripod');
  const u = root.userData = {
    parts: { stand, head, yoke, glass }, mat, tris: surveyTris(names), pieces: names.length, pivot: R.pivot,
    boss: new THREE.Vector3(R.boss[0], R.boss[1], R.boss[2]).normalize(), yaw: 0, pitch: 0,
    setAim(yaw, pitch) { u.yaw = yaw; u.pitch = Math.max(-.6, Math.min(.6, pitch)); surveyTripodApply(root, u.yaw, u.pitch); },
    anim: surveyTripodAnim, play() {}
  };
  surveyCommon(root, [mat]);
  surveyTripodAnim(root, 0, false, 0);
  return root;
}
function surveyTripodApply(root, yaw, pitch) {
  const p = root.userData.parts;
  p.head.rotation.set(0, yaw, 0);                                   // the head's axis is the model's vertical through x = z = 0
  p.glass.quaternion.setFromAxisAngle(root.userData.boss, pitch);  // about the knob's axis, which turns with the head
}
function surveyTripodAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose;
  if (Q && Q.aim) surveyTripodApply(root, Q.aim[0], Math.max(-.6, Math.min(.6, Q.aim[1])));
  else surveyTripodApply(root, u.yaw, u.pitch);
}
