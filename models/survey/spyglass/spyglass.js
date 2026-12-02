// Surveyor's spyglass (I1 key items, row 1: three-quarter, side and end views): a 0.80 m brass spyglass held by Pip - a twelve-sided
// brass objective rim with a blue faceted lens, a tapered brass barrel, two brass bands round a teal wrap with two X stitches (on its
// +z side), a tapered brass draw tube and an eyepiece cap whose end carries a gold eight-point star on teal.
// Frame (like the Clover Blade): origin = the grip (centre of the tube in the middle of the teal wrap, where the paw closes), tube along
// y, objective (lens) toward +y (y = +0.410), eyepiece toward -y (y = -0.391 closed), the X stitches face +z. Hold it like the blade:
//   const glass = makeSpyglass(); pip.userData.J.handL.add(glass);   (rotate the group to aim the objective; the hand closes at 0,0,0)
// Pieces: body (still), draw1 (inner draw tube, hidden inside the body when closed) and draw2 (tapered draw tube + eyepiece + star).
// play('extend') pulls the eyepiece out (draw2 first, then draw1) to 1.07 m long; play('retract') pushes it back. No floor.
// Frozen frames: userData.pose = { t, still, act: 'extend' | 'retract', at } or { ext: 0..1 } (0 = closed, 1 = fully out).
const surveySpyglassActs = { extend: .7, retract: .55 };
function makeSpyglass() {
  surveyInit();
  const R = surveyRig('spyglass'), mat = makeSurveyMat({ lit: .3 });
  const root = new THREE.Group(), body = surveyMesh('spyglass.body', mat);
  const draw1 = surveyMesh('spyglass.draw1', mat), draw2 = surveyMesh('spyglass.draw2', mat);
  root.add(body, draw1, draw2);
  const names = surveyNames('spyglass');
  const u = root.userData = {
    parts: { body, draw1, draw2 }, mat, tris: surveyTris(names), pieces: names.length, length: R.length, ext: 0, open: 0,
    anim: surveySpyglassAnim,
    play(name) {
      if (name === 'extend' && u.open < 1) { u.from = u.ext; u.open = 1; surveyStart(root, name); }
      else if (name === 'retract' && u.open > 0) { u.from = u.ext; u.open = 0; surveyStart(root, name); }
    }
  };
  surveyCommon(root, [mat]);
  surveySpyglassAnim(root, 0, false, 0);
  return root;
}
const surveySpyglassEase = x => { x = Math.max(0, Math.min(1, x)); return x * x * (3 - 2 * x); };
function surveySpyglassAnim(root, t, moving, dt) {
  const u = root.userData, R = surveyRig('spyglass'), Q = u.pose, A = surveyAct(root, dt, surveySpyglassActs);
  let e = u.open;
  if (Q && Q.ext !== undefined) e = Q.ext;
  else if (A) {
    const s = A.at / surveySpyglassActs[A.name], from = Q ? (A.name === 'extend' ? 0 : 1) : (u.from ?? (A.name === 'extend' ? 0 : 1));
    const to = A.name === 'extend' ? 1 : 0, k = surveySpyglassEase(s);
    e = from + (to - from) * k;
  }
  u.ext = e;
  // the eyepiece tube comes out of the inner tube first (first half), then pulls the inner tube out of the body (second half)
  const a = surveySpyglassEase(e * 2), b = surveySpyglassEase(e * 2 - 1);
  u.parts.draw1.position.y = -R.ext1 * b;
  u.parts.draw2.position.y = -R.ext1 * b - R.ext2 * a;
}
