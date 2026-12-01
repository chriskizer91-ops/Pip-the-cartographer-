// Giant clam (K2 cove structures kit, bottom row, third and fourth drawings: shut, and open with its pearl): two thick pink shells with
// radiating ribs (real facets: a ridge at every rim corner, a groove between) and a scalloped cream rim band (18 corners: 9 crests,
// 9 valleys, the back valley at the hinge); a big faintly glowing pearl rests in the bottom shell's bowl.
// Pieces: body (the bottom shell, still), lid (the top shell, on a pivot at the hinge at the back, coveworksRig('clam').hinge; stored in
// its shut pose, a slight gap at the front as drawn) and pearl (its own piece, glowing a little brighter as the lid opens).
// userData.setOpen(0..1) sets the lid (0 = shut, 1 = open as drawn, rig.open radians up from level); play('open') swings it up over
// 1.4 s with a small settle, play('close') drops it shut over 0.8 s with a little bump; both leave it there.
// Frozen frames: userData.pose = { t, still, act, at, open }. No floor.
const COVEWORKS_CLAM_ACTS = { open: 1.4, close: 0.8 };
function makeGiantClam() {
  coveworksInit();
  const R = coveworksRig('clam'), mat = makeCoveworksMat({ lit: .3 }), pmat = makeCoveworksMat({ lit: .3, glow: .3, tint: [.3, .28, .36] });
  const root = new THREE.Group(), body = coveworksMesh('clam.body', mat), lid = coveworksPivot('clam.lid', mat, R.hinge), pearl = coveworksMesh('clam.pearl', pmat);
  root.add(body, lid, pearl);
  const names = coveworksNames('clam');
  const u = root.userData = {
    parts: { body, lid, pearl }, mat, pmat, tris: coveworksTris(names), pieces: names.length, open: 0, hinge: R.hinge, closedAng: R.closed, openAng: R.open,
    setOpen(v) { u.open = Math.max(0, Math.min(1, v)); u.target = null; u.act = null; coveworksClamApply(root, u.open, 0); },
    anim: coveworksClamAnim,
    play(name) { if (!COVEWORKS_CLAM_ACTS[name]) return; u.from = u.open; u.target = name === 'open' ? 1 : 0; coveworksStart(root, name); }
  };
  coveworksCommon(root, [mat, pmat]);
  coveworksClamAnim(root, 0, false, 0);
  return root;
}
function coveworksClamApply(root, k, tt) {
  const u = root.userData, ang = u.closedAng + (u.openAng - u.closedAng) * k;
  u.parts.lid.rotation.x = -(ang - u.closedAng);                                   // + angle lifts the front about the hinge at the back
  u.pmat.userData.u.uGlow.value = .25 + .35 * Math.max(0, Math.min(1, k)) + .06 * Math.sin(tt * 1.7);   // a faint, slow shimmer
}
function coveworksClamAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, tt = coveworksT(root, t), sw = Q && Q.still ? 0 : 1;
  const A = coveworksAct(root, dt, COVEWORKS_CLAM_ACTS);
  let k = u.open;
  if (A) {
    const L = COVEWORKS_CLAM_ACTS[A.name], x = Math.min(1, A.at / L);
    if (A.name === 'open') {                                // swing up, overshoot a touch, settle
      const from = Q ? (Q.open ?? 0) : (u.from ?? 0), e = 1 - Math.pow(1 - Math.min(1, x / .75), 3);
      const settle = x > .75 ? .04 * Math.sin((x - .75) / .25 * Math.PI) : 0;
      k = from + (1 - from) * e + settle;
    } else {                                                // drop shut (falls faster at the end), then a small bump as the shells meet
      const from = Q ? (Q.open ?? 1) : (u.from ?? 1), e = Math.min(1, x / .7), f = e * e;
      const bump = x > .7 ? .035 * Math.sin((x - .7) / .3 * Math.PI) : 0;
      k = from * (1 - f) + bump;
    }
  } else if (Q && Q.open !== undefined) k = Q.open;
  else if (u.target !== null && u.target !== undefined) { k = u.target; u.target = null; }   // a one-shot just ended: settle on its end
  if (!Q) u.open = Math.max(0, Math.min(1, k));
  coveworksClamApply(root, k, tt * sw);
}
