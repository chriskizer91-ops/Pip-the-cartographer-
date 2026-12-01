// Snapclaw, sandstone hermit crab (foe). makeSnapclaw() -> THREE.Group; base y = 0, faces +z, the crab's own left = +x, 1 unit = 1 m.
// The block is 1.2 m wide and 1.34 m tall standing. Tucked (userData.setTucked(true), the default is out): legs, claws, eyes and the dark
// opening under the lip are pulled inside and the block rests flat on its bottom face on the ground, so only a plain sandstone block shows.
// moving = true: sideways scuttle (the game moves it along x; the legs step in two alternating sets of four).
// One-shots: play('popout') (tucked -> out, 0.9 s), play('pinch') (both claws up, two snaps, 0.75 s), play('hurt') (0.5 s); setFlash(v).
// userData.pose (proof frames): { t, still, moving, act, at, tucked, flash }.
const covefolkSnapclawActs = { popout: .9, pinch: .75, hurt: .5 };
const covefolkSnapclawGaitA = ['l0', 'r1', 'l2', 'r3'];     // legs that step together (the other four step half a cycle later)
function makeSnapclaw() {
  covefolkInit();
  const R = covefolkRig('snapclaw'), P = R.piv, mat = makeCovefolkMat(), root = new THREE.Group();
  const shell = new THREE.Group(); root.add(shell);
  shell.add(covefolkMesh('snapclaw.shell', mat));
  const gap = covefolkMesh('snapclaw.gap', mat); shell.add(gap);
  // the crab: a core group at a point inside the block, so scaling it pulls everything in
  const C = R.core, core = new THREE.Group(); core.position.set(C[0], C[1], C[2]); root.add(core);
  const crab = new THREE.Group(); crab.position.set(-C[0], -C[1], -C[2]); core.add(crab);
  const body = covefolkPivot('snapclaw.body', mat, P.body); crab.add(body);
  const parts = { shell, core, body }, legs = [];
  for (const s of ['l', 'r']) {
    const sx = s === 'l' ? 1 : -1;
    const eye = covefolkPivot('snapclaw.eye' + s, mat, P['eye' + s]); crab.add(eye); parts['eye' + s] = eye;
    const claw = covefolkPivot('snapclaw.claw' + s, mat, P['claw' + s]); crab.add(claw); parts['claw' + s] = claw;
    const pin = covefolkPivot('snapclaw.pinch' + s, mat, P['pinch' + s]); pin.position.sub(claw.position); claw.add(pin); parts['pinch' + s] = pin;
    for (let k = 0; k < 4; k++) {
      const lg = covefolkPivot('snapclaw.leg' + s + k, mat, P['leg' + s + k]); crab.add(lg); parts['leg' + s + k] = lg;
      legs.push({ g: lg, sx, ph: covefolkSnapclawGaitA.includes(s + k) ? 0 : Math.PI, k });
    }
  }
  const names = covefolkNames('snapclaw');
  root.userData = { tris: covefolkTris(names), pieces: names.length, parts, legs, mat, gap, crab, tucked: false, walkT: 0, blend: 0,
    anim: covefolkSnapclawAnim,
    play: name => { if (!covefolkSnapclawActs[name]) return; if (name === 'popout') root.userData.tucked = false; covefolkStart(root, name); },
    setTucked: v => { const u = root.userData; u.tucked = !!v; u.act = null; u.actT = 0; covefolkSnapclawAnim(root, 0, false, 0); } };
  covefolkCommon(root, [mat]);
  covefolkSnapclawAnim(root, 0, false, 0);
  return root;
}
function covefolkSnapclawAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, tt = covefolkT(root, t), still = !!(Q && Q.still), p = u.parts, R = covefolkRig('snapclaw');
  const a = covefolkAct(root, dt, covefolkSnapclawActs), at = a ? a.at : 0;
  const tucked = Q && Q.tucked !== undefined ? Q.tucked : u.tucked;
  const sm = x => { x = Math.min(1, Math.max(0, x)); return x * x * (3 - 2 * x); };
  // walk: gait phase only runs while walking
  const SPEED = Math.PI * 2 * 2.6;
  if (Q) { u.blend = Q.moving ? 1 : 0; u.walkT = (Q.walk ?? tt) * SPEED; }
  else { u.blend += ((moving ? 1 : 0) - u.blend) * Math.min(1, (dt || 0) * 8); u.walkT += (dt || 0) * SPEED * u.blend; }
  const k = tucked ? 0 : u.blend, w = u.walkT, idle = still ? 0 : 1 - k;
  if (Q && Q.flash !== undefined) u.mat.userData.u.uFlash.value = Q.flash;      // proof frames only: the hit flash
  // out: 0 = tucked in .. 1 = standing; during popout the block lifts first, then the legs and claws unfold, the eyes pop last
  let oS = 1, oC = 1, oE = 1, hop = 0;
  if (tucked) oS = oC = oE = 0;
  else if (a && a.name === 'popout') {
    const s = at / covefolkSnapclawActs.popout;
    oS = sm(s / .45); oC = sm((s - .15) / .55); oE = Math.min(1.15, sm((s - .55) / .3) * (1 + .15 * Math.sin(Math.PI * Math.min(1, Math.max(0, (s - .7) / .3)))));
    hop = Math.sin(Math.PI * Math.min(1, s / .5)) * .07;
  }
  const T = R.tuck;
  // one-shot channels
  let raise = 0, snap = 0, hk = 0;
  if (a && a.name === 'pinch') { const s = at / covefolkSnapclawActs.pinch; raise = Math.sin(Math.PI * Math.min(1, s)); snap = raise * Math.max(0, Math.sin(s * Math.PI * 2 * 2.5)) * 1.4; }
  if (a && a.name === 'hurt') { const s = at / covefolkSnapclawActs.hurt; hk = Math.sin(Math.PI * Math.min(1, s)) * (1 - .5 * s); }
  // block
  p.shell.rotation.set(T.rx * (1 - oS) - .14 * hk, 0, Math.sin(w) * .035 * k);
  p.shell.position.set(0, T.dy * (1 - oS) + hop + Math.abs(Math.sin(w)) * .025 * k + .07 * hk, 0);
  // crab inside it
  const show = oC > .001 || oE > .001;
  u.crab.visible = show; u.gap.visible = oS > .9 && oC > .35;
  const cs = .35 + .65 * oC;
  p.core.scale.set(cs, cs * (1 - .08 * hk), cs);
  p.core.position.set(R.core[0] + Math.sin(w * 2) * .02 * k, R.core[1] + T.dy * (1 - oS) + hop * .6 + Math.abs(Math.sin(w + .6)) * .02 * k, R.core[2]);
  p.body.scale.set(1, 1 + Math.sin(tt * 2.1) * .02 * idle, 1);
  for (const L of u.legs) {
    const ph = w + L.ph, lift = Math.max(0, Math.sin(ph)) * .38 * k, reach = Math.cos(ph) * .13 * k;
    const fold = (1 - oC) * 1.1;                       // folded up against the body when pulled in
    const tw = Math.sin(tt * 1.7 + L.k * 1.3 + (L.sx > 0 ? 0 : 2)) * .02 * idle;
    L.g.rotation.set(0, Math.sin(ph) * .08 * k * L.sx, L.sx * (lift + fold + .22 * hk + tw) + reach);
  }
  for (const s of ['l', 'r']) {
    const sx = s === 'l' ? 1 : -1, claw = p['claw' + s], pin = p['pinch' + s], eye = p['eye' + s];
    claw.rotation.set(-.7 * raise + .22 * hk + Math.sin(tt * 1.6 + (sx > 0 ? 0 : 1.1)) * .04 * idle + Math.sin(w * 2) * .05 * k + (1 - oC) * .5, -sx * .18 * raise, sx * .1 * hk);
    pin.rotation.set(-.55 * snap - .12 * hk, 0, 0);
    const es = Math.max(.001, oE * (1 - .45 * hk));
    eye.scale.set(es, es, es);
    eye.rotation.set(Math.sin(tt * 1.3 + sx) * .06 * idle + Math.sin(w * 2) * .06 * k, Math.sin(tt * .8 + (sx > 0 ? 0 : 2.4)) * .18 * idle, sx * .05 * Math.sin(tt * 1.1) * idle);
  }
}
