// Conch post (K2 cove structures kit, top-left): a bent timber post on a footing of five stones with two grass tufts, three rope turns
// round its foot and two round the arm, and a pink spiny conch hanging from the arm on three chain links.
// Pieces: post (still; the grass tips sway in the wind), conch (the chain + shell, on a pivot at the chain's top under the arm rope,
// coveworksRig('conchpost').pivot). Moves: the conch swings gently on its chain (a slow pendulum, mostly front-to-back, a little
// along the arm, a slight turn); play('blow') kicks it away (as if Pip just blew it) and lets the swing die away.
// Frozen frames: userData.pose = { t, still, act, at }. No floor.
const COVEWORKS_CONCHPOST_ACTS = { blow: 3.6 };
function makeConchPost() {
  coveworksInit();
  const R = coveworksRig('conchpost'), mat = makeCoveworksMat({ lit: .3, sway: .03, swayFreq: 1.3 }), cmat = makeCoveworksMat({ lit: .3 });
  const root = new THREE.Group(), post = coveworksMesh('conchpost.post', mat), conch = coveworksPivot('conchpost.conch', cmat, R.pivot);
  root.add(post, conch);
  const names = coveworksNames('conchpost');
  root.userData = {
    parts: { post, conch }, mat, cmat, tris: coveworksTris(names), pieces: names.length, hang: R.pivot,
    anim: coveworksConchPostAnim, play(name) { if (COVEWORKS_CONCHPOST_ACTS[name]) coveworksStart(root, name); }
  };
  coveworksCommon(root, [mat, cmat]);
  coveworksConchPostAnim(root, 0, false, 0);
  return root;
}
function coveworksConchPostAnim(root, t, moving, dt) {
  const u = root.userData, Q = u.pose, still = !!(Q && Q.still), tt = coveworksT(root, t), sw = still ? 0 : 1;
  const A = coveworksAct(root, dt, COVEWORKS_CONCHPOST_ACTS), W = 3.0;            // pendulum about 1 m long: one swing every ~2 s
  // idle: a gentle swing, its size drifting slowly like a breeze
  const gust = .75 + .25 * Math.sin(tt * .37);
  let rx = Math.sin(tt * W) * .05 * gust * sw, rz = Math.sin(tt * W * .93 + 1.3) * .02 * sw, ry = Math.sin(tt * .8) * .06 * sw;
  if (A && A.name === 'blow') {
    // a jolt away from the front (toward -z), then a swing that dies away, with a little spin and a short shiver along the arm
    const a = A.at, e = Math.exp(-a * 1.05), k = Math.min(1, a / .06);
    rx += .45 * k * e * Math.cos(a * W - .25);                                  // + = the shell swings back (-z), away from the front
    rz += .05 * Math.sin(a * 9) * Math.exp(-a * 3);
    ry += .35 * Math.sin(a * 4.2) * Math.exp(-a * 1.4);
  }
  u.parts.conch.rotation.set(rx, ry, rz);
  u.mat.userData.u.uTime.value = tt; u.mat.userData.u.uSway.value = .03 * sw;
}
