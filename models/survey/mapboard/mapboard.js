// Map board on two posts (K0 cartographer's kit, bottom-right): a board of five thick planks between two square posts with brass
// pyramid caps (the two top planks run on past the left post, a short cleat sits in front of the right post), two teal rope turns
// lashed round each post at the board's foot, a faceted stone foot under each post, and a parchment map pinned to the board's front
// with four brass studs (one more stud on the left post, one on the right cleat). About 2 m wide, 1.86 m tall, facing +z.
// One still piece: board. Nothing moves; userData.pose is accepted (frozen frames) but changes nothing. No floor.
// surveyRig('mapboard'): posts (x of the two post centres), postHalf, boardY / boardZ (the plank board's extent), mapZ (the map's face).
function makeMapBoard() {
  surveyInit();
  const R = surveyRig('mapboard'), mat = makeSurveyMat({ lit: .3 });
  const root = new THREE.Group(), body = surveyMesh('mapboard.board', mat);
  root.add(body);
  const names = surveyNames('mapboard');
  root.userData = {
    parts: { body }, mat, tris: surveyTris(names), pieces: names.length, size: R.width,
    anim: surveyMapBoardAnim, play() {}
  };
  surveyCommon(root, [mat]);
  return root;
}
function surveyMapBoardAnim(root, t, moving, dt) { root.userData.mat.userData.u.uTime.value = surveyT(root, t); }
