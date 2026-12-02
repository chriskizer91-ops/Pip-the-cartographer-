// Bucket lift cage (K2 cove structures kit, middle row right): a square timber post on a two-block stone footing with grass, a beam
// reaching out along -x with a brace and an iron cap, an iron strap holding a big wooden pulley (two flanges round a groove), the
// braided rope down from the groove to an iron ring, and four sling ropes from the ring to the corners of a slatted timber cage
// (bottom tray, four corner posts, top rails, a slat in each side, iron corner plates, bolts).
// Pieces: base (still; the grass tips sway), post (its lower length stretches with setTop), head (beam, brace, cap, strap: moves
// up / down with setTop), pulley (on a pivot at its axle, coveworksRig('bucketlift').axle; turns as the cage moves), rope (stretched
// between the ring and the groove), cage (with ring and slings; rides up and down with setLift).
// userData.setLift(h): raises the cage h metres off the ground (0 = resting on the ground; clamped to 0 .. userData.maxLift(), which
// keeps the ring under the groove). userData.setTop(y): puts the pulley's axle at height y (metres above the base; the drawn height
// is rig.axle[1], at least rig.minTop) - the post stretches, the head and pulley move with it, the rope stretches, and the lift's
// travel grows by the same amount. The cage floor is a floor: userData.floor = { y, w, d, x, z, part: 'cage' } (x, z = its centre;
// it rides on parts.cage). No one-shots. Frozen frames: userData.pose = { t, still, lift, top }.
function makeBucketLift() {
  coveworksInit();
  const R = coveworksRig('bucketlift'), mat = makeCoveworksMat({ lit: .3, sway: .03, swayFreq: 1.2 }), cmat = makeCoveworksMat({ lit: .3 });
  const root = new THREE.Group(), base = coveworksMesh('bucketlift.base', mat);
  const post = coveworksMesh('bucketlift.post', cmat); post.geometry = post.geometry.clone();
  const rope = coveworksMesh('bucketlift.rope', cmat); rope.geometry = rope.geometry.clone();
  const head = new THREE.Group(); head.add(coveworksMesh('bucketlift.head', cmat));
  const pulley = coveworksPivot('bucketlift.pulley', cmat, R.axle); head.add(pulley);
  const cage = new THREE.Group(); cage.add(coveworksMesh('bucketlift.cage', cmat));
  root.add(base, post, head, rope, cage);
  const names = coveworksNames('bucketlift');
  const u = root.userData = {
    parts: { base, post, head, pulley, rope, cage }, mat, cmat, tris: coveworksTris(names), pieces: names.length,
    lift: 0, top: R.axle[1], axle: R.axle, groove: R.groove,
    postY: Float32Array.from(post.geometry.attributes.position.array), ropeY: Float32Array.from(rope.geometry.attributes.position.array),
    floor: { y: R.floor.y, w: R.floor.w, d: R.floor.d, x: R.floor.x, z: R.floor.z, part: 'cage' },
    maxLift() { return Math.max(0, R.maxLift + (u.top - R.axle[1])); },
    setLift(h) { u.lift = Math.max(0, Math.min(u.maxLift(), h)); coveworksBucketLiftApply(root, u.lift, u.top); },
    setTop(y) { u.top = Math.max(R.minTop, y); u.lift = Math.min(u.lift, u.maxLift()); coveworksBucketLiftApply(root, u.lift, u.top); },
    anim: coveworksBucketLiftAnim, play() {}
  };
  coveworksCommon(root, [mat, cmat]);
  coveworksBucketLiftAnim(root, 0, false, 0);
  return root;
}
function coveworksBucketLiftApply(root, lift, top) {
  const u = root.userData, R = coveworksRig('bucketlift'), dy = top - R.axle[1];
  u.parts.head.position.y = dy;
  u.parts.cage.position.y = lift;
  u.parts.pulley.rotation.z = -lift / u.groove;                 // the rope's free side rises with the cage: the sheave rolls with it
  // post: the part above postCut (where the brace meets it) moves with the head; below it, the post stretches from its foot
  const pp = u.parts.post.geometry.attributes.position, P0 = u.postY, y0 = R.postFoot, yc = R.postCut;
  for (let i = 0; i < pp.count; i++) {
    const y = P0[i * 3 + 1]; pp.array[i * 3 + 1] = y >= yc - 1e-3 ? y + dy : y + dy * Math.max(0, (y - y0) / (yc - y0));
  }
  pp.needsUpdate = true; u.parts.post.geometry.computeBoundingSphere();
  // rope: its bottom ring rides with the cage, everything from the groove up (the bend over the sheave) with the head
  const rp = u.parts.rope.geometry.attributes.position, Q0 = u.ropeY, mid = (R.ropeBot + R.ropeTop) / 2;
  for (let i = 0; i < rp.count; i++) { const y = Q0[i * 3 + 1]; rp.array[i * 3 + 1] = y < mid ? y + lift : y + dy; }
  rp.needsUpdate = true; u.parts.rope.geometry.computeBoundingSphere();
}
function coveworksBucketLiftAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, tt = coveworksT(root, t), sw = Q && Q.still ? 0 : 1;
  if (Q && (Q.lift !== undefined || Q.top !== undefined)) {
    const top = Q.top ?? u.top, lim = Math.max(0, coveworksRig('bucketlift').maxLift + (top - u.axle[1]));
    coveworksBucketLiftApply(root, Math.max(0, Math.min(lim, Q.lift ?? u.lift)), top);
  } else coveworksBucketLiftApply(root, u.lift, u.top);
  u.mat.userData.u.uTime.value = tt; u.mat.userData.u.uSway.value = .03 * sw;
}
