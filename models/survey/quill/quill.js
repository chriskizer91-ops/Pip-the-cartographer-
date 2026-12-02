// Inkwell Quill (I1 key items, row 4: front, edge and back views): a cream-and-white crystal-cut feather (one faceted solid, curving
// to +x at the top), a gold-teal-gold collar with a small teal gem on its front, a gold pen nib whose point glows, and a small drop of
// golden light hanging just under the nib.
// Frame (like the Clover Blade): origin = the grip (centre of the teal band on the collar, where Pip's paw closes), quill along +y
// (feather tip y = +0.294), nib point toward -y (y = -0.106), the drop below it, the feather's drawn face (and the gem) toward +z.
//   const quill = makeInkwellQuill(); pip.userData.J.handL.add(quill);   (the paw closes at 0,0,0)
// Pieces: body (feather, collar, nib - still) and drop (on a pivot at its top: it swells a little with the pulse; hide it with
// root.userData.parts.drop.visible = false if it should not show). The nib's point and the drop glow (atlas alpha + uGlow), pulsing
// slowly (rig.pulse rad/s, about one breath every 3 s). No one-shots, no floor.
// Frozen frames: userData.pose = { t, still } (the pulse follows t).
function makeInkwellQuill() {
  surveyInit();
  const R = surveyRig('quill'), mat = makeSurveyMat({ lit: .3, glow: .45, tint: [.45, .3, .03] });
  const root = new THREE.Group(), body = surveyMesh('quill.body', mat), drop = surveyPivot('quill.drop', mat, R.drop);
  root.add(body, drop);
  const names = surveyNames('quill');
  root.userData = {
    parts: { body, drop }, mat, tris: surveyTris(names), pieces: names.length, length: R.length,
    anim: surveyQuillAnim, play() {}
  };
  surveyCommon(root, [mat]);
  surveyQuillAnim(root, 0, false, 0);
  return root;
}
function surveyQuillAnim(root, t, moving, dt) {
  const u = root.userData, R = surveyRig('quill'), T = surveyT(root, t), p = .5 + .5 * Math.sin(T * R.pulse);
  u.mat.userData.u.uGlow.value = .05 + .75 * p;                     // the nib's point and the drop breathe slowly
  u.parts.drop.scale.setScalar(.9 + .18 * p);                       // the drop swells a little with the glow (hangs from its top)
}
