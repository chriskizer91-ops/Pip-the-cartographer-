// Odo the otter miller (NPC). Pieces: body (shirt, vest, apron, bow, button), head (ears), hat (straw hat + band), arml (holds the
// sack's rope at his shoulder), armr (free arm), legl / legr, tail, sack (flour sack + rope), flag (stick + red pennant, from the survey
// pin in the K0 kit sheet; hidden except during the 'flag' one-shot). Pivots come from covefolkRig('odo').pivots.
// Moves: idle (breathing, a slow sway, tail and hat drift), walk (moving = true: an otter waddle, the sack and hat bounce, the tail
// swishes), one-shots play('wave' | 'talk' | 'nod' | 'flag'). Frozen frames: userData.pose = { t, still, act, at, moving }.
const COVEFOLK_ODO_ACTS = { wave: 2.2, talk: 2.6, nod: 1.0, flag: 3.0 };
const covefolkOdoQ = new THREE.Quaternion(), covefolkOdoZ = new THREE.Vector3(0, 0, 1);
const covefolkOdoE = s => { s = Math.min(1, Math.max(0, s)); return s * s * (3 - 2 * s); };
// envelope: 0 -> 1 over `a` seconds, holds, 1 -> 0 over the last `b` seconds of `len`
const covefolkOdoEnv = (at, len, a, b) => covefolkOdoE(at / a) * covefolkOdoE((len - at) / b);
function makeOdo() {
  covefolkInit();
  const R = covefolkRig('odo'), PV = R.pivots, mat = makeCovefolkMat({ lit: .3 }), cloth = makeCovefolkMat({ lit: .3, side: THREE.DoubleSide });
  const root = new THREE.Group(), rig = new THREE.Group(); root.add(rig);
  const piv = (piece, key, parent, m = mat) => {
    const g = covefolkPivot('odo.' + piece, m, PV[key]);
    if (parent) { const p = PV[parent.userData.key]; g.position.set(PV[key][0] - p[0], PV[key][1] - p[1], PV[key][2] - p[2]); }
    g.userData.key = key; g.userData.rest = g.position.clone(); (parent || rig).add(g); return g;
  };
  const body = piv('body', 'body'), legL = piv('legl', 'legL'), legR = piv('legr', 'legR');
  const head = piv('head', 'head', body), hat = piv('hat', 'hat', head), armL = piv('arml', 'armL', body), armR = piv('armr', 'armR', body);
  const sack = piv('sack', 'sack', body), tail = piv('tail', 'tail', body);
  // the flag rides in the right fist: its pivot is a child of the arm, so it turns with it (anim keeps the stick upright)
  const flagAt = PV.flag, ar = PV.armR, flag = covefolkPivot('odo.flag', cloth, flagAt);
  flag.position.set(flagAt[0] - ar[0], flagAt[1] - ar[1], flagAt[2] - ar[2]); flag.userData.rest = flag.position.clone(); armR.add(flag); flag.visible = false;
  const parts = { body, head, hat, armL, armR, legL, legR, sack, tail, flag };
  const names = covefolkNames('odo');
  root.userData = {
    parts, rig, mat, tris: covefolkTris(names), trisFlag: covefolkTris(['odo.flag']), pieces: names.length,
    blend: 0, walkT: 0, swing: 0, swingV: 0, hatY: 0, hatV: 0,
    anim: covefolkOdoAnim, play(name) { if (COVEFOLK_ODO_ACTS[name]) covefolkStart(root, name); }
  };
  covefolkCommon(root, [mat, cloth]);
  covefolkOdoAnim(root, 0, false, 0);
  return root;
}
function covefolkOdoAnim(root, t, moving, dt) {
  const u = root.userData, P = u.parts, Q = u.pose, still = !!(Q && Q.still), tt = covefolkT(root, t);
  if (Q) moving = !!Q.moving;
  const k = Q ? (moving ? 1 : 0) : (u.blend = THREE.MathUtils.lerp(u.blend, moving ? 1 : 0, Math.min(1, (dt || 0) * 6))), id = 1 - k;
  if (Q) u.walkT = tt * 6.6; else u.walkT += (dt || 0) * 6.6 * k;          // about one step every 0.48 s
  const w = u.walkT, s = Math.sin(w), c = Math.cos(w), br = still ? 0 : Math.sin(tt * 1.8), sw = still ? 0 : 1;
  const A = covefolkAct(root, dt, COVEFOLK_ODO_ACTS), act = A ? A.name : null, at = A ? A.at : 0;
  // ---- channels (all 0 = the pose as sculpted)
  let bodyY = (Math.abs(c) * .05 * k + br * .006 * id) * sw, bodyRz = (s * .07 * k + Math.sin(tt * 1.1) * .015 * id) * sw, bodyRx = .04 * k * sw, bodyRy = 0;
  let hx = .025 * br * id, hy = Math.sin(tt * .6) * .08 * id * sw, hz = (-s * .05 * k + Math.sin(tt * .9) * .02 * id) * sw;
  let rR = [s * .38 * k * sw, 0, (-.05 * k + .02 * br) * sw], rL = [(-s * .1 * k + br * .02) * sw, 0, 0];
  let tailRy = (Math.sin(tt * 1.3) * .12 * id + Math.sin(w) * .28 * k) * sw, tailRx = (Math.sin(tt * 1.7) * .03 + c * .06 * k) * sw;
  let flagShow = 0, flagWag = 0, hatX = 0;
  if (act === 'wave') {
    const e = covefolkOdoEnv(at, COVEFOLK_ODO_ACTS.wave, .35, .4), wv = Math.sin((at - .35) * 9);
    rR = [rR[0] * (1 - e) - .35 * e, 0, rR[2] * (1 - e) + (-1.9 + .28 * wv) * e]; hz += .08 * e; bodyRz += .03 * e;
  } else if (act === 'talk') {
    const e = covefolkOdoEnv(at, COVEFOLK_ODO_ACTS.talk, .25, .35), tn = Math.sin(at * 7.3) * .5 + Math.sin(at * 4.1 + 1) * .5;
    hx += e * (.07 * tn + .04); hy += e * .1 * Math.sin(at * 1.7); hz += e * .04 * Math.sin(at * 2.9);
    rR = [rR[0] - e * (.9 + .15 * Math.sin(at * 5.1)), 0, rR[2] - e * (.25 + .08 * Math.sin(at * 3.3))]; bodyRy = e * .06 * Math.sin(at * 1.3);
  } else if (act === 'nod') {
    const e = covefolkOdoEnv(at, COVEFOLK_ODO_ACTS.nod, .1, .15); hx += e * .3 * Math.max(0, Math.sin(at * 2 * Math.PI * 2 - .4)); hatX = -e * .06 * Math.sin(at * 12.6 - 1.2);
  } else if (act === 'flag') {
    // the flag pops into his right fist, he lifts it high and waves it side to side (Pip has blown the first conch)
    const L = COVEFOLK_ODO_ACTS.flag, e = covefolkOdoEnv(at, L, .45, .5), wv = Math.sin((at - .4) * 8.5);
    flagShow = covefolkOdoEnv(at, L, .2, .25); flagWag = (wv * .3 + .35) * e;    // leans out past the hat brim
    rR = [rR[0] * (1 - e) - .35 * e, 0, rR[2] * (1 - e) + (-1.75 + .16 * wv) * e]; hz += .07 * e; hx -= .1 * e; bodyRz += .03 * e; bodyY += Math.abs(wv) * .02 * e;
    tailRy += wv * .2 * e;
  }
  // ---- the sack and hat ride along with a little lag (a damped spring driven by the body's bob and sway); frozen frames use the drive
  const drive = -bodyRz * 2 + Math.sin(tt * 1.5) * .01 * sw, hdrive = -Math.abs(c) * .05 * k;
  if (Q) { u.swing = drive * .6; u.hatY = hdrive * .5; }
  else { const d = Math.min(dt || 0, .05);
    u.swingV += ((drive - u.swing) * 30 - u.swingV * 3.5) * d; u.swing += u.swingV * d;
    u.hatV += ((hdrive - u.hatY) * 60 - u.hatV * 6) * d; u.hatY += u.hatV * d; }
  // ---- apply
  u.rig.position.y = bodyY; P.body.rotation.set(bodyRx, bodyRy, bodyRz);
  const bs = 1 + br * .01 * id; P.body.scale.set(1 + (bs - 1) * .5, bs, 1 + (bs - 1) * .5);
  P.head.rotation.set(hx, hy, hz);
  P.hat.position.y = P.hat.userData.rest.y + u.hatY * .6; P.hat.rotation.set(hatX + u.hatY * .8 + (still ? 0 : Math.sin(tt * 1.2) * .01), 0, -hz * .3 + u.swing * .15);
  P.armR.rotation.set(rR[0], rR[1], rR[2]); P.armL.rotation.set(rL[0], rL[1], rL[2]);
  P.legL.rotation.set(s * .45 * k * sw, 0, 0); P.legR.rotation.set(-s * .45 * k * sw, 0, 0);
  P.legL.position.y = P.legL.userData.rest.y + Math.max(0, s) * .05 * k * sw - bodyY; P.legR.position.y = P.legR.userData.rest.y + Math.max(0, -s) * .05 * k * sw - bodyY;
  const sr = P.sack.userData.rest; P.sack.position.set(sr.x, sr.y - Math.abs(Math.sin(w - .5)) * .04 * k * sw, sr.z);
  P.sack.rotation.set(Math.cos(2 * w - .6) * .06 * k * sw, 0, u.swing * .5);
  P.tail.rotation.set(tailRx, tailRy, 0);
  // the flag: hidden unless its one-shot runs; while shown the stick stays upright in the raised fist and wags
  P.flag.visible = flagShow > .01; P.flag.scale.setScalar(Math.max(.001, flagShow));
  P.flag.quaternion.copy(P.armR.quaternion).invert().multiply(covefolkOdoQ.setFromAxisAngle(covefolkOdoZ, flagWag));
}
