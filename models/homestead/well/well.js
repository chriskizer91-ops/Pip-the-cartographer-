// Stone well (K3 farm kit, top row, second): a round ring of stones (open shaft, dark inside), two square posts on the rim with tie
// beams and knee braces, a two-slope tiled roof, a rope windlass between the posts (rope-wound drum, axle with a thick left stub), the
// rope down to a staved bucket with two iron hoops and an iron bail, two leafy bushes at the foot and a rope end hanging off the right.
// makeStoneWell() -> THREE.Group; base y = 0, faces +z, the shaft's axis on x = z = 0, windlass along x, 1 unit = 1 m (2 m tall).
// Pieces: body (still; the leaves and the hanging rope end sway), roller (on a pivot on its axle, homesteadRig('well').axle, turns
// about x), rope (on a pivot at its top, stretches down), bucket (moves straight down and up).
// userData.shaft = { r, y }: the open shaft's inside radius and rim top (Pip can jump down it; it is dark down to rig.shaft.bottom).
// userData.setBucket(0..1) lowers the bucket (1 = rig.drop metres down, the drum turning to match); play('crank') lowers it into the
// shaft and winds it back up over 3.6 s. Frozen frames: userData.pose = { t, still, act, at, bucket }. No floor.
const homesteadWellActs = { crank: 3.6 };
function makeStoneWell() {
  homesteadInit();
  const R = homesteadRig('well'), root = new THREE.Group();
  const mat = makeHomesteadMat({ lit: .3, sway: .03, swayFreq: 1.1 }), pmat = makeHomesteadMat({ lit: .3 });
  const body = homesteadMesh('well.body', mat), roller = homesteadPivot('well.roller', pmat, R.axle);
  const rope = homesteadPivot('well.rope', pmat, R.ropeTop), bucket = homesteadMesh('well.bucket', pmat);
  root.add(body, roller, rope, bucket);
  const names = homesteadNames('well');
  const u = root.userData = {
    tris: homesteadTris(names), pieces: names.length, parts: { body, roller, rope, bucket }, mat, pmat,
    shaft: { r: R.shaft.r, y: R.shaft.y }, bucket: 0,
    setBucket(v) { u.bucket = Math.max(0, Math.min(1, v)); u.act = null; homesteadWellApply(root, u.bucket); },
    anim: homesteadWellAnim,
    play(name) { if (homesteadWellActs[name]) homesteadStart(root, name); }
  };
  homesteadCommon(root, [mat, pmat]);
  homesteadWellAnim(root, 0, false, 0);
  return root;
}
function homesteadWellApply(root, b) {
  const u = root.userData, R = homesteadRig('well'), d = b * R.drop;
  u.parts.bucket.position.y = -d;
  u.parts.rope.scale.y = (R.ropeLen + d) / R.ropeLen;
  u.parts.roller.rotation.x = d / R.drumR;          // the drum's front turns down as the rope pays out
}
function homesteadWellAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, tt = homesteadT(root, t), still = !!(Q && Q.still);
  const A = homesteadAct(root, dt, homesteadWellActs);
  let b = u.bucket;
  if (A) {      // crank: down over 1.6 s, a short pause at the bottom, back up over 1.6 s
    const s = A.at < 1.6 ? A.at / 1.6 : A.at < 2 ? 1 : Math.max(0, 1 - (A.at - 2) / 1.6);
    b = s * s * (3 - 2 * s);
  } else if (Q && Q.bucket !== undefined) b = Q.bucket;
  homesteadWellApply(root, b);
  u.mat.userData.u.uTime.value = still ? 0 : tt; u.mat.userData.u.uSway.value = still ? 0 : .03;
}
