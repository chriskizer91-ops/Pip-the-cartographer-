// Ink bottle and quill (K0 cartographer's kit, bottom row second): a faceted dark-violet glass ink bottle (8-sided) with a brass
// neck ring and a dark opening, a cream-and-brown feather quill standing in it, leaning toward +x. About 0.5 m tall with the quill,
// base at y = 0, bottle axis at x = z = 0. Pieces (both still): 'inkbottle.bottle' and 'inkbottle.quill' (one sheet, drawn on both
// sides by its own material). No floor, no one-shots.
function makeInkBottle() {
  surveyInit();
  const R = surveyRig('inkbottle');
  const mat = makeSurveyMat({ lit: .3 });
  const qmat = makeSurveyMat({ lit: .3, side: THREE.DoubleSide });
  const root = new THREE.Group(), bottle = surveyMesh('inkbottle.bottle', mat), quill = surveyMesh('inkbottle.quill', qmat);
  root.add(bottle, quill);
  const names = surveyNames('inkbottle');
  root.userData = { parts: { bottle, quill }, mat, qmat, tris: surveyTris(names), pieces: names.length, size: R.height, anim() {}, play() {} };
  surveyCommon(root, [mat, qmat]);
  return root;
}
