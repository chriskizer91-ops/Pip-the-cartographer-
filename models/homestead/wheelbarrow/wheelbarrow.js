// Wheelbarrow (K3 farm kit, middle row right): a flared plank tray with a thick bolted top rim on two straight rails, a handle on
// the back end of each rail with an iron band, two raked legs with a low brace and a back strut each, and a spoked wheel (iron tyre
// on a wooden rim, six spokes, iron hub) on its axle between the rails' front ends.
// makeWheelbarrow() -> THREE.Group; base y = 0, wheel at the front (+z), handles at the back (-z), footprint centred, 1 unit = 1 m
// (1.5 m long). Pieces: body (still) and wheel (on a pivot at the hub, homesteadRig('wheelbarrow').hub, turning about the x axle).
// userData.setRoll(angle) sets the wheel's turn in radians (positive = rolling forward, +z); userData.radius is the tyre radius, so a
// level moving the barrow d metres forward calls setRoll(roll + d / radius). Frozen frames: userData.pose = { t, still, roll }.
// No floor, no one-shots.
function makeWheelbarrow() {
  homesteadInit();
  const R = homesteadRig('wheelbarrow');
  const mat = makeHomesteadMat({ lit: .3 });
  const root = new THREE.Group(), body = homesteadMesh('wheelbarrow.body', mat), wheel = homesteadPivot('wheelbarrow.wheel', mat, R.hub);
  root.add(body, wheel);
  const names = homesteadNames('wheelbarrow');
  const u = root.userData = {
    parts: { body, wheel }, mat, tris: homesteadTris(names), pieces: names.length, size: R.length, radius: R.radius, hub: R.hub, roll: 0,
    setRoll(a) { u.roll = a; wheel.rotation.x = a; },
    anim: homesteadWheelbarrowAnim, play() {}
  };
  homesteadCommon(root, [mat]);
  homesteadWheelbarrowAnim(root, 0, false, 0);
  return root;
}
function homesteadWheelbarrowAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose;
  u.parts.wheel.rotation.x = Q && Q.roll !== undefined ? Q.roll : u.roll;
  u.mat.userData.u.uTime.value = homesteadT(root, t);
}
