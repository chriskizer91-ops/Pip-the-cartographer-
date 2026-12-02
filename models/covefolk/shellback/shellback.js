// Shellback, the ferry turtle (friendly). Pieces: body (shell, cream body, tail, the plank deck, posts, rope rail, mast + arm, crate,
// blanket roll, straps and buckles), head, ffll / fflr (front flippers), rfll / rflr (rear flippers), lamp (lantern, swings from the
// arm end; its glass glows), pennant (flutters: wind sway). Pivots, floor and waterline come from covefolkRig('shellback').
// The round deck is a flat floor Pip rides on: userData.floor = { y, r, part: 'body' } (it rides on parts.body, which carries the
// bob, the swim roll and the dive). userData.waterline = where the level puts the water surface while it swims (about mid-shell).
// Moves: idle in water (slow bob, sculling flippers, the head looks about), swim (moving = true: a slow sea-turtle flipper stroke),
// one-shots play('dive') (sinks until the deck is just under the waterline, holds, comes back) and play('surface') (rises from that
// depth with a little bounce and a happy head lift). Frozen frames: userData.pose = { t, still, act, at, moving }.
const COVEFOLK_SHELLBACK_ACTS = { dive: 4.6, surface: 2.8 };
const covefolkShellbackE = s => { s = Math.min(1, Math.max(0, s)); return s * s * (3 - 2 * s); };
function makeShellback() {
  covefolkInit();
  const R = covefolkRig('shellback'), PV = R.pivots;
  const mat = makeCovefolkMat({ lit: .3, glow: .95, tint: [.55, .32, .06] }), flagMat = makeCovefolkMat({ lit: .3, side: THREE.DoubleSide, sway: .045, swayFreq: 2.2 });
  const root = new THREE.Group();
  const piv = (piece, key, parent, m = mat) => {
    const g = covefolkPivot('shellback.' + piece, m, PV[key]);
    if (parent) { const p = PV[parent.userData.key]; g.position.set(PV[key][0] - p[0], PV[key][1] - p[1], PV[key][2] - p[2]); }
    g.userData.key = key; g.userData.rest = g.position.clone(); (parent || root).add(g); return g;
  };
  const body = piv('body', 'body'), head = piv('head', 'head', body);
  const ffl = piv('ffll', 'ffll', body), ffr = piv('fflr', 'fflr', body), rfl = piv('rfll', 'rfll', body), rfr = piv('rflr', 'rflr', body);
  const lamp = piv('lamp', 'lamp', body), pennant = piv('pennant', 'pennant', body, flagMat);
  const parts = { body, head, ffl, ffr, rfl, rfr, lamp, pennant };
  const names = covefolkNames('shellback');
  root.userData = {
    parts, mat, flagMat, tris: covefolkTris(names), pieces: names.length,
    floor: { y: R.floor.y, r: R.floor.r, part: 'body' }, waterline: R.waterline, sink: R.deckTop - R.waterline + .06,
    blend: 0, swimT: 0, sw: 0, swV: 0, sx: 0, sxV: 0,
    anim: covefolkShellbackAnim, play(name) { if (COVEFOLK_SHELLBACK_ACTS[name]) covefolkStart(root, name); }
  };
  covefolkCommon(root, [mat, flagMat]);
  covefolkShellbackAnim(root, 0, false, 0);
  return root;
}
function covefolkShellbackAnim(root, t, moving, dt) {
  const u = root.userData, P = u.parts, Q = u.pose, still = !!(Q && Q.still), tt = covefolkT(root, t), sw = still ? 0 : 1;
  if (Q) moving = !!Q.moving;
  const k = Q ? (moving ? 1 : 0) : (u.blend = THREE.MathUtils.lerp(u.blend, moving ? 1 : 0, Math.min(1, (dt || 0) * 2.5))), id = 1 - k;
  if (Q) u.swimT = tt * 2.6; else u.swimT += (dt || 0) * 2.6 * k;          // one stroke every ~2.4 s
  const w = u.swimT, s = Math.sin(w), c = Math.cos(w);
  const A = covefolkAct(root, dt, COVEFOLK_SHELLBACK_ACTS), act = A ? A.name : null, at = A ? A.at : 0;
  // ---- channels (0 = the pose as sculpted)
  const bob = Math.sin(tt * 1.3) * .035 * id + Math.sin(w * 2 - .6) * .03 * k;
  let y = bob * sw, rx = (Math.sin(tt * .9) * .012 * id - s * .025 * k) * sw, rz = (Math.sin(tt * .7 + 1) * .02 * id + Math.sin(w + .4) * .012 * k) * sw, ry = 0;
  // head: looks about slowly when idle, reaches forward when swimming
  let hy = Math.sin(tt * .45) * .22 * id * sw, hx = (Math.sin(tt * .8 + 2) * .04 * id + (.06 + s * .03) * k) * sw, hz = Math.sin(tt * .6) * .03 * id * sw, hfw = .06 * k;
  // flippers: front = a slow downstroke sweeping back, then a feathered recovery; rear = small paddles (opposite phase)
  const fFlap = (Math.sin(tt * 1.1) * .08 * id + (s * .42) * k) * sw, fSweep = (Math.sin(tt * 1.1 - 1.2) * .1 * id + (c * .45) * k) * sw, fTwist = (c * .3 * k) * sw;
  const rFlap = (Math.sin(tt * 1.1 + 2) * .06 * id + (Math.sin(w + Math.PI) * .2) * k) * sw, rSweep = (Math.sin(tt * 1.1 + 1) * .08 * id + (Math.cos(w + Math.PI) * .25) * k) * sw;
  let tuck = 0;
  if (act === 'dive') {
    // sink until only the deck is just under the waterline, hold, come back
    const L = COVEFOLK_SHELLBACK_ACTS.dive, e = covefolkShellbackE(at / 1.4) * covefolkShellbackE((L - at) / 1.6);
    y = y * (1 - e) - u.sink * e + Math.sin(at * 3) * .015 * e; hx += .22 * e; tuck = e; rx += .05 * e * Math.sin(at * 1.5);
  } else if (act === 'surface') {
    // comes up from that depth, overshoots a little, settles with a bob; the head lifts and shakes the water off
    const L = COVEFOLK_SHELLBACK_ACTS.surface, r = covefolkShellbackE(at / 1.1), over = Math.sin(Math.min(1, Math.max(0, (at - .7) / 1.6)) * Math.PI * 2) * Math.exp(-at * .9) * .09;
    y = y * r - u.sink * (1 - r) + over; const lift = covefolkShellbackE(at / .9) * covefolkShellbackE((L - at) / .8);
    hx -= .3 * lift; hz += Math.sin(at * 14) * .06 * lift * covefolkShellbackE((at - .9) / .3); tuck = 1 - r; rx -= .05 * lift;
  }
  // ---- the lantern swings like a pendulum driven by the body's roll and pitch; frozen frames use the drive itself
  const dx = -rx * 2.2 + Math.sin(tt * 1.7) * .03 * sw, dz = -rz * 2.2 + Math.sin(tt * 1.3 + .5) * .03 * sw;
  if (Q) { u.sx = dx; u.sw = dz; }
  else { const d = Math.min(dt || 0, .05);
    u.sxV += ((dx - u.sx) * 14 - u.sxV * 1.6) * d; u.sx += u.sxV * d; u.swV += ((dz - u.sw) * 14 - u.swV * 1.6) * d; u.sw += u.swV * d; }
  // ---- apply
  const B = P.body, br = B.userData.rest; B.position.set(br.x, br.y + y, br.z); B.rotation.set(rx, ry, rz);
  const hr = P.head.userData.rest; P.head.position.set(hr.x, hr.y - tuck * .05, hr.z + hfw - tuck * .1); P.head.rotation.set(hx, hy, hz);
  const fl = (g, sd, flap, sweep, twist) => g.rotation.set(twist * sd * .5 - tuck * .1, sd * (sweep - tuck * .5), sd * (flap + tuck * .25), 'YZX');
  fl(P.ffl, 1, fFlap, fSweep, fTwist); fl(P.ffr, -1, fFlap, fSweep, fTwist); fl(P.rfl, 1, rFlap, rSweep, 0); fl(P.rfr, -1, rFlap, rSweep, 0);
  P.lamp.rotation.set(u.sx, 0, u.sw);
  P.pennant.rotation.set(0, Math.sin(tt * 2.3) * .08 * sw + .12 * k * sw, 0);
  u.flagMat.userData.u.uTime.value = tt; u.flagMat.userData.u.uSway.value = .045 * (1 + k) * sw;
  u.mat.userData.u.uGlow.value = .95 + Math.sin(tt * 7.3) * .04 * sw + Math.sin(tt * 11.1) * .03 * sw;
}
