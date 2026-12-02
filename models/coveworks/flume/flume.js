// Water flume section (K2 cove structures kit, middle row, middle): a 4 m timber trough (two thick side walls on a floor board, open on
// top) wrapped by four iron U-straps, standing on three splayed trestles (two legs and an X of braces each) on stone footings.
// makeFlume(opt) -> THREE.Group; base y = 0, the trough runs along z from -2 to +2 m (ends flush, so sections tile end to end with
// their origins 4 m apart along z; the drawn spill is at the +z end), centred on x = 0.
// Pieces: flume (still), water (the drawn water surface; userData.setWater(false) hides it when the level runs its own water),
// spill (the drawn fall off the +z end and its foam; userData.setSpill(false) hides it - show it only on the last section of a run;
// opt.spill === false starts it hidden). userData.channel = { y (inside floor height), w (inside width), x (its centre), top, water }.
// opt.sections = n (default 1) builds n sections in a row toward -z (section k's origin at z = -4k), the spill only on the first (+z end).
// Nothing moves; userData.pose (frozen frames) may carry { water, spill } (booleans).
function makeFlume(opt = {}) {
  coveworksInit();
  const R = coveworksRig('flume'), mat = makeCoveworksMat({ lit: .3 }), wmat = makeCoveworksMat({ side: THREE.DoubleSide, lit: .2 });
  const root = new THREE.Group(), body = coveworksMesh('flume.flume', mat), water = coveworksMesh('flume.water', wmat), spill = coveworksMesh('flume.spill', wmat);
  root.add(body, water, spill);
  spill.visible = opt.spill !== false;
  const more = [];
  for (let k = 1; k < (opt.sections || 1); k++) {
    const b = coveworksMesh('flume.flume', mat), w = coveworksMesh('flume.water', wmat); b.position.z = w.position.z = -R.len * k; root.add(b, w); more.push(w);
  }
  const names = coveworksNames('flume');
  root.userData = {
    parts: { body, water, spill }, mat, wmat, tris: coveworksTris(names) + (coveworksTris(['flume.flume']) + coveworksTris(['flume.water'])) * more.length, pieces: names.length, more,
    channel: Object.assign({}, R.channel), len: R.len, ends: [-R.len / 2, R.len / 2], trestles: R.trestles,
    anim: coveworksFlumeAnim, play() {},
    setWater(on) { water.visible = !!on; more.forEach(w => { w.visible = !!on; }); }, setSpill(on) { spill.visible = !!on; }
  };
  coveworksCommon(root, [mat, wmat]);
  return root;
}
function coveworksFlumeAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose;
  if (Q && Q.water !== undefined) u.setWater(Q.water);
  if (Q && Q.spill !== undefined) u.parts.spill.visible = !!Q.spill;
  u.mat.userData.u.uTime.value = coveworksT(root, t);
}
