// Fennimore, the frog fisherman (NPC). Pieces: body (torso + patched vest, cross-body strap, brass buckle and buttons), head, hat (yellow
// rain hat + band), arml / armr, legl / legr (three-toed feet), bag (woven creel basket + brass stud), rod (fishing rod with cord wraps and
// a brass butt cap: on his back at rest, in his right hand for cast and reel), line (one thin strand) and bob (red-and-white bobber + hook)
// hanging from the rod's top wrap. Pivots come from mereRig('fennimore').pivots.
// Moves: idle (breathing, slow head turn, the bobber swings a little), walk (moving = true: a frog waddle, the hat, basket and bobber
// bounce), one-shots play('cast' | 'reel' | 'talk'). Frozen frames: userData.pose = { t, still, act, at, moving }.
const MERE_FENNIMORE_ACTS = { cast: 3.6, reel: 3.4, talk: 2.6 };
const mereFennimoreE = s => { s = Math.min(1, Math.max(0, s)); return s * s * (3 - 2 * s); };
// envelope: 0 -> 1 over `a` seconds, holds, 1 -> 0 over the last `b` seconds of `len`
const mereFennimoreEnv = (at, len, a, b) => mereFennimoreE(at / a) * mereFennimoreE((len - at) / b);
const mereFennimoreLerp = (k, pts) => {      // piecewise-smooth keyframes [[time, value], ...]
  if (k <= pts[0][0]) return pts[0][1];
  for (let i = 1; i < pts.length; i++) if (k <= pts[i][0]) { const [t0, a] = pts[i - 1], [t1, b] = pts[i]; return a + (b - a) * mereFennimoreE((k - t0) / (t1 - t0)); }
  return pts[pts.length - 1][1];
};
const mereFennimoreTmp = { a: new THREE.Vector3(), b: new THREE.Vector3(), d: new THREE.Vector3(), h: new THREE.Vector3(), g: new THREE.Vector3(), q: new THREE.Quaternion(),
  dn: new THREE.Vector3(0, -1, 0), id: new THREE.Quaternion() };
