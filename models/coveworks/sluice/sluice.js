// Sluice gate with crank (K2 cove structures kit, middle row left): a gate of four thick planks with two bolted iron bands, sliding in
// two iron posts between two stepped stone piers; a timber lintel beam with iron straps and two timber blocks on top, the dark nut block
// under the beam with the gate's lifting stem, grass on the pier stones, and an iron crank wheel with a wooden grip on the right pier.
// Pieces: body (still; the grass tips sway in the wind), gate (slides straight up in its posts, behind the beam; its stem rises up
// through the nut and the hole in the beam's top) and wheel (on a pivot at the hub, coveworksRig('sluice').hub, turning about
// coveworksRig('sluice').axle). userData.setGate(0..1) sets the gate (0 = shut, 1 = fully up, rig.rise metres); the wheel turns
// rig.turns times over the full travel. play('open') / play('close') wind it up / down over 2 s (eased) and leave it there.
// Frozen frames: userData.pose = { t, still, act, at, gate }. No floor.
const COVEWORKS_SLUICE_ACTS = { open: 2.0, close: 2.0 };
function makeSluiceGate() {
  coveworksInit();
  const R = coveworksRig('sluice'), mat = makeCoveworksMat({ lit: .3, sway: .025, swayFreq: 1.2 }), gmat = makeCoveworksMat({ lit: .3 });
  const root = new THREE.Group(), body = coveworksMesh('sluice.body', mat), gate = coveworksMesh('sluice.gate', gmat);
  const wheel = coveworksPivot('sluice.wheel', gmat, R.hub);
  root.add(body, gate, wheel);
  const names = coveworksNames('sluice');
  const u = root.userData = {
    parts: { body, gate, wheel }, mat, gmat, tris: coveworksTris(names), pieces: names.length, gate: 0, rise: R.rise, hub: R.hub,
    axle: new THREE.Vector3(R.axle[0], R.axle[1], R.axle[2]).normalize(), turns: R.turns,
    setGate(v) { u.gate = Math.max(0, Math.min(1, v)); u.target = null; u.act = null; coveworksSluiceApply(root, u.gate); },
    anim: coveworksSluiceAnim,
    play(name) { if (!COVEWORKS_SLUICE_ACTS[name]) return; u.from = u.gate; u.target = name === 'open' ? 1 : 0; coveworksStart(root, name); }
  };
  coveworksCommon(root, [mat, gmat]);
  coveworksSluiceAnim(root, 0, false, 0);
  return root;
}
function coveworksSluiceApply(root, g) {
  const u = root.userData;
  u.parts.gate.position.y = u.rise * g;
  u.parts.wheel.quaternion.setFromAxisAngle(u.axle, -g * u.turns * Math.PI * 2);   // winding up turns the grip over the top, toward the gate
}
function coveworksSluiceAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, tt = coveworksT(root, t), sw = Q && Q.still ? 0 : 1;
  const A = coveworksAct(root, dt, COVEWORKS_SLUICE_ACTS);
  let g = u.gate;
  if (A) {
    const to = A.name === 'open' ? 1 : 0, from = Q ? (Q.gate ?? 1 - to) : (u.from ?? 1 - to);
    const k = Math.min(1, A.at / COVEWORKS_SLUICE_ACTS[A.name]), e = k * k * (3 - 2 * k);
    g = from + (to - from) * e;
  } else if (Q && Q.gate !== undefined) g = Q.gate;
  else if (u.target !== null && u.target !== undefined) { g = u.target; u.target = null; }     // a one-shot just ended: settle on its end
  if (!Q) u.gate = g;
  coveworksSluiceApply(root, g);
  u.mat.userData.u.uTime.value = tt; u.mat.userData.u.uSway.value = .025 * sw;
}
