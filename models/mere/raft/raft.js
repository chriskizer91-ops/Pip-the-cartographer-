// Log raft with pole (K4 wetland kit, middle row, middle): five 8-sided logs side by side with cut, ringed ends to the front (+z),
// two square cross-sticks near the ends, each with a rope lying along it and a rope lashing round the outer log at both ends, and a
// punting pole whose foot rests on the deck at the front right, leaning straight back over the raft.
// 260 triangles, one 256 tile. Pieces: raft (still) and pole (its own piece on a pivot at its foot: userData.parts.pole; the level
// can lift or turn it: set userData.poleLift (metres up) or move / turn parts.pole itself, or hide it).
// Floor: the flat log tops, userData.floor = { y, w, d }.
// The cross-sticks, ropes and lashings stand a little above the floor (up to about 0.2 m); there are no one-shots.
// Frozen frames: userData.pose = { t, still, lift } (lift = pole raised that many metres; nothing moves on its own).
function makeLogRaft() {
  mereInit();
  const R = mereRig('raft'), mat = makeMereMat({ lit: .3 });
  const root = new THREE.Group(), body = mereMesh('raft.raft', mat), pole = merePivot('raft.pole', mat, R.poleFoot);
  root.add(body, pole);
  const names = mereNames('raft');
  root.userData = {
    parts: { body, pole }, mat, tris: mereTris(names), pieces: names.length,
    floor: { y: R.floor.y, w: R.floor.w, d: R.floor.d }, poleFoot: R.poleFoot, poleTip: R.poleTip, poleHalf: R.poleHalf,
    anim: mereRaftAnim, play() {}
  };
  mereCommon(root, [mat]);
  mereRaftAnim(root, 0, false, 0);
  return root;
}
function mereRaftAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, lift = Q && Q.lift !== undefined ? Q.lift : u.poleLift;
  u.mat.userData.u.uTime.value = mereT(root, t);
  if (lift !== undefined) u.parts.pole.position.y = u.poleFoot[1] + lift;
}
