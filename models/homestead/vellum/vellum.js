// Aunt Vellum, the barn owl mapmaker (NPC). Pieces: body (round owl body, tail feathers, satchel strap), head (beak, gold glasses),
// shawl (teal cape + fringe + gold brooch; double-sided cloth), wingl (her left wing: the scroll is tucked under it), wingr, legl / legr
// (feathered legs + boots + gold studs), bag (satchel + stud), scroll (rolled sheet + red cord: the 'give' one-shot lifts it out and holds
// it out). Pivots come from homesteadRig('vellum').pivots.
// Moves: idle (breathing, slow head turn, the shawl and bag drift), walk (moving = true: a side-to-side owl waddle, wings flare a little,
// the shawl and bag swing), one-shots play('talk' | 'nod' | 'give'). Frozen frames: userData.pose = { t, still, act, at, moving }.
const HOMESTEAD_VELLUM_ACTS = { talk: 2.6, nod: 1.0, give: 3.2 };
const homesteadVellumE = s => { s = Math.min(1, Math.max(0, s)); return s * s * (3 - 2 * s); };
// envelope: 0 -> 1 over `a` seconds, holds, 1 -> 0 over the last `b` seconds of `len`
const homesteadVellumEnv = (at, len, a, b) => homesteadVellumE(at / a) * homesteadVellumE((len - at) / b);
function makeAuntVellum() {
  homesteadInit();
  const R = homesteadRig('vellum'), PV = R.pivots, mat = makeHomesteadMat({ lit: .3 }), cloth = makeHomesteadMat({ lit: .3, side: THREE.DoubleSide });
  const root = new THREE.Group(), rig = new THREE.Group(); root.add(rig);
  const piv = (piece, key, parent, m = mat) => {
    const g = homesteadPivot('vellum.' + piece, m, PV[key]);
    if (parent) { const p = PV[parent.userData.key]; g.position.set(PV[key][0] - p[0], PV[key][1] - p[1], PV[key][2] - p[2]); }
    g.userData.key = key; g.userData.rest = g.position.clone(); (parent || rig).add(g); return g;
  };
  const body = piv('body', 'body'), legL = piv('legl', 'legL'), legR = piv('legr', 'legR');
  const head = piv('head', 'head', body), shawl = piv('shawl', 'shawl', body, cloth);
  const wingL = piv('wingl', 'wingL', body), wingR = piv('wingr', 'wingR', body);
  const bag = piv('bag', 'bag', body), scroll = piv('scroll', 'scroll', body);
  const parts = { body, head, shawl, wingL, wingR, legL, legR, bag, scroll };
  const names = homesteadNames('vellum');
  root.userData = {
    parts, rig, mat, tris: homesteadTris(names), pieces: names.length,
    blend: 0, walkT: 0, swing: 0, swingV: 0,
    anim: homesteadVellumAnim, play(name) { if (HOMESTEAD_VELLUM_ACTS[name]) homesteadStart(root, name); }
  };
  homesteadCommon(root, [mat, cloth]);
  homesteadVellumAnim(root, 0, false, 0);
  return root;
}
function homesteadVellumAnim(root, t, moving, dt) {
  const u = root.userData, P = u.parts, Q = u.pose, still = !!(Q && Q.still), tt = homesteadT(root, t);
  if (Q) moving = !!Q.moving;
  const k = Q ? (moving ? 1 : 0) : (u.blend = THREE.MathUtils.lerp(u.blend, moving ? 1 : 0, Math.min(1, (dt || 0) * 6))), id = 1 - k;
  if (Q) u.walkT = tt * 6.0; else u.walkT += (dt || 0) * 6.0 * k;          // about one short step every 0.52 s
  const w = u.walkT, s = Math.sin(w), c = Math.cos(w), br = still ? 0 : Math.sin(tt * 1.6), sw = still ? 0 : 1;
  const A = homesteadAct(root, dt, HOMESTEAD_VELLUM_ACTS), act = A ? A.name : null, at = A ? A.at : 0;
  // ---- channels (all 0 = the pose as sculpted). The waddle: she rocks onto each foot in turn (body roll), with a small bob
  let bodyY = (Math.abs(c) * .04 * k + br * .005 * id) * sw, bodyRz = (s * .11 * k + Math.sin(tt * .9) * .012 * id) * sw, bodyRx = .03 * k * sw, bodyRy = s * .05 * k * sw;
  let hx = .02 * br * id, hy = Math.sin(tt * .5) * .12 * id * sw, hz = (-s * .08 * k + Math.sin(tt * .8) * .02 * id) * sw;
  let wL = [(-s * .05 * k + br * .01) * sw, 0, (Math.abs(s) * .08 * k + br * .01) * sw], wR = [(s * .05 * k + br * .01) * sw, 0, (-Math.abs(s) * .08 * k - br * .01) * sw];
  let scP = [0, 0, 0], scR = [0, 0, 0];
  if (act === 'talk') {
    const e = homesteadVellumEnv(at, HOMESTEAD_VELLUM_ACTS.talk, .25, .35), tn = Math.sin(at * 7.3) * .5 + Math.sin(at * 4.1 + 1) * .5;
    hx += e * (.06 * tn + .03); hy += e * .12 * Math.sin(at * 1.7); hz += e * .05 * Math.sin(at * 2.9);
    wR = [wR[0] - e * (.35 + .12 * Math.sin(at * 5.1)), 0, wR[2] - e * (.35 + .1 * Math.sin(at * 3.3))]; bodyRy += e * .06 * Math.sin(at * 1.3);
  } else if (act === 'nod') {
    const e = homesteadVellumEnv(at, HOMESTEAD_VELLUM_ACTS.nod, .1, .15); hx += e * .26 * Math.max(0, Math.sin(at * 2 * Math.PI * 2 - .4));
  } else if (act === 'give') {
    // her left wing swings forward and lifts the scroll out of the satchel, holds it out (to Pip), then tucks it back
    const L = HOMESTEAD_VELLUM_ACTS.give, e = homesteadVellumEnv(at, L, .7, .8), lift = homesteadVellumE((at - .1) / .5) * homesteadVellumE((L - at - .1) / .6);
    wL = [wL[0] * (1 - e) - .95 * e, 0, wL[2] * (1 - e) + .18 * e];
    scP = [.04 * e, .34 * lift + .04 * e, .36 * e]; scR = [.32 * e, 0, -.1 * e];
    hx += .12 * e; hy -= .1 * e; bodyRx += .05 * e;
  }
  // ---- the shawl and satchel ride along with a little lag (a damped spring driven by the body's roll); frozen frames use the drive
  const drive = -bodyRz * 2 + Math.sin(tt * 1.4) * .01 * sw;
  if (Q) u.swing = drive * .6;
  else { const d = Math.min(dt || 0, .05); u.swingV += ((drive - u.swing) * 30 - u.swingV * 3.5) * d; u.swing += u.swingV * d; }
  // ---- apply
  u.rig.position.y = bodyY; P.body.rotation.set(bodyRx, bodyRy, bodyRz);
  const bs = 1 + br * .01 * id; P.body.scale.set(1 + (bs - 1) * .5, bs, 1 + (bs - 1) * .5);
  P.head.rotation.set(hx, hy, hz);
  P.shawl.rotation.set(-Math.abs(c) * .03 * k * sw, 0, u.swing * .06);
  P.wingL.rotation.set(wL[0], wL[1], wL[2]); P.wingR.rotation.set(wR[0], wR[1], wR[2]);
  P.legL.rotation.set(s * .3 * k * sw, 0, 0); P.legR.rotation.set(-s * .3 * k * sw, 0, 0);
  P.legL.position.y = P.legL.userData.rest.y + Math.max(0, s) * .05 * k * sw - bodyY; P.legR.position.y = P.legR.userData.rest.y + Math.max(0, -s) * .05 * k * sw - bodyY;
  P.bag.rotation.set(Math.cos(2 * w - .6) * .05 * k * sw, 0, u.swing * .2);
  const sr = P.scroll.userData.rest; P.scroll.position.set(sr.x + scP[0], sr.y + scP[1], sr.z + scP[2]);
  P.scroll.rotation.set(scR[0] + wL[0] * .15 * (1 - (act === 'give' ? 1 : 0)), scR[1], scR[2] + u.swing * .1);
}
