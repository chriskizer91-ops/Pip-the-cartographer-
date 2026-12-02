// Conch horn (I1 key items, row 2: three-quarter, side and end views; the lower-right picture shows Pip blowing it): a 1.12 m pink
// conch shell with red-and-cream stripes, two spiked shoulders, a stepped spire on top and an open, wavy bell; a brass mouthpiece
// (lip ring, tube, collar) at the narrow end and a teal rope loop hanging from two brass rings underneath.
// Frame: origin = the lip end of the brass mouthpiece (where Pip's mouth goes), horn along +z (bell and spire away from Pip when he
// faces +z), y up, the rope loop hangs at -y. Held to the mouth:
//   const horn = makeConchHorn(); pip.userData.J.head.add(horn); horn.position.set(0, mouthY, mouthZ);   (bell pointing ahead)
// Pieces: horn (still) and rope (on a pivot between its two rings; it swings gently, and hard when blown). No floor.
// play('blow'): 0.7 s - the horn swells out from the mouthpiece (bell end biggest), shakes, the rope swings; the scene adds the sound.
// Frozen frames: userData.pose = { t, still, act: 'blow', at }.
const surveyConchhornActs = { blow: .7 };
function makeConchHorn() {
  surveyInit();
  const R = surveyRig('conchhorn'), mat = makeSurveyMat({ lit: .3 });
  const root = new THREE.Group(), body = new THREE.Group(), horn = surveyMesh('conchhorn.horn', mat);
  const rope = surveyPivot('conchhorn.rope', mat, R.ropePivot);
  body.add(horn, rope); root.add(body);
  const names = surveyNames('conchhorn');
  const u = root.userData = {
    parts: { body, horn, rope }, mat, tris: surveyTris(names), pieces: names.length, length: R.length,
    ropeAxis: new THREE.Vector3(...R.ropeAxis), anim: surveyConchhornAnim,
    play(name) { if (name === 'blow') surveyStart(root, name); }
  };
  surveyCommon(root, [mat]);
  surveyConchhornAnim(root, 0, false, 0);
  return root;
}
function surveyConchhornAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, A = surveyAct(root, dt, surveyConchhornActs), b = u.parts.body;
  const tt = surveyT(root, t), still = Q && Q.still;
  let swell = 0, shake = 0, s = 0;
  if (A && A.name === 'blow') {
    s = Math.min(1, A.at / surveyConchhornActs.blow);
    swell = Math.sin(Math.PI * Math.min(1, s / .55)) * (s < .55 ? 1 : 0) + (s >= .55 ? Math.sin(Math.PI * (s - .55) / .45) * .25 : 0);   // big swell, small rebound
    shake = Math.sin(Math.PI * s) * (1 - s * .4);
  }
  // swell grows the horn out from the mouthpiece (z most: the bell pushes forward); shake = quick wobble about the mouthpiece
  const k = .14 * swell;
  b.scale.set(1 + k * .8, 1 + k * .8, 1 + k);
  const w = shake * .07, f = A ? A.at * 46 : 0;
  b.rotation.set(w * Math.sin(f), w * .8 * Math.sin(f * 1.3 + 1.1), w * .6 * Math.sin(f * .9 + 2));
  // rope: gentle idle swing about the line through its two rings, flung out by the blow
  const ang = (still ? 0 : .12 * Math.sin(tt * 1.7)) + (A ? .55 * Math.sin(Math.PI * s) * Math.sin(A.at * 18) : 0);
  u.parts.rope.quaternion.setFromAxisAngle(u.ropeAxis, ang);
}
