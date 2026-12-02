// Rolled map (K0 cartographer's kit, bottom row first): a 0.7 m parchment roll lying on the ground along x, its spiral end at -x,
// map patches and red border lines painted from the drawing, tied with a teal ribbon (a band, a faceted knot on its +z side and two
// swallow-tail tails that hang down the front and lie on the ground). One still piece: 'rolledmap.map'. No floor, no one-shots.
function makeRolledMap() {
  surveyInit();
  const R = surveyRig('rolledmap');
  const mat = makeSurveyMat({ lit: .3 });
  const root = new THREE.Group(), map = surveyMesh('rolledmap.map', mat);
  root.add(map);
  const names = surveyNames('rolledmap');
  root.userData = { parts: { map }, mat, tris: surveyTris(names), pieces: names.length, size: R.length, anim() {}, play() {} };
  surveyCommon(root, [mat]);
  return root;
}
