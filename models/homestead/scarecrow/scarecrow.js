// Scarecrow (K3 farm kit, top row first): a wooden post with a rope at the waist and a straw skirt, a tattered cream shirt with teal
// hems, a burlap ball head with a stitched smile, a red neckerchief, a tilted straw hat with a teal band and a little feather, a straw
// tuft for its right hand and a leather glove pointing out along +x on its left arm. About 2.5 m tall, facing +z.
// Pieces: body (still; the straw skirt, the straw hand and the hat fringe sway in the wind) and arm (sleeve + cuff + glove, on a pivot
// at the left shoulder, homesteadRig('scarecrow').pivot).
// userData.setPoint(yaw): turns the pointing arm about the shoulder (radians about +y; 0 = as drawn, out along +x; negative swings the
// finger toward the front (+z), positive toward the back; kept within -1.4 .. 1.2). userData.pointAt(x, z): the same, aimed at a point
// in the scarecrow's own frame. The arm eases to its new aim (about half a second). No one-shots, no floor.
// Frozen frames: userData.pose = { t, still, point } (point = yaw, optional).
function makeScarecrow() {
  homesteadInit();
  const R = homesteadRig('scarecrow');
  const mat = makeHomesteadMat({ lit: .3, sway: .05, swayFreq: 1.3 }), amat = makeHomesteadMat({ lit: .3 });
  const root = new THREE.Group(), body = homesteadMesh('scarecrow.body', mat), arm = homesteadPivot('scarecrow.arm', amat, R.pivot);
  root.add(body, arm);
  const names = homesteadNames('scarecrow');
  const clamp = a => Math.max(-1.4, Math.min(1.2, a));
  root.userData = {
    parts: { body, arm }, mat, amat, tris: homesteadTris(names), pieces: names.length, size: R.height,
    aim: 0, aimNow: 0,
    setPoint(yaw) { root.userData.aim = clamp(+yaw || 0); },
    pointAt(x, z) { root.userData.aim = clamp(Math.atan2(-(z - R.pivot[2]), x - R.pivot[0])); },
    anim: homesteadScarecrowAnim, play() {}
  };
  homesteadCommon(root, [mat, amat]);
  homesteadScarecrowAnim(root, 0, false, 0);
  return root;
}
function homesteadScarecrowAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, still = !!(Q && Q.still), tt = homesteadT(root, t), sw = still ? 0 : 1;
  if (Q && Q.point !== undefined) u.aimNow = Q.point;
  else if (Q) u.aimNow = u.aim;
  else u.aimNow += (u.aim - u.aimNow) * Math.min(1, (dt || 0) * 6);
  // the arm: its aim, plus a slow creak in the wind (a little droop and swing about the shoulder)
  u.parts.arm.rotation.set(Math.sin(tt * .8) * .03 * sw, u.aimNow + Math.sin(tt * .55 + 1) * .03 * sw, Math.sin(tt * 1.1) * .025 * sw);
  u.mat.userData.u.uTime.value = tt; u.mat.userData.u.uSway.value = .05 * sw;
}