function makeFennimore() {
  mereInit();
  const R = mereRig('fennimore'), PV = R.pivots, mat = makeMereMat({ lit: .3 });
  const root = new THREE.Group(), rig = new THREE.Group(); root.add(rig);
  const piv = (piece, key, parent) => {
    const g = merePivot('fennimore.' + piece, mat, PV[key]);
    if (parent) { const p = PV[parent.userData.key]; g.position.set(PV[key][0] - p[0], PV[key][1] - p[1], PV[key][2] - p[2]); }
    g.userData.key = key; g.userData.rest = g.position.clone(); (parent || rig).add(g); return g;
  };
  const body = piv('body', 'body'), legL = piv('legl', 'legL'), legR = piv('legr', 'legR');
  const head = piv('head', 'head', body), hat = piv('hat', 'hat', head), armL = piv('arml', 'armL', body), armR = piv('armr', 'armR', body);
  const bag = piv('bag', 'bag', body), rod = piv('rod', 'rod', body), line = piv('line', 'line', body), bob = piv('bob', 'bob', body);
  const V3 = (a, b) => new THREE.Vector3(a[0] - b[0], a[1] - b[1], a[2] - b[2]), dir = (x, y, z) => new THREE.Vector3(x, y, z).normalize();
  const rodDir = V3(R.rodT, R.rodB).normalize(), held = d => new THREE.Quaternion().setFromUnitVectors(rodDir, d);
  const geo = {
    tip: V3(R.lineAt, PV.rod),                // where the line leaves the rod, in the rod's own frame
    lineLen: R.lineAt[1] - R.bobTop[1],       // the line's length as sculpted (rest)
    hand: V3(R.handR, PV.armR),               // right palm, in the right arm's frame (the rod's grip goes here)
    qUp: held(dir(-.15, .8, -.58)), qFwd: held(dir(-.05, .42, .9)), qReel: held(dir(-.05, .55, .83)),
    land: new THREE.Vector3(-.3, -.5, 3.4)    // where the cast bobber lands (body frame: about 5 cm above the ground, 3.4 m ahead)
  };
  const parts = { body, head, hat, armL, armR, legL, legR, bag, rod, line, bob };
  const names = mereNames('fennimore');
  root.userData = {
    parts, rig, mat, geo, tris: mereTris(names), pieces: names.length,
    blend: 0, walkT: 0, swing: 0, swingV: 0, hatY: 0, hatV: 0,
    anim: mereFennimoreAnim, play(name) { if (MERE_FENNIMORE_ACTS[name]) mereStart(root, name); }
  };
  mereCommon(root, [mat]);
  mereFennimoreAnim(root, 0, false, 0);
  return root;
}
function mereFennimoreAnim(root, t, moving, dt) {
  const u = root.userData, P = u.parts, G = u.geo, Q = u.pose, still = !!(Q && Q.still), tt = mereT(root, t), T = mereFennimoreTmp;
  if (Q) moving = !!Q.moving;
  const k = Q ? (moving ? 1 : 0) : (u.blend = THREE.MathUtils.lerp(u.blend, moving ? 1 : 0, Math.min(1, (dt || 0) * 6))), id = 1 - k;
  if (Q) u.walkT = tt * 6.4; else u.walkT += (dt || 0) * 6.4 * k;          // about one step every 0.49 s
  const w = u.walkT, s = Math.sin(w), c = Math.cos(w), br = still ? 0 : Math.sin(tt * 1.7), sw = still ? 0 : 1;
  const A = mereAct(root, dt, MERE_FENNIMORE_ACTS), act = A ? A.name : null, at = A ? A.at : 0;
  // ---- channels (all 0 = the pose as sculpted). The waddle: he rocks onto each wide foot in turn, with a small bob
  let bodyY = (Math.abs(c) * .045 * k + br * .006 * id) * sw, bodyRz = (s * .09 * k + Math.sin(tt * .9) * .012 * id) * sw, bodyRx = .03 * k * sw, bodyRy = s * .04 * k * sw;
  let hx = .02 * br * id, hy = Math.sin(tt * .5) * .1 * id * sw, hz = (-s * .06 * k + Math.sin(tt * .8) * .02 * id) * sw;
  let rR = [s * .3 * k * sw, 0, (-.04 * k + .015 * br) * sw], rL = [-s * .3 * k * sw, 0, (.04 * k - .015 * br) * sw];
  let grab = 0, qHeld = G.qFwd, bobMode = 'hang', pay = 0, land = null, flyS = 0;
  if (act === 'cast') {
    // he reaches back, swings the rod off his back into his right hand, winds up overhead, casts forward; the bobber flies out and
    // lands ahead, sits a moment, then he flicks it back and stows the rod again
    const L = MERE_FENNIMORE_ACTS.cast;
    grab = mereFennimoreEnv(at, L, .5, .45);
    rR = [mereFennimoreLerp(at, [[0, 0], [.5, -2.3], [.95, -2.55], [1.22, -1.0], [2.8, -1.05], [3.05, -2.0], [3.6, 0]]), 0,
          mereFennimoreLerp(at, [[0, 0], [.5, .35], [1.22, .15], [3.0, .2], [3.6, 0]])];
    const sUp = mereFennimoreLerp(at, [[0, 0], [.95, 0], [1.22, 1], [2.8, 1], [3.05, 0]]);
    qHeld = T.q.copy(G.qUp).slerp(G.qFwd, sUp);
    bodyRx += mereFennimoreLerp(at, [[0, 0], [.9, -.08], [1.25, .12], [2.6, .05], [3.6, 0]]); bodyRy += mereFennimoreLerp(at, [[0, 0], [.9, -.15], [1.3, .1], [3.6, 0]]);
    hx += mereFennimoreLerp(at, [[0, 0], [.9, -.1], [1.3, .12], [2.6, .1], [3.6, 0]]);
    if (at > 1.15 && at < 1.9) { bobMode = 'fly'; flyS = (at - 1.15) / .75; }
    else if (at >= 1.9 && at < 2.85) bobMode = 'land';
    else if (at >= 2.85 && at < 3.25) { bobMode = 'back'; flyS = (at - 2.85) / .4; }
  } else if (act === 'reel') {
    // the rod comes forward in his right hand, the line pays out down to the water, then his left hand cranks it back in
    const L = MERE_FENNIMORE_ACTS.reel;
    grab = mereFennimoreEnv(at, L, .5, .5); qHeld = G.qReel;
    rR = [-1.0 * grab, 0, .25 * grab];
    const crank = mereFennimoreEnv(at - .8, 2.0, .25, .25) * (at > .8 && at < 2.8 ? 1 : 0);
    rL = [rL[0] * (1 - crank) + (-1.05 + .28 * Math.sin(at * 10)) * crank, 0, rL[2] * (1 - crank) + (-.45 + .12 * Math.cos(at * 10)) * crank];
    pay = mereFennimoreLerp(at, [[0, 0], [.55, 0], [.95, 1], [1.05, 1], [2.7, 0]]);
    bodyRx += .06 * grab; hx += .12 * grab;
  } else if (act === 'talk') {
    const e = mereFennimoreEnv(at, MERE_FENNIMORE_ACTS.talk, .25, .35), tn = Math.sin(at * 7.3) * .5 + Math.sin(at * 4.1 + 1) * .5;
    hx += e * (.06 * tn + .03); hy += e * .12 * Math.sin(at * 1.7); hz += e * .05 * Math.sin(at * 2.9);
    rR = [rR[0] - e * (.85 + .15 * Math.sin(at * 5.1)), 0, rR[2] + e * (.3 + .1 * Math.sin(at * 3.3))]; bodyRy += e * .06 * Math.sin(at * 1.3);
  }
  // ---- the hat and basket ride along with a little lag (damped springs driven by the waddle); frozen frames use the drive
  const drive = -bodyRz * 2 + Math.sin(tt * 1.4) * .01 * sw, hdrive = -Math.abs(c) * .05 * k;
  if (Q) { u.swing = drive * .6; u.hatY = hdrive * .5; }
  else { const d = Math.min(dt || 0, .05);
    u.swingV += ((drive - u.swing) * 30 - u.swingV * 3.5) * d; u.swing += u.swingV * d;
    u.hatV += ((hdrive - u.hatY) * 60 - u.hatV * 6) * d; u.hatY += u.hatV * d; }
  // ---- apply
  u.rig.position.y = bodyY; P.body.rotation.set(bodyRx, bodyRy, bodyRz);
  const bs = 1 + br * .012 * id; P.body.scale.set(1 + (bs - 1) * .6, bs, 1 + (bs - 1) * .6);
  P.head.rotation.set(hx, hy, hz);
  P.hat.position.y = P.hat.userData.rest.y + u.hatY * .6; P.hat.rotation.set(u.hatY * .8 + (still ? 0 : Math.sin(tt * 1.2) * .01), 0, -hz * .3 + u.swing * .12);
  P.armR.rotation.set(rR[0], rR[1], rR[2]); P.armL.rotation.set(rL[0], rL[1], rL[2]);
  P.legL.rotation.set(s * .4 * k * sw, 0, 0); P.legR.rotation.set(-s * .4 * k * sw, 0, 0);
  P.legL.position.y = P.legL.userData.rest.y + Math.max(0, s) * .06 * k * sw - bodyY; P.legR.position.y = P.legR.userData.rest.y + Math.max(0, -s) * .06 * k * sw - bodyY;
  P.bag.rotation.set(Math.cos(2 * w - .6) * .06 * k * sw, 0, u.swing * .25);
  // the rod: from its place on his back (grab 0) into the right palm (grab 1), turned to the held direction
  P.armR.updateMatrix(); T.h.copy(G.hand).applyMatrix4(P.armR.matrix);
  P.rod.position.copy(P.rod.userData.rest).lerp(T.h, grab);
  P.rod.position.y += Math.sin(Math.PI * grab) * .55; P.rod.position.z -= Math.sin(Math.PI * grab) * .2;     // lifted up over the shoulder, not through him
  P.rod.quaternion.copy(T.id).slerp(qHeld, grab);
  if (grab < .001) P.rod.rotation.set(u.swing * .03, 0, Math.cos(2 * w) * .015 * k * sw);
  // the line leaves the rod's top wrap and runs straight to the bobber; the bobber hangs below it (or flies out and back during the cast)
  P.rod.updateMatrix(); T.a.copy(G.tip).applyMatrix4(P.rod.matrix);
  const sway = still ? 0 : 1, len = G.lineLen + pay * Math.max(0, T.a.y + .48 - G.lineLen);
  const hang = T.g.set(Math.sin(tt * 1.3 + 1) * .03 * sway + u.swing * .15, -len, Math.sin(tt * .9) * .02 * sway - bodyRx * .5).add(T.a);
  if (bobMode === 'fly') {
    const e = mereFennimoreE(flyS); T.b.copy(hang).lerp(G.land, e); T.b.y += Math.sin(Math.PI * Math.min(1, flyS)) * 1.3;
  } else if (bobMode === 'land') { T.b.copy(G.land); T.b.y += Math.sin(at * 7) * .025; }
  else if (bobMode === 'back') { const e = mereFennimoreE(flyS); T.b.copy(G.land).lerp(hang, e); T.b.y += Math.sin(Math.PI * flyS) * .6; }
  else T.b.copy(hang);
  P.line.position.copy(T.a); T.d.subVectors(T.b, T.a); const L = Math.max(T.d.length(), 1e-4);
  P.line.quaternion.setFromUnitVectors(T.dn, T.d.divideScalar(L)); P.line.scale.set(1, L / G.lineLen, 1);
  P.bob.position.copy(T.b); P.bob.rotation.set(0, 0, 0);
}
